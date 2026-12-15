"""The key of the door between the app and its engine (brief 254; the approach of brief 250 with review 253).

Real processes on Windows: an engine stand-in behind the add-on's real door (`door_roles.py engine`), callers as
programs of their own: this test process (readable), a program that shuts itself (unreadable, as the app above
Medium is), a program at Low through the add-on's own launcher, and a stand-in listener at Low. The key is read the
way the app reads it, through `door.py` run with `-I`. No key is printed: a test holds it in a variable and asserts
on what was done with it, never on the key itself.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

import pytest
from test_api import load_api

api = load_api()
low = api._part("low")
vault = api._part("vault")
door = api._part("door")

WINDOWS = os.name == "nt"
windows_only = pytest.mark.skipif(not WINDOWS, reason="Windows integrity levels and data protection")
ROLES = Path(__file__).with_name("door_roles.py")
REPO = Path(__file__).resolve().parents[2]
# What runs at Low is the base interpreter (test_low.py: the venv launcher cannot start its base at Low).
BASE = getattr(sys, "_base_executable", None) or sys.executable
MARK = ".jf-door-test"


def made_here(folder: Path, token: str) -> None:
    assert (folder / MARK).read_text(encoding="utf-8") == token, f"not a test's own data folder: {folder}"


def _new_data_folder() -> tuple[Path, str]:
    token = uuid.uuid4().hex
    home = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-door-test-{token[:8]}" / "home"
    home.mkdir(parents=True)
    (home / MARK).write_text(token, encoding="utf-8")
    return home, token


def _remove(home: Path, token: str) -> None:
    made_here(home, token)
    base = home.parent
    if WINDOWS:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
    shutil.rmtree(base, onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


@pytest.fixture
def data():
    home, token = _new_data_folder()
    yield home
    _remove(home, token)


@pytest.fixture
def other_data():
    home, token = _new_data_folder()
    yield home
    _remove(home, token)


class Engine:
    def __init__(self, home: Path, *flags: str, port: int = 0) -> None:
        env = {**os.environ, "HERMES_HOME": str(home), "PYTHONPATH": str(REPO), "ENGINE_PORT": str(port),
               "LOCALAPPDATA": str(home.parent / "local")}
        self.process = subprocess.Popen([sys.executable, str(ROLES), "at-medium", "engine", *flags], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        line = self.process.stdout.readline()
        if not line:
            raise AssertionError(self.process.stderr.read().decode()[-2000:])
        started = json.loads(line)
        self.port, self.pid, self.home = started["port"], started["pid"], home
        self.url = f"http://127.0.0.1:{self.port}"

    def stop(self) -> None:
        """A clean stop: its standard input closed."""
        if self.process.poll() is None:
            self.process.stdin.close()
            self.process.wait(30)

    def kill(self) -> None:
        """No clean stop: the engine's own process (at Medium, below the program that started it) is ended."""
        try:
            os.kill(self.pid, 9)
        except OSError:
            pass
        self.process.wait(30)


@pytest.fixture
def engines():
    started: list[Engine] = []
    yield started
    for one in started:
        one.kill()


def _run(args: list[str], key: str | None = None, timeout: int = 120) -> dict:
    done = subprocess.run(args, input=((key or "") + "\n").encode(), capture_output=True, timeout=timeout,
                          stdin=None, check=False)
    lines = done.stdout.decode().strip().splitlines()
    assert lines, done.stderr.decode()[-600:]
    return json.loads(lines[-1])


def readable(url: str, method: str = "GET", key: str | None = None) -> dict:
    return _run([sys.executable, str(ROLES), "call", url, method], key)


def hidden(url: str, method: str = "GET", key: str | None = None) -> dict:
    return _run([BASE, "-I", str(ROLES), "hidden", "call", url, method], key)


def at_low(*role: str, key: str | None = None) -> dict:
    return _run([sys.executable, "-I", str(Path(low.__file__)), BASE, "-I", str(ROLES), *role], key)


def hidden_app(url: str, home: Path, method: str = "GET") -> dict:
    return _run([BASE, "-I", str(ROLES), "hidden", "app", url, str(home), BASE, method])


def the_key(home: Path, door_id: str, port: int) -> str | None:
    """The key, as the helper gives it to the program that started it."""
    asked = json.dumps({"data_folder": str(home), "id": door_id, "port": port}) + "\n"
    done = subprocess.run([BASE, "-I", str(Path(door.__file__))], input=asked.encode(), capture_output=True,
                          timeout=60, env={"SystemRoot": os.environ.get("SystemRoot", r"C:\Windows")}, check=False)
    return json.loads(done.stdout.decode()).get("key")


