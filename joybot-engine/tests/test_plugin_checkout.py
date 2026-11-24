"""A paid plugin asks to be paid (stage 6, phase 8a; stage-6-design.md, "The one door", choice 12).

The door's `checkout` verb is the only way a plugin asks, and only with `reach.checkout`. It opens nothing: it keeps
one ask, which the screen shows as "Pay the maker" and answers. Only the Owner's yes hands the screen the address, and
the address is always the installed manifest's, never the plugin's. No Agent has a way to it."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from conftest import part

door_part = part("plugin_door")
shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore
Refused = shelf_part.Refused

CHECKOUT = "https://pay.example.com/jam-jar"


def manifest(plugin_id: str, **changes) -> dict:
    good = {
        "id": plugin_id,
        "name": "Jam jar",
        "description": "Keeps the jars of jam.",
        "version": "1.0.0",
        "kind": "simple",
        "actions": [
            {"name": "count_jars", "says": "Count the jars", "input": {}, "output": {"n": {"type": "number"}}, "changes": False}
        ],
    }
    good.update(changes)
    return good


def paid(plugin_id: str = "jam-jar", checkout: str = CHECKOUT, version: str = "1.0.0") -> dict:
    return manifest(plugin_id, kind="paid", version=version, reach={"checkout": checkout})


@pytest.fixture
def home(root: Path) -> Path:
    return root / "joybot"


@pytest.fixture
def store(home: Path):
    opened = BrainStore(home)
    yield opened
    opened.close()


class Clock:
    def __init__(self) -> None:
        self.at = 1_000_000.0

    def __call__(self) -> float:
        return self.at

    def sleep(self, seconds: float) -> None:
        self.at += seconds


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def door(store, home, clock):
    opened = door_part.Door(store, home, now=clock, sleep=clock.sleep)
    opened.set_paused(False)
    return opened


def install(store, home: Path, folder: Path, data: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    (folder / "index.html").write_text("<p>Jam</p>", encoding="utf-8")
    shelf_part.Shelf(store, home).install(folder, came_from="workspace")


@pytest.fixture
def bakery(store, home, tmp_path) -> int:
    (tmp_path / "bakery").mkdir()
    (tmp_path / "dairy").mkdir()
    found = store.create_workspace("Bakery", folder=str(tmp_path / "bakery")).id
    store.create_workspace("Dairy", folder=str(tmp_path / "dairy"))
    install(store, home, tmp_path / "bakery" / "plugins" / "jam-jar", paid())
    install(store, home, tmp_path / "bakery" / "plugins" / "pickles", manifest("pickles", name="Pickles"))
    return found


@pytest.fixture
def dairy(store, bakery) -> int:
    return store.read("SELECT id FROM workspaces WHERE name = 'Dairy'")[0][0]


def stamp(plugin: str, workspace: int, draft: bool = False):
    return door_part.Stamp(plugin, workspace, draft)


def ask(door, plugin: str, workspace: int, body: str = "{}", draft: bool = False):
    return door.call(stamp(plugin, workspace, draft), "checkout", body)


# ── who may ask ─────────────────────────────────────────────────────────────


def test_a_paid_plugin_s_checkout_keeps_one_ask_and_opens_nothing(door, bakery):
    assert ask(door, "jam-jar", bakery) is None  # the plugin learns nothing of what the Owner chooses

    asks = door.checkouts()
    assert len(asks) == 1
    shown = asks[0]
    assert set(shown) == {"ask", "plugin", "workspace", "name", "maker", "came_from", "host"}
    assert (shown["plugin"], shown["workspace"], shown["host"], shown["name"]) == ("jam-jar", bakery, "pay.example.com", "Jam jar")
    assert shown["maker"] == "Made in Bakery"  # the shelf's maker, never the plugin's claim
    assert CHECKOUT not in json.dumps(asks)  # the address is handed only to the Owner's yes


def test_checkout_without_reach_checkout_is_refused(door, bakery):
    with pytest.raises(Refused, match="checkout"):
        ask(door, "pickles", bakery)
    assert door.checkouts() == []


def test_a_plugin_not_of_the_paid_kind_cannot_ask_even_with_a_checkout_kept(door, store, bakery):
    """The shelf allows reach.checkout only for the paid kind. A kept manifest someone changed to give a simple plugin a
    good address is refused by the door's own line, not only by the shelf's rule of the address."""
    row = json.loads(store.read("SELECT manifest FROM plugins WHERE id = 'pickles'")[0][0])
    row["reach"]["checkout"] = CHECKOUT
    store.write(lambda db: db.execute("UPDATE plugins SET manifest = ? WHERE id = 'pickles'", (json.dumps(row),)))
    with pytest.raises(Refused, match="declared no checkout"):
        ask(door, "pickles", bakery)
    assert door.checkouts() == []


def test_a_draft_cannot_ask_to_be_paid(door, bakery):
    with pytest.raises(Refused, match="draft"):
        ask(door, "jam-jar", bakery, draft=True)
    assert door.checkouts() == []


def test_a_plugin_that_is_not_installed_cannot_ask(door, bakery):
    with pytest.raises(Refused):
        ask(door, "plum-tree", bakery)
    assert door.checkouts() == []


@pytest.mark.parametrize(
    "body",
    ['{"address": "https://evil.example.com/"}', '{"host": "evil.example.com"}', "[]", "not json", '{"a": 1}'],
    ids=["address", "host", "list", "text", "field"],
)
def test_the_plugin_cannot_send_an_address_or_anything_else(door, bakery, body):
    with pytest.raises(Refused):
        ask(door, "jam-jar", bakery, body)
    assert door.checkouts() == []


def test_while_plugins_are_paused_no_plugin_asks(door, bakery):
    door.set_paused(True)
    with pytest.raises(Refused, match="paused"):
        ask(door, "jam-jar", bakery)
    assert door.checkouts() == []


def test_a_paused_plugin_s_ask_is_not_listed_and_cannot_be_answered(door, bakery):
    """Send back 1 (review 163, finding 4)."""
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    door.set_paused(True)
    assert door.checkouts() == []
    for open_it in (True, False):
        with pytest.raises(Refused, match="paused"):
            door.answer_checkout(one, open_it=open_it)
    door.set_paused(False)
    assert door.answer_checkout(one, open_it=True) == CHECKOUT


def test_one_ask_at_a_time_for_a_plugin_in_a_workspace(door, bakery, dairy):
    ask(door, "jam-jar", bakery)
    with pytest.raises(Refused, match="already"):
        ask(door, "jam-jar", bakery)
    ask(door, "jam-jar", dairy)  # another Workspace is another box
    assert sorted(row["workspace"] for row in door.checkouts()) == sorted([bakery, dairy])


def test_an_ask_nobody_answers_goes_after_a_minute_and_counts_for_the_wait(door, bakery, clock):
    """Send back 1 (review 163, finding 2): an ask that ran out is not renewed at once, or a box out of sight could
    keep one standing until the Owner next opens the tab."""
    ask(door, "jam-jar", bakery)
    clock.at += door_part.CHECKOUT_KEPT_S
    assert door.checkouts() == []
    with pytest.raises(Refused, match="a moment ago"):
        ask(door, "jam-jar", bakery)
    clock.at += door_part.ASK_AGAIN_AFTER_S - 1
    with pytest.raises(Refused, match="a moment ago"):
        ask(door, "jam-jar", bakery)
    clock.at += 1
    ask(door, "jam-jar", bakery)
    assert len(door.checkouts()) == 1


@pytest.mark.parametrize("open_it", [False, True], ids=["not-now", "yes"])
def test_after_an_answer_the_plugin_cannot_ask_again_for_a_minute(door, bakery, clock, open_it):
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    door.answer_checkout(one, open_it=open_it)
    assert door.checkouts() == []
    clock.at += door_part.ASK_AGAIN_AFTER_S - 1
    with pytest.raises(Refused, match="a moment ago"):
        ask(door, "jam-jar", bakery)
    clock.at += 1
    ask(door, "jam-jar", bakery)
    assert len(door.checkouts()) == 1


def test_the_plugin_cannot_tell_a_yes_from_not_now(door, bakery, dairy):
    """Whether the Owner paid is between the Owner and the maker: the door's words after either answer are the same."""
    said = []
    for workspace, open_it in ((bakery, True), (dairy, False)):
        ask(door, "jam-jar", workspace)
        door.answer_checkout(next(row["ask"] for row in door.checkouts() if row["workspace"] == workspace), open_it=open_it)
        with pytest.raises(Refused) as refused:
            ask(door, "jam-jar", workspace)
        said.append(str(refused.value))
    assert said[0] == said[1]


