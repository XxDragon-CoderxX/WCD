import sqlite3

from datetime import timedelta

import pytest

from pegwell import db
from pegwell.core import clock, decisions, ledger, reservations
from pegwell.core.availability import free_units
from pegwell.core.errors import AlreadyDone, Problem
from pegwell.core.ledger import CheckIn
from pegwell.core.stock import load_stock


@pytest.fixture
def loan(conn, people, item_id, today):
    """Twelve tables, approved and ready to pick up."""
    table = item_id(conn, "folding-table")
    request = reservations.reserve(conn, people["choir"], {table: 12}, today, today, "", today)
    reservations.approve(conn, request, people["steward"], today)
    return request, table


def status(conn, request):
    return reservations.get_request(conn, request)["status"]


def free(conn, item, today):
    return free_units(load_stock(conn)[item], today, today, today)


def test_partial_return_then_the_rest(conn, people, loan, today):
    request, table = loan
    ledger.hand_out(conn, request, {table: 12}, people["steward"])
    ledger.check_in(conn, request, {table: CheckIn(10)}, people["steward"], today)
    assert (status(conn, request), free(conn, table, today)) == ("out", 10)
    ledger.check_in(conn, request, {table: CheckIn(2)}, people["steward"], today)
    assert (status(conn, request), free(conn, table, today)) == ("returned", 12)


def test_broken_units_go_to_repair_and_undo_brings_them_back(conn, people, loan, today):
    request, table = loan
    ledger.hand_out(conn, request, {table: 12}, people["steward"])
    batch = ledger.check_in(conn, request, {table: CheckIn(12, 3, "Bent leg")}, people["steward"], today)
    assert free(conn, table, today) == 9
    before = conn.execute("SELECT COUNT(*) FROM movements").fetchone()[0]
    ledger.undo(conn, batch, people["steward"])
    assert (status(conn, request), free(conn, table, today)) == ("out", 0)
    assert conn.execute("SELECT COUNT(*) FROM movements").fetchone()[0] == before + 1
    with pytest.raises(Problem, match="nothing left"):
        ledger.undo(conn, batch, people["steward"])


def test_undo_of_a_pickup(conn, people, loan, today):
    request, table = loan
    batch = ledger.hand_out(conn, request, {table: 7}, people["steward"])
    ledger.undo(conn, batch, people["steward"])
    assert status(conn, request) == "approved"


def test_undo_runs_out(conn, people, loan, monkeypatch):
    request, table = loan
    batch = ledger.hand_out(conn, request, {table: 7}, people["steward"])
    later = clock.now() + timedelta(seconds=30)
    monkeypatch.setattr(decisions, "now", lambda: later)
    with pytest.raises(Problem, match="10 seconds"):
        ledger.undo(conn, batch, people["steward"])


def test_double_tap_records_once(conn, people, loan):
    request, table = loan
    ledger.hand_out(conn, request, {table: 12}, people["steward"], "key")
    with pytest.raises(AlreadyDone):
        ledger.hand_out(conn, request, {table: 12}, people["steward"], "key")


def test_cannot_return_more_than_went_out(conn, people, loan, today):
    request, table = loan
    ledger.hand_out(conn, request, {table: 5}, people["steward"])
    with pytest.raises(Problem, match="from 0 to 5"):
        ledger.check_in(conn, request, {table: CheckIn(6)}, people["steward"], today)


@pytest.mark.parametrize("change", ["UPDATE movements SET quantity = 1", "DELETE FROM movements"])
def test_the_ledger_cannot_be_rewritten(demo, change):
    with pytest.raises(sqlite3.IntegrityError, match="ledger"):
        demo.execute(change)
