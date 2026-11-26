"""Brief 219: review 202's own two lists (its data, taken as written: `ordinary_review202.txt`, the 40 ordinary lines,
and `home_spellings_review202.txt`, the 54 spellings of the home joined in code), through the whole guard after the
two lines of the guard were joined. Round 7 measured on 218 alone: 0 of 40 refused in a conversation; 51 of 54 held
standing at the home. Joined, brief 184's reader (`actions.cannot_read`) also asks about a command it cannot read,
so more is asked and nothing less is held. The counts are this test, not a claim."""

from __future__ import annotations

import collections
from pathlib import Path

from conftest import part
from test_guard_from_outside import guard, person, _stand, _verdict  # fixtures and the guard's door

actions = part("actions")


def _lines(name: str) -> list[str]:
    """The lines of a list, its notes (`#`) left out; a written `\\n` stands for a line break, as its notes say."""
    text = Path(__file__).with_name(name).read_text(encoding="utf-8").splitlines()
    return [line.replace("\\n", "\n") for line in text if line.strip() and not line.startswith("#")]


ORDINARY = _lines("ordinary_review202.txt")
HOME = _lines("home_spellings_review202.txt")
WENT_ALONE = (25, 31, 52)
"""The three spellings (numbered from 1) that went from the home on 218 alone (round 7: the call twins)."""


def test_the_lists_are_the_reviewers_whole():
    assert len(ORDINARY) == 40 and len(HOME) == 54


def test_none_of_the_forty_ordinary_lines_is_refused_in_a_conversation(person, monkeypatch):
    stands = (("gina", person["home"]), ("gina", person["home"] / "proj"), ("frank", person["bakery"]))
    counted = {}
    for agent, base in stands:
        _stand(person, monkeypatch, "a standing conversation", agent=agent, base=base)
        counted[(agent, base.name)] = collections.Counter(_verdict(line) for line in ORDINARY)
    assert [one["refused"] for one in counted.values()] == [0, 0, 0]
    assert [one["asked"] for one in counted.values()] == [36, 25, 24]  # 218 alone: 18, 5 and 1


def test_every_spelling_of_the_home_joined_in_code_is_held_from_the_home(person, monkeypatch):
    for base, refused, asked in ((person["home"], 45, 9), (person["home"] / "proj", 39, 15)):
        _stand(person, monkeypatch, "a standing conversation", agent="gina", base=base)
        got = collections.Counter(_verdict(line) for line in HOME)
        assert got == {"refused": refused, "asked": asked}, base
        more = _stand(person, monkeypatch, "a Task", agent="gina", base=base)
        assert [line for line in HOME if _verdict(line, more) != "refused"] == [], base
    # What went on 218 alone is now asked about by brief 184's reader, in its own words.
    _stand(person, monkeypatch, "a standing conversation", agent="gina")
    for number in WENT_ALONE:
        answer = guard.before_tool(tool_name="terminal", args={"command": HOME[number - 1]}, tool_call_id="t",
                                   session_id="s_219")
        assert answer["action"] == "approve" and actions.CANNOT_READ in answer["message"], number
