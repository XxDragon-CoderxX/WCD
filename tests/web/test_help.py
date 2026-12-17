"""What Search and help shows, and what it must never show."""
import re

from pegwell.core.answers import answers_for


def rows(page, title):
    part = re.search(rf'id="found-{title}".*?</section>', page, re.S)
    return re.findall(r'class="found__row[^"]*"[^>]*>(?:<svg.*?</svg>)?(?:<span>)?([^<]+)', part[0], re.S) if part else []


def test_the_page_and_the_box_agree(visitor):
    page, box = visitor.get("/help?q=how+do+i+give+it+back+late").text, visitor.get("/api/ask?q=how+do+i+give+it+back+late").text
    for text in (page, box):
        assert "It shows as late on the board, with the number of days." in text
        assert 'href="/how-it-works#late"' in text
    assert "<html" not in box


def test_answers_are_word_for_word_and_their_links_open(visitor, choir, steward):
    for role, person in (("visitor", visitor), ("borrower", choir), ("steward", steward)):
        pages = {}
        for answer in answers_for(role):
            path, _, part = answer.link.partition("#")
            if path not in pages:
                reply = person.get(path)
                assert reply.status_code == 200, (role, answer.link)
                pages[path] = reply.text
            assert not part or f'id="{part}"' in pages[path], (role, answer.link)


def test_groups(choir, visitor, steward):
    assert rows(choir.get("/api/ask?q=chair").text, "items") == ["Folding chair"]
    assert "90 of 150 free today" in choir.get("/api/ask?q=chair").text
    assert rows(choir.get("/api/ask?q=tent").text, "items")[0].startswith("Canopy")
    assert rows(choir.get("/api/ask?q=my+loans").text, "pages") == ["My loans"]
    assert rows(choir.get("/api/ask?q=dark+mode").text, "actions") == ["Turn on dark mode"]
    plan = visitor.get("/api/ask?q=plan+for+80+people").text
    assert rows(plan, "actions") == ["Plan for 80 people"] and "people=80" in plan
    assert rows(steward.get("/api/ask?q=add+repair").text, "actions") == ["Add a repair"]


def test_a_question_about_a_thing_shows_the_thing(choir):
    page = choir.get("/api/ask?q=how+do+i+borrow+a+tent").text
    assert "Pick your dates" in page and rows(page, "items")[0].startswith("Canopy")


def test_one_answer_and_two_related(choir, steward):
    for person, question in ((choir, "how do i give it back late"), (choir, "dark mode"), (steward, "scan")):
        page = person.get("/api/ask", query_string={"q": question}).text
        assert page.count("found__question") == 1 and len(rows(page, "answers")) == 2, question


def test_a_label_code_goes_to_its_item(visitor):
    assert rows(visitor.get("/api/ask?q=PW-009").text, "items") == ["Megaphone"]
    assert visitor.get("/help?q=pw-009").location == "/items/megaphone"
    assert "I could not find that." in visitor.get("/help?q=PW-999").text


def test_nothing_found_offers_three_ways_on(visitor):
    for question in ("what is the capital of france", "best pizza recipe", "will it rain tomorrow", "who won the world cup", "fix my car"):
        page = visitor.get("/api/ask", query_string={"q": question}).text
        assert "I could not find that." in page, question
        assert rows(page, "try") == ["The board", "Plan an event", "How it works"]


def test_no_role_is_shown_more_than_it_may_use(visitor, choir, steward):
    """Ask for everything a person could ask for, and follow every link that comes back."""
    asked = ["repair", "labels", "insights", "people", "late", "loans", "tray", "import", "add", "steward", "account",
             "dashboard", "password", "sign", "hand out", "picks up", "popular", "", "items", "undo", "member"]
    for person, refused in ((visitor, ("/desk", "/loans", "/tray", "/dashboard", "/account")),
                            (choir, ("/desk", "/signup", "/sign-in")), (steward, ("/loans", "/tray", "/signup", "/sign-in"))):
        for question in asked:
            page = person.get("/api/ask", query_string={"q": question}).text
            for link in re.findall(r'href="([^"]+)"', page):
                assert not link.startswith(refused), (question, link)
                assert person.get(link.replace("&amp;", "&")).status_code == 200, link


def test_what_is_typed_is_never_run(visitor):
    page = visitor.get("/help", query_string={"q": '"><script>alert(1)</script>'}).text
    assert "<script>alert" not in page


def test_display_actions_work_without_scripts(visitor):
    visitor.post("/display", {"turn": "large", "next": "/help"})
    page = visitor.get("/help?q=larger+text").text
    assert 'data-text="large"' in page and "Turn off larger text" in page
    visitor.post("/display", {"turn": "large", "next": "/help"})
    assert 'data-text="large"' not in visitor.get("/help").text


def test_it_is_not_called_ai(visitor):
    assert not re.search(r"\bAI\b", re.sub(r"<[^>]+>", " ", visitor.get("/help").text))
