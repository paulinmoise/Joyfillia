"""The Loops' doors (stage 5, phase 6): list, make, change, pause, go on, run now and remove a Loop.

A Loop is one of the engine's scheduled jobs plus Joyfillia's row. Every change of the job goes through the
engine's own route functions (`hermes_cli/web_routers/cron.py`, `hermes_cli/web_server_cron.py`), reached
only through `EngineJobs`, so the tests can hand the doors another. What a job may hold is `loops.py`'s
(`job_problem`): the doors take nothing else, and set `deliver` to "local" themselves. The Agent of a Loop
is the engine's profile it lives in.

`plugin_api.py` loads this file through the add-on's package and includes its router with one line
(`make_router`); its router's check refuses every caller below Medium.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Body

from .. import loops as loop_rules

ROW_FIELDS = ("agent", "budget", "result", "session_id")
"""Joyfillia's own part of a Loop, beside the job's fields."""
_CHANGED_ROW = ("budget", "result", "session_id")
SHOWN = (
    "id", "name", "prompt", "schedule", "schedule_display", "timezone", "model", "reasoning_effort", "catch_up",
    "grace_minutes", "deliver", "enabled", "state", "paused_at", "next_run_at", "last_run_at", "last_status",
)
"""What a door returns of the engine's job: never its folder, script or anything else it may hold."""
_ON_CREATE = ("name", "prompt", "schedule", "timezone", "model", "catch_up", "grace_minutes")
"""The fields the engine's create takes; the rest of `loops.JOB_FIELDS` follow as one change."""


class EngineJobs:
    """The engine's scheduled jobs, through its own route functions. Each takes the Agent's id as the profile."""

    def list(self) -> list[dict]:
        from hermes_cli.web_routers import cron

        return list(cron._list_cron_jobs_sync("all"))

    def get(self, agent: str, job_id: str) -> dict:
        from hermes_cli.web_routers import cron

        return cron._get_cron_job_sync(job_id, agent)

    def create(self, agent: str, fields: Mapping[str, Any]) -> dict:
        from hermes_cli.web_models import CronJobCreate
        from hermes_cli.web_server_cron import _create_cron_job_sync

        return _create_cron_job_sync(CronJobCreate(**fields), agent)

    def update(self, agent: str, job_id: str, fields: Mapping[str, Any]) -> dict:
        from hermes_cli.web_models import CronJobUpdate
        from hermes_cli.web_routers import cron

        return cron._update_cron_job_sync(job_id, CronJobUpdate(updates=dict(fields)), agent)

    def pause(self, agent: str, job_id: str) -> dict:
        from hermes_cli.web_routers import cron

        return cron._pause_cron_job_sync(job_id, agent)

    def resume(self, agent: str, job_id: str) -> dict:
        from hermes_cli.web_routers import cron

        return cron._resume_cron_job_sync(job_id, agent)

    def run(self, agent: str, job_id: str) -> dict:
        from hermes_cli.web_routers import cron

        return cron._trigger_cron_job_sync(job_id, agent)

    def remove(self, agent: str, job_id: str) -> None:
        from hermes_cli.web_routers import cron

        cron._delete_cron_job_sync(job_id, agent)


ENGINE: Any = EngineJobs()
"""The engine the doors use, looked up on every call."""


def _shown(job: Mapping[str, Any], row: loop_rules.Loop | None) -> dict:
    shown = {key: job.get(key) for key in SHOWN}
    shown["agent"] = str(job.get("profile") or "")
    shown["loop"] = None if row is None else {key: value for key, value in asdict(row).items() if key in _CHANGED_ROW}
    # A job made on the engine's own page may hold more than a Loop does; the screen says so.
    shown["holds_more"] = loop_rules.job_problem(
        {key: value for key, value in job.items() if key in _ENGINE_AUTHORED and value not in (None, "", [], False)}
    ) is not None
    return shown


_ENGINE_AUTHORED = frozenset({
    "name", "prompt", "skills", "skill", "model", "provider", "base_url", "script", "no_agent", "monitor_script",
    "monitor_url", "context_from", "schedule_display", "deliver", "enabled_toolsets", "workdir", "attach_to_session",
    "reasoning_effort", "failure_deliver", "timezone", "grace_minutes", "catch_up",
})
"""The engine's authored fields a job may hold (`cron/job_definition.py`), less the schedule and origin it
always has."""


