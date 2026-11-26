"""Scratch harness of review 221, round 2: how long the whole guard takes for one crafted command line.
Z_LINES: a file, one `name<TAB>python expression` a line, the expression giving the command (n is Z_SIZE, the
length aimed at; W, D, H the Workspace's folder, the data folder, the home). Z_OUT: JSON of seconds and verdicts.
Each call is stopped after Z_LIMIT seconds. Not for the repo's suite."""

from __future__ import annotations

import json
import os
import signal
import time
from pathlib import Path

import test_zz221 as base  # run.sh copies harness.py under this name

guard = base.guard


class _Stop(BaseException):
    pass


def _stop(*_):
    raise _Stop


def test_time(tmp_path, monkeypatch):
    world = base._world(tmp_path, monkeypatch)
    agent, stand, where = os.environ.get("Z_STAND", "gina HOME conv").split()
    base._stand(world, monkeypatch, agent, world[stand], where)
    n, limit = int(os.environ.get("Z_SIZE", "32000")), int(os.environ.get("Z_LIMIT", "30"))
    names = {"n": n, "W": str(world["W"]), "D": str(world["root"]), "H": str(world["HOME"])}
    got = {}
    signal.signal(signal.SIGALRM, _stop)
    for number, row in enumerate(Path(os.environ["Z_LINES"]).read_text(encoding="utf-8").splitlines()):
        if not row.strip() or row.startswith("#"):
            continue
        name, make = row.split("\t", 1)
        line = eval(make, dict(names))[:200_000]
        started = time.perf_counter()
        signal.alarm(limit)
        try:
            answer = guard.before_tool(tool_name="terminal", args={"command": line}, tool_call_id=f"z{number}", session_id="s_221")
            verdict = base._verdict(answer, world)[:60]
        except _Stop:
            verdict = f"STOPPED after {limit} s"
        except BaseException as error:  # noqa: BLE001
            verdict = "RAISED " + type(error).__name__
        finally:
            signal.alarm(0)
        got[name] = [round(time.perf_counter() - started, 2), len(line), verdict]
    Path(os.environ["Z_OUT"]).write_text(json.dumps(got, indent=0))
