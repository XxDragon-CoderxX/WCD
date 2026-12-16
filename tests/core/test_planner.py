from datetime import date

from pegwell.core.planner import Event, pull_list


def needs(conn, today, **changes):
    event = Event(**{"kind": "meal", "people": 120, "outdoors": True, "food": True,
                     "pickup": date(2027, 4, 24), "back": date(2027, 4, 24), **changes})
    return {line["slug"]: line for line in pull_list(conn, event, today)}


def test_the_example_in_the_spec(conn, today):
    plan = needs(conn, today)
    assert {slug: plan[slug]["needed"] for slug in
            ("folding-table", "folding-chair", "accessible-table", "canopy", "canopy-weight")} == {
        "folding-table": 15, "folding-chair": 120, "accessible-table": 3, "canopy": 4,
        "canopy-weight": 16}
    assert plan["accessible-table"]["source"] == "ada-226"
    assert plan["canopy-weight"]["source"] == "uci-canopy"
    assert plan["folding-table"]["source"] is None


def test_shortfalls_are_named_with_a_fix(conn, today):
    table = needs(conn, today)["folding-table"]
    assert (table["short"], table["take"]) == (3, 12)
    assert "The pool owns 12" in table["fix"]


def test_indoors_needs_no_canopies(conn, today):
    assert "canopy" not in needs(conn, today, outdoors=False)


def test_percent_rounds_up(conn, today):
    assert needs(conn, today, people=21)["accessible-table"]["needed"] == 1
    assert needs(conn, today, people=41)["accessible-table"]["needed"] == 2
