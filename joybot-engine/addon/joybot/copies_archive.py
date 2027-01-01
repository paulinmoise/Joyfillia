"""The engine's own tidy-up and Joyfillia's copies: a copy is kept from it, and one it archived is found again (brief 365).

The engine tidies `.worktrees` in every folder where its own copies were ever used. A copy nobody touched for 72 hours is
put into an archive in the folder's history (`refs/hermes/archive/<name>`), its folder and its branch are removed, and the
archive is deleted after 30 days. Two rules hold against that, and `history_copies` is their one caller:

- **Kept from it.** A copy's lock has a text the engine takes for a copy in use (`LOCK`); an older copy gets it when it is
  read (`lock_again`).
- **Found again.** `listed` gives the archives of Joyfillia's copies whose work is not in the folder. The first time one is
  listed, a ref of Joyfillia's own holds it, so the 30 days do not end it. `check` and `unpack` bring its files back.

An archive is a stranger's: whoever can write in the folder can make one. What it says is read as data, the place it names
is never used, and every name and size in it is read before a file is written. The archive's layout is the engine's
(`hermes_cli/worktree_archive.py`); nothing of the engine is imported, and the tests make archives with its real tidy-up.

Every git call goes through `history._run`. The caller holds the folder (`history_copies.one_at_a_time`) around a change.
"""

from __future__ import annotations

import itertools
import json
import os
import re
import shutil
import tempfile
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from . import history as _history
from .history import _run, _text
from .merge_writes import _plain_path

LOCK = "hermes keeps out: a copy Joyfillia made, work not yet merged"
"""The engine leaves a copy alone when its lock starts with the engine's name and says no more it can read: it counts as
in use, on purpose (`worktree_ops._worktree_lock_is_live`). A test runs the engine's real tidy-up, so an update that reads
locks another way fails there."""
_OLD_LOCK = "Joyfillia: work not yet merged"
"""The lock of a copy made before brief 365: the engine takes it for one whose owner is gone."""

_ENGINES = "refs/hermes/archive/"
_HELD = "refs/joyfillia/archived/"
"""Joyfillia's own hold on an archive it listed, by the archive's id."""
_BACK = "refs/joyfillia/brought-back/"
"""An archive already brought back, by its id: not offered again while the engine still keeps it."""
_SUBJECT = "hermes worktree archive: "
MOST_LISTED = 50
"""The most copies listed: those Joyfillia holds first, then the newest."""
MOST_LOOKED_AT = 2_000
"""The most archives read to find them, whoever made them."""
_NO_TIME = datetime(1970, 1, 1, tzinfo=UTC)
MOST_FILES = 200_000
MOST_BYTES = 20 * 1024**3
"""The most files and folders, and the most bytes, of a copy that is brought back."""
_MOST_WORDS = 4 * 1024 * 1024
"""The most bytes of what an archive says of itself: it names every file the engine left out of it."""
_MOST_TREES = 256 * 1024 * 1024
"""The most bytes of lists of names read of one archive."""
_MOST_DEEP = 200
_ROOM_LEFT = 200 * 1024 * 1024
"""The room a disk still has after a copy came back."""
_BLOCK = 4096
"""What a file takes on the disk at the least."""
_LATEST = 253402300799  # the last second of the year 9999

TOO_MUCH = "This copy holds more than Joyfillia brings back at once. It is kept as it is."
STRANGE = "This copy was put away in a way Joyfillia does not know, so it will not bring back what it holds."
RULES = ("This folder's history has rules in .git/info/attributes that change files as they are written. "
         "Joyfillia brings nothing back until they are removed.")


@dataclass(frozen=True)
class Archive:
    """One archive, read and checked: its id, the copy's name, the save the copy stood on, the ids of its staged state
    and of the lists of its files, and when it was made, in seconds."""

    id: str
    name: str
    head: str
    index: str
    tree: str
    created: int


# ── kept from it ──────────────────────────────────────────────────────────────


def is_ours(lock: str) -> bool:
    """Whether a copy's lock is one Joyfillia wrote."""
    return lock.strip() in (LOCK, _OLD_LOCK)


