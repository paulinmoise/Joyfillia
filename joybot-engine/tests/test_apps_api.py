"""The doors of Connected apps (`dashboard/apps_api.py`, stage 5, phase 4): list, add (by address too, the
address checked here), save, remove, pause in a conversation, and what was done. Against the web API file
imported by itself, the way Hermes imports it, and a real store in a temporary data folder. Names are
resolved by a stand-in.
"""

from __future__ import annotations

import importlib.util
import os
import sys

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

apps = part("apps")
BrainStore = part("store").BrainStore

PREFIX = "/api/plugins/joybot"
DOORS = [
    ("GET", "/apps"), ("POST", "/apps"), ("PUT", "/apps/{entry}"), ("DELETE", "/apps/{entry}"),
    ("PUT", "/apps/{entry}/paused"), ("GET", "/apps/{entry}/calls"),
]


def load_api():
    spec = importlib.util.spec_from_file_location("apps_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()


@pytest.fixture(autouse=True)
def names_resolve_outside(monkeypatch):
    monkeypatch.setattr(api._part("apps"), "_resolve", lambda host, port: ["93.184.216.34"])


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix=PREFIX)
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + PREFIX
        yield started


def add(client, **body):
    return client.post("/apps", json={"kind": "address", "name": "Notes", "address": "https://notes.example/mcp", **body})


def test_an_app_added_is_listed_with_joyfillias_entry_name_at_read_only(client):
    made = add(client, agents=["mutoni"])
    assert made.status_code == 200
    app = made.json()["app"]
    assert app["entry"].startswith("joybot_address_") and "__" not in app["entry"]
    assert (app["name"], app["level"], app["ask_changes"], app["agents"]) == ("Notes", "read", True, ["mutoni"])

    assert [one["entry"] for one in client.get("/apps").json()["apps"]] == [app["entry"]]


def test_mail_is_added_with_no_address(client):
    made = client.post("/apps", json={"kind": "mail", "name": "Work"})
    assert made.status_code == 200 and made.json()["app"]["address"] is None


@pytest.mark.parametrize("address", ["https://10.0.0.5/", "http://notes.example/", "file:///C:/Users/x",
                                     "https://127.0.0.1/", "https://notes.example:99999/"],
                         ids=["private", "http", "file", "loopback", "port"])
def test_add_by_address_refuses_what_is_not_https_to_a_public_host(client, address):
    answer = add(client, address=address)
    assert answer.status_code == 422
    assert client.get("/apps").json()["apps"] == []


def test_add_by_address_refuses_a_name_that_resolves_to_this_computer(client, monkeypatch):
    monkeypatch.setattr(api._part("apps"), "_resolve", lambda host, port: ["127.0.0.1"])
    answer = add(client)
    assert answer.status_code == 422 and "this computer" in answer.json()["detail"]


@pytest.mark.parametrize("body", [{"kind": "address", "name": "Notes"}, {"kind": "a__b", "name": "x", "address": "https://n.example/"},
                                  {"kind": "address", "name": "", "address": "https://n.example/"}, {"name": "x"},
                                  {"kind": "address", "name": "x", "address": "https://n.example/", "trust": "full"}],
                         ids=["no-address", "kind", "name", "no-kind", "extra"])
def test_an_add_that_cannot_be_read_whole_is_refused(client, body):
    assert client.post("/apps", json=body).status_code == 422
    assert client.get("/apps").json()["apps"] == []


def test_the_owners_save_is_kept_and_read_back(client):
    entry = add(client).json()["app"]["entry"]
    saved = client.put(f"/apps/{entry}", json={
        "level": "write", "ask_changes": True, "agents": ["mutoni", "stella"],
        "actions": [{"tool": "list_pages", "read_only": True, "on": True, "asks": True},
                    {"tool": "create_page", "read_only": False, "on": True, "asks": False}],
    })
    assert saved.status_code == 200
    app = saved.json()["app"]
    assert app["level"] == "write" and app["agents"] == ["mutoni", "stella"]
    assert app["actions"] == [
        {"tool": "create_page", "read_only": False, "reads": False, "on": True, "asks": False},
        {"tool": "list_pages", "read_only": True, "reads": True, "on": True, "asks": True},
    ]


