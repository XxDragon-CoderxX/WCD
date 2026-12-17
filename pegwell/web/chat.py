"""The chat in the corner. It answers from this website only: the shed's records, the written answers,
and the text of the site's own pages. There is no AI in it, and nothing leaves this computer.

The page remembers which thing was talked about last, so "Is it free on Saturday?" works.
"""
from __future__ import annotations

import re
import sqlite3
from contextvars import Context

from flask import Blueprint, current_app, render_template, request, url_for

from .. import db
from ..core import clock, facts, loanbook, passages
from ..core.answers import answers_for, best_answers, rank, subject_words
from ..core.board import board_data, day_state, ruler_days
from ..core.dashboard import next_saturday
from ..core.planner import MOST_PEOPLE, Event, pull_list
from ..core.popularity import popularity
from ..core.search import ALSO_CALLED, edit_distance, mistakes_allowed, words_in
from ..core.stock import load_stock
from ..core.words import count_of, date_range, join_words, list_items, long_date, plural
from ..security import access
from .common import current_user, get_conn, sees_names
from .help import asked_text, item_with_code, plan_link, role_now
from .loans import loans_for

bp = Blueprint("chat", __name__)

HELLO = {"visitor": ["How does borrowing work?", "What is free on Saturday?", "What do I need for 80 people?"],
         "borrower": ["When are my loans due?", "What is free on Saturday?", "How do I ask for more time?"],
         "steward": ["Who is late?", "Who picks up today?", "How do I undo a mistake?"]}
ABOUT_IT = ["Is it free on Saturday?", "How heavy is it?", "What comes with it?"]
READ_PAGES = [("/how-it-works", "How it works"), ("/accessibility", "Accessibility"), ("/sources", "Sources"), ("/credits", "Credits")]
# Words in item names that mean other things in a question, such as "sign in" and "first time".
TOO_COMMON = {"first", "sign", "stand", "weight", "by", "lb", "aid", "movie", "light", "water", "film", "box", "back"}


@bp.get("/api/chat")
@access("public")
def chat():
    return reply(asked_text())


@bp.get("/chat")
@access("public")
def page():
    """The same chat without scripts: one question and its answer at a time."""
    question = asked_text()
    return render_template("pages/chat.html", question=question, said=reply(question))


def say(text: str, link: str = "", page: str = "", asks: list[str] | None = None, about: str = "", kind: str = "") -> dict:
    """One message: the words, where they came from, what to ask next, and what "it" now means."""
    return {"text": text, "link": link, "page": page, "asks": asks or [], "about": about, "kind": kind}


def reply(question: str) -> dict:
    """The first of these that has something to say. The last one always does."""
    role = role_now()
    if not question:
        return say("Hi. Ask me about borrowing, an item, or what is free on a day. I answer from this website.", asks=HELLO[role])
    item = item_with_code(question)
    if item:
        return about_item(item)
    for answer in (small_talk, not_on_the_site, for_people, whole_board, own_loans, todays_work, item_fact, written, from_pages, just_the_item):
        said = answer(question, role)
        if said:
            return said
    return say("I could not find that on this website. Try other words, or start from one of these.", "/help", "Every question", HELLO[role])


def small_talk(question: str, role: str) -> dict | None:
    text = " ".join(words_in(question))
    if re.search(r"\b(are you|is this|you re) (an? )?(ai|bot|robot|human|real|person|chatbot)\b|^(who|what) are you$", text):
        return say("I am a search of this website, not an AI and not a person. I only repeat what is written here or in the shed's records.", asks=HELLO[role])
    if re.fullmatch(r"(hi|hello|hey|good (morning|afternoon|evening))( there| pegwell)?", text):
        return say("Hi. What do you need?", asks=HELLO[role])
    if re.fullmatch(r"(ok |okay )?(thanks|thank you|thx|great|cool|bye|goodbye)( so much| a lot| bye)?", text):
        return say("You are welcome. Hang it back when you are done.")
    return None


def not_on_the_site(question: str, _role: str) -> dict | None:
    """Things people ask any lending shed that this website does not say."""
    if re.search(r"\bwhere('?s| is| are)? (the shed|you|pegwell)\b|\bthe shed'?s? (address|location|hours|open)|\b(opening|open) (hours|times?)\b|\bphone number\b|\b(what time|when) .*\b(open|close)s?\b", question.lower()):
        return say("This website does not give the shed's address, hours or phone number. Ask a steward.", asks=HELLO[role_now()])
    return None


def for_people(question: str, _role: str) -> dict | None:
    """ "What do I need for 80 people?" asks the planner."""
    found = re.search(r"\b(\d{1,4}) (people|guests|persons|of us|attendees)\b", question.lower())
    if not found or not 1 <= int(found[1]) <= MOST_PEOPLE:
        return None
    people, saturday, outdoors = int(found[1]), next_saturday(clock.today()), not re.search(r"\b(indoors?|inside)\b", question.lower())
    plan = pull_list(get_conn(), Event("meal", people, outdoors, True, saturday, saturday), clock.today())
    needs = join_words([count_of(line["needed"], line["name"]) for line in plan])
    return say(f"For a seated meal for {people}, {'outdoors' if outdoors else 'indoors'} with food: {needs}. The planner has other kinds of event and the reason for each number.",
               plan_link(people) if outdoors else plan_link(people).replace("outdoors", "indoors"), "Plan an event")


