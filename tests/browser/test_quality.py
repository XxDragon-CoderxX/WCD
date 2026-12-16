"""Every page at three sizes: axe, console errors, sideways scrolling, weight and speed."""
import pytest

from tests.browser.conftest import AXE, SIZES, wait_for_board

PLAN = "/plan?kind=meal&from=2027-04-24&to=2027-04-25&people=120&place=outdoors&food=yes"
PAGES = {
    None: ["/", "/board", "/board?view=list", "/board?q=generator", "/items/canopy-weight", "/items/projector",
           "/plan", "/plan?kind=meal", "/plan?sent=1", "/plan?step=4", PLAN, "/tray", "/how-it-works",
           "/sources", "/accessibility", "/credits", "/sign-in"],
    "scouts": ["/board", "/loans", "/account", "/tray"],
    "steward": ["/desk", "/desk/items", "/desk/items/canopy", "/desk/import", "/desk/labels",
                "/desk/insights", "/desk/people"],
}
EVERY = [(size, user) for size in SIZES for user in PAGES]
RULES = "{runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']}"


def run_axe(page):
    page.evaluate(AXE)
    found = page.evaluate(f"axe.run({RULES})")["violations"]
    return [(v["id"], v["impact"], [n["target"] for n in v["nodes"]][:3]) for v in found]


@pytest.mark.parametrize("size, user", EVERY)
def test_axe_finds_nothing(open_page, size, user):
    page = open_page(size, user, bypass_csp=True)
    for path in PAGES[user]:
        page.goto(path)
        assert run_axe(page) == [], path


@pytest.mark.parametrize("settings", [["large"], ["contrast", "still"]])
def test_axe_with_display_settings(open_page, settings):
    page = open_page("phone", bypass_csp=True)
    for path in ["/", "/board", PLAN, "/items/canopy"]:
        page.goto(path)
        page.get_by_text("Display", exact=True).click()
        for name in settings:
            page.locator(f"input[name={name}]").check()
        page.get_by_role("button", name="Save display").click()
        page.wait_for_load_state()
        assert run_axe(page) == [], path
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path


@pytest.mark.parametrize("user", list(PAGES))
def test_nothing_runs_off_the_side_at_400_percent(open_page, user):
    page = open_page((320, 256), user)
    for path in PAGES[user]:
        page.goto(path)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path


def test_axe_on_the_open_panel(open_page):
    page = open_page("phone", bypass_csp=True)
    page.goto("/board")
    page.get_by_role("link", name="Lantern, 8 of 8 free").click()
    page.get_by_role("dialog").wait_for()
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


def test_focus_is_never_hidden_behind_the_ruler(open_page):
    page = open_page("phone")
    page.goto("/board")
    page.locator("#from").focus()
    for _ in range(26):
        page.keyboard.press("Tab")
        hidden = page.evaluate("""() => { const b = document.activeElement.getBoundingClientRect();
          const dock = document.querySelector('.dock');
          if (dock.contains(document.activeElement) || !document.activeElement.closest('main')) return false;
          return b.top >= dock.getBoundingClientRect().top; }""")
        assert not hidden
