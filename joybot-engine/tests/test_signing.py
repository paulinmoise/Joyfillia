"""Every signature check of the add-on, in one module (stage 7, phase 2b, brief 061).

A Pro token, a notice and a store package are each signed by the online service with that purpose's
key. `signing.py` checks one for one purpose, by key id, and refuses another purpose's key, an end
date passed, and a serial lower than the highest already seen for that purpose. The keys are made
here, in memory, for each run; none is ever written.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import sqlite3
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import part
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

signing = part("signing")
online = part("online")
store_part = part("store")

NOW = datetime(2026, 11, 23, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(days=7)


def public_text(private: Ed25519PrivateKey) -> str:
    raw = private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def handed(**by_purpose: list[tuple[str, Ed25519PrivateKey]]) -> str:
    """The value the app hands at spawn: the public halves, by purpose."""
    return json.dumps({purpose: [{"id": key_id, "key": public_text(private)} for key_id, private in keys]
                       for purpose, keys in by_purpose.items()})


@pytest.fixture
def made() -> dict[str, Ed25519PrivateKey]:
    return {name: Ed25519PrivateKey.generate() for name in ("pro-1", "pro-2", "notice-1", "store-1")}


@pytest.fixture
def keys(made):
    return signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"])], notice=[("notice-1", made["notice-1"])],
                                         store=[("store-1", made["store-1"])]))


@pytest.fixture
def store(root: Path):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


def a_pro_token(made, *, serial=1, ends=LATER, key_id="pro-1", body=None) -> str:
    return signing.sign(made[key_id], signing.PRO, key_id, serial, ends, body or {"computer": "c1", "plan": "monthly"})


def refused(store, purpose, text, keys, now=NOW) -> str:
    with pytest.raises(signing.Refused) as caught:
        signing.check(store, purpose, text, keys=keys, now=lambda: now)
    return caught.value.reason


# ── what passes ──────────────────────────────────────────────────────────────


def test_a_pro_token_signed_with_the_pro_key_passes_and_says_what_it_holds(store, made, keys):
    found = signing.check(store, signing.PRO, a_pro_token(made, serial=4), keys=keys, now=lambda: NOW)

    assert (found.purpose, found.key, found.serial, found.ends) == ("pro", "pro-1", 4, LATER)
    assert found.body == {"computer": "c1", "plan": "monthly"}


def test_the_same_thing_read_again_still_passes(store, made, keys):
    token = a_pro_token(made, serial=3)
    signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW)

    assert signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW).serial == 3


# ── a thing edited by one byte ───────────────────────────────────────────────


def test_a_thing_edited_by_any_one_byte_is_refused(store, made, keys):
    token = a_pro_token(made)
    for at, was in enumerate(token):
        for instead in {chr(ord(was) ^ 1), chr(ord(was) ^ 32), "A" if was != "A" else "B"}:
            edited = token[:at] + instead + token[at + 1:]
            assert refused(store, signing.PRO, edited, keys), (at, was, instead)
    assert signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW).serial == 1


def test_a_payload_changed_and_encoded_again_is_refused(store, made, keys):
    key_id, payload, signature = a_pro_token(made).split(".")
    content = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    content["body"]["plan"] = "lifetime"
    changed = base64.urlsafe_b64encode(json.dumps(content).encode()).rstrip(b"=").decode()

    assert refused(store, signing.PRO, f"{key_id}.{changed}.{signature}", keys) == "signature"


def test_a_thing_signed_by_a_key_nobody_shipped_is_refused(store, keys):
    stranger = Ed25519PrivateKey.generate()
    token = signing.sign(stranger, signing.PRO, "pro-1", 1, LATER, {})

    assert refused(store, signing.PRO, token, keys) == "signature"


@pytest.mark.parametrize("text", ["", "a.b", "a.b.c.d", "pro-1..", "x" * 300_000, "pro-1.e30.!!"],
                         ids=["empty", "two-parts", "four-parts", "empty-parts", "too-long", "not-base64"])
def test_text_that_is_not_a_signed_thing_is_refused(store, keys, text):
    assert refused(store, signing.PRO, text, keys) in {"form", "key"}


# ── one purpose's key, and only for that purpose ─────────────────────────────


def test_a_pro_token_offered_as_a_notice_is_refused(store, made, keys):
    assert refused(store, signing.NOTICE, a_pro_token(made), keys) == "purpose"


def test_a_notice_key_cannot_sign_a_thing_that_says_pro(store, made, keys):
    token = signing.sign(made["notice-1"], signing.PRO, "notice-1", 1, LATER, {})

    assert refused(store, signing.PRO, token, keys) == "purpose"
    assert refused(store, signing.NOTICE, token, keys) == "purpose"


def test_a_store_package_offered_as_a_pro_token_is_refused(store, made, keys):
    package = signing.sign(made["store-1"], signing.STORE, "store-1", 1, LATER, {"fingerprint": "ab" * 32})

    assert refused(store, signing.PRO, package, keys) == "purpose"
    assert signing.check(store, signing.STORE, package, keys=keys, now=lambda: NOW).body["fingerprint"] == "ab" * 32


def test_the_key_id_outside_must_be_the_key_id_signed_inside(store, made):
    both = signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"]), ("pro-2", made["pro-1"])]))
    token = a_pro_token(made, key_id="pro-1")

    assert refused(store, signing.PRO, "pro-2" + token[len("pro-1"):], both) == "form"


def test_an_unknown_purpose_is_refused(store, made, keys):
    with pytest.raises(signing.Refused):
        signing.check(store, "licence", a_pro_token(made), keys=keys, now=lambda: NOW)


# ── serials ──────────────────────────────────────────────────────────────────


def test_an_old_serial_after_a_newer_one_is_refused(store, made, keys):
    old, new = a_pro_token(made, serial=5), a_pro_token(made, serial=6)
    signing.check(store, signing.PRO, new, keys=keys, now=lambda: NOW)

    assert refused(store, signing.PRO, old, keys) == "serial"


def test_the_highest_serial_is_kept_in_the_store_and_survives_reopening(root, made, keys):
    first = store_part.BrainStore(root / "joybot")
    signing.check(first, signing.PRO, a_pro_token(made, serial=9), keys=keys, now=lambda: NOW)
    first.close()

    again = store_part.BrainStore(root / "joybot")
    try:
        assert refused(again, signing.PRO, a_pro_token(made, serial=8), keys) == "serial"
    finally:
        again.close()


def test_serials_are_counted_for_each_purpose_apart(store, made, keys):
    signing.check(store, signing.PRO, a_pro_token(made, serial=50), keys=keys, now=lambda: NOW)
    notice = signing.sign(made["notice-1"], signing.NOTICE, "notice-1", 2, LATER, {"off": []})

    assert signing.check(store, signing.NOTICE, notice, keys=keys, now=lambda: NOW).serial == 2


def test_a_refused_thing_does_not_raise_the_highest_serial(store, made, keys):
    signing.check(store, signing.PRO, a_pro_token(made, serial=2), keys=keys, now=lambda: NOW)
    expired = a_pro_token(made, serial=99, ends=NOW - timedelta(seconds=1))
    assert refused(store, signing.PRO, expired, keys) == "ended"
    good = a_pro_token(made, serial=99)
    forged = good[:-10] + ("B" if good[-10] != "B" else "C") + good[-9:]  # inside the signature, always changed
    assert refused(store, signing.PRO, forged, keys) == "signature"

    assert signing.check(store, signing.PRO, a_pro_token(made, serial=3), keys=keys, now=lambda: NOW).serial == 3


@pytest.mark.parametrize("serial", [-1, True, 1.5, "7", 2**63])
def test_a_serial_that_is_not_a_whole_number_in_range_is_refused(store, made, keys, serial):
    assert refused(store, signing.PRO, a_pro_token(made, serial=serial), keys) == "form"


# ── end dates ────────────────────────────────────────────────────────────────


def test_an_expired_thing_is_refused(store, made, keys):
    token = a_pro_token(made, ends=NOW)

    assert refused(store, signing.PRO, token, keys) == "ended"
    assert signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW - timedelta(seconds=1)).serial == 1


def test_an_end_date_without_a_zone_is_refused(store, made, keys):
    token = signing.sign(made["pro-1"], signing.PRO, "pro-1", 1, "2027-01-01T00:00:00", {})

    assert refused(store, signing.PRO, token, keys) == "form"


# ── rotation: the next key shipped beside the current one ────────────────────


def test_a_thing_signed_by_the_next_key_passes_once_that_key_is_shipped(store, made):
    by_next = a_pro_token(made, key_id="pro-2", serial=1)
    today = signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"])]))
    assert refused(store, signing.PRO, by_next, today) == "key"

    shipped = signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"]), ("pro-2", made["pro-2"])]))
    assert signing.check(store, signing.PRO, by_next, keys=shipped, now=lambda: NOW).key == "pro-2"
    assert signing.check(store, signing.PRO, a_pro_token(made, serial=2), keys=shipped, now=lambda: NOW).key == "pro-1"

    retired = signing.keys_from_text(handed(pro=[("pro-2", made["pro-2"])]))
    assert refused(store, signing.PRO, a_pro_token(made, serial=3), retired) == "key"


# ── the keys the app hands ───────────────────────────────────────────────────


def test_no_key_for_a_purpose_refuses_that_purpose(store, made):
    only_pro = signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"])]))
    notice = signing.sign(made["notice-1"], signing.NOTICE, "notice-1", 1, LATER, {})

    assert refused(store, signing.NOTICE, notice, only_pro) == "key"


@pytest.mark.parametrize("text", ["", "not json", "[]", '{"pro": "x"}', '{"pro": [{"id": "p"}]}',
                                  '{"pro": [{"id": "p", "key": "short"}]}', '{"pro": [{"id": "a b", "key": "%s"}]}'])
def test_keys_that_cannot_be_read_refuse_everything(text, made):
    with pytest.raises(signing.Refused) as caught:
        signing.keys_from_text(text.replace("%s", public_text(made["pro-1"])))
    assert caught.value.reason == "keys"


def test_one_key_id_twice_in_a_purpose_is_refused(made):
    with pytest.raises(signing.Refused):
        signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"]), ("pro-1", made["pro-2"])]))


def test_the_same_public_key_under_two_purposes_is_refused(made):
    with pytest.raises(signing.Refused) as caught:
        signing.keys_from_text(handed(pro=[("pro-1", made["pro-1"])], store=[("store-1", made["pro-1"])]))
    assert caught.value.reason == "keys"


def test_the_keys_are_taken_from_the_environment_the_app_hands(store, made, root, monkeypatch):
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))

    assert signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW).key == "pro-1"


def test_no_keys_handed_refuses_everything(store, made, root, monkeypatch):
    monkeypatch.delenv(signing.KEYS_ENV, raising=False)

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW)
    assert caught.value.reason == "keys"


@pytest.mark.parametrize("line", ["JOYFILLIA_PUBLIC_KEYS={}", "export JOYFILLIA_PUBLIC_KEYS = {}", "  JOYFILLIA_PUBLIC_KEYS='x'"])
def test_keys_named_in_the_data_folders_env_file_refuse_everything(store, made, root, monkeypatch, line):
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    (root / ".env").write_text(f"SOMETHING=1\n{line}\n", encoding="utf-8")

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW)
    assert caught.value.reason == "env"
    assert "JOYFILLIA_PUBLIC_KEYS" in str(caught.value)


@pytest.mark.parametrize("raw", [
    b"\xef\xbb\xbfJOYFILLIA_PUBLIC_KEYS={}\n",
    b"OTHER=1\n'JOYFILLIA_PUBLIC_KEYS'={}\n",
    b"joyfillia_public_keys={}\n",
    b"\tJOYFILLIA_PUBLIC_KEYS\t=\t{}\n",
    b"export\tJOYFILLIA_PUBLIC_KEYS={}\n",
    "JOYFILLIA_PUBLIC_KEYS={}\r\n".encode("utf-16"),
], ids=["bom", "single-quoted", "lower-case", "tabs", "export-tab", "utf-16"])
def test_keys_in_env_are_found_the_way_the_engines_loader_reads_the_file(store, made, root, monkeypatch, raw):
    """The engine strips a BOM, rewrites UTF-16, parses with its dotenv reader (a single-quoted name is a
    name), and on Windows a name in any case is the same variable (review 069, finding 1)."""
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    (root / ".env").write_bytes(raw)

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW)
    assert caught.value.reason == "env"


def test_an_env_file_that_cannot_be_read_refuses_everything(store, made, root, monkeypatch):
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    (root / ".env").mkdir()

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW)
    assert caught.value.reason == "env"


def test_an_ordinary_env_file_without_the_name_refuses_nothing(store, made, root, monkeypatch):
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    (root / ".env").write_bytes(b"\xef\xbb\xbfOPENROUTER_API_KEY=not-a-real-key\n\"JOYFILLIA_PUBLIC_KEYS\"=x\n")

    assert signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW).key == "pro-1"


def test_a_line_that_only_mentions_the_name_in_env_is_not_a_setting(store, made, root, monkeypatch):
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    (root / ".env").write_text("# JOYFILLIA_PUBLIC_KEYS=old\nOTHER_JOYFILLIA_PUBLIC_KEYS=x\n", encoding="utf-8")

    assert signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW).key == "pro-1"


# ── what a refusal says ──────────────────────────────────────────────────────


def test_a_refusal_is_one_sentence_that_holds_neither_the_thing_nor_a_key(store, made, keys):
    token = a_pro_token(made, serial=1, ends=NOW)
    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW)

    sentence = str(caught.value)
    assert sentence.endswith(".") and "Pro token" in sentence
    assert token.split(".")[1][:16] not in sentence and public_text(made["pro-1"]) not in sentence


# ── the store's step ─────────────────────────────────────────────────────────


def test_a_store_from_before_this_step_gains_the_serials_and_keeps_what_it_held(root, made, keys):
    first = store_part.BrainStore(root / "joybot")
    first.create_workspace("Bakery")
    first.close()
    mine = next(at for at, step in enumerate(store_part._SCHEMA) if any("signed_serials" in str(s) for s in step))
    db = sqlite3.connect(root / "joybot" / store_part.STORE_FILE)
    db.execute("DROP TABLE signed_serials")
    db.execute(f"PRAGMA user_version = {mine}")
    db.commit()
    db.close()

    again = store_part.BrainStore(root / "joybot")
    try:
        assert again.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert signing.check(again, signing.PRO, a_pro_token(made, serial=2), keys=keys, now=lambda: NOW).serial == 2
        assert [found.name for found in again.workspaces()] == ["Bakery"]
    finally:
        again.close()


def test_with_no_folder_given_the_data_folders_own_env_file_is_read(store, made, root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    assert signing.check(store, signing.PRO, a_pro_token(made), now=lambda: NOW).key == "pro-1"

    (root / ".env").write_text("JOYFILLIA_PUBLIC_KEYS={}\n", encoding="utf-8")
    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), now=lambda: NOW)
    assert caught.value.reason == "env"


# ── the whole way: the stand-in signs, the one client fetches, this module checks (brief 088) ──
#
# The stand-in makes its keys at start-up and writes their public halves in exactly the shape the app
# hands (`JOYFILLIA_PUBLIC_KEYS`); the test hands that text as the app would, with the other three values.
# Nothing is signed here: every thing checked below was made by the stand-in.

_CONTRACT_TESTS = Path(__file__).resolve().parents[1] / "online" / "contract" / "tests"
DAY_S = 86_400


def _contract_conftest():
    """The contract tests' own way of starting the stand-in and of doing what only a test may do."""
    name = "joyfillia_contract_conftest"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, _CONTRACT_TESTS / "conftest.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


