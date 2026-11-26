"""Memory in use, and the report to copy (stage 7, phase 5, brief 110).

`health.py` reads the memory of the app, the engine and each Agent's program, and makes the report
from named fields only. Log lines join it only on the Owner's press, after the engine's own removal
with `force=True` and the key check. Every key here is made up at test time; nothing here prints or
keeps the process environment, and no real data folder is read.
"""

from __future__ import annotations

import os
import random
import secrets
import socket
import stat
import string
import sys
import time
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


# Brief 140: the real app's report said "Engine: 0.0.0" (the engine's placeholder when it has no install stamp)
# and had no line for the app's own version, which the app hands the add-on (`online.py`).


@pytest.mark.parametrize("placeholder", ["0.0.0", "0.0.0-dev", "0.0.0+local"])
def test_a_placeholder_version_is_never_shown_as_a_version(data, monkeypatch, placeholder):
    monkeypatch.setattr(health, "_engine_version", lambda: placeholder)
    monkeypatch.setenv("JOYFILLIA_APP_VERSION", placeholder)

    text = health.make_report(data).text

    assert "Engine: not read" in text
    assert "Joyfillia app: run from source" in text  # brief 166: the app's package stand-in is a run from source
    assert "0.0.0" not in text


# Brief 166, fault 7: on a run from source the report still said "not read" for both. The engine's own identity
# (`hermes_cli.version_info`) knows the release a source checkout is at; the app hands its package's stand-in.


class _Identity:
    def __init__(self, source: str, base: str) -> None:
        self.source, self.base_version = source, base


