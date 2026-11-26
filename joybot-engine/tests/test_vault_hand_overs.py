"""The Vault says where a saved login may be typed, and counts every hand-over (brief 224).

1. `for_page_field` reads the login's site from its protected file, with the value, in one read; the store's row only
   says which file. A login whose file holds no site (saved before this step) is typed nowhere until the Owner presses
   Change on it once.
2. `for_page_field`, `for_command` and `for_plugin` count their hand-over as `for_mail` does (`_handed`: name, host or
   command, to whom, day; never the value), before the value leaves, and refuse when it cannot be counted.
3. Every refusal of these three is raised from a frame that holds no value: no cause, no context.
4. One function says whether an address is on a site (`on_site`), for every hand-over that judges one.

Windows' protection at rest is stood in for as in `test_vault_mail.py`. Every value is made up when the test runs; a
failure prints where it was found, never the value.
"""

from __future__ import annotations

import ast
import json
import os
import secrets
import sqlite3
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

keys_part = part("vault_keys")
phone_part = part("phone")

vault_part = part("vault")
store_part = part("store")

SITE = "shop.example"
OWNER = "teta@shop.example"
WHEN = "2026-11-26T10:00:00+00:00"


def _scrambled(data: bytes, *, protect: bool) -> bytes:
    """The stand-in for Windows' data protection: what is on disk is not the value."""
    return bytes(byte ^ 0x5A for byte in data)


def made_up() -> str:
    return "made-up-" + secrets.token_urlsafe(18)


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(vault_part, "_crypt", _scrambled)
    monkeypatch.setattr(vault_part, "_shut", lambda folder: True)
    monkeypatch.setattr(vault_part.Vault, "_ready", lambda self: self._folder.mkdir(parents=True, exist_ok=True))
    opened = store_part.BrainStore(tmp_path / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def vault(store):
    return vault_part.Vault(store, now=lambda: WHEN)


@pytest.fixture
def shop(store) -> int:
    return store.create_workspace("Shop").id


@pytest.fixture
def password() -> str:
    return made_up()


@pytest.fixture
def login(vault, shop, password) -> str:
    vault.add("Shop admin", "login", password, host=SITE, username=OWNER)
    vault.choose(shop, ["Shop admin"])
    return "Shop admin"


def protected(store, name: str) -> tuple[Path, dict]:
    file = store.read("SELECT file FROM vault_entries WHERE name = ?", (name,))[0][0]
    place = Path(store.folder) / vault_part.FOLDER / file
    return place, json.loads(_scrambled(place.read_bytes(), protect=False))


def rewrite(store, name: str, payload: dict) -> None:
    place, _ = protected(store, name)
    place.write_bytes(_scrambled(json.dumps(payload).encode("utf-8"), protect=True))


def handed(store) -> list[tuple]:
    return store.read("SELECT name, host, handed_to, day, times FROM vault_handed ORDER BY name, host, handed_to")


def refused(call, *values: str) -> vault_part.VaultRefused | LookupError:
    """The refusal `call` raises, checked to hold no value anywhere it can be reached: its words, its arguments, its
    cause and context (none), and every frame of its traceback."""
    with pytest.raises((vault_part.VaultRefused, LookupError)) as caught:
        call()
    error = caught.value
    assert error.__cause__ is None and error.__context__ is None
    seen = {"words": str(error), "args": repr(error.args)}
    tb = error.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code is not refused.__code__:  # this helper's own frame holds the values it looks for
            seen[f"frame {tb.tb_frame.f_code.co_name}"] = repr(tb.tb_frame.f_locals)
        tb = tb.tb_next
    for value in values:
        assert sorted(where for where, text in seen.items() if value in text) == []
    return error


# ── 1. the login's site is the one in its protected file ────────────────────────────────────


def test_a_saved_login_keeps_its_site_in_its_protected_file(store, login):
    assert protected(store, login)[1]["host"] == SITE


def test_the_site_and_the_value_are_read_in_one_read(vault, shop, login, monkeypatch):
    reads = []
    real = vault_part.Vault._read
    monkeypatch.setattr(vault_part.Vault, "_read", lambda self, name, file: reads.append(file) or real(self, name, file))
    vault.for_page_field(login, shop, f"https://{SITE}/sign-in")
    assert len(reads) == 1


def test_rewriting_the_stores_row_moves_nothing(vault, store, shop, login, password):
    """The row only says which file. Its site moved to another, or its kind turned, the login is still typed only
    into its own site, and the refusal names that site, never the row's."""
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'evil.example' WHERE name = ?", (login,)))
    typed = vault.for_page_field(login, shop, f"https://{SITE}/")
    assert (typed.site, typed.username, typed.password == password) == (SITE, OWNER, True)
    error = refused(lambda: vault.for_page_field(login, shop, "https://evil.example/"), password)
    assert str(error) == f"“{login}” is typed only into https://{SITE}, so not into this page."
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'password', host = NULL WHERE name = ?",
                                      (login,)))
    refused(lambda: vault.for_command(login, shop), password)  # a login's file never goes to a command


def test_a_key_whose_row_says_login_is_typed_into_no_page(vault, store, shop):
    """A key's file holds its site since brief 215: a row turned to `login` does not make it a login."""
    key = made_up()
    vault.add("Shop key", "key", key, host=SITE)
    vault.choose(shop, ["Shop key"])
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'login' WHERE name = 'Shop key'"))
    error = refused(lambda: vault.for_page_field("Shop key", shop, f"https://{SITE}/"), key)
    assert str(error) == "“Shop key” is not a saved login."
    assert handed(store) == []


def test_a_login_whose_file_says_login_goes_to_no_plugin(vault, store, shop, login, password):
    """A login's file now holds a site too: a row turned to `key` does not make it a key for a plugin."""
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'key' WHERE name = ?", (login,)))
    error = refused(lambda: vault.for_plugin(login, shop, f"https://{SITE}/"), password)
    assert str(error) == vault_part.PLUGIN_REFUSED


