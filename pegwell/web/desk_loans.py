"""The Loans page for stewards: every loan, in the same lists the dashboard counts."""
from __future__ import annotations

from datetime import date
from itertools import groupby

from flask import Blueprint, render_template, request

from .. import db
from ..core import clock
from ..core.loanbook import BY_DAY, SHOWS, how_many, loans_shown
from ..core.words import long_date
from ..security import access
from .common import get_conn, read_date
from .desk import recent_undo

bp = Blueprint("desk_loans", __name__)
NOTHING = {"out": "Everything is on its peg.", "late": "Nothing is late.", "going-out": "No pickups planned.",
           "coming-back": "Nothing is due back.", "handed-out": "Nothing was handed out.",
           "checked-in": "Nothing was checked in."}


@bp.get("/desk/loans")
@access("steward")
def loans():
    conn, today = get_conn(), clock.today()
    asked_day = read_date(request.args.get("day"))
    # A day by itself means "what is out on that day", which is what the dashboard's bars show.
    show = request.args.get("show") or ("out" if asked_day else "all")
    show = show if show in SHOWS else "all"
    day = asked_day if asked_day and show in BY_DAY else today
    by_group, group = request.args.get("sort") == "group", request.args.get("group", "")
    found = loans_shown(conn, show, day, today, group, by_group)
    sections = ([(who, list(part)) for who, part in groupby(found, lambda loan: loan["request"]["who"])]
                if by_group else [("", found)] if found else [])
    groups = sorted({row["who"] for row in db.rows(conn, "every_request")})
    return render_template("pages/desk_loans.html", shows=SHOWS, by_day=BY_DAY, show=show, day=day, group=group,
                           groups=groups, by_group=by_group, loans=found, sections=sections,
                           title=title_for(show, day, today), count=how_many(show, found),
                           empty=NOTHING.get(show, "No loans here yet."), undo=recent_undo())


def title_for(show: str, day: date, today: date) -> str:
    """ "Out today", "Going out on Friday, April 16" or just "Late". """
    if show not in BY_DAY:
        return {"all": "Every loan"}.get(show, SHOWS[show])
    return f"{SHOWS[show]} {'today' if day == today else 'on ' + long_date(day)}"
