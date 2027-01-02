"""A Budget for one Mission (brief 027): set in the dialog that starts a team, counted over the workers'
own Tasks (dollars on a key, runs on the plan at a fixed amount each), and checked by the guard for
every Task of that Mission. The Company's and an Agent's Budgets still hold."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import pytest
from conftest import part

guard = part("guard")
store_part = part("store")
books_part = part("books")
budget = part("budget")
plan_rules = part("plan")
MissionBooks = part("mission_books").MissionBooks


# ── the rule ─────────────────────────────────────────────────────────────────


def test_a_mission_budget_is_two_dollars_unless_changed_and_a_run_on_the_plan_counts_five_cents():
    assert budget.DEFAULT_MISSION == 2.00
    assert budget.RUN_COUNTS_AS == 0.05


def test_a_mission_budget_is_reached_by_dollars_and_runs_together_and_equal_is_reached():
    assert budget.mission_reached(None, 50.0, 500) is None  # a Mission made before has none
    assert budget.mission_reached(0.10, 0.04, 1) is None
    found = budget.mission_reached(0.10, 0.05, 1)
    assert (found.which, found.budget) == ("mission", 0.10)
    assert found.spent == pytest.approx(0.10)
    assert budget.mission_reached(0.10, 0.0, 2).which == "mission"  # two runs on the plan are $0.10


def test_the_words_of_a_mission_budget_name_this_mission_and_how_the_owner_moves_it_on():
    words = budget.pause_message(budget.Reached("mission", 0.10, 0.11))

    assert "This Mission's Budget of $0.10 is used up ($0.11 spent)" in words
    assert "raise" in words and "Hermes" not in words
    assert budget.tool_refusal(budget.Reached("mission", 0.10, 0.11)).startswith(words)


# ── kept in the store ────────────────────────────────────────────────────────


def in_store(root: Path, work):
    store = store_part.BrainStore(root / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def a_team(root: Path, *, budget_usd: float | None = 0.10, workers=(("t_frank", "frank"), ("t_shema", "shema"))) -> int:
    def work(store):
        workspace = store.create_workspace("Bakery")
        store.set_members(workspace.id, ["frank", "shema", "teta"])
        kept = MissionBooks(store)
        mission = kept.open_team("Launch week", workspace.id, "teta", "boss-session", budget=budget_usd)
        kept.keep_team(mission.id, [(task, "A page", agent, f"mission-{mission.id}-{n}")
                                    for n, (task, agent) in enumerate(workers, start=1)])
        return mission.id

    return in_store(root, work)


def spend(root: Path, call_id: str, *, agent="frank", task="t_frank", cost=None, billing="priced", provider="p",
          kind="turn", session="w1") -> None:
    in_store(root, lambda store: books_part.Books(store).record_spend(
        call_id=call_id, agent=agent, kind=kind, model="m", provider=provider, tokens={}, cost_usd=cost,
        billing=billing, session_id=session, task=task,
    ))


def run_on_plan(root: Path, call_id: str, *, task="t_shema", agent="shema") -> None:
    spend(root, call_id, agent=agent, task=task, billing="on_plan", provider=plan_rules.PROVIDER)


def test_a_team_keeps_the_budget_it_was_given_and_a_mission_made_before_has_none(root):
    number = a_team(root, budget_usd=0.25)

    def work(store):
        kept = MissionBooks(store)
        workspace = store.workspaces()[0]
        planned = kept.open("Compare two suppliers", workspace.id, "teta")
        return kept.budget(number), kept.budget(planned.id)

    assert in_store(root, work) == (0.25, None)


def test_the_owner_can_change_a_missions_budget(root):
    number = a_team(root)

    in_store(root, lambda store: MissionBooks(store).set_budget(number, 4.0))

    assert in_store(root, lambda store: MissionBooks(store).budget(number)) == 4.0


def test_only_the_missions_own_tasks_count_its_dollars_and_its_runs_on_the_plan(root):
    number = a_team(root)
    spend(root, "a", cost=0.03)
    spend(root, "b", cost=0.02, kind="helper")
    run_on_plan(root, "c")
    run_on_plan(root, "d")
    spend(root, "e", agent="shema", task="t_shema", cost=None, billing="on_plan", provider="openai", kind="helper")
    spend(root, "boss", agent="teta", task="", cost=1.00, session="boss-session")  # the Boss's own Session
    spend(root, "other", task="t_somebody_elses", cost=5.00)                       # another Mission's Task
    spend(root, "unknown", cost=None, billing="unknown")                           # no known price: as a run

    dollars, runs = in_store(root, lambda store: MissionBooks(store).budget_spent(number))

    assert dollars == pytest.approx(0.05) and runs == 3
    reached = in_store(root, lambda store: MissionBooks(store).budget_reached(number))
    assert reached.which == "mission" and reached.spent == pytest.approx(0.20)


def test_a_missions_budget_is_kept_beside_the_companys_and_a_spoilt_one_cannot_be_read(root):
    number = a_team(root, budget_usd=0.10)
    key = part("mission_books").budget_key(number)

    assert in_store(root, lambda store: books_part.Books(store).setting(key)) == "0.10"
    in_store(root, lambda store: books_part.Books(store).set_setting(key, "lots"))
    with pytest.raises(LookupError):
        in_store(root, lambda store: MissionBooks(store).budget(number))


def test_a_mission_under_its_budget_or_with_none_is_not_reached(root):
    number = a_team(root, budget_usd=2.00)
    spend(root, "a", cost=0.50)

    assert in_store(root, lambda store: MissionBooks(store).budget_reached(number)) is None


# ── the guard ────────────────────────────────────────────────────────────────


@pytest.fixture
def at_home(root: Path, monkeypatch) -> Path:
    """frank's own data folder, as the folder Hermes reports for the calling Agent; Budgets wide open."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: False)
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_STOPPED", set())
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    in_store(root, lambda store: [books_part.Books(store).set_setting(key, "100.00")
                                  for key in (budget.COMPANY_KEY, budget.AGENT_KEY)])
    return home


