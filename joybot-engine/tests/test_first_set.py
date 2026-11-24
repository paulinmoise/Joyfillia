"""The first set of Joyfillia's own plugins (stage 6, phase 9): each is a folder of `first_set/<id>/` that the shelf
accepts, that reaches nothing outside its box, and whose rules (its `logic.js`) are tried here with node.

To add a plugin of the set, add its id to the list, one per line, under a comment with the brief's number and the
plugins' names. Never reorder the list.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore

FIRST_SET_DIR = ADDON_DIR / "first_set"

FIRST_SET_PLUGINS = [
    # 169: Board, Data table, Timeline
    "board",
    "data-table",
    "timeline",
]

# The plugins of the set that declare `reach.files`: the Owner picks each file, each time.
WITH_FILES = {"data-table", "pictures"}

# What a plugin of the set may not do at all, whatever it says: reach out, make markup of what was typed, run text.
FORBIDDEN = [
    r"\bfetch\s*\(",
    r"XMLHttpRequest",
    r"\bWebSocket\b",
    r"\bEventSource\b",
    r"sendBeacon",
    r"https?://",
    r"\binnerHTML\b",
    r"\bouterHTML\b",
    r"insertAdjacentHTML",
    r"document\.write",
    r"\beval\s*\(",
    r"new\s+Function",
    r"localStorage|sessionStorage|indexedDB",
    r"window\.open|\bimport\s*\(|importScripts",
]

NODE = shutil.which("node")


@pytest.fixture(params=FIRST_SET_PLUGINS)
def plugin_id(request) -> str:
    return request.param


def test_its_manifest_passes_the_shelfs_check(plugin_id):
    checked = shelf_part.check_folder(FIRST_SET_DIR / plugin_id)
    manifest = checked.manifest
    assert manifest.id == plugin_id and manifest.id in shelf_part.FIRST_SET
    assert manifest.kind == "simple"


def test_it_reaches_nothing_outside_its_box(plugin_id):
    manifest = shelf_part.check_folder(FIRST_SET_DIR / plugin_id).manifest
    assert manifest.network == () and manifest.account is None and manifest.checkout is None
    assert (set(manifest.files) <= {"pick", "save"}) and (bool(manifest.files) == (plugin_id in WITH_FILES))


def test_its_page_loads_only_its_own_files_and_the_kit(plugin_id):
    folder = FIRST_SET_DIR / plugin_id
    page = (folder / "index.html").read_text(encoding="utf-8")
    sources = re.findall(r'(?:src|href)="([^"]*)"', page)
    assert "/kit/joyfillia.js" in sources
    for source in sources:
        assert source == "/kit/joyfillia.js" or (folder / source).is_file(), source


def test_its_files_hold_nothing_that_reaches_out_or_runs_text(plugin_id):
    for path in sorted((FIRST_SET_DIR / plugin_id).iterdir()):
        if path.suffix in {".js", ".html", ".css"}:
            text = path.read_text(encoding="utf-8")
            for rule in FORBIDDEN:
                assert not re.search(rule, text), f"{path.name} matches {rule}"
            assert not re.search(r"url\(", text) or path.suffix != ".css"


def test_its_files_are_written_with_plain_line_ends(plugin_id):
    for path in (FIRST_SET_DIR / plugin_id).iterdir():
        assert b"\r" not in path.read_bytes(), path.name


def test_it_installs_through_the_shelfs_first_start_install_and_every_action_starts_allowed(plugin_id, root):
    store = BrainStore(root / "joybot")
    try:
        shelf = shelf_part.Shelf(store, root / "joybot")
        assert plugin_id in shelf.install_first_set(FIRST_SET_DIR)
        installed = shelf.get(plugin_id)
        assert installed.maker == "Joyfillia"
        assert set(shelf.choices(plugin_id).values()) == {"allowed"}
    finally:
        store.close()


def test_its_actions_are_the_plans(plugin_id):
    wanted = {
        "board": {"list_cards", "add_card", "move_card"},
        "data-table": {"list_rows", "add_row"},
        "timeline": {"list_events", "add_event"},
    }
    manifest = shelf_part.check_folder(FIRST_SET_DIR / plugin_id).manifest
    assert {a.name for a in manifest.actions} == wanted[plugin_id]
    assert {a.name for a in manifest.actions if a.changes} == {n for n in wanted[plugin_id] if n.startswith("add") or n.startswith("move")}


# ── the rules of each plugin, run with node ─────────────────────────────────────────────────────────────────────

needs_node = pytest.mark.skipif(NODE is None, reason="node is needed to run a plugin's rules")

PRELUDE = """
const path = require('path')
const logic = require(process.env.LOGIC)
// The data door's own limit: a value of at most 1 MB, kept as compact JSON, handed back as a copy.
function memory(start) {
  const kept = new Map(start ? Object.entries(start).map(([k, v]) => [k, JSON.stringify(v)]) : [])
  return {
    kept,
    get: async (key) => (kept.has(key) ? JSON.parse(kept.get(key)) : null),
    set: async (key, value) => {
      const text = JSON.stringify(value)
      if (Buffer.byteLength(text) > 1024 * 1024) throw new Error('too big for the door')
      kept.set(key, text)
    }
  }
}
const out = (value) => console.log(JSON.stringify(value))
const refused = async (work) => { try { await work(); return null } catch (e) { return String(e.message) } }
"""


def run_node(plugin: str, body: str, tmp_path: Path):
    script = tmp_path / "run.js"
    script.write_text(PRELUDE + "\n(async () => {\n" + textwrap.dedent(body) + "\n})().catch((e) => { console.error(e); process.exit(1) })\n", newline="\n", encoding="utf-8")
    env = {"LOGIC": str(FIRST_SET_DIR / plugin / "logic.js"), "PATH": str(Path(NODE).parent)}
    done = subprocess.run([NODE, str(script)], capture_output=True, text=True, env=env, cwd=tmp_path, timeout=60, check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


@needs_node
def test_board_starts_with_three_columns_and_an_agent_adds_lists_and_moves_a_card(tmp_path):
    got = run_node(
        "board",
        """
        const b = logic.create(memory())
        const start = (await b.state()).columns.map((c) => c.name)
        await b.add({ title: 'Write post', note: 'short' })
        await b.add({ title: 'Ship it', column: 'doing' })
        await b.move({ title: 'write POST', column: 'Done' })
        out({ start, all: await b.list({}), done: await b.list({ column: 'Done' }) })
        """,
        tmp_path,
    )
    assert got["start"] == ["To do", "Doing", "Done"]
    assert got["all"] == {"cards": ["Done: Write post (short)", "Doing: Ship it"], "count": 2}
    assert got["done"]["count"] == 1


@needs_node
def test_board_refuses_what_it_cannot_do_in_words_and_changes_nothing(tmp_path):
    got = run_node(
        "board",
        """
        const store = memory()
        const b = logic.create(store)
        await b.add({ title: 'Same' }); await b.add({ title: 'Same' })
        const before = store.kept.get('board')
        out({
          noColumn: await refused(() => b.add({ title: 'X', column: 'Nowhere' })),
          noTitle: await refused(() => b.add({ title: '   ' })),
          noCard: await refused(() => b.move({ title: 'Missing', column: 'Done' })),
          twins: await refused(() => b.move({ title: 'Same', column: 'Done' })),
          unchanged: before === store.kept.get('board')
        })
        """,
        tmp_path,
    )
    assert "Nowhere" in got["noColumn"] and "To do, Doing, Done" in got["noColumn"]
    assert got["noTitle"] and got["noCard"] and "more than one" in got["twins"].lower()
    assert got["unchanged"] is True


@needs_node
def test_board_rebuilds_damaged_data_and_never_trusts_its_shape(tmp_path):
    got = run_node(
        "board",
        """
        const hurt = { next: 'x', columns: [{ id: 1, name: 'A' }, { id: 1, name: 'dup' }, { id: 'z', name: 'bad' }, null],
                       cards: [{ id: 5, title: 'ok', column: 1 }, { id: 6, title: 'lost', column: 99 }, { id: 7, title: '', column: 1 }, 'junk'] }
        const b = logic.create(memory({ board: hurt }))
        const s = await b.state()
        await b.add({ title: 'new' })
        out({ columns: s.columns, cards: s.cards.map((c) => c.title), ids: (await b.state()).cards.map((c) => c.id), junk: logic.rebuild(7).columns.length })
        """,
        tmp_path,
    )
    assert got["columns"] == [{"id": 1, "name": "A"}]
    assert got["cards"] == ["ok"] and got["ids"] == [5, 6] and got["junk"] == 3


@needs_node
def test_board_presses_never_cross_an_agents_action(tmp_path):
    got = run_node(
        "board",
        """
        const b = logic.create(memory())
        await Promise.all(Array.from({ length: 40 }, (_, i) => (i % 2 ? b.add({ title: 'a' + i }) : b.addCardTo(1, 'p' + i))))
        const s = await b.state()
        out({ n: s.cards.length, ids: new Set(s.cards.map((c) => c.id)).size })
        """,
        tmp_path,
    )
    assert got == {"n": 40, "ids": 40}


@needs_node
def test_board_keeps_a_column_with_cards_and_moves_a_card_to_a_place(tmp_path):
    got = run_node(
        "board",
        """
        const b = logic.create(memory())
        await b.add({ title: 'one' }); await b.add({ title: 'two' }); await b.add({ title: 'three', column: 'Done' })
        let s = await b.state()
        const [one, two, three] = s.cards
        await b.removeColumn(1)                 // To do still holds cards: stays
        await b.moveById(three.id, 1, one.id)   // dropped before 'one'
        s = await b.state()
        await b.removeColumn(3)                 // Done is empty now: goes
        const cols = (await b.state()).columns.map((c) => c.name)
        out({ order: s.cards.map((c) => c.title), kept: s.columns.length, cols })
        """,
        tmp_path,
    )
    assert got["order"] == ["three", "one", "two"] and got["kept"] == 3 and got["cols"] == ["To do", "Doing"]


@needs_node
def test_board_holds_at_most_eight_columns_and_five_hundred_cards(tmp_path):
    got = run_node(
        "board",
        """
        const b = logic.create(memory())
        for (let i = 0; i < 12; i++) await b.addColumn('c' + i)
        for (let i = 0; i < 500; i++) await b.addCardTo(1, 't' + i)
        out({ columns: (await b.state()).columns.length, full: await refused(() => b.add({ title: 'one more' })), cards: (await b.state()).cards.length })
        """,
        tmp_path,
    )
    assert got["columns"] == 8 and got["cards"] == 500 and "500" in got["full"]


@needs_node
def test_data_table_adds_and_lists_rows_and_pads_a_short_row(tmp_path):
    got = run_node(
        "data-table",
        """
        const t = logic.create(memory())
        await t.add({ cells: ['Ana', 'likes "tea", too'] })
        await t.add({ cells: ['Bo'] })
        out({ list: await t.list({}), from1: await t.list({ from: 1 }),
              tooMany: await refused(() => t.add({ cells: ['a', 'b', 'c'] })), notList: await refused(() => t.add({ cells: 'a' })) })
        """,
        tmp_path,
    )
    assert got["list"] == {"columns": ["Name", "Notes"], "rows": ['["Ana","likes \\"tea\\", too"]', '["Bo",""]'], "count": 2}
    assert got["from1"]["rows"] == ['["Bo",""]'] and got["from1"]["count"] == 2
    assert "2 columns" in got["tooMany"] and got["notList"]


@needs_node
def test_data_table_reads_and_writes_csv_with_quotes_and_line_breaks(tmp_path):
    got = run_node(
        "data-table",
        """
        const text = '\\uFEFFa,b\\r\\n"x, y","say ""hi""\\nnow"\\r\\n,\\n'
        const t = logic.create(memory())
        await t.importCsv(text)
        const s = await t.state()
        out({ s, back: await t.csv(), unclosed: await refused(() => t.importCsv('a,"b\\n')), empty: await refused(() => t.importCsv('')) })
        """,
        tmp_path,
    )
    assert got["s"] == {"columns": ["a", "b"], "rows": [["x, y", 'say "hi"\nnow'], ["", ""]]}
    assert got["back"] == 'a,b\r\n"x, y","say ""hi""\nnow"\r\n,\r\n'
    assert "quote" in got["unclosed"] and got["empty"]


@needs_node
def test_data_table_saves_a_cell_a_spreadsheet_would_run_as_text(tmp_path):
    got = run_node(
        "data-table",
        """
        out(['=SUM(A1)', '+1+1', '-cmd', '@x', '\\tTab', '-5', '3.5', 'plain', ''].map(logic.safeCell))
        """,
        tmp_path,
    )
    assert got == ["'=SUM(A1)", "'+1+1", "'-cmd", "'@x", "'\tTab", "-5", "3.5", "plain", ""]


@needs_node
def test_data_table_refuses_a_file_that_is_too_big_and_changes_nothing(tmp_path):
    got = run_node(
        "data-table",
        """
        const t = logic.create(memory())
        await t.add({ cells: ['keep', 'me'] })
        const wide = Array.from({ length: 21 }, (_, i) => 'c' + i).join(',') + '\\n'
        const tall = 'a\\n' + 'x\\n'.repeat(2001)
        const heavy = 'a,b\\n' + (('x'.repeat(490) + ',' + 'y'.repeat(490) + '\\n').repeat(1000))
        const results = [await refused(() => t.importCsv(wide)), await refused(() => t.importCsv(tall)), await refused(() => t.importCsv(heavy))]
        out({ results, rows: (await t.state()).rows })
        """,
        tmp_path,
    )
    assert all(got["results"]) and got["rows"] == [["keep", "me"]]


@needs_node
def test_data_table_never_writes_more_than_the_door_keeps(tmp_path):
    got = run_node(
        "data-table",
        """
        const t = logic.create(memory())
        let full = null
        for (let i = 0; i < 2000 && !full; i++) full = await refused(() => t.add({ cells: ['x'.repeat(500), 'y'.repeat(500)] }))
        out({ full, rows: (await t.state()).rows.length })
        """,
        tmp_path,
    )
    assert "full" in got["full"] and 0 < got["rows"] < 2000


@needs_node
def test_data_table_edits_in_place_and_keeps_every_row_as_wide_as_the_columns(tmp_path):
    got = run_node(
        "data-table",
        """
        const t = logic.create(memory())
        await t.add({ cells: ['a', 'b'] })
        await t.addColumn('Third'); await t.setCell(0, 2, 'c'); await t.renameColumn(0, '  Who  ')
        const mid = await t.state()
        await t.removeColumn(1); await t.removeColumn(0); const last = await t.removeColumn(0)
        const s = await t.state()
        const damaged = logic.rebuild({ columns: ['A', 7, ''], rows: [['1'], 'junk', ['1', '2', '3', '4']] })
        out({ mid, s, damaged, noName: await refused(() => t.addColumn('   ')) })
        """,
        tmp_path,
    )
    assert got["mid"] == {"columns": ["Who", "Notes", "Third"], "rows": [["a", "b", "c"]]}
    assert got["s"] == {"columns": ["Third"], "rows": [["c"]]}
    assert got["damaged"] == {"columns": ["A", "7", "Column 3"], "rows": [["1", "", ""], ["1", "2", "3"]]}
    assert got["noName"]


@needs_node
def test_timeline_adds_lists_in_order_and_cuts_a_span(tmp_path):
    got = run_node(
        "timeline",
        """
        const t = logic.create(memory())
        await t.add({ date: '2026-12-01', title: 'Launch', note: 'big' })
        await t.add({ date: '2026-11-24', title: 'Plan' })
        await t.add({ date: '2026-11-24', title: 'Plan too' })
        out({ all: await t.list({}), span: await t.list({ from: '2026-11-25' }), upto: await t.list({ to: '2026-11-24' }) })
        """,
        tmp_path,
    )
    assert got["all"] == {"events": ["2026-11-24: Plan", "2026-11-24: Plan too", "2026-12-01: Launch (big)"], "count": 3}
    assert got["span"]["events"] == ["2026-12-01: Launch (big)"] and got["upto"]["count"] == 2


@needs_node
def test_timeline_refuses_a_day_that_is_not_one(tmp_path):
    got = run_node(
        "timeline",
        """
        const t = logic.create(memory())
        const bad = ['2026-02-30', '2026-13-01', '2026-00-10', '26-1-1', 'tomorrow', '2026-11-24T10:00', '', null, 20261124, '0000-01-01']
        const results = []
        for (const date of bad) results.push(await refused(() => t.add({ date, title: 'x' })))
        out({ results, leap: logic.isDate('2028-02-29'), notLeap: logic.isDate('2027-02-29'), count: (await t.state()).events.length,
              badSpan: await refused(() => t.list({ from: 'soon' })), noTitle: await refused(() => t.add({ date: '2026-11-24', title: ' ' })) })
        """,
        tmp_path,
    )
    assert all(got["results"]) and got["leap"] is True and got["notLeap"] is False and got["count"] == 0
    assert got["badSpan"] and got["noTitle"]


@needs_node
def test_timeline_edits_and_removes_and_rebuilds_damaged_data(tmp_path):
    got = run_node(
        "timeline",
        """
        const hurt = { next: 2, events: [{ id: 1, date: '2026-02-30', title: 'bad day' }, { id: 2, date: '2026-03-01', title: 'ok', note: 'n' }, { id: 2, date: '2026-03-02', title: 'dup' }, 'junk', { id: 3, date: '2026-03-03', title: '' }] }
        const t = logic.create(memory({ timeline: hurt }))
        const first = (await t.state()).events
        await t.update(2, { date: '2026-01-05', title: 'moved', note: '' })
        const edited = (await t.state()).events
        const badEdit = await refused(() => t.update(2, { date: 'no', title: 'x', note: '' }))
        await t.remove(2)
        out({ first, edited, badEdit, left: (await t.state()).events.length })
        """,
        tmp_path,
    )
    assert [e["title"] for e in got["first"]] == ["ok"]
    assert got["edited"] == [{"id": 2, "date": "2026-01-05", "title": "moved", "note": ""}]
    assert got["badEdit"] and got["left"] == 0


@needs_node
def test_timeline_holds_at_most_five_hundred_events(tmp_path):
    got = run_node(
        "timeline",
        """
        const t = logic.create(memory())
        for (let i = 0; i < 500; i++) await t.add({ date: '2026-11-24', title: 'e' + i })
        out({ full: await refused(() => t.add({ date: '2026-11-24', title: 'more' })), n: (await t.state()).events.length })
        """,
        tmp_path,
    )
    assert got["n"] == 500 and "500" in got["full"]
