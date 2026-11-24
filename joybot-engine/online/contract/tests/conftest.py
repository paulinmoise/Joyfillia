"""Runs the contract tests against an address.

By default each test starts the stand-in (`../../standin/server.py`) on a free port of 127.0.0.1, with
an empty database in its own temporary folder, and stops it after. To run the same tests against a
copy of the real service, name its address in `JOYFILLIA_CONTRACT_URL` and a harness file in
`JOYFILLIA_CONTRACT_HARNESS`: a Python file with a class `Harness(url)` that gives what only a test
may do (the methods of `StandInHarness` below). Nothing here prints the environment.

Version 2 (`../v2.md`) adds two such methods. `hold()` holds the service's clock where it is, so a rule is
tested with the clock held (`advance` then moves it by exactly that much). `run_payouts()`: the payouts
the service would make now.
For the stand-in it runs the books' payout step on the stand-in's database file from this test process;
it is not a call of the service, so no request to any address can make a payout happen.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import importlib.util
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import pytest

STANDIN = Path(__file__).resolve().parents[2] / "standin" / "server.py"
STANDIN_BOOKS = STANDIN.parent / "books.py"
CONTRACT = Path(__file__).resolve().parents[1] / "v1.md"
APP_VERSION = "1.0.0-test.1"


class Answer:
    def __init__(self, status: int, headers: dict, raw: bytes):
        self.status, self.headers, self.raw = status, headers, raw
        try:
            self.json = json.loads(raw) if raw else None
        except ValueError:
            self.json = None

    @property
    def error(self) -> str | None:
        return (self.json or {}).get("error", {}).get("code") if isinstance(self.json, dict) else None

    def __repr__(self) -> str:  # what a failed assert shows: the status and the error code, nothing more
        return f"<Answer {self.status} {self.error or ''}>"


def request(base: str, method: str, path: str, body=None, *, token: str | None = None,
            headers: dict | None = None, version: str | None = APP_VERSION, raw: bytes | None = None,
            timeout: float = 30) -> Answer:
    url = urlsplit(base)
    conn_cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(url.hostname, url.port, timeout=timeout)
    sent = dict(headers or {})
    if version:
        sent["Joyfillia-Version"] = version
    if token:
        sent["Authorization"] = f"Bearer {token}"
    data = raw
    if body is not None:
        data = json.dumps(body).encode()
        sent.setdefault("Content-Type", "application/json")
    if data is not None:
        sent["Content-Length"] = str(len(data))
    try:
        conn.request(method, path, body=data, headers=sent)
        resp = conn.getresponse()
        return Answer(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    finally:
        conn.close()


class StandInHarness:
    """What only a test may do, for the stand-in: its files in its own temporary folder."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.inputs = folder / "test-input"
        self.addresses = json.loads((folder / "addresses.json").read_text(encoding="utf-8"))
        self.url = self.addresses["service"]
        self._offset = 0.0
        self._held: int | None = None

    # email
    def outbox(self) -> list[dict]:
        text = (self.folder / "outbox.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    # the clock
    def advance(self, seconds: float) -> None:
        self.inputs.mkdir(exist_ok=True)
        if self._held is not None:
            self._held += int(seconds)
            clock = {"at": self._held}
        else:
            self._offset += seconds
            clock = {"offset": self._offset}
        (self.inputs / "clock.json").write_text(json.dumps(clock), encoding="utf-8")

    def hold(self) -> None:
        """Hold the service's clock at this moment: from now on only `advance` moves it."""
        self._held = self.now()
        self.inputs.mkdir(exist_ok=True)
        (self.inputs / "clock.json").write_text(json.dumps({"at": self._held}), encoding="utf-8")

    def now(self) -> int:
        if self._held is not None:
            return self._held
        return int(time.time() + self._offset)

    # what the service is set up with
    def set_input(self, name: str, value) -> None:
        self.inputs.mkdir(exist_ok=True)
        (self.inputs / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")

    def public_keys(self) -> dict:
        return json.loads((self.folder / "public-keys.json").read_text(encoding="utf-8"))

    def reviewer_token(self) -> str:
        return (self.folder / "reviewer-token").read_text(encoding="utf-8").strip()

    # payments: a callback as the payment company would sign it
    def signed_callback(self, event: dict) -> tuple[bytes, dict]:
        secret = (self.folder / "callback-secret").read_text(encoding="utf-8").strip()
        raw = json.dumps(event).encode()
        stamp = self.now()
        mac = hmac.new(secret.encode(), f"{stamp}.".encode() + raw, hashlib.sha256).hexdigest()
        return raw, {"Joyfillia-Signature": f"t={stamp},v1={mac}", "Content-Type": "application/json"}

    # what the service holds
    def stored_text(self) -> str:
        """Every value in the service's database, as text, for searching."""
        db = sqlite3.connect((self.folder / "standin.sqlite3").as_uri() + "?mode=ro", uri=True)
        try:
            out = []
            for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'"):
                for row in db.execute(f'SELECT * FROM "{table}"'):
                    for value in row:
                        if isinstance(value, bytes):
                            out.append(value.decode("latin-1"))
                        elif value is not None:
                            out.append(str(value))
            return "\n".join(out)
        finally:
            db.close()

    # payouts (version 2): what only a test may do; never a call of the service
    def run_payouts(self) -> list[dict]:
        """The payouts the stand-in makes now, by its clock: the books' payout step, on its database file."""
        spec = importlib.util.spec_from_file_location("standin_books_harness", STANDIN_BOOKS)
        books = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(books)
        db = sqlite3.connect(str(self.folder / "standin.sqlite3"), timeout=30, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE")  # the same lock the stand-in takes for each of its own steps
            try:
                made = books.run_payouts(db, self.now())
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")
            return made
        finally:
            db.close()

    def model_calls(self) -> int:
        db = sqlite3.connect((self.folder / "standin.sqlite3").as_uri() + "?mode=ro", uri=True)
        try:
            return db.execute("SELECT COUNT(*) FROM model_calls").fetchone()[0]
        finally:
            db.close()


class Service:
    """The service under test, and the harness for what only a test may do."""

    def __init__(self, harness):
        self.harness = harness
        self.url = harness.url

    def call(self, method: str, path: str, body=None, **kw) -> Answer:
        return request(self.url, method, path, body, **kw)

    def at(self, address: str, method: str, path: str, **kw) -> Answer:
        return request(address, method, path, version=None, **kw)

    # helpers the tests share
    def code_for(self, email: str) -> str:
        for mail in reversed(self.harness.outbox()):
            if mail["to"] == email:
                found = re.search(r"\b(\d{8})\b", mail["body"])
                if found:
                    return found.group(1)
        raise AssertionError("no code was sent to that email")

    def sign_in(self, email: str, computer_id: str = "computer-one-0000001") -> str:
        asked = self.call("POST", "/v1/account/code", {"email": email})
        assert asked.status == 200, asked
        signed = self.call("POST", "/v1/account/sign-in", {
            "request_id": asked.json["request_id"], "code": self.code_for(email), "computer_id": computer_id})
        assert signed.status == 200, signed
        return signed.json["account_token"]

    def pay(self, event: dict) -> Answer:
        raw, headers = self.harness.signed_callback(event)
        return request(self.url, "POST", "/v1/payments/callback", raw=raw, headers=headers, version=None)

    def pro_code_for(self, email: str) -> str:
        for mail in reversed(self.harness.outbox()):
            if mail["to"] == email:
                found = re.search(r"\b(JF(?:-[A-Z2-7]{4}){4})\b", mail["body"])
                if found:
                    return found.group(1)
        raise AssertionError("no Pro code was sent to that email")


def _start_standin(folder: Path):
    proc = subprocess.Popen(
        [sys.executable, str(STANDIN), "--data", str(folder)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        env={k: v for k, v in os.environ.items() if k in ("PATH", "SYSTEMROOT", "PYTHONPATH", "TEMP", "TMP")},
    )
    line = proc.stdout.readline()
    if line.strip() != "ready":
        proc.kill()
        _out, err = proc.communicate(timeout=10)
        raise RuntimeError("the stand-in did not start: " + err[-2000:])
    return proc


def _stop_standin(proc) -> str:
    proc.terminate()
    try:
        _out, err = proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        _out, err = proc.communicate(timeout=10)
    return err or ""


@pytest.fixture
def service(tmp_path: Path):
    url = os.environ.get("JOYFILLIA_CONTRACT_URL")
    if url:
        harness_file = os.environ.get("JOYFILLIA_CONTRACT_HARNESS")
        if not harness_file:
            pytest.exit("JOYFILLIA_CONTRACT_URL needs JOYFILLIA_CONTRACT_HARNESS: a file with class Harness(url).")
        spec = importlib.util.spec_from_file_location("contract_harness", harness_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield Service(module.Harness(url))
        return
    folder = tmp_path / "standin"
    folder.mkdir()
    proc = _start_standin(folder)
    try:
        yield Service(StandInHarness(folder))
    finally:
        err = _stop_standin(proc)
        # A crash inside the stand-in is a failure even when the answer looked right.
        assert "Traceback" not in err, "the stand-in failed inside:\n" + err[-4000:]


def contract_fields() -> dict:
    """The fields of each call, from the written contract's machine-readable block."""
    text = CONTRACT.read_text(encoding="utf-8")
    block = re.search(r"<!-- fields:start -->\s*```json\n(.*?)\n```\s*<!-- fields:end -->", text, re.DOTALL)
    assert block, "v1.md has no fields block"
    return json.loads(block.group(1))


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")
