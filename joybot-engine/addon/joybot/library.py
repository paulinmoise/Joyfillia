"""The Library (stage 4, phase 6): what a Library item is, reading the shelf, and adding an item to a
Workspace's folder.

The shelf is `<kind>/<id>/item.json` with the item's files under `files/` (the format is fixed in
`docs/plan/stage-4-plan.md`, "Names fixed now"). It is read failing closed: an item that cannot be
fully read and understood is left out, with the reason in the log. Nothing on the shelf is guessed at.

A skill is read by an Agent as instructions. So each skill folder the Library writes is recorded with
a hash of its paths and bytes, and a Workspace's folder is offered for trust (`trusted_folder`) only
while its skills are exactly what the Library wrote: the recorded skill folders and nothing else in
`.agents/skills`, each with its recorded hash, nothing in `.hermes/skills`, and no link anywhere in
them. The engine trusts a whole folder, not one skill; one changed or extra skill takes the folder
off every list at the next `trust`. `attach.py` writes the lists.

Trust is given at a Session's start and a skill is read later, so `skill_use.py` asks for `changed_skills` before each use.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sqlite3
import stat
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from . import attach
from . import folder as folder_rule
from . import library_state, secretscan, shown, system
from .books import SKILL_TOLD_KEY, Books
from .library_state import plain_folder, unlink_inside
from .order_names import follows
from .prompts import MAX_NAME, MAX_PROMPTS, MAX_WORDS, Prompts
from .skill_record import MAX_FILE, MAX_FILES, ChangedSkill, as_recorded, skill_digest
from .skill_record import digest_of as _digest_of
from .store import BrainStore
from .teams import HISTORY_STAYS

log = logging.getLogger(__name__)

KINDS = ("skill", "starter-kit", "design-pack", "guided", "prompt")
FIELDS = frozenset({"id", "kind", "name", "line", "adds", "skills", "prompts"})
GUIDED_FIELDS = FIELDS | {"steps", "instruction"}
SKILLS = (".agents", "skills")
"""Where a Workspace's skills go: `<folder>/.agents/skills/<skill>/`."""
SECOND_SKILLS = (".hermes", "skills")
"""The engine's second skills folder beside it, which a trusted folder also loads."""
TRUST_TAKEN = (
    'Skills in the folder of the Workspace "{workspace}" will no longer be used by {agent}: the folder had been '
    "trusted outside the Library, so Joyfillia took it off."
)
TRUST_TAKEN_UNREAD = (
    "A folder trusted for {agent}'s skills outside the Library could not be read, so Joyfillia took it off."
)
"""What the Owner reads in the Inbox for each trust entry taken off (review 202; the ledger)."""
DESIGN_PACK = "design-pack"
SHELF = "library"
"""The shelf's folder, inside the add-on's data folder (`installed_shelf`)."""

MAX_ITEM_JSON = 64 * 1024
MAX_PATH = 200
MAX_LINE = 300
MAX_STEP = 300
MAX_INSTRUCTION = 2000
_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_NOT_FOR_A_KIT = {"brain", "brain notes", DESIGN_PACK}


def an_agent_follows(path: str) -> bool:
    """Whether a file an item adds at `path` (inside the Workspace's folder) is one an Agent reads as
    instructions: a skill's file, an instruction file by name, or a rule of `.cursor/rules`. The one rule for
    what "What it adds" shows whole before the press (review 133)."""
    folded = [part.casefold() for part in path.split("/")]
    return tuple(folded[:2]) in (SKILLS, SECOND_SKILLS) or follows(path)


def installed_shelf(root: Path) -> Path:
    """Where `install.py` puts the shelf: `<data folder>/joybot/library`."""
    return Path(root) / attach.ADDON_NAME / SHELF


# ── what an item is ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Item:
    id: str
    kind: str
    name: str
    line: str
    adds: tuple[str, ...]
    skills: tuple[str, ...]
    prompts: tuple[tuple[str, str], ...]
    steps: tuple[str, ...] = ()
    instruction: str | None = None
    folder: Path = field(default=Path(), compare=False, repr=False)

    def as_dict(self) -> dict:
        fields = {
            "id": self.id, "kind": self.kind, "name": self.name, "line": self.line, "adds": list(self.adds),
            "skills": list(self.skills), "prompts": [{"name": n, "words": w} for n, w in self.prompts],
        }
        if self.kind == "guided":
            fields.update(steps=list(self.steps), instruction=self.instruction)
        return fields

    def source(self, path: str) -> Path:
        return self.folder / "files" / path


@dataclass
class Shelf:
    items: dict[str, Item]
    left_out: list[tuple[str, str]]
    """(where on the shelf, why) for each thing that was not taken."""


class _LeftOut(Exception):
    pass


OWN_REASONS = frozenset({
    # Why an item is left out, only where the sentence is Joyfillia's own from end to end: one that names a
    # path, a field or a file of the item repeats the package's words, so it is not in this list (brief 166).
    "a path in adds is not a path", "item.json names a field twice", "item.json is not JSON in UTF-8",
    "files is not a plain folder", "a skill adds its SKILL.md, plain files only, and no other skill or prompt",
    "a starter kit may not write hidden folders, the notes or the design pack",
    "a design pack adds exactly one skill, with its SKILL.md", "a prompt item holds a prompt", "not a plain folder",
    "no plain item.json of at most 64 KB", "item.json is not an object",
    "its id is not its folder's name in small letters, digits and dashes", "its kind is not its kind folder",
    "adds, skills and prompts are lists", "a path is listed twice", "skills is not a list of skill ids",
    "a prompt is a name and words, nothing else", "more prompts than a Workspace keeps",
    "a guided Session has three to five steps", "its id is used twice",
})


