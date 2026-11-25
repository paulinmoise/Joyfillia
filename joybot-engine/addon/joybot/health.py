"""Memory in use, and the report to copy when something breaks (stage 7, phase 5).

This module owns both rules. The screens show what it answers; they never word a field of the
report or choose a log line.

Memory in use. Read with the engine's process library (psutil), for this user's processes only:
  - the engine: the add-on's own process and its children;
  - an Agent's program: a process whose command line is the engine's (`hermes`, `hermes_cli.main`,
    `tui_gateway`, matched by whole token, never by a piece of a word) and that selects a hired
    Agent's profile with `-p` or `--profile`, with its children;
  - the app: the nearest process above the engine named in APP_NAMES, with its children that are
    neither of the above.
A command line is read only for a program named python* or hermes*, and only to match it; it is
never kept or shown. No process's environment is read. A figure that cannot be read is None, "not read", never a guess.

The report. Made on this computer from named fields only: versions, memory, settings that are not
secret. Every value is checked against a narrow form first (`_plain`), and one it cannot read is
written "not read". Agents are numbered in it, not named. It holds no words of a conversation, no
Memory, no file, and it is never uploaded: the Owner copies it.

Log lines join it only on the Owner's press (`with_logs=True`), and the screen shows him the whole
text before he copies it. The last LOG_LINES lines of the data folder's `logs/errors.log`:
  0. read only from a plain folder and a plain file with one name, judged on the opened handle
     (`_read_log`); made NFKC and split on every break Python knows;
  1. a line longer than MOST_LINE_CHARS left out whole, never cut;
  2. the engine's own removal of keys, called with `force=True` so that its switch
     (`security.redact_secrets`) cannot turn it off; a line it changes is left out, never shown as
     it left it (it keeps a key's first and last characters);
  3. a line naming a password, token, secret, key, session, cookie, pin, otp or credential with a
     value (`_NAMED_VALUE`), or holding a bare 40-character secret (`_AWS_SHAPED`), left out whole;
  4. the key check (`secretscan.check_text`): a line it finds anything in is left out;
  5. the lines are grouped into records (`_records`, opened by `_RECORD_START`); a record with a
     line of 2 or 4 in it is left out whole, with the record before and the record after;
  6. every run of lines that holds a key only when read joined with no break (`_joined_runs`);
  7. in what is kept, the data folder, the home folder and the user's name (SHORTEST_NAME letters
     or more) written `<data>`, `<home>`, `<user>`, after every check, so a name never cuts a key;
  8. what is left is checked again; a finding there, a finding with no line, a removal that cannot
     run or that changes the count of lines leaves out every line.
Known limit: with the engine's removal not working, a key's head too short for the key check, on a
line of its own in a record far from its tail, is not recognised.
Every log line is written after LOG_MARK, and the header gives the counts, from code. What was left
out is said in SENTENCES. A line of what the Owner or an Agent wrote can still be in it: the screen
says so before he copies.

Written debt: no Vault match yet (stage 5's interface joins here as `vault_match`); a process whose
parent's id was taken again by another program may be counted with the wrong one (the figures are
shown, nothing is decided on them); an Agent's program of another install on this computer, of the
same user and the same Agent's id, would be counted as this one's.
"""

from __future__ import annotations

import contextlib
import errno
import getpass
import os
import platform
import re
import sqlite3
import stat
import sys
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from . import attach, secretscan, system

APP_NAMES = frozenset({"joyfillia", "electron"})
"""The app's own program, by its file name without `.exe`: packaged, and run from source."""
LOG_FILE = Path("logs") / "errors.log"
"""The engine's log of warnings and errors: the fewest words of a conversation of its logs."""
LOG_LINES = 200
MOST_LOG_BYTES = 1024 * 1024
"""At most this much is read from the end of the log."""
MOST_LINE_CHARS = 2000
"""A longer line is left out whole, never cut: a cut could leave half a key that no check knows."""

