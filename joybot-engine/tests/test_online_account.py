"""Sign in, and Your account (stage 7, phase 9, brief 098).

Against the stand-in, started the way the contract's own tests start it: a code read from the outbox
signs in; five wrong codes lock it; the account's token is kept in the Vault (here, the Vault's
interface with a fake that keeps it in memory) and in no file, log, error or answer (searched); sign
out removes it. The values the app hands are set with `monkeypatch`; nothing here prints or keeps the
process environment.
"""

from __future__ import annotations

import json
import logging
import re

import pytest
from conftest import part
from test_online import EVERY_NAME, contract, hand  # the stand-in's harness, as phase 2 uses it

online = part("online")
store_part = part("store")

EMAIL = "owner@example.test"


# ── the stand-in, a fresh Vault, and the account ─────────────────────────────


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


@pytest.fixture
def store(root):
    opened = store_part.BrainStore(root / "joybot")
    try:
        yield opened
    finally:
        opened.close()


@pytest.fixture
def vault():
    return online.MemoryVault()


@pytest.fixture
def account(clean_env, standin, root, store, vault):
    hand(clean_env, release="0", url=standin.url)
    return online.Account(online.Client(home=root), vault, store, computer_name="Test-PC")


@pytest.fixture
def sent(monkeypatch):
    caught: list[dict] = []
    real = online._exchange

    def spy(url, method, path, headers, body, *rest, **kw):
        caught.append({"method": method, "path": path, "headers": dict(headers), "body": body})
        return real(url, method, path, headers, body, *rest, **kw)

    monkeypatch.setattr(online, "_exchange", spy)
    return caught


def problem(call) -> online.Problem:
    with pytest.raises(online.Problem) as caught:
        call()
    return caught.value


def signed_in(account, standin, email: str = EMAIL) -> dict:
    asked = account.ask_code(email)
    return account.sign_in(asked["request_id"], standin.code_for(email))


# ── signing in ───────────────────────────────────────────────────────────────


def test_a_code_read_from_the_outbox_signs_in(account, standin, vault):
    asked = account.ask_code(EMAIL)
    assert set(asked) == {"request_id", "expires_in", "email"} and asked["email"] == EMAIL
    answer = account.sign_in(asked["request_id"], standin.code_for(EMAIL))
    assert answer == {"signed_in": True, "email": EMAIL}
    token = vault.take(online.ACCOUNT_TOKEN)
    assert token and token.startswith("acc_")
    assert vault.take(online.ACCOUNT_EMAIL) == EMAIL
    # The token kept is the service's own: it opens the account.
    assert standin.call("GET", "/v1/account", token=token).json["email"] == EMAIL
    status = account.status()
    assert status["signed_in"] is True and status["email"] == EMAIL and status["checked"] is True
    assert status["test_service"] is True


def test_a_code_with_spaces_is_read_as_its_eight_digits(account, standin):
    asked = account.ask_code(EMAIL)
    code = standin.code_for(EMAIL)
    assert account.sign_in(asked["request_id"], f" {code[:4]} {code[4:]} ")["signed_in"] is True


def test_five_wrong_codes_lock_it(account, standin, vault):
    asked = account.ask_code(EMAIL)
    right = standin.code_for(EMAIL)
    wrong = "0" * 8 if right != "0" * 8 else "1" * 8
    for _ in range(5):
        assert problem(lambda: account.sign_in(asked["request_id"], wrong)).code == "wrong_code"
    locked = problem(lambda: account.sign_in(asked["request_id"], right))
    assert locked.code == "code_locked"
    assert str(locked) == online.sentence_for("code_locked")
    assert vault.take(online.ACCOUNT_TOKEN) is None
    assert account.status()["signed_in"] is False


def test_the_computer_name_is_sent_only_in_the_contracts_shape(clean_env, standin, root, store, vault, sent):
    hand(clean_env, release="0", url=standin.url)
    client = online.Client(home=root)
    online.Account(client, vault, store, computer_name="Test-PC").ask_code(EMAIL)
    online.Account(client, vault, store, computer_name="see https://evil.example").ask_code(EMAIL)
    online.Account(client, vault, store, computer_name="x" * 41).ask_code("b" + EMAIL)
    bodies = [json.loads(one["body"]) for one in sent]
    assert bodies[0] == {"email": EMAIL, "computer_name": "Test-PC"}
    assert bodies[1] == {"email": EMAIL}
    assert bodies[2] == {"email": "b" + EMAIL}


