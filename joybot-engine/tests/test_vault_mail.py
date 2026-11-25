"""The Vault hands Mail its saved login (brief 214): `Vault.for_mail(name, host)`.

The rule is the Vault's, and it is one rule with the page field's (`vault.on_site`): a saved login goes to its own
site, and for Mail to a name under it, label by label. Anything else is a `VaultRefused` that holds no value. Each
hand-over is recorded in the store (name, host, when, to whom; never the value), and the Vault's match call still
finds the value afterwards.

Windows' protection at rest is stood in for as in `test_vault_match.py`: `vault._crypt` scrambles the bytes and the
folder's label is taken as shut (`vault._shut`), so the entries are planted as rows of a real store and files in the
Vault's folder, and read through the Vault's own `_read`. The password is made up when the test runs; a failure
prints where it was found, never the value.
"""

from __future__ import annotations

import ast
import json
import re
import secrets
from pathlib import Path

import pytest
from conftest import part

vault_part = part("vault")
store_part = part("store")

ADDON = Path(vault_part.__file__).parent
SCREENS = Path(__file__).resolve().parents[2] / "apps" / "desktop" / "src" / "plugins" / "joybot"
SITE = "example.com"
PASSWORD = "made-up-" + secrets.token_urlsafe(18)
"""Made up for these tests, kept by no one. Never printed: searched for by `places_holding`."""
OWNER = f"owner@{SITE}"
WHEN = "2026-11-25T10:00:00+00:00"


def places_holding(value: str, places: dict[str, str]) -> list[str]:
    """The names of the places whose text holds `value`. Only names, so a failure prints no value."""
    return sorted(name for name, text in places.items() if value in text)


def _scrambled(data: bytes, *, protect: bool) -> bytes:
    """The stand-in for Windows' data protection: what is on disk is not the value."""
    return bytes(byte ^ 0x5A for byte in data)


def plant(store, name: str, kind: str, value: str, *, host: str | None = None, username: str | None = None) -> None:
    """An entry as `Vault.add` keeps it, without Windows: a row of the store and a scrambled file."""
    file = secrets.token_hex(16) + ".vault"
    where = Path(store.folder) / vault_part.FOLDER
    where.mkdir(parents=True, exist_ok=True)
    payload = {"value": value, **({"username": username} if username is not None else {})}
    (where / file).write_bytes(_scrambled(json.dumps(payload).encode("utf-8"), protect=True))
    store.write(lambda db: db.execute(
        "INSERT INTO vault_entries (name, command_name, kind, host, file, added_at, changed_at)"
        " VALUES (?, ?, ?, ?, ?, 'now', 'now')", (name, vault_part.command_name(name), kind, host, file)))


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(vault_part, "_crypt", _scrambled)
    monkeypatch.setattr(vault_part, "_shut", lambda folder: True)
    vault_part._ASKED.clear()
    opened = store_part.BrainStore(tmp_path / "joybot")
    yield opened
    opened.close()
    vault_part._ASKED.clear()


@pytest.fixture
def vault(store):
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER)
    return vault_part.Vault(store, now=lambda: WHEN)


def handed(store) -> list[tuple]:
    return store.read("SELECT name, host, handed_to, handed_at FROM vault_handed ORDER BY id")


# ── 1. the site rule, one table of hosts ─────────────────────────────────────────────────────

