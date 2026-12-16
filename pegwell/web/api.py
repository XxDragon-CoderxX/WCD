"""The small JSON answers the page scripts ask for, and the live update stream."""
from __future__ import annotations

from flask import Blueprint, Response, current_app, render_template, request

from ..core import clock
from ..core.board import board_data, ruler_days
from ..core.words import long_date
from ..security import access
from .board import find_items
from .common import current_user, get_conn
from .plan import quick_plan

bp = Blueprint("api", __name__)


@bp.get("/events")
@access("public")
def events():
    has_left = request.environ.get("waitress.client_disconnected", lambda: False)
    stream = current_app.config["LIVE"].stream(has_left)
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
        "pegs": board_data(get_conn(), today, show_names=current_user() is not None, only=only),
    }


@bp.get("/api/search")
@access("public")
def search():
    found = find_items(get_conn())
    return {"items": [item["id"] for item in found["items"]], "message": found["message"]}


@bp.get("/api/quick-plan")
@access("public")
def quick():
    return render_template("partials/quick_plan.html", quick=quick_plan())
