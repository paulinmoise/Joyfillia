"""Live links (stage 7, phase 11, brief 135): what runs on this computer, shown to people with the link and
its password, for a few hours, while Joyfillia is open.

**The one rule: a visitor reaches one program on this computer and nothing else.** The add-on connects
outward to the service's relay (`online.Client.live_next` / `live_answer`); nothing is opened on this
computer. Each visitor request, after the service has checked the password, is passed to one loopback
address and one port, chosen when the link starts, and to nothing else. Everything this module cannot
read whole is refused, never let through.

**Which port may be shown** (`target(port)`, the dialog's data and the Agent's card): a port from
LOWEST_PORT to 65535, not a debugger's (`REFUSED_PORTS`), on which exactly one program listens, on a
loopback or an any-address socket, read with the engine's process library. That program is named
(`Target.program`) and must not be:
  - this process or one above it (the engine that runs this, the app that started it, the app's debug port);
  - the app's own (`APP_NAMES`) or an engine's program (its command line names `ENGINE_TOKENS`; read only
    to match, never kept or shown).
Two programs on the port, a socket that is neither loopback nor any-address, a name or a start time that
cannot be read: refused.

**Start** (`start`) takes the program the Owner was shown; when the port's program is another now, nothing
is opened. The link remembers that program by its process id and start time, and every visitor request
checks again that the same process is still the only one listening there; when it is not, the visitor gets
an answer from Joyfillia and the program on the port gets nothing.

**What goes through** is an allow-list, both ways:
  - a request's method (`METHODS`), its path (one `/` first, printable ASCII, no `#`, PATH_MAX at most),
    and its headers (`REQUEST_HEADERS`; any other is dropped). A request that names a host
    (`HOST_HEADERS`, or a path with a scheme or `//` first) is refused whole. The program always reads
    `Host: localhost:<port>`.
  - an answer's headers (`ANSWER_HEADERS`; any other is dropped). Nothing that could set something for
    another site goes back: `Set-Cookie` only without `Domain` (one, as the contract's headers are one
    value per name), `Location` only a path, or the same program's address turned into its path; never
    `Access-Control-*`, `Strict-Transport-Security`, `Clear-Site-Data`, `Link` or `Alt-Svc`.

**How it ends.** At the hours chosen, counted on this computer's clock from the start: checked before every
request is passed on, and no wait at the relay outlasts it. "Stop now" (`stop`) first marks the link
stopped here, so nothing more is passed on even when the service cannot be reached, then closes it at the
service. A link the service ended (`410`) ends here. At its end a link is closed at the service once.

**The password** is sent once, when the link opens (the contract); the service keeps only a slow salted
hash and closes the link after five wrong tries. Here it is held in this process's memory only, for the
dialog to show again while the link runs, with the link's ticket (never shown, never written down).

**An Agent's request** is the tool `show_live` (`LIVE_TOOL`, handled by `use_tool`). `outside.py` reads it as
a send: the guard asks the Owner on the Approvals screen, and the card names the port, the program and the
hours, or says it cannot be approved (`outside.live_shown_whole`) and this module refuses it. At the yes,
nothing is opened unless the program on the port is the one the card named. The Agent is told the link, the
password and when it ends.

**For the screens and the phases after this one** (the doors are under `/online/live` in `plugin_api.py`):
`target(port)`, `suggest_password()`, `start(account, client, port=, program=, hours=, password=, title=)`,
`stop(account, link_id)`, `running()`; each link as `shown(link)`. A refusal is `online.Problem` with the
add-on's own sentence. Known limit: the relay runs in the process that opened the link and ends with it;
the service still lists the link until its end, and Stop now closes it there.
"""

from __future__ import annotations

import base64
import http.client
import ipaddress
import json
import os
import re
import socket
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

from . import online
from . import outside
from . import secretscan as scan

TOOL_NAME = outside.LIVE_TOOL_NAME
HOURS = (1, 2, 4, 8)
LOWEST_PORT = 1024
REFUSED_PORTS = frozenset({9222, 9229})
"""Debuggers' usual ports (the browser's and the script engine's): never shown, whoever listens."""
APP_NAMES = frozenset({"joyfillia", "electron"})
ENGINE_TOKENS = frozenset({"hermes", "hermes-agent", "hermes-acp", "hermes_cli.main", "hermes_cli/main.py",
                           "tui_gateway"})
PASSWORD_MIN, PASSWORD_MAX = 8, 128
PATH_SHOWN_MAX = 1024
"""Longest full path of a program this module will name."""
TITLE_MAX = 200

METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"})
PATH_MAX = 8192
REQUEST_HEADERS = frozenset({
    "accept", "accept-encoding", "accept-language", "cache-control", "content-type", "cookie", "if-match",
    "if-modified-since", "if-none-match", "if-range", "if-unmodified-since", "pragma", "range", "user-agent",
    "x-requested-with",
})
HOST_HEADERS = frozenset({"host", "x-forwarded-host", "forwarded", "x-forwarded-server", "x-host", "x-original-host",
                          ":authority"})
