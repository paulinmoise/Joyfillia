"""A copy of a Workspace's folder for one worker, and merging it back into the folder.

A copy is made the engine's way: inside the folder, under `.worktrees/<name>`, with a branch of its
own (`joyfillia/<name>`), so the hold on the Workspace's folder keeps covering it. It is locked, so a
plain removal by anyone refuses it, and `.worktrees/` is named in the folder's own list of what git
leaves out (`.git/info/exclude`, never the Owner's `.gitignore`), so a copy is not a change of the
folder and a save never takes it in.

What is a copy, and what it holds, is read from git each time, never kept in memory: a copy with
unmerged work survives the add-on being loaded again and the app being closed. Only the Owner's own
"Throw this away", with his yes, removes a copy whose work is not merged.

A merge is worked out without touching the folder (`merge-tree`), with no attributes read, so a
setting in the folder cannot make git settle a clash by itself. On a clash nothing in the folder
was written: its files, its list of staged files and `git status` are as they were, and the two
versions of each clashing file are given back to be shown. A clean merge is written to the folder
only when no file is in the way, then the copy and its branch are removed.

Every git call goes through `history._run`, with its careful settings, and every call that touches
a copy first refuses a copy whose own settings could start a program.
"""

from __future__ import annotations

import os
import re
import threading
from pathlib import Path

from . import history as _history
from .history import _changes, _has_a_save, _identity, _kept, _refuse_unsafe_settings, _run, _text

COPIES = ".worktrees"
"""The hidden folder, inside a Workspace's folder, where the engine and Joyfillia keep copies."""
BRANCH = "joyfillia/"
"""Every copy's branch starts with this; only those copies are Joyfillia's."""
MOST_TEXT = 300_000
"""The most bytes of one version of a clashing file given back to be read."""
MOST_CLASHES = 200
"""The most clashing files given back for one merge."""
_LOCK_REASON = "Joyfillia: work not yet merged"
_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
_BAD_NAME = "A copy's name is up to 40 small letters, digits and dashes, and starts with a letter or a digit."
_EXCLUDED = "/.worktrees/"

_one_at_a_time = threading.Lock()
_BUSY = "Joyfillia is already changing this folder's copies. Try again when that is done."


def _same(one: object, other: object) -> bool:
    """Whether two paths are the same place. A path that is not there is not the same as any."""
    try:
        return bool(one) and bool(other) and os.path.samefile(one, other)
    except (OSError, ValueError):
        return False


def _name(name: object) -> str:
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError(_BAD_NAME)
    return name


def _main_folder(folder: object) -> str:
    """The folder, with its history and a save, and the main checkout of that history (not a copy)."""
    whole = _history._folder(folder)
    if not _kept(whole):
        raise ValueError("This folder has no history yet. Give it one first.")
    common = _text(_run(whole, "rev-parse", "--path-format=absolute", "--git-common-dir")).strip()
    own = os.path.join(whole, ".git")
    if not os.path.isdir(own) or os.path.islink(own) or not _same(common, own):
        raise ValueError("This folder is itself a copy of another folder. Make copies from the folder it came from.")
    return whole


def _copies_folder(folder: str) -> Path:
    """`<folder>/.worktrees`, refused when it leads outside the folder."""
    place = Path(folder) / COPIES
    if os.path.lexists(place) and (os.path.islink(place) or place.resolve() != place or not place.is_dir()):
        raise ValueError("The folder where copies are kept leads outside this Workspace's folder. Joyfillia will not use it.")
    return place


def _leave_out_copies(folder: str) -> None:
    """Name `.worktrees/` in the folder's own list of what git leaves out, once."""
    info = Path(folder) / ".git" / "info"
    exclude = info / "exclude"
    kept = exclude.read_text(encoding="utf-8", errors="replace") if exclude.is_file() else ""
    if _EXCLUDED in kept.splitlines():
        return
    info.mkdir(exist_ok=True)
    with open(exclude, "a", encoding="utf-8", newline="\n") as written:
        written.write(("" if not kept or kept.endswith("\n") else "\n") + _EXCLUDED + "\n")


