"""Search and help: the ranking, twenty real questions, and questions that must find nothing."""
import csv
import math

import pytest

from pegwell.core import answers
from pegwell.core.answers import Answer, best_answers, rank


def found(question, role="borrower"):
    best = best_answers(question, role)
    return best[0].question if best else None


@pytest.mark.parametrize("question, expected", [
    ("How do I give it back late", "What happens if I return something late?"),
    ("what happens if i'm overdue", "What happens if I return something late?"),
    ("how long can i keep a canopy", "How long can I keep something?"),
    ("can i extnd my loan", "How do I ask for more time?"),
    ("cancle my booking", "How do I cancel a reservation?"),
    ("damged chair what do i do", "What if something breaks while I have it?"),
    ("someone else has my date", "What if two groups want the same thing on the same day?"),
    ("waitlsit", "How does the waitlist work?"),
    ("how much does it cost", "What does it cost?"),
    ("do you email me", "Does Pegwell send email?"),
    ("how do i change my pasword", "How do I change my password?"),
    ("dark mdoe", "How do I turn on dark mode?"),
    ("make writing larger", "How do I make the text bigger?"),
    ("screen reader", "Can I use Pegwell with a keyboard or a screen reader?"),
    ("who can see our name", "Who can see my group's name?"),
    ("how do i plan a party", "How does the planner work?"),
    ("where do the numbers come from", "Where do the planner's numbers come from?"),
    ("how far in advance can i book", "How far ahead can I reserve?"),
    ("still waiting for aproval", "Why is my request still waiting?"),
    ("put it on my calendar", "Can I add a loan to my calendar?"),
    ("join my organization", "How do I join my group?"),
    ("how does borrowing work", "How does borrowing work?"),
])
def test_real_questions(question, expected):
    assert found(question) == expected


@pytest.mark.parametrize("question, expected", [
    ("scan qr code", "How do the printed labels work?"), ("undo a mistake", "How do I undo a mistake?"),
    ("fix a broken speaker", "How do I send something to repair?"), ("repair is done", "How do I finish a repair?"),
    ("how do i check in a chair", "How do I check something in?"), ("reject request", "How do I approve or decline a request?"),
])
def test_steward_questions(question, expected):
    assert found(question, "steward") == expected
    assert found(question, "borrower") != expected and found(question, "visitor") != expected


@pytest.mark.parametrize("question", [
    "what is the capital of france", "best pizza recipe", "will it rain tomorrow", "who won the world cup",
    "how do i fix my car engine", "play some music", "tell me a joke", "asdfgh", "", "?!", "the"])
@pytest.mark.parametrize("role", ["visitor", "borrower"])
def test_unrelated_questions_find_nothing(question, role):
    assert best_answers(question, role) == []


def test_roles_see_only_their_rows():
    rows = list(csv.DictReader(answers.FILE.open(encoding="utf-8")))
    assert 30 <= len(rows) <= 40 and len({row["question"] for row in rows}) == len(rows)
    for role in ("visitor", "borrower", "steward"):
        allowed = {row["question"] for row in rows if row["who"] == "everyone" or role in row["who"].split()}
        assert {row.question for row in answers.answers_for(role)} == allowed
    assert all(set(row["who"].split()) <= {"everyone", "visitor", "borrower", "steward"} for row in rows)


def row(name, **counts):
    return Answer(name, "", "/", "", ("everyone",), counts)


def test_the_score_worked_by_hand():
    """The example in STUDY_GUIDE.md. Three rows, and the question "late loan"."""
    rows = [row("A", late=3, loan=1), row("B", loan=3, more=1), row("C", dark=3, mode=1)]
    late, loan = math.log(1 + 2.5 / 1.5), math.log(1 + 1.5 / 2.5)
    [(score, best)] = rank("late loan", rows)
    assert best.question == "A"
    assert score == pytest.approx(late * 3 * 2.2 / (3 + 1.2) + loan * 1 * 2.2 / (1 + 1.2))


def test_rare_words_and_short_rows_count_for_more():
    rows = [row("rare", loan=1, projector=1), row("common", loan=1, chair=1), row("other", loan=1, table=1)]
    assert rank("loan projector", rows)[0][1].question == "rare"
    long_and_short = [row("long", loan=1, a1=6, b1=6), row("short", loan=1)]
    assert [r.question for _score, r in rank("loan", long_and_short)] == ["short", "long"]
