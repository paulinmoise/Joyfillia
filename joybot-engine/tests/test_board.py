"""Hermes's task board, through the one file that touches it.

Every test runs against a real board: a temporary `kanban.db` in an empty data folder, made and
moved along by Hermes's own functions. Where a test needs what only Hermes's dispatcher does (a
Task started, a run that died), it calls the function the dispatcher calls.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import part

board = part("board")
missions = part("missions")
mission_books = part("mission_books")
store_part = part("store")
MissionBooks = mission_books.MissionBooks

MADE_UP_KEY = "OPENROUTER_API_KEY=made-up-not-a-real-key-0000000000000000"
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


@pytest.fixture
def conn(home, kb):
    from hermes_cli.kanban_db_connect import connect

    opened = connect(board=kb.create_board("joyfillia")["slug"])
    yield opened
    opened.close()


def task(title="Find three suppliers", agent="frank", **changed) -> dict:
    return {
        "title": title, "what": "Search for cake-box suppliers in Kigali.", "agent": agent,
        "finish_line": "Three suppliers with prices and a source for each.", **changed,
    }


def a_plan(**changed):
    plan = {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [task(), task("Compare the prices", "shema", after=[1])],
        "reviewer": "teta",
        **changed,
    }
    return missions.checked_plan(plan, members={"frank", "shema", "teta"}, lead="default", workspace="Bakery")


def made(plan=None, *, mission_id=1, model="") -> list[str]:
    ids = board.create(plan or a_plan(), mission_id=mission_id, lead="default", lead_session=LEAD_SESSION, model=model)
    assert ids is not None
    return ids


def statuses(ids) -> list[str]:
    return [board.states(ids)[one].status for one in ids]


def start(kb, conn, task_id):
    """What the dispatcher does when it starts a Task: claim it, and give it its own folder."""
    from hermes_cli import kanban_db_workspace

    claimed = kb.claim_task(conn, task_id)
    assert claimed is not None, "the Task was not ready to start"
    folder = kanban_db_workspace.resolve_workspace(claimed, board="joyfillia")
    kanban_db_workspace.set_workspace_path(conn, task_id, folder)
    return kb.get_task(conn, task_id), Path(folder)


def finish(kb, conn, task_id, *, result=None, summary="Done.", metadata=None):
    running, folder = start(kb, conn, task_id)
    assert kb.complete_task(
        conn, task_id, result=result, summary=summary, metadata=metadata, expected_run_id=running.current_run_id
    )
    return folder


def run_dies(kb, conn, task_id, *, how="crashed"):
    """One try at the Task that died, as the dispatcher books it. After the second, Hermes parks the Task."""
    from hermes_cli import kanban_db_dispatch

    start(kb, conn, task_id)
    return kanban_db_dispatch._record_task_failure(
        conn, task_id, "the run died", outcome=how, release_claim=True, end_run=True
    )


# ── a Plan becomes Tasks on the board ────────────────────────────────────────


def test_a_plan_becomes_one_task_each_and_the_review(kb, conn):
    ids = made(model="strong/model")

    assert len(ids) == 3 and len(set(ids)) == 3
    first, second, review = (kb.get_task(conn, one) for one in ids)
    assert (first.title, first.assignee, second.title, second.assignee) == (
        "Find three suppliers", "frank", "Compare the prices", "shema",
    )
    assert {t.tenant for t in (first, second, review)} == {"mission-1"}
    assert {t.created_by for t in (first, second, review)} == {"default"}
    assert {t.session_id for t in (first, second, review)} == {LEAD_SESSION}
    assert {t.model_override for t in (first, second, review)} == {"strong/model"}
    assert {t.workspace_kind for t in (first, second, review)} == {"dir"}


def test_a_task_is_told_what_to_do_its_finish_line_and_to_record_what_it_learns(kb, conn):
    ids = made()

    body = kb.get_task(conn, ids[0]).body

    assert body.startswith("Search for cake-box suppliers in Kigali.\n")
    assert "Finish line: Three suppliers with prices and a source for each." in body
    assert "Record what you learn with brain_remember, with its source." in body
    assert "Task 1 of 2 of Mission 1" in body and "A one-page recommendation with sources." in body
    assert '"artifacts"' in body and "kanban_complete" in body
    assert "Nothing is sent outside the Company from a Task" in body
    assert "Hermes" not in body and "Nous" not in body


def test_a_task_and_the_review_are_told_where_their_files_go_and_where_earlier_ones_are(kb, conn):
    ids = made()

    told = kb.get_task(conn, ids[0]).body
    assert ("The folder you start in is this Task's own: put every file you make there. "
            "You start in it, so no cd is needed. A file of an earlier Task is read where its hand-over names it.") in told.splitlines()
    review = kb.get_task(conn, ids[-1]).body
    assert ("The folder you start in is this Review's own: put any file you make there. "
            "You start in it, so no cd is needed. The files of each Task are read where its hand-over names them.") in review.splitlines()
    assert "Workspace" not in told + review


def test_a_task_is_told_the_whole_folder_of_each_task_it_waits_for_and_the_reviewer_of_all(kb, conn):
    """An Agent may name its file by a short name: the next one is told where that name starts (review 408)."""
    third = task("Write the page", "frank", after=[2])
    ids = made(a_plan(tasks=[task(), task("Compare the prices", "shema", after=[1]), third]))
    says = [f"Task {number}'s files are in {ids.folders[one]}." for number, one in enumerate(ids[:-1], start=1)]

    def told(number: int) -> list[str]:
        return [line for line in kb.get_task(conn, ids[number]).body.splitlines() if "files are in" in line]

    assert [told(0), told(1), told(2), told(3)] == [[], says[:1], says[1:2], says]


def test_with_no_model_chosen_each_agent_runs_on_its_own(kb, conn):
    assert {kb.get_task(conn, one).model_override for one in made()} == {None}


def test_the_tasks_wait_for_the_ones_they_come_after(kb, conn):
    third = task("Write the page", "frank", after=[1, 2])
    ids = made(a_plan(tasks=[task(), task("Compare the prices", "shema", after=[1]), third]))

    assert statuses(ids) == ["ready", "waiting", "waiting", "waiting"]
    assert kb.parent_ids(conn, ids[1]) == [ids[0]]
    assert sorted(kb.parent_ids(conn, ids[2])) == sorted(ids[:2])

    finish(kb, conn, ids[0])
    assert statuses(ids) == ["done", "ready", "waiting", "waiting"]
    finish(kb, conn, ids[1])
    assert statuses(ids) == ["done", "done", "ready", "waiting"]


def test_tasks_that_wait_for_nothing_can_all_start_at_once(kb, conn):
    assert statuses(made(a_plan(tasks=[task(), task("Compare the prices", "shema")]))) == ["ready", "ready", "waiting"]


def test_the_review_waits_for_every_task_and_belongs_to_the_reviewer(kb, conn):
    plan = a_plan(tasks=[task(), task("Compare the prices", "shema")])
    ids = made(plan)
    review = kb.get_task(conn, ids[-1])

    told = board.review_brief(plan, [ids.folders[one] for one in ids[:-1]])
    assert (review.assignee, review.title, review.body) == ("teta", "Review of Mission 1", told)
    assert sorted(kb.parent_ids(conn, ids[-1])) == sorted(ids[:-1])
    finish(kb, conn, ids[0])
    assert statuses(ids)[-1] == "waiting"
    finish(kb, conn, ids[1])
    assert statuses(ids)[-1] == "ready"


def test_the_reviewer_is_told_every_finish_line_and_how_to_give_its_verdict():
    brief = board.review_brief(a_plan())

    assert "The Mission is done when: A one-page recommendation with sources." in brief
    assert 'Task 1, "Find three suppliers" (frank), is done when: Three suppliers with prices and a source for each.' in brief
    assert 'Task 2, "Compare the prices" (shema), is done when:' in brief
    assert "Name every claim that has no source." in brief
    assert 'Put your verdict in its metadata, {"verdict": "pass"} or {"verdict": "changes"}' in brief
    assert "begin the summary with the same word, PASS or CHANGES" in brief
    assert "You did none of this work" in brief and "Hermes" not in brief


def test_the_tasks_are_made_all_together_or_not_at_all(kb, conn, monkeypatch):
    real, calls = kb.create_task, []

    def fails_at_the_third(*args, **kwargs):
        calls.append(kwargs["title"])
        if len(calls) == 3:
            raise RuntimeError("the disk is full")
        return real(*args, **kwargs)

    monkeypatch.setattr(kb, "create_task", fails_at_the_third)

    assert board.create(a_plan(), mission_id=1, lead="default", lead_session="", model="") is None
    assert len(calls) == 3 and kb.list_tasks(conn, include_archived=True) == []


def test_a_board_that_cannot_be_imported_gives_none_and_raises_nothing(home, monkeypatch):
    def moved():
        raise ImportError("No module named 'hermes_cli.kanban_db'")

    monkeypatch.setattr(board, "_hermes", moved)

    assert board.create(a_plan(), mission_id=1, lead="default", lead_session="", model="") is None
    assert board.states(["t_1"]) is None
    assert board.stop(["t_1"]) is None
    assert board.release(["t_1"]) is None


def test_tasks_an_earlier_try_left_behind_are_taken_off_before_new_ones_are_made(kb, conn):
    left_behind = made()
    finish(kb, conn, left_behind[0])

    again = made()

    assert set(again).isdisjoint(left_behind)
    assert statuses(left_behind) == ["done", "stopped", "stopped"]
    assert statuses(again) == ["ready", "waiting", "waiting"]
    assert statuses(made(mission_id=2)) == ["ready", "waiting", "waiting"] and statuses(again)[0] == "ready"


# ── what the board says of a Task ────────────────────────────────────────────


def test_a_task_says_who_does_it_when_it_started_and_what_it_handed_back(kb, conn):
    ids = made()
    waiting = board.states(ids)[ids[0]]
    assert (waiting.status, waiting.agent, waiting.started_at, waiting.ended_at) == ("ready", "frank", None, None)
    assert (waiting.result, waiting.summary, waiting.metadata, waiting.files, waiting.failed_reason, waiting.paused_for) == (
        "", "", {}, (), None, None,
    )

    start(kb, conn, ids[0])
    running = board.states(ids)[ids[0]]
    assert running.status == "running" and running.started_at.endswith("Z") and running.ended_at is None

    task_now = kb.get_task(conn, ids[0])
    kb.complete_task(conn, ids[0], result="Three suppliers found.", summary="Found three, all with prices.",
                     metadata={"verdict": "pass", "notes": "x" * 5000}, expected_run_id=task_now.current_run_id)
    done = board.states(ids)[ids[0]]

    assert (done.status, done.result, done.summary) == ("done", "Three suppliers found.", "Found three, all with prices.")
    assert len(done.started_at) == len(done.ended_at) == len("2026-11-17T09:00:00Z") and done.ended_at >= done.started_at
    assert done.metadata == {"verdict": "pass"}


def test_only_the_tasks_asked_for_are_read(kb, conn):
    ids = made()

    assert list(board.states(ids[:1])) == ids[:1] and board.states([]) == {}


def test_a_task_that_is_not_on_the_board_is_failed_as_missing(kb, conn):
    gone = board.states(["t_never_made"])["t_never_made"]

    assert (gone.status, gone.failed_reason, gone.agent) == ("failed", "missing", "")


@pytest.mark.parametrize(("how", "reason"), [("crashed", "crashed"), ("timed_out", "timed_out"), ("spawn_failed", "could_not_start")])
def test_a_task_hermes_gave_up_on_is_failed_and_says_how_never_running_for_ever(kb, conn, how, reason):
    ids = made()

    assert run_dies(kb, conn, ids[0], how=how) is False
    assert statuses(ids)[0] == "ready"                      # Hermes tries once more by itself
    assert run_dies(kb, conn, ids[0], how=how) is True      # and then parks it
    parked = board.states(ids)[ids[0]]

    assert (parked.status, parked.failed_reason, parked.paused_for) == ("failed", reason, None)
    assert kb.recompute_ready(conn) == 0 and statuses(ids) == ["failed", "waiting", "waiting"]


def test_a_task_whose_agent_stopped_and_asked_for_help_says_so_with_the_agents_reason(kb, conn):
    ids = made()
    start(kb, conn, ids[0])

    kb.block_task(conn, ids[0], reason=f"I need the supplier list. {MADE_UP_KEY}", kind="needs_input")
    stuck = board.states(ids)[ids[0]]

    assert (stuck.status, stuck.failed_reason) == ("failed", "asked_for_help")
    assert stuck.summary.startswith("I need the supplier list.") and "made-up-not-a-real-key" not in stuck.summary


def test_a_result_of_200000_characters_with_a_key_in_it_comes_back_cut_and_hidden(kb, conn):
    ids = made()
    long_result = "The suppliers are listed below. " + MADE_UP_KEY + "\n" + "A line of the report.\n" * 10_000
    assert len(long_result) > 200_000

    finish(kb, conn, ids[0], result=long_result, summary=long_result)
    done = board.states(ids)[ids[0]]

    for text in (done.result, done.summary):
        assert len(text) == 4000 and text.endswith("…")
        assert text.startswith("The suppliers are listed below.")
        assert "made-up-not-a-real-key" not in text and "OPENROUTER_API_KEY=***" in text


def test_a_key_that_straddles_the_cut_is_still_hidden(kb, conn):
    ids = made()
    filler = "x" * (4000 - len("OPENROUTER_API_KEY=made-up") - 1)

    finish(kb, conn, ids[0], result=filler + " " + MADE_UP_KEY + " and more")

    assert "made-up" not in board.states(ids)[ids[0]].result


def test_when_secrets_cannot_be_hidden_nothing_of_the_result_is_shown(kb, conn, monkeypatch):
    import agent.redact

    ids = made()
    finish(kb, conn, ids[0], result="The report. " + MADE_UP_KEY, summary="Short.")
    monkeypatch.delattr(agent.redact, "redact_sensitive_text")

    done = board.states(ids)[ids[0]]

    assert "made-up" not in done.result and "report" not in done.result and done.result == done.summary != ""


def test_the_files_a_task_named_are_offered_and_a_file_outside_the_companys_folders_is_not(kb, conn, home, tmp_path):
    ids = made()
    _, folder = start(kb, conn, ids[0])
    (folder / "report.md").write_text("# The report", encoding="utf-8")
    own = home / "profiles" / "frank" / "workspace" / "notes.md"
    own.parent.mkdir()
    own.write_text("kept by frank", encoding="utf-8")
    elsewhere = tmp_path / "elsewhere" / "passwords.txt"
    elsewhere.parent.mkdir()
    elsewhere.write_text("not the Company's", encoding="utf-8")
    key_file = home / ".env"
    key_file.write_text("OPENROUTER_API_KEY=made-up", encoding="utf-8")
    named = [str(folder / "report.md"), str(own), str(elsewhere), str(key_file), str(home / "profiles" / "frank" / "config.yaml"),
             str(own.parent / "not-there.md"), str(own.parent), 7]
    running = kb.get_task(conn, ids[0])

    kb.complete_task(conn, ids[0], summary="Done.", metadata={"artifacts": named}, expected_run_id=running.current_run_id)
    offered = board.states(ids)[ids[0]].files

    kept = kb.task_attachments_dir(ids[0], board="joyfillia") / "report.md"
    assert kept.read_text(encoding="utf-8") == "# The report"       # Hermes kept a copy; the Task's own folder is gone
    assert offered == (str(kept.resolve()), str(own.resolve()))


def test_a_link_out_of_the_companys_folders_is_not_offered(kb, conn, home, tmp_path):
    ids = made()
    outside = tmp_path / "outside.txt"
    outside.write_text("not the Company's", encoding="utf-8")
    link = home / "profiles" / "frank" / "workspace" / "innocent.md"
    link.parent.mkdir()
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("this PC does not let a test make a link")

    finish(kb, conn, ids[0], metadata={"artifacts": [str(link)]})

    assert board.states(ids)[ids[0]].files == ()


# ── stopping, and starting again ─────────────────────────────────────────────


def test_stopping_leaves_nothing_that_can_still_start(kb, conn):
    third = task("Write the page", "frank", after=[2])
    ids = made(a_plan(tasks=[task(), task("Compare the prices", "shema"), third]))
    finish(kb, conn, ids[0])
    start(kb, conn, ids[1])
    assert statuses(ids) == ["done", "running", "waiting", "waiting"]

    assert board.stop(ids) == 3

    assert statuses(ids) == ["done", "stopped", "stopped", "stopped"]
    assert kb.recompute_ready(conn) == 0
    assert [t.id for t in kb.list_tasks(conn) if t.status != "done"] == []      # nothing the dispatcher could pick up
    assert all(kb.claim_task(conn, one) is None for one in ids)
    assert [run.status for run in kb.list_runs(conn, ids[1])] == ["reclaimed"]  # the run that was going was ended


def test_stopping_twice_is_the_same_as_stopping_once(kb, conn):
    ids = made()

    assert (board.stop(ids), board.stop(ids)) == (3, 0)
    assert board.stop(["t_never_made"]) == 0 and board.stop([]) == 0


def test_a_task_parked_by_hermes_starts_again_when_it_is_released(kb, conn):
    ids = made()
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])
    assert statuses(ids)[0] == "failed"

    assert board.release(ids) == 1

    assert statuses(ids) == ["ready", "waiting", "waiting"]
    assert board.release(ids) == 0 and board.release(["t_never_made"]) == 0
    assert start(kb, conn, ids[0])[0].status == "running"


def test_releasing_does_not_wake_what_was_stopped_or_done(kb, conn):
    ids = made(a_plan(tasks=[task(), task("Compare the prices", "shema")]))
    finish(kb, conn, ids[0])
    board.stop(ids)

    assert board.release(ids) == 0 and statuses(ids) == ["done", "stopped", "stopped"]


# ── a Mission as it is seen, from the store and the board together ───────────


@pytest.fixture
def books(home):
    store = store_part.BrainStore(home / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    yield MissionBooks(store)
    store.close()


def planned(books, plan=None) -> list[str]:
    mission = books.open("Compare two cake-box suppliers and recommend one", 1, "default", "")
    plan = plan or {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [task(), task("Compare the prices", "shema", after=[1])],
        "reviewer": "teta",
    }
    answer = books.hand_over(mission.id, plan, agent="default", session=LEAD_SESSION, board=board)
    assert answer.ok, answer.words
    return [one.board_id for one in books.tasks(mission.id)]


def test_the_leads_plan_goes_onto_the_real_board(books, kb, conn):
    ids = planned(books)

    assert [kb.get_task(conn, one).assignee for one in ids] == ["frank", "shema", "teta"]
    assert books.get(1).state == "working" and statuses(ids) == ["ready", "waiting", "waiting"]


def test_a_mission_is_seen_step_by_step_as_its_tasks_move(books, kb, conn):
    ids = planned(books)

    seen = books.look(1, board)
    assert (seen.board, seen.mission.state, seen.waiting_reason, seen.verdict) == (True, "working", None, None)
    assert [(kept.title, state.status) for kept, state in seen.tasks] == [
        ("Find three suppliers", "ready"), ("Compare the prices", "waiting"),
    ]
    assert (seen.review[0].agent, seen.review[1].status) == ("teta", "waiting")

    finish(kb, conn, ids[0])
    finish(kb, conn, ids[1])
    assert books.look(1, board).mission.state == "in_review" and books.get(1).state == "in_review"

    finish(kb, conn, ids[2], summary="Every claim has a source.", metadata={"verdict": "pass"})
    seen = books.look(1, board)
    assert (seen.mission.state, seen.verdict) == ("for_owner", missions.Verdict(True, "Every claim has a source."))
    assert books.get(1).state == "for_owner"


def test_a_review_that_gave_no_clear_verdict_still_goes_to_the_owner_and_is_not_a_pass(books, kb, conn):
    ids = planned(books)
    for one in ids:
        finish(kb, conn, one, summary="It seems fine on the whole.")

    seen = books.look(1, board)

    assert (seen.mission.state, seen.verdict.passes, seen.verdict.reasons) == ("for_owner", None, "It seems fine on the whole.")


def test_a_mission_with_a_task_hermes_gave_up_on_is_failed_not_working(books, kb, conn):
    ids = planned(books)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])

    seen = books.look(1, board)

    assert (seen.mission.state, seen.tasks[0][1].failed_reason) == ("failed", "crashed")
    assert books.get(1).state == "failed" and books.get(1).ended_at is None


def test_a_failed_mission_goes_on_when_its_task_is_set_going_again_on_the_board(books, kb, conn):
    ids = planned(books)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])
    assert books.look(1, board).mission.state == "failed"

    kb.unblock_task(conn, ids[0])

    assert books.look(1, board).mission.state == "working"


def test_when_the_board_cannot_be_read_the_mission_is_shown_as_last_seen_and_says_so(books, kb, conn, monkeypatch):
    ids = planned(books)
    finish(kb, conn, ids[0])
    finish(kb, conn, ids[1])
    books.look(1, board)

    def moved():
        raise ImportError("the board moved")

    monkeypatch.setattr(board, "_hermes", moved)
    for unreachable in (board, None):
        seen = books.look(1, unreachable)
        assert (seen.board, seen.mission.state, seen.waiting_reason, seen.verdict) == (False, "in_review", None, None)
        assert [(kept.title, state) for kept, state in seen.tasks] == [("Find three suppliers", None), ("Compare the prices", None)]
        assert seen.review == (books.tasks(1)[2], None)


def test_a_mission_that_is_still_planning_has_no_tasks_to_read(books):
    books.open("Do the thing", 1, "default", "")

    seen = books.look(1, board)

    assert (seen.mission.state, seen.tasks, seen.review, seen.board) == ("planning", (), None, True)
    assert books.look(99, board) is None


def test_a_board_that_cannot_be_reached_is_known_before_there_is_a_plan(books, monkeypatch):
    books.open("Do the thing", 1, "default", "")
    assert books.look(1, None).board is False

    def moved():
        raise ImportError("the board moved")

    monkeypatch.setattr(board, "_hermes", moved)

    assert books.look(1, board).board is False and books.get(1).state == "planning"


# ── a Budget reached during a Mission ────────────────────────────────────────


def test_a_task_held_back_for_a_budget_is_paused_and_the_mission_waits_for_a_budget(books, kb, conn):
    ids = planned(books)
    books.note_pause(ids[0], "budget")
    run_dies(kb, conn, ids[0])                      # between Hermes's two tries
    assert books.look(1, board).tasks[0][1].status == "paused"
    run_dies(kb, conn, ids[0])                      # parked

    seen = books.look(1, board, may_run=lambda agent: False)

    assert (seen.mission.state, seen.waiting_reason) == ("working", "budget")
    assert (seen.tasks[0][1].status, seen.tasks[0][1].paused_for, seen.tasks[0][1].failed_reason) == ("paused", "budget", None)
    assert books.get(1).state == "working"
    assert kb.get_task(conn, ids[0]).status == "blocked"            # and it was not set going


def test_a_task_parked_by_a_budget_starts_again_once_the_budget_is_raised_and_one_that_failed_otherwise_does_not(
    books, kb, conn
):
    ids = planned(books, {
        "finish_line": "A page.", "tasks": [task(), task("Compare the prices", "shema")], "reviewer": "teta",
    })
    for one in ids[:2]:
        run_dies(kb, conn, one)
        run_dies(kb, conn, one)
    books.note_pause(ids[0], "budget")              # frank's was held back by a Budget; shema's just crashed
    asked = []

    def may_run(agent: str) -> bool:
        asked.append(agent)
        return True

    seen = books.look(1, board, may_run=may_run)

    assert asked == ["frank"]
    assert [state.status for _, state in seen.tasks] == ["ready", "failed"]
    assert (kb.get_task(conn, ids[0]).status, kb.get_task(conn, ids[1]).status) == ("ready", "blocked")
    assert books.tasks(1)[0].paused_for is None
    assert (seen.mission.state, seen.waiting_reason) == ("failed", None)


def test_a_task_between_two_tries_reads_as_it_is_again_once_the_budget_is_raised(books, kb, conn):
    ids = planned(books)
    books.note_pause(ids[0], "budget")

    seen = books.look(1, board, may_run=lambda agent: True)

    # It reads as it is, and its note stays: Hermes may still park the try that was refused.
    assert seen.tasks[0][1].status == "ready" and books.tasks(1)[0].paused_for == "budget"


def test_a_budget_raised_before_hermes_parks_the_task_does_not_lose_it(books, kb, conn):
    # Mission 4 on the real app, 17 November 2026: the Budget was raised while Hermes was still on
    # its last refused try. The note was taken away, Hermes parked the Task ten seconds later, and
    # from then on it read "failed" and nothing set it going.
    ids = planned(books)
    books.note_pause(ids[0], "budget")
    run_dies(kb, conn, ids[0])                      # a refused try has ended; Hermes will try again

    early = books.look(1, board, may_run=lambda agent: True)    # the Owner raises the Budget now

    assert early.tasks[0][1].status != "paused" and early.tasks[0][1].failed_reason is None
    assert books.tasks(1)[0].paused_for == "budget"

    run_dies(kb, conn, ids[0])                      # Hermes closes the last refused try and parks the Task
    assert kb.get_task(conn, ids[0]).status == "blocked"

    later = books.look(1, board, may_run=lambda agent: True)

    assert later.tasks[0][1].status == "ready" and kb.get_task(conn, ids[0]).status == "ready"
    assert books.tasks(1)[0].paused_for is None
    assert (later.mission.state, later.waiting_reason) == ("working", None)


def test_nothing_is_released_by_a_look_that_was_not_told_who_may_run(books, kb, conn):
    ids = planned(books)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])
    books.note_pause(ids[0], "budget")

    assert books.look(1, board).tasks[0][1].status == "paused"
    assert kb.get_task(conn, ids[0]).status == "blocked" and books.tasks(1)[0].paused_for == "budget"


def test_a_budget_that_cannot_be_judged_releases_nothing(books, kb, conn):
    ids = planned(books)
    run_dies(kb, conn, ids[0])
    run_dies(kb, conn, ids[0])
    books.note_pause(ids[0], "budget")

    def broken(agent: str) -> bool:
        raise OSError("the books are locked")

    seen = books.look(1, board, may_run=broken)

    assert seen.tasks[0][1].status == "paused" and kb.get_task(conn, ids[0]).status == "blocked"


# ── stopping a Mission ───────────────────────────────────────────────────────


def test_a_stopped_mission_has_nothing_left_that_can_start(books, kb, conn):
    ids = planned(books)
    start(kb, conn, ids[0])

    seen = books.stop(1, board)

    assert (seen.mission.state, seen.board) == ("stopped", True) and seen.mission.ended_at is not None
    assert [state.status for _, state in seen.tasks] == ["stopped", "stopped"] and seen.review[1].status == "stopped"
    assert kb.recompute_ready(conn) == 0 and all(kb.claim_task(conn, one) is None for one in ids)
    assert books.stop(1, board).mission == seen.mission and books.stop(99, board) is None


def test_a_mission_stopped_while_the_board_was_away_is_cleared_off_the_board_at_the_next_look(books, kb, conn, monkeypatch):
    ids = planned(books)
    real = board._hermes

    def moved():
        raise ImportError("the board moved")

    monkeypatch.setattr(board, "_hermes", moved)
    stopped = books.stop(1, board)
    assert (stopped.mission.state, stopped.board) == ("stopped", False)
    monkeypatch.setattr(board, "_hermes", real)
    assert kb.get_task(conn, ids[0]).status == "ready"              # still on the board, and it could start

    seen = books.look(1, board)

    assert [state.status for _, state in seen.tasks] == ["stopped", "stopped"]
    assert all(kb.get_task(conn, one).status == "archived" for one in ids)


def test_a_mission_that_was_accepted_is_not_stopped_afterwards(books, kb, conn):
    ids = planned(books)
    for one in ids:
        finish(kb, conn, one, summary="pass")
    books.look(1, board)
    books.owners_call(1, "accepted")

    assert books.stop(1, board).mission.state == "accepted"
    assert statuses(ids) == ["done", "done", "done"]


# ── sent back: a second Plan builds on the first ─────────────────────────────


def test_a_second_plan_after_send_back_is_handed_what_the_first_one_did_and_what_the_reviewer_said(books, kb, conn):
    first = planned(books)
    finish(kb, conn, first[0], summary="Three suppliers found.")
    finish(kb, conn, first[1], summary="Supplier B is cheaper.")
    finish(kb, conn, first[2], summary="Two prices have no source.", metadata={"verdict": "changes"})
    assert books.look(1, board).mission.state == "for_owner"
    books.owners_call(1, "sent_back")

    answer = books.hand_over(1, {
        "finish_line": "Every price has a source that opens.",
        "tasks": [task("Find the missing sources", "frank"), task("Rewrite the page", "shema", after=[1])],
        "reviewer": "teta",
    }, agent="default", session=LEAD_SESSION, board=board)

    assert answer.ok, answer.words
    second = [one.board_id for one in books.tasks(1)]
    assert set(second).isdisjoint(first) and statuses(second) == ["ready", "waiting", "waiting"]
    # The Task that waits for nothing in the new Plan comes after everything of the old one...
    assert sorted(kb.parent_ids(conn, second[0])) == sorted(first)
    assert kb.parent_ids(conn, second[1]) == [second[0]] and sorted(kb.parent_ids(conn, second[2])) == sorted(second[:2])
    # ...so Hermes itself hands its Agent what was done and what the reviewer found wrong.
    told = kb.build_worker_context(conn, second[0])
    assert "Two prices have no source." in told and "Supplier B is cheaper." in told
    # The first Plan's Tasks stay as they ended, as history.
    assert statuses(first) == ["done", "done", "done"]
    seen = books.look(1, board)
    assert (seen.mission.state, seen.mission.round, seen.verdict) == ("working", 2, None)
    assert [kept.title for kept, _ in seen.tasks] == ["Find the missing sources", "Rewrite the page"]


def test_a_mission_in_its_second_round_is_seen_and_stopped_like_any_other(books, kb, conn):
    first = planned(books)
    for one in first:
        finish(kb, conn, one, summary="changes")
    books.look(1, board)
    books.owners_call(1, "sent_back")
    assert books.look(1, board).mission.state == "sent_back"          # nothing on the board moves it on by itself
    books.hand_over(1, {
        "finish_line": "A page.", "tasks": [task("Find the missing sources", "frank"), task("Rewrite the page", "shema")],
        "reviewer": "teta",
    }, agent="default", session=LEAD_SESSION, board=board)
    second = [one.board_id for one in books.tasks(1)]

    stopped = books.stop(1, board)

    assert stopped.mission.state == "stopped"
    assert statuses(second) == ["stopped", "stopped", "stopped"] and statuses(first) == ["done", "done", "done"]


# ── from the fresh review of Stage B ─────────────────────────────────────────


def test_stopping_a_mission_takes_off_tasks_an_agent_made_by_itself_too(kb, conn):
    """Hermes gives a Task's Agent a tool to make more Tasks. One made that way carries the
    Mission's label and is in no Plan; Hermes starts it once the Task it waited for is archived."""
    ids = made()
    start(kb, conn, ids[0])
    extra = kb.create_task(conn, title="Something else", assignee="shema", parents=[ids[0]], tenant="mission-1")
    other = kb.create_task(conn, title="Another Mission's", assignee="shema", tenant="mission-2")

    assert board.stop(ids, mission_id=1) == 4

    assert kb.get_task(conn, extra).status == "archived"
    assert kb.recompute_ready(conn) == 0 and kb.claim_task(conn, extra) is None
    assert kb.get_task(conn, other).status == "ready"                # another Mission's Tasks are not touched


