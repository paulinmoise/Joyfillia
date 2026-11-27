"""The door's refusals and the helper's checks, on any system (review 266, findings 2 and 4).

`test_door.py` proves them with real processes on Windows. Here the same rules run everywhere: the door
(`plugin_api._OnlyFromTheApp`) and the helper (`door.read`) are the real code, and only Windows' own answers are
faked, at the seam where the add-on asks for them: which system this is (`system.is_windows`), the caller's level
(`low.caller_level`), who listens on a port (`door.listeners`), the Vault's keeping (`vault.keep_door_key`) and the
unprotecting of a file (`door.unprotect`). The process's own `os.name` is never touched. No key is printed: a test
reads the one made from the faked Vault and compares it.

What only Windows can show stays in `test_door.py`: a level read from a real token, a folder a program at Low is
refused, Windows' data protection and its salts, the real table of listeners, the Vault's own check racing the door's
files.
"""

from __future__ import annotations

import asyncio
import json
import os
import stat
import subprocess
import sys
import types
from pathlib import Path

import pytest
from test_api import load_api

api = load_api()
low = api._part("low")
vault = api._part("vault")
door = api._part("door")
system = api._part("system")

PORT = 47254
LOW, MEDIUM = 0x1000, 0x2000
SENTENCE = api.ONLY_FROM_THE_APP


class Seam:
    """Windows' answers, as a test sets them."""

    def __init__(self, root: Path) -> None:
        self.windows = True
        self.level: int | None = None  # None: the caller's level cannot be read (the app above Medium)
        self.listening: list[tuple[str, int]] | Exception = [("127.0.0.1", os.getpid())]
        self.keeps = True
        self.kept: list[dict] = []
        self.root = root

    @property
    def key(self) -> str:
        return self.kept[-1]["key"]


@pytest.fixture
def seam(monkeypatch, tmp_path) -> Seam:
    faked = Seam(tmp_path)
    monkeypatch.setattr(system, "is_windows", lambda: faked.windows)
    monkeypatch.setattr(low, "caller_level", lambda client, server: faked.level)

    def listeners(port: int) -> list[tuple[str, int]]:
        if isinstance(faked.listening, Exception):
            raise faked.listening
        return list(faked.listening)

    def keep(root, key, *, port, pid, door_id):
        faked.kept.append({"root": Path(root), "key": key, "port": port, "pid": pid, "id": door_id})
        if faked.keeps:  # the file is there, as the real Vault leaves it
            place = door.file_of(root, door_id)
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_bytes(b"kept")
        return faked.keeps

    monkeypatch.setattr(door, "listeners", listeners)
    monkeypatch.setattr(vault, "keep_door_key", keep)
    monkeypatch.setattr(vault, "forget_door_key", lambda root, door_id: None)
    monkeypatch.setattr(api, "_root", lambda: tmp_path)
    monkeypatch.setattr(api, "atexit", types.SimpleNamespace(register=lambda *args, **kwargs: None))
    for name in list(api._DOOR):
        monkeypatch.setitem(api._DOOR, name, None)
    return faked


def call(*, keys: tuple[str, ...] = (), kind: str = "http", port: int = PORT, host: str = "127.0.0.1",
         client: tuple[str, int] = ("127.0.0.1", 50126), behind: tuple[tuple[bytes, bytes], ...] = ()) -> dict:
    """One request through the real door to a route that answers 200 (and `behind`'s headers); what came back, and
    what the route saw."""
    seen: dict = {}

    async def route(scope, receive, send):
        seen["headers"] = [bytes(name).lower() for name, _ in scope["headers"]]
        seen["below"] = api._below_medium(scope)
        if scope["type"] == "websocket":
            await send({"type": "websocket.accept"})
            return
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"content-type", b"application/json"), *behind]})
        await send({"type": "http.response.body", "body": b'{"ok": true}'})

    scope = {"type": kind, "path": "/api/status", "raw_path": b"/api/status", "query_string": b"", "root_path": "",
             "headers": [(b"x-joyfillia-door", key.encode("ascii")) for key in keys], "client": client,
             "server": (host, port), "method": "GET", "http_version": "1.1", "scheme": "http" if kind == "http" else "ws"}
    sent: list[dict] = []

    async def receive():
        return {"type": "websocket.connect"} if kind == "websocket" else {"type": "http.request", "body": b""}

    async def send(message):
        sent.append(message)

    asyncio.run(api._OnlyFromTheApp(route)(scope, receive, send))
    told: dict = {"status": None, "headers": {}, "body": None, "closed": None, "accepted": False, "seen": seen}
    for message in sent:
        if message["type"] == "http.response.start":
            told["status"] = message["status"]
            told["headers"] = {bytes(n).decode().lower(): bytes(v).decode() for n, v in message.get("headers", [])}
        elif message["type"] == "http.response.body":
            told["body"] = json.loads(message.get("body") or b"null")
        elif message["type"] == "websocket.close":
            told["closed"] = message["code"]
        elif message["type"] == "websocket.accept":
            told["accepted"] = True
    return told


