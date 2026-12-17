"""What visitors, borrowers and stewards can do, using plain forms and no JavaScript."""
import io
import re

import pytest

from tests.web.conftest import Visitor

PUBLIC = ["/", "/board", "/board?view=list", "/items/canopy", "/items/projector", "/plan", "/signup",
          "/how-it-works", "/sources", "/accessibility", "/credits", "/sign-in", "/style",
          "/plan?kind=meal&from=2027-04-24&to=2027-04-25&people=120&place=outdoors&food=yes"]
GROUPS = ["Riverside Choir", "Eastside Food Pantry", "Scout Troop 12", "Maple Street Garden",
          "Oak Hill Band Boosters", "Northgate Reading Club"]
TODAY = {"from": "2027-04-15", "to": "2027-04-15"}


def crawl(browser, start):
    """Follow every link on the site. Returns each page by address."""
    seen, queue = {}, list(start)
    while queue:
        path = queue.pop()
        if path in seen:
            continue
        answer = browser.get(path, follow_redirects=True)
        seen[path] = answer
        if answer.mimetype != "text/html":
            continue
        for link in re.findall(r'(?:href|src|action)="(/[^"]*)"', answer.text):
            link = link.replace("&amp;", "&").split("#")[0]
            # Item pages link to every date, so one address for each item is enough.
            link = re.sub(r"^(/items/[\w-]+)\?.*", r"\1", link)
            if link not in seen and not link.startswith(("/board?", "/plan?")):
                queue.append(link)
    return seen


def test_there_are_no_dead_links(visitor, choir, steward):
    for browser, start in ((visitor, PUBLIC), (choir, ["/dashboard"]), (steward, ["/dashboard"])):
        for path, answer in crawl(browser, start).items():
            # Form addresses that only take POST answer 405 to a GET. They exist.
            assert answer.status_code in (200, 405), path


def test_visitors_never_see_borrower_names(visitor):
    pages = [p for p in PUBLIC if p not in ("/", "/sign-in", "/signup", "/style")]
    for path in [*pages, "/api/board", "/items/canopy/panel"]:
        text = visitor.get(path).text
        assert not [g for g in GROUPS if g in text], path
    # The sign-up form lists the groups to pick from, as the brief asks, and nothing about their loans.
    # The home page names groups in its invented example, but never on the board.
    board = visitor.get("/").text.split('class="pegs')[1].split("</ul>")[0]
    assert not [g for g in GROUPS if g in board]


def test_signed_in_people_see_names(choir):
    assert "Scout Troop 12" in choir.get("/board").text


def test_list_and_board_show_the_same_thing(visitor):
    for day in range(15, 29):
        page = visitor.get(f"/board?day=2027-04-{day}").text
        pegs = re.findall(r'peg__count">([^<]+)<', page)
        rows = re.findall(r"data-row-free>([^<]+)<", page)
        assert pegs == rows and len(pegs) == 24


def test_search_with_a_typing_mistake(visitor):
    page = visitor.get("/board?q=canpy").text
    assert "2 items." in page


def test_nothing_found_offers_a_request(visitor, steward):
    assert "No items match “generator.”" in visitor.get("/board?q=generator").text
    visitor.post("/wishes", {"text": "generator"})
    assert "generator, asked 1 time" in steward.get("/desk/insights").text


def test_whole_loan_without_javascript(choir, steward, conn):
    choir.post("/tray/add", {"item": 15, "quantity": 3, "from": "2027-04-15", "to": "2027-04-16"})
    assert "Reserve 1 item" in choir.get("/tray").text
    page = choir.post("/tray/reserve", {"purpose": "Vigil", "form_key": "k1"}, follow_redirects=True).text
    assert "1 item reserved." in page and "Vigil" in page
    number = conn.execute("SELECT MAX(id) FROM requests").fetchone()[0]
    steward.post(f"/desk/requests/{number}/approve")
    steward.post(f"/desk/requests/{number}/hand-out", {"quantity-15": 3, "form_key": "k2"})
    assert "5 of 8 free" in choir.get("/board").text
    page = steward.post(f"/desk/requests/{number}/check-in", {
        "quantity-15": 3, "good-15": "no", "broken-15": 1, "reason-15": "Cracked", "form_key": "k3"},
        follow_redirects=True).text
    assert "Everything checked in." in page and "Cracked" in page and "Undo" in page
    assert "7 of 8 free" in choir.get("/board").text
    batch = re.search(r'name="batch" value="(\w+)"', page).group(1)
    assert "Undone" in steward.post("/desk/undo", {"batch": batch}, follow_redirects=True).text
    assert "5 of 8 free" in choir.get("/board").text


def test_sending_a_form_twice_makes_one_request(choir, conn):
    before = conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    for _ in range(2):
        choir.post("/tray/add", {"item": 15, "quantity": 1, **TODAY})
        choir.post("/tray/reserve", {"form_key": "same"})
    assert conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == before + 1


def test_short_tray_names_the_item_and_a_fix(choir):
    choir.post("/tray/add", {"item": 7, "quantity": 1, "from": "2027-04-20", "to": "2027-04-20"})
    page = choir.post("/tray/update", TODAY, follow_redirects=True).text
    assert "1 short." in page and "You could use" in page and "Reserve 1 item" not in page


