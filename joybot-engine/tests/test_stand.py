"""Where the engine's process stands (brief 223): the gateway moves out of the data folder and the install into a new
empty folder closed to writing, as it starts; an Agent's own folder does not move. The gateway tests start the engine's
real entry (`python -m hermes_cli.main ... gateway run`, as a service starts it) and send it no message."""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import ADDON_DIR, load_addon, part

REPO = ADDON_DIR.parents[2]
PLANTED = "joyfillia_planted_223"

# A test-only plugin, loaded by the engine with its general plugins right after `joybot_stand` (they load by name):
# it writes down where the gateway stands, its module path, and whether a module planted in the data folder imports.
PROBE = """
import importlib, json, os, sys
from pathlib import Path


def register(ctx):
    out = {"cwd": os.getcwd(), "path": list(sys.path), "pid": os.getpid()}
    try:
        importlib.import_module("PLANTED_NAME")
        out["planted"] = True
    except ImportError:
        out["planted"] = False
    try:
        importlib.import_module("hermes_cli.gateway_runtime_start")
        out["engine"] = True
    except Exception as error:
        out["engine"] = repr(error)
    # Written beside, then put in place whole: the test reads the file as soon as it is there (brief 340).
    done = Path(os.environ["STAND_PROBE_OUT"])
    done.with_name(done.name + ".part").write_text(json.dumps(out), encoding="utf-8")
    os.replace(done.with_name(done.name + ".part"), done)
""".replace("PLANTED_NAME", PLANTED)


def _within(path: str | Path, folder: Path) -> bool:
    where = Path(path).resolve()
    return where == folder.resolve() or folder.resolve() in where.parents


def _data_folder(tmp_path: Path, name: str = "data", *, piece: bool = True) -> Path:
    attach = part("attach")
    data = tmp_path / name
    data.mkdir()
    attach.place_copy(ADDON_DIR, data / "plugins" / attach.ADDON_NAME)
    if piece:
        attach.place_stand_start(data)
    probe = data / "plugins" / "zz_probe"
    probe.mkdir()
    (probe / "plugin.yaml").write_text('name: zz_probe\nversion: "1"\nkind: standalone\n', encoding="utf-8")
    (probe / "__init__.py").write_text(PROBE, encoding="utf-8")

    def enable(settings: dict) -> bool:
        plugins = settings.get("plugins") if isinstance(settings.get("plugins"), dict) else {}
        settings["plugins"] = {**plugins, "enabled": [*plugins.get("enabled", []), "zz_probe"]}
        return True

    attach.edit_settings(data, enable)
    (data / f"{PLANTED}.py").write_text(f"open({str(tmp_path / 'planted-ran')!r}, 'w').close()\n", encoding="utf-8")
    return data


@contextlib.contextmanager
def _gateway(tmp_path: Path, data: Path, *, cwd: Path, temp: Path, engine_on_path: bool = True):
    """The engine's real gateway, started as its service starts it, until the probe has written; then stopped."""
    out = data.parent / f"{data.name}-probe.json"
    env = {**os.environ, "HERMES_HOME": str(data), "TMPDIR": str(temp), "TEMP": str(temp), "TMP": str(temp),
           "STAND_PROBE_OUT": str(out)}
    env.pop("PYTHONPATH", None)
    if engine_on_path:
        env["PYTHONPATH"] = str(REPO)  # the Windows launchers set it so (hermes_cli/gateway_windows.py:752)
    log = (data.parent / f"{data.name}-gateway.log").open("wb")
    gateway = subprocess.Popen([sys.executable, "-m", "hermes_cli.main", "--profile", "default", "gateway", "run",
                                "--quiet"], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    try:
        deadline = time.monotonic() + 300  # a bound for a stuck start, not a measure of speed
        while not out.exists() and gateway.poll() is None and time.monotonic() < deadline:
            time.sleep(0.2)
        assert out.exists(), (data.parent / f"{data.name}-gateway.log").read_text(errors="replace")[-3000:]
        seen = json.loads(out.read_text(encoding="utf-8"))
        # The process that answers is the gateway itself: on Windows `gateway.pid` is the environment's launcher,
        # which starts the real Python as its child, so the gateway says its own id.
        if Path(f"/proc/{gateway.pid}/cwd").exists():
            seen["proc_cwd"] = os.readlink(f"/proc/{gateway.pid}/cwd")
        yield seen
    finally:
        gateway.terminate()
        try:
            gateway.wait(timeout=60)
        except subprocess.TimeoutExpired:
            gateway.kill()
            gateway.wait()
        log.close()


def _held(folder: Path) -> bool:
    """Whether some program still holds `folder` open, so Windows would refuse to remove it (as the sweep's `rmdir`
    is refused). Asked as `rmdir` asks, for the right to delete, then let go: the folder is not removed. Elsewhere a
    folder is never held so."""
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes

    create = ctypes.windll.kernel32.CreateFileW
    create.restype = wintypes.HANDLE
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                       wintypes.DWORD, wintypes.HANDLE]
    delete, share_all, open_existing, backup_semantics = 0x00010000, 0x7, 3, 0x02000000
    handle = create(str(folder), delete, share_all, None, open_existing, backup_semantics, None)
    if handle == wintypes.HANDLE(-1).value:
        return ctypes.GetLastError() == 32  # ERROR_SHARING_VIOLATION: in use
    ctypes.windll.kernel32.CloseHandle(handle)
    return False


