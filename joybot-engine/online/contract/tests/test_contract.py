"""The contract between Joyfillia and its online service (`../v1.md`), as tests that run against any address.

Each test starts with an empty service (the stand-in, by default). The threat model's service rows of
stage 7's design are tests here; so is every case of phase 1's check in stage 7's plan.
"""

from __future__ import annotations

import base64
import json
import re
from datetime import datetime

import pytest
from .conftest import APP_VERSION, CONTRACT, b64, contract_fields, request
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HOUR, DAY = 3600, 86_400
PC1, PC2, PC3 = "computer-one-0000001", "computer-two-0000002", "computer-three-00003"
QUICK = {"name": "quick-model", "quick": True, "input_credits_per_1k": 1, "output_credits_per_1k": 4,
         "usual_turn_credits": 2, "max_output_tokens": 1000}
LARGE = {"name": "large-model", "quick": False, "input_credits_per_1k": 10, "output_credits_per_1k": 40,
         "usual_turn_credits": 12, "max_output_tokens": 4000}


def ask_code(service, email, **extra):
    return service.call("POST", "/v1/account/code", {"email": email, **extra})


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def unb64url(text: str) -> bytes:
    raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    assert b64url(raw) == text  # the one form, without padding
    return raw


def verify(service, purpose: str, signed: str) -> dict:
    """A signed answer (`v1.md`, "Signed answers"), checked with the public key of its purpose: its body's
    fields, beside `purpose`, `key`, `serial` and `ends` (in seconds)."""
    keys = {k["id"]: k for k in service.harness.public_keys()[purpose]}
    key_id, payload, signature = signed.split(".")
    key = keys[key_id]
    raw = unb64url(payload)
    Ed25519PublicKey.from_public_bytes(unb64url(key["key"])).verify(unb64url(signature), raw)
    content = json.loads(raw)
    assert set(content) == {"purpose", "key", "serial", "ends", "body"}
    assert content["purpose"] == purpose
    assert content["key"] == key_id
    assert isinstance(content["serial"], int) and content["serial"] >= 1
    ends = datetime.fromisoformat(content["ends"])
    assert ends.tzinfo is not None
    body = content["body"]
    assert isinstance(body["issued_at"], int) and ends.timestamp() > body["issued_at"]
    return {**body, "purpose": purpose, "key": key_id, "serial": content["serial"], "ends": int(ends.timestamp())}


def buy_pro(service, email, *, event="evt_pro_000001", product="pro_yearly", amount=9900) -> str:
    paid = service.pay({"id": event, "type": "paid", "product": product, "email": email, "amount_cents": amount})
    assert paid.status == 200, paid
    return service.pro_code_for(email)


def activate(service, code, computer, name="Desk", **extra):
    return service.call("POST", "/v1/pro/activate",
                        {"code": code, "computer_id": computer, "computer_name": name, **extra})


def renew(service, token, computer):
    return service.call("POST", "/v1/pro/renew", {"pro_token": token, "computer_id": computer})


# ===== The written contract ==================================================================


def test_every_call_of_the_written_contract_is_answered(service):
    calls = re.findall(r"^\| `(GET|POST|PUT|DELETE) (/[^`]+)` \|", CONTRACT.read_text(encoding="utf-8"), re.MULTILINE)
    assert len(calls) >= 40
    for method, path in calls:
        concrete = re.sub(r"\{[a-z_]+\}", "abcdefgh12", path)
        answer = service.call(method, concrete, {} if method in ("POST", "PUT") else None)
        assert answer.error != "no_such_call", f"{method} {path}"


def test_a_field_the_contract_does_not_list_is_refused(service):
    fields = contract_fields()
    assert "POST /v1/account/code" in fields
    token = service.sign_in("fields@example.com")
    for call, spec in fields.items():
        method, path = call.split(" ", 1)
        body = {name: "x" for name in spec["required"]}
        body["not_in_the_contract"] = "x"
        answer = service.call(method, re.sub(r"\{[a-z_]+\}", "abcdefgh12", path), body, token=token)
        assert answer.status == 400 and answer.error == "unknown_field", call


def test_every_call_names_the_app_version(service):
    answer = service.call("POST", "/v1/account/code", {"email": "a@example.com"}, version=None)
    assert answer.status == 400 and answer.error == "version_missing"
    assert service.harness.outbox() == []


def test_an_error_names_its_code_and_a_sentence(service):
    answer = service.call("GET", "/v1/account")
    assert answer.status == 401
    assert answer.json["error"]["code"] == "signed_out"
    assert answer.json["error"]["message"]


# ===== An account by email code ==============================================================


def test_a_code_from_the_email_signs_in(service):
    asked = ask_code(service, "Maya@Example.com")
    assert asked.status == 200 and set(asked.json) == {"request_id", "expires_in"}
    assert asked.json["expires_in"] == 600
    mail = service.harness.outbox()[-1]
    assert mail["to"] == "maya@example.com"
    signed = service.call("POST", "/v1/account/sign-in", {
        "request_id": asked.json["request_id"], "code": service.code_for("maya@example.com"), "computer_id": PC1})
    assert signed.status == 200
    assert signed.json["email"] == "maya@example.com"
    me = service.call("GET", "/v1/account", token=signed.json["account_token"])
    assert me.status == 200 and me.json["email"] == "maya@example.com"
    assert me.json["pro"]["active"] is False
    assert me.json["links"] == {"published": 0, "published_limit": 3, "live": 0, "live_limit": 1}


def test_a_code_works_once(service):
    asked = ask_code(service, "once@example.com")
    body = {"request_id": asked.json["request_id"], "code": service.code_for("once@example.com"), "computer_id": PC1}
    assert service.call("POST", "/v1/account/sign-in", body).status == 200
    again = service.call("POST", "/v1/account/sign-in", body)
    assert again.status == 410 and again.error == "code_expired"


def test_the_sixth_try_fails_even_with_the_right_code(service):
    asked = ask_code(service, "guess@example.com")
    right = service.code_for("guess@example.com")
    wrong = f"{(int(right) + 1) % 10**8:08d}"
    for _ in range(5):
        answer = service.call("POST", "/v1/account/sign-in",
                              {"request_id": asked.json["request_id"], "code": wrong, "computer_id": PC1})
        assert answer.status == 401 and answer.error == "wrong_code"
    sixth = service.call("POST", "/v1/account/sign-in",
                         {"request_id": asked.json["request_id"], "code": right, "computer_id": PC1})
    assert sixth.status == 403 and sixth.error == "code_locked"


