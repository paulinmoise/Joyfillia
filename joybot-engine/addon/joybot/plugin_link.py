"""A plugin from a link: the rules of its address, and fetching one commit of it (stage 6, phase 7).

The Owner pastes an https git address of a public repository, and may name a folder inside it. This
file owns every rule of that address and the fetch; the shelf (`plugin_shelf.py`) owns what a plugin
is, and the fetched folder goes to its staging like any other install, never further by itself.

What a link may be (stage-6-design.md, choice 22): `https://` on port 443 to a named host. An address
by number, `localhost`, a name of one label or ending `.local` (and the shelf's other names of this
computer or its network), a user name or password, another port, a query, a fragment, an escaped
character, `.` or `..` in the path, ssh, the scp form, `git://`, `file://`, a drive or a share are all
refused, in words, before anything reaches out. What cannot be read whole is refused, never guessed.

Before git is run, the real network step (`Internet`) resolves the name and refuses it when any
address it gives is not public (loopback, private, link-local and the like: server-side request
forgery), asks the repository's advertisement itself over TLS to that one address, and follows a
redirect only on the same host, each new address checked by the same rules. git is then pinned to
the address that was checked (`http.curloptResolve`) and follows no redirect of its own.

git fetches one commit, depth one, no tags, no submodules, into a bare history of this file's own,
with every setting that could start a program switched off on its command line, hooks pointed at an
empty folder, the Owner's own global settings not read, and large files not fetched. Nothing is
checked out: the files are read from the commit (`ls-tree`, `cat-file`), their count and sizes held
to the shelf's caps before one is read, so no filter, attribute or hook ever has a turn.
"""

from __future__ import annotations

import http.client
import ipaddress
import os
import re
import signal
import socket
import ssl
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urljoin, urlsplit

import psutil

from . import plugin_shelf as _shelf
from .plugin_shelf import Refused

MOST_ADDRESS = 500
MOST_FOLDER = 200

_ONLY_HTTPS = (
    "Joyfillia installs a plugin only from an https address of a git repository, like "
    "https://git.example.org/ana/timer.git."
)
_UNREADABLE = "That address cannot be read. Paste the https address of the plugin's repository."
_PATH_PART = re.compile(r"[A-Za-z0-9._~-]+")
_CONTROL_OR_SPACE = re.compile(r"[\x00-\x20\x7f]")


@dataclass(frozen=True)
class Address:
    """A link's address that passed every rule. `url` is its plain form: `https://<host><path>`."""

    host: str
    path: str

    @property
    def url(self) -> str:
        return f"https://{self.host}{self.path}"


def named_host(value: Any) -> str:
    """A host name a link may name, lowercased. The shelf's rule for a plugin's hosts (`reach.network`),
    with nothing of this computer or its network; refused in words otherwise."""
    if not isinstance(value, str) or not value or not value.isascii() or value.endswith("."):
        raise Refused("The address must name its host, like git.example.org.")
    try:
        ipaddress.ip_address(value.strip("[]"))
    except ValueError:
        pass
    else:
        raise Refused("An address by number is not allowed; give the host's name, like git.example.org.")
    try:
        return _shelf._host(value)
    except Refused:
        raise Refused(
            "That address is not on a whole host name of the internet, like git.example.org "
            "(no name of this computer or its network)."
        ) from None


def checked_address(text: Any) -> Address:
    """The address of a link, checked against every rule before anything reaches out. Refused in words."""
    if not isinstance(text, str):
        raise Refused(_ONLY_HTTPS)
    text = text.strip()
    if not text or len(text) > MOST_ADDRESS or _CONTROL_OR_SPACE.search(text) or "\\" in text:
        raise Refused(_UNREADABLE if text else _ONLY_HTTPS)
    if not text.lower().startswith("https://"):
        raise Refused(_ONLY_HTTPS)
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        raise Refused(_UNREADABLE) from None
    if "@" in parts.netloc or parts.username is not None or parts.password is not None:
        raise Refused("The address must not hold a user name or password: a plugin comes only from a public repository.")
    if port not in (None, 443):
        raise Refused("The address must use the usual https port (443).")
    if parts.query or parts.fragment or "?" in text or "#" in text:
        raise Refused("The address must be only the repository's, without a ? or # part.")
    host = named_host(parts.hostname or "")
    if parts.netloc.lower() not in (host, f"{host}:443"):
        raise Refused(_UNREADABLE)
    segments = parts.path.strip("/").split("/")
    if (
        not parts.path.strip("/")
        or not all(_PATH_PART.fullmatch(part) and part not in (".", "..") for part in segments)
    ):
        raise Refused("The address must name the repository on its host, like https://git.example.org/ana/timer.git.")
    return Address(host, "/" + "/".join(segments))


