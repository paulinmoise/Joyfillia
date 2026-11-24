"""Every call the add-on makes to Joyfillia's online service, in one module (stage 7, phase 2, brief 078).

The screens never call the service; they call the add-on's doors, and the doors call this. The written
contract is `joybot-engine/online/contract/v1.md`; this module keeps a copy of its list of fields
(`FIELDS`), a test holds the copy equal to the contract, and a body is checked against it before
anything is sent. So nothing leaves that the contract does not list. One call is not this module's: a
turn on credits (`/v1/models/…`) is made by the engine itself (design, part 3).

**What the app hands at spawn**, from its install stamp (`apps/desktop/electron/backend-env.ts`, marked):

- `JOYFILLIA_RELEASE`: `1` for a release build, `0` for any other. Anything else, or nothing, cannot be
  read, and every call refuses.
- `JOYFILLIA_SERVICE_URL`: the service's address. A release takes only an `https` address with a host
  name that is not this computer's, so a release never reaches the stand-in. Any other build takes only
  this computer's own address, `http(s)://127.0.0.1` or `http(s)://[::1]`, with a port: that is how the
  stand-in is reached. Never a user, a path, a query or a fragment.
- `JOYFILLIA_PUBLIC_KEYS`: the public keys by purpose, in `signing.py`'s shape. `signing.py` takes it
  from `handed_keys_text()`, never from the environment itself, so the rule below is written once here.
- `JOYFILLIA_APP_VERSION`: the app's version, carried by every call (the contract's `Joyfillia-Version`).
  A release without one that can be read is off; any other build without one says `0.0.0-dev`.

**Where they came from.** The engine loads the data folder's `.env` over its environment
(`hermes_cli/env_loader.py:652-659`), and its loader has other layers too: `.op.env`, a `.env` beside the
engine's install, the administrator's `.env`, and the secret sources `config.yaml` names. When any of
them names one of the four values, every call refuses with a sentence that says which and where (the
design's threat row "A program that writes the data folder"). The data folder's `.env` is read at each
call by the engine's own reader (launch and active folder), so a line written after start counts at
once; the other layers are asked of the engine's loader (`launch_dotenv_keys`, `managed_dotenv_keys`,
`source_supplied_names`). Anything that cannot be read or asked counts as naming them.

**For the phases that call it (3c, 9 to 14):**

- `Client()` has one method per call of the contract the add-on makes (`CALLS`), named after it. Each
  returns the service's JSON answer as a dict (`None` for `204`), or raises `Problem`.
- `Problem.code` is the service's error code (`two_computers`, `free_limit`, …) or one of this module's:
  `env`, `release`, `version`, `address` (the values handed), `not_in_contract` (refused before sending:
  a field, path part, token or query the contract does not allow), `too_large`, `unreachable` (no answer
  in time), `unreadable` (an answer that is not the contract's). `str(problem)` is the add-on's own
  sentence, never the service's; `problem.extra` keeps what the service added for the screen
  (`computers`, `next_move_at`, `fields`): only the names the contract gives for that error, each of
  its type and length; anything else the service sends is dropped. `certificate`: the service's
  certificate did not pass.
- One deadline per call (`TIMEOUT_S`, or the client's `timeout`), from connecting to the last byte; an
  answer is read up to `MAX_SMALL_ANSWER`, `MAX_ANSWER` for the calls that return a package, and
  `MAX_ERROR_ANSWER` for an error. The address the socket really connected to is checked before
  anything is sent: in a release, never this computer or a private network, whatever the name resolved to.
- `computer_id(store)` is this computer's random id, made once and kept in the store's `settings`.
- `handed()` reads the four values with every check; `/online` shows its answer.
- `page(name)` is the address of one of the service's own pages (`PAGES`: `pro`), for a screen to open
  in the person's browser; None when the service is off.
- `handed_keys_text()` is the keys' text after the same check of where the values came from, or `None`
  when none were handed. It needs no flag and no address: a Pro token is checked without a connection.
  A refusal is `Problem("env")`, with `extra` `{"name", "where"}` when a layer named one of the four.
- Tokens are passed in by the caller and never written down here. Pro tokens and other signed things are
  passed through as the service sent them: `signing.py` checks them, not this module.

**The account (phase 9).** `Account(client, vault, store)` signs in with a code sent by email, shows the
account, signs out (here, or everywhere) and deletes it. The account's token is kept only in the Vault,
by the interface below (`AccountVault`, `account_vault()`), never in the store, a log, a file or an answer.
The phases that call the service as the account (10, 12, 14b) use `Account.call(work)`: `work(client,
token)` is one `Client` call made with the account token; only a `401 signed_out` for a request that
carried that token forgets it (`Problem.sent_with`, a fingerprint), and only while it is still the one
kept. A credits token or a live ticket has its own path, never `Account.call`. No door returns the token.

**Credits (phase 12).** The engine makes a turn on credits itself, to a provider entry in its settings
(`providers.joyfillia-credits`, `CREDITS_PROVIDER`) whose address is the handed service address and
`/v1/models`, and whose key is read from `JOYFILLIA_CREDITS_TOKEN` (`CREDITS_TOKEN_ENV`). `load_credits(home,
store)`, at each Agent's start, writes that entry (`keep_credits_entry`: anything else in it is put back,
and any other place in the settings that points at the token loses that pointer), then asks for a credits
token through `Account.call` and offers it to stage 5's secret source (`CreditsSource`, `credits_source()`),
never to `.env` or `config.yaml`. Signing out withdraws it. `credits_state(account)` is what Your account
and the model picker show: "Not available yet" until the service lists models on credits, then the balance
and each model's credits per usual turn. `is_credits_address(base_url)` and `fetch_credits_charges(store,
ids)` are what `books.py`'s wrapper asks; the price rule itself is `books.py`'s.

Stated plainly (the design): this defends against the network and the service, and against a writer of
`.env`; it does not defend against a program that can write the add-on itself.
"""

from __future__ import annotations

import hashlib
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import threading
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import quote, urlencode

RELEASE_ENV = "JOYFILLIA_RELEASE"
URL_ENV = "JOYFILLIA_SERVICE_URL"
KEYS_ENV = "JOYFILLIA_PUBLIC_KEYS"
VERSION_ENV = "JOYFILLIA_APP_VERSION"
HANDED = (RELEASE_ENV, URL_ENV, KEYS_ENV, VERSION_ENV)
DEVELOPMENT_VERSION = "0.0.0-dev"

TIMEOUT_S = 15.0
"""How long a whole call may take, from connecting to the last byte read: one deadline, so a service
that drips its answer cannot hold a door longer than this."""
LIVE_WAIT_EXTRA_S = 10.0
"""A live link's `next` waits up to 25 seconds at the service; the client waits that and this much more."""
MAX_ANSWER = 40 * 1024 * 1024
"""Largest answer read for a call that returns a package (or a live visitor's request), in bytes: a
synced plugin's 25 MB in base64, and room for the rest."""
MAX_SMALL_ANSWER = 256 * 1024
"""Largest answer read for every other call: a list of store items or links fits; a page of text does not."""
MAX_ERROR_ANSWER = 16 * 1024
"""Largest error answer read, whatever the call."""
_LARGE_ANSWERS = frozenset({"GET /v1/store/items/{id}/package", "GET /v1/sync/plugins/{name}",
                            "GET /v1/share/plugins/{id}", "GET /v1/live/{id}/next"})
_READ_CHUNK = 64 * 1024
MAX_SMALL_BODY = 64 * 1024
MAX_LARGE_BODY = 36 * 1024 * 1024
_LARGE_BODIES = frozenset({"POST /v1/links/publish", "PUT /v1/links/{id}", "POST /v1/store/submit",
                           "PUT /v1/sync/plugins/{name}", "POST /v1/live/{id}/answer"})

COMPUTER_ID_KEY = "online.computer_id"

# ── the contract ─────────────────────────────────────────────────────────────

CALLS = (
    "POST /v1/account/code", "POST /v1/account/sign-in", "GET /v1/account", "POST /v1/account/sign-out",
    "POST /v1/account/delete",
    "POST /v1/pro/activate", "POST /v1/pro/renew", "POST /v1/pro/release",
    "GET /v1/credits/prices", "POST /v1/credits/token", "POST /v1/credits/starter", "GET /v1/credits/charges",
    "POST /v1/links/publish", "PUT /v1/links/{id}", "DELETE /v1/links/{id}", "GET /v1/links",
    "POST /v1/live/open", "DELETE /v1/live/{id}", "GET /v1/live/{id}/next", "POST /v1/live/{id}/answer",
    "GET /v1/store/items", "GET /v1/store/items/{id}", "GET /v1/store/items/{id}/package",
    "GET /v1/store/makers/{id}", "POST /v1/store/report", "POST /v1/store/submit",
    "GET /v1/sync/plugins", "GET /v1/sync/plugins/{name}", "PUT /v1/sync/plugins/{name}",
    "DELETE /v1/sync/plugins/{name}",
    "POST /v1/share/plugin", "GET /v1/share/plugins", "GET /v1/share/plugins/{id}", "DELETE /v1/share/plugins/{id}",
    "POST /v1/broker/connect", "POST /v1/broker/call",
    "GET /v1/notices",
)
"""Every call of the contract the add-on makes. Not the models endpoint (the engine's), the payment
callback (the payment company's), `replace-code` (the website's) or the queue (the reviewer's)."""

