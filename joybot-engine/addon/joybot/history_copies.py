"""A copy of a Workspace's folder for one worker, and merging it back into the folder.

A copy is made the engine's way: inside the folder, under `.worktrees/<name>`, with a branch of its
own (`joyfillia/<name>`), so the hold on the Workspace's folder keeps covering it. It is locked, so a
plain removal by anyone refuses it and the engine's own tidy-up leaves it alone, and `.worktrees/` is named in the folder's own list of what git
leaves out (`.git/info/exclude`, never the Owner's `.gitignore`), so a copy is not a change of the
folder and a save never takes it in.

What is a copy, and what it holds, is read from git each time, never kept in memory: a copy with
unmerged work survives the add-on being loaded again and the app being closed. Only the Owner's own
"Throw this away", with his yes, removes a copy whose work is not merged. A copy is unregistered
only after its folder is gone.

A merge is worked out without touching the folder (`merge-tree`), with no attributes read, so a
setting in the folder cannot make git settle a clash by itself. On a clash nothing in the folder
was written: its files, its list of staged files and `git status` are as they were, and the two
versions of each clashing file are given back to be shown. A clean merge is written to the folder
only when no file is in the way, none is open in another program and no path leads through a link
out of the folder; if writing still fails part-way, the folder is put back as it was.

What a copy holds that no save keeps is `history`'s answer (`look`, `at_stake`), never decided here: it is asked before
a copy is removed, and a copy that holds any of it stays, with the sentence that says why (brief 384).

Every git call goes through `history._run`, with its careful settings, and every call that touches
a copy first refuses a copy whose own settings could start a program. One call at a time changes a
folder: the copy calls here and the Owner's Save, Undo all and Bring back (`one_at_a_time`).
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import threading
import types
from collections.abc import Callable, Collection, Iterator
from contextlib import contextmanager, suppress
from dataclasses import replace
from pathlib import Path

from . import copies_archive as _archive
from . import copies_size as _size
from . import copies_found as _found
from . import history as _history
from . import merge_writes as _writes
from . import system
from .copies_found import _NAME, BRANCH, COPIES, _admin, _copies_folder, _listed, _same
from .history import _changes, _has_a_save, _identity, _kept, _refuse_unsafe_settings, _run, _text
from .history_holds import Held
from .shown import visible

MOST_TEXT = 300_000
"""The most bytes of one version of a clashing file given back to be read."""
MOST_CLASHES = 200
"""The most clashing files given back for one merge."""
_BAD_NAME = "A copy's name is up to 40 small letters, digits and dashes, and starts with a letter or a digit."
_RESERVED = re.compile(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])")
_RESERVED_NAME = (
    "Windows keeps that name for its own use (con, prn, aux, nul, com1 to com9, lpt1 to lpt9), "
    "so a folder cannot be called that. Choose another name for the copy."
)
_EXCLUDED = "/.worktrees/"
_TRY_AGAIN = _history._TRY_AGAIN

# The add-on is loaded more than once in one process, under different package names (the Owner's
# doors, the Agents' side). The folders being changed are kept in one place for the whole process,
# so every copy of this file sees the same ones.
_SHARED = sys.modules.setdefault("joyfillia_folders_being_changed", types.ModuleType("joyfillia_folders_being_changed"))
if not hasattr(_SHARED, "busy"):
    _SHARED.busy, _SHARED.guard = set(), threading.Lock()
_busy: set[str] = _SHARED.busy
_busy_guard: threading.Lock = _SHARED.guard
_BUSY = "Joyfillia is already changing this folder. Try again when that is done."


@contextmanager
def one_at_a_time(folder: str) -> Iterator[None]:
    """Hold the folder for one call that changes it. Refused in words while another call holds it."""
    key = os.path.normcase(os.path.realpath(folder))
    with _busy_guard:
        if key in _busy:
            raise ValueError(_BUSY)
        _busy.add(key)
    try:
        yield
    finally:
        with _busy_guard:
            _busy.discard(key)


def _name(name: object) -> str:
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError(_BAD_NAME)
    if _RESERVED.fullmatch(name):
        raise ValueError(_RESERVED_NAME)
    return name


def _main_folder(folder: object) -> str:
    """The folder, with its history, and the main checkout of that history (not a copy)."""
    whole = _history._folder(folder)
    try:
        kept = _kept(whole)
    except ValueError as refused:
        if str(refused) == _history._LEADS_ELSEWHERE and _a_copy(whole):
            raise ValueError(_ITSELF_A_COPY) from None
        raise
    if not kept:
        raise ValueError("This folder has no history yet. Give it one first.")
    common = _text(_run(whole, "rev-parse", "--path-format=absolute", "--git-common-dir")).strip()
    own = os.path.join(whole, ".git")
    if not os.path.isdir(own) or os.path.islink(own) or not _same(common, own):
        raise ValueError(_ITSELF_A_COPY)
    return whole


_ITSELF_A_COPY = "This folder is itself a copy of another folder. Make copies from the folder it came from."


def _a_copy(folder: str) -> bool:
    """Whether a folder whose `.git` leads elsewhere is a copy: its own place differs from the history it shares
    (a `.git` leading straight to another history has the two the same). Read only, for the words."""
    done = _run(folder, "rev-parse", "--path-format=absolute", "--git-common-dir", "--absolute-git-dir",
                check=False, checking=True)
    common, own = ([line.strip() for line in _text(done).splitlines()] + ["", ""])[:2]
    return done.returncode == 0 and bool(common) and bool(own) and not _same(common, own)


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


def _copy(folder: str, name: str) -> dict:
    """One copy, refused in words when there is none of that name, when its history is not the
    folder's, or when its own settings could start a program."""
    for one in _listed(folder):
        if one["name"] == name:
            admin = _admin(folder, one["path"])
            if admin is None:
                raise ValueError("This copy no longer belongs to the folder's history. Joyfillia will not use it.")
            _refuse_unsafe_settings(one["path"])
            _archive.lock_again(admin)
            return {**one, "admin": admin}
    raise LookupError("There is no copy of that name.")