@pytest.mark.parametrize("email", ["", "no-at-sign", "two@@example.test", "a b@example.test", "line@example.test\n",
                                   "x" * 250 + "@example.test", None, 7], ids=lambda e: f"email-{str(e)[:12]!r}")
def test_an_email_that_cannot_be_read_is_refused_before_anything_is_sent(account, sent, email):
    assert problem(lambda: account.ask_code(email)).code == "not_in_contract"
    assert sent == []


@pytest.mark.parametrize("code", ["1234567", "123456789", "abcdefgh", "١٢٣٤٥٦٧٨", "", None],
                         ids=["seven", "nine", "letters", "arabic-digits", "empty", "none"])
def test_a_code_that_is_not_eight_digits_is_refused_before_anything_is_sent(account, sent, code):
    assert problem(lambda: account.sign_in("abcdefghijklmnop", code)).code == "not_in_contract"
    assert sent == []


@pytest.mark.parametrize("request_id", ["", "a/b", "a b", "x" * 129, None], ids=["empty", "slash", "space", "long", "none"])
def test_a_request_id_that_cannot_be_read_is_refused_before_anything_is_sent(account, sent, request_id):
    assert problem(lambda: account.sign_in(request_id, "12345678")).code == "not_in_contract"
    assert sent == []


@pytest.mark.parametrize("answer", [
    {"account_token": "cred_" + "a" * 40, "email": EMAIL},
    {"account_token": "acc_short", "email": EMAIL},
    {"account_token": "acc_" + "a" * 40 + "\n", "email": EMAIL},
    {"account_token": "acc_" + "a" * 40},
    {"account_token": "acc_" + "a" * 40, "email": "not an email"},
    {"account_token": 5, "email": EMAIL},
    {},
    None,
], ids=["credits-token", "short", "newline", "no-email", "bad-email", "number", "empty", "no-body"])
def test_a_sign_in_answer_that_cannot_be_read_keeps_nothing(account, vault, monkeypatch, answer):
    monkeypatch.setattr(online.Client, "sign_in", lambda self, *args: answer)
    found = problem(lambda: account.sign_in("abcdefghijklmnop", "12345678"))
    assert found.code == "unreadable"
    assert vault.take(online.ACCOUNT_TOKEN) is None and vault.take(online.ACCOUNT_EMAIL) is None


@pytest.mark.parametrize("answer", [None, {}, {"request_id": "abcdefghijk"}, {"request_id": "a/b", "expires_in": 600},
                                    {"request_id": "abcdefghijk", "expires_in": True}],
                         ids=["no-body", "empty", "no-expiry", "bad-id", "bool-expiry"])
def test_a_code_answer_that_cannot_be_read_is_refused(account, monkeypatch, answer):
    monkeypatch.setattr(online.Client, "code", lambda self, *args, **kwargs: answer)
    assert problem(lambda: account.ask_code(EMAIL)).code == "unreadable"


@pytest.mark.parametrize("answer", [None, {}, {"done": False}, {"done": "yes"}], ids=["no-body", "empty", "false", "text"])
def test_a_sign_out_or_delete_answer_that_is_not_done_keeps_the_token_where_the_service_is_needed(
        account, standin, vault, monkeypatch, answer):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    monkeypatch.setattr(online.Client, "sign_out", lambda self, *args, **kwargs: answer)
    monkeypatch.setattr(online.Client, "delete_account", lambda self, *args, **kwargs: answer)
    assert problem(lambda: account.sign_out(everywhere=True)).code == "unreadable"
    assert problem(lambda: account.delete("abcdefghijklmnop", "12345678")).code == "unreadable"
    assert vault.take(online.ACCOUNT_TOKEN) == token
    # Here, the token is removed all the same: the service was not told.
    assert account.sign_out() == {"signed_in": False, "told_service": False}
    assert vault.take(online.ACCOUNT_TOKEN) is None


