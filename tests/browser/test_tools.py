"""The tools for stewards and borrowers added with the tour, used the way a person would."""
import pytest

from tests.browser.conftest import SIZES, let_it_settle, wait_until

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