def checked_folder(text: Any) -> str:
    """The folder inside the repository that holds the plugin, with `/`: empty for the repository's
    top. Each part is a plain name a plugin's folder may have (`plugin_shelf.is_plain_name`)."""
    if text is None:
        return ""
    if not isinstance(text, str) or len(text) > MOST_FOLDER:
        raise Refused("Name the folder inside the repository, like plugins/timer.")
    folder = text.strip().strip("/") if not text.strip().startswith("/") else None
    if folder is None or "\\" in text or ":" in text:
        raise Refused("Name the folder from the repository's top, like plugins/timer.")
    if not folder:
        return ""
    parts = folder.split("/")
    if not all(part and _shelf.is_plain_name(part) for part in parts):
        raise Refused("That folder's name is not one a plugin's folder may have.")
    return "/".join(parts)


def link_source(address: Address, folder: str) -> str:
    """What the shelf keeps as a link's source: the address, and `#<folder>` when one was named. The
    shelf matches an update to its plugin by it."""
    return f"{address.url}#{folder}" if folder else address.url


def read_source(source: Any) -> tuple[Address, str]:
    """A kept source read back into its address and folder, each checked again by the same rules."""
    if not isinstance(source, str):
        raise Refused("This plugin did not come from a link.")
    address, _, folder = source.partition("#")
    return checked_address(address), checked_folder(folder)


# ── the network step ─────────────────────────────────────────────────────────

MOST_REDIRECTS = 3
_ASK_S = 15.0
"""Seconds the whole look-ahead may take, every redirect and every read in it together."""
_PORT = 443
_ADVERTISED = "/info/refs?service=git-upload-pack"
_ADVERTISEMENT = "application/x-git-upload-pack-advertisement"
_REDIRECTS = (301, 302, 303, 307, 308)
_NOT_FOUND = "Nothing was found at that address, or it is not a public repository."
_UNREACHABLE = "The repository could not be reached. Nothing was changed; try again."


@dataclass(frozen=True)
class Reached:
    """Where git fetches from, and the settings that hold it there, given by the network step."""

    url: str
    settings: tuple[str, ...]
    address: Address | None = None
    """The address fetched in the end, after the redirects followed; the one asked for when None."""


def is_public(text: Any) -> bool:
    """Whether an address a name resolved to is on the public internet. Loopback, private, link-local,
    shared, multicast, reserved, unspecified and scoped addresses are not; an IPv6 address that carries
    an IPv4 one is judged by the one it carries. What cannot be read as an address is not."""
    if not isinstance(text, str) or "%" in text:
        return False
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return False
    if address.version == 6:
        carried = address.ipv4_mapped or address.sixtofour or (address.teredo[1] if address.teredo else None)
        if carried is None and address in ipaddress.ip_network("64:ff9b::/96"):
            carried = ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
        if carried is not None:
            address = carried
    site_local = address.version == 6 and address.is_site_local
    return address.is_global and not (address.is_multicast or address.is_reserved or address.is_unspecified or site_local)


def _resolve(host: str) -> list[str]:
    """Every address the computer resolves `host` to, for https."""
    try:
        found = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise Refused("That host could not be found. Check the address and try again.") from None
    return [entry[4][0] for entry in found]