def helper_says(home: Path, door_id: object, port: object) -> str:
    asked = json.dumps({"data_folder": str(home), "id": door_id, "port": port}) + "\n"
    done = subprocess.run([BASE, "-I", str(Path(door.__file__))], input=asked.encode(), capture_output=True,
                          timeout=60, env={"SystemRoot": os.environ.get("SystemRoot", r"C:\Windows")}, check=False)
    answer = json.loads(done.stdout.decode())
    return "key" if "key" in answer else answer["refused"]


def key_of(engine: Engine) -> tuple[str, str]:
    """(id, key) of a running engine: first refused as the app is, then read through the helper."""
    first = hidden(f"{engine.url}/api/status")
    assert first["status"] == 403 and first["door"] and first["id"], first
    key = the_key(engine.home, first["id"], engine.port)
    got_one = key is not None
    assert got_one
    return first["id"], key


def door_files(home: Path) -> list[str]:
    folder = door.folder_of(home)
    return sorted(os.listdir(folder)) if folder.is_dir() else []


# ── the door's answers, by caller ──────────────────────────────────────────────


@windows_only
def test_a_program_at_low_is_refused_with_no_key_a_wrong_key_and_the_right_key_and_learns_no_id(data, engines):
    engine = Engine(data)
    engines.append(engine)
    _, key = key_of(engine)
    url = f"{engine.url}/api/status"
    for given in (None, "0" * 64, key):
        answer = at_low("call", url, key=given)
        assert (answer["status"], answer["door"], answer["id"]) == (403, True, None)


@windows_only
def test_a_caller_the_engine_cannot_read_passes_only_with_the_right_key(data, engines):
    engine = Engine(data)
    engines.append(engine)
    door_id, key = key_of(engine)
    url = f"{engine.url}/api/status"
    assert hidden(url)["id"] == door_id  # the same id while the engine runs
    wrong = hidden(url, key="f" * 64)
    assert (wrong["status"], wrong["door"]) == (403, True)
    right = hidden(url, key=key)
    assert right["status"] == 200 and right["body"] == {"ok": True}
    plugin = hidden(f"{engine.url}/api/plugins/joybot/health", key=key)
    assert plugin["status"] == 200  # the router's own check reads the door's verdict, not the stripped header


@windows_only
def test_a_caller_the_engine_can_read_is_judged_as_today_and_never_named_an_id(data, engines):
    engine = Engine(data)
    engines.append(engine)
    for given in (None, "0" * 64):
        answer = readable(f"{engine.url}/api/status", key=given)
        assert (answer["status"], answer["id"], answer["reason"]) == (200, None, None)
    assert door_files(data) == []  # no one was refused: no key was made


@windows_only
def test_the_route_behind_the_door_never_sees_the_key_on_a_call_or_a_socket(data, engines):
    engine = Engine(data)
    engines.append(engine)
    _, key = key_of(engine)
    assert hidden(f"{engine.url}/seen", key=key)["body"] == {"header": False}
    script = (
        "import base64, json, os, socket, sys\n"
        "sys.path.insert(0, sys.argv[3]); import door_roles; door_roles.hide()\n"
        "key = sys.stdin.readline().strip()\n"
        "s = socket.create_connection(('127.0.0.1', int(sys.argv[1])), timeout=20)\n"
        "s.sendall(('GET /api/sock HTTP/1.1\\r\\nHost: 127.0.0.1:%s\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\n'\n"
        "  'Sec-WebSocket-Key: %s\\r\\nSec-WebSocket-Version: 13\\r\\nX-Joyfillia-Door: %s\\r\\n\\r\\n'\n"
        "  % (sys.argv[1], base64.b64encode(os.urandom(16)).decode(), key)).encode())\n"
        "got = b''\n"
        "while b'header' not in got:\n"
        "    part = s.recv(4096)\n"
        "    if not part: break\n"
        "    got += part\n"
        "print(json.dumps({'upgraded': got.startswith(b'HTTP/1.1 101'), 'saw': b'\"header\": true' in got}))\n"
    )
    answer = _run([BASE, "-I", "-c", script, str(engine.port), "x", str(ROLES.parent)], key)
    assert answer == {"upgraded": True, "saw": False}


@windows_only
def test_an_id_or_a_reason_sent_from_behind_the_door_is_taken_out(data, engines):
    engine = Engine(data)
    engines.append(engine)
    answer = readable(f"{engine.url}/names-an-id")
    assert (answer["status"], answer["id"], answer["reason"]) == (403, None, None)


