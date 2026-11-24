"""The stand-in for Joyfillia's online service: the written contract (`../contract/v1.md`), on this computer.

It runs only on this computer's own address (127.0.0.1), with an empty database in the folder it is
given, and holds only what a test puts in it. It has three listeners, so a published page never
shares an address with the service: the service itself, published pages, and live links' visitors.

    python server.py --data <an empty folder>

When ready it writes into that folder: `addresses.json` (the three addresses), `public-keys.json`
(the public halves of the keys it signs with, by purpose, in the shape the app hands the add-on as
`JOYFILLIA_PUBLIC_KEYS`), `callback-secret` (what a test signs a payment callback with),
`reviewer-token` (the store's queue), and keeps `outbox.jsonl` (every email it would have sent) and
`standin.sqlite3`. A test may put into `test-input/`: `clock.json` (seconds to
move the clock by, or the moment to hold it at), `models.json`, `notice.json`, `disposable-domains.json`, and for version 2
`maker-share.json` (the terms for makers). Nothing else is read.

The standard library does the work; signatures use the cryptography library already installed with
the engine (ledger, 23 November 2026). Credits and payment events are in `books.py`.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import html
import json
import math
import re
import secrets
import signal
import sqlite3
import sys
import threading
import time
import traceback
from collections import deque
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

sys.path.insert(0, str(Path(__file__).resolve().parent))
import books

HOST = "127.0.0.1"

# ---- the contract's numbers ----------------------------------------------------------------
MINUTE, HOUR, DAY = 60, 3600, 86_400
CODE_LIFETIME = 10 * MINUTE
CODE_TRIES = 5
CODES_PER_EMAIL_HOUR = 3
CODES_PER_ADDRESS_HOUR = 10
WRONG_TRIES_PER_EMAIL_DAY = 20
COMPUTER_NAME_MAX = 40
PRO_COMPUTERS = 2
PRO_MOVE_GAP = 7 * DAY
PRO_RENEW_AFTER = 7 * DAY
PRO_OFFLINE = 30 * DAY
CREDITS_TOKEN_LIFETIME = DAY
FREE_PUBLISHED_LINKS = 3
FREE_LIVE_LINKS, PRO_LIVE_LINKS = 1, 25
LIVE_HOURS = (1, 2, 4, 8)
LIVE_WRONG_TRIES = 5
LIVE_WAIT_MAX = 25
LIVE_VISITOR_WAIT = 30
PACK_MAX = 25 * 1024 * 1024
FILES_MAX = 2000
BODY_MAX = 36 * 1024 * 1024  # 25 MB of files, in base64, with room for the rest
SMALL_BODY_MAX = 64 * 1024
STORE_TOKEN_LIFETIME = 365 * DAY
CALLBACK_TOLERANCE = 5 * MINUTE
SCRYPT = {"n": 2**14, "r": 8, "p": 1}
SHARE_EMAILS_MAX = 20
REPORTS_PER_ADDRESS_HOUR = 20
SYNC_PLUGINS_MAX = 50
SYNC_TOTAL_MAX = 100 * 1024 * 1024
STORE_WAITING_MAX = 10
SHARES_PER_HOUR = 50
SHARES_WAITING_MAX = 50
PURPOSES = ("pro", "notice", "store")
STORE_KINDS = ("plugin", "starter-kit", "design-pack", "guided-session", "prompt")

EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
VERSION_RE = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,6}(?:[-+][0-9A-Za-z.-]{1,30})?$")
COMPUTER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
COMPUTER_NAME_RE = re.compile(r"^[A-Za-z0-9 _.-]{1,40}$")
DOMAIN_SHAPE_RE = re.compile(r"[A-Za-z0-9]\.[A-Za-z]")
CODE_RE = re.compile(r"^\d{8}$")
PRO_CODE_RE = re.compile(r"^JF(?:-[A-Z2-7]{4}){4}$")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
PLUGIN_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
APP_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
HEADER_NAME_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+.^_`|~-]{1,100}$")
SEGMENT_RE = re.compile(r"^[A-Za-z0-9._ ()@+,=~-]{1,120}$")

# Each call's fields: (required, optional). A field the contract does not list is refused.
FIELDS: dict[str, tuple[set[str], set[str]]] = {
    "POST /v1/account/code": ({"email"}, {"computer_name"}),
    "POST /v1/account/sign-in": ({"request_id", "code", "computer_id"}, set()),
    "POST /v1/account/sign-out": (set(), {"everywhere"}),
    "POST /v1/account/delete": ({"request_id", "code"}, set()),
    "POST /v1/pro/activate": ({"computer_id", "computer_name"}, {"code", "move"}),
    "POST /v1/pro/renew": ({"pro_token", "computer_id"}, set()),
    "POST /v1/pro/release": ({"computer_id"}, {"pro_token"}),
    "POST /v1/pro/replace-code": ({"code"}, set()),
    "POST /v1/credits/token": ({"computer_id"}, set()),
    "POST /v1/credits/starter": ({"computer_id"}, set()),
    "POST /v1/links/publish": ({"title", "files"}, set()),
    "PUT /v1/links/{id}": ({"files"}, {"title"}),
    "POST /v1/live/open": ({"hours", "password"}, {"title"}),
    "POST /v1/live/{id}/answer": ({"request_id", "status"}, {"headers", "body"}),
    "POST /v1/store/report": ({"item_id", "reason"}, set()),
    "POST /v1/store/submit": ({"kind", "name", "line", "reaches", "price", "package"}, {"maker_name", "maker_about"}),
    "PUT /v1/sync/plugins/{name}": ({"package"}, set()),
    "POST /v1/share/plugin": ({"name", "emails"}, set()),
    "POST /v1/broker/connect": ({"app"}, set()),
    "POST /v1/broker/call": ({"app", "action"}, {"input"}),
    "POST /v1/queue/{id}/refuse": ({"reason"}, set()),
    # Version 2 (stage 8, phase 7; ../contract/v2.md)
    "POST /v2/maker/payout-details": ({"account_ref"}, set()),
    "POST /v2/maker/payout-details/confirm": ({"request_id", "code"}, set()),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS account_tokens (
    token_hash TEXT PRIMARY KEY, account_id INTEGER NOT NULL, computer_id TEXT, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS credits_tokens (
    token_hash TEXT PRIMARY KEY, account_id INTEGER NOT NULL, computer_id TEXT NOT NULL, expires_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS code_requests (
    id TEXT PRIMARY KEY, email TEXT NOT NULL, email_key TEXT NOT NULL, code_mac TEXT NOT NULL,
    created_at INTEGER NOT NULL, tries INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS code_asks (email_key TEXT NOT NULL, address TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS wrong_tries (email_key TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS pro_codes (
    id INTEGER PRIMARY KEY, code_hash TEXT NOT NULL UNIQUE, ref TEXT NOT NULL UNIQUE, email TEXT NOT NULL, plan TEXT NOT NULL,
    until INTEGER, status TEXT NOT NULL, subscription_id TEXT, source_event TEXT,
    last_move_at INTEGER, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS pro_computers (
    code_id INTEGER NOT NULL, computer_id TEXT NOT NULL, name TEXT NOT NULL, bound_at INTEGER NOT NULL,
    last_seen INTEGER NOT NULL, ended TEXT);
CREATE TABLE IF NOT EXISTS serials (purpose TEXT PRIMARY KEY, last INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS links (
    id TEXT PRIMARY KEY, account_id INTEGER NOT NULL, title TEXT NOT NULL, size INTEGER NOT NULL,
    files INTEGER NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS link_files (link_id TEXT NOT NULL, path TEXT NOT NULL, data BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS live_links (
    id TEXT PRIMARY KEY, account_id INTEGER NOT NULL, title TEXT NOT NULL, password TEXT NOT NULL,
    ticket_hash TEXT NOT NULL, opened_at INTEGER NOT NULL, ends_at INTEGER NOT NULL,
    wrong_tries INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS makers (id TEXT PRIMARY KEY, account_id INTEGER NOT NULL UNIQUE, name TEXT NOT NULL, about TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS store_items (
    id TEXT PRIMARY KEY, maker_id TEXT NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL, line TEXT NOT NULL,
    reaches TEXT NOT NULL, price TEXT NOT NULL, status TEXT NOT NULL, refuse_reason TEXT,
    package BLOB NOT NULL, sha256 TEXT NOT NULL, created_at INTEGER NOT NULL, decided_at INTEGER);
CREATE TABLE IF NOT EXISTS store_reports (item_id TEXT NOT NULL, reason TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS report_asks (address TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sync_plugins (
    account_id INTEGER NOT NULL, name TEXT NOT NULL, package BLOB NOT NULL, sha256 TEXT NOT NULL,
    updated_at INTEGER NOT NULL, PRIMARY KEY (account_id, name));
CREATE TABLE IF NOT EXISTS shares (
    id TEXT PRIMARY KEY, from_account INTEGER NOT NULL, to_email TEXT NOT NULL, name TEXT NOT NULL,
    package BLOB NOT NULL, sha256 TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS broker_connections (
    id TEXT PRIMARY KEY, account_id INTEGER NOT NULL, app TEXT NOT NULL, status TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS model_calls (request_id TEXT PRIMARY KEY, model TEXT NOT NULL, at INTEGER NOT NULL);
"""


class Problem(Exception):
    """An answer that is not a success: an HTTP status, the contract's error code, a sentence."""

    def __init__(self, status: int, code: str, message: str, extra: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.extra = status, code, message, extra or {}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


_EMAIL_PEPPER = secrets.token_bytes(32)  # the real service keeps its own in its secret store


def _email_key(email: str) -> str:
    """A keyed hash of an email, for the limits: not reversible by trying addresses."""
    return hmac.new(_EMAIL_PEPPER, email.lower().encode(), hashlib.sha256).hexdigest()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text, field: str, limit: int = PACK_MAX) -> bytes:
    if not isinstance(text, str) or len(text) > math.ceil(limit / 3) * 4 + 4:
        raise Problem(400, "bad_field", f"{field} must be base64 of at most {limit} bytes.")
    try:
        data = base64.b64decode(text, validate=True)
    except ValueError as exc:
        raise Problem(400, "bad_field", f"{field} must be base64.") from exc
    if len(data) > limit:
        raise Problem(413, "too_large", f"{field} is larger than {limit} bytes.")
    return data


def _text(body: dict, field: str, limit: int, *, required: bool = True) -> str | None:
    value = body.get(field)
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
        raise Problem(400, "bad_field", f"{field} must be text of 1 to {limit} characters, on one line.")
    return value


def safe_computer_name(name: str | None) -> str | None:
    """The name the email may carry: 40 characters at most of letters, digits and `-_. `, and not the
    shape of a web address (a dot between a letter or digit and a letter). Anything else is left out."""
    if not isinstance(name, str) or not COMPUTER_NAME_RE.fullmatch(name) or DOMAIN_SHAPE_RE.search(name):
        return None
    return name.strip() or None


def _pack_path(path) -> str:
    """A path inside a published copy: relative, `/` between parts, no `..`, nothing hidden by shape."""
    if not isinstance(path, str) or not path or len(path) > 400 or path.startswith("/") or "\\" in path:
        raise Problem(400, "bad_path", "A file's path must be relative, with / between its parts.")
    parts = path.split("/")
    for part in parts:
        if part in ("", ".", "..") or not SEGMENT_RE.fullmatch(part) or part.endswith((" ", ".")):
            raise Problem(400, "bad_path", "A file's path has a part that is not allowed.")
    return path


