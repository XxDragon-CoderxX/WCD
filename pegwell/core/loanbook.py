"""Every loan in the shed, sorted into the lists stewards ask for. The dashboard counts these lists,
so a number on a card and the page behind it can never disagree.

A request can hold several items. Work is counted by request, because one group picks everything up
at once. Loans that are out are counted by item, because each item is one thing lent.
"""
from __future__ import annotations

import sqlite3
from datetime import date

from .. import db
from .dashboard import is_away
from .reservations import get_lines
from .words import as_date, plural

SHOWS = {"all": "All", "out": "Out", "late": "Late", "going-out": "Going out", "coming-back": "Coming back",
         "handed-out": "Handed out", "checked-in": "Checked in", "past": "Past"}
# The lists that can also be asked about another day.
BY_DAY = ("out", "going-out", "coming-back", "handed-out", "checked-in")
BY_ITEM = ("out",)


def loans_shown(conn: sqlite3.Connection, show: str, day: date, today: date, who: str = "",
                by_group: bool = False) -> list[dict]:
    """The loans in one list, each with its lines and the one thing a steward can do with it."""
    rows = {row["id"]: row for row in db.rows(conn, "every_request")}
    if show == "out":
        found = [(rows[line["request_id"]], line["item_id"]) for line in db.rows(conn, "lines_around")
                 if is_away(line, day, today)]
    else:
        moved = {"handed-out": "handed_out_on", "checked-in": "checked_in_on"}.get(show)
        on_day = {row["id"] for row in db.rows(conn, moved, day=day.isoformat())} if moved else set()
        found = [(row, None) for row in rows.values()
                 if (row["id"] in on_day if moved else is_in(row, show, day.isoformat(), today.isoformat()))]
    loans = [_with_lines(conn, row, item, today) for row, item in found if who in ("", row["who"])]
    newest_first = show in ("all", "past")
    loans.sort(key=lambda loan: (loan["request"]["pickup_date"], loan["request"]["id"]) if newest_first else
               (loan["request"]["return_date"], loan["request"]["id"]), reverse=newest_first)
    if by_group:
        loans.sort(key=lambda loan: loan["request"]["who"])
    return loans


def is_in(row: sqlite3.Row, show: str, day: str, today: str) -> bool:
    """Is this request in the list? Dates as text sort the same way as dates."""
    status, pickup, back = row["status"], row["pickup_date"], row["return_date"]
    if show == "all":
        return True
    if show == "late":
        return status == "out" and back < today
    if show == "going-out":
        # Today's list also holds groups that were due earlier and have not come yet.
        return status == "approved" and (pickup <= today <= back if day == today else pickup == day)
    if show == "coming-back":
        return status == "out" and (back <= today if day == today else back == day)
    return status in ("returned", "declined", "cancelled") or (status != "out" and back < today)


def _with_lines(conn: sqlite3.Connection, row: sqlite3.Row, item: int | None, today: date) -> dict:
    lines = [line for line in get_lines(conn, row["id"]) if item in (None, line["item_id"])]
    late = max(0, (today - as_date(row["return_date"])).days)
    return {"request": row, "lines": lines, "key": f"{row['id']}-{item}" if item else str(row["id"]),
            "days_late": late if row["status"] == "out" else 0, "action": next_step(row, today, item is None)}


def next_step(row: sqlite3.Row, today: date, is_whole: bool) -> str:
    """What a steward can do with this loan now. One item alone can come back, but not go out."""
    if row["status"] == "out":
        return "check-in"
    if not is_whole:
        return ""
    if row["status"] == "waiting":
        return "decide"
    is_due = row["status"] == "approved" and row["pickup_date"] <= today.isoformat() <= row["return_date"]
    return "hand-out" if is_due else ""


def how_many(show: str, loans: list[dict]) -> str:
    """ "7 loans out to 4 groups, 71 units in all." """
    count = len(loans)
    if show == "out" and count:
        groups = len({loan["request"]["user_id"] for loan in loans})
        units = sum(line["still_out"] or line["quantity"] for loan in loans for line in loan["lines"])
        return (f"{plural(count, 'loan')} to {plural(groups, 'group')}, {plural(units, 'unit')} in all. "
                "Each item counts as one loan.")
    word = {"going-out": "pickup", "handed-out": "pickup", "coming-back": "return", "checked-in": "return",
            "late": "late return"}.get(show, "request")
    return f"{plural(count, word)}."