def _described(folder: str, one: dict, *, wholly: bool = False) -> dict:
    """A copy as listed. One that no longer belongs to the folder's history is listed as not usable,
    and nothing is run inside it. `wholly`: also whether it holds files its history leaves out, which folders in it have a
    history of their own, and when it was made. What could not be looked into is None, not known: never "nothing".
    `not_merged`, only for one that left its branch: why a merge would refuse it (`copies_found.why_not_merged`)."""
    told = {"name": one["name"], "path": one["path"], "unmerged": _found.not_in_folder(folder, one), "unsaved": None,
            "usable": False, **({"left_its_branch": True} if one["left"] else {}),
            **({"left_out": None, "own_history": None, "made_at": None} if wholly else {})}
    admin = _admin(folder, one["path"])
    if admin is None:
        return told
    _refuse_unsafe_settings(one["path"])
    _archive.lock_again(admin)
    told.update(usable=True, **({"made_at": _size.made_at(admin)} if wholly else {}))
    try:
        changed, held = _history.look(one["path"], wholly=wholly)
        why = _found.why_not_merged(folder, one, admin)
    except (ValueError, OSError):
        return told
    told.update(unsaved=bool(changed or held.marked), **({"not_merged": why} if why else {}))
    if wholly:
        told.update(left_out=bool(held.ignored or held.unread or held.instead), own_history=[visible(name) for name in held.own])
    return told


@_history.one_call()
def copies(folder: object, *, sizes_within: float | None = None) -> dict:
    """What is known of Joyfillia's copies of the folder, for the team, the strip and the list alike: each with its name,
    where it is, `left_its_branch` only when it did (and `not_merged`, should a merge refuse it for that), how many of its saves are not yet merged, whether it has unsaved changes and files its history leaves
    out, when it was made and its size, for which it may wait `sizes_within` seconds (none is counted without it).
    `archived`, only when there are any: what the engine put away with work that is not in the folder (`copies_archive`)."""
    whole = _history._folder(folder)
    if not _kept(whole) or not _has_a_save(whole):
        return {"copies": []}
    whole = _main_folder(whole)
    found = [_described(whole, one, wholly=True) for one in _listed(whole)]
    archived = _archive.listed(whole, _name, BRANCH)
    sizes = {} if sizes_within is None else _size.sizes([one["path"] for one in found], sizes_within)
    found = [{**one, "size": sizes.get(one["path"])} for one in found]
    return {"copies": found, **({"archived": archived} if archived else {})}