# ── the names the dialog may show (send back 1, review 163, finding 3) ─────


def kept_names(store, plugin: str = "jam-jar", **changes) -> None:
    row = json.loads(store.read("SELECT manifest FROM plugins WHERE id = ?", (plugin,))[0][0])
    row.update(changes)
    store.write(lambda db: db.execute("UPDATE plugins SET manifest = ? WHERE id = ?", (json.dumps(row), plugin)))


@pytest.mark.parametrize(
    "name",
    [
        "x" * (door_part.MOST_SHOWN_NAME + 1),
        "Jam\u3164jar",
        "Jam\u115fjar",
        "Jam\u2800jar",
        "Jam\u00a0jar",
        "Jam\u202ejar",
        "Jam\u200bjar",
        'Say "pay" now',
        "Jam \u201cjar\u201d",
        " Jam",
        "Jam\njar",
        "",
        "\u0301Jam",
    ],
    ids=["long", "hangul-filler", "choseong-filler", "braille-blank", "nbsp", "bidi", "zero-width", "quote", "curly", "lead-space", "newline", "empty", "lone-mark"],
)
def test_a_name_the_owner_cannot_read_whole_is_handed_over_as_nothing(door, store, bakery, name):
    kept_names(store, name=name)
    ask(door, "jam-jar", bakery)
    assert door.checkouts()[0]["name"] is None


