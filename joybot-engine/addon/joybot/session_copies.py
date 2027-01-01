"""A Session on its own copy of the Workspace's folder (brief 040; stage 3, design item 5).

The Owner chooses "On a copy" under a new Session's message box: its Agent then works in a copy of
the folder from its first message, and the folder is not touched until "Merge into the folder".
"Throw it away", with the Owner's yes, ends it the other way.

The copy is a team worker's copy (`history_copies`): made, merged, clashed, kept and thrown away by
the same functions, held by the same hold and watched by the same wall. This module is a second
caller of them, as `teams` is the first. What is a Session's own is here:

- its copy's name, `session-<8 hex>`, made here and never by the app;
- merging, keeping the folder's version and throwing away are refused while its Agent has a call
  running in the copy (the wall's own record of running calls);
- only a Session's copy is reached here: a team worker's copy goes through the team's doors, which
  check that its Task has ended.

Which Session a copy belongs to is stored, in one row written once: the Session the chip started
there, at its first turn (review 077). A sub-agent is held through the Session that started it, and a
conversation that goes on under a new id through its first id (brief 360). The copy itself is read from
git each time.
"""

from __future__ import annotations

import os
import re
import secrets
import sys
import types
from collections.abc import Callable, Iterator
from typing import Any

from . import history as _history
from . import history_copies as _copies
from . import teams, worker_wall

PREFIX = "session-"
_NAME = re.compile(r"session-[0-9a-f]{8}")
SAVED_FIRST = "Before a Session on a copy"
"""The line of the save made first when the folder has unsaved changes: the copy starts from them."""
MERGING = "This copy is being merged into the folder now. Wait until it is done."
"""A second "Merge into the folder" while one goes on: it starts nothing."""
NOT_THIS_SESSIONS = "That copy is not this Session's."
MERGED = "Work of a Session on a copy"
"""The line of the save of the copy's unsaved work before a merge, when the app gives none."""
NOT_A_SESSIONS = "That is not a Session's copy. A team's copies are merged or thrown away from the team."
NOT_NOBODYS = {
    "session": "This copy belongs to a Session. Throw it away from that Session, or from its row in Save and share.",
    "worker": "This copy belongs to a worker. Throw it away from its team, or from its row in Save and share.",
}
WHOSE_UNKNOWN = "Joyfillia cannot tell whose this copy is, so nothing was thrown away. Try again in a moment."
STILL_WORKING = "The Agent is still working on this copy. Wait until it has finished, then try again."


def is_session_copy(name: object) -> bool:
    """Whether a copy's name is one this module made for a Session."""
    return isinstance(name, str) and bool(_NAME.fullmatch(name))


def _session_name(name: object) -> str:
    if not is_session_copy(name):
        raise ValueError(NOT_A_SESSIONS)
    return name  # type: ignore[return-value]


def _path(folder: str, name: str) -> str:
    return os.path.join(folder, _copies.COPIES, name)


def _not_while_working(books: Any, folder: str, name: str) -> None:
    if worker_wall.running(books, _path(folder, name)):
        raise ValueError(STILL_WORKING)


# ── which copy a Session is held to ──────────────────────────────────────────

_OWNER = "session_copy_of:"
"""Store setting: the Session a copy is bound to, by the copy's place. One row is the whole binding,
written once and never taken over (review 077, finding 3)."""
_CHILD = "session_copy_child:"
"""Store setting: the Session a sub-agent was started by, by the sub-agent's Session (finding 2)."""
_MOST_DEPTH = 8
"""How far up a chain of sub-agents a binding is looked for."""

# A sub-agent runs in the same program as its parent, and the add-on is loaded more than once in one
# program: who started whom is also kept here, for the whole program, before the store is written, so
# a store that will not take it does not leave the child unheld.
_SHARED = sys.modules.setdefault("joyfillia_session_children", types.ModuleType("joyfillia_session_children"))
if not hasattr(_SHARED, "parents"):
    _SHARED.parents = {}
_parents: dict[str, str] = _SHARED.parents


_NAMED_LIKE_ONE = re.compile(r"[\\/]\.worktrees[\\/]session-[0-9a-f]{8}(?:[\\/]|$)", re.IGNORECASE)


