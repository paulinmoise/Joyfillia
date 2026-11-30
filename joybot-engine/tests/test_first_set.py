"""The first set of Joyfillia's own plugins (stage 6, phase 9): each is a folder of `first_set/<id>/` that the shelf
accepts, that reaches nothing outside its box, that installs once at the first start, and whose rules (its rules
file, no page in it) are tried here with node.

A plugin of the set is one line in PLUGINS: its id, its actions (the plan's table), the actions that change its data,
its `reach.files`, and its rules file (or None when its page holds all it does). Add lines; never reorder.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import subprocess
import textwrap
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore

FIRST_SET_DIR = ADDON_DIR / "first_set"

PLUGINS = [
    # id, actions, the actions that change its data, reach.files, its rules file
    # 169: Board, Data table, Timeline
    ("board", ("list_cards", "add_card", "move_card"), ("add_card", "move_card"), (), "logic.js"),
    ("data-table", ("list_rows", "add_row"), ("add_row",), ("pick", "save"), "logic.js"),
    ("timeline", ("list_events", "add_event"), ("add_event",), (), "logic.js"),
    # 170: Notepad, Timer, Colours
    ("notepad", ("list_notes", "read_note", "add_note"), ("add_note",), (), "notes.js"),
    ("timer", ("start_timer",), ("start_timer",), (), "clock.js"),
    ("colours", ("make_palette",), ("make_palette",), (), "palette.js"),
    # 171: Icons, QR codes, Pictures
    ("icons", ("find_icons",), (), (), None),
    ("qr-codes", ("make_qr",), (), (), None),
    ("pictures", (), (), ("pick", "save"), None),
]

IDS = [plugin for plugin, *_ in PLUGINS]
RULES = {plugin: rules for plugin, *_, rules in PLUGINS if rules}

# What a plugin of the set may not hold at all, whatever it says: a way out of its box, markup made of what was
# typed, text run as code, storage beside the door's.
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
    r"@import",
]
SVG_NAMESPACE = "http://www.w3.org/2000/svg"  # a name, not an address: a drawing made in the page says it

NODE = shutil.which("node")


def folder_of(plugin: str) -> Path:
    return FIRST_SET_DIR / plugin


def files_of(plugin: str) -> list[Path]:
    return sorted(p for p in folder_of(plugin).rglob("*") if p.is_file())


def manifest_of(plugin: str):
    return shelf_part.check_folder(folder_of(plugin)).manifest


def test_the_list_holds_the_whole_first_set_and_nothing_else():
    assert sorted(IDS) == sorted(shelf_part.FIRST_SET)
    assert sorted(IDS) == sorted(p.name for p in FIRST_SET_DIR.iterdir() if p.is_dir())


@pytest.mark.parametrize(("plugin", "actions", "changing", "files", "rules"), PLUGINS, ids=IDS)
def test_its_manifest_passes_the_shelfs_check(plugin, actions, changing, files, rules):
    manifest = manifest_of(plugin)
    assert manifest.id == plugin and plugin in shelf_part.FIRST_SET
    assert manifest.kind == "simple"
    assert tuple(a.name for a in manifest.actions) == actions
    assert tuple(a.name for a in manifest.actions if a.changes) == changing
    assert manifest.files == files


@pytest.mark.parametrize("plugin", IDS)
def test_it_reaches_nothing_outside_its_box(plugin):
    manifest = manifest_of(plugin)
    assert manifest.network == ()
    assert manifest.account is None
    assert manifest.checkout is None
    assert shelf_part.reaches_nothing(manifest)
    assert shelf_part.starting_choice(manifest) == "allowed"


@pytest.mark.parametrize(("plugin", "actions", "changing", "files", "rules"), PLUGINS, ids=IDS)
def test_its_page_answers_each_of_its_actions(plugin, actions, changing, files, rules):
    script = "".join(p.read_text(encoding="utf-8") for p in files_of(plugin) if p.suffix == ".js")
    for action in actions:
        assert re.search(rf"actions\.on\(\s*['\"]{action}['\"]", script), action


@pytest.mark.parametrize("plugin", IDS)
def test_its_page_loads_only_its_own_files_and_the_kit(plugin):
    folder = folder_of(plugin)
    page = (folder / "index.html").read_text(encoding="utf-8")
    assert '<script src="/kit/joyfillia.js"></script>' in page
    for page in folder.glob("*.html"):
        for source in re.findall(r'(?:src|href)="([^"]*)"', page.read_text(encoding="utf-8")):
            assert not re.match(r"^(?:[a-z]+:)?//|^[a-z]+:", source), source
            assert source == "/kit/joyfillia.js" or (folder / source).is_file(), source
    assert not (folder / "kit").exists()  # that path is Joyfillia's


@pytest.mark.parametrize("plugin", IDS)
def test_its_files_hold_nothing_that_reaches_out_or_runs_text(plugin):
    for path in files_of(plugin):
        if path.suffix in {".js", ".html", ".css"}:
            text = path.read_text(encoding="utf-8").replace(SVG_NAMESPACE, "")
            for rule in FORBIDDEN:
                assert not re.search(rule, text), f"{path.name} matches {rule}"
            assert path.suffix != ".css" or not re.search(r"url\(", text), path.name


@pytest.mark.parametrize("plugin", IDS)
def test_its_files_are_written_with_plain_line_ends(plugin):
    for path in files_of(plugin):
        assert b"\r" not in path.read_bytes(), path.name


@pytest.mark.parametrize(("plugin", "actions", "changing", "files", "rules"), PLUGINS, ids=IDS)
def test_it_installs_once_through_the_shelfs_first_start_install_and_every_action_starts_allowed(
    root, plugin, actions, changing, files, rules
):
    store = BrainStore(root / "joybot")
    try:
        shelf = shelf_part.Shelf(store, root / "joybot")
        assert plugin in shelf.install_first_set(FIRST_SET_DIR)
        installed = shelf.get(plugin)
        assert installed.came_from == "first_set" and installed.maker == "Joyfillia"
        assert installed.manifest.id == plugin
        assert shelf.choices(plugin) == {name: "allowed" for name in actions}
        assert plugin not in shelf.install_first_set(FIRST_SET_DIR)
    finally:
        store.close()


@pytest.mark.parametrize(("plugin", "actions", "changing", "files", "rules"), PLUGINS, ids=IDS)
def test_it_reaches_a_file_only_through_joyfillias_own_file_window(plugin, actions, changing, files, rules):
    """Brief 172: a file comes only from the kit's `files.pick` and goes only through `files.save`, each the Owner's
    own press in Joyfillia's window; no page has a file input of its own. Icons and QR codes copy a drawing only."""
    script = "".join(p.read_text(encoding="utf-8") for p in files_of(plugin) if p.suffix == ".js")
    pages = "".join(p.read_text(encoding="utf-8") for p in files_of(plugin) if p.suffix == ".html")
    assert not re.search(r"type\s*=\s*['\"]?file", pages, re.IGNORECASE)
    assert not re.search(r"\bFileReader\b[^\n]*\.files\b|\.files\[", script)
    assert set(re.findall(r"\bfiles\.(pick|save)\(", script)) == set(files)
    if plugin in {"icons", "qr-codes"}:
        assert "Copy as drawing" in pages


