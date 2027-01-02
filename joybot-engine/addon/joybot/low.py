"""An Agent on a key runs its terminal commands at Windows' Low integrity level (briefs 030 and 031).

The engine and an Agent's programs are the same Windows user, so no permission on the data folder can tell
them apart. A program at Low cannot write a file that has no label, and nothing in the data folder has one.
So each command of an Agent on a key is started at Low, through this file run as a script:

    python -I low.py                 the Agent's command, from JOYFILLIA_COMMAND, in Joyfillia's copy of Git
    python -I low.py PROGRAM ARGS    that program at Low (used by the tests)

Run as a script it imports nothing of the add-on: standard library only. The engine's own shell never runs
anything a Low program wrote; it only reads back the folder the command ended in, for `cd`.
A Workspace's folder gets one label so that Low may write there (`label_low`). The file `OFF_FILE` in the
data folder turns all of it off at the next command.
"""

from __future__ import annotations

import base64
import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import types
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

OFF_FILE = "joybot-low-off"
LONGEST = 24_000
"""The longest command carried to the launcher: it travels in one environment variable (Windows: 32,767),
base64-coded, which makes it a third longer."""
_LONGEST_CODED = 32_000
SHUT_TOOLS = frozenset({"execute_code", "browser_exec", "browser_cdp", "computer_use"})
"""Tools that run an Agent's code, a page's script or clicks outside the terminal, at the engine's own level."""

NOT_RUN = "Joyfillia could not start this command at the safe level, so it was not run. Nothing was changed."
TOO_LONG = ("This command is too long for Joyfillia to start safely, so it was not run. Split it into shorter "
            "commands, or write the long part into a file in the Workspace first.")
SHELL_NOT_READY = "Joyfillia is still making the Agents' own copy of Git, so this command was not run. Try it again in a minute."
LAUNCHER_TYPED = ("This command starts Joyfillia's own launcher, which only Joyfillia may do, so it was not run. "
                  "Type the command itself: Joyfillia starts it at the safe level.")
ASK_THE_OWNER = ("Joyfillia's own folder belongs to the Owner, and no Agent's program may change it. If you need more "
                 "Budget, stop and ask the Owner, who raises it in Settings, under Budgets.")

DATA_FOLDER_SHUTTING = ("Joyfillia is shutting its own folder to programs at the safe level, so this command was not "
                        "run yet. That is done once and can take a while: try the command again in a few minutes.")
DATA_FOLDER_OPEN = ("This command was not run: programs at the safe level could still read Joyfillia's own folder, where "
                    "the keys are, and Joyfillia could not shut it. Tell the Owner: restarting Joyfillia tries again.")

_MARKER = "joyfillia-copy.txt"
_GIT_FOLDERS = ("bin", "cmd", "etc", "mingw64", "usr")
_REFUSED = ("permission denied", "access is denied", "unauthorizedaccess", "errno 13", "winerror 5", "error 5")
_INNER = ('export PATH="/usr/bin:/mingw64/bin:$PATH"; '
          "trap 'builtin pwd -W > \"$JOYFILLIA_CWD_FILE\" 2>/dev/null' EXIT; "
          '__joyfillia=$JOYFILLIA_COMMAND; unset JOYFILLIA_COMMAND; eval "$__joyfillia"')


class TooLong(ValueError):
    """The command cannot be carried to the launcher."""


# What the Agent typed, for each rewrite on its way. One note for the whole program, kept in the engine's
# memory only: the engine may load the add-on twice (seen: the middleware ran twice), and every copy reads it.
_NOTE = sys.modules.setdefault("joyfillia_low_typed", types.SimpleNamespace(typed={}, lock=threading.Lock()))


@contextmanager
def remembered(rewritten: str, typed: str) -> Iterator[None]:
    """While the rewritten command is on its way, what the Agent typed is known for it.

    The engine may ask the guard after the rewrite; the guard then judges the command as typed. Only a
    rewrite made here is known: a wrapper an Agent types itself is judged, and started at Low, as it is."""
    with _NOTE.lock:
        _NOTE.typed[rewritten] = typed
    try:
        yield
    finally:
        with _NOTE.lock:
            _NOTE.typed.pop(rewritten, None)


def as_typed(command: str) -> str:
    with _NOTE.lock:
        return _NOTE.typed.get(command, command)


def made_here(command: str) -> bool:
    """Whether the command is a rewrite on its way: already started at Low, not to be wrapped again."""
    with _NOTE.lock:
        return command in _NOTE.typed


def tool_off(tool: str) -> str:
    return (f"`{tool}` is off for Agents on a key: it would run outside the terminal, where Joyfillia's own "
            "folder is not shut. Use the terminal instead.")


