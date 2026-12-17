"""Shared test set-up: a fresh demo database and a fixed date for every test."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from pegwell import db, seed  # noqa: E402
from pegwell.core import clock  # noqa: E402

TODAY = date(2027, 4, 15)


@pytest.fixture
def today():
    clock.set_today(TODAY)
    yield TODAY
    clock.set_today(None)


@pytest.fixture
def conn(tmp_path, today):
    """A database with the items but no groups or loans."""
    connection = db.connect(tmp_path / "test.db")
    seed.build(connection, demo=False)
    yield connection
    connection.close()


@pytest.fixture
def demo(tmp_path, today):
    connection = db.connect(tmp_path / "demo.db")
    seed.build(connection, demo=True)
    yield connection
    connection.close()


@pytest.fixture
def people(conn):
    """One steward and two borrowers in the empty database. Returns their ids by name."""
    ids = {}
    with db.write(conn):
        for name, role in [("steward", "steward"), ("choir", "borrower"), ("scouts", "borrower")]:
            organization = db.run(conn, "add_organization", name=name, is_demo=0).lastrowid
            ids[name] = db.run(conn, "add_user", name=name, email=f"{name}@test.example",
                               password_hash="x", role=role, membership="member", organization_id=organization).lastrowid
    return ids


@pytest.fixture
def item_id():
    return lambda connection, slug: db.row(connection, "item_by_slug", slug=slug)["id"]