def test_stopping_by_its_tasks_alone_still_works_and_touches_nothing_else(kb, conn):
    ids = made()
    extra = kb.create_task(conn, title="Something else", assignee="shema", tenant="mission-1")

    assert board.stop(ids) == 3 and kb.get_task(conn, extra).status == "ready"


def test_a_task_its_agent_put_off_reads_as_failed_never_as_waiting(kb, conn):
    """Hermes parks a Task that was put off until somebody sets it going by hand."""
    ids = made()
    running, _ = start(kb, conn, ids[0])

    assert kb.schedule_task(conn, ids[0], reason="I will do this tomorrow", expected_run_id=running.current_run_id)
    parked = board.states(ids)[ids[0]]

    assert (parked.status, parked.failed_reason) == ("failed", "parked")
    assert kb.recompute_ready(conn) == 0


# ── the conversations a Task was worked on in (brief 363) ────────────────────


def admitted(kb, conn, running, session_id, *, store="/data/profiles/frank/state.db", **changed):
    """What Hermes notes when it gives one try at a Task its own conversation (`session_kanban.run_task`)."""
    asked = [changed.get("board", "joyfillia"), changed.get("task", running.id), changed.get("run", running.current_run_id)]
    kb._append_event(
        conn, running.id, "owner_admitted",
        {"db": store, "session_id": session_id, "request_id": "kanban:" + json.dumps(asked, separators=(",", ":")), "pid": 1},
        run_id=running.current_run_id,
    )


