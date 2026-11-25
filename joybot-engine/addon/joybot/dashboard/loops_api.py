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

import threading
from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from dataclasses import asdict
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Body, Query

from .. import budget as budget_rules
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

    # Read only (stage 5, 12b): the record of runs and the planned ones, in the Agent's own profile, as the
    # engine's run-history route reads them (`_owner_home_scope`).

    def executions(self, agent: str, job_id: str, since: datetime, until: datetime) -> list[dict]:
        """The engine's record of the job's runs claimed in [since, until), newest first, at most `MOST_RECORDS`."""
        from cron.executions import list_executions
        from hermes_cli.web_routers import cron

        rows: list[dict] = []
        before = until.isoformat()
        with cron._owner_home_scope(agent):
            while len(rows) < MOST_RECORDS:
                page = list_executions(job_id=job_id, limit=500, before_claimed_at=before)
                rows.extend(page)
                oldest = _when(page[-1].get("claimed_at")) if page else None
                if len(page) < 500 or oldest is None or oldest < since:
                    break
                before = str(page[-1]["claimed_at"])
        return [row for row in rows[:MOST_RECORDS] if (_when(row.get("claimed_at")) or since) >= since]

    def planned(self, agent: str, job: Mapping[str, Any], end: datetime) -> tuple[list[datetime], bool]:
        """The job's planned runs until `end`, from its next run, each by the engine's own `compute_next_run`."""
        from cron.jobs import compute_next_run
        from hermes_cli.web_routers import cron

        schedule, zone = job.get("schedule"), job.get("timezone")

        def step(after: datetime) -> datetime | None:
            return _when(compute_next_run(schedule, after.isoformat(), timezone=zone))

        with cron._owner_home_scope(agent):
            return loop_rules.planned_runs(_when(job.get("next_run_at")), step, end)

    def zone(self, agent: str, job: Mapping[str, Any]) -> Any:
        """The zone the job's schedule is said in, as the engine decides it (`compute_next_run`): its own, else
        the Agent's profile's; None for this computer's own clock."""
        from cron import jobs_time
        from hermes_cli.web_routers import cron
        from hermes_time import get_timezone

        with cron._owner_home_scope(agent):
            return jobs_time.zone_for_job(job.get("timezone")) or get_timezone()


MOST_RECORDS = 2500
"""Runs read from the engine's record for one Loop's week at most (a Loop every five minutes, near nine days)."""


def _when(value: object) -> datetime | None:
    """A time the engine wrote, with its zone; None when it cannot be read so."""
    if not isinstance(value, str):
        return None
    try:
        at = datetime.fromisoformat(value)
    except ValueError:
        return None
    return at if at.tzinfo is not None else None


ENGINE: Any = EngineJobs()

KEPT_S = 600.0
"""How long a Loop's planned runs for a week are kept: they change only when the Loop does (its schedule, zone,
next run or state, all in the key), and this bounds the rest (a change of the profile's zone)."""
MOST_KEPT = 50
"""Loop-weeks kept at most (each is up to `loops.MOST_STEPS` times, about 115 KB). Past it the one asked for least
recently is let go, so a caller asking for a thousand different weeks holds fifty."""
_PLANNED: dict[tuple, tuple[float, list[datetime], bool]] = {}
"""What is kept, oldest-asked first (a dict keeps its order; an entry asked for again moves to the end)."""
_PLANNED_LOCK = threading.Lock()
"""One lock around `_PLANNED`: the doors are served from several threads. Held for the table only, never while
the engine works a week out."""


def _clock() -> float:
    import time

    return time.monotonic()


def _planned(agent: str, job: Mapping[str, Any], end: datetime) -> tuple[list[datetime], bool]:
    """The engine's planned runs of the job until `end`, kept until the Loop changes (or `KEPT_S` passes). The
    week's end is part of what an answer is kept under: another week of the same Loop is another answer."""
    import json

    key = (agent, str(job.get("id") or ""), json.dumps(job.get("schedule"), sort_keys=True, default=str),
           str(job.get("timezone")), str(job.get("next_run_at")), str(job.get("state")), str(job.get("enabled")),
           end.isoformat())
    now = _clock()
    with _PLANNED_LOCK:
        found = _PLANNED.pop(key, None)
        if found is not None and now - found[0] <= KEPT_S:
            _PLANNED[key] = found
            return list(found[1]), found[2]
    planned, cut = ENGINE.planned(agent, job, end)
    with _PLANNED_LOCK:
        _PLANNED.pop(key, None)
        while len(_PLANNED) >= MOST_KEPT:
            del _PLANNED[next(iter(_PLANNED))]
        _PLANNED[key] = (now, list(planned), cut)
    return planned, cut


