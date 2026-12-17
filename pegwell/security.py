"""Sign-in limits, form tokens, safety headers and the one role check used by every route."""
from __future__ import annotations

import functools
import hmac
import secrets
import sqlite3
import threading
import time
from collections.abc import Callable
from urllib.parse import urlsplit

from flask import Flask, Response, abort, flash, redirect, request, session, url_for
from flask.sessions import SecureCookieSessionInterface

HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; "
                                "form-action 'self'"),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}
# Who may use a route. "account" is anyone signed in. Stewards have no tray and no loans of their own.
ROLES_FOR = {"public": ("visitor", "borrower", "steward"), "account": ("borrower", "steward"),
             "borrower": ("borrower",), "steward": ("steward",)}
SIGN_IN_FIRST = "Sign in to use your tray."
STEWARDS_HAVE_NO_TRAY = "Borrowers reserve items. You can hand them out from here."


class SessionCookies(SecureCookieSessionInterface):
    """Marks the cookie Secure when, and only when, the page came over HTTPS."""

    def get_cookie_secure(self, app: Flask) -> bool:
        return request.is_secure


def protect(app: Flask) -> None:
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    app.session_interface = SessionCookies()
    app.extensions["sign_in_limiter"] = Limiter(most=5, wait_seconds=60)
    app.extensions["sign_up_limiter"] = Limiter(most=8, wait_seconds=600)
    app.before_request(check_form_token)
    app.after_request(add_headers)


def add_headers(response: Response) -> Response:
    response.headers.update(HEADERS)
    if request.endpoint != "static":
        # Pages can hold names, so a shared computer must not keep copies.
        response.headers.setdefault("Cache-Control", "no-store")
    return response


def form_token() -> str:
    """A secret in the session and in every form. Another site cannot know it."""
    if "token" not in session:
        session["token"] = secrets.token_urlsafe(24)
    return session["token"]


def new_form_key() -> str:
    """A fresh key for each form shown, so sending it twice saves it once."""
    return secrets.token_urlsafe(12)


def check_form_token() -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    sent = request.form.get("token", "")
    if not hmac.compare_digest(sent.encode(), session.get("token", "").encode()) or not sent:
        abort(400)


def access(level: str) -> Callable:
    """Every route names who may use it: public, account (anyone signed in), borrower or steward."""
    allowed = ROLES_FOR[level]

    def decorate(view: Callable) -> Callable:
        @functools.wraps(view)
        def checked(*args, **kwargs):
            from .web.common import current_user
            user = current_user()
            if (user["role"] if user else "visitor") in allowed:
                return view(*args, **kwargs)
            return refuse(user)
        checked.access_level = level
        return checked
    return decorate


def refuse(user: sqlite3.Row | None) -> Response | tuple[dict, int]:
    """Visitors go to the sign-in page, stewards back to their dashboard, borrowers get a plain no."""
    if user and user["role"] == "borrower":
        abort(403)
    message = STEWARDS_HAVE_NO_TRAY if user else SIGN_IN_FIRST
    if request.path.startswith("/api/") or request.headers.get("Accept", "").startswith("application/json"):
        return {"error": message}, 403 if user else 401
    if user:
        flash(message, "problem")
        return redirect(url_for("dashboard.home"))
    came_from = request.full_path.rstrip("?") if request.method == "GET" else "/board"
    return redirect(url_for("auth.sign_in", next=came_from))


def start_session(user_id: int, email: str) -> None:
    """A new session at sign-in, keeping only what the visitor wanted to add to a tray."""
    wanted = session.get("wanted")
    session.clear()
    session["user"], session["email"] = user_id, email
    if wanted:
        session["wanted"] = wanted
    form_token()


def safe_next(target: str | None, otherwise: str = "/board") -> str:
    """Only ever send people to a page on this site."""
    target = target or ""
    parts = urlsplit(target)
    is_local = (target.startswith("/") and not target.startswith("//") and "\\" not in target
                and not parts.scheme and not parts.netloc)
    return target if is_local else otherwise


class Limiter:
    """Counts tries for one key, such as an email and an address. Too many mean a wait."""

    def __init__(self, most: int, wait_seconds: int) -> None:
        self._most, self._wait = most, wait_seconds
        self._lock = threading.Lock()
        self._tries: dict[tuple[str, ...], list[float]] = {}

    def _recent(self, key: tuple[str, ...]) -> list[float]:
        cutoff = time.monotonic() - self._wait
        recent = [at for at in self._tries.get(key, []) if at > cutoff]
        if recent:
            self._tries[key] = recent
        else:
            self._tries.pop(key, None)
        return recent

    def must_wait(self, *key: str) -> bool:
        with self._lock:
            return len(self._recent(key)) >= self._most

    def add(self, *key: str) -> None:
        with self._lock:
            self._tries[key] = [*self._recent(key), time.monotonic()]

    def forget(self, *key: str) -> None:
        with self._lock:
            self._tries.pop(key, None)
