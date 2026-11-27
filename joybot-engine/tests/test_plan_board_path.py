"""A board Task on the plan: the board's folder reaches the plan's program in a spelling it can read.

The engine writes the board's folder into the program's settings without escaping it, so a Windows
path's backslashes make the setting unreadable and the program stops (brief 020). The add-on gives
the engine the same folder with forward slashes, only inside a board worker on Windows.
"""

from __future__ import annotations

from pathlib import PureWindowsPath

import pytest
from conftest import part

plan = part("plan")

BOARD_DB = r"D:\VIBE CODING\j021 test\kanban\kanban.db"
TASK, DB, MARKER = "HERMES_KANBAN_TASK", "HERMES_KANBAN_DB", "HERMES_DELEGATED_CHILD_CONTEXT"


@pytest.fixture
def board_worker(monkeypatch):
    """This process as the board's own worker for one Task."""
    monkeypatch.setenv(TASK, "t_j021")
    monkeypatch.setenv(DB, BOARD_DB)
    monkeypatch.delenv(MARKER, raising=False)
    import os

    return os.environ


def test_a_board_worker_on_windows_gets_the_same_board_with_forward_slashes(board_worker):
    plan.respell_board_path(windows=True)

    assert board_worker[DB] == "D:/VIBE CODING/j021 test/kanban/kanban.db"
    assert PureWindowsPath(board_worker[DB]) == PureWindowsPath(BOARD_DB)


def test_a_session_is_left_alone(board_worker, monkeypatch):
    monkeypatch.delenv(TASK)

    plan.respell_board_path(windows=True)

    assert board_worker[DB] == BOARD_DB


def test_a_delegated_child_of_a_worker_is_left_alone(board_worker, monkeypatch):
    monkeypatch.setenv(MARKER, r"D:\VIBE CODING\j021 test")

    plan.respell_board_path(windows=True)

    assert board_worker[DB] == BOARD_DB


def test_off_windows_nothing_changes(board_worker):
    plan.respell_board_path(windows=False)

    assert board_worker[DB] == BOARD_DB


@pytest.mark.parametrize(
    "value",
    [
        "kanban\\kanban.db",
        "~\\kanban\\kanban.db",
        "D:/already/kanban.db",
        "",
        # device paths: Windows does not read forward slashes the same way after these prefixes
        "\\\\?\\D:\\VIBE CODING\\kanban\\kanban.db",
        "\\\\.\\D:\\VIBE CODING\\kanban\\kanban.db",
    ],
)
def test_a_path_that_is_not_plainly_a_whole_windows_path_is_not_guessed_at(board_worker, monkeypatch, value):
    monkeypatch.setenv(DB, value)

    plan.respell_board_path(windows=True)

    assert board_worker[DB] == value


def test_no_board_path_at_all_stays_absent(board_worker, monkeypatch):
    monkeypatch.delenv(DB)

    plan.respell_board_path(windows=True)

    assert DB not in board_worker


# ── the engine's own launch command for the plan's program ───────────────────


class _Captured(Exception):
    """Stops the engine right where it would start the program, holding the words it would use."""


def _writable_roots(monkeypatch) -> str:
    """The value the engine gives the program for the folders it may write to, as written."""
    from agent.transports import codex_app_server

    def capture(cmd, **_kwargs):
        raise _Captured(cmd)

    monkeypatch.setattr(codex_app_server.subprocess, "Popen", capture)
    with pytest.raises(_Captured) as stopped:
        codex_app_server.CodexAppServerClient(codex_bin="codex-not-started")
    cmd = stopped.value.args[0]
    [setting] = [word for word in cmd if word.startswith("sandbox_workspace_write.writable_roots=")]
    return setting.split("=", 1)[1]


def _read_like_the_program(value: str):
    import tomllib

    return tomllib.loads(f"v = {value}")["v"]


