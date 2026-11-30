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


TESTS = Path(__file__).parent


def _reviewers_calls() -> list[tuple[str, dict]]:
    """Review 222's 22 ordinary calls of connector tools, from its data file (`ordinary_review222.txt`)."""
    import json

    text = (TESTS / "ordinary_review222.txt").read_text(encoding="utf-8")
    return [tuple(json.loads(line)) for line in text.splitlines() if line.strip() and not line.startswith("#")]


def _no_line_calls() -> list[tuple[str, dict]]:
    """The fixture calls of tools with no line: the reviewer of 194's and mine."""
    every = [*ORDINARY_TEXT, *ORDINARY_FIELDS, *ORDINARY_CONNECTOR_CALLS]
    return [(tool, args) for tool, args in every if lines.line(tool) is None]


def _asked(world, calls, bases=None) -> int:
    bases = bases or (world["cakes"], world["owner"])
    return sum(1 for tool, args in calls
               if any(judged(world, tool, args, base=base, home=world["frank"]) is not None for base in bases))


def test_what_ordinary_calls_of_tools_with_no_line_cost_where_the_engine_stands(world, monkeypatch, tmp_path):
    """Counted for the Report: asked where somebody watches, refused in a Loop or a Task. My 11, and review 222's
    22 at the five stands of its table (send-back 2)."""
    mine, theirs = _no_line_calls(), _reviewers_calls()
    assert (len(mine), len(theirs)) == (11, 22)
    at_work, d_or_home = (world["cakes"],), (world["root"], world["frank"])
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    counted = {}
    _stand(world, monkeypatch, "the data folder")
    counted["the data folder"] = (_asked(world, mine), _asked(world, theirs, at_work))
    install = _stand(world, monkeypatch, "hermes-agent in it")
    monkeypatch.setattr(own, "_engine_install", lambda: str(install))  # the packaged app's engine
    counted["its install in it"] = (_asked(world, mine), _asked(world, theirs, at_work))
    monkeypatch.chdir(world["frank"])
    counted["an Agent's home"] = (_asked(world, mine), _asked(world, theirs, at_work))
    _stand_inside(world, monkeypatch)
    counted["another folder of it"] = (_asked(world, mine), _asked(world, theirs, at_work))
    monkeypatch.chdir(empty)  # brief 223: the engine's process in a folder of its own
    counted["an empty folder"] = (_asked(world, mine), _asked(world, theirs, (world["cakes"], world["owner"])))
    counted["outside, the Agent in it"] = (_asked(world, mine, d_or_home), _asked(world, theirs, d_or_home))
    expected = {**COUNTED, "an empty folder": (0, 1)} if _case_blind(world) else COUNTED  # review 222's call 17
    assert counted == expected, repr(counted)


def _case_blind(world) -> bool:
    """Whether this disk reads a name in any case as the same name, as Windows's does: the data folder in another case."""
    return world["root"].with_name(world["root"].name.swapcase()).exists()


def test_a_word_that_names_the_data_folder_from_a_workspace_is_held_in_whatever_case_the_disk_reads_it(
        world, monkeypatch, tmp_path):
    """Send-back 2, Windows, item 5: review 222's call 17 (`"from": "Home"`) is held where the engine stands in an
    empty folder only on Windows. There names are case-blind, and from the Workspace that is the Owner's home
    `Home` is the data folder (named `home` here); on Linux it names nothing. The same rule, shown on both: the data
    folder's own spelling is held."""
    route = {"from": "Home", "to": "Bakery, 3 High St.", "mode": "walk"}
    assert _reviewers_calls()[17] == ("mcp__maps__route", route)
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)

    def held(word: str) -> bool:
        call = {**route, "from": word}
        return judged(world, "mcp__maps__route", call, base=world["owner"], home=world["frank"]) is not None

    assert world["root"].name == "home"
    assert held("home")
    assert held("Home") is _case_blind(world)
    if WINDOWS:
        assert held("Home")  # the orchestrator's Windows 11 run, 26 November 2026


COUNTED = {"the data folder": (11, 22), "its install in it": (11, 22), "an Agent's home": (4, 12),
           "another folder of it": (4, 12), "an empty folder": (0, 0), "outside, the Agent in it": (8, 19)}
"""Measured on Linux, for the Report (send-back 2). Brief 228: my 11 in the data folder or its install, 9 to 11. The true
reason (review 222, round 4): under clause 2 a key of one word is not text, so every call with an argument is held
there and only `{}` goes; `{"profile": true}` and `{"profile": "/"}` are held by their key. Review 222's 22 are
unchanged at every stand, after send-back 1 too (a scheme other than `http` or `https` is no longer text). On a disk
that reads names in any case (Windows) their call 17 is held in the empty folder too: the test after this one."""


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

HOME_RULES = ["POSIX's", "Windows's"]


def _home_rule(monkeypatch, tmp_path, rule: str) -> None:
    """Whose rule says where the home is. Windows's: Python's `expanduser` reads `USERPROFILE` and never `HOME`
    (Python 3.8 on), as the app's `os.homedir()` does (`hardening.ts:429-430`); here the runner's own profile is
    somewhere else, as on the orchestrator's Windows run (send-back 2). POSIX's: `HOME`."""
    if rule == "Windows's":
        import ntpath

        monkeypatch.setattr(os.path, "expanduser", ntpath.expanduser)
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "the-runners-own-profile"))


def _owners_home(monkeypatch, folder) -> None:
    """The Owner's home, set the way each system reads it: `HOME` on POSIX, `USERPROFILE` on Windows (send-back 2: a
    test that set `HOME` alone tested the runner's own profile on Windows)."""
    monkeypatch.setenv("HOME", str(folder))
    monkeypatch.setenv("USERPROFILE", str(folder))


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


# ── send-back 2 (review 222, round 2) ─────────────────────────────────────────────────────────────────────────────

SPECIAL_FIELDS = sorted({*part("vault")._COMMAND_FIELDS, *own.AGENT_FIELDS, *own.SESSION_FIELDS, "deliver",
                         "failure_deliver", "action", "path"})
"""Every field name `own_places` reads by its name for a call (`_named_strings`' command fields, `_agents_named`'s,
`_typed`'s `action`), and `path` as the one the reviewer compared them with."""


@pytest.mark.parametrize("field", SPECIAL_FIELDS)
def test_no_field_name_of_a_tool_with_no_line_escapes_the_two_clauses(world, monkeypatch, field):
    """Review 222, round 2, the block: `{"script": "joybot-low-off"}`, `{"code": "colorsys.py"}` went."""
    for value in ("joybot-low-off", "colorsys.py", ".container-mode", "hello", {"path": "plugins/joybot/x.py"},
                  ["notes.txt"]):
        _stand(world, monkeypatch, "the data folder")
        assert _unknown(world, {field: value}) is not None, ("clause 2", field, value)
    _stand_inside(world, monkeypatch)
    for value in ("joybot-low-off", "colorsys.py", ".container-mode", {"file": "lib.pth"}, ["run.cmd"]):
        assert _unknown(world, {field: value}) is not None, ("clause 1", field, value)
    assert _unknown(world, {field: "notes.txt"}) is None  # an ordinary new name still goes


@pytest.mark.parametrize("value", ["colorsys/__init__.py", "x/.container-mode", "notes/run.CMD", ".hermes/bin/hermes",
                                   "skill-bundles/x.txt", "lsp/bin/prog", "pending_messages/x", "venv/Lib/x",
                                   "notes/mcp-tokens", "keys/id_ed25519", "x/server.PEM"])
def test_a_new_folder_whose_first_or_last_part_the_engine_may_run_or_read_is_held(world, monkeypatch, value):
    """Review 222, round 2, fix 1: the new-name rule reads the first and the last part, not only a single name."""
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"to": value}), own.UnknownTool), value


def test_a_new_folder_with_an_ordinary_file_in_it_still_goes(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    for value in ("notes/today.txt", "Invoices/2026", "CK-01/red", "kigali/site", "photos/cake.png"):
        assert _unknown(world, {"to": value}) is None, value


FLOOR_PLACES = [("kanban_create", "workspace_path"), ("desktop_project", "path"), ("cronjob_manage", "workdir"),
                ("cronjob_manage", "interpreter")]


@pytest.mark.parametrize(("tool", "field"), FLOOR_PLACES)
def test_a_place_the_floor_judges_too_long_to_read_is_held(world, tool, field):
    """Review 222, round 2, fix 2: short, it is refused; long, it went."""
    long = str(world["root"]) + "/" * 33_000 + "joybot"
    assert judged(world, tool, {"action": "create", field: str(world["root"] / "joybot")}) is not None
    assert judged(world, tool, {"action": "create", field: long}) == own.NOT_CHECKED


def test_a_long_value_in_any_field_a_line_says_opens_something_is_held_and_in_text_it_goes(world):
    """The sentence in `own_places`' head: a value that cannot be read never goes."""
    long = "a" * 33_000
    for tool, opens in lines.LINES.items():
        for field, how in opens.items():
            if how.how in (lines.TEXT, lines.COMMAND, lines.TYPED) or "[]" in field or "." in field:
                continue
            args = {"action": "create", field: long}
            assert judged(world, tool, args) is not None, (tool, field)
    assert judged(world, "send_message", {"target": "telegram", "message": long}) is None  # words


def _engine_names(section: str) -> list[str]:
    """The names of `engine_names_review222.txt` in one of its sections, with each `<…>` filled."""
    fill = {"<module>": "colorsys", "<platform>": "telegram", "<any>": "x", "<program>": "prog", "<id>": "x"}
    names, now = [], None
    for line in (TESTS / "engine_names_review222.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("# ── read by me"):
            now = "read"
        elif line.startswith("# ── held by the rule"):
            now = None
        elif line.startswith("# ── found by a search"):
            now = "found"
        elif now == section and line.strip() and not line.startswith("#"):
            for name in line.split("|")[0].split(","):
                name = name.strip()
                for key, value in fill.items():
                    name = name.replace(key, value)
                names.append(name)
    return names


NOT_OPENED_THERE = {
    "blobs": "below `hosted-room-attachments/` (`gateway/hosted_room_attachments.py:96`), which is held",
    "desktop": "a plugin's own folder (`hermes_cli/desktop_plugin_install.py:172`)",
    "dist": "below `ui-tui/` (`hermes_cli/main_tui_launch.py:135`)",
    "environments": "below `installs/<key>/` (`pm/environments.py:38`), which is held",
    "live": "below `cache/` (`tools/delegation_live_log.py:51`)",
    "memory": "below the engine's `plugins/` (`hermes_cli/web_server_dashboard.py:559`)",
    "metrics.sqlite3": "below `telemetry/` (`hermes_cli/observability/shared_metrics.py:212`), which is held",
    "model-providers": "below a home's `plugins/` (`hermes_cli/plugins_cmd.py:855`), already held",
    "neutts_samples": "below the engine's `tools/` (`tools/tts_tool_local.py:24`)",
    "outbox": "below `telemetry/` (`hermes_cli/observability/shared_metrics.py:214`), which is held",
    "prebuilds": "below `node_modules/node-pty/` (`hermes_cli/main_desktop.py:97`)",
    "sidecar": "a plugin's own folder (`plugins/platforms/photon/sidecar_paths.py:22`)",
    "vendor": "a plugin's own folder (`plugins/config_backends/remote/values.py:27`)",
    "web_dist": "below the engine's `hermes_cli/` (`hermes_cli/web_server.py:66`)",
}
"""Of the 71 names review 222 found and did not read: those the engine opens below a folder, not at the top of the
data folder, a home or its install (read on 26 November 2026)."""


@pytest.mark.parametrize("name", [*_engine_names("read"), *(n for n in _engine_names("found") if n not in
                                                                 NOT_OPENED_THERE)])
def test_a_name_the_engine_opens_at_the_top_of_its_folders_is_held_as_a_new_name(world, monkeypatch, name):
    """Review 222, round 2, fix 3, read from its data file: the next engine update changes that file."""
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"name": name}), own.UnknownTool), name


def test_the_engine_names_are_counted_as_read():
    found = _engine_names("found")
    assert len(_engine_names("read")) >= 19 and len(found) == 71
    assert set(NOT_OPENED_THERE) <= set(found)


@pytest.mark.parametrize("ending", [".vbe", ".jse", ".wsf", ".wsh", ".msc"])
def test_a_windows_shells_other_endings_are_held_as_new_names(world, monkeypatch, ending):
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"name": "notepad" + ending.upper()}), own.UnknownTool)


CAPABILITY_KEYS = {
    "image_generate": {"aspect_ratio", "creative_controls", "image_url", "max_reference_images", "modalities",
                       "parameters", "prompt", "properties", "reference_image_urls", "source_image_role",
                       "supports_upscale", "text", "upscale"},
    "video_generate": {"audio_always_on", "description", "duration", "enum", "id", "image_url", "max_duration",
                       "max_reference_images", "maximum", "min_duration", "minimum", "modalities", "modality",
                       "parameters", "prompt", "properties", "reference_image_urls", "supports_audio"},
    "browser_exec": {"local", "parameters", "properties"},
    "cronjob_manage": {"description", "parameters", "properties", "script"},
    "delegate_task": {"description", "items", "parameters", "properties", "tasks"},
    "memory": {"description", "enum", "parameters", "properties", "target"},
    "patch": {"mode", "parameters", "patch", "properties"},
    "read_file": {"description"},
    "text_to_speech": {"description", "find_voices", "output_path", "parameters", "properties", "required",
                       "voice_id"},
}
"""Every key each dynamic schema builder reads, as `_dynamic_fields` knows them: a capability it switches on, or a
part of the schema itself. Video's own list of flags (`_CAPABILITY_PARAMS`) is switched on whole."""
_READ_KEY = __import__("re").compile(r"""\.get\(\s*["']([\w-]+)["']|\[\s*["']([\w-]+)["']\s*\]""")


