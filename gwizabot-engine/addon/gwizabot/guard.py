"""The hooks GwizaBot hangs on Hermes: counting what is spent, and asking the Owner before a send.

The Brain add-on registers them, so every Agent that has the Brain has them too.
Nothing here raises into a turn: a hook that cannot do its job says so in the problems file.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .attach import ADDON_NAME, brain_root
from .books import Books
from .budget import Reached, pause_message, reached, read_budgets, start_of_day, tool_refusal
from .outside import UNCHECKED, card_text, classify, detail, rule_key, summary
from .store import BrainStore, note_problem, utc_now

_MARK = "_gwizabot_hooks_registered"
_TOKENS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "reasoning_tokens")

# What this program last saw of each Agent's Budget: {agent: (day, Reached)}. It is what keeps a
# reached Budget reached when the books stop opening.
_REACHED: dict[str, tuple[str, Reached]] = {}
_OPEN_FAILURE_NOTED = False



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
_START_MARK = "_gwizabot_started_at"
if not hasattr(sys, _START_MARK):
    setattr(sys, _START_MARK, _program_started())
STARTED_AT: str = getattr(sys, _START_MARK)

_OUTCOMES = {"once": "approved", "session": "approved", "always": "approved", "deny": "declined", "timeout": "timed_out"}


def _home() -> Path:
    """The calling Agent's own data folder. Hermes gives a hook no Agent name."""
    from hermes_constants import get_hermes_home

    return Path(get_hermes_home())


def _folder() -> Path:
    return brain_root(_home()) / ADDON_NAME


def _agent() -> str:
    from . import agent_id_for

    return agent_id_for("", _home())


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
    """The books of the calling Agent's data folder, opened for one hook call. None when they will not open."""
    global _OPEN_FAILURE_NOTED
    try:
        store = BrainStore(_folder())
    except Exception as error:
        # Asked again on every call while it lasts; noted once.
        if not _OPEN_FAILURE_NOTED:
            _OPEN_FAILURE_NOTED = True
            _note("open the books", error)
        yield None
        return
    _OPEN_FAILURE_NOTED = False
    try:
        yield Books(store, now=_stamp)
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
        amount = estimate_usage_cost(model, CanonicalUsage(**tokens), provider=provider, base_url=base_url).amount_usd
        return None if amount is None else float(amount)
    except Exception:
        return None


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
    cost = price(model, provider, str(kwargs.get("base_url") or ""), usage)
    with _books() as books:
        if books is not None:
            books.record_spend(
                call_id=call_id, agent=_agent(), kind=kind, model=model, provider=provider,
                tokens=usage if isinstance(usage, Mapping) else {}, cost_usd=cost,
            )


def on_api_request(**kwargs: Any) -> None:
    """After every model call of a turn (`post_api_request`)."""
    _record("turn", kwargs)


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
        return still
    try:
        found = reached(agent, books.spent(since=day), read_budgets(books.setting))
    except Exception as error:
        _note("read the books", error)
        return still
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
    "Note from GwizaBot: the Budget that stopped you earlier is no longer used up. You may work and use tools again."
)


ASK_AGAIN = (
    "Note from GwizaBot: the Owner declined your last request to send something outside. That answer was for that "
    "one send. If the Owner now asks you to send it, call the tool again: the Owner will be asked again and can approve."
)

RAN_OUT = (
    "Note from GwizaBot: your last request to send something outside ran out before the Owner answered. If the "
    "Owner now asks you to send it, call the tool again: the Owner will be asked again and can approve."
)
_ASK_AGAIN = {"declined": ASK_AGAIN, "timed_out": RAN_OUT}

# The refused requests an Agent has already been told it may ask again about.
_DECLINES_TOLD: set[str] = set()


def _ask_again_note(agent: str, session_id: str, books: Books | None) -> str:
    """The note for a conversation whose newest request was declined or ran out, once per request.
    Hermes tells the Agent "do NOT retry it" in both cases, which would hold even against the
    Owner's own second request. '' when there is nothing to say."""
    if books is None or not session_id:
        return ""
    try:
        mine = [r for r in books.requests(waiting=True) + books.requests(waiting=False, limit=20)
                if r.agent == agent and r.session_id == session_id]
    except Exception as error:
        _note("read the requests", error)
        return ""
    if not mine:
        return ""
    newest = max(mine, key=lambda request: request.asked_at)
    note = _ASK_AGAIN.get(newest.outcome or "", "")
    if not note or newest.call_id in _DECLINES_TOLD:
        return ""
    _DECLINES_TOLD.add(newest.call_id)
    return note


