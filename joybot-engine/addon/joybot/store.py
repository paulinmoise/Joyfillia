"""The Brain's store: one SQLite file that every Agent's copy of the add-on opens.

Standard library only, so it can be tested and reasoned about without Hermes. Several
programs write to the file at once (the engine, tasks it starts, the web API), so every
write is one short transaction and opening retries while another program holds the file.
"""

from __future__ import annotations

import json
import ntpath
import os
import posixpath
import re
import sqlite3
import threading
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NamedTuple

try:
    from . import same_words, shown, witness
except ImportError:  # loaded by its file alone, as several programs at once load it in the tests
    import importlib.util as _util

    def _beside(name: str):
        spec = _util.spec_from_file_location(f"joyfillia_store_{name}", Path(__file__).with_name(f"{name}.py"))
        module = _util.module_from_spec(spec)
        sys.modules[spec.name] = module  # a dataclass finds its module here
        spec.loader.exec_module(module)
        return module

    same_words, shown, witness = _beside("same_words"), _beside("shown"), _beside("witness")

STORE_FILE = "brain.db"
PROBLEMS_FILE = "problems.jsonl"
MAX_TEXT = 2000
"""Longest Memory, in characters. A Memory is one piece of knowledge, not a document."""
MAX_WORKSPACE_NAME = 60

OWNER = "owner"
LAYERS = ("company", "workspace")
SOURCE_KINDS = ("conversation", "notes", "owner", "folder")
FROM_FOLDER = "folder"
"""Who recorded a Memory taken from a note changed outside Joyfillia, once the Owner kept the change
(stage 4, phase 3). Never the Owner's own hand: another program wrote it."""

_WRITE_ATTEMPTS = 8
_WRITE_WAIT_S = 0.05
_WIPE_ATTEMPTS = 12
_WIPE_WAIT_S = 0.05
_MAX_QUERY_WORDS = 12
_MAX_WORD_CHARS = 64
_WORD = re.compile(r"[^\W_]+")
_OWNER_BOOST = 0.5
"""How much better a match must be to come before a similar one the Owner stated."""
_COMMON_WORDS = frozenset(
    "a an and are as at be but by do does for from had has have how i if in is it its me my of on or our so than"
    " that the their them then there these they this to us was we were what when where which who whom why will with"
    " you your".split()
)
"""English words that say nothing about the subject. Left out of what an Agent is given for, so a
question's "who is our" does not pull in every Memory that happens to contain them."""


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
    """True only for what the Owner typed or corrected on the Brain screen: their own hand."""
    source_kind: str
    """'conversation', 'notes' (the Agent's own notes) or 'owner' (typed on the Brain screen)."""
    source_ref: str
    """The conversation it came from, or ''."""
    recorded_at: str
    edited_at: str | None
    owner_reported: bool = False
    """The Agent that recorded it says the Owner said it. A report, not the Owner's own hand:
    an Agent can be told anything by a web page or an email."""
    page: str = ""
    """The page of the Workspace's notes it is written on (stage 4). '' means Notes."""


@dataclass(frozen=True)
class Scope:
    """What a reader may see."""

    company: bool
    workspace_ids: frozenset[int]
    everything: bool = False


EVERYTHING = Scope(company=True, workspace_ids=frozenset(), everything=True)
"""The Owner's view."""


@dataclass(frozen=True)
class Workspace:
    """One business or venture inside the Company, and the Agents assigned to it."""

    id: int
    name: str
    member_ids: tuple[str, ...]
    """Agents that read and write this Workspace's memory."""
    reader_ids: tuple[str, ...]
    """Agents that only read it."""
    memory_count: int
    folder: str | None = None
    """The folder its Agents work in. None for a Workspace made before it had one."""
    tint: str | None = None
    """The colour of its tile, as the name of one of the characters. None: the screens choose."""


def fts_query(text: str, *, prefix: bool = False, drop_common: bool = False) -> str:
    """Turn anything a person or a model typed into a safe keyword query. '' means nothing to search for.

    A single ASCII letter or digit is noise, unless it is the start of a word being typed (`prefix`).
    A single character of another script can be a whole word (빵, bread) and is kept.
    """
    words = [word for word in _WORD.findall(text) if len(word) > 1 or prefix or not word.isascii()]
    if drop_common:
        # Unless nothing else was asked: then the common words are all there is to go on.
        words = [word for word in words if word.lower() not in _COMMON_WORDS] or words
    words = [word[:_MAX_WORD_CHARS] for word in words][:_MAX_QUERY_WORDS]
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


