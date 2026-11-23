"""The add-on's one client of the online service (stage 7, phase 2, brief 078).

Every call the add-on makes to the online service goes through `online.py`. These tests start the
stand-in the way the contract's own tests do (`online/contract/tests/conftest.py`: a free port of
127.0.0.1, an empty database in a temporary folder, stopped after), catch every request `online.py`
sends, and compare it with the contract's list of fields. The values the app hands at spawn are set
for each test with `monkeypatch`; nothing here prints or keeps the process environment.
"""

from __future__ import annotations

import base64
import datetime
import importlib.util
import json
import re
import socket
import ssl
import sys
import threading
import time
from pathlib import Path

import pytest
from conftest import part

online = part("online")
store_part = part("store")

_CONTRACT_TESTS = Path(__file__).resolve().parents[1] / "online" / "contract" / "tests"
_CONTRACT_MD = _CONTRACT_TESTS.parent / "v1.md"


def _contract_conftest():
    """The contract tests' own way of starting the stand-in and of doing what only a test may do."""
    name = "joyfillia_contract_conftest"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, _CONTRACT_TESTS / "conftest.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


contract = _contract_conftest()

PC1 = "computer-one-0000001"
EVERY_NAME = ("JOYFILLIA_RELEASE", "JOYFILLIA_SERVICE_URL", "JOYFILLIA_PUBLIC_KEYS", "JOYFILLIA_APP_VERSION")


# ── the values the app hands, and the stand-in ───────────────────────────────


@pytest.fixture
def clean_env(monkeypatch):
    """No value the app hands, whatever the shell running the tests had."""
    for name in EVERY_NAME:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def hand(monkeypatch, *, release: str | None = "0", url: str | None = None, version: str | None = "1.0.0-test.1"):
    for name, value in (("JOYFILLIA_RELEASE", release), ("JOYFILLIA_SERVICE_URL", url),
                        ("JOYFILLIA_APP_VERSION", version)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)


@pytest.fixture
def standin(tmp_path):
    folder = tmp_path / "standin"
    folder.mkdir()
    proc = contract._start_standin(folder)
    try:
        harness = contract.StandInHarness(folder)
        yield contract.Service(harness)
    finally:
        err = contract._stop_standin(proc)
        assert "Traceback" not in err, "the stand-in failed inside:\n" + err[-4000:]


@pytest.fixture
def sent(monkeypatch):
    """Every request `online.py` sends, caught on its way out and then really sent."""
    caught: list[dict] = []
    real = online._exchange

    def spy(url, method, path, headers, body, *rest, **kw):
        caught.append({"method": method, "path": path, "headers": dict(headers), "body": body})
        return real(url, method, path, headers, body, *rest, **kw)

    monkeypatch.setattr(online, "_exchange", spy)
    return caught


@pytest.fixture
def client(clean_env, standin, root):
    hand(clean_env, release="0", url=standin.url)
    return online.Client(home=root)


def problem(call) -> online.Problem:
    with pytest.raises(online.Problem) as caught:
        call()
    return caught.value


def outcome(call):
    """A call's answer, or its refusal: the scenario goes on either way."""
    try:
        return call()
    except online.Problem as refused:
        return refused


# ── the contract's own list ──────────────────────────────────────────────────


def test_online_keeps_the_contracts_own_list_of_fields():
    written = contract.contract_fields()
    for call in online.CALLS:
        assert online.FIELDS.get(call) == written.get(call), call
    for call in written:
        if call in online.CALLS:
            assert call in online.FIELDS, call


def test_every_call_online_makes_is_in_the_written_contract_and_none_it_must_not():
    table = set(re.findall(r"^\| `((?:GET|POST|PUT|DELETE) /[^`]+)` \|", _CONTRACT_MD.read_text(encoding="utf-8"), re.MULTILINE))
    assert set(online.CALLS) <= table
    # The engine's call, the payment company's, the website's and the reviewer's are never the add-on's.
    for never in ("POST /v1/models/chat/completions", "POST /v1/payments/callback", "POST /v1/pro/replace-code",
                  "GET /v1/queue", "POST /v1/queue/{id}/admit", "POST /v1/queue/{id}/refuse", "GET /queue"):
        assert never not in online.CALLS
    assert len(online.CALLS) >= 36


# ── every request body, caught and compared ──────────────────────────────────


