"""Finds the written answer that fits a question best, using a ranking called BM25.

There is no AI here. Every answer is a row in data/answers.csv, and is shown word for word or not at all.
BM25 scores a row in three steps: a word the question shares with the row adds points, a rare word adds
more than a common one, and a long row gets a little less. STUDY_GUIDE.md works through an example.
"""
from __future__ import annotations

import csv
import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .search import ALSO_CALLED, edit_distance, mistakes_allowed, other_names, words_in

FILE = Path(__file__).parent.parent.parent / "data" / "answers.csv"
# The usual BM25 settings. K limits how much a repeated word helps, B how much a long row loses.
K, B = 1.2, 0.75
# A word in the question tells us more about a row than the same word in its answer.
QUESTION_COUNTS, EXTRA_COUNTS, ANSWER_COUNTS = 3, 2, 1
# How good each kind of match is: the same word, the start or a longer form of it, a typing mistake.
EXACT, PART, TYPO = 1.0, 0.8, 0.6
# At least this share of what was asked must be found. Otherwise we say we could not find it.
ENOUGH = 0.55
# Words that say nothing about the subject.
SMALL_WORDS = frozenset("""
    a about all am an and any anyone are at be been being but by can could did do does doing dont for from
    get got had has have hello her here hi him his how i if im in into is it its just know like many may me
    might much my need now of on or our please put should so some somebody someone something tell than
    thanks that the their them then there these they thing things this those to too us use want wants was we
    were what whats when where which who whose why will with work works would you your""".split())


# What the shed lends. "How long can I keep a canopy?" is a question about time, so a word for a thing
# that no answer mentions is left out, instead of counting against every answer.
THINGS = frozenset(part for art, names in ALSO_CALLED.items() for part in [*art.split("-"), *names.split()]) | {
    "table", "microphone", "cone", "ladder", "weight", "sign", "stand"}


@dataclass(frozen=True)
class Answer:
    question: str
    answer: str
    link: str
    page: str
    who: tuple[str, ...]
    counts: dict[str, int]  # How much each word in the row counts.

    @property
    def length(self) -> int:
        return sum(self.counts.values())


def subject_words(text: str) -> list[str]:
    """The words that matter. "How do I give it back late" leaves "give", "back" and "late"."""
    return [word for word in words_in(text.replace("'s", "")) if word not in SMALL_WORDS]


@cache
def answers_for(role: str) -> tuple[Answer, ...]:
    """The rows this role may see: "visitor", "borrower" or "steward"."""
    with FILE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    return tuple(_to_answer(row) for row in rows if row["who"] == "everyone" or role in row["who"].split())


def _to_answer(row: dict[str, str]) -> Answer:
    counts: dict[str, int] = {}
    for text, worth in ((row["question"], QUESTION_COUNTS), (row["words"], EXTRA_COUNTS), (row["answer"], ANSWER_COUNTS)):
        for word in subject_words(text):
            counts[word] = counts.get(word, 0) + worth
    return Answer(row["question"], row["answer"], row["link"], row["page"], tuple(row["who"].split()), counts)


def how_alike(typed: str, word: str) -> float:
    """How well one typed word fits one word in a row, before typing mistakes are considered."""
    if typed == word:
        return EXACT
    starts = len(typed) >= 3 and word.startswith(typed)
    longer_form = len(word) >= 4 and typed.startswith(word)
    return PART if starts or longer_form else 0.0


def fits(typed: str, rows: Sequence[Answer]) -> tuple[list[float], bool]:
    """For each row, how much of the typed word it holds. Typos are only looked for when nothing else fits.

    The second value is False for a guess at a four-letter word: "play" is one letter from "plan".
    """
    names = [typed, *other_names(typed)]
    found = [max((how_alike(name, word) * count for name in names for word, count in row.counts.items()), default=0.0)
             for row in rows]
    allowed = mistakes_allowed(typed)
    if any(found) or not allowed:
        return found, True
    return [max((TYPO * count for word, count in row.counts.items() if edit_distance(typed, word) <= allowed),
                default=0.0) for row in rows], len(typed) > 4


def rank(question: str, rows: Sequence[Answer], enough: float = ENOUGH) -> list[tuple[float, Answer]]:
    """Every row that answers enough of the question, best first."""
    typed = list(dict.fromkeys(subject_words(question)))[:12]
    if not typed or not rows:
        return []
    usual = sum(row.length for row in rows) / len(rows)
    scores, covered, sure, asked = [0.0] * len(rows), [0.0] * len(rows), [False] * len(rows), 0.0
    for word in typed:
        found, is_sure = fits(word, rows)
        holding = sum(1 for amount in found if amount)
        if not holding and word.removesuffix("s") in THINGS:
            continue
        # Rare words are worth more. One that no row holds is worth the most, and counts against every row.
        rarity = math.log(1 + (len(rows) - holding + 0.5) / (holding + 0.5))
        asked += rarity
        for n, amount in enumerate(found):
            if amount:
                scores[n] += rarity * amount * (K + 1) / (amount + K * (1 - B + B * rows[n].length / usual))
                covered[n] += rarity
                sure[n] = sure[n] or is_sure
    good = [(score, row) for score, share, is_sure, row in zip(scores, covered, sure, rows, strict=True)
            if is_sure and share / asked >= enough]
    return sorted(good, key=lambda pair: pair[0], reverse=True)


def best_answers(question: str, role: str, most: int = 3) -> list[Answer]:
    """The best answer and two related ones, or an empty list when nothing fits well enough."""
    rows = answers_for(role)
    found = [row for _score, row in rank(question, rows)][:most]
    if found and len(found) < most:
        # Related answers are the ones closest to the best answer's own most important words.
        subject = sorted(found[0].counts, key=lambda word: -found[0].counts[word])[:12]
        found += [row for _score, row in rank(" ".join(subject), rows, enough=0) if row not in found][:most - len(found)]
    return found
