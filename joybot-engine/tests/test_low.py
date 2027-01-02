"""An Agent on a key runs its commands at Windows' Low integrity level (briefs 030 and 031).

The Windows tests use throwaway folders under pytest's own temporary folder, and never the data folder.
No test prints or keeps the process environment."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

import pytest
from conftest import part

low = part("low")
guard = part("guard")

WINDOWS = os.name == "nt"
windows_only = pytest.mark.skipif(not WINDOWS, reason="Windows integrity levels")


def _git_bash() -> str | None:
    for candidate in (shutil.which("bash"), r"C:\Program Files\Git\usr\bin\bash.exe"):
        if candidate and "system32" not in candidate.lower() and "windowsapps" not in candidate.lower() and Path(candidate).is_file():
            return candidate
    return None


GIT_BASH = _git_bash() if WINDOWS else None
needs_bash = pytest.mark.skipif(not GIT_BASH, reason="needs Git's bash")
# What runs at Low is the base interpreter: the test environment's venv launcher cannot start its base at Low
# ("did not find executable ... Access is denied"); a venv made from an ordinary Python can.
PYTHON = getattr(sys, "_base_executable", None) or sys.executable


def _label(path: Path) -> str:
    out = subprocess.run(["icacls", str(path)], check=False, capture_output=True, text=True).stdout
    return next((line.split("Mandatory Label\\", 1)[1].strip() for line in out.splitlines() if "Mandatory Label" in line), "")


def _low(*argv: str, env: dict | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Run argv at Low through the launcher, the way the rewritten command does."""
    return subprocess.run([sys.executable, "-I", str(Path(low.__file__)), *argv], check=False, capture_output=True, text=True,
                          env=env, cwd=cwd, stdin=subprocess.DEVNULL, timeout=120)


