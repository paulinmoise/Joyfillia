"""The nightly tidy-up: which Memories are copies of each other, and what is only asked of the Owner.

No model reads the Brain, so a copy is found by its words alone:

- Exact copies (the same words once case, spaces and punctuation are set aside) inside one layer and
  one Workspace are merged: the Owner's own version is kept, otherwise the oldest; the others are
  deleted for real.
- Two Memories of one place that share most of their words are proposed ("Maybe the same"), never
  merged: "Orders before noon" and "Orders not before noon" differ by one word and mean the opposite.
- The same words in two or more Workspaces are proposed for Company memory, never moved: only the
  Owner moves a Memory there (`access.py`).

`plan` and `line` are pure, over a list of Memories. `run` is one night against the store; `last_night`,
`waiting` and `answer` are what the Owner's doors use.

`run` and `answer` are the only places the tidy-up changes Memories, and each ends by writing the notes
of the Workspaces it touched (`notes`), so no caller has to remember it. A note that cannot be written
never undoes or stops the change: it is noted in the Brain's problem log.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date

from . import notes
from .store import BrainStore, Memory, Workspace, note_problem, utc_now

_WORD = re.compile(r"[^\W_]+")


def words(text: str) -> tuple[str, ...]:
    """A Memory's words, with case, spaces and punctuation set aside."""
    return tuple(_WORD.findall(text.casefold()))


def _place(memory: Memory) -> tuple[str, int | None]:
    return (memory.layer, memory.workspace_id)


def _kept_first(memory: Memory) -> tuple:
    """The order in which copies are kept: the Owner's own hand first, then the oldest."""
    return (not memory.stated_by_owner, memory.recorded_at, memory.id)


def kept(copies: Iterable[Memory]) -> Memory:
    """Which of several copies stays."""
    return min(copies, key=_kept_first)


@dataclass(frozen=True)
class Merge:
    keep: Memory
    drop: tuple[Memory, ...]


@dataclass(frozen=True)
class Plan:
    merges: tuple[Merge, ...]
    maybe_same: tuple[tuple[Memory, Memory], ...]
    """Pairs in one place that share most of their words: to be asked, never merged."""
    seen_in_workspaces: tuple[tuple[Memory, ...], ...]
    """The same words in two or more Workspaces and not in Company memory, the one that would be kept
    first: to be asked, never moved."""


def _most_shared(one: frozenset[str], other: frozenset[str]) -> bool:
    """More than half the words of the longer of the two are in both."""
    return 2 * len(one & other) > max(len(one), len(other))


def plan(memories: Sequence[Memory]) -> Plan:
    """What the night would do with these Memories."""
    by_copy: dict[tuple, list[Memory]] = defaultdict(list)
    for memory in memories:
        said = words(memory.text)
        if said:
            by_copy[(_place(memory), said)].append(memory)
    merges, staying = [], []
    for copies in by_copy.values():
        keep = kept(copies)
        staying.append(keep)
        if len(copies) > 1:
            merges.append(Merge(keep, tuple(sorted((m for m in copies if m is not keep), key=_kept_first))))
    return Plan(
        merges=tuple(sorted(merges, key=lambda merge: merge.keep.id)),
        maybe_same=_maybe_same(staying),
        seen_in_workspaces=_seen_in_workspaces(staying),
    )


def _seen_in_workspaces(memories: Iterable[Memory]) -> tuple[tuple[Memory, ...], ...]:
    by_words: dict[tuple[str, ...], list[Memory]] = defaultdict(list)
    for memory in memories:
        by_words[words(memory.text)].append(memory)
    seen = []
    for same in by_words.values():
        if any(m.layer == "company" for m in same) or len({m.workspace_id for m in same}) < 2:
            continue
        seen.append(tuple(sorted(same, key=_kept_first)))
    return tuple(sorted(seen, key=lambda copies: copies[0].id))


