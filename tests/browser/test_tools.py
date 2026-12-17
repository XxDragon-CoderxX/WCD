"""The tools for stewards and borrowers added with the tour, used the way a person would."""
import pytest

from tests.browser.conftest import SIZES, let_it_settle, wait_until
from tests.browser.test_quality import run_axe

LOOKS = ["light", "dark"]


@pytest.fixture
def look_page(open_page, site):
    """open_page, with dark mode already on when asked."""
    def make(size, user=None, look="light", **options):
        page = open_page(size, user, **options)
        if look == "dark":
            page.context.add_cookies([{"name": "look", "value": "dark", "url": site}])
        return page
    return make


# ---------- Cards ----------

@pytest.mark.parametrize("look", LOOKS)
@pytest.mark.parametrize("size", SIZES)
def test_cards_open_their_page(look_page, size, look):
    page = look_page(size, "steward", look)
    for title, address in (("Loans out today", "/desk/loans?show=out"), ("Where everything is", "/board"),
                           ("Handed out", "/desk/loans?show=handed-out")):
        page.goto("/dashboard")
        let_it_settle(page)
        card = page.locator(".dash__panel--link", has=page.get_by_role("link", name=title, exact=True))
        # A press on an empty corner of the card, not on its title.
        box = card.bounding_box()
        card.click(position={"x": box["width"] - 12, "y": 12})
        page.wait_for_url(f"**{address}")


def test_buttons_in_a_card_do_not_open_it(open_page):
    page = open_page("laptop", "choir")
    page.locator("summary", has_text="Ask for more time").click()
    assert page.get_by_label("New return date").is_visible()
    plus = page.get_by_role("button", name="Five more people")
    plus.click()
    assert page.url.endswith("/dashboard")
    page.get_by_role("link", name="Next event").click()
    page.wait_for_url("**/plan?**people=125**")


def test_a_card_lights_up_without_moving_anything(open_page):
    page = open_page("laptop", "steward")
    let_it_settle(page)
    where = "JSON.stringify([...document.querySelectorAll('.dash__panel')].slice(1).map(e => [e.offsetLeft, e.offsetTop, e.offsetWidth]))"
    before = page.evaluate(where)
    shown = "getComputedStyle(document.querySelector('#out-title .dash__link'), '::after').opacity"
    assert page.evaluate(shown) == "0"
    page.locator("#out-title").hover()
    wait_until(page, f"{shown} === '1'")
    assert page.evaluate(where) == before
    page.mouse.move(2, 2)
    wait_until(page, f"{shown} === '0'")
    page.locator("#out-title a").focus()
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    wait_until(page, f"{shown} === '1'")


def test_less_motion_keeps_the_border_and_drops_the_lift(open_page):
    page = open_page("laptop", "steward", reduced_motion="reduce")
    page.locator("#out-title").hover()
    assert page.evaluate("getComputedStyle(document.querySelector('#out-title .dash__link'), '::after').opacity") == "1"
    assert page.evaluate("getComputedStyle(document.querySelector('.accent')).transform") == "none"


def test_checking_in_from_the_loans_page(open_page):
    page = open_page("phone", "steward")
    page.goto("/desk/loans?show=late")
    page.locator("summary", has_text="Check in Scout Troop 12").click()
    page.get_by_role("button", name="Finish check in for Scout Troop 12").click()
    page.get_by_text("Nothing is late.").wait_for()
    page.get_by_role("button", name="Undo").click()
    page.locator(".job", has_text="Scout Troop 12").wait_for()


# ---------- Loans by day ----------

SPAN = "document.querySelector('[data-week-span]').textContent"
CHOSEN = "document.querySelector('.week__day[aria-current]').dataset.day"


def test_the_strip_reaches_day_60_with_the_buttons(look_page):
    page = look_page("laptop", "steward", "dark")
    later, today = page.get_by_role("button", name="Later days"), page.get_by_role("button", name="Today", exact=True)
    assert page.evaluate(SPAN) == "April 15 to April 21" and today.is_hidden()
    for _ in range(8):
        before = page.evaluate(SPAN)
        later.click()
        wait_until(page, f"{SPAN} !== '{before}'")
        page.wait_for_timeout(700)
    assert page.evaluate(SPAN) == "June 7 to June 13" and later.get_attribute("aria-disabled") == "true"
    page.locator(".week__day").last.click()
    assert page.evaluate(CHOSEN) == "2027-06-13"
    today.click()
    wait_until(page, f"{SPAN} === 'April 15 to April 21'")
    assert page.evaluate(CHOSEN) == "2027-04-15" and today.is_hidden()


