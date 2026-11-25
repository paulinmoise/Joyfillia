"""Apps found on this computer (stage 5, phase 11b): the connectors already set up in two coding tools, offered
to the Owner to add, built SWITCHED OFF.

This module owns every rule of the look, and the dashboard door only calls `look` and passes its words on:

- **the switch.** `SWITCHED_ON` is one constant. While it is False `look` refuses with `OFF` before it asks for
  the home folder, let alone opens a file. Only a reviewed commit changes it, after the Owner's yes (ledger,
  23 November 2026, item 1); no test, door or setting does.
- **what is read, and only when the Owner presses.** Two files in his home folder: Claude Code's `.claude.json` and
  Codex's `.codex/config.toml`. They belong to other programs and hold tokens, so each is read once, opened for
  reading only, with a size limit and a time limit; never through a link (nor a pipe, nor a folder), never from
  a folder that is itself a link; on Windows the file and its folder are asked where they really are, through
  the system seam (`system.py`), and a place that cannot be told is not read. Nothing is written, and a read
  does not change the time the file was last read. The text is parsed as data (`json`, `tomllib`): nothing in it is
  ever run, followed or taken as an instruction.
- **what is kept.** Of each connector only its name (clean, at most `MOST_NAME` characters), where it came from,
  and, when it is a plain https address that carries no secret (`looks_like_a_secret`: plain characters only, no
  label of the host, segment of the path or word of the name that looks like a key), its scheme, host (and port) and
  path. A name that looks like a key is not returned, only counted in `hidden`. Never a header, a
  token, an environment value, an argument, a command, an address's user part, query or fragment. Of the
  file's other contents nothing is looked at.
- **"Not yet".** A connector that starts a program (it has a `command`, or says it is `stdio`), whose address has
  a user part or a query (where a token can sit; nothing of the address is returned then, not its host), whose
  address is not https, or that has no address that can be read. It is listed by name and why, and offered
  nothing. Adding one found is `apps.py`'s: the address is checked there, and again before every call.
- **nothing leaks.** Whatever goes wrong reading or parsing a file is one fixed sentence (`UNREADABLE`). The
  error, its text and what was read are dropped on the spot: nothing is logged, raised or returned from them.

The words at the Owner's eyes are the constants below and the reasons' ids (`runs_a_program`, `key_in_address`,
`not_https`, `no_address`), which the screen words itself.
"""

from __future__ import annotations

import json
import os
import re
import stat
import threading
import time
import tomllib
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import system
from .apps import Refused

SWITCHED_ON = False
"""Off. Changed only by a reviewed commit after the Owner's yes (ledger, 23 November 2026, item 1)."""

MOST_BYTES = 8 * 1024 * 1024
"""The most of one settings file that is read. Claude Code's file also holds a history of projects and can be large."""
MOST_SECONDS = 2.0
"""The most time the whole look may take, read or parse."""
CHUNK = 64 * 1024
MOST_NAME = 80
MOST_CONNECTORS = 200
_MOST_ADDRESS = 2048
_MOST_PATH = 512

OFF = "Looking for apps on this computer is switched off in this version of Joyfillia."
NOTHING = "Nothing was found on this computer."
UNREADABLE = "A settings file on this computer could not be read, so nothing was listed from it."

# What each program keeps and where, the key its connectors sit under, and how its file is read.
_FILES = (
    ("claude_code", (".claude.json",), "mcpServers", "json"),
    ("codex", (".codex", "config.toml"), "mcp_servers", "toml"),
)


class SwitchedOff(Refused):
    """The look is switched off: no file was opened."""


class _Cannot(Exception):
    """A file could not be read or understood. Carries no text: what went wrong is never kept."""


def _home() -> Path:
    return Path.home()


def _clock() -> float:
    return time.monotonic()


def _same(one: str, other: str) -> bool:
    return os.path.normpath(one).casefold() == os.path.normpath(other).casefold()


# ── reading one file, safely ─────────────────────────────────────────────────


def _plain_folder(path: str, expected: str, windows: bool) -> bool:
    """True when `path` is a real folder (not a link), and on Windows is where `expected` says. False for a folder
    that is not there, so a caller says "absent"; raises `_Cannot` for a link, a file or a place it cannot tell."""
    try:
        about = os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        raise _Cannot from None
    if stat.S_ISLNK(about.st_mode) or not stat.S_ISDIR(about.st_mode):
        raise _Cannot
    if windows:
        really = system.final_path_of_folder(path)
        if really is None or not _same(really, expected):
            raise _Cannot
    return True


