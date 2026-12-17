"""The popularity graph's numbers, checked against a separate count written a different way."""
from datetime import date, timedelta

import pytest

from pegwell import db, seed
from pegwell.core import clock, ledger, popularity


def counted_by_hand(conn, item_id, first, last):
    """The same question asked of the requests, not of the movements."""
    return conn.execute("""SELECT COUNT(*) FROM requests r JOIN request_lines l ON l.request_id = r.id
        WHERE l.item_id = ? AND r.status IN ('out', 'returned') AND r.pickup_date BETWEEN ? AND ?""",
                        (item_id, first.isoformat(), last.isoformat())).fetchone()[0]


def test_the_numbers_match_a_separate_query(demo, today):
    items = db.rows(demo, "active_items")
    for item in items:
        months, weeks = popularity.popularity(demo, item["id"], today)
        for graph, starts in ((months, popularity.last_months(today)), (weeks, popularity.last_weeks(today))):
            ends = [start - timedelta(days=1) for start in starts[1:]] + [today]
            assert graph["own"] == [counted_by_hand(demo, item["id"], *span) for span in zip(starts, ends)]
            everyone = [sum(counted_by_hand(demo, other["id"], *span) for other in items) for span in zip(starts, ends)]
            assert graph["average"] == [round(n / len(items), 1) for n in everyone]


def test_the_spans(today):
    assert popularity.last_months(date(2027, 1, 31)) == [date(2026, m, 1) for m in range(8, 13)] + [date(2027, 1, 1)]
    weeks = popularity.last_weeks(today)
    assert len(weeks) == 12 and weeks[-1] == date(2027, 4, 11) and all(w.weekday() == 6 for w in weeks)


def test_an_undone_hand_out_does_not_count(demo, today, item_id):
    wagon = item_id(demo, "wagon")
    before = popularity.popularity(demo, wagon, today)[0]["total"]
    request = next(r for r in db.rows(demo, "every_request") if r["purpose"] == "Planting day")
    lines = {line["item_id"]: line["quantity"] for line in db.rows(demo, "request_lines", request_id=request["id"])}
    batch = ledger.hand_out(demo, request["id"], lines, 1)
    assert popularity.popularity(demo, wagon, today)[0]["total"] == before + 1
    ledger.undo(demo, batch, 1)
    assert popularity.popularity(demo, wagon, today)[0]["total"] == before


@pytest.mark.parametrize("total, totals, text", [
    (7, [7, 9, 3], "Borrowed 7 times in 6 months. The 2nd most borrowed of 3 items."),
    (9, [7, 9, 3], "Borrowed 9 times in 6 months. The most borrowed of 3 items."),
    (4, [4, 4, 9], "Borrowed 4 times in 6 months. Tied for the 2nd most borrowed of 3 items."),
    (2, [2, 0], "Borrowed 2 times in 6 months. That is not enough history to show a pattern yet."),
    (0, [0, 5], "Not borrowed in 6 months. That is not enough history to show a pattern yet."),
])
def test_the_sentence(total, totals, text):
    assert popularity.sentence(total, totals, "6 months") == text


def test_ordinals():
    assert [popularity.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22)] == [
        "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd"]


@pytest.mark.parametrize("day", [date(2027, 4, 15), date(2027, 3, 1), date(2026, 12, 17), date(2027, 1, 31), date(2028, 2, 29), date(2027, 8, 1)])
def test_every_demo_item_has_enough_history_for_both_graphs(tmp_path, day):
    """Whatever day the demo is built on, even the first of a month."""
    clock.set_today(day)
    try:
        conn = db.connect(tmp_path / "history.db")
        seed.build(conn, demo=True)
        for item in db.rows(conn, "active_items"):
            for graph in popularity.popularity(conn, item["id"], day):
                assert graph["total"] >= popularity.ENOUGH_LOANS, (item["slug"], graph["key"])
                assert "not enough" not in graph["sentence"]
        conn.close()
    finally:
        clock.set_today(None)
