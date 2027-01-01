"""What a Share would send to the folder's online copy, looked at for keys before anything goes (brief 388).

The rule: **everything that would go is looked at, and nothing that may hold a key goes without the person's yes to
what was shown.** What goes is every save the online copy lacks: its own text (its line, who made it), each new file's
name, each version of each file in it, and the branch's name when the online copy has none of that name. What looks
like a key is the key check's alone (`secretscan.check_files`); which names nearly always hold keys,
`history.holds_secrets`; how a name is drawn, `shown.visible`. This module decides what goes, what of it is said, and
which yes counts. `history_online.share` calls it, hands it git, and sends.

**Never repeated.** A row says a file, a line, a kind and a save, never a value. A file's name or a save's line in
which the key check finds something is itself left out. Nothing is written or logged here.

**Not looked at, and said** (`Look.unseen`): a file larger than one check takes, a packed or locked one whose inside
stays unread, one that is not whole on this computer, and what the time ran out on. Names and lines are read first,
then the files, the smallest first. A file of an everyday kind the key check has no name for (`EVERYDAY`) had its
bytes searched, and counts as looked at; so does a PDF whose words are written in a font's own codes.

**The yes** is a random id, held in memory for HELD_FOR_S beside exactly what was asked about (the folder, the place,
the branch, the last save looked at). It serves once. Used, refused or old, it is gone."""

from __future__ import annotations

import re
import secrets
import threading
import time
from collections import OrderedDict, defaultdict
from collections.abc import Callable, Hashable, Iterable, Iterator
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

from . import secretscan as scan
from .history import holds_secrets
from .shown import visible

AS_SENT = ("--no-replace-objects", "-c", "core.commitGraph=false")
"""For every git call of the look and the push: the saves as they are, never as the folder's history shows them in
another's place (`refs/replace`) or lists them in a file of its own."""
HIDDEN = "Part of this folder's history is hidden, so Joyfillia cannot say what would go online. Nothing was sent."
SENTENCES = {
    "key-name": "A file by this name usually holds keys or passwords.",
    "missing": "This file is not whole on this computer.",
    "too-large": "Larger than Joyfillia checks.",
    "too-slow": "There was not enough time to look at them.",
}
"""This module's own; every other kind's is the key check's (`secretscan.SENTENCES`)."""
LONGEST_LINE = 200
"""The most letters of a save's line in a row, as in the list of saves."""
HELD_FOR_S = 600.0
MOST_HELD = 4
"""The most questions held at once: the oldest goes first."""
_TOGETHER = 4 * 1024 * 1024
"""Files are read and checked together up to this many bytes, and `_MOST_TOGETHER` files; a larger one goes alone."""
_MOST_TOGETHER = 2000

Git = Callable[..., bytes]
"""`git(*args, feed=None)`: what one call of git prints. Raises OutOfTime when the look's time is up, and ValueError, in
words, for anything else that fails."""


class OutOfTime(Exception):
    """The time for the look is up."""


# ── what a file is ───────────────────────────────────────────────────────────

_EXAMPLE = re.compile(r"(?:\.env\.(?:example|sample|template)|[^/]*\.pub)", re.IGNORECASE)


def _an_example(path: str) -> bool:
    """A file meant to be shared although its name is like a key file's: an example, or the public half of a key. Said
    only when something is found in it, or when it could not be read."""
    return _EXAMPLE.fullmatch(path.rsplit("/", 1)[-1]) is not None


EVERYDAY: tuple[tuple[str, Callable[[bytes], bool]], ...] = (
    ("sqlite", lambda d: d[:16] == b"SQLite format 3\0"),
    ("webm", lambda d: d[:4] == b"\x1a\x45\xdf\xa3"),  # and mkv
    ("avi", lambda d: d[:4] == b"RIFF" and d[8:12] == b"AVI "),
    ("mov", lambda d: d[4:8] in (b"moov", b"mdat", b"wide", b"free", b"skip")),  # an older one, with no `ftyp`
    ("ogg", lambda d: d[:4] == b"OggS"),
    ("flac", lambda d: d[:4] == b"fLaC"),
    ("aiff", lambda d: d[:4] == b"FORM" and d[8:12] in (b"AIFF", b"AIFC")),
    ("midi", lambda d: d[:4] == b"MThd"),
    ("eot", lambda d: d[34:36] == b"LP" and d[8:12] in (b"\1\0\2\0", b"\2\0\2\0", b"\0\0\1\0")),
    ("psd", lambda d: d[:4] == b"8BPS"),
    ("icns", lambda d: d[:4] == b"icns"),
    ("folder view", lambda d: d[:8] == b"\0\0\0\1Bud1"),  # what a Mac leaves in a folder
)
"""Everyday kinds the key check has no name for (`secretscan.NAMED_KINDS` has the rest), each told by its first bytes,
never by its name: pictures, sounds, films, fonts and databases, none of them packed files or locked ones. Their bytes
were searched for every form the key check knows, and that is all there is to do with them."""
_LOCKED_PDF = re.compile(rb"/Encrypt[\s]*(?:\d+\s+\d+\s+R|<<)")