HOSTS = [
    # (host Mail asks for, handed over?, why)
    ("example.com", True, "the login's own site"),
    ("imap.example.com", True, "a mail host under the site"),
    ("smtp.mail.example.com", True, "two names under the site"),
    ("IMAP.Example.COM", True, "upper case: the same name, kept in lower case"),
    ("example.com.evil.example", False, "the site as the start of another name"),
    ("imap.example.com.evil.example", False, "a mail host as the start of another name"),
    ("evilexample.com", False, "a name that ends the same"),
    ("imap-example.com", False, "a look-alike joined with a dash"),
    ("imap.examp1e.com", False, "a look-alike in plain letters"),
    ("com", False, "the name above the site"),
    ("other.example", False, "another site"),
    ("xn--exmple-cua.com", False, "a look-alike written in coded letters (punycode)"),
    ("imap.exämple.com", False, "letters beyond A to Z"),
    ("Key.example.com", False, "a sign that lower case turns into a plain letter"),
    ("imap.example.com.", False, "a dot at the end"),
    ("imap..example.com", False, "an empty name between dots"),
    ("imap.example.com:993", False, "a host with a port"),
    ("imap.example.com:443", False, "a host with the standard port"),
    ("https://imap.example.com", False, "an address, not a host"),
    ("imap.example.com/inbox", False, "a host with a path"),
    ("owner@imap.example.com", False, "a sign-in name before the host"),
    (" imap.example.com", False, "a space before"),
    ("imap.example.com\n", False, "a line break after"),
    ("imap%2eexample.com", False, "a dot written as %2e"),
    ("93.184.216.34", False, "an address as numbers"),
    ("2130706433", False, "an address as one number"),
    ("0x7f.1", False, "an address as hex"),
    ("[::1]", False, "an IPv6 address"),
    ("1.example.com.0x7f", False, "a last part that reads as a number"),
    ("localhost", False, "this computer"),
    ("imap.localhost", False, "a name under this computer"),
    ("", False, "nothing"),
    (None, False, "not text"),
    (993, False, "a number, not text"),
]


@pytest.mark.parametrize(("host", "handed_over", "why"), HOSTS, ids=[why for _h, _o, why in HOSTS])
def test_the_saved_login_goes_only_to_its_site_or_a_name_under_it(vault, store, host, handed_over, why):
    if handed_over:
        login = vault.for_mail("Work mail", host)
        assert (login.site, login.username) == (SITE, OWNER)
        assert login.password == PASSWORD  # the value itself is compared, never printed: `repr` leaves it out
        assert handed(store) == [("Work mail", host.lower(), "mail", WHEN)]
        return
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_mail("Work mail", host)
    assert places_holding(PASSWORD, {"words": str(refused.value), "args": repr(refused.value.args)}) == []
    assert handed(store) == []


def test_a_login_saved_for_a_coded_name_goes_under_that_name_only(store):
    plant(store, "Coded mail", "login", PASSWORD, host="xn--exmple-cua.com", username=OWNER)
    vault = vault_part.Vault(store)
    assert vault.for_mail("Coded mail", "imap.xn--exmple-cua.com").site == "xn--exmple-cua.com"
    with pytest.raises(vault_part.VaultRefused):
        vault.for_mail("Coded mail", "imap.example.com")


def test_the_page_field_and_mail_ask_one_site_rule(vault, store, monkeypatch):
    """One function for both: with it saying no, neither hands anything over; the page field takes the site
    itself only, Mail the names under it too."""
    workspace = store.create_workspace("Shop").id
    vault.choose(workspace, ["Work mail"])
    assert vault.for_page_field("Work mail", workspace, "https://example.com/sign-in").site == SITE
    with pytest.raises(vault_part.VaultRefused):
        vault.for_page_field("Work mail", workspace, "https://imap.example.com/sign-in")
    assert vault.for_mail("Work mail", "imap.example.com").site == SITE
    asked = []
    monkeypatch.setattr(vault_part, "on_site", lambda host, site, *, under: asked.append(under) or False)
    with pytest.raises(vault_part.VaultRefused):
        vault.for_page_field("Work mail", workspace, "https://example.com/sign-in")
    with pytest.raises(vault_part.VaultRefused):
        vault.for_mail("Work mail", "imap.example.com")
    assert asked == [False, True]


def test_a_site_in_the_store_that_is_no_name_on_the_internet_holds_no_host(store):
    """A row whose site was changed behind the Vault's back to a bare word is no site: every name under it would
    have the password."""
    for n, (site, host) in enumerate((("com", "imap.example.com"), ("example", "imap.example"), (None, "imap.example"))):
        plant(store, f"Odd {n}", "login", PASSWORD, host=site, username=OWNER)
        with pytest.raises(vault_part.VaultRefused):
            vault_part.Vault(store).for_mail(f"Odd {n}", host)
    assert handed(store) == []


def test_only_a_saved_login_is_handed_to_mail_and_a_missing_name_is_a_refusal(vault, store):
    plant(store, "Delivery key", "key", PASSWORD, host=SITE)
    plant(store, "Database password", "password", PASSWORD)
    for name in ("Delivery key", "Database password", "Nothing like it", "", None):
        with pytest.raises(vault_part.VaultRefused) as refused:
            vault.for_mail(name, "imap.example.com")
        assert places_holding(PASSWORD, {"words": str(refused.value)}) == []
    assert handed(store) == []


