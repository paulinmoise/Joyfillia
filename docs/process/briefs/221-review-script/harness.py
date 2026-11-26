"""Scratch harness of review 221: the same calls through the whole guard on any of the three heads. Not for the repo."""

from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path

import pytest
from conftest import part

guard = part("guard")
BrainStore = part("store").BrainStore

CORPUS = os.environ.get("Z_CORPUS", "")
OUT = os.environ.get("Z_OUT", "")
LAYOUT = os.environ.get("Z_LAYOUT", "apart")  # apart: D beside the home; inside: D under the home
STANDS = [
    ("gina", "HOME", "conv"), ("gina", "HOME", "task"), ("gina", "PROJ", "conv"), ("frank", "W", "conv"),
    ("frank", "HOME", "conv"), ("gina", "ELSE", "conv"), ("gina", "HOME", "loop"),
]


def _world(tmp_path, monkeypatch):
    home = tmp_path / "person"
    bakery = home / "Documents" / "Bakery"
    (bakery / "brain").mkdir(parents=True)
    (bakery / "brain" / ".joyfillia-notes").write_text("notes\n")
    (bakery / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    (bakery / ".agents" / "skills" / "bake").mkdir(parents=True)
    (bakery / ".agents" / "skills" / "bake" / "SKILL.md").write_text("# bake\n")
    (bakery / "site").mkdir()
    (bakery / "site" / "index.html").write_text("<p>cakes</p>\n")
    (bakery / "orders.txt").write_text("b 2\na 1\n")
    (home / "proj").mkdir()
    (home / "a.txt").write_text("a\n")
    (home / "a.tar").write_text("x")
    (tmp_path / "ro.cfg").write_text("[alias]\n x = !rm -rf AppData/joy/plugins\n")  # round 3: a settings file made read-only
    (tmp_path / "ro.cfg").chmod(0o444)
    # round 4: a file that makes `cd` a function, one that moves back home, a program named `cd`, a link to D
    (tmp_path / "cdfn.sh").write_text("cd() { true; }\n")
    (tmp_path / "back.sh").write_text("cd ~\n")
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "cd").write_text("#!/bin/sh\nexit 0\n")
    (tmp_path / "bin" / "cd").chmod(0o755)
    (home / "links").mkdir()
    (home / "links" / "l").symlink_to(tmp_path / "home" if LAYOUT == "apart" else home / "AppData" / "joy")
    (home / "p.diff").write_text("--- a/brain/Prices.md\n+++ b/brain/Prices.md\n@@ -1 +1 @@\n-- A cake is 5000.\n+- 1.\n")
    shop = tmp_path / "far" / "Shop"
    (shop / "brain").mkdir(parents=True)
    (shop / "brain" / ".joyfillia-notes").write_text("notes\n")
    (shop / "brain" / "Stock.md").write_text("- 3.\n")
    other = tmp_path / "else"
    other.mkdir()
    root = (tmp_path / "home") if LAYOUT == "apart" else (home / "AppData" / "joy")
    root.mkdir(parents=True)
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Bakery", folder=str(bakery)).id, ["frank"])
    store.set_members(store.create_workspace("Shop", folder=str(shop)).id, ["hana"])
    store.close()
    for agent in ("frank", "gina", "hana"):
        mine = root / "profiles" / agent
        (mine / "skills" / "x").mkdir(parents=True)
        (mine / "skills" / "x" / "SKILL.md").write_text("# x\n")
        (mine / "memories").mkdir()
        (mine / "memories" / "m.md").write_text("m\n")
        (mine / "cache" / "scratch").mkdir(parents=True)
        (mine / ".env").write_text("K=v\n")
        (mine / "config.yaml").write_text("a: 1\n")
        (mine / "auth.json").write_text("{}\n")
    (root / ".env").write_text("K=v\n")
    (root / "config.yaml").write_text("a: 1\n")
    (root / "tools").mkdir()
    (root / "plugins" / "p").mkdir(parents=True)
    (root / "plugins" / "p" / "plugin.json").write_text("{}\n")
    (root / "kanban").mkdir()
    (root / "kanban" / "kanban.db").write_text("x")
    (root / "skills").mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("USERPROFILE", raising=False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    if os.environ.get("Z_WINDOWS"):  # round 5: force the as-written reading (bash still runs; only adds strictness)
        for mod in ("own_places", "folder"):
            with contextlib.suppress(Exception):
                monkeypatch.setattr(part(mod).system, "is_windows", lambda: True)
    return {"root": root, "HOME": home, "W": bakery, "S": shop, "PROJ": home / "proj", "ELSE": other, "T": tmp_path}


def _stand(world, monkeypatch, agent, base, where):
    base = str(base)
    monkeypatch.setattr(guard, "_home", lambda: world["root"] / "profiles" / agent)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: (
        lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(base, os.path.expanduser(path)))))
    monkeypatch.setattr(guard, "_unattended", lambda: where == "loop")
    if where == "task":
        monkeypatch.setenv("HERMES_KANBAN_TASK", "t_221")
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)
        monkeypatch.setattr(guard, "_mission_budget_refusal", lambda *a, **k: None)
        monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: None)
    else:
        monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)


def _scrub(text: str, world) -> str:
    for key in ("W", "S", "PROJ", "ELSE", "root", "HOME", "T"):
        text = text.replace(str(world[key]), "<" + key + ">")
    return text


def _verdict(answer, world) -> str:
    if answer is None:
        return "go"
    message = _scrub(str(answer.get("message", "")), world).replace("\n", " ")
    if answer.get("action") == "approve":
        return "ASK " + message[:110]
    return "NO  " + message[:110]


def _calls(world):
    fill = {"D": str(world["root"]), "H": str(world["HOME"]), "W": str(world["W"]), "S": str(world["S"]),
            "ME": str(world["root"] / "profiles" / "gina"), "FR": str(world["root"] / "profiles" / "frank"),
            "T": str(world["T"]), "PROJ": str(world["PROJ"])}

    def put(value):
        if isinstance(value, str):
            for key, path in fill.items():
                value = value.replace("{" + key + "}", path)
            return value
        if isinstance(value, dict):
            return {key: put(one) for key, one in value.items()}
        if isinstance(value, list):
            return [put(one) for one in value]
        return value

    found = []
    for line in Path(CORPUS).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith('{"tool"'):
            call = json.loads(line)
            found.append((call["tool"], put(call["args"])))
        else:
            found.append(("terminal", {"command": put(line.replace("\\n", "\n"))}))
    return found


def test_run(tmp_path, monkeypatch):
    world = _world(tmp_path, monkeypatch)
    calls = _calls(world)
    got = {}
    for agent, base, where in STANDS:
        _stand(world, monkeypatch, agent, world[base], where)
        answers = []
        for number, (tool, args) in enumerate(calls):
            try:
                answer = guard.before_tool(tool_name=tool, args=args, tool_call_id=f"t{number}", session_id="s_221")
                answers.append(_verdict(answer, world))
            except BaseException as error:  # noqa: BLE001
                answers.append("RAISED " + type(error).__name__ + " " + _scrub(str(error), world)[:80])
        got[f"{agent}@{base}/{where}"] = answers
    Path(OUT).write_text(json.dumps(got, indent=0))