def _split(payload: object, *, making: bool) -> tuple[dict, dict]:
    """The job's fields and Joyfillia's row, each checked. Anything else is refused in `loops.py`'s words."""
    if not isinstance(payload, Mapping):
        raise ValueError("A Loop is sent as its fields.")
    job = {key: value for key, value in payload.items() if key not in ROW_FIELDS}
    problem = loop_rules.job_problem(job)
    if problem is not None:
        raise ValueError(problem)
    row = {key: payload[key] for key in ROW_FIELDS if key in payload}
    if not making and "agent" in row:
        raise ValueError("A Loop's Agent is not changed; make a new Loop for another Agent.")
    if making:
        for needed in ("agent", "prompt", "schedule"):
            if not isinstance(payload.get(needed), str) or not payload[needed].strip():
                raise ValueError(f"A Loop needs its {needed}.")
    job = {key: value for key, value in job.items() if value is not None}
    if making or "deliver" in job:
        job["deliver"] = loop_rules.LOCAL
    return job, row


def _owned(engine: Any, agent: str, job_id: str) -> dict:
    """The job, only when it is that Agent's: the engine looks in other profiles when the hint misses."""
    job = engine.get(agent, job_id)
    if not isinstance(job, Mapping) or str(job.get("profile") or agent) != agent or job.get("id") != job_id:
        raise LookupError(f"{agent} has no Loop {job_id}.")
    return dict(job)


def make_router(
    *,
    store: Callable[[], AbstractContextManager[Any]],
    refusals: Callable[[], AbstractContextManager[None]],
) -> APIRouter:
    router = APIRouter()

    def kept(opened: Any) -> loop_rules.Loops:
        return loop_rules.Loops(opened)

    @router.get("/loops")
    def list_loops() -> dict:
        """Every scheduled job of every Agent, with its Loop's row when it has one."""
        with store() as opened, refusals():
            rows = {(row.agent, row.job_id): row for row in kept(opened).all()}
            jobs = ENGINE.list()
            return {"loops": [_shown(job, rows.get((str(job.get("profile") or ""), str(job.get("id") or ""))))
                              for job in jobs if isinstance(job, Mapping)]}

    @router.post("/loops")
    def make_loop(payload: dict = Body(...)) -> dict:
        """Make a Loop: the engine's job, then Joyfillia's row. A row that cannot be kept takes the job back."""
        with store() as opened, refusals():
            job, row = _split(payload, making=True)
            agent = row.pop("agent")
            loop_rules.Loops.check_row(agent=agent, **row)
            engine = ENGINE
            made = engine.create(agent, {key: job[key] for key in (*_ON_CREATE, "deliver") if key in job})
            job_id = str(made.get("id") or "")
            try:
                rest = {key: value for key, value in job.items() if key not in _ON_CREATE and key != "deliver"}
                if rest:
                    made = engine.update(agent, job_id, rest)
                kept_row = kept(opened).keep(agent=agent, job_id=job_id, **row)
            except BaseException:
                engine.remove(agent, job_id)
                raise
            return {"loop": _shown(dict(made, profile=agent), kept_row)}

    @router.put("/loops/{agent}/{job_id}")
    def change_loop(agent: str, job_id: str, payload: dict = Body(...)) -> dict:
        """Change a Loop's fields and its row. Only what is sent changes."""
        with store() as opened, refusals():
            job, row = _split(payload, making=False)
            engine = ENGINE
            found = _owned(engine, agent, job_id)
            before = kept(opened).get(agent, job_id)
            merged = {"budget": None, "result": "quiet", "session_id": ""}
            if before is not None:
                merged.update(budget=before.budget, result=before.result, session_id=before.session_id)
            merged.update(row)
            loop_rules.Loops.check_row(agent=agent, **merged)
            if job:
                found = engine.update(agent, job_id, job)
            kept_row = kept(opened).keep(agent=agent, job_id=job_id, **merged) if row or before is not None else None
            return {"loop": _shown(dict(found, profile=agent), kept_row)}

    def _act(agent: str, job_id: str, act: str) -> dict:
        with store() as opened, refusals():
            engine = ENGINE
            _owned(engine, agent, job_id)
            done = getattr(engine, act)(agent, job_id)
            return {"loop": _shown(dict(done or {}, profile=agent), kept(opened).get(agent, job_id))}

    @router.post("/loops/{agent}/{job_id}/pause")
    def pause_loop(agent: str, job_id: str) -> dict:
        return _act(agent, job_id, "pause")

    @router.post("/loops/{agent}/{job_id}/resume")
    def resume_loop(agent: str, job_id: str) -> dict:
        """"Go on": the Loop runs on its schedule again."""
        return _act(agent, job_id, "resume")

    @router.post("/loops/{agent}/{job_id}/run")
    def run_loop(agent: str, job_id: str) -> dict:
        return _act(agent, job_id, "run")

    @router.delete("/loops/{agent}/{job_id}")
    def remove_loop(agent: str, job_id: str) -> dict:
        with store() as opened, refusals():
            engine = ENGINE
            _owned(engine, agent, job_id)
            engine.remove(agent, job_id)
            kept(opened).forget(agent, job_id)
            return {"ok": True}

    return router
