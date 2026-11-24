"""A Loop's week (stage 5, 12b send-back 1): a schedule in plain words, how a past run ended, the planned runs
worked out step by step and capped, the day each falls on, and a quiet run that had nothing new. The rules are
`loops.py`'s; the engine's own functions are stood in for here and called for real in `test_loop_week_api.py`."""

from __future__ import annotations

import types
from datetime import UTC, datetime, timedelta

import pytest
from conftest import part

loops = part("loops")
apps = part("apps")
BrainStore = part("store").BrainStore

CANNOT = "Runs on a schedule Joyfillia cannot put in words"


# ── a schedule in plain words ───────────────────────────────────────────────


@pytest.mark.parametrize("schedule, words", [
    ({"kind": "interval", "minutes": 1}, "Every minute"),
    ({"kind": "interval", "minutes": 5}, "Every 5 minutes"),
    ({"kind": "interval", "minutes": 60}, "Every hour"),
    ({"kind": "interval", "minutes": 120}, "Every 2 hours"),
    ({"kind": "interval", "minutes": 90}, "Every 90 minutes"),
    ({"kind": "interval", "minutes": 1440}, "Every day"),
    ({"kind": "interval", "minutes": 2880}, "Every 2 days"),
    ({"kind": "cron", "expr": "0 9 * * 1-5"}, "Every weekday at 09:00"),
    ({"kind": "cron", "expr": "0 8 * * 1"}, "Every Monday at 08:00"),
    ({"kind": "cron", "expr": "0 17 * * 5"}, "Every Friday at 17:00"),
    ({"kind": "cron", "expr": "0 20 * * 0"}, "Every Sunday at 20:00"),
    ({"kind": "cron", "expr": "0 20 * * 7"}, "Every Sunday at 20:00"),
    ({"kind": "cron", "expr": "30 7 * * 1,4"}, "Every Monday and Thursday at 07:30"),
    ({"kind": "cron", "expr": "0 9 * * *"}, "Every day at 09:00"),
    ({"kind": "cron", "expr": "*/15 * * * *"}, "Every 15 minutes"),
    ({"kind": "once", "run_at": "2026-12-01T09:00:00+01:00"}, "Once, on 1 December at 09:00"),
], ids=lambda value: value if isinstance(value, str) else None)
def test_a_schedule_new_loop_can_make_is_said_in_plain_words(schedule, words):
    assert loops.schedule_words(schedule) == words


@pytest.mark.parametrize("schedule", [
    {"kind": "cron", "expr": "0 9 1 * *"},
    {"kind": "cron", "expr": "0 9 * 1 *"},
    {"kind": "cron", "expr": "99 9 * * *"},
    {"kind": "cron", "expr": "0 9 * * 1-5 extra"},
    {"kind": "cron", "expr": "0 9 * * mon"},
    {"kind": "cron", "expr": "0 9,17 * * *"},
    {"kind": "interval", "minutes": 0},
    {"kind": "interval", "minutes": True},
    {"kind": "interval"},
    {"kind": "once", "run_at": "soon"},
    {"kind": "once", "run_at": "2026-12-01T09:00:00"},
    {"kind": "something new"},
    "0 9 * * 1-5",
    None,
], ids=lambda value: str(value)[:40])
def test_any_other_schedule_is_said_to_be_one_joyfillia_cannot_put_in_words(schedule):
    assert loops.schedule_words(schedule) == CANNOT


# ── how a past run ended ────────────────────────────────────────────────────


@pytest.mark.parametrize("status, notes, state", [
    ("completed", set(), "done"),
    ("completed", {"result"}, "done"),
    ("completed", {"nothing-new"}, "nothing_new"),
    ("completed", {"budget"}, "over_budget"),
    ("completed", {"budget", "nothing-new"}, "over_budget"),
    ("failed", set(), "failed"),
    ("failed", {"budget"}, "over_budget"),
    ("unknown", set(), "failed"),
    ("cancelled", set(), "stopped"),
    ("a state added later", set(), "failed"),
])
def test_a_past_run_ends_as_its_record_says_and_never_done_when_unknown(status, notes, state):
    assert loops.past_state(status, notes) == state


