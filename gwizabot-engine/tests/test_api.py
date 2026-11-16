import importlib.util
import shutil
import sys

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

store_part = part("store")
BrainStore = store_part.BrainStore

TODAY_FROM = "2026-11-16T15:00:00Z"
VERSION = int((ADDON_DIR / "VERSION").read_text())


def load_api():
    """The web API file, imported by itself the way Hermes imports it."""
    spec = importlib.util.spec_from_file_location("brain_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/gwizabot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/gwizabot"
        yield started


@pytest.fixture
def bakery(root):
    store = BrainStore(root / "gwizabot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["keza", "shema"])
    store.record(
        text="The oven supplier is Kigali Steel", layer="workspace", workspace_id=workspace.id,
        recorded_by="keza", stated_by_owner=False, source_kind="conversation", source_ref="c-1",
    )
    store.note_seen("keza", VERSION)
    store.note_seen("old-copy", VERSION - 1)
    store.close()
    return workspace


def add(client, text, layer="company", workspace_id=None):
    return client.post("/memories", json={"text": text, "layer": layer, "workspace_id": workspace_id})


def test_health_reports_the_version(client):
    assert client.get("/health").json() == {"ok": True, "version": int((ADDON_DIR / "VERSION").read_text())}


def test_the_summary_counts_and_lists_workspaces_with_their_members(client, bakery):
    add(client, "The Owner wants one-page reports")

    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    assert body["reachable"] is True
    assert (body["company"], body["workspace"]) == (1, 1)
    assert body["workspaces"] == [
        {"id": bakery.id, "name": "Bakery", "member_ids": ["keza", "shema"], "reader_ids": [], "memory_count": 1}
    ]
    assert body["problem"] is None


def test_the_summary_counts_what_is_new_today(client, bakery):
    assert client.get("/summary", params={"today_from": "2000-01-01T00:00:00Z"}).json()["new_today"] == 1
    assert client.get("/summary", params={"today_from": "2999-01-01T00:00:00Z"}).json()["new_today"] == 0
    assert client.get("/summary").status_code == 422


def test_the_summary_says_who_is_connected(client, bakery):
    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    # An Agent still running an older copy of the add-on does not count: see "old-copy" in the fixture.
    assert list(body["connected"]) == ["keza"] and body["connected"]["keza"].endswith("Z")
    assert body["version"] == VERSION


def test_the_summary_passes_on_a_noted_problem_without_its_details(client, bakery, root):
    store_part.note_problem(root / "gwizabot", agent="keza", operation="record", error=RuntimeError("secret words"))

    problem = client.get("/summary", params={"today_from": TODAY_FROM}).json()["problem"]

    assert set(problem) == {"at", "agent", "operation"} and problem["agent"] == "keza"


def test_an_unreadable_store_is_reported_not_shown_as_empty(client, root):
    (root / "gwizabot").mkdir()
    (root / "gwizabot" / "brain.db").write_bytes(b"this is not a database, it is a text file" * 40)

    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    assert body == {"reachable": False}
    assert client.get("/memories").status_code == 503
    assert add(client, "Lost words").status_code == 503


def test_an_empty_brain_is_reachable_and_empty(client):
    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    assert (body["reachable"], body["company"], body["workspace"], body["workspaces"]) == (True, 0, 0, [])
    assert client.get("/memories").json() == {"memories": []}


def test_the_owner_adds_a_memory_and_it_is_marked_as_stated_by_the_owner(client, bakery):
    made = add(client, "  Delivery day is Thursday ", layer="workspace", workspace_id=bakery.id)

    assert made.status_code == 200
    memory = made.json()["memory"]
    assert (memory["text"], memory["layer"], memory["workspace_id"]) == ("Delivery day is Thursday", "workspace", bakery.id)
    assert (memory["recorded_by"], memory["stated_by_owner"], memory["source_kind"]) == ("owner", True, "owner")
    assert memory["owner_reported"] is False
    assert memory["recorded_at"].endswith("Z") and memory["edited_at"] is None


def test_the_newest_memories_come_first_when_nothing_is_searched(client, bakery):
    add(client, "The Owner wants one-page reports")

    listed = client.get("/memories").json()["memories"]

    assert [m["text"] for m in listed] == ["The Owner wants one-page reports", "The oven supplier is Kigali Steel"]
    assert len(client.get("/memories", params={"limit": 1}).json()["memories"]) == 1


def test_searching_as_the_owner_types(client, bakery):
    assert [m["text"] for m in client.get("/memories", params={"query": "suppl"}).json()["memories"]] == [
        "The oven supplier is Kigali Steel"
    ]
    assert client.get("/memories", params={"query": "zebra"}).json() == {"memories": []}
    assert client.get("/memories", params={"query": '"; DROP'}).status_code == 200


def test_filtering_by_layer_and_by_workspace(client, bakery):
    add(client, "The oven budget is set by the Owner")
    lending = client.post("/workspaces", json={"name": "Lending"}).json()["workspace"]
    add(client, "The oven loan is at 4 percent", layer="workspace", workspace_id=lending["id"])

    def found(**params):
        return sorted(m["text"] for m in client.get("/memories", params=params).json()["memories"])

    assert found(layer="company") == ["The oven budget is set by the Owner"]
    assert found(layer="workspace") == ["The oven loan is at 4 percent", "The oven supplier is Kigali Steel"]
    assert found(workspace_id=lending["id"]) == ["The oven loan is at 4 percent"]
    assert found(query="oven", workspace_id=bakery.id) == ["The oven supplier is Kigali Steel"]
    assert len(found(query="oven")) == 3
    assert client.get("/memories", params={"layer": "private"}).status_code == 422


def test_correcting_a_memory(client, bakery):
    changed = client.patch("/memories/1", json={"text": "The oven supplier is Rwanda Steel"})

    memory = changed.json()["memory"]
    assert (memory["text"], memory["stated_by_owner"], memory["recorded_by"]) == ("The oven supplier is Rwanda Steel", True, "keza")
    assert memory["edited_at"] is not None
    assert client.get("/memories", params={"query": "Kigali"}).json() == {"memories": []}


def test_moving_a_memory_to_company_memory(client, bakery):
    moved = client.patch("/memories/1", json={"layer": "company", "workspace_id": None}).json()["memory"]

    assert (moved["layer"], moved["workspace_id"], moved["stated_by_owner"]) == ("company", None, False)
    assert client.patch("/memories/1", json={"layer": "workspace", "workspace_id": 99}).status_code == 422
    assert client.patch("/memories/1", json={}).status_code == 422
    assert client.patch("/memories/999", json={"text": "No such Memory"}).status_code == 404


def test_deleting_a_memory_then_deleting_it_again(client, bakery):
    assert client.delete("/memories/1").json() == {"deleted": True}
    assert client.delete("/memories/1").status_code == 404
    assert client.get("/memories").json() == {"memories": []}


@pytest.mark.parametrize("text", ["", "   ", "x" * 2001, None, 7])
def test_a_memory_that_cannot_be_kept_is_refused_in_words(client, text):
    refused = add(client, text)

    assert refused.status_code == 422
    detail = refused.json()["detail"]
    assert isinstance(detail, str) and detail.endswith(".")
    assert client.get("/memories").json() == {"memories": []}


def test_a_memory_for_a_workspace_that_does_not_exist_is_refused(client):
    refused = add(client, "Orphan", layer="workspace", workspace_id=5)

    assert refused.status_code == 422 and "Workspace" in refused.json()["detail"]


def test_creating_a_workspace_and_choosing_its_members_and_readers(client):
    made = client.post("/workspaces", json={"name": " Lending "}).json()["workspace"]
    assert made == {"id": made["id"], "name": "Lending", "member_ids": [], "reader_ids": [], "memory_count": 0}

    changed = client.patch(
        f"/workspaces/{made['id']}", json={"name": "Micro Lending", "member_ids": ["mutoni", "keza"], "reader_ids": ["teta", "keza"]}
    ).json()["workspace"]

    assert changed["name"] == "Micro Lending"
    assert changed["member_ids"] == ["keza", "mutoni"] and changed["reader_ids"] == ["teta"]
    assert client.patch(f"/workspaces/{made['id']}", json={"member_ids": []}).json()["workspace"]["member_ids"] == []
    assert client.patch("/workspaces/999", json={"name": "Nowhere"}).status_code == 404
    assert client.patch(f"/workspaces/{made['id']}", json={"member_ids": "keza"}).status_code == 422


def test_a_second_workspace_with_the_same_name_is_refused(client, bakery):
    refused = client.post("/workspaces", json={"name": "bakery"})

    assert refused.status_code == 422 and "already" in refused.json()["detail"]
    assert client.post("/workspaces", json={"name": "  "}).status_code == 422
    assert client.post("/workspaces", json={}).status_code == 422


def test_attaching_reports_each_agent(client, root, monkeypatch):
    shutil.copytree(ADDON_DIR, root / "plugins" / "gwizabot", ignore=shutil.ignore_patterns("__pycache__"))
    for agent in ("keza", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    settings_written = []

    def write(home):
        if home.name == "teta":
            raise OSError("read-only")
        settings_written.append(home.name)
        return True

    monkeypatch.setattr(api._part("attach"), "write_brain_setting", write)

    report = client.post("/agents/attach").json()

    assert report == {"attached": ["default", "keza"], "unchanged": [], "failed": [{"agent": "teta", "reason": "OSError"}]}
    assert (root / "profiles" / "keza" / "plugins" / "gwizabot" / "store.py").is_file()


def test_attaching_before_the_add_on_is_installed_says_so(client):
    refused = client.post("/agents/attach")

    assert refused.status_code == 503 and "installed" in refused.json()["detail"]