def _ask(pinned: str, host: str, target: str, deadline: float) -> tuple[int, str | None, str]:
    """Ask `target` of `host` over TLS at the address `pinned`, the certificate checked against `host`,
    by `deadline` (`time.monotonic()`). Returns (the status, the Location header, the Content-Type
    header); the body is never read. At the deadline the connection is shut, whatever step it is in:
    a server that answers one byte at a time cannot hold it longer."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise Refused(_UNREACHABLE)
    context = _tls_context()
    try:
        raw = socket.create_connection((pinned, _PORT), timeout=left)
    except OSError:
        raise Refused(_UNREACHABLE) from None
    try:
        # TLS takes the connection over from the raw socket at once, before its handshake, so the timer
        # holds the socket every step uses, the handshake included.
        tls = context.wrap_socket(raw, server_hostname=host, do_handshake_on_connect=False)
    except (OSError, ValueError):
        raw.close()
        raise Refused(_UNREACHABLE) from None
    timer = threading.Timer(max(0.0, deadline - time.monotonic()), _shut, (tls,))
    timer.daemon = True
    timer.start()
    try:
        with tls:
            tls.settimeout(max(0.01, deadline - time.monotonic()))
            tls.do_handshake()
            tls.sendall(
                (
                    f"GET {target} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: git/joyfillia\r\n"
                    "Accept: */*\r\nGit-Protocol: version=2\r\nConnection: close\r\n\r\n"
                ).encode("ascii")
            )
            answer = http.client.HTTPResponse(tls)
            answer.begin()
            if time.monotonic() >= deadline:
                raise Refused(_UNREACHABLE)  # read at or after the deadline: not believed, whatever it says
            return answer.status, answer.getheader("Location"), answer.getheader("Content-Type") or ""
    except (OSError, http.client.HTTPException, ValueError):
        raise Refused(_UNREACHABLE) from None
    finally:
        timer.cancel()


def _tls_context() -> ssl.SSLContext:
    """The computer's own trusted certificates, the name checked."""
    return ssl.create_default_context()


def _shut(connection: socket.socket) -> None:
    """End a connection from another thread: every read or write waiting on it returns at once. The
    underlying socket is shut directly: a TLS socket's own `shutdown` first drops its protection, so a
    read that began after the timer fired would read the wire unchecked."""
    try:
        socket.socket.shutdown(connection, socket.SHUT_RDWR)
    except OSError:
        pass
    try:
        connection.close()
    except OSError:
        pass


class Internet:
    """The real network step. `resolve` and `ask` are the computer's own unless a test stands in for them."""

    def __init__(
        self,
        resolve: Callable[[str], list[str]] | None = None,
        ask: Callable[[str, str, str], tuple[int, str | None, str]] | None = None,
    ) -> None:
        self._resolve = resolve or _resolve
        self._ask = ask or (lambda pinned, host, target: _ask(pinned, host, target, self._deadline))
        self._deadline = 0.0

    def _pin(self, host: str) -> str:
        """The one address git will connect to: refused when the name resolves to none, or to any
        address that is not public (a name that points at this computer or its network). An IPv4
        address is taken before an IPv6 one, as a computer without IPv6 still has IPv4."""
        addresses = sorted(dict.fromkeys(self._resolve(host)), key=lambda found: ":" in str(found))
        if not addresses:
            raise Refused("That host could not be found. Check the address and try again.")
        if not all(is_public(address) for address in addresses):
            raise Refused(f"{host} leads to this computer or a private network. Joyfillia does not fetch from there.")
        return addresses[0]

    def reach(self, address: Address) -> Reached:
        """Resolve, check, and ask the repository's advertisement; follow a redirect only on the same
        host, each new address checked again. Refused in words otherwise."""
        self._deadline = time.monotonic() + _ASK_S
        pinned = self._pin(address.host)
        path = address.path
        for _ in range(MOST_REDIRECTS + 1):
            status, location, kind = self._ask(pinned, address.host, path + _ADVERTISED)
            if status == 200:
                if not kind.lower().startswith(_ADVERTISEMENT):
                    raise Refused("That address is not a git repository Joyfillia can fetch.")
                pin = f"[{pinned}]" if ":" in pinned else pinned
                return Reached(
                    f"https://{address.host}{path}",
                    (
                        "-c", "protocol.https.allow=always",
                        "-c", "http.followRedirects=false",
                        "-c", f"http.curloptResolve={address.host}:443:{pin}",
                    ),
                    Address(address.host, path),
                )
            if status in _REDIRECTS:
                path = self._redirected(address.host, address.path, path, location)
                continue
            if status in (401, 403, 404, 410):
                raise Refused(_NOT_FOUND)
            raise Refused(_UNREACHABLE)
        raise Refused("That address sends Joyfillia round in circles. Nothing was fetched.")

    @staticmethod
    def _redirected(host: str, first: str, path: str, location: str | None) -> str:
        """The repository's path a redirect leads to, checked by the address rules: refused when it
        leads to another host, to another owner on the same host (the first part of the path, as it
        was typed: `first`), or anywhere that is not a repository's advertisement."""
        if not isinstance(location, str) or not location.strip():
            raise Refused(_UNREACHABLE)
        whole = urljoin(f"https://{host}{path}{_ADVERTISED}", location.strip())
        if not whole.endswith(_ADVERTISED):
            raise Refused("That address sends Joyfillia somewhere that is not a repository. Nothing was fetched.")
        try:
            moved = checked_address(whole[: -len(_ADVERTISED)])
        except Refused as refused:
            raise Refused(f"That address sends Joyfillia on to an address it does not use. {refused}") from None
        if moved.host != host:
            raise Refused(f"That address sends Joyfillia on to another host ({moved.host}). It does not follow it.")
        if moved.path.split("/")[1].lower() != first.split("/")[1].lower():
            raise Refused(
                f"That address has moved to {moved.host}{moved.path}, which belongs to someone else. "
                "Joyfillia does not follow it; paste the new address yourself if you trust it."
            )
        return moved.path


