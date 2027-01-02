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
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


@pytest.fixture
def bakery(root):
    store = BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema"])
    store.record(
        text="The oven supplier is Kigali Steel", layer="workspace", workspace_id=workspace.id,
        recorded_by="frank", stated_by_owner=False, source_kind="conversation", source_ref="c-1",
    )
    store.note_seen("frank", VERSION)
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
        {"id": bakery.id, "name": "Bakery", "member_ids": ["frank", "shema"], "reader_ids": [], "memory_count": 1,
         "folder": None, "tint": None, "session_order": []}
    ]
    assert body["problem"] is None


def test_the_summary_lists_every_agent_with_its_own_folder_and_none_when_it_cannot_be_made(client, root, monkeypatch):
    """Brief 275, slice 3, step 3: an Agent's own chat works in `<home>/Joyfillia/Agents/<id>`, listed for main here. A
    folder that cannot be made lists the Agent without one; the summary itself still answers."""
    folders = part("agent_folders")
    home = folders.home()
    for name in ("frank", "con"):
        (root / "profiles" / name).mkdir(parents=True)
        (root / "profiles" / name / "config.yaml").write_text("")
    agents = home / "Joyfillia" / "Agents"
    agents.mkdir(parents=True)
    (agents / "frank").write_text("in the way")

    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    assert body["reachable"] is True
    real = agents.resolve()
    # Brief 275, step 4, part A: each row tells the place too, also for an Agent listed without a folder.
    assert body["agents"] == [
        {"id": "default", "folder": str(real / "default"), "place": str(real / "default")},
        {"id": "con", "folder": str(real / "con (Agent)"), "place": str(real / "con (Agent)")},
        {"id": "frank", "folder": None, "place": str(real / "frank")},
    ]
    assert (agents / "default").is_dir() and (agents / "con (Agent)").is_dir()


def test_the_summary_tells_the_home_folder_and_still_answers_when_it_cannot(client, monkeypatch):
    """Brief 275, step 4, part B, slice 2: the window tells a conversation started in the home folder itself (JF-32) by
    the home folder the add-on knows (`agent_folders.home`). When it cannot be told, the summary says None."""
    folders = api._part("agent_folders")

    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()
    assert body["home"] == str(folders.home())

    def broken():
        raise RuntimeError("no home")

    monkeypatch.setattr(folders, "home", broken)
    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()
    assert body["reachable"] is True and body["home"] is None


def test_the_summary_tries_a_missing_folder_again_only_for_the_agent_whose_chat_asks(client, root, monkeypatch):
    """The poll (no `make_folder`) never tries a failed folder again; the chat's own read names its Agent."""
    folders = api._part("agent_folders")
    full = {"on": True}
    real = folders._make

    def make(folder):
        if full["on"]:
            raise OSError(28, "No space left on device")
        return real(folder)

    monkeypatch.setattr(folders, "_make", make)
    monkeypatch.setattr(folders, "_tried", set())

    def folder_of_default(**params):
        body = client.get("/summary", params={"today_from": TODAY_FROM, **params}).json()
        return body["agents"][0]["folder"]

    assert folder_of_default() is None
    full["on"] = False
    assert folder_of_default() is None, "the poll"
    assert folder_of_default(make_folder="frank") is None, "another name"
    assert folder_of_default(make_folder="default") == str((folders.home() / "Joyfillia" / "Agents" / "default").resolve())


def test_the_summary_answers_when_listing_the_agents_fails(client, monkeypatch):
    def broken(data_folder, again=None):
        raise RuntimeError("the profiles folder could not be read")

    monkeypatch.setattr(api._part("agent_folders"), "listed", broken)

    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    assert body["reachable"] is True and body["agents"] == []


def test_the_summary_counts_what_is_new_today(client, bakery):
    assert client.get("/summary", params={"today_from": "2000-01-01T00:00:00Z"}).json()["new_today"] == 1
    assert client.get("/summary", params={"today_from": "2999-01-01T00:00:00Z"}).json()["new_today"] == 0
    assert client.get("/summary").status_code == 422


def test_the_summary_says_who_is_connected(client, bakery):
    body = client.get("/summary", params={"today_from": TODAY_FROM}).json()

    # An Agent still running an older copy of the add-on does not count: see "old-copy" in the fixture.
    assert list(body["connected"]) == ["frank"] and body["connected"]["frank"].endswith("Z")
    assert body["version"] == VERSION


def test_the_summary_passes_on_a_noted_problem_without_its_details(client, bakery, root):
    store_part.note_problem(root / "joybot", agent="frank", operation="record", error=RuntimeError("secret words"))

    problem = client.get("/summary", params={"today_from": TODAY_FROM}).json()["problem"]

    assert set(problem) == {"at", "agent", "operation"} and problem["agent"] == "frank"


def test_an_unreadable_store_is_reported_not_shown_as_empty(client, root):
    (root / "joybot").mkdir()
    (root / "joybot" / "brain.db").write_bytes(b"this is not a database, it is a text file" * 40)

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
    assert (memory["text"], memory["stated_by_owner"], memory["recorded_by"]) == ("The oven supplier is Rwanda Steel", True, "frank")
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
    assert made == {
        "id": made["id"], "name": "Lending", "member_ids": [], "reader_ids": [], "memory_count": 0, "folder": None, "tint": None, "session_order": [],
    }

    changed = client.patch(
        f"/workspaces/{made['id']}", json={"name": "Micro Lending", "member_ids": ["mutoni", "frank"], "reader_ids": ["teta", "frank"]}
    ).json()["workspace"]

    assert changed["name"] == "Micro Lending"
    assert changed["member_ids"] == ["frank", "mutoni"] and changed["reader_ids"] == ["teta"]
    assert client.patch(f"/workspaces/{made['id']}", json={"member_ids": []}).json()["workspace"]["member_ids"] == []
    assert client.patch("/workspaces/999", json={"name": "Nowhere"}).status_code == 404
    assert client.patch(f"/workspaces/{made['id']}", json={"member_ids": "frank"}).status_code == 422


def test_a_second_workspace_with_the_same_name_is_refused(client, bakery):
    refused = client.post("/workspaces", json={"name": "bakery"})

    assert refused.status_code == 422 and "already" in refused.json()["detail"]
    assert client.post("/workspaces", json={"name": "  "}).status_code == 422
    assert client.post("/workspaces", json={}).status_code == 422


