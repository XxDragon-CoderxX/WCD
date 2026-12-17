"""The chat in the corner, used for real on a phone, a tablet and a laptop."""
import pytest

from .conftest import AXE, let_it_settle


def say(page, text):
    page.locator("[data-chat-input]").fill(text)
    page.keyboard.press("Enter")


@pytest.mark.parametrize("size", ["phone", "tablet", "laptop"])
@pytest.mark.parametrize("look", ["", "dark"])
def test_a_conversation(open_page, site, size, look):
    page = open_page(size)
    page.context.add_cookies([{"name": "look", "value": look, "url": site}])
    page.goto("/board")
    button = page.get_by_role("button", name="Ask a question")
    box, (width, height) = button.bounding_box(), (page.viewport_size["width"], page.viewport_size["height"])
    assert box["x"] + box["width"] > width - 40 and box["y"] > height * 0.75, "bottom right"
    dock = page.locator(".dock").bounding_box()
    assert box["y"] + box["height"] <= dock["y"] or dock["y"] < 100, "clear of the dock"
    button.click()
    chat = page.get_by_role("dialog", name="Ask Pegwell")
    chat.get_by_text("Ask me about borrowing").wait_for()
    say(page, "How heavy is the canopy?")
    chat.get_by_text("48 lb").wait_for()
    chat.get_by_role("button", name="Is it free on Saturday?").click()
    chat.get_by_text("free on Saturday, April 17").wait_for()
    let_it_settle(page)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    inside = chat.bounding_box()
    assert inside["x"] >= 0 and inside["y"] >= 0 and inside["y"] + inside["height"] <= height
    page.keyboard.press("Escape")
    assert not chat.is_visible()
    assert page.evaluate("document.activeElement.matches('[data-chat-open]')")


@pytest.mark.parametrize("look", ["", "dark"])
def test_the_open_chat_passes_axe(open_page, site, look):
    page = open_page("laptop", bypass_csp=True)
    page.context.add_cookies([{"name": "look", "value": look, "url": site}])
    page.goto("/board")
    page.locator("[data-chat-open]").click()
    say(page, "How heavy is the canopy?")
    page.locator("[data-chat]").get_by_text("48 lb").wait_for()
    let_it_settle(page)
    page.add_script_tag(content=AXE)
    found = page.evaluate("axe.run('[data-chat]').then(r => r.violations.map(v => v.id + ' ' + v.nodes[0].html))")
    assert found == []


def test_it_stays_while_you_move_but_not_for_the_next_person(open_page):
    page = open_page("laptop", "choir")
    page.goto("/board")
    page.locator("[data-chat-open]").click()
    say(page, "what do I have")
    page.locator("[data-chat]").get_by_text("60 folding chairs").wait_for()
    page.goto("/plan")
    page.locator("[data-chat]").get_by_text("60 folding chairs").wait_for()
    page.context.clear_cookies(name="session")
    page.goto("/board")
    assert "60 folding chairs" not in page.locator("[data-chat]").inner_text()
    assert "60 folding chairs" not in page.evaluate("JSON.stringify(sessionStorage)")


def test_typed_tags_are_only_text(open_page):
    page = open_page("laptop")
    page.goto("/board")
    page.locator("[data-chat-open]").click()
    say(page, "<img src=x onerror=alert(1)>")
    page.locator("[data-chat]").get_by_text("<img src=x").wait_for()
    assert page.locator("[data-chat-log] img").count() == 0


def test_without_javascript(open_page):
    page = open_page("phone", java_script_enabled=False)
    page.goto("/board")
    page.locator("[data-chat-open]").click()
    page.get_by_label("Your question").fill("How heavy is the canopy?")
    page.get_by_role("button", name="Ask", exact=True).click()
    assert page.get_by_text("48 lb").is_visible()
    page.get_by_role("link", name="Is it free on Saturday?").click()
    assert page.get_by_text("free on Saturday, April 17").is_visible()