def whole_board(question: str, _role: str) -> dict | None:
    """ "What is free on Saturday?" counts the board for that day."""
    text, today = question.lower(), clock.today()
    if not re.search(r"\b(what|whats|what's|which|anything|everything|how many (items|things))\b.*\b(free|available|borrow|left)\b", text) or named_item(question):
        return None
    if not re.search(r"\b(free|available|left)\b", text) and not facts.days_in(question, today):
        return None
    day, _end = facts.days_in(question, today) or (today, today)
    stocks, names = load_stock(get_conn()), []
    items = db.rows(get_conn(), "active_items")
    for item in items:
        if not day_state(item["name"], stocks[item["id"]], day, today, False).free:
            names.append(item["name"])
    gone = f" All out: {join_words(names)}." if names else ""
    link = url_for("board.board", day=day) if day in ruler_days(today) else "/board"
    return say(f"{len(items) - len(names)} of {len(items)} items are free on {long_date(day)}.{gone}", link, "The board", kind="")


def own_loans(question: str, role: str) -> dict | None:
    """What this person has out and has coming. Only ever their own, or their group's once confirmed."""
    text = question.lower()
    if not re.search(r"^(when|what|which|is|are|do|did|has|show|my)\b.*\b(my|our)\b.*\b(loans?|requests?|reservations?|due|stuff|things|items)\b"
                     r"|^what (do|did|have) (i|we) (have|borrow|got|borrowed)|^when (do|must|should) (i|we) (return|bring)|^my loans?$", text):
        return None
    if role == "visitor":
        return say("Sign in, and I can tell you what you have and when it is due.", "/sign-in", "Sign in")
    if role == "steward":
        return None
    loans = loans_for(current_user())
    out = [loan for loan in loans if loan["request"]["status"] == "out"]
    coming = [loan for loan in loans if loan["request"]["status"] in ("waiting", "approved")]
    parts = [f"{list_items(loan['lines'], 'still_out')}, {'due ' + long_date(loan['request']['return_date'])}"
             + (f", {plural(loan['days_late'], 'day')} late" if loan["days_late"] else "") for loan in out]
    text = f"You have {'; '.join(parts)}." if parts else "You have nothing out right now."
    for loan in sorted(coming, key=lambda loan: loan["request"]["pickup_date"])[:2]:
        row = loan["request"]
        text += f" Coming up: {list_items(loan['lines'])}, {date_range(row['pickup_date'], row['return_date'])}, {'approved' if row['status'] == 'approved' else 'waiting for the steward'}."
    return say(text, "/loans", "My loans", ["How do I ask for more time?", "What if something breaks while I have it?"])


def todays_work(question: str, role: str) -> dict | None:
    """Who is late, who picks up, who brings back. Stewards only."""
    if role != "steward":
        return None
    text, today = question.lower(), clock.today()
    asks = [("late", r"\b(who|anyone|anybody|what|which).*\b(late|overdue)\b", "Late now", "Nobody is late."),
            ("going-out", r"\b(who|what).*\b(pick(s|ing)? up|picks? up|going out|leaving)\b", "Picking up today", "No pickups are left today."),
            ("coming-back", r"\b(who|what).*\b(com(es|ing) back|bring(s|ing)?|returns?|returning|due)\b", "Due back by today", "Nothing more is due back today.")]
    for show, pattern, title, nobody in asks:
        if re.search(pattern, text):
            loans = loanbook.loans_shown(get_conn(), show, today, today)
            rows = [f"{loan['request']['who']}, {list_items(loan['lines'], 'quantity' if show == 'going-out' else 'still_out')}"
                    + (f", {plural(loan['days_late'], 'day')}" if loan["days_late"] else "") for loan in loans]
            return say(f"{title}: {'; '.join(rows)}." if rows else nobody, f"/desk/loans?show={show}", "Loans")
    if re.search(r"\b(who|what|which|any).*\bwaiting\b", text) and "why" not in text:
        waiting = db.rows(get_conn(), "requests_by_status", status="waiting")
        who = join_words([row["who"] for row in waiting])
        return say(f"{plural(len(waiting), 'request')} waiting for you: {who}." if waiting else "No requests are waiting.", "/dashboard", "Dashboard")
    return None