def turn(session="w1"):
    return guard.before_turn(session_id=session)


def tool(session="w1"):
    return guard.before_tool(tool_name="read_file", args={"path": "notes.md"}, tool_call_id="c1", session_id=session)


def notes(root: Path, number: int) -> dict:
    return in_store(root, lambda store: {task.board_id: task.paused_for for task in MissionBooks(store).tasks(number)})


def test_a_worker_of_a_mission_over_its_budget_is_held_and_noted_paused(root, at_home, monkeypatch):
    number = a_team(root)
    spend(root, "a", cost=0.11)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_shema")  # the other worker, which spent nothing itself

    refused_turn, refused_tool = turn(), tool()

    assert refused_turn["action"] == "block" and "This Mission's Budget of $0.10" in refused_turn["message"]
    assert refused_tool["action"] == "block" and "This Mission's Budget of $0.10" in refused_tool["message"]
    assert notes(root, number)["t_shema"] == "budget"


def test_runs_on_the_plan_hold_a_mission_too_before_the_plan_is_asked(root, at_home, monkeypatch):
    a_team(root)
    run_on_plan(root, "c")
    run_on_plan(root, "d")
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    monkeypatch.setattr(guard, "_plan_run", lambda *_: pytest.fail("the plan was asked after the Mission's Budget"))
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_shema")

    assert "This Mission's Budget" in turn()["message"]


def test_a_worker_of_a_mission_under_its_budget_works_as_any_other(root, at_home, monkeypatch):
    a_team(root)
    spend(root, "a", cost=0.04)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    assert turn() is None and tool() is None


