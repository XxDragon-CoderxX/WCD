"""Every page at three sizes: axe, console errors, sideways scrolling, weight and speed."""
import pytest

from tests.browser.conftest import AXE, SIZES, let_it_settle, wait_for_board, wait_until

PLAN = "/plan?kind=meal&from=2027-04-24&to=2027-04-25&people=120&place=outdoors&food=yes"
PAGES = {
    None: ["/", "/board", "/board?view=list", "/board?q=generator", "/items/canopy-weight", "/items/projector",
           "/plan", "/plan?kind=meal", "/plan?kind=meal&people=0", "/plan?step=4", PLAN, "/how-it-works",
           "/sources", "/accessibility", "/credits", "/sign-in", "/signup", "/help", "/chat", "/chat?q=how+heavy+is+the+canopy", "/help?q=late", "/board?tour=1"],
    "scouts": ["/dashboard", "/board", "/loans", "/account", "/tray"],
    "new": ["/dashboard", "/tray"],
    "steward": ["/dashboard", "/desk/items", "/desk/items/canopy", "/desk/import", "/desk/labels",
                "/desk/insights", "/desk/people", "/desk/loans", "/desk/loans?show=out", "/desk/repairs", "/i/PW-009", "/help?q=repair"],
}
EVERY = [(size, user) for size in SIZES for user in PAGES]
RULES = "{runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']}"


def run_axe(page):
    let_it_settle(page)
    page.evaluate(AXE)
    found = page.evaluate(f"axe.run({RULES})")["violations"]
    return [(v["id"], v["impact"], [n["target"] for n in v["nodes"]][:3]) for v in found]


@pytest.mark.parametrize("size, user", EVERY)
def test_axe_finds_nothing(open_page, size, user):
    page = open_page(size, user, bypass_csp=True)
    for path in PAGES[user]:
        page.goto(path)
        assert run_axe(page) == [], path


@pytest.mark.parametrize("settings", [["large"], ["dark", "still"]])
@pytest.mark.parametrize("user", [None, "scouts", "steward"])
def test_axe_with_display_settings(open_page, settings, user):
    page = open_page("phone", user, bypass_csp=True)
    for path in ["/dashboard", "/board"] if user else ["/", "/board", PLAN, "/items/canopy", "/signup"]:
        page.goto(path)
        for name in settings:
            set_display(page, name, True)
        assert run_axe(page) == [], f"{path} changed"
        page.reload()
        if user:
            page.locator("[data-drop] > summary").click()
            assert run_axe(page) == [], f"{path} with the account menu open"
        assert page.evaluate("document.documentElement.dataset.text === 'large' || document.documentElement.dataset.theme === 'dark'")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path


def dark_button(page):
    return page.get_by_role("button", name="Dark mode")


def set_display(page, name, on):
    if name != "dark":
        page.get_by_role("switch", name={"large": "Larger text", "still": "Less motion"}[name]).set_checked(on)
    elif dark_button(page).get_attribute("aria-pressed") != str(on).lower():
        dark_button(page).click()
        wait_until(page, "!document.documentElement.dataset.turning")


@pytest.mark.parametrize("user", list(PAGES))
def test_nothing_runs_off_the_side_at_400_percent(open_page, user):
    page = open_page((320, 256), user)
    for path in PAGES[user]:
        page.goto(path)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path


def test_axe_after_adding_to_the_tray(open_page):
    page = open_page("phone", "new", bypass_csp=True)
    page.goto("/items/lantern")
    page.get_by_role("button", name="Add to tray").click()
    page.get_by_role("button", name="1 added to tray").wait_for()
    assert run_axe(page) == []


def test_pages_are_light_and_quick(open_page):
    for path in ("/", "/board"):
        page = open_page("phone")
        sizes = []
        page.on("response", lambda r: sizes.append(int(r.headers.get("content-length", 0))))
        page.goto(path)
        wait_for_board(page)
        ready = page.evaluate("performance.now()")
        assert sum(sizes) < 300_000, sizes
        assert ready < 1000


def test_nothing_jumps_when_the_font_arrives(open_page):
    page = open_page("laptop")
    page.add_init_script("""window.shift = 0;
      new PerformanceObserver((list) => { for (const e of list.getEntries()) window.shift += e.value; })
        .observe({type: 'layout-shift', buffered: true});""")
    page.goto("/")
    page.wait_for_timeout(600)
    assert page.evaluate("window.shift") < 0.02


