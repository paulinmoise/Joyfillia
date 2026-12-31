"""The nightly tidy-up: which Memories are copies of each other, and what is only asked of the Owner.

No model reads the Brain, so a copy is found by its words alone:

- Exact copies (the same words once spaces, a sentence's first capital and the signs of a sentence at a
  word's ends are set aside, never a question mark nor a character inside a word: `same_words`) inside one layer, one
  Workspace and one page are merged: the Owner's own version is kept, otherwise the one that has had its words
  longest (`_kept_first`); the others are deleted for real.
- Two Memories of one place (layer, Workspace and page) that share most of their words are proposed ("Maybe the same"), never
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
import sqlite3
import time
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date

from . import notes, shown
from .store import BrainStore, Memory, Workspace, note_problem, utc_now

_OPENING = "\"'“‘«(¡¿"
_CLOSING = ".,;:!?…\"'”’»)"
"""The signs of a sentence that may stand at a word's start or end. Nothing else is ever set aside: not a
dash, a currency sign, a percent, a slash or a bracket (`[x]` is a box ticked), and nothing inside a word."""
_ENDS_A_SENTENCE = ".!?…"
_ASKS = "?¿"
"""Never set aside, on either side: "Rent is paid?" asks what "Rent is paid" says (review 358, finding 9)."""


def _parts(text: str) -> tuple[tuple[str, str, str], ...]:
    """Each word as (the signs before it, the word, the signs after it). A word is what stands between
    spaces. The first letter of a sentence's first word is set in small letters; no other letter is."""
    found = []
    starts = True
    for raw in text.split():
        core = raw.lstrip(_OPENING)
        word = core.rstrip(_CLOSING)
        before, after = raw[: len(raw) - len(core)], core[len(word):]
        if not word:
            before, word, after = "", raw, ""  # signs alone are a word of their own, never set aside
        elif starts:
            word = word[0].lower() + word[1:]
        found.append((before, word, after))
        starts = any(sign in _ENDS_A_SENTENCE for sign in (after or word))
    return tuple(found)


def words(text: str) -> tuple[str, ...]:
    """A Memory's words, with only spaces, the signs of a sentence at a word's ends and the capital at a
    sentence's start set aside: what tells two Memories apart, and what most-shared words are counted in.

    Inside a word nothing is removed or moved, so an address, a number, a file's name or an amount stays as
    written: `pay.kivu-supplies` is not `pay-kivu.supplies`, `1,000` is not `1.000`, and "US" is not "us".
    Two Memories with the same words are exact copies only when `same_words` also says so."""
    return tuple(word for _, word, _ in _parts(text))


def _said(text: str) -> tuple[tuple[str, bool], ...]:
    """A Memory's `words`, each with whether a question mark stands at it: what copies are gathered by, so one that
    asks never stands between two that say the same."""
    return tuple((word, any(sign in before + after for sign in _ASKS)) for before, word, after in _parts(text))


def same_words(one: str, other: str) -> bool:
    """Whether two Memories are exact copies: the same words, asked or said alike (`_said`), and at each word's
    start and end the same signs, or none on one of them. "Flour comes on Mondays!" is "flour comes on Mondays";
    "Ship Friday?" is neither "Ship Friday." nor "Ship Friday", since the one asks and the others say."""
    a, b = _parts(one), _parts(other)
    alike = lambda x, y: x == y or not x or not y
    return _said(one) == _said(other) and all(
        alike(ba, bb) and alike(aa, ab) for (ba, _, aa), (bb, _, ab) in zip(a, b)
    )


def _place(memory: Memory) -> tuple[str, int | None, str]:
    """Where a Memory is. The page is part of it (ruling of 14 December 2026, review 322): the night never takes a
    Memory off the page it was written on."""
    return (memory.layer, memory.workspace_id, memory.page)