def test_the_companys_budget_still_holds_a_worker_whose_mission_is_under_its_own(root, at_home, monkeypatch):
    a_team(root, budget_usd=100.00)
    in_store(root, lambda store: books_part.Books(store).set_setting(budget.COMPANY_KEY, "1.00"))
    spend(root, "elsewhere", task="", cost=1.50, session="s1")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    refused = turn()

    assert refused["action"] == "block" and "Company Budget" in refused["message"]
    assert tool()["action"] == "block"


def test_an_agents_budget_still_holds_a_worker_whose_mission_is_under_its_own(root, at_home, monkeypatch):
    a_team(root, budget_usd=100.00)
    in_store(root, lambda store: books_part.Books(store).set_setting(budget.AGENT_KEY, "1.00"))
    spend(root, "elsewhere", task="", cost=1.50, session="s1")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    refused = turn()

    assert refused["action"] == "block" and "My Budget for today" in refused["message"]
    assert tool()["action"] == "block"


def test_a_mission_with_no_budget_and_a_conversation_are_as_before(root, at_home, monkeypatch):
    a_team(root, budget_usd=None)
    spend(root, "a", cost=50.0)

    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")
    assert turn() is None and tool() is None
    monkeypatch.delenv("HERMES_KANBAN_TASK")
    assert turn("s1") is None and tool("s1") is None


def test_a_mission_budget_that_cannot_be_read_holds_its_workers(root, at_home, monkeypatch):
    a_team(root)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    def broken(*_args, **_kwargs):
        raise RuntimeError("the store moved")

    monkeypatch.setattr(MissionBooks, "budget_reached", broken)

    assert turn() == {"action": "block", "message": guard.MISSION_BUDGET_UNREAD}
    assert tool() == {"action": "block", "message": guard.MISSION_BUDGET_UNREAD}
    assert "Mission's Budget" in guard.MISSION_BUDGET_UNREAD and "wait" in guard.MISSION_BUDGET_UNREAD


def test_a_worker_seen_held_stays_held_when_the_books_stop_opening(root, at_home, monkeypatch):
    a_team(root)
    spend(root, "a", cost=0.11)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")
    assert "This Mission's Budget of" in turn()["message"]

    @contextmanager
    def no_books():
        yield None

    monkeypatch.setattr(guard, "_books", no_books)
    assert turn()["message"] == guard.MISSION_BUDGET_UNREAD
    assert tool()["action"] == "block"
    monkeypatch.delenv("HERMES_KANBAN_TASK")
    assert turn("s1") == {"action": "block", "message": guard.STORE_BUSY}  # brief 183: no books, no "go"


def test_a_mission_budget_reached_by_another_missions_spend_is_not_reached(root, at_home, monkeypatch):
    a_team(root)
    spend(root, "other", task="t_somebody_elses", cost=5.00)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    assert turn() is None


# ── raising it sets the workers going again ─────────────────────────────────


class Board:
    """The task board, as far as setting a parked Task going is concerned."""

    def __init__(self, parked: set[str]) -> None:
        self.parked = parked
        self.released: list[str] = []

    def states(self, ids):
        missions = part("missions")
        return {
            one: missions.TaskState(
                status="failed" if one in self.parked else "running", agent="", started_at=None, ended_at=None,
                result="", summary="", metadata={}, files=(), failed_reason="parked" if one in self.parked else None,
            )
            for one in ids
        }

    def release(self, ids):
        self.released += ids
        self.parked -= set(ids)
        return len(ids)

    def stop(self, ids, mission_id=None):
        return 0


def test_a_parked_worker_is_set_going_only_once_its_missions_budget_is_raised(root):
    number = a_team(root)
    spend(root, "a", cost=0.11)
    in_store(root, lambda store: MissionBooks(store).note_pause("t_frank", "budget"))
    board = Board({"t_frank"})

    held = in_store(root, lambda store: MissionBooks(store).look(number, board, may_run=lambda _agent: True))
    assert board.released == [] and dict((k.board_id, s.status) for k, s in held.tasks)["t_frank"] == "paused"

    in_store(root, lambda store: MissionBooks(store).set_budget(number, 1.00))
    in_store(root, lambda store: MissionBooks(store).look(number, board, may_run=lambda _agent: True))
    assert board.released == ["t_frank"] and notes(root, number)["t_frank"] is None