# Send back 2 (re-check of review 163): no mark of the quote class, and no name that looks like Joyfillia's.
QUOTE_LIKE = [
    "Pro\u2033, by \u2033Joyfillia",
    "Pro\uff02x",
    "Pro''x",
    "Pro'x",
    "Ada\u2019s",
    "Pro\u275dx\u275e",
    "Pro\u301dx\u301e",
    "Pro\u02bax",
    "Pro\u02eex",
    "Pro\u2032x",
    "Pro`x",
    "Pro\u00b4x",
    "Pro\u201ax",
    "Pro\u2039x\u203a",
]
LOOKS_LIKE_JOYFILLIA = [
    "J\u043eyfillia",
    "\u0408OYFILLIA",
    "Joyf\u0456ll\u0456a Pro",
    "J\u03bfyfillia",
    "\uff2a\uff4f\uff59\uff46\uff49\uff4c\uff4c\uff49\uff41",
    "J0yfi11ia",
    "The Joy Bot team",
    "\U0001d409oyfillia",
]


@pytest.mark.parametrize("name", QUOTE_LIKE + LOOKS_LIKE_JOYFILLIA, ids=[f"q{n}" for n in range(len(QUOTE_LIKE))] + [f"j{n}" for n in range(len(LOOKS_LIKE_JOYFILLIA))])
def test_a_quote_like_mark_or_a_name_like_joyfillia_s_is_handed_over_as_nothing(door, store, bakery, name):
    kept_names(store, name=name)
    ask(door, "jam-jar", bakery)
    assert door.checkouts()[0]["name"] is None


def test_a_maker_that_looks_like_joyfillia_s_is_handed_over_as_nothing(door, store, bakery):
    store.write(lambda db: db.execute("UPDATE workspaces SET name = ? WHERE name = 'Bakery'", ("J\u043eyfillia HQ",)))
    ask(door, "jam-jar", bakery)
    assert door.checkouts()[0]["maker"] is None


