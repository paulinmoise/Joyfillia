"""The Vault hands Mail its saved login (brief 214, send back 1 after review 216): `Vault.for_mail(name, host)`.

A saved login goes to Mail only for the exact mail hosts the Owner marked (the ledger's ruling of 26 November): the
mark is kept inside the entry's protected file, beside the value, and read with it in one read; the store's row only
says which file. It is set and changed by `Vault.mark_for_mail` at the Owner's press alone. Every refusal of
`for_mail` is one sentence that tells nothing of the entries. Each hand-over is counted in the store (name, host,
day, how many times, the last; never the value), within the Vault's own time limit.

Windows' protection at rest is stood in for as in `test_vault_match.py`: `vault._crypt` scrambles the bytes and the
folder's label is taken as shut (`vault._shut`, `Vault._ready`). The password is made up when the test runs; a
failure prints where it was found, never the value.
"""

from __future__ import annotations

import ast
import json
import re
import secrets
import sqlite3
from pathlib import Path

import pytest
from conftest import part

vault_part = part("vault")
store_part = part("store")

ADDON = Path(vault_part.__file__).parent
SCREENS = Path(__file__).resolve().parents[2] / "apps" / "desktop" / "src" / "plugins" / "joybot"
SITE = "example.com"
IMAP, SMTP = "imap.example.com", "smtp.example.com"
PASSWORD = "made-up-" + secrets.token_urlsafe(18)
"""Made up for these tests, kept by no one. Never printed: searched for by `places_holding`."""
OWNER = f"owner@{SITE}"
WHEN = "2026-11-26T10:00:00+00:00"


def places_holding(value: str, places: dict[str, str]) -> list[str]:
    """The names of the places whose text holds `value`. Only names, so a failure prints no value."""
    return sorted(name for name, text in places.items() if value in text)


def _scrambled(data: bytes, *, protect: bool) -> bytes:
    """The stand-in for Windows' data protection: what is on disk is not the value."""
    return bytes(byte ^ 0x5A for byte in data)


def press():
    """The Owner's press as the door on the Vault's page will hand it over. Nothing in the add-on can make one
    (`OwnerPress()` refuses); a test makes it without its `__init__`."""
    return object.__new__(vault_part.OwnerPress)


def plant(store, name: str, kind: str, value: str, *, host: str | None = None, username: str | None = None,
          mail: object = None) -> str:
    """An entry as `Vault.add` keeps it, without Windows: a row of the store and a scrambled file. `mail` puts a
    mark into the file as `mark_for_mail` writes it."""
    file = secrets.token_hex(16) + ".vault"
    where = Path(store.folder) / vault_part.FOLDER
    where.mkdir(parents=True, exist_ok=True)
    payload = {"value": value, **({"username": username} if username is not None else {}),
               **({"host": host} if kind == "login" and host else {}),  # a login's site, as `add` keeps it (brief 224)
               **({"mail": mail} if mail is not None else {})}
    (where / file).write_bytes(_scrambled(json.dumps(payload).encode("utf-8"), protect=True))
    store.write(lambda db: db.execute(
        "INSERT INTO vault_entries (name, command_name, kind, host, file, added_at, changed_at)"
        " VALUES (?, ?, ?, ?, ?, 'now', 'now')", (name, vault_part.command_name(name), kind, host, file)))
    return file


def in_file(store, name: str) -> dict:
    """What the entry's protected file holds (read through the stand-in), for asserting on the mark only."""
    file = store.read("SELECT file FROM vault_entries WHERE name = ?", (name,))[0][0]
    return json.loads(_scrambled((Path(store.folder) / vault_part.FOLDER / file).read_bytes(), protect=False))


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(vault_part, "_crypt", _scrambled)
    monkeypatch.setattr(vault_part, "_shut", lambda folder: True)
    monkeypatch.setattr(vault_part.Vault, "_ready", lambda self: self._folder.mkdir(parents=True, exist_ok=True))
    vault_part._ASKED.clear()
    opened = store_part.BrainStore(tmp_path / "joybot")
    yield opened
    opened.close()
    vault_part._ASKED.clear()


@pytest.fixture
def vault(store):
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER, mail=[IMAP, SMTP])
    return vault_part.Vault(store, now=lambda: WHEN)


def handed(store) -> list[tuple]:
    return store.read("SELECT name, host, handed_to, day, times, last_at FROM vault_handed ORDER BY name, host, day")


