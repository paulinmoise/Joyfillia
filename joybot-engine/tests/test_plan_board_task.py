"""A board Task on the plan reports with Joyfillia's own small tool server; a Session does not (brief 023).

The Company's settings stay as they were: the engine's whole tool server, which the program does not
wait for. Every Agent on the plan starts the program through Joyfillia's starter. Only for a board
Task's turn (`app-server`, with the add-on's flag) the starter adds, for that launch alone: the small
server, which offers `kanban_complete` and `kanban_block` only, `required`, and no question for those
two. The starter is a Windows command file, and cmd.exe cannot carry every character, so every path
on the launch line may hold only letters, digits, space and - _ . : / \\ ; anything else is refused
before any launch.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import pytest
from conftest import part

plan = part("plan")
FLAG = "JOYFILLIA_BOARD_TASK"
TASK, DB, MARKER = "HERMES_KANBAN_TASK", "HERMES_KANBAN_DB", "HERMES_DELEGATED_CHILD_CONTEXT"
windows_only = pytest.mark.skipif(not plan._on_windows(), reason="the starter is a command file on Windows")


def board_words(server: Path) -> list[str]:
    """What the starter adds for a board Task, written out by hand."""
    return [
        "-c", f"mcp_servers.hermes-tools.args=['-P','{server.as_posix()}']",
        "-c", "mcp_servers.hermes-tools.required=true",
        "-c", "mcp_servers.hermes-tools.tools.kanban_complete.approval_mode='approve'",
        "-c", "mcp_servers.hermes-tools.tools.kanban_block.approval_mode='approve'",
        # After the engine's own writable folder (the board's), so it replaces it: the Task writes only its
        # own folder, and the board's database only through the small server (send back 2).
        "-c", "sandbox_workspace_write.writable_roots=[]",
        # Nor the Owner's temporary folders, which every program of his shares (brief 025).
        "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true",
        "-c", "sandbox_workspace_write.exclude_slash_tmp=true",
    ]


@pytest.fixture
def standin(tmp_path):
    """A stand-in for the plan's program that prints the words it was started with: Python runs the
    folder named by its first word, and that folder prints the rest."""
    folder = tmp_path / "stand in"
    for name in ("app-server", "mcp"):
        (folder / name).mkdir(parents=True)
        (folder / name / "__main__.py").write_text("import json, sys\nprint(json.dumps(sys.argv[1:]))\n", encoding="utf-8")
    return folder


@pytest.fixture
def server(tmp_path):
    """The small server as the installer places it in the data folder, whose path holds a space. Every
    Agent's copy of the add-on names this one, so each computes the same starter."""
    path = tmp_path / "data folder" / "plugins" / "joybot" / "plan_board_server.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# the small server\n", encoding="utf-8")
    return path


DATA = "data folder"


@pytest.fixture
def starter(tmp_path, server, standin):
    return Path(plan.plan_starter(tmp_path / "data folder" / "joybot", which=lambda name: sys.executable))


def run(starter: Path, words: list[str], standin: Path, *, flag: bool, env: dict | None = None) -> list[str]:
    env = dict(env if env is not None else os.environ)
    env.pop(FLAG, None)
    if flag:
        env[FLAG] = "1"
    done = subprocess.run(
        [str(starter), *words], cwd=standin, env=env, capture_output=True, text=True, timeout=60,
        stdin=subprocess.DEVNULL, check=False,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


# Every case the probe of 21 November passed through cmd.exe intact, and the shapes the engine uses.
PASSES = [
    ["-c", 'sandbox_workspace_write.writable_roots=["D:/VIBE CODING/(a)/b"]'],
    ["-c", f'mcp_servers.hermes-tools.env.{MARKER}=""'],
    ["-c", "mcp_servers.hermes-tools.env.HERMES_KANBAN_DB=" + json.dumps("D:/VIBE CODING/kanban/boards/joyfillia/kanban.db")],
    ["a b"], ["[x]"], ["(paren)"], ["100%"], ["50% & 60%"], ["wow!"], [""], ['a"b'], ["tail\\"], ['q "x" y'],
]


@windows_only
@pytest.mark.parametrize("words", PASSES)
def test_a_session_gets_every_word_as_it_was_given(starter, standin, words):
    assert run(starter, ["app-server", *words], standin, flag=False) == words


@windows_only
@pytest.mark.parametrize("words", PASSES)
def test_a_board_task_gets_the_small_server_and_every_other_word_as_it_was_given(starter, standin, server, words):
    assert run(starter, ["app-server", *words], standin, flag=True) == [*words, *board_words(server)]


@windows_only
def test_nothing_is_added_when_the_program_is_not_started_to_take_turns(starter, standin):
    assert run(starter, ["mcp", "get", "hermes-tools"], standin, flag=True) == ["get", "hermes-tools"]


# Review 024, finding 4: values that cmd.exe would read as commands if it expanded the flag on the line.
FLAG_COMMANDS = ['X"=="1" (echo hi>"{file}") & rem "', '1" & echo X & "', "1 & echo X", '"1"', "1)"]


@windows_only
@pytest.mark.parametrize("value", FLAG_COMMANDS)
def test_the_flags_value_is_never_read_as_a_command(starter, standin, tmp_path, value):
    written = tmp_path / "written by the flag.txt"
    env = {**os.environ, FLAG: value.format(file=written)}
    done = subprocess.run(
        [str(starter), "app-server", "-c", "x=1"], cwd=standin, env=env, capture_output=True, text=True,
        timeout=60, stdin=subprocess.DEVNULL, check=False,
    )

    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout.strip().splitlines()[-1]) == ["-c", "x=1"]  # started plain, nothing added
    assert not written.exists()
    assert "X" not in done.stdout.replace('"x=1"', "")


