"""A copy of a Workspace's folder for one worker, and merging it back into the folder.

A copy is made the engine's way: inside the folder, under `.worktrees/<name>`, with a branch of its
own (`joyfillia/<name>`), so the hold on the Workspace's folder keeps covering it. It is locked, so a
plain removal by anyone refuses it, and `.worktrees/` is named in the folder's own list of what git
leaves out (`.git/info/exclude`, never the Owner's `.gitignore`), so a copy is not a change of the
folder and a save never takes it in.

What is a copy, and what it holds, is read from git each time, never kept in memory: a copy with
unmerged work survives the add-on being loaded again and the app being closed. Only the Owner's own
"Throw this away", with his yes, removes a copy whose work is not merged. A copy is unregistered
only after its folder is gone, and a copy with files its history leaves out is kept.

A merge is worked out without touching the folder (`merge-tree`), with no attributes read, so a
setting in the folder cannot make git settle a clash by itself. On a clash nothing in the folder
was written: its files, its list of staged files and `git status` are as they were, and the two
versions of each clashing file are given back to be shown. A clean merge is written to the folder
only when no file is in the way, none is open in another program and no path leads through a link
out of the folder; if writing still fails part-way, the folder is put back as it was.

Every git call goes through `history._run`, with its careful settings, and every call that touches
a copy first refuses a copy whose own settings could start a program. One call at a time changes a
folder: the copy calls here and the Owner's Save, Undo all and Bring back (`one_at_a_time`).
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import types
from collections.abc import Iterator
from contextlib import contextmanager, suppress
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
MOST_NAMED = 20
"""The most kept-out files named when a merged copy is kept for them."""
_LOCK_REASON = "Joyfillia: work not yet merged"
_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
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


def _same(one: object, other: object) -> bool:
    """Whether two paths are the same place. A path that is not there is not the same as any."""
    try:
        return bool(one) and bool(other) and os.path.samefile(one, other)
    except (OSError, ValueError):
        return False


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
    on the branch `joyfillia/<name>`. Whether a copy's own history is still the folder's is `_admin`."""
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


def _admin(folder: str, where: str) -> Path | None:
    """The copy's own place in the folder's history (`.git/worktrees/<id>`), or None when the copy no
    longer belongs to it. The copy's `.git` file is read first, as text: it must point at a place
    under the folder's `.git/worktrees` that points back at this very copy. git is run inside the
    copy only then."""
    pointer = Path(where) / ".git"
    try:
        if os.path.islink(pointer) or not pointer.is_file():
            return None
        said = pointer.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    if not said.startswith("gitdir:"):
        return None
    admin = Path(where, said[len("gitdir:"):].strip()).resolve()
    copies_of = Path(folder) / ".git" / "worktrees"
    if not copies_of.is_dir() or not admin.is_dir() or not _same(admin.parent, copies_of):
        return None
    try:
        back = (admin / "gitdir").read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    if not _same(back, pointer):
        return None
    top = _text(_run(where, "rev-parse", "--show-toplevel", check=False, checking=True)).strip()
    common = _text(_run(where, "rev-parse", "--path-format=absolute", "--git-common-dir", check=False,
                        checking=True)).strip()
    if not _same(top, where) or not _same(common, Path(folder) / ".git"):
        return None
    return admin


def _copy(folder: str, name: str) -> dict:
    """One copy, refused in words when there is none of that name, when its history is not the
    folder's, or when its own settings could start a program."""
    for one in _listed(folder):
        if one["name"] == name:
            admin = _admin(folder, one["path"])
            if admin is None:
                raise ValueError("This copy no longer belongs to the folder's history. Joyfillia will not use it.")
            _refuse_unsafe_settings(one["path"])
            return {**one, "admin": admin}
    raise LookupError("There is no copy of that name.")


