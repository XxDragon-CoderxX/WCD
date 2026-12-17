"""The steward's work list: decide requests, hand items out, check them in, undo.

Every action answers twice over: with JSON for js/dashboard.js, or by going back to the page the
button was on, for a plain form.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from flask import Blueprint, flash, redirect, request, session, url_for

from .. import db
from ..core import clock, decisions, ledger, repairs, reservations
from ..core.decisions import UNDO_SECONDS
from ..core.errors import AlreadyDone, Problem
from ..core.ledger import CheckIn
from ..core.words import as_date, count_of, join_words, plural
from ..security import access, safe_next
from .common import announce_change, announce_loan, current_user, get_conn, read_number, wants_json

bp = Blueprint("desk", __name__)


def work_list() -> dict:
    """Everything a steward has to do, with late returns first."""
    conn, today = get_conn(), clock.today()

    def with_lines(rows):
        return [{"request": r, "lines": reservations.get_lines(conn, r["id"]), "rank": None,
                 "days_late": max(0, (today - as_date(r["return_date"])).days)} for r in rows]

    waiting = with_lines(db.rows(conn, "requests_by_status", status="waiting"))
    approved = with_lines(db.rows(conn, "requests_by_status", status="approved"))
    out = with_lines(db.rows(conn, "requests_by_status", status="out"))
    out.sort(key=lambda loan: loan["request"]["return_date"])
    mark_rivals(waiting, reservations.competing_requests(conn, today))
    joining = db.rows(conn, "people_asking_to_join")
    today_text = today.isoformat()
    return {
        "waiting": waiting,
        "joining": joining,
        "waiting_count": len(waiting) + len(joining),
        "going_out": [loan for loan in approved if loan["request"]["pickup_date"] <= today_text
                      and loan["request"]["return_date"] >= today_text],
        "coming_back": [loan for loan in out if loan["request"]["return_date"] <= today_text],
        "due_later": [loan for loan in out if loan["request"]["return_date"] > today_text],
        "conflicts": reservations.conflicts(conn, today),
        "repairs": db.rows(conn, "open_repairs"),
        "undo": recent_undo(),
    }


def mark_rivals(waiting: list[dict], contests: list[list]) -> None:
    """Requests that cannot all be approved say who asked first."""
    for contest in contests:
        for rank, rival in enumerate(contest):
            for loan in waiting:
                if loan["request"]["id"] == rival["id"]:
                    loan["rank"] = rank


def recent_undo() -> dict | None:
    """The last action, while it can still be undone."""
    saved = session.get("undo")
    if not saved:
        return None
    age = clock.now() - datetime.fromisoformat(saved["at"])
    if age > timedelta(seconds=UNDO_SECONDS):
        session.pop("undo")
        return None
    return {**saved, "seconds": UNDO_SECONDS - int(age.total_seconds())}


def offer_undo(message: str, batch: str) -> None:
    """The next page a steward sees shows this message with an Undo button, for 10 seconds."""
    session["undo"] = {"batch": batch, "at": clock.now().isoformat(), "message": message}


def reply(message: str = "", batch: str = "", error: str = ""):
    """Answer the script with JSON, or a plain form with the page it came from."""
    if batch:
        offer_undo(message, batch)
    if wants_json():
        return {"error": error, "message": message, "batch": batch}
    if error:
        flash(error, "problem")
    elif message and not batch:
        flash(message, "done")
    return redirect(safe_next(request.form.get("next"), url_for("dashboard.home")))


def change_loan(request_id: int, action: Callable[[], tuple[str, str]]):
    """Run one change to a loan, tell every open page, and offer Undo."""
    try:
        message, batch = action()
    except AlreadyDone:
        return reply()
    except Problem as problem:
        return reply(error=str(problem))
    announce_loan(request_id)
    return reply(message, batch)


def who_asked(request_id: int) -> str:
    return reservations.get_request(get_conn(), request_id)["who"]


@bp.post("/desk/requests/<int:request_id>/approve")
@access("steward")
def approve(request_id: int):
    def action():
        batch = reservations.approve(get_conn(), request_id, current_user()["id"], clock.today())
        return f"{who_asked(request_id)} approved.", batch
    return change_loan(request_id, action)


@bp.post("/desk/requests/<int:request_id>/decline")
@access("steward")
def decline(request_id: int):
    def action():
        batch = reservations.decline(get_conn(), request_id, current_user()["id"],
                                     request.form.get("reason", ""), clock.today())
        return f"{who_asked(request_id)} declined. They were told why.", batch
    return change_loan(request_id, action)


@bp.post("/desk/requests/<int:request_id>/hand-out")
@access("steward")
def hand_out(request_id: int):
    lines = reservations.get_lines(get_conn(), request_id)
    quantities = {line["item_id"]: read_number(request.form.get(f"quantity-{line['item_id']}"))
                  for line in lines}

    def action():
        batch = ledger.hand_out(get_conn(), request_id, quantities, current_user()["id"],
                                request.form.get("form_key", ""))
        return f"{plural(sum(1 for q in quantities.values() if q), 'item')} handed out.", batch
    return change_loan(request_id, action)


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
        if request.form.get("scanned"):
            names = [count_of(returns[line["item_id"]].quantity, line["name"]) for line in lines
                     if returns[line["item_id"]].quantity]
            return f"{join_words(names)} checked in. Ready for the next scan.", batch
        total = sum(line["still_out"] for line in lines)
        return (f"{back} of {total} back on the board." if back < total else "Everything checked in."), batch
    return change_loan(request_id, action)


@bp.post("/desk/people/<int:person_id>/confirm")
@access("steward")
def confirm(person_id: int):
    return answer_join(person_id, is_yes=True)


@bp.post("/desk/people/<int:person_id>/refuse")
@access("steward")
def refuse(person_id: int):
    return answer_join(person_id, is_yes=False)


def answer_join(person_id: int, is_yes: bool):
    """Someone typed an existing group's name when they signed up. Do they belong to it?"""
    try:
        batch = decisions.answer_join(get_conn(), person_id, is_yes, current_user()["id"])
    except Problem as problem:
        return reply(error=str(problem))
    announce_change([], person_id)
    person = db.row(get_conn(), "user_by_id", id=person_id)["name"]
    return reply(f"{person} {'confirmed' if is_yes else 'declined'}.", batch)


@bp.post("/desk/undo")
@access("steward")
def undo():
    """Reverse the last action: a movement of items, a repair or a decision."""
    session.pop("undo", None)
    conn, batch, steward = get_conn(), request.form.get("batch", ""), current_user()["id"]
    try:
        if db.rows(conn, "movements_in_batch", batch=batch):
            announce_loan(ledger.undo(conn, batch, steward))
        elif item_id := repairs.undo(conn, batch):
            announce_change([item_id])
        else:
            old = decisions.undo(conn, batch, steward)
            if old["request_id"]:
                announce_loan(old["request_id"])
            else:
                announce_change([], old["user_id"])
    except Problem as problem:
        return reply(error=str(problem))
    return reply("Undone. It is back as it was.")


@bp.post("/desk/repairs/<int:repair_id>/finish")
@access("steward")
def finish_repair(repair_id: int):
    try:
        item_id = ledger.finish_repair(get_conn(), repair_id, clock.today())
    except Problem as problem:
        return reply(error=str(problem))
    announce_change([item_id])
    return reply("Repair finished. It is back on the board.")