def _sandbox_through_starter(tmp_path, monkeypatch) -> tuple[dict, dict]:
    """The real program's sandbox settings, started through the starter with the engine's own words for a
    board Task: with the flag, and without it. The program is asked its settings (`config/read`); no turn
    is taken and no sign-in is used."""
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    data = tmp_path / DATA
    server = plan.board_server(data / "joybot")
    server.parent.mkdir(parents=True)
    server.write_text("#\n", encoding="utf-8")
    starter = plan.plan_starter(data / "joybot")
    folder = plan.write_settings(data / "joybot")
    engine = [
        "-c", 'sandbox_mode="workspace-write"',
        "-c", f'sandbox_workspace_write.writable_roots=["{(data / "kanban" / "boards" / "joyfillia").as_posix()}"]',
        "-c", "sandbox_workspace_write.network_access=false",
    ]

    def effective(flag: bool) -> dict:
        env = {**os.environ, "CODEX_HOME": str(folder)}
        env.pop(FLAG, None)
        if flag:
            env[FLAG] = "1"
        proc = subprocess.Popen([starter, "app-server", *engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, encoding="utf-8", env=env)
        try:
            def send(message: dict) -> None:
                proc.stdin.write(json.dumps(message) + "\n")
                proc.stdin.flush()

            def answer(wanted: int) -> dict:
                for line in proc.stdout:
                    message = json.loads(line)
                    if message.get("id") == wanted:
                        return message
                raise AssertionError("the program ended without answering")

            send({"method": "initialize", "id": 0, "params": {"clientInfo": {"name": "joyfillia-test", "version": "0"}}})
            answer(0)
            send({"method": "initialized"})
            send({"method": "config/read", "id": 1, "params": {"includeLayers": False}})
            return answer(1)["result"]["config"]["sandbox_workspace_write"]
        finally:
            proc.kill()
            proc.wait(timeout=30)

    return effective(flag=True), effective(flag=False)


needs_the_program = pytest.mark.skipif(shutil.which("codex") is None, reason="the plan's program is not on this computer")


@needs_the_program
def test_the_plans_program_takes_no_writable_folder_but_the_tasks_own_for_a_board_task(tmp_path, monkeypatch):
    """The starter's later setting replaces the engine's board folder, and the network stays off."""
    board_task, session = _sandbox_through_starter(tmp_path, monkeypatch)

    assert board_task["writable_roots"] == [] and board_task["network_access"] is False
    assert len(session["writable_roots"]) == 1  # the negative control: without the flag the engine's folder stands


@needs_the_program
def test_the_plans_program_gives_a_board_task_no_temporary_folder_of_the_owners(tmp_path, monkeypatch):
    """Brief 025: neither the folder TEMP names nor /tmp is writable for a board Task; a Session is as before."""
    board_task, session = _sandbox_through_starter(tmp_path, monkeypatch)

    assert board_task["exclude_tmpdir_env_var"] is True and board_task["exclude_slash_tmp"] is True
    assert session["exclude_tmpdir_env_var"] is False and session["exclude_slash_tmp"] is False


class _Captured(Exception):
    """Stops the engine right where it would start the program, holding what it would use."""


@windows_only
def test_the_engines_own_words_for_a_board_task_reach_the_program_intact(starter, standin, server, tmp_path, monkeypatch):
    """The engine's real launch for a board Task, with a board folder holding a space: the engine quotes
    each such word, and its quoted words hold quotes of their own."""
    from agent.transports import codex_app_server

    board = tmp_path / "data folder" / "kanban" / "boards" / "joyfillia" / "kanban.db"
    monkeypatch.setenv(TASK, "t_j023")
    monkeypatch.setenv("HERMES_KANBAN_RUN_ID", "7")
    monkeypatch.setenv("HERMES_KANBAN_CLAIM_LOCK", "PC-1:4242")
    monkeypatch.setenv(DB, board.as_posix())
    monkeypatch.setenv("HERMES_KANBAN_BOARD", "joyfillia")
    monkeypatch.delenv(MARKER, raising=False)
    plan.mark_board_task()

    seen: dict = {}

    def capture(cmd, **kwargs):
        # Only the words and the flag are kept: the environment holds secrets and must never reach a report.
        seen.update(cmd=list(cmd), flag=(kwargs.get("env") or {}).get(FLAG))
        raise _Captured()

    with monkeypatch.context() as patched, pytest.raises(_Captured):
        patched.setattr(codex_app_server.subprocess, "Popen", capture)
        codex_app_server.CodexAppServerClient(codex_bin=str(starter))
    cmd = seen["cmd"]
    assert cmd[0] == str(starter) and any(" " in word and '"' in word for word in cmd)
    assert seen["flag"] == "1"  # the flag reaches the program's own process

    assert run(starter, cmd[1:], standin, flag=True) == [*cmd[2:], *board_words(server)]


# ── the allow-list ────────────────────────────────────────────────────────────

# Every word the probe of 21 November found broken by cmd.exe, as part of a path.
BROKEN = ["x & y", "x&y", "%PATH%", "a^b", 'say "hi', "100%", "wow!", "(a)", "[a]", "a'b", "a|b", "a<b", "a>b", "tab\tb", "é"]


@pytest.mark.parametrize("part_of_path", BROKEN)
def test_no_starter_is_written_for_a_program_outside_the_allow_list(tmp_path, server, part_of_path):
    folder = tmp_path / DATA / "joybot"
    with pytest.raises(OSError):
        plan.plan_starter(folder, which=lambda name: f"C:/Program {part_of_path}/codex.exe")

    assert not (folder / "plans").exists() or not any((folder / "plans").iterdir())


@pytest.mark.parametrize("part_of_path", BROKEN)
def test_no_starter_is_written_for_a_server_outside_the_allow_list(tmp_path, part_of_path):
    data = tmp_path / f"data {part_of_path}"
    try:
        (data / "plugins" / "joybot").mkdir(parents=True)
        (data / "plugins" / "joybot" / "plan_board_server.py").write_text("#\n", encoding="utf-8")
    except OSError:
        pytest.skip("this computer does not allow that sign in a folder's name")

    with pytest.raises(OSError):
        plan.plan_starter(data / "joybot", which=lambda name: "C:/bin/codex.exe")


def test_every_agents_copy_of_the_add_on_names_the_same_server(tmp_path, server):
    """Each Agent loads its own copy of the add-on; the starter one writes is the one another checks."""
    assert plan.board_server(tmp_path / DATA / "joybot") == server


def test_no_starter_is_written_while_the_small_server_is_missing(tmp_path, server):
    server.unlink()

    with pytest.raises(OSError):
        plan.plan_starter(tmp_path / DATA / "joybot", which=lambda name: "C:/bin/codex.exe")


def test_the_allow_list_is_letters_digits_space_and_five_signs():
    assert plan.plain("D:/VIBE CODING/gwiza-bot_2.0/kanban.db") is True
    assert plan.plain(r"C:\Users\WD\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe") is True
    assert not any(plan.plain(f"D:/data/{word}/kanban.db") for word in BROKEN)


@windows_only
def test_the_starter_text_on_windows(tmp_path, server):
    starter = plan.plan_starter(tmp_path / DATA / "joybot", which=lambda name: "C:/bin/codex.exe")

    text = open(starter, encoding="utf-8", newline="").read()
    assert starter.endswith("plan.cmd")
    added = " ".join(f'"{word}"' for word in board_words(server))
    assert text == (
        "@echo off\r\nsetlocal DisableDelayedExpansion\r\n"
        'if /I not "%~1"=="app-server" goto plain\r\n'
        # The flag is read late (`!...!`), after the line is read, so its value is never a command; that
        # reading ends before the words are passed on, so a `!` in them stays as it came.
        "setlocal EnableDelayedExpansion\r\n"
        f'if "!{FLAG}!"=="1" goto board\r\n'
        "endlocal\r\ngoto plain\r\n"
        ":board\r\nendlocal\r\n"
        f'"C:/bin/codex.exe" %* {added}\r\nexit /b %errorlevel%\r\n'
        ':plain\r\n"C:/bin/codex.exe" %*\r\nexit /b %errorlevel%\r\n'
    )


def test_elsewhere_the_plan_starter_is_a_shell_script(tmp_path, server, monkeypatch):
    monkeypatch.setattr(plan, "_on_windows", lambda: False)

    starter = plan.plan_starter(tmp_path / DATA / "joybot", which=lambda name: "/usr/bin/codex")

    text = open(starter, encoding="utf-8").read()
    assert starter.endswith("plan.sh") and text.startswith("#!/bin/sh\n")
    assert f'[ "${{{FLAG}:-}}" = 1 ]' in text and 'exec "/usr/bin/codex" "$@"\n' in text


def test_no_plan_starter_without_the_program(tmp_path, server):
    with pytest.raises(OSError):
        plan.plan_starter(tmp_path / DATA / "joybot", which=lambda name: None)


@pytest.mark.skipif(shutil.which("codex") is None, reason="the plan's program is not on this computer")
def test_the_plans_program_reads_the_small_servers_settings(tmp_path, monkeypatch):
    """The program itself, with today's Company settings and the words the starter adds: it names the
    small server, waits for it, and asks nobody for the two board calls. Nothing is started."""
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    folder = plan.write_settings(tmp_path)
    env = {**os.environ, "CODEX_HOME": str(folder)}

    def asked(*words: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [shutil.which("codex"), *words, "mcp", "get", "hermes-tools", "--json"], env=env, capture_output=True,
            text=True, timeout=60, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace", check=False,
        )

    def entry(*words: str) -> dict:
        done = asked(*words)
        assert done.returncode == 0, done.stderr[-2000:]
        return json.loads(done.stdout)

    session, board = entry(), entry(*board_words(plan.board_server(tmp_path)))

    assert session["transport"]["args"] == ["-P", "-m", "agent.transports.hermes_tools_mcp_server"]
    assert board["transport"]["args"] == ["-P", plan.board_server(tmp_path).as_posix()]
    assert board["transport"]["command"] == session["transport"]["command"]
    assert board["transport"]["env"] == session["transport"]["env"]
    # The program does not print `required` or a tool's approval, but it reads both under these names:
    # a wrong value there is refused, so the board words above were read and taken.
    for wrong in ("mcp_servers.hermes-tools.required='maybe'", "mcp_servers.hermes-tools.tools.kanban_complete.approval_mode='sometimes'"):
        refused = asked("-c", wrong)
        assert refused.returncode != 0 and "mcp_servers.hermes-tools." in refused.stderr


# ── the Company's settings stay as they were ──────────────────────────────────


def test_the_companys_settings_name_the_engines_tools_and_nothing_more(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))

    tools = tomllib.loads((plan.write_settings(tmp_path) / "config.toml").read_text(encoding="utf-8"))["mcp_servers"]["hermes-tools"]

    assert tools["args"] == ["-P", "-m", "agent.transports.hermes_tools_mcp_server"]
    assert not {"required", "tools", "default_tools_approval_mode"} & set(tools)
    assert plan.shut_in(tmp_path) is True


