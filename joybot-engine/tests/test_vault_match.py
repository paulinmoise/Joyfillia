"""The Vault's match call (brief 187): whether a text holds one of the Vault's values, answered by an entry's name
and a place, never by a value.

The Vault's protection at rest is Windows' own: here its reader (`vault._crypt`) is replaced by a stand-in that
scrambles the bytes, entries are planted as rows of a real store, and `match` reads them through the Vault's own
`_read`. Every value is made up when the test runs, and no assertion holds one: a test asserts on names and
places, and on lists of the names of forms that leaked.
"""

from __future__ import annotations

import ast
import base64
import json
import os
import re
import secrets
import string
import threading
from pathlib import Path
from urllib.parse import quote, quote_plus

import pytest
from conftest import part

vault_part = part("vault")
store_part = part("store")
secretscan = part("secretscan")

ALNUM = string.ascii_letters + string.digits
ADDON = Path(vault_part.__file__).parent


def made_up(length: int, alphabet: str = ALNUM) -> str:
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _scrambled(data: bytes, *, protect: bool) -> bytes:
    """The stand-in for Windows' data protection: what is on disk is not the value."""
    return bytes(byte ^ 0x5A for byte in data)


class Planted:
    """A data folder's store with a Vault whose reader is the stand-in."""

    def __init__(self, folder: Path) -> None:
        self.store = store_part.BrainStore(folder / "joybot")
        self.values: dict[str, str] = {}

    def plant(self, name: str, value: str, kind: str = "key") -> str:
        file = secrets.token_hex(16) + ".vault"
        where = Path(self.store.folder) / vault_part.FOLDER
        where.mkdir(parents=True, exist_ok=True)
        (where / file).write_bytes(_scrambled(json.dumps({"value": value}).encode("utf-8"), protect=True))
        self.store.write(lambda db: db.execute(
            "INSERT INTO vault_entries (name, command_name, kind, host, file, added_at, changed_at)"
            " VALUES (?, ?, ?, NULL, ?, 'now', 'now')", (name, vault_part.command_name(name), kind, file)))
        self.values[name] = value
        return value

    def match(self, text, caller: str = "cloud_pack"):
        return vault_part.Vault(self.store).match(text, caller=caller)


REAL_ASKS, REAL_FINDS = vault_part.MOST_ASKS, vault_part.MOST_FINDS


@pytest.fixture
def planted(tmp_path, monkeypatch):
    """A store with the stand-in reader. The limits on asks and finds are lifted: they have their own tests, which
    set them back to what `vault.py` says."""
    monkeypatch.setattr(vault_part, "_crypt", _scrambled)
    monkeypatch.setattr(vault_part, "MOST_ASKS", 10_000)
    monkeypatch.setattr(vault_part, "MOST_FINDS", 10_000)
    vault_part._ASKED.clear()
    made = Planted(tmp_path)
    yield made
    made.store.close()
    vault_part._ASKED.clear()


def names(hits) -> list[str]:
    return sorted({hit.name for hit in hits})


def covers(hits, text: str, piece: str) -> bool:
    """Whether a hit covers where `piece` stands in `text` (asserted without either in the message)."""
    at = text.index(piece)
    return any(hit.start <= at and at + len(piece) <= hit.start + hit.length for hit in hits)


# ── the forms a test makes on its own, to plant and to look for ─────────────────────────────


