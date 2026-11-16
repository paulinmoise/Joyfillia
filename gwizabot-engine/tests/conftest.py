"""Loads the add-on from its folder, the way Hermes does, and gives each test an empty data folder."""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import pytest

ADDON_DIR = Path(__file__).resolve().parents[1] / "addon" / "gwizabot"
PACKAGE = "gwizabot_addon"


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