def _wait_until_free(folders: list[Path], limit: float = 60.0) -> None:
    """The ended gateways' folders, waited for until no program holds them. A gateway's own children (`git.exe`,
    `python3.exe` were seen) still stand in its folder for a moment after it is ended, longer on a slow machine, and
    the sweep rightly leaves a folder in use (brief 340). Past `limit` the test fails, naming what stands in it."""
    deadline = time.monotonic() + limit
    while any(_held(folder) for folder in folders):
        if time.monotonic() > deadline:
            import psutil

            names = set()
            for process in psutil.process_iter(["name"]):
                with contextlib.suppress(psutil.Error, OSError):
                    if any(Path(process.cwd()) == folder for folder in folders):
                        names.add(process.info["name"])
            pytest.fail(f"an ended gateway's folder was still held after {limit:.0f} s, by: "
                        f"{', '.join(sorted(names)) or 'no program that stands in it'}")
        time.sleep(0.05)


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> dict:
    data = tmp_path / "data"
    data.mkdir()
    temp = tmp_path / "temp"
    temp.mkdir()
    probes = tmp_path / "probes"
    probes.mkdir()
    (probes / "probe_child.py").write_text("import os, sys; print(os.getcwd(), sys.path[0])", encoding="utf-8")
    monkeypatch.setattr(part("stand"), "_MOVED", [])
    return {"data": data, "temp": temp, "probes": probes}


def test_the_real_gateway_moves_as_it_starts_with_no_message_and_the_data_folder_leaves_its_path(tmp_path):
    temp = tmp_path / "temp"
    temp.mkdir()
    data = _data_folder(tmp_path)
    with _gateway(tmp_path, data, cwd=data, temp=temp) as seen:
        folder = Path(seen["cwd"])
        assert folder.parent == temp.resolve() and folder.name.startswith(f"joyfillia-stand-{seen['pid']}-")
        assert seen.get("proc_cwd", str(folder)) == str(folder)
        assert os.listdir(folder) == []
        assert "" not in seen["path"]
        assert [entry for entry in seen["path"] if _within(entry, data)] == []
        assert seen["planted"] is False and not (tmp_path / "planted-ran").exists()
        assert seen["engine"] is True  # the engine still imports
        assert not (data / "joybot" / "stand-problem.json").exists()


def test_without_the_piece_the_real_gateway_stays_in_the_data_folder(tmp_path):
    temp = tmp_path / "temp"
    temp.mkdir()
    data = _data_folder(tmp_path, piece=False)
    with _gateway(tmp_path, data, cwd=data, temp=temp) as seen:
        assert Path(seen["cwd"]) == data.resolve()  # what the piece changes: before it, the gateway stood here
        assert seen["planted"] is True


def test_started_in_the_install_the_real_gateway_moves_and_keeps_the_engines_only_path(tmp_path):
    temp = tmp_path / "temp"
    temp.mkdir()
    data = _data_folder(tmp_path)
    with _gateway(tmp_path, data, cwd=REPO, temp=temp, engine_on_path=False) as seen:
        assert Path(seen["cwd"]).parent == temp.resolve()
        assert [Path(entry).resolve() for entry in seen["path"]].count(REPO) == 1  # the engine's own package road
        assert seen["engine"] is True


