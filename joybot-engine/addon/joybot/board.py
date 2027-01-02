"""Hermes's task board: the only file of the add-on that touches it.

A Mission's Tasks are Tasks on Hermes's own board, which Hermes's dispatcher starts, each
as the Agent it belongs to. Hermes does not publish the board's functions for add-ons, so
they are imported in one place (`_hermes`), the way Hermes's own task-board page imports
them, and every function here answers None when the board cannot be reached: a Mission then
says so, and nothing else of the add-on breaks. Nothing here raises, but for one thing: `create`
lets `NoTaskFolder` through, because its sentence says what the person can put right.

Only Hermes's functions write to the board, never SQL of JoyBot's own: they keep the
board's history and its rules. JoyBot never asks the board to "dispatch now": that call
ignores the limit on how many Tasks run at once.

Missions are on Joyfillia's own board, and each of their Tasks works in a folder of its own outside
that board's folder (brief 023), made by task_folders.py. An Agent on the plan may write, besides its
Task's folder, only to the folder of the board its Task is on: for Hermes's first board that is the
whole data folder, for a board of its own only that board's folder, which then holds no other Task's
folder. Missions made before are read, stopped and set going again on the first board, and a Mission
keeps the board it started on.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import paths, task_folders
from .missions import NoTaskFolder, Plan, PlannedTask, TaskState
from .outside import UNCHECKED

BOARD = "joyfillia"
"""Joyfillia's own board, where every new Mission's Tasks are put."""
EARLIER_BOARD = "default"
"""Hermes's first board, where the Missions made before Joyfillia had a board of its own still are."""
BOARD_NAME = "Joyfillia"
RESULT_MAX = 4000
"""The most of a Task's result or summary that is handed on, in characters."""
_READ_MOST = 400_000

REMEMBER = "Record what you learn with brain_remember, with its source."

# What Hermes calls a Task's place on the board, in JoyBot's words.
_STATUS = {
    "todo": "waiting", "ready": "ready", "running": "running", "review": "running",
    # Put off by its Agent: Hermes starts it again only when somebody sets it going by hand.
    "scheduled": "failed",
    "done": "done", "archived": "stopped", "blocked": "failed", "triage": "failed",
}
# Why Hermes gave up on a Task after its tries, by how the last try ended.
_GAVE_UP = {"crashed": "crashed", "timed_out": "timed_out", "spawn_failed": "could_not_start", "reclaimed": "timed_out"}
# A worker's run that stalls (no sign of life) is reclaimed by the engine: for the Owner it got stuck (brief 027).

WORKER_TRIES = 2
"""A team worker's Task is tried once more after a run that failed or stalled, and then parked for the
Chief of Staff to tell the Owner (brief 027). Set on each Task, so the engine's own setting cannot change it."""


def _hermes() -> tuple[Any, Any]:
    """Hermes's task-board functions, and its way of opening the board and closing it again."""
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    return kanban_db, connect_closing


class MadeTasks(list):
    """The ids of the Tasks a Plan put on the board, in order, with the folder made for each
    (`folders`, by id; brief 025). The Mission's books record those folders with the Plan."""

    folders: dict[str, str]

    def __init__(self, ids: Sequence[str], folders: dict[str, str]):
        super().__init__(ids)
        self.folders = dict(folders)


@contextmanager
def _boards(kb: Any, connect_closing: Any) -> Iterator[list[tuple[str, Any]]]:
    """Joyfillia's own board, once it was made, then the first board: each with its connection.
    Reading never makes Joyfillia's board; only a Plan does (`create`)."""
    slugs = [BOARD] if kb.board_exists(BOARD) else []
    with ExitStack() as opened:
        yield [(slug, opened.enter_context(connect_closing(board=slug))) for slug in [*slugs, EARLIER_BOARD]]


def _found(kb: Any, boards: list[tuple[str, Any]], task_id: str) -> tuple[str, Any]:
    """The board that holds that Task, Joyfillia's own first; the first of them when none does."""
    return next(((slug, conn) for slug, conn in boards if kb.get_task(conn, task_id) is not None), boards[0])


def _make_board(kb: Any) -> None:
    """Joyfillia's own board, made the first time a Plan or a team puts Tasks on it."""
    if not kb.board_exists(BOARD):
        kb.create_board(BOARD, name=BOARD_NAME, description="The Tasks of Joyfillia's Missions.")


def tenant(mission_id: int) -> str:
    """The label every Task of that Mission carries on the board."""
    return f"mission-{mission_id}"


# ── what a Task is told ──────────────────────────────────────────────────────