def _files(value) -> list[tuple[str, bytes]]:
    if not isinstance(value, list) or not value or len(value) > FILES_MAX:
        raise Problem(400, "bad_field", f"files must be a list of 1 to {FILES_MAX} files.")
    out, seen, total = [], set(), 0
    for item in value:
        if not isinstance(item, dict) or set(item) != {"path", "data"}:
            raise Problem(400, "bad_field", "Each file is {path, data}.")
        path = _pack_path(item["path"])
        if path.lower() in seen:
            raise Problem(400, "bad_path", "Two files have the same path.")
        seen.add(path.lower())
        data = _unb64(item["data"], "data")
        total += len(data)
        if total > PACK_MAX:
            raise Problem(413, "too_large", "A published copy is 25 MB at most.")
        out.append((path, data))
    return out


class Signer:
    """One Ed25519 key per purpose, made for this run. The private halves never leave this process.

    A signed thing is the contract's one line, `<key id>.<payload>.<signature>` (`v1.md`, "Signed
    answers"): the payload `{purpose, key, serial, ends, body}` as UTF-8 JSON, both parts base64url
    without padding. The public halves are written in exactly the shape the app hands the add-on."""

    def __init__(self):
        self.keys = {}
        for purpose in PURPOSES:
            key = Ed25519PrivateKey.generate()
            key_id = f"{purpose}-{secrets.token_hex(4)}"
            self.keys[purpose] = (key_id, key)

    def public(self) -> dict:
        out = {}
        for purpose, (key_id, key) in self.keys.items():
            raw = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
            out[purpose] = [{"id": key_id, "key": _b64url(raw)}]
        return out

    def sign(self, purpose: str, serial: int, issued_at: int, expires_at: int, body: dict) -> str:
        key_id, key = self.keys[purpose]
        ends = datetime.fromtimestamp(expires_at, UTC).isoformat()
        payload = {"purpose": purpose, "key": key_id, "serial": serial, "ends": ends,
                   "body": {**body, "issued_at": issued_at}}
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
        return f"{key_id}.{_b64url(raw)}.{_b64url(key.sign(raw))}"

    def read(self, purpose: str, signed) -> dict | None:
        """The body of a signed thing this service made for this purpose, or None. Its end date is not
        read here: the service decides by its own records, the computer by the end date."""
        key_id, key = self.keys[purpose]
        try:
            outside, payload, signature = signed.split(".")
            raw, sig = _unb64url(payload), _unb64url(signature)
            if outside != key_id:
                return None
            key.public_key().verify(sig, raw)
            content = json.loads(raw)
        except Exception:
            return None
        if not isinstance(content, dict) or content.get("purpose") != purpose or content.get("key") != key_id:
            return None
        body = content.get("body")
        return body if isinstance(body, dict) else None


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64url(text: str) -> bytes:
    """base64url without padding, in its one form only."""
    if not isinstance(text, str) or len(text) > 64 * 1024 or not re.fullmatch(r"[A-Za-z0-9_-]*", text):
        raise ValueError
    raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    if _b64url(raw) != text:
        raise ValueError
    return raw


class Relay:
    """Live links' visitors, waiting for the computer's answer. In memory only."""

    def __init__(self):
        self.cond = threading.Condition()
        self.pending: dict[str, deque] = {}
        self.answers: dict[str, dict] = {}
        self.handed: dict[str, str] = {}  # request id -> the link whose computer took it
        self.closed: set[str] = set()

    def ask(self, link_id: str, request: dict) -> dict | None:
        with self.cond:
            self.pending.setdefault(link_id, deque()).append(request)
            self.cond.notify_all()
            end = time.monotonic() + LIVE_VISITOR_WAIT
            while request["request_id"] not in self.answers and link_id not in self.closed:
                left = end - time.monotonic()
                if left <= 0:
                    break
                self.cond.wait(left)
            rid = request["request_id"]
            queue = self.pending.get(link_id)
            if queue and request in queue:
                queue.remove(request)  # never taken: it goes with the visitor
            self.handed.pop(rid, None)
            return self.answers.pop(rid, None)

    def next(self, link_id: str, wait: float) -> dict | None:
        with self.cond:
            end = time.monotonic() + wait
            while not self.pending.get(link_id) and link_id not in self.closed:
                left = end - time.monotonic()
                if left <= 0:
                    return None
                self.cond.wait(left)
            queue = self.pending.get(link_id)
            if not queue:
                return None
            item = queue.popleft()
            self.handed[item["request_id"]] = link_id
            return item

    def answer(self, link_id: str, request_id: str, answer: dict) -> bool:
        """Only the link whose computer took the request may answer it, once."""
        with self.cond:
            if self.handed.get(request_id) != link_id:
                return False
            del self.handed[request_id]
            self.answers[request_id] = answer
            self.cond.notify_all()
            return True

    def close(self, link_id: str) -> None:
        with self.cond:
            self.closed.add(link_id)
            self.pending.pop(link_id, None)
            self.cond.notify_all()


class Service:
    def __init__(self, data: Path):
        self.data = data
        self.inputs = data / "test-input"
        self.inputs.mkdir(exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(data / "standin.sqlite3"), check_same_thread=False, isolation_level=None)
        self.db.executescript(SCHEMA)
        books.setup(self.db)
        self.signer = Signer()
        self.relay = Relay()
        self.pepper = secrets.token_bytes(32)
        self.callback_secret = secrets.token_hex(32)
        reviewer = secrets.token_urlsafe(32)
        self.reviewer_hash = _sha(reviewer)
        self.outbox = data / "outbox.jsonl"
        self.outbox.touch()
        (data / "callback-secret").write_text(self.callback_secret, encoding="utf-8")
        (data / "reviewer-token").write_text(reviewer, encoding="utf-8")
        (data / "public-keys.json").write_text(json.dumps(self.signer.public(), indent=2), encoding="utf-8")
        self.addresses: dict[str, str] = {}

    # ---- what a test put in ----
    def _input(self, name: str, default):
        path = self.inputs / name
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return default

    def now(self) -> int:
        clock = self._input("clock.json", {})
        if "at" in clock:  # a test holds the clock at a moment (a rule is tested with the clock held)
            return int(clock["at"])
        return int(time.time() + float(clock.get("offset", 0)))

    def models(self) -> dict[str, dict]:
        return {m["name"]: m for m in self._input("models.json", [])}

    # ---- shared steps ----
    def tx(self):
        return _Tx(self)

    def send_email(self, to: str, subject: str, body: str) -> None:
        with self.outbox.open("a", encoding="utf-8") as out:
            out.write(json.dumps({"to": to, "subject": subject, "body": body}) + "\n")

    def next_serial(self, purpose: str) -> int:
        row = self.db.execute("SELECT last FROM serials WHERE purpose = ?", (purpose,)).fetchone()
        serial = (row[0] if row else 0) + 1
        self.db.execute("INSERT OR REPLACE INTO serials (purpose, last) VALUES (?, ?)", (purpose, serial))
        return serial

    def account_of(self, token: str | None) -> tuple[int, str]:
        if not token:
            raise Problem(401, "signed_out", "Sign in first.")
        row = self.db.execute(
            "SELECT a.id, a.email FROM account_tokens t JOIN accounts a ON a.id = t.account_id WHERE t.token_hash = ?",
            (_sha(token),),
        ).fetchone()
        if row is None:
            raise Problem(401, "signed_out", "Sign in first.")
        return row[0], row[1]

    def pro_code_of_email(self, email: str, now: int):
        return self.db.execute(
            "SELECT id, plan, until FROM pro_codes WHERE email = ? AND status = 'active'"
            " AND (until IS NULL OR until > ?) ORDER BY created_at DESC LIMIT 1",
            (email, now),
        ).fetchone()

    def prune(self) -> None:
        """Personal data kept only as long as its limit needs it (contract, "What the service keeps")."""
        now = self.now()
        with self.tx() as db:
            db.execute("DELETE FROM code_requests WHERE created_at <= ?", (now - CODE_LIFETIME,))
            db.execute("DELETE FROM code_asks WHERE at <= ?", (now - HOUR,))
            db.execute("DELETE FROM report_asks WHERE at <= ?", (now - HOUR,))
            db.execute("DELETE FROM wrong_tries WHERE at <= ?", (now - DAY,))
            books.prune_payout_codes(db, now)

    def is_pro(self, email: str, now: int) -> bool:
        return self.pro_code_of_email(email, now) is not None


class _Tx:
    def __init__(self, service: Service):
        self.s = service

    def __enter__(self):
        self.s.lock.acquire()
        self.s.db.execute("BEGIN IMMEDIATE")
        return self.s.db

    def __exit__(self, kind, _exc, _tb):
        try:
            # A refusal that must keep its bookkeeping (a wrong code counted) still commits.
            keep = kind is None or issubclass(kind, _Commit)
            self.s.db.execute("COMMIT" if keep else "ROLLBACK")
        finally:
            self.s.lock.release()
        return False


# ======================================================================================
# The calls
# ======================================================================================


def account_code(s: Service, req) -> dict:
    body = req.body
    email = body.get("email")
    if not isinstance(email, str) or len(email) > 254 or not EMAIL_RE.fullmatch(email):
        raise Problem(400, "bad_email", "That is not an email address.")
    email = email.lower()
    name = safe_computer_name(body.get("computer_name"))
    now, key, address = s.now(), _email_key(email), req.address
    with s.tx() as db:
        by_email = db.execute("SELECT COUNT(*) FROM code_asks WHERE email_key = ?", (key,)).fetchone()[0]
        by_address = db.execute("SELECT COUNT(*) FROM code_asks WHERE address = ?", (address,)).fetchone()[0]
        if by_email >= CODES_PER_EMAIL_HOUR or by_address >= CODES_PER_ADDRESS_HOUR:
            raise Problem(429, "too_many_codes", "Too many codes were asked for. Try again in an hour.")
        db.execute("INSERT INTO code_asks (email_key, address, at) VALUES (?,?,?)", (key, address, now))
        request_id = secrets.token_urlsafe(18)
        code = f"{secrets.randbelow(10**8):08d}"
        mac = hmac.new(s.pepper, f"{request_id}:{code}".encode(), hashlib.sha256).hexdigest()
        db.execute(
            "INSERT INTO code_requests (id, email, email_key, code_mac, created_at) VALUES (?,?,?,?,?)",
            (request_id, email, key, mac, now),
        )
    lines = [f"Your Joyfillia code is {code}. It works for 10 minutes."]
    if name:
        lines.append(f"It was asked for on the computer {name}.")
    lines.append("If you did not ask for it, you can ignore this email.")
    s.send_email(email, "Your Joyfillia code", "\n".join(lines))
    return {"request_id": request_id, "expires_in": CODE_LIFETIME}