SENTENCES = {
    "no-log": "There is no log yet.",
    "unreadable": "The log could not be read, so no lines were added.",
    "not-cleaned": "Keys could not be removed from the log lines, so none were added.",
    "not-checked": "The log lines could not be fully checked for keys, so none were added.",
    "too-long": "Longer than Joyfillia checks.",
    "removed": "The engine took a key out of it.",
    "unsafe": "The report could not be made safely. Nothing was added to it.",
    "not-plain": "The log is not a plain file of its own (a link, a junction, a second name or a pipe), so no lines were added.",
    "named": "Names a password, a token or a secret with a value.",
    "beside": "In or beside a record a key was found in or taken out of.",
    "split": "Part of a key cut over several lines.",
}
"""Why log lines were left out. Shown to the Owner as they are."""

LOG_MARK = "| "
"""Begins every log line in the report, so no log line can pass for the report's own words."""
JOINED_REACH = 160
"""The log is also read joined with no breaks, this many characters on each side of every break."""
_NAMED_VALUE = re.compile(
    r"(?:pass\w*|pwd|secret\w*|token\w*|api[\W_]{0,2}key\w*|auth\w*|credential\w*|private[_\-]?key\w*|session\w*"
    r"|cookie\w*|bearer|(?<![A-Za-z])(?:key|pin|otp)(?![A-Za-z]))\W{0,3}\S",
    re.IGNORECASE,
)
"""A secret's name followed within three characters by a value, anywhere in a line. The short names
(key, pin, otp) count only as words of their own, so "keyboard", "ping" and "monkey" are not names."""
_AWS_SHAPED = re.compile(r"(?<![A-Za-z0-9/+=])(?=[A-Za-z0-9/+]*[A-Z])(?=[A-Za-z0-9/+]*[a-z])[A-Za-z0-9/+]{40}(?![A-Za-z0-9/+=])")
"""A bare value shaped like a cloud provider's 40-character secret key, anywhere: both cases of letter
(a git commit's 40 characters are lower case and are not this)."""
_RECORD_START = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}|(?:DEBUG|INFO|WARNING|ERROR|CRITICAL)\b")
"""How a record of the engine's log opens (`hermes_logging._LOG_FORMAT`: its time stamp, then its
level), or a line that begins with a level. Every line up to the next such start is the same record."""
SHORTEST_NAME = 4
"""A user name shorter than this is not written `<user>`: it would cut words, and keys, apart."""
_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
_COMMAND_LINE_NAMES = ("python", "hermes")
"""A process's command line is read only when its program's name starts so: the engine and the
Agents' programs. The app is known by its name, the engine by its id."""

_ENGINE_NAMES = frozenset({"hermes", "hermes-agent", "hermes-acp"})
_EXTENSIONS = (".exe", ".cmd")
_PLAIN = re.compile(r"[A-Za-z0-9 ._+\-()/]{1,64}")
_READ = object()


@dataclass(frozen=True)
class Proc:
    """One process as this module needs it. `rss` is None when it could not be read."""

    pid: int
    ppid: int
    name: str
    argv: tuple[str, ...]
    rss: int | None


@dataclass(frozen=True)
class AgentMemory:
    id: str
    """The Agent's id (its profile). The screen shows the name; the report shows neither."""
    bytes: int | None


@dataclass(frozen=True)
class Memory:
    app: int | None
    engine: int | None
    agents: tuple[AgentMemory, ...]
    """Only the Agents whose program is running: those at work."""
    total: int | None
    """The computer's memory."""

    @property
    def in_use(self) -> int | None:
        """All of it added up, or None when any part was not read."""
        parts = [self.app, self.engine, *(agent.bytes for agent in self.agents)]
        return None if any(part is None for part in parts) else sum(parts)

    def as_dict(self) -> dict:
        return {
            "app": self.app,
            "engine": self.engine,
            "agents": [{"id": agent.id, "bytes": agent.bytes} for agent in self.agents],
            "in_use": self.in_use,
            "total": self.total,
        }