def _where_files_are(numbers: Sequence[int], folders: Sequence[str], before: Sequence[str]) -> list[str]:
    """The folder of each of those Tasks, and of the round before when the Mission was sent back, by their whole paths:
    an Agent may name its file by a short name, which says nothing to the next one (review 408)."""
    lines = [f"Task {number}'s files are in {folders[number - 1]}." for number in numbers] if folders else []
    return lines + [f"Files of the round before are in {folder}." for folder in before]


def task_body(
    plan: Plan, task: PlannedTask, number: int, mission_id: int, folders: Sequence[str] = (), before: Sequence[str] = ()
) -> str:
    """What a Task is told. `folders` are the folders made for the Plan's Tasks, in order, and `before` those of the
    round before that are still there."""
    return "\n".join(
        [
            task.what,
            "",
            f"Finish line: {task.finish_line}",
            "",
            f"This is Task {number} of {len(plan.tasks)} of Mission {mission_id}. "
            f"The whole Mission is done when: {plan.finish_line}",
            REMEMBER,
            'Finish with kanban_complete: say what you found in the summary, and name every file you made in "artifacts". '
            "A file you do not name there is not handed on.",
            "The folder you start in is this Task's own: put every file you make there. "
            "You start in it, so no cd is needed. A file of an earlier Task is read where its hand-over names it.",
            *_where_files_are(task.after, folders, before),
            "Nothing is sent outside the Company from a Task. If the work needs something sent, say so in your summary.",
        ]
    )


def review_brief(plan: Plan, folders: Sequence[str] = (), before: Sequence[str] = ()) -> str:
    """What the reviewer is told: every finish line, where each Task's files are (`folders` and `before`, as in
    `task_body`), and how to give its verdict."""
    lines = [
        "Review the result of this Mission against its finish lines. You did none of this work.",
        "",
        f"The Mission is done when: {plan.finish_line}",
    ]
    lines += [
        f'Task {number}, "{task.title}" ({task.agent}), is done when: {task.finish_line}'
        for number, task in enumerate(plan.tasks, start=1)
    ]
    lines += [
        "",
        "What each Task handed over is given to you with this Task.",
        "The folder you start in is this Review's own: put any file you make there. "
        "You start in it, so no cd is needed. The files of each Task are read where its hand-over names them.",
        *_where_files_are(range(1, len(plan.tasks) + 1), folders, before),
        "Name every claim that has no source.",
        'Finish with kanban_complete. Put your verdict in its metadata, {"verdict": "pass"} or '
        '{"verdict": "changes"}, and begin the summary with the same word, PASS or CHANGES, '
        "followed by your reasons.",
    ]
    return "\n".join(lines)


# ── a Plan becomes Tasks ─────────────────────────────────────────────────────


def create(
    plan: Plan, *, mission_id: int, lead: str, lead_session: str, model: str, earlier: Sequence[str] = (),
    earlier_folders: Sequence[str] = (),
) -> list[str] | None:
    """Put the Plan on the board: one Task for each of its Tasks, each waiting for the ones it
    comes after, then the Review, waiting for all of them. All in one write. The ids of the
    board's Tasks in that order, or None when the board cannot be reached or written.

    `earlier` are the finished Tasks of the Plan before this one, when the Owner sent the Mission
    back: a Task that waits for nothing in this Plan comes after them, so Hermes hands it what
    they handed over, the reviewer's reasons among it.
    `earlier_folders` are the folders recorded for those Tasks.

    Each Task's folder is made before the Tasks are, and taken away again when they are not kept.
    `NoTaskFolder` when the folders cannot be made: no Task was."""
    folders: list[str] = []
    try:
        kb, connect_closing = _hermes()
        label = tenant(mission_id)
        with _boards(kb, connect_closing) as boards:
            # A Mission that is being planned has no Task that may still run. One found here was
            # left by a hand-over that broke off half-way: it would run, and be paid for, unseen.
            for _, conn in boards:
                _archive(kb, conn, [task.id for task in kb.list_tasks(conn, tenant=label) if task.status != "done"])
            # A Mission sent back keeps the board it started on: a Task can wait only for Tasks on its own board.
            on = _found(kb, boards, earlier[0])[0] if earlier else BOARD
        # Before the new folders are made: when a person deleted the Mission's folder, they get the same names.
        before = [folder for folder in earlier_folders if Path(folder).is_dir()]
        if on == BOARD:
            _make_board(kb)
            folders = _new_folders(mission_id, [task.title for task in plan.tasks])

        made: list[str] = []

        def put(conn: Any, **fields: Any) -> str:
            # On the first board a Mission made before keeps working as it did.
            where = {"workspace_kind": "scratch"}
            if folders:
                where = {"workspace_kind": "dir", "workspace_path": folders[len(made)]}
            made.append(kb.create_task(conn, **fields, **where))
            return made[-1]

        with connect_closing(board=on) as conn:
            shared = {
                "created_by": lead, "tenant": label, "session_id": lead_session or None,
                "model_override": model or None, "board": on,
            }
            ids: list[str] = []
            with kb.write_txn(conn):
                for number, task in enumerate(plan.tasks, start=1):
                    ids.append(
                        put(
                            conn, title=task.title, assignee=task.agent,
                            body=task_body(plan, task, number, mission_id, folders, before),
                            parents=[ids[waits_for - 1] for waits_for in task.after] or list(earlier), **shared,
                        )
                    )
                ids.append(
                    put(
                        conn, title=f"Review of Mission {mission_id}", assignee=plan.reviewer,
                        body=review_brief(plan, folders, before),
                        parents=list(ids), **shared,
                    )
                )
            return MadeTasks(ids, dict(zip(ids, folders, strict=True)) if folders else {})
    except NoTaskFolder:
        raise
    except Exception:
        take_back(folders)
        return None


