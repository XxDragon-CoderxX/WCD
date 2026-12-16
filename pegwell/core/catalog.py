"""Checks and saves items, from the edit form or from a spreadsheet."""
from __future__ import annotations

import csv
import io
import re
import sqlite3
from pathlib import Path

from .. import db
from .errors import Problem

ART_FILE = Path(__file__).parent.parent / "static" / "art" / "items.svg"
BLANK = {"name": "", "shelf": "", "art": "storage-bin", "quantity": "1", "cleaning_days": "0",
         "size": "", "weight": "", "carriers": "1", "fits_in_car": "yes", "included": "",
         "notes": "", "active": "yes"}
COLUMNS = ["name", "shelf", "quantity", "cleaning_days", "size", "weight", "carriers",
           "fits_in_car", "included", "notes"]
MOST_ROWS = 500
WHOLE_NUMBERS = {"quantity": ("quantity", 0, 10_000), "cleaning_days": ("number of cleaning days", 0, 30),
                 "carriers": ("number of people to carry it", 1, 20)}


def art_names() -> list[str]:
    return re.findall(r'<symbol id="([\w-]+)"', ART_FILE.read_text(encoding="utf-8"))


def to_form(item: sqlite3.Row) -> dict[str, str]:
    """An item as text, ready to show in the edit form."""
    values = {key: str(item[key]) for key in BLANK}
    values["fits_in_car"] = "yes" if item["fits_in_car"] else "no"
    values["active"] = "yes" if item["active"] else "no"
    return values


def check(conn: sqlite3.Connection, values: dict[str, str]) -> tuple[dict, dict[str, str]]:
    """Turn form text into values we can save, with a plain message for each bad field."""
    errors: dict[str, str] = {}
    cleaned: dict = {key: values.get(key, "").strip()[:300] for key in BLANK}
    if not 1 <= len(cleaned["name"]) <= 60:
        errors["name"] = "Enter a name of 1 to 60 characters."
    shelves = {s["name"].lower(): s["id"] for s in db.rows(conn, "shelves")}
    cleaned["shelf_id"] = shelves.get(cleaned["shelf"].lower())
    if cleaned["shelf_id"] is None:
        names = ", ".join(s["name"] for s in db.rows(conn, "shelves"))
        errors["shelf"] = f"Choose one of these shelves: {names}."
    if cleaned["art"] not in art_names():
        cleaned["art"] = "storage-bin"
    for key, (label, low, high) in WHOLE_NUMBERS.items():
        if cleaned[key].isdecimal() and low <= int(cleaned[key]) <= high:
            cleaned[key] = int(cleaned[key])
        else:
            errors[key] = f"Enter a {label} from {low} to {high}."
    for key in ("fits_in_car", "active"):
        answer = cleaned[key].lower() or "yes"
        if answer not in ("yes", "no"):
            errors[key] = "Enter yes or no."
        cleaned[key] = int(answer == "yes")
    return cleaned, errors


def save(conn: sqlite3.Connection, cleaned: dict, item_id: int | None) -> int:
    """Add a new item, or change one that exists. Returns its id."""
    fields = {key: cleaned[key] for key in (*BLANK, "shelf_id") if key != "shelf"}
    with db.write(conn):
        if item_id is not None:
            db.run(conn, "update_item", id=item_id, **fields)
            return item_id
        slug = re.sub(r"[^a-z0-9]+", "-", cleaned["name"].lower()).strip("-") or "item"
        if db.row(conn, "item_by_slug", slug=slug):
            raise Problem("There is already an item with that name. Choose another name.")
        return db.run(conn, "add_item", slug=slug, bulk=2, home_position=None, **fields).lastrowid


def read_spreadsheet(conn: sqlite3.Connection, text: str) -> list[dict]:
    """Every row, with its errors, so the steward can look before anything is saved."""
    reader = csv.DictReader(io.StringIO(text))
    found = [(name or "").strip().lower() for name in reader.fieldnames or []]
    missing = [name for name in ("name", "shelf", "quantity") if name not in found]
    if missing:
        raise Problem(f"The first row needs these column names: {', '.join(missing)}.")
    reader.fieldnames = found
    taken = {item["name"].lower() for item in db.rows(conn, "all_items")}
    rows = []
    for number, raw in enumerate(reader, start=2):
        if number > MOST_ROWS + 1:
            raise Problem(f"Import {MOST_ROWS} rows or fewer at a time.")
        values = {**BLANK, **{k: (v or "").strip() for k, v in raw.items() if k in COLUMNS and v}}
        cleaned, errors = check(conn, {**values, "quantity": (raw.get("quantity") or "").strip()})
        if values["name"].lower() in taken:
            errors["name"] = "This name is already used."
        taken.add(values["name"].lower())
        rows.append({"number": number, "values": cleaned, "shown": values, "errors": errors})
    if not rows:
        raise Problem("The file has column names but no items. Add at least one row.")
    return rows


def sample_spreadsheet() -> str:
    """A file with the right columns and one row to copy."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    writer.writerow(["Popcorn machine", "Food service", "1", "1", "20 in wide", "45 lb", "2", "yes",
                     "Scoop; power cord", "Let it cool before you clean it."])
    return out.getvalue()


def short_code(item_id: int) -> str:
    return f"PW-{item_id:03}"


def id_from_code(code: str) -> int:
    found = re.fullmatch(r"PW-?(\d{1,9})", code.strip().upper())
    return int(found.group(1)) if found else 0
