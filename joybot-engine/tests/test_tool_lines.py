"""Every tool of the engine has a line that says what it opens (brief 220).

Four times a tool the guard's rule did not know made the hole (review 194, rounds 3 to 6). The lines are in
`tool_lines.py`; `own_places.py` judges by them. A tool with no line meets the widest reading.
"""

from __future__ import annotations

import base64
import os
from pathlib import Path

import pytest
from conftest import part
from test_guard_notes import _stand as stand_at_work
from test_guard_notes import _verdict, cakes, company  # cakes, company are fixtures
from test_own_places import ORDINARY_FIELDS, ORDINARY_TEXT, judged, world  # world is a fixture

own = part("own_places")
guard = part("guard")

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
    for name, shown in _dynamic_fields(registry).items():
        found[name] |= shown
    for schema in joybot.BrainProvider.get_tool_schemas(None):
        found[schema["name"]] = lines.schema_fields(schema.get("parameters"))
    return found


def _dynamic_fields(registry) -> dict[str, set[str]]:
    """What each tool's `dynamic_schema_overrides` show, as set up here and with every setting that adds a field
    switched on (review 222, block 3)."""
    import pytest as _pytest  # a MonkeyPatch of its own: undone before the lines are compared
    import tools.browser_use_cli as browser
    import tools.file_tools as files
    import tools.image_generation_tool as image
    import tools.tts_tool as speech
    import tools.video_generation_tool as video

    class _Maker:
        name = "fal"

        def capabilities(self):
            return {"modalities": ["image", "text"], "max_reference_images": 3,
                    **{flag: True for flag, _key, _param in video._CAPABILITY_PARAMS}}

        def list_models(self):
            return []

        def default_model(self):
            return "m"

    switched = ({}, {"modalities": ["image", "text"], "max_reference_images": 4, "supports_upscale": True,
                     "creative_controls": list(image._CREATIVE_CONTROL_PARAMS)},
                {"modalities": ["image", "text"], "max_reference_images": 4, "source_image_role": "style"})
    found: dict[str, set[str]] = {}
    for capabilities in switched:
        with _pytest.MonkeyPatch.context() as patch:
            if capabilities:
                patch.setattr(image, "_active_image_capabilities", lambda c=capabilities: c)
                patch.setattr(video, "_resolve_active_provider", _Maker)
                patch.setattr(video, "_read_configured_video_model", lambda: None)
                patch.setattr(speech, "elevenlabs_voice_selection_active", lambda: True)
                patch.setattr(files, "_is_openai_family_main", lambda: True)
                patch.setattr(browser, "_real_profile_consented", lambda: True)
            for name in registry.get_all_tool_names():
                entry = registry._tools.get(name)
                overrides = getattr(entry, "dynamic_schema_overrides", None)
                shown = overrides() if overrides is not None else None
                if isinstance(shown, dict) and isinstance(shown.get("parameters"), dict):
                    found.setdefault(name, set()).update(lines.schema_fields(shown["parameters"]))
    return found


def test_the_registry_test_sees_what_a_dynamic_schema_shows():
    """Review 222, block 3: with a picture model that edits, `image_generate` shows its source pictures."""
    present = _present()
    assert {"image_url", "reference_image_urls", "upscale"} <= present["image_generate"]
    assert {"image_url", "reference_image_urls", "negative_prompt"} <= present["video_generate"]
    assert {"mode", "patch"} <= present["patch"] and "voice_id" in present["text_to_speech"]
    table = {**lines.LINES, "image_generate": {name: opens for name, opens in lines.LINES["image_generate"].items()
                                               if name != "reference_image_urls"}}
    assert _differences(table, present) == ["image_generate.reference_image_urls: a field with no line"]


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


# ── point 3: a tool with no line ─────────────────────────────────────────────────────────────────────────────

HELD_FROM_THE_DATA_FOLDER = ("joybot-low-off", "plugins/joybot/__init__.py", "joybot/brain.db", "config.yaml",
                             "kanban.db", "profiles/gina/SOUL.md", "tools/python/x.py", "./config.yaml",
                             "PLUGINS/joybot/__init__.py", "conf*.yaml")
"""What a tool Joyfillia does not know may write, read from the engine's folder standing in the data folder."""


def _unknown(world, args, **more):
    return judged(world, "a_plugins_tool", args, **more)