def test_a_code_ends_after_ten_minutes(service):
    asked = ask_code(service, "late@example.com")
    service.harness.advance(601)
    answer = service.call("POST", "/v1/account/sign-in", {
        "request_id": asked.json["request_id"], "code": service.code_for("late@example.com"), "computer_id": PC1})
    assert answer.status == 410 and answer.error == "code_expired"


def test_the_fourth_code_for_an_email_in_an_hour_is_refused(service):
    for _ in range(3):
        assert ask_code(service, "many@example.com").status == 200
    fourth = ask_code(service, "MANY@example.com")
    assert fourth.status == 429 and fourth.error == "too_many_codes"
    assert len(service.harness.outbox()) == 3
    service.harness.advance(HOUR + 1)
    assert ask_code(service, "many@example.com").status == 200


def test_the_eleventh_code_from_one_address_in_an_hour_is_refused(service):
    for n in range(10):
        assert ask_code(service, f"person{n}@example.com").status == 200
    eleventh = ask_code(service, "person10@example.com")
    assert eleventh.status == 429 and eleventh.error == "too_many_codes"


def test_twenty_wrong_tries_for_an_email_in_a_day_stop_it(service):
    email = "tries@example.com"
    for _round in range(4):
        asked = ask_code(service, email)
        assert asked.status == 200
        right = service.code_for(email)
        wrong = f"{(int(right) + 1) % 10**8:08d}"
        for _ in range(5):
            service.call("POST", "/v1/account/sign-in",
                         {"request_id": asked.json["request_id"], "code": wrong, "computer_id": PC1})
        service.harness.advance(HOUR + 1)
    asked = ask_code(service, email)
    answer = service.call("POST", "/v1/account/sign-in", {
        "request_id": asked.json["request_id"], "code": service.code_for(email), "computer_id": PC1})
    assert answer.status == 429 and answer.error == "too_many_tries"


@pytest.mark.parametrize("name", [
    "http://evil.example/claim",
    "visit evil.example now",
    "www.evil.example",
    '<a href="x">prize</a>',
    "a" * 41,
    "line\nbreak",
])
def test_a_computer_name_with_a_link_in_it_is_not_in_the_email(service, name):
    assert ask_code(service, "named@example.com", computer_name=name).status == 200
    body = service.harness.outbox()[-1]["body"]
    assert "evil" not in body and "href" not in body and "aaaaaaaaaa" not in body and "break" not in body
    assert "asked for on the computer" not in body


def test_a_plain_computer_name_is_in_the_email(service):
    assert ask_code(service, "named@example.com", computer_name="DESKTOP-MAYA_2").status == 200
    assert "DESKTOP-MAYA_2" in service.harness.outbox()[-1]["body"]


def test_an_unknown_email_gets_the_same_answer(service):
    service.sign_in("known@example.com")
    known = ask_code(service, "known@example.com")
    unknown = ask_code(service, "nobody@example.com")
    assert known.status == unknown.status == 200
    assert set(known.json) == set(unknown.json)
    assert known.json["expires_in"] == unknown.json["expires_in"]
    assert len(known.json["request_id"]) == len(unknown.json["request_id"])


def test_tokens_and_codes_are_unreadable_in_the_database(service):
    asked = ask_code(service, "secret@example.com")
    code = service.code_for("secret@example.com")
    token = service.call("POST", "/v1/account/sign-in", {
        "request_id": asked.json["request_id"], "code": code, "computer_id": PC1}).json["account_token"]
    pro_code = buy_pro(service, "secret@example.com")
    credits = service.call("POST", "/v1/credits/token", {"computer_id": PC1}, token=token).json["credits_token"]
    stored = service.harness.stored_text()
    assert token not in stored
    assert credits not in stored
    assert pro_code not in stored
    assert not re.search(rf"(?<!\d){code}(?!\d)", stored)


def test_sign_out_ends_this_token_and_everywhere_ends_all(service):
    one = service.sign_in("out@example.com", PC1)
    service.harness.advance(HOUR + 1)
    two = service.sign_in("out@example.com", PC2)
    credits = service.call("POST", "/v1/credits/token", {"computer_id": PC2}, token=two).json["credits_token"]
    assert service.call("POST", "/v1/account/sign-out", {}, token=one).status == 200
    assert service.call("GET", "/v1/account", token=one).status == 401
    assert service.call("GET", "/v1/account", token=two).status == 200
    three = service.sign_in("out@example.com", PC3)
    assert service.call("POST", "/v1/account/sign-out", {"everywhere": True}, token=three).status == 200
    assert service.call("GET", "/v1/account", token=two).status == 401
    service.harness.set_input("models", [QUICK])
    turn = service.call("POST", "/v1/models/chat/completions",
                        {"model": "quick-model", "messages": [{"role": "user", "content": "hi"}]}, token=credits)
    assert turn.status == 401


def test_delete_needs_a_fresh_code_and_removes_everything(service):
    email = "leaving@example.com"
    token = service.sign_in(email)
    service.call("POST", "/v1/links/publish", {"title": "Mine", "files": [{"path": "index.html", "data": b64(b"hi")}]},
                 token=token)
    refused = service.call("POST", "/v1/account/delete", {"request_id": "abcdefgh12", "code": "00000000"}, token=token)
    assert refused.status == 410
    asked = ask_code(service, email)
    done = service.call("POST", "/v1/account/delete",
                        {"request_id": asked.json["request_id"], "code": service.code_for(email)}, token=token)
    assert done.status == 200
    assert service.call("GET", "/v1/account", token=token).status == 401
    assert email not in service.harness.stored_text()


def test_another_accounts_code_cannot_delete(service):
    token = service.sign_in("keep@example.com")
    asked = ask_code(service, "other@example.com")
    answer = service.call("POST", "/v1/account/delete",
                          {"request_id": asked.json["request_id"], "code": service.code_for("other@example.com")},
                          token=token)
    assert answer.status == 403 and answer.error == "wrong_account"
    assert service.call("GET", "/v1/account", token=token).status == 200