def named_like_one(base: object) -> bool:
    """Whether a place is named like a Session's copy, or inside one, from its path alone. Wider than
    `own_copy` on purpose: it is asked only when the store cannot say, and then it holds."""
    return isinstance(base, str) and bool(_NAMED_LIKE_ONE.search(base.rstrip(" .")))


def _key(copy: str) -> str:
    return os.path.normcase(os.path.realpath(copy))


def _bound(books: Any, session_id: str) -> str | None:
    """The copy this very Session is bound to, or None. Raised when the store cannot be read."""
    rows = books.store.read(
        "SELECT key FROM settings WHERE substr(key, 1, ?) = ? AND value = ? LIMIT 1",
        (len(_OWNER), _OWNER, session_id),
    )
    return os.path.realpath(rows[0][0][len(_OWNER):]) if rows else None


def _claim(books: Any, copy: str, session_id: str) -> bool:
    """Bind the copy to this Session in one write, unless another Session has it already."""
    key = f"{_OWNER}{_key(copy)}"
    books.store.write(lambda db: db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, session_id)))
    return books.setting(key) == session_id


def bind_child(books: Any, child_id: str, parent_id: str) -> None:
    """A sub-agent started by `parent_id` is held as its parent is. The engine names the parent at each
    of the child's turns (`pre_llm_call`'s `parent_session_id`, set when `delegate_tool` builds the
    child). Kept in this program first, then in the store; a store that will not take it is raised."""
    if not child_id or not parent_id or child_id == parent_id:
        return
    known = _parents.get(child_id) == parent_id
    _parents[child_id] = parent_id
    if books is not None and not known:
        books.set_setting(f"{_CHILD}{child_id}", parent_id)


def _parent(books: Any, session_id: str) -> str | None:
    return _parents.get(session_id) or books.setting(f"{_CHILD}{session_id}")


# ── a conversation that goes on under a new id (brief 360) ───────────────────
# `attach.py` pins the setting that keeps a compressed conversation under its id. Should the id change all the same, the
# new one is held as the old one. A row of its own, not a sub-agent's (`bind_child`): that one is looked up `_MOST_DEPTH`
# steps and no further, is not written again after a store that would not take it, and is taken over by a later word.

_GOES_ON = "session_goes_on:"
"""Store setting: the first id of a compressed conversation, by an id it went on under. Written once, never taken over."""

# Kept for the whole program before the store is written, as `_parents` is.
if not hasattr(_SHARED, "firsts"):
    _SHARED.firsts = {}
_firsts: dict[str, str] = _SHARED.firsts


def goes_on(books: Any, old_id: str, new_id: str) -> None:
    """The engine compressed `old_id` and goes on under `new_id`: held as the old one, and it started where that one
    did. Nothing for a Session already known: it is a conversation of its own. `books` None, or a store that cannot be
    read or written (raised): kept in this program, and written at the next turn (`keep_start`). Nothing for a switch
    back to an earlier id of the same conversation: that would point it back at itself (review 373)."""
    if not old_id or not new_id or new_id in _firsts or new_id in _line(None, old_id):
        return
    try:
        if books is not None and (
            books.setting(f"{_STARTED}{new_id}") is not None or _bound(books, new_id) or _parent(books, new_id)
        ):
            return
        line = _line(books, old_id)
    except Exception:
        _firsts[new_id] = old_id
        raise
    if new_id in line:
        return
    _firsts[new_id] = line[-1]
    if books is not None:
        _keep_first(books, new_id)
        carry_start(books, old_id, new_id)


def _line(books: Any, session_id: str, kept: dict[str, str] = _firsts) -> list[str]:
    """The ids of one conversation, from this one back to its first, each once: only this one, when it never went on
    under another. The one walk over them, so it ends even where a switch the store could not check leads back."""
    found: list[str] = []
    asked = session_id
    while asked and asked not in found:
        found.append(asked)
        asked = kept.get(asked) or (books.setting(f"{_GOES_ON}{asked}") if books is not None else None) or ""
    return found


