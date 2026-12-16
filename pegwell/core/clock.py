"""The only place that knows today's date, so tests and demos can set it."""
from __future__ import annotations

import os
from datetime import date, datetime, timedelta

_fixed_today: date | None = None


def set_today(day: date | None) -> None:
    """Pretend today is `day`. Pass None to go back to the real date."""
    global _fixed_today
    _fixed_today = day


def today() -> date:
    if _fixed_today:
        return _fixed_today
    from_environment = os.environ.get("PEGWELL_TODAY")
    return date.fromisoformat(from_environment) if from_environment else date.today()


def now() -> datetime:
    """The current time, on whatever day today() says it is."""
    return datetime.combine(today(), datetime.now().time()).replace(microsecond=0)


def stamp() -> str:
    """The current time as text for the database."""
    return now().isoformat(sep=" ")


def days_from(start: date, count: int) -> list[date]:
    return [start + timedelta(days=n) for n in range(count)]