def test_a_mission_budget_that_cannot_be_read_sets_nothing_going(root, monkeypatch):
    number = a_team(root)
    in_store(root, lambda store: MissionBooks(store).note_pause("t_frank", "budget"))
    board = Board({"t_frank"})

    def broken(*_args, **_kwargs):
        raise RuntimeError("the store moved")

    monkeypatch.setattr(MissionBooks, "budget_reached", broken)
    in_store(root, lambda store: MissionBooks(store).look(number, board, may_run=lambda _agent: True))

    assert board.released == []


# ── send-back 1 of review 029 ────────────────────────────────────────────────


def test_a_call_with_no_price_counts_like_a_run_on_the_plan_so_a_budget_is_reached(root):
    number = a_team(root, budget_usd=0.10)
    spend(root, "u1", cost=None, billing="unknown")
    spend(root, "u2", cost=None, billing="unknown", agent="shema", task="t_shema")

    dollars, counted = in_store(root, lambda store: MissionBooks(store).budget_spent(number))

    assert (dollars, counted) == (0.0, 2)
    reached = in_store(root, lambda store: MissionBooks(store).budget_reached(number))
    assert reached is not None and reached.spent == pytest.approx(0.10)


def test_a_team_on_a_free_model_reaches_its_budget_as_one_on_the_plan_does(root):
    number = a_team(root, budget_usd=0.10)
    spend(root, "f1", cost=0.0, billing="priced")
    assert in_store(root, lambda store: MissionBooks(store).budget_reached(number)) is None
    spend(root, "f2", cost=0.0, billing="priced", agent="shema", task="t_shema")

    assert in_store(root, lambda store: MissionBooks(store).budget_spent(number)) == (0.0, 2)
    assert in_store(root, lambda store: MissionBooks(store).budget_reached(number)) is not None


def test_a_call_on_another_providers_plan_counts_like_a_run_and_the_plans_own_helpers_do_not_count_twice(root):
    number = a_team(root, budget_usd=0.10)
    spend(root, "other-plan", cost=None, billing="on_plan", provider="another-plan")
    spend(root, "other-plan-helper", cost=None, billing="on_plan", provider="another-plan", kind="helper")
    run_on_plan(root, "run")
    spend(root, "plan-helper", cost=None, billing="on_plan", provider=plan_rules.PROVIDER, kind="helper",
          agent="shema", task="t_shema")

    assert in_store(root, lambda store: MissionBooks(store).budget_spent(number)) == (0.0, 3)


def test_a_worker_of_a_mission_is_held_when_the_store_cannot_be_opened_at_all(root, at_home, monkeypatch):
    a_team(root)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")  # never seen held: a new program for each try

    def locked(*_args, **_kwargs):
        raise OSError("the store is locked")

    monkeypatch.setattr(guard, "BrainStore", locked)

    assert turn() == {"action": "block", "message": guard.MISSION_BUDGET_UNREAD}
    assert tool() == {"action": "block", "message": guard.MISSION_BUDGET_UNREAD}
    finished = guard.before_tool(tool_name="kanban_complete", args={"summary": "done"}, tool_call_id="c2", session_id="w1")
    assert finished is None  # it spends nothing and keeps the work done (test_mission_guard.py:390)


def test_work_that_is_no_missions_is_held_when_the_store_cannot_be_opened(root, at_home, monkeypatch):
    def locked(*_args, **_kwargs):
        raise OSError("the store is locked")

    monkeypatch.setattr(guard, "BrainStore", locked)

    # Brief 183 (ruling of 24 November 2026): books that cannot be read hold every conversation, not only a Mission's.
    assert turn("s1") == {"action": "block", "message": guard.STORE_UNREAD}
    assert tool("s1") == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}