# ===== Payment callbacks =====================================================================


def test_an_unsigned_payment_callback_is_refused(service):
    event = {"id": "evt_forged_0001", "type": "paid", "product": "credits_pack_25", "email": "x@example.com",
             "amount_cents": 2500}
    unsigned = request(service.url, "POST", "/v1/payments/callback", event, version=None)
    assert unsigned.status == 401 and unsigned.error == "bad_signature"
    raw, headers = service.harness.signed_callback(event)
    headers["Joyfillia-Signature"] = headers["Joyfillia-Signature"][:-4] + "0000"
    forged = request(service.url, "POST", "/v1/payments/callback", raw=raw, headers=headers, version=None)
    assert forged.status == 401
    raw, headers = service.harness.signed_callback(event)
    changed = raw.replace(b"2500", b"9900")
    assert request(service.url, "POST", "/v1/payments/callback", raw=changed, headers=headers,
                   version=None).status == 401
    token = service.sign_in("x@example.com")
    assert service.call("GET", "/v1/account", token=token).json["credits"]["balance"] == 0


def test_an_old_signed_callback_is_refused(service):
    raw, headers = service.harness.signed_callback(
        {"id": "evt_old_000001", "type": "paid", "product": "credits_pack_10", "email": "o@example.com",
         "amount_cents": 1000})
    service.harness.advance(301)
    assert request(service.url, "POST", "/v1/payments/callback", raw=raw, headers=headers,
                   version=None).status == 401


def test_the_same_event_twice_counts_once(service):
    event = {"id": "evt_twice_0001", "type": "paid", "product": "credits_monthly_20", "email": "twice@example.com",
             "amount_cents": 2000}
    first, second = service.pay(event), service.pay(event)
    assert first.json == {"counted": True}
    assert second.status == 200 and second.json == {"counted": False}
    token = service.sign_in("twice@example.com")
    credits = service.call("GET", "/v1/account", token=token).json["credits"]
    assert credits["balance"] == 2000 and credits["monthly"] == 2000


def test_credits_are_read_from_the_amount_paid(service):
    service.pay({"id": "evt_pack_00001", "type": "paid", "product": "credits_pack_10", "email": "p@example.com",
                 "amount_cents": 1000})
    token = service.sign_in("p@example.com")
    assert service.call("GET", "/v1/account", token=token).json["credits"]["packs"] == 1000


def test_a_refund_removes_pro(service):
    code = buy_pro(service, "refund@example.com", event="evt_buy_000001")
    token = activate(service, code, PC1).json["pro_token"]
    service.pay({"id": "evt_refund_001", "type": "refunded", "refunds": "evt_buy_000001", "product": "pro_yearly"})
    answer = renew(service, token, PC1)
    assert answer.status == 200 and answer.json["pro"] is False and answer.json["reason"] == "refunded"
    assert answer.json["message"]
    assert activate(service, code, PC2).status == 403


# ===== Pro on two computers ==================================================================


def test_a_pro_code_gives_a_signed_token_for_this_computer(service):
    code = buy_pro(service, "pro@example.com")
    answer = activate(service, code, PC1, "DESKTOP-MAYA")
    assert answer.status == 200
    payload = verify(service, "pro", answer.json["pro_token"])
    assert payload["computer_id"] == PC1
    assert payload["plan"] == "yearly"
    assert payload["ends"] - payload["issued_at"] == 30 * DAY
    assert payload["renew_after"] - payload["issued_at"] == 7 * DAY
    again = renew(service, answer.json["pro_token"], PC1)
    assert again.json["pro"] is True
    assert verify(service, "pro", again.json["pro_token"])["serial"] > payload["serial"]


def test_signing_in_shows_pro_and_its_computers(service):
    code = buy_pro(service, "both@example.com")
    activate(service, code, PC1, "DESKTOP-MAYA")
    token = service.sign_in("both@example.com")
    me = service.call("GET", "/v1/account", token=token).json
    assert me["pro"]["active"] is True and me["pro"]["plan"] == "yearly"
    assert [c["name"] for c in me["pro"]["computers"]] == ["DESKTOP-MAYA"]
    assert me["links"]["published_limit"] is None and me["links"]["live_limit"] == 25
    by_account = service.call("POST", "/v1/pro/activate", {"computer_id": PC2, "computer_name": "Laptop"}, token=token)
    assert by_account.status == 200


def test_a_pro_token_edited_by_one_byte_is_refused(service):
    code = buy_pro(service, "edit@example.com")
    token = activate(service, code, PC1).json["pro_token"]
    key_id, payload, signature = token.split(".")
    raw = bytearray(unb64url(payload))
    raw[raw.index(b"yearly")] = ord("Y")
    edited = f"{key_id}.{b64url(bytes(raw))}.{signature}"
    answer = renew(service, edited, PC1)
    assert answer.status == 401 and answer.error == "bad_pro_token"
    assert renew(service, token, PC2).status == 401  # another computer's id


def test_a_third_computer_asks_then_moves_pro_and_the_oldest_is_told(service):
    code = buy_pro(service, "move@example.com")
    first = activate(service, code, PC1, "First").json["pro_token"]
    service.harness.advance(60)
    second = activate(service, code, PC2, "Second").json["pro_token"]
    asked = activate(service, code, PC3, "Third")
    assert asked.status == 409 and asked.error == "two_computers"
    assert {c["name"] for c in asked.json["error"]["computers"]} == {"First", "Second"}
    moved = activate(service, code, PC3, "Third", move=True)
    assert moved.status == 200
    told = renew(service, first, PC1)
    assert told.json["pro"] is False and told.json["reason"] == "moved" and told.json["message"]
    assert renew(service, second, PC2).json["pro"] is True


def test_a_second_move_inside_seven_days_is_refused(service):
    code = buy_pro(service, "twice@example.com")
    activate(service, code, PC1)
    activate(service, code, PC2)
    assert activate(service, code, PC3, move=True).status == 200
    service.harness.advance(6 * DAY)
    again = activate(service, code, "computer-four-000004", move=True)
    assert again.status == 409 and again.error == "move_too_soon"
    service.harness.advance(DAY + 1)
    assert activate(service, code, "computer-four-000004", move=True).status == 200


