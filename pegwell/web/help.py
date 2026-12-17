"""Search and help: one box for items, pages, actions and written answers. There is no AI in it.

The server builds every result, so a person is only ever sent what their role may see.
"""
from __future__ import annotations

import re

from flask import Blueprint, redirect, render_template, request, url_for

from .. import db
from ..core import catalog, clock
from ..core.answers import answers_for, best_answers, subject_words
from ..core.availability import free_units
from ..core.dashboard import next_saturday
from ..core.planner import MOST_PEOPLE
from ..core.search import ALSO_CALLED, best_match, matches, words_in
from ..core.stock import load_stock
from ..security import access
from . import tour
from .common import current_user, get_conn

bp = Blueprint("help", __name__)

EVERYONE = ("visitor", "borrower", "steward")
VISITOR, BORROWER, STEWARD, SIGNED_IN = ("visitor",), ("borrower",), ("steward",), ("borrower", "steward")
MOST_ITEMS, MOST_PLACES = 4, 4
LONGEST_QUESTION = 120

# Name, address, who may open it, and other words people use for it.
PAGES = [
    ("The board", "/board", EVERYONE, "items equipment list free find shelf"),
    ("Plan an event", "/plan", EVERYONE, "planner party people supplies"),
    ("How it works", "/how-it-works", EVERYONE, "help guide rules about questions"),
    ("Search and help", "/help", EVERYONE, "questions answers support"),
    ("Sources", "/sources", EVERYONE, "references facts citations"),
    ("Accessibility", "/accessibility", EVERYONE, "wcag keyboard disability"),
    ("Credits", "/credits", EVERYONE, "about made licenses"),
    ("Dashboard", "/dashboard", SIGNED_IN, "home overview start"),
    ("My loans", "/loans", BORROWER, "borrowed history requests return"),
    ("Tray", "/tray", BORROWER, "cart basket reserve"),
    ("Change password", "/account", SIGNED_IN, "account security"),
    ("Loans", "/desk/loans", STEWARD, "requests out history borrowed"),
    ("Repairs", "/desk/repairs", STEWARD, "broken damaged fix"),
    ("Items", "/desk/items", STEWARD, "equipment catalog inventory edit"),
    ("Import", "/desk/import", STEWARD, "spreadsheet csv upload"),
    ("Labels", "/desk/labels", STEWARD, "qr codes stickers scan"),
    ("Insights", "/desk/insights", STEWARD, "popular busiest idle reports statistics"),
    ("People", "/desk/people", STEWARD, "accounts users members borrowers groups"),
]
# "weekend" becomes the next Saturday. Nothing here changes a loan: it opens the right page.
ACTIONS = [
    ("See what is free on Saturday", "/board?day=weekend", EVERYONE, "weekend available open today"),
    ("Take the tour", "tour", EVERYONE, "guide new start introduction quick"),
    ("Create a borrower account", "/signup", VISITOR, "sign up register join new"),
    ("Sign in", "/sign-in", VISITOR, "log in login account"),
    ("Ask for more time", "/loans", BORROWER, "extend longer late extension"),
    ("Add a repair", "/desk/repairs#add", STEWARD, "broken damaged fix send"),
    ("Add an item", "/desk/items/new", STEWARD, "new equipment create"),
    ("Add a person", "/desk/people", STEWARD, "new borrower account member"),
    ("Print the labels", "/desk/labels", STEWARD, "qr code stickers"),
    ("See who is late", "/desk/loans?show=late", STEWARD, "overdue behind"),
    ("See who picks up today", "/desk/loans?show=going-out", STEWARD, "going out hand pickup leaving"),
    ("See who brings things back today", "/desk/loans?show=coming-back", STEWARD, "coming back return check in due"),
]
# These press the same buttons as the dock and the footer.
DISPLAY = [("dark", "dark mode", "night theme light black"), ("large", "larger text", "big bigger font size"),
           ("still", "less motion", "animation animations movement reduce")]
SUGGESTIONS = {
    "visitor": ["?How does borrowing work?", "See what is free on Saturday", "Plan for 80 people", "Create a borrower account"],
    "borrower": ["?How do I ask for more time?", "See what is free on Saturday", "Plan for 80 people", "My loans"],
    "steward": ["See who picks up today", "See who is late", "Add a repair", "?How do I check something in?"],
}


def role_now() -> str:
    user = current_user()
    return user["role"] if user else "visitor"


def asked_text() -> str:
    return " ".join(request.args.get("q", "").split())[:LONGEST_QUESTION]


