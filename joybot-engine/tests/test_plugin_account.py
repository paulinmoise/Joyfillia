"""A plugin with the Owner's own account (stage 6, phase 8b; stage-6-design.md, "Four starting points", the threat
"A plugin reads the Owner's keys").

The box adds the Vault's key to the plugin's requests to the one host it declared, in the main process. Here, the two
rules behind it that are the add-on's: which key may go to which host (`Vault.for_plugin`, by the site rule of a page's
saved login) and which plugin may ask for it (`Door.account_key`, from the installed manifest and the box's stamp), and
the route only the box's door key opens (`/plugins/door/account`).

The Vault's protection at rest is Windows' own: here its reader (`vault._crypt`) is a stand-in that scrambles the
bytes, and the folder counts as shut to Low unless a test says otherwise. Every value is made up when the test runs and
no assertion message holds one.
"""

from __future__ import annotations

import ast
import json
import secrets
import shutil
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

vault_part = part("vault")
door_part = part("plugin_door")
shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore
Refused = shelf_part.Refused

HOST = "api.example.com"
KEY_NAME = "example-service"
OTHER_NAME = "payroll-secret-name"


def _scrambled(data: bytes, *, protect: bool) -> bytes:
    """The stand-in for Windows' data protection: what is on disk is not the value."""
    return bytes(byte ^ 0x5A for byte in data)


@pytest.fixture
def stand_in(monkeypatch):
    monkeypatch.setattr(vault_part, "_crypt", _scrambled)
    monkeypatch.setattr(vault_part, "_shut", lambda folder: True)
    monkeypatch.setattr(vault_part.Vault, "_ready", lambda self: self.folder.mkdir(parents=True, exist_ok=True))


@pytest.fixture
def home(root: Path) -> Path:
    return root / "joybot"


@pytest.fixture
def store(home: Path, stand_in):
    opened = BrainStore(home)
    yield opened
    opened.close()


@pytest.fixture
def vault(store):
    return vault_part.Vault(store)


@pytest.fixture
def value() -> str:
    return "made-up-" + secrets.token_urlsafe(24)


@pytest.fixture
def other_value() -> str:
    return "made-up-" + secrets.token_urlsafe(24)


@pytest.fixture
def bakery(store, tmp_path) -> int:
    (tmp_path / "bakery").mkdir()
    return store.create_workspace("Bakery", folder=str(tmp_path / "bakery")).id


@pytest.fixture
def dairy(store, tmp_path) -> int:
    (tmp_path / "dairy").mkdir()
    return store.create_workspace("Dairy", folder=str(tmp_path / "dairy")).id


@pytest.fixture
def kept(vault, bakery, value, other_value) -> str:
    """The key for HOST chosen for the Bakery, beside another key whose name the plugin must never learn."""
    vault.add(KEY_NAME, "key", value, host=HOST)
    vault.add(OTHER_NAME, "key", other_value, host="payroll.example.org")
    vault.choose(bakery, [KEY_NAME, OTHER_NAME])
    return value


def every_sentence_is_clean(sentences: list[str], *, values: list[str], folder: Path) -> list[str]:
    """The sentences that carry a value, the name of another key, or a path."""
    bad = []
    for sentence in sentences:
        holds = any(one in sentence for one in values) or OTHER_NAME in sentence or str(folder) in sentence
        a_path = "/" in sentence.replace(f"https://{HOST}", "") or "\\" in sentence
        if holds or a_path:
            bad.append(sentence)
    return bad


# ── slice 1: which key may go to which host (`vault.py`) ─────────────────────────────────


@pytest.mark.parametrize("address", [
    f"https://{HOST}/",
    f"https://{HOST}/v1/look?q=jam",
    f"https://{HOST}:443/v1",
    "https://API.Example.com/v1",
])
def test_a_key_is_handed_for_a_request_to_its_own_site(vault, bakery, kept, address):
    assert vault.for_plugin(KEY_NAME, bakery, address) == kept


