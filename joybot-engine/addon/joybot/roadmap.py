"""The Roadmap: each Workspace's cards, shared by the Owner and the Agents of that Workspace.

A table of Joyfillia's own in the store, not the engine's task board, whose columns and fields are
not the Roadmap's. The Owner may do everything from his page. An Agent sees the cards of the
Workspaces it is in, adds cards only where it is a Member, and moves or changes only a card it is
on. The Chief of Staff acts for the Owner: it sees and moves every card (its "Tidy").
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from .access import CHIEF_OF_STAFF
from .store import OWNER, BrainStore, Workspace

COLUMNS = ("idea", "backlog", "progress", "testing", "done")
"""Idea bank, Backlog, In progress, Testing, Done."""
PRIORITIES = ("must", "nice", "considering", "unlikely")
"""Must-have, Nice-to-have, Considering, Unlikely."""
COLUMN_NAMES = dict(zip(COLUMNS, ("Idea bank", "Backlog", "In progress", "Testing", "Done"), strict=True))
PRIORITY_NAMES = dict(zip(PRIORITIES, ("Must-have", "Nice-to-have", "Considering", "Unlikely"), strict=True))

MAX_TITLE = 200
MAX_TEXT = 4000
MAX_AREA = 30
MAX_AGENT = 64
MAX_SESSION = 200
MAX_CARDS = 500
"""Most cards one Workspace's page is given, the newest first within a column."""

_FIELDS = "id, workspace_id, title, text, col, priority, area, agent, session_id, created_by, created_at, updated_at"
_CHANGEABLE = ("title", "text", "column", "priority", "area", "agent", "session_id")
_NOT_ON_IT = (
    "You are not on that card, so you cannot move or change it. Only the Owner, or the Agent on it, can. "
    "Add a card of your own, or tell the Owner."
)


@dataclass(frozen=True)
class Card:
    id: int
    workspace_id: int
    title: str
    text: str
    column: str
    priority: str
    area: str
    agent: str
    """The Agent on it. '': nobody."""
    session_id: str
    """The Session it was handed to. '': none."""
    created_by: str
    created_at: str
    updated_at: str


def _card(row: tuple) -> Card:
    return Card(*row)


def _checked(field: str, value: Any) -> str:
    """One field, as it is kept. Refused in words, as a ValueError, when it cannot be."""
    if not isinstance(value, str):
        raise ValueError(f"The card's {field} must be words.")
    value = value.strip()
    if field == "title":
        if not value:
            raise ValueError("A card needs a title.")
        if len(value) > MAX_TITLE:
            raise ValueError(f"A card's title is at most {MAX_TITLE} characters.")
    elif field == "column":
        if value not in COLUMNS:
            raise ValueError("That is not a column of the Roadmap: " + ", ".join(COLUMNS) + ".")
    elif field == "priority":
        if value not in PRIORITIES:
            raise ValueError("That is not a priority: " + ", ".join(PRIORITIES) + ".")
    elif field == "area":
        if len(value) > MAX_AREA:
            raise ValueError(f"A card's area is one short word, at most {MAX_AREA} characters.")
    elif field == "text":
        if len(value) > MAX_TEXT:
            raise ValueError(f"A card's text is at most {MAX_TEXT} characters.")
    elif field == "agent":
        if len(value) > MAX_AGENT:
            raise ValueError("That is not an Agent.")
    elif field == "session_id":
        if len(value) > MAX_SESSION:
            raise ValueError("That is not a Session.")
    return value