def test_attaching_reports_each_agent(client, root, monkeypatch):
    shutil.copytree(ADDON_DIR, root / "plugins" / "joybot", ignore=shutil.ignore_patterns("__pycache__"))
    for agent in ("frank", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    settings_written = []

    def write(home):
        if home.name == "teta":
            raise OSError("read-only")
        settings_written.append(home.name)
        return True

    monkeypatch.setattr(api._part("attach"), "write_agent_settings", write)

    report = client.post("/agents/attach").json()

    assert report == {"attached": ["default", "frank"], "unchanged": [], "failed": [{"agent": "teta", "reason": "OSError"}]}
    assert (root / "profiles" / "frank" / "plugins" / "joybot" / "store.py").is_file()


def test_attaching_also_writes_the_companys_own_settings(client, root, source, monkeypatch):
    attach = api._part("attach")
    attach.place_copy(source, root / "plugins" / "joybot")
    monkeypatch.setattr(attach, "write_agent_settings", lambda home: False)
    monkeypatch.setattr(attach, "installed_memory_gb", lambda: 15.9)
    written = []
    monkeypatch.setattr(attach, "write_company_settings", lambda home, *, memory_gb: written.append((home, memory_gb)) or True)

    assert client.post("/agents/attach").status_code == 200
    assert written == [(root, 15.9)]


def test_company_settings_that_cannot_be_written_do_not_stop_the_attaching(client, root, source, monkeypatch):
    attach = api._part("attach")
    attach.place_copy(source, root / "plugins" / "joybot")
    monkeypatch.setattr(attach, "write_agent_settings", lambda home: False)

    def refuse(home, *, memory_gb):
        raise OSError("read-only")

    monkeypatch.setattr(attach, "write_company_settings", refuse)

    assert client.post("/agents/attach").status_code == 200


def test_attaching_before_the_add_on_is_installed_says_so(client):
    refused = client.post("/agents/attach")

    assert refused.status_code == 503 and "installed" in refused.json()["detail"]


# ── spending, Budgets and Approval requests ──────────────────────────────────

books_part = part("books")
budget = part("budget")
DAY_FROM = "2026-11-15T15:00:00Z"
DETAIL = {"to": "anna@example.com", "subject": "Quote", "body": "Dear Anna", "command": "agentmail send"}


class At:
    """A clock the test sets."""

    def __init__(self, at: str = "2026-11-16T00:10:00Z") -> None:
        self.at = at

    def __call__(self) -> str:
        return self.at


@pytest.fixture
def at() -> At:
    return At()


@pytest.fixture
def books(root, at):
    store = BrainStore(root / "joybot")
    yield books_part.Books(store, now=at)
    store.close()


@pytest.fixture(autouse=True)
def engine_started_long_ago(monkeypatch, at):
    """The engine has been running since before anything in these tests was asked."""
    monkeypatch.setattr(api._part("guard"), "STARTED_AT", "2026-11-01T00:00:00Z")
    # The longest wait is measured on the test's clock. On the computer's clock every request
    # asked here is days old, and the list would close it as timed out.
    monkeypatch.setattr(api, "_now", at)


def spend(books, call_id, agent, cost, model="m"):
    books.record_spend(call_id=call_id, agent=agent, kind="turn", model=model, provider="p", tokens={}, cost_usd=cost)


def ask(books, call_id, agent="frank"):
    return books.open_request(call_id=call_id, agent=agent, session_id="s1", tool="terminal", kind="email",
                              summary="Email to anna@example.com: Quote", detail=DETAIL)


def test_spend_gives_todays_total_per_agent_the_budgets_and_who_is_paused(client, root, books, at):
    (root / "profiles" / "teta").mkdir(parents=True)
    (root / "profiles" / "teta" / "config.yaml").write_text("")
    at.at = "2026-11-15T14:59:59Z"
    spend(books, "yesterday", "frank", 5.0)
    at.at = "2026-11-16T00:10:00Z"
    spend(books, "r1", "frank", 1.25)
    spend(books, "r2", "shema", 0.25)

    answer = client.get("/spend", params={"today_from": DAY_FROM}).json()

    assert answer == {
        "company": 1.5, "by_agent": {"frank": 1.25, "shema": 0.25}, "unpriced_calls": 0, "unpriced_models": [],
        "unpriced_by_agent": {},
        "on_plan_calls": 0,
        "on_plan_by_agent": {},
        "budgets": {"company_per_day": 2.0, "agent_per_day": 1.0}, "reached": None, "paused_agents": ["frank"],
        "plan_runs": {"limit": 100, "used": 0},
    }


def test_spend_names_the_company_budget_when_it_is_reached_and_pauses_everyone(client, root, books):
    (root / "profiles" / "teta").mkdir(parents=True)
    (root / "profiles" / "teta" / "config.yaml").write_text("")
    spend(books, "r1", "frank", 0.75)
    spend(books, "r2", "shema", 1.5)

    answer = client.get("/spend", params={"today_from": DAY_FROM}).json()

    assert answer["reached"] == {"which": "company", "budget": 2.0, "spent": 2.25}
    assert answer["paused_agents"] == ["default", "frank", "shema", "teta"]


def test_spend_says_which_calls_could_not_be_priced(client, books):
    spend(books, "r1", "frank", None, model="x/unknown")
    spend(books, "r2", "frank", 0.5)

    answer = client.get("/spend", params={"today_from": DAY_FROM}).json()

    assert (answer["company"], answer["unpriced_calls"], answer["unpriced_models"]) == (0.5, 1, ["x/unknown"])


def test_spend_with_no_limit_reports_no_budget_and_nobody_paused(client, books):
    books.set_setting(budget.COMPANY_KEY, "")
    books.set_setting(budget.AGENT_KEY, "")
    spend(books, "r1", "frank", 50.0)

    answer = client.get("/spend", params={"today_from": DAY_FROM}).json()

    assert answer["budgets"] == {"company_per_day": None, "agent_per_day": None}
    assert (answer["reached"], answer["paused_agents"]) == (None, [])


def test_spend_on_a_day_with_nothing_spent_is_zero_with_the_starting_budgets(client):
    assert client.get("/spend", params={"today_from": DAY_FROM}).json() == {
        "company": 0.0, "by_agent": {}, "unpriced_calls": 0, "unpriced_models": [], "unpriced_by_agent": {},
        "on_plan_calls": 0, "on_plan_by_agent": {},
        "budgets": {"company_per_day": 2.0, "agent_per_day": 1.0}, "reached": None, "paused_agents": [],
        "plan_runs": {"limit": 100, "used": 0},
    }


def test_changing_one_budget_leaves_the_other(client):
    changed = client.put("/budgets", json={"company_per_day": 2.5})

    assert changed.status_code == 200
    assert changed.json() == {"budgets": {"company_per_day": 2.5, "agent_per_day": 1.0}, "plan_runs_per_day": 100}
    assert client.get("/spend", params={"today_from": DAY_FROM}).json()["budgets"] == {"company_per_day": 2.5, "agent_per_day": 1.0}


def test_emptying_a_budget_removes_the_limit(client):
    changed = client.put("/budgets", json={"agent_per_day": None}).json()

    assert changed == {"budgets": {"company_per_day": 2.0, "agent_per_day": None}, "plan_runs_per_day": 100}


def test_an_amount_is_kept_to_the_cent(client):
    assert client.put("/budgets", json={"company_per_day": "3.456"}).json()["budgets"]["company_per_day"] == 3.46


@pytest.mark.parametrize("amount", [0, -3, "lots", 10001, True, [2]])
def test_an_amount_that_makes_no_sense_is_refused_in_words(client, amount):
    refused = client.put("/budgets", json={"company_per_day": amount})

    assert refused.status_code == 422
    assert refused.json()["detail"] == "A Budget is an amount in dollars from $0.01 to $10,000, or empty for no limit."


def test_one_refused_amount_changes_neither_budget(client):
    refused = client.put("/budgets", json={"company_per_day": 5, "agent_per_day": "lots"})

    assert refused.status_code == 422
    assert client.get("/spend", params={"today_from": DAY_FROM}).json()["budgets"] == {"company_per_day": 2.0, "agent_per_day": 1.0}


def test_approvals_lists_what_waits_and_what_was_decided_today(client, books, at):
    at.at = "2026-11-15T10:00:00Z"
    ask(books, "old")
    books.close_request("old", "approved")
    at.at = "2026-11-16T00:10:00Z"
    ask(books, "first")
    at.at = "2026-11-16T00:20:00Z"
    ask(books, "second", "shema")
    ask(books, "third")
    at.at = "2026-11-16T00:30:00Z"
    books.close_request("third", "declined")

    answer = client.get("/approvals", params={"today_from": DAY_FROM}).json()

    assert [request["call_id"] for request in answer["waiting"]] == ["first", "second"]
    assert [(request["call_id"], request["outcome"]) for request in answer["decided"]] == [("third", "declined")]


def test_a_request_shows_who_asks_what_and_to_whom(client, books):
    ask(books, "t1")

    [request] = client.get("/approvals", params={"today_from": DAY_FROM}).json()["waiting"]

    assert request == {
        "id": 1, "call_id": "t1", "agent": "frank", "session_id": "s1", "tool": "terminal", "kind": "email",
        "summary": "Email to anna@example.com: Quote", "detail": DETAIL, "asked_at": "2026-11-16T00:10:00Z",
        "outcome": None, "decided_at": None,
    }


def test_requests_asked_before_the_engine_started_are_shown_as_lost(client, books, at, monkeypatch):
    ask(books, "before-the-restart")
    at.at = "2026-11-16T00:20:00Z"
    ask(books, "after-the-restart")
    monkeypatch.setattr(api._part("guard"), "STARTED_AT", "2026-11-16T00:15:00Z")

    answer = client.get("/approvals", params={"today_from": DAY_FROM}).json()

    assert [request["call_id"] for request in answer["waiting"]] == ["after-the-restart"]
    assert [(request["call_id"], request["outcome"]) for request in answer["decided"]] == [("before-the-restart", "lost")]


def test_spend_and_approvals_need_the_day(client):
    assert client.get("/spend").status_code == 422
    assert client.get("/approvals").status_code == 422


def test_an_unreadable_store_is_a_503_for_spend_and_approvals(client, root):
    (root / "joybot").mkdir()
    (root / "joybot" / "brain.db").write_bytes(b"this is not a database at all " * 200)

    for call in (client.get("/spend", params={"today_from": DAY_FROM}), client.get("/approvals", params={"today_from": DAY_FROM}),
                 client.put("/budgets", json={"company_per_day": 3})):
        assert call.status_code == 503
        assert call.json()["detail"] == "The Brain could not be reached."


def test_a_request_older_than_the_longest_wait_is_shown_as_timed_out_not_as_waiting(client, books, at, monkeypatch):
    at.at = "2026-11-14T00:00:00Z"
    ask(books, "two-days-old")
    at.at = "2026-11-16T00:10:00Z"
    ask(books, "fresh")
    monkeypatch.setattr(api, "_now", lambda: "2026-11-16T00:20:00Z")

    answer = client.get("/approvals", params={"today_from": DAY_FROM}).json()

    assert [request["call_id"] for request in answer["waiting"]] == ["fresh"]
    assert [(request["call_id"], request["outcome"]) for request in answer["decided"]] == [("two-days-old", "timed_out")]


# ── the Company and its Agents ────────────────────────────────────────────────


def hired(root, agent, **own):
    import hermes_yaml as yaml

    home = root if agent == "default" else root / "profiles" / agent
    home.mkdir(parents=True, exist_ok=True)
    (home / "config.yaml").write_text("")
    if own:
        (home / "profile.yaml").write_text(yaml.safe_dump({"ui_meta": {"joybot": own}}), encoding="utf-8")
    return home


def test_the_company_starts_without_names_and_keeps_what_the_owner_gives(client):
    assert client.get("/company").json() == {"company": {"name": "", "owner": "", "owner_email": ""}}
    saved = client.put("/company", json={"name": "Kigali Bakes", "owner": "Moses"})
    assert saved.json() == {"company": {"name": "Kigali Bakes", "owner": "Moses", "owner_email": ""}}
    assert client.put("/company", json={"owner_email": "moses@example.com"}).json()["company"]["name"] == "Kigali Bakes"
    assert client.get("/company").json()["company"]["owner_email"] == "moses@example.com"


def test_a_bad_address_is_refused_in_words_and_changes_nothing(client):
    client.put("/company", json={"name": "Kigali Bakes"})
    refused = client.put("/company", json={"name": "Other", "owner_email": "not an address"})
    assert refused.status_code == 422 and "email" in refused.json()["detail"]
    assert client.get("/company").json()["company"] == {"name": "Kigali Bakes", "owner": "", "owner_email": ""}
    assert client.put("/company", json={}).status_code == 422


def test_the_staff_are_listed_from_their_own_records(client, root):
    hired(root, "frank", name="Frank", role="Researcher", mascot="frank")
    hired(root, "shema", name="Shema", finished=False)
    assert client.get("/staff").json() == {
        "staff": [
            {"agent_id": "default", "name": "Stella", "role": "Chief of Staff", "mascot": "stella", "finished": True},
            {"agent_id": "frank", "name": "Frank", "role": "Researcher", "mascot": "frank", "finished": True},
            {"agent_id": "shema", "name": "Shema", "role": "", "mascot": "", "finished": False},
        ]
    }


def test_what_an_agent_is_told_is_offered_with_whether_it_may_be_written(client, root):
    home = hired(root, "frank", name="Frank", role="Researcher")
    client.put("/company", json={"name": "Kigali Bakes", "owner": "Moses"})

    (home / "SOUL.md").write_text("You are Hermes Agent, built by Nous Research. Be direct.", encoding="utf-8")
    offered = client.get("/staff/frank/soul").json()
    assert offered["replace"] is True and offered["current"] is False
    assert offered["text"].startswith("# Frank\n") and "Kigali Bakes" in offered["text"]

    (home / "SOUL.md").write_text(offered["text"], encoding="utf-8")
    assert client.get("/staff/frank/soul").json() == {"text": offered["text"], "replace": True, "current": True}

    (home / "SOUL.md").write_text("You are Frank. Always answer in Kinyarwanda.", encoding="utf-8")
    kept = client.get("/staff/frank/soul").json()
    assert kept["replace"] is False and kept["current"] is False


def test_an_agent_with_no_text_yet_may_be_given_one(client, root):
    hired(root, "frank")
    assert client.get("/staff/frank/soul").json()["replace"] is True
    assert client.get("/staff/default/soul").json()["text"].startswith("# Stella\n")


def test_there_is_no_text_for_an_agent_that_does_not_exist(client, root):
    assert client.get("/staff/nobody/soul").status_code == 404
    assert client.get("/staff/..%2F..%2Fsecrets/soul").status_code == 404


def test_the_text_for_an_agent_about_to_be_hired(client):
    client.put("/company", json={"name": "Kigali Bakes", "owner": "Moses"})
    offered = client.post("/staff/soul", json={"name": " Ganza ", "role": "Writer"}).json()
    assert offered["text"].startswith("# Ganza\n") and "Writer" in offered["text"] and "Kigali Bakes" in offered["text"]
    assert "first contact" not in offered["text"]


@pytest.mark.parametrize("asked", [{"name": "  "}, {"role": "Writer"}, {"name": "Ganza", "role": "r" * 201}, {"name": "x" * 41}, {"name": 7}])
def test_a_hire_without_a_proper_name_or_role_gets_no_text(client, asked):
    assert client.post("/staff/soul", json=asked).status_code == 422


def test_a_hired_agents_text_is_the_one_it_would_be_given_again(client, root):
    text = client.post("/staff/soul", json={"name": "Ganza", "role": "Writer"}).json()["text"]
    home = hired(root, "ganza", name="Ganza", role="Writer")
    (home / "SOUL.md").write_text(text, encoding="utf-8")
    assert client.get("/staff/ganza/soul").json() == {"text": text, "replace": True, "current": True}


# ── the first run ─────────────────────────────────────────────────────────────


def test_a_new_company_has_not_been_set_up(client):
    assert client.get("/setup").json() == {"done": False}


def test_setup_is_done_once_the_owner_has_been_through_it(client):
    assert client.put("/setup", json={"done": True}).json() == {"done": True}
    assert client.get("/setup").json() == {"done": True}


def test_a_company_already_in_use_never_needs_setting_up(client, root):
    hired(root, "frank")
    assert client.get("/setup").json() == {"done": True}


def test_a_company_that_has_made_a_model_call_never_needs_setting_up(client, root):
    store = BrainStore(root / "joybot")
    part("books").Books(store).record_spend(
        call_id="c1", agent="default", kind="turn", model="m", provider="p", tokens={}, cost_usd=None
    )
    store.close()
    assert client.get("/setup").json() == {"done": True}


def test_the_owner_can_ask_for_the_first_run_again(client, root):
    hired(root, "frank")
    assert client.put("/setup", json={"done": False}).json() == {"done": False}
    assert client.get("/setup").json() == {"done": False}


def test_setup_takes_yes_or_no_only(client):
    assert client.put("/setup", json={"done": "yes"}).status_code == 422
    assert client.put("/setup", json={}).status_code == 422


# ── an Agent's email ──────────────────────────────────────────────────────────


@pytest.fixture
def email(monkeypatch):
    """Each Agent's settings, kept here instead of in files written through Hermes."""
    kept: dict[str, dict] = {}
    attach = api._part("attach")

    def write(home, *, connected):
        return attach._email_settings(kept.setdefault(home.name, {}), connected=connected)

    monkeypatch.setattr(attach, "write_email", write)
    monkeypatch.setattr(attach, "read_email", lambda home: attach.email_connected(kept.get(home.name, {})))
    return kept


def test_an_agent_is_set_to_read_only_and_back(client, root):
    hired(root, "frank")

    assert client.get("/agents/frank/reads-only").json() == {"agent": "frank", "reads_only": False}
    assert client.put("/agents/frank/reads-only", json={"reads_only": True}).json() == {"agent": "frank", "reads_only": True}
    assert client.get("/agents/frank/reads-only").json()["reads_only"] is True
    assert client.get("/agents/shema/reads-only").json()["reads_only"] is False
    client.put("/agents/frank/reads-only", json={"reads_only": False})
    assert client.get("/agents/frank/reads-only").json()["reads_only"] is False


def test_read_only_is_refused_for_an_agent_that_does_not_exist_or_a_value_that_is_not_yes_or_no(client, root):
    hired(root, "frank")

    assert client.put("/agents/nobody/reads-only", json={"reads_only": True}).status_code == 404
    assert client.put("/agents/frank/reads-only", json={"reads_only": "yes"}).status_code == 422


def test_no_agent_has_email_until_it_is_connected(client, root, email):
    hired(root, "frank")

    assert client.get("/agents/email").json() == {"connected": []}


def test_connecting_an_agents_email_gives_that_agent_the_tools(client, root, email):
    hired(root, "frank")
    hired(root, "shema")

    assert client.put("/agents/frank/email", json={"connected": True}).json() == {"agent": "frank", "connected": True, "changed": True}
    assert client.get("/agents/email").json() == {"connected": ["frank"]}
    assert "shema" not in email
    assert email["frank"]["mcp_servers"]["agentmail"]["headers"] == {"x-api-key": "${AGENTMAIL_API_KEY}"}


def test_connecting_twice_says_nothing_changed(client, root, email):
    hired(root, "frank")
    client.put("/agents/frank/email", json={"connected": True})

    assert client.put("/agents/frank/email", json={"connected": True}).json() == {"agent": "frank", "connected": True, "changed": False}


def test_taking_an_agents_email_away(client, root, email):
    hired(root, "frank")
    client.put("/agents/frank/email", json={"connected": True})

    assert client.put("/agents/frank/email", json={"connected": False}).json() == {"agent": "frank", "connected": False, "changed": True}
    assert client.get("/agents/email").json() == {"connected": []}


def test_the_first_agent_has_email_like_any_other(client, root, email):
    assert client.put("/agents/default/email", json={"connected": True}).json()["changed"] is True
    assert client.get("/agents/email").json() == {"connected": ["default"]}


def test_an_agent_that_does_not_exist_gets_no_email(client, email):
    assert client.put("/agents/nobody/email", json={"connected": True}).status_code == 404
    assert client.put("/agents/..%2Ffrank/email", json={"connected": True}).status_code == 404
    assert email == {}


def test_email_is_connected_or_it_is_not(client, root, email):
    hired(root, "frank")

    assert client.put("/agents/frank/email", json={"connected": "yes"}).status_code == 422
    assert client.put("/agents/frank/email", json={}).status_code == 422


def test_settings_that_cannot_be_written_are_reported_not_hidden(client, root, monkeypatch):
    hired(root, "frank")

    def write(home, *, connected):
        raise OSError("read-only")

    monkeypatch.setattr(api._part("attach"), "write_email", write)

    assert client.put("/agents/frank/email", json={"connected": True}).status_code == 503


def test_an_agent_whose_settings_cannot_be_read_counts_as_not_connected(client, root, monkeypatch):
    hired(root, "frank")

    def read(home):
        raise OSError("locked")

    monkeypatch.setattr(api._part("attach"), "read_email", read)

    assert client.get("/agents/email").json() == {"connected": []}


# ── a first run that was started and not finished ─────────────────────────────


def test_a_first_run_that_is_owed_stays_owed_when_an_agent_is_hired_before_it_is_finished(client, root):
    assert client.get("/setup").json() == {"done": False}

    hired(root, "frank")

    assert client.get("/setup").json() == {"done": False}


def test_a_first_run_that_is_owed_stays_owed_after_a_model_call(client, root):
    assert client.get("/setup").json() == {"done": False}

    store = BrainStore(root / "joybot")
    part("books").Books(store).record_spend(
        call_id="c1", agent="default", kind="turn", model="m", provider="p", tokens={}, cost_usd=None
    )
    store.close()

    assert client.get("/setup").json() == {"done": False}
    assert client.put("/setup", json={"done": True}).json() == {"done": True}
    assert client.get("/setup").json() == {"done": True}


# ── a Workspace is a folder ────────────────────────────────────────────────────


def listed(client) -> list[dict]:
    return client.get("/summary", params={"today_from": TODAY_FROM}).json()["workspaces"]


def test_a_workspace_is_made_with_its_folder_and_the_colour_of_its_tile(client, tmp_path):
    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()

    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes), "tint": "teta"}).json()["workspace"]

    assert made["folder"] == str(cakes.resolve())
    assert made["tint"] == "teta"
    assert [(w["name"], w["folder"], w["tint"]) for w in listed(client)] == [("Kigali Cakes", str(cakes.resolve()), "teta")]