def test_a_renewed_code_ends_the_old_one(service):
    email = "leaked@example.com"
    old = buy_pro(service, email)
    token = activate(service, old, PC1).json["pro_token"]
    account = service.sign_in(email)
    assert service.call("POST", "/v1/pro/replace-code", {"code": old}, token=account).status == 200
    new = service.pro_code_for(email)
    assert new != old
    refused = activate(service, old, PC2)
    assert refused.status == 403 and refused.error == "code_replaced"
    assert renew(service, token, PC1).json["reason"] == "replaced"
    assert activate(service, new, PC1).status == 200


def test_another_accounts_code_cannot_be_replaced(service):
    code = buy_pro(service, "owner@example.com")
    stranger = service.sign_in("stranger@example.com")
    answer = service.call("POST", "/v1/pro/replace-code", {"code": code}, token=stranger)
    assert answer.status == 404
    assert activate(service, code, PC1).status == 200


def test_remove_takes_pro_from_a_computer(service):
    code = buy_pro(service, "remove@example.com")
    one = activate(service, code, PC1).json["pro_token"]
    two = activate(service, code, PC2).json["pro_token"]
    assert service.call("POST", "/v1/pro/release", {"pro_token": one, "computer_id": PC2}).status == 200
    assert renew(service, two, PC2).json["reason"] == "removed"
    assert activate(service, code, PC3).status == 200  # a free place again, and no move used


# ===== Credits ===============================================================================


def _credits(service, email="credits@example.com", event="evt_cred_00001", product="credits_pack_10", amount=1000):
    service.harness.set_input("models", [QUICK, LARGE])
    if amount:
        service.pay({"id": event, "type": "paid", "product": product, "email": email, "amount_cents": amount})
    account = service.sign_in(email)
    credits = service.call("POST", "/v1/credits/token", {"computer_id": PC1}, token=account)
    assert credits.status == 200
    return account, credits.json["credits_token"]


def turn(service, credits, model="quick-model", text="hello", max_tokens=None):
    body = {"model": model, "messages": [{"role": "user", "content": text}]}
    if max_tokens:
        body["max_tokens"] = max_tokens
    return service.call("POST", "/v1/models/chat/completions", body, token=credits, version=None)


def test_prices_list_each_offered_model(service):
    service.harness.set_input("models", [QUICK, LARGE])
    prices = service.call("GET", "/v1/credits/prices").json["models"]
    assert {(m["model"], m["credits_per_usual_turn"]) for m in prices} == {("quick-model", 2), ("large-model", 12)}


def test_a_turn_larger_than_the_balance_is_refused_before_the_model_is_called(service):
    _account, credits = _credits(service, amount=0)
    service.pay({"id": "evt_small_0001", "type": "paid", "product": "credits_pack_10",
                 "email": "credits@example.com", "amount_cents": 100})  # 100 credits
    answer = turn(service, credits, "large-model", max_tokens=4000)  # can cost up to 160 credits
    assert answer.status == 402 and answer.error == "balance_low"
    assert service.harness.model_calls() == 0


def test_the_credits_charged_come_back_by_request_id(service):
    account, credits = _credits(service)
    answer = turn(service, credits, "quick-model", max_tokens=200)
    assert answer.status == 200
    request_id = answer.json["id"]
    assert answer.headers["x-request-id"] == request_id
    assert answer.json["usage"]["prompt_tokens"] > 0
    charges = service.call("GET", f"/v1/credits/charges?request_id={request_id}", token=account).json["charges"]
    assert charges[0]["found"] is True and charges[0]["credits"] >= 1 and charges[0]["model"] == "quick-model"
    balance = service.call("GET", "/v1/account", token=account).json["credits"]["balance"]
    assert balance == 1000 - charges[0]["credits"]  # the rest of what was held came back
    other = service.sign_in("other@example.com")
    theirs = service.call("GET", f"/v1/credits/charges?request_id={request_id}", token=other).json["charges"]
    assert theirs == [{"request_id": request_id, "found": False}]


def test_a_credits_token_calls_only_the_models(service):
    account, credits = _credits(service)
    assert service.call("GET", "/v1/account", token=credits).status == 401
    assert turn(service, account).status == 401
    service.harness.advance(DAY + 1)
    assert turn(service, credits).status == 401


def test_a_second_starter_credit_on_the_same_computer_is_refused(service):
    service.harness.set_input("models", [QUICK, LARGE])
    first = service.sign_in("first@example.com")
    got = service.call("POST", "/v1/credits/starter", {"computer_id": PC1}, token=first)
    assert got.status == 200 and got.json["credits"] == 50
    assert service.call("POST", "/v1/credits/starter", {"computer_id": PC2}, token=first).status == 409
    second = service.sign_in("second@example.com")
    again = service.call("POST", "/v1/credits/starter", {"computer_id": PC1}, token=second)
    assert again.status == 409 and again.error == "starter_used"


def test_the_starter_credit_is_for_the_quick_model_only(service):
    account, credits = _credits(service, amount=0)
    service.call("POST", "/v1/credits/starter", {"computer_id": PC1}, token=account)
    assert turn(service, credits, "large-model", max_tokens=100).error == "balance_low"
    assert turn(service, credits, "quick-model", max_tokens=100).status == 200


def test_no_starter_credit_for_a_throwaway_email_domain(service):
    service.harness.set_input("disposable-domains", ["throwaway.test"])
    account = service.sign_in("someone@throwaway.test")
    answer = service.call("POST", "/v1/credits/starter", {"computer_id": PC1}, token=account)
    assert answer.status == 403 and answer.error == "starter_not_offered"


def test_a_daily_cap_stops_spending(service):
    _account, credits = _credits(service, product="credits_pack_25", amount=2500)
    service.harness.set_input("models", [QUICK, LARGE, {**LARGE, "name": "dear-model", "output_credits_per_1k": 150}])
    answer = turn(service, credits, "dear-model", max_tokens=4000)  # could cost 600 credits; the cap is 500
    assert answer.status == 402 and answer.error == "daily_cap"
    assert service.harness.model_calls() == 0
    assert turn(service, credits, "large-model", max_tokens=4000).status == 200  # 161 at most: under the cap


# ===== Published links =======================================================================


