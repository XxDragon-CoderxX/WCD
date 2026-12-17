"""Sending units to repair: what can go, what it does to the free count, and taking it back."""
from datetime import timedelta

import pytest

from pegwell import db
from pegwell.core import ledger, repairs
from pegwell.core.availability import free_units
from pegwell.core.errors import Problem
from pegwell.core.stock import load_stock


def free(conn, item, day, today):
    return free_units(load_stock(conn)[item], day, day, today)


def test_a_repair_lowers_the_free_count_and_undo_restores_it(demo, item_id, today):
    ice, day = item_id(demo, "ice-chest"), today + timedelta(days=20)
    batch = repairs.send_to_repair(demo, ice, 3, "Cracked lids", today)
    assert free(demo, ice, today, today) == 1 and free(demo, ice, day, today) == 1
    assert repairs.undo(demo, batch) == ice
    assert free(demo, ice, today, today) == 4
    assert repairs.finished(demo) == [], "an undone repair never happened"
    assert repairs.undo(demo, batch) is None


def test_only_what_is_in_the_shed(demo, item_id, today):
    cooler, chair = item_id(demo, "drink-cooler"), item_id(demo, "folding-chair")
    with pytest.raises(Problem, match="Only 2 are in the shed now. We own 3, with 1 already in repair."):
        repairs.send_to_repair(demo, cooler, 3, "Leaks", today)
    with pytest.raises(Problem, match="Only 90 are in the shed now. We own 150, with 60 out on loan."):
        repairs.send_to_repair(demo, chair, 91, "Bent", today)
    for quantity, reason in ((0, "Bent"), (1, "  ")):
        with pytest.raises(Problem):
            repairs.send_to_repair(demo, chair, quantity, reason, today)


def test_promised_loans_need_a_second_yes(demo, item_id, today):
    canopy = item_id(demo, "canopy")
    with pytest.raises(repairs.LoansAffected) as warning:
        repairs.send_to_repair(demo, canopy, 1, "Torn", today)
    # Scout Troop 12 has all six approved for next week. The two leaving today still fit.
    assert [(b.who, b.quantity) for b in warning.value.bookings] == [("Scout Troop 12", 6)]
    assert len(db.rows(demo, "open_repairs")) == 1
    repairs.send_to_repair(demo, canopy, 1, "Torn", today, is_sure=True)
    assert len(db.rows(demo, "open_repairs")) == 2


def test_a_finished_repair_says_how_long_it_took(demo, item_id, today):
    from pegwell.core import clock
    repairs.send_to_repair(demo, item_id(demo, "lantern"), 1, "Flickers", today, is_sure=True)
    repair = db.rows(demo, "open_repairs")[-1]
    clock.set_today(today + timedelta(days=3))
    ledger.finish_repair(demo, repair["id"], clock.today())
    assert [(r["name"], r["took"]) for r in repairs.finished(demo)] == [("Lantern", "3 days")]
