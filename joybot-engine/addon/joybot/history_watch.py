"""After each tool call an Agent makes, Joyfillia looks at the hidden history (`.git`) of every
Workspace folder itself, and puts out of action any hook or code-running setting that the call added.

Reading an Agent's command before it runs is a tripwire, not the wall: an archive extracted into the
folder, or a program the Agent wrote, can write `.git` without any command saying so. This is the wall.

- What is looked at, per folder: its `.git` (a folder, or a `gitdir:` file that points to one), every
  copy under `.worktrees/` and the history it points to, and the common history of each (`commondir`).
  In each: every file in `hooks/` but git's own `*.sample` ones, and every setting in `config`,
  `config.worktree` and any file they include that is not on `ALLOWED`. A list of what is allowed,
  not of what is dangerous: git has more ways to run a program than any such list names.
- Fast: the few files looked at are hashed. git runs only for a config file whose bytes changed.
- Whose change it is: each call compares what is there after it with what was there just before it.
  What changed between calls (the Owner, Joyfillia's own Save, the engine's app) is taken in quietly.
- Put out of action in a way that can be undone exactly: a hook is moved into `joyfillia-held/` of
  its history, which git never reads; a setting is taken out of its file with its values kept. The
  Owner answers on a card: Keep puts it back and remembers it, Remove deletes it.
- Nothing here stops an Agent's work. A look that fails is noted, in plain words.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import subprocess
import tempfile
from collections.abc import Callable
from uuid import uuid4

from .outside import HISTORY_HEADLINE, HISTORY_NOBODY_ASKED, HISTORY_NOT_HELD, detail, history_send, summary

HEADLINE = HISTORY_HEADLINE
NOBODY_ASKED = HISTORY_NOBODY_ASKED
FAILED_TO_LOOK = "look at a Workspace folder's hidden history"
FAILED_TO_HOLD = "put out of action what an Agent added to a folder's hidden history"
HOLD_MARK = ":history"
"""The end of the call id of every card this module raises: how the screens and the books know one."""

ALLOWED = (
    "user.name", "user.email", "pull.rebase", "pull.ff", "init.defaultbranch", "core.autocrlf", "core.eol",
    "core.ignorecase", "core.safecrlf", "merge.ff", "push.default", "push.autosetupremote", "fetch.prune", "color.*",
    "branch.*.remote", "branch.*.merge",
    # What git itself writes when it starts or copies a history.
    "core.repositoryformatversion", "core.filemode", "core.bare", "core.logallrefupdates", "core.symlinks",
    "remote.*.url", "remote.*.fetch", "extensions.*",
)
"""The settings of a folder's own history that are not held, matched without regard to capitals.
Every other setting is held when an Agent's call adds it: only what is new is held, so a wider net
costs no more than a card."""

_INCLUDES = ("include.path", "includeif.*.path")
_HELD = "joyfillia-held"
_MEMORY = "history_watch:"
_HOLD = "history_hold:"
_MOST_INCLUDES = 5
_MOST_COPIES = 100
_HASHED = 1 << 20
"""A hook larger than this is known by its size, time and file id instead of its bytes."""
_QUICK = 10

# What each call found just before it ran: {(conversation, call): {workspace id: look}}.
_BEFORE: dict[tuple[str, str], dict[int, dict]] = {}

Note = Callable[[str, BaseException], None]


# ── looking ──────────────────────────────────────────────────────────────────


def _git(*args: str) -> subprocess.CompletedProcess:
    """git with a list of arguments, never a shell, with a time limit and none of the settings in the
    environment that would point it at another history."""
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args], capture_output=True, timeout=_QUICK, env=environment, check=False, cwd=tempfile.gettempdir(),
    )


def _hash(path: str) -> str:
    """What a file is: the hash of its bytes, or of where a link points."""
    if os.path.islink(path):
        return "link:" + hashlib.sha256(os.readlink(path).encode("utf-8", "replace")).hexdigest()
    facts = os.stat(path)
    if facts.st_size > _HASHED:
        return f"large:{facts.st_size}:{facts.st_mtime_ns}:{facts.st_ino}"
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def _pointed(pointer: str, files: dict) -> str | None:
    """The history a `.git` folder is, or a `gitdir:` file points to. None when there is none."""
    if os.path.isdir(pointer):
        return pointer
    if not os.path.isfile(pointer):
        return None
    files[pointer] = ["pointer", _hash(pointer)]
    with open(pointer, encoding="utf-8", errors="replace") as file:
        line = file.readline().strip()
    if not line.lower().startswith("gitdir:"):
        return None
    target = os.path.join(os.path.dirname(pointer), line[len("gitdir:"):].strip())
    return os.path.normpath(target) if os.path.isdir(target) else None


def _common(history: str, files: dict) -> str:
    """Where a history keeps its hooks and its main config: itself, or what `commondir` names."""
    named = os.path.join(history, "commondir")
    if not os.path.isfile(named):
        return history
    files[named] = ["pointer", _hash(named)]
    with open(named, encoding="utf-8", errors="replace") as file:
        target = os.path.normpath(os.path.join(history, file.readline().strip()))
    return target if os.path.isdir(target) else history


def _settings(path: str) -> list[list]:
    """Every setting written in one config file that is not on `ALLOWED`, as [key, value]. The key
    keeps its capitals; a setting written with no `=` has no value (None). Includes are not followed."""
    done = _git("config", "--file", path, "--null", "--list")
    if done.returncode != 0:
        raise ValueError("A config file in a folder's hidden history could not be read.")
    found = []
    for entry in done.stdout.decode("utf-8", errors="replace").split("\0"):
        if not entry:
            continue
        key, newline, value = entry.partition("\n")
        if not any(fnmatch.fnmatchcase(key.lower(), allowed) for allowed in ALLOWED):
            found.append([key, value if newline else None])
    return found


def _included(path: str, value: str | None) -> str | None:
    if not value:
        return None
    if value.startswith("~/") or value.startswith("~\\"):
        return os.path.join(os.path.expanduser("~"), value[2:])
    return os.path.normpath(os.path.join(os.path.dirname(path), value))


def _look(folder: str, earlier: dict | None) -> dict:
    """What the folder's hidden history holds now: {"files": {path: [role, hash]}, "settings":
    {config path: [[key, value], ...]}}. A config file whose hash is the same as in `earlier` is not
    read again, so a look at an unchanged history runs no git."""
    files: dict[str, list] = {}
    settings: dict[str, list] = {}
    pointers = [os.path.join(folder, ".git")]
    copies = os.path.join(folder, ".worktrees")
    if os.path.isdir(copies):
        entries = sorted(os.scandir(copies), key=lambda entry: entry.name)[:_MOST_COPIES]
        pointers += [os.path.join(entry.path, ".git") for entry in entries if entry.is_dir(follow_symlinks=False)]
    histories = [found for found in (_pointed(pointer, files) for pointer in pointers) if found]
    commons: list[str] = []
    for history in histories:
        common = _common(history, files)
        if common not in commons:
            commons.append(common)
    configs = [os.path.join(common, "config") for common in commons]
    configs += [os.path.join(history, "config.worktree") for history in histories]
    for common in commons:
        hooks = os.path.join(common, "hooks")
        if not os.path.isdir(hooks):
            continue
        for entry in os.scandir(hooks):
            if entry.name.endswith(".sample") or entry.is_dir(follow_symlinks=False):
                continue
            files[entry.path] = ["hook", _hash(entry.path)]
    known_files = (earlier or {}).get("files", {})
    known_settings = (earlier or {}).get("settings", {})
    queue, seen = [(config, 0) for config in configs], set()
    while queue:
        path, depth = queue.pop(0)
        same = os.path.normcase(os.path.abspath(path))
        if same in seen or not os.path.isfile(path):
            continue
        seen.add(same)
        files[path] = ["config", _hash(path)]
        if known_files.get(path) == files[path] and path in known_settings:
            settings[path] = known_settings[path]
        else:
            settings[path] = _settings(path)
        if depth < _MOST_INCLUDES:
            for key, value in settings[path]:
                if any(fnmatch.fnmatchcase(key.lower(), include) for include in _INCLUDES):
                    target = _included(path, value)
                    if target:
                        queue.append((target, depth + 1))
    return {"files": files, "settings": settings}


def _items(look: dict) -> set[tuple]:
    """Everything in a look that could make git run a program, each told apart by where it is and what it is."""
    found = {("hook", path, facts[1]) for path, facts in look["files"].items() if facts[0] == "hook"}
    for path, pairs in look["settings"].items():
        found |= {("setting", path, key, value) for key, value in pairs}
    return found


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
    return found if isinstance(found, dict) and "files" in found and "settings" in found else None


def _kept(memory: dict | None) -> set[tuple]:
    return {tuple(item) for item in (memory or {}).get("kept", [])}


def _remember(books, workspace_id: int, look: dict, *, kept_too: set[tuple] = frozenset()) -> None:
    kept = _kept(_memory(books, workspace_id)) | set(kept_too)
    books.set_setting(f"{_MEMORY}{workspace_id}", json.dumps({**look, "kept": sorted(kept, key=repr)}))


# ── the hooks of a tool call ─────────────────────────────────────────────────


def before(books, key: tuple[str, str]) -> None:
    """Just before a tool call: what every Workspace folder's history holds. What changed since the
    last look was changed between calls, not by an Agent's call, and is taken in without a card."""
    found: dict[int, dict] = {}
    for workspace in _workspaces(books):
        memory = _memory(books, workspace.id)
        now = _look(workspace.folder, memory)
        if memory is None or now["files"] != memory["files"]:
            _remember(books, workspace.id, now)
        found[workspace.id] = now
    _BEFORE[key] = found