def _new_folders(mission_id: int, titles: Sequence[str]) -> list[str]:
    from hermes_constants import get_hermes_home

    from .attach import brain_root

    return task_folders.make(mission_id, titles, data_folder=brain_root(get_hermes_home()))


def take_back(folders: Sequence[str]) -> None:
    """Remove the folders made for a Plan whose Tasks were not kept (`MadeTasks.folders`), while they are empty."""
    task_folders.take_back(folders)


def create_team(
    tasks: Sequence[tuple[str, str, str, str, str]], *, mission_id: int, lead: str, lead_session: str
) -> list[str] | None:
    """Put a team on the board (brief 016): one Task per worker, given as (title, body, Agent, effort,
    copy), each run in that worker's own copy of the Workspace's folder (the board's kind `dir`) at its
    own effort, all free to start at once, with no Review. All in one write. The ids in that order, or
    None when the board cannot be reached or written."""
    try:
        kb, connect_closing = _hermes()
        label = tenant(mission_id)
        _make_board(kb)
        with connect_closing(board=BOARD) as conn:
            _archive(kb, conn, [task.id for task in kb.list_tasks(conn, tenant=label) if task.status != "done"])
            ids: list[str] = []
            with kb.write_txn(conn):
                for title, body, agent, effort, copy in tasks:
                    ids.append(
                        kb.create_task(
                            conn, title=title, body=body, assignee=agent, created_by=lead, tenant=label,
                            session_id=lead_session or None, workspace_kind="dir", workspace_path=copy,
                            reasoning_effort=effort, project_id="", board=BOARD, max_retries=WORKER_TRIES,
                        )
                    )
            return ids
    except Exception:
        return None


# ── what the board says of a Task ────────────────────────────────────────────


def _moment(epoch: object) -> str | None:
    if not isinstance(epoch, (int, float)) or isinstance(epoch, bool) or epoch <= 0:
        return None
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _hidden(text: object) -> str:
    """`text` as it may be handed on: its secrets hidden by Hermes's own redactor, and cut. The
    whole text is searched for secrets before it is cut, so a key that straddles the cut is not
    left half in view. When secrets cannot be hidden, nothing of the text is shown."""
    if not isinstance(text, str) or not text.strip():
        return ""
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        return UNCHECKED
    safe = redact_sensitive_text(text[:_READ_MOST], force=True).strip()
    return safe if len(safe) <= RESULT_MAX else safe[: RESULT_MAX - 1] + "…"


def _company_folders(kb: Any, task_id: str, board: str) -> list[Path]:
    """Where a file a Task hands back may lie: the folder Hermes keeps that Task's files in, and
    each Agent's own working folder. Never the data folder itself, which holds the keys."""
    from hermes_constants import get_hermes_home

    from .attach import agent_homes, brain_root

    folders = [kb.task_attachments_dir(task_id, board=board)]
    folders += [home / "workspace" for home in agent_homes(brain_root(get_hermes_home())).values()]
    return [folder.resolve() for folder in folders]


_KEPT_BY = "joyfillia:"
"""How a copy Joyfillia kept of a Task's file is marked on the board, with where it came from."""


def _own_folder(kb: Any, task: Any) -> Path | None:
    """The folder Joyfillia gave that Task, or None. A Task made by hand may name any folder at all, and a folder that
    became a link while its Task ran leads to somebody else's files (review 413, F1)."""
    if task.workspace_kind != "dir" or not task.workspace_path:
        return None
    own = Path(task.workspace_path)
    if not own.is_absolute() or not task_folders.is_one(own, kb.kanban_home()) or task_folders.led_away(str(own)):
        return None
    return own.resolve()


