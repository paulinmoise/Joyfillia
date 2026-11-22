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


def test_a_budget_that_cannot_be_read_refuses_the_call_as_on_the_board(served):
    """Send back 1, item 2 (review 028, finding 4). The hook notes a spend book it cannot read and goes
    on, trusting what the gateway remembers; the small server is a new process and remembers nothing.
    So the call is refused, as a board call is."""
    import sqlite3

    root, call = served
    db = sqlite3.connect(root / "joybot" / part("store").STORE_FILE)
    try:
        db.executescript("DROP TABLE spend; CREATE TABLE spend (unreadable TEXT);")
    finally:
        db.close()

    said = call(root / "profiles" / "stella", PLAN)

    assert said == {"ok": False, "error": part("plan_session_server").REFUSED}
    assert _mission(root)[0].state == "planning"


# ── slice 3: the plan program's settings ──────────────────────────────────────

plan = part("plan")


@pytest.fixture
def installed(tmp_path, monkeypatch):
    """A data folder whose add-on folder is `joybot`, with the small server installed beside it as the
    installer places it. Gives (addon folder, server path)."""
    root = tmp_path / "data folder"
    server = root / "plugins" / "joybot" / "plan_session_server.py"
    server.parent.mkdir(parents=True)
    server.write_bytes(SERVER.read_bytes())
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(plan, "_on_windows", lambda: True)
    return root / "joybot", server


def _settings(addon_folder: Path) -> dict:
    import tomllib

    return tomllib.loads((plan.own_folder(addon_folder) / "config.toml").read_text(encoding="utf-8"))


def _expected(server: Path, command: str, pythonpath: str | None) -> dict:
    return {
        "command": command,
        "args": ["-P", server.as_posix()],
        "env_vars": ["HERMES_HOME", "HERMES_SESSION_ID", "JOYFILLIA_BOARD_TASK"],
        **({"env": {"PYTHONPATH": pythonpath}} if pythonpath else {}),
        "enabled_tools": ["mission_plan"],
        "required": True,
        "startup_timeout_sec": 10.0,
        "tool_timeout_sec": 120.0,
        "tools": {"mission_plan": {"approval_mode": "approve"}},
    }


@pytest.mark.parametrize("pythonpath", [None, "C:/the engine's own folder"])
def test_with_the_server_installed_the_settings_name_it_beside_the_engines_server(installed, monkeypatch, pythonpath):
    addon_folder, server = installed
    if pythonpath:
        monkeypatch.setenv("PYTHONPATH", pythonpath)
    else:
        monkeypatch.delenv("PYTHONPATH", raising=False)

    plan.write_settings(addon_folder)

    servers = _settings(addon_folder)["mcp_servers"]
    assert sorted(servers) == ["hermes-tools", "joyfillia"]
    assert servers["joyfillia"] == _expected(server, sys.executable, pythonpath)
    assert servers["joyfillia"]["command"] == servers["hermes-tools"]["command"]
    assert plan.shut_in(addon_folder) is True


def test_without_the_server_installed_the_settings_are_as_before(installed):
    addon_folder, server = installed
    server.unlink()

    plan.write_settings(addon_folder)

    assert list(_settings(addon_folder)["mcp_servers"]) == ["hermes-tools"]
    assert plan.shut_in(addon_folder) is True