def _inside_unread(data: bytes) -> bool:
    """Whether a file the key check calls unreadable is one whose inside stays unread, by its bytes."""
    return not any(test(data) for _, test in EVERYDAY)


# ── one look ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Save:
    line: str
    """Its first line as it is drawn; '' when it has none, or when the line itself may hold a key."""
    at: str


@dataclass(frozen=True)
class Row:
    """One thing said. `what`: a 'file', a file's 'name', a save's 'line', the 'branch', or 'files' (only counted)."""

    what: str
    kind: str
    sentence: str
    path: str = ""
    """The file, as it is drawn; '' when its name may hold a key."""
    folder: str = ""
    """For a file whose name is not said: the folder it is in, when that can be said."""
    inside: str = ""
    line: int = 0
    places: int = 1
    """How many places, in the version of the file that holds the most of them; for names, how many."""
    save: Save | None = None
    """The oldest save that puts it there."""
    later: int = 0
    """How many later saves put it there again, with a change to that file."""
    gone: bool = False
    """It is no longer so in the last save."""
    still: bool = False
    """The file itself is in the last save all the same: what was found was taken out of it, or changed."""
    files: int = 0


@dataclass(frozen=True)
class Look:
    saves: int
    found: tuple[Row, ...]
    unseen: tuple[Row, ...]
    rest: bool
    """Every name and line was read, and every file `unseen` does not say: only then may the rest be spoken of."""

    @property
    def clean(self) -> bool:
        return self.rest and not self.found and not self.unseen

    def as_dict(self) -> dict:
        return {"saves": self.saves, "found": [asdict(row) for row in self.found],
                "unseen": [asdict(row) for row in self.unseen], "rest": self.rest}


@dataclass(frozen=True)
class _Change:
    """One file a save makes new or changes."""

    save: str
    path: str
    version: str
    new: bool


@dataclass
class _Seen:
    """What one look has read so far. Kept as it goes, so what was found before the time ran out is said."""

    saves: list[str] = field(default_factory=list)  # the oldest first
    texts: dict[str, bytes] = field(default_factory=dict)
    changes: list[_Change] = field(default_factory=list)
    now: dict[str, str] = field(default_factory=dict)  # the last save's files
    lines: dict[str, str] = field(default_factory=dict)  # a save -> the kind found in its text
    names: dict[str, str] = field(default_factory=dict)  # a name, or a folder's -> the kind found in it
    branch: str = ""
    found: dict[str, list[scan.Finding]] = field(default_factory=dict)  # a version -> what was found in it
    unread: dict[str, str] = field(default_factory=dict)  # a version -> why it was not looked at
    rest: bool = False


def look(git: Git, *, last: str, online: Iterable[str], branch: str | None, ends: float) -> Look:
    """Everything in the saves up to `last` that is in none of `online` (ids of saves the online copy has, each on this
    computer too), until the clock says `ends`. `branch`: its name when that goes too."""
    seen = _Seen()
    try:
        _read_saves(git, seen, last, list(online), branch, ends)
        seen.rest = True
        _read_files(git, seen, ends)
    except OutOfTime:
        for change in seen.changes if seen.rest else ():
            if change.version not in seen.found:
                seen.unread.setdefault(change.version, "too-slow")
    return _told(seen)


def _left(ends: float) -> float:
    left = ends - time.monotonic()
    if left <= 0:
        raise OutOfTime
    return left


def _ids(names: Iterable[str]) -> bytes:
    return "".join(f"{name}\n" for name in names).encode()