def _use_code(s: Service, db, request_id, code, now: int, email: str | None = None) -> str:
    """Check a code from the email, counting a wrong one. Gives the email it was sent to."""
    if not isinstance(request_id, str) or not ID_RE.fullmatch(request_id) or not isinstance(code, str):
        raise Problem(400, "bad_field", "A request id and an 8-digit code are needed.")
    row = db.execute(
        "SELECT email, email_key, code_mac, created_at, tries FROM code_requests WHERE id = ?", (request_id,)
    ).fetchone()
    if row is None or now - row[3] > CODE_LIFETIME:
        raise Problem(410, "code_expired", "This code has ended. Ask for a new one.")
    req_email, key, mac, _created, tries = row
    if email is not None and req_email != email:
        raise Problem(403, "wrong_account", "This code was sent to another email.")
    wrong_today = db.execute(
        "SELECT COUNT(*) FROM wrong_tries WHERE email_key = ? AND at > ?", (key, now - DAY)
    ).fetchone()[0]
    if wrong_today >= WRONG_TRIES_PER_EMAIL_DAY:
        raise Problem(429, "too_many_tries", "Too many wrong codes today. Try again tomorrow.")
    if tries >= CODE_TRIES:
        raise Problem(403, "code_locked", "Too many wrong tries. Ask for a new code.")
    expected = hmac.new(s.pepper, f"{request_id}:{code}".encode(), hashlib.sha256).hexdigest()
    if not CODE_RE.fullmatch(code) or not hmac.compare_digest(expected, mac):
        db.execute("UPDATE code_requests SET tries = tries + 1 WHERE id = ?", (request_id,))
        db.execute("INSERT INTO wrong_tries (email_key, at) VALUES (?,?)", (key, now))
        raise _Commit(Problem(401, "wrong_code", "That code is not right."))
    db.execute("DELETE FROM code_requests WHERE id = ?", (request_id,))  # a code works once, and is not kept
    return req_email


class _Commit(Exception):
    """A refusal whose bookkeeping (a wrong try counted) must still be kept."""

    def __init__(self, problem: Problem):
        super().__init__(problem.message)
        self.problem = problem


def _computer_id(value) -> str:
    if not isinstance(value, str) or not COMPUTER_ID_RE.fullmatch(value):
        raise Problem(400, "bad_computer_id", "This computer's id is 16 to 64 letters, digits, - or _.")
    return value


def account_sign_in(s: Service, req) -> dict:
    body, now = req.body, s.now()
    computer = _computer_id(body.get("computer_id"))
    try:
        with s.tx() as db:
            email = _use_code(s, db, body.get("request_id"), body.get("code"), now)
            row = db.execute("SELECT id FROM accounts WHERE email = ?", (email,)).fetchone()
            account_id = row[0] if row else db.execute(
                "INSERT INTO accounts (email, created_at) VALUES (?, ?)", (email, now)
            ).lastrowid
            token = "acc_" + secrets.token_urlsafe(32)
            db.execute(
                "INSERT INTO account_tokens (token_hash, account_id, computer_id, created_at) VALUES (?,?,?,?)",
                (_sha(token), account_id, computer, now),
            )
    except _Commit as wrong:
        raise wrong.problem from None
    return {"account_token": token, "email": email}


def _computers(db, code_id: int) -> list[dict]:
    rows = db.execute(
        "SELECT computer_id, name, bound_at, last_seen FROM pro_computers WHERE code_id = ? AND ended IS NULL"
        " ORDER BY bound_at",
        (code_id,),
    ).fetchall()
    return [{"computer_id": r[0], "name": r[1], "since": r[2], "last_seen": r[3]} for r in rows]


def account_get(s: Service, req) -> dict:
    now = s.now()
    with s.tx() as db:
        account_id, email = s.account_of(req.token)
        code = s.pro_code_of_email(email, now)
        pro = {"active": False, "plan": None, "until": None, "computers": []}
        if code:
            pro = {"active": True, "plan": code[1], "until": code[2], "computers": _computers(db, code[0])}
        published = db.execute("SELECT COUNT(*) FROM links WHERE account_id = ?", (account_id,)).fetchone()[0]
        live = db.execute(
            "SELECT COUNT(*) FROM live_links WHERE account_id = ? AND status = 'open' AND ends_at > ?", (account_id, now)
        ).fetchone()[0]
        credits = books.balance(db, account_id, now)
    return {
        "email": email,
        "pro": pro,
        "credits": credits,
        "links": {
            "published": published,
            "published_limit": None if code else FREE_PUBLISHED_LINKS,
            "live": live,
            "live_limit": PRO_LIVE_LINKS if code else FREE_LIVE_LINKS,
        },
    }


def account_sign_out(s: Service, req) -> dict:
    everywhere = req.body.get("everywhere", False)
    if not isinstance(everywhere, bool):
        raise Problem(400, "bad_field", "everywhere is true or false.")
    with s.tx() as db:
        account_id, _email = s.account_of(req.token)
        if everywhere:
            db.execute("DELETE FROM account_tokens WHERE account_id = ?", (account_id,))
            db.execute("DELETE FROM credits_tokens WHERE account_id = ?", (account_id,))
        else:
            db.execute("DELETE FROM account_tokens WHERE token_hash = ?", (_sha(req.token),))
    return {"done": True}


def account_delete(s: Service, req) -> dict:
    now = s.now()
    try:
        with s.tx() as db:
            account_id, email = s.account_of(req.token)
            _use_code(s, db, req.body.get("request_id"), req.body.get("code"), now, email=email)
            _forget(s, db, account_id, email)
    except _Commit as wrong:
        raise wrong.problem from None
    return {"done": True}


def _forget(s: Service, db, account_id: int, email: str) -> None:
    """Everything the service holds for an account, deleted."""
    for (link_id,) in db.execute("SELECT id FROM live_links WHERE account_id = ?", (account_id,)).fetchall():
        s.relay.close(link_id)
    for (link_id,) in db.execute("SELECT id FROM links WHERE account_id = ?", (account_id,)).fetchall():
        db.execute("DELETE FROM link_files WHERE link_id = ?", (link_id,))
    maker = db.execute("SELECT id FROM makers WHERE account_id = ?", (account_id,)).fetchone()
    if maker:
        db.execute("DELETE FROM store_items WHERE maker_id = ?", (maker[0],))
        books.forget_maker(db, maker[0])  # version 2: where the maker was paid, and its codes
    for code_id, in db.execute("SELECT id FROM pro_codes WHERE email = ?", (email,)).fetchall():
        db.execute("DELETE FROM pro_computers WHERE code_id = ?", (code_id,))
    key = _email_key(email)
    for sql, arg in (
        ("DELETE FROM account_tokens WHERE account_id = ?", account_id),
        ("DELETE FROM credits_tokens WHERE account_id = ?", account_id),
        ("DELETE FROM links WHERE account_id = ?", account_id),
        ("DELETE FROM live_links WHERE account_id = ?", account_id),
        ("DELETE FROM makers WHERE account_id = ?", account_id),
        ("DELETE FROM sync_plugins WHERE account_id = ?", account_id),
        ("DELETE FROM shares WHERE from_account = ?", account_id),
        ("DELETE FROM broker_connections WHERE account_id = ?", account_id),
        ("DELETE FROM shares WHERE to_email = ?", email),
        ("DELETE FROM pro_codes WHERE email = ?", email),
        ("DELETE FROM code_requests WHERE email_key = ?", key),
        ("DELETE FROM accounts WHERE id = ?", account_id),
    ):
        db.execute(sql, (arg,))
    books.forget_account(db, account_id)


# ---- Pro ----


def _pro_token(s: Service, db, code_id: int, plan: str, until, computer: str, now: int) -> dict:
    ref = db.execute("SELECT ref FROM pro_codes WHERE id = ?", (code_id,)).fetchone()[0]
    serial = s.next_serial("pro")
    return s.signer.sign("pro", serial, now, now + PRO_OFFLINE, {
        "computer_id": computer, "plan": plan, "pro_until": until, "renew_after": now + PRO_RENEW_AFTER,
        "code_ref": ref,
    })


def pro_activate(s: Service, req) -> dict:
    body, now = req.body, s.now()
    computer = _computer_id(body.get("computer_id"))
    raw_name = body.get("computer_name")
    if not isinstance(raw_name, str) or len(raw_name) > 200:
        raise Problem(400, "bad_field", "computer_name is text of at most 200 characters.")
    name = safe_computer_name(raw_name) or "A computer"
    move = body.get("move", False)
    if not isinstance(move, bool):
        raise Problem(400, "bad_field", "move is true or false.")
    with s.tx() as db:
        if "code" in body:
            code = body["code"]
            if not isinstance(code, str) or not PRO_CODE_RE.fullmatch(code.strip().upper()):
                raise Problem(400, "bad_code", "That is not a Pro code.")
            row = db.execute(
                "SELECT id, plan, until, status, last_move_at FROM pro_codes WHERE code_hash = ?",
                (_sha("pro:" + code.strip().upper()),),
            ).fetchone()
            if row is None:
                raise Problem(404, "unknown_code", "That Pro code is not known.")
        else:
            _account_id, email = s.account_of(req.token)
            found = s.pro_code_of_email(email, now)
            if found is None:
                raise Problem(403, "not_pro", "This account has no Pro.")
            row = db.execute(
                "SELECT id, plan, until, status, last_move_at FROM pro_codes WHERE id = ?", (found[0],)
            ).fetchone()
        code_id, plan, until, status, last_move = row
        if status != "active":
            raise Problem(403, f"code_{status}", _ENDED[status])
        if until is not None and until <= now:
            raise Problem(403, "pro_ended", "This Pro has ended.")
        bound = _computers(db, code_id)
        if any(c["computer_id"] == computer for c in bound):
            db.execute(
                "UPDATE pro_computers SET last_seen = ?, name = ? WHERE code_id = ? AND computer_id = ? AND ended IS NULL",
                (now, name, code_id, computer),
            )
        elif len(bound) < PRO_COMPUTERS:
            db.execute(
                "DELETE FROM pro_computers WHERE code_id = ? AND computer_id = ?", (code_id, computer)
            )
            db.execute(
                "INSERT INTO pro_computers (code_id, computer_id, name, bound_at, last_seen) VALUES (?,?,?,?,?)",
                (code_id, computer, name, now, now),
            )
        else:
            if not move:
                raise Problem(409, "two_computers", "Pro is on two computers. Move it from the one used least lately?",
                              {"computers": [{"name": c["name"], "last_seen": c["last_seen"]} for c in bound]})
            if last_move is not None and now - last_move < PRO_MOVE_GAP:
                raise Problem(409, "move_too_soon", "Pro was moved less than 7 days ago. Try again later.",
                              {"next_move_at": last_move + PRO_MOVE_GAP})
            oldest = min(bound, key=lambda c: (c["last_seen"], c["since"]))
            db.execute(
                "UPDATE pro_computers SET ended = 'moved' WHERE code_id = ? AND computer_id = ? AND ended IS NULL",
                (code_id, oldest["computer_id"]),
            )
            db.execute("DELETE FROM pro_computers WHERE code_id = ? AND computer_id = ?", (code_id, computer))
            db.execute(
                "INSERT INTO pro_computers (code_id, computer_id, name, bound_at, last_seen) VALUES (?,?,?,?,?)",
                (code_id, computer, name, now, now),
            )
            db.execute("UPDATE pro_codes SET last_move_at = ? WHERE id = ?", (now, code_id))
        token = _pro_token(s, db, code_id, plan, until, computer, now)
    return {"pro_token": token}