def _drive_every_call(c: online.Client, standin, store) -> set[str]:
    """Every call `online.py` makes, against the stand-in, the way the phases after this one will.
    Returns the calls made. A refusal from the service is part of the scenario, not a failure."""
    me = online.computer_id(store)
    email = "owner@example.com"
    asked = c.code(email, computer_name="Desk")
    token = c.sign_in(asked["request_id"], standin.code_for(email), me)["account_token"]
    c.account(token)

    paid = standin.pay({"id": "evt_pro_0001", "type": "paid", "product": "pro_yearly", "email": email,
                        "amount_cents": 9900})
    assert paid.status == 200, paid
    pro_code = standin.pro_code_for(email)
    pro_token = c.pro_activate(me, "Desk", code=pro_code)["pro_token"]
    outcome(lambda: c.pro_activate(me, "Desk", token=token, move=False))
    c.pro_renew(pro_token, me)
    outcome(lambda: c.pro_release(me, pro_token=pro_token))

    c.credits_prices()
    c.credits_token(token, me)
    outcome(lambda: c.credits_starter(token, me))
    c.credits_charges(token, ["req_0000000001", "req_0000000002"])

    page = base64.b64encode(b"<h1>Hello</h1>").decode()
    link = c.links_publish(token, "A page", [{"path": "index.html", "data": page}])
    c.links_update(token, link["id"], [{"path": "index.html", "data": page}], title="A page, again")
    c.links(token)
    c.links_delete(token, link["id"])

    live = c.live_open(token, 1, "plum-river-42", title="Preview")
    c.live_next(live["ticket"], live["id"], 0)
    outcome(lambda: c.live_answer(live["ticket"], live["id"], "req_none", 200, headers={"X-A": "b"}, body=""))
    c.live_close(token, live["id"])

    package = base64.b64encode(b"a plugin's packed bytes").decode()
    submitted = c.store_submit(token, "plugin", "timer", "Keeps time", ["Keeps notes in its own box"],
                               {"kind": "free"}, package, maker_name="Maya", maker_about="Makes things")
    admitted = contract.request(standin.url, "POST", f"/v1/queue/{submitted['id']}/admit",
                                token=standin.harness.reviewer_token())
    assert admitted.status == 200, admitted
    items = c.store_items(q="timer", kind="plugin")["items"]
    item = c.store_item(items[0]["id"])
    c.store_package(items[0]["id"])
    c.store_maker(item["maker_id"])
    c.store_report(items[0]["id"], "It asks for too much.")

    c.sync_put(token, "timer", package)
    c.sync_plugins(token)
    c.sync_get(token, "timer")

    friend = "friend@example.com"
    asked = c.code(friend)
    friend_token = c.sign_in(asked["request_id"], standin.code_for(friend), "computer-two-0000002")["account_token"]
    c.share_plugin(token, "timer", [friend])
    shared = c.shared_plugins(friend_token)["plugins"]
    c.shared_get(friend_token, shared[0]["id"])
    c.shared_delete(friend_token, shared[0]["id"])
    c.sync_delete(token, "timer")

    outcome(lambda: c.broker_call(token, "calendar", "list", input={"day": "today"}))
    c.broker_connect(token, "calendar")
    c.notices()

    c.sign_out(friend_token, everywhere=True)
    standin.harness.advance(3600)  # past the hour's limit on codes for one email
    asked = c.code(email)
    c.delete_account(token, asked["request_id"], standin.code_for(email))
    return set(online.CALLS)


def _call_of(method: str, path: str) -> str:
    """The contract's name of a call, from the path that was sent."""
    bare = path.split("?", 1)[0]
    for call in online.CALLS:
        m, template = call.split(" ", 1)
        if m == method and re.fullmatch(re.sub(r"\\\{[a-z_]+\\\}", "[^/]+", re.escape(template)), bare):
            return call
    raise AssertionError(f"{method} {bare} is no call of the contract")


def test_every_request_body_is_caught_and_compared_with_the_contracts_list(client, standin, sent, root):
    store = store_part.BrainStore(root / "joybot")
    try:
        _drive_every_call(client, standin, store)
    finally:
        store.close()
    written = contract.contract_fields()
    made = set()
    for request in sent:
        call = _call_of(request["method"], request["path"])
        made.add(call)
        assert request["headers"]["Joyfillia-Version"] == "1.0.0-test.1"
        if call in written:
            body = json.loads(request["body"])
            assert set(written[call]["required"]) <= set(body), call
            assert set(body) <= set(written[call]["required"]) | set(written[call]["optional"]), call
        else:
            assert request["body"] is None, call
    assert made == set(online.CALLS), sorted(set(online.CALLS) - made)


def test_a_field_the_contract_does_not_list_is_never_sent(client, sent):
    found = problem(lambda: client._call("POST /v1/account/code", body={"email": "a@example.com", "memory": "x"}))
    assert found.code == "not_in_contract"
    found = problem(lambda: client._call("POST /v1/account/sign-in", body={"code": "12345678"}))
    assert found.code == "not_in_contract"
    found = problem(lambda: client._call("GET /v1/account", token="acc_x", body={"email": "a@example.com"}))
    assert found.code == "not_in_contract"
    found = problem(lambda: client._call("POST /v1/models/chat/completions", body={}))
    assert found.code == "not_in_contract"
    assert sent == []


