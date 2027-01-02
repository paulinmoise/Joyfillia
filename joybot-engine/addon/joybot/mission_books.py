"""Missions on the shared store: each Mission, the Tasks of its Plan, and what it cost.

The Tasks themselves live on Hermes's task board. Here is kept which Tasks of the board are
which Mission's, in which order, with the Plan they came from, so a Mission can be shown,
stopped and added up after any restart. This file never touches the board: it is handed
whatever does (`board.py`), or a stand-in.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import budget as budget_rules
from . import missions
from .books import Books, Spent
from .missions import NoTaskFolder, Plan, PlanRefused, TaskState, Verdict
from .plan import PROVIDER as PLAN_PROVIDER
from .store import BrainStore, utc_now

SENTENCE_MAX = 2000
MODEL_MAX = 200
REVIEW_TITLE = "Review"

ACCEPTED = "The Plan is accepted and its Tasks are on the board. You will be told when they are done."
ALREADY = "This Mission already has its Plan."
NO_BOARD = (
    "The task board cannot be reached, so the Plan was not started and nothing was created. "
    "Tell the Owner. Do not do the Tasks yourself."
)
TELL_THE_OWNER = " Tell the Owner. Do not do the Tasks yourself."
WHICH = "Say which Mission the Plan is for, with the number JoyBot gave you."

PLANNABLE = ("planning", "sent_back")
"""The states in which a Mission waits for a Plan from its Boss: its first, or its next after Send back."""

COPY_ENDS = ("merged", "thrown_away")
"""How a team worker's copy of the folder can end."""

REFUSALS_MOST = 5
"""How many Plans of one Mission may be refused. Each refusal is a model call the Owner pays for,
and a Boss that has not got it right by then will not by trying again."""
LAST_TRY = (
    " That was the fifth Plan refused for this Mission. Stop now: hand over no other Plan, and tell the Owner "
    "what is unclear."
)


def budget_key(mission_id: int) -> str:
    """Where a team's own Budget is kept: beside the Company's, one setting per Mission (brief 027).
    No setting: the Mission has none, as every Mission made before."""
    return f"budget.mission:{int(mission_id)}"


def no_more(mission_id: int) -> str:
    return (
        f"Five Plans for Mission {mission_id} were refused, so it takes no more. Do not try again. "
        "Tell the Owner what is unclear."
    )

# The Boss's last call of the turn it planned in is made just after the Plan was accepted.
_CLOSING_WORDS_S = 120

_MISSION = (
    "id, sentence, workspace_id, lead, lead_session, model, state, finish_line, reviewer, started_at, planned_at,"
    " ended_at, owners_call, plan_refusal, plan_refusals, round"
)
_TASK = "position, board_id, title, agent, kind, what, finish_line, after, paused_for, paused_at, copy, copy_ended"


@dataclass(frozen=True)
class Mission:
    id: int
    """The Mission's number, which the Owner and the Boss know it by."""
    sentence: str
    workspace_id: int
    lead: str
    lead_session: str
    """The conversation the Boss planned it in. '' until the Boss has answered."""
    model: str
    """The one model every Task runs on. '': each Agent's own."""
    state: str
    """One of `missions.STATES`, as last worked out. The task board is the truth while it can be read."""
    finish_line: str
    reviewer: str
    started_at: str
    planned_at: str | None
    ended_at: str | None
    owners_call: str | None
    plan_refusal: str
    """Why the last Plan handed over was refused, in the words the Boss was given. '' when none was."""
    plan_refusals: int = 0
    """How many Plans were refused in this round. At `REFUSALS_MOST` the Mission takes no more."""
    round: int = 1
    """Which Plan of the Mission this is. A Mission the Owner sent back takes a new one."""


@dataclass(frozen=True)
class MissionTask:
    position: int
    """Its number in the Plan, from 1. The Review comes last."""
    board_id: str
    title: str
    agent: str
    kind: str
    """'task' or 'review'."""
    what: str
    finish_line: str
    after: tuple[int, ...]
    paused_for: str | None
    """Why JoyBot held it back, when it did: see `missions.PAUSES`."""
    paused_at: str | None
    copy: str = ""
    """A team's worker: the name of its copy of the Workspace's folder. '' for a planned Mission's Task."""
    copy_ended: str | None = None
    """How a worker's copy ended: 'merged' or 'thrown_away'. None while it is there."""


@dataclass(frozen=True)
class Answer:
    """What the Boss is told about the Plan it handed over."""

    ok: bool
    words: str