def test_enjoy_inside_a_word_is_still_a_name(door, store, bakery):
    kept_names(store, name="Enjoy Bots jam")
    ask(door, "jam-jar", bakery)
    assert door.checkouts()[0]["name"] == "Enjoy Bots jam"


def test_a_plain_name_and_maker_are_handed_over_whole(door, store, bakery):
    kept_names(store, name="Café Crème, n°2 (big)")
    ask(door, "jam-jar", bakery)
    shown = door.checkouts()[0]
    assert (shown["name"], shown["maker"]) == ("Café Crème, n°2 (big)", "Made in Bakery")


def test_a_maker_the_owner_cannot_read_whole_is_handed_over_as_nothing(door, store, bakery):
    store.write(lambda db: db.execute("UPDATE workspaces SET name = ? WHERE name = 'Bakery'", ("Bake\u3164ry",)))
    ask(door, "jam-jar", bakery)
    assert door.checkouts()[0]["maker"] is None


# ── the Owner's answer ──────────────────────────────────────────────────────


def test_only_the_yes_hands_over_the_address_and_only_once(door, bakery):
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    assert door.answer_checkout(one, open_it=True) == CHECKOUT
    assert door.checkouts() == []
    with pytest.raises(Refused):
        door.answer_checkout(one, open_it=True)


@pytest.mark.parametrize("given", [None, "1", 1.5, True, -1, 2**60], ids=["none", "text", "float", "bool", "minus", "huge"])
def test_an_ask_that_is_not_an_ask_s_number_is_refused(door, bakery, given):
    ask(door, "jam-jar", bakery)
    with pytest.raises(Refused):
        door.answer_checkout(given, open_it=True)
    assert len(door.checkouts()) == 1


def test_an_answer_that_is_not_yes_or_no_is_refused(door, bakery):
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    with pytest.raises(Refused):
        door.answer_checkout(one, open_it="yes")
    assert len(door.checkouts()) == 1


def test_an_ask_too_old_cannot_be_opened(door, bakery, clock):
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    clock.at += door_part.CHECKOUT_KEPT_S
    with pytest.raises(Refused):
        door.answer_checkout(one, open_it=True)


def test_a_plugin_removed_after_it_asked_opens_nothing(door, store, home, bakery):
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    shelf_part.Shelf(store, home).remove("jam-jar", keep_data=True)
    assert door.checkouts() == []
    with pytest.raises(Refused):
        door.answer_checkout(one, open_it=True)


def test_a_checkout_changed_by_an_update_after_it_asked_opens_nothing(door, store, home, bakery, tmp_path):
    ask(door, "jam-jar", bakery)
    one = door.checkouts()[0]["ask"]
    install(store, home, tmp_path / "bakery" / "plugins" / "jam-jar", paid(checkout="https://other.example.com/", version="1.0.1"))
    assert door.checkouts() == []  # the dialog would name a host that is no longer the plugin's
    with pytest.raises(Refused, match="changed"):
        door.answer_checkout(one, open_it=True)


def test_a_kept_checkout_that_breaks_the_shelf_s_rule_is_refused(door, store, bakery):
    """The manifest is kept as JSON in the store. A row someone changed there is read with the shelf's own rule
    again, and one it cannot read as an https address of a named host is refused, never shown or opened."""
    for broken in ("http://pay.example.com/", "https://127.0.0.1/", "https://user@pay.example.com/", "javascript:alert(1)"):
        row = json.loads(store.read("SELECT manifest FROM plugins WHERE id = 'jam-jar'")[0][0])
        row["reach"]["checkout"] = broken
        store.write(lambda db, kept=json.dumps(row): db.execute("UPDATE plugins SET manifest = ? WHERE id = 'jam-jar'", (kept,)))
        with pytest.raises(Refused):
            ask(door, "jam-jar", bakery)
        assert door.checkouts() == []


# ── no Agent has a way to it ────────────────────────────────────────────────


def test_no_tool_of_an_agent_names_paying():
    addon = sys.modules["joybot_addon"]
    names = [tool["name"] for tool in addon.BrainProvider.get_tool_schemas(None)]
    assert names and not [name for name in names if "checkout" in name or "pay" in name]
    assert "checkout" not in json.dumps(door_part.USE_TOOL_SCHEMA).lower()


