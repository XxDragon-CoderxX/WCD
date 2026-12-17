"""The numbers on the dashboards, Undo for decisions, and bringing an older database up to date."""
import re
import sqlite3
from datetime import date, timedelta

import pytest

from pegwell import db
from pegwell.core import clock, dashboard, decisions, ledger, reservations
from pegwell.core.errors import Problem
from pegwell.core.ledger import CheckIn


def loans_of(conn, user_id):
    return [{"request": r, "lines": reservations.get_lines(conn, r["id"])}
            for r in db.rows(conn, "requests_for_user", user_id=user_id)]


def numbers(conn, today):
    return dashboard.steward_numbers(conn, today, going_out=0, coming_back=0, late=0)


def test_the_line_remembers_past_days_and_plans_ahead(conn, people, item_id, today):
    table, steward = item_id(conn, "folding-table"), people["steward"]
    before = today - timedelta(days=2)
    clock.set_today(before)
    loan = reservations.reserve(conn, people["choir"], {table: 4}, before, today, "", before)
    reservations.approve(conn, loan, steward, before)
    ledger.hand_out(conn, loan, {table: 4}, steward, "one")
    clock.set_today(today)
    later = reservations.reserve(conn, people["scouts"], {table: 2}, today + timedelta(days=3),
                                 today + timedelta(days=4), "", today)
    counts = lambda: [day["count"] for day in numbers(conn, today)["days"]]  # noqa: E731
    assert counts() == [0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0], "a request still waiting is not a loan"
    reservations.approve(conn, later, steward, today)
    assert counts() == [0, 0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0]
    ledger.check_in(conn, loan, {table: CheckIn(4, 0, "")}, steward, today, "two")
    assert counts() == [0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0]


def test_meters_count_today_and_go_back_with_undo(conn, people, item_id, today):
    table, steward = item_id(conn, "folding-table"), people["steward"]
    loan = reservations.reserve(conn, people["choir"], {table: 4}, today, today, "", today)
    reservations.approve(conn, loan, steward, today)
    done = lambda: [meter["done"] for meter in numbers(conn, today)["meters"]]  # noqa: E731
    assert done() == [0, 0]
    ledger.hand_out(conn, loan, {table: 4}, steward, "one")
    assert done() == [1, 0]
    batch = ledger.check_in(conn, loan, {table: CheckIn(4, 0, "")}, steward, today, "two")
    assert done() == [1, 1]
    ledger.undo(conn, batch, steward)
    assert done() == [1, 0]


def test_the_ring_and_the_words_for_time_left(today):
    def left(start, end):
        return dashboard.time_left({"pickup_date": str(today + timedelta(days=start)),
                                    "return_date": str(today + timedelta(days=end))}, today)
    assert left(0, 3)["text"] == "3 days left" and left(0, 3)["share"] == 81
    assert left(-3, 0)["text"] == "Last day" and 0 < left(-3, 0)["share"] < 10
    assert left(-3, -1)["text"] == "1 day late" and left(-3, -1)["late"] == 1


def test_next_saturday():
    for day, saturday in ((15, 17), (16, 17), (17, 24), (18, 24)):
        assert dashboard.next_saturday(date(2027, 4, day)) == date(2027, 4, saturday)


def test_summaries():
    assert dashboard.summary_for_steward(3, 1) == "3 requests are waiting for you, and 1 return is late."
    assert dashboard.summary_for_steward(1, 0) == "1 request is waiting for you, and nothing is late."
    assert dashboard.summary_for_steward(0, 2) == "No requests are waiting, and 2 returns are late."


def test_a_borrowers_request_moves_through_four_steps(conn, people, item_id, today):
    table, choir, steward = item_id(conn, "folding-table"), people["choir"], people["steward"]
    step = lambda: dashboard.borrower_numbers(conn, choir, loans_of(conn, choir), today)["followed"]  # noqa: E731
    assert step() is None
    loan = reservations.reserve(conn, choir, {table: 4}, today, today, "", today)
    assert step()["now"] == 0
    reservations.approve(conn, loan, steward, today)
    assert step()["now"] == 1
    ledger.hand_out(conn, loan, {table: 4}, steward, "one")
    assert step()["now"] == 2
    ledger.check_in(conn, loan, {table: CheckIn(4, 0, "")}, steward, today, "two")
    assert step()["now"] == 3


@pytest.mark.parametrize("decide", ["approve", "decline"])
def test_undoing_a_decision_adds_a_row(conn, people, item_id, today, decide):
    steward = people["steward"]
    loan = reservations.reserve(conn, people["choir"], {item_id(conn, "folding-table"): 4}, today, today, "", today)
    batch = (reservations.approve(conn, loan, steward, today) if decide == "approve"
             else reservations.decline(conn, loan, steward, "Closed that day", today))
    decisions.undo(conn, batch, steward)
    assert reservations.get_request(conn, loan)["status"] == "waiting"
    rows = conn.execute("SELECT id, kind, reverses FROM decisions ORDER BY id").fetchall()
    assert [(r["kind"], r["reverses"]) for r in rows] == [(decide, None), (decide, rows[0]["id"])]
    with pytest.raises(Problem):
        decisions.undo(conn, batch, steward)
    for change in ("UPDATE decisions SET kind = 'refuse'", "DELETE FROM decisions"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(change)


def test_a_decision_cannot_be_undone_late_or_after_the_pickup(conn, people, item_id, today, monkeypatch):
    table, steward = item_id(conn, "folding-table"), people["steward"]
    loan = reservations.reserve(conn, people["choir"], {table: 4}, today, today, "", today)
    batch = reservations.approve(conn, loan, steward, today)
    ledger.hand_out(conn, loan, {table: 4}, steward, "one")
    with pytest.raises(Problem, match="newer"):
        decisions.undo(conn, batch, steward)
    later = clock.now() + timedelta(seconds=60)
    monkeypatch.setattr(decisions, "now", lambda: later)
    with pytest.raises(Problem, match="10 seconds"):
        decisions.undo(conn, batch, steward)


def test_an_older_database_is_brought_up_to_date(conn, tmp_path):
    def parts(connection):
        rows = connection.execute("SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL AND name <> 'users'")
        return {r["name"]: " ".join(r["sql"].split()) for r in rows}

    def columns(connection):
        return [tuple(r)[1:] for r in connection.execute("PRAGMA table_info(users)")]
    wanted, users = parts(conn), sorted(columns(conn))
    # The older schema is today's without the three new parts.
    schema = db.SCHEMA_FILE.read_text()
    for new in (r",\n  --[^\n]*\n  membership [^\n]*", r"CREATE TABLE decisions .*?\n\);", r"CREATE TRIGGER decisions_.*?END;",
                r"CREATE VIEW borrowers .*?;"):
        schema, found = re.subn(new, "", schema, flags=re.S)
        assert found, new
    older = db.connect(tmp_path / "older.db")
    older.executescript(schema)
    assert "decisions" not in parts(older)
    for _time in range(2):
        db.bring_up_to_date(older)
    assert parts(older) == wanted and sorted(columns(older)) == users
    older.close()
