"""Opens the SQLite database and runs the named queries kept in queries/*.sql.

No SQL is written in Python. A query is asked for by name: `db.rows(conn, "active_items")`.
This file does not import Flask, so the core logic and the tests can use it directly.
"""
from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).parent
SCHEMA_FILE = HERE / "schema.sql"
UPGRADE_FILE = HERE / "upgrade.sql"
BUSY_TIMEOUT_SECONDS = 15


def load_queries(folder: Path) -> dict[str, str]:
    """Read every .sql file and split it at the `-- name: something` lines."""
    queries: dict[str, str] = {}
    for file in sorted(folder.glob("*.sql")):
        parts = re.split(r"^-- name: (\w+)\s*$", file.read_text(encoding="utf-8"), flags=re.M)
        for name, text in zip(parts[1::2], parts[2::2]):
            if name in queries:
                raise ValueError(f"Two queries are named {name}")
            queries[name] = text.strip()
    return queries


QUERIES = load_queries(HERE / "queries")


def connect(path: str | Path) -> sqlite3.Connection:
    """Open the database with the settings every connection needs."""
    # isolation_level=None means transactions start only where we say so, in write().
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None,
                           check_same_thread=False)
    conn.row_factory = sqlite3.Row
    run(conn, "use_wal")
    run(conn, "use_foreign_keys")
    run(conn, "use_fast_sync")
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))


def bring_up_to_date(conn: sqlite3.Connection) -> None:
    """Add what newer versions of Pegwell need to a database made by an older one."""
    if not value(conn, "has_membership"):
        conn.executescript(UPGRADE_FILE.read_text(encoding="utf-8"))


# The "/" lets a query have a value called "name" without clashing with this argument.
def run(conn: sqlite3.Connection, name: str, /, **values: object) -> sqlite3.Cursor:
    """Run one named query. Values are always passed separately, never pasted into the SQL."""
    return conn.execute(QUERIES[name], values)


def rows(conn: sqlite3.Connection, name: str, /, **values: object) -> list[sqlite3.Row]:
    return run(conn, name, **values).fetchall()


def row(conn: sqlite3.Connection, name: str, /, **values: object) -> sqlite3.Row | None:
    return run(conn, name, **values).fetchone()


def value(conn: sqlite3.Connection, name: str, /, **values: object) -> object:
    found = row(conn, name, **values)
    return None if found is None else found[0]


@contextmanager
def write(conn: sqlite3.Connection) -> Iterator[None]:
    """One all-or-nothing change.

    BEGIN IMMEDIATE takes the write lock at the start. Nobody else can change the
    database between our check and our save, so two people cannot book the same unit.
    """
    run(conn, "begin_write")
    try:
        yield
    except BaseException:
        run(conn, "rollback")
        raise
    run(conn, "commit")
