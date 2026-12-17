"""How often an item is borrowed, for the graph stewards see on its page.

One loan is one item that really went out on one request, dated by the day it left. A request that
was only approved, or a hand-out that was undone, does not count.
"""
from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import date, timedelta

from .. import db
from .words import as_date, plural, short_date

MONTHS, WEEKS = 6, 12
ENOUGH_LOANS = 3
WIDTH, HEIGHT = 600, 200


def popularity(conn: sqlite3.Connection, item_id: int, today: date) -> list[dict]:
    """Two graphs: six months by month, and twelve weeks by week."""
    items = [item["id"] for item in db.rows(conn, "active_items")]
    loans = [(row["item_id"], as_date(row["left_on"])) for row in db.rows(conn, "item_loans")]
    months, weeks = last_months(today), last_weeks(today)
    return [
        {"key": "months", "name": "6 months", **_graph(item_id, items, loans, months, today, f"{MONTHS} months"),
         "labels": [f"{day:%b}" for day in months], "names": [f"{day:%B}" for day in months]},
        {"key": "weeks", "name": "12 weeks", **_graph(item_id, items, loans, weeks, today, f"{WEEKS} weeks"),
         "labels": [f"{day:%b} {day.day}" if n % 3 == 0 else "" for n, day in enumerate(weeks)],
         "names": [f"Week of {short_date(day)}" for day in weeks]},
    ]


def last_months(today: date) -> list[date]:
    """The first day of this month and of the five before it, oldest first."""
    months = [today.replace(day=1)]
    while len(months) < MONTHS:
        months.insert(0, (months[0] - timedelta(days=1)).replace(day=1))
    return months


def last_weeks(today: date) -> list[date]:
    """The Sunday that starts this week and the eleven before it, oldest first."""
    sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    return [sunday - timedelta(weeks=n) for n in reversed(range(WEEKS))]


def _graph(item_id: int, items: list[int], loans: list[tuple[int, date]], starts: list[date],
           today: date, span: str) -> dict:
    """Count each item's loans between one start and the next. The last part ends today."""
    counts: dict[int, Counter] = {item: Counter() for item in items}
    for item, day in loans:
        if item in counts and starts[0] <= day <= today:
            counts[item][max(start for start in starts if start <= day)] += 1
    own = [counts[item_id][start] for start in starts] if item_id in counts else [0] * len(starts)
    average = [round(sum(c[start] for c in counts.values()) / len(items), 1) for start in starts]
    most = max(*own, *average, 1)
    return {"own": own, "average": average, "most": most, "total": sum(own),
            "sentence": sentence(sum(own), [sum(c.values()) for c in counts.values()], span),
            "line": line_through(own, most), "quiet_line": line_through(average, most)}


def sentence(total: int, totals: list[int], span: str) -> str:
    """ "Borrowed 7 times in 6 months. The 2nd most borrowed of 26 items." """
    times = f"Borrowed {plural(total, 'time')} in {span}." if total else f"Not borrowed in {span}."
    if total < ENOUGH_LOANS:
        return f"{times} That is not enough history to show a pattern yet."
    place, tied = 1 + sum(other > total for other in totals), totals.count(total) > 1
    rank = "most" if place == 1 else f"{ordinal(place)} most"
    return f"{times} {'Tied for the' if tied else 'The'} {rank} borrowed of {len(totals)} items."


def ordinal(number: int) -> str:
    """1st, 2nd, 3rd, 4th, and 11th to 13th."""
    last = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{'th' if number % 100 in (11, 12, 13) else last}"


def line_through(counts: list[float], most: float) -> dict:
    """SVG paths: finished parts in one line, the unfinished last part by itself, and the dots.
    Each point sits in the middle of its column, so it lines up with the labels under it."""
    column = WIDTH / len(counts)
    points = [f"{round((n + 0.5) * column, 1)} {round(HEIGHT - 10 - (HEIGHT - 20) * count / most, 1)}"
              for n, count in enumerate(counts)]
    return {"done": "M" + "L".join(points[:-1]), "now": f"M{points[-2]}L{points[-1]}",
            "dots": "".join(f"M{point}h0" for point in points)}