def _file_named(name: object, own: Path | None) -> Path | None:
    """The file an Agent means by a name it handed over, links followed. A name that is no whole path is from the Task's
    own folder, where the Agent stood when it wrote it, and never leads out of it; with no such folder it is none. A
    whole path may be written the way Git Bash prints it (`/c/Users/…`; review 408, N6)."""
    if not isinstance(name, str) or not name.strip():
        return None
    try:
        path = Path(paths.shell_drive(name.strip())).expanduser()
        if path.is_absolute():
            return path.resolve()
        inside = None if own is None else (own / path).resolve()
    except (OSError, ValueError, RuntimeError):  # RuntimeError: `~` of somebody this computer does not know
        return None
    return inside if inside is not None and inside.is_relative_to(own) else None


def _keep_copies(kb: Any, conn: Any, task: Any, board: str, named: list[object]) -> None:
    """Keep beside the board a copy of each file a finished Task named from its own folder, once, as
    Hermes does for a Task in one of its own scratch folders. A link is followed first, so one that
    leads out of the folder is not copied; neither is a file over Hermes's limit for a Task's file."""
    own = _own_folder(kb, task)
    if own is None:
        return
    copied = {attachment.uploaded_by for attachment in kb.list_attachments(conn, task.id)}
    for name in named:
        path = _file_named(name, own)
        if path is None:
            continue
        try:
            if not path.is_relative_to(own) or path == own or not path.is_file():
                continue
            mark = _KEPT_BY + path.relative_to(own).as_posix()
            if mark in copied:
                continue
            with path.open("rb") as file:
                data = file.read(kb.KANBAN_ATTACHMENT_MAX_BYTES + 1)
                # The file opened is the one checked, not a link put in its place meanwhile.
                if _file_named(name, own) != path or not os.path.samestat(os.fstat(file.fileno()), path.stat()):
                    continue
            if len(data) > kb.KANBAN_ATTACHMENT_MAX_BYTES:
                continue
            kb.store_attachment_bytes(conn, task.id, path.name, data, uploaded_by=mark, board=board)
            copied.add(mark)
        except (OSError, ValueError):
            continue


def _offered(kb: Any, task_id: str, board: str, named: list[object], own: Path | None) -> tuple[str, ...]:
    """The files among `named` that exist inside the Company's folders, each once. A link is
    followed first, so one that points outside is outside."""
    try:
        folders = _company_folders(kb, task_id, board)
    except Exception:
        return ()
    files: list[str] = []
    for name in named:
        path = _file_named(name, own)
        if path is None:
            continue
        try:
            inside = path.is_file() and any(path.is_relative_to(folder) and path != folder for folder in folders)
        except (OSError, ValueError):
            continue
        if inside and str(path) not in files:
            files.append(str(path))
    return tuple(files)


def _why_failed(kb: Any, conn: Any, task_id: str) -> str:
    """Why a Task that Hermes parked is parked, from the newest thing the board's history says of it."""
    for event in reversed(kb.list_events(conn, task_id)):
        payload = event.payload if isinstance(event.payload, dict) else {}
        if event.kind == "gave_up":
            return _GAVE_UP.get(str(payload.get("trigger_outcome") or ""), "parked")
        if event.kind in ("blocked", "block_loop_detected"):
            return "parked" if payload.get("reason") == "initial_status" else "asked_for_help"
        if event.kind == "unblocked":
            break
    return "parked"


def _state(kb: Any, conn: Any, task_id: str, board: str) -> TaskState:
    task = kb.get_task(conn, task_id)
    if task is None:
        return TaskState(
            status="failed", agent="", started_at=None, ended_at=None, result="", summary="", metadata={}, files=(),
            failed_reason="missing",
        )
    status = _STATUS.get(task.status, "failed")
    done = [run for run in kb.list_runs(conn, task_id) if run.outcome == "completed"]
    handed = done[-1].metadata if done and isinstance(done[-1].metadata, dict) else {}
    said = handed.get("verdict")
    artifacts = handed.get("artifacts") if isinstance(handed.get("artifacts"), (list, tuple)) else []
    if status == "done":
        _keep_copies(kb, conn, task, board, list(artifacts))
    kept = [attachment.stored_path for attachment in kb.list_attachments(conn, task_id)]
    return TaskState(
        status=status,
        agent=task.assignee or "",
        started_at=_moment(task.started_at),
        ended_at=_moment(task.completed_at) if status == "done" else None,
        result=_hidden(task.result),
        summary=_hidden(kb.latest_summary(conn, task_id)),
        # Only what JoyBot reads. The rest is the Agent's own, and may hold anything.
        metadata={"verdict": said.strip()[:40]} if isinstance(said, str) else {},
        files=_offered(kb, task_id, board, [*kept, *artifacts], _own_folder(kb, task)) if status == "done" else (),
        failed_reason=_why_failed(kb, conn, task_id) if status == "failed" else None,
    )


