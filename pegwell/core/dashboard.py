"""Works out every number on the two dashboards. Each one comes from the database, never a guess.

"Out now" comes from the ledger of movements. A day in the past uses the days items really left and
came back. A day ahead uses the dates of approved loans.
"""
from __future__ import annotations

import sqlite3
from collections import Counter
from collections.abc import Sequence
from datetime import date, timedelta

from .. import db
from .availability import Stock, free_units
from .clock import days_from
from .stock import load_stock
from .words import as_date, plural

DAYS_BEFORE, LINE_DAYS, STRIP_DAYS = 5, 14, 60
STEPS = ("Sent", "Approved", "Picked up", "Hung back")
STEP_NOW = {"waiting": 0, "approved": 1, "out": 2, "returned": 3}


def is_away(line: sqlite3.Row, day: date, today: date) -> bool:
    """Was, is or will this item of this loan be away on that day?"""
    day_text = day.isoformat()
    if day == today:
        return line["still_out"] > 0
    if day > today:
        is_coming = line["status"] == "approved" and line["pickup_date"] <= day_text
        return (is_coming or line["still_out"] > 0) and day_text <= line["return_date"]
    if line["left_on"] is None or line["status"] == "approved" or day_text < line["left_on"]:
        return False
    return line["still_out"] > 0 or day_text <= line["came_back_on"]


def loans_by_day(conn: sqlite3.Connection, today: date) -> list[dict]:
    """Loans out on each day, from five days before today to the end of the strip. One query gets
    every loan, and each day is then counted from the same rows."""
    lines = db.rows(conn, "lines_around")
    # A loan with three items is still one pickup and one return.
    trips = {line["request_id"]: (line["pickup_date"], line["return_date"]) for line in lines}
    pickups, returns = Counter(first for first, _ in trips.values()), Counter(last for _, last in trips.values())
    return [{"day": day, "count": sum(is_away(line, day, today) for line in lines),
             "pickups": pickups[day.isoformat()], "returns": returns[day.isoformat()]}
            for day in days_from(today - timedelta(days=DAYS_BEFORE), DAYS_BEFORE + STRIP_DAYS)]


def where_is(stock: Stock, today: date) -> str:
    """One kind of item today: all here, some out, or all out ("gone")."""
    free = free_units(stock, today, today, today)
    return "here" if free == stock.total else "some" if free else "gone"


def where_everything_is(conn: sqlite3.Connection, today: date) -> dict[str, int]:
    """How many kinds of item are all here, partly out, or all out, counted like today's board."""
    stocks = load_stock(conn)
    counts = {"here": 0, "some": 0, "gone": 0}
    for item in db.rows(conn, "active_items"):
        counts[where_is(stocks[item["id"]], today)] += 1
    total = sum(counts.values())
    return {**counts, "total": total, "free": total - counts["gone"]}


def steward_numbers(conn: sqlite3.Connection, today: date, going_out: int, coming_back: int,
                    late: int) -> dict:
    """The panels around the work list. The list itself gives its own lengths."""
    out = db.row(conn, "out_now")
    every_day = loans_by_day(conn, today)
    days, strip = every_day[:LINE_DAYS], every_day[DAYS_BEFORE:]
    handed_out = len(db.rows(conn, "handed_out_on", day=today.isoformat()))
    checked_in = len(db.rows(conn, "checked_in_on", day=today.isoformat()))
    return {
        "out": {"lines": out["lines"], "groups": out["groups"], "units": out["units"], "late": late},
        "days": days, "strip": strip,
        "most": max(day["count"] for day in days), "strip_most": max(day["count"] for day in strip),
        "line": smooth_line([day["count"] for day in days]),
        "where": where_everything_is(conn, today),
        "meters": [{"key": "out", "name": "Handed out", "show": "handed-out", "done": handed_out, "all": handed_out + going_out},
                   {"key": "in", "name": "Checked in", "show": "checked-in", "done": checked_in, "all": checked_in + coming_back}],
    }


def smooth_line(counts: Sequence[int], width: int = 300, height: int = 56) -> dict:
    """An SVG path through the counts, and where today's mark goes. The highest count sits at the top."""
    most = max(counts) or 1
    points = [(round(n * width / (len(counts) - 1), 1), round(height - 6 - (height - 12) * count / most, 1))
              for n, count in enumerate(counts)]
    path = f"M{points[0][0]} {points[0][1]}"
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        middle = round((x1 + x2) / 2, 1)
        path += f"C{middle} {y1} {middle} {y2} {x2} {y2}"
    return {"path": path, "today": points[DAYS_BEFORE][0]}


