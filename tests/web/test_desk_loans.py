"""Every card and number on the dashboards opens a page that shows the same count."""
import re
from datetime import date

import pytest

from pegwell import db
from pegwell.core import dashboard, loanbook


def rows_on(page):
    return len(re.findall(r'<li class="job" id="loan-', page))


def figure(page, key):
    part = page.split(f'data-figure="{key}"')[1]
    return int(re.search(r">(\d+)<", part).group(1))


def links(page, name="dash__link"):
    """Addresses of the links with this class, as the browser reads them."""
    return [a.replace("&amp;", "&") for a in re.findall(rf'<a class="[^"]*{name}[^"]*" href="([^"]+)"', page)]


@pytest.mark.parametrize("key, show", [("out", "out"), ("late", "late"), ("meter-out", "handed-out"), ("meter-in", "checked-in")])
def test_each_number_matches_its_list(steward, conn, key, show):
    # Hand something out and check something in first, so no list is empty.
    rows = db.rows(conn, "every_request")
    leaving = next(r for r in rows if r["status"] == "approved" and r["purpose"] == "Planting day")
    back = next(r for r in rows if r["status"] == "out" and r["who"] == "Riverside Choir")
    quantities = {f"quantity-{line['item_id']}": line["quantity"]
                  for line in db.rows(conn, "request_lines", request_id=leaving["id"])}
    steward.post(f"/desk/requests/{leaving['id']}/hand-out", quantities)
    returned = {f"quantity-{line['item_id']}": line["quantity"]
                for line in db.rows(conn, "request_lines", request_id=back["id"])}
    steward.post(f"/desk/requests/{back['id']}/check-in", returned)
    page = steward.get("/dashboard").text
    assert f"show={show}" in page
    assert rows_on(steward.get(f"/desk/loans?show={show}").text) == figure(page, key) > 0


def test_groups_and_units(steward):
    page = steward.get("/dashboard").text
    loans = steward.get("/desk/loans?show=out&sort=group").text
    assert len(re.findall(r"jobs__group", loans)) == figure(page, "groups") == 4
    assert f"{figure(page, 'units')} units in all" in loans


def test_the_work_list_and_the_loans_page_agree(steward):
    page = steward.get("/dashboard").text
    for tab, show in (("going-out", "going-out"), ("coming-back", "coming-back")):
        shown = int(re.search(rf'data-tab-for="{tab}".*?data-number>(\d+)<', page, re.S).group(1))
        assert rows_on(steward.get(f"/desk/loans?show={show}").text) == shown


@pytest.mark.parametrize("now", ["here", "some", "gone"])
def test_the_ring_chart_opens_the_board_with_those_items(steward, now):
    count = figure(steward.get("/dashboard").text, now)
    page = steward.get(f"/board?now={now}").text
    assert len(re.findall(r'<li class="peg" data-item="\d+">', page)) == count > 0
    assert "Show everything" in page and "Show everything" not in steward.get("/board").text
    assert len(steward.get(f"/api/search?now={now}").json["items"]) == count


def test_every_day_matches_its_list(steward, demo, today):
    for day in dashboard.loans_by_day(demo, today):
        found = loanbook.loans_shown(demo, "out", day["day"], today)
        assert len(found) == day["count"], day
    page = steward.get("/desk/loans?day=2027-04-17").text
    assert "Out on Saturday, April 17" in page


def test_the_strip_covers_60_days_with_one_query(demo, today, monkeypatch):
    asked = []
    rows = db.rows
    monkeypatch.setattr(dashboard.db, "rows", lambda conn, name, /, **values: asked.append(name) or rows(conn, name, **values))
    days = dashboard.loans_by_day(demo, today)
    assert asked == ["lines_around"]
    assert (days[0]["day"], days[-1]["day"]) == (date(2027, 4, 10), date(2027, 6, 13)) and len(days) == 65


def test_filters(steward, demo, today):
    everything = loanbook.loans_shown(demo, "all", today, today)
    assert len(everything) == len(db.rows(demo, "every_request"))
    page = steward.get("/desk/loans?show=past&group=Riverside+Choir").text
    assert rows_on(page) > 0 and "Scout Troop 12</h3>" not in page
    for odd in ("show=nonsense", "day=yesterday", "group=Nobody", "show=late&day=2030-01-01"):
        assert steward.get(f"/desk/loans?{odd}").status_code == 200


