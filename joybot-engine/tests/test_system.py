"""The seam for what differs between operating systems (stage 8, phase 3, brief 168).

What a computer without Windows can show is shown here. What only Windows can show is written too and skips
elsewhere, with its reason: the orchestrator runs those on Windows."""

from __future__ import annotations

import ast
import contextlib
import io
import os
import re
import signal
import subprocess
import sys
import time
import tokenize
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

system = part("system")
folder = part("folder")
store = part("store")

ON_WINDOWS = os.name == "nt"
windows_only = pytest.mark.skipif(not ON_WINDOWS, reason="only Windows can show this: its own calls")
posix_only = pytest.mark.skipif(ON_WINDOWS, reason="process groups and file locks as the POSIX systems keep them")
PYTHON = getattr(sys, "_base_executable", None) or sys.executable


def as_system(monkeypatch, name: str) -> None:
    """Make the seam believe it runs on `name`, without touching this process's own `os.name`."""
    monkeypatch.setattr(system, "current", lambda: name)
    monkeypatch.setattr(system, "is_windows", lambda: name == "windows")
    monkeypatch.setattr(system, "is_mac", lambda: name == "mac")


# ── which system ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (("nt", "win32"), "windows"),
        (("posix", "darwin"), "mac"),
        (("posix", "linux"), "linux"),
        (("posix", "freebsd14"), "other"),
        (("java", "java"), "other"),
    ],
)
def test_the_system_is_named_from_what_python_reports(monkeypatch, names, expected):
    monkeypatch.setattr(system, "_names", lambda: names)

    assert system.current() == expected
    assert system.is_windows() is (expected == "windows")
    assert system.is_mac() is (expected == "mac")


# ── a program of its own group, ended whole ─────────────────────────────────


def test_a_program_leads_a_group_of_its_own_on_each_system(monkeypatch):
    as_system(monkeypatch, "windows")
    assert system.own_group_kwargs() == {"creationflags": 0x200}
    for name in ("mac", "linux", "other"):
        as_system(monkeypatch, name)
        assert system.own_group_kwargs() == {"start_new_session": True}


def test_no_console_window_is_asked_for_on_windows_and_nothing_elsewhere(monkeypatch):
    as_system(monkeypatch, "windows")
    assert system.hidden_window_kwargs() == {"creationflags": 0x08000000}
    for name in ("mac", "linux", "other"):
        as_system(monkeypatch, name)
        assert system.hidden_window_kwargs() == {}


class _Program:
    pid = 4242

    def __init__(self):
        self.killed = 0

    def kill(self):
        self.killed += 1


def test_on_windows_the_whole_tree_is_ended_by_the_systems_own_taskkill(monkeypatch):
    as_system(monkeypatch, "windows")
    monkeypatch.setenv("SystemRoot", "C:\\Windows")
    seen = []
    monkeypatch.setattr(subprocess, "run", lambda command, *args, **kwargs: seen.append((command, kwargs)))
    program = _Program()

    system.end_tree(program, 7.0)

    command, kwargs = seen[0]
    assert command[0].lower().endswith("taskkill.exe") and command[0].startswith("C:\\Windows")
    assert command[1:] == ["/T", "/F", "/PID", "4242"]
    assert kwargs["timeout"] == 7.0 and kwargs["stdin"] == subprocess.DEVNULL
    assert program.killed == 1  # then the launcher itself


def test_a_taskkill_that_never_answers_still_ends_the_launcher(monkeypatch):
    as_system(monkeypatch, "windows")

    def never(command, *args, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs.get("timeout", 0))

    monkeypatch.setattr(subprocess, "run", never)
    program = _Program()

    system.end_tree(program, 0.1)

    assert program.killed == 1


def test_a_program_that_cannot_be_killed_does_not_raise(monkeypatch):
    as_system(monkeypatch, "windows")
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: (_ for _ in ()).throw(FileNotFoundError("no taskkill")))

    class Stuck(_Program):
        def kill(self):
            raise PermissionError("access is denied")

    system.end_tree(Stuck())


CHILD_AND_PARENT = (
    "import subprocess, sys\n"
    "child = subprocess.Popen([sys.argv[1], '-c', 'import time; time.sleep(60)'])\n"
    "print(child.pid, flush=True)\n"
    "import time; time.sleep(60)\n"
)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # a program that has ended but is not yet waited for is a zombie: it is no longer running
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(") ")[-1][0] != "Z"
    except OSError:
        return True


