"""The day strip, the item page, search and live updates."""
import re
import time

from tests.browser.conftest import wait_for_board, wait_until

OUT = "PA speaker, 0 of 1 free on Thursday, April 15. Out, back today."
IN = "PA speaker, 1 of 1 free on Friday, April 16."


def text_of(page):
    return page.locator("[data-ruler-day]").text_content()


def assert_list_agrees(page):
    """Compare the free count on every peg with the same row of the list."""
    pegs = page.locator(".peg__count").all_text_contents()
    assert pegs == page.locator("[data-row-free]").all_text_contents()
    tags = page.locator(".peg").evaluate_all(
        "pegs => pegs.map(p => [...p.querySelectorAll('.peg__line')].map(l => l.textContent).join(', ') || 'On the board')")
    assert tags == page.locator("[data-row-status]").all_text_contents()


def test_ruler_by_keyboard(open_page):
    page = open_page()
    page.goto("/board")
    wait_for_board(page)
    page.get_by_role("link", name=OUT).wait_for()
    page.get_by_label("Day", exact=True).focus()
    for key, day in [("ArrowRight", "Friday, April 16"), ("PageUp", "Friday, April 23"),
                     ("PageDown", "Friday, April 16"), ("End", "Wednesday, April 28"),
                     ("Home", "Thursday, April 15"), ("ArrowRight", "Friday, April 16")]:
        page.keyboard.press(key)
        assert text_of(page) == day
        assert_list_agrees(page)
    page.get_by_role("link", name=IN).wait_for()
    assert re.match(r"Friday, April 16\. \d+ of 24 items free\.",
                    page.get_by_label("Day", exact=True).get_attribute("aria-valuetext"))
    assert "day=2027-04-16" in page.url
    wait_until(page, "document.querySelector('#live').textContent.startsWith('Friday, April 16')")
    page.reload()
    assert text_of(page) == "Friday, April 16"
    page.get_by_role("link", name=IN).wait_for()


def test_ruler_by_mouse_and_buttons(open_page):
    page = open_page()
    page.goto("/")
    wait_for_board(page)
    page.locator(".ruler__track").scroll_into_view_if_needed()
    box = page.locator(".ruler__track").bounding_box()
    for n in (0, 5, 13):
        page.mouse.click(box["x"] + box["width"] * (n + 0.5) / 14, box["y"] + box["height"] / 2)
        assert page.locator(".ruler__range").input_value() == str(n)
    page.mouse.move(box["x"] + box["width"] * 13.5 / 14, box["y"] + 20)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] * 2.5 / 14, box["y"] + 20, steps=8)
    page.mouse.up()
    assert text_of(page) == "Saturday, April 17"
    page.get_by_role("button", name="Next day").click()
    page.get_by_role("button", name="Previous day").click()
    page.get_by_role("button", name="Previous day").click()
    assert text_of(page) == "Friday, April 16"


def test_ruler_by_touch(open_page):
    page = open_page("phone", has_touch=True, is_mobile=True)
    page.goto("/board")
    wait_for_board(page)
    box = page.locator(".ruler__cell").nth(3).bounding_box()
    page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    assert text_of(page) == "Sunday, April 18"
    assert_list_agrees(page)


def test_only_changed_pegs_move_and_less_motion_is_instant(open_page):
    page = open_page(reduced_motion="reduce")
    page.goto("/board")
    wait_for_board(page)
    page.get_by_role("button", name="Next day").click()
    assert page.evaluate("document.getAnimations().length") == 0
    page = open_page()
    page.goto("/board")
    wait_for_board(page)
    page.get_by_role("button", name="Next day").click()
    moving = page.evaluate("""document.getAnimations().filter(a => a.effect.target.closest('.peg__spot')).map(a => [
        a.effect.target.closest('.peg').dataset.item, a.effect.getTiming().delay])""")
    starts = sorted(delay for _item, delay in moving)
    assert 0 < len({item for item, _delay in moving}) < 12
    # 35 ms apart. A peg that only changes its tag takes a turn too.
    assert all(delay % 35 == 0 for delay in starts) and len(set(starts)) == len(starts)


