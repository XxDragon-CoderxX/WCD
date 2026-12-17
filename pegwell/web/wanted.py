"""What a visitor wanted to add to a tray, remembered until they sign in.

Visitors have no tray. Pressing "Add to tray" sends the choice here instead. It waits in the signed
session for 30 minutes. After sign-in, claim() checks the stock again and fills the new tray.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, request, session, url_for

from .. import db
from ..core import clock, reservations
from ..core.availability import free_units
from ..core.errors import Problem
from ..core.stock import load_stock
from ..core.words import date_range, join_words, plural
from ..security import STEWARDS_HAVE_NO_TRAY, access, safe_next
from .common import current_user, get_conn, read_date, read_number, save_tray, wants_json

bp = Blueprint("wanted", __name__)
KEPT_FOR = timedelta(minutes=30)


@bp.post("/want")
@access("public")
def want():
    """Remember one item, or a whole planner list, then ask the visitor to sign in."""
    if current_user():
        return redirect(url_for("board.tray"))
    back_to = safe_next(request.form.get("next"))
    try:
        pickup, back, lines = read_choice()
    except Problem as problem:
        if wants_json():
            return {"error": str(problem)}
        flash(str(problem), "problem")
        return redirect(back_to)
    session["wanted"] = {"lines": {str(i): q for i, q in lines.items()}, "from": pickup.isoformat(),
                         "to": back.isoformat(), "next": back_to, "at": clock.now().isoformat()}
    return {"error": ""} if wants_json() else redirect(url_for("auth.sign_in"))


@bp.post("/want/forget")
@access("public")
def forget():
    """The visitor pressed Keep looking, or Escape."""
    back_to = (session.pop("wanted", None) or {}).get("next")
    return {"error": ""} if wants_json() else redirect(safe_next(back_to))


def read_choice() -> tuple[date, date, dict[int, int]]:
    """The dates and amounts in the form: one `item` with a `quantity`, or many `quantity-7` fields."""
    today, form = clock.today(), request.form
    pickup = read_date(form.get("from")) or today
    back = read_date(form.get("to")) or pickup
    reservations.check_dates(pickup, back, today)
    asked = ({form["item"]: form.get("quantity")} if "item" in form else
             {name.removeprefix("quantity-"): form[name] for name in form if name.startswith("quantity-")})
    known = {item["id"] for item in db.rows(get_conn(), "active_items")}
    lines = {read_number(item): read_number(quantity) for item, quantity in asked.items()}
    lines = {item: quantity for item, quantity in lines.items() if item in known and quantity > 0}
    if not lines:
        raise Problem("Choose at least one.")
    return pickup, back, lines


def waiting() -> dict | None:
    """What was saved, with its items, unless the 30 minutes have passed."""
    saved = session.get("wanted")
    if not saved:
        return None
    if clock.now() - datetime.fromisoformat(saved["at"]) > KEPT_FOR:
        session.pop("wanted")
        return None
    items = {i["id"]: i for i in db.rows(get_conn(), "active_items")}
    lines = {items[int(i)]: q for i, q in saved["lines"].items() if int(i) in items}
    return {**saved, "lines": lines, "first": next(iter(lines), None)}


def claim(user: dict) -> str | None:
    """Put the saved items in the new tray and say what happened. Returns the page to go back to."""
    saved = waiting()
    session.pop("wanted", None)
    if not saved or not saved["lines"]:
        return None
    if user["role"] == "steward":
        flash(STEWARDS_HAVE_NO_TRAY, "problem")
        return None
    today = clock.today()
    pickup, back = date.fromisoformat(saved["from"]), date.fromisoformat(saved["to"])
    try:
        reservations.check_dates(pickup, back, today)
    except Problem as problem:
        flash(f"Nothing was added to your tray. {problem}", "problem")
        return saved["next"]
    stocks = load_stock(get_conn())
    free = {item["id"]: free_units(stocks[item["id"]], pickup, back, today) for item in saved["lines"]}
    taken = {item["id"]: min(wanted, free[item["id"]]) for item, wanted in saved["lines"].items()}
    save_tray(pickup, back, taken)
    say_what_was_added(saved["lines"], taken, date_range(pickup, back))
    return saved["next"]


def say_what_was_added(wanted: dict, taken: dict[int, int], dates: str) -> None:
    total = sum(taken.values())
    less = [f"{item['name'].lower()}, {taken[item['id']]} of {quantity}"
            for item, quantity in wanted.items() if taken[item["id"]] < quantity]
    message = f"{total} added to your tray." if total else "Nothing was added to your tray."
    if less:
        message += f" Not everything is free for {dates} now: {join_words(less)}."
    flash(message, "done" if total else "problem")


def describe(saved: dict) -> str:
    """Which words the sign-in page uses: one item, or a list."""
    return "this item" if len(saved["lines"]) == 1 else f"these {plural(len(saved['lines']), 'item')}"