@pytest.mark.parametrize("plugin", IDS)
def test_its_style_wears_the_kits_look_and_copies_no_token_of_its_own(plugin):
    """Brief 172: the kit sets the app's tokens on the page as `--joy-*`; a style declares none of its own."""
    style = (folder_of(plugin) / "style.css").read_text(encoding="utf-8")
    assert ":root" not in style
    assert not re.search(r"(?:^|[{;\s])--[a-z][a-z0-9-]*\s*:", style), "a token block copied into the plugin"
    for colour in ("#17141f", "#5e587a", "#e6e1d8", "#eae4da", "#ffc400", "#3d8bff", "#8a1e44"):
        assert colour not in style.lower(), colour
    assert "var(--joy-ink)" in style and "var(--joy-font-sans)" in style


# ── the rules of each plugin, run with node ─────────────────────────────────────────────────────────────────────

needs_node = pytest.mark.skipif(NODE is None, reason="node is needed to run a plugin's rules")

PRELUDE = """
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
    """Run `body` with `logic` as the plugin's rules file (from PLUGINS); the last line it prints, as JSON."""
    script = tmp_path / "run.js"
    script.write_text(
        PRELUDE + "\n(async () => {\n" + textwrap.dedent(body) + "\n})().catch((e) => { console.error(e); process.exit(1) })\n",
        newline="\n",
        encoding="utf-8",
    )
    env = {"LOGIC": str(folder_of(plugin) / RULES[plugin]), "PATH": str(Path(NODE).parent)}
    done = subprocess.run([NODE, str(script)], capture_output=True, env=env, cwd=tmp_path, timeout=60, check=False)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")[-2000:]
    return json.loads(done.stdout.decode("utf-8").strip().splitlines()[-1])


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


