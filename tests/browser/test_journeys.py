"""Whole jobs, start to finish, the way a person would do them."""
import pytest

from tests.browser.conftest import SIZES, wait_for_board, wait_until


def add_to_tray(page, name, quantity):
    page.locator(".peg:visible", has_text=name).get_by_role("link").click()
    page.get_by_role("heading", name=name, level=1).wait_for()
    page.get_by_label("How many").fill(str(quantity))
    page.get_by_role("button", name="Add to tray").click()
    page.get_by_role("button", name=f"{quantity} added to tray").wait_for()


def borrow_and_return(open_page, size):
    """Reserve two items, approve, hand out, check in with one broken, then undo."""
    borrower, steward = open_page(size, "garden"), open_page(size, "steward")
    borrower.goto("/board?day=2027-04-15&from=2027-04-15&to=2027-04-16")
    wait_for_board(borrower)
    add_to_tray(borrower, "Lantern", 3)
    borrower.get_by_role("link", name="Back to the board").click()
    add_to_tray(borrower, "Storage bin", 2)
    wait_until(borrower, "document.querySelector('[data-tray-count]').textContent === '2'")
    borrower.get_by_role("link", name="Tray 2 items").click()
    borrower.get_by_label("What is it for?").fill("Night walk")
    borrower.get_by_role("button", name="Reserve 2 items").dblclick()
    borrower.locator(".message", has_text="2 items reserved.").wait_for()
    assert borrower.get_by_role("heading", name="Night walk").count() == 1

    steward.goto("/dashboard")
    steward.get_by_role("button", name="Approve Maple Street Garden").click()
    steward.locator("[data-undo]", has_text="Maple Street Garden approved.").wait_for()
    steward.get_by_role("link", name="Going out").click()
    ticket = steward.locator("#going-out .job", has_text="Lantern")
    ticket.get_by_role("button", name="Hand out").click()
    steward.locator("[data-undo]", has_text="2 items handed out.").wait_for()

    steward.get_by_role("link", name="Coming back").click()
    steward.get_by_text("Out, due later").click()
    ticket = steward.locator("#coming-back .job", has_text="Lantern")
    ticket.locator("summary").click()
    ticket.get_by_label("How many are back: Lantern").fill("2")
    ticket.locator(".check-in", has_text="Lantern").get_by_label("No", exact=True).check()
    ticket.get_by_label("How many need repair: Lantern").fill("1")
    ticket.get_by_role("button", name="Finish check in").click()
    steward.locator("[data-undo]", has_text="4 of 5 back on the board.").wait_for()
    borrower.goto("/loans")
    borrower.get_by_text("Lantern, 3, 1 still out").wait_for()
    steward.get_by_role("button", name="Undo").click()
    steward.locator("#live", has_text="Undone.").wait_for()
    borrower.reload()
    borrower.get_by_text("Lantern, 3", exact=False).first.wait_for()
    assert borrower.get_by_text("1 still out").count() == 0


@pytest.mark.parametrize("size", list(SIZES))
def test_borrow_and_return(open_page, size):
    borrow_and_return(open_page, size)


@pytest.mark.parametrize("run", range(10))
def test_main_journey_ten_times(open_page, run):
    borrow_and_return(open_page, "laptop")


@pytest.mark.parametrize("size", list(SIZES))
def test_plan_an_event_as_a_visitor(open_page, size):
    page = open_page(size)
    page.goto("/")
    page.get_by_role("slider", name="People").press("ArrowLeft")
    page.get_by_role("heading", name="For a seated meal for 55, outdoors").wait_for()
    page.get_by_label("How many people?").fill("40")
    page.get_by_role("switch", name="Outdoors").uncheck()
    page.get_by_role("heading", name="For a seated meal for 40, indoors").wait_for()
    page.get_by_role("link", name="See the full list").click()
    page.get_by_role("heading", name="What will your event need?").wait_for()
    page.get_by_label("Kind of event").select_option(label="Meeting or class")
    page.get_by_label("Return").fill("2027-05-10")
    page.get_by_label("Pick up").fill("2027-05-10")
    page.get_by_role("switch", name="Serving food").uncheck()
    page.get_by_text("Meeting or class for 40, indoors, no food. Monday, May 10.").first.wait_for()
    page.get_by_label("Reserve this many: First aid kit").fill("0")
    page.get_by_role("button", name="Reserve 4 items").click()
    page.get_by_role("dialog").get_by_role("link", name="Sign in").click()
    page.get_by_label("Email").fill("readers@pegwell.example")
    page.get_by_label("Password").fill("hang-it-back")
    page.locator("main").get_by_role("button", name="Sign in").click()
    page.locator(".message", has_text="added to your tray.").wait_for()
    assert "/plan?" in page.url
    page.get_by_role("link", name="Tray 4 items").click()
    page.get_by_role("button", name="Reserve 4 items").click()
    page.locator(".message", has_text="4 items reserved.").wait_for()


def test_core_tasks_without_javascript(open_page):
    page = open_page("laptop", "garden", java_script_enabled=False)
    page.goto("/board")
    page.get_by_role("button", name="Next day").click()
    assert "Friday, April 16" in page.locator("[data-ruler-day]").text_content()
    page.get_by_label("Search", exact=True).fill("lantern")
    page.get_by_role("button", name="Show items").click()
    page.get_by_role("link", name="Lantern, 8 of 8 free on Friday").click()
    page.get_by_label("How many").fill("2")
    page.get_by_role("button", name="Add to tray").click()
    page.get_by_role("button", name="Reserve 1 item").click()
    page.locator(".message", has_text="1 item reserved.").wait_for()


