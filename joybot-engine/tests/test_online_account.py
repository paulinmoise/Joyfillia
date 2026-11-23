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
import os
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


# ── send back 1 (review 106): whose token is forgotten, and when ─────────────


def _service_answers(monkeypatch, status: int, body: dict | bytes, ctype: str = "application/json"):
    """Every request from now on gets this one answer, through the client's own reading of it."""
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    monkeypatch.setattr(online, "_exchange", lambda *args, **kwargs: (status, ctype, raw))


def _signed_out_at(monkeypatch, status: int):
    _service_answers(monkeypatch, status, {"error": {"code": "signed_out", "message": "Sign in first."}})


def test_a_late_signed_out_for_an_old_token_does_not_remove_a_new_sign_in(account, standin, vault):
    signed_in(account, standin)
    old = vault.take(online.ACCOUNT_TOKEN)
    assert standin.call("POST", "/v1/account/sign-out", {}, token=old).status == 200  # the old one ended there
    new = standin.sign_in("other@example.test", "computer-one-0000001")

    def slow_call(client, token):
        # While this call is on its way, the Owner signs in again.
        vault.keep(online.ACCOUNT_TOKEN, new)
        vault.keep(online.ACCOUNT_EMAIL, "other@example.test")
        return client.links(token)  # the stand-in's real 401 signed_out, for the old token

    assert problem(lambda: account.call(slow_call)).code == "signed_out"
    assert vault.take(online.ACCOUNT_TOKEN) == new
    assert vault.take(online.ACCOUNT_EMAIL) == "other@example.test"


@pytest.mark.parametrize("status", [400, 403, 409, 500, 503], ids=lambda s: f"status-{s}")
def test_signed_out_at_any_status_but_401_forgets_nothing(account, standin, vault, monkeypatch, status):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    _signed_out_at(monkeypatch, status)
    assert problem(lambda: account.call(lambda client, kept: client.links(kept))).code == "signed_out"
    assert vault.take(online.ACCOUNT_TOKEN) == token
    shown = account.status()
    assert shown["signed_in"] is True and shown["sentence"] == online.sentence_for("signed_out")
    assert problem(lambda: account.sign_out(everywhere=True)).code == "signed_out"
    assert problem(account.ask_delete_code).code == "signed_out"
    assert vault.take(online.ACCOUNT_TOKEN) == token


def test_signed_out_for_another_token_forgets_nothing(account, standin, vault, monkeypatch):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    _signed_out_at(monkeypatch, 401)
    ticket = "live_" + "t" * 40
    refused = problem(lambda: account.call(lambda client, kept: client.live_next(ticket, "link-0001", 0)))
    assert refused.code == "signed_out"
    assert vault.take(online.ACCOUNT_TOKEN) == token


def test_signed_out_at_401_for_the_account_token_forgets_it(account, standin, vault, monkeypatch):
    signed_in(account, standin)
    _signed_out_at(monkeypatch, 401)
    assert problem(lambda: account.call(lambda client, kept: client.links(kept))).code == "signed_out"
    assert vault.take(online.ACCOUNT_TOKEN) is None and vault.take(online.ACCOUNT_EMAIL) is None


def test_the_problem_names_only_a_fingerprint_of_the_token_it_was_sent_with(account, standin, vault, monkeypatch):
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)
    _service_answers(monkeypatch, 409, {"error": {"code": "queue_full", "message": "x"}})
    refused = problem(lambda: account.call(lambda client, kept: client.links(kept)))
    assert refused.sent_with is not None and token not in repr(vars(refused))
    assert problem(lambda: account.ask_code(EMAIL)).sent_with is None  # a call made with no token


# ── send back 1: signing in while signed in ──────────────────────────────────


def test_signing_in_again_ends_the_old_token_on_the_service_first(account, standin, vault):
    signed_in(account, standin)
    old = vault.take(online.ACCOUNT_TOKEN)
    signed_in(account, standin, "other@example.test")
    assert standin.call("GET", "/v1/account", token=old).error == "signed_out"
    assert standin.call("GET", "/v1/account", token=vault.take(online.ACCOUNT_TOKEN)).status == 200


