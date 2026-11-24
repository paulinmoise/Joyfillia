"""Sync, and sharing a plugin, on the app's side (stage 7, phase 14b, brief 150).

Two data folders on this computer are two computers, both signed in to one account at the stand-in
(started the way the contract's own tests start it). The Owner's own plugins (made in one of his
Workspaces) are packed and checked by `secretscan.py` and sent as those bytes; on the other computer
each waits as a card until his yes. Keys, sign-ins and the Brain are never in a request; a package
changed on the way is refused before anything is written.

The values the app hands are set with `monkeypatch`; nothing here prints or keeps the process
environment, and no real data folder is read.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

import pytest
from conftest import part
from test_online import EVERY_NAME, contract, hand

online = part("online")
store_part = part("store")
plugin_shelf = part("plugin_shelf")
sync = part("sync")

EMAIL = "owner@example.test"
FRIEND = "friend@example.test"
PROVIDER_KEY = "sk-ant-api03-" + "Q7x" * 30
SIGN_IN_TOKEN = "eyJhbGciOiJIUzI1NiJ9." + "c2lnbi1pbi1vZi1hLXBsYW4" * 3 + ".c2lnbmF0dXJlLW9mLXRoZS1wbGFu"
VAULT_VALUE = "vault-held-value-" + "k3y" * 12
MEMORY = "The Owner's bank is Greenlend and his PIN rhymes with nine"


# ── the stand-in, and two computers ──────────────────────────────────────────


@pytest.fixture
def clean_env(monkeypatch):
    for name in EVERY_NAME:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


@pytest.fixture
def standin(tmp_path):
    folder = tmp_path / "standin"
    folder.mkdir()
    proc = contract._start_standin(folder)
    try:
        yield contract.Service(contract.StandInHarness(folder))
    finally:
        err = contract._stop_standin(proc)
        assert "Traceback" not in err, "the stand-in failed inside:\n" + err[-4000:]


class Computer:
    """One data folder, its store, its Vault and its account, signed in to `email` at the stand-in."""

    def __init__(self, root: Path, standin, email: str):
        root.mkdir()
        self.root = root
        self.folder = root / "joybot"
        self.store = store_part.BrainStore(self.folder)
        self.vault = online.MemoryVault()
        self.account = online.Account(online.Client(home=root), self.vault, self.store, computer_name="Test-PC")
        asked = self.account.ask_code(email)
        self.account.sign_in(asked["request_id"], standin.code_for(email))
        self.shelf = plugin_shelf.Shelf(self.store, self.folder)

    def own_plugin(self, plugin_id: str = "jam-jar", *, version: str = "1.0.0", files: dict | None = None):
        """A plugin made in one of this computer's Workspaces, installed from its folder."""
        place = self.root / "work"
        place.mkdir(exist_ok=True)
        if not self.store.workspaces():
            self.store.create_workspace("Shop", folder=str(place))
        made = make_plugin(place / "plugins" / plugin_id, manifest(id=plugin_id, version=version), files)
        return self.shelf.install(made, came_from="workspace")

    def run(self):
        return sync.run(self.store, self.account, self.folder)

    def installed(self) -> list[str]:
        return [row[0] for row in self.store.read("SELECT id FROM plugins")]

    def close(self):
        self.store.close()


@pytest.fixture
def two(clean_env, standin, tmp_path):
    hand(clean_env, release="0", url=standin.url)
    a = Computer(tmp_path / "a", standin, EMAIL)
    b = Computer(tmp_path / "b", standin, EMAIL)
    yield a, b
    a.close()
    b.close()


@pytest.fixture
def sent(monkeypatch):
    """Every request `online.py` sends, caught on its way out and then really sent."""
    caught: list[dict] = []
    real = online._exchange

    def spy(url, method, path, headers, body, *rest, **kw):
        caught.append({"method": method, "path": path, "headers": dict(headers), "body": body or b""})
        return real(url, method, path, headers, body, *rest, **kw)

    monkeypatch.setattr(online, "_exchange", spy)
    return caught