def _kept_first(memory: Memory) -> tuple:
    """The order in which copies are kept: the Owner's own hand first, then the one whose words were set first: when
    it was last reworded, or recorded if it never was. So an Agent that rewords an old Memory to another's words comes
    after the other, and never takes its place (review 358, finding 6). In the same second, one never reworded first."""
    words_set = memory.edited_at or memory.recorded_at
    return (not memory.stated_by_owner, words_set, memory.edited_at is not None, memory.id)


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


MAX_MEMORIES = 5000
"""How many Memories one night reads, the newest first: 5,000 written by an Agent cannot hide every later
one. How many it left is kept on the night's record (`Night.left_unread`)."""
MAX_PROPOSALS = 30
"""How many questions one night leaves for the Owner at most, those still waiting counted. One he has
answered makes room; 1,500 alike Memories would otherwise ask over a million."""
MAX_SECONDS = 60
"""How long one night looks and merges, by the clock it is given. Out of time, it stops: what it did not
reach waits for the next night, which finds it again."""


def plan(
    memories: Sequence[Memory],
    *,
    settled: Collection[tuple[str, str]] = frozenset(),
    clock: Callable[[], float] = time.monotonic,
    until: float | None = None,
) -> Plan:
    """What the night would do with these Memories: the newest MAX_MEMORIES of them, at most MAX_PROPOSALS
    questions, and no more looking after `until` (MAX_SECONDS from now by `clock` when None).

    `settled` names the questions the Owner already answered, as (kind, `_about`): they are not asked
    again, so they take no room."""
    until = clock() + MAX_SECONDS if until is None else until
    by_copy: dict[tuple, list[Memory]] = defaultdict(list)
    newest = sorted(memories, key=lambda m: (m.recorded_at, m.id))[-MAX_MEMORIES:]
    for memory in newest:
        said = _said(memory.text)
        if said:
            by_copy[(_place(memory), said)].append(memory)
    merges, staying = [], []
    for copies in by_copy.values():
        keep = kept(copies)
        alike = [m for m in copies if m is not keep and same_words(m.text, keep.text)]
        staying.extend([keep] + [m for m in copies if m is not keep and m not in alike])
        if alike:
            merges.append(Merge(keep, tuple(sorted(alike, key=_kept_first))))
    seen = tuple(c for c in _seen_in_workspaces(staying) if (COMPANY, _about(COMPANY, c)) not in settled)
    seen = seen[:MAX_PROPOSALS]
    return Plan(
        merges=tuple(sorted(merges, key=lambda merge: merge.keep.id)),
        maybe_same=_maybe_same(staying, settled, MAX_PROPOSALS - len(seen), clock, until),
        seen_in_workspaces=seen,
    )


def _seen_in_workspaces(memories: Iterable[Memory]) -> tuple[tuple[Memory, ...], ...]:
    by_words: dict[tuple, list[Memory]] = defaultdict(list)
    for memory in memories:
        by_words[_said(memory.text)].append(memory)
    seen = []
    for same in by_words.values():
        if any(m.layer == "company" for m in same):
            continue
        first = kept(same)
        same = [m for m in same if same_words(m.text, first.text)]
        if len({m.workspace_id for m in same}) < 2:
            continue
        seen.append(tuple(sorted(same, key=_kept_first)))
    return tuple(sorted(seen, key=lambda copies: copies[0].id))


def _maybe_same(
    memories: Iterable[Memory], settled: Collection[tuple[str, str]], room: int, clock: Callable[[], float], until: float
) -> tuple[tuple[Memory, Memory], ...]:
    """Pairs in one place that share most of their words, the oldest first: at most `room` of them not
    `settled`, and none looked for once `clock` reads `until`."""
    by_place: dict[tuple, list[tuple[Memory, frozenset[str]]]] = defaultdict(list)
    for memory in sorted(memories, key=lambda m: m.id):
        by_place[_place(memory)].append((memory, frozenset(words(memory.text))))
    pairs: list[tuple[Memory, Memory]] = []
    for here in by_place.values():
        for at, (one, one_words) in enumerate(here):
            if len(pairs) >= room or clock() >= until:
                return _by_ids(pairs)
            for other, other_words in here[at + 1:]:
                if _most_shared(one_words, other_words) and (SAME, _about(SAME, (one, other))) not in settled:
                    pairs.append((one, other))
                    if len(pairs) >= room:
                        return _by_ids(pairs)
    return _by_ids(pairs)