def test_signing_in_again_after_the_old_token_ended_elsewhere_goes_on(account, standin, vault):
    signed_in(account, standin)
    standin.call("POST", "/v1/account/sign-out", {}, token=vault.take(online.ACCOUNT_TOKEN))
    assert signed_in(account, standin, "other@example.test") == {"signed_in": True, "email": "other@example.test"}


@pytest.mark.parametrize("failure", ["unreachable", "service_error", "not_done"])
def test_signing_in_again_when_the_old_token_cannot_be_ended_keeps_it_and_says_why(account, standin, vault,
                                                                                   monkeypatch, failure):
    signed_in(account, standin)
    old = vault.take(online.ACCOUNT_TOKEN)
    asked = account.ask_code("other@example.test")
    code = standin.code_for("other@example.test")

    def sign_out(self, token, **kwargs):
        if failure == "not_done":
            return {"done": False}
        raise online.Problem(failure, online.sentence_for(failure))

    tried: list[str] = []
    monkeypatch.setattr(online.Client, "sign_out", sign_out)
    monkeypatch.setattr(online.Client, "sign_in", lambda self, *args: tried.append("sign_in"))
    refused = problem(lambda: account.sign_in(asked["request_id"], code))
    assert refused.code == "still_signed_in" and str(refused) == online.OLD_SIGN_IN_NOT_ENDED
    assert tried == []  # the code is not used, so it can be tried again
    assert vault.take(online.ACCOUNT_TOKEN) == old and vault.take(online.ACCOUNT_EMAIL) == EMAIL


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
    for refused in (lambda: account.sign_in(asked["request_id"], "1234567"),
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


# ── send back 1: the token, searched for in every error built from an answer or a request ──


def _everything_said(value) -> str:
    """What could reach a log, a screen or a report from an answer or an error: its text, its repr, every
    attribute, `extra`, and the traceback as Python would print it."""
    import traceback

    if isinstance(value, BaseException):
        return "\n".join([str(value), repr(value), repr(value.args), repr(vars(value)),
                          repr(getattr(value, "extra", None)), "".join(traceback.format_exception(value))])
    return repr(value)


class _BrokenVault(online.MemoryVault):
    def keep(self, name, value):
        raise OSError(f"cannot keep {name}")


def _error_paths(token: str):
    """Every path of `Account` that builds an error from the service's answer or from the request, each run
    with `token` (a real account token) in play: in the answer, as the bearer, or both."""
    garbage = {"error": {"code": "signed_out", "message": token, "computers": [{"name": token, "last_seen": 1}],
                         "fields": [token], "next_move_at": token, "token": token}}

    def sign_in_answer(answer, vault_kind=online.MemoryVault):
        def run(account, monkeypatch, store):
            monkeypatch.setattr(online.Client, "sign_in", lambda self, *args: answer)
            fresh = online.Account(online.Client(home=account._client._home), vault_kind(), store)
            return fresh.sign_in("abcdefghijklmnop", "12345678")
        return run

    def answered(status, body, ctype="application/json", then=lambda a: a.status()):
        def run(account, monkeypatch, store):
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            monkeypatch.setattr(online, "_exchange", lambda *args, **kwargs: (status, ctype, raw))
            return then(account)
        return run

    def failing(error, then=lambda a: a.status()):
        def run(account, monkeypatch, store):
            def boom(*args, **kwargs):
                raise error
            monkeypatch.setattr(online, "_exchange", boom)
            return then(account)
        return run

    def request(work):
        def run(account, monkeypatch, store):
            return account.call(work)
        return run

    everywhere = lambda a: a.sign_out(everywhere=True)
    delete = lambda a: a.delete("abcdefghijklmnop", "12345678")
    return {
        # sign-in answers that cannot be read, with the real token in them
        "sign-in-bad-email": sign_in_answer({"account_token": token, "email": "not an email " + token}),
        "sign-in-no-email": sign_in_answer({"account_token": token}),
        "sign-in-token-newline": sign_in_answer({"account_token": token + "\n", "email": EMAIL}),
        "sign-in-credits-token": sign_in_answer({"account_token": "cred_" + token, "email": EMAIL}),
        "sign-in-list": sign_in_answer([token]),
        "sign-in-vault-fails": sign_in_answer({"account_token": token, "email": EMAIL}, _BrokenVault),
        # the service's error answers, echoing the token everywhere, to each call made with it
        "status-401": answered(401, garbage),
        "status-403": answered(403, garbage),
        "status-500": answered(500, {"error": {"code": "service_error", "message": token}}),
        "status-bad-code": answered(400, {"error": {"code": token, "message": token}}),
        "status-not-json": answered(500, token.encode(), "text/html"),
        "status-200-not-json": answered(200, token.encode(), "text/plain"),
        "status-email-is-token": answered(200, {"email": token}),
        "status-two-computers": answered(409, {"error": {"code": "two_computers", "computers": [
            {"name": token, "last_seen": 1}, {"name": token[:40], "last_seen": token}]}}),
        "everywhere-500": answered(500, {"error": {"code": "service_error", "message": token}}, then=everywhere),
        "everywhere-not-done": answered(200, {"done": token}, then=everywhere),
        "delete-wrong-code": answered(401, {"error": {"code": "wrong_code", "message": token}}, then=delete),
        "delete-not-done": answered(200, {"done": token}, then=delete),
        "delete-code-email-is-token": answered(200, {"email": token, "request_id": token}, then=lambda a: a.ask_delete_code()),
        "sign-in-old-not-ended": answered(500, {"error": {"code": "service_error", "message": token}},
                                          then=lambda a: a.sign_in("abcdefghijklmnop", "12345678")),
        # the connection failing under a call made with the token
        "unreachable": failing(OSError(token)),
        "late": failing(online._Late()),
        "http-garbage": failing(__import__("http.client").client.HTTPException(token)),
        "certificate": failing(__import__("ssl").SSLCertVerificationError(token)),
        # requests refused before sending, built from the token
        "bad-bearer": request(lambda client, kept: client.links(kept + "\n")),
        "token-as-path": request(lambda client, kept: client.links_delete(kept, kept + "/x")),
        "token-in-unknown-field": request(lambda client, kept: client._call("POST /v1/account/code",
                                                                            body={"email": EMAIL, "token": kept})),
        "token-as-query": request(lambda client, kept: client._call("GET /v1/links", query=[("token", kept)])),
    }


def test_the_token_is_in_no_error_built_from_an_answer_or_a_request(account, standin, vault, store, tmp_path,
                                                                    caplog, capfd, monkeypatch):
    caplog.set_level(logging.DEBUG)
    said: list[str] = []
    ran = 0
    signed_in(account, standin)
    token = vault.take(online.ACCOUNT_TOKEN)  # the stand-in's own token, live, for every path below
    for name, run in _error_paths(token).items():
        vault.keep(online.ACCOUNT_TOKEN, token)
        vault.keep(online.ACCOUNT_EMAIL, EMAIL)
        with monkeypatch.context() as patch:
            try:
                said.append(_everything_said(run(account, patch, store)))
            except Exception as error:  # every kind of error is searched
                said.append(_everything_said(error))
        ran += 1
        out, err = capfd.readouterr()
        text = "\n".join(said[-1:])
        assert token not in text, name
        assert token not in caplog.text and token not in out and token not in err, name
        assert _every_file_holding(tmp_path, token.encode()) == [], name
    assert ran == len(_error_paths(token)) == 28
    assert standin.call("GET", "/v1/account", token=token).status == 200  # it was real and live throughout


def test_a_door_never_answers_with_the_token_when_the_service_answer_cannot_be_read(doors, standin, monkeypatch):
    asked = doors.post("/online/account/code", json={"email": EMAIL}).json()
    doors.post("/online/account/sign-in", json={"request_id": asked["request_id"], "code": standin.code_for(EMAIL)})
    token = doors.vault.take(online.ACCOUNT_TOKEN)
    door_online = __import__("test_api").load_api()._part("online")
    garbage = json.dumps({"error": {"code": "signed_out", "message": token, "fields": [token]}}).encode()
    monkeypatch.setattr(door_online, "_exchange", lambda *args, **kwargs: (403, "application/json", garbage))
    answers = [doors.get("/online/account"), doors.post("/online/account/sign-out", json={"everywhere": True}),
               doors.post("/online/account/delete-code"),
               doors.post("/online/account/delete", json={"request_id": "abcdefghijklmnop", "code": "12345678"})]
    monkeypatch.setattr(door_online.Client, "sign_in", lambda self, *args: {"account_token": token, "email": token})
    monkeypatch.setattr(door_online.Client, "sign_out", lambda self, *args, **kwargs: {"done": True})
    answers.append(doors.post("/online/account/sign-in", json={"request_id": "abcdefghijklmnop", "code": "12345678"}))
    assert [a.status_code for a in answers] == [200, 422, 422, 422, 422]
    for answer in answers:
        assert token not in answer.text


# ── send back 1: an Agent's command at Low never reaches an account door ─────

windows_only = pytest.mark.skipif(os.name != "nt", reason="Windows integrity levels: off Windows no caller is below Medium")
ACCOUNT_DOORS = [
    ("GET", "/online/account", None),
    ("POST", "/online/account/code", {"email": EMAIL}),
    ("POST", "/online/account/sign-in", {"request_id": "abcdefghijklmnop", "code": "12345678"}),
    ("POST", "/online/account/sign-out", {"everywhere": True}),
    ("POST", "/online/account/delete-code", None),
    ("POST", "/online/account/delete", {"request_id": "abcdefghijklmnop", "code": "12345678"}),
]
_DOOR_IDS = ["status", "code", "sign-in", "sign-out", "delete-code", "delete"]


def test_every_account_door_asks_who_is_calling():
    from fastapi import FastAPI
    from test_api import load_api

    loaded = load_api()
    app = FastAPI()
    app.include_router(loaded.router)
    doors = {(next(iter(route.methods)), route.path): route for route in app.routes
             if getattr(route, "path", "").startswith("/online/account")}
    assert set(doors) == {(method, path) for method, path, _body in ACCOUNT_DOORS}
    for route in doors.values():
        assert any(dep.call is loaded._from_the_app for dep in route.dependant.dependencies), route.path


@windows_only
@pytest.mark.parametrize("method, path, body", ACCOUNT_DOORS, ids=_DOOR_IDS)
def test_a_caller_below_medium_gets_403_from_each_account_door(root, monkeypatch, method, path, body):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from test_api import load_api

    monkeypatch.setenv("HERMES_HOME", str(root))
    loaded = load_api()
    monkeypatch.setattr(loaded._part("low"), "caller_level", lambda client, server: 0x1000)  # Low
    app = FastAPI()
    app.include_router(loaded.router, prefix="/api/plugins/joybot")
    started = TestClient(app, client=("127.0.0.1", 50123))
    answer = started.request(method, "/api/plugins/joybot" + path, json=body)
    assert answer.status_code == 403
    assert answer.json()["detail"] == loaded.ONLY_FROM_THE_APP


@windows_only
def test_a_real_command_at_low_gets_403_from_each_account_door(root, monkeypatch):
    """A real server on 127.0.0.1: each account door called by a program the launcher started at Low."""
    import asyncio
    import socket
    import subprocess
    import sys
    import threading
    import time
    from pathlib import Path

    import uvicorn
    from fastapi import FastAPI
    from test_api import load_api

    monkeypatch.setenv("HERMES_HOME", str(root))
    loaded = load_api()
    low = loaded._part("low")
    app = FastAPI()
    app.include_router(loaded.router, prefix="/api/plugins/joybot")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{sock.getsockname()[1]}/api/plugins/joybot"
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=lambda: asyncio.run(server.serve(sockets=[sock])), daemon=True)
    thread.start()
    script = ("import json, sys, urllib.request, urllib.error\n"
              "method, url, body = sys.argv[1], sys.argv[2], sys.argv[3]\n"
              "data = None if body == 'none' else body.encode()\n"
              "req = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json'})\n"
              "try:\n    print(urllib.request.urlopen(req, timeout=10).status)\n"
              "except urllib.error.HTTPError as e:\n    print(e.code, e.read().decode())\n")
    python = getattr(sys, "_base_executable", None) or sys.executable
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        for method, path, body in ACCOUNT_DOORS:
            payload = "none" if body is None else json.dumps(body)
            result = subprocess.run([sys.executable, "-I", str(Path(low.__file__)), python, "-c", script, method,
                                     base + path, payload],
                                    check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
            assert result.stdout.startswith("403"), (path, result.stderr[-300:])
            assert "only from the app" in result.stdout, path
    finally:
        server.should_exit = True
        thread.join(timeout=10)
