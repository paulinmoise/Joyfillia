"""A Loop's rules (stage 5, phase 6).

A Loop is one of the engine's scheduled jobs plus Joyfillia's row: its Agent, its Budget per run, and
where its result goes (quietly, in For your info, or a Session). The engine schedules and runs it; it
is made, changed, paused and run through the engine's own routes (`dashboard/loops_api.py`). This file
owns what Joyfillia adds:

- **What a job may hold** (`job_problem`): a sentence and its settings only, `JOB_FIELDS`, with the
  result kept on this computer. Every other field of the engine's job (a script, a monitor, toolsets,
  a folder, a provider or its address, skills, a delivery elsewhere, and any field added later) is
  refused, from an Agent or from Joyfillia's door. A value that cannot be read is refused too.
- **An Agent's `cronjob_manage`** (`check`): making or changing a job raises a card that shows every
  field; where nobody can answer it is refused in this file's words.
- **The Budget per run** (`check`): every call of a Loop's run is refused once the run has spent its
  Budget (`budget.loop_reached`), with one For your info note. A run of a job with no Loop's row runs
  under the default Budget. A run that cannot be counted does not run on.
- **What a run nobody watches leaves for the Owner** (`note_refused`, `after_run`): an action the
  guard refused there, and a quiet Loop's "is ready", as For your info notes (`inbox.py`).

Which run a call belongs to is the engine's: it binds the scheduled run's identity for plugins
(`cron/execution_identity.py`, `ctx.current_cron_execution()`), and it follows the run onto its tool
threads. A delegated child of a run reads none; it is still a run nobody watches of the engine's cron
(`tools.approval._unattended_contexts`), so it is counted by its own conversation under the default
Budget. Both are read in `current_run`; a test fails the day either name disappears.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, tzinfo
from itertools import pairwise
from pathlib import Path
from typing import Any

from . import budget as budget_rules
from . import outside as sends
from .actions import Ask, Call, Refuse, Verdict
from .inbox import Inbox
from .plan import PROVIDER as PLAN_PROVIDER
from .plugin_door import shows_as_is, visible
from .store import STORE_FILE, BrainStore, utc_now

# ── what a job may hold ──────────────────────────────────────────────────────

JOB_FIELDS = (
    "name", "prompt", "schedule", "schedule_display", "timezone", "model", "reasoning_effort", "catch_up",
    "grace_minutes", "deliver",
)
"""The fields of the engine's job a Loop may set (design, choice 27), in the order a card shows them.
`deliver` only as `LOCAL`. Everything else the engine's job can hold is refused."""
LOCAL = "local"
"""The one delivery a Loop's job may have: the result is kept on this computer."""
_TEXT_FIELDS = frozenset({"name", "prompt", "schedule", "schedule_display", "timezone", "model", "reasoning_effort"})
MOST_TEXT = 3000
"""Longest a field may be. The card must still show the whole Loop (`outside.fits_on_card`), or it is refused."""
_GRACE = re.compile(r"\d{1,5}")

ONLY_A_SENTENCE = (
    "JoyBot: a Loop is a sentence and its settings only. It may set {allowed}, with deliver \"local\". "
    "It sets {refused}, which a Loop may not hold: Joyfillia does not run scripts, monitors, other toolsets, "
    "folders, providers or deliveries elsewhere on a schedule. Leave {them} out and try again."
)
KEPT_HERE = (
    "JoyBot: a Loop keeps its result on this computer. Set deliver to \"local\" and try again; the Owner sees "
    "the result in Joyfillia."
)
UNREADABLE_JOB = (
    "JoyBot: Joyfillia could not read the field {field} of this Loop, so it was not made or changed. Give it as "
    "plain text (catch_up as true or false, grace_minutes as a whole number), at most {most} characters, "
    "with no hidden characters, and on one line (only the prompt may have more than one)."
)
REPEAT_ONCE = (
    " For a Loop that runs once, leave repeat out and give a one-time schedule instead, such as \"in 30m\" or a "
    "date and time like \"2026-12-01T09:00\"."
)


def _seen_whole(field: str, value: str) -> bool:
    """Whether the Owner sees every character of a field as it is: nothing of `plugin_door`'s one list of what the
    eye cannot see (format, private, unassigned and surrogate characters, line and paragraph separators, tag
    characters, variation selectors, fillers, controls, a combining mark on nothing). Only the prompt may hold new
    lines."""
    return all(shows_as_is(line) for line in value.split("\n")) if field == "prompt" else shows_as_is(value)


def _refused_fields(fields: Mapping[str, Any]) -> list[str]:
    return sorted(str(key) for key, value in fields.items() if key not in JOB_FIELDS and value is not None)


