"""Makes and changes reservations. Every check and save happens in one transaction."""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from .. import db
from .availability import Stock, busiest_day, free_units, raw_free_units
from .clock import stamp
from .decisions import record
from .errors import AlreadyDone, NotEnough, Problem, Shortage
from .notices import check_waitlist, tell, tell_stewards
from .stock import load_stock
from .words import as_date, date_range, long_date

FARTHEST_DAYS = 365
LONGEST_LOAN_DAYS = 30


def check_dates(pickup: date, back: date, today: date) -> None:
    """Refuse dates that make no sense, and say what to change."""
    if back < pickup:
        raise Problem("The return date is before the pickup date. Choose a later return date.")
    if pickup < today:
        raise Problem("The pickup date has passed. Choose today or later.")
    if (back - pickup).days >= LONGEST_LOAN_DAYS:
        raise Problem(f"Loans can last up to {LONGEST_LOAN_DAYS} days. Choose an earlier return date.")
    if (pickup - today).days > FARTHEST_DAYS:
        raise Problem("You can reserve up to one year ahead. Choose an earlier pickup date.")


def use_form_key(conn: sqlite3.Connection, key: str, result: str) -> None:
    """Stop a double tap. The second copy of a form gets the first one's answer."""
    if not key:
        return
    if db.run(conn, "use_form_key", key=key, result=result, at=stamp()).rowcount == 0:
        raise AlreadyDone(str(db.value(conn, "form_key_result", key=key)))


def find_shortages(conn: sqlite3.Connection, lines: dict[int, int], pickup: date, back: date,
                   today: date, stocks: dict[int, Stock] | None = None) -> list[Shortage]:
    """Every item on the list that does not have enough free units."""
    stocks = stocks or load_stock(conn)
    short = []
    for item_id, wanted in lines.items():
        item = db.row(conn, "item_by_id", id=item_id)
        if item is None or not item["active"]:
            raise Problem("One of these items is no longer lent out. Remove it and try again.")
        free = free_units(stocks[item_id], pickup, back, today)
        if wanted > free:
            short.append(Shortage(item_id, item["name"], wanted, free))
    return short


def reserve(conn: sqlite3.Connection, user_id: int, lines: dict[int, int], pickup: date,
            back: date, purpose: str, today: date, form_key: str = "") -> int:
    """Save the whole list as one request, or save nothing and say what fell short."""
    if not lines or any(quantity < 1 for quantity in lines.values()):
        raise Problem("There is nothing to reserve. Add at least one item.")
    check_dates(pickup, back, today)
    try:
        with db.write(conn):
            use_form_key(conn, form_key, "")
            shortages = find_shortages(conn, lines, pickup, back, today)
            if shortages:
                raise NotEnough(shortages)
            request_id = _save_request(conn, user_id, lines, pickup, back, purpose)
            if form_key:
                db.run(conn, "set_form_key_result", key=form_key, result=str(request_id))
            return request_id
    except NotEnough as problem:
        _remember_turned_away(conn, problem.shortages, pickup, back)
        raise


def _save_request(conn: sqlite3.Connection, user_id: int, lines: dict[int, int],
                  pickup: date, back: date, purpose: str) -> int:
    request_id = db.run(conn, "add_request", user_id=user_id, purpose=purpose.strip()[:200],
                        pickup=pickup.isoformat(), back=back.isoformat(), status="waiting",
                        at=stamp(), decided_by=None).lastrowid
    for item_id, quantity in lines.items():
        db.run(conn, "add_request_line", request_id=request_id, item_id=item_id, quantity=quantity)
    who = get_request(conn, request_id)["who"]
    tell_stewards(conn, f"{who} asked to borrow for {date_range(pickup, back)}.")
    return request_id


def _remember_turned_away(conn: sqlite3.Connection, shortages: list[Shortage],
                          pickup: date, back: date) -> None:
    """Keep a note of what people could not get, for the Insights page."""
    with db.write(conn):
        for s in shortages:
            db.run(conn, "add_turned_away", item_id=s.item_id, pickup=pickup.isoformat(),
                   back=back.isoformat(), short=s.short, at=stamp())


def get_request(conn: sqlite3.Connection, request_id: int) -> sqlite3.Row:
    found = db.row(conn, "request_by_id", id=request_id)
    if found is None:
        raise Problem("That request is no longer here. Go back and choose another.")
    return found


def get_lines(conn: sqlite3.Connection, request_id: int) -> list[sqlite3.Row]:
    return db.rows(conn, "request_lines", request_id=request_id)


def items_in(conn: sqlite3.Connection, request_id: int) -> list[int]:
    return [line["item_id"] for line in get_lines(conn, request_id)]


def may_use(conn: sqlite3.Connection, request: sqlite3.Row, user_id: int) -> bool:
    """A loan belongs to the person who asked, and to confirmed members of the same group."""
    return bool(db.value(conn, "may_use_request", user_id=user_id, owner_id=request["user_id"]))