def before_turn(**kwargs: Any) -> dict | None:
    """Before a turn's first model call (`pre_llm_call`). Refuses the turn when a Budget is reached.

    The first turn after a pause ends, or after a Decline, carries a note saying so: the Agent's own
    conversation still says it has stopped or must not retry, and it would go on refusing by itself.
    """
    agent = _agent()
    was_stopped = agent in _REACHED
    with _books() as books:
        found = _reached_now(agent, books, _now())
        if found:
            return {"action": "block", "message": pause_message(found)}
        notes = [CARRY_ON] if was_stopped and agent not in _REACHED else []
        ask_again = _ask_again_note(agent, str(kwargs.get("session_id") or ""), books)
        if ask_again:
            notes.append(ask_again)
    return {"context": "\n".join(notes)} if notes else None


# ── asking the Owner before a send ───────────────────────────────────────────


def _redactor() -> Callable[[str], str]:
    """Hermes's own way of hiding secrets. If it cannot be had, nothing is shown at all."""
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        return lambda _text: UNCHECKED
    return lambda text: redact_sensitive_text(text, force=True)


def _hidden(text: str, redact: Callable[[str], str]) -> str:
    try:
        return redact(text)
    except Exception:
        return UNCHECKED


NOBODY_THERE = (
    "GwizaBot: nothing is sent outside the Company from a schedule or any other run nobody is watching, because "
    "nobody is there to approve it. Do not try another way. Finish the work, keep the result here, and say what "
    "you wanted to send so the Owner can decide."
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
        return False


def before_tool(**kwargs: Any) -> dict | None:
    """Before every tool call (`pre_tool_call`).

    A reached Budget refuses the call. A call that sends something outside the Company waits for
    the Owner, on Hermes's own approval card, and is put on the list the Approvals screen shows.
    The Owner is asked even when the list cannot be written.
    """
    agent = _agent()
    with _books() as books:
        try:
            blocked = budget_block(agent, books, _now())
        except Exception as error:
            _note("check the Budgets", error)
            blocked = None
        if blocked is not None:
            return blocked
        tool_name = kwargs.get("tool_name")
        send = classify(tool_name, kwargs.get("args"))
        if send is None:
            return None
        redact = _redactor()
        call_id = str(kwargs.get("tool_call_id") or "").strip()
        # Nobody can answer a card raised from a schedule. It is refused here, in GwizaBot's own
        # words, and kept for the Owner to see: never left on the waiting list.
        nobody_there = _unattended()
        if call_id and books is not None:
            try:
                books.open_request(
                    call_id=call_id, agent=agent, session_id=str(kwargs.get("session_id") or ""),
                    tool=str(tool_name), kind=send.kind, summary=_hidden(summary(send), redact),
                    detail=detail(send, redact),
                )
                if nobody_there:
                    books.close_request(call_id, "unattended")
            except Exception as error:
                _note("record a request", error)
    if nobody_there:
        return {"action": "block", "message": NOBODY_THERE}
    return {"action": "approve", "message": card_text(send, redact), "rule_key": rule_key(call_id or uuid4().hex)}


def after_answer(**kwargs: Any) -> None:
    """After the Owner answered an approval card, or it ran out (`post_approval_response`).

    Hermes reports its own approvals here too (a dangerous command); those were never on the list.
    """
    call_id = str(kwargs.get("tool_call_id") or "").strip()
    if not call_id:
        return
    outcome = _OUTCOMES.get(str(kwargs.get("choice") or ""), "cancelled")
    with _books() as books:
        if books is not None:
            books.close_request(call_id, outcome)


def lose_stale_requests(books: Books, agent: str | None, started_at: str) -> int:
    """Requests asked before this program started can no longer be answered: Hermes keeps what waits
    in memory only. They leave the waiting list as "lost". Returns how many."""
    return books.lose_waiting(agent=agent, asked_before=started_at)


def on_agent_loaded(store: BrainStore, agent: str) -> None:
    """Called when the add-on starts a session for an Agent."""
    try:
        lose_stale_requests(Books(store, now=_stamp), agent, STARTED_AT)
    except Exception as error:
        _note("mark lost requests", error)


CALLBACKS: dict[str, Callable[..., Any]] = {
    "post_api_request": on_api_request,
    "post_auxiliary_call": on_auxiliary_call,
    "pre_llm_call": before_turn,
    "pre_tool_call": before_tool,
    "post_approval_response": after_answer,
}


def _guarded(hook: str) -> Callable[..., Any]:
    """The callback for `hook`, looked up at call time, with any failure noted instead of raised."""

    def run(**kwargs: Any) -> Any:
        try:
            return CALLBACKS[hook](**kwargs)
        except Exception as error:
            _note(hook, error)
            return None

    return run


def register_hooks(ctx: Any) -> None:
    """Register each hook once with the collector Hermes hands to `register`."""
    if getattr(ctx, _MARK, False):
        return
    for hook in CALLBACKS:
        ctx.register_hook(hook, _guarded(hook))
    try:
        setattr(ctx, _MARK, True)
    except Exception:
        pass  # a collector that takes no marks is asked once by Hermes anyway
