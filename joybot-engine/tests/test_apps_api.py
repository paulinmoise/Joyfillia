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
    ("GET", "/apps/catalog"), ("POST", "/apps/{entry}/offered"),
    ("POST", "/apps/{entry}/connectors"), ("POST", "/apps/{entry}/connectors/remove"),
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
@pytest.mark.parametrize("method, path", DOORS, ids=["list", "add", "save", "remove", "pause", "calls", "catalog", "offered", "connect", "disconnect"])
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


# ── phase 10b: the doors the page reads (brief 204) ──────────────────────────

apps_api = api._part("dashboard.apps_api")
HIDDEN = "Notes\u202egnp.exe"  # a right-to-left override inside a name from outside


def test_the_catalogue_lists_only_apps_at_an_https_address_and_draws_their_words_by_code(client, monkeypatch):
    monkeypatch.setattr(apps_api, "_catalog", lambda: [
        {"name": HIDDEN, "description": "Your notes.\u200b", "address": "https://notes.example/mcp", "transport": "http",
         "auth": "oauth"},
        {"name": "Local", "description": "x", "address": None, "transport": "stdio", "auth": "none"},
        {"name": "Plain", "description": "x", "address": "http://plain.example/", "transport": "http", "auth": "none"},
        {"name": "Keyed", "description": "x", "address": "https://keyed.example/", "transport": "http", "auth": "api_key"},
    ])
    entries = client.get("/apps/catalog").json()["entries"]
    assert entries == [{"name": "Notes[U+202E]gnp.exe", "description": "Your notes.[U+200B]",
                        "address": "https://notes.example/mcp", "signs_in": True}]


def test_a_catalogue_that_cannot_be_read_says_so_in_fixed_words(client, monkeypatch):
    def broken():
        raise RuntimeError("token=made-up-secret-77")
    monkeypatch.setattr(apps_api, "_catalog", broken)
    answer = client.get("/apps/catalog")
    assert answer.status_code == 503 and "made-up-secret-77" not in answer.text


def test_the_list_says_for_each_allowed_agent_whether_it_is_signed_in(client, monkeypatch):
    monkeypatch.setattr(apps_api, "_signed_in", lambda entry, agent: agent == "mutoni")
    add(client, agents=["mutoni", "stella"])
    client.post("/apps", json={"kind": "mail", "name": "Work", "agents": ["mutoni"]})
    notes, mail = client.get("/apps").json()["apps"]
    assert notes["signed_in"] == {"mutoni": True, "stella": False}
    assert mail["signed_in"] == {"mutoni": None}  # Mail signs in through the Vault, not the browser


def test_the_list_names_the_saved_actions_that_spend_and_draws_each_by_code(client):
    entry = add(client).json()["app"]["entry"]
    client.put(f"/apps/{entry}", json={"actions": [
        {"tool": "list_pages", "read_only": True, "on": True, "asks": True},
        {"tool": "pay_invoice", "read_only": False, "on": True, "asks": True},
        {"tool": "\u0301edit", "read_only": False, "on": False, "asks": True},
    ]})
    app = client.get("/apps").json()["apps"][0]
    assert app["spends"] == ["pay_invoice"]
    assert app["shown"]["\u0301edit"] == "[U+0301]edit" and app["shown"]["list_pages"] == "list_pages"


def offered_tools(monkeypatch, found):
    asked = []

    def probe(entry, agent, address):
        asked.append((entry, agent))
        if isinstance(found, Exception):
            raise found
        return found

    monkeypatch.setattr(apps_api, "_offered", probe)
    return asked


def test_what_an_app_offers_is_read_in_one_allowed_agents_settings_with_apps_py_marks(client, monkeypatch):
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]
    asked = offered_tools(monkeypatch, [("search_mail", "Search.", True), ("send_message", "Send.", True),
                                        ("buy_stamp", "Buy.", False), (HIDDEN, "\u202ehidden", None)])
    answer = client.post(f"/apps/{entry}/offered", json={"agent": "mutoni"})
    assert answer.status_code == 200 and asked == [(entry, "mutoni")]
    tools = answer.json()["tools"]
    assert [(one["tool"], one["read_only"], one["reads"], one["spends"]) for one in tools] == [
        ("search_mail", True, True, False),
        ("send_message", True, False, False),  # marked read-only by the server, still a change
        ("buy_stamp", False, False, True),
        (HIDDEN, False, False, False),
    ]
    assert tools[3]["shown"] == "Notes[U+202E]gnp.exe" and tools[3]["description"] == "[U+202E]hidden"