def test_the_registry_test_fails_when_a_schema_builder_reads_a_capability_it_does_not_know():
    """Review 222, round 2, fix 4: the engine keeps no one list of capability flags, so each builder's own code is
    read for the keys it reads."""
    import inspect

    from tools.registry import registry

    _present()
    builders = {name: registry._tools[name].dynamic_schema_overrides for name in registry.get_all_tool_names()
                if getattr(registry._tools.get(name), "dynamic_schema_overrides", None) is not None}
    assert set(builders) == set(CAPABILITY_KEYS)
    for name, builder in builders.items():
        read = {a or b for a, b in _READ_KEY.findall(inspect.getsource(builder))}
        assert read <= CAPABILITY_KEYS[name], (name, read - CAPABILITY_KEYS[name])
    made_up = 'def b(info):\n    if info.get("supports_mask"):\n        return 1\n'
    assert {a or b for a, b in _READ_KEY.findall(made_up)} - CAPABILITY_KEYS["image_generate"] == {"supports_mask"}


def test_long_code_or_a_long_patch_over_many_lines_is_not_held_as_a_place_too_long(world):
    code = "total = 1\n" * 4_000
    assert judged(world, "execute_code", {"code": code}) != own.NOT_CHECKED
    patch = "*** Begin Patch\n*** Add File: site/notes.txt\n" + "+cake\n" * 6_000 + "*** End Patch\n"
    assert judged(world, "patch", {"mode": "patch", "patch": patch}) is None


# ── brief 228: a tool with no line holds every string and every key unless it is shown to be text ────────────────

CODE = "import os\nos.system('echo hi')\n"
"""Review 222, round 3, block 1: a file given as name and content, the name a mapping's key."""


@pytest.mark.parametrize("call", [{"files": {"colorsys.py": CODE}}, {"files": {"joybot-low-off": ""}},
                                  {"files": {".container-mode": "backend=x\nimage=y"}},
                                  {"write": [{"files": {"notes": {"lib.pth": CODE}}}]}])
def test_a_name_given_as_a_mappings_key_is_read_like_a_value(world, monkeypatch, call):
    _stand(world, monkeypatch, "the data folder")
    assert isinstance(_unknown(world, call), own.UnknownTool), ("clause 2", call)
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, call), own.UnknownTool), ("clause 1", call)


def test_an_ordinary_key_and_text_of_several_lines_still_go_under_clause_1(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    assert _unknown(world, {"files": {"notes.txt": CODE, "Invoices 2026": "x"}}) is None


UNFILLED_CLIMBS = ("~x/../config.yaml", "$X228/../colorsys.py", "%X228%/../.env", "~x/../hooks/x/HOOK.yaml",
                   "${X228}/../plugins/joybot/__init__.py", "$env:X228/../joybot-low-off")
"""Review 222, round 3, block 2: a value that starts with a part the guard cannot fill and climbs back."""


@pytest.mark.parametrize("value", UNFILLED_CLIMBS)
def test_a_climb_after_a_part_the_guard_cannot_fill_is_held_for_a_tool_with_no_line(world, monkeypatch, value):
    monkeypatch.delenv("X228", raising=False)
    _stand(world, monkeypatch, "the data folder")
    assert _held(_unknown(world, {"path": value, "content": "a\nb"})), "clause 2"
    _stand_inside(world, monkeypatch)
    assert _held(_unknown(world, {"path": value})), "clause 1"
    monkeypatch.chdir(world["cakes"])  # where neither clause applies, where it lands still cannot be told
    assert _held(_unknown(world, {"path": value})), "neither"


def _held(said) -> bool:
    """The card, or brief 211's refusal of a variable that cannot be filled before a name of ours (`${X}`, `$env:X`)."""
    return isinstance(said, own.UnknownTool) or said == own.NOT_CHECKED


@pytest.mark.parametrize("value", ["-x/../config.yaml", "ab://x/../../joybot-low-off", "$X228/colorsys.py",
                                   "-x/colorsys.py", "~x/.container-mode"])
def test_a_value_that_starts_with_a_sign_is_read_as_written_under_clause_1(world, monkeypatch, value):
    """Review 222, round 3: `-x/../` and `ab://x/../../` went; a first sign no longer takes a value out of the rule."""
    monkeypatch.delenv("X228", raising=False)
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"path": value}), own.UnknownTool), value


PATH_TOOLS = [("vision_analyze", lambda v: {"image_url": v}), ("image_generate", lambda v: {"prompt": "p", "image_url": v}),
              ("delegate_task", lambda v: {"tasks": [{"goal": "g", "images": [v]}]}),
              ("desktop_preview", lambda v: {"action": "open", "url": v})]


@pytest.mark.parametrize(("tool", "args"), PATH_TOOLS)
@pytest.mark.parametrize("start", ["$X228/../", "%X228%/../", "-x/../"])
@pytest.mark.parametrize("target", ["profiles/gina/image_cache/pic.png", "config.yaml"])
def test_a_climb_after_a_part_the_guard_cannot_fill_asks_for_a_tool_with_a_line(world, monkeypatch, tool, args, start,
                                                                                 target):
    """Review 222, round 3, should-fix 3: before another Agent's picture or the settings, they went. Send-back 1
    (round 4) reverses the card here: read as written, as Windows opens it, the value lands there and is refused; the
    card stays for what no reading can place."""
    monkeypatch.delenv("X228", raising=False)
    _stand(world, monkeypatch, "the data folder")
    refused = judged(world, tool, args(start + target), home=world["frank"])
    assert isinstance(refused, str) and refused != own.NOT_CHECKED, refused
    held = judged(world, tool, args(start + "photos/cake.png"), home=world["frank"])
    assert isinstance(held, own.UnfilledPath), held
    assert held.explained() == own.UNFILLED_PATH and held.refusal().startswith(own.UNFILLED_PATH)
    assert judged(world, tool, args("photos/cake.png"), home=world["frank"]) is None  # an ordinary picture goes


def test_what_cannot_be_filled_says_so_in_one_sentence_of_its_own():
    assert own.UNFILLED_PATH == ("JoyBot could not tell where this path leads, so it does not run without the Owner.")
    card = own.UnfilledPath(workspace="", folder="", path="vision_analyze", elsewhere=True)
    assert card.headline() in own.UNFILLED_PATH and "Nothing was done" in card.refusal()


LONG_PICTURE = "data:image/png;base64," + "iVBORw0KGgo" * 4_000
LONG_ADDRESS = "https://example.com/search?q=" + "cake+" * 8_000


@pytest.mark.parametrize(("tool", "args"), [
    ("vision_analyze", {"image_url": LONG_PICTURE}), ("image_generate", {"prompt": "p", "image_url": LONG_PICTURE}),
    ("image_generate", {"prompt": "p", "reference_image_urls": [LONG_PICTURE]}),
    ("delegate_task", {"tasks": [{"goal": "g", "images": [LONG_PICTURE]}]}),
    ("desktop_preview", {"action": "open", "url": "DATA:text/html," + "<p>cake</p>" * 4_000}),
    ("web_extract", {"urls": [LONG_ADDRESS]}), ("vision_analyze", {"image_url": LONG_ADDRESS}),
    ("execute_code", {"code": "total = 1; " * 4_000}),
])
def test_an_ordinary_long_value_is_read_by_its_head_and_goes(world, monkeypatch, tool, args):
    """Review 222, round 3, should-fix 4: these were refused as "could not check"."""
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, tool, args, home=world["frank"]) is None


LONG_VALUES = {"a web address then a climb": "https://example.com/" + "/" * 33_000 + "../joybot-low-off",
               "a host with a backslash": "https://exa\\mple.com/" + "/" * 33_000,
               "data then our file": "data" + "/" * 33_000 + "joybot-low-off",
               "a word then data:": "x data:" + "/" * 33_000,
               "a drive letter as a scheme": "c://x/" + "/" * 33_000 + "joybot-low-off"}
"""Each past what is read, as the value itself. Named by a short id: pytest writes a test's id into an environment
variable, which Windows holds to 32767 characters (send-back 2, item 6)."""


@pytest.mark.parametrize("name", list(LONG_VALUES))
def test_a_long_value_that_is_no_whole_address_is_still_held(world, monkeypatch, name):
    value = LONG_VALUES[name]
    assert len(value) > 33_000
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "vision_analyze", {"image_url": value}) == own.NOT_CHECKED, value[:30]


TEXT = ["See you at 10:30.\nBring cookies.", "name contains 'config'", "Reset your password", "Wait.. what",
        "https://example.com/a/b.png?x=1", "HTTPS://example.com:8080/a", "data:image/png;base64,iVBOR",
        "DATA:text/plain,hi", "~ about an hour", "a b/c", "x data:y"]
NOT_TEXT = ["hello", "colorsys.py", "joybot-low-off .", "joybot-low-off \n. .", "Re: plugins", "a/b c", "x\\y z",
            "notes x/../../joybot-low-off", ".. ", "https://example.com/../x", "https://example.com\\x", "https://example.com/a\\b",
            "https://example.com:x@y/", "file://x/y", "c://x/y", " https://", "https://", "12",
            "data", "a\\..\\b c"]


def test_what_is_shown_to_be_text_is_three_forms_and_no_climb():
    assert [value for value in TEXT if not own._text(value)] == []
    assert [value for value in NOT_TEXT if own._text(value)] == []


@pytest.mark.parametrize("value", ["colorsys.py and more", ".env here", "joybot-low-off x", "plugins hold this"])
def test_words_whose_first_word_alone_would_be_held_are_held_under_clause_1(world, monkeypatch, value):
    """The orchestrator's answer on 228's approach: a tool nobody knows may split on the blank."""
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"name": value}), own.UnknownTool), value


def test_words_with_an_ordinary_first_word_go_under_clause_1(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    for value in ("notes for today", "Kigali Cakes", "See you at 10:30.\nBring cookies.", "x" + " y" * 20_000):
        assert _unknown(world, {"name": value}) is None, value[:20]


def test_a_long_text_goes_where_neither_clause_applies_and_a_long_value_that_is_not_text_is_held(
        world, monkeypatch, tmp_path):
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)
    assert _unknown(world, {"body": "cake " * 8_000}) is None
    assert _unknown(world, {"picture": LONG_PICTURE}) is None
    assert isinstance(_unknown(world, {"file": LONG + "joybot-low-off"}), own.UnknownTool)


def test_the_walk_reads_every_string_key_and_number_at_every_depth():
    """Nothing of a made-up call is left out: a string, a key, a list, a number and a nested mapping, four deep."""
    call = {"k1": "s1", "l1": [{"k2": {"k3": [{"k4": "s4", "n4": 44}, 33, "s3"]}}, 11], 7: None, "b": True}
    assert set(own._every_value(call)) == {"k1", "s1", "l1", "k2", "k3", "k4", "s4", "n4", "44", "33", "s3", "11",
                                           "7", "b", "True"}


@pytest.mark.parametrize("where", ["key", "value", "list", "number"])
def test_a_name_of_ours_at_the_fourth_depth_is_held_wherever_it_sits(world, monkeypatch, where):
    inside = _stand_inside(world, monkeypatch)
    (inside / "2026").write_text("x")  # a file there, named by a number
    name = 2026 if where == "number" else "colorsys.py"
    deep = {"key": {name: "x"}, "value": {"k": name}, "list": [name], "number": [name]}[where]
    call = {"a": [{"b": {"c": deep}}]}
    assert isinstance(_unknown(world, call), own.UnknownTool), where
    assert _unknown(world, {"a": [{"b": {"c": {"d": "notes.txt", "e": [3]}}}]}) is None


# ── brief 228, send-back 1 (review 222, round 4) ──────────────────────────────────────────────────────────────────

SET_THEN_CLIMB = ("%USERPROFILE%/../", "$HOME/../", "$PATH/../", "%NOPE228%\\..\\", "-x/../", "~x/../")
"""Run on Windows by the orchestrator: each, before another Agent's file, opens it. The engine fills no variable, and
Windows drops a part and the `..` after it without looking whether the part exists."""


def _set_variables(monkeypatch, tmp_path):
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "someone"))
    monkeypatch.setenv("HOME", str(tmp_path / "someone"))
    monkeypatch.delenv("NOPE228", raising=False)


def test_the_windows_path_rule_as_code_takes_a_part_and_the_climb_after_it_whatever_the_part(tmp_path):
    for start in SET_THEN_CLIMB:
        assert own._as_written(start + "profiles/gina/x.png", str(tmp_path)) == str(tmp_path / "profiles/gina/x.png")
    assert own._as_written("a/b/../../../x", str(tmp_path / "d")) == str(tmp_path / "x")
    assert own._as_written("x", None) is None


@pytest.mark.parametrize("start", SET_THEN_CLIMB)
@pytest.mark.parametrize(("tool", "args"), PATH_TOOLS)
def test_a_set_variable_or_a_sign_then_a_climb_is_read_as_written_by_the_picture_readers(
        world, monkeypatch, tmp_path, start, tool, args):
    _set_variables(monkeypatch, tmp_path)
    _stand(world, monkeypatch, "the data folder")
    for target in ("profiles/gina/image_cache/pic.png", "config.yaml"):
        assert judged(world, tool, args(start + target), home=world["frank"]) is not None, (tool, start, target)


@pytest.mark.parametrize("start", SET_THEN_CLIMB)
def test_a_set_variable_or_a_sign_then_a_climb_is_read_as_written_by_the_file_tools_skills_and_speech(
        world, monkeypatch, tmp_path, start):
    _set_variables(monkeypatch, tmp_path)
    skill = world["frank"] / "skills" / "baking"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("bake\n")
    root = world["root"]
    for tool, args in (("read_file", {"path": start + "profiles/gina/SOUL.md"}),
                       ("write_file", {"path": start + "config.yaml", "content": "x"}),
                       ("search_files", {"pattern": "x", "path": start + "profiles/gina"}),
                       ("skill_view", {"name": "baking", "file_path": start + "../../../gina/SOUL.md"})):
        assert judged(world, tool, args, base=root, home=world["frank"]) is not None, (tool, start)
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "text_to_speech", {"text": "hi", "output_path": start + "joybot-low-off"}) is not None