def _listed(folder: str) -> list[dict]:
    """Joyfillia's copies of the folder, as git lists them: only those at `<folder>/.worktrees/<name>`
    on the branch `joyfillia/<name>`. Whether a copy's own history is still the folder's is `_belongs`."""
    place = _copies_folder(folder)
    found = []
    for record in _text(_run(folder, "worktree", "list", "--porcelain", "-z")).split("\0\0"):
        fields = dict(
            (line.split(" ", 1) + [""])[:2] for line in record.split("\0") if line
        )
        path, branch = fields.get("worktree", ""), fields.get("branch", "")
        if not branch.startswith("refs/heads/" + BRANCH):
            continue
        name = branch[len("refs/heads/" + BRANCH):]
        if not _NAME.fullmatch(name) or not path:
            continue
        where = place / name
        if not os.path.isdir(where) or not _same(path, where) or Path(path).resolve() != where:
            continue
        found.append({"name": name, "path": str(where), "branch": branch})
    return found


def _belongs(folder: str, where: str) -> bool:
    """Whether the copy's history is still the folder's. Its `.git` file is read first, as text, and
    git is run inside the copy only when that file points into the folder's own history."""
    pointer = Path(where) / ".git"
    try:
        if os.path.islink(pointer) or not pointer.is_file():
            return False
        said = pointer.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return False
    if not said.startswith("gitdir:"):
        return False
    admin = Path(where, said[len("gitdir:"):].strip()).resolve()
    copies_of = Path(folder) / ".git" / "worktrees"
    if not copies_of.is_dir() or not admin.is_dir() or not _same(admin.parent, copies_of):
        return False
    top = _text(_run(where, "rev-parse", "--show-toplevel", check=False)).strip()
    common = _text(_run(where, "rev-parse", "--path-format=absolute", "--git-common-dir", check=False)).strip()
    return _same(top, where) and _same(common, Path(folder) / ".git")


def _copy(folder: str, name: str) -> dict:
    """One copy, refused in words when there is none of that name, when its history is not the
    folder's, or when its own settings could start a program."""
    for one in _listed(folder):
        if one["name"] == name:
            if not _belongs(folder, one["path"]):
                raise ValueError("This copy no longer belongs to the folder's history. Joyfillia will not use it.")
            _refuse_unsafe_settings(one["path"])
            return one
    raise LookupError("There is no copy of that name.")


def _described(folder: str, one: dict) -> dict:
    """A copy as listed. One that no longer belongs to the folder's history is listed as not usable,
    and nothing is run inside it."""
    unmerged = int(_text(_run(folder, "rev-list", "--count", f"HEAD..{one['branch']}")).strip() or 0)
    if not _belongs(folder, one["path"]):
        return {"name": one["name"], "path": one["path"], "unmerged": unmerged, "unsaved": None, "usable": False}
    _refuse_unsafe_settings(one["path"])
    return {
        "name": one["name"], "path": one["path"], "unmerged": unmerged,
        "unsaved": bool(_changes(one["path"])), "usable": True,
    }


def copies(folder: object) -> dict:
    """Joyfillia's copies of the folder: each with its name, where it is, how many of its saves are not
    yet merged, and whether it has unsaved changes."""
    whole = _history._folder(folder)
    if not _kept(whole) or not _has_a_save(whole):
        return {"copies": []}
    whole = _main_folder(whole)
    return {"copies": [_described(whole, one) for one in _listed(whole)]}


def make_copy(folder: object, name: object, line: object = None) -> dict:
    """A copy of the folder for one worker, at its last save. Refused while the folder has unsaved
    changes, unless `line` is given: then they are saved first, with that line."""
    name = _name(name)
    whole = _main_folder(folder)
    if not _has_a_save(whole):
        raise ValueError("This folder has no save yet. Save it once, then make a copy.")
    if not _one_at_a_time.acquire(blocking=False):
        raise ValueError(_BUSY)
    try:
        place = _copies_folder(whole)
        if os.path.lexists(place / name) or any(one["name"] == name for one in _listed(whole)):
            raise ValueError("There is already a copy of that name.")
        if _run(whole, "rev-parse", "--verify", "-q", f"refs/heads/{BRANCH}{name}", check=False).returncode == 0:
            raise ValueError("There is already a copy of that name.")
        if _changes(whole):
            if line is None:
                raise ValueError("This folder has unsaved changes. Save them first, then make a copy.")
            _history.save(whole, line)
        _leave_out_copies(whole)
        place.mkdir(exist_ok=True)
        _copies_folder(whole)
        _run(
            whole, "worktree", "add", "-q", "--lock", "--reason", _LOCK_REASON,
            "-b", f"{BRANCH}{name}", "--", str(place / name), "HEAD", slow=True,
        )
        made = _copy(whole, name)
        return _described(whole, made)
    finally:
        _one_at_a_time.release()


