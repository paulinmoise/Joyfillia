"""The Mission web API the screens read, against a real store and a real (temporary) task board.

Covers the plan's Review Focus 2 (the app or the engine closing in the middle of a Mission),
3 (a Budget reached during a Mission), 4 (stopping a Mission) and 7 (what a Task hands back).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_board import MADE_UP_KEY, finish, run_dies, start, task

store_part = part("store")
books_part = part("books")
budget = part("budget")
guard = part("guard")
board = part("board")
MissionBooks = part("mission_books").MissionBooks

SENTENCE = "Compare two cake-box suppliers and recommend one"
TODAY_FROM = "2000-01-01T00:00:00Z"
PLAN = {
    "finish_line": "A one-page recommendation with sources.",
    "tasks": [task(), task("Compare the prices", "shema", after=[1])],
    "reviewer": "teta",
}


def load_api(name: str = "mission_api_under_test"):
    """The web API file, imported by itself the way Hermes imports it when the engine starts."""
    spec = importlib.util.spec_from_file_location(name, ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def serve(api) -> TestClient:
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    client = TestClient(app)
    client.base_url = str(client.base_url) + "/api/plugins/joybot"
    return client


@pytest.fixture
def home(root: Path, monkeypatch) -> Path:
    """An empty data folder with three hired Agents, a Workspace they are Members of, and its own board."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", "HERMES_KANBAN_TASK",
                 "HERMES_KANBAN_ATTACHMENTS_ROOT", "HERMES_KANBAN_WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    store = store_part.BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    store.close()
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_STOPPED", set())
    monkeypatch.setattr(guard, "_home", lambda: root / "profiles" / "frank")
    return root


@pytest.fixture
def client(home):
    with serve(load_api()) as started:
        yield started


@pytest.fixture
def kb(home):
    from hermes_cli import kanban_db

    return kanban_db


@pytest.fixture
def conn(home, kb):
    from hermes_cli.kanban_db_connect import connect

    opened = connect(board=kb.create_board("joyfillia")["slug"])
    yield opened
    opened.close()