def manifest(**changes) -> dict:
    good = {
        "id": "jam-jar",
        "name": "Jam jar",
        "description": "Keeps the jars of jam.",
        "version": "1.0.0",
        "kind": "simple",
        "actions": [
            {"name": "add_jar", "says": "Add a jar", "input": {"flavour": {"type": "text", "longest": 40}},
             "output": {"ok": {"type": "yes_no"}}, "changes": True},
        ],
    }
    good.update(changes)
    return good


def make_plugin(folder: Path, data: dict, files: dict | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8", newline="\n")
    for name, text in ({"index.html": "<p>Jam</p>", "app.js": "1;"} if files is None else files).items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8", newline="\n")
    return folder


def puts(caught: list[dict]) -> list[dict]:
    return [r for r in caught if r["method"] == "PUT" and r["path"].startswith("/v1/sync/plugins/")]


def offers_of(result: dict) -> list[dict]:
    return result["offers"]["offers"]


def stand_in_db(standin) -> sqlite3.Connection:
    return sqlite3.connect(standin.harness.folder / "standin.sqlite3")


# ── the switch ───────────────────────────────────────────────────────────────


def test_the_switch_is_off_until_the_owner_turns_it_on(two, sent):
    a, _ = two
    a.own_plugin()
    assert sync.is_on(a.store) is False
    with pytest.raises(sync.Refused) as caught:
        a.run()
    assert caught.value.reason == "off"
    assert sent == []


def test_with_the_switch_off_nothing_is_fetched_either(two, sent):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.run()
    sent.clear()
    with pytest.raises(sync.Refused):
        b.run()
    assert sent == []
    assert sync.state(b.store, b.folder)["offers"] == []


def test_the_switch_is_kept_in_the_store(two):
    a, _ = two
    assert sync.switch(a.store, True) == {"on": True}
    assert sync.is_on(a.store) is True
    assert sync.switch(a.store, False) == {"on": False}
    assert sync.is_on(a.store) is False


@pytest.mark.parametrize("value", ["yes", 1, None, "true"], ids=["word", "one", "none", "text"])
def test_the_switch_takes_only_true_or_false(two, value):
    a, _ = two
    with pytest.raises(sync.Refused):
        sync.switch(a.store, value)
    assert sync.is_on(a.store) is False


# ── sending: only the Owner's own plugins, as packed and checked ─────────────


def test_an_own_plugin_is_sent_as_the_bytes_the_key_check_read(two, sent):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    result = a.run()
    assert result["sent"]["sent"] == ["jam-jar"]
    [put] = puts(sent)
    assert put["path"] == "/v1/sync/plugins/jam-jar"
    body = json.loads(put["body"])
    assert set(body) == {"package"}
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(body["package"]))) as archive:
        names = sorted(archive.namelist())
        assert names == ["app.js", "index.html", "plugin.json"]  # the shelf's files.json is not the plugin's
        assert archive.read("index.html") == b"<p>Jam</p>"


def test_an_unchanged_plugin_is_not_sent_again(two, sent):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.run()
    sent.clear()
    again = a.run()
    assert puts(sent) == []
    assert again["sent"]["same"] == ["jam-jar"]


def test_a_new_version_is_sent_again(two, sent):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.run()
    sent.clear()
    a.own_plugin(version="1.1.0", files={"index.html": "<p>More jam</p>"})
    a.run()
    assert [p["path"] for p in puts(sent)] == ["/v1/sync/plugins/jam-jar"]


def test_a_plugin_from_a_link_is_not_the_owners_own_and_is_not_sent(two, sent):
    a, _ = two
    made = make_plugin(a.root / "elsewhere" / "tea-pot", manifest(id="tea-pot"))
    a.shelf.install(made, came_from="link", link="https://git.example.org/ana/tea-pot")
    sync.switch(a.store, True)
    result = a.run()
    assert puts(sent) == []
    assert result["sent"] == {"sent": [], "same": [], "refused": []}