@posix_only
def test_a_program_started_in_its_own_group_is_ended_with_everything_it_started():
    parent = subprocess.Popen(
        [PYTHON, "-c", CHILD_AND_PARENT, PYTHON], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
        **system.own_group_kwargs(),
    )
    try:
        child = int(parent.stdout.readline())
        assert _alive(child)

        system.end_tree(parent, 10.0)
        parent.wait(timeout=10)

        deadline = time.monotonic() + 10
        while _alive(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not _alive(child)
    finally:
        parent.kill()
        parent.stdout.close()
        parent.wait()


LEAVES_A_CHILD = (
    "import subprocess, sys\n"
    "child = subprocess.Popen([sys.argv[1], '-c', 'import time; time.sleep(60)'])\n"
    "print(child.pid, flush=True)\n"
)


@posix_only
def test_a_group_is_ended_after_its_leader_has_already_gone_when_the_caller_says_it_started_it():
    # git has exited and been waited for, but a program it started still runs in its group (git-remote-https).
    parent = subprocess.Popen(
        [PYTHON, "-c", LEAVES_A_CHILD, PYTHON], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
        **system.own_group_kwargs(),
    )
    child = int(parent.stdout.readline())
    parent.stdout.close()
    parent.wait(timeout=10)
    try:
        assert _alive(child)

        system.end_tree(parent, 10.0)  # not told it leads its own group: nothing can be looked up, the child stays
        assert _alive(child)

        system.end_tree(parent, 10.0, own_group=True)

        deadline = time.monotonic() + 10
        while _alive(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not _alive(child)
    finally:
        with contextlib.suppress(OSError):
            os.killpg(parent.pid, signal.SIGKILL)


@posix_only
def test_a_caller_cannot_make_this_programs_own_group_the_one_that_is_ended():
    class Us(_Program):
        pid = os.getpgrp()

    us = Us()

    system.end_tree(us, 1.0, own_group=True)  # refused: this test is still here to say so

    assert us.killed == 1


@posix_only
def test_a_program_that_does_not_lead_its_own_group_is_ended_alone_and_this_ones_group_stays():
    # Started without `own_group_kwargs`: it shares this program's group. Ending its group would end this
    # program too, so only the program itself is ended.
    other = subprocess.Popen([PYTHON, "-c", "import time; time.sleep(60)"], stdin=subprocess.DEVNULL)
    try:
        assert os.getpgid(other.pid) == os.getpgid(0)

        system.end_tree(other, 10.0)
        other.wait(timeout=10)

        assert other.returncode is not None  # ended, and this test is still here to say so
    finally:
        other.kill()
        other.wait()


@windows_only
def test_on_windows_a_launcher_and_the_program_it_started_are_both_ended():
    parent = subprocess.Popen(
        [PYTHON, "-c", CHILD_AND_PARENT, PYTHON], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
        **system.own_group_kwargs(),
    )
    try:
        child = int(parent.stdout.readline())

        system.end_tree(parent, 20.0)
        parent.wait(timeout=20)

        time.sleep(1)
        listed = subprocess.run(["tasklist", "/FI", f"PID eq {child}"], capture_output=True, text=True, check=False).stdout
        assert str(child) not in listed
    finally:
        parent.kill()
        parent.stdout.close()
        parent.wait()


# ── a lock on an open file ──────────────────────────────────────────────────


def _open(path: Path) -> int:
    return os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)


def test_a_lock_is_held_by_one_and_refused_to_another_until_it_is_let_go(tmp_path):
    held = tmp_path / "held.lock"
    first, second = _open(held), _open(held)
    try:
        assert system.try_lock(first) is True
        assert system.try_lock(second) is False  # held: it does not wait, it says so

        system.unlock(first)

        assert system.try_lock(second) is True
        system.unlock(second)
    finally:
        os.close(first)
        os.close(second)


def test_a_file_that_cannot_be_locked_is_not_locked(tmp_path):
    handle = _open(tmp_path / "gone.lock")
    os.close(handle)

    assert system.try_lock(handle) is False  # a closed handle: said as "not taken", not raised


def test_a_computer_with_no_way_to_lock_a_file_gives_no_lock(tmp_path, monkeypatch):
    handle = _open(tmp_path / "no-way.lock")
    try:
        as_system(monkeypatch, "other")
        monkeypatch.setitem(sys.modules, "fcntl", None)  # importing it now fails

        assert system.try_lock(handle) is False
    finally:
        os.close(handle)


# ── where a path really is ──────────────────────────────────────────────────


def test_a_short_form_exists_only_on_windows_and_elsewhere_it_is_none_never_the_path(monkeypatch):
    for name in ("mac", "linux", "other"):
        as_system(monkeypatch, name)
        assert system.short_path("/Users/alice/Joyfillia Projects") is None


def test_a_short_form_that_cannot_be_told_is_none_not_the_path(monkeypatch):
    as_system(monkeypatch, "windows")  # off Windows `ctypes.windll` is missing: the call cannot be made

    assert system.short_path("C:\\Users\\Alice Smith") is None


def test_a_health_report_adds_no_short_form_when_there_is_none(monkeypatch):
    health = part("health")
    monkeypatch.setattr(health, "_short_form", lambda path: None)

    forms = health._path_forms("C:\\Users\\Alice Smith")

    assert forms == {"C:\\Users\\Alice Smith", "C:/Users/Alice Smith", "C:\\\\Users\\\\Alice Smith"}


def test_what_cannot_be_told_about_where_a_file_really_is_is_none_never_a_guess(tmp_path, monkeypatch):
    for name in ("mac", "linux", "other"):
        as_system(monkeypatch, name)
        with open(tmp_path / "x.txt", "w", encoding="utf-8", newline="\n") as handle:
            assert system.final_path_of_file(handle) is None
        assert system.final_path_of_folder(tmp_path) is None


def test_a_windows_file_that_cannot_be_read_from_its_handle_is_none(monkeypatch):
    as_system(monkeypatch, "windows")

    class NotAFile:
        def fileno(self):
            raise ValueError("I/O operation on closed file")

    assert system.final_path_of_file(NotAFile()) is None


def test_the_device_prefix_is_taken_off_a_final_path():
    assert system.plain_final("\\\\?\\C:\\Users\\alice\\x.txt") == "C:\\Users\\alice\\x.txt"
    assert system.plain_final("\\\\?\\UNC\\host\\share\\x.txt") == "\\\\host\\share\\x.txt"
    assert system.plain_final("C:\\already\\plain") == "C:\\already\\plain"


@windows_only
def test_on_windows_a_file_and_a_folder_say_where_they_really_are(tmp_path):
    real = tmp_path / "Quite A Long Folder Name"
    real.mkdir()
    (real / "x.txt").write_text("x", encoding="utf-8", newline="\n")

    with open(real / "x.txt", encoding="utf-8") as handle:
        assert os.path.normcase(system.final_path_of_file(handle)) == os.path.normcase(str((real / "x.txt").resolve()))
    assert os.path.normcase(system.final_path_of_folder(real)) == os.path.normcase(str(real.resolve()))
    assert system.final_path_of_folder(tmp_path / "not there") is None


@windows_only
def test_on_windows_a_junction_is_followed_to_where_it_leads(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False)
    if made.returncode != 0:
        pytest.skip("a junction could not be made here")

    assert os.path.normcase(system.final_path_of_folder(link)) == os.path.normcase(str(target.resolve()))


@windows_only
def test_on_windows_a_short_form_names_the_same_folder(tmp_path):
    folder_here = tmp_path / "A Folder With A Long Name"
    folder_here.mkdir()

    short = system.short_path(str(folder_here))

    assert short is None or os.path.samefile(short, folder_here)  # the same place, or none: never another


# ── Joyfillia's own path rules, on the paths of a Mac ───────────────────────

MAC_HOME = "/Users/alice"
MAC_FOLDER = "/Users/alice/Joyfillia Projects/Kigali Cakes"


@pytest.mark.skipif(ON_WINDOWS, reason="the store writes a folder the way the system it runs on does: a Mac path keeps its form only off Windows")
def test_a_workspace_folder_may_be_a_mac_path_with_spaces():
    assert store._checked_folder(MAC_FOLDER) == MAC_FOLDER
    assert store._checked_folder(MAC_FOLDER + "/") == MAC_FOLDER
    assert store._checked_folder("/Volumes/Backup Disk/Cakes") == "/Volumes/Backup Disk/Cakes"


@pytest.mark.parametrize("written", ["~/Joyfillia Projects", "Joyfillia Projects/Cakes", "./Cakes", "$HOME/Cakes", "alice/Cakes"])
def test_a_workspace_folder_that_is_not_a_whole_mac_path_is_refused(written):
    with pytest.raises(ValueError):
        store._checked_folder(written)


def test_a_mac_folder_holds_what_is_in_it_and_nothing_beside_it():
    assert folder.inside(MAC_FOLDER, MAC_FOLDER)
    assert folder.inside(MAC_FOLDER + "/notes/today.md", MAC_FOLDER)
    assert folder.inside(MAC_FOLDER + "/", MAC_FOLDER)
    assert not folder.inside(MAC_FOLDER + " copy/notes.md", MAC_FOLDER)  # a longer name is not inside
    assert not folder.inside(MAC_HOME + "/Joyfillia Projects", MAC_FOLDER)
    assert not folder.inside("/Users/alice2/x", MAC_HOME)


def test_a_way_out_of_a_mac_folder_by_dots_is_not_inside_it():
    assert not folder.inside(MAC_FOLDER + "/../../.ssh/id_ed25519", MAC_FOLDER)
    assert not folder.inside(MAC_FOLDER + "/notes/../../../../etc/hosts", MAC_FOLDER)
    assert folder.inside(MAC_FOLDER + "/notes/../today.md", MAC_FOLDER)


def test_a_hidden_history_under_a_mac_folder_is_known_by_its_name():
    assert folder.in_history(MAC_FOLDER + "/.git/config", MAC_FOLDER)
    assert folder.in_history(MAC_FOLDER + "/site/.git/hooks/pre-commit", MAC_FOLDER)
    assert not folder.in_history(MAC_FOLDER + "/.github/workflows/x.yml", MAC_FOLDER)
    assert not folder.in_history(MAC_FOLDER + "/.gitignore", MAC_FOLDER)


def test_a_mac_path_is_not_rewritten_as_a_windows_board_path(monkeypatch):
    plan = part("plan")
    monkeypatch.setenv("HERMES_KANBAN_DB", "/Users/alice/Library/Application Support/Joyfillia/board.db")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")

    plan.respell_board_path(windows=False)

    assert os.environ["HERMES_KANBAN_DB"] == "/Users/alice/Library/Application Support/Joyfillia/board.db"


# ── the seam holds ──────────────────────────────────────────────────────────
#
# A file is read as Python tokens, so a comment or a docstring that talks about `taskkill` is not a call, and a
# line that merely starts with a quote is not skipped. What this proves, and no more: that no file reaches a system
# by a name written in it, by the usual ways (an import, a constant, a call, a comparison, a program's name as a
# string, two strings joined with `+` or side by side). A name built at run time (`getattr(os, "kill" + "pg")`,
# a name read from a variable, `chr()` or `join`) cannot be found by reading text; the reviews are what catch that.

# Names that belong to one system. A NAME token (code, never a string or a comment) that is one of these is a hit.
SYSTEM_NAMES = frozenset({
    "ctypes", "msvcrt", "winreg", "_winapi", "fcntl", "windll", "WinDLL", "wintypes", "WinError",
    "CREATE_NO_WINDOW", "CREATE_NEW_PROCESS_GROUP", "CREATE_NEW_CONSOLE", "DETACHED_PROCESS", "CTRL_BREAK_EVENT",
    "STARTUPINFO", "STARTF_USESHOWWINDOW", "killpg", "getpgid", "setpgid", "setsid", "start_new_session",
    "preexec_fn",
})

# Two names with a dot between them that read which system this is: `os.name`, `sys.platform`, and
# `platform.system()` and its kin.
SYSTEM_DOTTED = frozenset({
    ("os", "name"), ("sys", "platform"), ("platform", "system"), ("platform", "uname"), ("platform", "win32_ver"),
    ("platform", "mac_ver"), ("platform", "platform"), ("platform", "win32_edition"),
})

# A whole string that names a system's module or program (so `import_module("ms" + "vcrt")` and `__import__("fcntl")`
# are found by what they import, while a plain `import_module(f"{package}.guard")` is not a hit) (with or without `.exe`, whatever folder it is in).
SYSTEM_STRINGS = frozenset({
    "ctypes", "msvcrt", "winreg", "_winapi", "fcntl",
    "cmd", "powershell", "pwsh", "taskkill", "tasklist", "icacls", "wmic", "reg", "sc", "fsutil", "mklink", "bcdedit",
    "osascript", "launchctl", "security", "xattr", "codesign",
})


def system_calls_in(text: str) -> list[str]:
    """Every place `text`, a Python file, names a system by itself, as a short word for each."""
    found: list[str] = []
    previous: list[tokenize.TokenInfo] = []  # the last code tokens, comments and line ends not counted
    strings: list[str] = []  # strings that follow each other (or are joined by `+`): one value
    joined = False

    def end_strings() -> None:
        nonlocal joined
        if strings:
            whole = "".join(strings)
            name = re.split(r"[\\/]", whole.strip().lower())[-1]
            if name.removesuffix(".exe") in SYSTEM_STRINGS:
                found.append(f"the string {whole!r}")
            strings.clear()
        joined = False

    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT):
            if token.type == tokenize.NEWLINE:
                end_strings()
            continue
        if token.type == tokenize.STRING:
            if strings and not joined and (previous and previous[-1].type != tokenize.STRING):
                end_strings()
            try:
                value = ast.literal_eval(token.string)  # a plain literal only: nothing is run
            except (ValueError, SyntaxError):  # an f-string or bytes with a prefix that does not read as one value
                value = token.string
            strings.append(value if isinstance(value, str) else "")
            joined = False
            previous.append(token)
            continue
        if token.type == tokenize.OP and token.string == "+" and strings and previous and previous[-1].type == tokenize.STRING:
            joined = True  # `"ms" + "vcrt"`: the next string is part of this one
            previous.append(token)
            continue
        end_strings()
        if token.type == tokenize.NAME:
            if token.string in SYSTEM_NAMES:
                found.append(f"the name {token.string}")
            if len(previous) >= 2 and previous[-1].string == "." and previous[-2].type == tokenize.NAME \
                    and (previous[-2].string, token.string) in SYSTEM_DOTTED:
                found.append(f"{previous[-2].string}.{token.string}")
        previous.append(token)
        previous[:] = previous[-3:]
    end_strings()
    return found