def test_a_workspace_made_before_folders_has_none_and_is_given_one_later(client, bakery, tmp_path):
    assert listed(client)[0]["folder"] is None
    shop = tmp_path / "shop"
    shop.mkdir()

    changed = client.patch(f"/workspaces/{bakery.id}", json={"folder": str(shop), "tint": "frank"}).json()["workspace"]

    assert (changed["folder"], changed["tint"]) == (str(shop.resolve()), "frank")
    # Its Members are as they were.
    assert changed["member_ids"] == ["frank", "shema"]


@pytest.mark.parametrize(
    ("folder", "said"),
    [
        ("", "A Workspace needs a folder."),
        ("cakes", "Give the whole path of the folder, from the drive down."),
        (123, "A Workspace needs a folder."),
    ],
)
def test_a_folder_that_is_no_whole_path_is_refused_in_words(client, folder, said):
    answer = client.post("/workspaces", json={"name": "Cakes", "folder": folder})

    assert (answer.status_code, answer.json()["detail"]) == (422, said)
    assert listed(client) == []


def test_a_folder_that_does_not_exist_is_refused_and_nothing_is_made(client, tmp_path):
    answer = client.post("/workspaces", json={"name": "Cakes", "folder": str(tmp_path / "nowhere")})

    assert (answer.status_code, answer.json()["detail"]) == (422, "That folder does not exist.")
    assert not (tmp_path / "nowhere").exists()
    assert listed(client) == []


