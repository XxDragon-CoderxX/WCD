"""The quick tour: three stops on real pages, offered once. The address says which stop is showing,
so Back, Next and Skip are ordinary links and forms, and js/tour.js only adds the light.
"""
from __future__ import annotations

from flask import Blueprint, Flask, Response, redirect, request, url_for

from ..core import clock
from ..core.dashboard import next_saturday
from ..security import access, safe_next
from .common import current_user

bp = Blueprint("tour", __name__)
ONE_YEAR = 365 * 24 * 60 * 60
# The offer waits on the pages people arrive at, and never in the middle of a task.
OFFERED_ON = ("/", "/board", "/dashboard")


def set_up(app: Flask) -> None:
    app.register_blueprint(bp)
    app.context_processor(tour_values)
    app.after_request(remember)


def stops() -> list[dict[str, str]]:
    """Where each stop is, what it lights, and its one sentence."""
    user, day = current_user(), next_saturday(clock.today())
    board = {"name": "days", "link": url_for("board.board", day=day, tour=1), "title": "The board and its days",
             "text": "Tap a day, and the board shows what is free then."}
    dial = {"name": "dial", "title": "The planner's dial", "text": "Turn the dial to your head count, and the list fills itself in.",
            "link": url_for("plan.plan", kind="meal", people=120, place="outdoors", food="yes", tour=2, **{"from": day, "to": day})}
    if user and user["role"] == "steward":
        last = {"name": "work", "link": url_for("dashboard.home", tour=3), "title": "Your work list",
                "text": "Borrowers have a tray. You have this list of what to approve, hand out and check in."}
    elif user:
        last = {"name": "tray", "link": url_for("board.board", day=day, tour=3), "title": "Your tray",
                "text": "Items you add wait here until you reserve them."}
    else:
        last = {"name": "sign-in", "link": url_for("board.board", day=day, tour=3), "title": "Your tray",
                "text": "Sign in, and your tray appears in this bar to hold what you pick."}
    return [board, dial, last]


def tour_values() -> dict:
    """The stop to show on this page, if any, and whether to offer the tour."""
    all_stops = stops()
    number = request.args.get("tour", "")
    stop = None
    if number in ("1", "2", "3") and all_stops[int(number) - 1]["link"].split("?")[0] == request.path:
        n = int(number)
        stop = {**all_stops[n - 1], "number": n, "back": all_stops[n - 2]["link"] if n > 1 else "",
                "next": all_stops[n]["link"] if n < 3 else ""}
    offered = not stop and request.path in OFFERED_ON and "tour" not in request.cookies
    return {"tour": stop, "offers_tour": offered, "tour_start": all_stops[0]["link"], "tour_leave": leave_to()}


def leave_to() -> str:
    """This same page without the tour."""
    rest = {key: value for key, value in request.args.items() if key != "tour"}
    return url_for(request.endpoint, **(request.view_args or {}), **rest) if request.endpoint and request.method == "GET" else "/"


def remember(response: Response) -> Response:
    """Starting the tour, or saying no to it, is kept in a cookie, so it is never offered twice."""
    if request.args.get("tour") and request.endpoint != "static":
        keep(response)
    return response


def keep(response: Response) -> None:
    response.set_cookie("tour", "seen", max_age=ONE_YEAR, samesite="Lax", httponly=False, secure=request.is_secure)


@bp.post("/tour")
@access("public")
def leave():
    """Skip, Finish and No thanks."""
    response = redirect(safe_next(request.form.get("next"), "/"))
    keep(response)
    return response
