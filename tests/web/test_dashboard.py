"""Every number on the dashboards, checked against a query of its own, and who hears live updates."""
import html
import re

import pytest

from pegwell.live import Broadcaster

JSON = {"Accept": "application/json"}
OUT = """SELECT request_id, item_id, SUM(CASE kind WHEN 'out' THEN quantity WHEN 'in' THEN -quantity ELSE 0 END) AS still
         FROM movements WHERE request_id IS NOT NULL GROUP BY request_id, item_id HAVING still > 0"""
DAY = "2027-04-15"


def figure(page, name):
    part = page.split(f'data-figure="{name}"')[1].split("</p>")[0].split("</dd>")[0]
    return [int(n) for n in re.findall(r">\s*(\d+)\s*<", part if "data-number" in part else ">" + part.split(">", 1)[1] + "<")] \
        or [int(re.search(r">(\d+)", part).group(1))]


def tab(page, part):
    return int(re.search(rf'data-tab-for="{part}".*?data-number>(\d+)<', page, re.S).group(1))


def one(conn, sql, *values):
    return conn.execute(sql, values).fetchone()[0]


def check_every_number(page, conn):
    lines = conn.execute(OUT).fetchall()
    groups = {one(conn, "SELECT u.organization_id FROM requests r JOIN users u ON u.id = r.user_id WHERE r.id = ?", r["request_id"])
              for r in lines}
    late = one(conn, "SELECT COUNT(*) FROM requests WHERE status = 'out' AND return_date < ?", DAY)
    assert figure(page, "out") == [len(lines)]
    assert figure(page, "groups") == [len(groups)]
    assert figure(page, "units") == [sum(r["still"] for r in lines)]
    assert figure(page, "late") == [late]

    waiting = one(conn, "SELECT COUNT(*) FROM requests WHERE status = 'waiting'")
    joining = one(conn, "SELECT COUNT(*) FROM users WHERE membership = 'asked'")
    going = one(conn, "SELECT COUNT(*) FROM requests WHERE status = 'approved' AND ? BETWEEN pickup_date AND return_date", DAY)
    coming = one(conn, "SELECT COUNT(*) FROM requests WHERE status = 'out' AND return_date <= ?", DAY)
    assert [tab(page, p) for p in ("waiting", "going-out", "coming-back")] == [waiting + joining, going, coming]
    assert page.count('id="request-') == one(conn, "SELECT COUNT(*) FROM requests WHERE status IN ('waiting', 'out')") + going


def test_every_number_matches_a_separate_query(steward, conn, visitor):
    check_every_number(steward.get("/dashboard").text, conn)
    loan = one(conn, "SELECT id FROM requests WHERE status = 'approved' AND pickup_date <= ? LIMIT 1", DAY)
    form = re.search(rf'action="/desk/requests/{loan}/hand-out".*?</form>', steward.get("/dashboard").text, re.S).group(0)
    fields = dict(re.findall(r'name="(quantity-\d+|form_key)"[^>]*value="([^"]+)"', form))
    assert "handed out" in steward.post(f"/desk/requests/{loan}/hand-out", fields, headers=JSON).json["message"]
    page = steward.get("/dashboard").text
    check_every_number(page, conn)
    assert figure(page, "meter-out")[0] == 1


def test_where_everything_is_matches_the_board(steward):
    page, counts = steward.get("/dashboard").text, {"here": 0, "some": 0, "gone": 0}
    for label in re.findall(r'peg__link"[^>]*aria-label="([^"]+)"', steward.get(f"/board?day={DAY}").text):
        free, total = map(int, re.search(r"(\d+) of (\d+) free", label).groups())
        counts["here" if free == total else "some" if free else "gone"] += 1
    assert sum(counts.values()) == 24
    assert {name: figure(page, name)[0] for name in counts} == counts
    assert figure(page, "free") == [counts["here"] + counts["some"]]