def refused_for_mail(vault, name, host) -> str:
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_mail(name, host)
    words = str(refused.value)
    assert places_holding(PASSWORD, {"words": words, "args": repr(refused.value.args)}) == []
    assert refused.value.__cause__ is None and refused.value.__context__ is None
    return words


# ── 1. the exact hosts the Owner marked, one table ───────────────────────────────────────────

HOSTS = [
    # (host Mail asks for, handed over?, why)
    (IMAP, True, "the marked reading host"),
    (SMTP, True, "the marked sending host"),
    ("IMAP.Example.COM", True, "upper case: the same name, kept in lower case"),
    (SITE, False, "the login's site itself, not marked"),
    ("pop.example.com", False, "a name under the site, not marked"),
    ("mail.imap.example.com", False, "a name under a marked host"),
    ("imap.example.com.evil.example", False, "a marked host as the start of another name"),
    ("evilimap.example.com", False, "a name that ends the same"),
    ("imap-example.com", False, "a look-alike joined with a dash"),
    ("xn--imap-cua.example.com", False, "a look-alike written in coded letters (punycode)"),
    ("imap.exämple.com", False, "letters beyond A to Z"),
    ("ımap.example.com", False, "a dotless i"),
    ("smtp.example.coK", False, "a sign that lower case turns into a plain letter"),
    ("imap.example.com.", False, "a dot at the end"),
    ("imap..example.com", False, "an empty name between dots"),
    ("imap.example.com:993", False, "a host with a port"),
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
    ("localhost", False, "this computer"),
    ("", False, "nothing"),
    (None, False, "not text"),
    (993, False, "a number, not text"),
]


@pytest.mark.parametrize(("host", "handed_over", "why"), HOSTS, ids=[why for _h, _o, why in HOSTS])
def test_the_saved_login_goes_only_to_a_host_the_owner_marked(vault, store, host, handed_over, why):
    if handed_over:
        login = vault.for_mail("Work mail", host)
        assert (login.site, login.username) == (host.lower(), OWNER)
        assert login.password == PASSWORD  # compared, never printed: `repr` leaves it out
        assert handed(store) == [("Work mail", host.lower(), "mail", WHEN[:10], 1, WHEN)]
        return
    assert refused_for_mail(vault, "Work mail", host) == vault_part.MAIL_REFUSED
    assert handed(store) == []


@pytest.mark.parametrize("site", ["co.uk", "example.com", "hosting.example"])
def test_a_login_not_marked_gives_nothing_to_anyone(store, site):
    """A login saved for a public ending or a shared hosting name, unmarked: no host gets it, under it or not."""
    plant(store, "Unmarked", "login", PASSWORD, host=site, username=OWNER)
    vault = vault_part.Vault(store)
    for host in (site, f"imap.{site}", f"imap.stranger.{site}"):
        assert refused_for_mail(vault, "Unmarked", host) == vault_part.MAIL_REFUSED
    assert handed(store) == []


@pytest.mark.parametrize("mark", [["imap.example.com:993"], ["93.184.216.34"], ["IMAP.example.com"],
                                  [IMAP, SMTP, "pop.example.com"], IMAP, [], [None], {"imap": IMAP}],
                         ids=["port", "numbers", "not lower case", "three", "not a list", "empty", "not text", "a map"])
def test_a_mark_in_the_file_that_is_not_one_or_two_whole_hosts_gives_nothing(store, mark):
    """A file whose mark is not what `mark_for_mail` writes (an old file, a fault) is no mark at all."""
    plant(store, "Odd mark", "login", PASSWORD, host=SITE, username=OWNER, mail=mark)
    vault = vault_part.Vault(store)
    for host in (IMAP, "imap.example.com:993", "93.184.216.34"):
        assert refused_for_mail(vault, "Odd mark", host) == vault_part.MAIL_REFUSED


def test_a_sign_that_lower_case_turns_into_a_marked_host_is_not_that_host(store):
    """The Kelvin sign lowers to a plain k: `mail.\u212aite.example` would become the marked `mail.kite.example`."""
    plant(store, "Kite mail", "login", PASSWORD, host="kite.example", username=OWNER, mail=["mail.kite.example"])
    vault = vault_part.Vault(store)
    assert refused_for_mail(vault, "Kite mail", "mail.\u212aite.example") == vault_part.MAIL_REFUSED
    assert vault.for_mail("Kite mail", "mail.kite.example").site == "mail.kite.example"
    with pytest.raises(vault_part.VaultRefused, match="mail servers"):
        vault.mark_for_mail("Kite mail", ["mail.\u212aite.example"], press=press())