def test_a_published_copy_is_served_byte_for_byte_on_its_own_address(service):
    token = service.sign_in("pub@example.com")
    page = b"<!doctype html><h1>Hello</h1>"
    picture = bytes(range(256))
    answer = service.call("POST", "/v1/links/publish", {"title": "My page", "files": [
        {"path": "index.html", "data": b64(page)}, {"path": "img/a.png", "data": b64(picture)}]}, token=token)
    assert answer.status == 200
    link = answer.json["url"]
    assert not link.startswith(service.url)
    base, path = link.rsplit("/", 2)[0], "/" + link.rsplit("/", 2)[1] + "/"
    got = service.at(base, "GET", path)
    assert got.status == 200 and got.raw == page and got.headers["content-type"].startswith("text/html")
    assert service.at(base, "GET", path + "img/a.png").raw == picture
    listed = service.call("GET", "/v1/links", token=token).json["links"]
    assert [x["title"] for x in listed] == ["My page"]
    updated = service.call("PUT", f"/v1/links/{answer.json['id']}",
                           {"files": [{"path": "index.html", "data": b64(b"new")}]}, token=token)
    assert updated.status == 200 and service.at(base, "GET", path).raw == b"new"
    assert service.at(base, "GET", path + "img/a.png").status == 404
    assert service.call("DELETE", f"/v1/links/{answer.json['id']}", token=token).status == 200
    assert service.at(base, "GET", path).status == 404


def test_a_fourth_link_on_free_is_refused_and_pro_has_no_limit(service):
    token = service.sign_in("four@example.com")
    files = [{"path": "index.html", "data": b64(b"x")}]
    for n in range(3):
        assert service.call("POST", "/v1/links/publish", {"title": f"L{n}", "files": files}, token=token).status == 200
    fourth = service.call("POST", "/v1/links/publish", {"title": "L3", "files": files}, token=token)
    assert fourth.status == 403 and fourth.error == "free_limit" and fourth.json["error"]["message"]
    buy_pro(service, "four@example.com")
    assert service.call("POST", "/v1/links/publish", {"title": "L3", "files": files}, token=token).status == 200


def test_another_account_cannot_change_a_link(service):
    owner = service.sign_in("owner@example.com")
    link = service.call("POST", "/v1/links/publish",
                        {"title": "T", "files": [{"path": "index.html", "data": b64(b"x")}]}, token=owner).json
    stranger = service.sign_in("stranger@example.com")
    assert service.call("DELETE", f"/v1/links/{link['id']}", token=stranger).status == 404
    assert service.call("PUT", f"/v1/links/{link['id']}",
                        {"files": [{"path": "index.html", "data": b64(b"y")}]}, token=stranger).status == 404


@pytest.mark.parametrize("path", ["../escape.html", "/abs.html", "a/../../b", "a\\b.html", "a//b", ".", "x/./y", ""])
def test_a_file_path_outside_the_copy_is_refused(service, path):
    token = service.sign_in("paths@example.com")
    answer = service.call("POST", "/v1/links/publish",
                          {"title": "T", "files": [{"path": path, "data": b64(b"x")}]}, token=token)
    assert answer.status == 400 and answer.error == "bad_path"


def test_a_copy_larger_than_25_mb_is_refused(service):
    token = service.sign_in("big@example.com")
    half = b64(b"\0" * (13 * 1024 * 1024))
    answer = service.call("POST", "/v1/links/publish", {"title": "Big", "files": [
        {"path": "a.bin", "data": half}, {"path": "b.bin", "data": half}]}, token=token)
    assert answer.status == 413 and answer.error == "too_large"


# ===== Live links ============================================================================


def _live(service, email="live@example.com", password="plum-river-42", hours=2):
    token = service.sign_in(email)
    opened = service.call("POST", "/v1/live/open", {"hours": hours, "password": password, "title": "Demo"},
                          token=token)
    assert opened.status == 200, opened
    return token, opened.json


def _visit(service, link, password=None, path=""):
    import http.client
    from urllib.parse import urlsplit
    url = urlsplit(link)
    headers = {}
    if password is not None:
        headers["Authorization"] = "Basic " + base64.b64encode(f"visitor:{password}".encode()).decode()
    conn = http.client.HTTPConnection(url.hostname, url.port, timeout=40)
    try:
        conn.request("GET", url.path + path, headers=headers)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def test_a_live_links_password_is_kept_only_as_a_slow_salted_hash(service):
    _token, live = _live(service, password="plum-river-42")
    stored = service.harness.stored_text()
    assert "plum-river-42" not in stored
    assert "scrypt$16384$8$1$" in stored
    assert live["ticket"] not in stored


def test_five_wrong_passwords_close_the_link(service):
    _token, live = _live(service)
    assert _visit(service, live["url"])[0] == 401
    for _ in range(4):
        assert _visit(service, live["url"], "wrong-password")[0] == 401
    assert _visit(service, live["url"], "wrong-password")[0] == 410
    assert _visit(service, live["url"], "plum-river-42")[0] == 410
    nxt = service.call("GET", f"/v1/live/{live['id']}/next", token=live["ticket"])
    assert nxt.status == 410


def test_a_visitor_with_the_password_reaches_the_computer_and_nothing_more(service):
    import threading
    _token, live = _live(service)
    seen = {}

    def computer():
        nxt = service.call("GET", f"/v1/live/{live['id']}/next?wait=20", token=live["ticket"])
        seen["request"] = nxt.json
        service.call("POST", f"/v1/live/{live['id']}/answer", {
            "request_id": nxt.json["request_id"], "status": 200,
            "headers": {"Content-Type": "text/html"}, "body": b64(b"<p>live</p>")}, token=live["ticket"])

    worker = threading.Thread(target=computer)
    worker.start()
    status, body = _visit(service, live["url"], "plum-river-42", "page?x=1")
    worker.join(30)
    assert status == 200 and body == b"<p>live</p>"
    assert seen["request"]["path"] == "/page?x=1"
    assert not {k.lower() for k in seen["request"]["headers"]} & {"authorization", "host"}
    wrong_ticket = service.call("GET", f"/v1/live/{live['id']}/next", token="live_not-the-ticket")
    assert wrong_ticket.status == 401