@dataclass(frozen=True)
class Report:
    text: str
    """The whole report, exactly what is shown and copied."""
    log_lines: int
    """How many log lines are in it."""
    left_out: tuple[str, ...]
    """Why log lines were left out, one sentence each. Empty when none were, or none were asked for."""

    def as_dict(self) -> dict:
        return {"text": self.text, "log_lines": self.log_lines, "left_out": list(self.left_out)}


# ── memory in use ────────────────────────────────────────────────────────────


def _stem(token: str) -> str:
    name = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
    for extension in _EXTENSIONS:
        if name.endswith(extension):
            return name[: -len(extension)]
    return name


def _is_engine(argv: tuple[str, ...]) -> bool:
    for token in argv:
        lower = token.replace("\\", "/").lower()
        if _stem(token) in _ENGINE_NAMES or lower in ("hermes_cli.main", "tui_gateway"):
            return True
        if lower.startswith("tui_gateway.") or lower == "hermes_cli/main.py" or lower.endswith("/hermes_cli/main.py"):
            return True
    return False


def _profile(argv: tuple[str, ...]) -> str | None:
    """The one profile a command line selects, or None for none or more than one."""
    chosen = set()
    for i, token in enumerate(argv):
        if token in ("-p", "--profile") and i + 1 < len(argv):
            chosen.add(argv[i + 1].strip().lower())
        elif token.startswith("--profile="):
            chosen.add(token.split("=", 1)[1].strip().lower())
    return chosen.pop() if len(chosen) == 1 else None


def _processes() -> list[Proc]:
    """This user's processes, through psutil. Empty when it cannot be used."""
    try:
        import psutil

        me = psutil.Process().username()
    except Exception:
        return []
    found = []
    for process in psutil.process_iter(["pid", "ppid", "name", "username"]):
        try:
            info = process.info
            if info.get("username") != me:
                continue
            name = str(info.get("name") or "")
            argv: tuple[str, ...] = ()
            if _stem(name).startswith(_COMMAND_LINE_NAMES):
                with contextlib.suppress(Exception):
                    argv = tuple(str(token) for token in process.cmdline())
            try:
                rss = int(process.memory_info().rss)
            except Exception:
                rss = None
            found.append(Proc(int(info["pid"]), int(info.get("ppid") or 0), name, argv, rss))
        except Exception:
            continue  # gone, or not ours to read
    return found


def _total() -> int | None:
    try:
        import psutil

        return int(psutil.virtual_memory().total)
    except Exception:
        return None


def _sum(processes: Iterable[Proc]) -> int | None:
    figures = [process.rss for process in processes]
    if not figures or any(figure is None or figure < 0 for figure in figures):
        return None
    return sum(figures)


def memory_in_use(root: Path, *, processes: Iterable[Proc] | None = None, me: int | None = None, total=_READ) -> Memory:
    """The memory of the app, the engine and each Agent at work. `processes`, `me` and `total` are
    for tests; by default they are read from this computer."""
    found = {process.pid: process for process in (_processes() if processes is None else processes)}
    me = os.getpid() if me is None else me
    hired = {agent_id.lower(): agent_id for agent_id in attach.agent_homes(root)}

    above_me: list[int] = []
    seen = {me}
    at = found[me].ppid if me in found else None
    while at in found and at not in seen:
        seen.add(at)
        above_me.append(at)
        at = found[at].ppid
    app_root = next((pid for pid in above_me if _stem(found[pid].name) in APP_NAMES), None)

    def mark(pid: int) -> str | None:
        """Whose a process is: 'engine', 'app', an Agent's id, or None."""
        seen: set[int] = set()
        while pid in found and pid not in seen:
            seen.add(pid)
            if pid == me:
                return "engine"
            if pid == app_root:
                return "app"
            process = found[pid]
            if pid not in above_me and _is_engine(process.argv):
                agent = hired.get(_profile(process.argv) or "")
                if agent is not None:
                    return "agent:" + agent
            pid = process.ppid
        return None

    groups: dict[str, list[Proc]] = {}
    for pid, process in found.items():
        owner = mark(pid)
        if owner is not None:
            groups.setdefault(owner, []).append(process)

    agents = tuple(
        AgentMemory(owner.split(":", 1)[1], _sum(group))
        for owner, group in sorted(groups.items(), key=lambda item: -(_sum(item[1]) or 0))
        if owner.startswith("agent:")
    )
    return Memory(
        app=_sum(groups.get("app", [])) if app_root is not None else None,
        engine=_sum(groups.get("engine", [])),
        agents=agents,
        total=_total() if total is _READ else total,
    )