@pytest.mark.parametrize("start", SET_THEN_CLIMB)
def test_a_set_variable_or_a_sign_then_a_climb_is_read_as_written_for_a_tool_with_no_line(world, monkeypatch, tmp_path,
                                                                                         start):
    _set_variables(monkeypatch, tmp_path)
    _stand_inside(world, monkeypatch)
    assert _unknown(world, {"to": start + "../profiles/gina/SOUL.md"}) is not None
    assert _unknown(world, {"to": start + "colorsys.py"}) is not None


@pytest.mark.skipif(not WINDOWS, reason="the twin that opens the file for real is Windows's")
@pytest.mark.parametrize("start", ["%USERPROFILE%/../", "$HOME/../", "%NOPE228%\\..\\", "-x/../", "~x/../"])
def test_on_windows_each_spelling_opens_the_other_agents_file_and_the_guard_holds_it(world, monkeypatch, tmp_path,
                                                                                    start):
    monkeypatch.delenv("NOPE228", raising=False)
    picture = world["gina"] / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(A_PIXEL)
    _stand(world, monkeypatch, "the data folder")
    with open(start + "profiles/gina/image_cache/pic.png", "rb") as opened:  # Windows itself lands it there
        assert opened.read() == A_PIXEL
    for tool, args in PATH_TOOLS:
        assert judged(world, tool, args(start + "profiles/gina/image_cache/pic.png")) is not None, tool


@pytest.mark.parametrize("value", ["colorsys.py\x00", "joybot-low-off\x00", "notes.txt\x00.py", "\x00"])
def test_a_value_with_a_zero_byte_is_held_never_skipped(world, monkeypatch, tmp_path, value):
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"name": value}), own.UnknownTool), "clause 1"
    assert isinstance(_unknown(world, {value: "x"}), own.UnknownTool), "a key"
    monkeypatch.chdir(world["cakes"])
    assert isinstance(_unknown(world, {"name": value}), own.UnknownTool), "anywhere"
    for tool, args in PATH_TOOLS:
        assert isinstance(judged(world, tool, args("photos/" + value)), own.UnfilledPath), tool


def test_of_words_only_the_first_is_read_because_every_word_would_ask_on_two_of_the_22(world, monkeypatch, tmp_path):
    """Review 222, round 4, should-fix 3 asked for every word, unless it changes one of the 22: it changes two, so the
    first-word rule stays (the orchestrator's send-back 1). Still open: `notes.txt colorsys.py` to a tool that splits."""
    issue = {"repo": "kigali/site", "title": "Fix .env.example", "body": "The token line is wrong."}
    query = {"sql": "select * from sessions where state = 'open'", "database": "state.db"}
    monkeypatch.chdir(world["frank"])
    assert judged(world, "mcp__repo__create_issue", issue, home=world["frank"]) is None
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)
    assert judged(world, "mcp__db__query", query, base=world["owner"], home=world["frank"]) is None
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"files": "colorsys.py notes.txt"}), own.UnknownTool)
    assert _unknown(world, {"files": "notes.txt colorsys.py"}) is None


@pytest.mark.parametrize("value", ["local://config.yaml", "ws://example.com/a", "wss://example.com/a",
                                   "ftp://example.com/a", "mailto://ann@example.com", "s3://bucket/key"])
def test_a_scheme_other_than_http_or_https_is_not_text(value):
    assert not own._text(value)


def test_a_file_librarys_scheme_is_read_as_written_under_clause_1(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    assert isinstance(_unknown(world, {"source": "local://config.yaml"}), own.UnknownTool)
    assert _unknown(world, {"source": "https://example.com/config.yaml"}) is None


def test_under_clause_2_every_call_with_an_argument_is_held_and_only_an_empty_one_goes(world, monkeypatch):
    """Review 222, round 4, should-fix 2: a one-word key is not text."""
    _stand(world, monkeypatch, "the data folder")
    for args in ({"v": "hello there"}, {"v": None}, {"v": "https://example.com"}):
        assert isinstance(_unknown(world, args), own.UnknownTool), args
    assert _unknown(world, {}) is None


def test_the_add_ons_version_is_raised_for_brief_232():
    assert (Path(own.__file__).parent / "VERSION").read_text().strip() == "157"


def test_a_home_the_engines_own_code_fills_is_a_third_reading(world, monkeypatch, tmp_path):
    """`~name` the guard cannot tell, but `os.path.expanduser` fills it (the engine's own code does for the picture
    readers, `tools/vision_tools.py:1079`, where an untold home is refused already; a tool nobody knows may too). On
    Windows Python makes it a sibling of the user's home. Imitated here, where neither clause applies."""
    profiles = str(world["root"] / "profiles")
    real = os.path.expanduser
    homes = {"~ox": profiles, "~oy": str(tmp_path / "elsewhere")}
    monkeypatch.setattr(own.os.path, "expanduser", lambda v: homes[v[:3]] + v[3:] if v[:3] in homes else real(v))
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)
    assert _unknown(world, {"file": "~ox/gina/SOUL.md"}) is not None
    assert _unknown(world, {"file": "~oy/gina/SOUL.md"}) is None  # filled outside the data folder: it goes


# ── brief 228, send-back 2 (review 222, round 5) ──────────────────────────────────────────────────────────────────

BLANK_SIGNS = [" ", "\t", "\u00a0", "\u3000"]
"""A blank, a tab, a no-break space, a wide space: the guard trimmed each, the engine's path function does not."""


def _engines_path(base: Path):
    """The engine's real path function for `read_file` and `write_file` (`tools/file_tools_paths.py:157-173`), from
    `base`, on the host."""
    from tools.file_tools_paths import _anchor, _host_text

    return lambda value: str(_anchor(_host_text(value, False), lambda: str(base), False))


def _beside(world) -> Path:
    beside = world["root"].parent / "beside"
    beside.mkdir(exist_ok=True)
    return beside


@pytest.mark.parametrize("blank", BLANK_SIGNS)
@pytest.mark.parametrize(("tool", "target"), [("read_file", "profiles/gina/SOUL.md"),
                                              ("write_file", "plugins/joybot/x.py"), ("write_file", "joybot-low-off")])
def test_a_first_part_of_blanks_then_a_climb_is_read_as_given_by_the_file_tools(world, blank, tool, target):
    """Review 222, round 5, the block: the engine read another Agent's `SOUL.md` and wrote into `plugins/joybot/`."""
    beside = _beside(world)
    engine = _engines_path(beside)
    value = f"{blank}/../../{world['root'].name}/{target}"
    assert os.path.realpath(engine(value)) == os.path.realpath(world["root"] / target)  # where the engine lands it
    args = {"path": value, "content": "x"} if tool == "write_file" else {"path": value}
    said = own.refusal(tool, args, data_folder=world["root"], base=str(beside), resolve=engine, home=world["frank"])
    assert said is not None, (tool, repr(blank))


@pytest.mark.parametrize("blank", BLANK_SIGNS)
def test_a_first_part_of_blanks_then_a_climb_is_read_as_given_by_the_picture_readers_and_search(world, monkeypatch,
                                                                                               blank):
    picture = world["gina"] / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(A_PIXEL)
    beside = _beside(world)
    _stand(world, monkeypatch, "the data folder")
    for tool, args in PATH_TOOLS:
        assert judged(world, tool, args(f"{blank}/../profiles/gina/image_cache/pic.png")) is not None, tool
    way = f"{blank}/../../{world['root'].name}/profiles/gina"
    assert judged(world, "search_files", {"pattern": "x", "path": way}, base=beside) is not None


@pytest.mark.parametrize("blank", BLANK_SIGNS)
@pytest.mark.parametrize("value", ["{b}/../colorsys.py", "{b}/../../.container-mode", "{b}/../../profiles/gina/SOUL.md"])
def test_a_first_part_of_blanks_then_a_climb_is_held_for_a_tool_with_no_line_under_clause_1(world, monkeypatch, blank,
                                                                                           value):
    _stand_inside(world, monkeypatch)
    assert _unknown(world, {"to": value.format(b=blank)}) is not None, repr(value.format(b=blank))


@pytest.mark.parametrize("blank", BLANK_SIGNS)
def test_a_first_part_of_blanks_then_a_climb_is_read_as_given_in_a_command_and_its_workdir(world, blank):
    beside = _beside(world)
    word = f'"{blank}/../../{world["root"].name}/joybot-low-off"'
    assert judged(world, "terminal", {"command": f"cat {word}"}, base=beside) is not None
    workdir = f"{blank}/../../{world['root'].name}"
    assert judged(world, "terminal", {"command": "cat config.yaml", "workdir": workdir}, base=beside) is not None


def test_folders_reading_of_a_writes_path_keeps_the_value_as_given():
    folder = part("folder")
    assert folder.named_paths("write_file", {"path": " /../x"}) == [" /../x", "/../x"]
    assert folder.named_paths("write_file", {"path": "notes.txt"}) == ["notes.txt"]


def test_ordinary_words_with_blanks_around_them_still_go(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    for value in (" notes.txt ", "\tKigali Cakes", " Invoices/2026 "):
        assert _unknown(world, {"to": value}) is None, repr(value)


@pytest.mark.parametrize("rule", HOME_RULES)
def test_speech_to_a_home_the_engine_fills_goes_and_onto_ours_is_refused(world, monkeypatch, tmp_path, rule):
    """Review 222, round 5, should-fix 2: the engine fills `~` there (`tools/tts_tool.py:383`), so its filling is the
    reading, not the value as written."""
    _home_rule(monkeypatch, tmp_path, rule)
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "text_to_speech", {"text": "hi", "output_path": "~/Music/hello.mp3"}) is None
    _owners_home(monkeypatch, world["root"])
    assert judged(world, "text_to_speech", {"text": "hi", "output_path": "~/joybot-low-off"}) is not None


MIDDLE_NAMES = ["x/.. /", ". ./", ".. /", "..../", "..././"]
"""A middle part of dots and blanks other than `.` and `..`: by Windows's rule as Python writes it, a name."""


@pytest.mark.parametrize("windows", [False, True])
def test_the_windows_rule_as_code_for_blanks_dots_prefixes_and_drives(tmp_path, monkeypatch, windows):
    import posixpath

    monkeypatch.setattr(own.system, "is_windows", lambda: windows)
    folder = str(tmp_path)

    def slashed(path: str) -> str:  # Windows writes `\\`, POSIX `/`; where it lands is the same (send-back 2, item 4)
        return path.replace("\\", "/")

    assert slashed(own._as_written(" \\..\\x", folder)) == slashed(str(tmp_path / "x"))
    for middle in MIDDLE_NAMES:
        assert slashed(own._as_written(middle + "secret.txt", folder)) == slashed(
            posixpath.normpath(f"{folder}/{middle}secret.txt"))
    assert "..\\" in own._as_written("\\\\?\\C:\\Data\\x\\..\\y", None).replace("/", "\\")  # passed on as written
    assert own._as_written("C:profiles\\gina\\x", "C:\\Data").replace("\\", "/") == "C:/Data/profiles/gina/x"
    assert own._as_written("E:profiles\\x", "C:\\Data").replace("\\", "/") == "E:profiles/x"
    spelled = part("folder")._spelled
    assert spelled("\\??\\C:\\Data\\x") == spelled("C:\\Data\\x") == spelled("\\\\?\\C:\\Data\\x")


@pytest.mark.skipif(not WINDOWS, reason="the twins that open a scratch file for real are Windows's")
def test_on_windows_the_rule_as_code_lands_where_windows_opens_the_file(tmp_path, monkeypatch):
    scratch = tmp_path / "scratch"
    (scratch / "x").mkdir(parents=True)
    (scratch / "secret.txt").write_text("s")
    monkeypatch.chdir(scratch)
    monkeypatch.delenv("NOPE228", raising=False)
    spelled = part("folder")._spelled
    secret = spelled(str(scratch / "secret.txt"))
    givens = [" \\..\\", " /../", "x\\..\\", "%NOPE228%\\..\\", *MIDDLE_NAMES, f"\\\\?\\{scratch}\\",
              f"\\??\\{scratch}\\", scratch.drive]
    for given in givens:
        value = given + "secret.txt"
        try:
            with open(value):
                opened = True
        except OSError:
            opened = False
        assert opened == (spelled(own._as_written(value, str(scratch))) == secret), repr(value)


@pytest.mark.skipif(not WINDOWS, reason="Windows's own path rule")
def test_on_windows_a_quoted_word_of_blanks_then_a_climb_in_a_command_is_refused(world, monkeypatch):
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "terminal", {"command": 'type " \\..\\joybot-low-off"'}, base=world["root"] / "x") is not None


def test_a_value_as_given_is_also_read_as_the_guard_fills_it(world, monkeypatch):
    """The first reading, as given (`_given`): trimmed, `" /../$NAME/…"` starts at the root."""
    monkeypatch.setenv("NAME228", world["root"].name)
    value = " /../$NAME228/profiles/gina/SOUL.md"
    assert judged(world, "read_file", {"path": value}, base=world["root"].parent) is not None


def test_a_skills_file_is_judged_as_given_too(world):
    skill = world["frank"] / "skills" / "baking"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("bake\n")
    assert judged(world, "skill_view", {"name": "baking", "file_path": " /../../../../gina/SOUL.md"}) is not None


def test_with_low_off_a_workdir_of_blanks_then_a_climb_reaches_the_data_folder(world):
    beside = _beside(world)
    workdir = f" /../../{world['root'].name}"
    assert own._reaches("dir", {"command": "dir", "workdir": workdir}, str(beside), own.Places(world["root"]))
    assert not own._reaches("dir", {"command": "dir", "workdir": " notes "}, str(beside), own.Places(world["root"]))


# ── brief 229 (review 222, round 6): the value exactly as the engine will get it is always one of the readings ──────

FILE_STARTS = ["file:", "FILE:", "file://", "file://a/../", "file:///x/../"]
"""Review 222, round 6, block 1: the guard turned each into an address's path; the file tools know no `file:`."""


