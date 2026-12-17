"""Permissions on every route, form tokens, headers, cookies and sign-in limits."""
import re

import pytest

SAMPLE = {"slug": "canopy", "request_id": 1, "item_id": 1, "repair_id": 1, "person_id": 9, "code": "PW-001"}
EXPECTED_STEWARD = ("/desk",)
EXPECTED_BORROWER = ("/loans", "/waitlist", "/tray", "/plan/reserve")
EXPECTED_ACCOUNT = ("/dashboard", "/account", "/notices")


def routes(app):
    for rule in app.url_map.iter_rules():
        if rule.endpoint != "static":
            path = re.sub(r"<(?:\w+:)?(\w+)>", lambda m: str(SAMPLE[m[1]]), rule.rule)
            yield rule, path, "POST" if "POST" in rule.methods else "GET"


def test_every_route_names_who_may_use_it(app):
    for rule, path, _method in routes(app):
        level = getattr(app.view_functions[rule.endpoint], "access_level", None)
        expected = ("steward" if path.startswith(EXPECTED_STEWARD)
                    else "borrower" if path.startswith(EXPECTED_BORROWER)
                    else "account" if path.startswith(EXPECTED_ACCOUNT) else "public")
        assert level == expected, rule


def test_visitors_are_sent_to_sign_in(app, visitor):
    for _rule, path, method in routes(app):
        if not path.startswith(EXPECTED_STEWARD + EXPECTED_BORROWER + EXPECTED_ACCOUNT):
            continue
        answer = visitor.post(path) if method == "POST" else visitor.get(path)
        assert answer.status_code == 302 and "/sign-in" in answer.location, path


def test_borrowers_cannot_use_steward_routes(app, choir):
    for _rule, path, method in routes(app):
        if path.startswith(EXPECTED_STEWARD):
            answer = choir.post(path) if method == "POST" else choir.get(path)
            assert answer.status_code == 403, path


def test_every_change_needs_the_form_token(app, steward):
    for _rule, path, method in routes(app):
        if method == "POST":
            assert steward.client.post(path, data={}).status_code == 400, path
            assert steward.client.post(path, data={"token": "wrong"}).status_code == 400, path


def test_other_groups_loans_are_hidden(choir, conn):
    other = conn.execute("SELECT id FROM requests WHERE user_id <> 2 LIMIT 1").fetchone()[0]
    assert choir.get(f"/loans/{other}/calendar.ics").status_code == 404
    assert choir.post(f"/loans/{other}/cancel").status_code == 404


def test_headers_and_cookies(app, visitor):
    answer = visitor.get("/")
    assert answer.headers["Content-Security-Policy"] == (
        "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert answer.headers["Referrer-Policy"] == "same-origin"
    cookie = answer.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Secure" not in cookie
    secure = app.test_client().get("/credits", base_url="https://localhost").headers["Set-Cookie"]
    assert "Secure" in secure


def test_sign_in_never_says_which_part_was_wrong(visitor):
    def message(email):
        page = visitor.post("/sign-in", {"email": email, "password": "wrong password"}).text
        return re.search(r'field__error"[^>]*>([^<]+)', page).group(1)
    assert message("choir@pegwell.example") == message("nobody@pegwell.example")


def test_five_wrong_passwords_mean_a_wait(visitor):
    wrong = {"email": "choir@pegwell.example", "password": "wrong password"}
    for _ in range(5):
        assert "do not match" in visitor.post("/sign-in", wrong).text
    right = {"email": "choir@pegwell.example", "password": "hang-it-back"}
    answer = visitor.post("/sign-in", right)
    assert "Wait one minute" in answer.text


def test_stewards_have_no_tray(app, steward):
    for _rule, path, method in routes(app):
        if path.startswith(EXPECTED_BORROWER):
            answer = steward.post(path) if method == "POST" else steward.get(path)
            assert answer.status_code == 302 and answer.location == "/dashboard", path
    assert steward.post("/tray/add", headers={"Accept": "application/json"}).status_code == 403
    assert 'data-tab="tray"' not in steward.get("/board").text


def test_signing_in_makes_a_new_session_and_keeps_the_wanted_item(visitor):
    visitor.post("/want", {"item": 15, "quantity": 2, "from": "2027-04-15", "to": "2027-04-15"})
    before = visitor.token()
    visitor.sign_in("choir")
    assert visitor.token() != before
    assert "Lantern" in visitor.get("/tray").text


@pytest.mark.parametrize("target", ["https://evil.example", "//evil.example", "/\\evil.example", "javascript:x"])
def test_sign_in_never_sends_people_to_another_site(visitor, target):
    answer = visitor.post("/sign-in", {"email": "choir@pegwell.example", "password": "hang-it-back", "next": target})
    assert answer.location == "/dashboard"


@pytest.mark.parametrize("nasty", ["' OR 1=1 --", "<script>alert(1)</script>", "%", "a" * 5000])
def test_odd_search_text_is_harmless(visitor, nasty):
    answer = visitor.get("/board", query_string={"q": nasty})
    assert answer.status_code == 200 and "<script>alert" not in answer.text
