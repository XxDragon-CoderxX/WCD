"""Builds the Flask app: settings, page folders, security, routes and error pages."""
from __future__ import annotations

import logging
from pathlib import Path

from flask import Flask, render_template, request

from . import db, live, security, seed
from .core import words
from .web import api, auth, board, chat, dashboard, desk, desk_loans, help, loans, pages, plan, repairs, scan, shed, tour, wanted
from .web.common import close_connection, page_values

log = logging.getLogger("pegwell")

ERRORS = {
    400: ("That did not go through",
          "This page was open for a while, so its form is out of date. Go back, reload the page "
          "and try again."),
    403: ("This shelf is for stewards",
          "Your account can borrow, but this page is for the people who run the shed."),
    404: ("Nothing hangs here",
          "The page was moved, or the address has a typing mistake."),
    405: ("That did not go through", "Go back and use the button on the page."),
    413: ("That file is too large", "Choose a file smaller than 1 MB and try again."),
    500: ("Something broke on our side",
          "Nothing you entered was saved. Try again, and tell the steward if it keeps happening."),
}


def create_app(database: str | Path, secret_key: str, dev: bool = False) -> Flask:
    app = Flask(__name__, template_folder="views")
    app.config.update(DATABASE=str(database), SECRET_KEY=secret_key, DEV=dev,
                      MAX_CONTENT_LENGTH=1024 * 1024, LIVE=live.Broadcaster())
    app.jinja_env.trim_blocks = app.jinja_env.lstrip_blocks = True
    app.jinja_env.filters.update(
        long_date=words.long_date, short_date=words.short_date, date_range=words.date_range,
        plural=words.plural, join_words=words.join_words, list_items=words.list_items,
        count_of=words.count_of)
    security.protect(app)
    app.context_processor(page_values)
    app.teardown_appcontext(close_connection)
    for module in (pages, board, plan, loans, dashboard, desk, desk_loans, repairs, scan, shed, help, chat, auth, wanted, api):
        app.register_blueprint(module.bp)
    tour.set_up(app)
    if dev:
        app.register_blueprint(pages.dev)
    for code in ERRORS:
        app.register_error_handler(code, show_error)
    remind_about_sources(app)
    return app


def show_error(error: Exception) -> tuple[str, int]:
    code = getattr(error, "code", 500) or 500
    title, explanation = ERRORS.get(code, ERRORS[500])
    if request.path.startswith("/api/"):
        return {"error": explanation}, code
    return render_template("pages/error.html", title=title, explanation=explanation), code


def remind_about_sources(app: Flask) -> None:
    """A note in the log, never on the site, until every source has been checked by a person."""
    conn = db.connect(app.config["DATABASE"])
    unchecked = seed.unverified_sources(conn)
    conn.close()
    if unchecked:
        log.warning("Open these sources, check them, and set verified to yes in "
                    "data/sources.csv: %s", ", ".join(unchecked))