@pytest.fixture
def service(tmp_path, monkeypatch):
    """The stand-in, started empty, with its public keys handed to the add-on the way a release hands them."""
    contract = _contract_conftest()
    folder = tmp_path / "standin"
    folder.mkdir()
    proc = contract._start_standin(folder)
    try:
        harness = contract.StandInHarness(folder)
        monkeypatch.setenv("JOYFILLIA_RELEASE", "0")
        monkeypatch.setenv("JOYFILLIA_SERVICE_URL", harness.url)
        monkeypatch.setenv("JOYFILLIA_APP_VERSION", "1.0.0-test.1")
        monkeypatch.setenv("JOYFILLIA_PUBLIC_KEYS", (folder / "public-keys.json").read_text(encoding="utf-8"))
        yield contract.Service(harness)
    finally:
        err = contract._stop_standin(proc)
        assert "Traceback" not in err, "the stand-in failed inside:\n" + err[-4000:]


def _pro_token(service, store, root, email="whole@example.com") -> str:
    paid = service.pay({"id": "evt_whole_000001", "type": "paid", "product": "pro_yearly", "email": email,
                        "amount_cents": 9900})
    assert paid.status == 200, paid
    me = online.computer_id(store)
    return online.Client(home=root).pro_activate(me, "Desk", code=service.pro_code_for(email))["pro_token"]