# ── 3. the mark and the value from one read of the protected file; nothing from the row ──────


def test_the_stores_row_judges_nothing(vault, store):
    """The row only says which file. Its host, its kind or its file moved to another entry's file changes nothing:
    the value goes only where the mark in its own file says."""
    plant(store, "Shop login", "login", "made-up-other-" + secrets.token_urlsafe(8), host="shop.example",
          username="teta")
    store.write(lambda db: db.execute("UPDATE vault_entries SET host = 'evil.example', kind = 'key' WHERE name = ?",
                                      ("Work mail",)))
    assert vault.for_mail("Work mail", IMAP).password == PASSWORD
    assert refused_for_mail(vault, "Work mail", "imap.evil.example") == vault_part.MAIL_REFUSED
    shop_file = store.read("SELECT file FROM vault_entries WHERE name = 'Shop login'")[0][0]
    store.write(lambda db: (db.execute("DELETE FROM vault_entries WHERE name = 'Shop login'"),
                            db.execute("UPDATE vault_entries SET file = ? WHERE name = 'Work mail'", (shop_file,))))
    assert refused_for_mail(vault, "Work mail", IMAP) == vault_part.MAIL_REFUSED  # that file holds no mark


@pytest.mark.parametrize(("page", "typed"), [("https://example.com/sign-in", True), ("https://EXAMPLE.com/", True),
                                             ("https://www.example.com/", False), ("https://imap.example.com/", False),
                                             ("https://example.com.evil.example/", False),
                                             ("https://example.com:8443/", False), ("http://example.com/", False)],
                         ids=["the site", "upper case", "a name under it", "a marked mail host", "a longer name",
                              "another port", "plain http"])
def test_the_page_field_types_a_login_into_its_own_site_only(vault, store, page, typed):
    """The page field's rule (`on_site`), here where Windows is stood in: the site itself, never a name under it,
    not even a host marked for Mail."""
    shop = store.create_workspace("Shop").id
    vault.choose(shop, ["Work mail"])
    if typed:
        login = vault.for_page_field("Work mail", shop, page)
        assert (login.site, login.username) == (SITE, OWNER)
        return
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_page_field("Work mail", shop, page)
    assert places_holding(PASSWORD, {"words": str(refused.value)}) == []


def test_the_mark_and_the_value_are_read_in_one_read(vault, monkeypatch):
    reads = []
    real = vault_part.Vault._read
    monkeypatch.setattr(vault_part.Vault, "_read", lambda self, name, file: reads.append(file) or real(self, name, file))
    vault.for_mail("Work mail", IMAP)
    assert len(reads) == 1


# ── 4. one sentence for every refusal ────────────────────────────────────────────────────────


def test_every_refusal_is_one_sentence_that_tells_nothing_of_the_entries(vault, store):
    plant(store, "Delivery key", "key", PASSWORD, host=SITE, mail=[IMAP])
    plant(store, "Database password", "password", PASSWORD, mail=[IMAP])
    plant(store, "Unmarked", "login", PASSWORD, host=SITE, username=OWNER)
    broken = plant(store, "Broken", "login", PASSWORD, host=SITE, username=OWNER, mail=[IMAP])
    (Path(store.folder) / vault_part.FOLDER / broken).write_bytes(b"not a value")
    said = {refused_for_mail(vault, name, host) for name, host in [
        ("Nothing like it", IMAP), ("", IMAP), (None, IMAP), ("Delivery key", IMAP), ("Database password", IMAP),
        ("Unmarked", IMAP), ("Broken", IMAP), ("Work mail", "imap.other.example"), ("VAULT_WORK_MAIL", "x.example"),
        ("work mail", "pop.example.com")]}
    assert said == {vault_part.MAIL_REFUSED}
    assert not re.search(r"Work mail|Unmarked|Delivery|Database|Broken|example", vault_part.MAIL_REFUSED,
                         re.IGNORECASE)  # no name, site or host: the same words whatever exists
    assert handed(store) == []


def test_nothing_is_handed_over_when_the_folder_can_be_read_again(vault, store, monkeypatch):
    monkeypatch.setattr(vault_part, "_shut", lambda folder: False)
    with pytest.raises(vault_part.NotSafe):
        vault.for_mail("Work mail", IMAP)
    assert handed(store) == []


