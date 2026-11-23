"""A Workspace's folder is labelled so that an Agent's commands at Low can work there (brief 031)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI, WebSocket
from fastapi.testclient import TestClient
from test_api import load_api

api = load_api()
low = api._part("low")  # the API loads the add-on under its own name
windows_only = pytest.mark.skipif(os.name != "nt", reason="Windows integrity levels")


def _label(path: Path) -> str:
    out = subprocess.run(["icacls", str(path)], check=False, capture_output=True, text=True).stdout
    return next((line.split("Mandatory Label\\", 1)[1].strip() for line in out.splitlines() if "Mandatory Label" in line), "")


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


@windows_only
def test_a_new_workspaces_folder_is_labelled_low(client, tmp_path):
    folder = tmp_path / "bakery"
    folder.mkdir()
    made = client.post("/workspaces", json={"name": "Bakery", "folder": str(folder)})
    assert made.status_code == 200
    assert _label(folder).startswith("Low Mandatory Level")


@windows_only
def test_a_workspace_given_another_folder_labels_the_new_one_and_puts_the_old_one_back(client, tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    workspace = client.post("/workspaces", json={"name": "Bakery", "folder": str(first)}).json()["workspace"]
    assert client.patch(f"/workspaces/{workspace['id']}", json={"folder": str(second)}).status_code == 200
    assert _label(second).startswith("Low Mandatory Level")
    assert _label(first).startswith("Medium Mandatory Level")


@windows_only
def test_choosing_the_same_folder_again_labels_a_workspace_made_before(client, tmp_path):
    """The step the Owner presses for a Workspace made before this change: choose its folder again."""
    folder = tmp_path / "old"
    folder.mkdir()
    workspace = client.post("/workspaces", json={"name": "Old", "folder": str(folder)}).json()["workspace"]
    low.label_medium(folder)  # as it was before this change
    assert client.patch(f"/workspaces/{workspace['id']}", json={"folder": str(folder)}).status_code == 200
    assert _label(folder).startswith("Low Mandatory Level")


def test_a_folder_that_cannot_be_labelled_still_makes_the_workspace(client, tmp_path, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("a drive without permissions")

    monkeypatch.setattr(low, "label_low", broken)
    folder = tmp_path / "usb"
    folder.mkdir()
    assert client.post("/workspaces", json={"name": "USB", "folder": str(folder)}).status_code == 200


# ── only the app reaches Joyfillia's routes, never an Agent's command at Low (review 032) ──────


def _from(host: str, server: tuple[str, int] = ("127.0.0.1", 9119)):
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    started = TestClient(app, client=(host, 50123))
    started.base_url = str(started.base_url) + "/api/plugins/joybot"
    return started


def test_every_route_asks_who_is_calling():
    app = FastAPI()
    app.include_router(api.router)
    routes = [route for route in app.routes if getattr(route, "dependant", None) is not None]
    assert routes
    for route in routes:
        assert any(dep.call is api._from_the_app for dep in route.dependant.dependencies), route.path


@windows_only
@pytest.mark.parametrize("level", [0x1000, 0x0000, None])
def test_a_program_on_this_computer_below_medium_or_not_found_is_refused(root, monkeypatch, level):
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(low, "caller_level", lambda client, server: level)
    answer = _from("127.0.0.1").get("/health")
    assert answer.status_code == 403
    assert answer.json()["detail"] == api.ONLY_FROM_THE_APP


@windows_only
@pytest.mark.parametrize("level", [0x2000, 0x3000])
def test_a_program_on_this_computer_at_medium_or_above_is_let_in(root, monkeypatch, level):
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(low, "caller_level", lambda client, server: level)
    assert _from("127.0.0.1").get("/health").status_code == 200


@windows_only
def test_a_caller_with_no_address_is_refused(root, monkeypatch):
    from starlette.requests import HTTPConnection

    with pytest.raises(api.HTTPException) as refused:
        api._from_the_app(HTTPConnection({"type": "http", "client": None, "server": ("127.0.0.1", 9119), "headers": []}))
    assert refused.value.status_code == 403


@windows_only
def test_another_computer_is_left_to_the_engines_own_sign_in(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    asked: list[object] = []
    monkeypatch.setattr(low, "caller_level", lambda client, server: asked.append(client))
    assert _from("10.1.2.3").get("/health").status_code == 200
    assert asked == []


@windows_only
def test_a_real_command_at_low_cannot_reach_a_route_and_a_normal_program_can(root, monkeypatch):
    """A real server on 127.0.0.1, called from this process (Medium) and from a program the launcher started at Low."""
    import asyncio
    import socket
    import sys
    import threading
    import time
    import urllib.request

    import uvicorn

    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}/api/plugins/joybot/health"
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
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
                  "except urllib.error.HTTPError as e:\n    print(e.code, e.read().decode())\n")
        python = getattr(sys, "_base_executable", None) or sys.executable
        result = subprocess.run([sys.executable, "-I", str(Path(low.__file__)), python, "-c", script, url],
                                check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        assert result.stdout.startswith("403"), result.stderr[-300:]
        assert "only from the app" in result.stdout
    finally:
        server.should_exit = True
        thread.join(timeout=10)


# ── the engine's own routes and sockets, and its token at `/` (send back 2) ──────


def _engine():
    """Stands in for the engine's web server module: its app, with a token page, a config route and a socket."""
    import types

    app = FastAPI()

    @app.get("/")
    def index():
        return {"page": "with the token unless withheld"}

    @app.put("/api/config/raw")
    def config_raw():
        return {"ok": True}

    @app.websocket("/api/ws")
    async def socket(ws: WebSocket):
        await ws.accept()
        await ws.send_text("hello")
        await ws.close()

    return types.SimpleNamespace(app=app)


