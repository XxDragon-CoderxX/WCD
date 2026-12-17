"""The small JSON answers the page scripts ask for, and the live update stream."""
from __future__ import annotations

from flask import Blueprint, Response, current_app, render_template, request

from .. import db
from ..core import clock
from ..core.availability import free_units
from ..core.board import board_data, ruler_days
from ..core.dashboard import next_saturday
from ..core.search import best_match
from ..core.stock import load_stock
from ..core.words import long_date
from ..security import access
from .board import find_items
from .common import audience_of, current_user, get_conn, sees_names
from .plan import quick_plan

bp = Blueprint("api", __name__)


@bp.get("/events")
@access("public")
def events():
    has_left = request.environ.get("waitress.client_disconnected", lambda: False)
    # The board's stream is public. A dashboard asks only about the loans this person may see.
    user, hears = current_user(), None
    if request.args.get("about") == "loans":
        hears = audience_of(user) if user else ()
    stream = current_app.config["LIVE"].stream(has_left, hears)
    return Response(stream, mimetype="text/event-stream", headers={"X-Accel-Buffering": "no"})


@bp.get("/api/board/version")
@access("public")
def version():
    return {"version": current_app.config["LIVE"].version}


@bp.get("/api/board")
@access("public")
def board():
    """Every peg for every ruler day, or only ?items=1,2 after a live update."""
    wanted = request.args.get("items", "")
    only = {int(i) for i in wanted.split(",") if i.isdecimal()} if wanted else None
    today = clock.today()
    version_before = current_app.config["LIVE"].version
    return {
        "version": version_before,
        "days": [{"date": d.isoformat(), "name": long_date(d)} for d in ruler_days(today)],
        "pegs": board_data(get_conn(), today, show_names=sees_names(), only=only),
    }


@bp.get("/api/search")
@access("public")
def search():
    found = find_items(get_conn())
    return {"items": [item["id"] for item in found["items"]], "message": found["message"]}


@bp.get("/api/find")
@access("public")
def find():
    """The landing page's search bar: the item a word most likely means, and how many are free."""
    conn, today = get_conn(), clock.today()
    item = best_match(request.args.get("q", "")[:60], db.rows(conn, "active_items"))
    if item is None:
        return {"found": None}
    day = next_saturday(today)
    free = free_units(load_stock(conn)[item["id"]], day, day, today)
    count = f"{free} of {item['quantity']} free" if free else "all out"
    return {"found": {"art": item["art"], "text": f"{item['name']}: {count} on {day:%A}.",
                      "link": f"/items/{item['slug']}?day={day}&from={day}&to={day}"}}


@bp.get("/api/quick-plan")
@access("public")
def quick():
    return render_template("partials/quick_plan.html", quick=quick_plan())
