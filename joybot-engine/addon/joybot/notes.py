"""A Workspace's notes: its Memories written as linked pages in a folder at the top of its folder (stage 4).

The store stays the one Brain (decision 0002). This module owns what a page is, which page a Memory is
on, and how the notes are written. They are written from the store, after every change of a Workspace's
Memories, by each door that changes one (`after_change`). Only Workspace memory is written: Company
memory and Private notes never reach a folder.

The notes folder is `brain`, or `Brain notes` where a `brain` of the Owner's own is there, marked as
Joyfillia's by the file MARKER inside it. It is kept out of the folder's history (`history.keep_out`), so
Save, Undo all, sharing and the wall for workers pass it by.

A page is one Markdown file, `<page>.md`, with links in double brackets that other note apps open. Each
Memory is one line on one page, followed by who recorded it and the day. A page name is made safe for a
Windows file name before it is ever kept (`page_name`), and again before a file is written.

Only a file whose words changed is written, and each is written whole or not at all (a file beside it,
then one rename). A file of the Owner's own in the notes folder is left alone.

What changes in a note is read back (phase 3). Joyfillia remembers each note it wrote (`note_files`: the
file's fingerprint and, per line, its fingerprint and the Memory it shows; never the words). A note that
differs from what was written is never written over: the change waits for the Owner (`waiting`), who keeps
it (`keep`, recorded as taken from the folder, never as his hand) or puts it back (`put_back`). A change
made through the Owner's own file door (`owner_writes`) is his hand and counts at once, unless its words are a
kept version of that note (`versions.is_kept`): a version put back waits like a program's change. What is read back
is data, never an instruction, and a change that cannot be read whole, line by line, changes nothing.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import secrets
import stat
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from . import folder as hold
from . import history, shown, system, versions
from .instructions import INSTRUCTIONS
from .access import CHIEF_OF_STAFF
from .store import FROM_FOLDER, MAX_PAGE, MAX_TEXT, OWNER, BrainStore, Memory, Workspace, note_problem, utc_now

MARKER = hold.NOTES_MARK
"""The file that marks a notes folder as Joyfillia's. Named by `folder.py`, which owns the rule."""
FOLDER_NAMES = (hold.NOTES, hold.NOTES_BESIDE)
"""Where the notes go: the second only where a `brain` of the Owner's own is there (`folder.notes_folder`)."""

FRONT = "Front page"
NOTES = "Notes"
"""The page of every Memory not placed elsewhere. Kept as '' in the store."""
NAMED = ("Mission", "Goals", "How we work", "Decisions")
"""The fixed pages an Agent may name, besides a topic page."""
PAGES = (FRONT, *NAMED, NOTES)
"""The six fixed pages, in the order the Front page lists them."""
MAX_TOPICS = 30
MAX_PAGE_NAME = MAX_PAGE

_MARKER_TEXT = (
    "Joyfillia writes the notes in this folder from this Workspace's Brain.\n"
    "Each line of a page is one Memory. The Brain is the record; these pages are written from it.\n"
)
_HEADER = "Written by Joyfillia from {name}'s Brain"
_EMPTY = "Nothing on this page yet."
_NEWEST = 3
_FIRST_CHARS = 80
_NOT_IN_A_NAME = re.compile(r'[\\/:*?"<>|\[\]#^\x00-\x1f\x7f]')
_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {f"{kind}{n}" for kind in ("COM", "LPT") for n in (*"123456789", "¹", "²", "³")}
)
"""Names Windows keeps for devices, with or without an ending: a file called so cannot be made or read."""
_INSTRUCTION_STEMS = frozenset(name.lstrip(".").split(".")[0] for name in INSTRUCTIONS)
"""The names, before any ending, of the files the engine reads as an Agent's instructions (`instructions.INSTRUCTIONS`:
`AGENTS.md`, `CLAUDE.md`, `SOUL.md`…): a page called so, in any case and with any ending, would be handed to every
Agent that reads a note there as the folder's instructions (brief 196, review 191's finding 4)."""


# ── page names ───────────────────────────────────────────────────────────────


def page_name(asked: object) -> str:
    """The page `asked` names, made safe for a Windows file name. '' means Notes.

    No `/ \\ : * ? " < > |` (nor the brackets, `#` and `^` that break a link), no dots or spaces at
    either end (so no `..` and no hidden file), no name Windows keeps for a device, no name the engine reads
    as an Agent's instructions in any case or ending (`_INSTRUCTION_STEMS`: such a name gets " page"). A fixed page is
    spelled as it is; the Front page is written by Joyfillia and is no Memory's page."""
    if not isinstance(asked, str):
        return ""
    name = " ".join(_NOT_IN_A_NAME.sub("", asked).split()).strip(". ")
    name = name[:MAX_PAGE_NAME].strip(". ")
    folded = name.casefold()
    if folded in (FRONT.casefold(), NOTES.casefold()):
        return ""
    for fixed in NAMED:
        if folded == fixed.casefold():
            return fixed
    stem = name.split(".")[0].strip()
    if stem.upper() in _RESERVED or stem.casefold() in _INSTRUCTION_STEMS:
        name = name[: MAX_PAGE_NAME - 5].strip(". ") + " page"
    return name