class AskFirst(Exception):
    """This would take away something the Owner has: asked again with his yes, it does. `seen`: the hash of a skill
    that was changed since the Library wrote it, which the yes must bring back; None when none was."""

    asks: str | None = None
    """What the yes is about, where it is not the replacing of a design pack."""

    def __init__(self, question: str, seen: str | None = None) -> None:
        super().__init__(question)
        self.seen = seen


class NoHistory(AskFirst):
    """The item brings a skill and the folder keeps no history yet. What is read is for a caller that cannot ask; the
    screens have their own question, which says what is saved."""

    asks = "history"

    def __init__(self) -> None:
        super().__init__("This folder has no history yet. Add this from the Library, which says first that Joyfillia "
                         "starts one and saves what is in the folder.")


_THERE_ALREADY = 'There is already a skill called "{name}" in this folder. It was left as it is.'
_DID_NOT_WORK = "That didn't work. Try again."


def _another_there(base: Path, name: str, files: dict[str, bytes], recorded: dict[str, tuple[str, str]]) -> bool:
    """Whether a skill of that name is in the folder already that is another one, or one the Library wrote."""
    where = base.joinpath(*SKILLS, name)
    return os.path.lexists(where) and (name in recorded or not as_recorded(where, _digest_of(files), skill_digest(where)))


def _is_link(path: Path) -> bool:
    """A link, a junction or any other Windows reparse point: never followed by the Library."""
    return system.is_link(path)


def _text(value: Any, what: str, limit: int) -> str:
    """An item's words, as written: a person reads them, and a prompt or an instruction is sent to an Agent. So they
    hold nothing that does not show (`shown.shows_as_is`, lines allowed; review 358, finding 8)."""
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise _LeftOut(f"{what} is not words of at most {limit} characters")
    if not shown.shows_as_is(value, lines=True):
        raise _LeftOut(f"{what} holds a sign that does not show on screen")
    return value


def _path(value: Any) -> str:
    """A path in `adds`, if it is plainly a relative path inside, as Windows and Linux both read it: the
    one name rule, `secretscan.plain_path` (stage 7, phase 14a, review 133), within MAX_PATH. The refusal is logged,
    so it never repeats the path."""
    if not isinstance(value, str) or not value or len(value) > MAX_PATH:
        raise _LeftOut("a path in adds is not a path")
    if value.startswith(("/", "~")):
        raise _LeftOut("a path in adds is a whole path, not one inside the item")
    try:
        secretscan.plain_path(value)
    except ValueError as why:
        raise _LeftOut(f"a path in adds is not plain: {why}") from None
    return value


def _strict_json(data: bytes) -> Any:
    def no_twice(pairs: list[tuple[str, Any]]) -> dict:
        keys = [key for key, _ in pairs]
        if len(set(keys)) != len(keys):
            raise _LeftOut("item.json names a field twice")
        return dict(pairs)

    def no_constant(name: str) -> Any:
        raise _LeftOut(f"item.json holds {name}")

    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=no_twice, parse_constant=no_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise _LeftOut("item.json is not JSON in UTF-8") from None


def _files_on_disk(files: Path) -> list[str]:
    """Every file under `files/`, as paths from it. Left out for a link, a special file or too much."""
    if not os.path.lexists(files):
        return []
    if _is_link(files) or not files.is_dir():
        raise _LeftOut("files is not a plain folder")
    found: list[str] = []
    for here, folders, names in os.walk(files, followlinks=False):
        for name in folders + names:
            whole = Path(here) / name
            if _is_link(whole):
                raise _LeftOut(f"{whole.relative_to(files).as_posix()} is a link")
        for name in names:
            whole = Path(here) / name
            about = os.lstat(whole)
            if not stat.S_ISREG(about.st_mode) or about.st_size > MAX_FILE:
                raise _LeftOut(f"{whole.relative_to(files).as_posix()} is not a plain file of at most {MAX_FILE} bytes")
            found.append(whole.relative_to(files).as_posix())
        if len(found) > MAX_FILES:
            raise _LeftOut(f"more than {MAX_FILES} files")
    return found


def _pack_skill(path: str) -> str | None:
    """The skill folder a design-pack path is in (`.agents/skills/<skill>/...`), or None."""
    parts = path.split("/")
    if len(parts) >= 4 and tuple(parts[:2]) == SKILLS:
        return parts[2]
    return None


def _check_kind(kind: str, adds: list[str], skills: list[str], prompts: list) -> None:
    """What each kind may add, and where in the Workspace's folder."""
    dotted = [p for p in adds if any(part.startswith(".") for part in p.split("/"))]
    if kind == "skill":
        if "SKILL.md" not in adds or dotted or skills or prompts:
            raise _LeftOut("a skill adds its SKILL.md, plain files only, and no other skill or prompt")
    elif kind == "starter-kit":
        if dotted or any(p.split("/")[0].lower() in _NOT_FOR_A_KIT for p in adds):
            raise _LeftOut("a starter kit may not write hidden folders, the notes or the design pack")
    elif kind == "design-pack":
        skill_folders = {_pack_skill(p) for p in adds if _pack_skill(p)}
        for path in adds:
            pack_skill = _pack_skill(path)
            in_pack = path.startswith(DESIGN_PACK + "/") and not any(part.startswith(".") for part in path.split("/"))
            if not in_pack and not (pack_skill and _ID.fullmatch(pack_skill) and not any(
                    part.startswith(".") for part in path.split("/")[3:])):
                raise _LeftOut(f"a design pack writes only {DESIGN_PACK}/ and its skill, not {path!r}")
        if len(skill_folders) != 1 or f".agents/skills/{next(iter(skill_folders))}/SKILL.md" not in adds:
            raise _LeftOut("a design pack adds exactly one skill, with its SKILL.md")
    elif adds or skills:
        raise _LeftOut(f"a {kind} adds no files and no skills")
    if kind == "prompt" and not prompts:
        raise _LeftOut("a prompt item holds a prompt")