# What a file may not say by itself once its Windows-only part is behind the seam.
# Moved behind `system.py` by brief 168: these never reach a system by themselves again, with one reading.
MOVED = ["plugin_link.py", "library.py", "health.py", "plan.py", "plugin_shelf.py"]

# Still reach a system by themselves. Each file is named for a later brief and may not say more than it does
# today: the number is the count of hits now (a file that says less may lower it). A new call anywhere else,
# or one more in these, fails the test below, so it goes behind the seam instead of spreading.
#   history.py and folder.py (and guard.py, which holds no call of its own yet): briefs 129, 146 and 147 change
#   them now; their callers move after.
#   low.py and dashboard/plugin_api.py: the Low integrity level, moved with phase 4's "less permission".
#   health.py: the report names the computer (`platform.system`), read for its words, never for a decision.
#   handed.py, folder.py: the names of Windows' own programs as words in a command line (PowerShell, `mklink`):
#   what a command says, read on any system, not a call.
LATER = {
    "folder.py": "brief 147: GetLongPathNameW (long_form), the drive of a bash path, command words",
    "history.py": "brief 146: taskkill and the process group of a git command (the same two as plugin_link's)",
    "low.py": "phase 4: Windows' integrity levels, icacls, the restricted token",
    "dashboard/plugin_api.py": "phase 4: the integrity level of a caller (_below_medium)",
    "health.py": "the report's line naming the computer: words, not a decision",
    "vault.py": "the Vault's own seam, made in that file by stage 5's brief 153 (stage 8's plan, phase 3): its Windows calls stay there",
    "actions.py": "command words: the names of Windows' shells read from a command line (stage 5, brief 058), not calls",
    "own_places.py": "command words: Windows' programs that change permissions or links (icacls, fsutil), read from a "
                     "command line (brief 183), not calls",
    "handed.py": "command words: the names of Windows' shells and programs a command line hands on to (brief 184), not calls",
    "vault_keys.py": "the lock of Move and Put back (stage 5, brief 158), built beside the seam: it moves onto system.try_lock in a brief of its own",
}


