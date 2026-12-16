"""Loads the bookings and repairs for items, ready for availability.py."""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from collections.abc import Collection

from .. import db
from .availability import Booking, Stock
from .words import as_date

HOLDING = ("waiting", "approved", "out")


def load_stock(conn: sqlite3.Connection, *, without_request: int | None = None,
               statuses: Collection[str] = HOLDING) -> dict[int, Stock]:
    """Stock for every item, by item id.

    `without_request` leaves one request out, for when we ask "could this one change?"
    """
    bookings: dict[int, list[Booking]] = defaultdict(list)
    for row in db.rows(conn, "open_bookings"):
        if row["request_id"] == without_request or row["status"] not in statuses:
            continue
        if row["quantity"] <= 0:
            continue
        bookings[row["item_id"]].append(Booking(
            pickup=as_date(row["pickup_date"]), back=as_date(row["return_date"]),
            quantity=row["quantity"], is_out=row["status"] == "out", who=row["who"],
            request_id=row["request_id"], status=row["status"]))

    in_repair: dict[int, int] = defaultdict(int)
    for row in db.rows(conn, "open_repairs"):
        in_repair[row["item_id"]] += row["quantity"]

    return {
        item["id"]: Stock(total=item["quantity"], bookings=tuple(bookings[item["id"]]),
                          in_repair=in_repair[item["id"]], cleaning_days=item["cleaning_days"])
        for item in db.rows(conn, "all_items")
    }