def test_an_answer_with_a_broken_header_is_refused(service):
    _token, live = _live(service)
    answer = service.call("POST", f"/v1/live/{live['id']}/answer", {
        "request_id": "abcdefgh12", "status": 200, "headers": {"X-A": "ok\r\nSet-Cookie: x=1"}, "body": ""},
        token=live["ticket"])
    assert answer.status == 400


def test_on_free_a_second_live_link_is_refused(service):
    token, _live_link = _live(service)
    second = service.call("POST", "/v1/live/open", {"hours": 1, "password": "another-pass"}, token=token)
    assert second.status == 403 and second.error == "free_limit"


def test_a_live_link_ends_at_its_time_and_on_stop(service):
    token, live = _live(service, hours=1)
    assert service.call("POST", "/v1/live/open", {"hours": 3, "password": "another-pass"}, token=token).status == 400
    service.harness.advance(HOUR + 1)
    assert _visit(service, live["url"], "plum-river-42")[0] == 410
    assert service.call("GET", f"/v1/live/{live['id']}/next", token=live["ticket"]).status == 410
    again = service.call("POST", "/v1/live/open", {"hours": 1, "password": "another-pass"}, token=token).json
    assert service.call("DELETE", f"/v1/live/{again['id']}", token=token).status == 200
    assert _visit(service, again["url"], "another-pass")[0] == 410


# ===== Signed answers ========================================================================


def test_every_signed_answer_names_its_purpose_key_serial_and_end(service):
    keys = service.harness.public_keys()
    assert set(keys) == {"pro", "notice", "store"}
    assert len({k[0]["key"] for k in keys.values()}) == 3  # the store key is not the Pro key
    code = buy_pro(service, "signed@example.com")
    verify(service, "pro", activate(service, code, PC1).json["pro_token"])
    service.harness.set_input("notice", {"serial": 7, "expires_at": service.harness.now() + DAY,
                                         "programs_off": ["a-vendor-program"], "lowest_version": "1.0.0"})
    notice = verify(service, "notice", service.call("GET", "/v1/notices").json["notice"])
    assert notice["serial"] == 7 and notice["programs_off"] == ["a-vendor-program"]
    item = _admitted_item(service)
    package = service.call("GET", f"/v1/store/items/{item}/package").json
    signed = verify(service, "store", package["signed"])
    import hashlib
    assert signed["sha256"] == hashlib.sha256(base64.b64decode(package["package"])).hexdigest()
    assert signed["item_id"] == item
    with pytest.raises((InvalidSignature, KeyError)):
        verify(service, "pro", package["signed"])  # a store signature is not a Pro token


def test_no_notice_is_a_signed_notice_naming_no_program(service):
    # Send back 2 of brief 099: the answer is never `null`, which nobody signed and which repairs nothing.
    first = service.call("GET", "/v1/notices").json["notice"]
    assert isinstance(first, str)
    assert verify(service, "notice", first)["programs_off"] == []
    service.harness.set_input("notice", {"serial": 7, "expires_at": service.harness.now() + DAY, "programs_off": ["a-vendor-program"]})
    assert verify(service, "notice", service.call("GET", "/v1/notices").json["notice"])["serial"] == 7
    # Withdrawn: still signed, naming nothing, with a higher serial than the last one it served.
    (service.harness.inputs / "notice.json").unlink()
    withdrawn = verify(service, "notice", service.call("GET", "/v1/notices").json["notice"])
    assert withdrawn["programs_off"] == [] and withdrawn["serial"] == 8


# ===== The store =============================================================================


def _admitted_item(service, email="maker@example.com") -> str:
    token = service.sign_in(email)
    submitted = service.call("POST", "/v1/store/submit", {
        "kind": "plugin", "name": "Timer", "line": "A timer for a Session.", "reaches": ["Keeps notes in its own box"],
        "price": {"kind": "free"}, "package": b64(b"package bytes"), "maker_name": "A maker"}, token=token)
    assert submitted.status == 200 and submitted.json["status"] == "queued"
    item = submitted.json["id"]
    assert service.call("GET", f"/v1/store/items/{item}").status == 404
    reviewer = service.harness.reviewer_token()
    assert service.call("POST", f"/v1/queue/{item}/admit", token=token).status == 401
    assert [q["id"] for q in service.call("GET", "/v1/queue", token=reviewer).json["queue"]] == [item]
    assert service.call("POST", f"/v1/queue/{item}/admit", token=reviewer).status == 200
    return item


def test_a_store_item_appears_only_after_a_person_lets_it_in(service):
    item = _admitted_item(service)
    items = service.call("GET", "/v1/store/items?q=timer").json["items"]
    assert [i["id"] for i in items] == [item] and items[0]["checked"] is True
    page = service.call("GET", f"/v1/store/items/{item}").json
    maker = service.call("GET", f"/v1/store/makers/{page['maker_id']}").json
    assert maker["name"] == "A maker" and [i["id"] for i in maker["items"]] == [item]
    assert service.call("POST", "/v1/store/report", {"item_id": item, "reason": "It does not work."}).status == 200


def test_a_refused_item_never_appears(service):
    token = service.sign_in("maker@example.com")
    item = service.call("POST", "/v1/store/submit", {
        "kind": "prompt", "name": "P", "line": "L", "reaches": [], "price": {"kind": "free"},
        "package": b64(b"p"), "maker_name": "M"}, token=token).json["id"]
    reviewer = service.harness.reviewer_token()
    assert service.call("POST", f"/v1/queue/{item}/refuse", {"reason": "It asks for keys."}, token=reviewer).status == 200
    assert service.call("GET", "/v1/store/items").json["items"] == []
    assert service.call("GET", f"/v1/store/items/{item}/package").status == 404


# ===== Sync and sharing ======================================================================