def _notice(service, root, serial=7) -> str:
    service.harness.set_input("notice", {"serial": serial, "expires_at": service.harness.now() + DAY_S,
                                         "programs_off": ["a-vendor-program"], "lowest_version": "1.0.0"})
    return online.Client(home=root).notices()["notice"]


def _package(service, root) -> dict:
    token = service.sign_in("maker@example.com")
    item = service.call("POST", "/v1/store/submit", {
        "kind": "plugin", "name": "Timer", "line": "A timer for a Session.", "reaches": ["Keeps notes in its own box"],
        "price": {"kind": "free"}, "package": base64.b64encode(b"package bytes").decode(), "maker_name": "A maker"},
        token=token).json["id"]
    assert service.call("POST", f"/v1/queue/{item}/admit", token=service.harness.reviewer_token()).status == 200
    return {"item": item, **online.Client(home=root).store_package(item)}


def refused_whole(store, purpose, text, root, now=None) -> str:
    with pytest.raises(signing.Refused) as caught:
        signing.check(store, purpose, text, home=root, now=now)
    return caught.value.reason


def test_whole_way_a_pro_token_from_the_stand_in_passes(service, store, root):
    token = _pro_token(service, store, root)

    found = signing.check(store, signing.PRO, token, home=root)
    assert found.purpose == "pro" and found.serial >= 1
    assert found.body["computer_id"] == online.computer_id(store) and found.body["plan"] == "yearly"
    assert int(found.ends.timestamp()) - found.body["issued_at"] == 30 * DAY_S
    assert found.body["renew_after"] - found.body["issued_at"] == 7 * DAY_S