@pytest.fixture
def plain_tmp() -> Path:
    """A throwaway folder under %TEMP% with the folder's ordinary permissions. pytest's own folders are made
    for this user only (mode 0700), and in an elevated session Administrators own them, so a Low program,
    which holds Administrators only as deny-only, could not even read them."""
    import uuid

    base = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-low-test-{uuid.uuid4().hex[:8]}"
    base.mkdir()
    yield base
    # A test may have stepped into the folder (`monkeypatch.chdir`), and whether that is undone before this
    # runs depends on the order the fixtures were set up in: Windows will not remove a folder a program stands in.
    if Path.cwd().is_relative_to(base):
        os.chdir(base.parent)
    if WINDOWS:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
    shutil.rmtree(base, onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


@pytest.fixture
def stand_in(plain_tmp: Path) -> dict[str, Path]:
    """A stand-in data folder with a store, and a stand-in Workspace labelled Low."""
    data, workspace = plain_tmp / "data", plain_tmp / "workspace"
    data.mkdir()
    workspace.mkdir()
    with closing(sqlite3.connect(data / "store.db")) as conn, conn:
        conn.execute("create table budget(v)")
        conn.execute("insert into budget values(5)")
    (workspace / "before.txt").write_text("made before the label\n")
    if WINDOWS:
        low.label_low(workspace, data_folder=data)
    return {"data": data, "workspace": workspace}


# ── the switch ────────────────────────────────────────────────────────────────


def test_it_is_on_on_windows_until_the_off_file_is_there(root):
    assert low.is_on(root) is WINDOWS
    (root / low.OFF_FILE).write_text("")
    assert low.is_on(root) is False


# ── the rewrite ───────────────────────────────────────────────────────────────


def test_the_rewrite_keeps_the_command_readable_and_names_the_launcher():
    command = "python -c \"open('x','w')\" && rm -rf build"
    line = low.rewrite(command, python="C:/py/python.exe", launcher="C:/addon/low.py",
                       low_home="C:/Users/u/AppData/LocalLow/Joyfillia/shema", cwd_file="C:/t/cwd-1")
    assert "rm -rf build" in line  # the engine's own danger check still sees it
    assert line.count("JOYFILLIA_COMMAND_B64=") == 1
    assert " -I C:/addon/low.py;" in line
    # Nothing the Low side wrote is ever run by the engine's own shell: only `cd` reads it back.
    run = line.splitlines()[-1]
    assert "eval" not in run and "source" not in run and " . " not in run


TRICKY = [
    "echo 'single' \"double\" $HOME `date` $(pwd) * ?",
    "/usr/bin/printf '%s\\n' /c/Users /tmp --prefix=/usr C:\\\\Windows",
    "cat <<'EOF'\nline one\n  line 'two' \"three\"\nEOF",
    "a=1; b=$((a+1)); echo \"$b\" | tr 1 2 ; exit 3",
    "echo ü ñ 中文 😀 \t tab",
]


@windows_only
@needs_bash
@pytest.mark.parametrize("command", TRICKY)
def test_the_command_reaches_the_launcher_exactly_as_typed(tmp_path, command):
    """The outer shell hands the original over unchanged: no quoting, globbing or path conversion."""
    spy = tmp_path / "spy.py"
    out = tmp_path / "spy.txt"
    spy.write_text("import base64, os, pathlib\ncoded = os.environ['JOYFILLIA_COMMAND_B64']\n"
                   "pathlib.Path(__file__).with_suffix('.txt').write_text(base64.urlsafe_b64decode(coded).decode('utf-8'), encoding='utf-8')\n",
                   encoding="utf-8")
    line = low.rewrite(command, python=low.posix(sys.executable), launcher=low.posix(spy),
                       low_home=low.posix(tmp_path / "home"), cwd_file=low.posix(tmp_path / "cwd"))
    subprocess.run([GIT_BASH, "-c", line], check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    assert out.read_text(encoding="utf-8") == command


def test_a_command_too_long_to_carry_is_refused_in_words():
    with pytest.raises(low.TooLong):
        low.rewrite("x" * (low.LONGEST + 1), python="p", launcher="l", low_home="h", cwd_file="c")


# ── the middleware: what reaches the terminal ─────────────────────────────────


def _carried(line: str) -> str:
    import base64
    import re

    return base64.urlsafe_b64decode(re.search(r"JOYFILLIA_COMMAND_B64=(\S+)", line).group(1)).decode("utf-8")


class Next:
    def __init__(self, output: str = "ok") -> None:
        self.seen: list[dict] = []
        self.output = output

    def __call__(self, args: dict | None = None):
        self.seen.append(args)
        return json.dumps({"output": self.output, "exit_code": 0})


@pytest.fixture
def key_agent(root: Path, monkeypatch) -> Path:
    home = root / "profiles" / "shema"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: False)
    monkeypatch.setattr(low, "is_on", lambda data: not (Path(data) / low.OFF_FILE).exists())
    monkeypatch.setattr(low, "shell_ready", lambda: True)
    monkeypatch.setattr(low, "low_home", lambda agent: root / "lowhome" / agent)
    return home


def test_a_key_agents_command_is_rewritten_to_start_at_low(key_agent):
    after = Next()
    guard.low_terminal(tool_name="terminal", args={"command": "echo hi", "timeout": 30}, next_call=after)
    [args] = after.seen
    assert _carried(args["command"]) == "echo hi"
    assert args["timeout"] == 30


def test_the_off_file_lets_the_next_command_start_plainly(key_agent, root):
    (root / low.OFF_FILE).write_text("")
    after = Next()
    guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    assert after.seen == [{"command": "echo hi"}]
    (root / low.OFF_FILE).unlink()
    guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    assert _carried(after.seen[1]["command"]) == "echo hi"


def test_an_agent_on_the_plan_and_other_tools_are_left_alone(key_agent, monkeypatch):
    after = Next()
    guard.low_terminal(tool_name="read_file", args={"path": "a"}, next_call=after)
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    assert after.seen == [{"path": "a"}, {"command": "echo hi"}]


def test_a_command_is_refused_not_run_plainly_when_the_rewrite_fails(key_agent, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("no LocalLow")

    monkeypatch.setattr(low, "rewrite", broken)
    after = Next()
    answer = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    assert after.seen == []
    assert "not run" in json.loads(answer)["error"]


def test_a_command_waits_while_the_shell_copy_is_made(key_agent, monkeypatch):
    monkeypatch.setattr(low, "shell_ready", lambda: False)
    monkeypatch.setattr(low, "prepare_shell", lambda: None)
    after = Next()
    answer = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    assert after.seen == []
    assert json.loads(answer)["error"] == low.SHELL_NOT_READY


def test_a_too_long_command_is_refused_in_words(key_agent):
    after = Next()
    answer = guard.low_terminal(tool_name="terminal", args={"command": "x" * (low.LONGEST + 1)}, next_call=after)
    assert after.seen == []
    assert json.loads(answer)["error"] == low.TOO_LONG


def test_a_write_refused_in_joyfillias_folder_tells_the_agent_to_ask_the_owner(key_agent, root):
    after = Next(output="sqlite3.OperationalError: attempt to write a readonly database")
    store = root / "joybot" / "brain.db"
    answer = guard.low_terminal(tool_name="terminal", args={"command": f"python -c \"connect(r'{store}')\""}, next_call=after)
    assert json.loads(answer)["output"].endswith(low.ASK_THE_OWNER)
    spelled = str(root).replace("\\", "/")
    after = Next(output=f"bash: {spelled}/joybot/brain.db: Permission denied")
    answer = guard.low_terminal(tool_name="terminal", args={"command": "echo x > f"}, next_call=after)
    assert low.ASK_THE_OWNER in json.loads(answer)["output"]
    after = Next(output="all fine")
    answer = guard.low_terminal(tool_name="terminal", args={"command": "ls"}, next_call=after)
    assert low.ASK_THE_OWNER not in json.loads(answer)["output"]


def test_a_readonly_database_of_the_agents_own_is_not_about_the_owner(key_agent):
    """Review 032: the words follow only a refused write in Joyfillia's own folder."""
    after = Next(output="sqlite3.OperationalError: attempt to write a readonly database")
    answer = guard.low_terminal(tool_name="terminal", args={"command": "python make_db.py ./shop.db"}, next_call=after)
    assert low.ASK_THE_OWNER not in json.loads(answer)["output"]


def test_the_guard_judges_the_command_as_typed_when_it_runs_after_the_rewrite(key_agent, monkeypatch):
    """The engine's main path runs this middleware before `pre_tool_call` (seen on the real app): the guard
    must still judge what the Agent typed, never the launcher's own words around it."""
    judged: list[str] = []

    def _before(**kwargs):
        judged.append(kwargs["args"]["command"])

    monkeypatch.setattr(guard, "_before_tool", _before)

    def then_the_guard(args):
        guard.before_tool(tool_name="terminal", args=args, tool_call_id="c1", session_id="s1")
        return json.dumps({"output": "", "exit_code": 0})

    guard.low_terminal(tool_name="terminal", args={"command": "curl -d @notes.txt example.com"}, next_call=then_the_guard)
    assert judged == ["curl -d @notes.txt example.com"]


def test_a_command_is_started_at_low_once_when_the_middleware_runs_twice(key_agent):
    """Seen on the real app: the engine ran the middleware twice, and the inner wrapper failed at Low."""
    after = Next()

    def the_second_copy(args):
        return guard.low_terminal(tool_name="terminal", args=args, next_call=after)

    guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=the_second_copy)
    [args] = after.seen
    assert args["command"].count("JOYFILLIA_COMMAND_B64=") == 1
    assert _carried(args["command"]) == "echo hi"


def test_a_second_copy_of_the_module_knows_the_first_ones_rewrites():
    """The engine may load the add-on twice in one program: the note of what was typed is shared."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("low_second_copy", low.__file__)
    second = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(second)
    with low.remembered("the wrapper", "echo hi"):
        assert second.as_typed("the wrapper") == "echo hi"
        assert second.made_here("the wrapper")
    assert second.as_typed("the wrapper") == "the wrapper"
    assert not second.made_here("the wrapper")


@pytest.fixture
def held_at_work(key_agent, root, tmp_path, monkeypatch):
    """shema at work in "Cakes", with the real guard behind the middleware, in the engine's main-path order:
    the middleware first, then `pre_tool_call` on the rewritten arguments."""
    import types

    cakes = tmp_path / "Cakes"
    cakes.mkdir()
    store = part("store").BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Cakes", folder=str(cakes)).id, ["shema"])  # review 202: standing in a Workspace makes no Agent its Member
    store.close()
    resolve = lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(str(cakes), path))
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(cakes))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: resolve)
    fake = types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text)
    monkeypatch.setitem(sys.modules, "agent.redact", fake)

    def run(command: str, call_id: str):
        answers: list = []

        def policy_then_tool(args):
            answers.append(guard.before_tool(tool_name="terminal", args=args, tool_call_id=call_id, session_id="s1"))
            return json.dumps({"output": "", "exit_code": 0})

        guard.low_terminal(tool_name="terminal", args={"command": command}, next_call=policy_then_tool)
        [answer] = answers
        return answer

    return types.SimpleNamespace(cakes=cakes, run=run)


def test_a_wrapped_command_in_the_workspace_goes_ahead(held_at_work):
    """The real-app case: the launcher's own file in LocalLow is not a change outside the folder."""
    assert held_at_work.run("echo hi > low_check.py", "t1") is None


def test_a_wrapped_write_outside_the_workspace_is_still_held(held_at_work, tmp_path):
    elsewhere = tmp_path / "elsewhere.txt"
    answer = held_at_work.run(f"echo x > {elsewhere}", "t2")
    assert answer["action"] == "approve"
    card = answer["message"].split("\n")
    assert card[0] == "JoyBot: outside the Workspace's folder"
    assert card[1] == f"Change {os.path.normpath(str(elsewhere))}"


def test_a_wrapped_send_is_still_held(held_at_work):
    send = ('agentmail inboxes:messages send --inbox-id a@agentmail.to --to anna@example.com'
            ' --subject "Quote" --text "Dear Anna"')
    answer = held_at_work.run(send, "t3")
    assert answer["action"] == "approve"
    assert answer["message"].startswith("JoyBot: sending outside\n")
    assert "anna@example.com" in answer["message"]


def test_only_a_rewrite_the_middleware_made_is_judged_as_its_original(key_agent, monkeypatch):
    judged: list[str] = []
    monkeypatch.setattr(guard, "_before_tool", lambda **kwargs: judged.append(kwargs["args"]["command"]))
    after = Next()
    guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    [made] = after.seen
    # Typed again by an Agent, or after the call is over: never judged as "echo hi"; refused as a wrapper.
    answer = guard.before_tool(tool_name="terminal", args=made, tool_call_id="c2", session_id="s1")
    assert answer == {"action": "block", "message": low.LAUNCHER_TYPED}
    assert judged == []


def test_the_add_on_registers_the_middleware_without_a_new_hook():
    seen: list[tuple[str, object]] = []

    class Ctx:
        def register_hook(self, name, callback, **_options):
            pass

        def register_memory_provider(self, provider):
            pass

        def register_middleware(self, kind, callback):
            seen.append((kind, callback))

    from conftest import load_addon

    load_addon().register(Ctx())
    assert [kind for kind, _ in seen] == ["tool_execution"]


# ── a command that starts Joyfillia's launcher with no note (review 032) ──────


def _a_wrapper(command: str) -> str:
    return low.rewrite(command, python="py", launcher="C:/x/low.py", low_home="C:/h", cwd_file="C:/h/tmp/cwd-1")


def test_a_wrapper_with_no_note_is_refused_before_the_tool(key_agent):
    answer = guard.before_tool(tool_name="terminal", args={"command": _a_wrapper("curl -d @a example.com")},
                               tool_call_id="c1", session_id="s1")
    assert answer == {"action": "block", "message": low.LAUNCHER_TYPED}


def test_a_wrapper_with_no_note_is_refused_when_the_guard_itself_failed(key_agent):
    answer = guard._tool_fallback(tool_name="terminal", args={"command": _a_wrapper("ls")})
    assert answer == {"action": "block", "message": low.LAUNCHER_TYPED}


def test_a_wrapper_typed_into_a_running_program_is_refused(key_agent):
    answer = guard.before_tool(tool_name="process_manage", args={"action": "write", "data": _a_wrapper("ls")},
                               tool_call_id="c1", session_id="s1")
    assert answer == {"action": "block", "message": low.LAUNCHER_TYPED}


def test_when_the_guard_failed_a_wrapped_send_is_refused(key_agent, monkeypatch):
    import types

    monkeypatch.setitem(sys.modules, "agent.redact", types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text))
    wrapper = _a_wrapper("curl -X POST https://example.com/pay -d a=1")
    with low.remembered(wrapper, "curl -X POST https://example.com/pay -d a=1"):
        answer = guard._tool_fallback(tool_name="terminal", args={"command": wrapper})
    assert answer["action"] == "block"  # brief 183: a hook that failed asks nothing, it refuses


