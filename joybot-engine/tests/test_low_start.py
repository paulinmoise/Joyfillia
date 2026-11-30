"""`low.start_low`: the app's git host starts git at Low with it (brief 277, slice 2).

The host loads `low.py` by its path and calls `start_low(argv, cwd, handles, no_window)`: the same token as an
Agent's command (`_low_token`), git's folder as the child's current folder, git's pipes given by the host. The
launcher's own `main` keeps its behaviour: it goes through the same function with this program's handles.
"""

from __future__ import annotations

import inspect
import os
import sys
import threading
from pathlib import Path

import pytest
from conftest import part

low = part("low")

WINDOWS = os.name == "nt"
windows_only = pytest.mark.skipif(not WINDOWS, reason="Windows integrity levels")
PYTHON = getattr(sys, "_base_executable", None) or sys.executable
LOW_SID = "S-1-16-4096"


def test_start_low_is_public_with_the_hosts_arguments():
    assert list(inspect.signature(low.start_low).parameters) == ["argv", "cwd", "handles", "no_window"]


def test_start_low_refuses_off_windows(tmp_path):
    if WINDOWS:
        pytest.skip("off Windows only")
    mark = tmp_path / "ran"
    with pytest.raises(OSError):
        low.start_low([PYTHON, "-c", f"open({str(mark)!r}, 'w')"], cwd=str(tmp_path))
    assert not mark.exists()


def test_the_launcher_starts_its_program_through_start_low(monkeypatch):
    """`main` (the Agents' launcher) is unchanged in what it does: it starts the program with this program's own
    handles, in this program's folder, with the window the launcher has."""
    seen = []
    monkeypatch.setattr(low, "start_low", lambda argv, cwd=None, handles=None, no_window=False: seen.append(
        (argv, cwd, handles, no_window)) or 0)
    assert low._start_low(["git", "status"]) == 0
    assert seen == [(["git", "status"], None, None, False)]


def _captured(argv: list[str], cwd: str) -> tuple[int, str]:
    """Run argv through start_low with pipes of our own, as the host does for its read of the filters."""
    import msvcrt

    read, write = os.pipe()
    out: list[bytes] = []
    reader = threading.Thread(target=lambda: out.append(os.fdopen(read, "rb").read()))
    reader.start()
    try:
        code = low.start_low(argv, cwd=cwd, handles=(None, msvcrt.get_osfhandle(write), msvcrt.get_osfhandle(write)),
                             no_window=True)
    finally:
        os.close(write)
    reader.join(30)
    return code, b"".join(out).decode("utf-8", "replace")


@windows_only
def test_start_low_runs_at_low_in_the_given_folder_with_the_given_pipes(tmp_path):
    code, text = _captured(["whoami", "/groups"], str(tmp_path))
    assert code == 0
    assert LOW_SID in text
    # The folder on a line of its own: a Python at Low may first warn on the same pipe (its own libraries unread).
    code, text = _captured([PYTHON, "-c", "import os; print('cwd=' + os.getcwd())"], str(tmp_path))
    assert code == 0
    folders = [line[len("cwd="):] for line in text.splitlines() if line.startswith("cwd=")]
    assert len(folders) == 1, text
    assert Path(folders[0]).resolve() == tmp_path.resolve()


@windows_only
def test_start_low_gives_back_the_exit_code(tmp_path):
    assert _captured([PYTHON, "-c", "raise SystemExit(7)"], str(tmp_path))[0] == 7


@windows_only
def test_a_program_started_by_start_low_cannot_write_the_owners_home(tmp_path):
    target = Path(os.environ["USERPROFILE"]) / f"joyfillia-start-low-{os.getpid()}.txt"
    script = f"try:\n    open({str(target)!r}, 'w')\n    print('wrote')\nexcept PermissionError:\n    print('denied')"
    try:
        _code, text = _captured([PYTHON, "-c", script], str(tmp_path))
        assert "denied" in text, text
        assert not target.exists()
    finally:
        target.unlink(missing_ok=True)