def _described(folder: str, one: dict) -> dict:
    """A copy as listed. One that no longer belongs to the folder's history is listed as not usable,
    and nothing is run inside it."""
    unmerged = int(_text(_run(folder, "rev-list", "--count", f"HEAD..{one['branch']}")).strip() or 0)
    if _admin(folder, one["path"]) is None:
        return {"name": one["name"], "path": one["path"], "unmerged": unmerged, "unsaved": None, "usable": False}
    _refuse_unsafe_settings(one["path"])
    return {
        "name": one["name"], "path": one["path"], "unmerged": unmerged,
        "unsaved": bool(_changes(one["path"])), "usable": True,
    }


@_history.one_call()
def copies(folder: object) -> dict:
    """Joyfillia's copies of the folder: each with its name, where it is, how many of its saves are not
    yet merged, and whether it has unsaved changes."""
    whole = _history._folder(folder)
    if not _kept(whole) or not _has_a_save(whole):
        return {"copies": []}
    whole = _main_folder(whole)
    return {"copies": [_described(whole, one) for one in _listed(whole)]}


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
            whole, "worktree", "add", "-q", "--lock", "--reason", _LOCK_REASON,
            "-b", f"{BRANCH}{name}", "--", str(place / name), "HEAD", slow=True,
        )
        return _described(whole, _copy(whole, name))


# ── merging ───────────────────────────────────────────────────────────────────

_EMPTY_TREE = {"sha1": "4b825dc642cb6eb9a060e54bf8d69288fbee4904",
               "sha256": "6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321"}
_OLDEST_GIT = (2, 42)
"""`merge-tree --write-tree` came in git 2.38 and `--attr-source` in 2.42."""
_GITLINK = "160000"
_LINK = "120000"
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


def _plain_path(path: object) -> bool:
    """Whether a path git names is a plain path inside the folder: no `..`, `.` or empty part, not from the root or
    a drive, no `\\`, no `.git` part, and no line break (the merge hands paths to git one per line)."""
    parts = path.split("/") if isinstance(path, str) else []
    return bool(parts) and not (
        "\\" in path or ":" in path or "\n" in path or "\r" in path or path.startswith("/")
        or any(part in ("", ".", "..") or part.lower() == ".git" for part in parts)
    )


def _what_changes(folder: str, old: str, merged: str) -> list[dict]:
    """Each path the merge writes, with how (A, M, D or T), its version at the last save (`blob`) and the
    merge's (`into`), with their kinds (`mode`, `into_mode`). Refused in words, before anything is written, when
    git names a path that is not a plain path inside the folder."""
    parts = _text(_run(folder, "diff-tree", "-r", "-z", "--no-renames", "--raw", old, merged)).split("\0")
    found = []
    for header, path in zip(parts[0::2], parts[1::2], strict=False):
        fields = header.lstrip(":").split(" ")
        if len(fields) == 5 and path:
            if not _plain_path(path):
                shown = path.replace("\n", "\\n").replace("\r", "\\r")
                raise ValueError(f"The merge names a file Joyfillia will not write: {shown}. Nothing was merged.")
            found.append({"path": path, "how": fields[4][:1], "mode": fields[0], "into_mode": fields[1],
                          "blob": fields[2], "into": fields[3]})
    return found


def _in_the_way(folder: str, changing: list[dict]) -> str | None:
    """Why the merge may not write, before anything is written, or None. A path that leads through a
    link or junction out of the folder; or a file the folder's history does not keep (an ignored one,
    such as a file of keys) standing where the merge puts a file or needs a folder: git would
    overwrite it without a word."""
    for one in changing:
        found = _history.leads_outside(folder, one["path"])
        if found:
            return f"The merge would write through a link that leads outside this folder: {found}. Nothing was merged."
    removed = {one["path"] for one in changing if one["how"] in ("D", "T")}
    for one in changing:
        if one["how"] != "A":
            continue
        kept_out = "A file in the folder that its history does not keep is in the way of this merge: {}. Move it out of the folder, then merge again."
        if os.path.lexists(os.path.join(folder, one["path"])):
            return kept_out.format(one["path"])
        parts = one["path"].split("/")
        for depth in range(1, len(parts)):
            above = "/".join(parts[:depth])
            whole = os.path.join(folder, above)
            if os.path.lexists(whole) and not os.path.isdir(whole) and above not in removed:
                return kept_out.format(above)
    return None