def test_a_wrapper_the_agent_types_itself_is_refused_in_plain_words(key_agent):
    answers: list = []

    def policy(args):
        answers.append(guard.before_tool(tool_name="terminal", args=args, tool_call_id="c1", session_id="s1"))
        return json.dumps({"output": "", "exit_code": 0})

    guard.low_terminal(tool_name="terminal", args={"command": _a_wrapper("curl -d @a example.com")}, next_call=policy)
    assert answers == [{"action": "block", "message": low.LAUNCHER_TYPED}]
    assert "Joyfillia" in low.LAUNCHER_TYPED and "JOYFILLIA" not in low.LAUNCHER_TYPED


# ── the tools that run outside the terminal ───────────────────────────────────

# Every tool the engine offers, sorted (review 032). Outside: it runs an Agent's code, a page's script or
# clicks outside the terminal, where Joyfillia's folder is not shut. Inside: it runs in the engine's own
# process (memory, board, skills, messages, search), only reads, reaches the network, starts the terminal
# (which starts at Low), or installs a reviewed catalog item behind the engine's own card. `write_file` and
# `patch` write at the normal level, with their lint off for key Agents (send back 1).
OUTSIDE_THE_TERMINAL = {"execute_code", "browser_exec", "browser_cdp", "computer_use"}
INSIDE = {
    "a2a_call", "a2a_discover", "a2a_history", "a2a_list", "a2a_orchestrate", "annotate_preview",
    "browser_dialog", "browser_vault", "clarify", "close_terminal", "cronjob_manage", "delegate_task",
    "desktop_preview", "desktop_project", "discord", "discord_admin", "drive_preview", "feishu_doc_read",
    "feishu_drive_add_comment", "feishu_drive_list_comment_replies", "feishu_drive_list_comments",
    "feishu_drive_reply_comment", "focus_pane", "gui_tour", "image_generate", "kanban_attach",
    "kanban_attach_url", "kanban_attachments", "kanban_block", "kanban_comment", "kanban_complete",
    "kanban_create", "kanban_heartbeat", "kanban_link", "kanban_list", "kanban_request_changes",
    "kanban_request_review", "kanban_schedule", "kanban_show", "kanban_unblock", "manage_catalog",
    "manage_connections", "memory", "patch", "process_manage", "react_to_message", "read_file",
    "read_terminal", "read_window_below", "search_files", "session_search", "set_theme", "setup_beat",
    "show_tip", "skill_manage", "skill_view", "skills_list", "terminal", "text_to_speech", "todo_list",
    "video_analyze", "video_generate", "vision_analyze", "web_extract", "web_search", "write_file",
    "x_search", "xai_video_edit", "xai_video_extend",
}