# ── the report ───────────────────────────────────────────────────────────────


def _plain(value: object) -> str:
    """The value when it is a short plain word or number, else "not read"."""
    text = str(value).strip() if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
    return text if _PLAIN.fullmatch(text) else "not read"


def _addon_version() -> object:
    return (Path(__file__).resolve().parent / "VERSION").read_text(encoding="utf-8").strip()


def _engine_stamp() -> object:
    """The engine's install stamp's version; its placeholder 0.0.0 without one."""
    import hermes_cli

    return hermes_cli.__version__


def _engine_identity() -> object:
    """The engine's own account of what it is (`hermes_cli.version_info`): for a checkout with no stamp it reads the
    release its history is at from git, once per process and within the engine's own time limit."""
    from hermes_cli.version_info import get_version_info

    return get_version_info()


def _engine_version() -> object:
    """The engine's version from its install stamp. Without one, a run from source: the release the checkout is at,
    as the engine itself says, written "(run from source)" (brief 166, fault 7); never the network. When neither is
    known, the placeholder, which `_version` writes "not read"."""
    stamped = _engine_stamp()
    if not _PLACEHOLDER_VERSION.fullmatch(str(stamped)):
        return stamped
    identity = _engine_identity()
    base = getattr(identity, "base_version", "")
    if getattr(identity, "source", "") == "git" and isinstance(base, str) and _RELEASE.fullmatch(base):
        return f"{base} (run from source)"
    return stamped


def _app_version(root: Path) -> object:
    """The app's own version, as the app hands it to the add-on at every start of the engine (`online.py` owns
    the four values it hands). The package's stand-in 0.0.0 is what an app run from source hands: said so (brief
    166). An engine not started by the app has none: "not read"."""
    from . import online

    handed = online.handed_app_version(home=root)
    return "run from source" if handed is not None and _PLACEHOLDER_VERSION.fullmatch(handed) else handed


_PLACEHOLDER_VERSION = re.compile(r"0\.0\.0(?:[-+].*)?")
"""A version that only stands in for one (the engine without a stamp, the app run from source): never shown."""
_RELEASE = re.compile(r"\d{1,4}\.\d{1,4}\.\d{1,6}")
"""A release as the engine's git history names it."""


def _version(field) -> str:
    text = _read(field)
    return "not read" if _PLACEHOLDER_VERSION.fullmatch(text) else text


def _read(field) -> str:
    try:
        return _plain(field())
    except Exception:
        return "not read"


def _size(figure: int | None) -> str:
    if figure is None:
        return "not read"
    if figure >= 1024**3:
        return f"{figure / 1024**3:.1f}".removesuffix(".0") + " GB"
    return f"{round(figure / 1024**2)} MB"


