"""The Brain's store: one SQLite file that every Agent's copy of the add-on opens.

Standard library only, so it can be tested and reasoned about without Hermes. Several
programs write to the file at once (the engine, tasks it starts, the web API), so every
write is one short transaction and opening retries while another program holds the file.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

STORE_FILE = "brain.db"
PROBLEMS_FILE = "problems.jsonl"
MAX_TEXT = 2000
"""Longest Memory, in characters. A Memory is one piece of knowledge, not a document."""

OWNER = "owner"
LAYERS = ("company", "workspace")
SOURCE_KINDS = ("conversation", "notes", "owner")

_WRITE_ATTEMPTS = 8
_WRITE_WAIT_S = 0.05
_MAX_QUERY_WORDS = 12
_MAX_WORD_CHARS = 64
_WORD = re.compile(r"[^\W_]+")


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class Memory:
    """One recorded piece of knowledge, with where it came from."""

    id: int
    text: str
    layer: str
    """'company' or 'workspace'."""
    workspace_id: int | None
    """Set exactly when the layer is 'workspace'."""
    recorded_by: str
    """'owner', or the id of the Agent that recorded it."""
    stated_by_owner: bool
    """False means an Agent inferred it."""
    source_kind: str
    """'conversation', 'notes' (the Agent's own notes) or 'owner' (typed on the Brain screen)."""
    source_ref: str
    """The conversation it came from, or ''."""
    recorded_at: str
    edited_at: str | None


@dataclass(frozen=True)
class Scope:
    """What a reader may see."""

    company: bool
    workspace_ids: frozenset[int]
    everything: bool = False


EVERYTHING = Scope(company=True, workspace_ids=frozenset(), everything=True)
"""The Owner's view."""


def fts_query(text: str, *, prefix: bool = False) -> str:
    """Turn anything a person or a model typed into a safe keyword query. '' means nothing to search for."""
    words = [word[:_MAX_WORD_CHARS] for word in _WORD.findall(text) if len(word) > 1][:_MAX_QUERY_WORDS]
    return " OR ".join(f'"{word}"*' if prefix else f'"{word}"' for word in words)


def note_problem(folder: Path, *, agent: str, operation: str, error: BaseException) -> None:
    """Record that the Brain failed at something, for the Brain screen to show.

    Hermes catches and logs an add-on's errors where the Owner never looks. Only the kind
    of error is kept: its message can quote what the Agent was trying to save.
    """
    line = {"at": utc_now(), "agent": agent, "operation": operation, "error": type(error).__name__}
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / PROBLEMS_FILE).open("a", encoding="utf-8") as out:
            out.write(json.dumps(line) + "\n")
    except OSError:
        pass  # nowhere left to report to; the turn must still go on


def last_problem(folder: Path) -> dict | None:
    try:
        lines = (folder / PROBLEMS_FILE).read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1]) if lines else None
    except (OSError, ValueError):
        return None


_SCHEMA = (
    # 1: Memories and their keyword index.
    (
        """
        CREATE TABLE memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            layer TEXT NOT NULL CHECK (layer IN ('company', 'workspace')),
            workspace_id INTEGER,
            recorded_by TEXT NOT NULL,
            stated_by_owner INTEGER NOT NULL,
            source_kind TEXT NOT NULL,
            source_ref TEXT NOT NULL DEFAULT '',
            recorded_at TEXT NOT NULL,
            edited_at TEXT,
            CHECK ((layer = 'workspace') = (workspace_id IS NOT NULL))
        )
        """,
        "CREATE INDEX memories_by_place ON memories (layer, workspace_id, recorded_at)",
        """
        CREATE VIRTUAL TABLE memories_fts USING fts5(
            text, content='memories', content_rowid='id', tokenize="unicode61 remove_diacritics 2"
        )
        """,
        # Deleted words are wiped from the index, not just unlinked (spec 7.4: deleting is for real).
        "INSERT INTO memories_fts (memories_fts, rank) VALUES ('secure-delete', 1)",
        """
        CREATE TRIGGER memories_added AFTER INSERT ON memories BEGIN
            INSERT INTO memories_fts (rowid, text) VALUES (new.id, new.text);
        END
        """,
        """
        CREATE TRIGGER memories_removed AFTER DELETE ON memories BEGIN
            INSERT INTO memories_fts (memories_fts, rowid, text) VALUES ('delete', old.id, old.text);
        END
        """,
        """
        CREATE TRIGGER memories_reworded AFTER UPDATE OF text ON memories BEGIN
            INSERT INTO memories_fts (memories_fts, rowid, text) VALUES ('delete', old.id, old.text);
            INSERT INTO memories_fts (rowid, text) VALUES (new.id, new.text);
        END
        """,
    ),
)

_COLUMNS = "id, text, layer, workspace_id, recorded_by, stated_by_owner, source_kind, source_ref, recorded_at, edited_at"