def _by_ids(pairs: list[tuple[Memory, Memory]]) -> tuple[tuple[Memory, Memory], ...]:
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
    left_unread: int = 0
    """How many Memories, the oldest, this night did not read (past MAX_MEMORIES). Kept on the night's record:
    a Brain that floods the night is seen there, and no Memory is ever judged unread."""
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
    shown: str = ""
    """The digest of what the card shows (`_as_shown`): an answer names it, and acts only while it holds."""


def _about(kind: str, copies: Sequence[Memory]) -> str:
    """What makes a proposal the same one from night to night, with none of the Memory's words."""
    if kind == SAME:
        return ",".join(str(i) for i in sorted(m.id for m in copies))
    said = " ".join(word + "?" if asks else word for word, asks in _said(copies[0].text))
    return hashlib.sha256(said.encode("utf-8")).hexdigest()


_THROUGH_NOTES = object()


def run(
    store: BrainStore,
    *,
    night: str | None = None,
    write_notes: Callable[[Workspace], object] | None | object = _THROUGH_NOTES,
    clock: Callable[[], float] = time.monotonic,
) -> Night:
    """One night's tidy-up. A second run the same night finds nothing more and changes nothing.

    `night` is the local date it counts for (today when None). Every Workspace's notes are written
    again through `notes.refresh`; `write_notes` puts another writer of one Workspace in its place,
    and None writes none. It reads at most MAX_MEMORIES, keeps at most MAX_PROPOSALS questions, and
    looks and merges for at most MAX_SECONDS by `clock`.
    """
    writer = (lambda workspace: notes.refresh(store, workspace.id)) if write_notes is _THROUGH_NOTES else write_notes
    night = date.fromisoformat(night).isoformat() if night else date.today().isoformat()
    until = clock() + MAX_SECONDS
    read = store.every_memory(limit=MAX_MEMORIES, newest_first=True)
    left_unread = max(0, store.memory_count() - len(read))
    found = plan(read, settled=_settled(store), clock=clock, until=until)
    merged = 0
    for merge in found.merges:
        if clock() >= until:
            break
        merged += store.delete_copies(merge.keep, merge.drop)
    proposed = _keep_proposals(store, found)
    failed = []
    if callable(writer):
        for workspace in store.workspaces():
            try:
                writer(workspace)
            except Exception as error:  # one Workspace's folder must not stop the others or undo the night
                failed.append(workspace.id)
                note_problem(store.folder, agent="", operation="notes", error=error)
    return replace(_write_night(store, night, merged, proposed, left_unread), notes_failed=tuple(failed))


def _settled(store: BrainStore) -> frozenset[tuple[str, str]]:
    """The questions the Owner has answered, as (kind, about): never asked again."""
    return frozenset(store.read("SELECT kind, about FROM tidy_proposals WHERE answer IS NOT NULL"))


