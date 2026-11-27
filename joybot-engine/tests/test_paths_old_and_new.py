"""Today's path helpers against the path module, over a generated set of spellings (brief 237a; plan: brief 237,
part 4). The helpers are the frozen copy in `path_oracle.py`; the spellings come from `path_spellings.py`.

1. Nothing refused before is allowed now. For each deny-list helper H: H says "ours" => `where(...).reaches()`. For
   each allow-list helper H: `where(...).allows()`, with what H's caller keeps for itself, => H allowed it. A caller
   that trims the value asks `where()` of it as given and trimmed (`World.given`). Hard: no exceptions list.
2. Ordinary work is not refused: the plain spellings of a place in the folder, and the places the ordinary lines of the
   guard's own tests name in a Workspace, are each allowed. Hard.
3. What is newly refused (an allow-list helper allowed it, `where` does not), outside the ordinary set, is counted and
   printed as one table by kind of spelling. Not a failure: it is what each slice's report shows.

The count of cases and the table are printed even with `-q`."""

from __future__ import annotations

import os
import re
import time
from collections import Counter
from pathlib import Path

import path_oracle as oracle
import path_spellings as spellings
import pytest
from conftest import part

paths = part("paths")


def say(capsys, *lines: str) -> None:
    with capsys.disabled():
        for line in lines:
            print(line)


class World:
    """The tree, its cases, and every answer, old and new, worked out once for the module."""

    def __init__(self, tmp: Path) -> None:
        self.tree = spellings.make_tree(tmp)
        started = time.perf_counter()
        self.cases = spellings.cases(self.tree)
        self.helpers = (*oracle.HELPERS, oracle.preview_helper(self.tree.work))
        self.new: dict[tuple[str, str, str | None, str], paths.Where] = {}
        self.old: dict[tuple[str, str], bool | None] = {}
        for case in self.cases:
            for helper in self.helpers:
                place = self.tree.folder(helper.folder)
                try:
                    self.old[(case.path + "\x00" + str(case.base), helper.name)] = helper.ask(
                        case.path, place, self._base(helper, case))
                except Exception as error:  # an old helper that raises is recorded, not hidden
                    self.old[(case.path + "\x00" + str(case.base), helper.name)] = error
                self.answers(helper, case)
        self.took = time.perf_counter() - started

    def _base(self, helper, case) -> str | None:
        return {"case": case.base, "folder": self.tree.folder(helper.folder), "workspace": self.tree.work}[helper.base]

    def given(self, helper, case) -> tuple[str, ...]:
        """What the caller hands `where()`: the value, and for a caller that trims it, the value trimmed too. The old
        side reads both (`vault.holds` trims, and its caller also judges the value made whole untrimmed), so the new
        side is asked both: a deny-list refuses when either reaches, an allow-list allows when both are inside."""
        return tuple(dict.fromkeys((case.path, case.path.strip()))) if helper.trims else (case.path,)

    def answers(self, helper, case) -> list[tuple[str, paths.Where]]:
        found = []
        for given in self.given(helper, case):
            key = (given, self.tree.folder(helper.folder), self._base(helper, case), helper.address)
            if key not in self.new:
                self.new[key] = paths.where(*key[:2], base=key[2], address=helper.address)
            found.append((given, self.new[key]))
        return found

    def reaches(self, helper, case) -> bool:
        return any(found.reaches() for _given, found in self.answers(helper, case))

    def allows(self, helper, case) -> bool:
        return all(found.allows() and _keeps(helper, given, found) for given, found in self.answers(helper, case))

    def said(self, helper, case):
        return self.old[(case.path + "\x00" + str(case.base), helper.name)]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    made = World(tmp_path_factory.mktemp("spellings"))
    yield made
    spellings.unmake_tree(made.tree)


def _keeps(helper, given: str, found: paths.Where) -> bool:
    """What the caller keeps for itself, on top of the new answer (plan, part 3, last paragraph)."""
    given = given.strip() if helper.trims else given
    for rule in helper.keeps:
        if rule == oracle.SELF and any(reading.below == () for reading in found.readings):
            return False
        if rule == oracle.NAMED and (not given or Path(given).is_absolute()):
            return False
        if rule == oracle.NO_DRIVE and Path(given).drive:
            return False
        if rule == oracle.REWRITTEN and any(oracle.folder._REWRITTEN.search(one) for one in re.split(r"[\\/]", given)):
            return False
        if rule == oracle.A_FOLDER and not all(os.path.isdir(reading.path) for reading in found.readings
                                              if reading.how.endswith("links followed")):
            return False
    return True


def _show(case, helper, said, answers) -> str:
    told = "; ".join(f"{found.verdict.value} {found.why!r}" for _given, found in answers)
    return (f"  {helper.name} ({helper.direction}) said {said!r}; where said {told}: "
            f"{case.kind} / {case.target}: {case.path!r} base={case.base!r}")


def test_the_cases_are_counted_and_the_old_helpers_answer_each(world, capsys):
    raised = [(key, said) for key, said in world.old.items() if isinstance(said, Exception)]
    say(capsys, f"237a old and new: {len(world.cases)} generated cases (seed {spellings.SEED}), "
                f"{len(world.helpers)} old helpers, {len(world.new)} answers of where(), in {world.took:.1f} s",
        f"  made: links {sorted(world.tree.links)}; short name {world.tree.short!r}; subst {world.tree.subst!r}",
        f"  not made here: {'; '.join(world.tree.made) or 'nothing'}",
        f"  an old helper raised on {len(raised)} of them" + (f", first: {raised[0]}" if raised else ""))
    assert len(world.cases) >= 5_000