def states(board_ids: list[str]) -> dict[str, TaskState] | None:
    """What the board says of each of those Tasks now. None when the board cannot be reached.
    A Task that is not on the board is failed, as "missing"."""
    try:
        kb, connect_closing = _hermes()
        if not board_ids:
            return {}
        with _boards(kb, connect_closing) as boards:
            found = {task_id: _found(kb, boards, task_id) for task_id in board_ids}
            return {task_id: _state(kb, conn, task_id, slug) for task_id, (slug, conn) in found.items()}
    except Exception:
        return None


# ── the conversations a Task was worked on in ────────────────────────────────


@dataclass(frozen=True)
class Conversation:
    """One try at a Task, in the conversation Hermes gave it (brief 363)."""

    session_id: str
    store: str
    """The file Hermes says it is kept in. What the board says, not proof: the reader checks it (`task_work.py`)."""
    ended: bool
    """Whether that try is over, so nothing in it still runs."""


def conversations(board_id: str) -> list[Conversation] | None:
    """The conversation of each try at that Task, oldest first; [] before its first. None when the board cannot be
    reached. A note that names another Task, try or board is left out."""
    try:
        kb, connect_closing = _hermes()
        with _boards(kb, connect_closing) as boards:
            slug, conn = _found(kb, boards, board_id)
            over = {run.id: run.ended_at is not None for run in kb.list_runs(conn, board_id)}
            found: dict[int, Conversation] = {}
            for event in kb.list_events(conn, board_id):
                said = event.payload if event.kind == "owner_admitted" and isinstance(event.payload, dict) else {}
                session, store = said.get("session_id"), said.get("db")
                asked = "kanban:" + json.dumps([slug, board_id, event.run_id], separators=(",", ":"))
                if event.run_id in over and said.get("request_id") == asked and isinstance(session, str) and isinstance(store, str):
                    found[event.run_id] = Conversation(session, store, ended=over[event.run_id])
            return [found[run] for run in sorted(found)]
    except Exception:
        return None


# ── stopping, and starting again ─────────────────────────────────────────────


def _archive(kb: Any, conn: Any, board_ids: list[str]) -> int:
    """Take those Tasks off the board, the later ones first. Hermes lets a Task start once the
    ones it waited for are archived, so no Task may be left that waited for one taken off before it."""
    return sum(1 for task_id in reversed(board_ids) if kb.archive_task(conn, task_id))


def stop(board_ids: list[str], *, mission_id: int | None = None) -> int | None:
    """Take off the board every one of those Tasks that is not done: what has not started is
    archived, and what runs is ended by Hermes and archived. Nothing of them can start afterwards.
    How many were taken off, or None when the board cannot be reached.

    With `mission_id`, every unfinished Task that carries that Mission's label goes too: one an
    Agent made by itself with Hermes's own tool, or one left by a hand-over that broke off, is in
    no Plan, and Hermes would start it the moment the Task it waited for is archived."""
    try:
        kb, connect_closing = _hermes()
        if not board_ids and mission_id is None:
            return 0
        taken = 0
        with _boards(kb, connect_closing) as boards:
            for _, conn in boards:
                labelled = [] if mission_id is None else [task.id for task in kb.list_tasks(conn, tenant=tenant(mission_id))]
                every = [*board_ids, *(task_id for task_id in labelled if task_id not in board_ids)]
                live = [task_id for task_id in every if getattr(kb.get_task(conn, task_id), "status", "done") != "done"]
                taken += _archive(kb, conn, live)
        return taken
    except Exception:
        return None


def release(board_ids: list[str]) -> int | None:
    """Set going again those of the Tasks that Hermes parked. How many, or None when the board
    cannot be reached. A Task that is done, stopped or not parked is left as it is."""
    try:
        kb, connect_closing = _hermes()
        if not board_ids:
            return 0
        with _boards(kb, connect_closing) as boards:
            found = [(task_id, _found(kb, boards, task_id)[1]) for task_id in board_ids]
            return sum(
                1 for task_id, conn in found
                if getattr(kb.get_task(conn, task_id), "status", "") == "blocked" and kb.unblock_task(conn, task_id)
            )
    except Exception:
        return None