def _read_saves(git: Git, seen: _Seen, last: str, online: list[str], branch: str | None, ends: float) -> None:
    """Which saves go, and everything in them but the files' own bytes."""
    _left(ends)
    listed = git("rev-list", "--topo-order", "--reverse", "--stdin", feed=_ids([last, *(f"^{one}" for one in online)]))
    seen.saves = listed.decode().split()
    if branch is not None:
        seen.branch = next(iter(_kinds([("branch", branch.encode("utf-8", "surrogateescape"))], ends).values()), "")
    if not seen.saves:
        return
    seen.texts = dict(_objects(git, seen.saves))
    _refuse_hidden(git, seen, online)
    for some in _together((save, len(text)) for save, text in seen.texts.items()):
        seen.lines.update(_kinds([(save, seen.texts[save]) for save in some], ends))
    changes = list(_changes(git("diff-tree", "--stdin", "--root", "-r", "-c", "--no-renames", "--no-abbrev", "-z",
                                feed=_ids(seen.saves))))
    paths = dict.fromkeys(change.path for change in changes)
    seen.names = _names(list(dict.fromkeys(
        ["/".join(parts[:end]) for path in paths for parts in [path.split("/")] for end in range(1, len(parts) + 1)])), ends)
    seen.changes = changes  # only now: a name not looked at yet is never shown
    for entry in git("ls-tree", "-r", "-z", "--full-tree", last).split(b"\0"):
        about, tab, path = entry.partition(b"\t")
        if tab:
            seen.now[_name(path)] = about.split()[2].decode()


def _refuse_hidden(git: Git, seen: _Seen, online: list[str]) -> None:
    """Refused when a save that goes stands on one that neither goes nor is online, read from the saves themselves: the
    folder's history then shows another line of saves than the one there is, and the online copy lacks the hidden ones.
    One that is not on this computer at all hides nothing: it cannot go, and the online copy refuses what it lacks. So a
    folder that holds only the newest saves shares as any other (brief 394)."""
    goes, below = set(seen.saves), set()
    if len(seen.texts) != len(goes):
        raise ValueError(HIDDEN)
    for text in seen.texts.values():
        for line in text.split(b"\n\n", 1)[0].split(b"\n"):
            if line.startswith(b"parent "):
                below.add(line[7:].decode())
    below = here(git, below - goes)
    if not below:
        return
    try:
        hidden = git("rev-list", "--stdin", "--max-count=1", feed=_ids([*below, *(f"^{one}" for one in online)]))
    except ValueError:  # one further down cannot be read
        raise ValueError(HIDDEN) from None
    if hidden.strip():
        raise ValueError(HIDDEN)


def here(git: Git, ids: Iterable[str]) -> set[str]:
    """Those of these saves that are on this computer."""
    listed = git("cat-file", "--batch-check", feed=_ids(ids)).decode().splitlines()
    return {line.split()[0] for line in listed if line.split()[1:2] == ["commit"]}


def _name(raw: bytes) -> str:
    return raw.decode("utf-8", "surrogateescape")


def _changes(listed: bytes) -> Iterator[_Change]:
    """What `diff-tree -c --stdin -z` lists, save by save. A merge lists the files that are in none of the saves it
    joins; the rest came with those, which go too or are online. A folder's own inner history is only a mark, with no
    bytes that go."""
    parts, at, save = listed.split(b"\0"), 0, ""
    while at < len(parts):
        part = parts[at]
        at += 1
        if not part.startswith(b":"):
            save = part.decode().strip() or save
            continue
        before = len(part) - len(part.lstrip(b":"))
        about, path = part[before:].decode().split(" "), _name(parts[at])
        at += 1
        mode, version, how = about[before], about[2 * before + 1], about[-1]
        if version.strip("0") and mode != "160000":
            yield _Change(save, path, version, not how.strip("A"))


def _objects(git: Git, ids: Iterable[str]) -> Iterator[tuple[str, bytes]]:
    """Each object by its id, with its bytes; one that is not on this computer is left out."""
    given, at = git("cat-file", "--batch", feed=_ids(ids)), 0
    while at < len(given):
        end = given.index(b"\n", at)
        about = given[at:end].decode().split()
        at = end + 1
        if about[-1] == "missing":
            continue
        size = int(about[2])
        yield about[0], given[at:at + size]
        at += size + 1


def _together(sizes: Iterable[tuple[str, int]]) -> Iterator[list[str]]:
    some, held = [], 0
    for name, size in sizes:
        if some and (held + size > _TOGETHER or len(some) >= _MOST_TOGETHER):
            yield some
            some, held = [], 0
        some.append(name)
        held += size
    if some:
        yield some


def _checked(files: list[tuple[str, bytes]], ends: float) -> list[scan.Finding]:
    """The key check on these texts, all of them, or OutOfTime."""
    found = list(scan.check_files(files, seconds=_left(ends)))
    kinds = {one.kind for one in found}
    if "too-slow" in kinds:
        raise OutOfTime
    if "many" in kinds and len(files) > 1:  # more than one check lists: each alone, so none is passed over
        return [one for single in files for one in _checked([single], ends)]
    return [one for one in found if one.path]