def test_a_plugin_holding_a_key_shape_is_not_sent_and_the_finding_has_no_value(two, sent):
    a, _ = two
    a.own_plugin(files={"index.html": "<p>Jam</p>", "app.js": f'const k = "{PROVIDER_KEY}";\n'})
    sync.switch(a.store, True)
    result = a.run()
    assert puts(sent) == []
    [refused] = result["sent"]["refused"]
    assert refused["name"] == "jam-jar"
    assert refused["findings"] and refused["findings"][0]["path"] == "app.js"
    assert PROVIDER_KEY not in json.dumps(result)


def test_an_installed_copy_changed_after_its_install_is_not_sent(two, sent):
    a, _ = two
    a.own_plugin()
    (a.shelf.files_of("jam-jar") / "app.js").write_text("2;", encoding="utf-8", newline="\n")
    sync.switch(a.store, True)
    result = a.run()
    assert puts(sent) == []
    [refused] = result["sent"]["refused"]
    assert refused["name"] == "jam-jar"


def test_an_extra_file_beside_the_installed_copy_is_not_sent(two, sent):
    a, _ = two
    a.own_plugin()
    (a.shelf.files_of("jam-jar") / "extra.js").write_text("3;", encoding="utf-8", newline="\n")
    sync.switch(a.store, True)
    result = a.run()
    assert puts(sent) == []
    assert [r["name"] for r in result["sent"]["refused"]] == ["jam-jar"]


def test_signed_out_nothing_is_sent(two, sent):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.account.sign_out()
    sent.clear()
    with pytest.raises(online.Problem) as caught:
        a.run()
    assert caught.value.code == "signed_out"
    assert sent == []


# ── keys, sign-ins and the Brain are never in a request ──────────────────────


def test_keys_sign_ins_and_the_brain_are_never_in_a_request(two, sent):
    a, b = two
    (a.root / ".env").write_text(f"ANTHROPIC_API_KEY={PROVIDER_KEY}\n", encoding="utf-8", newline="\n")
    (a.root / "auth.json").write_text(json.dumps({"providers": {"plan": {"access_token": SIGN_IN_TOKEN}}}),
                                      encoding="utf-8", newline="\n")
    a.vault.keep("anthropic", VAULT_VALUE)
    a.store.record(text=MEMORY, layer="company", workspace_id=None, recorded_by="owner", stated_by_owner=True,
                   source_kind="conversation", source_ref="c-1")
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    b.run()
    sync.share(a.store, a.account, a.folder, "jam-jar", [FRIEND])
    assert puts(sent), "nothing was sent: the test proves nothing"
    for request in sent:
        whole = request["path"] + json.dumps(request["headers"]) + request["body"].decode("utf-8", "replace")
        inside = whole
        body = json.loads(request["body"]) if request["body"] else {}
        if "package" in body:
            inside += "".join(v.decode("utf-8", "replace") for v in
                              _members(base64.b64decode(body["package"])).values())
        for secret in (PROVIDER_KEY, SIGN_IN_TOKEN, VAULT_VALUE, MEMORY, "Greenlend"):
            assert secret not in inside, request["path"]


