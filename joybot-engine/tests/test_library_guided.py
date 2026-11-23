"""Guided Sessions (stage 4, phase 8): the instruction comes off the shelf exactly as written.

`library.py` owns the instruction. The screen shows it and sends it as the Owner's first message, so
what the shelf holds must reach the screen byte for byte: never trimmed, joined, escaped or changed.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import part
from test_library import REAL_SHELF, make_item

library = part("library")

AS_WRITTEN = [
    pytest.param("  Ask one question at a time.  \n", id="spaces"),
    pytest.param("First line.\r\nSecond line.\n\n\nThird, after blank lines.", id="breaks"),
    pytest.param("Écris en mots simples. 一次问一个问题。 <b>not markup</b> & \"quotes\"", id="letters"),
    pytest.param("x" * (library.MAX_INSTRUCTION - 1), id="longest"),
]


@pytest.mark.parametrize("instruction", AS_WRITTEN)
def test_the_instruction_is_read_byte_for_byte(tmp_path: Path, instruction: str) -> None:
    make_item(tmp_path, "guided", "launch", instruction=instruction)

    item = library.read_shelf(tmp_path).items["launch"]

    assert item.instruction == instruction
    assert item.as_dict()["instruction"].encode("utf-8") == instruction.encode("utf-8")


@pytest.mark.parametrize("instruction", [
    pytest.param("", id="empty"),
    pytest.param("   \n ", id="blank"),
    pytest.param(["Ask."], id="list"),
    pytest.param("x" * library.MAX_INSTRUCTION, id="too-long"),
])
def test_an_instruction_that_is_not_plain_words_leaves_the_item_out(tmp_path: Path, instruction: object) -> None:
    make_item(tmp_path, "guided", "launch", instruction=instruction)

    shelf = library.read_shelf(tmp_path)

    assert "launch" not in shelf.items
    assert [where for where, _ in shelf.left_out] == ["guided/launch"]


def test_the_real_shelf_gives_each_guided_instruction_as_its_file_holds_it() -> None:
    shelf = library.read_shelf(REAL_SHELF)
    guided = sorted((REAL_SHELF / "guided").iterdir())

    assert guided
    for folder in guided:
        written = json.loads((folder / "item.json").read_bytes().decode("utf-8"))
        assert shelf.items[written["id"]].as_dict()["instruction"] == written["instruction"]