# ── the flag: only in the board's own worker ──────────────────────────────────


@pytest.fixture
def board_worker(monkeypatch):
    monkeypatch.setenv(TASK, "t_j023")
    monkeypatch.delenv(MARKER, raising=False)
    monkeypatch.delenv(FLAG, raising=False)
    return os.environ


def test_the_board_worker_is_flagged(board_worker):
    plan.mark_board_task()

    assert board_worker[FLAG] == "1"


def test_a_session_is_not_flagged_and_loses_a_flag_it_was_handed(board_worker, monkeypatch):
    monkeypatch.delenv(TASK)
    monkeypatch.setenv(FLAG, "1")

    plan.mark_board_task()

    assert FLAG not in board_worker


def test_a_delegated_child_of_a_worker_is_not_flagged(board_worker, monkeypatch):
    monkeypatch.setenv(MARKER, "D:/data/kanban")

    plan.mark_board_task()

    assert FLAG not in board_worker


class _Loader:
    def register_memory_provider(self, provider):
        pass

    def register_hook(self, name, callback):
        pass


def test_the_add_on_flags_the_board_worker_when_it_loads(board_worker, monkeypatch):
    from conftest import load_addon

    monkeypatch.setenv("CODEX_HOME", "put back after the test")
    load_addon().register(_Loader())

    assert board_worker[FLAG] == "1"