def in_store(home: Path, work):
    store = store_part.BrainStore(home / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def stated(client, **changed) -> dict:
    answer = client.post("/missions", json={"sentence": SENTENCE, "workspace_id": 1, **changed})
    assert answer.status_code == 200, answer.text
    return answer.json()


def planned(client, home, plan=None) -> list[str]:
    """Mission 1, stated by the Owner and planned by its Boss. The ids of its Tasks on the board, the Review last."""
    number = stated(client)["mission"]["id"]

    def hand_over(store):
        kept = MissionBooks(store)
        answer = kept.hand_over(number, plan or PLAN, agent="default", session="lead-1", board=board)
        assert answer.ok, answer.words
        return [one.board_id for one in kept.tasks(number)]

    return in_store(home, hand_over)


def shown(client, number: int = 1) -> dict:
    answer = client.get(f"/missions/{number}")
    assert answer.status_code == 200, answer.text
    return answer.json()


def statuses(view: dict) -> list[str | None]:
    return [one["state"] and one["state"]["status"] for one in [*view["tasks"], view["review"]]]


def spend(home: Path, call_id: str, cost: float, *, agent="frank", task_id="") -> None:
    in_store(home, lambda store: books_part.Books(store).record_spend(
        call_id=call_id, agent=agent, kind="turn", model="m", provider="p", tokens={}, cost_usd=cost, task=task_id,
    ))


# ── the Owner states a Mission ───────────────────────────────────────────────


def readers_and_members(client) -> tuple[list[str], list[str]]:
    bakery = client.get("/summary", params={"today_from": TODAY_FROM}).json()["workspaces"][0]

    return bakery["reader_ids"], bakery["member_ids"]


def test_a_lead_from_outside_the_workspace_becomes_a_reader_of_it(client):
    # The Chief of Staff led and reviewed Missions of a Workspace whose Memories it could not see,
    # and called a right result wrong (the real app, 17 November 2026).
    assert client.post("/missions", json={"sentence": "", "workspace_id": 1}).status_code == 422
    assert readers_and_members(client) == ([], ["frank", "shema", "teta"])       # a Mission that was not opened changes nothing

    assert client.post("/missions", json={"sentence": SENTENCE, "workspace_id": 1}).status_code == 200

    assert readers_and_members(client) == (["default"], ["frank", "shema", "teta"])


def test_a_lead_that_is_a_member_stays_a_member_and_a_reader_is_not_added_twice(client):
    client.post("/missions", json={"sentence": SENTENCE, "workspace_id": 1, "lead": "frank"})
    assert readers_and_members(client) == ([], ["frank", "shema", "teta"])

    client.post("/missions", json={"sentence": SENTENCE, "workspace_id": 1})
    client.post("/missions", json={"sentence": SENTENCE, "workspace_id": 1})

    assert readers_and_members(client) == (["default"], ["frank", "shema", "teta"])


def test_stating_a_mission_opens_it_and_gives_the_brief_for_its_lead(client):
    body = stated(client, model="strong/model")

    mission = body["mission"]
    assert (mission["id"], mission["sentence"], mission["workspace_id"], mission["lead"]) == (1, SENTENCE, 1, "default")
    assert (mission["state"], mission["model"], mission["plan_refusal"], mission["plan_refusals"]) == (
        "planning", "strong/model", "", 0,
    )
    assert mission["started_at"].endswith("Z") and mission["ended_at"] is None
    brief = body["brief"]
    assert "Mission 1" in brief and f'"{SENTENCE}"' in brief and "Members of Bakery" in brief
    assert "- frank: Frank\n- shema: Shema\n- teta: Teta" in brief
    assert brief.rstrip().endswith("Answer by calling mission_plan.")
    assert "Hermes" not in brief


def test_the_brief_names_each_member_as_the_owner_named_it(client, home):
    import hermes_yaml as yaml

    own = {"name": "셀린 / Celine", "role": "Researcher", "mascot": "teta"}
    (home / "profiles" / "frank" / "profile.yaml").write_text(
        yaml.safe_dump({"ui_meta": {"joybot": own}}, allow_unicode=True), encoding="utf-8"
    )

    assert "- frank: 셀린 / Celine, Researcher\n" in stated(client)["brief"]


def test_the_owner_may_pick_another_lead_and_the_layout_for_a_weak_model(client):
    body = stated(client, lead="frank", plan_as_text=True)

    assert body["mission"]["lead"] == "frank"
    assert "MISSION FINISH LINE:" in body["brief"] and "mission_plan" not in body["brief"]


@pytest.mark.parametrize(
    ("asked", "status", "said"),
    [
        ({"sentence": "", "workspace_id": 1}, 422, "A Mission is stated in 1 to 2,000 characters."),
        ({"sentence": "x" * 2001, "workspace_id": 1}, 422, "A Mission is stated in 1 to 2,000 characters."),
        ({"workspace_id": 1}, 422, "A Mission is stated in 1 to 2,000 characters."),
        ({"sentence": "Do it", "workspace_id": 99}, 404, "There is no Workspace 99."),
        ({"sentence": "Do it"}, 422, "A Mission belongs to a Workspace."),
        ({"sentence": "Do it", "workspace_id": "Bakery"}, 422, "A Mission belongs to a Workspace."),
        ({"sentence": "Do it", "workspace_id": 1, "lead": "nobody"}, 422, "There is no Agent nobody to be its Boss."),
        ({"sentence": "Do it", "workspace_id": 1, "lead": 7}, 422, "There is no Agent 7 to be its Boss."),
        ({"sentence": "Do it", "workspace_id": 1, "model": "a\nb"}, 422, "A model is named in one line of at most 200 characters."),
        ({"sentence": "Do it", "workspace_id": 1, "plan_as_text": "yes"}, 422, "The Plan is asked for as text or it is not."),
    ],
)
def test_a_mission_that_cannot_be_stated_is_refused_in_words_and_nothing_is_opened(client, asked, status, said):
    answer = client.post("/missions", json=asked)

    assert (answer.status_code, answer.json()["detail"]) == (status, said)
    assert client.get("/missions", params={"today_from": TODAY_FROM}).json()["missions"] == []


def test_a_workspace_with_nobody_to_do_the_work_takes_no_mission(client, home):
    in_store(home, lambda store: store.set_members(store.create_workspace("Lending").id, []))
    in_store(home, lambda store: store.set_members(store.create_workspace("Farm").id, ["frank"]))

    empty = client.post("/missions", json={"sentence": "Do it", "workspace_id": 2})
    alone = client.post("/missions", json={"sentence": "Do it", "workspace_id": 3, "lead": "frank"})

    said = "A Mission needs its Boss and at least one other Agent. Add a Member to {} on the Brain screen first."
    assert (empty.status_code, empty.json()["detail"]) == (422, said.format("Lending"))
    assert (alone.status_code, alone.json()["detail"]) == (422, said.format("Farm"))
    assert stated(client, workspace_id=3)["mission"]["workspace_id"] == 3       # the Chief of Staff leads, frank works


# ── one Mission, as its page shows it ────────────────────────────────────────


def test_a_mission_that_is_being_planned_shows_no_tasks_and_what_the_lead_was_told(client, home):
    stated(client)
    in_store(home, lambda store: MissionBooks(store).hand_over(
        1, {**PLAN, "reviewer": "shema"}, agent="default", session="lead-1", board=board,
    ))

    view = shown(client)

    assert (view["mission"]["state"], view["tasks"], view["review"], view["verdict"], view["waiting_reason"]) == (
        "planning", [], None, None, None,
    )
    assert view["mission"]["plan_refusal"] == (
        "shema has a Task in this Plan, so it cannot do the Review. Name a reviewer that has no Task."
    )
    assert view["board"] is True


def test_a_planned_mission_shows_its_plan_and_each_task_with_its_state(client, home, kb, conn):
    ids = planned(client, home)
    start(kb, conn, ids[0])

    view = shown(client)

    assert (view["mission"]["state"], view["mission"]["finish_line"], view["mission"]["reviewer"]) == (
        "working", "A one-page recommendation with sources.", "teta",
    )
    first, second = view["tasks"]
    assert (first["position"], first["title"], first["agent"], first["kind"], first["after"]) == (
        1, "Find three suppliers", "frank", "task", [],
    )
    assert (first["what"], first["finish_line"]) == (
        "Search for cake-box suppliers in Kigali.", "Three suppliers with prices and a source for each.",
    )
    assert (second["title"], second["agent"], second["after"]) == ("Compare the prices", "shema", [1])
    assert first["state"]["status"] == "running" and first["state"]["started_at"].endswith("Z")
    assert set(first["state"]) == {
        "status", "started_at", "ended_at", "result", "summary", "files", "failed_reason", "paused_for",
    }
    assert (view["review"]["title"], view["review"]["agent"], view["review"]["kind"]) == ("Review", "teta", "review")
    assert statuses(view) == ["running", "waiting", "waiting"]
    # Which conversation the Boss planned in, and where a Task sits on the board, stay inside the add-on.
    assert "lead_session" not in view["mission"] and "lead-1" not in str(view) and ids[0] not in str(view)
    assert view["cost"] == {
        "company": 0.0, "by_agent": {}, "unpriced_calls": 0, "unpriced_models": [], "unpriced_by_agent": {},
        "on_plan_calls": 0, "on_plan_by_agent": {},
    }


def test_a_mission_that_is_not_there_is_a_404_everywhere(client):
    for answer in (
        client.get("/missions/9"), client.post("/missions/9/stop"), client.post("/missions/9/accept"),
        client.post("/missions/9/send-back"), client.post("/missions/9/plan", json={"text": "TASK 1: x"}),
    ):
        assert (answer.status_code, answer.json()["detail"]) == (404, "There is no Mission 9.")


def test_what_a_mission_cost_is_on_its_page_with_plan_calls_and_unpriced_calls_named(client, home):
    ids = planned(client, home)
    spend(home, "c1", 0.12, agent="frank", task_id=ids[0])
    spend(home, "c2", 0.30, agent="shema", task_id=ids[1])
    spend(home, "c3", 9.99, agent="frank")                           # frank's own talk, no Task
    in_store(home, lambda store: books_part.Books(store).record_spend(
        call_id="c4", agent="teta", kind="turn", model="plan-model", provider="p", tokens={}, cost_usd=None,
        billing="on_plan", task=ids[2],
    ))
    in_store(home, lambda store: books_part.Books(store).record_spend(
        call_id="c5", agent="teta", kind="turn", model="new-model", provider="p", tokens={}, cost_usd=None, task=ids[2],
    ))

    cost = shown(client)["cost"]

    assert cost["company"] == pytest.approx(0.42)
    assert cost["by_agent"] == {"frank": pytest.approx(0.12), "shema": pytest.approx(0.30)}
    assert (cost["on_plan_calls"], cost["on_plan_by_agent"]) == (1, {"teta": 1})
    assert (cost["unpriced_calls"], cost["unpriced_models"], cost["unpriced_by_agent"]) == (1, ["new-model"], {"teta": 1})


# ── Review Focus 2: the app or the engine closing in the middle of a Mission ─


def test_after_a_restart_the_page_shows_what_is_done_what_runs_and_what_failed(client, home, kb, conn):
    third = task("Write the page", "frank")
    ids = planned(client, home, {**PLAN, "tasks": [task(), task("Compare the prices", "shema"), third]})
    finish(kb, conn, ids[0], summary="Three suppliers found.")
    start(kb, conn, ids[1])
    run_dies(kb, conn, ids[2])
    run_dies(kb, conn, ids[2])

    # The engine closes and starts again: a new program, with nothing of the old one's memory.
    with serve(load_api("mission_api_after_a_restart")) as restarted:
        view = shown(restarted)

    assert statuses(view) == ["done", "running", "failed", "waiting"]
    assert view["tasks"][0]["state"]["summary"] == "Three suppliers found."
    assert view["tasks"][2]["state"]["failed_reason"] == "crashed"
    assert (view["mission"]["state"], view["waiting_reason"]) == ("failed", None)


@pytest.mark.parametrize(("how", "reason"), [("crashed", "crashed"), ("timed_out", "timed_out")])
def test_a_task_that_crashed_or_timed_out_is_shown_as_that_never_as_running_for_ever(client, home, kb, conn, how, reason):
    ids = planned(client, home)
    run_dies(kb, conn, ids[0], how=how)
    assert statuses(shown(client))[0] == "ready"                    # Hermes tries it once more

    run_dies(kb, conn, ids[0], how=how)
    view = shown(client)

    assert (view["tasks"][0]["state"]["status"], view["tasks"][0]["state"]["failed_reason"]) == ("failed", reason)
    assert view["mission"]["state"] == "failed"


def test_a_request_lost_with_the_engine_does_not_lose_the_mission(client, home, kb, conn):
    """An engine restart loses a request that waits for Approval. A Mission keeps nothing in the engine's memory."""
    ids = planned(client, home)
    finish(kb, conn, ids[0])
    in_store(home, lambda store: books_part.Books(store).open_request(
        call_id="c1", agent="default", session_id="lead-1", tool="mcp__agentmail__send_message", kind="email",
        summary="Email to moses@example.com", detail={},
    ))

    with serve(load_api("mission_api_after_a_lost_request")) as restarted:
        restarted.get("/approvals", params={"today_from": TODAY_FROM})
        view = shown(restarted)

    assert (view["mission"]["state"], statuses(view)) == ("working", ["done", "ready", "waiting"])


def test_when_the_task_board_cannot_be_reached_the_mission_says_so_and_shows_what_was_last_seen(client, home, kb, conn, monkeypatch):
    ids = planned(client, home)
    finish(kb, conn, ids[0])
    finish(kb, conn, ids[1])
    assert shown(client)["mission"]["state"] == "in_review"

    def moved():
        raise ImportError("the board moved")

    api_board = sys.modules["joybot_owner_api.board"]
    monkeypatch.setattr(api_board, "_hermes", moved)
    view = shown(client)
    listed = client.get("/missions", params={"today_from": TODAY_FROM}).json()

    assert (view["board"], view["mission"]["state"]) == (False, "in_review")
    assert [one["state"] for one in view["tasks"]] == [None, None] and view["review"]["state"] is None
    assert [one["title"] for one in view["tasks"]] == ["Find three suppliers", "Compare the prices"]
    assert (listed["board"], listed["missions"][0]["mission"]["state"]) == (False, "in_review")


# ── Review Focus 3: a Budget reached during a Mission ────────────────────────


def a_budget_stops_frank_inside(task_id: str, home: Path, monkeypatch) -> None:
    """frank has used up its Budget, and Hermes starts its Task: JoyBot refuses the turn."""
    spend(home, "over", 5.0, agent="frank")
    monkeypatch.setenv("HERMES_KANBAN_TASK", task_id)
    assert guard.before_turn(session_id="w1")["action"] == "block"
    monkeypatch.delenv("HERMES_KANBAN_TASK")


def test_a_budget_reached_during_a_mission_stops_its_tasks_and_the_mission_waits_for_a_budget(client, home, kb, conn, monkeypatch):
    ids = planned(client, home)
    a_budget_stops_frank_inside(ids[0], home, monkeypatch)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])                                      # Hermes tried twice and parked it

    view = shown(client)

    assert (view["mission"]["state"], view["waiting_reason"]) == ("working", "budget")
    paused = view["tasks"][0]["state"]
    assert (paused["status"], paused["paused_for"], paused["failed_reason"]) == ("paused", "budget", None)
    assert kb.get_task(conn, ids[0]).status == "blocked"
    listed = client.get("/missions", params={"today_from": TODAY_FROM}).json()["missions"][0]
    assert (listed["mission"]["state"], listed["waiting_reason"]) == ("working", "budget")