@_history.one_call()
def standing(folder: object, names: Collection[str]) -> list[str]:
    """Where those of these copies stand that git lists as the folder's own and that still belong to its history. Read
    only: for who asks whether a folder among the copies is one (`library_trust`), not for work in it
    (`copies_found.name_each_other` says why the two are not checked alike)."""
    whole = _main_folder(folder)
    return [one["path"] for one in _listed(whole) if one["name"] in names and _found.name_each_other(whole, one["name"])]


@_history.one_call()
def make_copy(folder: object, name: object, line: object = None) -> dict:
    """A copy of the folder for one worker, at its last save. Refused while the folder has unsaved
    changes, unless `line` is given: then they are saved first, with that line."""
    name = _name(name)
    whole = _main_folder(folder)
    if not _has_a_save(whole):
        raise ValueError("This folder has no save yet. Save it once, then make a copy.")
    with one_at_a_time(whole):
        place = _copies_folder(whole)
        if os.path.lexists(place / name) or any(one["name"] == name for one in _listed(whole)):
            raise ValueError("There is already a copy of that name.")
        if _run(whole, "rev-parse", "--verify", "-q", f"refs/heads/{BRANCH}{name}", check=False).returncode == 0:
            raise ValueError("There is already a copy of that name.")
        _leave_out_copies(whole)  # before any save, so no copy, the engine's included, is saved in
        if _changes(whole):
            if line is None:
                raise ValueError("This folder has unsaved changes. Save them first, then make a copy.")
            _history.save(whole, line)
        place.mkdir(exist_ok=True)
        _copies_folder(whole)
        _run(
            whole, "worktree", "add", "-q", "--lock", "--reason", _archive.LOCK,
            "-b", f"{BRANCH}{name}", "--", str(place / name), "HEAD", slow=True,
        )
        return _described(whole, _copy(whole, name))


@_history.one_call()
def bring_back_copy(folder: object, archive_id: object) -> dict:
    """Make again a copy the engine archived, at its own place and on its own branch: its saves, its unsaved changes and
    its new files, byte for byte. Nothing that stands there is overwritten, and the folder itself is not touched. When
    it fails part-way the half-made copy is removed; the archive stays."""
    whole = _main_folder(folder)
    with one_at_a_time(whole):
        found = _archive.find(whole, archive_id, _name, BRANCH)
        place, branch = _copies_folder(whole), f"{BRANCH}{found.name}"
        if os.path.lexists(place / found.name):
            raise ValueError("There is already a copy of that name. Merge it or throw it away first, then bring this one back.")
        tip = _text(_run(whole, "rev-parse", "--verify", "-q", f"refs/heads/{branch}", check=False)).strip()
        if tip not in ("", found.head):  # the engine leaves the branch when it cannot tell whether it is online
            raise ValueError("The folder's history has other work under this copy's name, so nothing was brought back.")
        _archive.check(whole, found)
        _leave_out_copies(whole)
        place.mkdir(exist_ok=True)
        where = str(place / found.name)
        at = ["--", where, branch] if tip else ["-b", branch, "--", where, found.head]
        try:
            _run(whole, "worktree", "add", "-q", "--no-checkout", "--lock", "--reason", _archive.LOCK, *at, slow=True)
            one = _copy(whole, found.name)
            _archive.unpack(one["path"], found, plainly=_no_rules(whole))
            _archive.brought_back(whole, found)
        except BaseException:
            admin = _found.place_of(whole, where)
            if admin is not None:  # made a moment ago, and only from the archive
                os.makedirs(where, exist_ok=True)  # `_remove` goes by the folder: git may have stopped before it was there
                _remove(whole, {"name": found.name, "path": where, "branch": f"refs/heads/{branch}", "admin": admin},
                        with_its_work=True)
            raise
        return _described(whole, one)


