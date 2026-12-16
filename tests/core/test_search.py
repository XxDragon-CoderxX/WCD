import pytest

from pegwell import db
from pegwell.core.search import edit_distance, matches, mistakes_allowed, substitutes
from pegwell.core.stock import load_stock


@pytest.mark.parametrize("a, b, distance", [
    ("table", "table", 0), ("tabel", "table", 1), ("canpy", "canopy", 1),
    ("projecter", "projector", 1), ("megafone", "megaphone", 2), ("", "cone", 4),
])
def test_edit_distance(a, b, distance):
    assert edit_distance(a, b) == distance


def test_mistakes_allowed():
    assert [mistakes_allowed("x" * n) for n in (3, 4, 6, 7)] == [0, 1, 1, 2]


@pytest.mark.parametrize("query, slug", [
    ("canpy", "canopy"), ("megafone", "megaphone"), ("tabel", "folding-table"),
    ("proj", "projector"), ("chiar", "folding-chair"),
])
def test_typos_still_find_items(conn, query, slug):
    assert slug in [i["slug"] for i in db.rows(conn, "active_items") if matches(query, i)]


def test_nonsense_finds_nothing(conn):
    assert not [i for i in db.rows(conn, "active_items") if matches("generator", i)]


def test_substitutes_put_the_same_shelf_first(conn, today):
    items = db.rows(conn, "active_items")
    table = next(i for i in items if i["slug"] == "folding-table")
    found = substitutes(table, items, load_stock(conn), today, today, today)
    assert found[0]["slug"] == "accessible-table"
    assert table["id"] not in [f["id"] for f in found]