def _members(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_a_share_sends_the_plugins_name_and_the_emails_only(two, sent):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.run()
    sent.clear()
    assert sync.share(a.store, a.account, a.folder, "jam-jar", [FRIEND]) == {"done": True}
    [shared] = sent
    assert (shared["method"], shared["path"]) == ("POST", "/v1/share/plugin")
    assert json.loads(shared["body"]) == {"name": "jam-jar", "emails": [FRIEND]}


@pytest.mark.parametrize("emails", [[], ["not an email"], ["a@b.test"] * 21, "a@b.test", [FRIEND, 3]],
                         ids=["none", "bad", "many", "text", "number"])
def test_a_share_to_emails_that_cannot_be_read_sends_nothing(two, sent, emails):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.run()
    sent.clear()
    with pytest.raises(sync.Refused):
        sync.share(a.store, a.account, a.folder, "jam-jar", emails)
    assert sent == []


def test_only_an_own_plugin_already_sent_is_shared(two, sent):
    a, _ = two
    made = make_plugin(a.root / "elsewhere" / "tea-pot", manifest(id="tea-pot"))
    a.shelf.install(made, came_from="link", link="https://git.example.org/ana/tea-pot")
    a.own_plugin()
    sync.switch(a.store, True)
    sent.clear()
    for name in ("tea-pot", "jam-jar", "no-such"):
        with pytest.raises(sync.Refused):
            sync.share(a.store, a.account, a.folder, name, [FRIEND])
    assert sent == []


# ── the other computer: a card that installs nothing until yes ───────────────


def test_a_plugin_from_the_other_computer_waits_as_a_card(two):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    result = b.run()
    [card] = offers_of(result)
    assert card["kind"] == "sync"
    assert card["plugin"]["id"] == "jam-jar"
    assert card["plugin"]["name"] == "Jam jar"
    assert card["from"] is None
    assert "reach" in card["plugin"]
    assert b.installed() == []  # nothing installs until the Owner's yes
    assert sync.state(b.store, b.folder)["offers"] == [card]


def test_the_computer_that_sent_it_is_not_offered_its_own_plugin(two):
    a, _ = two
    a.own_plugin()
    sync.switch(a.store, True)
    a.run()
    assert offers_of(a.run()) == []


def test_not_here_is_remembered_until_a_new_version(two):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    [card] = offers_of(b.run())
    assert sync.not_here(b.store, b.account, b.folder, card["offer"]) == {"done": True}
    assert sync.state(b.store, b.folder)["offers"] == []
    assert offers_of(b.run()) == []
    a.own_plugin(version="1.1.0", files={"index.html": "<p>More jam</p>"})
    a.run()
    [again] = offers_of(b.run())
    assert again["plugin"]["version"] == "1.1.0"
    assert b.installed() == []


def test_a_plugin_shared_by_someone_else_waits_as_a_card_naming_them(clean_env, standin, tmp_path):
    hand(clean_env, release="0", url=standin.url)
    a = Computer(tmp_path / "a", standin, EMAIL)
    f = Computer(tmp_path / "f", standin, FRIEND)
    try:
        a.own_plugin()
        sync.switch(a.store, True)
        sync.switch(f.store, True)
        a.run()
        sync.share(a.store, a.account, a.folder, "jam-jar", [FRIEND])
        [card] = offers_of(f.run())
        assert card["kind"] == "shared"
        assert card["from"] == EMAIL
        assert f.installed() == []
        sync.not_here(f.store, f.account, f.folder, card["offer"])
        assert standin.call("GET", "/v1/share/plugins", token=_token(f)).json["plugins"] == []
    finally:
        a.close()
        f.close()


def _token(computer: Computer) -> str:
    return computer.vault.take(online.ACCOUNT_TOKEN)


# ── a changed package is refused before anything is written ──────────────────


def test_a_package_changed_on_the_service_is_refused_and_nothing_is_written(two, standin):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    with stand_in_db(standin) as db:
        (package,) = db.execute("SELECT package FROM sync_plugins").fetchone()
        db.execute("UPDATE sync_plugins SET package = ?", (package.replace(b"<p>Jam</p>", b"<p>Jaw</p>"),))
    result = b.run()
    assert offers_of(result) == []
    [refused] = result["offers"]["refused"]
    assert refused["reason"] == "fingerprint"
    assert not (b.folder / sync.SYNC).exists() or list((b.folder / sync.SYNC / sync.OFFERS).iterdir()) == []
    assert b.installed() == []


def test_an_answer_naming_another_fingerprint_is_refused(two, monkeypatch):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    real = online.Client.sync_get

    def other(self, token, name):
        answer = real(self, token, name)
        return {**answer, "sha256": "0" * 64}

    monkeypatch.setattr(online.Client, "sync_get", other)
    result = b.run()
    assert offers_of(result) == []
    assert [r["reason"] for r in result["offers"]["refused"]] == ["fingerprint"]


def test_a_package_under_another_plugins_name_is_refused(two, standin):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    with stand_in_db(standin) as db:
        db.execute("UPDATE sync_plugins SET name = 'tea-pot'")
    result = b.run()
    assert offers_of(result) == []
    assert [r["reason"] for r in result["offers"]["refused"]] == ["name"]


def test_a_package_not_in_the_packs_shape_is_refused_and_leaves_nothing(two, standin):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("plugin.json", json.dumps(manifest()))
        archive.writestr("../escape.js", "1;")
    forged = buffer.getvalue()
    with stand_in_db(standin) as db:
        db.execute("UPDATE sync_plugins SET package = ?, sha256 = ?", (forged, hashlib.sha256(forged).hexdigest()))
    result = b.run()
    assert offers_of(result) == []
    assert [r["reason"] for r in result["offers"]["refused"]] == ["unpack"]
    assert list((b.folder / sync.SYNC / sync.OFFERS).iterdir()) == []
    assert not (b.folder / sync.SYNC / "escape.js").exists()


def test_a_package_holding_a_key_shape_is_refused_on_arrival(two, standin):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, data in (("app.js", f'k="{PROVIDER_KEY}"'.encode()), ("index.html", b"<p>Jam</p>"),
                           ("plugin.json", json.dumps(manifest()).encode())):
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.external_attr = 0o644 << 16
            archive.writestr(member, data)
    forged = buffer.getvalue()
    with stand_in_db(standin) as db:
        db.execute("UPDATE sync_plugins SET package = ?, sha256 = ?", (forged, hashlib.sha256(forged).hexdigest()))
    result = b.run()
    assert offers_of(result) == []
    assert [r["reason"] for r in result["offers"]["refused"]] == ["keys"]
    assert PROVIDER_KEY not in json.dumps(result)


def test_an_offer_changed_on_disk_after_it_was_read_is_refused(two):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    [card] = offers_of(b.run())
    place = b.folder / sync.SYNC / sync.OFFERS / card["offer"] / "package" / "app.js"
    place.write_text("evil();", encoding="utf-8", newline="\n")
    with pytest.raises(sync.Refused) as caught:
        sync.look(b.store, b.folder, card["offer"])
    assert caught.value.reason == "changed"
    assert b.installed() == []


@pytest.mark.parametrize("offer", ["../x", "", None, "a" * 33, "G" * 32], ids=["dots", "empty", "none", "long", "upper"])
def test_an_offer_token_that_is_not_one_is_refused(two, offer):
    _, b = two
    with pytest.raises(sync.Refused):
        sync.look(b.store, b.folder, offer)


def test_switching_off_throws_away_the_cards_read_so_far(two):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    assert offers_of(b.run())
    sync.switch(b.store, False, folder=b.folder)
    assert sync.state(b.store, b.folder)["offers"] == []
    sync.switch(b.store, True)
    assert sync.state(b.store, b.folder)["offers"] == []



# ── the Owner's yes: stage 6's install sheet, with the true source ───────────


def _offered(a, b) -> dict:
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    [card] = offers_of(b.run())
    return card


def test_a_synced_plugin_installs_only_on_the_sheets_yes_and_shows_where_it_came_from(two):
    a, b = two
    a.own_plugin()
    card = _offered(a, b)
    sheet = sync.look(b.store, b.folder, card["offer"])
    assert (sheet["came_from"], sheet["maker"]) == ("sync", plugin_shelf.MAKER_SYNC)
    assert sheet["commit"] == card["fingerprint"]
    assert b.installed() == []  # looking installs nothing
    installed = b.shelf.install_staged(sheet["staged"], seen=sheet["fingerprint"])
    assert (installed.came_from, installed.source, installed.commit) == ("sync", "sync", card["fingerprint"])
    assert b.installed() == ["jam-jar"]
    assert sync.state(b.store, b.folder)["offers"] == []
    assert offers_of(b.run()) == []


def test_the_sheets_yes_is_held_to_what_the_sheet_showed(two):
    a, b = two
    a.own_plugin()
    card = _offered(a, b)
    sheet = sync.look(b.store, b.folder, card["offer"])
    with pytest.raises(plugin_shelf.Refused):
        b.shelf.install_staged(sheet["staged"], seen="0" * 64)
    assert b.installed() == []


def test_a_new_version_from_the_other_computer_is_an_update_from_the_same_source(two):
    a, b = two
    a.own_plugin()
    card = _offered(a, b)
    sheet = sync.look(b.store, b.folder, card["offer"])
    b.shelf.install_staged(sheet["staged"], seen=sheet["fingerprint"])
    a.own_plugin(version="1.1.0", files={"index.html": "<p>More jam</p>"})
    a.run()
    [again] = offers_of(b.run())
    update = sync.look(b.store, b.folder, again["offer"])
    assert update["update_of"] == "1.0.0"
    b.shelf.install_staged(update["staged"], seen=update["fingerprint"])
    assert b.shelf.get("jam-jar").manifest.version == "1.1.0"


def test_a_shared_plugin_shows_who_shared_it_and_keeps_that_source(clean_env, standin, tmp_path):
    hand(clean_env, release="0", url=standin.url)
    a = Computer(tmp_path / "a", standin, EMAIL)
    f = Computer(tmp_path / "f", standin, FRIEND)
    try:
        a.own_plugin()
        sync.switch(a.store, True)
        sync.switch(f.store, True)
        a.run()
        sync.share(a.store, a.account, a.folder, "jam-jar", [FRIEND])
        [card] = offers_of(f.run())
        sheet = sync.look(f.store, f.folder, card["offer"])
        assert (sheet["came_from"], sheet["maker"]) == ("shared", EMAIL)
        assert f.installed() == []
        installed = f.shelf.install_staged(sheet["staged"], seen=sheet["fingerprint"])
        assert (installed.came_from, installed.source) == ("shared", f"shared:{EMAIL}")
    finally:
        a.close()
        f.close()


def test_a_source_never_changes_on_update(clean_env, standin, tmp_path):
    hand(clean_env, release="0", url=standin.url)
    a = Computer(tmp_path / "a", standin, EMAIL)
    b = Computer(tmp_path / "b", standin, EMAIL)
    g = Computer(tmp_path / "g", standin, "giver@example.test")
    try:
        a.own_plugin()
        card = _offered(a, b)
        sheet = sync.look(b.store, b.folder, card["offer"])
        b.shelf.install_staged(sheet["staged"], seen=sheet["fingerprint"])
        g.own_plugin(version="2.0.0")
        sync.switch(g.store, True)
        g.run()
        sync.share(g.store, g.account, g.folder, "jam-jar", [EMAIL])
        [shared] = [c for c in offers_of(b.run()) if c["kind"] == "shared"]
        with pytest.raises(plugin_shelf.Refused, match="somewhere else"):
            sync.look(b.store, b.folder, shared["offer"])
        assert b.shelf.get("jam-jar").came_from == "sync"
    finally:
        for one in (a, b, g):
            one.close()


def _forge(standin, folder: Path) -> None:
    """Put a package packed from `folder` on the service in place of the synced one, under its id."""
    data = _pack(folder)
    with stand_in_db(standin) as db:
        db.execute("UPDATE sync_plugins SET name = ?, package = ?, sha256 = ?",
                   (folder.name, data, hashlib.sha256(data).hexdigest()))


def _pack(folder: Path) -> bytes:
    packed = part("secretscan").pack(folder)
    assert packed.ok
    return packed.data


def test_a_synced_plugin_with_a_first_set_id_is_refused(two, standin):
    a, b = two
    a.own_plugin()
    sync.switch(a.store, True)
    sync.switch(b.store, True)
    a.run()
    _forge(standin, make_plugin(a.root / "forged" / "timer", manifest(id="timer")))
    [card] = offers_of(b.run())
    with pytest.raises(plugin_shelf.Refused, match="kept for Joyfillia"):
        sync.look(b.store, b.folder, card["offer"])
    assert b.installed() == []


def test_no_data_is_carried_over_from_a_plugin_of_another_source(two):
    a, b = two
    made = make_plugin(b.root / "elsewhere" / "jam-jar", manifest())
    b.shelf.install(made, came_from="link", link="https://git.example.org/ana/jam-jar")
    b.store.write(lambda db: db.execute(
        "INSERT INTO plugin_data (plugin_id, workspace_id, key, value, updated_at) VALUES ('jam-jar', 0, 'k', 'v', 'a')"))
    b.shelf.remove("jam-jar", keep_data=True)
    a.own_plugin()
    card = _offered(a, b)
    sheet = sync.look(b.store, b.folder, card["offer"])
    b.shelf.install_staged(sheet["staged"], seen=sheet["fingerprint"])
    assert b.store.read("SELECT * FROM plugin_data WHERE plugin_id = 'jam-jar'") == []


@pytest.mark.parametrize("bad", [{"commit": "abc"}, {"commit": "A" * 64}, {"commit": ""}],
                         ids=["short", "upper", "empty"])
def test_the_shelf_takes_a_synced_plugin_only_with_its_fingerprint(two, tmp_path, bad):
    _, b = two
    folder = make_plugin(tmp_path / "jam-jar", manifest())
    with pytest.raises(plugin_shelf.Refused):
        b.shelf.stage(folder, **{"came_from": "sync", "commit": "a" * 64, **bad})
    with pytest.raises(plugin_shelf.Refused):
        b.shelf.stage(folder, **{"came_from": "shared", "commit": "a" * 64, "sender": EMAIL, **bad})


@pytest.mark.parametrize("sender", ["", "no-at-sign", "a@b.test, c@d.test", "a@b.test\n", "ä@b.test",
                                    "a@b.test c", "x" * 250 + "@b.test", None],
                         ids=["empty", "no-at", "two", "newline", "accent", "space", "long", "none"])
def test_the_shelf_takes_a_shared_plugin_only_with_one_plain_email(two, tmp_path, sender):
    _, b = two
    folder = make_plugin(tmp_path / "jam-jar", manifest())
    with pytest.raises(plugin_shelf.Refused):
        b.shelf.stage(folder, came_from="shared", commit="a" * 64, sender=sender)
    assert b.shelf.stage(folder, came_from="shared", commit="a" * 64, sender="Ana@Example.test")["maker"] == "ana@example.test"


def test_a_data_folder_from_before_the_sync_step_keeps_its_plugins(root, monkeypatch):
    [step] = [i for i, one in enumerate(store_part._SCHEMA) if "plugins_synced_too" in " ".join(map(str, one))]
    monkeypatch.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:step])
    old = store_part.BrainStore(root / "old")
    old.write(lambda db: db.execute(
        "INSERT INTO plugins (id, version, maker, came_from, source, manifest, installed_at, updated_at)"
        " VALUES ('timer', '1.0.0', 'A maker', 'store', 'store:x', '{}', 'a', 'b')"))
    with pytest.raises(Exception, match="CHECK"):
        old.write(lambda db: db.execute(
            "INSERT INTO plugins (id, version, maker, came_from, source, manifest, installed_at, updated_at)"
            " VALUES ('jar', '1.0.0', 'x', 'sync', 'sync', '{}', 'a', 'b')"))
    old.close()
    monkeypatch.undo()

    now = store_part.BrainStore(root / "old")
    try:
        assert now.read("SELECT id, came_from FROM plugins") == [("timer", "store")]
        for came_from, ident in (("sync", "jar"), ("shared", "pot")):
            now.write(lambda db, c=came_from, i=ident: db.execute(
                "INSERT INTO plugins (id, version, maker, came_from, source, manifest, installed_at, updated_at)"
                " VALUES (?, '1.0.0', 'x', ?, ?, '{}', 'a', 'b')", (i, c, c)))
        with pytest.raises(Exception, match="CHECK"):
            now.write(lambda db: db.execute(
                "INSERT INTO plugins (id, version, maker, came_from, source, manifest, installed_at, updated_at)"
                " VALUES ('clock', '1.0.0', 'x', 'elsewhere', 'x', '{}', 'a', 'b')"))
    finally:
        now.close()


