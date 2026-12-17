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
    # Finished loans of the things borrowed less often. With these, every item has enough history for both of its
    # graphs. They come first, so today's work keeps its order.
    DemoLoan(GARDEN, -175, -174, "returned", "Mural day", {"step-ladder": 1, "patio-umbrella": 2, "accessible-table": 1}),
    DemoLoan(CHOIR, -167, -167, "returned", "Ice cream social", {"ice-chest": 2, "patio-umbrella": 3, "accessible-table": 1}),
    DemoLoan(SCOUTS, -158, -157, "returned", "Shed painting", {"step-ladder": 1, "storage-bin": 3, "cord-reel": 1}),
    DemoLoan(PANTRY, -151, -151, "returned", "Senior lunch", {"accessible-table": 3, "coffee-urn": 2, "sign-stand": 2}),
    DemoLoan(CHOIR, -146, -145, "returned", "Costume sort", {"clothing-rack": 3, "storage-bin": 4, "step-ladder": 1}),
    DemoLoan(GARDEN, -143, -142, "returned", "Flower show", {"sign-stand": 4, "patio-umbrella": 3, "accessible-table": 2}),
    DemoLoan(BAND, -136, -135, "returned", "Drum clinic", {"cord-reel": 2, "microphone": 1, "megaphone": 1}),
    DemoLoan(READERS, -131, -130, "returned", "Library fair", {"sign-stand": 3, "accessible-table": 2, "storage-bin": 3}),
    DemoLoan(PANTRY, -126, -125, "returned", "Street lunch", {"patio-umbrella": 4, "ice-chest": 2, "drink-cooler": 2}),
    DemoLoan(SCOUTS, -120, -119, "returned", "Night hike", {"lantern": 6, "first-aid-kit": 1, "megaphone": 1}),
    DemoLoan(CHOIR, -114, -113, "returned", "Benefit auction", {"sign-stand": 2, "coffee-urn": 1, "microphone": 1, "clothing-rack": 1}),
    DemoLoan(GARDEN, -108, -107, "returned", "Gutter cleaning", {"step-ladder": 1, "safety-cone": 8, "hand-truck": 1}),
    DemoLoan(BAND, -102, -101, "returned", "Halftime show", {"megaphone": 1, "cord-reel": 1, "ice-chest": 2, "drink-cooler": 2}),
    DemoLoan(PANTRY, -96, -96, "returned", "Senior lunch", {"accessible-table": 3, "coffee-urn": 2, "patio-umbrella": 2}),
    DemoLoan(READERS, -89, -88, "returned", "Outdoor reading", {"patio-umbrella": 3, "microphone": 1, "sign-stand": 2, "lantern": 4}),
    DemoLoan(SCOUTS, -84, -83, "returned", "Gear sort", {"storage-bin": 5, "clothing-rack": 2, "step-ladder": 1}),
    DemoLoan(GARDEN, -76, -76, "returned", "Apple day", {"patio-umbrella": 3, "accessible-table": 2, "sign-stand": 3, "ice-chest": 1}),
    DemoLoan(BAND, -72, -71, "returned", "Stage setup", {"step-ladder": 1, "cord-reel": 2, "projection-screen": 1, "safety-cone": 10}),
    DemoLoan(PANTRY, -67, -67, "returned", "Senior lunch", {"accessible-table": 3, "coffee-urn": 1, "microphone": 1, "sign-stand": 2}),
    DemoLoan(CHOIR, -62, -61, "returned", "Costume sort", {"clothing-rack": 3, "storage-bin": 5, "step-ladder": 1, "hand-truck": 1}),
    DemoLoan(SCOUTS, -59, -58, "returned", "Lantern walk", {"lantern": 8, "megaphone": 1, "first-aid-kit": 1, "ice-chest": 2}),
    DemoLoan(READERS, -55, -54, "returned", "Patio film", {"patio-umbrella": 2, "cord-reel": 1, "projection-screen": 1, "projector": 1}),
    DemoLoan(GARDEN, -49, -48, "returned", "Garden lunch", {"patio-umbrella": 3, "accessible-table": 2, "drink-cooler": 2}),
    DemoLoan(BAND, -46, -45, "returned", "Field day", {"megaphone": 1, "canopy": 2, "canopy-weight": 8, "ice-chest": 3}),
    DemoLoan(PANTRY, -42, -41, "returned", "Toy sort", {"storage-bin": 6, "hand-truck": 1, "clothing-rack": 2}),
    DemoLoan(CHOIR, -38, -37, "returned", "Stage lights", {"step-ladder": 1, "cord-reel": 1, "microphone": 1}),
    DemoLoan(SCOUTS, -35, -34, "returned", "Safety day", {"first-aid-kit": 2, "safety-cone": 12, "sign-stand": 3}),
    DemoLoan(READERS, -31, -31, "returned", "Volunteer thanks", {"coffee-urn": 1, "accessible-table": 2, "patio-umbrella": 1, "drink-cooler": 1}),
    DemoLoan(BAND, -27, -26, "returned", "Uniform fitting", {"clothing-rack": 1, "storage-bin": 4, "step-ladder": 1}),
    DemoLoan(GARDEN, -24, -23, "returned", "Winter market", {"lantern": 6, "patio-umbrella": 3, "sign-stand": 4, "canopy": 2, "canopy-weight": 8}),
    DemoLoan(PANTRY, -20, -20, "returned", "Senior lunch", {"accessible-table": 3, "ice-chest": 1, "storage-bin": 3, "cord-reel": 1}),
    DemoLoan(CHOIR, -14, -13, "returned", "Tree trimming", {"step-ladder": 1, "lantern": 4, "clothing-rack": 1}),
    DemoLoan(READERS, -10, -10, "returned", "Members' coffee", {"coffee-urn": 1, "accessible-table": 1, "wagon": 1, "sign-stand": 1}),
    DemoLoan(PANTRY, -8, -7, "returned", "Shelf restock", {"storage-bin": 4, "hand-truck": 1, "wagon": 1}),
    # Finished loans: these give items a history, with a busy early stretch, a slow middle and a lively end.
    DemoLoan(READERS, -178, -177, "returned", "Used book sale", {"folding-table": 8, "folding-chair": 20}),
    DemoLoan(SCOUTS, -176, -173, "returned", "Canoe weekend", {"canopy": 2, "ice-chest": 2, "lantern": 6}),
    DemoLoan(CHOIR, -172, -171, "returned", "Songs in the park", {"pa-speaker": 1, "folding-chair": 80, "microphone": 2}),
    DemoLoan(PANTRY, -169, -168, "returned", "Family picnic", {"canopy": 3, "folding-table": 8, "drink-cooler": 2}),
    DemoLoan(GARDEN, -166, -165, "returned", "Open garden day", {"wagon": 2, "sign-stand": 2, "patio-umbrella": 2}),
    DemoLoan(BAND, -163, -162, "returned", "Summer band camp", {"megaphone": 1, "drink-cooler": 2, "canopy": 2}),
    DemoLoan(READERS, -160, -159, "returned", "Outdoor film", {"projector": 1, "projection-screen": 1, "folding-chair": 70, "cord-reel": 1}),
    DemoLoan(PANTRY, -157, -156, "returned", "Back to school supplies", {"folding-table": 10, "storage-bin": 6}),
    DemoLoan(CHOIR, -154, -154, "returned", "Voice workshop", {"folding-chair": 40, "microphone": 1}),
    DemoLoan(SCOUTS, -152, -150, "returned", "Skills camp", {"canopy": 4, "canopy-weight": 16, "first-aid-kit": 1}),
    DemoLoan(GARDEN, -148, -147, "returned", "Harvest stand", {"folding-table": 3, "canopy": 1, "hand-truck": 1}),
    DemoLoan(BAND, -145, -144, "returned", "Parade", {"safety-cone": 20, "megaphone": 1, "wagon": 1}),
    DemoLoan(PANTRY, -141, -140, "returned", "Community breakfast", {"folding-table": 12, "folding-chair": 90, "coffee-urn": 2}),
    DemoLoan(READERS, -138, -137, "returned", "Poetry evening", {"pa-speaker": 1, "microphone": 1, "folding-chair": 45}),
    DemoLoan(SCOUTS, -134, -132, "returned", "Lake cleanup", {"first-aid-kit": 1, "safety-cone": 12, "ice-chest": 1}),
    DemoLoan(CHOIR, -129, -128, "returned", "Benefit concert", {"pa-speaker": 1, "folding-chair": 130}),
    DemoLoan(GARDEN, -123, -122, "returned", "Mulch delivery", {"wagon": 2, "hand-truck": 2}),
    DemoLoan(PANTRY, -117, -116, "returned", "Food drive", {"hand-truck": 1, "storage-bin": 8, "folding-table": 4}),
    DemoLoan(BAND, -110, -109, "returned", "Instrument swap", {"folding-table": 6, "clothing-rack": 2}),
    DemoLoan(READERS, -104, -103, "returned", "Film night", {"projector": 1, "projection-screen": 1, "folding-chair": 50}),
    DemoLoan(SCOUTS, -99, -97, "returned", "Autumn camp", {"canopy": 3, "lantern": 8, "ice-chest": 2}),
    DemoLoan(CHOIR, -95, -95, "returned", "Open rehearsal", {"folding-chair": 60}),
    DemoLoan(GARDEN, -91, -90, "returned", "Bulb planting", {"wagon": 1, "folding-table": 2}),
    DemoLoan(BAND, -87, -86, "returned", "Car park concert", {"pa-speaker": 1, "folding-chair": 100, "canopy": 2, "cord-reel": 1}),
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
    DemoLoan(CHOIR, -70, -69, "returned", "Choir social", {"coffee-urn": 1, "folding-table": 4}),
    DemoLoan(READERS, -64, -63, "returned", "Story hour", {"folding-chair": 30, "projector": 1}),
    DemoLoan(GARDEN, -57, -56, "returned", "Leaf day", {"wagon": 2, "safety-cone": 6}),
    DemoLoan(PANTRY, -51, -50, "returned", "Soup supper", {"folding-chair": 80, "folding-table": 10}),
    DemoLoan(SCOUTS, -44, -43, "returned", "Popcorn sale", {"canopy": 1, "folding-table": 2}),
    DemoLoan(BAND, -37, -36, "returned", "Winter drumline", {"folding-chair": 60, "megaphone": 1}),
    DemoLoan(CHOIR, -30, -29, "returned", "Festival of song", {"pa-speaker": 1, "folding-chair": 140, "microphone": 2}),
    DemoLoan(READERS, -28, -27, "returned", "Book swap", {"folding-table": 7}),
    DemoLoan(PANTRY, -23, -22, "returned", "Coat drive", {"clothing-rack": 4, "folding-table": 6, "hand-truck": 1}),
    DemoLoan(BAND, -21, -20, "returned", "Pancake morning", {"folding-chair": 110, "folding-table": 12, "drink-cooler": 1}),
    DemoLoan(SCOUTS, -17, -15, "returned", "Cabin weekend", {"lantern": 8, "first-aid-kit": 1, "ice-chest": 1}),
    DemoLoan(GARDEN, -16, -15, "returned", "Wreath workshop", {"folding-table": 4, "folding-chair": 24}),
    DemoLoan(READERS, -15, -14, "returned", "Holiday film", {"projector": 1, "projection-screen": 1, "folding-chair": 60}),
    DemoLoan(PANTRY, -13, -13, "returned", "Meal packing", {"folding-table": 6, "storage-bin": 6}),
    DemoLoan(CHOIR, -7, -6, "returned", "Dress rehearsal", {"pa-speaker": 1, "folding-chair": 70, "microphone": 1}),
    DemoLoan(GARDEN, -6, -5, "returned", "Tree sale", {"canopy": 2, "folding-table": 3, "wagon": 1}),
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
    # Further ahead: 2 to 8 weeks, so the 60-day strip has something to show.
    DemoLoan(CHOIR, 17, 18, "approved", "New year concert", {"pa-speaker": 1, "folding-chair": 120, "microphone": 2}),
    DemoLoan(SCOUTS, 22, 25, "approved", "Snow camp", {"canopy": 3, "storage-bin": 4, "first-aid-kit": 1}),
    DemoLoan(PANTRY, 29, 30, "approved", "Community lunch", {"folding-table": 10, "folding-chair": 90}),
    DemoLoan(READERS, 39, 40, "approved", "Film night", {"projector": 1, "projection-screen": 1, "folding-chair": 50}),
    DemoLoan(BAND, 50, 52, "approved", "Winter festival", {"canopy": 4, "canopy-weight": 16, "pa-speaker": 1, "safety-cone": 20}),
    DemoLoan(CHOIR, 56, 56, "approved", "Open rehearsal", {"folding-chair": 60, "coffee-urn": 1}),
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
    # Spread the asking dates out, so "asked first" is easy to see on the desk. The spread counts from the
    # end of the list, so adding loans at the end in threes keeps today's work in the same order.
    asked -= timedelta(days=(len(DEMO_LOANS) - number) % 3)
    request = db.run(conn, "add_request", user_id=user, purpose=loan.purpose,
                     pickup=pickup.isoformat(), back=back.isoformat(), status=loan.status,
                     at=f"{asked} {8 + number * 5 // 60:02}:{number * 5 % 60:02}:00",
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