@pytest.mark.parametrize("status", ["claimed", "running", "missed", "", None])
def test_a_run_not_ended_or_never_run_is_no_card(status):
    assert loops.past_state(status, set()) is None


# ── the days of a week ──────────────────────────────────────────────────────

MONDAY = datetime(2026, 11, 23, tzinfo=UTC)
BOUNDS = [MONDAY + timedelta(days=day) for day in range(8)]


def iso(at: datetime) -> str:
    return at.isoformat().replace("+00:00", "Z")


def test_the_days_are_eight_rising_times_a_day_or_so_apart():
    assert loops.week_bounds([iso(at) for at in BOUNDS]) == BOUNDS
    # A day of a clock change is 23 or 25 hours.
    shifted = BOUNDS[:3] + [at + timedelta(hours=1) for at in BOUNDS[3:]]
    assert loops.week_bounds([iso(at) for at in shifted]) == shifted


@pytest.mark.parametrize("given", [
    [],
    [iso(at) for at in BOUNDS[:7]],
    [iso(at) for at in BOUNDS] + [iso(BOUNDS[-1] + timedelta(days=1))],
    [iso(at) for at in reversed(BOUNDS)],
    [iso(BOUNDS[0])] * 8,
    [iso(BOUNDS[0] + timedelta(days=day * 2)) for day in range(8)],
    ["2026-11-23T00:00:00"] + [iso(at) for at in BOUNDS[1:]],
    ["monday"] + [iso(at) for at in BOUNDS[1:]],
], ids=["none", "seven", "nine", "backwards", "same", "two-day", "no-zone", "words"])
def test_days_that_are_not_a_week_are_refused(given):
    with pytest.raises(ValueError):
        loops.week_bounds(given)


def step_by(minutes: int):
    return lambda after: after + timedelta(minutes=minutes)


def test_planned_runs_are_worked_out_from_the_next_one_until_the_week_ends():
    planned, cut = loops.planned_runs(MONDAY + timedelta(hours=9), step_by(24 * 60), BOUNDS[-1])
    assert [at.day for at in planned] == [23, 24, 25, 26, 27, 28, 29] and cut is False


def test_planned_runs_stop_at_the_cap_and_say_so():
    planned, cut = loops.planned_runs(MONDAY, step_by(1), BOUNDS[-1])
    assert len(planned) == loops.MOST_STEPS and cut is True


def test_planned_runs_stop_when_the_engine_has_no_next_or_goes_backwards():
    assert loops.planned_runs(None, step_by(5), BOUNDS[-1]) == ([], False)
    assert loops.planned_runs(MONDAY, lambda after: None, BOUNDS[-1]) == ([MONDAY], False)
    planned, cut = loops.planned_runs(MONDAY, lambda after: after, BOUNDS[-1])
    assert planned == [MONDAY] and cut is False


def test_a_step_that_fails_ends_the_planned_runs_and_says_so():
    def broken(after):
        raise RuntimeError("no croniter")

    assert loops.planned_runs(MONDAY, broken, BOUNDS[-1]) == ([MONDAY], True)


def test_each_day_shows_at_most_three_cards_of_a_loop_and_counts_the_rest():
    now = MONDAY + timedelta(hours=12)
    past = [(MONDAY + timedelta(hours=hour), "done") for hour in (1, 2, 3, 4, 5)]
    planned = [MONDAY + timedelta(hours=hour) for hour in (13, 14)] + [MONDAY + timedelta(days=2, hours=9)]
    days, more = loops.week_cards(BOUNDS, past, planned)
    assert [state for _, state in days[0]] == ["done", "done", "done"]
    assert more[0] == 4
    assert [(at.day, state) for at, state in days[2]] == [(25, "planned")]
    assert days[1] == [] and more[1:] == [0, 0, 0, 0, 0, 0]
    del now