def approve(conn: sqlite3.Connection, request_id: int, by_user: int, today: date) -> str:
    """Say yes, if the units are still there once every approved loan is counted.

    Returns the batch code that Undo needs, and so does decline().
    """
    with db.write(conn):
        request = get_request(conn, request_id)
        if request["status"] != "waiting":
            raise Problem(f"This request is already {request['status']}. Nothing changed.")
        # Other waiting requests are left out: the steward is choosing between them.
        stocks = load_stock(conn, without_request=request_id, statuses=("approved", "out"))
        lines = {line["item_id"]: line["quantity"] for line in get_lines(conn, request_id)}
        pickup, back = as_date(request["pickup_date"]), as_date(request["return_date"])
        shortages = find_shortages(conn, lines, pickup, back, today, stocks)
        if shortages:
            named = ", ".join(f"{s.name} ({s.free} free, {s.wanted} asked for)" for s in shortages)
            raise Problem(f"Not approved. There are not enough: {named}. "
                          "Decline this request, or finish a repair first.")
        db.run(conn, "decide_request", id=request_id, status="approved", by_user=by_user, reason="")
        tell(conn, request["user_id"],
             f"Your request for {date_range(pickup, back)} is approved. "
             f"Pick up on {long_date(pickup)}.", "/loans")
        return record(conn, "approve", by_user, request_id=request_id)


def decline(conn: sqlite3.Connection, request_id: int, by_user: int, reason: str,
            today: date) -> str:
    if not reason.strip():
        raise Problem("Give a short reason so the group knows what to do next.")
    with db.write(conn):
        request = get_request(conn, request_id)
        if request["status"] != "waiting":
            raise Problem(f"This request is already {request['status']}. Nothing changed.")
        db.run(conn, "decide_request", id=request_id, status="declined", by_user=by_user,
               reason=reason.strip()[:300])
        dates = date_range(request["pickup_date"], request["return_date"])
        tell(conn, request["user_id"],
             f"Your request for {dates} was declined: {reason.strip()[:300]}", "/loans")
        check_waitlist(conn, today)
        return record(conn, "decline", by_user, request_id=request_id)


def cancel(conn: sqlite3.Connection, request_id: int, user_id: int, today: date) -> None:
    """A borrower changes their mind before pickup."""
    with db.write(conn):
        request = get_request(conn, request_id)
        if not may_use(conn, request, user_id):
            raise Problem("Only the group that made a reservation can cancel it.")
        if request["status"] not in ("waiting", "approved"):
            raise Problem(f"This loan is already {request['status']}, so it cannot be cancelled.")
        db.run(conn, "set_status", id=request_id, status="cancelled")
        dates = date_range(request["pickup_date"], request["return_date"])
        tell_stewards(conn, f"{request['who']} cancelled the loan for {dates}.")
        check_waitlist(conn, today)


def extend(conn: sqlite3.Connection, request_id: int, user_id: int, new_back: date,
           today: date) -> None:
    """Give more time, if no later booking needs the same units."""
    with db.write(conn):
        request = get_request(conn, request_id)
        old_back = as_date(request["return_date"])
        if not may_use(conn, request, user_id) or request["status"] not in ("approved", "out"):
            raise Problem("Only a loan that is approved or out can have more time.")
        if new_back <= old_back or new_back < today:
            raise Problem(f"Choose a date after {long_date(max(old_back, today - timedelta(days=1)))}.")
        if (new_back - as_date(request["pickup_date"])).days >= LONGEST_LOAN_DAYS:
            raise Problem(f"Loans can last up to {LONGEST_LOAN_DAYS} days. Choose an earlier date.")
        stocks = load_stock(conn, without_request=request_id)
        first_new_day = min(old_back + timedelta(days=1), new_back)
        for line in get_lines(conn, request_id):
            needed = line["still_out"] if request["status"] == "out" else line["quantity"]
            if free_units(stocks[line["item_id"]], first_new_day, new_back, today) < needed:
                raise Problem(f"Another group needs the {line['name'].lower()} before "
                              f"{long_date(new_back)}. Choose an earlier date or return it on time.")
        db.run(conn, "set_return_date", id=request_id, back=new_back.isoformat())
        tell_stewards(conn, f"{request['who']} now returns on {long_date(new_back)}.")


def competing_requests(conn: sqlite3.Connection, today: date) -> list[list[sqlite3.Row]]:
    """Groups of waiting requests that cannot all be approved, first asked first."""
    waiting = {r["id"]: r for r in db.rows(conn, "requests_by_status", status="waiting")}
    groups: list[set[int]] = []
    for stock in load_stock(conn).values():
        for booking in stock.bookings:
            if booking.request_id not in waiting:
                continue
            if raw_free_units(stock, booking.pickup, booking.back, today) >= 0:
                continue
            rivals = {b.request_id for b in stock.bookings if b.request_id in waiting
                      and b.pickup <= booking.back and booking.pickup <= b.back}
            if len(rivals) > 1 and rivals not in groups:
                groups.append(rivals)
    return [[r for r in waiting.values() if r["id"] in group] for group in groups]


def conflicts(conn: sqlite3.Connection, today: date, days: int = 30) -> list[dict]:
    """Days on which more units are promised than we have, for the steward to sort out."""
    found = []
    stocks = load_stock(conn)
    for item in db.rows(conn, "active_items"):
        for offset in range(days):
            day = today + timedelta(days=offset)
            # One day with no cleaning allowance of its own: only real promises count here.
            stock = stocks[item["id"]]
            raw = stock.usable - busiest_day(stock, day, day, today)
            if raw < 0:
                found.append({"name": item["name"], "slug": item["slug"], "short": -raw, "day": day})
                break
    return found