def test_a_run_from_source_shows_the_engine_s_release_and_says_so(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_stamp", lambda: "0.0.0")
    monkeypatch.setattr(health, "_engine_identity", lambda: _Identity("git", "0.23.1"))
    monkeypatch.setenv("JOYFILLIA_APP_VERSION", "0.0.0")

    text = health.make_report(data).text.splitlines()

    assert "Engine: 0.23.1 (run from source)" in text
    assert "Joyfillia app: run from source" in text


def test_a_stamped_engine_shows_its_stamp_and_an_unknown_one_is_not_read(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_identity", lambda: _Identity("git", "0.23.1"))
    monkeypatch.setattr(health, "_engine_stamp", lambda: "0.24.0")
    assert "Engine: 0.24.0" in health.make_report(data).text.splitlines()

    monkeypatch.setattr(health, "_engine_stamp", lambda: "0.0.0")
    monkeypatch.setattr(health, "_engine_identity", lambda: _Identity("unknown", "unknown"))
    assert "Engine: not read" in health.make_report(data).text.splitlines()


def test_the_engine_s_version_is_its_stamp_s_and_the_app_s_the_one_it_handed(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_version", lambda: "0.23.1")
    monkeypatch.setenv("JOYFILLIA_APP_VERSION", "1.4.0")

    text = health.make_report(data).text.splitlines()

    assert "Engine: 0.23.1" in text
    assert "Joyfillia app: 1.4.0" in text


def test_the_app_s_version_is_not_read_when_the_app_did_not_hand_it(data, monkeypatch):
    monkeypatch.delenv("JOYFILLIA_APP_VERSION", raising=False)

    assert "Joyfillia app: not read" in health.make_report(data).text.splitlines()


def test_the_app_s_version_is_not_read_when_another_layer_names_it(data, monkeypatch):
    monkeypatch.setenv("JOYFILLIA_APP_VERSION", "1.4.0")
    (data / ".env").write_text("JOYFILLIA_APP_VERSION=9.9.9\n", encoding="utf-8")

    text = health.make_report(data).text

    assert "Joyfillia app: not read" in text and "9.9.9" not in text and "1.4.0" not in text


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
    write_log(data, ["WARNING start", "INFO beside", f"ERROR call failed with {key}", "INFO beside", "WARNING end"])

    report = health.make_report(data, with_logs=True)

    assert key not in report.text
    assert key[-24:] not in report.text
    assert "WARNING start" in report.text and "WARNING end" in report.text
    print("\n".join(report.text.splitlines()[-6:]))


def test_the_key_check_holds_when_the_engine_removal_lets_a_key_through(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text)
    key = made_up_key()
    write_log(data, ["WARNING start", "INFO beside", f"ERROR call failed with {key}", "INFO beside", "WARNING end"])

    report = health.make_report(data, with_logs=True)

    assert key not in report.text
    assert report.log_lines == 2  # the key's line and the two beside it are left out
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
    write_log(data, ["WARNING seen", "INFO beside", f"ERROR {key}"])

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
    write_log(data, ["WARNING start", "INFO beside", f"ERROR call failed with {key} after 3 tries", "INFO beside", "WARNING end"])

    text = health.make_report(data, with_logs=True).text

    assert key[:6] not in text
    assert key[-4:] not in text
    assert "WARNING start" in text and "WARNING end" in text


def test_a_record_the_removal_changed_is_left_out_whole_never_shown_in_part(data):
    key = made_up_key()
    write_log(data, ["INFO a", "INFO b", f"ERROR call failed with {key} after 3 tries", "  at the third try", "INFO c", "INFO d"])

    report = health.make_report(data, with_logs=True)

    assert "call failed" not in report.text and "third try" not in report.text
    assert "| INFO a" in report.text and "| INFO d" in report.text
    assert set(report.left_out) == {
        "1 line left out: " + health.SENTENCES["removed"],
        "3 lines left out: " + health.SENTENCES["beside"],
    }


def test_any_change_by_the_removal_leaves_out_its_record_and_the_records_beside(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text.replace("WARNING b", "WARNING b "))
    write_log(data, ["WARNING a", "WARNING b", "WARNING c", "WARNING d"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 1
    assert "| WARNING d" in report.text
    assert set(report.left_out) == {
        "1 line left out: " + health.SENTENCES["removed"],
        "2 lines left out: " + health.SENTENCES["beside"],
    }


def test_lines_are_all_left_out_when_the_removal_changes_their_count(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text.replace("\n", " ", 1))
    write_log(data, ["WARNING a", "WARNING b"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 0
    assert report.left_out == (health.SENTENCES["not-checked"],)


# ── send-back 1 of the review (brief 115) ────────────────────────────────────


BREAKS = {
    "lf": "\n", "cr": "\r", "crlf": "\r\n", "vt": "\x0b", "ff": "\x0c", "fs": "\x1c", "gs": "\x1d",
    "rs": "\x1e", "nel": "\x85", "ls": "\u2028", "ps": "\u2029",
}


def key61() -> str:
    """A made-up key of 61 characters, of a shape the key check knows."""
    pick = random.SystemRandom()
    return "sk-ant-api03-" + "".join(pick.choice(string.ascii_letters + string.digits) for _ in range(48))


def no_piece_of(key: str, text: str, size: int = 8) -> None:
    for at in range(len(key) - size + 1):
        assert key[at:at + size] not in text, f"a piece of the key at {at} is in the report"


def write_raw(data: Path, text: str) -> None:
    (data / "logs").mkdir(exist_ok=True)
    (data / "logs" / "errors.log").write_bytes(text.encode("utf-8"))


SPREAD = ["INFO a", "INFO b", "INFO c", "INFO d"]


# 1. a key over several lines


@pytest.mark.parametrize("pieces", [2, 3])
@pytest.mark.parametrize("brk", list(BREAKS), ids=list(BREAKS))
def test_a_key_split_over_lines_leaves_no_piece_in_the_report(data, pieces, brk):
    key = key61()
    cut = [key[:30], key[30:]] if pieces == 2 else [key[:20], key[20:40], key[40:]]
    middle = f"ERROR call failed with {BREAKS[brk].join(cut)} after 3 tries"
    write_raw(data, "\n".join([*SPREAD, middle, *SPREAD]) + "\n")

    text = health.make_report(data, with_logs=True).text

    no_piece_of(key, text)
    assert "| INFO a" in text  # lines far from the key stay


@pytest.mark.parametrize("brk", list(BREAKS), ids=list(BREAKS))
def test_a_split_key_the_engine_and_the_line_check_both_miss_is_found_joined(data, monkeypatch, brk):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text)
    key = key61()
    cut = [key[:12], key[12:30], key[30:45], key[45:]]  # no piece a key check knows alone
    write_raw(data, "\n".join([*SPREAD, *[f"{piece}" for piece in cut], *SPREAD]).replace("\n" + cut[1], BREAKS[brk] + cut[1]) + "\n")

    text = health.make_report(data, with_logs=True).text

    no_piece_of(key, text)


def test_the_lines_beside_a_changed_line_are_left_out_and_counted(data):
    key = made_up_key()
    write_log(data, ["INFO far", "INFO before", f"ERROR {key}", "INFO after", "INFO far too"])

    report = health.make_report(data, with_logs=True)

    assert "INFO before" not in report.text and "INFO after" not in report.text
    assert "| INFO far" in report.text and "| INFO far too" in report.text
    assert "2 lines left out: " + health.SENTENCES["beside"] in report.left_out


# 2. plain passwords


@pytest.mark.parametrize("line", [
    "ERROR password=hunter22xy",
    "ERROR token=abc123def456",
    "WARNING secret=s3cr3tvalue",
    "ERROR passwd=letmein99",
    "ERROR pwd=letmein99",
    "ERROR the password is hunter22xy",
    "ERROR login failed for bob with Passphrase: correct horse",
    "WARNING api key: zz-123-yy",
    "ERROR Authorization: Basic Ym9iOmh1bnRlcjI=",
    "ERROR credential=bob:hunter2",
], ids=["password", "token", "secret", "passwd", "pwd", "password-is", "passphrase", "api-key", "authorization", "credential"])
def test_a_line_naming_a_secret_with_a_value_is_left_out_whole(data, monkeypatch, line):
    switch_redaction_off(data, monkeypatch)
    write_log(data, ["INFO a", "INFO b", line, "INFO c", "INFO d"])

    report = health.make_report(data, with_logs=True)

    assert line.split()[-1] not in report.text
    assert line not in report.text
    assert "| INFO a" in report.text


def test_a_bare_secret_after_the_word_secret_is_left_out(data, monkeypatch):
    switch_redaction_off(data, monkeypatch)
    value = "".join(random.SystemRandom().choice(string.ascii_letters + string.digits + "/+") for _ in range(40))
    write_log(data, ["INFO a", f"WARNING aws secret {value}", "INFO b"])

    text = health.make_report(data, with_logs=True).text

    no_piece_of(value, text)


# 3. places and names


def test_the_data_folder_home_and_user_name_are_written_as_places(data, monkeypatch):
    monkeypatch.setattr(health, "_home", lambda: r"C:\Users\Alice Smith")
    monkeypatch.setattr(health, "_user_names", lambda: ("Alice Smith", "alices"))
    monkeypatch.setattr(health, "_short_form", lambda path: r"C:\Users\ALICES~1" if "Alice" in path else path)
    folder = str(data)
    write_log(data, [
        r"ERROR cannot read C:\Users\Alice Smith\Documents\recipes.docx",
        "ERROR cannot read c:/users/alice smith/Documents/b.txt",
        r"ERROR cannot read C:\Users\ALICES~1\x.txt",
        f"ERROR cannot read {folder}/joybot/store.db",
        f"ERROR cannot read {folder.upper()}/joybot/store.db",
        "INFO signed in as ALICE SMITH (alices)",
    ])

    text = health.make_report(data, with_logs=True).text

    assert "| ERROR cannot read <home>\\Documents\\recipes.docx" in text
    assert "| ERROR cannot read <home>/Documents/b.txt" in text
    assert "| ERROR cannot read <home>\\x.txt" in text
    assert text.count("| ERROR cannot read <data>/joybot/store.db") == 2
    assert "| INFO signed in as <user> (<user>)" in text
    for name in ("Alice", "alice", "ALICE", "alices", folder):
        assert name not in text


# 4. the forced removal and the last scan


def test_the_engines_removal_is_forced_on_with_its_switch_off(data, monkeypatch):
    switch_redaction_off(data, monkeypatch)
    value = "Zq8" + secrets.token_hex(10)

    assert value not in health._engine_removal(f"DB_PASSWORD={value}")
    write_log(data, ["INFO a", f"DB_PASSWORD={value}", "INFO b"])
    assert value not in health.make_report(data, with_logs=True).text


def test_the_last_scan_holds_when_a_field_gives_a_key(data, monkeypatch):
    key = made_up_key()
    monkeypatch.setattr(health, "_plain", lambda value: str(value))
    monkeypatch.setattr(health, "_engine_version", lambda: key)

    text = health.make_report(data).text

    assert key not in text
    assert key[:6] not in text


# 5. links


def test_a_logs_folder_that_is_a_link_is_refused(data, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "errors.log").write_text("WARNING from elsewhere\n", encoding="utf-8")
    try:
        os.symlink(elsewhere, data / "logs", target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not let a test make a link")

    report = health.make_report(data, with_logs=True)

    assert "from elsewhere" not in report.text
    assert report.left_out == (health.SENTENCES["not-plain"],)


def test_a_log_that_is_a_link_is_refused(data, tmp_path):
    (tmp_path / "other.log").write_text("WARNING from elsewhere\n", encoding="utf-8")
    (data / "logs").mkdir()
    try:
        os.symlink(tmp_path / "other.log", data / "logs" / "errors.log")
    except OSError:
        pytest.skip("this computer does not let a test make a link")

    report = health.make_report(data, with_logs=True)

    assert "from elsewhere" not in report.text
    assert report.left_out == (health.SENTENCES["not-plain"],)


def test_a_log_with_a_second_hard_link_is_refused(data, tmp_path):
    write_log(data, ["WARNING shared"])
    os.link(data / "logs" / "errors.log", tmp_path / "second-name.log")

    report = health.make_report(data, with_logs=True)

    assert "WARNING shared" not in report.text
    assert report.left_out == (health.SENTENCES["not-plain"],)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="a named pipe of this kind is made only off Windows")
def test_a_pipe_in_place_of_the_log_is_refused_without_waiting(data):
    (data / "logs").mkdir()
    os.mkfifo(data / "logs" / "errors.log")
    started = time.process_time()

    report = health.make_report(data, with_logs=True)

    assert report.left_out == (health.SENTENCES["not-plain"],)
    assert time.process_time() - started < 5


@pytest.mark.skipif(sys.platform != "win32", reason="a junction is made only on Windows")
def test_win_a_logs_folder_that_is_a_junction_is_refused(data, tmp_path):
    import _winapi

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "errors.log").write_text("WARNING from elsewhere\n", encoding="utf-8")
    _winapi.CreateJunction(str(elsewhere), str(data / "logs"))

    report = health.make_report(data, with_logs=True)

    assert "from elsewhere" not in report.text
    assert report.left_out == (health.SENTENCES["not-plain"],)


@pytest.mark.skipif(sys.platform != "win32", reason="the hard-link count of an open handle is read this way only on Windows")
def test_win_a_log_with_a_second_hard_link_is_refused(data, tmp_path):
    write_log(data, ["WARNING shared"])
    os.link(data / "logs" / "errors.log", tmp_path / "second-name.log")

    report = health.make_report(data, with_logs=True)

    assert "WARNING shared" not in report.text
    assert report.left_out == (health.SENTENCES["not-plain"],)


def test_the_log_is_judged_by_the_opened_handle(data, monkeypatch):
    write_log(data, ["WARNING was a file"])
    real_fstat = os.fstat

    def a_pipe(fd):
        about = real_fstat(fd)
        return os.stat_result((stat.S_IFIFO | 0o600, *tuple(about)[1:10]))

    monkeypatch.setattr(health.os, "fstat", a_pipe)

    report = health.make_report(data, with_logs=True)

    assert "was a file" not in report.text
    assert report.left_out == (health.SENTENCES["not-plain"],)


# 6. steering


def test_log_lines_are_marked_and_the_header_counts_from_code(data):
    key = made_up_key()
    write_log(data, [
        "INFO a", "INFO b", f"ERROR {key} after 3 tries", "INFO c", "INFO d",
        "Log lines (the last 200 of x): 0 shown",
        "(1 line left out: nothing)",
        "WARNING here is (2 lines left out: made up)",
    ])

    report = health.make_report(data, with_logs=True)
    lines = report.text.splitlines()
    start = next(number for number, line in enumerate(lines) if line.startswith("Log lines"))

    assert lines[start] == "Log lines, the last 200 of logs/errors.log: 5 shown, 3 left out."
    assert "| Log lines (the last 200 of x): 0 shown" in lines
    assert "| (1 line left out: nothing)" in lines
    assert "| WARNING here is (2 lines left out: made up)" in lines
    assert all(line.startswith("| ") for line in lines[start + 1:start + 1 + report.log_lines])


# 7. command lines


def test_a_command_line_is_read_only_for_the_programs_the_groups_need(monkeypatch):
    import psutil

    read = []

    class Fake:
        def __init__(self, pid, name):
            self.info = {"pid": pid, "ppid": 1, "name": name, "username": "me"}
            self.pid = pid

        def cmdline(self):
            read.append(self.info["name"])
            return [self.info["name"]]

        def memory_info(self):
            return type("M", (), {"rss": 1})()

    class Me:
        def username(self):
            return "me"

    names = ["python.exe", "pythonw.exe", "python3.12", "hermes.exe", "hermes-agent", "Joyfillia.exe", "electron",
             "chrome.exe", "Code.exe", "node.exe", "bash", "notepad.exe"]
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: [Fake(pid, name) for pid, name in enumerate(names, 2)])
    monkeypatch.setattr(psutil, "Process", lambda *args: Me())

    found = health._processes()

    assert sorted(read) == sorted(["python.exe", "pythonw.exe", "python3.12", "hermes.exe", "hermes-agent"])
    assert {process.name: process.argv for process in found}["chrome.exe"] == ()


# 8. NFKC


def test_a_key_in_full_width_letters_is_not_in_the_report(data, monkeypatch):
    monkeypatch.setattr(health, "_engine_removal", lambda text: text)
    key = made_up_key()
    wide = "".join(chr(ord(char) + 0xFEE0) if "!" <= char <= "~" else char for char in key)
    write_log(data, ["INFO a", "INFO b", f"ERROR {wide}", "INFO c", "INFO d"])

    text = health.make_report(data, with_logs=True).text

    assert wide not in text and key not in text
    no_piece_of(key, text)


# ── send-back 2 (re-check of brief 115) ──────────────────────────────────────


def filler(kind: str) -> list[str]:
    """Lines between a key's head and its tail that open no record of the engine's log."""
    if kind == "one":
        return ["  while calling the provider"]
    if kind == "thirty":
        return [f"  .{number}" for number in range(30)]
    width = int(kind.removeprefix("gap"))
    return ["  " + ("words between " * 40)[: width - 2]]


@pytest.mark.parametrize("gap", ["one", "thirty", "gap100", "gap161", "gap400"])
def test_a_key_with_lines_between_its_head_and_tail_leaves_no_piece(data, gap):
    key = key61()
    write_log(data, [*SPREAD, f"ERROR call failed with {key[:20]}", *filler(gap), f"{key[20:]} after 3 tries", *SPREAD])

    text = health.make_report(data, with_logs=True).text

    no_piece_of(key, text)
    assert "| INFO a" in text


def test_a_log_with_no_line_that_opens_a_record_is_one_record(data):
    key = made_up_key()
    write_log(data, ["  first", "  second", f"  {key}", "  fourth"])

    report = health.make_report(data, with_logs=True)

    assert report.log_lines == 0
    assert "first" not in report.text and "fourth" not in report.text


def test_records_open_at_the_engines_time_stamp_or_level():
    lines = [
        "2026-11-23 18:00:01,234 WARNING gateway.run: one",
        "  continued",
        "Traceback (most recent call last):",
        "2026-11-23T18:00:02 ERROR two",
        "ERROR three",
        "CRITICAL four",
        "    more of four",
    ]

    assert health._records(lines) == [0, 0, 0, 1, 2, 3, 3]
    assert health._records(["  a", "  b"]) == [0, 0]


def test_a_short_user_name_inside_keys_never_cuts_them(data, monkeypatch):
    monkeypatch.setattr(health, "_home", lambda: "/home/ab")
    monkeypatch.setattr(health, "_user_names", lambda: ("ab",))
    memory = health.Memory(1, 1, (), 1)
    pick = random.SystemRandom()
    for _ in range(400):
        tail = "".join(pick.choice(string.ascii_letters + string.digits) for _ in range(46))
        at = pick.randrange(0, 47)
        key = "sk-ant-api03-" + tail[:at] + "ab" + tail[at:]
        write_log(data, ["INFO a", "INFO b", f"ERROR call failed with {key} in /home/ab/x", "INFO c", "INFO d"])

        text = health.make_report(data, with_logs=True, memory=memory).text

        no_piece_of(key[13:], text)


def test_a_name_shorter_than_four_letters_is_left_as_it_is(data, monkeypatch):
    monkeypatch.setattr(health, "_home", lambda: "/home/ab")
    monkeypatch.setattr(health, "_user_names", lambda: ("ab",))
    write_log(data, ["INFO read /home/ab/notes.txt for abby"])

    text = health.make_report(data, with_logs=True).text

    assert "| INFO read <home>/notes.txt for abby" in text


@pytest.mark.parametrize("line", [
    "ERROR key=zz123yy456",
    "ERROR private_key: MIIBVgIBADANBg",
    "ERROR privatekey=abcd1234",
    "ERROR sessionid=8f3a9c2e",
    "ERROR session: 8f3a9c2e",
    "ERROR cookie=sid%3Dabc",
    "ERROR pin=4821",
    "ERROR otp 492013",
    "ERROR bearer eyJhbGciOi",
], ids=["key", "private_key", "privatekey", "sessionid", "session", "cookie", "pin", "otp", "bearer"])
def test_more_names_with_a_value_leave_the_line_out(data, monkeypatch, line):
    switch_redaction_off(data, monkeypatch)
    write_log(data, ["INFO a", "INFO b", line, "INFO c", "INFO d"])

    text = health.make_report(data, with_logs=True).text

    assert line.split()[-1] not in text


def test_a_bare_aws_shaped_secret_anywhere_leaves_the_line_out(data, monkeypatch):
    switch_redaction_off(data, monkeypatch)
    pick = random.SystemRandom()
    value = "Ab9" + "".join(pick.choice(string.ascii_letters + string.digits + "/+") for _ in range(37))
    write_log(data, ["INFO a", "INFO b", f"WARNING upload refused, using {value} now", "INFO c", "INFO d"])

    text = health.make_report(data, with_logs=True).text

    no_piece_of(value, text)


def test_ordinary_words_that_hold_a_short_name_are_kept(data):
    write_log(data, ["INFO ping the keyboard", "INFO monkey island", "INFO spinning up"])

    text = health.make_report(data, with_logs=True).text

    assert "| INFO ping the keyboard" in text and "| INFO monkey island" in text and "| INFO spinning up" in text


def test_the_checks_read_the_text_as_it_is_and_places_are_written_after(data, monkeypatch):
    monkeypatch.setattr(health, "_home", lambda: "/home/zorba")
    monkeypatch.setattr(health, "_user_names", lambda: ("zorba",))
    scan = part("secretscan")
    real_check = scan.check_text
    seen = []

    def removal(text):
        seen.append(text)
        return text

    def check(name, text, vault_match=None):
        seen.append(text)
        return real_check(name, text, vault_match)

    monkeypatch.setattr(health, "_engine_removal", removal)
    monkeypatch.setattr(scan, "check_text", check)
    write_log(data, ["INFO read /home/zorba/notes.txt"])

    text = health.make_report(data, with_logs=True).text

    assert "| INFO read <home>/notes.txt" in text
    assert "/home/zorba/notes.txt" in seen[0]  # the engine's removal
    assert any("/home/zorba/notes.txt" in one for one in seen[1:])  # the key check on the line


# ── brief 183: the report says whether JoyBot's records can be read, and what to do ──


def _report(data):
    return health.make_report(data, memory=health.memory_in_use(data, processes=a_computer(), me=20, total=16 * 1024 * MB))


def test_the_report_says_the_records_are_read(data):
    part("store").BrainStore(data / "joybot").close()

    assert "JoyBot's records: read" in _report(data).text


def test_the_report_says_when_the_record_that_vouches_for_the_records_was_mended(data):
    # Send back 2 of review 194: a witness a power cut damaged is mended from a whole store, and Health says so.
    part("store").BrainStore(data / "joybot").close()
    part("witness")._file(data / "joybot").write_bytes(b"")

    assert "JoyBot's records: read; the record that vouches for them was damaged and was mended" in _report(data).text


def test_the_report_says_the_records_are_busy_when_their_witness_is_kept_by_another_program(data, monkeypatch):
    part("store").BrainStore(data / "joybot").close()

    def busy(folder):
        raise part("witness").Busy("kept")

    monkeypatch.setattr(part("witness"), "read", busy)

    assert "JoyBot's records: busy for a moment" in _report(data).text


def test_the_report_says_what_to_do_when_the_records_are_missing_and_does_not_make_them(data):
    for name in ("brain.db", "brain.db-wal", "brain.db-shm"):
        (data / "joybot" / name).unlink(missing_ok=True)

    text = _report(data).text

    assert "JoyBot's records: missing. Every Agent waits." in text
    assert "Restart Joyfillia" in text
    assert not (data / "joybot" / "brain.db").exists()


def test_the_report_says_what_to_do_when_the_records_cannot_be_read(data):
    (data / "joybot").mkdir(exist_ok=True)
    for name in ("brain.db-wal", "brain.db-shm"):
        (data / "joybot" / name).unlink(missing_ok=True)
    (data / "joybot" / "brain.db").write_bytes(b"not a database " * 100)

    assert "JoyBot's records: cannot be read. Every Agent waits." in _report(data).text


def test_the_report_says_when_the_records_are_not_the_ones_kept_and_that_restarting_does_not_help(data):
    part("store").BrainStore(data / "joybot").close()  # witnessed (send back 1 of review 194)
    for name in ("brain.db", "brain.db-wal", "brain.db-shm"):
        (data / "joybot" / name).unlink(missing_ok=True)

    text = _report(data).text

    assert "JoyBot's records: not the ones JoyBot kept: a store was made here and is not here now." in text
    assert "restarting does not change it" in text
    assert not (data / "joybot" / "brain.db").exists()