@pytest.mark.skipif(not plan._on_windows(), reason="the backslashes are those of a Windows path: elsewhere the path has none")
def test_unchanged_the_board_folder_is_unreadable_for_the_program(board_worker, monkeypatch):
    """Brief 020, reproduced: the backslashes are not valid in the setting's language."""
    import tomllib

    with pytest.raises(tomllib.TOMLDecodeError):
        _read_like_the_program(_writable_roots(monkeypatch))


def test_respelled_the_program_is_given_exactly_the_board_folder_and_nothing_wider(board_worker, monkeypatch):
    plan.respell_board_path(windows=True)

    roots = _read_like_the_program(_writable_roots(monkeypatch))

    assert roots == ["D:/VIBE CODING/j021 test/kanban"]
    assert PureWindowsPath(roots[0]) == PureWindowsPath(r"D:\VIBE CODING\j021 test\kanban")


# ── the engine's board fence and its board location read the new spelling the same ──


def _fence_and_board(board, outside):
    from agent.delegation_context import kanban_path_is_fenced
    from hermes_cli.kanban_db import kanban_db_path

    return (
        kanban_path_is_fenced(board),
        kanban_path_is_fenced(board.parent),
        kanban_path_is_fenced(outside),
        kanban_db_path().resolve(),
    )


@pytest.mark.skipif(not plan._on_windows(), reason="the spelling only changes on Windows")
def test_the_fence_and_the_board_give_the_same_answers_after_the_respelling(board_worker, monkeypatch, tmp_path):
    board = tmp_path / "kanban" / "kanban.db"
    board.parent.mkdir()
    board.write_bytes(b"")
    outside = tmp_path / "kanban-j021.txt"  # just outside, with the board folder's name as its start
    monkeypatch.setenv(DB, str(board))
    monkeypatch.setenv(MARKER, str(board.parent))  # what a process the worker starts carries
    before = _fence_and_board(board, outside)
    monkeypatch.delenv(MARKER)

    plan.respell_board_path()
    assert "\\" not in board_worker[DB]
    monkeypatch.setenv(MARKER, str(board.parent))
    after = _fence_and_board(board, outside)

    assert before == after == (True, True, False, board.resolve())


# ── when the add-on loads ─────────────────────────────────────────────────────


class _Loader:
    def register_memory_provider(self, provider):
        pass

    def register_hook(self, name, callback):
        pass


@pytest.mark.skipif(not plan._on_windows(), reason="the spelling only changes on Windows")
def test_the_add_on_respells_the_board_when_it_loads_in_a_board_worker(board_worker, monkeypatch):
    from conftest import load_addon

    monkeypatch.setenv("CODEX_HOME", "put back after the test")
    load_addon().register(_Loader())

    assert board_worker[DB] == "D:/VIBE CODING/j021 test/kanban/kanban.db"


@pytest.mark.skipif(not plan._on_windows(), reason="the spelling only changes on Windows")
def test_the_board_is_respelled_when_the_agent_starts_after_the_engine_binds_the_task(monkeypatch, root):
    """The engine's managed worker loads the add-on first and only then writes the Task's board into
    its environment (`gateway/session_kanban.py`, `bind_worker_context`); the Agent starts after that."""
    from conftest import load_addon

    addon = load_addon()
    monkeypatch.delenv(TASK, raising=False)
    monkeypatch.delenv(MARKER, raising=False)
    monkeypatch.setenv("CODEX_HOME", "put back after the test")
    addon.register(_Loader())  # loaded: no Task yet
    monkeypatch.setenv(TASK, "t_j021")  # what bind_worker_context writes, after
    monkeypatch.setenv(DB, BOARD_DB)
    home = root / "profiles" / "keza"
    home.mkdir(parents=True)

    started = addon.BrainProvider()
    started.initialize("s1", hermes_home=str(home), agent_identity="keza", agent_context="primary", platform="kanban")
    started.shutdown()

    import os

    assert os.environ[DB] == "D:/VIBE CODING/j021 test/kanban/kanban.db"