def test_the_refusal_names_the_entry_and_its_site_only(vault):
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_mail("Work mail", "imap.other.example")
    assert str(refused.value) == vault_part.MAIL_ONLY_TO.format(name="Work mail", site=SITE)
    assert "other.example" not in str(refused.value)  # the host asked for is not repeated back


def test_nothing_is_handed_over_when_the_folder_can_be_read_again(vault, store, monkeypatch):
    monkeypatch.setattr(vault_part, "_shut", lambda folder: False)
    with pytest.raises(vault_part.NotSafe):
        vault.for_mail("Work mail", "imap.example.com")
    assert handed(store) == []


# ── 3. each hand-over counted and recorded, never the value ──────────────────────────────────


def test_each_hand_over_is_recorded_with_name_host_and_when_never_the_value(vault, store):
    vault.for_mail("Work mail", "imap.example.com")
    vault.for_mail("work mail", "smtp.example.com")
    assert handed(store) == [("Work mail", "imap.example.com", "mail", WHEN), ("Work mail", "smtp.example.com", "mail", WHEN)]
    assert vault.handed() == [
        {"name": "Work mail", "host": "imap.example.com", "to": "mail", "at": WHEN},
        {"name": "Work mail", "host": "smtp.example.com", "to": "mail", "at": WHEN},
    ]
    store.close()
    places = {path.name: path.read_bytes().decode("latin-1") for path in Path(store.folder).rglob("*") if path.is_file()}
    assert places_holding(PASSWORD, places) == []


def test_a_hand_over_that_cannot_be_recorded_hands_nothing_over(vault, store):
    store.write(lambda db: db.execute("DROP TABLE vault_handed"))
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_mail("Work mail", "imap.example.com")
    assert str(refused.value) == vault_part.NOT_RECORDED
    assert refused.value.__cause__ is None and refused.value.__context__ is None


def test_a_login_that_cannot_be_read_is_not_recorded(vault, store, monkeypatch):
    for file in (Path(store.folder) / vault_part.FOLDER).glob("*.vault"):
        file.write_bytes(b"not a value")
    with pytest.raises(vault_part.VaultRefused):
        vault.for_mail("Work mail", "imap.example.com")
    assert handed(store) == []


def test_the_match_call_still_finds_the_value_after_a_hand_over(vault):
    vault.for_mail("Work mail", "imap.example.com")
    text = f"a note that holds {PASSWORD} in it"
    assert [hit.name for hit in vault.match(text, caller="cloud_pack")] == ["Work mail"]


# ── 2. who may call it ───────────────────────────────────────────────────────────────────────


def test_only_mails_own_server_names_the_call():
    """No tool an Agent can call, no door of the dashboard, no hook and no screen names `for_mail`: only the
    Vault, which owns it, and Mail's server. In Mail's server only `_vault_login` asks it, and only `Mail` asks
    `_vault_login`, for the name and hosts of the account its arguments hold (no tool takes a name or a host)."""
    assert SCREENS.is_dir()
    naming = []
    for path in sorted([*ADDON.rglob("*"), *SCREENS.rglob("*")]):
        if not path.is_file() or path.suffix not in (".py", ".yaml", ".yml", ".json", ".js", ".ts", ".tsx"):
            continue
        if re.search(r"\bfor_mail\b", path.read_text(encoding="utf-8", errors="replace")):
            naming.append(path.relative_to(ADDON if ADDON in path.parents else SCREENS).as_posix())
    assert naming == ["mail_server.py", "vault.py"]

    tree = ast.parse((ADDON / "mail_server.py").read_text(encoding="utf-8"))
    asking, calling_login = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Attribute) and inner.attr == "for_mail" or \
                        isinstance(inner, ast.Constant) and inner.value == "for_mail":
                    asking.add(node.name)
                if isinstance(inner, ast.Name) and inner.id == "_vault_login":
                    calling_login.add(node.name)
    assert asking == {"_vault_login"}
    assert calling_login <= {"Mail", "__init__"}
    tools = json.loads(json.dumps(part("mail_server").TOOLS))
    fields = {field for tool in tools for field in tool["inputSchema"]["properties"]}
    assert not fields & {"login", "name", "host", "imap", "smtp", "site", "server", "account", "entry"}
