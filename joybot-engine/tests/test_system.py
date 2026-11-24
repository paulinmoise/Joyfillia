"""The seam for what differs between operating systems (stage 8, phase 3, brief 168).

What a computer without Windows can show is shown here. What only Windows can show is written too and skips
elsewhere, with its reason: the orchestrator runs those on Windows."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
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


def test_a_short_form_exists_only_on_windows_and_elsewhere_the_path_is_the_path(monkeypatch):
    for name in ("mac", "linux", "other"):
        as_system(monkeypatch, name)
        assert system.short_path("/Users/alice/Joyfillia Projects") == "/Users/alice/Joyfillia Projects"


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

    assert os.path.samefile(short, folder_here)  # the same place, whether or not this disk keeps short names


# ── Joyfillia's own path rules, on the paths of a Mac ───────────────────────

MAC_HOME = "/Users/alice"
MAC_FOLDER = "/Users/alice/Joyfillia Projects/Kigali Cakes"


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

# What a file may not say by itself once its Windows-only part is behind the seam.
CALLS_OF_A_SYSTEM = re.compile(
    r"\bctypes\b|\bmsvcrt\b|\bwinreg\b|\bwindll\b|\bWinDLL\b|taskkill|\bicacls\b|os\.name\b|sys\.platform\b"
    r"|CREATE_NO_WINDOW|CREATE_NEW_PROCESS_GROUP|\bkillpg\b|start_new_session"
)

# Moved behind `system.py` by brief 168: these never reach a system by themselves again.
MOVED = ["plugin_link.py", "library.py", "health.py", "plan.py", "plugin_shelf.py"]

# Still reach a system by themselves. Each is named for a later brief; a file not here that starts to
# reach one fails the test below, so the new call goes behind the seam instead of spreading.
#   history.py and folder.py (and guard.py, which holds no call of its own yet): briefs 129, 146 and 147 change
#   them now; their callers move after.
#   low.py and dashboard/plugin_api.py: the Low integrity level, moved with phase 4's "less permission".
LATER = {
    "folder.py": "brief 147: GetLongPathNameW (long_form), the drive of a bash path",
    "history.py": "brief 146: taskkill and the process group of a git command (the same two as plugin_link's)",
    "low.py": "phase 4: Windows' integrity levels, icacls, the restricted token",
    "dashboard/plugin_api.py": "phase 4: the integrity level of a caller (_below_medium)",
}


def _addon_files() -> dict[str, str]:
    found = {}
    for path in sorted(ADDON_DIR.rglob("*.py")):
        if "plugin_starts" in path.parts:
            continue
        found[path.relative_to(ADDON_DIR).as_posix()] = path.read_text(encoding="utf-8")
    return found


def _code_only(text: str) -> str:
    """The lines of a file without comments and blank lines: what a reader of the code sees."""
    return "\n".join(line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#"))


@pytest.mark.parametrize("name", MOVED)
def test_a_moved_caller_reaches_no_system_by_itself(name):
    text = _addon_files()[name]

    hits = [line.strip() for line in _code_only(text).splitlines() if CALLS_OF_A_SYSTEM.search(line) and not line.lstrip().startswith(('"', "'"))]

    assert hits == [], f"{name} still reaches a system by itself; it goes through system.py: {hits}"
    assert "system." in text or "from . import" in text


def test_no_new_call_to_a_system_grows_outside_the_seam():
    files = _addon_files()
    holding = {
        name for name, text in files.items()
        if name != "system.py" and any(
            CALLS_OF_A_SYSTEM.search(line) and not line.lstrip().startswith(('"', "'"))
            for line in _code_only(text).splitlines()
        )
    }

    assert holding <= set(LATER), (
        f"{sorted(holding - set(LATER))} reach a system by themselves: put the call in system.py (brief 168), "
        "or, if it is for a later brief, name it in LATER with the brief that moves it"
    )