class Roadmap:
    def __init__(self, store: BrainStore) -> None:
        self._store = store

    # ── reading ──────────────────────────────────────────────────────────────

    def cards(self, workspace_id: int) -> list[Card]:
        rows = self._store.read(
            f"SELECT {_FIELDS} FROM roadmap_cards WHERE workspace_id = ? ORDER BY updated_at DESC, id DESC LIMIT ?",
            (workspace_id, MAX_CARDS),
        )
        return [_card(row) for row in rows]

    def get(self, card_id: int) -> Card:
        rows = self._store.read(f"SELECT {_FIELDS} FROM roadmap_cards WHERE id = ?", (card_id,))
        if not rows:
            raise LookupError(f"There is no card {card_id}.")
        return _card(rows[0])

    def in_progress(self) -> dict[int, int]:
        """How many cards are In progress, by Workspace. A Workspace with none is not in it."""
        rows = self._store.read(
            "SELECT workspace_id, count(*) FROM roadmap_cards WHERE col = 'progress' GROUP BY workspace_id"
        )
        return {workspace_id: count for workspace_id, count in rows}

    # ── the Owner ────────────────────────────────────────────────────────────

    def add(
        self,
        workspace_id: int,
        title: str,
        *,
        created_by: str = OWNER,
        text: str = "",
        column: str = "idea",
        priority: str = "considering",
        area: str = "",
        agent: str = "",
    ) -> Card:
        values = {
            "title": _checked("title", title),
            "text": _checked("text", text),
            "column": _checked("column", column),
            "priority": _checked("priority", priority),
            "area": _checked("area", area),
            "agent": _checked("agent", agent),
        }

        def work(db: sqlite3.Connection) -> int:
            if db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone() is None:
                raise LookupError(f"There is no Workspace {workspace_id}.")
            now = self._store._now()
            return db.execute(
                "INSERT INTO roadmap_cards (workspace_id, title, text, col, priority, area, agent, created_by,"
                " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (workspace_id, values["title"], values["text"], values["column"], values["priority"],
                 values["area"], values["agent"], created_by, now, now),
            ).lastrowid

        return self.get(self._store.write(work))

    def change(
        self,
        card_id: int,
        *,
        title: str | None = None,
        text: str | None = None,
        column: str | None = None,
        priority: str | None = None,
        area: str | None = None,
        agent: str | None = None,
        session_id: str | None = None,
    ) -> Card:
        given = {"title": title, "text": text, "column": column, "priority": priority, "area": area, "agent": agent,
                 "session_id": session_id}
        values = {field: _checked(field, value) for field, value in given.items() if value is not None}
        if not values:
            return self.get(card_id)
        assignments = ", ".join(f"{'col' if field == 'column' else field} = ?" for field in values)

        def work(db: sqlite3.Connection) -> None:
            changed = db.execute(
                f"UPDATE roadmap_cards SET {assignments}, updated_at = ? WHERE id = ?",
                (*values.values(), self._store._now(), card_id),
            ).rowcount
            if changed == 0:
                raise LookupError(f"There is no card {card_id}.")

        self._store.write(work)
        return self.get(card_id)

    def handed(self, card_id: int, *, agent: str, session_id: str = "") -> Card:
        """The card was handed to a Session with that Agent: it is In progress, and the Agent is on it."""
        if not _checked("agent", agent):
            raise ValueError("Say which Agent the card is handed to.")
        return self.change(card_id, column="progress", agent=agent, session_id=session_id)

    def delete(self, card_id: int) -> None:
        def work(db: sqlite3.Connection) -> None:
            if db.execute("DELETE FROM roadmap_cards WHERE id = ?", (card_id,)).rowcount == 0:
                raise LookupError(f"There is no card {card_id}.")

        self._store.write(work)

    # ── an Agent ─────────────────────────────────────────────────────────────

    def agent_cards(self, agent: str, workspaces: Sequence[Workspace], *, workspace: str | None = None) -> list[Card]:
        """The cards that Agent may see: of the Workspaces it is a Member or Reader of, or, for the
        Chief of Staff, of every Workspace. `workspace` names one of them."""
        seen = _seen_by(agent, workspaces)
        if workspace and workspace.strip():
            seen = [_named(workspace, seen, "You are not in a Workspace called")]
        return [card for place in seen for card in self.cards(place.id)]

    def agent_add(
        self,
        agent: str,
        workspaces: Sequence[Workspace],
        *,
        title: str,
        workspace: str | None,
        text: str = "",
        column: str = "idea",
        priority: str = "considering",
        area: str = "",
    ) -> Card:
        """A card the Agent adds, in a Workspace it is a Member of. The Agent is on it."""
        mine = [place for place in workspaces if agent in place.member_ids]
        if workspace and workspace.strip():
            place = _named(workspace, mine, "You are not a Member of a Workspace called")
        elif len(mine) == 1:
            place = mine[0]
        elif not mine:
            raise PermissionError("You are not a Member of any Workspace, so you cannot add a card.")
        else:
            raise PermissionError("Say which Workspace the card is for: " + ", ".join(p.name for p in mine) + ".")
        return self.add(
            place.id, title, created_by=agent, text=text, column=column, priority=priority, area=area, agent=agent
        )

    def agent_change(self, agent: str, workspaces: Sequence[Workspace], card_id: int, /, **fields: Any) -> Card:
        """Move or change a card. Only a card the Agent is on, in a Workspace it can see; the Chief of
        Staff any card. An Agent may take itself off its card, not put another on it."""
        unknown = set(fields) - {"title", "text", "column", "priority", "area", "agent"}
        if unknown:
            raise ValueError("A card has no " + ", ".join(sorted(unknown)) + ".")
        try:
            card = self.get(card_id)
        except LookupError:
            raise PermissionError(f"There is no card {card_id} that you can see.") from None
        if card.workspace_id not in {place.id for place in _seen_by(agent, workspaces)}:
            raise PermissionError(f"There is no card {card_id} that you can see.")
        if agent != CHIEF_OF_STAFF:
            if card.agent != agent:
                raise PermissionError(_NOT_ON_IT)
            if fields.get("agent") not in (None, "", agent):
                raise PermissionError("Only the Owner puts another Agent on a card.")
        return self.change(card_id, **fields)