def _addon_files() -> dict[str, str]:
    """Every Python file under the add-on, `plugin_starts/` included (it holds none today: one put there is scanned)."""
    return {
        path.relative_to(ADDON_DIR).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(ADDON_DIR.rglob("*.py"))
    }


@pytest.fixture(scope="module")
def counted() -> dict[str, list[str]]:
    return {name: system_calls_in(text) for name, text in _addon_files().items() if name != "system.py"}


# The five a reviewer put into `library.py` that the first guard let through, and others like them.
HIDDEN = {
    "an import of fcntl": "def x():\n    import fcntl\n",
    "a line that starts with a quote": 'def x():\n    ""; import ctypes\n',
    "a program's name on a continuation line": 'def x():\n    run(["a",\n  "taskkill", "/T", "/F"])\n',
    "an import by name": 'import importlib\ndef x():\n    return importlib.import_module("ms" + "vcrt")\n',
    "a comparison with the system's name": "import platform\ndef x():\n    return platform.system() == 'Windows'\n",
    "a name read from sys": "import sys\ndef x():\n    return sys.platform.startswith('win')\n",
    "os.name": "import os\ndef x():\n    return os.name == 'nt'\n",
    "__import__": "def x():\n    return __import__('fcntl')\n",
    "a name that Unix keeps": "import os\ndef x():\n    return os.getpgid(0)\n",
    "two strings side by side": 'def x():\n    return ["task" "kill"]\n',
    "a program with its folder and .exe": 'def x():\n    return "C:\\\\Windows\\\\System32\\\\taskkill.exe"\n',
    "a constant of Windows": "import subprocess\nx = subprocess.CREATE_NO_WINDOW\n",
}