def test_a_synced_plugin_comes_back_as_sent_and_is_shared_only_with_named_people(service):
    owner = service.sign_in("sync@example.com")
    package = b"the plugin's packed bytes"
    put = service.call("PUT", "/v1/sync/plugins/timer", {"package": b64(package)}, token=owner)
    assert put.status == 200
    import hashlib
    assert put.json["sha256"] == hashlib.sha256(package).hexdigest()
    got = service.call("GET", "/v1/sync/plugins/timer", token=owner).json
    assert base64.b64decode(got["package"]) == package
    assert service.call("POST", "/v1/share/plugin", {"name": "timer", "emails": ["friend@example.com"]},
                        token=owner).status == 200
    outsider = service.sign_in("outsider@example.com")
    assert service.call("GET", "/v1/sync/plugins/timer", token=outsider).status == 404
    assert service.call("GET", "/v1/share/plugins", token=outsider).json["plugins"] == []
    friend = service.sign_in("friend@example.com")
    shared = service.call("GET", "/v1/share/plugins", token=friend).json["plugins"]
    assert [p["name"] for p in shared] == ["timer"]
    assert base64.b64decode(service.call("GET", f"/v1/share/plugins/{shared[0]['id']}", token=friend)
                            .json["package"]) == package
    assert not [m for m in service.harness.outbox() if m["to"] == "friend@example.com" and "timer" in m["body"]]
    assert service.call("DELETE", "/v1/sync/plugins/timer", token=owner).status == 200
    assert service.call("GET", "/v1/sync/plugins", token=owner).json["plugins"] == []


# ===== The broker's place ====================================================================


def test_a_broker_call_waits_for_the_app_to_be_connected(service):
    token = service.sign_in("broker@example.com")
    before = service.call("POST", "/v1/broker/call", {"app": "notes-app", "action": "list"}, token=token)
    assert before.status == 409 and before.error == "not_connected"
    sign_in = service.call("POST", "/v1/broker/connect", {"app": "notes-app"}, token=token).json["sign_in_url"]
    assert sign_in.startswith(service.url)
    assert service.at(service.url, "GET", sign_in[len(service.url):]).status == 200
    after = service.call("POST", "/v1/broker/call", {"app": "notes-app", "action": "list"}, token=token)
    assert after.status == 200 and after.json["result"]["done"] is True


def test_the_app_version_is_what_is_sent(service):
    # The version header is the only thing a notices call carries.
    assert service.call("GET", "/v1/notices", version=APP_VERSION).status == 200


# ===== Found in the builder's own review =====================================================


def test_a_live_ticket_cannot_answer_another_links_visitor(service):
    import threading
    buy_pro(service, "two-links@example.com")
    token = service.sign_in("two-links@example.com")
    first = service.call("POST", "/v1/live/open", {"hours": 1, "password": "first-password"}, token=token).json
    second = service.call("POST", "/v1/live/open", {"hours": 1, "password": "second-password"}, token=token).json
    got = {}

    def visitor():
        got["visit"] = _visit(service, first["url"], "first-password")

    worker = threading.Thread(target=visitor)
    worker.start()
    nxt = service.call("GET", f"/v1/live/{first['id']}/next?wait=20", token=first["ticket"]).json
    hijack = service.call("POST", f"/v1/live/{second['id']}/answer",
                          {"request_id": nxt["request_id"], "status": 200, "body": b64(b"not yours")},
                          token=second["ticket"])
    assert hijack.status == 404 and hijack.error == "no_such_request"
    service.call("POST", f"/v1/live/{first['id']}/answer",
                 {"request_id": nxt["request_id"], "status": 200, "body": b64(b"yours")}, token=first["ticket"])
    worker.join(30)
    assert got["visit"] == (200, b"yours")


@pytest.mark.parametrize("hours", [1.0, 1.5, True, "2"])
def test_a_live_links_hours_are_a_whole_number_of_the_four(service, hours):
    token = service.sign_in("hours@example.com")
    answer = service.call("POST", "/v1/live/open", {"hours": hours, "password": "plum-river-42"}, token=token)
    assert answer.status == 400


def test_a_deleted_accounts_pro_reads_ended_at_renewal(service):
    email = "gone@example.com"
    code = buy_pro(service, email)
    pro = activate(service, code, PC1).json["pro_token"]
    account = service.sign_in(email)
    asked = ask_code(service, email)
    service.call("POST", "/v1/account/delete", {"request_id": asked.json["request_id"],
                                                "code": service.code_for(email)}, token=account)
    answer = renew(service, pro, PC1)
    assert answer.status == 200 and answer.json == {"pro": False, "reason": "ended", "message": answer.json["message"]}


def test_a_callback_signature_with_spaces_is_read(service):
    raw, headers = service.harness.signed_callback(
        {"id": "evt_space_0001", "type": "paid", "product": "credits_pack_10", "email": "s@example.com",
         "amount_cents": 1000})
    headers["Joyfillia-Signature"] = headers["Joyfillia-Signature"].replace(",", ", ")
    assert request(service.url, "POST", "/v1/payments/callback", raw=raw, headers=headers,
                   version=None).json == {"counted": True}


# ===== After the security review (brief 068) =================================================


def test_a_computer_id_with_a_trailing_newline_is_refused(service):
    account = service.sign_in("newline-id@example.com")
    assert service.call("POST", "/v1/credits/starter", {"computer_id": PC1}, token=account).status == 200
    other = service.sign_in("newline-id-2@example.com")
    answer = service.call("POST", "/v1/credits/starter", {"computer_id": PC1 + "\n"}, token=other)
    assert answer.status == 400 and answer.error == "bad_computer_id"


def test_an_email_with_a_trailing_newline_is_refused(service):
    answer = ask_code(service, "v@example.com\n")
    assert answer.status == 400 and answer.error == "bad_email"
    assert service.harness.outbox() == []


def test_a_published_path_ending_in_a_newline_is_refused(service):
    token = service.sign_in("newline-path@example.com")
    answer = service.call("POST", "/v1/links/publish",
                          {"title": "T", "files": [{"path": "index.html\n", "data": b64(b"x")}]}, token=token)
    assert answer.status == 400 and answer.error == "bad_path"


def test_a_shared_plugin_is_read_only_by_its_recipient(service):
    owner = service.sign_in("sharer@example.com")
    service.call("PUT", "/v1/sync/plugins/timer", {"package": b64(b"bytes")}, token=owner)
    service.call("POST", "/v1/share/plugin", {"name": "timer", "emails": ["friend@example.com"]}, token=owner)
    friend = service.sign_in("friend@example.com")
    share_id = service.call("GET", "/v1/share/plugins", token=friend).json["plugins"][0]["id"]
    for stranger in (service.sign_in("stranger@example.com"), owner):
        answer = service.call("GET", f"/v1/share/plugins/{share_id}", token=stranger)
        assert answer.status == 404 and answer.json["error"]["code"] == "not_found"
    assert service.call("GET", f"/v1/share/plugins/{share_id}", token=friend).status == 200


