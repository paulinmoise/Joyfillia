"""What is sent to a cloud computer (stage 8, phase 5): the package made for one Agent's rented machine.

Nothing is sent from here and no connection is opened: `make` writes the package into a folder the caller
names, and the caller (stage 8, phase 6) carries exactly that folder. The rule is an allow-list. The package
holds only:

- the Agent's settings (`SETTINGS`): `config.yaml` and `profile.yaml` with every setting named like a key, a
  token, a password or a sign-in taken out, and every value shaped like one or holding a Vault value; `SOUL.md`
  whole, or not at all. Nothing else of the Agent's home goes: not `.env`, not `auth.json`, not its own notes,
  skills, sessions or other Agents' homes;
- its one Workspace's files, walked from the folder's real path, following no link or junction, leaving out the
  hidden store (`.git`), copies for Sessions, `.env` files, sign-in and credential stores by name, Joyfillia's
  data folder, and every file the key check (`secretscan`) or the Vault flags;
- the Memories of that Workspace, and Company memory only when the caller says so;
- the one key or credits token made for that machine, given by the caller.

Everything left out is named in `Package.left_out` (a place and a sentence, never a value) for the caller to
show. Behind the allow-list stands the net (`_net`): every file written is read again, raw, as UTF-16 and with
every base64 run decoded, and put to the Vault's match call and searched for every string of every plan sign-in
file. A hit removes the whole package. What cannot be read or judged is left out or refused, never let through:
without the Vault's match call nothing is made.

What it is not: a wall against a secret written on purpose in another form (reversed, hex, split over lines)
into a Workspace file. The key check's written debt holds here too (see `secretscan`).
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import shutil
import stat
import zipfile
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from . import folder as folder_rules
from . import plan, secretscan
from .attach import agent_homes

FORMAT = 1
"""The package's layout, written in its manifest."""
TOKEN_KINDS = ("key", "credits")
MOST_FILES = 20_000
"""The most entries a Workspace's folder may hold. More: refused, never cut."""
MOST_BYTES = 500 * 1024 * 1024
"""The most bytes a package may hold. More: refused, never cut."""
MOST_SETTINGS = 1024 * 1024
MOST_SIGN_IN = 1024 * 1024
_LONGEST_TOKEN = 4096
_SHORTEST_SIGN_IN = 16
"""A string of a plan's sign-in file this long or longer is searched for in the package."""
_MOST_NODES, _DEEPEST = 100_000, 64
"""Settings with more values or deeper than this are not read (an alias bomb, a value that holds itself)."""

SETTINGS = {"config.yaml": "lines", "profile.yaml": "lines", "SOUL.md": "whole"}
"""The Agent's settings: the only files of its home that go. `lines`: read as YAML and written back with
settings taken out. `whole`: the file as it is, or not at all."""

SIGN_IN_NAMES = frozenset({
    "auth.json", ".credentials.json", "credentials.json", "oauth_creds.json", ".anthropic_oauth.json",
    "google_token.json", "google_client_secret.json",
})
"""Names of plans' and vendors' sign-in files, left out of a Workspace by name. Compared without case."""
CREDENTIAL_NAMES = frozenset({
    ".ssh", ".aws", ".azure", ".gnupg", ".docker", ".kube", ".netrc", ".npmrc", ".pypirc", ".git-credentials",
    ".pgpass", ".codex", ".gemini",
})
"""Folders and files where programs keep keys and sign-ins, left out of a Workspace by name."""

