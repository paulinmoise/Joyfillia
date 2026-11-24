"""The Loops' doors answer what the Loops screen shows (stage 5, 12b send-back 1): each Loop's schedule in plain
words, the Budget per run that applies and whether its Agent may use an app, and the runs of a week the screen
names: past ones from the engine's record of runs and `loops.py`'s notes, planned ones from the engine's own
next-run function. Read only. Against the web API file imported the way the engine imports it, a real store in a
temporary data folder, and a stand-in engine (then the engine's real scheduler)."""

from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime, timedelta

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

BrainStore = part("store").BrainStore


def load_api():
    spec = importlib.util.spec_from_file_location("loop_week_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()
doors = api._part("dashboard.loops_api")
loops = api._part("loops")
apps = api._part("apps")

MONDAY = datetime(2026, 11, 23, tzinfo=UTC)
WEEK = [(MONDAY + timedelta(days=day)).isoformat().replace("+00:00", "Z") for day in range(8)]


class Engine:
    """The engine's jobs, its record of runs and its next-run step, as a stand-in that keeps what it was asked."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}
        self.records: dict[str, list[dict]] = {}
        self.asked: list[tuple] = []

    def list(self):
        return list(self.jobs.values())

    def executions(self, agent, job_id, since, until):
        self.asked.append(("executions", agent, job_id))
        return [row for row in self.records.get(job_id, []) if since <= datetime.fromisoformat(row["claimed_at"]) < until]

    def planned(self, agent, job, end):
        self.asked.append(("planned", agent, job["id"]))
        first = datetime.fromisoformat(job["next_run_at"]) if job.get("next_run_at") else None
        minutes = job["schedule"].get("minutes", 24 * 60)
        return loops.planned_runs(first, lambda after: after + timedelta(minutes=minutes), end)

    def zone(self, agent, job):
        """The zone the job's schedule is in; None for this computer's."""
        from zoneinfo import ZoneInfo

        return ZoneInfo(job["timezone"]) if job.get("timezone") else None


@pytest.fixture(autouse=True)
def nothing_kept(monkeypatch):
    monkeypatch.setattr(doors, "_PLANNED", {})


@pytest.fixture
def engine(monkeypatch):
    stand_in = Engine()
    monkeypatch.setattr(doors, "ENGINE", stand_in)
    return stand_in


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def with_store(root, work):
    store = BrainStore(root / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def job(job_id, agent="mutoni", **over):
    return {"id": job_id, "profile": agent, "name": "Check the support inbox", "prompt": "p", "state": "scheduled",
            "enabled": True, "schedule": {"kind": "cron", "expr": "0 9 * * 1-5"}, "next_run_at": None, **over}


def runs(client, week=WEEK):
    return client.get("/loops/runs", params=[("day", day) for day in week])


def at(day, hour, minute=0):
    return (MONDAY + timedelta(days=day, hours=hour, minutes=minute)).isoformat()


# ── what the list says of each Loop ──────────────────────────────────────────


def test_the_list_says_the_schedule_in_words_beside_its_stored_form(client, engine):
    engine.jobs["j1"] = job("j1", schedule_display="0 9 * * 1-5")
    engine.jobs["j2"] = job("j2", schedule={"kind": "cron", "expr": "0 9 1 * *"})
    listed = {loop["id"]: loop for loop in client.get("/loops").json()["loops"]}
    assert listed["j1"]["schedule_words"] == "Every weekday at 09:00"
    assert listed["j1"]["schedule_display"] == "0 9 * * 1-5"
    assert listed["j2"]["schedule_words"] == "Runs on a schedule Joyfillia cannot put in words"


def test_the_list_gives_the_budget_per_run_that_applies(client, engine, root):
    engine.jobs["j1"] = job("j1")
    engine.jobs["j2"] = job("j2")
    with_store(root, lambda store: loops.Loops(store).keep(agent="mutoni", job_id="j2", budget="0.30"))
    listed = {loop["id"]: loop for loop in client.get("/loops").json()["loops"]}
    assert listed["j1"]["budget_per_run"] == 0.5 and listed["j1"]["loop"] is None
    assert listed["j2"]["budget_per_run"] == 0.3


def test_the_list_says_whether_the_loop_s_agent_may_use_an_app(client, engine, root):
    engine.jobs["j1"] = job("j1", agent="mutoni")
    engine.jobs["j2"] = job("j2", agent="ganza")
    with_store(root, lambda store: apps.Apps(store).add("mail", "Mail", agents=["mutoni"]))
    listed = {loop["id"]: loop for loop in client.get("/loops").json()["loops"]}
    assert listed["j1"]["uses_apps"] is True and listed["j2"]["uses_apps"] is False


# ── the runs of a week ───────────────────────────────────────────────────────


def cards(answer, job_id):
    found = next(loop for loop in answer.json()["loops"] if loop["id"] == job_id)
    return [[(card["at"], card["state"]) for card in day] for day in found["days"]], found["more"], found["cut"]


def test_past_runs_end_as_the_engine_recorded_them_with_loops_notes(client, engine, root):
    engine.jobs["j1"] = job("j1")
    engine.records["j1"] = [
        {"id": "e1", "status": "completed", "claimed_at": at(0, 9), "started_at": at(0, 9, 1)},
        {"id": "e2", "status": "completed", "claimed_at": at(1, 9)},
        {"id": "e3", "status": "failed", "claimed_at": at(2, 9)},
        {"id": "e4", "status": "completed", "claimed_at": at(3, 9)},
        {"id": "e5", "status": "missed", "claimed_at": at(4, 9)},
        {"id": "e6", "status": "running", "claimed_at": at(4, 10)},
    ]

    def note(store):
        kept = loops.Loops(store)
        kept.note_once(loops.Run(key="e2", job_id="j1", job_name="", known=True), "nothing-new")
        kept.note_once(loops.Run(key="e4", job_id="j1", job_name="", known=True), "budget")

    with_store(root, note)
    days, more, cut = cards(runs(client), "j1")
    assert days[0] == [(at(0, 9, 1), "done")]
    assert [state for _, state in days[1]] == ["nothing_new"]
    assert [state for _, state in days[2]] == ["failed"]
    assert [state for _, state in days[3]] == ["over_budget"]
    assert days[4] == [] and more == [0] * 7 and cut is False


def test_planned_runs_come_from_the_engine_s_step_the_first_next(client, engine):
    engine.jobs["j1"] = job("j1", schedule={"kind": "interval", "minutes": 24 * 60}, next_run_at=at(2, 9))
    days, _, _ = cards(runs(client), "j1")
    assert [day[0][1] if day else None for day in days] == [None, None, "next", "planned", "planned", "planned", "planned"]
    assert ("planned", "mutoni", "j1") in engine.asked


def test_a_paused_loop_has_no_planned_runs(client, engine):
    engine.jobs["j1"] = job("j1", state="paused", enabled=False, next_run_at=at(2, 9))
    engine.jobs["j2"] = job("j2", state="paused", next_run_at=at(2, 9))
    for job_id in ("j1", "j2"):
        days, _, _ = cards(runs(client), job_id)
        assert all(day == [] for day in days)
    assert not [asked for asked in engine.asked if asked[0] == "planned"]


def test_a_loop_every_minute_is_capped_three_cards_a_day_and_says_it_was_cut(client, engine):
    engine.jobs["j1"] = job("j1", schedule={"kind": "interval", "minutes": 1}, next_run_at=at(0, 0))
    answer = runs(client)
    days, more, cut = cards(answer, "j1")
    assert [len(day) for day in days] == [3, 3, 0, 0, 0, 0, 0]
    assert more[0] == 24 * 60 - 3 and more[1] == loops.MOST_STEPS - 24 * 60 - 3
    assert cut is True
    assert len(answer.content) < 20_000


def test_every_agent_s_loops_are_answered_and_each_by_its_own_agent(client, engine):
    engine.jobs["j1"] = job("j1", agent="mutoni")
    engine.jobs["j2"] = job("j2", agent="ganza")
    answer = runs(client).json()["loops"]
    assert {(loop["agent"], loop["id"]) for loop in answer} == {("mutoni", "j1"), ("ganza", "j2")}
    assert ("executions", "ganza", "j2") in engine.asked and ("executions", "mutoni", "j1") in engine.asked


@pytest.mark.parametrize("week", [
    [],
    WEEK[:7],
    list(reversed(WEEK)),
    ["monday"] + WEEK[1:],
    [day.replace("Z", "") for day in WEEK],
], ids=["none", "seven", "backwards", "words", "no-zone"])
def test_a_week_that_is_not_a_week_is_refused_and_nothing_is_read(client, engine, week):
    engine.jobs["j1"] = job("j1")
    assert runs(client, week).status_code == 422
    assert engine.asked == []


def test_the_runs_door_refuses_a_caller_below_medium(client, engine, monkeypatch):
    engine.jobs["j1"] = job("j1")
    monkeypatch.setattr(api, "_below_medium", lambda scope: True)
    assert runs(client).status_code == 403
    assert engine.asked == []


def test_a_record_the_engine_cannot_give_leaves_that_loop_s_past_empty_not_the_week(client, engine):
    engine.jobs["j1"] = job("j1", next_run_at=at(3, 9))

    def broken(agent, job_id, since, until):
        raise RuntimeError("ledger unreadable")

    engine.executions = broken
    days, _, cut = cards(runs(client), "j1")
    assert days[3] and days[3][0][1] == "next" and cut is True


# ── against the engine's real scheduler ──────────────────────────────────────


def test_the_real_engine_plans_a_loop_made_through_the_door(client, root):
    """The engine's own routes and next-run function, on a throwaway data folder."""
    made = client.post("/loops", json={"agent": "default", "name": "Zz check", "prompt": "Say hello.",
                                       "schedule": "every 5m", "reasoning_effort": "low"})
    assert made.status_code == 200, made.text
    job_id = made.json()["loop"]["id"]
    try:
        listed = next(loop for loop in client.get("/loops").json()["loops"] if loop["id"] == job_id)
        assert listed["schedule_words"] == "Every 5 minutes" and listed["budget_per_run"] == 0.5
        now = datetime.now(UTC)
        start = datetime(now.year, now.month, now.day, tzinfo=UTC) - timedelta(days=now.weekday())
        week = [(start + timedelta(days=day)).isoformat() for day in range(8)]
        answer = runs(client, week)
        assert answer.status_code == 200, answer.text
        found = next(loop for loop in answer.json()["loops"] if loop["id"] == job_id)
        states = [card["state"] for day in found["days"] for card in day]
        assert states[0] == "next" and set(states[1:]) <= {"planned"} and len(states) >= 2
        assert sum(found["more"]) > 0
    finally:
        client.delete(f"/loops/default/{job_id}")


def test_the_list_gives_the_default_budget_per_run_for_a_new_loop(client, engine):
    assert client.get("/loops").json()["default_budget_per_run"] == 0.5



# ── review 189: the zone, the cap of past runs, `cut`, and what is kept ─────


def test_a_loop_on_another_clock_is_said_with_its_zone(client, engine):
    engine.jobs["j1"] = job("j1", timezone="Pacific/Kiritimati")
    engine.jobs["j2"] = job("j2")
    listed = {loop["id"]: loop for loop in client.get("/loops").json()["loops"]}
    assert listed["j1"]["schedule_words"] == "Every weekday at 09:00, Pacific/Kiritimati time"
    assert listed["j2"]["schedule_words"] == "Every weekday at 09:00"


def test_when_the_engine_cannot_say_a_loop_s_clock_its_schedule_is_not_worded(client, engine):
    def broken(agent, job):
        raise RuntimeError("no profile")

    engine.zone = broken
    engine.jobs["j1"] = job("j1")
    assert client.get("/loops").json()["loops"][0]["schedule_words"] == "Runs on a schedule Joyfillia cannot put in words"


def test_the_past_runs_read_for_one_loop_stop_at_2500(monkeypatch):
    """The engine's record, read page by page in the Agent's profile, is cut at `MOST_RECORDS`."""
    import contextlib
    import types

    claimed = [(MONDAY + timedelta(days=7) - timedelta(seconds=n)).isoformat() for n in range(1, 4001)]
    pages = []

    def list_executions(job_id, limit, before_claimed_at):
        rows = [{"id": f"e{n}", "status": "completed", "claimed_at": at} for n, at in enumerate(claimed) if at < before_claimed_at]
        pages.append(len(rows[:limit]))
        return rows[:limit]

    monkeypatch.setitem(sys.modules, "cron.executions", types.SimpleNamespace(list_executions=list_executions))
    cron = sys.modules.get("hermes_cli.web_routers.cron") or __import__("hermes_cli.web_routers.cron", fromlist=["x"])
    monkeypatch.setattr(cron, "_owner_home_scope", lambda agent: contextlib.nullcontext())
    rows = doors.EngineJobs().executions("mutoni", "j1", MONDAY, MONDAY + timedelta(days=7))
    assert doors.MOST_RECORDS == 2500 and len(rows) == 2500 and sum(pages) <= 3000


def test_a_loop_whose_record_reached_the_cap_is_said_cut(client, engine):
    engine.jobs["j1"] = job("j1")
    engine.records["j1"] = [{"id": f"e{n}", "status": "completed", "claimed_at": at(0, 9, n % 60)} for n in range(doors.MOST_RECORDS)]
    _, _, cut = cards(runs(client), "j1")
    assert cut is True
    engine.records["j1"] = engine.records["j1"][:10]
    _, _, cut = cards(runs(client), "j1")
    assert cut is False


def planned_asked(engine):
    return len([asked for asked in engine.asked if asked[0] == "planned"])


def test_planned_runs_are_kept_until_the_loop_changes(client, engine, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(doors, "_clock", lambda: clock[0])
    engine.jobs["j1"] = job("j1", schedule={"kind": "interval", "minutes": 60}, next_run_at=at(2, 9))
    runs(client)
    runs(client)
    assert planned_asked(engine) == 1
    engine.jobs["j1"]["next_run_at"] = at(2, 10)
    runs(client)
    assert planned_asked(engine) == 2
    engine.jobs["j1"]["schedule"] = {"kind": "interval", "minutes": 30}
    runs(client)
    assert planned_asked(engine) == 3
    runs(client)
    assert planned_asked(engine) == 3
    clock[0] += doors.KEPT_S + 1
    runs(client)
    assert planned_asked(engine) == 4


def test_what_is_kept_has_a_bound(client, engine):
    for n in range(doors.MOST_KEPT + 5):
        engine.jobs[f"j{n}"] = job(f"j{n}", next_run_at=at(2, 9))
    runs(client)
    assert len(doors._PLANNED) <= doors.MOST_KEPT
