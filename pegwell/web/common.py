"""Small helpers shared by the routes: the connection, the user, dates and the tray."""
from __future__ import annotations

import sqlite3
from datetime import date

from flask import current_app, g, request, session

from .. import db, seed
from ..core import clock, reservations
from ..core.board import RULER_DAYS, ruler_days
from ..core.words import plural
from ..security import form_token, new_form_key


def get_conn() -> sqlite3.Connection:
    """One database connection for each page request."""
    if "conn" not in g:
        g.conn = db.connect(current_app.config["DATABASE"])
    return g.conn


def close_connection(_error: BaseException | None = None) -> None:
    conn = g.pop("conn", None)
    if conn is not None:
        conn.close()


def current_user() -> sqlite3.Row | None:
    if "user" not in g:
        user_id = session.get("user")
        found = db.row(get_conn(), "user_by_id", id=user_id) if user_id else None
        # After a reset, or on another copy of the demo, the same number can belong to somebody else.
        g.user = found if found and found["email"] == session.get("email") else None
    return g.user


def sees_names() -> bool:
    """Borrower names are for stewards and confirmed members, never for visitors."""
    user = current_user()
    return user is not None and user["membership"] == "member"


def is_steward() -> bool:
    user = current_user()
    return user is not None and user["role"] == "steward"


def audience_of(user: sqlite3.Row) -> set[str]:
    """Whose loans an account hears about live. Confirmed members share their group's."""
    if user["role"] == "steward":
        return {"steward"}
    own = {f"person-{user['id']}"}
    return own | {f"group-{user['organization_id']}"} if user["membership"] == "member" else own


def announce_change(item_ids: list[int], owner_id: int | None = None) -> None:
    """Tell every open page. Call only after the change is saved.

    `owner_id` is the person whose loan or membership changed. Their group and every steward hear too.
    """
    owner = db.row(get_conn(), "user_by_id", id=owner_id) if owner_id else None
    current_app.config["LIVE"].broadcast(item_ids, {"steward"} | (audience_of(owner) if owner else set()))


def announce_loan(request_id: int) -> None:
    owner = reservations.get_request(get_conn(), request_id)["user_id"]
    announce_change(reservations.items_in(get_conn(), request_id), owner)


def who_for(user: sqlite3.Row) -> str:
    """The name on a borrower's dashboard: the group, or their own name until a steward confirms them."""
    return user["organization"] if user["membership"] == "member" else user["name"]


def initials(user: sqlite3.Row) -> str:
    name = user["name"] if user["role"] == "steward" else who_for(user)
    return "".join(word[0] for word in name.split()[:2]).upper()


def wants_json() -> bool:
    return request.headers.get("Accept", "").startswith("application/json")


def page_values() -> dict:
    """Values every page can use."""
    user = current_user()
    display = request.cookies.get("look", "").split(".")
    return {
        "user": user,
        "initials": initials(user) if user else "",
        "sees_names": sees_names(),
        "notices": db.rows(get_conn(), "unread_notices", user_id=user["id"]) if user else [],
        "is_demo": seed.has_demo(get_conn()),
        "form_token": form_token,
        "form_key": new_form_key,
        "display": {name: name in display for name in ("large", "dark", "still")},
        "here": request.full_path.rstrip("?"),
        "today": clock.today(),
    }


def read_date(text: str | None) -> date | None:
    try:
        return date.fromisoformat(text or "")
    except ValueError:
        return None


def read_number(text: str | None, default: int = 0) -> int:
    """A whole number from a form, or `default` when it is blank or not a number."""
    try:
        return max(0, min(100_000, int((text or "").strip())))
    except ValueError:
        return default


def chosen_day(otherwise: date | None = None) -> date:
    """The day on the ruler: ?day=2027-04-17, or ?offset=2 from the plain form."""
    days = ruler_days(clock.today())
    day = read_date(request.args.get("day"))
    if day is None and "offset" in request.args:
        day = days[min(read_number(request.args["offset"]), RULER_DAYS - 1)]
    return min(max(day or otherwise or days[0], days[0]), days[-1])


def chosen_dates() -> tuple[date, date] | None:
    """The borrower's own dates, from the address or from the tray."""
    today = clock.today()
    pickup, back = read_date(request.args.get("from")), read_date(request.args.get("to"))
    if pickup or back:
        pickup = max(pickup or back, today)
        return pickup, max(back or pickup, pickup)
    tray = get_tray()
    if tray["lines"]:
        return tray["from"], tray["to"]
    return None


# The tray lives in the signed session cookie. Only borrowers have one.

def get_tray() -> dict:
    saved = session.get("tray") or {}
    today = clock.today()
    pickup = max(read_date(saved.get("from")) or today, today)
    back = max(read_date(saved.get("to")) or pickup, pickup)
    return {"from": pickup, "to": back,
            "lines": {int(i): q for i, q in saved.get("lines", {}).items()}}


def save_tray(pickup: date, back: date, lines: dict[int, int]) -> None:
    session["tray"] = {"from": pickup.isoformat(), "to": back.isoformat(),
                       "lines": {str(i): q for i, q in lines.items() if q > 0}}


def empty_tray() -> None:
    session.pop("tray", None)


def tray_summary() -> dict:
    tray = get_tray()
    return {**tray, "count": len(tray["lines"]), "text": plural(len(tray["lines"]), "item")}