def test_a_login_saved_before_is_typed_nowhere_until_the_owner_presses_change(vault, store, shop, login, password):
    _, payload = protected(store, login)
    payload.pop("host")
    rewrite(store, login, payload)  # as every login saved before this step is kept
    error = refused(lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), password)
    assert str(error) == vault_part.LOGIN_WITHOUT_SITE.format(name=login)
    assert "Change" in str(error)
    assert handed(store) == []
    vault.change(login, password, host=SITE, username=OWNER)  # the Owner's press on Change, the same site typed
    assert vault.for_page_field(login, shop, f"https://{SITE}/").password == password


# ── 2. every hand-over is counted, before the value leaves ───────────────────────────────────


def test_each_hand_over_is_counted_with_whom_it_went_to_never_the_value(vault, store, shop, login, password):
    key, secret = made_up(), made_up()
    vault.add("Shop key", "key", key, host="api.shop.example")
    vault.add("Database password", "password", secret)
    vault.choose(shop, [login, "Shop key", "Database password"])
    vault.for_page_field(login, shop, f"https://{SITE}/")
    vault.for_page_field(login, shop, f"https://{SITE}/again")
    vault.for_command("Shop key", shop)
    vault.for_command("$VAULT_DATABASE_PASSWORD", shop)
    vault.for_plugin("Shop key", shop, "https://api.shop.example/v1")
    assert handed(store) == [
        ("Database password", "VAULT_DATABASE_PASSWORD", "command", WHEN[:10], 1),
        ("Shop admin", SITE, "page", WHEN[:10], 2),
        ("Shop key", "VAULT_SHOP_KEY", "command", WHEN[:10], 1),
        ("Shop key", "api.shop.example", "plugin", WHEN[:10], 1),
    ]
    store.close()
    for path in Path(store.folder).rglob("*"):
        if path.is_file() and path.suffix != ".vault":
            text = path.read_bytes().decode("latin-1")
            assert not [one for one in (password, key, secret) if one in text], path.name


def test_a_refused_hand_over_is_not_counted(vault, store, shop, login):
    vault.add("Database password", "password", made_up())
    with pytest.raises(vault_part.VaultRefused):
        vault.for_page_field(login, shop, "https://evil.example/")
    with pytest.raises(vault_part.NotChosen):
        vault.for_command("Database password", shop)
    with pytest.raises(vault_part.VaultRefused):
        vault.for_plugin(login, shop, f"https://{SITE}/")
    assert handed(store) == []


def test_a_hand_over_that_cannot_be_counted_hands_nothing_over(vault, store, shop, login, password):
    key = made_up()
    vault.add("Shop key", "key", key, host="api.shop.example")
    vault.choose(shop, [login, "Shop key"])
    store.write(lambda db: db.execute("DROP TABLE vault_handed"))
    page = refused(lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), password)
    command = refused(lambda: vault.for_command("Shop key", shop), key)
    plugin = refused(lambda: vault.for_plugin("Shop key", shop, "https://api.shop.example/"), key)
    assert (str(page), str(command), str(plugin)) == (vault_part.NOT_COUNTED, vault_part.NOT_COUNTED,
                                                      vault_part.PLUGIN_REFUSED)


def test_a_locked_store_refuses_within_the_vaults_limit_by_its_clock(vault, store, shop, login, password, monkeypatch):
    """The clock is held: each reading moves it one second. Nothing is measured of the computer."""
    secret = made_up()
    vault.add("Database password", "password", secret)
    vault.choose(shop, [login, "Database password"])
    ticks, slept = [1000.0], []

    def clock() -> float:
        ticks[0] += 1.0
        return ticks[0]

    monkeypatch.setattr(vault_part, "_clock", clock)
    monkeypatch.setattr(vault_part, "_sleep", slept.append)
    monkeypatch.setattr(store_part, "_WRITE_WAIT_S", 0.0)
    quick = store_part.BrainStore(Path(store.folder), busy_ms=1)
    held = vault_part.Vault(quick, now=lambda: WHEN)
    other = sqlite3.connect(Path(store.folder) / store_part.STORE_FILE, timeout=0, isolation_level=None)
    other.execute("BEGIN IMMEDIATE")
    try:
        for call, value in ((lambda: held.for_page_field(login, shop, f"https://{SITE}/"), password),
                            (lambda: held.for_command("Database password", shop), secret)):
            start = ticks[0]
            assert str(refused(call, value)) == vault_part.NOT_COUNTED
            assert ticks[0] - start <= vault_part.MOST_SECONDS + 3  # waited by the Vault's clock, then refused
        assert slept
    finally:
        other.execute("ROLLBACK")
        other.close()
        quick.close()
    assert handed(store) == []


# ── 3. every refusal from a frame that holds no value ────────────────────────────────────────


def test_every_refusal_of_the_three_holds_no_value(vault, store, shop, login, password):
    key, secret = made_up(), made_up()
    vault.add("Shop key", "key", key, host="api.shop.example")
    vault.add("Database password", "password", secret)
    vault.choose(shop, [login, "Shop key", "Database password"])
    broken = made_up()
    vault.add("Broken", "login", broken, host=SITE, username=OWNER)
    vault.choose(shop, [login, "Shop key", "Database password", "Broken"])
    place, _ = protected(store, "Broken")
    place.write_bytes(_scrambled(b'{"value": "' + broken.encode() + b'", ', protect=True))  # read, then not JSON
    values = (password, key, secret, broken)
    calls = [
        lambda: vault.for_page_field(login, shop, "https://evil.example/"),
        lambda: vault.for_page_field("Shop key", shop, "https://api.shop.example/"),
        lambda: vault.for_page_field("Broken", shop, f"https://{SITE}/"),
        lambda: vault.for_command(login, shop),
        lambda: vault.for_command("Broken", shop),
        lambda: vault.for_command("Nothing like it", shop),
        lambda: vault.for_plugin("Database password", shop, "https://api.shop.example/"),
        lambda: vault.for_plugin("Shop key", shop, "https://evil.example/"),
        lambda: vault.for_plugin("Broken", shop, f"https://{SITE}/"),
    ]
    for call in calls:
        refused(call, *values)
    store.write(lambda db: db.execute("DROP TABLE vault_handed"))  # the value was read when the count fails
    for call in (lambda: vault.for_page_field(login, shop, f"https://{SITE}/"),
                 lambda: vault.for_command("Database password", shop),
                 lambda: vault.for_plugin("Shop key", shop, "https://api.shop.example/")):
        refused(call, *values)