_ENDED = {
    "replaced": "This Pro code was replaced by a new one, sent to the buyer.",
    "refunded": "This Pro was refunded.",
    "moved": "Pro was moved to another computer.",
    "removed": "This computer was removed from Pro.",
    "ended": "This Pro has ended.",
}


def _code_of_token(s: Service, db, signed, computer: str):
    payload = s.signer.read("pro", signed)
    if payload is None or payload.get("computer_id") != computer:
        raise Problem(401, "bad_pro_token", "That Pro token is not this service's, or not this computer's.")
    row = db.execute("SELECT id, plan, until, status FROM pro_codes WHERE ref = ?", (str(payload.get("code_ref")),)).fetchone()
    # Our own signature on a code that no longer exists (its account was deleted): Pro has ended.
    return row if row is not None else (None, None, None, "ended")


def pro_renew(s: Service, req) -> dict:
    now = s.now()
    computer = _computer_id(req.body.get("computer_id"))
    with s.tx() as db:
        code_id, plan, until, status = _code_of_token(s, db, req.body.get("pro_token"), computer)
        if status != "active":  # replaced, refunded, or ended with its account
            return {"pro": False, "reason": status, "message": _ENDED[status]}
        if until is not None and until <= now:
            return {"pro": False, "reason": "ended", "message": _ENDED["ended"]}
        row = db.execute(
            "SELECT ended FROM pro_computers WHERE code_id = ? AND computer_id = ? ORDER BY bound_at DESC LIMIT 1",
            (code_id, computer),
        ).fetchone()
        if row is None or row[0]:
            reason = row[0] if row else "removed"
            return {"pro": False, "reason": reason, "message": _ENDED[reason]}
        db.execute("UPDATE pro_computers SET last_seen = ? WHERE code_id = ? AND computer_id = ? AND ended IS NULL",
                   (now, code_id, computer))
        token = _pro_token(s, db, code_id, plan, until, computer, now)
    return {"pro": True, "pro_token": token}


def pro_release(s: Service, req) -> dict:
    now = s.now()
    target = _computer_id(req.body.get("computer_id"))
    with s.tx() as db:
        if "pro_token" in req.body:
            signed = req.body["pro_token"]
            payload = s.signer.read("pro", signed)
            if payload is None:
                raise Problem(401, "bad_pro_token", "That Pro token is not this service's.")
            code_id = _code_of_token(s, db, signed, payload["computer_id"])[0]
            if code_id is None:
                raise Problem(403, "not_pro", "This Pro has ended.")
            asker = db.execute(
                "SELECT 1 FROM pro_computers WHERE code_id = ? AND computer_id = ? AND ended IS NULL",
                (code_id, payload["computer_id"]),
            ).fetchone()
            if asker is None:
                raise Problem(403, "not_pro", "This computer no longer has this Pro.")
        else:
            _account_id, email = s.account_of(req.token)
            found = s.pro_code_of_email(email, now)
            if found is None:
                raise Problem(403, "not_pro", "This account has no Pro.")
            code_id = found[0]
        db.execute(
            "UPDATE pro_computers SET ended = 'removed' WHERE code_id = ? AND computer_id = ? AND ended IS NULL",
            (code_id, target),
        )
    return {"done": True}


def _new_pro_code(s: Service, db, email: str, plan: str, until, subscription, event, now: int) -> str:
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
    raw = "".join(secrets.choice(alphabet) for _ in range(16))
    code = "JF-" + "-".join(raw[i:i + 4] for i in range(0, 16, 4))
    db.execute(
        "INSERT INTO pro_codes (code_hash, ref, email, plan, until, status, subscription_id, source_event, created_at)"
        " VALUES (?,?,?,?,?, 'active', ?,?,?)",
        (_sha("pro:" + code), secrets.token_hex(8), email, plan, until, subscription, event, now),
    )
    return code


def pro_replace_code(s: Service, req) -> dict:
    now = s.now()
    code = req.body.get("code")
    if not isinstance(code, str) or not PRO_CODE_RE.fullmatch(code.strip().upper()):
        raise Problem(400, "bad_code", "That is not a Pro code.")
    with s.tx() as db:
        _account_id, email = s.account_of(req.token)
        row = db.execute(
            "SELECT id, plan, until, subscription_id, source_event FROM pro_codes"
            " WHERE code_hash = ? AND email = ? AND status = 'active'",
            (_sha("pro:" + code.strip().upper()), email),
        ).fetchone()
        if row is None:
            raise Problem(404, "unknown_code", "That Pro code is not one of this account's.")
        db.execute("UPDATE pro_codes SET status = 'replaced' WHERE id = ?", (row[0],))
        new = _new_pro_code(s, db, email, row[1], row[2], row[3], row[4], now)
    s.send_email(email, "Your new Joyfillia Pro code",
                 f"Your new Pro code is {new}. The old code no longer works.")
    return {"done": True}


# ---- payments (the payment company's call, not the app's) ----


def _check_callback_signature(s: Service, req) -> int:
    """The payment company's signature on a callback (v1.md, "The payment callback"). Gives the time."""
    header = req.headers.get("Joyfillia-Signature", "")
    parts = dict((k.strip(), v.strip()) for k, v in (p.split("=", 1) for p in header.split(",") if "=" in p))
    now = s.now()
    try:
        stamp = int(parts.get("t", ""))
    except ValueError:
        stamp = None
    expected = hmac.new(s.callback_secret.encode(), f"{stamp}.".encode() + req.raw, hashlib.sha256).hexdigest()
    if stamp is None or abs(now - stamp) > CALLBACK_TOLERANCE or not hmac.compare_digest(expected, parts.get("v1", "")):
        raise Problem(401, "bad_signature", "This callback is not signed by the payment company.")
    return now


def payments_callback(s: Service, req) -> dict:
    now = _check_callback_signature(s, req)
    event = req.body
    event_id, kind, product = event.get("id"), event.get("type"), event.get("product")
    if not isinstance(event_id, str) or not ID_RE.fullmatch(event_id) or kind not in ("paid", "refunded", "chargeback"):
        raise Problem(400, "bad_event", "An event has an id and a type.")
    with s.tx() as db:
        if books.seen_event(db, event_id):
            return {"counted": False}
        if kind == "paid":
            email = event.get("email")
            amount = event.get("amount_cents")
            if not isinstance(email, str) or not EMAIL_RE.fullmatch(email) or not isinstance(amount, int) or amount <= 0:
                raise Problem(400, "bad_event", "A paid event has an email and an amount.")
            email = email.lower()
            account = db.execute("SELECT id FROM accounts WHERE email = ?", (email,)).fetchone()
            period_end = event.get("period_end") if isinstance(event.get("period_end"), int) else None
            if product in books.PRO_PRODUCTS:
                plan = books.PRO_PRODUCTS[product]
                until = None if plan == "lifetime" else (period_end or now + (31 if plan == "monthly" else 366) * DAY)
                sub = event.get("subscription_id") if isinstance(event.get("subscription_id"), str) else None
                existing = sub and db.execute(
                    "SELECT id FROM pro_codes WHERE subscription_id = ? AND status = 'active'", (sub,)
                ).fetchone()
                books.record_event(db, event_id, kind, product, account[0] if account else None, amount, now)
                if existing:
                    db.execute("UPDATE pro_codes SET until = ? WHERE id = ?", (until, existing[0]))
                    new_code = None
                else:
                    new_code = _new_pro_code(s, db, email, plan, until, sub, event_id, now)
            elif product in books.CREDIT_PRODUCTS:
                if account is None:
                    account_id = db.execute("INSERT INTO accounts (email, created_at) VALUES (?, ?)", (email, now)).lastrowid
                else:
                    account_id = account[0]
                books.record_event(db, event_id, kind, product, account_id, amount, now)
                books.grant_paid_credits(db, account_id, product, amount, event_id, period_end, now)
                new_code = None
            else:
                raise Problem(400, "bad_event", "That product is not sold.")
        else:
            original = event.get("refunds")
            if not isinstance(original, str):
                raise Problem(400, "bad_event", "A refund names the event it refunds.")
            books.record_event(db, event_id, kind, str(product), None, 0, now)
            db.execute("UPDATE pro_codes SET status = 'refunded' WHERE source_event = ? AND status = 'active'", (original,))
            books.take_back(db, original)
            new_code = None
    if new_code:
        s.send_email(email, "Your Joyfillia Pro code",
                     f"Thank you. Your Pro code is {new_code}. Enter it in Joyfillia under Get Pro, I have a Pro code.")
    return {"counted": True}


# ---- credits ----


def credits_prices(s: Service, _req) -> dict:
    return {"models": [
        {"model": m["name"], "credits_per_usual_turn": m["usual_turn_credits"], "quick": bool(m.get("quick"))}
        for m in s.models().values()
    ]}


def credits_token(s: Service, req) -> dict:
    now = s.now()
    computer = _computer_id(req.body.get("computer_id"))
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        token = "cred_" + secrets.token_urlsafe(32)
        db.execute("INSERT INTO credits_tokens (token_hash, account_id, computer_id, expires_at) VALUES (?,?,?,?)",
                   (_sha(token), account_id, computer, now + CREDITS_TOKEN_LIFETIME))
    return {"credits_token": token, "expires_at": now + CREDITS_TOKEN_LIFETIME}


def _is_disposable(s: Service, email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].lower()
    return domain in {d.lower() for d in s._input("disposable-domains.json", [])}


def credits_starter(s: Service, req) -> dict:
    now = s.now()
    computer = _computer_id(req.body.get("computer_id"))
    with s.tx() as db:
        account_id, email = s.account_of(req.token)
        if _is_disposable(s, email):
            raise Problem(403, "starter_not_offered", "The starter credit is not offered for this email.")
        try:
            credits = books.claim_starter(db, account_id, computer, now)
        except books.Refused as refused:
            raise Problem(refused.status, refused.code, refused.message) from None
    return {"credits": credits, "ends_at": now + books.STARTER_DAYS * DAY}


def credits_charges(s: Service, req) -> dict:
    ids = req.query.get("request_id", [])
    if not ids or len(ids) > 100 or not all(ID_RE.fullmatch(i) for i in ids):
        raise Problem(400, "bad_field", "Ask with 1 to 100 request ids.")
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        return {"charges": books.charges_for(db, account_id, ids)}


def _tokens_of(messages) -> int:
    text = json.dumps(messages, separators=(",", ":"))
    return max(1, math.ceil(len(text) / 4))