def _fields(root: Path, memory: Memory) -> list[str]:
    this_system = " ".join(_read(part) for part in (platform.system, platform.release)) + f" ({_read(platform.machine)})"
    try:
        light = attach.read_light_mode(root)
        light_line = (f"on, {_plain(light['tasks_at_once'])} Tasks at once" if light["on"] is True
                      else f"off, {_plain(light['tasks_at_once'])} Tasks at once" if light["on"] is False else "not read")
    except Exception:
        light_line = "not read"
    try:
        hired = str(len(attach.agent_homes(root)))
    except Exception:
        hired = "not read"
    of_all = f" of {_size(memory.total)}" if memory.total is not None else ""
    lines = [
        "Joyfillia report",
        f"Joyfillia app: {_version(lambda: _app_version(root))}",
        f"Joyfillia add-on: {_read(_addon_version)}",
        f"Engine: {_version(_engine_version)}",
        f"Python: {_read(platform.python_version)}",
        f"System: {this_system}",
        f"Memory in use: {_size(memory.in_use)}{of_all}",
        f"  Joyfillia: {_size(memory.app)}",
        f"  The engine: {_size(memory.engine)}",
        *(f"  Agent {number}: {_size(agent.bytes)}" for number, agent in enumerate(memory.agents, 1)),
        f"Agents at work: {len(memory.agents)}",
        f"Agents hired: {hired}",
        f"Light mode: {light_line}",
        f"JoyBot's records: {_records_line(root)}",
    ]
    return lines


_RECORDS_HELD = "Every Agent waits. Restart Joyfillia; if this line stays, send this report."
_RECORDS_NOT_THE_ONE = (
    "Every Agent waits, and restarting does not change it. Joyfillia has no button yet to start JoyBot's records "
    "afresh (Budgets, spending and settings would begin empty again); until it has one, send this report to the one "
    "who supports you."
)
"""Send back 1 of review 194: the witness says the store is not the one made (`witness.py`)."""


def _records_line(root: Path) -> str:
    """Whether the store can be read, as the guard's hooks open it (brief 183): a store the guard cannot read holds
    every Agent, so the report says so and what to do. Never makes a missing store."""
    from . import in_time, witness
    from .store import StoreMissing, StoreNotTheOne, _is_busy

    try:
        store = in_time.short_store(root / attach.ADDON_NAME)
    except StoreNotTheOne as error:
        return f"not the ones JoyBot kept: {error}. {_RECORDS_NOT_THE_ONE}"
    except witness.Busy:
        return "busy for a moment (another program is writing them)"
    except StoreMissing:
        return f"missing. {_RECORDS_HELD}"
    except sqlite3.OperationalError as error:
        return "busy for a moment (another program is writing them)" if _is_busy(error) else f"cannot be read. {_RECORDS_HELD}"
    except Exception:
        return f"cannot be read. {_RECORDS_HELD}"
    try:
        store.read("SELECT count(*) FROM spend")
    except Exception:
        return f"cannot be read. {_RECORDS_HELD}"
    finally:
        store.close()
    try:
        mended = witness.read(root / attach.ADDON_NAME)
    except (OSError, ValueError):
        mended = None
    if mended is not None and mended.mended:
        # Send back 2 of review 194: a witness a power cut damaged is mended from a whole store, and said here.
        return f"read; the record that vouches for them was damaged and was mended from them ({mended.mended})"
    return "read"


def _engine_removal(text: str) -> str:
    """The engine's own removal of keys, forced on whatever its settings say."""
    from agent.redact import redact_sensitive_text

    cleaned = redact_sensitive_text(text, force=True)
    if not isinstance(cleaned, str):
        raise TypeError("the engine's removal did not answer with text")
    return cleaned


def _is_link(about: os.stat_result) -> bool:
    """A link, or on Windows any reparse point: a junction, a mount, a link of any kind."""
    return stat.S_ISLNK(about.st_mode) or bool(getattr(about, "st_file_attributes", 0) & _REPARSE_POINT)


def _same(one: os.stat_result, other: os.stat_result) -> bool:
    return (one.st_dev, one.st_ino) == (other.st_dev, other.st_ino)


