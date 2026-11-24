"""The store, on the app's side (stage 7, phase 14a, brief 131).

`shelf.py` lists the store's items, shows an item and a maker, sends Report it, and fetches a package.
A package is someone else's: before anything is opened, its signature (the store key, by
`signing.py`) and its fingerprint (the SHA-256 of the bytes received, equal to what the service signed
and to the item's page) are checked. Every word from the store is read failing closed and handed on
as plain text.

Keys are made here for each run; the stand-in is started the way `test_signing.py` starts it. Nothing
here prints or keeps the process environment.
"""

from __future__ import annotations

import base64
import hashlib
import json
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import part
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from test_online import clean_env, sent
from test_signing import service

online = part("online")
signing = part("signing")
shelf = part("shelf")
store_part = part("store")

NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(days=1)
ITEM = "item-0000001"
BYTES = b"PK\x03\x04 a package's bytes, as the maker packed them"


@pytest.fixture
def store(root: Path):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def made() -> dict[str, Ed25519PrivateKey]:
    return {name: Ed25519PrivateKey.generate() for name in ("store-1", "pro-1", "stranger")}


@pytest.fixture
def keys(made):
    def one(name):
        return [{"id": name, "key": signing.public_key_text(made[name])}]

    return signing.keys_from_text(json.dumps({"store": one("store-1"), "pro": one("pro-1")}))


def card(**more) -> dict:
    return {"id": ITEM, "maker_id": "maker-000001", "kind": "plugin", "name": "Booking calendar",
            "line": "People pick a time; you get a note.", "reaches": ["Keeps notes in its own box"],
            "price": {"kind": "free"}, "checked": True, **more}


def page(data: bytes = BYTES, **more) -> dict:
    return {**card(), "maker_name": "Kagabo Studio", "sha256": hashlib.sha256(data).hexdigest(),
            "versions": [{"version": 1}], **more}


def signed(made, *, data: bytes = BYTES, key="store-1", key_id="store-1", purpose="store", serial=1, **body) -> str:
    said = {"issued_at": int(NOW.timestamp()), "item_id": ITEM, "kind": "plugin", "sha256": hashlib.sha256(data).hexdigest(), "version": 1, **body}
    return signing.sign(made[key], purpose, key_id, serial, LATER, said)


class Store:
    """A service that answers what the test gives it, and keeps what was asked."""

    def __init__(self, *, item=None, package=None, items=None, maker=None):
        self.item, self.package, self.items, self.maker = item, package, items, maker
        self.asked: list[tuple] = []

    def store_item(self, item_id):
        self.asked.append(("item", item_id))
        return self.item

    def store_package(self, item_id):
        self.asked.append(("package", item_id))
        return self.package

    def store_items(self, *, q=None, kind=None):
        self.asked.append(("items", q, kind))
        return self.items

    def store_maker(self, maker_id):
        self.asked.append(("maker", maker_id))
        return self.maker

    def store_report(self, item_id, reason):
        self.asked.append(("report", item_id, reason))
        return {"done": True}


def answer(made, data: bytes = BYTES, **signed_more) -> Store:
    return Store(item=page(data), package={"package": base64.b64encode(data).decode(),
                                           "signed": signed(made, data=data, **signed_more)})


@pytest.fixture
def nothing_opened(monkeypatch, root, store):
    """Fails the test if a zip is opened or a file is made in the data folder beside the store's own."""

    def opened(*_a, **_k):
        raise AssertionError("a package was opened before it was trusted")

    before = {p for p in root.rglob("*")}
    monkeypatch.setattr(zipfile, "ZipFile", opened)
    yield
    made = sorted(str(p) for p in root.rglob("*") if p not in before and "brain" not in p.name)
    assert made == [], made


def fetch(store, client, keys, item_id=ITEM):
    return shelf.fetch(store, client, item_id, keys=keys, now=lambda: NOW)


def refused(store, client, keys, item_id=ITEM) -> str:
    with pytest.raises(shelf.Refused) as caught:
        fetch(store, client, keys, item_id)
    assert str(caught.value)
    return caught.value.reason


def serial(store) -> int | None:
    rows = store.read("SELECT serial FROM signed_serials WHERE purpose = 'store'")
    return rows[0][0] if rows else None


# ── a package is trusted only when its signature and its fingerprint pass ────


