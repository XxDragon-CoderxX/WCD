"""How many loans the shed has shared, and with how many groups. Counted from the movements, every time."""
from __future__ import annotations

import sqlite3

from .. import db


def impact(conn: sqlite3.Connection) -> dict[str, int]:
    """One loan is one item that really went out on one request, however many units that was."""
    loans = db.rows(conn, "item_loans")
    return {"loans": len(loans), "groups": len({loan["organization_id"] for loan in loans})}
