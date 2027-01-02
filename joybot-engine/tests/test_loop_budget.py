"""A Loop's Budget per run, the fourth kind of Budget (stage 5, phase 6): the rule in `budget.py`, how
`loops.py` counts a run, and the guard refusing every call of a run that reached it, with one note.
The Company's, an Agent's and a Mission's Budgets still hold beside it."""

from __future__ import annotations

import sys
import types

import pytest
from conftest import part

budget = part("budget")
guard = part("guard")
loops = part("loops")
BrainStore = part("store").BrainStore
Books = part("books").Books
Inbox = part("inbox").Inbox


# ── the rule ─────────────────────────────────────────────────────────────────


def test_a_loop_s_default_budget_per_run_is_fifty_cents():
    assert budget.DEFAULT_LOOP == 0.50


def test_a_run_below_its_budget_is_not_reached():
    assert budget.loop_reached(0.50, 0.30, 0) is None


def test_a_run_at_its_budget_has_reached_it():
    found = budget.loop_reached(0.50, 0.50, 0)
    assert found == budget.Reached("loop", 0.50, 0.50)


def test_a_run_on_the_plan_counts_five_cents_a_run():
    assert budget.loop_reached(0.50, 0.0, 9) is None
    assert budget.loop_reached(0.50, 0.0, 10) == budget.Reached("loop", 0.50, 0.50)
    assert budget.loop_reached(0.50, 0.40, 2) == budget.Reached("loop", 0.50, 0.50)


def test_a_loop_with_no_budget_of_its_own_is_held_to_the_default():
    """No Loop runs with no limit: a Budget that is not set is the default."""
    assert budget.loop_reached(None, 0.50, 0) == budget.Reached("loop", 0.50, 0.50)


def test_the_words_name_the_loop_s_budget_per_run():
    words = budget.pause_message(budget.Reached("loop", 0.50, 0.52))
    assert "Loop" in words and "$0.50" in words and "$0.52" in words
    assert "Do not call any more tools" in budget.tool_refusal(budget.Reached("loop", 0.50, 0.52))


# ── the guard, in a Loop's run ───────────────────────────────────────────────

RUN = loops.Run(key="exec-1", job_id="job1", job_name="Monday sales summary", known=True)


@pytest.fixture(autouse=True)
def fresh_program(monkeypatch):
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    fake = types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text)
    monkeypatch.setitem(sys.modules, "agent.redact", fake)


@pytest.fixture
def mutoni(root, monkeypatch):
    home = root / "profiles" / "mutoni"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    return home


@pytest.fixture
def in_run(monkeypatch):
    """This program runs the Loop's run RUN."""
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    return RUN


def spend(root, *, cost, session="run-s1", call="c1", agent="mutoni", billing=None, provider="openrouter", kind="turn"):
    store = BrainStore(root / "joybot")
    try:
        Books(store).record_spend(call_id=call, agent=agent, kind=kind, model="m", provider=provider, tokens={},
                                  cost_usd=cost, billing=billing, session_id=session)
    finally:
        store.close()


