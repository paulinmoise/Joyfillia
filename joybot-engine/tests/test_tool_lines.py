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


# ── point 4: the lines against the engine's live registry ────────────────────────────────────────────────────

lines = part("tool_lines")
ENGINE_CODE = ("tools", "plugins", "agent", "gateway", "hermes_cli", "tui_gateway", "cron")


def _present() -> dict[str, set[str]]:
    """Every tool the engine's live registry has here, and Joyfillia's own (`BrainProvider`), with its fields."""
    import model_tools  # it registers the engine's tools
    from tools.registry import registry

    joybot = part("__init__")
    found = {name: lines.schema_fields((registry.get_schema(name) or {}).get("parameters"))
             for name in registry.get_all_tool_names()}
    for schema in joybot.BrainProvider.get_tool_schemas(None):
        found[schema["name"]] = lines.schema_fields(schema.get("parameters"))
    return found


def _named_in_the_engines_code(names: set[str]) -> set[str]:
    """Which of `names` the engine's own code writes as a quoted name: a tool of an optional part of the engine
    that is not installed here is named there; a made-up one is not."""
    root = Path(__file__).resolve().parents[2]
    wanted = {name: (f'"{name}"', f"'{name}'") for name in names}
    found: set[str] = set()
    for top in ENGINE_CODE:
        for path in (root / top).rglob("*.py"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            found |= {name for name, quoted in wanted.items() if name not in found and any(q in text for q in quoted)}
            if found == set(names):
                return found
    return found


def _differences(table: dict, present: dict[str, set[str]], named: set[str] | None = None) -> list[str]:
    """What a table says that the engine does not, or the engine has that the table does not say."""
    problems = [f"{name}: a tool with no line" for name in sorted(set(present) - set(table))]
    for name in sorted(set(present) & set(table)):
        declared = {field for field, opens in table[name].items() if opens.declared}
        problems += [f"{name}.{field}: a field with no line" for field in sorted(present[name] - declared)]
        problems += [f"{name}.{field}: a line for a field the tool does not have" for field in sorted(declared - present[name])]
    absent = set(table) - set(present)
    known = _named_in_the_engines_code(absent) if named is None else named
    problems += [f"{name}: a line for a tool no install of the engine has" for name in sorted(absent - known)]
    return problems


def test_every_tool_of_the_live_registry_has_a_line_and_every_field_of_it_is_on_the_line():
    assert _differences(lines.LINES, _present()) == []


def test_a_line_taken_out_a_made_up_tool_or_a_renamed_field_fails():
    present = _present()
    table = dict(lines.LINES)
    del table["text_to_speech"]
    assert _differences(table, present) == ["text_to_speech: a tool with no line"]
    assert _differences(lines.LINES, {**present, "made_up_tool": {"path"}}) == ["made_up_tool: a tool with no line"]
    renamed = {**present, "vision_analyze": (present["vision_analyze"] - {"image_url"}) | {"image_path"}}
    assert _differences(lines.LINES, renamed) == ["vision_analyze.image_path: a field with no line",
                                                  "vision_analyze.image_url: a line for a field the tool does not have"]
    made_up = {**lines.LINES, "made_up_tool": {"path": lines.Opens(lines.TEXT)}}
    assert _differences(made_up, present) == ["made_up_tool: a line for a tool no install of the engine has"]


def test_a_tool_of_an_optional_part_not_installed_here_is_not_a_made_up_one():
    present = _present()
    without = {name: one for name, one in present.items() if not name.startswith("feishu_")}
    assert _differences(lines.LINES, without) == []
    assert "send_message" not in present and "send_message" in lines.LINES  # named by the engine's code only
