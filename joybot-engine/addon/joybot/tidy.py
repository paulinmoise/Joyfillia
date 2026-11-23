"""The nightly tidy-up: which Memories are copies of each other, and what is only asked of the Owner.

No model reads the Brain, so a copy is found by its words alone:

- Exact copies (the same words once case, spaces and punctuation are set aside) inside one layer and
  one Workspace are merged: the Owner's own version is kept, otherwise the oldest; the others are
  deleted for real.
- Two Memories of one place that share most of their words are proposed ("Maybe the same"), never
  merged: "Orders before noon" and "Orders not before noon" differ by one word and mean the opposite.
- The same words in two or more Workspaces are proposed for Company memory, never moved: only the
  Owner moves a Memory there (`access.py`).

`plan` is pure, over a list of Memories.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .store import Memory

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