# ── 2. the door for the mark: the Owner's press alone ────────────────────────────────────────


def test_the_owners_press_marks_a_login_for_mail_inside_its_protected_file(store):
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER)
    vault = vault_part.Vault(store)
    vault.mark_for_mail("Work mail", ["IMAP.example.com", SMTP], press=press())
    assert in_file(store, "Work mail")["mail"] == [IMAP, SMTP]
    assert in_file(store, "Work mail")["value"] == PASSWORD and in_file(store, "Work mail")["username"] == OWNER
    rows = repr([store.read(f"SELECT * FROM {table}") for (table,) in store.read(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")])
    assert IMAP not in rows and SMTP not in rows  # the mark is in the file, not the store
    assert vault.for_mail("Work mail", SMTP).username == OWNER
    vault.mark_for_mail("Work mail", [IMAP], press=press())  # changed: the sending host is no longer marked
    assert refused_for_mail(vault, "Work mail", SMTP) == vault_part.MAIL_REFUSED
    vault.mark_for_mail("Work mail", [], press=press())  # taken off
    assert "mail" not in in_file(store, "Work mail")
    assert refused_for_mail(vault, "Work mail", IMAP) == vault_part.MAIL_REFUSED


@pytest.mark.parametrize("given", [None, object(), "owner", True, vault_part.OwnerPress,
                                   type("Press", (vault_part.OwnerPress,), {"__init__": lambda self: None})()],
                         ids=["none", "object", "word", "true", "the class", "a kind of press made elsewhere"])
def test_without_the_owners_press_nothing_is_marked(store, given):
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER)
    vault = vault_part.Vault(store)
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.mark_for_mail("Work mail", [IMAP], press=given)
    assert str(refused.value) == vault_part.NO_PRESS
    assert "mail" not in in_file(store, "Work mail")
    with pytest.raises(TypeError):
        vault.mark_for_mail("Work mail", [IMAP])
    with pytest.raises(vault_part.VaultRefused):
        vault_part.OwnerPress()


@pytest.mark.parametrize("hosts", [["imap.example.com:993"], ["93.184.216.34"], ["localhost"], ["imap.example.com."],
                                   ["https://imap.example.com"], ["imap.exämple.com"], [IMAP, SMTP, "pop.example.com"],
                                   IMAP, [None], None],
                         ids=["port", "numbers", "this computer", "final dot", "address", "foreign letters", "three",
                              "not a list", "not text", "nothing"])
def test_the_mark_is_one_or_two_whole_mail_hosts(store, hosts):
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER)
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault_part.Vault(store).mark_for_mail("Work mail", hosts, press=press())
    assert str(refused.value) == vault_part.MAIL_HOSTS
    assert "mail" not in in_file(store, "Work mail")


def test_only_a_saved_login_is_marked(store):
    plant(store, "Delivery key", "key", PASSWORD, host=SITE)
    plant(store, "Database password", "password", PASSWORD)
    for name in ("Delivery key", "Database password"):
        with pytest.raises(vault_part.VaultRefused, match="is not a saved login"):
            vault_part.Vault(store).mark_for_mail(name, [IMAP], press=press())
        assert "mail" not in in_file(store, name)


def test_a_change_of_the_password_keeps_the_mark_and_cannot_set_one(vault, store):
    """`change` (the screen's door, at Medium) carries the Owner's mark over as it is; it takes no mark of its own."""
    vault.change("Work mail", "made-up-new-" + secrets.token_urlsafe(8), host=SITE, username=OWNER)
    assert in_file(store, "Work mail")["mail"] == [IMAP, SMTP]
    plant(store, "Unmarked", "login", PASSWORD, host=SITE, username=OWNER)
    with pytest.raises(TypeError):
        vault.change("Unmarked", PASSWORD, host=SITE, username=OWNER, mail=[IMAP])
    vault.change("Unmarked", PASSWORD, host=SITE, username=OWNER)
    assert "mail" not in in_file(store, "Unmarked")


@pytest.mark.parametrize(("site", "username"), [("other.example", OWNER), (SITE, "someone@example.com"),
                                               ("other.example", "someone@example.com")],
                         ids=["another site", "another sign-in name", "both"])
def test_a_change_of_site_or_sign_in_name_takes_the_mark_off(vault, store, site, username):
    """Review 216, round 2: the mark was the Owner's for that site and that sign-in; another one is marked again."""
    vault.change("Work mail", PASSWORD, host=site, username=username)
    assert "mail" not in in_file(store, "Work mail")
    assert refused_for_mail(vault, "Work mail", IMAP) == vault_part.MAIL_REFUSED


def test_an_agents_tool_cannot_reach_the_file_that_holds_the_mark(vault, store):
    """No tool names `mark_for_mail` (below), and a tool that writes the protected file itself is refused by the
    guard's Vault rule, however the path is spelled."""
    file = store.read("SELECT file FROM vault_entries WHERE name = 'Work mail'")[0][0]
    path = Path(store.folder) / vault_part.FOLDER / file
    data_folder = Path(store.folder).parent
    for tool, args in [("write_file", {"path": str(path), "content": "{}"}),
                       ("patch", {"path": str(path), "old_string": "a", "new_string": "b"}),
                       ("terminal", {"command": f"copy other.vault \"{path}\""})]:
        assert vault_part.tool_refusal(tool, args, data_folder=data_folder) == vault_part.KEPT_OUT


def test_no_tool_door_hook_or_screen_names_the_vaults_mail_calls():
    """Only the Vault names `mark_for_mail`; only the Vault and Mail's server name `for_mail`. In Mail's server only
    `_vault_login` asks it, only `Mail` asks `_vault_login`, for the name and hosts its own arguments hold (no tool
    takes a name or a host). The screen's doors (`dashboard/vault_api.py`) take no mark: a test there says so."""
    assert SCREENS.is_dir()
    naming: dict[str, list[str]] = {"for_mail": [], "mark_for_mail": []}
    for path in sorted([*ADDON.rglob("*"), *SCREENS.rglob("*")]):
        if not path.is_file() or path.suffix not in (".py", ".yaml", ".yml", ".json", ".js", ".ts", ".tsx"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        where = path.relative_to(ADDON if ADDON in path.parents else SCREENS).as_posix()
        for call, found in naming.items():
            if re.search(rf"\b{call}\b", text):  # `_` is a letter to `\b`: `mark_for_mail` is not `for_mail`
                found.append(where)
    assert naming == {"for_mail": ["mail_server.py", "vault.py"], "mark_for_mail": ["vault.py"]}

    tree = ast.parse((ADDON / "mail_server.py").read_text(encoding="utf-8"))
    asking, calling_login = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Attribute) and inner.attr == "for_mail":
                    asking.add(node.name)
                if isinstance(inner, ast.Name) and inner.id == "_vault_login":
                    calling_login.add(node.name)
    assert asking == {"_vault_login"}
    assert calling_login <= {"Mail", "__init__"}
    fields = {field for tool in part("mail_server").TOOLS for field in tool["inputSchema"]["properties"]}
    assert not fields & {"login", "name", "host", "imap", "smtp", "site", "server", "account", "entry", "mail"}


# ── 6. the record: counted per name, host and day, bounded, never the value ──────────────────


def test_each_hand_over_is_counted_per_name_host_and_day_never_the_value(store):
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER, mail=[IMAP, SMTP])
    now = ["2026-11-26T10:00:00+00:00"]
    vault = vault_part.Vault(store, now=lambda: now[0])
    vault.for_mail("Work mail", IMAP)
    now[0] = "2026-11-26T10:05:00+00:00"
    vault.for_mail("work mail", IMAP)
    vault.for_mail("Work mail", SMTP)
    now[0] = "2026-11-27T09:00:00+00:00"
    vault.for_mail("Work mail", IMAP)
    assert handed(store) == [
        ("Work mail", IMAP, "mail", "2026-11-26", 2, "2026-11-26T10:05:00+00:00"),
        ("Work mail", IMAP, "mail", "2026-11-27", 1, "2026-11-27T09:00:00+00:00"),
        ("Work mail", SMTP, "mail", "2026-11-26", 1, "2026-11-26T10:05:00+00:00"),
    ]
    assert vault.handed()[0] == {"name": "Work mail", "host": IMAP, "to": "mail", "day": "2026-11-27", "times": 1,
                                 "last": "2026-11-27T09:00:00+00:00"}  # the newest first
    store.close()
    places = {path.name: path.read_bytes().decode("latin-1") for path in Path(store.folder).rglob("*") if path.is_file()
              and path.suffix != ".vault"}
    assert places_holding(PASSWORD, places) == []


