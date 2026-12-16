"""Turns dates and counts into the plain words used across the site."""
from __future__ import annotations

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
