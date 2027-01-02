"""Which folders are Joyfillia's copies of a Workspace's folder, and which saves of a copy are not in the folder (brief 384).

Read from git each time, never kept in memory. A copy is known by where it stands and by what Joyfillia gave it, its lock
or its branch, not by the branch it is on now: a worker that switches to another branch, or to none, still works in the
same copy. `history_copies` is the caller that makes, merges and removes them.

Every git call goes through `history._run`.
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from . import copies_archive as _archive
from . import copies_size as _size
from .history import _AN_ID, _run, _text, one_call
from .system import is_link

COPIES = ".worktrees"
"""The hidden folder, inside a Workspace's folder, where the engine and Joyfillia keep copies."""
BRANCH = "joyfillia/"
"""Every copy's branch starts with this; only those copies are Joyfillia's."""
_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
_MOST_SAID = 4096
"""The bytes of a file of git's that holds one path, at most."""


def _same(one: object, other: object) -> bool:
    """Whether two paths are the same place. A path that is not there is not the same as any."""
    try:
        return bool(one) and bool(other) and os.path.samefile(one, other)
    except (OSError, ValueError):
        return False


def _copies_folder(folder: str) -> Path:
    """`<folder>/.worktrees`, refused when it leads outside the folder."""
    place = Path(folder) / COPIES
    if os.path.lexists(place) and (os.path.islink(place) or place.resolve() != place or not place.is_dir()):
        raise ValueError("The folder where copies are kept leads outside this Workspace's folder. Joyfillia will not use it.")
    return place


def _listed(folder: str) -> list[dict]:
    """Joyfillia's copies of the folder, as git lists them: those at `<folder>/.worktrees/<name>` that have Joyfillia's
    lock, or whose own branch, `joyfillia/<name>`, is there. Whether a copy's own history is still the folder's is
    `_admin`. Each with its own `branch`; `head`, the save it stands on (None before the first of a history begun anew);
    `left`, whether it is on another branch than its own, or on none; and then `first`, where its own branch stands."""
    place = _copies_folder(folder)
    found, tips = [], None
    for record in _text(_run(folder, "worktree", "list", "--porcelain", "-z")).split("\0\0"):
        fields = dict(
            (line.split(" ", 1) + [""])[:2] for line in record.split("\0") if line
        )
        path = fields.get("worktree", "")
        name = os.path.basename(path)
        where = place / name
        if not path or not _NAME.fullmatch(name) or not os.path.isdir(where) or not _same(path, where) \
                or Path(path).resolve() != where:
            continue
        branch, head = f"refs/heads/{BRANCH}{name}", fields.get("HEAD", "")
        one = {"name": name, "path": str(where), "branch": branch, "head": head if head.strip("0") else None,
               "left": fields.get("branch") != branch, "first": None}
        if one["left"]:
            if tips is None:
                tips = dict(line.split(" ") for line in _text(_run(
                    folder, "for-each-ref", "--format=%(refname) %(objectname)", f"refs/heads/{BRANCH}")).splitlines())
            one["first"] = tips.get(branch)
            if one["first"] is None and not _archive.is_ours(fields.get("locked", "")):
                continue
        found.append(one)
    return found


def place_of(folder: str, where: str) -> Path | None:
    """The place in the folder's history git made for a copy at `where`, whether or not the copy itself is whole."""
    wanted = os.path.normcase(os.path.join(where, ".git"))
    for admin in (Path(folder) / ".git" / "worktrees").glob("*"):
        try:
            said = (admin / "gitdir").read_text(encoding="utf-8", errors="replace").strip()
        except OSError:  # no copy's place, or one half gone: not this one
            continue
        if os.path.normcase(os.path.normpath(os.path.join(admin, said))) == wanted:
            return admin
    return None


@one_call()
def not_in_folder(folder: str, one: dict) -> int:
    """How many of a copy's saves the folder does not have: those it stands on, and those it left behind on its own branch."""
    tips = [tip for tip in (one["head"], one["first"]) if tip]
    return int(_text(_run(folder, "rev-list", "--count", *tips, "--not", "HEAD")).strip() or 0) if tips else 0


@one_call()
def begun_anew(folder: str, one: dict) -> bool:
    """Whether the copy has no save in common with the folder: its worker began a history of its own in it."""
    return one["left"] and (
        one["head"] is None or _run(folder, "merge-base", "HEAD", one["head"], check=False).returncode == 1)


THIS = "This copy"
"""How each reason of `why_not_merged` begins, so a team can put its worker's name there (`teams`)."""