@windows_only
def test_a_call_refused_and_repeated_with_the_key_does_its_work_once(data, engines):
    engine = Engine(data)
    engines.append(engine)
    told = hidden_app(f"{engine.url}/count", data, "POST")
    assert told["statuses"] == [403, 200] and told["body"] == {"posts": 1}


# ── where the key is kept, and for how long ─────────────────────────────────────


@windows_only
def test_the_app_closed_and_opened_again_reads_the_running_engines_key_again(data, engines):
    engine = Engine(data)
    engines.append(engine)
    for _ in range(2):  # two separate programs, as two runs of the app
        told = hidden_app(f"{engine.url}/api/status", data)
        assert told == {"statuses": [403, 200], "helper": "key", "body": {"ok": True}}
    assert len(door_files(data)) == 1


@windows_only
def test_a_clean_stop_takes_its_key_away_and_a_dead_engines_key_is_swept_by_the_next(data, engines):
    first = Engine(data)
    engines.append(first)
    key_of(first)
    first.stop()
    assert door_files(data) == []
    second = Engine(data)
    engines.append(second)
    key_of(second)
    second.kill()  # no clean stop: its file stays
    assert len(door_files(data)) == 1
    third = Engine(data)
    engines.append(third)
    third_id, _ = key_of(third)
    assert door_files(data) == [f"{third_id}{door.SUFFIX}"]


@windows_only
def test_a_key_file_taken_away_while_its_engine_runs_is_written_again_under_the_same_id(data, engines):
    """Review 253, change 8: an engine whose file is gone writes it again at the next refusal."""
    engine = Engine(data)
    engines.append(engine)
    door_id, _ = key_of(engine)
    (door.folder_of(data) / f"{door_id}{door.SUFFIX}").unlink()
    assert helper_says(data, door_id, engine.port) == "gone"
    answer = hidden(f"{engine.url}/api/status")
    assert (answer["status"], answer["door"], answer["id"]) == (403, True, door_id)
    assert door_files(data) == [f"{door_id}{door.SUFFIX}"]
    assert helper_says(data, door_id, engine.port) == "key"


@windows_only
def test_a_dead_engines_file_with_another_program_on_its_port_is_answered_listener(data, engines):
    """Review 266, W3: the helper gives the key only when the program on the port is the engine that kept it."""
    engine = Engine(data)
    engines.append(engine)
    door_id, _ = key_of(engine)
    port = engine.port
    engine.kill()  # no clean stop: its file stays
    stand_in = socket.socket()
    try:
        stand_in.bind(("127.0.0.1", port))
        stand_in.listen(1)
        assert helper_says(data, door_id, port) == "listener"
    finally:
        stand_in.close()


@windows_only
def test_a_stand_in_on_a_dead_engines_port_is_not_handed_the_new_engines_key(data, engines):
    """W2: the engine restarted on another port; a program at Low takes the old port and names the new engine's id."""
    old = Engine(data)
    engines.append(old)
    key_of(old)
    old_port = old.port
    old.stop()
    new = Engine(data)
    engines.append(new)
    new_id, new_key = key_of(new)
    low_python = subprocess.Popen([sys.executable, "-I", str(Path(low.__file__)), BASE, "-I", str(ROLES), "stand-in",
                                   str(old_port), new_id], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env={**os.environ, "STAND_IN_SECONDS": "40"})
    try:
        assert json.loads(low_python.stdout.readline()) == {"listening": True}
        told = _run([BASE, "-I", str(ROLES), "app", f"http://127.0.0.1:{old_port}/api/status", str(data), BASE])
        assert told == {"statuses": [403], "helper": "port"}
        told = _run([BASE, "-I", str(ROLES), "app", f"http://127.0.0.1:{old_port}/api/status", str(data), BASE])
        assert told["helper"] == "port"
        seen = json.loads(low_python.stdout.readline())["seen"]
    finally:
        if low_python.poll() is None:
            low_python.kill()
        low_python.wait(30)
    assert len(seen) == 2 and not any(name.startswith("x-joyfillia-door") for names in seen for name in names), seen
    old_key_refused = hidden(f"{new.url}/api/status", key="0" * 64)
    assert old_key_refused["status"] == 403
    assert hidden(f"{new.url}/api/status", key=new_key)["status"] == 200