FIELDS: dict[str, dict[str, list[str]]] = {
    "POST /v1/account/code": {"required": ["email"], "optional": ["computer_name"]},
    "POST /v1/account/sign-in": {"required": ["request_id", "code", "computer_id"], "optional": []},
    "POST /v1/account/sign-out": {"required": [], "optional": ["everywhere"]},
    "POST /v1/account/delete": {"required": ["request_id", "code"], "optional": []},
    "POST /v1/pro/activate": {"required": ["computer_id", "computer_name"], "optional": ["code", "move"]},
    "POST /v1/pro/renew": {"required": ["pro_token", "computer_id"], "optional": []},
    "POST /v1/pro/release": {"required": ["computer_id"], "optional": ["pro_token"]},
    "POST /v1/credits/token": {"required": ["computer_id"], "optional": []},
    "POST /v1/credits/starter": {"required": ["computer_id"], "optional": []},
    "POST /v1/links/publish": {"required": ["title", "files"], "optional": []},
    "PUT /v1/links/{id}": {"required": ["files"], "optional": ["title"]},
    "POST /v1/live/open": {"required": ["hours", "password"], "optional": ["title"]},
    "POST /v1/live/{id}/answer": {"required": ["request_id", "status"], "optional": ["headers", "body"]},
    "POST /v1/store/report": {"required": ["item_id", "reason"], "optional": []},
    "POST /v1/store/submit": {"required": ["kind", "name", "line", "reaches", "price", "package"],
                              "optional": ["maker_name", "maker_about"]},
    "PUT /v1/sync/plugins/{name}": {"required": ["package"], "optional": []},
    "POST /v1/share/plugin": {"required": ["name", "emails"], "optional": []},
    "POST /v1/broker/connect": {"required": ["app"], "optional": []},
    "POST /v1/broker/call": {"required": ["app", "action"], "optional": ["input"]},
}
"""The contract's list of body fields (`v1.md`, the fields block), for the calls the add-on makes. A call
not in it takes no body."""

QUERIES: dict[str, frozenset[str]] = {
    "GET /v1/credits/charges": frozenset({"request_id"}),
    "GET /v1/live/{id}/next": frozenset({"wait"}),
    "GET /v1/store/items": frozenset({"q", "kind"}),
}

_PATH_PARTS = {"id": re.compile(r"[A-Za-z0-9_-]{1,128}"), "name": re.compile(r"[a-z0-9-]{1,64}")}
_TOKEN = re.compile(r"[A-Za-z0-9._~+/=-]{1,1024}")
_ERROR_CODE = re.compile(r"[a-z][a-z_]{0,39}")
_COMPUTER_ID = re.compile(r"[A-Za-z0-9_-]{16,64}")
_VERSION = re.compile(r"\d{1,4}\.\d{1,4}\.\d{1,6}(?:[-+][0-9A-Za-z.-]{1,30})?")
_URL = re.compile(r"(https?)://(\[::1\]|[A-Za-z0-9.-]{1,253})(?::(\d{1,5}))?/?")
_HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_THIS_COMPUTER = frozenset({"127.0.0.1", "[::1]"})

# ── the add-on's own sentences ───────────────────────────────────────────────

FLAG_UNREADABLE = "This copy of Joyfillia was not told whether it is a release, so its online service is off."
VERSION_UNREADABLE = "This copy of Joyfillia was not told its own version, so its online service is off."
NO_ADDRESS = "This copy of Joyfillia has no address for its online service, so the online service is off."
ADDRESS_UNREADABLE = "The address this copy of Joyfillia was given for its online service cannot be read, so the online service is off."
RELEASE_ONLY_ITS_OWN = "A release of Joyfillia reaches only its own online service, so the address it was given is refused."
TEST_ONLY_THIS_COMPUTER = "A test copy of Joyfillia reaches only a service on this computer, so the address it was given is refused."
ENV_UNREADABLE = ("Joyfillia cannot tell where the values for its online service came from ({where}), so the online"
                  " service is off until that can be read.")
NOT_IN_CONTRACT = "Joyfillia did not send this, because it is not what its online service takes."
TOO_LARGE = "This is too large to send to Joyfillia's online service."
UNREACHABLE = "Joyfillia's online service did not answer. Check the connection and try again."
UNREADABLE = "Joyfillia's online service gave an answer Joyfillia cannot read, so nothing was done."
CERTIFICATE = ("Joyfillia could not check that this is its own online service (its certificate did not pass), so"
               " nothing was sent.")
REFUSED = "Joyfillia's online service refused this."

WHERE_DATA_FOLDER_ENV = "the data folder's .env file"
WHERE_ENGINE_ENV = "an .env file the engine loads"
WHERE_MANAGED_ENV = "the administrator's .env file"
WHERE_SECRET_SOURCE = "a secret source the engine reads"

_SENTENCES = {
    "wrong_code": "That code is not the one we sent. Check it and try again.",
    "code_expired": "That code has ended. Ask for a new one.",
    "code_locked": "That code was tried too many times. Ask for a new one.",
    "too_many_codes": "Too many codes were asked for. Try again in an hour.",
    "too_many_tries": "Too many wrong codes today. Try again tomorrow.",
    "signed_out": "You are signed out. Sign in again.",
    "wrong_account": "That code was sent to another email. Ask for a new one.",
    "two_computers": "Pro is on two computers already. Move it here, or remove one first.",
    "move_too_soon": "Pro was moved less than 7 days ago, so it cannot move again yet.",
    "bad_pro_token": "This computer's Pro could not be checked by the service.",
    "not_pro": "This account has no Pro.",
    "pro_ended": "This Pro has ended.",
    "unknown_code": "That Pro code is not one we know. Check it and try again.",
    "free_limit": "You have reached Free's limit for this. Get Pro for more.",
    "pro_limit": "You have reached Pro's limit for this.",
    "balance_low": "There are not enough credits left for this.",
    "daily_cap": "Today's credits limit is reached. It resets tomorrow.",
    "starter_used": "The starter credit was already used on this account or this computer.",
    "starter_not_offered": "The starter credit is not offered for this email.",
    "too_large": TOO_LARGE,
    "queue_full": "Ten of your items are waiting to be checked already.",
    "sync_full": "There is no more room for your plugins online.",
    "too_many_shares": "Too many shares in the last hour. Try again later.",
    "recipient_full": "That person has too many shared plugins waiting.",
    "too_many_reports": "Too many reports in the last hour. Try again later.",
    "not_connected": "That app is not connected yet.",
    "not_found": "The service has no such thing.",
    "service_error": "Joyfillia's online service had a problem. Try again later.",
}


def sentence_for(code: str) -> str:
    """The add-on's own sentence for a code the service answered with."""
    return _SENTENCES.get(code, REFUSED)


def env_sentence(name: str, where: str) -> str:
    return (f"{where[0].upper()}{where[1:]} sets {name}, which only the app may hand, so Joyfillia's online"
            " service is off until that is removed.")


class Problem(Exception):
    """A call that was not made, or that the service refused. `str()` is the add-on's sentence."""

    def __init__(self, code: str, sentence: str, *, status: int | None = None, extra: dict | None = None) -> None:
        super().__init__(sentence)
        self.code = code
        self.status = status
        self.extra = extra or {}
        self.sent_with: str | None = None
        """For a refusal the service answered: `fingerprint(token)` of the bearer token the request carried,
        or `None` when it carried none. Never the token itself."""


def fingerprint(token: str) -> str:
    """A SHA-256 of a token, to tell which token a refusal was about without keeping the token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ── the values the app hands ─────────────────────────────────────────────────


@dataclass(frozen=True)
class Handed:
    """The values the app handed, once every check passed."""

    release: bool
    url: str
    version: str
    test_service: bool
    keys_text: str | None = field(default=None, repr=False)


def handed_keys_text(*, home: Path | None = None, homes: Iterable[Path] | None = None,
                     environ: Mapping[str, str] | None = None) -> str | None:
    """The public keys' text the app handed, for `signing.py`, refused with `Problem("env")` when another
    layer names any of the four values. `None` when none were handed."""
    environ = os.environ if environ is None else environ
    _refuse_other_sources(_homes(home, homes))
    return environ.get(KEYS_ENV) or None


def handed_app_version(*, home: Path | None = None, homes: Iterable[Path] | None = None,
                       environ: Mapping[str, str] | None = None) -> str | None:
    """The app's own version as the app handed it, for the report to copy (`health.py`, brief 140). None when it
    was not handed, is not of a version's form, or another layer names any of the four values: never a guess,
    and never the development stand-in `handed()` puts in its place."""
    environ = os.environ if environ is None else environ
    try:
        _refuse_other_sources(_homes(home, homes))
    except Problem:
        return None
    version = environ.get(VERSION_ENV)
    return version if isinstance(version, str) and _VERSION.fullmatch(version) else None


def handed(*, home: Path | None = None, homes: Iterable[Path] | None = None,
           environ: Mapping[str, str] | None = None) -> Handed:
    """The four values, refused with a `Problem` when another layer names them or they cannot be read."""
    environ = os.environ if environ is None else environ
    keys_text = handed_keys_text(home=home, homes=homes, environ=environ)

    flag = environ.get(RELEASE_ENV)
    if flag not in ("0", "1"):
        raise Problem("release", FLAG_UNREADABLE)
    release = flag == "1"

    version = environ.get(VERSION_ENV)
    if not version and not release:
        version = DEVELOPMENT_VERSION
    if not isinstance(version, str) or not _VERSION.fullmatch(version):
        raise Problem("version", VERSION_UNREADABLE)

    url = environ.get(URL_ENV)
    if not url:
        raise Problem("address", NO_ADDRESS)
    url, test_service = _address(url, release)
    return Handed(release, url, version, test_service, keys_text)


def _address(url: str, release: bool) -> tuple[str, bool]:
    found = _URL.fullmatch(url)
    if found is None:
        raise Problem("address", ADDRESS_UNREADABLE)
    scheme, host, port = found.groups()
    if port is not None and not 1 <= int(port) <= 65535:
        raise Problem("address", ADDRESS_UNREADABLE)
    here = host in _THIS_COMPUTER
    if release:
        named = host.rstrip(".").lower()
        labels = named.split(".")
        if (scheme != "https" or here or len(labels) < 2 or not all(_HOST_LABEL.fullmatch(part) for part in labels)
                or labels[-1].isdigit() or labels[-1] == "localhost"):
            raise Problem("address", RELEASE_ONLY_ITS_OWN)
    elif not here or port is None:
        raise Problem("address", TEST_ONLY_THIS_COMPUTER)
    return f"{scheme}://{host}" + (f":{port}" if port else ""), here


def _homes(home: Path | None, homes: Iterable[Path] | None) -> list[Path]:
    if homes is not None:
        return [Path(h) for h in homes]
    if home is not None:
        return [Path(home)]
    try:
        from hermes_constants import get_hermes_home, get_process_hermes_home

        return [Path(get_process_hermes_home()), Path(get_hermes_home())]
    except Exception:
        raise Problem("env", ENV_UNREADABLE.format(where="the data folder cannot be found")) from None


def _refuse_other_sources(homes: list[Path]) -> None:
    for home in homes:
        named = _named_in_env_file(home / ".env")
        if named:
            raise Problem("env", env_sentence(named, WHERE_DATA_FOLDER_ENV),
                          extra={"name": named, "where": WHERE_DATA_FOLDER_ENV})
    try:
        from hermes_cli import env_loader

        layers = ((env_loader.launch_dotenv_keys(), WHERE_ENGINE_ENV),
                  (env_loader.managed_dotenv_keys(), WHERE_MANAGED_ENV),
                  (env_loader.source_supplied_names(), WHERE_SECRET_SOURCE))
        found = [(str(name).upper(), where) for names, where in layers for name in names]
    except Exception:
        raise Problem("env", ENV_UNREADABLE.format(where="the engine's loader could not be asked")) from None
    for name, where in found:
        if name in HANDED:
            raise Problem("env", env_sentence(name, where), extra={"name": name, "where": where})


def _named_in_env_file(path: Path) -> str | None:
    """Which handed value `path` sets, as the engine's own reader reads it (a BOM stripped, UTF-16
    rewritten, NULs dropped, its dotenv parser: `hermes_cli/env_loader.py:454-481`). A name is compared
    in upper case: on Windows the environment has one variable for every case of a name. A file that
    cannot be read or parsed raises `Problem`: it cannot be shown not to name them."""
    try:
        from hermes_cli.env_loader import _dotenv_assignments

        names = [str(name).upper() for name, _value in _dotenv_assignments(path)]
    except FileNotFoundError:
        return None
    except Exception:
        raise Problem("env", ENV_UNREADABLE.format(where=f"{WHERE_DATA_FOLDER_ENV} cannot be read")) from None
    return next((name for name in names if name in HANDED), None)


# ── this computer's id ───────────────────────────────────────────────────────


def computer_id(store) -> str:
    """This computer's id: a random number made once, used only for Pro and credits. Never a device
    fingerprint. A kept value not in the contract's shape is made again."""

    def work(db) -> str:
        row = db.execute("SELECT value FROM settings WHERE key = ?", (COMPUTER_ID_KEY,)).fetchone()
        if row is not None and isinstance(row[0], str) and _COMPUTER_ID.fullmatch(row[0]):
            return row[0]
        made = secrets.token_urlsafe(24)
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?)"
                   " ON CONFLICT (key) DO UPDATE SET value = excluded.value", (COMPUTER_ID_KEY, made))
        return made

    return store.write(work)