def refused(told: dict) -> bool:
    return told["status"] == 403 and told["body"] == {"detail": SENTENCE}


def names_an_id(told: dict) -> bool:
    return door.ID_HEADER in told["headers"]


def a_key_is_made(seam: Seam) -> str:
    """A caller the engine cannot read is refused once, which makes the key; its id."""
    seam.level = None
    first = call()
    assert refused(first) and names_an_id(first)
    return first["headers"][door.ID_HEADER]


# ── the door ────────────────────────────────────────────────────────────────


def test_a_program_at_low_is_refused_with_no_key_a_wrong_key_and_the_right_key_and_learns_no_id(seam):
    a_key_is_made(seam)
    seam.level = LOW
    for keys in ((), ("0" * 64,), (seam.key,)):
        told = call(keys=keys)
        assert refused(told) and not names_an_id(told) and door.REASON_HEADER not in told["headers"]
        assert "seen" not in told or told["seen"] == {}


def test_a_caller_the_engine_cannot_read_passes_only_with_the_right_key_and_the_route_never_sees_it(seam):
    door_id = a_key_is_made(seam)
    assert len(door_id) == 16 and seam.kept[-1]["id"] == door_id and seam.kept[-1]["port"] == PORT
    wrong = call(keys=("0" * 64,))
    assert refused(wrong) and wrong["headers"][door.ID_HEADER] == door_id
    twice = call(keys=(seam.key, seam.key))
    assert refused(twice)
    right = call(keys=(seam.key,))
    assert right["status"] == 200 and right["seen"]["below"] is False
    assert b"x-joyfillia-door" not in right["seen"]["headers"]
    assert len(seam.kept) == 1


def test_a_caller_the_engine_can_read_is_judged_as_today_and_never_makes_a_key(seam):
    seam.level = MEDIUM
    assert call()["status"] == 200
    assert call(keys=("0" * 64,))["status"] == 200
    seam.level = LOW
    assert refused(call()) and not names_an_id(call())
    assert seam.kept == []


def test_a_socket_is_closed_without_the_key_and_let_in_with_it_and_the_route_never_sees_it(seam):
    a_key_is_made(seam)
    assert call(kind="websocket")["closed"] == 1008
    assert call(kind="websocket", keys=("0" * 64,))["closed"] == 1008
    opened = call(kind="websocket", keys=(seam.key,))
    assert opened["accepted"] and b"x-joyfillia-door" not in opened["seen"]["headers"]
    seam.level = LOW
    assert call(kind="websocket", keys=(seam.key,))["closed"] == 1008


def test_an_id_or_a_reason_sent_from_behind_the_door_is_taken_out(seam):
    seam.level = MEDIUM
    told = call(behind=((b"x-joyfillia-door-id", b"0123456789abcdef"), (b"X-Joyfillia-Door-Reason", b"unkept"),
                        (b"x-other", b"kept")))
    assert told["status"] == 200 and told["headers"].get("x-other") == "kept"
    assert door.ID_HEADER not in told["headers"] and door.REASON_HEADER not in told["headers"]


@pytest.mark.parametrize("host, listening", [
    ("::1", [("::1", "self")]),                                      # the engine is not on 127.0.0.1
    ("::1", [("127.0.0.1", "self")]),                                # the call came in elsewhere than the table says
    ("0.0.0.0", [("0.0.0.0", "self")]),
    ("127.0.0.1", [("127.0.0.1", "self"), ("127.0.0.1", "other")]),  # another program listens there too
    ("127.0.0.1", [("127.0.0.1", "self"), ("::1", "self")]),        # this one, on another address as well
    ("127.0.0.1", [("127.0.0.1", "other")]),
    ("127.0.0.1", []),
])
def test_no_key_is_made_unless_this_engine_alone_listens_on_the_port_on_127_0_0_1(seam, host, listening):
    seam.level = None
    seam.listening = [(address, os.getpid() if who == "self" else os.getpid() + 1) for address, who in listening]
    told = call(host=host)
    assert refused(told) and not names_an_id(told) and told["headers"][door.REASON_HEADER] == door.UNKEPT
    assert seam.kept == []


