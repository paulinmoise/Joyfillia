"""What an Agent says about its own work: one sentence for each file it changed, and a line for the save.

The rule this module owns: in what shape an Agent says it, when what it said is kept, and when it may be shown.
Called by `BrainProvider` (`__init__.py`), which teaches the layout and hands over each finished turn, and by the door
`/folders/history/changes`, which puts a kept sentence beside git's own answer.

An Agent can be wrong, can lie, and can be told what to write by a page it read. So a sentence is only ever put beside
what git says, never in its place, and:

- it is kept only when the turn's own steps, which the engine wrote and not the Agent, show that this Agent changed
  that file with a file tool, and git lists the file as changed in the folder of the Workspace the Session started in.
  A file changed by a command has no such step, so it has no sentence;
- it is shown only while the file is byte for byte what it was then, and no save was made since;
- it is one line, bounded, with no sign a person cannot see and nothing that looks like a key.

What does not pass is not kept, and the file shows as git gives it. Nothing is guessed.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import stat
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from . import access, history, paths, secretscan, session_copies, shown
from .books import Books
from .folder import held_to, hermes_base, workspace_of
from .store import BrainStore, Workspace, note_problem, utc_now

MOST_LETTERS = 140
"""The longest sentence, and the longest line for a save. A longer one is refused, not cut: half a sentence can say
the opposite."""
MOST_FILES = 10
"""The most files read from one answer."""
_MOST_LINES = 60
"""How many lines from its end an answer is read."""
MOST_BYTES = 8 * 1024 * 1024
"""The largest file whose bytes are looked at. A larger one has no sentence."""
MOST_TOGETHER = 64 * 1024 * 1024
"""The most bytes looked at for one answer of the door, which the screen asks every few seconds."""
READING = "read what an Agent said about its work"
"""What the store's record of problems calls a failure to put the sentences beside git's answer."""
_SLACK = 2.0
"""Seconds a file's own time may be later than the step that wrote it: some disks keep whole seconds, in twos."""

BRIEFING = "\n".join(
    [
        "# What you changed",
        "When you changed files in this Workspace's folder, end your answer with one line for each file, at most "
        f"{MOST_FILES}, then one line for all of it, in exactly this layout:",
        "CHANGED: <the file's path> | <what is different now, in at most 12 plain words>",
        "SAVE: <everything you changed since the last save, in at most 12 plain words>",
        "Write for a person who does not read code. Name only files you changed yourself; changed none, write no such "
        "line. When you also propose WORKERS, that split comes last. The Owner reads these lines in Save and share.",
    ]
)
"""What an Agent in a Session of a Workspace is taught, on a key and on the plan (`taught`)."""


def taught(agent: str, base: str | None, workspaces: Sequence[Workspace]) -> bool:
    """Whether an Agent whose Session stands in `base` is taught the lines: it stands in the folder of a Workspace it
    works in, not in a copy of it. The Chief of Staff works in the one its Session was opened in (`access.works_in`)."""
    found = workspace_of(base, [(str(one.id), one.folder) for one in workspaces if one.folder]) if base else None
    place = next((one for one in workspaces if found is not None and str(one.id) == found[0]), None)
    return place is not None and held_to(str(base), str(place.folder)) == place.folder and access.works_in(
        agent, place, watched=lambda: True, started_in=lambda: place.id)


_DRESSING = r"[\s>#*_`•\-]*"
_LINE = re.compile(rf"{_DRESSING}(CHANGED|SAVE)[*_`]*:[*_`]*(.*)", re.DOTALL)
_PASSED_BY = re.compile(rf"{_DRESSING}(?:(?:WORKERS?|IN)[*_`]*:.*)?", re.DOTALL | re.IGNORECASE)
"""What may stand among the lines at the end: nothing, a model's marks, and the split of `teams.SPLIT_BRIEFING`."""


@dataclass(frozen=True)
class Told:
    """What the end of one answer says: each file with its sentence, and the line for the save. Not yet checked."""

    changed: tuple[tuple[str, str], ...] = ()
    save: str = ""


def read(answer: object) -> Told:
    """The lines at the very end of an answer. The first line from the end that is none of them ends the reading, so a
    layout quoted higher up, from a web page for example, is not read."""
    if not isinstance(answer, str):
        return Told()
    changed: list[tuple[str, str]] = []
    save = ""
    for line in reversed(answer.rsplit("\n", _MOST_LINES)[-_MOST_LINES:]):
        found = _LINE.fullmatch(line)
        if found is None:
            if _PASSED_BY.fullmatch(line):
                continue
            break
        what, said = found.group(1), found.group(2).strip(" \r*")
        if what == "SAVE":
            save = save or said
            continue
        path, bar, about = said.partition("|")
        if bar:
            changed.append((path.strip(" `\"'"), about.strip(" ")))
    return Told(tuple(reversed(changed))[:MOST_FILES], save)


