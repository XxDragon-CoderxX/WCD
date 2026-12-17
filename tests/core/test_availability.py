"""The required table from section 8.1 of the spec, and a check against a simpler method."""
import random
from datetime import date, timedelta

import pytest

from pegwell import db
from pegwell.core.availability import (Booking, Stock, free_units, is_conflict, last_day_out,
                                       nearest_windows, raw_free_units)

EARLY = date(2027, 4, 1)


def april(day):
    return date(2027, 4, day)


def tables(repair=0, cleaning=0, choir_out=False):
    return Stock(12, (
        Booking(april(16), april(17), 5, is_out=choir_out, who="Choir"),
        Booking(april(17), april(18), 4, who="Food pantry"),
        Booking(april(19), april(20), 8, who="Scouts"),
    ), in_repair=repair, cleaning_days=cleaning)


@pytest.mark.parametrize("stock, start, end, expected", [
    (tables(), 16, 20, 3),
    (tables(), 18, 18, 8),
    (tables(), 18, 19, 4),
    (tables(), 21, 22, 12),
    (tables(repair=2), 16, 20, 1),
    (tables(cleaning=1), 16, 20, 0),
    (tables(cleaning=1), 21, 22, 4),
])
def test_required_values(stock, start, end, expected):
    assert free_units(stock, april(start), april(end), EARLY) == expected


def test_late_loan_causes_a_conflict():
    stock = tables(choir_out=True)
    assert raw_free_units(stock, april(20), april(20), april(20)) == -1
    assert free_units(stock, april(20), april(20), april(20)) == 0
    assert is_conflict(stock, april(20), april(20), april(20))


def count_day_by_day(stock, start, end, today):
    """The slow, obvious method: look at every day and count what is in use."""
    worst = 0
    day = start
    while day <= end + timedelta(days=stock.cleaning_days):
        used = sum(b.quantity for b in stock.bookings
                   if b.pickup <= day <= last_day_out(b, today) + timedelta(days=stock.cleaning_days))
        worst = max(worst, used)
        day += timedelta(days=1)
    return stock.total - stock.in_repair - worst


def test_matches_day_by_day_count_on_1000_random_cases():
    rng = random.Random(1227)
    for _case in range(1000):
        bookings = []
        for _ in range(rng.randint(0, 9)):
            pickup = EARLY + timedelta(days=rng.randint(-15, 30))
            bookings.append(Booking(pickup, pickup + timedelta(days=rng.randint(0, 7)),
                                    rng.randint(1, 9), is_out=rng.random() < 0.3))
        stock = Stock(rng.randint(0, 30), tuple(bookings), rng.randint(0, 4), rng.randint(0, 3))
        start = EARLY + timedelta(days=rng.randint(0, 25))
        end = start + timedelta(days=rng.randint(0, 8))
        today = EARLY + timedelta(days=rng.randint(0, 10))
        assert raw_free_units(stock, start, end, today) == count_day_by_day(stock, start, end, today)


def test_nearest_windows_are_free_and_never_in_the_past():
    stock = tables()
    windows = nearest_windows(stock, april(19), april(20), 12, april(16))
    assert windows == [(april(21), april(22)), (april(22), april(23))]


def test_the_demo_never_lent_more_than_the_shed_has(demo, today):
    """Every day from the first demo loan to the last, by adding up the loans one by one."""
    from datetime import timedelta
    from pegwell.seed import DEMO_LOANS
    items = {item["slug"]: item for item in db.rows(demo, "all_items")}
    assert sum(loan.status == "returned" for loan in DEMO_LOANS) >= 50
    assert sum(loan.status == "approved" and 14 <= loan.pickup <= 56 for loan in DEMO_LOANS) >= 5
    for day in range(min(loan.pickup for loan in DEMO_LOANS), 61):
        for slug, item in items.items():
            rest = item["cleaning_days"]
            used = sum(loan.lines.get(slug, 0) for loan in DEMO_LOANS if loan.status != "waiting"
                       and loan.pickup <= day <= (max(loan.back, 0) if loan.status == "out" else loan.back) + rest)
            assert used <= item["quantity"], (slug, today + timedelta(days=day))