def test_the_key_opens_only_the_port_it_was_made_for(seam):
    a_key_is_made(seam)
    elsewhere = call(port=PORT + 1, keys=(seam.key,))
    assert refused(elsewhere) and elsewhere["headers"][door.REASON_HEADER] == door.UNKEPT
    assert call(port=PORT, keys=(seam.key,))["status"] == 200


def test_a_vault_that_keeps_nothing_leaves_no_key_and_is_asked_again_only_after_a_minute(seam, monkeypatch):
    seam.keeps = False
    now = [1000.0]
    monkeypatch.setattr(api.time, "monotonic", lambda: now[0])
    told = call()
    assert refused(told) and told["headers"][door.REASON_HEADER] == door.UNKEPT and api._DOOR["key"] is None
    assert len(seam.kept) == 1
    now[0] += 30
    assert call()["headers"][door.REASON_HEADER] == door.UNKEPT and len(seam.kept) == 1
    seam.keeps = True
    now[0] += 31
    assert names_an_id(call()) and len(seam.kept) == 2


def test_a_key_file_that_is_gone_is_written_again_with_the_same_key_and_id_and_one_there_is_left(seam):
    door_id = a_key_is_made(seam)
    key = seam.key
    call()
    assert len(seam.kept) == 1  # the file is there: nothing written
    door.file_of(seam.root, door_id).unlink()
    told = call()
    assert told["headers"][door.ID_HEADER] == door_id
    assert len(seam.kept) == 2 and seam.kept[-1]["key"] == key and seam.kept[-1]["id"] == door_id


def test_off_windows_the_door_is_as_today_and_makes_no_key(seam):
    seam.windows = False
    for level in (None, LOW):
        seam.level = level
        assert call()["status"] == 200
    assert seam.kept == []