def test_the_flag_is_set_when_the_agent_starts_after_the_engine_binds_the_task(monkeypatch, root):
    from conftest import load_addon

    addon = load_addon()
    monkeypatch.delenv(TASK, raising=False)
    monkeypatch.delenv(MARKER, raising=False)
    monkeypatch.delenv(FLAG, raising=False)
    monkeypatch.setenv("CODEX_HOME", "put back after the test")
    addon.register(_Loader())
    assert FLAG not in os.environ
    monkeypatch.setenv(TASK, "t_j023")
    home = root / "profiles" / "keza"
    home.mkdir(parents=True)

    started = addon.BrainProvider()
    started.initialize("s1", hermes_home=str(home), agent_identity="keza", agent_context="primary", platform="kanban")
    started.shutdown()

    assert os.environ[FLAG] == "1"


# ── the guard: a board Task's turn on the plan ────────────────────────────────


@pytest.fixture
def turn(tmp_path, monkeypatch, server):
    """A board worker of an Agent on the plan with Joyfillia's starter, on Joyfillia's own board."""
    guard = part("guard")
    data = tmp_path / "data folder"
    monkeypatch.setenv("HERMES_HOME", str(data))
    folder = data / "joybot"
    plan.write_settings(folder)
    monkeypatch.setattr(guard, "_folder", lambda: folder)
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(data))
    monkeypatch.setenv(TASK, "t_j023")
    monkeypatch.setenv("HERMES_KANBAN_RUN_ID", "7")
    monkeypatch.setenv("HERMES_KANBAN_CLAIM_LOCK", "PC-1:4242")
    monkeypatch.setenv("HERMES_KANBAN_BOARD", "joyfillia")
    monkeypatch.setenv(DB, (data / "kanban" / "boards" / "joyfillia" / "kanban.db").as_posix())
    monkeypatch.delenv(MARKER, raising=False)
    monkeypatch.setenv(FLAG, "1")
    which = shutil.which
    monkeypatch.setattr(plan.shutil, "which", lambda name: "C:/bin/codex.exe" if name == plan.CODEX else which(name))
    settings = {"model": {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server"}}
    settings["model"]["codex_bin"] = plan.plan_starter(folder)
    monkeypatch.setattr(guard, "_agent_settings", lambda: settings)
    monkeypatch.setattr(guard, "settings", settings, raising=False)
    # Its card, as a Plan puts it on the board: the folder Joyfillia made for it (send back 2, item 3).
    own = data / "kanban" / "joyfillia-tasks" / "mission-1-0123456789abcdef"
    own.mkdir(parents=True)
    put_card(monkeypatch, "t_j023", kind="dir", path=str(own))
    record_folder(folder, "t_j023", own)  # and Joyfillia's own record of it (brief 025)
    return guard


def record_folder(addon_folder: Path, task_id: str, folder: Path) -> None:
    """Joyfillia's record that it made `folder` for that Task, as a handed-over Plan keeps it."""
    store = part("store").BrainStore(addon_folder)
    try:
        store.write(lambda db: part("mission_books")._record_folders(db, {task_id: str(folder)}, "2026-11-21T00:00:00Z"))
    finally:
        store.close()


@pytest.fixture
def its_books(turn):
    """The books of the Agent's data folder, as the guard opens them for a turn."""
    store = part("store").BrainStore(turn._folder())
    yield turn.Books(store, now=lambda: "2026-11-21T00:00:00Z")
    store.close()


def put_card(monkeypatch, task_id: str, *, kind: str, path: str | None) -> None:
    """A card on Joyfillia's board with that id, for keza, working in that folder: made as
    `kanban_create` makes one, with whatever folder it was handed."""
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    if not kanban_db.board_exists("joyfillia"):
        kanban_db.create_board("joyfillia", name="Joyfillia")
    with monkeypatch.context() as patched, connect_closing(board="joyfillia") as conn:
        patched.setattr(kanban_db, "_new_task_id", lambda: task_id)
        kanban_db.create_task(conn, title="A Task", assignee="keza", workspace_kind=kind, workspace_path=path, board="joyfillia")


def test_a_board_task_with_joyfillias_starter_runs_on_the_plan(turn, its_books):
    assert turn._plan_run("keza", "t_j023", {}, its_books) is None


def test_a_board_task_is_not_started_when_its_books_cannot_be_read(turn):
    """Without the books, the record of its folder cannot be read: it does not start (brief 025)."""
    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NOT_OWN_FOLDER


def test_a_board_task_of_an_agent_without_the_starter_does_not_start(turn):
    del turn.settings["model"]["codex_bin"]

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NO_BOARD_STARTER


def test_a_board_task_of_an_agent_set_to_read_only_does_not_start(turn):
    turn.settings["model"]["codex_bin"] = plan.reads_only_starter(turn._folder())

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.READ_ONLY_TASK


def test_a_board_task_with_another_program_named_does_not_start(turn, tmp_path):
    turn.settings["model"]["codex_bin"] = str(tmp_path / "elsewhere" / "plan.cmd")

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NO_BOARD_STARTER


@pytest.mark.parametrize("change", ["added", "program moved", "missing"])
def test_a_board_task_whose_starter_is_not_as_written_does_not_start(turn, monkeypatch, change):
    starter = Path(turn.settings["model"]["codex_bin"])
    if change == "added":
        starter.write_text(starter.read_text(encoding="utf-8") + "echo more\n", encoding="utf-8")
    elif change == "program moved":
        monkeypatch.setattr(plan.shutil, "which", lambda name: "C:/new place/codex.exe")
    else:
        starter.unlink()

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NO_BOARD_STARTER


def test_a_board_task_whose_small_server_is_missing_does_not_start(turn, server):
    server.unlink()

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NO_BOARD_STARTER


def test_a_board_task_without_the_flag_does_not_start(turn, monkeypatch):
    monkeypatch.delenv(FLAG)

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NO_BOARD_STARTER


@pytest.mark.parametrize("part_of_path", BROKEN)
def test_a_board_task_whose_board_path_is_outside_the_allow_list_does_not_start(turn, monkeypatch, tmp_path, part_of_path):
    data = tmp_path / f"data {part_of_path}"
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(data))
    monkeypatch.setenv(DB, (data / "kanban" / "boards" / "joyfillia" / "kanban.db").as_posix())

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.NOT_PLAIN


@pytest.mark.parametrize("key", ["HERMES_KANBAN_RUN_ID", "HERMES_KANBAN_CLAIM_LOCK", "HERMES_KANBAN_BOARD", TASK])
def test_a_board_task_whose_other_words_are_outside_the_allow_list_does_not_start(turn, monkeypatch, key):
    monkeypatch.setenv(key, "x & y")

    assert turn._plan_run("keza", "x & y" if key == TASK else "t_j023", {}, None) == plan.NOT_PLAIN


def test_a_session_on_the_plan_is_never_asked_about_the_starter(turn, monkeypatch):
    monkeypatch.delenv(TASK)
    monkeypatch.delenv(FLAG)

    def never(*_args, **_kwargs):
        raise AssertionError("a Session is not asked")

    monkeypatch.setattr(turn, "_agent_settings", never)
    monkeypatch.setattr(plan, "board_launch_refusal", never)

    # Ruling, 24 November 2026 (brief 099, send back 2): with no books at all a turn on the plan is
    # refused with the "cannot read" sentence, like every program; this assert was `is None`.
    assert turn._plan_run("keza", "", {}, None) == plan.cannot_read_what_was_switched_off("codex")


# ── send back 2, item 3: a board Task's own folder is one Joyfillia made ──────


def _tasks_root(turn) -> Path:
    return turn._folder().parent / "kanban" / "joyfillia-tasks"


@pytest.mark.parametrize("where", ["anywhere", "the tasks folder itself", "deeper inside", "the board folder"])
def test_a_board_task_whose_folder_is_not_one_joyfillia_made_does_not_start(turn, monkeypatch, tmp_path, where):
    root = _tasks_root(turn)
    folder = {
        "anywhere": tmp_path / "anywhere", "the tasks folder itself": root,
        "deeper inside": root / "mission-1-0123456789abcdef" / "inner",
        "the board folder": turn._folder().parent / "kanban" / "boards" / "joyfillia",
    }[where]
    folder.mkdir(parents=True, exist_ok=True)
    put_card(monkeypatch, "t_kanban_create", kind="dir", path=str(folder))
    monkeypatch.setenv(TASK, "t_kanban_create")

    assert turn._plan_run("keza", "t_kanban_create", {}, None) == plan.NOT_OWN_FOLDER


@pytest.mark.parametrize("kind", ["scratch", "worktree"])
def test_a_board_task_that_is_not_a_folder_of_its_own_does_not_start(turn, monkeypatch, kind):
    put_card(monkeypatch, "t_other_kind", kind=kind, path=None)
    monkeypatch.setenv(TASK, "t_other_kind")

    assert turn._plan_run("keza", "t_other_kind", {}, None) == plan.NOT_OWN_FOLDER


def test_a_board_task_with_no_card_does_not_start(turn, monkeypatch):
    monkeypatch.setenv(TASK, "t_not_on_the_board")

    assert turn._plan_run("keza", "t_not_on_the_board", {}, None) == plan.NOT_OWN_FOLDER


# ── brief 025, gap 1: the folder Joyfillia made for that very Task ────────────


@pytest.mark.parametrize("spelling", ["as it is", "through another folder and back", "in capitals"])
def test_a_card_naming_another_tasks_folder_does_not_start(turn, its_books, monkeypatch, spelling):
    """Review 024's finding 6: a card made with `kanban_create` naming the folder Joyfillia made for
    another Task, here t_j023's, right inside the Task folders."""
    root = _tasks_root(turn)
    theirs = root / "mission-1-0123456789abcdef"
    path = {
        "as it is": str(theirs),
        "through another folder and back": str(root / "mission-2-aaaaaaaaaaaaaaaa" / ".." / theirs.name),
        "in capitals": str(theirs).upper() if plan._on_windows() else str(theirs),
    }[spelling]
    (root / "mission-2-aaaaaaaaaaaaaaaa").mkdir(exist_ok=True)
    put_card(monkeypatch, "t_sibling", kind="dir", path=path)
    monkeypatch.setenv(TASK, "t_sibling")

    assert turn._plan_run("keza", "t_sibling", {}, its_books) == plan.NOT_OWN_FOLDER


def test_a_task_made_before_its_folder_was_recorded_does_not_start_and_says_why(turn, its_books, monkeypatch):
    """A Task of a Mission handed over before brief 025: its own folder, but no record of it."""
    old = _tasks_root(turn) / "mission-9-bbbbbbbbbbbbbbbb"
    old.mkdir()
    put_card(monkeypatch, "t_made_before", kind="dir", path=str(old))
    monkeypatch.setenv(TASK, "t_made_before")

    assert turn._plan_run("keza", "t_made_before", {}, its_books) == plan.NOT_OWN_FOLDER


def test_a_task_whose_card_names_another_folder_than_its_record_does_not_start(turn, its_books, monkeypatch):
    other = _tasks_root(turn) / "mission-1-cccccccccccccccc"
    other.mkdir()
    record_folder(turn._folder(), "t_moved", _tasks_root(turn) / "mission-1-dddddddddddddddd")
    put_card(monkeypatch, "t_moved", kind="dir", path=str(other))
    monkeypatch.setenv(TASK, "t_moved")

    assert turn._plan_run("keza", "t_moved", {}, its_books) == plan.NOT_OWN_FOLDER


def _junction(link: Path, target: Path) -> None:
    if not plan._on_windows():
        link.symlink_to(target, target_is_directory=True)
        return
    import _winapi

    _winapi.CreateJunction(str(target), str(link))


def test_a_board_task_whose_folder_is_a_link_to_elsewhere_does_not_start(turn, monkeypatch, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    link = _tasks_root(turn) / "mission-1-fedcba9876543210"
    _junction(link, elsewhere)
    put_card(monkeypatch, "t_linked", kind="dir", path=str(link))
    monkeypatch.setenv(TASK, "t_linked")

    assert turn._plan_run("keza", "t_linked", {}, None) == plan.NOT_OWN_FOLDER


@pytest.fixture
def team(turn, tmp_path):
    """keza's Task 't_worker' is worker 1 of a team in "Cakes", in the copy mission-1-1, as 016 records it."""
    store_part, books_part, teams = part("store"), part("mission_books"), part("teams")
    cakes = tmp_path / "Kigali Cakes"
    copy = cakes / teams.COPIES / "mission-1-1"
    copy.mkdir(parents=True)
    store = store_part.BrainStore(turn._folder())
    workspace = store.create_workspace("Cakes", folder=str(cakes))
    store.set_members(workspace.id, ["keza"])
    books = books_part.MissionBooks(store)
    mission = books.open_team("Launch week", workspace.id, "default", "boss-session")
    books.keep_team(mission.id, [("t_worker", "The pricing page", "keza", "mission-1-1")])
    yield store, copy
    store.close()


def _books(turn, store):
    return turn.Books(store, now=lambda: "2026-11-21T00:00:00Z")


def test_a_team_workers_task_in_its_recorded_copy_runs_on_the_plan(turn, team, monkeypatch):
    store, copy = team
    put_card(monkeypatch, "t_worker", kind="dir", path=str(copy))
    monkeypatch.setenv(TASK, "t_worker")

    assert turn._plan_run("keza", "t_worker", {}, _books(turn, store)) is None


def test_a_team_workers_task_moved_to_another_copy_does_not_start(turn, team, monkeypatch):
    store, copy = team
    other = copy.parent / "mission-1-2"
    other.mkdir()
    put_card(monkeypatch, "t_worker", kind="dir", path=str(other))
    monkeypatch.setenv(TASK, "t_worker")

    assert turn._plan_run("keza", "t_worker", {}, _books(turn, store)) == plan.NOT_OWN_FOLDER


def test_a_team_workers_copy_reached_through_a_link_does_not_start(turn, team, monkeypatch, tmp_path):
    store, copy = team
    link = tmp_path / "a link to the copy"
    _junction(link, copy)
    put_card(monkeypatch, "t_worker", kind="dir", path=str(link))
    monkeypatch.setenv(TASK, "t_worker")

    assert turn._plan_run("keza", "t_worker", {}, _books(turn, store)) == plan.NOT_OWN_FOLDER


def test_a_team_workers_task_is_not_started_when_its_record_cannot_be_read(turn, team, monkeypatch):
    _store, copy = team
    put_card(monkeypatch, "t_worker", kind="dir", path=str(copy))
    monkeypatch.setenv(TASK, "t_worker")

    assert turn._plan_run("keza", "t_worker", {}, None) == plan.NOT_OWN_FOLDER


# ── the small server ──────────────────────────────────────────────────────────

SERVER = Path(plan.__file__).with_name("plan_board_server.py")


def _server_env(home: Path, **extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("HERMES_KANBAN") and k not in (MARKER, FLAG)}
    repo = str(Path(__file__).resolve().parents[2])
    return {**env, "HERMES_HOME": str(home), "HERMES_QUIET": "1", "PYTHONPATH": repo, **extra}


class _Wire:
    """The small server started as the program starts it, spoken to over its stdio."""

    def __init__(self, env: dict[str, str], cwd: Path, *, server: Path = SERVER):
        self.proc = subprocess.Popen(
            [sys.executable, "-P", str(server)], cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.next = 0

    def ask(self, method: str, params: dict | None = None) -> dict:
        self.next += 1
        self.proc.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.next, "method": method, "params": params or {}}) + "\n").encode())
        self.proc.stdin.flush()
        while True:
            line = self.proc.stdout.readline()
            assert line, "the server stopped"
            said = json.loads(line)
            if said.get("id") == self.next:
                return said

    def start(self) -> None:
        self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "j023", "version": "0"}})
        self.proc.stdin.write(b'{"jsonrpc": "2.0", "method": "notifications/initialized"}\n')
        self.proc.stdin.flush()

    def close(self) -> None:
        self.proc.kill()
        self.proc.wait(10)


