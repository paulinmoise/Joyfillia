"""The Vault's doors (stage 5, phase 2): list, add, change, remove, choose, and take back a first-use yes.

Against the web API file imported by itself, the way the engine imports it, and a real store in a throwaway
data folder under %TEMP% that the test made. Every value here is made up. No door ever answers with a value.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_api import load_api

api = load_api()
low = api._part("low")  # the API loads the add-on under its own name
vault_part = api._part("vault")
store_part = api._part("store")

WINDOWS = os.name == "nt"
vault_windows_only = pytest.mark.skipif(not WINDOWS, reason="the Vault keeps values with Windows' own data protection: off Windows it refuses every value")
level_windows_only = pytest.mark.skipif(not WINDOWS, reason="a caller's integrity level is Windows': off Windows the app asks no caller its level")
low_windows_only = pytest.mark.skipif(not WINDOWS, reason="a program at Low, Windows' lowest integrity level, runs only on Windows")
PYTHON = getattr(sys, "_base_executable", None) or sys.executable
MARK = ".jf-vault-test"
PLANTED = "made-up-vault-value-Dk4Wq8Zr2Np6"
SECOND = "made-up-second-value-Jm7Ts1Gx5Lc9"


def made_here(folder: Path, token: str) -> None:
    """Refuse a data folder this test did not make: the worker's set-up points at a real one."""
    assert (folder / MARK).read_text(encoding="utf-8") == token, f"not a test's own data folder: {folder}"