def test_the_router_alone_names_no_id_and_makes_no_key(seam, monkeypatch):
    """The plugin host serves the router without the door in front: its refusal stays today's."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(seam.root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    answer = TestClient(app, client=("127.0.0.1", 50126)).get("/api/plugins/joybot/health")
    assert answer.status_code == 403 and answer.json()["detail"] == SENTENCE
    assert door.ID_HEADER not in answer.headers and seam.kept == []


# ── the helper ──────────────────────────────────────────────────────────────


@pytest.fixture
def kept_file(seam, monkeypatch, tmp_path):
    """Write a door file as the engine would, its protection faked (the text itself), and return a writer."""
    monkeypatch.setattr(door, "unprotect", lambda blob: blob)

    def write(door_id: str = "0123456789abcdef", **fields) -> Path:
        held = {"kind": door.KIND, "key": "ab" * 32, "port": PORT, "pid": 4242, **fields}
        place = door.file_of(tmp_path, door_id)
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_bytes(json.dumps({k: v for k, v in held.items() if v is not None}).encode("ascii"))
        return place

    return write


def test_the_helper_gives_the_key_only_when_the_engine_that_kept_it_alone_listens_on_the_port(seam, kept_file, tmp_path):
    kept_file()
    seam.listening = [("127.0.0.1", 4242)]
    key, why = door.read(tmp_path, "0123456789abcdef", PORT)
    assert (why, key == "ab" * 32) == ("given", True)
    for listening in ([("127.0.0.1", 4243)], [("127.0.0.1", 4242), ("::1", 4243)], [], OSError("no table")):
        seam.listening = listening
        assert door.read(tmp_path, "0123456789abcdef", PORT) == (None, "listener")


def test_the_helper_refuses_another_port_a_bad_id_and_a_file_that_is_gone(seam, kept_file, tmp_path):
    kept_file()
    seam.listening = [("127.0.0.1", 4242)]
    assert door.read(tmp_path, "0123456789abcdef", PORT + 1) == (None, "port")
    for port in ("47254", 0, 70000, None, True):
        assert door.read(tmp_path, "0123456789abcdef", port) == (None, "port")
    for door_id in ("../../x", "0123456789ABCDEF", "0123456789abcde", 7, None):
        assert door.read(tmp_path, door_id, PORT) == (None, "id")
    assert door.read(tmp_path, "fedcba9876543210", PORT) == (None, "gone")


@pytest.mark.parametrize("fields", [
    {"kind": "joyfillia vault value"}, {"kind": None}, {"key": "AB" * 32}, {"key": "ab"}, {"port": "47254"},
    {"pid": None}, {"pid": "4242"},
])
def test_the_helper_takes_only_a_file_of_the_doors_own_kind_and_shape(seam, kept_file, tmp_path, fields):
    kept_file(**fields)
    seam.listening = [("127.0.0.1", 4242)]
    assert door.read(tmp_path, "0123456789abcdef", PORT) == (None, "unreadable")


def test_the_helper_takes_only_a_plain_file_of_a_sane_size(seam, kept_file, tmp_path, monkeypatch):
    seam.listening = [("127.0.0.1", 4242)]
    place = kept_file()
    place.write_bytes(place.read_bytes() + b" " * door._LARGEST)
    assert door.read(tmp_path, "0123456789abcdef", PORT) == (None, "unreadable")
    place.unlink()
    place.mkdir()
    assert door.read(tmp_path, "0123456789abcdef", PORT) == (None, "unreadable")
    place.rmdir()
    # What the file's own entry says, not what it leads to: a link (which `open` would follow to a good file), and a
    # file Windows marks as a reparse point (a link of its own kind), even when it reads as plain.
    kept_file()
    real = os.lstat(place)
    for mode, attributes in ((stat.S_IFLNK | 0o777, 0), (real.st_mode, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
        entry = types.SimpleNamespace(st_mode=mode, st_size=real.st_size, st_file_attributes=attributes)
        with monkeypatch.context() as faked:
            faked.setattr(door, "os", types.SimpleNamespace(**{name: getattr(os, name) for name in dir(os)
                                                                if not name.startswith("__") and name != "lstat"}, lstat=lambda p, e=entry: e))
            assert door.read(tmp_path, "0123456789abcdef", PORT) == (None, "unreadable")
    assert door.read(tmp_path, "0123456789abcdef", PORT)[1] == "given"


def test_the_helper_does_not_follow_a_link_in_place_of_the_file(seam, kept_file, tmp_path):
    seam.listening = [("127.0.0.1", 4242)]
    target = kept_file("fedcba9876543210")
    place = door.file_of(tmp_path, "0123456789abcdef")
    try:
        place.symlink_to(target)
    except OSError:
        pytest.skip("this account may not make a link")
    assert door.read(tmp_path, "0123456789abcdef", PORT) == (None, "unreadable")


# ── the helper as a program ─────────────────────────────────────────────────

BASE = getattr(sys, "_base_executable", None) or sys.executable


def test_the_helper_runs_no_module_planted_beside_it_or_on_the_module_path(tmp_path):
    """W3, on any system: a `json.py` beside a copy of the helper and on PYTHONPATH, each writing a marker if run."""
    beside, path = tmp_path / "beside", tmp_path / "path"
    beside.mkdir()
    path.mkdir()
    marker = tmp_path / "marker"
    planted = f"open({str(marker)!r}, 'a').write('ran')\nraise SystemExit(3)\n"
    for place in (beside, path):
        (place / "json.py").write_text(planted, encoding="utf-8")
    shutil_copy(Path(door.__file__), beside / "door.py")
    shutil_copy(Path(door.__file__).with_name("system.py"), beside / "system.py")
    asked = json.dumps({"data_folder": str(tmp_path), "id": "0123456789abcdef", "port": PORT}) + "\n"
    done = subprocess.run([BASE, "-I", str(beside / "door.py")], input=asked.encode(), capture_output=True,
                          timeout=60, cwd=beside, env={**os.environ, "PYTHONPATH": str(path)}, check=False)
    assert not marker.exists()
    assert json.loads(done.stdout.decode()) == {"refused": "gone" if os.name == "nt" else "windows"}


def test_the_helper_writes_its_answer_only_into_a_pipe(tmp_path):
    out = tmp_path / "answer.txt"
    asked = json.dumps({"data_folder": str(tmp_path), "id": "0123456789abcdef", "port": 9}) + "\n"
    with open(out, "wb") as file:
        done = subprocess.run([BASE, "-I", str(Path(door.__file__))], input=asked.encode(), stdout=file,
                              stderr=subprocess.PIPE, timeout=60, check=False)
    assert done.returncode == 2 and out.read_bytes() == b"" and done.stderr == b""


def shutil_copy(source: Path, target: Path) -> None:
    target.write_bytes(source.read_bytes())