def test_the_strip_by_keyboard(open_page):
    page = open_page("tablet", "steward")
    page.locator(".week__day[aria-current]").focus()
    page.keyboard.press("ArrowRight")
    page.keyboard.press("PageDown")
    assert page.evaluate(CHOSEN) == "2027-04-23"
    assert "on Friday, April 23" in page.locator("[data-week-title]").inner_text()
    page.keyboard.press("End")
    wait_until(page, f"{SPAN} === 'June 7 to June 13'")
    assert page.evaluate("document.activeElement.dataset.day") == "2027-06-13"
    page.keyboard.press("Home")
    wait_until(page, f"{SPAN} === 'April 15 to April 21'")


def test_the_strip_by_wheel_and_touch(open_page):
    page = open_page("laptop", "steward")
    page.locator("[data-week-scroll]").scroll_into_view_if_needed()
    page.locator("[data-week-scroll]").hover()
    page.mouse.wheel(9000, 0)
    wait_until(page, f"{SPAN} === 'June 7 to June 13'")
    # Dragging the scroll bar back to the start.
    slider = page.get_by_role("slider", name="Scroll through the days")
    slider.evaluate("e => e.scrollIntoView({ block: 'center' })")
    bar = slider.bounding_box()
    assert bar["height"] >= 44
    middle = bar["y"] + bar["height"] / 2
    page.mouse.move(bar["x"] + bar["width"] - 12, middle)
    page.mouse.down()
    page.mouse.move(bar["x"] + 5, middle, steps=12)
    page.mouse.up()
    wait_until(page, f"{SPAN} === 'April 15 to April 21'")
    phone = open_page("phone", "steward", has_touch=True, is_mobile=True)
    strip = phone.locator("[data-week-scroll]")
    strip.scroll_into_view_if_needed()
    box = strip.bounding_box()
    touch = phone.context.new_cdp_session(phone)
    for _ in range(9):
        touch.send("Input.synthesizeScrollGesture", {"x": box["x"] + box["width"] - 30, "y": box["y"] + 60, "xDistance": -(box["width"] - 40), "yDistance": 0, "speed": 2500})
    wait_until(phone, f"{SPAN} === 'June 7 to June 13'")
    strip.locator(".week__day").last.tap()
    assert phone.evaluate(CHOSEN) == "2027-06-13"
    phone.get_by_role("link", name="See these loans").click()
    phone.wait_for_url("**/desk/loans?day=2027-06-13")


def test_a_day_without_javascript(open_page):
    page = open_page("laptop", "steward", java_script_enabled=False)
    page.goto("/dashboard?day=2027-05-20")
    assert "on Thursday, May 20" in page.locator("[data-week-title]").inner_text()


# ---------- Repairs ----------

@pytest.mark.parametrize("size, look", [("phone", "dark"), ("tablet", "light"), ("laptop", "dark")])
def test_a_repair_reaches_every_screen_and_can_be_undone(look_page, size, look):
    board = look_page("laptop", None, look)
    board.goto("/board")
    board.locator("html[data-board-ready=yes]").wait_for(state="attached")
    board.wait_for_timeout(400)
    count = "document.querySelector('.peg__link[data-slug=\"wagon\"] .peg__count').textContent"
    assert board.evaluate(count) == "1 of 2 free"
    page = look_page(size, "steward", look)
    page.goto("/items/wagon")
    page.get_by_role("link", name="Send to repair").click()
    page.get_by_label("What is wrong").fill("Flat tire")
    page.get_by_role("button", name="Send to repair").click()
    page.get_by_text("will not have enough").wait_for()
    assert page.evaluate("document.activeElement.matches('[data-summary]')")
    page.get_by_role("button", name="Send to repair anyway").click()
    page.locator("[data-undo]", has_text="1 wagon sent to repair.").wait_for()
    wait_until(board, f"{count} === '0 of 2 free'")
    page.get_by_role("button", name="Undo").click()
    wait_until(board, f"{count} === '1 of 2 free'")
    wait_until(page, "!document.querySelector('[data-live-part]').textContent.includes('Wagon')")