def test_a_save_that_cannot_be_read_is_refused(client):
    entry = add(client).json()["app"]["entry"]
    assert client.put(f"/apps/{entry}", json={"level": "admin"}).status_code == 422
    assert client.put(f"/apps/{entry}", json={"address": "https://10.0.0.5/"}).status_code == 422  # never by a save
    assert client.get("/apps").json()["apps"][0]["level"] == "read"


def test_a_door_to_an_app_that_is_not_there_says_so(client):
    assert client.put("/apps/joybot_mail_9", json={"level": "write"}).status_code == 404
    assert client.delete("/apps/joybot_mail_9").status_code == 404
    assert client.get("/apps/joybot_mail_9/calls").status_code == 404


def test_an_app_removed_is_gone(client):
    entry = add(client).json()["app"]["entry"]
    assert client.delete(f"/apps/{entry}").json() == {"removed": entry}
    assert client.get("/apps").json()["apps"] == []


def test_an_app_is_paused_in_one_conversation_and_goes_on_again(client):
    entry = add(client).json()["app"]["entry"]
    assert client.put(f"/apps/{entry}/paused", json={"session_id": "s1", "paused": True}).json()["paused_in"] == ["s1"]
    assert client.put(f"/apps/{entry}/paused", json={"session_id": "s1", "paused": False}).json()["paused_in"] == []
    assert client.put(f"/apps/{entry}/paused", json={"session_id": "", "paused": True}).status_code == 422


def test_what_was_done_lists_the_calls_newest_first(client, root):
    entry = add(client).json()["app"]["entry"]
    store = BrainStore(root / "joybot")
    try:
        book = apps.Apps(store)
        book.record(entry, tool="list_pages", agent="mutoni", session_id="s1", call_id="c1", outcome="allowed")
        book.record(entry, tool="create_page", agent="mutoni", session_id="s1", call_id="c2", outcome="asked")
    finally:
        store.close()
    calls = client.get(f"/apps/{entry}/calls").json()["calls"]
    assert [(one["tool"], one["outcome"]) for one in calls] == [("create_page", "asked"), ("list_pages", "allowed")]


def test_every_door_refuses_a_caller_below_medium_by_the_plugins_own_check():
    app = FastAPI()
    app.include_router(api.router)
    found = {(next(iter(route.methods)), route.path): route for route in app.routes
             if getattr(route, "path", "").startswith("/apps")}
    assert set(found) == set(DOORS)
    for route in found.values():
        assert any(dep.call is api._from_the_app for dep in route.dependant.dependencies), route.path


windows_only = pytest.mark.skipif(os.name != "nt", reason="the level of a caller is Windows': run on Windows")


@windows_only
@pytest.mark.parametrize("method, path", DOORS, ids=["list", "add", "save", "remove", "pause", "calls"])
def test_a_caller_below_medium_gets_403_from_each_apps_door(root, monkeypatch, method, path):
    monkeypatch.setenv("HERMES_HOME", str(root))
    loaded = load_api()
    monkeypatch.setattr(loaded._part("low"), "caller_level", lambda client, server: 0x1000)  # Low
    app = FastAPI()
    app.include_router(loaded.router, prefix=PREFIX)
    started = TestClient(app, client=("127.0.0.1", 50123))
    answer = started.request(method, PREFIX + path.replace("{entry}", "joybot_mail_1"), json={})
    assert answer.status_code == 403
    assert answer.json()["detail"] == loaded.ONLY_FROM_THE_APP


def test_an_address_with_a_query_is_refused_and_never_kept(client):
    answer = add(client, address="https://notes.example/mcp?api_key=made-up-123")
    assert answer.status_code == 422 and "Vault" in answer.json()["detail"]
    assert "made-up-123" not in repr(client.get("/apps").json())