def test_what_an_app_offers_is_refused_for_an_agent_not_allowed(client, monkeypatch):
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]
    asked = offered_tools(monkeypatch, [])
    answer = client.post(f"/apps/{entry}/offered", json={"agent": "stella"})
    assert answer.status_code == 422 and answer.json()["detail"] == apps_api.NOT_ALLOWED
    assert asked == []
    assert client.post("/apps/joybot_address_99/offered", json={"agent": "mutoni"}).status_code == 404
    assert client.post(f"/apps/{entry}/offered", json={"agent": "mutoni", "url": "https://x.example/"}).status_code == 422


def test_an_app_that_cannot_be_reached_says_so_without_the_engines_words(client, monkeypatch):
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]
    offered_tools(monkeypatch, RuntimeError("401 Bearer made-up-token-55"))
    answer = client.post(f"/apps/{entry}/offered", json={"agent": "mutoni"})
    assert answer.status_code == 502 and answer.json()["detail"] == apps_api.NOT_REACHED
    assert "made-up-token-55" not in answer.text


@pytest.mark.parametrize("content_type", ["text/plain", "application/x-www-form-urlencoded", "multipart/form-data"])
def test_a_page_elsewhere_cannot_reach_a_door_that_changes_or_connects(client, monkeypatch, content_type):
    """A page in a browser, or a plugin's page in its box, can send only these without asking first; every door
    that changes something or connects out takes JSON only."""
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]
    asked = offered_tools(monkeypatch, [])
    headers = {"content-type": content_type}
    body = '{"agent": "mutoni", "level": "everything", "kind": "address", "name": "x", "address": "https://n.example/"}'
    assert client.post(f"/apps/{entry}/offered", content=body, headers=headers).status_code == 422
    assert client.post(f"/apps/{entry}/connectors", content=body, headers=headers).status_code == 422
    assert client.put(f"/apps/{entry}", content='{"level": "everything"}', headers=headers).status_code == 422
    assert client.post("/apps", content=body, headers=headers).status_code == 422
    assert asked == [] and client.get("/apps").json()["apps"][0]["level"] == "read"


def test_what_was_done_draws_each_tool_by_code(client, root):
    entry = add(client).json()["app"]["entry"]
    store = BrainStore(root / "joybot")
    try:
        apps.Apps(store).record(entry, tool="list\u200bpages", agent="mutoni", session_id="s1", call_id="c1",
                                outcome="allowed")
    finally:
        store.close()
    assert client.get(f"/apps/{entry}/calls").json()["calls"][0]["shown"] == "list[U+200B]pages"


def test_the_real_catalogue_is_read_from_the_engines_own_list(client):
    """Not a stand-in: the engine's catalogue as its `/api/mcp/catalog` reads it, in the fields the door uses."""
    listed = apps_api._catalog()
    assert listed and all(set(one) == {"name", "description", "address", "transport", "auth"} for one in listed)
    assert client.get("/apps/catalog").status_code == 200