def off_file_there(data_folder: str | Path) -> bool:
    """Whether the off file is in the data folder as a regular file: not a folder, a link or a junction
    (brief 262). The app's bridge can make a folder or a link of any name in one step, which must not switch
    Low off. Anything that goes wrong in asking counts as not there, so Low stays on."""
    import stat

    try:
        found = os.lstat(Path(data_folder) / OFF_FILE)
    except OSError:
        return False
    reparse = getattr(found, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    return stat.S_ISREG(found.st_mode) and not reparse


def is_on(data_folder: str | Path) -> bool:
    """Whether commands start at Low: on Windows, until the off file is in the data folder."""
    return os.name == "nt" and not off_file_there(data_folder)


def posix(path: str | Path) -> str:
    """A Windows path as Git's shell takes it, quoted or not: forward slashes, the drive kept."""
    return str(path).replace("\\", "/")


# ── where things are ──────────────────────────────────────────────────────────


def shell_folder() -> Path:
    """Joyfillia's copy of Git: at the normal level, so a Low program can run it but never change it."""
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "Joyfillia" / "shell"


def low_home(agent: str) -> Path:
    """An Agent's own folders for temp files and caches. Windows labels LocalLow itself Low."""
    safe = "".join(char if char.isalnum() or char in "-_" else "_" for char in agent) or "agent"
    profile = os.environ.get("USERPROFILE") or str(Path.home())
    return Path(profile) / "AppData" / "LocalLow" / "Joyfillia" / safe


def shell_bash() -> str:
    return os.environ.get("JOYFILLIA_LOW_SHELL") or str(shell_folder() / "usr" / "bin" / "bash.exe")


# ── the rewritten command ─────────────────────────────────────────────────────


def rewrite(command: str, *, python: str, launcher: str, low_home: str, cwd_file: str) -> str:
    """The command the engine's shell runs instead of `command`.

    The original rides in an environment variable, coded in URL-safe base64: as an argument it would be
    globbed, and Git's shell converts any variable that looks like a path on the way to a Windows program.
    It is also written above, as comment lines, so the engine's own danger check still reads it. After the
    launcher returns, only the folder the command ended in is read back, and only for `cd`."""
    coded = base64.urlsafe_b64encode(command.encode("utf-8")).decode("ascii")
    if len(command) > LONGEST or len(coded) > _LONGEST_CODED:
        raise TooLong(command[:40])
    q = shlex.quote
    shown = "\n".join("# " + line for line in (command.splitlines() or [""]))
    return (
        "# The command as the Agent typed it. It runs at Low, through Joyfillia's launcher on the last line.\n"
        f"{shown}\n"
        f"JOYFILLIA_COMMAND_B64={coded} JOYFILLIA_LOW_HOME={q(low_home)} JOYFILLIA_CWD_FILE={q(cwd_file)} "
        f"{q(python)} -I {q(launcher)}; "
        f"__joyfillia=$?; if [ -s {q(cwd_file)} ]; then builtin cd -- \"$(< {q(cwd_file)})\" 2>/dev/null; fi; "
        f"command rm -f -- {q(cwd_file)} 2>/dev/null; (exit $__joyfillia)"
    )


def starts_launcher(command: str) -> bool:
    """Whether a command hands something to Joyfillia's launcher (Windows reads names in any case)."""
    return "joyfillia_command" in command.lower()


def with_words(result, data_folder: str | Path, command: str = ""):
    """The terminal's result, with ASK_THE_OWNER added when Windows refused a write in Joyfillia's folder:
    a refusal, and that folder named in what the command said or in the command itself."""
    try:
        body = json.loads(result) if isinstance(result, str) else None
        output = body.get("output") if isinstance(body, dict) else None
        if not isinstance(output, str) or not _refused_in(output, data_folder, command):
            return result
        body["output"] = output.rstrip() + "\n\n" + ASK_THE_OWNER
        return json.dumps(body, ensure_ascii=False)
    except Exception:
        return result


def _refused_in(output: str, data_folder: str | Path, command: str = "") -> bool:
    said = output.lower()
    if "readonly database" not in said and not any(marker in said for marker in _REFUSED):
        return False
    said += "\n" + command.lower()
    folder = str(data_folder).lower().rstrip("\\/")
    spellings = {folder, folder.replace("\\", "/")}
    if len(folder) > 1 and folder[1] == ":":
        spellings.add("/" + folder[0] + folder[2:].replace("\\", "/"))
    return any(spelling in said for spelling in spellings)


# ── Joyfillia's copy of Git ───────────────────────────────────────────────────


def git_root(bash: str | Path) -> Path | None:
    """The folder of the Git that holds this bash (`<root>/usr/bin/bash.exe` or `<root>/bin/bash.exe`)."""
    path = Path(bash)
    base = path.parent.parent if path.parent.name.lower() == "bin" else None
    if base is not None and base.name.lower() == "usr":
        base = base.parent
    if base is None or not (base / "usr" / "bin" / "bash.exe").is_file():
        return None
    return base


def _stamp(source: Path) -> str:
    parts = [str(source.resolve())]
    for name in ("usr/bin/msys-2.0.dll", "usr/bin/bash.exe", "cmd/git.exe", "mingw64/bin/git.exe"):
        file = source / name
        if file.is_file():
            info = file.stat()
            parts.append(f"{name}:{info.st_size}:{info.st_mtime_ns}")
    return "\n".join(parts)


def copy_shell(source: Path, target: Path) -> bool:
    """Copy Git at `source` to `target`, unless the copy there is of the same Git. True when copied.

    The copy is made beside `target` and swapped in whole, so a half copy is never used."""
    stamp = _stamp(source)
    marker = target / _MARKER
    if marker.is_file() and marker.read_text(encoding="utf-8") == stamp:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    fresh = target.parent / f"{target.name}.new-{os.getpid()}"
    old = target.parent / f"{target.name}.old-{os.getpid()}"
    shutil.rmtree(fresh, ignore_errors=True)
    try:
        # Git's own folders only: other programs leave files in Git's folder (a cookies file was seen).
        for name in _GIT_FOLDERS:
            if (source / name).is_dir():
                shutil.copytree(source / name, fresh / name, symlinks=True)
        for name in ("dev", "tmp"):
            (fresh / name).mkdir(parents=True, exist_ok=True)
        (fresh / _MARKER).write_text(stamp, encoding="utf-8")
        if target.exists():
            target.rename(old)
        fresh.rename(target)
    finally:
        shutil.rmtree(fresh, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
    return True


def shell_ready() -> bool:
    folder = shell_folder()
    return (folder / _MARKER).is_file() and (folder / "usr" / "bin" / "bash.exe").is_file()


def copy_from_engine() -> bool | None:
    """Copy the Git the engine itself runs commands with. True when copied, False when the copy is of the
    same Git already, None when the engine has no Git to copy."""
    import importlib

    source = git_root(importlib.import_module("pm.shell").bash() or "")
    return None if source is None else copy_shell(source, shell_folder())


_PREPARING: list[threading.Thread] = []


def prepare_shell() -> None:
    """Start making the copy in the background, once per program, from the Git the engine itself uses."""
    if _PREPARING and _PREPARING[0].is_alive():
        return

    def make() -> None:
        try:
            copy_from_engine()
        except Exception:
            pass  # the next command asks again; until then commands are refused, never run plainly

    thread = threading.Thread(target=make, name="joyfillia-shell-copy", daemon=True)
    _PREPARING[:] = [thread]
    thread.start()


# ── a Workspace's label ───────────────────────────────────────────────────────


def _icacls(*args: str) -> bool:
    """`icacls` through the seam, by its full path in Windows's own folder (brief 223): by its bare name Windows looks
    first in the folder the process stands in. Only ever called with the add-on loaded as a package, never by the
    launcher."""
    from . import system

    return system.icacls(*args)


AGENTS_PLACE = ("Joyfillia", "Agents")


def agents_place() -> Path:
    """`<home>/Joyfillia/Agents`, where every Agent's own folder is made (agent_folders.py), as written. Kept here, the
    lowest of the modules that need it (agent_folders, own_places), so none imports another in a loop."""
    return Path.home().joinpath(*AGENTS_PLACE)


def missions_place() -> Path:
    """`<home>/Joyfillia/Missions`, where every Mission's folders are made (task_folders.py), as written: beside the
    Agents' own place."""
    return agents_place().parent / "Missions"


def unjudged(path: object) -> bool:
    """A path the rules on places here will not judge: not text, empty, not absolute, or holding a control character.
    Never left to `resolve` (the orchestrator's Windows run, after review 295): Windows' takes a NUL without a word,
    Linux's raises, and an empty or relative path becomes the folder the process stands in."""
    text = os.fspath(path) if isinstance(path, (str, os.PathLike)) else None
    return (not isinstance(text, str) or not text or not os.path.isabs(text)
            or any(ord(letter) < 0x20 or ord(letter) == 0x7F for letter in text))


def _by_place(folder: object, kept: Path) -> bool:
    """Whether `folder`, by its real path, is `kept`, lies in it, or holds it (`Joyfillia`, the home folder, the drive).
    True for a path it will not judge (`unjudged`) and when it cannot be told."""
    if unjudged(folder):
        return True
    try:
        found, place = Path(folder).resolve(), kept.resolve()
    except (OSError, ValueError, RuntimeError):
        return True
    return found == place or place in found.parents or found in place.parents


def by_agents_place(folder: object) -> bool:
    """Whether `folder` is, lies in or holds the Agents' own place (`_by_place`). own_places.by_agents_folders asks this
    of every spelling."""
    return _by_place(folder, agents_place())


def by_missions_place(folder: object) -> bool:
    """Whether `folder` is, lies in or holds the Missions' place (`_by_place`). own_places.by_missions_folders asks this
    of every spelling."""
    return _by_place(folder, missions_place())


def _may_label(folder: Path, data_folder: Path) -> bool:
    """A Workspace's folder: away from Joyfillia's own places (`_away_from_own`), and never the Agents' own folders or
    the Missions', a folder in them or one that holds them (review 295, finding 2; brief 406): its label would reach
    every Agent's folder, or every Task's."""
    return _away_from_own(folder, data_folder) and not by_agents_place(folder) and not by_missions_place(folder)


def _away_from_own(folder: Path, data_folder: Path) -> bool:
    """Never a folder whose label would reach the data folder, the home folder, the copy of Git, a whole
    drive or Windows' own folders: the label is inherited by everything below it. Never a path it will not judge
    (`unjudged`)."""
    if unjudged(folder):
        return False
    try:
        folder, data = folder.resolve(), Path(data_folder).resolve()
        home, shell = Path.home().resolve(), shell_folder().resolve()
    except (OSError, ValueError, RuntimeError):
        return False
    if folder.parent == folder:
        return False
    for place in (data, home, shell):
        if folder == place or folder in place.parents:  # the place itself, or a folder that holds it
            return False
    for place in (data, shell):
        if place in folder.parents:  # inside the data folder or the copy
            return False
    for name in ("WINDIR", "ProgramFiles", "ProgramFiles(x86)", "ProgramData"):
        system = os.environ.get(name)
        if system and (folder == Path(system).resolve() or Path(system).resolve() in folder.parents):
            return False
    return True


def label_low(folder: str | Path, *, data_folder: str | Path) -> bool:
    """Let Low programs write in this Workspace's folder and below it. One `icacls` line; False when refused."""
    folder = Path(folder)
    if not _may_label(folder, Path(data_folder)) or os.name != "nt" or not folder.is_dir():
        return False
    return _icacls(str(folder), "/setintegritylevel", "(OI)(CI)low")


def label_low_held(folder: str | Path, *, data_folder: str | Path, identity: tuple[int, int]) -> bool:
    """A folder Joyfillia made, an Agent's own or a Task's (agent_folders.py): the Low label, inherited by what is made
    in it later, put on the very folder judged (review 295, finding 2), never through a link or junction put at its
    place: `system.label_low_on` opens it without following one, holds it, and labels it only while it is a folder of
    `identity` (`system.file_id`). Never where a Workspace's label may not go (`_away_from_own`). False when refused,
    and on any other system."""
    from . import system

    folder = Path(folder)
    if not _away_from_own(folder, Path(data_folder)):
        return False
    return system.label_low_on(folder, identity)


def label_medium(folder: str | Path) -> bool:
    """Undo `label_low`: the folder is back at the normal level."""
    if os.name != "nt" or not Path(folder).is_dir():
        return False
    return _icacls(str(folder), "/setintegritylevel", "(OI)(CI)medium")


# ── who is calling (review 032) ───────────────────────────────────────────────

MEDIUM = 0x2000
"""Windows' Medium integrity level: the Owner's own programs, the app among them. An Agent's command is Low."""


# ── reads of the data folder (after the real-app round of 24 November, and review 118) ───────────
#
# Windows lets a Low program read whatever its user may read: the label every file has by default stops
# writes only. A Medium label with "no read up" as well stops reads, and what is made below it later
# inherits it. `icacls` cannot set "no read up", so it is set with SetNamedSecurityInfoW (on a folder and
# everything already in it) or SetFileSecurityW (on the folder alone).
# Whether it holds is checked as Windows decides it: the gateway's own thread takes on the Low token the
# launcher gives a command and opens the data folder and every entry at its top, since a file or folder
# moved in from elsewhere keeps the label it had. Only "access is denied" counts as refused.
#
# The engine's tools store, `<data folder>/tools`, holds the programs Agents run (Python, Node, npm, pnpm,
# uv) and no secret, so it is left readable from Low (ruling of 24 November). Its names that can hold an
# index password are shut by name. The exception is that one exact folder: a link or junction there is
# shut like everything else.

_SECRET_FILES = (".env", "config.yaml", "auth.json", "joybot/brain.db")
TOOLS_STORE = "tools"
_TOOLS_SECRETS = ("pip.ini", "etc/pip.ini", "npmrc", ".npmrc", "etc/npmrc", "node_modules/npm/npmrc")
"""Inside the tools store or one of its folders: pip's site config and npm's built-in and global ones."""


def _label(path: str | Path, *, shut: bool, walk: bool) -> bool:
    """Give `path` a Medium label that what is made below it inherits: no write up, and no read up as well
    when `shut`. With `walk` it goes on everything already below `path` too; without, on `path` alone.
    False when refused."""
    if os.name != "nt":
        return True
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi32.ConvertStringSidToSidW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    advapi32.InitializeAcl.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD]
    advapi32.AddMandatoryAce.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD, w.DWORD, ctypes.c_void_p]
    advapi32.SetNamedSecurityInfoW.argtypes = [w.LPWSTR, ctypes.c_int, w.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                                               ctypes.c_void_p, ctypes.c_void_p]
    advapi32.InitializeSecurityDescriptor.argtypes = [ctypes.c_void_p, w.DWORD]
    advapi32.SetSecurityDescriptorSacl.argtypes = [ctypes.c_void_p, w.BOOL, ctypes.c_void_p, w.BOOL]
    advapi32.SetFileSecurityW.argtypes = [w.LPCWSTR, w.DWORD, ctypes.c_void_p]
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    sid = ctypes.c_void_p()
    if not advapi32.ConvertStringSidToSidW("S-1-16-8192", ctypes.byref(sid)):  # Medium
        return False
    try:
        acl = ctypes.create_string_buffer(256)
        policy = 0x1 | 0x2 if shut else 0x1  # NO_WRITE_UP, and NO_READ_UP
        if not (advapi32.InitializeAcl(acl, 256, 2) and advapi32.AddMandatoryAce(acl, 2, 0x1 | 0x2, policy, sid)):  # OI|CI
            return False
        if walk:
            return advapi32.SetNamedSecurityInfoW(str(path), 1, 0x10, None, None, None, acl) == 0  # file; label
        described = ctypes.create_string_buffer(64)
        return bool(advapi32.InitializeSecurityDescriptor(described, 1)
                    and advapi32.SetSecurityDescriptorSacl(described, True, acl, False)
                    and advapi32.SetFileSecurityW(str(path), 0x10, described))
    finally:
        kernel32.LocalFree(sid)


