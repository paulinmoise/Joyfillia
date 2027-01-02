"""Missions on Joyfillia's own board, each Task in a folder of its own outside it (brief 023).

An Agent on the plan may write, besides its Task's folder, only to the folder of the board its Task
is on. On Hermes's first board that is the whole data folder; on a board of Joyfillia's own it is that
board's folder, which then holds no Task's folder. Missions made before stay on the first board and
are still read, stopped and set going again there.

Every test runs against a real board in an empty data folder, moved along by Hermes's own functions.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from conftest import part
from test_task_folders import lead_to

board = part("board")
missions = part("missions")
mission_books = part("mission_books")
store_part = part("store")

LEAD_SESSION = "lead-conversation-1"


@pytest.fixture
def home(root: Path, monkeypatch) -> Path:
    """An empty data folder with three hired Agents, and nothing of the PC's own board in sight."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", "HERMES_KANBAN_TASK",
                 "HERMES_KANBAN_ATTACHMENTS_ROOT", "HERMES_KANBAN_WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    return root


@pytest.fixture
def kb(home):
    from hermes_cli import kanban_db

    return kanban_db


def on(slug):
    from hermes_cli.kanban_db_connect import connect_closing

    return connect_closing(board=slug)


def a_plan():
    plan = {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [
            {"title": "Find three suppliers", "what": "Search for cake-box suppliers in Kigali.", "agent": "frank",
             "finish_line": "Three suppliers with prices."},
            {"title": "Compare the prices", "what": "Compare them.", "agent": "shema",
             "finish_line": "A table.", "after": [1]},
        ],
        "reviewer": "teta",
    }
    return missions.checked_plan(plan, members={"frank", "shema", "teta"}, lead="default", workspace="Bakery")


def made(*, mission_id=1, earlier=()) -> list[str]:
    ids = board.create(a_plan(), mission_id=mission_id, lead="default", lead_session=LEAD_SESSION, model="", earlier=earlier)
    assert ids is not None
    return ids


def made_before(kb, *, mission_id=7) -> list[str]:
    """A Mission's Tasks as the add-on put them before brief 023: on the first board, in scratch folders."""
    with on("default") as conn:
        first = kb.create_task(conn, title="Old task", assignee="frank", tenant=board.tenant(mission_id), workspace_kind="scratch")
        review = kb.create_task(conn, title="Old review", assignee="teta", tenant=board.tenant(mission_id), parents=[first],
                                workspace_kind="scratch")
    return [first, review]


def start(kb, slug, task_id):
    """What the dispatcher does when it starts a Task: claim it, and give it its folder."""
    from hermes_cli import kanban_db_workspace

    with on(slug) as conn:
        claimed = kb.claim_task(conn, task_id)
        assert claimed is not None, "the Task was not ready to start"
        folder = kanban_db_workspace.resolve_workspace(claimed, board=slug)
        kanban_db_workspace.set_workspace_path(conn, task_id, folder)
        return kb.get_task(conn, task_id), Path(folder)


def finish(kb, slug, task_id, *, metadata=None):
    running, folder = start(kb, slug, task_id)
    with on(slug) as conn:
        assert kb.complete_task(conn, task_id, summary="Done.", metadata=metadata, expected_run_id=running.current_run_id)
    return folder


def tasks_on(kb, slug, ids):
    with on(slug) as conn:
        return [kb.get_task(conn, one) for one in ids]


# ── a new Mission ─────────────────────────────────────────────────────────────


def test_a_new_missions_tasks_go_on_joyfillias_own_board_made_for_them_and_not_on_the_first(kb):
    assert not kb.board_exists("joyfillia")

    ids = made()

    assert kb.board_exists("joyfillia")
    assert kb.read_board_metadata("joyfillia")["name"] == "Joyfillia"
    assert all(task is not None for task in tasks_on(kb, "joyfillia", ids))
    assert tasks_on(kb, "default", ids) == [None, None, None]
    assert {task.tenant for task in tasks_on(kb, "joyfillia", ids)} == {"mission-1"}


def test_a_team_started_before_any_plan_makes_joyfillias_board_and_its_workers_go_there(kb, tmp_path):
    assert not kb.board_exists("joyfillia")
    copies = [str(tmp_path / "Bakery" / "copy-1"), str(tmp_path / "Bakery" / "copy-2")]

    ids = board.create_team(
        [("Write the menu", "Write it.", "frank", "medium", copies[0]),
         ("Price the cakes", "Price them.", "shema", "low", copies[1])],
        mission_id=3, lead="default", lead_session=LEAD_SESSION,
    )

    assert ids is not None and len(ids) == 2
    assert kb.read_board_metadata("joyfillia")["name"] == "Joyfillia"
    tasks = tasks_on(kb, "joyfillia", ids)
    assert [task.workspace_path for task in tasks] == copies
    assert {task.workspace_kind for task in tasks} == {"dir"}
    assert tasks_on(kb, "default", ids) == [None, None]