@pytest.fixture
def data(monkeypatch) -> Path:
    token = uuid.uuid4().hex
    base = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-vault-api-test-{token[:8]}"
    home = base / "home"
    home.mkdir(parents=True)
    (home / MARK).write_text(token, encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    made_here(home, token)
    assert api._root().resolve() == home.resolve()  # the doors reach this folder and no other
    yield home
    made_here(home, token)
    if WINDOWS:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
    shutil.rmtree(base, onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    return app


@pytest.fixture
def client(data):
    with TestClient(_app()) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def _workspace(data: Path, name: str = "MenyaAI") -> int:
    store = store_part.BrainStore(data / "joybot")
    try:
        return store.create_workspace(name).id
    finally:
        store.close()


@pytest.fixture
def vault(data):
    """The Vault itself, for the three calls the doors never make."""
    opened = store_part.BrainStore(data / "joybot")
    yield vault_part.Vault(opened)
    opened.close()


ADD = {"name": "Delivery service key", "kind": "key", "value": PLANTED, "host": "api.delivery.example"}


# ── the doors do what they say ──────────────────────────────────────────────────────────


@vault_windows_only
def test_add_then_list_shows_the_name_and_never_the_value(client, data, vault):
    added = client.post("/vault/add", json=ADD)
    assert added.status_code == 200, added.text
    assert added.json()["entry"]["name"] == "Delivery service key"
    listed = client.get("/vault")
    assert listed.status_code == 200
    assert [(one["name"], one["kind"], one["host"]) for one in listed.json()["entries"]] == [
        ("Delivery service key", "key", "api.delivery.example")]
    assert vault.for_secret_source("Delivery service key") == PLANTED


@vault_windows_only
def test_change_replaces_the_value_and_remove_forgets_it(client, data, vault):
    client.post("/vault/add", json=ADD)
    changed = client.post("/vault/change", json={"name": "Delivery service key", "value": SECOND,
                                                 "host": "api.delivery.example"})
    assert changed.status_code == 200, changed.text
    assert vault.for_secret_source("Delivery service key") == SECOND
    assert client.post("/vault/remove", json={"name": "Delivery service key"}).status_code == 200
    assert client.get("/vault").json()["entries"] == []


@vault_windows_only
def test_choose_sets_the_names_of_a_workspace(client, data, vault):
    menya = _workspace(data)
    client.post("/vault/add", json=ADD)
    chosen = client.post("/vault/choose", json={"workspace_id": menya, "names": ["Delivery service key"]})
    assert chosen.status_code == 200, chosen.text
    assert chosen.json()["chosen"] == ["Delivery service key"]
    assert vault.for_command("Delivery service key", menya) == {"VAULT_DELIVERY_SERVICE_KEY": PLANTED}


@vault_windows_only
def test_a_first_use_yes_is_taken_back(client, data, vault):
    client.post("/vault/add", json={"name": "Shop admin password", "kind": "login", "value": PLANTED,
                                    "host": "shop.example", "username": "teta"})
    vault.keep_yes("Shop admin password", "teta")
    assert client.get("/vault").json()["entries"][0]["yes_agents"] == ["teta"]
    taken = client.post("/vault/take-back", json={"name": "Shop admin password", "agent_id": "teta"})
    assert taken.status_code == 200, taken.text
    assert vault.has_yes("Shop admin password", "teta") is False


def test_a_refusal_is_answered_in_words(client, data):
    assert client.post("/vault/add", json={**ADD, "host": "127.0.0.1"}).status_code == 422
    assert client.post("/vault/remove", json={"name": "Nothing"}).status_code == 404
    assert client.post("/vault/choose", json={"workspace_id": 999, "names": []}).status_code == 404


# ── no door returns a value, in an answer or an error ───────────────────────────────────


def _every_byte_under(folder: Path) -> bytes:
    return b"".join(path.read_bytes() for path in folder.rglob("*") if path.is_file())


@vault_windows_only
def test_no_door_answers_with_a_value_and_a_planted_value_is_nowhere_in_the_data_folder(client, data, caplog):
    import logging

    caplog.set_level(logging.DEBUG)
    menya = _workspace(data)
    answers = [
        client.post("/vault/add", json=ADD),
        client.post("/vault/add", json={"name": "Shop admin password", "kind": "login", "value": SECOND,
                                        "host": "shop.example", "username": "teta"}),
        client.post("/vault/choose", json={"workspace_id": menya, "names": ["Delivery service key"]}),
        client.post("/vault/change", json={"name": "Delivery service key", "value": PLANTED,
                                           "host": "api.delivery.example"}),
        client.get("/vault"),
        # Refused ones, each carrying a value.
        client.post("/vault/add", json=ADD),                                  # the same name twice
        client.post("/vault/add", json={**ADD, "name": "Other", "host": "10.0.0.1"}),
        client.post("/vault/add", json={**ADD, "name": "Other", "kind": "spell"}),
        client.post("/vault/add", json={**ADD, "name": "Other", "extra": PLANTED}),
        client.post("/vault/add", json={**ADD, "name": "Other", PLANTED: 1}),  # the value as a field's name
        client.post("/vault/change", json={"name": "Nothing", "value": PLANTED}),
        client.post("/vault/add", json=[PLANTED]),
        client.post("/vault/add", content=b'{"name": "Other", "kind": "key", "value": "' + PLANTED.encode() + b'"',
                    headers={"content-type": "application/json"}),           # broken JSON
        client.post("/vault/add", content=PLANTED.encode(), headers={"content-type": "text/plain"}),
        client.post("/vault/add", content=b'"' + PLANTED.encode() + b'"', headers={"content-type": "application/json"}),
    ]
    assert [answer.status_code for answer in answers[:5]] == [200] * 5
    assert all(answer.status_code in (404, 413, 415, 422) for answer in answers[5:]), [a.status_code for a in answers]
    for value in (PLANTED, SECOND):
        for answer in answers:
            assert value not in answer.text
            assert value not in str(answer.headers)
        assert value.encode("utf-8") not in _every_byte_under(data)
        assert value.encode("utf-16-le") not in _every_byte_under(data)
        assert value not in caplog.text


# ── a door refuses a caller below Medium ────────────────────────────────────────────────


VAULT_DOORS = [("GET", "/vault"), ("POST", "/vault/add"), ("POST", "/vault/change"), ("POST", "/vault/remove"),
               ("POST", "/vault/choose"), ("POST", "/vault/take-back")]


def test_every_vault_door_is_there_and_asks_who_is_calling_by_itself():
    """The router carries the check itself, so it holds wherever it is included."""
    from fastapi import APIRouter

    def store():
        raise AssertionError("not reached")

    vault_router = api._part("dashboard.vault_api").make_router(store=store, refusals=api._refusals,
                                                                from_the_app=api._from_the_app)
    app = FastAPI()
    app.include_router(vault_router)
    found = {(method, route.path) for route in app.routes for method in getattr(route, "methods", ())}
    assert set(VAULT_DOORS) <= found
    assert isinstance(vault_router, APIRouter)
    for route in app.routes:
        if getattr(route, "dependant", None) is not None:
            assert any(dep.call is api._from_the_app for dep in route.dependant.dependencies), route.path


@pytest.mark.parametrize(("method", "path"), VAULT_DOORS)
@pytest.mark.parametrize("level", [0x1000, 0x0000, None])
@level_windows_only
def test_a_caller_below_medium_is_refused_at_every_vault_door(data, monkeypatch, method, path, level):
    monkeypatch.setattr(low, "caller_level", lambda client, server: level)
    with TestClient(_app(), client=("127.0.0.1", 50123)) as started:
        answer = started.request(method, "/api/plugins/joybot" + path, json=ADD)
    assert answer.status_code == 403
    assert answer.json()["detail"] == api.ONLY_FROM_THE_APP
    assert not (data / "joybot" / "vault").exists() or list((data / "joybot" / "vault").iterdir()) == []


@low_windows_only
def test_a_real_program_at_low_is_refused_the_vaults_doors_and_the_app_is_not(data):
    """A real server on 127.0.0.1, called from this process (Medium) and from a program the launcher started at Low."""
    import uvicorn

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}/api/plugins/joybot/vault"
    server = uvicorn.Server(uvicorn.Config(_app(), log_level="warning", lifespan="off"))
    thread = threading.Thread(target=lambda: asyncio.run(server.serve(sockets=[sock])), daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        with urllib.request.urlopen(url, timeout=10) as answer:
            assert answer.status == 200
        script = ("import sys, urllib.request, urllib.error\n"
                  "try:\n    print(urllib.request.urlopen(sys.argv[1], timeout=10).status)\n"
                  "except urllib.error.HTTPError as e:\n    print(e.code)\n")
        result = subprocess.run([sys.executable, "-I", str(Path(low.__file__)), PYTHON, "-c", script, url],
                                check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        assert result.stdout.strip() == "403", result.stderr[-300:]
    finally:
        server.should_exit = True
        thread.join(timeout=10)


# ── send back 1 of brief 153 (review 156): the body's type and size, before it is read ───────


def test_a_body_that_is_not_json_is_refused_and_nothing_is_kept(client, data):
    answer = client.post("/vault/add", content=b'{"name": "A", "kind": "key", "value": "' + PLANTED.encode() + b'"}',
                         headers={"content-type": "text/plain"})
    assert answer.status_code == 415
    assert PLANTED not in answer.text
    assert client.get("/vault").json()["entries"] == []


def test_a_body_too_long_is_refused(client, data):
    answer = client.post("/vault/add", json={**ADD, "value": "x" * 70_000})
    assert answer.status_code == 413
    assert client.get("/vault").json()["entries"] == []


class _Unread:
    """A request that says how long its body is and fails the test if it is read."""

    def __init__(self, headers: dict) -> None:
        self.headers = headers

    async def body(self) -> bytes:
        raise AssertionError("the body was read")

    async def stream(self):
        raise AssertionError("the body was read")
        yield b""


@pytest.mark.parametrize("headers", [{"content-type": "application/json", "content-length": "999999"},
                                     {"content-type": "text/plain", "content-length": "10"},
                                     {"content-type": "application/json", "content-length": "lots"}])
def test_the_type_and_the_length_are_checked_before_the_body_is_read(headers):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as refused:
        asyncio.run(api._part("dashboard.vault_api")._body(_Unread(headers)))
    assert refused.value.status_code in (413, 415, 422)


# ── brief 214, send back 1: no door of the screen marks a login for Mail ──────────────────────


def test_no_door_of_the_screen_marks_a_login_for_mail(client, data):
    """The mark is the Owner's press alone (`Vault.mark_for_mail`, which takes an `OwnerPress`): the screen's doors
    refuse a mark in any body, no door is about Mail, and a page elsewhere cannot send one."""
    assert hasattr(vault_part.Vault, "mark_for_mail")
    mark = {"mail": ["imap.example.com", "smtp.example.com"]}
    for door, body in [("/vault/add", {"name": "Work mail", "kind": "login", "value": PLANTED, "host": "example.com",
                                       "username": "owner@example.com"}),
                       ("/vault/change", {"name": "Work mail", "value": PLANTED})]:
        answered = client.post(door, json={**body, **mark})
        assert answered.status_code == 422 and "does not take" in answered.text
        assert PLANTED not in answered.text
        elsewhere = client.post(door, content=json.dumps({**body, **mark}), headers={"content-type": "text/plain"})
        assert elsewhere.status_code == 415
    vault_doors = [route.path for route in api.router.routes if getattr(route, "path", "").startswith("/vault")]
    assert vault_doors and not [path for path in vault_doors if "mail" in path.lower() or "mark" in path.lower()]