def lock_again(admin: Path) -> None:
    """A copy with the old lock, or with none, gets the lock the engine's tidy-up leaves alone: written once, and never
    again. A lock with any other text is somebody else's, and stays."""
    lock = admin / "locked"
    try:
        if os.path.lexists(lock) and (os.path.islink(lock) or not lock.is_file()
                                      or lock.read_text(encoding="utf-8", errors="replace").strip() != _OLD_LOCK):
            return
        made, fresh = tempfile.mkstemp(prefix="joyfillia-", dir=admin)
        with open(made, "w", encoding="utf-8", newline="\n") as written:
            written.write(LOCK + "\n")
        try:
            os.replace(fresh, lock)
        finally:
            with suppress(OSError):  # gone when it took the lock's place; else no leftover for each try
                os.unlink(fresh)
    except OSError:
        pass  # the copy is read all the same; the next read tries again


# ── found again ───────────────────────────────────────────────────────────────


def read_archive(archive_id: str, held: bytes, good_name: Callable[[object], str], branch: str) -> Archive | None:
    """What a commit held by an archive's ref says, when it is an archive of a copy Joyfillia made: the engine's words, a
    copy's good name (`good_name` refuses any other) on its own branch (`branch` and the name), and the two saves it stands on, as the
    commit itself has them. None for anything else."""
    head, _, words = held.decode("utf-8", errors="replace").partition("\n\n")
    lines = [line.partition(" ")[::2] for line in head.split("\n")]
    trees = [value for key, value in lines if key == "tree"]
    parents = [value for key, value in lines if key == "parent"]
    subject, _, body = words.replace("\r\n", "\n").partition("\n")  # on Windows the engine's lines end as Windows ends one
    try:
        said = json.loads(body)
    except (ValueError, RecursionError):
        return None
    if not isinstance(said, dict) or len(trees) != 1 or len(parents) != 2:
        return None
    try:
        name, created = good_name(said.get("name")), said.get("created")
    except ValueError:
        return None
    if subject != f"{_SUBJECT}{name}" or said.get("branch") != f"{branch}{name}":
        return None
    if [said.get("head"), said.get("index_commit")] != parents or type(created) is not int or not 0 < created <= _LATEST:
        return None
    if not all(_history._AN_ID.fullmatch(one) for one in (*trees, *parents)):
        return None
    return Archive(archive_id, name, parents[0], parents[1], trees[0], created)


def _objects(folder: str, ids: Iterable[str], kind: str, most: int) -> dict[str, bytes]:
    """What each of these objects holds, when it is there, of that kind, and they are not more than `most` bytes together
    (refused then: `TOO_MUCH`). Their sizes are read first."""
    asked = "".join(f"{one}\n" for one in ids).encode()
    if not asked:
        return {}
    there, total = [], 0
    for line in _text(_run(folder, "cat-file", "--batch-check", feed=asked, slow=True)).splitlines():
        found = line.split(" ")
        if len(found) == 3 and found[1] == kind:
            there.append(found[0])
            total += int(found[2])
    if total > most:
        raise ValueError(TOO_MUCH)
    if not there:
        return {}
    answer = _run(folder, "cat-file", "--batch", feed="".join(f"{one}\n" for one in there).encode(), slow=True).stdout
    held, at = {}, 0
    while at < len(answer):
        ends = answer.index(b"\n", at)
        one, _, size = answer[at:ends].decode().split(" ")
        held[one] = answer[ends + 1:ends + 1 + int(size)]
        at = ends + 2 + int(size)
    return held


def _refs(folder: str) -> dict[str, dict[str, str]]:
    """The archives the engine keeps, those Joyfillia holds, and those it brought back: each ref by the id it holds."""
    found: dict[str, dict[str, str]] = {_ENGINES: {}, _HELD: {}, _BACK: {}}
    listed = _run(folder, "for-each-ref", "--sort=-creatordate", "--format=%(objecttype) %(objectname) %(refname)", *found)
    for line in _text(listed).splitlines():
        kind, _, rest = line.partition(" ")
        one, _, ref = rest.partition(" ")
        if kind == "commit":
            found[next(prefix for prefix in found if ref.startswith(prefix))].setdefault(one, ref)
    return found


def _commits(folder: str, ids: list[str]) -> dict[str, bytes]:
    """Each commit's words, one by one bounded: a single archive with too many words does not hide the others."""
    try:
        return _objects(folder, ids, "commit", _MOST_WORDS)
    except ValueError as refused:
        if str(refused) != TOO_MUCH:
            raise
        if len(ids) < 2:
            return {}
        half = len(ids) // 2
        return {**_commits(folder, ids[:half]), **_commits(folder, ids[half:])}