def job_problem(fields: Mapping[str, Any], *, controls: frozenset[str] = frozenset()) -> str | None:
    """The words that refuse a job holding more than a Loop may, or None when it holds only `JOB_FIELDS`.
    `controls` are the words of the call that are not the job's (an Agent's `action` and `job_id`). A field
    given as None is not given. What cannot be read is refused, never let through."""
    if not isinstance(fields, Mapping):
        return UNREADABLE_JOB.format(field="(all of them)", most=MOST_TEXT)
    given = {key: value for key, value in fields.items() if key not in controls}
    refused = _refused_fields(given)
    if refused:
        allowed = ", ".join(field for field in JOB_FIELDS if field != "deliver")
        words = ONLY_A_SENTENCE.format(
            allowed=allowed, refused=", ".join(_shown(name) for name in refused),
            them="it" if len(refused) == 1 else "them",
        )
        return words + REPEAT_ONCE if "repeat" in refused else words
    for field in JOB_FIELDS:
        value = given.get(field)
        if value is None:
            continue
        if field == "deliver":
            if not isinstance(value, str):
                return UNREADABLE_JOB.format(field=field, most=MOST_TEXT)
            if value != LOCAL:  # exactly: another spelling is the engine's to read, and may not mean here
                return KEPT_HERE
        elif field == "catch_up":
            if not isinstance(value, bool):
                return UNREADABLE_JOB.format(field=field, most=MOST_TEXT)
        elif field == "grace_minutes":
            if isinstance(value, bool) or not (
                (isinstance(value, int) and 0 <= value <= 99999) or (isinstance(value, str) and _GRACE.fullmatch(value.strip()))
            ):
                return UNREADABLE_JOB.format(field=field, most=MOST_TEXT)
        elif field in _TEXT_FIELDS:
            if not isinstance(value, str) or len(value) > MOST_TEXT or not _seen_whole(field, value):
                return UNREADABLE_JOB.format(field=field, most=MOST_TEXT)
    return None


def _shown(name: str) -> str:
    """A field's name as the Agent is told it: printable and short."""
    clean = visible(name)
    return clean if len(clean) <= 40 else clean[:39] + "…"


# ── an Agent's cronjob_manage ────────────────────────────────────────────────

TOOL = "cronjob_manage"
_CONTROLS = frozenset({"action", "job_id"})
_JUDGED = {"create": "Make a Loop that runs on its own", "update": "Change a Loop"}
_ASKED = {"resume": "Start a paused Loop again", "remove": "Remove a Loop", "run": "Run a Loop now"}
_PASSED = frozenset({"list", "pause", "cancel"})
"""What only reads or stops: no card."""
UNKNOWN_ACTION = (
    "JoyBot: Joyfillia does not know this action of cronjob_manage, so it did not run. Use create, list, update, "
    "pause, resume, remove, run or cancel."
)
NOBODY_TO_ASK = (
    "JoyBot: no Loop is made, changed, started or removed from a schedule, a Task, or while approvals are "
    "switched off, because nobody is there to approve it. Do not try another way. Say what Loop you wanted and "
    "why, so the Owner can decide."
)
CARD_TOO_LONG = (
    "JoyBot: this Loop does not fit whole on the Owner's card, so it cannot be approved here and was not made or "
    "changed. Make its prompt shorter and try again, or ask the Owner to make it from the Loops screen, where every "
    "field is shown."
)
_JOB_REF = re.compile(r"[A-Za-z0-9._:-]{1,128}")


def _card_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _loop_card(action: str, args: Mapping[str, Any]) -> Ask | Refuse:
    """The card for an Agent's making, changing, starting, removing or running a Loop: every field it sets,
    each on its own line, the prompt last, its later lines set in so none can pass for another field. A card
    that would not show whole is refused: the Owner says yes only to what he read (`outside.fits_on_card`)."""
    from . import guard

    headline = _JUDGED.get(action) or _ASKED[action]
    job_id = args.get("job_id")
    if job_id is not None and not (isinstance(job_id, str) and _JOB_REF.fullmatch(job_id)):
        return Refuse(UNREADABLE_JOB.format(field="job_id", most=128))
    lines = [headline]
    if job_id is not None:
        lines.append(f"job: {job_id}")
    shown = [field for field in JOB_FIELDS if field != "prompt"] + ["prompt"]
    for field in shown:
        value = args.get(field)
        if value is not None:
            lines.append(f"{field}: {_card_value(value)}".replace("\n", "\n  "))
    body = "\n".join(lines)
    if not sends.fits_on_card(body, guard._redactor()):
        return Refuse(CARD_TOO_LONG)
    name = args.get("name")
    called = name if isinstance(name, str) and name.strip() else job_id if isinstance(job_id, str) else "new"
    return Ask(kind="loop", headline=headline, to=f"a Loop: {sends._one_line(str(called))[:80]}", body=body,
               command=f"{TOOL} {action}")


