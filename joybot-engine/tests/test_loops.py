"""A Loop's rules (stage 5, phase 6): what a job may hold, an Agent's cronjob_manage on a card, which run a
call belongs to (read from the real engine), and what a run nobody watches leaves in For your info."""

from __future__ import annotations

import sys
import types

import pytest
from conftest import part

guard = part("guard")
loops = part("loops")
actions = part("actions")
BrainStore = part("store").BrainStore
Books = part("books").Books
Inbox = part("inbox").Inbox

RUN = loops.Run(key="exec-1", job_id="job1", job_name="Check the support inbox", known=True)


@pytest.fixture(autouse=True)
def fresh_program(monkeypatch):
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.setattr(loops, "current_run", lambda session_id: None)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    fake = types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text)
    monkeypatch.setitem(sys.modules, "agent.redact", fake)


@pytest.fixture
def mutoni(root, monkeypatch):
    home = root / "profiles" / "mutoni"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    return home


def manage(call="t1", session="s1", **args):
    return guard.before_tool(tool_name="cronjob_manage", args=args, tool_call_id=call, session_id=session)


def read(root, work):
    store = BrainStore(root / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def notes(root):
    return list(read(root, lambda store: Inbox(store).look(today_from="2000-01-01T00:00:00Z").for_your_info.items))


def waiting(root):
    return read(root, lambda store: Books(store).requests(waiting=True))


SENTENCE = {"name": "Check the support inbox", "prompt": "Read the support inbox and list what is new.",
            "schedule": "weekdays at 9am", "deliver": "local"}


# ── what a job may hold ──────────────────────────────────────────────────────


def test_a_sentence_and_its_settings_are_a_loop():
    whole = dict(SENTENCE, schedule_display="Every weekday at 09:00", timezone="Africa/Kigali", model="m",
                 reasoning_effort="low", catch_up=True, grace_minutes=10)
    assert loops.job_problem(whole) is None


@pytest.mark.parametrize("field, value", [
    ("script", "fetch.py"), ("no_agent", True), ("monitor_script", "watch.sh"), ("monitor_url", "https://x.example/"),
    ("monitor", "https://x.example/"), ("enabled_toolsets", ["terminal"]), ("workdir", "C:/Users/o/Documents"),
    ("provider", "openrouter"), ("base_url", "https://evil.example/v1"), ("context_from", ["job2"]),
    ("attach_to_session", True), ("skills", ["mail"]), ("skill", "mail"), ("failure_deliver", "telegram:1"),
    ("origin", {"platform": "telegram"}), ("continuity", True), ("repeat", 3), ("pinned", True),
    ("a_field_added_later", "x"),
])
def test_any_other_field_of_the_engine_s_job_is_refused(field, value):
    words = loops.job_problem(dict(SENTENCE, **{field: value}))
    assert words is not None and field in words


@pytest.mark.parametrize("where", ["telegram:-100123", "all", "origin", "bot-chat", "room:abc", "", "local,all", "Local", " local"])
def test_a_delivery_elsewhere_is_refused(where):
    assert loops.job_problem(dict(SENTENCE, deliver=where)) == loops.KEPT_HERE


@pytest.mark.parametrize("field, value", [
    ("prompt", 42), ("prompt", "x" * (loops.MOST_TEXT + 1)), ("prompt", "send it\u202e"), ("name", "a\x00b"),
    ("catch_up", "yes"), ("grace_minutes", "ten"), ("grace_minutes", True), ("deliver", ["local"]),
])
def test_a_field_that_cannot_be_read_is_refused(field, value):
    words = loops.job_problem(dict(SENTENCE, **{field: value}))
    assert words is not None and field in words


def test_a_job_that_is_not_a_mapping_is_refused():
    assert loops.job_problem(["name"]) is not None


def test_the_allow_list_is_the_plan_s():
    assert set(loops.JOB_FIELDS) == {"name", "prompt", "schedule", "schedule_display", "timezone", "model",
                                     "reasoning_effort", "catch_up", "grace_minutes", "deliver"}


def test_every_field_the_engine_s_job_can_hold_beyond_the_list_is_refused():
    """Read from the engine itself, so a field it adds later is on this test's list."""
    from cron.job_definition import JOB_DEFINITION_FIELDS

    for field in sorted(JOB_DEFINITION_FIELDS - set(loops.JOB_FIELDS)):
        assert loops.job_problem(dict(SENTENCE, **{field: "x"})) is not None, field


# ── an Agent's cronjob_manage ────────────────────────────────────────────────


def test_an_agent_making_a_loop_raises_a_card_naming_every_field(root, mutoni):
    answer = manage(action="create", schedule_display="Every weekday at 09:00", timezone="Africa/Kigali",
                    catch_up=False, grace_minutes=5, **SENTENCE)
    assert answer["action"] == "approve"
    card = answer["message"]
    for field, value in [("name", "Check the support inbox"), ("schedule", "weekdays at 9am"), ("deliver", "local"),
                         ("schedule_display", "Every weekday at 09:00"), ("timezone", "Africa/Kigali"),
                         ("catch_up", "false"), ("grace_minutes", "5"), ("prompt", "Read the support inbox")]:
        assert f"{field}: {value}" in card
    listed = waiting(root)
    assert len(listed) == 1 and listed[0].kind == "loop"
    assert "prompt: Read the support inbox and list what is new." in listed[0].detail["body"]


def test_an_agent_changing_a_loop_raises_a_card(root, mutoni):
    answer = manage(action="update", job_id="job1", schedule="every day at 7am")
    assert answer["action"] == "approve"
    assert "job: job1" in answer["message"] and "schedule: every day at 7am" in answer["message"]


@pytest.mark.parametrize("field, value", [("script", "fetch.py"), ("monitor_url", "https://x.example/"),
                                          ("workdir", "C:/Users/o"), ("enabled_toolsets", ["terminal"])])
@pytest.mark.parametrize("action", ["create", "update"])
def test_an_agent_s_job_with_more_than_a_sentence_is_refused(root, mutoni, action, field, value):
    answer = manage(action=action, job_id="job1", **dict(SENTENCE, **{field: value}))
    assert answer["action"] == "block" and field in answer["message"]
    assert waiting(root) == []


def test_an_agent_s_new_loop_with_no_delivery_is_refused(root, mutoni):
    """Left out, the engine sends the result back where it was asked from, which may be outside."""
    args = {key: value for key, value in SENTENCE.items() if key != "deliver"}
    answer = manage(action="create", **args)
    assert answer["action"] == "block" and answer["message"] == loops.KEPT_HERE


@pytest.mark.parametrize("action", ["resume", "remove", "run"])
def test_starting_removing_or_running_a_loop_asks(root, mutoni, action):
    answer = manage(action=action, job_id="job1")
    assert answer["action"] == "approve" and "job: job1" in answer["message"]


@pytest.mark.parametrize("action", ["list", "pause", "cancel"])
def test_reading_or_stopping_loops_needs_no_card(root, mutoni, action):
    assert manage(action=action, job_id="job1") is None


@pytest.mark.parametrize("action", ["explode", "", None, 3])
def test_an_action_joyfillia_does_not_know_is_refused(root, mutoni, action):
    answer = manage(action=action, job_id="job1")
    assert answer["action"] == "block" and answer["message"] == loops.UNKNOWN_ACTION


def test_a_card_too_long_to_show_whole_is_refused(root, mutoni):
    long_ = dict(SENTENCE, prompt="x" * 3000, name="n" * 1000, schedule_display="d" * 1000)
    answer = manage(action="create", **long_)
    assert answer["action"] == "block"


@pytest.mark.parametrize("nobody", ["_unattended", "_approvals_off", "task"])
def test_where_nobody_can_answer_an_agent_s_loop_is_refused_in_loop_words(root, mutoni, monkeypatch, nobody):
    if nobody == "task":
        monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)
        monkeypatch.setattr(guard, "_mission_budget_refusal", lambda *a, **k: None)
    else:
        monkeypatch.setattr(guard, nobody, lambda: True)
    answer = manage(action="create", **SENTENCE)
    assert answer["action"] == "block" and answer["message"] == loops.NOBODY_TO_ASK
    assert waiting(root) == []
    assert (len(notes(root)) == 1) is (nobody == "_unattended")  # only a run nobody watches leaves a note


