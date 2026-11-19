"""The hold on a Workspace's folder: work that is done in a Workspace changes files in its folder only.

It is a rule JoyBot applies to the file tools it knows (`write_file` and `patch`), not a wall:
a command the Agent runs in the terminal, or a program it starts, is not seen here. The page that
explains the limit to the Owner says so.

Work is "in a Workspace" when the folder it runs in is that Workspace's folder or inside it. Work
anywhere else (an Agent's standing conversation in the Owner's home folder, a Task) is not held.

The rule itself is pure. Where a path leads, and which folder the work runs in, are asked of
Hermes's own file tools, so that a path is read here exactly as the tool will read it.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable
from typing import Any

WRITERS = ("write_file", "patch")
"""The tools that change a file and name it."""

# The two ways a patch names the files it changes, as Hermes's patch tool reads them.
_ONE_FILE = re.compile(r"^\*\*\*\s*(?:Update|Add|Delete)\s+File:\s*(.+)$", re.MULTILINE)
_MOVED_FILE = re.compile(r"^\*\*\*\s*Move\s+File:\s*(.+?)\s*->\s*(.+)$", re.MULTILINE)


def named_paths(tool_name: Any, args: Any) -> list[str]:
    """Every file a call would change, as the call names them. [] for a call that changes none."""
    if tool_name not in WRITERS or not isinstance(args, dict):
        return []
    paths: list[str] = []
    if isinstance(args.get("path"), str) and args["path"].strip():
        paths.append(args["path"].strip())
    if tool_name == "patch" and isinstance(args.get("patch"), str):
        text = args["patch"]
        paths += [found.strip() for found in _ONE_FILE.findall(text)]
        for old, new in _MOVED_FILE.findall(text):
            paths += [old.strip(), new.strip()]
    return [path for path in paths if path]


def _spelled(path: str) -> str:
    """One spelling to compare with, the way the computer compares paths."""
    return os.path.normcase(os.path.normpath(path))


def inside(path: str, folder: str) -> bool:
    """Whether `path` is the folder or anywhere in it. Both are whole paths."""
    inner, outer = _spelled(path), _spelled(folder)
    if inner == outer:
        return True
    return inner.startswith(outer.rstrip("\\/") + os.sep)


def workspace_of(base: str, workspaces: Iterable[tuple[str, str]]) -> tuple[str, str] | None:
    """The (name, folder) of the Workspace the folder `base` belongs to: the closest one that holds it."""
    holding = [(name, folder) for name, folder in workspaces if folder and inside(base, folder)]
    return max(holding, key=lambda found: len(_spelled(found[1])), default=None)


def refusal_text(name: str, folder: str, path: str) -> str:
    return (
        f'JoyBot: this work is in the Workspace "{name}", whose folder is {folder}. '
        f"{path} is outside that folder, so it is not changed from here. "
        "Tell the Owner what you wanted to change and where; do not try another way to change it."
    )


def refusal(
    tool_name: Any,
    args: Any,
    *,
    base: str | None,
    resolve: Callable[[str], str],
    workspaces: Iterable[tuple[str, str]],
) -> str | None:
    """What to tell the Agent when the call would change a file outside its Workspace's folder.

    None when the call changes no file, when the work is in no Workspace, or when every file it
    names is inside the folder. `base` is the folder the work runs in; `resolve` turns a path as
    the call names it into the whole path the tool would use.
    """
    paths = named_paths(tool_name, args)
    if not paths or not base:
        return None
    found = workspace_of(base, workspaces)
    if found is None:
        return None
    name, folder = found
    for path in paths:
        whole = resolve(path)
        if not inside(whole, folder):
            return refusal_text(name, folder, whole)
    return None


def hermes_base(task_id: str) -> str | None:
    """The folder this work runs in, as Hermes's file tools know it. None when they do not."""
    from tools.file_tools_paths import _authoritative_workspace_root

    return _authoritative_workspace_root(task_id or "default")


def hermes_resolve(task_id: str) -> Callable[[str], str]:
    """A path as Hermes's file tools would read it for this work: relative ones from its folder,
    with `..` and links followed."""
    from tools.file_tools_paths import _resolve_path_for_task

    def resolve(path: str) -> str:
        whole = _resolve_path_for_task(path, task_id or "default")
        try:
            return str(whole.resolve())
        except Exception:
            return str(whole)

    return resolve