def test_the_first_planned_run_is_next_and_the_others_planned():
    planned = [MONDAY + timedelta(days=day, hours=9) for day in range(3)]
    days, _ = loops.week_cards(BOUNDS, [], planned)
    assert [days[day][0][1] for day in range(3)] == ["next", "planned", "planned"]


def test_a_card_outside_the_week_is_left_out():
    days, more = loops.week_cards(BOUNDS, [(MONDAY - timedelta(hours=1), "done")], [BOUNDS[-1] + timedelta(hours=1)])
    assert all(day == [] for day in days) and more == [0] * 7


# ── what the add-on keeps of a run ──────────────────────────────────────────


@pytest.fixture
def store(root):
    opened = BrainStore(root / "joybot")
    yield opened
    opened.close()


RUN = loops.Run(key="exec-1", job_id="job1", job_name="Check the support inbox", known=True)


def test_a_run_s_notes_are_read_back_by_its_key(store):
    kept = loops.Loops(store)
    kept.note_once(RUN, "budget")
    kept.note_once(RUN, "nothing-new")
    kept.note_once(loops.Run(key="exec-2", job_id="job1", job_name="", known=True), "result")
    assert kept.run_notes(["exec-1", "exec-2", "exec-3"]) == {"exec-1": {"budget", "nothing-new"}, "exec-2": {"result"}}
    assert kept.run_notes([]) == {}


def silence(text):
    return text.strip().upper() in ("[SILENT]", "SILENT")


@pytest.fixture
def answers(store, root, monkeypatch):
    """The data folder of an opened store, and the engine's reader of silence stood in for."""
    monkeypatch.setattr(loops, "_silent", silence)
    return root / "joybot"


SILENT = {"session_id": "s1", "assistant_response": "[SILENT]"}


def test_a_run_that_answers_with_nothing_new_is_noted_once(answers, monkeypatch, store):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    loops.after_answer(answers, SILENT)
    loops.after_answer(answers, SILENT)
    assert loops.Loops(store).run_notes(["exec-1"]) == {"exec-1": {"nothing-new"}}


@pytest.mark.parametrize("hook", [
    {"session_id": "s1", "assistant_response": "Three new emails, summed up below."},
    {"session_id": "s1", "assistant_response": None},
    {"session_id": "s1"},
], ids=["words", "none", "missing"])
def test_a_run_that_says_something_is_not_nothing_new(answers, monkeypatch, store, hook):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    loops.after_answer(answers, hook)
    assert loops.Loops(store).run_notes(["exec-1"]) == {}


def test_outside_a_known_run_nothing_is_noted_and_nothing_is_opened(answers, monkeypatch, store):
    import sqlite3

    def opened(*args, **kwargs):
        raise AssertionError("the store was opened")

    monkeypatch.setattr(loops, "current_run", lambda session_id: None)
    with monkeypatch.context() as patched:
        patched.setattr(sqlite3, "connect", opened)
        loops.after_answer(answers, SILENT)
    # A run of a job that is not known (a delegated child) is not a Loop's run of the week.
    monkeypatch.setattr(loops, "current_run", lambda session_id: loops.Run(key="session:s1", job_id="", job_name="", known=False))
    loops.after_answer(answers, SILENT)
    assert loops.Loops(store).run_notes(["exec-1", "session:s1"]) == {}


def test_when_the_engine_s_reader_of_silence_is_gone_nothing_is_noted(answers, store, monkeypatch):
    def gone(text):
        raise ImportError("moved")

    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    monkeypatch.setattr(loops, "_silent", gone)
    loops.after_answer(answers, SILENT)
    assert loops.Loops(store).run_notes(["exec-1"]) == {}


def test_the_note_is_written_on_its_own_connection_with_a_two_second_wait_at_most(answers, monkeypatch):
    import sqlite3

    real, waits = sqlite3.connect, []

    def connect(*args, **kwargs):
        waits.append(kwargs.get("timeout"))
        return real(*args, **kwargs)

    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    monkeypatch.setattr(sqlite3, "connect", connect)
    loops.after_answer(answers, SILENT)
    assert waits == [loops.NOTE_WAIT_S] and loops.NOTE_WAIT_S == 2.0


