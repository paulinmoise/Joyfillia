"""The guard's rule `untold` (brief 343, condition 1b; brief 350, point 4): a terminal line that writes where all of the
path is made when it runs (`bash_reaches.untold_writes`) asks, on the card of a command Joyfillia cannot read. And
`where`, where the work of a call runs, for the rules that read a folder. What a line reaches is `bash_reaches`'; a
program the line makes and then runs is `bash_made`'s; what a program's own words make it run, `program_words`'.
"""

from __future__ import annotations

import os
from collections.abc import Callable

from . import actions, bash_reaches, handed
from . import folder as folder_rules
from .actions import Ask, Call
from .shown import visible


def where(call: Call) -> tuple[str | None, Callable[[str], str], list[tuple[str, str]] | None]:
    """Where the work of a call runs, how its file tools read a path, and every Workspace (None: cannot be read)."""
    task_id = str(call.hook.get("task_id") or "")
    try:
        base = folder_rules.hermes_base(task_id)
        resolve = folder_rules.hermes_resolve(task_id)
    except Exception:
        # The engine's file tools cannot say where the work runs: read with no folder, so every matching name asks and
        # the Owner sees the card (fails closed); the guard's other readers of the folder do the same, unnoted.
        base, resolve = None, os.path.normpath
    try:
        workspaces = [(one.name, one.folder) for one in call.books.store.workspaces()] if call.books else None
    except Exception:
        workspaces = None  # cannot be read: every matching name asks
    return base, resolve, workspaces


UNTOLD_EXPLAINED = ("Joyfillia cannot tell where this path leads: all of it is made when the command runs, from what a "
                    "program prints. Approve only if you expected it.")


def untold(call: Call) -> Ask | None:
    """The guard's rule: nothing can tell where such a write lands, inside a Workspace or outside one, so it asks on
    the card of a command Joyfillia cannot read (brief 350: the hold's card said the made path "is outside that
    folder", which is not true; `folder._outside_now` leaves such a place to this rule). Where the work stands cannot
    be told, the hold judges it (`folder.outside`); Joyfillia's own places are refused wherever the work stands
    (`own_places`)."""
    if call.tool != "terminal" or not isinstance(call.args.get("command"), str):
        return None
    base, _resolve, workspaces = where(call)
    if workspaces is None or base is None:
        return None
    command = call.args["command"]
    found = bash_reaches.untold_writes(command, handed.working_folder(dict(call.args), base))
    if not found:
        return None
    shown = visible(found[0])
    return Ask(kind="install", headline=actions.CANNOT_READ, to=shown, body=f"{shown}\n{UNTOLD_EXPLAINED}",
               command=command)
