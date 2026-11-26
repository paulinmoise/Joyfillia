"""Every tool of the engine has a line that says what it opens (brief 220).

Four times a tool the guard's rule did not know made the hole (review 194, rounds 3 to 6). The lines are in
`tool_lines.py`; `own_places.py` judges by them. A tool with no line meets the widest reading.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from conftest import part
from test_own_places import judged, world  # world is a fixture

own = part("own_places")

OWN_FILES = ("joybot-low-off", "plugins/joybot/__init__.py", "joybot/brain.db", "config.yaml", "kanban.db")
"""Review 194, round 6, point 3: what the speech tool's own choice of file lands on, standing in the data folder."""


def _stand(world, monkeypatch, stands: str) -> Path:
    """Where the engine's process stands: on Windows the gateway starts in the data folder; the packaged app keeps
    the engine in `hermes-agent/` inside it."""
    where = world["root"] if stands == "the data folder" else world["root"] / "hermes-agent"
    where.mkdir(exist_ok=True)
    monkeypatch.chdir(where)
    return where


# ── point 1: the speech tool writes from the engine's own folder ─────────────────────────────────────────────


@pytest.mark.parametrize("stands", ["the data folder", "hermes-agent in it"])
@pytest.mark.parametrize("name", OWN_FILES)
def test_the_speech_tools_relative_output_path_is_judged_where_the_engines_own_function_lands_it(
        world, monkeypatch, stands, name):
    from tools.tts_tool import _resolve_output_base

    where = _stand(world, monkeypatch, stands)
    picked, error = _resolve_output_base(name, "edge", None, False)
    assert error is None
    assert os.path.realpath(picked) == os.path.realpath(where / name)  # the engine writes it there
    for base in (world["cakes"], world["owner"]):
        for home in (world["frank"], world["root"]):
            said = judged(world, "text_to_speech", {"text": "hi", "output_path": name}, base=base, home=home)
            assert said is not None, (name, base, home)


def test_the_speech_tools_own_file_outside_the_data_folder_still_goes(world, monkeypatch, tmp_path):
    elsewhere = tmp_path / "engine"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    for name in OWN_FILES + ("hello.mp3",):
        assert judged(world, "text_to_speech", {"text": "hi", "output_path": name}) is None, name
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "text_to_speech", {"text": "hi", "output_path": str(world["cakes"] / "hello.mp3")}) is None
