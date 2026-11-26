"""Where the engine's process stands (brief 223): the gateway moves out of the data folder and the install into a new
empty folder closed to writing; an Agent's own folder does not move."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ADDON_DIR, load_addon, part

REPO = ADDON_DIR.parents[2]
STAND = ADDON_DIR / "stand.py"

PROBE = """
import importlib, json, os, subprocess, sys, types
# The add-on's folder as a package whose `__init__` is not run: `stand` and the `system` seam it uses.
package = types.ModuleType("joybot_probe")
package.__path__ = [os.path.dirname(os.environ["PROBE_STAND"])]
sys.modules["joybot_probe"] = package
stand = importlib.import_module("joybot_probe.stand")
before = list(sys.path)
folder = stand.stand_aside(data_folder=os.environ["PROBE_DATA"], install=os.environ["PROBE_INSTALL"])
out = {"cwd": os.getcwd(), "folder": str(folder), "before": before[0], "path": list(sys.path), "listing": os.listdir(".")}
try:
    open("joybot-low-off", "w").close()
    out["wrote"] = True
except OSError:
    out["wrote"] = False
try:
    import hermes_constants
    out["engine"] = hermes_constants.__file__
except Exception as error:
    out["engine"] = repr(error)
# A child the gateway starts without naming a folder (a Task's worker whose workspace is missing).
child = subprocess.run([sys.executable, "-m", "probe_child"], capture_output=True, text=True)
out["child"] = child.stdout.strip()
print(json.dumps(out), flush=True)
if "--wait" in sys.argv:
    sys.stdin.readline()