@pytest.mark.parametrize("bad", ["../account", "a/b", "", "a b", "x" * 200, "%2e%2e", "a?b", "a#b", "été"],
                         ids=["dotdot", "slash", "empty", "space", "long", "encoded", "query", "fragment", "accent"])
def test_a_path_part_that_is_not_a_plain_id_is_never_sent(client, sent, bad):
    found = problem(lambda: client.links_delete("acc_x", bad))
    assert found.code == "not_in_contract"
    assert sent == []


@pytest.mark.parametrize("bad", ["acc_x\r\nX-Other: 1", "acc x", "", "acc_é"], ids=["newline", "space", "empty", "accent"])
def test_a_token_that_could_break_the_request_is_never_sent(client, sent, bad):
    assert problem(lambda: client.account(bad)).code == "not_in_contract"
    assert sent == []


# ── a key and a Memory stay on this computer ─────────────────────────────────


def test_a_key_and_a_memory_put_in_the_store_first_appear_in_no_request(client, standin, sent, root):
    made_up_key = "sk-or-v1-" + "7f3a9c1e5b2d4086" * 4
    memory_text = "Our biggest client is Lantern Bakery, and they pay on the 3rd"
    (root / ".env").write_text(f"OPENROUTER_API_KEY={made_up_key}\n", encoding="utf-8")
    store = store_part.BrainStore(root / "joybot")
    try:
        store.record(text=memory_text, layer="company", workspace_id=None, recorded_by="owner",
                     stated_by_owner=True, source_kind="owner")
        store.write(lambda db: db.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ("a.key", made_up_key)))
        _drive_every_call(client, standin, store)
    finally:
        store.close()
    assert sent
    for request in sent:
        seen = request["path"] + json.dumps(request["headers"]) + (request["body"] or b"").decode("utf-8", "replace")
        for secret in (made_up_key, memory_text, "Lantern Bakery"):
            assert secret not in seen, request["method"] + " " + request["path"]
    held = standin.harness.stored_text()
    for secret in (made_up_key, memory_text, "Lantern Bakery"):
        assert secret not in held


# ── the address, and the release flag ────────────────────────────────────────


def test_an_override_of_the_address_is_refused_when_the_flag_says_release(clean_env, standin, sent, root):
    hand(clean_env, release="1", url=standin.url, version="1.0.0")
    c = online.Client(home=root)
    found = problem(lambda: c.credits_prices())
    assert found.code == "address"
    assert str(found) == online.RELEASE_ONLY_ITS_OWN
    assert problem(lambda: c.code("a@example.com")).code == "address"
    assert sent == []


@pytest.mark.parametrize("url", ["http://service.joyfillia.example", "http://[::1]:8080", "http://localhost:8080"],
                         ids=["plain-http", "loopback-six", "localhost"])
def test_a_release_takes_only_an_https_address_that_is_not_this_computer(clean_env, root, url):
    hand(clean_env, release="1", url=url, version="1.0.0")
    assert problem(lambda: online.handed(home=root)).code == "address"


def test_a_release_takes_the_address_it_was_handed(clean_env, root):
    hand(clean_env, release="1", url="https://service.joyfillia.example", version="1.0.0")
    found = online.handed(home=root)
    assert found.release is True
    assert found.url == "https://service.joyfillia.example"
    assert found.test_service is False


@pytest.mark.parametrize("url", ["https://service.joyfillia.example", "http://localhost:9000", "http://127.0.0.2:9000",
                                 "http://10.0.0.5:9000", "http://user@127.0.0.1:9000", "http://127.0.0.1:9000/v1",
                                 "http://127.0.0.1:9000/?a=b", "http://127.0.0.1:9000/#x", "ftp://127.0.0.1:9000",
                                 "http://127.0.0.1:9000\n", "http://127.0.0.1:99999", "http://0x7f000001:9000"],
                         ids=["public", "localhost", "loopback-two", "private", "user", "path", "query", "fragment",
                              "ftp", "newline", "bad-port", "hex"])
def test_an_override_is_refused_when_it_is_not_this_computers_address(clean_env, root, url):
    hand(clean_env, release="0", url=url)
    found = problem(lambda: online.handed(home=root))
    assert found.code == "address"
    assert str(found) in (online.TEST_ONLY_THIS_COMPUTER, online.ADDRESS_UNREADABLE)


@pytest.mark.parametrize("url", ["http://127.0.0.1:9000", "http://127.0.0.1:9000/", "https://127.0.0.1:9000",
                                 "http://[::1]:9000"], ids=["four", "slash", "https", "six"])
def test_a_test_copy_takes_this_computers_own_address(clean_env, root, url):
    hand(clean_env, release="0", url=url)
    found = online.handed(home=root)
    assert found.release is False and found.test_service is True