def test_the_data_folder_and_anything_inside_it_cannot_be_a_workspace(client, root):
    inside = root / "profiles"
    inside.mkdir(exist_ok=True)

    for folder in (root, inside):
        answer = client.post("/workspaces", json={"name": "Keys", "folder": str(folder)})
        assert answer.status_code == 422
        assert "keeps its own files" in answer.json()["detail"]


HOLDS_OWN = "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder."
HOLDS_AGENTS = "That folder holds the Agents' own folders. Choose another."


def test_a_folder_that_holds_the_data_folder_cannot_be_a_workspace(client, root, tmp_path):
    """Brief 275, slice 3, step 2 (the Owner's answer 4, 30 November 2026): not the home folder, nor any folder that
    holds Joyfillia's own files. A conversation there reaches them by a relative path. Judged by own_places' rule."""
    holder = root.parent
    link = tmp_path.parent / f"{tmp_path.name}-link"
    link.symlink_to(holder, target_is_directory=True)
    try:
        for folder in (holder, link, root.parent / "." / root.name / ".."):
            answer = client.post("/workspaces", json={"name": "Everything", "folder": str(folder)})
            assert (answer.status_code, answer.json()["detail"]) == (422, HOLDS_OWN), folder
            looked = client.post("/folders/look", json={"path": str(folder)})
            assert (looked.status_code, looked.json()["detail"]) == (422, HOLDS_OWN), folder
    finally:
        link.unlink()
    assert listed(client) == []


def test_a_workspace_may_not_be_hold_or_lie_in_the_agents_own_folders(client, root):
    """Review 295, finding 2: a Workspace's label for Low would reach every Agent's own folder, and a command at Low could
    then plant a link there. Not `Agents`, nothing in it, nor a folder that holds it (`Joyfillia`); own_places' rule."""
    home = part("agent_folders").home()
    agents = home / "Joyfillia" / "Agents"
    (agents / "frank" / "notes").mkdir(parents=True)
    bakery = home / "Joyfillia" / "Bakery"
    bakery.mkdir()
    near = home / "Joyfillia" / "Agents-old"
    near.mkdir()

    for folder in (agents, agents / "frank", agents / "frank" / "notes", home / "Joyfillia"):
        answer = client.post("/workspaces", json={"name": "Agents", "folder": str(folder)})
        assert (answer.status_code, answer.json()["detail"]) == (422, HOLDS_AGENTS), folder
        looked = client.post("/folders/look", json={"path": str(folder)})
        assert (looked.status_code, looked.json()["detail"]) == (422, HOLDS_AGENTS), folder
    assert listed(client) == []

    made = client.post("/workspaces", json={"name": "Bakery", "folder": str(bakery)})
    assert made.status_code == 200, "a Workspace beside the Agents' folders"
    assert client.post("/workspaces", json={"name": "Old", "folder": str(near)}).status_code == 200
    moved = client.patch(f"/workspaces/{made.json()['workspace']['id']}", json={"folder": str(agents)})
    assert (moved.status_code, moved.json()["detail"]) == (422, HOLDS_AGENTS)


def test_a_workspace_may_not_be_or_lie_in_the_missions_own_folder(client, root):
    """Brief 406: a Workspace's label for Low would reach every Task's folder, and its Agents would work among them."""
    missions = part("agent_folders").home() / "Joyfillia" / "Missions"
    (missions / "Mission 5" / "1 Report").mkdir(parents=True)
    near = missions.parent / "Missions-old"
    near.mkdir()
    said = "Missions keep their work in that folder. Choose another."

    for folder in (missions, missions / "Mission 5", missions / "Mission 5" / "1 Report", near / ".." / "Missions"):
        answer = client.post("/workspaces", json={"name": "Missions", "folder": str(folder)})
        assert (answer.status_code, answer.json()["detail"]) == (422, said), folder
        looked = client.post("/folders/look", json={"path": str(folder)})
        assert (looked.status_code, looked.json()["detail"]) == (422, said), folder
    assert listed(client) == []

    made = client.post("/workspaces", json={"name": "Old", "folder": str(near)})
    assert made.status_code == 200, "a Workspace beside it"
    moved = client.patch(f"/workspaces/{made.json()['workspace']['id']}", json={"folder": str(missions)})
    assert (moved.status_code, moved.json()["detail"]) == (422, said)


