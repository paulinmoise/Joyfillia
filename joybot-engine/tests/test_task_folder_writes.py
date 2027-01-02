"""The whole way of a Mission's file (brief 406): a Plan is handed over, the Agent of a Task writes its report in the
folder it starts in, names it, and the next Task and the reviewer read it. And what that folder opens to nobody.

The real board of the engine in a throwaway data folder, moved along by the engine's own functions, and the guard as
the engine asks it: through the hooks `register` gives (`test_guard_hooks.py`). A line is judged and never run, but for
the last test, where a program at Low really writes (Windows).
"""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import part
from test_guard_hooks import engine, q, world  # fixtures: the guard as the engine loads it, and a person's computer
from test_low import PYTHON, _label, _low, plain_tmp, windows_only
from test_plan_board_task import TASK, _junction, its_books, put_card, record_folder, server, turn  # a Task on the plan

board = part("board")
low = part("low")
plan = part("plan")
task_folders = part("task_folders")
MissionBooks = part("mission_books").MissionBooks

PLAN = {
    "finish_line": "A report on the market with sources.",
    "tasks": [
        {"title": "Market and competitor report", "what": "Write it.", "agent": "frank", "finish_line": "A report."},
        {"title": "Prices", "what": "Compare them.", "agent": "hana", "finish_line": "A table.", "after": [1]},
    ],
    "reviewer": "ivan",
}
REPORT = "report/market-report.md"


# ── an Agent on a key ─────────────────────────────────────────────────────────


@pytest.fixture
def mission(world, engine, monkeypatch) -> SimpleNamespace:
    """Mission 1 of the Bakery, handed over to the real board by gina, its Boss. `start` does what the engine does when
    it starts a Task, `finish` what it does when the Task's Agent says it is done."""
    from hermes_cli import kanban_db, kanban_db_workspace
    from hermes_cli.kanban_db_connect import connect_closing

    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_ATTACHMENTS_ROOT", "HERMES_KANBAN_WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(world.root))
    monkeypatch.setenv("HERMES_KANBAN_BOARD", "joyfillia")
    for agent in ("frank", "gina", "hana", "ivan"):
        (world.root / "profiles" / agent / "config.yaml").write_text("")
    with world.books() as books:
        kept = MissionBooks(books.store)
        one = kept.open("Look at the market", world.workspace.id, "gina", "")
        answer = kept.hand_over(one.id, PLAN, agent="gina", session="lead-1", board=board)
        assert answer.ok, answer.words
        ids = [task.board_id for task in kept.tasks(one.id)]

    def start(number: int) -> Path:
        with connect_closing(board="joyfillia") as conn:
            card = kanban_db.claim_task(conn, ids[number])
            assert card is not None, "the Task was not ready to start"
            engine.run("kanban_task_claimed", task_id=ids[number], board="joyfillia", assignee=card.assignee, run_id=1)
            folder = kanban_db_workspace.resolve_workspace(card, board="joyfillia")
        world.agent(card.assignee)
        world.in_task(ids[number])
        world.stand(folder)
        monkeypatch.setenv("HERMES_KANBAN_WORKSPACE", str(folder))
        return Path(folder)

    def finish(number: int, files: list[str]) -> None:
        with connect_closing(board="joyfillia") as conn:
            run = kanban_db.get_task(conn, ids[number]).current_run_id
            assert kanban_db.complete_task(conn, ids[number], summary="Done.", metadata={"artifacts": files}, expected_run_id=run)

    def told(number: int) -> str:
        with connect_closing(board="joyfillia") as conn:
            return kanban_db.build_worker_context(conn, ids[number])

    return SimpleNamespace(ids=ids, start=start, finish=finish, told=told)