@pytest.mark.parametrize(
    "change",
    [
        "the Agent's folder fixed in the settings",
        "another tool let through",
        "another tool approved",
        "every tool approved",
        "another server file",
        "not waited for",
        "another variable passed on",
        "another program",
        "something more",
    ],
)
def test_the_small_server_changed_in_any_way_is_not_shut_in(installed, change):
    addon_folder, _server = installed
    plan.write_settings(addon_folder)
    text = (plan.own_folder(addon_folder) / "config.toml").read_text(encoding="utf-8")
    old, new = {
        "the Agent's folder fixed in the settings": ("required = true", 'required = true\nenv = { HERMES_HOME = "C:/other" }'),
        "another tool let through": ('enabled_tools = ["mission_plan"]', 'enabled_tools = ["mission_plan", "roadmap"]'),
        "another tool approved": ("[mcp_servers.joyfillia.tools.mission_plan]", '[mcp_servers.joyfillia.tools.roadmap]\napproval_mode = "approve"\n\n[mcp_servers.joyfillia.tools.mission_plan]'),
        "every tool approved": ("required = true", 'required = true\ndefault_tools_approval_mode = "approve"'),
        "another server file": ("plan_session_server.py", "plan_board_server.py"),
        "not waited for": ("required = true", "required = false"),
        "another variable passed on": ('"JOYFILLIA_BOARD_TASK"]', '"JOYFILLIA_BOARD_TASK", "OPENAI_API_KEY"]'),
        "another program": ("[mcp_servers.joyfillia]\ncommand = ", '[mcp_servers.joyfillia]\ncommand = "C:/other/python.exe"\nx_was = '),
        "something more": ("required = true", "required = true\ncwd = \"C:/\""),
    }[change]
    assert old in text
    (plan.own_folder(addon_folder) / "config.toml").write_text(text.replace(old, new, 1), encoding="utf-8")

    assert plan.shut_in(addon_folder) is False


def test_the_server_named_in_the_settings_but_gone_from_the_data_folder_is_not_shut_in(installed):
    """Send back 1, item 1 (review 028, finding 1). The program waits for a required server; one whose
    file is gone cannot start, and every Session would fail with the engine's own error. Not shut in:
    the turn is stopped with Joyfillia's words, and putting the Agent on the plan again writes the
    settings without the entry."""
    addon_folder, server = installed
    plan.write_settings(addon_folder)
    assert plan.shut_in(addon_folder) is True
    server.unlink()

    assert plan.shut_in(addon_folder) is False
    plan.write_settings(addon_folder)
    assert plan.shut_in(addon_folder) is True


def test_no_helper_runs_on_the_plan_so_none_reaches_the_server():
    """Send back 1, item 3 (review 028, finding 3). The server cannot tell a Helper from its parent: both
    would hand the program the same folder and Session. So no Helper may run on the plan. A Helper is
    started by `delegate_task` and runs on the plan only as an Agent on the plan does
    (`model.openai_runtime`, provider openai). An Agent on the plan is never offered `delegate_task`: the
    engine's server for the plan does not carry it. An Agent on a key has no `openai_runtime` and is never
    on provider openai, so its Helper, which takes its provider and settings, is never on the plan."""
    from agent.transports.hermes_tools_mcp_server import EXPOSED_TOOLS

    assert "delegate_task" not in EXPOSED_TOOLS
    settings: dict = {}
    plan.to_plan(settings)
    assert plan.to_key(settings, {"provider": "anthropic", "default": "a model", "openai_runtime": plan.RUNTIME})
    assert "openai_runtime" not in settings["model"] and settings["model"]["provider"] != plan.PROVIDER
    plan.to_plan(settings)
    assert not plan.to_key(settings, {"provider": plan.PROVIDER, "default": "a model"})


# ── through the real program: a Session, a board Task, a folder without the server ──

needs_program = pytest.mark.skipif(__import__("shutil").which("codex") is None, reason="the plan's program is not on this computer")