PAGE_UNSEEN = "A page's name cannot hold a character that does not show on screen. Name the page in plain letters."


def page_for(store: BrainStore, workspace_id: int, asked: object) -> str:
    """The page a new Memory of that Workspace goes on when `asked` is named: a topic page it already
    has, in the spelling it has, or a new one while it has fewer than MAX_TOPICS. Otherwise Notes ('').
    ValueError when `asked` holds a character the Owner cannot see (`shown.shows_as_is`): such a page is
    never made, since its name could read on a card as another page's (review 201)."""
    if isinstance(asked, str) and not shown.shows_as_is(asked):
        raise ValueError(PAGE_UNSEEN)
    name = page_name(asked)
    if not name or name in NAMED:
        return name
    topics = _topics(store.in_workspace(workspace_id))
    known = topics.get(name.casefold())
    if known is not None:
        return known
    return name if len(topics) < MAX_TOPICS else ""


def _topics(memories: Sequence[Memory]) -> dict[str, str]:
    """The topic pages, by their folded name, in the spelling of their first Memory, first come first."""
    found: dict[str, str] = {}
    for memory in memories:
        name = page_name(memory.page)
        if name and name not in NAMED:
            found.setdefault(name.casefold(), name)
    return found


# ── the pages ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Page:
    name: str
    memories: tuple[Memory, ...]
    """Its lines, in order. The Front page's are the newest of the Workspace."""
    count: int
    """How many Memories the page holds. The Front page: all of the Workspace's."""

    @property
    def file(self) -> str:
        return f"{self.name}.md"


def pages(memories: Sequence[Memory]) -> list[Page]:
    """The pages of a Workspace from its Memories, oldest first: the six fixed pages, then its topic
    pages in the order of their names. A topic past MAX_TOPICS (by first come) is written on Notes."""
    topics = dict(list(_topics(memories).items())[:MAX_TOPICS])
    placed: dict[str, list[Memory]] = {name: [] for name in (*NAMED, NOTES, *topics.values())}
    for memory in memories:
        name = page_name(memory.page)
        if name not in NAMED:
            name = topics.get(name.casefold(), NOTES) if name else NOTES
        placed[name].append(memory)
    newest = sorted(memories, key=lambda m: (m.edited_at or m.recorded_at, m.id), reverse=True)[:_NEWEST]
    listed = [Page(FRONT, tuple(newest), len(memories))]
    listed += [Page(name, tuple(placed[name]), len(placed[name])) for name in (*NAMED, NOTES)]
    listed += [
        Page(name, tuple(placed[name]), len(placed[name])) for name in sorted(topics.values(), key=str.casefold)
    ]
    return listed


def _when(memory: Memory) -> datetime:
    """When the Memory took the words it has now, on the computer's clock."""
    stamp = (memory.edited_at or memory.recorded_at).replace("Z", "+00:00")
    return datetime.fromisoformat(stamp).astimezone()


def day_label(memory: Memory) -> str:
    """"21 Nov"."""
    when = _when(memory)
    return f"{when.day} {when.strftime('%b')}"


def who_label(memory: Memory, names: Mapping[str, str]) -> str:
    """Who stands behind a Memory. "The Owner" only for the Owner's own hand."""
    if memory.stated_by_owner:
        return "The Owner corrected" if memory.edited_at else "The Owner said"
    if memory.source_kind == "folder":
        return "Changed in the folder" if memory.edited_at else "Taken from the folder"
    noted = f"{_name(memory.recorded_by, names)} noted"
    return f"{noted}, as said by the Owner" if memory.owner_reported else noted


def _name(agent: str, names: Mapping[str, str]) -> str:
    known = names.get(agent)
    if known:
        return " ".join(known.split())
    if agent == CHIEF_OF_STAFF:
        return "The Chief of Staff"
    # As the screens write an Agent nobody named (staff.member).
    return re.sub(r"\b\w", lambda found: found.group().upper(), agent)


def _as_line(text: str) -> str:
    """A Memory's words as a note shows them: on one line, and a sign that does not show written by its code,
    [U+202E] (`shown.visible`): a Memory kept before such signs were refused is shown, never hidden (brief 320)."""
    return shown.visible(" ".join(text.split()), lines=True)


def line(memory: Memory, names: Mapping[str, str]) -> str:
    """One Memory as one line of a page, whatever it contains: a line break in it would read as another."""
    return f"- {_as_line(memory.text)} · {who_label(memory, names)} · {day_label(memory)}"