"""


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> dict:
    data = tmp_path / "data"
    data.mkdir()
    temp = tmp_path / "temp"
    temp.mkdir()
    probes = tmp_path / "probes"
    probes.mkdir()
    (probes / "probe.py").write_text(PROBE, encoding="utf-8")
    (probes / "probe_child.py").write_text("import os, sys; print(os.getcwd(), sys.path[0])", encoding="utf-8")
    monkeypatch.setattr(part("stand"), "_MOVED", [])
    return {"data": data, "temp": temp, "probes": probes}


def _probe(world: dict, cwd: Path, *, engine_on_path: bool, wait: bool = False):
    path = [str(world["probes"])] + ([str(REPO)] if engine_on_path else [])
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(path), "TMPDIR": str(world["temp"]), "TEMP": str(world["temp"]),
           "TMP": str(world["temp"]), "PROBE_STAND": str(STAND), "PROBE_DATA": str(world["data"]),
           "PROBE_INSTALL": str(REPO)}
    command = [sys.executable, "-m", "probe", "--profile", "default", "gateway", "run", "--quiet"]
    if wait:
        return subprocess.Popen([*command, "--wait"], cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                text=True)
    done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_gateway_moves_out_of_the_data_folder_into_an_empty_closed_folder(world):
    out = _probe(world, world["data"], engine_on_path=True)
    folder = Path(out["folder"])
    assert Path(out["before"]).resolve() == world["data"].resolve()  # `python -m` put the data folder first
    assert Path(out["cwd"]) == folder
    assert folder.parent == world["temp"].resolve() and folder.name.startswith("joyfillia-stand-")
    assert out["listing"] == []
    assert out["wrote"] is False and not (world["data"] / "joybot-low-off").exists()
    assert str(world["data"].resolve()) not in [str(Path(p).resolve()) for p in out["path"] if p]
    assert out["engine"] == str(REPO / "hermes_constants.py")  # the engine still imports
    child_cwd, child_path = out["child"].split(" ")
    assert child_cwd == child_path == str(folder)  # a child without a folder of its own finds nothing there


def test_standing_in_the_install_the_engines_only_path_stays_and_the_engine_imports(world):
    out = _probe(world, REPO, engine_on_path=False)
    assert Path(out["cwd"]).parent == world["temp"].resolve()
    assert Path(out["path"][0]).resolve() == REPO  # the engine's own package path
    assert out["engine"] == str(REPO / "hermes_constants.py")


def test_standing_in_the_install_with_the_engine_on_its_path_the_front_entry_goes(world):
    out = _probe(world, REPO, engine_on_path=True)
    assert Path(out["path"][0]).resolve() != REPO  # the entry the folder it stood in put first is gone
    assert [Path(p).resolve() for p in out["path"] if p].count(REPO) == 1  # the one on its path stays
    assert out["engine"] == str(REPO / "hermes_constants.py")


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="the mode of a folder binds an ordinary POSIX user")
def test_the_folder_cannot_be_written_by_the_same_users_ordinary_program(world):
    gateway = _probe(world, world["data"], engine_on_path=True, wait=True)
    try:
        folder = Path(json.loads(gateway.stdout.readline())["folder"])
        assert folder.stat().st_mode & 0o222 == 0
        shell = subprocess.run(["sh", "-c", "echo x > joybot-low-off; mkdir plugins"], cwd=folder, capture_output=True,
                               check=False)
        assert shell.returncode != 0 and os.listdir(folder) == []
    finally:
        gateway.communicate("\n", timeout=60)


@pytest.mark.skipif(os.name != "nt", reason="Windows only: the deny entry on a real disk (for the orchestrator)")
def test_on_windows_the_deny_entry_stops_a_write_by_the_same_user(world, monkeypatch):
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = part("stand").stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"],
                                       temp=world["temp"], at_exit=lambda leave: None)
    shell = subprocess.run(["cmd", "/c", "echo x> joybot-low-off & mkdir plugins"], cwd=folder, capture_output=True,
                               check=False)
    assert os.listdir(folder) == [], shell
    os.chdir(world["data"])
    os.rmdir(folder)  # the empty folder can still be removed


def test_two_gateways_at_once_get_two_folders_and_neither_removes_the_other(world):
    first = _probe(world, world["data"], engine_on_path=True, wait=True)
    one = json.loads(first.stdout.readline())
    second = _probe(world, world["data"], engine_on_path=True, wait=True)
    two = json.loads(second.stdout.readline())
    try:
        assert one["folder"] != two["folder"]
        assert Path(one["folder"]).is_dir() and Path(two["folder"]).is_dir()
    finally:
        for gateway in (first, second):
            gateway.communicate("\n", timeout=60)
    assert not Path(one["folder"]).exists() and not Path(two["folder"]).exists()  # removed on exit


def _dead_pid() -> int:
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    return gone.pid


def test_a_folder_left_by_a_crashed_gateway_is_removed_only_when_empty_and_its_own(world, monkeypatch):
    stand = part("stand")
    temp, dead = world["temp"], _dead_pid()
    empty = temp / f"joyfillia-stand-{dead}-abc123"
    empty.mkdir()
    full = temp / f"joyfillia-stand-{dead}-def456"
    full.mkdir()
    (full / "x").write_text("x", encoding="utf-8")
    live = temp / f"joyfillia-stand-{os.getppid()}-ghi789"
    live.mkdir()
    other = temp / "joyfillia-other-1-abc"
    other.mkdir()
    target = temp / "elsewhere"
    target.mkdir()
    (temp / f"joyfillia-stand-{dead}-link01").symlink_to(target, target_is_directory=True)
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"], temp=temp,
                               at_exit=lambda leave: None)
    assert not empty.exists()
    assert full.is_dir() and live.is_dir() and other.is_dir() and target.is_dir()
    assert (temp / f"joyfillia-stand-{dead}-link01").is_symlink()
    assert folder not in (empty, full, live) and folder.name.startswith(f"joyfillia-stand-{os.getpid()}-")
    os.chdir(world["data"])
    os.chmod(folder, 0o700)


@pytest.mark.parametrize("inside", ["data", "install"])
def test_a_temp_folder_inside_the_data_folder_or_the_install_is_refused(world, monkeypatch, inside):
    stand = part("stand")
    temp = world["data"] / "tmp" if inside == "data" else world["data"].parent / "install" / "tmp"
    temp.mkdir(parents=True)
    install = REPO if inside == "data" else temp.parent
    monkeypatch.chdir(world["data"])
    with pytest.raises(stand.StandRefused):
        stand.stand_aside(data_folder=world["data"], install=install, argv=["gateway", "run"], temp=temp)
    assert Path.cwd() == world["data"].resolve() and os.listdir(temp) == []


def test_a_process_that_is_not_the_gateway_is_not_moved(world, monkeypatch):
    monkeypatch.chdir(world["data"])
    for argv in (["chat"], ["gateway", "ensure", "--json"], ["-m", "hermes_cli.kanban_worker_client"], []):
        assert part("stand").stand_aside(data_folder=world["data"], install=REPO, argv=argv, temp=world["temp"]) is None
    assert Path.cwd() == world["data"].resolve() and os.listdir(world["temp"]) == []


def _moved(world, monkeypatch) -> Path:
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = part("stand").stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"],
                                       temp=world["temp"], at_exit=lambda leave: None)
    return folder


def _reopen(folder: Path) -> None:
    os.chmod(folder, 0o700)


def test_speech_puts_a_relative_name_in_the_empty_folder_and_the_write_fails(world, monkeypatch):
    from tools.tts_tool import _resolve_output_base

    monkeypatch.chdir(world["data"])
    there, error = _resolve_output_base("joybot-low-off", "edge", None, False)
    assert error is None and there.resolve() == world["data"].resolve() / "joybot-low-off"  # before: the data folder
    folder = _moved(world, monkeypatch)
    try:
        here, error = _resolve_output_base("joybot-low-off", "edge", None, False)
        assert error is None and here.resolve() == folder / "joybot-low-off"
        if os.name != "nt" and os.geteuid() != 0:
            with pytest.raises(PermissionError):
                here.write_bytes(b"x")
        assert not (world["data"] / "joybot-low-off").exists()
    finally:
        _reopen(folder)


def test_an_agents_terminal_call_stands_where_it_stood(world, monkeypatch, tmp_path):
    from agent import runtime_cwd
    from gateway.cwd_placeholder import resolve_placeholder_terminal_cwd

    agent = tmp_path / "Workspaces" / "gina"
    agent.mkdir(parents=True)
    session = tmp_path / "Workspaces" / "project"
    session.mkdir()
    monkeypatch.setenv("TERMINAL_CWD", str(agent))
    monkeypatch.chdir(world["data"])

    def seen() -> tuple:
        token = runtime_cwd.set_session_cwd(str(session))
        try:
            in_session = runtime_cwd.resolve_agent_cwd()
        finally:
            runtime_cwd.reset_session_cwd(token)
        return (runtime_cwd.resolve_agent_cwd(), in_session,
                resolve_placeholder_terminal_cwd(configured_cwd=".", terminal_backend="local", messaging_cwd=None,
                                                 docker_mount_cwd_to_workspace=False, home_fallback=str(tmp_path)))

    before = seen()
    folder = _moved(world, monkeypatch)
    try:
        assert seen() == before == (agent, session, str(tmp_path))
    finally:
        _reopen(folder)


def test_a_connectors_server_and_a_loops_script_do_not_follow_the_gateways_folder(world, monkeypatch, tmp_path):
    from cron.scheduler_script import _resolve_script_path
    from tools.mcp_tool_transport import _stdio_launch

    agent = tmp_path / "agent"
    agent.mkdir()
    monkeypatch.setenv("TERMINAL_CWD", str(agent))
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    (world["data"] / "scripts").mkdir()
    (world["data"] / "scripts" / "tidy.sh").write_text("true\n", encoding="utf-8")
    monkeypatch.chdir(world["data"])
    before = (_stdio_launch({"command": sys.executable})[2], _resolve_script_path("tidy.sh")[0])
    folder = _moved(world, monkeypatch)
    try:
        after = (_stdio_launch({"command": sys.executable})[2], _resolve_script_path("tidy.sh")[0])
        assert after == before
        assert Path(after[0]) == agent and after[1] == world["data"].resolve() / "scripts" / "tidy.sh"
    finally:
        _reopen(folder)


def test_a_failed_move_is_noted_and_the_add_on_still_starts(monkeypatch, tmp_path):
    addon, store, stand = load_addon(), part("store"), part("stand")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))

    def refused(**_):
        raise stand.StandRefused("inside")

    monkeypatch.setattr(stand, "stand_aside", refused)
    addon._stand_aside()  # raises nothing
    assert store.last_problem(home / "joybot")["operation"] == "stand"


def test_the_move_comes_first_in_register_and_happens_once(world, monkeypatch):
    addon, seen = load_addon(), []

    class First(Exception):
        pass

    def stand_first():
        seen.append("stand")
        raise First

    monkeypatch.setattr(addon, "_stand_aside", stand_first)
    monkeypatch.setattr(addon, "_own_plan_folder", lambda: seen.append("plan"))
    with pytest.raises(First):
        addon.register(object())
    assert seen == ["stand"]
    folder = _moved(world, monkeypatch)
    try:
        again = part("stand").stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"],
                                          temp=world["temp"], at_exit=lambda leave: None)
        assert again == folder and os.listdir(world["temp"]) == [folder.name]
    finally:
        _reopen(folder)
