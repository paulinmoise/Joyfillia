"""The first set of plugins (stage 6, phase 9): each passes the shelf's check and reaches nothing.

A plugin is one line in FIRST_SET_PLUGINS under a comment with its worker's plugin names; add lines, never reorder.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

shelf_part = part("plugin_shelf")
FIRST_SET_DIR = ADDON_DIR / "first_set"

FIRST_SET_PLUGINS = [
    # Notepad, Timer, Colours (brief 170)
    "notepad",
    "timer",
    "colours",
]

ACTIONS = {
    "notepad": {"list_notes", "read_note", "add_note"},
    "timer": {"start_timer"},
    "colours": {"make_palette"},
}


@pytest.mark.parametrize("plugin_id", FIRST_SET_PLUGINS)
def test_manifest_passes_the_shelf_and_reaches_nothing(plugin_id):
    checked = shelf_part.check_folder(FIRST_SET_DIR / plugin_id)
    manifest = checked.manifest
    assert manifest.id == plugin_id
    assert plugin_id in shelf_part.FIRST_SET
    assert manifest.network == ()
    assert manifest.account is None
    assert manifest.checkout is None
    assert shelf_part.reaches_nothing(manifest)
    assert shelf_part.starting_choice(manifest) == "allowed"
    assert manifest.kind == "simple"


@pytest.mark.parametrize("plugin_id", sorted(ACTIONS))
def test_actions_are_the_designs(plugin_id):
    manifest = shelf_part.check_folder(FIRST_SET_DIR / plugin_id).manifest
    assert {a.name for a in manifest.actions} == ACTIONS[plugin_id]


@pytest.mark.parametrize("plugin_id", FIRST_SET_PLUGINS)
def test_pages_use_only_the_kit_and_their_own_files(plugin_id):
    folder = FIRST_SET_DIR / plugin_id
    for page in folder.glob("*.html"):
        text = page.read_text(encoding="utf-8")
        for link in re.findall(r'(?:src|href)="([^"]+)"', text):
            assert not re.match(r"^(?:[a-z]+:)?//|^[a-z]+:", link), link
            assert link.startswith("/kit/joyfillia.js") or (folder / link).is_file(), link
    for script in list(folder.glob("*.js")) + list(folder.glob("*.css")):
        text = script.read_text(encoding="utf-8")
        assert not re.search(r"https?://|\beval\(|new Function|innerHTML|document\.write|@import", text), script.name


@pytest.mark.parametrize("plugin_id", FIRST_SET_PLUGINS)
def test_installs_at_the_first_start(plugin_id, root):
    BrainStore = part("store").BrainStore
    shelf = shelf_part.Shelf(BrainStore(root / "joybot"), root / "joybot")
    assert plugin_id in shelf.install_first_set(FIRST_SET_DIR)


def run_node(source: str, *args: str):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed here")
    done = subprocess.run([node, "-e", source, *args], capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ── Notepad ──────────────────────────────────────────────────────────────────


def test_notepad_finds_a_note_by_its_title():
    out = run_node(
        """
const n = require(process.argv[1])
const notes = [{id:'a',title:'Shopping'},{id:'b',title:'Ideas for May'}]
console.log(JSON.stringify([n.findNote(notes,'ideas for may'), n.findNote(notes,'shop'), n.findNote(notes,'zzz')]))
""",
        str(FIRST_SET_DIR / "notepad" / "notes.js"),
    )
    assert out == [{"id": "b", "title": "Ideas for May"}, {"id": "a", "title": "Shopping"}, None]


def test_notepad_cuts_titles_and_bodies():
    out = run_node(
        """
const n = require(process.argv[1])
console.log(JSON.stringify([n.cleanTitle('  '+'x'.repeat(200)).length, n.cleanTitle('   '), n.cleanBody('y'.repeat(200000)).length]))
""",
        str(FIRST_SET_DIR / "notepad" / "notes.js"),
    )
    assert out == [80, "Untitled", 100000]


# ── Timer ────────────────────────────────────────────────────────────────────


def test_timer_formats_and_bounds():
    out = run_node(
        """
const t = require(process.argv[1])
console.log(JSON.stringify([t.clock(0), t.clock(65000), t.clock(3661000), t.watch(1234), t.seconds(90), t.seconds(0), t.seconds(86401), t.seconds('x'), t.seconds(1.4)]))
""",
        str(FIRST_SET_DIR / "timer" / "clock.js"),
    )
    assert out == ["0:00", "1:05", "1:01:01", "0:01.2", 90, None, None, None, 1]


def test_timer_left_never_goes_below_zero():
    out = run_node(
        "const t=require(process.argv[1]);console.log(JSON.stringify([t.left(1000,400), t.left(1000,2000)]))",
        str(FIRST_SET_DIR / "timer" / "clock.js"),
    )
    assert out == [600, 0]


# ── Colours ──────────────────────────────────────────────────────────────────


def test_colours_reads_codes_and_refuses_the_rest():
    out = run_node(
        """
const p = require(process.argv[1])
console.log(JSON.stringify(['#3366cc','3366CC','#36c','#12','red','#gggggg','', '#3366cc00', null].map(p.readColour)))
""",
        str(FIRST_SET_DIR / "colours" / "palette.js"),
    )
    assert out == ["#3366cc", "#3366cc", "#3366cc", None, None, None, None, None, None]


def test_colours_contrast_is_the_standard_ratio():
    out = run_node(
        "const p=require(process.argv[1]);console.log(JSON.stringify([p.contrast('#ffffff','#000000'),p.contrast('#ffffff','#ffffff'),p.contrast('#767676','#ffffff')]))",
        str(FIRST_SET_DIR / "colours" / "palette.js"),
    )
    assert out == [21, 1, 4.54]


def test_colours_palette_has_nine_steps_and_notes():
    out = run_node(
        """
const p = require(process.argv[1])
const s = p.palette('#3366cc')
console.log(JSON.stringify({n:s.length, first:s[0].code, ok:s.every(x=>/^#[0-9a-f]{6}$/.test(x.code)), notes:s.every(x=>typeof x.note==='string'&&x.note.length>0), base:s.some(x=>x.code==='#3366cc')}))
""",
        str(FIRST_SET_DIR / "colours" / "palette.js"),
    )
    assert out["n"] == 9 and out["ok"] and out["notes"] and out["base"]