def _tools_store(folder: str | Path) -> Path | None:
    """The engine's tools store when it is `<folder>/tools` itself: a real folder, not a link or junction."""
    import stat

    path = Path(folder).resolve() / TOOLS_STORE
    try:
        found = os.lstat(path)
    except OSError:
        return None
    if not stat.S_ISDIR(found.st_mode) or getattr(found, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return None
    return path if path.resolve() == path else None


_HOME_SECRETS = (".env", "auth.json", "auth.lock", "config.yaml", "kanban.db")
_SIGN_IN_FOLDER = "mcp-tokens"
_SIGN_IN_WORDS = ("token", "oauth", "credential")


def _home_secrets(home: Path) -> list[Path]:
    """The files of one home that hold keys and sign-ins, by name (send back 1 of review 194). A Low program
    reaches a file by its path even when it cannot list the folders above it, so each file's own label counts:
    one moved in from elsewhere keeps the label it had."""
    found = [home / name for name in _HOME_SECRETS if (home / name).is_file()]
    try:
        with os.scandir(home) as entries:
            found += [Path(entry.path) for entry in entries if entry.is_file(follow_symlinks=False)
                      and any(word in entry.name.casefold() for word in _SIGN_IN_WORDS)]
    except OSError:
        pass
    try:
        with os.scandir(home / _SIGN_IN_FOLDER) as entries:
            found += [Path(entry.path) for entry in entries]
    except OSError:
        pass
    return found


def _to_check(folder: str | Path) -> list[Path]:
    """What a Low program must not read: the folder, every entry at its top but the tools store, the files
    that hold secrets in it and in every Agent's home, and the tools store's names that can."""
    base = Path(folder)
    tools = _tools_store(base)
    with os.scandir(base) as entries:
        top = [Path(entry.path) for entry in entries if tools is None or entry.name.casefold() != TOOLS_STORE]
    found = [base, *top, *(base / name for name in _SECRET_FILES if (base / name).is_file()), *_home_secrets(base)]
    try:
        with os.scandir(base / "profiles") as entries:
            homes = [Path(entry.path) for entry in entries if entry.is_dir(follow_symlinks=False)]
    except OSError:
        homes = []
    for home in homes:
        found += [home, *_home_secrets(home)]
    if tools is not None:
        with os.scandir(tools) as entries:
            places = [tools, *(Path(entry.path) for entry in entries if entry.is_dir(follow_symlinks=False))]
        found += [place / name for place in places for name in _TOOLS_SECRETS if (place / name).is_file()]
    return list(dict.fromkeys(found))


def _open_at_low(paths: list[Path]) -> list[Path]:
    """Those of `paths` a program started at Low, as the launcher starts one, is not refused: it opened them,
    or failed for another reason than "access is denied"."""
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32.DuplicateTokenEx.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                          ctypes.POINTER(w.HANDLE)]
    advapi32.SetThreadToken.argtypes = [ctypes.c_void_p, w.HANDLE]
    kernel32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel32.CreateFileW.restype = w.HANDLE
    kernel32.CloseHandle.argtypes = [w.HANDLE]
    kinds = [(path, path.is_dir()) for path in paths]
    token, own = _low_token()
    acting = w.HANDLE()
    found = []
    try:
        if not advapi32.DuplicateTokenEx(token, 0x02000000, None, 2, 2, ctypes.byref(acting)):  # impersonation
            raise ctypes.WinError(ctypes.get_last_error())
        if not advapi32.SetThreadToken(None, acting):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            for path, folder in kinds:
                # FILE_LIST_DIRECTORY with FILE_FLAG_BACKUP_SEMANTICS for a folder, GENERIC_READ for a file.
                access, flags = (0x1, 0x02000000) if folder else (0x80000000, 0)
                handle = kernel32.CreateFileW(str(path), access, 0x7, None, 3, flags, None)  # share all; existing
                if handle not in (None, w.HANDLE(-1).value):
                    kernel32.CloseHandle(handle)
                    found.append(path)
                elif ctypes.get_last_error() != 5:  # anything but "access is denied" is not a refusal
                    found.append(path)
        finally:
            advapi32.SetThreadToken(None, None)
    finally:
        for handle in (acting.value, token, own):
            if handle:
                kernel32.CloseHandle(handle)
    return found


