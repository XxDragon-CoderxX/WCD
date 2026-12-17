"""The board, the item page, the tray and making a reservation."""
from __future__ import annotations

import sqlite3
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import db
from ..core import clock, reservations
from ..core.availability import free_units, nearest_windows
from ..core.board import board_data, day_state, ruler_days, summary
from ..core.catalog import short_code
from ..core.clock import days_from
from ..core.dashboard import where_is
from ..core.errors import AlreadyDone, NotEnough, Problem
from ..core.popularity import popularity
from ..core.search import matches, substitutes
from ..core.stock import load_stock
from ..core.words import date_range, join_words, long_date, plural
from ..security import access, safe_next
from .common import (announce_loan, chosen_dates, chosen_day, current_user, empty_tray, get_conn,
                     get_tray, is_steward, read_date, read_number, save_tray, sees_names, tray_summary, wants_json)

bp = Blueprint("board", __name__)
STRIP_DAYS = 60
# From the ring chart on the steward's dashboard. Always about today, whatever day the ruler shows.
WHERE_NOW = {"here": "all here today", "some": "partly out today", "gone": "all out today"}


def board_view(conn: sqlite3.Connection, items: list[sqlite3.Row], otherwise: date | None = None) -> dict:
    """Pegs and ruler for the chosen day, or `otherwise` when none is chosen. Two pages use it."""
    today, day = clock.today(), chosen_day(otherwise)
    days = ruler_days(today)
    index = days.index(day)
    data = board_data(conn, today, show_names=sees_names(),
                      only={i["id"] for i in items})
    pegs = [{"item": item, "now": data[item["id"]][index]} for item in items]
    return {"pegs": pegs, "day": day, "days": days, "day_index": index,
            "summary": summary([p["now"] for p in pegs])}


def find_items(conn: sqlite3.Connection) -> dict:
    """Apply the search box, the shelf filter and the "Free on my dates" switch."""
    query = request.args.get("q", "").strip()[:60]
    shelf = request.args.get("shelf", "")
    only_free = request.args.get("free") == "1"
    found = [i for i in db.rows(conn, "active_items")
             if matches(query, i) and shelf in ("", i["shelf"])]
    day = chosen_day()
    pickup, back = chosen_dates() or (day, day)
    if only_free:
        stocks, today = load_stock(conn), clock.today()
        found = [i for i in found if free_units(stocks[i["id"]], pickup, back, today) > 0]
    now = request.args.get("now", "")
    if now in WHERE_NOW:
        stocks, today = load_stock(conn), clock.today()
        found = [i for i in found if where_is(stocks[i["id"]], today) == now]
    message = f"{plural(len(found), 'item')}{', ' + WHERE_NOW[now] if now in WHERE_NOW else ''}."
    if not found and query:
        message = f"No items match “{query}.”"
    return {"items": found, "message": message, "query": query, "shelf": shelf,
            "only_free": only_free, "now": now if now in WHERE_NOW else ""}


@bp.get("/board")
@access("public")
def board():
    conn = get_conn()
    found = find_items(conn)
    view = board_view(conn, db.rows(conn, "active_items"))
    shown = {item["id"] for item in found["items"]}
    shelves = []
    for shelf in db.rows(conn, "shelves"):
        pegs = [p for p in view["pegs"] if p["item"]["shelf"] == shelf["name"]]
        if pegs:
            shelves.append({"name": shelf["name"], "pegs": pegs,
                            "empty": not any(p["item"]["id"] in shown for p in pegs)})
    return render_template("pages/board.html", **view, shelves=shelves, shown=shown, found=found,
                           dates=chosen_dates(), as_list=request.args.get("view") == "list",
                           tray=tray_summary())


@bp.post("/wishes")
@access("public")
def add_wish():
    """Remember what people looked for and could not find."""
    text = request.form.get("text", "").strip()[:60]
    if text:
        with db.write(get_conn()):
            db.run(get_conn(), "add_wish", text=text.lower(), at=clock.stamp())
        flash(f"The steward was asked to add “{text}.”", "done")
    return redirect(url_for("board.board"))