# ── sending ──────────────────────────────────────────────────────────────────


class _TooLarge(Exception):
    pass


class _Late(Exception):
    pass


class _NotItsOwn(Exception):
    pass


def _peer_allowed(ip: str, release: bool) -> bool:
    """Whether the address a socket really connected to may be talked to. A release talks only to an
    address on the internet (never this computer, a private or link-local network, or a special range),
    so a name that resolves to this computer is refused whatever the name. Any other build talks only to
    this computer. An address that cannot be read is refused."""
    try:
        found = ipaddress.ip_address(ip.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(found, ipaddress.IPv6Address) and found.ipv4_mapped is not None:
        found = found.ipv4_mapped
    if release:
        return found.is_global and not found.is_multicast
    return found.is_loopback


def _check_peer(sock, release: bool) -> None:
    try:
        peer = sock.getpeername()[0]
    except (OSError, IndexError, TypeError):
        peer = ""
    if not _peer_allowed(str(peer), release):
        sock.close()
        raise _NotItsOwn


class _Connection(http.client.HTTPConnection):
    """Plain http, for this computer only: the address connected to is checked before anything is sent."""

    def __init__(self, host: str, port: int | None, *, timeout: float, release: bool) -> None:
        super().__init__(host, port, timeout=timeout)
        self._release = release

    def connect(self) -> None:
        super().connect()
        _check_peer(self.sock, self._release)


class _TLSConnection(http.client.HTTPSConnection):
    """https: the address connected to is checked before the secure connection starts, then the
    certificate is checked against the name with the system's own trust (the default context)."""

    def __init__(self, host: str, port: int | None, *, timeout: float, release: bool) -> None:
        super().__init__(host, port, timeout=timeout, context=ssl.create_default_context())
        self._release = release

    def connect(self) -> None:
        http.client.HTTPConnection.connect(self)
        _check_peer(self.sock, self._release)
        self.sock = self._context.wrap_socket(self.sock, server_hostname=self.host)


def _abort(conn: http.client.HTTPConnection) -> None:
    """At the deadline: cut the connection, so a read waiting on it ends at once."""
    sock = conn.sock
    if sock is not None:
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def _exchange(url: str, method: str, path: str, headers: dict, body: bytes | None, timeout: float, *,
              release: bool = False, cap: int = MAX_SMALL_ANSWER):
    """One request, sent as it is; `(status, content type, raw answer)`. No redirect is followed.

    One deadline for the whole call: a watchdog cuts the connection when it passes, and the answer is
    read in pieces with the deadline checked between them. A `200` answer is read up to `cap`; any
    other up to `MAX_ERROR_ANSWER`. Raises `_Late`, `_TooLarge`, `_NotItsOwn`, or what the socket,
    TLS or `http.client` raised."""
    deadline = time.monotonic() + timeout
    scheme, rest = url.split("://", 1)
    host, _, port = rest.rpartition(":") if not rest.endswith("]") and ":" in rest else (rest, "", "")
    host = host.strip("[]")
    kind = _TLSConnection if scheme == "https" else _Connection
    conn = kind(host, int(port) if port else None, timeout=timeout, release=release)
    watchdog = threading.Timer(timeout, _abort, (conn,))
    watchdog.daemon = True
    watchdog.start()
    try:
        try:
            conn.request(method, path, body=body, headers=headers)
            answer = conn.getresponse()
            limit = cap if answer.status == 200 else MAX_ERROR_ANSWER
            length = answer.getheader("Content-Length")
            if length is not None and length.strip().isdigit() and int(length) > limit:
                raise _TooLarge
            raw = bytearray()
            while True:
                if time.monotonic() >= deadline:
                    raise _Late
                piece = answer.read1(_READ_CHUNK)
                if not piece:
                    break
                raw += piece
                if len(raw) > limit:
                    raise _TooLarge
            if time.monotonic() >= deadline:
                raise _Late
            return answer.status, (answer.getheader("Content-Type") or ""), bytes(raw)
        except (_TooLarge, _NotItsOwn, ssl.SSLCertVerificationError):
            raise
        except Exception:
            if time.monotonic() >= deadline:
                raise _Late from None
            raise
    finally:
        watchdog.cancel()
        conn.close()


def _json(raw: bytes) -> Any:
    return json.loads(raw.decode("utf-8"), parse_constant=_no_constant)


def _no_constant(_name: str):
    raise ValueError


class Client:
    """The one client. `home`/`homes`: the data folders whose `.env` is read (the engine's, by default)."""

    def __init__(self, *, home: Path | None = None, homes: Iterable[Path] | None = None,
                 environ: Mapping[str, str] | None = None, timeout: float = TIMEOUT_S) -> None:
        self._home = home
        self._homes = list(homes) if homes is not None else None
        self._environ = environ
        self._timeout = timeout

    def handed(self) -> Handed:
        return handed(home=self._home, homes=self._homes, environ=self._environ)

    def state(self) -> dict:
        """`state()` for this client's data folders and environment."""
        return state(home=self._home, homes=self._homes, environ=self._environ)

    def _call(self, call: str, *, path: Mapping[str, str] | None = None, token: str | None = None,
              body: Mapping[str, Any] | None = None, query: Iterable[tuple[str, Any]] = (),
              timeout: float | None = None) -> dict | None:
        if call not in CALLS:
            raise Problem("not_in_contract", NOT_IN_CONTRACT)
        values = self.handed()  # every call, so a line written in `.env` after start counts at once
        method, template = call.split(" ", 1)
        target = _fill(template, path or {})
        query = list(query)
        if query:
            allowed = QUERIES.get(call, frozenset())
            if any(name not in allowed or not isinstance(value, str | int | float) or isinstance(value, bool)
                   for name, value in query):
                raise Problem("not_in_contract", NOT_IN_CONTRACT)
            target += "?" + urlencode(query)
        data = _body(call, body)
        headers = {"Joyfillia-Version": values.version, "Accept": "application/json"}
        if token is not None:
            if not isinstance(token, str) or not _TOKEN.fullmatch(token):
                raise Problem("not_in_contract", NOT_IN_CONTRACT)
            headers["Authorization"] = f"Bearer {token}"
        if data is not None:
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(data))
        elif method in ("POST", "PUT"):
            headers["Content-Length"] = "0"
        try:
            status, ctype, raw = _exchange(values.url, method, target, headers, data, timeout or self._timeout,
                                           release=values.release,
                                           cap=MAX_ANSWER if call in _LARGE_ANSWERS else MAX_SMALL_ANSWER)
        except _TooLarge:
            raise Problem("unreadable", UNREADABLE) from None
        except _NotItsOwn:
            raise Problem("address", RELEASE_ONLY_ITS_OWN if values.release else TEST_ONLY_THIS_COMPUTER) from None
        except _Late:
            raise Problem("unreachable", UNREACHABLE) from None
        except ssl.SSLCertVerificationError:
            raise Problem("certificate", CERTIFICATE) from None
        except http.client.RemoteDisconnected:
            raise Problem("unreachable", UNREACHABLE) from None
        except (http.client.HTTPException, ValueError):
            raise Problem("unreadable", UNREADABLE) from None
        except OSError:
            raise Problem("unreachable", UNREACHABLE) from None
        try:
            return _answer(status, ctype, raw)
        except Problem as refused:
            refused.sent_with = fingerprint(token) if token is not None else None
            raise

    # ── the account ──
    def code(self, email: str, *, computer_name: str | None = None) -> dict:
        return self._call("POST /v1/account/code", body={"email": email, "computer_name": computer_name})

    def sign_in(self, request_id: str, code: str, computer_id: str) -> dict:
        return self._call("POST /v1/account/sign-in",
                          body={"request_id": request_id, "code": code, "computer_id": computer_id})

    def account(self, token: str) -> dict:
        return self._call("GET /v1/account", token=token)

    def sign_out(self, token: str, *, everywhere: bool | None = None) -> dict:
        return self._call("POST /v1/account/sign-out", token=token, body={"everywhere": everywhere})

    def delete_account(self, token: str, request_id: str, code: str) -> dict:
        return self._call("POST /v1/account/delete", token=token, body={"request_id": request_id, "code": code})

    # ── Pro ──
    def pro_activate(self, computer_id: str, computer_name: str, *, token: str | None = None,
                     code: str | None = None, move: bool | None = None) -> dict:
        return self._call("POST /v1/pro/activate", token=token, body={
            "computer_id": computer_id, "computer_name": computer_name, "code": code, "move": move})

    def pro_renew(self, pro_token: Any, computer_id: str) -> dict:
        return self._call("POST /v1/pro/renew", body={"pro_token": pro_token, "computer_id": computer_id})

    def pro_release(self, computer_id: str, *, token: str | None = None, pro_token: Any = None) -> dict:
        return self._call("POST /v1/pro/release", token=token,
                          body={"computer_id": computer_id, "pro_token": pro_token})

    # ── credits ──
    def credits_prices(self) -> dict:
        return self._call("GET /v1/credits/prices")

    def credits_token(self, token: str, computer_id: str) -> dict:
        return self._call("POST /v1/credits/token", token=token, body={"computer_id": computer_id})

    def credits_starter(self, token: str, computer_id: str) -> dict:
        return self._call("POST /v1/credits/starter", token=token, body={"computer_id": computer_id})

    def credits_charges(self, token: str, request_ids: Iterable[str]) -> dict:
        ids = list(request_ids)
        if not 1 <= len(ids) <= 100 or not all(isinstance(i, str) for i in ids):
            raise Problem("not_in_contract", NOT_IN_CONTRACT)
        return self._call("GET /v1/credits/charges", token=token, query=[("request_id", i) for i in ids])

    # ── published links ──
    def links_publish(self, token: str, title: str, files: list[dict]) -> dict:
        return self._call("POST /v1/links/publish", token=token, body={"title": title, "files": files})

    def links_update(self, token: str, link_id: str, files: list[dict], *, title: str | None = None) -> dict:
        return self._call("PUT /v1/links/{id}", path={"id": link_id}, token=token,
                          body={"files": files, "title": title})

    def links_delete(self, token: str, link_id: str) -> dict:
        return self._call("DELETE /v1/links/{id}", path={"id": link_id}, token=token)

    def links(self, token: str) -> dict:
        return self._call("GET /v1/links", token=token)

    # ── live links ──
    def live_open(self, token: str, hours: int, password: str, *, title: str | None = None) -> dict:
        return self._call("POST /v1/live/open", token=token, body={"hours": hours, "password": password, "title": title})

    def live_close(self, token: str, link_id: str) -> dict:
        return self._call("DELETE /v1/live/{id}", path={"id": link_id}, token=token)

    def live_next(self, ticket: str, link_id: str, wait: float) -> dict | None:
        if isinstance(wait, bool) or not isinstance(wait, int | float) or not 0 <= wait <= 25:
            raise Problem("not_in_contract", NOT_IN_CONTRACT)
        return self._call("GET /v1/live/{id}/next", path={"id": link_id}, token=ticket, query=[("wait", wait)],
                          timeout=max(self._timeout, wait + LIVE_WAIT_EXTRA_S))

    def live_answer(self, ticket: str, link_id: str, request_id: str, status: int, *,
                    headers: dict | None = None, body: str | None = None) -> dict:
        return self._call("POST /v1/live/{id}/answer", path={"id": link_id}, token=ticket,
                          body={"request_id": request_id, "status": status, "headers": headers, "body": body})

    # ── the store ──
    def store_items(self, *, q: str | None = None, kind: str | None = None) -> dict:
        query = [(name, value) for name, value in (("q", q), ("kind", kind)) if value is not None]
        return self._call("GET /v1/store/items", query=query)

    def store_item(self, item_id: str) -> dict:
        return self._call("GET /v1/store/items/{id}", path={"id": item_id})

    def store_package(self, item_id: str) -> dict:
        return self._call("GET /v1/store/items/{id}/package", path={"id": item_id})

    def store_maker(self, maker_id: str) -> dict:
        return self._call("GET /v1/store/makers/{id}", path={"id": maker_id})

    def store_report(self, item_id: str, reason: str) -> dict:
        return self._call("POST /v1/store/report", body={"item_id": item_id, "reason": reason})

    def store_submit(self, token: str, kind: str, name: str, line: str, reaches: list[str], price: dict,
                     package: str, *, maker_name: str | None = None, maker_about: str | None = None) -> dict:
        return self._call("POST /v1/store/submit", token=token, body={
            "kind": kind, "name": name, "line": line, "reaches": reaches, "price": price, "package": package,
            "maker_name": maker_name, "maker_about": maker_about})

    # ── sync, and sharing a plugin ──
    def sync_plugins(self, token: str) -> dict:
        return self._call("GET /v1/sync/plugins", token=token)

    def sync_get(self, token: str, name: str) -> dict:
        return self._call("GET /v1/sync/plugins/{name}", path={"name": name}, token=token)

    def sync_put(self, token: str, name: str, package: str) -> dict:
        return self._call("PUT /v1/sync/plugins/{name}", path={"name": name}, token=token, body={"package": package})

    def sync_delete(self, token: str, name: str) -> dict:
        return self._call("DELETE /v1/sync/plugins/{name}", path={"name": name}, token=token)

    def share_plugin(self, token: str, name: str, emails: list[str]) -> dict:
        return self._call("POST /v1/share/plugin", token=token, body={"name": name, "emails": emails})

    def shared_plugins(self, token: str) -> dict:
        return self._call("GET /v1/share/plugins", token=token)

    def shared_get(self, token: str, share_id: str) -> dict:
        return self._call("GET /v1/share/plugins/{id}", path={"id": share_id}, token=token)

    def shared_delete(self, token: str, share_id: str) -> dict:
        return self._call("DELETE /v1/share/plugins/{id}", path={"id": share_id}, token=token)

    # ── the broker ──
    def broker_connect(self, token: str, app: str) -> dict:
        return self._call("POST /v1/broker/connect", token=token, body={"app": app})

    def broker_call(self, token: str, app: str, action: str, *, input: Any = None) -> dict:
        return self._call("POST /v1/broker/call", token=token, body={"app": app, "action": action, "input": input})

    # ── notices ──
    def notices(self) -> dict:
        return self._call("GET /v1/notices")


