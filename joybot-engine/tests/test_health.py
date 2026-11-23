"""Memory in use, and the report to copy (stage 7, phase 5, brief 110).

`health.py` reads the memory of the app, the engine and each Agent's program, and makes the report
from named fields only. Log lines join it only on the Owner's press, after the engine's own removal
with `force=True` and the key check. Every key here is made up at test time; nothing here prints or
keeps the process environment, and no real data folder is read.
"""

from __future__ import annotations

import secrets
import socket
from pathlib import Path

import pytest
from conftest import part
from test_mission_api import load_api, serve

health = part("health")
store_part = part("store")

MB = 1024 * 1024


def made_up_key() -> str:
    """A key of a shape the key check knows, made for this run."""
    return "sk-ant-api03-" + secrets.token_urlsafe(48)


def proc(pid, ppid, name, argv=(), rss=0, readable=True):
    return health.Proc(pid=pid, ppid=ppid, name=name, argv=tuple(argv), rss=rss if readable else None)


@pytest.fixture
def data(root, monkeypatch) -> Path:
    """A data folder with the Chief of Staff and two more Agents hired."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    for agent in ("frank", "stella"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    return root


def a_computer(*extra):
    """The app (pid 10) with two helpers, the engine (pid 20, this process) with a child, and the
    programs of two Agents started by the app."""
    return [
        proc(1, 0, "init", ["/sbin/init"], 1 * MB),
        proc(10, 1, "Joyfillia.exe", ["C:/Program Files/Joyfillia/Joyfillia.exe"], 300 * MB),
        proc(11, 10, "Joyfillia.exe", ["Joyfillia.exe", "--type=renderer"], 400 * MB),
        proc(12, 10, "Joyfillia.exe", ["Joyfillia.exe", "--type=gpu-process"], 120 * MB),
        proc(20, 10, "python.exe", ["python.exe", "-m", "hermes_cli.main", "dashboard"], 380 * MB),
        proc(21, 20, "node.exe", ["node.exe", "tool.js"], 30 * MB),
        proc(30, 10, "hermes.exe", ["C:/x/hermes.exe", "--profile", "stella", "gateway", "run"], 300 * MB),
        proc(31, 30, "git.exe", ["git.exe", "status"], 10 * MB),
        proc(40, 10, "python.exe", ["python.exe", "-m", "hermes_cli.main", "-p", "frank", "gateway", "run"], 290 * MB),
        *extra,
    ]


# ── memory in use ────────────────────────────────────────────────────────────


def test_memory_is_counted_for_the_app_the_engine_and_each_agent(data):
    memory = health.memory_in_use(data, processes=a_computer(), me=20, total=16 * 1024 * MB)

    assert memory.app == 820 * MB
    assert memory.engine == 410 * MB
    assert {agent.id: agent.bytes for agent in memory.agents} == {"stella": 310 * MB, "frank": 290 * MB}
    assert memory.in_use == 1830 * MB
    assert memory.total == 16 * 1024 * MB


def test_a_program_that_names_no_hired_agent_is_not_an_agent(data):
    stranger = proc(50, 10, "hermes.exe", ["hermes.exe", "--profile", "nobody", "gateway"], 99 * MB)
    lookalike = proc(51, 1, "vim", ["vim", "hermes-notes.txt", "-p", "frank"], 77 * MB)

    memory = health.memory_in_use(data, processes=a_computer(stranger, lookalike), me=20, total=None)

    assert {agent.id for agent in memory.agents} == {"stella", "frank"}
    assert memory.app == (820 + 99) * MB  # the app's child, not an Agent's
    assert memory.total is None


def test_a_figure_that_cannot_be_read_is_not_read_never_guessed(data):
    processes = [
        proc(5, 1, "bash", ["bash"], 5 * MB),
        proc(20, 5, "python", ["python", "-m", "hermes_cli.main", "dashboard"], readable=False),
        proc(30, 1, "hermes", ["hermes", "-p", "frank", "gateway"], readable=False),
    ]

    memory = health.memory_in_use(data, processes=processes, me=20, total=8 * 1024 * MB)

    assert memory.app is None  # a shell started the engine: no app to count
    assert memory.engine is None
    assert memory.agents == (health.AgentMemory("frank", None),)
    assert memory.in_use is None


def test_memory_is_read_from_this_computer_without_the_fakes(data):
    memory = health.memory_in_use(data)

    assert memory.engine is None or memory.engine > 0
    assert memory.total is None or memory.total > 0


# ── the report, without the press ────────────────────────────────────────────


def test_the_report_holds_named_fields(data):
    report = health.make_report(data, memory=health.memory_in_use(data, processes=a_computer(), me=20, total=16 * 1024 * MB))

    for field in ("Joyfillia add-on:", "Engine:", "Python:", "System:", "Memory in use:", "Light mode:", "Agents hired: 3"):
        assert field in report.text
    assert "Agent 1: 310 MB" in report.text
    assert "stella" not in report.text.lower() and "frank" not in report.text.lower()
    assert report.log_lines == 0


def test_without_the_press_no_log_line_memory_or_conversation_is_in_it(data):
    key = made_up_key()
    (data / "logs").mkdir()
    (data / "logs" / "errors.log").write_text(
        f"ERROR tool failed: The meeting with Dr. Ada is on Friday\nWARNING key={key}\n", encoding="utf-8"
    )
    (data / "logs" / "agent.log").write_text("INFO user said: my secret plan for the bakery\n", encoding="utf-8")
    store = store_part.BrainStore(data / "joybot")
    try:
        store.record(
            text="The Owner's daughter is called Rosalind", layer="company", workspace_id=None,
            recorded_by="owner", stated_by_owner=True, source_kind="owner",
        )
    finally:
        store.close()

    text = health.make_report(data).text

    assert key not in text
    for words in ("Dr. Ada", "Friday", "bakery", "Rosalind", "tool failed"):
        assert words not in text


def test_the_report_is_made_with_every_network_call_failing(data, monkeypatch):
    def refuse(*args, **kwargs):
        raise OSError("no network in this test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)

    report = health.make_report(data, with_logs=True)

    assert "Joyfillia add-on:" in report.text


def test_a_value_it_cannot_understand_is_not_read(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_version", lambda: "0.1\nkey=" + made_up_key())

    text = health.make_report(data).text

    assert "Engine: not read" in text


# ── the report, with the press ───────────────────────────────────────────────


def write_log(data: Path, lines: list[str]) -> None:
    (data / "logs").mkdir(exist_ok=True)
    (data / "logs" / "errors.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


def switch_redaction_off(data: Path, monkeypatch) -> None:
    (data / "config.yaml").write_text("security:\n  redact_secrets: false\n", encoding="utf-8")
    monkeypatch.setenv("HERMES_REDACT_SECRETS", "false")
    import agent.redact

    monkeypatch.setattr(agent.redact, "_REDACT_ENABLED", False)


def test_with_the_press_the_last_lines_are_in_it(data):
    write_log(data, [f"WARNING line {number}" for number in range(300)])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 200
    assert "WARNING line 299" in report.text and "WARNING line 100" in report.text
    assert "WARNING line 99\n" not in report.text


def test_with_the_press_a_planted_key_is_not_in_it_with_redaction_off_in_config(data, monkeypatch):
    switch_redaction_off(data, monkeypatch)
    key = made_up_key()
    write_log(data, ["WARNING start", f"ERROR call failed with {key}", "WARNING end"])

    report = health.make_report(data, with_logs=True)

    assert key not in report.text
    assert key[-24:] not in report.text
    assert "WARNING start" in report.text and "WARNING end" in report.text
    print("\n".join(report.text.splitlines()[-6:]))


def test_the_key_check_holds_when_the_engine_removal_lets_a_key_through(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text)
    key = made_up_key()
    write_log(data, ["WARNING start", f"ERROR call failed with {key}", "WARNING end"])

    report = health.make_report(data, with_logs=True)

    assert key not in report.text
    assert report.log_lines == 2
    assert any("Looks like a key." in sentence for sentence in report.left_out)
    assert "WARNING end" in report.text


def test_every_line_is_left_out_when_the_engine_removal_cannot_run(data, monkeypatch):
    def broken(text):
        raise RuntimeError("no removal")

    monkeypatch.setattr(health, "_engine_removal", broken)
    write_log(data, ["WARNING harmless"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 0
    assert "WARNING harmless" not in report.text
    assert report.left_out == (health.SENTENCES["not-cleaned"],)


def test_a_finding_without_a_line_leaves_out_every_line(data, monkeypatch):
    scan = part("secretscan")

    def too_slow(name, text, vault_match=None):
        return (scan.Finding(name, "", 0, "too-slow", False, "too-slow"),)

    monkeypatch.setattr(scan, "check_text", too_slow)
    write_log(data, ["WARNING harmless"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 0
    assert "WARNING harmless" not in report.text


def test_an_overlong_line_is_left_out_whole_never_cut(data):
    write_log(data, ["WARNING short", "x" * 5000])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 1
    assert "xxxx" not in report.text
    assert report.left_out == ("1 line left out: " + health.SENTENCES["too-long"],)


def test_no_log_yet_is_said_in_plain_words(data):
    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 0
    assert report.left_out == (health.SENTENCES["no-log"],)


# ── the doors ────────────────────────────────────────────────────────────────


@pytest.fixture
def api(data):
    return serve(load_api("health_api_under_test"))


def test_the_door_gives_memory_in_use(api):
    answer = api.get("/health/memory")

    assert answer.status_code == 200
    body = answer.json()
    assert set(body) >= {"app", "engine", "agents", "in_use", "total"}


def test_the_door_gives_the_report_and_log_lines_only_when_asked(api, data, monkeypatch):
    switch_redaction_off(data, monkeypatch)
    key = made_up_key()
    write_log(data, ["WARNING seen", f"ERROR {key}"])

    without = api.get("/health/report").json()
    with_logs = api.get("/health/report", params={"logs": "true"}).json()

    assert "WARNING seen" not in without["text"] and without["log_lines"] == 0
    assert "WARNING seen" in with_logs["text"]
    assert key not in without["text"] + with_logs["text"] + " ".join(with_logs["left_out"])


# ── no part of a key reaches the report (ruling of the orchestrator, brief 110) ──


def _removal_on(data, monkeypatch):
    pass


def _removal_off_in_config(data, monkeypatch):
    switch_redaction_off(data, monkeypatch)


def _removal_does_nothing(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text)


@pytest.mark.parametrize("removal", [_removal_on, _removal_off_in_config, _removal_does_nothing], ids=["on", "off", "nothing"])
def test_no_end_of_a_planted_key_is_in_the_report(data, monkeypatch, removal):
    removal(data, monkeypatch)
    write_log(data, ["WARNING start", "WARNING end"])
    baseline = health.make_report(data, with_logs=True).text
    key = made_up_key()
    while key[-4:] in baseline or key[-4:].lower() in baseline.lower():
        key = made_up_key()
    write_log(data, ["WARNING start", f"ERROR call failed with {key} after 3 tries", "WARNING end"])

    text = health.make_report(data, with_logs=True).text

    assert key[:6] not in text
    assert key[-4:] not in text
    assert "WARNING start" in text and "WARNING end" in text


def test_a_removed_key_is_written_as_plain_words(data):
    key = made_up_key()
    write_log(data, [f"ERROR call failed with {key} after 3 tries"])

    report = health.make_report(data, with_logs=True)

    assert "ERROR call failed with [a key was removed] after 3 tries" in report.text
    assert report.log_lines == 1


def test_a_line_the_removal_changed_in_a_way_that_cannot_be_placed_is_left_out(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text.replace("WARNING b", "WARNING b "))
    write_log(data, ["WARNING a", "WARNING b", "WARNING c"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 2
    assert "WARNING b" not in report.text
    assert report.left_out == ("1 line left out: " + health.SENTENCES["not-placed"],)


def test_lines_are_all_left_out_when_the_removal_changes_their_count(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text.replace("\n", " ", 1))
    write_log(data, ["WARNING a", "WARNING b"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 0
    assert report.left_out == (health.SENTENCES["not-checked"],)