def test_search_filters_and_the_address(open_page):
    page = open_page()
    page.goto("/board")
    wait_for_board(page)
    page.get_by_label("Search", exact=True).fill("megafone")
    page.get_by_text("1 item.", exact=True).wait_for()
    assert page.locator(".peg:visible").count() == 1 and "q=megafone" in page.url
    page.get_by_label("Search", exact=True).fill("generator")
    page.get_by_text("No items match “generator.” Ask the steward to add one").wait_for()
    page.get_by_role("button", name="Ask the steward to add one").click()
    page.locator(".message", has_text="The steward was asked to add “generator.”").wait_for()
    page.get_by_label("Free on my dates").check()
    wait_until(page, "document.querySelectorAll('.peg:not([hidden])').length < 24")
    page.get_by_role("link", name="List", exact=True).click()
    assert page.locator("tbody tr:visible").count() == int(
        page.locator("[data-result-count]").text_content().split()[0])


def test_item_page_by_keyboard(open_page):
    page = open_page("laptop", "choir")
    page.goto("/board?day=2027-04-19")
    wait_for_board(page)
    page.get_by_role("link", name="Lantern, 8 of 8 free").focus()
    page.keyboard.press("Enter")
    page.get_by_role("heading", name="Lantern", level=1).wait_for()
    page.get_by_text("of 8 free on Monday, April 19").wait_for()
    page.get_by_role("link", name="Tuesday, April 20, ").focus()
    page.keyboard.press("Enter")
    page.get_by_text("of 8 free on Tuesday, April 20").wait_for()
    assert page.evaluate("document.activeElement.getAttribute('aria-label')").startswith("Tuesday, April 20")
    assert "day=2027-04-20" in page.url
    page.get_by_role("button", name="One more").press("Enter")
    page.get_by_role("button", name="Add to tray").press("Enter")
    page.get_by_role("button", name="2 added to tray").wait_for()
    wait_until(page, "document.querySelector('[data-tray-count]').textContent === '1'")
    page.get_by_role("button", name="One more").press("Enter")
    page.get_by_role("button", name="Change tray").wait_for()
    page.get_by_role("link", name="Back to the board").click()
    page.get_by_role("heading", name="Free on Tuesday").wait_for()


def test_item_page_names_the_problem(open_page):
    page = open_page("laptop", "scouts")
    page.goto("/items/lantern")
    page.get_by_label("How many").fill("8")
    other = open_page("laptop", "choir")
    other.goto("/items/lantern")
    other.get_by_label("How many").fill("8")
    other.get_by_role("button", name="Add to tray").click()
    other.get_by_role("button", name="8 added to tray").wait_for()
    other.goto("/tray")
    other.get_by_role("button", name="Reserve 1 item").click()
    other.locator(".message", has_text="1 item reserved.").wait_for()
    page.get_by_role("button", name="Add to tray").click()
    page.get_by_text("Only 0 free for Thursday, April 15.").first.wait_for()


def test_checking_in_on_a_phone_updates_the_laptop(open_page):
    laptop = open_page("laptop", "choir")
    laptop.goto("/board")
    wait_for_board(laptop)
    laptop.get_by_role("link", name="Megaphone, 0 of 1 free").wait_for()
    phone = open_page("phone", "steward")
    phone.goto("/dashboard")
    phone.get_by_role("link", name="Coming back").click()
    phone.locator("summary", has_text="Check in Scout Troop 12").click()
    phone.get_by_role("button", name="Finish check in for Scout Troop 12").click()
    started = time.monotonic()
    laptop.get_by_role("link", name="Megaphone, 1 of 1 free").wait_for(timeout=1000)
    assert time.monotonic() - started < 1
    phone.get_by_role("button", name="Undo").click()
    laptop.get_by_role("link", name="Megaphone, 0 of 1 free").wait_for(timeout=2000)


def test_leaving_a_page_frees_its_stream(open_page):
    """Moving around quickly must not use up the ten live streams."""
    page = open_page()
    for _ in range(15):
        page.goto("/board")
        wait_for_board(page)
    page.wait_for_timeout(1500)
    assert page.locator("[data-live-status]").is_hidden()
    first = page.evaluate("""() => new Promise((done) => { const s = new EventSource('/events');
        s.addEventListener('hello', () => { s.close(); done('hello'); });
        s.addEventListener('full', () => { s.close(); done('full'); }); })""")
    assert first == "hello"