def test_the_existing_refusals_keep_their_words_and_kinds(vault, store, shop, login, password):
    vault.add("Database password", "password", made_up())
    other = store.create_workspace("Other").id
    not_chosen = refused(lambda: vault.for_command("Database password", shop), password)
    assert isinstance(not_chosen, vault_part.NotChosen) and not_chosen.chosen == [login]
    assert str(refused(lambda: vault.for_command(login, shop), password)) == (
        f"“{login}” is a saved login: it is typed into its site's page, never given to a command.")
    assert isinstance(refused(lambda: vault.for_page_field(login, other, f"https://{SITE}/")), vault_part.NotChosen)
    vault.choose(shop, [login, "Database password"])
    assert str(refused(lambda: vault.for_page_field("Database password", shop, f"https://{SITE}/"))) == (
        "“Database password” is not a saved login.")
    assert isinstance(refused(lambda: vault.for_command(login, 999)), LookupError)


# ── 4. one function says whether an address is on a site ─────────────────────────────────────


def _method(tree: ast.Module, name: str) -> ast.FunctionDef:
    return next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name)


def test_every_hand_over_that_judges_a_site_asks_on_site_and_compares_no_host_itself():
    tree = ast.parse((ADDON_DIR / "vault.py").read_text(encoding="utf-8"))
    judges = ("_page_site", "_whole_host", "_site_in", "_marked", "_host_of", "checked_host")
    for name in ("for_mail", "for_page_field", "for_plugin"):
        method = _method(tree, name)
        called = {node.func.id for node in ast.walk(method) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Name)}
        assert "on_site" in called, name
        for node in ast.walk(method):
            if isinstance(node, ast.Compare):
                inside = {one.func.id for one in ast.walk(node) if isinstance(one, ast.Call)
                          and isinstance(one.func, ast.Name)}
                assert not inside & set(judges), (name, ast.unparse(node))
    for helper in ("on_site", "_page_site", "_whole_host", "_site_in"):
        assert ast.get_docstring(_method(tree, helper)), helper


@pytest.mark.parametrize(("host", "site", "on"), [
    (SITE, SITE, True), ("SHOP.example", SITE, True), ("www.shop.example", SITE, False),
    ("shop.example.", SITE, False), ("shop.example", "SHOP.example", False), ("ſhop.example", SITE, False),
    (None, SITE, False), (SITE, None, False), ("", "", False)],
    ids=["the site", "upper case asked", "a name under it", "a dot at the end", "a kept site not as kept",
         "a sign that lower case turns plain", "nothing asked", "no site kept", "both empty"])
def test_on_site_is_the_site_itself_as_kept(host, site, on):
    assert vault_part.on_site(host, site) is on


def test_a_fault_with_no_sentence_of_its_own_is_said_in_the_vaults_words(vault, shop, login, password, monkeypatch):
    """A fault inside a hand-over whose words could hold the value is never said: `NOT_HANDED` instead."""

    def broken(_page: object) -> str:
        raise ValueError(f"cannot read {password}")

    monkeypatch.setattr(vault_part, "_page_site", broken)
    assert str(refused(lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), password)) == \
        vault_part.NOT_HANDED


# ── send-back 1: the page, Change and the engine's secret source read the file too ───────────


def press():
    """The Owner's press as the Vault page's door will hand it over: nothing in the add-on makes one."""
    return object.__new__(vault_part.OwnerPress)


def shown(vault) -> dict[str, tuple[str, str | None]]:
    """What the Vault's page lists, and what its Change form starts from: each entry's kind and site."""
    return {one.name: (one.kind, one.host) for one in vault.entries_shown()}


def test_every_entry_keeps_its_kind_in_its_protected_file(vault, store, login):
    vault.add("Shop key", "key", made_up(), host="api.shop.example")
    vault.add("Database password", "password", made_up())
    assert {name: protected(store, name)[1]["kind"] for name in (login, "Shop key", "Database password")} == {
        login: "login", "Shop key": "key", "Database password": "password"}


def test_the_page_and_the_change_form_start_from_the_file_whatever_the_row_says(vault, store, login):
    vault.add("Shop key", "key", made_up(), host="api.shop.example")
    vault.add("Database password", "password", made_up())
    before = shown(vault)
    assert before == {login: ("login", SITE), "Shop key": ("key", "api.shop.example"),
                      "Database password": ("password", None)}
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'evil.example'"))
    assert shown(vault) == before
    store.write(lambda db: (db.execute("UPDATE vault_entries SET kind = 'key' WHERE name = ?", (login,)),
                            db.execute("UPDATE vault_entries SET kind = 'login' WHERE name = 'Shop key'")))
    assert shown(vault) == before


def test_a_login_saved_before_shows_no_site_so_the_form_starts_empty(vault, store, login):
    _, payload = protected(store, login)
    payload.pop("host")
    payload.pop("kind", None)
    rewrite(store, login, payload)
    assert shown(vault)[login] == ("login", None)