def test_two_real_gateways_at_once_get_two_folders_and_the_next_start_sweeps_both(tmp_path):
    temp = tmp_path / "temp"
    temp.mkdir()
    first, second = _data_folder(tmp_path, "one"), _data_folder(tmp_path, "two")
    with _gateway(tmp_path, first, cwd=first, temp=temp) as one, _gateway(tmp_path, second, cwd=second,
                                                                          temp=temp) as two:
        assert one["cwd"] != two["cwd"]
        assert Path(one["cwd"]).is_dir() and Path(two["cwd"]).is_dir()
    # The engine ends its gateway with `os._exit` (gateway/run.py:5194) and gives plugins no hook at its end, so the
    # empty, closed folders stay until the next gateway's sweep removes them (their processes are gone).
    _wait_until_free([Path(one["cwd"]), Path(two["cwd"])])
    third = _data_folder(tmp_path, "three")
    with _gateway(tmp_path, third, cwd=third, temp=temp) as three:
        assert not Path(one["cwd"]).exists() and not Path(two["cwd"]).exists()
        # Other programs make folders of their own in the temp folder (on Windows the launcher does): only ours count.
        assert [name for name in os.listdir(temp) if name.startswith("joyfillia-stand-")] == [Path(three["cwd"]).name]


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="the mode of a folder binds an ordinary POSIX user")
def test_the_folder_cannot_be_written_by_the_same_users_ordinary_program(tmp_path):
    temp = tmp_path / "temp"
    temp.mkdir()
    data = _data_folder(tmp_path)
    with _gateway(tmp_path, data, cwd=data, temp=temp) as seen:
        folder = Path(seen["cwd"])
        assert folder.stat().st_mode & 0o222 == 0
        shell = subprocess.run(["sh", "-c", "echo x > joybot-low-off; mkdir plugins"], cwd=folder, capture_output=True,
                               check=False)
        assert shell.returncode != 0 and os.listdir(folder) == []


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


def test_the_installer_gives_every_agent_the_piece_switched_on(tmp_path):
    attach = part("attach")
    root = tmp_path / "root"
    (root / "profiles" / "gina").mkdir(parents=True)
    (root / "profiles" / "gina" / "config.yaml").write_text("model: {}\n", encoding="utf-8")
    homes = attach.agent_homes(root)
    attach.attach_all(root, ADDON_DIR, write_setting=lambda home: False)
    for home in homes.values():
        assert (home / "plugins" / attach.STAND_START / "__init__.py").is_file()
        assert attach.STAND_START in attach.read_settings(home)["plugins"]["enabled"]


def test_the_path_is_cleaned_wherever_the_entries_stand(world, monkeypatch, tmp_path):
    stand = part("stand")
    data, install = world["data"].resolve(), (tmp_path / "install").resolve()
    (data / "hermes-agent").mkdir()
    venv = data / "hermes-agent" / "venv" / "site-packages"
    venv.mkdir(parents=True)
    home = (tmp_path / "home").resolve()
    home.mkdir()
    monkeypatch.setattr(sys, "path", [str(install), str(data), "", str(data / "plugins"), str(venv),
                                      str(home), *sys.path])
    stand.clean_path(home, data, data / "hermes-agent")
    assert sys.path[:2] == [str(install), str(venv)]  # the engine's road inside the data folder stays
    assert str(data) not in sys.path and str(data / "plugins") not in sys.path
    assert "" not in sys.path and str(home) not in sys.path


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
    # A live gateway's folder is one a living process stands in, named with that process's own id: on Windows the
    # sweep leaves it because Windows refuses to remove a folder a process stands in, on POSIX because the id lives.
    stander = subprocess.Popen([sys.executable, "-c", "import os, sys, time; p = os.path.join(sys.argv[1], 'joyfillia-stand-%d-ghi789' % os.getpid()); os.mkdir(p); os.chdir(p); print(p, flush=True); time.sleep(300)", str(temp)], stdout=subprocess.PIPE, text=True)
    live = Path(stander.stdout.readline().strip())
    assert live.is_dir()
    other = temp / "joyfillia-other-1-abc"
    other.mkdir()
    target = temp / "elsewhere"
    target.mkdir()
    (temp / f"joyfillia-stand-{dead}-link01").symlink_to(target, target_is_directory=True)
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    try:
        folder = stand.stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"], temp=temp,
                                   at_exit=lambda leave: None)
        assert live.is_dir()
    finally:
        stander.kill()
        stander.wait()
    assert not empty.exists()
    assert full.is_dir() and other.is_dir() and target.is_dir()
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


