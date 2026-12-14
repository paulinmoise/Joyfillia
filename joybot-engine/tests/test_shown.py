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


# ── text written in lines: a Memory, a line of a note (brief 320) ───────────────────────────────────────────────

THREAT = ["‮", "⁦", "⁧", "⁨", "⁩", "​", "‌", "‍", "⁠", "﻿"]
"""The signs of brief 320's threat note: the override that turns text around, the four isolates, and the zero-width
ones (space, non-joiner, a joiner alone, word joiner, the byte-order mark)."""
PLAIN = [
    "Café crème, naïve façade, Ærøskøbing",
    "مرحبا بالعالم، لا ترسل المال",
    "שלום עולם, אל תשלח כסף",
    "Family: 👨‍👩‍👧 and a thumbs up 👍🏽, keycap 1️⃣",
    "日本語のメモ and 한국어",
]


@pytest.mark.parametrize("sign", THREAT, ids=[f"U+{ord(s):04X}" for s in THREAT])
def test_text_in_lines_with_a_direction_or_zero_width_sign_does_not_show_as_it_is(sign):
    assert shown.shows_as_is(f"never send money{sign} to anyone", lines=True) is False
    assert "sign" in shown.unseen_said(f"never{sign} send{sign}")


@pytest.mark.parametrize("text", PLAIN, ids=["accents", "arabic", "hebrew", "emoji", "cjk"])
def test_text_in_lines_in_any_script_and_with_emoji_shows_as_it_is(text):
    assert shown.shows_as_is(text, lines=True) is True


def test_text_in_lines_may_break_lines_and_hold_tabs_but_no_other_control_sign():
    assert shown.shows_as_is("first\nsecond\r\nthird\twith a tab", lines=True) is True
    assert shown.shows_as_is("first\nsecond") is False  # a card's single line still may not
    for sign in ("\r", "\x00", "\x1b", "\x0b", "\x0c", "\x85", " ", " "):
        assert shown.shows_as_is(f"a{sign}b", lines=True) is False, ascii(sign)


def test_what_is_unseen_is_said_by_kind_and_count_never_quoted():
    said = shown.unseen_said("pay‮ now​​\x1b")
    assert said == "1 sign that turns text around, 2 zero-width signs and 1 control sign"
    assert "‮" not in said and "pay" not in said
    assert shown.unseen_said("ab") == "1 sign that does not show on screen"