# ── the doors ────────────────────────────────────────────────────────────────

from test_api import api, client  # the add-on's doors, as test_shelf.py reaches them

SYNC_DOORS = [("GET", "/online/sync", None), ("POST", "/online/sync/switch", {"on": True}),
              ("POST", "/online/sync/run", None),
              ("POST", "/online/sync/share", {"plugin_id": "jam-jar", "emails": [FRIEND]}),
              ("POST", "/online/sync/not-here", {"offer": "0" * 32}),
              ("POST", "/online/sync/look", {"offer": "0" * 32})]


def test_every_sync_door_is_behind_the_apps_check():
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(api.router)
    doors = {(next(iter(route.methods)), route.path): route for route in app.routes
             if getattr(route, "path", "").startswith("/online/sync")}
    assert set(doors) == {(method, path) for method, path, _ in SYNC_DOORS}
    for route in doors.values():
        assert any(dep.call is api._from_the_app for dep in route.dependant.dependencies), route.path


@pytest.mark.parametrize("method, path, body", SYNC_DOORS, ids=[f"{m} {p.split('/')[-1]}" for m, p, _ in SYNC_DOORS])
def test_a_caller_below_medium_gets_403_from_each_sync_door(client, monkeypatch, method, path, body):
    monkeypatch.setattr(api, "_below_medium", lambda scope: True)

    answered = client.request(method, path, json=body)

    assert answered.status_code == 403 and answered.json()["detail"] == api.ONLY_FROM_THE_APP


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' integrity levels: a Low caller exists only there")
@pytest.mark.parametrize("method, path, body", SYNC_DOORS, ids=[f"{m} {p.split('/')[-1]}" for m, p, _ in SYNC_DOORS])
def test_a_low_caller_on_windows_gets_403_from_each_sync_door(root, monkeypatch, method, path, body):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api._part("low"), "caller_level", lambda client, server: 0x1000)  # Low
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    answered = TestClient(app, client=("127.0.0.1", 50123)).request(method, "/api/plugins/joybot" + path, json=body)
    assert answered.status_code == 403


def test_the_doors_switch_show_and_refuse_with_the_add_ons_sentence(client, clean_env, standin):
    hand(clean_env, release="0", url=standin.url)
    assert client.get("/online/sync").json() == {"on": False, "offers": []}
    off = client.post("/online/sync/run")
    assert off.status_code == 422 and off.json()["detail"] == sync.OFF
    assert client.post("/online/sync/switch", json={"on": True}).json() == {"on": True}
    assert client.get("/online/sync").json() == {"on": True, "offers": []}
    signed_out = client.post("/online/sync/run")
    assert signed_out.status_code == 422 and signed_out.json()["detail"] == online.sentence_for("signed_out")
    assert client.post("/online/sync/switch", json={"on": "yes"}).status_code == 422
    assert client.post("/online/sync/switch", json={"on": True, "more": 1}).status_code == 422
    assert client.post("/online/sync/look", json={"offer": "../x"}).status_code == 422
    assert client.post("/online/sync/share", json={"plugin_id": "jam-jar", "emails": ["x"]}).status_code == 422
