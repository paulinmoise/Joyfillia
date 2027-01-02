"""The hooks JoyBot hangs on Hermes: counting what is spent, and asking the Owner before a send.

The Brain add-on registers them, so every Agent that has the Brain has them too.
Nothing here raises into a turn: a hook that cannot do its job says so in the problems file.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import time
import dataclasses
import functools
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from . import access
from . import actions
from . import apps
from .attach import ADDON_NAME, brain_root
from .books import Books, credits_middleware
from . import folder as folder_rules
from . import in_time
from . import own_places as own_rules
from . import sent_files as sent_rules
from . import handoff as handoff_rules
from . import history
from . import light as light_rules
from . import bash_runs, instructions
from . import history_watch
from . import loops
from . import low as low_rules
from . import plan as plan_rules
from . import vault as vault_rules
from . import vault_keys as vault_key_rules
from . import plugin_door, plugin_shelf
from . import session_copies
from . import skill_use
from . import task_folders
from . import teams
from . import versions as version_rules
from . import witness
from . import worker_wall
from . import written
from .budget import Reached, pause_message, reached, read_budgets, start_of_day, tool_refusal
from .mission_books import MissionBooks
from .actions import card_text, summary
from .online import URL_ENV
from .outside import UNCHECKED, Send, classify, detail, handoff, handoff_send, rule_key, words_problem
from .store import BrainStore, StoreNotTheOne, _is_busy, note_problem, utc_now

_MARK = "_joybot_hooks_registered"
_TOKENS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "reasoning_tokens")

# What this program last saw of each Agent's Budget: {agent: (day, Reached)}. It is what keeps a
# reached Budget reached when the books stop opening.
_REACHED: dict[str, tuple[str, Reached]] = {}
_OPEN_FAILURE_NOTED = False  # kept for the tests' fresh program; `_UNREAD["told"]` says it now

# ── when the guard cannot read what it needs (brief 183) ──────────────────────
# A store busy for a moment holds the call with words for a moment; one that cannot be read (missing, not a
# database, a folder, denied) holds every call with words for the Owner, who is told once. Busy without one good
# open for `BUSY_BECOMES_UNREAD_S` is taken as cannot be read. A late hook is busy.

STORE_BUSY = (
    "JoyBot's records are busy for a moment, so this did not run. Nothing was changed. Send it again in a moment."
)
STORE_UNREAD = (
    "JoyBot cannot read its records, so it cannot check the Budgets and the rules, and this did not run. Nothing "
    "was changed. Restart Joyfillia; if it still says this, copy the report in Health and send it."
)
STORE_NOT_THE_ONE = (
    "JoyBot's records are not the ones it kept: they were emptied, removed or put back from an older copy, so the "
    "Budgets and the rules cannot be checked, and this did not run. Nothing was changed. Restarting does not change "
    "this, and Joyfillia cannot yet start the records afresh: the Owner can send the report in Health to the one "
    "who supports them."
)
"""Send backs 1 and 2 of review 194: the witness says a store was made, and this one is not it (`witness.py`). No
press to start afresh exists yet, so the words do not offer one."""
TOOL_TAIL = " Do not try another way: tell the Owner."
UNREAD_OPERATION = "open the books"
BUSY_BECOMES_UNREAD_S = 60.0
_UNREAD: dict[str, Any] = {"busy_since": None, "told": False}
_LOCAL = threading.local()  # the open's error, for the hook call on this thread

# Model calls this program could not write yet: {call id: the record}. Written at the next open of the store, and
# counted towards the Budgets until then.
_PENDING: dict[tuple[str, str], dict[str, Any]] = {}
_PENDING_LOCK = threading.Lock()
_PENDING_NOTED: set[tuple[str, str]] = set()
"""The model calls kept whose failure to be written has been noted."""


class _Unread(Exception):
    """The guard could not read what it needs to decide."""

    def __init__(self, busy: bool, cause: BaseException | None = None) -> None:
        super().__init__("busy" if busy else "cannot read")
        self.busy = busy
        self.cause = cause  # what the open raised, for words that say why (review 194)


class _Late(Exception):
    """A hook did not finish within its limit (`in_time.LIMIT_S`)."""


def _monotonic() -> float:
    return time.monotonic()


def _busy(error: BaseException | None) -> bool:
    if isinstance(error, _Unread):
        return error.busy
    if isinstance(error, (_Late, witness.Busy)):  # the witness kept open by another program for a moment is busy
        return True
    return isinstance(error, sqlite3.OperationalError) and _is_busy(error)


def _unread() -> _Unread:
    """Why the books are None on this thread."""
    error = getattr(_LOCAL, "open_error", None)
    return _Unread(busy=error is None or _busy(error), cause=error)


def _tell_unread(error: BaseException | None) -> None:
    if not _UNREAD["told"]:
        _UNREAD["told"] = True
        _note(UNREAD_OPERATION, error if isinstance(error, BaseException) else _Unread(False))


def _words_for(error: BaseException | None) -> str:
    """The sentence that holds a call the guard could not decide."""
    if isinstance(error, _Late):
        return COULD_NOT_CHECK  # slow, not unreadable: never counted towards "cannot read its records"
    if isinstance(getattr(error, "cause", None) or error, StoreNotTheOne):
        _tell_unread(error)
        return STORE_NOT_THE_ONE
    if _busy(error):
        now = _monotonic()
        since = _UNREAD["busy_since"]
        if since is None:
            _UNREAD["busy_since"] = since = now
        if now - since < BUSY_BECOMES_UNREAD_S:
            return STORE_BUSY
        _tell_unread(error)  # busy for a minute is as good as unreadable; the Owner is told once
    return STORE_UNREAD


def _flush_pending(books: Books, folder: str) -> None:
    with _PENDING_LOCK:
        waiting = [(key, record) for key, record in _PENDING.items() if key[0] == folder]
    for key, record in waiting:
        try:
            books.record_spend(**record)
        except Exception as error:
            if key not in _PENDING_NOTED:  # kept and tried again at each open; noted once
                _PENDING_NOTED.add(key)
                _note("count a model call", error)
            if isinstance(error, (ValueError, TypeError)):
                continue  # this record's own fault (review 194): it stays counted in memory; the others are written
            return  # the store's: the next open tries them all again
        with _PENDING_LOCK:
            _PENDING.pop(key, None)
            _PENDING_NOTED.discard(key)


def _with_pending(spent: Any, folder: str) -> Any:
    """`spent` with the model calls of `folder`'s books this program has not written yet added."""
    with _PENDING_LOCK:
        waiting = [record for key, record in _PENDING.items() if key[0] == folder and record.get("cost_usd") is not None]
    if not waiting:
        return spent
    by_agent = dict(spent.by_agent)
    for record in waiting:
        by_agent[record["agent"]] = by_agent.get(record["agent"], 0.0) + float(record["cost_usd"])
    added = sum(float(record["cost_usd"]) for record in waiting)
    return dataclasses.replace(spent, company=spent.company + added, by_agent=by_agent)
# The requests this program has put on the list: (conversation, tool call). It is what lets the
# hook after every tool call do nothing at all for a call that was never a request.
_ASKED: set[tuple[str, str]] = set()
# The hand-offs this program has started: (conversation, tool call). The hook after every tool
# call marks one as finished, so the next may start.
_HANDED: set[tuple[str, str]] = set()
# The cards of plugins' actions this program raised: (conversation, tool call) -> the one call the card is for
# (`plugin_door.Verdict.yes_key`). The Owner's yes on it is recorded for `plugin_door.use` to take once.
_PLUGIN_ASKED: dict[tuple[str, str], str] = {}