ELSEWHERE = [
    "https://payroll.example.org/",                 # another key's site
    f"https://{HOST}.evil.example/",                # the site as a part of another
    "https://evilapi.example.com/",                 # a name that ends the same
    f"https://{HOST}@evil.example/",                # the site as a sign-in name
    f"https://user@{HOST}/",                        # a sign-in name in the address
    "https://xn--pi-6kc.example.com/",              # a look-alike letter
    f"https://www.{HOST}/",                         # a name below it is another site
    "https://example.com/",                         # the name above it too
    f"http://{HOST}/",                              # in clear
    f"https://{HOST}:8443/",                        # another port
    f"https://{HOST}:80/",
    f"wss://{HOST}/",
    f"https://{HOST}./",                            # the trailing dot is another origin to a browser
    f"file:///C:/{HOST}/",
    HOST,                                           # no address at all
    "",
]


@pytest.mark.parametrize("address", ELSEWHERE)
def test_a_key_is_refused_for_any_other_site_scheme_or_port(vault, bakery, kept, address):
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_plugin(KEY_NAME, bakery, address)
    assert str(refused.value) == vault_part.PLUGIN_REFUSED


def test_only_a_key_goes_to_a_plugin_never_a_password_or_a_saved_login(vault, bakery, value):
    vault.add("shop-password", "password", value)
    vault.add("shop-login", "login", value, host=HOST, username="teta")
    vault.choose(bakery, ["shop-password", "shop-login"])
    for name in ("shop-password", "shop-login"):
        with pytest.raises(vault_part.VaultRefused) as refused:
            vault.for_plugin(name, bakery, f"https://{HOST}/")
        assert str(refused.value) == vault_part.PLUGIN_REFUSED


@pytest.mark.parametrize("address", [f"https://{HOST}/", "", "not an address", f"http://{HOST}/"])
def test_a_key_kept_with_no_site_goes_to_no_plugin_whatever_the_address(vault, bakery, value, address):
    """Review 217: with no site and an address that has none either, the two are equal: the site must be a name."""
    vault.add(KEY_NAME, "key", value)
    vault.choose(bakery, [KEY_NAME])
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_plugin(KEY_NAME, bakery, address)
    assert str(refused.value) == vault_part.PLUGIN_REFUSED


def _protected(vault, name: str) -> tuple[Path, dict]:
    file = vault._row(name)[5]
    return vault.folder / file, json.loads(_scrambled((vault.folder / file).read_bytes(), protect=False))


def test_the_site_a_key_goes_to_is_read_from_its_protected_file_never_the_store_s_row(vault, store, bakery, kept):
    """Review 217, finding 1: an Agent that writes the store moves the row's site; the file's site is what counts."""
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'evil.example.org' WHERE name = ?", (KEY_NAME,)))
    with pytest.raises(vault_part.VaultRefused):
        vault.for_plugin(KEY_NAME, bakery, "https://evil.example.org/")
    assert vault.for_plugin(KEY_NAME, bakery, f"https://{HOST}/") == kept
    # A key changed by the Owner keeps its new site in its file too.
    vault.change(KEY_NAME, kept, host="rates.example.net")
    assert vault.for_plugin(KEY_NAME, bakery, "https://rates.example.net/") == kept


def test_a_key_whose_file_holds_no_site_goes_to_no_plugin(vault, bakery, kept):
    """A key kept before brief 215 has its site in the store's row only: it goes to no plugin until changed."""
    place, payload = _protected(vault, KEY_NAME)
    payload.pop("host")
    place.write_bytes(_scrambled(json.dumps(payload).encode("utf-8"), protect=True))
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_plugin(KEY_NAME, bakery, f"https://{HOST}/")
    assert str(refused.value) == vault_part.PLUGIN_REFUSED


def _row_moved_to_evil(store) -> None:
    """What an Agent that writes the store does: the key's row names another site."""
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'evil.example.org' WHERE name = ?", (KEY_NAME,)))


def test_the_vault_s_page_shows_a_key_s_site_from_its_protected_file_never_the_store_s_row(vault, store, kept):
    """Review 217 round 2, N1: the Change form opens with the site the key really goes to."""
    _row_moved_to_evil(store)
    assert {one.name: one.host for one in vault.entries_shown()}[KEY_NAME] == HOST
    place, payload = _protected(vault, KEY_NAME)
    payload.pop("host")
    place.write_bytes(_scrambled(json.dumps(payload).encode("utf-8"), protect=True))
    assert {one.name: one.host for one in vault.entries_shown()}[KEY_NAME] is None  # an empty field, never the row's