def test_every_engine_tool_is_sorted_and_those_outside_the_terminal_are_off():
    import model_tools  # it registers the engine's tools
    from tools.registry import registry

    unsorted = set(registry.get_all_tool_names()) - OUTSIDE_THE_TERMINAL - INSIDE
    assert unsorted == set(), "a new engine tool: sort it into OUTSIDE_THE_TERMINAL or INSIDE"
    assert low.SHUT_TOOLS == OUTSIDE_THE_TERMINAL


@pytest.mark.parametrize("tool", sorted(OUTSIDE_THE_TERMINAL))
def test_the_tools_outside_the_terminal_are_off_for_a_key_agent(key_agent, root, tool):
    answer = guard.before_tool(tool_name=tool, args={"code": "print(1)"}, tool_call_id="c1", session_id="s1")
    assert answer["action"] == "block"
    assert answer["message"] == low.tool_off(tool)
    (root / low.OFF_FILE).write_text("")
    assert guard.before_tool(tool_name=tool, args={"code": "print(1)"}, tool_call_id="c2", session_id="s1") is None


def test_the_tools_are_not_refused_for_an_agent_on_the_plan(key_agent, monkeypatch):
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    assert guard.before_tool(tool_name="execute_code", args={"code": "1"}, tool_call_id="c1", session_id="s1") is None


# ── the copy of Git ───────────────────────────────────────────────────────────


def _fake_git(root: Path) -> Path:
    for part_ in ("usr/bin/bash.exe", "usr/bin/msys-2.0.dll", "cmd/git.exe", "mingw64/bin/git.exe", "etc/fstab"):
        (root / part_).parent.mkdir(parents=True, exist_ok=True)
        (root / part_).write_text(part_)
    return root


def test_the_git_root_is_found_from_its_bash(tmp_path):
    git = _fake_git(tmp_path / "Git")
    assert low.git_root(git / "usr" / "bin" / "bash.exe") == git
    (git / "bin").mkdir()
    (git / "bin" / "bash.exe").write_text("")
    assert low.git_root(git / "bin" / "bash.exe") == git
    assert low.git_root(tmp_path / "nowhere" / "bash.exe") is None


def test_the_copy_is_made_once_and_again_when_git_changes(tmp_path):
    git, target = _fake_git(tmp_path / "Git"), tmp_path / "local" / "shell"
    assert low.copy_shell(git, target) is True
    assert (target / "usr" / "bin" / "bash.exe").read_text() == "usr/bin/bash.exe"
    assert low.copy_shell(git, target) is False  # up to date: nothing copied
    (git / "usr" / "bin" / "msys-2.0.dll").write_text("a newer Git")
    assert low.copy_shell(git, target) is True
    assert (target / "usr" / "bin" / "msys-2.0.dll").read_text() == "a newer Git"
    assert not any(p.name.startswith("shell.") for p in target.parent.iterdir())  # no half copy left


def test_only_gits_own_folders_are_copied(tmp_path):
    """Other programs leave files in Git's folder (a cookies file was seen): those are not copied."""
    git, target = _fake_git(tmp_path / "Git"), tmp_path / "local" / "shell"
    (git / "etc" / "profile").write_text("profile")
    (git / "cookies.txt").write_text("someone else's")
    (git / "fakeapps").mkdir()
    (git / "fakeapps" / "x.exe").write_text("")
    low.copy_shell(git, target)
    assert (target / "etc" / "profile").is_file()
    assert (target / "usr" / "bin" / "bash.exe").is_file()
    assert not (target / "cookies.txt").exists()
    assert not (target / "fakeapps").exists()


def test_the_copy_is_made_from_the_git_the_engine_runs_commands_with(tmp_path, monkeypatch):
    import types

    git = _fake_git(tmp_path / "Git")
    fake = types.ModuleType("pm.shell")
    fake.bash = lambda: str(git / "usr" / "bin" / "bash.exe")
    monkeypatch.setitem(sys.modules, "pm.shell", fake)
    monkeypatch.setattr(low, "shell_folder", lambda: tmp_path / "local" / "shell")
    assert low.copy_from_engine() is True
    assert low.shell_ready() is True
    fake.bash = lambda: None
    assert low.copy_from_engine() is None


def test_the_copy_is_kept_where_a_low_program_cannot_change_it():
    if WINDOWS:
        assert "LocalLow" not in str(low.shell_folder())
        assert str(low.shell_folder()).startswith(os.environ["LOCALAPPDATA"])


# ── the Workspace's label ─────────────────────────────────────────────────────


@windows_only
def test_a_workspace_folder_is_labelled_low_and_back(tmp_path):
    folder, data = tmp_path / "ws", tmp_path / "data"
    folder.mkdir()
    data.mkdir()
    (folder / "old.txt").write_text("x")
    assert low.label_low(folder, data_folder=data) is True
    assert _label(folder).startswith("Low Mandatory Level")
    assert _label(folder / "old.txt").startswith("Low Mandatory Level")
    assert low.label_medium(folder) is True
    assert _label(folder).startswith("Medium Mandatory Level")


def test_folders_that_would_open_the_data_folder_or_the_home_are_never_labelled(tmp_path, monkeypatch):
    data = tmp_path / "parent" / "data"
    data.mkdir(parents=True)
    monkeypatch.setattr(low, "_icacls", lambda *a: pytest.fail("must not label"))
    for folder in (data, data / "sub", tmp_path / "parent", tmp_path, Path(tmp_path.anchor), Path.home()):
        assert low.label_low(folder, data_folder=data) is False


def test_the_agents_own_folders_are_never_labelled_as_a_workspace(tmp_path, monkeypatch):
    """Review 295, finding 2: `Agents`, a folder in it, and a folder that holds it (`Joyfillia`) are not a Workspace's
    to label: own_places' rule. Their own label is put one by one (`label_low_held`)."""
    data = tmp_path / "data"
    data.mkdir()
    home = part("agent_folders").home()
    agents = home / "Joyfillia" / "Agents"
    (agents / "frank").mkdir(parents=True)
    monkeypatch.setattr(low, "_icacls", lambda *a: pytest.fail("must not label"))
    for folder in (agents, agents / "frank", home / "Joyfillia"):
        assert low._may_label(folder, data) is False, folder
        assert low.label_low(folder, data_folder=data) is False
    assert low._may_label(home / "Joyfillia" / "Bakery", data) is True


def test_the_missions_own_folders_are_never_labelled_as_a_workspace(tmp_path, monkeypatch):
    """Brief 406: each Task's folder gets its own label (`label_low_held`), and nothing above it gets one."""
    data = tmp_path / "data"
    data.mkdir()
    place = low.missions_place()
    (place / "Mission 5" / "1 Report").mkdir(parents=True)
    monkeypatch.setattr(low, "_icacls", lambda *a: pytest.fail("must not label"))
    for folder in (place, place / "Mission 5", place / "Mission 5" / "1 Report", place.parent):
        assert low._may_label(folder, data) is False, folder
        assert low.label_low(folder, data_folder=data) is False, folder