def _kinds(texts: list[tuple[str, bytes]], ends: float) -> dict[str, str]:
    kinds: dict[str, str] = {}
    for one in _checked(texts, ends):
        kinds.setdefault(one.path, one.kind)
    return kinds


def _names(names: list[str], ends: float) -> dict[str, str]:
    """The names in which the key check finds something, each with the kind. Many are read as the lines of one text."""
    found: dict[str, str] = {}
    for at in range(0, len(names), _MOST_TOGETHER):
        some = names[at:at + _MOST_TOGETHER]
        lines = [name.encode("utf-8", "surrogateescape").replace(b"\n", b" ") for name in some]
        answers = _checked([("names", b"\n".join(lines))], ends)
        if len(answers) >= scan.MOST_FINDINGS and len(some) > 1:  # more may be there than are listed
            found.update(one for name in some for one in _names([name], ends).items())
            continue
        for one in answers:
            if 0 < one.line <= len(some):
                found.setdefault(some[one.line - 1], one.kind)
    return found


def _read_files(git: Git, seen: _Seen, ends: float) -> None:
    """Each version of each file, once: the smallest first, so that what the time runs out on is the largest."""
    wanted = dict.fromkeys(change.version for change in seen.changes)
    sizes: list[tuple[str, int]] = []
    for line in git("cat-file", "--batch-check", feed=_ids(wanted)).decode().splitlines():
        about = line.split()
        if about[-1] == "missing":
            seen.unread[about[0]] = "missing"
        elif int(about[2]) > scan.MOST_BYTES:
            seen.unread[about[0]] = "too-large"
        else:
            sizes.append((about[0], int(about[2])))
    for some in _together(sorted(sizes, key=lambda one: one[1])):
        _left(ends)
        files = list(_objects(git, some))
        _look_into(seen, files, ends)


def _look_into(seen: _Seen, files: list[tuple[str, bytes]], ends: float) -> None:
    found = scan.check_files(files, seconds=_left(ends))
    kinds = {one.kind for one in found}
    if "too-slow" in kinds:
        for one in found:
            if one.path and one.kind in scan.WAIVABLE:
                seen.found.setdefault(one.path, []).append(one)
        raise OutOfTime
    if len(files) > 1 and kinds & {"many", "unreadable", "pdf-part"}:
        # Each alone: what one check may open and list is then that file's own, not shared with its neighbours.
        for single in files:
            _look_into(seen, [single], ends)
        return
    by_file: dict[str, list[scan.Finding]] = defaultdict(list)
    for one in found:
        by_file[one.path].append(one)
    for version, data in files:
        seen.found[version] = []
        if data[:1024].find(b"%PDF-") >= 0 and _LOCKED_PDF.search(data):
            seen.unread[version] = "unreadable"
        for one in by_file[version]:
            if one.kind in ("unreadable", "pdf-part"):
                if one.kind == "pdf-part" or one.inside or _inside_unread(data):
                    seen.unread[version] = one.kind
            elif one.kind != "pdf-words" and not (one.kind == "env-file" and _an_example(one.inside)):
                seen.found[version].append(one)


# ── what is said of it ───────────────────────────────────────────────────────


def _told(seen: _Seen) -> Look:
    order = {save: at for at, save in enumerate(seen.saves)}
    said = {save: _save(text, save in seen.lines) for save, text in seen.texts.items()}

    def when(saves: Iterable[str]) -> dict:
        saves = sorted(set(saves), key=order.__getitem__)
        return {"save": said[saves[0]], "later": len(saves) - 1}

    found: list[Row] = []
    if seen.branch:
        found.append(_row("branch", seen.branch))
    for kind, saves in _grouped((kind, save) for save, kind in seen.lines.items()).items():
        found.append(_row("line", kind, **when(saves)))
    found += _new_names(seen, when)
    by_path = _grouped((change.path, change) for change in seen.changes)
    for path, changes in by_path.items():
        found += _in_a_file(seen, path, changes, when)
    unseen = [
        _row("file", kind, **_called(seen, path), **when(change.save for change in of_kind))
        for path, changes in by_path.items()
        for kind, of_kind in _grouped((seen.unread.get(change.version), change) for change in changes).items()
        if kind not in (None, "too-slow")
    ]
    late = {change.path for change in seen.changes if seen.unread.get(change.version) == "too-slow"}
    if late:
        unseen.append(_row("files", "too-slow", files=len(late)))
    return Look(len(seen.saves), tuple(found), tuple(unseen), seen.rest)


