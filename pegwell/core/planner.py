"""Turns an event (kind, dates, people, place) into a list of what to borrow."""
from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass
from datetime import date

from .. import db
from .availability import free_units, nearest_windows
from .search import substitutes
from .stock import load_stock
from .words import date_range, plural

MOST_PEOPLE = 2000


@dataclass(frozen=True)
class Event:
    kind: str
    people: int
    outdoors: bool
    food: bool
    pickup: date
    back: date


def rule_applies(condition: str, event: Event) -> bool:
    return {
        "always": True,
        "outdoors": event.outdoors,
        "indoors": not event.outdoors,
        "food": event.food,
        "outdoors_food": event.outdoors and event.food,
    }[condition]


def amount_needed(rule: sqlite3.Row | dict, people: int, so_far: dict[int, int]) -> int:
    """Apply one rule. `so_far` holds the items already worked out."""
    number = rule["number"]
    if rule["formula"] == "per_people":
        return math.ceil(people / number)
    if rule["formula"] == "percent_of_people":
        # Multiply before dividing: 120 * 5 / 100 is exactly 6, with no rounding error.
        spaces = math.ceil(people * number / 100)
        return math.ceil(spaces / rule["places"])
    if rule["formula"] == "per_item":
        return math.ceil(so_far.get(rule["of_item_id"], 0) * number)
    return math.ceil(number)


def pull_list(conn: sqlite3.Connection, event: Event, today: date) -> list[dict]:
    """Every item the event needs, how many are free, why, and what to do if short."""
    stocks = load_stock(conn)
    items = db.rows(conn, "active_items")
    by_id = {item["id"]: item for item in items}
    so_far: dict[int, int] = {}
    plan: dict[int, dict] = {}
    for rule in db.rows(conn, "rules_for_event", event=event.kind):
        if not rule_applies(rule["condition"], event):
            continue
        needed = amount_needed(rule, event.people, so_far)
        # If two rules ask for the same item, the larger answer wins.
        if needed <= so_far.get(rule["item_id"], 0):
            continue
        so_far[rule["item_id"]] = needed
        free = free_units(stocks[rule["item_id"]], event.pickup, event.back, today)
        plan[rule["item_id"]] = {
            "id": rule["item_id"], "name": rule["name"], "slug": rule["slug"], "art": rule["art"],
            "needed": needed, "free": free, "owned": rule["owned"], "take": min(needed, free),
            "short": max(0, needed - free), "reason": rule["reason"], "fix": "",
            "source": rule["source"], "source_name": rule["source_name"],
            "source_url": rule["source_url"], "source_locator": rule["source_locator"],
        }
    for line in plan.values():
        if line["short"]:
            stand_ins = substitutes(by_id[line["id"]], items, stocks, event.pickup, event.back, today)
            # Suggest only things on the same shelf that the plan does not already need.
            same_shelf = [s for s in stand_ins if s["id"] not in plan
                          and by_id[s["id"]]["shelf_id"] == by_id[line["id"]]["shelf_id"]]
            line["fix"] = suggest_fix(line, stocks[line["id"]], event, today, same_shelf)
    return list(plan.values())


def suggest_fix(line: dict, stock, event: Event, today: date, stand_ins: list[dict]) -> str:
    """One practical way to close a shortfall."""
    if line["needed"] <= stock.usable:
        windows = nearest_windows(stock, event.pickup, event.back, line["needed"], today, count=1)
        if windows:
            count = "One is" if line["needed"] == 1 else f"All {line['needed']} are"
            return f"{count} free {date_range(*windows[0])}."
    if stand_ins:
        first = stand_ins[0]
        return f"Add up to {first['free']} of this instead: {first['name'].lower()}."
    return (f"The pool owns {line['owned']}. Borrow what is free and find "
            f"{plural(line['short'], 'more', 'more')} from your venue.")