def _read_item(kind: str, where: Path) -> Item:
    if _is_link(where) or not where.is_dir():
        raise _LeftOut("not a plain folder")
    item_json = where / "item.json"
    if _is_link(item_json) or not item_json.is_file() or item_json.stat().st_size > MAX_ITEM_JSON:
        raise _LeftOut("no plain item.json of at most 64 KB")
    data = _strict_json(item_json.read_bytes())
    if not isinstance(data, dict):
        raise _LeftOut("item.json is not an object")
    wanted = GUIDED_FIELDS if kind == "guided" else FIELDS
    if set(data) != wanted:
        unknown, missing = sorted(set(data) - wanted), sorted(wanted - set(data))
        raise _LeftOut(f"fields not in the format: {unknown}, missing: {missing}")
    ident = data["id"]
    if not isinstance(ident, str) or not _ID.fullmatch(ident) or len(ident) > 60 or ident != where.name:
        raise _LeftOut("its id is not its folder's name in small letters, digits and dashes")
    if data["kind"] != kind:
        raise _LeftOut("its kind is not its kind folder")
    name, line = _text(data["name"], "name", MAX_NAME), _text(data["line"], "line", MAX_LINE)
    adds, skills, prompts = data["adds"], data["skills"], data["prompts"]
    if not isinstance(adds, list) or not isinstance(skills, list) or not isinstance(prompts, list):
        raise _LeftOut("adds, skills and prompts are lists")
    adds = [_path(p) for p in adds]
    if len({p.lower() for p in adds}) != len(adds):
        raise _LeftOut("a path is listed twice")
    if not all(isinstance(s, str) and _ID.fullmatch(s) for s in skills) or len(set(skills)) != len(skills):
        raise _LeftOut("skills is not a list of skill ids")
    kept_prompts = []
    for prompt in prompts:
        if not isinstance(prompt, dict) or set(prompt) != {"name", "words"}:
            raise _LeftOut("a prompt is a name and words, nothing else")
        kept_prompts.append((_text(prompt["name"], "a prompt's name", MAX_NAME), _text(prompt["words"], "a prompt's words", MAX_WORDS)))
    if len(kept_prompts) > MAX_PROMPTS:
        raise _LeftOut("more prompts than a Workspace keeps")
    _check_kind(kind, adds, skills, prompts)
    on_disk = _files_on_disk(where / "files")
    if sorted(on_disk) != sorted(adds):
        missing, unlisted = sorted(set(adds) - set(on_disk)), sorted(set(on_disk) - set(adds))
        raise _LeftOut(f"files missing: {missing}, files not listed: {unlisted}")
    steps: tuple[str, ...] = ()
    instruction = None
    if kind == "guided":
        if not isinstance(data["steps"], list) or not 3 <= len(data["steps"]) <= 5:
            raise _LeftOut("a guided Session has three to five steps")
        steps = tuple(_text(step, "a step", MAX_STEP) for step in data["steps"])
        instruction = _text(data["instruction"], "the instruction", MAX_INSTRUCTION - 1)
    return Item(ident, kind, name, line, tuple(adds), tuple(skills), tuple(kept_prompts), steps, instruction, where)


def read_shelf(shelf: Path) -> Shelf:
    """Every item on the shelf that is whole and fits the format. Anything else is left out and logged."""
    items: dict[str, Item] = {}
    left_out: list[tuple[str, str]] = []

    def leave_out(where: str, why: str) -> None:
        left_out.append((where, why))
        log.warning("Library: %s left out: %s", where, why)

    shelf = Path(shelf)
    if _is_link(shelf) or not shelf.is_dir():
        leave_out("the shelf", "it is not there")
        return Shelf({}, left_out)
    taken_twice: set[str] = set()
    for kind_folder in sorted(shelf.iterdir()):
        if kind_folder.name not in KINDS or _is_link(kind_folder) or not kind_folder.is_dir():
            leave_out(kind_folder.name, "not a kind of Library item")
            continue
        for where in sorted(kind_folder.iterdir()):
            label = f"{kind_folder.name}/{where.name}"
            try:
                item = _read_item(kind_folder.name, where)
            except (_LeftOut, OSError) as why:
                # The system's own words name the whole path: only its kind is kept.
                leave_out(label, str(why) if isinstance(why, _LeftOut) else type(why).__name__)
                continue
            if item.id in items or item.id in taken_twice:
                taken_twice.add(item.id)
                leave_out(label, "its id is used twice")
                continue
            items[item.id] = item
    for ident in taken_twice:
        items.pop(ident, None)
    for ident, item in list(items.items()):
        missing = [s for s in item.skills if items.get(s) is None or items[s].kind != "skill"]
        if missing:
            del items[ident]
            leave_out(f"{item.kind}/{ident}", f"it names skills not on the shelf: {missing}")
    return Shelf(items, left_out)


# ── the hash of a skill ──────────────────────────────────────────────────────