def _read_log(root: Path) -> tuple[bytes | None, bool, str | None]:
    """The end of the log: its bytes, whether the first line may be cut, or None and the reason why not.
    The folder `logs` must be a plain folder and the log a plain file with one name: no link, no
    junction, no second hard link, no pipe or device. The file is opened without following a link
    and without waiting, and the opened handle is what is judged, not the path."""
    folder = root / LOG_FILE.parent
    try:
        folder_about = os.lstat(folder)
    except FileNotFoundError:
        return None, False, "no-log"
    except OSError:
        return None, False, "unreadable"
    if _is_link(folder_about) or not stat.S_ISDIR(folder_about.st_mode):
        return None, False, "not-plain"
    flags = os.O_RDONLY | _flag("O_NOFOLLOW") | _flag("O_NONBLOCK") | _flag("O_BINARY") | _flag("O_NOINHERIT") | _flag("O_CLOEXEC")
    folder_fd = fd = None
    try:
        try:
            if os.open in os.supports_dir_fd and hasattr(os, "O_DIRECTORY"):
                folder_fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | _flag("O_NOFOLLOW") | _flag("O_CLOEXEC"))
                if not _same(os.fstat(folder_fd), folder_about):
                    return None, False, "not-plain"  # the folder was swapped after it was looked at
                fd = os.open(LOG_FILE.name, flags, dir_fd=folder_fd)
            else:  # Windows: no opening beside a handle, so the names are looked at before and after
                file_about = os.lstat(root / LOG_FILE)
                if _is_link(file_about) or not stat.S_ISREG(file_about.st_mode):
                    return None, False, "not-plain"
                fd = os.open(root / LOG_FILE, flags)
                folder_after = os.lstat(folder)
                if _is_link(folder_after) or not _same(folder_after, folder_about) or not _same(os.fstat(fd), file_about):
                    return None, False, "not-plain"
        except FileNotFoundError:
            return None, False, "no-log"
        except OSError as error:
            return None, False, "not-plain" if error.errno in (errno.ELOOP, errno.EMLINK, errno.ENXIO) else "unreadable"
        about = os.fstat(fd)
        if not stat.S_ISREG(about.st_mode) or about.st_nlink != 1 or _is_link(about):
            return None, False, "not-plain"
        start = max(0, about.st_size - MOST_LOG_BYTES)
        os.lseek(fd, start, os.SEEK_SET)
        pieces, room = [], MOST_LOG_BYTES
        while room > 0:
            piece = os.read(fd, min(room, 64 * 1024))
            if not piece:
                break
            pieces.append(piece)
            room -= len(piece)
        return b"".join(pieces), start > 0, None
    except OSError:
        return None, False, "unreadable"
    finally:
        for handle in (fd, folder_fd):
            if handle is not None:
                os.close(handle)


def _flag(name: str) -> int:
    return getattr(os, name, 0)


def _last_lines(root: Path) -> tuple[list[str] | None, str | None]:
    """The log's last lines, made NFKC first (so letters written wide or in another form are read as
    the plain ones), split on every break Python knows; or None and the reason why not."""
    data, cut, why = _read_log(root)
    if data is None:
        return None, why
    lines = unicodedata.normalize("NFKC", data.decode("utf-8", "replace")).splitlines()
    if cut and lines:
        lines = lines[1:]  # the first may be cut
    return lines[-LOG_LINES:], None


# ── places and names ─────────────────────────────────────────────────────────


def _home() -> str:
    return str(Path.home())


def _user_names() -> tuple[str, ...]:
    """The user's name as the system gives it, and as the home folder is named."""
    names = []
    with contextlib.suppress(Exception):
        names.append(getpass.getuser())
    with contextlib.suppress(Exception):
        names.append(Path(_home()).name)
    return tuple(name for name in names if name and name.strip())


def _short_form(path: str) -> str | None:
    """Windows' short 8.3 form of a folder (`C:\\Users\\ALICES~1`); None elsewhere, and when it cannot be told."""
    return system.short_path(path)


def _path_forms(path: str) -> set[str]:
    """A folder as a log may write it: either slash, doubled backslashes, and its short form."""
    forms = set()
    for one in {path, _short_form(path)}:
        one = (one or "").rstrip("/\\")
        if not one:
            continue
        forward, back = one.replace("\\", "/"), one.replace("/", "\\")
        forms |= {one, forward, back, back.replace("\\", "\\\\")}
    return forms