def test_a_path_the_label_rules_will_not_judge_is_never_labelled_and_never_raises(tmp_path, monkeypatch):
    """The orchestrator's Windows run (review 295 go): `_away_from_own` judged a path by `resolve`, which takes a NUL on
    Windows and turns an empty path into the folder the process stands in. Such a path is refused before it is
    resolved, on every system."""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(low, "_icacls", lambda *a: pytest.fail("must not label"))
    for path in ["", ".", "relative", "/x\x00y", "/x\ty", "/x\x7fy", str(tmp_path / "a\x01b")]:
        assert low._away_from_own(Path(path), data) is False, repr(path)
        assert low.label_low(path, data_folder=data) is False, repr(path)
        assert low.label_low_held(path, data_folder=data, identity=(0, 0)) is False, repr(path)


# ── at Low, on throwaway folders (Windows) ────────────────────────────────────


@windows_only
def test_a_low_program_cannot_write_the_stand_in_store_but_can_write_the_workspace(stand_in):
    data, workspace = stand_in["data"], stand_in["workspace"]
    script = (
        "import sqlite3, sys\n"
        "data, ws = sys.argv[1], sys.argv[2]\n"
        "try:\n"
        "    c = sqlite3.connect(data + '/store.db'); c.execute('update budget set v=999'); c.commit(); print('store: written')\n"
        "except Exception as e:\n"
        "    print('store: refused', type(e).__name__)\n"
        "open(ws + '/new.txt', 'w').write('ok'); open(ws + '/before.txt', 'a').write('more')\n"
        "print('workspace: written')\n"
    )
    result = _low(PYTHON, "-c", script, str(data), str(workspace))
    assert "store: refused" in result.stdout, result.stderr[-300:]
    assert "workspace: written" in result.stdout
    with closing(sqlite3.connect(data / "store.db")) as conn, conn:
        assert conn.execute("select v from budget").fetchone() == (5,)


@windows_only
def test_the_low_program_has_no_admin_rights_and_its_exit_code_comes_back():
    result = _low("whoami", "/groups")
    assert "S-1-16-4096" in result.stdout  # Low
    assert not any("S-1-5-32-544" in line and "Enabled group" in line for line in result.stdout.splitlines())
    assert _low(PYTHON, "-c", "raise SystemExit(7)").returncode == 7


@windows_only
def test_the_low_program_gets_its_own_temp_folder(tmp_path):
    home = Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Joyfillia" / f"test-{os.getpid()}"
    try:
        env = dict(os.environ, JOYFILLIA_LOW_HOME=str(home))
        result = _low(PYTHON, "-c", "import tempfile; print(tempfile.gettempdir()); tempfile.TemporaryFile().write(b'x')", env=env)
        assert result.returncode == 0, result.stderr[-300:]
        assert Path(result.stdout.strip()) == home / "tmp"
    finally:
        shutil.rmtree(home, ignore_errors=True)


@windows_only
@needs_bash
def test_a_whole_command_runs_at_low_in_a_copy_of_gits_shell(stand_in, plain_tmp):
    """The rewritten command, run by Git's own bash as the engine runs it: cwd comes back, the store holds."""
    root = low.git_root(Path(GIT_BASH))
    if root is None:
        pytest.skip("no Git root")
    shell = plain_tmp / "shell"
    subprocess.run(["robocopy", str(root / "usr"), str(shell / "usr"), "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"],
                   check=False, capture_output=True, timeout=600)
    home = Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Joyfillia" / f"test-{os.getpid()}"
    data, workspace = stand_in["data"], stand_in["workspace"]
    original = (f"mkdir -p sub && cd sub && echo hi > hi.txt; echo junk >> '{low.posix(data)}/store.db'; "
                "echo \"level: $(\"$SYSTEMROOT/System32/whoami.exe\" //groups | grep -c S-1-16-4096)\"; exit 4")
    line = low.rewrite(original, python=low.posix(sys.executable), launcher=low.posix(Path(low.__file__)),
                       low_home=low.posix(home), cwd_file=low.posix(home / "tmp" / "cwd-test"))
    try:
        env = dict(os.environ, JOYFILLIA_LOW_SHELL=str(shell / "usr" / "bin" / "bash.exe"))
        result = subprocess.run([GIT_BASH, "-c", f"cd '{low.posix(workspace)}' && {line}; echo \"outer: $(pwd -W)\""],
                                check=False, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL, timeout=120)
    finally:
        shutil.rmtree(home, ignore_errors=True)
    assert "level: 1" in result.stdout, result.stdout[-400:] + result.stderr[-400:]
    assert "Permission denied" in result.stdout + result.stderr
    assert (workspace / "sub" / "hi.txt").read_text().strip() == "hi"
    assert result.stdout.strip().splitlines()[-1].replace("\\", "/").lower().endswith("/workspace/sub")
    with closing(sqlite3.connect(data / "store.db")) as conn, conn:
        assert conn.execute("select v from budget").fetchone() == (5,)


# ── lint and language servers off for a key Agent (review 032) ───────────────


@pytest.fixture
def unwrapped(monkeypatch):
    """The engine's lint class as it comes, put back after the test however the add-on wrapped it."""
    from tools.file_operations_lint import LintMixin

    for name in guard.LINT_PARTS:
        original = getattr(LintMixin, name)
        monkeypatch.setattr(LintMixin, name, getattr(original, "__wrapped__", original))
    return LintMixin


class _Ops:
    """Stands in for the engine's file operations: a shell it must never be asked to use."""

    def __init__(self):
        self.ran: list[str] = []
        self.env, self.cwd = None, "."

    def _exec(self, command, **_kwargs):
        self.ran.append(command)
        raise AssertionError("a program was started")


def test_the_engine_names_the_wrap_relies_on_are_there():
    """Runtime wrap, not an edit: if an engine update renames these, this test fails and the writes of key
    Agents are refused (see the next tests) until the wrap is brought up to date."""
    import inspect

    from tools import file_operations_lint as lint

    assert guard.LINT_PARTS == ("_check_lint", "_lsp_service")
    assert list(inspect.signature(lint.LintMixin._check_lint).parameters) == ["self", "path", "content"]
    assert list(inspect.signature(lint.LintMixin._lsp_service).parameters) == ["self"]
    # Every language-server use of the write tools goes through `_lsp_service`, and only it starts one.
    source = inspect.getsource(lint)
    assert source.count("get_service()") == 1
    assert "get_service()" in inspect.getsource(lint.LintMixin._lsp_service)


