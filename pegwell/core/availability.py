"""How many units of an item can be promised for a span of days.

The answer is the total, minus the units in repair, minus the busiest single day.
It is not the total minus every booking added together, because a table that comes
back on Saturday can go out again on Sunday.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class Booking:
    """Some units of one item, promised to one group from pickup through return."""
    pickup: date
    back: date
    quantity: int
    is_out: bool = False        # picked up and not yet fully returned
    who: str = ""
    request_id: int = 0
    status: str = "approved"


@dataclass(frozen=True)
class Stock:
    """Everything needed to work out how many units of one item are free."""
    total: int
    bookings: tuple[Booking, ...] = field(default_factory=tuple)
    in_repair: int = 0
    cleaning_days: int = 0

    @property
    def usable(self) -> int:
        return self.total - self.in_repair


def last_day_out(booking: Booking, today: date) -> date:
    """The last day the units are away. A late loan is still away today."""
    if booking.is_out and booking.back < today:
        return today
    return booking.back


def busiest_day(stock: Stock, start: date, end: date, today: date) -> int:
    """The most units in use on any one day from start through end.

    This is a sweep. Each booking adds its units on its first day and takes them away
    on the day after its last. Walking the changes in date order gives the number in
    use on every day, and we remember the highest.
    """
    changes: list[tuple[date, int]] = []
    for booking in stock.bookings:
        first = booking.pickup
        last = last_day_out(booking, today) + timedelta(days=stock.cleaning_days)
        if last < start or first > end:
            continue
        changes.append((max(first, start), booking.quantity))
        changes.append((last + ONE_DAY, -booking.quantity))

    # On a tie the negative number sorts first, so units back yesterday are free today.
    changes.sort()
    in_use = peak = 0
    for _day, change in changes:
        in_use += change
        peak = max(peak, in_use)
    return peak


def raw_free_units(item: Stock, start: date, end: date, today: date) -> int:
    """Free units, or a negative number when more is promised than we have."""
    # The new loan needs its own cleaning days before the next group's pickup.
    end_with_cleaning = end + timedelta(days=item.cleaning_days)
    return item.usable - busiest_day(item, start, end_with_cleaning, today)


def free_units(item: Stock, start: date, end: date, today: date) -> int:
    """How many units can be promised for every day from pickup through return."""
    return max(0, raw_free_units(item, start, end, today))


def is_conflict(item: Stock, start: date, end: date, today: date) -> bool:
    return raw_free_units(item, start, end, today) < 0


def nearest_windows(item: Stock, start: date, end: date, quantity: int, today: date,
                    count: int = 2, look_days: int = 60) -> list[tuple[date, date]]:
    """The closest spans of the same length with enough units free, nearest first."""
    length = end - start
    found: list[tuple[date, date]] = []
    for shift in range(1, look_days + 1):
        for first in (start - timedelta(days=shift), start + timedelta(days=shift)):
            if first < today or len(found) == count:
                continue
            if free_units(item, first, first + length, today) >= quantity:
                found.append((first, first + length))
    return found
