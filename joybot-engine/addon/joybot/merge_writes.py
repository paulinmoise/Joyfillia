"""Writing a merge into a Workspace's folder, and putting the folder back when the write is refused.

The merge itself is worked out elsewhere, without touching the folder (`history_copies`, `history_online`). This
module writes it: each path the merge changes is named first (`_what_changes`) and refused when it is not a plain
path inside the folder; nothing is written while a file the history does not keep is in the way, a path leads through
a link out of the folder, or a file is open in another program. Just before git writes, what each changed path holds
is kept (`_keep_bytes`); if git's write fails part-way, every path is put back as it was (`_put_back`), and a file a
person changed while the merge ran is left as they left it and named.

Every git call goes through `history._run`. The callers hold the folder (`history_copies.one_at_a_time`) around it.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import time
from contextlib import suppress

from . import history as _history
from .history import _changes, _run, _text
from .shown import visible

MOST_NAMED = 20
"""The most kept-out files named when a merged copy is kept for them."""
_TRY_AGAIN = _history._TRY_AGAIN
_GITLINK = "160000"
_LINK = "120000"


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
                raise ValueError(f"The merge names a file Joyfillia will not write: {visible(path)}. Nothing was merged.")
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
            return f"The merge would write through a link that leads outside this folder: {visible(found)}. Nothing was merged."
    removed = {one["path"] for one in changing if one["how"] in ("D", "T")}
    for one in changing:
        if one["how"] != "A":
            continue
        kept_out = "A file in the folder that its history does not keep is in the way of this merge: {}. Move it out of the folder, then merge again."
        if os.path.lexists(os.path.join(folder, one["path"])):
            return kept_out.format(visible(one["path"]))
        parts = one["path"].split("/")
        for depth in range(1, len(parts)):
            above = "/".join(parts[:depth])
            whole = os.path.join(folder, above)
            if os.path.lexists(whole) and not os.path.isdir(whole) and above not in removed:
                return kept_out.format(visible(above))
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
            raise ValueError(f"A file could not be put back in its place after a check: {visible(one['path'])}. It is at "
                             f"{visible(aside)}.")
    return None


def _left_by_a_check(folder: str, changes: list[dict]) -> str | None:
    """Words for a file `_in_use` moved aside and could not move back (a program stopped between the two moves),
    found among the folder's unsaved changes; else None. It is never moved back by Joyfillia: anyone who can write
    in the folder, an Agent included, could leave one, to have a file of its choosing put at a real name."""
    for change in changes:
        if change["path"].endswith(_ASIDE) and change["kind"] == "new":
            there = os.path.lexists(os.path.join(folder, change["path"][:-len(_ASIDE)]))
            aside = visible(change["path"])
            real = aside[:-len(_ASIDE)]
            said = f"{aside} is a copy of {real} left by a check that was cut short, so nothing was merged"
            if there:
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
    return ", ".join(visible(path) for path in paths[:MOST_NAMED])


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