def test_one_item_can_come_back_but_not_go_out_alone(demo, today):
    later = [loan for loan in loanbook.loans_shown(demo, "out", today, today)]
    assert {loan["action"] for loan in later} == {"check-in"} and all(len(loan["lines"]) == 1 for loan in later)
    from datetime import timedelta
    ahead = loanbook.loans_shown(demo, "out", today + timedelta(days=1), today)
    assert {loan["action"] for loan in ahead if loan["request"]["status"] == "approved"} == {""}


def test_every_card_leads_somewhere(steward, choir, visitor):
    for person in (steward, choir):
        page = person.get("/dashboard").text
        cards = links(page)
        assert len(cards) >= 5
        for address in [*cards, *links(page, "dash__cell"), *links(page, "job__link"), *links(page, "again__link")]:
            path, _, part = address.partition("#")
            answer = person.get(path)
            assert answer.status_code == 200, address
            assert not part or f'id="{part}"' in answer.text, address


def test_the_form_goes_back_to_the_page_it_was_on(steward, conn):
    request = next(r for r in db.rows(conn, "every_request") if r["status"] == "waiting")
    answer = steward.post(f"/desk/requests/{request['id']}/approve", {"next": "/desk/loans?show=all"})
    assert answer.location == "/desk/loans?show=all"


# ---------- Repairs ----------

def test_the_repairs_page(steward, conn):
    ice = db.row(conn, "item_by_slug", slug="ice-chest")["id"]
    page = steward.post("/desk/repairs", {"item": ice, "quantity": 9, "reason": "Cracked"})
    assert "Only 4 are in the shed now" in page.text and 'value="Cracked"' in page.text
    assert steward.post("/desk/repairs", {"item": ice, "quantity": 2, "reason": "Cracked"}).status_code == 302
    page = steward.get("/desk/repairs").text
    assert "2 ice chests sent to repair." in page and "Undo" in page
    batch = re.search(r'name="batch" value="(\w+)"', page).group(1)
    assert "2 of 4 free" in steward.get("/board").text
    steward.post("/desk/undo", {"batch": batch, "next": "/desk/repairs"})
    assert "4 of 4 free" in steward.get("/board").text


def test_the_warning_names_the_loans(steward, conn):
    canopy = db.row(conn, "item_by_slug", slug="canopy")["id"]
    values = {"item": canopy, "quantity": 1, "reason": "Torn"}
    page = steward.post("/desk/repairs", values).text
    assert "1 approved loan will not have enough" in page and "Scout Troop 12, 6 for" in page
    assert steward.post("/desk/repairs", {**values, "sure": "yes"}).status_code == 302


def test_the_repair_card_always_shows(steward, conn, choir, visitor):
    assert "Add a repair" in steward.get("/dashboard").text
    steward.post(f"/desk/repairs/{db.rows(conn, 'open_repairs')[0]['id']}/finish")
    page = steward.get("/dashboard").text
    assert "Nothing is broken." in page and "Add a repair" in page
    assert "Send to repair" in steward.get("/items/canopy").text
    for person in (choir, visitor):
        assert "Send to repair" not in person.get("/items/canopy").text


# ---------- Popularity ----------

def test_only_stewards_receive_popularity(steward, choir, visitor, conn):
    page = steward.get("/items/folding-chair").text
    assert "How popular is this item?" in page and "Average item" in page
    assert 'href="/items/folding-chair#popular"' in steward.get("/desk/insights").text
    for person, refused in ((choir, 403), (visitor, 302)):
        for address in ("/items/folding-chair", "/items/folding-chair?span=weeks", "/items/folding-chair/panel",
                        "/board", "/api/search?q=chair", "/api/board", "/api/find?q=chair"):
            text = person.get(address).text.lower()
            assert "popular" not in text and "average" not in text and "most borrowed" not in text, address
        assert person.get("/desk/insights").status_code == refused
