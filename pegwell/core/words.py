"""Turns dates and counts into the plain words used across the site."""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date


def plural(count: int, one: str, many: str | None = None) -> str:
    """plural(1, "item") is "1 item"; plural(3, "item") is "3 items"."""
    return f"{count} {one if count == 1 else many or one + 's'}"


def long_date(day: date | str) -> str:
    day = as_date(day)
    return f"{day:%A}, {day:%B} {day.day}"


def short_date(day: date | str) -> str:
    day = as_date(day)
    return f"{day:%B} {day.day}"


def date_range(start: date | str, end: date | str) -> str:
    start, end = as_date(start), as_date(end)
    if start == end:
        return long_date(start)
    if start.month == end.month and start.year == end.year:
        return f"{short_date(start)} to {end.day}"
    return f"{short_date(start)} to {short_date(end)}"


def near_day(day: date, seen_from: date) -> str:
    """A weekday name when it is close enough to be clear, otherwise the date."""
    return f"{day:%A}" if 0 <= (day - seen_from).days < 7 else short_date(day)


def as_date(day: date | str) -> date:
    return day if isinstance(day, date) else date.fromisoformat(str(day)[:10])


def join_words(words: list[str]) -> str:
    """["a", "b", "c"] becomes "a, b and c"."""
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"


def count_of(quantity: int, name: str) -> str:
    """ "5 folding tables" from 5 and "Folding table". A size at the end, such as "10 by 10", is left off."""
    name = re.sub(r"\s\d.*$", "", name)
    # "PA speaker" keeps its capitals. Other names are ordinary words in the middle of a sentence.
    name = name if name[:2].isupper() else name[:1].lower() + name[1:]
    if quantity != 1 and not name.endswith("s"):
        if re.search(r"[^aeiou]y$", name):
            name = f"{name[:-1]}ies"
        else:
            name += "es" if re.search(r"(ch|sh|x)$", name) else "s"
    return f"{quantity} {name}"


def list_items(lines: Iterable, amount: str = "quantity") -> str:
    """ "5 folding tables and 60 folding chairs". With amount="still_out", only what is not back yet."""
    return join_words([count_of(line[amount], line["name"]) for line in lines if line[amount]])