class FakeModel:
    """A model endpoint on this computer, as brief 022's offline check: it keeps the tools the program
    offered in its first request and the tool outputs it was sent, and answers the first request with a
    call to `mission_plan` (when `plan` is given) or a plain message."""

    def __init__(self, plan: dict | None = None):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        self.first_tools: list | None = None
        self.outputs: list[str] = []
        model = self

        def sse(events: list[dict]) -> bytes:
            return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
                if model.first_tools is None:
                    model.first_tools = body.get("tools", [])
                given = [i.get("output") for i in body.get("input", []) if isinstance(i, dict) and i.get("type") == "function_call_output"]
                model.outputs.extend(str(out) for out in given)
                if plan is not None and not given:
                    item = {"type": "function_call", "namespace": "mcp__joyfillia", "name": "mission_plan",
                            "arguments": json.dumps(plan), "call_id": "c1"}
                else:
                    item = {"type": "message", "role": "assistant", "id": "m1", "content": [{"type": "output_text", "text": "finished"}]}
                usage = {"input_tokens": 1, "input_tokens_details": None, "output_tokens": 1, "output_tokens_details": None, "total_tokens": 2}
                data = sse([
                    {"type": "response.created", "response": {"id": "r1"}},
                    {"type": "response.output_item.done", "item": item},
                    {"type": "response.completed", "response": {"id": "r1", "usage": usage}},
                ])
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def offered(self) -> dict[str, list[str]]:
        """The tools of the first request, by namespace ('' for the program's own)."""
        found: dict[str, list[str]] = {}
        for tool in self.first_tools or []:
            if tool.get("type") == "namespace":
                found[tool.get("name")] = sorted(t.get("name") for t in tool.get("tools", []))
            else:
                found.setdefault("", []).append(tool.get("name") or tool.get("type"))
        return found

    def close(self) -> None:
        self.server.shutdown()


@pytest.fixture
def program(served, monkeypatch):
    """The plan's program, started through Joyfillia's starter by the engine's own session code, with
    Joyfillia's settings for the data folder of `served` and a model on this computer. Gives
    `launch(model, home, *, board_task)` -> (seconds to start, the turn's result)."""
    from agent.transports.codex_app_server_session import CodexAppServerSession

    root, _call = served
    addon_folder = root / "joybot"
    repo = str(Path(__file__).resolve().parents[2])
    monkeypatch.setenv("PYTHONPATH", repo)  # the engine's writer passes it on to its own server, as here
    work = root / "Bakery"
    work.mkdir()
    monkeypatch.setenv("JOYFILLIA_J026_MODEL_KEY", "not a key")
    for key in ("HERMES_SESSION_ID", FLAG, "HERMES_KANBAN_TASK"):
        monkeypatch.delenv(key, raising=False)
    sessions: list = []

    def launch(model: FakeModel, home: Path, *, board_task: bool = False):
        folder = plan.write_settings(addon_folder)
        starter = plan.plan_starter(addon_folder)
        with open(folder / "config.toml", "a", encoding="utf-8") as settings:
            settings.write(
                f'\n[model_providers.mock]\nname = "mock"\nbase_url = "http://127.0.0.1:{model.port}/v1"\n'
                'wire_api = "responses"\nenv_key = "JOYFILLIA_J026_MODEL_KEY"\n'
            )
        monkeypatch.setenv("HERMES_HOME", str(home))
        monkeypatch.setenv("HERMES_SESSION_ID", "s-026-real")
        if board_task:
            monkeypatch.setenv(FLAG, "1")
        session = CodexAppServerSession(
            cwd=str(work), codex_bin=starter, codex_home=str(folder), model="mock-model", model_provider="mock",
        )
        sessions.append(session)
        started = time.monotonic()
        session.ensure_started()  # the engine's own 15 s limit on thread/start applies here
        took = time.monotonic() - started
        return took, session.run_turn("Plan Mission 1.", turn_timeout=180)

    yield launch
    for session in sessions:
        session.close()


@needs_program
def test_a_plan_session_sees_mission_plan_and_hands_over_the_plan_through_the_program(served, program):
    root, _call = served
    model = FakeModel(plan=PLAN)
    try:
        took, turn = program(model, root / "profiles" / "stella")
    finally:
        model.close()

    assert turn.error is None, turn.error
    assert model.offered().get("mcp__joyfillia") == ["mission_plan"]
    assert took < 15
    assert part("mission_books").ACCEPTED in model.outputs[0]
    mission, tasks = _mission(root)
    assert mission.state == "working" and mission.lead_session == "s-026-real" and len(tasks) >= 2