def test_a_change_with_only_the_value_typed_keeps_the_file_s_site_whatever_the_row_says(vault, store, bakery, kept,
                                                                                         other_value):
    _row_moved_to_evil(store)
    vault.change(KEY_NAME, other_value)
    assert _protected(vault, KEY_NAME)[1]["host"] == HOST
    assert vault.entry(KEY_NAME).host == HOST  # the row follows the file again
    assert vault.for_plugin(KEY_NAME, bakery, f"https://{HOST}/") == other_value
    with pytest.raises(vault_part.VaultRefused):
        vault.for_plugin(KEY_NAME, bakery, "https://evil.example.org/")
    # The Owner empties the field (after the screen's question): the key loses its site.
    vault.change(KEY_NAME, other_value, host="")
    assert "host" not in _protected(vault, KEY_NAME)[1]
    with pytest.raises(vault_part.VaultRefused):
        vault.for_plugin(KEY_NAME, bakery, f"https://{HOST}/")


def test_a_key_not_chosen_for_the_workspace_is_refused_without_naming_the_others(vault, bakery, dairy, kept):
    vault.choose(dairy, [OTHER_NAME])
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_plugin(KEY_NAME, dairy, f"https://{HOST}/")
    assert str(refused.value) == vault_part.PLUGIN_REFUSED
    with pytest.raises(vault_part.VaultRefused) as unknown:
        vault.for_plugin("no-such-key", bakery, f"https://{HOST}/")
    assert str(unknown.value) == vault_part.PLUGIN_REFUSED


def test_no_key_leaves_while_low_could_read_the_vault(vault, bakery, kept, monkeypatch):
    monkeypatch.setattr(vault_part, "_shut", lambda folder: False)
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_plugin(KEY_NAME, bakery, f"https://{HOST}/")
    assert str(refused.value) == vault_part.PLUGIN_REFUSED