def _read(folder: str, refs: dict[str, dict[str, str]], good_name: Callable[[object], str], branch: str) -> Iterator[Archive]:
    """The archives of Joyfillia's copies that were not brought back yet: those it holds, then the newest. An archive of
    anyone else's is passed over and never counted, so however many there are they hide none of Joyfillia's."""
    ids = [one for one in {**refs[_HELD], **refs[_ENGINES]} if one not in refs[_BACK]][:MOST_LOOKED_AT]
    for at in range(0, len(ids), MOST_LISTED):
        some = ids[at:at + MOST_LISTED]
        held = _commits(folder, some)
        yield from filter(None, (read_archive(one, held[one], good_name, branch) for one in some if one in held))


def _unmerged(folder: str, head: str) -> int | None:
    """How many saves up to `head` are not in the folder. None when they cannot be counted: one of them is not there, and
    nothing of such an archive can come back."""
    try:
        return int(_text(_run(folder, "rev-list", "--count", f"HEAD..{head}")).strip() or 0)
    except ValueError:
        return None


@_history.one_call()
def listed(folder: str, good_name: Callable[[object], str], branch: str) -> list[dict]:
    """The archived copies whose work is not in the folder: each with its id, its name, how many of its saves are not yet
    merged, whether it holds changes never saved, and when it was put away. Each is held from now on."""
    refs = _refs(folder)
    found = sorted(itertools.islice(_read(folder, refs, good_name, branch), MOST_LISTED), key=lambda one: -one.created)
    heads = _commits(folder, list(dict.fromkeys(one.head for one in found)))
    answer, orders = [], [f"delete {ref}" for one, ref in refs[_BACK].items() if one not in refs[_ENGINES]]
    for one in found:
        if one.head not in heads:
            continue  # the save it stands on is gone: nothing of it can come back
        unmerged = _unmerged(folder, one.head)
        if unmerged is None:
            continue
        unsaved = not heads[one.head].startswith(f"tree {one.tree}\n".encode())
        if not unmerged and not unsaved:
            continue
        if one.id not in refs[_HELD]:
            orders.append(f"update {_HELD}{one.id} {one.id}")
        answer.append({"id": one.id, "name": one.name, "unmerged": unmerged, "unsaved": unsaved,
                       "archived_at": (_NO_TIME + timedelta(seconds=one.created)).isoformat()})
    if orders:  # not written: the list is told all the same, and the next one tries again
        _run(folder, "update-ref", "--stdin", feed="".join(f"{order}\n" for order in orders).encode(), check=False)
    return answer


@_history.one_call()
def find(folder: str, asked: object, good_name: Callable[[object], str], branch: str) -> Archive:
    """The archive of that id, when it is one of a copy Joyfillia made and was not brought back yet."""
    if isinstance(asked, str) and _history._AN_ID.fullmatch(asked):
        for one in _read(folder, _refs(folder), good_name, branch):
            if one.id == asked:
                return one
    raise LookupError("There is no such copy to bring back.")


# ── brought back ──────────────────────────────────────────────────────────────


def _names(held: bytes, wide: int) -> list[tuple[str, str, str]]:
    """One list of names as git keeps it: (mode, name, id) of each. Refused when it is not whole."""
    found, at = [], 0
    while at < len(held):
        ends = held.find(b"\0", at)
        mode, space, name = held[at:ends].partition(b" ")
        if ends < 0 or not space or ends + 1 + wide > len(held):
            raise ValueError(STRANGE)
        try:
            found.append((mode.decode("ascii"), name.decode("utf-8"), held[ends + 1:ends + 1 + wide].hex()))
        except UnicodeDecodeError:
            raise ValueError(STRANGE) from None
        at = ends + 1 + wide
    return found


