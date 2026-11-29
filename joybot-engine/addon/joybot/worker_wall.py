"""The wall around a team's worker (ledger, 21 November 2026, two rulings; review 018 and its re-check).

Reading a worker's commands (`folder`) is the first hold on it, never the whole: a program the worker
writes and runs, or a git command the reader does not know, can change the Workspace's folder or
another worker's copy. So before and after each tool call of a worker, Joyfillia notes:

- the Workspace folder's own state, leaving out `.worktrees/`: what `git status` says of each file,
  with its size and time, its `HEAD`, and its branch tips but the worker's own;
- each other copy's state, the same way, or that it is gone.

It blames no one it cannot know. A change counts against a call only where nobody else was working
during it: the folder itself, and each other copy whose own worker had no call running in that time.
Which calls are running is kept in the store's settings, shared by every worker's program.

A team has at most one open card of the wall, on Approvals: "Something changed outside <worker>'s copy
while it worked", what and where, and that if it was the Owner or another Agent nothing needs doing.
Later changes join it. It is answered through the history check's door, and an answer only closes it.
Nothing is undone by itself. A look that takes too long is said on the card: the wall never switches
itself off in silence. It never stops the worker.

What it cannot see: a change and its undoing within one call, an ignored file (`.env`), tags, the
list of stashes, the reflog, and anything outside the folder and its copies.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Callable
from uuid import uuid4

from . import history as _history
from .books import HOLD_KEY
from .outside import Send, detail, summary

HEADLINE = "Something changed outside"
"""The words every card of the wall starts with."""
NOTHING_NEEDED = "If it was you or another Agent, nothing needs doing."
UNDONE = "Nothing was undone. Look at it in the folder; either answer only closes this card."
NOBODY_ASKED = "Found after work nobody was watching. Nobody was asked at the time."
COPIES = ".worktrees"
BRANCH = "joyfillia/"
MOST_NAMED = 20
"""The most places named for one call on a card."""
MOST_CALLS = 20
"""The most calls told of on one card."""
LOOK_MOST = 10.0
"""Seconds one look may take, all its git runs together."""
ENDING = 1.0
"""Seconds ending a git that took too long may take at each step, so a look stays within `LOOK_MOST`
and two of these: well inside the engine's 30 seconds for the check before a call (brief 016c)."""
STALE_S = 7200
"""A call seen to start and never seen to end stops counting as running after this long."""

_RUNNING = "wall_running:"
_ENDED = "wall_ended:"
_CARD = "wall_card:"
_WALL = "wall_request:"

_BEFORE: dict[str, dict] = {}
"""What was noted before each call still running in this program, by its call."""


class _TooSlow(Exception):
    pass


class _Failed(ValueError):
    """A git of a look ended with an error: the wall would be blind there (016c, send back 1)."""