def reads_shut(folder: str | Path) -> bool:
    """Whether a program started at Low is refused reading `folder`, every entry at its top and the files
    in it that hold secrets (the tools store excepted, but for its names that can hold one)."""
    if os.name != "nt":
        return True
    return not _open_at_low(_to_check(folder))


def shut_reads(folder: str | Path) -> bool:
    """Shut to reads from Low what of `folder` is still open: the folder's own label (inherited by what is
    made in it later), then each entry Low can open, with everything below it. Only those are walked, and
    never the tools store, which is opened again if the first label walked into it. False when refused."""
    if os.name != "nt":
        return True
    base = Path(folder)
    done = True
    tools = _tools_store(base)
    if tools is not None and not _open_at_low([tools]):
        done = _label(tools, shut=False, walk=True) and done
    if _open_at_low([base]):
        done = _label(base, shut=True, walk=False) and done
    for path in _open_at_low(_to_check(base)):
        if path != base:
            done = (_label(path, shut=True, walk=True) or not os.path.lexists(path)) and done  # gone is not open
    return done


SHUT_WAIT = 20.0
"""Seconds a command waits for the label. The first label of a real data folder walks every file in it but
the tools store: with the store, it took 27 minutes on the real one (24 November). So it goes on in the
background and the command is refused meanwhile."""
_shutting: dict[str, dict] = {}
_shutting_lock = threading.Lock()