def get_item(slug: str) -> sqlite3.Row:
    item = db.row(get_conn(), "item_by_slug", slug=slug)
    if item is None or not item["active"]:
        abort(404)
    return item


def item_dates() -> tuple[date, date]:
    day = chosen_day()
    return chosen_dates() or (day, day)


@bp.get("/items/<slug>")
@access("public")
def item(slug: str):
    conn, today, item = get_conn(), clock.today(), get_item(slug)
    stocks = load_stock(conn)
    stock = stocks[item["id"]]
    pickup, back = item_dates()
    free = free_units(stock, pickup, back, today)
    strip = [{"day": d, "free": free_units(stock, d, d, today)} for d in days_from(today, STRIP_DAYS)]
    view = {"item": item, "free": free, "pickup": pickup, "back": back, "strip": strip,
            "usable": stock.usable, "in_repair": stock.in_repair,
            "loans": db.rows(conn, "last_loans", item_id=item["id"]),
            "safety": db.row(conn, "rules_with_source_for_item", item_id=item["id"]),
            "in_tray": get_tray()["lines"].get(item["id"], 0),
            # Days were chosen on the calendar, so the bar at the bottom shows.
            "chosen": "chosen" in request.args, "dates_problem": dates_problem(pickup, back, today),
            # Set when someone scanned the label on the item. See scan.py.
            "scanned": short_code(item["id"]) if "scanned" in request.args else ""}
    if is_steward():
        # Nobody else is ever sent how often an item is borrowed.
        view["popular"] = popularity(conn, item["id"], today)
    if free < stock.total:
        view["reason"] = why_not_free(stock, pickup, back, today)
    if free == 0:
        view["windows"] = nearest_windows(stock, pickup, back, 1, today)
        view["stand_ins"] = substitutes(item, db.rows(conn, "active_items"), stocks, pickup, back, today)
    return render_template("pages/item.html", **view)


def dates_problem(pickup: date, back: date, today: date) -> str:
    try:
        reservations.check_dates(pickup, back, today)
    except Problem as problem:
        return str(problem)
    return ""


def why_not_free(stock, pickup: date, back: date, today: date) -> str:
    """Say exactly what is using the missing units."""
    show_names = sees_names()
    reasons = [f"{stock.in_repair} in repair"] if stock.in_repair else []
    for b in stock.bookings:
        is_late = b.is_out and b.back < today
        if b.pickup > back or (b.back < pickup and not (is_late and pickup <= today)):
            continue
        who = b.who if show_names else "a group"
        until = "was due" if is_late else "until"
        reasons.append(f"{b.quantity} with {who} {until} {long_date(b.back)}")
    if not reasons:
        return "It is being cleaned between loans." if stock.cleaning_days else ""
    sentence = join_words(reasons)
    return f"{sentence[0].upper()}{sentence[1:]}."


@bp.get("/items/<slug>/panel")
@access("public")
def panel(slug: str):
    """The small panel that opens when a peg is pressed."""
    item, today = get_item(slug), clock.today()
    stock = load_stock(get_conn())[item["id"]]
    pickup, back = item_dates()
    peg = day_state(item["name"], stock, chosen_day(), today, sees_names())
    return render_template("partials/panel.html", item=item, peg=peg, pickup=pickup, back=back,
                           free=free_units(stock, pickup, back, today),
                           in_tray=get_tray()["lines"].get(item["id"], 0))


@bp.post("/tray/add")
@access("borrower")
def tray_add():
    item = db.row(get_conn(), "item_by_id", id=read_number(request.form.get("item")))
    if item is None or not item["active"]:
        abort(404)
    tray, today = get_tray(), clock.today()
    pickup = read_date(request.form.get("from")) or tray["from"]
    back = read_date(request.form.get("to")) or pickup
    quantity = read_number(request.form.get("quantity"), 1)
    error, message = "", ""
    try:
        reservations.check_dates(pickup, back, today)
        free = free_units(load_stock(get_conn())[item["id"]], pickup, back, today)
        if quantity < 1:
            raise Problem("Choose at least one.")
        if quantity > free:
            raise Problem(f"Only {free} free for {date_range(pickup, back)}. Choose fewer or other dates.")
        save_tray(pickup, back, {**tray["lines"], item["id"]: quantity})
        message = f"{item['name']} added to tray: {quantity}."
    except Problem as problem:
        error = str(problem)
    if wants_json():
        bar = render_template("partials/tray_bar.html", tray=tray_summary())
        return {"error": error, "message": message, "tray": bar}
    flash(error or message, "problem" if error else "done")
    return redirect(safe_next(request.form.get("next", "/board")))