ANSWER_HEADERS = {name.lower(): name for name in (
    "Content-Type", "Content-Encoding", "Content-Language", "Content-Disposition", "Content-Range", "Accept-Ranges",
    "Cache-Control", "ETag", "Last-Modified", "Expires", "Vary", "Location", "Set-Cookie",
    "Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy",
)}
HEADERS_MAX = 50
HEADER_VALUE_MAX = 8192
BODY_MAX = 10 * 1024 * 1024
"""Largest visitor body passed on (the stand-in reads 10 MB at most)."""
ANSWER_BODY_MAX = 25 * 1024 * 1024
"""Largest answer passed back: the contract's 36 MB body holds 25 MB in base64."""
FORWARD_TIMEOUT_S = 25.0
"""How long the program may take to answer; the visitor waits 30 seconds at most at the service."""
WAIT_S = 20.0
"""How long one wait at the relay may last (the contract allows 25)."""
WORKERS = 4
"""Requests passed on at once for one link."""
STOP_WITHIN_S = 5.0
WATCH_S = 1.0
"""How often a link's watcher reads its stop flag and cuts off what is past its deadline."""
ACCEPT_TRIES = 20
"""How many times the process holding the program's end of a new connection is looked for (50 ms apart)."""
LIVE_WAIT_EXTRA_S = online.LIVE_WAIT_EXTRA_S
LINK_KEY = "live.link:"
"""The store's settings: one record per running link (never its ticket or its password)."""
STOP_KEY = "live.stop:"
"""The store's settings: Stop pressed for a link, in any process."""

NOT_A_PORT = f"Name a port from {LOWEST_PORT} to 65535."
DEBUG_PORT = "That port is a debugger's, so it cannot be shown live."
NOTHING_THERE = "No program is listening on that port on this computer."
TWO_PROGRAMS = "More than one program is listening on that port, so Joyfillia cannot say which one visitors would reach."
NOT_LOOPBACK = "The program on that port listens on another address of this computer, so it cannot be shown live."
UNREAD = "Joyfillia cannot tell which program is listening on that port, so it cannot be shown live."
ENGINE_PORT = "That port is Joyfillia's own, so it cannot be shown live."
NOT_SHOWN = "The program on that port is not the one you were shown. Nothing was opened. Look again, then start."
HOURS_SENTENCE = "Choose 1, 2, 4 or 8 hours."
PASSWORD_SENTENCE = f"A password is {PASSWORD_MIN} to {PASSWORD_MAX} characters, on one line."
TITLE_SENTENCE = f"Give the link a title of one line, {TITLE_MAX} characters at most."
TITLE_SECRET = "The title looks like it holds a key or a password, so nothing was opened. Change the title."
FREE_LIMIT = "On Free one live link is open at a time. Stop it, or get Pro."
PRO_LIMIT = "25 live links are open at once. Stop one first."
NOT_OPEN = "That live link is not one Joyfillia knows."

ENDED_PAGE = b"This live link has ended."
REFUSED_PAGE = b"Joyfillia does not pass this request on."
GONE_PAGE = b"The program this live link shows is no longer on its port."
SILENT_PAGE = b"The program this live link shows did not answer."
TOO_LARGE_PAGE = b"The program's answer is too large to pass on."
STORE_SENTENCE = "Joyfillia could not keep this live link in its store, so nothing was opened. Try again."

_LINK_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
_TICKET = re.compile(r"live_[A-Za-z0-9_-]{16,256}")
_URL = re.compile(r"https?://[!-~]{1,2000}")
_HEADER_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]{1,100}")
_PATH = re.compile(r"/(?!/)[!-~]*")
_PROGRAM = re.compile(r"[A-Za-z0-9._ +()-]{1,64}")
_EXTENSIONS = (".exe", ".cmd", ".bat", ".com")

_WORDS = (
    "acorn amber apple apricot aspen autumn badger basil beach berry birch bloom breeze brook cactus candle canyon "
    "cedar cherry cider clover cloud cobalt comet coral cotton crane daisy delta dune ember fern fig finch fjord "
    "flint forest fox frost garden ginger glade granite grape harbor hazel heron honey indigo iris ivy jade juniper "
    "kettle kiwi lagoon lake lantern lemon lilac lily linen lotus maple marble meadow melon mint misty moss "
    "nectar nutmeg oak ocean olive orchid otter owl peach pearl pebble pepper pine plum pond poppy prairie quail "
    "quartz rain raven reef ripple river robin rose sage sand sapphire shell sierra slate snow sparrow spruce "
    "stone storm sunny swan thistle thyme tide tulip velvet violet walnut willow wren yarrow zephyr"
).split()


def _clock() -> float:
    return time.monotonic()


# ── which program is on a port ───────────────────────────────────────────────