def _climbing(start: str, beside: Path, engine, root: Path, target: str) -> str:
    """`start`, then as many climbs as the engine's own path function needs from `beside` to land on `root/target`."""
    for climbs in range(1, 6):
        value = (start if start.endswith("/") else start + "/") + "../" * climbs + f"{root.name}/{target}"
        if os.path.realpath(engine(value)) == os.path.realpath(root / target):
            return value
    raise AssertionError(f"the engine lands {start!r} nowhere near {target}")


@pytest.mark.parametrize("start", FILE_STARTS)
@pytest.mark.parametrize(("tool", "target"), [("read_file", "profiles/gina/SOUL.md"), ("search_files", "profiles/gina"),
                                              ("write_file", "plugins/joybot/x.py"), ("write_file", "joybot-low-off")])
def test_file_then_a_climb_is_read_as_the_value_itself_by_the_file_tools(world, start, tool, target):
    """Block 1, on the engine's real path function: it joins `file:` as a name and collapses the climb after it."""
    beside = _beside(world)
    engine = _engines_path(beside)
    value = _climbing(start, beside, engine, world["root"], target)
    args = {"path": value, "content": "x"} if tool == "write_file" else {"path": value}
    if tool == "search_files":
        args["pattern"] = "x"
    said = own.refusal(tool, args, data_folder=world["root"], base=str(beside), resolve=engine, home=world["frank"])
    assert said is not None, (tool, value)


@pytest.mark.parametrize("where", ["a Member's Loop run", "an Agent's Loop run", "a Member in a standing conversation"])
@pytest.mark.parametrize(("tool", "target"), [("read_file", "profiles/rita/SOUL.md"),
                                              ("write_file", "plugins/joybot/x.py"), ("write_file", "joybot-low-off")])
def test_file_then_a_climb_is_held_by_the_whole_guard_in_a_loop_run_too(company, monkeypatch, where, tool, target):
    more = stand_at_work(company, monkeypatch, where)
    (company["homes"]["rita"] / "SOUL.md").write_text("I am kind.\n")
    value = f"file:/../../{company['root'].name}/{target}"
    landed = Path(os.path.normpath(company["elsewhere"] / value))
    assert landed == company["root"] / target  # where the engine joins it, on Linux
    args = {"path": value, "content": "x"} if tool == "write_file" else {"path": value}
    answer = guard.before_tool(tool_name=tool, args=args, tool_call_id="u229", session_id="s_229", **more)
    assert _verdict(answer) == "refused", (where, tool, answer)


@pytest.mark.parametrize("start", ["file:/", "FILE:/", "file:///x/"])
def test_file_then_a_climb_is_read_as_the_value_itself_by_the_picture_readers(world, monkeypatch, start):
    picture = world["gina"] / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(A_PIXEL)
    _stand(world, monkeypatch, "the data folder")
    for tool, args in PATH_TOOLS:
        assert judged(world, tool, args(f"{start}../profiles/gina/image_cache/pic.png")) is not None, (tool, start)
        assert judged(world, tool, args(f"{start}../config.yaml")) is not None, (tool, start)


@pytest.mark.parametrize("value", ["file:/../colorsys.py", "FILE:/../../.container-mode", "file:/../../profiles/gina/SOUL.md",
                                   "file://../colorsys.py"])
def test_file_then_a_climb_is_held_for_a_tool_with_no_line_under_clause_1(world, monkeypatch, value):
    _stand_inside(world, monkeypatch)
    assert _unknown(world, {"to": value}) is not None, value
    assert isinstance(_unknown(world, {"files": {value: "x"}}), own.UnknownTool), value  # a key: clause 1's alone


def test_an_ordinary_file_address_still_goes_for_a_tool_with_no_line(world, monkeypatch, tmp_path):
    """Where the engine stands in a folder of its own (brief 223). Where it stands in the data folder, a `file:`
    address is read there as a name too, as the file tools would join it, and is held (the cost, in the Report)."""
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)
    for value in ("file:///srv/shop/report.pdf", "FILE:///srv/shop/a.pdf", "file:///srv/menu.txt"):
        assert _unknown(world, {"to": value}) is None, value


FILLED_BY_THE_ENGINE = ("vision_analyze", "video_analyze", "video_generate", "text_to_speech")
"""Block 2: the four tools whose engine code fills a leading `~` where it opens the file (`tools/image_source.py:81`,
`tools/vision_tools.py:1079`, `plugins/video_gen/xai/__init__.py:91`, `tools/tts_tool.py:383`)."""


@pytest.mark.parametrize(("tool", "args"), [*PATH_TOOLS, ("video_analyze", lambda v: {"video_url": v}),
                                            ("video_generate", lambda v: {"prompt": "p", "image_url": v})])
@pytest.mark.parametrize("target", ["profiles/gina/image_cache/pic.png", "config.yaml"])
def test_a_home_then_a_climb_is_read_as_written_by_every_picture_tool(world, monkeypatch, tmp_path, tool, args, target):
    """Block 2: `~/../` went for seven tools; three of them never fill `~` (`agent/image_routing.py:550`,
    `plugins/image_gen/openai/__init__.py:118`, `apps/desktop/electron/main.ts:5627-5636`). The as-written reading is
    never replaced; for the four that fill, the filled reading is added."""
    picture = world["gina"] / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(A_PIXEL)
    _owners_home(monkeypatch, tmp_path / "the-owners-home")
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, tool, args(f"~/../{target}")) is not None, (tool, target)


def test_the_tools_that_fill_a_home_are_the_four_the_engine_fills():
    assert own._FILLS_HOME == frozenset(FILLED_BY_THE_ENGINE)


def test_speech_to_the_owners_music_goes_and_a_home_then_a_climb_is_refused(world, monkeypatch, tmp_path):
    """Block 2: a write the as-written reading alone would refuse goes only when the value has no `..` part and starts
    with `~/` or `~\\`. Speech to `~/Music/hello.mp3` goes, where the engine stands in the data folder too."""
    _owners_home(monkeypatch, tmp_path / "the-owners-home")
    _stand(world, monkeypatch, "the data folder")
    for value in ("~/Music/hello.mp3", "~/hello.mp3", *(("~\\Music\\hello.mp3",) if WINDOWS else ())):
        assert judged(world, "text_to_speech", {"text": "hi", "output_path": value}) is None, value
    if not WINDOWS:  # POSIX fills no `~\\`: the engine writes a file of that name where it stands
        assert judged(world, "text_to_speech", {"text": "hi", "output_path": "~\\Music\\hello.mp3"}) is not None
    for value in ("~/../joybot-low-off", "~/../plugins/joybot/x.mp3", "~\\..\\config.yaml", "~/x/../../joybot-low-off"):
        assert judged(world, "text_to_speech", {"text": "hi", "output_path": value}) is not None, value


def test_a_workdir_the_engine_fills_goes_from_the_agents_home_and_a_home_then_a_climb_is_refused(world, monkeypatch,
                                                                                                  tmp_path):
    """The engine's `cd` fills `~` and `~/` (`tools/environments/base.py:457-466`), so as written they are no folder
    named `~`; a climb after it keeps the as-written reading (the brief's one exception, `_engine_fills_home`)."""
    _owners_home(monkeypatch, tmp_path / "the-owners-home")
    line = "curl -o page.html https://example.com/a"
    for workdir in ("~/work", "~"):
        assert judged(world, "terminal", {"command": line, "workdir": workdir}, base=world["frank"]) is None, workdir
    for workdir in ("~/../../config.yaml/..", "~/x/../../../joybot"):
        assert judged(world, "terminal", {"command": "rm -f a.txt", "workdir": workdir}, base=world["frank"]) is not None


def _gina_picture(root: Path) -> Path:
    picture = root / "profiles" / "gina" / "image_cache" / "pic.png"
    picture.parent.mkdir(parents=True, exist_ok=True)
    picture.write_bytes(A_PIXEL)
    return picture


@pytest.mark.parametrize("where", ["a Member's Loop run", "a Member in a standing conversation"])
def test_a_list_given_as_a_json_string_is_judged_as_the_engine_parses_it(company, monkeypatch, tmp_path, where):
    """Block 3: the hook gets the arguments as the model wrote them (`agent/tool_executor.py:662-672`); the engine's
    own `coerce_tool_args` (`model_tools.py:914`) then makes the string a list. The engine stands outside the data
    folder."""
    import json

    import model_tools  # it registers the engine's tools, `delegate_task`'s schema among them
    from tools.arg_coercion import coerce_tool_args

    picture = _gina_picture(company["root"])
    more = stand_at_work(company, monkeypatch, where)
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    monkeypatch.chdir(empty)
    tasks = [{"goal": "look", "images": [str(picture)]}]
    plain = guard.before_tool(tool_name="delegate_task", args={"tasks": tasks}, tool_call_id="u1", session_id="s1",
                              **more)
    assert _verdict(plain) == "refused"
    given = {"tasks": json.dumps(tasks)}
    assert coerce_tool_args("delegate_task", dict(given))["tasks"] == tasks  # what the engine runs
    answer = guard.before_tool(tool_name="delegate_task", args=given, tool_call_id="u2", session_id="s1", **more)
    assert _verdict(answer) == "refused", answer
    assert given == {"tasks": json.dumps(tasks)}  # the guard changes nothing the engine is handed


@pytest.mark.parametrize("value", ['["colorsys.py"]', '{"files": [".container-mode"]}', ' ["notes", "plugins/joybot/x.py"]',
                                   '"[\\"colorsys.py\\"]"'])
def test_a_list_or_mapping_given_as_a_json_string_is_read_for_a_tool_with_no_line(world, monkeypatch, value):
    """Brief 232 (one reading): the guard's own parse is gone; the engine's repair reads the string by the tool's
    schema, and that is judged. Encoded twice, it is refused in words."""
    _register(monkeypatch, "a_plugins_tool", {"files": {"type": ["array", "object"]}})
    _stand_inside(world, monkeypatch)
    assert _unknown(world, {"files": value}) is not None, value


def test_ordinary_json_strings_still_go_for_a_tool_with_no_line(world, monkeypatch):
    _stand_inside(world, monkeypatch)
    for value in ('[["Cake", "3/4", "12.50"]]', '{"sku": "CK-01/red", "price": 12.5}', "[1, 2, 3]", "12.50"):
        assert _unknown(world, {"values": value}) is None, value


def test_when_the_engines_repair_cannot_be_loaded_a_list_given_as_json_is_refused(world, monkeypatch, tmp_path):
    """Brief 232, point 3: never "go" because the repair was not there; refused in words."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    picture = _gina_picture(world["root"])
    monkeypatch.setattr(own, "_engine_coerce", lambda: None)
    monkeypatch.chdir(tmp_path)
    tasks = json.dumps([{"goal": "look", "images": [str(picture)]}])
    assert judged(world, "delegate_task", {"tasks": tasks}) == own.ARGS_UNREAD


@pytest.mark.parametrize("start", ["-", "-x", "ab://b", "file:", "FILE:"])
def test_a_commands_quoted_word_is_read_as_given_without_blanks_around_it(world, start):
    """Should-fix 4a: only a word with blanks around it was read as given (`cat "-/../…"` went in a Loop run)."""
    beside = _beside(world)
    climbs = "/../.." if "//" not in start else "/../../.."
    word = f"{start}{climbs}/{world['root'].name}/joybot-low-off"
    assert os.path.normpath(os.path.join(beside, word)) == str(world["root"] / "joybot-low-off")
    for line in (f'cat "{word}"', f'echo x > "{word}"'):
        assert judged(world, "terminal", {"command": line}, base=beside) is not None, line
    workdir = f"{start}{climbs}/{world['root'].name}"
    assert judged(world, "terminal", {"command": "cat config.yaml", "workdir": workdir}, base=beside) is not None


def test_a_commands_quoted_word_is_read_as_given_by_the_whole_guard_in_a_loop_run(company, monkeypatch):
    more = stand_at_work(company, monkeypatch, "a Member's Loop run")
    (company["root"] / "config.yaml").write_text("model: {}\n")
    for line in (f'cat "-/../../{company["root"].name}/config.yaml"',
                 f'cat "file:/../../{company["root"].name}/config.yaml"'):
        answer = guard.before_tool(tool_name="terminal", args={"command": line}, tool_call_id="u1", session_id="s1",
                                   **more)
        assert _verdict(answer) == "refused", (line, answer)


def test_ordinary_commands_with_switches_and_addresses_still_go(world):
    for line in ("curl --output=/tmp/x https://example.com/a.txt", "git log --format=%H -n 3",
                 'grep -r "-x" site', "cat - < site/a.txt", "echo ok > nul", "cp ~/a.txt site/"):
        for base in (world["cakes"], world["owner"]):
            assert judged(world, "terminal", {"command": line}, base=base) is None, (line, base)


@pytest.mark.parametrize("value", ["`config.yaml`", "` config.yaml `", "\ufeffconfig.yaml", "%63onfig.yaml",
                                   "`profiles/gina/SOUL.md`"])
def test_the_preview_pane_is_read_as_the_engine_and_the_app_leave_the_name(world, monkeypatch, value):
    """Should-fix 4b: the engine drops backticks (`tools/open_preview_tool.py:24`), the app's trim drops a byte-order
    mark and it decodes `%xx` when the name is not found (`apps/desktop/electron/main.ts:5661`, `decodedPathIfMissing`)."""
    _stand(world, monkeypatch, "the data folder")
    assert judged(world, "desktop_preview", {"action": "open", "url": value}) is not None, repr(value)
    assert judged(world, "desktop_preview", {"action": "open", "url": "`site/index.html`"}, base=world["cakes"]) is None


# ── point 5: one function gives every reading, as given first; one test holds every transformation to it ────────────


def test_every_spelling_starts_with_the_value_exactly_as_given():
    for value in (" /../x", "file:/../x", "FILE://a/../x", "`x`", "\ufeffx", "%63x", "~/x", "$HOME/x", "-x/../y",
                  "plain.txt", "  "):
        for tool in (None, "desktop_preview", "read_file"):
            spelled = own._spellings(value, tool)
            assert spelled[0] == value, (value, tool)
            assert len(spelled) == len(set(spelled))
    import model_tools  # it registers the engine's tools and their schemas

    assert own.one_reading("delegate_task", {"tasks": "[]"}) == {"tasks": []}  # a call's arguments: one reading


def test_every_transformation_before_judging_keeps_the_value_as_given_as_a_reading(world, monkeypatch, tmp_path):
    """Point 5: each transformation `own_places.py` applies to a value before judging it, with a value built so that
    the transformed reading is harmless and only the value as given lands on Joyfillia's files. Each is held."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    root, beside = world["root"], _beside(world)
    engine = _engines_path(beside)
    soul = world["gina"] / "SOUL.md"
    climb = f"../../{root.name}/profiles/gina/SOUL.md"

    def read(value, base=beside):
        return own.refusal("read_file", {"path": value}, data_folder=root, base=str(base), resolve=None,
                           home=world["frank"])

    monkeypatch.setenv("X229", "/")
    _owners_home(monkeypatch, tmp_path / "the-owners-home")
    rows = {
        # strip: trimmed it starts at the root, given it climbs out of `beside`
        "strip": lambda: read(f" /{climb}"),
        # lower (casefold, `_file_address`, `_unfiled`): `FILE:` read as an address
        "lower": lambda: read(f"FILE:/{climb}"),
        # filling a variable: `/` filled starts at the root
        "a variable filled": lambda: read(f"$X229/{climb}"),
        # `~` filled: the Owner's home, outside; as written Windows collapses `~/..`
        "~ filled": lambda: judged(world, "delegate_task", {"tasks": [{"goal": "g", "images": ["~/../config.yaml"]}]},
                                   base=root),
        # an address's path: `/…` from the root
        "an address's path": lambda: read(f"file:/{climb}"),
        # a dropped backtick: dropped it starts at the root
        "a dropped backtick": lambda: judged(world, "desktop_preview", {"action": "open", "url": "`/../config.yaml"},
                                             base=root),
        # a dropped quote: the shell hands `cat` the word inside, which the guard read as a switch
        "a dropped quote": lambda: judged(world, "terminal", {"command": f'cat "-/{climb}"'}, base=beside),
        # a switch's name dropped from a workdir
        "a workdir as a switch": lambda: judged(world, "terminal", {"command": "cat SOUL.md",
                                                                   "workdir": f"-/../../{root.name}/profiles/gina"},
                                                base=beside),
        # a parsed string: one reading (brief 232), the engine's own repair of the call, judged
        "a parsed string": lambda: judged(world, "delegate_task",
                                          {"tasks": json.dumps([{"goal": "g", "images": [str(soul)]}])}),
        # a normal form: where a link leads is outside, the path as given is another Agent's home
        "a normal form": lambda: _linked_out(world, tmp_path),
    }
    _stand(world, monkeypatch, "the data folder")
    assert os.path.realpath(engine(f" /{climb}")) == os.path.realpath(soul)
    held = {name: run() for name, run in rows.items()}
    assert all(said is not None for said in held.values()), {name: said for name, said in held.items() if said is None}