@needs_node
def test_notepad_finds_a_note_by_its_title(tmp_path):
    got = run_node(
        "notepad",
        """
        const notes = [{ id: 'a', title: 'Shopping' }, { id: 'b', title: 'Ideas for May' }]
        out([logic.findNote(notes, 'ideas for may'), logic.findNote(notes, 'shop'), logic.findNote(notes, 'zzz')])
        """,
        tmp_path,
    )
    assert got == [{"id": "b", "title": "Ideas for May"}, {"id": "a", "title": "Shopping"}, None]


@needs_node
def test_notepad_cuts_titles_and_bodies(tmp_path):
    got = run_node(
        "notepad",
        """
        out([logic.cleanTitle('  ' + 'x'.repeat(200)).length, logic.cleanTitle('   '), logic.cleanBody('y'.repeat(200000)).length])
        """,
        tmp_path,
    )
    assert got == [80, "Untitled", 100000]


@needs_node
def test_timer_formats_and_bounds(tmp_path):
    got = run_node(
        "timer",
        """
        out([logic.clock(0), logic.clock(65000), logic.clock(3661000), logic.watch(1234), logic.seconds(90), logic.seconds(0),
             logic.seconds(86401), logic.seconds('x'), logic.seconds(1.4)])
        """,
        tmp_path,
    )
    assert got == ["0:00", "1:05", "1:01:01", "0:01.2", 90, None, None, None, 1]


@needs_node
def test_timer_left_never_goes_below_zero(tmp_path):
    got = run_node("timer", "out([logic.left(1000, 400), logic.left(1000, 2000)])", tmp_path)
    assert got == [600, 0]


@needs_node
def test_colours_reads_codes_and_refuses_the_rest(tmp_path):
    got = run_node(
        "colours",
        """
        out(['#3366cc', '3366CC', '#36c', '#12', 'red', '#gggggg', '', '#3366cc00', null].map(logic.readColour))
        """,
        tmp_path,
    )
    assert got == ["#3366cc", "#3366cc", "#3366cc", None, None, None, None, None, None]


@needs_node
def test_colours_contrast_is_the_standard_ratio(tmp_path):
    got = run_node(
        "colours",
        "out([logic.contrast('#ffffff', '#000000'), logic.contrast('#ffffff', '#ffffff'), logic.contrast('#767676', '#ffffff')])",
        tmp_path,
    )
    assert got == [21, 1, 4.54]


@needs_node
def test_colours_palette_has_nine_steps_and_notes(tmp_path):
    got = run_node(
        "colours",
        """
        const s = logic.palette('#3366cc')
        out({ n: s.length, ok: s.every((x) => /^#[0-9a-f]{6}$/.test(x.code)),
              notes: s.every((x) => typeof x.note === 'string' && x.note.length > 0), base: s.some((x) => x.code === '#3366cc') })
        """,
        tmp_path,
    )
    assert got["n"] == 9 and got["ok"] and got["notes"] and got["base"]


# ── installed at the add-on's start (brief 172) ─────────────────────────────────────────────────────────────────


class _Ctx:
    """What Hermes hands the add-on's `register`; every registration is kept and nothing else is done."""

    def __init__(self):
        self.registered: list[str] = []

    def __getattr__(self, name):
        if not name.startswith("register"):
            raise AttributeError(name)
        return lambda *args, **kwargs: self.registered.append(name)


