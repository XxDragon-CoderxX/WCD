"""The count of shared loans, checked against the requests instead of the movements."""
from pegwell import db, seed
from pegwell.core import ledger
from pegwell.core.impact import impact


def by_hand(conn):
    rows = conn.execute("""SELECT u.organization_id FROM requests r JOIN request_lines l ON l.request_id = r.id
        JOIN users u ON u.id = r.user_id WHERE r.status IN ('out', 'returned')""").fetchall()
    return {"loans": len(rows), "groups": len({row[0] for row in rows})}


def test_it_matches_a_separate_count(demo):
    assert impact(demo) == by_hand(demo)


def test_a_hand_out_counts_until_it_is_undone(demo):
    before = impact(demo)["loans"]
    request = next(r for r in db.rows(demo, "every_request") if r["purpose"] == "Food giveaway")
    lines = {line["item_id"]: line["quantity"] for line in db.rows(demo, "request_lines", request_id=request["id"])}
    batch = ledger.hand_out(demo, request["id"], lines, 1)
    assert impact(demo)["loans"] == before + 3
    ledger.undo(demo, batch, 1)
    assert impact(demo)["loans"] == before


def test_an_empty_shed_has_shared_nothing(tmp_path):
    conn = db.connect(tmp_path / "empty.db")
    seed.build(conn, demo=False)
    assert impact(conn) == {"loans": 0, "groups": 0}
    conn.close()
