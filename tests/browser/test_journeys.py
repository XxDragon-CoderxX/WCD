"""Whole jobs, start to finish, the way a person would do them."""
import pytest

from tests.browser.conftest import SIZES, wait_for_board, wait_until


def add_to_tray(page, name, quantity):
    page.locator(".peg:visible", has_text=name).get_by_role("link").click()
    dialog = page.get_by_role("dialog", name=name)
    dialog.get_by_label("How many").fill(str(quantity))
    dialog.get_by_role("button", name="Add to tray").click()
    dialog.wait_for(state="hidden")


def borrow_and_return(open_page, size):
    """Reserve two items, approve, hand out, check in with one broken, then undo."""
    borrower, steward = open_page(size, "garden"), open_page(size, "steward")
    borrower.goto("/board?day=2027-04-15&from=2027-04-15&to=2027-04-16")
    wait_for_board(borrower)
    add_to_tray(borrower, "Lantern", 3)
    add_to_tray(borrower, "Storage bin", 2)
    borrower.get_by_role("link", name="Review request").click()
    borrower.get_by_label("What is it for?").fill("Night walk")
    borrower.get_by_role("button", name="Reserve 2 items").dblclick()
    borrower.locator(".message", has_text="2 items reserved.").wait_for()
    assert borrower.get_by_role("heading", name="Night walk").count() == 1

    steward.goto("/desk")
    steward.get_by_role("button", name="Approve Maple Street Garden").click()
    steward.locator(".message", has_text="Request approved.").wait_for()
    if size == "phone":
        steward.get_by_role("link", name="Going out").click()
    ticket = steward.locator("#going-out .ticket", has_text="Lantern")
    ticket.get_by_role("button", name="Hand out").click()
    steward.get_by_text("2 items handed out.").first.wait_for()

    steward.goto("/desk#coming-back")
    steward.get_by_text("Out, due later").click()
    ticket = steward.locator("#coming-back .ticket", has_text="Lantern")
    ticket.get_by_label("How many are back: Lantern").fill("2")
    ticket.locator(".check-in", has_text="Lantern").get_by_label("No", exact=True).check()
    ticket.get_by_label("How many need repair: Lantern").fill("1")
    ticket.get_by_role("button", name="Check in").click()
    steward.get_by_text("4 of 5 back on the board.").first.wait_for()
    borrower.goto("/loans")
    borrower.get_by_text("Lantern, 3, 1 still out").wait_for()
    steward.get_by_role("button", name="Undo").click()
    steward.locator(".message", has_text="Undone.").wait_for()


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
    page.get_by_label("How many people?").fill("40")
    page.get_by_label("Indoors").check()
    page.get_by_role("button", name="See what you need").click()
    page.get_by_role("heading", name="For a seated meal for 40, indoors").wait_for()
    page.get_by_role("link", name="See the full list").click()
    page.get_by_label("Meeting or class").check()
    page.get_by_role("button", name="Next question").click()
    page.get_by_label("Pick up").fill("2027-05-10")
    page.get_by_label("Return").fill("2027-05-10")
    page.get_by_role("button", name="Next question").click()
    page.get_by_role("group", name="Will you serve food?").get_by_label("No").check()
    page.get_by_role("button", name="See your list").click()
    page.get_by_role("heading", name="Your pull list").wait_for()
    page.get_by_label("Reserve this many: First aid kit").fill("0")
    page.get_by_role("button", name="Sign in to reserve 4 items").click()
    page.get_by_label("Email").fill("readers@pegwell.example")
    page.get_by_label("Password").fill("hang-it-back")
    page.locator("main").get_by_role("button", name="Sign in").click()
    page.get_by_role("button", name="Reserve 4 items").click()
    page.locator(".message", has_text="4 items reserved.").wait_for()


def test_core_tasks_without_javascript(open_page):
    page = open_page("laptop", "garden", java_script_enabled=False)
    page.goto("/board")
    page.get_by_role("button", name="Next day").click()
    assert "Friday, April 16" in page.locator("[data-ruler-day]").text_content()
    page.get_by_label("Search").fill("lantern")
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
    page.locator(".more__button", has_text="Cancel").click()
    page.get_by_role("button", name="Cancel this loan").click()
    page.locator(".message", has_text="Loan cancelled.").wait_for()