def test_a_sign_in_is_found_in_the_agents_own_folder_and_nothing_of_it_is_read(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    root.mkdir(parents=True, exist_ok=True)
    config = root / "config.yaml"
    config.write_text("mcp_servers:\n  joybot_address_2:\n    url: https://plain.example/mcp\n")
    assert apps_api._signed_in("joybot_address_1", "default") is None  # not in this Agent's settings
    assert apps_api._signed_in("joybot_address_2", "default") is None  # signs in no way the browser does
    config.write_text(config.read_text() + "  joybot_address_1:\n    url: https://notes.example/mcp\n    auth: oauth\n")
    assert apps_api._signed_in("joybot_address_1", "default") is False
    tokens = root / "mcp-tokens"
    tokens.mkdir(parents=True, exist_ok=True)
    (tokens / "joybot_address_1.json").write_text('{"access_token": "made-up-access-1"}')
    assert apps_api._signed_in("joybot_address_1", "default") is True
    assert apps_api._signed_in("joybot_address_1", "nobody") is None


def test_the_engine_names_the_probe_uses_are_there():
    """`_offered` connects the way the engine's own test of a server does, and the connector doors write with the engine's
    own save; a test fails if one of their names goes."""
    import importlib

    for module, name in [("hermes_cli.mcp_config", "_get_mcp_servers"), ("hermes_cli.mcp_config", "_resolve_mcp_server_config"),
                         ("hermes_cli.mcp_security", "validate_mcp_server_entry"),
                         ("hermes_cli.web_server_profiles", "_config_profile_scope"),
                         ("tools.mcp_tool_discovery", "_connect_server"), ("tools.mcp_tool_lifecycle", "_stop_mcp_loop_if_idle"),
                         ("tools.mcp_tool_loop", "_ensure_mcp_loop"), ("tools.mcp_tool_loop", "_run_on_mcp_loop"),
                         # the connector doors' write (review 207)
                         ("hermes_cli.web_routers._common", "config_write_scope"),
                         ("hermes_cli.mcp_config", "_save_mcp_server"), ("hermes_cli.mcp_config", "_remove_mcp_server"),
                         ("tui_gateway.mcp_rpc_helpers", "server_configs_with_sources")]:
        assert hasattr(importlib.import_module(module), name), f"{module}.{name}"


def test_offered_refuses_a_connector_missing_from_the_agents_settings(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    with pytest.raises(LookupError):
        apps_api._offered("joybot_address_1", "default", "https://notes.example/mcp")


def test_what_an_app_offers_says_which_actions_are_on_now_by_apps_py(client, monkeypatch):
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]
    client.put(f"/apps/{entry}", json={"actions": [
        {"tool": "get_page", "read_only": False, "on": True, "asks": True},
        {"tool": "list_pages", "read_only": True, "on": True, "asks": True},
        {"tool": "create_page", "read_only": False, "on": False, "asks": True},
    ]})
    offered_tools(monkeypatch, [("get_page", "", True), ("list_pages", "", True), ("create_page", "", False),
                                ("delete_page", "", False)])
    tools = client.post(f"/apps/{entry}/offered", json={"agent": "mutoni"}).json()["tools"]
    assert {one["tool"]: one["on"] for one in tools} == {
        "get_page": False,     # re-marked read-only by the server since the save: off until saved again
        "list_pages": True,
        "create_page": False,  # switched off by the Owner
        "delete_page": False,  # new since the save
    }


# ── review 207 (send back 1) ─────────────────────────────────────────────────

def test_offered_checks_the_address_again_and_connects_nowhere_private(client, monkeypatch):
    """The guard resolves the host again before every call; so does reading what an app offers, which connects
    out with the Agent's sign-in. A name that now resolves to a private address is refused, and nothing connects."""
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]
    asked = offered_tools(monkeypatch, [])
    monkeypatch.setattr(api._part("apps"), "_resolve", lambda host, port: ["10.0.0.5"])
    answer = client.post(f"/apps/{entry}/offered", json={"agent": "mutoni"})
    assert answer.status_code == 422 and "private network" in answer.json()["detail"]
    assert asked == []


def test_offered_says_so_and_connects_nowhere_when_the_agents_settings_hold_another_address(client, monkeypatch):
    entry = add(client, agents=["mutoni"]).json()["app"]["entry"]

    def elsewhere(entry, agent, address):
        raise apps_api.NotTheAddress()

    monkeypatch.setattr(apps_api, "_offered", elsewhere)
    answer = client.post(f"/apps/{entry}/offered", json={"agent": "mutoni"})
    assert answer.status_code == 409 and answer.json()["detail"] == apps_api.ANOTHER_ADDRESS


def settings(root):
    """The connectors in the first Agent's settings, read by the engine's own reader."""
    from hermes_cli.mcp_config import _get_mcp_servers

    return {name: dict(config) for name, config in _get_mcp_servers().items()} if (root / "config.yaml").exists() else {}