def test_the_small_server_offers_only_the_two_board_calls_and_answers_quickly(tmp_path):
    wire = _Wire(_server_env(tmp_path), tmp_path)
    try:
        started = time.monotonic()
        wire.start()
        listed = wire.ask("tools/list")
        took = time.monotonic() - started
    finally:
        wire.close()

    assert sorted(tool["name"] for tool in listed["result"]["tools"]) == ["kanban_block", "kanban_complete"]
    assert took < 15, f"the engine allows a turn's start 15 s; the small server took {took:.1f} s"


def _python(code: str, env: dict[str, str]):
    """Run `code` in a Python of its own and give back the JSON of its last line."""
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr[-1500:]
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_through_the_small_server_a_task_completes_its_own_card_and_no_other(served):
    from hermes_cli import kanban_db as kb
    from hermes_cli.kanban_db_connect import connect_closing

    _root, mine, wire = served
    with connect_closing(board="joyfillia") as conn:
        other = kb.create_task(conn, title="other", assignee="keza", board="joyfillia")
    talk = wire()
    try:
        talk.start()
        refused = talk.ask("tools/call", {"name": "kanban_complete", "arguments": {"task_id": other, "summary": "not mine"}})
        done = talk.ask("tools/call", {"name": "kanban_complete", "arguments": {"summary": "done by j023"}})
    finally:
        talk.close()

    assert "refusing to mutate" in json.dumps(refused)
    assert done["result"]["isError"] is False
    assert json.loads(done["result"]["content"][0]["text"])["ok"] is True
    with connect_closing(board="joyfillia") as conn:
        assert [kb.get_task(conn, mine).status, kb.get_task(conn, other).status] == ["done", "ready"]