def test_each_task_works_in_a_folder_of_its_own_outside_the_boards_folder(kb, home):
    ids = made()
    tasks = tasks_on(kb, "joyfillia", ids)

    folders = [Path(task.workspace_path) for task in tasks]
    assert {task.workspace_kind for task in tasks} == {"dir"}
    assert len(set(folders)) == 3
    board_folder = kb.board_dir("joyfillia").resolve()
    for folder in folders:
        assert folder.is_absolute()
        assert folder.parent == part("low").missions_place().resolve() / "Mission-1"
        assert not folder.is_relative_to(home.resolve()), "outside the data folder, where no Agent may write (brief 406)"
        assert not folder.resolve().is_relative_to(board_folder)
        assert not board_folder.is_relative_to(folder.resolve())


def test_started_by_the_dispatcher_a_task_works_in_its_own_folder_and_the_boards_folder_holds_none(kb):
    ids = made()

    _, folder = start(kb, "joyfillia", ids[0])

    assert folder == Path(tasks_on(kb, "joyfillia", ids)[0].workspace_path)
    assert folder.is_dir()
    board_folder = kb.board_dir("joyfillia").resolve()
    assert not folder.resolve().is_relative_to(board_folder)
    assert not (board_folder / "workspaces").exists() or not any((board_folder / "workspaces").iterdir())


def test_the_boards_folder_is_not_the_data_folder_and_holds_no_agent_and_no_sign_in(kb, home):
    made()

    board_folder = kb.board_dir("joyfillia").resolve()
    assert board_folder != home.resolve()
    assert board_folder.is_relative_to(home.resolve() / "kanban" / "boards")
    for kept in (home / "profiles", home / "joybot", home / "auth.json"):
        assert not kept.resolve().is_relative_to(board_folder)
    assert Path(kb.kanban_db_path("joyfillia")).resolve().parent == board_folder


def test_two_missions_never_share_a_folder(kb):
    first, second = made(mission_id=1), made(mission_id=2)

    folders = [task.workspace_path for task in tasks_on(kb, "joyfillia", [*first, *second])]

    assert len(set(folders)) == 6
    assert {Path(folder).parent.name for folder in folders[:3]} == {"Mission-1"}
    assert {Path(folder).parent.name for folder in folders[3:]} == {"Mission-2"}


def test_a_new_missions_tasks_are_read_stopped_and_set_going_again_on_joyfillias_board(kb):
    ids = made()
    assert [state.status for state in board.states(ids).values()] == ["ready", "waiting", "waiting"]

    finish(kb, "joyfillia", ids[0])
    assert board.states(ids)[ids[0]].status == "done"

    with on("joyfillia") as conn:
        kb.block_task(conn, ids[1], reason="stuck")
    assert board.states(ids)[ids[1]].status == "failed"
    assert board.release(ids) == 1
    assert board.states(ids)[ids[1]].status == "ready"

    assert board.stop(ids, mission_id=1) == 2
    assert [board.states(ids)[one].status for one in ids] == ["done", "stopped", "stopped"]


def test_a_file_a_task_made_in_its_own_folder_is_kept_beside_the_board_once_and_offered(kb):
    ids = made()
    running, folder = start(kb, "joyfillia", ids[0])
    report = folder / "suppliers.md"
    report.write_text("three suppliers", encoding="utf-8")
    with on("joyfillia") as conn:
        assert kb.complete_task(conn, ids[0], summary="Done.", metadata={"artifacts": [str(report)]},
                                expected_run_id=running.current_run_id)

    kept = (kb.task_attachments_dir(ids[0], board="joyfillia") / "suppliers.md").resolve()
    assert board.states(ids)[ids[0]].files == (str(kept),)
    assert board.states(ids)[ids[0]].files == (str(kept),)  # read again: no second copy
    assert kept.read_text(encoding="utf-8") == "three suppliers"


