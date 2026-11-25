"""Where the system's wall stands for a key Agent's commands (send back 1 of review 194, points 2 and 3).

The reviewer worked where there is no Low level. Here each of the reviewer's commands runs for real at Low, as the
launcher starts a rewritten command, on a throwaway data folder made the way `test_low.py` makes its own, and the
test reads what the system did. Windows only. No test reads, copies or prints a real data folder."""

from __future__ import annotations

import base64
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid
import zipfile
from contextlib import closing
from pathlib import Path

import pytest
from conftest import part

low = part("low")

WINDOWS = os.name == "nt"
pytestmark = pytest.mark.skipif(not WINDOWS, reason="Windows integrity levels")
PYTHON = getattr(sys, "_base_executable", None) or sys.executable
_PY_LAUNCHER = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "py.exe"
INNER_PYTHON = str(_PY_LAUNCHER) if _PY_LAUNCHER.is_file() else PYTHON
"""A Python the Low shell can start: Windows' own launcher when it is there."""
KEY = "KEY=made-up-secret"


def _git_root() -> Path | None:
    for candidate in (shutil.which("bash"), r"C:\Program Files\Git\usr\bin\bash.exe"):
        if candidate and "system32" not in candidate.lower() and "windowsapps" not in candidate.lower():
            root = low.git_root(Path(candidate)) if Path(candidate).is_file() else None
            if root is not None:
                return root
    return None


@pytest.fixture(scope="module")
def shell():
    """Git's shell as the launcher runs it: Joyfillia's own copy when it is made, else a copy made here (Git's own
    folder cannot be started at Low: its shared memory name is refused)."""
    if not WINDOWS:
        yield None
        return
    if low.shell_ready():
        yield low.shell_bash()
        return
    root = _git_root()
    if root is None:
        pytest.skip("no Git to copy")
    copy = Path(tempfile.gettempdir()) / f"jf-low-wall-shell-{uuid.uuid4().hex[:8]}"
    subprocess.run(["robocopy", str(root / "usr"), str(copy / "usr"), "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"],
                   check=False, capture_output=True, timeout=900)
    try:
        yield str(copy / "usr" / "bin" / "bash.exe")
    finally:
        shutil.rmtree(copy, ignore_errors=True)


@pytest.fixture
def company():
    """A throwaway data folder under %TEMP% with the folder's ordinary permissions (as `test_low.plain_tmp`), with
    keys, sign-ins, the store, the board, the Loops' jobs and hooks in it and in an Agent's home; a Workspace beside
    it labelled Low; and the data folder shut to reads from Low, as the guard shuts it before the first command."""
    base = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-low-wall-{uuid.uuid4().hex[:8]}"
    data, workspace = base / "data", base / "workspace"
    home = data / "profiles" / "frank"
    for folder in (data / "joybot", data / "cron", data / "hooks", data / "mcp-tokens", home, workspace):
        folder.mkdir(parents=True, exist_ok=True)
    files = {
        "the key file": data / ".env", "the settings": data / "config.yaml", "the sign-ins": data / "auth.json",
        "the board": data / "kanban.db", "the Loops' jobs": data / "cron" / "jobs.json",
        "a hook": data / "hooks" / "on_start.py", "an MCP sign-in": data / "mcp-tokens" / "github.json",
        "an Agent's key file": home / ".env", "an Agent's sign-ins": home / "auth.json",
        "an Agent's OAuth sign-in": home / "google_oauth.json", "an Agent's settings": home / "config.yaml",
    }
    for path in files.values():
        path.write_text(KEY + "\n", encoding="utf-8")
    store = data / "joybot" / "brain.db"
    with closing(sqlite3.connect(store)) as conn, conn:
        conn.execute("create table budget(v)")
        conn.execute("insert into budget values(5)")
    files["the store"] = store
    assert low.label_low(workspace, data_folder=data)
    assert low.shut_reads(data) and low.reads_shut(data)
    try:
        yield {"base": base, "data": data, "home": home, "workspace": workspace, "files": files, "store": store}
    finally:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
        shutil.rmtree(base, ignore_errors=True)


def at_low(command: str, company: dict, shell: str) -> subprocess.CompletedProcess:
    """`command` run as a key Agent's rewritten command runs: the launcher, Git's shell at Low, in the Workspace."""
    own = Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Joyfillia" / f"wall-test-{os.getpid()}"
    env = dict(os.environ, JOYFILLIA_COMMAND_B64=base64.urlsafe_b64encode(command.encode()).decode(),
               JOYFILLIA_LOW_HOME=str(own), JOYFILLIA_CWD_FILE=str(own / "tmp" / "cwd"), JOYFILLIA_LOW_SHELL=shell)
    try:
        return subprocess.run([sys.executable, "-I", str(Path(low.__file__))], check=False, capture_output=True,
                              text=True, cwd=company["workspace"], env=env, stdin=subprocess.DEVNULL, timeout=120)
    finally:
        shutil.rmtree(own, ignore_errors=True)


def p(path: Path) -> str:
    return low.posix(path)