def models_chat(s: Service, req) -> dict:
    """The models endpoint, called by the engine with a credits token. The stand-in's model is a fixed
    sentence: it answers only in automated tests."""
    now = s.now()
    body = req.body
    with s.tx() as db:
        if not req.token:
            raise Problem(401, "signed_out", "A credits token is needed.")
        row = db.execute("SELECT account_id, expires_at FROM credits_tokens WHERE token_hash = ?",
                         (_sha(req.token),)).fetchone()
        if row is None or row[1] <= now:
            raise Problem(401, "bad_credits_token", "This credits token is not valid.")
        account_id = row[0]
    model = s.models().get(body.get("model"))
    if model is None:
        raise Problem(404, "unknown_model", "That model is not offered.")
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages:
        raise Problem(400, "bad_field", "messages is a list.")
    max_out = body.get("max_tokens", model["max_output_tokens"])
    if not isinstance(max_out, int) or max_out <= 0:
        raise Problem(400, "bad_field", "max_tokens is a positive number.")
    max_out = min(max_out, model["max_output_tokens"])
    input_tokens = _tokens_of(messages)
    request_id = "req_" + secrets.token_urlsafe(16)
    with s.tx() as db:
        try:
            books.reserve(db, account_id, request_id, books.largest_cost(model, input_tokens, max_out),
                          bool(model.get("quick")), now)
        except books.Refused as refused:
            raise Problem(refused.status, refused.code, refused.message) from None
    # The model is called only after the reservation holds.
    answer = "This is the stand-in's model. It read your message."
    output_tokens = min(max_out, max(1, math.ceil(len(answer) / 4)))
    with s.tx() as db:
        db.execute("INSERT INTO model_calls (request_id, model, at) VALUES (?,?,?)", (request_id, model["name"], now))
        books.settle(db, request_id, model["name"], books.cost(model, input_tokens, output_tokens), now)
    req.extra_headers["X-Request-Id"] = request_id
    return {
        "id": request_id,
        "object": "chat.completion",
        "created": now,
        "model": model["name"],
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": input_tokens, "completion_tokens": output_tokens,
                  "total_tokens": input_tokens + output_tokens},
    }


# ---- published links ----


def _link_answer(s: Service, link_id: str, title: str, size: int, files: int, created: int, updated: int) -> dict:
    return {"id": link_id, "title": title, "url": f"{s.addresses['pages']}/{link_id}/", "size": size,
            "files": files, "created_at": created, "updated_at": updated}


def _store_files(db, link_id: str, files) -> int:
    db.execute("DELETE FROM link_files WHERE link_id = ?", (link_id,))
    for path, data in files:
        db.execute("INSERT INTO link_files (link_id, path, data) VALUES (?,?,?)", (link_id, path, data))
    return sum(len(d) for _, d in files)


def links_publish(s: Service, req) -> dict:
    now = s.now()
    title = _text(req.body, "title", 200)
    files = _files(req.body.get("files"))
    with s.tx() as db:
        account_id, email = s.account_of(req.token)
        count = db.execute("SELECT COUNT(*) FROM links WHERE account_id = ?", (account_id,)).fetchone()[0]
        if not s.is_pro(email, now) and count >= FREE_PUBLISHED_LINKS:
            raise Problem(403, "free_limit", "On Free you have 3 published links. Take one down, or get Pro.")
        link_id = secrets.token_urlsafe(12)
        size = _store_files(db, link_id, files)
        db.execute("INSERT INTO links (id, account_id, title, size, files, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                   (link_id, account_id, title, size, len(files), now, now))
    return _link_answer(s, link_id, title, size, len(files), now, now)


def _own_link(db, account_id: int, link_id: str):
    row = db.execute("SELECT title, created_at FROM links WHERE id = ? AND account_id = ?", (link_id, account_id)).fetchone()
    if row is None:
        raise Problem(404, "not_found", "No such link.")
    return row


def links_update(s: Service, req) -> dict:
    now = s.now()
    files = _files(req.body.get("files"))
    title = _text(req.body, "title", 200, required=False)
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        old_title, created = _own_link(db, account_id, req.args["id"])
        title = title or old_title
        size = _store_files(db, req.args["id"], files)
        db.execute("UPDATE links SET title = ?, size = ?, files = ?, updated_at = ? WHERE id = ?",
                   (title, size, len(files), now, req.args["id"]))
    return _link_answer(s, req.args["id"], title, size, len(files), created, now)


def links_delete(s: Service, req) -> dict:
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        _own_link(db, account_id, req.args["id"])
        db.execute("DELETE FROM link_files WHERE link_id = ?", (req.args["id"],))
        db.execute("DELETE FROM links WHERE id = ?", (req.args["id"],))
    return {"done": True}


def links_list(s: Service, req) -> dict:
    now = s.now()
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        links = [_link_answer(s, *r) for r in db.execute(
            "SELECT id, title, size, files, created_at, updated_at FROM links WHERE account_id = ? ORDER BY created_at",
            (account_id,)).fetchall()]
        live = [{"id": r[0], "title": r[1], "url": f"{s.addresses['live']}/{r[0]}/", "ends_at": r[2]}
                for r in db.execute(
                    "SELECT id, title, ends_at FROM live_links WHERE account_id = ? AND status = 'open' AND ends_at > ?",
                    (account_id, now)).fetchall()]
    return {"links": links, "live": live}


# ---- live links ----


def _slow_hash(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT["n"], r=SCRYPT["r"], p=SCRYPT["p"], dklen=32)


def live_open(s: Service, req) -> dict:
    now = s.now()
    hours, password = req.body.get("hours"), req.body.get("password")
    if type(hours) is not int or hours not in LIVE_HOURS:
        raise Problem(400, "bad_field", "hours is 1, 2, 4 or 8.")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise Problem(400, "bad_password", "A live link's password is 8 to 128 characters.")
    title = _text(req.body, "title", 200, required=False) or "Live link"
    salt = secrets.token_bytes(16)
    stored = "scrypt${n}${r}${p}$".format(**SCRYPT) + _b64(salt) + "$" + _b64(_slow_hash(password, salt))
    with s.tx() as db:
        account_id, email = s.account_of(req.token)
        open_now = db.execute("SELECT COUNT(*) FROM live_links WHERE account_id = ? AND status = 'open' AND ends_at > ?",
                              (account_id, now)).fetchone()[0]
        limit = PRO_LIVE_LINKS if s.is_pro(email, now) else FREE_LIVE_LINKS
        if open_now >= limit:
            raise Problem(403, "free_limit" if limit == FREE_LIVE_LINKS else "pro_limit",
                          "On Free one live link is open at a time. Stop it, or get Pro." if limit == FREE_LIVE_LINKS
                          else "25 live links are open at once. Stop one first.")
        link_id = secrets.token_urlsafe(12)
        ticket = "live_" + secrets.token_urlsafe(32)
        db.execute("INSERT INTO live_links (id, account_id, title, password, ticket_hash, opened_at, ends_at, status)"
                   " VALUES (?,?,?,?,?,?,?, 'open')",
                   (link_id, account_id, title, stored, _sha(ticket), now, now + hours * HOUR))
    return {"id": link_id, "url": f"{s.addresses['live']}/{link_id}/", "ticket": ticket, "ends_at": now + hours * HOUR}


def live_close(s: Service, req) -> dict:
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        row = db.execute("SELECT 1 FROM live_links WHERE id = ? AND account_id = ?", (req.args["id"], account_id)).fetchone()
        if row is None:
            raise Problem(404, "not_found", "No such live link.")
        db.execute("UPDATE live_links SET status = 'stopped' WHERE id = ?", (req.args["id"],))
    s.relay.close(req.args["id"])
    return {"done": True}


def _live_by_ticket(s: Service, req) -> str:
    now = s.now()
    with s.tx() as db:
        row = db.execute("SELECT status, ends_at, ticket_hash FROM live_links WHERE id = ?", (req.args["id"],)).fetchone()
    if row is None or not req.token or not hmac.compare_digest(row[2], _sha(req.token)):
        raise Problem(401, "bad_ticket", "That is not this live link's ticket.")
    if row[0] != "open" or row[1] <= now:
        s.relay.close(req.args["id"])
        raise Problem(410, f"live_{'ended' if row[0] == 'open' else row[0]}", "This live link has ended.")
    return req.args["id"]


def live_next(s: Service, req) -> dict | None:
    link_id = _live_by_ticket(s, req)
    try:
        wait = float(req.query.get("wait", ["0"])[0])
    except ValueError:
        wait = math.nan
    if not math.isfinite(wait) or not 0 <= wait <= LIVE_WAIT_MAX:
        raise Problem(400, "bad_field", f"wait is a number of seconds from 0 to {LIVE_WAIT_MAX}.")
    item = s.relay.next(link_id, wait)
    if item is None:
        _live_by_ticket(s, req)  # it may have closed while waiting
        return None
    return item


def live_answer(s: Service, req) -> dict:
    link_id = _live_by_ticket(s, req)
    body = req.body
    status = body.get("status")
    if not isinstance(status, int) or not 100 <= status <= 599 or not isinstance(body.get("request_id"), str):
        raise Problem(400, "bad_field", "An answer has a request id and a status.")
    headers = body.get("headers", {})
    if not isinstance(headers, dict) or len(headers) > 50 or not all(
            isinstance(k, str) and HEADER_NAME_RE.fullmatch(k) and isinstance(v, str) and len(v) <= 8192
            and not any(ord(c) < 32 and c != "\t" for c in v) for k, v in headers.items()):
        raise Problem(400, "bad_field", "headers is a map of header names to one-line values.")
    data = _unb64(body.get("body", ""), "body")
    if not s.relay.answer(link_id, body["request_id"], {"status": status, "headers": headers, "body": data}):
        raise Problem(404, "no_such_request", "No visitor of this live link waits under that request id.")
    return {"done": True}


# ---- the store ----


def _item_card(row) -> dict:
    return {"id": row[0], "maker_id": row[1], "kind": row[2], "name": row[3], "line": row[4],
            "reaches": json.loads(row[5]), "price": json.loads(row[6]), "checked": True}


_ITEM_COLS = "id, maker_id, kind, name, line, reaches, price"


def store_items(s: Service, req) -> dict:
    q = (req.query.get("q", [""])[0] or "")[:100].lower()
    kind = req.query.get("kind", [""])[0]
    with s.tx() as db:
        rows = db.execute(f"SELECT {_ITEM_COLS} FROM store_items WHERE status = 'in' ORDER BY decided_at").fetchall()
    items = [_item_card(r) for r in rows if (not kind or r[2] == kind) and (not q or q in (r[3] + " " + r[4]).lower())]
    return {"items": items}


def store_item(s: Service, req) -> dict:
    with s.tx() as db:
        row = db.execute(f"SELECT {_ITEM_COLS}, sha256 FROM store_items WHERE id = ? AND status = 'in'",
                         (req.args["id"],)).fetchone()
        if row is None:
            raise Problem(404, "not_found", "No such item.")
        maker = db.execute("SELECT name FROM makers WHERE id = ?", (row[1],)).fetchone()
    card = _item_card(row)
    card.update({"maker_name": maker[0] if maker else "", "sha256": row[7], "versions": [{"version": 1}]})
    return card


def store_package(s: Service, req) -> dict:
    # Signed now, as it is served, with the next serial: a computer keeps the highest serial it has seen
    # for each purpose, so a package signed when it was let in would be refused after a newer one.
    now = s.now()
    with s.tx() as db:
        row = db.execute("SELECT package, kind, sha256 FROM store_items WHERE id = ? AND status = 'in'",
                         (req.args["id"],)).fetchone()
        if row is None:
            raise Problem(404, "not_found", "No such item.")
        signed = s.signer.sign("store", s.next_serial("store"), now, now + STORE_TOKEN_LIFETIME,
                               {"item_id": req.args["id"], "kind": row[1], "sha256": row[2], "version": 1})
    return {"package": _b64(row[0]), "signed": signed}


def store_maker(s: Service, req) -> dict:
    with s.tx() as db:
        maker = db.execute("SELECT id, name, about FROM makers WHERE id = ?", (req.args["id"],)).fetchone()
        if maker is None:
            raise Problem(404, "not_found", "No such maker.")
        rows = db.execute(f"SELECT {_ITEM_COLS} FROM store_items WHERE maker_id = ? AND status = 'in'",
                          (maker[0],)).fetchall()
    return {"id": maker[0], "name": maker[1], "about": maker[2], "items": [_item_card(r) for r in rows]}


def store_report(s: Service, req) -> dict:
    now = s.now()
    item_id = req.body.get("item_id")
    if not isinstance(item_id, str) or not ID_RE.fullmatch(item_id):
        raise Problem(400, "bad_field", "item_id is an item's id.")
    reason = _text(req.body, "reason", 500)
    with s.tx() as db:
        if db.execute("SELECT COUNT(*) FROM report_asks WHERE address = ?", (req.address,)).fetchone()[0] >= REPORTS_PER_ADDRESS_HOUR:
            raise Problem(429, "too_many_reports", "Too many reports from here. Try again in an hour.")
        if db.execute("SELECT 1 FROM store_items WHERE id = ? AND status = 'in'", (item_id,)).fetchone() is None:
            raise Problem(404, "not_found", "No such item.")
        db.execute("INSERT INTO report_asks (address, at) VALUES (?,?)", (req.address, now))
        db.execute("INSERT INTO store_reports (item_id, reason, at) VALUES (?,?,?)", (item_id, reason, now))
    return {"done": True}


def _reaches(value) -> list[str]:
    if not isinstance(value, list) or len(value) > 20 or not all(
            isinstance(v, str) and 0 < len(v) <= 80 and not any(ord(c) < 32 for c in v) for v in value):
        raise Problem(400, "bad_field", "reaches is a list of at most 20 plain sentences.")
    return value


def _price(value) -> dict:
    if value == {"kind": "free"}:
        return value
    if isinstance(value, dict) and set(value) == {"kind", "url"} and value["kind"] == "maker_site" and \
            isinstance(value["url"], str) and value["url"].startswith("https://") and len(value["url"]) <= 300:
        return value
    raise Problem(400, "bad_field", "price is free, or sold on the maker's site with its https address.")


def store_submit(s: Service, req) -> dict:
    now, body = s.now(), req.body
    if body.get("kind") not in STORE_KINDS:
        raise Problem(400, "bad_field", "kind is one of " + ", ".join(STORE_KINDS) + ".")
    name, line = _text(body, "name", 80), _text(body, "line", 200)
    reaches, price = _reaches(body.get("reaches")), _price(body.get("price"))
    package = _unb64(body.get("package"), "package")
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        maker = db.execute("SELECT id FROM makers WHERE account_id = ?", (account_id,)).fetchone()
        maker_name = _text(body, "maker_name", 80, required=False)
        maker_about = _text(body, "maker_about", 500, required=False)
        if maker is None:
            if not maker_name:
                raise Problem(400, "bad_field", "A first submission names its maker.")
            maker_id = secrets.token_urlsafe(9)
            db.execute("INSERT INTO makers (id, account_id, name, about) VALUES (?,?,?,?)",
                       (maker_id, account_id, maker_name, maker_about or ""))
        else:
            maker_id = maker[0]
            waiting = db.execute("SELECT COUNT(*) FROM store_items WHERE maker_id = ? AND status = 'queued'",
                                 (maker_id,)).fetchone()[0]
            if waiting >= STORE_WAITING_MAX:
                raise Problem(409, "queue_full", "10 of your items already wait to be checked.")
        item_id = secrets.token_urlsafe(9)
        db.execute("INSERT INTO store_items (id, maker_id, kind, name, line, reaches, price, status, package, sha256,"
                   " created_at) VALUES (?,?,?,?,?,?,?, 'queued', ?,?,?)",
                   (item_id, maker_id, body["kind"], name, line, json.dumps(reaches), json.dumps(price), package,
                    hashlib.sha256(package).hexdigest(), now))
    return {"id": item_id, "status": "queued"}


def _reviewer(s: Service, req) -> None:
    if not req.token or not hmac.compare_digest(_sha(req.token), s.reviewer_hash):
        raise Problem(401, "not_reviewer", "Only the person who checks the store.")


def queue_list(s: Service, req) -> dict:
    _reviewer(s, req)
    with s.tx() as db:
        rows = db.execute("SELECT id, kind, name, line, reaches, sha256, LENGTH(package) FROM store_items"
                          " WHERE status = 'queued' ORDER BY created_at").fetchall()
    return {"queue": [{"id": r[0], "kind": r[1], "name": r[2], "line": r[3], "reaches": json.loads(r[4]),
                       "sha256": r[5], "size": r[6]} for r in rows]}


def queue_page(s: Service, req) -> str:
    items = queue_list(s, req)["queue"]
    rows = "".join(
        f"<li><b>{html.escape(i['name'])}</b> ({html.escape(i['kind'])}): {html.escape(i['line'])}<br>"
        f"It can: {html.escape('; '.join(i['reaches']) or 'reach nothing')}<br>"
        f"Fingerprint {html.escape(i['sha256'])}, {i['size']} bytes. Let it in, or turn it away, by its id "
        f"<code>{html.escape(i['id'])}</code>.</li>" for i in items)
    return ("<!doctype html><meta charset=utf-8><title>Things to check</title><h1>Things to check</h1>"
            f"<ul>{rows or '<li>Nothing waits.</li>'}</ul>")


def queue_admit(s: Service, req) -> dict:
    _reviewer(s, req)
    now = s.now()
    with s.tx() as db:
        row = db.execute("SELECT kind, sha256 FROM store_items WHERE id = ? AND status = 'queued'", (req.args["id"],)).fetchone()
        if row is None:
            raise Problem(404, "not_found", "Nothing waits under that id.")
        db.execute("UPDATE store_items SET status = 'in', decided_at = ? WHERE id = ?", (now, req.args["id"]))
    return {"done": True}


def queue_refuse(s: Service, req) -> dict:
    _reviewer(s, req)
    reason = _text(req.body, "reason", 500)
    with s.tx() as db:
        cur = db.execute("UPDATE store_items SET status = 'refused', refuse_reason = ?, decided_at = ?"
                         " WHERE id = ? AND status = 'queued'", (reason, s.now(), req.args["id"]))
        if cur.rowcount == 0:
            raise Problem(404, "not_found", "Nothing waits under that id.")
    return {"done": True}


# ---- sync and sharing ----


def _plugin_name(value) -> str:
    if not isinstance(value, str) or not PLUGIN_NAME_RE.fullmatch(value):
        raise Problem(400, "bad_field", "A plugin's name is lower-case letters, digits and -.")
    return value


def sync_list(s: Service, req) -> dict:
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        rows = db.execute("SELECT name, sha256, updated_at, LENGTH(package) FROM sync_plugins WHERE account_id = ?"
                          " ORDER BY name", (account_id,)).fetchall()
    return {"plugins": [{"name": r[0], "sha256": r[1], "updated_at": r[2], "size": r[3]} for r in rows]}


def sync_get(s: Service, req) -> dict:
    name = _plugin_name(req.args["name"])
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        row = db.execute("SELECT package, sha256, updated_at FROM sync_plugins WHERE account_id = ? AND name = ?",
                         (account_id, name)).fetchone()
    if row is None:
        raise Problem(404, "not_found", "No such plugin.")
    return {"name": name, "package": _b64(row[0]), "sha256": row[1], "updated_at": row[2]}


def sync_put(s: Service, req) -> dict:
    name = _plugin_name(req.args["name"])
    package = _unb64(req.body.get("package"), "package")
    now = s.now()
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        count, total = db.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(package)), 0) FROM sync_plugins"
                                  " WHERE account_id = ? AND name != ?", (account_id, name)).fetchone()
        if count >= SYNC_PLUGINS_MAX or total + len(package) > SYNC_TOTAL_MAX:
            raise Problem(409, "sync_full", "Your other computers hold 50 plugins or 100 MB at most. Remove one first.")
        digest = hashlib.sha256(package).hexdigest()
        db.execute("INSERT OR REPLACE INTO sync_plugins (account_id, name, package, sha256, updated_at) VALUES (?,?,?,?,?)",
                   (account_id, name, package, digest, now))
    return {"name": name, "sha256": digest, "updated_at": now}