@dataclass(frozen=True)
class Listener:
    """One listening socket on the port: its process, its address, and what that process is."""

    pid: int
    ip: str
    name: str
    """The program's name as the system gives it; '' when it cannot be read."""
    created: float | None
    """The process's start time, so a process id used again is not taken for the same program."""
    kind: str = ""
    """'' for any program; 'this' for this process or one above it; 'app' for the app's own; 'engine'
    for an engine's program; 'unread' when what it is cannot be read."""
    path: str = ""
    """The program's full path as the system gives it; '' when it cannot be read."""


@dataclass(frozen=True)
class Target:
    """What a live link on this port would show: the address the program is reached on, and its name."""

    port: int
    ip: str
    program: str
    pid: int
    created: float
    path: str = ""
    """The program's full path, shown beside its name."""

    @property
    def address(self) -> str:
        return f"localhost:{self.port}"

    def as_dict(self) -> dict:
        return {"address": self.address, "port": self.port, "program": self.program, "path": self.path}


class _Unread(Exception):
    pass


def _stem(name: str) -> str:
    base = name.replace("\\", "/").rsplit("/", 1)[-1]
    for extension in _EXTENSIONS:
        if base.lower().endswith(extension):
            return base[: -len(extension)]
    return base


def _above_me() -> frozenset[int]:
    """This process and every process above it. Raises _Unread when they cannot be read."""
    try:
        import psutil

        me = psutil.Process()
        return frozenset({me.pid, *(parent.pid for parent in me.parents())})
    except Exception as error:
        raise _Unread from error


def _is_engine(argv: list[str]) -> bool:
    for token in argv:
        lower = token.replace("\\", "/").lower()
        if _stem(lower) in ENGINE_TOKENS or lower in ENGINE_TOKENS or lower.endswith("/hermes_cli/main.py") \
                or lower.startswith("tui_gateway."):
            return True
    return False


def _kind(pid: int, name: str, above: frozenset[int]) -> str:
    if pid in above:
        return "this"
    if _stem(name).lower() in APP_NAMES:
        return "app"
    try:
        import psutil

        argv = psutil.Process(pid).cmdline()
    except Exception:
        return "unread"
    if not isinstance(argv, list) or not all(isinstance(one, str) for one in argv):
        return "unread"
    return "engine" if _is_engine(argv) else ""


def _listeners(port: int) -> list[Listener]:
    """Every socket listening on `port` on this computer, with its process. Raises _Unread when the system's
    list cannot be read, or a listening socket's process cannot be told."""
    try:
        import psutil

        sockets = psutil.net_connections(kind="tcp")
    except Exception as error:
        raise _Unread from error
    above = _above_me()
    found: list[Listener] = []
    for one in sockets:
        if one.status != "LISTEN" or not one.laddr or one.laddr.port != port:
            continue
        if not isinstance(one.pid, int):
            raise _Unread  # a listener whose process the system does not say
        try:
            process = psutil.Process(one.pid)
            name, created = process.name(), process.create_time()
        except Exception:
            name, created = "", None
        try:
            path = psutil.Process(one.pid).exe()
        except Exception:
            path = ""
        found.append(Listener(one.pid, str(one.laddr.ip), name if isinstance(name, str) else "",
                              created if isinstance(created, float) else None, _kind(one.pid, name or "", above),
                              path if isinstance(path, str) else ""))
    return found


def _whole_port(port: object) -> int:
    if type(port) is not int or not LOWEST_PORT <= port <= 65535:
        raise online.Problem("port", NOT_A_PORT)
    return port


def _reached_on(ip: str) -> str | None:
    """The loopback address a program listening on `ip` is reached on, or None when it is not this computer's own."""
    try:
        address = ipaddress.ip_address(ip.split("%", 1)[0])
    except ValueError:
        return None
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if address.is_loopback or address.is_unspecified:
        return "127.0.0.1" if address.version == 4 else "::1"
    return None


def target(port: object) -> Target:
    """The program a live link on `port` would show, or `online.Problem` with the sentence why not."""
    port = _whole_port(port)
    if port in REFUSED_PORTS:
        raise online.Problem("debug_port", DEBUG_PORT)
    try:
        found = _listeners(port)
    except _Unread:
        raise online.Problem("unread", UNREAD) from None
    if not found:
        raise online.Problem("nothing_there", NOTHING_THERE)
    if any(one.kind in ("this", "app", "engine") for one in found):
        raise online.Problem("engine_port", ENGINE_PORT)
    if len({one.pid for one in found}) != 1:
        raise online.Problem("two_programs", TWO_PROGRAMS)
    first = found[0]
    if any(one.kind == "unread" or not one.name or one.created is None or not _readable_path(one.path)
           for one in found):
        raise online.Problem("unread", UNREAD)
    reached = {_reached_on(one.ip) for one in found}
    if None in reached:
        raise online.Problem("not_loopback", NOT_LOOPBACK)
    ip = "127.0.0.1" if "127.0.0.1" in reached else "::1"
    program = _stem(first.name)
    if not _PROGRAM.fullmatch(program):
        raise online.Problem("unread", UNREAD)
    return Target(port, ip, program, first.pid, first.created, first.path)