def _fill(template: str, parts: Mapping[str, str]) -> str:
    def one(found: re.Match) -> str:
        name = found.group(1)
        value = parts.get(name)
        shape = _PATH_PARTS.get(name)
        if shape is None or not isinstance(value, str) or not shape.fullmatch(value):
            raise Problem("not_in_contract", NOT_IN_CONTRACT)
        return quote(value, safe="")

    return re.sub(r"\{([a-z_]+)\}", one, template)


def _body(call: str, body: Mapping[str, Any] | None) -> bytes | None:
    spec = FIELDS.get(call)
    if spec is None:
        if body is not None:
            raise Problem("not_in_contract", NOT_IN_CONTRACT)
        return None
    if not isinstance(body, Mapping):
        raise Problem("not_in_contract", NOT_IN_CONTRACT)
    sent = {name: value for name, value in body.items() if value is not None}
    if not set(spec["required"]) <= set(sent) or not set(sent) <= set(spec["required"]) | set(spec["optional"]):
        raise Problem("not_in_contract", NOT_IN_CONTRACT)
    try:
        data = json.dumps(sent, allow_nan=False, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    except (TypeError, ValueError, RecursionError):
        raise Problem("not_in_contract", NOT_IN_CONTRACT) from None
    if len(data) > (MAX_LARGE_BODY if call in _LARGE_BODIES else MAX_SMALL_BODY):
        raise Problem("too_large", TOO_LARGE)
    return data


def _answer(status: int, ctype: str, raw: bytes) -> dict | None:
    if status == 204:
        return None
    json_answer = ctype.split(";", 1)[0].strip().lower() == "application/json"
    try:
        found = _json(raw) if json_answer else None
    except (ValueError, UnicodeDecodeError, RecursionError):
        found = None
    if status == 200:
        if not isinstance(found, dict):
            raise Problem("unreadable", UNREADABLE)
        return found
    error = found.get("error") if isinstance(found, dict) else None
    code = error.get("code") if isinstance(error, dict) else None
    if not 400 <= status <= 599 or not isinstance(code, str) or not _ERROR_CODE.fullmatch(code):
        raise Problem("unreadable", UNREADABLE)
    extra = _kept_extra(code, error)
    return _refused(code, status, extra)


_FIELD_NAME = re.compile(r"[a-z_]{1,40}")
_SHOWN_NAME_MAX = 40


def _kept_extra(code: str, error: dict) -> dict:
    """Only what the contract gives with that error, each of its type and within its length; the rest of
    the service's error (its `message` included) is dropped, so no text of the service reaches a card.

    `two_computers`: `computers`, at most two `{name, last_seen}` (a name as the list shows it, 40
    characters at most; a whole number). `move_too_soon`: `next_move_at`, a whole number.
    `unknown_field` and `missing_field`: `fields`, at most 20 field names."""
    kept: dict = {}
    if code == "two_computers" and isinstance(error.get("computers"), list):
        computers = []
        for item in error["computers"][:2]:
            if not isinstance(item, dict):
                continue
            name, seen = item.get("name"), item.get("last_seen")
            if (isinstance(name, str) and 0 < len(name) <= _SHOWN_NAME_MAX and name.isprintable()
                    and type(seen) is int and seen >= 0):
                computers.append({"name": name, "last_seen": seen})
        kept["computers"] = computers
    elif code == "move_too_soon" and type(error.get("next_move_at")) is int and error["next_move_at"] >= 0:
        kept["next_move_at"] = error["next_move_at"]
    elif code in ("unknown_field", "missing_field") and isinstance(error.get("fields"), list):
        kept["fields"] = [name for name in error["fields"][:20]
                          if isinstance(name, str) and _FIELD_NAME.fullmatch(name)]
    return kept


def _refused(code: str, status: int, extra: dict):
    raise Problem(code, sentence_for(code), status=status, extra=extra)


PAGES = ("pro", "credits")
"""The service's own pages a screen may open in the person's browser: `pro`, where Pro is bought, and
`credits`, where credits are bought (brief 123). The
contract names no website address, so a page is the handed service address and its name, and nothing else
(brief 097; phases 1 and 16 to name it in the contract)."""


def page(name: str, *, home: Path | None = None, homes: Iterable[Path] | None = None,
         environ: Mapping[str, str] | None = None) -> str | None:
    """The address of one of the service's `PAGES`, from the handed address after every check; None when
    the online service is off or the page is not one of them."""
    if name not in PAGES:
        return None
    try:
        return f"{handed(home=home, homes=homes, environ=environ).url}/{name}"
    except Problem:
        return None


# ── the account: the Vault's interface, and signing in (phase 9, brief 098) ──

ACCOUNT_TOKEN = "joyfillia.account-token"
"""The Vault's name for the account's token."""
ACCOUNT_EMAIL = "joyfillia.account-email"
"""The Vault's name for the email the account was signed in with, kept beside its token."""

VAULT_FAILED = "Joyfillia could not keep the sign-in safely, so you are not signed in."
OLD_SIGN_IN_NOT_ENDED = ("Joyfillia could not end the sign-in already on this computer, so it did not sign in"
                         " again. Try again.")

_ACCOUNT_LOCK = threading.Lock()
"""Held while the kept token is replaced or removed, so a check of which token is kept and its removal are
one step in this process (the doors run on several threads)."""


class AccountVault(Protocol):
    """What the account needs of stage 5's Vault, and nothing more: keep a value under a name, take it back
    for this module, remove it. The design's "What it stands on" names the second; stage 5's brief adds it
    to the Vault's list of exits. `take` gives `None` for a name it does not hold."""

    def keep(self, name: str, value: str) -> None: ...

    def take(self, name: str) -> str | None: ...

    def remove(self, name: str) -> None: ...


class MemoryVault:
    """The Vault's interface, held in this process's memory only: the tests' fake, and until stage 5's Vault
    lands, what `account_vault()` gives, so a sign-in ends when the engine restarts. Never written to a
    file; `repr` shows no value."""

    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._lock = threading.Lock()

    def keep(self, name: str, value: str) -> None:
        if not isinstance(name, str) or not name or not isinstance(value, str):
            raise ValueError("The Vault keeps a text under a name.")
        with self._lock:
            self._values[name] = value

    def take(self, name: str) -> str | None:
        with self._lock:
            return self._values.get(name)

    def remove(self, name: str) -> None:
        with self._lock:
            self._values.pop(name, None)

    def __repr__(self) -> str:
        return "MemoryVault(values not shown)"

    def __reduce__(self):
        raise TypeError("The Vault is not copied.")


_VAULT: AccountVault = MemoryVault()


def account_vault() -> AccountVault:
    """The one place joined to stage 5's Vault when it lands (`vault.py`, by its interface): today the
    process's memory (`MemoryVault`)."""
    return _VAULT


_EMAIL = re.compile(r"[!-?A-~]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})+")
"""An email this module can read: printable ASCII without spaces before the one `@`, a host name after it."""
_EMAIL_MAX = 254
_CODE = re.compile(r"[0-9]{8}")
_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{8,128}")
_ACCOUNT_TOKEN_SHAPE = re.compile(r"acc_[A-Za-z0-9_-]{20,200}")
_SENDABLE_COMPUTER_NAME = re.compile(r"[A-Za-z0-9_. -]{1,40}")
"""The contract's shape for a computer's name in the email: anything else is left out, not sent."""
_UNSET: Any = object()


def this_computer_name() -> str | None:
    """This computer's name, when the contract's shape allows it in the email; else `None`."""
    try:
        name = socket.gethostname()
    except OSError:
        return None
    return name if isinstance(name, str) and _SENDABLE_COMPUTER_NAME.fullmatch(name) else None


def _readable_email(value: Any) -> str:
    if (not isinstance(value, str) or len(value) > _EMAIL_MAX or not _EMAIL.fullmatch(value)
            or value.count("@") != 1):
        raise Problem("not_in_contract", NOT_IN_CONTRACT)
    return value


def _readable_code(value: Any) -> str:
    """An 8-digit code, as typed: spaces between the digits are left out. Only the digits 0 to 9."""
    if not isinstance(value, str):
        raise Problem("not_in_contract", NOT_IN_CONTRACT)
    code = "".join(value.split(" ")).strip()
    if not _CODE.fullmatch(code):
        raise Problem("not_in_contract", NOT_IN_CONTRACT)
    return code


def _object(answer: Any) -> dict:
    """An answer of the service that must be an object; anything else cannot be read."""
    if not isinstance(answer, dict):
        raise Problem("unreadable", UNREADABLE)
    return answer


def _done(answer: Any) -> None:
    """The service said done (`{"done": true}`); anything else cannot be read."""
    if _object(answer).get("done") is not True:
        raise Problem("unreadable", UNREADABLE)


def _readable_request_id(value: Any) -> str:
    if not isinstance(value, str) or not _REQUEST_ID.fullmatch(value):
        raise Problem("not_in_contract", NOT_IN_CONTRACT)
    return value


class Account:
    """The account on this computer: signing in with a code sent by email, its state, signing out (here
    or everywhere) and deleting it. The token is kept only in `vault`; nothing here returns it.

    `computer_name`: the name sent with a code, when it has the contract's shape (`this_computer_name()`
    by default); otherwise none is sent."""

    def __init__(self, client: Client, vault: AccountVault, store, *, computer_name: str | None = _UNSET,
                 credits: CreditsSource | None = None) -> None:
        self._client = client
        self._vault = vault
        self._store = store
        self._computer_name = this_computer_name() if computer_name is _UNSET else computer_name
        self._credits = credits
        """Where the credits token was offered to the engine (`credits_source()` by default): emptied
        whenever the sign-in is forgotten, so a token of an account signed out is not used again."""

    # ── the token, in the Vault ──

    def _token(self) -> str | None:
        """The kept token, or `None`. A kept value that cannot be read is no sign-in, and is removed."""
        token = self._vault.take(ACCOUNT_TOKEN)
        if token is None:
            return None
        if not isinstance(token, str) or not _ACCOUNT_TOKEN_SHAPE.fullmatch(token):
            self._forget()
            return None
        return token

    def _kept_email(self) -> str | None:
        email = self._vault.take(ACCOUNT_EMAIL)
        try:
            return _readable_email(email)
        except Problem:
            return None

    def _forget(self) -> None:
        with _ACCOUNT_LOCK:
            self._vault.remove(ACCOUNT_TOKEN)
            self._vault.remove(ACCOUNT_EMAIL)
            withdraw_credits_token(self._credits)

    def _forget_if(self, token: str) -> None:
        """Forgets the sign-in only while `token` is still the one kept: a sign-in made since stays."""
        with _ACCOUNT_LOCK:
            if self._vault.take(ACCOUNT_TOKEN) == token:
                self._vault.remove(ACCOUNT_TOKEN)
                self._vault.remove(ACCOUNT_EMAIL)
                withdraw_credits_token(self._credits)

    @staticmethod
    def _ended(refused: Problem, token: str) -> bool:
        """The service said this account token has ended: `401 signed_out`, for a request that carried it.
        `signed_out` at any other status, or for another token (a credits token, a live ticket), is not."""
        return refused.code == "signed_out" and refused.status == 401 and refused.sent_with == fingerprint(token)

    def _with_token(self, work) -> tuple[str, Any]:
        token = self._token()
        if token is None:
            raise Problem("signed_out", sentence_for("signed_out"))
        try:
            return token, work(self._client, token)
        except Problem as refused:
            if self._ended(refused, token):
                self._forget_if(token)
            raise

    def call(self, work):
        """`work(client, token)`, one call of the client made with the account token. Without a sign-in
        nothing is sent (`Problem("signed_out")`). Only a `401 signed_out` for a request that carried this
        token forgets it here, and only while it is still the one kept."""
        return self._with_token(work)[1]

    # ── signing in ──

    def _sent_code(self, email: str) -> dict:
        name = self._computer_name
        if not isinstance(name, str) or not _SENDABLE_COMPUTER_NAME.fullmatch(name):
            name = None
        answer = _object(self._client.code(email, computer_name=name))
        request_id, expires_in = answer.get("request_id"), answer.get("expires_in")
        if (not isinstance(request_id, str) or not _REQUEST_ID.fullmatch(request_id)
                or type(expires_in) is not int or not 0 < expires_in <= 3600):
            raise Problem("unreadable", UNREADABLE)
        return {"request_id": request_id, "expires_in": expires_in, "email": email}

    def ask_code(self, email: Any) -> dict:
        """Asks the service to email a code. `{request_id, expires_in, email}`; the request id goes back
        with the code to `sign_in`."""
        return self._sent_code(_readable_email(email))

    def sign_in(self, request_id: Any, code: Any) -> dict:
        """Signs in with the code from the email; the token goes to the Vault. `{signed_in, email}`.

        A sign-in already kept here is ended on the service first (before the new code is used), so no
        live token is left that nobody holds. When the service cannot end it, nothing changes:
        `Problem("still_signed_in")`, the old sign-in kept, the new code unused. A new code that then fails
        leaves this computer signed out. (The page offers Sign in only when signed out; this is the door's rule.)"""
        request_id, code = _readable_request_id(request_id), _readable_code(code)
        old = self._token()
        if old is not None:
            # A sign-in already here is ended on the service first, so no live token is left that nobody holds.
            try:
                _done(self._client.sign_out(old, everywhere=False))
            except Problem as refused:
                if not self._ended(refused, old):
                    raise Problem("still_signed_in", OLD_SIGN_IN_NOT_ENDED) from None
            self._forget_if(old)
        answer = _object(self._client.sign_in(request_id, code, computer_id(self._store)))
        token, email = answer.get("account_token"), answer.get("email")
        if not isinstance(token, str) or not _ACCOUNT_TOKEN_SHAPE.fullmatch(token):
            raise Problem("unreadable", UNREADABLE)
        try:
            email = _readable_email(email)
        except Problem:
            raise Problem("unreadable", UNREADABLE) from None
        try:
            with _ACCOUNT_LOCK:
                self._vault.keep(ACCOUNT_TOKEN, token)
                self._vault.keep(ACCOUNT_EMAIL, email)
        except Exception:
            try:
                self._forget()
            except Exception:
                pass
            raise Problem("vault", VAULT_FAILED) from None
        return {"signed_in": True, "email": email}

    # ── the state ──

    def status(self) -> dict:
        """What Your account shows: `/online`'s state, and `signed_in`, `email`, `checked` (the service
        answered for this token just now). A service that does not answer leaves the sign-in as it is,
        with its sentence; one that says the token ended signs out here."""
        shown = {**self._client.state(), "signed_in": False, "email": None, "checked": False}
        token = self._token()
        if token is None:
            return shown
        shown.update(signed_in=True, email=self._kept_email())
        if not shown["on"]:
            return shown
        try:
            answer = _object(self.call(lambda client, kept: client.account(kept)))
        except Problem as refused:
            if self._ended(refused, token):
                shown.update(signed_in=False, email=None)
            else:
                shown["sentence"] = str(refused)
            return shown
        try:
            shown["email"] = _readable_email(answer.get("email"))
        except Problem:
            shown["sentence"] = UNREADABLE
            return shown
        shown["checked"] = True
        return shown

    # ── signing out ──

    def sign_out(self, everywhere: Any = False) -> dict:
        """Signs out. Here, the token is removed even when the service cannot be told
        (`told_service: False`): no copy of it is left on this computer. Everywhere needs the service:
        until it says done, the token is kept, so it can be asked again."""
        if not isinstance(everywhere, bool):
            raise Problem("not_in_contract", NOT_IN_CONTRACT)
        token = self._token()
        if token is None:
            self._forget()
            return {"signed_in": False, "told_service": False}
        try:
            _done(self._client.sign_out(token, everywhere=everywhere))
        except Problem as refused:
            if self._ended(refused, token):
                self._forget_if(token)
                return {"signed_in": False, "told_service": True}
            if everywhere:
                raise
            self._forget_if(token)
            return {"signed_in": False, "told_service": False}
        self._forget_if(token)
        return {"signed_in": False, "told_service": True}

    # ── deleting the account ──

    def ask_delete_code(self) -> dict:
        """Asks for a fresh code to the account's own email, as the service names it now."""
        answer = _object(self.call(lambda client, token: client.account(token)))
        try:
            email = _readable_email(answer.get("email"))
        except Problem:
            raise Problem("unreadable", UNREADABLE) from None
        return self._sent_code(email)

    def delete(self, request_id: Any, code: Any) -> dict:
        """Deletes the account with the fresh code; the token is removed once the service said done."""
        request_id, code = _readable_request_id(request_id), _readable_code(code)
        token, answer = self._with_token(lambda client, kept: client.delete_account(kept, request_id, code))
        _done(answer)
        self._forget_if(token)
        return {"deleted": True}


def state(*, home: Path | None = None, homes: Iterable[Path] | None = None,
          environ: Mapping[str, str] | None = None) -> dict:
    """What `/online` shows: whether the service can be called, and if not, the sentence why."""
    environ = os.environ if environ is None else environ
    try:
        values = handed(home=home, homes=homes, environ=environ)
    except Problem as off:
        flag = environ.get(RELEASE_ENV)
        return {"on": False, "release": {"1": True, "0": False}.get(flag), "test_service": False, "sentence": str(off)}
    return {"on": True, "release": values.release, "test_service": values.test_service, "sentence": None}


# ── notices: a vendor program switched off for everyone (stage 7, phase 13, brief 099) ───────────────

NOTICES_KEY = "online.notices"
"""Where the store keeps what the last trusted notice switched off: JSON `{"serial", "programs_off"}`."""
NOTICES_TRIED_KEY = "online.notices_tried"
"""When the service was last asked for the notice, so many Agents starting at once ask it once."""
START_GAP = timedelta(hours=1)
AGAIN_GAP = timedelta(minutes=1)
"""How soon the Owner's "Read the notice again" may ask the service again."""
DAILY_GAP = timedelta(hours=24)
_MOST_NAMES = 16
_NOTICE_FIELDS = frozenset({"issued_at", "programs_off", "lowest_version"})


@dataclass(frozen=True)
class Held:
    """What the last trusted notice switched off. `readable` is False when a value is kept that cannot
    be read in full: the caller then treats every program as off (`plan.off`)."""

    programs: frozenset[str]
    readable: bool


@dataclass(frozen=True)
class NoticeRead:
    """What one reading did. `outcome`: `applied` (a trusted notice is now what is held), `none` (the
    service has no notice), `away` (no answer), `ignored` (an answer that is not trusted or not
    understood: nothing changed), `not_due` (asked too lately). `reason` is a short word for a log."""

    outcome: str
    reason: str | None = None


def _program_names(value: Any) -> frozenset[str] | None:
    """The programs the add-on knows by name in a list, or None when the list is not one it can read in
    full (not a list, too long, a name that is not text). A name it does not know is left out, for that
    name only: it cannot switch anything else off or on, and a newer service naming a program this copy
    has not heard of does not make this copy miss the one it has."""
    from . import plan

    if type(value) is not list or len(value) > _MOST_NAMES or any(type(name) is not str for name in value):
        return None
    return frozenset(name for name in value if name in plan.PROGRAMS)


def _held_from(value: str | None) -> Held:
    if value is None:
        return Held(frozenset(), True)
    try:
        found = json.loads(value)
        if type(found) is not dict or set(found) != {"serial", "programs_off"} or type(found["serial"]) is not int:
            raise ValueError
        names = _program_names(found["programs_off"])
        if names is None:
            raise ValueError
    except (ValueError, TypeError, RecursionError):
        return Held(frozenset(), False)
    return Held(names, True)


def held_programs_off(setting) -> Held:
    """What the last trusted notice switched off, from `setting(key)` (the store's settings). Nothing
    kept is "nothing switched off"; something kept that cannot be fully read is `readable=False`."""
    return _held_from(setting(NOTICES_KEY))


def _notice_names(body: dict) -> frozenset[str] | None:
    """The programs a notice's body switches off, when every field of it is one this module knows and
    reads in full. A notice carries nothing else: no switch-on, no setting, no text, no file."""
    if not set(body) <= _NOTICE_FIELDS or "programs_off" not in body:
        return None
    issued, lowest = body.get("issued_at", 0), body.get("lowest_version")
    if type(issued) is not int or issued < 0:
        return None
    if lowest is not None and not (isinstance(lowest, str) and _VERSION.fullmatch(lowest)):
        return None
    return _program_names(body["programs_off"])


def read_notice(store, client: Client | None = None, *, keys=None, home: Path | None = None, now=None) -> NoticeRead:
    """Ask the service for its notice and keep what a trusted one switches off. `signing.py` checks it
    with the notice key, and its `accept` here refuses a body this module does not fully understand,
    before the serial is remembered. An answer that is anything less than that changes nothing: what the
    last trusted notice switched off stays in force. `keys` and `now` are for tests."""
    from . import signing

    try:
        answer = (client or Client(home=home)).notices()
    except Exception:  # Problem, or anything unforeseen: no answer
        return NoticeRead("away")
    if type(answer) is not dict or "notice" not in answer:
        return NoticeRead("ignored", "unreadable")
    text = answer["notice"]
    if text is None:  # nobody signed this: it is no notice, and it repairs nothing (the service signs "no program")
        return NoticeRead("none")
    if not isinstance(text, str):
        return NoticeRead("ignored", "unreadable")
    try:
        found = signing.check(store, signing.NOTICE, text, keys=keys, home=home, now=now,
                              accept=lambda signed: _notice_names(signed.body) is not None)
        names = _notice_names(found.body)
        if names is None:
            raise ValueError
    except signing.Refused as refused:
        return NoticeRead("ignored", refused.reason)
    except Exception:  # a locked store, or anything unforeseen: not trusted
        return NoticeRead("ignored", "error")
    kept = json.dumps({"serial": found.serial, "programs_off": sorted(names)}, separators=(",", ":"))

    def work(db) -> None:
        row = db.execute("SELECT value FROM settings WHERE key = ?", (NOTICES_KEY,)).fetchone()
        try:  # two Agents reading at once: a lower serial never replaces a higher one already kept
            newer = row is not None and json.loads(row[0])["serial"] > found.serial
        except Exception:
            newer = False  # what is kept cannot be read: this trusted notice mends it
        if not newer:
            db.execute("INSERT INTO settings (key, value) VALUES (?, ?)"
                       " ON CONFLICT (key) DO UPDATE SET value = excluded.value", (NOTICES_KEY, kept))

    try:
        store.write(work)
    except Exception:  # the serial is remembered, so the same notice passes again next time
        return NoticeRead("ignored", "store")
    return NoticeRead("applied")


def refresh_notices(store, client: Client | None = None, *, start: bool = False, again: bool = False,
                    keys=None, home: Path | None = None, now=None) -> NoticeRead:
    """`read_notice`, at most once an hour at a start and once a day otherwise, counting a try the
    service did not answer. `again` is the Owner's press of "Read the notice again": a minute apart at
    most. What mends a kept value that cannot be read is a trusted notice, nothing less: the service
    answers a signed notice naming no program when it has none. The time of the last try is kept in the store, so every Agent's copy of the
    add-on shares it. A last try far ahead of this computer's clock (a clock once wrong) does not hold
    the reading back."""
    at = (now or (lambda: datetime.now(UTC)))()
    gap = AGAIN_GAP if again else START_GAP if start else DAILY_GAP

    def due(db) -> bool:
        row = db.execute("SELECT value FROM settings WHERE key = ?", (NOTICES_TRIED_KEY,)).fetchone()
        try:
            tried = datetime.fromisoformat(row[0]) if row is not None else None
            if tried is not None and tried.tzinfo is None:
                raise ValueError
        except (ValueError, TypeError):
            tried = None
        if tried is not None and tried - DAILY_GAP <= at < tried + gap:
            return False
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?)"
                   " ON CONFLICT (key) DO UPDATE SET value = excluded.value", (NOTICES_TRIED_KEY, at.astimezone(UTC).isoformat()))
        return True

    try:
        if not store.write(due):
            return NoticeRead("not_due")
    except Exception:
        return NoticeRead("ignored", "store")
    return read_notice(store, client, keys=keys, home=home, now=now)


