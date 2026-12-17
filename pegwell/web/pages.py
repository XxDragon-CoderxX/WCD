"""Home and the pages that explain things. Also the display settings."""
from __future__ import annotations

import sqlite3

from flask import Blueprint, flash, make_response, redirect, render_template, request

from .. import db
from ..core import clock
from ..core.board import board_data, summary
from ..security import access, safe_next
from .board import board_view
from .common import current_user, get_conn
from .desk import desk_view
from .plan import quick_plan

bp = Blueprint("pages", __name__)
dev = Blueprint("dev", __name__)

HOME_FIGURES = ("toolbank-saved", "toolbank-members", "manual-tracking")
DISPLAY_CHOICES = ("large", "dark", "still")
ONE_YEAR = 365 * 24 * 60 * 60
PAGE_NAMES = {"/": "Home", "/plan": "Plan an event", "/sources": "Sources",
              "/items/accessible-table": "Accessible table", "/items/canopy-weight": "Canopy weight 40 lb"}

# The example on the home page. Days are days of an example April.
CANOPY_MONTH = [
    {"who": "Riverside Choir", "what": "Spring concert on the lawn", "first": 2, "last": 4},
    {"who": "Eastside Food Pantry", "what": "Outdoor food giveaway", "first": 10, "last": 12},
    {"who": "Scout Troop 12", "what": "Weekend camp", "first": 23, "last": 26},
]


def sources_by_slug() -> dict[str, sqlite3.Row]:
    return {s["slug"]: s for s in db.rows(get_conn(), "sources")}


@bp.get("/")
@access("public")
def home():
    conn = get_conn()
    items = sorted((i for i in db.rows(conn, "active_items") if i["home_position"]),
                   key=lambda i: i["home_position"])[:12]
    sources = sources_by_slug()
    return render_template("pages/home.html", **board_view(conn, items), loans=CANOPY_MONTH,
                           figures=[sources[s] for s in HOME_FIGURES if s in sources],
                           quick=quick_plan(), overview=overview(conn))


def overview(conn: sqlite3.Connection) -> dict:
    """The counts at the top of the home page: the board for everyone, then what is yours."""
    today, user = clock.today(), current_user()
    states = board_data(conn, today, show_names=False)
    counts = {"board": summary([days[0] for days in states.values()])}
    if user and user["role"] == "steward":
        desk = desk_view()
        counts |= {"waiting": desk["waiting_count"], "going_out": len(desk["going_out"]),
                   "coming_back": len(desk["coming_back"]),
                   "late": sum(loan["days_late"] > 0 for loan in desk["coming_back"])}
    elif user:
        mine = db.rows(conn, "requests_for_user", user_id=user["id"])
        out = [r for r in mine if r["status"] == "out"]
        counts |= {"out": len(out), "late": sum(r["return_date"] < today.isoformat() for r in out),
                   "coming_up": sum(r["status"] in ("waiting", "approved")
                                    and r["return_date"] >= today.isoformat() for r in mine)}
    return counts


@bp.get("/how-it-works")
@access("public")
def how_it_works():
    return render_template("pages/how_it_works.html", sources=sources_by_slug())


@bp.get("/sources")
@access("public")
def sources():
    """One entry for each work, with every claim taken from it and the pages that use it."""
    works: dict[str, dict] = {}
    for row in db.rows(get_conn(), "sources"):
        work = works.setdefault(row["mla"], {"mla": row["mla"], "url": row["url"], "claims": []})
        paths = [p for p in row["used_on"].split(";") if p != "/sources"]
        work["claims"].append({"row": row, "pages": [(p, PAGE_NAMES[p]) for p in paths]})
    return render_template("pages/sources.html", works=list(works.values()))


@bp.get("/accessibility")
@access("public")
def accessibility():
    return render_template("pages/accessibility.html")


@bp.get("/credits")
@access("public")
def credits():
    return render_template("pages/credits.html")


@bp.post("/display")
@access("public")
def display():
    """Save the display choices when JavaScript is off. Otherwise js/display.js writes the same cookie.

    The cookie holds only these choices, so scripts may read and write it.
    """
    chosen = [c for c in DISPLAY_CHOICES if request.form.get(c)]
    flash("Display saved.", "done")
    response = make_response(redirect(safe_next(request.form.get("next", "/"))))
    response.set_cookie("look", ".".join(chosen), max_age=ONE_YEAR, samesite="Lax",
                        httponly=False, secure=request.is_secure)
    return response


@dev.get("/style")
@access("public")
def style():
    """Every color, size and part in one place. Only there when run with --dev."""
    conn = get_conn()
    return render_template("pages/style.html", items=db.rows(conn, "all_items"), today=clock.today())
