"""The address on a printed label: useful to stewards, harmless to everyone else."""
import re

from pegwell import db


def counts(conn):
    return [conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("movements", "repairs", "decisions")]


def test_opening_the_address_changes_nothing(steward, choir, visitor, conn):
    before = counts(conn)
    for number in range(1, 25):
        assert steward.get(f"/i/PW-{number:03}").status_code == 200
        for person in (choir, visitor):
            answer = person.get(f"/i/PW-{number:03}")
            assert answer.status_code == 302 and answer.location.startswith("/items/")
            page = person.get(answer.location).text
            assert "Finish check in" not in page and "/check-in" not in page and "/hand-out" not in page
    assert counts(conn) == before


def test_the_likeliest_action_is_the_big_one(steward):
    def big(code):
        return re.findall(r'class="button button--main button--wide"[^>]*>(?:<[^>]+>)*([A-Z][a-z ]+)', steward.get(f"/i/{code}").text)
    assert big("PW-009") == ["Check in"], "the megaphone is out"
    assert big("PW-001") == ["Hand out"], "canopies leave today"
    assert big("PW-024") == ["Send to repair"], "the ladder is in the shed"


def test_late_groups_come_first(steward, conn, today):
    # A second group takes tables that are due later than the first group's.
    page = steward.get("/i/PW-004").text
    request = next(r for r in db.rows(conn, "every_request") if r["purpose"] == "Food giveaway")
    lines = {f"quantity-{line['item_id']}": line["quantity"] for line in db.rows(conn, "request_lines", request_id=request["id"])}
    steward.post(f"/desk/requests/{request['id']}/hand-out", lines)
    page = steward.get("/i/PW-004").text
    assert "2 groups have some" in page
    assert page.index("Northgate Reading Club has 2") < page.index("Eastside Food Pantry has 4")


def test_a_check_in_after_scanning(steward, conn):
    request = next(r for r in db.rows(conn, "every_request") if r["status"] == "out" and r["who"] == "Scout Troop 12")
    answer = steward.post(f"/desk/requests/{request['id']}/check-in",
                          {"quantity-9": 1, "scanned": "yes", "next": "/i/PW-009"}, follow_redirects=True).text
    assert "1 megaphone checked in. Ready for the next scan." in answer and "Undo" in answer


def test_a_visitor_can_sign_in_and_come_back(visitor):
    page = visitor.get("/i/PW-009", follow_redirects=True).text
    assert "Steward?" in page and 'href="/sign-in?next=/i/PW-009"' in page
    assert "Steward?" not in visitor.get("/items/megaphone").text
    answer = visitor.post("/sign-in", {"email": "steward@pegwell.example", "password": "hang-it-back", "next": "/i/PW-009"})
    assert answer.location == "/i/PW-009"