@dataclass(frozen=True)
class Seen:
    """A Mission as it is now: what the store keeps of it, and what the task board says of its Tasks."""

    mission: Mission
    tasks: tuple[tuple[MissionTask, TaskState | None], ...]
    """The Plan's Tasks in order, each with its state. The state is None when the board could not be read."""
    review: tuple[MissionTask, TaskState | None] | None
    board: bool
    """Whether the task board could be reached. When not, `mission.state` is the state last seen."""
    waiting_reason: str | None
    verdict: Verdict | None
    """The reviewer's verdict, once the Review has ended."""


class AlreadyPlanned(Exception):
    """The Mission is not waiting for a Plan: it has one, or it has ended."""


class NotYours(Exception):
    """The Owner cannot decide a Mission that is not theirs to decide. `state` is where it is instead."""

    def __init__(self, state: str) -> None:
        super().__init__(state)
        self.state = state


def _record_folders(db: sqlite3.Connection, folders: Mapping[str, str], at: str) -> None:
    """Keep which folder was made for which Task of the board (brief 025): a Task on the plan starts
    only in the folder recorded here for it."""
    db.executemany(
        "INSERT OR REPLACE INTO task_folders (board_id, folder, made_at) VALUES (?, ?, ?)",
        [(board_id, folder, at) for board_id, folder in folders.items()],
    )


class _NoBoard(Exception):
    """The task board made no Tasks, or not the Tasks of the Plan."""


def _mission(row: tuple) -> Mission:
    return Mission(*row)


def _task(row: tuple) -> MissionTask:
    try:
        after = tuple(number for number in json.loads(row[7]) if isinstance(number, int))
    except (TypeError, ValueError):
        after = ()
    return MissionTask(*row[:7], after, *row[8:])