WHY = {
    "outside": "A link or junction that leads outside the Workspace's folder. Joyfillia does not follow it.",
    "link": "A link or junction. Joyfillia follows no link, even one inside the folder.",
    "hard-link": "A hard link: it may be a file outside the folder.",
    "special": "Not a plain file.",
    "unreadable": "Joyfillia could not read it.",
    "changed": "It changed while it was being checked.",
    "hidden-store": "The folder's hidden history. It stays on this computer.",
    "copies": "Copies of the folder for Sessions. They stay on this computer.",
    "env": "A file of keys and passwords (.env). It stays on this computer.",
    "sign-in": "Named like a sign-in file. It stays on this computer.",
    "credentials": "A place where programs keep keys and sign-ins. It stays on this computer.",
    "system": "Left in the folder by the computer itself.",
    "joyfillia": "Joyfillia's data folder: the Agents' homes, the Vault and the Brain. It stays on this computer.",
    "found": "It holds a value kept in the Vault or a plan's sign-in. It stays on this computer.",
    "name": "Its name looks like a key, or holds a value kept in the Vault. It stays on this computer.",
    "secret-name": "A setting named like a key, a token, a password or a sign-in. It was taken out.",
    "secret-value": "A setting that looks like a key or a sign-in, or holds a value kept in the Vault. It was taken out.",
    "not-text": "A setting that is neither text nor a number. It was taken out.",
    "settings-unreadable": "Settings Joyfillia could not read whole (not a plain file, too large, or not YAML). "
                           "They stay on this computer.",
    "settings-flagged": "Settings that still looked like they held a key once the keys were taken out. They stay on "
                        "this computer.",
    "not-settings": "Not part of the Agent's settings. It stays on this computer.",
    "memory": "This Memory looks like it holds a key, or holds a value kept in the Vault. It stays on this computer.",
}

NO_VAULT = "The Vault could not be asked, so nothing was made for the cloud computer."
CAUGHT = ("A value kept in the Vault or a plan's sign-in was found in what was about to go to the cloud computer, "
          "so nothing was made.")


class Refused(ValueError):
    """Nothing was made. The words may be shown as they are: never a value in them."""


class _VaultUnasked(Exception):
    """The Vault's match call failed."""


@dataclass(frozen=True)
class LeftOut:
    what: str
    """Where, from the package's point of view: `agent/…`, `workspace/…`, `memory 12`. Never a value."""
    why: str
    """A sentence from WHY or the key check's SENTENCES."""


@dataclass(frozen=True)
class Package:
    folder: Path
    files: tuple[str, ...]
    """Every file of the package but `manifest.json`, from its folder, in forward slashes."""
    left_out: tuple[LeftOut, ...]

    def as_dict(self) -> dict:
        return {"folder": str(self.folder), "files": list(self.files),
                "left_out": [{"what": one.what, "why": one.why} for one in self.left_out]}


# ── what a plan's sign-in holds ───────────────────────────────────────────────────────────────


def plan_sign_ins(addon_folder: str | os.PathLike, user_home: str | os.PathLike) -> list[Path]:
    """Where the plans' sign-ins are kept on this computer: Joyfillia's own folder for the plan's program, and
    the vendors' programs' own places in the user's folder. Hand them to `make` as `sign_ins`."""
    home = Path(user_home)
    return [plan.own_folder(Path(addon_folder)) / "auth.json", home / ".codex" / "auth.json",
            home / ".claude" / ".credentials.json", home / ".gemini" / "oauth_creds.json"]


def _strings_of(value: object, found: set[str]) -> None:
    if isinstance(value, str):
        if len(value) >= _SHORTEST_SIGN_IN and not any(sign.isspace() for sign in value) and "://" not in value:
            found.add(value)
    elif isinstance(value, dict):
        for one in value.values():
            _strings_of(one, found)
    elif isinstance(value, list):
        for one in value:
            _strings_of(one, found)


_TOKEN_RUN = re.compile(r"[A-Za-z0-9._~+/=\-]{" + str(_SHORTEST_SIGN_IN) + ",}")


def _sign_in_strings(paths: Iterable[str | os.PathLike]) -> tuple[str, ...]:
    """Every string of every plan sign-in file that could be a token. A file that exists and cannot be read
    refuses the package: what is not known cannot be searched for."""
    found: set[str] = set()
    unreadable = Refused("A plan's sign-in file could not be read, so Joyfillia cannot check that it is not sent.")
    for given in paths:
        path = Path(given)
        try:
            about = os.stat(path)  # a sign-in kept behind a link is still a sign-in: read, never packed
        except FileNotFoundError:
            continue
        except OSError:
            raise unreadable from None
        if not stat.S_ISREG(about.st_mode) or about.st_size > MOST_SIGN_IN:
            raise unreadable
        try:
            with open(path, "rb") as opened:
                data = opened.read(MOST_SIGN_IN + 1)
        except OSError:
            raise unreadable from None
        if len(data) > MOST_SIGN_IN:
            raise unreadable
        text = data.decode("utf-8", "replace")
        try:
            _strings_of(json.loads(text), found)
        except ValueError:
            found.update(_TOKEN_RUN.findall(text))
    return tuple(sorted(found))