class Network(Protocol):
    """The step that reaches out: `Internet`, or a test's stand-in, which is given the checked address."""

    def reach(self, address: Address) -> Reached: ...


# ── the fetch ────────────────────────────────────────────────────────────────

PIN_SINCE = (2, 37, 0)
"""The first git that knows `http.curloptResolve`; an older one would quietly not pin, so it is refused."""
MOST_ENTRIES = 20_000
"""The most entries of the commit's tree that are listed; past it git is ended and the link refused."""
MOST_DEPTH = 16
"""The most folders deep a file in the commit may be."""
MOST_PATH = 200
"""The most characters of a path in the commit."""
MOST_MEMORY = 1024 * 1024 * 1024
"""The most memory git and every program it started may hold together; past it they are ended."""
FETCH_FACTOR = 4
"""What a fetch may write: the shelf's size limit for a plugin times this, its history included."""
MOST_LISTED = 4 * 1024 * 1024
"""The most bytes of a listing git may print."""
MOST_SAID = 1024 * 1024
MOST_SAID_LINES = 10_000
"""The most bytes and lines git (and the server, through it) may print as messages; never kept."""
_SLOW = 120.0
"""Seconds one git call may take, the fetch included."""
_WATCH_S = 0.1
_ENDING_S = 10.0
_PROGRAM = "git"
_FETCHED = "refs/joyfillia/fetched"
_PROXIES = frozenset({"http_proxy", "https_proxy", "all_proxy", "no_proxy"})
_SIGN_INS = frozenset({"HOME", "USERPROFILE", "XDG_CONFIG_HOME", "CURL_HOME", "NETRC", "SSH_AUTH_SOCK", "SSH_ASKPASS"})
"""Where git and its network library find the Owner's settings and stored sign-ins; replaced or dropped."""
_PLAIN_FILE = frozenset({"100644", "100755"})
_AN_OBJECT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_SHORT_NAME = re.compile(r"~\d")
_NO_GIT = "The program that fetches a plugin from a link (git) is not on this computer. Install it, then try again."
_TOO_SLOW = "The repository took too long to answer. Nothing was installed; try again."
_TOO_LARGE = "The repository is too large to be a plugin. Nothing was installed."
_TOO_MANY = "The repository holds too many files to be a plugin. Nothing was installed."
_TOO_GREEDY = "Fetching this repository took too much memory. Nothing was installed."
_TOO_CHATTY = "The repository said too much while it was fetched. Nothing was installed."
_UNREADABLE_FILES = "The repository's files could not be read. Nothing was installed."
_no_hooks: str | None = None


@dataclass(frozen=True)
class Fetched:
    """A fetched commit's plugin: its files (someone else's, for the shelf to stage), the commit's id,
    and the source the shelf keeps (`link_source`, of the address fetched in the end)."""

    files: Path
    commit: str
    source: str


def _empty_hooks_folder() -> str:
    """An empty folder of this file's own, given to git as the place of its hooks, so none runs."""
    global _no_hooks
    if _no_hooks is None or not os.path.isdir(_no_hooks) or os.listdir(_no_hooks):
        _no_hooks = tempfile.mkdtemp(prefix="joyfillia-no-hooks-")
    return _no_hooks