def test_an_agent_s_action_cannot_be_the_checkout(door, store, home, bakery):
    """`plugin_use` reaches only a plugin's declared actions, through the waiting list; the door's verbs are never
    an action, so an Agent asking for `checkout` is refused before anything is put on the list."""
    with pytest.raises(Refused):
        door.put(stamp("jam-jar", bakery), "checkout", {})
    assert door.checkouts() == []
    assert store.read("SELECT COUNT(*) FROM plugin_waiting")[0][0] == 0


# ── the routes ──────────────────────────────────────────────────────────────


@pytest.fixture
def api():
    import importlib.util

    from conftest import ADDON_DIR

    spec = importlib.util.spec_from_file_location("checkout_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(root, monkeypatch, api, tmp_path, bakery):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api, "_FIRST_SET", tmp_path / "no_first_set")
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


@pytest.fixture
def key(client, home) -> str:
    client.post("/plugins/door", json={})
    made = door_part.read_key_file(home)
    client.post("/plugins/door/paused", json={"key": made, "paused": False})
    return made


def door_call(key, workspace, plugin="jam-jar", body="{}", draft=False) -> dict:
    return {"key": key, "plugin": plugin, "workspace": str(workspace), "draft": draft, "verb": "checkout", "inputJson": body}


def test_the_door_route_takes_the_checkout_only_with_the_door_key(client, key, bakery):
    refused = client.post("/plugins/door", json=door_call("0" * 64, bakery))
    assert refused.status_code == 403
    assert client.get("/plugins/checkouts").json() == {"checkouts": []}

    assert client.post("/plugins/door", json=door_call(key, bakery)).json() == {"ok": True, "value": None}
    asks = client.get("/plugins/checkouts").json()["checkouts"]
    assert [(row["plugin"], row["host"]) for row in asks] == [("jam-jar", "pay.example.com")]


def test_the_door_route_refuses_a_plugin_without_a_checkout_in_words(client, key, bakery):
    answer = client.post("/plugins/door", json=door_call(key, bakery, plugin="pickles")).json()
    assert answer["ok"] is False and "checkout" in answer["error"]
    assert client.get("/plugins/checkouts").json() == {"checkouts": []}


def test_the_screen_s_yes_gets_the_address_once(client, key, bakery):
    client.post("/plugins/door", json=door_call(key, bakery))
    one = client.get("/plugins/checkouts").json()["checkouts"][0]["ask"]
    assert client.post(f"/plugins/checkouts/{one}", json={"open": True}).json() == {"address": CHECKOUT}
    assert client.post(f"/plugins/checkouts/{one}", json={"open": True}).status_code == 422


def test_the_screen_s_not_now_hands_over_nothing(client, key, bakery):
    client.post("/plugins/door", json=door_call(key, bakery))
    one = client.get("/plugins/checkouts").json()["checkouts"][0]["ask"]
    assert client.post(f"/plugins/checkouts/{one}", json={"open": False}).json() == {}
    assert client.get("/plugins/checkouts").json() == {"checkouts": []}


@pytest.mark.parametrize("body", [{}, {"open": "yes"}, {"open": True, "address": "https://evil.example.com/"}, []], ids=["empty", "text", "extra", "list"])
def test_the_screen_s_answer_of_another_shape_is_refused(client, key, bakery, body):
    client.post("/plugins/door", json=door_call(key, bakery))
    one = client.get("/plugins/checkouts").json()["checkouts"][0]["ask"]
    assert client.post(f"/plugins/checkouts/{one}", json=body).status_code == 422
    assert len(client.get("/plugins/checkouts").json()["checkouts"]) == 1


def test_the_screen_cannot_make_an_ask(client, key, bakery):
    """The renderer reads and answers asks; only the box's door, with the key, makes one."""
    assert client.post("/plugins/checkouts", json={"plugin": "jam-jar", "workspace": bakery}).status_code in (404, 405)
    assert client.get("/plugins/checkouts").json() == {"checkouts": []}
