"""Saved prompts: a Workspace's, the Owner's alone, at most 50, a name and the words."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import part
from test_mission_api import load_api, serve
from test_provider import provider

store_part = part("store")
prompts_part = part("prompts")
Prompts = prompts_part.Prompts

BAKERY, LENDING = 1, 2


@pytest.fixture
def store(root):
    opened = store_part.BrainStore(root / "joybot")
    bakery = opened.create_workspace("Bakery")
    lending = opened.create_workspace("Lending")
    opened.set_members(bakery.id, ["frank"])
    opened.set_members(lending.id, ["teta"])
    yield opened
    opened.close()


@pytest.fixture
def shelf(store):
    return Prompts(store)


# ── the module ───────────────────────────────────────────────────────────────


def test_a_saved_prompt_keeps_its_name_and_its_words_as_given(shelf):
    words = "  Write the weekly order\n\n  for the bakery, one line each.  "
    saved = shelf.save(BAKERY, "  Weekly order ", words)
    assert (saved.name, saved.words, saved.workspace_id) == ("Weekly order", words.strip(), BAKERY)
    assert shelf.prompts(BAKERY) == [saved]


def test_the_newest_prompt_comes_first(shelf):
    shelf.save(BAKERY, "First", "one")
    shelf.save(BAKERY, "Second", "two")
    shelf.save(BAKERY, "Third", "three")
    assert [p.name for p in shelf.prompts(BAKERY)] == ["Third", "Second", "First"]


def test_a_workspaces_prompts_are_not_seen_in_another(shelf):
    shelf.save(BAKERY, "Weekly order", "one")
    shelf.save(LENDING, "Loan check", "two")
    assert [p.name for p in shelf.prompts(BAKERY)] == ["Weekly order"]
    assert [p.name for p in shelf.prompts(LENDING)] == ["Loan check"]


def test_the_fifty_first_prompt_is_refused_in_words_and_nothing_is_kept(shelf):
    for number in range(50):
        shelf.save(BAKERY, f"Prompt {number}", f"words {number}")
    with pytest.raises(ValueError, match="50"):
        shelf.save(BAKERY, "One too many", "words")
    assert len(shelf.prompts(BAKERY)) == 50
    assert "One too many" not in [p.name for p in shelf.prompts(BAKERY)]


def test_the_limit_is_for_each_workspace(shelf):
    for number in range(50):
        shelf.save(BAKERY, f"Prompt {number}", "words")
    assert shelf.save(LENDING, "Loan check", "words").workspace_id == LENDING


def test_a_deleted_prompt_makes_room(shelf):
    for number in range(50):
        shelf.save(BAKERY, f"Prompt {number}", "words")
    shelf.delete(shelf.prompts(BAKERY)[0].id)
    assert shelf.save(BAKERY, "Fits now", "words").name == "Fits now"


@pytest.mark.parametrize("name", ["", "   ", "\n\t", "x" * 81])
def test_a_prompt_needs_a_name_of_sensible_length(shelf, name):
    with pytest.raises(ValueError):
        shelf.save(BAKERY, name, "words")
    assert shelf.prompts(BAKERY) == []


@pytest.mark.parametrize("words", ["", "   ", "\n\n", "x" * 8001])
def test_a_prompt_needs_words_of_sensible_length(shelf, words):
    with pytest.raises(ValueError):
        shelf.save(BAKERY, "Name", words)
    assert shelf.prompts(BAKERY) == []


@pytest.mark.parametrize("bad", [None, 5, ["a"], {"a": 1}])
def test_a_name_or_words_that_are_not_text_are_refused(shelf, bad):
    with pytest.raises(ValueError):
        shelf.save(BAKERY, bad, "words")
    with pytest.raises(ValueError):
        shelf.save(BAKERY, "Name", bad)


def test_a_prompt_cannot_be_saved_for_a_workspace_that_does_not_exist(shelf):
    with pytest.raises(LookupError):
        shelf.save(99, "Name", "words")


def test_renaming_changes_the_name_and_keeps_the_words(shelf):
    saved = shelf.save(BAKERY, "Weekly order", "the words")
    renamed = shelf.rename(saved.id, "  Order  ")
    assert (renamed.name, renamed.words, renamed.workspace_id) == ("Order", "the words", BAKERY)
    assert shelf.prompts(BAKERY) == [renamed]


@pytest.mark.parametrize("name", ["", "  ", "x" * 81, None])
def test_a_rename_to_nothing_is_refused_and_the_name_stays(shelf, name):
    saved = shelf.save(BAKERY, "Weekly order", "the words")
    with pytest.raises(ValueError):
        shelf.rename(saved.id, name)
    assert shelf.prompts(BAKERY)[0].name == "Weekly order"


def test_renaming_or_deleting_a_prompt_that_is_not_there_says_so(shelf):
    with pytest.raises(LookupError):
        shelf.rename(77, "Name")
    with pytest.raises(LookupError):
        shelf.delete(77)


def test_prompts_survive_closing_and_opening_the_store(root, store, shelf):
    shelf.save(BAKERY, "Weekly order", "the words")
    store.close()
    reopened = store_part.BrainStore(root / "joybot")
    try:
        assert [p.name for p in Prompts(reopened).prompts(BAKERY)] == ["Weekly order"]
    finally:
        reopened.close()


def test_no_tool_of_an_agent_reaches_the_prompts(root, store, shelf):
    shelf.save(BAKERY, "Weekly order", "the words")
    for who in ("frank", "teta"):
        tools = provider(root, who).get_tool_schemas()
        for tool in tools:
            assert "prompt" not in tool["name"].lower()
            assert "prompt" not in json.dumps(tool.get("parameters", {})).lower()


# ── the Owner's doors ────────────────────────────────────────────────────────


@pytest.fixture
def client(root: Path, monkeypatch, store):
    monkeypatch.setenv("HERMES_HOME", str(root))
    store.close()  # the doors open the store themselves
    with serve(load_api("prompts_api_under_test")) as started:
        yield started


def test_the_owner_saves_lists_renames_and_deletes_a_prompt(client):
    made = client.post("/prompts/1", json={"name": "Weekly order", "words": "Write the order."})
    assert made.status_code == 200
    prompt = made.json()["prompt"]
    assert (prompt["name"], prompt["words"], prompt["workspace_id"]) == ("Weekly order", "Write the order.", 1)

    assert [p["name"] for p in client.get("/prompts/1").json()["prompts"]] == ["Weekly order"]

    renamed = client.patch(f"/prompts/item/{prompt['id']}", json={"name": "Order"})
    assert renamed.status_code == 200 and renamed.json()["prompt"]["name"] == "Order"
    assert renamed.json()["prompt"]["words"] == "Write the order."

    assert client.delete(f"/prompts/item/{prompt['id']}").json() == {"ok": True}
    assert client.get("/prompts/1").json() == {"prompts": []}


def test_a_workspace_with_no_prompts_has_none(client):
    answer = client.get("/prompts/1")
    assert answer.status_code == 200 and answer.json() == {"prompts": []}


def test_the_doors_keep_each_workspaces_prompts_apart(client):
    client.post("/prompts/1", json={"name": "Weekly order", "words": "one"})
    client.post("/prompts/2", json={"name": "Loan check", "words": "two"})
    assert [p["name"] for p in client.get("/prompts/1").json()["prompts"]] == ["Weekly order"]
    assert [p["name"] for p in client.get("/prompts/2").json()["prompts"]] == ["Loan check"]


def test_the_fifty_first_is_refused_at_the_door_with_words(client):
    for number in range(50):
        assert client.post("/prompts/1", json={"name": f"P{number}", "words": "w"}).status_code == 200
    answer = client.post("/prompts/1", json={"name": "Too many", "words": "w"})
    assert answer.status_code == 422 and "50" in answer.json()["detail"]
    assert len(client.get("/prompts/1").json()["prompts"]) == 50


@pytest.mark.parametrize(
    ("method", "path", "body", "status"),
    [
        ("get", "/prompts/9", None, 404),
        ("post", "/prompts/9", {"name": "x", "words": "y"}, 404),
        ("post", "/prompts/1", {"name": "", "words": "y"}, 422),
        ("post", "/prompts/1", {"name": "x", "words": ""}, 422),
        ("post", "/prompts/1", {"name": "x"}, 422),
        ("post", "/prompts/1", {"words": "y"}, 422),
        ("post", "/prompts/1", {"name": "x", "words": "y", "workspace_id": 2}, 422),
        ("post", "/prompts/1", {"name": {"a": 1}, "words": "y"}, 422),
        ("patch", "/prompts/item/77", {"name": "x"}, 404),
        ("patch", "/prompts/item/1", {}, 422),
        ("patch", "/prompts/item/1", {"name": ""}, 422),
        ("patch", "/prompts/item/1", {"words": "changed"}, 422),
        ("delete", "/prompts/item/77", None, 404),
    ],
)
def test_what_cannot_be_done_is_refused_in_words(client, method, path, body, status):
    client.post("/prompts/1", json={"name": "Prompt one", "words": "the words"})
    answer = getattr(client, method)(path, **({"json": body} if body is not None else {}))
    assert answer.status_code == status and answer.json()["detail"]
    assert client.get("/prompts/1").json()["prompts"][0]["words"] == "the words"