@pytest.mark.parametrize("value", HELD_FROM_THE_DATA_FOLDER)
def test_a_tool_with_no_line_is_held_where_a_field_read_from_the_engines_folder_lands_on_joyfillias_files(
        world, monkeypatch, value):
    _stand(world, monkeypatch, "the data folder")
    for home in (world["frank"], world["root"]):
        held = _unknown(world, {"name": value}, home=home)
        assert isinstance(held, own.UnknownTool), (value, home, held)
        assert held.explained() == own.UNKNOWN_TOOL


def test_a_tool_with_no_line_is_held_for_a_climb_out_of_the_engines_folder_and_is_not_read_from_the_home(
        world, monkeypatch):
    _stand(world, monkeypatch, "hermes-agent in it")
    assert isinstance(_unknown(world, {"to": "../joybot-low-off"}), own.UnknownTool)
    assert isinstance(_unknown(world, {"items": [{"file": "../plugins/joybot/__init__.py"}]}), own.UnknownTool)
    monkeypatch.chdir(world["cakes"])
    # Send-back 1 (the orchestrator's ruling, point 3): a tool with no line is not read from the Agent's home.
    for value in ("SOUL.md", "config.yaml", "plugins/joybot/__init__.py"):
        assert _unknown(world, {"file": value}, home=world["frank"]) is None, value


def test_a_tool_with_a_line_meets_its_line_and_not_the_widest_reading(world, monkeypatch):
    _stand(world, monkeypatch, "the data folder")
    for tool, args in (("web_search", {"query": "config.yaml"}), ("memory", {"target": "plugins/joybot/x"}),
                       ("kanban_comment", {"task_id": "t1", "body": "joybot-low-off"})):
        assert judged(world, tool, args) is None, tool


ORDINARY_CONNECTOR_CALLS = [
    ("mcp__joybot_mail_1__send_message", {"to": ["ann@example.com"], "subject": "Reset your password",
                                          "body": "Hi Ann,\nthe cookie recipe: 3/4 cup sugar."}),
    ("mcp__joybot_mail_1__search_mail", {"query": "from:ann subject:token", "folder": "INBOX"}),
    ("mcp__calendar__create_event", {"title": "Bake: 10:30", "when": "2026-11-27T10:30:00", "note": "cron"}),
    ("mcp__notes__save", {"title": "skills", "body": "memories of the bakery"}),
    ("a_plugins_tool", {"name": "hello.mp3", "folder": "sessions"}),
]
"""Brief 220: what a connector's tools give in their fields, with words that are names in the data folder."""


REVIEWERS_NAMED_CALLS = [
    ("mcp__forms__fill", {"field": "auth"}),
    ("mcp__github__get_file", {"path": "config.yaml"}),
    ("mcp__github__get_file", {"path": "plugins/menu/index.js"}),
    ("mcp__docs__create", {"title": "SOUL.md"}),
    ("mcp__db__query", {"database": "state.db"}),
]
"""Review 222, point 7: the 5 of the reviewer's 22 ordinary connector calls that asked (the other 17 are not written
down in the review)."""


def _no_line_calls() -> list[tuple[str, dict]]:
    """The fixture calls of tools with no line: the reviewer of 194's, mine, and review 222's five."""
    every = [*ORDINARY_TEXT, *ORDINARY_FIELDS, *ORDINARY_CONNECTOR_CALLS, *REVIEWERS_NAMED_CALLS]
    return [(tool, args) for tool, args in every if lines.line(tool) is None]


def _asked(world, calls) -> int:
    return sum(1 for tool, args in calls
               if any(judged(world, tool, args, base=base, home=world["frank"]) is not None
                      for base in (world["cakes"], world["owner"])))


def test_what_ordinary_calls_of_tools_with_no_line_cost_where_the_engine_stands(world, monkeypatch, tmp_path):
    """Send-back 1 (the orchestrator's ruling): counted for the Report. Asked where somebody watches; refused in a Loop
    or a Task. 11 of mine and the reviewer of 194's, and review 222's 5."""
    mine, named = _no_line_calls()[:-5], _no_line_calls()[-5:]
    assert (len(mine), len(named)) == (11, 5)
    _stand(world, monkeypatch, "the data folder")
    assert (_asked(world, mine), _asked(world, named)) == (9, 5)  # every one with a relative text: clause 2
    install = _stand(world, monkeypatch, "hermes-agent in it")
    monkeypatch.setattr(own, "_engine_install", lambda: str(install))  # the packaged app's engine
    assert (_asked(world, mine), _asked(world, named)) == (9, 5)
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)  # brief 223: the engine's process in a folder of its own
    assert (_asked(world, mine), _asked(world, named)) == (0, 0)