def _keep_first(books: Any, session_id: str) -> None:
    """The store's rows of what this program keeps of that conversation, each written once, the oldest switch first.
    One that leads back to its own id by the rows already there is forgotten instead: no row closes a round."""
    line = _line(books, session_id)
    for one, before in [(one, before) for one, before in list(_firsts.items()) if one in line]:
        if books.setting(f"{_GOES_ON}{one}") is not None:
            continue
        if one in _line(books, before, {}):
            _firsts.pop(one, None)
        else:
            _write_once(books, f"{_GOES_ON}{one}", before)


def _above(books: Any, session_id: str) -> Iterator[str]:
    """The ids whose binding or start holds for this one, the nearest first: its own, its conversation's earlier ones,
    then the same of the Session that started it, and so on up."""
    asked, seen = session_id, set()
    for _ in range(_MOST_DEPTH):
        if not asked or asked in seen:
            return
        line = _line(books, asked)
        seen.update(line)
        yield from line
        asked = next((parent for one in line if (parent := _parent(books, one))), "")


# ── which Workspace a Session started in (brief 251) ─────────────────────────

_STARTED = "session_started_in:"
"""Store setting: the id of the Workspace whose folder a Session's first turn stood in, by the Session, or `NOWHERE`.
Written once and never taken over: not by a later `cd`, nor by a later turn the engine also calls first (an edited or
regenerated first message empties the history under the same Session: review 255, finding 1). Carried to the id a
compressed conversation goes on under."""
NOWHERE = "0"
"""Kept for a Session that started in no Workspace, in a Task, where nobody watches, where its folder could not be
told, and for every Session whose first turn this add-on did not see (one opened before brief 251, a branch): it never
counts as started in one, whatever later turns do. No Workspace has id 0 (`store.py`: ids count up from 1)."""

# What this program saw of a Session's first turn, before any store is opened, as `_parents` is: the whole path of the
# folder it stood in, or "" for none. A first turn the books held, or whose row was not written, still leaves this
# program's answer, and the next turn writes it (`keep_start`). Shared by every copy of the add-on in the program.
if not hasattr(_SHARED, "starts"):
    _SHARED.starts = {}
_starts: dict[str, str] = _SHARED.starts


def note_first_turn(session_id: str, place: str) -> None:
    """At a Session's first turn, before the books are opened: the folder it stands in, "" where it starts in none.
    The first one this program sees wins."""
    if session_id:
        _starts.setdefault(session_id, place)


def keep_start(books: Any, session_id: str, *, parent: str = "") -> None:
    """At every turn: a Session with no row gets one, from what this program saw of its first turn, else `NOWHERE`
    (review 258: no Session is left with no row, so no later first turn can choose its start). Nothing for a
    sub-agent (`parent`, or one known to the store), which is held as the Session that started it (`started_in`).
    Raised when the store cannot be read or written; the next turn tries again."""
    if not session_id or parent or _parent(books, session_id):
        return
    if len(_line(books, session_id)) > 1:
        _keep_first(books, session_id)
        if len(_line(books, session_id)) > 1:
            return  # it goes by the conversation's first id
    if books.setting(f"{_STARTED}{session_id}") is not None:
        return
    _write_start(books, session_id, _program_start(books, session_id) or NOWHERE)


def carry_start(books: Any, old_id: str, new_id: str) -> None:
    """A compressed conversation goes on under `new_id`: it started where `old_id` started."""
    if not old_id or not new_id or old_id == new_id:
        return
    kept = _kept_start(books, old_id)
    if kept:
        _write_start(books, new_id, kept)


def _write_start(books: Any, session_id: str, value: str) -> None:
    """The store's row, written once: a row already there is never replaced."""
    _write_once(books, f"{_STARTED}{session_id}", value)


def _write_once(books: Any, key: str, value: str) -> None:
    books.store.counted(lambda db: db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value)))