def test_change_keeps_yeses_and_the_mail_mark_only_for_the_site_in_the_file(vault, store, login, password):
    vault.keep_yes(login, "teta")
    vault.mark_for_mail(login, ["imap.shop.example"], press=press())
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'new.example' WHERE name = ?", (login,)))
    vault.change(login, password, host="new.example", username=OWNER)  # the row said so beforehand: no matter
    assert vault.has_yes(login, "teta") is False
    assert "mail" not in protected(store, login)[1]
    assert protected(store, login)[1]["host"] == "new.example"


def test_change_on_the_same_site_in_the_file_keeps_them(vault, store, login, password):
    vault.keep_yes(login, "teta")
    vault.mark_for_mail(login, ["imap.shop.example"], press=press())
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'other.example' WHERE name = ?", (login,)))
    vault.change(login, made_up(), host=SITE, username=OWNER)  # the row moved away; the file's site is the same
    assert vault.has_yes(login, "teta") is True
    assert protected(store, login)[1]["mail"] == ["imap.shop.example"]


def test_change_of_a_login_saved_before_asks_its_yeses_again(vault, store, login, password):
    """Its file holds no site to compare with: the first Change counts as a new site."""
    vault.keep_yes(login, "teta")
    _, payload = protected(store, login)
    payload.pop("host")
    rewrite(store, login, payload)
    vault.change(login, password, host=SITE, username=OWNER)
    assert vault.has_yes(login, "teta") is False


def test_change_takes_the_kind_from_the_file(vault, store, login, password):
    """A login's row turned to `key`: the Owner's Change still keeps a login, as his page showed it."""
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'key', host = NULL WHERE name = ?", (login,)))
    vault.change(login, password, host=SITE, username=OWNER)
    assert protected(store, login)[1]["kind"] == "login"
    assert vault.entry(login).kind == "login"


def test_the_secret_source_takes_the_kind_from_the_file(vault, store, login, password):
    secret = made_up()
    vault.add("Database password", "password", secret)
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'key'"))
    refused(lambda: vault.for_secret_source(login), password)
    refused(lambda: vault.for_secret_source("Database password"), secret)
    assert handed(store) == []


def test_the_secret_source_is_counted_before_the_value_leaves(vault, store):
    key = made_up()
    vault.add("Engine key", "key", key)
    assert vault.for_secret_source("Engine key") == key
    assert handed(store) == [("Engine key", "VAULT_ENGINE_KEY", "secret source", WHEN[:10], 1)]
    store.write(lambda db: db.execute("DROP TABLE vault_handed"))
    assert str(refused(lambda: vault.for_secret_source("Engine key"), key)) == vault_part.NOT_COUNTED


def test_the_secret_source_refuses_fresh_and_keeps_its_kinds(vault, store, monkeypatch):
    key = made_up()
    vault.add("Engine key", "key", key)
    place, _ = protected(store, "Engine key")
    place.write_bytes(_scrambled(b'{"value": "' + key.encode() + b'", ', protect=True))  # read, then not JSON
    assert str(refused(lambda: vault.for_secret_source("Engine key"), key)) == vault_part.UNREADABLE.format(
        name="Engine key")
    assert isinstance(refused(lambda: vault.for_secret_source("Nothing like it")), LookupError)  # `phone.token`
    monkeypatch.setattr(vault_part, "_shut", lambda folder: False)
    assert isinstance(refused(lambda: vault.for_secret_source("Engine key"), key), vault_part.NotSafe)


def test_a_key_saved_before_still_reaches_the_secret_source(vault, store):
    """A file of before this step holds no kind: a key with no site and a password look alike in it, so the row
    says which of the two (never a login: that file holds a sign-in name)."""
    key = made_up()
    vault.add("Engine key", "key", key)
    _, payload = protected(store, "Engine key")
    payload.pop("kind")
    rewrite(store, "Engine key", payload)
    assert vault.for_secret_source("Engine key") == key


def test_a_commands_name_is_made_from_the_entrys_name_never_the_rows_column(vault, store, shop):
    key = made_up()
    vault.add("Shop key", "key", key)
    vault.choose(shop, ["Shop key"])
    store.write(lambda db: db.execute("UPDATE vault_entries SET command_name = 'PATH' WHERE name = 'Shop key'"))
    assert vault.for_command("Shop key", shop) == {"VAULT_SHOP_KEY": key}


def test_a_key_saved_before_with_a_site_is_a_key_whatever_the_row_says(vault, store):
    vault.add("Shop key", "key", made_up(), host="api.shop.example")
    _, payload = protected(store, "Shop key")
    payload.pop("kind")
    rewrite(store, "Shop key", payload)
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'password', host = NULL"))
    assert shown(vault)["Shop key"] == ("key", "api.shop.example")


# ── send-back 2 (review 225): the row's file is a name of the Vault's own, never a path ──────


def point_at(store, name: str, file: str) -> None:
    store.write(lambda db: db.execute("UPDATE vault_entries SET file = ? WHERE name = ?", (file, name)))


def every_file(root: Path) -> dict[str, bytes]:
    """Every file under `root` but the store's own (which a read changes), with its bytes."""
    return {str(path): path.read_bytes() for path in root.rglob("*")
            if path.is_file() and not path.name.startswith(store_part.STORE_FILE)}


def refused_change(vault, name: str, value: str, **given) -> str:
    """`change`'s refusal words: the value the Owner typed is in `change`'s own arguments, never in its words."""
    with pytest.raises(vault_part.VaultRefused) as caught:
        vault.change(name, value, **given)
    assert value not in str(caught.value) and value not in repr(caught.value.args)
    return str(caught.value)


def forged(store, where: Path, payload: dict) -> None:
    """A file an Agent made outside the Vault's folder, as `add` would write one."""
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_bytes(_scrambled(json.dumps(payload).encode("utf-8"), protect=True))