@windows_only
def test_the_helper_gives_the_key_only_for_the_port_its_engine_listens_on(data, engines):
    engine = Engine(data)
    engines.append(engine)
    door_id, _ = key_of(engine)
    assert helper_says(data, door_id, engine.port) == "key"
    with __import__("socket").socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        assert helper_says(data, door_id, other.getsockname()[1]) == "port"
    for bad in ("../" * 4 + "x", door_id.upper(), door_id + "0", 7, None):
        assert helper_says(data, bad, engine.port) == "id"
    assert helper_says(data, "0123456789abcdef", engine.port) == "gone"
    assert helper_says(data, door_id, "1") == "port"


@windows_only
def test_two_data_folders_each_keep_their_own_engines_key(data, other_data, engines):
    one, two = Engine(data), Engine(other_data)
    engines += [one, two]
    one_id, one_key = key_of(one)
    two_id, _ = key_of(two)
    assert helper_says(data, two_id, two.port) == "gone"
    assert helper_says(other_data, one_id, one.port) == "gone"
    assert hidden(f"{two.url}/api/status", key=one_key)["status"] == 403


@windows_only
def test_a_vault_folder_that_cannot_be_shut_keeps_no_key_and_the_door_is_as_today(data, engines):
    engine = Engine(data, "--open")
    engines.append(engine)
    answer = hidden(f"{engine.url}/api/status")
    assert (answer["status"], answer["door"], answer["id"], answer["reason"]) == (403, True, None, door.UNKEPT)
    assert door_files(data) == []
    assert readable(f"{engine.url}/api/status")["status"] == 200