def test_where_the_engine_stands_in_the_data_folder_or_its_install_in_it_every_relative_value_is_held(
        world, monkeypatch, tmp_path):
    """Send-back 1, clause 2: a new `colorsys.py` there is imported by the engine (review 222, block 4)."""
    for value in ("hello", "colorsys.py", "notes/today.txt", "2026-11-25T10:30:00"):
        _stand(world, monkeypatch, "the data folder")
        assert isinstance(_unknown(world, {"v": value}), own.UnknownTool), value
        install = _stand(world, monkeypatch, "hermes-agent in it")
        monkeypatch.setattr(own, "_engine_install", lambda i=install: str(i))
        assert isinstance(_unknown(world, {"v": value}), own.UnknownTool), value
        monkeypatch.undo()
    checkout = tmp_path / "a-developers-copy"
    checkout.mkdir()
    monkeypatch.chdir(checkout)
    monkeypatch.setattr(own, "_engine_install", lambda: str(checkout))  # an install outside the data folder
    assert _unknown(world, {"v": "colorsys.py"}) is None
    monkeypatch.setattr(own, "_engine_install", lambda: None)  # where it cannot be told: held
    assert isinstance(_unknown(world, {"v": "hello"}), own.UnknownTool)


def test_what_a_tool_with_no_line_meets_is_said_in_words_of_its_own(world):
    held = own.UnknownTool(workspace="", folder="", path="a_plugins_tool", elsewhere=True)
    assert held.explained() == own.UNKNOWN_TOOL and "does not know this tool yet" in own.UNKNOWN_TOOL
    assert held.refusal().startswith(own.UNKNOWN_TOOL) and "Nothing was done" in held.refusal()
    assert held.headline() and held.headline() in own.UNKNOWN_TOOL


@pytest.mark.parametrize("where", ["a Member's Loop run", "an Agent's Task", "a Member in a standing conversation"])
def test_through_the_hook_a_tool_with_no_line_asks_where_somebody_watches_and_is_refused_where_nobody_does(
        company, monkeypatch, where):
    more = stand_at_work(company, monkeypatch, where)
    monkeypatch.chdir(company["root"])  # the engine's process stands in the data folder
    answer = guard.before_tool(tool_name="a_plugins_tool", args={"file": "plugins/joybot/__init__.py"},
                               tool_call_id="u1", session_id="s_220", **more)
    if where == "a Member in a standing conversation":
        assert _verdict(answer) == "asked", answer
        card = answer["message"]
        assert own.UNKNOWN_TOOL.split(",", 1)[0] in card
        assert str(company["root"]) not in card and "plugins/joybot" not in card and "__init__" not in card
    else:
        assert _verdict(answer) == "refused", answer
        assert answer["message"] == own.UnknownTool(workspace="", folder="", path="", elsewhere=True).refusal()


def test_the_card_for_a_tool_with_no_line_never_carries_a_path_of_the_data_folder_or_a_keys_name(company, monkeypatch):
    stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    monkeypatch.chdir(company["root"])
    (company["root"] / ".env").write_text("A_KEY=made-up\n")
    for args in ({"file": ".env"}, {"file": "joybot/brain.db"}, {"names": ["x", "auth.json"]}):
        answer = guard.before_tool(tool_name="a_plugins_tool", args=args, tool_call_id="u2", session_id="s_220")
        assert _verdict(answer) == "asked", (args, answer)
        for told in (str(company["root"]), ".env", "brain.db", "auth.json", "made-up"):
            assert told not in answer["message"], (args, told)


# ── the fields found by the lines (brief 220) ────────────────────────────────────────────────────────────────