def item_fact(question: str, role: str) -> dict | None:
    """Something about one thing: the one named, or the one talked about last."""
    today, last = clock.today(), request.args.get("about", "")
    kind, item, days = facts.kind_of(question), named_item(question), facts.days_in(question, today)
    is_next = re.match(r"(and|what about|how about)\b", question.lower())
    if item and not kind and not days and not is_next and set(subject_words(question)) <= set(words_in(item["name"])):
        return about_item(item)  # Only its name was typed.
    is_follow_up = len(words_in(question)) <= 8 and not subject_is_known(question)
    if item is None and last and is_follow_up and (kind or only_days(question)):
        item = db.row(get_conn(), "item_by_slug", slug=last)
    elif item is not None and not kind and is_next:
        kind = request.args.get("kind", "")  # "How heavy is the canopy?" then "What about the speaker?"
    if item is None or not item["active"] or not (kind or days) or kind not in ("", *(k for k, _ in facts.KINDS)):
        return None
    link, name = f"/items/{item['slug']}", item["name"]
    if kind == "popular":
        return say(popularity(get_conn(), item["id"], today)[0]["sentence"], f"{link}#popular", name, ABOUT_IT, item["slug"], kind) if role == "steward" else None
    if kind == "owned" or (kind == "free" and re.search(r"\bhow many\b", question.lower()) and not days):
        stock = load_stock(get_conn())[item["id"]]
        return say(f"The shed owns {item['quantity']}. {facts.availability(item, stock, (today, today), today, sees_names())}", link, name, ABOUT_IT, item["slug"], "free")
    if kind in ("", "free"):
        stock = load_stock(get_conn())[item["id"]]
        return say(facts.availability(item, stock, days or (today, today), today, sees_names()), link, name, ABOUT_IT[1:], item["slug"], "free")
    return say(facts.fact(kind, item), link, name, [ask for ask in ABOUT_IT if facts.kind_of(ask) != kind], item["slug"], kind)


def only_days(question: str) -> bool:
    """Does this only name a day, as in "And tomorrow?"? "Will it rain tomorrow?" names something else too."""
    left = re.sub(facts.DAY_WORDS, " ", question.lower())
    return facts.days_in(question, clock.today()) is not None and not subject_words(left)


def subject_is_known(question: str) -> bool:
    """Does a written answer fit this better than "it" does? "How do I change my password?" is not about the canopy."""
    has_pronoun = re.search(r"\b(it|its|they|them|one|that|this|those)\b", question.lower())
    return not has_pronoun and bool(rank(question, answers_for(role_now())))


def named_item(question: str) -> sqlite3.Row | None:
    """The item a question names, by its own name first, then by what people call it, then with a typing mistake."""
    typed = [word.removesuffix("s") for word in subject_words(question)]
    best, most = None, 0.0
    for item in sorted(db.rows(get_conn(), "active_items"), key=lambda item: -item["quantity"]):
        own = [word.removesuffix("s") for word in words_in(item["name"]) if not word.isdigit()]
        others = [word.removesuffix("s") for word in ALSO_CALLED.get(item["art"], "").split()]
        points = [max((how_close(word, own, 2.0), how_close(word, others, 1.5))) for word in typed]
        if not any(points) or sum(1 for p in points if p) == 1 and typed[points.index(max(points))] in TOO_COMMON:
            continue
        # "Canopy" alone means the canopy, not the canopy weight: a name that is fully used wins.
        score = sum(points) + 0.5 * (sum(points) >= 2 * len([w for w in own if w not in ("by", "lb")]))
        if score > most:
            best, most = item, score
    return best


def how_close(typed: str, names: list[str], worth: float) -> float:
    if typed in names:
        return worth
    allowed = mistakes_allowed(typed) if len(typed) > 4 else 0
    return worth / 2 if allowed and any(edit_distance(typed, name) <= min(allowed, 2) and len(name) > 4 for name in names) else 0.0


def written(question: str, role: str) -> dict | None:
    found = best_answers(question, role)
    if not found:
        return None
    best, *related = found
    thing = named_item(question)
    return say(best.answer, best.link, best.page, [row.question for row in related], thing["slug"] if thing else request.args.get("about", ""))


def from_pages(question: str, _role: str) -> dict | None:
    """The piece of the site's own text that fits best, word for word."""
    found = rank(re.sub(r"\b(come|comes|came)\b", "", passages.one_number(question.lower())), site_text())
    return say(found[0][1].answer, found[0][1].link, found[0][1].page) if found else None


def site_text() -> list:
    """The pages that explain things, read once as a visitor sees them, then kept."""
    app = current_app._get_current_object()
    if "site_text" not in app.extensions:
        # An empty context, so this reads the public page and never the page of the person asking.
        app.extensions["site_text"] = [
            piece for path, name in READ_PAGES
            for piece in passages.read_page(Context().run(lambda path=path: app.test_client().get(path).text), path, name)]
    return app.extensions["site_text"]


def just_the_item(question: str, _role: str) -> dict | None:
    item = named_item(question)
    return about_item(item) if item else None


def about_item(item: sqlite3.Row) -> dict:
    today = clock.today()
    state = board_data(get_conn(), today, sees_names(), only={item["id"]})[item["id"]][0]
    return say(f"{state['label']} {item['size'].replace(';', ',')}, {item['weight']}.", f"/items/{item['slug']}", item["name"], ABOUT_IT, item["slug"], "free")
