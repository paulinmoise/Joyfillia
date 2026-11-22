"""A Boss on the plan hands over a Plan (brief 026): Joyfillia's small server for a Session on the plan.

The plan's program offers an Agent only the tools of the servers in its settings. This server offers one,
`mission_plan`, and acts for the Agent whose folder the engine handed the program. These tests start the
server the way the program does (`python -P <file>`) and speak to it over its stdio; some start the real
program. A test never prints or keeps the process environment.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

SERVER = ADDON_DIR / "plan_session_server.py"
FLAG = "JOYFILLIA_BOARD_TASK"


def _env(**extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERMES_KANBAN", "HERMES_SESSION")) and k != FLAG}
    env.pop("HERMES_HOME", None)
    return {**env, "PYTHONPATH": str(Path(__file__).resolve().parents[2]), **extra}


class Wire:
    """The server started as the program starts it, spoken to over its stdio."""

    def __init__(self, env: dict[str, str], cwd: Path, *, server: Path = SERVER):
        self.proc = subprocess.Popen(
            [sys.executable, "-P", str(server)], cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.next = 0

    def send(self, raw: bytes) -> None:
        self.proc.stdin.write(raw + b"\n")
        self.proc.stdin.flush()

    def read(self) -> dict:
        line = self.proc.stdout.readline()
        assert line, "the server stopped"
        return json.loads(line)

    def ask(self, method: str, params: dict | None = None) -> dict:
        self.next += 1
        self.send(json.dumps({"jsonrpc": "2.0", "id": self.next, "method": method, "params": params or {}}).encode())
        while True:
            said = self.read()
            if said.get("id") == self.next:
                return said

    def start(self) -> dict:
        said = self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "j026", "version": "0"}})
        self.send(b'{"jsonrpc": "2.0", "method": "notifications/initialized"}')
        return said

    def close(self) -> None:
        self.proc.kill()
        self.proc.wait(10)


@pytest.fixture
def wire(tmp_path):
    made: list[Wire] = []

    def make(**extra: str) -> Wire:
        made.append(Wire(_env(**extra), tmp_path))
        return made[-1]

    yield make
    for each in made:
        each.close()


# ── slice 1: the server itself ────────────────────────────────────────────────


def test_the_server_offers_only_mission_plan_as_on_a_key_and_answers_quickly(wire):
    talk = wire()
    started = time.monotonic()
    hello = talk.start()
    listed = talk.ask("tools/list")
    took = time.monotonic() - started

    assert hello["result"]["protocolVersion"] == "2025-06-18"
    assert hello["result"]["capabilities"] == {"tools": {}}
    tools = listed["result"]["tools"]
    key = part("missions").PLAN_TOOL
    assert [tool["name"] for tool in tools] == ["mission_plan"]
    assert tools[0]["description"] == key["description"]
    assert tools[0]["inputSchema"] == key["parameters"]
    assert took < 15, f"the engine allows a turn's start 15 s; the server took {took:.1f} s"


def test_in_a_board_tasks_launch_the_server_offers_nothing(wire):
    talk = wire(**{FLAG: "1"})
    talk.start()

    assert talk.ask("tools/list")["result"]["tools"] == []
    called = talk.ask("tools/call", {"name": "mission_plan", "arguments": {"mission": 1}})
    assert "error" in called


def test_the_server_answers_ping_and_refuses_what_it_does_not_know(wire):
    talk = wire()
    talk.start()

    assert talk.ask("ping")["result"] == {}
    assert talk.ask("resources/list")["error"]["code"] == -32601
    unknown_tool = talk.ask("tools/call", {"name": "kanban_create", "arguments": {}})
    assert "error" in unknown_tool


def test_a_broken_line_does_not_stop_the_server(wire):
    talk = wire()
    talk.start()
    talk.send(b"this is not json")

    assert talk.read()["error"]["code"] == -32700
    assert talk.ask("ping")["result"] == {}


# ── slice 2: a call, through the real server, from the add-on as installed ────

PLAN = {
    "mission": 1,
    "finish_line": "A table of two suppliers.",
    "reviewer": "teta",
    "tasks": [
        {"title": "Find two suppliers", "what": "Search.", "agent": "keza", "finish_line": "Two names."},
        {"title": "Compare them", "what": "Compare.", "agent": "frank", "finish_line": "A table.", "after": [1]},
    ],
}


@pytest.fixture
def served(tmp_path, monkeypatch):
    """A data folder with the add-on installed as the installer places it, four Agents hired, and
    Mission 1 of the Workspace Bakery waiting for its Boss stella's Plan. Gives (root, call), where
    `call(home, args)` makes one call through the real server as the program would for that folder."""
    import shutil

    root = tmp_path / "data folder"
    shutil.copytree(ADDON_DIR, root / "plugins" / "joybot", ignore=shutil.ignore_patterns("__pycache__"))
    for agent in ("stella", "keza", "frank", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("", encoding="utf-8")
    assert {"stella", "keza", "frank", "teta"} <= set(part("attach").agent_homes(root))
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(root))
    store = part("store").BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["keza", "frank", "teta"])
    part("mission_books").MissionBooks(store).open("Compare two cake-box suppliers", workspace.id, "stella", "")
    store.close()

    def call(home: Path | str | None, args: dict) -> dict:
        extra = {"HERMES_SESSION_ID": "s-026"} | ({"HERMES_HOME": str(home)} if home is not None else {})
        talk = Wire(_env(**extra), tmp_path, server=root / "plugins" / "joybot" / "plan_session_server.py")
        try:
            talk.start()
            said = talk.ask("tools/call", {"name": "mission_plan", "arguments": args})
        finally:
            talk.close()
        assert said["result"]["isError"] is False
        return json.loads(said["result"]["content"][0]["text"])

    return root, call


def _mission(root: Path):
    store = part("store").BrainStore(root / "joybot")
    try:
        books = part("mission_books").MissionBooks(store)
        return books.get(1), books.tasks(1)
    finally:
        store.close()


def test_the_boss_hands_over_its_plan_through_the_server(served):
    root, call = served

    said = call(root / "profiles" / "stella", PLAN)

    assert said == {"ok": True, "message": part("mission_books").ACCEPTED}
    mission, tasks = _mission(root)
    assert mission.state == "working" and mission.lead_session == "s-026"
    assert [task.agent for task in tasks][:2] == ["keza", "frank"]


def test_another_agent_is_refused_with_the_same_words_as_on_a_key(served):
    root, call = served

    said = call(root / "profiles" / "keza", PLAN)

    assert said == {"ok": False, "error": "Only the Boss of Mission 1 hands over its Plan. You are not its Boss."}
    assert _mission(root)[0].state == "planning"


def test_a_stopped_mission_takes_no_plan_through_the_server(served):
    root, call = served
    store = part("store").BrainStore(root / "joybot")
    part("mission_books").MissionBooks(store).set_state(1, "stopped")
    store.close()

    said = call(root / "profiles" / "stella", PLAN)

    assert said == {"ok": False, "error": "Mission 1 was stopped by the Owner. It takes no Plan."}
    assert _mission(root)[1] == []


@pytest.mark.parametrize("whose", ["a folder of no Agent", "a profile of no hired Agent", "no folder at all", "an empty name"])
def test_a_call_from_a_folder_that_is_no_agents_is_refused(served, tmp_path, whose):
    root, call = served
    stranger = tmp_path / "stranger"
    (root / "profiles" / "ghost").mkdir()  # no identity file: not hired
    home = {
        "a folder of no Agent": stranger, "a profile of no hired Agent": root / "profiles" / "ghost",
        "no folder at all": None, "an empty name": "",
    }[whose]
    stranger.mkdir()

    said = call(home, PLAN)

    assert said == {"ok": False, "error": part("plan_session_server").REFUSED}
    assert _mission(root)[0].state == "planning"


def test_a_call_the_guard_refuses_is_not_made(served):
    budget = part("budget")
    root, call = served
    store = part("store").BrainStore(root / "joybot")
    books = part("books").Books(store, now=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    books.set_setting(budget.AGENT_KEY, budget.store_value(0.05))
    books.record_spend(call_id="r1", agent="stella", kind="turn", model="m", provider="p", tokens={}, cost_usd=0.06)
    store.close()

    said = call(root / "profiles" / "stella", PLAN)

    assert said["ok"] is False and "Budget" in said["error"]
    assert _mission(root)[0].state == "planning"


def test_a_call_the_guard_cannot_check_is_refused(served):
    root, call = served
    (root / "plugins" / "joybot" / "guard.py").write_text("raise ImportError('broken on purpose')\n", encoding="utf-8")

    said = call(root / "profiles" / "stella", PLAN)

    assert said == {"ok": False, "error": part("plan_session_server").REFUSED}
    assert _mission(root)[0].state == "planning"