def test_sign_in_errors_take_focus(open_page):
    page = open_page("phone")
    page.goto("/sign-in")
    page.locator("main").get_by_role("button", name="Sign in").click()
    page.get_by_role("link", name="Enter your email address.").wait_for()
    assert page.evaluate("document.activeElement.className") == "summary"
    page.get_by_role("link", name="Enter your email address.").click()
    assert page.evaluate("document.activeElement.id") == "email"


def test_the_canopy_scene_follows_the_scroll(open_page):
    page = open_page()
    page.goto("/")
    top, height = page.evaluate("""() => { const b = document.querySelector('[data-month-pinned]').getBoundingClientRect();
        return [b.top + scrollY, b.height - innerHeight]; }""")
    for progress, booked in ((0.1, 3), (0.5, 6), (0.95, 10)):
        page.evaluate("y => scrollTo(0, y)", top + height * progress)
        wait_until(page, """n => document.querySelectorAll(
            '.month__pinned [data-loan]:not(.april__day--open)').length === n""", booked)
    assert page.get_by_text("Nobody bought a second.").first.is_visible()
    still = open_page(reduced_motion="reduce")
    still.goto("/")
    assert still.locator(".month__panel:visible").count() == 3


def test_cancel_and_more_time(open_page):
    page = open_page("phone", "scouts")
    page.goto("/loans")
    page.locator(".more__button", has_text="Ask for more time").first.click()
    page.get_by_label("New return date").first.fill("2027-04-16")
    page.locator("form").get_by_role("button", name="Ask for more time").first.click()
    page.locator(".message", has_text="More time given. Return on Friday, April 16.").wait_for()
    page.locator(".more__button", has_text="Cancel").first.click()
    page.get_by_role("button", name="Cancel this loan").first.click()
    page.locator(".message", has_text="Loan cancelled.").wait_for()


def test_the_dial_by_mouse_touch_keys_and_buttons(open_page):
    page = open_page()
    page.goto("/plan?kind=meal&from=2027-04-24&to=2027-04-24&people=120&place=outdoors&food=yes")
    dial, number = page.get_by_role("slider", name="People"), page.get_by_label("How many people?")
    for key, people in (("ArrowRight", 125), ("PageDown", 100), ("Home", 10), ("End", 200), ("ArrowDown", 195)):
        dial.press(key)
        assert number.input_value() == str(people)
        assert dial.get_attribute("aria-valuetext") == f"{people} people"
    page.get_by_role("button", name="5 more people").click()
    assert number.input_value() == "200"
    box = dial.bounding_box()
    x, y, r = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, box["width"] * 0.39
    page.mouse.move(x - r, y)
    page.mouse.down()
    page.mouse.move(x, y - r, steps=6)
    page.mouse.up()
    assert number.input_value() == "105"
    page.locator("[data-line] [data-amount]").first.get_by_text("14", exact=True).wait_for()
    page.get_by_role("switch", name="Outdoors").uncheck()
    wait_until(page, "!document.querySelector('[data-line=canopy]')")
    number.fill("640")
    page.get_by_text("Seated meal for 640, indoors").first.wait_for()
    assert "people=640" in page.url


def test_page_changes_move_the_right_things(open_page):
    page = open_page()
    page.add_init_script("""addEventListener('pagereveal', (event) => setTimeout(() => {
        const moving = document.getAnimations().map(a => [a.effect.pseudoElement ?? '', a.effect.getComputedTiming().endTime])
            .filter(([name]) => name.startsWith('::view-transition'));
        window.seen = { changed: Boolean(event.viewTransition), names: [...new Set(moving.map(m => m[0]))],
            longest: Math.max(0, ...moving.map(m => m[1])), way: document.documentElement.style.getPropertyValue('--direction') };
    }, 60))""")
    page.goto("/board?day=2027-04-20")
    wait_for_board(page)
    page.get_by_role("link", name="Lantern, 8 of 8 free").click()
    page.get_by_role("heading", name="Lantern", level=1).wait_for()
    wait_until(page, "window.seen")
    seen = page.evaluate("window.seen")
    assert seen["changed"] and seen["way"] == "1" and 0 < seen["longest"] <= 600
    assert {f"::view-transition-group({n})" for n in ("hero", "pane-a", "pane-b", "dock")} <= set(seen["names"])
    page.get_by_role("link", name="Back to the board").click()
    page.get_by_role("heading", name="Free on Tuesday").wait_for()
    wait_until(page, "window.seen")
    seen = page.evaluate("window.seen")
    assert seen["way"] == "-1" and "::view-transition-group(hero)" in seen["names"]


def test_a_fast_second_click_is_not_blocked(open_page):
    page = open_page("laptop", "scouts")
    page.goto("/board?day=2027-04-17")
    wait_for_board(page)
    plan, tray = [page.locator(f"[data-tab={name}]").bounding_box() for name in ("plan", "tray")]
    page.mouse.click(plan["x"] + 30, plan["y"] + 20)
    page.wait_for_url("**/plan?**", wait_until="commit")
    page.wait_for_timeout(80)
    page.mouse.click(tray["x"] + 30, tray["y"] + 20)
    page.wait_for_url("**/tray", timeout=2000)


def test_less_motion_makes_page_changes_instant(open_page, site):
    for options, cookie in (({"reduced_motion": "reduce"}, ""), ({}, "still")):
        page = open_page(**options)
        page.context.add_cookies([{"name": "look", "value": cookie or "none", "url": site}])
        page.goto("/board?day=2027-04-17")
        wait_for_board(page)
        page.get_by_role("link", name="Plan an event").click()
        page.get_by_role("heading", name="What will your event need?").wait_for()
        assert page.evaluate("document.getAnimations().length") == 0