def test_a_file_named_by_a_short_name_is_the_one_in_the_tasks_own_folder_and_never_one_outside_it(kb, home):
    """Review 408: an Agent names its file the way it wrote it. `..`, another drive, a link and somebody's `~` give none."""
    ids = made()
    running, folder = start(kb, "joyfillia", ids[0])
    (folder / "report").mkdir()
    (folder / "report" / "market-report.md").write_text("# The market", encoding="utf-8")
    for outside in (folder.parent / "x.md", folder.parent / "2-Compare-the-prices" / "theirs.md", home / "notes.md"):
        outside.write_text("not this Task's", encoding="utf-8")
    (folder / "led.md").symlink_to(home / "notes.md")
    named = ["report/market-report.md", "./report/market-report.md", str(folder / "report" / "market-report.md"), "../x.md",
             "report/../../x.md", "../2-Compare-the-prices/theirs.md", "led.md", "C:x.md", "/x.md", "~nobody-here/x.md", "~",
             ".", "", "not-there.md", "a\x00b", 7]
    with on("joyfillia") as conn:
        assert kb.complete_task(conn, ids[0], summary="Done.", metadata={"artifacts": named},
                                expected_run_id=running.current_run_id)

    files = board.states(ids)[ids[0]].files

    assert [Path(one).read_text(encoding="utf-8") for one in files] == ["# The market"]
    assert Path(files[0]).parent == kb.task_attachments_dir(ids[0], board="joyfillia").resolve()
    assert board.states(ids)[ids[0]].files == files, "read again: no second copy"


def test_a_short_name_that_leads_out_of_the_tasks_folder_names_no_file_at_all(tmp_path):
    """Both callers ask again where a file lies; the name itself never leads out (review 408: no test held it)."""
    own = (tmp_path / "1-Report").resolve()
    (own / "report").mkdir(parents=True)
    (tmp_path / "x.md").write_text("beside it", encoding="utf-8")

    assert board._file_named("report/x.md", own) == own / "report" / "x.md"
    for name in ("../x.md", "report/../../x.md", ".."):
        assert board._file_named(name, own) is None, name


@pytest.mark.skipif(os.name != "nt", reason="Git Bash names a drive this way on Windows only")
def test_a_file_named_the_way_git_bash_writes_it_is_offered_and_none_outside_the_companys_folders(kb, home):
    """Review 408, N6: `/c/Users/…/suppliers.md`, as `pwd` prints it there."""
    ids = made()
    running, folder = start(kb, "joyfillia", ids[0])
    (folder / "suppliers.md").write_text("three suppliers", encoding="utf-8")
    (folder.parent / "x.md").write_text("beside it", encoding="utf-8")
    (home / "notes.md").write_text("not this Task's", encoding="utf-8")
    named = [f"/{one.drive[0].lower()}{one.as_posix()[2:]}"
             for one in (folder / "suppliers.md", folder.parent / "x.md", home / "notes.md")]
    with on("joyfillia") as conn:
        assert kb.complete_task(conn, ids[0], summary="Done.", metadata={"artifacts": [*named, "/c", "/c/"]},
                                expected_run_id=running.current_run_id)

    assert [Path(one).read_text(encoding="utf-8") for one in board.states(ids)[ids[0]].files] == ["three suppliers"]


@pytest.mark.parametrize("name", ["by a short name", "by its whole path"])
def test_a_task_whose_folder_became_a_link_while_it_ran_offers_no_file_of_the_folder_it_leads_to(kb, name):
    """Review 413, F1: a program at Low can turn its own emptied folder into a junction to another Task's."""
    ids = made()
    running, folder = start(kb, "joyfillia", ids[0])
    other = folder.parent / "2-Compare-the-prices"
    (other / "report.md").write_text("another Task's", encoding="utf-8")
    folder.rmdir()
    lead_to(folder, other)
    named = "report.md" if name == "by a short name" else str(folder / "report.md")
    with on("joyfillia") as conn:
        assert kb.complete_task(conn, ids[0], summary="Done.", metadata={"artifacts": [named]},
                                expected_run_id=running.current_run_id)

    assert board.states(ids)[ids[0]].files == ()


def test_a_link_out_of_a_tasks_own_folder_is_neither_kept_nor_offered(kb, home):
    secret = home / ".env"
    secret.write_text("OPENROUTER_API_KEY=made-up", encoding="utf-8")
    ids = made()
    running, folder = start(kb, "joyfillia", ids[0])
    link = folder / "notes.txt"
    try:
        link.symlink_to(secret)
    except OSError:
        pytest.skip("this computer does not let a test make a link")
    with on("joyfillia") as conn:
        kb.complete_task(conn, ids[0], summary="Done.", metadata={"artifacts": [str(link)]}, expected_run_id=running.current_run_id)

    assert board.states(ids)[ids[0]].files == ()
    assert not kb.task_attachments_dir(ids[0], board="joyfillia").exists() or not any(
        kb.task_attachments_dir(ids[0], board="joyfillia").iterdir()
    )