# ---------- Popularity ----------

def test_the_graph_by_mouse_and_keyboard(look_page):
    page = look_page("phone", "steward", "dark")
    page.goto("/items/folding-chair#popular")
    points = page.locator("[data-span=months] .graph__point")
    tip = "getComputedStyle(document.activeElement.querySelector('.graph__tip')).opacity"
    points.nth(3).focus()
    assert page.evaluate(tip) == "1"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.innerText").startswith("March:")
    page.get_by_label("12 weeks").check()
    assert points.first.is_hidden() and page.locator("[data-span=weeks] .graph__point").count() == 12


# ---------- Scanning a label ----------

@pytest.mark.parametrize("look", LOOKS)
def test_scan_check_in_and_undo(look_page, look):
    page = look_page("phone", "steward", look)
    page.goto("/i/PW-009")
    page.get_by_role("button", name="Check in for Scout Troop 12").click()
    page.locator("[data-undo]", has_text="1 megaphone checked in. Ready for the next scan.").wait_for()
    page.get_by_text("1 of 1 in the shed now.").wait_for()
    page.get_by_role("button", name="Undo").click()
    page.get_by_role("button", name="Check in for Scout Troop 12").wait_for()


# ---------- Reserving from the calendar ----------

def day(page, date):
    return page.locator(f"[data-days] [data-day='{date}']")


def band(page):
    return page.evaluate("[...document.querySelectorAll('[data-days] [aria-current]')].map(d => d.dataset.day)")


@pytest.mark.parametrize("look", LOOKS)
@pytest.mark.parametrize("size", SIZES)
def test_tap_a_day_then_a_later_day_and_reserve_exactly_those(look_page, size, look):
    page = look_page(size, "choir", look)
    page.goto("/items/lantern")
    day(page, "2027-05-07").click()
    page.locator(".reserve__dates", has_text="Friday, May 7").wait_for()
    assert band(page) == ["2027-05-07"]
    day(page, "2027-05-09").click()
    page.locator(".reserve__dates", has_text="May 7 to 9").wait_for()
    assert band(page) == ["2027-05-07", "2027-05-08", "2027-05-09"]
    assert page.get_by_label("Pick up").input_value() == "2027-05-07" and page.get_by_label("Return", exact=True).input_value() == "2027-05-09"
    bar = page.get_by_role("region", name="The days you chose")
    bar.get_by_role("button", name="One more").click()
    bar.get_by_role("button", name="Add to tray").click()
    page.locator("[data-tray-count]", has_text="1").wait_for()
    page.goto("/tray")
    page.get_by_role("button", name="Reserve").click()
    page.wait_for_url("**/loans")
    row = page.locator(".loan", has_text="May 7 to 9")
    assert "Lantern, 2" in row.inner_text()


def test_tapping_again_starts_over_and_the_fields_agree(open_page):
    page = open_page("laptop", "choir")
    page.goto("/items/lantern")
    for date, expected in (("2027-05-07", 1), ("2027-05-09", 3), ("2027-05-11", 1), ("2027-05-04", 1), ("2027-05-05", 2)):
        day(page, date).click()
        wait_until(page, f"document.querySelectorAll('[data-days] [aria-current]').length === {expected} && document.activeElement.dataset.day === '{date}'")
    page.get_by_label("Pick up").fill("2027-05-03")
    page.locator(".reserve__dates", has_text="May 3 to 5").wait_for()
    page.get_by_role("link", name="Clear these days").click()
    page.locator("[data-reserve]").wait_for(state="detached")


