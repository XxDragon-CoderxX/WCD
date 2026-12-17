"""What stewards decide about requests and about people joining a group, and how to take it back.

The decisions table works like the ledger of movements: undo adds a row that reverses an earlier one.
"""
from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta

from .. import db
from .clock import now, stamp
from .errors import Problem
from .notices import tell
from .words import date_range

UNDO_SECONDS = 10
# The button is on screen for 10 seconds. The server waits a little longer for a slow network.
UNDO_GRACE_SECONDS = 5


def refuse_if_too_late(recorded_at: str) -> None:
    age = now() - datetime.fromisoformat(recorded_at)
    if age > timedelta(seconds=UNDO_SECONDS + UNDO_GRACE_SECONDS):
        raise Problem("The 10 seconds to undo have passed. Record the change by hand instead.")


def record(conn: sqlite3.Connection, kind: str, by_user: int, *, request_id: int | None = None,
           user_id: int | None = None, reverses: int | None = None) -> str:
    """Write down one decision. Returns the batch code that Undo needs."""
    batch = uuid.uuid4().hex
    db.run(conn, "add_decision", batch=batch, kind=kind, request_id=request_id, user_id=user_id,
           by_user=by_user, at=stamp(), reverses=reverses)
    return batch


def answer_join(conn: sqlite3.Connection, person_id: int, is_yes: bool, by_user: int) -> str:
    """Confirm that someone belongs to the group they named, or decline."""
    with db.write(conn):
        person = db.row(conn, "user_by_id", id=person_id)
        if person is None or person["membership"] != "asked":
            raise Problem("That person is no longer waiting. Nothing changed.")
        db.run(conn, "set_membership", id=person_id, membership="member" if is_yes else "refused")
        group = person["organization"]
        tell(conn, person_id, f"You are now a member of {group}. You can see its loans." if is_yes else
             f"A steward could not confirm that you belong to {group}. You can still borrow in your own name.")
        return record(conn, "confirm" if is_yes else "refuse", by_user, user_id=person_id)


def undo(conn: sqlite3.Connection, batch: str, by_user: int) -> sqlite3.Row:
    """Take back one decision, so the request or the person is waiting again."""
    with db.write(conn):
        old = db.row(conn, "decision_by_batch", batch=batch)
        if old is None:
            raise Problem("There is nothing left to undo.")
        refuse_if_too_late(old["at"])
        if old["request_id"]:
            _reopen_request(conn, old)
        else:
            _ask_again(conn, old)
        record(conn, old["kind"], by_user, request_id=old["request_id"], user_id=old["user_id"],
               reverses=old["id"])
        return old


def _reopen_request(conn: sqlite3.Connection, old: sqlite3.Row) -> None:
    request = db.row(conn, "request_by_id", id=old["request_id"])
    if request["status"] != {"approve": "approved", "decline": "declined"}[old["kind"]]:
        raise Problem("Something newer was recorded for this loan. Change that first.")
    db.run(conn, "reopen_request", id=request["id"])
    dates = date_range(request["pickup_date"], request["return_date"])
    tell(conn, request["user_id"], f"The steward is looking at your request for {dates} again.", "/loans")


def _ask_again(conn: sqlite3.Connection, old: sqlite3.Row) -> None:
    db.run(conn, "set_membership", id=old["user_id"], membership="asked")
    tell(conn, old["user_id"], "The steward is looking at your group again.")
