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
import socket
import ssl
import subprocess
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urljoin, urlsplit

from . import history as _history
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
_ASK_S = 15
"""Seconds the repository's advertisement may take to answer, at each step."""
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
    return address.is_global and not (address.is_multicast or address.is_reserved or address.is_unspecified)


def _resolve(host: str) -> list[str]:
    """Every address the computer resolves `host` to, for https."""
    try:
        found = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise Refused("That host could not be found. Check the address and try again.") from None
    return [entry[4][0] for entry in found]


def _ask(pinned: str, host: str, target: str) -> tuple[int, str | None, str]:
    """Ask `target` of `host` over TLS at the address `pinned`, the certificate checked against `host`.
    Returns (the status, the Location header, the Content-Type header); the body is never read."""
    context = ssl.create_default_context()
    try:
        with socket.create_connection((pinned, 443), timeout=_ASK_S) as raw, context.wrap_socket(raw, server_hostname=host) as tls:
            tls.sendall(
                (
                    f"GET {target} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: git/joyfillia\r\n"
                    "Accept: */*\r\nGit-Protocol: version=2\r\nConnection: close\r\n\r\n"
                ).encode("ascii")
            )
            answer = http.client.HTTPResponse(tls)
            answer.begin()
            return answer.status, answer.getheader("Location"), answer.getheader("Content-Type") or ""
    except (OSError, http.client.HTTPException, ValueError):
        raise Refused(_UNREACHABLE) from None


class Internet:
    """The real network step. `resolve` and `ask` are the computer's own unless a test stands in for them."""

    def __init__(
        self,
        resolve: Callable[[str], list[str]] | None = None,
        ask: Callable[[str, str, str], tuple[int, str | None, str]] | None = None,
    ) -> None:
        self._resolve = resolve or _resolve
        self._ask = ask or _ask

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
                )
            if status in _REDIRECTS:
                path = self._redirected(address.host, path, location)
                continue
            if status in (401, 403, 404, 410):
                raise Refused(_NOT_FOUND)
            raise Refused(_UNREACHABLE)
        raise Refused("That address sends Joyfillia round in circles. Nothing was fetched.")

    @staticmethod
    def _redirected(host: str, path: str, location: str | None) -> str:
        """The repository's path a redirect leads to, checked by the address rules: refused when it
        leads to another host, or anywhere that is not the same repository's advertisement."""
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
        return moved.path


class Network(Protocol):
    """The step that reaches out: `Internet`, or a test's stand-in, which is given the checked address."""

    def reach(self, address: Address) -> Reached: ...


# ── the fetch ────────────────────────────────────────────────────────────────

PIN_SINCE = (2, 37, 0)
"""The first git that knows `http.curloptResolve`; an older one would quietly not pin, so it is refused."""
MOST_ENTRIES = 20_000
"""The most entries of the commit's tree that are read; a plugin holds at most `MOST_FILES`."""
_FETCHED = "refs/joyfillia/fetched"
_PROXIES = frozenset({"http_proxy", "https_proxy", "all_proxy", "no_proxy"})
_PLAIN_FILE = frozenset({"100644", "100755"})
_AN_OBJECT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_NO_GIT = "The program that fetches a plugin from a link (git) is not on this computer. Install it, then try again."


@dataclass(frozen=True)
class Fetched:
    """A fetched commit's plugin: its files (someone else's, for the shelf to stage), the commit's id,
    and the source the shelf keeps (`link_source`)."""

    files: Path
    commit: str
    source: str


def _settings() -> list[str]:
    """Every call's settings: `history`'s careful ones, and each other setting that could start a
    program, follow a submodule, ask for a sign-in, go through a proxy or fetch large files, switched
    off. Given on the command line, they come before anything a settings file says."""
    return [
        *_history._careful(),
        "-c", "protocol.allow=never",
        "-c", "credential.helper=",
        "-c", "core.askPass=",
        "-c", "core.gitProxy=",
        "-c", "core.alternateRefsCommand=",
        "-c", "submodule.recurse=false",
        "-c", "fetch.recurseSubmodules=false",
        "-c", "fetch.fsckObjects=true",
        "-c", "transfer.fsckObjects=true",
        "-c", "gc.auto=0",
        "-c", "maintenance.auto=false",
        "-c", "http.proxy=",
        "-c", "http.sslVerify=true",
        "-c", "filter.lfs.smudge=",
        "-c", "filter.lfs.clean=",
        "-c", "filter.lfs.process=",
        "-c", "filter.lfs.required=false",
        "-c", "init.templateDir=",
    ]


