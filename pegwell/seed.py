"""Fills a new database: shelves, items, sources and rules, then the demo groups and loans.

Every demo date is counted from today, so the demo never goes stale. The groups are invented.
"""
from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from . import db
from .core import clock

DATA = Path(__file__).parent.parent / "data"
DEMO_PASSWORD = "hang-it-back"
SHELVES = ["Shelter", "Seating", "Sound and screen", "Safety", "Food service", "Moving"]


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def add_catalog(conn: sqlite3.Connection) -> None:
    """Shelves, items, sources, event types and rules. Needed with or without the demo."""
    shelf_ids = {name: db.run(conn, "add_shelf", name=name, position=n).lastrowid
                 for n, name in enumerate(SHELVES)}
    item_ids = {}
    for row in read_csv("items.csv"):
        item_ids[row["slug"]] = db.run(
            conn, "add_item", slug=row["slug"], name=row["name"], shelf_id=shelf_ids[row["shelf"]],
            art=row["art"], quantity=int(row["quantity"]), cleaning_days=int(row["cleaning_days"]),
            size=row["size"], weight=row["weight"], carriers=int(row["carriers"]),
            fits_in_car=int(row["fits_in_car"] == "yes"), included=row["included"],
            notes=row["notes"], bulk=int(row["bulk"]), active=1,
            home_position=int(row["home_position"]) if row["home_position"] else None).lastrowid
    for row in read_csv("sources.csv"):
        db.run(conn, "add_source", **{**row, "verified": int(row["verified"] == "yes")})
    event_ids = {row["slug"]: db.run(conn, "add_event_type", position=n, **row).lastrowid
                 for n, row in enumerate(read_csv("event_types.csv"))}
    for row in read_csv("rules.csv"):
        db.run(conn, "add_rule", event_type_id=event_ids[row["event"]], item_id=item_ids[row["item"]],
               formula=row["formula"], number=float(row["number"]), places=int(row["places"]),
               of_item_id=item_ids.get(row["of_item"]), condition=row["condition"],
               reason=row["reason"], source=row["source"] or None)


@dataclass(frozen=True)
class DemoLoan:
    """One invented loan. Days are counted from today: -2 is two days ago."""
    who: str
    pickup: int
    back: int
    status: str
    purpose: str
    lines: dict[str, int]


CHOIR, PANTRY, SCOUTS = "Riverside Choir", "Eastside Food Pantry", "Scout Troop 12"
GARDEN, BAND, READERS = "Maple Street Garden", "Oak Hill Band Boosters", "Northgate Reading Club"

DEMO_LOANS = [
    # Finished loans: these give items a history and fill the Insights page.
    DemoLoan(PANTRY, -82, -80, "returned", "Coat drive", {"clothing-rack": 5, "folding-table": 8}),
    DemoLoan(CHOIR, -75, -74, "returned", "Fall concert", {"pa-speaker": 1, "folding-chair": 120, "microphone": 2}),
    DemoLoan(SCOUTS, -68, -66, "returned", "Weekend camp", {"canopy": 4, "canopy-weight": 16, "lantern": 8}),
    DemoLoan(GARDEN, -61, -60, "returned", "Seed swap", {"folding-table": 6, "wagon": 2}),
    DemoLoan(BAND, -54, -53, "returned", "Band night", {"pa-speaker": 1, "folding-chair": 140, "canopy": 2}),
    DemoLoan(READERS, -47, -46, "returned", "Film night", {"projector": 1, "projection-screen": 1, "folding-chair": 40}),
    DemoLoan(PANTRY, -40, -39, "returned", "Harvest supper", {"folding-table": 12, "folding-chair": 96, "drink-cooler": 2}),
    DemoLoan(SCOUTS, -33, -32, "returned", "Car wash", {"safety-cone": 24, "megaphone": 1, "canopy": 2}),
    DemoLoan(GARDEN, -26, -25, "returned", "Tool day", {"hand-truck": 2, "wagon": 1, "first-aid-kit": 1}),
    DemoLoan(CHOIR, -19, -18, "returned", "Rehearsal day", {"folding-chair": 60, "coffee-urn": 1}),
    DemoLoan(BAND, -12, -11, "returned", "Bake sale", {"folding-table": 5, "canopy": 2, "canopy-weight": 8}),
    DemoLoan(READERS, -9, -8, "returned", "Author visit", {"pa-speaker": 1, "microphone": 1, "folding-chair": 50}),
    # Out right now. The megaphone is two days late; two other loans are due back today.
    DemoLoan(SCOUTS, -5, -2, "out", "Trail cleanup", {"megaphone": 1}),
    DemoLoan(CHOIR, -1, 0, "out", "Winter concert", {"pa-speaker": 1, "folding-chair": 60}),
    DemoLoan(READERS, -2, 0, "out", "Film night", {"projector": 1, "folding-table": 2}),
    DemoLoan(BAND, -1, 2, "out", "Uniform move", {"hand-truck": 2, "storage-bin": 4}),
    # Going out today.
    DemoLoan(PANTRY, 0, 1, "approved", "Food giveaway", {"canopy": 2, "canopy-weight": 8, "folding-table": 4}),
    DemoLoan(GARDEN, 0, 0, "approved", "Planting day", {"wagon": 1, "safety-cone": 12}),
    # Waiting. Both need drink coolers, and one cooler went to repair after they asked.
    DemoLoan(PANTRY, 3, 4, "waiting", "Holiday lunch", {"drink-cooler": 2, "folding-chair": 40}),
    DemoLoan(BAND, 3, 3, "waiting", "Parade rest stop", {"drink-cooler": 1, "sign-stand": 2}),
    # The next two weeks, so the ruler has something to show on most days.
    DemoLoan(CHOIR, 2, 3, "approved", "Carol sing", {"pa-speaker": 1, "microphone": 2, "lantern": 8}),
    DemoLoan(READERS, 4, 5, "approved", "Story hour", {"projector": 1, "projection-screen": 1}),
    DemoLoan(SCOUTS, 6, 8, "approved", "Winter camp", {"canopy": 6, "canopy-weight": 24, "lantern": 8, "first-aid-kit": 2}),
    DemoLoan(BAND, 5, 6, "approved", "Street fair", {"safety-cone": 24, "sign-stand": 6, "megaphone": 1}),
    DemoLoan(GARDEN, 9, 10, "approved", "Compost day", {"wagon": 2, "hand-truck": 2}),
    DemoLoan(PANTRY, 10, 12, "approved", "Coat drive", {"clothing-rack": 5, "folding-table": 12}),
    DemoLoan(CHOIR, 9, 9, "approved", "Open rehearsal", {"pa-speaker": 1, "coffee-urn": 2}),
    DemoLoan(READERS, 12, 13, "approved", "Book fair", {"folding-chair": 150, "projector": 1}),
]