def _settings() -> list[str]:
    """Every call's settings: each setting that could start a program, follow a submodule, ask for or
    send a sign-in, go through a proxy, follow an address the server names or fetch large files,
    switched off. Given on the command line, they come before anything a settings file says."""
    windows = ["-c", "http.sslBackend=schannel"] if os.name == "nt" else []
    return [
        "-c", "core.quotepath=off",
        "-c", "core.fsmonitor=false",
        "-c", f"core.hooksPath={_empty_hooks_folder()}",
        "-c", "core.sshCommand=false",
        "-c", "core.editor=true",
        "-c", "core.pager=cat",
        "-c", "diff.external=",
        "-c", "protocol.allow=never",
        "-c", "credential.helper=",
        "-c", "credential.interactive=never",
        "-c", "http.emptyAuth=false",
        "-c", "core.askPass=",
        "-c", "core.gitProxy=",
        "-c", "core.alternateRefsCommand=",
        "-c", "submodule.recurse=false",
        "-c", "fetch.recurseSubmodules=false",
        "-c", "fetch.fsckObjects=true",
        "-c", "transfer.fsckObjects=true",
        "-c", "transfer.bundleURI=false",
        "-c", "fetch.bundleURI=",
        "-c", "gc.auto=0",
        "-c", "maintenance.auto=false",
        "-c", "http.proxy=",
        "-c", "http.sslVerify=true",
        "-c", "filter.lfs.smudge=",
        "-c", "filter.lfs.clean=",
        "-c", "filter.lfs.process=",
        "-c", "filter.lfs.required=false",
        "-c", "init.templateDir=",
        *windows,
    ]


def _bare_surroundings() -> dict[str, str]:
    """The computer's environment without any git variable, proxy, sign-in or place of settings."""
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(("GIT_", "GCM_")) and key.lower() not in _PROXIES and key.upper() not in _SIGN_INS
    }


def _surroundings(into: Path) -> dict[str, str]:
    """git's environment for a fetch: the computer's, without any git variable or proxy; the home
    folder, the user's profile and the place of settings all an empty folder of this fetch's, so no
    stored sign-in (`.netrc`, `_netrc`, a credential store) and no setting of the Owner's is found;
    the global and system settings an empty file; nothing that asks for a sign-in; large files not
    fetched. On Windows that leaves the credential manager unnamed, so it is never reached."""
    into = Path(into)
    home = into / "home"
    home.mkdir(parents=True, exist_ok=True)
    none = into / "no-settings"
    none.write_bytes(b"")
    kept = _bare_surroundings()
    kept.update(
        {
            "HOME": str(home),
            "USERPROFILE": str(home),
            "XDG_CONFIG_HOME": str(home),
            "CURL_HOME": str(home),
            "GIT_CONFIG_GLOBAL": str(none),
            "GIT_CONFIG_SYSTEM": str(none),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "",
            "SSH_ASKPASS": "",
            "SSH_ASKPASS_REQUIRE": "never",
            "GCM_INTERACTIVE": "never",
            "GIT_LFS_SKIP_SMUDGE": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_NO_LAZY_FETCH": "1",
        }
    )
    return kept


