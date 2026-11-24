"""The tool an Agent hands a Mission's Plan over with, as Hermes calls it on the add-on."""

from __future__ import annotations

import json

import pytest
from conftest import load_addon, part
from test_mission_books import FakeBoard, raw, task
from test_provider import provider

addon = load_addon()
store_part = part("store")
MissionBooks = part("mission_books").MissionBooks

ACCEPTED = "The Plan is accepted and its Tasks are on the board. You will be told when they are done."


@pytest.fixture
def bakery(root):
    # Members that exist: a Member whose Agent is gone can be given no Task.
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True, exist_ok=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    store = store_part.BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    store.close()
    return workspace


@pytest.fixture
def board(monkeypatch) -> FakeBoard:
    """The task board, stood in for. `test_board.py` hands a Plan to the real one."""
    fake = FakeBoard()
    monkeypatch.setattr(addon, "_board", lambda: fake)
    return fake


def books(root):
    return MissionBooks(store_part.BrainStore(root / "joybot"))


def mission(root, bakery, lead="default") -> int:
    kept = books(root)
    try:
        return kept.open("Compare two cake-box suppliers and recommend one", bakery.id, lead, "").id
    finally:
        kept._store.close()


def read(root, mission_id):
    kept = books(root)
    try:
        return kept.get(mission_id), kept.tasks(mission_id)
    finally:
        kept._store.close()


def plan(who, **args) -> dict:
    return json.loads(who.handle_tool_call("mission_plan", args))


def test_every_agent_is_offered_the_tool_beside_the_brains_two(root, bakery):
    assert [tool["name"] for tool in provider(root, "frank").get_tool_schemas()] == [
        "brain_remember", "brain_search", "mission_plan", "roadmap", "publish_copy", "show_live",
        "plugin_start", "plugin_check", "plugin_install", "plugins_list", "plugin_use",
    ]


def test_the_lead_hands_over_a_plan_and_its_tasks_are_made(root, bakery, board):
    number = mission(root, bakery)

    answer = plan(provider(root, "default", session="lead-7"), mission=number, **raw())

    assert answer == {"ok": True, "message": ACCEPTED}
    [made] = board.created
    assert (made["mission_id"], made["lead"], made["lead_session"]) == (number, "default", "lead-7")
    kept, tasks = read(root, number)
    assert (kept.state, kept.lead_session, kept.reviewer) == ("working", "lead-7", "teta")
    assert [(t.title, t.agent, t.kind) for t in tasks] == [
        ("Find three suppliers", "frank", "task"), ("Compare the prices", "shema", "task"), ("Review", "teta", "review"),
    ]


def test_a_plan_that_breaks_a_rule_is_answered_with_the_reason_and_makes_nothing(root, bakery, board):
    number = mission(root, bakery)

    answer = plan(provider(root, "default"), mission=number, **raw(reviewer="shema"))

    assert answer == {
        "ok": False, "error": "shema has a Task in this Plan, so it cannot do the Review. Name a reviewer that has no Task.",
    }
    assert board.created == [] and read(root, number)[1] == []


def test_the_same_plan_handed_over_twice_makes_one_set_of_tasks(root, bakery, board):
    number, lead = mission(root, bakery), provider(root, "default")
    plan(lead, mission=number, **raw())

    assert plan(lead, mission=number, **raw()) == {"ok": True, "message": "This Mission already has its Plan."}
    assert len(board.created) == 1


def test_an_agent_that_is_not_the_lead_is_refused(root, bakery, board):
    number = mission(root, bakery, lead="frank")

    answer = plan(provider(root, "shema"), mission=number, **raw())

    assert answer == {"ok": False, "error": f"Only the Boss of Mission {number} hands over its Plan. You are not its Boss."}
    assert board.created == []


def test_a_helper_cannot_plan_a_mission(root, bakery, board):
    number = mission(root, bakery)

    answer = plan(provider(root, "default", context="subagent"), mission=number, **raw())

    assert answer["ok"] is False and "Helper" in answer["error"] and board.created == []


def test_a_model_that_writes_the_tasks_as_text_and_the_number_in_quotes_is_still_read(root, bakery, board):
    number = mission(root, bakery)
    written = raw()

    answer = plan(
        provider(root, "default"), mission=str(number), finish_line=written["finish_line"],
        tasks=json.dumps(written["tasks"]), reviewer="teta",
    )

    assert answer == {"ok": True, "message": ACCEPTED} and len(board.created[0]["ids"]) == 3


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"mission": "the bakery one"},
        {"mission": 1, "tasks": "[not json"},
        {"mission": 1, "tasks": 7, "finish_line": [], "reviewer": {}},
        {"mission": 1, "finish_line": "x", "tasks": [task(), None], "reviewer": "teta"},
    ],
)
def test_the_tool_answers_in_words_for_any_nonsense_and_makes_nothing(root, bakery, board, args):
    mission(root, bakery)

    answer = plan(provider(root, "default"), **args)

    assert answer["ok"] is False and answer["error"].endswith(".") and board.created == []


def test_without_the_task_board_no_plan_is_started_and_the_lead_is_told(root, bakery, monkeypatch):
    number = mission(root, bakery)
    monkeypatch.setattr(addon, "_board", lambda: None)

    answer = plan(provider(root, "default"), mission=number, **raw())

    assert answer == {
        "ok": False,
        "error": "The task board cannot be reached, so the Plan was not started and nothing was created. "
        "Tell the Owner. Do not do the Tasks yourself.",
    }
    assert read(root, number)[0].state == "planning"


def test_books_that_break_never_raise_into_the_leads_turn(root, bakery, board, monkeypatch):
    number, lead = mission(root, bakery), provider(root, "default")

    def broken(*_args, **_kwargs):
        raise RuntimeError("the store moved")

    monkeypatch.setattr(MissionBooks, "hand_over", broken)

    assert plan(lead, mission=number, **raw()) == {"ok": False, "error": "The Brain could not be reached."}
    assert board.created == []
    assert store_part.last_problem(root / "joybot")["operation"] == "mission_plan"


def test_a_lead_that_names_itself_by_its_name_and_not_its_id_does_not_lose_a_try(root, bakery, board):
    """Seen on the real app: the Chief of Staff named itself "stella" as reviewer, where its id is `default`."""
    number = mission(root, bakery)

    answer = plan(provider(root, "default"), mission=number, **raw(reviewer="stella"))

    assert answer == {"ok": True, "message": ACCEPTED}
    kept, tasks = read(root, number)
    assert (kept.reviewer, kept.plan_refusals) == ("default", 0) and tasks[-1].agent == "default"


def test_names_that_cannot_be_read_never_stop_a_plan_given_by_id(root, bakery, board, monkeypatch):
    number = mission(root, bakery)

    def broken(*_args, **_kwargs):
        raise OSError("an Agent's record could not be read")

    monkeypatch.setattr(part("staff").Staff, "all", broken)

    assert plan(provider(root, "default"), mission=number, **raw()) == {"ok": True, "message": ACCEPTED}