@pytest.mark.parametrize("flag", [None, "", "yes", "true", "1\n", " 1", "2"], ids=["none", "empty", "yes", "true", "newline", "space", "two"])
def test_a_release_flag_that_cannot_be_read_turns_every_call_off(clean_env, root, flag):
    hand(clean_env, release=flag, url="http://127.0.0.1:9000")
    found = problem(lambda: online.handed(home=root))
    assert found.code == "release"
    assert str(found) == online.FLAG_UNREADABLE


def test_no_address_turns_every_call_off(clean_env, root):
    hand(clean_env, release="1", url=None, version="1.0.0")
    assert str(problem(lambda: online.handed(home=root))) == online.NO_ADDRESS


@pytest.mark.parametrize("version", [None, "1.0", "1.0.0\n", "v1.0.0", "1.0.0-" + "a" * 40], ids=["none", "short", "newline", "v", "long"])
def test_a_release_with_no_readable_version_is_off(clean_env, root, version):
    hand(clean_env, release="1", url="https://service.joyfillia.example", version=version)
    assert problem(lambda: online.handed(home=root)).code == "version"


def test_a_test_copy_with_no_version_names_itself_a_development_copy(clean_env, root):
    hand(clean_env, release="0", url="http://127.0.0.1:9000", version=None)
    assert online.handed(home=root).version == online.DEVELOPMENT_VERSION


# ── `.env`, and the engine's other layers, naming the values ─────────────────

_EVERY_CALL = (
    lambda c: c.code("a@example.com"), lambda c: c.sign_in("req", "12345678", PC1), lambda c: c.account("acc_x"),
    lambda c: c.sign_out("acc_x"), lambda c: c.delete_account("acc_x", "req", "12345678"),
    lambda c: c.pro_activate(PC1, "Desk", code="JF-AAAA-AAAA-AAAA-AAAA"), lambda c: c.pro_renew({}, PC1),
    lambda c: c.pro_release(PC1, token="acc_x"), lambda c: c.credits_prices(), lambda c: c.credits_token("acc_x", PC1),
    lambda c: c.credits_starter("acc_x", PC1), lambda c: c.credits_charges("acc_x", ["r1"]),
    lambda c: c.links_publish("acc_x", "t", []), lambda c: c.links_update("acc_x", "l1", []),
    lambda c: c.links_delete("acc_x", "l1"), lambda c: c.links("acc_x"), lambda c: c.live_open("acc_x", 2, "plum-river-42"),
    lambda c: c.live_close("acc_x", "l1"), lambda c: c.live_next("live_x", "l1", 0),
    lambda c: c.live_answer("live_x", "l1", "r1", 200), lambda c: c.store_items(), lambda c: c.store_item("i1"),
    lambda c: c.store_package("i1"), lambda c: c.store_maker("m1"), lambda c: c.store_report("i1", "why"),
    lambda c: c.store_submit("acc_x", "plugin", "n", "l", [], {"kind": "free"}, ""), lambda c: c.sync_plugins("acc_x"),
    lambda c: c.sync_get("acc_x", "timer"), lambda c: c.sync_put("acc_x", "timer", ""), lambda c: c.sync_delete("acc_x", "timer"),
    lambda c: c.share_plugin("acc_x", "timer", ["a@example.com"]), lambda c: c.shared_plugins("acc_x"),
    lambda c: c.shared_get("acc_x", "s1"), lambda c: c.shared_delete("acc_x", "s1"), lambda c: c.broker_connect("acc_x", "a"),
    lambda c: c.broker_call("acc_x", "a", "b"), lambda c: c.notices(),
)


def test_every_call_is_in_the_list_the_env_test_runs():
    assert len(_EVERY_CALL) == len(online.CALLS)


def test_env_naming_the_address_makes_every_call_refuse_with_the_sentence(client, standin, sent, root):
    (root / ".env").write_text(f"JOYFILLIA_SERVICE_URL={standin.url}\n", encoding="utf-8")
    for call in _EVERY_CALL:
        found = problem(lambda: call(client))
        assert found.code == "env"
        assert str(found) == online.env_sentence("JOYFILLIA_SERVICE_URL", online.WHERE_DATA_FOLDER_ENV)
    assert sent == []


@pytest.mark.parametrize("name", EVERY_NAME)
def test_env_naming_any_handed_value_turns_the_client_off(client, root, sent, name):
    (root / ".env").write_text(f"{name}=x\n", encoding="utf-8")
    assert problem(lambda: client.credits_prices()).code == "env"
    assert sent == []