def _readable_path(path: object) -> bool:
    return isinstance(path, str) and 0 < len(path) <= PATH_SHOWN_MAX and path.isprintable()


def same_path(shown: object, now: str) -> bool:
    """The full path shown is the program's now (letter case aside on Windows)."""
    return isinstance(shown, str) and bool(shown) and os.path.normcase(shown) == os.path.normcase(now)


def _seen_for_card(port: int) -> dict:
    """What is on `port` now, for the Approval card (`outside.LIVE_SEEN`): the program and its full path."""
    return target(port).as_dict()


outside.LIVE_SEEN = _seen_for_card


def same_program(shown: object, now: str) -> bool:
    return isinstance(shown, str) and shown.strip().casefold() == now.casefold()


def _still_there(link: Live) -> bool:
    """The process the link started with is still the only one listening on its port."""
    try:
        now = target(link.port)
    except online.Problem:
        return False
    return now.pid == link.pid and now.created == link.created and now.ip == link.ip


# ── a request on its way in, an answer on its way out ────────────────────────


@dataclass(frozen=True)
class Passed:
    """What the relay answers a visitor: a status, the headers allowed back, the body."""

    status: int
    headers: dict
    body: bytes
    reached: bool = False
    """Whether the program on the port was asked."""


def _refused(status: int, page: bytes) -> Passed:
    return Passed(status, {"Content-Type": "text/plain; charset=utf-8"}, page)


def _one_line(value: object) -> bool:
    return isinstance(value, str) and len(value) <= HEADER_VALUE_MAX and not any(
        ord(ch) < 32 and ch != "\t" or ord(ch) == 127 for ch in value)


def _request(item: dict, port: int) -> tuple[str, str, dict, bytes] | None:
    """The method, path, headers and body to pass on, or None when the request cannot go through."""
    method, path, headers, body = item.get("method"), item.get("path"), item.get("headers", {}), item.get("body", "")
    if not isinstance(method, str) or method not in METHODS:
        return None
    if not isinstance(path, str) or len(path) > PATH_MAX or not _PATH.fullmatch(path) or "#" in path:
        return None
    if not isinstance(headers, dict) or len(headers) > HEADERS_MAX:
        return None
    passed = {"Host": f"localhost:{port}"}
    for name, value in headers.items():
        if not isinstance(name, str) or not _HEADER_NAME.fullmatch(name.lstrip(":")) or not _one_line(value):
            return None
        lower = name.lower()
        if lower in HOST_HEADERS:
            return None  # a host named by the visitor's side: never passed on, never mended
        if lower in REQUEST_HEADERS:
            passed[name] = value
    if not isinstance(body, str):
        return None
    try:
        raw = base64.b64decode(body, validate=True) if body else b""
    except ValueError:
        return None
    if len(raw) > BODY_MAX:
        return None
    return method, path, passed, raw


def _location(value: str, port: int, prefix: str) -> str | None:
    """A redirect only within the program, under the link's own prefix: a path, or the program's own
    address turned into its path. A relative path stays relative."""
    if "\\" in value or value.startswith("//"):
        return None
    try:
        parts = urlsplit(value)
        if not parts.scheme and not parts.netloc:
            return prefix + value[1:] if value.startswith("/") else value
        if parts.scheme in ("http", "https") and parts.hostname in ("localhost", "127.0.0.1", "::1") \
                and parts.port == port and not parts.username and not parts.password:
            return prefix + (parts.path or "/")[1:] + (f"?{parts.query}" if parts.query else "")
    except ValueError:
        return None
    return None


_COOKIE_DOMAIN = re.compile(r";\s*domain\s*=", re.IGNORECASE)


def _cookie(value: str, prefix: str) -> str | None:
    """A host-only cookie, its Path put under the link's own prefix (one is given when it had none), so one
    link's program cannot set or read another link's cookies where links share a host."""
    if _COOKIE_DOMAIN.search(value):
        return None
    head, *attributes = value.split(";")
    path = "/"
    kept = []
    for attribute in attributes:
        name, _eq, given = attribute.strip().partition("=")
        if name.strip().lower() == "path":
            path = given.strip() if given.strip().startswith("/") else "/"
        elif attribute.strip():
            kept.append(attribute.strip())
    cookie = "; ".join([head.strip(), *kept, f"Path={prefix}{path[1:]}"])
    return cookie if _one_line(cookie) else None