def _header(page: Page, workspace: str) -> list[str]:
    said = _HEADER.format(name=workspace)
    if page.memories:
        newest = max(_when(memory) for memory in page.memories)
        said += f" · updated {newest.day} {newest.strftime('%b %H:%M')}"
    if page.name != FRONT:
        said += f" · [[{FRONT}]]"
    return [f"# {page.name}", "", said, ""]


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= _FIRST_CHARS else text[:_FIRST_CHARS].rstrip() + "…"


def render(listed: Sequence[Page], workspace: str, names: Mapping[str, str]) -> dict[str, str]:
    """Each page's file name and its words."""
    workspace = " ".join(workspace.split())
    files: dict[str, str] = {}
    for page in listed:
        lines = _header(page, workspace)
        if page.name == FRONT:
            lines += [f"What {workspace} knows, in pages. Each line is one Memory, with who recorded it and when.", ""]
            lines += ["## Pages", ""]
            for other in listed[1:]:
                first = f" · {_short(other.memories[0].text)}" if other.memories else ""
                lines.append(f"- [[{other.name}]]{first}")
            lines += ["", "## Newest", ""]
        lines += [line(memory, names) for memory in page.memories] or [_EMPTY]
        files[page.file] = "\n".join(lines) + "\n"
    return files


# ── the notes folder ─────────────────────────────────────────────────────────


def notes_folder(folder: str | None) -> Path | None:
    """The notes folder of a Workspace's folder, as `folder.notes_folder` names it, if notes may be
    written there. None when the one named is the Owner's own (there, unmarked), or leads outside."""
    if not folder or not os.path.isdir(folder):
        return None
    top = Path(folder)
    found = Path(hold.notes_folder(folder))
    if os.path.lexists(found) and not (found / MARKER).is_file():
        return None  # both names are the Owner's: nothing is written
    # A link or junction in its place could lead anywhere: the notes are written only right inside.
    inside = os.path.normcase(os.path.realpath(top))
    if os.path.normcase(os.path.dirname(os.path.realpath(found))) != inside:
        return None
    return found


def kept_out(folder: str) -> tuple[str, ...]:
    """What to keep out of a folder's history when it first gets one: its notes folder, if it has one."""
    found = notes_folder(folder)
    return (found.name,) if found is not None and (found / MARKER).is_file() else ()


# ── writing ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Notes:
    workspace: Workspace
    folder: Path | None
    """Where they are written. None for a Workspace with no folder, or none that may be written."""
    pages: tuple[Page, ...]
    files: dict[str, str]
    """Each page's file name and its words."""


def notes_of(store: BrainStore, workspace_id: int) -> Notes:
    """The notes of one Workspace, as they are written. LookupError when there is no such Workspace."""
    workspace = next((w for w in store.workspaces() if w.id == workspace_id), None)
    if workspace is None:
        raise LookupError("There is no such Workspace.")
    listed = pages(store.in_workspace(workspace_id))
    return Notes(workspace, notes_folder(workspace.folder), tuple(listed), render(listed, workspace.name, _names(store)))


def _names(store: BrainStore) -> dict[str, str]:
    """The name the Owner gave each Agent. {} when that cannot be read: each goes by its id."""
    try:
        from . import attach
        from .books import Books
        from .staff import Staff

        return {member.agent_id: member.name for member in Staff(attach.agent_homes(store.folder.parent), Books(store)).all()}
    except Exception:
        return {}


def refresh(store: BrainStore, workspace_id: int, *, put_back: str = "") -> list[str] | None:
    """Write a Workspace's notes again. The names of the files written or taken away; None when the
    Workspace has no folder or no notes folder may be made in it.

    A note that differs from what Joyfillia last wrote is not written over: its change waits for the
    Owner. `put_back` names the one note to write again all the same (the Owner said so)."""
    notes = notes_of(store, workspace_id)
    if notes.folder is None:
        return None
    try:
        # Before the first note is there, so no save and no wall of workers ever sees one.
        history.keep_out(notes.workspace.folder, notes.folder.name)
    except ValueError:
        pass  # a folder inside a larger history, which is not Joyfillia's to change
    notes.folder.mkdir(exist_ok=True)
    changed = _write(notes.folder, {MARKER: _MARKER_TEXT})
    records = _adopt(store, notes)
    names = _names(store)
    for page in notes.pages:
        text = notes.files[page.file]
        data = text.encode("utf-8")
        there, now = _on_disk(notes.folder / page.file)
        if there and now != data and page.file != put_back and not _as_written(records.get(page.file), now):
            continue  # changed outside Joyfillia, or by nobody Joyfillia knows of: it waits
        if now != data:
            changed += _write(notes.folder, {page.file: text})
        record = records.get(page.file)
        if record is None or record.digest != _digest(data):
            _remember(store, workspace_id, page.file, data, _shape(page, text, names))
    return changed + _take_away_old(store, workspace_id, notes.folder, notes.files, records, put_back)