def test_a_task_made_by_hand_naming_any_folder_does_not_get_its_files_offered(kb, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    secret = outside / "secret.txt"
    secret.write_text("not the Company's", encoding="utf-8")
    made()  # the board exists
    with on("joyfillia") as conn:
        task_id = kb.create_task(conn, title="By hand", assignee="frank", workspace_kind="dir", workspace_path=str(outside))
    running, _ = start(kb, "joyfillia", task_id)
    with on("joyfillia") as conn:
        kb.complete_task(conn, task_id, summary="Done.", metadata={"artifacts": [str(secret)]}, expected_run_id=running.current_run_id)

    assert board.states([task_id])[task_id].files == ()


def test_reading_never_makes_joyfillias_board(kb):
    assert board.states([]) == {}
    assert board.states(["t_nothing"])["t_nothing"].failed_reason == "missing"
    assert board.stop(["t_nothing"], mission_id=3) == 0
    assert board.release(["t_nothing"]) == 0

    assert not kb.board_exists("joyfillia")


# ── a Mission made before ─────────────────────────────────────────────────────


def test_a_mission_made_before_is_still_read_on_the_first_board(kb):
    old = made_before(kb)
    made(mission_id=8)  # Joyfillia's board exists now

    states = board.states(old)

    assert [states[one].status for one in old] == ["ready", "waiting"]
    finish(kb, "default", old[0])
    assert board.states(old)[old[0]].status == "done"


def test_a_mission_made_before_is_stopped_and_set_going_again_on_the_first_board(kb):
    old = made_before(kb)
    made(mission_id=8)
    with on("default") as conn:
        kb.block_task(conn, old[0], reason="stuck")

    assert board.release(old) == 1
    assert board.states(old)[old[0]].status == "ready"

    assert board.stop(old, mission_id=7) == 2
    assert [board.states(old)[one].status for one in old] == ["stopped", "stopped"]


def test_stopping_by_its_label_takes_off_a_missions_tasks_on_both_boards(kb):
    ids = made(mission_id=5)
    old = made_before(kb, mission_id=5)  # e.g. made on the first board by an Agent with Hermes's own tool

    assert board.stop([], mission_id=5) == 5

    assert all(task.status == "archived" for task in tasks_on(kb, "default", old))
    assert all(task.status == "archived" for task in tasks_on(kb, "joyfillia", ids))


def test_a_mission_made_before_and_sent_back_keeps_the_first_board(kb):
    old = made_before(kb)
    made(mission_id=8)  # Joyfillia's board exists now
    finish(kb, "default", old[0])
    finish(kb, "default", old[1])

    again = made(mission_id=7, earlier=old)

    tasks = tasks_on(kb, "default", again)
    assert all(task is not None for task in tasks)
    assert {task.workspace_kind for task in tasks} == {"scratch"}
    assert board.states(again)[again[0]].status == "ready"


def test_a_plan_handed_over_again_clears_what_an_earlier_try_left_on_either_board(kb):
    old = made_before(kb, mission_id=6)
    first = made(mission_id=6)

    made(mission_id=6)

    assert all(task.status == "archived" for task in tasks_on(kb, "default", old))
    assert all(task.status == "archived" for task in tasks_on(kb, "joyfillia", first))


def test_a_new_mission_sent_back_stays_on_joyfillias_board(kb):
    first = made(mission_id=4)
    for one in first:
        finish(kb, "joyfillia", one)

    again = made(mission_id=4, earlier=first)

    tasks = tasks_on(kb, "joyfillia", again)
    assert all(task is not None for task in tasks)
    assert {task.workspace_kind for task in tasks} == {"dir"}
    assert board.states(again)[again[0]].status == "ready"


# ── through the Missions' books ──────────────────────────────────────────────


@pytest.fixture
def books(home):
    store = store_part.BrainStore(home / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    yield mission_books.MissionBooks(store)
    store.close()


def test_a_leads_plan_goes_onto_joyfillias_board_and_the_mission_is_seen_from_there(books, kb):
    mission = books.open("Compare two cake-box suppliers and recommend one", 1, "default", "")
    raw = {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [
            {"title": "Find three suppliers", "what": "Search.", "agent": "frank", "finish_line": "Three."},
            {"title": "Compare the prices", "what": "Compare.", "agent": "shema", "finish_line": "A table.", "after": [1]},
        ],
        "reviewer": "teta",
    }

    answer = books.hand_over(mission.id, raw, agent="default", session=LEAD_SESSION, board=board)

    assert answer.ok, answer.words
    ids = [task.board_id for task in books.tasks(mission.id)]
    assert all(task is not None for task in tasks_on(kb, "joyfillia", ids))
    seen = books.look(mission.id, board)
    assert seen.board is True and seen.tasks[0][1].status == "ready"