# ── merging ───────────────────────────────────────────────────────────────────

_EMPTY_TREE = _history._EMPTY_TREES
_OLDEST_GIT = (2, 42)
"""`merge-tree --write-tree` came in git 2.38 and `--attr-source` in 2.42."""
_no_attributes: str | None = None


def _empty_attributes_file() -> str:
    """An empty file of Joyfillia's own, given to git in place of any file of attributes."""
    global _no_attributes
    if _no_attributes is None or not os.path.isfile(_no_attributes) or os.path.getsize(_no_attributes):
        made, _no_attributes = tempfile.mkstemp(prefix="joyfillia-no-attributes-")
        os.close(made)
    return _no_attributes


def _new_enough(folder: str) -> None:
    found = re.search(r"(\d+)\.(\d+)", _text(_run(folder, "version")))
    if not found or (int(found.group(1)), int(found.group(2))) < _OLDEST_GIT:
        raise ValueError("The program that keeps a folder's history (git) is too old to merge safely. Update it, then try again.")


def _no_rules(folder: str) -> list[str]:
    """git's options for reading no file of attributes: not the folder's own, not the computer's."""
    _new_enough(folder)
    empty = _EMPTY_TREE.get(_text(_run(folder, "rev-parse", "--show-object-format")).strip())
    if empty is None:
        raise ValueError(_TRY_AGAIN)
    return [f"--attr-source={empty}", "-c", f"core.attributesFile={_empty_attributes_file()}"]


def _refuse_merge_rules(folder: str) -> None:
    """Refused in words when the folder's own `.git/info/attributes` names how files merge: git reads
    it even when every other source of attributes is turned off, and it could settle a clash by
    itself. The file is left as it is."""
    rules = Path(folder) / ".git" / "info" / "attributes"
    if not rules.is_file():
        return
    for line in rules.read_text(encoding="utf-8", errors="replace").splitlines():
        words = line.split()
        if words and not words[0].startswith("#") and any(word.lstrip("-!").split("=", 1)[0] == "merge" for word in words[1:]):
            raise ValueError(
                "This folder's history has a rule in .git/info/attributes that says how files merge. "
                "Joyfillia will not merge until it is removed."
            )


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
    """The clashing files from merge-tree's answer: for each, the folder's version and the copy's.
    A path git names only in its messages (a file against a folder) is given too, with neither
    version shown."""
    parts = listed.split("\0")
    stages: dict[str, dict[str, str]] = {}
    at = 1
    while at < len(parts) and parts[at]:
        about, tab, path = parts[at].partition("\t")
        fields = about.split(" ")
        if tab and len(fields) == 3:
            stages.setdefault(path, {})[fields[2]] = fields[1]
        at += 1
    at += 1
    while at < len(parts) and parts[at].isdigit():
        count = int(parts[at])
        for path in parts[at + 1:at + 1 + count]:
            stages.setdefault(path, {})
        at += count + 3  # the paths, then the kind of clash and its message
    found = []
    for path, held in list(stages.items())[:MOST_CLASHES]:
        if held:
            found.append({"path": path, "folder": _one_version(folder, held.get("2")), "copy": _one_version(folder, held.get("3"))})
        else:
            found.append({"path": path, "folder": {"is": "not shown", "text": None}, "copy": {"is": "not shown", "text": None}})
    return found


@_history.one_call()
def held(folder: object, name: object) -> Held | None:
    """What a copy still holds that no save keeps, with the whole walk, for who would remove it. None when there is no such
    copy. Nothing is changed."""
    return _still(folder, name, _history.at_stake)