def _write(where: Path, files: Mapping[str, str]) -> list[str]:
    written = []
    for name, text in files.items():
        # Every name was made by `page_name` or is a fixed one; this holds even if that ever changes.
        if _NOT_IN_A_NAME.search(name) or name.strip(". ") != name.removeprefix("."):
            raise ValueError("That is not the name of a page.")
        path = where / name
        data = text.encode("utf-8")
        try:
            if path.is_file() and path.read_bytes() == data:
                continue
        except OSError:
            pass
        beside, handle = _beside(where, path.name)
        try:
            with os.fdopen(handle, "wb") as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            os.replace(beside, path)  # a link at the note's own name is replaced itself, never followed
        except BaseException:
            try:
                os.unlink(beside)
            except OSError:
                pass
            raise
        written.append(path.name)
    return written


_TRIES = 8


def _beside(where: Path, name: str) -> tuple[Path, int]:
    """A new file beside the note, in the note's own folder, opened for writing: a name nobody can guess, made so that
    a file or a link already there is never followed or replaced (`system.open_new`; brief 196, review 191's
    finding 8). Another name is tried when one is taken."""
    for _ in range(_TRIES):
        beside = where / f".{name}.{secrets.token_hex(8)}.tmp"
        try:
            return beside, system.open_new(beside)
        except FileExistsError:
            continue
    raise FileExistsError(f"no free name beside {name}")


def _take_away_old(
    store: BrainStore,
    workspace_id: int,
    where: Path,
    files: Mapping[str, str],
    records: Mapping[str, _Record],
    put_back: str = "",
) -> list[str]:
    """Take away a note Joyfillia wrote that is no longer a page (a topic with no Memory left), only while
    it is as Joyfillia wrote it, or when the Owner puts it back. Any other file is the Owner's own, or a
    change that waits, and is left alone."""
    taken = []
    for name, record in records.items():
        if name in files:
            continue
        there, now = _on_disk(where / name)
        if there and (name == put_back or _as_written(record, now)):
            try:
                os.unlink(where / name)  # a link is taken away itself, never what it leads to
            except OSError:
                continue  # a folder in its place, or held open: it stays, and so does what is known of it
            taken.append(name)
            there = False
        if not there:
            _forget(store, workspace_id, name)
    return taken


def after_change(store: BrainStore, *workspace_ids: int | None, agent: str = "") -> None:
    """The doors that change a Memory call this after the change, with the Workspaces it touched. It
    never raises: a note that cannot be written must not cost a Memory. The problem is noted instead."""
    for workspace_id in dict.fromkeys(ident for ident in workspace_ids if ident is not None):
        try:
            refresh(store, workspace_id)
        except Exception as error:
            note_problem(store.folder, agent=agent, operation="notes", error=error)


# ── reading back what changes in a note (phase 3) ────────────────────────────

_MOST_BYTES = 300_000
"""A note larger than this is not read back: as the Owner's file door, which writes no larger file."""
_MOST_LINES = 5000
"""A note with more lines than this is not read back line by line: it waits, to be put back."""
_LINE_DIGEST = 32
_NOT_READ = (
    "This change cannot be read line by line, so nothing of it is taken in. Put it back, then change the note"
    " in the Files tool one line at a time."
)
_A_LINE = re.compile(r"\A- (?P<words>.+)\Z")
_WHO_AND_WHEN = re.compile(r" · [^·]+ · \d{1,2} [A-Za-z]{3}\Z")
"""What `line` puts after a Memory's words. Taken off a line before its words are read."""


class NoteChanged(shown.NotAsShown):
    """The note is no longer the change the Owner was shown, or was not shown whole."""