def _end_tree(started: subprocess.Popen) -> None:
    """End git and every program it started (on Windows `git` is often a launcher whose children
    outlive it), then the launcher itself."""
    try:
        if os.name == "nt":
            killer = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            subprocess.run(
                [killer, "/T", "/F", "/PID", str(started.pid)],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=_ENDING_S, check=False,
            )
        else:
            os.killpg(started.pid, signal.SIGKILL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        started.kill()
    except OSError:
        pass


def _size(folder: Path) -> int:
    """The bytes of every file under `folder`, never following a link; what cannot be read counts nothing."""
    total = 0
    waiting = [str(folder)]
    while waiting:
        try:
            with os.scandir(waiting.pop()) as found:
                for entry in found:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            waiting.append(entry.path)
                        else:
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def _memory(pid: int) -> int:
    """The memory held by a program and every program it started, in bytes: on Windows what each has
    committed (`private`), elsewhere what each has resident. One that ended meanwhile counts nothing."""
    try:
        top = psutil.Process(pid)
        family = [top, *top.children(recursive=True)]
    except psutil.Error:
        return 0
    total = 0
    for one in family:
        try:
            held = one.memory_info()
        except psutil.Error:
            continue
        total += getattr(held, "private", 0) or held.rss
    return total


def _run(
    where: Path | None,
    environment: dict[str, str],
    *args: str,
    most_out: int = MOST_LISTED,
    most_lines: int | None = None,
    too_much: str = _TOO_MANY,
    watch: Path | None = None,
    most_written: int = 0,
) -> tuple[int, bytes]:
    """git, a list of arguments and no shell, stdin empty, and everything it prints bounded: its
    output is kept up to `most_out` bytes and `most_lines` entries (`\0` or a new line), its messages
    are counted and never kept, up to MOST_SAID bytes and MOST_SAID_LINES lines. Past any of them, past
    _SLOW seconds, or once `watch` holds more than `most_written` bytes, git and every program it
    started are ended and the call is refused in words (`too_much` for the output). Nothing is
    gathered whole first. Returns (git's exit code, its output)."""
    command = [_PROGRAM, "--literal-pathspecs", *(["-C", str(where)] if where is not None else []), *_settings(), *args]
    try:
        started = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment,
            **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}),
        )
    except FileNotFoundError:
        raise Refused(_NO_GIT) from None
    except OSError:
        raise Refused("git could not be started. Try again.") from None
    out = bytearray()
    why: list[str] = []
    stop = threading.Event()

    def say(words: str) -> None:
        if not why:
            why.append(words)
        stop.set()

    def read_output() -> None:
        entries = 0
        while not stop.is_set():
            try:
                chunk = os.read(started.stdout.fileno(), 65536)
            except OSError:
                return
            if not chunk:
                return
            entries += chunk.count(b"\0") + chunk.count(b"\n")
            if len(out) + len(chunk) > most_out or (most_lines is not None and entries > most_lines):
                say(too_much)
                return
            out.extend(chunk)

    def read_messages() -> None:
        said = lines = 0
        while not stop.is_set():
            try:
                chunk = os.read(started.stderr.fileno(), 65536)
            except OSError:
                return
            if not chunk:
                return
            said += len(chunk)
            lines += chunk.count(b"\n") + chunk.count(b"\r")
            if said > MOST_SAID or lines > MOST_SAID_LINES:
                say(_TOO_CHATTY)
                return

    readers = [threading.Thread(target=read_output, daemon=True), threading.Thread(target=read_messages, daemon=True)]
    for reader in readers:
        reader.start()
    deadline = time.monotonic() + _SLOW
    try:
        while started.poll() is None and not stop.is_set():
            if time.monotonic() > deadline:
                say(_TOO_SLOW)
            elif watch is not None and _size(watch) > most_written:
                say(_TOO_LARGE)
            elif _memory(started.pid) > MOST_MEMORY:
                say(_TOO_GREEDY)
            else:
                try:
                    started.wait(_WATCH_S)  # returns the moment git ends
                except subprocess.TimeoutExpired:
                    pass
        if why:
            _end_tree(started)
        for reader in readers:
            reader.join(_ENDING_S)
        if not why and watch is not None and _size(watch) > most_written:
            say(_TOO_LARGE)
    finally:
        if started.poll() is None:
            _end_tree(started)
        for pipe in (started.stdout, started.stderr):
            try:
                pipe.close()
            except OSError:
                pass
        try:
            started.wait(_ENDING_S)
        except subprocess.TimeoutExpired:
            pass  # a program that outlived the end is not waited for
    if why:
        raise Refused(why[0])
    return started.returncode, bytes(out)


def _git_version() -> tuple[int, int, int]:
    """git's version, as three numbers; (0, 0, 0) when it cannot be read."""
    try:
        code, said = _run(None, {**_bare_surroundings(), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}, "version", most_out=4096)
    except Refused as refused:
        if str(refused) == _NO_GIT:
            raise
        return (0, 0, 0)
    found = re.match(rb"git version (\d+)\.(\d+)\.(\d+)", said) if code == 0 else None
    return tuple(int(n) for n in found.groups()) if found else (0, 0, 0)


