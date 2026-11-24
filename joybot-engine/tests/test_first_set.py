"""The first set of Joyfillia's own plugins (stage 6, phase 9): each is a folder under `first_set/<id>/`.

A plugin is one line in PLUGINS: its id, its actions' names (the design's table) and its `reach.files`.
Each worker adds its own lines under a comment with its plugins' names, never reordering."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore

FIRST_SET = ADDON_DIR / "first_set"

PLUGINS = [
    # Icons, QR codes, Pictures (brief 171)
    ("icons", ("find_icons",), ()),
    ("qr-codes", ("make_qr",), ()),
    ("pictures", (), ("pick", "save")),
]

# What a page of the first set may never hold: a way out of its box, or a way to run text as code.
FORBIDDEN = [
    r"https?://",
    r"\beval\s*\(",
    r"\bnew\s+Function\b",
    r"\binnerHTML\b",
    r"\bouterHTML\b",
    r"\binsertAdjacentHTML\b",
    r"\bdocument\.write\b",
    r"\bXMLHttpRequest\b",
    r"\bWebSocket\b",
    r"\bimportScripts\b",
    r"\blocalStorage\b",
    r"\bfetch\s*\(",
]


def ids() -> list[str]:
    return [plugin for plugin, _, _ in PLUGINS]


def folder_of(plugin: str) -> Path:
    return FIRST_SET / plugin


def files_of(plugin: str) -> list[Path]:
    return sorted(p for p in folder_of(plugin).rglob("*") if p.is_file())


@pytest.mark.parametrize(("plugin", "actions", "files"), PLUGINS, ids=ids())
def test_manifest_passes_the_shelfs_check(plugin, actions, files):
    checked = shelf_part.check_folder(folder_of(plugin))
    manifest = checked.manifest
    assert manifest.id == plugin
    assert plugin in shelf_part.FIRST_SET
    assert manifest.kind == "simple"
    assert [a.name for a in manifest.actions] == list(actions)
    assert manifest.files == tuple(files)


@pytest.mark.parametrize(("plugin", "actions", "files"), PLUGINS, ids=ids())
def test_it_reaches_nothing(plugin, actions, files):
    manifest = shelf_part.check_folder(folder_of(plugin)).manifest
    assert shelf_part.reaches_nothing(manifest)
    assert manifest.network == ()
    assert manifest.account is None
    assert manifest.checkout is None
    assert shelf_part.starting_choice(manifest) == "allowed"


@pytest.mark.parametrize(("plugin", "actions", "files"), PLUGINS, ids=ids())
def test_its_actions_answer_to_the_names_and_say_what_they_change(plugin, actions, files):
    manifest = shelf_part.check_folder(folder_of(plugin)).manifest
    script = "".join(p.read_text(encoding="utf-8") for p in files_of(plugin) if p.suffix == ".js")
    for action in manifest.actions:
        assert re.search(rf"actions\.on\(\s*'{action.name}'", script), action.name
        assert action.changes is False  # the set's actions here only read or make; none writes data


@pytest.mark.parametrize(("plugin", "actions", "files"), PLUGINS, ids=ids())
def test_it_uses_only_its_own_files_and_the_kit(plugin, actions, files):
    page = (folder_of(plugin) / "index.html").read_text(encoding="utf-8")
    assert '<script src="/kit/joyfillia.js"></script>' in page
    for path in files_of(plugin):
        text = path.read_text(encoding="utf-8")
        for rule in FORBIDDEN:
            assert not re.search(rule, text.replace("http://www.w3.org/2000/svg", "")), (path.name, rule)
    # no file of its own at kit/, and only the kinds the shelf installs
    assert not (folder_of(plugin) / "kit").exists()


@pytest.mark.parametrize(("plugin", "actions", "files"), PLUGINS, ids=ids())
def test_it_installs_as_first_set_once(tmp_path, plugin, actions, files):
    home = tmp_path / "home"
    home.mkdir()
    store = BrainStore(home)
    try:
        shelf = shelf_part.Shelf(store, home)
        assert plugin in shelf.install_first_set(FIRST_SET)
        installed = shelf.get(plugin)
        assert installed.came_from == "first_set"
        assert installed.manifest.id == plugin
        assert shelf.choices(plugin) == {name: "allowed" for name in actions}
        assert plugin not in shelf.install_first_set(FIRST_SET)
    finally:
        store.close()