HEX = "0123456789abcdef" * 2


def test_a_row_pointed_at_a_file_outside_is_read_by_nothing(vault, store, shop, login, password, tmp_path):
    """Review 225, finding 1 (a): the page shows nothing of the forged file, and no hand-over gives its value."""
    outside = tmp_path / "agents-folder" / f"{HEX}.vault"
    agents = made_up()
    forged(store, outside, {"value": agents, "kind": "login", "username": OWNER, "host": "evil.example",
                            "mail": ["imap.evil.example"]})
    point_at(store, login, f"../../agents-folder/{HEX}.vault")
    assert shown(vault)[login] == ("login", None)
    error = refused(lambda: vault.for_page_field(login, shop, "https://evil.example/"), agents, password)
    assert str(error) == vault_part.FILE_NOT_OWN.format(name=login)
    with pytest.raises(vault_part.VaultRefused):
        vault.for_mail(login, "imap.evil.example")
    assert handed(store) == []


def test_change_writes_nothing_where_the_row_points_outside(vault, store, login, tmp_path):
    """Finding 1 (b): with or without a forged file there, the Owner's next value is kept nowhere outside."""
    outside = tmp_path / "agents-folder" / f"{HEX}.vault"
    point_at(store, login, f"../../agents-folder/{HEX}.vault")
    before = every_file(tmp_path)
    new = made_up()
    assert refused_change(vault, login, new, host=SITE, username=OWNER) == vault_part.FILE_NOT_OWN.format(name=login)
    assert not outside.exists()
    forged(store, outside, {"value": made_up(), "kind": "login", "username": OWNER, "host": SITE})
    before = every_file(tmp_path)
    refused_change(vault, login, new, host=SITE, username=OWNER)
    assert every_file(tmp_path) == before


def test_remove_deletes_no_file_the_row_names_outside(vault, store, login, tmp_path):
    """Finding 1 (c): Remove forgets the entry and deletes nothing outside the Vault's folder."""
    precious = tmp_path / "agents-folder" / "notes.txt"
    precious.parent.mkdir(parents=True)
    precious.write_text("the Owner's notes", encoding="utf-8")
    point_at(store, login, "../../agents-folder/notes.txt")
    vault.remove(login)
    assert precious.read_text(encoding="utf-8") == "the Owner's notes"
    assert vault.entries() == []


SPELLINGS = [
    (f"../{HEX}.vault", "a folder above"), (f"sub/{HEX}.vault", "a folder below"), (f"sub\\{HEX}.vault", "a backslash"),
    (f"/tmp/{HEX}.vault", "a whole path"), (f"C:\\Users\\x\\{HEX}.vault", "a Windows path"),
    (f"\\\\host\\share\\{HEX}.vault", "a share"), (f"{HEX.upper()}.vault", "upper case"),
    (f"{HEX}.VAULT", "an upper-case ending"), (f"{HEX}.vault.", "a dot at the end"), (f"{HEX}.vault ", "a space"),
    (f"{HEX}.vault::$DATA", "a stream"), (f"{HEX}.vault:hidden", "a named stream"), (f"{HEX}.vault\n", "a line break"),
    (f"{HEX[:-1]}.vault", "31 signs"), (f"{HEX}0.vault", "33 signs"), (f"{HEX}", "no ending"), ("", "nothing"),
    (f"{HEX[:-1]}g.vault", "a sign that is not hex"), (f"{HEX}.vault/", "a slash at the end"),
]


@pytest.mark.parametrize("file", [one for one, _ in SPELLINGS], ids=[why for _, why in SPELLINGS])
def test_only_the_name_add_makes_is_an_entrys_file(vault, store, shop, login, password, tmp_path, file):
    vault.add("Shop key", "key", made_up(), host="api.shop.example")
    vault.choose(shop, [login, "Shop key"])
    point_at(store, "Shop key", file)
    before = every_file(tmp_path)
    for call in (lambda: vault.for_command("Shop key", shop), lambda: vault.for_secret_source("Shop key"),
                 lambda: vault.for_plugin("Shop key", shop, "https://api.shop.example/")):
        refused(call)
    assert refused_change(vault, "Shop key", made_up()) == vault_part.FILE_NOT_OWN.format(name="Shop key")
    assert every_file(tmp_path) == before
    vault.remove("Shop key")
    assert every_file(tmp_path) == before  # nothing deleted but through a name of the Vault's own


def test_the_name_add_makes_is_an_entrys_file(vault, store, login):
    file = store.read("SELECT file FROM vault_entries WHERE name = ?", (login,))[0][0]
    assert vault_part._own_file(file) == file


def test_the_comparison_that_hands_nothing_over_has_one_caller_the_look_at_an_old_file():
    """`is_same_key` needs no count; no tool, door or hook may ask it of a value it chose: its one caller is
    `Keys.leftovers`, with a line of that Agent's old file, and the answer is only whether the line is taken out."""
    callers = []
    for path in sorted(ADDON_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for function in (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)):
            for call in (node for node in ast.walk(function) if isinstance(node, ast.Call)):
                if isinstance(call.func, ast.Attribute) and call.func.attr == "is_same_key":
                    callers.append((path.name, function.name, ast.unparse(call.args[1])))
    assert callers == [("vault_keys.py", "leftovers", "value")]
    leftovers = _method(ast.parse((ADDON_DIR / "vault_keys.py").read_text(encoding="utf-8")), "leftovers")
    loops = [node for node in ast.walk(leftovers) if isinstance(node, ast.For) and ast.unparse(node.target) ==
             "(key, value)"]
    assert [ast.unparse(loop.iter) for loop in loops] == ["lines.items()"]  # `lines = self._in_file(home)`


