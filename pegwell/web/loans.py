"""My loans: what a group has reserved, has out and has returned."""
from __future__ import annotations

from datetime import timedelta

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from .. import db
from ..core import clock, ledger, reservations
from ..core.errors import Problem
from ..core.words import as_date, long_date, plural
from ..security import access, safe_next
from .common import announce_loan, current_user, get_conn, read_date, read_number

bp = Blueprint("loans", __name__)


def loans_for(user) -> list[dict]:
    """Every request this person may see: their own, and their group's once they are confirmed."""
    conn, today = get_conn(), clock.today()
    return [{"request": row, "lines": reservations.get_lines(conn, row["id"]),
             "days_late": max(0, (today - as_date(row["return_date"])).days)}
            for row in db.rows(conn, "requests_for_user", user_id=user["id"])]


@bp.get("/loans")
@access("borrower")
def loans():
    conn, today, user = get_conn(), clock.today(), current_user()
    groups: dict[str, list] = {"out": [], "upcoming": [], "past": []}
    for loan in loans_for(user):
        row = loan["request"]
        if row["status"] == "out":
            groups["out"].append(loan)
        elif row["status"] in ("waiting", "approved") and row["return_date"] >= today.isoformat():
            groups["upcoming"].append(loan)
        else:
            groups["past"].insert(0, loan)
    waitlist = db.rows(conn, "waitlist_for_user", user_id=user["id"], today=today.isoformat())
    return render_template("pages/loans.html", **groups, waitlist=waitlist,
                           earliest=today + timedelta(days=1))


def own_request(request_id: int):
    row = db.row(get_conn(), "request_by_id", id=request_id)
    if row is None or not reservations.may_use(get_conn(), row, current_user()["id"]):
        abort(404)
    return row


@bp.post("/loans/<int:request_id>/cancel")
@access("borrower")
def cancel(request_id: int):
    own_request(request_id)
    return _change(request_id, "Loan cancelled.", lambda: reservations.cancel(
        get_conn(), request_id, current_user()["id"], clock.today()))


@bp.post("/loans/<int:request_id>/more-time")
@access("borrower")
def more_time(request_id: int):
    own_request(request_id)
    new_back = read_date(request.form.get("to"))
    if new_back is None:
        flash("Choose the new return date.", "problem")
        return redirect(url_for("loans.loans"))
    return _change(request_id, f"More time given. Return on {long_date(new_back)}.",
                   lambda: reservations.extend(get_conn(), request_id, current_user()["id"],
                                               new_back, clock.today()))


@bp.post("/loans/<int:request_id>/problem")
@access("borrower")
def problem(request_id: int):
    own_request(request_id)
    return _change(request_id, "Problem reported to the steward.", lambda: ledger.report_problem(
        get_conn(), request_id, current_user()["id"], request.form.get("text", "")))


def _change(request_id: int, done: str, action):
    try:
        action()
    except Problem as problem:
        flash(str(problem), "problem")
    else:
        announce_loan(request_id)
        flash(done, "done")
    return redirect(safe_next(request.form.get("next"), "/loans"))


@bp.post("/waitlist/leave")
@access("borrower")
def leave_waitlist():
    with db.write(get_conn()):
        db.run(get_conn(), "leave_waitlist", id=read_number(request.form.get("id")),
               user_id=current_user()["id"])
    flash("You left the waitlist.", "done")
    return redirect(url_for("loans.loans"))


@bp.post("/notices/read")
@access("account")
def notices_read():
    with db.write(get_conn()):
        db.run(get_conn(), "mark_notices_read", user_id=current_user()["id"], at=clock.stamp())
    return redirect(safe_next(request.form.get("next"), "/dashboard"))


@bp.get("/loans/<int:request_id>/calendar.ics")
@access("borrower")
def calendar(request_id: int):
    """A calendar file any phone or computer can open."""
    row = own_request(request_id)
    lines = reservations.get_lines(get_conn(), request_id)
    items = ", ".join(f"{line['quantity']} {line['name']}" for line in lines)
    # A whole-day event ends on the day after its last day.
    end = as_date(row["return_date"]) + timedelta(days=1)
    text = "\r\n".join(fold(line) for line in [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Pegwell//Loans//EN", "BEGIN:VEVENT",
        f"UID:loan-{request_id}@pegwell", f"DTSTAMP:{clock.now():%Y%m%dT%H%M%S}",
        f"DTSTART;VALUE=DATE:{as_date(row['pickup_date']):%Y%m%d}", f"DTEND;VALUE=DATE:{end:%Y%m%d}",
        f"SUMMARY:Borrowing {plural(len(lines), 'item')} from Pegwell",
        f"DESCRIPTION:{escape_calendar(items)}", "END:VEVENT", "END:VCALENDAR", ""])
    return Response(text, mimetype="text/calendar", headers={
        "Content-Disposition": f"attachment; filename=pegwell-loan-{request_id}.ics"})


def escape_calendar(text: str) -> str:
    return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def fold(line: str) -> str:
    """Calendar files allow at most 75 characters on a line; longer ones wrap with a space."""
    parts = [line[:72]] + [line[n:n + 71] for n in range(72, len(line), 71)]
    return "\r\n ".join(parts)