def _surroundings(into: Path) -> dict[str, str]:
    """git's environment for a fetch: the computer's, without any git variable or proxy, nothing that
    asks for a sign-in, large files not fetched, and the Owner's own global settings replaced by an
    empty file of this fetch's (an include or a rewritten address there could send it elsewhere). The
    computer's system settings stay: on Windows they hold how git checks certificates."""
    none = Path(into) / "no-settings"
    none.parent.mkdir(parents=True, exist_ok=True)
    none.write_bytes(b"")
    kept = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_") and key.lower() not in _PROXIES}
    kept.update(
        {
            "GIT_CONFIG_GLOBAL": str(none),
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


def _git(where: Path, environment: dict[str, str], *args: str) -> subprocess.CompletedProcess:
    """git on `where`, through `history`'s runner: a list of arguments and no shell, stdin empty, a time
    limit that ends every program it started. What git prints is read, never shown, logged or kept."""
    command = [_history._PROGRAM, "--literal-pathspecs", "-C", str(where), *_settings(), *args]
    try:
        return _history._start_and_wait(command, environment, _history._SLOW)
    except FileNotFoundError:
        raise Refused(_NO_GIT) from None
    except subprocess.TimeoutExpired:
        raise Refused("The repository took too long to answer. Nothing was installed; try again.") from None


def _git_version() -> tuple[int, int, int]:
    """git's version, as three numbers; (0, 0, 0) when it cannot be read."""
    try:
        done = _history._start_and_wait([_history._PROGRAM, "version"], {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}, _history._QUICK)
    except FileNotFoundError:
        raise Refused(_NO_GIT) from None
    except subprocess.TimeoutExpired:
        return (0, 0, 0)
    found = re.match(rb"git version (\d+)\.(\d+)\.(\d+)", done.stdout)
    return tuple(int(n) for n in found.groups()) if found else (0, 0, 0)


def _entries(listed: bytes) -> list[tuple[str, str, str, str, str]]:
    """`ls-tree -r -z -l` read into (mode, kind, object, size, path); refused when a line cannot be
    read whole."""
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
            raise Refused("The repository's files could not be read. Nothing was installed.")
        mode, kind, obj, size = (field.decode("ascii", errors="replace") for field in fields)
        found.append((mode, kind, obj, size, path))
        if len(found) > MOST_ENTRIES:
            raise Refused("The repository holds too many files to be a plugin.")
    return found


def _kept_files(entries: list) -> list[tuple[str, str, int]]:
    """What of the commit's folder is a plugin's: (path, object, size). Files with a name or kind a
    plugin may not hold (a README, a licence, a hidden folder) are left behind; a link, a submodule or
    a file of another kind among a plugin's names is refused, by name; the shelf's caps on count and
    size hold before a single file is read."""
    kept, total = [], 0
    for mode, kind, obj, size, path in entries:
        parts = path.split("/")
        if not all(_shelf.is_plain_name(part) for part in parts):
            continue
        if mode == "120000":
            raise Refused(f"{path} is a link; a plugin may hold none.")
        if mode == "160000" or kind == "commit":
            raise Refused(f"{path} is another repository inside this one; a plugin may hold none.")
        if kind != "blob" or mode not in _PLAIN_FILE or not _AN_OBJECT.fullmatch(obj) or not size.isdigit():
            raise Refused(f"{path} is not a plain file.")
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
    anything reaches out; nothing in the commit is run. Refused in words."""
    address = checked_address(address_text)
    folder = checked_folder(folder_text)
    if _git_version() < PIN_SINCE:
        raise Refused("git on this computer is too old to fetch a plugin safely. Update git, then try again.")
    reached = (network or Internet()).reach(address)
    into = Path(into)
    environment = _surroundings(into)
    history, files = into / "git", into / "files"
    if _git(into, environment, "init", "--bare", "--quiet", "--template=", history.name).returncode != 0:
        raise Refused("A place to fetch the plugin into could not be made. Try again.")
    done = _git(
        history, environment, *reached.settings,
        "fetch", "--quiet", "--depth=1", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
        "--", reached.url, f"+HEAD:{_FETCHED}",
    )
    if done.returncode != 0:
        raise Refused(_UNREACHABLE)
    named = _git(history, environment, "rev-parse", "--verify", "--quiet", f"{_FETCHED}^{{commit}}")
    commit = named.stdout.decode("ascii", errors="replace").strip()
    if named.returncode != 0 or not _AN_OBJECT.fullmatch(commit):
        raise Refused("The repository has no commit to install.")
    listed = _git(history, environment, "ls-tree", "-r", "-z", "-l", "--full-tree", f"{commit}:{folder}" if folder else commit)
    if listed.returncode != 0:
        raise Refused(f"The repository has no folder {folder}." if folder else "The repository's files could not be read.")
    for path, obj, size in _kept_files(_entries(listed.stdout)):
        blob = _git(history, environment, "cat-file", "blob", obj)
        if blob.returncode != 0 or len(blob.stdout) != size:
            raise Refused("The repository's files could not be read. Nothing was installed.")
        target = files.joinpath(*path.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as out:
            out.write(blob.stdout)
    files.mkdir(exist_ok=True)
    return Fetched(files, commit, link_source(address, folder))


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
        raise Refused(f"{installed.manifest.name} was not installed from a link, so there is nothing to look at for an update.")
    address, folder = read_source(installed.source)
    with _one_fetch():
        return _fetch_and_stage(shelf, address, folder, network, installed.commit)