# ── credits, on the app's side (stage 7, phase 12, brief 123) ──────────────────────────────────────────

CREDITS_PROVIDER = "joyfillia-credits"
"""The credits provider's key under `providers:` in the engine's settings (`config.yaml`)."""
CREDITS_NAME = "Joyfillia credits"
CREDITS_TOKEN_ENV = "JOYFILLIA_CREDITS_TOKEN"
"""The name the engine reads the credits token under: served by stage 5's secret source, never `.env`."""
CREDITS_PATH = "/v1/models"
"""The contract's models endpoint, under the service's address; the engine adds `/chat/completions`."""
NOT_AVAILABLE_YET = "Not available yet"
CHARGES_TIMEOUT_S = 5.0
"""The charges are asked inside a turn, after the model answered: a short limit, the turn is not held long."""
_CREDITS_TOKEN_SHAPE = re.compile(r"cred_[A-Za-z0-9_-]{20,200}")
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,99}")
_MOST_MODELS = 100
_MOST_USUAL_TURN = 100_000
_MOST_AMOUNT = 10**9
_URL_KEYS = ("base_url", "url", "api")


class CreditsSource(Protocol):
    """What the credits token needs of stage 5's secret source, and nothing more (assumed until stage 5
    lands): `offer` makes `value` what the engine reads under `name` from the next start of an Agent's
    work, never through `.env` or `config.yaml`; `withdraw` ends it, so the engine reads nothing under
    `name`. Neither returns the value, and a source never hands it to anything but the engine.

    **Never through the environment** (review 124). The engine reads a `key_env` from its environment
    (`agent/secret_scope.py`, `get_secret`), every program an Agent starts inherits that environment, and
    the engine has no setting or plugin hook that adds a name to what it scrubs from a child. The engine's
    own secret sources write the environment, so stage 5 may not serve the token through one. The way the
    engine allows: the credits entry's `key_cmd`, a Joyfillia helper that prints the token from the Vault
    to the engine per request, in files an Agent's program cannot read (stage 5's labels), with `key_env`
    dropped from the entry. `keep_token_out_of_environment` removes the name at every start and before
    every model call, so a source that wrote it there only leaves credits without a key."""

    def offer(self, name: str, value: str) -> None: ...

    def withdraw(self, name: str) -> None: ...