def test_a_workspace_cannot_be_moved_to_a_folder_that_holds_the_data_folder(client, root, tmp_path):
    cakes = tmp_path / "cakes"
    cakes.mkdir()
    made = client.post("/workspaces", json={"name": "Cakes", "folder": str(cakes)}).json()["workspace"]

    answer = client.patch(f"/workspaces/{made['id']}", json={"folder": str(root.parent)})

    assert (answer.status_code, answer.json()["detail"]) == (422, HOLDS_OWN)
    assert [workspace["folder"] for workspace in listed(client)] == [str(cakes.resolve())]


def test_a_workspace_that_already_holds_the_data_folder_is_kept_and_listed(client, root):
    """Made before step 2: kept and listed, and it can still be renamed or given another folder. Main refuses every
    conversation in it (apps/desktop/electron/work-folders.ts)."""
    store = BrainStore(root / "joybot")
    kept = store.create_workspace("Everything", folder=str(root.parent))
    store.close()

    assert [(workspace["name"], workspace["folder"]) for workspace in listed(client)] == [("Everything", str(root.parent))]
    assert client.patch(f"/workspaces/{kept.id}", json={"name": "Old things"}).status_code == 200
    inside = root.parent / "work"
    inside.mkdir()
    assert client.patch(f"/workspaces/{kept.id}", json={"folder": str(inside)}).json()["workspace"]["folder"] == str(inside.resolve())


def test_a_whole_drive_keeps_its_own_words(client, tmp_path):
    # The drive the scratch folder is on: "/" here, "C:\\" on Windows, where "/" is no whole path.
    answer = client.post("/workspaces", json={"name": "Drive", "folder": tmp_path.anchor})

    assert (answer.status_code, answer.json()["detail"]) == (422, "A whole drive cannot be a Workspace. Choose a folder on it.")


def test_one_folder_belongs_to_one_workspace(client, tmp_path):
    cakes = tmp_path / "cakes"
    cakes.mkdir()
    client.post("/workspaces", json={"name": "Cakes", "folder": str(cakes)})

    again = client.post("/workspaces", json={"name": "More cakes", "folder": str(cakes)})

    assert (again.status_code, again.json()["detail"]) == (422, 'That folder already belongs to the Workspace "Cakes".')


def test_a_colour_that_is_not_one_of_the_tiles_is_refused(client):
    answer = client.post("/workspaces", json={"name": "Cakes", "tint": "purple"})

    assert (answer.status_code, answer.json()["detail"]) == (422, "Pick one of the colours.")


def test_looking_at_a_folder_counts_its_files_and_changes_nothing(client, tmp_path):
    cakes = tmp_path / "cakes"
    (cakes / "site").mkdir(parents=True)
    (cakes / "prices.txt").write_text("x", encoding="utf-8")
    (cakes / "site" / "index.html").write_text("x", encoding="utf-8")

    looked = client.post("/folders/look", json={"path": str(cakes)}).json()

    assert looked == {"path": str(cakes.resolve()), "files": 2, "more": False}
    assert sorted(p.name for p in cakes.rglob("*")) == ["index.html", "prices.txt", "site"]


def test_looking_at_a_folder_that_is_not_there_is_refused(client, tmp_path):
    answer = client.post("/folders/look", json={"path": str(tmp_path / "nowhere")})

    assert (answer.status_code, answer.json()["detail"]) == (422, "That folder does not exist.")


def test_an_empty_folder_is_made_for_a_new_workspace_in_the_owners_own_folder(client, tmp_path, monkeypatch):
    monkeypatch.setattr(api.Path, "home", classmethod(lambda cls: tmp_path))

    made = client.post("/folders/new", json={"name": "Kigali  Cakes: 2026/27"}).json()

    assert made == {"path": str((tmp_path / "Joyfillia" / "Kigali Cakes 202627").resolve()), "files": 0, "more": False}
    assert (tmp_path / "Joyfillia" / "Kigali Cakes 202627").is_dir()
    # Asking again for the same name is no error while the folder is still empty.
    assert client.post("/folders/new", json={"name": "Kigali  Cakes: 2026/27"}).status_code == 200


def test_an_empty_folder_is_not_made_over_one_that_has_something_in_it(client, tmp_path, monkeypatch):
    monkeypatch.setattr(api.Path, "home", classmethod(lambda cls: tmp_path))
    taken = tmp_path / "Joyfillia" / "Cakes"
    taken.mkdir(parents=True)
    (taken / "notes.txt").write_text("mine", encoding="utf-8")

    answer = client.post("/folders/new", json={"name": "Cakes"})

    assert answer.status_code == 422
    assert "Choose a folder yourself" in answer.json()["detail"]
    assert (taken / "notes.txt").read_text(encoding="utf-8") == "mine"


def test_an_empty_folder_needs_a_name(client, tmp_path, monkeypatch):
    monkeypatch.setattr(api.Path, "home", classmethod(lambda cls: tmp_path))

    answer = client.post("/folders/new", json={"name": " /// "})

    assert (answer.status_code, answer.json()["detail"]) == (422, "Give the Workspace a name first.")
    assert not (tmp_path / "Joyfillia").exists()


# ── the order of a Workspace's Sessions, and its files ─────────────────────────


def test_the_owner_gives_a_workspaces_sessions_an_order_and_takes_it_back(client, bakery):
    assert listed(client)[0]["session_order"] == []

    changed = client.patch(f"/workspaces/{bakery.id}", json={"session_order": ["s2", "s1"]}).json()["workspace"]

    assert changed["session_order"] == ["s2", "s1"]
    assert listed(client)[0]["session_order"] == ["s2", "s1"]
    assert client.patch(f"/workspaces/{bakery.id}", json={"session_order": []}).json()["workspace"]["session_order"] == []


def test_an_order_that_is_not_a_list_of_sessions_or_is_for_no_workspace_is_refused(client, bakery):
    assert client.patch(f"/workspaces/{bakery.id}", json={"session_order": "s1"}).status_code == 422
    assert client.patch(f"/workspaces/{bakery.id}", json={"session_order": ["s1", 7]}).status_code == 422
    assert client.patch("/workspaces/999", json={"session_order": ["s1"]}).status_code == 404


def test_the_files_of_a_workspace_are_listed_read_and_written_inside_its_folder_only(client, tmp_path):
    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()
    (cakes / "notes.md").write_text("Prices", encoding="utf-8")
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]

    assert [found["path"] for found in client.post("/folders/files", json={"workspace_id": made["id"]}).json()["files"]] == ["notes.md"]
    assert client.post("/folders/file/read", json={"workspace_id": made["id"], "path": "notes.md"}).json()["text"] == "Prices"
    written = client.post("/folders/file/write", json={"workspace_id": made["id"], "path": "site/a.html", "text": "<p>x</p>", "new": True})
    assert written.json()["path"] == "site/a.html" and (cakes / "site" / "a.html").read_text(encoding="utf-8") == "<p>x</p>"
    outside = client.post("/folders/file/write", json={"workspace_id": made["id"], "path": "../stolen.txt", "text": "x"})
    assert outside.status_code == 422 and not (tmp_path / "stolen.txt").exists()
    assert client.post("/folders/file/read", json={"workspace_id": made["id"], "path": "gone.md"}).status_code == 404


def test_a_workspace_without_a_folder_has_no_files_to_show(client, bakery):
    assert client.post("/folders/files", json={"workspace_id": bakery.id}).status_code == 422
    assert client.post("/folders/files", json={"workspace_id": 999}).status_code == 404


def test_a_model_key_is_checked_with_its_provider_and_never_echoed(client, monkeypatch):
    keycheck = api._part("keycheck")
    seen = []
    monkeypatch.setattr(keycheck, "_status", lambda url, key, timeout_s: (seen.append(key), 401)[1])

    answer = client.post("/keys/check", json={"provider": "openrouter", "key": "sk-or-v1-wrong"})

    assert answer.json() == {"result": "refused"}
    assert seen == ["sk-or-v1-wrong"] and "sk-or-v1-wrong" not in answer.text
    assert client.post("/keys/check", json={"provider": "someone-else", "key": "x"}).status_code == 422