def sentence(said: object) -> str:
    """A sentence as it may be kept, or '' when it may not: one line, bounded, every sign of it seen, no key in it."""
    if not isinstance(said, str) or not said.strip() or len(said) > MOST_LETTERS or "\t" in said:
        return ""
    if not shown.shows_as_is(said, lines=True) or "\n" in said or secretscan.check_text("sentence", said):
        return ""
    return said


# ── what the turn's own steps show ───────────────────────────────────────────

_WRITES = ("write_file", "patch")
"""The engine's file tools that change a file, on a key. Their result names the whole path of each (`files_modified`)."""
_PLAN_WRITES = "apply_patch"
"""The plan program's one file tool, as the engine puts its step in the conversation (`codex_event_projector.py`)."""
_PLAN_DONE = re.compile(r"apply_patch status=(?:completed|applied|success)\b")


def _json_object(text: object) -> dict:
    """The object a text starts with, or none: the engine may write a hint after a tool's result."""
    try:
        found, _end = json.JSONDecoder().raw_decode(text.lstrip()) if isinstance(text, str) else (None, 0)
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def _dicts(value: object) -> list[dict]:
    return [one for one in value if isinstance(one, dict)] if isinstance(value, list) else []


def _steps(messages: object) -> Iterator[tuple[str, float | None]]:
    """Each file a file tool changed in the last turn of a conversation, as its step names it, with the time of the
    step where it has one: on a key. The plan's steps are all put in the conversation when the turn has ended, so
    their time says nothing."""
    turn: list[dict] = []
    for message in reversed(_dicts(messages)):
        if message.get("role") == "user":
            break
        turn.append(message)
    calls: dict[str, dict] = {}
    for message in reversed(turn):
        for call in _dicts(message.get("tool_calls")) if message.get("role") == "assistant" else ():
            if isinstance(call.get("id"), str) and isinstance(call.get("function"), dict):
                calls[call["id"]] = call["function"]
        ident = message.get("tool_call_id")
        call = calls.get(ident) if message.get("role") == "tool" and isinstance(ident, str) else None
        if call is None:
            continue
        said = message.get("content")
        if call.get("name") in _WRITES:
            result, at = _json_object(said), message.get("timestamp")
            named = result.get("files_modified") if not result.get("error") else None
            for path in named if isinstance(named, list) else ():
                if isinstance(path, str):
                    yield path, float(at) if isinstance(at, (int, float)) else None
        elif call.get("name") == _PLAN_WRITES and isinstance(said, str) and _PLAN_DONE.match(said):
            for change in _dicts(_json_object(call.get("arguments")).get("changes")):
                if isinstance(change.get("path"), str):
                    yield change["path"], None


# ── which file is meant ──────────────────────────────────────────────────────


def _place(whole: str) -> str:
    """One spelling for one file: the folder it is in with its links followed, and its own name."""
    whole = os.path.normpath(whole)
    return os.path.normcase(os.path.join(os.path.realpath(os.path.dirname(whole)), os.path.basename(whole)))


class _Changes:
    """What git lists as changed in a Workspace's folder, and which of it a path names."""

    def __init__(self, folder: str, listed: list[dict], base: str | None) -> None:
        self._folder, self._base = folder, base
        self._by_place = {_place(os.path.join(folder, *one["path"].split("/"))): one for one in listed}

    def named(self, path: str, *, short_from: tuple[str | None, ...]) -> dict | None:
        """The one change `path` names: a whole path as it is, a short one from each folder it may be read from.
        None when it names none, or could mean two."""
        whole = [path] if os.path.isabs(path) else [os.path.join(base, path) for base in short_from if base]
        found = {}
        for one in whole:
            if paths.where(one, self._folder).allows():
                change = self._by_place.get(_place(one))
                if change is not None:
                    found[change["path"]] = change
        return next(iter(found.values())) if len(found) == 1 else None

    def changed_by(self, step: str) -> dict | None:
        """The change a step made. A short path is read from the folder the turn ran in, and only when that is known;
        the Workspace's folder is asked too, so a name that is changed in both places is dropped."""
        change = self.named(step, short_from=(self._base, self._folder if self._base else None))
        if change is None or os.path.isabs(step):
            return change
        meant = os.path.join(self._base or "", step)
        return change if self.named(meant, short_from=()) == change else None

    def said_of(self, path: str) -> dict | None:
        """The change a line of the answer is about: a path from the Workspace's folder or from where the turn ran."""
        return self.named(path, short_from=(self._folder, self._base))