def test_a_task_parked_by_a_budget_starts_again_once_the_budget_is_raised_and_one_that_failed_for_another_reason_does_not(
    client, home, kb, conn, monkeypatch
):
    ids = planned(client, home, {**PLAN, "tasks": [task(), task("Compare the prices", "shema")]})
    a_budget_stops_frank_inside(ids[0], home, monkeypatch)
    for one in ids[:2]:                                             # frank's was held back; shema's run just died
        run_dies(kb, conn, one)
        run_dies(kb, conn, one)
    assert statuses(shown(client)) == ["paused", "failed", "waiting"]

    assert client.put("/budgets", json={"company_per_day": 100, "agent_per_day": 100}).status_code == 200
    view = shown(client)

    assert statuses(view) == ["ready", "failed", "waiting"]
    assert (kb.get_task(conn, ids[0]).status, kb.get_task(conn, ids[1]).status) == ("ready", "blocked")
    assert view["tasks"][0]["state"]["paused_for"] is None and view["waiting_reason"] is None
    assert view["tasks"][1]["state"]["failed_reason"] == "crashed"
    assert start(kb, conn, ids[0])[0].status == "running"           # and Hermes can start it again


def test_the_list_too_sets_a_parked_task_going_once_the_budget_is_raised(client, home, kb, conn, monkeypatch):
    ids = planned(client, home)
    a_budget_stops_frank_inside(ids[0], home, monkeypatch)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])
    client.put("/budgets", json={"company_per_day": 100, "agent_per_day": 100})

    listed = client.get("/missions", params={"today_from": TODAY_FROM}).json()["missions"][0]

    assert listed["waiting_reason"] is None and kb.get_task(conn, ids[0]).status == "ready"