def test_an_account_answer_that_cannot_be_read_keeps_the_sign_in_and_says_so(account, standin, monkeypatch):
    signed_in(account, standin)
    monkeypatch.setattr(online.Client, "account", lambda self, *args, **kwargs: None)
    status = account.status()
    assert status["signed_in"] is True and status["checked"] is False and status["sentence"] == online.UNREADABLE
    assert problem(account.ask_delete_code).code == "unreadable"


def test_sign_out_without_a_token_removes_a_lone_email(account, vault, sent):
    vault.keep(online.ACCOUNT_EMAIL, EMAIL)
    assert account.sign_out() == {"signed_in": False, "told_service": False}
    assert vault.take(online.ACCOUNT_EMAIL) is None
    assert sent == []


def test_signing_in_again_replaces_the_token(account, standin, vault):
    signed_in(account, standin)
    first = vault.take(online.ACCOUNT_TOKEN)
    signed_in(account, standin, "other@example.test")
    assert vault.take(online.ACCOUNT_TOKEN) != first
    assert vault.take(online.ACCOUNT_EMAIL) == "other@example.test"


# ── signing out ──────────────────────────────────────────────────────────────


def test_sign_out_removes_it(account, standin, vault):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    assert account.sign_out() == {"signed_in": False, "told_service": True}
    assert vault.take(online.ACCOUNT_TOKEN) is None and vault.take(online.ACCOUNT_EMAIL) is None
    assert standin.call("GET", "/v1/account", token=token).error == "signed_out"
    assert account.status()["signed_in"] is False


def test_sign_out_removes_it_here_even_when_the_service_does_not_answer(account, standin, vault, monkeypatch):
    signed_in(account, standin)

    def silent(self, *args, **kwargs):
        raise online.Problem("unreachable", online.UNREACHABLE)

    monkeypatch.setattr(online.Client, "sign_out", silent)
    assert account.sign_out() == {"signed_in": False, "told_service": False}
    assert vault.take(online.ACCOUNT_TOKEN) is None


def test_sign_out_everywhere_ends_every_computers_token(account, standin, vault):
    other = standin.sign_in(EMAIL, "computer-two-0000002")
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    assert account.sign_out(everywhere=True) == {"signed_in": False, "told_service": True}
    assert vault.take(online.ACCOUNT_TOKEN) is None
    for ended in (token, other):
        assert standin.call("GET", "/v1/account", token=ended).error == "signed_out"


def test_sign_out_everywhere_keeps_the_token_when_the_service_was_not_told(account, standin, vault, monkeypatch):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)

    def silent(self, *args, **kwargs):
        raise online.Problem("unreachable", online.UNREACHABLE)

    monkeypatch.setattr(online.Client, "sign_out", silent)
    assert problem(lambda: account.sign_out(everywhere=True)).code == "unreachable"
    assert vault.take(online.ACCOUNT_TOKEN) == token


def test_signed_out_everywhere_from_another_computer_shows_signed_out_here(account, standin, vault):
    signed_in(account, standin)
    other = standin.sign_in(EMAIL, "computer-two-0000002")
    assert standin.call("POST", "/v1/account/sign-out", {"everywhere": True}, token=other).status == 200
    status = account.status()
    assert status["signed_in"] is False and status["email"] is None
    assert vault.take(online.ACCOUNT_TOKEN) is None


def test_the_status_keeps_the_sign_in_when_the_service_does_not_answer(account, standin, vault, monkeypatch):
    signed_in(account, standin)

    def silent(self, *args, **kwargs):
        raise online.Problem("unreachable", online.UNREACHABLE)

    monkeypatch.setattr(online.Client, "account", silent)
    status = account.status()
    assert status["signed_in"] is True and status["email"] == EMAIL and status["checked"] is False
    assert status["sentence"] == online.UNREACHABLE


def test_signed_out_status_asks_nothing_of_the_service(account, sent):
    status = account.status()
    assert status["signed_in"] is False and status["email"] is None
    assert sent == []


def test_a_door_to_the_service_that_is_off_still_shows_the_state(clean_env, root, store, vault):
    status = online.Account(online.Client(home=root), vault, store).status()
    assert status["on"] is False and status["sentence"] == online.FLAG_UNREADABLE and status["signed_in"] is False


# ── deleting the account ─────────────────────────────────────────────────────


