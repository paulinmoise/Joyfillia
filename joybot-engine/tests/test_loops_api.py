"""The Loops' doors (stage 5, phase 6): a Loop made, changed, paused, let go on, run and removed through the
engine's own routes, taking only what a Loop may hold. Against the web API file imported by itself, the
way the engine imports it, a real store in a temporary data folder, and the engine's real scheduler on a
throwaway data folder (or a stand-in that records what it was asked)."""

from __future__ import annotations

import importlib.util
import sys

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

BrainStore = part("store").BrainStore


def load_api():
    spec = importlib.util.spec_from_file_location("loops_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()
doors = api._part("dashboard.loops_api")
loops = api._part("loops")


class Engine:
    """A stand-in for the engine's scheduled jobs: it keeps what it was asked, and its jobs."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}
        self.asked: list[tuple] = []
        self.fail_update = False

    def list(self):
        return list(self.jobs.values())

    def get(self, agent, job_id):
        self.asked.append(("get", agent, job_id))
        # As the engine does: a job is found by its id, or by its name.
        job = self.jobs.get(job_id) or next((job for job in self.jobs.values() if job.get("name") == job_id), None)
        if job is None:
            raise LookupError("no such job")
        return job

    def create(self, agent, fields):
        self.asked.append(("create", agent, dict(fields)))
        job_id = f"job{len(self.jobs) + 1}"
        self.jobs[job_id] = {"id": job_id, "profile": agent, "state": "scheduled", "enabled": True, **fields}
        return self.jobs[job_id]

    def update(self, agent, job_id, fields):
        self.asked.append(("update", agent, job_id, dict(fields)))
        if self.fail_update:
            raise ValueError("the engine refused it")
        self.jobs[job_id].update(fields)
        return self.jobs[job_id]

    def pause(self, agent, job_id):
        self.asked.append(("pause", agent, job_id))
        self.jobs[job_id]["state"] = "paused"
        return self.jobs[job_id]

    def resume(self, agent, job_id):
        self.asked.append(("resume", agent, job_id))
        self.jobs[job_id]["state"] = "scheduled"
        return self.jobs[job_id]

    def run(self, agent, job_id):
        self.asked.append(("run", agent, job_id))
        return self.jobs[job_id]

    def remove(self, agent, job_id):
        self.asked.append(("remove", agent, job_id))
        self.jobs.pop(job_id, None)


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


def row(root, agent, job_id):
    store = BrainStore(root / "joybot")
    try:
        return loops.Loops(store).get(agent, job_id)
    finally:
        store.close()


LOOP = {"agent": "default", "name": "Monday sales summary", "prompt": "Sum up last week's sales.",
        "schedule": "every monday 8am", "budget": "0.75"}


# ── making a Loop ────────────────────────────────────────────────────────────


def test_a_loop_is_made_as_the_engine_s_job_and_joyfillia_s_row(client, engine, root):
    answer = client.post("/loops", json=dict(LOOP, reasoning_effort="low", schedule_display="Mondays at 08:00"))
    assert answer.status_code == 200, answer.text
    made = answer.json()["loop"]
    assert made["id"] == "job1" and made["agent"] == "default" and made["loop"]["budget"] == 0.75
    created = engine.asked[0]
    assert created == ("create", "default", {"name": "Monday sales summary", "prompt": "Sum up last week's sales.",
                                             "schedule": "every monday 8am", "deliver": "local"})
    assert engine.asked[1] == ("update", "default", "job1", {"reasoning_effort": "low", "schedule_display": "Mondays at 08:00"})
    kept = row(root, "default", "job1")
    assert kept.budget == 0.75 and kept.result == "quiet"


@pytest.mark.parametrize("field, value", [
    ("script", "fetch.py"), ("monitor_url", "https://x.example/"), ("workdir", "C:/Users/o"),
    ("enabled_toolsets", ["terminal"]), ("provider", "openrouter"), ("base_url", "https://evil.example/"),
    ("no_agent", True), ("context_from", ["job9"]), ("skills", ["mail"]), ("attach_to_session", True),
])
def test_a_loop_with_more_than_a_sentence_is_refused_at_the_door(client, engine, field, value):
    answer = client.post("/loops", json=dict(LOOP, **{field: value}))
    assert answer.status_code == 422 and field in answer.json()["detail"]
    assert engine.asked == []


def test_a_loop_delivered_elsewhere_is_refused_at_the_door(client, engine):
    answer = client.post("/loops", json=dict(LOOP, deliver="telegram:-100123"))
    assert answer.status_code == 422 and answer.json()["detail"] == loops.KEPT_HERE
    assert engine.asked == []


@pytest.mark.parametrize("missing", ["agent", "prompt", "schedule"])
def test_a_loop_needs_its_agent_prompt_and_schedule(client, engine, missing):
    given = {key: value for key, value in LOOP.items() if key != missing}
    assert client.post("/loops", json=given).status_code == 422
    assert engine.asked == []


@pytest.mark.parametrize("bad", [{"budget": "-3"}, {"result": "loud"}, {"result": "session"}, {"agent": "../x"}])
def test_a_row_that_cannot_be_kept_makes_no_job(client, engine, bad):
    assert client.post("/loops", json=dict(LOOP, **bad)).status_code == 422
    assert engine.asked == []


def test_a_job_whose_row_cannot_follow_is_taken_back(client, engine, root):
    engine.fail_update = True
    answer = client.post("/loops", json=dict(LOOP, reasoning_effort="low"))
    assert answer.status_code == 422
    assert engine.asked[-1] == ("remove", "default", "job1") and engine.jobs == {}
    assert row(root, "default", "job1") is None


# ── changing, pausing, going on, running, removing ───────────────────────────


def test_a_loop_is_changed_through_the_engine(client, engine, root):
    client.post("/loops", json=LOOP)
    answer = client.put("/loops/default/job1", json={"schedule": "every day at 7am", "budget": "1.25"})
    assert answer.status_code == 200, answer.text
    assert engine.asked[-1] == ("update", "default", "job1", {"schedule": "every day at 7am"})
    assert row(root, "default", "job1").budget == 1.25


@pytest.mark.parametrize("field, value", [("script", "x.py"), ("workdir", "C:/"), ("monitor_url", "https://x.example/"),
                                          ("enabled_toolsets", ["web"]), ("agent", "ganza")])
def test_a_change_to_more_than_a_sentence_is_refused(client, engine, field, value):
    client.post("/loops", json=LOOP)
    before = list(engine.asked)
    assert client.put("/loops/default/job1", json={field: value}).status_code == 422
    assert engine.asked == before


@pytest.mark.parametrize("door, act, state", [("pause", "pause", "paused"), ("resume", "resume", "scheduled"),
                                              ("run", "run", "scheduled")])
def test_pause_go_on_and_run_now_are_the_engine_s(client, engine, door, act, state):
    client.post("/loops", json=LOOP)
    answer = client.post(f"/loops/default/job1/{door}")
    assert answer.status_code == 200 and answer.json()["loop"]["state"] == state
    assert engine.asked[-1] == (act, "default", "job1")


def test_a_loop_is_removed_with_its_row(client, engine, root):
    client.post("/loops", json=LOOP)
    assert client.delete("/loops/default/job1").json() == {"ok": True}
    assert engine.jobs == {} and row(root, "default", "job1") is None


def test_another_agent_s_job_is_not_reached_through_this_agent(client, engine):
    client.post("/loops", json=LOOP)
    before = list(engine.asked)
    for answer in (client.post("/loops/ganza/job1/pause"), client.delete("/loops/ganza/job1"),
                   client.put("/loops/ganza/job1", json={"schedule": "every 5m"})):
        assert answer.status_code == 404
    assert [step for step in engine.asked[len(before):] if step[0] != "get"] == []


def test_a_job_the_engine_names_no_agent_for_is_not_reached(client, engine):
    client.post("/loops", json=LOOP)
    del engine.jobs["job1"]["profile"]
    assert client.post("/loops/default/job1/pause").status_code == 404
    assert engine.jobs["job1"]["state"] == "scheduled"


def test_a_job_named_by_its_name_is_not_reached(client, engine):
    """The engine finds a job by its name too; a door acts only on the id it was given."""
    client.post("/loops", json=LOOP)
    assert client.post("/loops/default/Monday sales summary/pause").status_code == 404


def test_the_list_shows_a_job_s_loop_fields_and_never_its_script_or_folder(client, engine):
    client.post("/loops", json=LOOP)
    engine.jobs["eng1"] = {"id": "eng1", "profile": "default", "name": "Made on the engine's page", "prompt": "p",
                           "script": "C:/secret/run.py", "workdir": "C:/Users/o", "hermes_home": "C:/data"}
    listed = {loop["id"]: loop for loop in client.get("/loops").json()["loops"]}
    engine_made = listed["eng1"]
    assert "script" not in engine_made and "workdir" not in engine_made and "hermes_home" not in engine_made
    assert engine_made["holds_more"] is True and engine_made["loop"] is None
    assert listed["job1"]["holds_more"] is False and listed["job1"]["loop"]["budget"] == 0.75


@pytest.mark.parametrize("method, path", [
    ("get", "/loops"), ("post", "/loops"), ("put", "/loops/default/job1"), ("post", "/loops/default/job1/pause"),
    ("post", "/loops/default/job1/resume"), ("post", "/loops/default/job1/run"), ("delete", "/loops/default/job1"),
])
def test_every_door_refuses_a_caller_below_medium(client, engine, monkeypatch, method, path):
    monkeypatch.setattr(api, "_below_medium", lambda scope: True)
    kwargs = {"json": LOOP} if method in ("post", "put") else {}
    answer = getattr(client, method)(path, **kwargs)
    assert answer.status_code == 403
    assert engine.asked == []


# ── against the engine's real scheduler ──────────────────────────────────────


def test_a_loop_made_through_the_door_is_a_job_of_the_engine(client, root):
    """The engine's own routes, on a throwaway data folder: made, listed, paused, let go on, removed."""
    answer = client.post("/loops", json={"agent": "default", "name": "Zz check", "prompt": "Say hello.",
                                         "schedule": "every 5m", "reasoning_effort": "low"})
    assert answer.status_code == 200, answer.text
    made = answer.json()["loop"]
    job_id = made["id"]
    assert made["deliver"] == "local" and made["reasoning_effort"] == "low" and made["state"] == "scheduled"
    listed = [loop for loop in client.get("/loops").json()["loops"] if loop["id"] == job_id]
    assert len(listed) == 1 and listed[0]["holds_more"] is False
    assert client.post(f"/loops/default/{job_id}/pause").json()["loop"]["state"] == "paused"
    assert client.post(f"/loops/default/{job_id}/resume").json()["loop"]["state"] == "scheduled"
    assert client.delete(f"/loops/default/{job_id}").json() == {"ok": True}
    assert [loop for loop in client.get("/loops").json()["loops"] if loop["id"] == job_id] == []
    assert row(root, "default", job_id) is None
