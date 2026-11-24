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
from datetime import datetime, timedelta
from typing import Any

from . import budget as budget_rules
from . import outside as sends
from .actions import Ask, Call, Refuse, Verdict
from .inbox import Inbox
from .plan import PROVIDER as PLAN_PROVIDER
from .store import BrainStore, utc_now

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
"""Longest a field may be: a card shows every field whole, so nothing can hide past its end."""
# Characters that do not show, or turn the text around, on a card: a field holding one is refused.
_UNSHOWN = re.compile("[\\x00-\\x08\\x0b-\\x1f\\x7f-\\x9f\\u200b-\\u200f\\u202a-\\u202e\\u2060-\\u2069\\ufeff]")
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
    "with no hidden characters."
)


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
        return ONLY_A_SENTENCE.format(
            allowed=allowed, refused=", ".join(_shown(name) for name in refused),
            them="it" if len(refused) == 1 else "them",
        )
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
            if not isinstance(value, str) or len(value) > MOST_TEXT or _UNSHOWN.search(value):
                return UNREADABLE_JOB.format(field=field, most=MOST_TEXT)
    return None


def _shown(name: str) -> str:
    """A field's name as the Agent is told it: printable and short."""
    clean = _UNSHOWN.sub("", name)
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
    "JoyBot: this Loop is too long to show the Owner whole on one card, so it was not made or changed. Make its "
    "prompt shorter and try again."
)


def _card_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _loop_card(action: str, args: Mapping[str, Any]) -> Ask | Refuse:
    """The card for an Agent's making, changing, starting, removing or running a Loop: every field it sets,
    each on its own line, the prompt last so a cut card loses nothing else."""
    headline = _JUDGED.get(action) or _ASKED[action]
    job_id = args.get("job_id")
    lines = [headline]
    if job_id is not None:
        lines.append(f"job: {_card_value(job_id)}")
    shown = [field for field in JOB_FIELDS if field != "prompt"] + ["prompt"]
    for field in shown:
        value = args.get(field)
        if value is not None:
            lines.append(f"{field}: {_card_value(value)}")
    body = "\n".join(lines)
    if len(body) > sends.BODY_MAX or _UNSHOWN.search(body.replace("\n", " ")):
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
            note_refused(call.books, call.agent, f"{_JUDGED.get(action) or _ASKED[action]} ({TOOL})")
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


def _engine_run() -> Any:
    """The engine's identity of the scheduled run this code runs inside, or None."""
    from cron.execution_identity import current_cron_execution

    return current_cron_execution()


def _engine_cron() -> bool:
    """Whether the engine counts this as one of its cron runs nobody watches."""
    from tools.approval import _unattended_contexts

    return any(getattr(context, "name", "") == "cron" for context in _unattended_contexts())


def current_run(session_id: str) -> Run | None:
    """The Loop's run this call belongs to, or None outside a scheduled run. A run whose identity cannot be
    read, but that the engine counts as cron, is a run of an unknown job under the default Budget."""
    try:
        found = _engine_run()
    except Exception:
        found = None
    if found is not None:
        job_id, execution = str(getattr(found, "job_id", "") or ""), str(getattr(found, "execution_id", "") or "")
        if job_id and execution:
            return Run(key=execution, job_id=job_id, job_name=str(getattr(found, "job_name", "") or job_id), known=True)
    try:
        cron = _engine_cron()
    except Exception:
        cron = False
    if found is None and not cron:
        return None
    session = (session_id or "").strip()
    return Run(key=f"session:{session}" if session else "", job_id="", job_name="", known=False)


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
        the plan's turns, every call with no known price, every call on another plan; the plan's own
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
            f"SELECT count(*) FROM spend WHERE {inside} AND cost_usd IS NULL"
            " AND NOT (billing = 'on_plan' AND provider = ? AND kind != 'turn')",
            (run.key, PLAN_PROVIDER),
        )
        return float(dollars[0][0] or 0.0), int(runs[0][0] or 0)

    def note_once(self, run: Run, what: str) -> bool:
        """True the first time `what` is noted for `run`, False after."""
        at = self._now()
        return bool(self._store.write(lambda db: db.execute(
            "INSERT OR IGNORE INTO loop_run_notes (run_key, what, noted_at) VALUES (?, ?, ?)", (run.key, what, at)
        ).rowcount))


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


def note_refused(books: Any, agent: str, what: str) -> None:
    """Keep a For your info note that `what` was refused in a run nobody watched. Never raises: the
    refusal stands whether or not the note could be kept."""
    if books is None:
        return
    try:
        run = current_run("")
        where = f"in {_named(run)}" if run is not None and run.job_name else "in a run nobody watched"
        _add_note(books, agent, "refused", f"Refused {where}: {sends._one_line(what)}")
    except Exception:
        pass


def after_run(books: Any, agent: str, hook: Mapping[str, Any]) -> None:
    """After a model call (`post_api_request`): once a quiet Loop's run answers (a call that asks for no tool),
    it leaves "<name> is ready" in For your info, once per run. The line holds the job's name only, never what
    the run wrote."""
    calls = hook.get("assistant_tool_call_count")
    if not isinstance(calls, int) or isinstance(calls, bool) or calls != 0:
        return
    run = current_run(str(hook.get("session_id") or ""))
    if run is None or not run.known or books is None:
        return
    loops = Loops(books.store)
    row = loops.get(agent, run.job_id)
    if row is not None and row.result != "quiet":
        return
    if loops.note_once(run, "result"):
        _add_note(books, agent, "loop_result", f"{_named(run)} is ready")