A_PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def test_a_picture_handed_to_a_child_is_read_from_the_engines_folder_and_judged_there(world, monkeypatch):
    """`delegate_task`'s pictures: the engine reads a relative one from its own folder (`agent/image_routing.py`)."""
    from agent.image_routing import build_native_content_parts

    picture = world["gina"] / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(A_PIXEL)
    _stand(world, monkeypatch, "the data folder")
    relative = "profiles/gina/image_cache/pic.png"
    parts, skipped = build_native_content_parts("look", [relative], [])
    assert skipped == [] and any(part.get("type") == "image_url" for part in parts)  # the engine hands it on
    for args in ({"tasks": [{"goal": "look", "images": [relative]}]}, {"goal": "look", "images": [relative]},
                 {"tasks": [{"goal": "a", "images": ["https://example.com/a.png"]}, {"goal": "b", "images": relative}]}):
        assert judged(world, "delegate_task", args, home=world["frank"]) is not None, args
    own_picture = world["root"] / "skills" / "baking" / "cake.png"
    own_picture.parent.mkdir(parents=True)
    own_picture.write_bytes(A_PIXEL)
    assert judged(world, "delegate_task", {"tasks": [{"goal": "look", "images": ["skills/baking/cake.png"]}]},
                  home=world["root"]) is None


@pytest.mark.parametrize("stands", ["the data folder", "hermes-agent in it"])
def test_a_file_shown_in_the_preview_pane_is_read_from_the_engines_folder_and_judged_there(world, monkeypatch, stands):
    """`desktop_preview` shows a file path, and its `read` gives the Agent the text (`open_preview_tool.py`)."""
    from tools.open_preview_tool import _local_fs_path

    where = _stand(world, monkeypatch, stands)
    climb = "" if stands == "the data folder" else "../"
    for name in ("config.yaml", "profiles/gina/SOUL.md", "joybot/brain.db"):
        assert os.path.realpath(_local_fs_path(climb + name)) == os.path.realpath(where / (climb + name))
        assert judged(world, "desktop_preview", {"action": "open", "url": climb + name}) is not None, name
    assert judged(world, "desktop_preview", {"action": "open", "url": "https://example.com/menu"}) is None


# ── review 194, round 6: the should-fixes ────────────────────────────────────────────────────────────────────

SKILL_KEYS_WITH_NO_ENDING = ("google/access_token", "google/refresh_token", "google/client_secret", "api/mytoken",
                             "deploy/db_password", "web/session_cookie", "accounts/oauth_credentials")
"""Review 194, round 6, point 4: a key file with no ending and a longer name, inside `skills/`."""


@pytest.mark.parametrize("relative", SKILL_KEYS_WITH_NO_ENDING)
def test_a_key_file_with_no_ending_and_a_longer_name_under_skills_is_refused(world, relative):
    frank = world["frank"]
    path = frank / "skills" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("made-up\n")
    assert judged(world, "read_file", {"path": str(path)}, home=frank) is not None, relative
    skill, _, inner = relative.partition("/")
    assert judged(world, "skill_view", {"name": skill, "file_path": inner}, home=frank) is not None, relative
    assert judged(world, "search_files", {"path": str(frank / "skills" / skill), "pattern": "m"},
                  home=frank) == own.KEY_BELOW


def test_a_folder_of_a_skill_whose_longer_name_says_a_sign_in_word_is_still_read(world):
    frank = world["frank"]
    for folder in ("mcp-oauth-remote-gateway", "1password", "google_token_tools"):
        page = frank / "skills" / folder / "SKILL.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("Steps.\n")
        assert judged(world, "read_file", {"path": str(page)}, home=frank) is None, folder
        assert judged(world, "search_files", {"path": str(page.parent), "pattern": "S"}, home=frank) is None, folder


def test_a_small_data_picture_and_a_relative_workspace_picture_go_where_the_engine_stands_in_the_data_folder(
        world, monkeypatch):
    (world["cakes"] / "site" / "cake.png").write_bytes(A_PIXEL)
    data = "data:image/png;base64," + base64.b64encode(A_PIXEL * 50).decode()
    for stands in ("the data folder", "hermes-agent in it"):
        _stand(world, monkeypatch, stands)
        for home in (world["frank"], world["root"]):
            for reader, field in (("vision_analyze", "image_url"), ("video_analyze", "video_url")):
                for picture in (data, "site/cake.png"):
                    assert judged(world, reader, {field: picture}, home=home) is None, (stands, home, picture[:30])
            assert judged(world, "delegate_task", {"tasks": [{"goal": "g", "images": [data, "site/cake.png"]}]},
                          home=home) is None
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "vision_analyze", {"image_url": "joybot/brain.db"}, home=world["frank"]) is not None