def _nobody_can_answer(call: Call) -> tuple[bool, bool]:
    """Whether a card raised now would have nobody to answer it (a Task, a run nobody watches, approvals off),
    and whether that is because it is a run nobody watches. The guard owns how that is known; this asks it at
    call time."""
    from . import guard

    unwatched = not call.task and guard._unattended()
    return bool(call.task) or unwatched or guard._approvals_off(), unwatched


def _agent_job(call: Call) -> Verdict:
    args = call.args if isinstance(call.args, Mapping) else None
    if args is None:
        return Refuse(UNREADABLE_JOB.format(field="(all of them)", most=MOST_TEXT))
    action = args.get("action")
    action = action.strip().lower() if isinstance(action, str) else ""
    if action in _PASSED:
        return None
    if action not in _JUDGED and action not in _ASKED:
        return Refuse(UNKNOWN_ACTION)
    if action in _JUDGED:
        problem = job_problem(args, controls=_CONTROLS)
        if problem is None and action == "create" and args.get("deliver") is None:
            problem = KEPT_HERE  # left out, the engine sends the result back where it was asked from
        if problem is not None:
            return Refuse(problem)
    elif action == "run":
        problem = job_problem({key: args.get(key) for key in args if key != "prompt"}, controls=_CONTROLS)
        prompt = args.get("prompt")
        if problem is None and prompt is not None and job_problem({"prompt": prompt}) is not None:
            problem = UNREADABLE_JOB.format(field="prompt", most=MOST_TEXT)
        if problem is not None:
            return Refuse(problem)
    else:
        extra = _refused_fields({key: value for key, value in args.items() if key not in _CONTROLS})
        if extra:
            return Refuse(job_problem({name: args[name] for name in extra}) or UNKNOWN_ACTION)
    nobody, unwatched = _nobody_can_answer(call)
    if nobody:
        if unwatched:
            note_refused(call.books, call.agent, f"{_JUDGED.get(action) or _ASKED[action]} ({TOOL})", call.session_id)
        return Refuse(NOBODY_TO_ASK)
    return _loop_card(action, args)


# ── which run a call belongs to ──────────────────────────────────────────────


@dataclass(frozen=True)
class Run:
    """One run nobody watches of a scheduled job."""

    key: str          # the engine's id of this run; for a run of an unknown job, 'session:' and its conversation
    job_id: str       # the engine's id of the job; '' when it is not known
    job_name: str     # the job's name as the engine has it; '' when not known
    known: bool       # whether the job is known (it may still have no Loop's row)
    unread: bool = False  # the engine could not be asked at all: taken as a run, to fail closed


def _engine_run() -> Any:
    """The engine's identity of the scheduled run this code runs inside, or None. The engine hides it from a
    delegated child (`current_cron_execution`), but the child runs in a copy of its run's context
    (`tools/delegate_tool_child_run.py`), so the run it was handed from is still there: a child spends that
    run's Budget and gets its refusals. That second read is of the engine's private context variable; a test
    with the real engine fails the day it moves."""
    from cron import execution_identity

    found = execution_identity.current_cron_execution()
    return found if found is not None else execution_identity._CURRENT.get()


def _engine_cron() -> bool:
    """Whether the engine counts this as one of its cron runs nobody watches."""
    from tools.approval import _unattended_contexts

    return any(getattr(context, "name", "") == "cron" for context in _unattended_contexts())


def current_run(session_id: str) -> Run | None:
    """The Loop's run this call belongs to, or None outside a scheduled run. A run whose identity cannot be
    read, but that the engine counts as cron, is a run of an unknown job under the default Budget.

    Fails closed, narrowly: only when neither of the engine's reads can be made at all (both raise, as after an
    engine update that moved them) is the call taken as a run of an unknown job (`unread`). Then an ordinary
    Session's conversation is held to the default Budget per run as if it were one, until the names are found
    again; the tests of both names fail first. One read that fails while the other says "no run" is no run."""
    run_failed = cron_failed = False
    try:
        found = _engine_run()
    except Exception:
        found, run_failed = None, True
    if found is not None:
        job_id, execution = str(getattr(found, "job_id", "") or ""), str(getattr(found, "execution_id", "") or "")
        if job_id and execution:
            return Run(key=execution, job_id=job_id, job_name=str(getattr(found, "job_name", "") or job_id), known=True)
    try:
        cron = _engine_cron()
    except Exception:
        cron, cron_failed = False, True
    session = (session_id or "").strip()
    key = f"session:{session}" if session else ""
    if run_failed and cron_failed:
        return Run(key=key, job_id="", job_name="", known=False, unread=True)
    if found is None and not cron:
        return None
    return Run(key=key, job_id="", job_name="", known=False)


