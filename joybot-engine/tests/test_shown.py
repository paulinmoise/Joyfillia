"""What the Owner cannot see on a card (`shown.visible`), by Unicode's own classes (review 201, round 2).

The cases are one table, read by this test and by the screens' `brain/notes.test.ts`, so the add-on's rule and
the screen's cannot drift apart.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import part

shown = part("shown")

TABLE = Path(__file__).resolve().parents[2] / "apps" / "desktop" / "src" / "plugins" / "joybot" / "brain" / "unseen.cases.json"
CASES = json.loads(TABLE.read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize(("given", "written"), CASES, ids=[ascii(given)[:40] for given, _ in CASES])
def test_a_card_writes_what_cannot_be_seen_by_name_and_everything_else_as_it_is(given, written):
    assert shown.visible(given) == written
    assert shown.shows_as_is(given) is (given == written)


def test_the_table_holds_ordinary_text_in_six_scripts_and_emoji_with_joiners():
    ordinary = [given for given, written in CASES if given == written]
    assert len(ordinary) >= 7 and any("‍" in given for given in ordinary)