def shut_reads_soon(folder: str | Path) -> bool | None:
    """Label `folder` as `shut_reads` does, in the background, waiting up to SHUT_WAIT seconds. True when it is
    done, False when it was refused, None while it goes on. One labelling per folder at a time."""
    key = str(Path(folder))
    with _shutting_lock:
        job = _shutting.get(key)
        if job is None or not job["thread"].is_alive():
            job = {"done": None}

            def work(job: dict = job) -> None:
                try:
                    job["done"] = bool(shut_reads(folder))
                except Exception:
                    job["done"] = False

            job["thread"] = threading.Thread(target=work, name="joyfillia-shut-reads", daemon=True)
            _shutting[key] = job
            job["thread"].start()
    job["thread"].join(SHUT_WAIT)
    return job["done"]


def _owner_sid(path: Path) -> str | None:
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32.GetNamedSecurityInfoW.argtypes = [w.LPCWSTR, ctypes.c_int, w.DWORD, ctypes.POINTER(ctypes.c_void_p),
                                               ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                               ctypes.POINTER(ctypes.c_void_p)]
    advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.LPWSTR)]
    owner, described, text = ctypes.c_void_p(), ctypes.c_void_p(), w.LPWSTR()
    if advapi32.GetNamedSecurityInfoW(str(path), 1, 0x1, ctypes.byref(owner), None, None, None, ctypes.byref(described)):
        return None
    try:
        if not advapi32.ConvertSidToStringSidW(owner, ctypes.byref(text)):
            return None
        found = text.value
        kernel32.LocalFree(text)
        return found
    finally:
        kernel32.LocalFree(described)