def test_a_signed_package_with_its_fingerprint_passes(store, made, keys, nothing_opened):
    got = fetch(store, answer(made), keys)

    assert (got.item_id, got.kind, got.version, got.data) == (ITEM, "plugin", 1, BYTES)
    assert got.sha256 == hashlib.sha256(BYTES).hexdigest()
    assert serial(store) == 1


def test_an_unsigned_package_is_refused_before_anything_is_opened(store, made, keys, nothing_opened):
    for package in ({"package": base64.b64encode(BYTES).decode()},
                    {"package": base64.b64encode(BYTES).decode(), "signed": ""},
                    {"package": base64.b64encode(BYTES).decode(), "signed": None}):
        client = Store(item=page(), package=package)
        assert refused(store, client, keys) == "unsigned"
    assert serial(store) is None


def test_a_package_changed_after_it_was_signed_is_refused_before_anything_is_opened(store, made, keys, nothing_opened):
    client = answer(made)
    changed = BYTES[:-1] + b"!"
    client.package["package"] = base64.b64encode(changed).decode()
    client.item = page(changed)  # even when the item's page was changed to match

    assert refused(store, client, keys) == "fingerprint"
    assert serial(store) is None


def test_a_signed_line_changed_by_one_byte_is_refused(store, made, keys, nothing_opened):
    client = answer(made)
    line = client.package["signed"]
    cut = line.rindex(".") + 3
    client.package["signed"] = line[:cut] + ("A" if line[cut] != "A" else "B") + line[cut + 1:]

    assert refused(store, client, keys) in {"signature", "form"}


def test_a_package_signed_by_a_key_that_is_not_the_stores_is_refused(store, made, keys, nothing_opened):
    assert refused(store, answer(made, key="stranger"), keys) == "signature"  # a stranger under the store's id
    assert refused(store, answer(made, key="stranger", key_id="stranger"), keys) == "key"  # an unknown id
    assert refused(store, answer(made, key="pro-1", key_id="pro-1"), keys) == "purpose"  # the Pro key
    assert refused(store, answer(made, purpose="pro"), keys) == "purpose"  # the store key, saying Pro
    assert serial(store) is None


def test_a_package_whose_fingerprint_differs_is_refused_before_anything_is_opened(store, made, keys, nothing_opened):
    other = hashlib.sha256(b"another package").hexdigest()

    assert refused(store, answer(made, sha256=other), keys) == "fingerprint"  # signed for other bytes
    client = answer(made)
    client.item = page(b"another package")  # the item's page names other bytes
    assert refused(store, client, keys) == "fingerprint"
    assert serial(store) is None


def test_a_package_signed_for_another_item_or_kind_is_refused(store, made, keys, nothing_opened):
    assert refused(store, answer(made, item_id="item-0000002"), keys) == "fingerprint"
    assert refused(store, answer(made, kind="prompt"), keys) == "fingerprint"
    assert refused(store, answer(made, more="a field"), keys) == "fingerprint"
    assert refused(store, answer(made, issued_at="today"), keys) == "fingerprint"
    assert serial(store) is None


def test_an_older_package_after_a_newer_one_is_refused(store, made, keys, nothing_opened):
    fetch(store, answer(made, serial=5), keys)

    assert refused(store, answer(made, serial=4), keys) == "serial"


def test_a_refused_package_does_not_raise_the_serial(store, made, keys, nothing_opened):
    fetch(store, answer(made, serial=3), keys)
    refused(store, answer(made, serial=9, sha256="0" * 64), keys)

    assert serial(store) == 3
    assert fetch(store, answer(made, serial=4), keys).version == 1


def test_a_package_that_cannot_be_read_is_refused(store, made, keys, nothing_opened):
    good = answer(made)
    for package in (None, [], "text", {"package": "not base64!", "signed": good.package["signed"]},
                    {"package": base64.b64encode(BYTES).decode() + "\n", "signed": good.package["signed"]},
                    {**good.package, "more": 1}, {"package": 7, "signed": good.package["signed"]}):
        client = answer(made)
        client.package = package
        assert refused(store, client, keys) in {"unreadable", "unsigned"}


def test_a_package_larger_than_the_contract_allows_is_refused_unread(store, made, keys, monkeypatch, nothing_opened):
    monkeypatch.setattr(shelf, "MOST_BYTES", 16)
    assert refused(store, answer(made), keys) == "too-large"


def test_the_service_gone_quiet_is_the_add_ons_sentence(store, keys, nothing_opened):
    class Away(Store):
        def store_item(self, item_id):
            raise online.Problem("unreachable", online.UNREACHABLE)

    with pytest.raises(online.Problem) as caught:
        fetch(store, Away(), keys)
    assert str(caught.value) == online.UNREACHABLE