def test_while_the_budget_is_still_reached_nothing_is_set_going(client, home, kb, conn, monkeypatch):
    ids = planned(client, home)
    a_budget_stops_frank_inside(ids[0], home, monkeypatch)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])

    for _ in range(3):
        assert shown(client)["waiting_reason"] == "budget"

    assert kb.get_task(conn, ids[0]).status == "blocked"


# ── Review Focus 4: stopping a Mission ───────────────────────────────────────


def test_after_a_stop_no_task_starts_running_ones_end_and_no_further_call_is_let_through(client, home, kb, conn, monkeypatch):
    third = task("Write the page", "frank", after=[2])
    ids = planned(client, home, {**PLAN, "tasks": [task(), task("Compare the prices", "shema"), third]})
    finish(kb, conn, ids[0])
    start(kb, conn, ids[1])

    answer = client.post("/missions/1/stop")

    assert answer.status_code == 200
    view = answer.json()
    assert (view["mission"]["state"], statuses(view)) == ("stopped", ["done", "stopped", "stopped", "stopped"])
    assert view["mission"]["ended_at"].endswith("Z")
    # No Task of it starts afterwards: the dispatcher finds nothing, and nothing can be claimed.
    assert kb.recompute_ready(conn) == 0 and all(kb.claim_task(conn, one) is None for one in ids)
    # The running one was ended.
    assert [run.status for run in kb.list_runs(conn, ids[1])] == ["reclaimed"]
    # And whatever of it is still going gets no further model call and no tool.
    monkeypatch.setenv("HERMES_KANBAN_TASK", ids[1])
    assert guard.before_turn(session_id="w2") == {"action": "block", "message": guard.MISSION_STOPPED}
    assert guard.before_tool(tool_name="web_search", args={}, tool_call_id="c1", session_id="w2")["action"] == "block"