def _entries(listed: bytes) -> list[tuple[str, str, str, str, str]]:
    """`ls-tree -r -z -l` read into (mode, kind, object, size, path). Refused when a line cannot be read
    whole, when there are more than MOST_ENTRIES, or a path is deeper than MOST_DEPTH or longer than
    MOST_PATH."""
    found = []
    for entry in listed.split(b"\0"):
        if not entry:
            continue
        meta, tab, raw_path = entry.partition(b"\t")
        fields = meta.split()
        try:
            path = raw_path.decode("utf-8")
        except UnicodeDecodeError:
            path = ""
        if not tab or len(fields) != 4 or not path:
            raise Refused(_UNREADABLE_FILES)
        if path.count("/") + 1 > MOST_DEPTH:
            raise Refused(f"The repository's folders go too deep to be a plugin's (more than {MOST_DEPTH}). Nothing was installed.")
        if len(path) > MOST_PATH:
            raise Refused(f"The repository holds a path longer than {MOST_PATH} characters. Nothing was installed.")
        mode, kind, obj, size = (field.decode("ascii", errors="replace") for field in fields)
        found.append((mode, kind, obj, size, path))
        if len(found) > MOST_ENTRIES:
            raise Refused(_TOO_MANY)
    return found


def _about_a_file(path: str, words: str) -> Refused:
    """The one way a refusal speaks of a file of the repository. The file is named only when every part
    of its path passed the plain-name rule (`plugin_shelf.is_plain_name`) and it is no longer than
    MOST_PATH; otherwise "A file in the repository" stands for it, so a name written as a sentence can
    never speak on the page as Joyfillia."""
    plain = bool(path) and len(path) <= MOST_PATH and all(_shelf.is_plain_name(part) for part in path.split("/"))
    return Refused(f"{path if plain else 'A file in the repository'} {words}")


def _special(part: str) -> bool:
    """A name Windows treats specially: a device name with or without an ending, a stream, a trailing
    dot or space, a short `~1` name."""
    return (
        part.split(".")[0].upper() in _shelf._DEVICES
        or ":" in part
        or part.endswith((".", " "))
        or bool(_SHORT_NAME.search(part))
    )


def _kept_files(entries: list) -> list[tuple[str, str, int]]:
    """What of the commit's folder is a plugin's: (path, object, size). A name Windows treats specially
    is refused, by name. Files with a name or kind a plugin may not hold (a README, a licence, a hidden
    folder) are left behind; a link, a submodule or a file of another kind among a plugin's names is
    refused, by name; the shelf's caps on count and size hold before a single file is read."""
    kept, total = [], 0
    for mode, kind, obj, size, path in entries:
        parts = path.split("/")
        if any(_special(part) for part in parts):
            raise _about_a_file(path, "has a name Windows treats specially; a plugin may hold none.")
        if not all(_shelf.is_plain_name(part) for part in parts):
            continue
        if mode == "120000":
            raise _about_a_file(path, "is a link; a plugin may hold none.")
        if mode == "160000" or kind == "commit":
            raise _about_a_file(path, "is another repository inside this one; a plugin may hold none.")
        if kind != "blob" or mode not in _PLAIN_FILE or not _AN_OBJECT.fullmatch(obj) or not size.isdigit():
            raise _about_a_file(path, "is not a plain file.")
        if path != _shelf.MANIFEST and Path(parts[-1]).suffix.lower() not in _shelf.FILE_KINDS:
            continue
        kept.append((path, obj, int(size)))
        total += int(size)
        if len(kept) > _shelf.MOST_FILES:
            raise Refused(f"The plugin has more than {_shelf.MOST_FILES} files.")
        if total > _shelf.MOST_BYTES:
            raise Refused(f"The plugin is larger than {_shelf.MOST_BYTES // (1024 * 1024)} MB.")
    _shelf.refuse_case_twins(path for path, _, _ in kept)
    return kept