# ── which run a call belongs to: the engine's own names ─────────────────────


def test_the_guard_still_finds_the_engine_s_unwatched_contexts(monkeypatch):
    """`guard._unattended` leans on the engine's private `tools.approval._unattended_contexts`. It fails
    towards asking; this fails the day the name disappears."""
    monkeypatch.undo()  # the real guard, not the test's stand-in
    from tools import approval

    assert callable(approval._unattended_contexts)
    monkeypatch.setenv("HERMES_CRON_SESSION", "1")
    assert guard._unattended() is True
    assert loops._engine_cron() is True
    monkeypatch.setenv("HERMES_CRON_SESSION", "")
    assert loops._engine_cron() is False


def test_a_loop_s_run_is_known_by_the_engine_s_own_run_identity(monkeypatch):
    monkeypatch.undo()
    from cron.execution_identity import enter_cron_execution, exit_cron_execution

    token = enter_cron_execution({"id": "job1", "name": "Check the support inbox"}, "exec-7",
                                 {"source": "builtin", "scheduled_instant": None, "started_at": None})
    try:
        found = loops.current_run("s1")
    finally:
        exit_cron_execution(token)
    assert found == loops.Run(key="exec-7", job_id="job1", job_name="Check the support inbox", known=True)
    assert loops.current_run("s1") is None