# ── Joyfillia's row, and counting a run ──────────────────────────────────────

RESULTS = ("quiet", "session")
"""Where a Loop's result goes: quietly, in For your info (the default), or a Session."""
_AGENT = re.compile(r"[A-Za-z0-9._-]{1,64}")
_JOB_ID = re.compile(r"[A-Za-z0-9._:-]{1,128}")
_SESSION = re.compile(r"[A-Za-z0-9._:-]{1,200}")
RUNS_KEPT_DAYS = 30
_TIME = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True)
class Loop:
    """Joyfillia's row beside one of the engine's jobs."""

    agent: str
    job_id: str
    budget: float | None   # None: the default Budget per run
    result: str            # one of RESULTS
    session_id: str        # the Session its result goes to, when `result` is 'session'
    made_at: str


_COLUMNS = "agent, job_id, budget, result, session_id, made_at"
_NOTE_ONCE = "INSERT OR IGNORE INTO loop_run_notes (run_key, what, noted_at) VALUES (?, ?, ?)"


class Loops:
    """The Loops' rows and their runs, over one store."""

    def __init__(self, store: BrainStore, *, now: Callable[[], str] = utc_now) -> None:
        self._store = store
        self._now = now

    @staticmethod
    def check_row(*, agent: str, budget: object = None, result: str = "quiet", session_id: str = "") -> tuple[float | None, str]:
        """A row's Agent, Budget and result, checked before anything is made: the Budget to the cent, and
        the Session its result goes to ('' when it goes quietly). A row that cannot be kept is refused."""
        if not isinstance(agent, str) or not _AGENT.fullmatch(agent):
            raise ValueError("A Loop names its Agent by the Agent's id.")
        amount = budget_rules.checked_amount(budget)
        if result not in RESULTS:
            raise ValueError("A Loop's result goes quietly to For your info, or to a Session.")
        if result != "session":
            return amount, ""
        if not isinstance(session_id, str) or not _SESSION.fullmatch(session_id):
            raise ValueError("A Loop whose result goes to a Session names that Session.")
        return amount, session_id

    def keep(self, *, agent: str, job_id: str, budget: object = None, result: str = "quiet", session_id: str = "") -> Loop:
        """Keep (or replace) the row of an Agent's job."""
        if not isinstance(job_id, str) or not _JOB_ID.fullmatch(job_id):
            raise ValueError("A Loop names its job by the engine's id for it.")
        amount, session_id = self.check_row(agent=agent, budget=budget, result=result, session_id=session_id)
        at = self._now()
        self._store.write(lambda db: db.execute(
            f"INSERT OR REPLACE INTO loops ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?)",
            (agent, job_id, amount, result, session_id, at),
        ))
        return Loop(agent=agent, job_id=job_id, budget=amount, result=result, session_id=session_id, made_at=at)

    def get(self, agent: str, job_id: str) -> Loop | None:
        rows = self._store.read(f"SELECT {_COLUMNS} FROM loops WHERE agent = ? AND job_id = ?", (agent, job_id))
        return Loop(*rows[0]) if rows else None

    def all(self) -> list[Loop]:
        return [Loop(*row) for row in self._store.read(f"SELECT {_COLUMNS} FROM loops ORDER BY made_at, job_id")]

    def forget(self, agent: str, job_id: str) -> bool:
        return bool(self._store.write(
            lambda db: db.execute("DELETE FROM loops WHERE agent = ? AND job_id = ?", (agent, job_id)).rowcount
        ))

    def run_spent(self, run: Run, session_id: str) -> tuple[float, int]:
        """Keep that `session_id` is one of `run`'s conversations, then what the run spent over all of them:
        the dollars of its priced calls, and how many calls count as a run on the plan (as for a Mission:
        the plan's turns, every call with no known price or that costs nothing, every call on another plan; the plan's own
        helper calls are inside its turns)."""
        at = self._now()
        cutoff = (datetime.strptime(at, _TIME) - timedelta(days=RUNS_KEPT_DAYS)).strftime(_TIME)

        def link(db: sqlite3.Connection) -> None:
            if session_id:
                db.execute("INSERT OR IGNORE INTO loop_runs (run_key, session_id, seen_at) VALUES (?, ?, ?)",
                           (run.key, session_id, at))
            db.execute("DELETE FROM loop_runs WHERE seen_at < ?", (cutoff,))
            db.execute("DELETE FROM loop_run_notes WHERE noted_at < ?", (cutoff,))

        self._store.write(link)
        inside = "session_id IN (SELECT session_id FROM loop_runs WHERE run_key = ?) AND session_id != ''"
        dollars = self._store.read(f"SELECT sum(cost_usd) FROM spend WHERE {inside} AND cost_usd IS NOT NULL", (run.key,))
        runs = self._store.read(
            f"SELECT count(*) FROM spend WHERE {inside} AND (cost_usd IS NULL OR cost_usd = 0)"
            " AND NOT (billing = 'on_plan' AND provider = ? AND kind != 'turn')",
            (run.key, PLAN_PROVIDER),
        )
        return float(dollars[0][0] or 0.0), int(runs[0][0] or 0)

    def count(self, run_key: str, what: str) -> int:
        """Count one more `what` for the run, and say how many there are now."""
        at = self._now()

        def work(db: sqlite3.Connection) -> int:
            db.execute("INSERT OR IGNORE INTO loop_run_notes (run_key, what, noted_at, count) VALUES (?, ?, ?, 0)",
                       (run_key, what, at))
            db.execute("UPDATE loop_run_notes SET count = count + 1 WHERE run_key = ? AND what = ?", (run_key, what))
            return int(db.execute("SELECT count FROM loop_run_notes WHERE run_key = ? AND what = ?",
                                  (run_key, what)).fetchone()[0])

        return int(self._store.write(work))

    def counted(self, run_key: str, what: str) -> int:
        rows = self._store.read("SELECT count FROM loop_run_notes WHERE run_key = ? AND what = ?", (run_key, what))
        return int(rows[0][0]) if rows else 0

    def run_notes(self, run_keys: list[str]) -> dict[str, set[str]]:
        """What was noted for each of these runs, by its key; runs with nothing noted are left out."""
        found: dict[str, set[str]] = {}
        for start in range(0, len(run_keys), 500):
            chunk = run_keys[start:start + 500]
            marks = ", ".join("?" * len(chunk))
            for key, what in self._store.read(f"SELECT run_key, what FROM loop_run_notes WHERE run_key IN ({marks})", tuple(chunk)):
                found.setdefault(key, set()).add(what)
        return found

    def note_once(self, run: Run, what: str) -> bool:
        """True the first time `what` is noted for `run`, False after."""
        at = self._now()
        return bool(self._store.write(lambda db: db.execute(_NOTE_ONCE, (run.key, what, at)).rowcount))