def _move(source: str, target: str, tries: int = 5) -> bool:
    """Move a file or folder, trying again a few times. Whether it moved."""
    for attempt in range(tries):
        try:
            os.rename(source, target)
            return True
        except OSError:
            if attempt + 1 < tries:
                time.sleep(0.1)
    return False


_ASIDE = ".joyfillia-check"
"""What `_in_use` adds to a file's name while it moves the file aside and back."""


def _in_use(folder: str, changing: list[dict]) -> str | None:
    """The first file the merge changes or removes that another program holds open, or None. Windows
    refuses to move such a file; each is moved aside and back, which leaves it as it was."""
    for one in changing:
        if one["how"] == "A":
            continue
        here = os.path.join(folder, one["path"])
        if not os.path.isfile(here):
            continue
        aside = here + _ASIDE
        if os.path.lexists(aside) or not _move(here, aside, tries=1):
            return one["path"]
        if not _move(aside, here):
            raise ValueError(f"A file could not be put back in its place after a check: {one['path']}. It is at {aside}.")
    return None


def _left_by_a_check(folder: str, changes: list[dict]) -> str | None:
    """Words for a file `_in_use` moved aside and could not move back (a program stopped between the two moves),
    found among the folder's unsaved changes; else None. It is never moved back by Joyfillia: anyone who can write
    in the folder, an Agent included, could leave one, to have a file of its choosing put at a real name."""
    for change in changes:
        if change["path"].endswith(_ASIDE) and change["kind"] == "new":
            aside, real = change["path"], change["path"][:-len(_ASIDE)]
            said = f"{aside} is a copy of {real} left by a check that was cut short, so nothing was merged"
            if os.path.lexists(os.path.join(folder, real)):
                return (f"{said}. {real} is there too: compare the two, keep what you need in {real}, and delete "
                        f"{aside}, then merge again.")
            return f"{said}: rename it back to {real}, or delete it, then merge again."
    return None


MOST_KEPT = 4 * 1024 * 1024
"""The biggest file whose bytes are kept before a merge writes (`_keep_bytes`). Keeping costs about 50 ms a megabyte
on the Owner's computer (16 MB 0.8 s, 64 MB 2.6 s, 100 MB 5.8 s, 15 December 2026), on every merge, the ones that
work too; a person's own text files are far below it. A bigger file is only read, to know it again (1.5 ms a
megabyte), and a put-back writes it from its last save (send-back 1 of brief 337)."""
MOST_KEPT_IN_ALL = 16 * 1024 * 1024
"""The most bytes kept for one merge: at the top, four new 4 MB files took 0.7 to 1.9 s on the Owner's busy computer."""


def _raw_id(here: str, like: str) -> str:
    """git's id of a file's bytes as they are, with no conversion (`hash-object --no-filters`), worked out here: one
    file that cannot be read stops no other. `like` is an id of the folder's history, which says the kind of id."""
    made = hashlib.sha1() if len(like) == 40 else hashlib.sha256()
    made.update(f"blob {os.path.getsize(here)}\0".encode())
    with open(here, "rb") as held:
        for part in iter(lambda: held.read(1 << 20), b""):
            made.update(part)
    return made.hexdigest()


