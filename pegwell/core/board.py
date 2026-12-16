"""Says how each peg looks on a given day: in, partly out, out, late or in repair.

The board, the list view, the item page and the live updates all use these words,
so they can never disagree.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Collection
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from .. import db
from .availability import Booking, Stock, free_units, last_day_out
from .clock import days_from
from .stock import load_stock
from .words import long_date, near_day, plural

RULER_DAYS = 14


@dataclass(frozen=True)
class PegDay:
    free: int
    total: int
    state: str          # in, part, out, late or repair
    hanging: bool       # True when the drawing covers its outline
    tag: list[str]      # lines of the paper tag; empty when there is no tag
    label: str          # the full sentence a screen reader hears


def day_state(name: str, stock: Stock, day: date, today: date, show_names: bool) -> PegDay:
    """Everything a peg shows for one day."""
    free = free_units(stock, day, day, today)
    away = [b for b in stock.bookings if b.pickup <= day <= last_day_out(b, today)]
    late = [b for b in away if day == today and b.is_out and b.back < today]

    if late:
        state, tag = "late", _late_tag(late, today, show_names)
    elif free > 0 and stock.in_repair:
        state, tag = "repair", [f"{stock.in_repair} in repair"]
    elif free > 0:
        state, tag = ("in" if free == stock.total else "part"), []
    elif stock.usable <= 0:
        state, tag = "repair", ["In repair"]
    else:
        state, tag = "out", _out_tag(away, stock, day, today, show_names)

    label = f"{name}, {free} of {stock.total} free on {long_date(day)}."
    if tag:
        label += f" {', '.join(tag)}."
    return PegDay(free, stock.total, state, free > 0, tag, label)


def _late_tag(late: list[Booking], today: date, show_names: bool) -> list[str]:
    oldest = min(late, key=lambda b: b.back)
    how_late = f"{plural((today - oldest.back).days, 'day')} late"
    return [oldest.who, how_late] if show_names else ["Out", how_late]


def _out_tag(away: list[Booking], stock: Stock, day: date, today: date,
             show_names: bool) -> list[str]:
    if not away:
        return ["Being readied", f"free {near_day(next_free_day(stock, day, today), day)}"]
    soonest = min(away, key=lambda b: b.back)
    back = "back today" if soonest.back == day == today else f"back {near_day(soonest.back, day)}"
    if show_names:
        groups = {b.who for b in away}
        return [soonest.who if len(groups) == 1 else f"{len(groups)} groups", back]
    return ["Out", back]


def next_free_day(stock: Stock, day: date, today: date) -> date:
    for later in days_from(day + timedelta(days=1), 60):
        if free_units(stock, later, later, today) > 0:
            return later
    return day


def ruler_days(today: date) -> list[date]:
    return days_from(today, RULER_DAYS)


def board_data(conn: sqlite3.Connection, today: date, show_names: bool,
               only: Collection[int] | None = None) -> dict[int, list[dict]]:
    """Every peg for every day on the ruler, by item id."""
    stocks = load_stock(conn)
    return {
        item["id"]: [asdict(day_state(item["name"], stocks[item["id"]], day, today, show_names))
                     for day in ruler_days(today)]
        for item in db.rows(conn, "active_items")
        if only is None or item["id"] in only
    }


def summary(pegs: Collection[dict]) -> str:
    """ "9 of 12 items free." """
    return f"{sum(1 for p in pegs if p['free'] > 0)} of {len(pegs)} items free."