def _checked_digest(workspace_id: int) -> Callable[[Path], str | None]:
    """`skill_digest` for that Workspace's skills, with anything not understood said, by the Workspace's number and
    never a path: the skill is then not trusted."""
    def checked(skill: Path) -> str | None:
        try:
            return skill_digest(skill)
        except Exception as error:
            log.warning("Library: a skill of Workspace %d could not be checked (%s): not trusted",
                        workspace_id, type(error).__name__)
            return None
    return checked


_CHANGED_WHILE_ADDED = "A skill changed in the folder while it was being added, so it was taken out again. Nothing was recorded."


# ── one trust update at a time ───────────────────────────────────────────────

TRUST_LOCK = "library-trust.lock"
TRUST_LOCK_WAIT_S = 30.0


@contextmanager
def _trust_lock(root: Path) -> Iterator[None]:
    """Hold `<data folder>/joybot/library-trust.lock` for one check and write of the trust lists, across
    every process of the engine. Not taken within TRUST_LOCK_WAIT_S: TimeoutError (the session's start
    then takes the Library off its Agent)."""
    folder = Path(root) / attach.ADDON_NAME
    folder.mkdir(parents=True, exist_ok=True)
    handle = os.open(folder / TRUST_LOCK, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
    try:
        deadline = time.monotonic() + TRUST_LOCK_WAIT_S
        while True:
            if system.try_lock(handle):
                break
            if time.monotonic() > deadline:
                raise TimeoutError("the Library's trust lock is held")
            time.sleep(0.05)
        try:
            yield
        finally:
            system.unlock(handle)
    finally:
        os.close(handle)


# ── writing into a Workspace's folder ────────────────────────────────────────


def _held_by(entry: object, places: list[tuple[str, str]]) -> str | None:
    """The name of the Workspace whose folder a trust entry is, or is in, read as the engine reads it (`~` and
    variables filled, links followed); "" for an entry that cannot be read that way (not a whole path, a NUL),
    which the engine resolves from wherever it runs. None for an entry outside every Workspace."""
    if not isinstance(entry, str) or not entry.strip() or "\x00" in entry:
        return ""
    filled = os.path.expanduser(os.path.expandvars(entry.strip()))
    if not os.path.isabs(filled):
        return ""
    try:
        real = os.path.realpath(filled)
    except (OSError, ValueError):
        return ""
    for name, folder in places:
        if folder_rule.inside(real, folder):
            return name
    return None


def _write_new(base: Path, path: str, data: bytes) -> bool:
    """Write a file that is not there yet. False, and nothing written, when it is there or the way
    to it is not a plain folder inside `base`. A file that exists is never replaced."""
    *parents, name = path.split("/")
    where = plain_folder(base, parents, make=True)
    if where is None:
        return False
    try:
        handle = system.open_new(where / name)
    except FileExistsError:
        return False
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    return True


@dataclass
class Added:
    item_id: str
    copied: list[str] = field(default_factory=list)
    """Paths in the Workspace's folder written now."""
    skipped: list[str] = field(default_factory=list)
    """Paths left alone because something is there already, or the way to them is not plain."""
    skills: list[str] = field(default_factory=list)
    """Skill folders written into `.agents/skills`."""
    prompts: list[str] = field(default_factory=list)
    """Names of the prompts saved."""
    replaced: str | None = None
    """The design pack this one replaced."""
    kept: list[str] = field(default_factory=list)
    """Files of a design pack before this one left in place: changed since the Library wrote them, or in the two
    lists below."""
    yours: list[str] = field(default_factory=list)
    """Those of `kept` that were there before that pack: the Library never wrote them."""
    stuck: list[str] = field(default_factory=list)
    """Those of `kept` that nobody changed and that could not be deleted."""
    left: str | None = None
    """Where what is left of the replaced pack's skill is, when it could not be deleted whole."""
    already: bool = False
    history: bool = False
    """Whether the folder's history was started for it, with a first save."""

    def as_dict(self) -> dict:
        return asdict(self)


class Library:
    """The shelf, and what of it is added to which Workspace."""

    def __init__(self, store: BrainStore, shelf: Shelf) -> None:
        self._store = store
        self.shelf = shelf

    # ── reading ──

    def item(self, item_id: str) -> Item:
        found = self.shelf.items.get(item_id) if isinstance(item_id, str) else None
        if found is None:
            raise LookupError("That is not on the Library's shelf.")
        return found

    def added(self, workspace_id: int) -> list[str]:
        """The ids of the items added to that Workspace, in order of id. A prompt item whose saved prompt the person
        deleted since is not one of them: "Add" saves it again."""
        marked = self._marked(workspace_id)
        gone = self._gone_prompts(workspace_id, marked)
        return [ident for ident in marked if ident not in gone]

    def _marked(self, workspace_id: int) -> list[str]:
        """The ids marked "Added" in the store."""
        rows = self._store.read("SELECT item_id FROM library_added WHERE workspace_id = ? ORDER BY item_id", (workspace_id,))
        return [row[0] for row in rows]

    def _saved_words(self, workspace_id: int) -> set[str]:
        return {prompt.words for prompt in Prompts(self._store).prompts(workspace_id)}

    def _gone_prompts(self, workspace_id: int, marked: list[str]) -> set[str]:
        return library_state.prompts_gone(marked, self.shelf.items, self._saved_words(workspace_id))

    def _skills(self, workspace_id: int) -> dict[str, tuple[str, str]]:
        """The skill folders the Library wrote there: name to (item, hash)."""
        rows = self._store.read("SELECT skill, item_id, digest FROM library_skills WHERE workspace_id = ?", (workspace_id,))
        return {skill: (item, digest) for skill, item, digest in rows}

    def _folder(self, workspace_id: int) -> Path:
        for workspace in self._store.workspaces():
            if workspace.id == workspace_id:
                if not workspace.folder or not Path(workspace.folder).is_dir():
                    raise ValueError("This Workspace has no folder to add to.")
                return Path(workspace.folder).resolve()
        raise LookupError(f"There is no Workspace {workspace_id}.")

    # ── trust ──

    def trusted_folder(self, workspace_id: int) -> str | None:
        """That Workspace's folder, as the trust list names it, when its skills are exactly what the
        Library wrote. None otherwise, and whenever anything about it cannot be read."""
        recorded = self._skills(workspace_id)
        if not recorded:
            return None
        try:
            base = self._folder(workspace_id)
        except (ValueError, LookupError):
            return None
        return str(base) if self._reading(workspace_id, base, recorded).trusted else None

    def _reading(self, workspace_id: int, base: Path, recorded: dict[str, tuple[str, str]]) -> library_state.Reading:
        """The one reading of a Workspace's skills: what is trusted and what the shelf says both come from it."""
        return library_state.read(base, {name: digest for name, (_, digest) in recorded.items()},
                                  _checked_digest(workspace_id), places=(SKILLS, SECOND_SKILLS))

    def states(self, workspace_id: int) -> dict[str, dict]:
        """For each item marked added to that Workspace, who uses its skill or why nobody does, and whether its saved
        prompt is gone (`library_state`)."""
        recorded = self._skills(workspace_id)
        members = next((w.member_ids for w in self._store.workspaces() if w.id == workspace_id), ())
        try:
            base = self._folder(workspace_id)
        except (ValueError, LookupError):
            base = None
        marked = self._marked(workspace_id)
        return library_state.states(
            marked, {name: owner for name, (owner, _) in recorded.items()},
            self._reading(workspace_id, base, recorded) if base is not None else None, self.shelf.items, tuple(members),
            history=library_state.why_no_history(base) if base is not None else None,
            gone_prompts=self._gone_prompts(workspace_id, marked), skills_at=SKILLS)

    def why_no_history(self, workspace_id: int) -> str | None:
        """Why that Workspace's folder keeps no history (`library_state`); None when it does, or is not there."""
        try:
            return library_state.why_no_history(self._folder(workspace_id))
        except (ValueError, LookupError):
            return None

    def changed_skills(self) -> list[ChangedSkill]:
        """Every skill the Library recorded, in any Workspace's folder, that is not there as recorded."""
        return [one for one, sound in self._recorded_skills() if not sound]

    def sound_skills(self) -> list[Path]:
        """The folder of every skill that is there as recorded."""
        return [one.where for one, sound in self._recorded_skills() if sound]

    def _recorded_skills(self) -> list[tuple[ChangedSkill, bool]]:
        """Every skill recorded in any Workspace, and whether it is there as recorded."""
        found = []
        for workspace in self._store.workspaces():
            recorded = self._skills(workspace.id)
            base = Path(os.path.realpath(workspace.folder or ""))
            now = self._reading(workspace.id, base, recorded).skills if recorded and workspace.folder else {}
            found += [(ChangedSkill(workspace.id, workspace.name, name, digest, base.joinpath(*SKILLS, name)),
                       now.get(name) == library_state.SAME) for name, (_, digest) in recorded.items()]
        return found

    def trust_by_agent(self) -> dict[str, list[str]]:
        """For each Agent, the Workspace folders it may trust for skills: those of the Workspaces it is
        a Member of that have only the Library's skills, unchanged."""
        wanted: dict[str, list[str]] = {}
        for workspace in self._store.workspaces():
            try:
                folder = self.trusted_folder(workspace.id)
            except Exception as error:  # one Workspace that cannot be checked costs only its own trust
                log.warning("Library: Workspace %d could not be checked (%s): not trusted", workspace.id, type(error).__name__)
                folder = None
            if folder is None:
                continue
            for member in workspace.member_ids:
                wanted.setdefault(member, []).append(folder)
        return wanted

    def trust(self, root: Path) -> attach.TrustReport:
        """Write each Agent's trust list from `trust_by_agent`. Call after anything that can change it.
        Checking and writing are one step under `_trust_lock`: two Agents starting at once cannot write
        back what the first checked before a skill changed."""
        with _trust_lock(Path(root)):
            wanted = self.trust_by_agent()
            report = attach.write_library_trust(Path(root), wanted)
            # Brief 196: a Workspace's folder put on a list by anything but the Library comes off.
            places = self._workspace_places()
            taken = attach.take_off_held(Path(root), wanted, lambda entry: _held_by(entry, places) is not None)
        report.failed += [one for one in taken.failed if one not in report.failed]
        report.changed += [agent for agent in taken.changed if agent not in report.changed]
        report.taken = taken.taken
        for agent, entries in taken.taken.items():
            for entry in entries:  # named by the Workspace, never by its path (review 191, note 11)
                name = _held_by(entry, places)
                log.warning("Library: %s was on %s's trusted skills folders, put there by something other than the "
                            "Library; taken off", f'a folder of the Workspace "{name}"' if name else "an entry that "
                            "is not a whole path", agent)
                self._tell_owner(agent, name)
        return report

    def _tell_owner(self, agent: str, name: str | None) -> None:
        """Once for each entry taken off, in the Inbox (the ledger, review 202): an entry comes off once, so it is
        told once. A note that cannot be written is logged; the entry stays off."""
        from .inbox import Inbox

        line = (TRUST_TAKEN.format(workspace=name, agent=agent) if name
                else TRUST_TAKEN_UNREAD.format(agent=agent))
        try:
            Inbox(self._store).add_note("skills", line, agent=agent)
        except Exception as error:
            log.warning("Library: the Owner could not be told in the Inbox: %s", type(error).__name__)

    def _workspace_places(self) -> list[tuple[str, str]]:
        """(name, where its folder really is) of every Workspace with a folder."""
        return [(workspace.name, os.path.realpath(workspace.folder)) for workspace in self._store.workspaces()
                if workspace.folder]

    # ── adding ──

    def add(self, workspace_id: int, item_id: str, *, replace: bool | str = False,
            first_save: Callable[[], bool] | None = None) -> Added:
        """Add an item to a Workspace's folder. Refused in words (ValueError) before anything is written
        when it cannot be added whole; `AskFirst` for a second design pack, until `replace`: True, or the hash the
        question showed (`AskFirst.seen`) when the first pack's skill was changed.

        An item that brings a skill needs a folder that keeps a history, for the engine looks for skills only there.
        Where one can be started, `NoHistory` until `first_save`, which the caller hands in only with the person's yes:
        it starts one with a first save and says whether it did (brief 400)."""
        item = self.item(item_id)
        base = self._folder(workspace_id)
        if item.id in self.added(workspace_id):
            return Added(item.id, already=True)
        result = Added(item.id)
        old = self._pack_to_replace(workspace_id, item, replace)
        prompts = self._prompts_to_save(workspace_id, item)
        skills = self._skills_it_brings(workspace_id, item)
        recorded = self._skills(workspace_id)
        # A skill of another pack makes place first, so what stands in its way is known only then.
        lands = [old is not None or not _another_there(base, name, files, recorded) for name, files, _ in skills]
        if any(lands) and library_state.why_no_history(base) == "no-history":
            for (name, _, owner), free in zip(skills, lands, strict=True):
                if owner == item.id and not free:
                    raise ValueError(_THERE_ALREADY.format(name=name))
            if first_save is None:
                raise NoHistory
            try:
                result.history = bool(first_save())
            except ValueError as refused:
                raise ValueError(f"{refused} Nothing was added.") from None
        try:
            return self._put(workspace_id, base, item, skills, prompts, old, replace, result)
        except Exception as failed:
            if not result.history:
                raise
            if isinstance(failed, AskFirst):
                raise AskFirst(f"{failed} {HISTORY_STAYS}", failed.seen) from None
            if isinstance(failed, ValueError):
                raise ValueError(f"{failed} {HISTORY_STAYS}") from None
            # The system's own words name paths: only the kind is kept.
            log.warning("Library: an item could not be added after the first save: %s", type(failed).__name__)
            raise ValueError(f"{_DID_NOT_WORK} {HISTORY_STAYS}") from None

    def _pack_to_replace(self, workspace_id: int, item: Item, replace: bool | str) -> tuple[str, str] | None:
        """The id and name of the design pack this one takes the place of; asked about until the person's yes."""
        others = self._store.read(
            "SELECT item_id FROM library_added WHERE workspace_id = ? AND kind = 'design-pack' AND item_id != ?",
            (workspace_id, item.id),
        ) if item.kind == DESIGN_PACK else []
        if not others:
            return None
        old = others[0][0]
        name = self.shelf.items[old].name if old in self.shelf.items else old
        changed = self.states(workspace_id)[old]["seen"]
        if not replace or (changed is not None and replace != changed):
            raise AskFirst(
                f'This Workspace already has the design pack "{name}". Adding "{item.name}" replaces it.'
                + (" Its skill was changed after it was added, and the changes go too." if changed else ""), changed)
        return old, name

    def _prompts_to_save(self, workspace_id: int, item: Item) -> list[tuple[str, str]]:
        """The item's prompts that are not saved yet. Refused when they do not all fit."""
        now = Prompts(self._store).prompts(workspace_id)
        saved, kept = {(prompt.name, prompt.words) for prompt in now}, len(now)
        # Added again because a prompt of it was deleted: one still there under another name is not saved twice.
        there = self._saved_words(workspace_id) if item.id in self._marked(workspace_id) else set()
        prompts = [(name, words) for name, words in item.prompts
                   if (name.strip(), words.strip()) not in saved and words.strip() not in there]
        if kept + len(prompts) > MAX_PROMPTS:
            raise ValueError(
                f"This Workspace already has {kept} saved prompts and keeps at most {MAX_PROMPTS}. "
                "Delete some to add this."
            )
        return prompts

    def _skills_it_brings(self, workspace_id: int, item: Item) -> list[tuple[str, dict[str, bytes], str]]:
        """The skills it writes: (skill folder, its files as path in the skill folder to bytes, skill item)."""
        skills: list[tuple[str, dict[str, bytes], str]] = []
        if item.kind == "skill":
            skills.append((item.id, {p: item.source(p).read_bytes() for p in item.adds}, item.id))
        if item.kind == DESIGN_PACK:
            files = {"/".join(p.split("/")[3:]): item.source(p).read_bytes() for p in item.adds if _pack_skill(p)}
            skills.append((_pack_skill(next(p for p in item.adds if _pack_skill(p))), files, item.id))
        also = [self.shelf.items[s] for s in item.skills if s not in self.added(workspace_id)]
        return skills + [(skill.id, {p: skill.source(p).read_bytes() for p in skill.adds}, skill.id) for skill in also]

    def _put(self, workspace_id: int, base: Path, item: Item, skills: list[tuple[str, dict[str, bytes], str]],
             prompts: list[tuple[str, str]], old: tuple[str, str] | None, replace: bool | str, result: Added) -> Added:
        """Write the item into the folder and record it; `old`: the design pack that makes place first."""
        if old is not None:
            result.left = self._take_skill(workspace_id, base, old[0], replace if isinstance(replace, str) else None)
            self._forget(workspace_id, old[0])
            self._take_files(workspace_id, base, old[0], result)
            result.replaced = old[0]
        recorded = self._skills(workspace_id)
        # The hash recorded for each skill: of the bytes checked here, before they land (`_record`).
        hashes: dict[str, str] = {}
        wrote: list[str] = []
        for name, files, owner in skills:
            if os.path.lexists(base.joinpath(*SKILLS, name)):
                if _another_there(base, name, files, recorded):
                    if owner == item.id:
                        taken = f'The design pack "{old[1]}" was taken out. ' if old is not None else ""
                        raise ValueError(taken + _THERE_ALREADY.format(name=name))
                    result.skipped.append(f".agents/skills/{name}")
                    continue
            elif not self._write_skill(base, name, files):
                if owner == item.id:
                    if old is not None:
                        raise ValueError(
                            f'The design pack "{old[1]}" was taken out, but "{item.name}" could not be added: '
                            "the skills folder of this folder is not a plain folder."
                        )
                    raise ValueError("The skills folder of this folder is not a plain folder. Nothing was added.")
                result.skipped.append(f".agents/skills/{name}")
                continue
            else:
                wrote.append(name)
            hashes[name] = _digest_of(files)
            result.skills.append(name)
        self._copy_files(workspace_id, base, item, result)
        self._record(workspace_id, item, result, base, hashes, wrote)
        saver = Prompts(self._store)
        for name, words in prompts:
            saver.save(workspace_id, name, words)
            result.prompts.append(name)
        return result

    def _copy_files(self, workspace_id: int, base: Path, item: Item, result: Added) -> None:
        """Copy the item's files into the folder, none over one that is there. A design pack first takes the place
        of one that was taken off before."""
        for left in self._left_by_packs(workspace_id) if item.kind == DESIGN_PACK else ():
            self._take_files(workspace_id, base, left, result)
        for path in item.adds:
            if item.kind == "skill" or _pack_skill(path):
                continue
            target = str(base / path)
            if folder_rule.in_notes(target, str(base)) or folder_rule.in_skills(target, str(base)) or folder_rule.in_history(target, str(base)):
                result.skipped.append(path)
            elif _write_new(base, path, item.source(path).read_bytes()):
                result.copied.append(path)
            else:
                result.skipped.append(path)

    def _write_skill(self, base: Path, name: str, files: dict[str, bytes]) -> bool:
        """Write a skill folder whole or not at all: made beside, checked, then moved into place."""
        skills = plain_folder(base, list(SKILLS), make=True)
        if skills is None:
            return False
        fresh = skills / f".{name}.new-{uuid.uuid4().hex[:8]}"
        fresh.mkdir()
        try:
            for path, data in files.items():
                if not _write_new(fresh, path, data):
                    raise OSError("a skill's file could not be written")
            if skill_digest(fresh) != _digest_of(files):
                raise OSError("a skill was not written as it is on the shelf")
            os.rename(fresh, skills / name)
        except BaseException:
            system.remove_tree(fresh)
            raise
        return True

    def _record(
        self, workspace_id: int, item: Item, result: Added, base: Path, hashes: dict[str, str], wrote: list[str]
    ) -> None:
        """Record what was added. A skill's hash is the one of the bytes the Library checked and wrote
        (`hashes`), never read back from the folder, where an Agent can write. What is on disk now is
        compared with it: any difference refuses the whole add, and the skills written by it are taken
        out again, so a write between landing and recording is never certified as the Library's."""
        if any(skill_digest(base.joinpath(*SKILLS, name)) != hashes[name] for name in result.skills):
            skills = plain_folder(base, list(SKILLS), make=False)
            for name in wrote:
                if skills is not None and os.path.lexists(skills / name):
                    system.remove_tree(skills / name)
            raise ValueError(_CHANGED_WHILE_ADDED)
        now = self._store._now()
        digests = {name: hashes[name] for name in result.skills}
        owners = {name: (item.id if item.kind == "design-pack" or name == item.id else name) for name in result.skills}
        kinds = {item.id: item.kind, **{name: "skill" for name in result.skills if owners[name] == name}}
        copied = {path: _file_digest(base, path) for path in result.copied}

        def work(db: sqlite3.Connection) -> None:
            for ident, kind in kinds.items():
                db.execute(
                    "INSERT OR REPLACE INTO library_added (workspace_id, item_id, kind, added_at) VALUES (?, ?, ?, ?)",
                    (workspace_id, ident, kind, now),
                )
            for name, digest in digests.items():
                db.execute(
                    "INSERT OR REPLACE INTO library_skills (workspace_id, skill, item_id, digest, added_at) VALUES (?, ?, ?, ?, ?)",
                    (workspace_id, name, owners[name], digest, now),
                )
            for path, digest in copied.items():
                if digest is not None:
                    db.execute(
                        "INSERT OR REPLACE INTO library_files (workspace_id, item_id, path, digest) VALUES (?, ?, ?, ?)",
                        (workspace_id, item.id, path, digest),
                    )

        self._store.write(work)

    # ── removing ──

    def remove(self, workspace_id: int, item_id: str, *, seen: str | None = None) -> str | None:
        """Take an item off a Workspace. A skill's folder is removed (a design pack's skill too); a kit's
        files, a pack's files and saved prompts are the Owner's now and stay. A skill changed since the Library
        wrote it is asked about (`AskFirst`) until `seen` is its hash. The answer: the place of what is left of
        the folder when it could not be deleted whole (`library_state.take_away`)."""
        if item_id not in self._marked(workspace_id):
            raise LookupError("That is not added to this Workspace.")
        try:
            base = self._folder(workspace_id)
        except ValueError:
            raise ValueError("This Workspace's folder cannot be found. Nothing was removed.") from None
        left = self._take_skill(workspace_id, base, item_id, seen)
        self._forget(workspace_id, item_id)
        return left

    def _take_skill(self, workspace_id: int, base: Path, item_id: str, seen: str | None) -> str | None:
        """Take the item's own skill folder away, when it has one, and nothing else of it."""
        for name, (owner, wrote) in self._skills(workspace_id).items():
            if owner == item_id:
                try:
                    return library_state.take_away(
                        base, SKILLS, name, _checked_digest(workspace_id), wrote=wrote, seen=seen)
                except library_state.Changed as changed:
                    raise AskFirst("This skill was changed after it was added. Nothing was removed.", changed.now) from None
        return None

    def _take_files(self, workspace_id: int, base: Path, item_id: str, result: Added) -> None:
        """Remove the files the Library wrote for a design pack, each only while its bytes are what was written.
        The rest stay and are named in `result`, and the pack is not spoken of again."""
        written = dict(self._store.read(
            "SELECT path, digest FROM library_files WHERE workspace_id = ? AND item_id = ?", (workspace_id, item_id)
        ))
        listed = self.shelf.items[item_id].adds if item_id in self.shelf.items else ()
        for path in sorted(set(written) | {p for p in listed if not _pack_skill(p)}):
            *parents, name = path.split("/")
            where = plain_folder(base, parents, make=False)
            if where is None or not os.path.lexists(where / name):
                continue
            same = path in written and not _is_link(where / name) and _file_digest(base, path) == written[path]
            if same and unlink_inside(base, parents, name):
                continue
            result.kept.append(path)
            if path not in written:
                result.yours.append(path)
            elif same:
                result.stuck.append(path)
        self._store.write(lambda db: db.execute(
            "DELETE FROM library_files WHERE workspace_id = ? AND item_id = ?", (workspace_id, item_id)))

    def _forget(self, workspace_id: int, item_id: str) -> None:
        """The item is no longer added. A kit's files are the Owner's from now on. Which files of a design pack the
        Library wrote is still known, so the next pack replaces those nobody changed (`_left_by_packs`)."""
        skills = [name for name, (owner, _) in self._skills(workspace_id).items() if owner == item_id]

        def work(db: sqlite3.Connection) -> None:
            db.execute("DELETE FROM library_files WHERE workspace_id = ? AND item_id = ? AND item_id NOT IN "
                       "(SELECT item_id FROM library_added WHERE workspace_id = ? AND kind = 'design-pack')",
                       (workspace_id, item_id, workspace_id))
            db.execute("DELETE FROM library_skills WHERE workspace_id = ? AND item_id = ?", (workspace_id, item_id))
            db.execute("DELETE FROM library_added WHERE workspace_id = ? AND item_id = ?", (workspace_id, item_id))

        self._store.write(work)
        for name in skills:  # added again and changed again, the Owner is told again (`skill_use.py`)
            Books(self._store).set_setting(SKILL_TOLD_KEY.format(workspace=workspace_id, skill=name), None)

    def _left_by_packs(self, workspace_id: int) -> list[str]:
        """The design packs taken off that Workspace whose files are still known."""
        rows = self._store.read(
            "SELECT DISTINCT item_id FROM library_files WHERE workspace_id = ? AND item_id NOT IN "
            "(SELECT item_id FROM library_added WHERE workspace_id = ?) ORDER BY item_id", (workspace_id, workspace_id))
        return [row[0] for row in rows]


def _file_digest(base: Path, path: str) -> str | None:
    """SHA-256 of a plain file in the folder, never through a link. None when it is not one."""
    *parents, name = path.split("/")
    where = plain_folder(base, parents, make=False)
    if where is None or _is_link(where / name) or not (where / name).is_file():
        return None
    try:
        return hashlib.sha256((where / name).read_bytes()).hexdigest()
    except OSError:
        return None


def trust_at_start(store: BrainStore | None, root: Path, agent: str, home: Path | None) -> None:
    """Check trust when it is used: at the start of each Agent's session, every Agent's list is written
    again from what is on disk now (a skill changed by a program the guard never saw comes off). When
    the check cannot run, or this Agent's list could not be written, the Library's entries are taken off
    this Agent's list (`home`, the folder its session started in): it fails closed. Never raises; the
    Agent starts either way."""
    try:
        if store is None:
            raise OSError("the Brain could not be opened")
        report = Library(store, Shelf({}, [])).trust(root)
        if not any(failure.get("agent") == agent for failure in report.failed):
            return
    except Exception as error:
        log.warning("Library: the trust check at session start did not run: %s", type(error).__name__)
    if home is None:
        return
    try:
        attach.edit_settings(Path(home), lambda settings: attach.library_trust(settings, []))
    except Exception as error:
        log.warning("Library: the Library's entries could not be taken off %s's list: %s", agent, type(error).__name__)
