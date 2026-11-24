"""A Loop's week (stage 5, 12b send-back 1): a schedule in plain words, how a past run ended, the planned runs
worked out step by step and capped, the day each falls on, and a quiet run that had nothing new. The rules are
`loops.py`'s; the engine's own functions are stood in for here and called for real in `test_loop_week_api.py`."""

from __future__ import annotations

import types
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from zoneinfo import ZoneInfo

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



# ── the sentence proved against the engine's own fire times (review 189, 1 and 4) ─────────────────────────


PARIS = ZoneInfo("Europe/Paris")
# The weeks of both clock changes in Paris (29 March and 25 October 2026), so a time is proved on both sides.
PROOF_WEEKS = [datetime(2026, 3, 23, tzinfo=PARIS), datetime(2026, 10, 19, tzinfo=PARIS)]
_DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December"]


def engine_fires(schedule, start, zone=PARIS):
    """The engine's own next-run times over the week, each from the one before (`cron.jobs.compute_next_run`)."""
    from cron.jobs import compute_next_run

    end = start + timedelta(days=8)
    fires, at = [], start - timedelta(seconds=1)
    for _ in range(20_000):
        # A one-time run is asked as the engine asks it before it ran (with a last run it has none left).
        last = None if schedule.get("kind") == "once" else at.isoformat()
        found = compute_next_run(schedule, last, timezone=zone.key)
        if found is not None and schedule.get("kind") == "once" and fires:
            break
        if found is None:
            break
        at = datetime.fromisoformat(found)
        if at >= end:
            break
        fires.append(at.astimezone(UTC))
    return fires


def sentence_fires(words, start, zone=PARIS):
    """The times a sentence says, over the same week, on the zone's own wall clock. Raises on a sentence it does
    not know, so a new form of words cannot pass unproved."""
    import re

    every = re.fullmatch(r"Every (?:(\d+) )?(minute|hour|day)s?", words)
    if every:
        return ("gap", int(every.group(1) or 1) * {"minute": 1, "hour": 60, "day": 1440}[every.group(2)])
    at = re.fullmatch(r"Every (.+) at (\d\d):(\d\d)", words)
    if at:
        which, hour, minute = at.group(1), int(at.group(2)), int(at.group(3))
        if which == "day":
            days = set(range(7))
        elif which == "weekday":
            days = set(range(5))
        else:
            days = {_DAY_NAMES.index(name) for name in re.split(r", | and ", which)}
        fires = []
        for offset in range(8):
            day = (start + timedelta(days=offset)).date()
            if day.weekday() in days:
                fires.append(datetime(day.year, day.month, day.day, hour, minute, tzinfo=zone).astimezone(UTC))
        return ("times", [fire for fire in fires if start <= fire < start + timedelta(days=8)])
    once = re.fullmatch(r"Once, on (\d+) (\w+) at (\d\d):(\d\d)", words)
    if once:
        return ("once", (int(once.group(1)), _MONTH_NAMES.index(once.group(2)) + 1, int(once.group(3)), int(once.group(4))))
    raise AssertionError(f"a sentence the proof does not know: {words}")


CRON_FORMS = [f"*/{n} * * * *" for n in range(1, 121)] + [
    "0 9 * * *", "0 9 * * 1-5", "30 7 * * 1,4", "0 8 * * 1", "0 17 * * 5", "0 20 * * 0", "0 20 * * 7",
    "15 23 * * 6", "59 0 * * 2,3,7", "0 2 * * *", "30 2 * * *", "0 */2 * * *", "0 9,17 * * *", "0 9 * * 1-3",
    "0 9 1 * *", "* * * * *", "0 * * * *", "5 * * * *",
]


@pytest.mark.parametrize("start", PROOF_WEEKS, ids=["spring", "autumn"])
@pytest.mark.parametrize("expr", CRON_FORMS)
def test_every_cron_form_worded_is_proved_against_the_engine_s_fires_over_a_week(expr, start):
    schedule = {"kind": "cron", "expr": expr}
    words = loops.schedule_words(schedule)
    if words == CANNOT:
        return
    kind, said = sentence_fires(words, start)
    fires = engine_fires(schedule, start)
    if kind == "gap":
        assert_steps_hold(expr, said, fires, start)
    else:
        assert fires == said, (expr, words)


# ── "Every N minutes" and "Every N hours" (send-back 2) ─────────────────────────────────────────────────────

