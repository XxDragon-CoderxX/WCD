"""Reads the site's own pages and cuts them into short pieces, so a question can be answered from them.

The pieces are ranked by answers.py in the same way as the written answers, and shown word for word.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

from .answers import Answer, subject_words

PIECES = ("p", "li", "tr")
LEFT_OUT = ("script", "style", "svg", "form", "nav", "noscript")
TEXT_COUNTS, HEADING_COUNTS = 3, 2


class PageReader(HTMLParser):
    """Collects (heading, the id to link to, text) for every paragraph, list entry and table row in <main>."""

    def __init__(self) -> None:
        super().__init__()
        self.pieces: list[tuple[str, str, str]] = []
        self._in_main, self._skipping = False, 0
        self._heading, self._anchor, self._part = "", "", ""
        self._words: list[str] = []
        self._in_heading = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "main":
            self._in_main = True
        if tag in LEFT_OUT:
            self._skipping += 1
        if tag in PIECES:
            self._finish()
        if dict(attrs).get("id") and tag not in ("main", *LEFT_OUT):
            self._anchor = dict(attrs)["id"] or ""
        if tag in ("h1", "h2", "h3"):
            self._finish()
            self._in_heading, self._heading = True, ""
        if tag in ("td", "a", "strong"):
            self._words.append(" ")
        if tag == "td":
            self._words.append("— ")

    def handle_endtag(self, tag: str) -> None:
        if tag in LEFT_OUT:
            self._skipping -= 1
        if tag in PIECES:
            self._finish()
        if tag in ("h1", "h2", "h3"):
            self._in_heading = False
        if tag == "main":
            self._in_main = False

    def handle_data(self, data: str) -> None:
        if not self._in_main or self._skipping:
            return
        if self._in_heading:
            self._heading += data
        else:
            self._words.append(data)

    def _finish(self) -> None:
        text = " ".join("".join(self._words).split()).replace(" — ", ", ").replace(" .", ".").replace(" ,", ",")
        self._words = []
        if len(text.split()) >= 3 and self._heading.strip():
            self.pieces.append((" ".join(self._heading.split()), self._anchor, text))


def read_page(html: str, path: str, name: str) -> list[Answer]:
    reader = PageReader()
    reader.feed(html)
    return [_to_answer(heading, f"{path}#{anchor}" if anchor else path, name, text)
            for heading, anchor, text in reader.pieces]


def _to_answer(heading: str, link: str, name: str, text: str) -> Answer:
    counts: dict[str, int] = {}
    text = re.sub(r" Used on [^.]*\.$", "", text)
    for part, worth in ((text, TEXT_COUNTS), (heading, HEADING_COUNTS)):
        for word in subject_words(one_number(part)):
            counts[word] = counts.get(word, 0) + worth
    return Answer(heading, text, link, name, ("everyone",), counts)


def one_number(text: str) -> str:
    """ "757,500" becomes "757500", so it is found however it is typed."""
    return re.sub(r"(?<=\d),(?=\d{3})", "", text)