def test_loading_the_routes_withholds_the_engines_token(monkeypatch):
    server = _engine()
    monkeypatch.setitem(sys.modules, "hermes_cli.web_server", server)
    api._guard_the_engine_on_load()
    assert server.app.state.withhold_session_token is True


def test_an_engine_that_is_not_loaded_is_left_alone(monkeypatch):
    monkeypatch.delitem(sys.modules, "hermes_cli.web_server", raising=False)
    assert api._guard_the_engine_on_load() is False


@windows_only
def test_the_whole_engine_refuses_a_program_below_medium(root, monkeypatch):
    from starlette.websockets import WebSocketDisconnect

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(low, "caller_level", lambda client, server: 0x1000)
    server = _engine()
    assert api.guard_the_engine(server) is True
    client = TestClient(server.app, client=("127.0.0.1", 50124))
    for answer in (client.get("/"), client.put("/api/config/raw", content="x")):
        assert answer.status_code == 403
        assert answer.json()["detail"] == api.ONLY_FROM_THE_APP
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/api/ws") as ws:
        ws.receive_text()


@windows_only
def test_the_whole_engine_lets_the_app_in(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(low, "caller_level", lambda client, server: 0x2000)
    server = _engine()
    assert api.guard_the_engine(server) is True
    client = TestClient(server.app, client=("127.0.0.1", 50125))
    assert client.get("/").status_code == 200
    assert client.put("/api/config/raw", content="x").status_code == 200
    with client.websocket_connect("/api/ws") as ws:
        assert ws.receive_text() == "hello"


def test_an_engine_already_started_still_withholds_its_token():
    server = _engine()
    with TestClient(server.app) as started:
        started.get("/")  # the app has built its middleware: no check can be added any more
        assert api.guard_the_engine(server) is False
    assert server.app.state.withhold_session_token is True


@windows_only
def test_a_real_command_at_low_cannot_rewrite_the_engines_config(root, monkeypatch):
    """A real server on 127.0.0.1 with the stand-in engine guarded: this process 200, a Low program 403."""
    import asyncio
    import socket
    import threading
    import time
    import urllib.request

    import uvicorn

    monkeypatch.setenv("HERMES_HOME", str(root))
    server = _engine()
    assert api.guard_the_engine(server) is True
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}/api/config/raw"
    running = uvicorn.Server(uvicorn.Config(server.app, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=lambda: asyncio.run(running.serve(sockets=[sock])), daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if running.started:
                break
            time.sleep(0.05)
        with urllib.request.urlopen(urllib.request.Request(url, data=b"x", method="PUT"), timeout=10) as answer:
            assert answer.status == 200
        script = ("import sys, urllib.request, urllib.error\n"
                  "try:\n    print(urllib.request.urlopen(urllib.request.Request(sys.argv[1], data=b'x', method='PUT'), timeout=10).status)\n"
                  "except urllib.error.HTTPError as e:\n    print(e.code, e.read().decode())\n")
        python = getattr(sys, "_base_executable", None) or sys.executable
        result = subprocess.run([sys.executable, "-I", str(Path(low.__file__)), python, "-c", script, url],
                                check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        assert result.stdout.startswith("403"), result.stderr[-300:]
    finally:
        running.should_exit = True
        thread.join(timeout=10)