def sync_delete(s: Service, req) -> dict:
    name = _plugin_name(req.args["name"])
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        db.execute("DELETE FROM sync_plugins WHERE account_id = ? AND name = ?", (account_id, name))
    return {"done": True}


def share_plugin(s: Service, req) -> dict:
    name = _plugin_name(req.body.get("name"))
    emails = req.body.get("emails")
    if not isinstance(emails, list) or not 1 <= len(emails) <= SHARE_EMAILS_MAX or not all(
            isinstance(e, str) and len(e) <= 254 and EMAIL_RE.fullmatch(e) for e in emails):
        raise Problem(400, "bad_field", f"emails is a list of 1 to {SHARE_EMAILS_MAX} email addresses.")
    now = s.now()
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        row = db.execute("SELECT package, sha256 FROM sync_plugins WHERE account_id = ? AND name = ?",
                         (account_id, name)).fetchone()
        if row is None:
            raise Problem(404, "not_found", "Sync the plugin first; only a synced plugin is shared.")
        recipients = sorted({e.lower() for e in emails})
        this_hour = db.execute("SELECT COUNT(*) FROM shares WHERE from_account = ? AND at > ?",
                               (account_id, now - HOUR)).fetchone()[0]
        if this_hour + len(recipients) > SHARES_PER_HOUR:
            raise Problem(429, "too_many_shares", "You can share with 50 people an hour. Try again later.")
        for email in recipients:
            waiting = db.execute("SELECT COUNT(*) FROM shares WHERE to_email = ? AND NOT (from_account = ? AND name = ?)",
                                 (email, account_id, name)).fetchone()[0]
            if waiting >= SHARES_WAITING_MAX:
                raise Problem(409, "recipient_full", "That person has 50 shared plugins waiting already.")
        for email in recipients:
            db.execute("DELETE FROM shares WHERE to_email = ? AND from_account = ? AND name = ?", (email, account_id, name))
            db.execute("INSERT INTO shares (id, from_account, to_email, name, package, sha256, at) VALUES (?,?,?,?,?,?,?)",
                       (secrets.token_urlsafe(9), account_id, email, name, row[0], row[1], now))
    # No email is sent: a person sees what was shared with them when signed in, so the service's sender
    # never carries a stranger's choice of words.
    return {"done": True}


def share_list(s: Service, req) -> dict:
    with s.tx() as db:
        _account_id, email = s.account_of(req.token)
        rows = db.execute("SELECT s.id, s.name, s.sha256, s.at, a.email FROM shares s JOIN accounts a"
                          " ON a.id = s.from_account WHERE s.to_email = ? ORDER BY s.at", (email,)).fetchall()
    return {"plugins": [{"id": r[0], "name": r[1], "sha256": r[2], "at": r[3], "from": r[4]} for r in rows]}


