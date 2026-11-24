"""Loads the add-on from its folder, the way Hermes does, and gives each test an empty data folder."""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import pytest

ADDON_DIR = Path(__file__).resolve().parents[1] / "addon" / "joybot"
PACKAGE = "joybot_addon"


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