def after(
    books, key: tuple[str, str], *, agent: str, tool: str, unwatched: bool, redact: Callable[[str], str], note: Note,
) -> int | None:
    """Just after a tool call: what it added to a folder's history is put out of action, and one card
    asks the Owner whether to keep it. Returns the card's number, or None when nothing was added.
    Never raises: what cannot be looked at or put aside is noted."""
    session_id, call_id = key
    earlier = _BEFORE.pop(key, None) or {}
    places: list[str] = []
    held: list[dict] = []
    where = ""
    for workspace in _workspaces(books):
        try:
            memory = _memory(books, workspace.id)
            was = earlier.get(workspace.id) or memory
            now = _look(workspace.folder, was)
            if was is None:
                _remember(books, workspace.id, now)  # the first look: recorded, nothing held
                continue
            if now["files"] == was["files"]:
                if memory is None or memory["files"] != now["files"]:
                    _remember(books, workspace.id, now)
                continue
            new = _items(now) - _items(was) - _kept(memory)
            if new:
                hold_id = uuid4().hex[:12]
                for record in _put_aside(new, now, hold_id, note):
                    held.append({**record, "workspace": workspace.id})
                    places.append(_place(record))
                where = where or (_where(sorted(new, key=repr)[0]) if len(new) == 1 else workspace.folder)
                now = _look(workspace.folder, now)
            _remember(books, workspace.id, now)
        except Exception as error:
            note(FAILED_TO_LOOK, error)
    if not held:
        return None
    send = history_send(where, places, nobody_asked=unwatched)
    request = books.open_request(
        call_id=f"{call_id or uuid4().hex}{HOLD_MARK}", agent=agent, session_id=session_id, tool=tool,
        kind=send.kind, summary=summary(send, redact), detail=detail(send, redact),
    )
    books.set_setting(f"{_HOLD}{request.id}", json.dumps({"items": held}))
    return request.id