def _whole(folder: str, top: str) -> dict[str, list[tuple[str, str, str]]]:
    """Every list of names under `top`, by its id, each read once however often it is used."""
    known: dict[str, list[tuple[str, str, str]]] = {}
    wanted, room = {top}, _MOST_TREES
    for _ in range(_MOST_DEEP):
        if not wanted:
            return known
        held = _objects(folder, sorted(wanted), "tree", room)
        if len(held) != len(wanted) or len(known) + len(held) > MOST_FILES:
            raise ValueError(STRANGE if len(held) != len(wanted) else TOO_MUCH)
        room -= sum(map(len, held.values()))
        for one, names in held.items():
            known[one] = _names(names, len(one) // 2)
        wanted = {below for one in held for mode, _, below in known[one] if mode in ("40000", "040000")} - known.keys()
    raise ValueError(TOO_MUCH)


def _files(known: dict[str, list[tuple[str, str, str]]], top: str) -> dict[str, tuple[str, str]]:
    """Each file by its path, with its mode and its id. Refused in words: more than `MOST_FILES` files and folders; what is
    not a file, a link or a folder; a name that is not a plain one inside the copy; and two of one name but for the
    letters when one is a link, which a disk that does not tell letters apart would write through."""
    files: dict[str, tuple[str, str]] = {}
    seen: dict[str, tuple[str, str]] = {}
    waiting, count = [("", top)], 0
    while waiting:
        above, tree = waiting.pop()
        for mode, name, held in known[tree]:
            count += 1
            path = above + name
            if count > MOST_FILES:
                raise ValueError(TOO_MUCH)
            if "/" in name or not _plain_path(path):
                raise ValueError(STRANGE)
            kind = {"40000": "folder", "040000": "folder", "120000": "link", "100644": "file", "100755": "file"}.get(mode)
            alike = unicodedata.normalize("NFC", path).casefold()
            other = seen.get(alike)
            if kind is None or (other is not None and (other[1] == path or "link" in (kind, other[0]))):
                raise ValueError(STRANGE)
            seen[alike] = (kind, path)
            if kind == "folder":
                waiting.append((path + "/", held))
            else:
                files[path] = (mode, held)
    return files


@_history.one_call()
def check(folder: str, one: Archive) -> None:
    """Refused in words, before anything is written, when the archive could write outside its copy, is bigger than
    `MOST_FILES` and `MOST_BYTES`, does not fit on the disk, or when a rule of the folder would change its bytes."""
    if _history._sets_attributes(os.path.join(folder, ".git", "info", "attributes")):
        raise ValueError(RULES)
    index = _commits(folder, [one.index]).get(one.index, b"")
    staged = re.match(rb"tree ([0-9a-f]+)\n", index)
    if staged is None:
        raise ValueError(STRANGE)
    _files(_whole(folder, staged.group(1).decode()), staged.group(1).decode())
    files = _files(_whole(folder, one.tree), one.tree)
    asked = "".join(f"{held}\n" for held in dict.fromkeys(held for _, held in files.values())).encode()
    sizes = {}
    for line in _text(_run(folder, "cat-file", "--batch-check", feed=asked, slow=True)).splitlines() if asked else ():
        said = line.split(" ")
        if len(said) == 3 and said[1] == "blob":
            sizes[said[0]] = int(said[2])
    if any(held not in sizes for _, held in files.values()):
        raise ValueError(STRANGE)
    if sum(sizes[held] for _, held in files.values()) > MOST_BYTES:
        raise ValueError(TOO_MUCH)
    needed = sum(sizes[held] + _BLOCK for _, held in files.values())
    if shutil.disk_usage(folder).free < needed + _ROOM_LEFT:
        raise ValueError(f"There is not enough room on this disk to bring this copy back: it needs {needed // 1024**2 + 1} MB. "
                         "Nothing was written.")


@_history.one_call()
def unpack(where: str, one: Archive, *, plainly: list[str]) -> None:
    """The archive's files, written into the empty copy at `where` byte for byte, and its staged state after them.
    `plainly`: git's options for reading no rule about files (`history_copies`). git itself refuses a name that leads out
    of the folder and never writes through a link. Raised when a file is not as the archive has it."""
    plain = [*plainly, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-c", "core.safecrlf=false",
             "-c", "core.protectNTFS=true", "-c", "core.protectHFS=true"]
    _run(where, *plain, "read-tree", one.tree)
    _run(where, *plain, "checkout-index", "-a", "-u", "-q", slow=True)
    if _run(where, *plain, "diff-files", "--quiet", slow=True, check=False).returncode != 0:
        raise ValueError(_history._TRY_AGAIN)
    _run(where, *plain, "read-tree", f"{one.index}^{{tree}}")
    _run(where, "update-index", "-q", "--refresh", slow=True, check=False)  # what differs is the copy's unsaved work


@_history.one_call()
def brought_back(folder: str, one: Archive) -> None:
    """The archive is not offered again: marked while the engine still keeps it, and no longer held."""
    orders = f"update {_BACK}{one.id} {one.id}\n" + (f"delete {_HELD}{one.id}\n" if one.id in _refs(folder)[_HELD] else "")
    _run(folder, "update-ref", "--stdin", feed=orders.encode())