# ── send back 2, item 1: Joyfillia's guard acts on the small server's calls ──


@pytest.fixture
def served(tmp_path, monkeypatch):
    """A data folder with the add-on installed as the installer places it, keza hired, and keza's
    Task of Mission 1 claimed on Joyfillia's board. Gives (root, task, wire maker)."""
    from conftest import ADDON_DIR

    store_part, books_part, missions = part("store"), part("mission_books"), part("missions")
    root = tmp_path / "data folder"
    shutil.copytree(ADDON_DIR, root / "plugins" / "joybot", ignore=shutil.ignore_patterns("__pycache__"))
    (root / "profiles" / "keza").mkdir(parents=True)
    (root / "profiles" / "keza" / "config.yaml").write_text("", encoding="utf-8")
    assert "keza" in part("attach").agent_homes(root)
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(root))
    for key in ("HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", TASK):
        monkeypatch.delenv(key, raising=False)
    from hermes_cli import kanban_db as kb
    from hermes_cli.kanban_db_connect import connect_closing

    slug = kb.create_board("joyfillia")["slug"]
    with connect_closing(board=slug) as conn:
        task = kb.create_task(conn, title="Find three suppliers", assignee="keza", board=slug)
        run_id = kb.claim_task(conn, task, claimer="PC-1:4242").current_run_id
    db = str(kb.kanban_db_path(board=slug))

    store = store_part.BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["keza", "frank", "teta"])
    kept = books_part.MissionBooks(store)
    kept.open("Compare two cake-box suppliers", workspace.id, "default", "")
    planned = missions.checked_plan(
        {"finish_line": "A table.", "reviewer": "teta",
         "tasks": [{"title": "Find three suppliers", "what": "Search.", "agent": "keza", "finish_line": "Three."},
                   {"title": "Compare them", "what": "Compare.", "agent": "frank", "finish_line": "A table.", "after": [1]}]},
        members={"keza", "frank", "teta"}, lead="default", workspace="Bakery",
    )
    kept.accept_plan(1, planned, [task, "t_frank", "t_review"])
    store.close()

    def wire() -> _Wire:
        env = _server_env(root, HERMES_KANBAN_HOME=str(root), HERMES_KANBAN_TASK=task, HERMES_KANBAN_RUN_ID=str(run_id),
                          HERMES_KANBAN_CLAIM_LOCK="PC-1:4242", HERMES_KANBAN_DB=db, HERMES_KANBAN_BOARD="joyfillia",
                          **{MARKER: ""})
        return _Wire(env, tmp_path, server=root / "plugins" / "joybot" / "plan_board_server.py")

    return root, task, wire