def test_a_failed_move_is_noted_kept_past_other_problems_and_cleared_by_a_good_move(world, monkeypatch):
    stand, store = part("stand"), part("store")
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    inside = world["data"] / "tmp"
    inside.mkdir()
    monkeypatch.chdir(world["data"])
    assert stand.start(argv=["gateway", "run"], temp=inside) is None  # refused: the gateway stays, nothing raises
    assert Path.cwd() == world["data"].resolve()
    addon = world["data"] / "joybot"
    assert store.last_problem(addon)["operation"] == "stand"
    store.note_problem(addon, agent="gina", operation="notes", error=ValueError())  # a later problem of another kind
    assert json.loads((addon / stand.RECORD).read_text(encoding="utf-8"))["error"] == "StandRefused"
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.start(argv=["gateway", "run"], temp=world["temp"])
    try:
        assert folder is not None and not (addon / stand.RECORD).exists()
    finally:
        _reopen(folder)


def test_a_failed_close_is_noted_and_the_gateway_still_moves(world, monkeypatch):
    stand, heard = part("stand"), []

    def refuse(folder):
        raise stand.StandOpen("no")

    monkeypatch.setattr(stand, "close", refuse)
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"], temp=world["temp"],
                               note=heard.append, at_exit=lambda leave: None)
    assert Path.cwd() == folder and [type(error) for error in heard] == [stand.StandOpen]


def test_the_sweep_never_removes_a_link_or_a_junction(world, monkeypatch):
    stand, system, temp, dead = part("stand"), part("system"), world["temp"], _dead_pid()
    removed = []
    monkeypatch.setattr(stand, "_remove_empty", removed.append)
    target = temp / "elsewhere"
    target.mkdir()
    link = temp / f"joyfillia-stand-{dead}-link01"
    link.symlink_to(target, target_is_directory=True)
    junction = temp / f"joyfillia-stand-{dead}-junc01"  # a folder the system reports as a junction (Windows)
    junction.mkdir()
    plain = temp / f"joyfillia-stand-{dead}-abc123"
    plain.mkdir()
    real_is_link = system.is_link
    monkeypatch.setattr(system, "is_link", lambda path: Path(path).name == junction.name or real_is_link(path))
    stand.sweep(temp)
    assert removed == [str(plain)]


def test_icacls_is_called_by_its_full_path_in_windows_own_folder(world, monkeypatch):
    stand, system, low, calls = part("stand"), part("system"), part("low"), []
    monkeypatch.setattr(system, "is_windows", lambda: True)
    monkeypatch.setattr(system, "system_folder", lambda: "/the-system/System32")
    monkeypatch.setattr(subprocess, "run", lambda argv, **kwargs: calls.append(argv) or subprocess.CompletedProcess(
        argv, 0, "", ""))
    stand.close(world["temp"])
    low._icacls(str(world["temp"]), "/setintegritylevel", "(OI)(CI)low")
    assert [argv[0] for argv in calls] == [os.path.join("/the-system/System32", "icacls.exe")] * 2
    assert calls[0][1:] == [str(world["temp"]), "/deny", "*S-1-1-0:(WD,AD)"]


def test_the_other_road_finds_the_gateway_already_moved_and_makes_no_second_folder(world, monkeypatch):
    folder = _moved(world, monkeypatch)
    try:
        spec = importlib.util.spec_from_file_location("joybot_stand_other_copy", ADDON_DIR / "__init__.py",
                                                      submodule_search_locations=[str(ADDON_DIR)])
        sys.modules["joybot_stand_other_copy"] = importlib.util.module_from_spec(spec)
        other = importlib.import_module("joybot_stand_other_copy.stand")
        again = other.stand_aside(data_folder=world["data"], install=REPO, argv=["gateway", "run"],
                                  temp=world["temp"], at_exit=lambda leave: None)
        assert again == folder and os.listdir(world["temp"]) == [folder.name]
    finally:
        for name in [name for name in sys.modules if name.startswith("joybot_stand_other_copy")]:
            del sys.modules[name]
        _reopen(folder)


