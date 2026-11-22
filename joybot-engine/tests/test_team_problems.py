"""Problems go to the Chief of Staff (brief 027): a team's worker whose run fails or stalls is tried
once more by the engine, and only when it fails again is there a line for the Chief of Staff. One
line for that worker, never two.

Against a real store and a real (temporary) task board."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import part
from test_board import LEAD_SESSION, conn, home, kb, run_dies, start  # fixtures, by name

board = part("board")
teams = part("teams")
missions = part("missions")
store_part = part("store")
MissionBooks = part("mission_books").MissionBooks


def a_team_on_the_board(root: Path, tmp_path: Path) -> list[str]:
    """Mission 1, a team of frank and shema, each in a copy of its own, on the real board."""
    copies = [str(tmp_path / "Bakery" / ".worktrees" / f"mission-1-{n}") for n in (1, 2)]
    store = store_part.BrainStore(root / "joybot")
    try:
        workspace = store.create_workspace("Bakery")
        store.set_members(workspace.id, ["frank", "shema", "teta"])
        kept = MissionBooks(store)
        mission = kept.open_team("Launch week", workspace.id, "teta", "boss-session", budget=2.0)
        ids = board.create_team(
            [("The pricing page", "Write it.", "frank", "medium", copies[0]),
             ("The questions page", "Write them.", "shema", "low", copies[1])],
            mission_id=mission.id, lead="teta", lead_session=LEAD_SESSION,
        )
        kept.keep_team(mission.id, [(ids[0], "The pricing page", "frank", "mission-1-1"),
                                    (ids[1], "The questions page", "shema", "mission-1-2")])
        return ids
    finally:
        store.close()


def problems_now(root: Path) -> list[dict]:
    store = store_part.BrainStore(root / "joybot")
    try:
        return teams.problems(MissionBooks(store).look(1, board))
    finally:
        store.close()


def test_a_workers_task_is_tried_once_more_and_no_more_whatever_the_engines_own_setting(home, kb, conn, tmp_path):
    ids = a_team_on_the_board(home, tmp_path)
    from hermes_cli import kanban_db_dispatch

    assert {kb.get_task(conn, one).max_retries for one in ids} == {2}
    # The Owner's engine set to try five times: a worker is still tried only once more.
    for parked in (False, True):
        start(kb, conn, ids[0])
        assert kanban_db_dispatch._record_task_failure(
            conn, ids[0], "the run died", outcome="crashed", failure_limit=5, release_claim=True, end_run=True
        ) is parked


def test_a_worker_that_failed_once_raises_nothing_and_twice_raises_one_line(home, kb, conn, tmp_path):
    ids = a_team_on_the_board(home, tmp_path)

    run_dies(kb, conn, ids[0])
    assert problems_now(home) == []                       # tried once more by the engine, nobody told

    run_dies(kb, conn, ids[0])
    assert problems_now(home) == [
        {"position": 1, "agent": "frank", "title": "The pricing page", "reason": "crashed", "owner_only": False}
    ]
    assert len(problems_now(home)) == 1                   # read again: still one line, never two


def test_a_worker_that_could_not_start_twice_is_for_the_owner_to_fix(home, kb, conn, tmp_path):
    ids = a_team_on_the_board(home, tmp_path)

    for _ in range(2):
        run_dies(kb, conn, ids[1], how="spawn_failed")

    assert problems_now(home) == [
        {"position": 2, "agent": "shema", "title": "The questions page", "reason": "could_not_start", "owner_only": True}
    ]


def test_a_worker_that_stalled_twice_is_said_to_have_stalled(home, kb, conn, tmp_path):
    ids = a_team_on_the_board(home, tmp_path)

    for _ in range(2):
        run_dies(kb, conn, ids[0], how="reclaimed")

    assert [(one["reason"], one["owner_only"]) for one in problems_now(home)] == [("timed_out", False)]


def test_each_worker_that_failed_twice_has_its_own_line(home, kb, conn, tmp_path):
    ids = a_team_on_the_board(home, tmp_path)

    for one in ids:
        for _ in range(2):
            run_dies(kb, conn, one, how="timed_out")

    assert [one["position"] for one in problems_now(home)] == [1, 2]


# ── what is not a problem for the Chief of Staff ─────────────────────────────


def state(status: str, reason: str | None = None) -> missions.TaskState:
    return missions.TaskState(
        status=status, agent="frank", started_at=None, ended_at=None, result="", summary="", metadata={}, files=(),
        failed_reason=reason,
    )


def worker(position: int = 1, *, copy: str = "mission-1-1", ended: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(position=position, agent="frank", title="The pricing page", copy=copy, copy_ended=ended)


@pytest.mark.parametrize(
    "seen_state",
    [
        None,                                            # the board could not be read: never a guess
        state("ready"),                                  # back in line after its first failure
        state("running"),
        state("done"),
        state("paused"),                                 # held back by a Budget, not failed
        state("failed", "asked_for_help"),               # it asked for help itself
        state("failed", "missing"),
        state("failed", "parked"),
    ],
)
def test_only_a_worker_that_failed_or_stalled_twice_is_a_problem(seen_state):
    seen = SimpleNamespace(tasks=((worker(), seen_state),))

    assert teams.problems(seen) == []


def test_a_planned_missions_task_and_a_worker_whose_copy_ended_are_not_a_teams_problem():
    seen = SimpleNamespace(tasks=(
        (worker(copy=""), state("failed", "crashed")),
        (worker(2, ended="thrown_away"), state("failed", "crashed")),
    ))

    assert teams.problems(seen) == []


def test_a_task_held_back_by_a_budget_and_parked_is_never_a_problem(home, kb, conn, tmp_path):
    ids = a_team_on_the_board(home, tmp_path)
    store = store_part.BrainStore(home / "joybot")
    try:
        MissionBooks(store).note_pause(ids[0], "budget")
    finally:
        store.close()

    for _ in range(2):
        run_dies(kb, conn, ids[0])

    assert problems_now(home) == []