@pytest.mark.parametrize("text", [
    "﻿JOYFILLIA_SERVICE_URL=http://127.0.0.1:1\n",
    "export JOYFILLIA_SERVICE_URL=http://127.0.0.1:1\n",
    "'JOYFILLIA_SERVICE_URL'=http://127.0.0.1:1\n",
    "\tJOYFILLIA_RELEASE=0\n",
    "joyfillia_release=0\n",
], ids=["bom", "export", "quoted", "tab", "lower"])
def test_env_naming_a_value_in_any_form_the_engine_reads_turns_the_client_off(client, root, sent, text):
    (root / ".env").write_text(text, encoding="utf-8")
    assert problem(lambda: client.credits_prices()).code == "env"
    assert sent == []


def test_env_in_utf16_naming_a_value_turns_the_client_off(client, root, sent):
    (root / ".env").write_bytes("JOYFILLIA_SERVICE_URL=http://127.0.0.1:1\n".encode("utf-16"))
    assert problem(lambda: client.credits_prices()).code == "env"
    assert sent == []


def test_an_env_that_cannot_be_read_turns_the_client_off(client, root, sent):
    (root / ".env").mkdir()
    assert problem(lambda: client.credits_prices()).code == "env"
    assert sent == []


def test_an_env_naming_other_keys_only_leaves_the_client_on(client, root):
    (root / ".env").write_text("OPENROUTER_API_KEY=sk-or-v1-made-up\nJOYFILLIA_OTHER=1\n", encoding="utf-8")
    assert "models" in client.credits_prices()


@pytest.mark.parametrize("layer", ["launch_dotenv_keys", "managed_dotenv_keys", "source_supplied_names"])
def test_a_value_set_by_another_layer_of_the_engines_loader_turns_the_client_off(client, sent, monkeypatch, layer):
    from hermes_cli import env_loader

    monkeypatch.setattr(env_loader, layer, lambda: ("JOYFILLIA_PUBLIC_KEYS",))
    found = problem(lambda: client.credits_prices())
    assert found.code == "env"
    assert "JOYFILLIA_PUBLIC_KEYS" in str(found)
    assert sent == []


def test_when_the_engines_loader_cannot_be_asked_the_client_is_off(client, sent, monkeypatch):
    from hermes_cli import env_loader

    def broken():
        raise RuntimeError("no")

    monkeypatch.setattr(env_loader, "source_supplied_names", broken)
    assert problem(lambda: client.credits_prices()).code == "env"
    assert sent == []


def test_the_active_data_folder_is_read_as_well_as_the_launch_one(clean_env, standin, tmp_path, sent):
    launch, active = tmp_path / "launch", tmp_path / "active"
    launch.mkdir()
    active.mkdir()
    (active / ".env").write_text("JOYFILLIA_SERVICE_URL=http://127.0.0.1:1\n", encoding="utf-8")
    hand(clean_env, release="0", url=standin.url)
    c = online.Client(homes=[launch, active])
    assert problem(lambda: c.credits_prices()).code == "env"
    assert sent == []


# ── a service that does not answer, or answers what cannot be read ───────────