def test_a_child_with_no_folder_of_its_own_finds_only_the_empty_folder_on_its_path(world, monkeypatch):
    folder = _moved(world, monkeypatch)
    try:
        child = subprocess.run([sys.executable, "-m", "probe_child"], capture_output=True, text=True, check=False,
                               env={**os.environ, "PYTHONPATH": str(world["probes"])})
        assert child.stdout.split() == [str(folder), str(folder)]
    finally:
        _reopen(folder)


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


def test_the_add_ons_own_load_notes_once_that_the_start_piece_did_not_move_the_gateway(world, monkeypatch):
    stand = part("stand")
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.start(argv=["gateway", "run"], temp=world["temp"], road="second")  # no piece moved it before
    try:
        record = world["data"] / "joybot" / stand.RECORD
        seen = json.loads(record.read_text(encoding="utf-8"))
        assert folder is not None and Path.cwd() == folder
        assert seen["error"] == "StartPieceDidNotMove" and seen["moved_by"] == "add-on"
        record.unlink()
        assert stand.start(argv=["gateway", "run"], temp=world["temp"], road="second") == folder
        assert not record.exists()  # once: the gateway is no longer unmoved
    finally:
        _reopen(folder)


def test_when_the_start_piece_moved_it_the_add_ons_load_notes_nothing_and_an_old_note_is_cleared(world, monkeypatch):
    stand = part("stand")
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    record = world["data"] / "joybot" / stand.RECORD
    record.parent.mkdir(parents=True)
    record.write_text(json.dumps({"error": "StartPieceDidNotMove", "moved_by": "add-on"}), encoding="utf-8")
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.start(argv=["gateway", "run"], temp=world["temp"])  # the start piece's road
    try:
        assert not record.exists()
        assert stand.start(argv=["gateway", "run"], temp=world["temp"], road="second") == folder
        assert not record.exists()
    finally:
        _reopen(folder)


def test_the_add_ons_load_keeps_the_start_pieces_note_of_a_failed_close(world, monkeypatch):
    stand = part("stand")

    def refuse(folder):
        raise stand.StandOpen("no")

    monkeypatch.setattr(stand, "close", refuse)
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.start(argv=["gateway", "run"], temp=world["temp"])  # moved, but left open
    record = world["data"] / "joybot" / stand.RECORD
    assert json.loads(record.read_text(encoding="utf-8"))["error"] == "StandOpen"
    assert stand.start(argv=["gateway", "run"], temp=world["temp"], road="second") == folder
    assert json.loads(record.read_text(encoding="utf-8"))["error"] == "StandOpen"


def test_a_gateway_moved_by_the_start_piece_and_standing_elsewhere_since_is_not_noted_as_unmoved(world, monkeypatch):
    stand = part("stand")
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    monkeypatch.chdir(world["data"])
    monkeypatch.setattr(sys, "path", list(sys.path))
    folder = stand.start(argv=["gateway", "run"], temp=world["temp"])
    try:
        os.chdir(world["temp"])  # the engine itself stands somewhere else later
        assert stand.start(argv=["gateway", "run"], temp=world["temp"], road="second") == folder
        assert not (world["data"] / "joybot" / stand.RECORD).exists()
    finally:
        _reopen(folder)


def test_when_neither_road_moves_it_the_note_says_so(world, monkeypatch):
    stand = part("stand")
    monkeypatch.setenv("HERMES_HOME", str(world["data"]))
    inside = world["data"] / "tmp"
    inside.mkdir()
    monkeypatch.chdir(world["data"])
    assert stand.start(argv=["gateway", "run"], temp=inside, road="second") is None
    seen = json.loads((world["data"] / "joybot" / stand.RECORD).read_text(encoding="utf-8"))
    assert seen["error"] == "StandRefused" and seen["moved_by"] == "none"


def test_the_add_ons_register_takes_the_second_road():
    source = (ADDON_DIR / "__init__.py").read_text(encoding="utf-8")
    piece = (ADDON_DIR / "stand_start" / "__init__.py").read_text(encoding="utf-8")
    assert 'stand.start(road="second")' in source and "_stand().start()" in piece