# ── the guard's rule check ───────────────────────────────────────────────────

COULD_NOT_COUNT = (
    "JoyBot: Joyfillia could not count what this Loop's run has spent, so it stops here. Do not call any more "
    "tools. Keep what you have and end the run; the Owner is told."
)


def _named(run: Run) -> str:
    return f"“{sends._one_line(run.job_name)[:80]}”" if run.job_name else "A scheduled run"


def _run_budget(call: Call) -> Verdict:
    run = current_run(call.session_id)
    if run is None:
        return None
    if call.books is None or not run.key or not call.session_id.strip():
        return Refuse(COULD_NOT_COUNT)
    loops = Loops(call.books.store)
    dollars, runs = loops.run_spent(run, call.session_id.strip())
    row = loops.get(call.agent, run.job_id) if run.known else None
    found = budget_rules.loop_reached(row.budget if row is not None else None, dollars, runs)
    if found is None:
        return None
    if loops.note_once(run, "budget"):
        _add_note(call.books, call.agent, "refused",
                  f"{_named(run)} stopped: its Budget per run of ${found.budget:,.2f} is used up (${found.spent:,.2f} spent).")
    return Refuse(budget_rules.tool_refusal(found))


def check(call: Call) -> Verdict:
    """The guard's rule check for Loops: a run that reached its Budget is refused, and an Agent's
    `cronjob_manage` is judged. Anything that cannot be read is refused; nothing is let through unread."""
    spent = _run_budget(call)
    if spent is not None:
        return spent
    if call.tool == TOOL:
        return _agent_job(call)
    return None


# ── what a run nobody watches leaves for the Owner ───────────────────────────


def _add_note(books: Any, agent: str, kind: str, line: str) -> None:
    Inbox(books.store).add_note(kind, line, agent=agent if _AGENT.fullmatch(agent or "") else "")