def test_a_task_names_the_conversation_of_each_try_oldest_first_and_whether_it_ended(kb, conn):
    ids = made()
    assert board.conversations(ids[0]) == []                       # not started: none yet

    first, _ = start(kb, conn, ids[0])
    admitted(kb, conn, first, "try-1")
    assert board.conversations(ids[0]) == [board.Conversation("try-1", "/data/profiles/frank/state.db", ended=False)]

    from hermes_cli import kanban_db_dispatch

    kanban_db_dispatch._record_task_failure(conn, ids[0], "the run died", outcome="crashed", release_claim=True, end_run=True)
    second, _ = start(kb, conn, ids[0])
    admitted(kb, conn, second, "try-2")

    assert [(one.session_id, one.ended) for one in board.conversations(ids[0])] == [("try-1", True), ("try-2", False)]
    assert board.conversations(ids[1]) == []                       # another Task's are never among them


@pytest.mark.parametrize("wrong", [{"task": "t_other"}, {"run": 999}, {"board": "default"}])
def test_a_conversation_noted_for_another_task_try_or_board_is_left_out(kb, conn, wrong):
    ids = made()
    running, _ = start(kb, conn, ids[0])
    admitted(kb, conn, running, "somebody-elses", **wrong)

    assert board.conversations(ids[0]) == []


def test_a_note_that_is_not_as_hermes_writes_it_is_left_out(kb, conn):
    ids = made()
    running, _ = start(kb, conn, ids[0])
    for payload in (None, {"session_id": 7}, {"session_id": "x", "db": "y", "request_id": "kanban:not json"}):
        kb._append_event(conn, ids[0], "owner_admitted", payload, run_id=running.current_run_id)

    assert board.conversations(ids[0]) == []


def test_conversations_are_not_known_when_the_board_cannot_be_reached(monkeypatch):
    def gone():
        raise ImportError("no board")

    monkeypatch.setattr(board, "_hermes", gone)

    assert board.conversations("t_1") is None