@pytest.mark.parametrize("given", [made_up(), "", None, 7], ids=["another key", "nothing", "none", "a number"])
def test_the_comparison_says_only_whether_a_key_is_the_one_kept(vault, store, given):
    key = made_up()
    vault.add("Engine key", "key", key)
    assert vault.is_same_key("Engine key", key) is True
    assert vault.is_same_key("Engine key", given) is False
    assert handed(store) == []  # nothing handed over, so nothing counted
    guess = made_up()  # the caller's own value, which it holds anyway
    assert isinstance(refused(lambda: vault.is_same_key("Nothing like it", guess), key), LookupError)
    place, _ = protected(store, "Engine key")
    place.write_bytes(_scrambled(b'{"value": "' + key.encode() + b'", ', protect=True))  # read, then not JSON
    assert str(refused(lambda: vault.is_same_key("Engine key", guess), key)) == vault_part.UNREADABLE.format(
        name="Engine key")  # refused in the Vault's words, the kept key in no frame


# ── 1. a hand-over cannot leave uncounted ────────────────────────────────────────────────────


def test_a_count_the_store_skips_refuses_the_hand_over(vault, store, shop, login, password):
    store.write(lambda db: db.execute("CREATE TRIGGER skip BEFORE INSERT ON vault_handed BEGIN SELECT RAISE(IGNORE);"
                                      " END"))
    assert str(refused(lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), password)) == \
        vault_part.NOT_COUNTED
    store.write(lambda db: db.execute("CREATE TRIGGER stay BEFORE UPDATE ON vault_handed BEGIN SELECT RAISE(IGNORE);"
                                      " END"))
    store.write(lambda db: db.execute("DROP TRIGGER skip"))
    vault.for_page_field(login, shop, f"https://{SITE}/")  # the first is counted
    later = vault_part.Vault(store, now=lambda: "2026-11-26T11:00:00+00:00")
    assert str(refused(lambda: later.for_page_field(login, shop, f"https://{SITE}/"), password)) == \
        vault_part.NOT_COUNTED  # the second would leave its count unchanged


def test_rows_dated_ahead_do_not_prune_the_hand_over_just_counted(vault, store, shop, login, monkeypatch):
    monkeypatch.setattr(vault_part, "MOST_HANDED_ROWS", 3)
    for day in range(1, 4):
        store.write(lambda db, day=day: db.execute(
            "INSERT INTO vault_handed (name, host, handed_to, day, times, last_at) VALUES ('x', 'x', 'x', ?, 1, ?)",
            (f"2099-01-0{day}", f"2099-01-0{day}T00:00:00+00:00")))
    vault.for_page_field(login, shop, f"https://{SITE}/")
    rows = handed(store)
    assert ("Shop admin", SITE, "page", WHEN[:10], 1) in rows and len(rows) == 3


def test_the_record_keeps_the_rows_written_last_not_the_days_furthest_ahead(vault, store, shop, login, monkeypatch):
    monkeypatch.setattr(vault_part, "MOST_HANDED_ROWS", 3)
    for day in ("2099-01-09", "2099-01-08", "2099-01-07"):  # written in this order: the furthest ahead first
        store.write(lambda db, day=day: db.execute(
            "INSERT INTO vault_handed (name, host, handed_to, day, times, last_at) VALUES (?, 'x', 'x', ?, 1, ?)",
            (day, day, f"{day}T00:00:00+00:00")))
    vault.for_page_field(login, shop, f"https://{SITE}/")
    assert handed(store) == [("2099-01-07", "x", "x", "2099-01-07", 1), ("2099-01-08", "x", "x", "2099-01-08", 1),
                             ("Shop admin", SITE, "page", WHEN[:10], 1)]  # the first written goes, not the latest day


# ── 2. a store held by another writer: its own sentence, and it clears by itself ─────────────


def holding(store):
    other = sqlite3.connect(Path(store.folder) / store_part.STORE_FILE, timeout=0, isolation_level=None)
    other.execute("BEGIN IMMEDIATE")
    return other


@pytest.fixture
def quick_clock(monkeypatch):
    ticks = [1000.0]

    def clock() -> float:
        ticks[0] += 1.0
        return ticks[0]

    monkeypatch.setattr(vault_part, "_clock", clock)
    monkeypatch.setattr(vault_part, "_sleep", lambda wait: None)
    monkeypatch.setattr(store_part, "_WRITE_WAIT_S", 0.0)


def test_a_held_store_says_so_and_hands_over_again_once_free(store, quick_clock):
    key = made_up()
    vault_part.Vault(store).add("Engine key", "key", key)
    quick = store_part.BrainStore(Path(store.folder), busy_ms=1)
    vault = vault_part.Vault(quick, now=lambda: WHEN)
    other = holding(store)
    try:
        error = refused(lambda: vault.for_secret_source("Engine key"), key)
        assert isinstance(error, vault_part.NotCounted) and str(error) == vault_part.NOT_COUNTED
    finally:
        other.execute("ROLLBACK")
        other.close()
    try:
        assert vault.for_secret_source("Engine key") == key  # the same Vault, no restart
    finally:
        quick.close()


def test_the_engine_is_told_the_record_could_not_be_kept_not_to_use_change(store, tmp_path, monkeypatch):
    def not_counted(self, name):
        raise vault_part.NotCounted(vault_part.NOT_COUNTED)

    name = keys_part.entry_name(keys_part.COMPANY, keys_part.KEY_NAMES[0])
    vault_part.Vault(store).add(name, "key", made_up())
    monkeypatch.setattr(keys_part, "_agent_of", lambda root, home: keys_part.COMPANY)
    monkeypatch.setattr(vault_part.Vault, "for_secret_source", not_counted)
    values, said = keys_part._for_home(tmp_path, tmp_path)
    assert values == {} and said == [vault_part.NOT_COUNTED]