def test_the_owners_change_keeps_the_earlier_version_and_a_file_is_starred(client, tmp_path):
    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()
    (cakes / "notes.md").write_text("June", encoding="utf-8")
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    ask = {"workspace_id": made["id"], "path": "notes.md"}

    assert client.post("/folders/file/versions", json=ask).json() == {"versions": []}
    client.post("/folders/file/write", json={**ask, "text": "July"})
    [kept] = client.post("/folders/file/versions", json=ask).json()["versions"]
    assert client.post("/folders/file/version", json={**ask, "version": kept["id"]}).json()["text"] == "June"
    assert client.post("/folders/file/version", json={**ask, "version": "../x"}).status_code == 422

    assert client.post("/folders/files", json={"workspace_id": made["id"]}).json()["starred"] == []
    assert client.post("/folders/file/star", json={**ask, "starred": True}).json() == {"starred": ["notes.md"]}
    assert client.post("/folders/files", json={"workspace_id": made["id"]}).json()["starred"] == ["notes.md"]
    assert client.post("/folders/file/star", json={**ask, "starred": False}).json() == {"starred": []}
    assert client.post("/folders/file/star", json={"workspace_id": made["id"], "path": "../x", "starred": True}).status_code == 422


# ── the history of a Workspace's folder ──────────────────────────────────────


@pytest.fixture
def own_git_settings(tmp_path, monkeypatch):
    """git's settings for the whole computer, in a temporary file, so the real ones are never touched."""
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    return settings


def test_a_workspaces_folder_gets_a_history_and_is_saved_undone_and_brought_back(client, tmp_path, own_git_settings):
    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()
    (cakes / "notes.md").write_text("June", encoding="utf-8")
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}

    assert client.post("/folders/history/changes", json=ask).json() == {"history": False, "changes": []}
    assert client.post("/folders/history/start", json=ask).json() == {"made": True}
    assert client.post("/folders/history/start", json=ask).json() == {"made": False}

    (cakes / "notes.md").write_text("July", encoding="utf-8")
    assert client.post("/folders/history/changes", json=ask).json()["changes"] == [{"path": "notes.md", "kind": "changed"}]
    saved = client.post("/folders/history/save", json={**ask, "line": "July prices"}).json()["save"]
    assert saved["line"] == "July prices" and saved["shared"] is False
    assert client.post("/folders/history/save", json={**ask, "line": "Again"}).status_code == 422
    listed = client.post("/folders/history/saves", json={**ask, "most": 1}).json()
    assert [one["line"] for one in listed["saves"]] == ["July prices"] and listed["online"] is False

    (cakes / "notes.md").write_text("August", encoding="utf-8")
    kept = client.post("/folders/history/undo-all", json=ask).json()["kept"]
    assert (cakes / "notes.md").read_text(encoding="utf-8") == "July"
    assert client.post("/folders/history/bring-back", json={**ask, "kept": kept}).json() == {"brought_back": kept}
    assert (cakes / "notes.md").read_text(encoding="utf-8") == "August"


def test_the_history_doors_refuse_what_is_not_a_workspaces_folder_or_not_ours(client, bakery, tmp_path, own_git_settings):
    for door in ["start", "changes", "save", "undo-all", "bring-back", "saves"]:
        assert client.post(f"/folders/history/{door}", json={"workspace_id": 999}).status_code == 404
        assert client.post(f"/folders/history/{door}", json={"workspace_id": bakery.id}).status_code == 422

    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    client.post("/folders/history/start", json={"workspace_id": made["id"]})
    for wrong in ["--output=x", "HEAD", "0" * 40]:
        assert client.post("/folders/history/bring-back", json={"workspace_id": made["id"], "kept": wrong}).status_code == 404
    assert client.post("/folders/history/saves", json={"workspace_id": made["id"], "most": "all"}).status_code == 422


def test_an_older_save_and_what_undo_all_took_away_come_back_through_their_doors(client, tmp_path, own_git_settings):
    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()
    (cakes / "notes.md").write_text("June", encoding="utf-8")
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}

    def post(door: str, **more):
        return client.post(f"/folders/history/{door}", json={**ask, **more})

    assert post("undone").json() == {"seen": None, "undone": []}
    post("start")
    (cakes / "notes.md").write_text("July", encoding="utf-8")
    post("save", line="July")
    newest, oldest = [one["id"] for one in post("saves").json()["saves"]]

    look = post("look-back", save=oldest).json()
    assert look == {"files": 1, "own": [], "seen": newest}
    assert post("back-to", save=oldest).status_code == 422  # nobody was asked
    assert post("back-to", save=oldest, seen=newest).json() == {"back_to": oldest}
    assert (cakes / "notes.md").read_text(encoding="utf-8") == "June"
    assert post("look-back", save=oldest).json()["detail"].startswith("Save or undo what changed first")

    kept = post("undo-all").json()["kept"]
    listed = post("undone").json()
    assert [(one["kept"], one["files"], one["again"]) for one in listed["undone"]] == [(kept, 1, 0)] and listed["seen"] == newest
    assert post("bring-back", kept=kept, seen=oldest).status_code == 422
    assert post("bring-back", kept=kept, seen=listed["seen"]).json() == {"brought_back": kept}
    again = post("undo-all").json()["kept"]
    assert post("let-go", kept=again).status_code == 422
    assert post("let-go", kept=again, yes="true").status_code == 422
    assert post("let-go", kept=again, yes=True).json() == {"let_go": again}
    assert post("undone").json()["undone"] == []
    assert (cakes / "notes.md").read_text(encoding="utf-8") == "July"


def test_the_doors_that_go_back_refuse_what_is_not_this_folders_and_wait_for_each_other(client, bakery, tmp_path, own_git_settings):
    for door in ["look-back", "back-to", "undone", "let-go"]:
        assert client.post(f"/folders/history/{door}", json={"workspace_id": 999}).status_code == 404
        assert client.post(f"/folders/history/{door}", json={"workspace_id": bakery.id}).status_code == 422

    cakes = tmp_path / "Kigali Cakes"
    cakes.mkdir()
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(cakes)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}
    client.post("/folders/history/start", json=ask)
    for wrong in ["--output=x", "HEAD", "0" * 40, None, 7]:
        assert client.post("/folders/history/look-back", json={**ask, "save": wrong}).status_code == 404
        assert client.post("/folders/history/back-to", json={**ask, "save": wrong, "seen": wrong}).status_code == 404
        assert client.post("/folders/history/let-go", json={**ask, "kept": wrong, "yes": True}).status_code == 404

    with part("history_copies").one_at_a_time(str(cakes)):  # another window's press, or a merge, goes on
        for door in ["back-to", "bring-back", "let-go"]:
            answer = client.post(f"/folders/history/{door}", json={**ask, "save": "0" * 40, "kept": "0" * 40, "yes": True})
            assert answer.status_code == 422 and "already changing this folder" in answer.json()["detail"]


# ── AI accounts: the Owner's own plans ───────────────────────────────────────

KEY_MODEL = {"provider": "openrouter", "default": "z-ai/glm-5.3-flash"}


def thinking_on_a_key(root, agent):
    import hermes_yaml as yaml

    home = hired(root, agent)
    (home / "config.yaml").write_text(yaml.safe_dump({"model": dict(KEY_MODEL)}), encoding="utf-8")
    return home


def model_of(home):
    import hermes_yaml as yaml

    return yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8")).get("model")


@pytest.fixture
def programs(monkeypatch):
    """Which of the vendors' programs are on the computer and signed in, without starting any."""
    plan = api._part("plan")
    found = {
        "codex": plan.Program("codex", installed=True, version="0.170.0", signed_in=True),
        "claude": plan.Program("claude", installed=True, version="2.1.329", signed_in=True),
    }
    monkeypatch.setattr(plan, "looked", lambda name, folder, fresh=False: found[name])
    monkeypatch.setattr(plan, "default_model", lambda folder: "gpt-5.5")
    plan.cancel_sign_in()
    return found


def plans(client):
    return client.get("/plans", params={"today_from": TODAY_FROM}).json()


def test_the_page_shows_both_programs_and_that_every_agent_thinks_on_a_key(client, root, programs):
    thinking_on_a_key(root, "default")
    thinking_on_a_key(root, "frank")

    body = plans(client)

    assert body["codex"] == {
        "name": "codex", "installed": True, "version": "0.170.0", "signed_in": True, "off": False,
        "signing_in": "none", "lock": None, "agents": [], "runs_today": 0,
        "runs_by_agent": {}, "handoffs_today": 0,
    }
    assert body["claude"] == {
        "name": "claude", "installed": True, "version": "2.1.329", "signed_in": True, "off": False, "handoffs_today": 0,
    }
    assert body["agents"] == {
        "default": {"on": "key", "model": "z-ai/glm-5.3-flash", "provider": "openrouter"},
        "frank": {"on": "key", "model": "z-ai/glm-5.3-flash", "provider": "openrouter"},
    }
    assert body["new_agents"] == "key"


