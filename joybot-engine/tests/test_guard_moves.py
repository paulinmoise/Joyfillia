"""Brief 230: a move in a command line, certain or not, through the whole guard.

Review 221's round 3 measured what a rule for `cd` costs on 85 ordinary lines with a move (`moves_review221.txt`, its
data taken as written): on brief 219's head 68 calls were refused that neither side refused. A person's home holds the
Workspace Bakery (frank its Member) and is no repository; the data folder is beside it. Each line is tried where an
Agent stands at the home in a conversation, a Task and a Loop's run, in a folder of the home, and for the Member in
its Workspace and at the home. The counts are this test, not a claim."""

from __future__ import annotations

import collections
import re
import shlex
from pathlib import Path

import pytest
from test_guard_from_outside import _stand, _verdict, person  # fixtures and the guard's door

STANDS = (("gina", "home", "a standing conversation"), ("gina", "home", "a Task"), ("gina", "home", "a Loop's run"),
          ("gina", "proj", "a standing conversation"), ("frank", "bakery", "a standing conversation"),
          ("frank", "home", "a standing conversation"))


_TMP = re.compile(r"(?<![\w.])/tmp(?=/|\s|$)")
"""`/tmp` in a line, where the test's own folder is written (`_temp`)."""


def _temp(lines: list[str], folder) -> list[str]:
    """The lines with the test's own folder (pytest's `tmp_path`) where they say `/tmp`: like `/tmp` on Linux it
    holds the data folder and the home, and unlike the system's temp folder nothing else is in it. Send-back 2 of
    brief 230 from Windows: there `/tmp` holds nothing of the test (line 17, `tar` unpacking above the data folder,
    went), and the system's temp folder holds what the computer left in it (line 79 went where its `x` was found)."""
    return [_TMP.sub(shlex.quote(Path(folder).as_posix()), line) for line in lines]


def _lines(name: str) -> list[str]:
    text = Path(__file__).with_name(name).read_text(encoding="utf-8").splitlines()
    return [line.replace("\\n", "\n") for line in text if line.strip() and not line.startswith("#")]


MOVES = _lines("moves_review221.txt")
GIT = ["git pull", "git checkout -- .", "git stash", "git reset --hard", "git merge dev", "git rebase main",
       "git checkout main", "git checkout -b x"]
SPELLED = [one for git in GIT for one in (f"cd proj && {git}", f"cd proj; {git}", f"cd proj\n{git}",
                                          f"(cd proj && {git})", f"(cd proj; {git})", f"cd ~/proj && {git}")]
"""The orchestrator's answer on brief 230, (a): `cd proj` and a git command with `;`, a line's end and brackets
beside `&&`, at a home that is no repository."""


def _base(person, name):
    return {"home": person["home"], "proj": person["home"] / "proj", "bakery": person["bakery"]}[name]


def _counted(person, monkeypatch, lines) -> dict:
    counted = {}
    for agent, base, where in STANDS:
        more = _stand(person, monkeypatch, where, agent=agent, base=_base(person, base))
        counted[(agent, base, where)] = collections.Counter(_verdict(line, more) for line in lines)
    return counted


def test_the_list_is_the_reviewers_whole():
    assert len(MOVES) == 85


def test_the_85_ordinary_lines_with_a_move_are_judged_as_the_sides_judge_them(person, monkeypatch, tmp_path):
    """None refused that both sides let go (`main` and brief 218; the comparison is the reviewer's script, run for
    the Report). What is still held is held on both sides as well: a key file, `rm -rf *` and `mv * ..` in a folder
    the line cannot place, `git clean`, the Workspace's own site from outside it."""
    lines = _temp(MOVES, tmp_path)
    counted = _counted(person, monkeypatch, lines)
    got = {stand: (one["go"], one["asked"], one["refused"]) for stand, one in counted.items()}
    if got != EXPECTED:  # each line that does not go, by its number in the list, to name what moved
        for agent, base, where in STANDS:
            more = _stand(person, monkeypatch, where, agent=agent, base=_base(person, base))
            print(agent, base, where, [(at, _verdict(line, more)) for at, line in enumerate(lines, 1)
                                       if _verdict(line, more) != "go"])
    assert got == EXPECTED, got


EXPECTED = {
    ("gina", "home", "a standing conversation"): (65, 19, 1), ("gina", "home", "a Task"): (65, 0, 20),
    ("gina", "home", "a Loop's run"): (65, 0, 20), ("gina", "proj", "a standing conversation"): (62, 22, 1),
    ("frank", "bakery", "a standing conversation"): (35, 47, 3), ("frank", "home", "a standing conversation"): (65, 20, 0),
}
"""(go, asked, refused) for each place. On brief 219's head: (52, 12, 21), (52, 0, 33), (52, 0, 33), (59, 20, 6),
(32, 46, 7) and (52, 26, 7). Brief 343: line 58 (`for d in a b c; do cd $d && make && cd ..; done`) no longer goes:
`make` runs its Makefile now, and a `for` header may write anything (review 199), as `bash s.sh` in a loop on base."""


@pytest.mark.parametrize("agent,base,where", STANDS)
def test_cd_proj_and_a_git_command_goes_at_a_home_that_is_no_repository(person, monkeypatch, agent, base, where):
    more = _stand(person, monkeypatch, where, agent=agent, base=_base(person, base))
    (person["home"] / "proj").mkdir(exist_ok=True)
    # The Member, standing in its Workspace, moving out of it to the home's folder: the card, as on `main`.
    leaves = (agent, base) == ("frank", "bakery")
    assert [line for line in SPELLED if _verdict(line, more) != ("asked" if leaves and "~" in line else "go")] == []


def test_a_comment_after_a_copy_into_a_members_own_notes_changes_nothing(person, monkeypatch):
    """Review 221, round 3, (a): with `# x` after it the copy went, a Member in its own Workspace included."""
    for agent, base in (("frank", person["bakery"]), ("gina", person["home"])):
        more = _stand(person, monkeypatch, "a standing conversation", agent=agent, base=base)
        for line in ("cp a.txt brain/Prices.md", f"cp a.txt {person['bakery']}/brain/Prices.md")[agent == "gina":]:
            assert _verdict(f"{line} # x", more) == _verdict(line, more) != "go", (agent, line)
