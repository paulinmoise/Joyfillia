"""The stand-in's books: credits and payment events, on its own database.

What the contract says about money, and nothing else: each payment event is counted once by its id;
the amount is read from the event; a turn reserves its largest cost before the model is called and
settles after; the credits charged are kept by request id; one starter credit per account and per
computer id; a daily cap per account. Credits are held only here, never on the computer.

Every function takes the open database and the time, so the server owns the lock and the clock.

Version 2 of the contract (`../contract/v2.md`, stage 8's plan, phase 7) adds a maker's money, at the
foot of this file: sales, refunds, what each maker is owed, payouts, and payout details changed only
with a code. Version 1's functions above it are unchanged.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import re
import secrets
import sqlite3
from datetime import UTC, datetime

DAY = 86_400
MONTH = 31 * DAY
STARTER_CREDITS = 50
STARTER_DAYS = 30
DAILY_CAP_CREDITS = 500  # $5 at $0.01 a credit (design, the credits threat row)

# What the payment company may sell. Credits are read from the amount paid: 100 for each dollar.
PRO_PRODUCTS = {"pro_monthly": "monthly", "pro_yearly": "yearly", "pro_lifetime": "lifetime"}
CREDIT_PRODUCTS = {
    "credits_monthly_20": "monthly",
    "credits_monthly_50": "monthly",
    "credits_monthly_100": "monthly",
    "credits_pack_10": "pack",
    "credits_pack_25": "pack",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS payment_events (
    event_id TEXT PRIMARY KEY, type TEXT NOT NULL, product TEXT NOT NULL,
    account_id INTEGER, amount_cents INTEGER NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS credit_buckets (
    id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL, kind TEXT NOT NULL,
    credits_left INTEGER NOT NULL, expires_at INTEGER, quick_only INTEGER NOT NULL DEFAULT 0,
    source_event TEXT, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS reservations (
    request_id TEXT PRIMARY KEY, account_id INTEGER NOT NULL, credits INTEGER NOT NULL,
    parts TEXT NOT NULL, at INTEGER NOT NULL, settled INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS charges (
    request_id TEXT PRIMARY KEY, account_id INTEGER NOT NULL, model TEXT NOT NULL,
    credits INTEGER NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS starter_claims (
    account_id INTEGER NOT NULL, computer_hash TEXT NOT NULL, at INTEGER NOT NULL);
"""


