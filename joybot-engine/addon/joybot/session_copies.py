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

Which Session is on a copy is not stored: the Session's own folder says it, as the Session's
Workspace is read today. The copy itself is read from git each time.
"""

from __future__ import annotations

import os
import re
import secrets
from collections.abc import Callable
from typing import Any

from . import history as _history
from . import history_copies as _copies
from . import worker_wall

PREFIX = "session-"
_NAME = re.compile(r"session-[0-9a-f]{8}")
SAVED_FIRST = "Before a Session on a copy"
"""The line of the save made first when the folder has unsaved changes: the copy starts from them."""
MERGED = "Work of a Session on a copy"
"""The line of the save of the copy's unsaved work before a merge, when the app gives none."""
NOT_A_SESSIONS = "That is not a Session's copy. A team's copies are merged or thrown away from the team."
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

_BOUND = "session_copy:"
"""Store setting: the copy a Session is bound to, by the Session's id."""
_OWNER = "session_copy_of:"
"""Store setting: the Session a copy is bound to, by the copy's place."""


def _key(copy: str) -> str:
    return os.path.normcase(os.path.realpath(copy))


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
        listed = _copies._copy(_copies._main_folder(main), name)
    except (LookupError, ValueError, OSError):
        return None
    return copy if _copies._same(listed["path"], copy) else None


def held_copy(books: Any, session_id: str, base: str | None, workspaces: list[tuple[str, str]]) -> str | None:
    """The copy this Session is held to, or None. A Session is bound to its copy the first time it is
    seen working in one that no other Session is bound to, and stays bound: the engine's folder for a
    Session follows its Agent's `cd`, so where its work seems to run cannot be trusted after that."""
    if not session_id:
        return None
    kept = books.setting(f"{_BOUND}{session_id}")
    if kept:
        return kept
    copy = own_copy(base or "", workspaces)
    if copy is None:
        return None
    owner = books.setting(f"{_OWNER}{_key(copy)}")
    if owner and owner != session_id:
        return None
    books.set_setting(f"{_OWNER}{_key(copy)}", session_id)
    books.set_setting(f"{_BOUND}{session_id}", copy)
    return copy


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


def merge(folder: str, name: object, line: object = None, *, books: Any) -> dict:
    """"Merge into the folder": as a team's merge of one copy (`history_copies.merge_copy`), refused
    while the Agent works. A clash changes nothing in the folder and comes back with both versions."""
    name = _session_name(name)
    _not_while_working(books, folder, name)
    return _copies.merge_copy(folder, name, MERGED if line is None else line)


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