def _engine_key_for_the_company(store, monkeypatch) -> tuple[str, str]:
    """One made-up key of the Company in the Vault, the Company's folder being the store's parent."""
    name = keys_part.entry_name(keys_part.COMPANY, keys_part.KEY_NAMES[0])
    key = made_up()
    vault_part.Vault(store).add(name, "key", key)
    monkeypatch.setattr(keys_part, "_agent_of", lambda root, home: keys_part.COMPANY)
    return keys_part.KEY_NAMES[0], key


def test_a_key_refused_as_not_counted_makes_the_fetch_fail_so_the_engine_asks_again(store, monkeypatch):
    def not_counted(self, name):
        raise vault_part.NotCounted(vault_part.NOT_COUNTED)

    _env, key = _engine_key_for_the_company(store, monkeypatch)
    monkeypatch.setattr(vault_part.Vault, "for_secret_source", not_counted)
    result = keys_part.VaultSource().fetch({}, Path(store.folder).parent)
    assert not result.ok  # the engine's own failing answer: it keeps its earlier copy and does not mark the Agent
    assert (result.error, result.error_kind) == (vault_part.NOT_COUNTED, keys_part.ErrorKind.TIMEOUT)
    assert result.secrets == {} and key not in repr(result), "the key is in the failed answer"


@pytest.mark.parametrize("kind", [vault_part.Unreadable, vault_part.VaultRefused, LookupError])
def test_any_other_refusal_of_a_key_answers_as_before(store, monkeypatch, kind):
    def other(self, name):
        raise kind("made-up refusal")

    _engine_key_for_the_company(store, monkeypatch)
    monkeypatch.setattr(vault_part.Vault, "for_secret_source", other)
    result = keys_part.VaultSource().fetch({}, Path(store.folder).parent)
    assert result.ok and result.secrets == {}
    assert result.warnings == [keys_part.UNREADABLE.format(name=keys_part.entry_name(keys_part.COMPANY,
                                                                                     keys_part.KEY_NAMES[0]))]


@pytest.fixture
def engine_reads_the_vault(store, monkeypatch):
    """The engine's own registry and its own once-per-Agent reader, with only the Vault's source in them."""
    registry = pytest.importorskip("agent.secret_sources.registry")
    env_loader = pytest.importorskip("hermes_cli.env_loader")
    home = Path(store.folder).parent
    (home / "config.yaml").write_text(f"secrets:\n  {keys_part.SOURCE_NAME}:\n    enabled: true\n", encoding="utf-8")
    registry._reset_registry_for_tests()
    env_loader.reset_secret_source_cache()
    assert registry.register_source(keys_part.VaultSource())
    yield env_loader, home
    env_loader.reset_secret_source_cache()
    registry._reset_registry_for_tests()


def test_the_engine_asks_again_at_the_next_turn_after_a_count_refused(store, monkeypatch, engine_reads_the_vault):
    env_loader, home = engine_reads_the_vault
    env, key = _engine_key_for_the_company(store, monkeypatch)
    real = vault_part.Vault.for_secret_source
    held = [True]

    def held_once(self, name):
        if held[0]:
            raise vault_part.NotCounted(vault_part.NOT_COUNTED)
        return real(self, name)

    monkeypatch.setattr(vault_part.Vault, "for_secret_source", held_once)
    assert env_loader.hydrate_profile_secret_sources(home) == {}  # this turn: the store was held
    held[0] = False
    handed = env_loader.hydrate_profile_secret_sources(home) == {env: key}
    assert handed, "the engine did not ask again"  # said without the value


def test_the_engine_marks_the_agent_fetched_when_a_key_is_refused_otherwise(store, monkeypatch,
                                                                            engine_reads_the_vault):
    env_loader, home = engine_reads_the_vault
    _env, _key = _engine_key_for_the_company(store, monkeypatch)
    monkeypatch.setattr(vault_part.Vault, "for_secret_source",
                        lambda self, name: (_ for _ in ()).throw(vault_part.Unreadable("made-up refusal")))
    assert env_loader.hydrate_profile_secret_sources(home) == {}
    assert str(home.resolve()) in env_loader._APPLIED_HOMES  # as before: an unreadable file is fixed with Change


# The first Agent's folder is the home the one engine process starts on: the engine reads its keys once for the whole
# process (`_apply_external_secret_sources`), keeps a failed source's earlier writes and marks it read all the same.
# For it the source answers as before brief 227 (review 225, round 3): the keys that were read, and the warning.

MODEL_KEY, MAIL_KEY = keys_part.KEY_NAMES[0], keys_part.MAIL_KEY


@pytest.fixture
def first_agent(store, monkeypatch, engine_reads_the_vault):
    """Two made-up keys of the first Agent in the Vault, its folder the process's own home, and the engine's
    process-wide reader; `held` names the keys whose count the store refuses."""
    env_loader, home = engine_reads_the_vault
    monkeypatch.setenv("HERMES_HOME", str(home))
    for env in (MODEL_KEY, MAIL_KEY):
        monkeypatch.delenv(env, raising=False)
    monkeypatch.setattr(keys_part, "_agent_of", lambda root, home: keys_part.COMPANY)
    keys = {env: made_up() for env in (MODEL_KEY, MAIL_KEY)}
    vault = vault_part.Vault(store)
    for env, key in keys.items():
        vault.add(keys_part.entry_name(keys_part.COMPANY, env), "key", key)
    real, held = vault_part.Vault.for_secret_source, set()

    def counted_unless_held(self, name):
        if name in {keys_part.entry_name(keys_part.COMPANY, env) for env in held}:
            raise vault_part.NotCounted(vault_part.NOT_COUNTED)
        return real(self, name)

    monkeypatch.setattr(vault_part.Vault, "for_secret_source", counted_unless_held)

    def read_again():  # what the engine does at a start, and what Joyfillia's refresh asks of it after a press
        env_loader.reset_secret_source_cache(home)
        env_loader._apply_external_secret_sources(home)

    return vault, keys, held, read_again