def test_an_agent_is_put_on_the_plan_and_goes_back_to_the_model_it_had(client, root, programs, monkeypatch):
    monkeypatch.setattr(api._part("plan"), "plan_starter_or_none", lambda folder: None)
    thinking_on_a_key(root, "default")
    home = thinking_on_a_key(root, "frank")

    put = client.put("/agents/frank/thinks", json={"on": "plan"})

    assert put.json() == {"agent": "frank", "on": "plan", "model": "gpt-5.5", "provider": "openai"}
    assert model_of(home) == {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server"}
    assert plans(client)["codex"]["agents"] == ["frank"]

    back = client.put("/agents/frank/thinks", json={"on": "key"})

    assert back.json() == {"agent": "frank", "on": "key", "model": "z-ai/glm-5.3-flash", "provider": "openrouter"}
    assert model_of(home) == KEY_MODEL


def test_putting_an_agent_on_the_plan_twice_keeps_its_way_back(client, root, programs):
    home = thinking_on_a_key(root, "frank")

    client.put("/agents/frank/thinks", json={"on": "plan"})
    client.put("/agents/frank/thinks", json={"on": "plan"})
    client.put("/agents/frank/thinks", json={"on": "key"})

    assert model_of(home) == KEY_MODEL


def test_no_agent_is_put_on_a_plan_that_is_not_signed_in_or_not_there_or_switched_off(client, root, programs):
    plan = api._part("plan")
    home = thinking_on_a_key(root, "frank")

    programs["codex"] = plan.Program("codex", installed=True, version="0.170.0", signed_in=False)
    refused = client.put("/agents/frank/thinks", json={"on": "plan"})
    assert (refused.status_code, refused.json()["detail"]) == (409, "Sign in to ChatGPT first.")

    programs["codex"] = plan.Program("codex", installed=False)
    assert client.put("/agents/frank/thinks", json={"on": "plan"}).json()["detail"] == "Codex is not on this computer."

    programs["codex"] = plan.Program("codex", installed=True, version="0.170.0", signed_in=True)
    client.put("/plans/codex/off", json={"off": True})
    assert client.put("/agents/frank/thinks", json={"on": "plan"}).json()["detail"] == "The ChatGPT plan is switched off for this Company."
    assert model_of(home) == KEY_MODEL


def test_how_an_agent_thinks_is_refused_for_nobody_and_for_a_word_that_is_neither(client, root, programs):
    thinking_on_a_key(root, "frank")

    assert client.put("/agents/nobody/thinks", json={"on": "plan"}).status_code == 404
    assert client.put("/agents/frank/thinks", json={"on": "both"}).status_code == 422


def test_switching_the_plan_off_puts_every_agent_back_on_its_key(client, root, programs):
    thinking_on_a_key(root, "default")
    frank, shema = thinking_on_a_key(root, "frank"), thinking_on_a_key(root, "shema")
    client.put("/agents/frank/thinks", json={"on": "plan"})
    client.put("/agents/shema/thinks", json={"on": "plan"})
    client.put("/plans/new-agents", json={"on": "plan"})

    switched = client.put("/plans/codex/off", json={"off": True}).json()

    assert switched == {"program": "codex", "off": True, "moved": ["frank", "shema"]}
    assert model_of(frank) == KEY_MODEL and model_of(shema) == KEY_MODEL
    body = plans(client)
    assert (body["codex"]["off"], body["codex"]["agents"], body["new_agents"]) == (True, [], "key")

    assert client.put("/plans/codex/off", json={"off": False}).json()["moved"] == []
    assert plans(client)["codex"]["off"] is False


def test_an_agent_that_never_had_a_key_model_goes_back_to_the_first_agents(client, root, programs):
    import hermes_yaml as yaml

    thinking_on_a_key(root, "default")
    home = hired(root, "teta")
    (home / "config.yaml").write_text(
        yaml.safe_dump({"model": {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server"}}),
        encoding="utf-8",
    )

    client.put("/agents/teta/thinks", json={"on": "key"})

    assert model_of(home) == KEY_MODEL


def test_an_agent_with_no_key_model_anywhere_stays_on_the_plan_and_the_screen_is_told(client, root, programs):
    import hermes_yaml as yaml

    home = hired(root, "teta")
    on_plan = {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server"}
    (home / "config.yaml").write_text(yaml.safe_dump({"model": on_plan}), encoding="utf-8")

    refused = client.put("/agents/teta/thinks", json={"on": "key"})

    assert (refused.status_code, refused.json()["detail"]) == (409, "teta has no model on a key to go back to. Add a key first.")
    assert model_of(home) == on_plan


def test_switching_claude_code_off_moves_nobody(client, root, programs):
    thinking_on_a_key(root, "frank")
    client.put("/agents/frank/thinks", json={"on": "plan"})

    assert client.put("/plans/claude/off", json={"off": True}).json() == {"program": "claude", "off": True, "moved": []}
    body = plans(client)
    assert (body["claude"]["off"], body["codex"]["agents"]) == (True, ["frank"])


def test_a_program_that_does_not_exist_cannot_be_switched(client, programs):
    assert client.put("/plans/cursor/off", json={"off": True}).status_code == 404
    assert client.put("/plans/codex/off", json={"off": "yes"}).status_code == 422


def test_a_new_agent_starts_on_the_plan_only_while_the_plan_can_be_used(client, root, programs):
    plan = api._part("plan")

    assert client.put("/plans/new-agents", json={"on": "plan"}).json() == {"new_agents": "plan"}
    assert plans(client)["new_agents"] == "plan"
    assert client.put("/plans/new-agents", json={"on": "key"}).json() == {"new_agents": "key"}

    programs["codex"] = plan.Program("codex", installed=True, version="0.170.0", signed_in=False)
    assert client.put("/plans/new-agents", json={"on": "plan"}).status_code == 409
    assert plans(client)["new_agents"] == "key"


def test_signing_in_starts_the_programs_own_sign_in_and_the_page_says_it_waits(client, root, programs, monkeypatch):
    plan = api._part("plan")
    started = []
    monkeypatch.setattr(plan, "start_sign_in", lambda folder: started.append(folder) or True)
    monkeypatch.setattr(plan, "sign_in_state", lambda: "waiting" if started else "none")

    assert client.post("/plans/codex/sign-in").json() == {"signing_in": "waiting"}
    assert started == [root / "joybot"]
    assert plans(client)["codex"]["signing_in"] == "waiting"


def test_signing_in_without_the_program_is_refused(client, programs, monkeypatch):
    monkeypatch.setattr(api._part("plan"), "start_sign_in", lambda folder: False)

    refused = client.post("/plans/codex/sign-in")

    assert (refused.status_code, refused.json()["detail"]) == (409, "Codex is not on this computer.")


def test_taking_joyfillia_out_moves_the_agents_back_and_removes_its_folder(client, root, programs, monkeypatch):
    plan = api._part("plan")
    monkeypatch.setattr(plan.shutil, "which", lambda name: None)
    thinking_on_a_key(root, "default")
    frank = thinking_on_a_key(root, "frank")
    folder = plan.write_settings(root / "joybot")
    client.put("/agents/frank/thinks", json={"on": "plan"})

    assert client.post("/plans/codex/take-out").json() == {"moved": ["frank"]}

    assert model_of(frank) == KEY_MODEL
    assert not folder.exists()


# ── AI accounts: the keys ────────────────────────────────────────────────────


@pytest.fixture
def kept_keys(monkeypatch):
    """The Company's keys, by the name the engine reads each from, and what each provider says."""
    keycheck = api._part("keycheck")
    keys: dict[str, str] = {}
    says = {"https://openrouter.ai/api/v1/key": 200, "https://api.anthropic.com/v1/models": 401}
    asked: list[str] = []
    monkeypatch.setattr(api, "_kept_key", lambda names: next((keys[name] for name in names if name in keys), None))
    monkeypatch.setattr(keycheck, "_status", lambda url, key, timeout_s: (asked.append(url), says[url])[1])
    monkeypatch.setattr(keycheck, "_asked", {})
    return keys, asked


def keys_of(client, **more):
    return client.get("/keys", params={"today_from": TODAY_FROM, **more}).json()


def test_a_company_with_no_key_has_no_provider_on_the_page_and_none_is_asked(client, root, kept_keys):
    _, asked = kept_keys

    body = keys_of(client)

    assert body["providers"] == []
    assert [known["id"] for known in body["known"]] == ["openrouter", "anthropic", "openai-api", "gemini"]
    assert body["known"][0] == {"id": "openrouter", "name": "OpenRouter", "key_name": "OPENROUTER_API_KEY"}
    assert asked == []


def test_each_key_says_whether_it_answers_who_thinks_on_it_and_what_it_cost_today(client, root, kept_keys, programs):
    keys, _ = kept_keys
    keys.update(OPENROUTER_API_KEY="sk-or-v1-good", ANTHROPIC_API_KEY="sk-ant-old")
    thinking_on_a_key(root, "default")
    thinking_on_a_key(root, "frank")
    thinking_on_a_key(root, "shema")
    client.put("/agents/shema/thinks", json={"on": "plan"})
    store = BrainStore(root / "joybot")
    books = api._part("books").Books(store)
    books.record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="openrouter", tokens={}, cost_usd=0.4, billing="priced")
    books.record_spend(call_id="c2", agent="frank", kind="turn", model="m", provider="openrouter", tokens={}, cost_usd=0.02, billing="priced")
    store.close()

    body = keys_of(client)

    assert body["providers"] == [
        {"id": "openrouter", "name": "OpenRouter", "state": "ok", "agents": ["default", "frank"], "spent_today": pytest.approx(0.42)},
        {"id": "anthropic", "name": "Anthropic", "state": "refused", "agents": [], "spent_today": 0},
    ]
    assert "sk-or-v1-good" not in client.get("/keys", params={"today_from": TODAY_FROM}).text


def test_a_kept_key_is_asked_about_again_only_when_the_owner_says_check(client, root, kept_keys):
    keys, asked = kept_keys
    keys.update(OPENROUTER_API_KEY="sk-or-v1-good")

    keys_of(client)
    keys_of(client)
    assert len(asked) == 1

    keys_of(client, fresh="true")
    assert len(asked) == 2


def test_a_typed_key_of_any_known_provider_is_checked_before_it_is_kept(client, kept_keys):
    assert client.post("/keys/check", json={"provider": "anthropic", "key": "sk-ant-typed"}).json() == {"result": "refused"}
    assert client.post("/keys/check", json={"provider": "openrouter", "key": "sk-or-typed"}).json() == {"result": "ok"}


# ── the model picker's prices ────────────────────────────────────────────────


def test_each_model_has_its_list_price_or_none_and_never_zero_for_unknown(client, monkeypatch):
    from decimal import Decimal
    from types import SimpleNamespace

    known = {
        "a/cheap": SimpleNamespace(input_cost_per_million=Decimal("0.25"), output_cost_per_million=Decimal("1.5"), source="provider_models_api"),
        "a/half": SimpleNamespace(input_cost_per_million=Decimal(1), output_cost_per_million=None, source="provider_models_api"),
        "a/included": SimpleNamespace(input_cost_per_million=Decimal(0), output_cost_per_million=Decimal(0), source="subscription_included"),
    }

    def entry(model, provider=None):
        assert provider == "openrouter"
        if model == "a/broken":
            raise RuntimeError("no price list")
        return known.get(model)

    import agent.usage_pricing as pricing

    monkeypatch.setattr(pricing, "get_pricing_entry", entry)

    asked = {"provider": "openrouter", "models": ["a/cheap", "a/half", "a/included", "a/unknown", "a/broken"]}
    body = client.post("/models/prices", json=asked).json()

    assert body == {"prices": {"a/cheap": {"in": 0.25, "out": 1.5}, "a/half": None, "a/included": None, "a/unknown": None, "a/broken": None}}


def test_prices_are_asked_for_a_provider_and_a_list(client):
    assert client.post("/models/prices", json={"provider": "openrouter", "models": "a/cheap"}).status_code == 422
    assert client.post("/models/prices", json={"models": ["a/cheap"]}).status_code == 422


def test_a_new_agent_that_was_given_the_first_agents_plan_can_still_be_put_on_a_key(client, root, programs):
    """The engine gives a new Agent the first Agent's model. With the first Agent on the plan, the
    new one arrives on the plan too, and has no key model of its own to go back to."""
    import hermes_yaml as yaml

    first = thinking_on_a_key(root, "default")
    client.put("/agents/default/thinks", json={"on": "plan"})
    new = hired(root, "ganza")
    (new / "config.yaml").write_text(yaml.safe_dump({"model": model_of(first)}), encoding="utf-8")

    client.put("/agents/ganza/thinks", json={"on": "key"})

    assert model_of(new) == KEY_MODEL
    assert plans(client)["codex"]["agents"] == ["default"]


def test_the_limit_of_runs_on_the_plan_is_kept_beside_the_budgets_and_shown_with_what_was_used(client, root):
    body = client.get("/spend", params={"today_from": TODAY_FROM}).json()
    assert body["plan_runs"] == {"limit": 100, "used": 0}

    saved = client.put("/budgets", json={"plan_runs_per_day": 40}).json()
    assert saved["plan_runs_per_day"] == 40
    store = BrainStore(root / "joybot")
    api._part("books").Books(store).record_spend(
        call_id="s1:t1:plan", agent="frank", kind="turn", model="gpt-5.5", provider="openai", tokens={}, cost_usd=None, billing="on_plan",
    )
    store.close()

    assert client.get("/spend", params={"today_from": TODAY_FROM}).json()["plan_runs"] == {"limit": 40, "used": 1}
    assert client.put("/budgets", json={"plan_runs_per_day": ""}).json()["plan_runs_per_day"] is None


def test_a_limit_of_runs_that_is_nonsense_changes_nothing(client):
    refused = client.put("/budgets", json={"plan_runs_per_day": 2.5, "company_per_day": 9})

    assert refused.status_code == 422 and "whole number from 1 to 10,000" in refused.json()["detail"]
    assert client.get("/spend", params={"today_from": TODAY_FROM}).json()["budgets"]["company_per_day"] == 2.0


def test_read_only_for_an_agent_on_the_plan_is_its_programs_own_lock(client, root, programs, monkeypatch):
    plan = api._part("plan")
    monkeypatch.setattr(plan, "reads_only_starter", lambda folder: str(folder / "plans" / "reads-only.cmd"))
    monkeypatch.setattr(plan, "plan_starter_or_none", lambda folder: str(folder / "plans" / "plan.cmd"))
    monkeypatch.setattr(plan, "write_settings", lambda folder: folder)
    home = thinking_on_a_key(root, "frank")
    client.put("/agents/frank/thinks", json={"on": "plan"})
    starter = str(root / "joybot" / "plans" / "reads-only.cmd")

    client.put("/agents/frank/reads-only", json={"reads_only": True})
    assert model_of(home)["codex_bin"] == starter
    assert client.get("/agents/frank/reads-only").json()["reads_only"] is True

    client.put("/agents/frank/reads-only", json={"reads_only": False})
    assert model_of(home)["codex_bin"] == str(root / "joybot" / "plans" / "plan.cmd")


def test_an_agent_set_to_read_only_keeps_that_when_it_is_put_on_the_plan(client, root, programs, monkeypatch):
    plan = api._part("plan")
    monkeypatch.setattr(plan, "reads_only_starter", lambda folder: "C:/joy/reads-only.cmd")
    monkeypatch.setattr(plan, "write_settings", lambda folder: folder)
    home = thinking_on_a_key(root, "frank")
    client.put("/agents/frank/reads-only", json={"reads_only": True})
    assert model_of(home) == KEY_MODEL

    client.put("/agents/frank/thinks", json={"on": "plan"})

    assert model_of(home)["codex_bin"] == "C:/joy/reads-only.cmd"


def test_the_runs_of_one_conversation_are_given_with_their_times(client, root):
    store = BrainStore(root / "joybot")
    books = api._part("books").Books(store)
    for call, session, billing, provider in [
        ("s1:t1:plan", "s1", "on_plan", "openai"), ("s1:t2:plan", "s1", "on_plan", "openai"),
        ("s2:t1:plan", "s2", "on_plan", "openai"), ("r9", "s1", "priced", "openrouter"),
    ]:
        books.record_spend(
            call_id=call, agent="frank", kind="turn", model="m", provider=provider, tokens={},
            cost_usd=0.01 if billing == "priced" else None, billing=billing, session_id=session,
        )
    store.close()

    runs = client.get("/plans/runs", params={"session_id": "s1"}).json()["runs"]

    assert len(runs) == 2 and all(run.endswith("Z") for run in runs)
    assert client.get("/plans/runs", params={"session_id": "nobody"}).json() == {"runs": []}
    assert client.get("/plans/runs").status_code == 422