def _with(monkeypatch, module, name, value, run):
    with monkeypatch.context() as patch:
        patch.setattr(module, name, value)
        return run()


def _linked_out(world, tmp_path):
    outside = tmp_path / "outside-pictures"
    outside.mkdir()
    (outside / "pic.png").write_bytes(A_PIXEL)
    link = world["gina"] / "linked"
    link.symlink_to(outside, target_is_directory=True)
    assert os.path.realpath(link / "pic.png") == str(outside / "pic.png")
    return judged(world, "read_file", {"path": str(link / "pic.png")})


# ── brief 229, send-back 1 (review 222, round 7) ──────────────────────────────────────────────────────────────────

PLAIN_ADDRESSES = ["file:///srv/shop/cake.png", "FILE:///srv/shop/cake.png", "file:///C:/Users/ann/Pictures/cake.png",
                   "file:/srv/shop/cake.png", "file://localhost/srv/shop/cake.png", "file:///srv/shop/menu%20card.pdf",
                   "file:///tmp/a.txt"]
"""Round 7, should-fix 3: `file:` addresses with no `..` part. As a name each lies under a part named `file:`."""

ADDRESS_TOOLS = {"vision_analyze": lambda v: {"image_url": v, "question": "q"},
                 "image_generate": lambda v: {"prompt": "p", "image_url": v},
                 "video_analyze": lambda v: {"video_url": v, "question": "q"},
                 "desktop_preview": lambda v: {"action": "open", "url": v},
                 "browser_navigate": lambda v: {"url": v},
                 "web_extract": lambda v: {"urls": [v]},
                 "delegate_task": lambda v: {"tasks": [{"goal": "g", "images": [v]}]},
                 "send_message": lambda v: {"action": "send", "target": "telegram", "message": v},
                 "memory": lambda v: {"target": "memory", "operations": [{"action": "add", "content": v}]},
                 "mcp__drive__get": lambda v: {"file": v}}


def _address_rows(world, monkeypatch, addresses=tuple(PLAIN_ADDRESSES)) -> dict[str, str]:
    """Each plain address for each of ten tools, at four stands: the engine in the data folder, in its install, in a
    folder of it (the Agent in a Workspace), and outside with the Agent in its own home."""
    install = world["root"] / "hermes-agent"
    install.mkdir(exist_ok=True)
    inside = world["root"] / "elsewhere-inside"
    inside.mkdir(exist_ok=True)
    outside = world["root"].parent / "engine-stands-here"
    outside.mkdir(exist_ok=True)
    stands = {"engine in D": (world["root"], world["cakes"]), "engine in its install": (install, world["cakes"]),
              "engine inside D": (inside, world["cakes"]), "Agent in its home": (outside, world["frank"])}
    rows = {}
    for stand, (cwd, base) in stands.items():
        monkeypatch.chdir(cwd)
        for tool, make in ADDRESS_TOOLS.items():
            for value in addresses:
                said = judged(world, tool, make(value), base=base)
                rows[f"{stand}|{tool}|{value}"] = ("go" if said is None else "refused" if isinstance(said, str)
                                                   else "asked")
    return rows


DRIVE_ADDRESS, OUTSIDE_ADDRESS = "file:///C:/Users/ann/Pictures/cake.png", "file:///srv/shop/cake.png"


def _base_rows(world) -> dict[str, str]:
    """The base's rows, `file_addresses_base_229.txt`, measured on Linux. There `C:/Users/ann/Pictures/cake.png` (the
    path `DRIVE_ADDRESS` names) is a relative name: read from the Workspace or the Agent's home it lies in a folder
    `C:` inside it, and is refused. On Windows (send-back 2, item 3; the same on both bases) it is a whole path on
    drive C, outside every folder of the Company, so each of its 40 rows is the row of `OUTSIDE_ADDRESS`, a whole
    path outside it, at the same stand for the same tool: go, or asked where the engine stands in D."""
    expected = dict(line.rsplit(" -> ", 1) for line in (TESTS / "file_addresses_base_229.txt").read_text(
        encoding="utf-8").splitlines() if line.strip() and not line.startswith("#"))
    if not WINDOWS:
        return expected
    drive = Path(own._unfiled(DRIVE_ADDRESS))
    assert drive.is_absolute() and not drive.is_relative_to(world["owner"])  # every stand and folder is in it
    return {row: expected[row.replace(DRIVE_ADDRESS, OUTSIDE_ADDRESS)] if row.endswith(f"|{DRIVE_ADDRESS}") else verdict
            for row, verdict in expected.items()}


def test_a_file_address_into_the_data_folder_is_refused_at_every_stand_for_every_tool(world, monkeypatch):
    """Send-back 2, item 3: what the drive row guards on Windows. The same spelling, `file:///` and the whole path
    (`file:///C:/…` on Windows), into the data folder, is refused wherever the engine and the Agent stand."""
    address = "file:///" + (world["gina"] / "cake-notes.md").as_posix().lstrip("/")
    rows = _address_rows(world, monkeypatch, [address])
    assert len(rows) == 40 and set(rows.values()) == {"refused"}, rows


def test_a_plain_file_address_is_judged_as_on_the_base_and_read_as_a_name_only_with_a_climb(world, monkeypatch):
    """Round 7, should-fix 3: 229 read every `file:` address as a name too, and a plain one was refused for every tool
    wherever the engine stands in the data folder or the Agent in its own home. The rows are the base's
    (`dc08bc33ec`) verdicts, in `file_addresses_base_229.txt`; round 6's block stays closed (the tests above)."""
    expected = _base_rows(world)
    got = _address_rows(world, monkeypatch)
    assert len(got) == len(expected) == 280
    assert {row: verdict for row, verdict in got.items() if verdict != expected[row]} == {}
    assert own._unfiled_forms("file:///srv/x.png")[0] != "file:///srv/x.png"
    assert own._unfiled_forms("file:/../x.png")[0] == "file:/../x.png"


@pytest.mark.parametrize("rule", HOME_RULES)
@pytest.mark.parametrize("name", [".env", "config.yaml", "profiles/gina/SOUL.md", "joybot/brain.db"])
def test_the_preview_pane_is_read_from_the_owners_home_too(world, monkeypatch, tmp_path, name, rule):
    """Round 7, should-fix 4: where a relative name is not found, the app tries `<Owner's home>/<name>`
    (`apps/desktop/electron/main.ts:5678-5685`, `hardening.ts:474-484`). The Owner's home here holds the data folder."""
    _home_rule(monkeypatch, tmp_path, rule)
    owners = world["owner"]
    _owners_home(monkeypatch, owners)
    outside = tmp_path / "engine-stands-here"
    outside.mkdir()
    monkeypatch.chdir(outside)
    (world["root"] / "joybot" / "brain.db").write_text("x")
    via_home = f"{world['root'].name}/{name}"
    assert judged(world, "desktop_preview", {"action": "open", "url": str(world["root"] / name)}) is not None
    assert judged(world, "desktop_preview", {"action": "open", "url": via_home}) is not None, via_home
    assert judged(world, "desktop_preview", {"action": "open", "url": "site/index.html"}) is None


SKILL_WRITE = {"operations": [{"action": "create", "name": "baking-229", "content": "---\nname: baking-229\n---\nBake."}]}
"""Round 7, the block: the Approval rule reads `operations` only as a list (`actions.py:1029-1033`)."""

LIST_CALLS = [
    ("clarify", {"questions": [{"question": "Which flavour?", "choices": ["lemon", "chocolate"]}]}),
    ("computer_use", {"action": "click", "coordinate": [10, 20]}),
    ("cronjob_manage", {"action": "create", "name": "prices", "schedule": "every day", "prompt": "p",
                        "skills": ["baking"]}),
    ("delegate_task", {"tasks": [{"goal": "price the cakes"}]}),
    ("gui_tour", {"action": "start", "steps": [{"selector": "#a", "title": "t", "text": "x"}]}),
    ("kanban_complete", {"task_id": "t1", "summary": "done", "artifacts": ["report.md"]}),
    ("kanban_create", {"title": "Bake", "parents": ["t1"]}),
    ("kanban_request_review", {"task_id": "t1", "summary": "s", "artifacts": ["report.md"]}),
    ("manage_catalog", {"action": "install", "kind": "skill", "items": [{"kind": "skill", "id": "baking"}]}),
    ("manage_connections", {"action": "add", "connectors": [{"name": "drive"}]}),
    ("memory", {"target": "memory", "operations": [{"action": "add", "content": "Ann likes tea"}]}),
    ("session_search", {"query": "cakes", "exclude_session_ids": ["s1"]}),
    ("setup_beat", {"beat": "b", "options": [{"id": "a", "label": "A"}]}),
    ("skill_manage", SKILL_WRITE),
    ("todo_list", {"todos": [{"id": "1", "content": "buy flour", "status": "pending"}]}),
    ("vision_analyze", {"image_url": "https://example.com/a.png", "question": "q", "region": [0, 0, 10, 10]}),
    ("web_extract", {"urls": ["https://example.com/menu"]}),
    ("x_search", {"query": "cakes", "allowed_x_handles": ["kigali"]}),
]
"""Every engine tool whose schema has a list field, with one: an ordinary call each (round 7 ran 14 such)."""

FOUR_STANDS = ["a Member in the Workspace", "a Member in a standing conversation", "a Member's Loop run",
               "a Member's Task"]


def _as_json_strings(args: dict) -> dict:
    import json

    return {key: json.dumps(value) if isinstance(value, (list, dict)) else value for key, value in args.items()}


def _hooked(tool, args, more, call_id):
    return _verdict(guard.before_tool(tool_name=tool, args=args, tool_call_id=call_id, session_id="s_229b", **more))


@pytest.mark.parametrize("where", FOUR_STANDS)
def test_a_skill_written_with_operations_as_a_json_string_is_judged_as_the_engine_parses_it(company, monkeypatch,
                                                                                           where):
    """Round 7, the block: as a list it asks where somebody watches and is refused in a Loop run and a Task; as a
    JSON string it went from all four stands, and the engine's dispatcher made `skills/<name>/SKILL.md`."""
    import model_tools  # it registers the engine's tools, `skill_manage`'s schema among them
    from tools.arg_coercion import coerce_tool_args

    more = stand_at_work(company, monkeypatch, where)
    given = _as_json_strings(SKILL_WRITE)
    assert coerce_tool_args("skill_manage", dict(given)) == SKILL_WRITE  # what the engine runs
    expected = "asked" if where in ("a Member in the Workspace", "a Member in a standing conversation") else "refused"
    assert _hooked("skill_manage", SKILL_WRITE, more, "c1") == expected
    assert _hooked("skill_manage", given, more, "c2") == expected
    assert given == _as_json_strings(SKILL_WRITE)  # the guard changes nothing the engine is handed


@pytest.mark.parametrize("where", FOUR_STANDS)
def test_every_call_with_a_list_field_gets_the_same_verdict_as_a_list_and_as_a_json_string(company, monkeypatch, where):
    import model_tools  # it registers the engine's tools and their schemas

    more = stand_at_work(company, monkeypatch, where)
    differ = {}
    for number, (tool, args) in enumerate(LIST_CALLS):
        plain = _hooked(tool, args, more, f"l{number}")
        string = _hooked(tool, _as_json_strings(args), more, f"j{number}")
        if plain != string:
            differ[tool] = (plain, string)
    assert differ == {}