def _user_sid() -> str | None:
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = w.HANDLE
    advapi32.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi32.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
    advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.LPWSTR)]
    own, buffer, size, text = w.HANDLE(), ctypes.create_string_buffer(256), w.DWORD(), w.LPWSTR()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x8, ctypes.byref(own)):  # TOKEN_QUERY
        return None
    try:
        if not advapi32.GetTokenInformation(own, 1, buffer, 256, ctypes.byref(size)):  # TokenUser
            return None
        if not advapi32.ConvertSidToStringSidW(ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.byref(text)):
            return None
        found = text.value
        kernel32.LocalFree(text)
        return found
    finally:
        kernel32.CloseHandle(own)


def _repository_of(folder: Path) -> Path | None:
    for here in (folder, *folder.parents):
        if (here / ".git").exists():
            return here
    return None


def _trust_own_repository() -> None:
    """Let git at Low work in the repository the command starts in when the Owner made it from an elevated
    window. Git refuses a repository whose owner is not the user running it ("dubious ownership"); a folder
    an elevated program makes is owned by Administrators, which a Low program holds only as deny-only. Then,
    and when the user himself owns it, git is told to trust that one repository (`safe.directory`, its exact
    path, never `*`), for this command only. A repository of any other account stays refused. Git at Low
    starts programs at Low only, so the trust opens nothing above Low."""
    top = _repository_of(Path.cwd())
    if top is None:
        return
    mine = {_user_sid(), "S-1-5-32-544"} - {None}
    if _owner_sid(top) not in mine or _owner_sid(top / ".git") not in mine:
        return
    try:
        count = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
    except ValueError:
        return
    os.environ[f"GIT_CONFIG_KEY_{count}"] = "safe.directory"
    os.environ[f"GIT_CONFIG_VALUE_{count}"] = posix(top)
    os.environ["GIT_CONFIG_COUNT"] = str(count + 1)


def caller_level(client: tuple[str, int], server: tuple[str, int]) -> int | None:
    """Windows' integrity level of the program on this computer at the other end of a TCP connection: found
    from the connection's addresses (the IPv4 table of connections and their processes) and that program's
    token. None where it cannot be found: another address family, a program gone, a token it may not read."""
    import ctypes
    import socket
    from ctypes import wintypes as w

    try:
        client_addr, server_addr = (int.from_bytes(socket.inet_aton(host), "little") for host, _ in (client, server))
    except (OSError, TypeError, ValueError):
        return None

    class Row(ctypes.Structure):
        _fields_ = [("state", w.DWORD), ("local_addr", w.DWORD), ("local_port", w.DWORD),
                    ("remote_addr", w.DWORD), ("remote_port", w.DWORD), ("pid", w.DWORD)]

    iphlpapi = ctypes.WinDLL("iphlpapi")
    size = w.DWORD(0)
    iphlpapi.GetExtendedTcpTable(None, ctypes.byref(size), False, 2, 5, 0)  # AF_INET, TCP_TABLE_OWNER_PID_ALL
    table = ctypes.create_string_buffer(size.value + 4096)  # room for connections opened meanwhile
    size = w.DWORD(len(table))
    if iphlpapi.GetExtendedTcpTable(table, ctypes.byref(size), False, 2, 5, 0):
        return None
    rows = ctypes.cast(ctypes.addressof(table) + ctypes.sizeof(w.DWORD), ctypes.POINTER(Row))
    for i in range(w.DWORD.from_buffer(table).value):
        row = rows[i]
        ports = (socket.ntohs(row.local_port & 0xFFFF), socket.ntohs(row.remote_port & 0xFFFF))
        if (row.local_addr, ports[0], row.remote_addr, ports[1]) == (
                client_addr, client[1], server_addr, server[1]):
            return _process_level(row.pid)
    return None