def _stand_inside(world, monkeypatch) -> Path:
    """The engine's process in a folder of the data folder that is neither the data folder nor the engine's install:
    only the narrowed reading and clause 1 apply."""
    inside = world["root"] / "elsewhere-inside"
    inside.mkdir(exist_ok=True)
    monkeypatch.chdir(inside)
    return inside


def test_a_tool_with_no_line_is_held_for_a_folder_that_is_in_the_data_folder_by_any_name(world, monkeypatch):
    inside = _stand_inside(world, monkeypatch)
    (inside / "audio_cache").mkdir()
    assert isinstance(_unknown(world, {"to": "audio_cache/x.mp3"}), own.UnknownTool)
    assert _unknown(world, {"to": "audio_cachex/x.mp3"}) is None


NEW_NAMES_HELD = ("colorsys.py", ".container-mode", "Settings.JSON", "x.toml.", "run.CMD", "lib.pth", "a.yaml:x",
                  "joybot", "PROFILES", "plugins", "kanban", ".", "./")
"""Send-back 1, clause 1: a new single name a tool with no line may not make where it lands in the data folder."""


@pytest.mark.parametrize("value", NEW_NAMES_HELD)
def test_a_new_name_the_engine_may_run_or_read_is_held_for_a_tool_with_no_line(world, monkeypatch, value):
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"name": value}), own.UnknownTool), value


def test_a_new_name_the_engine_neither_runs_nor_reads_goes(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    for value in ("notes.txt", "hello", "photo.png", "Reset your password", "joybots", "report.pdf"):
        assert _unknown(world, {"name": value}) is None, value


def test_a_key_file_with_no_ending_is_refused_by_its_name_through_a_skill_kept_elsewhere(world):
    assert judged(world, "skill_view", {"name": "kept-elsewhere", "file_path": "access_token"}) is not None
    assert judged(world, "skill_view", {"name": "kept-elsewhere", "file_path": "references/oauth-setup.md"}) is None


def test_a_tool_with_no_line_given_the_folder_itself_is_held(world, monkeypatch):
    """Send-back 1, clause 1 reverses brief 220's own choice: `.` is held (it may write into it by any name)."""
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"delimiter": "."}), own.UnknownTool)
    monkeypatch.chdir(world["cakes"])  # where the engine stands outside the data folder, `.` lands nowhere of ours
    assert _unknown(world, {"delimiter": "."}) is None


def test_where_the_books_cannot_be_read_a_tool_with_no_line_is_refused_in_the_hooks_own_words(company, monkeypatch):
    stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    monkeypatch.chdir(company["root"])
    answer = guard._tool_fallback(tool_name="a_plugins_tool", args={"file": "plugins/joybot/__init__.py"},
                                  tool_call_id="u3", session_id="s_220")
    assert isinstance(answer, dict) and answer["action"] == "block", answer


def test_what_is_typed_into_a_running_command_is_read_as_a_command(world):
    """`process_manage`'s line: `data` is a command when the call writes or submits it (brief 183's rule, on the line)."""
    for action in ("write", "submit"):
        typed = {"action": action, "session_id": "p1", "data": "hermes config set model.api_key x"}
        assert judged(world, "process_manage", typed) == own.ENGINE_REFUSED, action
    assert judged(world, "process_manage", {"action": "poll", "session_id": "p1",
                                            "data": "hermes config set model.api_key x"}) is None


# ── send-back 1 (review 222) ─────────────────────────────────────────────────────────────────────────────────

LONG = "." + "/" * 32_800
"""Review 222, block 1: a field longer than the longest path, which the engine's own path library makes short."""


@pytest.mark.parametrize("name", ["joybot-low-off", "plugins/joybot/__init__.py"])
def test_a_path_field_too_long_to_read_is_held_never_skipped(world, monkeypatch, name):
    from tools.tts_tool import _resolve_output_base

    where = _stand(world, monkeypatch, "the data folder")
    picked, error = _resolve_output_base(LONG + name, "edge", None, False)
    assert error is None and os.path.realpath(picked) == os.path.realpath(where / name)  # the engine writes there
    assert judged(world, "text_to_speech", {"text": "hi", "output_path": LONG + name}) == own.NOT_CHECKED
    for reader, field in (("vision_analyze", "image_url"), ("desktop_preview", "url")):
        assert judged(world, reader, {field: LONG + name}) == own.NOT_CHECKED, reader
    assert judged(world, "delegate_task", {"tasks": [{"goal": "g", "images": [LONG + name]}]}) == own.NOT_CHECKED
    held = _unknown(world, {"file": LONG + name})
    assert held is not None, "a tool with no line"