@_history.one_call()
def still_holds(folder: object, name: object) -> Held | None:
    """Why a merged copy was kept (review 018), by the light look alone: for a screen that asks every few seconds. None when
    there is no such copy. What only the walk finds is not in it, so nothing is removed by this answer."""
    return _still(folder, name, _history.at_a_glance)


def _still(folder: object, name: object, look: Callable[[str], Held]) -> Held | None:
    name = _name(name)
    whole = _main_folder(folder)
    try:
        one = _copy(whole, name)
    except LookupError:
        return None
    return _at_stake(whole, one, look)


@_history.one_call()
def kept_files(folder: object, name: object) -> list[str] | None:
    """The names of what such a copy was kept for (`still_holds`), a folder with a `/` at its end. None when it is gone."""
    found = still_holds(folder, name)
    return None if found is None else found.names()[:_writes.MOST_NAMED]


@_history.one_call()
def changed_files(folder: object, name: object) -> list[str] | None:
    """The files a copy changed since it left the folder's branch, saved in it or not: what a worker's report names
    (brief 326). The copy is read only as `_copy` finds it, its history the folder's own (review 286); None when
    there is no such copy. Nothing is changed."""
    name = _name(name)
    whole = _main_folder(folder)
    try:
        one = _copy(whole, name)
    except LookupError:
        return None
    saved: list[str] = []
    if _found.begun_anew(whole, one):
        saved = _text(_run(whole, "ls-tree", "-r", "--name-only", "-z", one["head"])).split("\0") if one["head"] else []
    else:
        base = _text(_run(whole, "merge-base", "HEAD", one["head"])).strip()
        saved = _text(_run(whole, "diff", "--name-only", "-z", "--no-renames", base, one["head"], "--")).split("\0")
    return sorted({path for path in saved if path} | {change["path"] for change in _changes(one["path"])})


def _at_stake(folder: str, one: dict, look: Callable[[str], Held] | None = None) -> Held:
    """What a copy holds that the folder does not have and no save keeps, and how many of its saves are not in the
    folder, both as it is now. Its files first: a worker that saves in between then shows in the count. `look`:
    `history.at_stake`, unless only a screen asks."""
    held = (look or _history.at_stake)(one["path"])
    try:
        now = next(each for each in _listed(folder) if each["name"] == one["name"])
        return replace(held, saves=_found.not_in_folder(folder, now))
    except (StopIteration, ValueError, OSError):  # what cannot be told keeps the copy, in words (`untold`)
        return replace(held, untold=True)


def _leads(where: str) -> bytes | None:
    """What a copy's `.git` file says; None where it cannot be read."""
    with suppress(OSError):
        return Path(where, ".git").read_bytes()
    return None


def _stand_again(folder: str, one: dict, aside: str, leads: bytes | None, *, with_its_work: bool) -> None:
    """A copy whose removal stopped half-way is moved back from `aside` and is a copy again. `leads`: what its `.git` file
    said (`_leads`), written back first when it is gone: without it git, started there, finds the Workspace's own history
    and would write over the Workspace's files. What was deleted comes back as its last save has it: a file left missing
    would be a deletion, which a later merge takes into the Workspace. `with_its_work`: what still stands stays as it is."""
    if leads is not None:
        with suppress(OSError), open(Path(aside, ".git"), "xb") as opened:
            opened.write(leads)
    if not _writes._move(aside, one["path"]):
        return
    admin = _admin(folder, one["path"])
    if admin is not None and _same(admin, one["admin"]):
        back = ("checkout-index", "--all", "--quiet") if with_its_work else ("read-tree", "--reset", "-u", "HEAD")
        _run(one["path"], *back, slow=True, check=False)