def test_whole_way_a_notice_from_the_stand_in_passes(service, store, root):
    found = signing.check(store, signing.NOTICE, _notice(service, root), home=root)

    assert (found.purpose, found.serial) == ("notice", 7)
    assert found.body["programs_off"] == ["a-vendor-program"] and found.body["lowest_version"] == "1.0.0"


def test_whole_way_a_store_package_from_the_stand_in_passes(service, store, root):
    package = _package(service, root)

    found = signing.check(store, signing.STORE, package["signed"], home=root)
    assert found.purpose == "store" and found.body["item_id"] == package["item"]
    assert found.body["sha256"] == hashlib.sha256(base64.b64decode(package["package"])).hexdigest()


def test_whole_way_a_thing_of_one_purpose_is_refused_for_another(service, store, root):
    token, notice, package = _pro_token(service, store, root), _notice(service, root), _package(service, root)["signed"]

    for purpose, text in ((signing.NOTICE, token), (signing.STORE, token), (signing.PRO, notice),
                          (signing.STORE, notice), (signing.PRO, package), (signing.NOTICE, package)):
        assert refused_whole(store, purpose, text, root) == "purpose", purpose


def test_whole_way_a_changed_byte_is_refused(service, store, root):
    token = _pro_token(service, store, root)
    key_id, payload, signature = token.split(".")
    content = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    content["body"]["plan"] = "lifetime"
    changed = base64.urlsafe_b64encode(json.dumps(content).encode()).rstrip(b"=").decode()

    assert refused_whole(store, signing.PRO, f"{key_id}.{changed}.{signature}", root) == "signature"
    for at in (0, len(key_id) + 5, len(token) - 5):
        edited = token[:at] + ("A" if token[at] != "A" else "B") + token[at + 1:]
        assert refused_whole(store, signing.PRO, edited, root), at


