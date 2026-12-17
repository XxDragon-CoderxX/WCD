"""Finds items by name with room for typing mistakes, and suggests substitutes."""
from __future__ import annotations

import re
import sqlite3
from collections.abc import Sequence
from datetime import date

from .availability import Stock, free_units


# What people call things, by drawing name, so a new item with the same drawing is found too.
ALSO_CALLED = {
    "canopy": "tent shade gazebo", "umbrella": "shade", "chair": "seat", "speaker": "sound music",
    "megaphone": "bullhorn", "projector": "movie film", "screen": "movie film", "cord-reel": "extension",
    "first-aid": "medical bandage", "lantern": "light lamp", "drink-cooler": "water", "ice-chest": "cooler",
    "coffee-urn": "tea", "hand-truck": "dolly cart", "wagon": "cart", "clothing-rack": "clothes coats",
    "storage-bin": "box tote",
}


def edit_distance(a: str, b: str) -> int:
    """The fewest single-letter changes that turn one word into the other.

    Letters can be added, removed, swapped for another, or traded with their neighbor.
    `table[i][j]` holds the answer for the first i letters of a and first j of b.
    """
    table = [[i + j if i == 0 or j == 0 else 0 for j in range(len(b) + 1)]
             for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            change = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(table[i - 1][j] + 1, table[i][j - 1] + 1, table[i - 1][j - 1] + change)
            neighbors_traded = i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]
            if neighbors_traded:
                table[i][j] = min(table[i][j], table[i - 2][j - 2] + 1)
    return table[-1][-1]


def mistakes_allowed(word: str) -> int:
    if len(word) < 4:
        return 0
    return 1 if len(word) <= 6 else 2


def words_in(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def word_matches(typed: str, word: str) -> bool:
    """True if the word starts with what was typed, or is close enough to be a typo."""
    if word.startswith(typed):
        return True
    allowed = mistakes_allowed(typed)
    return allowed > 0 and edit_distance(typed, word) <= allowed


def other_names(typed: str) -> list[str]:
    """What the shed calls something people know by another name: "tent" gives "canopy"."""
    return [part for art, names in ALSO_CALLED.items() if typed in names.split() for part in art.split("-")]


def matches(query: str, item: sqlite3.Row | dict) -> bool:
    """Every word typed must match a word in the item's name, shelf or drawing name."""
    known = words_in(f"{item['name']} {item['shelf']} {item['art']} "
                     f"{ALSO_CALLED.get(item['art'], '')}")
    return all(any(word_matches(typed, word) for word in known) for typed in words_in(query))


def best_match(query: str, items: Sequence[sqlite3.Row | dict]) -> sqlite3.Row | dict | None:
    """The one item a short search most likely means. A word in the name beats a near miss."""
    typed = words_in(query)
    if len("".join(typed)) < 2:
        return None

    def rank(item) -> tuple[bool, bool]:
        own = words_in(item["name"])
        known = own + ALSO_CALLED.get(item["art"], "").split()
        return (not all(any(word.startswith(t) for word in own) for t in typed),
                not all(any(word.startswith(t) for word in known) for t in typed))
    found = [item for item in items if matches(query, item)]
    return min(found, key=rank, default=None)


def substitutes(item: sqlite3.Row | dict, others: Sequence[sqlite3.Row | dict],
                stocks: dict[int, Stock], start: date, end: date, today: date,
                count: int = 3) -> list[dict]:
    """Free items that could stand in: same shelf first, then closest size, then most free."""
    options = []
    for other in others:
        free = free_units(stocks[other["id"]], start, end, today)
        if other["id"] == item["id"] or free == 0 or not other["active"]:
            continue
        rank = (other["shelf_id"] != item["shelf_id"], abs(other["bulk"] - item["bulk"]), -free)
        options.append((rank, {"id": other["id"], "name": other["name"], "slug": other["slug"],
                               "art": other["art"], "free": free}))
    options.sort(key=lambda option: option[0])
    return [option for _rank, option in options[:count]]
