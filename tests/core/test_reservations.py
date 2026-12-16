import threading
from datetime import timedelta

import pytest

from pegwell import db, seed
from pegwell.core import reservations
from pegwell.core.availability import free_units
from pegwell.core.errors import AlreadyDone, NotEnough, Problem
from pegwell.core.stock import load_stock

DAY = timedelta(days=1)


def count_requests(conn):
    return sum(len(db.rows(conn, "requests_by_status", status=s)) for s in
               ("waiting", "approved", "out", "returned", "declined", "cancelled"))


def test_whole_list_or_nothing(conn, people, item_id, today):
    table, speaker = item_id(conn, "folding-table"), item_id(conn, "pa-speaker")
    with pytest.raises(NotEnough) as caught:
        reservations.reserve(conn, people["choir"], {table: 13, speaker: 2}, today, today, "", today)
    assert [s.name for s in caught.value.shortages] == ["Folding table", "PA speaker"]
    assert count_requests(conn) == 0
    assert len(db.rows(conn, "turned_away_items", since="2000-01-01")) == 2


def test_same_form_twice_makes_one_request(conn, people, item_id, today):
    lines = {item_id(conn, "lantern"): 1}
    first = reservations.reserve(conn, people["choir"], lines, today, today, "", today, "abc")
    with pytest.raises(AlreadyDone) as caught:
        reservations.reserve(conn, people["choir"], lines, today, today, "", today, "abc")
    assert caught.value.result == str(first)
    assert count_requests(conn) == 1


def test_waiting_requests_hold_stock(conn, people, item_id, today):
    speaker = item_id(conn, "pa-speaker")
    reservations.reserve(conn, people["choir"], {speaker: 1}, today, today, "", today)
    with pytest.raises(NotEnough):
        reservations.reserve(conn, people["scouts"], {speaker: 1}, today, today, "", today)


@pytest.mark.parametrize("start, end, word", [(1, 0, "before"), (-1, 0, "passed"),
                                              (0, 45, "30 days"), (400, 401, "one year")])
def test_impossible_dates_are_explained(conn, people, item_id, today, start, end, word):
    with pytest.raises(Problem, match=word):
        reservations.reserve(conn, people["choir"], {item_id(conn, "lantern"): 1},
                             today + start * DAY, today + end * DAY, "", today)


def test_cancel_frees_stock_and_tells_the_waitlist(conn, people, item_id, today):
    speaker = item_id(conn, "pa-speaker")
    request = reservations.reserve(conn, people["choir"], {speaker: 1}, today, today, "", today)
    db.run(conn, "join_waitlist", user_id=people["scouts"], item_id=speaker,
           pickup=today.isoformat(), back=today.isoformat(), quantity=1, at="2027-04-15")
    reservations.cancel(conn, request, people["choir"], today)
    assert free_units(load_stock(conn)[speaker], today, today, today) == 1
    notices = db.rows(conn, "unread_notices", user_id=people["scouts"])
    assert "PA speaker is free" in notices[0]["text"]


def test_only_the_owner_can_cancel(conn, people, item_id, today):
    request = reservations.reserve(conn, people["choir"], {item_id(conn, "lantern"): 1},
                                   today, today, "", today)
    with pytest.raises(Problem):
        reservations.cancel(conn, request, people["scouts"], today)


def test_more_time_is_refused_when_someone_needs_it(conn, people, item_id, today):
    speaker = item_id(conn, "pa-speaker")
    first = reservations.reserve(conn, people["choir"], {speaker: 1}, today, today, "", today)
    reservations.approve(conn, first, people["steward"], today)
    reservations.reserve(conn, people["scouts"], {speaker: 1}, today + 2 * DAY, today + 2 * DAY,
                         "", today)
    with pytest.raises(Problem, match="Another group needs"):
        reservations.extend(conn, first, people["choir"], today + 2 * DAY, today)
    reservations.extend(conn, first, people["choir"], today + DAY, today)
    assert reservations.get_request(conn, first)["return_date"] == (today + DAY).isoformat()


def test_demo_has_two_competing_requests_in_order(demo, today):
    groups = reservations.competing_requests(demo, today)
    assert [[r["who"] for r in g] for g in groups] == [
        ["Eastside Food Pantry", "Oak Hill Band Boosters"]]
    first, second = groups[0]
    reservations.approve(demo, second["id"], 1, today)
    with pytest.raises(Problem, match="Drink cooler"):
        reservations.approve(demo, first["id"], 1, today)


@pytest.mark.parametrize("round_number", range(20))
def test_forty_people_one_speaker_one_winner(tmp_path, today, round_number):
    path = tmp_path / "race.db"
    setup = db.connect(path)
    seed.build(setup, demo=True)
    speaker = db.row(setup, "item_by_slug", slug="step-ladder")["id"]
    users = [u["id"] for u in db.rows(setup, "all_users") if u["role"] == "borrower"]
    gate, results = threading.Barrier(40), []

    def book(number):
        conn = db.connect(path)
        gate.wait()
        try:
            reservations.reserve(conn, users[number % len(users)], {speaker: 1}, today, today, "", today)
            results.append("won")
        except NotEnough:
            results.append("short")
        finally:
            conn.close()

    threads = [threading.Thread(target=book, args=(n,)) for n in range(40)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    setup.close()
    assert sorted(results) == ["short"] * 39 + ["won"]
