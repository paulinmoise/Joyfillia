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
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import history
from .access import CHIEF_OF_STAFF
from .store import MAX_PAGE, BrainStore, Memory, Workspace, note_problem

MARKER = ".joyfillia-notes"
"""The file that marks a notes folder as Joyfillia's."""
FOLDER_NAMES = ("brain", "Brain notes")
"""Where the notes go, in this order: the second only where a `brain` of the Owner's own is there."""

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


# ── page names ───────────────────────────────────────────────────────────────


def page_name(asked: object) -> str:
    """The page `asked` names, made safe for a Windows file name. '' means Notes.

    No `/ \\ : * ? " < > |` (nor the brackets, `#` and `^` that break a link), no dots or spaces at
    either end (so no `..` and no hidden file), no name Windows keeps for a device. A fixed page is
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
    if name.split(".")[0].strip().upper() in _RESERVED:
        name = name[: MAX_PAGE_NAME - 5].strip(". ") + " page"
    return name


def page_for(store: BrainStore, workspace_id: int, asked: object) -> str:
    """The page a new Memory of that Workspace goes on when `asked` is named: a topic page it already
    has, in the spelling it has, or a new one while it has fewer than MAX_TOPICS. Otherwise Notes ('')."""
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


def line(memory: Memory, names: Mapping[str, str]) -> str:
    """One Memory as one line of a page, whatever it contains: a line break in it would read as another."""
    return f"- {' '.join(memory.text.split())} · {who_label(memory, names)} · {day_label(memory)}"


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
    """The notes folder of a Workspace's folder: one already marked as Joyfillia's, or the first name
    nothing has taken. None when both are the Owner's, or when the one found leads outside the folder."""
    if not folder or not os.path.isdir(folder):
        return None
    top = Path(folder)
    found = next((top / name for name in FOLDER_NAMES if (top / name / MARKER).is_file()), None)
    if found is None:
        found = next((top / name for name in FOLDER_NAMES if not os.path.lexists(top / name)), None)
    if found is None:
        return None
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


def refresh(store: BrainStore, workspace_id: int) -> list[str] | None:
    """Write a Workspace's notes again. The names of the files written or taken away; None when the
    Workspace has no folder or no notes folder may be made in it."""
    notes = notes_of(store, workspace_id)
    if notes.folder is None:
        return None
    try:
        # Before the first note is there, so no save and no wall of workers ever sees one.
        history.keep_out(notes.workspace.folder, notes.folder.name)
    except ValueError:
        pass  # a folder inside a larger history, which is not Joyfillia's to change
    notes.folder.mkdir(exist_ok=True)
    changed = _write(notes.folder, {MARKER: _MARKER_TEXT, **notes.files})
    return changed + _take_away_old(notes.folder, notes.files)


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
        beside = where / f".{path.name}.{os.getpid()}.tmp"
        try:
            with open(beside, "wb") as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            os.replace(beside, path)
        except BaseException:
            try:
                os.unlink(beside)
            except OSError:
                pass
            raise
        written.append(path.name)
    return written


def _take_away_old(where: Path, files: Mapping[str, str]) -> list[str]:
    """Take away a page Joyfillia wrote that is no longer a page (a topic with no Memory left). A file
    that does not start as Joyfillia writes a page is the Owner's, and is left alone."""
    taken = []
    for entry in where.iterdir():
        if entry.suffix != ".md" or entry.name in files or not entry.is_file() or entry.is_symlink():
            continue
        try:
            head = entry.read_text(encoding="utf-8").splitlines()[:3]
        except (OSError, UnicodeDecodeError):
            continue
        if len(head) == 3 and head[0] == f"# {entry.stem}" and head[1] == "" and head[2].startswith("Written by Joyfillia from "):
            entry.unlink()
            taken.append(entry.name)
    return taken


def after_change(store: BrainStore, *workspace_ids: int | None, agent: str = "") -> None:
    """The doors that change a Memory call this after the change, with the Workspaces it touched. It
    never raises: a note that cannot be written must not cost a Memory. The problem is noted instead."""
    for workspace_id in dict.fromkeys(ident for ident in workspace_ids if ident is not None):
        try:
            refresh(store, workspace_id)
        except Exception as error:
            note_problem(store.folder, agent=agent, operation="notes", error=error)
