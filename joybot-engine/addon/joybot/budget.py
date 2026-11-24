"""The two daily Budgets, the whole Company's and each Agent's, a team Mission's own Budget (brief
027), and a Loop's Budget per run (stage 5, phase 6). Rules only; nothing here opens the store."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from .books import Spent

COMPANY_KEY = "budget.company_per_day"
AGENT_KEY = "budget.agent_per_day"
DEFAULT_COMPANY = 2.00
DEFAULT_AGENT = 1.00
DEFAULT_MISSION = 2.00
"""A team's Budget when the Owner does not change it in the dialog (stage 3, item 8)."""
RUN_COUNTS_AS = 0.05
"""What one run on the plan counts against a Mission's Budget: a run has no price, but a Mission's
workers on the plan must stop somewhere too. $2.00 is 40 runs (ledger, 22 November 2026)."""
DEFAULT_LOOP = 0.50
"""A Loop's Budget per run when the Owner does not change it, and the Budget of a run of a scheduled job
that has no Loop's row (design, choice 18 and 27). A run on the plan counts `RUN_COUNTS_AS` here too."""

_LOWEST = 0.01
_HIGHEST = 10000.0
_REFUSAL = "A Budget is an amount in dollars from $0.01 to $10,000, or empty for no limit."


@dataclass(frozen=True)
class Budgets:
    company_per_day: float | None       # None: no limit
    agent_per_day: float | None


@dataclass(frozen=True)
class Reached:
    which: str                          # 'company' | 'agent' | 'mission' | 'loop'
    budget: float
    spent: float


def checked_amount(value: object) -> float | None:
    """An amount the Owner gave, to the cent. None and '' mean no limit; nonsense is refused in words."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(_REFUSAL)
    try:
        amount = float(value)
    except ValueError:
        raise ValueError(_REFUSAL) from None
    if not math.isfinite(amount):
        raise ValueError(_REFUSAL)
    amount = round(amount, 2)
    if not _LOWEST <= amount <= _HIGHEST:
        raise ValueError(_REFUSAL)
    return amount


def store_value(amount: float | None) -> str:
    return "" if amount is None else f"{amount:.2f}"


def _read(setting: Callable[[str], str | None], key: str, default: float) -> float | None:
    """A Budget that cannot be read is the default, never "no limit": unreadable must not mean unlimited."""
    try:
        kept = setting(key)
    except Exception:
        return default
    if kept is None:
        return default
    if kept == "":
        return None
    try:
        amount = checked_amount(kept)
    except ValueError:
        return default
    return default if amount is None else amount


def read_budgets(setting: Callable[[str], str | None]) -> Budgets:
    return Budgets(
        company_per_day=_read(setting, COMPANY_KEY, DEFAULT_COMPANY),
        agent_per_day=_read(setting, AGENT_KEY, DEFAULT_AGENT),
    )


def start_of_day(now: datetime) -> str:
    """Local midnight of `now`'s day, as UTC. A day is the PC's own day."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("The day needs a clock that knows its time zone.")
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def reached(agent: str, spent: Spent, budgets: Budgets) -> Reached | None:
    """The Budget that stops `agent` now, the Company's first. Spending equal to a Budget has reached it."""
    if budgets.company_per_day is not None and spent.company >= budgets.company_per_day:
        return Reached("company", budgets.company_per_day, spent.company)
    own = spent.by_agent.get(agent, 0.0)
    if budgets.agent_per_day is not None and own >= budgets.agent_per_day:
        return Reached("agent", budgets.agent_per_day, own)
    return None


def mission_reached(budget: float | None, dollars: float, runs: int) -> Reached | None:
    """Whether a Mission's own Budget is used up by what its workers spent on a key and ran on the
    plan. A Mission with no Budget (one made before brief 027) is never reached by it."""
    if budget is None:
        return None
    spent = round(dollars + runs * RUN_COUNTS_AS, 6)
    return Reached("mission", budget, spent) if spent >= budget else None


def loop_reached(budget: float | None, dollars: float, runs: int) -> Reached | None:
    """Whether one run of a Loop has used up its Budget per run: what it spent on a key, and each run on
    the plan at `RUN_COUNTS_AS`. Unlike a Mission's, a Loop never runs with no limit: no Budget is the
    default (`DEFAULT_LOOP`)."""
    limit = DEFAULT_LOOP if budget is None else budget
    spent = round(dollars + runs * RUN_COUNTS_AS, 6)
    return Reached("loop", limit, spent) if spent >= limit else None


def _dollars(amount: float) -> str:
    return f"${amount:,.2f}"


def pause_message(reached: Reached) -> str:
    """What the Agent says to the Owner when it stops."""
    if reached.which == "mission":
        return (
            f"I have stopped. This Mission's Budget of {_dollars(reached.budget)} is used up "
            f"({_dollars(reached.spent)} spent). The Owner can raise it, or stop the Mission."
        )
    if reached.which == "loop":
        return (
            f"I have stopped. This Loop's Budget per run of {_dollars(reached.budget)} is used up "
            f"({_dollars(reached.spent)} spent). The Owner can raise it on the Loops page; the next run starts again."
        )
    if reached.which == "company":
        stopped = f"Today's Company Budget of {_dollars(reached.budget)} is used up"
    else:
        stopped = f"My Budget for today, {_dollars(reached.budget)}, is used up"
    return (
        f"I have stopped. {stopped} ({_dollars(reached.spent)} spent). "
        "You can raise it in Settings, under Budgets, or I carry on tomorrow."
    )


def tool_refusal(reached: Reached) -> str:
    """What a refused tool call gives back to the model, so the turn ends with the Owner told."""
    return pause_message(reached) + " Do not call any more tools. Tell the Owner this now."