# ── the search: a Vault value or a sign-in, raw, as UTF-16, or in base64 ──────────────────────

_BASE64_RUN = re.compile(r"[A-Za-z0-9+/_\-]{16,}")


def _readings(data: bytes) -> Iterator[str]:
    """The ways the bytes may be read as text: raw, as UTF-8, as UTF-16 both ways at both alignments, and each
    run of base64 decoded at each of its four starts (lines joined first, as a mail wraps base64)."""
    plain = data.decode("latin-1")
    yield plain
    yield data.decode("utf-8", "replace")
    wide = []
    for codec in ("utf-16-le", "utf-16-be"):
        for start in (0, 1):
            piece = data[start:]
            wide.append(piece[:len(piece) - len(piece) % 2].decode(codec, "replace"))
    yield from wide
    joined = re.sub(r"[\r\n]+", "", plain)
    for source in (plain, joined, *wide):
        for run in _BASE64_RUN.findall(source):
            run = run.replace("-", "+").replace("_", "/")
            for shift in range(4):
                piece = run[shift:]
                if len(piece) % 4 == 1:
                    piece = piece[:-1]  # one sign left over codes no byte
                piece += "=" * (-len(piece) % 4)
                if len(piece) < 16:
                    continue
                try:
                    decoded = base64.b64decode(piece, validate=True)
                except (binascii.Error, ValueError):
                    continue
                yield decoded.decode("latin-1")
                yield decoded.decode("utf-8", "replace")


def _found(data: bytes, vault_match: secretscan.VaultMatch, sign_ins: tuple[str, ...]) -> bool:
    """Whether the bytes hold a Vault value or a string of a plan's sign-in, in any reading."""
    for text in _readings(data):
        if any(one in text for one in sign_ins):
            return True
        try:
            if any(True for _ in vault_match(text)):
                return True
        except Exception:
            raise _VaultUnasked from None
    return False


def _holds_secret(data: bytes, vault_match: secretscan.VaultMatch, sign_ins: tuple[str, ...]) -> bool:
    """The rules' question (settings, names, files, Memories, the token): `_found`. The net asks `_found` itself,
    so a rule taken out is still caught at the end."""
    return _found(data, vault_match, sign_ins)


def _shaped(text: str) -> bool:
    """Whether the key check finds anything in a text: a key's or sign-in's shape, a JWT, a password in an
    address, a secret's name with a value, a long random value. A text too slow to check counts."""
    return bool(secretscan.check_text("setting", text))


# ── reading a file without following it anywhere ──────────────────────────────────────────────


class _Skip(Exception):
    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