def _git(where: str, deadline: float, *args: str) -> str:
    """git on one place of a look. Its settings are judged once a look, by the hidden save's rule (`hidden`): hooks,
    which its git switches off, refuse nothing, so a folder with Husky's keeps the wall. A place they refuse is one
    the wall cannot read (brief 279, S5)."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise _TooSlow
    try:
        done = _history._run(where, *args, check=False, timeout=left, ending=ENDING, hidden=True)
    except ValueError as refused:
        if str(refused) != _history._UNSAFE:
            raise
        raise _Failed(f"the settings of {where} could start a program") from None
    if done.returncode != 0:
        raise _Failed(f"git {args[_history._command(args)]} failed in {where}")
    return done.stdout.decode("utf-8", errors="replace")


def _files(where: str, deadline: float, *, leave_out: str = "") -> dict[str, list]:
    """Each file `git status` names, with its size and time, so a change to a changed file shows."""
    found: dict[str, list] = {}
    # `--no-optional-locks`: a look only reads, and never writes the index back while others work (brief 279, S5).
    for entry in _git(where, deadline, "--no-optional-locks", "status", "--porcelain=v1", "-z",
                      "--untracked-files=all").split("\0"):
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


def _place(where: str, deadline: float, *, leave_out: str = "") -> dict:
    if not os.path.isdir(where):
        return {"gone": True}
    return {"files": _files(where, deadline, leave_out=leave_out), "head": _git(where, deadline, "rev-parse", "HEAD").strip()}


@_history.one_call()
def state(folder: str, own: str, *, most: float | None = None) -> dict:
    """The folder's own state and each other copy's, leaving out the worker's own copy `own`. Raises
    when it takes longer than `most` seconds (`LOOK_MOST`)."""
    deadline = time.monotonic() + (LOOK_MOST if most is None else most)
    folder, own = os.path.realpath(folder), os.path.realpath(own)
    if not os.path.exists(os.path.join(folder, ".git")):
        # A team starts only where there is a history, so one that is gone was taken away: the wall is
        # blind there, and git might read another folder's history instead (016c, send back 2).
        raise _Failed(f"{folder} has no history of its own")
    own_branch = BRANCH + os.path.basename(own)
    tips = {}
    for line in _git(folder, deadline, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads").splitlines():
        name, _, tip = line.partition(" ")
        if name and name != f"refs/heads/{own_branch}":
            tips[name] = tip
    others = {}
    for line in _git(folder, deadline, "worktree", "list", "--porcelain").splitlines():
        if not line.startswith("worktree "):
            continue
        where = os.path.realpath(line[len("worktree "):].strip())
        if os.path.normcase(where) not in (os.path.normcase(folder), os.path.normcase(own)):
            others[where] = _place(where, deadline)
    return {"folder": folder, "own": own, "here": _place(folder, deadline, leave_out=COPIES), "tips": tips, "copies": others}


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


def differences(before: dict, now: dict, busy: frozenset[str] = frozenset()) -> list[str]:
    """What changed outside the worker's own copy between two states, as lines naming what and where.
    A copy in `busy` (spelled by `_copy_id`), whose own worker was working meanwhile, is left out."""
    skipped = {f"refs/heads/{BRANCH}{os.path.basename(where)}" for where in set(before["copies"]) | set(now["copies"])
               if _copy_id(where) in busy}
    found = _changed_places(before["folder"], before["here"], now["here"])
    for name in sorted(set(before["tips"]) | set(now["tips"])):
        if name not in skipped and before["tips"].get(name) != now["tips"].get(name):
            what = "removed" if name not in now["tips"] else "made" if name not in before["tips"] else "moved"
            found.append(f"branch {name.removeprefix('refs/heads/')}: {what}")
    for where in sorted(set(before["copies"]) | set(now["copies"])):
        if _copy_id(where) not in busy:
            found += _changed_places(where, before["copies"].get(where, {"gone": True}), now["copies"].get(where, {"gone": True}))
    return found


# ── which workers are working, shared by every worker's program ──────────────


def _copy_id(copy: str) -> str:
    return os.path.normcase(os.path.realpath(copy))


def _with_prefix(books, prefix: str) -> list[tuple[str, str]]:
    return [(str(key), str(value)) for key, value in books.store.read(
        "SELECT key, value FROM settings WHERE substr(key, 1, ?) = ?", (len(prefix), prefix))]


def _busy(books, copies: set[str], since: float) -> frozenset[str]:
    """The copies among `copies` whose own worker had a call running at any time since `since`."""
    now, found = time.time(), set()
    for copy in copies:
        ended = books.setting(f"{_ENDED}{copy}")
        if ended and float(ended) >= since:
            found.add(copy)
            continue
        if any(now - float(started) < STALE_S for _, started in _with_prefix(books, f"{_RUNNING}{copy}|")):
            found.add(copy)
    return frozenset(found)


def running(books, own: str) -> bool:
    """Whether a call is running in the copy `own` now: seen to start, not yet seen to end, and not
    older than `STALE_S`. A Session's copy is not merged or thrown away meanwhile (brief 040)."""
    now = time.time()
    return any(now - float(started) < STALE_S for _, started in _with_prefix(books, f"{_RUNNING}{_copy_id(own)}|"))


def watching(key: str) -> bool:
    """Whether a call's state before it was noted."""
    return key in _BEFORE


def before_call(books, key: str, folder: str, own: str) -> bool:
    """Before a worker's call: it is marked as running in its copy, and the state outside is noted.
    False when the look could not be made: the call must then be held (`held`)."""
    started = time.time()
    copy = _copy_id(own)
    books.set_setting(f"{_RUNNING}{copy}|{key}", repr(started))
    noted = {"folder": folder, "own": own, "copy": copy, "started": started}
    try:
        noted["state"] = state(folder, own)
    except (_TooSlow, ValueError, OSError):
        noted["state"] = None
    _BEFORE[key] = noted
    return noted["state"] is not None


def held(books, key: str, *, worker: str, agent: str, tool: str, unwatched: bool, redact: Callable[[str], str]) -> int | None:
    """A call the wall could not look before is held and never runs (brief 016c, threat note): the
    team's one card says so, and the call is no longer counted as running. The card's number, or None."""
    noted = _BEFORE.pop(key, None)
    if noted is None:
        return None
    try:
        told = f"The wall could not look before one of {worker}'s calls, so that call was held and did not run."
        return _tell(books, noted, worker=worker, agent=agent, tool=tool, unwatched=unwatched, redact=redact, told=told, found=[])
    finally:
        books.set_setting(f"{_RUNNING}{noted['copy']}|{key}", None)