def fetch(address_text: Any, folder_text: Any, *, into: Path, network: Network | None = None) -> Fetched:
    """Fetch one commit of a link into `into`, a new folder of the shelf's (`Shelf.fetch_place`), and
    write the plugin's files out of it into `into/files`. The address and folder are checked before
    anything reaches out; nothing in the commit is run; everything git prints is bounded, and so is
    what the fetch may write. Refused in words."""
    address = checked_address(address_text)
    folder = checked_folder(folder_text)
    if _git_version() < PIN_SINCE:
        raise Refused("git on this computer is too old to fetch a plugin safely. Update git, then try again.")
    reached = (network or Internet()).reach(address)
    into = Path(into)
    environment = _surroundings(into)
    history, files = into / "git", into / "files"
    if _run(into, environment, "init", "--bare", "--quiet", "--template=", history.name)[0] != 0:
        raise Refused("A place to fetch the plugin into could not be made. Try again.")
    code, _ = _run(
        history, environment, *reached.settings,
        "fetch", "--quiet", "--depth=1", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
        "--", reached.url, f"+HEAD:{_FETCHED}",
        watch=into, most_written=_shelf.MOST_BYTES * FETCH_FACTOR,
    )
    if code != 0:
        raise Refused(_UNREACHABLE)
    code, named = _run(history, environment, "rev-parse", "--verify", "--quiet", f"{_FETCHED}^{{commit}}", most_out=200)
    commit = named.decode("ascii", errors="replace").strip()
    if code != 0 or not _AN_OBJECT.fullmatch(commit):
        raise Refused("The repository has no commit to install.")
    code, listed = _run(
        history, environment, "ls-tree", "-r", "-z", "-l", "--full-tree", f"{commit}:{folder}" if folder else commit,
        most_out=MOST_LISTED, most_lines=MOST_ENTRIES,
    )
    if code != 0:
        raise Refused(f"The repository has no folder {folder}." if folder else _UNREADABLE_FILES)
    try:
        for path, obj, size in _kept_files(_entries(listed)):
            code, blob = _run(history, environment, "cat-file", "blob", obj, most_out=size + 1, too_much=_UNREADABLE_FILES)
            if code != 0 or len(blob) != size:
                raise Refused(_UNREADABLE_FILES)
            target = files.joinpath(*path.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "xb") as out:
                out.write(blob)
        files.mkdir(exist_ok=True)
    except OSError:
        raise Refused("The plugin's files could not be written. Nothing was installed.") from None
    return Fetched(files, commit, link_source(reached.address or address, folder))


# ── to the shelf ─────────────────────────────────────────────────────────────

_FETCH_NOW = threading.Lock()


@contextmanager
def _one_fetch() -> Iterator[None]:
    """One fetch at a time on this computer: a second is refused, not queued."""
    if not _FETCH_NOW.acquire(blocking=False):
        raise Refused("Joyfillia is already fetching a plugin. Wait for it to finish, then try again.")
    try:
        yield
    finally:
        _FETCH_NOW.release()



def look(shelf: _shelf.Shelf, address_text: Any, folder_text: Any = "", *, network: Network | None = None) -> dict:
    """Install from a link, up to the sheet: fetch the commit into the shelf's place for fetching and
    stage it. Returns what the install sheet shows, with `staged` and `commit`; the Owner's yes
    installs that copy (`Shelf.install_staged`), never fetched again."""
    address, folder = checked_address(address_text), checked_folder(folder_text)
    with _one_fetch():
        return _fetch_and_stage(shelf, address, folder, network, None)


def _fetch_and_stage(shelf: _shelf.Shelf, address: Address, folder: str, network: Network | None, installed: str | None) -> dict:
    """Fetch into a place of the shelf's and stage what was fetched; the place is cleared either way.
    `installed` is the commit in use, for an update: the same commit fetched again stages nothing."""
    place = shelf.fetch_place()
    try:
        fetched = fetch(address.url, folder, into=place, network=network)
        if installed is not None and fetched.commit == installed:
            return {"up_to_date": True, "commit": fetched.commit}
        return shelf.stage_link(fetched.files, link=fetched.source, commit=fetched.commit)
    finally:
        shelf.drop_fetch_place(place)


def look_for_update(shelf: _shelf.Shelf, plugin_id: Any, *, network: Network | None = None) -> dict:
    """"Look for an update" of a plugin installed from a link: fetch the newest commit of the same
    address and folder. `{"up_to_date": True, "commit": …}` when it is the commit installed; otherwise
    what the install sheet shows, staged as `look` does (new reach and changed actions marked)."""
    installed = shelf.get(plugin_id)
    if installed.came_from != "link":
        raise Refused("This plugin was not installed from a link, so there is nothing to look at for an update.")
    address, folder = read_source(installed.source)
    with _one_fetch():
        return _fetch_and_stage(shelf, address, folder, network, installed.commit)