def test_stop_twice_is_the_same_as_stop_once(client, home, kb, conn):
    planned(client, home)

    once = client.post("/missions/1/stop").json()
    twice = client.post("/missions/1/stop").json()

    assert once == twice and once["mission"]["state"] == "stopped"
    assert shown(client) == once


def test_a_mission_that_is_still_being_planned_can_be_stopped_and_then_takes_no_plan(client, home):
    stated(client)

    assert client.post("/missions/1/stop").json()["mission"]["state"] == "stopped"
    answer = in_store(home, lambda store: MissionBooks(store).hand_over(1, PLAN, agent="default", session="s", board=board))

    assert (answer.ok, answer.words) == (False, "Mission 1 was stopped by the Owner. It takes no Plan.")


def test_a_stop_while_the_board_cannot_be_reached_still_stops_the_mission_and_says_so(client, home, kb, conn, monkeypatch):
    ids = planned(client, home)
    api_board = sys.modules["joybot_owner_api.board"]
    real = api_board._hermes

    def moved():
        raise ImportError("the board moved")

    monkeypatch.setattr(api_board, "_hermes", moved)
    stopped = client.post("/missions/1/stop").json()
    assert (stopped["mission"]["state"], stopped["board"]) == ("stopped", False)
    monkeypatch.setenv("HERMES_KANBAN_TASK", ids[0])
    assert guard.before_turn(session_id="w1")["action"] == "block"  # its Tasks are refused all the same
    monkeypatch.delenv("HERMES_KANBAN_TASK")

    monkeypatch.setattr(api_board, "_hermes", real)

    assert statuses(shown(client)) == ["stopped", "stopped", "stopped"]         # taken off the board at the next look
    assert all(kb.get_task(conn, one).status == "archived" for one in ids)


# ── Review Focus 7: what a Task hands back ───────────────────────────────────


def test_a_result_of_200000_characters_with_a_secret_in_it_is_shown_cut_and_hidden(client, home, kb, conn):
    ids = planned(client, home)
    long_result = "The suppliers are below. " + MADE_UP_KEY + "\n" + "A line of the report.\n" * 10_000

    finish(kb, conn, ids[0], result=long_result, summary=long_result)
    answer = client.get("/missions/1")
    handed = answer.json()["tasks"][0]["state"]

    assert len(long_result) > 200_000 and len(answer.text) < 20_000
    assert len(handed["result"]) == len(handed["summary"]) == 4000 and handed["result"].endswith("…")
    assert "made-up-not-a-real-key" not in answer.text and "OPENROUTER_API_KEY=***" in handed["result"]


def test_only_files_inside_the_companys_folders_are_offered(client, home, kb, conn, tmp_path):
    ids = planned(client, home)
    running, folder = start(kb, conn, ids[0])
    (folder / "report.md").write_text("# The report", encoding="utf-8")
    outside = tmp_path / "elsewhere" / "passwords.txt"
    outside.parent.mkdir()
    outside.write_text("not the Company's", encoding="utf-8")
    key_file = home / ".env"
    key_file.write_text("OPENROUTER_API_KEY=made-up", encoding="utf-8")

    kb.complete_task(conn, ids[0], summary="Done.", expected_run_id=running.current_run_id,
                     metadata={"artifacts": [str(folder / "report.md"), str(outside), str(key_file)]})
    answer = client.get("/missions/1")

    kept = str((kb.task_attachments_dir(ids[0], board="joyfillia") / "report.md").resolve())
    assert answer.json()["tasks"][0]["state"]["files"] == [kept]
    assert "passwords.txt" not in answer.text and ".env" not in answer.text


def test_nothing_else_a_task_handed_back_reaches_the_page(client, home, kb, conn):
    ids = planned(client, home)

    finish(kb, conn, ids[0], summary="Done.", metadata={"verdict": "pass", "notes": MADE_UP_KEY, "debug": {"k": "v"}})

    assert "made-up" not in client.get("/missions/1").text and "debug" not in client.get("/missions/1").text


# ── the Review, and the Owner's call ─────────────────────────────────────────


def reviewed(client, home, kb, conn, *, verdict="pass", reasons="Every claim has a source.", files=True) -> list[str]:
    ids = planned(client, home)
    finish(kb, conn, ids[0], summary="Three suppliers found.")
    running, folder = start(kb, conn, ids[1])
    named = []
    if files:
        (folder / "recommendation.md").write_text("# Supplier B", encoding="utf-8")
        named = [str(folder / "recommendation.md")]
    kb.complete_task(conn, ids[1], summary="Supplier B is cheaper.", metadata={"artifacts": named},
                     expected_run_id=running.current_run_id)
    finish(kb, conn, ids[2], summary=reasons, metadata={"verdict": verdict} if verdict else None)
    return ids


def test_a_review_that_ended_makes_the_mission_the_owners_to_decide_with_the_verdict_shown(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict="changes", reasons="Two prices have no source.")

    view = shown(client)

    assert (view["mission"]["state"], view["verdict"]) == ("for_owner", {"passes": False, "reasons": "Two prices have no source."})
    assert view["review"]["state"]["status"] == "done"


def test_a_verdict_nobody_can_read_is_shown_as_no_verdict(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict=None, reasons="It seems fine on the whole.")

    assert shown(client)["verdict"] == {"passes": None, "reasons": "It seems fine on the whole."}