def test_the_week_matches_the_dates_of_the_loans(steward, conn):
    page = html.unescape(steward.get("/dashboard").text)
    for day in range(16, 22):
        day = f"2027-04-{day}"
        found = re.search(rf'href="/dashboard\?day={day}".*?data-title="(\d+) loans? out.*?data-text="(\d+) pickups? and (\d+)', page, re.S)
        ahead = one(conn, "SELECT COUNT(*) FROM requests r JOIN request_lines i ON i.request_id = r.id WHERE r.status IN ('approved', 'out')"
                    " AND r.pickup_date <= ? AND r.return_date >= ?", day, day)
        pickups = one(conn, "SELECT COUNT(*) FROM requests WHERE status = 'approved' AND pickup_date = ?", day)
        returns = one(conn, "SELECT COUNT(*) FROM requests WHERE status IN ('approved', 'out') AND return_date = ?", day)
        assert tuple(map(int, found.groups())) == (ahead, pickups, returns), day


def test_a_borrowers_numbers_match_too(choir, conn):
    page = " ".join(choir.get("/dashboard").text.split())
    mine = conn.execute(f"""SELECT i.name, o.still, r.return_date FROM ({OUT}) o JOIN requests r ON r.id = o.request_id
        JOIN items i ON i.id = o.item_id JOIN users u ON u.id = r.user_id WHERE u.email = 'choir@pegwell.example'""").fetchall()
    have = page.split("What you have")[1].split("</section>")[0]
    assert mine and have.count("job--thing") == len(mine)
    for thing in mine:
        assert thing["name"].lower() in have.lower() and (thing["still"] == 1 or f"{thing['still']} " in have)


def test_borrow_again_matches_the_board(choir):
    page = choir.get("/dashboard").text.split("Borrow again")[1].split("</section>")[0]
    board = choir.get("/board?day=2027-04-17").text
    found = re.findall(r'data-slug="([\w-]+)".*?(\d+ free|All out)<', page, re.S)
    assert len(found) == 4
    for slug, words in found:
        free = int(re.search(rf'aria-label="[^"]*?(\d+) of \d+ free[^"]*" data-slug="{slug}"', board).group(1))
        assert words == (f"{free} free" if free else "All out"), slug


@pytest.mark.parametrize("word, name", [("tent", "Canopy"), ("chairs", "Folding chair"), ("speaker", "PA speaker")])
def test_the_landing_search(visitor, word, name):
    found = visitor.get("/api/find", query_string={"q": word}).json["found"]
    assert found["text"].startswith(name) and found["text"].endswith("on Saturday.") and "day=2027-04-17" in found["link"]
    assert visitor.get(found["link"]).status_code == 200
    assert visitor.get("/api/find?q=zzzz").json["found"] is None


def test_a_decline_needs_a_reason_and_tells_the_group(steward, conn):
    loan = one(conn, "SELECT id FROM requests WHERE status = 'waiting' LIMIT 1")
    assert steward.post(f"/desk/requests/{loan}/decline", {"reason": " "}, headers=JSON).json["error"]
    steward.post(f"/desk/requests/{loan}/decline", {"reason": "The shed is closed"})
    assert "The shed is closed" in one(conn, "SELECT text FROM notices ORDER BY id DESC LIMIT 1")


def test_live_updates_go_only_to_the_people_they_are_about():
    live = Broadcaster()
    heard = {}
    for name, hears in (("board", None), ("steward", {"steward"}), ("choir", {"person-2", "group-2"}), ("scouts", {"person-4", "group-4"})):
        stream = live.stream(lambda: False, hears)
        next(stream)
        heard[name] = stream
    live.broadcast([7], {"steward", "person-2", "group-2"})
    waiting = {name: listener.qsize() for name, listener in zip(heard, live._listeners)}
    assert waiting == {"board": 1, "steward": 1, "choir": 1, "scouts": 0}
    board, choir = next(heard["board"]), next(heard["choir"])
    assert "7" in board and '"items": []' in choir


def test_todays_work_stays_in_the_same_order(steward):
    """More history and more plans must not shuffle what the demo shows today."""
    page = steward.get("/dashboard").text
    work = page[page.index("data-work-list"):]
    people = re.findall(r'class="job__who">([^<]+)<', work)
    assert [p.split()[0] for p in people] == ["Jordan", "Eastside", "Oak", "Maple", "Eastside", "Scout", "Northgate", "Riverside", "Oak"]
