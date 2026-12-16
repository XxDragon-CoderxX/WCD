"""Sign in, sign out and the account page."""
from __future__ import annotations

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from .. import seed
from ..core.errors import Problem
from ..security import access, safe_next, start_session
from . import accounts
from .common import current_user, get_conn

bp = Blueprint("auth", __name__)


@bp.get("/sign-in")
@access("public")
def sign_in():
    if current_user():
        return redirect(url_for("board.board"))
    return _form()


@bp.post("/sign-in")
@access("public")
def sign_in_send():
    email, password = request.form.get("email", "").strip(), request.form.get("password", "")
    limiter, address = current_app.extensions["sign_in_limiter"], request.remote_addr or ""
    errors = {}
    if not email:
        errors["email"] = "Enter your email address."
    if not password:
        errors["password"] = "Enter your password."
    if errors:
        return _form(errors, email), 422
    if limiter.must_wait(email, address):
        return _form({"email": "Too many tries. Wait one minute, then try again."}, email), 429
    user = accounts.find_by_password(get_conn(), email, password)
    if user is None:
        limiter.failed(email, address)
        wrong = "That email and password do not match. Check both and try again."
        return _form({"email": wrong}, email), 422
    limiter.worked(email, address)
    start_session(user["id"])
    flash(f"Signed in as {user['organization']}.", "done")
    start = "/desk" if user["role"] == "steward" else "/board"
    return redirect(safe_next(request.form.get("next") or start))


def _form(errors: dict | None = None, email: str = "") -> str:
    demo_accounts = seed.read_csv("organizations.csv") if seed.has_demo(get_conn()) else []
    return render_template("pages/sign_in.html", errors=errors or {}, email=email,
                           next=request.values.get("next", ""), demo_accounts=demo_accounts,
                           demo_password=seed.DEMO_PASSWORD)


@bp.post("/sign-out")
@access("public")
def sign_out():
    session.clear()
    flash("Signed out.", "done")
    return redirect(url_for("pages.home"))


@bp.get("/account")
@access("borrower")
def account():
    return render_template("pages/account.html", errors={})


@bp.post("/account")
@access("borrower")
def account_send():
    try:
        accounts.change_password(get_conn(), current_user(), request.form.get("old", ""),
                                 request.form.get("new", ""))
    except Problem as problem:
        field = "new" if "characters" in str(problem) else "old"
        return render_template("pages/account.html", errors={field: str(problem)}), 422
    flash("Password changed.", "done")
    return redirect(url_for("auth.account"))
