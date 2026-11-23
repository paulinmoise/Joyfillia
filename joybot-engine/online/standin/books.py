"""The stand-in's books: credits and payment events, on its own database.

What the contract says about money, and nothing else: each payment event is counted once by its id;
the amount is read from the event; a turn reserves its largest cost before the model is called and
settles after; the credits charged are kept by request id; one starter credit per account and per
computer id; a daily cap per account. Credits are held only here, never on the computer.

Every function takes the open database and the time, so the server owns the lock and the clock.
"""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3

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

    def __init__(self, code: str, message: str, status: int = 402):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def setup(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)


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
        db.execute(f"DELETE FROM {table} WHERE account_id = ?", (account_id,))  # noqa: S608 - fixed names
    # The computer's claim stays, without the account: a new account on it gets no second starter.
    db.execute("UPDATE starter_claims SET account_id = 0 WHERE account_id = ?", (account_id,))
    db.execute("UPDATE payment_events SET account_id = NULL WHERE account_id = ?", (account_id,))