def _fingerprint(folder: str, change: dict, most: int = MOST_BYTES) -> tuple[str, int] | None:
    """What a changed file is now: the SHA-256 of its bytes and how many were read, or `removed`. None for a link,
    for anything that is not a plain file inside the folder, and for one larger than `most`."""
    whole = os.path.join(folder, *change["path"].split("/"))
    if not paths.where(whole, folder).allows():
        return None
    try:
        about = os.lstat(whole)
    except FileNotFoundError:
        return ("removed", 0) if change["kind"] == "removed" else None
    except OSError:
        return None  # it cannot be looked at, so nothing is said of it
    if change["kind"] == "removed" or not stat.S_ISREG(about.st_mode) or about.st_size > most:
        return None
    try:
        # Neither follows a link put there since, nor waits on a pipe.
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(whole, flags), "rb") as opened:
            if not stat.S_ISREG(os.fstat(opened.fileno()).st_mode):
                return None
            data = opened.read(most + 1)
    except OSError:
        return None
    return (hashlib.sha256(data).hexdigest(), len(data)) if len(data) <= most else None


def _written_since(folder: str, change: dict, at: float) -> bool:
    try:
        return os.lstat(os.path.join(folder, *change["path"].split("/"))).st_mtime > at + _SLACK
    except OSError:
        return False  # it is gone: git's kind says so


# ── keeping ──────────────────────────────────────────────────────────────────


def _last_save(folder: str) -> str:
    found = history.saves(folder, 1)["saves"]
    return found[0]["id"] if found else ""


def _works_here(books: Books, agent: str, session: str, base: str | None) -> Workspace | None:
    """The Workspace whose own folder this Session of this Agent works in: the one it started in, not a copy of it."""
    started = session_copies.started_in(books, session) if session else None
    place = next((one for one in books.store.workspaces() if one.id == started and one.folder), None)
    # A Session started where nobody watched is kept as started nowhere, so one that is here was watched.
    if place is None or not access.works_in(agent, place, watched=lambda: True, started_in=lambda: started):
        return None
    if base and held_to(base, place.folder) != place.folder:
        return None
    return None if session_copies.held_copy(books, session, None, []) else place


def keep(store: BrainStore, *, agent: str, session: str, answer: object, messages: object, base: str | None) -> int:
    """Keep what an Agent said at the end of a finished turn, as far as the turn's own steps bear it out; how many
    sentences were kept. `messages`: the conversation as the engine hands it over, this turn last. `base`: the folder
    the turn ran in, when it is known. Raises when the store cannot be read or written: the caller notes it."""
    told = read(answer)
    if not told.changed:
        return 0
    place = _works_here(Books(store), agent, session, base)
    if place is None:
        return 0
    folder = str(place.folder)
    try:
        with history.one_call():
            listed, since = history.changes(folder)["changes"], _last_save(folder)
    except ValueError:
        return 0  # a history Joyfillia will not use, or that is busy: Save and share says so itself
    with paths.one_call():
        changes = _Changes(folder, listed, base)
        done: dict[str, float | None] = {}
        for step, at in _steps(messages):
            change = changes.changed_by(step)
            if change is not None:
                done[change["path"]] = at
        rows: dict[str, tuple] = {}
        for path, about in told.changed:
            change, about = changes.said_of(path), sentence(about)
            if change is None or not about or change["path"] not in done:
                continue
            at, found = done[change["path"]], _fingerprint(folder, change)
            if found is not None and not (at is not None and _written_since(folder, change, at)):
                rows[change["path"]] = (about, change["kind"], found[0])
    if not rows:
        return 0
    line = sentence(told.save)

    def work(db: sqlite3.Connection) -> None:
        # What was said before the last save is of no more use: it is never shown again.
        db.execute("DELETE FROM own_words WHERE workspace_id = ? AND since != ?", (place.id, since))
        turn = db.execute("SELECT coalesce(max(turn), 0) + 1 FROM own_words WHERE workspace_id = ?", (place.id,)).fetchone()[0]
        for path, (about, kind, mark) in rows.items():
            db.execute(
                "INSERT OR REPLACE INTO own_words (workspace_id, path, agent, sentence, kind, fingerprint, since, turn,"
                " line, said_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (place.id, path, agent, about, kind, mark, since, turn, line, utc_now()),
            )

    store.write(work)
    return len(rows)