def test_the_router_alone_names_no_id_and_makes_no_key(root, monkeypatch):
    """The plugin host serves the router without the door in front: its refusal stays today's."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api._part("system"), "is_windows", lambda: True)  # the seam, never the real os.name
    monkeypatch.setattr(low, "caller_level", lambda client, server: None)
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    answer = TestClient(app, client=("127.0.0.1", 50126)).get("/api/plugins/joybot/health")
    assert answer.status_code == 403 and answer.json()["detail"] == api.ONLY_FROM_THE_APP
    assert "x-joyfillia-door-id" not in answer.headers
    assert not door.folder_of(root).exists()


# ── where Low and an Agent could look for it ───────────────────────────────────


@windows_only
def test_a_program_at_low_cannot_list_the_doors_folder_nor_open_its_file(data, engines):
    engine = Engine(data)
    engines.append(engine)
    door_id, _ = key_of(engine)
    folder = door.folder_of(data)
    seen = at_low("peek", str(folder))
    assert seen == {"list": "refused 5"}
    seen = at_low("peek", str(folder.parent))  # the Vault's folder
    assert seen == {"list": "refused 5"}
    own = _run([BASE, "-I", str(ROLES), "peek", str(folder)])
    assert own == {"list": "listed", f"{door_id}{door.SUFFIX}": "opened"}  # it is there, for a program at Medium


@windows_only
def test_the_key_is_in_no_environment_no_answer_and_no_file_of_the_data_folder(data, engines):
    engine = Engine(data)
    engines.append(engine)
    _door_id, key = key_of(engine)
    told = readable(f"{engine.url}/env")["body"]
    assert told == {"held": True, "in_environment": False}
    refused = hidden(f"{engine.url}/api/status", key="1" * 64)
    leaked_in_answer = key in json.dumps(refused)
    assert not leaked_in_answer
    engine.stop()
    found_in = []
    for here, _folders, files in os.walk(data):
        for name in files:
            try:
                text = (Path(here) / name).read_bytes()
            except OSError:
                continue
            if key.encode() in text or bytes.fromhex(key) in text:
                found_in.append(name)
    assert found_in == []
    leaked_on_a_line = key in subprocess.list2cmdline([BASE, "-I", str(Path(door.__file__))])
    assert not leaked_on_a_line


@windows_only
def test_the_helper_runs_no_module_planted_beside_it_or_on_the_module_path(data, engines, tmp_path):
    """W3: a `json.py` beside a copy of the helper and on PYTHONPATH, each writing a marker if run."""
    engine = Engine(data)
    engines.append(engine)
    door_id, _ = key_of(engine)
    beside, path = tmp_path / "beside", tmp_path / "path"
    beside.mkdir()
    path.mkdir()
    marker = tmp_path / "marker"
    planted = f"open({str(marker)!r}, 'a').write('ran')\nraise SystemExit(3)\n"
    for place in (beside, path):
        (place / "json.py").write_text(planted, encoding="utf-8")
    shutil.copy(Path(door.__file__), beside / "door.py")
    shutil.copy(Path(door.__file__).with_name("system.py"), beside / "system.py")  # as installed: the seam beside it
    asked = json.dumps({"data_folder": str(data), "id": door_id, "port": engine.port}) + "\n"
    done = subprocess.run([BASE, "-I", str(beside / "door.py")], input=asked.encode(), capture_output=True,
                          timeout=60, cwd=beside, env={**os.environ, "PYTHONPATH": str(path)}, check=False)
    assert not marker.exists()
    assert "key" in json.loads(done.stdout.decode())


@windows_only
def test_the_helper_writes_its_answer_only_into_a_pipe(data, tmp_path):
    out = tmp_path / "answer.txt"
    asked = json.dumps({"data_folder": str(data), "id": "0123456789abcdef", "port": 9}) + "\n"
    with open(out, "wb") as file:
        done = subprocess.run([BASE, "-I", str(Path(door.__file__))], input=asked.encode(), stdout=file,
                              stderr=subprocess.PIPE, timeout=60, check=False)
    assert done.returncode == 2 and out.read_bytes() == b"" and done.stderr == b""


# ── the Vault's own check is not disturbed by the door's files (W5) ──────────────


@windows_only
def test_the_vaults_hand_over_never_fails_while_door_files_come_and_go(data, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(data))
    store = api._part("store").BrainStore(data / "joybot")
    try:
        kept = vault.Vault(store)
        kept.add("Shop key", "key", "made-up-door-test-value-Qw7Er9Ty2Ui4")
        # The churn runs until it is told to stop (or a safety stop far past any run), not for a fixed time: the
        # 2,000 hand-overs take 17 s here and more than a minute on a slower machine (brief 340). It says when its
        # first door file has come and gone, so every hand-over below falls inside the churn.
        stop = data.parent / "stop-the-churn"
        churn = subprocess.Popen([sys.executable, "-c", (
            "import os, sys, time, secrets\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "from test_api import load_api\n"
            "api = load_api(); vault = api._part('vault')\n"
            "end, first = time.time() + float(sys.argv[3]), True\n"
            "while time.time() < end and not os.path.exists(sys.argv[4]):\n"
            "    door_id = secrets.token_hex(8)\n"
            "    vault.keep_door_key(sys.argv[2], secrets.token_hex(32), port=9, pid=os.getpid(), door_id=door_id)\n"
            "    vault.forget_door_key(sys.argv[2], door_id)\n"
            "    if first:\n"
            "        print('churning', flush=True)\n"
            "        first = False\n"
        ), str(Path(__file__).parent), str(data), "900", str(stop)], env={**os.environ, "PYTHONPATH": str(REPO)},
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            started = churn.stdout.readline()  # empty only when the churn ended first
            assert started.strip() == b"churning", churn.stderr.read().decode()[-1000:]
            refused = 0
            for _ in range(2000):
                try:
                    kept.for_secret_source("Shop key")
                except vault.NotSafe:
                    refused += 1
            still_running = churn.poll() is None
            stop.touch()
            churn.wait(60)
        finally:
            if churn.poll() is None:
                churn.kill()
            churn.wait(30)
        assert still_running, churn.stderr.read().decode()[-1000:]
        assert churn.returncode == 0, churn.stderr.read().decode()[-1000:]
        assert refused == 0
    finally:
        store.close()


# ── what pins the helper to the Vault ────────────────────────────────────────────


def test_the_helper_reads_the_doors_folder_inside_the_vaults_own(root):
    assert door.folder_of(root) == vault.folder_of(root) / door.FOLDER


@windows_only
def test_what_the_vault_keeps_for_the_door_only_the_door_reads_and_no_vault_value_reads_as_a_door_key(root):
    key = "ab" * 32
    assert vault.keep_door_key(root, key, port=4242, pid=os.getpid(), door_id="00112233aabbccdd") is True
    place = door.file_of(root, "00112233aabbccdd")
    held = door.kept(place)
    same = held is not None and held["key"] == key
    assert same and (held["port"], held["pid"]) == (4242, os.getpid())
    with pytest.raises(vault.NotSafe):
        vault._crypt(place.read_bytes(), protect=False)  # the Vault's salt does not open it
    entry = vault._crypt(door.payload(key, port=4242, pid=os.getpid()), protect=True)
    (place.parent / "ffeeddccbbaa0099.door").write_bytes(entry)
    assert door.kept(place.parent / "ffeeddccbbaa0099.door") is None  # nor the door's a Vault blob
    vault.forget_door_key(root, "00112233aabbccdd")
    assert not place.exists()