def test_whole_way_an_ended_thing_is_refused(service, store, root):
    token = _pro_token(service, store, root)
    ends = signing.check(store, signing.PRO, token, home=root).ends

    assert refused_whole(store, signing.PRO, token, root, now=lambda: ends) == "ended"
    service.harness.set_input("notice", {"serial": 3, "expires_at": service.harness.now() - 1,
                                         "programs_off": [], "lowest_version": "1.0.0"})
    assert refused_whole(store, signing.NOTICE, online.Client(home=root).notices()["notice"], root) == "ended"


def test_whole_way_a_serial_seen_before_is_refused(service, store, root):
    old = _pro_token(service, store, root)
    first = signing.check(store, signing.PRO, old, home=root).serial
    newer = online.Client(home=root).pro_renew(old, online.computer_id(store))["pro_token"]
    assert signing.check(store, signing.PRO, newer, home=root).serial > first

    assert refused_whole(store, signing.PRO, old, root) == "serial"
    assert signing.check(store, signing.NOTICE, _notice(service, root, serial=9), home=root).serial == 9
    assert refused_whole(store, signing.NOTICE, _notice(service, root, serial=8), root) == "serial"


def test_whole_way_an_unknown_key_id_is_refused(service, store, root, monkeypatch):
    token = _pro_token(service, store, root)
    handed = json.loads((service.harness.folder / "public-keys.json").read_text(encoding="utf-8"))
    handed["pro"] = [{**key, "id": "a-key-not-shipped"} for key in handed["pro"]]
    monkeypatch.setenv("JOYFILLIA_PUBLIC_KEYS", json.dumps(handed))

    assert refused_whole(store, signing.PRO, token, root) == "key"