@pytest.fixture
def starting(monkeypatch, root):
    """The add-on as it starts in a fresh process, its data folder `root/joybot`."""
    from conftest import load_addon

    addon = load_addon()
    home = root / "joybot"
    monkeypatch.setattr(addon, "_addon_home", lambda: home)
    monkeypatch.setattr(shelf_part, "_STARTED", set())
    return addon, home


def installed_ids(home: Path) -> set[str]:
    store = BrainStore(home)
    try:
        return {installed.manifest.id for installed in shelf_part.Shelf(store, home).listed()}
    finally:
        store.close()


def test_the_add_on_installs_the_first_set_when_it_starts(starting):
    addon, home = starting
    ctx = _Ctx()
    addon.register(ctx)
    assert installed_ids(home) == set(shelf_part.FIRST_SET)
    assert "register_memory_provider" in ctx.registered


def test_the_add_on_s_start_makes_every_agent_s_own_folder(starting, monkeypatch):
    # Brief 275, slice 3, step 3: `register` itself does it, so a chat finds its folder from the first start.
    from conftest import part

    folders = part("agent_folders")
    monkeypatch.setattr(folders, "label_low", lambda folder, data_folder: True)
    addon, _home = starting
    addon.register(_Ctx())
    assert (folders.home() / "Joyfillia" / "Agents" / "default").is_dir()


def test_it_installs_the_first_set_once_in_a_process(starting, monkeypatch):
    addon, _home = starting
    calls = []
    real = shelf_part.Shelf.install_first_set
    monkeypatch.setattr(shelf_part.Shelf, "install_first_set", lambda self, folder: calls.append(folder) or real(self, folder))
    addon.register(_Ctx())
    addon.register(_Ctx())
    assert len(calls) == 1


def test_a_plugin_the_owner_removed_is_never_installed_again_at_a_start(starting, monkeypatch):
    addon, home = starting
    addon.register(_Ctx())
    store = BrainStore(home)
    try:
        shelf_part.Shelf(store, home).remove("board")
    finally:
        store.close()
    monkeypatch.setattr(shelf_part, "_STARTED", set())  # the app is started again
    addon.register(_Ctx())
    assert installed_ids(home) == set(shelf_part.FIRST_SET) - {"board"}


def test_one_plugin_that_fails_stops_neither_the_others_nor_the_add_on(starting, monkeypatch):
    addon, home = starting
    real = shelf_part.Shelf.install

    def install(self, folder, **kwargs):
        if Path(folder).name == "colours":
            raise RuntimeError("broken")
        return real(self, folder, **kwargs)

    monkeypatch.setattr(shelf_part.Shelf, "install", install)
    ctx = _Ctx()
    addon.register(ctx)
    assert installed_ids(home) == set(shelf_part.FIRST_SET) - {"colours"}
    assert "register_memory_provider" in ctx.registered
    assert "plugin_first_set" in (home / part("store").PROBLEMS_FILE).read_text(encoding="utf-8")


def test_a_first_set_that_cannot_be_installed_at_all_does_not_stop_the_add_on(starting, monkeypatch):
    addon, home = starting

    def broken(*args, **kwargs):
        raise sqlite3.OperationalError("the store will not open")

    monkeypatch.setattr(shelf_part, "BrainStore", broken)
    ctx = _Ctx()
    addon.register(ctx)
    assert "register_memory_provider" in ctx.registered
    assert "plugin_first_set" in (home / part("store").PROBLEMS_FILE).read_text(encoding="utf-8")


def test_two_starts_at_once_write_no_false_problem(starting, monkeypatch):
    """Review 176: the second start finds the first one's install in the middle of its own and says nothing."""
    addon, home = starting
    real = shelf_part.Shelf.install

    def install(self, folder, **kwargs):
        if Path(folder).name == "board":
            real(self, folder, **kwargs)  # the other start, a moment before this one
            raise shelf_part.Refused("board is installed already.")
        return real(self, folder, **kwargs)

    monkeypatch.setattr(shelf_part.Shelf, "install", install)
    addon.register(_Ctx())
    assert installed_ids(home) == set(shelf_part.FIRST_SET)
    problems = home / part("store").PROBLEMS_FILE
    assert not problems.exists() or "plugin_first_set" not in problems.read_text(encoding="utf-8")
