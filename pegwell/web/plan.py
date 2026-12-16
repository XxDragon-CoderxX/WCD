"""Plan an event: four questions, then a list of what to borrow."""
from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import db
from ..core import clock, reservations
from ..core.errors import AlreadyDone, NotEnough, Problem
from ..core.planner import MOST_PEOPLE, Event, pull_list
from ..core.words import long_date, plural
from ..security import access
from .common import (announce_change, current_user, empty_tray, get_conn, read_date, read_number,
                     save_tray)

bp = Blueprint("plan", __name__)
FIELDS = ("kind", "from", "to", "people", "place", "food")


def read_answers(source) -> dict[str, str]:
    """The answers so far. They live in the page address, so Back and sharing both work."""
    return {field: source[field].strip() for field in FIELDS if source.get(field, "").strip()}


def check_answers(answers: dict[str, str], kinds: list[str]) -> dict[str, str]:
    """Problems by field name, for answers that were given but cannot be used."""
    errors: dict[str, str] = {}
    if "kind" in answers and answers["kind"] not in kinds:
        errors["kind"] = "Choose one of the kinds of event listed."
    pickup, back = read_date(answers.get("from")), read_date(answers.get("to"))
    if ("from" in answers or "to" in answers) and not (pickup and back):
        errors["from"] = "Choose both a pickup date and a return date."
    elif pickup and back:
        try:
            reservations.check_dates(pickup, back, clock.today())
        except Problem as problem:
            errors["from"] = str(problem)
    if "people" in answers and not 1 <= read_number(answers["people"]) <= MOST_PEOPLE:
        errors["people"] = f"Enter a whole number from 1 to {MOST_PEOPLE}."
    if answers.get("place", "outdoors") not in ("outdoors", "indoors"):
        errors["place"] = "Choose indoors or outdoors."
    if answers.get("food", "yes") not in ("yes", "no"):
        errors["food"] = "Choose yes or no."
    return errors


# The fields each question asks for, in order.
QUESTIONS = [("kind",), ("from", "to"), ("people",), ("place", "food")]


def next_question(answers: dict[str, str], errors: dict[str, str]) -> int | None:
    """The first question that is unanswered or wrong, or None when all are done."""
    for number, fields in enumerate(QUESTIONS, start=1):
        if any(f not in answers or f in errors for f in fields):
            return number
    return None


@bp.get("/plan")
@access("public")
def plan():
    conn = get_conn()
    kinds = db.rows(conn, "event_types")
    answers = read_answers(request.args)
    errors = check_answers(answers, [k["slug"] for k in kinds])
    unanswered = next_question(answers, errors)
    asked_for = read_number(request.args.get("step"))
    sent = read_number(request.args.get("sent"))
    if sent and unanswered == sent and not errors:
        # This question was just sent with nothing chosen.
        field = next(f for f in QUESTIONS[sent - 1] if f not in answers)
        errors = {field: "Choose an answer to go on." if sent != 3 else "Enter how many people."}
    step = asked_for if 1 <= asked_for <= 4 else unanswered
    if step:
        rest = {k: v for k, v in answers.items() if k not in QUESTIONS[step - 1]}
        errors = {k: v for k, v in errors.items() if k in QUESTIONS[step - 1]}
        return render_template("pages/plan_question.html", step=step, answers=answers, rest=rest,
                               kinds=kinds, errors=errors, most_people=MOST_PEOPLE)
    return result_page(answers)


def to_event(answers: dict[str, str]) -> Event:
    return Event(kind=answers["kind"], people=read_number(answers["people"]),
                 outdoors=answers["place"] == "outdoors", food=answers["food"] == "yes",
                 pickup=date.fromisoformat(answers["from"]), back=date.fromisoformat(answers["to"]))


def result_page(answers: dict[str, str], error: str = "", chosen: dict | None = None) -> str:
    conn, event = get_conn(), to_event(answers)
    lines = pull_list(conn, event, clock.today())
    for line in lines:
        line["take"] = (chosen or {}).get(line["id"], line["take"])
    kind = next(k["name"] for k in db.rows(conn, "event_types") if k["slug"] == event.kind)
    return render_template("pages/plan_result.html", event=event, kind=kind, lines=lines,
                           answers=answers, error=error,
                           count=sum(1 for line in lines if line["take"] > 0))


@bp.post("/plan/reserve")
@access("public")
def plan_reserve():
    """Reserve the whole list or nothing. Visitors sign in first and keep the list."""
    answers = read_answers(request.form)
    kinds = [k["slug"] for k in db.rows(get_conn(), "event_types")]
    if next_question(answers, check_answers(answers, kinds)):
        return redirect(url_for("plan.plan", **answers))
    event = to_event(answers)
    chosen = {line["id"]: read_number(request.form.get(f"quantity-{line['id']}"))
              for line in pull_list(get_conn(), event, clock.today())}
    lines = {i: q for i, q in chosen.items() if q > 0}
    user = current_user()
    if user is None:
        save_tray(event.pickup, event.back, lines)
        return redirect(url_for("auth.sign_in", next="/tray"))
    try:
        request_id = reservations.reserve(
            get_conn(), user["id"], lines, event.pickup, event.back,
            request.form.get("purpose", ""), clock.today(), request.form.get("form_key", ""))
    except AlreadyDone:
        return redirect(url_for("loans.loans"))
    except NotEnough as problem:
        return result_page(answers, str(problem), chosen), 409
    except Problem as problem:
        return result_page(answers, str(problem), chosen), 422
    announce_change(reservations.items_in(get_conn(), request_id))
    empty_tray()
    flash(f"{plural(len(lines), 'item')} reserved. The steward will confirm before "
          f"{long_date(event.pickup)}.", "done")
    return redirect(url_for("loans.loans"))


def quick_plan() -> dict | None:
    """The short answer on the home page, for a seated meal next Saturday."""
    people = read_number(request.args.get("people"))
    place = request.args.get("place", "")
    if "people" not in request.args:
        return None
    if not 1 <= people <= MOST_PEOPLE or place not in ("indoors", "outdoors"):
        return {"error": f"Enter a whole number of people from 1 to {MOST_PEOPLE}.", "people": "",
                "place": place or "outdoors"}
    today = clock.today()
    saturday = today + timedelta(days=(5 - today.weekday()) % 7 or 7)
    event = Event("meal", people, place == "outdoors", True, saturday, saturday)
    return {"people": people, "place": place, "saturday": saturday, "error": "",
            "lines": pull_list(get_conn(), event, today)}