def _read(home: Path, parts: tuple[str, ...], deadline: float) -> bytes | None:
    """The bytes of the file at `parts` below `home`, or None when it is not there. Raises `_Cannot` for anything
    else: a link, a folder or a pipe, a file that is too large, too slow, or not where it should be."""
    windows = system.is_windows()
    path, expected = str(home), str(home)
    if windows:
        expected = system.final_path_of_folder(path) or ""  # nothing told: no file below it is where this says
    for name in parts[:-1]:
        path, expected = os.path.join(path, name), os.path.join(expected, name)
        if not _plain_folder(path, expected, windows):
            return None
    path, expected = os.path.join(path, parts[-1]), os.path.join(expected, parts[-1])
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        try:
            descriptor = os.open(path, flags | getattr(os, "O_NOATIME", 0))  # a read must not change when it was last read
        except PermissionError:
            descriptor = os.open(path, flags)  # not the file's owner: the flag is refused
    except FileNotFoundError:
        return None
    except OSError:
        raise _Cannot from None
    with os.fdopen(descriptor, "rb", buffering=0) as handle:
        try:
            about = os.fstat(handle.fileno())
        except OSError:
            raise _Cannot from None
        if not stat.S_ISREG(about.st_mode):
            raise _Cannot
        if windows:
            really = system.final_path_of_file(handle)
            if really is None or not _same(really, expected):
                raise _Cannot
        data = bytearray()
        while True:
            if _clock() > deadline:
                raise _Cannot
            try:
                chunk = handle.read(CHUNK)
            except OSError:
                raise _Cannot from None
            if not chunk:
                break
            data += chunk
            if len(data) > MOST_BYTES:
                raise _Cannot
    return bytes(data)


# ── what is kept of a connector ──────────────────────────────────────────────


_PIECES = re.compile(r"[0-9A-Za-z]+")
_RUNS = re.compile(r"[0-9]+|[A-Za-z]+")
_HOST = re.compile(r"(\[[0-9A-Fa-f:.]+\]|[0-9A-Za-z.\-]+)(:[0-9]{1,5})?")
_PATH = re.compile(r"[0-9A-Za-z/._~:\-]*")


def looks_like_a_secret(text: str) -> bool:
    """The one rule for what looks like a key, applied to the host's labels, the path's segments and the connector's
    name. `text` is cut into pieces, each a run of ASCII letters and digits; any other character ends a piece. A
    piece looks like a secret when it is at least 20 characters long, or at least 12 with a letter and a digit
    in it, or at least 6 with its letters and digits changing places four times or more (`a1b2c3`). An ordinary
    word, number or version (`mcp`, `v1`, `oauth2`, `2024-11`, `h264`) is none of these. It errs towards a connector
    too many held back, never one too few."""
    for piece in _PIECES.findall(text):
        runs = len(_RUNS.findall(piece))
        if len(piece) >= 20 or (len(piece) >= 12 and runs > 1) or (len(piece) >= 6 and runs >= 4):
            return True
    return False


def _clean(name: object) -> str | None:
    if not isinstance(name, str):
        return None
    cleaned = "".join(character for character in name if character.isprintable()).strip()[:MOST_NAME].strip()
    return cleaned or None


def _not_yet(source: str, name: str, why: str) -> dict:
    return {"source": source, "name": name, "ready": False, "why_not": why}


