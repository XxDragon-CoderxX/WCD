"""Signing up, the item that waits while someone signs in, and who may see what."""
import re
from datetime import timedelta

import pytest

from pegwell.core import clock
from pegwell.web import wanted
from tests.web.conftest import Visitor

TODAY = {"from": "2027-04-15", "to": "2027-04-15"}
JSON = {"Accept": "application/json"}
NEW = {"name": "Robin Park", "new_group": "Hilltop Players", "email": "robin@test.example", "password": "long-enough-1"}
LANTERNS = {"item": 15, "quantity": 2, **TODAY, "next": "/items/lantern?day=2027-04-15"}


def tray(visitor):
    with visitor.client.session_transaction() as session:
        return (session.get("tray") or {}).get("lines", {})


def member(conn, email):
    return conn.execute("SELECT u.*, o.name AS organization FROM users u JOIN organizations o"
                        " ON o.id = u.organization_id WHERE email = ?", (email,)).fetchone()


def test_visitors_have_no_tray_and_every_tray_route_refuses(visitor):
    page = visitor.get("/items/lantern").text
    assert 'data-tab="tray"' not in page and 'action="/tray/add"' not in page
    for path in ("/tray/add", "/tray/update", "/tray/reserve", "/plan/reserve", "/waitlist"):
        assert "/sign-in" in visitor.post(path, {"item": 15, "quantity": 1, **TODAY}).location, path
        assert visitor.post(path, LANTERNS, headers=JSON).status_code == 401, path
    assert "/sign-in" in visitor.get("/tray").location
    assert not tray(visitor)


@pytest.mark.parametrize("how", ["sign in", "sign up"])
def test_an_item_waits_while_someone_signs_in(visitor, how):
    answer = visitor.post("/want", LANTERNS)
    assert answer.location == "/sign-in"
    assert "Sign in to use your tray" in visitor.get("/sign-in").text and "Sign in to use your tray" in visitor.get("/signup").text
    answer = (visitor.post("/signup", NEW) if how == "sign up" else
              visitor.post("/sign-in", {"email": "choir@pegwell.example", "password": "hang-it-back"}))
    assert answer.location == LANTERNS["next"] and tray(visitor) == {"15": 2}
    assert "2 added to your tray." in visitor.get(answer.location).text
    assert "added to your tray" not in visitor.get(answer.location).text


def test_a_planner_list_waits_too(visitor):
    back = "/plan?kind=meal&from=2027-04-24&to=2027-04-24&people=60&place=indoors&food=no"
    visitor.post("/want", {"quantity-1": 2, "quantity-15": 3, "quantity-2": 0, "from": "2027-04-24",
                           "to": "2027-04-24", "next": back})
    answer = visitor.post("/sign-in", {"email": "new@pegwell.example", "password": "hang-it-back"})
    assert answer.location == back and tray(visitor) == {"1": 2, "15": 3}


def test_only_what_is_still_free_is_added(app, visitor):
    visitor.post("/want", {**LANTERNS, "quantity": 5})
    other = Visitor(app).sign_in("pantry")
    other.post("/tray/add", {**LANTERNS, "quantity": 6})
    other.post("/tray/reserve")
    visitor.sign_in("choir")
    assert tray(visitor) == {"15": 2}
    assert "2 added to your tray. Not everything is free for Thursday, April 15 now: lantern, 2 of 5." in visitor.get("/board").text


def test_the_item_is_forgotten_after_30_minutes_or_when_asked(app, visitor, monkeypatch):
    visitor.post("/want", LANTERNS)
    assert visitor.post("/want/forget").location == LANTERNS["next"]
    visitor.sign_in("choir")
    assert not tray(visitor)
    late = Visitor(app)
    late.post("/want", LANTERNS)
    later = clock.now() + timedelta(minutes=31)
    monkeypatch.setattr(wanted.clock, "now", lambda: later)
    late.sign_in("choir")
    assert not tray(late)


def test_a_wanted_item_never_leads_to_another_site(visitor):
    visitor.post("/want", {**LANTERNS, "next": "https://evil.example"})
    assert visitor.post("/sign-in", {"email": "choir@pegwell.example", "password": "hang-it-back"}).location == "/board"
    assert tray(visitor) == {"15": 2}


def test_signing_up_only_ever_makes_a_borrower(visitor, conn):
    answer = visitor.post("/signup", {**NEW, "role": "steward", "membership": "member", "is_steward": "1"})
    assert answer.location == "/dashboard"
    person = member(conn, NEW["email"])
    assert (person["role"], person["organization"], person["membership"]) == ("borrower", "Hilltop Players", "member")
    assert visitor.post("/desk/people/9/confirm").status_code == 403
    page = visitor.get("/dashboard").text
    assert "Your first loan" in page and ">Popular<" in page.replace("\n", "")