def _seen_by(agent: str, workspaces: Sequence[Workspace]) -> list[Workspace]:
    if agent == CHIEF_OF_STAFF:
        return list(workspaces)
    return [place for place in workspaces if agent in place.member_ids or agent in place.reader_ids]


def _named(name: str, places: Sequence[Workspace], refusal: str) -> Workspace:
    wanted = name.strip().lower()
    for place in places:
        if place.name.strip().lower() == wanted:
            return place
    raise PermissionError(f'{refusal} "{name.strip()}".')


# ── the Agents' tool ─────────────────────────────────────────────────────────

ROADMAP_TOOL = {
    "name": "roadmap",
    "description": (
        "The Roadmap the Owner and the Agents of a Workspace share: cards in five columns, idea (Idea bank), "
        "backlog, progress (In progress), testing and done. Use 'list' to see the cards. Use 'add' for a new "
        "piece of work; you are on the card you add. When you start work on a card you are on, move it to "
        "progress; when it is ready for the Owner to try, move it to testing; never to done unless the Owner "
        "said so. You can move or change only a card you are on."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["list", "add", "move", "change"]},
            "workspace": {"type": "string", "description": "The Workspace's name. Needed when you are in several."},
            "card": {"type": "integer", "description": "The card's number, for move and change."},
            "title": {"type": "string", "description": "A short title."},
            "text": {"type": "string", "description": "What the work is, in a few sentences."},
            "column": {"type": "string", "enum": list(COLUMNS)},
            "priority": {"type": "string", "enum": list(PRIORITIES)},
            "area": {"type": "string", "description": "One short word for the part of the work, e.g. site, sales."},
        },
        "required": ["action"],
    },
}


def _shown(card: Card, names: dict[int, str]) -> dict:
    return {
        "card": card.id,
        "workspace": names.get(card.workspace_id, ""),
        "title": card.title,
        "text": card.text,
        "column": card.column,
        "priority": card.priority,
        "area": card.area,
        "on_it": card.agent or None,
    }


def use_tool(store: BrainStore, agent: str, args: dict[str, Any]) -> dict:
    """One call of the Agents' tool. Gives the answer's fields; a refusal raises PermissionError or
    ValueError with words the Agent can act on."""
    workspaces = store.workspaces()
    names = {place.id: place.name for place in workspaces}
    board = Roadmap(store)
    action = args.get("action")
    workspace = args.get("workspace") if isinstance(args.get("workspace"), str) else None
    fields = {key: args[key] for key in ("title", "text", "column", "priority", "area") if key in args}

    if action == "list":
        return {"cards": [_shown(card, names) for card in board.agent_cards(agent, workspaces, workspace=workspace)]}
    if action == "add":
        if "title" not in fields:
            raise ValueError("A card needs a title.")
        return {"card": _shown(board.agent_add(agent, workspaces, workspace=workspace, **fields), names)}
    if action in ("move", "change"):
        number = args.get("card")
        if isinstance(number, str) and number.strip().isdecimal():
            number = int(number.strip())
        if not isinstance(number, int) or isinstance(number, bool):
            raise ValueError("Say which card, with its number.")
        if action == "move" and set(fields) != {"column"}:
            raise ValueError("To move a card, give only its new column.")
        return {"card": _shown(board.agent_change(agent, workspaces, number, **fields), names)}
    raise ValueError("Say what to do: list, add, move or change.")
