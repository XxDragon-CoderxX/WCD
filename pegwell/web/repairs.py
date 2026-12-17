"""The Repairs page for stewards: what is broken now, the form to add more, and what was fixed."""
from __future__ import annotations

from flask import Blueprint, redirect, render_template, request, url_for

from .. import db
from ..core import clock, repairs
from ..core.errors import AlreadyDone, Problem
from ..core.stock import load_stock
from ..core.words import count_of
from ..security import access
from .common import announce_change, get_conn, read_number
from .desk import offer_undo, recent_undo

bp = Blueprint("repairs", __name__)


def repairs_page(values: dict, error: str = "", affected: list | None = None) -> str:
    conn = get_conn()
    stocks = load_stock(conn)
    items = [{"item": item, "here": repairs.in_shed(stocks[item["id"]])} for item in db.rows(conn, "active_items")]
    return render_template("pages/repairs.html", repairs=db.rows(conn, "open_repairs"),
                           finished=repairs.finished(conn), items=items, values=values, error=error,
                           affected=affected or [], undo=recent_undo())


@bp.get("/desk/repairs")
@access("steward")
def repair_list():
    """?item=canopy fills in the form, for the Send to repair button on other pages."""
    item = db.row(get_conn(), "item_by_slug", slug=request.args.get("item", ""))
    return repairs_page({"item": item["id"] if item else 0, "quantity": 1, "reason": ""})


@bp.post("/desk/repairs")
@access("steward")
def add_repair():
    form = request.form
    values = {"item": read_number(form.get("item")), "quantity": read_number(form.get("quantity")),
              "reason": form.get("reason", "")}
    try:
        batch = repairs.send_to_repair(get_conn(), values["item"], values["quantity"], values["reason"],
                                       clock.today(), form.get("sure") == "yes", form.get("form_key", ""))
    except AlreadyDone:
        return redirect(url_for("repairs.repair_list"))
    except repairs.LoansAffected as warning:
        return repairs_page(values, affected=warning.bookings)
    except Problem as problem:
        return repairs_page(values, str(problem))
    announce_change([values["item"]])
    name = db.row(get_conn(), "item_by_id", id=values["item"])["name"]
    offer_undo(f"{count_of(values['quantity'], name)} sent to repair.", batch)
    return redirect(url_for("repairs.repair_list"))
