"""Sends units to repair. A unit in repair is taken off the top of what we own, so every page that
asks how many are free gives the lower number at once. See availability.py.
"""
from __future__ import annotations

import sqlite3
import uuid
from dataclasses import replace
from datetime import date

from .. import db
from .availability import Booking, Stock, busiest_day
from .clock import stamp
from .decisions import refuse_if_too_late
from .errors import Problem
from .reservations import use_form_key
from .stock import load_stock
from .words import as_date, plural


class LoansAffected(Problem):
    """Not a refusal. The steward must say "yes, send them anyway" first."""

    def __init__(self, bookings: list[Booking]) -> None:
        super().__init__("This leaves too few for loans you already approved. Check them, then send again.")
        self.bookings = bookings


def out_now(stock: Stock) -> int:
    return sum(b.quantity for b in stock.bookings if b.is_out)


def in_shed(stock: Stock) -> int:
    """Units on their pegs this minute: owned, minus those in repair, minus those out."""
    return max(0, stock.total - stock.in_repair - out_now(stock))


def loans_left_short(stock: Stock, quantity: int, today: date) -> list[Booking]:
    """Approved loans that could no longer be filled if this many more units were in repair."""
    after = replace(stock, in_repair=stock.in_repair + quantity)
    return sorted((b for b in stock.bookings if not b.is_out and b.back >= today
                   and after.usable < busiest_day(after, max(b.pickup, today), b.back, today)),
                  key=lambda b: (b.pickup, b.request_id))


def send_to_repair(conn: sqlite3.Connection, item_id: int, quantity: int, reason: str, today: date,
                   is_sure: bool = False, form_key: str = "") -> str:
    """Take units off the board. Returns the batch code that Undo needs."""
    batch = uuid.uuid4().hex
    with db.write(conn):
        use_form_key(conn, form_key, batch)
        item = db.row(conn, "item_by_id", id=item_id)
        if item is None or not item["active"]:
            raise Problem("Choose the item that needs repair.")
        stock = load_stock(conn, statuses=("approved", "out"))[item_id]
        check_quantity(stock, quantity)
        if not reason.strip():
            raise Problem("Say what is wrong, so whoever repairs it knows where to look.")
        short = loans_left_short(stock, quantity, today)
        if short and not is_sure:
            raise LoansAffected(short)
        db.run(conn, "open_repair", item_id=item_id, quantity=quantity, reason=reason.strip()[:200],
               at=stamp(), batch=batch)
    return batch


def check_quantity(stock: Stock, quantity: int) -> None:
    if quantity < 1:
        raise Problem("Enter how many need repair: 1 or more.")
    here = in_shed(stock)
    if quantity > here:
        parts = [f"{n} {what}" for n, what in ((stock.in_repair, "already in repair"), (out_now(stock), "out on loan")) if n]
        raise Problem(f"Only {here} {'is' if here == 1 else 'are'} in the shed now. We own {stock.total}"
                      f"{', with ' + ' and '.join(parts) if parts else ''}.")


def undo(conn: sqlite3.Connection, batch: str) -> int | None:
    """Take back a repair that was just opened by itself. Returns the item id, or None if this batch
    is something else."""
    with db.write(conn):
        repair = db.row(conn, "open_repair_in_batch", batch=batch)
        if repair is None:
            return None
        refuse_if_too_late(repair["opened_at"])
        db.run(conn, "cancel_repairs_in_batch", batch=batch)
        return repair["item_id"]


def finished(conn: sqlite3.Connection) -> list[dict]:
    """Past repairs, newest first, with how long each took."""
    return [{**dict(row), "took": how_long(row["opened_at"], row["closed_at"])}
            for row in db.rows(conn, "finished_repairs")]


def how_long(opened_at: str, closed_at: str) -> str:
    days = (as_date(closed_at) - as_date(opened_at)).days
    return plural(days, "day") if days else "Same day"