@needs_program
def test_a_board_tasks_launch_offers_no_mission_plan_and_starts_inside_the_limit(served, program):
    root, _call = served
    model = FakeModel()
    try:
        took, turn = program(model, root / "profiles" / "keza", board_task=True)
    finally:
        model.close()

    assert turn.error is None, turn.error
    offered = model.offered()
    assert "mission_plan" not in json.dumps(offered)
    assert offered.get("mcp__hermes_tools") == ["kanban_block", "kanban_complete"]
    assert took < 15, f"both required servers must answer inside the engine's 15 s; the start took {took:.1f} s"


@needs_program
def test_without_the_server_installed_a_plan_session_works_as_before(served, program):
    root, _call = served
    (root / "plugins" / "joybot" / "plan_session_server.py").unlink()
    model = FakeModel()
    try:
        _took, turn = program(model, root / "profiles" / "frank")
    finally:
        model.close()

    assert turn.error is None, turn.error
    assert turn.final_text == "finished"
    assert "mcp__joyfillia" not in model.offered()
    assert "joyfillia" not in _settings(root / "joybot")["mcp_servers"]


@needs_program
def test_a_server_that_does_not_answer_stops_the_session_inside_the_limit_before_the_model_is_asked(served, program):
    """Send back 1, item 1 (review 028): the brief's slow server. The program waits for a required server
    for `startup_timeout_sec`, inside the engine's 15 s, and then the Session does not start: it fails
    closed, and the model is never asked without the server's tool."""
    root, _call = served
    (root / "plugins" / "joybot" / "plan_session_server.py").write_text("import time\ntime.sleep(40)\n", encoding="utf-8")
    model = FakeModel()
    started = time.monotonic()
    try:
        with pytest.raises(Exception):  # the engine's own error, whatever its type
            program(model, root / "profiles" / "stella")
        took = time.monotonic() - started
    finally:
        model.close()

    assert took < 20, f"the Session must give up inside the engine's limit; it took {took:.1f} s"
    assert model.first_tools is None, "the model was asked without the server's tool"


# ── slice 4: Agents already on the plan get the server when the app attaches them ──

from test_api import api, client, thinking_on_a_key  # client is a fixture


def _on_the_plan(home: Path) -> None:
    import hermes_yaml as yaml

    home.mkdir(parents=True)
    model = {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server"}
    (home / "config.yaml").write_text(yaml.safe_dump({"model": model}), encoding="utf-8")


def _attach_with(root: Path, source: Path, monkeypatch) -> dict:
    attach, api_plan = api._part("attach"), api._part("plan")
    attach.place_copy(source, root / "plugins" / "joybot")
    monkeypatch.setattr(attach, "write_agent_settings", lambda home: False)
    monkeypatch.setattr(attach, "write_company_settings", lambda home, *, memory_gb: False)
    monkeypatch.setattr(api_plan, "plan_starter_or_none", lambda folder: str(folder / "plans" / "plan.cmd"))
    return api_plan


def test_attaching_writes_the_plan_settings_again_with_the_server_and_keeps_the_lock(client, root, source, monkeypatch):
    api_plan = _attach_with(root, source, monkeypatch)
    _on_the_plan(root / "profiles" / "stella")
    api_plan.write_settings(root / "joybot", lock=api_plan.READS_ONLY)  # as an earlier version left it
    (root / "plugins" / "joybot" / "plan_session_server.py").unlink()
    api_plan.write_settings(root / "joybot", lock=api_plan.READS_ONLY)
    assert "joyfillia" not in _settings(root / "joybot")["mcp_servers"]
    api._part("attach").place_copy(source, root / "plugins" / "joybot")

    assert client.post("/agents/attach").status_code == 200

    kept = _settings(root / "joybot")
    assert sorted(kept["mcp_servers"]) == ["hermes-tools", "joyfillia"]
    assert kept["default_permissions"] == api_plan.READS_ONLY
    assert api_plan.shut_in(root / "joybot") is True


def test_attaching_with_nobody_on_the_plan_writes_no_plan_settings(client, root, source, monkeypatch):
    _attach_with(root, source, monkeypatch)
    thinking_on_a_key(root, "frank")

    assert client.post("/agents/attach").status_code == 200

    assert not (api._part("plan").own_folder(root / "joybot") / "config.toml").exists()