class Refused(Exception):
    """A step the books will not take, with the contract's error code."""

    def __init__(self, code: str, message: str, status: int = 402, *, keep: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        # True when the bookkeeping done before the refusal must still be committed (a wrong try counted).
        self.keep = keep


def setup(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)
    db.executescript(SCHEMA_V2)


def computer_hash(computer_id: str) -> str:
    return hashlib.sha256(("computer:" + computer_id).encode()).hexdigest()


# ---- payments ------------------------------------------------------------------------------


def seen_event(db: sqlite3.Connection, event_id: str) -> bool:
    return db.execute("SELECT 1 FROM payment_events WHERE event_id = ?", (event_id,)).fetchone() is not None


def record_event(db, event_id: str, kind: str, product: str, account_id, amount_cents: int, now: int) -> None:
    db.execute(
        "INSERT INTO payment_events (event_id, type, product, account_id, amount_cents, at) VALUES (?,?,?,?,?,?)",
        (event_id, kind, product, account_id, amount_cents, now),
    )


def grant_paid_credits(db, account_id: int, product: str, amount_cents: int, event_id: str,
                       period_end: int | None, now: int) -> int:
    """A paid event for credits: 100 credits for each dollar of the amount the event carries."""
    kind = CREDIT_PRODUCTS[product]
    credits = int(amount_cents)
    expires = None
    if kind == "monthly":
        expires = period_end if period_end and period_end > now else now + MONTH
    db.execute(
        "INSERT INTO credit_buckets (account_id, kind, credits_left, expires_at, quick_only, source_event, created_at)"
        " VALUES (?,?,?,?,0,?,?)",
        (account_id, kind, credits, expires, event_id, now),
    )
    return credits


def take_back(db, source_event: str) -> None:
    """A refund or chargeback: what is left of what that payment bought is taken back."""
    db.execute("UPDATE credit_buckets SET credits_left = 0 WHERE source_event = ?", (source_event,))


# ---- the starter credit --------------------------------------------------------------------


def claim_starter(db, account_id: int, computer_id: str, now: int) -> int:
    """Once per account and once per computer id, on the quick model only, for 30 days."""
    ch = computer_hash(computer_id)
    if db.execute("SELECT 1 FROM starter_claims WHERE account_id = ?", (account_id,)).fetchone():
        raise Refused("starter_used", "This account already had its starter credit.", 409)
    if db.execute("SELECT 1 FROM starter_claims WHERE computer_hash = ?", (ch,)).fetchone():
        raise Refused("starter_used", "This computer already had a starter credit.", 409)
    db.execute("INSERT INTO starter_claims (account_id, computer_hash, at) VALUES (?,?,?)", (account_id, ch, now))
    db.execute(
        "INSERT INTO credit_buckets (account_id, kind, credits_left, expires_at, quick_only, source_event, created_at)"
        " VALUES (?, 'starter', ?, ?, 1, NULL, ?)",
        (account_id, STARTER_CREDITS, now + STARTER_DAYS * DAY, now),
    )
    return STARTER_CREDITS


# ---- the balance ---------------------------------------------------------------------------

_ORDER = {"starter": 0, "monthly": 1, "pack": 2}  # monthly before packs: packs never run out


def _buckets(db, account_id: int, now: int, quick: bool):
    rows = db.execute(
        "SELECT id, kind, credits_left, expires_at, quick_only FROM credit_buckets"
        " WHERE account_id = ? AND credits_left > 0 AND (expires_at IS NULL OR expires_at > ?)",
        (account_id, now),
    ).fetchall()
    usable = [r for r in rows if quick or not r[4]]
    return sorted(usable, key=lambda r: (_ORDER.get(r[1], 9), r[3] or 2**62, r[0]))


def balance(db, account_id: int, now: int) -> dict:
    rows = db.execute(
        "SELECT kind, credits_left, expires_at FROM credit_buckets"
        " WHERE account_id = ? AND credits_left > 0 AND (expires_at IS NULL OR expires_at > ?)",
        (account_id, now),
    ).fetchall()
    out = {"balance": 0, "monthly": 0, "monthly_ends_at": None, "packs": 0, "starter": 0, "starter_ends_at": None}
    for kind, left, expires in rows:
        out["balance"] += left
        if kind == "monthly":
            out["monthly"] += left
            out["monthly_ends_at"] = max(out["monthly_ends_at"] or 0, expires or 0) or None
        elif kind == "pack":
            out["packs"] += left
        elif kind == "starter":
            out["starter"] += left
            out["starter_ends_at"] = expires
    return out


def _spent_today(db, account_id: int, now: int) -> int:
    day_start = now - now % DAY
    charged = db.execute(
        "SELECT COALESCE(SUM(credits), 0) FROM charges WHERE account_id = ? AND at >= ?", (account_id, day_start)
    ).fetchone()[0]
    held = db.execute(
        "SELECT COALESCE(SUM(credits), 0) FROM reservations WHERE account_id = ? AND settled = 0", (account_id,)
    ).fetchone()[0]
    return int(charged) + int(held)


# ---- a turn --------------------------------------------------------------------------------


def largest_cost(model: dict, input_tokens: int, max_output_tokens: int) -> int:
    return math.ceil(
        (input_tokens * model["input_credits_per_1k"] + max_output_tokens * model["output_credits_per_1k"]) / 1000
    )


def cost(model: dict, input_tokens: int, output_tokens: int) -> int:
    return math.ceil(
        (input_tokens * model["input_credits_per_1k"] + output_tokens * model["output_credits_per_1k"]) / 1000
    )


def reserve(db, account_id: int, request_id: str, credits: int, quick: bool, now: int,
            daily_cap: int = DAILY_CAP_CREDITS) -> None:
    """Hold a turn's largest cost before the model is called, or refuse it."""
    if _spent_today(db, account_id, now) + credits > daily_cap:
        raise Refused("daily_cap", "This account reached its daily limit of credits.", 402)
    buckets = _buckets(db, account_id, now, quick)
    if sum(b[2] for b in buckets) < credits:
        raise Refused("balance_low", "Not enough credits for this turn.", 402)
    parts, need = [], credits
    for bucket_id, _kind, left, _exp, _q in buckets:
        if need <= 0:
            break
        take = min(left, need)
        db.execute("UPDATE credit_buckets SET credits_left = credits_left - ? WHERE id = ?", (take, bucket_id))
        parts.append([bucket_id, take])
        need -= take
    db.execute(
        "INSERT INTO reservations (request_id, account_id, credits, parts, at) VALUES (?,?,?,?,?)",
        (request_id, account_id, credits, json.dumps(parts), now),
    )


def settle(db, request_id: str, model_name: str, credits: int, now: int) -> int:
    """Charge what the turn cost (never more than was held), give back the rest, keep the charge."""
    row = db.execute(
        "SELECT account_id, credits, parts FROM reservations WHERE request_id = ? AND settled = 0", (request_id,)
    ).fetchone()
    if row is None:
        raise Refused("no_reservation", "No turn waits under this request id.", 409)
    account_id, held, parts = row[0], row[1], json.loads(row[2])
    charged = min(int(credits), held)
    back = held - charged
    for bucket_id, took in reversed(parts):
        if back <= 0:
            break
        give = min(took, back)
        db.execute("UPDATE credit_buckets SET credits_left = credits_left + ? WHERE id = ?", (give, bucket_id))
        back -= give
    db.execute("UPDATE reservations SET settled = 1 WHERE request_id = ?", (request_id,))
    db.execute(
        "INSERT INTO charges (request_id, account_id, model, credits, at) VALUES (?,?,?,?,?)",
        (request_id, account_id, model_name, charged, now),
    )
    return charged


def charges_for(db, account_id: int, request_ids: list[str]) -> list[dict]:
    """The credits charged for each of this account's request ids; another account's ids are not found."""
    out = []
    for rid in request_ids:
        row = db.execute(
            "SELECT model, credits, at FROM charges WHERE request_id = ? AND account_id = ?", (rid, account_id)
        ).fetchone()
        if row is None:
            out.append({"request_id": rid, "found": False})
        else:
            out.append({"request_id": rid, "found": True, "model": row[0], "credits": row[1], "at": row[2]})
    return out


def forget_account(db, account_id: int) -> None:
    for table in ("credit_buckets", "reservations", "charges"):
        db.execute(f"DELETE FROM {table} WHERE account_id = ?", (account_id,))
    # The computer's claim stays, without the account: a new account on it gets no second starter.
    db.execute("UPDATE starter_claims SET account_id = 0 WHERE account_id = ?", (account_id,))
    db.execute("UPDATE payment_events SET account_id = NULL WHERE account_id = ?", (account_id,))


# ==== version 2: sales, refunds, what each maker is owed, payouts (stage 8's plan, phase 7) =========
#
# What `../contract/v2.md` says about a maker's money, and nothing else. A sale is counted once by its
# event id and owes its maker the share the caller passes (the terms for makers decide it, not the
# books). It is held for the refund period; a refund inside it means it is never paid. A payout takes
# only sales past the period, once each, to payout details confirmed by a code sent to the maker, less
# what a refund after an earlier payout took back. The stand-in pays in tests only: a payout is a row.
#
# Fail closed: a value of a type or shape these functions do not expect is refused (`bad_field`), never
# coerced; an unknown sale, a stale or locked code, or another maker's request changes nothing.

REFUND_PERIOD = 30 * DAY
SALE_CENTS_MAX = 10_000_000  # $100,000: a bound on what one sale can be, so a sum stays a sane number
DETAILS_CODE_DIGITS = 8
DETAILS_CODE_LIFETIME = 10 * 60
DETAILS_CODE_TRIES = 5
DETAILS_CODES_PER_HOUR = 3
_HOUR = 3600
_PEPPER_MIN = 16
_TIME_MAX = 2**62

_ID_RE = re.compile(r"[A-Za-z0-9_-]{8,64}")  # sale, refund, item and maker ids: the contract's ids
_REF_RE = re.compile(r"[A-Za-z0-9_-]{8,64}")  # the payment company's reference for a maker, nothing else
_CODE_RE = re.compile(rf"[0-9]{{{DETAILS_CODE_DIGITS}}}")

SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS sales (
    sale_id TEXT PRIMARY KEY, item_id TEXT NOT NULL, maker_id TEXT NOT NULL,
    amount_cents INTEGER NOT NULL, maker_cents INTEGER NOT NULL, at INTEGER NOT NULL,
    refunded_at INTEGER, payout_id TEXT);
CREATE TABLE IF NOT EXISTS sale_refunds (
    refund_id TEXT PRIMARY KEY, sale_id TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS maker_debts (
    sale_id TEXT PRIMARY KEY, maker_id TEXT NOT NULL, cents INTEGER NOT NULL, at INTEGER NOT NULL,
    payout_id TEXT);
CREATE TABLE IF NOT EXISTS payouts (
    payout_id TEXT PRIMARY KEY, maker_id TEXT NOT NULL, cents INTEGER NOT NULL,
    account_ref TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS payout_details (
    maker_id TEXT PRIMARY KEY, account_ref TEXT NOT NULL, set_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS payout_detail_requests (
    request_id TEXT PRIMARY KEY, maker_id TEXT NOT NULL, account_ref TEXT NOT NULL,
    code_mac TEXT NOT NULL, created_at INTEGER NOT NULL, tries INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS payout_detail_asks (maker_id TEXT NOT NULL, at INTEGER NOT NULL);
"""


def _bad(field: str) -> Refused:
    return Refused("bad_field", f"The books cannot read {field}.", 400)


def _id(value, field: str) -> str:
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise _bad(field)
    return value


def _whole(value, field: str, low: int, high: int) -> int:
    # `type(...) is int`: a bool, a float or a numeral in a string is not a whole number of cents.
    if type(value) is not int or not low <= value <= high:
        raise _bad(field)
    return value


def _time(value) -> int:
    return _whole(value, "the time", 0, _TIME_MAX)


def _pepper(value) -> bytes:
    if not isinstance(value, bytes) or len(value) < _PEPPER_MIN:
        raise _bad("the key for codes")
    return value


# ---- a sale, and its refund ----------------------------------------------------------------


def record_sale(db, sale_id, item_id, maker_id, amount_cents, maker_cents, now) -> bool:
    """A sale of a maker's item: counted once by its event id. False when that id was already counted."""
    sale_id = _id(sale_id, "the sale id")
    item_id = _id(item_id, "the item id")
    maker_id = _id(maker_id, "the maker id")
    amount_cents = _whole(amount_cents, "the amount", 1, SALE_CENTS_MAX)
    maker_cents = _whole(maker_cents, "the maker's share", 0, amount_cents)
    now = _time(now)
    if db.execute("SELECT 1 FROM sales WHERE sale_id = ?", (sale_id,)).fetchone():
        return False
    if db.execute("SELECT 1 FROM sale_refunds WHERE refund_id = ?", (sale_id,)).fetchone():
        raise Refused("bad_event", "That id names a refund, not a sale.", 400)
    db.execute(
        "INSERT INTO sales (sale_id, item_id, maker_id, amount_cents, maker_cents, at) VALUES (?,?,?,?,?,?)",
        (sale_id, item_id, maker_id, amount_cents, maker_cents, now),
    )
    return True


def record_sale_refund(db, refund_id, sale_id, now) -> bool:
    """A refund or chargeback of a whole sale. Unpaid, the sale is never paid; paid, its share is owed back.

    False when this refund was already counted or the sale was already refunded. A sale the books never
    saw is refused, not remembered, so the payment company sends it again after the sale."""
    refund_id = _id(refund_id, "the refund id")
    sale_id = _id(sale_id, "the sale id")
    now = _time(now)
    if db.execute("SELECT 1 FROM sale_refunds WHERE refund_id = ?", (refund_id,)).fetchone():
        return False
    if db.execute("SELECT 1 FROM sales WHERE sale_id = ?", (refund_id,)).fetchone():
        raise Refused("bad_event", "That id names a sale, not a refund.", 400)
    sale = db.execute(
        "SELECT maker_id, maker_cents, refunded_at, payout_id FROM sales WHERE sale_id = ?", (sale_id,)
    ).fetchone()
    if sale is None:
        raise Refused("no_such_sale", "The books have no sale under that id.", 404)
    db.execute("INSERT INTO sale_refunds (refund_id, sale_id, at) VALUES (?,?,?)", (refund_id, sale_id, now))
    maker_id, maker_cents, refunded_at, payout_id = sale
    if refunded_at is not None:
        return False
    db.execute("UPDATE sales SET refunded_at = ? WHERE sale_id = ?", (now, sale_id))
    if payout_id is not None and maker_cents > 0:
        db.execute(
            "INSERT INTO maker_debts (sale_id, maker_id, cents, at) VALUES (?,?,?,?)",
            (sale_id, maker_id, maker_cents, now),
        )
    return True


# ---- what a maker is owed ------------------------------------------------------------------


def _ready_sales(db, maker_id: str, now: int) -> list[tuple[str, int]]:
    # Past the refund period to the second: a sale made at `at` is ready from `at + REFUND_PERIOD`.
    return db.execute(
        "SELECT sale_id, maker_cents FROM sales WHERE maker_id = ? AND refunded_at IS NULL"
        " AND payout_id IS NULL AND at <= ? ORDER BY at, sale_id",
        (maker_id, now - REFUND_PERIOD),
    ).fetchall()


def _open_debts(db, maker_id: str) -> list[tuple[str, int]]:
    return db.execute(
        "SELECT sale_id, cents FROM maker_debts WHERE maker_id = ? AND payout_id IS NULL ORDER BY at, sale_id",
        (maker_id,),
    ).fetchall()


def _month_start(now: int) -> int:
    moment = datetime.fromtimestamp(now, UTC)
    return int(datetime(moment.year, moment.month, 1, tzinfo=UTC).timestamp())


def earnings(db, maker_id, now) -> dict:
    """A maker's card: sales this month, what is held, ready, owed back, owed in all, paid, and when next."""
    maker_id = _id(maker_id, "the maker id")
    now = _time(now)
    held = db.execute(
        "SELECT COALESCE(SUM(maker_cents), 0), MIN(at) FROM sales WHERE maker_id = ? AND refunded_at IS NULL"
        " AND payout_id IS NULL AND at > ?",
        (maker_id, now - REFUND_PERIOD),
    ).fetchone()
    ready = sum(cents for _sale, cents in _ready_sales(db, maker_id, now))
    debt = sum(cents for _sale, cents in _open_debts(db, maker_id))
    month = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(maker_cents), 0) FROM sales WHERE maker_id = ? AND refunded_at IS NULL"
        " AND at >= ? AND at <= ?",
        (maker_id, _month_start(now), now),
    ).fetchone()
    paid = db.execute("SELECT COALESCE(SUM(cents), 0) FROM payouts WHERE maker_id = ?", (maker_id,)).fetchone()[0]
    return {
        "month_sales": int(month[0]),
        "month_cents": int(month[1]),
        "held_cents": int(held[0]),
        "ready_cents": ready,
        "debt_cents": debt,
        "owed_cents": int(held[0]) + ready - debt,
        "paid_cents": int(paid),
        "next_ready_at": None if held[1] is None else int(held[1]) + REFUND_PERIOD,
        "details_set": payout_details(db, maker_id) is not None,
    }


# ---- payouts -------------------------------------------------------------------------------


def payout_details(db, maker_id) -> str | None:
    """The confirmed payout details of a maker (the payment company's reference), or None."""
    row = db.execute("SELECT account_ref FROM payout_details WHERE maker_id = ?", (_id(maker_id, "the maker id"),))
    found = row.fetchone()
    return found[0] if found else None


def run_payouts(db, now) -> list[dict]:
    """Pay every maker what is ready: sales past the refund period, less what is owed back, to confirmed
    details only, each sale once. The caller holds the transaction. In the stand-in a payout is a row."""
    now = _time(now)
    # Which sales are ready is `_ready_sales`'s rule alone; this only lists who might have some.
    makers = [row[0] for row in db.execute(
        "SELECT DISTINCT maker_id FROM sales WHERE payout_id IS NULL ORDER BY maker_id")]
    made = []
    for maker_id in makers:
        sales = _ready_sales(db, maker_id, now)
        if not sales:
            continue
        account_ref = payout_details(db, maker_id)
        if account_ref is None:
            continue  # held, still owed, until the maker confirms where to be paid
        debts = _open_debts(db, maker_id)
        cents = sum(c for _s, c in sales) - sum(c for _s, c in debts)
        if cents <= 0:
            continue
        payout_id = "pay_" + secrets.token_urlsafe(12)
        db.execute(
            "INSERT INTO payouts (payout_id, maker_id, cents, account_ref, at) VALUES (?,?,?,?,?)",
            (payout_id, maker_id, cents, account_ref, now),
        )
        for sale_id, _c in sales:
            db.execute("UPDATE sales SET payout_id = ? WHERE sale_id = ? AND payout_id IS NULL", (payout_id, sale_id))
        for sale_id, _c in debts:
            db.execute("UPDATE maker_debts SET payout_id = ? WHERE sale_id = ? AND payout_id IS NULL",
                       (payout_id, sale_id))
        made.append(_payout(db, payout_id))
    return made


def _payout(db, payout_id: str) -> dict:
    pid, maker_id, cents, account_ref, at = db.execute(
        "SELECT payout_id, maker_id, cents, account_ref, at FROM payouts WHERE payout_id = ?", (payout_id,)
    ).fetchone()
    sales = [r[0] for r in db.execute("SELECT sale_id FROM sales WHERE payout_id = ? ORDER BY at, sale_id", (pid,))]
    return {"id": pid, "maker_id": maker_id, "cents": cents, "account_ref": account_ref, "at": at, "sales": sales}


def payouts_of(db, maker_id) -> list[dict]:
    maker_id = _id(maker_id, "the maker id")
    ids = [r[0] for r in db.execute(
        "SELECT payout_id FROM payouts WHERE maker_id = ? ORDER BY at, payout_id", (maker_id,))]
    return [_payout(db, pid) for pid in ids]


# ---- payout details, changed only with a code sent to the maker ----------------------------


def _code_mac(pepper: bytes, request_id: str, code: str) -> str:
    return hmac.new(pepper, f"payout-details:{request_id}:{code}".encode(), hashlib.sha256).hexdigest()


def prune_payout_codes(db, now) -> None:
    """A code's hash and the details it would set kept no longer than the code lasts; the bare request
    (so an ended code is told as ended) and the asks no longer than the hour the limit needs (v2.md,
    "What the service keeps"). Run before every ask, and by the server before every call."""
    now = _time(now)
    db.execute("UPDATE payout_detail_requests SET code_mac = '', account_ref = '' WHERE created_at <= ?",
               (now - DETAILS_CODE_LIFETIME,))
    db.execute("DELETE FROM payout_detail_requests WHERE created_at <= ?", (now - _HOUR,))
    db.execute("DELETE FROM payout_detail_asks WHERE at <= ?", (now - _HOUR,))


def forget_maker(db, maker_id) -> None:
    """A deleted account's maker: where it was paid, its waiting codes and its asks are deleted. Its sales
    stay in the books, unpaid: with no payout details nothing is paid (what becomes of that money is the
    Owner's to decide, v2.md "Known limits"). Its past payouts stay as the record of what was paid."""
    maker_id = _id(maker_id, "the maker id")
    for table in ("payout_details", "payout_detail_requests", "payout_detail_asks"):
        db.execute(f"DELETE FROM {table} WHERE maker_id = ?", (maker_id,))


def ask_payout_details(db, maker_id, account_ref, pepper, now) -> tuple[str, str]:
    """Ask to set or change where a maker is paid. Nothing changes yet: the caller sends the code to the
    maker's own email (never in the answer), and only `confirm_payout_details` with it makes the change.
    A new ask ends the code before it. Returns (request id, code)."""
    maker_id = _id(maker_id, "the maker id")
    if not isinstance(account_ref, str) or not _REF_RE.fullmatch(account_ref):
        raise _bad("the payout details")
    pepper = _pepper(pepper)
    now = _time(now)
    prune_payout_codes(db, now)
    asked = db.execute("SELECT COUNT(*) FROM payout_detail_asks WHERE maker_id = ?", (maker_id,)).fetchone()[0]
    if asked >= DETAILS_CODES_PER_HOUR:
        raise Refused("too_many_codes", "Too many codes for these payout details; try again in an hour.", 429)
    db.execute("INSERT INTO payout_detail_asks (maker_id, at) VALUES (?,?)", (maker_id, now))
    db.execute("DELETE FROM payout_detail_requests WHERE maker_id = ?", (maker_id,))
    request_id = secrets.token_urlsafe(18)
    code = f"{secrets.randbelow(10 ** DETAILS_CODE_DIGITS):0{DETAILS_CODE_DIGITS}d}"
    db.execute(
        "INSERT INTO payout_detail_requests (request_id, maker_id, account_ref, code_mac, created_at)"
        " VALUES (?,?,?,?,?)",
        (request_id, maker_id, account_ref, _code_mac(pepper, request_id, code), now),
    )
    return request_id, code


def confirm_payout_details(db, maker_id, request_id, code, pepper, now) -> None:
    """The code from the maker's email makes the change. 10 minutes, one use, 5 wrong tries then even the
    right one fails. A wrong try is refused with `keep`: the caller commits the counted try."""
    maker_id = _id(maker_id, "the maker id")
    request_id = _id(request_id, "the request id")
    if not isinstance(code, str) or not _CODE_RE.fullmatch(code):
        raise _bad("the code")
    pepper = _pepper(pepper)
    now = _time(now)
    row = db.execute(
        "SELECT account_ref, code_mac, created_at, tries FROM payout_detail_requests"
        " WHERE request_id = ? AND maker_id = ?",
        (request_id, maker_id),
    ).fetchone()
    if row is None:
        raise Refused("no_such_request", "No change of payout details waits under that request.", 404)
    account_ref, code_mac, created_at, tries = row
    if now - created_at >= DETAILS_CODE_LIFETIME or now < created_at or not code_mac:
        db.execute("DELETE FROM payout_detail_requests WHERE request_id = ?", (request_id,))
        raise Refused("code_expired", "That code has ended; ask for a new one.", 410, keep=True)
    if tries >= DETAILS_CODE_TRIES:
        raise Refused("code_locked", "Too many wrong tries; ask for a new code.", 403)
    if not hmac.compare_digest(code_mac, _code_mac(pepper, request_id, code)):
        db.execute("UPDATE payout_detail_requests SET tries = tries + 1 WHERE request_id = ?", (request_id,))
        raise Refused("wrong_code", "That code is not right.", 401, keep=True)
    db.execute("DELETE FROM payout_detail_requests WHERE request_id = ?", (request_id,))
    db.execute(
        "INSERT OR REPLACE INTO payout_details (maker_id, account_ref, set_at) VALUES (?,?,?)",
        (maker_id, account_ref, now),
    )
