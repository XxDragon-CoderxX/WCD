"""Answers questions about the things in the shed: how heavy, how big, how many are free and when.

Nothing is made up. Each sentence is filled in from the item's own row and from availability.py.
"""
from __future__ import annotations

import re
import sqlite3
from datetime import date, timedelta

from .availability import Stock, free_units
from .board import day_state, next_free_day
from .words import date_range, long_date, plural

# What a question is about, in the order they are tried. Each pattern is looked for in plain lower case.
KINDS = [
    ("popular", r"\bpopular|how often|most borrowed"),
    ("weight", r"\bheavy|\bweigh(s|ing)?\b|how much does .* weigh|\bpounds?\b|\blbs?\b"),
    ("weight", r"(?<!canopy )\bweight\b"),
    ("car", r"\b(car|trunk|van|truck bed|vehicle)\b"),
    ("carry", r"\bcarry|\blift\b|how many people does it take"),
    ("parts", r"come[s]? with|\binclude[sd]?\b|\baccessor|\bbatter(y|ies)\b|\bcables?\b"),
    ("cleaning", r"\bclean(ing|ed)?\b|between loans"),
    ("condition", r"\bcondition\b|\btips?\b|\bcareful\b|\bnotes?\b|know about"),
    ("owned", r"how many .*\b(own|have|total|altogether)\b"),
    ("free", r"\bfree\b|\bavailab|\bin stock\b|\bleft\b|\bwho has\b|where (is|are|s)\b|when .*\bback\b|how many|\bout (today|now|right)\b|can i (get|have|borrow|reserve|rent)"),
    ("size", r"how (big|tall|wide|large|much does .* hold)|how long (is|are)\b|\bsize|\bdimensions?\b|\bcapacity\b|\bmeasure"),
]
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]

DAY_WORDS = (r"\b(today|tonight|now|tomorrow|this|next|week|weekend|free|available|" + "|".join(f"{d}s?|{d[:3]}" for d in WEEKDAYS)
             + "|" + "|".join(f"{m}|{m[:3]}" for m in MONTHS) + r")\b|\d+(st|nd|rd|th)?")


def kind_of(question: str) -> str:
    """ "How heavy is it?" gives "weight". An empty string means no fact was asked for."""
    text = question.lower()
    return next((kind for kind, pattern in KINDS if re.search(pattern, text)), "")


def days_in(question: str, today: date) -> tuple[date, date] | None:
    """The day or days a question names: "tomorrow", "Saturday", "this weekend", "December 20" or "12/20"."""
    text = question.lower()
    if re.search(r"\b(today|tonight|now)\b", text):
        return today, today
    if "tomorrow" in text:
        return today + timedelta(days=1), today + timedelta(days=1)
    if "weekend" in text:
        saturday = today + timedelta(days=(5 - today.weekday()) % 7)
        return saturday, saturday + timedelta(days=1)
    if "next week" in text:
        monday = today + timedelta(days=7 - today.weekday())
        return monday, monday + timedelta(days=6)
    for number, name in enumerate(WEEKDAYS):
        if re.search(rf"\b{name[:3]}({name[3:]})?s?\b", text):
            day = today + timedelta(days=(number - today.weekday()) % 7)
            return day, day
    named = re.search(rf"\b({'|'.join(m[:3] for m in MONTHS)})[a-z]*\.? (\d{{1,2}})\b", text)
    numbers = re.search(r"\b(\d{1,2})/(\d{1,2})\b", text)
    if named:
        return _next_time(next(n for n, m in enumerate(MONTHS, 1) if m.startswith(named[1])), int(named[2]), today)
    return _next_time(int(numbers[1]), int(numbers[2]), today) if numbers else None


def _next_time(month: int, day: int, today: date) -> tuple[date, date] | None:
    for year in (today.year, today.year + 1):
        try:
            found = date(year, month, day)
        except ValueError:
            continue
        if found >= today:
            return found, found
    return None


def fact(kind: str, item: sqlite3.Row) -> str:
    """One sentence from the item's own row."""
    name = item["name"]
    cleaning = f"{plural(item['cleaning_days'], 'cleaning day')} after each loan" if item["cleaning_days"] else "no cleaning days, so it is ready the next day"
    return {
        "weight": f"{name}: {item['weight']}. {_carriers(item)}",
        "carry": f"{name}: {_carriers(item)} It weighs {item['weight']}.",
        "car": f"{name}: {'yes, it fits' if item['fits_in_car'] else 'no, it does not fit'} in a car. Size: {item['size']}.",
        "parts": f"{name} comes with: {(item['included'] or 'nothing extra').replace(';', ',').lower()}.",
        "cleaning": f"{name} has {cleaning}.",
        "condition": f"{name}: {item['notes'] or 'nothing special to know.'}",
        "size": f"{name}: {item['size'].replace(';', ',')}.",
    }[kind]


def _carriers(item: sqlite3.Row) -> str:
    return f"It takes {plural(item['carriers'], 'person', 'people')} to carry one."


def availability(item: sqlite3.Row, stock: Stock, days: tuple[date, date], today: date, show_names: bool) -> str:
    """How many are free, and if none are, why not and when the next one is."""
    start, end = days
    free = free_units(stock, start, end, today)
    when = f"on {long_date(start)}" if start == end else date_range(start, end)
    if start == end == today:
        when = f"today, {long_date(start)}"
    if free:
        return f"{item['name']}: {free} of {item['quantity']} free {when}."
    tag = day_state(item["name"], stock, start, today, show_names).tag
    text = f"{item['name']}: none free {when}."
    if start == end and tag:
        text += f" {', '.join(tag)}."
    later = next_free_day(stock, start, today)
    return f"{text} The next day with one free is {long_date(later)}." if later > start else text