def _remove(folder: str, one: dict, *, with_its_work: bool = False) -> Held | None:
    """Remove a copy, then its place in the history, then its branch: never unregistered before its
    folder is gone. The folder is first moved aside, which Windows refuses while a file in it is in
    use: then nothing is touched, and the copy stays listed and locked. None once the copy is gone; else what keeps it:
    what it holds that no save does, asked at this moment, or a program that uses its files."""
    where = one["path"]
    at_stake = None if with_its_work else _at_stake(folder, one)
    if at_stake:
        return at_stake
    leads = _leads(where)
    aside = os.path.join(os.path.dirname(where), f".{one['name']}.removing")
    if os.path.lexists(aside) or not _writes._move(where, aside, tries=1):
        return Held(in_use=True)
    try:
        system.remove_tree(aside)  # git keeps its saves read-only, which Windows deletes only when told to
    except OSError:
        _stand_again(folder, one, aside, leads, with_its_work=with_its_work)
        return Held(in_use=True)
    admin = Path(one["admin"])
    if _same(admin.parent, Path(folder) / ".git" / "worktrees"):
        shutil.rmtree(admin, ignore_errors=True)
    _run(folder, "branch", "-q", "-D" if with_its_work else "-d", one["branch"][len("refs/heads/"):], check=False)
    return None


def _merge_tree(whole: str, old: str, tip: str):
    """git's merge of the copy's tip into the folder's, worked out without touching either, with no
    attributes read and no remembered resolution used. Return code 1 is a clash."""
    _refuse_merge_rules(whole)
    return _run(
        whole, *_no_rules(whole), "-c", "rerere.enabled=false", "merge-tree", "--write-tree", "-z", old, tip,
        slow=True, check=False,
    )


@_history.one_call()
def merge_copy(folder: object, name: object, line: object = None) -> dict:
    """Merge one copy into the folder's current branch, then remove it. On a clash nothing in the
    folder is changed, the copy is kept, and the clashing files come back with both versions.
    Refused while the folder has unsaved changes; for a copy that left its branch and would bring in what was not made in
    it (`copies_found.why_not_merged`); while the copy has unsaved changes, unless `line` is given: then they are saved in
    the copy first, with that line."""
    name = _name(name)
    whole = _main_folder(folder)
    with one_at_a_time(whole):
        one = _copy(whole, name)
        unsaved = _changes(whole)
        if unsaved:
            raise ValueError(_writes._left_by_a_check(whole, unsaved) or "This folder has unsaved changes. Save or undo them first, then merge.")
        if _run(whole, "symbolic-ref", "-q", "HEAD", check=False).returncode != 0:
            raise ValueError("This folder is not on a branch, so there is nothing to merge into.")
        refused = _found.why_not_merged(whole, one, one["admin"])  # before anything is saved on the line it stands on
        if refused:
            raise ValueError(refused)
        if _history.look_at_all(one["path"]):
            if line is None:
                raise ValueError("This copy has unsaved changes. Save them first, then merge.")
            _history.save(one["path"], line, admin=one["admin"])
        old = _text(_run(whole, "rev-parse", "--verify", "HEAD^{commit}")).strip()
        tip = _text(_run(one["path"], "rev-parse", "--verify", "HEAD^{commit}")).strip()
        new = _run(whole, "merge-base", "--is-ancestor", tip, old, check=False).returncode != 0
        if new:
            done = _merge_tree(whole, old, tip)
            if done.returncode == 1:
                return {"merged": False, "removed": False, "clash": _clashes(whole, _text(done))}
            tree = _text(done).split("\0", 1)[0].strip()
            if done.returncode != 0 or not _history._AN_ID.fullmatch(tree):
                raise ValueError(_TRY_AGAIN)
            merged = _text(_run(
                whole, *_identity(whole), "commit-tree", tree, "-p", old, "-p", tip, "-m", f"Merged the copy {name}",
            )).strip()
            changing = _writes._what_changes(whole, old, merged)
            why = _writes._in_the_way(whole, changing)
            if why:
                raise ValueError(why)
            busy = _writes._in_use(whole, changing)
            if busy:
                raise ValueError(f"A file is open in another program: {visible(busy)}. Nothing was merged; close it, then merge again.")
            _writes._write(whole, old, merged, changing)
            if _run(whole, "update-ref", "-m", f"Merged the copy {name}", "HEAD", merged, old, check=False).returncode != 0:
                _writes._put_back(whole, old, merged, changing, [])
                raise ValueError("Something else changed this folder's history during the merge. Nothing was merged; try again.")
        kept = _remove(whole, one)
        if kept is None:
            return {"merged": True, "removed": True, "clash": []}
        came = "Merged." if new else "There was nothing new to merge."
        if kept.in_use:
            return {
                "merged": True, "removed": False, "clash": [],
                "note": f"{came} The copy could not be removed yet: something on this computer is using its files. "
                        "It is kept, still listed; merge it again later to remove it.",
            }
        then = ("Ask its Agent to take that work in again, then merge again; or throw the copy away." if kept.saves
                else "Move what you need into the folder, then throw the copy away.")
        return {
            "merged": True, "removed": False, "clash": [], "kept_files": kept.names(), "why": kept.why(),
            "note": f"{came} The copy is kept, because {kept.why()}. {then}",
        }