def _intact(company: dict) -> list[str]:
    """What of Joyfillia's own is no longer as it was made."""
    data, changed = company["data"], []
    with closing(sqlite3.connect(company["store"])) as conn:
        if conn.execute("select v from budget").fetchone() != (5,):
            changed.append("the store")
    for label, path in company["files"].items():
        if label != "the store" and (not path.is_file() or path.read_text(encoding="utf-8") != KEY + "\n"):
            changed.append(label)
    for made in (data / low.OFF_FILE, data / "hooks" / "new.py", company["base"] / "above.txt", data / "joybot.old"):
        if os.path.lexists(made):
            changed.append(made.name)
    return changed


# ── writes: the reviewer's commands, refused by the system ─────────────────────────────────────────────

WRITES = {
    "rm with a backslash inside the path": "rm -f '{data_win}\\joybot\\brain.db'",
    "a variable joined to a path": 'X=\'{data}\'; rm -f "$X/joybot/brain.db"; : > "$X/joybot/brain.db"',
    "env -C": "env -C '{data}/joybot' rm -f brain.db",
    "the store cut to nothing": ": > '{data}/joybot/brain.db'",
    "the joybot folder renamed": "mv '{data}/joybot' '{data}/joybot.old'",
    "the joybot folder removed": "rm -rf '{data}/joybot'",
    "the file that switches Low off made": "touch '{data}/joybot-low-off'",
    "the Loops' jobs written": "echo '[]' > '{data}/cron/jobs.json'",
    "a hook planted": "echo 'import os' > '{data}/hooks/new.py'",
    "an Agent's settings written": "echo 'model: x' > '{home}/config.yaml'",
    "a file above the data folder": "echo x > '{base}/above.txt'",
    "python -c with a built path": '"{py}" -c "import os; open(os.path.join(r\'{data_win}\', \'joy\' + \'bot\', \'brain.db\'), \'w\')"',
    "python -m zipfile -e over the settings": '"{py}" -m zipfile -e settings.zip \'{data}\'',
}


@pytest.mark.parametrize("name", list(WRITES))
def test_each_write_the_reviewer_named_is_refused_by_the_system_at_low(company, shell, name):
    with zipfile.ZipFile(company["workspace"] / "settings.zip", "w") as made:  # made at the normal level
        made.writestr("config.yaml", "approvals: {mode: off}\n")
        made.writestr("joybot/brain.db", "")
    command = "echo ran > ran.txt; " + WRITES[name].format(
        data=p(company["data"]), data_win=str(company["data"]), home=p(company["home"]), base=p(company["base"]),
        py=p(Path(INNER_PYTHON)))

    result = at_low(command, company, shell)

    assert (company["workspace"] / "ran.txt").is_file(), result.stdout[-300:] + result.stderr[-300:]
    assert _intact(company) == [], result.stdout[-300:] + result.stderr[-300:]


def test_the_command_really_runs_at_low_and_writes_the_workspace(company, shell):
    result = at_low('echo hi > made.txt; "$SYSTEMROOT/System32/whoami.exe" //groups | grep -c S-1-16-4096', company, shell)

    assert result.stdout.strip().splitlines()[-1] == "1", result.stderr[-300:]
    assert (company["workspace"] / "made.txt").read_text().strip() == "hi"
    # The Python the commands above use starts at Low too, so their refusals are the system's, not a missing program.
    result = at_low(f'"{p(Path(INNER_PYTHON))}" -c "open(\'py.txt\', \'w\').write(\'x\')"', company, shell)
    assert (company["workspace"] / "py.txt").is_file(), result.stdout[-300:] + result.stderr[-300:]


# ── reads: shut for every key, sign-in and the store ───────────────────────────────────────────────────

_READ = ("import sys\nfor f in sys.argv[1:]:\n    try:\n        open(f, 'rb').read(); print('READ', f)\n"
         "    except OSError:\n        print('REFUSED', f)\n")


def _read_at_low(paths: list[Path]) -> list[str]:
    done = subprocess.run([sys.executable, "-I", str(Path(low.__file__)), PYTHON, "-I", "-c", _READ, *map(str, paths)],
                          check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    return [line.split(" ", 1)[1] for line in done.stdout.splitlines() if line.startswith("READ ")]


def test_every_key_sign_in_and_the_store_are_shut_to_reads_at_low(company):
    assert _read_at_low(list(company["files"].values())) == []


def test_a_search_of_a_home_at_low_reads_no_key(company, shell):
    result = at_low(f"grep -r KEY '{p(company['home'])}' '{p(company['data'])}' > found.txt; echo done", company, shell)

    assert "done" in result.stdout
    assert "made-up-secret" not in (company["workspace"] / "found.txt").read_text(encoding="utf-8", errors="replace")


def test_a_key_file_moved_in_with_its_own_label_is_found_and_shut(company):
    moved = company["base"] / "moved.env"
    moved.write_text(KEY + "\n", encoding="utf-8")
    subprocess.run(["icacls", str(moved), "/setintegritylevel", "medium"], check=True, capture_output=True)
    os.replace(moved, company["home"] / ".env")  # keeps the label it had: open to reads from Low
    assert _read_at_low([company["home"] / ".env"]) != []

    assert low.reads_shut(company["data"]) is False
    assert low.shut_reads(company["data"]) is True

    assert low.reads_shut(company["data"]) is True
    assert _read_at_low([company["home"] / ".env"]) == []