def test_delete_sends_a_new_code_and_deletes_with_it(account, standin, vault):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    asked = account.ask_delete_code()
    assert asked["email"] == EMAIL
    assert account.delete(asked["request_id"], standin.code_for(EMAIL)) == {"deleted": True}
    assert vault.take(online.ACCOUNT_TOKEN) is None and vault.take(online.ACCOUNT_EMAIL) is None
    assert standin.call("GET", "/v1/account", token=token).error == "signed_out"


def test_a_wrong_code_deletes_nothing_and_keeps_the_sign_in(account, standin, vault):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    asked = account.ask_delete_code()
    right = standin.code_for(EMAIL)
    wrong = "0" * 8 if right != "0" * 8 else "1" * 8
    assert problem(lambda: account.delete(asked["request_id"], wrong)).code == "wrong_code"
    assert vault.take(online.ACCOUNT_TOKEN) == token
    assert standin.call("GET", "/v1/account", token=token).status == 200


def test_delete_needs_a_sign_in(account, sent):
    assert problem(account.ask_delete_code).code == "signed_out"
    assert problem(lambda: account.delete("abcdefghijklmnop", "12345678")).code == "signed_out"
    assert sent == []


# ── the interface for the phases that follow (10, 12, 14b) ───────────────────


def test_call_hands_the_token_to_one_call_of_the_client(account, standin):
    signed_in(account, standin)
    assert account.call(lambda client, token: client.links(token)) == {"links": [], "live": []}


def test_call_forgets_a_token_the_service_ended(account, standin, vault):
    signed_in(account, standin)
    standin.call("POST", "/v1/account/sign-out", {}, token=vault.take(online.ACCOUNT_TOKEN))
    assert problem(lambda: account.call(lambda client, token: client.links(token))).code == "signed_out"
    assert vault.take(online.ACCOUNT_TOKEN) is None


def test_call_without_a_sign_in_sends_nothing(account, sent):
    assert problem(lambda: account.call(lambda client, token: client.links(token))).code == "signed_out"
    assert sent == []


def test_a_kept_token_that_cannot_be_read_counts_as_signed_out_and_is_removed(account, vault, sent):
    vault.keep(online.ACCOUNT_TOKEN, "not a token\n")
    vault.keep(online.ACCOUNT_EMAIL, EMAIL)
    assert account.status()["signed_in"] is False
    assert vault.take(online.ACCOUNT_TOKEN) is None
    assert sent == []


def test_the_memory_vault_refuses_what_is_not_a_name_and_a_text():
    vault = online.MemoryVault()
    for name, value in ((online.ACCOUNT_TOKEN, 5), (5, "x"), ("", "x")):
        with pytest.raises(ValueError):
            vault.keep(name, value)
    assert "acc_" not in repr(vault)


# ── the token, searched for everywhere ───────────────────────────────────────


def _every_file_holding(folder, needle: bytes) -> list[str]:
    return [str(path) for path in folder.rglob("*") if path.is_file() and needle in path.read_bytes()]


def test_the_token_is_in_the_vault_and_in_no_file_log_error_or_answer(account, standin, vault, tmp_path, caplog,
                                                                      capfd, monkeypatch):
    caplog.set_level(logging.DEBUG)
    said: list[str] = []

    def keep(value):
        said.append(repr(value))
        if isinstance(value, online.Problem):
            said.append(str(value))
            said.append(repr(value.extra))
        return value

    keep(account.status())
    asked = keep(account.ask_code(EMAIL))
    keep(account.sign_in(asked["request_id"], standin.code_for(EMAIL)))
    token = vault.take(online.ACCOUNT_TOKEN)
    assert token
    keep(account.status())
    keep(account.call(lambda client, t: client.account(t)))
    for refused in (lambda: account.sign_in(asked["request_id"], "12345678"),
                    lambda: account.delete("abcdefghijklmnop", "00000000")):
        try:
            keep(refused())
        except online.Problem as found:
            keep(found)
    asked = keep(account.ask_delete_code())
    keep(account.sign_out())

    # A second sign-in whose service fails inside: still nothing of the token in the error.
    signed_in(account, standin)
    second = vault.take(online.ACCOUNT_TOKEN)

    def broken(self, token, **kwargs):
        raise online.Problem("service_error", online.sentence_for("service_error"), status=500)

    monkeypatch.setattr(online.Client, "sign_out", broken)
    keep(problem(lambda: account.sign_out(everywhere=True)))

    out, err = capfd.readouterr()
    for value in (token, second):
        assert value not in "\n".join(said)
        assert value not in caplog.text and value not in out and value not in err
        assert _every_file_holding(tmp_path, value.encode()) == []