def _later(moment: str, seconds: int) -> str:
    at = datetime.strptime(moment, "%Y-%m-%dT%H:%M:%SZ") + timedelta(seconds=seconds)
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def _number(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


class MissionBooks:
    def __init__(self, store: BrainStore, *, now: Callable[[], str] = utc_now) -> None:
        self._store = store
        self._now = now

    # ── a Mission ────────────────────────────────────────────────────────────

    def open(self, sentence: object, workspace_id: int, lead: str, model: object = "") -> Mission:
        """Start a Mission from what the Owner said. It is `planning` until its Boss hands over a Plan."""
        sentence = sentence.strip() if isinstance(sentence, str) else ""
        if not 0 < len(sentence) <= SENTENCE_MAX:
            raise ValueError("A Mission is stated in 1 to 2,000 characters.")
        if not isinstance(model, str) or len(model.strip()) > MODEL_MAX or "\n" in model.strip() or "\r" in model:
            raise ValueError(f"A model is named in one line of at most {MODEL_MAX} characters.")
        lead = lead.strip() if isinstance(lead, str) else ""
        if not lead:
            raise ValueError("A Mission needs a Boss.")

        def work(db: sqlite3.Connection) -> int:
            if db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone() is None:
                raise LookupError(f"There is no Workspace {workspace_id}.")
            return db.execute(
                "INSERT INTO missions (sentence, workspace_id, lead, model, state, started_at)"
                " VALUES (?, ?, ?, ?, 'planning', ?)",
                (sentence, workspace_id, lead, model.strip(), self._now()),
            ).lastrowid

        return self._existing(self._store.write(work))

    def get(self, mission_id: int) -> Mission | None:
        rows = self._store.read(f"SELECT {_MISSION} FROM missions WHERE id = ?", (mission_id,))
        return _mission(rows[0]) if rows else None

    def _existing(self, mission_id: int) -> Mission:
        mission = self.get(mission_id)
        if mission is None:
            raise LookupError(f"There is no Mission {mission_id}.")
        return mission

    def list(self, limit: int = 50, *, finished_since: str | None = None) -> list[Mission]:
        """The Missions that are not finished, newest first, whatever day they started on; then,
        with `finished_since`, the ones that finished since that moment, newest first."""
        found = self._store.read(
            f"SELECT {_MISSION} FROM missions WHERE ended_at IS NULL ORDER BY id DESC LIMIT ?", (limit,)
        )
        if finished_since is not None and len(found) < limit:
            found += self._store.read(
                f"SELECT {_MISSION} FROM missions WHERE ended_at >= ? ORDER BY ended_at DESC, id DESC LIMIT ?",
                (finished_since, limit - len(found)),
            )
        return [_mission(row) for row in found]

    def tasks(self, mission_id: int) -> list[MissionTask]:
        """The Tasks of the Mission's Plan in order, the Review last: of the Plan it has now.
        [] while it has no Plan."""
        rows = self._store.read(
            f"SELECT {_TASK} FROM mission_tasks WHERE mission_id = ?"
            " AND round = (SELECT round FROM missions WHERE id = ?) ORDER BY position",
            (mission_id, mission_id),
        )
        return [_task(row) for row in rows]

    def history(self, mission_id: int) -> list[tuple[int, list[MissionTask]]]:
        """The Tasks of each earlier Plan of a Mission that was sent back, oldest round first."""
        rows = self._store.read(
            f"SELECT round, {_TASK} FROM mission_tasks WHERE mission_id = ?"
            " AND round < (SELECT round FROM missions WHERE id = ?) ORDER BY round, position",
            (mission_id, mission_id),
        )
        rounds: dict[int, list[MissionTask]] = {}
        for number, *row in rows:
            rounds.setdefault(number, []).append(_task(tuple(row)))
        return list(rounds.items())

    def mission_of(self, board_id: str) -> Mission | None:
        """The Mission that Task of the task board belongs to, if it is a Mission's."""
        if not board_id:
            return None
        rows = self._store.read(
            f"SELECT {_MISSION} FROM missions WHERE id = (SELECT mission_id FROM mission_tasks WHERE board_id = ?)",
            (board_id,),
        )
        return _mission(rows[0]) if rows else None

    def task_folder(self, board_id: str) -> str | None:
        """The folder Joyfillia made for that Task of the board (brief 025), or None when it made none:
        a Task made before, by hand, or a team's worker, whose copy is kept with its Mission."""
        rows = self._store.read("SELECT folder FROM task_folders WHERE board_id = ?", (board_id,))
        return rows[0][0] if rows else None

    # ── its state ────────────────────────────────────────────────────────────

    def set_state(self, mission_id: int, state: str) -> Mission:
        """Keep the state the Mission was last seen in. A finished Mission keeps its state and its
        end: nothing read from the board later brings it back."""
        if state not in missions.STATES:
            raise ValueError("That is not a state a Mission can be in.")

        def work(db: sqlite3.Connection) -> None:
            found = db.execute("SELECT ended_at FROM missions WHERE id = ?", (mission_id,)).fetchone()
            if found is None:
                raise LookupError(f"There is no Mission {mission_id}.")
            if found[0] is None:
                ended = self._now() if missions.finished(state) else None
                db.execute("UPDATE missions SET state = ?, ended_at = ? WHERE id = ?", (state, ended, mission_id))

        self._store.write(work)
        return self._existing(mission_id)

    def owners_call(self, mission_id: int, call: str) -> Mission:
        """The Owner's final word on a Mission whose Review has ended: 'accepted' or 'sent_back'."""
        if call not in missions.OWNERS_CALLS:
            raise ValueError("The Owner accepts a Mission or sends it back.")

        def work(db: sqlite3.Connection) -> None:
            found = db.execute("SELECT state FROM missions WHERE id = ?", (mission_id,)).fetchone()
            if found is None:
                raise LookupError(f"There is no Mission {mission_id}.")
            if found[0] != "for_owner":
                raise NotYours(found[0])
            ended = self._now() if missions.finished(call) else None
            db.execute(
                "UPDATE missions SET state = ?, owners_call = ?, ended_at = ? WHERE id = ?",
                (call, call, ended, mission_id),
            )
            if call == "sent_back":
                # The Boss plans again, and that Plan gets tries of its own.
                db.execute("UPDATE missions SET plan_refusals = 0, plan_refusal = '' WHERE id = ?", (mission_id,))

        self._store.write(work)
        return self._existing(mission_id)

    # ── its Plan ─────────────────────────────────────────────────────────────

    def accept_plan(self, mission_id: int, plan: Plan, board_ids: list[str], *, lead_session: str = "") -> Mission:
        """Keep the Plan with the Tasks the board made for it, and set the Mission to work.
        `board_ids` are the Plan's Tasks in order, then the Review. All of it is kept, or none."""
        self._store.write(lambda db: self._keep_plan(db, mission_id, plan, board_ids, lead_session))
        return self._existing(mission_id)

    def _must_be_planning(self, db: sqlite3.Connection, mission_id: int) -> int:
        """The round a Plan handed over now would be: the Mission must be waiting for one. A Mission
        that was sent back waits for its next."""
        found = db.execute("SELECT state, round FROM missions WHERE id = ?", (mission_id,)).fetchone()
        if found is None:
            raise LookupError(f"There is no Mission {mission_id}.")
        if found[0] not in PLANNABLE:
            raise AlreadyPlanned(found[0])
        return found[1] + 1 if found[0] == "sent_back" else found[1]

    def _keep_plan(
        self, db: sqlite3.Connection, mission_id: int, plan: Plan, board_ids: list[str], lead_session: str
    ) -> None:
        this_round = self._must_be_planning(db, mission_id)
        ids = _board_ids(board_ids, plan)
        if ids is None:
            raise ValueError("The task board did not make one Task for each Task of the Plan and one for the Review.")
        rows = [
            (number, ids[number - 1], task.title, task.agent, "task", task.what, task.finish_line, list(task.after))
            for number, task in enumerate(plan.tasks, start=1)
        ]
        everything = list(range(1, len(plan.tasks) + 1))
        rows.append((len(ids), ids[-1], REVIEW_TITLE, plan.reviewer, "review", "", plan.finish_line, everything))
        for position, board_id, title, agent, kind, what, finish_line, after in rows:
            db.execute(
                "INSERT INTO mission_tasks (mission_id, round, position, board_id, title, agent, kind, what,"
                " finish_line, after) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (mission_id, this_round, position, board_id, title, agent, kind, what, finish_line, json.dumps(after)),
            )
        db.execute(
            "UPDATE missions SET state = 'working', round = ?, owners_call = NULL, finish_line = ?, reviewer = ?,"
            " planned_at = ?, plan_refusal = '',"
            " lead_session = CASE WHEN ? != '' THEN ? ELSE lead_session END WHERE id = ?",
            (this_round, plan.finish_line, plan.reviewer, self._now(), lead_session, lead_session, mission_id),
        )

    def note_refusal(self, mission_id: int, reason: str, *, lead_session: str = "") -> int:
        """Keep why the Plan was refused, for the Mission's page, and the conversation the Boss plans
        in. How many Plans of the Mission have been refused by now."""

        def work(db: sqlite3.Connection) -> int:
            db.execute(
                "UPDATE missions SET plan_refusal = ?, plan_refusals = plan_refusals + 1,"
                " lead_session = CASE WHEN ? != '' THEN ? ELSE lead_session END"
                " WHERE id = ? AND state IN ('planning', 'sent_back')",
                (reason, lead_session, lead_session, mission_id),
            )
            found = db.execute("SELECT plan_refusals FROM missions WHERE id = ?", (mission_id,)).fetchone()
            return found[0] if found else 0

        return self._store.write(work)

    def hand_over(
        self, mission_id: object, raw: object, *, agent: str, session: str = "", board: object,
        names: Mapping[str, str] | None = None,
    ) -> Answer:
        """The Boss `agent` hands over `raw` as the Plan of that Mission, from the conversation `session`.
        `names` are the names the Owner gave the Agents, by id: the Boss may name an Agent by either.

        The Plan is checked, the board makes its Tasks, and the Mission is set to work: all of it or
        none of it. `board` is whatever touches the task board (`create`, `stop`, and `take_back` for the
        folders it made), or None when it cannot be loaded. Two hand-overs at the same moment make one
        set of Tasks: the store lets one writer through at a time, and the Tasks are made while it is held.
        """
        number = _number(mission_id)
        mission = None if number is None else self.get(number)
        if mission is None:
            return Answer(False, WHICH if number is None else f"There is no Mission {number}.")
        if agent != mission.lead:
            return Answer(False, f"Only the Boss of Mission {mission.id} hands over its Plan. You are not its Boss.")
        if mission.state == "stopped":
            return Answer(False, f"Mission {mission.id} was stopped by the Owner. It takes no Plan.")
        if mission.state not in PLANNABLE:
            return Answer(True, ALREADY)
        if mission.plan_refusals >= REFUSALS_MOST:
            return Answer(False, no_more(mission.id))
        workspace = next((w for w in self._store.workspaces() if w.id == mission.workspace_id), None)
        if workspace is None:
            return Answer(False, f"The Workspace of Mission {mission.id} is gone, so it cannot be planned. Tell the Owner.")
        # A Member whose Agent is gone is nobody to give a Task: Hermes would never start it.
        members = set(workspace.member_ids) if names is None else set(workspace.member_ids) & set(names)
        try:
            plan = missions.checked_plan(
                raw, members=members, lead=mission.lead, workspace=workspace.name, names=names
            )
        except PlanRefused as refused:
            refused_so_far = self.note_refusal(mission.id, refused.reason, lead_session=session)
            return Answer(False, refused.reason + (LAST_TRY if refused_so_far >= REFUSALS_MOST else ""))
        if board is None:
            return Answer(False, NO_BOARD)

        # A new Plan after Send back builds on what the round before it handed over.
        earlier = [task.board_id for task in self.tasks(mission.id)] if mission.state == "sent_back" else []
        earlier_folders = [folder for folder in map(self.task_folder, earlier) if folder]
        made: list[str] = []
        folders: dict[str, str] = {}

        def work(db: sqlite3.Connection) -> None:
            self._must_be_planning(db, mission.id)
            ids = board.create(
                plan, mission_id=mission.id, lead=mission.lead, lead_session=session, model=mission.model,
                earlier=earlier, earlier_folders=earlier_folders,
            )
            if isinstance(ids, (list, tuple)):
                made.extend(i for i in ids if isinstance(i, str) and i)
            folders.update(getattr(ids, "folders", None) or {})
            if _board_ids(ids, plan) is None:
                raise _NoBoard
            self._keep_plan(db, mission.id, plan, ids, session)
            # With the Plan, in the same write: the folder made for each Task. Not recorded, not kept.
            _record_folders(db, folders, self._now())

        try:
            self._store.write(work)
        except AlreadyPlanned:
            return Answer(True, ALREADY)
        except NoTaskFolder as not_made:
            return Answer(False, str(not_made) + TELL_THE_OWNER)
        except Exception:
            # A Plan that could not be kept must leave no Task behind that would run and be paid for.
            if made:
                try:
                    board.stop(made)
                except Exception:
                    pass  # the board went away in between: nothing more can be done from here
            if folders:
                board.take_back(list(folders.values()))
            return Answer(False, NO_BOARD)
        return Answer(True, ACCEPTED)

    # ── a team (brief 016) ───────────────────────────────────────────────────

    def open_team(
        self, sentence: object, workspace_id: int, lead: str, lead_session: str, *, budget: float | None = None
    ) -> Mission:
        """A team, started by the Owner's press in a Session: the Session's Agent is its Boss. A team
        has no Plan of a Boss and no Review; it is `planning` until its workers are kept (`keep_team`).
        With `budget`, an amount already checked, the team has its own Budget from the start."""
        if not isinstance(lead_session, str) or not lead_session.strip():
            raise ValueError("A team is started from a Session.")
        mission = self.open(sentence, workspace_id, lead)

        def work(db: sqlite3.Connection) -> None:
            db.execute("UPDATE missions SET lead_session = ? WHERE id = ?", (lead_session.strip(), mission.id))
            if budget is not None:
                db.execute("UPDATE missions SET has_budget = 1 WHERE id = ?", (mission.id,))
                db.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                    (budget_key(mission.id), budget_rules.store_value(budget)),
                )

        self._store.write(work)
        return self._existing(mission.id)

    def keep_team(self, mission_id: int, workers: Sequence[tuple[str, str, str, str]]) -> Mission:
        """Keep a team's workers in order, each as (board id, its job, its Agent, its copy), and set
        the team to work. All of them are kept, or none."""

        def work(db: sqlite3.Connection) -> None:
            found = db.execute("SELECT state, round FROM missions WHERE id = ?", (mission_id,)).fetchone()
            if found is None:
                raise LookupError(f"There is no Mission {mission_id}.")
            if found[0] != "planning":
                raise AlreadyPlanned(found[0])
            for position, (board_id, job, agent, copy) in enumerate(workers, start=1):
                db.execute(
                    "INSERT INTO mission_tasks (mission_id, round, position, board_id, title, agent, kind, what, copy)"
                    " VALUES (?, ?, ?, ?, ?, ?, 'task', ?, ?)",
                    (mission_id, found[1], position, board_id, job, agent, job, copy),
                )
            db.execute("UPDATE missions SET state = 'working', planned_at = ? WHERE id = ?", (self._now(), mission_id))

        self._store.write(work)
        return self._existing(mission_id)

    def is_team(self, mission_id: int) -> bool:
        """Whether the Mission is a team: its Tasks are workers, each in its own copy."""
        return bool(self._store.read("SELECT 1 FROM mission_tasks WHERE mission_id = ? AND copy != '' LIMIT 1", (mission_id,)))

    def end_copy(self, mission_id: int, position: int, how: str) -> Mission:
        """A worker's copy ended, `merged` or `thrown_away`. When every worker's copy has ended, the
        team is finished: accepted when any work was merged, else stopped."""
        if how not in COPY_ENDS:
            raise ValueError("A worker's copy ends merged or thrown away.")

        def work(db: sqlite3.Connection) -> None:
            db.execute(
                "UPDATE mission_tasks SET copy_ended = ? WHERE mission_id = ? AND position = ? AND copy != ''"
                " AND copy_ended IS NULL AND round = (SELECT round FROM missions WHERE id = ?)",
                (how, mission_id, position, mission_id),
            )
            ends = [row[0] for row in db.execute(
                "SELECT copy_ended FROM mission_tasks WHERE mission_id = ? AND copy != ''", (mission_id,)
            )]
            if ends and None not in ends:
                state = "accepted" if "merged" in ends else "stopped"
                db.execute(
                    "UPDATE missions SET state = ?, owners_call = CASE WHEN ? = 'accepted' THEN 'accepted' END,"
                    " ended_at = ? WHERE id = ? AND ended_at IS NULL",
                    (state, state, self._now(), mission_id),
                )

        self._store.write(work)
        return self._existing(mission_id)

    # ── as it is now ─────────────────────────────────────────────────────────

    def look(self, mission_id: int, board: object, *, may_run: Callable[[str], bool] | None = None) -> Seen | None:
        """The Mission as it is now, read from the store and the task board, with the state it is
        in kept for the next reader. None when there is no such Mission.

        Nothing about a Mission is held in memory, so this is right after any restart of the app or
        the engine. `board` is whatever touches the task board (`states`, `stop`, `release`), or
        None. With `may_run` (whether that Agent's Budget is no longer reached), a Task that was
        held back for a Budget is set going again once it may run; a Task that failed for any
        other reason is left as it is.

        As seen on the real app (check K, 17 November 2026): Hermes tries a Task whose turn
        JoyBot refused three times, a minute apart, and then parks it; a parked Task starts
        again when it is unblocked.
        """
        mission = self.get(mission_id)
        if mission is None:
            return None
        kept = self.tasks(mission_id)
        ids = [task.board_id for task in kept]
        states = _states(board, ids)
        as_it_is: frozenset[str] = frozenset()
        if states is not None and may_run is not None and not missions.finished(mission.state) and not self._held(mission_id):
            released, as_it_is = self._release(board, kept, states, may_run)
            if released:
                kept, states = self.tasks(mission_id), _states(board, ids)
        if states is not None and mission.state == "stopped" and _still_on_the_board(states):
            # Stopped while the board could not be reached: its Tasks are taken off now.
            _quietly(lambda: board.stop(ids, mission_id=mission_id))
            states = _states(board, ids)
        if states is None:
            return _seen(mission, kept, None)
        seen = {
            task.board_id: states[task.board_id]
            if task.board_id in as_it_is
            else missions.paused(states[task.board_id], task.paused_for)
            for task in kept
        }
        if kept and not missions.finished(mission.state):
            plan, review = _split([seen[task.board_id] for task in kept], kept)
            state = missions.state_of(
                plan, review, stopped=False, owners_call=mission.owners_call
            )
            if state != mission.state:
                mission = self.set_state(mission_id, state)
        return _seen(mission, kept, seen)

    def look_back(self, mission_id: int, board: object) -> list[tuple[int, Seen]]:
        """Each earlier round of a Mission that was sent back, oldest first, as its Tasks ended:
        what they handed over and what the reviewer said. Their states are None when the board
        cannot be read."""
        mission = self.get(mission_id)
        if mission is None:
            return []
        rounds = []
        for number, kept in self.history(mission_id):
            states = _states(board, [task.board_id for task in kept])
            rounds.append((number, _seen(mission, kept, states)))
        return rounds

    def _release(
        self, board: object, kept: list[MissionTask], states: dict[str, TaskState], may_run: Callable[[str], bool]
    ) -> tuple[bool, frozenset[str]]:
        """Set going the Tasks held back for a Budget whose Agent may run again.

        Answers whether any Task was set going, and which Tasks are to be read as they are in this
        look though their note stays.

        Only a Task that Hermes has parked is set going here, and only then is its note taken
        away. A Task that is not parked yet may still be on a try that was refused: Hermes closes
        that try up to a minute later and may park the Task then. Its note is what tells that
        parking from a failure, so it stays, and the look after the parking sets the Task going.
        When a turn of the Task is let through, the guard takes the note away (`_note_held_back`).
        Taking it away here lost the Task for good: Mission 4, 17 November 2026.
        """
        released = False
        as_it_is: set[str] = set()
        for task in kept:
            state = states.get(task.board_id)
            if task.paused_for != "budget" or state is None or state.status in ("done", "stopped"):
                continue
            try:
                if not may_run(task.agent):
                    continue
            except Exception:
                continue  # a Budget that cannot be judged releases nothing
            if state.status != "failed":
                as_it_is.add(task.board_id)  # not parked: nothing to set going, and the note stays
                continue
            if not _quietly(lambda task=task: board.release([task.board_id])):
                continue  # still parked: the note stays, and the next look tries again
            released = self.clear_pause(task.board_id) or released
        return released, frozenset(as_it_is)

    def stop(self, mission_id: int, board: object) -> Seen | None:
        """The Owner stops the Mission: it is stopped in the store first, so no Task of it is let
        through from then on, and its Tasks are then taken off the board. A Mission that has
        ended is left as it ended. None when there is no such Mission."""
        mission = self.get(mission_id)
        if mission is None:
            return None
        if not missions.finished(mission.state):
            self.set_state(mission_id, "stopped")
            ids = [task.board_id for task in self.tasks(mission_id)]
            if board is not None:
                # By its label too: a Mission may have Tasks on the board that are in no Plan.
                _quietly(lambda: board.stop(ids, mission_id=mission_id))
        return self.look(mission_id, board)

    # ── a Task held back ─────────────────────────────────────────────────────

    def note_pause(self, board_id: str, reason: str) -> bool:
        """Note that JoyBot held that Task back, and why. False when it is no Mission's Task."""
        if reason not in missions.PAUSES:
            raise ValueError("A Task is held back for a Budget, or because approvals are off.")
        at = self._now()
        return self._store.write(
            lambda db: db.execute(
                "UPDATE mission_tasks SET paused_for = ?, paused_at = ? WHERE board_id = ?", (reason, at, board_id)
            ).rowcount > 0
        )

    def clear_pause(self, board_id: str) -> bool:
        """Take the note away: the Task may run again. False when there was none."""
        return self._store.write(
            lambda db: db.execute(
                "UPDATE mission_tasks SET paused_for = NULL, paused_at = NULL WHERE board_id = ? AND paused_for IS NOT NULL",
                (board_id,),
            ).rowcount > 0
        )

    # ── a team's own Budget (brief 027) ──────────────────────────────────────

    def budget(self, mission_id: int) -> float | None:
        """The Mission's own Budget, or None when it has none: a Mission made before, with no mark and
        no amount kept. A Mission marked as having one whose amount is garbled or gone, or an amount
        kept that is garbled, raises `LookupError`: it is never read as looser, and its workers wait.
        A store that cannot be read raises too."""
        rows = self._store.read("SELECT value FROM settings WHERE key = ?", (budget_key(mission_id),))
        marked = self._store.read("SELECT has_budget FROM missions WHERE id = ?", (mission_id,))
        if not rows:
            if marked and marked[0][0]:
                raise LookupError(f"Mission {mission_id}'s Budget is gone.")
            return None
        try:
            amount = budget_rules.checked_amount(rows[0][0])
        except ValueError:
            amount = None
        if amount is None:
            raise LookupError(f"Mission {mission_id}'s Budget cannot be read.")
        return amount

    def set_budget(self, mission_id: int, amount: object) -> float:
        """The Owner changes a team's Budget. An amount, never "no limit": a team always has one."""
        checked = budget_rules.checked_amount(amount)
        if checked is None:
            raise ValueError("A Mission's Budget is an amount in dollars from $0.01 to $10,000.")
        self._existing(mission_id)

        def work(db: sqlite3.Connection) -> None:
            db.execute("UPDATE missions SET has_budget = 1 WHERE id = ?", (mission_id,))
            db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                (budget_key(mission_id), budget_rules.store_value(checked)),
            )

        self._store.write(work)
        return checked

    def budget_spent(self, mission_id: int) -> tuple[float, int]:
        """What counts against the Mission's Budget: the dollars of the priced calls made inside its
        workers' own Tasks, in every round, and how many calls count as a run on the plan. Those are
        the plan's runs (as the day's limit of runs counts them, `Books.plan_runs`), every call with no
        known price, every call of a free model, and every call on another provider's plan: a team on a free
        model must stop somewhere too, and a call with no price is never $0 here.
        The plan's own helper calls are inside its runs, so they are not counted again. The Boss's own
        Session is not in it: that is the Owner's conversation, under the other Budgets."""
        ids = [row[0] for row in self._store.read("SELECT board_id FROM mission_tasks WHERE mission_id = ?", (mission_id,))]
        if not ids:
            return 0.0, 0
        inside = f"task IN ({', '.join('?' * len(ids))})"
        dollars = self._store.read(f"SELECT sum(cost_usd) FROM spend WHERE {inside} AND cost_usd IS NOT NULL", tuple(ids))
        runs = self._store.read(
            f"SELECT count(*) FROM spend WHERE {inside} AND (cost_usd IS NULL OR cost_usd = 0)"
            " AND NOT (billing = 'on_plan' AND provider = ? AND kind != 'turn')",
            (*ids, PLAN_PROVIDER),
        )
        return float(dollars[0][0] or 0.0), int(runs[0][0] or 0)

    def budget_reached(self, mission_id: int) -> budget_rules.Reached | None:
        """The Mission's own Budget, when it is used up. None when it is not, or the Mission has none."""
        limit = self.budget(mission_id)
        if limit is None:
            return None
        return budget_rules.mission_reached(limit, *self.budget_spent(mission_id))

    def _held(self, mission_id: int) -> bool:
        """Whether the Mission's own Budget holds its workers. One that cannot be read holds them."""
        try:
            return self.budget_reached(mission_id) is not None
        except Exception:
            return True

    # ── what it cost ─────────────────────────────────────────────────────────

    def cost(self, mission_id: int) -> Spent:
        """What the Mission cost so far: every model call made inside one of its Tasks, and the
        Boss's calls in its own conversation from the moment the Mission started until its Plan was
        accepted. What the Boss says about the Mission later cannot be told from its other talk."""
        mission = self._existing(mission_id)
        # Every round's Tasks: a Mission that was sent back cost what all its Plans cost.
        board_ids = [row[0] for row in self._store.read("SELECT board_id FROM mission_tasks WHERE mission_id = ?", (mission_id,))]
        parts: list[str] = []
        values: list[object] = []
        if board_ids:
            parts.append(f"task IN ({', '.join('?' * len(board_ids))})")
            values += board_ids
        if mission.lead_session:
            until = _later(mission.planned_at, _CLOSING_WORDS_S) if mission.planned_at else "9999"
            parts.append("(task = '' AND session_id = ? AND agent = ? AND at >= ? AND at <= ?)")
            values += [mission.lead_session, mission.lead, mission.started_at, until]
        if not parts:
            return Spent(company=0.0, by_agent={}, unpriced_calls=0, unpriced_models=())
        return Books(self._store).spent_where(" OR ".join(parts), values)