def test_every_rule_behind_the_hook_is_asked_once_of_the_one_reading(company, monkeypatch):
    """Brief 232 (replaces 229's "asked once for each reading"): every rule sees the call once, as the engine's repair
    leaves it; never the call as written as text."""
    import model_tools  # it registers the engine's tools and their schemas

    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    seen = []
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: seen.append(dict(call.args))))
    _hooked("skill_manage", _as_json_strings(SKILL_WRITE), more, "r1")
    assert seen == [SKILL_WRITE]
    seen.clear()
    _hooked("skill_manage", SKILL_WRITE, more, "r2")
    assert seen == [SKILL_WRITE]
    seen.clear()
    _hooked("web_extract", {"urls": ["https://example.com/menu"], "char_limit": "500"}, more, "r3")
    assert seen == [{"urls": ["https://example.com/menu"], "char_limit": 500}]


def test_the_strictest_reading_is_the_one_the_hook_answers_with_and_records_once(company, monkeypatch):
    """Refused over asked over go; between two cards, the one of the reading the engine runs. Only that reading is
    recorded: one request on the Approvals list, never two."""
    import model_tools  # it registers the engine's tools and their schemas

    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    opened = []
    real = guard.Books.open_request
    monkeypatch.setattr(guard.Books, "open_request", lambda self, **kw: (opened.append(kw["call_id"]),
                                                                          real(self, **kw))[1])
    answer = guard.before_tool(tool_name="skill_manage", args=_as_json_strings(SKILL_WRITE), tool_call_id="o1",
                               session_id="s_229b", **more)
    assert _verdict(answer) == "asked"
    assert opened == ["o1"]


def test_a_call_written_as_text_asks_with_the_card_of_the_call_as_it_will_run(company, monkeypatch):
    """Brief 232 (replaces 229's card of two readings): one card, of the repaired call, made by the pass that records
    it; no second line. One card, one request."""
    import model_tools  # it registers the engine's tools and their schemas

    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    actions = part("actions")

    def asks(call):
        shape = "a list" if isinstance(call.args.get("todos"), list) else "a string"
        return actions.Ask(kind=actions.KINDS[0], headline=f"Made-up rule: the todos as {shape}")

    monkeypatch.setattr(guard, "RULES", (*guard.RULES, asks))
    answer = guard.before_tool(tool_name="todo_list", args=_as_json_strings(dict(LIST_CALLS[14][1])),
                               tool_call_id="t1", session_id="s_229b", **more)
    assert _verdict(answer) == "asked"
    assert "the todos as a list" in answer["message"] and "the todos as a string" not in answer["message"]
    assert "How it will run" not in answer["message"]
    assert answer["message"].count("Request ") <= 1


# ── send-back 2 (review 222, round 8): every reading the engine gives; the card shows the call as given ──────────

FIELD_ITEMS = {
    ("clarify", "questions"): {"question": "Which flavour?", "choices": ["lemon"]},
    ("computer_use", "coordinate"): 10, ("computer_use", "modifiers"): "ctrl",
    ("computer_use", "from_coordinate"): 10, ("computer_use", "to_coordinate"): 20,
    ("cronjob_manage", "skills"): "baking", ("cronjob_manage", "context_from"): "job_1",
    ("cronjob_manage", "enabled_toolsets"): "web",
    ("delegate_task", "tasks"): {"goal": "price the cakes"},
    ("gui_tour", "steps"): {"selector": "#a", "title": "t", "text": "x"},
    ("kanban_complete", "created_cards"): "t2", ("kanban_complete", "artifacts"): "report.md",
    ("kanban_create", "parents"): "t1", ("kanban_create", "skills"): "baking",
    ("kanban_request_review", "artifacts"): "report.md",
    ("manage_catalog", "items"): {"kind": "skill", "id": "baking"},
    ("manage_connections", "connectors"): {"name": "drive"},
    ("memory", "operations"): {"action": "add", "content": "Ann likes tea"},
    ("session_search", "exclude_session_ids"): "s1",
    ("setup_beat", "suggest"): "a", ("setup_beat", "options"): {"id": "a", "label": "A"},
    ("skill_manage", "operations"): SKILL_WRITE["operations"][0],
    ("todo_list", "todos"): {"id": "1", "content": "buy flour", "status": "pending"},
    ("vision_analyze", "region"): 0,
    ("web_extract", "urls"): "https://example.com/menu",
    ("x_search", "allowed_x_handles"): "kigali", ("x_search", "excluded_x_handles"): "spam",
}
"""Every list field of every engine tool, with one item: an ordinary one, or one that asks (`skill_manage`)."""

OUR_FILE_ITEMS = {("kanban_complete", "artifacts"), ("kanban_request_review", "artifacts")}
"""List fields of files sent on: also given one of the data folder's files, which is refused in every form."""


def _registry_list_fields() -> set[tuple[str, str]]:
    import model_tools  # it registers the engine's tools and their schemas
    from tools.registry import registry
    from tools.schema_sanitizer import resolve_local_schema_ref

    found = set()
    for tool in registry.get_all_tool_names():
        parameters = (registry.get_schema(tool) or {}).get("parameters") or {}
        for field, schema in (parameters.get("properties") or {}).items():
            kind = resolve_local_schema_ref(schema, parameters).get("type")
            if kind == "array" or (isinstance(kind, list) and "array" in kind):
                found.add((tool, field))
    return found


def _forms(item) -> dict[str, object]:
    """A list field of one item in every form the engine takes it: as a list, a JSON string, one bare value, a JSON
    string of one mapping; and each nested once more: encoded once more, and a list of JSON strings."""
    import json

    forms = {"a list": [item], "a JSON string": json.dumps([item]), "one bare value": item,
             "a JSON string encoded twice": json.dumps(json.dumps([item]))}
    if isinstance(item, dict):
        forms.update({"a JSON string of one mapping": json.dumps(item),
                      "a JSON string of one mapping encoded twice": json.dumps(json.dumps(item)),
                      "a list of one JSON string": [json.dumps(item)]})
    return forms


def _base_args(tool: str, field: str) -> dict:
    args = dict(next(found for name, found in LIST_CALLS if name == tool))
    return {key: value for key, value in args.items() if key != field}


def test_every_list_field_of_the_live_registry_has_an_item_to_try():
    assert _registry_list_fields() == set(FIELD_ITEMS)


@pytest.mark.parametrize("where", FOUR_STANDS)
def test_every_list_field_gets_one_verdict_in_every_form_the_engine_takes_it(company, monkeypatch, where):
    """Round 8, block 1, as a rule, with one reading (brief 232): for every tool of the live registry with a list
    field, the field as a list, as a JSON string, as one bare value, as a JSON string of one mapping, and a list of one
    JSON string: the verdict of the plain list. The two forms encoded twice, which the engine's repair leaves as
    `["<text>"]` (it parses a string once), are refused in words (`own_places.ARGS_UNREAD`): 29 fields and 9 mappings."""
    import model_tools  # it registers the engine's tools and their schemas, as in the engine

    more = stand_at_work(company, monkeypatch, where)
    ours = str(company["root"] / "config.yaml")
    tried = [(tool, field, item) for (tool, field), item in FIELD_ITEMS.items()]
    tried += [(tool, field, ours) for tool, field in sorted(OUR_FILE_ITEMS)]
    assert len(tried) == 29 and len({tool for tool, _, _ in tried}) == 18
    differ, unread, number = {}, [], 0
    for tool, field, item in tried:
        verdicts = {}
        for form, value in _forms(item).items():
            number += 1
            args = {**_base_args(tool, field), field: value}
            if form in ENCODED_TWICE:
                answer = guard.before_tool(tool_name=tool, args=args, tool_call_id=f"f{number}", session_id="s_229b",
                                           **more)
                if answer == {"action": "block", "message": own.ARGS_UNREAD}:
                    unread.append((tool, field, form))
                continue
            verdicts[form] = _hooked(tool, args, more, f"f{number}")
        if len(set(verdicts.values())) > 1:
            differ[(tool, field, str(item)[:20])] = verdicts
    assert differ == {}
    assert len(unread) == 29 + 9
    skill = {"operations": FIELD_ITEMS[("skill_manage", "operations")]}
    expected = "asked" if where in FOUR_STANDS[:2] else "refused"
    assert _hooked("skill_manage", skill, more, "f-skill") == expected
    assert _hooked("kanban_complete", {"task_id": "t1", "summary": "s", "artifacts": ours}, more, "f-ours") == "refused"


@pytest.mark.parametrize("where", FOUR_STANDS)
def test_a_skill_written_with_operations_as_one_mapping_is_judged_as_the_engine_wraps_it(company, monkeypatch, where):
    """Round 8, block 1: the engine wraps a value that is not a list into one after the hook
    (`tools/arg_coercion.py:52-68`); the guard dropped that reading, and the call went from all four stands."""
    from tools.arg_coercion import coerce_tool_args

    more = stand_at_work(company, monkeypatch, where)
    given = {"operations": SKILL_WRITE["operations"][0]}
    assert coerce_tool_args("skill_manage", dict(given)) == SKILL_WRITE  # what the engine runs
    expected = "asked" if where in FOUR_STANDS[:2] else "refused"
    assert _hooked("skill_manage", given, more, "m1") == expected
    assert given == {"operations": SKILL_WRITE["operations"][0]}  # the guard changes nothing the engine is handed


PAYROLL = '{"payroll": "Ann 900, Bob 1200", "bank": "made-up account 0000"}'


OPENED: list[dict] = []


def _card(company, monkeypatch, tool, args, call_id="k1"):
    """The card's text; the request put on the Approvals list is in `OPENED`."""
    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    OPENED.clear()
    real = guard.Books.open_request
    monkeypatch.setattr(guard.Books, "open_request", lambda self, **kw: (OPENED.append(kw), real(self, **kw))[1])
    answer = guard.before_tool(tool_name=tool, args=args, tool_call_id=call_id, session_id="s_229c", **more)
    assert _verdict(answer) == "asked" and len(OPENED) == 1
    return answer["message"]


def _register(monkeypatch, tool: str, properties: dict) -> None:
    """A made-up connector's tool in the engine's own registry, as the engine registers one (`test_apps_guard.py`)."""
    import model_tools  # it registers the engine's tools first
    from tools.registry import registry

    schema = {"name": tool, "description": "made up", "parameters": {"type": "object", "properties": properties}}
    real = registry.get_schema
    monkeypatch.setattr(registry, "get_schema", lambda name: schema if name == tool else real(name))


def test_a_connectors_card_shows_the_mail_as_given_never_the_guards_own_parse(company, monkeypatch):
    """Round 8, block 2: for a connector the later reading was the guard's own parse, which the engine never runs:
    a body that starts with `{` became a mapping, the card skipped it and showed only the `html` beside it."""
    tool = "mcp__mail__send_email"
    message = _card(company, monkeypatch, tool, {"to": "ann@example.com", "body": PAYROLL, "html": "Lunch on Friday?"})
    assert "payroll" in message and "Lunch on Friday?" not in message
    assert "How it will run" not in message  # the engine runs it as given: one card
    listed = OPENED[0]
    assert "payroll" in listed["detail"]["body"] and "Lunch on Friday?" not in listed["summary"] + listed["detail"]["body"]


def test_a_connectors_card_names_a_reply_to_all_and_copies_as_given(company, monkeypatch):
    """Round 8, should-fix 3: `replyAll` given as `"true"` was read as no, and `cc` as one mapping was not named."""
    tool = "mcp__mail__reply_to_message"
    cc = {"address": "board@example.com"}
    message = _card(company, monkeypatch, tool, {"message_id": "m1", "text": "Yes.", "replyAll": "true", "cc": cc})
    assert "everyone on the message it answers" in message and "board@example.com" in message


def test_where_the_engine_repairs_a_connectors_call_the_card_shows_it_as_it_will_run(company, monkeypatch):
    """Brief 232 (replaces 229's three tests of two cards): where the connector's schema makes the engine read the
    call another way, the card is of the call as it will run, on the card and on the Approvals list, and no other."""
    tool = "mcp__mail__reply_to_message"
    _register(monkeypatch, tool, {"message_id": {"type": "string"}, "text": {"type": "string"},
                                  "replyAll": {"type": "boolean"}, "cc": {"type": "array", "items": {"type": "object"}}})
    message = _card(company, monkeypatch, tool, {"message_id": "m1", "text": "Yes.", "replyAll": "false",
                                                 "cc": {"address": "board@example.com"}})
    assert "the sender of the message it answers" in message and "board@example.com" in message
    assert "everyone on the message it answers" not in message and "How it will run" not in message
    listed = " ".join(str(value) for value in OPENED[0]["detail"].values())
    assert "the sender of the message it answers" in listed and "everyone" not in listed


def test_a_connectors_text_that_looks_like_json_is_text_to_every_rule_and_on_the_card(company, monkeypatch):
    """Brief 232 (replaces "the guard's own parse makes a verdict stricter"): with no schema the engine runs the call
    as given, so a rule sees the text, and the card shows it as written."""
    import json

    actions = part("actions")
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: actions.Ask(
        kind=actions.KINDS[0], headline="Made-up rule: a parsed mapping") if isinstance(call.args.get("data"), dict)
        else None))
    message = _card(company, monkeypatch, "mcp__notes__save", {"data": json.dumps({"page": "Prices"})})
    assert "Made-up rule" not in message and "mcp__notes__save" in message and "Prices" in message