@pytest.mark.parametrize("trick", HIDDEN)
def test_the_guard_finds_each_way_a_call_can_be_hidden(trick):
    assert system_calls_in(HIDDEN[trick]) != []


@pytest.mark.parametrize("trick", HIDDEN)
def test_a_hidden_call_added_to_a_moved_caller_is_found_in_it(trick):
    text = _addon_files()["library.py"] + "\n\n" + HIDDEN[trick]

    assert len(system_calls_in(text)) > len(system_calls_in(_addon_files()["library.py"]))


def test_a_comment_a_docstring_and_a_word_in_a_sentence_are_not_calls():
    text = (
        '"""Ends it with taskkill /T, or killpg; sys.platform and ctypes are named here, and so is cmd."""\n'
        "# import fcntl\n"
        "def x():\n"
        '    """On Windows os.name is nt."""\n'
        '    return "the command is cmd.exe /c dir, then cmd"\n'
    )

    assert system_calls_in(text) == []


@pytest.mark.parametrize("name", MOVED)
def test_a_moved_caller_reaches_no_system_by_itself(name, counted):
    allowed = TODAY.get(name, 0)  # health: `platform.system`, for the report's words

    assert len(counted[name]) <= allowed, f"{name} reaches a system by itself; it goes through system.py: {counted[name]}"
    assert "system." in _addon_files()[name]