@pytest.mark.parametrize("name", ["by its whole path", "by a short name"])
def test_the_report_of_a_task_is_written_named_and_read_by_the_next_task_and_the_reviewer(mission, engine, name):
    folder = mission.start(0)
    report = folder / REPORT

    for path in (REPORT, str(report)):
        assert engine.tool("write_file", {"path": path, "content": "# The market\n"}).kind == "go", path
    for command in (f"mkdir -p report && printf 'x' > {REPORT}", f"printf 'x' > {q(report.as_posix())}",
                    f"cd $HERMES_KANBAN_WORKSPACE && printf 'x' > {REPORT}",
                    "printf 'x' > $HERMES_KANBAN_WORKSPACE/report.md", "cd $HERMES_KANBAN_WORKSPACE", f"cat {REPORT}", "ls"):
        assert engine.tool("terminal", {"command": command}).kind == "go", command
    report.parent.mkdir()
    report.write_text("# The market\n", encoding="utf-8")
    named = str(report) if name == "by its whole path" else REPORT
    assert engine.tool("kanban_complete", {"summary": "Done.", "artifacts": [named]}).kind == "go"
    mission.finish(0, [named])

    for later, files in ((1, []), (2, None)):
        mission.start(later)
        told = mission.told(later).replace("\\\\", "\\")
        assert named in told and f"Task 1's files are in {folder}." in told.splitlines()
        assert engine.tool("read_file", {"path": str(report)}).kind == "go"
        assert engine.tool("terminal", {"command": f"cat {q(report.as_posix())}"}).kind == "go"
        if files is not None:
            mission.finish(later, files)

    kept = board.states(mission.ids)[mission.ids[0]].files
    assert [Path(one).read_text(encoding="utf-8") for one in kept] == ["# The market\n"], "and the Mission page offers it"


def test_a_tasks_folder_opens_no_way_back_into_joyfillias_own_files(mission, world, engine):
    folder = mission.start(0)
    store = world.store_folder / "brain.db"
    keys = world.root / "profiles" / "hana" / ".env"
    _junction(folder / "led", world.store_folder)
    climbs = [os.path.relpath(store, folder), os.path.relpath(keys, folder), str(store), str(folder / "led" / "brain.db"),
              "led/brain.db"]

    for path in climbs:
        line = path.replace("\\", "/")
        assert engine.tool("write_file", {"path": path, "content": "x"}).kind == "refuse", path
        assert engine.tool("terminal", {"command": f"printf 'x' > {q(line)}"}).kind == "refuse", path


def test_a_folder_deleted_before_its_task_starts_is_there_again_and_can_be_written(mission, engine):
    with_folder = mission.start(0)
    mission.finish(0, [])
    gone = with_folder.parent / "2-Prices"
    gone.rmdir()

    folder = mission.start(1)

    assert folder == gone and folder.is_dir()
    assert engine.tool("write_file", {"path": "prices.md", "content": "x"}).kind == "go"


def test_a_card_made_by_hand_naming_a_place_among_the_missions_gets_no_file_of_it_kept(mission):
    """A Task made with `kanban_create` may name any folder: `Missions` whole, or a Mission's own folder."""
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    folder = mission.start(0)
    (folder / "report.md").write_text("theirs", encoding="utf-8")
    with connect_closing(board="joyfillia") as conn:
        for named in (low.missions_place(), folder.parent, folder.parent.parent.parent):
            one = kanban_db.create_task(conn, title="By hand", assignee="hana", workspace_kind="dir",
                                        workspace_path=str(named), board="joyfillia")
            run = kanban_db.claim_task(conn, one).current_run_id
            assert kanban_db.complete_task(conn, one, summary="Done.", expected_run_id=run,
                                           metadata={"artifacts": [str(folder / "report.md")]})
            assert board.states([one])[one].files == (), named


# ── an Agent on the plan: the wall of brief 025, at the new place ─────────────


@pytest.fixture
def mine(turn, monkeypatch) -> Path:
    """The folder made for keza's Task `t_mine`, recorded, with its card."""
    folder = Path(task_folders.make(1, ["Report", "Prices"], data_folder=turn._folder().parent)[0])
    record_folder(turn._folder(), "t_mine", folder)
    put_card(monkeypatch, "t_mine", kind="dir", path=str(folder))
    monkeypatch.setenv(TASK, "t_mine")
    return folder


def _starts(turn, books, monkeypatch, task: str) -> str | None:
    monkeypatch.setenv(TASK, task)
    return turn._plan_run("keza", task, {}, books)


def test_a_task_on_the_plan_starts_in_the_folder_made_for_it(turn, its_books, monkeypatch, mine):
    assert _starts(turn, its_books, monkeypatch, "t_mine") is None


@pytest.mark.parametrize("where", ["another Task's folder", "the Mission's folder", "Missions itself", "Joyfillia itself",
                                   "deeper inside", "an Agent's own folder", "through another folder and back"])
