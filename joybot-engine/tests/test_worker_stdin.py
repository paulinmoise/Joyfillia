"""git started from inside the engine's worker (brief 016c).

In the engine's worker, stdin is the engine's control pipe, and a thread of the worker is always
blocked reading it. On Windows a program that is given that pipe hangs at its start while the read
waits, and git is such a program: every git the add-on starts there must get an empty stdin. Each test
runs one look in a child process made like that worker, against real git, and needs it to answer in
seconds. Before the fix the look at a folder's hidden history and the Owner's own settings hung.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")

TESTS = Path(__file__).resolve().parent
ANSWERS_WITHIN = 5.0
"""Seconds a look takes at most in a worker; each one runs well under a second on its own."""

CHILD = """
import json, os, sys, threading, time
sys.path.insert(0, {tests!r})
from conftest import part
threading.Thread(target=lambda: sys.stdin.buffer.read(1), daemon=True).start()  # the worker's control reader
time.sleep(0.3)
started = time.monotonic()
try:
    {step}
    said = round(time.monotonic() - started, 2)
except BaseException as raised:
    said = repr(raised)
print(json.dumps(said), flush=True)
os._exit(0)
"""


def in_a_worker(step: str, tmp_path: Path) -> float | str:
    """Seconds the step took in a child whose stdin is a pipe a thread is reading, or what it raised.
    The pipe stays open, as the engine's does: closing it would end the read. Fails when the child
    does not answer at all within 60 seconds."""
    out, err = tmp_path / "child.out", tmp_path / "child.err"
    with open(out, "wb") as said, open(err, "wb") as failed:
        child = subprocess.Popen(
            [sys.executable, "-c", CHILD.format(tests=str(TESTS), step=step)], stdin=subprocess.PIPE, stdout=said, stderr=failed,
        )
        try:
            child.wait(timeout=60)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(child.pid)], capture_output=True, stdin=subprocess.DEVNULL, check=False)
            child.kill()
            child.wait(timeout=30)
            pytest.fail(f"the look did not answer within 60 seconds in a worker: {step}")
        finally:
            child.stdin.close()
    assert child.returncode == 0, err.read_text("utf-8", "replace")[-2000:]
    return json.loads(out.read_text("utf-8").strip().splitlines()[-1])


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("[user]\n\tname = Test\n\temail = test@example.com\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def cakes(tmp_path) -> Path:
    """A kept folder with two workers' copies."""
    made = tmp_path / "Kigali Cakes"
    made.mkdir()
    (made / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    history.ensure_history(str(made))
    for name in ("mission-1-1", "mission-1-2"):
        copies.make_copy(str(made), name)
    return made


def answered_in_time(said: float | str) -> None:
    assert isinstance(said, float), f"the look failed in a worker: {said}"
    assert said < ANSWERS_WITHIN, f"the look took {said} s in a worker"


def test_the_look_at_a_folders_hidden_history_answers_in_a_worker(cakes, tmp_path):
    config = cakes / ".git" / "config"
    answered_in_time(in_a_worker(f"part('history_watch')._settings({str(config)!r})", tmp_path))


def test_the_wall_answers_in_a_worker(cakes, tmp_path):
    own = cakes / ".worktrees" / "mission-1-1"
    answered_in_time(in_a_worker(f"part('worker_wall').state({str(cakes)!r}, {str(own)!r})", tmp_path))


def test_the_owners_own_git_settings_are_read_in_a_worker(tmp_path):
    answered_in_time(in_a_worker("assert part('history_online')._owners_setting('user.name') == 'Test'", tmp_path))