# The nights the clocks change in Paris, as local midnight to 06:00 of 29 March and 25 October 2026. In the hour
# the clocks go back the engine runs a step only once and leaves one longer gap (65 minutes for "*/5"), and an
# hour step on a wall clock is an hour short or long across the change: that night alone is left out of the
# proof below, by name. The week view's cards come from the engine's own times, so that night shows true runs.
CLOCK_CHANGE_NIGHTS = [
    (datetime(2026, 3, 29, 0, 0, tzinfo=PARIS), datetime(2026, 3, 29, 6, 0, tzinfo=PARIS)),
    (datetime(2026, 10, 25, 0, 0, tzinfo=PARIS), datetime(2026, 10, 25, 6, 0, tzinfo=PARIS)),
]
ORDINARY_WEEK = datetime(2026, 11, 23, tzinfo=PARIS)
MINUTE_STEPS = [1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30]
HOUR_STEPS = [1, 2, 3, 4, 6, 8, 12]


def _in_night(at):
    return any(start <= at < end for start, end in CLOCK_CHANGE_NIGHTS)


def _over_night(earlier, later):
    return any(earlier < end and later > start for start, end in CLOCK_CHANGE_NIGHTS)


def assert_steps_hold(expr, every, fires, start, zone=PARIS):
    """A step sentence against the engine's fires: outside a clock-change night, each fire is on the wall clock's
    step (minute, or minute 0 and hour, a multiple of N) and each falls N minutes after the one before."""
    minutes_step = expr.split()[1] == "*"
    wall, at, end = [], start, start + timedelta(days=8)
    while at < end:
        local = at.astimezone(zone)
        hit = local.minute % every == 0 if minutes_step else local.minute == 0 and local.hour % (every // 60) == 0
        if hit:
            wall.append(at.astimezone(UTC))
        at += timedelta(minutes=1)
    assert [f for f in fires if not _in_night(f)] == [w for w in wall if not _in_night(w)], (expr, start)
    gaps = {(later - earlier).total_seconds() // 60 for earlier, later in pairwise(fires) if not _over_night(earlier, later)}
    assert gaps == {every}, (expr, start, sorted(gaps)[:5])


@pytest.mark.parametrize("n", MINUTE_STEPS)
def test_minutes_that_divide_the_hour_and_are_thirty_or_less_are_worded(n):
    words = "Every minute" if n == 1 else f"Every {n} minutes"
    assert loops.schedule_words({"kind": "cron", "expr": f"*/{n} * * * *"}) == words


@pytest.mark.parametrize("n", HOUR_STEPS)
def test_hours_that_divide_the_day_are_worded(n):
    words = "Every hour" if n == 1 else f"Every {n} hours"
    assert loops.schedule_words({"kind": "cron", "expr": f"0 */{n} * * *"}) == words


@pytest.mark.parametrize("start", [ORDINARY_WEEK, *PROOF_WEEKS], ids=["ordinary", "spring", "autumn"])
@pytest.mark.parametrize("expr", [f"*/{n} * * * *" for n in MINUTE_STEPS] + [f"0 */{n} * * *" for n in HOUR_STEPS])
def test_each_step_worded_is_proved_against_the_engine_but_the_clock_change_night(expr, start):
    kind, every = sentence_fires(loops.schedule_words({"kind": "cron", "expr": expr}), start)
    assert kind == "gap"
    assert_steps_hold(expr, every, engine_fires({"kind": "cron", "expr": expr}, start), start)


def test_the_night_left_out_is_where_the_engine_leaves_its_longer_gap():
    fires = engine_fires({"kind": "cron", "expr": "*/5 * * * *"}, PROOF_WEEKS[1])
    long = [(a, b) for a, b in pairwise(fires) if b - a != timedelta(minutes=5)]
    assert [(b - a) for a, b in long] == [timedelta(minutes=65)]
    assert all(_in_night(a) and _in_night(b) for a, b in long)


@pytest.mark.parametrize("expr", ["*/90 * * * *", "*/120 * * * *", "*/45 * * * *", "*/7 * * * *", "*/25 * * * *",
                                  "*/60 * * * *", "*/40 * * * *", "*/15 9 * * *", "*/15 * * * 1-5", "0 */5 * * *",
                                  "0 */24 * * *", "5 */2 * * *", "0 */2 * * 1-5", "0 */2 1 * *", "*/0 * * * *"])
def test_minutes_that_do_not_divide_the_hour_evenly_are_not_worded(expr):
    assert loops.schedule_words({"kind": "cron", "expr": expr}) == CANNOT


@pytest.mark.parametrize("start", PROOF_WEEKS, ids=["spring", "autumn"])
@pytest.mark.parametrize("minutes", [1, 5, 7, 45, 60, 90, 120, 1440, 2880])
def test_every_interval_worded_is_proved_against_the_engine(minutes, start):
    schedule = {"kind": "interval", "minutes": minutes}
    kind, said = sentence_fires(loops.schedule_words(schedule), start)
    fires = engine_fires(schedule, start)
    gaps = {int((later - earlier).total_seconds() // 60) for earlier, later in pairwise(fires)}
    assert kind == "gap" and gaps == {said}, (minutes, sorted(gaps)[:5])


def test_a_one_time_run_is_said_at_the_time_the_engine_fires_it():
    # A time still to come: the engine fires no one-time run in the past.
    start = datetime(2027, 10, 25, tzinfo=PARIS)
    schedule = {"kind": "once", "run_at": "2027-10-27T09:30:00+01:00"}
    assert loops.schedule_words({"kind": "once", "run_at": "2026-12-01T09:00:00+01:00"}, here=PARIS) == "Once, on 1 December at 09:00"
    assert loops.schedule_words({"kind": "once", "run_at": "2026-12-01T09:00:00+01:00"}, here=TOKYO) == "Once, on 1 December at 17:00"
    kind, (day, month, hour, minute) = sentence_fires(loops.schedule_words(schedule, here=PARIS), start)
    fire = engine_fires(schedule, start)[0].astimezone(PARIS)
    assert kind == "once" and (fire.day, fire.month, fire.hour, fire.minute) == (day, month, hour, minute)


# ── whose clock ─────────────────────────────────────────────────────────────

TOKYO = ZoneInfo("Asia/Tokyo")


def test_a_loop_on_another_clock_names_its_zone():
    words = loops.schedule_words({"kind": "cron", "expr": "0 9 * * *"}, zone=TOKYO, here=PARIS)
    assert words == "Every day at 09:00, Asia/Tokyo time"


def test_a_loop_on_this_computer_s_clock_is_said_without_a_zone():
    schedule = {"kind": "cron", "expr": "0 9 * * *"}
    assert loops.schedule_words(schedule, zone=None, here=PARIS) == "Every day at 09:00"
    assert loops.schedule_words(schedule, zone=PARIS, here=PARIS) == "Every day at 09:00"


def test_a_zone_that_agrees_now_but_not_all_year_is_still_named():
    # London and Lisbon agree all year; London and Casablanca do not. Paris and Lagos agree in winter only.
    lagos = ZoneInfo("Africa/Lagos")
    assert loops.schedule_words({"kind": "cron", "expr": "0 9 * * *"}, zone=lagos, here=PARIS).endswith("Africa/Lagos time")


def test_an_interval_and_a_cannot_say_never_name_a_zone():
    assert loops.schedule_words({"kind": "interval", "minutes": 5}, zone=TOKYO, here=PARIS) == "Every 5 minutes"
    assert loops.schedule_words({"kind": "cron", "expr": "0 9 1 * *"}, zone=TOKYO, here=PARIS) == CANNOT


# ── only the run's own turn may say it had nothing new (review 189, 2) ───────


def test_a_delegated_child_s_silent_answer_does_not_mark_its_parent_s_run_quiet(answers, store):
    """As the reviewer built it: the engine's real run identity, and a delegated child's context inside it."""
    from agent.delegation_context import delegated_child_context
    from cron.execution_identity import enter_cron_execution, exit_cron_execution

    token = enter_cron_execution({"id": "job1", "name": "Check the support inbox"}, "exec-parent", {"source": "builtin"})
    try:
        with delegated_child_context("child-session"):
            loops.after_answer(answers, {"session_id": "child-session", "assistant_response": "[SILENT]"})
        assert loops.Loops(store).run_notes(["exec-parent"]) == {}
        loops.after_answer(answers, {"session_id": "parent-session", "assistant_response": "[SILENT]"})
    finally:
        exit_cron_execution(token)
    assert loops.Loops(store).run_notes(["exec-parent"]) == {"exec-parent": {"nothing-new"}}


def test_when_the_engine_cannot_say_whether_this_is_a_child_nothing_is_noted(answers, store, monkeypatch):
    monkeypatch.setattr(loops, "current_run", lambda session_id: RUN)

    def unknown():
        raise ImportError("moved")

    monkeypatch.setattr(loops, "_in_child", unknown)
    loops.after_answer(answers, SILENT)
    assert loops.Loops(store).run_notes(["exec-1"]) == {}


# ── brief 193: a sentence is never an error ─────────────────────────────────

LAST_DAY = {"+00:00": "9999-12-31T23:59:59+00:00", "+14:00": "9999-12-31T23:59:59+14:00", "-12:00": "9999-12-31T23:59:59-12:00"}
FIRST_DAY = {"+00:00": "0001-01-01T00:00:00+00:00", "+14:00": "0001-01-01T00:00:00+14:00", "-12:00": "0001-01-01T00:00:00-12:00"}
ONE_TIME_RUNS = [pytest.param(run_at, id=f"{year}{offset}") for year, days in (("0001", FIRST_DAY), ("9999", LAST_DAY)) for offset, run_at in days.items()]
COMPUTERS = [ZoneInfo(name) for name in ("Asia/Tokyo", "Pacific/Kiritimati", "Pacific/Pago_Pago", "UTC", "Europe/Paris")]


@pytest.mark.parametrize("run_at", ONE_TIME_RUNS)
@pytest.mark.parametrize("here", COMPUTERS, ids=lambda zone: zone.key)
def test_a_one_time_run_at_the_end_of_time_is_said_or_cannot_be_said_but_never_an_error(run_at, here):
    words = loops.schedule_words({"kind": "once", "run_at": run_at}, here=here)
    assert words == CANNOT or words.startswith("Once, on ")


@pytest.mark.parametrize("run_at", ONE_TIME_RUNS)
@pytest.mark.parametrize("zone", ["Asia/Tokyo", "Pacific/Pago_Pago", "UTC"])
def test_a_one_time_run_at_the_end_of_time_on_the_system_clock_is_never_an_error(run_at, zone, monkeypatch):
    import time

    if hasattr(time, "tzset"):
        monkeypatch.setenv("TZ", zone)
        time.tzset()
    else:
        # Windows has no `tzset`: the computer's zone is handed to the one function that reads the system clock.
        real = loops._once_words
        monkeypatch.setattr(loops, "_once_words", lambda at, here: real(at, here if here is not None else ZoneInfo(zone)))
    try:
        words = loops.schedule_words({"kind": "once", "run_at": run_at})
    finally:
        monkeypatch.undo()
        if hasattr(time, "tzset"):
            time.tzset()
    assert words == CANNOT or words.startswith("Once, on ")


def test_the_reviewer_s_case_is_cannot_put_in_words():
    """Year 9999, offset +00:00, on a computer ahead of it: the engine accepts it, the sentence cannot be made."""
    assert loops.schedule_words({"kind": "once", "run_at": LAST_DAY["+00:00"]}, here=TOKYO) == CANNOT
    assert loops.schedule_words({"kind": "once", "run_at": FIRST_DAY["+14:00"]}, here=ZoneInfo("Pacific/Pago_Pago")) == CANNOT


def test_a_one_time_run_far_off_but_in_range_is_still_said():
    assert loops.schedule_words({"kind": "once", "run_at": "9999-06-01T09:00:00+00:00"}, here=TOKYO) == "Once, on 1 June at 18:00"


@pytest.mark.parametrize("schedule", [
    {"kind": "once", "run_at": "2026-12-01T09:00:00+01:00"},
    {"kind": "cron", "expr": "0 9 * * *"},
    {"kind": "interval", "minutes": 5},
])
def test_whatever_goes_wrong_in_making_a_sentence_is_cannot_put_in_words(schedule, monkeypatch):
    def explode(*args, **kwargs):
        raise RuntimeError("anything at all")

    for name in ("_once_words", "_cron_words", "_interval_words", "same_clock"):
        monkeypatch.setattr(loops, name, explode)
    assert loops.schedule_words(schedule, zone=TOKYO, here=PARIS) == CANNOT


def test_a_zone_that_cannot_tell_its_offset_is_cannot_put_in_words():
    from datetime import tzinfo

    class Odd(tzinfo):
        key = "Odd/Zone"

        def utcoffset(self, when):
            raise OverflowError("no offset")

        def dst(self, when):
            return None

        def tzname(self, when):
            return "Odd"

    assert loops.schedule_words({"kind": "cron", "expr": "0 9 * * *"}, zone=Odd(), here=PARIS) == CANNOT
