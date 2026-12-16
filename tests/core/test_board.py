"""What each peg says, and who is allowed to see names."""
from datetime import timedelta

from pegwell import db
from pegwell.core import board


def pegs(conn, today, show_names):
    names = {i["id"]: i["slug"] for i in db.rows(conn, "active_items")}
    return {names[i]: days for i, days in board.board_data(conn, today, show_names).items()}


def test_todays_demo_board(demo, today):
    now = {slug: days[0] for slug, days in pegs(demo, today, True).items()}
    states = [p["state"] for p in now.values()]
    assert [s for s, p in now.items() if p["state"] == "out"] == ["pa-speaker", "projector", "hand-truck"]
    assert states.count("late") == 1 and states.count("repair") == 1
    assert now["megaphone"]["tag"] == ["Scout Troop 12", "2 days late"]
    assert now["hand-truck"]["tag"] == ["Oak Hill Band Boosters", "back Saturday"]


def test_visitors_never_see_names(demo, today):
    groups = [u["organization"] for u in db.rows(demo, "all_users")]
    text = str(board.board_data(demo, today, show_names=False))
    assert not [g for g in groups if g in text]
    assert pegs(demo, today, False)["hand-truck"][0]["tag"] == ["Out", "back Saturday"]


def test_label_is_a_full_sentence(demo, today):
    label = pegs(demo, today, False)["folding-chair"][0]["label"]
    assert label == "Folding chair, 90 of 150 free on Thursday, April 15."


def test_the_ruler_shows_change_on_most_days(demo, today):
    days = list(zip(*[[d["state"] for d in peg] for peg in pegs(demo, today, False).values()]))
    changed = sum(1 for before, after in zip(days, days[1:]) if before != after)
    assert changed >= 8


def test_a_late_item_is_expected_back_tomorrow(demo, today):
    assert today + timedelta(days=1) == board.ruler_days(today)[1]
    assert pegs(demo, today, True)["megaphone"][1]["state"] == "in"