def test_no_new_call_to_a_system_grows_outside_the_seam(counted):
    outside = {name: hits for name, hits in counted.items() if hits and name not in LATER}

    assert outside == {}, (
        "these reach a system by themselves: put the call in system.py (brief 168), or, if it is for a later brief, "
        "name the file in LATER with the brief that moves it and the number of calls it holds"
    )


def test_a_file_for_later_does_not_gain_a_call(counted):
    for name in LATER:
        assert len(counted[name]) <= TODAY[name], (
            f"{name} says {len(counted[name])} system names by itself, up from {TODAY[name]}: {counted[name]}"
        )


# How many each file for later says today (brief 168, after review 174). It may fall; it may not rise.
TODAY = {
    "folder.py": 17, "history.py": 10,  # 8 more in folder came with brief 173 (the junction reader), 5 in history with 129: built beside the seam; they move with the rest
    "low.py": 206, "dashboard/plugin_api.py": 1, "health.py": 1,
    "vault.py": 35,
    "own_places.py": 2,
    "actions.py": 6, "handed.py": 11,  # 184: outside.py's 4 moved here with every spelling; outside.py says none
    "vault_keys.py": 15,
}


@posix_only
def test_a_replace_flushes_its_folder_after_the_move_so_the_new_name_is_on_the_disk(tmp_path, monkeypatch):
    """Review 194, round 3: nothing failed when the folder's flush was removed. Windows writes the move through
    (`MoveFileExW` with write-through), which only Windows can show."""
    old, new = tmp_path / "old.json", tmp_path / "new.json"
    old.write_text("old", encoding="utf-8")
    new.write_text("new", encoding="utf-8")
    done = []
    real_replace, real_open = os.replace, os.open
    folders = set()

    def opened(path, flags, *more):
        handle = real_open(path, flags, *more)
        if os.path.isdir(path):
            folders.add(handle)
        return handle

    monkeypatch.setattr(system.os, "replace", lambda a, b: (done.append("moved"), real_replace(a, b))[1])
    monkeypatch.setattr(system.os, "open", opened)
    monkeypatch.setattr(system.os, "fsync", lambda handle: done.append("folder flushed" if handle in folders else "?"))

    system.replace_durably(str(new), old)

    assert done == ["moved", "folder flushed"]
    assert old.read_text(encoding="utf-8") == "new"


# ── a new file, never through what is there (brief 196, review 191's finding 8) ───────────────────────────


def test_a_new_file_is_made_and_one_already_there_is_never_opened_or_replaced(tmp_path):
    new = tmp_path / "new.tmp"
    handle = system.open_new(new)
    os.write(handle, b"x")
    os.close(handle)
    assert new.read_bytes() == b"x"
    with pytest.raises(FileExistsError):
        system.open_new(new)
    assert new.read_bytes() == b"x"


