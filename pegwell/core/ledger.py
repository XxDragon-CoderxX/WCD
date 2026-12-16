"""Hands items out, takes them back, and undoes mistakes.

The movements table is a ledger: rows are only added. What is out right now is the sum
of the rows, so the history and the present can never disagree.
"""
from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .. import db
from .clock import now, stamp
from .errors import Problem
from .notices import check_waitlist, tell, tell_stewards
from .reservations import get_lines, get_request, use_form_key

UNDO_SECONDS = 10
# The button is on screen for 10 seconds. The server waits a little longer for a slow network.
UNDO_GRACE_SECONDS = 5


@dataclass(frozen=True)
class CheckIn:
    """What came back for one item, and how many of those need repair."""
    quantity: int
    broken: int = 0
    reason: str = ""


def hand_out(conn: sqlite3.Connection, request_id: int, quantities: dict[int, int], by_user: int,
             form_key: str = "") -> str:
    """Record a pickup. Returns the batch code that Undo needs."""
    batch = uuid.uuid4().hex
    with db.write(conn):
        use_form_key(conn, form_key, batch)
        request = get_request(conn, request_id)
        if request["status"] != "approved":
            raise Problem(f"This request is {request['status']}, so it cannot be handed out.")
        moved = 0
        for line in get_lines(conn, request_id):
            quantity = quantities.get(line["item_id"], 0)
            if not 0 <= quantity <= line["quantity"]:
                raise Problem(f"{line['name']}: enter a number from 0 to {line['quantity']}.")
            if quantity:
                _move(conn, batch, line["item_id"], request_id, "out", quantity, by_user)
                moved += quantity
        if not moved:
            raise Problem("Nothing was handed out. Enter how many of each item are leaving.")
        settle_status(conn, request_id)
        return batch


def check_in(conn: sqlite3.Connection, request_id: int, returns: dict[int, CheckIn], by_user: int,
             today: date, form_key: str = "") -> str:
    """Record a return, in full or in part, and send broken units to repair."""
    batch = uuid.uuid4().hex
    with db.write(conn):
        use_form_key(conn, form_key, batch)
        request = get_request(conn, request_id)
        if request["status"] != "out":
            raise Problem(f"This request is {request['status']}, so there is nothing to check in.")
        moved = 0
        for line in get_lines(conn, request_id):
            back = returns.get(line["item_id"], CheckIn(0))
            if not 0 <= back.quantity <= line["still_out"]:
                raise Problem(f"{line['name']}: enter a number from 0 to {line['still_out']}.")
            if not 0 <= back.broken <= back.quantity:
                raise Problem(f"{line['name']}: no more than {back.quantity} can need repair.")
            if back.quantity:
                _move(conn, batch, line["item_id"], request_id, "in", back.quantity, by_user)
                moved += back.quantity
            if back.broken:
                db.run(conn, "open_repair", item_id=line["item_id"], quantity=back.broken,
                       reason=back.reason.strip()[:200], at=stamp(), batch=batch)
        if not moved:
            raise Problem("Nothing was checked in. Enter how many of each item came back.")
        settle_status(conn, request_id)
        check_waitlist(conn, today)
        return batch


def undo(conn: sqlite3.Connection, batch: str, by_user: int) -> int:
    """Reverse one hand-out or check-in by adding opposite rows. Returns the request id."""
    with db.write(conn):
        movements = db.rows(conn, "movements_in_batch", batch=batch)
        if not movements or db.value(conn, "reversals_of_batch", batch=batch):
            raise Problem("There is nothing left to undo.")
        age = now() - datetime.fromisoformat(movements[0]["at"])
        if age > timedelta(seconds=UNDO_SECONDS + UNDO_GRACE_SECONDS):
            raise Problem("The 10 seconds to undo have passed. Record the change by hand instead.")
        if db.value(conn, "later_movements", batch=batch):
            raise Problem("Something newer was recorded for this loan. Change that first.")
        new_batch = uuid.uuid4().hex
        for old in movements:
            opposite = "in" if old["kind"] == "out" else "out"
            _move(conn, new_batch, old["item_id"], old["request_id"], opposite, old["quantity"],
                  by_user, reverses=old["id"])
        db.run(conn, "close_repairs_in_batch", batch=batch, at=stamp())
        settle_status(conn, movements[0]["request_id"])
        return movements[0]["request_id"]


def _move(conn: sqlite3.Connection, batch: str, item_id: int, request_id: int, kind: str,
          quantity: int, by_user: int, reverses: int | None = None) -> None:
    db.run(conn, "add_movement", batch=batch, item_id=item_id, request_id=request_id, kind=kind,
           quantity=quantity, by_user=by_user, at=stamp(), reverses=reverses)


def settle_status(conn: sqlite3.Connection, request_id: int) -> None:
    """Work out the request's status from its movements."""
    totals = db.row(conn, "ledger_totals", request_id=request_id)
    if totals["handed_out"] == 0:
        status = "approved"
    elif totals["brought_back"] >= totals["handed_out"]:
        status = "returned"
    else:
        status = "out"
    db.run(conn, "set_status", id=request_id, status=status)


def finish_repair(conn: sqlite3.Connection, repair_id: int, today: date) -> int:
    """Put repaired units back on the board. Returns the item id."""
    with db.write(conn):
        repair = db.row(conn, "repair_by_id", id=repair_id)
        if repair is None or repair["closed_at"]:
            raise Problem("That repair is already finished.")
        db.run(conn, "close_repair", id=repair_id, at=stamp())
        check_waitlist(conn, today)
        return repair["item_id"]


def report_problem(conn: sqlite3.Connection, request_id: int, user_id: int, text: str) -> None:
    """A borrower says something is wrong. Every steward is told."""
    if not text.strip():
        raise Problem("Say what is wrong so the steward can fix it.")
    with db.write(conn):
        request = get_request(conn, request_id)
        if request["user_id"] != user_id:
            raise Problem("You can only report a problem with your own loan.")
        tell_stewards(conn, f"{request['who']} reported a problem: {text.strip()[:300]}")
        tell(conn, user_id, "Your problem report was sent to the steward.", "/loans")