@pytest.mark.parametrize("what", ["accept", "send-back"])
def test_the_owners_call_is_refused_before_the_review_has_ended_and_says_why(client, home, kb, conn, what):
    stated(client)
    planning = client.post(f"/missions/1/{what}")
    assert (planning.status_code, planning.json()["detail"]) == (
        409, "Mission 1 is not yours to decide yet: its Boss has not planned it.",
    )

    ids = in_store(home, lambda store: (
        MissionBooks(store).hand_over(1, PLAN, agent="default", session="lead-1", board=board),
        [one.board_id for one in MissionBooks(store).tasks(1)],
    )[1])
    working = client.post(f"/missions/1/{what}")
    assert (working.status_code, working.json()["detail"]) == (
        409, "Mission 1 is not yours to decide yet: its Tasks are not all done.",
    )

    finish(kb, conn, ids[0])
    finish(kb, conn, ids[1])
    in_review = client.post(f"/missions/1/{what}")
    assert (in_review.status_code, in_review.json()["detail"]) == (
        409, "Mission 1 is not yours to decide yet: its Review has not ended.",
    )
    assert shown(client)["mission"]["owners_call"] is None


@pytest.mark.parametrize(
    ("ending", "said"),
    [
        ("failed", "Mission 1 is not yours to decide: one of its Tasks failed. You can stop it."),
        ("stopped", "Mission 1 was stopped. There is nothing to decide."),
        ("board", "The task board cannot be reached, so Mission 1 cannot be decided now."),
    ],
)
def test_a_mission_that_cannot_be_decided_says_why(client, home, kb, conn, monkeypatch, ending, said):
    ids = planned(client, home)
    if ending == "failed":
        run_dies(kb, conn, ids[0])
        run_dies(kb, conn, ids[0])
    elif ending == "stopped":
        client.post("/missions/1/stop")
    else:
        monkeypatch.setattr(sys.modules["joybot_owner_api.board"], "_hermes", lambda: (_ for _ in ()).throw(ImportError()))

    answer = client.post("/missions/1/accept")

    assert (answer.status_code, answer.json()["detail"]) == (409, said)


def test_accept_gives_the_lead_its_brief_to_email_the_document_to_the_owner(client, home, kb, conn):
    client.put("/company", json={"owner_email": "moses@example.com"})
    ids = reviewed(client, home, kb, conn)

    answer = client.post("/missions/1/accept")

    assert answer.status_code == 200
    body = answer.json()
    kept = str((kb.task_attachments_dir(ids[1], board="joyfillia") / "recommendation.md").resolve())
    assert body["brief"].startswith(f'The Owner accepted Mission 1: "{SENTENCE}".')
    assert "Email the result to moses@example.com" in body["brief"] and kept in body["brief"]
    assert (body["mission"]["state"], body["mission"]["owners_call"]) == ("accepted", "accepted")
    assert body["mission"]["ended_at"].endswith("Z")
    assert shown(client)["mission"]["state"] == "accepted"


def test_accept_with_no_file_and_no_address_asks_for_no_email(client, home, kb, conn):
    reviewed(client, home, kb, conn, files=False)

    brief = client.post("/missions/1/accept").json()["brief"]

    assert "send nothing" in brief and "Supplier B is cheaper." in brief and "Email the result" not in brief


def test_the_lead_is_asked_once_a_second_accept_gives_no_second_brief(client, home, kb, conn):
    reviewed(client, home, kb, conn)
    client.post("/missions/1/accept")

    again = client.post("/missions/1/accept")
    back = client.post("/missions/1/send-back")

    assert (again.status_code, again.json()["detail"]) == (409, "Mission 1 was already accepted.")
    assert (back.status_code, back.json()["detail"]) == (409, "Mission 1 was already accepted.")


def test_send_back_gives_the_lead_the_reviewers_reasons(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict="changes", reasons="Two prices have no source.")

    answer = client.post("/missions/1/send-back")

    assert answer.status_code == 200
    body = answer.json()
    assert body["brief"].startswith(f'The Owner sent Mission 1 back: "{SENTENCE}".')
    assert "teta" in body["brief"] and "needs changes" in body["brief"] and "Two prices have no source." in body["brief"]
    assert (body["mission"]["state"], body["mission"]["owners_call"], body["mission"]["ended_at"]) == ("sent_back", "sent_back", None)
    again = client.post("/missions/1/send-back")
    assert (again.status_code, again.json()["detail"]) == (409, "Mission 1 was already sent back to its Boss.")
    assert shown(client)["mission"]["state"] == "sent_back"


def test_a_mission_that_was_sent_back_can_still_be_stopped(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict="changes")
    client.post("/missions/1/send-back")

    assert client.post("/missions/1/stop").json()["mission"]["state"] == "stopped"


# ── the list on Mission Control ──────────────────────────────────────────────


def test_the_list_gives_each_mission_in_one_line_with_who_is_working(client, home, kb, conn):
    ids = planned(client, home)
    finish(kb, conn, ids[0], result="x" * 3000)
    start(kb, conn, ids[1])

    body = client.get("/missions", params={"today_from": TODAY_FROM}).json()

    [line] = body["missions"]
    assert body["board"] is True
    assert (line["mission"]["id"], line["mission"]["state"], line["mission"]["sentence"]) == (1, "working", SENTENCE)
    assert (line["tasks_done"], line["tasks_total"], line["working"], line["waiting_reason"]) == (1, 2, ["shema"], None)
    assert (line["reviewer"], line["board"]) == ("teta", True)
    assert "x" * 100 not in str(body)                                # the list carries no Task's result
    assert "lead_session" not in line["mission"] and "lead-1" not in str(body)