def test_no_page_makes_a_steward(steward, conn):
    steward.post("/desk/people", {"name": "Kim", "email": "kim@test.example", "organization": "Kim's group",
                                  "password": "long-enough-1", "role": "steward"})
    assert member(conn, "kim@test.example")["role"] == "borrower"


@pytest.mark.parametrize("change, words", [
    ({"name": ""}, "Enter your name."), ({"password": "short"}, "10 characters or more."),
    ({"new_group": ""}, "enter a new group"), ({"group": "Pegwell Shed"}, "Choose a group from the list")])
def test_sign_up_explains_problems(visitor, conn, change, words):
    assert words in visitor.post("/signup", {**NEW, **change}).text
    assert member(conn, NEW["email"]) is None


def test_a_taken_email_and_a_bad_one_get_the_same_words(visitor):
    def words(email):
        return re.search(r'id="email-error">([^<]+)', visitor.post("/signup", {**NEW, "email": email}).text).group(1)
    assert words("choir@pegwell.example") == words("not an email") == "Check your details or sign in."


def test_sign_ups_are_limited(app):
    for n in range(8):
        assert Visitor(app).post("/signup", {**NEW, "email": f"n{n}@test.example", "new_group": f"Group {n}"}).status_code == 302
    assert "Too many tries." in Visitor(app).post("/signup", NEW).text


@pytest.mark.parametrize("field", ["group", "new_group"])
def test_joining_a_group_that_exists_needs_a_steward(app, steward, conn, field):
    """Picked from the list or typed by hand, the person sees only their own requests until confirmed."""
    person = Visitor(app)
    typed = "Riverside Choir" if field == "group" else "  riverside   CHOIR "
    person.post("/signup", {**NEW, "new_group": "", field: typed})
    assert member(conn, NEW["email"])["membership"] == "asked"
    assert "Winter" not in person.get("/loans").text and "Scout Troop 12" not in person.get("/board").text
    assert "Robin Park" in person.get("/dashboard").text and "A steward still has to confirm" in person.get("/dashboard").text
    group_loan = conn.execute("SELECT r.id FROM requests r JOIN users u ON u.id = r.user_id"
                              " WHERE u.email = 'choir@pegwell.example' LIMIT 1").fetchone()[0]
    assert person.get(f"/loans/{group_loan}/calendar.ics").status_code == 404
    assert "Robin wants to join Riverside Choir" in steward.get("/dashboard").text

    person_id = member(conn, NEW["email"])["id"]
    answer = steward.post(f"/desk/people/{person_id}/confirm", headers=JSON).json
    assert answer["message"] == "Robin Park confirmed."
    assert person.get(f"/loans/{group_loan}/calendar.ics").status_code == 200
    assert "Scout Troop 12" in person.get("/board").text
    steward.post("/desk/undo", {"batch": answer["batch"]})
    assert person.get(f"/loans/{group_loan}/calendar.ics").status_code == 404
    steward.post(f"/desk/people/{person_id}/refuse")
    assert member(conn, NEW["email"])["membership"] == "refused"
    assert "Robin wants to join" not in steward.get("/dashboard").text


def test_one_borrower_cannot_reach_another_groups_loans(app, choir, conn):
    others = [r[0] for r in conn.execute("SELECT r.id FROM requests r JOIN users u ON u.id = r.user_id"
                                         " WHERE u.email <> 'choir@pegwell.example'")]
    before = [tuple(r) for r in conn.execute("SELECT * FROM requests ORDER BY id")]
    assert others
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith(("/loans/<", "/desk/requests/<")):
            continue
        for loan in others:
            path = re.sub(r"<[^>]+>", str(loan), rule.rule, count=1)
            path = re.sub(r"<[^>]+>", "1", path)
            answer = choir.post(path, {"to": "2027-05-01"}) if "POST" in rule.methods else choir.get(path)
            assert answer.status_code in (403, 404), path
    assert [tuple(r) for r in conn.execute("SELECT * FROM requests ORDER BY id")] == before
    for path in ("/dashboard", "/loans"):
        page = choir.get(path).text
        for purpose, in conn.execute("SELECT DISTINCT r.purpose FROM requests r JOIN users u ON u.id = r.user_id"
                                     " WHERE u.email <> 'choir@pegwell.example' AND r.purpose <> ''"):
            assert purpose not in page, path


def test_signing_out_empties_the_tray(choir):
    choir.post("/tray/add", LANTERNS)
    assert tray(choir) == {"15": 2}
    assert choir.post("/sign-out").location == "/"
    assert not tray(choir) and "Borrow it." in choir.get("/").text