def _board_ids(ids: object, plan: Plan) -> list[str] | None:
    """`ids` when they are one Task of the board for each Task of the Plan, then one for the Review."""
    if not isinstance(ids, (list, tuple)) or len(ids) != len(plan.tasks) + 1:
        return None
    if not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids):
        return None
    return list(ids)


def _quietly(work: Callable[[], object]) -> object:
    """What `work` answers, or None when it breaks: the board is Hermes's, and may have moved."""
    try:
        return work()
    except Exception:
        return None


def _states(board: object, ids: list[str]) -> dict[str, TaskState] | None:
    """What the board says of those Tasks, or None when it cannot be reached or did not answer for all of them."""
    if board is None:
        return None
    states = _quietly(lambda: board.states(ids))
    if not isinstance(states, dict) or any(task_id not in states for task_id in ids):
        return None
    return states


def _still_on_the_board(states: dict[str, TaskState]) -> bool:
    return any(state.status not in ("done", "stopped") and state.failed_reason != "missing" for state in states.values())


def _split(states: list[TaskState | None], kept: list[MissionTask]) -> tuple[list, TaskState | None]:
    """The states of the Plan's Tasks, and the Review's."""
    plan = [state for state, task in zip(states, kept, strict=True) if task.kind == "task"]
    review = next((state for state, task in zip(states, kept, strict=True) if task.kind == "review"), None)
    return plan, review


def _seen(mission: Mission, kept: list[MissionTask], states: dict[str, TaskState] | None) -> Seen:
    pairs = [(task, None if states is None else states[task.board_id]) for task in kept]
    tasks = tuple(pair for pair in pairs if pair[0].kind == "task")
    review = next((pair for pair in pairs if pair[0].kind == "review"), None)
    known = [state for _, state in tasks if state is not None]
    review_state = review[1] if review else None
    ended = review_state is not None and review_state.status == "done"
    return Seen(
        mission=mission,
        tasks=tasks,
        review=review,
        board=states is not None,
        waiting_reason=None if missions.finished(mission.state) else missions.waiting_reason(known, review_state),
        verdict=missions.verdict(review_state.summary or review_state.result, review_state.metadata) if ended else None,
    )
