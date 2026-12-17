"""Every word shown on the site must be in tests/known_words.txt, which a person has read.

When this fails, check the words it lists. Fix the mistakes, and add the rest to that file.
"""
import html
import re
from pathlib import Path

from tests.web.test_pages import PUBLIC, crawl

WORDS = Path(__file__).parent.parent / "known_words.txt"


def words_shown(browsers):
    found = set()
    for browser, start in browsers:
        for answer in crawl(browser, start).values():
            if answer.mimetype != "text/html":
                continue
            text = re.sub(r"<(script|noscript)\b.*?</\1>", " ", answer.text, flags=re.S)
            labels = " ".join(re.findall(r'(?:aria-label|alt|content|aria-valuetext)="([^"]*)"', text))
            text = re.sub(r"\S+@\S+|\S+\.(?:gov|edu|htm|pdf)\S*", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)) + " " + labels)
            found |= {w.lower().strip("'’") for w in re.findall(r"[A-Za-z][A-Za-z'’]+", text)}
    return found


def test_spelling(visitor, choir, steward):
    known = set(WORDS.read_text().split())
    shown = words_shown([(visitor, PUBLIC), (choir, ["/dashboard"]), (steward, ["/dashboard"])])
    assert sorted(shown - known) == []