def _is_busy(error: sqlite3.OperationalError) -> bool:
    message = str(error).lower()
    return "locked" in message or "busy" in message


def _memory(row: tuple) -> Memory:
    return Memory(
        id=row[0], text=row[1], layer=row[2], workspace_id=row[3], recorded_by=row[4],
        stated_by_owner=bool(row[5]), source_kind=row[6], source_ref=row[7], recorded_at=row[8], edited_at=row[9],
    )


def _checked_text(text: str) -> str:
    text = text.strip() if isinstance(text, str) else ""
    if not text:
        raise ValueError("A Memory cannot be empty.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"A Memory can be at most {MAX_TEXT} characters.")
    return text


def _checked_place(layer: str, workspace_id: int | None) -> None:
    if layer not in LAYERS:
        raise ValueError("A Memory lives in Company memory or in a Workspace.")
    if (layer == "workspace") != (workspace_id is not None):
        raise ValueError("A Workspace Memory names its Workspace, and a Company Memory names none.")


class BrainStore:
    """One connection to the store in `folder`. Safe to call from several threads."""

    def __init__(
        self,
        folder: Path,
        *,
        now: Callable[[], str] = utc_now,
        attempts: int = 5,
        wait_s: float = 0.2,
        busy_ms: int = 5000,
    ) -> None:
        self._folder = Path(folder)
        self._now = now
        self._lock = threading.RLock()
        self._folder.mkdir(parents=True, exist_ok=True)
        self._db = self._open(attempts, wait_s, busy_ms)

    # ── opening ──────────────────────────────────────────────────────────────

    def _open(self, attempts: int, wait_s: float, busy_ms: int) -> sqlite3.Connection:
        # Two programs opening a brand-new file at the same moment: one of them is told
        # the file is locked straight away, whatever the busy timeout. Trying again works.
        for attempt in range(1, attempts + 1):
            db = sqlite3.connect(
                self._folder / STORE_FILE, timeout=busy_ms / 1000, isolation_level=None, check_same_thread=False
            )
            try:
                db.execute(f"PRAGMA busy_timeout = {int(busy_ms)}")
                db.execute("PRAGMA journal_mode = WAL")
                db.execute("PRAGMA secure_delete = ON")
                self._bring_up_to_date(db)
                return db
            except sqlite3.OperationalError as error:
                db.close()
                if not _is_busy(error) or attempt == attempts:
                    raise
                time.sleep(wait_s)
            except BaseException:
                db.close()
                raise
        raise AssertionError("unreachable")

    @staticmethod
    def _bring_up_to_date(db: sqlite3.Connection) -> None:
        if db.execute("PRAGMA user_version").fetchone()[0] >= len(_SCHEMA):
            return
        # IMMEDIATE, so two first openers cannot both create the tables.
        db.execute("BEGIN IMMEDIATE")
        try:
            have = db.execute("PRAGMA user_version").fetchone()[0]
            for step in _SCHEMA[have:]:
                for statement in step:
                    db.execute(statement)
            db.execute(f"PRAGMA user_version = {len(_SCHEMA)}")
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise

    def close(self) -> None:
        with self._lock:
            self._db.close()

    # ── writing ──────────────────────────────────────────────────────────────

    def _write(self, work: Callable[[sqlite3.Connection], object]):
        """Run `work` as one transaction. Nothing of it is kept unless all of it is."""
        with self._lock:
            for attempt in range(1, _WRITE_ATTEMPTS + 1):
                try:
                    self._db.execute("BEGIN IMMEDIATE")
                except sqlite3.OperationalError as error:
                    # With several programs writing, SQLite now and then says "locked" at once
                    # instead of waiting out the busy timeout. Nothing has started, so ask again.
                    if not _is_busy(error) or attempt == _WRITE_ATTEMPTS:
                        raise
                    time.sleep(_WRITE_WAIT_S * attempt)
                    continue
                try:
                    result = work(self._db)
                    self._db.execute("COMMIT")
                    return result
                except BaseException:
                    self._db.execute("ROLLBACK")
                    raise
            raise AssertionError("unreachable")

    def record(
        self,
        *,
        text: str,
        layer: str,
        workspace_id: int | None,
        recorded_by: str,
        stated_by_owner: bool,
        source_kind: str,
        source_ref: str = "",
    ) -> Memory:
        text = _checked_text(text)
        _checked_place(layer, workspace_id)
        if source_kind not in SOURCE_KINDS:
            raise ValueError("A Memory comes from a conversation, an Agent's notes or the Owner.")
        if not recorded_by:
            raise ValueError("A Memory names who recorded it.")

        def work(db: sqlite3.Connection) -> int:
            return db.execute(
                "INSERT INTO memories (text, layer, workspace_id, recorded_by, stated_by_owner, source_kind,"
                " source_ref, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (text, layer, workspace_id, recorded_by, int(stated_by_owner), source_kind, source_ref, self._now()),
            ).lastrowid

        return self._existing(self._write(work))

    def correct(self, memory_id: int, text: str) -> Memory:
        """The Owner's correction: the new words replace the old, and count as stated by the Owner."""
        text = _checked_text(text)
        self._change(memory_id, "text = ?, stated_by_owner = 1, edited_at = ?", (text, self._now()))
        return self._existing(memory_id)

    def move(self, memory_id: int, *, layer: str, workspace_id: int | None) -> Memory:
        _checked_place(layer, workspace_id)
        self._change(memory_id, "layer = ?, workspace_id = ?", (layer, workspace_id))
        return self._existing(memory_id)

    def replace_note(self, *, recorded_by: str, old_text: str, new_text: str) -> Memory | None:
        """An Agent rewrote one of its own notes: reword the Memory that came from it. None when there is none."""
        new_text = _checked_text(new_text)

        def work(db: sqlite3.Connection) -> int | None:
            row = db.execute(
                "SELECT id FROM memories WHERE source_kind = 'notes' AND recorded_by = ? AND text = ?"
                " ORDER BY id DESC LIMIT 1",
                (recorded_by, old_text.strip()),
            ).fetchone()
            if row is None:
                return None
            db.execute("UPDATE memories SET text = ?, edited_at = ? WHERE id = ?", (new_text, self._now(), row[0]))
            return row[0]

        memory_id = self._write(work)
        return None if memory_id is None else self._existing(memory_id)

    def delete(self, memory_id: int) -> bool:
        """Remove a Memory for real: its row, its index entry, and the bytes they occupied."""
        removed = self._write(lambda db: db.execute("DELETE FROM memories WHERE id = ?", (memory_id,)).rowcount > 0)
        if removed:
            with self._lock:
                # The old words also sit in the write-ahead file until it is folded in.
                try:
                    self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                except sqlite3.OperationalError:
                    pass  # another program is reading; its own next checkpoint clears it
        return removed

    def _change(self, memory_id: int, assignments: str, values: tuple) -> None:
        def work(db: sqlite3.Connection) -> None:
            if db.execute(f"UPDATE memories SET {assignments} WHERE id = ?", (*values, memory_id)).rowcount == 0:
                raise LookupError(f"There is no Memory {memory_id}.")

        self._write(work)

    # ── reading ──────────────────────────────────────────────────────────────

    def get(self, memory_id: int) -> Memory | None:
        with self._lock:
            row = self._db.execute(f"SELECT {_COLUMNS} FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return None if row is None else _memory(row)

    def _existing(self, memory_id: int) -> Memory:
        memory = self.get(memory_id)
        if memory is None:
            raise LookupError(f"There is no Memory {memory_id}.")
        return memory

    @staticmethod
    def _within(scope: Scope) -> tuple[str, list]:
        """The SQL condition, on `m`, for what `scope` may see."""
        if scope.everything:
            return "1 = 1", []
        ids = sorted(scope.workspace_ids)
        parts = []
        if scope.company:
            parts.append("m.layer = 'company'")
        if ids:
            parts.append(f"(m.layer = 'workspace' AND m.workspace_id IN ({', '.join('?' * len(ids))}))")
        return (f"({' OR '.join(parts)})", ids) if parts else ("1 = 0", [])

    def search(self, query: str, scope: Scope, *, limit: int = 20, prefix: bool = False) -> list[Memory]:
        """Memories with any of the words in `query`. What the Owner stated first, then best match, then newest."""
        match = fts_query(query, prefix=prefix)
        if not match:
            return []
        where, values = self._within(scope)
        columns = ", ".join(f"m.{column}" for column in _COLUMNS.split(", "))
        with self._lock:
            rows = self._db.execute(
                f"SELECT {columns} FROM memories_fts JOIN memories m ON m.id = memories_fts.rowid"
                f" WHERE memories_fts MATCH ? AND {where}"
                " ORDER BY m.stated_by_owner DESC, bm25(memories_fts), m.recorded_at DESC, m.id DESC LIMIT ?",
                (match, *values, int(limit)),
            ).fetchall()
        return [_memory(row) for row in rows]

    def recent(self, scope: Scope, *, limit: int = 50) -> list[Memory]:
        where, values = self._within(scope)
        columns = ", ".join(f"m.{column}" for column in _COLUMNS.split(", "))
        with self._lock:
            rows = self._db.execute(
                f"SELECT {columns} FROM memories m WHERE {where} ORDER BY m.recorded_at DESC, m.id DESC LIMIT ?",
                (*values, int(limit)),
            ).fetchall()
        return [_memory(row) for row in rows]

    def health(self) -> dict:
        with self._lock:
            return {
                "sqlite": sqlite3.sqlite_version,
                "journal": self._db.execute("PRAGMA journal_mode").fetchone()[0],
                "memories": self._db.execute("SELECT count(*) FROM memories").fetchone()[0],
            }