def _where(item: tuple) -> str:
    return item[1]


def _place(record: dict) -> str:
    if record["kind"] == "hook":
        line = f"hook {os.path.basename(record['path'])} in {os.path.dirname(record['path'])}"
    else:
        line = f"setting {record['key']} in {record['path']}"
    return line if record.get("aside") else f"{line} {HISTORY_NOT_HELD}"


def _put_aside(new: set[tuple], look: dict, hold_id: str, note: Note) -> list[dict]:
    """Each new item out of action, with what is needed to undo it exactly."""
    records: list[dict] = []
    for item in sorted(item for item in new if item[0] == "hook"):
        path = item[1]
        aside = os.path.join(os.path.dirname(os.path.dirname(path)), _HELD, hold_id, os.path.basename(path))
        record = {"kind": "hook", "path": path, "aside": None}
        try:
            os.makedirs(os.path.dirname(aside), exist_ok=True)
            os.rename(path, aside)
            record["aside"] = aside
        except OSError as error:
            note(FAILED_TO_HOLD, error)
        records.append(record)
    groups: dict[tuple[str, str], list] = {}
    for item in sorted((item for item in new if item[0] == "setting"), key=repr):
        groups.setdefault((item[1], item[2]), []).append(item[3])
    for (path, key), values in groups.items():
        record = {"kind": "setting", "path": path, "key": key, "values": values, "aside": None}
        try:
            if any(value is None for value in values):
                # A setting with no value cannot be named by its value: all of the key goes, and
                # what was there before is written back.
                before_values = [value for k, value in look["settings"].get(path, []) if k == key and value not in values]
                _changed(_git("config", "--file", path, "--unset-all", key))
                for value in before_values:
                    _changed(_git("config", "--file", path, "--add", key, "true" if value is None else value))
            else:
                for value in values:
                    _changed(_git("config", "--file", path, "--fixed-value", "--unset-all", key, value))
            record["aside"] = True
        except Exception as error:
            note(FAILED_TO_HOLD, error)
        records.append(record)
    return records


