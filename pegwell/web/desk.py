"""The steward's desk: decide requests, hand items out, check them in, undo."""
from __future__ import annotations

from datetime import datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from .. import db
from ..core import clock, ledger, reservations
from ..core.errors import AlreadyDone, Problem
from ..core.decisions import UNDO_SECONDS
from ..core.ledger import CheckIn
from ..core.words import as_date, plural
from ..security import access
from .common import announce_change, current_user, get_conn, read_number

bp = Blueprint("desk", __name__)


@bp.get("/desk")
@access("steward")
def desk():
    return render_template("pages/desk.html", **desk_view())


def desk_view() -> dict:
    """Everything on the desk, with late returns first."""
    conn, today = get_conn(), clock.today()

    def with_lines(rows):
        return [{"request": r, "lines": reservations.get_lines(conn, r["id"]),
                 "days_late": max(0, (today - as_date(r["return_date"])).days)} for r in rows]

    waiting = with_lines(db.rows(conn, "requests_by_status", status="waiting"))
    approved = with_lines(db.rows(conn, "requests_by_status", status="approved"))
    out = with_lines(db.rows(conn, "requests_by_status", status="out"))
    out.sort(key=lambda loan: loan["request"]["return_date"])
    today_text = today.isoformat()
    rivals = reservations.competing_requests(conn, today)
    in_a_contest = {r["id"] for group in rivals for r in group}
    return {
        "contests": [[loan for loan in waiting if loan["request"]["id"] in {r["id"] for r in group}]
                     for group in rivals],
        "waiting": [loan for loan in waiting if loan["request"]["id"] not in in_a_contest],
        "waiting_count": len(waiting),
        "going_out": [loan for loan in approved if loan["request"]["pickup_date"] <= today_text
                      and loan["request"]["return_date"] >= today_text],
        "coming_back": [loan for loan in out if loan["request"]["return_date"] <= today_text],
        "due_later": [loan for loan in out if loan["request"]["return_date"] > today_text],
        "conflicts": reservations.conflicts(conn, today),
        "repairs": db.rows(conn, "open_repairs"),
        "undo": recent_undo(),
    }


def recent_undo() -> dict | None:
    """The last hand-out or check-in, while it can still be undone."""
    saved = session.get("undo")
    if not saved:
        return None
    age = clock.now() - datetime.fromisoformat(saved["at"])
    if age > timedelta(seconds=UNDO_SECONDS):
        session.pop("undo")
        return None
    return {**saved, "seconds": UNDO_SECONDS - int(age.total_seconds())}


def _change(request_id: int, action) -> bool:
    """Run one change and tell everyone, or explain what went wrong."""
    try:
        action()
    except AlreadyDone:
        return False
    except Problem as problem:
        flash(str(problem), "problem")
        return False
    announce_change(reservations.items_in(get_conn(), request_id))
    return True


def _remember_undo(batch: str, message: str) -> None:
    session["undo"] = {"batch": batch, "at": clock.now().isoformat(), "message": message}


@bp.post("/desk/requests/<int:request_id>/approve")
@access("steward")
def approve(request_id: int):
    if _change(request_id, lambda: reservations.approve(
            get_conn(), request_id, current_user()["id"], clock.today())):
        flash("Request approved.", "done")
    return redirect(url_for("desk.desk"))


@bp.post("/desk/requests/<int:request_id>/decline")
@access("steward")
def decline(request_id: int):
    if _change(request_id, lambda: reservations.decline(
            get_conn(), request_id, current_user()["id"], request.form.get("reason", ""),
            clock.today())):
        flash("Request declined. The group was told why.", "done")
    return redirect(url_for("desk.desk"))


@bp.post("/desk/requests/<int:request_id>/hand-out")
@access("steward")
def hand_out(request_id: int):
    lines = reservations.get_lines(get_conn(), request_id)
    quantities = {line["item_id"]: read_number(request.form.get(f"quantity-{line['item_id']}"))
                  for line in lines}

    def action():
        batch = ledger.hand_out(get_conn(), request_id, quantities, current_user()["id"],
                                request.form.get("form_key", ""))
        count = plural(sum(1 for q in quantities.values() if q), "item")
        _remember_undo(batch, f"{count} handed out.")
    _change(request_id, action)
    return redirect(url_for("desk.desk"))


def read_check_in(item_id: int) -> CheckIn:
    """One item's part of the check-in form."""
    quantity = read_number(request.form.get(f"quantity-{item_id}"))
    if request.form.get(f"good-{item_id}", "yes") == "yes":
        return CheckIn(quantity)
    broken = read_number(request.form.get(f"broken-{item_id}"), quantity)
    return CheckIn(quantity, broken, request.form.get(f"reason-{item_id}", ""))


@bp.post("/desk/requests/<int:request_id>/check-in")
@access("steward")
def check_in(request_id: int):
    lines = reservations.get_lines(get_conn(), request_id)
    returns = {line["item_id"]: read_check_in(line["item_id"]) for line in lines}

    def action():
        batch = ledger.check_in(get_conn(), request_id, returns, current_user()["id"], clock.today(),
                                request.form.get("form_key", ""))
        back = sum(r.quantity for r in returns.values())
        total = sum(line["still_out"] for line in lines)
        _remember_undo(batch, f"{back} of {total} back on the board." if back < total
                       else "Everything checked in.")
    _change(request_id, action)
    return redirect(url_for("desk.desk"))


@bp.post("/desk/undo")
@access("steward")
def undo():
    session.pop("undo", None)
    try:
        request_id = ledger.undo(get_conn(), request.form.get("batch", ""), current_user()["id"])
    except Problem as problem:
        flash(str(problem), "problem")
    else:
        announce_change(reservations.items_in(get_conn(), request_id))
        flash("Undone. The loan is back as it was.", "done")
    return redirect(url_for("desk.desk"))


@bp.post("/desk/repairs/<int:repair_id>/finish")
@access("steward")
def finish_repair(repair_id: int):
    try:
        item_id = ledger.finish_repair(get_conn(), repair_id, clock.today())
    except Problem as problem:
        flash(str(problem), "problem")
    else:
        announce_change([item_id])
        flash("Repair finished. It is back on the board.", "done")
    return redirect(url_for("desk.desk"))