# ── the keys reach this module only through `online.py` (brief 088) ──────────


def test_keys_named_by_another_layer_of_the_engines_loader_refuse_everything(store, made, root, monkeypatch):
    """The `.env` rule lives once, in `online.py`, which also asks the loader's other layers."""
    from hermes_cli import env_loader

    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    monkeypatch.setattr(env_loader, "launch_dotenv_keys", lambda: ("JOYFILLIA_PUBLIC_KEYS",))

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW)
    assert caught.value.reason == "env" and "JOYFILLIA_PUBLIC_KEYS" in str(caught.value)


@pytest.mark.parametrize("name", ["JOYFILLIA_SERVICE_URL", "JOYFILLIA_RELEASE", "JOYFILLIA_APP_VERSION"])
def test_any_handed_value_named_in_env_refuses_everything_signed(store, made, root, monkeypatch, name):
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))
    (root / ".env").write_text(f"{name}=1\n", encoding="utf-8")

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW)
    assert caught.value.reason == "env" and name in str(caught.value) and "signed" in str(caught.value)


def test_the_keys_are_checked_without_a_flag_or_an_address(store, made, root, monkeypatch):
    """A Pro token is checked with no connection; the keys do not wait on the service's address."""
    for other in ("JOYFILLIA_RELEASE", "JOYFILLIA_SERVICE_URL", "JOYFILLIA_APP_VERSION"):
        monkeypatch.delenv(other, raising=False)
    monkeypatch.setenv(signing.KEYS_ENV, handed(pro=[("pro-1", made["pro-1"])]))

    assert signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW).key == "pro-1"