def test_the_queue_page_is_for_the_reviewer_and_escapes_what_makers_wrote(service):
    maker = service.sign_in("maker@example.com")
    service.call("POST", "/v1/store/submit", {
        "kind": "plugin", "name": "<script>alert(1)</script>", "line": "<img src=x onerror=alert(1)>",
        "reaches": ["<b>everything</b>"], "price": {"kind": "free"}, "package": b64(b"p"),
        "maker_name": "M"}, token=maker)
    assert service.at(service.url, "GET", "/queue").status == 401
    assert service.at(service.url, "GET", "/queue", token=maker).status == 401
    page = service.at(service.url, "GET", "/queue", token=service.harness.reviewer_token())
    assert page.status == 200 and page.headers["content-type"].startswith("text/html")
    assert page.headers["content-security-policy"] == "default-src 'none'"
    text = page.raw.decode()
    assert "<script>" not in text and "<img" not in text and "<b>everything</b>" not in text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text and "&lt;b&gt;everything&lt;/b&gt;" in text


def test_a_code_request_keeps_the_email_and_address_no_longer_than_the_limits_need(service):
    assert ask_code(service, "brief-visit@example.com").status == 200
    assert "brief-visit@example.com" in service.harness.stored_text()
    service.harness.advance(11 * 60)  # past the code's 10 minutes
    service.call("GET", "/v1/credits/prices")
    stored = service.harness.stored_text()
    assert "brief-visit@example.com" not in stored
    assert "127.0.0.1" in stored  # the per-address limit still needs it for the hour
    service.harness.advance(HOUR)
    service.call("GET", "/v1/credits/prices")
    assert "127.0.0.1" not in service.harness.stored_text()


def test_a_used_code_request_is_not_kept(service):
    service.sign_in("used@example.com")
    stored = service.harness.stored_text()
    assert stored.count("used@example.com") == 1  # the account only


def test_an_account_stores_at_most_50_plugins(service):
    token = service.sign_in("many-plugins@example.com")
    for n in range(50):
        assert service.call("PUT", f"/v1/sync/plugins/p{n}", {"package": b64(b"x")}, token=token).status == 200
    answer = service.call("PUT", "/v1/sync/plugins/p50", {"package": b64(b"x")}, token=token)
    assert answer.status == 409 and answer.error == "sync_full"
    assert service.call("PUT", "/v1/sync/plugins/p0", {"package": b64(b"y")}, token=token).status == 200  # a new version


def test_an_accounts_plugins_are_100_mb_at_most_in_all(service):
    token = service.sign_in("big-plugins@example.com")
    full = b64(b"\0" * (25 * 1024 * 1024))
    for n in range(4):
        assert service.call("PUT", f"/v1/sync/plugins/big{n}", {"package": full}, token=token).status == 200
    answer = service.call("PUT", "/v1/sync/plugins/one-more", {"package": b64(b"x")}, token=token)
    assert answer.status == 409 and answer.error == "sync_full"


def test_an_account_has_at_most_10_items_waiting_in_the_store_queue(service):
    token = service.sign_in("busy-maker@example.com")
    item = {"kind": "prompt", "name": "P", "line": "L", "reaches": [], "price": {"kind": "free"},
            "package": b64(b"p"), "maker_name": "M"}
    for _ in range(10):
        assert service.call("POST", "/v1/store/submit", item, token=token).status == 200
    answer = service.call("POST", "/v1/store/submit", item, token=token)
    assert answer.status == 409 and answer.error == "queue_full"


def test_an_account_shares_with_at_most_50_people_an_hour(service):
    token = service.sign_in("sharer@example.com")
    service.call("PUT", "/v1/sync/plugins/timer", {"package": b64(b"x")}, token=token)
    for batch in range(5):
        emails = [f"r{batch}-{n}@example.com" for n in range(10)]
        assert service.call("POST", "/v1/share/plugin", {"name": "timer", "emails": emails}, token=token).status == 200
    answer = service.call("POST", "/v1/share/plugin", {"name": "timer", "emails": ["one-more@example.com"]},
                          token=token)
    assert answer.status == 429 and answer.error == "too_many_shares"
    service.harness.advance(HOUR + 1)
    assert service.call("POST", "/v1/share/plugin", {"name": "timer", "emails": ["one-more@example.com"]},
                        token=token).status == 200


def test_a_recipient_has_at_most_50_shares_waiting_and_can_clear_them(service):
    target = "target@example.com"
    senders = []
    for n in range(6):
        token = service.sign_in(f"sender{n}@example.com")
        for p in range(10 if n < 5 else 1):
            service.call("PUT", f"/v1/sync/plugins/s{p}", {"package": b64(b"x")}, token=token)
        senders.append(token)
        if n % 3 == 2:
            service.harness.advance(HOUR + 1)  # the per-address limit on codes
    for token in senders[:5]:
        for p in range(10):
            assert service.call("POST", "/v1/share/plugin", {"name": f"s{p}", "emails": [target]},
                                token=token).status == 200
    full = service.call("POST", "/v1/share/plugin", {"name": "s0", "emails": [target]}, token=senders[5])
    assert full.status == 409 and full.error == "recipient_full"
    again = service.call("POST", "/v1/share/plugin", {"name": "s0", "emails": [target]}, token=senders[0])
    assert again.status == 200  # the same plugin from the same sender replaces its share
    recipient = service.sign_in(target)
    waiting = service.call("GET", "/v1/share/plugins", token=recipient).json["plugins"]
    assert len(waiting) == 50
    assert service.call("DELETE", f"/v1/share/plugins/{waiting[0]['id']}", token=recipient).status == 200
    assert service.call("POST", "/v1/share/plugin", {"name": "s0", "emails": [target]},
                        token=senders[5]).status == 200


@pytest.mark.parametrize("wait", ["nan", "inf", "-inf", "-1", "26", "abc"])
def test_a_live_wait_is_a_finite_number_inside_the_limit(service, wait):
    _token, live = _live(service)
    answer = service.call("GET", f"/v1/live/{live['id']}/next?wait={wait}", token=live["ticket"], timeout=10)
    assert answer.status == 400 and answer.error == "bad_field"
