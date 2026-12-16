"""Sign-in limits, form tokens, safety headers and the one role check used by every route."""
from __future__ import annotations

import functools
import hmac
import secrets
import threading
import time
from collections.abc import Callable
from urllib.parse import urlsplit

from flask import Flask, Response, abort, redirect, request, session, url_for
from flask.sessions import SecureCookieSessionInterface

HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; frame-ancestors 'none'; base-uri 'self'; "
                                "form-action 'self'"),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}
LEVELS = {"public": 0, "borrower": 1, "steward": 2}


class SessionCookies(SecureCookieSessionInterface):
    """Marks the cookie Secure when, and only when, the page came over HTTPS."""

    def get_cookie_secure(self, app: Flask) -> bool:
        return request.is_secure


def protect(app: Flask) -> None:
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    app.session_interface = SessionCookies()
    app.extensions["sign_in_limiter"] = SignInLimiter()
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
    """Every route names who may use it: public, borrower (any account) or steward."""
    needed = LEVELS[level]

    def decorate(view: Callable) -> Callable:
        @functools.wraps(view)
        def checked(*args, **kwargs):
            from .web.common import current_user
            user = current_user()
            have = LEVELS[user["role"]] if user else 0
            if have >= needed:
                return view(*args, **kwargs)
            if user:
                abort(403)
            if request.path.startswith("/api/"):
                abort(403)
            came_from = request.full_path.rstrip("?") if request.method == "GET" else "/board"
            return redirect(url_for("auth.sign_in", next=came_from))
        checked.access_level = level
        return checked
    return decorate


def start_session(user_id: int) -> None:
    """A new session at sign-in, keeping only the tray."""
    tray = session.get("tray")
    session.clear()
    session["user"] = user_id
    if tray:
        session["tray"] = tray
    form_token()


def safe_next(target: str) -> str:
    """Only ever send people to a page on this site."""
    parts = urlsplit(target or "")
    is_local = (target.startswith("/") and not target.startswith("//") and "\\" not in target
                and not parts.scheme and not parts.netloc)
    return target if is_local else "/board"


class SignInLimiter:
    """Five wrong passwords for one email from one address mean a one-minute wait."""
    MOST_FAILURES = 5
    WAIT_SECONDS = 60

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._failures: dict[tuple[str, str], list[float]] = {}

    def _recent(self, key: tuple[str, str]) -> list[float]:
        cutoff = time.monotonic() - self.WAIT_SECONDS
        recent = [at for at in self._failures.get(key, []) if at > cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def must_wait(self, email: str, address: str) -> bool:
        with self._lock:
            return len(self._recent((email.lower(), address))) >= self.MOST_FAILURES

    def failed(self, email: str, address: str) -> None:
        key = (email.lower(), address)
        with self._lock:
            self._failures[key] = [*self._recent(key), time.monotonic()]

    def worked(self, email: str, address: str) -> None:
        with self._lock:
            self._failures.pop((email.lower(), address), None)