def test_the_keys_text_is_the_one_client_reads(store, made, root, monkeypatch):
    monkeypatch.setenv(signing.KEYS_ENV, "not the keys")
    monkeypatch.setattr(online, "handed_keys_text", lambda **_: handed(pro=[("pro-1", made["pro-1"])]))

    assert signing.check(store, signing.PRO, a_pro_token(made), home=root, now=lambda: NOW).key == "pro-1"
    assert not hasattr(signing, "_named_in_env_file")


# ── checking and remembering are two steps (send-back 1, review 091, finding 1) ──


def for_computer(computer: str):
    return lambda found: found.body.get("computer") == computer


def test_a_token_for_another_computer_raises_nothing_and_the_persons_own_still_passes(store, made, keys):
    """Review 091, finding 1: a token the service signed for another computer, with a higher serial, put
    on the person's connection, must not lock the person's own token out."""
    own = a_pro_token(made, serial=1, body={"computer": "c1", "plan": "monthly"})
    signing.check(store, signing.PRO, own, keys=keys, now=lambda: NOW, accept=for_computer("c1"))
    theirs = a_pro_token(made, serial=5, body={"computer": "c2", "plan": "monthly"})

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, theirs, keys=keys, now=lambda: NOW, accept=for_computer("c1"))
    assert caught.value.reason == "accept"
    assert signing.check(store, signing.PRO, own, keys=keys, now=lambda: NOW, accept=for_computer("c1")).serial == 1


def test_whole_way_a_token_for_another_computer_does_not_lock_out_the_persons_own(service, store, root):
    own = _pro_token(service, store, root)
    me = online.computer_id(store)
    signing.check(store, signing.PRO, own, home=root, accept=lambda found: found.body["computer_id"] == me)
    code = service.pro_code_for("whole@example.com")
    theirs = online.Client(home=root).pro_activate("another-computer-0002", "Laptop", code=code)["pro_token"]

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, theirs, home=root, accept=lambda found: found.body["computer_id"] == me)
    assert caught.value.reason == "accept"
    assert signing.check(store, signing.PRO, own, home=root,
                         accept=lambda found: found.body["computer_id"] == me).body["computer_id"] == me


@pytest.mark.parametrize("answer", [False, None, 1, "yes", [True]], ids=["false", "none", "one", "text", "list"])
def test_only_a_plain_yes_from_accept_remembers(store, made, keys, answer):
    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made, serial=9), keys=keys, now=lambda: NOW, accept=lambda _: answer)
    assert caught.value.reason == "accept"
    assert signing.check(store, signing.PRO, a_pro_token(made, serial=2), keys=keys, now=lambda: NOW).serial == 2


def test_an_exception_from_accept_is_not_trusted_and_nothing_is_remembered(store, made, keys):
    def broken(_found):
        raise KeyError("inside-the-callers-check")

    with pytest.raises(signing.Refused) as caught:
        signing.check(store, signing.PRO, a_pro_token(made, serial=9), keys=keys, now=lambda: NOW, accept=broken)
    assert caught.value.reason == "accept" and "inside-the-callers-check" not in str(caught.value)
    assert signing.check(store, signing.PRO, a_pro_token(made, serial=2), keys=keys, now=lambda: NOW).serial == 2


def test_verify_changes_nothing_and_commit_raises_the_mark(store, made, keys):
    found = signing.verify(store, signing.PRO, a_pro_token(made, serial=9), keys=keys, now=lambda: NOW)
    assert found.serial == 9
    assert signing.verify(store, signing.PRO, a_pro_token(made, serial=5), keys=keys, now=lambda: NOW).serial == 5

    signing.commit(store, found, now=lambda: NOW)
    assert refused(store, signing.PRO, a_pro_token(made, serial=5), keys) == "serial"
    with pytest.raises(signing.Refused) as caught:
        signing.verify(store, signing.PRO, a_pro_token(made, serial=5), keys=keys, now=lambda: NOW)
    assert caught.value.reason == "serial"


