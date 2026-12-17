"""The chat: what it answers, where each answer comes from, and what it must never say. Today is Thursday, April 15, 2027."""
import csv
import re
from pathlib import Path

import pytest

ITEMS = {row["name"]: row for row in csv.DictReader((Path(__file__).parents[2] / "data" / "items.csv").open())}


def ask(person, question, about="", kind=""):
    return person.get("/api/chat", query_string={"q": question, "about": about, "kind": kind}).json


@pytest.mark.parametrize("question, link, words", [
    ("How heavy is the canopy?", "/items/canopy", ITEMS["Canopy 10 by 10"]["weight"]),
    ("how big is the projecter screen", "/items/projection-screen", "8 ft wide"),
    ("what comes with the speaker", "/items/pa-speaker", "stand, power cord, 25 ft cable"),
    ("does the wagon fit in a car", "/items/wagon", "in a car"),
    ("how many chairs do you have", "/items/folding-chair", "The shed owns 150."),
    ("who has the megaphone", "/items/megaphone", "days late"),
    ("canopy weight", "/items/canopy-weight", "40 lb each"),
    ("how long can i keep a chair", "/how-it-works#borrow-title", "30 days"),
    ("how do i give it back late", "/how-it-works#late", "shows as late"),
    ("where does $757,500 come from", "/sources#toolbank-saved", "$757,500"),
    ("who wrote the code", "/credits", "Claude Code"),
    ("when are my loans due", "/sign-in", "Sign in")])
def test_answers_come_from_the_site(visitor, question, link, words):
    answer = ask(visitor, question)
    assert answer["link"] == link and words in answer["text"]
    assert visitor.get(link.partition("#")[0]).status_code == 200


def test_it_remembers_what_was_talked_about(visitor):
    first = ask(visitor, "How heavy is the canopy?")
    second = ask(visitor, "Is it free on Saturday?", first["about"], first["kind"])
    assert "Canopy 10 by 10" in second["text"] and "Saturday, April 17" in second["text"]
    third = ask(visitor, "And tomorrow?", second["about"], second["kind"])
    assert "Canopy 10 by 10" in third["text"] and "Friday, April 16" in third["text"]
    other = ask(visitor, "What about the wagon?", first["about"], first["kind"])
    assert other["text"].startswith(f"Wagon: {ITEMS['Wagon']['weight']}")


def test_counts_match_the_board(visitor):
    answer = ask(visitor, "what's free on Saturday?")
    assert "Saturday, April 17" in answer["text"]
    count = re.match(r"(\d+ of \d+) items", answer["text"])[1]
    assert f"{count} items free" in visitor.get("/board?day=2027-04-17").text


@pytest.mark.parametrize("question", ["what is the capital of france", "will it rain tomorrow", "do you have a generator", "asdfgh", "<b>"])
def test_it_never_makes_something_up(visitor, question):
    answer = ask(visitor, question, about="canopy", kind="weight")
    assert answer["text"].startswith("I could not find that on this website.")


def test_it_does_not_guess_the_address(visitor):
    assert "does not give" in ask(visitor, "where is the shed")["text"]


def test_names_and_loans_stay_private(visitor, choir, steward):
    for question in ("who has the megaphone", "who is late", "what is waiting", "who picks up today"):
        assert "Scout Troop" not in ask(visitor, question)["text"], question
    assert "60 folding chairs" in ask(choir, "what do i have")["text"]
    for question in ("what is waiting", "who picks up today", "how popular is the chair"):
        assert "Food Pantry" not in ask(choir, question)["text"] and "Borrowed" not in ask(choir, question)["text"]
    assert "Scout Troop 12" in ask(steward, "who is late")["text"]
    assert "Borrowed" in ask(steward, "how popular is the chair")["text"]


def test_reading_the_pages_never_uses_up_a_message(visitor):
    visitor.post("/display", {"turn": "large", "next": "/board"})  # Leaves "Display saved." for the next page.
    ask(visitor, "which typeface license")
    assert "Display saved." in visitor.get("/board").text


def test_the_page_works_without_scripts(visitor):
    page = visitor.get("/chat?q=how+heavy+is+the+canopy").text
    assert ITEMS["Canopy 10 by 10"]["weight"] in page and 'name="about" value="canopy"' in page
    assert "<script>alert" not in visitor.get("/chat", query_string={"q": "<script>alert(1)</script>"}).text
    assert 'data-chat-open' in visitor.get("/board").text