def _leads_elsewhere(path: str, about: os.stat_result) -> bool:
    """A link, a junction, or any other reparse point on Windows."""
    if stat.S_ISLNK(about.st_mode):
        return True
    junction = getattr(os.path, "isjunction", None)
    if junction is not None and junction(path):
        return True
    return bool(getattr(about, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _read_plain(path: str, most: int) -> bytes:
    """The bytes of a plain file, read once and not through a link; `_Skip` otherwise."""
    try:
        about = os.lstat(path)
    except OSError:
        raise _Skip(WHY["unreadable"]) from None
    if _leads_elsewhere(path, about):
        raise _Skip(WHY["link"])
    if not stat.S_ISREG(about.st_mode):
        raise _Skip(WHY["special"])
    if about.st_nlink > 1:
        raise _Skip(WHY["hard-link"])
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        handle = os.open(path, flags)
    except OSError:
        raise _Skip(WHY["unreadable"]) from None
    with os.fdopen(handle, "rb") as opened:
        now = os.fstat(opened.fileno())
        if (now.st_dev, now.st_ino) != (about.st_dev, about.st_ino) or not stat.S_ISREG(now.st_mode) or now.st_nlink > 1:
            raise _Skip(WHY["changed"])
        data = opened.read(most + 1)
    if len(data) > most:
        raise _Skip(secretscan.SENTENCES["too-large"])
    return data


def _file_flagged(base: str, name: str, data: bytes, vault_match: secretscan.VaultMatch,
                  sign_ins: tuple[str, ...]) -> str | None:
    """Why a file read as `data` stays on this computer, or None: the key check, given the Vault's match call,
    packs and checks it alone (archives, PDFs and pictures opened); what it checked must be `data`; and no
    reading of it holds a Vault value or a sign-in."""
    try:
        packed = secretscan.pack(base, [name], vault_match=vault_match)
    except ValueError:
        return WHY["link"]
    if packed.findings:
        return packed.findings[0].sentence
    if packed.left_out:
        return WHY["hidden-store"] if any(folder_rules._history_name(part) for part in name.split("/")) else WHY["system"]
    with zipfile.ZipFile(BytesIO(packed.data or b"")) as archive:
        members = archive.namelist()
        if members != [name] or archive.read(name) != data:
            return WHY["changed"]
    return WHY["found"] if _holds_secret(data, vault_match, sign_ins) else None


# ── the Agent's settings ──────────────────────────────────────────────────────────────────────

_SECRET_NAME = re.compile(
    r"api[_\-]?key|apikey|access[_\-]?key|private[_\-]?key|(?:^|[_\-.])key$|secret|token|passw|passphrase|pwd"
    r"|credential|cookie|auth|bearer|sign[_\-]?in|signin|session[_\-]?(?:id|key)",
    re.IGNORECASE)
_SECRET_BLOCKS = frozenset({"env", "environment", "headers"})
_A_COUNT = re.compile(r"tokens$", re.IGNORECASE)


def _secret_name(name: str, value: object) -> bool:
    """Whether a setting's name says it holds a key, a token, a password or a sign-in (or is a block of a
    program's environment or of request headers). A count of tokens (`max_tokens: 4000`) is not one."""
    if _A_COUNT.search(name) and isinstance(value, (int, float)) and not isinstance(value, bool):
        return False
    return name.casefold() in _SECRET_BLOCKS or bool(_SECRET_NAME.search(name))


class _Unreadable(Exception):
    pass


def _cleaned(value: object, where: list[str], left_out: list[LeftOut], vault_match, sign_ins, count: list[int]):
    """The settings with what may not go taken out, each named. `_DROP` when the value itself may not go."""
    count[0] += 1
    if count[0] > _MOST_NODES or len(where) > _DEEPEST:
        raise _Unreadable
    if isinstance(value, dict):
        kept = {}
        for key, one in value.items():
            name = str(key)
            place = [*where, name]
            if _shaped(name) or _holds_secret(name.encode("utf-8", "surrogatepass"), vault_match, sign_ins):
                left_out.append(LeftOut(" › ".join(where) + " › …", WHY["name"]))
                continue
            if _secret_name(name, one):
                left_out.append(LeftOut(" › ".join(place), WHY["secret-name"]))
                continue
            if isinstance(one, str) and _shaped(f"{name}: {one}"):
                left_out.append(LeftOut(" › ".join(place), WHY["secret-value"]))
                continue
            cleaned = _cleaned(one, place, left_out, vault_match, sign_ins, count)
            if cleaned is not _DROP:
                kept[key] = cleaned
        return kept
    if isinstance(value, list):
        kept_list = []
        for index, one in enumerate(value):
            cleaned = _cleaned(one, [*where, str(index)], left_out, vault_match, sign_ins, count)
            if cleaned is not _DROP:
                kept_list.append(cleaned)
        return kept_list
    if isinstance(value, str):
        if _shaped(value) or _holds_secret(value.encode("utf-8", "surrogatepass"), vault_match, sign_ins):
            left_out.append(LeftOut(" › ".join(where), WHY["secret-value"]))
            return _DROP
        return value
    if value is None or isinstance(value, (bool, int, float)) or type(value).__name__ in ("date", "datetime"):
        return value
    left_out.append(LeftOut(" › ".join(where), WHY["not-text"]))
    return _DROP


_DROP = object()


def _settings_lines(data: bytes, place: str, left_out: list[LeftOut], vault_match, sign_ins) -> bytes | str:
    """A YAML settings file written back with every setting that may not go taken out, or why it stays whole:
    it cannot be read whole, or what would be written is still flagged."""
    import hermes_yaml

    try:
        loaded = hermes_yaml.safe_load(data.decode("utf-8"))
    except Exception:
        return WHY["settings-unreadable"]
    loaded = {} if loaded is None else loaded
    if not isinstance(loaded, dict):
        return WHY["settings-unreadable"]
    taken: list[LeftOut] = []
    try:
        kept = _cleaned(loaded, [place], taken, vault_match, sign_ins, [0])
        written = hermes_yaml.safe_dump(kept, sort_keys=False, width=hermes_yaml.ROUNDTRIP_YAML_WIDTH)
    except (_Unreadable, RecursionError):
        return WHY["settings-unreadable"]
    except _VaultUnasked:
        raise
    except Exception:
        return WHY["settings-unreadable"]
    if _shaped(written) or _holds_secret(written.encode("utf-8"), vault_match, sign_ins):
        return WHY["settings-flagged"]
    left_out.extend(taken)
    return written.encode("utf-8")


def _settings(home: Path, write: Callable[[str, bytes], None], left_out: list[LeftOut], vault_match, sign_ins) -> None:
    by_name = {name.casefold(): (name, how) for name, how in SETTINGS.items()}
    try:
        entries = sorted(os.listdir(home))
    except OSError:
        raise Refused("The Agent's settings could not be read.") from None
    for entry in entries:
        known = by_name.get(entry.casefold())
        if known is None:
            left_out.append(LeftOut(f"agent/{entry}", WHY["not-settings"]))
            continue
        name, how = known
        place = f"agent/{name}"
        try:
            data = _read_plain(str(home / entry), MOST_SETTINGS)
        except _Skip:
            left_out.append(LeftOut(place, WHY["settings-unreadable"]))
            continue
        if how == "lines":
            written = _settings_lines(data, place, left_out, vault_match, sign_ins)
            if isinstance(written, str):
                left_out.append(LeftOut(place, written))
                continue
            write(place, written)
        else:
            why = _file_flagged(str(home), entry, data, vault_match, sign_ins)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            write(place, data)


# ── the Workspace's files ─────────────────────────────────────────────────────────────────────


def _plain(part: str) -> str:
    """A name as Windows reads it: no stream, no trailing dots or spaces, without case."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def _env_name(name: str) -> bool:
    return name in (".env", ".envrc") or name.startswith(".env.") or name.endswith(".env")


def _left_out_by_name(parts: list[str], sign_in_names: frozenset[str]) -> str | None:
    """Why the last part of a path in a Workspace stays on this computer by its name alone, or None."""
    name = _plain(parts[-1])
    # `folder` owns every spelling by which Windows reaches `.git` (`.GIT`, `.git.`, `GIT~1`).
    if folder_rules._history_name(parts[-1]):
        return WHY["hidden-store"]
    if name == folder_rules.COPIES:
        return WHY["copies"]
    if _env_name(name):
        return WHY["env"]
    if name in sign_in_names:
        return WHY["sign-in"]
    if name in CREDENTIAL_NAMES:
        return WHY["credentials"]
    if name in secretscan.LEFT_OUT:
        return WHY["system"]
    return None


def _same(one: str, other: str) -> bool:
    return folder_rules.inside(one, other) and folder_rules.inside(other, one)


def _judged(real: str, root: str, places: tuple[str, ...]) -> str | None:
    """Why a path whose real path is `real` stays out: outside the Workspace's real folder, or in Joyfillia's
    data folder (the Agents' homes, the Vault, the Brain) or another place that never goes. None otherwise."""
    if not folder_rules.inside(real, root):
        return WHY["outside"]
    if any(folder_rules.inside(real, place) for place in places):
        return WHY["joyfillia"]
    return None


def _workspace(root: str, places: tuple[str, ...], sign_in_paths: tuple[str, ...], sign_in_names: frozenset[str],
               write: Callable[[str, bytes], None], left_out: list[LeftOut], vault_match, sign_ins) -> None:
    seen = 0
    folders: list[list[str]] = [[]]
    while folders:
        parts = folders.pop()
        here = os.path.join(root, *parts)
        try:
            entries = sorted(os.listdir(here))
        except OSError:
            left_out.append(LeftOut("/".join(["workspace", *parts]), WHY["unreadable"]))
            continue
        for entry in entries:
            seen += 1
            if seen > MOST_FILES:
                raise Refused(f"The Workspace's folder holds more than {MOST_FILES} files and folders, more than "
                              "Joyfillia sends to a cloud computer.")
            named = [*parts, entry]
            place = "/".join(["workspace", *named])
            if _shaped(entry) or _holds_secret(entry.encode("utf-8", "surrogatepass"), vault_match, sign_ins):
                left_out.append(LeftOut("/".join(["workspace", *parts, "…"]), WHY["name"]))
                continue
            why = _left_out_by_name(named, sign_in_names)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            path = os.path.join(here, entry)
            try:
                about = os.lstat(path)
                real = os.path.realpath(path)
            except (OSError, ValueError):
                left_out.append(LeftOut(place, WHY["unreadable"]))
                continue
            if _leads_elsewhere(path, about):
                left_out.append(LeftOut(place, WHY["outside"] if _judged(real, root, ()) else WHY["link"]))
                continue
            why = _judged(real, root, places)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            if stat.S_ISDIR(about.st_mode):
                folders.append(named)
                continue
            if any(_same(real, one) for one in sign_in_paths):
                left_out.append(LeftOut(place, WHY["sign-in"]))
                continue
            try:
                data = _read_plain(path, secretscan.MOST_BYTES)
            except _Skip as skipped:
                left_out.append(LeftOut(place, skipped.why))
                continue
            why = _file_flagged(root, "/".join(named), data, vault_match, sign_ins)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            write(place, data)


# ── the Memories ──────────────────────────────────────────────────────────────────────────────


def _memory_goes(memory, workspace_id: int, company_memory: bool) -> bool:
    """This Workspace's Memories; Company memory only when the caller asked for it. Nothing else."""
    if memory.layer == "workspace":
        return memory.workspace_id == workspace_id
    return company_memory and memory.layer == "company" and memory.workspace_id is None


def _memories(store, workspace, company_memory: bool, left_out: list[LeftOut], vault_match, sign_ins) -> bytes:
    kept = []
    for memory in store.every_memory():
        if not _memory_goes(memory, workspace.id, company_memory):
            continue
        if _shaped(memory.text) or _holds_secret(memory.text.encode("utf-8", "surrogatepass"), vault_match, sign_ins):
            left_out.append(LeftOut(f"memory {memory.id}", WHY["memory"]))
            continue
        kept.append({"id": memory.id, "text": memory.text, "layer": memory.layer,
                     "workspace": workspace.name if memory.layer == "workspace" else None,
                     "recorded_at": memory.recorded_at, "page": memory.page,
                     "stated_by_owner": memory.stated_by_owner})
    return json.dumps({"memories": kept}, ensure_ascii=False, indent=1).encode("utf-8")


# ── the net ───────────────────────────────────────────────────────────────────────────────────


def _net(into: Path, vault_match, sign_ins: tuple[str, ...]) -> None:
    """Every name and every file written, read again: a Vault value or a sign-in anywhere refuses the whole
    package."""
    for here, folders, files in os.walk(into, followlinks=False):
        for name in [*folders, *files]:
            path = os.path.join(here, name)
            if _found(name.encode("utf-8", "surrogatepass"), vault_match, sign_ins):
                raise Refused(CAUGHT)
            if name in files:
                try:
                    data = _read_plain(path, MOST_BYTES)
                except _Skip:
                    raise Refused("What was written for the cloud computer could not be read back, so nothing was made.") from None
                if _found(data, vault_match, sign_ins):
                    raise Refused(CAUGHT)


# ── the one call ──────────────────────────────────────────────────────────────────────────────


def _checked_token(token: object, kind: object) -> str:
    if (not isinstance(token, str) or not 0 < len(token) <= _LONGEST_TOKEN
            or not re.fullmatch(r"[\x21-\x7e]+", token)):
        raise Refused("The key or credits token for the cloud computer must be one line of plain letters and signs.")
    if kind not in TOKEN_KINDS:
        raise Refused("Say whether it is a key or a credits token.")
    return token


def make(into: str | os.PathLike, *, store, data_folder: str | os.PathLike, agent_id: str, workspace_id: int,
         token: str, token_kind: str, vault_match: secretscan.VaultMatch | None,
         sign_ins: Iterable[str | os.PathLike], company: bool = False) -> Package:
    """Make the package for `agent_id`'s cloud computer, for its work in `workspace_id`, in the folder `into`
    (which must not exist yet). `token` is the one key or credits token made for that machine (`token_kind`).
    `vault_match` is the Vault's match call (`secretscan.VaultMatch`); `sign_ins` are the plans' sign-in files
    (`plan_sign_ins`). Company memory goes only with `company=True`. Refused, with nothing left behind, when
    anything cannot be read or judged."""
    if not callable(vault_match):
        raise Refused(NO_VAULT)
    token = _checked_token(token, token_kind)
    data = os.path.realpath(os.fspath(data_folder))
    homes = agent_homes(Path(data))
    if not isinstance(agent_id, str) or agent_id not in homes:
        raise Refused("That Agent is not in this Company.")
    home = homes[agent_id]
    workspace = next((one for one in store.workspaces() if one.id == workspace_id), None)
    if workspace is None or not workspace.folder:
        raise Refused("That Workspace has no folder.")
    if agent_id not in workspace.member_ids and agent_id not in workspace.reader_ids:
        raise Refused("That Agent does not work in this Workspace.")
    root = os.path.realpath(workspace.folder)
    if not os.path.isdir(root):
        raise Refused("The Workspace's folder is not there.")
    real_homes = tuple(os.path.realpath(one) for one in homes.values())
    places = (data, *real_homes)
    if any(folder_rules.inside(root, place) for place in places):
        raise Refused("The Workspace's folder is inside Joyfillia's data folder, so nothing of it goes.")

    sign_in_list = [Path(one) for one in sign_ins]
    secrets = _sign_in_strings(sign_in_list)
    sign_in_paths = tuple(os.path.realpath(one) for one in sign_in_list)
    sign_in_names = SIGN_IN_NAMES | {_plain(one.name) for one in sign_in_list}
    try:
        if _holds_secret(token.encode("ascii"), vault_match, secrets) or any(token in one for one in secrets):
            raise Refused("That key or token is a value kept in the Vault or a plan's sign-in. Make one for the "
                          "cloud computer alone.")
    except _VaultUnasked:
        raise Refused(NO_VAULT) from None

    target = Path(os.path.abspath(os.fspath(into)))
    if os.path.lexists(target) or not target.parent.is_dir():
        raise Refused("Give a new folder for the package, in a folder that exists.")
    real_target = os.path.join(os.path.realpath(target.parent), target.name)
    if any(folder_rules.inside(real_target, place) for place in (root, *places)):
        raise Refused("The package cannot be made inside the Workspace or Joyfillia's data folder.")
    try:
        os.mkdir(target)
    except OSError:
        raise Refused("The package's folder could not be made.") from None

    files: list[str] = []
    size = [0]

    def write(place: str, content: bytes) -> None:
        size[0] += len(content)
        if size[0] > MOST_BYTES:
            raise Refused("The package would be larger than Joyfillia sends to a cloud computer.")
        path = target.joinpath(*place.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "xb") as out:
            out.write(content)
        files.append(place)

    left_out: list[LeftOut] = []
    try:
        _settings(Path(home), write, left_out, vault_match, secrets)
        _workspace(root, (*places, real_target), sign_in_paths, sign_in_names, write, left_out, vault_match, secrets)
        write("memories.json", _memories(store, workspace, bool(company), left_out, vault_match, secrets))
        write("token", token.encode("ascii"))
        manifest = {"format": FORMAT, "agent": agent_id, "workspace": workspace.name, "token_kind": token_kind,
                    "company_memory": bool(company), "files": sorted(files)}
        with open(target / "manifest.json", "xb") as out:
            out.write(json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8"))
        _net(target, vault_match, secrets)
    except _VaultUnasked:
        shutil.rmtree(target, ignore_errors=True)
        raise Refused(NO_VAULT) from None
    except OSError:
        shutil.rmtree(target, ignore_errors=True)
        raise Refused("The package could not be written, so nothing was made.") from None
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return Package(target, tuple(sorted(files)), tuple(left_out))
