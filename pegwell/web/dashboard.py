"""The first page after signing in: a steward's work, or a borrower's loans."""
from __future__ import annotations

from datetime import timedelta

from flask import Blueprint, redirect, render_template, request, url_for

from ..core import clock, dashboard
from ..core.impact import impact
from ..security import access
from .common import current_user, get_conn, read_date, who_for
from .desk import work_list
from .loans import loans_for

bp = Blueprint("dashboard", __name__)


@bp.get("/desk")
@access("steward")
def desk():
    """The old address of the steward's page."""
    return redirect(url_for("dashboard.home"))


@bp.get("/dashboard")
@access("account")
def home():
    return steward_page() if current_user()["role"] == "steward" else borrower_page()


def steward_page() -> str:
    conn, today, work = get_conn(), clock.today(), work_list()
    late = sum(1 for loan in work["coming_back"] if loan["days_late"])
    numbers = dashboard.steward_numbers(conn, today, len(work["going_out"]), len(work["coming_back"]), late)
    day = read_date(request.args.get("day"))
    chosen = next((d for d in numbers["strip"] if d["day"] == day), numbers["strip"][0])
    return render_template("pages/dashboard_steward.html", **work, **numbers, chosen=chosen, impact=impact(conn),
                           name=current_user()["name"].split()[0],
                           summary=dashboard.summary_for_steward(work["waiting_count"], late))


def borrower_page() -> str:
    conn, today, user = get_conn(), clock.today(), current_user()
    numbers = dashboard.borrower_numbers(conn, user["id"], loans_for(user), today)
    return render_template("pages/dashboard_borrower.html", **numbers, name=who_for(user),
                           tomorrow=today + timedelta(days=1),
                           summary=dashboard.summary_for_borrower(numbers, today))