def read(root, work):
    store = BrainStore(root / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def ask(tool="read_file", args=None, call="t1", session="run-s1"):
    return guard.before_tool(tool_name=tool, args=args or {"path": "notes.txt"}, tool_call_id=call, session_id=session)


def notes(root):
    return list(read(root, lambda store: Inbox(store).look(today_from="2000-01-01T00:00:00Z").for_your_info.items))


def test_a_run_below_its_budget_runs(root, mutoni, in_run):
    spend(root, cost=0.20)
    assert ask() is None


def test_a_run_at_its_budget_is_refused_and_noted_once(root, mutoni, in_run):
    spend(root, cost=0.50)
    first = ask(call="t1")
    assert first["action"] == "block"
    assert "Loop" in first["message"] and "$0.50" in first["message"]
    again = ask(call="t2")
    assert again["action"] == "block"
    found = notes(root)
    assert len(found) == 1
    assert found[0].agent == "mutoni" and "Monday sales summary" in found[0].line


def test_a_loop_s_own_budget_is_its_row_s(root, mutoni, in_run):
    read(root, lambda store: loops.Loops(store).keep(agent="mutoni", job_id="job1", budget=1.00))
    spend(root, cost=0.60)
    assert ask() is None
    spend(root, cost=0.40, call="c2")
    assert ask(call="t2")["action"] == "block"


def test_a_job_with_no_loop_s_row_runs_under_the_default_budget(root, mutoni, in_run):
    """A job an Agent made after a yes, or one made on the engine's own schedules page."""
    spend(root, cost=0.49)
    assert ask() is None
    spend(root, cost=0.01, call="c2")
    assert ask(call="t2")["action"] == "block"


def test_a_run_counts_every_conversation_it_used(root, mutoni, in_run):
    """The engine can give a run a new conversation id when it compresses: both are the run's."""
    spend(root, cost=0.30, session="run-s1")
    assert ask(session="run-s1") is None
    spend(root, cost=0.30, session="run-s2", call="c2")
    assert ask(session="run-s2", call="t2")["action"] == "block"


def test_another_run_of_the_same_loop_starts_from_nothing(root, mutoni, monkeypatch):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    spend(root, cost=0.50)
    assert ask()["action"] == "block"
    later = loops.Run(key="exec-2", job_id="job1", job_name="Monday sales summary", known=True)
    monkeypatch.setattr(loops, "current_run", lambda session_id: later)
    assert ask(session="run-s9", call="t9") is None


def test_a_run_on_the_plan_counts_five_cents_a_run(root, mutoni, in_run):
    for number in range(10):
        spend(root, cost=None, billing="on_plan", provider="openai", call=f"p{number}")
    assert ask()["action"] == "block"


def test_a_run_s_unpriced_call_is_never_free(root, mutoni, in_run):
    for number in range(10):
        spend(root, cost=None, call=f"u{number}")
    assert ask()["action"] == "block"


def test_a_run_on_a_free_model_stops_somewhere_too(root, mutoni, in_run):
    for number in range(9):
        spend(root, cost=0.0, call=f"f{number}")
    assert ask() is None
    spend(root, cost=0.0, call="f9")
    assert ask()["action"] == "block"


def test_outside_a_loop_s_run_the_loop_budget_does_not_count(root, mutoni, monkeypatch):
    monkeypatch.setattr(loops, "current_run", lambda session_id: None)
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    spend(root, cost=0.90)
    assert ask() is None


def test_a_run_whose_books_cannot_be_read_is_refused(root, mutoni, in_run, monkeypatch):
    """Fail closed: a run that cannot be counted does not run on."""
    def broken(self, run, session_id):
        raise OSError("disk")
    monkeypatch.setattr(loops.Loops, "run_spent", broken)
    assert ask()["action"] == "block"


def test_the_company_s_budget_still_holds_in_a_loop_s_run(root, mutoni, in_run):
    read(root, lambda store: Books(store).set_setting(budget.COMPANY_KEY, "1.00"))
    read(root, lambda store: loops.Loops(store).keep(agent="mutoni", job_id="job1", budget=5.00))
    spend(root, cost=1.00, session="elsewhere", agent="ganza")
    answer = ask()
    assert answer["action"] == "block" and "Company" in answer["message"]


def test_an_agent_s_budget_still_holds_in_a_loop_s_run(root, mutoni, in_run):
    read(root, lambda store: loops.Loops(store).keep(agent="mutoni", job_id="job1", budget=5.00))
    spend(root, cost=1.00, session="elsewhere")
    answer = ask()
    assert answer["action"] == "block" and "My Budget for today" in answer["message"]


def test_a_mission_s_budget_is_untouched_by_the_loop_kind():
    assert budget.mission_reached(2.00, 1.99, 0) is None
    assert budget.mission_reached(2.00, 2.00, 0) == budget.Reached("mission", 2.00, 2.00)


def test_the_guard_runs_the_loop_check_after_phase_three_s():
    actions = part("actions")
    assert guard.RULES[0] is actions.check
    assert loops.check in guard.RULES


# ── send back 1 (review 154) ─────────────────────────────────────────────────


def test_a_child_s_spending_counts_against_the_run_it_was_handed_from(root, mutoni, monkeypatch):
    monkeypatch.undo()
    monkeypatch.setattr(guard, "_home", lambda: mutoni)
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.setitem(sys.modules, "agent.redact", types.SimpleNamespace(redact_sensitive_text=lambda t, **_: t))
    from agent.delegation_context import delegated_child_context
    from cron.execution_identity import enter_cron_execution, exit_cron_execution

    token = enter_cron_execution({"id": "job1", "name": "Monday sales summary"}, "exec-9", {"source": "builtin"})
    try:
        spend(root, cost=0.30, session="run-s1")
        assert ask(session="run-s1") is None
        with delegated_child_context("child-s"):
            spend(root, cost=0.30, session="child-s", call="c2")
            answer = ask(session="child-s", call="t2")
    finally:
        exit_cron_execution(token)
    assert answer["action"] == "block" and "Loop" in answer["message"]


def test_a_plugin_s_action_in_a_run_at_its_budget_is_refused(root, mutoni, in_run, monkeypatch):
    plugin_door = part("plugin_door")
    judged = []
    monkeypatch.setattr(guard.plugin_door, "judge", lambda *a, **k: judged.append(1))
    spend(root, cost=0.50)
    answer = ask(tool=plugin_door.USE_TOOL, args={"plugin": "p", "action": "post"})
    assert answer["action"] == "block" and "Loop" in answer["message"]
    assert judged == []


def test_a_session_whose_run_cannot_be_read_is_held_to_the_default_budget(root, mutoni, monkeypatch):
    """What failing closed costs an ordinary Session while the engine's names cannot be read: its conversation
    is counted as a run of an unknown job, at the default Budget per run."""
    unread = loops.Run(key="session:run-s1", job_id="", job_name="", known=False, unread=True)
    monkeypatch.setattr(loops, "current_run", lambda session_id: unread)
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    spend(root, cost=0.49)
    assert ask() is None
    spend(root, cost=0.01, call="c2")
    assert ask(call="t2")["action"] == "block"