def test_offered_connects_only_to_the_address_joyfillia_added(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.yaml").write_text("mcp_servers:\n  joybot_address_1:\n    url: https://other.example/mcp\n")
    with pytest.raises(apps_api.NotTheAddress):
        apps_api._offered("joybot_address_1", "default", "https://notes.example/mcp")


def test_the_connector_is_written_whole_in_one_save_marked_untrusted(client, root):
    entry = add(client, agents=["default"]).json()["app"]["entry"]
    answer = client.post(f"/apps/{entry}/connectors", json={"agent": "default", "signs_in": True})
    assert answer.status_code == 200
    assert settings(root)[entry] == {"url": "https://notes.example/mcp", "auth": "oauth", "trust": "untrusted"}
    assert client.post(f"/apps/{entry}/connectors/remove", json={"agent": "default"}).status_code == 200
    assert entry not in settings(root)
    assert client.post(f"/apps/{entry}/connectors/remove", json={"agent": "default"}).status_code == 200  # gone is fine


def test_a_connector_is_written_only_for_an_allowed_agent_at_a_public_address(client, root, monkeypatch):
    entry = add(client, agents=["default"]).json()["app"]["entry"]
    other = add(client, agents=["mutoni"]).json()["app"]["entry"]
    assert client.post(f"/apps/{other}/connectors", json={"agent": "default"}).status_code == 422
    monkeypatch.setattr(api._part("apps"), "_resolve", lambda host, port: ["127.0.0.1"])
    assert client.post(f"/apps/{entry}/connectors", json={"agent": "default"}).status_code == 422
    mail = client.post("/apps", json={"kind": "mail", "name": "Work", "agents": ["default"]}).json()["app"]["entry"]
    assert client.post(f"/apps/{mail}/connectors", json={"agent": "default"}).status_code == 422
    assert settings(root) == {}


def test_a_write_that_fails_is_taken_back_and_said_in_fixed_words(client, root, monkeypatch):
    entry = add(client, agents=["default"]).json()["app"]["entry"]
    mcp_config = __import__("hermes_cli.mcp_config", fromlist=["_save_mcp_server"])
    real = mcp_config._save_mcp_server

    def half(name, config):
        real(name, config)
        raise OSError("disk full at made-up-path-88")

    monkeypatch.setattr(mcp_config, "_save_mcp_server", half)
    answer = client.post(f"/apps/{entry}/connectors", json={"agent": "default", "signs_in": False})
    assert answer.status_code == 502 and "made-up-path-88" not in answer.text
    assert entry not in settings(root)


def test_a_connector_of_the_same_name_already_there_is_never_overwritten(client, root):
    entry = add(client, agents=["default"]).json()["app"]["entry"]
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.yaml").write_text(f"mcp_servers:\n  {entry}:\n    url: https://other.example/mcp\n")
    answer = client.post(f"/apps/{entry}/connectors", json={"agent": "default"})
    assert answer.status_code == 409
    assert settings(root)[entry] == {"url": "https://other.example/mcp"}


def test_a_new_agents_connector_signs_in_as_the_others_do(client, root, monkeypatch):
    """Whether a connector signs in is read from what is written for the app, never guessed on the screen."""
    entry = add(client, agents=["default"]).json()["app"]["entry"]
    client.post(f"/apps/{entry}/connectors", json={"agent": "default", "signs_in": False})
    client.post(f"/apps/{entry}/connectors/remove", json={"agent": "default"})
    assert apps_api._signs_in(entry, ["default"]) is None  # nothing written anywhere: the door's own default
    client.post(f"/apps/{entry}/connectors", json={"agent": "default", "signs_in": False})
    assert apps_api._signs_in(entry, ["default"]) is False


# ── review 207, round 2 (send back 2) ────────────────────────────────────────


def test_only_an_entry_name_of_joyfillias_own_is_written_or_removed(client, root):
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.yaml").write_text("mcp_servers:\n  notanentry:\n    url: https://mine.example/mcp\n")
    assert client.post("/apps/notanentry/connectors/remove", json={"agent": "default"}).status_code == 404
    assert client.post("/apps/notanentry/connectors", json={"agent": "default"}).status_code == 404
    assert settings(root) == {"notanentry": {"url": "https://mine.example/mcp"}}


def test_an_agent_that_is_gone_has_nothing_to_remove_and_that_is_done(client):
    entry = add(client, agents=["default"]).json()["app"]["entry"]
    answer = client.post(f"/apps/{entry}/connectors/remove", json={"agent": "gone-agent"})
    assert answer.status_code == 200 and answer.json() == {"removed": "gone-agent"}