@dataclass(frozen=True)
class _Record:
    digest: str
    lines: tuple[tuple[int | None, str], ...] | None
    """Per non-blank line as written, the Memory it shows (None: a header, a link, the Front page) and its
    fingerprint. None when what is remembered cannot be read: then no change of that note can be."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _line_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:_LINE_DIGEST]


def _lines_of(text: str) -> list[str]:
    """The lines that count: blank lines and spaces at the end of a line say nothing."""
    return [kept for kept in (raw.rstrip() for raw in text.splitlines()) if kept]


def _on_disk(path: Path) -> tuple[bool, bytes | None]:
    """Whether something is at `path`, and its bytes when it is a plain file that may be read back. A
    link, a folder, a file too large or one that cannot be opened: (True, None). Never through a link."""
    try:
        found = os.lstat(path)
    except FileNotFoundError:
        return False, None
    except OSError:
        return True, None
    if not stat.S_ISREG(found.st_mode) or found.st_size > _MOST_BYTES:
        return True, None
    try:
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(path, flags), "rb") as opened:
            data = opened.read(_MOST_BYTES + 1)
    except OSError:
        return True, None
    return True, (data if len(data) <= _MOST_BYTES else None)


def _as_written(record: _Record | None, data: bytes | None) -> bool:
    return record is not None and data is not None and _digest(data) == record.digest


def _records(store: BrainStore, workspace_id: int) -> dict[str, _Record]:
    found = {}
    for name, digest, lines in store.read(
        "SELECT name, digest, lines FROM note_files WHERE workspace_id = ?", (workspace_id,)
    ):
        try:
            read = tuple((ident if isinstance(ident, int) else None, str(sign)) for ident, sign in json.loads(lines))
        except (TypeError, ValueError):
            read = None
        found[name] = _Record(digest, read)
    return found


def _remember(store: BrainStore, workspace_id: int, name: str, data: bytes, lines: list[list]) -> None:
    store.write(
        lambda db: db.execute(
            "INSERT INTO note_files (workspace_id, name, digest, lines, written_at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (workspace_id, name) DO UPDATE SET digest = excluded.digest, lines = excluded.lines,"
            " written_at = excluded.written_at",
            (workspace_id, name, _digest(data), json.dumps(lines), utc_now()),
        )
    )


def _forget(store: BrainStore, workspace_id: int, name: str) -> None:
    store.write(lambda db: db.execute("DELETE FROM note_files WHERE workspace_id = ? AND name = ?", (workspace_id, name)))


def _shape(page: Page, text: str, names: Mapping[str, str]) -> list[list]:
    """What is remembered of a note as written: each line's fingerprint, and the Memory of each of its
    Memory lines (the last lines of a page). The Front page shows Memories but is no Memory's page."""
    lines = _lines_of(text)
    idents: list[int | None] = [None] * len(lines)
    count = len(page.memories)
    if page.name != FRONT and count and lines[-count:] == [line(memory, names) for memory in page.memories]:
        idents[-count:] = [memory.id for memory in page.memories]
    return [[ident, _line_digest(kept)] for ident, kept in zip(idents, lines)]


def _page_of(name: str) -> str | None:
    """The page a note file is, as a Memory keeps it ('' for Notes). None for the Front page or a name
    that is not a page's: a new line there has no page that can be read."""
    if not name.endswith(".md"):
        return None
    stem = name[: -len(".md")]
    if stem == NOTES:
        return ""
    if stem == FRONT or not stem or page_name(stem) != stem:
        return None
    return stem


def _words(text: str, memory: Memory | None, names: Mapping[str, str]) -> str | None:
    """The words of one line of a note, or None when it is not one Memory's line (`- ` and words)."""
    found = _A_LINE.match(text)
    if found is None:
        return None
    words = found.group("words")
    if memory is not None:
        after = line(memory, names)[len(f"- {_as_line(memory.text)}"):]
        if after and words.endswith(after) and len(words) > len(after):
            words = words[: -len(after)]
    words = " ".join(_WHO_AND_WHEN.sub("", words).split())
    return words if words and len(words) <= MAX_TEXT else None


@dataclass(frozen=True)
class Change:
    """A note that differs from what Joyfillia wrote: the change waiting for the Owner."""

    file: str
    page: str | None
    """The page it is ('' for Notes); None for the Front page or a file that is no page."""
    digest: str
    """The fingerprint of the whole change as the card shows it: the note's bytes as they are now, every
    line read from it and what keeping it would do, by each Memory's identity (`shown`). "Keep the change"
    names it, so only what was shown is kept."""
    changed_at: str
    readable: bool
    """False when any part of it cannot be read whole: then nothing of it can be kept."""
    lines: tuple[tuple[str, str, str], ...]
    """What changed, line by line: the Memory's words before ('' for a new line), after ('' when removed),
    and a note: "moved here from the page <name>" for a Memory brought from another page, else ''."""
    steps: tuple[tuple, ...] = ()
    """What keeping it does: ("delete", Memory), ("correct", Memory, words), ("add", words)."""

    def as_dict(self) -> dict:
        return {
            "file": self.file, "page": self.page, "digest": self.digest, "changed_at": self.changed_at,
            "readable": self.readable,
            # Drawn by `shown.visible` as a note draws a Memory: a sign the Owner cannot see is written by its code on the card, a sign in its place stays (briefs 320, 328).
            "lines": [
                {"before": shown.visible(before, lines=True), "after": shown.visible(after, lines=True), "note": shown.visible(said, lines=True)}
                for before, after, said in self.lines
            ],
        }