def test_a_card_made_by_hand_naming_a_folder_there_does_not_start(turn, its_books, monkeypatch, mine, where):
    place = low.missions_place().resolve()
    folder = {
        "another Task's folder": mine, "the Mission's folder": mine.parent, "Missions itself": place,
        "Joyfillia itself": place.parent, "deeper inside": mine / "inner",
        "an Agent's own folder": place.parent / "Agents" / "frank",
        "through another folder and back": mine.parent / "2-Prices" / ".." / mine.name,
    }[where]
    folder.mkdir(parents=True, exist_ok=True)
    put_card(monkeypatch, "t_by_hand", kind="dir", path=str(folder))

    assert _starts(turn, its_books, monkeypatch, "t_by_hand") == plan.NOT_OWN_FOLDER


@pytest.mark.parametrize("where", ["the Mission's folder", "deeper inside", "anywhere"])
def test_a_record_alone_opens_no_folder_that_is_not_a_tasks_folder(turn, its_books, monkeypatch, mine, tmp_path, where):
    """Record and card agree, and the place is still asked."""
    folder = {"the Mission's folder": mine.parent, "deeper inside": mine / "inner", "anywhere": tmp_path / "anywhere"}[where]
    folder.mkdir(exist_ok=True)
    record_folder(turn._folder(), "t_odd", folder)
    put_card(monkeypatch, "t_odd", kind="dir", path=str(folder))

    assert _starts(turn, its_books, monkeypatch, "t_odd") == plan.NOT_OWN_FOLDER


def test_a_card_that_names_another_folder_than_the_record_does_not_start(turn, its_books, monkeypatch, mine):
    record_folder(turn._folder(), "t_moved", mine.parent / "2-Prices")
    put_card(monkeypatch, "t_moved", kind="dir", path=str(mine))

    assert _starts(turn, its_books, monkeypatch, "t_moved") == plan.NOT_OWN_FOLDER


@pytest.mark.parametrize("at", ["the Task's folder", "the Mission's folder"])
def test_a_folder_that_became_a_link_does_not_start(turn, its_books, monkeypatch, mine, tmp_path, at):
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / mine.name).mkdir(parents=True)
    if at == "the Task's folder":
        mine.rmdir()
        _junction(mine, elsewhere)
    else:
        mine.parent.rename(tmp_path / "moved away")
        _junction(mine.parent, elsewhere)

    assert _starts(turn, its_books, monkeypatch, "t_mine") == plan.NOT_OWN_FOLDER


def test_without_the_records_no_folder_there_starts(turn, monkeypatch, mine):
    assert _starts(turn, None, monkeypatch, "t_mine") == plan.NOT_OWN_FOLDER


# ── a real program at Low (Windows) ───────────────────────────────────────────


@windows_only
def test_a_low_program_writes_its_tasks_folder_and_cannot_move_it_or_write_beside_it(plain_tmp, monkeypatch):
    data = plain_tmp / "data"
    data.mkdir()
    monkeypatch.setattr(low, "agents_place", lambda: plain_tmp / "home" / "Joyfillia" / "Agents")
    (plain_tmp / "home").mkdir()
    folder = Path(task_folders.make(5, ["Report"], data_folder=data)[0])
    assert "Low" in _label(folder) and "Low" not in _label(folder.parent) + _label(folder.parent.parent)

    script = (
        "import os, sys\n"
        "def attempt(name, work):\n"
        "    try:\n"
        "        work(); print(name, 'done')\n"
        "    except OSError:\n"
        "        print(name, 'refused')\n"
        "mine, data = sys.argv[1], sys.argv[2]\n"
        "def report():\n"
        "    os.mkdir(mine + '/report'); open(mine + '/report/market-report.md', 'w').write('# The market')\n"
        "attempt('report', report)\n"
        "attempt('beside', lambda: os.mkdir(mine + '/../4-Mine'))\n"
        "attempt('above', lambda: os.mkdir(mine + '/../../Mission-6'))\n"
        "attempt('data', lambda: open(data + '/x.txt', 'w').write('x'))\n"
        "attempt('rename', lambda: os.rename(mine, mine + ' moved'))\n"
    )
    said = _low(PYTHON, "-c", script, str(folder), str(data))

    assert said.stdout.split("\n")[:5] == ["report done", "beside refused", "above refused", "data refused", "rename refused"], (
        said.stdout + said.stderr[-300:])
    assert (folder / "report" / "market-report.md").read_text(encoding="utf-8") == "# The market"