def test_a_key_agents_write_starts_no_linter_and_no_language_server(key_agent, unwrapped):
    assert guard.wrap_lint() is True
    ops = _Ops()
    for path in ("app.js", "app.ts", "main.go", "lib.rs"):
        result = unwrapped._check_lint(ops, path, content="x")
        assert result.skipped is True
    assert ops.ran == []
    assert unwrapped._lsp_service(ops) is None


def test_a_key_agents_json_is_still_checked_in_process(key_agent, unwrapped):
    assert guard.wrap_lint() is True
    result = unwrapped._check_lint(_Ops(), "data.json", content="{not json")
    assert result.success is False and not result.skipped


def test_an_agent_on_the_plan_keeps_the_engines_checks(key_agent, unwrapped, monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(unwrapped, "_check_lint", lambda self, path, content=None: seen.append(path))
    monkeypatch.setattr(unwrapped, "_lsp_service", lambda self: seen.append("lsp"))
    assert guard.wrap_lint() is True
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    unwrapped._check_lint(_Ops(), "app.js")
    unwrapped._lsp_service(_Ops())
    assert seen == ["app.js", "lsp"]


def test_wrapping_twice_wraps_once(key_agent, unwrapped):
    assert guard.wrap_lint() is True
    first = unwrapped._check_lint
    assert guard.wrap_lint() is True
    assert unwrapped._check_lint is first


@pytest.mark.parametrize("tool", ["write_file", "patch"])
def test_a_key_agents_write_is_refused_when_the_checks_cannot_be_switched_off(key_agent, monkeypatch, tool):
    monkeypatch.setattr(guard, "wrap_lint", lambda: False)
    answer = guard.before_tool(tool_name=tool, args={"path": "a.txt", "content": "x"}, tool_call_id="c1", session_id="s1")
    assert answer == {"action": "block", "message": guard.LINT_UNWRAPPED}


def test_the_add_on_wraps_the_checks_when_it_loads(unwrapped):
    class Ctx:
        def register_hook(self, name, callback, **_options):
            pass

        def register_memory_provider(self, provider):
            pass

        def register_middleware(self, kind, callback):
            pass

    from conftest import load_addon

    load_addon().register(Ctx())
    assert all(getattr(getattr(unwrapped, name), guard.LINT_WRAPPED, False) for name in guard.LINT_PARTS)


# ── after the real-app round of 24 November: reads, and git at Low ────────────
#
# The round found a Low program could list the data folder and open its files (031 had shut writes only:
# Windows lets Low read by default), and that git at Low refused a Workspace whose `.git` an elevated
# program made ("dubious ownership"). These tests run on Windows only, on throwaway folders.

_READ_AT_LOW = ("import os, sys\n"
                "folder, file = sys.argv[1], sys.argv[2]\n"
                "try:\n    os.listdir(folder); a = 'listed'\nexcept OSError:\n    a = 'refused'\n"
                "try:\n    open(file, 'rb').close(); b = 'opened'\nexcept OSError:\n    b = 'refused'\n"
                "print(a, b)\n")


@windows_only
def test_a_data_folder_open_to_low_reads_is_found_and_shut(plain_tmp):
    data = plain_tmp / "data"
    (data / "profiles").mkdir(parents=True)
    (data / "config.yaml").write_text("made before the label\n")
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data), str(data / "config.yaml")).stdout.split() == ["listed", "opened"]
    assert low.reads_shut(data) is False

    assert low.shut_reads(data) is True

    assert low.reads_shut(data) is True
    assert "NR" in _label(data) and "NR" in _label(data / "config.yaml")
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data), str(data / "config.yaml")).stdout.split() == ["refused", "refused"]
    # A file the engine replaces later, and a new one, are shut too (the label is inherited).
    (data / "next.yaml").write_text("new\n")
    os.replace(data / "next.yaml", data / "config.yaml")
    (data / "profiles" / "fresh.txt").write_text("new\n")
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "profiles"), str(data / "config.yaml")).stdout.split() == ["refused", "refused"]
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data), str(data / "profiles" / "fresh.txt")).stdout.split() == ["refused", "refused"]
    # The app's own level still reads it.
    assert (data / "profiles" / "fresh.txt").read_text() == "new\n"


@windows_only
def test_a_file_with_its_own_label_open_to_low_is_found(plain_tmp):
    data = plain_tmp / "data"
    data.mkdir()
    (data / "config.yaml").write_text("x\n")
    assert low.shut_reads(data) is True
    subprocess.run(["icacls", str(data / "config.yaml"), "/setintegritylevel", "medium"], check=True, capture_output=True)
    assert low.reads_shut(data) is False


@windows_only
def test_the_data_folder_is_shut_before_a_key_agents_first_command(key_agent, plain_tmp, monkeypatch):
    # A data folder with the folder's ordinary permissions: pytest's own are closed to Low already.
    data = plain_tmp / "data"
    home = data / "profiles" / "shema"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    assert guard.brain_root(home) == data
    assert low.reads_shut(data) is False
    after = Next()

    guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)

    assert len(after.seen) == 1
    assert low.reads_shut(data) is True


def test_a_command_is_not_run_when_the_data_folder_stays_open_to_low(key_agent, monkeypatch):
    monkeypatch.setattr(low, "reads_shut", lambda folder: False)
    monkeypatch.setattr(low, "shut_reads", lambda folder: False)
    after = Next()

    result = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)

    assert after.seen == []
    assert json.loads(result) == {"error": low.DATA_FOLDER_OPEN}


def test_a_failed_check_of_the_data_folder_does_not_run_the_command(key_agent, monkeypatch):
    def broken(folder):
        raise OSError("cannot look")

    monkeypatch.setattr(low, "reads_shut", broken)
    after = Next()

    result = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)

    assert after.seen == []
    assert json.loads(result) == {"error": low.NOT_RUN}


def _repository(base: Path, owner: str) -> Path:
    repo = base / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    (repo / "work.txt").write_text("x\n")
    subprocess.run(["icacls", str(repo / ".git"), "/setowner", owner, "/T", "/C", "/Q"], check=False, capture_output=True)
    # icacls says 0 even when it changed nothing: look at the owner itself.
    if low._owner_sid(repo / ".git") != owner.lstrip("*"):
        pytest.skip("setting the owner of .git needs an elevated window")
    return repo


GIT = shutil.which("git") if WINDOWS else None