def summary_for_steward(waiting: int, late: int) -> str:
    """ "3 requests are waiting for you, and 1 return is late." """
    first = (f"{plural(waiting, 'request')} {'is' if waiting == 1 else 'are'} waiting for you"
             if waiting else "No requests are waiting")
    second = f"{plural(late, 'return')} {'is' if late == 1 else 'are'} late" if late else "nothing is late"
    return f"{first}, and {second}."


# ---------- The borrower's side ----------

def borrower_numbers(conn: sqlite3.Connection, user_id: int, loans: list[dict], today: date) -> dict:
    """`loans` holds each request the person may see, with its lines."""
    out = sorted((loan for loan in loans if loan["request"]["status"] == "out"),
                 key=lambda loan: (loan["request"]["return_date"], loan["request"]["id"]))
    for loan in out:
        loan["time"] = time_left(loan["request"], today)
    saturday = next_saturday(today)
    known = db.rows(conn, "borrowed_before", user_id=user_id)
    return {
        "next_back": out[0] if out else None,
        "have": [{"line": line, "time": loan["time"], "back": loan["request"]["return_date"]}
                 for loan in out for line in loan["lines"] if line["still_out"]],
        "followed": followed_request(loans, today),
        "is_new": not known,
        "again": free_then(conn, known or db.rows(conn, "popular_items"), saturday, today),
        "saturday": saturday,
    }


def time_left(request: sqlite3.Row, today: date) -> dict:
    """Days left, days late, and the share of the loan still to go, for a ring."""
    pickup, back = as_date(request["pickup_date"]), as_date(request["return_date"])
    left, length = (back - today).days, (back - pickup).days + 1
    if left < 0:
        return {"left": 0, "late": -left, "share": 100, "text": f"{plural(-left, 'day')} late"}
    # The last day still shows a small part, so the ring never looks broken.
    share = min(100, round(100 * (left + 0.25) / length))
    return {"left": left, "late": 0, "share": share,
            "text": "Last day" if left == 0 else f"{plural(left, 'day')} left"}


def followed_request(loans: list[dict], today: date) -> dict | None:
    """The request to show as four steps: the next one coming up, or else the newest one out."""
    ahead = [loan for loan in loans if loan["request"]["status"] in ("waiting", "approved")
             and loan["request"]["return_date"] >= today.isoformat()]
    ahead.sort(key=lambda loan: (loan["request"]["pickup_date"], loan["request"]["id"]))
    others = [loan for status in ("out", "returned") for loan in reversed(loans)
              if loan["request"]["status"] == status]
    found = (ahead or others or [None])[0]
    if found is None:
        return None
    now = STEP_NOW[found["request"]["status"]]
    return {**found, "now": now, "steps": [
        {"name": name, "state": "done" if n < now else "now" if n == now else "next"}
        for n, name in enumerate(STEPS)]}


def free_then(conn: sqlite3.Connection, items: Sequence[sqlite3.Row], day: date, today: date) -> list[dict]:
    stocks = load_stock(conn)
    return [{"item": item, "free": free_units(stocks[item["id"]], day, day, today)} for item in items]


def next_saturday(today: date) -> date:
    """Most borrowing is for a weekend. On a Saturday this is the one after."""
    return today + timedelta(days=(5 - today.weekday()) % 7 or 7)


def summary_for_borrower(numbers: dict, today: date) -> str:
    """The one thing that matters most now: late, due today, coming up, or nothing yet."""
    have = numbers["have"]
    late = sum(1 for thing in have if thing["time"]["late"])
    due = sum(1 for thing in have if not thing["time"]["late"] and not thing["time"]["left"])
    if late:
        return f"{plural(late, 'thing')} {'is' if late == 1 else 'are'} late. Please bring {'it' if late == 1 else 'them'} back."
    if due:
        return f"{plural(due, 'thing')} {'is' if due == 1 else 'are'} due back today."
    if have:
        return f"Nothing is due back until {as_date(have[0]['back']):%A}."
    if numbers["followed"] and numbers["followed"]["now"] < 2:
        what = "approved" if numbers["followed"]["now"] else "waiting for the steward"
        return f"Your next request is {what}."
    return "Nothing borrowed yet. See what is free this weekend." if numbers["is_new"] else "Nothing is out right now."
