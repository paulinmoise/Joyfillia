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
import secrets
import sqlite3
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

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
    assert type(refused(lambda: vault.for_command(login, 999))) is LookupError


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
    assert type(refused(lambda: vault.for_secret_source("Nothing like it"))) is LookupError  # `phone.token` asks it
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