class _NewColumn(NamedTuple):
    """A column a migration adds only when the table does not have it yet. SQLite has no
    `ADD COLUMN IF NOT EXISTS`, and a migration after 11 must survive a store put back to an
    earlier version with its later columns kept (test_store, commit da2b8b7a44)."""

    table: str
    column: str
    declaration: str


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
            text, content='memories', content_rowid='id', tokenize="porter unicode61 remove_diacritics 2"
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
    # 2: the Workspace register, and which Agents have loaded the Brain.
    (
        """
        CREATE TABLE workspaces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            created_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE workspace_agents (
            workspace_id INTEGER NOT NULL,
            agent_id TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('member', 'reader')),
            PRIMARY KEY (workspace_id, agent_id)
        )
        """,
        "CREATE TABLE agents_seen (agent_id TEXT PRIMARY KEY, at TEXT NOT NULL)",
    ),
    # 3: an Agent's report that the Owner said something is kept apart from the Owner's own hand,
    # and an Agent is remembered with the version of the add-on it loaded.
    (
        "ALTER TABLE memories ADD COLUMN owner_reported INTEGER NOT NULL DEFAULT 0",
        # Until now an Agent could set stated_by_owner itself. What the Owner later corrected stays theirs.
        """
        UPDATE memories SET owner_reported = 1, stated_by_owner = 0
        WHERE stated_by_owner = 1 AND recorded_by != 'owner' AND edited_at IS NULL
        """,
        "ALTER TABLE agents_seen ADD COLUMN version INTEGER NOT NULL DEFAULT 0",
    ),
    # 4: the books. What each model call cost, what Agents asked to send outside, and JoyBot's settings.
    (
        """
        CREATE TABLE spend (
            call_id TEXT PRIMARY KEY,
            agent TEXT NOT NULL,
            at TEXT NOT NULL,
            kind TEXT NOT NULL CHECK (kind IN ('turn', 'helper')),
            model TEXT NOT NULL,
            provider TEXT NOT NULL,
            input_tokens INTEGER NOT NULL,
            output_tokens INTEGER NOT NULL,
            cache_read_tokens INTEGER NOT NULL,
            cache_write_tokens INTEGER NOT NULL,
            cost_usd REAL
        )
        """,
        "CREATE INDEX spend_by_time ON spend (at)",
        """
        CREATE TABLE approvals (
            call_id TEXT PRIMARY KEY,
            agent TEXT NOT NULL,
            session_id TEXT NOT NULL,
            tool TEXT NOT NULL,
            kind TEXT NOT NULL,
            summary TEXT NOT NULL,
            detail TEXT NOT NULL,
            asked_at TEXT NOT NULL,
            outcome TEXT,
            decided_at TEXT
        )
        """,
        "CREATE INDEX approvals_by_outcome ON approvals (outcome, asked_at)",
        "CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    ),
    (
        # A tool call's id is unique only inside one conversation, and some models reuse it for the
        # same command. A request gets a number of its own; its conversation and call id find it.
        "ALTER TABLE approvals RENAME TO approvals_keyed_by_call",
        "DROP INDEX approvals_by_outcome",
        """
        CREATE TABLE approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT NOT NULL,
            agent TEXT NOT NULL,
            session_id TEXT NOT NULL,
            tool TEXT NOT NULL,
            kind TEXT NOT NULL,
            summary TEXT NOT NULL,
            detail TEXT NOT NULL,
            asked_at TEXT NOT NULL,
            outcome TEXT,
            decided_at TEXT
        )
        """,
        """
        INSERT INTO approvals (call_id, agent, session_id, tool, kind, summary, detail, asked_at, outcome, decided_at)
        SELECT call_id, agent, session_id, tool, kind, summary, detail, asked_at, outcome, decided_at
        FROM approvals_keyed_by_call ORDER BY asked_at, rowid
        """,
        "DROP TABLE approvals_keyed_by_call",
        "CREATE INDEX approvals_by_outcome ON approvals (outcome, asked_at)",
        "CREATE INDEX approvals_by_conversation ON approvals (session_id, call_id)",
    ),
    # 6: a call made on a subscription plan is told apart from one with no known price, and every
    # call keeps the conversation it was made in (a Mission's cost is added up from its conversations).
    (
        "ALTER TABLE spend ADD COLUMN billing TEXT NOT NULL DEFAULT 'unknown'",
        "UPDATE spend SET billing = 'priced' WHERE cost_usd IS NOT NULL",
        "ALTER TABLE spend ADD COLUMN session_id TEXT NOT NULL DEFAULT ''",
        "CREATE INDEX spend_by_conversation ON spend (session_id)",
    ),
    # 7: Missions. A Mission, the Tasks of its Plan as they are on Hermes's task board, and, for
    # every model call made inside a Task, which Task that was.
    (
        """
        CREATE TABLE missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sentence TEXT NOT NULL,
            workspace_id INTEGER NOT NULL,
            lead TEXT NOT NULL,
            lead_session TEXT NOT NULL DEFAULT '',
            model TEXT NOT NULL DEFAULT '',
            state TEXT NOT NULL,
            finish_line TEXT NOT NULL DEFAULT '',
            reviewer TEXT NOT NULL DEFAULT '',
            started_at TEXT NOT NULL,
            planned_at TEXT,
            ended_at TEXT,
            owners_call TEXT,
            plan_refusal TEXT NOT NULL DEFAULT ''
        )
        """,
        "CREATE INDEX missions_by_end ON missions (ended_at)",
        """
        CREATE TABLE mission_tasks (
            mission_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            board_id TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            agent TEXT NOT NULL,
            kind TEXT NOT NULL CHECK (kind IN ('task', 'review')),
            what TEXT NOT NULL DEFAULT '',
            finish_line TEXT NOT NULL DEFAULT '',
            after TEXT NOT NULL DEFAULT '[]',
            paused_for TEXT,
            paused_at TEXT,
            PRIMARY KEY (mission_id, position)
        )
        """,
        "ALTER TABLE spend ADD COLUMN task TEXT NOT NULL DEFAULT ''",
        "CREATE INDEX spend_by_task ON spend (task)",
    ),
    # 8: how many Plans of a Mission were refused. Every refusal is a model call the Owner pays
    # for, so a Boss that cannot get its Plan right is stopped after a few.
    ("ALTER TABLE missions ADD COLUMN plan_refusals INTEGER NOT NULL DEFAULT 0",),
    # 9: rounds. A Mission the Owner sent back takes a new Plan, and the Tasks of the Plan before
    # it are kept as history. A Task is now told apart by its Mission, its round and its number.
    (
        "ALTER TABLE missions ADD COLUMN round INTEGER NOT NULL DEFAULT 1",
        "ALTER TABLE mission_tasks RENAME TO mission_tasks_of_one_round",
        """
        CREATE TABLE mission_tasks (
            mission_id INTEGER NOT NULL,
            round INTEGER NOT NULL DEFAULT 1,
            position INTEGER NOT NULL,
            board_id TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            agent TEXT NOT NULL,
            kind TEXT NOT NULL CHECK (kind IN ('task', 'review')),
            what TEXT NOT NULL DEFAULT '',
            finish_line TEXT NOT NULL DEFAULT '',
            after TEXT NOT NULL DEFAULT '[]',
            paused_for TEXT,
            paused_at TEXT,
            PRIMARY KEY (mission_id, round, position)
        )
        """,
        """
        INSERT INTO mission_tasks (mission_id, round, position, board_id, title, agent, kind, what, finish_line,
            after, paused_for, paused_at)
        SELECT mission_id, 1, position, board_id, title, agent, kind, what, finish_line, after, paused_for, paused_at
        FROM mission_tasks_of_one_round
        """,
        "DROP TABLE mission_tasks_of_one_round",
    ),
    # 10: hand-offs to the Owner's own Claude Code or Codex program that are running now. They all
    # draw on one subscription, so only so many may run at once, for the whole Company.
    (
        """
        CREATE TABLE handoffs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            agent TEXT NOT NULL,
            program TEXT NOT NULL,
            started_at TEXT NOT NULL,
            ended_at TEXT
        )
        """,
        "CREATE INDEX handoffs_running ON handoffs (ended_at, started_at)",
    ),
    # A Workspace is a folder on the Owner's computer, with a tile of one colour.
    (
        "ALTER TABLE workspaces ADD COLUMN folder TEXT",
        "ALTER TABLE workspaces ADD COLUMN tint TEXT",
    ),
    # 12: the Roadmap. Each Workspace's cards, in five columns, which the Owner and its Agents share.
    (
        """
        CREATE TABLE IF NOT EXISTS roadmap_cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            text TEXT NOT NULL DEFAULT '',
            col TEXT NOT NULL CHECK (col IN ('idea', 'backlog', 'progress', 'testing', 'done')),
            priority TEXT NOT NULL CHECK (priority IN ('must', 'nice', 'considering', 'unlikely')),
            area TEXT NOT NULL DEFAULT '',
            agent TEXT NOT NULL DEFAULT '',
            session_id TEXT NOT NULL DEFAULT '',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS roadmap_cards_by_workspace ON roadmap_cards (workspace_id, col)",
    ),
    # 13: a team's workers (brief 016). Each worker's Task runs in its own copy of the Workspace's
    # folder, named here, and its copy ends merged or thrown away.
    (
        _NewColumn("mission_tasks", "copy", "TEXT NOT NULL DEFAULT ''"),
        _NewColumn("mission_tasks", "copy_ended", "TEXT"),
    ),
    # 14: which folder Joyfillia made for which Task on its board (brief 025). A card can be made by hand
    # naming any folder; a Task on the plan starts only in the folder recorded here for that very Task.
    (
        """
        CREATE TABLE IF NOT EXISTS task_folders (
            board_id TEXT PRIMARY KEY,
            folder TEXT NOT NULL,
            made_at TEXT NOT NULL
        )
        """,
    ),
    # 15: a mark that a team was started with a Budget of its own (brief 027). It tells a Budget that
    # was kept and then garbled or lost, which holds the team's workers, from a Mission made before.
    (_NewColumn("missions", "has_budget", "INTEGER NOT NULL DEFAULT 0"),),
    # Stage 4, phase 5: the nightly tidy-up (brief 044). What it asks the Owner and his answers, and
    # one line per night. A proposal names its Memories by id and keeps none of their words: a Memory
    # deleted on the Brain screen must not live on here. `about` makes a proposal the same one from
    # night to night: the pair's ids, or a digest of the shared words.
    (
        """
        CREATE TABLE IF NOT EXISTS tidy_proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK (kind IN ('same', 'company')),
            about TEXT NOT NULL,
            memory_ids TEXT NOT NULL,
            made_at TEXT NOT NULL,
            answer TEXT CHECK (answer IN ('merge', 'keep-both', 'move', 'leave')),
            answered_at TEXT,
            UNIQUE (kind, about)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS tidy_nights (
            night TEXT PRIMARY KEY,
            ran_at TEXT NOT NULL,
            merged INTEGER NOT NULL,
            proposed INTEGER NOT NULL,
            line TEXT NOT NULL
        )
        """,
    ),
    # The Inbox (stage 5): the notes of "For your info". What waits on the Owner is read from where it
    # lives and kept nowhere here; a note is read when `read_at` is set, and is forgotten 30 days later.
    (
        """
        CREATE TABLE IF NOT EXISTS inbox_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            line TEXT NOT NULL,
            link TEXT NOT NULL DEFAULT '',
            agent TEXT NOT NULL DEFAULT '',
            made_at TEXT NOT NULL,
            read_at TEXT
        )
        """,
        "CREATE INDEX IF NOT EXISTS inbox_notes_by_time ON inbox_notes (read_at, made_at)",
    ),
    # Saved prompts (stage 4, brief 045): each Workspace's, the Owner's alone, a name and the words.
    (
        """
        CREATE TABLE IF NOT EXISTS saved_prompts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            words TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS saved_prompts_by_workspace ON saved_prompts (workspace_id, created_at)",
    ),
    # Stage 7, phase 2b (brief 061): the highest serial of a signed thing seen for each purpose, so an
    # older one cannot be played again after a newer one (`signing.py`).
    (
        """
        CREATE TABLE IF NOT EXISTS signed_serials (
            purpose TEXT PRIMARY KEY,
            serial INTEGER NOT NULL,
            seen_at TEXT NOT NULL
        )
        """,
    ),
    # Notes from the store (stage 4, phase 1): the page of a Workspace's notes a Memory is written on.
    # '' means the page Notes. What a page name may be is `notes.page_name`'s to say.
    (_NewColumn("memories", "page", "TEXT NOT NULL DEFAULT ''"),),
    # Stage 6, phase 2 (brief 048): the shelf of plugins (plugin_shelf.py). The installed plugins, the
    # Owner's choice per action, the record of every install, update and removal, and each plugin's
    # data per Workspace, whose caps and doors are plugin_door.py's (phase 3).
    (
        """
        CREATE TABLE IF NOT EXISTS plugins (
            id TEXT PRIMARY KEY,
            version TEXT NOT NULL,
            maker TEXT NOT NULL,
            came_from TEXT NOT NULL CHECK (came_from IN ('first_set', 'workspace', 'link')),
            source TEXT NOT NULL,
            workspace_id INTEGER,
            commit_id TEXT NOT NULL DEFAULT '',
            manifest TEXT NOT NULL,
            installed_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS plugin_choices (
            plugin_id TEXT NOT NULL,
            action TEXT NOT NULL,
            choice TEXT NOT NULL CHECK (choice IN ('allowed', 'asks_first', 'not_allowed')),
            PRIMARY KEY (plugin_id, action)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS plugin_installs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plugin_id TEXT NOT NULL,
            version TEXT NOT NULL,
            what TEXT NOT NULL CHECK (what IN ('install', 'update', 'remove')),
            came_from TEXT NOT NULL,
            source TEXT NOT NULL,
            commit_id TEXT NOT NULL DEFAULT '',
            at TEXT NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS plugin_installs_by_plugin ON plugin_installs (plugin_id, came_from)",
        """
        CREATE TABLE IF NOT EXISTS plugin_data (
            plugin_id TEXT NOT NULL,
            workspace_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (plugin_id, workspace_id, key)
        )
        """,
    ),
    # Stage 4, phase 6 (brief 081): what the Library added to which Workspace, and each skill folder it
    # wrote there with the hash of its files (`library.py`): only those, unchanged, are trusted. And each file
    # it copied, so replacing a design pack removes only what the Library wrote, unchanged.
    (
        """
        CREATE TABLE IF NOT EXISTS library_added (
            workspace_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (workspace_id, item_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS library_skills (
            workspace_id INTEGER NOT NULL,
            skill TEXT NOT NULL,
            item_id TEXT NOT NULL,
            digest TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (workspace_id, skill)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS library_files (
            workspace_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            path TEXT NOT NULL,
            digest TEXT NOT NULL,
            PRIMARY KEY (workspace_id, item_id, path)
        )
        """,
    ),
    # Stage 4, phase 3 (brief 094): each note file Joyfillia wrote, its fingerprint and when, and per line
    # its fingerprint and the Memory it shows (`notes.py`). No words: a deleted Memory must not live on here.
    (
        """
        CREATE TABLE IF NOT EXISTS note_files (
            workspace_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            digest TEXT NOT NULL,
            lines TEXT NOT NULL,
            written_at TEXT NOT NULL,
            PRIMARY KEY (workspace_id, name)
        )
        """,
    ),
    # Reports, and the Boss acting on them (brief 039). Whether the Boss acts on its workers' reports
    # by itself (off for a team made before), whether each worker reports at all, and each report, kept
    # once with when it was claimed, so none is sent twice and the cap of 6 an hour outlives a restart.
    (
        _NewColumn("missions", "acts_by_itself", "INTEGER NOT NULL DEFAULT 0"),
        _NewColumn("mission_tasks", "reports", "INTEGER NOT NULL DEFAULT 1"),
        """
        CREATE TABLE IF NOT EXISTS team_reports (
            board_id TEXT PRIMARY KEY,
            mission_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('waiting', 'unreadable', 'sending', 'unsure', 'sent')),
            seen_at TEXT NOT NULL,
            claimed_at TEXT,
            claimed_by TEXT CHECK (claimed_by IN ('boss', 'owner')),
            files TEXT NOT NULL DEFAULT 'null',
            fence TEXT,
            unsure INTEGER NOT NULL DEFAULT 0
        )
        """,
        # The files changed, read once when the report is first kept (JSON; null: could not be read); the
        # fence its words were sent in, once it was claimed; whether it may have gone once (review 076).
        _NewColumn("team_reports", "files", "TEXT NOT NULL DEFAULT 'null'"),
        _NewColumn("team_reports", "fence", "TEXT"),
        _NewColumn("team_reports", "unsure", "INTEGER NOT NULL DEFAULT 0"),
        "CREATE INDEX IF NOT EXISTS team_reports_by_mission ON team_reports (mission_id, claimed_by, claimed_at)",
    ),
    # Stage 6, phase 3 (brief 112): the door of a plugin (plugin_door.py). A draft box's data, kept apart
    # from the installed plugin's `plugin_data` and dropped when the box closes; and the actions an Agent
    # asked of a plugin, waiting for its box to answer (written in the Agent's process, answered in the
    # web server's, so they live here). `put_at` is seconds since 1970, for the 20 s and 60-a-minute rules.
    (
        """
        CREATE TABLE IF NOT EXISTS plugin_draft_data (
            plugin_id TEXT NOT NULL,
            workspace_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (plugin_id, workspace_id, key)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS plugin_waiting (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plugin_id TEXT NOT NULL,
            workspace_id INTEGER NOT NULL,
            draft INTEGER NOT NULL DEFAULT 0,
            action TEXT NOT NULL,
            input TEXT NOT NULL,
            output_spec TEXT NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('waiting', 'taken', 'answered', 'done', 'gone')),
            answer TEXT,
            put_at REAL NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS plugin_waiting_by_plugin ON plugin_waiting (plugin_id, put_at)",
    ),
    # Stage 7, phase 14a (brief 131): a plugin may come from the store (`plugin_shelf.CAME_FROM`). SQLite
    # cannot change a CHECK, so the table is made again with the wider list and every row copied as it is.
    (
        """
        CREATE TABLE plugins_from_anywhere (
            id TEXT PRIMARY KEY,
            version TEXT NOT NULL,
            maker TEXT NOT NULL,
            came_from TEXT NOT NULL CHECK (came_from IN ('first_set', 'workspace', 'link', 'store')),
            source TEXT NOT NULL,
            workspace_id INTEGER,
            commit_id TEXT NOT NULL DEFAULT '',
            manifest TEXT NOT NULL,
            installed_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        "INSERT INTO plugins_from_anywhere (id, version, maker, came_from, source, workspace_id, commit_id, manifest,"
        " installed_at, updated_at) SELECT id, version, maker, came_from, source, workspace_id, commit_id, manifest,"
        " installed_at, updated_at FROM plugins",
        "DROP TABLE plugins",
        "ALTER TABLE plugins_from_anywhere RENAME TO plugins",
    ),
    # Stage 5, phase 2 (brief 153): the Vault (vault.py). Names, kinds and hosts only: a value is never in the
    # store, it is in a file of its own in the Vault's folder. Which names each Workspace may use, and the
    # first-use yeses (an Agent signs in with a saved login without asking, until the Owner takes it back).
    (
        """
        CREATE TABLE IF NOT EXISTS vault_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            command_name TEXT NOT NULL UNIQUE,
            kind TEXT NOT NULL CHECK (kind IN ('key', 'password', 'login')),
            host TEXT,
            file TEXT NOT NULL UNIQUE,
            added_at TEXT NOT NULL,
            changed_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS vault_chosen (
            entry_id INTEGER NOT NULL,
            workspace_id INTEGER NOT NULL,
            PRIMARY KEY (entry_id, workspace_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS vault_yes (
            entry_id INTEGER NOT NULL,
            agent_id TEXT NOT NULL,
            given_at TEXT NOT NULL,
            PRIMARY KEY (entry_id, agent_id)
        )
        """,
    ),
    # Stage 7, phase 14b (brief 150): a plugin may come from the Owner's other computer or be shared with him
    # (`plugin_shelf.CAME_FROM`). The table is made again with the wider list and every row copied as it is.
    (
        """
        CREATE TABLE plugins_synced_too (
            id TEXT PRIMARY KEY,
            version TEXT NOT NULL,
            maker TEXT NOT NULL,
            came_from TEXT NOT NULL CHECK (came_from IN ('first_set', 'workspace', 'link', 'store', 'sync', 'shared')),
            source TEXT NOT NULL,
            workspace_id INTEGER,
            commit_id TEXT NOT NULL DEFAULT '',
            manifest TEXT NOT NULL,
            installed_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        "INSERT INTO plugins_synced_too (id, version, maker, came_from, source, workspace_id, commit_id, manifest,"
        " installed_at, updated_at) SELECT id, version, maker, came_from, source, workspace_id, commit_id, manifest,"
        " installed_at, updated_at FROM plugins",
        "DROP TABLE plugins",
        "ALTER TABLE plugins_synced_too RENAME TO plugins",
    ),
    # Stage 7, phase 6b (brief 149): light mode's places, one per turn at work, shared by every Agent's
    # program (`light.py`). The process id and its start time tell a turn whose program is gone.
    (
        """
        CREATE TABLE IF NOT EXISTS light_places (
            session_id TEXT PRIMARY KEY,
            agent TEXT NOT NULL,
            chief INTEGER NOT NULL,
            pid INTEGER NOT NULL,
            born REAL NOT NULL,
            seen REAL NOT NULL,
            taken REAL NOT NULL
        )
        """,
    ),
    # Stage 6, phase 8a (brief 162): a paid plugin's ask to be paid (plugin_door.py, `checkout`). Made by the box's
    # door, read and answered by the screen's "Pay the maker". `address` is the installed manifest's checkout when it
    # asked, never the plugin's words; times are seconds since 1970, for the minute an ask is kept and "not now".
    (
        """
        CREATE TABLE IF NOT EXISTS plugin_checkouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plugin_id TEXT NOT NULL,
            workspace_id INTEGER NOT NULL,
            address TEXT NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('asked', 'opened', 'declined')),
            asked_at REAL NOT NULL,
            answered_at REAL
        )
        """,
        "CREATE INDEX IF NOT EXISTS plugin_checkouts_by_plugin ON plugin_checkouts (plugin_id, workspace_id, asked_at)",
    ),
    # Stage 5, phase 4 (brief 146): the rules for apps (apps.py). Each app Joyfillia added, under the entry
    # name it gave it (`joybot_<kind>_<id>`; the id is never given again); the Owner's saved list of its
    # actions with the read-only mark he saw; the Agents who may use it; the conversations where it is
    # paused; and the record of every call, with no argument's value.
    (
        """
        CREATE TABLE IF NOT EXISTS apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry TEXT NOT NULL UNIQUE,
            kind TEXT NOT NULL,
            name TEXT NOT NULL,
            address TEXT,
            level TEXT NOT NULL DEFAULT 'read' CHECK (level IN ('read', 'write', 'everything')),
            ask_changes INTEGER NOT NULL DEFAULT 1,
            added_at TEXT NOT NULL,
            saved_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS app_actions (
            entry TEXT NOT NULL,
            tool TEXT NOT NULL,
            read_only INTEGER NOT NULL,
            reads INTEGER NOT NULL,
            is_on INTEGER NOT NULL,
            asks INTEGER NOT NULL,
            PRIMARY KEY (entry, tool)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS app_agents (
            entry TEXT NOT NULL,
            agent TEXT NOT NULL,
            PRIMARY KEY (entry, agent)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS app_paused (
            entry TEXT NOT NULL,
            session_id TEXT NOT NULL,
            PRIMARY KEY (entry, session_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS app_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry TEXT NOT NULL,
            tool TEXT NOT NULL,
            agent TEXT NOT NULL,
            session_id TEXT NOT NULL,
            call_id TEXT NOT NULL,
            at TEXT NOT NULL,
            outcome TEXT NOT NULL CHECK (outcome IN ('allowed', 'asked', 'refused'))
        )
        """,
        "CREATE INDEX IF NOT EXISTS app_calls_by_entry ON app_calls (entry, id)",
    ),
    # Stage 5, phase 6 (brief 147), loops: Joyfillia's row of a Loop beside the engine's scheduled job (its
    # Agent, its Budget per run, quiet or a Session); which conversations each run used, so its Budget is
    # counted over all of them; and what was noted, and how often, per run (`loops.py`).
    (
        """
        CREATE TABLE IF NOT EXISTS loops (
            agent TEXT NOT NULL,
            job_id TEXT NOT NULL,
            budget REAL,
            result TEXT NOT NULL CHECK (result IN ('quiet', 'session')),
            session_id TEXT NOT NULL DEFAULT '',
            made_at TEXT NOT NULL,
            PRIMARY KEY (agent, job_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS loop_runs (
            run_key TEXT NOT NULL,
            session_id TEXT NOT NULL,
            seen_at TEXT NOT NULL,
            PRIMARY KEY (run_key, session_id)
        )
        """,
        "CREATE INDEX IF NOT EXISTS loop_runs_by_time ON loop_runs (seen_at)",
        """
        CREATE TABLE IF NOT EXISTS loop_run_notes (
            run_key TEXT NOT NULL,
            what TEXT NOT NULL,
            noted_at TEXT NOT NULL,
            count INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (run_key, what)
        )
        """,
    ),
    # Stage 8, phase 2 (brief 178): the one paired chat of a messaging app, the pairing code as a keyed digest
    # (never the code) with each sender's tries, and each card sent to the phone with its one-time button value (`phone.py`).
    (
        """
        CREATE TABLE IF NOT EXISTS phone_link (
            only INTEGER PRIMARY KEY CHECK (only = 1),
            platform TEXT NOT NULL,
            user_id TEXT NOT NULL,
            chat_id TEXT NOT NULL,
            chat_name TEXT NOT NULL DEFAULT '',
            paired_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS phone_code (
            only INTEGER PRIMARY KEY CHECK (only = 1),
            platform TEXT NOT NULL,
            salt TEXT NOT NULL,
            digest TEXT NOT NULL,
            made_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS phone_tries (
            user_id TEXT PRIMARY KEY,
            tries INTEGER NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS phone_sent (
            item TEXT PRIMARY KEY,
            request_id INTEGER,
            chat_id TEXT NOT NULL,
            message_id TEXT NOT NULL,
            nonce TEXT NOT NULL DEFAULT '',
            choices TEXT NOT NULL DEFAULT '',
            words TEXT NOT NULL DEFAULT '',
            sent_at TEXT NOT NULL,
            answered_at TEXT
        )
        """,
    ),
    (  # brief 187, send back 2: what the Vault's match call found, per caller (`vault.py` owns the rule)
        """
        CREATE TABLE IF NOT EXISTS vault_callers (
            caller TEXT PRIMARY KEY,
            finds INTEGER NOT NULL,
            finds_at_go_on INTEGER NOT NULL,
            told INTEGER NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS vault_finds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caller TEXT NOT NULL,
            found_at TEXT NOT NULL,
            entries TEXT NOT NULL
        )
        """,
        "INSERT OR IGNORE INTO vault_callers (caller, finds, finds_at_go_on, told) VALUES ('cloud_pack', 0, 0, 0)",
    ),
    # Review 201 (brief 197, send-back 1): how many Memories, the oldest, a night of the tidy-up left unread.
    (_NewColumn("tidy_nights", "left_unread", "INTEGER NOT NULL DEFAULT 0"),),
    # Brief 214: how often the Vault handed a value out, per entry's name, host, to whom and day, and the last time;
    # never the value (`vault.py` owns the rule and keeps the newest `vault.MOST_HANDED_ROWS` rows; Mail first).
    (
        """
        CREATE TABLE IF NOT EXISTS vault_handed (
            name TEXT NOT NULL,
            host TEXT NOT NULL,
            handed_to TEXT NOT NULL,
            day TEXT NOT NULL,
            times INTEGER NOT NULL,
            last_at TEXT NOT NULL,
            PRIMARY KEY (name, host, handed_to, day)
        )
        """,
    ),
    # Brief 362: what an Agent said about a file it changed since the last save, one row a file (`own_words.py` owns the
    # rule). `fingerprint`: what the file was when it was said; `since`: the last save then; `line`: the line for the
    # save that ended the same answer.
    (
        """
        CREATE TABLE IF NOT EXISTS own_words (
            workspace_id INTEGER NOT NULL,
            path TEXT NOT NULL,
            agent TEXT NOT NULL,
            sentence TEXT NOT NULL,
            kind TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            since TEXT NOT NULL,
            turn INTEGER NOT NULL,
            line TEXT NOT NULL,
            said_at TEXT NOT NULL,
            PRIMARY KEY (workspace_id, path)
        )
        """,
    ),
)

_COLUMNS = (
    "id, text, layer, workspace_id, recorded_by, stated_by_owner, source_kind, source_ref, recorded_at, edited_at,"
    " owner_reported, page"
)


class StoreMissing(FileNotFoundError):
    """The store's file is not there, and the caller asked that it not be made (`BrainStore(create=False)`)."""


class StoreNotTheOne(StoreMissing):
    """The witness says a store was made here, and this one is not it, or is gone or behind (`witness.py`). Nothing
    is made: only the Owner's press starts a new store where one was witnessed."""


WITNESS_EVERY_S = 60.0
"""How often, at most, one program tells the witness what was spent (a setting is told at once)."""
STORE_ID_KEY, STORE_MADE_KEY, STORE_COUNT_KEY = "joyfillia.store.id", "joyfillia.store.made", "joyfillia.store.count"
"""The store's own id, when it was made, and the count of spends and settings written: the same three the witness
keeps (send back 1 of review 194)."""


def _is_busy(error: sqlite3.OperationalError) -> bool:
    message = str(error).lower()
    return "locked" in message or "busy" in message


def _memory(row: tuple) -> Memory:
    return Memory(
        id=row[0], text=row[1], layer=row[2], workspace_id=row[3], recorded_by=row[4],
        stated_by_owner=bool(row[5]), source_kind=row[6], source_ref=row[7], recorded_at=row[8], edited_at=row[9],
        owner_reported=bool(row[10]), page=row[11],
    )


def _as_read(memory: Memory) -> tuple:
    """The values that say a Memory is still as it was read: its id, words and place, the page included."""
    return (memory.id, memory.text, memory.layer, memory.workspace_id, memory.page)


def _checked_text(text: str) -> str:
    text = text.strip() if isinstance(text, str) else ""
    if not text:
        raise ValueError("A Memory cannot be empty.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"A Memory can be at most {MAX_TEXT} characters.")
    if not shown.shows_as_is(text, lines=True):
        # What the Owner reads must be what is kept (brief 320). Said by kind and count, never quoted back.
        raise ValueError(
            f"A Memory cannot hold a sign that does not show on screen; this one has {shown.unseen_said(text, lines=True)}."
            " Write it in plain letters."
        )
    return text


def _checked_place(layer: str, workspace_id: int | None) -> None:
    if layer not in LAYERS:
        raise ValueError("A Memory lives in Company memory or in a Workspace.")
    if (layer == "workspace") != (workspace_id is not None):
        raise ValueError("A Workspace Memory names its Workspace, and a Company Memory names none.")


MAX_PAGE = 60


def _checked_page(page: str) -> str:
    """A page as it is kept. Which names are good for a file is the notes' rule; the store keeps only one line."""
    if not isinstance(page, str) or len(page) > MAX_PAGE or any(char in page for char in "\n\r\0"):
        raise ValueError("That is not the name of a page.")
    return page


def _checked_name(name: str) -> str:
    name = name.strip() if isinstance(name, str) else ""
    if not name:
        raise ValueError("A Workspace needs a name.")
    if len(name) > MAX_WORKSPACE_NAME:
        raise ValueError(f"A Workspace name can be at most {MAX_WORKSPACE_NAME} characters.")
    return name


MAX_FOLDER = 500
TINTS = ("stella", "frank", "shema", "teta", "ganza", "mutoni", "kagabo")
"""The colours a tile may have: the characters', by their names."""


def _checked_folder(folder: str) -> str:
    """A folder as it is kept: a whole path, in one spelling. Whether it exists is not the store's to know."""
    folder = folder.strip() if isinstance(folder, str) else ""
    if not folder:
        raise ValueError("A Workspace needs a folder.")
    if len(folder) > MAX_FOLDER or "\n" in folder or "\r" in folder:
        raise ValueError("That is not the path of a folder.")
    if not (ntpath.isabs(folder) or posixpath.isabs(folder)):
        raise ValueError("Give the whole path of the folder, from the drive down.")
    return os.path.normpath(folder)


def _same_folder(one: str, other: str) -> bool:
    return os.path.normcase(os.path.normpath(one)) == os.path.normcase(os.path.normpath(other))


def _checked_tint(tint: str) -> str:
    if tint not in TINTS:
        raise ValueError("Pick one of the colours.")
    return tint


def _agent_ids(agent_ids: Iterable[str]) -> list[str]:
    return sorted({agent.strip() for agent in agent_ids if isinstance(agent, str) and agent.strip()})


def _must_exist(db: sqlite3.Connection, workspace_id: int | None) -> None:
    if workspace_id is not None and db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone() is None:
        raise ValueError("There is no such Workspace.")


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
        create: bool = True,
        write_attempts: int = _WRITE_ATTEMPTS,
    ) -> None:
        """`create=False`: a store that is not there, or is empty, raises `StoreMissing` and nothing is made (the
        guard's hooks: a store that went missing is not one with no Budget, brief 183). Whatever `create` says, a
        store the witness does not know as the one made here raises `StoreNotTheOne`, and nothing is made
        (`witness.py`). A store folder that is a link or a junction, or one in a data folder that is, raises
        `StoreNotTheOne` too: where it leads cannot be told from the witness. A witness another program has open for longer than a moment raises
        `witness.Busy`."""
        self._folder = Path(folder)
        self._now = now
        self._lock = threading.RLock()
        self._busy_ms = int(busy_ms)
        self._write_attempts = max(1, write_attempts)
        self._told_at = time.monotonic()
        self._mended = ""  # when the witness was mended from this store, kept in every witness written after
        if any(os.path.islink(one) or os.path.isjunction(one) for one in (self._folder, self._folder.parent)):
            raise StoreNotTheOne(witness.STORE_LINKED)  # the data folder too (brief 211): its witness is named anew
        try:
            witnessed, damaged = witness.read(self._folder), False
        except witness.Damaged:
            witnessed, damaged = None, True  # mended from the store below, if the store is whole
        path = self._folder / STORE_FILE
        empty = not path.is_file() or path.stat().st_size == 0
        if empty and (witnessed is not None or damaged):
            raise StoreNotTheOne(witness.STORE_GONE if witnessed is not None else witness.WITNESS_DAMAGED)
        if create:
            self._folder.mkdir(parents=True, exist_ok=True)
        elif empty:
            raise StoreMissing(str(path))
        self._db = self._open(attempts, wait_s, busy_ms, create)
        try:
            self._match_witness(witnessed, damaged=damaged)
        except BaseException:
            self._db.close()
            raise

    # ── the witness (send back 1 of review 194) ──────────────────────────────

    def _seen(self, db: sqlite3.Connection) -> witness.Seen | None:
        rows = dict(db.execute("SELECT key, value FROM settings WHERE key IN (?, ?, ?)",
                               (STORE_ID_KEY, STORE_MADE_KEY, STORE_COUNT_KEY)).fetchall())
        if STORE_ID_KEY not in rows:
            return None
        return witness.Seen(store=rows[STORE_ID_KEY], made=rows.get(STORE_MADE_KEY, ""),
                            count=int(rows.get(STORE_COUNT_KEY) or 0))

    def _match_witness(self, witnessed: witness.Seen | None, *, damaged: bool = False) -> None:
        with self._lock:
            if self._db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'settings'").fetchone() is None:
                if witnessed is not None or damaged:
                    raise StoreNotTheOne(witness.STORE_OTHER if witnessed is not None else witness.WITNESS_DAMAGED)
                return  # a store from before the books (an upgrade's first step): witnessed once it has them
            seen = self._seen(self._db)
        if damaged:
            with self._lock:
                whole = self._db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
            if seen is None or not whole:
                raise StoreNotTheOne(witness.WITNESS_DAMAGED)
            # The witness says nothing, and the store is whole and carries its id: mended from it, and said in Health.
            self._mended = utc_now()
            witness.write(self._folder, self._as_witnessed(seen))  # not `_tell_witness`: one not mended now holds
            return
        if witnessed is not None:
            self._mended = witnessed.mended
        if seen is None and witnessed is not None:
            raise StoreNotTheOne(witness.STORE_OTHER)
        if seen is None:
            # A first start, or a store made before the witness: it gets its id now, and the witness its first word.
            import uuid

            def adopt(db: sqlite3.Connection) -> witness.Seen | None:
                # The real clock, not the store's: the witness's stamp is not one of the records' times.
                for key, value in ((STORE_ID_KEY, uuid.uuid4().hex), (STORE_MADE_KEY, utc_now()), (STORE_COUNT_KEY, "0")):
                    db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
                return self._seen(db)

            seen = self.write(adopt)
            self._tell_witness(seen)
            return
        reason = witness.verdict(witnessed, seen)
        if reason is not None:
            raise StoreNotTheOne(reason)
        if witnessed is None or seen.count > witnessed.count:
            self._tell_witness(seen)  # the witness was started afresh, or a write stopped before it

    def _as_witnessed(self, seen: witness.Seen) -> witness.Seen:
        return witness.Seen(seen.store, seen.made, seen.count, mended=self._mended)

    def _tell_witness(self, seen: witness.Seen) -> None:
        """The witness told what the store has reached. One that cannot be written for now leaves the store ahead of
        it, which the store may be: the next open or write tells it."""
        try:
            witness.write(self._folder, self._as_witnessed(seen))
            self._told_at = time.monotonic()
        except OSError:
            pass

    def counted(self, work: Callable[[sqlite3.Connection], object], *, tell_at_once: bool = True):
        """`write`, and the store's count up by one in the same step; then the witness is told: at once, or with
        `tell_at_once=False` (spending) at most every `WITNESS_EVERY_S` in this program (`witness.py` says what that
        gap gives an attacker)."""

        def both(db: sqlite3.Connection):
            result = work(db)
            db.execute("UPDATE settings SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = ?",
                       (STORE_COUNT_KEY,))
            return result, self._seen(db)

        result, seen = self.write(both)
        if seen is not None and (tell_at_once or time.monotonic() - self._told_at >= WITNESS_EVERY_S):
            self._tell_witness(seen)
        return result

    # ── opening ──────────────────────────────────────────────────────────────

    def _open(self, attempts: int, wait_s: float, busy_ms: int, create: bool = True) -> sqlite3.Connection:
        # Two programs opening a brand-new file at the same moment: one of them is told
        # the file is locked straight away, whatever the busy timeout. Trying again works.
        target: Any = self._folder / STORE_FILE
        if not create:
            target = (self._folder / STORE_FILE).resolve().as_uri() + "?mode=rw"  # never makes the file
        for attempt in range(1, attempts + 1):
            db = sqlite3.connect(
                target, timeout=busy_ms / 1000, isolation_level=None, check_same_thread=False, uri=not create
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
                    if not isinstance(statement, _NewColumn):
                        db.execute(statement)
                    elif statement.column not in {row[1] for row in db.execute(f"PRAGMA table_info({statement.table})")}:
                        db.execute(f"ALTER TABLE {statement.table} ADD COLUMN {statement.column} {statement.declaration}")
            db.execute(f"PRAGMA user_version = {len(_SCHEMA)}")
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise

    @property
    def folder(self) -> Path:
        """The folder the store is in: where the Brain's problems are noted."""
        return self._folder

    def close(self) -> None:
        with self._lock:
            self._db.close()

    # ── writing ──────────────────────────────────────────────────────────────

    def read(self, sql: str, values: tuple = ()) -> list[tuple]:
        """The rows one question gives, for the parts of the add-on that keep their own tables."""
        with self._lock:
            return self._db.execute(sql, values).fetchall()

    def write(self, work: Callable[[sqlite3.Connection], object]):
        """Run `work` as one transaction. Nothing of it is kept unless all of it is."""
        with self._lock:
            for attempt in range(1, self._write_attempts + 1):
                try:
                    self._db.execute("BEGIN IMMEDIATE")
                except sqlite3.OperationalError as error:
                    # With several programs writing, SQLite now and then says "locked" at once
                    # instead of waiting out the busy timeout. Nothing has started, so ask again.
                    if not _is_busy(error) or attempt == self._write_attempts:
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

    def write_within(self, work: Callable[[sqlite3.Connection], object], seconds: float, *,
                     clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], object] = time.sleep):
        """`write`, given up with `TimeoutError` when another writer holds the store past `seconds` by `clock`. Each
        try asks once without waiting inside SQLite, so the caller's clock alone decides how long it waits."""
        with self._lock:
            until = clock() + seconds
            self._db.execute("PRAGMA busy_timeout = 0")
            try:
                while True:
                    try:
                        self._db.execute("BEGIN IMMEDIATE")
                        break
                    except sqlite3.OperationalError as error:
                        if not _is_busy(error):
                            raise
                    if clock() >= until:
                        raise TimeoutError("Another writer held the store.")
                    sleep(_WRITE_WAIT_S)
            finally:
                self._db.execute(f"PRAGMA busy_timeout = {self._busy_ms}")
            try:
                result = work(self._db)
                self._db.execute("COMMIT")
                return result
            except BaseException:
                self._db.execute("ROLLBACK")
                raise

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
        owner_reported: bool = False,
        page: str = "",
    ) -> Memory:
        text = _checked_text(text)
        page = _checked_page(page)
        _checked_place(layer, workspace_id)
        if source_kind not in SOURCE_KINDS:
            raise ValueError("A Memory comes from a conversation, an Agent's notes or the Owner.")
        if not recorded_by:
            raise ValueError("A Memory names who recorded it.")
        if stated_by_owner and recorded_by != OWNER:
            raise ValueError("Only what the Owner typed or corrected counts as stated by the Owner.")

        def work(db: sqlite3.Connection) -> int:
            _must_exist(db, workspace_id)
            return db.execute(
                "INSERT INTO memories (text, layer, workspace_id, recorded_by, stated_by_owner, source_kind,"
                " source_ref, recorded_at, owner_reported, page) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    text, layer, workspace_id, recorded_by, int(stated_by_owner), source_kind, source_ref,
                    self._now(), int(owner_reported and not stated_by_owner), page,
                ),
            ).lastrowid

        return self._existing(self.write(work))

    def correct(self, memory_id: int, text: str) -> Memory:
        """The Owner's correction: the new words replace the old, and count as stated by the Owner."""
        text = _checked_text(text)
        self._change(
            memory_id, "text = ?, stated_by_owner = 1, owner_reported = 0, edited_at = ?", (text, self._now())
        )
        self._wipe_log()
        return self._existing(memory_id)

    def reword_from_folder(self, memory_id: int, text: str) -> Memory:
        """Words taken from a note changed outside Joyfillia, kept by the Owner: they replace the old, and
        are the folder's from now on, nobody's own hand: not the Owner's, not the Agent that first recorded
        it, who never wrote them (stage 4, phase 3)."""
        text = _checked_text(text)
        self._change(
            memory_id,
            "text = ?, recorded_by = ?, stated_by_owner = 0, owner_reported = 0, source_kind = 'folder', edited_at = ?",
            (text, FROM_FOLDER, self._now()),
        )
        self._wipe_log()
        return self._existing(memory_id)

    def move(self, memory_id: int, *, layer: str, workspace_id: int | None) -> Memory:
        _checked_place(layer, workspace_id)
        self._change(memory_id, "layer = ?, workspace_id = ?", (layer, workspace_id), workspace_id=workspace_id)
        return self._existing(memory_id)

    def set_page(self, memory_id: int, page: str) -> Memory:
        """Put a Memory on another page of its Workspace's notes. '' is Notes."""
        self._change(memory_id, "page = ?", (_checked_page(page),))
        return self._existing(memory_id)

    def replace_note(self, *, recorded_by: str, old_text: str, new_text: str, within: Scope) -> Memory | None:
        """An Agent rewrote one of its own notes: reword the Memory that came from it.

        Only where that Agent may write now (`within`). A note the Owner moved elsewhere, or one
        left in a Workspace the Agent no longer belongs to, is no longer the Agent's to change.
        None when there is no such Memory. Written again in the same words (`same_words`), it is not reworded: it
        keeps the time its words were set, which decides whose copy stays (review 374, B1).
        """
        new_text = _checked_text(new_text)
        edited_at = None if same_words.same_words(old_text, new_text) else self._now()
        where, values = self._within(within)

        def work(db: sqlite3.Connection) -> int | None:
            row = db.execute(
                "SELECT m.id FROM memories m WHERE m.source_kind = 'notes' AND m.recorded_by = ? AND m.text = ?"
                f" AND m.stated_by_owner = 0 AND {where} ORDER BY m.id DESC LIMIT 1",
                (recorded_by, old_text.strip(), *values),
            ).fetchone()
            if row is None:
                return None
            db.execute("UPDATE memories SET text = ?, edited_at = coalesce(?, edited_at) WHERE id = ?", (new_text, edited_at, row[0]))
            return row[0]

        memory_id = self.write(work)
        if memory_id is None:
            return None
        self._wipe_log()
        return self._existing(memory_id)

    def delete(self, memory_id: int) -> bool:
        """Remove a Memory for real: its row, its index entry, and the bytes they occupied."""
        removed = self.write(lambda db: db.execute("DELETE FROM memories WHERE id = ?", (memory_id,)).rowcount > 0)
        if removed:
            self._wipe_log()
        return removed

    def delete_copies(self, keep: Memory, drop: Iterable[Memory]) -> int:
        """Delete `drop`, copies of `keep`, for real, as one transaction: only those still worded and
        placed as they were read, on the same page, and nothing at all if `keep` has changed or gone since
        (the Owner may have corrected, moved or deleted it meanwhile). How many were deleted."""

        def work(db: sqlite3.Connection) -> int:
            where = "id = ? AND text = ? AND layer = ? AND workspace_id IS ? AND page = ?"
            if db.execute(f"SELECT 1 FROM memories WHERE {where}", _as_read(keep)).fetchone() is None:
                return 0
            return sum(
                db.execute(f"DELETE FROM memories WHERE {where}", _as_read(memory)).rowcount
                for memory in drop
                if memory.id != keep.id
            )

        removed = self.write(work)
        if removed:
            self._wipe_log()
        return removed

    def _wipe_log(self) -> bool:
        """Fold the write-ahead file into the store and empty it, so replaced or deleted words do not
        linger there. Another program in the middle of a read holds it up; that lasts milliseconds,
        so ask again a few times. False when it never got through (the next wipe takes it along)."""
        with self._lock:
            for _ in range(_WIPE_ATTEMPTS):
                try:
                    busy = self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]
                except sqlite3.OperationalError:
                    busy = 1
                if not busy:
                    return True
                time.sleep(_WIPE_WAIT_S)
        return False

    def _change(self, memory_id: int, assignments: str, values: tuple, *, workspace_id: int | None = None) -> None:
        def work(db: sqlite3.Connection) -> None:
            _must_exist(db, workspace_id)
            if db.execute(f"UPDATE memories SET {assignments} WHERE id = ?", (*values, memory_id)).rowcount == 0:
                raise LookupError(f"There is no Memory {memory_id}.")

        self.write(work)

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

    def search(
        self, query: str, scope: Scope, *, limit: int = 20, prefix: bool = False, drop_common: bool = False
    ) -> list[Memory]:
        """Memories with any of the words in `query`, best match first.

        What the Owner stated comes before a similar match an Agent recorded (spec 7.4), but
        never before a clearly better one: a question must find its answer, not whatever the
        Owner once said that shares a word with it. Then the newest.
        """
        match = fts_query(query, prefix=prefix, drop_common=drop_common)
        if not match:
            return []
        where, values = self._within(scope)
        columns = ", ".join(f"m.{column}" for column in _COLUMNS.split(", "))
        with self._lock:
            rows = self._db.execute(
                f"SELECT {columns} FROM memories_fts JOIN memories m ON m.id = memories_fts.rowid"
                f" WHERE memories_fts MATCH ? AND {where}"
                # bm25 is negative, and more negative is better.
                f" ORDER BY bm25(memories_fts) * (1.0 + {_OWNER_BOOST} * m.stated_by_owner), m.recorded_at DESC,"
                " m.id DESC LIMIT ?",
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

    def in_workspace(self, workspace_id: int) -> list[Memory]:
        """Every Memory of one Workspace, oldest first. Company memory is never among them."""
        with self._lock:
            rows = self._db.execute(
                f"SELECT {_COLUMNS} FROM memories WHERE layer = 'workspace' AND workspace_id = ? ORDER BY recorded_at, id",
                (workspace_id,),
            ).fetchall()
        return [_memory(row) for row in rows]

    def every_memory(self, *, limit: int | None = None, newest_first: bool = False) -> list[Memory]:
        """Every Memory in the store, oldest first, or the first `limit` of them; the newest first with
        `newest_first`. For the nightly tidy-up, which reads at most its own limit, the newest first."""
        order = "recorded_at DESC, id DESC" if newest_first else "recorded_at, id"
        with self._lock:
            rows = self._db.execute(
                f"SELECT {_COLUMNS} FROM memories ORDER BY {order} LIMIT ?", (-1 if limit is None else limit,)
            ).fetchall()
        return [_memory(row) for row in rows]

    def memory_count(self) -> int:
        """How many Memories the store holds, in every layer."""
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]

    def same(self, text: str, *, layer: str, workspace_id: int | None) -> Memory | None:
        """The Memory in that place that already says exactly this (letter case and outer spaces aside), if any."""
        with self._lock:
            row = self._db.execute(
                f"SELECT {_COLUMNS} FROM memories WHERE layer = ? AND workspace_id IS ? AND lower(text) = lower(?)"
                " ORDER BY id LIMIT 1",
                (layer, workspace_id, text.strip()),
            ).fetchone()
        return None if row is None else _memory(row)

    def health(self) -> dict:
        with self._lock:
            return {
                "sqlite": sqlite3.sqlite_version,
                "journal": self._db.execute("PRAGMA journal_mode").fetchone()[0],
                "memories": self._db.execute("SELECT count(*) FROM memories").fetchone()[0],
            }

    def counts(self, *, today_from: str) -> dict:
        """How many Memories each layer holds, and how many were recorded since `today_from` (UTC)."""
        with self._lock:
            row = self._db.execute(
                "SELECT coalesce(sum(layer = 'company'), 0), coalesce(sum(layer = 'workspace'), 0),"
                " coalesce(sum(recorded_at >= ?), 0) FROM memories",
                (today_from,),
            ).fetchone()
        return {"company": row[0], "workspace": row[1], "new_today": row[2]}

    # ── the Workspace register ───────────────────────────────────────────────

    def workspaces(self) -> list[Workspace]:
        """Every Workspace, oldest first."""
        with self._lock:
            rows = self._db.execute(
                "SELECT w.id, w.name, (SELECT count(*) FROM memories m WHERE m.workspace_id = w.id), w.folder, w.tint"
                " FROM workspaces w ORDER BY w.id"
            ).fetchall()
            agents = self._db.execute(
                "SELECT workspace_id, agent_id, role FROM workspace_agents ORDER BY agent_id"
            ).fetchall()
        return [
            Workspace(
                id=ident,
                name=name,
                member_ids=tuple(a for w, a, role in agents if w == ident and role == "member"),
                reader_ids=tuple(a for w, a, role in agents if w == ident and role == "reader"),
                memory_count=count,
                folder=folder,
                tint=tint,
            )
            for ident, name, count, folder, tint in rows
        ]

    def _workspace(self, workspace_id: int) -> Workspace:
        for workspace in self.workspaces():
            if workspace.id == workspace_id:
                return workspace
        raise LookupError(f"There is no Workspace {workspace_id}.")

    def create_workspace(self, name: str, *, folder: str | None = None, tint: str | None = None) -> Workspace:
        name = _checked_name(name)
        folder = None if folder is None else _checked_folder(folder)
        tint = None if tint is None else _checked_tint(tint)

        def work(db: sqlite3.Connection) -> int:
            if folder is not None:
                self._folder_is_free(db, folder, but_for=None)
            try:
                return db.execute(
                    "INSERT INTO workspaces (name, created_at, folder, tint) VALUES (?, ?, ?, ?)",
                    (name, self._now(), folder, tint),
                ).lastrowid
            except sqlite3.IntegrityError:
                raise ValueError(f'There is already a Workspace called "{name}".') from None

        return self._workspace(self.write(work))

    @staticmethod
    def _folder_is_free(db: sqlite3.Connection, folder: str, *, but_for: int | None) -> None:
        """One folder is one Workspace's. Compared the way the computer compares paths."""
        for ident, name, taken in db.execute("SELECT id, name, folder FROM workspaces WHERE folder IS NOT NULL"):
            if ident != but_for and _same_folder(taken, folder):
                raise ValueError(f'That folder already belongs to the Workspace "{name}".')

    def set_folder(self, workspace_id: int, folder: str) -> Workspace:
        """Give a Workspace its folder, or move it to another."""
        folder = _checked_folder(folder)

        def work(db: sqlite3.Connection) -> None:
            self._folder_is_free(db, folder, but_for=workspace_id)
            if db.execute("UPDATE workspaces SET folder = ? WHERE id = ?", (folder, workspace_id)).rowcount == 0:
                raise LookupError(f"There is no Workspace {workspace_id}.")

        self.write(work)
        return self._workspace(workspace_id)

    def set_tint(self, workspace_id: int, tint: str) -> Workspace:
        tint = _checked_tint(tint)

        def work(db: sqlite3.Connection) -> None:
            if db.execute("UPDATE workspaces SET tint = ? WHERE id = ?", (tint, workspace_id)).rowcount == 0:
                raise LookupError(f"There is no Workspace {workspace_id}.")

        self.write(work)
        return self._workspace(workspace_id)

    def rename_workspace(self, workspace_id: int, name: str) -> Workspace:
        name = _checked_name(name)

        def work(db: sqlite3.Connection) -> None:
            try:
                changed = db.execute("UPDATE workspaces SET name = ? WHERE id = ?", (name, workspace_id)).rowcount
            except sqlite3.IntegrityError:
                raise ValueError(f'There is already a Workspace called "{name}".') from None
            if changed == 0:
                raise LookupError(f"There is no Workspace {workspace_id}.")

        self.write(work)
        return self._workspace(workspace_id)

    def set_members(self, workspace_id: int, agent_ids: Iterable[str]) -> Workspace:
        """Make exactly these Agents the Members. A Reader who becomes a Member stops being a Reader."""
        return self._set_role(workspace_id, "member", _agent_ids(agent_ids))

    def set_readers(self, workspace_id: int, agent_ids: Iterable[str]) -> Workspace:
        """Make exactly these Agents the Readers. An Agent that is a Member is left as a Member."""
        return self._set_role(workspace_id, "reader", _agent_ids(agent_ids))

    def _set_role(self, workspace_id: int, role: str, agents: list[str]) -> Workspace:
        def work(db: sqlite3.Connection) -> None:
            if db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone() is None:
                raise LookupError(f"There is no Workspace {workspace_id}.")
            db.execute("DELETE FROM workspace_agents WHERE workspace_id = ? AND role = ?", (workspace_id, role))
            for agent in agents:
                if role == "member":
                    db.execute(
                        "INSERT OR REPLACE INTO workspace_agents (workspace_id, agent_id, role) VALUES (?, ?, 'member')",
                        (workspace_id, agent),
                    )
                else:
                    db.execute(
                        "INSERT OR IGNORE INTO workspace_agents (workspace_id, agent_id, role) VALUES (?, ?, 'reader')",
                        (workspace_id, agent),
                    )

        self.write(work)
        return self._workspace(workspace_id)

    # ── which Agents are connected ───────────────────────────────────────────

    def note_seen(self, agent_id: str, version: int = 0) -> None:
        """That Agent has just loaded the Brain, at that version of the add-on."""
        self.write(
            lambda db: db.execute(
                "INSERT INTO agents_seen (agent_id, at, version) VALUES (?, ?, ?)"
                " ON CONFLICT (agent_id) DO UPDATE SET at = excluded.at, version = excluded.version",
                (agent_id, self._now(), int(version)),
            )
        )

    def seen_versions(self) -> dict[str, int]:
        """The version of the add-on each Agent last loaded, by Agent id."""
        with self._lock:
            return dict(self._db.execute("SELECT agent_id, version FROM agents_seen ORDER BY agent_id").fetchall())

    def seen(self) -> dict[str, str]:
        """When each Agent last loaded the Brain, by Agent id."""
        with self._lock:
            return dict(self._db.execute("SELECT agent_id, at FROM agents_seen ORDER BY agent_id").fetchall())