def _process_level(pid: int) -> int | None:
    import ctypes
    from ctypes import wintypes as w

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32.OpenProcess.restype = w.HANDLE
    kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel32.CloseHandle.argtypes = [w.HANDLE]
    advapi32.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi32.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
    advapi32.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte)
    advapi32.GetSidSubAuthorityCount.argtypes = [ctypes.c_void_p]
    advapi32.GetSidSubAuthority.restype = ctypes.POINTER(w.DWORD)
    advapi32.GetSidSubAuthority.argtypes = [ctypes.c_void_p, w.DWORD]
    process = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return None
    token = w.HANDLE()
    try:
        if not advapi32.OpenProcessToken(process, 0x0008, ctypes.byref(token)):  # TOKEN_QUERY
            return None
        needed = w.DWORD(0)
        advapi32.GetTokenInformation(token, 25, None, 0, ctypes.byref(needed))  # TokenIntegrityLevel
        info = ctypes.create_string_buffer(max(needed.value, 1))
        if not needed.value or not advapi32.GetTokenInformation(token, 25, info, needed, ctypes.byref(needed)):
            return None
        sid = ctypes.c_void_p.from_buffer(info).value
        return advapi32.GetSidSubAuthority(sid, advapi32.GetSidSubAuthorityCount(sid).contents.value - 1).contents.value
    finally:
        if token:
            kernel32.CloseHandle(token)
        kernel32.CloseHandle(process)


# ── the launcher (run as a script) ────────────────────────────────────────────


# Keys Joyfillia's Vault keeps (vault_keys.KEY_NAMES, pinned by a test: the launcher imports nothing of the
# add-on). The engine leaves the email key in a command's environment; Joyfillia's email reads it in the
# gateway (attach.py's mail connection), so no command needs any of these.
KEPT_OUT_OF_COMMANDS = ("OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY",
                        "GOOGLE_API_KEY", "AGENTMAIL_API_KEY")


def _command_from_code() -> None:
    """The Agent's command, decoded for the shell at Low (see `rewrite`)."""
    for name in KEPT_OUT_OF_COMMANDS:
        os.environ.pop(name, None)
    coded = os.environ.pop("JOYFILLIA_COMMAND_B64", None)
    if coded is not None:
        os.environ["JOYFILLIA_COMMAND"] = base64.urlsafe_b64decode(coded.encode("ascii")).decode("utf-8")


def _own_folders() -> None:
    """Point temp files and the package caches at the Agent's own Low folders."""
    home = os.environ.get("JOYFILLIA_LOW_HOME")
    if not home:
        return
    base = Path(home)
    places = {
        "TEMP": base / "tmp", "TMP": base / "tmp", "TMPDIR": base / "tmp",
        "XDG_CACHE_HOME": base / "cache", "PIP_CACHE_DIR": base / "cache" / "pip", "UV_CACHE_DIR": base / "cache" / "uv",
        "npm_config_cache": base / "cache" / "npm", "npm_config_store_dir": base / "cache" / "pnpm-store",
    }
    for name, place in places.items():
        place.mkdir(parents=True, exist_ok=True)
        os.environ[name] = str(place)


def _low_token() -> tuple[int, int]:
    """The token a command runs with at Low: no admin rights, no privileges but SeChangeNotify. Returns the
    token's handle and this process's own token's handle; the caller closes both."""
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class SidAndAttributes(ctypes.Structure):
        _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", w.DWORD)]

    kernel32.GetCurrentProcess.restype = w.HANDLE
    advapi32.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi32.CreateRestrictedToken.argtypes = [w.HANDLE, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.c_void_p,
                                               w.DWORD, ctypes.c_void_p, ctypes.POINTER(w.HANDLE)]
    advapi32.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
    advapi32.SetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    advapi32.ConvertStringSidToSidW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    advapi32.GetLengthSid.argtypes = [ctypes.c_void_p]
    advapi32.InitializeAcl.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD]
    advapi32.AddAccessAllowedAce.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]

    def check(ok) -> None:
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())

    def sid(text: str) -> ctypes.c_void_p:
        found = ctypes.c_void_p()
        check(advapi32.ConvertStringSidToSidW(text, ctypes.byref(found)))
        return found

    own = w.HANDLE()
    check(advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x1 | 0x2 | 0x8 | 0x80, ctypes.byref(own)))
    # Every privilege but SeChangeNotify dropped, Administrators kept only as deny-only.
    deny = SidAndAttributes(sid("S-1-5-32-544"), 0)
    token = w.HANDLE()
    check(advapi32.CreateRestrictedToken(own, 0x1 | 0x4, 1, ctypes.byref(deny), 0, None, 0, None, ctypes.byref(token)))
    # An elevated token makes Administrators the owner of new objects and gives only Administrators and SYSTEM
    # access to them; with Administrators deny-only the child could not use its own pipes. The user owns them.
    buffer, size = ctypes.create_string_buffer(256), w.DWORD()
    check(advapi32.GetTokenInformation(token, 1, buffer, 256, ctypes.byref(size)))  # TokenUser
    user = ctypes.c_void_p(ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0])
    check(advapi32.SetTokenInformation(token, 4, ctypes.byref(user), ctypes.sizeof(ctypes.c_void_p)))  # TokenOwner
    acl = ctypes.create_string_buffer(512)
    check(advapi32.InitializeAcl(acl, 512, 2))
    check(advapi32.AddAccessAllowedAce(acl, 2, 0x10000000, user))  # GENERIC_ALL
    check(advapi32.AddAccessAllowedAce(acl, 2, 0x10000000, sid("S-1-5-18")))
    dacl = ctypes.c_void_p(ctypes.addressof(acl))
    check(advapi32.SetTokenInformation(token, 6, ctypes.byref(dacl), ctypes.sizeof(ctypes.c_void_p)))  # DefaultDacl
    low = SidAndAttributes(sid("S-1-16-4096"), 0x20)  # Low, SE_GROUP_INTEGRITY
    check(advapi32.SetTokenInformation(token, 25, ctypes.byref(low), ctypes.sizeof(low) + advapi32.GetLengthSid(low.Sid)))
    return token.value, own.value