def _program_start(books: Any, session_id: str) -> str | None:
    """What this program saw of the Session's first turn, as a Workspace's id or `NOWHERE`; None when it saw none, and
    for a Session known as a Helper or as a conversation's later id."""
    from . import folder as _folder

    place = _starts.get(session_id)
    if place is None or _parent(books, session_id) or len(_line(books, session_id)) > 1:
        return None  # a Helper goes by its parent, whatever its own first turn said (review 260, finding 2)
    if not place:
        return NOWHERE
    held = [(str(one.id), _folder._real(one.folder)) for one in books.store.workspaces() if one.folder]
    found = _folder.workspace_of(place, held)
    return found[0] if found is not None else NOWHERE


def _kept_start(books: Any, session_id: str) -> str | None:
    """The store's row; else what this program saw (a row not written yet)."""
    return books.setting(f"{_STARTED}{session_id}") or _program_start(books, session_id)


def started_in(books: Any, session_id: str) -> int | None:
    """The id of the Workspace this Session started in, or the one the Session that started it did; None when it
    started in none (`NOWHERE`) or was never seen starting. Raised when the store cannot be read."""
    for one in _above(books, session_id):
        kept = _kept_start(books, one)
        if kept:
            number = int(kept) if kept.isascii() and kept.isdigit() else 0
            return number if number > 0 else None
    return None


def own_copy(base: str, workspaces: list[tuple[str, str]]) -> str | None:
    """The Session copy that work running in `base` is in: named as one by its path
    (`folder.session_copy`), and listed by git as a copy of that very Workspace folder, whose own
    history is still the folder's. None for any other place, and when git cannot tell."""
    from . import folder as _folder

    copy = _folder.session_copy(base, workspaces)
    if copy is None:
        return None
    name = os.path.basename(copy)
    main = os.path.dirname(os.path.dirname(copy))
    try:
        with _history.one_call():
            listed = _copies._copy(_copies._main_folder(main), name)
    except (LookupError, ValueError, OSError):
        return None
    return copy if _copies._same(listed["path"], copy) else None


def held_copy(
    books: Any, session_id: str, base: str | None, workspaces: list[tuple[str, str]], *, may_bind: bool = False,
) -> str | None:
    """The copy this Session is held to, or None; raised when the store cannot be read, and the caller
    then holds the call (review 077, finding 1).

    A Session is bound only at its first turn (`may_bind`), when it starts in a copy made for a Session
    that no Session is bound to: the Session the chip started there. It stays bound: the engine's folder
    for a Session follows its Agent's `cd`. A Session that moves into a copy later never takes it. A
    sub-agent is held to the copy its parent, or its parent's parent, is bound to; a compressed
    conversation's new id to its first id's, and it binds none of its own."""
    if not session_id:
        return None
    for one in _above(books, session_id):
        kept = _bound(books, one)
        if kept:
            return kept
    if not may_bind or _parent(books, session_id) or len(_line(books, session_id)) > 1:
        return None
    copy = own_copy(base or "", workspaces)
    if copy is None or not _claim(books, copy, session_id):
        return None
    return copy


def bound_copy(books: Any, session_ids: list[str], workspaces: list[tuple[int, str]]) -> dict | None:
    """The copy the first of these Sessions that is bound is held to, with its Workspace: what the
    strip above a Session's box shows, wherever the Session works now (review 077, finding 4)."""
    for session_id in session_ids:
        copy = held_copy(books, session_id, None, [])
        if copy is None:
            continue
        main = os.path.dirname(os.path.dirname(copy))
        found = next((ident for ident, folder in workspaces if folder and _copies._same(folder, main)), None)
        if found is not None:
            return {"name": os.path.basename(copy), "path": copy, "workspace_id": found}
    return None


def note(copy: str) -> str:
    """What a Session on a copy is told at each turn."""
    return (
        f"JoyBot: you work on a copy of the Workspace's folder, at {copy}. The folder itself is not yours: "
        "a change there waits for the Owner. Do not run git: the Owner merges your work into the folder."
    )


def make(folder: str, *, books: Any, look: Callable[[], None], taken_in: Callable[[list[str]], None]) -> dict:
    """A copy of the folder for a new Session. A folder with no history is given one first
    (`history_started`); unsaved changes are saved first with `SAVED_FIRST`. The history check looks
    before anything is made, and then takes in only what the copy made."""
    started = _history.ensure_history(folder)
    look()
    for _ in range(5):
        name = PREFIX + secrets.token_hex(4)
        if not os.path.lexists(_path(folder, name)):
            break
    else:  # pragma: no cover - 4 billion names
        raise ValueError(_history._TRY_AGAIN)
    made = _copies.make_copy(folder, name, SAVED_FIRST)
    taken_in([os.path.join(folder, ".git", "worktrees", name), _path(folder, name)])
    return {**made, "history_started": bool(started)}


