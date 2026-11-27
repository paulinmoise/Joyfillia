"""The key of the door between the app and its engine (briefs 250, 253 and 254).

The door (`dashboard/plugin_api.py`, `_below_medium`) lets in a program on this computer whose Windows level it can
read and is Medium or above. On a computer where the app runs above Medium the engine, at Medium, cannot read the
app's level, so it refuses every call of the app. Then the engine makes a key: 32 random bytes, held in its own memory
and kept, protected for the Owner's user, in `<data folder>/joybot/vault/door/<id>.door`, a folder of the Vault's own
that a program at Low cannot list or read (the Vault's label, `vault.keep_door_key`). The file holds the key, the port
the engine listens on and its process number. The door's refusal of a caller it cannot read names the file's id.

The app's main process cannot unprotect the file itself, so it runs this file with the engine's own Python:

    python -I door.py     one line of JSON on standard input: {"data_folder": ..., "id": ..., "port": ...}

and reads one line of JSON on standard output: {"key": ...} or {"refused": a word}. The key is given only when the
file's port is the port the app dialled and the only program listening on that port is the process that kept it: a
stand-in on a dead engine's port gets nothing, and the key of a dead engine opens nothing. The id comes from the
network, so it is taken only as 16 hex signs in lower case: never a path. Nothing goes on a command line, in the
environment, on standard error or in a file.

Run as a script it loads one file of the add-on, `system.py` beside it, by its exact path (Windows is reached only
through that seam, brief 168), and otherwise the standard library: `-I` keeps the environment, the user's site and
the folder it stands in off its module path. The add-on imports it for the names below.
"""

from __future__ import annotations

import json
import os
import re
import stat
import sys
from pathlib import Path


def _beside(name: str):
    """The add-on's file `name`, standing beside this one, loaded by its exact path: run as a script with `-I`, this
    file has no package, and nothing is taken from the module path."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(f"joyfillia_door_{Path(name).stem}", Path(__file__).with_name(name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __package__:
    from . import system
else:  # `python -I door.py`: the seam (brief 168), itself standard library only
    system = _beside("system.py")

SALT = b"Joyfillia door key 1"
"""The door key's own salt for Windows' data protection: not the Vault's (`vault._ENTROPY`), so no Vault value can be
read as a door key, nor a door key as a Vault value."""
KIND = "joyfillia door key"
FOLDER = "door"
"""Inside the Vault's folder (`vault.folder_of`): a folder of its own, so the door's files, which come and go, are
never among the entries the Vault checks before it hands a value out (review 253, change 6)."""
SUFFIX = ".door"
ID = re.compile(r"[0-9a-f]{16}")
KEY = re.compile(r"[0-9a-f]{64}")
KEY_HEADER = "x-joyfillia-door"
ID_HEADER = "x-joyfillia-door-id"
REASON_HEADER = "x-joyfillia-door-reason"
UNKEPT = "unkept"
"""The reason on a refusal that names no id: the engine could keep no key (its folder cannot be shut to Low, Windows
would not protect it, the engine is not listening on a loopback address only, or another port)."""
_LARGEST = 4096


def folder_of(data_folder: str | Path) -> Path:
    """Where the door's files are: `vault.folder_of(data_folder) / FOLDER` (pinned by a test)."""
    return Path(data_folder) / "joybot" / "vault" / FOLDER


def file_of(data_folder: str | Path, door_id: str) -> Path | None:
    """The file of `door_id`; None for an id that is not 16 lower-case hex signs."""
    if not isinstance(door_id, str) or not ID.fullmatch(door_id):
        return None
    return folder_of(data_folder) / f"{door_id}{SUFFIX}"


def payload(key: str, *, port: int, pid: int) -> bytes:
    return json.dumps({"kind": KIND, "key": key, "port": port, "pid": pid}).encode("ascii")


def listeners(port: int) -> list[tuple[str, int]]:
    """(address, process) of every TCP listener on `port`, IPv4 and IPv6 (`system.tcp_listeners`)."""
    return system.tcp_listeners(port)


def alive(pid: int) -> bool:
    """Whether process `pid` still runs; one this user may not open counts as running (`system.process_running`)."""
    return system.process_running(pid)


def unprotect(blob: bytes) -> bytes:
    """Windows' data protection undone for the Owner's user, with the door's salt (`system.unprotect_for_user`)."""
    return system.unprotect_for_user(blob, SALT)


def kept(place: Path) -> dict | None:
    """The door key a file holds, read whole: a plain file of the door's own (not a link, not too long), protected
    with the door's salt, of the door's kind. None for anything else."""
    try:
        found = os.lstat(place)
        if (not stat.S_ISREG(found.st_mode) or found.st_size > _LARGEST
                or getattr(found, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            return None
        with open(place, "rb") as given:
            blob = given.read(_LARGEST + 1)
        held = json.loads(unprotect(blob).decode("ascii"))
    except (OSError, ValueError):
        return None
    if (not isinstance(held, dict) or held.get("kind") != KIND or not isinstance(held.get("key"), str)
            or not KEY.fullmatch(held["key"]) or type(held.get("port")) is not int or type(held.get("pid")) is not int):
        return None
    return held


def read(data_folder: str | Path, door_id: object, port: object) -> tuple[str | None, str]:
    """(the key, "given") for the app that dialled `port`, or (None, why)."""
    if type(port) is not int or not 0 < port < 65536:
        return None, "port"
    place = file_of(data_folder, door_id)  # type: ignore[arg-type]
    if place is None:
        return None, "id"
    if not os.path.lexists(place):
        return None, "gone"
    held = kept(place)
    if held is None:
        return None, "unreadable"
    if held["port"] != port:
        return None, "port"
    try:
        listening = {pid for _, pid in listeners(port)}
    except OSError:
        return None, "listener"
    if listening != {held["pid"]}:
        return None, "listener"
    return held["key"], "given"


def _answer(reply: dict) -> int:
    sys.stdout.write(json.dumps(reply) + "\n")
    sys.stdout.flush()
    return 0


def main() -> int:
    try:
        # Only into a pipe, which only the program that started this one reads: never a console or a file.
        if not stat.S_ISFIFO(os.fstat(sys.stdout.fileno()).st_mode):
            return 2
    except Exception:
        return 2
    if not system.is_windows():
        return _answer({"refused": "windows"})
    try:
        line = sys.stdin.buffer.readline(_LARGEST + 1)
        asked = json.loads(line) if len(line) <= _LARGEST else None
        data_folder = asked.get("data_folder") if isinstance(asked, dict) else None
        if not isinstance(data_folder, str) or "\x00" in data_folder or not os.path.isabs(data_folder):
            return _answer({"refused": "asked"})
        key, why = read(data_folder, asked.get("id"), asked.get("port"))
    except Exception:
        return _answer({"refused": "failed"})
    return _answer({"key": key} if key is not None else {"refused": why})


if __name__ == "__main__":
    sys.exit(main())