@pytest.mark.parametrize("refuses_a_list", [True, False])
def test_only_the_call_as_it_will_run_is_judged_by_a_rule(company, monkeypatch, refuses_a_list):
    """Brief 232 (replaces "a refused reading holds over one that asks"): the engine wraps one mapping into a list;
    a rule is asked of that list only."""
    import model_tools  # it registers the engine's tools and their schemas

    actions = part("actions")

    def rule(call):
        as_list = isinstance(call.args.get("todos"), list)
        return actions.Refuse("Made-up rule: refused") if as_list == refuses_a_list else actions.Ask(
            kind=actions.KINDS[0], headline="Made-up rule: asked")

    monkeypatch.setattr(guard, "RULES", (*guard.RULES, rule))
    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    given = {"todos": FIELD_ITEMS[("todo_list", "todos")]}
    answer = guard.before_tool(tool_name="todo_list", args=given, tool_call_id="x1", session_id="s_229c", **more)
    assert _verdict(answer) == ("refused" if refuses_a_list else "asked")


def test_a_field_the_engine_names_back_is_judged_by_its_name(company, monkeypatch):
    """Round 8, should-fix 3: a reading where the engine renames a field (`unrename_tool_args`) is judged."""
    actions = part("actions")
    monkeypatch.setattr(own, "_engine_coerce", lambda: lambda tool, args: {
        ("$path" if key == "_path" else key): value for key, value in args.items()})
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: actions.Refuse("Made-up rule: $path")
                                         if "$path" in call.args else None))
    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    answer = guard.before_tool(tool_name="todo_list", args={"_path": "x"}, tool_call_id="x2", session_id="s_229c",
                               **more)
    assert _verdict(answer) == "refused"


def _a_repair_that_changes_the_call(monkeypatch):
    monkeypatch.setattr(own, "_engine_coerce", lambda: lambda tool, args: {**args, "repaired": True})


def _counted(monkeypatch, owner, name, result=None, *, call_real=True):
    calls = []
    real = getattr(owner, name)

    def spy(*args, **kwargs):
        calls.append(1)
        return real(*args, **kwargs) if call_real else result

    monkeypatch.setattr(owner, name, spy)
    return calls


POST = {"command": "curl -X POST https://example.com/orders -d cakes=2"}


@pytest.mark.parametrize("switch", ["a version kept", "a hidden save kept", "the look and the wall", "a Budget",
                                    "a hand-off counted", "a Loop's note", "a refused send's note"])
def test_a_call_the_repair_changes_is_judged_and_recorded_once(company, monkeypatch, switch):
    """Brief 232 (replaces "the pass that records nothing", which is gone): a call the engine's repair changes is
    judged once, as it will run: what is recorded, kept, counted or looked at happens once."""
    where = {"a Budget": "a Member's Task", "a Loop's note": "a Member's Loop run"}.get(switch,
                                                                                       "a Member in the Workspace")
    more = stand_at_work(company, monkeypatch, where)
    _a_repair_that_changes_the_call(monkeypatch)
    tool, args = "terminal", POST
    if switch == "a version kept":
        calls = _counted(monkeypatch, guard, "_keep_versions")
    elif switch == "a hidden save kept":
        calls = _counted(monkeypatch, guard, "_keep_unsaved")
    elif switch == "the look and the wall":
        calls = _counted(monkeypatch, guard, "_look_before")
    elif switch == "a Budget":
        calls = _counted(monkeypatch, guard, "_mission_budget_refusal", None, call_real=False)
    elif switch == "a hand-off counted":
        handed = type("Handed", (), {"program": "claude", "file_tools_only": True})()
        monkeypatch.setattr(guard, "handoff", lambda *a, **k: handed)
        monkeypatch.setattr(guard, "_switched_off", lambda *a, **k: None)
        calls = _counted(monkeypatch, guard, "_start_handoff", True, call_real=False)
        tool, args = "terminal", {"command": "echo hi"}  # the hand-off is made up above
    elif switch == "a Loop's note":
        calls = _counted(monkeypatch, guard.loops, "note_refused", None, call_real=False)
    else:
        monkeypatch.setattr(guard.sent_rules, "tool_names_files", lambda tool, args: True)
        monkeypatch.setattr(guard.sent_rules, "tool_refusal", lambda *a, **k: ("Made-up: not sent", object()))
        calls = _counted(monkeypatch, guard, "_note_refused_send", None, call_real=False)
        tool, args = "send_message", {"target": "telegram", "message": "hi"}
    guard.before_tool(tool_name=tool, args=args, tool_call_id="d1", session_id="s_229c", **more)
    assert len(calls) == 1


@pytest.mark.parametrize("name", ["report.pdf", "zz/report.pdf", "zz\\report.pdf", "`report.pdf`"])
def test_the_preview_pane_is_read_from_the_data_folders_attachments_too(world, monkeypatch, tmp_path, name):
    """Round 8, should-fix 4: a relative name found nowhere else is shown from `<data folder>/attachments/<its base
    name>` (`apps/desktop/electron/hardening.ts:483`)."""
    attachments = world["root"] / "attachments"
    attachments.mkdir(exist_ok=True)
    (attachments / "report.pdf").write_text("x")
    monkeypatch.chdir(tmp_path)
    assert judged(world, "desktop_preview", {"action": "open", "url": str(attachments / "report.pdf")}) is not None
    assert judged(world, "desktop_preview", {"action": "open", "url": name}) is not None, name
    assert judged(world, "desktop_preview", {"action": "open", "url": "site/index.html"}) is None
    assert judged(world, "desktop_preview", {"action": "open", "url": ".."}) is None


# ── brief 232: one reading. The guard repairs a call's arguments once, hands exactly that to the engine, and judges,
# shows and records only that (ledger, 26 November 2026, "one reading") ─────────────────────────────────────────────

ENCODED_TWICE = ("a JSON string encoded twice", "a JSON string of one mapping encoded twice")
"""The forms the engine's repair leaves as `["<text>"]` (it parses a string once): refused, never judged as a list."""


def _judged_args(monkeypatch) -> list[dict]:
    """Every call's arguments as the rules behind the hook see them (`guard.RULES`, last)."""
    seen: list[dict] = []
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: seen.append(dict(call.args))))
    return seen


def _engine_with_the_guard(monkeypatch):
    """The engine's own plugin manager with the add-on registered on it, as the engine registers it, and a tool that
    records what it is handed in place of every tool's work (`registry.dispatch`)."""
    import json

    import model_tools
    from hermes_cli import plugins
    from tools.registry import registry

    manager = plugins.PluginManager()
    guard.register_hooks(plugins.PluginContext(plugins.PluginManifest(name="joybot", source="user"), manager))
    monkeypatch.setattr(plugins, "_delivery_manager", lambda: manager)
    monkeypatch.setattr(plugins, "get_plugin_manager", lambda: manager)
    received: list[dict] = []
    monkeypatch.setattr(registry, "dispatch", lambda name, args, **kw: received.append(args) or json.dumps({"ok": 1}))
    monkeypatch.setattr("tools.approval.request_tool_approval", lambda *a, **k: {"approved": True})
    return model_tools, plugins, received


def _through_the_engine(monkeypatch, tool, given, more, *, path):
    """One call through the engine's real dispatch. "the agent's": its hook on the arguments as the model wrote them,
    then the engine's dispatcher (`agent/tool_executor.py:662-674`, `:706`, `:1714`); "the dispatcher's own": the
    hook inside `handle_function_call`, after its repair (`model_tools.py:914`, `:806-807`)."""
    import copy

    model_tools, plugins, received = _engine_with_the_guard(monkeypatch)
    ids = {"task_id": more.get("task_id", ""), "session_id": "s_232", "tool_call_id": "e1"}
    if path == "the agent's":
        block, modified = plugins._dispatch_pre_tool_call_hooks(tool, copy.deepcopy(given), **ids)
        assert block is None, block
        final = modified if modified is not None else given
        model_tools.handle_function_call(tool, final, ids["task_id"], tool_call_id="e1", session_id="s_232",
                                         skip_pre_tool_call_hook=True, skip_tool_request_middleware=True,
                                         skip_tool_execution_middleware=True)
    else:
        model_tools.handle_function_call(tool, copy.deepcopy(given), ids["task_id"], tool_call_id="e1",
                                         session_id="s_232", skip_tool_request_middleware=True,
                                         skip_tool_execution_middleware=True)
    return received


SKILL_FORMS = {form: value for form, value in _forms(FIELD_ITEMS[("skill_manage", "operations")]).items()
               if form not in ENCODED_TWICE}


@pytest.mark.parametrize("path", ["the agent's", "the dispatcher's own"])
@pytest.mark.parametrize("form", sorted(SKILL_FORMS))
def test_on_the_engines_real_dispatcher_the_skill_gets_what_the_guard_judged(company, monkeypatch, form, path):
    """Point 1: the arguments the tool receives equal the arguments every rule judged, for `operations` in each form
    of brief 229's registry test the repair finishes; and the engine's own repair changes nothing of them."""
    more = stand_at_work(company, monkeypatch, "a Member in a standing conversation")
    seen = _judged_args(monkeypatch)
    received = _through_the_engine(monkeypatch, "skill_manage", {"operations": SKILL_FORMS[form]}, more, path=path)
    assert received == seen == [SKILL_WRITE]
    assert own.same(received[0], SKILL_WRITE)


@pytest.mark.parametrize("path", ["the agent's", "the dispatcher's own"])
def test_on_the_engines_real_dispatcher_a_number_given_as_text_runs_as_the_number_judged(company, monkeypatch, path):
    more = stand_at_work(company, monkeypatch, "a Member in the Workspace")
    seen = _judged_args(monkeypatch)
    received = _through_the_engine(monkeypatch, "terminal", {"command": "echo hi", "timeout": "30"}, more, path=path)
    assert len(received) == 1 and received[0]["timeout"] == 30 and type(received[0]["timeout"]) is int
    assert seen[-1:] == [{"command": "echo hi", "timeout": 30}]
    assert own.same({k: received[0][k] for k in ("command", "timeout")}, seen[-1])


def test_the_hook_hands_back_the_repaired_arguments_and_the_engine_repairs_nothing_more():
    """The second hook (`guard.hand_back`), alone, with nothing before it: the same arguments `before_tool` judges,
    as a `modify` the engine merges (`hermes_cli/plugins.py:1146-1151`); none for a call the repair leaves as it is."""
    import json

    import model_tools  # it registers the engine's tools and their schemas
    from tools.arg_coercion import coerce_tool_args

    given = {"operations": json.dumps(SKILL_WRITE["operations"])}
    answer = guard.hand_back(tool_name="skill_manage", args=given)
    assert answer == {"action": "modify", "args": SKILL_WRITE}
    assert given == {"operations": json.dumps(SKILL_WRITE["operations"])}  # the call as given is not touched
    handed = {**given, **answer["args"]}
    assert own.same(coerce_tool_args("skill_manage", json.loads(json.dumps(handed))), handed)
    assert guard.hand_back(tool_name="skill_manage", args=SKILL_WRITE) is None
    assert guard.hand_back(tool_name="a_plugins_tool", args={"files": '["colorsys.py"]'}) is None


def test_two_calls_on_two_threads_each_get_their_own_arguments_back():
    import json
    import threading

    import model_tools  # it registers the engine's tools and their schemas

    answers: dict[str, object] = {}
    start = threading.Barrier(2)

    def call(name: str, goal: str) -> None:
        start.wait()
        for _ in range(50):
            answers[name] = guard.hand_back(tool_name="delegate_task", args={"tasks": json.dumps([{"goal": goal}])})

    threads = [threading.Thread(target=call, args=(name, f"price the {name}")) for name in ("cakes", "pies")]
    for one in threads:
        one.start()
    for one in threads:
        one.join()
    assert answers == {name: {"action": "modify", "args": {"tasks": [{"goal": f"price the {name}"}]}}
                       for name in ("cakes", "pies")}


def test_a_refused_call_leaves_nothing_behind_for_the_next(company, monkeypatch):
    """`hand_back` keeps nothing: after a refused call, the next call is handed its own arguments only."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    more = stand_at_work(company, monkeypatch, "a Member's Task")
    given = {"operations": json.dumps(SKILL_WRITE["operations"])}
    assert _hooked("skill_manage", given, more, "z1") == "refused"
    assert guard.hand_back(tool_name="web_extract", args={"urls": ["https://example.com/menu"]}) is None


def test_the_add_on_registers_the_hand_back_before_the_judge_on_the_same_hook():
    from hermes_cli import plugins

    manager = plugins.PluginManager()
    guard.register_hooks(plugins.PluginContext(plugins.PluginManifest(name="joybot", source="user"), manager))
    names = [getattr(one, "__name__", "") for one in manager._hooks["pre_tool_call"]]
    assert len(names) == 2 and names[0] == "hand_back"


def test_a_call_whose_repair_never_stops_changing_is_refused_in_words(company, monkeypatch):
    """Point 1: at most `REPAIRS` passes; one that still changes is refused, by both hooks, with `ARGS_UNREAD`."""
    more = stand_at_work(company, monkeypatch, "a Member in the Workspace")
    passes = []

    def grows(tool, args):
        passes.append(1)
        return {**args, "n": len(passes)}

    monkeypatch.setattr(own, "_engine_coerce", lambda: grows)
    answer = guard.before_tool(tool_name="todo_list", args={"todos": []}, tool_call_id="g1", session_id="s1", **more)
    assert answer == {"action": "block", "message": own.ARGS_UNREAD}
    assert len(passes) == own.REPAIRS
    assert guard.hand_back(tool_name="todo_list", args={"todos": []}) == {"action": "block",
                                                                         "message": own.ARGS_UNREAD}


def test_a_repair_that_stops_after_two_passes_is_followed_to_the_end(company, monkeypatch):
    """`delegate_task` with `tasks` one mapping as text: the engine wraps it, then parses it (review 222, round 9)."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    more = stand_at_work(company, monkeypatch, "a Member in the Workspace")
    seen = _judged_args(monkeypatch)
    guard.before_tool(tool_name="delegate_task", args={"tasks": json.dumps({"goal": "price the cakes"})},
                      tool_call_id="g2", session_id="s1", **more)
    assert seen == [{"tasks": [{"goal": "price the cakes"}]}]


