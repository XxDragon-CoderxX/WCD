"""The landing page, the sign-in window and both dashboards, the way a person would use them."""
import time
from datetime import datetime

import pytest

from tests.browser.conftest import SIZES, let_it_settle, wait_until
from tests.browser.test_quality import dark_button, run_axe

FOCUSED = "document.activeElement.textContent.trim().replace(/\\s+/g, ' ')"


def sign_in_here(page, name):
    page.get_by_label("Email").fill(f"{name}@pegwell.example")
    page.get_by_label("Password", exact=True).fill("hang-it-back")
    page.locator("main").get_by_role("button", name="Sign in").click()


def step_now(page):
    return page.locator(".track__step--now").inner_text()


@pytest.mark.parametrize("size", list(SIZES))
@pytest.mark.parametrize("way", ["sign in", "sign up"])
def test_add_to_tray_signs_you_in_and_brings_you_back(open_page, size, way):
    page = open_page(size)
    page.goto("/items/storage-bin?day=2027-04-24&from=2027-04-24&to=2027-04-24")
    page.get_by_label("How many").fill("2")
    page.get_by_role("button", name="Add to tray").click()
    window = page.get_by_role("dialog", name="Sign in to use your tray")
    if way == "sign in":
        window.get_by_role("link", name="Sign in").click()
        sign_in_here(page, "readers")
    else:
        window.get_by_role("link", name="Create a borrower account").click()
        page.get_by_label("Your name").fill("Robin Park")
        page.get_by_label("New group's name").fill(f"Players on a {size}")
        page.get_by_label("Email").fill(f"{size}@test.example")
        page.get_by_label("Password", exact=True).fill("long-enough-1")
        page.get_by_role("button", name="Show password").click()
        assert page.get_by_label("Password", exact=True).get_attribute("type") == "text"
        page.get_by_role("button", name="Create account").click()
    page.locator(".message", has_text="2 added to your tray.").wait_for()
    assert "/items/storage-bin?day=2027-04-24" in page.url
    page.get_by_role("link", name="Tray 1 item").click()
    page.get_by_role("heading", name="Storage bin").first.wait_for()


def test_the_window_keeps_focus_and_gives_it_back(open_page):
    page = open_page("phone", bypass_csp=True)
    page.goto("/items/lantern")
    page.get_by_role("button", name="Add to tray").click()
    page.get_by_role("dialog").wait_for()
    assert run_axe(page) == []
    seen = []
    for _ in range(7):
        seen.append(page.evaluate(FOCUSED))
        page.keyboard.press("Tab")
    assert seen == ["Sign in", "Create a borrower account", "Keep looking"] * 2 + ["Sign in"]
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Shift+Tab")
    assert page.evaluate("document.querySelector('[data-gate]').contains(document.activeElement)")
    with page.expect_response("**/want/forget"):
        page.keyboard.press("Escape")
    assert page.get_by_role("dialog").count() == 0 and page.evaluate(FOCUSED) == "Add to tray"
    page.goto("/sign-in")
    assert page.get_by_text("Sign in to use your tray").count() == 0, "Escape forgets the item"


def test_the_window_without_javascript(open_page):
    page = open_page(java_script_enabled=False)
    page.goto("/items/lantern")
    page.get_by_role("button", name="Add to tray").click()
    page.get_by_text("Sign in to use your tray").wait_for()
    sign_in_here(page, "garden")
    page.locator(".message", has_text="1 added to your tray.").wait_for()
    page.goto("/dashboard")
    assert page.get_by_role("heading", name="Hello, Maple Street Garden").is_visible()


@pytest.mark.parametrize("user, name", [("choir", "Riverside Choir"), ("steward", "Dana")])
def test_the_greeting_follows_the_clock(open_page, user, name):
    page = open_page("laptop", user)
    for hour, part in ((8, "morning"), (14, "afternoon"), (20, "evening")):
        page.clock.set_fixed_time(datetime(2027, 4, 15, hour))
        page.goto("/dashboard")
        assert page.get_by_role("heading", level=1).inner_text() == f"Good {part}, {name}"


@pytest.mark.parametrize("dark", [False, True])
def test_approving_shows_on_the_borrowers_phone_and_undo_takes_it_back(open_page, dark):
    phone, laptop = open_page("phone", "band"), open_page("laptop", "steward", bypass_csp=True)
    for page in (phone, laptop):
        if dark:
            dark_button(page).click()
            wait_until(page, "!document.documentElement.dataset.turning")
    assert step_now(phone) == "Sent"
    phone.wait_for_timeout(500)
    laptop.get_by_role("button", name="Approve Oak Hill Band Boosters").click()
    started = time.monotonic()
    wait_until(phone, "document.querySelector('.track__step--now').textContent === 'Approved'")
    assert time.monotonic() - started < 1
    laptop.locator("[data-undo]", has_text="Oak Hill Band Boosters approved.").wait_for()
    wait_until(laptop, "document.querySelectorAll('#waiting .job').length === 2")
    wait_until(laptop, "document.querySelector('[data-tab-for=waiting] [data-number]').textContent === '2'")
    assert "2 requests are waiting for you" in laptop.locator("[data-summary-line]").inner_text()
    assert run_axe(laptop) == []
    laptop.get_by_role("button", name="Undo").click()
    wait_until(phone, "document.querySelector('.track__step--now').textContent.startsWith('Sent')")
    laptop.get_by_role("button", name="Approve Oak Hill Band Boosters").wait_for()