def has_budget(root: Path, number: int) -> int:
    return in_store(root, lambda store: store.read("SELECT has_budget FROM missions WHERE id = ?", (number,)))[0][0]


def test_a_team_started_with_a_budget_is_marked_and_one_started_without_is_not(root):
    marked = a_team(root, budget_usd=0.10)

    def without(store):
        return MissionBooks(store).open_team("Another week", store.workspaces()[0].id, "teta", "boss-2").id

    assert has_budget(root, marked) == 1
    assert has_budget(root, in_store(root, without)) == 0


@pytest.mark.parametrize("spoilt", ["oops", "", None])
def test_a_marked_missions_budget_that_is_garbled_or_gone_holds_its_workers(root, at_home, monkeypatch, spoilt):
    number = a_team(root, budget_usd=0.10)
    key = part("mission_books").budget_key(number)
    if spoilt is None:
        in_store(root, lambda store: store.write(lambda db: db.execute("DELETE FROM settings WHERE key = ?", (key,))))
    else:
        in_store(root, lambda store: books_part.Books(store).set_setting(key, spoilt))
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    assert turn() == {"action": "block", "message": guard.MISSION_BUDGET_UNREAD}
    assert tool() == {"action": "block", "message": guard.MISSION_BUDGET_UNREAD}
    with pytest.raises(LookupError):
        in_store(root, lambda store: MissionBooks(store).budget_reached(number))


def test_the_owner_setting_a_budget_mends_a_garbled_one(root):
    number = a_team(root, budget_usd=0.10)
    key = part("mission_books").budget_key(number)
    in_store(root, lambda store: books_part.Books(store).set_setting(key, "oops"))

    in_store(root, lambda store: MissionBooks(store).set_budget(number, 0.25))

    assert in_store(root, lambda store: MissionBooks(store).budget(number)) == 0.25


def test_a_mission_made_before_the_mark_has_none_and_runs_as_today(root, at_home, monkeypatch):
    number = a_team(root, budget_usd=None)
    spend(root, "a", cost=50.0)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_frank")

    assert in_store(root, lambda store: MissionBooks(store).budget(number)) is None
    assert turn() is None and tool() is None


def test_a_fresh_store_is_at_15_with_the_mark(root):
    assert in_store(root, lambda store: store.read("PRAGMA user_version")) == [(len(store_part._SCHEMA),)]
    columns = in_store(root, lambda store: [row[1] for row in store.read("PRAGMA table_info(missions)")])
    assert "has_budget" in columns


def test_a_store_at_14_gains_the_mark_and_its_missions_made_before_have_none(root, monkeypatch):
    with monkeypatch.context() as earlier:
        earlier.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:14])
        old = store_part.BrainStore(root / "joybot")
        workspace = old.create_workspace("Bakery")
        made = MissionBooks(old).open("Compare two suppliers", workspace.id, "teta")
        assert old.read("PRAGMA user_version") == [(14,)]
        old.close()

    def work(store):
        return (store.read("PRAGMA user_version"), MissionBooks(store).budget(made.id),
                store.read("SELECT has_budget, sentence FROM missions WHERE id = ?", (made.id,)))

    assert in_store(root, work) == ([(len(store_part._SCHEMA),)], None, [(0, "Compare two suppliers")])


def test_a_store_put_back_to_14_with_the_mark_kept_opens_at_15_and_keeps_the_mark(root):
    import sqlite3

    number = a_team(root, budget_usd=0.10)
    db = sqlite3.connect(root / "joybot" / "brain.db")
    db.execute("PRAGMA user_version = 14")
    db.commit()
    db.close()

    assert in_store(root, lambda store: store.read("PRAGMA user_version")) == [(len(store_part._SCHEMA),)]
    assert has_budget(root, number) == 1