def _keep_bytes(folder: str, changing: list[dict]) -> None:
    """Just before the merge writes, what each path it changes or removes holds, to know it again and put it back:
    a link, where it leads (`was_link`); a file up to `MOST_KEPT`, its exact bytes, kept in the folder's own store of
    git's objects with no conversion of line ends (`hash-object -w --no-filters`; `was`, `kept`); a bigger file, only
    the id of its bytes (`was`). Kept bytes are loose objects no save, branch or list points to: never in a save, in
    "Save"'s changes or in a copy's, read only by `_put_back` of this same merge, removed by git's own tidy-up."""
    files, room = [], MOST_KEPT_IN_ALL
    for one in changing:
        here = os.path.join(folder, one["path"])
        if one["how"] == "A":
            continue
        if os.path.islink(here):
            one["was_link"] = os.readlink(here)
        elif os.path.isfile(here):
            size = os.path.getsize(here)
            if size <= min(MOST_KEPT, room):
                files.append(one)
                room -= size
            elif _a_version(one, "blob"):
                with suppress(OSError):  # unreadable: not known again, so never taken for what it was
                    one["was"] = _raw_id(here, one["blob"])
    if not files:
        return
    feed = "".join(f"{one['path']}\n" for one in files).encode("utf-8", "surrogateescape")
    ids = _text(_run(folder, "hash-object", "-w", "--no-filters", "--stdin-paths", feed=feed, slow=True)).split()
    if len(ids) != len(files) or not all(_history._AN_ID.fullmatch(one) for one in ids):
        raise ValueError(_TRY_AGAIN)
    for one, kept in zip(files, ids, strict=True):
        one["was"], one["kept"] = kept, True


def _a_version(one: dict, side: str) -> str | None:
    """The id of the merge's version (`into`) or the last save's (`blob`) of a path, when it is a file or a link."""
    blob, mode = (one["into"], one["into_mode"]) if side == "into" else (one["blob"], one["mode"])
    if not _history._AN_ID.fullmatch(blob) or not blob.strip("0") or mode == _GITLINK:
        return None
    return blob


def _as_git_writes(folder: str, tree: str, one: dict, side: str) -> bytes | None:
    """The bytes git's checkout writes for one version of a path: a file with the conversion of line ends of the
    folder's settings and of the version's own `.gitattributes` (`cat-file --filters`, attributes read from `tree`);
    a link, the text of where it leads, which git writes as it is (as a plain file where `core.symlinks` is false)."""
    version = _a_version(one, side)
    if version is None:
        return None
    if (one["into_mode"] if side == "into" else one["mode"]) == _LINK:
        done = _run(folder, "cat-file", "blob", version, check=False)
    else:
        done = _run(folder, f"--attr-source={tree}", "cat-file", "--filters", f"--path={one['path']}", version,
                    check=False)
    return done.stdout if done.returncode == 0 else None


def _holds(here: str, wanted: bytes | None) -> bool:
    """Whether a plain file holds exactly these bytes. Raises OSError when it cannot be read."""
    if wanted is None or os.path.getsize(here) != len(wanted):
        return False
    with open(here, "rb") as held:
        return held.read() == wanted


def _as_they_are(folder: str, merged: str, changing: list[dict]) -> dict[str, str]:
    """For each path the merge writes, what it holds now, the one answer every put-back asks (brief 337):
    `before`, what it held before the merge (`_keep_bytes`); `merge`, what git's checkout writes for the merge's
    version (`_as_git_writes`); `missing`, nothing there (a folder in its place counts as missing); `unread`, a file
    that cannot be read now (a program holds it), which is neither the merge's nor a person's; `other`, anything
    else, which a person wrote. Each path is read on its own, so one answer never changes another."""
    found: dict[str, str] = {}
    for one in changing:
        here = os.path.join(folder, one["path"])
        try:
            found[one["path"]] = _one_as_it_is(folder, merged, one, here)
        except OSError:
            found[one["path"]] = "unread"
    return found