MOST_REFUSED_NOTES = 3
"""Refused calls of one run noted one by one; the rest are counted, and the count is noted once when the run
answers, so a run that keeps trying cannot push the Owner's other notes out of For your info."""


def _note_key(run: Run | None, session_id: str) -> str:
    if run is not None and run.key:
        return run.key
    session = (session_id or "").strip()
    return f"session:{session}" if session else ""


def _where(run: Run | None) -> str:
    return f"in {_named(run)}" if run is not None and run.job_name else "in a run nobody watched"


def note_refused(books: Any, agent: str, what: str, session_id: str = "") -> None:
    """Keep a For your info note that `what` was refused in a run nobody watched: the first `MOST_REFUSED_NOTES`
    of a run one by one, the rest counted (`after_run` notes the count). Never raises: the refusal stands whether
    or not the note could be kept."""
    if books is None:
        return
    try:
        run = current_run(session_id)
        key = _note_key(run, session_id)
        if key and Loops(books.store).count(key, "refused") > MOST_REFUSED_NOTES:
            return
        _add_note(books, agent, "refused", f"Refused {_where(run)}: {sends._one_line(what)}")
    except Exception:
        pass


def after_run(books: Any, agent: str, hook: Mapping[str, Any]) -> None:
    """After a model call (`post_api_request`): once a quiet Loop's run answers (a call that asks for no tool),
    it leaves "<name> is ready" in For your info, once per run. The line holds the job's name only, never what
    the run wrote."""
    calls = hook.get("assistant_tool_call_count")
    if not isinstance(calls, int) or isinstance(calls, bool) or calls != 0 or books is None:
        return
    session = str(hook.get("session_id") or "")
    run = current_run(session)
    loops = Loops(books.store)
    key = _note_key(run, session)
    more = loops.counted(key, "refused") - MOST_REFUSED_NOTES if key else 0
    if more > 0 and loops.note_once(Run(key=key, job_id="", job_name="", known=False), "refused-more"):
        _add_note(books, agent, "refused", f"{more} more {'action was' if more == 1 else 'actions were'} refused {_where(run)}.")
    if run is None or not run.known:
        return
    row = loops.get(agent, run.job_id)
    if row is not None and row.result != "quiet":
        return
    if loops.note_once(run, "result"):
        _add_note(books, agent, "loop_result", f"{_named(run)} is ready")


# ── a Loop's week, as the Loops screen shows it (stage 5, 12b) ───────────────
# The words below are the add-on's: it has no words file, and each module keeps its own sentences beside the
# rule that says them (as this file's refusals do). English only, as every sentence of the add-on is.

CANNOT_SAY = "Runs on a schedule Joyfillia cannot put in words"
_DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December")
_NUMBER = re.compile(r"\d{1,4}")
_STEP = re.compile(r"\*/(\d{1,4})")
MINUTE_STEPS = frozenset({1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30})
"""The "*/N" minutes worded: N divides the hour and is 30 or less, so every hour starts the same way."""
HOUR_STEPS = frozenset({1, 2, 3, 4, 6, 8, 12})
"""The "0 */N" hours worded: N divides the day, so every day starts the same way."""


def _every(n: int, one: str, many: str) -> str:
    return f"Every {one}" if n == 1 else f"Every {n} {many}"