def may_merge(folder: str, name: object, *, books: Any) -> str:
    """The name of a Session's copy that may be merged now, asked before the merge is started: refused for any other
    copy, and while its Agent works."""
    name = _session_name(name)
    _not_while_working(books, folder, name)
    return name


def merge(folder: str, name: object, line: object = None, *, books: Any) -> dict:
    """"Merge into the folder": as a team's merge of one copy (`history_copies.merge_copy`), refused
    while the Agent works. A clash changes nothing in the folder and comes back with both versions."""
    return _copies.merge_copy(folder, may_merge(folder, name, books=books), MERGED if line is None else line)


def keep_folders(folder: str, name: object, paths: object, *, books: Any) -> dict:
    """After a clash, "Keep the folder's version": written into the copy only, as for a team."""
    name = _session_name(name)
    _not_while_working(books, folder, name)
    return _copies.keep_folders_version(folder, name, paths)


def drop_unused(folder: str, name: object, *, books: Any) -> dict:
    """The Owner went back to "In the folder" before the new Session's first message: its copy is
    removed only when there is nothing in it to lose (no save of its own, no change, no file its
    history leaves out) and no Session is bound to it. Anything else is kept, and `dropped` is False."""
    name = _session_name(name)
    if books.setting(f"{_OWNER}{_key(_path(folder, name))}") or worker_wall.running(books, _path(folder, name)):
        return {"dropped": False}
    with _history.one_call():
        whole = _copies._main_folder(folder)
        with _copies.one_at_a_time(whole):
            one = _copies._copy(whole, name)
            if _copies._text(_copies._run(whole, "rev-list", "--count", f"HEAD..{one['branch']}")).strip() != "0":
                return {"dropped": False}
            return {"dropped": _copies._remove(whole, one)}


def throw_away(folder: str, name: object, yes: object, *, books: Any) -> dict:
    """"Throw it away": the copy and its work are removed, only with the Owner's yes (`yes` True
    itself) and never while the Agent works."""
    name = _session_name(name)
    if yes is not True:
        raise ValueError("Throwing this copy away loses its work. It needs the Owner's yes.")
    _not_while_working(books, folder, name)
    return _copies.throw_away(folder, name, True)


# ── whose a copy is, and the ones that are nobody's (brief 365) ──────────────


def whose(books: Any, workspace_id: int, folder: str, names: list[str]) -> dict[str, dict]:
    """Whose each of these copies is, by its name: the Session bound to it, or the worker its Mission gave it to
    (`teams.whose`). One that is not in the answer is nobody's: no Session ever started in it, or its team is not in
    these books. Whether a bound Session still exists only the engine knows. Raised when the store cannot be read."""
    found = teams.whose(books.store, workspace_id, names)
    for name in names:
        session_id = books.setting(f"{_OWNER}{_key(_path(folder, name))}") if is_session_copy(name) else None
        if session_id:
            found[name] = {"kind": "session", "session_id": session_id}
    return found


def throw_away_nobodys(folder: str, name: object, yes: object, *, workspace_id: int, books: Any) -> dict:
    """"Throw it away" for a copy that is nobody's: refused for one that is somebody's (it goes through its own door,
    which knows whether its Session or worker is at work), while a call runs in it, and when neither can be told."""
    if yes is True and isinstance(name, str):
        try:
            owner = whose(books, workspace_id, folder, [name]).get(name)
            working = worker_wall.running(books, _path(folder, name))
        except Exception:  # whatever the store raised: what cannot be told is not thrown away
            raise ValueError(WHOSE_UNKNOWN) from None
        if owner is not None:
            raise ValueError(NOT_NOBODYS[owner["kind"]])
        if working:
            raise ValueError(STILL_WORKING)
    return _copies.throw_away(folder, name, yes)