def _silent_listener():
    """A port that takes the connection and never answers."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)
    return listener


def test_a_service_that_does_not_answer_ends_in_the_addons_own_sentence(clean_env, root):
    listener = _silent_listener()
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=0.5).credits_prices())
    finally:
        listener.close()
    assert found.code == "unreachable"
    assert str(found) == online.UNREACHABLE


def test_a_closed_port_ends_in_the_addons_own_sentence(clean_env, root):
    listener = _silent_listener()
    port = listener.getsockname()[1]
    listener.close()
    hand(clean_env, release="0", url=f"http://127.0.0.1:{port}")
    found = problem(lambda: online.Client(home=root, timeout=2).credits_prices())
    assert found.code == "unreachable"
    assert str(found) == online.UNREACHABLE


def test_a_service_that_hangs_up_without_answering_ends_in_the_addons_own_sentence(clean_env, root):
    listener = _silent_listener()

    def hang_up():
        try:
            conn, _ = listener.accept()
        except OSError:
            return
        conn.recv(65536)
        conn.close()

    threading.Thread(target=hang_up, daemon=True).start()
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=2).credits_prices())
    finally:
        listener.close()
    assert found.code == "unreachable"
    assert str(found) == online.UNREACHABLE


def _read_request(conn) -> None:
    """Reads one request to its end: the headers, then `Content-Length` bytes of body."""
    data = b""
    while b"\r\n\r\n" not in data:
        piece = conn.recv(65536)
        if not piece:
            return
        data += piece
    head, _, body = data.partition(b"\r\n\r\n")
    found = re.search(rb"(?im)^content-length:\s*(\d+)\s*$", head)
    length = int(found.group(1)) if found else 0
    while len(body) < length:
        piece = conn.recv(65536)
        if not piece:
            return
        body += piece


def _one_answer(raw: bytes):
    """A port that answers every connection with these bytes, as they are. It reads the whole request
    first and closes only after the client has: closing with bytes unread resets the connection, and
    Windows then drops the answer the client had not read yet."""
    listener = _silent_listener()

    def serve():
        while True:
            try:
                conn, _ = listener.accept()
            except OSError:
                return
            with conn:
                conn.settimeout(2)
                try:
                    _read_request(conn)
                    conn.sendall(raw)
                    conn.shutdown(socket.SHUT_WR)  # the answer is complete
                    while conn.recv(65536):  # wait for the client to close
                        pass
                except OSError:
                    pass

    threading.Thread(target=serve, daemon=True).start()
    return listener


def test_the_one_answer_stub_reads_the_whole_request_before_it_answers():
    """http.client sends a request's headers and body in two sends. A stub that answers after one recv
    and closes with the body unread resets the connection, and Windows then drops the answer the client
    had not read yet ('unreachable' instead of the answer). Here the body is sent late on purpose."""
    listener = _one_answer(b"HTTP/1.1 409 X\r\nContent-Length: 2\r\n\r\n{}")
    try:
        client = socket.create_connection(listener.getsockname(), timeout=5)
        with client:
            client.sendall(b"POST /x HTTP/1.1\r\nHost: a\r\nContent-Length: 10\r\n\r\n")
            client.settimeout(0.5)
            with pytest.raises(TimeoutError):  # no answer while the body has not come
                client.recv(65536)
            client.settimeout(5)
            client.sendall(b"0123456789")
            got = b""
            while not got.endswith(b"{}"):
                piece = client.recv(65536)
                assert piece, "the stub closed before it answered"
                got += piece
            time.sleep(0.2)
            assert client.recv(65536) == b""  # a clean end, never a reset
    finally:
        listener.close()


@pytest.mark.parametrize("raw", [
    b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 5\r\n\r\nhello",
    b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n[]",
    b"HTTP/1.1 302 Found\r\nLocation: http://10.0.0.1/\r\nContent-Length: 0\r\n\r\n",
    b"HTTP/1.1 500 Oops\r\nContent-Length: 3\r\n\r\nbad",
    b"not http at all\r\n\r\n",
], ids=["html", "a-list", "redirect", "error-not-json", "garbage"])
def test_an_answer_that_cannot_be_read_ends_in_the_addons_own_sentence(clean_env, root, raw):
    listener = _one_answer(raw)
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=2).credits_prices())
    finally:
        listener.close()
    assert found.code == "unreadable"
    assert str(found) == online.UNREADABLE


def test_an_answer_larger_than_the_cap_is_not_read(clean_env, root, monkeypatch):
    monkeypatch.setattr(online, "MAX_SMALL_ANSWER", 64)
    body = json.dumps({"models": [{"model": "m" * 200}]}).encode()
    listener = _one_answer(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
                           + str(len(body)).encode() + b"\r\n\r\n" + body)
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=2).credits_prices())
    finally:
        listener.close()
    assert found.code == "unreadable"


def test_a_refusal_from_the_service_is_its_code_with_the_addons_own_sentence(client, standin):
    found = problem(lambda: client.sign_in("req_unknown_0001", "12345678", PC1))
    assert found.status in (401, 404, 410)
    assert found.code
    assert str(found) == online.sentence_for(found.code)
    assert "Traceback" not in str(found)


def test_two_computers_keeps_the_services_list_for_the_screen(client, standin, root):
    email = "pro@example.com"
    paid = standin.pay({"id": "evt_pro_0002", "type": "paid", "product": "pro_yearly", "email": email, "amount_cents": 9900})
    assert paid.status == 200
    code = standin.pro_code_for(email)
    client.pro_activate("computer-aaaa-000001", "One", code=code)
    client.pro_activate("computer-bbbb-000002", "Two", code=code)
    found = problem(lambda: client.pro_activate("computer-cccc-000003", "Three", code=code))
    assert found.code == "two_computers"
    assert [c["name"] for c in found.extra["computers"]] == ["One", "Two"]


# ── this computer's id ───────────────────────────────────────────────────────


def test_this_computers_id_is_made_once_and_has_the_contracts_shape(root):
    store = store_part.BrainStore(root / "joybot")
    try:
        first = online.computer_id(store)
        assert re.fullmatch(r"[A-Za-z0-9_-]{16,64}", first)
        assert online.computer_id(store) == first
    finally:
        store.close()


def test_a_kept_id_that_is_not_in_the_contracts_shape_is_made_again(root):
    store = store_part.BrainStore(root / "joybot")
    try:
        store.write(lambda db: db.execute("INSERT INTO settings (key, value) VALUES (?, ?)",
                                          (online.COMPUTER_ID_KEY, "bad id\n")))
        made = online.computer_id(store)
        assert re.fullmatch(r"[A-Za-z0-9_-]{16,64}", made)
    finally:
        store.close()


# ── the door ─────────────────────────────────────────────────────────────────


@pytest.fixture
def api(root, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from test_api import load_api

    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(load_api().router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def test_the_door_says_the_service_is_off_and_why(clean_env, api):
    answer = api.get("/online").json()
    assert answer == {"on": False, "release": None, "test_service": False, "sentence": online.FLAG_UNREADABLE}


def test_the_door_says_when_it_is_the_test_service_on_this_computer(clean_env, api):
    hand(clean_env, release="0", url="http://127.0.0.1:9000")
    assert api.get("/online").json() == {"on": True, "release": False, "test_service": True, "sentence": None}


def test_the_door_says_off_when_env_names_a_value(clean_env, api, root):
    hand(clean_env, release="0", url="http://127.0.0.1:9000")
    (root / ".env").write_text("JOYFILLIA_RELEASE=0\n", encoding="utf-8")
    answer = api.get("/online").json()
    assert answer["on"] is False
    assert answer["sentence"] == online.env_sentence("JOYFILLIA_RELEASE", online.WHERE_DATA_FOLDER_ENV)


# ── send-back 1 (brief 089): one deadline, small answers, the service's extras, the peer ──


def _serve(handle):
    """A port on 127.0.0.1 whose every connection is given to `handle(conn)`, each in its own thread."""
    listener = _silent_listener()

    def accept():
        while True:
            try:
                conn, _ = listener.accept()
            except OSError:
                return
            threading.Thread(target=handle, args=(conn,), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()
    return listener


def _drip(head: bytes, body: bytes, every: float):
    """Sends `head` at once, then `body` one byte at a time, `every` seconds apart. Counts bytes sent."""
    sent = {"bytes": 0}

    def handle(conn):
        with conn:
            try:
                conn.recv(65536)
                conn.sendall(head)
                for byte in body:
                    conn.sendall(bytes([byte]))
                    sent["bytes"] += 1
                    time.sleep(every)
            except OSError:
                return

    return _serve(handle), sent


def test_a_service_that_drips_its_answer_is_cut_off_at_the_calls_one_deadline(clean_env, root):
    body = json.dumps({"models": []}).encode() + b" " * 200
    listener, sent = _drip(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
                           + str(len(body)).encode() + b"\r\n\r\n", body, 0.05)
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=1.0).credits_prices())
        by_then = sent["bytes"]  # what the service had dripped when the call gave up
    finally:
        listener.close()
    assert found.code == "unreachable"
    assert str(found) == online.UNREACHABLE
    assert by_then < len(body) // 2


def test_a_service_that_drips_its_headers_is_cut_off_at_the_calls_one_deadline(clean_env, root):
    head = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nX-Slow: " + b"a" * 200 + b"\r\n\r\n{}"
    listener, sent = _drip(b"", head, 0.05)
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=1.0).credits_prices())
        by_then = sent["bytes"]
    finally:
        listener.close()
    assert found.code == "unreachable"
    assert by_then < len(head) // 2


def _json_answer(status: int, data, *, reason: bytes = b"X") -> bytes:
    body = json.dumps(data).encode()
    return (b"HTTP/1.1 " + str(status).encode() + b" " + reason + b"\r\nContent-Type: application/json\r\nContent-Length: "
            + str(len(body)).encode() + b"\r\n\r\n" + body)


def _answered(clean_env, root, raw: bytes, call):
    listener = _one_answer(raw)
    try:
        hand(clean_env, release="0", url=f"http://127.0.0.1:{listener.getsockname()[1]}")
        return outcome(lambda: call(online.Client(home=root, timeout=5)))
    finally:
        listener.close()


def test_a_large_answer_to_a_call_that_returns_no_package_is_not_read(clean_env, root):
    big = {"models": [{"model": "m", "pad": "x" * (online.MAX_SMALL_ANSWER + 10)}]}
    found = _answered(clean_env, root, _json_answer(200, big), lambda c: c.credits_prices())
    assert isinstance(found, online.Problem) and found.code == "unreadable"


def test_a_package_larger_than_the_small_cap_is_read(clean_env, root):
    package = {"package": "A" * (online.MAX_SMALL_ANSWER + 10), "signed": "x"}
    found = _answered(clean_env, root, _json_answer(200, package), lambda c: c.store_package("item1"))
    assert found == package


def test_a_large_error_answer_is_not_read(clean_env, root):
    error = {"error": {"code": "free_limit", "message": "x" * (online.MAX_ERROR_ANSWER + 10)}}
    found = _answered(clean_env, root, _json_answer(403, error), lambda c: c.store_package("item1"))
    assert isinstance(found, online.Problem) and found.code == "unreadable"


def test_extra_keeps_only_what_the_contract_gives_for_that_error(clean_env, root):
    error = {"error": {"code": "two_computers", "message": "Hi <script>",
                       "computers": [{"name": "Desk", "last_seen": 1700000000, "evil": "x"},
                                     {"name": "y" * 500, "last_seen": 1700000001},
                                     {"name": "Laptop", "last_seen": "yesterday"}],
                       "next_move_at": 1, "note": "Click http://evil.example", "fields": ["a"]}}
    found = _answered(clean_env, root, _json_answer(409, error), lambda c: c.pro_activate(PC1, "Desk", code="JF-AAAA-AAAA-AAAA-AAAA"))
    assert found.code == "two_computers"
    assert found.extra == {"computers": [{"name": "Desk", "last_seen": 1700000000}]}


@pytest.mark.parametrize(("code", "given", "kept"), [
    ("move_too_soon", {"next_move_at": 1700000000, "computers": []}, {"next_move_at": 1700000000}),
    ("move_too_soon", {"next_move_at": "soon"}, {}),
    ("move_too_soon", {"next_move_at": True}, {}),
    ("unknown_field", {"fields": ["memory", "Bad Name!", "x" * 80]}, {"fields": ["memory"]}),
    ("missing_field", {"fields": "email"}, {}),
    ("free_limit", {"fields": ["a"], "limit": 3}, {}),
], ids=["move", "move-text", "move-bool", "unknown", "missing-not-list", "other-code"])
def test_extra_drops_every_name_type_and_length_the_contract_does_not_give(clean_env, root, code, given, kept):
    error = {"error": {"code": code, "message": "m", **given}}
    found = _answered(clean_env, root, _json_answer(400, error), lambda c: c.credits_prices())
    assert found.code == code
    assert found.extra == kept


def _self_signed() -> tuple[bytes, bytes]:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
    now = datetime.datetime.now(datetime.UTC)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1)).sign(key, hashes.SHA256()))
    return (cert.public_bytes(serialization.Encoding.PEM),
            key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))


def test_a_certificate_that_does_not_check_ends_in_its_own_sentence(clean_env, root, tmp_path):
    cert, key = _self_signed()
    (tmp_path / "c.pem").write_bytes(cert)
    (tmp_path / "k.pem").write_bytes(key)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(tmp_path / "c.pem", tmp_path / "k.pem")

    def handle(conn):
        try:
            with context.wrap_socket(conn, server_side=True) as tls:
                tls.recv(65536)
        except (OSError, ssl.SSLError):
            pass

    listener = _serve(handle)
    try:
        hand(clean_env, release="0", url=f"https://127.0.0.1:{listener.getsockname()[1]}")
        found = problem(lambda: online.Client(home=root, timeout=5).credits_prices())
    finally:
        listener.close()
    assert found.code == "certificate"
    assert str(found) == online.CERTIFICATE


def test_a_release_name_that_resolves_to_this_computer_is_refused_at_connect(clean_env, root, monkeypatch):
    heard = {"bytes": 0}

    def handle(conn):
        with conn:
            conn.settimeout(2)
            try:
                heard["bytes"] += len(conn.recv(65536))
            except OSError:
                pass

    listener = _serve(handle)
    port = listener.getsockname()[1]
    real = socket.getaddrinfo

    def stub(host, *args, **kw):  # a local resolver: the service's name points at this computer
        return real("127.0.0.1" if host == "service.joyfillia.example" else host, *args, **kw)

    monkeypatch.setattr(socket, "getaddrinfo", stub)
    try:
        hand(clean_env, release="1", url=f"https://service.joyfillia.example:{port}", version="1.0.0")
        found = problem(lambda: online.Client(home=root, timeout=3).credits_prices())
        time.sleep(0.2)
    finally:
        listener.close()
    assert found.code == "address"
    assert str(found) == online.RELEASE_ONLY_ITS_OWN
    assert heard["bytes"] == 0  # not even the start of the secure connection was sent


@pytest.mark.parametrize(("ip", "release", "allowed"), [
    ("127.0.0.1", True, False), ("10.0.0.5", True, False), ("192.168.1.2", True, False), ("172.16.0.1", True, False),
    ("169.254.1.1", True, False), ("100.64.0.1", True, False), ("0.0.0.0", True, False), ("::1", True, False),
    ("fc00::1", True, False), ("fe80::1", True, False), ("::ffff:127.0.0.1", True, False), ("224.0.0.1", True, False),
    ("8.8.8.8", True, True), ("2606:4700::1111", True, True),
    ("127.0.0.1", False, True), ("::1", False, True), ("10.0.0.5", False, False), ("8.8.8.8", False, False),
], ids=lambda value: str(value))
def test_the_address_really_connected_to_is_checked(ip, release, allowed):
    assert online._peer_allowed(ip, release) is allowed


def test_a_test_copy_with_an_empty_version_names_itself_a_development_copy(clean_env, root):
    hand(clean_env, release="0", url="http://127.0.0.1:9000", version="")
    assert online.handed(home=root).version == online.DEVELOPMENT_VERSION
