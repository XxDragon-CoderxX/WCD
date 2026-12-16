"""Looking after the shed: edit items, import a spreadsheet, print labels, see insights,
and add people. Stewards only."""
from __future__ import annotations

from datetime import timedelta
from io import BytesIO

import segno
from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from .. import db
from ..core import catalog, clock
from ..core.errors import Problem
from ..security import access
from . import accounts
from .common import announce_change, get_conn

bp = Blueprint("shed", __name__)
INSIGHT_DAYS = 90


@bp.get("/desk/items")
@access("steward")
def items():
    return render_template("pages/items.html", items=db.rows(get_conn(), "all_items"))


@bp.get("/desk/items/new")
@access("steward")
def new_item():
    return _item_form(dict(catalog.BLANK), {}, None)


@bp.post("/desk/items/new")
@access("steward")
def new_item_send():
    return _save_item(None)


@bp.get("/desk/items/<slug>")
@access("steward")
def edit_item(slug: str):
    item = _find(slug)
    return _item_form(catalog.to_form(item), {}, item)


@bp.post("/desk/items/<slug>")
@access("steward")
def edit_item_send(slug: str):
    return _save_item(_find(slug))


def _find(slug: str):
    item = db.row(get_conn(), "item_by_slug", slug=slug)
    if item is None:
        abort(404)
    return item


def _item_form(values: dict, errors: dict, item) -> str:
    return render_template("pages/item_form.html", values=values, errors=errors, item=item,
                           shelves=db.rows(get_conn(), "shelves"), arts=catalog.art_names())


def _save_item(item):
    values = {key: request.form.get(key, "").strip() for key in catalog.BLANK}
    cleaned, errors = catalog.check(get_conn(), values)
    if errors:
        return _item_form(values, errors, item), 422
    try:
        item_id = catalog.save(get_conn(), cleaned, item["id"] if item else None)
    except Problem as problem:
        return _item_form(values, {"name": str(problem)}, item), 422
    announce_change([item_id])
    flash(f"{cleaned['name']} saved.", "done")
    return redirect(url_for("shed.items"))


@bp.get("/desk/import")
@access("steward")
def import_items():
    return render_template("pages/import.html", rows=None, text="", error="",
                           columns=catalog.COLUMNS)


@bp.post("/desk/import")
@access("steward")
def import_items_send():
    """First send shows a preview. The second, from the preview, saves it."""
    upload = request.files.get("file")
    try:
        text = upload.read().decode("utf-8-sig") if upload else request.form.get("text", "")
        rows = catalog.read_spreadsheet(get_conn(), text)
    except UnicodeDecodeError:
        return _import_error("That file is not a CSV spreadsheet. Save it as CSV and try again.")
    except Problem as problem:
        return _import_error(str(problem))
    good = [row for row in rows if not row["errors"]]
    if request.form.get("confirm") and good:
        ids = [catalog.save(get_conn(), row["values"], None) for row in good]
        announce_change(ids)
        flash(f"{len(ids)} added to the board.", "done")
        return redirect(url_for("shed.items"))
    return render_template("pages/import.html", rows=rows, good=len(good), text=text, error="",
                           columns=catalog.COLUMNS)


def _import_error(message: str):
    return render_template("pages/import.html", rows=None, text="", error=message,
                           columns=catalog.COLUMNS), 422


@bp.get("/desk/import/sample.csv")
@access("steward")
def import_sample():
    return Response(catalog.sample_spreadsheet(), mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=pegwell-items.csv"})


@bp.get("/desk/labels")
@access("steward")
def labels():
    shown = [{**dict(i), "code": catalog.short_code(i["id"])} for i in db.rows(get_conn(), "active_items")]
    return render_template("pages/labels.html", items=shown)


@bp.get("/desk/labels/<int:item_id>.svg")
@access("steward")
def label_qr(item_id: int):
    """The QR square for one item. It holds the address of the item's page."""
    address = url_for("shed.by_code", code=catalog.short_code(item_id), _external=True)
    picture = BytesIO()
    segno.make(address, error="m").save(picture, kind="svg", border=2, scale=4)
    return Response(picture.getvalue(), mimetype="image/svg+xml")


@bp.get("/i/<code>")
@access("public")
def by_code(code: str):
    """The short address on a printed label."""
    item = db.row(get_conn(), "item_by_id", id=catalog.id_from_code(code))
    if item is None or not item["active"]:
        abort(404)
    return redirect(url_for("board.item", slug=item["slug"]))


@bp.get("/desk/insights")
@access("steward")
def insights():
    conn = get_conn()
    since = (clock.today() - timedelta(days=INSIGHT_DAYS)).isoformat()
    return render_template("pages/insights.html", days=INSIGHT_DAYS,
                           busiest=db.rows(conn, "busiest_items", since=since),
                           idle=db.rows(conn, "idle_items", since=since),
                           turned_away=db.rows(conn, "turned_away_items", since=since),
                           wishes=db.rows(conn, "wishes"))


@bp.get("/desk/people")
@access("steward")
def people():
    return render_template("pages/people.html", people=db.rows(get_conn(), "all_users"), values={},
                           error="")


@bp.post("/desk/people")
@access("steward")
def people_send():
    fields = ("name", "email", "organization", "role", "password")
    values = {key: request.form.get(key, "") for key in fields}
    try:
        accounts.add_account(get_conn(), **values)
    except Problem as problem:
        return render_template("pages/people.html", people=db.rows(get_conn(), "all_users"),
                               values=values, error=str(problem)), 422
    flash(f"{values['name'].strip()} can now sign in.", "done")
    return redirect(url_for("shed.people"))