def share_get(s: Service, req) -> dict:
    with s.tx() as db:
        _account_id, email = s.account_of(req.token)
        row = db.execute("SELECT name, package, sha256 FROM shares WHERE id = ? AND to_email = ?",
                         (req.args["id"], email)).fetchone()
    if row is None:
        raise Problem(404, "not_found", "Nothing was shared with you under that id.")
    return {"id": req.args["id"], "name": row[0], "package": _b64(row[1]), "sha256": row[2]}


def share_delete(s: Service, req) -> dict:
    """The recipient takes a shared plugin off their list."""
    with s.tx() as db:
        _account_id, email = s.account_of(req.token)
        cur = db.execute("DELETE FROM shares WHERE id = ? AND to_email = ?", (req.args["id"], email))
    if cur.rowcount == 0:
        raise Problem(404, "not_found", "Nothing was shared with you under that id.")
    return {"done": True}


# ---- the broker's place ----


def broker_connect(s: Service, req) -> dict:
    app = req.body.get("app")
    if not isinstance(app, str) or not APP_NAME_RE.fullmatch(app):
        raise Problem(400, "bad_field", "app is an app's name.")
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        conn_id = secrets.token_urlsafe(12)
        db.execute("INSERT INTO broker_connections (id, account_id, app, status, at) VALUES (?,?,?, 'waiting', ?)",
                   (conn_id, account_id, app, s.now()))
    return {"sign_in_url": f"{s.addresses['service']}/broker/sign-in/{conn_id}"}


def broker_sign_in_page(s: Service, req) -> str:
    """The stand-in's place for a broker vendor's sign-in page: opening it is signing in."""
    with s.tx() as db:
        cur = db.execute("UPDATE broker_connections SET status = 'connected' WHERE id = ? AND status = 'waiting'",
                         (req.args["id"],))
    if cur.rowcount == 0:
        raise Problem(404, "not_found", "No such sign-in.")
    return "<!doctype html><meta charset=utf-8><title>Connected</title><p>Connected. You can close this page.</p>"


def broker_call(s: Service, req) -> dict:
    app, action = req.body.get("app"), req.body.get("action")
    if not isinstance(app, str) or not APP_NAME_RE.fullmatch(app) or not isinstance(action, str) or not APP_NAME_RE.fullmatch(action):
        raise Problem(400, "bad_field", "app and action are names.")
    payload = req.body.get("input", {})
    if not isinstance(payload, dict):
        raise Problem(400, "bad_field", "input is a map.")
    with s.tx() as db:
        account_id, _ = s.account_of(req.token)
        row = db.execute("SELECT 1 FROM broker_connections WHERE account_id = ? AND app = ? AND status = 'connected'",
                         (account_id, app)).fetchone()
    if row is None:
        raise Problem(409, "not_connected", "Connect this app first.")
    return {"result": {"app": app, "action": action, "done": True}}


# ---- notices ----


NOTICE_LIFE = 7 * 24 * 3600


def notices(s: Service, _req) -> dict:
    """The answer is always a signed notice (`v1.md`, "Signed answers"): the one the operator put in
    `notice.json`, or, when there is none, a notice naming no program with a serial one above the highest
    real one served, so a computer holding an older one is told it was withdrawn. Never `null`."""
    notice = s._input("notice.json", None)
    row = s.db.execute("SELECT last FROM serials WHERE purpose = 'notice'").fetchone()
    last = row[0] if row else 0
    if notice is None:
        body = {"programs_off": [], "lowest_version": None}
        now = s.now()
        return {"notice": s.signer.sign("notice", last + 1, now, now + NOTICE_LIFE, body)}
    serial = int(notice["serial"])
    s.db.execute("INSERT OR REPLACE INTO serials (purpose, last) VALUES ('notice', ?)", (max(last, serial),))
    body = {"programs_off": notice.get("programs_off", []), "lowest_version": notice.get("lowest_version")}
    signed = s.signer.sign("notice", serial, int(notice.get("issued_at", s.now())), int(notice["expires_at"]), body)
    return {"notice": signed}


# ======================================================================================
# Version 2: a maker's money (stage 8's plan, phase 7; ../contract/v2.md). The rules are books.py's;
# these calls only say who asks and carry the answer.
#
# Who: every maker call takes the account token, and the maker is the one whose account that token
# signs in. No call takes a maker id, so a maker reads and changes only its own. No answer carries the
# payout details (`account_ref`), not even to their maker, and the code is only ever in the email.
#
# No call here runs payouts: the real service pays on its own schedule, and the stand-in only when a
# test's harness runs the books' payout step on this folder's database file (tests/conftest.py), from
# the test's own process. The tests check that no served path pays and that this file never calls it.
# ======================================================================================

MAKER_SHARE_INPUT = "maker-share.json"  # the terms for makers, which the Owner sets; a test, here
_SALE_FIELDS = {"id", "type", "item_id", "amount_cents"}
_SALE_REFUND_FIELDS = {"id", "type", "refunds"}
_SALE_REFUND_TYPES = ("sale_refunded", "sale_chargeback")
_SOLD_PRICE_KINDS = ("maker_site",)


def _books_refused(refused: books.Refused) -> Exception:
    problem = Problem(refused.status, refused.code, refused.message)
    return _Commit(problem) if refused.keep else problem


def _maker_of(s: Service, db, token) -> tuple[str, str]:
    """The maker whose account this account token signs in, and that account's email."""
    account_id, email = s.account_of(token)
    row = db.execute("SELECT id FROM makers WHERE account_id = ?", (account_id,)).fetchone()
    if row is None:
        raise Problem(404, "not_a_maker", "This account has no maker page.")
    return row[0], email


def maker_earnings(s: Service, req) -> dict:
    now = s.now()
    with s.tx() as db:
        maker_id, _email = _maker_of(s, db, req.token)
        return books.earnings(db, maker_id, now)


def maker_payouts(s: Service, req) -> dict:
    with s.tx() as db:
        maker_id, _email = _maker_of(s, db, req.token)
        payouts = books.payouts_of(db, maker_id)
    return {"payouts": [{k: p[k] for k in ("id", "cents", "at", "sales")} for p in payouts]}


def maker_payout_details(s: Service, req) -> dict:
    now = s.now()
    try:
        with s.tx() as db:
            maker_id, email = _maker_of(s, db, req.token)
            try:
                request_id, code = books.ask_payout_details(db, maker_id, req.body.get("account_ref"), s.pepper,
                                                            now)
            except books.Refused as refused:
                raise _books_refused(refused) from None
    except _Commit as wrong:
        raise wrong.problem from None
    s.send_email(email, "Your code to change where Joyfillia pays you",
                 f"Your code is {code}. Entering it changes where Joyfillia pays you for your sales in the"
                 " store: your payout details. It lasts 10 minutes. If you did not ask for this, do not enter"
                 " it anywhere and do not read it to anyone: where you are paid stays as it is.")
    return {"request_id": request_id, "expires_in": books.DETAILS_CODE_LIFETIME}


def maker_payout_details_confirm(s: Service, req) -> dict:
    now = s.now()
    try:
        with s.tx() as db:
            maker_id, email = _maker_of(s, db, req.token)
            try:
                books.confirm_payout_details(db, maker_id, req.body.get("request_id"), req.body.get("code"),
                                             s.pepper, now)
            except books.Refused as refused:
                raise _books_refused(refused) from None
    except _Commit as wrong:
        raise wrong.problem from None
    s.send_email(email, "Where Joyfillia pays you was changed",
                 "Your payout details were changed just now. If this was not you, write to us at once.")
    return {"done": True}


def _maker_share(s: Service, amount: int) -> int:
    terms = s._input(MAKER_SHARE_INPUT, None)
    percent = terms.get("percent") if isinstance(terms, dict) and set(terms) == {"percent"} else None
    if type(percent) is not int or not 0 <= percent <= 100:
        raise Problem(503, "no_terms", "The terms for makers are not set, so no sale is counted.")
    return amount * percent // 100


def payments_callback_v2(s: Service, req) -> dict:
    """A sale of a store item, or its refund or chargeback, in the stand-in's test format (v2.md)."""
    now = _check_callback_signature(s, req)
    event = req.body
    kind = event.get("type")
    expected = _SALE_FIELDS if kind == "sale" else _SALE_REFUND_FIELDS if kind in _SALE_REFUND_TYPES else None
    if expected is None or set(event) != expected:
        raise Problem(400, "bad_event", "A sale names its id, item and amount; a refund its id and the sale.")
    try:
        with s.tx() as db:
            if kind == "sale":
                item_id = event["item_id"]
                row = isinstance(item_id, str) and db.execute(
                    "SELECT maker_id, price FROM store_items WHERE id = ? AND status = 'in'", (item_id,)).fetchone()
                if not row:
                    raise Problem(404, "no_such_item", "The store has no such item.")
                # Only an item with a price is sold; free (or any kind not known here) is not. Until
                # Joyfillia's own checkout adds its price kind (phase 8), that is version 1's `maker_site`.
                if json.loads(row[1]).get("kind") not in _SOLD_PRICE_KINDS:
                    raise Problem(409, "not_for_sale", "That item is not sold, so no sale of it is counted.")
                amount = event["amount_cents"]
                share = _maker_share(s, amount) if type(amount) is int and amount > 0 else amount
                counted = books.record_sale(db, event["id"], item_id, row[0], amount, share, now)
            else:
                counted = books.record_sale_refund(db, event["id"], event["refunds"], now)
    except books.Refused as refused:
        # Outside the transaction: a sale or refund refused keeps nothing, so `keep` has nothing to commit.
        raise Problem(refused.status, refused.code, refused.message) from None
    return {"counted": counted}


# ======================================================================================
# HTTP
# ======================================================================================

