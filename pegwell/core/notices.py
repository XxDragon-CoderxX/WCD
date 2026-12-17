"""Short messages for one person or for every steward, and the waitlist that sends some."""
from __future__ import annotations

import sqlite3
from datetime import date

from .. import db
from .availability import free_units
from .clock import stamp
from .stock import load_stock
from .words import as_date, date_range


def tell(conn: sqlite3.Connection, user_id: int, text: str, link: str = "") -> None:
    db.run(conn, "add_notice", user_id=user_id, text=text, link=link, at=stamp())


def tell_stewards(conn: sqlite3.Connection, text: str, link: str = "/dashboard") -> None:
    for steward in db.rows(conn, "stewards"):
        tell(conn, steward["id"], text, link)


def check_waitlist(conn: sqlite3.Connection, today: date) -> None:
    """Tell people whose item has come free. Call this after anything that frees stock."""
    waiting = db.rows(conn, "open_waitlist", today=today.isoformat())
    if not waiting:
        return
    stocks = load_stock(conn)
    for person in waiting:
        pickup, back = as_date(person["pickup_date"]), as_date(person["return_date"])
        if free_units(stocks[person["item_id"]], pickup, back, today) >= person["quantity"]:
            tell(conn, person["user_id"],
                 f"{person['name']} is free for {date_range(pickup, back)}. Reserve it soon.",
                 f"/items/{person['slug']}?from={pickup}&to={back}")
            db.run(conn, "mark_waitlist_told", id=person["id"], at=stamp())