def _changed(done: subprocess.CompletedProcess) -> None:
    if done.returncode != 0:
        raise ValueError("A setting in a folder's hidden history could not be changed.")


# ── the Owner's answer ───────────────────────────────────────────────────────

_NOT_HELD = "That is not something Joyfillia put out of action, or it was already answered."


def answer(books, request_id: object, choice: object) -> dict:
    """The Owner's answer to a card: "keep" puts back what was held and remembers it, so it is never
    held again; "remove" deletes it. Only the places Joyfillia itself recorded are touched."""
    if choice not in ("keep", "remove"):
        raise ValueError("Answer with keep or remove.")
    if isinstance(request_id, bool) or not isinstance(request_id, int):
        raise LookupError(_NOT_HELD)
    kept = books.setting(f"{_HOLD}{request_id}")
    request = next((found for found in books.requests(waiting=True, limit=1000) if found.id == request_id), None)
    if not kept or request is None or not request.call_id.endswith(HOLD_MARK):
        raise LookupError(_NOT_HELD)
    items = [item for item in json.loads(kept).get("items", []) if item.get("aside")]
    for item in items:
        _check(item)
    if choice == "keep":
        for item in items:
            if item["kind"] == "hook" and os.path.lexists(item["path"]):
                raise ValueError(
                    f"Something else is now called {os.path.basename(item['path'])} in that folder's hooks. "
                    "Nothing was changed: move it away first, then keep this one."
                )
        remembered: dict[int, set[tuple]] = {}
        for item in items:
            remembered.setdefault(item["workspace"], set()).update(_keep(item))
        for workspace_id, kept_items in remembered.items():
            memory = _memory(books, workspace_id) or {"files": {}, "settings": {}}
            _remember(books, workspace_id, {"files": memory["files"], "settings": memory["settings"]}, kept_too=kept_items)
    else:
        for item in items:
            if item["kind"] == "hook":
                os.remove(item["aside"])
                _tidy(item["aside"])
    books.close_request(request.call_id, "approved" if choice == "keep" else "declined", session_id=request.session_id or None)
    books.set_setting(f"{_HOLD}{request_id}", None)
    return {"answered": choice}


def _check(item: dict) -> None:
    """A held hook is only ever moved between a `hooks` folder and Joyfillia's own held folder."""
    if item["kind"] != "hook":
        return
    aside, path = os.path.normpath(item["aside"]), os.path.normpath(item["path"])
    held_folder = os.path.dirname(os.path.dirname(aside))
    if (
        os.path.basename(held_folder) != _HELD or os.path.basename(os.path.dirname(path)) != "hooks"
        or os.path.dirname(held_folder) != os.path.dirname(os.path.dirname(path))
        or not os.path.lexists(aside)
    ):
        raise LookupError(_NOT_HELD)


def _keep(item: dict) -> set[tuple]:
    """Put one item back. Returns how it is known, so it is never held again."""
    if item["kind"] == "hook":
        os.rename(item["aside"], item["path"])
        _tidy(item["aside"])
        return {("hook", item["path"], _hash(item["path"]))}
    known = set()
    for value in item["values"]:
        _changed(_git("config", "--file", item["path"], "--add", item["key"], "true" if value is None else value))
        known |= {("setting", item["path"], item["key"], value), ("setting", item["path"], item["key"], "true")}
    return known


def _tidy(aside: str) -> None:
    """Take away Joyfillia's held folder for one card once it is empty."""
    for folder in (os.path.dirname(aside), os.path.dirname(os.path.dirname(aside))):
        try:
            os.rmdir(folder)
        except OSError:
            return