@posix_only
@pytest.mark.parametrize("dangling", [False, True])
def test_a_link_where_a_new_file_is_made_is_never_followed(tmp_path, dangling):
    target = tmp_path / "target.txt"
    if not dangling:
        target.write_bytes(b"mine")
    os.symlink(target, tmp_path / "link.tmp")
    with pytest.raises(FileExistsError):
        system.open_new(tmp_path / "link.tmp")
    assert (target.read_bytes() == b"mine") if not dangling else not target.exists()


# ── removing a folder without following a link (review 203, round 2) ────────
# Both roads: by handles that never follow (where the system offers them, as shutil.rmtree does), and the walk by
# paths that checks each entry again as it goes (Windows). Each is forced here on this system.

ROADS = {"handles": True, "paths": False}
ON_WINDOWS_HERE = os.name == "nt"


@pytest.fixture(params=ROADS, ids=ROADS)
def road(request, monkeypatch):
    monkeypatch.setattr(system, "_by_handles", lambda: ROADS[request.param])
    return request.param


def kept_folder(tmp_path: Path) -> Path:
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / "letter.txt").write_text("keep me", encoding="utf-8")
    return kept


def test_a_link_inside_is_unlinked_and_what_it_leads_to_is_kept(tmp_path, road):
    kept = kept_folder(tmp_path)
    tree = tmp_path / "tree"
    (tree / "a").mkdir(parents=True)
    (tree / "a" / "file.js").write_text("x", encoding="utf-8")
    (tree / "a" / "out").symlink_to(kept, target_is_directory=True)
    (tree / "file-link").symlink_to(kept / "letter.txt")

    system.remove_tree(tree)

    assert not os.path.lexists(tree)
    assert (kept / "letter.txt").read_text(encoding="utf-8") == "keep me"


def test_a_root_that_is_a_link_is_unlinked_only(tmp_path, road):
    kept = kept_folder(tmp_path)
    root = tmp_path / "root"
    root.symlink_to(kept, target_is_directory=True)

    system.remove_tree(root)

    assert not os.path.lexists(root)
    assert (kept / "letter.txt").read_text(encoding="utf-8") == "keep me"


def test_a_dangling_link_is_unlinked(tmp_path, road):
    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "gone").symlink_to(tmp_path / "nowhere", target_is_directory=True)
    dangling = tmp_path / "dangling"
    dangling.symlink_to(tmp_path / "nowhere")

    system.remove_tree(tree)
    system.remove_tree(dangling)

    assert not os.path.lexists(tree) and not os.path.lexists(dangling)


def test_a_read_only_file_is_removed(tmp_path, road):
    if road == "handles" and ON_WINDOWS_HERE:
        pytest.skip("Windows never takes the road by handles, and its own remover refuses a read-only file")
    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "locked.js").write_text("x", encoding="utf-8")
    os.chmod(tree / "locked.js", 0o444)

    system.remove_tree(tree)

    assert not os.path.lexists(tree)


def test_a_missing_path_is_nothing_to_remove(tmp_path, road):
    system.remove_tree(tmp_path / "never-made")


def test_a_folder_swapped_for_a_link_after_it_was_looked_at_is_never_walked_into(tmp_path, road, monkeypatch):
    # The reviewer's plant: the folder `sub` is looked at, found a folder, and then swapped for a link to a folder that
    # must be kept, before it is walked. Neither road walks into it.
    kept = kept_folder(tmp_path)
    tree = tmp_path / "tree"
    (tree / "sub").mkdir(parents=True)
    (tree / "sub" / "letter.txt").write_text("mine", encoding="utf-8")
    looked = system.is_link

    def plant(path):
        answer = looked(path)
        if Path(path) == tree / "sub" and not os.path.islink(tree / "sub"):
            (tree / "sub").rename(tmp_path / "sub-moved")
            (tree / "sub").symlink_to(kept, target_is_directory=True)
        return answer

    monkeypatch.setattr(system, "is_link", plant)

    with contextlib.suppress(OSError):
        system.remove_tree(tree)

    assert (kept / "letter.txt").read_text(encoding="utf-8") == "keep me"


def test_a_tree_deeper_than_the_recursion_limit_is_removed_without_a_recursion_error(tmp_path, road):
    tree = tmp_path / "deep"
    here = tree
    try:
        tree.mkdir()
        for _ in range(sys.getrecursionlimit() + 100):
            here = here / "d"
            here.mkdir()
    except OSError:
        pytest.skip("this volume refuses a path this long")

    system.remove_tree(tree)

    assert not os.path.lexists(tree)