def _program_started() -> str:
    """When this program started, as UTC. Without psutil, the moment it first loaded these hooks."""
    try:
        import psutil

        return datetime.fromtimestamp(psutil.Process().create_time(), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        return utc_now()


# Hermes keeps what waits for an answer in the engine's memory, so a request asked before the engine
# started can no longer be answered. Hermes loads the add-on once per Agent and may load it again,
# so the moment is kept on `sys`, where every copy and every reload finds the same one.
# This holds while hooks run inside the engine program, which is Hermes's default
# (`plugins.isolation: in_process`, `turn_isolation` off).
_START_MARK = "_joybot_started_at"
if not hasattr(sys, _START_MARK):
    setattr(sys, _START_MARK, _program_started())
STARTED_AT: str = getattr(sys, _START_MARK)

_OUTCOMES = {"once": "approved", "session": "approved", "always": "approved", "deny": "declined", "timeout": "timed_out"}


_SERVING: list[Path] = []
"""In Joyfillia's small server only: the folder of the Agent whose Task's call is checked
(`board_call_refusal`). That process is started for one Task, so it serves one Agent."""


def _home() -> Path:
    """The calling Agent's own data folder. Hermes gives a hook no Agent name."""
    if _SERVING:
        return _SERVING[0]
    from hermes_constants import get_hermes_home

    return Path(get_hermes_home())


def _folder() -> Path:
    return brain_root(_home()) / ADDON_NAME


def _board_folder() -> Path:
    """The folder of Joyfillia's own board, the only one a Task on the plan may run on."""
    from hermes_cli import kanban_db

    from .board import BOARD

    return kanban_db.board_dir(BOARD)


def _agent() -> str:
    from . import agent_id_for

    return agent_id_for("", _home())


def _task() -> str:
    """The Task on Hermes's task board this program is running, or ''. Hermes names it to the
    program that runs a Task, in this variable, before any tool or hook is loaded."""
    return (os.environ.get("HERMES_KANBAN_TASK") or "").strip()


def _now() -> datetime:
    """The PC's clock, with its time zone: a Budget's day is the PC's own day."""
    return datetime.now().astimezone()


def _stamp() -> str:
    return _now().astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _note(operation: str, error: BaseException) -> None:
    try:
        note_problem(_folder(), agent=_agent(), operation=operation, error=error)
    except Exception:
        pass  # nowhere left to report to; the turn must still go on


@contextmanager
def _books() -> Iterator[Books | None]:
    """The books of the calling Agent's data folder, opened for one hook call with short waits
    (`in_time.SHORT`). Made only for a data folder that never had JoyBot's folder: once that folder is there,
    books gone from it are a store that cannot be read, not a fresh start with no Budgets. None when they will not
    open; why is kept for `_unread` on this thread. A good open writes the model calls kept so far."""
    try:
        folder = _folder()
        store = BrainStore(folder, create=not folder.exists(), **in_time.SHORT)
    except Exception as error:
        _LOCAL.open_error = error
        if not _busy(error):
            _tell_unread(error)  # asked again on every call while it lasts; the Owner is told once
        yield None
        return
    _LOCAL.open_error = None
    _UNREAD["busy_since"] = None
    _UNREAD["told"] = False
    try:
        books = Books(store, now=_stamp)
        if _PENDING:
            _flush_pending(books, str(folder))
        yield books
    finally:
        store.close()


# ── counting ─────────────────────────────────────────────────────────────────


def price(model: str, provider: str, base_url: str, usage: Mapping | None) -> float | None:
    """Hermes's own estimate for one call, in dollars. None when it cannot be known."""
    if not isinstance(usage, Mapping):
        return None
    try:
        # The one import Hermes does not publish for add-ons (Plan 3, decision 10).
        from agent.usage_pricing import CanonicalUsage, estimate_usage_cost

        tokens = {name: usage.get(name) if isinstance(usage.get(name), int) else 0 for name in _TOKENS}
        estimate = estimate_usage_cost(model, CanonicalUsage(**tokens), provider=provider, base_url=base_url)
        # A call on a subscription plan comes back as "$0, included". It has no amount of its own.
        if getattr(estimate, "status", "") == _ON_PLAN:
            return None
        if estimate.amount_usd is None:
            from agent.usage_pricing import get_pricing_entry  # only here: a price that is known needs no list

            return 0.0 if _is_free(get_pricing_entry(model, provider=provider, base_url=base_url)) else None
        return float(estimate.amount_usd)
    except Exception:
        return None


_RATES = ("input", "output", "cache_read", "cache_write")
_OWN_LISTS = frozenset({"openrouter-models-api", "openai-compatible-models-api"})
"""Hermes's names for a price list read from the one who serves the model. Its other lists are looked up by a bare
name that two models may share, so they are no proof that a model is free."""


def _is_free(entry: Any) -> bool:
    """Whether the price list says that model costs nothing: $0 for words in and for words out, and no other price
    above $0. Hermes calls a free model's call unknown as soon as it reads from the cache, whose price such a list
    leaves out; the Owner was then told of calls that no Budget counts."""
    if entry is None or entry.pricing_version not in _OWN_LISTS:
        return False
    if entry.input_cost_per_million is None or entry.output_cost_per_million is None:
        return False
    rates = [getattr(entry, f"{rate}_cost_per_million{above}") for rate in _RATES for above in ("", "_above")]
    return not any([*rates, entry.request_cost])


_ON_PLAN = "included"


def on_plan(model: str, provider: str, base_url: str, usage: Mapping | None) -> bool:
    """Whether Hermes counts that call as made on a subscription plan. False when it cannot be known."""
    if not isinstance(usage, Mapping):
        return False
    try:
        from agent.usage_pricing import CanonicalUsage, estimate_usage_cost

        tokens = {name: usage.get(name) if isinstance(usage.get(name), int) else 0 for name in _TOKENS}
        estimate = estimate_usage_cost(model, CanonicalUsage(**tokens), provider=provider, base_url=base_url)
        return getattr(estimate, "status", "") == _ON_PLAN
    except Exception:
        return False


def _call_id(kind: str, kwargs: dict[str, Any]) -> str:
    """Hermes's id for the call, or one built from what tells this call apart. '' when nothing does."""
    given = str(kwargs.get("api_request_id") or "").strip()
    if given:
        return given
    session = str(kwargs.get("session_id") or "").strip()
    if not session:
        return ""
    if kind == "helper":
        started = kwargs.get("started_at")
        return f"{session}:helper:{kwargs.get('aux_task') or ''}:{started}" if started else ""
    count = kwargs.get("api_call_count")
    return f"{session}:{kwargs.get('turn_id') or ''}:{count}" if count else ""


def _record(kind: str, kwargs: dict[str, Any]) -> None:
    call_id = _call_id(kind, kwargs)
    if not call_id:
        _note("count a model call", LookupError("the call has no id"))
        return
    usage = kwargs.get("usage")
    model, provider = str(kwargs.get("model") or ""), str(kwargs.get("provider") or "")
    base_url = str(kwargs.get("base_url") or "")
    cost = price(model, provider, base_url, usage)
    billing = "priced" if cost is not None else "on_plan" if on_plan(model, provider, base_url, usage) else "unknown"
    # Kept in this program first: a store that will not take it now, or a hook that runs out of time, loses no
    # call. The next open of the store writes it (`_books`), and it counts towards the Budgets until then.
    with _PENDING_LOCK:
        _PENDING[(str(_folder()), call_id)] = dict(
            call_id=call_id, agent=_agent(), kind=kind, model=model, provider=provider,
            tokens=dict(usage) if isinstance(usage, Mapping) else {}, cost_usd=cost,
            billing=billing, session_id=str(kwargs.get("session_id") or ""), task=_task(),
            at=_stamp(),  # counted on the day it was made, however late it is written (review 194)
        )
    with _books():
        pass  # the open writes what is kept


def on_api_request(**kwargs: Any) -> None:
    """After every model call of a turn (`post_api_request`)."""
    _record("turn", kwargs)
    # Stage 7, phase 6b (brief 149): the turn's last call frees its light mode place, any other renews it.
    # Light mode off, or a Session this program holds no place for: nothing is opened.
    try:
        light_rules.after_call(_folder(), brain_root(_home()), kwargs=kwargs)
    except Exception as error:
        _note("free or renew a light mode place", error)

    after_loop_call(**kwargs)  # stage 5, phase 6: a quiet Loop's "is ready"


def on_auxiliary_call(**kwargs: Any) -> None:
    """After one of Hermes's helper calls: a title, a summary (`post_auxiliary_call`)."""
    if kwargs.get("usage") is not None:  # a failed or still-streaming call reports no usage
        _record("helper", kwargs)


# ── the Budgets ──────────────────────────────────────────────────────────────


def _reached_now(agent: str, books: Books | None, now: datetime) -> Reached | None:
    """The Budget that stops `agent` now. Books that cannot be read never unlock one that was reached today."""
    day = start_of_day(now)
    remembered = _REACHED.get(agent)
    still = remembered[1] if remembered and remembered[0] == day else None
    if books is None:
        if still is not None:
            return still
        raise _unread()  # brief 183: books that cannot be read never let a call go
    found = reached(agent, _with_pending(books.spent(since=day), str(_folder())), read_budgets(books.setting))
    if found is None:
        _REACHED.pop(agent, None)
    else:
        _REACHED[agent] = (day, found)
    return found


def budget_block(agent: str, books: Books | None, now: datetime) -> dict | None:
    """The refusal for a tool call inside a turn, when a Budget is reached."""
    found = _reached_now(agent, books, now)
    return {"action": "block", "message": tool_refusal(found)} if found else None


CARRY_ON = (
    "Note from JoyBot: the Budget that stopped you earlier is no longer used up. You may work and use tools again."
)


ASK_AGAIN = (
    "Note from JoyBot: the Owner declined your last request to send something outside. That answer was for that "
    "one send. If the Owner now asks you to send it, call the tool again: the Owner will be asked again and can approve."
)

RAN_OUT = (
    "Note from JoyBot: your last request to send something outside ran out before the Owner answered. If the "
    "Owner now asks you to send it, call the tool again: the Owner will be asked again and can approve."
)
_ASK_AGAIN = {"declined": ASK_AGAIN, "timed_out": RAN_OUT}

CHANGE_AGAIN = (
    "Note from JoyBot: the Owner declined your last request to change something outside the Workspace's folder. "
    "That answer was for that one change. If the Owner now asks you to make it, call the tool again: the Owner "
    "will be asked again and can approve."
)
CHANGE_RAN_OUT = (
    "Note from JoyBot: your last request to change something outside the Workspace's folder ran out before the "
    "Owner answered. If the Owner now asks you to make it, call the tool again: the Owner will be asked again "
    "and can approve."
)
_CHANGE_AGAIN = {"declined": CHANGE_AGAIN, "timed_out": CHANGE_RAN_OUT}

HISTORY_AGAIN = (
    "Note from JoyBot: the Owner declined your last request to change the folder's hidden history. "
    "That answer was for that one change. If the Owner now asks you to make it, call the tool again: the Owner "
    "will be asked again and can approve."
)
HISTORY_RAN_OUT = (
    "Note from JoyBot: your last request to change the folder's hidden history ran out before the "
    "Owner answered. If the Owner now asks you to make it, call the tool again: the Owner will be asked again "
    "and can approve."
)
_HISTORY_AGAIN = {"declined": HISTORY_AGAIN, "timed_out": HISTORY_RAN_OUT}

SKILLS_AGAIN = HISTORY_AGAIN.replace("the folder's hidden history", "the folder's skills")
SKILLS_RAN_OUT = HISTORY_RAN_OUT.replace("the folder's hidden history", "the folder's skills")
_SKILLS_AGAIN = {"declined": SKILLS_AGAIN, "timed_out": SKILLS_RAN_OUT}

# The refused requests an Agent has already been told it may ask again about.
_DECLINES_TOLD: set[str] = set()


def _ask_again_note(agent: str, session_id: str, books: Books | None) -> str:
    """The note for a conversation whose newest request was declined or ran out, once per request.
    Hermes tells the Agent "do NOT retry it" in both cases, which would hold even against the
    Owner's own second request. '' when there is nothing to say."""
    if books is None or not session_id:
        return ""
    try:
        # A card for what appeared in a folder's hidden history was not the Agent's request.
        holds = books.holds()
        mine = [r for r in books.requests(waiting=True) + books.requests(waiting=False, limit=20)
                if r.agent == agent and r.session_id == session_id and r.id not in holds]
    except Exception as error:
        _note("read the requests", error)
        return ""
    if not mine:
        return ""
    newest = max(mine, key=lambda request: request.asked_at)
    if newest.kind != "folder":
        notes = _ASK_AGAIN
    elif newest.summary.startswith(folder_rules.SKILLS_HEADLINE):
        notes = _SKILLS_AGAIN  # the card was about the folder's skills
    elif newest.summary.startswith(folder_rules.Outside("", "", "", history=True).headline()):
        notes = _HISTORY_AGAIN  # the card was about the folder's hidden history
    else:
        notes = _CHANGE_AGAIN
    note = notes.get(newest.outcome or "", "")
    if not note or newest.call_id in _DECLINES_TOLD:
        return ""
    _DECLINES_TOLD.add(newest.call_id)
    return note


COPY_UNKNOWN = (
    "JoyBot could not tell which copy of the Workspace's folder this Session works on, so this turn did not run. "
    "Try again in a moment."
)

MISSION_STOPPED = (
    "JoyBot: the Owner stopped this Mission. Do not call any more tools and do not carry on with this Task. "
    "End your turn now."
)

# The Tasks this program has seen to be a stopped Mission's. A stopped Mission never starts again,
# so this is what keeps its Tasks refused when the books stop opening.
_STOPPED: set[str] = set()


def _stopped_mission(task: str, books: Books | None) -> bool:
    """Whether the Task this program runs is a Task of a Mission the Owner stopped. Hermes ends
    the program of a Task that is taken off the board; this refuses whatever of it is still going."""
    if not task:
        return False
    if task in _STOPPED:
        return True
    if books is None:
        return False
    mission = MissionBooks(books.store).mission_of(task)  # a read that fails holds the call (brief 183)
    if mission is None or mission.state != "stopped":
        return False
    _STOPPED.add(task)
    return True


OWN_WORK_ONLY = (
    "JoyBot: a Task of a Mission does its own work and no more. It makes no new Tasks, does not put itself "
    "off, and asks for no other review: the Mission has its own Review. If more work is needed, finish with "
    "kanban_complete and say so in your summary. If you cannot go on, use kanban_block and say why."
)
# The task-board tools Hermes gives every Task that would add to a Mission behind its Plan. A Task
# made that way is in no Plan, on no page and in no Mission's cost, and one that put itself off
# never starts again by itself.
_NOT_IN_A_MISSION = frozenset({"kanban_create", "kanban_schedule", "kanban_link", "kanban_request_review"})


def _missions_task(task: str, books: Books | None) -> bool:
    """Whether the Task this program runs is a Mission's. When that cannot be looked up it is
    taken as one: a check that cannot be made fails towards stopping."""
    if not task:
        return False
    if books is None:
        return True
    try:
        return MissionBooks(books.store).mission_of(task) is not None
    except Exception as error:
        _note("read the Missions", error)
        return True


def _note_held_back(task: str, books: Books | None, *, held: bool) -> None:
    """Inside a Task: note against it that a Budget held it back, or take that note away once it is
    let through again. It is what tells a Task parked by a Budget from one that failed. A Task that
    is no Mission's has no note."""
    if not task or books is None:
        return
    try:
        kept = MissionBooks(books.store, now=_stamp)
        if held:
            kept.note_pause(task, "budget")
        else:
            kept.clear_pause(task)
    except Exception as error:
        _note("note a Task held back", error)


MISSION_BUDGET_UNREAD = (
    "JoyBot cannot read this Mission's Budget, so its workers wait. Do not call any more tools and do not "
    "carry on with this Task. End your turn now."
)


# What a worker may still do when the store cannot be opened: tell the board it finished or is
# stuck. Neither spends, and the work done is kept (test_mission_guard.py asks for it).
_FINISHING = frozenset({"kanban_complete", "kanban_block"})


def _mission_budget_refusal(task: str, books: Books | None, *, in_turn: bool, tool: object = None) -> str | None:
    """The words that hold a worker whose Mission's own Budget is used up (brief 027), or None. It
    only ever adds a refusal: the Company's and the Agent's Budgets are checked after it as before.
    A Mission or a Budget that cannot be read holds the worker. Books that cannot be opened at all
    hold every Task, as `_missions_task` does: each try of a Task is a new program, so nothing seen
    before can be leaned on. Only a finishing board call passes then. A held Task is noted as held
    back by a Budget, so it shows paused and is set going once the Owner raises it."""
    if not task:
        return None
    if books is None:
        return None if tool in _FINISHING else MISSION_BUDGET_UNREAD
    try:
        kept = MissionBooks(books.store, now=_stamp)
        mission = kept.mission_of(task)
        found = None if mission is None else kept.budget_reached(mission.id)
    except Exception as error:
        _note("read a Mission's Budget", error)
        words = MISSION_BUDGET_UNREAD
    else:
        if found is None:
            return None
        words = pause_message(found) if in_turn else tool_refusal(found)
    _note_held_back(task, books, held=True)
    return words


def before_turn(**kwargs: Any) -> dict | None:
    """Before a turn's first model call (`pre_llm_call`): light mode looks first, then every rule below,
    then light mode takes the turn's place. A turn another rule refuses takes no place; a turn light mode
    refuses before the rules uses up none of their one-time notes."""
    # Brief 251 (review 255, finding 3): where a Session started is kept before anything can hold its first turn,
    # since a held turn stays in the history and the next turn is not a first one.
    _keep_start(kwargs)
    # Stage 7, phase 6b (brief 149): the Chief of Staff and one more at work at once; `light.py` decides,
    # within its own limit of 2 s. The engine's hook can only refuse a turn, never hold it.
    light = {"folder": _folder(), "data_root": brain_root(_home()), "agent": _agent(), "task": _task(),
             "kwargs": kwargs, "note": _note}
    waits = light_rules.before_rules(**light)
    if waits:
        return {"action": "block", "message": waits}
    try:
        answer = _before_turn_rules(**kwargs)
    except _Unread as why:  # brief 183: books that cannot be read hold the turn, with what to do
        answer = _turn_fallback(_why=why, **kwargs)
    if isinstance(answer, dict) and answer.get("action") == "block":
        return answer
    waits = light_rules.after_rules(**light)
    return {"action": "block", "message": waits} if waits else answer


def _before_turn_rules(**kwargs: Any) -> dict | None:
    """Before a turn's first model call (`pre_llm_call`). Refuses the turn when a Budget is reached,
    and, inside a Task, when the Owner stopped its Mission.

    The first turn after a pause ends, or after a Decline, carries a note saying so: the Agent's own
    conversation still says it has stopped or must not retry, and it would go on refusing by itself.
    """
    # Stage 5, phase 7: `vault_keys.py` owns the rule; a line in an old file never beats a key the Vault holds. A
    # check that fails holds this turn in words, and never takes the rest of this check with it (brief 179).
    try:
        held_key = vault_key_rules.before_turn(_home())
    except Exception as error:
        _note("check the Agent's keys", error)
        held_key = vault_key_rules.TURN_CANNOT_CHECK
    if held_key:
        return {"action": "block", "message": held_key}
    agent, task = _agent(), _task()
    was_stopped = agent in _REACHED
    on_plan = _thinks_on_plan()
    with _books() as books:
        try:
            on_a_copy = _on_a_copy_note(kwargs, books)
        except Exception as error:
            # A first turn whose binding could not be kept does not run: its calls would not be held.
            _note("bind a Session to its copy", error)
            return {"action": "block", "message": COPY_UNKNOWN}
        if _stopped_mission(task, books):
            return {"action": "block", "message": MISSION_STOPPED}
        held = _mission_budget_refusal(task, books, in_turn=True)
        if held:
            return {"action": "block", "message": held}
        led = task_folders.led_away(_recorded_folder(books)) if task and books is not None else None
        if led:  # on a key and on the plan alike (brief 407)
            return {"action": "block", "message": led}
        if on_plan:
            # A turn on the Owner's plan has no price: no Budget counts it, and a Budget that others
            # used up does not stop it. The day's limit of runs does.
            stopped = _plan_run(agent, task, kwargs, books)
            _note_held_back(task, books, held=stopped is not None)
            if stopped:
                return {"action": "block", "message": stopped}
            return {"context": on_a_copy} if on_a_copy else None
        found = _reached_now(agent, books, _now())
        _note_held_back(task, books, held=found is not None)
        if found:
            return {"action": "block", "message": pause_message(found)}
        notes = [CARRY_ON] if was_stopped and agent not in _REACHED else []
        ask_again = _ask_again_note(agent, str(kwargs.get("session_id") or ""), books)
        if ask_again:
            notes.append(ask_again)
        if on_a_copy:
            notes.append(on_a_copy)
    return {"context": "\n".join(notes)} if notes else None


def _thinks_on_plan() -> bool:
    """Whether the calling Agent's own settings make it think on the Owner's plan. Not known is
    taken as not: its turns are then counted and stopped like any other Agent's."""
    try:
        from .attach import read_settings

        return plan_rules.on_plan(read_settings(_home()))
    except Exception as error:
        _note("read the Agent's settings", error)
        return False


def _agent_settings() -> dict:
    from .attach import read_settings

    return read_settings(_home())


def _unlinked(path: Path) -> bool:
    """Whether `path` is reached without a link or junction anywhere along it."""
    return os.path.normcase(os.path.abspath(path)) == os.path.normcase(str(path.resolve()))


def _own_task_folder(task: str, books: Books | None) -> bool:
    """Whether the board's card of that Task gives it the folder Joyfillia made for that very Task:
    the folder recorded for it when its Plan was handed over (brief 025), where Joyfillia makes a Task's
    folder (`task_folders.is_one`), or the copy Joyfillia's records give it as a team's worker (023, send
    back 2). Neither may be reached through a link. Anything else is not: a card made by hand naming any
    folder, another Task's among them, or a Task made before its folder was recorded."""
    if books is None:
        return False
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing() as conn:  # the board this worker's Task is on
        card = kanban_db.get_task(conn, task)
    if card is None or card.workspace_kind != "dir" or not card.workspace_path:
        return False
    folder = Path(card.workspace_path)
    if not folder.is_absolute() or not _unlinked(folder):
        return False
    whole = os.path.normcase(str(folder.resolve()))
    made = MissionBooks(books.store).task_folder(task)
    if made is not None:
        return (
            task_folders.still_own(made) and whole == os.path.normcase(str(Path(made).resolve()))
            and task_folders.is_one(folder, kanban_db.kanban_home())
        )
    copy = teams.worker_copy(books.store, task)
    return bool(copy) and _unlinked(Path(copy)) and whole == os.path.normcase(str(Path(copy).resolve()))


def _board_task_refusal(task: str, books: Books | None) -> str | None:
    """Why a board Task's turn on the plan may not start, or None (brief 023). Every word on the
    program's launch line must be plain, the Task must be on Joyfillia's own board, the Agent's
    program must be Joyfillia's starter as written, and the Task's folder one Joyfillia made. A check
    that cannot be made refuses."""
    try:
        board_folder = _board_folder()
        if not plan_rules.launch_plain(board_folder):
            return plan_rules.NOT_PLAIN
        if not plan_rules.on_narrow_board(board_folder):
            return plan_rules.WIDE_BOARD
    except Exception as error:
        _note("find the board of a Task on the plan", error)
        return plan_rules.WIDE_BOARD
    try:
        refused = plan_rules.board_launch_refusal(_folder(), _agent_settings(), board_folder)
    except Exception as error:
        _note("check how a Task on the plan starts its program", error)
        return plan_rules.NO_BOARD_STARTER
    if refused:
        return refused
    try:
        return None if _own_task_folder(task, books) else plan_rules.NOT_OWN_FOLDER
    except Exception as error:
        _note("check the folder of a Task on the plan", error)
        return plan_rules.NOT_OWN_FOLDER


def _plan_switched_off(books: Books) -> str | None:
    """The sentence that stops a turn on the plan while its program is switched off for everyone, else None."""
    try:
        found = plan_rules.off(books, plan_rules.CODEX)
    except Exception as error:
        _note("read whether the plan's program is switched off", error)
        return plan_rules.cannot_read_what_was_switched_off(plan_rules.CODEX)
    return None if found is None else found.sentence


def _plan_run(agent: str, task: str, kwargs: dict[str, Any], books: Books | None) -> str | None:
    """Count this turn as one run on the plan, or give the words that stop it when the day's limit
    is used up. Books that cannot be read stop nothing here: a run on the plan costs nothing.

    Except that a program the Owner or the online service switched off for the whole Company does not
    run, and neither does one whose switch cannot be read (`plan.off`): the Owner's switch moves every
    Agent to a key, a notice writes nothing, so the turn itself asks. Where there are no books at all
    (the store would not open) nothing can be asked: the turn is refused, as for every program."""
    try:
        if not plan_rules.shut_in(_folder()):
            return plan_rules.NOT_SHUT_IN
    except Exception as error:
        _note("read the settings of the plan's program", error)
        return plan_rules.NOT_SHUT_IN
    if task:
        stopped = _board_task_refusal(task, books)
        if stopped:
            return stopped
    if books is None:  # nothing can be asked, and a store that cannot be asked switches everything off
        return plan_rules.cannot_read_what_was_switched_off(plan_rules.CODEX)
    refused = _plan_switched_off(books)
    if refused is not None:
        return refused
    try:
        limit = plan_rules.read_runs(books.setting)
        used = books.plan_runs(since=start_of_day(_now()), provider=plan_rules.PROVIDER)
        if limit is not None and used >= limit:
            return plan_rules.runs_message(limit)
        session = str(kwargs.get("session_id") or "")
        turn = str(kwargs.get("turn_id") or "") or uuid4().hex
        books.record_spend(
            call_id=f"{session}:{turn}:plan", agent=agent, kind="turn", model=str(kwargs.get("model") or ""),
            provider=plan_rules.PROVIDER, tokens={}, cost_usd=None, billing="on_plan", session_id=session, task=task,
        )
    except Exception as error:
        # Brief 183: the day's limit of runs is a limit; a count that cannot be read or kept holds the turn.
        _note("count a run on the plan", error)
        raise
    return None


# ── asking the Owner before a send ───────────────────────────────────────────


def _redactor() -> Callable[[str], str]:
    """Hermes's own way of hiding secrets. If it cannot be had, nothing is shown at all."""
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        return lambda _text: UNCHECKED
    return lambda text: redact_sensitive_text(text, force=True)


NOBODY_THERE = (
    "JoyBot: nothing is sent outside the Company from a schedule or any other run nobody is watching, because "
    "nobody is there to approve it. Do not try another way. Finish the work, keep the result here, and say what "
    "you wanted to send so the Owner can decide."
)


IN_A_TASK = (
    "JoyBot: nothing is sent outside the Company from a Task, because nobody watches a Task to approve it. Do "
    "not try another way. Finish the Task, keep the result here, and say in your summary what you wanted to send "
    "and to whom: the Mission's Boss sends it from its own conversation, where the Owner is asked."
)


def _unattended() -> bool:
    """Whether this call comes from a run nobody is watching: a schedule, a one-shot run, a webhook.

    Hermes knows, but does not publish it for add-ons (the second unpublished import, beside the
    price). If it cannot be asked, the Owner is asked as usual and Hermes's own gate decides.
    """
    try:
        from tools.approval import _unattended_contexts

        return bool(_unattended_contexts())
    except Exception:
        return True  # brief 183: not known to be watched, so nothing is sent unasked


APPROVALS_OFF = (
    "JoyBot: nothing is sent outside the Company while approvals are switched off, because the Owner would not "
    "be asked first. Do not try another way. Keep the result here and tell the Owner what you wanted to send: "
    "they can switch approvals back on and ask you again."
)


def _approvals_off() -> bool:
    """Whether Hermes would run this call without asking: its "approve everything" mode is on for
    this conversation, or its approvals are switched off.

    Hermes knows, but does not publish it for add-ons (the third unpublished import). If it cannot
    be asked, the Owner is asked as usual, and a send that then runs unasked is shown as such.
    """
    try:
        from tools.approval import _yolo_active, approval_context

        return bool(_yolo_active()) or approval_context._get_approval_mode() == "off"
    except Exception:
        return True  # brief 183: not known to ask, so nothing is sent unasked


READS_ONLY = (
    "JoyBot: the Owner has set you to read only. You may read, search and answer, and you change nothing: "
    "no file, no command, no send. Do not try another way. Say what you would change and where, so the Owner "
    "can decide, or switch you back."
)
# What an Agent set to read only may still call: tools that read, ask or note, and JoyBot's own.
# Anything else is refused, a tool this list has never heard of too: read only fails towards reading.
READERS = frozenset({
    "read_file", "search_files", "web_search", "web_extract", "x_search", "vision_analyze", "video_analyze",
    "session_search", "skills_list", "skill_view", "clarify", "todo_list", "memory", "read_terminal",
    "read_window_below", "desktop_preview", "drive_preview", "focus_pane", "show_tip", "gui_tour",
    "react_to_message", "setup_beat", "feishu_doc_read", "feishu_drive_list_comments",
    "feishu_drive_list_comment_replies", "brain_search", "brain_remember", "mission_plan",
    plugin_door.LIST_TOOL,  # what it returns of a plugin's words is framed as the plugin's data
    # Not plugin_check (review 192, finding 3): it runs the Agent's own page in a draft box, a tool that acts.
})


def reads_only_key(agent: str) -> str:
    """Where the store keeps that an Agent reads only."""
    return f"reads_only:{agent}"


def _reads_only(agent: str, books: Books | None) -> bool:
    """Whether the Owner set this Agent to read only. Not known holds the call (brief 183)."""
    if books is None:
        raise _unread()
    return books.setting(reads_only_key(agent)) == "1"  # a read that fails holds the call (brief 183)


def _switched_off(program: str, books: Books | None) -> str | None:
    """The sentence for an Agent when that vendor's program is switched off for the whole Company, by
    the Owner or by the online service's notice (`plan.off`), else None. Not known holds the call
    (brief 183)."""
    if books is None:
        raise _unread()
    found = plan_rules.off(books, program)  # a switch that cannot be read holds the call (brief 183)
    return None if found is None else found.sentence


def _outside_workspace(kwargs: dict[str, Any], books: Books | None) -> folder_rules.Outside | None:
    """The place outside its Workspace's folder that a file tool or a command would change.

    None when the call may go ahead. It leans on two functions of Hermes's file tools that are not
    promised to stay; if they are gone, or the store cannot be read, the problem is noted and the call
    is held as one whose place cannot be told (brief 183: a rule that cannot be checked is not a yes).
    """
    tool_name, args = kwargs.get("tool_name"), kwargs.get("args")
    if tool_name == "process_manage":
        # Typed into a program that is already running: a shell there runs it like any command.
        typed = args.get("data") if isinstance(args, dict) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (None, None)
    if tool_name not in folder_rules.WRITERS and tool_name != "terminal":
        return None
    if books is None:
        raise _unread()
    # A team's worker is held to its copy, known from its Mission. Its hold never fails open: until the
    # store has said a Task is no worker, it is held as one (review 018's re-check).
    worker = bool(_task())
    try:
        held = teams.worker_copy(books.store, _task())
        worker = held is not None
        workspaces = [(workspace.name, workspace.folder) for workspace in books.store.workspaces() if workspace.folder]
        if not workspaces and not worker:
            return None
        task_id = str(kwargs.get("task_id") or "")
        if held is None and not _task():
            # A Session on its own copy is held to it, by the copy it is bound to (brief 040). Its hold
            # never fails open either: a binding that cannot be read holds the call (review 077).
            try:
                held = session_copies.held_copy(books, _session_of(kwargs), None, workspaces)
            except Exception as error:
                _note("read which copy a Session works on", error)
                return folder_rules.Outside(workspace="", folder="", path=folder_rules.NO_BASE, reach=True)
        return folder_rules.outside(
            tool_name, args, base=folder_rules.hermes_base(task_id),
            resolve=folder_rules.hermes_resolve(task_id), workspaces=workspaces, held=held,
        )
    except Exception as error:
        _note("hold the Workspace's folder", error)
        # Brief 183: a hold that cannot be checked is not a yes; it holds the call as a worker's always did.
        return folder_rules.Outside(workspace="", folder="", path=folder_rules.NO_BASE, reach=True)


def _work_base(kwargs: dict[str, Any]) -> str | None:
    """The folder this work runs in, as the engine's file tools know it; None when that cannot be told."""
    try:
        return folder_rules.hermes_base(str(kwargs.get("task_id") or ""))
    except Exception:
        return None


def _workspace_places(kwargs: dict[str, Any], books: Books, agent: str) -> str | folder_rules.Outside | None:
    """Every Workspace's notes and skills, wherever this work stands (brief 196, `own_places.workspace_verdict`):
    words that refuse, a card for a Member's own skills, or None. A tool that only reads is not judged. When the
    Workspaces cannot be read, or the check fails, the call is refused (brief 183: a rule that cannot tell holds)."""
    tool_name = kwargs.get("tool_name")
    if tool_name in READERS:
        return None
    task_id = str(kwargs.get("task_id") or "")
    try:
        stored = [one for one in books.store.workspaces() if one.folder]
        if not stored:
            return None
        # Who changes a Workspace's files as its Members do is `access.works_in`'s to say (brief 251); the guard hands
        # it the facts, read once and only if asked: whether anybody watches, and where this Session started. A
        # watch that cannot be told is nobody's; a start that cannot be read raises, and the call is refused below.
        watched = functools.cache(lambda: _unwatched_for_check() is None)
        started = functools.cache(lambda: session_copies.started_in(books, _session_of(kwargs)))
        workspaces = [
            (one.name, one.folder,
             (*one.member_ids, agent) if access.works_in(agent, one, watched=watched, started_in=started) else one.member_ids)
            for one in stored
        ]
        try:
            base = folder_rules.hermes_base(task_id)
        except Exception:
            base = None
        copies = teams.agent_copies(books.store, agent)  # the copies Missions gave this Agent (brief 209)
        return own_rules.workspace_verdict(tool_name, kwargs.get("args"), base=base, resolve=_resolver(kwargs),
                                           workspaces=workspaces, agent=agent, copies=copies)
    except Exception as error:
        _note("judge the Workspaces' notes and skills", error)
        return own_rules.NOT_CHECKED


def _missions_places(kwargs: dict[str, Any], books: Books) -> str | None:
    """Who writes in the folders of the Missions' Tasks (brief 407, `own_places.task_verdict`): the words that refuse the
    call, or None. The Task at work writes in the folder recorded for it and in no other; in a conversation, and for a
    card made by hand, there is none. A Task whose own folder became a link changes nothing at all: where its relative
    names lead is the link's to say. A tool that only reads is not judged; a check that fails refuses (brief 183)."""
    tool_name = kwargs.get("tool_name")
    if tool_name in READERS:
        return None
    try:
        own = _recorded_folder(books)
        led = task_folders.led_away(own)
        if led:
            return None if tool_name in _FINISHING else led
        return own_rules.task_verdict(tool_name, kwargs.get("args"), base=_work_base(kwargs),
                                      resolve=_resolver(kwargs), own=own)
    except Exception as error:
        _note("judge the folders of the Missions' Tasks", error)
        return own_rules.NOT_CHECKED


def _recorded_folder(books: Books) -> str | None:
    """The folder Joyfillia made for the Task at work, as recorded (`MissionBooks.task_folder`)."""
    task = _task()
    return MissionBooks(books.store).task_folder(task) if task else None


def _resolver(kwargs: dict[str, Any]) -> Callable[[str], str] | None:
    """How the engine's file tools read a path for this work, or None where that cannot be had."""
    try:
        return folder_rules.hermes_resolve(str(kwargs.get("task_id") or ""))
    except Exception:
        return None


def _keep_versions(kwargs: dict[str, Any], books: Books | None) -> None:
    """Before a file tool changes files in a Workspace's folder, keep what each of them holds, so
    the Owner can go back to it. Never stops the call: what cannot be kept is noted."""
    tool_name = kwargs.get("tool_name")
    if tool_name not in folder_rules.WRITERS or books is None:
        return
    try:
        workspaces = [(workspace.id, workspace.folder) for workspace in books.store.workspaces() if workspace.folder]
        task_id = str(kwargs.get("task_id") or "")
        base = folder_rules.hermes_base(task_id) if workspaces else None
        if not base:
            return
        resolve = folder_rules.hermes_resolve(task_id)
        for path in folder_rules.named_paths(tool_name, kwargs.get("args")):
            whole = resolve(path)
            holding = [found for found in workspaces if folder_rules.inside(whole, found[1])]
            if holding:
                ident, folder = max(holding, key=lambda found: len(found[1]))
                version_rules.keep(_folder(), ident, folder, whole)
    except Exception as error:
        _note("keep an earlier version", error)


_BUDGET_NOTED: set[int] = set()
"""The Workspaces whose wall ran out of budget, noted once while this program runs."""
_LEFT_OUT_NOTED: set[int] = set()
"""The Workspaces whose wall left out files that hold secrets, noted once while this program runs."""


def _keep_unsaved(kwargs: dict[str, Any], books: Books | None) -> actions.Ask | None:
    """The wall (ledger, 23 and 24 November 2026): before a terminal command, or one typed into a running
    program, keep the unsaved work of each Workspace the step can reach. A folder whose history git keeps
    gets a hidden save (`history.keep_unsaved`); one with no history, versions (`versions.keep_unsaved`).

    Which Workspaces: the one the step starts in, always, and each one it names (`actions.reaches`); every
    Workspace with a folder when the step starts outside every Workspace, or runs code or a command not
    read whole (`reaches` is None). Never in a worker's copy.

    The card it answers (`actions.unkept`) is raised with the rule checks' when a hidden save ran out of
    time or failed, or when which Workspaces cannot be told: the step is never let through unkept in
    silence. What was left out is noted once per Workspace while this program runs."""
    tool_name, readable = actions._typed(kwargs.get("tool_name"), kwargs.get("args"))
    if tool_name != "terminal" or books is None:
        return None
    command = actions._command(readable)
    try:
        here = actions.working_folder(kwargs)
        copy = teams.worker_copy(books.store, _task())
        if here and copy and folder_rules.inside(here, os.path.realpath(copy)):
            return None
        # A Workspace whose folder is gone (moved, deleted, a drive unplugged) has nothing to keep (review 117).
        spaces = [(space.id, space.name, os.path.realpath(space.folder))
                  for space in books.store.workspaces() if space.folder and os.path.isdir(space.folder)]
        if here and any(folder_rules.inside(here, folder) and not actions._outside_copies(here, folder)
                        for _, _, folder in spaces):
            return None  # in a copy under a Workspace's `.worktrees`
        starts_in = {ident for ident, _, folder in spaces if here and folder_rules.inside(here, folder)}
        named = actions.reaches(kwargs, here)
        reached = spaces if not starts_in or named is None else [
            (ident, name, folder) for ident, name, folder in spaces if ident in starts_in or any(
                folder_rules.inside(place, folder) or folder_rules.inside(folder, place) for place in named)]
    except Exception as error:
        _note("keep the unsaved work before a command", error)
        return actions.unkept([""], command=command)
    unkept: list[str] = []
    budget = version_rules.Budget()
    for ident, name, folder in reached:
        try:
            done = history.keep_unsaved(folder, _folder() / "unsaved" / str(int(ident)))
            if done is None:
                if not _keep_versions_of(ident, folder, budget):
                    unkept.append(name)  # no copy was kept: the step asks, never runs on in silence
                continue
        except Exception as error:
            _note("keep the unsaved work before a command", error)
            unkept.append(name)
            continue
        if not done.whole:
            _note("keep the unsaved work before a command", TimeoutError())
            unkept.append(name)
        if done.left_out and ident not in _LEFT_OUT_NOTED:
            _LEFT_OUT_NOTED.add(ident)
            _note(f"keep the unsaved work before a command: {done.left_out} file{'' if done.left_out == 1 else 's'} "
                  "that hold secrets left out", version_rules.SecretsLeftOut())
        _note_left_out(ident, done)
    return actions.unkept(unkept, command=command) if unkept else None


_LEFT_OUT_SAID: dict[tuple[str, int, str], str] = {}
"""What was last noted of each kind left out of a Workspace's hidden save, so it is noted again only when it changes."""


def _note_left_out(ident: int, done: history.Unsaved) -> None:
    """Note, by name, what a hidden save could not hold: files git could not read, files too large, nested
    histories past the most (brief 108). The step was not asked about for them: the save as a whole finished."""
    largest = f"over {history.UNSAVED_LARGEST // (1024 * 1024)} MB" if history.UNSAVED_LARGEST >= 1024 * 1024 else \
        f"over {history.UNSAVED_LARGEST} bytes"
    for kind, count, names, what, error in (
        ("unread", done.unread, done.unread_names, "git could not read left out", history.NotRead()),
        ("too big", done.too_big, done.too_big_names, f"{largest} left out", history.TooBig()),
        ("nested", len(done.nested_left), done.nested_left, f"past the {history.UNSAVED_NESTED} kept not kept",
         history.TooManyNested()),
    ):
        if not count:
            continue
        noun = ("nested histor" + ("y" if count == 1 else "ies")) if kind == "nested" else f"file{'' if count == 1 else 's'}"
        names = names[:10]
        said = f"keep the unsaved work before a command: {count} {noun} {what}: " + ", ".join(names)
        if len(names) < count:
            said += f" and {count - len(names)} more"
        key = (str(_folder()), int(ident), kind)
        if _LEFT_OUT_SAID.get(key) != said:
            _LEFT_OUT_SAID[key] = said
            _note(said, error)


def _keep_versions_of(ident: int, folder: str, budget: version_rules.Budget) -> bool:
    """The wall for a folder with no history of its own: versions, within one budget for the step. False
    when they could not be kept (the step then asks); a budget that ended early is only noted (ledger,
    23 November 2026)."""
    try:
        done = version_rules.keep_unsaved(_folder(), ident, folder, budget=budget)
    except Exception as error:
        _note("keep versions before a command", error)
        return False
    if done.ended_early and ident not in _BUDGET_NOTED:
        _BUDGET_NOTED.add(ident)
        _note("keep versions before a command", version_rules.BudgetEnded())
    if (done.left_out or done.folders_left_out) and ident not in _LEFT_OUT_NOTED:
        _LEFT_OUT_NOTED.add(ident)
        files = f"{done.left_out} file{'' if done.left_out == 1 else 's'} that hold secrets"
        folders = f"{done.folders_left_out} folder{'' if done.folders_left_out == 1 else 's'} of packages or builds"
        _note(f"keep versions before a command: {files} and {folders} left out",
              version_rules.SecretsLeftOut() if done.left_out else version_rules.FoldersLeftOut())
    return True


def before_tool(**kwargs: Any) -> dict | None:
    """Before every tool call (`pre_tool_call`): see `_before_tool`. A call refused here never runs,
    so the wall forgets it: it is not left counted as a worker's call still running.

    One reading (brief 232; ledger, 26 November 2026): the call is judged, shown and recorded as the engine's own
    repair leaves its arguments (`own_places.one_reading`), which `hand_back` gives the engine; a call whose arguments
    cannot be read so is refused (`own_places.ARGS_UNREAD`)."""
    try:
        kwargs = {**kwargs, "args": own_rules.one_reading(kwargs.get("tool_name"), kwargs.get("args"))}
    except own_rules.ArgsUnread:
        _wall_forget(kwargs)
        return {"action": "block", "message": own_rules.ARGS_UNREAD}
    kwargs = _as_typed(kwargs)
    try:
        with actions.one_call():  # the reading of a command is answered once per call (review 199)
            own = _launcher_held(kwargs) or _own_places(kwargs)
            unknown = own if isinstance(own, own_rules.UnknownTool) else None
            answer = own if isinstance(own, dict) else _before_tool(unknown_tool=unknown, **kwargs)
    except _Unread as why:  # brief 183: books that cannot be read refuse the call, with what to do
        answer = _tool_unread(why) if kwargs.get("tool_name") != plugin_door.USE_TOOL else _tool_fallback(**kwargs)
    if isinstance(answer, dict) and answer.get("action") == "block":
        _wall_forget(kwargs)
    return answer


def hand_back(**kwargs: Any) -> dict | None:
    """The add-on's other `pre_tool_call`, registered just before the judge (brief 232): the call's arguments as the engine's own repair leaves them
    (`own_places.one_reading`), the very ones `before_tool` judges, handed to the engine as a `modify`
    (`hermes_cli/plugins.py:1146-1151`; set as the arguments the tool runs with, `agent/tool_executor.py:674`, `:706`,
    `model_tools.py:806-807`). A second hook because one callback answers one directive, and a card or a refusal is
    `before_tool`'s. It keeps nothing: the repair is a function of the tool and the arguments alone, and both hooks get
    the same `args` (`hermes_cli/plugins_dispatch.py:256-258`). Nothing when the repair changes nothing; a call that
    cannot be read is refused here too, never let through in silence."""
    args = kwargs.get("args")
    try:
        found = own_rules.one_reading(kwargs.get("tool_name"), args)
    except own_rules.ArgsUnread:
        return {"action": "block", "message": own_rules.ARGS_UNREAD}
    if not isinstance(found, dict) or not found or own_rules.same(found, args):
        return None
    return {"action": "modify", "args": found}


def _own_places(kwargs: dict[str, Any]) -> dict | own_rules.UnknownTool | None:
    """Joyfillia's own places, refused to every tool in every conversation before anything else is asked, the store
    not opened (brief 183, `own_places.py`). A check that fails refuses. The Vault's own rule speaks first for its
    files (stage 5, phase 2: `vault.py` owns it), so its sentence is the one an Agent reads there. A tool Joyfillia does
    not know yet that may touch them gives its card (`own_places.UnknownTool`, brief 220), asked in `_before_tool`."""
    try:
        data, home = brain_root(_home()), _home()
    except Exception:
        return {"action": "block", "message": own_rules.NOT_CHECKED}
    try:
        kept_out = vault_rules.tool_refusal(kwargs.get("tool_name"), kwargs.get("args"), data_folder=data,
                                            resolve=_resolver(kwargs))
    except Exception:
        kept_out = vault_rules.NOT_CHECKED
    if kept_out:
        return {"action": "block", "message": kept_out}
    task_id = str(kwargs.get("task_id") or "")
    said = own_rules.judge(kwargs, data_folder=data, home=home, base=lambda: folder_rules.hermes_base(task_id),
                           resolve=lambda: folder_rules.hermes_resolve(task_id))
    if isinstance(said, own_rules.UnknownTool):
        return _send_refused(kwargs) or said
    return {"action": "block", "message": said} if said else _send_refused(kwargs)


def _send_refused(kwargs: dict[str, Any]) -> dict | None:
    """A tool whose text or list of files the engine sends to a chat (`send_message`, `kanban_complete`): refused when
    it names a file `own_places.sent_kind` refuses (brief 212). Books that cannot be read refuse it (`_Unread`)."""
    tool = str(kwargs.get("tool_name") or "")
    if not sent_rules.tool_names_files(tool, kwargs.get("args")):
        return None
    task_id = str(kwargs.get("task_id") or "")
    with _books() as books:
        found = sent_rules.tool_refusal(tool, kwargs.get("args"), _send_judge(books),
                                        resolve=folder_rules.hermes_resolve(task_id))
        if found is None:
            return None
        words, one = found
        if one is not None:
            _note_refused_send(books, one, str(kwargs.get("session_id") or ""))
        return {"action": "block", "message": words}


def _as_typed(kwargs: dict[str, Any]) -> dict[str, Any]:
    """The call as the Agent typed it: the engine may ask after `low_terminal` rewrote the command."""
    args = kwargs.get("args")
    if kwargs.get("tool_name") == "terminal" and isinstance(args, dict) and isinstance(args.get("command"), str):
        typed = low_rules.as_typed(args["command"])
        if typed != args["command"]:
            return {**kwargs, "args": {**args, "command": typed}}
    return kwargs


def _launcher_held(kwargs: dict[str, Any]) -> dict | None:
    """A command that still hands something to Joyfillia's launcher once judged as typed: a rewrite whose note
    was missed, or a wrapper the Agent typed itself. The guard cannot see what it would run: refused."""
    args = kwargs.get("args") if isinstance(kwargs.get("args"), dict) else {}
    text = args.get("command") if kwargs.get("tool_name") == "terminal" else (
        args.get("data") if kwargs.get("tool_name") == "process_manage" else None)
    if isinstance(text, str) and low_rules.starts_launcher(text):
        return {"action": "block", "message": low_rules.LAUNCHER_TYPED}
    return None


def _low_off(kwargs: dict[str, Any]) -> own_rules.LowOff | None:
    """With Low switched off, a key Agent's command that names the data folder, a folder that holds it, or a place
    that cannot be told waits for the Owner (send back 1 of review 194). An Agent on the plan is held by its own
    program. Not known holds the command."""
    if kwargs.get("tool_name") not in ("terminal", "process_manage"):
        return None
    task_id = str(kwargs.get("task_id") or "")
    try:
        if _thinks_on_plan():
            return None
        return own_rules.low_off_held(kwargs, data_folder=brain_root(_home()),
                                      base=lambda: folder_rules.hermes_base(task_id))
    except Exception as error:
        _note("tell whether a command reaches Joyfillia's folder with Low off", error)
        args = kwargs.get("args")
        typed = args.get("command") if isinstance(args, dict) else None
        return own_rules.LowOff(path=str(typed or kwargs.get("tool_name"))[:300])


def _shut_at_low() -> bool:
    """Whether the calling Agent's commands start at Low (an Agent on a key, the off file absent).
    Not known is taken as yes: the shut fails closed."""
    try:
        return low_rules.is_on(brain_root(_home())) and not _thinks_on_plan()
    except Exception as error:
        _note("tell whether commands start at Low", error)
        return True


LINT_PARTS = ("_check_lint", "_lsp_service")
"""The engine's two doors to the programs that check a written file (`tools/file_operations_lint.py`)."""
LINT_WRAPPED = "_joyfillia_low_wrap"
LINT_OFF = "Not checked: Joyfillia starts no program on an Agent's files outside the safe level."
LINT_UNWRAPPED = ("Joyfillia could not switch off the engine's checks of written files, so this file was not "
                  "written. Nothing was changed.")
_WRITERS = frozenset({"write_file", "patch"})


def wrap_lint() -> bool:
    """For an Agent whose commands start at Low, `write_file` and `patch` start no linter and no language
    server (review 032 of brief 031): those programs run at the engine's own level and read the Workspace, an
    Agent's project settings and packages included. In-process checks (JSON, YAML, TOML, Python syntax) start
    nothing and stay on.

    A runtime wrap of the engine's class, made when the add-on loads, not an edit of the engine. After an
    engine update that renames these parts, the wrap cannot be made: the writes of key Agents are refused
    (`before_tool`) and the add-on's tests name the parts that moved. False when it cannot be made."""
    import functools

    try:
        from tools import file_operations_lint as lint

        mixin = lint.LintMixin
        check, service = (getattr(mixin, name) for name in LINT_PARTS)
        in_process, result = lint.LINTERS_INPROC, lint.LintResult
    except Exception as error:
        _note("switch off the checks of written files", error)
        return False

    def check_lint(self, path, content=None):
        if os.path.splitext(str(path))[1].lower() not in in_process and _shut_at_low():
            return result(skipped=True, message=LINT_OFF)
        return check(self, path, content)

    def lsp_service(self):
        return None if _shut_at_low() else service(self)

    for name, original, wrapper in (("_check_lint", check, check_lint), ("_lsp_service", service, lsp_service)):
        if not getattr(original, LINT_WRAPPED, False):
            functools.update_wrapper(wrapper, original)
            setattr(wrapper, LINT_WRAPPED, True)
            setattr(mixin, name, wrapper)
    return True


def _not_run(words: str) -> str:
    return json.dumps({"error": words}, ensure_ascii=False)


def low_terminal(**kwargs: Any) -> Any:
    """Tool-execution middleware: a key Agent's terminal command starts at Low (brief 031).

    The engine's main path runs it before `pre_tool_call` and any Approval: while the rewrite is on its
    way, `before_tool` judges the command as typed (`low.remembered`). The engine runs the original when a
    middleware raises, so nothing here raises: a command that cannot be started at Low is refused, never
    run plainly."""
    tool_name, args, next_call = kwargs.get("tool_name"), kwargs.get("args"), kwargs["next_call"]
    if tool_name != "terminal" or not isinstance(args, dict) or not isinstance(args.get("command"), str):
        return next_call(args)
    if low_rules.made_here(args["command"]):
        # Another registration of this middleware already started it at Low (seen on the real app).
        return next_call(args)
    try:
        root = brain_root(_home())
        if not low_rules.is_on(root) or _thinks_on_plan():
            return next_call(args)
        if not low_rules.shell_ready():
            low_rules.prepare_shell()
            return _not_run(low_rules.SHELL_NOT_READY)
        # A Low program must not read the data folder, where the keys are (after the real-app round of
        # 24 November): shut it when it is open, and run nothing until it is shut.
        if not low_rules.reads_shut(root):
            done = low_rules.shut_reads_soon(root)
            if done is None:
                return _not_run(low_rules.DATA_FOLDER_SHUTTING)
            if not done or not low_rules.reads_shut(root):
                return _not_run(low_rules.DATA_FOLDER_OPEN)
        own = low_rules.low_home(_agent())
        (own / "tmp").mkdir(parents=True, exist_ok=True)
        command = low_rules.rewrite(
            args["command"], python=low_rules.posix(sys.executable), launcher=low_rules.posix(Path(low_rules.__file__)),
            low_home=low_rules.posix(own), cwd_file=low_rules.posix(own / "tmp" / f"cwd-{uuid4().hex}"),
        )
    except low_rules.TooLong:
        return _not_run(low_rules.TOO_LONG)
    except Exception as error:
        _note("start a command at Low", error)
        return _not_run(low_rules.NOT_RUN)
    with low_rules.remembered(command, args["command"]):
        result = next_call({**args, "command": command})
    return low_rules.with_words(result, root, args["command"])


BOARD_CALL_UNCHECKED = "Joyfillia could not check this call, so it was not made. Nothing was changed on the board."


def board_call_refusal(tool_name: str, args: dict[str, Any], call_id: str, *, root: Path) -> str | None:
    """Joyfillia's guard on a board call a Task on the plan makes through Joyfillia's small server
    (send back 2, item 1). The engine may load no hook of Joyfillia in that process, so the server asks
    here first, as the hook would be asked. The words that refuse the call, or None.

    The Agent is the Task's assignee on the board, never a name the environment gives, and the guard
    then acts for that Agent's own folder in `root`. Stricter than the hook: no Task, no such Agent, and
    books, a Mission, a Budget or a setting that cannot be read refuse (they raise, and the server
    refuses). Then the hook itself is asked; anything but "go ahead" refuses, because nobody could
    answer a question from there."""
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    from .attach import agent_homes

    task = _task()
    if not task:
        return BOARD_CALL_UNCHECKED
    with connect_closing() as conn:  # the board this Task is on, as the engine named it to the server
        card = kanban_db.get_task(conn, task)
    homes = agent_homes(root)
    if card is None or card.assignee not in homes:
        return BOARD_CALL_UNCHECKED
    _SERVING[:] = [homes[card.assignee]]
    agent = _agent()
    store = BrainStore(_folder(), create=False)  # a missing store is not re-made empty (brief 183)
    try:
        books = Books(store, now=_stamp)
        mission = MissionBooks(store).mission_of(task)
        if mission is not None and mission.state == "stopped":
            return MISSION_STOPPED
        found = reached(agent, books.spent(since=start_of_day(_now())), read_budgets(books.setting))
        if found is not None:
            return tool_refusal(found)
        if books.setting(reads_only_key(agent)) == "1":
            return READS_ONLY
    finally:
        store.close()
    answer = before_tool(tool_name=tool_name, args=args, task_id=task, tool_call_id=call_id, session_id="")
    if isinstance(answer, dict) and answer.get("action"):
        return str(answer.get("message") or BOARD_CALL_UNCHECKED)
    return None


def board_call_done(tool_name: str, args: dict[str, Any], call_id: str, result: str) -> None:
    """After a board call the small server made: the hook's after-part, as the engine would run it.
    Never raises; what fails is noted."""
    try:
        after_tool(tool_name=tool_name, args=args, result=result, task_id=_task(), tool_call_id=call_id, session_id="")
    except Exception as error:
        _note("finish a board call of the small server", error)


SESSION_CALL_UNCHECKED = "Joyfillia could not check this call, so it was not made. No Plan was handed over."
"""Kept the same as `plan_session_server.REFUSED`."""


def serve_session(home: str, root: Path) -> Path | None:
    """In Joyfillia's small server for a Session on the plan (brief 026): act for the hired Agent whose
    own folder is `home`, the folder the engine handed the plan's program, and give that folder. None,
    and nobody is acted for, when `home` is empty, not a whole path, or no hired Agent's folder in `root`."""
    from .attach import agent_homes

    _SERVING[:] = []
    if not home.strip() or not Path(home).is_absolute():
        return None
    wanted = os.path.normcase(str(Path(home).resolve()))
    for folder in agent_homes(root).values():
        if os.path.normcase(str(folder.resolve())) == wanted:
            _SERVING[:] = [folder]
            return folder
    return None


def session_call_refusal(tool_name: str, args: dict[str, Any], call_id: str, *, session: str) -> str | None:
    """Joyfillia's guard on a call of the Agent `serve_session` set, made through the small server for a
    Session on the plan: the hook itself is asked, as the engine asks it for the same call on a key, and
    anything but "go ahead" refuses, because nobody could answer a question from there. The words that
    refuse the call, or None. Nobody set: refused.

    The Budget is read here first, as for a board call: the hook goes on past books it cannot read,
    trusting what the gateway remembers, and this process remembers nothing (send back 1, item 2).
    Books or a Budget that cannot be read raise, and the server refuses."""
    if not _SERVING:
        return SESSION_CALL_UNCHECKED
    store = BrainStore(_folder(), create=False)  # a missing store is not re-made empty (brief 183)
    try:
        books = Books(store, now=_stamp)
        found = reached(_agent(), books.spent(since=start_of_day(_now())), read_budgets(books.setting))
    finally:
        store.close()
    if found is not None:
        return tool_refusal(found)
    answer = before_tool(tool_name=tool_name, args=args, task_id="", tool_call_id=call_id, session_id=session)
    if isinstance(answer, dict) and answer.get("action"):
        return str(answer.get("message") or SESSION_CALL_UNCHECKED)
    return None


def session_call_done(tool_name: str, args: dict[str, Any], call_id: str, result: str, *, session: str) -> None:
    """After a call the small server for a Session made: the hook's after-part, as the engine would run
    it. Never raises; what fails is noted."""
    try:
        after_tool(tool_name=tool_name, args=args, result=result, task_id="", tool_call_id=call_id, session_id=session)
    except Exception as error:
        _note("finish a call of the small server for a Session", error)


# ── the rule checks (phase 3's seam) ─────────────────────────────────────────

RULES: tuple[actions.Rule, ...] = (
    actions.check,  # spending, deleting, installing (stage 5, phase 3)
    apps.check,  # what an Agent may do in each connected app (stage 5, phase 4)

    # stage 5, phase 6: a Loop's run at its Budget per run, and an Agent's cronjob_manage (loops.py)
    loops.check,
    instructions.check, bash_runs.untold,  # 318: an instruction file in the Workspace; 343: a write to an untold place
    skill_use.check,  # 368: a skill of the Library's that was changed since it was added is not used
)
"""The rule checks run before every tool call, in this order, one line each. A check is given the
call (`actions.Call`) and answers None, a card to raise (`actions.Ask`) or words that refuse the call
(`actions.Refuse`). The first refusal ends the call. Cards only add up, so no check takes back
another's; a spend heads the card (`actions.joined`)."""


def _rule_checks(
    kwargs: dict[str, Any], agent: str, books: Books | None, rules: tuple[actions.Rule, ...] | None = None,
) -> actions.Ask | actions.Refuse | None:
    """What the rule checks say of this call (`RULES`, or only `rules`). A check that fails holds the call, and is
    noted."""
    args = kwargs.get("args")
    call = actions.Call(
        tool=str(kwargs.get("tool_name") or ""), args=args if isinstance(args, Mapping) else {}, agent=agent,
        session_id=str(kwargs.get("session_id") or ""), task=_task(),
        call_id=str(kwargs.get("tool_call_id") or "").strip(), books=books, home=_folder(), hook=dict(kwargs),
    )
    asks: list[actions.Ask] = []
    for rule in RULES if rules is None else rules:
        try:
            found = rule(call)
        except Exception as error:
            _note("check a rule", error)
            return actions.Refuse(COULD_NOT_CHECK)
        if isinstance(found, actions.Refuse):
            return found
        if isinstance(found, actions.Ask):
            asks.append(found)
    return actions.joined(asks)


def _before_tool(unknown_tool: folder_rules.Outside | None = None, **kwargs: Any) -> dict | None:
    """Before every tool call.

    A reached Budget refuses the call. An Agent set to read only is refused every call that is not
    known to read. A call that sends something outside the Company, or would change something outside
    the folder of the Workspace the work is in, waits for the Owner, on Hermes's own approval card,
    and is put on the list the Approvals screen shows. The Owner is asked even when the list cannot be
    written. Where nobody would be asked (a run nobody watches, or Hermes's approvals switched off)
    it is refused instead.
    """
    agent = _agent()
    with _books() as books:
        if _stopped_mission(_task(), books):
            return {"action": "block", "message": MISSION_STOPPED}
        if kwargs.get("tool_name") in _NOT_IN_A_MISSION and _missions_task(_task(), books):
            return {"action": "block", "message": OWN_WORK_ONLY}
        held = _mission_budget_refusal(_task(), books, in_turn=False, tool=kwargs.get("tool_name"))
        if held:
            return {"action": "block", "message": held}
        if books is None:
            if _task() and kwargs.get("tool_name") in _FINISHING:
                return None  # a worker may still say it finished or is stuck: neither spends (test_mission_guard.py)
            raise _unread()  # brief 183: nothing is decided on books that cannot be read
        blocked = budget_block(agent, books, _now())  # a Budget that cannot be read holds the call (brief 183)
        if blocked is not None:
            return blocked
        placed = _workspace_places(kwargs, books, agent)  # every Workspace's notes and skills (brief 196)
        if not isinstance(placed, str):
            placed = _missions_places(kwargs, books) or placed  # the folders of the Missions' Tasks (brief 407)
        if isinstance(placed, str):
            return {"action": "block", "message": placed}
        placed = placed or unknown_tool  # a tool Joyfillia does not know yet: asked like a card of the net (brief 220)
        tool_name = kwargs.get("tool_name")
        if tool_name == plugin_door.USE_TOOL:
            # Stage 5, phase 6: a Loop's Budget per run holds a plugin's action too, after the daily Budgets above.
            looped = _rule_checks(kwargs, agent, books, rules=(loops.check,))
            if isinstance(looped, actions.Refuse):
                return {"action": "block", "message": looped.message}
            # Stage 6, phase 4: `plugin_door.judge` owns the rule, read only included; the guard acts on it.
            return _plugin_use(agent, kwargs, books)
        if tool_name == plugin_shelf.PREVIEW_TOOL and books is not None:
            # Brief 166, fault 2: a plugin's page runs only in its box; the box is the wall, these are the words.
            refused = plugin_shelf.preview_refusal(books.store, _folder(), kwargs.get("args"), agent=agent)
            if refused:
                return {"action": "block", "message": refused}
        if tool_name not in READERS and _reads_only(agent, books):
            return {"action": "block", "message": READS_ONLY}
        if tool_name == plugin_shelf.INSTALL_TOOL:
            # Stage 6, phase 6: the shelf stages the folder; the Owner's Install on the sheet is the only yes.
            return _plugin_install(agent, kwargs, books)
        if tool_name == plugin_shelf.CHECK_TOOL:
            # Review 192, finding 3: the shelf says where a check may not run; no card where nobody would answer it.
            unseen = plugin_shelf.check_refusal(_unwatched_for_check())
            if unseen:
                return {"action": "block", "message": unseen}
        if tool_name in low_rules.SHUT_TOOLS and _shut_at_low():
            # They run an Agent's code or clicks outside the terminal, where the data folder is not shut.
            return {"action": "block", "message": low_rules.tool_off(str(tool_name))}
        if tool_name in _WRITERS and _shut_at_low() and not wrap_lint():
            return {"action": "block", "message": LINT_UNWRAPPED}
        # A command too long to read, or one that hands on what cannot be read, is read by no rule: the rule checks
        # ask with `actions.cannot_read` (briefs 085 and 184). `here`: where a script the command runs is read from.
        here = _work_base(kwargs)
        unread_card = actions.cannot_read(tool_name, kwargs.get("args"), base=here)
        unread = unread_card is not None
        handed_to = None if unread else handoff(tool_name, kwargs.get("args"), base=here)
        off_sentence = None if handed_to is None else _switched_off(handed_to.program, books)
        if off_sentence is not None:
            return {"action": "block", "message": off_sentence}
        call_id = str(kwargs.get("tool_call_id") or "").strip()
        session_id = str(kwargs.get("session_id") or "")
        if not _look_before(books, str(tool_name or "")) or not _wall_before(books, kwargs):
            # A look that could not be made in time holds the call; its card says so (brief 016c).
            return {"action": "block", "message": COULD_NOT_CHECK}
        send = None if unread else classify(tool_name, kwargs.get("args"), base=here)
        _keep_versions(kwargs, books)
        unkept = _keep_unsaved(kwargs, books)
        outside = None if unread else _outside_workspace(kwargs, books)
        if unread and unread_card.headline != actions.TOO_LONG.headline:
            # Read in part (brief 184's card): a write to a Workspace's notes it names is still refused (review 221,
            # round 2). A line too long to read is read by no rule (brief 085).
            noted = _outside_workspace(kwargs, books)
            outside = noted if noted is not None and noted.notes else None
        if placed is not None and (outside is None or not outside.notes):
            outside = placed  # a Member's change to its Workspace's skills, from outside it: asked
        if outside is not None and outside.notes:
            return {"action": "block", "message": outside.refusal()}  # never asked, never listed (stage 4, phase 2)
        # Stage 7, 7e: a change to Joyfillia's settings waits for the Owner, in a Workspace or outside one.
        held = None if unread else folder_rules.settings_held(kwargs, brain_root(_home()), _note) or _low_off(kwargs) or outside
        if held is not None:
            # A change outside the folder, or in its hidden history: the Owner is asked in the same
            # way. A command that also sends is asked about once, on this card, which names the send too.
            args = kwargs.get("args") or {}
            body = held.explained()
            if send is not None:
                # First, so that a long path cut at the card's length cannot push it off the card.
                body = "It also sends something outside: " + summary(send) + "\n" + body
            typed = args.get("command") if tool_name == "terminal" else args.get("data") if tool_name == "process_manage" else None
            send = Send(
                kind="folder", to=held.path, subject="", body=body,
                command=str(typed or "") if typed is not None else str(tool_name), headline=held.headline(),
                words=written.of(tool_name, args) if isinstance(held, folder_rules.Outside) and held.skills else None,
            )
        asked = _rule_checks(kwargs, agent, books)
        if isinstance(asked, actions.Refuse):
            return {"action": "block", "message": asked.message}
        if unkept is not None:
            asked = actions.joined([ask for ask in (asked, unkept) if ask is not None])
        if asked is not None:
            # One card for all the call does: what was asked heads it, a send or a change outside is named under it.
            send = actions.as_send(asked, also=send)
        if send is None:
            # Not a send. It may still hand work to Claude Code or Codex with file tools only:
            # that needs no Approval, but only two such programs may run at once.
            handed = None if unread else handoff(tool_name, kwargs.get("args"), base=here)
            if handed is None:
                return None
            # A call that comes back while the program runs on (started in the background, or typed
            # into a program that is already running) is not finished when it comes back.
            runs_on = tool_name != "terminal" or bool((kwargs.get("args") or {}).get("background"))
            started = _start_handoff(books, agent, session_id, call_id, handed.program, runs_on=runs_on)
            if started is not None:
                return {"action": "block", "message": handoff_rules.TWO_RUNNING} if started is False else None
            # It could not be counted, so it cannot be judged: it waits for the Owner.
            send = handoff_send(handed, str((kwargs.get("args") or {}).get("command") or ""))
        redact = _redactor()
        unshown = words_problem(send, redact, card_text(send, redact))  # brief 368: lasting orders the Owner cannot be shown whole are not asked
        if unshown is not None:
            return {"action": "block", "message": unshown}
        # Nobody can answer a card raised from a Task or a schedule, and with Hermes's approvals off
        # no card is raised at all. Each way the send is refused here, in JoyBot's own words, and
        # kept for the Owner to see: never left on the waiting list. A Task is known by itself, so
        # that it cannot send does not hang on what Hermes says of who is watching.
        refusal = (
            (IN_A_TASK, "in_task") if _task()
            else (NOBODY_THERE, "unattended") if _unattended()
            else (APPROVALS_OFF, "approvals_off") if _approvals_off()
            else None
        )
        if refusal and asked is not None:
            refusal = (asked.refused or actions.refusal(asked.kind), refusal[1])
        elif refusal and held is not None:
            refusal = (held.refusal(), refusal[1])
        number = None
        if call_id and books is not None:
            try:
                number = books.open_request(
                    call_id=call_id, agent=agent, session_id=session_id,
                    tool=str(tool_name), kind=send.kind, summary=summary(send, redact),
                    detail=detail(send, redact),
                ).id
                if refusal:
                    books.close_request(call_id, refusal[1], session_id=session_id or None)
                else:
                    _ASKED.add((session_id, call_id))
            except Exception as error:
                _note("record a request", error)
        if refusal and refusal[1] == "unattended":  # stage 5, phase 6: refused unwatched, noted in For your info
            loops.note_refused(books, agent, summary(send, redact), session_id)
    if refusal:
        return {"action": "block", "message": refusal[0]}
    return {
        "action": "approve", "message": card_text(send, redact, number), "rule_key": rule_key(call_id or uuid4().hex),
    }


def _plugin_use(agent: str, kwargs: dict[str, Any], books: Books | None) -> dict | None:
    """An Agent's action of a plugin, as `plugin_door.judge` says: go; refused in its words; or the Owner's card, put
    on the Approvals list as a send is. An ask where nobody would answer is refused and kept on the list, decided.
    Whether the Agent reads only, not known, is taken as yes: the judge then lets through only what changes nothing."""
    if books is None:
        return {"action": "block", "message": COULD_NOT_CHECK}
    try:
        reads_only = books.setting(reads_only_key(agent)) == "1"
    except Exception as error:
        _note("read the Agent's settings", error)
        reads_only = True
    unwatched = "in_task" if _task() else "unattended" if _unattended() else "approvals_off" if _approvals_off() else None
    redact = _redactor()
    verdict = plugin_door.judge(
        books.store, _folder(), kwargs.get("args"), agent=agent, reads_only=reads_only, unwatched=unwatched,
        redact=redact,
    )
    if verdict.go == plugin_door.GO:
        return None
    if verdict.go != plugin_door.ASK and not verdict.outcome:
        return {"action": "block", "message": verdict.words or plugin_door.COULD_NOT_JUDGE}
    call_id = str(kwargs.get("tool_call_id") or "").strip()
    session_id = str(kwargs.get("session_id") or "")
    number = None
    if call_id:
        send = verdict.send()
        try:
            number = books.open_request(
                call_id=call_id, agent=agent, session_id=session_id, tool=plugin_door.USE_TOOL, kind=send.kind,
                summary=summary(send, redact), detail=detail(send, redact),
            ).id
            if verdict.outcome:
                books.close_request(call_id, verdict.outcome, session_id=session_id or None)
            else:
                _ASKED.add((session_id, call_id))
        except Exception as error:
            _note("record a request", error)
    if verdict.outcome == "unattended":  # stage 5, phase 6: refused unwatched, noted in For your info
        loops.note_refused(books, agent, summary(verdict.send(), redact), session_id)
    if verdict.go != plugin_door.ASK:
        return {"action": "block", "message": verdict.words}
    if call_id:
        _PLUGIN_ASKED[(session_id, call_id)] = verdict.yes_key(agent)
    return {
        "action": "approve", "message": plugin_door.card(verdict, redact, number),
        "rule_key": rule_key(call_id or uuid4().hex),
    }


def _plugin_install(agent: str, kwargs: dict[str, Any], books: Books | None) -> dict:
    """An Agent's `plugin_install`, as `plugin_shelf.ask_install` says: refused in its words, or the Owner's card that
    opens the install sheet, put on the Approvals list as a send is. The card's yes installs nothing: only the sheet's
    Install does. Where nobody would see the sheet it is refused and kept on the list, decided."""
    if books is None:
        return {"action": "block", "message": COULD_NOT_CHECK}
    unwatched = "in_task" if _task() else "unattended" if _unattended() else "approvals_off" if _approvals_off() else None
    asked = plugin_shelf.ask_install(books.store, _folder(), kwargs.get("args"), agent=agent, unwatched=unwatched)
    if asked.go != "ask" or not asked.staged:
        return {"action": "block", "message": asked.words or COULD_NOT_CHECK}
    call_id = str(kwargs.get("tool_call_id") or "").strip()
    session_id = str(kwargs.get("session_id") or "")
    plugin = asked.staged["plugin"]
    send = Send(
        kind="tool", to="the install sheet", subject=f"Install the plugin {plugin['id']} {plugin['version']}",
        body=f"Install sheet: {asked.staged['staged']}", command=f"{plugin_shelf.INSTALL_TOOL} {plugin['id']}",
    )
    redact = _redactor()
    number = None
    if call_id:
        try:
            number = books.open_request(
                call_id=call_id, agent=agent, session_id=session_id, tool=plugin_shelf.INSTALL_TOOL, kind=send.kind,
                summary=summary(send, redact), detail=detail(send, redact),
            ).id
            _ASKED.add((session_id, call_id))
        except Exception as error:
            _note("record a request", error)
    try:
        plugin_shelf.Shelf(books.store, _folder()).mark_asked(asked.staged["staged"], number)
    except Exception as error:
        _note("keep a plugin's install request", error)
    return {
        "action": "approve", "message": plugin_shelf.install_card(asked, number),
        "rule_key": rule_key(call_id or uuid4().hex),
    }


def _start_handoff(
    books: Books | None, agent: str, session_id: str, call_id: str, program: str, *, runs_on: bool = False
) -> bool | None:
    """Count a hand-off with file tools only as running. True: it may start. False: two run already.
    None: it could not be counted, because the books will not open or the call has no id.
    With `runs_on` the hand-off is not marked finished when its tool call comes back: nothing tells
    JoyBot when such a program ends, so it counts for as long as any hand-off may."""
    if books is None or not call_id:
        return None
    try:
        started = books.open_handoff(
            call_id=call_id, session_id=session_id, agent=agent, program=program,
            most=handoff_rules.AT_ONCE, counts_for_s=handoff_rules.COUNTS_FOR_S,
        )
    except Exception as error:
        _note("count a hand-off", error)
        return None
    if started and not runs_on:
        _HANDED.add((session_id, call_id))
    return started


def after_answer(**kwargs: Any) -> None:
    """After the Owner answered an approval card, or it ran out (`post_approval_response`).

    Hermes reports its own approvals here too (a dangerous command); those were never on the list.
    """
    call_id = str(kwargs.get("tool_call_id") or "").strip()
    if not call_id:
        return
    outcome = _OUTCOMES.get(str(kwargs.get("choice") or ""), "cancelled")
    session_id = str(kwargs.get("session_id") or "")
    asked = _PLUGIN_ASKED.pop((session_id, call_id), None)
    if asked is not None and outcome == "approved":
        plugin_door.record_yes(asked)  # a plugin's action: the tool takes this yes once (brief 126)
    with _books() as books:
        if books is not None:
            books.close_request(call_id, outcome, session_id=session_id or None)
    _ASKED.discard((session_id, call_id))


def after_tool(**kwargs: Any) -> None:
    """After a tool call ran, or was refused (`post_tool_call`).

    A request that still waits at this point was never answered: Hermes did not ask. With its
    "approve everything" mode on, or its approvals switched off, it runs the call at once. The
    list then says so, instead of offering the Owner an answer to something that has gone out.
    """
    key = (str(kwargs.get("session_id") or ""), str(kwargs.get("tool_call_id") or "").strip())
    _PLUGIN_ASKED.pop(key, None)
    try:
        vault_key_rules.after_tool(_home())  # stage 5, phase 7: a line written into any Agent's old file is taken out
    except Exception as error:  # the rest of this step still runs (brief 179)
        _note("check the Agents' keys", error)
    _look_after(str(kwargs.get("tool_name") or ""))
    _wall_after(kwargs)
    if key in _HANDED:
        _HANDED.discard(key)
        with _books() as books:
            if books is not None:
                books.close_handoff(key[1], session_id=key[0])
    if key not in _ASKED:
        return
    _ASKED.discard(key)
    said = str(kwargs.get("error_message") or kwargs.get("result") or "")[:400]
    # Hermes's own refusals all start this way; a refused call did not go out.
    refused = str(kwargs.get("status") or "") == "error" and "BLOCKED" in said
    with _books() as books:
        if books is not None:
            books.close_request(key[1], "cancelled" if refused else "unasked", session_id=key[0] or None)


def _unwatched_for_check() -> str | None:
    """Who is not watching, for `plugin_check`: a Task, a run nobody watches, approvals off, else None. `_unattended`
    and `_approvals_off` answer "watched" when the engine cannot be asked, which is safe where a card still goes to the
    Owner; a check has no card, so there a lookup that cannot be made is taken as nobody watching (review 203)."""
    if _task():
        return "in_task"
    try:
        from tools.approval import _unattended_contexts, _yolo_active, approval_context

        _unattended_contexts(), _yolo_active(), approval_context._get_approval_mode()
    except Exception:
        return "unattended"
    return "unattended" if _unattended() else "approvals_off" if _approvals_off() else None


def _nobody_watching() -> bool:
    return bool(_task()) or _unattended() or _approvals_off()


WALL_FAILED = "look at what a worker changed outside its copy"
COULD_NOT_CHECK = "Joyfillia could not check this step, so it did not run: try it again in a moment."
"""What an Agent is told when the check before its call could not finish in time (brief 016c)."""


def _wall_key(kwargs: dict[str, Any]) -> str:
    return f"{kwargs.get('session_id') or ''}:{str(kwargs.get('tool_call_id') or '').strip()}"


def _wall_before(books: Books | None, kwargs: dict[str, Any]) -> bool:
    """Before a team's worker's call: the folder's state and each other copy's are noted (the wall,
    `worker_wall`). False when that look could not be made, or failed: the call is then held, and the team's
    card says so (brief 183: a look that fails is not a yes). A worker whose Workspace has no folder has no copy
    to wall off; the folder's rule holds its every write (`_outside_workspace`)."""
    if books is None:
        raise _unread()
    key = _wall_key(kwargs)
    try:
        own = teams.worker_copy(books.store, _task()) or _session_copy(books, kwargs)
        if not own:
            return True
        if worker_wall.before_call(books, key, os.path.dirname(os.path.dirname(own)), own):
            return True
    except teams.NoCopy:
        return True
    except Exception as error:
        _note(WALL_FAILED, error)
        return False
    try:
        agent = _agent()
        worker_wall.held(
            books, key, worker=_worker_name(agent), agent=agent, tool=str(kwargs.get("tool_name") or "tool"),
            unwatched=_nobody_watching(), redact=_redactor(),
        )
    except Exception as error:
        _note(WALL_FAILED, error)
    return False


def _session_of(kwargs: dict[str, Any]) -> str:
    return str(kwargs.get("session_id") or "").strip()


def _session_copy(books: Books, kwargs: dict[str, Any], *, may_bind: bool = False) -> str | None:
    """The copy a Session with no Task is held to (brief 040), or None. Only a Session's first turn
    (`may_bind`) can bind it to the copy it starts in (review 077); a tool call never does."""
    if _task():
        return None
    workspaces = [(workspace.name, workspace.folder) for workspace in books.store.workspaces() if workspace.folder]
    if not workspaces:
        return None
    base = folder_rules.hermes_base(str(kwargs.get("task_id") or "")) if may_bind else None
    return session_copies.held_copy(books, _session_of(kwargs), base, workspaces, may_bind=may_bind)


def _on_a_copy_note(kwargs: dict[str, Any], books: Books | None) -> str | None:
    """What a Session on its own copy is told at each turn, or None; the first turn binds it. Raised
    when the binding cannot be read or kept at a first turn; noted, and None, at any later one."""
    first = bool(kwargs.get("is_first_turn"))
    if not _task():
        # A sub-agent's turn names the Session that started it: the child is held as its parent is
        # (review 077, finding 2). Kept in this program before the store, so a store that will not
        # take it still leaves the child held here.
        try:
            session_copies.bind_child(books, _session_of(kwargs), str(kwargs.get("parent_session_id") or "").strip())
        except Exception as error:
            _note("keep which Session started a sub-agent", error)
    try:
        if books is None:
            raise RuntimeError("the books will not open")
        copy = _session_copy(books, kwargs, may_bind=first)
    except Exception as error:
        # Only a first turn that starts in a place named like a Session's copy cannot do without it.
        if first and _starts_named_like_a_copy(kwargs):
            raise
        if books is not None:
            _note("read which copy a Session works on", error)
        return None
    return session_copies.note(copy) if copy else None


def _keep_start(kwargs: dict[str, Any]) -> None:
    """Before any rule can hold the turn, at every turn (brief 251; reviews 255 and 258): where the Session started.

    At a first turn this program keeps the folder it stands in before the books are opened: its own where somebody
    watches, none in a Task, where nobody watches, or where the folder cannot be told. Then, at every turn, a Session
    with no row and no parent gets one (`session_copies.keep_start`): what this program kept, else none. What cannot
    be kept is noted, and the next turn tries again: never a reason to stop the turn."""
    session = _session_of(kwargs)
    parent = str(kwargs.get("parent_session_id") or "").strip()
    if not session or parent:
        return  # a Helper goes by the Session that started it
    if kwargs.get("is_first_turn"):
        place = ""
        try:
            if _unwatched_for_check() is None:  # a Task, a run nobody watches, approvals off: none
                base = folder_rules.hermes_base(str(kwargs.get("task_id") or ""))
                place = folder_rules._real(base) if base else ""
        except Exception as error:
            _note("tell where a Session started", error)
            place = ""
        session_copies.note_first_turn(session, place)
    else:
        # Review 260, finding 1: a later turn of a Session this program never saw starting keeps "none" before the
        # books open, so a first turn that comes after it (an emptied history) cannot choose the start.
        session_copies.note_first_turn(session, "")
    try:
        with _books() as books:
            if books is None:
                return  # already noted where they were opened; the next turn tries again
            session_copies.keep_start(books, session, parent=parent)
    except Exception as error:
        _note("keep where a Session started", error)


def _starts_named_like_a_copy(kwargs: dict[str, Any]) -> bool:
    if _task():
        return False
    try:
        base = folder_rules.hermes_base(str(kwargs.get("task_id") or ""))
    except Exception:
        return True
    return session_copies.named_like_one(base)


def _wall_forget(kwargs: dict[str, Any]) -> None:
    key = _wall_key(kwargs)
    if not worker_wall.watching(key):
        return
    try:
        with _books() as books:
            if books is not None:
                worker_wall.forget(books, key)
    except Exception as error:
        _note(WALL_FAILED, error)


def _worker_name(agent: str) -> str:
    """The worker's name as the Owner gave it, for the wall's card; its id when it cannot be read."""
    try:
        from . import staff

        return staff.member(agent, _home()).name
    except Exception:
        return agent


def _wall_after(kwargs: dict[str, Any]) -> None:
    """After a team's worker's call: the team's one card, raised or joined, when something changed
    outside its copy where nobody else was working, or when the wall could not watch the call."""
    key = _wall_key(kwargs)
    if not worker_wall.watching(key):
        return
    try:
        with _books() as books:
            if books is None:
                return
            agent = _agent()
            worker_wall.after_call(
                books, key, worker=_worker_name(agent), agent=agent, tool=str(kwargs.get("tool_name") or "tool"),
                unwatched=_nobody_watching(), redact=_redactor(),
            )
    except Exception as error:
        _note(WALL_FAILED, error)


def _look_before(books: Books | None, tool_name: str) -> bool:
    """Just before a tool call: whatever appeared in a Workspace folder's hidden history since the
    last look, whoever wrote it, is put out of action and the Owner is asked. False when the look could
    not read everything in its time (`history_watch.LOOK_MOST`), or failed: the call is then held, and the card
    names what took too long (brief 183: a look that fails is not a yes)."""
    if books is None:
        raise _unread()
    try:
        history_watch.before(
            books, agent=_agent(), tool=tool_name or "tool", unwatched=_nobody_watching(), redact=_redactor(),
            note=_note,
        )
    except Exception as error:
        _note(history_watch.FAILED_TO_LOOK, error)
        return False
    return not history_watch.ran_out()


def _look_after(tool_name: str) -> None:
    """Whatever a tool call added to a Workspace folder's hidden history that would make git run a
    program is put out of action at once, and the Owner is asked on the Approvals screen whether to
    keep it. Where nobody watches (a Task, a schedule, approvals off) the card waits all the same and
    says so. Never stops the Agent's work: a failure is noted."""
    try:
        with _books() as books:
            if books is None:
                return
            # Any tool not known only to read can write, and may have made a history below the
            # folder: the folders below are walked now (file tools, the terminal, a running shell).
            history_watch.after(
                books, agent=_agent(), tool=tool_name or "tool", unwatched=_nobody_watching(),
                redact=_redactor(), note=_note, writes=tool_name not in READERS,
            )
    except Exception as error:
        _note(history_watch.FAILED_TO_LOOK, error)


def lose_stale_requests(books: Books, agent: str | None, started_at: str) -> int:
    """Requests asked before this program started can no longer be answered: Hermes keeps what waits
    in memory only. They leave the waiting list as "lost". Returns how many."""
    return books.lose_waiting(agent=agent, asked_before=started_at)


def on_agent_loaded(store: BrainStore, agent: str) -> None:
    """Called when the add-on starts a session for an Agent."""
    if _task():
        # A Task runs in a program of its own, started after the engine. What waits for the Owner
        # waits in the engine, which still holds it: this program has nothing to say about it.
        return
    try:
        lose_stale_requests(Books(store, now=_stamp), agent, STARTED_AT)
    except Exception as error:
        _note("mark lost requests", error)


def on_task_moved(**kwargs: Any) -> None:
    """A Task of the task board was started, finished or parked (`kanban_task_claimed`,
    `kanban_task_completed`, `kanban_task_blocked`). If it is a Mission's, the state the Mission
    is in is worked out again and kept, so it is right before any screen asks.

    Only a shortcut: every screen that shows a Mission reads the board itself, so a Mission is
    shown right where these hooks never fire. A hook reads; it never sets a parked Task going.
    """
    task_id = str(kwargs.get("task_id") or "").strip()
    if not task_id:
        return
    with _books() as books:
        if books is None:
            return
        kept = MissionBooks(books.store, now=_stamp)
        mission = kept.mission_of(task_id)
        if mission is None:
            return
        from . import board

        kept.look(mission.id, board)


def on_task_claimed(**kwargs: Any) -> None:
    """A Task is about to start. Its folder, when a person deleted it, is made again the one way Joyfillia makes one
    (`task_folders.put_back`), before the engine makes a plain one at its place, in which the Task's commands could
    write nothing. Then as `on_task_moved`."""
    task_id = str(kwargs.get("task_id") or "").strip()
    with _books() as books:
        if books is None or not task_id:
            return
        folder = MissionBooks(books.store).task_folder(task_id)
    task_folders.put_back(folder, data_folder=brain_root(_home()))
    on_task_moved(**kwargs)


# ── stage 5, phase 6: the rules for Loops (loops.py) ─────────────────────────


def after_loop_call(**kwargs: Any) -> None:
    """After a model call (`post_api_request`, through `on_api_request`): a quiet Loop's run leaves its note once
    it answers (`loops.after_run`). Outside a Loop's run nothing is opened."""
    if loops.current_run(str(kwargs.get("session_id") or "")) is None:
        return
    with _books() as books:
        if books is not None:
            loops.after_run(books, _agent(), kwargs)


def after_loop_answer(**kwargs: Any) -> None:
    """After a turn's answer (`post_llm_call`, stage 5, 12b): only `loops.after_answer`, which notes a Loop's run
    that had nothing new, on its own connection, waiting 2 seconds at most. Outside a Loop's run it opens nothing.
    Its own failure is noted, never raised."""
    try:
        if loops.current_run(str(kwargs.get("session_id") or "")) is None:
            return
        loops.after_answer(_folder(), kwargs)
    except Exception as error:
        _note("post_llm_call", error)


def before_answer_sent(**kwargs: Any) -> str | None:
    """Before an answer reaches anyone (`transform_llm_output`, brief 212): a file it names that the engine would send
    to a chat and `own_places.sent_kind` refuses is taken out, said, and noted. The engine reads the answer after this
    hook on every road that sends files (`sent_files.py`). None: the answer goes as it is. The store is opened only when
    the engine would send a file from the answer."""
    text = kwargs.get("response_text")
    if not isinstance(text, str) or not text or not sent_rules.found(text):
        return None
    with _books() as books:
        judge = _send_judge(books)
        done = sent_rules.rewrite(text, judge)
        if done is None:
            return None
        said, refused = done
        for one in refused:
            _note_refused_send(books, one, str(kwargs.get("session_id") or ""))
        return said


def _send_judge(books: Books | None) -> Callable[[str], str | None]:
    """`own_places.sent_kind` for the calling Agent. Books that cannot be read raise: nothing local is sent."""
    if books is None:
        raise _Unread(False, getattr(_LOCAL, "open_error", None))
    workspaces, agent, home, task = books.store.workspaces(), _agent(), _home(), _task()
    data = brain_root(home)
    return lambda path: own_rules.sent_kind(path, data_folder=data, home=home, workspaces=workspaces, agent=agent,
                                            task=task)


SEND_REFUSED = "send a file to a chat"
"""What the guard's record (`problems.jsonl`) says was refused when a file was kept from a chat (brief 212)."""


def _note_refused_send(books: Books | None, one: sent_rules.Refused, session_id: str) -> None:
    """The guard's record of a file kept from a chat, and a For your info note in a run nobody watched. Never raises:
    the refusal stands whether or not it could be noted."""
    _note(f"{SEND_REFUSED}: {own_rules.sent_what(one.kind)}", PermissionError())  # the kind, never the path or name
    try:
        if _unattended():
            loops.note_refused(books, _agent(), f"sending the file {one.name} to a chat", session_id)
    except Exception as error:
        _note("note a refusal in a run nobody watched", error)


def _answer_fallback(*, _why: BaseException, **kwargs: Any) -> str | None:
    """An answer the guard could not judge in time, or at all: nothing local in it is sent (brief 212)."""
    text = kwargs.get("response_text")
    if not isinstance(text, str) or not text:
        return None
    said = sent_rules.none_sent(text)
    return None if said == text else said


CALLBACKS: dict[str, Callable[..., Any]] = {
    "transform_llm_output": before_answer_sent,
    "post_api_request": on_api_request,
    "post_auxiliary_call": on_auxiliary_call,
    "pre_llm_call": before_turn,
    "post_llm_call": after_loop_answer,
    "pre_tool_call": before_tool,
    "post_approval_response": after_answer,
    "post_tool_call": after_tool,
    "kanban_task_claimed": on_task_claimed,
    "kanban_task_completed": on_task_moved,
    "kanban_task_blocked": on_task_moved,
}


def _remembered() -> Reached | None:
    """The Budget this program last saw reached today for the calling Agent, without reading anything."""
    day = start_of_day(_now())
    try:
        seen = _REACHED.get(_agent())
    except Exception:
        # The Agent cannot be told: a Company Budget reached today stops everyone.
        return next((found for at, found in _REACHED.values() if at == day and found.which == "company"), None)
    return seen[1] if seen and seen[0] == day else None


def _turn_fallback(_why: BaseException | None = None, **_kwargs: Any) -> dict:
    """When `before_turn` itself failed or ran out of time: a Task of a stopped Mission stays refused, a Budget
    reached today stays reached, and anything else is held, in words that say why (brief 183)."""
    if _task() in _STOPPED:
        return {"action": "block", "message": MISSION_STOPPED}
    found = _remembered()
    return {"action": "block", "message": pause_message(found) if found else _words_for(_why)}


def _tool_fallback(_why: BaseException | None = None, **kwargs: Any) -> dict:
    """When `before_tool` itself failed or ran out of time: a plugin's action, a launcher, Joyfillia's own places, a
    stopped Mission and a reached Budget keep their own words; anything else is refused, in words that say why
    (brief 183). Nothing is asked: nothing about the call could be judged."""
    if kwargs.get("tool_name") == plugin_door.USE_TOOL:
        # A plugin's action that could not be judged is never made (stage 6, phase 4).
        return {"action": "block", "message": plugin_door.COULD_NOT_JUDGE}
    kwargs = _as_typed(kwargs)
    if isinstance(_why, _Late):
        # A hook out of time is not read again (review 194): the reading may be what took the time.
        return _launcher_held(kwargs) or _tool_unread(_why)
    own = _launcher_held(kwargs) or _own_places(kwargs)
    return own if isinstance(own, dict) else _tool_unread(_why)  # a tool Joyfillia does not know: nothing to ask on


def _tool_unread(why: BaseException | None) -> dict:
    """A tool call whose books could not be read: a stopped Mission and a reached Budget keep their own words;
    anything else is refused, in words that say why (brief 183)."""
    if _task() in _STOPPED:
        return {"action": "block", "message": MISSION_STOPPED}
    found = _remembered()
    if found:
        return {"action": "block", "message": tool_refusal(found)}
    return {"action": "block", "message": _words_for(why) + TOOL_TAIL}


# What a hook that can stop something answers when it fails. Hermes reads no answer as "go ahead".
_FALLBACKS: dict[str, Callable[..., Any]] = {
    "pre_llm_call": _turn_fallback, "pre_tool_call": _tool_fallback, "transform_llm_output": _answer_fallback,
}


def _looks(hook: str) -> float:
    """The clocks of the checks `hook` runs that answer in their own words when they run out, read when asked: before a
    tool call the history look, the worker's wall and the hidden save; before a turn the check of the Agent's keys
    (brief 179)."""
    if hook == "pre_tool_call":
        return history_watch.LOOK_MOST + worker_wall.LOOK_MOST + history.UNSAVED_SECONDS
    if hook == "pre_llm_call":
        return vault_key_rules.HOOK_SECONDS
    return 0.0


def _limit(hook: str) -> float:
    """How long `hook` may take in all (brief 183): `in_time.LIMIT_S` for the guard's own work, and also the clocks of
    the checks it runs that answer in their own words when they run out (`_looks`). Under the engine's 30 seconds as
    shipped, so a late hook is held in Joyfillia's words, never let go."""
    return in_time.LIMIT_S + _looks(hook)


HOOK_TIME_SHORT = (
    "The engine's settings give JoyBot's checks less time than they need, so this did not run. Nothing was "
    "changed. The hooks' time limit in the engine's settings has to go back to 30 seconds."
)


def _engine_time_short(hook: str) -> float | None:
    """The engine's time limit for hooks when it would stop waiting for `hook` before the guard's own limit for it
    (review 194), else None: the engine lets a turn go ahead when its hook is late (it refuses a tool call). Read as the engine reads it, at each call; not known is the engine's own
    30 seconds. Zero is the engine waiting for as long as the hook takes."""
    try:
        from hermes_cli.plugins import _resolve_hook_callback_timeout

        given = float(_resolve_hook_callback_timeout())
    except Exception as error:
        _note("read the engine's time limit for hooks", error)
        return None
    return given if 0 < given < _limit(hook) else None


def _guarded(hook: str) -> Callable[..., Any]:
    """The callback for `hook`, looked up at call time, with any failure noted instead of raised.
    A failure never opens what the hook is there to hold: see `_FALLBACKS`."""

    def run(**kwargs: Any) -> Any:
        # Brief 183: every hook answers within `in_time.LIMIT_S`; a hook that raises or is late is never "go".
        if hook == "pre_llm_call" and _engine_time_short(hook):
            return {"action": "block", "message": HOOK_TIME_SHORT}  # a tool call the engine stops waiting for is refused by it
        if hook == "transform_llm_output":
            return _answer_in_time(kwargs)
        try:
            done, answer = in_time.within(lambda: CALLBACKS[hook](**kwargs), _limit(hook))
            if done:
                return answer
            why: BaseException = _Late(hook)
        except Exception as error:
            why = error
        fallback = _FALLBACKS.get(hook)
        if fallback is None:
            _note(hook, why)
            return None  # an after-hook answers nothing; a model call it could not write is kept (`_record`)
        _note(hook, why)
        try:
            return fallback(_why=why, **kwargs)
        except Exception as error:
            _note(hook, error)
        words = STORE_UNREAD if hook == "pre_llm_call" else STORE_UNREAD + TOOL_TAIL
        return {"action": "block", "message": words}

    return run


def _answer_in_time(kwargs: dict[str, Any]) -> str | None:
    """`transform_llm_output` under one deadline, `_limit` (2 s, `in_time.LIMIT_S`) from its start, for the hook and its
    fallback both (review 213, round 2): the engine sends the answer unchanged when a hook passes its 30 s, so the guard
    answers before that by construction. The hook has the first half, its fallback what is left; the deadline is asked
    between the readers (`sent_files.UNTIL`), so a late thread soon stops by itself. What is late, or fails twice, is
    `HELD`, which costs nothing to make. With the engine's own limit below the guard's, the fallback alone runs, in half
    of the engine's time."""
    hook = "transform_llm_output"
    start = sent_rules._now()
    end = start + _limit(hook)
    why: BaseException = _Late(hook)
    judged: tuple[float, Callable[[], Any]] = (start + _limit(hook) / 2, lambda: CALLBACKS[hook](**kwargs))
    fallback: tuple[float, Callable[[], Any]] = (end, lambda: _FALLBACKS[hook](_why=why, **kwargs))
    steps: tuple[tuple[float, Callable[[], Any]], ...] = (judged, fallback)
    given = _engine_time_short(hook)
    if given is not None:  # the engine would stop waiting first and send the answer as it is
        steps = ((start + given / 2, fallback[1]),)
    for until, step in steps:
        token = sent_rules.UNTIL.set(until)  # copied into the step's own thread by `in_time.within`
        read = sent_rules.READ.set({})  # each text read once in this step, never kept past it (brief 348)
        try:
            done, answer = in_time.within(step, until - sent_rules._now())
            if done:
                return answer
            why = _Late(hook)
        except Exception as error:
            why = error
        finally:
            sent_rules.READ.reset(read)
            sent_rules.UNTIL.reset(token)
        _note(hook, why)
    return sent_rules.HELD  # a dict here would be no answer to the engine: the answer would go as it is


def register_hooks(ctx: Any) -> None:
    """Register each hook once with the collector Hermes hands to `register`."""
    if getattr(ctx, _MARK, False):
        return
    for hook in CALLBACKS:
        if hook == "pre_tool_call":
            # First, so a collector that keeps one callback per hook keeps the judge; the engine runs both, in order,
            # on the same arguments, and applies the `modify` whatever the judge answers (`plugins.py:1144-1172`).
            ctx.register_hook(hook, hand_back)
        ctx.register_hook(hook, _guarded(hook))
    # Not a hook: a hook can only rewrite a call before its Approval, and only one answer per hook comes back.
    register_middleware = getattr(ctx, "register_middleware", None)
    if callable(register_middleware):
        register_middleware("tool_execution", low_terminal)
        if os.environ.get(URL_ENV):  # brief 123: no handed address, no call on credits to price
            register_middleware("llm_execution", credits_middleware(_books, _note, home=lambda: _home()))
    wrap_lint()  # not made: the writes of key Agents are refused in `before_tool`
    try:
        setattr(ctx, _MARK, True)
    except Exception:
        pass  # a collector that takes no marks is asked once by Hermes anyway
