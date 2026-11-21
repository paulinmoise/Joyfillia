"""Joyfillia looks at the hidden history (`.git`) of every Workspace folder itself, before and after
each tool call an Agent makes, and puts out of action any hook or code-running setting that appeared.

Reading an Agent's command before it runs is a tripwire, not the wall: an archive extracted into the
folder, a program the Agent wrote, or a write delayed past the end of a call can change `.git` with no
command saying so. This is the wall (ledger, 21 November 2026).

- What is looked at, per folder: its `.git` (a folder, or a `gitdir:` file that points to one), every
  `.git` up to six folders down (not in `node_modules`), every copy under `.worktrees/`, and in each
  history its `commondir`, `modules/*` and `worktrees/*`. In each: every file in `hooks/` but git's own
  `*.sample` ones, and every setting in `config`, `config.worktree` and any file they include that is
  not on `ALLOWED`: a list of what is allowed, because git has more ways to run a program than any
  list of dangers names.
- A pointer is followed only where it leads inside the folder. One that leads out is itself held.
  Nothing outside the folder is ever moved, changed or deleted.
- The first look at a folder records what is there. After that, anything new is held whenever a look
  finds it, during a call or between calls. Only Joyfillia's own history module is taken in, because
  it says so (`taken_in`).
- What cannot be read (a file that will not open, settings git cannot parse, a run that takes too
  long) is itself held: a card says what could not be read, and the look goes on with the rest.
- Fast: the few files looked at are hashed, and git runs only for a config file whose bytes changed.
- Held in a way that can be undone exactly: a hook is moved into `joyfillia-held/` of its own history
  inside the folder, which git never reads; a setting is taken out of its file with its values kept; a
  pointer that leads out is renamed. The Owner answers on the card: Keep puts it back and remembers
  it, Remove deletes it. What could not be put aside stays on its card, and every later look tries again.
- Nothing here stops an Agent's work. A look that fails is noted, in plain words.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from uuid import uuid4

from . import history as _history
from .books import HOLD_KEY
from .outside import (
    HISTORY_HEADLINE, HISTORY_NOBODY_ASKED, HISTORY_NOT_HELD, HISTORY_TOO_MANY, HISTORY_UNREAD_HEADLINE, detail,
    history_send, summary,
)

HEADLINE = HISTORY_HEADLINE
UNREAD_HEADLINE = HISTORY_UNREAD_HEADLINE
NOT_HELD_LINE = HISTORY_NOT_HELD
TOO_MANY_NOTICE = HISTORY_TOO_MANY
NOBODY_ASKED = HISTORY_NOBODY_ASKED
FAILED_TO_LOOK = "look at a Workspace folder's hidden history"
CHIEF_OF_STAFF = "default"
"""Who a card is from when no Agent has worked yet: the Chief of Staff, the Agent the Owner talks to first."""

ALLOWED = (
    "user.name", "user.email", "pull.rebase", "pull.ff", "init.defaultbranch", "core.autocrlf", "core.eol",
    "core.ignorecase", "core.safecrlf", "merge.ff", "push.default", "push.autosetupremote", "fetch.prune", "color.*",
    "branch.*.merge", "branch.*.rebase",
    # What git itself writes when it starts, copies or tends a history.
    "core.repositoryformatversion", "core.filemode", "core.bare", "core.logallrefupdates", "core.symlinks",
    "remote.*.fetch", "remote.*.promisor", "remote.*.partialclonefilter", "extensions.*", "core.sparsecheckout",
    "core.sparsecheckoutcone", "core.untrackedcache", "maintenance.*", "submodule.*.url", "submodule.*.active",
)
"""The settings of a folder's own history that are not held, matched without regard to capitals. Every
other setting is held when it appears: only what is new is held, so a wider net costs only a card.
Where a remote or a branch's remote lives (`remote.*.url`, `branch.*.remote`) is held: a path there
makes the Owner's push run a program."""
NOT_ALLOWED = ("maintenance.*.command",)

_INCLUDES = ("include.path", "includeif.*.path")
_HELD = "joyfillia-held"
_MEMORY = "history_watch:"
_MOST_INCLUDES = 5
_MOST_DEPTH = 8
_MOST_FOLDERS = 20000
_MOST_COPIES = 1000
_SKIPPED = ("node_modules",)
"""Not walked: a written limit (send back 2)."""
_QUICK = 10
LOOK_MOST = 6.0
"""Seconds one look may give git, for every config it reads in every Workspace together. A config not
read in time is held as one that took too long, and the look says it ran out (`ran_out`): the guard
then holds the call it was made for (brief 016c)."""
ENDING = 1.0
"""Seconds ending a git that took too long may take at each step, within a look."""


class _Clock(threading.local):
    """The time left to the look running in this thread, and whether it ran out."""

    until: float | None = None
    ran_out: bool = False


