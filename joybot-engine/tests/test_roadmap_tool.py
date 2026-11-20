"""The Roadmap tool, as Hermes calls it on the add-on for one Agent."""

from __future__ import annotations

import json

import pytest
from conftest import part
from test_provider import provider

store_part = part("store")
Roadmap = part("roadmap").Roadmap


@pytest.fixture
def places(root):
    """Bakery: frank and shema are Members. Lending: teta is a Member."""
    store = store_part.BrainStore(root / "joybot")
    bakery = store.create_workspace("Bakery")
    lending = store.create_workspace("Lending")
    store.set_members(bakery.id, ["frank", "shema"])
    store.set_members(lending.id, ["teta"])
    store.close()
    return bakery, lending


def use(who, **args) -> dict:
    return json.loads(who.handle_tool_call("roadmap", args))


def cards(root, workspace_id):
    store = store_part.BrainStore(root / "joybot")
    try:
        return Roadmap(store).cards(workspace_id)
    finally:
        store.close()


def test_every_agent_is_offered_the_roadmap_tool(root, places):
    assert "roadmap" in [tool["name"] for tool in provider(root, "frank").get_tool_schemas()]


def test_an_agent_adds_a_card_lists_it_and_moves_it(root, places):
    frank = provider(root, "frank")
    added = use(frank, action="add", title="Order form", area="site", priority="must")
    assert added["ok"] is True
    assert added["card"]["on_it"] == "frank" and added["card"]["workspace"] == "Bakery"

    moved = use(frank, action="move", card=str(added["card"]["card"]), column="progress")
    assert moved["card"]["column"] == "progress"
    assert [c["title"] for c in use(frank, action="list")["cards"]] == ["Order form"]


def test_an_agent_cannot_move_a_card_it_is_not_on(root, places):
    added = use(provider(root, "frank"), action="add", title="Order form")
    answer = use(provider(root, "shema"), action="move", card=added["card"]["card"], column="done")
    assert answer["ok"] is False and "not on that card" in answer["error"]
    assert cards(root, places[0].id)[0].column == "idea"


def test_one_workspaces_cards_are_not_seen_from_another(root, places):
    use(provider(root, "teta"), action="add", title="Loan form")
    frank = provider(root, "frank")
    assert use(frank, action="list")["cards"] == []
    lent = cards(root, places[1].id)[0]
    answer = use(frank, action="change", card=lent.id, title="Mine now")
    assert answer["ok"] is False and cards(root, places[1].id)[0].title == "Loan form"


def test_the_chief_of_staff_moves_any_card(root, places):
    added = use(provider(root, "frank"), action="add", title="Order form", column="testing")
    answer = use(provider(root, "default"), action="move", card=added["card"]["card"], column="done")
    assert answer["card"]["column"] == "done" and answer["card"]["on_it"] == "frank"


@pytest.mark.parametrize(
    "args",
    [{"action": "fly"}, {"action": "add"}, {"action": "move", "card": 1, "title": "x"},
     {"action": "move", "column": "done"}, {"action": "add", "title": "x", "column": "doing"}],
)
def test_a_call_that_cannot_be_done_is_answered_in_words(root, places, args):
    answer = use(provider(root, "frank"), **args)
    assert answer["ok"] is False and answer["error"]
