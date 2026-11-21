"""The wall around a team's worker (ledger, 21 November 2026; review 018).

Reading a worker's commands (`folder`) is the first hold on it, never the whole: a program the worker
writes and runs, or a git command the reader does not know, can change the Workspace's folder or
another worker's copy. So before and after each tool call of a worker, Joyfillia notes:

- the Workspace folder's own state, leaving out `.worktrees/`: what `git status` says of each file,
  with its size and time, its `HEAD`, and its branch tips but the worker's own;
- each other copy's state, the same way, or that it is gone.

When any of these changed during the call, one card on Approvals says "A worker changed something
outside its own copy", with what and where, answered like the history check's cards. Nothing is
undone by itself: it could be the Owner's own work, done meanwhile. Never stops the worker: a look
that fails is noted.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from uuid import uuid4

from . import history as _history
from .books import HOLD_KEY
from .outside import Send, detail, summary

HEADLINE = "A worker changed something outside its own copy"
UNDONE = "Nothing was undone. Look at it in the folder; either answer only closes this card."
NOBODY_ASKED = "Found after work nobody was watching. Nobody was asked at the time."
COPIES = ".worktrees"
BRANCH = "joyfillia/"
MOST_NAMED = 20
"""The most places named on one card."""

_BEFORE: dict[str, dict] = {}
"""The state before each call still running, by its call: a worker's calls run in its own program."""


def _git(where: str, *args: str) -> str:
    done = _history._run(where, *args, check=False)
    return done.stdout.decode("utf-8", errors="replace") if done.returncode == 0 else ""


def _files(where: str, *, leave_out: str = "") -> dict[str, list]:
    """Each file `git status` names, with its size and time, so a change to a changed file shows."""
    found: dict[str, list] = {}
    for entry in _git(where, "status", "--porcelain=v1", "-z", "--untracked-files=all").split("\0"):
        if len(entry) < 4:
            continue
        path = entry[3:]
        if leave_out and (path == leave_out or path.startswith(leave_out + "/")):
            continue
        try:
            held = os.stat(os.path.join(where, path))
            found[path] = [entry[:2], held.st_size, held.st_mtime_ns]
        except OSError:
            found[path] = [entry[:2], None, None]
    return found


def _place(where: str, *, leave_out: str = "") -> dict:
    if not os.path.isdir(where):
        return {"gone": True}
    return {"files": _files(where, leave_out=leave_out), "head": _git(where, "rev-parse", "HEAD").strip()}


def state(folder: str, own: str) -> dict:
    """The folder's own state and each other copy's, leaving out the worker's own copy `own`."""
    folder, own = os.path.realpath(folder), os.path.realpath(own)
    own_branch = BRANCH + os.path.basename(own)
    tips = {}
    for line in _git(folder, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads").splitlines():
        name, _, tip = line.partition(" ")
        if name and name != f"refs/heads/{own_branch}":
            tips[name] = tip
    others = {}
    for line in _git(folder, "worktree", "list", "--porcelain").splitlines():
        if not line.startswith("worktree "):
            continue
        where = os.path.realpath(line[len("worktree "):].strip())
        if os.path.normcase(where) not in (os.path.normcase(folder), os.path.normcase(own)):
            others[where] = _place(where)
    return {"folder": folder, "own": own, "here": _place(folder, leave_out=COPIES), "tips": tips, "copies": others}


def _changed_places(where: str, before: dict, now: dict) -> list[str]:
    if before.get("gone") != now.get("gone"):
        return [f"{where}: removed" if now.get("gone") else f"{where}: made"]
    if now.get("gone"):
        return []
    found = []
    if before.get("head") != now.get("head"):
        found.append(f"{where}: its history moved to another save")
    old, new = before.get("files", {}), now.get("files", {})
    for path in sorted(set(old) | set(new)):
        if old.get(path) != new.get(path):
            found.append(os.path.join(where, path))
    return found


def differences(before: dict, now: dict) -> list[str]:
    """What changed outside the worker's own copy between two states, as lines naming what and where."""
    found = _changed_places(before["folder"], before["here"], now["here"])
    for name in sorted(set(before["tips"]) | set(now["tips"])):
        if before["tips"].get(name) != now["tips"].get(name):
            what = "removed" if name not in now["tips"] else "made" if name not in before["tips"] else "moved"
            found.append(f"branch {name.removeprefix('refs/heads/')}: {what}")
    for where in sorted(set(before["copies"]) | set(now["copies"])):
        found += _changed_places(where, before["copies"].get(where, {"gone": True}), now["copies"].get(where, {"gone": True}))
    return found


def watching(key: str) -> bool:
    """Whether a call's state before it was noted."""
    return key in _BEFORE


def before_call(key: str, folder: str, own: str) -> None:
    _BEFORE[key] = state(folder, own)


def after_call(books, key: str, *, agent: str, tool: str, unwatched: bool, redact: Callable[[str], str]) -> int | None:
    """After a worker's call: one card when anything outside its copy changed. The card's number, or None."""
    before = _BEFORE.pop(key, None)
    if before is None:
        return None
    found = differences(before, state(before["folder"], before["own"]))
    if not found:
        return None
    lines = [HEADLINE + ":", *found[:MOST_NAMED]]
    if len(found) > MOST_NAMED:
        lines.append(f"and {len(found) - MOST_NAMED} more")
    lines.append(UNDONE)
    if unwatched:
        lines.append(NOBODY_ASKED)
    send = Send(kind="folder", to=before["folder"], subject="", body="\n".join(lines), command="", headline=HEADLINE)
    request = books.open_request(
        call_id=f"{uuid4().hex}:wall", agent=agent, session_id="", tool=tool or "tool",
        kind=send.kind, summary=summary(send, redact), detail=detail(send, redact),
    )
    # Answered like a history card (`history_watch.answer`), with nothing put aside: an answer only closes it.
    books.set_setting(f"{HOLD_KEY}{request.id}", json.dumps({"items": []}))
    return request.id