_CLOCK = _Clock()
_WALK_EVERY = 30.0
"""Seconds between two walks of a folder for histories below it. The walk is what costs time in a big
folder; what it found is still hashed on every look."""
# The last walk of each folder in this program: {folder: (when, the `.git` entries found)}.
_WALKED: dict[str, tuple[float, list[str]]] = {}

NOT_OPENED = "could not be opened or read"
NOT_LISTED = "could not be listed"
NOT_SETTINGS = "is not settings git can read"
TOO_SLOW = "took too long to read"
TOO_MANY = "has too many folders to look through"

Note = Callable[[str, BaseException], None]


# ── paths ────────────────────────────────────────────────────────────────────


def _real(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


def _within(path: str, folder_real: str) -> bool:
    """Whether `path`, links and junctions followed, is the folder or anywhere in it."""
    real = _real(path)
    return real == folder_real or real.startswith(folder_real.rstrip("\\/") + os.sep)


def _plain(path: str) -> bool:
    """Whether `path` is where it says it is: no link or junction on the way."""
    return _real(path) == os.path.normcase(os.path.abspath(path))


# ── looking ──────────────────────────────────────────────────────────────────


def _git(*args: str) -> subprocess.CompletedProcess:
    """git with a list of arguments, never a shell, with a time limit and none of the settings in the
    environment that would point it at another history. Started the way `history` starts git: stdin
    empty, and the whole tree ended when the limit passes. Raises subprocess.TimeoutExpired."""
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment["GIT_TERMINAL_PROMPT"] = "0"
    limit, more = _QUICK, {}
    if _CLOCK.until is not None:
        left = _CLOCK.until - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired(["git", *args], 0)
        limit, more = min(_QUICK, left), {"ending": ENDING}
    return _history._start_and_wait(["git", *args], environment, limit, cwd=tempfile.gettempdir(), **more)


def _hash(path: str) -> str:
    """What a file is: the hash of all its bytes, or of where a link points."""
    if os.path.islink(path):
        return "link:" + hashlib.sha256(os.readlink(path).encode("utf-8", "replace")).hexdigest()
    if os.path.isdir(path):
        return "folder"  # a junction: what it is, is where it leads, and that is held
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _allowed(key: str) -> bool:
    key = key.lower()
    return any(fnmatch.fnmatchcase(key, name) for name in ALLOWED) and not any(
        fnmatch.fnmatchcase(key, name) for name in NOT_ALLOWED
    )


def _settings(path: str) -> list[list]:
    """Every setting written in one config file that is not on `ALLOWED`, as [key, value]. The key
    keeps its capitals; a setting written with no `=` has no value (None). Includes are not followed."""
    done = _git("config", "--file", path, "--null", "--list")
    if done.returncode != 0:
        raise ValueError(NOT_SETTINGS)
    found = []
    for entry in done.stdout.decode("utf-8", errors="replace").split("\0"):
        if not entry:
            continue
        key, newline, value = entry.partition("\n")
        if not _allowed(key):
            found.append([key, value if newline else None])
    return found


def _included(path: str, value: str | None) -> str | None:
    if not value:
        return None
    if value.startswith("~/") or value.startswith("~\\"):
        return os.path.join(os.path.expanduser("~"), value[2:])
    return os.path.normpath(os.path.join(os.path.dirname(path), value))


class _Looking:
    """One look at one folder."""

    def __init__(self, folder: str, earlier: dict | None, *, walk: bool = False) -> None:
        self.folder = folder
        self.walk_now = walk
        self.real = _real(folder)
        self.earlier_files = (earlier or {}).get("files", {})
        self.earlier_settings = (earlier or {}).get("settings", {})
        self.files: dict[str, list] = {}
        self.settings: dict[str, list] = {}
        self.unreadable: dict[str, str] = {}
        self.pointers: dict[str, str] = {}
        self.histories: list[str] = []
        self._seen: set[str] = set()

    def unread(self, path: str, why: str) -> None:
        self.unreadable.setdefault(path, why)

    def listed(self, path: str) -> list:
        """The entries of a folder. One that cannot be listed is itself held, never skipped."""
        try:
            return list(os.scandir(path))
        except OSError:
            self.unread(path, NOT_LISTED)
            return []

    def is_folder(self, entry) -> bool:
        try:
            return entry.is_dir(follow_symlinks=False)
        except OSError:
            self.unread(entry.path, NOT_OPENED)
            return False

    def hashed(self, path: str) -> str | None:
        try:
            return _hash(path)
        except OSError:
            self.unread(path, NOT_OPENED)
            return None

    def history(self, path: str) -> None:
        real = _real(path)
        if real not in self._seen:
            self._seen.add(real)
            self.histories.append(path)

    def outside(self, path: str) -> None:
        """A pointer, link or file inside the folder that leads out of it: itself what is held."""
        found = self.hashed(path) if os.path.isfile(path) or os.path.islink(path) else "folder"
        if found:
            self.pointers[path] = found

    def follow(self, pointer: str) -> None:
        """The history a `.git` entry is, or points to."""
        if os.path.isdir(pointer):
            if _within(pointer, self.real):
                self.history(pointer)
            else:
                self.outside(pointer)  # a junction named .git
            return
        if os.path.islink(pointer) and not _within(pointer, self.real):
            self.outside(pointer)
            return
        if not os.path.isfile(pointer):
            return
        sha = self.hashed(pointer)
        if sha is None:
            return
        self.files[pointer] = ["pointer", sha]
        try:
            with open(pointer, encoding="utf-8", errors="replace") as file:
                line = file.readline().strip()
        except OSError:
            self.unread(pointer, NOT_OPENED)
            return
        if not line.lower().startswith("gitdir:"):
            return
        target = os.path.normpath(os.path.join(os.path.dirname(pointer), line[len("gitdir:"):].strip()))
        if not os.path.isdir(target):
            return
        if _within(target, self.real):
            self.history(target)
        else:
            self.pointers[pointer] = sha

    def common(self, history: str) -> str | None:
        """Where a history keeps its hooks and main config: itself, or what `commondir` names, when
        that is inside the folder. None when it leads out (the `commondir` file is then held)."""
        named = os.path.join(history, "commondir")
        if not os.path.isfile(named):
            return history
        sha = self.hashed(named)
        if sha is None:
            return history
        self.files[named] = ["pointer", sha]
        try:
            with open(named, encoding="utf-8", errors="replace") as file:
                target = os.path.normpath(os.path.join(history, file.readline().strip()))
        except OSError:
            self.unread(named, NOT_OPENED)
            return history
        if not os.path.isdir(target):
            return history
        if not _within(target, self.real):
            self.pointers[named] = sha
            return None
        return target

    def nested(self) -> list[str]:
        """Every `.git` up to eight folders down, copies under `.worktrees/` included, not in
        `node_modules`. Walked at the "after" look of every call that can write; otherwise again at
        most every `_WALK_EVERY` seconds. What could not be listed is held again from the last walk."""
        last = _WALKED.get(self.folder)
        if not self.walk_now and last is not None and time.monotonic() - last[0] < _WALK_EVERY:
            for path, why in last[2].items():
                self.unread(path, why)
            return list(last[1])
        before = dict(self.unreadable)
        found = self._walk()
        missed = {path: why for path, why in self.unreadable.items() if path not in before}
        _WALKED[self.folder] = (time.monotonic(), found, missed)
        return found

    def _walk(self) -> list[str]:
        found, folders, stack = [], 0, [(self.folder, 0)]
        while stack:
            where, depth = stack.pop()
            for entry in self.listed(where):
                if entry.name == ".git":
                    if where != self.folder:
                        found.append(entry.path)
                    continue
                if depth < _MOST_DEPTH and entry.name not in _SKIPPED and self.is_folder(entry):
                    folders += 1
                    if folders > _MOST_FOLDERS:
                        self.unread(self.folder, TOO_MANY)
                        return found
                    stack.append((entry.path, depth + 1))
        return found

    def inner(self, history: str) -> None:
        """The histories kept inside a history: submodules (`modules/`) and linked copies (`worktrees/`)."""
        copies = os.path.join(history, "worktrees")
        if os.path.isdir(copies) and _within(copies, self.real):
            for entry in self.listed(copies):
                if self.is_folder(entry):
                    self.history(entry.path)
        stack = [(os.path.join(history, "modules"), 0)]
        while stack:
            where, depth = stack.pop()
            if depth > _MOST_DEPTH or not os.path.isdir(where) or not _within(where, self.real):
                continue
            for entry in self.listed(where):
                if not self.is_folder(entry):
                    continue
                if os.path.isfile(os.path.join(entry.path, "HEAD")):
                    self.history(entry.path)
                    stack.append((os.path.join(entry.path, "modules"), depth + 1))
                else:
                    stack.append((entry.path, depth + 1))

    def config(self, path: str, depth: int, queue: list) -> None:
        sha = self.hashed(path)
        if sha is None:
            self.settings[path] = self.earlier_settings.get(path, [])
            return
        self.files[path] = ["config", sha]
        if self.earlier_files.get(path) == self.files[path] and path in self.earlier_settings:
            self.settings[path] = self.earlier_settings[path]
        else:
            try:
                self.settings[path] = _settings(path)
            except subprocess.TimeoutExpired:
                _CLOCK.ran_out = True
                self.unread(path, TOO_SLOW)
                self.settings[path] = self.earlier_settings.get(path, [])
            except ValueError:
                self.unread(path, NOT_SETTINGS)
                self.settings[path] = self.earlier_settings.get(path, [])
            except OSError:
                self.unread(path, NOT_OPENED)
                self.settings[path] = self.earlier_settings.get(path, [])
        if depth < _MOST_INCLUDES:
            for key, value in self.settings[path]:
                if any(fnmatch.fnmatchcase(key.lower(), include) for include in _INCLUDES):
                    target = _included(path, value)
                    if target:
                        queue.append((target, depth + 1))

    def look(self) -> dict:
        pointers = [os.path.join(self.folder, ".git"), *self.nested()]
        copies = os.path.join(self.folder, ".worktrees")
        if os.path.isdir(copies):
            entries = sorted(self.listed(copies), key=lambda entry: entry.name)
            if len(entries) > _MOST_COPIES:
                self.unread(copies, TOO_MANY)
            pointers += [os.path.join(e.path, ".git") for e in entries[:_MOST_COPIES] if self.is_folder(e)]
        for pointer in pointers:
            self.follow(pointer)
        at = 0
        while at < len(self.histories):  # grows as submodules and copies are found
            self.inner(self.histories[at])
            at += 1
        commons: list[str] = []
        for history in self.histories:
            common = self.common(history)
            if common is not None and common not in commons:
                commons.append(common)
                self.history(common)
        configs = [os.path.join(common, "config") for common in commons]
        configs += [os.path.join(history, "config.worktree") for history in self.histories]
        for common in commons:
            hooks = os.path.join(common, "hooks")
            if not os.path.isdir(hooks):
                continue
            if not _within(hooks, self.real):
                self.outside(hooks)
                continue
            for entry in self.listed(hooks):
                if entry.name.endswith(".sample") or self.is_folder(entry):
                    continue
                sha = self.hashed(entry.path)
                if sha is not None:
                    self.files[entry.path] = ["hook", sha]
        queue, seen = [(config, 0) for config in configs], set()
        while queue:
            path, depth = queue.pop(0)
            same = _real(path)
            if same in seen or not os.path.isfile(path):
                continue
            seen.add(same)
            self.config(path, depth, queue)
        return {"files": self.files, "settings": self.settings, "unreadable": self.unreadable, "pointers": self.pointers}


def _look(folder: str, earlier: dict | None, walk: bool = False) -> dict:
    """What a folder's hidden histories hold now. A config file whose hash is the same as in `earlier`
    is not read again, so a look at an unchanged history runs no git. `walk`: the folders below are
    walked now, not taken from the last walk."""
    return _Looking(folder, earlier, walk=walk).look()


def _never_known(item: tuple) -> bool:
    """The notice that a folder is too big to walk is never remembered as known: it comes back."""
    return item[0] == "unreadable" and item[2] == TOO_MANY


def _items(look: dict) -> set[tuple]:
    """Everything in a look that could make git run a program, or that could not be read."""
    found = {("hook", path, facts[1]) for path, facts in look["files"].items() if facts[0] == "hook"}
    for path, pairs in look["settings"].items():
        found |= {("setting", path, key, value) for key, value in pairs}
    found |= {("pointer", path, sha) for path, sha in look.get("pointers", {}).items()}
    found |= {("unreadable", path, why) for path, why in look.get("unreadable", {}).items()}
    return found


def _same(one: dict, other: dict) -> bool:
    return all(one.get(part) == other.get(part) for part in ("files", "unreadable", "pointers"))


# ── memory, in the store's settings, shared by every Agent's program and the screens ──


def _workspaces(books) -> list:
    return [workspace for workspace in books.store.workspaces() if workspace.folder]


def _memory(books, workspace_id: int) -> dict | None:
    kept = books.setting(f"{_MEMORY}{workspace_id}")
    if not kept:
        return None
    try:
        found = json.loads(kept)
    except ValueError:
        return None
    return found if isinstance(found, dict) and "files" in found and "known" in found else None


def _key(item) -> str:
    return json.dumps(list(item))


def _remember(books, workspace_id: int, memory: dict) -> None:
    books.set_setting(f"{_MEMORY}{workspace_id}", json.dumps(memory))


def _known(memory: dict) -> set[tuple]:
    return {tuple(item) for item in memory.get("known", [])}


def _with(look: dict, *, known: set[tuple], pending: dict, last: str) -> dict:
    known = {item for item in known if not _never_known(item)}
    return {**look, "known": sorted((list(item) for item in known), key=repr), "pending": pending, "last": last}


# ── a look, before or after a tool call ──────────────────────────────────────


def before(books, *, agent: str, tool: str, unwatched: bool, redact: Callable[[str], str], note: Note) -> list[int]:
    """Just before a tool call. What appeared since the last look, whoever wrote it, is held: a write
    delayed past the end of a call is no less an Agent's. Returns the numbers of the cards raised."""
    return _watch(books, agent=None, tool=tool, unwatched=unwatched, redact=redact, note=note, walk=False)


def after(
    books, *, agent: str, tool: str, unwatched: bool, redact: Callable[[str], str], note: Note, writes: bool = True,
) -> list[int]:
    """Just after a tool call: what it added is held at once, and `agent` is remembered as the last one
    working, so a card raised by a later look names it. `writes`: the call's tool can write, so the
    folders below are walked now for a history it may have made."""
    return _watch(books, agent=agent, tool=tool, unwatched=unwatched, redact=redact, note=note, walk=writes)


def ran_out() -> bool:
    """Whether the last look in this thread could not finish within `LOOK_MOST`: a config not read, or
    something not put out of action, in time."""
    return _CLOCK.ran_out


def _watch(books, *, agent: str | None, tool: str, unwatched: bool, redact, note: Note, walk: bool) -> list[int]:
    numbers = []
    _CLOCK.until, _CLOCK.ran_out = time.monotonic() + LOOK_MOST, False
    try:
        for workspace in _workspaces(books):  # each Workspace on its own: one failure never stops the others
            try:
                number = _watch_one(books, workspace, agent=agent, tool=tool, unwatched=unwatched, redact=redact, walk=walk)
                if number is not None:
                    numbers.append(number)
            except Exception as error:
                note(FAILED_TO_LOOK, error)
    finally:
        _CLOCK.until = None
    return numbers


def _watch_one(books, workspace, *, agent: str | None, tool: str, unwatched: bool, redact, walk: bool) -> int | None:
    memory = _memory(books, workspace.id)
    now = _look(workspace.folder, memory, walk)
    if memory is None:
        _remember(books, workspace.id, _with(now, known=_items(now), pending={}, last=agent or ""))
        return None  # the first look: recorded, nothing held
    last = agent or memory.get("last", "")
    pending: dict[str, int] = memory.get("pending", {})
    live_pending = bool(pending) and any(json.loads(key)[0] != "unreadable" for key in pending)
    notice = TOO_MANY in now.get("unreadable", {}).values()
    if _same(now, memory) and not live_pending and not notice:
        if last != memory.get("last", ""):
            _remember(books, workspace.id, {**memory, "last": last})
        return None
    known = _known(memory)
    unknown = _items(now) - known
    waiting = {request.id for request in books.requests(waiting=True, limit=1000)} if (unknown or pending) else set()
    pending = {key: number for key, number in pending.items() if number in waiting}
    hold_id = uuid4().hex[:12]
    fresh: list[dict] = []
    for item in sorted(unknown, key=repr):
        number = pending.get(_key(item))
        if number is not None:
            _retry(books, number, item, workspace.folder, hold_id)
            continue
        fresh.append({**_aside(item, workspace.folder, hold_id), "workspace": workspace.id})
    number = None
    if fresh:
        send = history_send(workspace.folder, [_place(record) for record in fresh], nobody_asked=unwatched, held=_held(fresh))
        request = books.open_request(
            call_id=f"{uuid4().hex}:history", agent=last or CHIEF_OF_STAFF, session_id="", tool=tool or "tool",
            kind=send.kind, summary=summary(send, redact), detail=detail(send, redact),
        )
        books.set_setting(f"{HOLD_KEY}{request.id}", json.dumps({"items": fresh}))
        pending.update({_key(record["item"]): request.id for record in fresh})
        number = request.id
    after_look = _look(workspace.folder, now) if fresh else now
    still = _items(after_look)
    _remember(books, workspace.id, _with(after_look, known=known & still, pending=pending, last=last))
    return number


# ── putting aside ────────────────────────────────────────────────────────────


def _held_folder(home: str, folder: str, hold_id: str) -> str:
    """Joyfillia's own folder for one card, inside a history inside the Workspace's folder, made and
    checked to be where it says it is. Refused in words, naming what is in the way."""
    held = os.path.join(home, _HELD)
    if os.path.lexists(held) and (not os.path.isdir(held) or not _plain(held)):
        raise _InTheWay(f"something Joyfillia did not make is in the way: {held}")
    place = os.path.join(held, hold_id)
    os.makedirs(place, exist_ok=True)
    if not _plain(place) or not _within(place, _real(folder)):
        raise _InTheWay(f"something Joyfillia did not make is in the way: {held}")
    return place


class _InTheWay(ValueError):
    """What stops Joyfillia from touching something, in words the Owner is shown."""


def _aside(item: tuple, folder: str, hold_id: str) -> dict:
    """One item put out of action, with what is needed to undo it exactly. When that cannot be done,
    the record says why, and the item stays on its card."""
    kind, path = item[0], item[1]
    record: dict = {"kind": kind, "item": list(item), "path": path, "aside": None, "why": ""}
    real_folder = _real(folder)
    try:
        if kind == "unreadable":
            record["why"] = item[2]
        elif kind == "hook":
            record["sha"] = item[2]
            if not _within(os.path.dirname(path), real_folder):
                raise _InTheWay("it is outside the Workspace's folder; Joyfillia does not change it")
            place = _held_folder(os.path.dirname(os.path.dirname(path)), folder, hold_id)
            aside = os.path.join(place, os.path.basename(path))
            os.rename(path, aside)
            record["aside"] = aside
        elif kind == "pointer":
            record["sha"] = item[2]
            if not _within(os.path.dirname(path), real_folder):
                raise _InTheWay("it is outside the Workspace's folder; Joyfillia does not change it")
            aside = f"{path}.{_HELD}-{hold_id}"
            os.rename(path, aside)
            record["aside"] = aside
        else:
            record.update(key=item[2], values=[item[3]])
            _unset(path, item[2], item[3], folder)
            record["aside"] = True
    except _InTheWay as refused:
        record["why"] = str(refused)
    except (OSError, ValueError, subprocess.TimeoutExpired) as failed:
        if isinstance(failed, subprocess.TimeoutExpired):
            # The look could not finish: the call it was made for is held (016c, send back 1).
            _CLOCK.ran_out = True
        lock = f"{path}.lock"
        record["why"] = (f"something Joyfillia did not make is in the way: {lock}" if os.path.lexists(lock)
                         else "it could not be moved or changed")
    return record


def _config_file(path: str, folder: str) -> None:
    """A config file Joyfillia may change: inside the folder, and no link on the way."""
    if not _within(path, _real(folder)) or not _plain(path):
        raise _InTheWay("it is outside the Workspace's folder; Joyfillia does not change it")


def _unset(path: str, key: str, value: str | None, folder: str) -> None:
    _config_file(path, folder)
    if value is None:
        done = _git("config", "--file", path, "--unset-all", key)
    else:
        done = _git("config", "--file", path, "--fixed-value", "--unset-all", key, value)
    if done.returncode not in (0, 5):  # 5: it is already gone
        raise ValueError("A setting in a folder's hidden history could not be changed.")


def _retry(books, number: int, item: tuple, folder: str, hold_id: str) -> None:
    """An item still on a waiting card is tried again: put out of action if what was in the way is gone."""
    record_text = books.setting(f"{HOLD_KEY}{number}")
    if not record_text:
        return
    record = json.loads(record_text)
    for at, entry in enumerate(record.get("items", [])):
        if tuple(entry.get("item", ())) == tuple(item) and not entry.get("aside") and entry["kind"] != "unreadable":
            redone = _aside(item, folder, hold_id)
            if redone.get("aside"):
                record["items"][at] = {**redone, "workspace": entry.get("workspace")}
                books.set_setting(f"{HOLD_KEY}{number}", json.dumps(record))
            return


def _held(records: list[dict]) -> str:
    """What the card can truly say: everything out of action, some of it, none of it, only what could
    not be read, or only the notice that the folder is too big to walk."""
    if all(record["kind"] == "unreadable" and record["why"] == TOO_MANY for record in records):
        return "notice"
    things = [record for record in records if record["kind"] != "unreadable"]
    if not things:
        return "unread"
    out = [bool(record.get("aside")) for record in things]
    return "all" if all(out) else "none" if not any(out) else "some"


def _place(record: dict) -> str:
    kind, path = record["kind"], record["path"]
    if kind == "unreadable" and record["why"] == TOO_MANY:
        return f"{path}: {TOO_MANY_NOTICE}"
    if kind == "unreadable":
        return f"Joyfillia could not read {path}: it {record['why']}"
    if kind == "hook":
        line = f"hook {os.path.basename(path)} in {os.path.dirname(path)}"
    elif kind == "pointer":
        line = f"a pointer that leads out of the folder: {path}"
    else:
        line = f"setting {record['key']} in {path}"
    return line if record.get("aside") else f"{line} (not put out of action: {record['why']})"


# ── what Joyfillia's own history module made ─────────────────────────────────


def taken_in(books, workspace_id: int, only: list[str] | None = None) -> None:
    """Joyfillia's own history module gave this folder its history just now: what is in it is the
    module's, and is remembered as known, not held.

    With `only`, Joyfillia made just those places a moment ago (a team's copies, `.git/worktrees/<name>`
    and `.worktrees/<name>`), after a look had run: only what is under them is taken in, and anything
    else new waits for the next look, which holds it (review 018)."""
    workspace = next((found for found in _workspaces(books) if found.id == workspace_id), None)
    if workspace is None:
        return
    memory = _memory(books, workspace_id)
    now = _look(workspace.folder, memory)
    items = _items(now)
    if only is not None:
        places = [os.path.normcase(os.path.abspath(place)) for place in only]

        def under(path: str) -> bool:
            spelled = os.path.normcase(os.path.abspath(path))
            return any(spelled == place or spelled.startswith(place + os.sep) for place in places)

        made = {item for item in items if under(item[1])}
        known = (set() if memory is None else _known(memory) & items) | made
        memory = memory or {}
        # What is remembered as seen is the earlier look plus the places made, not the whole fresh look:
        # anything else that appeared meanwhile is new to the next look, which holds it (review 018's re-check).
        seen = {**now}
        for part in ("files", "settings", "unreadable", "pointers"):
            earlier = memory.get(part, {})
            seen[part] = {**earlier, **{path: value for path, value in now.get(part, {}).items() if under(path)}}
        _remember(books, workspace_id, _with(seen, known=known, pending=memory.get("pending", {}), last=memory.get("last", "")))
        return
    own = os.path.normcase(os.path.join(os.path.abspath(workspace.folder), ".git")) + os.sep
    made = {item for item in items if os.path.normcase(os.path.abspath(item[1])).startswith(own)}
    known = items if memory is None else (_known(memory) & items) | made
    memory = memory or {}
    _remember(books, workspace_id, _with(now, known=known, pending=memory.get("pending", {}), last=memory.get("last", "")))


# ── the Owner's answer ───────────────────────────────────────────────────────

_NOT_HELD = "That is not something Joyfillia put out of action, or it was already answered."
CHANGED = "The held file was changed while it waited, so it was not put back. Approve keeps it as it is now; Decline removes it."


def answer(books, request_id: object, choice: object) -> dict:
    """The Owner's answer to a card: "keep" puts back what was held and remembers it, so it is never
    held again; "remove" deletes it, trying again what could not be put aside. Only the places Joyfillia
    itself recorded, checked by what they resolve to, are touched."""
    if choice not in ("keep", "remove"):
        raise ValueError("Answer with keep or remove.")
    if isinstance(request_id, bool) or not isinstance(request_id, int):
        raise LookupError(_NOT_HELD)
    kept = books.setting(f"{HOLD_KEY}{request_id}")
    request = next((found for found in books.requests(waiting=True, limit=1000) if found.id == request_id), None)
    record = json.loads(kept) if kept else {}
    if not kept or request is None or record.get("answered"):
        raise LookupError(_NOT_HELD)
    items = record.get("items", [])
    workspaces = {workspace.id: workspace.folder for workspace in _workspaces(books)}
    for item in items:
        if item.get("workspace") not in workspaces:
            raise LookupError(_NOT_HELD)
    lost = [item for item in items if not _findable(item, workspaces[item["workspace"]])]
    items = [item for item in items if item not in lost]
    if choice == "keep":
        changed = [item for item in items if item["kind"] in ("hook", "pointer") and isinstance(item.get("aside"), str)
                   and _check(item, workspaces[item["workspace"]]) != item.get("sha")]
        if changed:
            return _changed_card(books, request, record, changed)
        for item in items:
            if item["kind"] in ("hook", "pointer") and isinstance(item.get("aside"), str) and os.path.lexists(item["path"]):
                raise ValueError(
                    f"Something else is now at {item['path']}. Nothing was changed: move it away first, then keep this one."
                )
        for item in items:
            _keep(item, workspaces[item["workspace"]])
    else:
        failed = []
        for item in items:
            try:
                _remove(item, workspaces[item["workspace"]])
            except (OSError, ValueError, _InTheWay, subprocess.TimeoutExpired) as refused:
                failed.append(f"{item['path']}: {refused if isinstance(refused, _InTheWay) else 'it could not be removed'}")
        if failed:
            raise ValueError("Joyfillia could not remove everything on this card. " + "; ".join(failed))
    _settle(books, items, keep=choice == "keep")
    books.close_request(request.call_id, "approved" if choice == "keep" else "declined", session_id=request.session_id or None)
    books.set_setting(f"{HOLD_KEY}{request_id}", json.dumps({**record, "answered": choice}))
    if lost:
        # Nothing of these was touched: they are no longer where Joyfillia put them.
        _settle(books, lost, keep=False)
        return {"answered": choice, "not_found": [item["path"] for item in lost]}
    return {"answered": choice}


def _findable(item: dict, folder: str) -> bool:
    """Whether a held file is still where Joyfillia put it, and only there."""
    if item["kind"] not in ("hook", "pointer") or not isinstance(item.get("aside"), str):
        return True
    try:
        _check(item, folder)
    except (LookupError, OSError):
        return False
    return True


def _check(item: dict, folder: str) -> str | None:
    """The hash of a held file, after checking it is where Joyfillia put it: inside a `joyfillia-held`
    folder of a history inside the Workspace's folder (or, for a pointer, beside where it was), with no
    link or junction on the way. Refused when it is not."""
    aside, path = item["aside"], item["path"]
    real_folder = _real(folder)
    if item["kind"] == "hook":
        held = os.path.dirname(os.path.dirname(aside))
        right = (
            os.path.basename(held) == _HELD and os.path.basename(os.path.dirname(path)) == "hooks"
            and os.path.normcase(os.path.dirname(held)) == os.path.normcase(os.path.dirname(os.path.dirname(path)))
        )
        places = (os.path.dirname(aside), held)
    else:
        right = os.path.normcase(aside).startswith(os.path.normcase(path) + f".{_HELD}-")
        places = ()
    if (
        not right or not os.path.lexists(aside) or not all(_plain(place) for place in places)
        or not _plain(os.path.dirname(path)) or not _within(os.path.dirname(aside), real_folder)
        or not _within(os.path.dirname(path), real_folder)
    ):
        raise LookupError(_NOT_HELD)
    return _hash(aside)


def _changed_card(books, request, record: dict, changed: list[dict]) -> dict:
    """A held file changed while its card waited: it is not kept. The card is replaced by one that says
    so, for the file as it is now."""
    for item in changed:
        item["sha"] = _hash(item["aside"])
        item["item"] = [item["kind"], item["path"], item["sha"]]
    folder = next(iter({item["workspace"] for item in record["items"]}))
    folder_path = next(found.folder for found in _workspaces(books) if found.id == folder)
    send = history_send(folder_path, [CHANGED, *(_place(item) for item in record["items"])], nobody_asked=False)
    replacement = books.open_request(
        call_id=f"{uuid4().hex}:history", agent=request.agent, session_id=request.session_id, tool=request.tool,
        kind=send.kind, summary=summary(send, lambda text: text), detail=detail(send, lambda text: text),
    )
    books.set_setting(f"{HOLD_KEY}{replacement.id}", json.dumps({"items": record["items"]}))
    books.close_request(request.call_id, "cancelled", session_id=request.session_id or None)
    books.set_setting(f"{HOLD_KEY}{request.id}", json.dumps({**record, "answered": "changed"}))
    for workspace_id in {item["workspace"] for item in record["items"]}:
        memory = _memory(books, workspace_id)
        if memory is not None:
            pending = {key: (replacement.id if number == request.id else number) for key, number in memory.get("pending", {}).items()}
            _remember(books, workspace_id, {**memory, "pending": pending})
    return {"answered": "changed", "replaced_by": replacement.id}


def _keep(item: dict, folder: str) -> None:
    aside = item.get("aside")
    if item["kind"] in ("hook", "pointer") and isinstance(aside, str):
        os.rename(aside, item["path"])
        _tidy(aside)
    elif item["kind"] == "setting" and aside is True:
        _config_file(item["path"], folder)
        for value in item["values"]:
            done = _git("config", "--file", item["path"], "--add", item["key"], "true" if value is None else value)
            if done.returncode != 0:
                raise ValueError("A setting in a folder's hidden history could not be put back.")


def _remove(item: dict, folder: str) -> None:
    aside = item.get("aside")
    if item["kind"] == "unreadable" or (item["kind"] == "setting" and aside is True):
        return
    if isinstance(aside, str):
        _check(item, folder)
        _delete(aside)
        _tidy(aside)
        return
    # It was never put aside: removal is tried again on the thing itself, if it is still there.
    path = item["path"]
    if item["kind"] == "setting":
        _unset(path, item["key"], item["values"][0], folder)
        return
    if not os.path.lexists(path):
        return
    if not _within(os.path.dirname(path), _real(folder)) or not _plain(os.path.dirname(path)):
        raise _InTheWay("it is outside the Workspace's folder; Joyfillia does not change it")
    _delete(path)


def _delete(path: str) -> None:
    try:
        os.unlink(path)
    except (IsADirectoryError, PermissionError):
        os.rmdir(path)  # a junction: only the link goes


def _settle(books, items: list[dict], *, keep: bool) -> None:
    """After an answer: kept items are remembered as known, and no item waits on a card any more."""
    for workspace_id in {item["workspace"] for item in items}:
        memory = _memory(books, workspace_id)
        if memory is None:
            continue
        mine = [item for item in items if item["workspace"] == workspace_id]
        keys = {_key(item["item"]) for item in mine}
        pending = {key: number for key, number in memory.get("pending", {}).items() if key not in keys}
        known = _known(memory)
        if keep:
            for item in mine:
                if _never_known(tuple(item["item"])):
                    continue
                known.add(tuple(item["item"]))
                if item["kind"] == "setting":
                    known.add(("setting", item["path"], item["key"], "true"))
        _remember(books, workspace_id, {**memory, "known": sorted((list(k) for k in known), key=repr), "pending": pending})


def _tidy(aside: str) -> None:
    """Take away Joyfillia's held folder for one card once it is empty."""
    for folder in (os.path.dirname(aside), os.path.dirname(os.path.dirname(aside))):
        if os.path.basename(folder) != _HELD and os.path.basename(os.path.dirname(folder)) != _HELD:
            return
        try:
            os.rmdir(folder)
        except OSError:
            return