def test_the_list_needs_to_know_where_today_starts(client):
    assert client.get("/missions").status_code == 422


def test_missions_that_are_not_finished_come_first_then_todays_finished_ones(client, home):
    for _ in range(3):
        stated(client)
    client.post("/missions/2/stop")

    listed = client.get("/missions", params={"today_from": TODAY_FROM}).json()["missions"]

    assert [(line["mission"]["id"], line["mission"]["state"]) for line in listed] == [
        (3, "planning"), (1, "planning"), (2, "stopped"),
    ]
    assert (listed[0]["tasks_done"], listed[0]["tasks_total"], listed[0]["working"]) == (0, 0, [])


def test_a_mission_of_another_day_is_still_listed_while_it_is_not_finished(client, home, kb, conn):
    planned(client, home)
    stated(client)
    client.post("/missions/2/stop")
    in_store(home, lambda store: store.write(lambda db: db.execute(
        "UPDATE missions SET started_at = '2026-11-01T08:00:00Z', planned_at = '2026-11-01T08:05:00Z',"
        " ended_at = CASE WHEN ended_at IS NULL THEN NULL ELSE '2026-11-01T09:00:00Z' END"
    )))

    listed = client.get("/missions", params={"today_from": "2026-11-16T22:00:00Z"}).json()["missions"]

    assert [(line["mission"]["id"], line["mission"]["state"]) for line in listed] == [(1, "working")]


# ── the Plan as text: the way in for a model that cannot fill in the tool ────

AS_TEXT = """
MISSION FINISH LINE: A one-page recommendation with sources.
REVIEWER: teta
TASK 1: Find three suppliers
AGENT: frank
WHAT: Search for cake-box suppliers in Kigali.
FINISH LINE: Three suppliers with prices.
TASK 2: Compare the prices
AGENT: shema
WHAT: Put the offers side by side.
FINISH LINE: A table and one recommendation.
AFTER: 1
"""


def test_a_plan_the_lead_wrote_as_text_becomes_the_missions_tasks(client, home, kb, conn):
    stated(client, plan_as_text=True)

    answer = client.post("/missions/1/plan", json={"text": AS_TEXT, "session_id": "lead-9"})

    assert answer.status_code == 200
    body = answer.json()
    assert (body["accepted"], body["words"]) == (
        True, "The Plan is accepted and its Tasks are on the board. You will be told when they are done.",
    )
    assert (body["mission"]["state"], body["mission"]["reviewer"]) == ("working", "teta")
    view = shown(client)
    assert [(one["title"], one["agent"]) for one in view["tasks"]] == [
        ("Find three suppliers", "frank"), ("Compare the prices", "shema"),
    ]
    assert statuses(view) == ["ready", "waiting", "waiting"]
    assert in_store(home, lambda store: MissionBooks(store).get(1).lead_session) == "lead-9"


def test_a_plan_as_text_that_breaks_a_rule_is_answered_with_the_reason_for_the_lead(client, home):
    stated(client, plan_as_text=True)

    answer = client.post("/missions/1/plan", json={"text": AS_TEXT.replace("REVIEWER: teta", "REVIEWER: shema")})

    assert answer.status_code == 200
    body = answer.json()
    assert (body["accepted"], body["words"]) == (
        False, "shema has a Task in this Plan, so it cannot do the Review. Name a reviewer that has no Task.",
    )
    assert (body["mission"]["state"], body["mission"]["plan_refusal"]) == ("planning", body["words"])


@pytest.mark.parametrize("asked", [{}, {"text": 7}, {"text": "x" * 20_001}, {"text": AS_TEXT, "session_id": 5}])
def test_a_reply_that_is_not_text_is_refused(client, home, asked):
    stated(client)

    answer = client.post("/missions/1/plan", json=asked)

    assert answer.status_code == 422 and shown(client)["mission"]["state"] == "planning"


def test_sending_the_same_text_twice_makes_one_set_of_tasks(client, home, kb, conn):
    stated(client)
    client.post("/missions/1/plan", json={"text": AS_TEXT})

    again = client.post("/missions/1/plan", json={"text": AS_TEXT}).json()

    assert (again["accepted"], again["words"]) == (True, "This Mission already has its Plan.")
    assert len(kb.list_tasks(conn)) == 3


# ── sent back: the Boss plans again, and the earlier round is kept ───────────

SECOND = {
    "finish_line": "Every price has a source that opens.",
    "tasks": [task("Find the missing sources", "frank"), task("Rewrite the page", "shema", after=[1])],
    "reviewer": "teta",
}