def test_verify_refuses_what_check_refuses(store, made, keys):
    for text, purpose, reason in ((a_pro_token(made), signing.NOTICE, "purpose"),
                                  (a_pro_token(made, ends=NOW), signing.PRO, "ended"),
                                  (a_pro_token(made)[:-3] + "AAA", signing.PRO, "signature")):
        with pytest.raises(signing.Refused) as caught:
            signing.verify(store, purpose, text, keys=keys, now=lambda: NOW)
        assert caught.value.reason in {reason, "form"}, purpose


def test_commit_still_refuses_a_serial_that_fell_below_the_mark_in_between(store, made, keys):
    older = signing.verify(store, signing.PRO, a_pro_token(made, serial=3), keys=keys, now=lambda: NOW)
    signing.check(store, signing.PRO, a_pro_token(made, serial=4), keys=keys, now=lambda: NOW)

    with pytest.raises(signing.Refused) as caught:
        signing.commit(store, older, now=lambda: NOW)
    assert caught.value.reason == "serial"


# ── the clock cannot be set back to revive an ended thing (review 091, finding 2) ──


def test_a_clock_set_back_more_than_a_day_is_refused(store, made, keys):
    token = a_pro_token(made, serial=1, ends=NOW + timedelta(days=30))
    signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW + timedelta(days=10))

    assert refused(store, signing.PRO, token, keys, now=NOW + timedelta(days=8)) == "clock"
    assert signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW + timedelta(days=9, hours=1)).serial == 1


def test_an_ended_token_is_not_revived_by_setting_the_clock_back(store, made, keys):
    token = a_pro_token(made, serial=1, ends=NOW + timedelta(days=30))
    signing.check(store, signing.PRO, token, keys=keys, now=lambda: NOW + timedelta(days=29, hours=23))
    assert refused(store, signing.PRO, token, keys, now=NOW + timedelta(days=31)) == "ended"

    assert refused(store, signing.PRO, token, keys, now=NOW + timedelta(days=20)) == "clock"


def test_the_latest_time_counts_across_purposes_and_survives_reopening(root, made, keys):
    first = store_part.BrainStore(root / "joybot")
    notice = signing.sign(made["notice-1"], signing.NOTICE, "notice-1", 1, NOW + timedelta(days=60), {})
    signing.check(first, signing.NOTICE, notice, keys=keys, now=lambda: NOW + timedelta(days=40))
    first.close()

    again = store_part.BrainStore(root / "joybot")
    try:
        token = a_pro_token(made, serial=1, ends=NOW + timedelta(days=30))
        assert refused(again, signing.PRO, token, keys, now=NOW + timedelta(days=5)) == "clock"
    finally:
        again.close()


def test_a_refused_thing_does_not_move_the_latest_time(store, made, keys):
    signing.check(store, signing.PRO, a_pro_token(made, serial=1, ends=NOW + timedelta(days=30)), keys=keys,
                  now=lambda: NOW)
    late = a_pro_token(made, serial=2, ends=NOW + timedelta(days=30))
    with pytest.raises(signing.Refused):
        signing.check(store, signing.PRO, late, keys=keys, now=lambda: NOW + timedelta(days=5), accept=lambda _: False)

    assert signing.check(store, signing.PRO, late, keys=keys, now=lambda: NOW + timedelta(hours=1)).serial == 2


def test_a_latest_time_that_cannot_be_read_refuses_everything(store, made, keys):
    signing.check(store, signing.PRO, a_pro_token(made, serial=1), keys=keys, now=lambda: NOW)
    store.write(lambda db: db.execute("UPDATE signed_serials SET seen_at = 'not a time'"))

    assert refused(store, signing.PRO, a_pro_token(made, serial=1), keys) == "clock"
