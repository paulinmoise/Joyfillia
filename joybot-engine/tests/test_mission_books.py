"""Missions, their Tasks and what they cost, on the shared store; and the Boss handing over a Plan.

The task board is stood in for here: `test_board.py` runs the real one."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from conftest import part

store_part = part("store")
books_part = part("books")
missions = part("missions")
mission_books = part("mission_books")
MissionBooks = mission_books.MissionBooks

EVER = "2000-01-01T00:00:00Z"


class Clock:
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        self.at = "2026-11-17T09:00:00Z"

    def __call__(self) -> str:
        return self.at


class FakeBoard:
    """Stands in for the task board: says which Tasks it was asked to make, and to take away."""

    def __init__(self, *, reachable: bool = True) -> None:
        self.reachable = reachable
        self.created: list[dict] = []
        self.stopped: list[list[str]] = []
        self.stopped_missions: list[int | None] = []

    def create(self, plan, *, mission_id, lead, lead_session, model, earlier=(), earlier_folders=()):
        if not self.reachable:
            return None
        ids = [f"t_{mission_id}_{len(self.created)}_{n}" for n in range(1, len(plan.tasks) + 2)]
        self.created.append(
            {"plan": plan, "mission_id": mission_id, "lead": lead, "lead_session": lead_session, "model": model,
             "ids": ids, "earlier": list(earlier)}
        )
        return ids

    def stop(self, board_ids, mission_id=None):
        self.stopped.append(list(board_ids))
        self.stopped_missions.append(mission_id)
        return len(self.stopped[-1])


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def store(root: Path):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def bakery(store):
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    return workspace


@pytest.fixture
def books(store, clock) -> MissionBooks:
    return MissionBooks(store, now=clock)


def task(title="Find three suppliers", agent="frank", **changed) -> dict:
    return {
        "title": title, "what": "Search for cake-box suppliers in Kigali.", "agent": agent,
        "finish_line": "Three suppliers with prices and a source for each.", **changed,
    }


def raw(**changed) -> dict:
    plan = {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [task(), task("Compare the prices", "shema", after=[1])],
        "reviewer": "teta",
    }
    return {**plan, **changed}


def good_plan():
    return missions.checked_plan(raw(), members={"frank", "shema", "teta"}, lead="default", workspace="Bakery")


def opened(books, bakery, *, lead="default", model=""):
    return books.open("Compare two cake-box suppliers and recommend one", bakery.id, lead, model)


def spend(store, call_id, *, cost=None, billing=None, agent="frank", session="", task="", at="2026-11-17T09:00:30Z"):
    books_part.Books(store, now=lambda: at).record_spend(
        call_id=call_id, agent=agent, kind="turn", model="m", provider="p", tokens={}, cost_usd=cost,
        billing=billing, session_id=session, task=task,
    )


# ── opening a Mission ────────────────────────────────────────────────────────


def test_a_mission_starts_in_planning_with_what_the_owner_said(books, bakery):
    mission = opened(books, bakery, model="z-ai/glm-5.3-flash")

    assert mission.id == 1
    assert (mission.sentence, mission.workspace_id, mission.lead) == (
        "Compare two cake-box suppliers and recommend one", bakery.id, "default",
    )
    assert (mission.state, mission.model, mission.started_at) == ("planning", "z-ai/glm-5.3-flash", "2026-11-17T09:00:00Z")
    assert (mission.finish_line, mission.reviewer, mission.planned_at, mission.ended_at, mission.owners_call) == (
        "", "", None, None, None,
    )
    assert books.get(1) == mission and books.tasks(1) == []
    assert books.get(2) is None


def test_missions_are_numbered_one_after_another(books, bakery):
    assert [opened(books, bakery).id for _ in range(3)] == [1, 2, 3]


@pytest.mark.parametrize("sentence", ["", "   ", None, 7, "x" * 2001])
def test_a_mission_needs_its_sentence(books, bakery, sentence):
    with pytest.raises(ValueError, match="A Mission is stated in 1 to 2,000 characters."):
        books.open(sentence, bakery.id, "default", "")


def test_a_mission_belongs_to_a_workspace_that_exists(books, bakery):
    with pytest.raises(LookupError, match="There is no Workspace 99."):
        books.open("Do the thing", 99, "default", "")


@pytest.mark.parametrize("model", ["a\nb", "x" * 201, 5])
def test_a_model_that_makes_no_sense_is_refused(books, bakery, model):
    with pytest.raises(ValueError, match="A model is named in one line"):
        books.open("Do the thing", bakery.id, "default", model)


def test_a_mission_needs_a_lead(books, bakery):
    with pytest.raises(ValueError, match="A Mission needs a Boss."):
        books.open("Do the thing", bakery.id, " ", "")


# ── a Plan is kept ───────────────────────────────────────────────────────────


def test_an_accepted_plan_is_kept_task_by_task_with_the_review_last(books, bakery, clock):
    mission = opened(books, bakery)
    clock.at = "2026-11-17T09:02:00Z"

    planned = books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"], lead_session="lead-1")

    assert (planned.state, planned.finish_line, planned.reviewer) == (
        "working", "A one-page recommendation with sources.", "teta",
    )
    assert (planned.planned_at, planned.lead_session, planned.started_at) == (
        "2026-11-17T09:02:00Z", "lead-1", "2026-11-17T09:00:00Z",
    )
    kept = books.tasks(mission.id)
    assert [(t.position, t.board_id, t.title, t.agent, t.kind, t.after) for t in kept] == [
        (1, "t_a", "Find three suppliers", "frank", "task", ()),
        (2, "t_b", "Compare the prices", "shema", "task", (1,)),
        (3, "t_r", "Review", "teta", "review", (1, 2)),
    ]
    assert kept[0].what == "Search for cake-box suppliers in Kigali."
    assert kept[0].finish_line == "Three suppliers with prices and a source for each."
    assert kept[2].finish_line == "A one-page recommendation with sources."
    assert (kept[0].paused_for, kept[0].paused_at) == (None, None)


def test_a_mission_takes_one_plan(books, bakery):
    mission = opened(books, bakery)
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"])

    with pytest.raises(mission_books.AlreadyPlanned):
        books.accept_plan(mission.id, good_plan(), ["t_x", "t_y", "t_z"])

    assert [t.board_id for t in books.tasks(mission.id)] == ["t_a", "t_b", "t_r"]


def test_a_plan_is_kept_whole_or_not_at_all(books, bakery):
    mission = opened(books, bakery)

    with pytest.raises(ValueError):
        books.accept_plan(mission.id, good_plan(), ["t_a", "t_b"])  # one Task of the board is missing
    with pytest.raises(ValueError):
        books.accept_plan(mission.id, good_plan(), ["t_a", "t_a", "t_r"])  # the same Task twice

    assert books.get(mission.id).state == "planning" and books.tasks(mission.id) == []


def test_a_plan_for_a_mission_that_is_not_there_is_refused(books):
    with pytest.raises(LookupError, match="There is no Mission 7."):
        books.accept_plan(7, good_plan(), ["t_a", "t_b", "t_r"])


def test_a_task_of_the_board_leads_back_to_its_mission(books, bakery):
    mission = opened(books, bakery)
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"])

    assert books.mission_of("t_b").id == mission.id
    assert books.mission_of("t_other") is None and books.mission_of("") is None


# ── states ───────────────────────────────────────────────────────────────────


def test_a_state_is_kept_and_a_finished_mission_gets_its_end(books, bakery, clock):
    mission = opened(books, bakery)
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"])

    assert books.set_state(mission.id, "in_review").state == "in_review"
    assert books.get(mission.id).ended_at is None
    clock.at = "2026-11-17T10:00:00Z"
    stopped = books.set_state(mission.id, "stopped")

    assert (stopped.state, stopped.ended_at) == ("stopped", "2026-11-17T10:00:00Z")


def test_a_finished_mission_does_not_come_back_to_life(books, bakery, clock):
    mission = opened(books, bakery)
    books.set_state(mission.id, "stopped")
    clock.at = "2026-11-18T10:00:00Z"

    again = books.set_state(mission.id, "working")

    assert (again.state, again.ended_at) == ("stopped", "2026-11-17T09:00:00Z")


def test_a_state_nobody_knows_is_refused(books, bakery):
    mission = opened(books, bakery)

    with pytest.raises(ValueError):
        books.set_state(mission.id, "paused")
    with pytest.raises(LookupError):
        books.set_state(99, "working")


def test_the_owner_decides_only_what_is_theirs_to_decide(books, bakery, clock):
    mission = opened(books, bakery)
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"])

    with pytest.raises(mission_books.NotYours) as early:
        books.owners_call(mission.id, "accepted")
    assert early.value.state == "working" and books.get(mission.id).owners_call is None

    books.set_state(mission.id, "for_owner")
    clock.at = "2026-11-17T11:00:00Z"
    accepted = books.owners_call(mission.id, "accepted")

    assert (accepted.state, accepted.owners_call, accepted.ended_at) == ("accepted", "accepted", "2026-11-17T11:00:00Z")
    with pytest.raises(mission_books.NotYours):
        books.owners_call(mission.id, "sent_back")


def test_a_mission_sent_back_is_not_finished(books, bakery):
    mission = opened(books, bakery)
    books.set_state(mission.id, "for_owner")

    sent_back = books.owners_call(mission.id, "sent_back")

    assert (sent_back.state, sent_back.owners_call, sent_back.ended_at) == ("sent_back", "sent_back", None)
    with pytest.raises(ValueError):
        books.owners_call(mission.id, "shrugged")


# ── the list ─────────────────────────────────────────────────────────────────


def test_the_list_has_what_is_not_finished_first_then_what_finished_since(books, bakery, clock):
    old, done_today, working, done_before = (opened(books, bakery) for _ in range(4))
    clock.at = "2026-11-10T08:00:00Z"
    books.set_state(done_before.id, "stopped")
    clock.at = "2026-11-17T12:00:00Z"
    books.set_state(done_today.id, "stopped")

    listed = books.list(finished_since="2026-11-17T00:00:00Z")

    assert [m.id for m in listed] == [working.id, old.id, done_today.id]
    assert [m.id for m in books.list()] == [working.id, old.id]
    assert [m.id for m in books.list(limit=1, finished_since=EVER)] == [working.id]


def test_a_mission_of_another_day_is_still_listed_while_it_is_not_finished(books, bakery, clock):
    clock.at = "2026-11-01T08:00:00Z"
    mission = opened(books, bakery)
    books.set_state(mission.id, "failed")
    clock.at = "2026-11-17T08:00:00Z"

    assert [m.id for m in books.list(finished_since="2026-11-17T00:00:00Z")] == [mission.id]


# ── what a Mission cost ──────────────────────────────────────────────────────


def test_a_mission_costs_what_its_tasks_and_the_leads_planning_cost(books, bakery, store, clock):
    mission = opened(books, bakery)                                    # 09:00:00
    clock.at = "2026-11-17T09:02:00Z"
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"], lead_session="lead-1")

    spend(store, "plan-1", cost=0.03, agent="default", session="lead-1", at="2026-11-17T09:01:50Z")
    spend(store, "plan-2", cost=0.01, agent="default", session="lead-1", at="2026-11-17T09:02:20Z")  # its closing words
    spend(store, "task-a", cost=0.10, agent="frank", session="w1", task="t_a", at="2026-11-17T09:05:00Z")
    spend(store, "task-b", billing="on_plan", agent="shema", session="w2", task="t_b", at="2026-11-17T09:06:00Z")
    spend(store, "review", agent="teta", session="w3", task="t_r", at="2026-11-17T09:09:00Z")
    # Not this Mission's: the Boss's talk before and long after, another Task, another conversation.
    spend(store, "before", cost=5.0, agent="default", session="lead-1", at="2026-11-17T08:59:00Z")
    spend(store, "later", cost=5.0, agent="default", session="lead-1", at="2026-11-17T09:30:00Z")
    spend(store, "other-task", cost=5.0, agent="frank", session="w9", task="t_zzz", at="2026-11-17T09:05:00Z")
    spend(store, "chat", cost=5.0, agent="frank", session="s1", at="2026-11-17T09:05:00Z")

    cost = books.cost(mission.id)

    assert cost.company == pytest.approx(0.14)
    assert cost.by_agent == {"default": pytest.approx(0.04), "frank": pytest.approx(0.10)}
    assert (cost.on_plan_calls, cost.unpriced_calls, cost.unpriced_models) == (1, 1, ("m",))


def test_while_the_lead_still_plans_its_calls_since_the_mission_started_are_counted(books, bakery, store):
    mission = opened(books, bakery)
    books.note_refusal(mission.id, "A Plan has 2 to 6 Tasks. This one has 1.", lead_session="lead-1")
    spend(store, "try-1", cost=0.02, agent="default", session="lead-1", at="2026-11-17T09:01:00Z")
    spend(store, "try-2", cost=0.02, agent="default", session="lead-1", at="2026-11-17T12:00:00Z")

    assert books.cost(mission.id).company == pytest.approx(0.04)


def test_a_mission_nobody_worked_on_cost_nothing_and_a_missing_one_has_no_cost(books, bakery, store):
    mission = opened(books, bakery)
    spend(store, "chat", cost=5.0, agent="default", session="", at="2026-11-17T09:01:00Z")

    cost = books.cost(mission.id)

    assert (cost.company, cost.by_agent, cost.on_plan_calls, cost.unpriced_calls) == (0.0, {}, 0, 0)
    with pytest.raises(LookupError):
        books.cost(99)


def test_a_call_made_inside_a_task_is_kept_with_that_task(store):
    spend(store, "c1", cost=0.02, task="t_a")
    spend(store, "c2", cost=0.03)

    assert store.read("SELECT call_id, task FROM spend ORDER BY call_id") == [("c1", "t_a"), ("c2", "")]


def test_a_store_from_before_missions_gains_them_and_keeps_its_books(root: Path):
    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db")
    for step in store_part._SCHEMA[:6]:
        for statement in step:
            old.execute(statement)
    old.execute("PRAGMA user_version = 6")
    old.execute(
        "INSERT INTO spend (call_id, agent, at, kind, model, provider, input_tokens, output_tokens,"
        " cache_read_tokens, cache_write_tokens, cost_usd, billing, session_id)"
        " VALUES ('old', 'frank', '2026-11-16T09:00:00Z', 'turn', 'm', 'p', 0, 0, 0, 0, 0.04, 'priced', 's1')"
    )
    old.commit()
    old.close()

    store = store_part.BrainStore(folder)
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)] and len(store_part._SCHEMA) >= 7
        assert books_part.Books(store).spent(since=EVER).company == 0.04
        assert store.read("SELECT task FROM spend") == [("",)]
        workspace = store.create_workspace("Bakery")
        assert MissionBooks(store).open("Do the thing", workspace.id, "default", "").id == 1
    finally:
        store.close()


# ── a Task held back ─────────────────────────────────────────────────────────


def test_a_task_held_back_is_noted_against_it_and_the_note_can_be_taken_away(books, bakery, clock):
    mission = opened(books, bakery)
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"])
    clock.at = "2026-11-17T09:30:00Z"

    assert books.note_pause("t_b", "budget") is True
    assert books.note_pause("t_not_a_missions", "budget") is False

    held = {t.board_id: (t.paused_for, t.paused_at) for t in books.tasks(mission.id)}
    assert held == {"t_a": (None, None), "t_b": ("budget", "2026-11-17T09:30:00Z"), "t_r": (None, None)}
    assert books.clear_pause("t_b") is True and books.clear_pause("t_b") is False
    assert books.tasks(mission.id)[1].paused_for is None


def test_a_reason_to_hold_a_task_back_that_nobody_knows_is_refused(books, bakery):
    mission = opened(books, bakery)
    books.accept_plan(mission.id, good_plan(), ["t_a", "t_b", "t_r"])

    with pytest.raises(ValueError):
        books.note_pause("t_a", "weather")


# ── the Boss hands over the Plan ─────────────────────────────────────────────


def hand_over(books, mission_id, plan, board, *, agent="default", session="lead-1"):
    return books.hand_over(mission_id, plan, agent=agent, session=session, board=board)


def test_a_good_plan_becomes_the_missions_tasks(books, bakery):
    mission, board = opened(books, bakery, model="strong/model"), FakeBoard()

    answer = hand_over(books, mission.id, raw(), board)

    assert (answer.ok, answer.words) == (
        True, "The Plan is accepted and its Tasks are on the board. You will be told when they are done.",
    )
    [made] = board.created
    assert (made["mission_id"], made["lead"], made["lead_session"], made["model"]) == (1, "default", "lead-1", "strong/model")
    assert made["plan"] == good_plan()
    assert [t.board_id for t in books.tasks(mission.id)] == made["ids"]
    assert (books.get(mission.id).state, books.get(mission.id).lead_session) == ("working", "lead-1")


WRONG_IN_SHAPE = [
    (raw(tasks=[task(agent="ganza"), task("Compare", "shema")]), "ganza is not a Member of Bakery. Members: frank, shema, teta."),
    (raw(tasks=[task(agent="nobody-at-all"), task("Compare", "shema")]),
     "nobody-at-all is not a Member of Bakery. Members: frank, shema, teta."),
    (raw(reviewer="shema"), "shema has a Task in this Plan, so it cannot do the Review. Name a reviewer that has no Task."),
    (raw(tasks=[task(), task("Compare the prices", "shema", after=[2])]),
     'Task 2 ("Compare the prices") waits for itself. A Task can only come after earlier Tasks.'),
    (raw(tasks=[task(after=[2]), task("Compare the prices", "shema", after=[1])]),
     'Task 1 ("Find three suppliers") cannot come after Task 2. A Task can only come after earlier Tasks.'),
    (raw(tasks=[]), "A Plan has 2 to 6 Tasks. This one has none."),
    (raw(tasks=[task(f"Step {n}") for n in range(40)]), "A Plan has 2 to 6 Tasks. This one has 40."),
    (raw(tasks=[task(), task("Compare the prices", "shema", finish_line=" ")]),
     'Task 2 ("Compare the prices") needs a finish line of 1 to 2,000 characters.'),
    (raw(finish_line=""), "The Mission needs a finish line: 1 to 2,000 characters that say when it is done."),
]


@pytest.mark.parametrize(("plan", "reason"), WRONG_IN_SHAPE)
def test_a_plan_that_is_wrong_in_shape_starts_nothing_and_the_lead_is_told_why(books, bakery, plan, reason):
    mission, board = opened(books, bakery), FakeBoard()

    answer = hand_over(books, mission.id, plan, board)

    assert (answer.ok, answer.words) == (False, reason)
    assert board.created == [] and books.tasks(mission.id) == []
    kept = books.get(mission.id)
    assert (kept.state, kept.plan_refusal, kept.lead_session) == ("planning", reason, "lead-1")


def test_a_refused_plan_can_be_corrected_and_the_refusal_is_then_forgotten(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()
    hand_over(books, mission.id, raw(reviewer="shema"), board)

    assert hand_over(books, mission.id, raw(), board).ok is True
    assert books.get(mission.id).plan_refusal == "" and len(board.created) == 1


def test_the_same_plan_sent_twice_makes_one_set_of_tasks(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()
    hand_over(books, mission.id, raw(), board)

    again = hand_over(books, mission.id, raw(), board)

    assert (again.ok, again.words) == (True, "This Mission already has its Plan.")
    assert len(board.created) == 1 and len(books.tasks(mission.id)) == 3


def test_an_agent_that_is_not_the_lead_cannot_plan_the_mission(books, bakery):
    mission, board = opened(books, bakery, lead="frank"), FakeBoard()

    answer = hand_over(books, mission.id, raw(tasks=[task(agent="shema"), task("Compare", "shema")]), board, agent="shema")

    assert (answer.ok, answer.words) == (False, "Only the Boss of Mission 1 hands over its Plan. You are not its Boss.")
    assert board.created == [] and books.get(mission.id).state == "planning"
    assert books.get(mission.id).lead_session == ""


@pytest.mark.parametrize("number", [99, None, "the bakery one", True, 0, -1])
def test_a_plan_for_no_mission_is_refused_in_words(books, bakery, number):
    opened(books, bakery)
    board = FakeBoard()

    answer = hand_over(books, number, raw(), board)

    assert answer.ok is False and board.created == []
    assert answer.words == (
        "There is no Mission 99." if number == 99 else "Say which Mission the Plan is for, with the number JoyBot gave you."
    )


def test_a_plan_is_not_started_when_the_task_board_cannot_be_reached_and_the_lead_is_told_so(books, bakery):
    mission = opened(books, bakery)
    told = (
        "The task board cannot be reached, so the Plan was not started and nothing was created. "
        "Tell the Owner. Do not do the Tasks yourself."
    )

    for board in (FakeBoard(reachable=False), None):
        answer = hand_over(books, mission.id, raw(), board)
        assert (answer.ok, answer.words) == (False, told)

    assert books.get(mission.id).state == "planning" and books.tasks(mission.id) == []


def test_a_board_that_breaks_is_a_board_that_cannot_be_reached(books, bakery):
    mission = opened(books, bakery)

    class Broken(FakeBoard):
        def create(self, plan, **_):
            raise RuntimeError("the board moved")

    answer = hand_over(books, mission.id, raw(), Broken())

    assert answer.ok is False and answer.words.startswith("The task board cannot be reached")
    assert books.get(mission.id).state == "planning"


@pytest.mark.parametrize("ids", [["t_only_one"], [], ["t_a", "", "t_r"], ["t_a", "t_b", 7], "t_a"])
def test_a_board_that_made_the_wrong_tasks_has_them_taken_away_again(books, bakery, ids):
    mission = opened(books, bakery)

    class Odd(FakeBoard):
        def create(self, plan, **_):
            return ids

    board = Odd()
    answer = hand_over(books, mission.id, raw(), board)

    assert answer.ok is False and answer.words.startswith("The task board cannot be reached")
    assert books.get(mission.id).state == "planning" and books.tasks(mission.id) == []
    assert board.stopped == ([[i for i in ids if isinstance(i, str) and i]] if isinstance(ids, list) and ids else [])


def test_tasks_whose_plan_could_not_be_kept_are_taken_off_the_board_again(books, bakery, monkeypatch):
    mission, board = opened(books, bakery), FakeBoard()

    def broken(*_args, **_kwargs):
        raise sqlite3.OperationalError("disk is full")

    monkeypatch.setattr(books, "_keep_plan", broken)
    answer = hand_over(books, mission.id, raw(), board)

    assert answer.ok is False and answer.words.startswith("The task board cannot be reached")
    assert board.stopped == [board.created[0]["ids"]]
    assert books.get(mission.id).state == "planning" and books.tasks(mission.id) == []


def test_a_stopped_mission_takes_no_plan(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()
    books.set_state(mission.id, "stopped")

    answer = hand_over(books, mission.id, raw(), board)

    assert (answer.ok, answer.words) == (False, "Mission 1 was stopped by the Owner. It takes no Plan.")
    assert board.created == []


def test_a_mission_whose_workspace_is_gone_takes_no_plan(books, bakery, store):
    mission, board = opened(books, bakery), FakeBoard()
    store.write(lambda db: db.execute("DELETE FROM workspaces"))

    answer = hand_over(books, mission.id, raw(), board)

    assert (answer.ok, answer.words) == (False, "The Workspace of Mission 1 is gone, so it cannot be planned. Tell the Owner.")
    assert board.created == []


def test_two_plans_at_the_same_moment_make_one_set_of_tasks(root: Path, bakery, store):
    """Two programs hand the same Mission's Plan over at once: the store lets one through at a time."""
    import threading

    mission = MissionBooks(store).open("Do the thing", bakery.id, "default", "")
    board, answers, go = FakeBoard(), [], threading.Barrier(2)

    def one() -> None:
        own = store_part.BrainStore(root / "joybot")
        try:
            go.wait()
            answers.append(MissionBooks(own).hand_over(mission.id, raw(), agent="default", session="s", board=board).words)
        finally:
            own.close()

    threads = [threading.Thread(target=one) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(answers) == [
        "The Plan is accepted and its Tasks are on the board. You will be told when they are done.",
        "This Mission already has its Plan.",
    ]
    assert len(board.created) == 1 and len(MissionBooks(store).tasks(mission.id)) == 3


# ── a Boss whose Plan keeps being refused ────────────────────────────────────

BAD = raw(reviewer="shema")
REASON = "shema has a Task in this Plan, so it cannot do the Review. Name a reviewer that has no Task."
LAST_TRY = " That was the fifth Plan refused for this Mission. Stop now: hand over no other Plan, and tell the Owner what is unclear."
NO_MORE = "Five Plans for Mission 1 were refused, so it takes no more. Do not try again. Tell the Owner what is unclear."


def test_a_lead_whose_plan_keeps_being_refused_is_stopped_at_the_fifth(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()

    first_four = [hand_over(books, mission.id, BAD, board).words for _ in range(4)]
    fifth = hand_over(books, mission.id, BAD, board)

    assert first_four == [REASON] * 4
    assert (fifth.ok, fifth.words) == (False, REASON + LAST_TRY)
    kept = books.get(mission.id)
    assert (kept.state, kept.plan_refusals, kept.plan_refusal) == ("planning", 5, REASON)


def test_after_five_refusals_not_even_a_good_plan_is_taken_and_nothing_more_is_checked(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()
    for _ in range(5):
        hand_over(books, mission.id, BAD, board)

    again = hand_over(books, mission.id, raw(), board)
    and_again = hand_over(books, mission.id, {"tasks": "nonsense"}, board)

    assert (again.ok, again.words) == (False, NO_MORE) and and_again.words == NO_MORE
    assert board.created == [] and books.get(mission.id).plan_refusals == 5
    assert books.get(mission.id).plan_refusal == REASON           # the page keeps the last real reason


def test_a_plan_corrected_before_the_fifth_refusal_is_accepted(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()
    for _ in range(4):
        hand_over(books, mission.id, BAD, board)

    assert hand_over(books, mission.id, raw(), board).ok is True
    assert (books.get(mission.id).state, books.get(mission.id).plan_refusals) == ("working", 4)


def test_only_a_plan_that_broke_a_rule_counts_as_refused(books, bakery):
    mission = opened(books, bakery)
    for _ in range(6):
        hand_over(books, mission.id, raw(), FakeBoard(reachable=False))      # the board was away: not the Boss's doing
        hand_over(books, mission.id, raw(), FakeBoard(), agent="frank")       # not the Boss

    assert books.get(mission.id).plan_refusals == 0
    assert hand_over(books, mission.id, raw(), FakeBoard()).ok is True


def test_a_mission_from_before_refusals_were_counted_starts_at_none(root: Path):
    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db")
    for step in store_part._SCHEMA[:7]:
        for statement in step:
            old.execute(statement)
    old.execute("PRAGMA user_version = 7")
    old.execute("INSERT INTO workspaces (name, created_at) VALUES ('Bakery', '2026-11-16T09:00:00Z')")
    old.execute(
        "INSERT INTO missions (sentence, workspace_id, lead, state, started_at)"
        " VALUES ('Do the thing', 1, 'default', 'planning', '2026-11-16T09:00:00Z')"
    )
    old.commit()
    old.close()

    store = store_part.BrainStore(folder)
    try:
        assert MissionBooks(store).get(1).plan_refusals == 0
    finally:
        store.close()


# ── sent back: a new Plan, with the earlier Tasks kept as history ────────────

SECOND = raw(tasks=[task("Find the missing sources", "frank"), task("Rewrite the page", "shema", after=[1])])


def sent_back(books, bakery, board):
    """Mission 1, planned, done, reviewed, and sent back by the Owner."""
    mission = opened(books, bakery)
    assert hand_over(books, mission.id, raw(), board).ok
    books.set_state(mission.id, "for_owner")
    return books.owners_call(mission.id, "sent_back")


def test_a_mission_that_was_sent_back_takes_a_new_plan_and_keeps_its_earlier_tasks_as_history(books, bakery, clock):
    board = FakeBoard()
    mission = sent_back(books, bakery, board)
    first_round = [t.board_id for t in books.tasks(mission.id)]
    assert (mission.state, mission.round) == ("sent_back", 1)
    clock.at = "2026-11-17T11:00:00Z"

    answer = hand_over(books, mission.id, SECOND, board)

    assert (answer.ok, answer.words) == (True, mission_books.ACCEPTED)
    again = books.get(mission.id)
    assert (again.state, again.round, again.owners_call, again.planned_at) == ("working", 2, None, "2026-11-17T11:00:00Z")
    assert [(t.position, t.title, t.kind) for t in books.tasks(mission.id)] == [
        (1, "Find the missing sources", "task"), (2, "Rewrite the page", "task"), (3, "Review", "review"),
    ]
    assert set(t.board_id for t in books.tasks(mission.id)).isdisjoint(first_round)
    # The earlier round is kept, whole, as history.
    [(number, earlier)] = books.history(mission.id)
    assert number == 1 and [t.board_id for t in earlier] == first_round
    assert [t.title for t in earlier] == ["Find three suppliers", "Compare the prices", "Review"]
    assert books.mission_of(first_round[0]).id == mission.id


def test_the_new_round_is_handed_the_earlier_tasks_to_build_on(books, bakery):
    board = FakeBoard()
    mission = sent_back(books, bakery, board)
    first_round = [t.board_id for t in books.tasks(mission.id)]

    hand_over(books, mission.id, SECOND, board)

    assert (board.created[0]["earlier"], board.created[1]["earlier"]) == ([], first_round)


def test_a_mission_with_one_round_has_no_history(books, bakery):
    mission, board = opened(books, bakery), FakeBoard()
    assert books.history(mission.id) == []
    hand_over(books, mission.id, raw(), board)

    assert books.history(mission.id) == [] and books.get(mission.id).round == 1


def test_a_new_round_gets_five_tries_of_its_own(books, bakery):
    board = FakeBoard()
    mission = opened(books, bakery)
    for _ in range(4):
        hand_over(books, mission.id, BAD, board)
    assert hand_over(books, mission.id, raw(), board).ok
    books.set_state(mission.id, "for_owner")
    books.owners_call(mission.id, "sent_back")
    assert books.get(mission.id).plan_refusals == 0

    refused = [hand_over(books, mission.id, BAD, board).words for _ in range(5)]

    assert refused[:4] == [REASON] * 4 and refused[4] == REASON + LAST_TRY
    assert (books.get(mission.id).state, books.get(mission.id).plan_refusals) == ("sent_back", 5)
    assert hand_over(books, mission.id, SECOND, board).words == NO_MORE and len(board.created) == 1
    assert len(books.tasks(mission.id)) == 3 and books.get(mission.id).round == 1      # still the first round's


def test_a_mission_can_be_sent_back_more_than_once(books, bakery):
    board = FakeBoard()
    mission = sent_back(books, bakery, board)
    hand_over(books, mission.id, SECOND, board)
    books.set_state(mission.id, "for_owner")
    books.owners_call(mission.id, "sent_back")

    assert hand_over(books, mission.id, raw(), board).ok
    assert books.get(mission.id).round == 3
    assert [number for number, _ in books.history(mission.id)] == [1, 2]


def test_a_mission_costs_what_all_its_rounds_cost(books, bakery, store):
    board = FakeBoard()
    mission = sent_back(books, bakery, board)
    first = books.tasks(mission.id)[0].board_id
    hand_over(books, mission.id, SECOND, board)
    second = books.tasks(mission.id)[0].board_id
    spend(store, "round-1", cost=0.10, task=first)
    spend(store, "round-2", cost=0.05, task=second)

    assert books.cost(mission.id).company == pytest.approx(0.15)


def test_a_store_from_before_rounds_keeps_its_tasks_as_the_first_round(root: Path):
    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db")
    for step in store_part._SCHEMA[:8]:
        for statement in step:
            old.execute(statement)
    old.execute("PRAGMA user_version = 8")
    old.execute("INSERT INTO workspaces (name, created_at) VALUES ('Bakery', '2026-11-16T09:00:00Z')")
    old.execute(
        "INSERT INTO missions (sentence, workspace_id, lead, state, started_at) VALUES ('Do it', 1, 'default', 'working', '2026-11-16T09:00:00Z')"
    )
    old.executemany(
        "INSERT INTO mission_tasks (mission_id, position, board_id, title, agent, kind, paused_for, paused_at)"
        " VALUES (1, ?, ?, ?, 'frank', ?, ?, ?)",
        [(1, "t_a", "First", "task", "budget", "2026-11-16T09:30:00Z"), (2, "t_r", "Review", "review", None, None)],
    )
    old.commit()
    old.close()

    store = store_part.BrainStore(folder)
    try:
        kept = MissionBooks(store)
        assert kept.get(1).round == 1 and kept.history(1) == []
        assert [(t.board_id, t.title, t.paused_for) for t in kept.tasks(1)] == [("t_a", "First", "budget"), ("t_r", "Review", None)]
        assert kept.mission_of("t_r").id == 1
        with pytest.raises(sqlite3.IntegrityError):
            store.write(lambda db: db.execute(
                "INSERT INTO mission_tasks (mission_id, round, position, board_id, title, agent, kind) VALUES (1, 2, 1, 't_a', 'x', 'frank', 'task')"
            ))
    finally:
        store.close()


# ── from the fresh review of Stage B ─────────────────────────────────────────


def test_a_member_whose_agent_is_gone_cannot_be_given_a_task(books, bakery):
    """A Task for an Agent that no longer exists is never started by Hermes, and would read "Ready" for ever."""
    mission, board = opened(books, bakery), FakeBoard()
    existing = {"default": "Stella", "frank": "Frank", "teta": "Teta"}             # shema was removed; its membership was not

    answer = books.hand_over(mission.id, raw(), agent="default", session="s", board=board, names=existing)

    assert (answer.ok, answer.words) == (False, "shema is not a Member of Bakery. Members: frank, teta.")
    assert board.created == []


def test_stopping_a_mission_that_has_no_plan_yet_still_clears_its_label_off_the_board(books, bakery):
    """A hand-over that broke between the board and the store leaves Tasks the store does not know."""
    mission, board = opened(books, bakery), FakeBoard()

    books.stop(mission.id, board)

    assert (board.stopped, board.stopped_missions) == ([[]], [mission.id])