def _kept(source: str, name: str, entry: Any) -> dict | None:
    """One connector as it is offered. Reads only the entry's `command`, `type` and `url`; nothing else of it is
    looked at, so nothing else can be kept."""
    if not isinstance(entry, dict):
        return None
    if "command" in entry or entry.get("type") == "stdio":
        return _not_yet(source, name, "runs_a_program")
    address = entry.get("url")
    if not isinstance(address, str) or not address or len(address) > _MOST_ADDRESS:
        return _not_yet(source, name, "no_address")
    if not address.isprintable() or any(character.isspace() for character in address):
        return _not_yet(source, name, "no_address")
    try:
        parts = urlsplit(address)
        port = parts.port
        user = parts.username is not None or parts.password is not None
    except ValueError:
        return _not_yet(source, name, "no_address")
    if user or "@" in parts.netloc or "?" in address or "#" in address:
        return _not_yet(source, name, "key_in_address")  # where a token can sit: nothing of it is kept
    if parts.scheme != "https":
        return _not_yet(source, name, "not_https")
    host = parts.hostname
    if not host or len(parts.path) > _MOST_PATH:
        return _not_yet(source, name, "no_address")
    # Kept only when it plainly carries no secret: plain characters only (no `;`, `%`, `=` and the like, which hide
    # a key from the eye), and no label of the host or segment of the path that looks like one.
    if not _HOST.fullmatch(parts.netloc) or not _PATH.fullmatch(parts.path) or looks_like_a_secret(host) \
            or any(looks_like_a_secret(segment) for segment in parts.path.split("/")):
        return _not_yet(source, name, "key_in_address")
    shown = f"[{host}]" if ":" in host else host
    return {
        "source": source, "name": name, "ready": True, "why_not": None,
        "scheme": "https", "host": host, "port": port, "path": parts.path,
        "address": f"https://{shown}{f':{port}' if port is not None else ''}{parts.path}",
    }


def _from(source: str, document: Any, key: str, room: int) -> tuple[list[dict], int]:
    """The connectors of one file, and how many were left out for a name that looks like a secret."""
    table = document.get(key) if isinstance(document, dict) else None
    if not isinstance(table, dict):
        return [], 0
    made: list[dict] = []
    hidden = 0
    for name, entry in table.items():
        if len(made) >= room:
            break
        clean = _clean(name)
        if not clean or not isinstance(entry, dict):
            continue
        if looks_like_a_secret(clean):
            hidden += 1  # not its name, not a piece of it: only that there is one more
            continue
        one = _kept(source, clean, entry)
        if one is not None:
            made.append(one)
    return made, hidden


# ── the look ─────────────────────────────────────────────────────────────────


_reading = threading.Lock()
"""Held while a read is running. A read that hangs (a file only in the cloud, a folder on a network) is given up on at
the limit and left to finish alone; while it still hangs, another press starts no second one."""


def look() -> dict:
    """The connectors found in the two programs' settings files, on the Owner's press: `{"found": [...], "message":
    str | None, "hidden": int}`, `hidden` being the connectors whose name looks like a secret and so is not shown.
    Raises `SwitchedOff` while the switch is off, before anything is touched. A file that cannot be read gives the
    one plain message and no rows from it; the other is still read. The reading runs in a worker of its own and is
    waited for no longer than `MOST_SECONDS`, the open and the read included: a call that never returns costs the
    caller that long, and the loop it runs on never stops."""
    if not SWITCHED_ON:
        raise SwitchedOff(OFF)
    unreadable = {"found": [], "message": UNREADABLE, "hidden": 0}
    if not _reading.acquire(blocking=False):
        return unreadable
    answer: list[dict] = []

    def work() -> None:
        try:
            answer.append(_look())
        except Exception:
            pass  # whatever it was is dropped, unread
        finally:
            _reading.release()

    try:
        worker = threading.Thread(target=work, daemon=True)
        worker.start()
    except Exception:
        _reading.release()
        return unreadable
    worker.join(MOST_SECONDS)
    return answer[0] if answer else unreadable


def _look() -> dict:
    found: list[dict] = []
    hidden = 0
    unreadable = False
    try:
        home = _home()
        deadline = _clock() + MOST_SECONDS
    except Exception:
        return {"found": [], "message": UNREADABLE, "hidden": 0}
    for source, parts, key, kind in _FILES:
        try:
            data = _read(home, parts, deadline)
            if data is None:
                continue
            text = data.decode("utf-8-sig")
            document = json.loads(text) if kind == "json" else tomllib.loads(text)
            if not isinstance(document, dict) or _clock() > deadline:
                raise _Cannot
            more, left_out = _from(source, document, key, MOST_CONNECTORS - len(found))
            found += more
            hidden += left_out
        except Exception:
            # Whatever it was (a parser's message can hold a piece of the file), it is dropped here, unread.
            unreadable = True
    return {"found": found, "message": UNREADABLE if unreadable else (None if found or hidden else NOTHING), "hidden": hidden}