_TRY_AGAIN = _history._TRY_AGAIN
_EMPTY_TREE = {"sha1": "4b825dc642cb6eb9a060e54bf8d69288fbee4904",
               "sha256": "6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321"}
_OLDEST_GIT = (2, 42)
"""`merge-tree --write-tree` came in git 2.38 and `--attr-source` in 2.42."""


def _new_enough(folder: str) -> None:
    found = re.search(r"(\d+)\.(\d+)", _text(_run(folder, "version")))
    if not found or (int(found.group(1)), int(found.group(2))) < _OLDEST_GIT:
        raise ValueError("The program that keeps a folder's history (git) is too old to merge safely. Update it, then try again.")


def _one_version(folder: str, blob: str | None) -> dict:
    """One side of a clashing file, to be read on screen."""
    if blob is None:
        return {"is": "removed", "text": None}
    if not _history._AN_ID.fullmatch(blob):
        raise ValueError(_TRY_AGAIN)
    if int(_text(_run(folder, "cat-file", "-s", blob)).strip() or 0) > MOST_TEXT:
        return {"is": "too large", "text": None}
    held = _run(folder, "cat-file", "blob", blob).stdout
    if b"\0" in held:
        return {"is": "not text", "text": None}
    try:
        return {"is": "text", "text": held.decode("utf-8")}
    except UnicodeDecodeError:
        return {"is": "not text", "text": None}


def _clashes(folder: str, listed: str) -> list[dict]:
    """The clashing files from merge-tree's list: for each, the folder's version and the copy's."""
    stages: dict[str, dict[str, str]] = {}
    for entry in listed.split("\0")[1:]:
        about, tab, path = entry.partition("\t")
        parts = about.split(" ")
        if not tab or len(parts) != 3:
            continue
        stages.setdefault(path, {})[parts[2]] = parts[1]
    return [
        {"path": path, "folder": _one_version(folder, held.get("2")), "copy": _one_version(folder, held.get("3"))}
        for path, held in list(stages.items())[:MOST_CLASHES]
    ]


def _free(where: str) -> bool:
    """Whether nothing on the computer holds the copy's files open. Windows refuses to move a folder
    whose files are in use; git, refused part-way, would leave the copy cut off from the history."""
    aside = where + ".moving"
    if os.path.lexists(aside):
        return False
    try:
        os.rename(where, aside)
    except OSError:
        return False
    try:
        os.rename(aside, where)
    except OSError:
        return False
    return True


def _remove(folder: str, one: dict, *, with_its_work: bool = False) -> bool:
    """Remove a copy, with its branch. Without `with_its_work`, git itself refuses a copy with unsaved
    changes and a branch not merged. Whether the copy is gone; one that is not stays locked."""
    if not _free(one["path"]):
        return False
    _run(folder, "worktree", "unlock", one["path"], check=False)
    force = ["--force"] if with_its_work else []
    if _run(folder, "worktree", "remove", *force, one["path"], slow=True, check=False).returncode != 0:
        if any(still["name"] == one["name"] for still in _listed(folder)):
            _run(folder, "worktree", "lock", "--reason", _LOCK_REASON, one["path"], check=False)
            return False
    _run(folder, "branch", "-q", "-D" if with_its_work else "-d", one["branch"][len("refs/heads/"):], check=False)
    return not os.path.lexists(one["path"])


def _in_the_way(folder: str, old: str, merged: str) -> bool:
    """Whether a file the folder's history does not keep (an ignored one, such as a file of keys)
    stands where the merge would put a file, or where it needs a folder. git would overwrite it
    without a word, so the merge is refused before anything is written."""
    listed = _text(_run(folder, "diff-tree", "-r", "-z", "--no-renames", "--name-status", old, merged)).split("\0")
    removed, added = set(), []
    for status, path in zip(listed[0::2], listed[1::2], strict=False):
        if status in ("D", "T"):
            removed.add(path)
        elif status == "A":
            added.append(path)
    for path in added:
        if os.path.lexists(os.path.join(folder, path)):
            return True
        parts = path.split("/")
        for depth in range(1, len(parts)):
            above = "/".join(parts[:depth])
            whole = os.path.join(folder, above)
            if os.path.lexists(whole) and (os.path.islink(whole) or not os.path.isdir(whole)) and above not in removed:
                return True
    return False


