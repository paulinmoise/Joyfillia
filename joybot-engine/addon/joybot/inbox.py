"""The Inbox's record: which section anything the Owner may need to see belongs in.

Needs you is read from what exists (requests that wait, Budgets used up, Agents waiting, what Missions
ask) and kept nowhere. For your info is a table of notes that other parts of the add-on write with
`Inbox.add_note` (a Loop's result, a refused action, a key that stopped answering, an app that signed
out). Done is what was answered, what finished and the notes that were read, kept 30 days.

`section` is the one rule that says where an item goes; everything here calls it, and no other file
decides it. The door is `dashboard/inbox_api.py`; this file takes no part in how it is served.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import budget as budget_rules
from . import teams
from .books import Books, Request
from .mission_books import PLANNABLE, REFUSALS_MOST, MissionBooks
from .store import BrainStore, utc_now

NEEDS_YOU, FOR_YOUR_INFO, DONE = "needs_you", "for_your_info", "done"
SECTIONS = (NEEDS_YOU, FOR_YOUR_INFO, DONE)

# What waits on the Owner and so is in Needs you until it is answered or ends, then in Done.
WAITING_KINDS = ("request", "budget", "agent_waiting", "mission", "mission_budget", "worker_stopped")
# What needs no answer. The kinds a note can have: the parts that write notes use these names.
#   loop_result: a Loop's result, kept quietly   refused: an action refused in a run nobody watched
#   key: a key that stopped answering            app: an app that signed out
#   skills: a Workspace folder taken off an Agent's trusted skills folders (brief 196, review 202)
NOTE_KINDS = ("loop_result", "refused", "key", "app", "skills")

DONE_KEPT_DAYS = 30
MAX_LINE = 300
"""Longest line of a card, in characters: one line, as a card can hold."""
MAX_LINK = 200
MOST_NOTES = 1000
"""Most notes kept at all. A Loop that notes every run cannot fill the store: the oldest read notes go first."""
MAX_ITEMS = 200
"""Most cards one section lists. Its count is still the whole number."""
PLAN_WAIT_S = 300
"""How long a Boss is given to hand over a first Plan before the Mission is said to have none."""

_AGENT = re.compile(r"[A-Za-z0-9._-]{1,64}")
# An address inside the app: one slash first, then the characters of a path, a query and a fragment.
_LINK = re.compile(r"/(?!/)[A-Za-z0-9._~!$&'()*+,;=:@%/?#-]*")
_TIME = "%Y-%m-%dT%H:%M:%SZ"
_BROKEN = (sqlite3.Error, LookupError, ValueError, OSError)
"""What a part of the store the Inbox reads can fail with. Not one of them blanks the whole Inbox."""


def section(kind: str, *, answered: bool) -> str:
    """Where an item of that kind is: waiting for the Owner in Needs you, a note not yet read in For
    your info, and what was answered, ended or read in Done. A kind nobody knows is refused."""
    if kind == "note":
        return DONE if answered else FOR_YOUR_INFO
    if kind in WAITING_KINDS:
        return DONE if answered else NEEDS_YOU
    raise ValueError(f"The Inbox has no place for something of the kind {kind!r}.")


@dataclass(frozen=True)
class Item:
    """One card."""

    id: str
    """Stable from one reading to the next, for the screen to key by: 'request:12', 'note:3'."""
    kind: str
    """A kind of `WAITING_KINDS`, or 'note'."""
    line: str
    at: str
    """When it began (a note: when it was made). In Done: when it ended or was read."""
    agent: str = ""
    ref: str = ""
    """What it is about: a request's or a note's number, a Mission's number, an Agent, 'company'."""
    link: str = ""
    """A note's address inside the app, or ''."""
    read: bool = False
    outcome: str = ""
    """In Done, how it ended: a request's outcome, a Mission's state; '' for a note."""
    note: str = ""
    """For a note, its kind of `NOTE_KINDS`."""


@dataclass(frozen=True)
class Note:
    id: int
    kind: str
    line: str
    link: str
    agent: str
    made_at: str
    read_at: str | None