def _maybe_same(memories: Iterable[Memory]) -> tuple[tuple[Memory, Memory], ...]:
    by_place: dict[tuple, list[tuple[Memory, frozenset[str]]]] = defaultdict(list)
    for memory in sorted(memories, key=lambda m: m.id):
        by_place[_place(memory)].append((memory, frozenset(words(memory.text))))
    pairs = []
    for here in by_place.values():
        for at, (one, one_words) in enumerate(here):
            for other, other_words in here[at + 1:]:
                if _most_shared(one_words, other_words):
                    pairs.append((one, other))
    return tuple(sorted(pairs, key=lambda pair: (pair[0].id, pair[1].id)))


def line(merged: int, proposed: int) -> str:
    """The one line a night leaves for the Brain screen."""
    parts = []
    if merged:
        parts.append(f"Merged {merged} {'copy' if merged == 1 else 'copies'}")
    if proposed:
        parts.append(f"{proposed} {'thing' if proposed == 1 else 'things'} to look at")
    return " · ".join(parts) or "Nothing to tidy"


# ── the night, against the store ─────────────────────────────────────────────
# What the night does with what `plan` found: the merges, the proposals kept for the Owner, every
# Workspace's notes written again, and the night's line. Kept in the tables of `store.py`.

SAME, COMPANY = "same", "company"
ANSWERS = {SAME: ("merge", "keep-both"), COMPANY: ("move", "leave")}
"""The Owner's answers to each kind: "Merge" or "Keep both"; "Move to Company memory" or "Leave it"."""


@dataclass(frozen=True)
class Night:
    night: str
    """The computer's local date the run counts for."""
    ran_at: str
    merged: int
    proposed: int
    line: str
    notes_failed: tuple[int, ...] = ()
    """Workspaces whose notes could not be written again by this run."""


@dataclass(frozen=True)
class Proposal:
    id: int
    kind: str
    """'same' (Maybe the same) or 'company' (Seen in 2 Workspaces)."""
    memories: tuple[Memory, ...]
    """As they are now, the one that would be kept first."""
    made_at: str


def _about(kind: str, copies: Sequence[Memory]) -> str:
    """What makes a proposal the same one from night to night, with none of the Memory's words."""
    if kind == SAME:
        return ",".join(str(i) for i in sorted(m.id for m in copies))
    return hashlib.sha256(" ".join(words(copies[0].text)).encode("utf-8")).hexdigest()


_THROUGH_NOTES = object()


def run(
    store: BrainStore,
    *,
    night: str | None = None,
    write_notes: Callable[[Workspace], object] | None | object = _THROUGH_NOTES,
) -> Night:
    """One night's tidy-up. A second run the same night finds nothing more and changes nothing.

    `night` is the local date it counts for (today when None). Every Workspace's notes are written
    again through `notes.refresh`; `write_notes` puts another writer of one Workspace in its place,
    and None writes none.
    """
    writer = (lambda workspace: notes.refresh(store, workspace.id)) if write_notes is _THROUGH_NOTES else write_notes
    night = date.fromisoformat(night).isoformat() if night else date.today().isoformat()
    found = plan(store.every_memory())
    merged = sum(store.delete_copies(merge.keep, merge.drop) for merge in found.merges)
    proposed = _keep_proposals(store, found)
    failed = []
    if callable(writer):
        for workspace in store.workspaces():
            try:
                writer(workspace)
            except Exception as error:  # one Workspace's folder must not stop the others or undo the night
                failed.append(workspace.id)
                note_problem(store.folder, agent="", operation="notes", error=error)
    return replace(_write_night(store, night, merged, proposed), notes_failed=tuple(failed))


def _keep_proposals(store: BrainStore, found: Plan) -> int:
    """Forget what waits on a Memory that is gone, then keep what this night found. How many are new."""
    asked = [(SAME, pair) for pair in found.maybe_same] + [(COMPANY, copies) for copies in found.seen_in_workspaces]
    now = utc_now()

    def work(db: sqlite3.Connection) -> int:
        there = {row[0] for row in db.execute("SELECT id FROM memories")}
        for ident, ids in db.execute("SELECT id, memory_ids FROM tidy_proposals WHERE answer IS NULL").fetchall():
            if not set(json.loads(ids)) <= there:
                db.execute("DELETE FROM tidy_proposals WHERE id = ?", (ident,))
        new = 0
        for kind, copies in asked:
            ids, about = json.dumps([m.id for m in copies]), _about(kind, copies)
            if db.execute("SELECT 1 FROM tidy_proposals WHERE kind = ? AND about = ?", (kind, about)).fetchone():
                db.execute(
                    "UPDATE tidy_proposals SET memory_ids = ? WHERE kind = ? AND about = ? AND answer IS NULL",
                    (ids, kind, about),
                )
            else:
                db.execute(
                    "INSERT INTO tidy_proposals (kind, about, memory_ids, made_at) VALUES (?, ?, ?, ?)",
                    (kind, about, ids, now),
                )
                new += 1
        return new

    return store.write(work)