def test_after_send_back_the_lead_is_asked_for_a_new_plan_and_the_page_keeps_the_first_as_history(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict="changes", reasons="Two prices have no source.")

    brief = client.post("/missions/1/send-back").json()["brief"]
    assert "Hand over a new Plan for Mission 1 by calling mission_plan" in brief
    waiting = shown(client)
    assert (waiting["mission"]["state"], waiting["mission"]["round"], waiting["earlier"]) == ("sent_back", 1, [])

    in_store(home, lambda store: MissionBooks(store).hand_over(1, SECOND, agent="default", session="lead-1", board=board))
    view = shown(client)

    assert (view["mission"]["state"], view["mission"]["round"], view["mission"]["owners_call"]) == ("working", 2, None)
    assert [one["title"] for one in view["tasks"]] == ["Find the missing sources", "Rewrite the page"]
    assert statuses(view) == ["ready", "waiting", "waiting"] and view["verdict"] is None
    [earlier] = view["earlier"]
    assert earlier["round"] == 1
    assert [(one["title"], one["state"]["status"]) for one in earlier["tasks"]] == [
        ("Find three suppliers", "done"), ("Compare the prices", "done"),
    ]
    assert earlier["tasks"][1]["state"]["summary"] == "Supplier B is cheaper."
    assert (earlier["review"]["agent"], earlier["verdict"]) == ("teta", {"passes": False, "reasons": "Two prices have no source."})


def test_a_second_round_goes_to_the_owner_again_and_can_then_be_accepted(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict="changes")
    client.post("/missions/1/send-back")
    ids = in_store(home, lambda store: (
        MissionBooks(store).hand_over(1, SECOND, agent="default", session="lead-1", board=board),
        [one.board_id for one in MissionBooks(store).tasks(1)],
    )[1])
    finish(kb, conn, ids[0], summary="Sources found.")
    finish(kb, conn, ids[1], summary="The page, with every price sourced.")
    finish(kb, conn, ids[2], summary="Every claim has a source.", metadata={"verdict": "pass"})

    view = shown(client)
    assert (view["mission"]["state"], view["verdict"]) == ("for_owner", {"passes": True, "reasons": "Every claim has a source."})

    accepted = client.post("/missions/1/accept").json()

    assert accepted["mission"]["state"] == "accepted" and "The page, with every price sourced." in accepted["brief"]


def test_a_pass_goes_to_the_owner_just_as_a_needs_changes_does(client, home, kb, conn):
    reviewed(client, home, kb, conn, verdict="pass", reasons="Every claim has a source.")

    view = shown(client)

    assert (view["mission"]["state"], view["verdict"]["passes"]) == ("for_owner", True)
    assert view["mission"]["owners_call"] is None          # a pass decides nothing by itself


def test_when_the_board_cannot_be_read_the_earlier_round_is_listed_without_states(client, home, kb, conn, monkeypatch):
    reviewed(client, home, kb, conn, verdict="changes")
    client.post("/missions/1/send-back")
    in_store(home, lambda store: MissionBooks(store).hand_over(1, SECOND, agent="default", session="lead-1", board=board))
    monkeypatch.setattr(sys.modules["joybot_owner_api.board"], "_hermes", lambda: (_ for _ in ()).throw(ImportError()))

    [earlier] = shown(client)["earlier"]

    assert [one["state"] for one in earlier["tasks"]] == [None, None] and earlier["verdict"] is None


def test_a_plan_as_text_may_name_an_agent_by_the_name_the_owner_gave_it(client, home, kb, conn):
    stated(client, plan_as_text=True)

    answer = client.post("/missions/1/plan", json={"text": AS_TEXT.replace("REVIEWER: teta", "REVIEWER: Stella")}).json()

    assert (answer["accepted"], answer["mission"]["reviewer"]) == (True, "default")


def test_a_member_whose_agent_is_gone_does_not_count_as_somebody_to_do_the_work(client, home):
    in_store(home, lambda store: store.set_members(store.create_workspace("Farm").id, ["ganza"]))   # no such Agent

    answer = client.post("/missions", json={"sentence": "Do it", "workspace_id": 2})

    assert (answer.status_code, answer.json()["detail"]) == (
        422, "A Mission needs its Boss and at least one other Agent. Add a Member to Farm on the Brain screen first.",
    )


# ── the folder of a Mission's work (brief 406) ───────────────────────────────


def missions_place() -> Path:
    return part("low").missions_place()


def test_a_mission_that_can_have_its_folders_is_opened_and_no_folder_is_made_yet(client):
    stated(client)

    assert list(missions_place().iterdir()) == []


@pytest.mark.parametrize("why", ["a file at its place", "a Workspace in it"])
def test_a_mission_whose_folders_cannot_be_made_is_not_opened_and_the_person_is_told(client, home, why):
    if why == "a file at its place":
        missions_place().parent.mkdir(parents=True)
        missions_place().write_text("a file", encoding="utf-8")
        said = (f"Joyfillia could not make the folder for this Mission's work in {missions_place()}, "
                "so the Mission was not started.")
    else:
        in_store(home, lambda store: store.create_workspace("Made before", folder=str(missions_place() / "Bakery")))
        said = ("Made before keeps its files where Missions do their work, so no Mission can start. "
                "Move that Workspace to another folder.")

    for _ in range(3):
        answer = client.post("/missions", json={"sentence": SENTENCE, "workspace_id": 1})
        assert (answer.status_code, answer.json()["detail"]) == (422, said)

    assert in_store(home, lambda store: store.read("SELECT COUNT(*) FROM missions")) == [(0,)]
    assert missions_place().is_file() or not missions_place().exists()


def test_what_a_caller_sends_with_a_mission_never_names_its_folder(client, home):
    stated(client, folder="../../elsewhere", place="C:/Windows", mission_folder="x")

    assert list(missions_place().iterdir()) == []