def _interval_words(minutes: object) -> str:
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 1:
        return CANNOT_SAY
    if minutes % 1440 == 0:
        return _every(minutes // 1440, "day", "days")
    if minutes % 60 == 0:
        return _every(minutes // 60, "hour", "hours")
    return _every(minutes, "minute", "minutes")


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _cron_words(expr: object) -> str:
    """The forms of a cron schedule said in words: every N minutes or hours, a time on every day, every weekday or
    named days of the week, each proved against the engine's own fires over a week of each clock change. Anything else cannot be said."""
    if not isinstance(expr, str):
        return CANNOT_SAY
    parts = expr.split()
    if len(parts) != 5:
        return CANNOT_SAY
    minute, hour, day, month, weekday = parts
    if day != "*" or month != "*":
        return CANNOT_SAY
    # "Every N minutes" and "Every N hours" are proved against the engine's fires in `test_loop_week.py` on an
    # ordinary week and the two clock-change weeks, the changed night left out: in the hour the clocks go back the
    # engine runs a step once and leaves one longer gap (65 minutes for "*/5"). The week's cards show the true runs.
    if weekday == "*":
        step = _STEP.fullmatch(minute)
        if step and hour == "*":
            n = int(step.group(1))
            return _every(n, "minute", "minutes") if n in MINUTE_STEPS else CANNOT_SAY
        step = _STEP.fullmatch(hour)
        if step and minute == "0":
            n = int(step.group(1))
            return _every(n, "hour", "hours") if n in HOUR_STEPS else CANNOT_SAY
    if not (_NUMBER.fullmatch(minute) and _NUMBER.fullmatch(hour)) or int(minute) > 59 or int(hour) > 23:
        return CANNOT_SAY
    at = f"{int(hour):02d}:{int(minute):02d}"
    if weekday == "*":
        return f"Every day at {at}"
    if weekday == "1-5":
        return f"Every weekday at {at}"
    days = weekday.split(",")
    if not all(_NUMBER.fullmatch(one) and int(one) <= 7 for one in days):
        return CANNOT_SAY
    names = list(dict.fromkeys(_DAYS[int(one) % 7] for one in days))
    order = {name: (index - 1) % 7 for index, name in enumerate(_DAYS)}  # Monday first
    return f"Every {_and(sorted(names, key=order.__getitem__))} at {at}"


def _once_words(run_at: object, here: tzinfo | None) -> str:
    """A one-time run, said on this computer's clock (the clock of the week's cards): its instant is exact."""
    if not isinstance(run_at, str):
        return CANNOT_SAY
    try:
        at = datetime.fromisoformat(run_at)
    except ValueError:
        return CANNOT_SAY
    if at.tzinfo is None:
        return CANNOT_SAY
    at = at.astimezone(here) if here is not None else at.astimezone()
    return f"Once, on {at.day} {_MONTHS[at.month - 1]} at {at.hour:02d}:{at.minute:02d}"


def same_clock(zone: tzinfo, here: tzinfo | None = None) -> bool:
    """Whether `zone` shows the same time as this computer's clock (`here`, or the system's) on every day of the
    coming year: a zone that agrees today but not after a clock change is another clock."""
    now = datetime.now(UTC)
    for day in range(367):
        at = now + timedelta(days=day)
        mine = at.astimezone(here) if here is not None else at.astimezone()
        if at.astimezone(zone).utcoffset() != mine.utcoffset():
            return False
    return True


def schedule_words(schedule: object, zone: tzinfo | None = None, *, here: tzinfo | None = None) -> str:
    """A Loop's schedule (the engine's parsed form: `kind` and its fields) as one sentence: "Every weekday at
    09:00". A form not known here is never guessed at: it is said to be one Joyfillia cannot put in words.
    Nor is a sentence ever an error: whatever cannot be worded, for any reason (a time at the end of the
    calendar that this computer's clock cannot show, a zone that cannot tell its offset), is the same answer,
    so one Loop never fails the list of every Loop.

    One clock: the week's cards are on this computer's clock (`here`, else the system's). A time of day is said on
    the schedule's own clock (`zone`, None for this computer's), so when that is another clock its zone is named:
    "Every day at 09:00, Asia/Tokyo time". A one-time run is said on this computer's clock."""
    try:
        return _schedule_words(schedule, zone, here)
    except Exception:
        return CANNOT_SAY


def _schedule_words(schedule: object, zone: tzinfo | None, here: tzinfo | None) -> str:
    if not isinstance(schedule, Mapping):
        return CANNOT_SAY
    kind = schedule.get("kind")
    if kind == "interval":
        return _interval_words(schedule.get("minutes"))
    if kind == "once":
        return _once_words(schedule.get("run_at"), here)
    if kind != "cron":
        return CANNOT_SAY
    words = _cron_words(schedule.get("expr"))
    if words == CANNOT_SAY or zone is None or same_clock(zone, here):
        return words
    name = getattr(zone, "key", None)
    return f"{words}, {name} time" if isinstance(name, str) and name else CANNOT_SAY


def past_state(status: object, notes: set[str]) -> str | None:
    """How a past run of a Loop ended, from the engine's record of it (its `status`) and what this file noted
    for it: 'over_budget', 'nothing_new', 'done', 'failed' or 'stopped'. A run not ended, or a time that was
    missed and never run, is no card (None). A status not known here is never shown as done."""
    if not isinstance(status, str) or status in ("", "claimed", "running", "missed"):
        return None
    if "budget" in notes:
        return "over_budget"
    if status == "completed":
        return "nothing_new" if "nothing-new" in notes else "done"
    return "stopped" if status == "cancelled" else "failed"


MOST_STEPS = 2016
"""Planned runs worked out for one Loop's week at most: a Loop every five minutes, for seven days. Past it the
door says the week was cut, and the screen shows what was worked out."""
MOST_PER_DAY = 3
"""Cards of one Loop on one day; the rest of that day is counted, not listed."""
_DAY_HOURS = (timedelta(hours=22), timedelta(hours=26))


def week_bounds(given: object) -> list[datetime]:
    """The screen's week as eight rising times with their zone: the start of each of its seven days and the end
    of the last. Each day is 22 to 26 hours, for a clock change. Anything else is refused."""
    if not isinstance(given, list) or len(given) != 8:
        raise ValueError("A week is given as the start of each of its seven days and the end of the last.")
    bounds: list[datetime] = []
    for value in given:
        try:
            at = datetime.fromisoformat(value) if isinstance(value, str) and len(value) <= 40 else None
        except ValueError:
            at = None
        if at is None or at.tzinfo is None:
            raise ValueError("Each day of the week is a time with its zone.")
        bounds.append(at)
    for start, end in pairwise(bounds):
        if not _DAY_HOURS[0] <= end - start <= _DAY_HOURS[1]:
            raise ValueError("Each day of the week is a day long.")
    return bounds


def planned_runs(first: datetime | None, step: Callable[[datetime], datetime | None], end: datetime) -> tuple[list[datetime], bool]:
    """The planned runs from `first` (the job's next run) until `end`, each found by `step` (the engine's own
    next-run function from the one before). At most `MOST_STEPS`; True when the list was cut short, by the cap
    or by a step that failed. A step that does not move forward ends the list."""
    planned: list[datetime] = []
    at = first
    while at is not None and at < end:
        if len(planned) >= MOST_STEPS:
            return planned, True
        planned.append(at)
        try:
            following = step(at)
        except Exception:
            return planned, True
        if following is None or following <= at:
            break
        at = following
    return planned, False


def week_cards(bounds: list[datetime], past: list[tuple[datetime, str]], planned: list[datetime]) -> tuple[list[list[tuple[datetime, str]]], list[int]]:
    """One Loop's cards in each of the seven days, by time: its past runs with how they ended, then its planned
    runs, the first of them 'next' and the rest 'planned'. At most `MOST_PER_DAY` a day; how many more, apart."""
    cards = [*past, *((at, "next" if index == 0 else "planned") for index, at in enumerate(planned))]
    days: list[list[tuple[datetime, str]]] = [[] for _ in range(7)]
    for at, state in sorted(cards, key=lambda card: card[0]):
        for day in range(7):
            if bounds[day] <= at < bounds[day + 1]:
                days[day].append((at, state))
                break
    return [day[:MOST_PER_DAY] for day in days], [max(0, len(day) - MOST_PER_DAY) for day in days]


def _silent(text: str) -> bool:
    """Whether a run's answer says it had nothing new: the engine's own reader of a scheduled run's silence."""
    from gateway.response_filters import is_autonomous_silence_response

    return bool(is_autonomous_silence_response(text))


NOTE_WAIT_S = 2.0
"""The longest the note of a run with nothing new may wait for the store, in all: one statement on its own
connection, whose busy wait is this. The store's own writer waits longer and tries again, so it is not used."""


def _in_child() -> bool:
    """Whether this turn is a delegated child's (in this process or one it started): the engine's own answer.
    If it cannot be asked, the caller is told nothing is noted (it raises, and `after_answer` gives up)."""
    from agent.delegation_context import is_delegated_child_process_context

    return bool(is_delegated_child_process_context())


def after_answer(folder: Path, hook: Mapping[str, Any], *, wait_s: float = NOTE_WAIT_S) -> None:
    """After a turn's answer (`post_llm_call`): a known Loop's run whose answer the engine calls silent is noted
    once, for the week's "quiet · nothing new". Outside a known run nothing is opened. The note is one statement
    on a connection of its own that waits `wait_s` at most; a store that is busy, missing or not yet made is
    given up on quietly. Keeps nothing of what the run wrote. Never raises."""
    try:
        if _in_child():
            return  # only the run's own turn may say it had nothing new, never a child it delegated to
        run = current_run(str(hook.get("session_id") or ""))
        text = hook.get("assistant_response")
        if run is None or not run.known or not run.key or not isinstance(text, str) or not _silent(text):
            return
        path = Path(folder) / STORE_FILE
        if not path.is_file():
            return
        db = sqlite3.connect(path, timeout=wait_s, isolation_level=None)
        try:
            db.execute(_NOTE_ONCE, (run.key, "nothing-new", utc_now()))
        finally:
            db.close()
    except Exception:
        pass


def uses_apps(store: BrainStore, agent: str) -> bool:
    """Whether the Agent is named on any connected app (`apps.py`). Apps that cannot be read count as yes."""
    from .apps import Apps

    try:
        return any(agent in app.agents for app in Apps(store).all())
    except Exception:
        return True