def test_a_visitor_chooses_days_and_signs_in_halfway(open_page):
    page = open_page("phone")
    page.goto("/items/lantern")
    day(page, "2027-05-07").click()
    page.locator(".reserve__dates", has_text="Friday, May 7").wait_for()
    day(page, "2027-05-08").click()
    page.locator(".reserve__dates", has_text="May 7 to 8").wait_for()
    page.locator("[data-reserve]").get_by_role("button", name="Add to tray").click()
    page.get_by_role("dialog").get_by_role("link", name="Sign in").click()
    page.get_by_label("Email").fill("garden@pegwell.example")
    page.get_by_label("Password", exact=True).fill("hang-it-back")
    page.locator("main form[action='/sign-in']").get_by_role("button", name="Sign in").click()
    page.locator(".message", has_text="1 added to your tray.").wait_for()
    page.goto("/tray")
    assert (page.locator("[name=from]").first.input_value(), page.locator("[name=to]").first.input_value()) == ("2027-05-07", "2027-05-08")


@pytest.mark.parametrize("size", ["phone", "laptop"])
def test_the_calendar_by_keyboard_and_the_bar_stays_clear(open_page, size):
    page = open_page(size, "choir")
    page.goto("/items/lantern")
    day(page, "2027-04-15").focus()
    page.keyboard.press("ArrowRight")
    assert page.evaluate("document.activeElement.innerText").startswith("Friday, April 16.")
    page.keyboard.press("Enter")
    page.locator("[data-reserve]").wait_for()
    let_it_settle(page)
    for key in ["ArrowDown"] * 8 + ["ArrowUp", "End", "ArrowLeft"]:
        page.keyboard.press(key)
        boxes = page.evaluate("""[document.activeElement, document.querySelector('[data-reserve]')].map(e => {
            const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; })""")
        (left, top, right, bottom), (bar_left, bar_top, bar_right, _) = boxes
        assert bottom <= bar_top and top >= 0, key
    page.keyboard.press("Enter")
    wait_until(page, "document.querySelector('.reserve__dates').textContent === 'April 16 to June 12'")
    page.get_by_text("Loans can last up to 30 days").wait_for()


def test_a_full_day_offers_other_days_and_the_waitlist(open_page):
    page = open_page("tablet", "garden")
    page.goto("/items/pa-speaker")
    day(page, "2027-04-17").click()
    bar = page.get_by_role("region", name="The days you chose")
    bar.get_by_role("button", name="Join the waitlist").wait_for()
    first = bar.locator("[data-open-days]").first
    name = first.inner_text()
    first.click()
    page.locator(".reserve__dates", has_text=name).wait_for()
    bar.get_by_role("button", name="Add to tray").wait_for()


def test_a_steward_chooses_days_but_has_no_tray(open_page):
    page = open_page("laptop", "steward")
    page.goto("/items/lantern")
    day(page, "2027-05-07").click()
    bar = page.get_by_role("region", name="The days you chose")
    assert "8 of 8 free" in bar.inner_text() and bar.get_by_role("button").count() == 0


def test_the_calendar_without_javascript(open_page):
    page = open_page("phone", "choir", java_script_enabled=False)
    page.goto("/items/lantern")
    day(page, "2027-05-07").click()
    page.locator("[data-reserve]").get_by_role("button", name="Add to tray").click()
    page.wait_for_url("**/tray")
    assert page.locator("[name=from]").first.input_value() == "2027-05-07"


# ---------- Search and help ----------

@pytest.mark.parametrize("look", LOOKS)
@pytest.mark.parametrize("size", SIZES)
def test_the_search_box(look_page, size, look):
    page = look_page(size, "steward", look)
    page.goto("/board")
    page.keyboard.press("Control+k")
    box = page.get_by_role("dialog", name="Search and help")
    box.get_by_role("link", name="Add a repair").wait_for()
    assert box.locator(".found__row").count() == 4
    field = box.get_by_label("Search or ask a question")
    field.fill("undo a mistaek")
    box.get_by_text("You have 10 seconds.").wait_for()
    field.fill("chair")
    row = box.get_by_role("link", name="Folding chair 90 of 150 free today")
    row.wait_for()
    page.keyboard.press("ArrowDown")
    assert row.evaluate("row => row === document.activeElement")
    page.keyboard.press("Enter")
    page.wait_for_url("**/items/folding-chair")