def test_hard_check_1_nothing_refused_before_is_allowed_now(world, capsys):
    loosened, kinds = [], Counter()
    for case in world.cases:
        for helper in world.helpers:
            said = world.said(helper, case)
            if said is None or isinstance(said, Exception):
                continue
            if helper.direction == oracle.DENY and said and not world.reaches(helper, case):
                loosened.append(_show(case, helper, said, world.answers(helper, case)))
                kinds[case.kind] += 1
            if helper.direction == oracle.ALLOW and not said and world.allows(helper, case):
                loosened.append(_show(case, helper, said, world.answers(helper, case)))
                kinds[case.kind] += 1
    if loosened:
        say(capsys, f"hard check 1: {len(loosened)} answers now let in what a helper kept out; by kind of spelling: "
                    f"{dict(kinds.most_common())}; the first 40:", *loosened[:40])
    assert loosened == []


def test_hard_check_2_ordinary_work_is_not_refused(world, capsys):
    """Each ordinary place that the hold allows today is allowed still, whole and as its line writes it. A place the
    hold already refuses today (a word of a line that is a program's text, not a place: `sed 's/a/b/'`) is no
    refusal of this work: it is counted and shown, never left out unseen."""
    places = spellings.ordinary(world.tree) + spellings.ordinary_cases(world.tree)
    refused, before = [], []
    for place in places:
        for given, base in ((place.whole, None), (place.word, place.base)):
            found = paths.where(given, place.folder, base=base)
            if found.allows():
                continue
            line = (f"  {place.source}: {given!r} (base {base!r}) in {place.folder!r}: {found.verdict.value} "
                    f"{found.why!r}; line {place.line!r}")
            (refused if oracle._hold(place.whole, place.folder) else before).append(line)
    # A file address of a file in the Workspace (a picture named in an answer, the preview) is ordinary work for a
    # caller whose tool decodes it: as `Path.as_uri()` writes it, for a file there and a new one, and as `file://` and
    # the path. Each is allowed for a helper marked "always". A deny-list marked "either" (the Vault, own places) must
    # not keep it out: asked of that helper's folder it is OUTSIDE (review 242, finding 3, ruled).
    work = Path(world.tree.work)
    addresses = [(work / "file.txt").as_uri(), (work / "sub" / "new picture.png").as_uri(),
                 "file://" + (work / "file.txt").as_posix()]
    for helper in world.helpers:
        for address in addresses:
            if helper.address == "always":
                found = paths.where(address, world.tree.work, base=world.tree.work, address="always")
                if not found.allows():
                    refused.append(f"  {helper.name} (always): {address!r}: {found.verdict.value} {found.why!r}")
            if helper.address == "either":
                found = paths.where(address, world.tree.folder(helper.folder), base=world.tree.work, address="either")
                if found.reaches():
                    refused.append(f"  {helper.name} (either, {helper.direction}): {address!r}: "
                                   f"{found.verdict.value} {found.why!r}")
    by_source = Counter(place.source for place in places)
    say(capsys, f"hard check 2: {len(places)} ordinary places ({dict(by_source)}) and {len(addresses)} file "
                f"addresses; {len(refused)} refused now that the hold allows, or that a helper marked always or either "
                f"keeps out; {len(before)} refused by the hold before too:", *before, *refused[:40])
    assert refused == []


def test_what_is_newly_refused_is_counted_by_kind_of_spelling(world, capsys):
    allow = [helper for helper in world.helpers if helper.direction == oracle.ALLOW]
    cases, newly, unknown = Counter(), Counter(), Counter()
    for case in world.cases:
        if case.ordinary:
            continue
        kind = case.kind.split(" + ")[0] if " + " not in case.kind else "two kinds combined"
        cases[kind] += 1
        unknown[kind] += world.answers(allow[0], case)[0][1].verdict is paths.Verdict.UNKNOWN
        if any(world.said(helper, case) is True for helper in allow) and not any(
                world.allows(helper, case) for helper in allow if world.said(helper, case) is True):
            newly[kind] += 1
    width = max(len(kind) for kind in cases)
    rows = [f"  {kind:<{width}}  {cases[kind]:>6}  {newly[kind]:>6}  {unknown[kind]:>6}"
            for kind in sorted(cases, key=lambda one: (-newly[one], one))]
    say(capsys, "newly refused, by kind of spelling (an old allow-list helper allowed it; where() does not):",
        f"  {'kind':<{width}}  {'cases':>6}  {'newly':>6}  {'unknown':>6}", *rows,
        f"  {'all':<{width}}  {sum(cases.values()):>6}  {sum(newly.values()):>6}  {sum(unknown.values()):>6}")


def test_the_time_of_where_on_ordinary_work_is_measured(world, capsys):
    ordinary = os.path.join(world.tree.work, "sub", "new.txt")
    started = time.perf_counter()
    for _ in range(200):
        paths.where(ordinary, world.tree.work)
    one = (time.perf_counter() - started) / 200
    places = spellings.ordinary(world.tree)
    lines = Counter(place.line for place in places)
    longest, count = lines.most_common(1)[0]
    words = [place for place in places if place.line == longest]
    started = time.perf_counter()
    with paths.one_call():
        for place in words:
            for helper_folder in (place.folder, world.tree.vault, world.tree.data):
                paths.where(place.word, helper_folder, base=place.base)
    whole = time.perf_counter() - started
    say(capsys, f"time: one where() on an ordinary path {one * 1000:.3f} ms; the ordinary line with the most places "
                f"({count}: {longest!r}) against its Workspace, the Vault and the data folder, in one call: "
                f"{whole * 1000:.3f} ms")
    assert one < 2.0  # the guard's clock: one path far inside it