def test_impossible_dates_are_explained(choir):
    choir.post("/tray/add", {"item": 15, "quantity": 1, **TODAY})
    answer = choir.post("/tray/update", {"from": "2027-04-20", "to": "2027-04-18"})
    assert "before the pickup date" in answer.text


def test_item_page_explains_why_and_offers_other_days(visitor):
    page = visitor.get("/items/projector").text
    assert "1 with a group until Thursday, April 15." in page
    assert page.count("/items/projector?from=") == 2 and "Closest substitutes" in page
    assert page.count('class="strip__day') == 60


def test_planner_is_one_screen_and_keeps_answers(visitor):
    page = visitor.get("/plan").text
    for name in ("kind", "from", "to", "people", "place", "food"):
        assert f'name="{name}"' in page
    page = visitor.get("/plan?people=60&place=indoors").text
    assert re.search(r'name="people" type="number"[^>]*value="60"', page)
    assert not re.search(r'id="place"[^>]*checked', page) and re.search(r'id="food"[^>]*checked', page)
    page = visitor.get("/plan?kind=fair&from=2027-04-24&to=2027-04-20&people=60&place=indoors&food=no").text
    assert "before the pickup date" in page and '<option value="fair" selected>' in page
    page = visitor.get("/plan?kind=fair&from=2027-04-24&to=2027-04-24&people=0&place=indoors&food=no").text
    assert "Enter a whole number from 1 to 2000." in page and 'href="#people"' in page


def test_a_switch_that_is_off_still_answers(visitor):
    """The browser sends "outdoors" and then the hidden "indoors" when it is on, or only the second."""
    event = "/plan?kind=meal&from=2027-04-24&to=2027-04-24&people=40&food=no&place="
    assert "40, outdoors" in visitor.get(f"{event}outdoors&place=indoors").text
    assert "40, indoors" in visitor.get(f"{event}indoors").text


def test_planner_lists_every_kind_of_event(visitor, conn):
    kinds = [tuple(row) for row in conn.execute("SELECT slug, name FROM event_types")]
    shown = re.findall(r'<option value="(\w+)"[^>]*>([^<]+)<', visitor.get("/plan").text)
    assert sorted(shown) == sorted(kinds)


def test_every_way_in_opens_the_board_on_saturday(visitor):
    page = visitor.get("/credits").text
    assert 'href="/board?day=2027-04-17"' in page
    assert "Free on Saturday" in visitor.get("/board?day=2027-04-17").text
    assert "Free today" in visitor.get("/board").text


@pytest.mark.parametrize("kind", ["meal", "concert", "fair", "meeting", "drive"])
@pytest.mark.parametrize("place", ["indoors", "outdoors"])
def test_every_number_has_a_source_or_says_house_rule(visitor, kind, place):
    page = visitor.get(f"/plan?kind={kind}&from=2027-04-24&to=2027-04-24&people=90&place={place}&food=yes").text
    rows = page.split('class="lines__row"')[1:]
    assert rows and all("House rule" in row or 'Source: <a class="link" href="https://' in row for row in rows)


def test_plan_reserves_everything_or_nothing(choir, conn):
    answers = {"kind": "meal", "from": "2027-05-20", "to": "2027-05-20", "people": 24, "place": "indoors", "food": "no"}
    page = choir.get("/plan", query_string=answers).text
    quantities = dict(re.findall(r'name="(quantity-\d+)"[^>]*value="(\d+)"', page))
    before = conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    too_many = {**quantities, next(iter(quantities)): "9999"}
    assert "Nothing was reserved." in choir.post("/plan/reserve", {**answers, **too_many}).text
    assert conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == before
    page = choir.post("/plan/reserve", {**answers, **quantities}, follow_redirects=True).text
    assert f"{len(quantities)} items reserved." in page


def test_calendar_file(choir):
    number = re.search(r"/loans/(\d+)/calendar.ics", choir.get("/loans").text).group(1)
    answer = choir.get(f"/loans/{number}/calendar.ics")
    assert answer.mimetype == "text/calendar" and answer.text.startswith("BEGIN:VCALENDAR\r\n")
    assert all(len(line) <= 75 for line in answer.text.split("\r\n"))


def test_waitlist_tells_people_when_an_item_is_free(app, choir, steward, conn):
    from tests.web.conftest import Visitor
    scouts = Visitor(app).sign_in("scouts")
    scouts.post("/waitlist", {"item": 10, "quantity": 1, **TODAY})
    number = conn.execute("SELECT request_id FROM request_lines JOIN requests ON id = request_id "
                          "WHERE item_id = 10 AND status = 'out'").fetchone()[0]
    steward.post(f"/desk/requests/{number}/check-in", {"quantity-10": 1, "quantity-4": 2})
    assert "Projector is free for" in scouts.get("/loans").text