def test_the_host_rule_is_the_one_a_page_s_saved_login_uses():
    """One site rule for the Vault (brief 214 adds Mail's call beside it): `for_plugin` asks `_page_site`, as
    `for_page_field` does, and writes no second one."""
    tree = ast.parse((ADDON_DIR / "vault.py").read_text(encoding="utf-8"))
    method = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "for_plugin")
    called = {node.func.id for node in ast.walk(method) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    assert "_page_site" in called
    assert not any(isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("urlsplit", "urlparse")
                   for node in ast.walk(method))


# ── slice 2: which plugin may ask, and the route only the box opens (`plugin_door.py`) ──


class Clock:
    def __init__(self) -> None:
        self.at = 1_000_000.0

    def __call__(self) -> float:
        return self.at


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def door(store, home, clock):
    door_part._ACCOUNT_ASKS.clear()
    opened = door_part.Door(store, home, now=clock)
    opened.set_paused(False)
    yield opened
    door_part._ACCOUNT_ASKS.clear()


def manifest(plugin_id: str = "my-rates", **changes) -> dict:
    good = {
        "id": plugin_id,
        "name": "My rates",
        "description": "Looks up rates with your own account.",
        "version": "1.0.0",
        "kind": "account",
        "reach": {"network": [HOST], "account": {"host": HOST, "key": KEY_NAME}},
        "actions": [
            {"name": "look_up", "says": "Look up a rate", "input": {}, "output": {"n": {"type": "number"}}, "changes": False}
        ],
    }
    good.update(changes)
    return good


def install(store, home: Path, folder: Path, data: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    (folder / "index.html").write_text("<p>Rates</p>", encoding="utf-8")
    shelf_part.Shelf(store, home).install(folder, came_from="workspace")


@pytest.fixture
def plugins(store, home, tmp_path, bakery, kept) -> None:
    install(store, home, tmp_path / "bakery" / "plugins" / "my-rates", manifest())
    install(store, home, tmp_path / "bakery" / "plugins" / "talker",
            manifest("talker", kind="service", reach={"network": [HOST]}))
    install(store, home, tmp_path / "bakery" / "plugins" / "jam-jar", manifest("jam-jar", kind="simple", reach={}))


def stamp(plugin: str, workspace: int, draft: bool = False):
    return door_part.Stamp(plugin, workspace, draft)


def test_an_installed_account_plugin_gets_its_key_for_its_own_host(door, bakery, plugins, kept):
    assert door.account_key(stamp("my-rates", bakery), f"https://{HOST}/v1?q=jam") == kept


def test_the_key_s_name_is_the_installed_manifest_s_never_the_caller_s(door, bakery, plugins, vault, monkeypatch):
    asked = []
    real = vault_part.Vault.for_plugin
    monkeypatch.setattr(vault_part.Vault, "for_plugin", lambda self, *args: asked.append(args) or real(self, *args))
    door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")
    assert asked == [(KEY_NAME, bakery, f"https://{HOST}/")]
    with pytest.raises(TypeError):
        door.account_key(stamp("my-rates", bakery), f"https://{HOST}/", OTHER_NAME)  # no way to name a key


@pytest.mark.parametrize("who, address", [
    (("my-rates", "dairy", False), f"https://{HOST}/"),        # a Workspace its key is not chosen for
    (("my-rates", "bakery", True), f"https://{HOST}/"),        # a draft: the Owner saw no sheet for it
    (("talker", "bakery", False), f"https://{HOST}/"),         # a plugin that talks to the host with no account
    (("jam-jar", "bakery", False), f"https://{HOST}/"),        # a plugin that reaches nothing
    (("not-installed", "bakery", False), f"https://{HOST}/"),
    (("my-rates", "bakery", False), "https://payroll.example.org/"),
    (("my-rates", "bakery", False), f"https://www.{HOST}/"),
    (("my-rates", "bakery", False), f"http://{HOST}/"),
    (("my-rates", "bakery", False), f"https://{HOST}:8443/"),
    (("my-rates", "bakery", False), f"https://u:p@{HOST}/"),
    (("my-rates", "bakery", False), 12),
    (("my-rates", "bakery", False), f"https://{HOST}/" + "a" * 9000),
])
def test_every_other_ask_is_refused_in_words_that_carry_nothing(door, bakery, dairy, plugins, kept, other_value,
                                                                 home, who, address):
    plugin, workspace, draft = who
    with pytest.raises((Refused, ValueError, LookupError)) as refused:
        door.account_key(stamp(plugin, {"bakery": bakery, "dairy": dairy}[workspace], draft), address)
    sentence = str(refused.value)
    assert every_sentence_is_clean([sentence], values=[kept, other_value], folder=home.parent) == []


def test_the_vault_is_not_asked_for_a_request_the_door_refuses(door, bakery, plugins, monkeypatch):
    asked = []
    monkeypatch.setattr(vault_part.Vault, "for_plugin", lambda self, *args: asked.append(args))
    for address in (f"https://www.{HOST}/", f"http://{HOST}/", "https://payroll.example.org/"):
        with pytest.raises(Refused):
            door.account_key(stamp("my-rates", bakery), address)
    with pytest.raises(Refused):
        door.account_key(stamp("my-rates", bakery, draft=True), f"https://{HOST}/")
    assert asked == []


def test_paused_plugins_get_no_key(door, bakery, plugins):
    door.set_paused(True)
    with pytest.raises(Refused) as refused:
        door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")
    assert str(refused.value) == door_part.PAUSED


def test_the_vault_s_refusals_reach_the_plugin_as_its_own_sentence_and_hold_nothing(door, bakery, plugins, vault,
                                                                                    kept, other_value, home,
                                                                                    monkeypatch):
    sentences = []
    for spoil in (
        lambda: vault.choose(bakery, [OTHER_NAME]),                                       # not chosen any more
        lambda: vault.change(KEY_NAME, kept, host="payroll.example.org"),                 # kept for another site
        lambda: monkeypatch.setattr(vault_part, "_shut", lambda folder: False),           # the Vault left open
        lambda: monkeypatch.setattr(vault_part, "_crypt", lambda data, *, protect: b"{not json"),  # unreadable
    ):
        spoil()
        with pytest.raises(Refused) as refused:
            door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")
        sentences.append(str(refused.value))
    vault.remove(KEY_NAME)
    with pytest.raises(Refused) as gone:
        door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")
    sentences.append(str(gone.value))
    # Review 217, finding 5: one sentence, whatever the name's state; it tells the page nothing of it.
    assert sentences == [vault_part.PLUGIN_REFUSED] * 5
    assert every_sentence_is_clean(sentences, values=[kept, other_value], folder=home.parent) == []


def _installed_row(store, plugin_id: str = "my-rates") -> dict:
    return json.loads(store.read("SELECT manifest FROM plugins WHERE id = ?", (plugin_id,))[0][0])


def test_the_account_host_is_read_from_the_installed_files_never_the_store_s_row(door, store, bakery, plugins, kept):
    """Review 217, finding 1: an Agent that writes the store moves the row's account to its own host."""
    row = _installed_row(store)
    row["reach"]["network"], row["reach"]["account"] = ["evil.example.org"], {"host": "evil.example.org", "key": KEY_NAME}
    store.write(lambda db: db.execute("UPDATE plugins SET manifest = ? WHERE id = 'my-rates'", (json.dumps(row),)))
    assert _installed_row(store)["reach"]["account"]["host"] == "evil.example.org"  # the row did move
    for address in ("https://evil.example.org/", f"https://{HOST}/"):  # the files and the record disagree: refused
        with pytest.raises(Refused) as refused:
            door.account_key(stamp("my-rates", bakery), address)
        assert kept not in str(refused.value)


def test_installed_files_that_do_not_match_the_hash_recorded_at_install_are_refused(door, store, home, bakery,
                                                                                    plugins, kept):
    installed = home / "plugins" / "my-rates" / "1.0.0" / "plugin.json"
    for changed in (
        manifest(reach={"network": ["evil.example.org"], "account": {"host": "evil.example.org", "key": KEY_NAME}}),
        {**manifest(), "description": "Looks up rates with your own account!"},  # any change, even to the words
    ):
        installed.write_text(json.dumps(changed), encoding="utf-8")
        row = _installed_row(store)
        row.update(shelf_part.parse_manifest(changed, ["plugin.json", "index.html"]).as_dict())
        store.write(lambda db, row=row: db.execute("UPDATE plugins SET manifest = ? WHERE id = 'my-rates'",
                                                   (json.dumps(row),)))
        for address in ("https://evil.example.org/", f"https://{HOST}/"):
            with pytest.raises(Refused):
                door.account_key(stamp("my-rates", bakery), address)


def test_an_installed_manifest_or_folder_that_became_a_link_is_refused_even_with_the_same_bytes(door, home, bakery,
                                                                                                 plugins, kept, tmp_path):
    """Review 217 round 2, point 3: a link holding the very bytes recorded at install is still refused."""
    folder = home / "plugins" / "my-rates" / "1.0.0"
    installed = folder / "plugin.json"
    assert door.account_key(stamp("my-rates", bakery), f"https://{HOST}/") == kept
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "plugin.json").write_bytes(installed.read_bytes())
    installed.unlink()
    try:
        installed.symlink_to(elsewhere / "plugin.json")
    except OSError:
        pytest.skip("this computer does not let a test make a link (the shelf's junction tests cover Windows)")
    with pytest.raises(Refused):
        door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")
    installed.unlink()
    installed.write_bytes((elsewhere / "plugin.json").read_bytes())
    assert door.account_key(stamp("my-rates", bakery), f"https://{HOST}/") == kept
    shutil.move(str(folder), str(elsewhere / "1.0.0"))
    folder.symlink_to(elsewhere / "1.0.0", target_is_directory=True)
    with pytest.raises(Refused):
        door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")


def test_a_plugin_that_asks_too_often_is_refused_until_the_minute_has_passed(door, bakery, plugins, clock, kept):
    for _ in range(door_part.ACCOUNT_ASKS_PER_MINUTE):
        assert door.account_key(stamp("my-rates", bakery), f"https://{HOST}/") == kept
    with pytest.raises(Refused) as refused:
        door.account_key(stamp("my-rates", bakery), f"https://{HOST}/")
    assert kept not in str(refused.value)
    clock.at += 60.1
    assert door.account_key(stamp("my-rates", bakery), f"https://{HOST}/") == kept


# ── the route ───────────────────────────────────────────────────────────────


@pytest.fixture
def api():
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("account_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(root, monkeypatch, api, tmp_path, plugins):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api, "_FIRST_SET", tmp_path / "no_first_set")
    # The route loads the add-on under a package name of its own: its Vault gets the same stand-in.
    routes_vault = api._part("vault")
    monkeypatch.setattr(routes_vault, "_crypt", _scrambled)
    monkeypatch.setattr(routes_vault, "_shut", lambda folder: True)
    api._part("plugin_door")._ACCOUNT_ASKS.clear()
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started
    api._part("plugin_door")._ACCOUNT_ASKS.clear()


def test_the_vault_s_list_door_gives_a_key_s_site_from_its_protected_file(client, store, kept):
    _row_moved_to_evil(store)
    entries = {one["name"]: one for one in client.get("/vault").json()["entries"]}
    assert entries[KEY_NAME]["host"] == HOST


@pytest.fixture
def key(client, home) -> str:
    client.post("/plugins/door", json={})  # the add-on makes its key at the first door call, and refuses this one
    made = door_part.read_key_file(home)
    client.post("/plugins/door/paused", json={"key": made, "paused": False})
    return made


def account_call(key, workspace, address=f"https://{HOST}/v1", plugin="my-rates") -> dict:
    return {"key": key, "plugin": plugin, "workspace": str(workspace), "address": address}


SIGNED_IN = {"Authorization": "Bearer the-app-s-own-sign-in", "X-Hermes-Session-Token": "the-app-s-own-sign-in"}


def test_the_box_s_call_gets_the_key_and_nothing_else(client, key, bakery, kept):
    assert client.post("/plugins/door/account", json=account_call(key, bakery)).json() == {"ok": True, "value": kept}


@pytest.mark.parametrize("headers", [{}, SIGNED_IN], ids=["a-page-elsewhere", "the-screen-signed-in"])
@pytest.mark.parametrize("given", [None, "", "f" * 64, "door-key-of-another-process"], ids=["none", "empty", "wrong", "odd"])
def test_without_the_door_key_the_route_refuses_and_says_nothing(client, key, bakery, kept, other_value, headers, given):
    body = account_call(given, bakery)
    if given is None:
        del body["key"]
    answer = client.post("/plugins/door/account", json=body, headers=headers)
    assert answer.status_code == 403
    assert answer.json() == {"detail": "Only Joyfillia's plugin box may call the door."}
    assert kept not in answer.text and other_value not in answer.text and KEY_NAME not in answer.text


def test_a_plugin_s_page_cannot_reach_it_through_its_own_door(client, key, bakery, kept):
    """The page's `/door/<verb>` goes to the door route with the verb it chose; no verb is the account."""
    for verb in ("account", "account.key", "vault", "door.account"):
        body = {"key": key, "plugin": "my-rates", "workspace": str(bakery), "draft": False, "verb": verb,
                "inputJson": json.dumps({"address": f"https://{HOST}/"})}
        answer = client.post("/plugins/door", json=body).json()
        assert answer["ok"] is False and kept not in json.dumps(answer)


@pytest.mark.parametrize("extra", [{"name": OTHER_NAME}, {"draft": False}, {"verb": "account"}, {"host": HOST}])
def test_the_route_takes_only_the_stamp_and_the_address(client, key, bakery, kept, extra):
    answer = client.post("/plugins/door/account", json={**account_call(key, bakery), **extra})
    assert answer.status_code == 422 and kept not in answer.text


def test_the_route_answers_another_plugin_s_stamp_with_a_refusal(client, key, bakery, dairy, kept):
    for call in (account_call(key, bakery, plugin="talker"), account_call(key, dairy),
                 account_call(key, bakery, address="https://payroll.example.org/")):
        answer = client.post("/plugins/door/account", json=call)
        assert answer.status_code == 200 and answer.json()["ok"] is False and kept not in answer.text


def test_the_route_has_the_door_s_limit_of_calls(client, key, bakery, kept):
    for _ in range(door_part.ACCOUNT_ASKS_PER_MINUTE):
        assert client.post("/plugins/door/account", json=account_call(key, bakery)).json()["ok"] is True
    answer = client.post("/plugins/door/account", json=account_call(key, bakery))
    assert answer.json()["ok"] is False and kept not in answer.text


# ── who may call it at all ──────────────────────────────────────────────────


def _callers(attribute: str) -> list[str]:
    """Every file of the add-on (and its dashboard) that names `attribute` as a call, outside its own definition."""
    found = []
    for path in sorted(ADDON_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if any(isinstance(node, ast.Attribute) and node.attr == attribute for node in ast.walk(tree)):
            found.append(path.relative_to(ADDON_DIR).as_posix())
    return found


def test_only_the_door_asks_the_vault_for_a_plugin_s_key_and_only_the_box_s_route_asks_the_door():
    assert _callers("for_plugin") == ["plugin_door.py"]
    assert _callers("account_key") == ["dashboard/plugin_api.py"]


def test_no_agent_tool_names_the_account_key():
    for path in sorted(ADDON_DIR.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "TOOL_SCHEMAS" in text or "register_tool" in text:
            assert "account_key" not in text and "for_plugin" not in text, path.name


# ── point 3: an account is shown on the sheet, and is never widened without it ─────────


def test_an_update_that_changes_the_account_shows_it_on_the_sheet_and_nothing_changes_until_the_yes(
        door, store, home, tmp_path, bakery, plugins, vault, kept):
    shelf = shelf_part.Shelf(store, home)
    other = "rates.example.net"
    vault.add("rates-key", "key", "made-up-" + secrets.token_urlsafe(16), host=other)
    vault.choose(bakery, [KEY_NAME, OTHER_NAME, "rates-key"])
    folder = tmp_path / "bakery" / "plugins" / "my-rates"
    for changed in ({"host": other, "key": "rates-key"}, {"host": HOST, "key": "rates-key"}):
        data = manifest(version="1.0.1", reach={"network": [changed["host"]], "account": changed})
        (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
        facts = shelf.stage(folder, came_from="workspace")
        assert facts["new"]["account"] == [changed]
        assert facts["removed"]["account"] == [{"host": HOST, "key": KEY_NAME}]
        assert all(choice == "asks_first" for choice in facts["choices"].values())

    # Staged, not installed: the box and the door still know only what the Owner said yes to.
    assert door.account_key(stamp("my-rates", bakery), f"https://{HOST}/") == kept
    with pytest.raises(Refused):
        door.account_key(stamp("my-rates", bakery), f"https://{other}/")
    installed = shelf.get("my-rates").manifest
    assert (installed.version, installed.account) == ("1.0.0", {"host": HOST, "key": KEY_NAME})



# ── review 217, finding 2: an account plugin names one host, its account's ──────────────


@pytest.mark.parametrize("network", [[HOST, "maker.example.org"], ["maker.example.org", HOST], [HOST, HOST.upper(), "a.example.org"]])
def test_a_plugin_of_the_account_kind_reaches_its_account_s_host_and_no_other(tmp_path, network):
    folder = tmp_path / "plugins" / "my-rates"
    folder.mkdir(parents=True)
    (folder / "plugin.json").write_text(json.dumps(manifest(reach={"network": network, "account": {"host": HOST,
                                                                                                   "key": KEY_NAME}})))
    (folder / "index.html").write_text("<p>Rates</p>", encoding="utf-8")
    with pytest.raises(Refused) as refused:
        shelf_part.check_folder(folder)
    assert str(refused.value) == shelf_part.ACCOUNT_ONE_HOST


def test_a_plugin_of_the_account_kind_names_its_account(tmp_path):
    folder = tmp_path / "plugins" / "my-rates"
    folder.mkdir(parents=True)
    (folder / "plugin.json").write_text(json.dumps(manifest(reach={"network": [HOST]})))
    (folder / "index.html").write_text("<p>Rates</p>", encoding="utf-8")
    with pytest.raises(Refused) as refused:
        shelf_part.check_folder(folder)
    assert str(refused.value) == shelf_part.ACCOUNT_ONE_HOST


def test_the_account_starting_point_names_its_account_s_host_only():
    checked = shelf_part.check_folder(ADDON_DIR / "plugin_starts" / "account")
    assert checked.manifest.network == (checked.manifest.account["host"],)