def _one_as_it_is(folder: str, merged: str, one: dict, here: str) -> str:
    if os.path.islink(here):
        where = os.readlink(here)
        if "was_link" in one and where == one["was_link"]:
            return "before"
        into = _as_git_writes(folder, merged, one, "into") if one["into_mode"] == _LINK else None
        return "merge" if into is not None and os.fsencode(where) == into else "other"
    if not os.path.lexists(here) or os.path.isdir(here):
        return "missing"
    if not os.path.isfile(here):
        return "other"
    if one.get("was") and _raw_id(here, one["was"]) == one["was"]:
        return "before"
    return "merge" if _holds(here, _as_git_writes(folder, merged, one, "into")) else "other"


def _kept_versions(folder: str, ids: list[str]) -> dict[str, bytes]:
    """The bytes of each kept version, as they are stored, in one call (`cat-file --batch`, no conversion)."""
    if not ids:
        return {}
    out = _run(folder, "cat-file", "--batch", feed="".join(f"{one}\n" for one in ids).encode(), slow=True).stdout
    found: dict[str, bytes] = {}
    at = 0
    for wanted in ids:
        end = out.index(b"\n", at)
        header = out[at:end].split(b" ")
        if len(header) != 3 or header[0].decode() != wanted:
            raise ValueError(_TRY_AGAIN)
        size = int(header[2])
        found[wanted] = out[end + 1:end + 1 + size]
        at = end + 1 + size + 1
    return found


def _write_file(here: str, data: bytes) -> None:
    """Write a file whole: into a new file beside it, then moved over it, so a link in its place is replaced and
    never followed, and a file that cannot be replaced (held open by a program) is left as it was."""
    os.makedirs(os.path.dirname(here), exist_ok=True)
    made, temporary = tempfile.mkstemp(prefix=".joyfillia-", suffix=".put-back", dir=os.path.dirname(here))
    try:
        with os.fdopen(made, "wb") as written:
            written.write(data)
        os.replace(temporary, here)
    except OSError:
        with suppress(OSError):
            os.remove(temporary)
        raise


def _write_link(here: str, where: str) -> None:
    """Put a link back where it was, leading where it led, in place of what the merge left there."""
    if os.path.lexists(here):
        os.remove(here)
    os.symlink(where, here, target_is_directory=os.path.isdir(os.path.join(os.path.dirname(here), where)))


def _put_one_back(folder: str, old: str, one: dict, kept: dict[str, bytes]) -> bool:
    """Put one path back as it was before the merge. Whether it is now exactly that. Raises OSError when it cannot."""
    here = os.path.join(folder, one["path"])
    if os.path.isdir(here) and not os.path.islink(here):
        for inner, _, _ in sorted(os.walk(here), key=lambda walked: len(walked[0]), reverse=True):
            os.rmdir(inner)
    if "was_link" in one:
        _write_link(here, one["was_link"])
        return True
    if one.get("kept"):
        _write_file(here, kept[one["was"]])
        return True
    saved = _as_git_writes(folder, old, one, "blob")  # bigger than `MOST_KEPT`: its last save, as git writes it
    if saved is None:
        return False
    _write_file(here, saved)
    return not one.get("was") or _raw_id(here, one["was"]) == one["was"]


def _holds_the_merges_lines(folder: str, merged: str, one: dict, kept: dict[str, bytes]) -> bool:
    """Whether a file a person changed holds every line the merge brought into it (git wrote it, then the person
    typed). Only for a file whose bytes were kept; any other is said to be as the person left it."""
    if not one.get("kept"):
        return False
    into = _as_git_writes(folder, merged, one, "into")
    brought = set((into or b"").splitlines()) - set(kept[one["was"]].splitlines())
    try:
        with open(os.path.join(folder, one["path"]), "rb") as held:
            return bool(brought) and brought <= set(held.read().splitlines())
    except OSError:
        return False


