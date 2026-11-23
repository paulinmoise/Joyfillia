"""Free's limits: the one place that says whether there may be one more Workspace, Session, worker or Agent.

The numbers are those of docs/product/free-and-pro.md and nowhere else; a test reads that table. Held on
the computer, and not defended against a person who changes the app (stage 7 design, choice 5): this is a
fair line for people who play fair, not a lock.

What this file does not do: show anything (the plugin's `licence/` does), count what the add-on cannot see
(Sessions and a team's workers are counted by the screen that starts them and handed in), or decide what a
Pro token means (phase 3c replaces `is_pro` and nothing else). When Pro has ended nothing is taken away:
only one more than the limit is refused, so what exists keeps working.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace

PRO_KEY = "licence.pro"
"""The setting that says this computer has Pro. Only the exact value "1" does."""

WORKSPACES, SESSIONS, WORKERS, AGENTS = "workspaces", "sessions", "workers", "agents"
KINDS = (WORKSPACES, SESSIONS, WORKERS, AGENTS)

MOST_COUNT = 100_000
"""The largest count a screen may hand in; anything above is a mistake, not a number of Sessions."""


@dataclass(frozen=True)
class Limits:
    """How many of each there may be. None is no limit."""

    workspaces: int | None
    sessions: int | None
    """Open Sessions in one Workspace. Closed ones, kept to read, are not counted."""
    workers: int | None
    """Workers in one team: a Boss with this many."""
    agents: int | None
    """JoyBot Agents, the Chief of Staff included."""


FREE = Limits(workspaces=3, sessions=5, workers=3, agents=4)
PRO = Limits(workspaces=None, sessions=None, workers=None, agents=100)

_SENTENCES = {
    (WORKSPACES, "free"): "On Free, you can have 3 Workspaces. Get Pro for more.",
    (SESSIONS, "free"): "On Free, a Workspace has 5 open Sessions. Close one, or get Pro.",
    (WORKERS, "free"): "On Free, a team is a Boss with 3 workers. Start fewer, or get Pro.",
    (AGENTS, "free"): "On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more.",
    (AGENTS, "pro"): "Pro has up to 100 Agents.",
}
"""What a person reads when the answer is no, by what was asked and who is asking. Written out, not built
from the numbers, so each is read and corrected as a sentence; a test holds them to `FREE` and `PRO`."""


@dataclass(frozen=True)
class Answer:
    may: bool
    used: int | None
    """How many there are now (for a team, how many workers are asked for). None: not asked about."""
    limit: int | None
    sentence: str | None
    """Why not, in words for the screen; None when it may."""


class Licence:
    """Free or Pro, read from the store's settings, and what each allows."""

    def __init__(self, books: object) -> None:
        self._setting: Callable[[str], str | None] = books.setting  # type: ignore[attr-defined]

    def is_pro(self) -> bool:
        return self._setting(PRO_KEY) == "1"

    def limits(self) -> Limits:
        return PRO if self.is_pro() else FREE

    def may(self, kind: str, used: int, *, adding: int = 1) -> Answer:
        """Whether `adding` more may be made when `used` exist. Over the limit already (Pro ended) is a
        no for more, never a reason to take anything away."""
        if kind not in KINDS:
            raise ValueError(f"There is no limit on {kind!r}.")
        if not _is_count(used) or not _is_count(adding) or adding < 1:
            raise ValueError("A count is a whole number, and at least one is asked for.")
        pro = self.is_pro()
        limit = getattr(PRO if pro else FREE, kind)
        if limit is None or used + adding <= limit:
            return Answer(may=True, used=used, limit=limit, sentence=None)
        return Answer(may=False, used=used, limit=limit, sentence=_SENTENCES[(kind, "pro" if pro else "free")])

    def report(
        self, *, workspaces: int, agents: int, open_sessions: int | None = None, workers: int | None = None
    ) -> dict:
        """What the screens read: every limit with its count and its answer. Workspaces and Agents are counted
        here; the open Sessions of a Workspace and the workers a team is about to start are handed in by the
        screen that knows them. What was not asked about has no count and no "no"."""
        answers = {
            WORKSPACES: self.may(WORKSPACES, workspaces),
            AGENTS: self.may(AGENTS, agents),
            SESSIONS: self._not_asked(SESSIONS) if open_sessions is None else self.may(SESSIONS, open_sessions),
            # What is counted is the workers asked for: a team of them may start, or it may not.
            WORKERS: self._not_asked(WORKERS) if workers is None else replace(self.may(WORKERS, 0, adding=workers), used=workers),
        }
        return {"pro": self.is_pro(), **{kind: asdict(answer) for kind, answer in answers.items()}}

    def _not_asked(self, kind: str) -> Answer:
        return Answer(may=True, used=None, limit=getattr(self.limits(), kind), sentence=None)  # type: ignore[arg-type]


def _is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MOST_COUNT