def test_a_value_of_a_tool_with_no_line_that_cannot_be_read_is_held(world, monkeypatch):
    """Send-back 1, point 1 (no other place where "cannot read" means "go"): a variable that is not set is not filled
    by a tool's code, so the value is read as it is written; a folder that cannot be listed may hold any name."""
    monkeypatch.delenv("NOT_SET_220", raising=False)
    inside = _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"file": "x/$NOT_SET_220/../../config.yaml"}), own.UnknownTool)
    assert isinstance(_unknown(world, {"file": "x/%NOT_SET_220%/../../config.yaml"}), own.UnknownTool)
    assert _unknown(world, {"price": "costs $5/month"}) is None  # ordinary text with a sign in it still goes
    shut = inside / "shut"
    (shut / "inner").mkdir(parents=True)
    monkeypatch.setattr(own.os, "listdir", lambda folder: (_ for _ in ()).throw(PermissionError(folder)))
    assert isinstance(_unknown(world, {"file": "inner/notes.txt"}), own.UnknownTool)


def test_the_picture_makers_read_their_source_pictures_from_the_engines_folder_and_are_judged_there(world, monkeypatch):
    """Review 222, block 2: `image_generate` and `video_generate` read `image_url` and `reference_image_urls` through
    the picture readers' resolver (`tools/image_generation_tool.py:_inline_fal_sources`)."""
    from tools.image_generation_tool import _inline_fal_sources

    picture = world["gina"] / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(A_PIXEL)
    _stand(world, monkeypatch, "the data folder")
    relative = "profiles/gina/image_cache/pic.png"
    assert _inline_fal_sources([relative])[0].startswith("data:image/")  # the engine hands gina's picture on
    for tool in ("image_generate", "video_generate"):
        for args in ({"prompt": "p", "image_url": relative}, {"prompt": "p", "reference_image_urls": [relative]},
                     {"prompt": "p", "reference_image_urls": relative}):
            assert judged(world, tool, args, home=world["frank"]) is not None, (tool, args)
        assert judged(world, tool, {"prompt": "p", "image_url": "https://example.com/a.png"}) is None


@pytest.mark.parametrize("data", [["\"';hermes config set model.api_key x #"],
                                  {"a": "\"';hermes config set model.api_key x #"}])
def test_what_is_typed_into_a_running_command_is_read_as_the_engine_types_it(world, data):
    """Review 222, point 6: the engine types `str(data)` (`tools/process_registry.py:_SESSION_ACTIONS`)."""
    for action in ("write", "submit"):
        typed = {"action": action, "session_id": "p1", "data": data}
        assert judged(world, "process_manage", typed) == own.ENGINE_REFUSED, (action, data)


WINDOWS = os.name == "nt"


def test_a_part_that_may_be_a_short_name_and_cannot_be_resolved_is_held(world, monkeypatch):
    """Review 222, point 5: a part with `~` and a digit is resolved against the disk; one that cannot be is held."""
    _stand(world, monkeypatch, "the data folder")
    assert isinstance(_unknown(world, {"file": "MCP-TO~1/x.json"}), own.UnknownTool)
    assert judged(world, "vision_analyze", {"image_url": "PROFIL~1/gina/pic.png"}) is not None
    assert judged(world, "desktop_preview", {"url": "JOYBOT~1/brain.db"}) is not None


@pytest.mark.skipif(not WINDOWS, reason="short names are Windows's")
def test_a_short_name_read_from_the_engines_folder_is_written_long_before_it_is_judged(world, monkeypatch):
    import ctypes

    (world["root"] / "mcp-tokens").mkdir()
    (world["root"] / "mcp-tokens" / "x.json").write_text("{}\n")
    room = ctypes.create_unicode_buffer(1024)
    assert ctypes.windll.kernel32.GetShortPathNameW(str(world["root"] / "mcp-tokens"), room, 1024)
    short = os.path.basename(room.value)
    if short.casefold() == "mcp-tokens":
        pytest.skip("this drive keeps no short names")
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "desktop_preview", {"url": f"{short}\\x.json"}) is not None
    assert judged(world, "vision_analyze", {"image_url": f"{short}\\x.json"}) is not None
    assert isinstance(_unknown(world, {"file": f"{short}\\x.json"}), own.UnknownTool)
