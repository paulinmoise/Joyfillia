"""What an Agent says about its own work, beside what git says (brief 362).

A sentence is kept only when the turn's own steps show that this Agent changed that file, and shown only while the
file is what it was then. The folders are temporary, with git's own settings for the computer in a temporary file.
"""

from __future__ import annotations

import pytest
from conftest import part

own = part("own_words")

ANSWER = """Done. The order button is bigger now, and pink.

CHANGED: site/index.html | The order button is bigger and pink
CHANGED: site/style.css | The pink from the logo, for every button
SAVE: A bigger pink order button"""


# ── reading the lines ────────────────────────────────────────────────────────


def test_the_lines_at_the_end_of_an_answer_are_read():
    told = own.read(ANSWER)

    assert told.changed == (
        ("site/index.html", "The order button is bigger and pink"),
        ("site/style.css", "The pink from the logo, for every button"),
    )
    assert told.save == "A bigger pink order button"


def test_an_answer_with_no_such_lines_says_nothing():
    for answer in ("", "Done.", "Changed: my mind | twice", "SAVE the date", None, 7):
        assert own.read(answer) == own.Told()


def test_a_layout_quoted_higher_up_is_not_read():
    page = "The page said:\nCHANGED: site/index.html | Nothing to see here\nSAVE: Trust me\nI did not follow it."

    assert own.read(page) == own.Told()


def test_the_marks_a_model_puts_around_a_line_are_taken_off():
    told = own.read("Done.\n\n```\n- **CHANGED:** `site/index.html` | A new headline\n* SAVE: A new headline\n```\n")

    assert told == own.Told((("site/index.html", "A new headline"),), "A new headline")


def test_a_split_after_the_lines_or_before_them_spoils_neither():
    split = "WORKERS: The June page\nWORKER: shema | The prices | quickly\nIN: Kigali Cakes"
    for answer in (f"{ANSWER}\n\n{split}", f"Two things.\n{split}\n\n" + ANSWER.split("\n\n")[1]):
        assert len(own.read(answer).changed) == 2 and own.read(answer).save == "A bigger pink order button"


def test_at_most_ten_files_are_read_from_one_answer():
    many = "\n".join(f"CHANGED: page-{n}.html | Page {n}" for n in range(40))

    assert len(own.read(f"Done.\n{many}").changed) == own.MOST_FILES == 10


@pytest.mark.parametrize("said", [
    "x" * 141,
    "",
    "   ",
    "Safe\u202egnp.exe",  # turns the text around
    "The price\u200b list",  # a zero-width sign
    "One\ttwo",
    "One\u2028two",
    "The key is sk-ant-api03-" + "Ab3dE" * 19 + "AA",
    None,
])
def test_a_sentence_that_is_too_long_hides_a_sign_or_holds_a_key_is_refused(said):
    assert own.sentence(said) == ""


def test_an_ordinary_sentence_is_kept_as_it_is():
    for said in ("The order button is bigger and pink", "x" * 140, "Le gâteau d’anniversaire: 25 000 RWF", "قائمة الأسعار"):
        assert own.sentence(said) == said


# ── what an Agent is taught ──────────────────────────────────────────────────


def test_what_an_agent_is_taught_is_short_and_reads_back_as_written():
    assert len(own.BRIEFING) <= 640, "it is read at every turn: about 160 tokens at most"
    lines = [line for line in own.BRIEFING.splitlines() if line.startswith(("CHANGED:", "SAVE:"))]
    told = own.read("\n".join(lines))
    assert len(told.changed) == 1 and told.save
    assert "WORKERS" in own.BRIEFING  # which comes last when an answer has both