# ── the doors ────────────────────────────────────────────────────────────────


@pytest.fixture
def doors(clean_env, standin, root, monkeypatch):
    """The add-on's web API, as the app reaches it, with a fresh Vault in the online module it loads."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from test_api import load_api

    monkeypatch.setenv("HERMES_HOME", str(root))
    hand(clean_env, release="0", url=standin.url)
    loaded = load_api()
    door_vault = loaded._part("online").MemoryVault()
    monkeypatch.setattr(loaded._part("online"), "_VAULT", door_vault)
    app = FastAPI()
    app.include_router(loaded.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        started.vault = door_vault
        yield started


def test_the_doors_sign_in_show_the_account_and_sign_out(doors, standin, tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    answers = []

    def said(response):
        answers.append(response.text)
        return response

    first = said(doors.get("/online/account")).json()
    assert first["signed_in"] is False and first["test_service"] is True and first["on"] is True
    asked = said(doors.post("/online/account/code", json={"email": EMAIL})).json()
    assert asked["email"] == EMAIL
    wrong = said(doors.post("/online/account/sign-in", json={"request_id": asked["request_id"], "code": "00000000"}))
    if standin.code_for(EMAIL) != "00000000":
        assert wrong.status_code == 422 and wrong.json()["detail"] == online.sentence_for("wrong_code")
    done = said(doors.post("/online/account/sign-in",
                           json={"request_id": asked["request_id"], "code": standin.code_for(EMAIL)})).json()
    assert done == {"signed_in": True, "email": EMAIL}
    token = doors.vault.take(online.ACCOUNT_TOKEN)
    assert token and token.startswith("acc_")
    shown = said(doors.get("/online/account")).json()
    assert shown["signed_in"] is True and shown["email"] == EMAIL
    deleting = said(doors.post("/online/account/delete-code")).json()
    assert deleting["email"] == EMAIL
    assert said(doors.post("/online/account/sign-out", json={})).json() == {"signed_in": False, "told_service": True}
    assert doors.vault.take(online.ACCOUNT_TOKEN) is None
    for text in answers:
        assert token not in text
    assert token not in caplog.text
    assert _every_file_holding(tmp_path, token.encode()) == []


def test_the_doors_sign_out_everywhere_and_delete(doors, standin):
    asked = doors.post("/online/account/code", json={"email": EMAIL}).json()
    doors.post("/online/account/sign-in", json={"request_id": asked["request_id"], "code": standin.code_for(EMAIL)})
    assert doors.post("/online/account/sign-out", json={"everywhere": True}).json()["signed_in"] is False
    asked = doors.post("/online/account/code", json={"email": EMAIL}).json()
    doors.post("/online/account/sign-in", json={"request_id": asked["request_id"], "code": standin.code_for(EMAIL)})
    asked = doors.post("/online/account/delete-code").json()
    gone = doors.post("/online/account/delete", json={"request_id": asked["request_id"], "code": standin.code_for(EMAIL)})
    assert gone.json() == {"deleted": True}
    assert doors.get("/online/account").json()["signed_in"] is False


@pytest.mark.parametrize("path, body", [
    ("/online/account/code", {"email": EMAIL, "token": "x"}),
    ("/online/account/code", {}),
    ("/online/account/sign-in", {"request_id": "abcdefghijklmnop"}),
    ("/online/account/sign-in", {"request_id": "abcdefghijklmnop", "code": "12345678", "computer_id": "x" * 20}),
    ("/online/account/sign-out", {"everywhere": "yes"}),
    ("/online/account/sign-out", {"everywhere": True, "extra": 1}),
    ("/online/account/delete", {"request_id": "abcdefghijklmnop"}),
], ids=["code-extra", "code-empty", "sign-in-no-code", "sign-in-extra", "out-not-bool", "out-extra", "delete-no-code"])
def test_a_door_refuses_a_payload_it_does_not_take(doors, path, body):
    answer = doors.post(path, json=body)
    assert answer.status_code == 422
    assert isinstance(answer.json()["detail"], str)