class MemorySource:
    """The secret source's interface in this process's memory: the tests' fake, and until stage 5 lands what
    `credits_source()` gives. The engine reads nothing from it, so credits cannot be used before stage 5:
    the row says "Not available yet" until switch-on anyway. `holds(name)` is for tests; `repr` shows no value."""

    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._lock = threading.Lock()

    def offer(self, name: str, value: str) -> None:
        if not isinstance(name, str) or not name or not isinstance(value, str) or not value:
            raise ValueError("The secret source serves a text under a name.")
        with self._lock:
            self._values[name] = value

    def withdraw(self, name: str) -> None:
        with self._lock:
            self._values.pop(name, None)

    def holds(self, name: str) -> str | None:
        with self._lock:
            return self._values.get(name)

    def __repr__(self) -> str:
        return "MemorySource(values not shown)"

    def __reduce__(self):
        raise TypeError("The secret source is not copied.")


_CREDITS_SOURCE: CreditsSource = MemorySource()


def credits_source() -> CreditsSource:
    """The one place joined to stage 5's secret source when it lands: today the process's memory."""
    return _CREDITS_SOURCE


def withdraw_credits_token(source: CreditsSource | None = None) -> None:
    """The engine reads no credits token any more. A source that fails is told again at the next start."""
    try:
        (source or credits_source()).withdraw(CREDITS_TOKEN_ENV)
    except Exception:
        pass