def _put_back(folder: str, old: str, merged: str, changing: list[dict], made: list[str]) -> dict[str, list[str]]:
    """After a write that failed part-way, bring every path the merge wrote back to what it held before, path by path,
    then the list of staged files. What each path holds is `_as_they_are`'s answer: `merge` and `missing` are put back
    (a file the merge made is removed), `before` is left, `unread` is left and named, and `other` was written by a
    person while the merge ran: git refuses to write over it, so it is left as it is and named (brief 326). A path is
    put back as it was: a file with its very bytes (`_keep_bytes`; brief 337), a bigger file from its last save, a link
    as a link. Returns the paths it could not put back as they were (`still`), and the files a person changed, which
    it left as they are: those that hold the merge's lines beside theirs (`both`) and the others (`theirs`)."""
    now = _as_they_are(folder, merged, changing)
    for one in changing:
        if one["how"] == "A" and now[one["path"]] == "merge":
            with suppress(OSError):
                os.remove(os.path.join(folder, one["path"]))
    for above in sorted(made, key=len, reverse=True):
        with suppress(OSError):
            os.rmdir(above)
    kept = _kept_versions(folder, sorted({one["was"] for one in changing if one.get("kept")}))
    not_exact = {one["path"] for one in changing if now[one["path"]] == "unread"}
    for one in changing:
        if one["how"] != "A" and now[one["path"]] in ("merge", "missing") and (_a_version(one, "blob") or "was_link" in one):
            try:
                if not _put_one_back(folder, old, one, kept):
                    not_exact.add(one["path"])
            except OSError:
                pass  # still not as it was: `_changes` below names it
    _run(folder, "read-tree", old, check=False)
    _run(folder, "update-index", "-q", "--refresh", check=False)
    changed = {change["path"] for change in _changes(folder)}
    ours = {path for path, held in now.items() if held in ("merge", "missing")}
    found: dict[str, list[str]] = {"still": [], "both": [], "theirs": []}
    for one in changing:
        path = one["path"]
        if path in not_exact or (path in ours and path in changed):
            found["still"].append(path)
        elif path in changed:
            found["both" if _holds_the_merges_lines(folder, merged, one, kept) else "theirs"].append(path)
    return found


def _named(paths: list[str]) -> str:
    return ", ".join(paths[:MOST_NAMED])


def _write(folder: str, old: str, merged: str, changing: list[dict]) -> None:
    """Write the merge into the folder. If git fails part-way, the folder is put back as it was.

    git's list of files is first brought up to date with the files' times (`update-index --refresh`; a file whose
    bytes changed stays changed, nothing is staged): `_in_use` moves each file aside and back, which on Linux
    changes its times, and git refused the write of a file whose times it held out of date (brief 326). Then what
    each path the merge changes holds is kept (`_keep_bytes`), for a put-back."""
    _run(folder, "update-index", "-q", "--refresh", check=False)
    _keep_bytes(folder, changing)
    made: list[str] = []
    for one in changing:
        if one["how"] == "A":
            parts = one["path"].split("/")
            for depth in range(1, len(parts)):
                above = os.path.join(folder, *parts[:depth])
                if not os.path.lexists(above) and above not in made:
                    made.append(above)
    if _run(folder, "read-tree", "-m", "-u", old, merged, slow=True, check=False).returncode == 0:
        return
    found = _put_back(folder, old, merged, changing, made)
    still, both, theirs = found["still"], found["both"], found["theirs"]
    left = (f" These files changed while the merge ran, and are as you left them: {_named(theirs)}." if theirs else "")
    mixed = (f" These files hold the merge's changes beside yours, and are left as they are: {_named(both)}."
             if both else "")
    if still:
        raise ValueError(
            f"The merge stopped part-way, and these files could not be put back as they were: {_named(still)}. "
            "Nothing else was changed. Close any program using them, then use Undo all to bring the folder back to "
            "its last save." + mixed + left
        )
    if both:
        raise ValueError(
            f"The merge stopped part-way, and these files hold its changes beside yours: {_named(both)}. They are "
            "left as they are: look at them, then save or undo them before you merge again." + left
        )
    if theirs:
        raise ValueError(
            f"Nothing was merged: a file changed while the merge ran, and it is as you left it: {_named(theirs)}. "
            "Save or undo it, then merge again."
        )
    raise ValueError(
        "The merge stopped part-way, perhaps because a file is open in another program, and the folder "
        "was put back as it was. Close other programs using its files, then merge again."
    )