def test_a_store_that_cannot_be_written_is_a_refusal(made, keys, nothing_opened):
    class Locked:
        def read(self, *_a, **_k):
            return []

        def write(self, _work):
            raise RuntimeError("the store is locked")

    assert refused(Locked(), answer(made), keys) == "unreadable"


def test_an_item_id_that_is_not_an_id_is_refused_before_asking(store, made, keys, nothing_opened):
    client = answer(made)
    for item_id in ("", "../items", "a b", "x" * 65, None, 7):
        assert refused(store, client, keys, item_id) == "id"
    assert client.asked == []


# ── what the store says is read failing closed, as plain text ────────────────


def test_the_list_keeps_only_cards_it_can_fully_read():
    good = card()
    bad = [card(checked=False), card(kind="script"), card(name=""), card(name="x" * 81), card(reaches="all"),
           card(reaches=["x" * 81]), card(price={"kind": "maker_site", "url": "http://maker.example/buy"}),
           card(price={"kind": "maker_site", "url": "https://user:pw@maker.example/buy"}),
           card(price={"kind": "paid"}), card(more="field"), card(id="../x"), {**card(), "name": None}, "a card"]
    client = Store(items={"items": [good, *bad]})

    shown = shelf.items(client, q="cal", kind="plugin")

    assert [c["id"] for c in shown["items"]] == [ITEM]
    assert shown["left_out"] == len(bad)
    assert client.asked == [("items", "cal", "plugin")]


def test_a_list_that_cannot_be_read_is_refused():
    for items in (None, [], {"items": "x"}, {"items": [], "more": 1}):
        with pytest.raises(shelf.Refused):
            shelf.items(Store(items=items))


def test_words_from_the_store_are_plain_text_without_controls_or_direction_marks():
    sly = card(name="Booking\u202ecalendar\u200b", line="<b>bold</b>\x07 line\r\nnext")
    shown = shelf.items(Store(items={"items": [sly]}))["items"][0]

    assert shown["name"] == "Bookingcalendar"
    assert shown["line"] == "<b>bold</b> line next"  # kept as text: the screen shows it as text, never HTML


def test_a_maker_site_price_shows_its_address_and_host():
    shown = shelf.items(Store(items={"items": [card(price={"kind": "maker_site", "url": "https://maker.example/buy"})]}))
    assert shown["items"][0]["price"] == {"kind": "maker_site", "url": "https://maker.example/buy", "host": "maker.example"}


def test_an_item_page_is_read_whole_or_refused():
    shown = shelf.item(Store(item=page()), ITEM)
    assert shown["maker_name"] == "Kagabo Studio" and shown["versions"] == [{"version": 1}]
    assert shown["sha256"] == hashlib.sha256(BYTES).hexdigest()

    for bad in (page(sha256="nothex"), page(versions="1"), page(versions=[{"version": 1, "x": 2}]),
                page(maker_name="x" * 81), page(checked=False), page(id="item-0000002"), None):
        with pytest.raises(shelf.Refused):
            shelf.item(Store(item=bad), ITEM)


def test_a_maker_page_is_read_whole_or_refused():
    maker = {"id": "maker-000001", "name": "Kagabo Studio", "about": "We make calendars.", "items": [card(), card(kind="x")]}
    shown = shelf.maker(Store(maker=maker), "maker-000001")
    assert shown["name"] == "Kagabo Studio" and [c["id"] for c in shown["items"]] == [ITEM]
    assert shown["left_out"] == 1

    for bad in ({**maker, "about": "x" * 501}, {**maker, "id": "maker-000002"}, {**maker, "more": 1}, None):
        with pytest.raises(shelf.Refused):
            shelf.maker(Store(maker=bad), "maker-000001")


# ── Report it ────────────────────────────────────────────────────────────────


def test_report_it_sends_the_id_and_the_reason_and_nothing_else():
    client = Store()
    assert shelf.report(client, ITEM, "  It asks for my bank password.  ") == {"done": True}
    assert client.asked == [("report", ITEM, "It asks for my bank password.")]


def test_report_it_refuses_before_sending_what_the_contract_does_not_take():
    client = Store()
    for item_id, reason in ((ITEM, ""), (ITEM, "   "), (ITEM, "x" * 501), (ITEM, None), ("../x", "why"), (None, "why")):
        with pytest.raises(shelf.Refused):
            shelf.report(client, item_id, reason)
    assert client.asked == []