# ── the provider's entry, in the engine's settings ──


def credits_address(*, home: Path | None = None, homes: Iterable[Path] | None = None,
                    environ: Mapping[str, str] | None = None) -> str | None:
    """The credits provider's address: the handed service address and `CREDITS_PATH`, after every check
    of `handed()`; None when the online service is off."""
    try:
        return handed(home=home, homes=homes, environ=environ).url + CREDITS_PATH
    except Problem:
        return None


def _same_address(one: object, other: str | None) -> bool:
    if not isinstance(one, str) or not other:
        return False
    return one.strip().rstrip("/").lower() == other.rstrip("/").lower()


def is_credits_address(base_url: object, **where) -> bool:
    """Whether a model call's address is the credits provider's, as handed now."""
    return _same_address(base_url, credits_address(**where))


def credits_entry(address: str, models: Iterable[str] = ()) -> dict:
    """The provider's entry exactly as it is kept: the address, the token read from `CREDITS_TOKEN_ENV`
    (never the token), the contract's chat-completions shape, the models offered on credits, and no
    discovery (the contract has no list of models under the address)."""
    return {
        "name": CREDITS_NAME, "base_url": address, "key_env": CREDITS_TOKEN_ENV, "transport": "chat_completions",
        "discover_models": False, "models": {name: {} for name in models},
    }


def _names_the_token(value: object) -> bool:
    """Whether a value of the settings names the token's variable, in any case (Windows has one variable
    for every case of a name), as a key's variable, an `${…}` in a text, or a command's words."""
    return isinstance(value, str) and CREDITS_TOKEN_ENV.lower() in value.lower()


def _strip_token_pointers(node: object) -> bool:
    """Removes, everywhere it is called on, every value that names the credits token: a key's variable,
    a command, a header, a text. No exception: the one place that may name it is the credits provider's
    own entry, which `credits_settings` writes whole and never passes here (review 124: an exception
    "beside the credits address" could be turned by a second address key, which the engine reads first).
    True when anything was removed."""
    changed = False
    if isinstance(node, dict):
        for key in list(node):
            value = node[key]
            if _names_the_token(value) or _names_the_token(key):
                del node[key]
                changed = True
            else:
                changed = _strip_token_pointers(value) or changed
    elif isinstance(node, list):
        for index in range(len(node) - 1, -1, -1):
            if _names_the_token(node[index]):
                del node[index]
                changed = True
            else:
                changed = _strip_token_pointers(node[index]) or changed
    return changed


def credits_settings(settings: dict, address: str | None, models: Iterable[str] | None = None) -> bool:
    """Bring the engine's settings to the credits provider's entry for `address` (None: the service is
    off, or credits closed, and the entry is removed). The entry is replaced whole when anything in it
    differs. `models`: the models offered on credits (None, not known now: those already in the entry
    when it is ours, and no entry is added). A `providers` that
    is not a mapping is left alone: the engine ignores it, and nothing is added to what cannot be read.
    True when anything had to change."""
    changed = False
    providers = settings.get("providers")
    if isinstance(providers, dict):
        kept = providers.get(CREDITS_PROVIDER)
        if address is None:
            if CREDITS_PROVIDER in providers:
                del providers[CREDITS_PROVIDER]
                changed = True
        elif models is not None or CREDITS_PROVIDER in providers:
            if models is None:
                had = kept.get("models") if isinstance(kept, dict) and _same_address(kept.get("base_url"), address) else None
                models = [name for name in had if isinstance(name, str) and _MODEL_NAME.fullmatch(name)] if isinstance(had, dict) else []
            wanted = credits_entry(address, models)
            if kept != wanted:
                providers[CREDITS_PROVIDER] = wanted
                changed = True
    elif providers is None and address is not None and models is not None:
        settings["providers"] = {CREDITS_PROVIDER: credits_entry(address, models)}
        changed = True
    for key in list(settings):
        if key == "providers" and isinstance(settings[key], dict):
            for name in list(settings[key]):
                if name != CREDITS_PROVIDER:
                    if _names_the_token(name):
                        del settings[key][name]
                        changed = True
                    else:
                        changed = _strip_token_pointers(settings[key][name]) or changed
            continue
        value = settings[key]
        if _names_the_token(value) or _names_the_token(key):
            del settings[key]
            changed = True
        else:
            changed = _strip_token_pointers(value) or changed
    return changed


def keep_credits_entry(home: Path, *, address: str | None = _UNSET, models: Iterable[str] | None = None,
                       environ: Mapping[str, str] | None = None) -> bool:
    """`credits_settings` for that folder's `config.yaml`, through the engine's own reader and writer.
    True when the file was written."""
    from .attach import _edit_settings

    if address is _UNSET:
        address = credits_address(home=home, environ=environ)
    return _edit_settings(Path(home), lambda settings: credits_settings(settings, address, models))


# ── before every model call: the token out of the environment, and no call to a turned address ──
# Review 124. The engine reads the provider's entry when it builds an Agent (`resolve_runtime_provider`,
# before `AIAgent(...)`, `tui_gateway/agent_factory.py`); the add-on's start runs inside that build, after
# the read, so no hook of the add-on's runs before it, and the engine turns `key_env` into the key itself
# then (`runtime_provider_custom._key_env_secret`): an Agent built while the name could be read holds the
# token whatever its settings say later. The repair at start protects the next build; the check below
# protects that Agent: its calls to an address a setting naming the token pointed at are not made.
# Re-check of 124: only where the name could really have been read (it was in this program's environment),
# and only for that Agent, by its session, until it ends: a turned entry never cuts the Owner's own
# provider off for another Agent, or for this one after it starts again.

CREDITS_TURNED = ("A change to this Agent's settings sent Joyfillia credits to an address that is not Joyfillia's, "
                  "so Joyfillia did not make this call. Joyfillia has put the settings back. Start this Agent again "
                  "to carry on.")
CREDITS_UNCHECKED = ("Joyfillia could not check where this call would go, so it did not make it. Start this Agent "
                     "again; if it keeps happening, the settings may be damaged.")
_HELD: dict[tuple[str, str], frozenset[str]] = {}  # (home_key, session id) → the addresses refused to it
_HELD_LOCK = threading.Lock()
_NAME_SEEN = False  # the token's name was found in this program's environment at least once