def merge_copy(folder: object, name: object, line: object = None) -> dict:
    """Merge one copy into the folder's current branch, then remove it. On a clash nothing in the
    folder is changed, the copy is kept, and the clashing files come back with both versions.
    Refused while the folder has unsaved changes; while the copy has some, unless `line` is given:
    then they are saved in the copy first, with that line."""
    name = _name(name)
    whole = _main_folder(folder)
    if not _one_at_a_time.acquire(blocking=False):
        raise ValueError(_BUSY)
    try:
        one = _copy(whole, name)
        if _changes(whole):
            raise ValueError("This folder has unsaved changes. Save or undo them first, then merge.")
        if _run(whole, "symbolic-ref", "-q", "HEAD", check=False).returncode != 0:
            raise ValueError("This folder is not on a branch, so there is nothing to merge into.")
        if _changes(one["path"]):
            if line is None:
                raise ValueError("This copy has unsaved changes. Save them first, then merge.")
            _history.save(one["path"], line)
        old = _text(_run(whole, "rev-parse", "--verify", "HEAD^{commit}")).strip()
        tip = _text(_run(whole, "rev-parse", "--verify", f"{one['branch']}^{{commit}}")).strip()
        if _run(whole, "merge-base", "--is-ancestor", tip, old, check=False).returncode != 0:
            _new_enough(whole)
            empty = _EMPTY_TREE.get(_text(_run(whole, "rev-parse", "--show-object-format")).strip())
            if empty is None:
                raise ValueError(_TRY_AGAIN)
            done = _run(
                whole, f"--attr-source={empty}", "-c", "rerere.enabled=false",
                "merge-tree", "--write-tree", "-z", "--no-messages", old, tip, slow=True, check=False,
            )
            if done.returncode == 1:
                return {"merged": False, "removed": False, "clash": _clashes(whole, _text(done))}
            tree = _text(done).split("\0", 1)[0].strip()
            if done.returncode != 0 or not _history._AN_ID.fullmatch(tree):
                raise ValueError(_TRY_AGAIN)
            merged = _text(_run(
                whole, *_identity(whole), "commit-tree", tree, "-p", old, "-p", tip, "-m", f"Merged the copy {name}",
            )).strip()
            if _in_the_way(whole, old, merged) or _run(
                whole, "read-tree", "-m", "-u", old, merged, slow=True, check=False,
            ).returncode != 0:
                raise ValueError(
                    "A file in the folder that its history does not keep is in the way of this merge. "
                    "Move it out of the folder, then merge again."
                )
            if _run(whole, "update-ref", "-m", f"Merged the copy {name}", "HEAD", merged, old, check=False).returncode != 0:
                _run(whole, "read-tree", "-m", "-u", merged, old, slow=True, check=False)
                raise ValueError("Something else changed this folder's history during the merge. Nothing was merged; try again.")
        if _remove(whole, one):
            return {"merged": True, "removed": True, "clash": []}
        return {
            "merged": True, "removed": False, "clash": [],
            "note": "Merged. The copy could not be removed yet: something on this computer is using its files. "
                    "It is kept; merge it again later to remove it.",
        }
    finally:
        _one_at_a_time.release()


def throw_away(folder: object, name: object, yes: object) -> dict:
    """Remove a copy and its branch, with its work, saved or not. Only with the Owner's explicit yes:
    `yes` must be True itself, not a word or a number."""
    name = _name(name)
    if yes is not True:
        raise ValueError("Throwing a copy away loses its work. It needs the Owner's yes.")
    whole = _main_folder(folder)
    if not _one_at_a_time.acquire(blocking=False):
        raise ValueError(_BUSY)
    try:
        one = _copy(whole, name)
        if not _remove(whole, one, with_its_work=True):
            raise ValueError("The copy could not be removed: something on this computer is using its files. Close it, then try again.")
        return {"thrown_away": name}
    finally:
        _one_at_a_time.release()