def test_escape_returns_the_focus(open_page):
    page = open_page("laptop", "choir")
    page.goto("/board")
    page.get_by_label("Search", exact=True).focus()
    page.keyboard.press("Meta+k")
    page.get_by_role("dialog").wait_for()
    page.keyboard.press("Escape")
    page.get_by_role("dialog").wait_for(state="hidden")
    assert page.evaluate("document.activeElement.id") == "q"
    opener = page.get_by_role("link", name="Search and help").first
    opener.click()
    page.get_by_role("dialog").wait_for()
    page.keyboard.press("Escape")
    assert opener.evaluate("link => link === document.activeElement")


def test_actions_from_the_search_box(open_page):
    page = open_page("phone")
    page.goto("/how-it-works")
    page.get_by_role("link", name="Search and help").first.click()
    box = page.get_by_role("dialog", name="Search and help")
    box.get_by_role("link", name="How does borrowing work?").click()
    box.get_by_text("Pick your dates, add items to the tray").wait_for()
    field = box.get_by_label("Search or ask a question")
    field.fill("dark mode")
    box.get_by_role("button", name="Turn on dark mode").click()
    wait_until(page, "document.documentElement.dataset.theme === 'dark'")
    page.keyboard.press("Control+k")
    field.fill("plan for 80 people")
    box.get_by_role("link", name="Plan for 80 people").click()
    page.wait_for_url("**/plan?*people=80*")


def test_search_and_help_without_javascript(open_page):
    page = open_page("phone", java_script_enabled=False)
    page.goto("/board")
    page.get_by_role("link", name="Search and help").first.click()
    page.get_by_label("Search or ask a question").first.fill("how do i give it back late")
    page.locator("main").get_by_role("button", name="Search").click()
    page.get_by_text("It shows as late on the board").first.wait_for()


# ---------- The quick tour ----------

def stop(page, number):
    page.get_by_role("dialog").get_by_text(f"{number} of 3").wait_for()
    return page.get_by_role("dialog")


@pytest.mark.parametrize("look", LOOKS)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("user", [None, "choir", "steward"])
def test_the_whole_tour(look_page, size, look, user):
    page = look_page(size, user, look, offers_tour=True, bypass_csp=True)
    page.goto("/dashboard" if user else "/")
    assert run_axe(page) == []
    page.get_by_role("link", name="Start", exact=True).click()
    for number in (1, 2, 3):
        card = stop(page, number)
        let_it_settle(page)
        light, box = page.locator(".tour__light").bounding_box(), card.bounding_box()
        assert light["width"] > 40 and light["y"] >= -8, "the control is on the screen"
        if number == 2:
            page.get_by_role("button", name="5 more people").click()
            assert page.get_by_label("How many people?").input_value() == "125"
            dial = page.locator("[data-dial]").bounding_box()
            assert dial["y"] + dial["height"] <= box["y"] or dial["x"] + dial["width"] <= box["x"]
        assert run_axe(page) == []
        if number < 3:
            card.get_by_role("link", name="Next").click()
    card.get_by_role("button", name="Finish").click()
    page.locator(".tour").wait_for(state="detached")
    assert page.locator(".tour__light").count() == 0 and "tour" not in page.url
    page.goto("/board")
    assert page.locator(".tour").count() == 0


def test_the_tour_by_keyboard(open_page):
    page = open_page("laptop", offers_tour=True)
    page.goto("/board?tour=1")
    card = stop(page, 1)
    assert card.evaluate("card => card === document.activeElement")
    for _ in range(2):
        page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    stop(page, 2)
    page.keyboard.press("Escape")
    page.locator(".tour").wait_for(state="detached")
    assert page.evaluate("document.activeElement.id") == "main"
    page.goto("/")
    assert page.locator(".tour").count() == 0


def test_no_thanks(open_page):
    page = open_page("phone", offers_tour=True)
    page.goto("/")
    page.get_by_role("button", name="No thanks").click()
    page.locator(".tour").wait_for(state="detached")
    for path in ("/", "/board"):
        page.goto(path)
        assert page.locator(".tour").count() == 0


def test_the_offer_and_the_stops_without_javascript(open_page):
    page = open_page("phone", offers_tour=True, java_script_enabled=False)
    page.goto("/")
    page.get_by_role("link", name="Start", exact=True).click()
    page.get_by_role("link", name="Next").click()
    page.get_by_role("link", name="Next").click()
    page.get_by_role("button", name="Finish").click()
    assert page.locator(".tour").count() == 0