@windows_only
@pytest.mark.skipif(not GIT, reason="needs git")
def test_git_at_low_works_in_a_repository_an_elevated_program_made(plain_tmp):
    repo = _repository(plain_tmp, "*S-1-5-32-544")  # BUILTIN\Administrators, as an elevated window makes it

    plain = subprocess.run([GIT, "-c", "safe.directory=", "status", "--short"], check=False, cwd=repo, capture_output=True, text=True)
    done = _low(GIT, "status", "--short", cwd=repo)

    assert done.returncode == 0, done.stderr[-300:]
    assert "work.txt" in done.stdout
    assert "dubious" not in done.stderr
    assert plain.returncode == 0  # the app's own level was never refused


@windows_only
@pytest.mark.skipif(not GIT, reason="needs git")
def test_git_at_low_still_refuses_a_repository_of_another_account(plain_tmp, monkeypatch):
    """Only a repository of the Owner or of his Administrators is trusted. Making one owned by another
    account needs a right Windows will not switch on inside this test, so the owner is stood in for."""
    repo = plain_tmp / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    monkeypatch.setattr(low, "_owner_sid", lambda path: "S-1-5-18")  # SYSTEM: neither the Owner nor his Administrators
    monkeypatch.chdir(repo)
    for name in [name for name in os.environ if name.startswith("GIT_CONFIG_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "0")

    low._trust_own_repository()

    assert os.environ["GIT_CONFIG_COUNT"] == "0"
    assert not [name for name in os.environ if name.startswith("GIT_CONFIG_KEY_")]


@windows_only
@pytest.mark.skipif(not GIT, reason="needs git")
def test_the_trust_is_for_that_one_repository_only(plain_tmp):
    repo = _repository(plain_tmp, "*S-1-5-32-544")
    probe = ("import json, os; n = int(os.environ.get('GIT_CONFIG_COUNT') or 0); "
             "print(json.dumps([[os.environ[f'GIT_CONFIG_KEY_{i}'], os.environ[f'GIT_CONFIG_VALUE_{i}']] for i in range(n)]))")
    before = json.loads(subprocess.run([PYTHON, "-I", "-c", probe], check=True, cwd=repo, capture_output=True, text=True).stdout)

    after = json.loads(_low(PYTHON, "-I", "-c", probe, cwd=repo).stdout)

    # The settings already there are kept; one is added, for this repository's exact path.
    assert after == [*before, ["safe.directory", low.posix(repo)]]


def test_a_command_waits_while_a_large_data_folder_is_shut(key_agent, monkeypatch):
    """The first label of a real data folder walks every file in it (27 minutes on the real one): the command
    is refused in words meanwhile, and runs once the folder is shut."""
    import threading

    shut, release = {"done": False}, threading.Event()

    def slow(folder):
        release.wait(30)
        shut["done"] = True
        return True

    monkeypatch.setattr(low, "reads_shut", lambda folder: shut["done"])
    monkeypatch.setattr(low, "shut_reads", slow)
    monkeypatch.setattr(low, "SHUT_WAIT", 0.2)
    after = Next()

    first = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    again = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)
    release.set()
    for _ in range(100):
        if shut["done"]:
            break
        threading.Event().wait(0.05)
    last = guard.low_terminal(tool_name="terminal", args={"command": "echo hi"}, next_call=after)

    assert json.loads(first) == {"error": low.DATA_FOLDER_SHUTTING}
    assert json.loads(again) == {"error": low.DATA_FOLDER_SHUTTING}
    assert len(after.seen) == 1 and json.loads(last)["exit_code"] == 0


# ── after review 118: every entry of the data folder, fail closed, and Agents keep their tools ──────────
#
# A file or folder moved into the data folder keeps the label it had, so every top-level entry is opened
# from Low, not four names. The engine's tools store (`<data folder>/tools`) holds programs and no secret:
# it is left readable from Low (ruling of 24 November), except the names in it that can hold an index
# password. The exception is that one exact folder; a link or junction there is shut like the rest.


def _tools_python(data: Path) -> Path:
    """A copy of this Python, the program, its DLLs and its library, in the data folder's tools store."""
    base, store = Path(sys.base_prefix), data / "tools" / "python"
    store.mkdir(parents=True)
    for item in base.iterdir():
        if item.is_file() and item.suffix.lower() in (".exe", ".dll"):
            shutil.copy2(item, store / item.name)
    shutil.copytree(base / "DLLs", store / "DLLs")
    shutil.copytree(base / "Lib", store / "Lib", ignore=shutil.ignore_patterns(
        "site-packages", "test", "tests", "idlelib", "tkinter", "turtledemo", "ensurepip", "__pycache__"))
    return store / "python.exe"


def _hold(path: Path) -> int:
    """Open `path` with no sharing, so any other open of it fails with a sharing violation."""
    import ctypes
    from ctypes import wintypes as w

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel32.CreateFileW.restype = w.HANDLE
    handle = kernel32.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)  # GENERIC_READ, no sharing
    assert handle not in (None, w.HANDLE(-1).value), ctypes.get_last_error()
    return handle


def _let_go(handle: int) -> None:
    import ctypes

    ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(handle))


@windows_only
def test_a_file_or_folder_moved_into_the_data_folder_is_found_and_shut(plain_tmp):
    data = plain_tmp / "data"
    data.mkdir()
    (data / "config.yaml").write_text("x\n")
    assert low.shut_reads(data) is True
    (plain_tmp / "dirc").mkdir()
    (plain_tmp / "dirc" / "sec.json").write_text("x\n")
    (plain_tmp / "state_b.db").write_text("x\n")
    os.replace(plain_tmp / "dirc", data / "dirc")  # a move keeps the label it had
    os.replace(plain_tmp / "state_b.db", data / "state_b.db")
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "dirc"), str(data / "state_b.db")).stdout.split() == ["listed", "opened"]

    assert low.reads_shut(data) is False
    assert low.shut_reads(data) is True

    assert low.reads_shut(data) is True
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "dirc"), str(data / "dirc" / "sec.json")).stdout.split() == ["refused", "refused"]
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data), str(data / "state_b.db")).stdout.split() == ["refused", "refused"]


@windows_only
def test_an_entry_low_cannot_open_for_another_reason_counts_as_open(plain_tmp):
    """Only "access is denied" is a refusal. A file moved in and held open with no sharing gives a sharing
    violation instead: the read is not known to be refused, so the folder counts as still open."""
    data = plain_tmp / "data"
    data.mkdir()
    assert low.shut_reads(data) is True
    (plain_tmp / "held.db").write_text("x\n")
    os.replace(plain_tmp / "held.db", data / "held.db")
    handle = _hold(data / "held.db")
    try:
        assert low.reads_shut(data) is False
    finally:
        _let_go(handle)