def after_call(books, key: str, *, worker: str, agent: str, tool: str, unwatched: bool, redact: Callable[[str], str]) -> int | None:
    """After a worker's call: the team's one card is raised, or joined, when something changed outside
    its copy where nobody else was working, or when the wall could not watch the call. Its number, or None."""
    noted = _BEFORE.pop(key, None)
    if noted is None:
        return None
    now, failed = None, False
    if noted["state"] is not None:
        try:
            now = state(noted["folder"], noted["own"])
        except _Failed:
            failed = True
        except (_TooSlow, ValueError, OSError):
            now = None
    try:
        if now is None:
            why = "git could not read the folder or a copy" if failed else f"looking took longer than {LOOK_MOST:g} seconds"
            told = f"The wall could not watch one of {worker}'s calls: {why}."
            return _tell(books, noted, worker=worker, agent=agent, tool=tool, unwatched=unwatched, redact=redact, told=told, found=[])
        others = {_copy_id(where) for where in set(noted["state"]["copies"]) | set(now["copies"])}
        found = differences(noted["state"], now, _busy(books, others, noted["started"]))
        if not found:
            return None
        told = f"{HEADLINE} {worker}'s copy while it worked:"
        return _tell(books, noted, worker=worker, agent=agent, tool=tool, unwatched=unwatched, redact=redact, told=told, found=found)
    finally:
        books.set_setting(f"{_ENDED}{noted['copy']}", repr(time.time()))
        books.set_setting(f"{_RUNNING}{noted['copy']}|{key}", None)


def forget(books, key: str) -> None:
    """A call refused before it ran: it is no longer counted as running."""
    noted = _BEFORE.pop(key, None)
    if noted is not None:
        books.set_setting(f"{_RUNNING}{noted['copy']}|{key}", None)


# ── the team's one card ──────────────────────────────────────────────────────


def _team(own: str) -> str:
    """The team a copy belongs to: its Mission, by the copy's name (`teams.copy_name`). A Session's
    copy (brief 040) is a team of one: its card is its own."""
    name = os.path.basename(os.path.normpath(own))
    if re.fullmatch(r"session-[0-9a-f]{8}", name):
        return name
    found = re.match(r"mission-(\d+)-", name)
    return found.group(1) if found else os.path.normcase(os.path.realpath(os.path.dirname(os.path.dirname(own))))


def cards(books) -> set[int]:
    """The numbers of every card of the wall, waiting or answered."""
    return {int(key[len(_WALL):]) for key, _ in _with_prefix(books, _WALL) if key[len(_WALL):].isdigit()}


def _body(calls: list[dict], more: int, unwatched: bool) -> str:
    lines: list[str] = []
    for told in calls:
        lines.append(told["told"])
        lines += told["found"]
        if told.get("hidden"):
            lines.append(f"and {told['hidden']} more")
    if more:
        lines.append(f"And {more} more calls.")
    lines += [NOTHING_NEEDED, UNDONE]
    if unwatched:
        lines.append(NOBODY_ASKED)
    return "\n".join(lines)


def _tell(books, noted: dict, *, worker: str, agent: str, tool: str, unwatched: bool, redact, told: str, found: list[str]) -> int:
    team = _team(noted["own"])
    kept = books.setting(f"{_CARD}{team}")
    card = json.loads(kept) if kept else None
    call = {"worker": worker, "told": told, "found": found[:MOST_NAMED], "hidden": max(0, len(found) - MOST_NAMED)}
    if card is not None:
        # The card tells of its first calls; later ones are counted, so what is kept stays small.
        calls, more = card["calls"], card.get("more", 0)
        calls, more = ([*calls, call], more) if len(calls) < MOST_CALLS else (calls, more + 1)
        workers = {told["worker"] for told in calls}
        headline = f"{HEADLINE} {calls[0]['worker']}'s copy while it worked" if len(workers) == 1 else f"{HEADLINE} the workers' copies while they worked"
        send = Send(kind="folder", to=noted["folder"], subject="", body=_body(calls, more, unwatched), command="", headline=headline)
        if books.change_waiting_request(card["id"], summary=summary(send, redact), detail=detail(send, redact)):
            books.set_setting(f"{_CARD}{team}", json.dumps({"id": card["id"], "calls": calls, "more": more}))
            return card["id"]
    send = Send(kind="folder", to=noted["folder"], subject="", body=_body([call], 0, unwatched), command="",
                headline=f"{HEADLINE} {worker}'s copy while it worked")
    request = books.open_request(
        call_id=f"{uuid4().hex}:wall", agent=agent, session_id="", tool=tool or "tool",
        kind=send.kind, summary=summary(send, redact), detail=detail(send, redact),
    )
    # Answered like a history card (`history_watch.answer`), with nothing put aside: an answer only closes it.
    books.set_setting(f"{HOLD_KEY}{request.id}", json.dumps({"items": []}))
    books.set_setting(f"{_WALL}{request.id}", "1")
    books.set_setting(f"{_CARD}{team}", json.dumps({"id": request.id, "calls": [call]}))
    return request.id