@dataclass(frozen=True)
class Listed:
    count: int
    """Every item of the section, the cards listed or not."""
    items: tuple[Item, ...]


@dataclass(frozen=True)
class View:
    needs_you: Listed
    for_your_info: Listed
    done: Listed
    unreadable: tuple[str, ...] = ()
    """The parts that could not be read this time ('requests', 'budgets', 'missions', 'notes'). What they
    would have added is missing, not none: the screen says so."""


def _at(moment: str) -> datetime:
    return datetime.strptime(moment, _TIME)


def _one_line(text: object, most: int) -> str:
    if not isinstance(text, str):
        return ""
    clean = "".join(ch for ch in text if ch.isprintable() or ch.isspace())
    clean = " ".join(clean.split())
    return clean if len(clean) <= most else clean[: most - 1].rstrip() + "…"


def _dollars(amount: float) -> str:
    return f"${amount:,.2f}"


def _note(row: tuple) -> Note:
    return Note(id=row[0], kind=row[1], line=row[2], link=row[3], agent=row[4], made_at=row[5], read_at=row[6])


_NOTE_COLUMNS = "id, kind, line, link, agent, made_at, read_at"


class Inbox:
    """The Inbox over one store. `board` is what touches the task board (for the Missions' states) or
    None; `names` says how Agents are named in a line, by their id."""

    def __init__(
        self,
        store: BrainStore,
        *,
        board: object = None,
        names: Mapping[str, str] | None = None,
        now: Callable[[], str] = utc_now,
    ) -> None:
        self._store = store
        self._board = board
        self._names = dict(names or {})
        self._now = now

    # ── notes: For your info ─────────────────────────────────────────────────

    def add_note(self, kind: str, line: str, *, link: str = "", agent: str = "") -> Note:
        """Keep a note for For your info. `link` is an address inside the app (it starts with one `/`),
        never an outside address: a note can be made from text of a page. The line is cut to one line."""
        if kind not in NOTE_KINDS:
            raise ValueError(f"A note is one of: {', '.join(NOTE_KINDS)}.")
        line = _one_line(line, MAX_LINE)
        if not line:
            raise ValueError("A note needs a line to say.")
        if link and (len(link) > MAX_LINK or not _LINK.fullmatch(link)):
            raise ValueError("A note's link is an address inside the app, such as /joybot-settings.")
        if agent and not _AGENT.fullmatch(agent):
            raise ValueError("A note names its Agent by the Agent's id.")
        at = self._now()
        cutoff = self._cutoff()

        def work(db: sqlite3.Connection) -> int:
            made = db.execute(
                "INSERT INTO inbox_notes (kind, line, link, agent, made_at) VALUES (?, ?, ?, ?, ?)",
                (kind, line, link, agent, at),
            ).lastrowid
            db.execute("DELETE FROM inbox_notes WHERE read_at IS NOT NULL AND read_at < ?", (cutoff,))
            # Over the most: the read ones go first, then the oldest. The note just made is the last to go.
            db.execute(
                "DELETE FROM inbox_notes WHERE id IN (SELECT id FROM inbox_notes ORDER BY (read_at IS NULL), id"
                " LIMIT (SELECT max(0, count(*) - ?) FROM inbox_notes))",
                (MOST_NOTES,),
            )
            return made

        made = self._store.write(work)
        return Note(id=made, kind=kind, line=line, link=link, agent=agent, made_at=at, read_at=None)

    def mark_read(self, note_id: int) -> Note:
        """The Owner has read it: it is in Done from now. Read again, it keeps the time it was first read."""
        at = self._now()

        def work(db: sqlite3.Connection) -> tuple:
            db.execute("UPDATE inbox_notes SET read_at = ? WHERE id = ? AND read_at IS NULL", (at, note_id))
            found = db.execute(f"SELECT {_NOTE_COLUMNS} FROM inbox_notes WHERE id = ?", (note_id,)).fetchone()
            if found is None:
                raise LookupError(f"There is no note {note_id}.")
            return found

        return _note(self._store.write(work))

    def forget(self) -> int:
        """Forget the notes that were read more than 30 days ago. How many went."""
        cutoff = self._cutoff()
        return self._store.write(
            lambda db: db.execute("DELETE FROM inbox_notes WHERE read_at IS NOT NULL AND read_at < ?", (cutoff,)).rowcount
        )

    def _cutoff(self) -> str:
        return (_at(self._now()) - timedelta(days=DONE_KEPT_DAYS)).strftime(_TIME)

    # ── the three sections ───────────────────────────────────────────────────

    def look(self, *, today_from: str, waiting_agents: Iterable[str] = ()) -> View:
        """Everything for the Owner, in its three sections, newest first. `today_from` is the Owner's
        local midnight (UTC), what a day's Budget is counted from. `waiting_agents` are the Agents the
        engine says wait for the Owner: that is the engine's own state, which the store does not hold."""
        asking = tuple(dict.fromkeys(waiting_agents))
        for agent in asking:
            if not _AGENT.fullmatch(agent):
                raise ValueError("An Agent is named by its id.")
        placed: dict[str, list[Item]] = {name: [] for name in SECTIONS}
        unreadable: list[str] = []
        by_agent: set[str] = set()

        def read(part: str, work: Callable[[], Iterable[tuple[Item, bool]]]) -> None:
            try:
                for item, answered in work():
                    placed[section(item.kind, answered=answered)].append(item)
            except _BROKEN:
                unreadable.append(part)

        def requests() -> Iterable[tuple[Item, bool]]:
            books = Books(self._store, now=self._now)
            for request in books.requests(waiting=True, limit=MAX_ITEMS):
                by_agent.add(request.agent)
                yield self._request(request), False
            for request in books.requests(waiting=False, since=self._cutoff(), limit=MAX_ITEMS):
                yield self._request(request), True

        read("requests", requests)
        read("budgets", lambda: ((item, False) for item in self._budgets(today_from)))
        read("missions", self._missions)
        read("notes", self._notes)
        # An Agent already shown for its request is not shown a second time.
        placed[NEEDS_YOU] += [self._waiting(agent) for agent in asking if agent not in by_agent]
        shown = {name: sorted(items, key=lambda item: item.at, reverse=True) for name, items in placed.items()}
        counts = {name: len(items) for name, items in shown.items()}
        try:
            counts[FOR_YOUR_INFO] = self._store.read("SELECT count(*) FROM inbox_notes WHERE read_at IS NULL")[0][0]
        except sqlite3.Error:
            pass  # already said unreadable above
        return View(
            *(Listed(counts[name], tuple(shown[name][:MAX_ITEMS])) for name in SECTIONS), unreadable=tuple(unreadable)
        )

    def _name(self, agent: str) -> str:
        return self._names.get(agent) or agent

    def _request(self, request: Request) -> Item:
        answered = request.outcome is not None
        return Item(
            id=f"request:{request.id}", kind="request", line=_one_line(request.summary, MAX_LINE),
            at=(request.decided_at if answered else request.asked_at) or request.asked_at, agent=request.agent,
            ref=str(request.id), outcome=request.outcome or "",
        )

    def _waiting(self, agent: str) -> Item:
        return Item(
            id=f"agent_waiting:{agent}", kind="agent_waiting", line=f"{self._name(agent)} is waiting for you.",
            at=self._now(), agent=agent, ref=agent,
        )

    def _budgets(self, today_from: str) -> list[Item]:
        books = Books(self._store, now=self._now)
        spent, budgets = books.spent(since=today_from), budget_rules.read_budgets(books.setting)
        found = []
        company = budget_rules.reached("", spent, budget_rules.Budgets(budgets.company_per_day, None))
        if company is not None:
            found.append(Item(
                id="budget:company", kind="budget", at=today_from, ref="company",
                line=f"Today's Company Budget of {_dollars(company.budget)} is used up.",
            ))
        own = budget_rules.Budgets(None, budgets.agent_per_day)
        for agent in sorted(spent.by_agent):
            reached = budget_rules.reached(agent, spent, own)
            if reached is not None:
                found.append(Item(
                    id=f"budget:{agent}", kind="budget", at=today_from, agent=agent, ref=agent,
                    line=f"{self._name(agent)}'s Budget for today, {_dollars(reached.budget)}, is used up.",
                ))
        return found

    def _notes(self) -> Iterable[tuple[Item, bool]]:
        unread = self._store.read(
            f"SELECT {_NOTE_COLUMNS} FROM inbox_notes WHERE read_at IS NULL ORDER BY made_at DESC, id DESC LIMIT ?",
            (MAX_ITEMS,),
        )
        read = self._store.read(
            f"SELECT {_NOTE_COLUMNS} FROM inbox_notes WHERE read_at IS NOT NULL AND read_at >= ?"
            " ORDER BY read_at DESC, id DESC LIMIT ?",
            (self._cutoff(), MAX_ITEMS),
        )
        for row in unread + read:
            note = _note(row)
            answered = note.read_at is not None
            yield Item(
                id=f"note:{note.id}", kind="note", line=note.line, at=note.read_at or note.made_at, agent=note.agent,
                ref=str(note.id), link=note.link, read=answered, note=note.kind,
            ), answered

    # ── what Missions ask ────────────────────────────────────────────────────

    def _missions(self) -> Iterable[tuple[Item, bool]]:
        books = MissionBooks(self._store, now=self._now)
        for mission in books.list(limit=MAX_ITEMS, finished_since=self._cutoff()):
            if mission.ended_at is not None:
                yield Item(
                    id=f"mission:{mission.id}:ended", kind="mission", line=_one_line(mission.sentence, MAX_LINE),
                    at=mission.ended_at, agent=mission.lead, ref=str(mission.id), outcome=mission.state,
                ), True
                continue
            seen = books.look(mission.id, self._board)
            if seen is not None:
                for item in self._asks(books, seen):
                    yield item, False

    def _asks(self, books: MissionBooks, seen: object) -> list[Item]:
        """What one Mission asks of the Owner, each ask on a line of its own: the Chief of Staff once for
        each worker that stopped for good, a team's own Budget when it is used up, and otherwise the Mission
        itself when only the Owner can move it on. A team whose workers stopped is not also said to be stuck."""
        mission = seen.mission
        sentence = _one_line(mission.sentence, 120)
        found = []
        problems = teams.problems(seen)
        for problem in problems:
            found.append(Item(
                id=f"worker_stopped:{mission.id}:{problem['position']}", kind="worker_stopped", agent=problem["agent"],
                ref=f"{mission.id}:{problem['position']}", at=mission.started_at,
                line=_one_line(
                    f"{self._name(problem['agent'])} stopped on \"{problem['title']}\" in Mission {mission.id}.", MAX_LINE
                ),
            ))
        if any(kept.copy for kept, _ in seen.tasks) and self._budget_used_up(books, mission.id):
            found.append(Item(
                id=f"mission_budget:{mission.id}", kind="mission_budget", agent=mission.lead, ref=str(mission.id),
                at=mission.started_at, line=_one_line(f"Mission {mission.id}'s Budget is used up: {sentence}", MAX_LINE),
            ))
        words = None if problems else self._needs_owner(mission)
        if words:
            found.append(Item(
                id=f"mission:{mission.id}", kind="mission", agent=mission.lead, ref=str(mission.id),
                at=mission.started_at, line=_one_line(f"Mission {mission.id} {words}: {sentence}", MAX_LINE),
            ))
        return found

    @staticmethod
    def _budget_used_up(books: MissionBooks, mission_id: int) -> bool:
        """A Budget that cannot be read counts as used up, as the guard holds the team's workers then."""
        try:
            return books.budget_reached(mission_id) is not None
        except _BROKEN:
            return True

    def _needs_owner(self, mission: object) -> str | None:
        """What a Mission waits for from the Owner alone, in words; None when it does not."""
        state = mission.state
        if state == "for_owner":
            return "is ready for your decision"
        if state == "failed":
            return "could not be finished"
        if state in PLANNABLE and mission.plan_refusals >= REFUSALS_MOST:
            return "has no Plan and takes no more"
        if state == "planning" and (_at(self._now()) - _at(mission.started_at)).total_seconds() > PLAN_WAIT_S:
            return "has no Plan yet"
        return None