def _answer_headers(given: list[tuple[str, str]], port: int, prefix: str = "/") -> dict:
    """The answer's headers that may go back to the visitor, in their usual spelling."""
    kept: dict[str, str] = {}
    for name, value in given:
        lower = name.lower() if isinstance(name, str) else ""
        spelled = ANSWER_HEADERS.get(lower)
        if spelled is None or not _one_line(value):
            continue
        if lower == "set-cookie":
            value = None if spelled in kept else _cookie(value, prefix)
            if value is None:
                continue  # one host-only cookie: one value per name is all the contract carries
        elif lower == "location":
            value = _location(value, port, prefix)
            if value is None or spelled in kept:
                continue
        elif spelled in kept:
            value = kept[spelled] + ", " + value
            if len(value) > HEADER_VALUE_MAX:
                continue
        kept[spelled] = value
    return kept


def _prefix(url: str) -> str:
    """The path the service serves the link under ("/<link id>/" where links share a host, "/" on a host of its own)."""
    path = urlsplit(url).path or "/"
    return path if path.endswith("/") else path + "/"


class _Connection(http.client.HTTPConnection):
    """A connection that keeps its socket until this module closes it, so the time limit and Stop can still
    reach it once the program's answer has begun (`http.client` lets go of it then)."""

    def close(self) -> None:
        pass

    def end(self) -> None:
        super().close()


def _connection(ip: str, port: int) -> _Connection:
    """The one connection a visitor request is passed on through: the link's loopback address and port."""
    return _Connection(ip, port, timeout=FORWARD_TIMEOUT_S)


def _plain_ip(ip: str) -> str:
    try:
        address = ipaddress.ip_address(ip.split("%", 1)[0])
    except ValueError:
        return ip
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return str(address)


def _accepted_by(sock: socket.socket) -> tuple[int, float] | None:
    """The process, and its start time, that holds the other end of this connection on this computer; None
    when it cannot be told. Asked a few times: a connection not yet taken by its program has no process."""
    try:
        import psutil

        mine = (_plain_ip(sock.getsockname()[0]), sock.getsockname()[1])
        theirs = (_plain_ip(sock.getpeername()[0]), sock.getpeername()[1])
        for _ in range(ACCEPT_TRIES):
            for one in psutil.net_connections(kind="tcp"):
                if (one.laddr and one.raddr and (_plain_ip(one.laddr.ip), one.laddr.port) == theirs
                        and (_plain_ip(one.raddr.ip), one.raddr.port) == mine and isinstance(one.pid, int)):
                    return one.pid, psutil.Process(one.pid).create_time()
            time.sleep(0.05)
    except Exception:
        return None
    return None