def _kept_out(where: str) -> list[str]:
    """Files in a copy that its history leaves out (ignored ones). Removing the copy would lose them."""
    listed = _text(_run(where, "status", "--porcelain=v1", "-z", "--ignored", "--untracked-files=all", "--", "."))
    return sorted(entry[3:] for entry in listed.split("\0") if entry.startswith("!! "))


@_history.one_call()
def kept_files(folder: object, name: object) -> list[str] | None:
    """The files a copy still holds that its history leaves out, when the copy is still there: why a
    merged copy was kept (review 018). None when there is no such copy. Nothing is changed."""
    name = _name(name)
    whole = _main_folder(folder)
    try:
        one = _copy(whole, name)
    except LookupError:
        return None
    return _kept_out(one["path"])[:MOST_NAMED]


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
    base = _text(_run(whole, "merge-base", "HEAD", one["branch"])).strip()
    saved = _text(_run(whole, "diff", "--name-only", "-z", "--no-renames", base, one["branch"], "--")).split("\0")
    return sorted({path for path in saved if path} | {change["path"] for change in _changes(one["path"])})


def _remove(folder: str, one: dict, *, with_its_work: bool = False) -> bool:
    """Remove a copy, then its place in the history, then its branch: never unregistered before its
    folder is gone. The folder is first moved aside, which Windows refuses while a file in it is in
    use: then nothing is touched, and the copy stays listed and locked. Whether the copy is gone."""
    where = one["path"]
    if not with_its_work and (_changes(where) or _kept_out(where)):
        return False
    aside = os.path.join(os.path.dirname(where), f".{one['name']}.removing")
    if os.path.lexists(aside) or not _move(where, aside, tries=1):
        return False
    try:
        shutil.rmtree(aside)
    except OSError:
        if _move(aside, where) and not with_its_work:
            _run(where, "read-tree", "--reset", "-u", "HEAD", slow=True, check=False)  # what was deleted, back
        return False
    admin = Path(one["admin"])
    if _same(admin.parent, Path(folder) / ".git" / "worktrees"):
        shutil.rmtree(admin, ignore_errors=True)
    _run(folder, "branch", "-q", "-D" if with_its_work else "-d", one["branch"][len("refs/heads/"):], check=False)
    return True


def _merge_tree(whole: str, old: str, tip: str):
    """git's merge of the copy's tip into the folder's, worked out without touching either, with no
    attributes read and no remembered resolution used. Return code 1 is a clash."""
    _new_enough(whole)
    _refuse_merge_rules(whole)
    empty = _EMPTY_TREE.get(_text(_run(whole, "rev-parse", "--show-object-format")).strip())
    if empty is None:
        raise ValueError(_TRY_AGAIN)
    return _run(
        whole, f"--attr-source={empty}", "-c", f"core.attributesFile={_empty_attributes_file()}",
        "-c", "rerere.enabled=false", "merge-tree", "--write-tree", "-z", old, tip, slow=True, check=False,
    )