def test_the_record_keeps_the_newest_rows_only(store, monkeypatch):
    monkeypatch.setattr(vault_part, "MOST_HANDED_ROWS", 3)
    plant(store, "Work mail", "login", PASSWORD, host=SITE, username=OWNER, mail=[IMAP])
    for day in range(1, 7):
        vault_part.Vault(store, now=lambda day=day: f"2026-11-{day:02d}T08:00:00+00:00").for_mail("Work mail", IMAP)
    assert [row[3] for row in handed(store)] == ["2026-11-04", "2026-11-05", "2026-11-06"]
    assert vault_part.MOST_HANDED_ROWS == 3 and REAL_MOST_HANDED_ROWS == 1_000


REAL_MOST_HANDED_ROWS = vault_part.MOST_HANDED_ROWS


def test_a_hand_over_that_cannot_be_counted_hands_nothing_over(vault, store):
    store.write(lambda db: db.execute("DROP TABLE vault_handed"))
    assert refused_for_mail(vault, "Work mail", IMAP) == vault_part.MAIL_REFUSED


# ── 5. a locked store: answered within the Vault's own limit, by its clock ───────────────────


def test_a_locked_store_is_answered_within_the_vaults_limit_by_its_clock(vault, store, monkeypatch):
    """Another writer holds the store. The hand-over asks again until `MOST_SECONDS` by the Vault's clock (held
    here: each reading moves it one second) and then refuses, without waiting inside SQLite. The Vault reads through
    a store whose own wait is 1 ms and whose pause between tries is none, so a hand-over that waited the store's way
    instead of the Vault's fails here at once rather than after the store's 40 seconds."""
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
        assert refused_for_mail(held, "Work mail", IMAP) == vault_part.MAIL_REFUSED
        assert slept and len(slept) <= vault_part.MOST_SECONDS + 1  # waited by the Vault's clock, not SQLite's
        assert ticks[0] - 1000.0 <= vault_part.MOST_SECONDS + 3
    finally:
        other.execute("ROLLBACK")
        other.close()
    try:
        assert handed(store) == []
        assert held.for_mail("Work mail", IMAP).username == OWNER  # the store free again: it goes, and is counted
        assert quick.read("PRAGMA busy_timeout") == [(1,)]  # the store's own wait is put back
    finally:
        quick.close()