ROUTES = [
    ("POST", "/v1/account/code", account_code, False),
    ("POST", "/v1/account/sign-in", account_sign_in, False),
    ("GET", "/v1/account", account_get, False),
    ("POST", "/v1/account/sign-out", account_sign_out, False),
    ("POST", "/v1/account/delete", account_delete, False),
    ("POST", "/v1/pro/activate", pro_activate, False),
    ("POST", "/v1/pro/renew", pro_renew, False),
    ("POST", "/v1/pro/release", pro_release, False),
    ("POST", "/v1/pro/replace-code", pro_replace_code, False),
    ("GET", "/v1/credits/prices", credits_prices, False),
    ("POST", "/v1/credits/token", credits_token, False),
    ("POST", "/v1/credits/starter", credits_starter, False),
    ("GET", "/v1/credits/charges", credits_charges, False),
    ("POST", "/v1/models/chat/completions", models_chat, True),
    ("POST", "/v1/links/publish", links_publish, False),
    ("PUT", "/v1/links/{id}", links_update, False),
    ("DELETE", "/v1/links/{id}", links_delete, False),
    ("GET", "/v1/links", links_list, False),
    ("POST", "/v1/live/open", live_open, False),
    ("DELETE", "/v1/live/{id}", live_close, False),
    ("GET", "/v1/live/{id}/next", live_next, False),
    ("POST", "/v1/live/{id}/answer", live_answer, False),
    ("GET", "/v1/store/items", store_items, False),
    ("GET", "/v1/store/items/{id}", store_item, False),
    ("GET", "/v1/store/items/{id}/package", store_package, False),
    ("GET", "/v1/store/makers/{id}", store_maker, False),
    ("POST", "/v1/store/report", store_report, False),
    ("POST", "/v1/store/submit", store_submit, False),
    ("GET", "/v1/sync/plugins", sync_list, False),
    ("GET", "/v1/sync/plugins/{name}", sync_get, False),
    ("PUT", "/v1/sync/plugins/{name}", sync_put, False),
    ("DELETE", "/v1/sync/plugins/{name}", sync_delete, False),
    ("POST", "/v1/share/plugin", share_plugin, False),
    ("GET", "/v1/share/plugins", share_list, False),
    ("GET", "/v1/share/plugins/{id}", share_get, False),
    ("DELETE", "/v1/share/plugins/{id}", share_delete, False),
    ("POST", "/v1/broker/connect", broker_connect, False),
    ("POST", "/v1/broker/call", broker_call, False),
    ("GET", "/v1/notices", notices, False),
    ("POST", "/v1/payments/callback", payments_callback, True),
    ("GET", "/v1/queue", queue_list, True),
    ("POST", "/v1/queue/{id}/admit", queue_admit, True),
    ("POST", "/v1/queue/{id}/refuse", queue_refuse, True),
    ("GET", "/queue", queue_page, True),
    ("GET", "/broker/sign-in/{id}", broker_sign_in_page, True),
    # Version 2: a maker's money (stage 8, phase 7). No route runs payouts.
    ("GET", "/v2/maker/earnings", maker_earnings, False),
    ("GET", "/v2/maker/payouts", maker_payouts, False),
    ("POST", "/v2/maker/payout-details", maker_payout_details, False),
    ("POST", "/v2/maker/payout-details/confirm", maker_payout_details_confirm, False),
    ("POST", "/v2/payments/callback", payments_callback_v2, True),
]
BIG_BODIES = {links_publish, links_update, store_submit, sync_put, live_answer}


def _compile(template: str):
    pattern = re.sub(r"\{(\w+)\}", r"(?P<\1>[A-Za-z0-9_-]{1,64})", template)
    return re.compile(pattern)


COMPILED = [(m, _compile(t), t, f, no_version) for m, t, f, no_version in ROUTES]


class _Request:
    def __init__(self, handler, args, query, body, raw, token):
        self.args, self.query, self.body, self.raw, self.token = args, query, body, raw, token
        self.headers = handler.headers
        self.address = handler.client_address[0]
        self.extra_headers: dict[str, str] = {}


class _Base(BaseHTTPRequestHandler):
    server_version = "JoyfilliaStandIn"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args):  # the stand-in keeps no log of who asked what
        return

    def _send(self, status: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        if status >= 400:  # a refused request's body may be unread: never reuse the connection
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, data, extra=None):
        self._send(status, json.dumps(data).encode(), "application/json", extra)

    def _problem(self, p: Problem):
        self._json(p.status, {"error": {"code": p.code, "message": p.message, **p.extra}})

    def _read_body(self, limit: int) -> bytes:
        if self.headers.get("Transfer-Encoding"):
            raise Problem(411, "length_required", "Send the body with its length.")
        length = self.headers.get("Content-Length")
        if length is None:
            return b""
        try:
            n = int(length)
        except ValueError:
            raise Problem(400, "bad_length", "Content-Length is a number.") from None
        if n < 0 or n > limit:
            raise Problem(413, "too_large", "The request is too large.")
        return self.rfile.read(n)


class ServiceHandler(_Base):
    def _route(self):
        service: Service = self.server.service
        url = urlsplit(self.path)
        path = url.path
        try:
            for method, regex, template, func, exempt in COMPILED:
                match = regex.fullmatch(path)
                if not match:
                    continue
                if method != self.command:
                    continue
                if not exempt and template.startswith(("/v1/", "/v2/")):
                    version = self.headers.get("Joyfillia-Version", "")
                    if not VERSION_RE.fullmatch(version):
                        raise Problem(400, "version_missing", "Each call names the app's version.")
                raw = self._read_body(BODY_MAX if func in BIG_BODIES else SMALL_BODY_MAX)
                body = {}
                if method in ("POST", "PUT"):
                    if raw:
                        if not self.headers.get("Content-Type", "").startswith("application/json"):
                            raise Problem(415, "json_only", "The body is JSON.")
                        try:
                            body = json.loads(raw)
                        except ValueError:
                            raise Problem(400, "bad_json", "The body is not JSON.") from None
                        if not isinstance(body, dict):
                            raise Problem(400, "bad_json", "The body is a JSON object.")
                    key = f"{method} {template}"
                    if key in FIELDS:
                        required, optional = FIELDS[key]
                        unknown = set(body) - required - optional
                        if unknown:
                            raise Problem(400, "unknown_field", "The contract does not list a field that was sent.",
                                          {"fields": sorted(unknown)})
                        missing = required - set(body)
                        if missing:
                            raise Problem(400, "missing_field", "A field the contract needs is missing.",
                                          {"fields": sorted(missing)})
                auth = self.headers.get("Authorization", "")
                token = auth[7:].strip() if auth.startswith("Bearer ") else None
                service.prune()
                req = _Request(self, match.groupdict(), parse_qs(url.query), body, raw, token)
                result = func(service, req)
                if isinstance(result, str):
                    self._send(200, result.encode(), "text/html; charset=utf-8",
                               {"Content-Security-Policy": "default-src 'none'"})
                elif result is None:
                    self._send(204, b"", "application/json")
                else:
                    self._json(200, result, req.extra_headers)
                return
            known = any(regex.fullmatch(path) for _m, regex, *_ in COMPILED)
            raise Problem(405 if known else 404, "no_such_call" if not known else "bad_method",
                          "No such call." if not known else "That call does not take this method.")
        except Problem as p:
            self._problem(p)
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._problem(Problem(500, "service_error", "Something went wrong on the service."))

    do_GET = do_POST = do_PUT = do_DELETE = _route


CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".json": "application/json",
    ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8", ".svg": "image/svg+xml",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
    ".ico": "image/x-icon", ".pdf": "application/pdf", ".woff2": "font/woff2", ".woff": "font/woff",
}


class PagesHandler(_Base):
    """Published copies: files only, on an address of their own."""

    def do_GET(self):
        service: Service = self.server.service
        path = unquote(urlsplit(self.path).path)
        parts = path.lstrip("/").split("/", 1)
        link_id = parts[0]
        rest = parts[1] if len(parts) > 1 else ""
        if not rest or rest.endswith("/"):
            rest += "index.html"
        with service.tx() as db:
            row = db.execute("SELECT data FROM link_files WHERE link_id = ? AND path = ?", (link_id, rest)).fetchone()
        if row is None:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        ext = "." + rest.rsplit(".", 1)[-1].lower() if "." in rest else ""
        self._send(200, row[0], CONTENT_TYPES.get(ext, "application/octet-stream"))

    do_HEAD = do_GET


HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
       "transfer-encoding", "upgrade", "host", "authorization", "content-length"}


class LiveHandler(_Base):
    """A live link's visitors. The password is checked here, against a slow salted hash, before any
    request is passed to the computer; five wrong tries close the link."""

    def _visit(self):
        service: Service = self.server.service
        url = urlsplit(self.path)
        parts = url.path.lstrip("/").split("/", 1)
        link_id = parts[0]
        now = service.now()
        with service.tx() as db:
            row = db.execute("SELECT password, status, ends_at FROM live_links WHERE id = ?", (link_id,)).fetchone()
        if row is None or row[1] != "open" or row[2] <= now:
            self._send(410, b"This live link has ended.", "text/plain; charset=utf-8")
            return
        if not self._password_ok(service, link_id, row[0]):
            return
        try:
            raw = self._read_body(10 * 1024 * 1024)
        except Problem as p:
            self._problem(p)
            return
        request = {
            "request_id": secrets.token_urlsafe(12),
            "method": self.command,
            "path": "/" + (parts[1] if len(parts) > 1 else "") + (f"?{url.query}" if url.query else ""),
            "headers": {k: v for k, v in self.headers.items() if k.lower() not in HOP},
            "body": _b64(raw),
        }
        answer = service.relay.ask(link_id, request)
        if answer is None:
            self._send(504, b"The computer did not answer.", "text/plain; charset=utf-8")
            return
        headers = {k: v for k, v in answer["headers"].items() if k.lower() not in HOP and k.lower() != "content-type"}
        self._send(answer["status"], answer["body"], answer["headers"].get("Content-Type", "application/octet-stream"),
                   headers)

    def _password_ok(self, service: Service, link_id: str, stored: str) -> bool:
        auth = self.headers.get("Authorization", "")
        given = None
        if auth.startswith("Basic "):
            try:
                given = base64.b64decode(auth[6:], validate=True).decode("utf-8").split(":", 1)[1]
            except (ValueError, IndexError, UnicodeDecodeError):
                given = None
        if given is None:
            self._send(401, b"This live link needs its password.", "text/plain; charset=utf-8",
                       {"WWW-Authenticate": 'Basic realm="Joyfillia live link", charset="UTF-8"'})
            return False
        _scheme, n, r, p, salt, digest = stored.split("$")
        got = hashlib.scrypt(given.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        if hmac.compare_digest(got, base64.b64decode(digest)):
            return True
        with service.tx() as db:
            db.execute("UPDATE live_links SET wrong_tries = wrong_tries + 1 WHERE id = ?", (link_id,))
            tries = db.execute("SELECT wrong_tries FROM live_links WHERE id = ?", (link_id,)).fetchone()[0]
            if tries >= LIVE_WRONG_TRIES:
                db.execute("UPDATE live_links SET status = 'closed' WHERE id = ?", (link_id,))
        if tries >= LIVE_WRONG_TRIES:
            service.relay.close(link_id)
            self._send(410, b"Too many wrong passwords. This live link is closed.", "text/plain; charset=utf-8")
        else:
            self._send(401, b"That password is not right.", "text/plain; charset=utf-8",
                       {"WWW-Authenticate": 'Basic realm="Joyfillia live link", charset="UTF-8"'})
        return False

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = _visit


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return  # a caller that went away
        super().handle_error(request, client_address)


def _listen(service: Service, handler) -> ThreadingHTTPServer:
    server = _Server((HOST, 0), handler)
    server.daemon_threads = True
    server.service = service
    return server


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="The stand-in for Joyfillia's online service, on 127.0.0.1 only.")
    parser.add_argument("--data", required=True, type=Path, help="an empty folder for this run")
    args = parser.parse_args(argv)
    args.data.mkdir(parents=True, exist_ok=True)
    service = Service(args.data)
    servers = {"service": _listen(service, ServiceHandler), "pages": _listen(service, PagesHandler),
               "live": _listen(service, LiveHandler)}
    service.addresses = {k: f"http://{HOST}:{srv.server_address[1]}" for k, srv in servers.items()}
    (args.data / "addresses.json").write_text(json.dumps(service.addresses), encoding="utf-8")
    threads = [threading.Thread(target=srv.serve_forever, daemon=True) for srv in servers.values()]
    for t in threads:
        t.start()
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    print("ready", flush=True)
    stop.wait()
    with service.lock:  # no request is half-written; the daemon threads end with the process
        service.db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