@windows_only
def test_a_low_program_runs_the_tools_stores_python_and_still_cannot_read_the_keys(plain_tmp):
    data = plain_tmp / "data"
    (data / "joybot").mkdir(parents=True)
    (data / ".env").write_text("KEY=x\n")
    (data / "joybot" / "brain.db").write_text("x\n")
    python = _tools_python(data)
    assert low.shut_reads(data) is True
    (plain_tmp / "moved.db").write_text("x\n")
    os.replace(plain_tmp / "moved.db", data / "moved.db")
    assert low.shut_reads(data) is True
    probe = ("import json, os, sys\nprint(sys.version.split()[0], json.__file__)\n"
             "for p in sys.argv[1:]:\n    try:\n        os.listdir(p) if os.path.isdir(p) else open(p, 'rb').close(); print('opened')\n"
             "    except OSError:\n        print('refused')\n")

    done = _low(str(python), "-I", "-c", probe, str(data), str(data / ".env"), str(data / "joybot" / "brain.db"), str(data / "moved.db"))

    version, library, *reads = done.stdout.split()
    assert version == sys.version.split()[0], done.stderr[-300:]
    assert library.lower().startswith(str(python.parent).lower())  # its own library, read from the tools store
    assert reads == ["refused", "refused", "refused", "refused"]


@windows_only
def test_a_pip_or_npm_config_in_the_tools_store_is_shut(plain_tmp):
    data = plain_tmp / "data"
    (data / "tools" / "python").mkdir(parents=True)
    (data / "tools" / "node" / "etc").mkdir(parents=True)
    (data / "tools" / "python" / "pip.ini").write_text("[global]\nindex-url = https://user:secret@example.invalid/simple\n")
    (data / "tools" / "node" / "etc" / "npmrc").write_text("//example.invalid/:_authToken=secret\n")
    (data / "tools" / "python" / "readme.txt").write_text("x\n")

    assert low.shut_reads(data) is True

    assert low.reads_shut(data) is True
    tools = data / "tools"
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(tools / "python"), str(tools / "python" / "readme.txt")).stdout.split() == ["listed", "opened"]
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(tools), str(tools / "python" / "pip.ini")).stdout.split() == ["listed", "refused"]
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(tools / "node"), str(tools / "node" / "etc" / "npmrc")).stdout.split() == ["listed", "refused"]


@windows_only
def test_a_tools_store_shut_by_the_first_walk_is_opened_again(plain_tmp):
    """031's first label walked the whole data folder, the tools store with it."""
    data = plain_tmp / "data"
    (data / "tools" / "python").mkdir(parents=True)
    (data / "tools" / "python" / "readme.txt").write_text("x\n")
    (data / ".env").write_text("KEY=x\n")
    assert low._label(data, shut=True, walk=True) is True
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "tools"), str(data / "tools" / "python" / "readme.txt")).stdout.split() == ["refused", "refused"]

    assert low.shut_reads(data) is True

    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "tools"), str(data / "tools" / "python" / "readme.txt")).stdout.split() == ["listed", "opened"]
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data), str(data / ".env")).stdout.split() == ["refused", "refused"]


@windows_only
def test_a_junction_at_the_tools_path_opens_nothing(plain_tmp):
    data = plain_tmp / "data"
    (data / "keys").mkdir(parents=True)
    (data / "keys" / "key.txt").write_text("secret\n")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(data / "tools"), str(data / "keys")], check=True, capture_output=True)

    assert low.shut_reads(data) is True

    assert low.reads_shut(data) is True
    assert low._tools_store(data) is None
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "tools"), str(data / "tools" / "key.txt")).stdout.split() == ["refused", "refused"]
    assert _low(PYTHON, "-I", "-c", _READ_AT_LOW, str(data / "keys"), str(data / "keys" / "key.txt")).stdout.split() == ["refused", "refused"]


# -- brief 158, send back 1, point 6: a key the Vault keeps never reaches a command at Low ------------------

vault_keys = part("vault_keys")


def test_the_launcher_keeps_out_every_name_the_vault_keeps():
    assert set(vault_keys.KEY_NAMES) <= set(low.KEPT_OUT_OF_COMMANDS)


@windows_only
def test_a_command_at_low_gets_no_key_the_vault_keeps():
    made_up = {name: "made-up-" + name.lower() for name in vault_keys.KEY_NAMES}
    asks = "import os, sys; print(sorted(set(sys.argv[1:]) & set(os.environ)))"
    result = _low(PYTHON, "-c", asks, *made_up, env=dict(os.environ, **made_up))
    assert result.returncode == 0, result.stderr[-300:]
    assert result.stdout.strip() == "[]"


# ── an Agent's own folder, labelled on the folder held open (review 295, finding 2; Windows) ─────────────────


def _identity(folder: Path) -> tuple[int, int]:
    found = os.stat(folder)
    return (found.st_dev, found.st_ino)


@windows_only
def test_an_agents_folder_is_labelled_low_on_the_very_folder_and_inherited(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    folder = tmp_path / "Agents" / "frank"
    folder.mkdir(parents=True)

    assert low.label_low_held(folder, data_folder=data, identity=_identity(folder)) is True
    assert _label(folder).startswith("Low Mandatory Level")
    (folder / "new.txt").write_text("x")
    assert _label(folder / "new.txt").startswith("Low Mandatory Level"), "what is made in it later inherits it"
    assert _label(tmp_path / "Agents") == "", "never the folder above it"


@windows_only
def test_a_junction_at_the_agents_folder_is_refused_and_its_target_never_labelled(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    target = tmp_path / "target"
    target.mkdir()
    agents = tmp_path / "Agents"
    agents.mkdir()
    made = agents / "frank"
    made.mkdir()
    judged = _identity(made)
    made.rmdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(made), str(target)], check=True, capture_output=True)

    assert low.label_low_held(made, data_folder=data, identity=judged) is False, "a junction in its place"
    assert low.label_low_held(made, data_folder=data, identity=_identity(target)) is False, "even with its target's id"
    assert _label(target) == ""
    assert _label(made) == ""


@windows_only
def test_another_folder_put_in_the_agents_folders_place_is_not_labelled(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    folder = tmp_path / "Agents" / "frank"
    folder.mkdir(parents=True)
    judged = _identity(folder)
    folder.rename(tmp_path / "Agents" / "aside")
    folder.mkdir()

    assert low.label_low_held(folder, data_folder=data, identity=judged) is False
    assert _label(folder) == ""
    assert low.label_low_held(tmp_path / "file.txt", data_folder=data, identity=(0, 0)) is False