# ── the match call still finds the value afterwards ──────────────────────────────────────────


def test_the_match_call_still_finds_the_value_after_a_hand_over(vault):
    vault.for_mail("Work mail", IMAP)
    text = f"a note that holds {PASSWORD} in it"
    assert [hit.name for hit in vault.match(text, caller="cloud_pack")] == ["Work mail"]


# ── 7. the store's step, both ways ───────────────────────────────────────────────────────────


def test_a_store_of_the_step_before_opens_and_gets_the_record(tmp_path, monkeypatch):
    with monkeypatch.context() as earlier:
        # The 35 steps before the Vault's table (vault_handed), not "all but the newest": later steps come after it.
        earlier.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:35])
        old = store_part.BrainStore(tmp_path / "joybot")
        assert not old.read("SELECT 1 FROM sqlite_master WHERE name = 'vault_handed'")
        old.close()
    opened = store_part.BrainStore(tmp_path / "joybot")
    try:
        assert opened.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert opened.read("SELECT count(*) FROM vault_handed") == [(0,)]
    finally:
        opened.close()


def test_a_store_of_this_step_opened_by_the_code_before_is_read_as_it_is(tmp_path, monkeypatch):
    """What the code before does with it, said: it opens the store, reads and writes its own tables, leaves the
    record and the step number alone, and this code finds the record whole afterwards."""
    opened = store_part.BrainStore(tmp_path / "joybot")
    opened.write(lambda db: db.execute(
        "INSERT INTO vault_handed (name, host, handed_to, day, times, last_at) VALUES ('Work mail', ?, 'mail',"
        " '2026-11-26', 1, ?)", (IMAP, WHEN)))
    opened.close()
    with monkeypatch.context() as earlier:
        # The 35 steps before the Vault's table, as above.
        earlier.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:35])
        old = store_part.BrainStore(tmp_path / "joybot")
        assert old.create_workspace("Shop").id
        assert old.read("SELECT count(*) FROM vault_entries") == [(0,)]
        old.close()
    again = store_part.BrainStore(tmp_path / "joybot")
    try:
        assert again.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert again.read("SELECT name, times FROM vault_handed") == [("Work mail", 1)]
    finally:
        again.close()