def test_item_editing(steward, visitor):
    bad = steward.post("/desk/items/new", {"name": "", "shelf": "Attic", "quantity": "lots", "carriers": 1, "cleaning_days": 0})
    assert all(text in bad.text for text in ("Enter a name", "Choose one of these shelves", "Enter a quantity"))
    good = {"name": "Popcorn machine", "shelf": "Food service", "quantity": 1, "carriers": 2,
            "cleaning_days": 1, "fits_in_car": "yes", "active": "yes", "art": "coffee-urn"}
    assert steward.post("/desk/items/new", good).status_code == 302
    assert visitor.get("/items/popcorn-machine").status_code == 200
    assert "already an item with that name" in steward.post("/desk/items/new", good).text
    steward.post("/desk/items/popcorn-machine", {**good, "active": "no"})
    assert visitor.get("/items/popcorn-machine").status_code == 404


def test_spreadsheet_import_previews_then_saves(steward, visitor):
    text = ("Name,Shelf,Quantity\nTent heater,Shelter,2\nBad shelf,Attic,1\nLantern,Safety,1\nNo number,Safety,\n")
    page = steward.client.post("/desk/import", data={
        "token": steward.token(), "file": (io.BytesIO(text.encode()), "items.csv")}).text
    assert "1 row ready to add" in page and "3 rows with errors" in page
    assert "This name is already used." in page
    assert visitor.get("/items/tent-heater").status_code == 404
    page = steward.post("/desk/import", {"text": text, "confirm": 1}, follow_redirects=True).text
    assert "1 added to the board." in page
    assert visitor.get("/items/tent-heater").status_code == 200
    wrong = steward.post("/desk/import", {"text": "a,b\n1,2"})
    assert "name, shelf, quantity" in wrong.text


def test_labels(steward, visitor):
    assert "PW-001" in steward.get("/desk/labels").text
    assert b"<svg" in steward.get("/desk/labels/1.svg").data
    assert visitor.get("/i/PW-001").location == "/items/canopy?scanned=yes"
    assert visitor.get("/i/nonsense").status_code == 404


def test_adding_a_person(app, steward):
    from tests.web.conftest import Visitor
    new = {"name": "Ana Ruiz", "organization": "Library Friends", "email": "ana@pegwell.example",
           "role": "borrower", "password": "hang-it-back"}
    assert "10 characters" in steward.post("/desk/people", {**new, "password": "short"}).text
    assert steward.post("/desk/people", new).status_code == 302
    assert "Nothing borrowed yet." in Visitor(app).sign_in("ana").get("/loans").text


def test_live_messages_hold_only_item_numbers(app):
    live = app.config["LIVE"]
    gone = iter([False, False, True])
    stream = live.stream(lambda: next(gone))
    assert "hello" in next(stream)
    live.broadcast([4, 2, 4])
    assert next(stream) == f'data: {{"items": [2, 4], "version": {live.version}}}\n\n'
    assert list(stream) == [] and live.open_streams == 0


def test_the_eleventh_stream_is_asked_to_check_instead(app):
    live = app.config["LIVE"]
    streams = [live.stream(lambda: False) for _ in range(11)]
    first_words = [next(s).split("\n")[0] for s in streams]
    assert first_words == ["event: hello"] * 10 + ["event: full"]


def test_errors_are_friendly(visitor):
    page = visitor.get("/nowhere")
    assert page.status_code == 404 and "Nothing hangs here" in page.text and "Go to the board" in page.text


def test_a_crash_shows_a_plain_page(app, visitor, monkeypatch):
    def broken():
        raise RuntimeError("testing")
    monkeypatch.setitem(app.view_functions, "pages.credits", broken)
    app.config["PROPAGATE_EXCEPTIONS"] = False
    page = visitor.get("/credits")
    assert page.status_code == 500 and "Something broke on our side" in page.text
    assert "RuntimeError" not in page.text


def test_home_is_for_visitors_and_the_dashboard_is_for_everyone_else(app):
    def dock(visitor, path):
        page = visitor.get(path).text.split('aria-label="Main">')[1].split("</nav>")[0]
        return re.findall(r'data-tab="([\w-]+)"', page), " ".join(re.sub(r"<[^>]+>", " ", page).split())

    tabs, words = dock(Visitor(app), "/")
    assert tabs == ["home", "board", "plan", "sign-in"] and words.startswith("Home") and "Tray" not in words
    for name, expected in (("choir", ["home", "board", "plan", "tray"]), ("steward", ["home", "board", "plan"])):
        person = Visitor(app).sign_in(name)
        assert person.get("/").location == "/dashboard"
        assert name != "steward" or person.get("/desk").location == "/dashboard"
        for path in ("/dashboard", "/board"):
            tabs, words = dock(person, path)
            assert tabs == expected and "Home" not in words and words.startswith("Dash board"), path


def test_the_count_of_shared_loans(visitor, steward, choir, conn):
    from pegwell.core.impact import impact
    number = f'data-impact-number>{impact(conn)["loans"]}<'
    for person, path in ((visitor, "/"), (steward, "/dashboard")):
        page = person.get(path).text
        assert number in page and "Demo data</span>" in page and 'href="/how-it-works#count"' in page
    assert "data-impact-number" not in choir.get("/dashboard").text
    assert 'id="count"' in visitor.get("/how-it-works").text
