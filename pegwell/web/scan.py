"""The address on every printed label. A steward's phone gets a page with one thing to press, and
everyone else gets the item's page. Opening the address never changes anything.
"""
from __future__ import annotations

from flask import Blueprint, abort, redirect, render_template, url_for

from .. import db
from ..core import catalog, clock, loanbook
from ..core.repairs import in_shed
from ..core.stock import load_stock
from ..security import access
from .common import get_conn, is_steward
from .desk import recent_undo

bp = Blueprint("scan", __name__)


@bp.get("/i/<code>")
@access("public")
def by_code(code: str):
    conn, today = get_conn(), clock.today()
    item = db.row(conn, "item_by_id", id=catalog.id_from_code(code))
    if item is None or not item["active"]:
        abort(404)
    if not is_steward():
        return redirect(url_for("board.item", slug=item["slug"], scanned="yes"))
    # Both lists are sorted by the return date, so late groups come first.
    out = [loan for loan in loanbook.loans_shown(conn, "out", today, today)
           if loan["lines"][0]["item_id"] == item["id"]]
    leaving = [loan for loan in loanbook.loans_shown(conn, "going-out", today, today)
               if any(line["item_id"] == item["id"] for line in loan["lines"])]
    return render_template("pages/scan.html", item=item, out=out, leaving=leaving, undo=recent_undo(),
                           here_now=in_shed(load_stock(conn)[item["id"]]))