_NIGHT = "night, ran_at, merged, proposed, line"


def _write_night(store: BrainStore, night: str, merged: int, proposed: int) -> Night:
    def work(db: sqlite3.Connection) -> None:
        row = db.execute("SELECT merged, proposed FROM tidy_nights WHERE night = ?", (night,)).fetchone()
        if row is not None and not merged and not proposed:
            return  # nothing more was done: the night's line stays as it was
        merged_in_all, proposed_in_all = (row or (0, 0))[0] + merged, (row or (0, 0))[1] + proposed
        db.execute(
            "INSERT INTO tidy_nights (night, ran_at, merged, proposed, line) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (night) DO UPDATE SET ran_at = excluded.ran_at, merged = excluded.merged,"
            " proposed = excluded.proposed, line = excluded.line",
            (night, utc_now(), merged_in_all, proposed_in_all, line(merged_in_all, proposed_in_all)),
        )

    store.write(work)
    return Night(*store.read(f"SELECT {_NIGHT} FROM tidy_nights WHERE night = ?", (night,))[0])


def last_night(store: BrainStore) -> Night | None:
    """The latest night the tidy-up ran, or None before its first."""
    rows = store.read(f"SELECT {_NIGHT} FROM tidy_nights ORDER BY night DESC LIMIT 1")
    return Night(*rows[0]) if rows else None


def waiting(store: BrainStore) -> list[Proposal]:
    """What waits for the Owner's answer, oldest first. One whose Memory is gone since is left out."""
    proposals = []
    for ident, kind, ids, made_at in store.read(
        "SELECT id, kind, memory_ids, made_at FROM tidy_proposals WHERE answer IS NULL ORDER BY id"
    ):
        memories = [store.get(i) for i in json.loads(ids)]
        if all(memories):
            proposals.append(Proposal(ident, kind, tuple(sorted(memories, key=_kept_first)), made_at))
    return proposals


def answer(store: BrainStore, proposal_id: int, given: str) -> None:
    """The Owner's answer to one proposal. Refused in words: ValueError, or LookupError when it is not there."""
    rows = store.read("SELECT kind, memory_ids, answer FROM tidy_proposals WHERE id = ?", (proposal_id,))
    if not rows:
        raise LookupError("There is no such question from the tidy-up.")
    kind, ids, answered = rows[0]
    if answered is not None:
        raise ValueError("That question has already been answered.")
    if given not in ANSWERS[kind]:
        raise ValueError("That is not an answer to this question: " + ", ".join(ANSWERS[kind]) + ".")
    memories = [store.get(i) for i in json.loads(ids)]
    if not all(memories):
        store.write(lambda db: db.execute("DELETE FROM tidy_proposals WHERE id = ?", (proposal_id,)))
        raise LookupError("A Memory in that question has changed since the night. Nothing was done.")
    keep = kept(memories)
    others = [m for m in memories if m.id != keep.id]
    if given == "merge":
        for other in others:
            store.delete(other.id)
    elif given == "move":
        store.move(keep.id, layer="company", workspace_id=None)
        # The copies in the other Workspaces go: every Agent reads Company memory. Only those still worded the same.
        store.delete_copies(store.get(keep.id), [m for m in others if words(m.text) == words(keep.text)])
    store.write(
        lambda db: db.execute(
            "UPDATE tidy_proposals SET answer = ?, answered_at = ? WHERE id = ?", (given, utc_now(), proposal_id)
        )
    )
    if given in ("merge", "move"):
        # Never raises: the answer stands whatever happens to a note, and a failure is noted.
        notes.after_change(store, *(m.workspace_id for m in memories))