@_history.one_call()
def merge_copy(folder: object, name: object, line: object = None) -> dict:
    """Merge one copy into the folder's current branch, then remove it. On a clash nothing in the
    folder is changed, the copy is kept, and the clashing files come back with both versions.
    Refused while the folder has unsaved changes; while the copy has some, unless `line` is given:
    then they are saved in the copy first, with that line."""
    name = _name(name)
    whole = _main_folder(folder)
    with one_at_a_time(whole):
        one = _copy(whole, name)
        unsaved = _changes(whole)
        if unsaved:
            raise ValueError(_left_by_a_check(whole, unsaved) or "This folder has unsaved changes. Save or undo them first, then merge.")
        if _run(whole, "symbolic-ref", "-q", "HEAD", check=False).returncode != 0:
            raise ValueError("This folder is not on a branch, so there is nothing to merge into.")
        if _changes(one["path"]):
            if line is None:
                raise ValueError("This copy has unsaved changes. Save them first, then merge.")
            _history.save(one["path"], line, admin=one["admin"])
        old = _text(_run(whole, "rev-parse", "--verify", "HEAD^{commit}")).strip()
        tip = _text(_run(whole, "rev-parse", "--verify", f"{one['branch']}^{{commit}}")).strip()
        if _run(whole, "merge-base", "--is-ancestor", tip, old, check=False).returncode != 0:
            done = _merge_tree(whole, old, tip)
            if done.returncode == 1:
                return {"merged": False, "removed": False, "clash": _clashes(whole, _text(done))}
            tree = _text(done).split("\0", 1)[0].strip()
            if done.returncode != 0 or not _history._AN_ID.fullmatch(tree):
                raise ValueError(_TRY_AGAIN)
            merged = _text(_run(
                whole, *_identity(whole), "commit-tree", tree, "-p", old, "-p", tip, "-m", f"Merged the copy {name}",
            )).strip()
            changing = _what_changes(whole, old, merged)
            why = _in_the_way(whole, changing)
            if why:
                raise ValueError(why)
            busy = _in_use(whole, changing)
            if busy:
                raise ValueError(f"A file is open in another program: {busy}. Nothing was merged; close it, then merge again.")
            _write(whole, old, merged, changing)
            if _run(whole, "update-ref", "-m", f"Merged the copy {name}", "HEAD", merged, old, check=False).returncode != 0:
                _put_back(whole, old, merged, changing, [])
                raise ValueError("Something else changed this folder's history during the merge. Nothing was merged; try again.")
        kept_out = _kept_out(one["path"])
        if kept_out:
            return {
                "merged": True, "removed": False, "clash": [], "kept_files": kept_out,
                "note": "Merged. The copy is kept, because it holds files its history leaves out, which would be lost: "
                        f"{', '.join(kept_out[:MOST_NAMED])}. Throw it away when they are no longer needed.",
            }
        if _remove(whole, one):
            return {"merged": True, "removed": True, "clash": []}
        return {
            "merged": True, "removed": False, "clash": [],
            "note": "Merged. The copy could not be removed yet: something on this computer is using its files. "
                    "It is kept, still listed; merge it again later to remove it.",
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
        if not _remove(whole, one, with_its_work=True):
            raise ValueError("The copy could not be removed: something on this computer is using its files. Close it, then try again.")
        return {"thrown_away": name}


# ── a clash: keeping the folder's version ────────────────────────────────────

_NOT_CLASHING = "Only the files the clash named are kept from the folder. Merge again to see the clash as it is now."


def _clash_paths(paths: object) -> list[str]:
    """The paths asked for, refused in words unless each is a plain path inside the folder."""
    if not isinstance(paths, list) or not paths or len(paths) > MOST_CLASHES:
        raise ValueError(_NOT_CLASHING)
    if not all(_plain_path(path) for path in paths):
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
        tip = _text(_run(whole, "rev-parse", "--verify", f"{one['branch']}^{{commit}}")).strip()
        done = _merge_tree(whole, old, tip)
        if done.returncode != 1:
            raise ValueError(_NOT_CLASHING)
        named = {clash["path"] for clash in _clashes(whole, _text(done))}
        if any(path not in named for path in paths):
            raise ValueError(_NOT_CLASHING)
        for path in paths:
            out = _history.leads_outside(one["path"], path)
            if out:
                raise ValueError(f"{out} leads outside the copy, so Joyfillia will not write there.")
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