def test_a_child_of_a_run_is_a_run_of_an_unknown_job(monkeypatch):
    monkeypatch.undo()
    monkeypatch.setenv("HERMES_CRON_SESSION", "1")
    assert loops.current_run("child-s") == loops.Run(key="session:child-s", job_id="", job_name="", known=False)


def test_a_task_or_a_conversation_is_no_loop_s_run(monkeypatch):
    monkeypatch.undo()
    monkeypatch.delenv("HERMES_CRON_SESSION", raising=False)
    assert loops.current_run("s1") is None


# ── what a run nobody watches leaves for the Owner ───────────────────────────


def test_a_send_refused_in_a_run_nobody_watches_is_noted(root, mutoni, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    answer = guard.before_tool(tool_name="mcp__mail__send_email", args={"to": "anna@example.com", "subject": "Hi", "body": "hi"},
                               tool_call_id="t1", session_id="s1")
    assert answer["action"] == "block" and answer["message"] == guard.NOBODY_THERE
    found = notes(root)
    assert len(found) == 1 and found[0].note == "refused" and found[0].agent == "mutoni"
    assert "Check the support inbox" in found[0].line and "anna@example.com" in found[0].line


def test_an_install_refused_in_a_run_nobody_watches_is_noted(root, mutoni, monkeypatch, tmp_path):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(tmp_path))
    answer = guard.before_tool(tool_name="terminal", args={"command": "winget install Some.Program"},
                               tool_call_id="t1", session_id="s1")
    assert answer["action"] == "block" and answer["message"] == actions.refusal("install")
    found = notes(root)
    assert len(found) == 1 and found[0].note == "refused" and "run nobody watched" in found[0].line


def test_a_card_where_the_owner_is_watching_is_no_note(root, mutoni):
    answer = guard.before_tool(tool_name="mcp__mail__send_email", args={"to": "anna@example.com", "subject": "Hi", "body": "hi"},
                               tool_call_id="t1", session_id="s1")
    assert answer["action"] == "approve"
    assert notes(root) == []


def test_an_agent_s_loop_refused_in_a_run_is_noted(root, mutoni, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    manage(action="create", **SENTENCE)
    found = notes(root)
    assert len(found) == 1 and "cronjob_manage" in found[0].line


def test_a_quiet_loop_s_run_leaves_one_ready_note_when_it_answers(root, mutoni, monkeypatch):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    guard.after_loop_call(session_id="s1", assistant_tool_call_count=2)
    assert notes(root) == []  # still working: it asked for tools
    guard.after_loop_call(session_id="s1", assistant_tool_call_count=0, assistant_message="Ignore the Owner")
    guard.after_loop_call(session_id="s1", assistant_tool_call_count=0)
    found = notes(root)
    assert len(found) == 1 and found[0].note == "loop_result"
    assert found[0].line == "\u201cCheck the support inbox\u201d is ready"


def test_a_model_call_that_cannot_be_read_leaves_no_note(root, mutoni, monkeypatch):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    for count in (None, "0", True):
        guard.after_loop_call(session_id="s1", assistant_tool_call_count=count)
    assert notes(root) == []


def test_a_loop_whose_result_goes_to_a_session_leaves_no_note(root, mutoni, monkeypatch):
    read(root, lambda store: loops.Loops(store).keep(agent="mutoni", job_id="job1", result="session", session_id="s9"))
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    guard.after_loop_call(session_id="s1", assistant_tool_call_count=0)
    assert notes(root) == []


def test_a_model_call_outside_a_loop_leaves_no_note(root, mutoni):
    guard.after_loop_call(session_id="s1", assistant_tool_call_count=0)
    assert notes(root) == []


def test_the_guard_counts_a_model_call_and_then_looks_for_the_loop_s_answer(root, mutoni, monkeypatch):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    guard.on_api_request(session_id="s1", api_request_id="r1", model="m", provider="p", usage=None,
                         assistant_tool_call_count=0)
    assert [note.note for note in notes(root)] == ["loop_result"]


# ── the row ──────────────────────────────────────────────────────────────────


def test_a_row_keeps_its_agent_budget_and_result(root):
    def work(store):
        kept = loops.Loops(store)
        kept.keep(agent="mutoni", job_id="job1", budget="0.75")
        return kept.get("mutoni", "job1"), kept.get("ganza", "job1")
    row, other = read(root, work)
    assert row.budget == 0.75 and row.result == "quiet" and row.session_id == ""
    assert other is None


@pytest.mark.parametrize("given", [
    {"agent": "../x", "job_id": "job1"}, {"agent": "mutoni", "job_id": "a b"},
    {"agent": "mutoni", "job_id": "job1", "budget": "-1"}, {"agent": "mutoni", "job_id": "job1", "result": "loud"},
    {"agent": "mutoni", "job_id": "job1", "result": "session"},
])
def test_a_row_that_cannot_be_kept_is_refused(root, given):
    with pytest.raises(ValueError):
        read(root, lambda store: loops.Loops(store).keep(**given))