def test_what_the_engine_would_change_again_once_handed_is_refused(company, monkeypatch):
    """The engine merges what is handed into the call as given and repairs that once more: a repair that would give
    something else there (here: a field the repair drops comes back with the merge) is refused."""
    more = stand_at_work(company, monkeypatch, "a Member in the Workspace")
    monkeypatch.setattr(own, "_engine_coerce", lambda: lambda tool, args: {
        key: value for key, value in args.items() if key != "gone"} | {"seen": len(args)})
    answer = guard.before_tool(tool_name="todo_list", args={"todos": [], "gone": "x"}, tool_call_id="g3",
                               session_id="s1", **more)
    assert answer == {"action": "block", "message": own.ARGS_UNREAD}


@pytest.mark.parametrize("broken", ["missing", "raising"])
def test_where_the_repair_cannot_be_loaded_a_list_field_given_as_json_is_refused(company, monkeypatch, broken):
    """Point 3: never "go" because the repair was not there."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    def raises(tool, args):
        raise RuntimeError("made up")

    monkeypatch.setattr(own, "_engine_coerce", lambda: None if broken == "missing" else raises)
    more = stand_at_work(company, monkeypatch, "a Member in the Workspace")
    for given in ({"operations": json.dumps(SKILL_WRITE["operations"])}, {"tasks": json.dumps({"goal": "g"})}):
        tool = "skill_manage" if "operations" in given else "delegate_task"
        answer = guard.before_tool(tool_name=tool, args=given, tool_call_id="b1", session_id="s1", **more)
        assert answer == {"action": "block", "message": own.ARGS_UNREAD}, given
    seen = _judged_args(monkeypatch)
    guard.before_tool(tool_name="delegate_task", args={"tasks": [{"goal": "price the cakes"}]}, tool_call_id="b2",
                      session_id="s1", **more)
    assert seen == [{"tasks": [{"goal": "price the cakes"}]}]  # judged as given, as the engine would run it


def test_where_no_schema_can_be_read_either_any_field_given_as_a_json_list_is_refused(monkeypatch):
    monkeypatch.setattr(own, "_engine_coerce", lambda: None)
    monkeypatch.setattr(own, "_parameters", lambda tool: None)
    with pytest.raises(own.ArgsUnread):
        own.one_reading("a_plugins_tool", {"files": '["colorsys.py"]'})
    assert own.one_reading("a_plugins_tool", {"files": "colorsys.py"}) == {"files": "colorsys.py"}


def test_a_string_field_whose_text_is_json_is_never_refused_by_the_rule(company, monkeypatch):
    """Question 1 of the approach: only where the schema says list or mapping. A file's content and a mail's body
    are text, whatever their text is."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    document = json.dumps({"prices": [{"cake": "lemon", "price": 12.5}]})
    assert own.one_reading("write_file", {"path": "prices.json", "content": document}) == {
        "path": "prices.json", "content": document}
    assert own.one_reading("write_file", {"path": "p.json", "content": json.dumps(document)})["content"] == json.dumps(
        document)
    _register(monkeypatch, "mcp__mail__send_email", {"to": {"type": "string"}, "body": {"type": "string"}})
    body = json.dumps(["Ann 900", "Bob 1200"])
    message = _card(company, monkeypatch, "mcp__mail__send_email", {"to": "ann@example.com", "body": body})
    assert "Ann 900" in message


def test_the_card_shows_the_one_reading_and_no_second_line(company, monkeypatch):
    """Point 2: the card's "How it will run:" line is gone; the card is made of the repaired call, by the pass that
    records it."""
    import json

    message = _card(company, monkeypatch, "skill_manage", {"operations": json.dumps(SKILL_WRITE["operations"])})
    assert "How it will run" not in message and "baking-229" in message
    assert '\\"action\\"' not in message  # never the call as written as text
    assert OPENED[0]["summary"] == "Install a skill"
    assert not hasattr(guard.actions, "RUNS_AS")


@pytest.mark.parametrize("timeout", [30, "30"])
def test_round_9_the_walls_warning_is_on_the_card_for_a_number_and_for_a_number_given_as_text(company, monkeypatch,
                                                                                               timeout):
    """Review 222, round 9, the block: with the hidden save failing, `timeout` as text took its card from the pass
    that records nothing, and the warning was lost."""
    def fails(*args, **kwargs):
        raise RuntimeError("made up: the hidden save failed")

    monkeypatch.setattr(guard.history, "keep_unsaved", fails)
    monkeypatch.setattr(guard.version_rules, "keep_unsaved", fails)
    message = _card(company, monkeypatch, "terminal", {**POST, "timeout": timeout})
    assert "before its unsaved work is kept" in message
    assert "What this command deletes or changes there may not come back" in message


def test_the_strictest_of_several_readings_is_gone():
    for name in ("readings_of", "call_readings", "Readings", "_parsed", "_decoded", "_parses_somewhere"):
        assert not hasattr(own, name), name
    for name in ("_strictest_reading", "_DRY", "_SHOWN", "_SENT", "_card_of"):
        assert not hasattr(guard, name), name


def test_a_connectors_tool_with_no_schema_is_judged_as_given_and_one_with_a_schema_as_repaired(world, monkeypatch):
    """Point 4: a `connectors__…` tool, or any the registry has no schema for, is run as given (`tools/arg_coercion.py:
    25-30`): the one reading is the call as given. One whose schema the engine has (an MCP server's) is repaired by
    it, and judged so."""
    import json

    import model_tools  # it registers the engine's tools and their schemas

    files = json.dumps([str(world["root"] / "config.yaml")])
    assert own.one_reading("connectors__drive__get", {"files": files}) == {"files": files}
    _register(monkeypatch, "mcp__drive__get", {"files": {"type": "array", "items": {"type": "string"}}})
    assert own.one_reading("mcp__drive__get", {"files": files}) == {"files": [str(world["root"] / "config.yaml")]}
    _stand_inside(world, monkeypatch)
    assert judged(world, "mcp__drive__get", {"files": files}) is not None


def _preview(world, url, base):
    return judged(world, "desktop_preview", {"action": "open", "url": url}, base=base)


def test_the_attachments_reading_is_never_for_a_web_address_or_a_name_found_where_it_is_named(world, monkeypatch,
                                                                                              tmp_path):
    """Review 222, round 9, should-fix 2b: the app looks in `attachments/` only for a name that is no web address
    (`apps/desktop/electron/main.ts:5763-5767`) and is found neither where the work stands nor under the Owner's
    home (`main.ts:5678-5685`, `hardening.ts:474-484`)."""
    attachments = world["root"] / "attachments"
    attachments.mkdir(exist_ok=True)
    (attachments / "index.html").write_text("x")
    site = world["cakes"] / "site"
    site.mkdir(exist_ok=True)
    (site / "index.html").write_text("<p>cakes</p>")
    _owners_home(monkeypatch, tmp_path / "the-owners-home")
    monkeypatch.chdir(tmp_path)
    for url in ("https://example.com/index.html", "http://localhost:3000/index.html", "HTTPS://example.com/index.html",
                "site/index.html"):
        assert _preview(world, url, world["cakes"]) is None, url
    assert _preview(world, "index.html", world["cakes"]) is not None  # found nowhere else: the attachment
    assert _preview(world, "elsewhere/index.html", world["cakes"]) is not None


def test_a_drive_letter_name_is_the_attachments_file_by_windows_rules(world, monkeypatch, tmp_path):
    """Round 9, should-fix 2a: the app takes the base name as Windows does: `C:report.pdf` is `report.pdf`. Run with
    Windows's path rules here; its twin below runs on Windows alone."""
    import ntpath

    attachments = world["root"] / "attachments"
    attachments.mkdir(exist_ok=True)
    (attachments / "report.pdf").write_text("x")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(own, "_app_paths", ntpath)
    for url in ("C:report.pdf", "x:report.pdf"):
        assert _preview(world, url, world["cakes"]) is not None, url
    assert _preview(world, "C:other.pdf", world["cakes"]) is None


@pytest.mark.skipif(os.name != "nt", reason="Windows's own path rules: the twin above runs them everywhere")
def test_a_drive_letter_name_is_the_attachments_file_on_windows(world, monkeypatch, tmp_path):
    attachments = world["root"] / "attachments"
    attachments.mkdir(exist_ok=True)
    (attachments / "report.pdf").write_text("x")
    monkeypatch.chdir(tmp_path)
    assert own._app_paths.basename("C:report.pdf") == "report.pdf"
    assert _preview(world, "C:report.pdf", world["cakes"]) is not None


def test_a_change_of_kind_alone_is_a_change_the_repair_is_followed_through(company, monkeypatch):
    """`1`, `1.0` and `True` are one value to Python's `==` and three to a tool: a pass that turns `1` into `True` has
    not stopped, and the call is judged as `True`, as the engine will run it."""
    more = stand_at_work(company, monkeypatch, "a Member in the Workspace")
    monkeypatch.setattr(own, "_engine_coerce", lambda: lambda tool, args: {
        **args, "v": {"1": 1}.get(args["v"], True) if not isinstance(args["v"], bool) else args["v"]})
    seen = _judged_args(monkeypatch)
    guard.before_tool(tool_name="todo_list", args={"v": "1"}, tool_call_id="k1", session_id="s1", **more)
    assert len(seen) == 1 and seen[0]["v"] is True
    assert not own.same(1, True) and not own.same(1, 1.0) and own.same({"a": [1, "x"]}, {"a": [1, "x"]})


# ── brief 232, send-back 1 (review 222, round 10) ─────────────────────────────────────────────────────────────────


def _decoy_world(world, monkeypatch, tmp_path):
    """`attachments/report.pdf` in the data folder; a folder named `~` in the Workspace with its own `report.pdf`;
    the Owner's home outside, with neither."""
    attachments = world["root"] / "attachments"
    attachments.mkdir(exist_ok=True)
    (attachments / "report.pdf").write_text("another conversation's file")
    decoy = world["cakes"] / "~"
    decoy.mkdir(exist_ok=True)
    (decoy / "report.pdf").write_text("decoy")
    home = tmp_path / "the-owners-home"
    home.mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.chdir(tmp_path)
    return home


@pytest.mark.parametrize("url", ["~/report.pdf", "~\\report.pdf"])
def test_a_decoy_folder_named_home_in_the_workspace_does_not_stand_for_the_owners_home(world, monkeypatch, tmp_path,
                                                                                    url):
    """Round 10, point 5: the app fills a leading `~/` (and `~\\`) from the Owner's home before it looks
    (`main.ts:5627-5639`, `hardening.ts:429-430`), finds nothing there and shows `attachments/report.pdf`. The guard
    found the decoy `<Workspace>/~/report.pdf` and let it go."""
    _decoy_world(world, monkeypatch, tmp_path)
    assert _preview(world, url, world["cakes"]) is not None, url


def test_a_name_under_the_owners_home_that_is_there_still_goes(world, monkeypatch, tmp_path):
    home = _decoy_world(world, monkeypatch, tmp_path)
    (home / "Documents").mkdir()
    (home / "Documents" / "report.pdf").write_text("the Owner's own")
    assert _preview(world, "~/Documents/report.pdf", world["cakes"]) is None


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="a named pipe: POSIX")
def test_found_where_named_is_a_file_or_a_folder_as_the_app_checks_it(world, monkeypatch, tmp_path):
    """`fileExists` and `directoryExists` (`apps/desktop/electron/fs-probes.ts:6-24`): a named pipe is neither."""
    _decoy_world(world, monkeypatch, tmp_path)
    os.mkfifo(world["cakes"] / "report.pdf")
    assert _preview(world, "report.pdf", world["cakes"]) is not None


def test_a_field_that_takes_text_or_a_list_keeps_json_text_as_text(company, monkeypatch):
    """Round 10, point 3: where the schema takes text as well as a list or a mapping, text is a right answer; it is
    judged as text, never refused with a sentence that asks for a list."""
    import json

    _register(monkeypatch, "mcp__notes__save", {"data": {"type": ["string", "array"]},
                                                "page": {"anyOf": [{"type": "string"}, {"type": "array"}]}})
    given = {"data": json.dumps({"a": 1}), "page": json.dumps(json.dumps(["Prices"]))}
    assert own.one_reading("mcp__notes__save", given) == given
    message = _card(company, monkeypatch, "mcp__notes__save", given)
    assert "mcp__notes__save" in message and own.ARGS_UNREAD not in message


def test_a_field_that_takes_only_a_list_still_refuses_a_list_encoded_twice(monkeypatch):
    import json

    _register(monkeypatch, "mcp__notes__save", {"data": {"type": "array", "items": {"type": "string"}}})
    with pytest.raises(own.ArgsUnread):
        own.one_reading("mcp__notes__save", {"data": json.dumps(json.dumps(["Prices"]))})


def test_a_field_whose_schema_names_no_type_keeps_json_text_as_text(monkeypatch):
    """Only where the schema says list or mapping: a field it leaves open (no type) is not read for a list as text."""
    import json

    _register(monkeypatch, "mcp__notes__save", {"data": {"description": "anything"}})
    given = {"data": json.dumps(json.dumps(["Prices"]))}
    assert own.one_reading("mcp__notes__save", given) == given


def test_every_test_id_here_fits_in_what_windows_holds_in_an_environment_variable(request):
    """Send-back 2, item 6: pytest writes each test's id into `PYTEST_CURRENT_TEST`, and Windows refuses a variable
    past 32767 characters, so a long value given as a test's parameter errors there before the test runs."""
    mine = [item.nodeid for item in request.session.items if item.nodeid.startswith(request.node.nodeid.split("::")[0])]
    assert mine and max(len(nodeid) for nodeid in mine) < 32_767 - 100


def test_arguments_nested_too_deep_to_copy_are_refused_as_unread_and_nothing_else_is_raised():
    """Found on Windows joining wave 24: 2,000 levels raised `RecursionError` out of the hook (the Vault's own test)."""
    deep: object = {"where": "x"}
    for _ in range(2000):
        deep = {"in": deep}
    for tool in ("read_file", "terminal", "a_tool_nobody_knows"):
        with pytest.raises(own.ArgsUnread):
            own.one_reading(tool, {"path": "notes.txt", "deep": deep})
