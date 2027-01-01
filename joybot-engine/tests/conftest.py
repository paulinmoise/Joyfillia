"""Loads the add-on from its folder, the way Hermes does, and gives each test an empty data folder."""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import pytest

ADDON_DIR = Path(__file__).resolve().parents[1] / "addon" / "joybot"
PACKAGE = "joybot_addon"

# A rule is tested with the clock held; a speed is measured, alone, on a quiet computer (ledger, brief 129): a test
# that fails because another program was busy tests the computer, not Joyfillia.
HELD = 600
"""Seconds of the clock a hidden save may take, and of CPU time the versions' wall may spend, in every test. A test of
the limit itself sets its own after this."""
SLOW = os.environ.get("JOYFILLIA_SLOW_TESTS") == "1"
slow = pytest.mark.skipif(not SLOW, reason="a speed or a size that takes minutes, measured alone on a quiet computer "
                                           "(brief 129): set JOYFILLIA_SLOW_TESTS=1")


def within(took: float, most: float) -> bool:
    """A time measured in an everyday test is held to its bound only with JOYFILLIA_SLOW_TESTS=1."""
    return took < most or not SLOW


def load_addon():
    """The add-on as a package, so its files can import each other."""
    if PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            PACKAGE, ADDON_DIR / "__init__.py", submodule_search_locations=[str(ADDON_DIR)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[PACKAGE] = module
        spec.loader.exec_module(module)
    return sys.modules[PACKAGE]


def part(name: str):
    """One file of the add-on, e.g. part('store')."""
    load_addon()
    return importlib.import_module(f"{PACKAGE}.{name}")


@pytest.fixture(autouse=True, scope="session")
def the_engines_readers_loaded():
    """The engine's readers of an answer and what their first path check loads, loaded once before any test, as the
    running engine has them from its start (brief 347, section 2; brief 348): no test pays for that loading in its
    answer's time because of where it falls in the order. Only modules are loaded; no file is read."""
    for name in ("gateway.platforms.base", "gateway.media_policy", "gateway.platforms.docker_media_paths",
                 "tools.terminal_tool"):  # the last two, for a path written the Linux way (brief 347)
        importlib.import_module(name)


@pytest.fixture(autouse=True)
def no_limit_by_load(monkeypatch):
    monkeypatch.setattr(part("history"), "UNSAVED_SECONDS", HELD)
    monkeypatch.setattr(part("versions"), "MOST_CPU_SECONDS", HELD)
    monkeypatch.setattr(part("folder"), "WALK_LIMIT", HELD)  # the hold's walk and reading (brief 173)
    monkeypatch.setattr(part("folder"), "READING_LIMIT", HELD)


@pytest.fixture(autouse=True)
def a_home_of_its_own(tmp_path_factory, monkeypatch):
    """Brief 275, slice 3, step 3: `/summary` makes an Agent's own folder in the home folder. Every test has a home of
    its own and its own run, never the computer's."""
    own = tmp_path_factory.mktemp("owner-home")

    # Both copies of the add-on a test may load: its own (`part`), and the dashboard's (`plugin_api._part`). The place
    # is `low.agents_place`, which agent_folders and own_places both ask.
    for low, agent_folders in ((part("low"), part("agent_folders")), (_owner_api_part("low"), _owner_api_part("agent_folders"))):
        monkeypatch.setattr(low, "agents_place", lambda: own / "Joyfillia" / "Agents")
        monkeypatch.setattr(agent_folders, "_tried", set())
        monkeypatch.setattr(agent_folders, "_ready", {})


def _owner_api_part(name: str):
    """One file of the add-on as the dashboard's web API loads it (`dashboard/plugin_api.py` `_part`)."""
    owner = "joybot_owner_api"
    if owner not in sys.modules:
        spec = importlib.util.spec_from_file_location(owner, ADDON_DIR / "__init__.py", submodule_search_locations=[str(ADDON_DIR)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[owner] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f"{owner}.{name}")


@pytest.fixture(autouse=True)
def witnesses_of_its_own(tmp_path_factory, monkeypatch):
    """Every test keeps the store's witnesses (send back 1 of review 194) in a folder of its own, never in the
    computer's: a store a test makes is witnessed there, and nowhere else. The product reads only `LOCALAPPDATA`
    (send back 2): a test replaces `witness.folder` itself, and a program a test starts gets a `LOCALAPPDATA` of its
    own. Both copies of the add-on a test may load, as in `a_home_of_its_own`: the web API's wrote into the computer's
    own folder until brief 368's builder found out why a second run with the same `--basetemp` failed."""
    own = tmp_path_factory.mktemp("witness")
    for one in (part("witness"), _owner_api_part("witness")):
        monkeypatch.setattr(one, "folder", lambda: own)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """An empty data folder."""
    home = tmp_path / "home"
    home.mkdir()
    return home


@pytest.fixture
def source() -> Path:
    """The add-on's own folder in the repository."""
    return ADDON_DIR


@pytest.fixture(autouse=True)
def a_16_gb_computer(monkeypatch):
    """Every test runs on a computer of 16 GB, so light mode (stage 7, phase 6b) is off by the memory
    whatever computer runs the tests. A test that needs another size sets `light.memory_gb` itself.
    Light mode's per-program memory of the switch and of the places held starts empty."""
    light = part("light")
    monkeypatch.setattr(light, "memory_gb", lambda: 16.0)
    monkeypatch.setattr(light, "_SWITCH", [])
    monkeypatch.setattr(light, "_HELD", {})


@pytest.fixture(autouse=True)
def the_guard_remembers_nothing_unread(monkeypatch):
    """The guard's per-program memory of books it could not read, and of model calls kept until they can be
    written (brief 183), starts empty in every test."""
    guard = part("guard")
    monkeypatch.setattr(guard, "_PENDING", {})
    monkeypatch.setattr(guard, "_PENDING_NOTED", set())
    monkeypatch.setattr(guard, "_UNREAD", {"busy_since": None, "told": False})
