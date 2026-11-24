"""Version 2 of the contract (`../v2.md`): sales, refunds, what each maker is owed, and payouts.

Stage 8's plan, phase 7. The stand-in keeps these rules in its books (`../../standin/books.py`). Two kinds of
test: the books' own, each on an empty database of its own (the rules to the second and the cent), and the
served calls, against any address like version 1's (the stand-in by default; `conftest.py`). The check of
the phase is in both: a sale refunded inside 30 days is never paid out; a payout is made only after the
refund period; a change of payout details asks for a code. Version 1's tests (`test_contract.py`) are not
touched by any of this.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sqlite3
import threading
from pathlib import Path

import pytest
from .conftest import STANDIN, request

HERE = Path(__file__).resolve().parent
CONTRACT_V1 = HERE.parent / "v1.md"
CONTRACT_V2 = HERE.parent / "v2.md"
BOOKS = HERE.parents[1] / "standin" / "books.py"

DAY = 86_400
T0 = 1_800_000_000  # a fixed start, so a test never depends on the wall clock
PEPPER = b"p" * 32
MAKER_A, MAKER_B = "maker-aaaaaaaa", "maker-bbbbbbbb"
ITEM = "item-00000001"
REF_A, REF_B = "acct_maker_a_0001", "acct_thief_00000009"


def _load_books():
    # Its own name: the add-on has a `books` module of its own, and the two must never be confused.
    spec = importlib.util.spec_from_file_location("standin_books_v2_tests", BOOKS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


books = _load_books()


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    books.setup(conn)
    try:
        yield conn
    finally:
        conn.close()


def sell(db, sale_id="sale-00000001", *, maker=MAKER_A, amount=1000, share=800, at=T0):
    return books.record_sale(db, sale_id, ITEM, maker, amount, share, at)


def confirmed_details(db, maker=MAKER_A, ref=REF_A, at=T0):
    request_id, code = books.ask_payout_details(db, maker, ref, PEPPER, at)
    books.confirm_payout_details(db, maker, request_id, code, PEPPER, at + 60)


# ===== The written contract ==================================================================


def _block(text: str, name: str) -> dict:
    found = re.search(rf"<!-- {name}:start -->\s*```json\n(.*?)\n```\s*<!-- {name}:end -->", text, re.DOTALL)
    assert found, f"v2.md has no {name} block"
    return json.loads(found.group(1))


def test_version_2_is_written_beside_version_1_and_takes_none_of_its_calls():
    v1 = CONTRACT_V1.read_text(encoding="utf-8")
    v2 = CONTRACT_V2.read_text(encoding="utf-8")
    v1_calls = re.findall(r"^\| `(?:GET|POST|PUT|DELETE) (/[^`]+)` \|", v1, re.MULTILINE)
    v2_calls = re.findall(r"^\| `(GET|POST|PUT|DELETE) (/[^`]+)` \|", v2, re.MULTILINE)
    assert v2_calls, "v2.md lists its calls"
    assert all(path.startswith("/v2/") for _m, path in v2_calls)
    assert not any(path.startswith("/v2/") for path in v1_calls)
    fields = _block(v2, "fields")
    for method, path in v2_calls:
        # As in version 1, the payment callback's body is the payment company's, not the contract's.
        if method in ("POST", "PUT") and path != "/v2/payments/callback":
            assert f"{method} {path}" in fields, f"{method} {path} has no fields in v2.md"
    for key, value in fields.items():
        assert set(value) == {"required", "optional"}, key


def test_the_numbers_in_v2_are_the_books_numbers():
    numbers = _block(CONTRACT_V2.read_text(encoding="utf-8"), "numbers")
    assert numbers == {
        "refund_period_days": books.REFUND_PERIOD // DAY,
        "details_code_digits": books.DETAILS_CODE_DIGITS,
        "details_code_minutes": books.DETAILS_CODE_LIFETIME // 60,
        "details_code_tries": books.DETAILS_CODE_TRIES,
        "details_codes_per_hour": books.DETAILS_CODES_PER_HOUR,
        "sale_cents_max": books.SALE_CENTS_MAX,
    }
    assert books.REFUND_PERIOD == 30 * DAY


# ===== A sale, counted once ==================================================================


def test_a_sale_is_owed_to_its_maker_and_held(db):
    assert sell(db) is True
    mine = books.earnings(db, MAKER_A, T0 + 60)
    assert mine["held_cents"] == 800 and mine["ready_cents"] == 0 and mine["owed_cents"] == 800
    assert mine["next_ready_at"] == T0 + books.REFUND_PERIOD
    assert mine["month_sales"] == 1 and mine["month_cents"] == 800
    other = books.earnings(db, MAKER_B, T0 + 60)
    assert other["owed_cents"] == 0 and other["month_sales"] == 0


def test_the_same_sale_twice_counts_once(db):
    assert sell(db) is True
    assert sell(db, amount=99_999, share=99_999) is False
    assert books.earnings(db, MAKER_A, T0)["owed_cents"] == 800


@pytest.mark.parametrize(("field", "value"), [
    ("sale_id", "short"), ("sale_id", "sale-00000001\n"), ("sale_id", 12345678),
    ("item_id", "../item-0001"), ("maker_id", ""), ("maker_id", None),
    ("amount", 0), ("amount", -5), ("amount", True), ("amount", 10.5), ("amount", "1000"),
    ("amount", 10_000_001), ("share", -1), ("share", 1001), ("share", False), ("at", "now"), ("at", 1.5),
], ids=lambda v: repr(v)[:24])
def test_a_sale_the_books_cannot_read_is_refused(db, field, value):
    args = {"sale_id": "sale-00000001", "item_id": ITEM, "maker_id": MAKER_A, "amount": 1000, "share": 800, "at": T0}
    args[field] = value
    with pytest.raises(books.Refused) as caught:
        books.record_sale(db, args["sale_id"], args["item_id"], args["maker_id"], args["amount"], args["share"],
                          args["at"])
    assert caught.value.code == "bad_field" and caught.value.status == 400
    assert books.earnings(db, MAKER_A, T0)["owed_cents"] == 0


# ===== A refund ==============================================================================


def test_a_sale_refunded_inside_30_days_is_never_paid_out(db):
    confirmed_details(db)
    sell(db)
    assert books.record_sale_refund(db, "refund-00000001", "sale-00000001", T0 + 29 * DAY) is True
    for later in (30, 31, 60, 365):
        assert books.run_payouts(db, T0 + later * DAY) == []
    mine = books.earnings(db, MAKER_A, T0 + 365 * DAY)
    assert mine["owed_cents"] == 0 and mine["paid_cents"] == 0
    assert books.payouts_of(db, MAKER_A) == []


def test_a_refund_on_the_last_second_of_the_period_still_stops_the_payout(db):
    confirmed_details(db)
    sell(db)
    books.record_sale_refund(db, "refund-00000001", "sale-00000001", T0 + books.REFUND_PERIOD - 1)
    assert books.run_payouts(db, T0 + books.REFUND_PERIOD) == []


def test_the_same_refund_twice_counts_once_and_a_second_refund_changes_nothing(db):
    confirmed_details(db)
    sell(db)
    sell(db, "sale-00000002")
    assert books.record_sale_refund(db, "refund-00000001", "sale-00000001", T0 + DAY) is True
    assert books.record_sale_refund(db, "refund-00000001", "sale-00000001", T0 + DAY) is False
    assert books.record_sale_refund(db, "refund-00000002", "sale-00000001", T0 + DAY) is False
    mine = books.earnings(db, MAKER_A, T0 + DAY)
    assert mine["owed_cents"] == 800 and mine["month_sales"] == 1 and mine["month_cents"] == 800


def test_a_refund_of_a_sale_the_books_never_saw_is_refused(db):
    with pytest.raises(books.Refused) as caught:
        books.record_sale_refund(db, "refund-00000001", "sale-unknown-01", T0)
    assert caught.value.code == "no_such_sale"
    # Refused, not remembered: when the sale arrives the refund can still be counted.
    sell(db, "sale-unknown-01")
    assert books.record_sale_refund(db, "refund-00000001", "sale-unknown-01", T0 + 1) is True


def test_a_refund_may_not_reuse_a_sales_id(db):
    sell(db)
    sell(db, "sale-00000002")
    with pytest.raises(books.Refused) as caught:
        books.record_sale_refund(db, "sale-00000002", "sale-00000001", T0 + 1)
    assert caught.value.code == "bad_event"
    assert books.earnings(db, MAKER_A, T0 + 1)["owed_cents"] == 1600


def test_a_refund_after_the_payout_is_taken_from_the_next_payout(db):
    confirmed_details(db)
    sell(db)
    first = books.run_payouts(db, T0 + 30 * DAY)
    assert [p["cents"] for p in first] == [800]
    # A chargeback weeks later: the maker was paid, so it is owed back from what comes next.
    assert books.record_sale_refund(db, "chargeback-0001", "sale-00000001", T0 + 50 * DAY) is True
    mine = books.earnings(db, MAKER_A, T0 + 50 * DAY)
    assert mine["debt_cents"] == 800 and mine["owed_cents"] == -800
    sell(db, "sale-00000002", share=500, at=T0 + 51 * DAY)
    assert books.run_payouts(db, T0 + 81 * DAY) == []  # 500 owed, 800 owed back: nothing to pay
    sell(db, "sale-00000003", share=700, at=T0 + 52 * DAY)
    second = books.run_payouts(db, T0 + 82 * DAY)
    assert [p["cents"] for p in second] == [400]  # 500 + 700 - 800
    assert books.earnings(db, MAKER_A, T0 + 82 * DAY)["debt_cents"] == 0


# ===== A payout ==============================================================================


def test_a_payout_is_made_only_after_the_refund_period(db):
    confirmed_details(db)
    sell(db)
    assert books.run_payouts(db, T0 + 29 * DAY) == []
    assert books.run_payouts(db, T0 + books.REFUND_PERIOD - 1) == []
    made = books.run_payouts(db, T0 + books.REFUND_PERIOD)
    assert len(made) == 1
    assert made[0]["maker_id"] == MAKER_A and made[0]["cents"] == 800 and made[0]["account_ref"] == REF_A
    assert made[0]["sales"] == ["sale-00000001"]
    mine = books.earnings(db, MAKER_A, T0 + books.REFUND_PERIOD)
    assert mine["paid_cents"] == 800 and mine["owed_cents"] == 0
    assert books.payouts_of(db, MAKER_A) == made


def test_a_sale_is_paid_out_once(db):
    confirmed_details(db)
    sell(db)
    assert len(books.run_payouts(db, T0 + 30 * DAY)) == 1
    assert books.run_payouts(db, T0 + 30 * DAY) == []
    assert books.run_payouts(db, T0 + 90 * DAY) == []
    assert books.earnings(db, MAKER_A, T0 + 90 * DAY)["paid_cents"] == 800


def test_only_sales_past_their_period_are_in_a_payout(db):
    confirmed_details(db)
    sell(db, "sale-00000001", share=800, at=T0)
    sell(db, "sale-00000002", share=300, at=T0 + 10 * DAY)
    made = books.run_payouts(db, T0 + 35 * DAY)
    assert [(p["cents"], p["sales"]) for p in made] == [(800, ["sale-00000001"])]
    mine = books.earnings(db, MAKER_A, T0 + 35 * DAY)
    assert mine["held_cents"] == 300 and mine["next_ready_at"] == T0 + 40 * DAY


def test_no_payout_without_confirmed_payout_details_and_the_money_stays_owed(db):
    sell(db)
    assert books.run_payouts(db, T0 + 40 * DAY) == []
    mine = books.earnings(db, MAKER_A, T0 + 40 * DAY)
    assert mine["ready_cents"] == 800 and mine["details_set"] is False
    confirmed_details(db, at=T0 + 41 * DAY)
    assert [p["cents"] for p in books.run_payouts(db, T0 + 41 * DAY + 120)] == [800]


def test_each_maker_is_paid_only_their_own_sales_to_their_own_details(db):
    confirmed_details(db, MAKER_A, REF_A)
    confirmed_details(db, MAKER_B, "acct_maker_b_0002")
    sell(db, "sale-00000001", maker=MAKER_A, share=800)
    sell(db, "sale-00000002", maker=MAKER_B, share=250)
    made = {p["maker_id"]: p for p in books.run_payouts(db, T0 + 30 * DAY)}
    assert made[MAKER_A]["cents"] == 800 and made[MAKER_A]["account_ref"] == REF_A
    assert made[MAKER_B]["cents"] == 250 and made[MAKER_B]["account_ref"] == "acct_maker_b_0002"
    assert books.payouts_of(db, MAKER_B) == [made[MAKER_B]]


def test_a_payout_run_at_a_time_it_cannot_read_pays_nothing(db):
    confirmed_details(db)
    sell(db)
    for bad in ("later", 1.5, None, True):
        with pytest.raises(books.Refused):
            books.run_payouts(db, bad)
    assert books.earnings(db, MAKER_A, T0 + 30 * DAY)["paid_cents"] == 0


# ===== Payout details, changed only with a code ==============================================


def test_a_change_of_payout_details_asks_for_a_code(db):
    request_id, code = books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    assert re.fullmatch(r"\d{8}", code)
    assert books.payout_details(db, MAKER_A) is None  # asked, not changed
    books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + 60)
    assert books.payout_details(db, MAKER_A) == REF_A


def test_a_change_of_existing_details_without_the_code_pays_the_old_details(db):
    confirmed_details(db)
    sell(db)
    books.ask_payout_details(db, MAKER_A, REF_B, PEPPER, T0 + DAY)  # someone with the account, not the email
    made = books.run_payouts(db, T0 + 30 * DAY)
    assert [p["account_ref"] for p in made] == [REF_A]
    assert books.payout_details(db, MAKER_A) == REF_A


def test_a_wrong_code_changes_nothing_and_the_sixth_try_fails_even_with_the_right_code(db):
    request_id, code = books.ask_payout_details(db, MAKER_A, REF_B, PEPPER, T0)
    wrong = f"{(int(code) + 1) % 10**8:08d}"
    for _ in range(books.DETAILS_CODE_TRIES):
        with pytest.raises(books.Refused) as caught:
            books.confirm_payout_details(db, MAKER_A, request_id, wrong, PEPPER, T0 + 1)
        assert caught.value.code == "wrong_code"
        assert caught.value.keep is True  # the try is counted even though the step is refused
    with pytest.raises(books.Refused) as caught:
        books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + 2)
    assert caught.value.code == "code_locked"
    assert books.payout_details(db, MAKER_A) is None


def test_a_code_ends_after_ten_minutes(db):
    request_id, code = books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    with pytest.raises(books.Refused) as caught:
        books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + books.DETAILS_CODE_LIFETIME)
    assert caught.value.code == "code_expired"
    assert books.payout_details(db, MAKER_A) is None


def test_a_code_works_once(db):
    request_id, code = books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + 1)
    with pytest.raises(books.Refused) as caught:
        books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + 2)
    assert caught.value.code == "no_such_request"


def test_one_makers_code_never_changes_another_makers_details(db):
    request_id, code = books.ask_payout_details(db, MAKER_B, REF_B, PEPPER, T0)
    with pytest.raises(books.Refused) as caught:
        books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + 1)
    assert caught.value.code == "no_such_request"
    assert books.payout_details(db, MAKER_A) is None and books.payout_details(db, MAKER_B) is None


def test_a_new_ask_ends_the_code_before_it(db):
    first_id, first_code = books.ask_payout_details(db, MAKER_A, REF_B, PEPPER, T0)
    books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0 + 1)
    with pytest.raises(books.Refused):
        books.confirm_payout_details(db, MAKER_A, first_id, first_code, PEPPER, T0 + 2)
    assert books.payout_details(db, MAKER_A) is None


def test_the_fourth_code_for_a_maker_in_an_hour_is_refused(db):
    for n in range(books.DETAILS_CODES_PER_HOUR):
        books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0 + n)
    with pytest.raises(books.Refused) as caught:
        books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0 + 10)
    assert caught.value.code == "too_many_codes" and caught.value.status == 429
    books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0 + 3600)  # an hour on, one more


def test_the_code_is_kept_only_as_a_keyed_hash(db):
    request_id, code = books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    stored = "\n".join(str(v) for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
                       for row in db.execute(f'SELECT * FROM "{t}"') for v in row)
    assert code not in stored
    with pytest.raises(books.Refused):  # another key cannot confirm it: the hash is keyed
        books.confirm_payout_details(db, MAKER_A, request_id, code, b"q" * 32, T0 + 1)


@pytest.mark.parametrize("ref", ["short", "acct_maker_a_0001\n", "acct/../../x0001", "", None, 12345678, "a" * 65],
                         ids=lambda v: repr(v)[:24])
def test_payout_details_the_books_cannot_read_are_refused(db, ref):
    with pytest.raises(books.Refused) as caught:
        books.ask_payout_details(db, MAKER_A, ref, PEPPER, T0)
    assert caught.value.code == "bad_field"


@pytest.mark.parametrize("code", ["1234567", "123456789", "1234567a", "12345678\n", 12345678, None],
                         ids=lambda v: repr(v)[:24])
def test_a_code_of_another_shape_is_refused(db, code):
    request_id, _code = books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    with pytest.raises(books.Refused) as caught:
        books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + 1)
    assert caught.value.code == "bad_field"
    assert books.payout_details(db, MAKER_A) is None


def test_a_short_or_missing_key_is_refused_before_anything_is_stored(db):
    for bad in (b"", b"short", None, "p" * 32):
        with pytest.raises(books.Refused):
            books.ask_payout_details(db, MAKER_A, REF_A, bad, T0)
    assert db.execute("SELECT COUNT(*) FROM payout_detail_requests").fetchone()[0] == 0


def test_a_code_and_its_asks_are_kept_no_longer_than_their_limits_need(db):
    books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    books.prune_payout_codes(db, T0 + books.DETAILS_CODE_LIFETIME - 1)
    assert db.execute("SELECT COUNT(*) FROM payout_detail_requests").fetchone()[0] == 1
    books.prune_payout_codes(db, T0 + books.DETAILS_CODE_LIFETIME)
    # The code's hash and the details it would set are gone when the code ends; the bare request stays
    # an hour, so the code is told as ended, not as unknown.
    assert db.execute("SELECT code_mac, account_ref FROM payout_detail_requests").fetchall() == [("", "")]
    assert db.execute("SELECT COUNT(*) FROM payout_detail_asks").fetchone()[0] == 1
    books.prune_payout_codes(db, T0 + 3600)
    assert db.execute("SELECT COUNT(*) FROM payout_detail_requests").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM payout_detail_asks").fetchone()[0] == 0


def test_a_code_whose_hash_was_pruned_is_told_as_ended(db):
    request_id, code = books.ask_payout_details(db, MAKER_A, REF_A, PEPPER, T0)
    books.prune_payout_codes(db, T0 + books.DETAILS_CODE_LIFETIME)
    with pytest.raises(books.Refused) as caught:
        books.confirm_payout_details(db, MAKER_A, request_id, code, PEPPER, T0 + books.DETAILS_CODE_LIFETIME)
    assert caught.value.code == "code_expired"
    assert books.payout_details(db, MAKER_A) is None


def test_a_maker_with_a_new_sale_after_a_payout_is_not_paid_the_old_sale_again(db):
    confirmed_details(db)
    sell(db, "sale-00000001", share=800, at=T0)
    assert [p["sales"] for p in books.run_payouts(db, T0 + 30 * DAY)] == [["sale-00000001"]]
    sell(db, "sale-00000002", share=300, at=T0 + 31 * DAY)
    made = books.run_payouts(db, T0 + 61 * DAY)
    assert [(p["cents"], p["sales"]) for p in made] == [(300, ["sale-00000002"])]
    assert books.earnings(db, MAKER_A, T0 + 61 * DAY)["paid_cents"] == 1100


def test_forgetting_a_maker_deletes_where_it_is_paid_and_pays_it_nothing_after(db):
    confirmed_details(db)
    books.ask_payout_details(db, MAKER_A, REF_B, PEPPER, T0 + 120)  # a code waiting too
    confirmed_details(db, MAKER_B, "acct_maker_b_0002")
    sell(db, "sale-00000001", maker=MAKER_A)
    sell(db, "sale-00000002", maker=MAKER_B, share=250)
    books.forget_maker(db, MAKER_A)
    for table in ("payout_details", "payout_detail_requests", "payout_detail_asks"):
        assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE maker_id = ?", (MAKER_A,)).fetchone()[0] == 0
    made = books.run_payouts(db, T0 + 30 * DAY)
    assert [p["maker_id"] for p in made] == [MAKER_B]  # the other maker is still paid
    # The deleted maker's sale stays in the books, unpaid: what becomes of it is the Owner's to decide.
    assert books.earnings(db, MAKER_A, T0 + 30 * DAY)["ready_cents"] == 800



# ===== The served calls, against any address =================================================

SHARE = {"percent": 80}
REF = "acct_served_maker_01"


SOLD = {"kind": "maker_site", "url": "https://maker.example.com/timer"}


def _maker(service, email="maker@example.com", price=None):
    """A signed-in maker with one item the store let in, sold: (account token, item id, maker id)."""
    token = service.sign_in(email)
    submitted = service.call("POST", "/v1/store/submit", {
        "kind": "plugin", "name": "Timer", "line": "A timer for a Session.", "reaches": ["Keeps notes in its own box"],
        "price": price or SOLD, "package": "cGFja2FnZQ==", "maker_name": "A maker"}, token=token)
    assert submitted.status == 200, submitted
    item = submitted.json["id"]
    assert service.call("POST", f"/v1/queue/{item}/admit", token=service.harness.reviewer_token()).status == 200
    maker_id = service.call("GET", f"/v1/store/items/{item}").json["maker_id"]
    return token, item, maker_id


def _event(service, event: dict, *, signed: bool = True):
    if not signed:
        return request(service.url, "POST", "/v2/payments/callback", event, version=None)
    raw, headers = service.harness.signed_callback(event)
    return request(service.url, "POST", "/v2/payments/callback", raw=raw, headers=headers, version=None)


def _sale(service, event_id, item, amount=1000):
    return _event(service, {"id": event_id, "type": "sale", "item_id": item, "amount_cents": amount})


def _refund(service, event_id, sale_id, kind="sale_refunded"):
    return _event(service, {"id": event_id, "type": kind, "refunds": sale_id})


def _ask(service, token, ref=REF):
    return service.call("POST", "/v2/maker/payout-details", {"account_ref": ref}, token=token)


def _confirm(service, token, request_id, code):
    return service.call("POST", "/v2/maker/payout-details/confirm", {"request_id": request_id, "code": code},
                        token=token)


def _details(service, token, email="maker@example.com", ref=REF):
    asked = _ask(service, token, ref)
    assert asked.status == 200, asked
    confirmed = _confirm(service, token, asked.json["request_id"], service.code_for(email))
    assert confirmed.status == 200, confirmed


def _earnings(service, token) -> dict:
    answer = service.call("GET", "/v2/maker/earnings", token=token)
    assert answer.status == 200, answer
    return answer.json


def test_every_v2_call_of_the_written_contract_is_answered_and_names_the_version(service):
    calls = re.findall(r"^\| `(GET|POST|PUT|DELETE) (/v2/[^`]+)` \|", CONTRACT_V2.read_text(encoding="utf-8"),
                       re.MULTILINE)
    assert len(calls) == 5
    for method, path in calls:
        answer = service.call(method, path, {} if method == "POST" else None)
        assert answer.error not in ("no_such_call", "bad_method"), (method, path, answer)
        assert answer.status in (400, 401), (method, path, answer)
        if path != "/v2/payments/callback":
            assert service.call(method, path, version=None).error == "version_missing"


def test_a_field_v2_does_not_list_is_refused(service):
    token, _item, _maker_id = _maker(service)
    answer = service.call("POST", "/v2/maker/payout-details", {"account_ref": REF, "maker_id": "someone-else"},
                          token=token)
    assert answer.status == 400 and answer.error == "unknown_field"
    assert answer.json["error"]["fields"] == ["maker_id"]


def test_served_a_sale_refunded_inside_30_days_is_never_paid_out(service):
    service.harness.set_input("maker-share", SHARE)
    token, item, _maker_id = _maker(service)
    _details(service, token)
    assert _sale(service, "sale-served-001", item).json == {"counted": True}
    service.harness.advance(29 * DAY)
    assert _refund(service, "refund-served-01", "sale-served-001").json == {"counted": True}
    service.harness.advance(2 * DAY)
    assert service.harness.run_payouts() == []
    mine = _earnings(service, token)
    assert mine["paid_cents"] == 0 and mine["owed_cents"] == 0
    assert service.call("GET", "/v2/maker/payouts", token=token).json == {"payouts": []}


def test_served_a_payout_is_made_only_after_the_refund_period(service):
    service.harness.set_input("maker-share", SHARE)
    token, item, maker_id = _maker(service)
    _details(service, token)
    assert _sale(service, "sale-served-001", item, amount=1000).status == 200
    assert _earnings(service, token)["held_cents"] == 800
    service.harness.advance(29 * DAY)
    assert service.harness.run_payouts() == []
    service.harness.advance(DAY)
    made = service.harness.run_payouts()
    assert [(p["maker_id"], p["cents"], p["sales"]) for p in made] == [(maker_id, 800, ["sale-served-001"])]
    assert service.harness.run_payouts() == []  # each sale once
    listed = service.call("GET", "/v2/maker/payouts", token=token).json["payouts"]
    assert listed == [{"id": made[0]["id"], "cents": 800, "at": made[0]["at"], "sales": ["sale-served-001"]}]
    assert _earnings(service, token)["paid_cents"] == 800


def test_served_a_change_of_payout_details_asks_for_a_code_sent_to_the_maker(service):
    token, _item, _maker_id = _maker(service, "maker@example.com")
    asked = _ask(service, token)
    assert asked.status == 200 and set(asked.json) == {"request_id", "expires_in"}
    assert asked.json["expires_in"] == 600
    mail = service.harness.outbox()[-1]
    assert mail["to"] == "maker@example.com"
    code = service.code_for("maker@example.com")
    assert code not in asked.raw.decode()  # the code is only ever in the email
    assert _earnings(service, token)["details_set"] is False  # asked, not changed
    wrong = f"{(int(code) + 1) % 10**8:08d}"
    for _ in range(5):
        assert _confirm(service, token, asked.json["request_id"], wrong).error == "wrong_code"
    # The wrong tries were kept although each was refused: the sixth fails even with the right code.
    assert _confirm(service, token, asked.json["request_id"], code).error == "code_locked"
    assert _earnings(service, token)["details_set"] is False
    service.harness.advance(3600)
    _details(service, token)
    assert _earnings(service, token)["details_set"] is True
    assert service.harness.outbox()[-1]["subject"] == "Where Joyfillia pays you was changed"


def test_a_maker_sees_and_changes_only_its_own(service):
    service.harness.set_input("maker-share", SHARE)
    token_a, item_a, _ = _maker(service, "maker-a@example.com")
    token_b, _item_b, _ = _maker(service, "maker-b@example.com")
    _details(service, token_a, "maker-a@example.com", "acct_maker_a_000001")
    _details(service, token_b, "maker-b@example.com", "acct_maker_b_000002")
    _sale(service, "sale-served-001", item_a)
    assert _earnings(service, token_a)["owed_cents"] == 800
    assert _earnings(service, token_b)["owed_cents"] == 0
    service.harness.advance(30 * DAY)
    service.harness.run_payouts()
    assert len(service.call("GET", "/v2/maker/payouts", token=token_a).json["payouts"]) == 1
    assert service.call("GET", "/v2/maker/payouts", token=token_b).json == {"payouts": []}
    # B, holding A's request and the code from A's email, still cannot change A's details.
    asked = _ask(service, token_a, "acct_thief_00000009")
    stolen = _confirm(service, token_b, asked.json["request_id"], service.code_for("maker-a@example.com"))
    assert stolen.status == 404 and stolen.error == "no_such_request"
    # Not signed in, signed in without a maker page, or with the store's reviewer token: nothing.
    plain = service.sign_in("not-a-maker@example.com")
    reviewer = service.harness.reviewer_token()
    for method, path, body in (("GET", "/v2/maker/earnings", None), ("GET", "/v2/maker/payouts", None),
                               ("POST", "/v2/maker/payout-details", {"account_ref": REF})):
        assert service.call(method, path, body).error == "signed_out"
        assert service.call(method, path, body, token=reviewer).error == "signed_out"
        assert service.call(method, path, body, token=plain).error == "not_a_maker"


def test_no_answer_ever_carries_the_payout_details(service):
    service.harness.set_input("maker-share", SHARE)
    token, item, maker_id = _maker(service)
    answers = []
    asked = _ask(service, token)
    answers.append(asked)
    answers.append(_confirm(service, token, asked.json["request_id"], service.code_for("maker@example.com")))
    _sale(service, "sale-served-001", item)
    service.harness.advance(30 * DAY)
    assert [p["account_ref"] for p in service.harness.run_payouts()] == [REF]  # paid there
    answers += [service.call("GET", "/v2/maker/earnings", token=token),
                service.call("GET", "/v2/maker/payouts", token=token),
                service.call("GET", "/v1/account", token=token),
                service.call("GET", f"/v1/store/makers/{maker_id}"),
                service.call("GET", f"/v1/store/items/{item}")]
    for answer in answers:
        assert answer.status == 200, answer
        assert REF not in answer.raw.decode()
    assert all(REF not in mail["body"] for mail in service.harness.outbox())


def test_a_sale_callback_it_cannot_read_is_refused_and_counted_once(service):
    token, item, _maker_id = _maker(service)
    sale = {"id": "sale-served-001", "type": "sale", "item_id": item, "amount_cents": 1000}
    assert _event(service, sale, signed=False).error == "bad_signature"
    assert _event(service, sale).error == "no_terms"  # no terms for makers: no sale is counted
    service.harness.set_input("maker-share", SHARE)
    assert _event(service, {**sale, "maker_cents": 1000}).error == "bad_event"
    assert _event(service, {**sale, "type": "paid"}).error == "bad_event"
    assert _event(service, {**sale, "item_id": "no-such-item-1"}).error == "no_such_item"
    queued = service.call("POST", "/v1/store/submit", {
        "kind": "plugin", "name": "Later", "line": "Not checked yet.", "reaches": [], "price": {"kind": "free"},
        "package": "cGFja2FnZQ=="}, token=token).json["id"]
    assert _event(service, {**sale, "item_id": queued}).error == "no_such_item"  # not let in: not sold
    assert _event(service, {**sale, "amount_cents": True}).error == "bad_field"
    assert _event(service, {**sale, "amount_cents": "1000"}).error == "bad_field"
    assert _event(service, sale).json == {"counted": True}
    assert _event(service, sale).json == {"counted": False}
    assert _refund(service, "refund-served-01", "sale-never-seen-1").error == "no_such_sale"
    assert _earnings(service, token)["owed_cents"] == 800


PAYOUT_PROBES = [
    ("POST", "/v2/payouts"), ("POST", "/v2/payouts/run"), ("GET", "/v2/payouts/run"), ("POST", "/v2/maker/payouts"),
    ("POST", "/v2/maker/payouts/run"), ("POST", "/v2/admin/payouts"), ("POST", "/v1/payouts"),
    ("POST", "/v1/payouts/run"), ("POST", "/payouts"), ("GET", "/payouts/run"),
]


def test_no_served_path_makes_a_payout(service):
    service.harness.set_input("maker-share", SHARE)
    token, item, _maker_id = _maker(service)
    _details(service, token)
    _sale(service, "sale-served-001", item)
    service.harness.advance(31 * DAY)
    reviewer = service.harness.reviewer_token()
    for method, path in PAYOUT_PROBES:
        for who in (token, reviewer, None):
            answer = service.call(method, path, {} if method == "POST" else None, token=who)
            assert answer.status in (404, 405), (method, path, answer)
    payout_event = {"id": "payout-event-001", "type": "payout", "refunds": "sale-served-001"}
    assert _event(service, payout_event).error == "bad_event"
    mine = _earnings(service, token)
    assert mine["ready_cents"] == 800 and mine["paid_cents"] == 0  # ready, and still not paid
    assert [p["cents"] for p in service.harness.run_payouts()] == [800]  # only the test's own step pays


def test_the_stand_in_never_calls_the_payout_step_and_serves_only_the_written_v2_calls():
    """How it is made sure the payout step is the harness's alone: the stand-in's source never names it,
    and every `/v2/` route it serves is a call of v2.md, where no call that names payouts changes anything."""
    source = STANDIN.read_text(encoding="utf-8")
    assert not re.search(r"run_payouts|getattr\(\s*books", source)
    served = set(re.findall(r'\("(GET|POST|PUT|DELETE)", "(/v2/[^"]+)"', source))
    written = set(re.findall(r"^\| `(GET|POST|PUT|DELETE) (/v2/[^`]+)` \|", CONTRACT_V2.read_text(encoding="utf-8"),
                             re.MULTILINE))
    assert served == written
    assert all(method == "GET" for method, path in written if "payout" in path and "details" not in path)



# ===== Send-back 1 (review 175): the same rules over the wire, with the clock held ===========


def _delete_account(service, token, email):
    asked = service.call("POST", "/v1/account/code", {"email": email})
    done = service.call("POST", "/v1/account/delete",
                        {"request_id": asked.json["request_id"], "code": service.code_for(email)}, token=token)
    assert done.status == 200, done


def test_deleting_the_account_deletes_where_the_maker_is_paid_and_pays_it_nothing(service):
    service.harness.hold()
    service.harness.set_input("maker-share", SHARE)
    token, item, maker_id = _maker(service, "leaving-maker@example.com")
    _details(service, token, "leaving-maker@example.com", REF)
    _ask(service, token, "acct_waiting_000007")  # a change waiting for its code too
    other, other_item, _ = _maker(service, "staying-maker@example.com")
    _details(service, other, "staying-maker@example.com", "acct_staying_000002")
    assert _sale(service, "sale-served-001", item).json == {"counted": True}
    assert _sale(service, "sale-served-002", other_item).json == {"counted": True}
    _delete_account(service, token, "leaving-maker@example.com")
    stored = service.harness.stored_text()
    assert REF not in stored and "acct_waiting_000007" not in stored
    service.harness.advance(30 * DAY)
    made = service.harness.run_payouts()
    assert [p["account_ref"] for p in made] == ["acct_staying_000002"]  # nothing to the deleted maker
    assert maker_id not in [p["maker_id"] for p in made]


def test_served_a_code_ends_after_ten_minutes(service):
    service.harness.hold()
    token, _item, _ = _maker(service)
    asked = _ask(service, token)
    code = service.code_for("maker@example.com")
    service.harness.advance(599)
    late = _ask(service, token)  # a new ask ends the first code, so the first is tried on its own below
    service.harness.advance(600)
    expired = _confirm(service, token, late.json["request_id"], service.code_for("maker@example.com"))
    assert expired.status == 410 and expired.error == "code_expired"
    assert _confirm(service, token, asked.json["request_id"], code).status in (404, 410)
    assert _earnings(service, token)["details_set"] is False
    # One second short of ten minutes, the code still works.
    service.harness.advance(3600)
    fresh = _ask(service, token)
    service.harness.advance(599)
    assert _confirm(service, token, fresh.json["request_id"], service.code_for("maker@example.com")).status == 200


def test_served_a_code_works_once(service):
    service.harness.hold()
    token, _item, _ = _maker(service)
    asked = _ask(service, token)
    code = service.code_for("maker@example.com")
    assert _confirm(service, token, asked.json["request_id"], code).status == 200
    again = _confirm(service, token, asked.json["request_id"], code)
    assert again.status == 404 and again.error == "no_such_request"


def test_served_the_fourth_code_for_a_maker_in_an_hour_is_refused(service):
    service.harness.hold()
    token, _item, _ = _maker(service)
    for _ in range(3):
        assert _ask(service, token).status == 200
        service.harness.advance(60)
    fourth = _ask(service, token)
    assert fourth.status == 429 and fourth.error == "too_many_codes"
    service.harness.advance(3600 - 180)  # an hour after the first ask, one more
    assert _ask(service, token).status == 200


def test_served_a_refund_after_the_payout_is_taken_from_the_next_payout(service):
    service.harness.hold()
    service.harness.set_input("maker-share", SHARE)
    token, item, _ = _maker(service)
    _details(service, token)
    _sale(service, "sale-served-001", item, amount=1000)
    service.harness.advance(30 * DAY)
    assert [p["cents"] for p in service.harness.run_payouts()] == [800]
    service.harness.advance(20 * DAY)
    assert _refund(service, "chargeback-srv-01", "sale-served-001", "sale_chargeback").json == {"counted": True}
    assert _refund(service, "chargeback-srv-01", "sale-served-001", "sale_chargeback").json == {"counted": False}
    assert _refund(service, "refund-served-02", "sale-served-001").json == {"counted": False}
    mine = _earnings(service, token)
    assert mine["debt_cents"] == 800 and mine["owed_cents"] == -800
    _sale(service, "sale-served-002", item, amount=2000)
    service.harness.advance(30 * DAY)
    assert [p["cents"] for p in service.harness.run_payouts()] == [800]  # 1600 less the 800 owed back
    assert _earnings(service, token)["debt_cents"] == 0


def test_served_a_maker_with_a_new_sale_after_a_payout_is_not_paid_the_old_sale_again(service):
    service.harness.hold()
    service.harness.set_input("maker-share", SHARE)
    token, item, _ = _maker(service)
    _details(service, token)
    _sale(service, "sale-served-001", item, amount=1000)
    service.harness.advance(30 * DAY)
    assert [p["sales"] for p in service.harness.run_payouts()] == [["sale-served-001"]]
    _sale(service, "sale-served-002", item, amount=500)
    service.harness.advance(30 * DAY)
    assert [(p["cents"], p["sales"]) for p in service.harness.run_payouts()] == [(400, ["sale-served-002"])]


def test_a_sale_of_a_free_item_is_refused(service):
    service.harness.set_input("maker-share", SHARE)
    token, item, _ = _maker(service, price={"kind": "free"})
    answer = _sale(service, "sale-served-001", item)
    assert answer.status == 409 and answer.error == "not_for_sale"
    assert _earnings(service, token)["owed_cents"] == 0


def test_the_emailed_code_says_what_it_changes_and_names_no_payout_detail(service):
    token, _item, _ = _maker(service)
    _ask(service, token)
    mail = service.harness.outbox()[-1]
    assert "where Joyfillia pays you" in mail["subject"] and "payout details" in mail["body"]
    assert REF not in mail["body"] and REF[-4:] not in mail["body"]


def _at_once(count: int, call) -> list:
    """`count` calls let go together; the result does not depend on how fast this computer is."""
    start = threading.Barrier(count)
    answers: list = [None] * count

    def run(n: int) -> None:
        start.wait(timeout=60)
        answers[n] = call()

    threads = [threading.Thread(target=run, args=(n,)) for n in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=120)
    assert all(answer is not None for answer in answers)
    return answers


def test_the_same_sale_sent_eight_times_at_once_is_counted_once(service):
    service.harness.hold()
    service.harness.set_input("maker-share", SHARE)
    token, item, _ = _maker(service)
    answers = _at_once(8, lambda: _sale(service, "sale-served-001", item))
    assert all(a.status == 200 for a in answers), answers
    assert sorted(a.json["counted"] for a in answers) == [False] * 7 + [True]
    assert _earnings(service, token)["owed_cents"] == 800


def test_the_right_code_sent_eight_times_at_once_changes_the_details_once(service):
    service.harness.hold()
    token, _item, _ = _maker(service)
    asked = _ask(service, token)
    code = service.code_for("maker@example.com")
    answers = _at_once(8, lambda: _confirm(service, token, asked.json["request_id"], code))
    assert sorted(a.status for a in answers) == [200] + [404] * 7, answers
    assert all(a.error in (None, "no_such_request") for a in answers)
    changed = [m for m in service.harness.outbox() if m["subject"] == "Where Joyfillia pays you was changed"]
    assert len(changed) == 1
