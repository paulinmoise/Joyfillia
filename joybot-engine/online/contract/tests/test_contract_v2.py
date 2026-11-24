"""Version 2 of the contract (`../v2.md`): sales, refunds, what each maker is owed, and payouts.

Stage 8's plan, phase 7. The stand-in keeps these rules in its books (`../../standin/books.py`), on its own
database; until the `/v2/` calls are answered over the wire, these tests call the books directly, each on
an empty database of its own. The check of the phase is here: a sale refunded inside 30 days is never paid
out; a payout is made only after the refund period; a change of payout details asks for a code. Version 1's
tests (`test_contract.py`) are not touched by any of this.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sqlite3
from pathlib import Path

import pytest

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
    assert db.execute("SELECT COUNT(*) FROM payout_detail_requests").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM payout_detail_asks").fetchone()[0] == 1
    books.prune_payout_codes(db, T0 + 3600)
    assert db.execute("SELECT COUNT(*) FROM payout_detail_asks").fetchone()[0] == 0
