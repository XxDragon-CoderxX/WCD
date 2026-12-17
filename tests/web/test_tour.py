"""The quick tour without scripts: the offer, the three stops, and the cookie that remembers."""
import re

OFFER = "data-tour-offer"


def links(page):
    card = re.search(r'data-tour="(.*?)</section>', page, re.S)[0]
    return re.sub("&amp;", "&", " ".join(re.findall(r'class="button[^"]*" href="([^"]+)"', card))).split()


def test_offered_once_and_only_where_people_arrive(visitor):
    for path in ("/", "/board"):
        assert OFFER in visitor.get(path).text
    for path in ("/plan", "/items/lantern", "/sign-in", "/help"):
        assert OFFER not in visitor.get(path).text
    assert visitor.post("/tour", {"next": "/board"}).location == "/board"
    assert OFFER not in visitor.get("/").text


def test_starting_counts_as_an_answer(choir):
    assert OFFER in choir.get("/dashboard").text
    start = re.search(r'href="([^"]+tour=1)"', choir.get("/dashboard").text)[1].replace("&amp;", "&")
    assert "1 of 3" in choir.get(start).text
    assert OFFER not in choir.get("/dashboard").text
    assert start.replace("&", "&amp;") in choir.get("/credits").text, "Take the tour stays in the footer"


def test_three_stops_for_everyone(visitor, choir, steward):
    last = {visitor: "Sign in, and your tray appears", choir: "Items you add wait here", steward: "Borrowers have a tray."}
    for person, words in last.items():
        page = person.get("/board?tour=1").text
        assert "1 of 3" in page and ">Back<" not in page
        page = person.get(links(page)[0]).text
        assert "2 of 3" in page and ">Back<" in page and ">Skip<" in page
        back, forward = links(page)
        assert "1 of 3" in person.get(back).text
        page = person.get(forward).text
        assert "3 of 3" in page and words in page and ">Finish<" in page


def test_odd_addresses_show_no_tour(visitor):
    for path in ("/board?tour=9", "/board?tour=x", "/credits?tour=1", "/board?tour=2"):
        answer = visitor.get(path)
        assert answer.status_code == 200 and 'data-tour="' not in answer.text
    assert visitor.post("/tour", {"next": "https://elsewhere.example/"}).location == "/"