# ── a file opened for reading, left free to its owner (stage 5, phase 11b) ──────────────────────────────────


@pytest.mark.skipif(os.name == "nt", reason="the Windows branch shares the file on Windows: run there")
def test_a_file_is_opened_for_reading_only_and_a_link_or_a_missing_file_is_refused(tmp_path):
    plain = tmp_path / "plain.txt"
    plain.write_text("hello", encoding="utf-8")
    os.symlink(plain, tmp_path / "link.txt")
    descriptor = system.open_read_only(str(plain))
    try:
        assert os.read(descriptor, 10) == b"hello"
        with pytest.raises(OSError):
            os.write(descriptor, b"x")
    finally:
        os.close(descriptor)
    with pytest.raises(OSError):
        system.open_read_only(str(tmp_path / "link.txt"))
    with pytest.raises(FileNotFoundError):
        system.open_read_only(str(tmp_path / "missing.txt"))


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="a pipe is the Unix kind")
def test_a_pipe_is_opened_without_waiting_for_a_writer(tmp_path):
    os.mkfifo(tmp_path / "pipe")
    os.close(system.open_read_only(str(tmp_path / "pipe")))  # returns at once: the caller says it is not a file


def test_a_file_a_program_has_open_is_held_on_windows_alone(tmp_path):
    plain = tmp_path / "plain.txt"
    plain.write_text("hello", encoding="utf-8")
    with open(plain, encoding="utf-8"):
        assert system.held_by_another(str(plain)) is ON_WINDOWS
    assert system.held_by_another(str(plain)) is False


# ── what the path module asks of a place (brief 237a) ────────────────────────


def test_a_file_is_known_by_its_number_and_a_link_to_it_by_the_same(tmp_path):
    one, other = tmp_path / "one.txt", tmp_path / "other.txt"
    one.write_text("x", encoding="utf-8")
    other.write_text("x", encoding="utf-8")

    assert system.file_id(one) is not None and system.file_id(one) == system.file_id(str(one))
    assert system.file_id(one) != system.file_id(other)
    assert system.file_id(tmp_path) != system.file_id(one)
    if not ON_WINDOWS:
        os.symlink(one, tmp_path / "link")
        assert system.file_id(tmp_path / "link") == system.file_id(one)


def test_a_place_that_is_not_there_has_no_number(tmp_path):
    assert system.file_id(tmp_path / "not there") is None
    assert system.file_id("a\x00b") is None


def test_a_long_name_and_a_final_path_by_name_are_none_where_windows_has_none(tmp_path, monkeypatch):
    (tmp_path / "x.txt").write_text("x", encoding="utf-8")
    for name in ("mac", "linux", "other"):
        as_system(monkeypatch, name)
        assert system.long_name(str(tmp_path)) is None
        assert system.final_path_by_name(str(tmp_path / "x.txt")) is None


@windows_only
def test_on_windows_a_file_named_says_where_it_really_is_and_a_missing_one_says_nothing(tmp_path):
    real = tmp_path / "Quite A Long Folder Name"
    real.mkdir()
    (real / "x.txt").write_text("x", encoding="utf-8")

    found = system.final_path_by_name(str(real / "x.txt"))

    assert os.path.normcase(found) == os.path.normcase(str((real / "x.txt").resolve()))
    assert os.path.normcase(system.final_path_by_name(str(real))) == os.path.normcase(str(real.resolve()))
    assert system.final_path_by_name(str(real / "not there.txt")) is None


@windows_only
def test_on_windows_a_file_named_through_a_junction_is_where_the_junction_leads(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    (target / "x.txt").write_text("x", encoding="utf-8")
    link = tmp_path / "link"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False)
    if made.returncode != 0:
        pytest.skip("a junction could not be made here")

    found = system.final_path_by_name(str(link / "x.txt"))

    assert os.path.normcase(found) == os.path.normcase(str((target / "x.txt").resolve()))


@windows_only
def test_on_windows_a_short_name_is_written_long(tmp_path):
    long_one = tmp_path / "A Folder With A Long Name"
    long_one.mkdir()
    short = system.short_path(str(long_one))

    assert os.path.normcase(system.long_name(str(long_one))) == os.path.normcase(str(long_one))
    if short is not None:
        assert os.path.normcase(system.long_name(short)) == os.path.normcase(system.long_name(str(long_one)))
    assert system.long_name(str(tmp_path / "not there")) is None
