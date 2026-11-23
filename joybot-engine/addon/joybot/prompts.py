"""Saved prompts: each Workspace keeps the Owner's prompts, a name and the words, at most 50.

They are the Owner's alone. No tool of an Agent reaches them: they are kept and read only through
the Owner's doors. A prompt only fills the message box on the screen; nothing here sends it.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

from .store import BrainStore

MAX_PROMPTS = 50
"""Most prompts one Workspace keeps."""
MAX_NAME = 80
MAX_WORDS = 8000

_FIELDS = "id, workspace_id, name, words, created_at, updated_at"


@dataclass(frozen=True)
class Prompt:
    id: int
    workspace_id: int
    name: str
    words: str
    created_at: str
    updated_at: str


def _checked(field: str, value: Any) -> str:
    """One field, as it is kept. Refused in words, as a ValueError, when it cannot be."""
    if not isinstance(value, str):
        raise ValueError(f"A prompt's {field} must be words.")
    value = value.strip()
    if not value:
        raise ValueError("A prompt needs a name." if field == "name" else "A prompt needs words.")
    limit = MAX_NAME if field == "name" else MAX_WORDS
    if len(value) > limit:
        raise ValueError(f"A prompt's {field} is at most {limit} characters.")
    return value


class Prompts:
    def __init__(self, store: BrainStore) -> None:
        self._store = store

    def prompts(self, workspace_id: int) -> list[Prompt]:
        """That Workspace's prompts, the newest first."""
        rows = self._store.read(
            f"SELECT {_FIELDS} FROM saved_prompts WHERE workspace_id = ? ORDER BY created_at DESC, id DESC",
            (workspace_id,),
        )
        return [Prompt(*row) for row in rows]

    def get(self, prompt_id: int) -> Prompt:
        rows = self._store.read(f"SELECT {_FIELDS} FROM saved_prompts WHERE id = ?", (prompt_id,))
        if not rows:
            raise LookupError(f"There is no prompt {prompt_id}.")
        return Prompt(*rows[0])

    def save(self, workspace_id: int, name: str, words: str) -> Prompt:
        name, words = _checked("name", name), _checked("words", words)

        def work(db: sqlite3.Connection) -> int:
            if db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone() is None:
                raise LookupError(f"There is no Workspace {workspace_id}.")
            kept = db.execute("SELECT count(*) FROM saved_prompts WHERE workspace_id = ?", (workspace_id,)).fetchone()[0]
            if kept >= MAX_PROMPTS:
                raise ValueError(
                    f"This Workspace already has {MAX_PROMPTS} saved prompts, the most it keeps. "
                    "Delete one to save another."
                )
            now = self._store._now()
            return db.execute(
                "INSERT INTO saved_prompts (workspace_id, name, words, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (workspace_id, name, words, now, now),
            ).lastrowid

        return self.get(self._store.write(work))

    def rename(self, prompt_id: int, name: str) -> Prompt:
        name = _checked("name", name)

        def work(db: sqlite3.Connection) -> None:
            changed = db.execute(
                "UPDATE saved_prompts SET name = ?, updated_at = ? WHERE id = ?", (name, self._store._now(), prompt_id)
            ).rowcount
            if changed == 0:
                raise LookupError(f"There is no prompt {prompt_id}.")

        self._store.write(work)
        return self.get(prompt_id)

    def delete(self, prompt_id: int) -> None:
        def work(db: sqlite3.Connection) -> None:
            if db.execute("DELETE FROM saved_prompts WHERE id = ?", (prompt_id,)).rowcount == 0:
                raise LookupError(f"There is no prompt {prompt_id}.")

        self._store.write(work)