def test_focus_is_never_hidden_behind_the_dock(open_page):
    page = open_page("phone")
    page.goto("/board")
    page.get_by_role("button", name="Filters").click()
    page.locator("#from").focus()
    for _ in range(26):
        page.keyboard.press("Tab")
        hidden = page.evaluate("""() => { const b = document.activeElement.getBoundingClientRect();
          const dock = document.querySelector('.dock');
          if (dock.contains(document.activeElement) || !document.activeElement.closest('main')) return false;
          return b.top >= dock.getBoundingClientRect().top; }""")
        assert not hidden


@pytest.mark.parametrize("size", ["phone", "laptop"])
@pytest.mark.parametrize("user", list(PAGES))
def test_at_most_four_panes_and_none_inside_another(open_page, user, size):
    page = open_page(size, user)
    for path in PAGES[user]:
        page.goto(path)
        most = page.evaluate("""() => {
          const blurred = [...document.querySelectorAll('*')].filter(e => getComputedStyle(e).backdropFilter !== 'none');
          if (blurred.some(e => e.parentElement.closest('.glass'))) return 'a pane inside a pane';
          let most = 0;
          for (let y = 0; y < document.documentElement.scrollHeight; y += 100) {
            scrollTo(0, y);
            most = Math.max(most, blurred.filter(e => { const b = e.getBoundingClientRect();
              return b.width && b.bottom > 0 && b.top < innerHeight; }).length);
          }
          return most; }""")
        assert most in (1, 2, 3, 4), path


@pytest.mark.parametrize("options, cookie, pane, edge", [
    ({"contrast": "more"}, "", "rgb(11, 42, 35)", "rgb(255, 255, 255)"),
    ({}, "dark", "rgb(20, 26, 24)", "rgb(143, 161, 152)"),
])
def test_panes_turn_solid_for_more_contrast(open_page, site, options, cookie, pane, edge):
    page = open_page(**options)
    page.context.add_cookies([{"name": "look", "value": cookie or "none", "url": site}])
    page.goto("/board")
    style = page.evaluate("""() => { const s = getComputedStyle(document.querySelector('.pane-b'));
        return [s.backdropFilter, s.backgroundColor, s.borderBottomColor]; }""")
    assert style == ["none", pane, edge]


THEME = "document.documentElement.dataset.theme ?? 'light'"


@pytest.mark.parametrize("size", ["phone", "laptop"])
def test_dark_mode_spreads_from_its_button_and_stays(open_page, size):
    page = open_page(size)
    page.goto("/")
    dark_button(page).click()
    wait_until(page, "document.getAnimations().some(a => a.effect.pseudoElement === '::view-transition-new(root)')")
    assert page.evaluate(THEME) == "dark"
    page.get_by_role("link", name="The board").first.click()
    page.get_by_role("heading", name="Free on Saturday").wait_for()
    assert page.evaluate(THEME) == "dark" and dark_button(page).get_attribute("aria-pressed") == "true"
    dark_button(page).press("Space")
    wait_until(page, f"({THEME}) === 'light' && !document.documentElement.dataset.turning")
    page.reload()
    assert page.evaluate(THEME) == "light"
    assert page.get_by_role("button", name="Save display").count() == 0


def test_dark_mode_pressed_twice_quickly(open_page):
    page = open_page()
    page.goto("/board")
    box = dark_button(page).bounding_box()
    for _press in range(2):
        page.mouse.click(box["x"] + 10, box["y"] + 10)
        page.wait_for_timeout(120)
    wait_until(page, f"({THEME}) === 'light' && !document.documentElement.dataset.turning")
    assert dark_button(page).get_attribute("aria-pressed") == "false"


def test_dark_mode_is_instant_with_less_motion(open_page):
    page = open_page(reduced_motion="reduce")
    page.goto("/board")
    dark_button(page).click()
    assert page.evaluate(THEME) == "dark"
    assert page.evaluate("document.getAnimations().length") == 0


def test_display_choices_without_javascript(open_page):
    page = open_page(java_script_enabled=False)
    page.goto("/board")
    page.get_by_role("switch", name="Larger text").check()
    page.get_by_role("button", name="Save display").click()
    dark_button(page).click()
    assert page.locator("html").get_attribute("data-theme") == "dark"
    assert page.locator("html").get_attribute("data-text") == "large"
    dark_button(page).click()
    assert page.locator("html").get_attribute("data-theme") is None


def test_the_dock_never_covers_the_name(open_page):
    for size in ("laptop", "tablet", (768, 1024), "phone"):
        page = open_page(size, "scouts")
        name, dock = [page.locator(part).bounding_box() for part in (".wordmark", ".dock")]
        assert name["x"] + name["width"] <= dock["x"] or name["y"] + name["height"] <= dock["y"], size
        assert dock["x"] >= 0 and dock["x"] + dock["width"] <= page.viewport_size["width"]