def test_a_borrower_hears_nothing_about_other_groups(open_page):
    choir, steward = open_page("phone", "choir"), open_page("laptop", "steward")
    choir.wait_for_timeout(500)
    asked = []
    choir.on("request", lambda request: asked.append(request.url))
    steward.get_by_role("button", name="Approve Oak Hill Band Boosters").click()
    steward.locator("[data-undo]", has_text="approved").wait_for()
    choir.wait_for_timeout(1000)
    assert asked == []


def test_declining_in_the_list(open_page):
    page = open_page("phone", "steward")
    page.locator("summary", has_text="Decline Eastside Food Pantry").click()
    page.get_by_role("button", name="Decline with this reason").click()
    page.get_by_label("Reason the group will see").first.fill("The shed is closed that day")
    page.get_by_role("button", name="Decline with this reason").click()
    page.locator("[data-undo]", has_text="Eastside Food Pantry declined.").wait_for()
    pantry = open_page("phone", "pantry")
    pantry.get_by_text("1 new message", exact=True).click()
    pantry.get_by_text("The shed is closed that day").first.wait_for()


def test_someone_asks_to_join_and_is_confirmed(open_page):
    steward = open_page("tablet", "steward")
    steward.wait_for_timeout(500)
    page = open_page("phone")
    page.goto("/signup")
    page.get_by_label("Your name").fill("Sky Marsh")
    page.get_by_label("Your group").select_option(label="Riverside Choir")
    assert page.get_by_label("New group's name").is_hidden()
    page.get_by_label("Email").fill("sky@test.example")
    page.get_by_label("Password", exact=True).fill("long-enough-1")
    page.get_by_role("button", name="Create account").click()
    page.get_by_text("A steward still has to confirm").wait_for()
    row = steward.locator(".job", has_text="Sky wants to join Riverside Choir")
    row.get_by_role("button", name="Confirm Sky Marsh").click(timeout=2000)
    # The person's open page follows without a reload.
    page.get_by_role("heading", name="Riverside Choir").wait_for(timeout=3000)
    page.get_by_text("A steward still has to confirm").wait_for(state="hidden")
    assert page.get_by_role("heading", name="60 folding chairs").is_visible()


def test_the_search_bar_turns_the_rings_into_the_item(open_page):
    for options in ({}, {"reduced_motion": "reduce"}):
        page = open_page("laptop", **options)
        page.goto("/")
        wait_until(page, "document.querySelector('[data-rings]').dataset.shows === 'canopy'")
        page.get_by_label("What do you need?").press_sequentially("speaker")
        page.get_by_role("link", name="PA speaker:").wait_for()
        wait_until(page, "document.querySelector('[data-rings]').dataset.shows === 'speaker'")
        drawn = page.evaluate("""() => { const c = document.querySelector('[data-rings]');
            return c.getContext('2d').getImageData(0, 0, c.width, c.height).data.filter((v, n) => n % 4 === 3 && v > 100).length; }""")
        assert drawn > 5000
        before = page.evaluate("document.querySelector('[data-rings]').toDataURL()")
        page.wait_for_timeout(400)
        assert page.evaluate("document.querySelector('[data-rings]').toDataURL()") == before, "nothing moves by itself"


def test_the_seven_bars_and_the_text_behind_each_chart(open_page):
    page = open_page("tablet", "steward")
    page.locator(".week__day").nth(2).click()
    assert page.locator("[data-week-title]").inner_text().endswith("out on Saturday")
    for chart in page.locator("[data-dashboard] svg[role=img]").all():
        assert len(chart.get_attribute("aria-label")) > 30
    assert page.locator("[data-dashboard] .visually-hidden li").count() == 14
    let_it_settle(page)


def test_a_form_in_use_is_left_alone_by_live_updates(open_page):
    laptop, phone = open_page("laptop", "steward"), open_page("phone", "steward")
    laptop.locator("summary", has_text="Decline Eastside Food Pantry").click()
    reason = laptop.get_by_label("Reason the group will see").first
    reason.fill("We are")
    laptop.wait_for_timeout(500)
    phone.get_by_role("button", name="Approve Oak Hill Band Boosters").click()
    wait_until(laptop, "document.querySelector('[data-tab-for=waiting] [data-number]').textContent === '2'")
    assert reason.input_value() == "We are" and reason.is_visible()
    assert laptop.evaluate("document.activeElement.name") == "reason"


def test_signing_out_returns_to_the_landing_page(open_page):
    page = open_page("phone", "choir")
    page.locator("[data-drop] > summary").click()
    page.get_by_text("Borrower, Riverside Choir").wait_for()
    page.get_by_role("button", name="Sign out").click()
    page.get_by_role("heading", name="Borrow it.").wait_for()
