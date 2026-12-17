"""Sign in, sign up, sign out and the account page."""
from __future__ import annotations

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from .. import db, seed
from ..core.errors import Problem
from ..security import access, safe_next, start_session
from . import accounts, wanted
from .common import announce_change, current_user, get_conn

bp = Blueprint("auth", __name__)
# Said for any email we cannot use, so nobody can find out who has an account here.
CHECK_DETAILS = "Check your details or sign in."


@bp.get("/sign-in")
@access("public")
def sign_in():
    if current_user():
        return redirect(url_for("dashboard.home"))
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
        return _form(errors, email)
    if limiter.must_wait(email, address):
        return _form({"email": "Too many tries. Wait one minute, then try again."}, email)
    user = accounts.find_by_password(get_conn(), email, password)
    if user is None:
        limiter.add(email, address)
        wrong = "That email and password do not match. Check both and try again."
        return _form({"email": wrong}, email)
    limiter.forget(email, address)
    return _welcome(user)


def _welcome(user):
    """Start the session, add what they wanted before signing in, and go back to that page."""
    start_session(user["id"], user["email"])
    return redirect(wanted.claim(user) or safe_next(request.form.get("next"), "/dashboard"))


def _form(errors: dict | None = None, email: str = "") -> str:
    demo_accounts = seed.accounts_to_show() if seed.has_demo(get_conn()) else []
    return render_template("pages/sign_in.html", errors=errors or {}, email=email,
                           next=request.values.get("next", ""), demo_accounts=demo_accounts,
                           wanted=wanted.waiting(),
                           demo_password=seed.DEMO_PASSWORD)


@bp.get("/signup")
@access("public")
def sign_up():
    if current_user():
        return redirect(url_for("dashboard.home"))
    return _sign_up_form()


@bp.post("/signup")
@access("public")
def sign_up_send():
    """Create a borrower. Any role sent with the form is ignored: the word below is the only one used."""
    values = {key: request.form.get(key, "").strip() for key in ("name", "group", "new_group", "email")}
    password = request.form.get("password", "")
    errors = check_sign_up(values, password)
    if errors:
        return _sign_up_form(errors, values)
    limiter, address = current_app.extensions["sign_up_limiter"], request.remote_addr or ""
    if limiter.must_wait(address):
        return _sign_up_form({"email": "Too many tries. Wait ten minutes, then try again."}, values)
    limiter.add(address)
    try:
        user_id = accounts.add_account(
            get_conn(), name=values["name"], email=values["email"], role="borrower", password=password,
            organization=values["group"] or values["new_group"], must_be_confirmed=True)
    except accounts.EmailTaken:
        return _sign_up_form({"email": CHECK_DETAILS}, values)
    announce_change([], user_id)
    return _welcome(db.row(get_conn(), "user_by_id", id=user_id))


def check_sign_up(values: dict[str, str], password: str) -> dict[str, str]:
    """Problems by field name. A bad email gets the same words as a taken one."""
    errors = {}
    if not values["name"]:
        errors["name"] = "Enter your name."
    groups = [g["name"] for g in db.rows(get_conn(), "borrower_groups")]
    if values["group"] and values["group"] not in groups:
        errors["group"] = "Choose a group from the list, or add a new one."
    elif not values["group"] and not values["new_group"]:
        errors["new_group"] = "Choose your group, or enter a new group's name."
    if not accounts.looks_like_email(values["email"]):
        errors["email"] = CHECK_DETAILS
    if len(password) < accounts.SHORTEST_PASSWORD:
        errors["password"] = f"Use a password of {accounts.SHORTEST_PASSWORD} characters or more."
    return errors


def _sign_up_form(errors: dict | None = None, values: dict | None = None) -> str:
    return render_template("pages/sign_up.html", errors=errors or {}, values=values or {},
                           groups=db.rows(get_conn(), "borrower_groups"), wanted=wanted.waiting(),
                           next=request.values.get("next", ""))


@bp.post("/sign-out")
@access("public")
def sign_out():
    session.clear()
    flash("Signed out.", "done")
    return redirect(url_for("pages.home"))


@bp.get("/account")
@access("account")
def account():
    return render_template("pages/account.html", errors={})


@bp.post("/account")
@access("account")
def account_send():
    try:
        accounts.change_password(get_conn(), current_user(), request.form.get("old", ""),
                                 request.form.get("new", ""))
    except Problem as problem:
        field = "new" if "characters" in str(problem) else "old"
        return render_template("pages/account.html", errors={field: str(problem)})
    flash("Password changed.", "done")
    return redirect(url_for("auth.account"))