@one_call()
def why_not_merged(folder: str, one: dict, admin: Path) -> str | None:
    """Why a copy that left the branch it began on is not merged, in words, or None. A merge brings in only what was made in
    the copy, so each save it would bring in must be its own (`_not_its_own`; ruling on brief 393). One on its own branch
    is never asked."""
    if not one["left"]:
        return None
    if begun_anew(folder, one):
        return (f"{THIS} began a history of its own, with no save in common with the folder, so it cannot be merged. Its files "
                f"are in {one['path']}. Copy what you need into the folder, then throw the copy away.")
    made = _size.made(admin)
    if made is None:
        return (f"{THIS} left the line of saves it began on, and Joyfillia cannot tell when it was made, so it is not merged. "
                f"Its files are in {one['path']}. Copy what you need into the folder, then throw the copy away.")
    count = _not_its_own(folder, one["head"], int(made), _began(admin))  # git tells the time of a save in whole seconds
    if not count:
        return None
    return (f"{THIS} left the line of saves it began on, and {count} of the saves it would bring in {'was' if count == 1 else 'were'} "
            "not made in it, so it is not merged. Ask its Agent to put its work back where the copy began, then merge again; "
            "or throw the copy away.")


def _not_its_own(folder: str, head: str, made: int, began: str | None) -> int:
    """How many of the saves a merge of `head` would bring in were not made in the copy: those older than the copy, and those
    that are in the branch the folder follows online. `began`: the save the copy began at, whose line is its own (one
    brought back from the archive is younger than its work)."""
    def missing(*beside: str) -> dict[str, int]:
        listed = _text(_run(folder, "rev-list", "--ignore-missing", "--timestamp", head, "--not", "HEAD",
                            *([began] if began else []), *beside, slow=True))
        return {save: int(at) for at, save in (line.split(" ") for line in listed.splitlines())}

    brought = missing()
    if not brought:
        return 0
    followed = _text(_run(folder, "rev-parse", "--verify", "-q", "@{upstream}^{commit}", check=False)).strip()
    here_alone = missing(followed) if followed else brought
    return sum(at < made or save not in here_alone for save, at in brought.items())


def _began(admin: Path) -> str | None:
    """The save the copy was made at, by the first line git wrote of where it stood: the one that comes from no save. None
    when that line is not there: git drops old lines, and an emptied list begins again at whatever came next."""
    try:
        with open(admin / "logs" / "HEAD", encoding="utf-8", errors="replace") as opened:
            words = opened.readline(1000).split(" ")
    except OSError:
        return None
    return words[1] if len(words) > 1 and not words[0].strip("0") and _AN_ID.fullmatch(words[1]) else None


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


# ── told by what the files say, with no git ──────────────────────────────────


def name_each_other(folder: str, name: str) -> bool:
    """Whether the copy of that name and its place in the folder's own history name each other, and the place that history.
    For trust alone, where `_admin` would start two gits for each copy at every start of an Agent: `_admin` is for work
    with git in a copy, which a setting of git's could lead elsewhere, while the engine finds a skill beside the nearest
    `.git` and asks git nothing. False for anything that is not exactly as git writes it, and for a link on the way."""
    history, copy = Path(folder) / ".git", Path(folder) / COPIES / name
    head, _, said = (_said(copy / ".git") or "").partition("gitdir: ")
    if head or not said:
        return False
    place = history / "worktrees" / os.path.basename(os.path.normpath(said))
    if not all(_a_plain_folder(one) for one in (copy.parent, copy, history, place.parent, place)):
        return False
    back = _said(place / "gitdir") or ""  # a whole path, as `_admin` takes it: trust is never given where work would not be
    return (_leads_to(copy, said, place) and os.path.isabs(back) and _leads_to(place, back, copy / ".git")
            and _leads_to(place, _said(place / "commondir"), history))


def _a_plain_folder(path: Path) -> bool:
    return not is_link(path) and path.is_dir()


def _said(file: Path) -> str | None:
    """The one line of a small plain file, without its end. None for a link, for what is no file or too long, and for
    what is no plain text."""
    try:
        if is_link(file) or not stat.S_ISREG(os.lstat(file).st_mode):
            return None
        with open(file, "rb") as opened:
            whole = opened.read(_MOST_SAID + 1)
        line = whole.decode("utf-8").rstrip("\r\n")
    except (OSError, UnicodeDecodeError):
        return None
    return line if len(whole) <= _MOST_SAID and not any(sign < " " or sign == "\x7f" for sign in line) else None


def _leads_to(at: Path, said: str | None, wanted: Path) -> bool:
    """Whether the path said in the folder `at` is spelled as `wanted`: one that leads there by a link, or by another name
    of it, is not how git wrote it. Compared as text, never followed: the folder is whole already (`history._folder`)."""
    return bool(said) and _spelled(os.path.join(at, said)) == _spelled(wanted)


def _spelled(path: str | Path) -> str:
    return os.path.normcase(os.path.normpath(path))