def test_a_store_held_by_another_writer_gives_up_quietly(answers, monkeypatch, store):
    import sqlite3

    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    holder = sqlite3.connect(answers / "brain.db", isolation_level=None)
    try:
        holder.execute("BEGIN IMMEDIATE")
        loops.after_answer(answers, SILENT, wait_s=0.05)
    finally:
        holder.execute("ROLLBACK")
        holder.close()
    assert loops.Loops(store).run_notes(["exec-1"]) == {}


def test_a_folder_with_no_store_gives_up_quietly(tmp_path, monkeypatch):
    monkeypatch.setattr(loops, "_silent", silence)
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)
    loops.after_answer(tmp_path / "nothing here", SILENT)
    loops.after_answer(tmp_path, SILENT)
    assert not (tmp_path / "nothing here").exists() and not (tmp_path / "brain.db").exists()


def test_the_guard_hands_each_answer_of_a_loop_s_run_to_loops_and_nothing_else(monkeypatch, tmp_path):
    guard = part("guard")
    seen = []
    monkeypatch.setattr(guard.loops, "current_run", lambda session_id: RUN)
    monkeypatch.setattr(guard, "_folder", lambda: tmp_path)
    monkeypatch.setattr(guard.loops, "after_answer", lambda folder, hook: seen.append((folder, hook["assistant_response"])))
    assert guard.CALLBACKS["post_llm_call"] is guard.after_loop_answer
    assert guard.after_loop_answer(session_id="s1", assistant_response="[SILENT]") is None
    assert seen == [(tmp_path, "[SILENT]")]


def test_outside_a_run_the_guard_opens_nothing_after_an_answer(monkeypatch):
    guard = part("guard")
    monkeypatch.setattr(guard.loops, "current_run", lambda session_id: None)
    called = []
    monkeypatch.setattr(guard, "_folder", lambda: called.append("folder asked"))
    monkeypatch.setattr(guard.loops, "after_answer", lambda folder, hook: called.append(folder))
    monkeypatch.setattr(guard, "_note", lambda operation, error: called.append(error))
    assert guard.after_loop_answer(session_id="s1", assistant_response="[SILENT]") is None
    assert called == []


def test_a_failure_in_the_hook_never_leaves_it(monkeypatch):
    guard = part("guard")

    def broken(session_id):
        raise RuntimeError("engine moved")

    monkeypatch.setattr(guard.loops, "current_run", broken)
    assert guard.after_loop_answer(session_id="s1", assistant_response="[SILENT]") is None
    monkeypatch.setattr(guard.loops, "current_run", lambda session_id: RUN)
    monkeypatch.setattr(guard, "_folder", lambda: (_ for _ in ()).throw(OSError("no home")))
    assert guard.after_loop_answer(session_id="s1", assistant_response="[SILENT]") is None


def test_silence_is_read_by_the_engine_s_own_function():
    from gateway.response_filters import is_autonomous_silence_response

    assert loops._silent("[SILENT]") is True and loops._silent("Here is the news.") is False
    assert is_autonomous_silence_response("[SILENT]") is True


# ── whether a Loop's Agent may use an app ───────────────────────────────────


def test_an_agent_named_on_any_app_may_use_an_app(store):
    assert loops.uses_apps(store, "mutoni") is False
    apps.Apps(store).add("mail", "Mail", agents=["mutoni"])
    assert loops.uses_apps(store, "mutoni") is True
    assert loops.uses_apps(store, "ganza") is False


def test_when_the_apps_cannot_be_read_the_agent_is_taken_to_use_one(store, monkeypatch):
    def broken(self):
        raise RuntimeError("unreadable")

    monkeypatch.setattr(apps.Apps, "all", broken)
    assert loops.uses_apps(store, "ganza") is True