def _keep_proposals(store: BrainStore, found: Plan) -> int:
    """Forget what waits on a Memory that is gone, then keep what this night found, new ones only while
    fewer than MAX_PROPOSALS wait. How many are new."""
    asked = [(SAME, pair) for pair in found.maybe_same] + [(COMPANY, copies) for copies in found.seen_in_workspaces]
    now = utc_now()

    def work(db: sqlite3.Connection) -> int:
        there = {row[0] for row in db.execute("SELECT id FROM memories")}
        for ident, ids in db.execute("SELECT id, memory_ids FROM tidy_proposals WHERE answer IS NULL").fetchall():
            if not set(json.loads(ids)) <= there:
                db.execute("DELETE FROM tidy_proposals WHERE id = ?", (ident,))
        new = 0
        # The questions still waiting count against MAX_PROPOSALS, the ones this night did not find again too.
        waiting = db.execute("SELECT COUNT(*) FROM tidy_proposals WHERE answer IS NULL").fetchone()[0]
        for kind, copies in asked:
            ids, about = json.dumps([m.id for m in copies]), _about(kind, copies)
            if db.execute("SELECT 1 FROM tidy_proposals WHERE kind = ? AND about = ?", (kind, about)).fetchone():
                db.execute(
                    "UPDATE tidy_proposals SET memory_ids = ? WHERE kind = ? AND about = ? AND answer IS NULL",
                    (ids, kind, about),
                )
            elif waiting < MAX_PROPOSALS:
                waiting += 1
                db.execute(
                    "INSERT INTO tidy_proposals (kind, about, memory_ids, made_at) VALUES (?, ?, ?, ?)",
                    (kind, about, ids, now),
                )
                new += 1
        return new

    return store.write(work)


_NIGHT = "night, ran_at, merged, proposed, line, left_unread"


def _write_night(store: BrainStore, night: str, merged: int, proposed: int, left_unread: int = 0) -> Night:
    def work(db: sqlite3.Connection) -> None:
        row = db.execute("SELECT merged, proposed FROM tidy_nights WHERE night = ?", (night,)).fetchone()
        if row is not None and not merged and not proposed:
            # Nothing more was done: the night's line stays as it was; what it left unread is the latest run's.
            db.execute("UPDATE tidy_nights SET left_unread = ? WHERE night = ?", (left_unread, night))
            return
        merged_in_all, proposed_in_all = (row or (0, 0))[0] + merged, (row or (0, 0))[1] + proposed
        db.execute(
            "INSERT INTO tidy_nights (night, ran_at, merged, proposed, line, left_unread) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (night) DO UPDATE SET ran_at = excluded.ran_at, merged = excluded.merged,"
            " proposed = excluded.proposed, line = excluded.line, left_unread = excluded.left_unread",
            (night, utc_now(), merged_in_all, proposed_in_all, line(merged_in_all, proposed_in_all), left_unread),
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
            ordered = tuple(sorted(memories, key=_kept_first))
            proposals.append(Proposal(ident, kind, ordered, made_at, _as_shown(kind, ordered)))
    return proposals


def _as_shown(kind: str, memories: Sequence[Memory]) -> str:
    """What a proposal's card shows and its answer would act on: each Memory by its identity, its place
    and its words, in the order the one kept comes first."""
    return shown.digest([kind, [[m.id, m.layer, m.workspace_id, m.text] for m in memories]])


def answer(store: BrainStore, proposal_id: int, given: str, as_shown: object) -> None:
    """The Owner's answer to one proposal. Refused in words: ValueError, or LookupError when it is not there.

    Only on the Memories as the card showed them (`as_shown`, the proposal's `shown`): one reworded,
    moved or replaced since is not acted on, and `shown.NotAsShown` says so; the card is read again."""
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
    shown.check(
        as_shown, [kind, [[m.id, m.layer, m.workspace_id, m.text] for m in sorted(memories, key=_kept_first)]],
        "A Memory in this question changed since it was shown. Nothing was done. Look at it again.",
    )
    keep = kept(memories)
    others = [m for m in memories if m.id != keep.id]
    if given == "merge":
        for other in others:
            store.delete(other.id)
    elif given == "move":
        store.move(keep.id, layer="company", workspace_id=None)
        # The copies in the other Workspaces go: every Agent reads Company memory. Only those still worded the same.
        store.delete_copies(store.get(keep.id), [m for m in others if same_words(m.text, keep.text)])
    store.write(
        lambda db: db.execute(
            "UPDATE tidy_proposals SET answer = ?, answered_at = ? WHERE id = ?", (given, utc_now(), proposal_id)
        )
    )
    if given in ("merge", "move"):
        # Never raises: the answer stands whatever happens to a note, and a failure is noted.
        notes.after_change(store, *(m.workspace_id for m in memories))