def _books_of(root: Path):
    store = part("store").BrainStore(root / "joybot")
    return store, part("books").Books(store, now=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def _complete(served) -> tuple[dict, str]:
    """keza's Task calls kanban_complete through the small server; what it was told, and its card's state."""
    from hermes_cli import kanban_db as kb
    from hermes_cli.kanban_db_connect import connect_closing

    _root, task, wire = served
    talk = wire()
    try:
        talk.start()
        said = talk.ask("tools/call", {"name": "kanban_complete", "arguments": {"summary": "Three suppliers found."}})
    finally:
        talk.close()
    with connect_closing(board="joyfillia") as conn:
        return said, kb.get_task(conn, task).status


def _refusal(said: dict) -> str:
    return json.loads(said["result"]["content"][0]["text"]).get("error") or ""


def test_through_the_small_server_a_task_with_nothing_against_it_completes(served):
    said, status = _complete(served)

    assert json.loads(said["result"]["content"][0]["text"])["ok"] is True
    assert status == "done"


def test_through_the_small_server_a_stopped_missions_task_is_refused(served):
    root, _task, _wire = served
    store, _books = _books_of(root)
    part("mission_books").MissionBooks(store).set_state(1, "stopped")
    store.close()

    said, status = _complete(served)

    assert _refusal(said) == part("guard").MISSION_STOPPED
    assert status == "running"


def test_through_the_small_server_a_task_over_its_budget_is_refused(served):
    budget = part("budget")
    root, task, _wire = served
    store, books = _books_of(root)
    books.set_setting(budget.AGENT_KEY, budget.store_value(0.05))
    books.record_spend(call_id="r1", agent="keza", kind="turn", model="m", provider="p", tokens={}, cost_usd=0.06, task=task)
    store.close()

    said, status = _complete(served)

    assert "Budget" in _refusal(said) and "used up" in _refusal(said)
    assert status == "running"


def test_through_the_small_server_a_read_only_agents_task_is_refused(served):
    root, _task, _wire = served
    store, books = _books_of(root)
    books.set_setting(part("guard").reads_only_key("keza"), "1")
    store.close()

    said, status = _complete(served)

    assert _refusal(said) == part("guard").READS_ONLY
    assert status == "running"


def test_through_the_small_server_a_call_the_guard_cannot_check_is_refused(served):
    root, _task, _wire = served
    (root / "plugins" / "joybot" / "guard.py").write_text("raise ImportError('broken on purpose')\n", encoding="utf-8")

    said, status = _complete(served)

    assert _refusal(said) == plan_board_server_module().REFUSED
    assert status == "running"


def test_through_the_small_server_a_task_of_no_hired_agent_is_refused(served):
    from hermes_cli import kanban_db as kb
    from hermes_cli.kanban_db_connect import connect_closing

    _root, task, _wire = served
    with connect_closing(board="joyfillia") as conn:
        conn.execute("UPDATE tasks SET assignee = 'nobody' WHERE id = ?", (task,))
        conn.commit()

    said, status = _complete(served)

    assert _refusal(said) == plan_board_server_module().REFUSED
    assert status == "running"


def plan_board_server_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("j023_plan_board_server", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_small_server_calls_the_board_tools_the_way_the_engines_server_does(monkeypatch):
    """Through the engine's `handle_function_call`, so every tool hook of the plugins runs as on the
    engine's own server (Joyfillia's guard refuses `kanban_complete` for a stopped Mission)."""
    import asyncio
    import importlib.util

    import model_tools

    seen = []
    monkeypatch.setattr(model_tools, "handle_function_call", lambda name, args: seen.append((name, args)) or '{"ok": true}')
    spec = importlib.util.spec_from_file_location("j023_plan_board_server", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class Yes:
        """Joyfillia's guard, saying yes; the guard itself is tested through the real server above."""

        def board_call_refusal(self, *args, **kwargs):
            seen.append("asked")

        def board_call_done(self, *args, **kwargs):
            seen.append("told")

    monkeypatch.setattr(module, "_guard", lambda: Yes())
    asyncio.run(module.build().call_tool("kanban_block", {"reason": "cannot go on"}))

    assert seen == ["asked", ("kanban_block", {"reason": "cannot go on"}), "told"]


# ── a board Task on the plan runs only on Joyfillia's own board ───────────────


@pytest.mark.parametrize(
    "where",
    [
        "kanban.db",  # the engine's first board: its folder is the whole data folder
        "kanban/boards/other/kanban.db",
        "kanban/boards/joyfillia/workspaces/kanban.db",
        "kanban/boards/joyfillia/../../../kanban.db",
    ],
)
def test_a_board_task_anywhere_else_does_not_start_on_the_plan(turn, tmp_path, monkeypatch, where):
    monkeypatch.setenv(DB, (tmp_path / "data folder" / where).as_posix())

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.WIDE_BOARD


def test_a_board_task_with_no_board_named_does_not_start_on_the_plan(turn, monkeypatch):
    monkeypatch.delenv(DB, raising=False)

    assert turn._plan_run("keza", "t_j023", {}, None) == plan.WIDE_BOARD


# ── every Agent on the plan names Joyfillia's starter ─────────────────────────

from test_api import KEY_MODEL, api, client, model_of, programs, thinking_on_a_key


def on_plan_with(home, **extra):
    import hermes_yaml as yaml

    model = {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server", **extra}
    (home / "config.yaml").write_text(yaml.safe_dump({"model": model}), encoding="utf-8")


@pytest.fixture
def starters(monkeypatch):
    api_plan = api._part("plan")
    monkeypatch.setattr(api_plan, "plan_starter", lambda folder, **_kw: str(folder / "plans" / "plan.cmd"))
    monkeypatch.setattr(api_plan, "reads_only_starter", lambda folder, **_kw: str(folder / "plans" / "reads-only.cmd"))
    monkeypatch.setattr(api_plan, "write_settings", lambda folder, **_kw: folder)
    return api_plan


def test_an_agent_put_on_the_plan_names_joyfillias_starter(client, root, programs, starters):
    home = thinking_on_a_key(root, "frank")

    assert client.put("/agents/frank/thinks", json={"on": "plan"}).status_code == 200

    assert model_of(home)["codex_bin"] == str(root / "joybot" / "plans" / "plan.cmd")


def test_an_agent_whose_starter_cannot_be_written_still_goes_on_the_plan_without_it(client, root, programs, starters, monkeypatch):
    def cannot(folder, **_kw):
        raise OSError("a sign the starter cannot carry")

    monkeypatch.setattr(starters, "plan_starter", cannot)
    home = thinking_on_a_key(root, "frank")

    assert client.put("/agents/frank/thinks", json={"on": "plan"}).status_code == 200

    assert model_of(home)["openai_runtime"] == "codex_app_server" and "codex_bin" not in model_of(home)


def test_attaching_gives_agents_already_on_the_plan_the_starter_and_leaves_the_rest(client, root, source, starters, monkeypatch):
    attach = api._part("attach")
    attach.place_copy(source, root / "plugins" / "joybot")
    monkeypatch.setattr(attach, "write_agent_settings", lambda home: False)
    monkeypatch.setattr(attach, "write_company_settings", lambda home, *, memory_gb: False)
    earlier = root / "profiles" / "stella"
    earlier.mkdir(parents=True)
    on_plan_with(earlier)
    reads = root / "profiles" / "teta"
    reads.mkdir(parents=True)
    on_plan_with(reads, codex_bin=str(root / "joybot" / "plans" / "reads-only.cmd"))
    key = thinking_on_a_key(root, "frank")

    assert client.post("/agents/attach").status_code == 200

    assert model_of(earlier)["codex_bin"] == str(root / "joybot" / "plans" / "plan.cmd")
    assert model_of(reads)["codex_bin"] == str(root / "joybot" / "plans" / "reads-only.cmd")
    assert model_of(key) == KEY_MODEL