def _start_low(argv: list[str]) -> int:
    """Start argv at Low, without admin rights or privileges, with this program's standard handles; wait."""
    return start_low(argv)


def start_low(argv: list[str], cwd: str | None = None, handles: tuple | None = None, no_window: bool = False) -> int:
    """Start argv at Low with the token an Agent's command gets (`_low_token`), wait, and give back its exit code.

    `cwd`: the child's folder (None: this program's). `handles`: its standard input, output and error as Windows
    handles, each None for this program's own; None: all three this program's own. A handle given is made
    inheritable, so the child gets it. `no_window`: the child gets no console of its own (CREATE_NO_WINDOW).
    The app's git host (brief 277) loads this file by its path and starts git with it; the launcher's own `main`
    starts its program with the defaults. Windows only: raises OSError elsewhere, and on any failure to start."""
    if os.name != "nt":
        raise OSError("Low exists on Windows only.")
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class StartupInfo(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR),
                    ("dwX", w.DWORD), ("dwY", w.DWORD), ("dwXSize", w.DWORD), ("dwYSize", w.DWORD),
                    ("dwXCountChars", w.DWORD), ("dwYCountChars", w.DWORD), ("dwFillAttribute", w.DWORD),
                    ("dwFlags", w.DWORD), ("wShowWindow", w.WORD), ("cbReserved2", w.WORD),
                    ("lpReserved2", ctypes.c_void_p), ("hStdInput", w.HANDLE), ("hStdOutput", w.HANDLE),
                    ("hStdError", w.HANDLE)]

    class ProcessInformation(ctypes.Structure):
        _fields_ = [("hProcess", w.HANDLE), ("hThread", w.HANDLE), ("dwProcessId", w.DWORD), ("dwThreadId", w.DWORD)]

    kernel32.GetStdHandle.restype = w.HANDLE
    kernel32.GetStdHandle.argtypes = [w.DWORD]
    kernel32.SetHandleInformation.argtypes = [w.HANDLE, w.DWORD, w.DWORD]
    kernel32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel32.CloseHandle.argtypes = [w.HANDLE]
    advapi32.CreateProcessAsUserW.argtypes = [w.HANDLE, w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL,
                                              w.DWORD, ctypes.c_void_p, w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]

    def check(ok) -> None:
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())

    own_handles = [kernel32.GetStdHandle(n) for n in (0xFFFFFFF6, 0xFFFFFFF5, 0xFFFFFFF4)]
    given = list(handles) if handles is not None else [None, None, None]
    chosen = []
    for mine, handle in zip(own_handles, given):
        if handle is None:
            chosen.append(mine)
        else:
            check(kernel32.SetHandleInformation(handle, 0x1, 0x1))  # HANDLE_FLAG_INHERIT
            chosen.append(handle)

    token, own = (w.HANDLE(handle) for handle in _low_token())

    info = StartupInfo()
    info.cb = ctypes.sizeof(info)
    info.dwFlags = 0x100  # STARTF_USESTDHANDLES
    info.hStdInput, info.hStdOutput, info.hStdError = chosen
    started = ProcessInformation()
    line = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
    flags = 0x400 | (0x08000000 if no_window else 0)  # CREATE_UNICODE_ENVIRONMENT, CREATE_NO_WINDOW
    check(advapi32.CreateProcessAsUserW(token, None, line, None, None, True, flags, None, cwd,
                                        ctypes.byref(info), ctypes.byref(started)))
    # No job of its own: the engine kills the whole tree (taskkill /T), and `server &` outlives its command as
    # it does today.
    kernel32.WaitForSingleObject(started.hProcess, 0xFFFFFFFF)
    code = w.DWORD()
    kernel32.GetExitCodeProcess(started.hProcess, ctypes.byref(code))
    for handle in (started.hProcess, started.hThread, token, own):
        kernel32.CloseHandle(handle)
    return code.value


def main(argv: list[str]) -> int:
    if os.name != "nt":
        print("Joyfillia's Low launcher runs on Windows only.", file=sys.stderr)
        return 126
    try:
        _command_from_code()
        _own_folders()
        _trust_own_repository()
        program = argv or [shell_bash(), "-c", _INNER]
        return _start_low(program)
    except Exception as error:
        print(f"{NOT_RUN} ({type(error).__name__}: {error})", file=sys.stderr)
        return 126


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