def _places(root: Path) -> tuple[re.Pattern[str], dict[str, str]] | None:
    """One pattern for the data folder, the home folder and the user's name, longest first, without
    case, and the word each is written as: `<data>`, `<home>`, `<user>`. None when there is nothing."""
    words: dict[str, str] = {}
    for path, word in ((str(root), "<data>"), (_home(), "<home>")):
        for form in _path_forms(path):
            words.setdefault(form.casefold(), word)
    for name in _user_names():
        if len(name) >= SHORTEST_NAME:
            words.setdefault(name.casefold(), "<user>")
    words = {form: word for form, word in words.items() if form}
    if not words:
        return None
    pattern = re.compile("|".join(re.escape(form) for form in sorted(words, key=len, reverse=True)), re.IGNORECASE)
    return pattern, words


def _placed(line: str, places: tuple[re.Pattern[str], dict[str, str]] | None) -> str:
    """The line with every place and name written as its word, in one pass, so no word is read again."""
    if places is None:
        return line
    pattern, words = places
    return pattern.sub(lambda match: words.get(match.group(0).casefold(), "<user>"), line)


# ── which lines may join the report ──────────────────────────────────────────


def _records(lines: list[str]) -> list[int]:
    """Which record each line belongs to: a record opens at a line matching _RECORD_START, and the lines
    after it, up to the next opening, are part of it. A log in which no line opens one is one record."""
    record, numbers = 0, []
    for number, line in enumerate(lines):
        if number and _RECORD_START.match(line):
            record += 1
        numbers.append(record)
    return numbers


def _kinds(findings: Iterable[secretscan.Finding]) -> list[str]:
    return sorted(finding.kind for finding in findings)


def _split_across(lines: list[str], first: int, last: int) -> bool:
    """Whether lines `first` to `last`, joined with no break, hold a finding they do not hold with
    every break kept: a key cut over breaks."""
    window = lines[first:last + 1]
    return _kinds(secretscan.check_text("joined", "".join(window))) != _kinds(secretscan.check_text("joined", "\n".join(window)))


def _found(lines: list[str], first: int, last: int) -> frozenset[str]:
    """The findings of lines `first` to `last` joined with no break, by id: an id names the value found,
    so a line whose loss changes the set holds part of a key."""
    return frozenset(finding.id for finding in secretscan.check_text("joined", "".join(lines[first:last + 1])))


def _joined_runs(lines: list[str]) -> set[int] | None:
    """The lines of every run that holds a key only when read joined with no break; None when that
    could not be checked. A run starts as the lines within JOINED_REACH characters of a break, then
    loses a line at either end only while what is found, value for value, stays the same."""
    starts, at = [], 0
    for line in lines:
        starts.append(at)
        at += len(line)
    out: set[int] = set()
    try:
        for break_at in range(1, len(lines)):
            here = starts[break_at]
            first = break_at - 1
            while first > 0 and starts[first] + len(lines[first]) > here - JOINED_REACH and starts[first] > here - JOINED_REACH:
                first -= 1
            last = break_at
            while last < len(lines) - 1 and starts[last + 1] < here + JOINED_REACH:
                last += 1
            if not _split_across(lines, first, last):
                continue
            found = _found(lines, first, last)
            while first < last - 1 and _found(lines, first + 1, last) == found:
                first += 1
            while last > first + 1 and _found(lines, first, last - 1) == found:
                last -= 1
            out.update(range(first, last + 1))
    except Exception:
        return None
    return out


def _plural(count: int) -> str:
    return f"{count} line{'' if count == 1 else 's'} left out"


@dataclass(frozen=True)
class _Lines:
    kept: tuple[str, ...]
    left: int
    """How many lines were left out."""
    left_out: tuple[str, ...]


def _none(why: str, left: int = 0) -> _Lines:
    return _Lines((), left, (SENTENCES[why],))