@bp.get("/tray")
@access("borrower")
def tray():
    return _tray_page()


def _tray_page(error: str = "") -> str:
    conn, today, tray = get_conn(), clock.today(), get_tray()
    stocks, items = load_stock(conn), db.rows(conn, "active_items")
    lines = []
    for item in items:
        if item["id"] not in tray["lines"]:
            continue
        wanted = tray["lines"][item["id"]]
        free = free_units(stocks[item["id"]], tray["from"], tray["to"], today)
        line = {"item": item, "quantity": wanted, "free": free, "short": max(0, wanted - free)}
        if line["short"]:
            line["windows"] = nearest_windows(stocks[item["id"]], tray["from"], tray["to"], wanted, today)
            line["stand_ins"] = substitutes(item, items, stocks, tray["from"], tray["to"], today, 2)
        lines.append(line)
    return render_template("pages/tray.html", tray=tray, lines=lines, error=error,
                           can_reserve=lines and not any(line["short"] for line in lines))


@bp.post("/tray/update")
@access("borrower")
def tray_update():
    """Change dates or quantities, or remove a line."""
    tray = get_tray()
    pickup = read_date(request.form.get("from")) or tray["from"]
    back = read_date(request.form.get("to")) or pickup
    lines = {i: read_number(request.form.get(f"quantity-{i}"), q) for i, q in tray["lines"].items()}
    lines.pop(read_number(request.form.get("remove")), None)
    try:
        reservations.check_dates(pickup, back, clock.today())
    except Problem as problem:
        return _tray_page(str(problem))
    save_tray(pickup, back, lines)
    flash("Tray updated.", "done")
    return redirect(url_for("board.tray"))


@bp.post("/tray/reserve")
@access("borrower")
def tray_reserve():
    tray = get_tray()
    try:
        request_id = reservations.reserve(
            get_conn(), current_user()["id"], tray["lines"], tray["from"], tray["to"],
            request.form.get("purpose", ""), clock.today(), request.form.get("form_key", ""))
    except AlreadyDone:
        return redirect(url_for("loans.loans"))
    except NotEnough as problem:
        return _tray_page(str(problem))
    except Problem as problem:
        return _tray_page(str(problem))
    announce_loan(request_id)
    empty_tray()
    flash(f"{plural(len(tray['lines']), 'item')} reserved. The steward will confirm before "
          f"{long_date(tray['from'])}.", "done")
    return redirect(url_for("loans.loans"))


@bp.post("/waitlist")
@access("borrower")
def join_waitlist():
    item = db.row(get_conn(), "item_by_id", id=read_number(request.form.get("item")))
    pickup, back = read_date(request.form.get("from")), read_date(request.form.get("to"))
    if item is None or pickup is None or back is None:
        abort(404)
    quantity = read_number(request.form.get("quantity"), 1)
    try:
        reservations.check_dates(pickup, back, clock.today())
        if not 1 <= quantity <= item["quantity"]:
            raise Problem(f"The pool owns {item['quantity']}. Ask for that many or fewer.")
    except Problem as problem:
        flash(str(problem), "problem")
        return redirect(url_for("board.item", slug=item["slug"]))
    with db.write(get_conn()):
        db.run(get_conn(), "join_waitlist", user_id=current_user()["id"], item_id=item["id"],
               pickup=pickup.isoformat(), back=back.isoformat(), quantity=quantity, at=clock.stamp())
    flash(f"You are on the waitlist for {item['name'].lower()}, {date_range(pickup, back)}.", "done")
    return redirect(url_for("loans.loans"))