@bp.get("/help")
@access("public")
def page():
    question, role = asked_text(), role_now()
    labelled = item_with_code(question)
    if labelled:
        return redirect(url_for("board.item", slug=labelled["slug"]))
    return render_template("pages/help.html", question=question, everything=answers_for(role), **results(question, role))


@bp.get("/api/ask")
@access("public")
def ask():
    """The same results as the page, without the page around them."""
    question = asked_text()
    return render_template("partials/found.html", question=question, **results(question, role_now()))


def results(question: str, role: str) -> dict:
    if not question:
        return {"suggestions": suggestions(role)}
    labelled = item_with_code(question)
    if labelled:
        return {"items": with_counts([labelled])}
    return {"answers": best_answers(question, role), "items": with_counts(items_like(question)),
            "pages": places(PAGES, question, role), "actions": planned(question) + places(ACTIONS, question, role) + display_actions(question)}


def item_with_code(text: str):
    """A label's code, such as PW-009, names exactly one item."""
    item = db.row(get_conn(), "item_by_id", id=catalog.id_from_code(text))
    return item if item and item["active"] else None


def items_like(question: str) -> list:
    """Items that hold every word that matters, or else the one a single word names."""
    items, words = db.rows(get_conn(), "active_items"), subject_words(question)
    if not words or len("".join(words)) < 2:
        return []
    found = [item for item in items if matches(" ".join(words), item)]
    if not found:
        named = [best_match(word, items) for word in words if len(word) > 3]
        found = [item for item in named if item and any(names_it(word, item) for word in words)]
    best = best_match(" ".join(words), items)
    found.sort(key=lambda item: best is not None and item["id"] != best["id"])
    return list({item["id"]: item for item in found}.values())[:MOST_ITEMS]


def names_it(typed: str, item) -> bool:
    """Is this word in a question the name of the thing, or what people also call it? "Tents" names the canopy."""
    known = words_in(item["name"]) + ALSO_CALLED.get(item["art"], "").split()
    return any(len(word) > 3 and typed.removesuffix("s") == word.removesuffix("s") for word in known)


def with_counts(items: list) -> list[dict]:
    stocks, today = load_stock(get_conn()) if items else {}, clock.today()
    return [{"name": item["name"], "art": item["art"], "link": f"/items/{item['slug']}",
             "free": free_units(stocks[item["id"]], today, today, today), "total": item["quantity"]} for item in items]


def places(table: list[tuple], question: str, role: str) -> list[dict]:
    """Pages or actions whose name or other words start with every word typed. Names come first."""
    typed = subject_words(question) or words_in(question)
    found = []
    for name, link, who, others in table:
        own = words_in(name)
        if role in who and typed and all(any(w.startswith(t) for w in own + others.split()) for t in typed):
            is_named = all(any(w.startswith(t) for w in own) for t in typed)
            found.append((not is_named, {"name": name, "link": real_link(link)}))
    return [place for _rank, place in sorted(found, key=lambda pair: pair[0])[:MOST_PLACES]]


def real_link(link: str) -> str:
    return tour.stops()[0]["link"] if link == "tour" else link.replace("weekend", str(next_saturday(clock.today())))


def planned(question: str) -> list[dict]:
    """ "Plan for 80 people" opens the planner with 80 filled in."""
    number = re.search(r"\b\d{1,4}\b", question)
    about_people = re.search(r"\b(plan\w*|people|guests?|persons?|party|event|meal|attend\w*)\b", question.lower())
    if not number or not about_people or not 1 <= int(number[0]) <= MOST_PEOPLE:
        return []
    return [{"name": f"Plan for {int(number[0])} people", "link": plan_link(int(number[0]))}]


def plan_link(people: int) -> str:
    day = next_saturday(clock.today())
    return url_for("plan.plan", kind="meal", people=people, place="outdoors", food="yes", **{"from": day, "to": day})


def display_actions(question: str) -> list[dict]:
    chosen, typed = request.cookies.get("look", "").split("."), subject_words(question)
    return [{"name": f"Turn {'off' if key in chosen else 'on'} {name}", "press": key} for key, name, others in DISPLAY
            if typed and all(any(w.startswith(t) for w in ["turn", "on", "off", *name.split(), *others.split()]) for t in typed)]


def suggestions(role: str) -> list[dict]:
    """Four useful things to start from. A leading "?" marks a question to ask in the box."""
    known = {name: real_link(link) for name, link, who, _ in PAGES + ACTIONS if role in who}
    known["Plan for 80 people"] = plan_link(80)
    return [{"name": text[1:], "link": url_for("help.page", q=text[1:]), "asks": True} if text.startswith("?")
            else {"name": text, "link": known[text]} for text in SUGGESTIONS[role]]