# ── the whole way, with the stand-in ─────────────────────────────────────────


def _admitted(service, data: bytes, *, kind="plugin", name="Timer") -> str:
    token = service.sign_in("maker@example.com")
    item = service.call("POST", "/v1/store/submit", {
        "kind": kind, "name": name, "line": "A timer for a Session.", "reaches": ["Keeps notes in its own box"],
        "price": {"kind": "free"}, "package": base64.b64encode(data).decode(), "maker_name": "A maker"},
        token=token).json["id"]
    assert service.call("POST", f"/v1/queue/{item}/admit", token=service.harness.reviewer_token()).status == 200
    return item


def test_whole_way_an_item_from_the_stand_in_is_listed_shown_and_fetched(service, store, root):
    item = _admitted(service, BYTES)
    client = online.Client(home=root)

    listed = shelf.items(client)
    assert [c["id"] for c in listed["items"]] == [item] and listed["left_out"] == 0
    shown = shelf.item(client, item)
    assert shown["maker_name"] == "A maker"
    assert shelf.maker(client, shown["maker_id"])["items"][0]["id"] == item

    got = shelf.fetch(store, client, item, home=root)
    assert got.data == BYTES and got.item_id == item and got.kind == "plugin"


def test_whole_way_two_fetches_in_a_row_both_pass(service, store, root):
    first, second = _admitted(service, BYTES), _admitted(service, b"PK\x03\x04 another", name="Clock")
    client = online.Client(home=root)

    assert shelf.fetch(store, client, first, home=root).data == BYTES
    assert shelf.fetch(store, client, second, home=root).data == b"PK\x03\x04 another"
    assert shelf.fetch(store, client, first, home=root).data == BYTES  # served again, signed again


def test_whole_way_report_it_sends_only_an_id_and_a_reason(service, root, sent):
    item = _admitted(service, BYTES)
    sent.clear()

    assert shelf.report(online.Client(home=root), item, "It asks for my bank password.") == {"done": True}

    [request] = sent
    assert (request["method"], request["path"]) == ("POST", "/v1/store/report")
    assert json.loads(request["body"]) == {"item_id": item, "reason": "It asks for my bank password."}
    assert "authorization" not in {name.lower() for name in request["headers"]}
    stored = service.harness.stored_text()
    assert "It asks for my bank password." in stored


# ── the doors ────────────────────────────────────────────────────────────────

from test_api import api, client


@pytest.fixture
def door_sent(monkeypatch):
    """Every request the doors' own copy of `online.py` sends, caught and then really sent."""
    caught: list[dict] = []
    doors_online = api._part("online")
    real = doors_online._exchange

    def spy(url, method, path, headers, body, *rest, **kw):
        caught.append({"method": method, "path": path, "headers": dict(headers), "body": body})
        return real(url, method, path, headers, body, *rest, **kw)

    monkeypatch.setattr(doors_online, "_exchange", spy)
    return caught


def test_doors_list_show_and_report_through_the_add_on(service, client, root, door_sent):
    item = _admitted(service, BYTES)

    listed = client.get("/online/store/items", params={"kind": "plugin"}).json()
    assert [c["id"] for c in listed["items"]] == [item]
    shown = client.get(f"/online/store/items/{item}").json()
    assert shown["maker_name"] == "A maker" and shown["checked"] is True
    assert client.get(f"/online/store/makers/{shown['maker_id']}").json()["name"] == "A maker"

    door_sent.clear()
    assert client.post("/online/store/report", json={"item_id": item, "reason": "Spam."}).json() == {"done": True}
    assert [json.loads(r["body"]) for r in door_sent] == [{"item_id": item, "reason": "Spam."}]


def test_doors_refuse_with_the_add_ons_sentence(service, client, door_sent):
    extra = client.post("/online/store/report", json={"item_id": ITEM, "reason": "Spam.", "email": "me@example.com"})
    assert extra.status_code == 422
    empty = client.post("/online/store/report", json={"item_id": ITEM, "reason": " "})
    assert (empty.status_code, empty.json()["detail"]) == (422, "Say what is wrong with it.")
    assert door_sent == []
    missing = client.get("/online/store/items/nothing-here")
    assert missing.status_code == 422 and "not_found" not in missing.text
    assert client.get("/online/store/items", params={"kind": "script"}).status_code == 422