def add_demo(conn: sqlite3.Connection) -> None:
    """The invented groups, their accounts and their loans."""
    today = clock.today()
    # One hash for every demo account keeps the reset under three seconds.
    password_hash = generate_password_hash(DEMO_PASSWORD)
    users = {}
    for row in read_csv("organizations.csv"):
        group = db.row(conn, "organization_by_name", name=row["name"])
        group_id = group["id"] if group else db.run(
            conn, "add_organization", name=row["name"], is_demo=1).lastrowid
        user_id = db.run(conn, "add_user", name=row["person"], email=row["email"], role=row["role"],
                         password_hash=password_hash, organization_id=group_id,
                         membership="asked" if row["joins"] else "member").lastrowid
        users.setdefault(row["name"], user_id)
    steward = users["Pegwell Shed"]
    items = {item["slug"]: item["id"] for item in db.rows(conn, "all_items")}
    for number, loan in enumerate(DEMO_LOANS):
        _add_loan(conn, loan, number, users[loan.who], steward, items, today)
    db.run(conn, "open_repair", item_id=items["drink-cooler"], quantity=1, batch=None,
           reason="The spout drips. A new one is on order.", at=f"{today} 08:15:00")
    db.run(conn, "add_notice", user_id=users[SCOUTS], at=f"{today} 08:00:00", link="/loans",
           text="The megaphone was due back two days ago. Please return it or ask for more time.")


def _add_loan(conn: sqlite3.Connection, loan: DemoLoan, number: int, user: int, steward: int,
              items: dict[str, int], today: date) -> None:
    pickup, back = today + timedelta(days=loan.pickup), today + timedelta(days=loan.back)
    asked = min(pickup - timedelta(days=9), today - timedelta(days=2))
    # Spread the asking dates out, so "asked first" is easy to see on the desk.
    asked -= timedelta(days=(len(DEMO_LOANS) - number) % 3)
    request = db.run(conn, "add_request", user_id=user, purpose=loan.purpose,
                     pickup=pickup.isoformat(), back=back.isoformat(), status=loan.status,
                     at=f"{asked} {8 + number // 4:02}:{number % 4 * 15:02}:00",
                     decided_by=None if loan.status == "waiting" else steward).lastrowid
    for slug, quantity in loan.lines.items():
        db.run(conn, "add_request_line", request_id=request, item_id=items[slug], quantity=quantity)
        if loan.status in ("out", "returned"):
            db.run(conn, "add_movement", batch=f"demo-{number}-out", item_id=items[slug],
                   request_id=request, kind="out", quantity=quantity, by_user=steward,
                   at=f"{pickup} 09:00:00", reverses=None)
        if loan.status == "returned":
            db.run(conn, "add_movement", batch=f"demo-{number}-in", item_id=items[slug],
                   request_id=request, kind="in", quantity=quantity, by_user=steward,
                   at=f"{back} 17:00:00", reverses=None)


def build(conn: sqlite3.Connection, demo: bool) -> None:
    """Create the tables and fill them, all in one transaction."""
    db.create_tables(conn)
    with db.write(conn):
        add_catalog(conn)
        if demo:
            add_demo(conn)


def accounts_to_show() -> list[dict[str, str]]:
    """The three demo accounts to try: the steward, a borrower with loans, and a brand new one."""
    return [row for row in read_csv("organizations.csv") if row["show"]]


def has_demo(conn: sqlite3.Connection) -> bool:
    return bool(db.value(conn, "count_demo_organizations"))


def unverified_sources(conn: sqlite3.Connection) -> list[str]:
    return [s["slug"] for s in db.rows(conn, "sources") if not s["verified"]]