def _read(store: BrainStore, notes: Notes, name: str, record: _Record | None, data: bytes | None) -> Change:
    """Read one changed note against what was written, with the digest of the whole change as shown."""
    change = _read_lines(store, notes, name, record, data)
    if not all(shown.shows_as_is(part, lines=True) for line in change.lines for part in line):
        # A character the Owner cannot see on the card (review 201): such a change is only put back.
        change = replace(change, readable=False, steps=())
    steps = [[step[0], *(part.id if isinstance(part, Memory) else part for part in step[1:])] for step in change.steps]
    return replace(change, digest=shown.digest([change.digest, change.page, change.readable, change.lines, steps]))


def _read_lines(store: BrainStore, notes: Notes, name: str, record: _Record | None, data: bytes | None) -> Change:
    """Read one changed note against what was written. Readable only when every changed line is."""
    try:
        moment = datetime.fromtimestamp(os.lstat(notes.folder / name).st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    except OSError:
        moment = ""
    digest = _digest(data) if data is not None else ""
    page = _page_of(name)
    unread = Change(name, page, digest, moment, False, ())
    if data is None or record is None or record.lines is None:
        return unread
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return unread
    names = _names(store)
    on_page = next((p for p in notes.pages if p.file == name and p.name != FRONT), None)
    current = {memory.id: memory for memory in (on_page.memories if on_page else ())}
    empty = _line_digest(_EMPTY)

    def memory_of(ident: int | None, sign: str) -> Memory | None:
        # Still on this page, and still showing what it showed when the note was written.
        memory = current.get(ident) if ident is not None else None
        return memory if memory is not None and _line_digest(line(memory, names)) == sign else None

    old = record.lines
    new = _lines_of(text)
    if len(new) > _MOST_LINES:
        return unread
    readable = page is not None
    shown: list[tuple[str, str, str]] = []
    steps: list[tuple] = []
    matcher = difflib.SequenceMatcher(None, [sign for _, sign in old], [_line_digest(kept) for kept in new], autojunk=False)
    blocks = [block for block in matcher.get_opcodes() if block[0] != "equal"]

    # A line whose words are a Memory's of this Workspace is that Memory, wherever it now stands: moving,
    # reordering or copying a line never changes who a Memory is by. On this page first, then the oldest.
    by_words: dict[str, Memory] = {}
    for memory in sorted(store.in_workspace(notes.workspace.id), key=lambda m: (m.id not in current, m.id)):
        by_words.setdefault(" ".join(memory.text.split()), memory)
    known: dict[int, Memory] = {}
    for _, _, _, j1, j2 in blocks:
        for at in range(j1, j2):
            words = _words(new[at], None, names)
            if words is not None and words in by_words:
                known[at] = by_words[words]
    present = {memory.id for memory in known.values()}

    def add(raw: str) -> None:
        nonlocal readable
        words = _words(raw, None, names)
        if words is None:
            readable = False
        else:
            steps.append(("add", words))
        shown.append(("", words if words is not None else raw, ""))

    for tag, i1, i2, j1, j2 in blocks:
        for at in range(j1, j2):
            if at in known and known[at].id not in current and page is not None:
                steps.append(("page", known[at]))  # brought here from another page: it moves, as it is
                came_from = page_name(known[at].page) or NOTES
                shown.append((known[at].text, known[at].text, f"moved here from the page {came_from}"))
        gone = [(ident, sign) for ident, sign in old[i1:i2] if ident not in present]
        came = [new[at] for at in range(j1, j2) if at not in known]
        if not gone and not came:
            continue
        tag = "replace" if gone and came else ("delete" if gone else "insert")
        if tag == "replace" and all(ident is None and sign == empty for ident, sign in gone):
            gone, tag = (), "insert"  # new lines in place of "Nothing on this page yet."
        memories = [memory_of(ident, sign) for ident, sign in gone]
        pairs: list[tuple[Memory, str]] = []
        if tag == "replace" and len(gone) == len(came) and all(memories):
            pairs, came = list(zip(memories, came)), []
        elif tag == "replace" and len(gone) == 1 and len(came) > 1 and memories[0] is not None:
            # One line changed and new ones written beside it: read only when exactly one of them is
            # clearly that line. Never a removal inferred, never two lines that could both be it.
            alike = [at for at, raw in enumerate(came) if _alike(memories[0].text, _words(raw, memories[0], names))]
            if len(alike) == 1:
                pairs, came = [(memories[0], came[alike[0]])], [raw for at, raw in enumerate(came) if at != alike[0]]
        if pairs:
            for memory, raw in pairs:
                words = _words(raw, memory, names)
                if words is None:
                    readable = False
                elif words != memory.text:
                    steps.append(("correct", memory, words))
                shown.append((memory.text, words if words is not None else raw, ""))
            for raw in came:
                add(raw)
            continue
        if tag == "replace" or not all(memories):
            readable = False  # a header or link changed, a Memory gone or changed since, or lines that do not pair
        for memory in memories:
            if memory is not None:
                steps.append(("delete", memory))
                shown.append((memory.text, "", ""))
        for raw in came:
            add(raw)
    return Change(name, page, digest, moment, readable, tuple(shown), tuple(dict.fromkeys(steps)) if readable else ())


def waiting(store: BrainStore, workspace_id: int) -> list[Change]:
    """The notes of a Workspace that differ from what Joyfillia wrote, each with its change. LookupError
    when there is no such Workspace. A note gone from the folder is no change: it is written again."""
    notes = notes_of(store, workspace_id)
    if notes.folder is None:
        return []
    records = _adopt(store, notes)
    found = []
    for name in sorted(set(records) | set(notes.files)):
        there, data = _on_disk(notes.folder / name)
        record = records.get(name)
        if not there or _as_written(record, data):
            continue
        if record is None and (name not in notes.files or data == notes.files[name].encode("utf-8")):
            continue  # a file of the Owner's own, or a page as it would be written
        found.append(_read(store, notes, name, record, data))
    return found


def _waiting_one(store: BrainStore, workspace_id: int, name: object) -> Change:
    if isinstance(name, str):
        for change in waiting(store, workspace_id):
            if change.file == name:
                return change
    raise LookupError("No change of that note is waiting.")


def _adopt(store: BrainStore, notes: Notes) -> dict[str, _Record]:
    """What is remembered of a Workspace's notes, after taking on a note written before this version
    (nothing remembered of it) when, and only when, it is exactly what Joyfillia would write from the store
    now. Any other such note is a change from another program, and waits."""
    records = _records(store, notes.workspace.id)
    if notes.folder is None:
        return records
    names = None
    for page in notes.pages:
        if page.file in records:
            continue
        data = notes.files[page.file].encode("utf-8")
        if _on_disk(notes.folder / page.file)[1] == data:
            names = _names(store) if names is None else names
            _remember(store, notes.workspace.id, page.file, data, _shape(page, notes.files[page.file], names))
            records[page.file] = _Record(_digest(data), None)
    return _records(store, notes.workspace.id) if names is not None else records


def adopt_at_start(store: BrainStore) -> None:
    """At the add-on's start, before any change can happen: take on the notes written before this version,
    once per Workspace (one with nothing remembered of its notes yet), while they still equal the store's
    render. Never raises: a Workspace whose notes cannot be read is noted, and its notes wait."""
    try:
        known = {row[0] for row in store.read("SELECT DISTINCT workspace_id FROM note_files")}
        workspaces = [w for w in store.workspaces() if w.folder and w.id not in known]
    except Exception as error:
        note_problem(store.folder, agent="", operation="notes", error=error)
        return
    for workspace in workspaces:
        try:
            _adopt(store, notes_of(store, workspace.id))
        except Exception as error:
            note_problem(store.folder, agent="", operation="notes", error=error)


def fingerprint(text: object) -> str | None:
    """The version of a file as the Files tool opened it: sent back with a save, so the save counts as the
    Owner's hand only when what he opened is the very note Joyfillia wrote (`owner_writes`)."""
    return _digest(text.encode("utf-8")) if isinstance(text, str) else None


def _take_in(store: BrainStore, workspace_id: int, change: Change, *, by_the_owner: bool) -> None:
    for step in change.steps:
        if step[0] == "page":
            store.set_page(step[1].id, change.page or "")
        elif step[0] == "delete":
            store.delete(step[1].id)
        elif step[0] == "correct":
            if by_the_owner:
                store.correct(step[1].id, step[2])
            else:
                store.reword_from_folder(step[1].id, step[2])
        else:
            store.record(
                text=step[1], layer="workspace", workspace_id=workspace_id,
                recorded_by=OWNER if by_the_owner else FROM_FOLDER, stated_by_owner=by_the_owner,
                source_kind="owner" if by_the_owner else "folder", page=change.page or "",
            )


def keep(store: BrainStore, workspace_id: int, name: object, digest: object, seen: object) -> list[str] | None:
    """"Keep the change": take in a note changed outside Joyfillia, as recorded from the folder and never
    as the Owner's hand, then write the notes again. ValueError when it cannot be read whole: nothing is
    taken in. Only the change he was shown, whole: `digest` is the change's as the card got it, `seen` how
    many of its lines the card drew. NoteChanged, and nothing taken in, when the change differs in any way
    since, or when not every line of it was on the screen."""
    change = _waiting_one(store, workspace_id, name)
    if not change.readable:
        raise ValueError(_NOT_READ)
    if not isinstance(digest, str) or digest != change.digest:
        raise NoteChanged("The note changed again since it was shown. Look at it again.")
    if type(seen) is not int or seen != len(change.lines):
        raise NoteChanged("Not every line of this change was shown. Look at all of it first.")
    _take_in(store, workspace_id, change, by_the_owner=False)
    return refresh(store, workspace_id, put_back=change.file)


def put_back(store: BrainStore, workspace_id: int, name: object) -> list[str] | None:
    """"Put it back": write a changed note again from the store. Nothing of the change is taken in."""
    change = _waiting_one(store, workspace_id, name)
    return refresh(store, workspace_id, put_back=change.file)


def _note_at(store: BrainStore, workspace_id: object, path: object) -> tuple[Notes, _Record, str] | None:
    """The notes of the Workspace, what is remembered of the note Joyfillia wrote that `path` (from the
    Workspace's folder) names, and its name, if it names one. None for every other file, a file of the
    Owner's own in the notes folder too."""
    if not isinstance(workspace_id, int) or not isinstance(path, str) or not path.strip():
        return None
    try:
        notes = notes_of(store, workspace_id)
    except LookupError:
        return None
    if notes.folder is None:
        return None
    named = Path(notes.workspace.folder) / path.strip()
    if os.path.normcase(os.path.realpath(named.parent)) != os.path.normcase(os.path.realpath(notes.folder)):
        return None
    for name, record in _adopt(store, notes).items():
        if os.path.normcase(name) == os.path.normcase(named.name):
            return notes, record, name
    return None


def _kept_as(notes: Notes, record: _Record, name: str) -> str | None:
    """The note's path from the Workspace's folder, resolved: the key `versions.keep` keeps it under, taken from the
    note `_note_at` found and never from the caller's spelling (`brain/./`, `brain//`, review 325). None when it
    resolves outside that folder: then no save of it is taken as the Owner's hand."""
    try:
        return (Path(notes.folder) / name).resolve().relative_to(Path(notes.workspace.folder).resolve()).as_posix()
    except (OSError, ValueError):
        return None


@contextmanager
def owner_writes(store: BrainStore, workspace_id: object, path: object, text: object, opened: object) -> Iterator[None]:
    """Around the Owner's own file door: a note he changes there counts at once as his hand, read from
    the words he sent (`text`), never from the file afterwards. Only when the version he opened (`opened`,
    the `fingerprint` the door gave him) is the very note Joyfillia last wrote, by the store's own record:
    a note another program changed, even changed back since, keeps waiting, so his save never turns a
    program's lines into his own. And only when the file, after his save, is still byte for byte his words:
    a program that writes in between makes it wait. A change that cannot be read whole waits. Words that are byte for
    byte a kept version of the note are a version put back, whatever door they came through: they wait too (brief 320).
    A changed line that does not show as it is (`shown.shows_as_is`) refuses the save, in words, before it is written."""
    note = _note_at(store, workspace_id, path)
    his = text.encode("utf-8") if isinstance(text, str) else None
    if note is not None and (his is None or not isinstance(opened, str) or opened != note[1].digest):
        note = None
    kept_as = _kept_as(*note) if note is not None else None
    if note is not None and (kept_as is None or versions.is_kept(store.folder, note[0].workspace.id, kept_as, his)):
        # Words that are a kept version of this note: a version put back, not his typing. It is written, then waits
        # like any change from outside Joyfillia, so an old version's lines never become his (brief 320).
        note = None
    if note is not None:
        _refuse_unseen(store, *note, his)
    yield
    if note is None:
        return
    notes, record, name = note
    try:
        if _on_disk(notes.folder / name)[1] != his:
            return  # written over in between: what is there now is not his words, and waits
        change = _read(store, notes, name, record, his)
        if not change.readable:
            return
        _take_in(store, notes.workspace.id, change, by_the_owner=True)
        refresh(store, notes.workspace.id, put_back=name)
    except Exception as error:
        note_problem(store.folder, agent=OWNER, operation="notes", error=error)


UNSEEN = "A note cannot hold a sign that does not show on screen; this change has {}. Write it in plain letters."


def _refuse_unseen(store: BrainStore, notes: Notes, record: _Record, name: str, his: bytes) -> None:
    """ValueError, before anything is written, when a line the Owner changed in a note holds a sign that does not
    show on screen (`shown.shows_as_is`; a tab passes). Said by kind and count, never quoted (brief 320)."""
    change = _read_lines(store, notes, name, record, his)
    unseen = [part for changed in change.lines for part in changed if not shown.shows_as_is(part, lines=True)]
    if unseen:
        raise ValueError(UNSEEN.format(shown.unseen_said("\n".join(unseen), lines=True)))


_ALIKE = 0.8


def _alike(before: str, after: str | None) -> bool:
    """Whether a line's new words are clearly the same Memory's, changed: four letters in five shared."""
    return after is not None and difflib.SequenceMatcher(None, before.casefold(), after.casefold()).ratio() >= _ALIKE
