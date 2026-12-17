"""Runs the real server on a spare port and opens it in Chromium."""
import contextlib
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright
from waitress.server import create_server

from pegwell import create_app, db, seed
from pegwell.core import clock
from tests.conftest import TODAY

SIZES = {"phone": (390, 844), "tablet": (820, 1180), "laptop": (1440, 900)}
AXE = (Path(__file__).parent.parent / "vendor" / "axe.min.js").read_text()


@pytest.fixture(scope="session")
def chromium():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def site(tmp_path):
    """A fresh demo site for each test. Gives its address."""
    clock.set_today(TODAY)
    path = tmp_path / "browser.db"
    conn = db.connect(path)
    seed.build(conn, demo=True)
    conn.close()
    app = create_app(path, "test-key")
    server = create_server(app, host="127.0.0.1", port=0, threads=24, channel_request_lookahead=1)

    def serve():
        # Closing the server from this thread interrupts its wait, which is expected.
        with contextlib.suppress(OSError):
            server.run()
    threading.Thread(target=serve, daemon=True).start()
    yield f"http://127.0.0.1:{server.effective_port}"
    server.close()
    # Each site has 24 threads. Left running, a few hundred tests use up every thread the computer allows.
    server.task_dispatcher.shutdown(timeout=1)
    clock.set_today(None)


@pytest.fixture
def open_page(chromium, site):
    """open_page("phone", "choir") gives a page that fails the test on any console error."""
    contexts, problems = [], []

    def make(size="laptop", user=None, offers_tour=False, **options):
        width, height = SIZES.get(size, size)
        context = chromium.new_context(viewport={"width": width, "height": height}, base_url=site, **options)
        contexts.append(context)
        # The offer of a tour has its own tests. Elsewhere, people have already answered it.
        if not offers_tour:
            context.add_cookies([{"name": "tour", "value": "seen", "url": site}])

        def only_this_site(route):
            if not route.request.url.startswith(site):
                problems.append(f"Outside request: {route.request.url}")
                route.abort()
            else:
                route.continue_()
        # Any request to another computer is blocked, as if there were no internet.
        context.route(lambda url: not url.startswith(site), only_this_site)
        page = context.new_page()
        page.on("console", lambda m: problems.append(f"{m.type}: {m.text} at {page.url}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda error: problems.append(f"{error} at {page.url}"))
        if user:
            page.goto("/sign-in")
            page.get_by_label("Email").fill(f"{user}@pegwell.example")
            page.get_by_label("Password").fill(seed.DEMO_PASSWORD)
            page.locator("main").get_by_role("button", name="Sign in").click()
            page.wait_for_url(lambda url: "/sign-in" not in url)
            page.wait_for_load_state()
        return page

    yield make
    for context in contexts:
        context.close()
    assert problems == []


def wait_for_board(page):
    page.locator("html[data-board-ready=yes]").wait_for(state="attached")


def let_it_settle(page):
    """Finish every movement, so a check sees the page at rest."""
    page.evaluate("""async () => {
        // Two frames, because a page change starts moving at the first paint, after "load".
        for (let n = 0; n < 2; n += 1) await new Promise(requestAnimationFrame);
        document.getAnimations().forEach(a => a.finish()); }""")


def wait_until(page, script, argument=None):
    """Wait for a script to be true. Playwright's own version needs eval, which our policy blocks."""
    for _ in range(100):
        if page.evaluate(script, argument):
            return
        page.wait_for_timeout(50)
    raise AssertionError(f"Never became true: {script}")
