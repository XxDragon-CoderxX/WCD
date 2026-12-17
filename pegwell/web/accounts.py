"""Creates accounts and checks passwords. Used by the Desk, sign-in and run.py."""
from __future__ import annotations

import re
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from .. import db
from ..core.errors import Problem

SHORTEST_PASSWORD = 10
# Checked when an email is unknown, so a wrong email takes as long as a wrong password.
DECOY_HASH = generate_password_hash("not a real password")


class EmailTaken(Problem):
    """Kept apart, because the sign-up page must not say that an email already has an account."""


def add_account(conn: sqlite3.Connection, name: str, email: str, organization: str, role: str,
                password: str, must_be_confirmed: bool = False) -> int:
    """Create an account. With `must_be_confirmed`, joining a group that exists needs a steward's yes."""
    name, email, organization = clean(name), email.strip(), clean(organization)
    if not name or not organization:
        raise Problem("Enter the person's name and their organization.")
    if not looks_like_email(email):
        raise Problem("Enter an email address like name@example.org.")
    if role not in ("borrower", "steward"):
        raise Problem("Choose borrower or steward.")
    check_new_password(password)
    # Hashing takes the longest, so it comes first: a taken email then answers no faster than a new one.
    password_hash = generate_password_hash(password)
    with db.write(conn):
        if db.row(conn, "user_by_email", email=email):
            raise EmailTaken("There is already an account with that email address.")
        found = db.row(conn, "organization_by_name", name=organization)
        organization_id = found["id"] if found else db.run(
            conn, "add_organization", name=organization, is_demo=0).lastrowid
        return db.run(conn, "add_user", name=name, email=email, role=role, password_hash=password_hash,
                      organization_id=organization_id,
                      membership="asked" if found and must_be_confirmed else "member").lastrowid


def clean(text: str) -> str:
    """One line with single spaces, so "Riverside  Choir" cannot pass for a second group."""
    return " ".join(text.split())[:80]


def looks_like_email(email: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)) and len(email) <= 200


def check_new_password(password: str) -> None:
    if len(password) < SHORTEST_PASSWORD:
        raise Problem(f"Use a password of {SHORTEST_PASSWORD} characters or more.")


def find_by_password(conn: sqlite3.Connection, email: str, password: str) -> sqlite3.Row | None:
    """The account, or None. It never says whether the email or the password was wrong."""
    user = db.row(conn, "user_by_email", email=email.strip())
    is_right = check_password_hash(user["password_hash"] if user else DECOY_HASH, password)
    return user if user and is_right else None


def change_password(conn: sqlite3.Connection, user: sqlite3.Row, old: str, new: str) -> None:
    if not check_password_hash(user["password_hash"], old):
        raise Problem("The current password is not right. Type it again.")
    check_new_password(new)
    with db.write(conn):
        db.run(conn, "set_password", id=user["id"], password_hash=generate_password_hash(new))