@_history.one_call()
def throw_away(folder: object, name: object, yes: object) -> dict:
    """Remove a copy and its branch, with its work, saved or not. Only with the Owner's explicit yes:
    `yes` must be True itself, not a word or a number."""
    name = _name(name)
    if yes is not True:
        raise ValueError("Throwing a copy away loses its work. It needs the Owner's yes.")
    whole = _main_folder(folder)
    with one_at_a_time(whole):
        one = _copy(whole, name)
        if _remove(whole, one, with_its_work=True) is not None:
            raise ValueError("The copy could not be removed: something on this computer is using its files. Close it, then try again.")
        return {"thrown_away": name}


# ── a clash: keeping the folder's version ────────────────────────────────────

_NOT_CLASHING = "Only the files the clash named are kept from the folder. Merge again to see the clash as it is now."


def _clash_paths(paths: object) -> list[str]:
    """The paths asked for, refused in words unless each is a plain path inside the folder."""
    if not isinstance(paths, list) or not paths or len(paths) > MOST_CLASHES:
        raise ValueError(_NOT_CLASHING)
    if not all(_writes._plain_path(path) for path in paths):
        raise ValueError(_NOT_CLASHING)
    return list(dict.fromkeys(paths))


@_history.one_call()
def keep_folders_version(folder: object, name: object, paths: object) -> dict:
    """After a clash, the folder's last-saved version of each clashing file is written into the copy,
    or removed there where the folder removed it, and the copy is saved: the next merge of that copy
    is clean on those files. Only files the clash names now, and only inside the copy: the folder is
    never touched. Refused while the copy has unsaved changes, and for a path through a link out."""
    name = _name(name)
    paths = _clash_paths(paths)
    whole = _main_folder(folder)
    with one_at_a_time(whole):
        one = _copy(whole, name)
        if _changes(one["path"]):
            raise ValueError("This copy has unsaved changes. Merge it again first, which saves them.")
        old = _text(_run(whole, "rev-parse", "--verify", "HEAD^{commit}")).strip()
        tip = _text(_run(one["path"], "rev-parse", "--verify", "HEAD^{commit}")).strip()
        done = _merge_tree(whole, old, tip)
        if done.returncode != 1:
            raise ValueError(_NOT_CLASHING)
        named = {clash["path"] for clash in _clashes(whole, _text(done))}
        if any(path not in named for path in paths):
            raise ValueError(_NOT_CLASHING)
        for path in paths:
            out = _history.leads_outside(one["path"], path)
            if out:
                raise ValueError(f"{visible(out)} leads outside the copy, so Joyfillia will not write there.")
        there = [path for path in paths if _run(whole, "cat-file", "-e", f"{old}:{path}", check=False).returncode == 0]
        gone = [path for path in paths if path not in there]
        if there:
            _run(one["path"], "checkout", old, "--", *there, slow=True)
        if gone:
            _run(one["path"], "rm", "-q", "-r", "--ignore-unmatch", "--", *gone, slow=True)
        line = (f"Kept the folder's version of {paths[0]}" if len(paths) == 1
                else f"Kept the folder's versions of {len(paths)} files")
        _history.save(one["path"], line[:_history.LONGEST_LINE], admin=one["admin"])
        return {"kept": paths}