def _ask_program(link: Live, method: str, path: str, headers: dict, body: bytes) -> Passed:
    """Asks the one program of the link, on its one address and port. The whole exchange has one deadline,
    FORWARD_TIMEOUT_S, checked before every read; the link's watcher also cuts it off at that deadline, and at
    once on Stop. Nothing is sent before the connection is known to be taken by the link's own program."""
    deadline = _clock() + FORWARD_TIMEOUT_S
    conn = _connection(link.ip, link.port)
    sock = None
    try:
        conn.connect()
        sock = conn.sock  # kept: the connection lets go of it once an answer that closes it has begun
        link._begin(sock, deadline)
        if link.ended():
            return _refused(410, ENDED_PAGE)
        if _accepted_by(sock) != (link.pid, link.created):
            return _refused(502, GONE_PAGE)
        if link.ended():
            return _refused(410, ENDED_PAGE)
        conn.request(method, path, body=body if body or method in ("POST", "PUT", "PATCH") else None, headers=headers)
        sock.settimeout(max(0.01, deadline - _clock()))
        answer = conn.getresponse()
        chunks, size = [], 0
        while method != "HEAD":
            left = deadline - _clock()
            if left <= 0:
                return _refused(504, SILENT_PAGE)
            sock.settimeout(left)
            chunk = answer.read1(64 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > ANSWER_BODY_MAX:
                return _refused(502, TOO_LARGE_PAGE)
            chunks.append(chunk)
        if link.ended():
            return _refused(410, ENDED_PAGE)
        status = answer.status if 200 <= answer.status <= 599 else 502
        return Passed(status, _answer_headers(answer.getheaders(), link.port, link.prefix), b"".join(chunks), True)
    except (OSError, http.client.HTTPException, ValueError):
        if link.ended():
            return _refused(410, ENDED_PAGE)
        return _refused(504 if _clock() >= deadline else 502, SILENT_PAGE)
    finally:
        if sock is not None:
            link._done(sock)
        conn.end()


def handle(link: Live, item: object) -> Passed:
    """One visitor request, as the relay handed it: passed on only to the link's program, and only while
    the link runs (not ended, not stopped from any process) and that program is still the one on the port."""
    if link.ended() or _stop_asked(link):
        link._stopped.set()
        return _refused(410, ENDED_PAGE)
    request = _request(item, link.port) if isinstance(item, dict) else None
    if request is None:
        return _refused(400, REFUSED_PAGE)
    if not _still_there(link):
        return _refused(502, GONE_PAGE)
    if link.ended():
        return _refused(410, ENDED_PAGE)
    return _ask_program(link, *request)


# ── one open link ────────────────────────────────────────────────────────────


@dataclass(eq=False)
class Live:
    """A live link opened from this process. The ticket and the password are never written down."""

    id: str
    url: str
    ends_at: int
    hours: int
    title: str
    port: int
    ip: str
    program: str
    pid: int
    created: float
    deadline: float
    password: str = field(repr=False)
    _ticket: str = field(repr=False, default="")
    _account: Any = field(repr=False, default=None)
    _client: Any = field(repr=False, default=None)
    path: str = ""
    by: str = ""
    """'' when the Owner opened it; the Agent's name when an Agent did."""
    _store: Any = field(repr=False, default=None)
    """This link's own handle on the store, open for its life: its record and its stop flag are there."""
    _stopped: threading.Event = field(default_factory=threading.Event, repr=False)
    _closed: threading.Event = field(default_factory=threading.Event, repr=False)
    _workers: list = field(default_factory=list, repr=False)
    _inflight: dict = field(default_factory=dict, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @property
    def prefix(self) -> str:
        return _prefix(self.url)

    def ended(self) -> bool:
        return self._stopped.is_set() or _clock() >= self.deadline

    def _begin(self, sock: socket.socket, deadline: float) -> None:
        with self._lock:
            self._inflight[id(sock)] = (sock, deadline)

    def _done(self, sock: socket.socket) -> None:
        with self._lock:
            self._inflight.pop(id(sock), None)

    def _cut_off(self, *, all_of_them: bool) -> None:
        """Ends the connections to the program that are past their deadline, or every one of them."""
        now = _clock()
        with self._lock:
            ending = [sock for sock, deadline in self._inflight.values() if all_of_them or now >= deadline]
        for sock in ending:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def __reduce__(self):
        raise TypeError("A live link is not copied.")


_OPEN: dict[str, Live] = {}
_OPEN_LOCK = threading.Lock()


def _books(store):
    from .books import Books

    return Books(store)


def _stop_asked(link: Live) -> bool:
    """Whether Stop was pressed for this link in any process (its flag in the store). A store that cannot be
    read counts as Stop: nothing is passed on that cannot be checked."""
    if link._store is None:
        return False
    try:
        return _books(link._store).setting(STOP_KEY + link.id) is not None
    except Exception:
        return True


def _record(link: Live) -> str:
    return json.dumps({"id": link.id, "url": link.url, "ends_at": link.ends_at, "hours": link.hours,
                       "title": link.title, "port": link.port, "program": link.program, "path": link.path,
                       "by": link.by})


def shown(link: Live) -> dict:
    """What the dialog shows of a running link. Never the ticket."""
    return {"id": link.id, "url": link.url, "ends_at": link.ends_at, "hours": link.hours, "title": link.title,
            "address": f"localhost:{link.port}", "port": link.port, "program": link.program, "path": link.path,
            "by": link.by, "password": link.password}


def _kept(raw: object) -> dict | None:
    try:
        kept = json.loads(raw) if isinstance(raw, str) else None
    except ValueError:
        return None
    if not isinstance(kept, dict):
        return None
    texts = ("id", "url", "title", "program", "path", "by")
    if not all(isinstance(kept.get(name), str) for name in texts) or not all(
            type(kept.get(name)) is int for name in ("ends_at", "hours", "port")):
        return None
    if not _LINK_ID.fullmatch(kept["id"]) or not _URL.fullmatch(kept["url"]):
        return None
    return {name: kept[name] for name in (*texts, "ends_at", "hours", "port")}


def running(store=None) -> list[dict]:
    """The live links running, the newest last. With `store`, every link opened from any of this
    computer's processes (an Agent's too), as each keeps its record there; the password only of those
    opened in this process (it is never written down). Without it, this process's own."""
    with _OPEN_LOCK:
        here = {one.id: one for one in _OPEN.values() if not one.ended()}
    if store is None:
        return [shown(one) for one in here.values()]
    books = _books(store)
    links = []
    now = time.time()
    for key, raw in store.read("SELECT key, value FROM settings WHERE key LIKE ? ORDER BY rowid", (LINK_KEY + "%",)):
        kept = _kept(raw)
        if kept is None or kept["id"] != key[len(LINK_KEY):] or kept["ends_at"] <= now:
            continue
        if books.setting(STOP_KEY + kept["id"]) is not None:
            continue
        mine = here.get(kept["id"])
        links.append({**kept, "address": f"localhost:{kept['port']}", "password": mine.password if mine else ""})
    return links


def suggest_password() -> str:
    """A password made up for the Owner, easy to read out: two words and a number ("plum-river-42")."""
    return f"{secrets.choice(_WORDS)}-{secrets.choice(_WORDS)}-{secrets.randbelow(90) + 10}"


def _hours(hours: object) -> int:
    if type(hours) is not int or hours not in HOURS:
        raise online.Problem("hours", HOURS_SENTENCE)
    return hours


def _password(password: object) -> str:
    if not isinstance(password, str) or not PASSWORD_MIN <= len(password) <= PASSWORD_MAX \
            or not password.isprintable() or password != password.strip():
        raise online.Problem("password", PASSWORD_SENTENCE)
    return password


def _title(title: object) -> str | None:
    if title is None:
        return None
    if not isinstance(title, str) or not title.strip() or len(title) > TITLE_MAX or not title.isprintable():
        raise online.Problem("title", TITLE_SENTENCE)
    sent = outside.live_title(title)
    if scan.check_text("title", sent):
        raise online.Problem("title_secret", TITLE_SECRET)
    return sent


def _calling(account, work):
    try:
        return account.call(work)
    except online.Problem as refused:
        words = {"free_limit": FREE_LIMIT, "pro_limit": PRO_LIMIT}.get(refused.code)
        if words:
            worded = online.Problem(refused.code, words, status=refused.status, extra=refused.extra)
            worded.sent_with = refused.sent_with
            raise worded from None
        raise


def _opened(answer: object) -> tuple[str, str, str, int]:
    if not isinstance(answer, dict):
        raise online.Problem("unreadable", online.UNREADABLE)
    link_id, url, ticket, ends_at = (answer.get(name) for name in ("id", "url", "ticket", "ends_at"))
    if (not isinstance(link_id, str) or not _LINK_ID.fullmatch(link_id) or not isinstance(url, str)
            or not _URL.fullmatch(url) or not isinstance(ticket, str) or not _TICKET.fullmatch(ticket)
            or type(ends_at) is not int or ends_at < 0):
        raise online.Problem("unreadable", online.UNREADABLE)
    return link_id, url, ticket, ends_at


def start(account, client, store, *, port: object, program: object, path: object, hours: object,
          password: object, title: object = None, by: str = "") -> dict:
    """Opens a live link to the program on `port`, which must be `program` at `path`, the one the Owner was
    shown. Its record goes in `store` (a handle of its own is opened on `store.folder` for the link's life),
    so the dialog in any process lists it and Stop there ends it here. Returns `shown(link)`. Nothing is
    sent when anything here refuses."""
    hours, password, title = _hours(hours), _password(password), _title(title)
    now = target(port)
    if not same_program(program, now.program) or not same_path(path, now.path):
        raise online.Problem("not_shown", NOT_SHOWN)
    try:
        own = type(store)(store.folder)
    except Exception:
        raise online.Problem("store", STORE_SENTENCE) from None
    answer = None
    try:
        answer = _calling(account, lambda c, token: c.live_open(token, hours, password, title=title))
        link_id, url, ticket, ends_at = _opened(answer)
    except online.Problem:
        own.close()
        if isinstance(answer, dict) and isinstance(answer.get("id"), str) and _LINK_ID.fullmatch(answer["id"]):
            _close_at_service(account, answer["id"])  # opened, but not readable here: never left open
        raise
    link = Live(link_id, url, ends_at, hours, title or "", now.port, now.ip, now.program, now.pid, now.created,
                _clock() + hours * 3600, password, ticket, account, client, now.path, by, own)
    try:
        books = _books(own)
        books.set_setting(STOP_KEY + link_id, None)
        books.set_setting(LINK_KEY + link_id, _record(link))
    except Exception:
        own.close()
        _close_at_service(account, link_id)
        raise online.Problem("store", STORE_SENTENCE) from None
    with _OPEN_LOCK:
        _OPEN[link_id] = link
    for _ in range(WORKERS):
        worker = threading.Thread(target=_relay, args=(link,), name=f"joybot-live-{link_id[:6]}", daemon=True)
        link._workers.append(worker)
        worker.start()
    threading.Thread(target=_watch, args=(link,), name=f"joybot-live-watch-{link_id[:6]}", daemon=True).start()
    return shown(link)


def stop(account, link_id: object, store=None) -> None:
    """Stop now: nothing more is passed on from this moment, wherever the link was opened (its stop flag in
    `store` is read by the process that opened it within WATCH_S), then the link is closed at the service."""
    if not isinstance(link_id, str) or not _LINK_ID.fullmatch(link_id):
        raise online.Problem("not_open", NOT_OPEN)
    if store is not None:
        _books(store).set_setting(STOP_KEY + link_id, "1")
    with _OPEN_LOCK:
        link = _OPEN.pop(link_id, None)
        if link is not None:
            link._stopped.set()
            link._closed.set()
    if link is not None:
        link._cut_off(all_of_them=True)
    answer = _calling(account, lambda c, token: c.live_close(token, link_id))
    if not isinstance(answer, dict) or answer.get("done") is not True:
        raise online.Problem("unreadable", online.UNREADABLE)
    if store is not None:
        _books(store).set_setting(LINK_KEY + link_id, None)


def _close_at_service(account, link_id: str) -> None:
    try:
        account.call(lambda c, token: c.live_close(token, link_id))
    except Exception:
        pass  # the service ends it at its own time; nothing is passed on from here


def _end(link: Live) -> None:
    """The link ends here: what is in flight is cut off, its record goes, it is closed at the service once."""
    link._stopped.set()
    link._cut_off(all_of_them=True)
    with _OPEN_LOCK:
        if _OPEN.get(link.id) is link:
            del _OPEN[link.id]
        closing = not link._closed.is_set()
        link._closed.set()
    if closing:
        _close_at_service(link._account, link.id)
    try:
        books = _books(link._store)
        books.set_setting(LINK_KEY + link.id, None)
        books.set_setting(STOP_KEY + link.id, None)
    except Exception:
        pass  # the record ends with its end time, and the list leaves it out then


def _watch(link: Live) -> None:
    """Once every WATCH_S: the end time, Stop from any process (the store's flag), and every connection to
    the program past its deadline. At the end the link's own store handle is closed, after its workers."""
    while not link._stopped.wait(WATCH_S):
        link._cut_off(all_of_them=False)
        if _clock() >= link.deadline or _stop_asked(link):
            break
    _end(link)
    for worker in link._workers:
        worker.join(FORWARD_TIMEOUT_S + WAIT_S + LIVE_WAIT_EXTRA_S)
    try:
        link._store.close()
    except Exception:
        pass


def _relay(link: Live) -> None:
    """One worker: waits at the relay for the next visitor request, passes it on, answers."""
    failures = 0
    while not link.ended():
        left = link.deadline - _clock()
        try:
            item = link._client.live_next(link._ticket, link.id, max(0.0, min(WAIT_S, left)))
            failures = 0
        except online.Problem as refused:
            if refused.status == 410 or refused.status == 401:
                break  # ended, stopped or closed at the service; or the ticket is no longer this link's
            failures += 1
            link._stopped.wait(min(STOP_WITHIN_S, 0.5 * 2 ** min(failures, 4)))
            continue
        except Exception:
            failures += 1
            link._stopped.wait(min(STOP_WITHIN_S, 0.5 * 2 ** min(failures, 4)))
            continue
        if item is None:
            continue
        request_id = item.get("request_id") if isinstance(item, dict) else None
        if not isinstance(request_id, str) or not _REQUEST_ID.fullmatch(request_id):
            continue  # cannot be answered; the visitor's wait ends at the service
        passed = handle(link, item)
        try:
            link._client.live_answer(link._ticket, link.id, request_id, passed.status, headers=passed.headers,
                                     body=base64.b64encode(passed.body).decode("ascii"))
        except Exception:
            pass  # the visitor's wait ends at the service
    _end(link)


# ── an Agent's request ───────────────────────────────────────────────────────

LIVE_TOOL = {
    "name": TOOL_NAME,
    "description": (
        "Show what a program on this computer serves (most often your development server) to people with a link "
        "and a password, for a few hours, while Joyfillia is open. Name its port, the program listening on it and "
        "that program's full path (for example 5173, node and its path). The Owner is asked first, on a card that "
        "names all three. Only that program on that port is reached; "
        "Joyfillia's own ports never are. You are told the link, the password and when it ends."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "port": {"type": "integer", "description": "The port the program listens on, on this computer."},
            "program": {"type": "string", "description": "The program listening on that port, e.g. node."},
            "path": {"type": "string", "description": "That program's full path, as the system names it."},
            "hours": {"type": "integer", "enum": list(HOURS), "description": "How long it stays open."},
            "title": {"type": "string", "description": "A short title for the link."},
        },
        "required": ["port", "program", "path", "hours"],
    },
}


def _tool_answer(**fields: Any) -> str:
    return json.dumps(fields, ensure_ascii=False)


def _card_redactor():
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        return lambda _text: outside.UNCHECKED
    return lambda text: redact_sensitive_text(text, force=True)


def account_for(store) -> online.Account:
    return online.Account(online.Client(), online.account_vault(), store)


def use_tool(store, agent: str, args: object, *, account=None, client=None) -> str:
    """The Agent's `show_live`, run after the Owner's yes: opened only for what the card named."""
    args = args if isinstance(args, dict) else {}
    if not outside.live_shown_whole(args):
        return _tool_answer(ok=False, error=outside.LIVE_NOT_WHOLE_REFUSED)
    title = args.get("title")
    if title is not None and outside.live_card_subject(title, _card_redactor()) != outside.live_title(title):
        return _tool_answer(ok=False, error=outside.LIVE_TITLE_NOT_SHOWN)
    try:
        password = suggest_password()
        opened = start(account if account is not None else account_for(store),
                       client if client is not None else online.Client(), store, port=args.get("port"),
                       program=args.get("program"), path=args.get("path"), hours=args.get("hours"),
                       password=password, title=title, by=agent)
    except online.Problem as refused:
        return _tool_answer(ok=False, error=str(refused))
    return _tool_answer(ok=True, id=opened["id"], url=opened["url"], password=password, ends_at=opened["ends_at"],
                        shows=f"{opened['address']}, run by {opened['program']}")