def entry(env: str) -> str:
    return keys_part.entry_name(keys_part.COMPANY, env)


def test_at_a_first_start_a_held_key_leaves_the_first_agents_other_key_arriving(first_agent, capsys):
    _vault, keys, held, read_again = first_agent
    held.add(MAIL_KEY)
    read_again()
    arrived = os.environ.get(MODEL_KEY) == keys[MODEL_KEY]
    assert arrived, "the other key did not arrive"  # said without the value
    held_in_use = MAIL_KEY in os.environ
    assert not held_in_use, "the held key is in use"
    said = capsys.readouterr().err
    assert vault_part.NOT_COUNTED in said and keys_part.REMEDY not in said  # never "use Change" for a held store


def test_a_key_the_owner_changed_is_in_use_though_the_other_keys_count_is_held(first_agent):
    vault, _keys, held, read_again = first_agent
    read_again()
    newer = made_up()
    vault.change(entry(MODEL_KEY), newer)
    held.add(MAIL_KEY)
    read_again()
    in_use = os.environ.get(MODEL_KEY) == newer
    assert in_use, "the changed key is not the one in use"


def test_a_key_the_owner_removed_is_gone_though_the_other_keys_count_is_held(first_agent):
    vault, _keys, held, read_again = first_agent
    read_again()
    vault.remove(entry(MODEL_KEY))
    held.add(MAIL_KEY)
    read_again()
    still = MODEL_KEY in os.environ
    assert not still, "the removed key is still in use"


def test_a_held_key_answers_as_before_when_the_processs_own_home_cannot_be_told(store, monkeypatch):
    def not_counted(self, name):
        raise vault_part.NotCounted(vault_part.NOT_COUNTED)

    _engine_key_for_the_company(store, monkeypatch)
    monkeypatch.setattr(vault_part.Vault, "for_secret_source", not_counted)
    monkeypatch.setattr(keys_part, "_process_home", lambda: None)
    result = keys_part.VaultSource().fetch({}, Path(store.folder).parent)
    assert result.ok and result.secrets == {} and result.warnings == [vault_part.NOT_COUNTED]


def test_moving_a_key_while_the_record_cannot_be_kept_says_so(store, tmp_path, monkeypatch):
    def not_counted(self, name):
        raise vault_part.NotCounted(vault_part.NOT_COUNTED)

    monkeypatch.setattr(vault_part.Vault, "for_secret_source", not_counted)
    vault = vault_part.Vault(store)
    step = keys_part.Keys(store, tmp_path)._move_one(vault, keys_part.COMPANY, tmp_path, keys_part.KEY_NAMES[0],
                                                    made_up())
    assert (step.moved, step.why) == (False, vault_part.NOT_COUNTED)
    assert vault.entries() == []  # a copy not checked is not kept


def test_the_phones_token_says_the_record_could_not_be_kept(store, monkeypatch):
    def not_counted(self, name):
        raise vault_part.NotCounted(vault_part.NOT_COUNTED)

    monkeypatch.setattr(vault_part.Vault, "for_secret_source", not_counted)
    with pytest.raises(phone_part.PhoneRefused) as caught:
        phone_part.token(store)
    assert str(caught.value) == vault_part.NOT_COUNTED


# ── 4. only the Vault's own sentences are said ───────────────────────────────────────────────


@pytest.mark.parametrize("kind", [vault_part.VaultRefused, LookupError, vault_part.NotSafe])
def test_a_planted_error_of_the_vaults_kinds_is_said_in_its_general_words(vault, shop, login, password, monkeypatch,
                                                                          kind):
    def reader(self, name, file):
        raise kind(f"planted: {password}")

    monkeypatch.setattr(vault_part.Vault, "_read", reader)
    for call in (lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), lambda: vault.for_command(login, shop),
                 lambda: vault.for_secret_source(login)):
        words = str(refused(call, password))
        assert words in (vault_part.NOT_HANDED, vault_part.LOGIN_TO_COMMAND.format(name=login),
                         f"“{login}” is not a key.")
    assert str(refused(lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), password)) == \
        vault_part.NOT_HANDED


# ── 5. rules no Linux test held ──────────────────────────────────────────────────────────────


def test_no_page_field_or_command_while_low_could_read_the_vault(vault, store, shop, login, password, monkeypatch):
    secret = made_up()
    vault.add("Database password", "password", secret)
    vault.choose(shop, [login, "Database password"])
    monkeypatch.setattr(vault_part, "_shut", lambda folder: False)
    for call, value in ((lambda: vault.for_page_field(login, shop, f"https://{SITE}/"), password),
                        (lambda: vault.for_command("Database password", shop), secret)):
        error = refused(call, value)
        assert isinstance(error, vault_part.NotSafe) and str(error) == vault_part.LEFT_OPEN
    assert handed(store) == []


@pytest.mark.parametrize("kind", ["something else", None, 7])
def test_a_key_whose_file_says_a_kind_that_is_no_kind_is_not_handed_whatever_the_row_says(vault, store, kind):
    key = made_up()
    vault.add("Engine key", "key", key)
    _, payload = protected(store, "Engine key")
    payload["kind"] = kind
    rewrite(store, "Engine key", payload)
    assert str(refused(lambda: vault.for_secret_source("Engine key"), key)) == "“Engine key” is not a key."
    assert handed(store) == []


def test_a_file_whose_kind_is_no_kind_falls_to_the_row(vault, store, login):
    _, payload = protected(store, login)
    payload["kind"] = "something else"
    rewrite(store, login, payload)
    store.write(lambda db: db.execute("UPDATE vault_entries SET kind = 'password' WHERE name = ?", (login,)))
    assert shown(vault)[login] == ("password", None)