"""The engine the doors use, looked up on every call."""


def _shown(job: Mapping[str, Any], row: loop_rules.Loop | None, opened: Any) -> dict:
    shown = {key: job.get(key) for key in SHOWN}
    shown["agent"] = str(job.get("profile") or "")
    shown["loop"] = None if row is None else {key: value for key, value in asdict(row).items() if key in _CHANGED_ROW}
    # What the Loops screen says of it (stage 5, 12b): the rules' answers, never worked out on the screen.
    try:
        zone = ENGINE.zone(shown["agent"], job)
    except Exception:
        shown["schedule_words"] = loop_rules.CANNOT_SAY  # whose clock it is cannot be said: so neither can the time
    else:
        shown["schedule_words"] = loop_rules.schedule_words(job.get("schedule"), zone)
    shown["budget_per_run"] = budget_rules.DEFAULT_LOOP if row is None or row.budget is None else row.budget
    shown["uses_apps"] = loop_rules.uses_apps(opened, shown["agent"])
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
    if not isinstance(job, Mapping) or job.get("profile") != agent or job.get("id") != job_id:
        raise LookupError(f"{agent} has no Loop {job_id}.")
    return dict(job)


def _week_of(job: Mapping[str, Any], bounds: list[datetime], kept_loops: loop_rules.Loops) -> dict:
    """One Loop's cards for the week: `loops.py` says how each past run ended and lays the cards out."""
    agent, job_id = str(job.get("profile") or ""), str(job.get("id") or "")
    cut = False
    try:
        records = ENGINE.executions(agent, job_id, bounds[0], bounds[-1])
    except Exception:
        records, cut = [], True
    if len(records) >= MOST_RECORDS:
        cut = True  # older runs of this week may not have been read
    notes = kept_loops.run_notes([str(row.get("id")) for row in records if row.get("id")])
    past = []
    for row in records:
        state = loop_rules.past_state(row.get("status"), notes.get(str(row.get("id") or ""), set()))
        when = _when(row.get("started_at")) or _when(row.get("claimed_at"))
        if state is not None and when is not None:
            past.append((when, state))
    planned: list[datetime] = []
    if job.get("enabled") is not False and job.get("state") != "paused":
        try:
            planned, cut_planned = _planned(agent, job, bounds[-1])
        except Exception:
            planned, cut_planned = [], True
        cut = cut or cut_planned
    days, more = loop_rules.week_cards(bounds, past, planned)
    return {
        "agent": agent, "id": job_id, "more": more, "cut": cut,
        "days": [[{"at": at.isoformat(), "state": state} for at, state in cards] for cards in days],
    }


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
            return {"loops": [_shown(job, rows.get((str(job.get("profile") or ""), str(job.get("id") or ""))), opened)
                              for job in jobs if isinstance(job, Mapping)],
                    "default_budget_per_run": budget_rules.DEFAULT_LOOP}

    @router.get("/loops/runs")
    def week_runs(day: list[str] = Query(default=[])) -> dict:
        """Each Loop's runs in the week the screen names (`day`: the start of each of its seven days and the end
        of the last): past ones as the engine recorded them, with this add-on's notes (over its Budget, nothing
        new), and planned ones from the engine's next-run function. Read only; capped (`loops.MOST_STEPS`,
        `loops.MOST_PER_DAY`, `MOST_RECORDS`). A Loop whose record cannot be read is answered with what can be,
        and `cut`."""
        with store() as opened, refusals():
            bounds = loop_rules.week_bounds(day)
            kept_loops = kept(opened)
            answered = []
            for job in ENGINE.list():
                if isinstance(job, Mapping):
                    answered.append(_week_of(job, bounds, kept_loops))
            return {"loops": answered}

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
            return {"loop": _shown(dict(made, profile=agent), kept_row, opened)}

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
            return {"loop": _shown(dict(found, profile=agent), kept_row, opened)}

    def _act(agent: str, job_id: str, act: str) -> dict:
        with store() as opened, refusals():
            engine = ENGINE
            _owned(engine, agent, job_id)
            done = getattr(engine, act)(agent, job_id)
            return {"loop": _shown(dict(done or {}, profile=agent), kept(opened).get(agent, job_id), opened)}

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