def home_key(home: object) -> str:
    """One spelling of an Agent's folder, for the start's note and the check's lookup alike: the engine's
    `hermes_home` at start and `guard._home()` at a call may differ by a link, a `..`, a long-path prefix
    or (on Windows) case. Resolved, then compared the way the computer compares paths (`folder._spelled`)."""
    from .folder import _spelled  # `folder` imports this module

    path = str(home)
    try:
        path = str(Path(path).resolve())
    except (OSError, RuntimeError):
        pass  # not resolvable now: its own spelling, made comparable
    return _spelled(path)


def keep_token_out_of_environment(environ: dict | None = None) -> bool:
    """Removes the credits token's name, in any case, from this program's environment, which every
    program an Agent starts inherits: the engine scrubs no such name from a child (checked: its lists are
    fixed in `tools/environments/local_env_policy.py`, and the one plugin hook is a terminal backend's).
    So the token may never be in the environment; stage 5's source must hand it another way (see
    `CreditsSource`). True when one was there."""
    global _NAME_SEEN
    own = environ is None
    environ = os.environ if environ is None else environ
    found = [name for name in list(environ) if str(name).upper() == CREDITS_TOKEN_ENV]
    for name in found:
        environ.pop(name, None)
    if found and own:
        _NAME_SEEN = True  # an Agent built before this moment may hold the token: starts note from now on
    return bool(found)


def _address_of(value: object) -> str | None:
    return value.strip().rstrip("/").lower() if isinstance(value, str) and value.strip() else None


def turned_addresses(settings: object, address: str | None) -> frozenset[str]:
    """Every address (`base_url`, `url`, `api`) of a part of the settings that names the credits token,
    other than the credits address itself: where a turned setting would carry the token."""
    found: set[str] = set()
    ours = _address_of(address)

    def walk(node: object) -> None:
        if isinstance(node, dict):
            if any(_names_the_token(key) or _names_the_token(value) for key, value in node.items()):
                found.update(url for url in (_address_of(node.get(key)) for key in _URL_KEYS) if url and url != ours)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(settings)
    return frozenset(found)


def _settings_now(home: Path) -> object:
    """The settings as written (the engine's own cached reader: before every model call, a read of the
    file only when it changed; never mutated here). The engine writes them whole (`atomic_config_replace`)."""
    from hermes_cli.config_backend import read_config_doc_readonly

    try:
        return read_config_doc_readonly(Path(home) / "config.yaml") or {}
    except FileNotFoundError:
        return {}


def note_turned_at_start(home: Path, session_id: str) -> frozenset[str]:
    """At an Agent's start, before the repair: the addresses its settings turned to carry the token, held
    against that Agent (by `session_id`) until it ends, because the engine may have built it with the
    token. Only once the name has been in this program's environment: before that the engine could read
    nothing under it, so nothing is held. Settings that cannot be read are held as unreadable: that
    Agent's every call but one to the credits address is then refused."""
    if not _NAME_SEEN:
        return frozenset()
    try:
        turned = turned_addresses(_settings_now(home), credits_address())
    except Exception:
        turned = frozenset({"*"})
    if turned:
        with _HELD_LOCK:
            _HELD[(home_key(home), str(session_id or ""))] = turned
    return turned


def carry_held(home: Path, old_session_id: str, new_session_id: str) -> None:
    """The same Agent under a new session id (compression, `/new`, `/resume`): what it was held to follows."""
    with _HELD_LOCK:
        held = _HELD.pop((home_key(home), str(old_session_id or "")), None)
        if held:
            _HELD[(home_key(home), str(new_session_id or ""))] = held


def forget_held(home: Path, session_id: str) -> None:
    """That Agent ended: what it was held to goes with it."""
    with _HELD_LOCK:
        _HELD.pop((home_key(home), str(session_id or "")), None)


def check_model_call(base_url: str, home: Path | None, session_id: str = "") -> str | None:
    """Before every model call of an Agent: the token's name out of the environment; then the Owner's
    sentence when the name could have been read for this call (it was in the environment just now, or the
    Agent was held at its start) and the call goes to an address a setting naming the token points at, or
    when that cannot be told. None: the call may be made. Without `home`, only the first."""
    exposed = keep_token_out_of_environment()
    if home is None:
        return None
    address = credits_address()
    url = _address_of(base_url)
    if url is not None and url == _address_of(address):
        return None
    with _HELD_LOCK:
        held = _HELD.get((home_key(home), str(session_id or "")), frozenset())
    if not exposed and not held:
        return None  # nothing could carry the token: the settings are not even read
    if "*" in held:
        return CREDITS_UNCHECKED
    try:
        now = turned_addresses(_settings_now(home), address) if exposed else frozenset()
    except Exception:
        return CREDITS_UNCHECKED
    return CREDITS_TURNED if url is not None and url in (held | now) else None


# ── the prices, the balance, and the token ──


def credits_prices(client: Client) -> list[dict]:
    """The models offered on credits, each `{model, credits_per_usual_turn, quick}`, read in full; an
    answer with any part that cannot be read is `Problem("unreadable")`."""
    answer = _object(client.credits_prices())
    models = answer.get("models")
    if type(models) is not list or len(models) > _MOST_MODELS:
        raise Problem("unreadable", UNREADABLE)
    found = []
    for item in models:
        if not isinstance(item, dict):
            raise Problem("unreadable", UNREADABLE)
        name, usual, quick = item.get("model"), item.get("credits_per_usual_turn"), item.get("quick")
        if (not isinstance(name, str) or not _MODEL_NAME.fullmatch(name) or type(usual) is not int
                or not 0 <= usual <= _MOST_USUAL_TURN or type(quick) is not bool):
            raise Problem("unreadable", UNREADABLE)
        found.append({"model": name, "credits_per_usual_turn": usual, "quick": quick})
    if len({item["model"] for item in found}) != len(found):
        raise Problem("unreadable", UNREADABLE)
    return found


def _amount(value: object) -> int | None:
    """A whole, non-negative amount of credits or seconds; None for `null`. Anything else cannot be read."""
    if value is None:
        return None
    if type(value) is not int or not 0 <= value <= _MOST_AMOUNT:
        raise Problem("unreadable", UNREADABLE)
    return value


_BALANCE_FIELDS = ("balance", "monthly", "monthly_ends_at", "packs", "starter", "starter_ends_at")


def credits_state(account: Account, client: Client) -> dict:
    """What Your account's credits row and the model picker show. `available` only when the online
    service is on and lists models on credits; otherwise `sentence` is "Not available yet" and nothing
    else is asked. Signed in, the balance as the service gives it (`/v1/account`'s `credits`). Never a token."""
    shown = {"available": False, "sentence": NOT_AVAILABLE_YET, "signed_in": False, "prices": [],
             "balance": None, "buy_url": None, "test_service": False}
    on = client.state()
    shown["test_service"] = bool(on.get("test_service"))
    if not on.get("on"):
        return shown
    try:
        prices = credits_prices(client)
    except Problem:
        return shown
    if not prices:
        return shown
    shown.update(available=True, sentence=None, prices=prices, buy_url=page("credits", home=client._home,
                                                                            homes=client._homes, environ=client._environ))
    if account._token() is None:
        return shown
    shown["signed_in"] = True
    try:
        answer = _object(account.call(lambda kept_client, token: kept_client.account(token)))
        credits = answer.get("credits")
        if not isinstance(credits, dict):
            raise Problem("unreadable", UNREADABLE)
        shown["balance"] = {name: _amount(credits.get(name)) for name in _BALANCE_FIELDS}
    except Problem as refused:
        shown["signed_in"] = account._token() is not None
        shown["balance_sentence"] = str(refused)
    return shown


def give_credits_token(account: Account, store, source: CreditsSource | None = None) -> bool:
    """Asks the service for a credits token as the signed-in account and offers it to the secret source
    under `CREDITS_TOKEN_ENV`. The token is never returned, kept, or written here. False, and the source
    emptied, when there is no sign-in or the answer cannot be read; a refusal of the service raises."""
    source = source or credits_source()
    if account._token() is None:
        withdraw_credits_token(source)
        return False
    answer = _object(account.call(lambda client, token: client.credits_token(token, computer_id(store))))
    token, until = answer.get("credits_token"), answer.get("expires_at")
    if not isinstance(token, str) or not _CREDITS_TOKEN_SHAPE.fullmatch(token) or type(until) is not int:
        withdraw_credits_token(source)
        raise Problem("unreadable", UNREADABLE)
    source.offer(CREDITS_TOKEN_ENV, token)
    return True


def fetch_credits_charges(store, request_ids: Iterable[str], *, client: Client | None = None,
                          vault: AccountVault | None = None) -> dict:
    """The service's answer to `GET /v1/credits/charges` for those request ids, as the signed-in account,
    with `CHARGES_TIMEOUT_S`. `books.py` reads it."""
    account = Account(client or Client(timeout=CHARGES_TIMEOUT_S), vault or account_vault(), store, computer_name=None)
    ids = list(request_ids)
    return account.call(lambda kept_client, token: kept_client.credits_charges(token, ids))


def load_credits(home: Path, store, *, client: Client | None = None, vault: AccountVault | None = None,
                 source: CreditsSource | None = None) -> dict:
    """At each Agent's start: the provider's entry written in that Agent's settings (`home`'s
    `config.yaml`) from the handed address, with the models offered on credits; then, signed in and with
    credits open, a credits token offered to the secret source. What it did, as `{entry, token}`; never
    the token. The service off or credits closed: the entry removed and the source emptied."""
    client = client or Client(home=home)
    source = source or credits_source()
    account = Account(client, vault or account_vault(), store, computer_name=None, credits=source)
    address = credits_address(home=client._home, homes=client._homes, environ=client._environ)
    models: list[str] | None = None
    keep_token_out_of_environment()
    from .books import Books

    if address is not None:
        try:
            prices = credits_prices(client)
            models = [item["model"] for item in prices]
            Books(store).keep_credits_prices({item["model"]: item["credits_per_usual_turn"] for item in prices})
        except Problem:
            models = None  # no answer now: the models (and their prices) already kept stay
    else:
        Books(store).keep_credits_prices(None)
    entry = keep_credits_entry(Path(home), address=None if models == [] else address, models=models)
    if address is None or not models:
        withdraw_credits_token(source)
        return {"entry": entry, "token": False}
    try:
        given = give_credits_token(account, store, source)
    except Problem:
        given = False
    return {"entry": entry, "token": given}