class Listener:
    """One Agent's part of this, for its connection to the Brain (`BrainProvider`): what it is taught, and each
    finished turn, read on a thread and a connection of its own, one after the other. It holds up neither the turn nor
    the Brain. Nothing is raised: a failure is given to `problem`, which notes its kind."""

    def __init__(self, folder: Path, agent: str, problem: Callable[[str, BaseException], None]) -> None:
        self._folder, self._agent, self._problem = folder, agent, problem
        self._thread: threading.Thread | None = None

    def briefing(self, session: str, store: BrainStore) -> str:
        """What the Agent is taught, or '' where this Session does not stand in the folder of a Workspace of its."""
        try:
            return "\n\n" + BRIEFING if taught(self._agent, hermes_base(session), store.workspaces()) else ""
        except Exception as error:
            self._problem("own words briefing", error)
            return ""

    def heard(self, session: str, answer: object, messages: object) -> None:
        if not read(answer).changed:
            return
        before = self._thread
        try:
            base = hermes_base(session)  # asked now: the next turn may stand elsewhere
            self._thread = threading.Thread(
                target=self._keep, args=(before, session, answer, messages, base), name="joyfillia-own-words", daemon=True
            )
            self._thread.start()
        except Exception as error:
            self._thread = before
            self._problem("read what an Agent said about its work", error)

    def _keep(self, before: threading.Thread | None, session: str, answer: object, messages: object, base: str | None) -> None:
        if before is not None:
            before.join()
        try:
            store = BrainStore(self._folder)
            try:
                keep(store, agent=self._agent, session=session, answer=answer, messages=messages, base=base)
            finally:
                store.close()
        except Exception as error:
            self._problem("keep what an Agent said about its work", error)

    def wait(self, timeout: float = 30.0) -> None:
        """Wait for the last turn to be read. For tests."""
        if self._thread is not None:
            self._thread.join(timeout)


# ── showing ──────────────────────────────────────────────────────────────────

_noted: set[str] = set()
"""The kinds of failure this program has noted already: the door is asked every few seconds."""


def beside(store: BrainStore, workspace_id: int, folder: str, answer: dict, names: Callable[[], Mapping[str, str]]) -> dict:
    """Git's own answer (`history.changes`) with what an Agent said beside it: `said` on a change, `{sentence, by}`,
    and `proposed`, `{line, by}`, for the next save. Nothing of git's answer is left out, moved or changed. When what
    was said cannot be read, git's answer stands alone and the kind of failure is noted."""
    try:
        return _beside(store, workspace_id, folder, answer, names)
    except Exception as error:
        if type(error).__name__ not in _noted:
            _noted.add(type(error).__name__)
            note_problem(store.folder, agent="", operation=READING, error=error)
        return answer


def _beside(store: BrainStore, workspace_id: int, folder: str, answer: dict, names: Callable[[], Mapping[str, str]]) -> dict:
    kept = {row[0]: row[1:] for row in store.read(
        "SELECT path, agent, sentence, kind, fingerprint, since, turn, line FROM own_words WHERE workspace_id = ?",
        (workspace_id,),
    )}
    asked = [one for one in answer["changes"] if one["path"] in kept and kept[one["path"]][2] == one["kind"]]
    if not asked:
        return answer
    last, room = _last_save(folder), MOST_TOGETHER
    true: set[str] = set()
    with paths.one_call():
        for change in asked:
            _agent, _sentence, _kind, mark, since, _turn, _line = kept[change["path"]]
            found = _fingerprint(folder, change, min(MOST_BYTES, room)) if since == last else None
            if found is not None:
                room -= found[1]
                if found[0] == mark:
                    true.add(change["path"])
    if not true:
        return answer
    called = names()

    def by(agent: str) -> str:
        return shown.visible(called.get(agent) or agent)

    given = dict(answer, changes=[
        {**one, "said": {"sentence": shown.visible(kept[one["path"]][1], lines=True), "by": by(kept[one["path"]][0])}}
        if one["path"] in true else one
        for one in answer["changes"]
    ])
    # The newest line only, and only while every file it was about is still what it was.
    newest = max(row[5] for row in kept.values())
    about = {path: row for path, row in kept.items() if row[5] == newest}
    agent, *_, line = next(iter(about.values()))
    if line and about.keys() <= true:
        given["proposed"] = {"line": shown.visible(line, lines=True), "by": by(agent)}
    return given
