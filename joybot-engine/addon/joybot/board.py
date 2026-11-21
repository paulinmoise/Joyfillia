"""Hermes's task board: the only file of the add-on that touches it.

A Mission's Tasks are Tasks on Hermes's own board, which Hermes's dispatcher starts, each
as the Agent it belongs to. Hermes does not publish the board's functions for add-ons, so
they are imported in one place (`_hermes`), the way Hermes's own task-board page imports
them, and every function here answers None when the board cannot be reached: a Mission then
says so, and nothing else of the add-on breaks. Nothing here raises.

Only Hermes's functions write to the board, never SQL of JoyBot's own: they keep the
board's history and its rules. JoyBot never asks the board to "dispatch now": that call
ignores the limit on how many Tasks run at once.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .missions import Plan, PlannedTask, TaskState
from .outside import UNCHECKED

BOARD = "default"
"""Hermes can keep several boards. Missions live on the first one, whichever is open in Hermes's own page."""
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
_GAVE_UP = {"crashed": "crashed", "timed_out": "timed_out", "spawn_failed": "could_not_start"}


def _hermes() -> tuple[Any, Any]:
    """Hermes's task-board functions, and its way of opening the board and closing it again."""
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    return kanban_db, connect_closing


def tenant(mission_id: int) -> str:
    """The label every Task of that Mission carries on the board."""
    return f"mission-{mission_id}"


# ── what a Task is told ──────────────────────────────────────────────────────


def task_body(plan: Plan, task: PlannedTask, number: int, mission_id: int) -> str:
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
            "A file you do not name there is deleted with this Task's folder.",
            "Nothing is sent outside the Company from a Task. If the work needs something sent, say so in your summary.",
        ]
    )


def review_brief(plan: Plan) -> str:
    """What the reviewer is told: every finish line, and how to give its verdict."""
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
        "Name every claim that has no source.",
        'Finish with kanban_complete. Put your verdict in its metadata, {"verdict": "pass"} or '
        '{"verdict": "changes"}, and begin the summary with the same word, PASS or CHANGES, '
        "followed by your reasons.",
    ]
    return "\n".join(lines)


# ── a Plan becomes Tasks ─────────────────────────────────────────────────────


def create(
    plan: Plan, *, mission_id: int, lead: str, lead_session: str, model: str, earlier: Sequence[str] = ()
) -> list[str] | None:
    """Put the Plan on the board: one Task for each of its Tasks, each waiting for the ones it
    comes after, then the Review, waiting for all of them. All in one write. The ids of the
    board's Tasks in that order, or None when the board cannot be reached or written.

    `earlier` are the finished Tasks of the Plan before this one, when the Owner sent the Mission
    back: a Task that waits for nothing in this Plan comes after them, so Hermes hands it what
    they handed over, the reviewer's reasons among it."""
    try:
        kb, connect_closing = _hermes()
        label = tenant(mission_id)
        with connect_closing(board=BOARD) as conn:
            # A Mission that is being planned has no Task that may still run. One found here was
            # left by a hand-over that broke off half-way: it would run, and be paid for, unseen.
            _archive(kb, conn, [task.id for task in kb.list_tasks(conn, tenant=label) if task.status != "done"])
            shared = {
                "created_by": lead, "tenant": label, "session_id": lead_session or None,
                "model_override": model or None, "workspace_kind": "scratch", "board": BOARD,
            }
            ids: list[str] = []
            with kb.write_txn(conn):
                for number, task in enumerate(plan.tasks, start=1):
                    ids.append(
                        kb.create_task(
                            conn, title=task.title, body=task_body(plan, task, number, mission_id), assignee=task.agent,
                            parents=[ids[waits_for - 1] for waits_for in task.after] or list(earlier), **shared,
                        )
                    )
                ids.append(
                    kb.create_task(
                        conn, title=f"Review of Mission {mission_id}", body=review_brief(plan), assignee=plan.reviewer,
                        parents=list(ids), **shared,
                    )
                )
            return ids
    except Exception:
        return None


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
        with connect_closing(board=BOARD) as conn:
            _archive(kb, conn, [task.id for task in kb.list_tasks(conn, tenant=label) if task.status != "done"])
            ids: list[str] = []
            with kb.write_txn(conn):
                for title, body, agent, effort, copy in tasks:
                    ids.append(
                        kb.create_task(
                            conn, title=title, body=body, assignee=agent, created_by=lead, tenant=label,
                            session_id=lead_session or None, workspace_kind="dir", workspace_path=copy,
                            reasoning_effort=effort, project_id="", board=BOARD,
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


def _company_folders(kb: Any, task_id: str) -> list[Path]:
    """Where a file a Task hands back may lie: the folder Hermes keeps that Task's files in, and
    each Agent's own working folder. Never the data folder itself, which holds the keys."""
    from hermes_constants import get_hermes_home

    from .attach import agent_homes, brain_root

    folders = [kb.task_attachments_dir(task_id, board=BOARD)]
    folders += [home / "workspace" for home in agent_homes(brain_root(get_hermes_home())).values()]
    return [folder.resolve() for folder in folders]


def _offered(kb: Any, task_id: str, named: list[object]) -> tuple[str, ...]:
    """The files among `named` that exist inside the Company's folders, each once. A link is
    followed first, so one that points outside is outside."""
    try:
        folders = _company_folders(kb, task_id)
    except Exception:
        return ()
    files: list[str] = []
    for name in named:
        if not isinstance(name, str) or not name.strip():
            continue
        try:
            path = Path(name.strip()).expanduser().resolve()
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


def _state(kb: Any, conn: Any, task_id: str) -> TaskState:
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
        files=_offered(kb, task_id, [*kept, *artifacts]) if status == "done" else (),
        failed_reason=_why_failed(kb, conn, task_id) if status == "failed" else None,
    )


def states(board_ids: list[str]) -> dict[str, TaskState] | None:
    """What the board says of each of those Tasks now. None when the board cannot be reached.
    A Task that is not on the board is failed, as "missing"."""
    try:
        kb, connect_closing = _hermes()
        if not board_ids:
            return {}
        with connect_closing(board=BOARD) as conn:
            return {task_id: _state(kb, conn, task_id) for task_id in board_ids}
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
        with connect_closing(board=BOARD) as conn:
            labelled = [] if mission_id is None else [task.id for task in kb.list_tasks(conn, tenant=tenant(mission_id))]
            every = [*board_ids, *(task_id for task_id in labelled if task_id not in board_ids)]
            live = [task_id for task_id in every if getattr(kb.get_task(conn, task_id), "status", "done") != "done"]
            return _archive(kb, conn, live)
    except Exception:
        return None


def release(board_ids: list[str]) -> int | None:
    """Set going again those of the Tasks that Hermes parked. How many, or None when the board
    cannot be reached. A Task that is done, stopped or not parked is left as it is."""
    try:
        kb, connect_closing = _hermes()
        if not board_ids:
            return 0
        with connect_closing(board=BOARD) as conn:
            parked = [task_id for task_id in board_ids if getattr(kb.get_task(conn, task_id), "status", "") == "blocked"]
            return sum(1 for task_id in parked if kb.unblock_task(conn, task_id))
    except Exception:
        return None