def _clean_lines(root: Path) -> _Lines:
    """The log lines that may join the report, and what was left out, why. Every check reads the text
    as it is; the places and names are written only in what is kept, at the end."""
    lines, why = _last_lines(root)
    if lines is None:
        return _none(why)
    every = len(lines)
    out: dict[int, str] = {}  # line -> why it is left out; the first reason stands

    def leave(number: int, sentence: str) -> None:
        out.setdefault(number, sentence)

    for number, line in enumerate(lines):
        if len(line) > MOST_LINE_CHARS:
            leave(number, SENTENCES["too-long"])
    looked_at = [number for number in range(every) if number not in out]
    try:
        after = _engine_removal("\n".join(lines[number] for number in looked_at)).split("\n")
    except Exception:
        return _none("not-cleaned", every)
    if len(after) != len(looked_at):
        return _none("not-checked", every)  # lines no longer match lines
    touched: set[int] = set()
    for number, cleaned in zip(looked_at, after, strict=True):
        if cleaned != lines[number]:
            touched.add(number)
            leave(number, SENTENCES["removed"])
    for number in looked_at:
        if _NAMED_VALUE.search(lines[number]) or _AWS_SHAPED.search(lines[number]):
            leave(number, SENTENCES["named"])
    order = [number for number in looked_at if number not in out]
    try:
        findings = secretscan.check_text("errors.log", "\n".join(lines[number] for number in order))
    except Exception:
        return _none("not-checked", every)
    if any(not 1 <= finding.line <= len(order) for finding in findings):
        return _none("not-checked", every)
    for finding in findings:
        number = order[finding.line - 1]
        touched.add(number)
        leave(number, secretscan.SENTENCES.get(finding.kind, SENTENCES["not-checked"]))
    records = _records(lines)
    bad = {records[number] + step for number in touched for step in (-1, 0, 1)}
    for number in range(every):
        if records[number] in bad:
            leave(number, SENTENCES["beside"])
    runs = _joined_runs(lines)
    if runs is None:
        return _none("not-checked", every)
    for number in sorted(runs):
        leave(number, SENTENCES["split"])
    places = _places(root)
    kept = [_placed(lines[number], places) for number in range(every) if number not in out]
    try:
        again = secretscan.check_text("errors.log", "\n".join(kept)) if kept else ()
    except Exception:
        again = (None,)
    if again:
        return _none("not-checked", every)
    counts: dict[str, int] = {}
    for sentence in out.values():
        counts[sentence] = counts.get(sentence, 0) + 1
    return _Lines(
        kept=tuple(kept),
        left=len(out),
        left_out=tuple(f"{_plural(count)}: {sentence}" for sentence, count in counts.items()),
    )


def make_report(root: Path, *, with_logs: bool = False, memory: Memory | None = None) -> Report:
    """The report to copy. Log lines only when the Owner pressed for them (`with_logs`)."""
    memory = memory_in_use(root) if memory is None else memory
    fields = _fields(root, memory)
    if with_logs:
        lines = _clean_lines(root)
        header = f"Log lines, the last {LOG_LINES} of {LOG_FILE.as_posix()}: {len(lines.kept)} shown, {lines.left} left out."
        logs = [header, *(LOG_MARK + line for line in lines.kept), *(f"({sentence})" for sentence in lines.left_out)]
        report = _checked(fields + logs, len(lines.kept), lines.left_out)
        if report is not None:
            return report
        fields = fields + ["Log lines: not added.", f"({SENTENCES['not-checked']})"]
        left = (SENTENCES["not-checked"],)
    else:
        fields = fields + ["Log lines: not added."]
        left = ()
    # The key check read the whole report and found something: the log lines went. If it still finds
    # anything in the named fields, nothing is given but the sentence why.
    return _checked(fields, 0, left) or Report(SENTENCES["unsafe"] + "\n", 0, (SENTENCES["unsafe"],))


def _checked(lines: list[str], log_lines: int, left_out: tuple[str, ...]) -> Report | None:
    """The report, once the key check has read all of it and found nothing; else None."""
    text = "\n".join(lines) + "\n"
    try:
        clean = not secretscan.check_text("report", text)
    except Exception:
        clean = False
    return Report(text, log_lines, left_out) if clean else None