def b64_cores(raw: bytes, coder) -> list[str]:
    """base64 of the value after 0, 1 and 2 other bytes: the groups that hold only the value's bytes."""
    found = []
    for lead in (b"", b"a", b"ab"):
        first, last = -(-len(lead) // 3) * 3, (len(lead) + len(raw)) // 3 * 3
        found.append(coder(lead + raw)[first // 3 * 4:last // 3 * 4].decode("ascii"))
    return found


def written_forms(value: str) -> dict[str, str | bytes]:
    """Each form the brief names, as it would sit in a text (str) or a file (bytes)."""
    raw = value.encode("utf-8")
    forms: dict[str, str | bytes] = {
        "as-written": value,
        "utf8-bytes": raw,
        "utf16le-bytes": value.encode("utf-16-le"),
        "utf16be-bytes": value.encode("utf-16-be"),
        "utf16le-bom": b"\xff\xfe" + value.encode("utf-16-le"),
        "hex-lower": raw.hex(),
        "hex-upper": raw.hex().upper(),
        "percent": quote(value, safe=""),
        "percent-lower": re.sub(r"%[0-9A-F]{2}", lambda found: found.group().lower(), quote(value, safe="")),
        "percent-plus": quote_plus(value),
        "json": json.dumps(value)[1:-1],
        "json-unicode": json.dumps(value, ensure_ascii=False)[1:-1],
        "reversed": value[::-1],
        "line-breaks": "\r\n".join(value[at:at + 7] for at in range(0, len(value), 7)),
        "spaces": "  ".join(value[at:at + 5] for at in range(0, len(value), 5)),
        "b64-padded": base64.b64encode(raw).decode("ascii"),
        "b64-bare": base64.b64encode(raw).decode("ascii").rstrip("="),
        "b64url-padded": base64.urlsafe_b64encode(raw).decode("ascii"),
        "b64url-bare": base64.urlsafe_b64encode(raw).decode("ascii").rstrip("="),
        "b64-wrapped": "\n".join(base64.b64encode(raw).decode("ascii")[at:at + 12] for at in range(0, 80, 12)),
    }
    for shift, core in enumerate(b64_cores(raw, base64.b64encode)):
        forms[f"b64-offset{shift}"] = core
    for shift, core in enumerate(b64_cores(raw, base64.urlsafe_b64encode)):
        forms[f"b64url-offset{shift}"] = core
    return forms


FORM_NAMES = sorted(written_forms("x" * 40))


def every_trace(value: str) -> dict[str, bytes]:
    """What would give a value away if found in an answer: each form, and each run of 8 of it."""
    traces = {}
    for name, form in written_forms(value).items():
        data = form if isinstance(form, bytes) else form.encode("utf-8")
        traces[name] = data
    for at in range(len(value) - 7):
        traces[f"piece-{at}"] = value[at:at + 8].encode("utf-8")
    return traces


def leaked(answer: str | bytes, values) -> list[str]:
    """The names of the traces of any value found in an answer: never the trace itself."""
    data = answer if isinstance(answer, bytes) else answer.encode("utf-8", "surrogatepass")
    return [name for value in values for name, trace in every_trace(value).items() if trace in data]


def a_key() -> str:
    return "jfk" + made_up(37)


def wrapped(form: str | bytes) -> str | bytes:
    """A form with ordinary words on both sides, the way it sits in a file."""
    if isinstance(form, bytes):
        return b"settings: " + form + b" ; end\n"
    return "settings: " + form + " ; end\n"


# ── 1. it never exposes a value ──────────────────────────────────────────────────────────────


def test_a_hit_is_the_entrys_name_and_a_place_and_nothing_else(planted):
    key = planted.plant("Delivery key", a_key())
    text = "before " + key + " after"
    hits = planted.match(text)
    assert [(hit.name, hit.start, hit.length) for hit in hits] == [("Delivery key", 7, len(key))]
    assert [field for field in vault_part.Hit.__dataclass_fields__] == ["name", "start", "length"]
    assert [tuple(hit) for hit in hits] == [(7, 7 + len(key))]  # the shape secretscan and cloud_pack read


def test_nothing_match_answers_or_raises_holds_a_value_in_any_form(planted, monkeypatch):
    key, short = planted.plant("Delivery key", a_key()), planted.plant("Till password", "Pq7" + made_up(5))
    monkeypatch.setattr(vault_part, "MOST_FINDS", 10_000)  # many finds on purpose: the limit has its own test
    answers = []
    for value in (key, short):
        for form in written_forms(value).values():
            answers.append(repr(planted.match(wrapped(form))))
            answers.append(str(planted.match(wrapped(form))))
    refusals = []
    for broken in ("unknown-caller", "too-large", "too-slow", "too-often", "unreadable", "not-text"):
        with pytest.raises(vault_part.CannotMatch) as raised:
            if broken == "unknown-caller":
                planted.match(key, caller="an agent")
            elif broken == "too-large":
                monkeypatch.setattr(vault_part, "MOST_TEXT", 10)
                planted.match(key)
            elif broken == "too-slow":
                monkeypatch.setattr(vault_part, "MOST_TEXT", 64 * 1024 * 1024)
                ticks = iter(range(0, 10_000, 1000))
                monkeypatch.setattr(vault_part, "_clock", lambda: next(ticks))
                planted.match(key)
            elif broken == "too-often":
                monkeypatch.setattr(vault_part, "_clock", lambda: 5.0)
                monkeypatch.setattr(vault_part, "MOST_ASKS", 0)
                planted.match(key)
            elif broken == "unreadable":
                monkeypatch.setattr(vault_part, "MOST_ASKS", 10_000)
                monkeypatch.setattr(vault_part, "_crypt", lambda data, *, protect: b"{not json")
                planted.match(key)
            else:
                planted.match(12345)
        refusals.append(str(raised.value) + repr(raised.value) + repr(raised.value.args))
    assert len(answers) == 2 * 2 * len(FORM_NAMES) and len(refusals) == 6
    assert leaked("\n".join(answers + refusals), (key, short)) == []


def test_the_vault_object_prints_no_value(planted):
    key = planted.plant("Delivery key", a_key())
    asked = vault_part.Vault(planted.store)
    asked.match("nothing here", caller="cloud_pack")
    assert leaked(repr(asked) + str(asked), (key,)) == []


# ── 2. it raises when the Vault cannot be read; an empty Vault is the only "nothing found" ────


def test_an_empty_vault_answers_nothing_found(planted):
    assert planted.match("any text at all, " + a_key()) == []


def test_a_vault_with_a_value_answers_nothing_found_only_when_it_is_not_there(planted):
    planted.plant("Delivery key", a_key())
    assert planted.match("a text without it: " + a_key()) == []


def test_an_entry_that_cannot_be_unprotected_raises_with_its_name(planted, monkeypatch):
    planted.plant("Delivery key", a_key())

    def refused(data: bytes, *, protect: bool) -> bytes:
        raise vault_part.NotSafe("Windows would not")

    monkeypatch.setattr(vault_part, "_crypt", refused)
    with pytest.raises(vault_part.CannotMatch, match="Delivery key"):
        planted.match("some text")


def test_an_entry_whose_file_is_gone_raises(planted):
    planted.plant("Delivery key", a_key())
    for file in (Path(planted.store.folder) / vault_part.FOLDER).iterdir():
        file.unlink()
    with pytest.raises(vault_part.CannotMatch, match="Delivery key"):
        planted.match("some text")


def test_one_unreadable_entry_of_two_raises_even_when_the_other_is_found(planted, monkeypatch):
    key = planted.plant("Delivery key", a_key())
    planted.plant("Till password", a_key())
    real = _scrambled

    def half(data: bytes, *, protect: bool) -> bytes:
        opened = real(data, protect=protect)
        if planted.values["Till password"].encode() in opened:
            raise OSError("cannot")
        return opened

    monkeypatch.setattr(vault_part, "_crypt", half)
    with pytest.raises(vault_part.CannotMatch, match="Till password"):
        planted.match("here it is: " + key)


def test_a_vault_whose_list_of_entries_cannot_be_read_raises(planted):
    planted.plant("Delivery key", a_key())
    planted.store.close()
    with pytest.raises(vault_part.CannotMatch):
        planted.match("some text")


@pytest.mark.skipif(os.name == "nt", reason="off Windows the Vault's own reader refuses; on Windows it reads")
def test_off_windows_the_vaults_own_reader_raises_never_answers_nothing(tmp_path, monkeypatch):
    made = Planted(tmp_path)
    monkeypatch.setattr(vault_part, "_crypt", _scrambled)
    made.plant("Delivery key", a_key())
    monkeypatch.undo()
    vault_part._ASKED.clear()
    try:
        with pytest.raises(vault_part.CannotMatch):
            made.match("some text")
    finally:
        made.store.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows' own protection of a value at rest exists only on Windows")
def test_on_windows_match_reads_through_windows_own_protection(tmp_path):
    vault_part._ASKED.clear()
    store = store_part.BrainStore(tmp_path / "joybot")
    try:
        asked = vault_part.Vault(store)
        key = a_key()
        asked.add("Delivery key", "key", key)
        on_disk = b"".join(path.read_bytes() for path in asked.folder.iterdir())
        assert leaked(on_disk, (key,)) == []
        assert names(asked.match("x " + key[::-1] + " y", caller="cloud_pack")) == ["Delivery key"]
        assert vault_part.Vault(store).match("nothing here", caller="cloud_pack") == []
    finally:
        store.close()
        vault_part._ASKED.clear()


def test_a_text_that_is_neither_letters_nor_bytes_raises(planted):
    for given in (None, 12, ["a list"], {"a": "dict"}):
        with pytest.raises(vault_part.CannotMatch):
            planted.match(given)


def test_a_vault_changed_between_two_asks_is_read_again(planted):
    asked = vault_part.Vault(planted.store)
    first = a_key()
    assert asked.match("x " + first, caller="cloud_pack") == []
    planted.plant("Delivery key", first)
    assert names(asked.match("x " + first, caller="cloud_pack")) == ["Delivery key"]


# ── 3. it makes a value's other forms itself ───────────────────────────────────────────────


@pytest.mark.parametrize("form", FORM_NAMES)
def test_a_value_is_found_in_each_form(planted, form):
    value = planted.plant("Delivery key", "jfk" + made_up(33) + "/+ é\"")
    hits = planted.match(wrapped(written_forms(value)[form]))
    assert names(hits) == ["Delivery key"]


@pytest.mark.parametrize("form", FORM_NAMES)
def test_a_value_is_found_in_each_form_read_as_one_letter_per_byte(planted, form):
    value = planted.plant("Delivery key", a_key())
    written = wrapped(written_forms(value)[form])
    data = written if isinstance(written, bytes) else written.encode("utf-8")
    assert names(planted.match(data)) == ["Delivery key"]
    assert names(planted.match(data.decode("latin-1"))) == ["Delivery key"]


def test_a_hit_in_bytes_is_placed_in_bytes(planted):
    key = planted.plant("Delivery key", a_key())
    data = "é".encode() * 3 + key.encode("utf-16-le")
    assert [(hit.start, hit.length) for hit in planted.match(data)] == [(6, 2 * len(key))]


def test_a_value_split_over_lines_is_placed_over_the_whole_of_it(planted):
    key = planted.plant("Delivery key", a_key())
    text = "begin\n" + "\n".join(key[at:at + 10] for at in range(0, len(key), 10)) + "\nend"
    hits = planted.match(text)
    assert [(hit.start, hit.length) for hit in hits] == [(6, len(key) + 3)]


def test_two_entries_are_each_named(planted):
    one, two = planted.plant("Delivery key", a_key()), planted.plant("Shop key", a_key())
    text = f"a {one} b {base64.b64encode(two.encode()).decode()} c"
    assert names(planted.match(text)) == ["Delivery key", "Shop key"]


# ── 4. a part of a value counts ──────────────────────────────────────────────────────────────


def test_half_a_key_is_found_at_either_end_and_in_the_middle(planted):
    key = planted.plant("Delivery key", made_up(32))
    for piece in (key[:16], key[16:], key[8:24]):
        text = "the note says " + piece + " and more"
        assert covers(planted.match(text), text, piece)
    middle = key[8:24].encode()
    assert names(planted.match("x " + middle.hex() + " y")) == ["Delivery key"]
    assert names(planted.match("x " + base64.b64encode(key[4:28].encode()).decode() + " y")) == ["Delivery key"]
    assert names(planted.match("x " + key[8:24][::-1] + " y")) == ["Delivery key"]


def test_a_run_one_letter_shorter_than_a_part_is_not_a_hit(planted):
    key = planted.plant("Delivery key", made_up(40))
    assert vault_part.PART == 16
    for at in range(40 - 15):
        assert planted.match("note: [" + key[at:at + 15] + "]") == []


def test_ordinary_words_do_not_hit_a_value_made_of_words(planted):
    planted.plant("Passphrase", "copper-meadow-violet-harbor-2931")
    prose = ("The copper kettle sat in the meadow by the violet harbor. Copper, meadow and violet were the "
             "colours of the harbor-side in 2931 as the story goes; copper-meadow and violet-harbor too.\n") * 50
    assert planted.match(prose) == []


def test_a_short_value_is_found_whole_and_standing_alone_only(planted):
    planted.plant("Till password", "Tq7xk2")
    assert names(planted.match("the till: Tq7xk2.")) == ["Till password"]
    assert names(planted.match("Tq7xk2")) == ["Till password"]
    assert planted.match("aTq7xk2 and Tq7xk2b and Tq7xk") == []
    assert names(planted.match("auth " + b"Tq7xk2".hex())) == ["Till password"]
    assert names(planted.match("auth " + base64.b64encode(b"Tq7xk2").decode())) == ["Till password"]


def test_a_short_value_in_another_form_is_found(planted):
    value = planted.plant("Till password", "Pq7/ é" + made_up(4))
    for form in ("as-written", "reversed", "percent", "json", "utf16le-bytes", "hex-lower", "b64-padded",
                 "b64url-bare", "b64-offset0"):
        assert names(planted.match(wrapped(written_forms(value)[form]))) == ["Till password"], form


# ── 5. it is bounded in time and in size ─────────────────────────────────────────────────────


def test_a_text_past_the_size_raises_and_one_at_it_is_searched(planted, monkeypatch):
    key = planted.plant("Delivery key", a_key())
    monkeypatch.setattr(vault_part, "MOST_TEXT", 1000)
    at_most = "x " * 480 + key
    assert names(planted.match(at_most)) == ["Delivery key"]
    with pytest.raises(vault_part.CannotMatch, match="longer"):
        planted.match(at_most + "y")
    with pytest.raises(vault_part.CannotMatch, match="longer"):
        planted.match((at_most + "y").encode("ascii"))


def test_a_search_past_its_time_raises_never_answers_nothing(planted, monkeypatch):
    planted.plant("Delivery key", a_key())
    text = "ordinary words " * 20_000
    start = [100.0]

    def held() -> float:
        return start[0]

    monkeypatch.setattr(vault_part, "_clock", held)
    assert planted.match(text) == []  # the clock held still: the whole text is searched
    asked = vault_part.Vault(planted.store).asking("cloud_pack")
    reads = []

    def late() -> float:
        reads.append(1)
        return start[0] + (0 if len(reads) == 1 else vault_part.MOST_SECONDS + 1)

    monkeypatch.setattr(vault_part, "_clock", late)
    with pytest.raises(vault_part.TooSlow, match="too long"):
        asked(text)
    assert asked.failed is vault_part.TooSlow


def test_the_clock_is_read_while_the_text_is_searched(planted, monkeypatch):
    planted.plant("Delivery key", a_key())
    reads = []
    monkeypatch.setattr(vault_part, "_clock", lambda: reads.append(1) or 0.0)
    planted.match("ordinary words " * 200_000)
    assert len(reads) >= 3


# ── 6. who may call it ───────────────────────────────────────────────────────────────────────


def test_only_a_caller_the_vault_names_may_ask(planted):
    assert vault_part.CALLERS == frozenset({"cloud_pack"})
    for caller in ("agent", "plugin", "page", "", None, "Cloud_Pack"):
        with pytest.raises(vault_part.CannotMatch):
            planted.match("some text", caller=caller)
    with pytest.raises(TypeError):
        vault_part.Vault(planted.store).match("some text")


def test_a_caller_is_limited_in_asks_per_hour_and_one_ask_holds_many_texts(planted, monkeypatch):
    assert REAL_ASKS == 30
    now = [1000.0]
    monkeypatch.setattr(vault_part, "_clock", lambda: now[0])
    monkeypatch.setattr(vault_part, "MOST_ASKS", REAL_ASKS)
    planted.plant("Delivery key", a_key())
    with vault_part.Vault(planted.store).asking("cloud_pack") as asked:
        for number in range(5_000):
            assert asked(f"a small file, number {number}") == []
    for _ in range(REAL_ASKS - 1):
        assert planted.match("some text") == []
    with pytest.raises(vault_part.AskedTooOften, match="too often"):
        planted.match("some text")
    now[0] += 3601
    assert planted.match("some text") == []


def _notes(store) -> list[tuple[str, str]]:
    return store.read("SELECT kind, line FROM inbox_notes ORDER BY id")


def press():
    """The Owner's press as the door on the Vault's page will hand it over. Nothing in the add-on can make one
    (`OwnerPress()` refuses); a test makes it without its `__init__`."""
    return object.__new__(vault_part.OwnerPress)


def found(planted, key) -> bool:
    return names(planted.match("x " + key[:20])) == ["Delivery key"]


def test_three_finds_since_go_on_stop_the_caller_until_the_owner_says_go_on(planted, monkeypatch):
    """Counted since the Owner last said go on, not over an hour; the Owner told at the first find, once per go on."""
    assert REAL_FINDS == 3
    key = planted.plant("Delivery key", a_key())
    now = [1000.0]
    monkeypatch.setattr(vault_part, "_clock", lambda: now[0])
    monkeypatch.setattr(vault_part, "MOST_FINDS", REAL_FINDS)
    assert found(planted, key)
    notes = _notes(planted.store)
    assert [kind for kind, _ in notes] == ["refused"]
    assert leaked(notes[0][1], (key,)) == [] and "Vault" in notes[0][1]
    for _ in range(2):
        now[0] += 3 * 86_400
        assert found(planted, key)
    assert len(_notes(planted.store)) == 1
    now[0] += 30 * 86_400
    with pytest.raises(vault_part.Stopped):
        planted.match("nothing to find here")
    vault_part._ASKED.clear()  # as after a restart: the stop is in the store
    with pytest.raises(vault_part.Stopped):
        vault_part.Vault(planted.store).match("nothing to find here", caller="cloud_pack")
    vault_part.Vault(planted.store).go_on("cloud_pack", press=press())
    assert planted.match("nothing to find here") == []
    assert found(planted, key)
    assert len(_notes(planted.store)) == 2
    assert found(planted, key) and found(planted, key)
    assert len(_notes(planted.store)) == 2
    with pytest.raises(vault_part.Stopped):
        planted.match("nothing to find here")


def test_eight_finds_at_once_count_eight(planted, tmp_path):
    """Eight asks, each with its own connection to the store, finding at the same moment: none is lost."""
    key = planted.plant("Delivery key", a_key())
    start, results = threading.Barrier(8), []

    def one() -> None:
        store = store_part.BrainStore(Path(planted.store.folder))
        try:
            with vault_part.Vault(store).asking("cloud_pack") as asked:
                start.wait()
                results.append(names(asked("x " + key[:20])))
        finally:
            store.close()

    threads = [threading.Thread(target=one) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == [["Delivery key"]] * 8
    assert planted.store.read("SELECT finds FROM vault_callers WHERE caller = 'cloud_pack'") == [(8,)]
    assert planted.store.read("SELECT count(*) FROM vault_finds") == [(8,)]
    assert len(list((Path(planted.store.folder) / vault_part.FOLDER / vault_part.PLACES).iterdir())) == 8


def test_finds_are_kept_with_names_in_the_store_and_places_in_the_vaults_folder_never_values(planted):
    key = planted.plant("Delivery key", a_key())
    with vault_part.Vault(planted.store).asking("cloud_pack") as asked:
        asked.place = "workspace/notes/keys.txt"
        assert names(asked("the key: " + key)) == ["Delivery key"]
        asked.place = "workspace/other.txt"
        assert names(asked("again: " + key)) == ["Delivery key"]  # one find for one ask
    with vault_part.Vault(planted.store).asking("cloud_pack") as asked:
        asked.place = "workspace/" + key + ".txt"
        assert names(asked(key)) == ["Delivery key"]
    finds = vault_part.Vault(planted.store).finds()
    assert [(one["caller"], one["entries"], one["where"]) for one in finds] == [
        ("cloud_pack", ["Delivery key"], "a name that holds the secret itself"),
        ("cloud_pack", ["Delivery key"], "workspace/notes/keys.txt")]
    rows = planted.store.read("SELECT * FROM vault_finds")
    assert len(rows) == 2 and leaked(repr(rows), (key,)) == []
    places = sorted((Path(planted.store.folder) / vault_part.FOLDER / vault_part.PLACES).iterdir())
    assert [one.name for one in places] == ["1.txt", "2.txt"]
    for kept in places:
        assert leaked(kept.read_bytes(), (key,)) == []
        assert vault_part.tool_refusal("read_file", {"path": str(kept)}, data_folder=tmp_data(planted)) is not None


def tmp_data(planted) -> Path:
    return Path(planted.store.folder).parent


def _places(planted) -> Path:
    return Path(planted.store.folder) / vault_part.FOLDER / vault_part.PLACES


TAMPERED = {
    "rows taken away": ["DELETE FROM vault_finds"],
    "the reviewer's delete": ["DELETE FROM vault_finds", "DELETE FROM sqlite_sequence",
                              "UPDATE vault_callers SET finds = 0, finds_at_go_on = 0, told = 0"],
    "caller's count taken away": ["DELETE FROM vault_callers"],
    "count set back": ["UPDATE vault_callers SET finds = finds - 1"],
    "go on past the count": ["UPDATE vault_callers SET finds_at_go_on = finds + 1"],
    "not a number": ["UPDATE vault_callers SET finds = 'none'"],
    "a place file not of a find": [],
}


@pytest.mark.parametrize("tamper", sorted(TAMPERED))
def test_a_record_of_finds_missing_or_gone_backwards_stops_every_ask_until_go_on(planted, tamper):
    key = planted.plant("Delivery key", a_key())
    assert found(planted, key) and found(planted, key)
    for statement in TAMPERED[tamper]:
        planted.store.write(lambda db, statement=statement: db.execute(statement))
    if tamper == "a place file not of a find":
        (_places(planted) / "notes.txt").write_text("", encoding="utf-8")
    with pytest.raises(vault_part.Stopped, match="go on"):
        planted.match("nothing to find here")
    if tamper == "a place file not of a find":
        (_places(planted) / "notes.txt").unlink()
    vault_part.Vault(planted.store).go_on("cloud_pack", press=press())
    assert planted.match("nothing to find here") == []
    assert planted.store.read("SELECT finds, finds_at_go_on FROM vault_callers WHERE caller = 'cloud_pack'") == [
        (2, 2)]


def test_a_record_of_finds_that_cannot_be_read_stops_every_ask(planted):
    planted.plant("Delivery key", a_key())
    planted.store.write(lambda db: db.execute("DROP TABLE vault_finds"))
    with pytest.raises(vault_part.Stopped, match="record"):
        planted.match("some text")


def test_go_on_takes_the_owners_press_alone_and_no_door_tool_or_hook_reaches_it(planted):
    """How the press is known: the door that serves the Vault's page, refusing any caller below Medium, makes the
    `OwnerPress`. That door is not built (the brief of the Vault page's "Let it go on", with its drawing), so
    nothing can make one: `OwnerPress()` refuses, and no module, page or setting of the add-on names `go_on`."""
    with pytest.raises(vault_part.VaultRefused):
        vault_part.OwnerPress()
    vault = vault_part.Vault(planted.store)
    for given in (None, object(), "owner", True, vault_part.OwnerPress, type("Press", (vault_part.OwnerPress,), {
            "__init__": lambda self: None})()):
        with pytest.raises(vault_part.VaultRefused):
            vault.go_on("cloud_pack", press=given)
    with pytest.raises(TypeError):
        vault.go_on("cloud_pack")
    reaching = []
    joybot_screens = Path(__file__).resolve().parents[2] / "apps" / "desktop" / "src" / "plugins" / "joybot"
    assert joybot_screens.is_dir()
    for path in sorted([*ADDON.rglob("*"), *joybot_screens.rglob("*")]):
        if not path.is_file() or path == ADDON / "vault.py":
            continue
        if path.suffix not in (".py", ".yaml", ".yml", ".json", ".js", ".ts", ".tsx", ".md"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if re.search(r"\b(go_on|OwnerPress|_found_one)\b", text):
            reaching.append(path.name)
    assert reaching == []


def test_an_ask_once_closed_holds_nothing_and_answers_nothing(planted):
    planted.plant("Delivery key", a_key())
    asked = vault_part.Vault(planted.store).asking("cloud_pack")
    assert asked("some text") == []
    asked.close()
    assert asked._search is None
    with pytest.raises(vault_part.CannotMatch, match="ended"):
        asked("some text")


def test_the_limits_are_counted_for_each_data_folder_and_caller(planted, tmp_path, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(vault_part, "_clock", lambda: now[0])
    monkeypatch.setattr(vault_part, "MOST_ASKS", 2)
    monkeypatch.setattr(vault_part, "CALLERS", frozenset({"cloud_pack", "phone"}))
    planted.store.write(lambda db: db.execute(  # a new caller comes with its row (a schema step)
        "INSERT INTO vault_callers (caller, finds, finds_at_go_on, told) VALUES ('phone', 0, 0, 0)"))
    planted.match("a")
    planted.match("b")
    assert planted.match("c", caller="phone") == []
    other = Planted(tmp_path / "other")
    try:
        assert other.match("c") == []
    finally:
        other.store.close()
    with pytest.raises(vault_part.CannotMatch):
        vault_part.Vault(planted.store).match("d", caller="cloud_pack")


def _imports(tree: ast.AST) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            found |= {node.module or ""} | {alias.name for alias in node.names}
            found |= {f"{node.module}.{alias.name}" for alias in node.names if node.module}
        elif isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
    return found


def _names_the_call(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in ("match", "asking", "MATCH_CALL", "_ASKED"):
            text = ast.unparse(node.value)
            if "vault" in text.lower() or node.attr not in ("match", "asking"):
                return True
        if isinstance(node, ast.Constant) and node.value in ("match", "asking"):
            return True
    return False


def test_no_door_tool_or_page_reaches_the_match_call():
    """Every module of the add-on read: only `cloud_pack` names the call; no door imports `cloud_pack`; nothing
    calls `cloud_pack.make` yet; and the add-on registers no tool that does."""
    naming, importing, making = [], [], []
    for path in sorted(ADDON.rglob("*.py")):
        relative = path.relative_to(ADDON).as_posix()
        if relative == "vault.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if _names_the_call(tree):
            naming.append(relative)
        if relative != "cloud_pack.py" and any("cloud_pack" in one for one in _imports(tree)):
            importing.append(relative)
        if relative != "cloud_pack.py" and "cloud_pack.make" in path.read_text(encoding="utf-8"):
            making.append(relative)
    assert naming == ["cloud_pack.py"]
    assert importing == [] and making == []
    for path in ADDON.rglob("*"):
        if path.is_file() and path.suffix in (".yaml", ".json", ".js", ".ts"):
            assert "cloud_pack" not in path.read_text(encoding="utf-8", errors="replace"), path.name


# ── the key check takes the call as it is ────────────────────────────────────────────────────


def test_the_key_check_finds_a_vault_value_through_the_call(planted):
    key = planted.plant("Delivery key", "copper-meadow-violet-harbor-" + made_up(6, string.digits))
    asked = vault_part.Vault(planted.store)

    def ask(text):
        return asked.match(text, caller="cloud_pack")

    assert secretscan.check_text("title", "a plain title", ask) == ()
    for text in ("title " + key[::-1], "title " + key[:16]):
        assert "vault" not in [one.kind for one in secretscan.check_text("title", text)]
        assert "vault" in [one.kind for one in secretscan.check_text("title", text, ask)]


# ── send back 1: nothing of a value outlives an ask, in an error or a cache ────────────────


def _reachable(item, seen: set[int], depth: int = 0):
    """Every string and bytes reachable from `item` through containers and the Vault module's own objects."""
    if id(item) in seen or depth > 8:
        return
    seen.add(id(item))
    if isinstance(item, (str, bytes)):
        yield item
    elif isinstance(item, dict):
        for key, one in item.items():
            yield from _reachable(key, seen, depth + 1)
            yield from _reachable(one, seen, depth + 1)
    elif isinstance(item, (list, tuple, set, frozenset)) or type(item).__name__ == "deque":
        for one in item:
            yield from _reachable(one, seen, depth + 1)
    elif type(item).__module__ == vault_part.__name__ and hasattr(item, "__dict__"):
        yield from _reachable(vars(item), seen, depth + 1)


def held_in_error(error: BaseException, values) -> list[str]:
    """What of any value the error carries: in its cause or context, or in the locals of any frame of `vault.py`
    in its traceback. Names of traces only."""
    held = []
    if error.__cause__ is not None or error.__context__ is not None:
        held.append("a cause or context")
    tb = error.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == vault_part.__file__:
            for local, item in tb.tb_frame.f_locals.items():
                for text in _reachable(item, set()):
                    held += [f"{local}:{name}" for name in leaked(text, values)]
        tb = tb.tb_next
    return held


def test_no_error_that_leaves_the_vault_holds_a_value(planted, monkeypatch):
    first = planted.plant("Delivery key", a_key())
    short = planted.plant("Till password", "Pq7" + made_up(5))
    errors = []
    asked = vault_part.Vault(planted.store).asking("cloud_pack")
    reads = []
    monkeypatch.setattr(vault_part, "_clock", lambda: reads.append(1) or (0.0 if len(reads) == 1 else 1e9))
    with pytest.raises(vault_part.TooSlow) as raised:
        asked("here: " + first + " and " + short)
    errors.append(raised.value)
    monkeypatch.setattr(vault_part, "_clock", lambda: 0.0)
    monkeypatch.setattr(vault_part, "MOST_TEXT", 10)
    with pytest.raises(vault_part.TooLong) as raised:
        planted.match("here: " + first)
    errors.append(raised.value)
    planted.plant("Shop key", a_key())
    real = _scrambled

    def half(data: bytes, *, protect: bool) -> bytes:
        opened = real(data, protect=protect)
        if planted.values["Shop key"].encode() in opened:
            raise OSError("cannot")
        return opened

    monkeypatch.setattr(vault_part, "_crypt", half)
    for ask in (lambda: vault_part.Vault(planted.store).asking("cloud_pack"),
                lambda: planted.match("here: " + first)):
        with pytest.raises(vault_part.CannotMatch) as raised:
            ask()
        errors.append(raised.value)
    assert len(errors) == 4
    assert [held_in_error(error, (first, short)) for error in errors] == [[], [], [], []]


def test_no_value_stays_in_the_re_cache_or_the_modules_globals_after_an_ask(planted):
    import gc
    import re as re_module

    key, short = planted.plant("Delivery key", a_key()), planted.plant("Till password", "Tq7xk2")
    tiny = planted.plant("Door code", "Qz7")
    assert names(planted.match("the till: Tq7xk2, the door: Qz7, and " + key[::-1])) == [
        "Delivery key", "Door code", "Till password"]
    with vault_part.Vault(planted.store).asking("cloud_pack") as asked:
        asked("nothing")
    caches = [value for name, value in vars(re_module).items() if "cache" in name.lower() and isinstance(value, dict)]
    assert caches  # the module keeps its patterns somewhere: it is searched
    texts = [text for cache in caches for text in _reachable(cache, set())]
    texts += [one.pattern for cache in caches for one in cache.values() if hasattr(one, "pattern")]
    texts += list(_reachable(vars(vault_part), set()))
    assert [name for text in texts for name in leaked(text, (key, short))] == []
    assert not [text for text in texts if isinstance(text, str) and tiny in text]
    gc.collect()
    alive = [one for one in gc.get_objects() if isinstance(one, vault_part._Search)
             and (one.long.windows or one.middle.windows or one.alone.windows or one.tiny)]
    assert alive == []


def test_a_part_of_sixteen_letters_that_holds_a_space_is_a_hit(planted):
    value = planted.plant("Passphrase", made_up(10) + " " + made_up(25))
    piece = value[3:19]
    assert " " in piece and len(piece) == 16
    assert names(planted.match("note: [" + piece + "]")) == ["Passphrase"]
    assert planted.match("note: [" + piece[1:] + "]") == []


# ── send back 1: the worst case is bounded in memory, and the deadline holds inside the loops ─


def _reads(planted, text, monkeypatch) -> int:
    reads = []
    monkeypatch.setattr(vault_part, "_clock", lambda: reads.append(1) or 0.0)
    planted.match(text)
    return len(reads)


def test_the_deadline_holds_inside_the_search_of_one_piece(planted, monkeypatch):
    planted.plant("Repeated", "a" * 40)
    size = 40_000 * 15  # one piece of the search: every place in it is looked at between two chunk checks
    quiet = _reads(planted, "z" * size, monkeypatch)
    reads = []
    monkeypatch.setattr(vault_part, "_clock", lambda: reads.append(1) or (0.0 if len(reads) <= quiet else 1e9))
    with pytest.raises(vault_part.TooSlow):
        planted.match("aaaaaaaaaaaaaab" * 40_000)


def test_the_worst_text_found_so_far_is_bounded_in_memory(planted, monkeypatch):
    import tracemalloc

    assert vault_part.MOST_TEXT == 32 * 1024 * 1024
    planted.plant("Repeated", "a" * 40)
    planted.plant("Short", "aaaa")
    monkeypatch.setattr(vault_part, "_clock", lambda: 0.0)
    size = 512 * 1024  # the text is made before the count starts: what is counted is what the search adds
    for text in (b"a" * size, b"aaaaaaaaaaaaaab" * (size // 15), b"a a " * (size // 4)):
        tracemalloc.start()
        try:
            hits = planted.match(text)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        assert len(hits) <= vault_part.MOST_SPANS
        assert peak < 2 * size + 16 * 1024 * 1024, f"peak {peak // 1024} KiB for {size // 1024} KiB"