def _grouped(pairs: Iterable[tuple]) -> dict:
    groups: dict = {}
    for key, value in pairs:
        groups.setdefault(key, []).append(value)
    return groups


def _row(what: str, kind: str, **more) -> Row:
    return Row(what, kind, SENTENCES.get(kind) or scan.SENTENCES[kind], **more)


def _save(text: bytes, may_hold_a_key: bool) -> Save:
    head, _, body = text.partition(b"\n\n")
    made = re.search(rb"^committer .*> (\d{1,11}) [+-]\d{4}$", head, re.MULTILINE)
    at = datetime.fromtimestamp(int(made.group(1)), UTC).isoformat() if made else ""
    line = "" if may_hold_a_key else body.strip().split(b"\n", 1)[0].decode("utf-8", "replace").strip()
    return Save(visible(line[:LONGEST_LINE]), at)


def _drawn(name: str) -> str:
    return visible(name.encode("utf-8", "surrogateescape").decode("utf-8", "replace"))


def _called(seen: _Seen, path: str) -> dict:
    """How a file is spoken of: by its name, or, when something was found in that, by the folder it is in, up to the
    first folder whose own name may hold a key."""
    if not _parts_found(seen, path):
        return {"path": _drawn(path)}
    parts = path.split("/")
    safe = next((at for at in range(len(parts) - 1) if "/".join(parts[:at + 1]) in seen.names), len(parts) - 1)
    return {"folder": _drawn("/".join(parts[:safe]))}


def _parts_found(seen: _Seen, path: str) -> bool:
    parts = path.split("/")
    return any("/".join(parts[:end]) in seen.names for end in range(1, len(parts) + 1))


def _new_names(seen: _Seen, when: Callable[[Iterable[str]], dict]) -> list[Row]:
    """The names found in, of files that are new in these saves: a file the online copy already names is not said."""
    new = _grouped((change.path, change.save) for change in seen.changes if change.new and change.path in seen.names)
    rows = _grouped(((seen.names[path], _called(seen, path)["folder"]), path) for path in new)
    return [
        _row("name", kind, folder=folder, places=len(paths), gone=not any(path in seen.now for path in paths),
             **when(save for path in paths for save in new[path]))
        for (kind, folder), paths in rows.items()
    ]


def _in_a_file(seen: _Seen, path: str, changes: list[_Change], when: Callable[[Iterable[str]], dict]) -> list[Row]:
    """A row for each kind found in the versions of one file, and one for its name alone when that nearly always holds
    keys and nothing else was found."""
    held = _grouped(((one.inside, one.kind), (change, one)) for change in changes for one in seen.found.get(change.version, ()))
    rows = []
    for (inside, kind), places in held.items():
        versions = _grouped((change.version, one.line) for change, one in places)
        rows.append(_row(
            "file", kind, **_called(seen, path), inside=visible(inside), line=min(versions[places[0][0].version]),
            places=max(len(set(lines)) for lines in versions.values()), **when(change.save for change, _ in places),
            gone=seen.now.get(path) not in versions and seen.now.get(path) not in seen.unread, still=path in seen.now,
        ))
    if rows or not holds_secrets(path):
        return rows
    if _an_example(path) and not any(change.version in seen.unread for change in changes):
        return rows
    return [_row("file", "key-name", **_called(seen, path), **when(change.save for change in changes), gone=path not in seen.now)]


# ── the yes ──────────────────────────────────────────────────────────────────

_ASKED: OrderedDict[str, tuple[float, Hashable]] = OrderedDict()
_ASKED_LOCK = threading.Lock()


def _clock() -> float:
    return time.monotonic()


def _drop_old() -> None:
    for old in [name for name, (at, _) in _ASKED.items() if _clock() - at > HELD_FOR_S]:
        del _ASKED[old]


def ask(about: Hashable) -> str:
    """Hold one question about `about`; the id the person's yes to it gives back."""
    name = secrets.token_urlsafe(18)
    with _ASKED_LOCK:
        _drop_old()
        _ASKED[name] = (_clock(), about)
        while len(_ASKED) > MOST_HELD:
            _ASKED.popitem(last=False)
    return name


def answered(yes: object, about: Hashable) -> bool:
    """Whether `yes` is the id of a question about exactly `about`. The question is gone either way."""
    with _ASKED_LOCK:
        _drop_old()
        held = _ASKED.pop(yes, None) if isinstance(yes, str) else None
    return held is not None and held[1] == about
