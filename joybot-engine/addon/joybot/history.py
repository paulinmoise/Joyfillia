"""The history of a Workspace's folder, for the Owner's own screens: what changed since the last
save, save, undo all (which can itself be undone), and the list of saves.

The history is kept by the `git` program on the computer. It is run with a list of arguments, never
through a shell, always with a time limit, and always on the folder it is given (`-C`). File names
never reach it as arguments: a call names the whole folder (`-- .`), and `--literal-pathspecs`
makes even that a name, not a pattern; names of files it is given are read from its input
(`--pathspec-from-file=-`), as names too. The only patterns it is ever given are Joyfillia's own
(`SECRETS`). What git prints is read, never shown or logged: a refusal is in Joyfillia's own words.

The wall (ledger, 24 November 2026): before an Agent's terminal step, `keep_unsaved` keeps the folder,
unsaved work included, in a hidden save no branch shows (`UNSAVED`); `unsaved_holds` and
`bring_back_unsaved` read it.

A folder that is part of a larger history (a folder inside another folder whose history git keeps)
is refused: a save there would take files outside the Workspace's folder, and an undo would wipe
them.

The folder's own history is not trusted: anyone who can change a file in the folder, an Agent
included, can write its settings and hooks. So no hook runs (an empty folder of hooks, and
`--no-verify` on a save), every call turns off what could start a program, and a folder whose own
settings name a program or another file (UNSAFE_SETTINGS) is refused before git is used on it.

The Owner's own git settings are never written. A save is made under the name git already has; only
when it has none is that one call given Joyfillia's.
"""

from __future__ import annotations

import contextlib
import contextvars
import fnmatch
import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple

from . import history_back as _back
from . import history_holds as _held
from . import history_lock as _lock
from . import system
from .folder import is_junction, kept_out_of_history  # `is_junction`: the same on every Python (brief 173)

FIRST_LINE = "Joyfillia started keeping this folder's history"
"""The line of the first save, made when Joyfillia gives a folder its history."""
MOST_SAVES = 200
"""The longest list of saves that can be asked for."""
LONGEST_LINE = 200
"""The most letters in the line of a save."""

_PROGRAM = "git"
_QUICK = 30
"""Seconds a call that reads may take."""
_SLOW = 120
"""Seconds a call that copies files into the history may take."""
_UNDONE = "refs/joyfillia/undone/"
"""Where what Undo all took away is kept: outside every branch, so the list of saves never shows it."""
_UNDONE_LINE = f"Kept by Joyfillia before Undo all{_back.EXACT}"
_NAME, _EMAIL = "Joyfillia", "joyfillia@localhost"
_AN_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_FIELD = "\x1f"
# Settings in the computer's environment that would point git at another history than the folder's.
_ELSEWHERE = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR", "GIT_NAMESPACE", "GIT_PREFIX",
)
# Settings in the computer's environment that change how git reads the names it is given.
_PATTERNS = ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS")
# Settings in the computer's environment that hand git settings of their own (`GIT_CONFIG_KEY_<n>` and
# `GIT_CONFIG_VALUE_<n>` with them): a hook or a filter named there would run on every call (brief 279, finding 6).
# The app drops the same ones (`REPO_ENV_KEYS`, git-careful.ts).
_SETTINGS_HANDED = ("GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT", "GIT_CONFIG")
_SETTINGS_NUMBERED = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
_NO_WINDOW = {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_ASKPASS": "", "SSH_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never"}
"""For a call that reaches the online copy, nothing asks for a sign-in: not git in a terminal, not a program that
asks for a password, not the Owner's credential manager in a window. A sign-in he already gave is used as it is."""

UNSAFE_SETTINGS = (
    "filter.*", "*.textconv", "*.command", "*.cmd", "include.path", "includeif.*", "core.fsmonitor",
    "core.sshcommand", "core.askpass", "core.gitproxy", "core.worktree", "core.alternaterefscommand",
    "credential.*", "gpg.program", "gpg.*.program", "core.hookspath", "core.editor", "core.pager",
    "sequence.editor", "diff.external", "merge.*.driver", "remote.*.uploadpack", "remote.*.receivepack",
    "core.attributesfile",
    # A file git opens: a FIFO holds the call until its limit; on Windows a server's path is reached (review 286).
    "core.excludesfile", "diff.orderfile", "mailmap.file",
)
"""Settings of a folder's own history that can start a program or pull in another file. Anyone who
can change a file in the folder can write them, an Agent included, so a folder that has one is
refused. Matched without regard to capitals; `*` stands for any part of a name. The Owner's own
settings for the whole computer are trusted and not looked at."""
_UNSAFE = "This folder's history has settings that could start a program. Joyfillia will not use it until they are removed."

_NOT_OURS = "This folder already holds the start of a history Joyfillia did not make. Remove its `.git` folder, then try again."
"""For a folder with no history that holds a `.git` anyway: `init` would keep what is in it and could start a program
from it, before any check (ledger, 30 November 2026, decision 24)."""

_UNREADABLE = "This folder's history could not be read by this version of git. Nothing was changed."
"""For a `.git` that holds a real history this git cannot read (a newer storage format): `_NOT_OURS` would tell a
person to remove their saves (review 286, finding 4). The orchestrator's words until the Owner gives his."""

_LEADS_ELSEWHERE = ("This folder's `.git` leads to a history kept in another folder. "
                    "Joyfillia only keeps the history of a Workspace's own folder.")
"""For a folder whose `.git` is a file or a link to another history: its saves would land on that history's branch
(review 286, finding 2). A copy's `.git` leads to its place in the folder's own history, found by
`history_copies._admin`, and is the one kind let through."""

_TRY_AGAIN = "The folder's history could not be read or changed. Try again in a moment."
_LOCKED = "Something else is changing this folder's history right now. Try again in a moment."
_LOCK_HELD = ("Another program has not finished changing this folder's history. Close it, or restart this computer, then "
              "try again.")
"""For a lock somebody holds, or that may be held (`history_lock`): "in a moment" would not be true of it."""
_TOO_SLOW = "The folder's history took too long to answer. Nothing more was done; try again."
_TOO_SLOW_ONLINE = "The online copy took too long to answer. Nothing more was done; try again."
_no_hooks: str | None = None


def _empty_hooks_folder() -> str:
    """An empty folder of Joyfillia's own, given to git as the place of its hooks, so none runs."""
    global _no_hooks
    if _no_hooks is None or not os.path.isdir(_no_hooks) or os.listdir(_no_hooks):
        _no_hooks = tempfile.mkdtemp(prefix="joyfillia-no-hooks-")
    return _no_hooks


def _careful() -> list[str]:
    """Settings for every call that keep git from starting any program the folder's history names. A setting on
    the command line beats the folder's own files."""
    return [
        "-c", "core.quotepath=off",
        "-c", "core.fsmonitor=false",
        "-c", f"core.hooksPath={_empty_hooks_folder()}",
        "-c", "core.sshCommand=false",
        "-c", "core.editor=true",
        "-c", "core.pager=cat",
        "-c", "diff.external=",
        # No save is signed, so no signing program starts, nor the folder's own way of finding a key (brief 279,
        # finding 2). The cost: a folder that asks for signed saves gets unsigned ones.
        "-c", "commit.gpgSign=false",
        "-c", "tag.gpgSign=false",
        "-c", "gpg.ssh.defaultKeyCommand=",
        # Nor is a signature checked: the computer's `gpg` would read what the folder holds (review 286).
        "-c", "log.showSignature=false",
        # No housekeeping after a commit: it runs what the folder's `gc.*` and `maintenance.*` name (finding 5).
        "-c", "maintenance.auto=false",
        "-c", "gc.auto=0",
        # No transport that runs a command, whatever the folder's `protocol.*` allows (finding 4), and no command
        # that goes on into a submodule (finding 3; a status is kept out by `_run`, `_OPTIONS`).
        "-c", "protocol.ext.allow=never",
        "-c", "protocol.fd.allow=never",
        "-c", "submodule.recurse=false",
    ]


_OPTIONS = {"status": ("--ignore-submodules=all",)}
"""Options `_run` gives every call of these git commands, right after the command's name. A status otherwise starts
a second git inside each submodule, which reads the submodule's own settings: its filters and hooks ran (brief
279, finding 3). An option on the command line beats `submodule.<name>.ignore` in `.gitmodules` and in the
settings (review 276 of brief 268)."""


def _command(args: tuple[str, ...]) -> int:
    """Where the name of the git command is in `args`: the first word that is neither an option nor the value of a
    `-c` before it; `len(args)` when there is none."""
    at = 0
    while at < len(args) and args[at].startswith("-"):
        at += 2 if args[at] == "-c" else 1
    return at


def _with_options(args: tuple[str, ...]) -> list[str]:
    """`args` with `_OPTIONS` given to its git command."""
    at = _command(args)
    if at < len(args) and args[at] in _OPTIONS:
        return [*args[:at + 1], *_OPTIONS[args[at]], *args[at + 1:]]
    return list(args)


def _submodules_left_out(folder: str, args: tuple[str, ...], index: str | None, timeout: float | None,
                         ) -> tuple[tuple[str, ...], bytes | None]:
    """For an `add` of names (`-- <name>...`, no input of its own): the same names, each a name whatever it holds,
    and every submodule the index holds and every new folder with a history of its own left out, given on git's input;
    else `args` as they are, and no input. A new one would be saved as a pointer to a save that is nowhere else, which
    looks kept and is not, and one with no save in it stops the whole `add` (brief 384).
    `add` starts a status inside each submodule the index holds, whatever any setting or option says, and the
    submodule's own filters and hooks ran (brief 279, finding 3); only leaving it out by name keeps git out (review
    276 of brief 268, finding E). The cost: two more git calls for each add, and an add takes in no new commit of a
    submodule."""
    at = _command(args)
    if at >= len(args) or args[at] != "add" or "--" not in args:
        return args, None
    held = _text(_run(folder, "ls-files", "--stage", "-z", index=index, timeout=timeout))
    submodules = [entry.partition("\t")[2] for entry in held.split("\0") if entry.startswith("160000 ")]
    if "-u" not in args[at:]:  # `add -u` takes in nothing new
        new = _text(_run(folder, "ls-files", "-z", "--others", "--exclude-standard", index=index, timeout=timeout, slow=True))
        submodules += [name.rstrip("/") for name in new.split("\0") if name.endswith("/")]
    if not submodules:
        return args, None
    end = args.index("--")
    names = [f":(literal){name}" for name in args[end + 1:]] + [f":(exclude,literal){name}" for name in submodules]
    return (*args[:end], "--pathspec-from-file=-", "--pathspec-file-nul"), _nul(names)


_ENDING = 10
"""Seconds that ending a call that took too long may itself take, at each step."""


def _end_all(started: subprocess.Popen, ending: float) -> None:
    """End git and every program it started. On Windows `git` is often a launcher, and the git
    under it and its helper for the network outlive it, holding the output open: ending only the
    launcher would leave the call waiting for ever."""
    try:
        if os.name == "nt":
            killer = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            subprocess.run(
                [killer, "/T", "/F", "/PID", str(started.pid)],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=ending, check=False,
            )
        else:
            os.killpg(started.pid, signal.SIGKILL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        started.kill()
    except OSError:
        pass


def _start_and_wait(
    command: list[str], environment: dict[str, str], limit: float, *, ending: float | None = None, cwd: str | None = None,
    feed: bytes | None = None,
) -> subprocess.CompletedProcess:
    """Run `command` for at most `limit` seconds. When the limit passes, the whole tree of programs it
    started is ended, and the wait after that has a limit too: `ending` seconds at each step
    (`_ENDING`). Raises subprocess.TimeoutExpired.

    stdin is always empty. Inside the engine's worker, stdin is the engine's control pipe, which a
    thread of the worker is always reading; on Windows a program given that pipe hangs at its start
    (brief 016c). `feed`: bytes given on a pipe of its own instead, then closed."""
    ending = _ENDING if ending is None else ending
    started = subprocess.Popen(
        command, stdin=subprocess.DEVNULL if feed is None else subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=environment, cwd=cwd,
        **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}),
    )
    try:
        stdout, stderr = started.communicate(input=feed, timeout=limit)
    except subprocess.TimeoutExpired:
        _end_all(started, ending)
        try:
            started.communicate(timeout=ending)
        except subprocess.TimeoutExpired:
            pass  # a program that outlived the end still holds the output: it is not waited for
        raise
    return subprocess.CompletedProcess(command, started.returncode, stdout, stderr)


def _environment() -> dict[str, str]:
    """The computer's environment for one call, without what would point git at another history, change how it
    reads names, or hand it settings; and no object a call needs is fetched from a remote the folder names (a
    partial clone's `uploadpack`, or an `ext::` command its `protocol.*` allows, brief 279, finding 4).

    A git that only looks takes no lock: a status would take the one of the folder's list, to write down what it saw,
    just when a press needs it. And every object and every parent is the one the save itself names: whoever can write in
    the folder can have git read another in its place (`git replace`, `info/grafts`) (brief 391, review 389).

    git speaks English to us, whatever the computer speaks: some of its words are read (`history_holds.read_status`,
    what the hidden save could not read, `history_online`)."""
    environment = {
        key: value for key, value in os.environ.items()
        if key not in _ELSEWHERE and key not in _PATTERNS and key not in _SETTINGS_HANDED
        and not key.startswith(_SETTINGS_NUMBERED)
    }
    environment["GIT_TERMINAL_PROMPT"] = "0"  # nothing waits for a password nobody can type
    environment["GIT_NO_LAZY_FETCH"] = "1"
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    environment["GIT_NO_REPLACE_OBJECTS"] = "1"
    environment["GIT_GRAFT_FILE"] = os.devnull
    environment["LC_ALL"] = "C"
    return environment


def _run(
    folder: str, *args: str, slow: bool = False, index: str | None = None, check: bool = True,
    timeout: float | None = None, ending: float | None = None, feed: bytes | None = None,
    patterns: bool = False, dated: str | None = None, reaching: Mapping[str, str] | None = None, hidden: bool = False,
    checking: bool = False, exact: str | None = None,
):
    """git on `folder`: the one door of every git the history modules start on a folder (brief 279). Refused in
    words when the program is missing, too slow, or fails. `timeout`, in seconds, when it must answer sooner than
    usual; `ending`, when ending it may take less time than usual (`_start_and_wait`); `feed`, what it reads
    (`--pathspec-from-file=-`). `patterns`: the names given are Joyfillia's own patterns (`SECRETS`), never a
    file's name. `dated`: the time a commit is given (`@seconds +0000`). `reaching`: the call reaches the online
    copy, with this environment (`history_online._settled`: how ssh is started, and the settings that were judged, in
    place of the folder's files): `_NO_WINDOW` is added, and it may take `_SLOW` seconds. A lock in the way that nobody
    holds any more is removed, once in a call, and the git made once again (`history_lock`).
    `exact`: files are read and written with the very bytes the history holds, whatever a setting or the folder's
    `.gitattributes` say of line ends; given as any id of this history, which says the kind of its ids.
    Every call has the settings of `_careful` and the options of `_OPTIONS`.

    A folder no check of this call judged (`one_call`) is judged first, by `UNSAFE_SETTINGS`, or by the hidden
    save's rule when the caller says so (`hidden`): a caller that forgets fails closed. `checking`: not judged first,
    for the check's own reads (`rev-parse` in `_kept` and `history_copies._admin`, `_settings`) and the `init`
    of a folder holding no `.git` at all (`ensure_history`) (brief 279, S5 and decision 24)."""
    if not checking:
        began = time.monotonic()
        _judge(folder, timeout, hidden=hidden, ending=ending)
        if timeout is not None:  # `timeout` is for the whole call, the check's read included
            timeout -= time.monotonic() - began
            if timeout <= 0:
                raise ValueError(_TOO_SLOW_ONLINE if reaching is not None else _TOO_SLOW)
    if feed is None:
        given = args
        args, feed = _submodules_left_out(folder, args, index, timeout)
        patterns = patterns or args is not given  # the names given carry their own `literal`
    environment = _environment()
    if reaching is not None:
        environment.update(_NO_WINDOW)
        environment.update(reaching)
    if index is not None:
        environment["GIT_INDEX_FILE"] = index
    if dated is not None:
        environment["GIT_AUTHOR_DATE"] = environment["GIT_COMMITTER_DATE"] = dated
    if exact:  # not as `--attr-source`, at which a git older than 2.42 stops: it passes this by, and follows the attributes
        environment["GIT_ATTR_SOURCE"] = _EMPTY_TREES["sha256" if len(exact) == 64 else "sha1"]
    command = [_PROGRAM, *([] if patterns else ["--literal-pathspecs"]), "-C", folder, *_careful(), *(_EXACT if exact else ()),
               *_with_options(args)]
    limit = timeout or (_SLOW if slow or reaching is not None else _QUICK)
    more = {**({} if ending is None else {"ending": ending}), **({} if feed is None else {"feed": feed})}
    left = None
    try:
        done = _start_and_wait(command, environment, limit, **more)
        if done.returncode != 0 and b"index.lock" in done.stderr and index is None and timeout is None:
            left = _free_once(folder)  # git refused before it changed anything
            if left in (_lock.FREED, _lock.GONE):
                done = _start_and_wait(command, environment, limit, **more)
    except FileNotFoundError:
        raise ValueError(
            "The program that keeps a folder's history (git) is not on this computer. Install it, then try again."
        ) from None
    except subprocess.TimeoutExpired:
        raise ValueError(_TOO_SLOW_ONLINE if reaching is not None else _TOO_SLOW) from None
    if check and done.returncode != 0:
        if b"index.lock" in done.stderr:
            raise ValueError(_lock_said(left))
        raise ValueError(_TRY_AGAIN)
    return done


_EXACT = ("-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-c", "core.attributesFile=")
_EMPTY_TREES = {"sha1": "4b825dc642cb6eb9a060e54bf8d69288fbee4904",
                "sha256": "6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321"}
"""The tree with nothing in it, which git knows without a file, by the kind of ids a history has."""


def _lock_said(left: str | None) -> str:
    return _LOCK_HELD if left == _lock.HELD else _LOCKED


def _refuse_a_lock(folder: str) -> None:
    """Refused in words when the folder's list is locked now, for a change that writes files before it needs the list. A
    lock nobody holds is removed, as for any change (`_free_once`)."""
    if os.path.lexists(_index_lock(folder)):
        left = _free_once(folder)
        if left not in (_lock.FREED, _lock.GONE):
            raise ValueError(_lock_said(left))


def _free_once(folder: str) -> str | None:
    """`history_lock.free` for the lock in this folder's way, unless this call removed one already: a second one means
    that a program is at work, and the person is told (None)."""
    unlocked = _UNLOCKED.get()
    if unlocked:
        return None
    left = _lock.free(_index_lock(folder))
    if left == _lock.FREED and unlocked is not None:
        unlocked.append(folder)
    return left


def _index_lock(folder: str) -> Path:
    """Where git keeps the lock a change of this folder takes: a copy has one of its own."""
    return Path(_text(_run(folder, "rev-parse", "--path-format=absolute", "--git-path", "index.lock", checking=True)).strip())


def _text(done) -> str:
    return done.stdout.decode("utf-8", errors="replace")


def _folder(folder: object) -> str:
    """The whole path of the folder. Refused in words when it is not a folder."""
    if not isinstance(folder, str) or not folder.strip() or not Path(folder).is_dir():
        raise ValueError("This Workspace has no folder to look in.")
    return str(Path(folder).resolve())


def _kept(folder: str, timeout: float | None = None, *, hidden: bool = False, admin: Path | None = None) -> bool:
    """Whether the folder's history is kept, by the folder itself. Refused when it is part of a larger one, and when
    it is kept anywhere but the folder's own `.git`; for a copy, `admin`, its place that `history_copies._admin`
    found."""
    done = _run(folder, "rev-parse", "--show-toplevel", "--git-path", "info/attributes", "--absolute-git-dir",
                check=False, timeout=timeout, checking=True)
    if done.returncode != 0:
        if b"safe.directory" in done.stderr:
            raise ValueError("This folder belongs to another person on this computer, so its history cannot be kept from here.")
        return False
    top, attributes, git_dir = ([line.strip() for line in _text(done).splitlines()] + ["", "", ""])[:3]
    if not top or not os.path.samefile(top, folder):
        raise ValueError(
            "This folder is part of a larger history, kept for a folder around it. "
            "Joyfillia only keeps the history of a Workspace's own folder."
        )
    if not _kept_in(git_dir, admin or os.path.join(folder, ".git"), real=admin is None):
        raise ValueError(_LEADS_ELSEWHERE)
    _refuse_unsafe_settings(folder, timeout, hidden=hidden)
    if hidden and (not attributes or _sets_attributes(os.path.join(folder, attributes))):
        raise ValueError(_UNSAFE)
    return True


def _kept_in(git_dir: str, place: str | Path, *, real: bool) -> bool:
    """Whether git keeps the history in `place`, compared as the same folder on the disk, not as text. `real`: the
    place must be a folder itself, not a link or a junction to one (a link is the same folder as its target)."""
    try:
        if real and (not stat.S_ISDIR(os.lstat(place).st_mode) or is_junction(place)):
            return False
        return bool(git_dir) and os.path.samefile(git_dir, place)
    except OSError:
        return False


_RULES_MOST = 1 << 20


def _sets_attributes(path: str) -> bool:
    """Whether the file of attributes git reads from a history's own folder (`info/attributes`) sets any. It outranks
    every other source and no setting turns it off, so it could change the bytes a hidden save holds or name a filter
    of the computer's settings (review 144). True when it cannot be read, or is too long to read whole: git still reads it."""
    try:
        with open(path, "rb") as opened:
            text = opened.read(_RULES_MOST + 1)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return len(text) > _RULES_MOST or any(line.strip() and not line.strip().startswith(b"#") for line in text.splitlines())


_SCOPES = ("system", "global", "local", "worktree", "command")
"""Every place git says a setting comes from (`config --show-scope`)."""
_OWN_SCOPES = ("local", "worktree")
"""The places that are the folder's own history, which anyone who can change a file in the folder can write."""


class Setting(NamedTuple):
    scope: str
    key: str
    """As git gives it: small letters, but for what stands between its first and its last dot."""
    value: str | None
    """None for a name that stands alone, which git reads as yes."""


def _settings(folder: str, timeout: float | None = None, ending: float | None = None) -> list[Setting]:
    """Every setting of the folder, as git itself reads them, in one call: every file git reads, each entry named with
    the place it comes from, the one that counts last. Those of `_OWN_SCOPES` are the folder's own. So `config.worktree`
    is judged however `extensions.worktreeConfig` turns it on, and what an include brings is judged as the file
    that includes it (brief 279, finding 1). Read as text: nothing they name is run.

    Fails closed: when git cannot give every entry its place (a git older than 2.26, an error, an answer that does
    not come out even, a place it does not name), the folder is refused (`_UNSAFE`) and no other git runs."""
    done = _run(folder, "config", "--list", "--show-scope", "--includes", "--null", check=False, timeout=timeout,
                ending=ending, checking=True)
    parts = _text(done).split("\0")
    if done.returncode != 0 or parts[-1] != "" or len(parts) % 2 != 1:
        raise ValueError(_UNSAFE)
    found = []
    for scope, entry in zip(parts[0:-1:2], parts[1:-1:2], strict=True):
        if scope not in _SCOPES:
            raise ValueError(_UNSAFE)
        key, given, value = entry.partition("\n")
        found.append(Setting(scope, key, value if given else None))
    return found


HIDDEN_SAVE_UNSAFE = (
    "filter.*",                    # a clean filter runs on every file `update-index` takes in
    "core.worktree",               # the files would be read from, and brought back to, another folder
    "include.path", "includeif.*",  # another settings file, read by git and not by Joyfillia: anything at all
    "core.attributesfile",         # attributes from elsewhere can name a filter of the computer's settings
    "core.gitproxy",               # a program; not run by these calls, but nothing gains from allowing it
    "core.alternaterefscommand", "*.command", "*.cmd",  # programs of names not all known here: refused
    "core.excludesfile", "diff.orderfile", "mailmap.file",  # a file these calls open: a FIFO holds them (review 286)
)
"""The settings of a folder's own history that set the hidden save aside (the versions keep the folder then).
Every other setting of `UNSAFE_SETTINGS` is switched off for its own calls on their command line
(`_careful`, `_HIDDEN_SAVE_SETTINGS`), so a folder with Husky's hooks or a credential helper keeps the wall:
hooks (`core.hooksPath`), `core.fsmonitor`, `core.sshCommand`, `core.askpass`, `credential.*`, the pager and
editors, `diff.external`, and signing (`gpg.*`: no hidden save is signed). A text converter, a merge driver
and `remote.*.uploadpack` are not used by the calls a hidden save makes (`update-index`, `ls-files`,
`write-tree`, `commit-tree`, `update-ref`, `read-tree`, `log --no-textconv --no-ext-diff`, `cat-file`,
`restore`), and no call fetches a missing object (`GIT_NO_LAZY_FETCH`, `_environment`; it did before brief 279).
The rule for Save is not loosened (`UNSAFE_SETTINGS`)."""


def _refuse_unsafe_settings(folder: str, timeout: float | None = None, *, hidden: bool = False,
                            ending: float | None = None) -> list[Setting]:
    """Refused in words when the folder's own history has a setting that can start a program; for the
    hidden save and its readers (`hidden`), only one that could still do so (`HIDDEN_SAVE_UNSAFE`). Read from the files
    each time, whatever this call judged before; else every setting just judged, for who goes by these and no later ones
    (`history_online`)."""
    settings = _settings(folder, timeout, ending)
    for scope, key, _ in settings:
        if scope in _OWN_SCOPES and any(
                fnmatch.fnmatchcase(key.lower(), unsafe) for unsafe in (HIDDEN_SAVE_UNSAFE if hidden else UNSAFE_SETTINGS)):
            raise ValueError(_UNSAFE)
    _as_judged(folder)
    return settings


_JUDGED: contextvars.ContextVar[set[str] | None] = contextvars.ContextVar("joyfillia_history_judged", default=None)
"""The folders whose settings a check of the call now running judged (`one_call`); None outside any call."""
_UNLOCKED: contextvars.ContextVar[list[str] | None] = contextvars.ContextVar("joyfillia_history_unlocked", default=None)
"""The folder a lock nobody held was removed from in the call now running: once in a call, and no more (brief 384)."""


@contextlib.contextmanager
def one_call() -> Iterator[None]:
    """One public call of the history, or one look of the wall: a folder's settings judged once in it are not read
    again by `_run` before each git of the same call. The answer goes when the outermost call ends, so a setting an
    Agent writes after it is judged by the next call (brief 279, S5). A thread the call starts runs in its context
    (`contextvars.copy_context`): the hidden save that goes on in the background keeps its own call's answer."""
    if _JUDGED.get() is not None:
        yield
        return
    entered, unlocked = _JUDGED.set(set()), _UNLOCKED.set([])
    try:
        yield
    finally:
        _JUDGED.reset(entered)
        _UNLOCKED.reset(unlocked)


def _judged_as(folder: str) -> str:
    return os.path.normcase(os.path.abspath(folder))


def _as_judged(folder: str) -> None:
    judged = _JUDGED.get()
    if judged is not None:
        judged.add(_judged_as(folder))


def _judge(folder: str, timeout: float | None, *, hidden: bool, ending: float | None) -> None:
    """Judge the folder's settings, unless a check of this call already did (`one_call`), within the caller's
    `timeout` and `ending`."""
    judged = _JUDGED.get()
    if judged is None or _judged_as(folder) not in judged:
        _refuse_unsafe_settings(folder, timeout, hidden=hidden, ending=ending)


def _with_history(folder: object, admin: Path | None = None) -> str:
    """The folder, refused in words when its history is not kept. `admin`: as `_kept`."""
    whole = _folder(folder)
    if not _kept(whole, admin=admin):
        raise ValueError("This folder has no history yet.")
    return whole


def _has_a_save(folder: str) -> bool:
    return _run(folder, "rev-parse", "--verify", "-q", "HEAD^{commit}", check=False).returncode == 0


def _identity(folder: str) -> list[str]:
    """Joyfillia's name or email for one call, only where git has none. Nothing is written."""
    given: list[str] = []
    for key, value in (("user.name", _NAME), ("user.email", _EMAIL)):
        if not _text(_run(folder, "config", "--get", key, check=False)).strip():
            given += ["-c", f"{key}={value}"]
    return given


def _status(folder: str, *ignored: str) -> _held.Status:
    done = _run(folder, "status", "--porcelain=v1", "-z", "--untracked-files=all", *ignored, "--", ".")
    return _held.read_status(_text(done), done.stderr.decode("utf-8", errors="replace"))


def _changes(folder: str) -> list[dict]:
    """Each file changed, new or removed since the last save. A folder with a history of its own is no change: no save
    takes it in. Who removes anything asks `at_stake`, never whether this is empty."""
    return _status(folder).changes


# ── what no save keeps (brief 384) ───────────────────────────────────────────
# One rule, here alone: nothing is removed unless a save holds it. `look` and `at_stake` say what none holds.

_WALK_MOST = 60
"""Seconds the walk before a removal may take. Past them the folder counts as holding something."""


@one_call()
def look(folder: str, *, wholly: bool = False, each: bool = False) -> tuple[list[dict], _held.Held]:
    """What changed since the last save, and what no save will keep: new folders with a history of their own, whatever
    stands where the last save holds only a pointer to one, and changed files git was told not to look at. `wholly`, for
    a folder that may be removed: also the files its history leaves out, and a history begun in a folder that is already
    saved. `each`: every such file by its name, not a folder of them once.

    What it costs beside git's status: one read of git's list (37 ms for 50,000 files), and with `wholly` one look for
    `.git` in each folder that list names (16 ms for 5,000). It never walks the folder."""
    seen = _status(folder, *((["--ignored"] if each else ["--ignored=matching"]) if wholly else []))
    index = _held.read_index(_text(_run(folder, "ls-files", "-v", "-s", "-z")))
    there = {name: _at_a_pointer(os.path.join(folder, name)) for name in index.pointers}
    own = {*seen.own, *(name for name, what in there.items() if what == "own")}
    if wholly:
        listed = _held.folders_of([*index.paths, *(change["path"] for change in seen.changes)])
        own |= {name for name in listed if os.path.lexists(os.path.join(folder, name, ".git"))}
    return seen.changes, _held.Held(
        own=tuple(sorted(own)), instead=tuple(sorted(name for name, what in there.items() if what == "else")),
        ignored=tuple(seen.ignored), unread=tuple(seen.unread),
        marked=tuple(path for path, mode, saved in index.marked if _marked_changed(os.path.join(folder, path), mode, saved)))


def _at_a_pointer(path: str) -> str | None:
    """What stands where a save holds only a pointer to another history: "own", a folder that holds anything, or that
    nobody may look into; "else", a file, a link or a junction, whose bytes no save holds either (review 390, K1); None, an
    empty folder or nothing."""
    try:
        if not stat.S_ISDIR(os.lstat(path).st_mode) or is_junction(path):
            return "else"
        with os.scandir(path) as entries:
            return "own" if any(True for _ in entries) else None
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return "own"


def _marked_changed(path: str, mode: str, saved: str) -> bool:
    """Whether a file git was told not to look at differs from the save. One that is not there is not (a part of the
    folder a person chose not to have); one that cannot be read does."""
    try:
        return os.path.lexists(path) and not same_as_saved(path, mode, saved)
    except OSError:
        return True


@one_call()
def look_at_all(folder: str) -> list[dict]:
    """What changed in a copy, with the marks taken off the changed files git was told not to look at, so the next save
    takes them in as any change. Never for the person's own folder: a mark there is theirs, and only named."""
    changed, held = look(folder)
    if not held.marked:
        return changed
    for mark in ("--no-assume-unchanged", "--no-skip-worktree"):  # git takes one in a call
        _run(folder, "update-index", mark, "-z", "--stdin", feed=_nul(held.marked), slow=True)
    return _changes(folder)


@one_call()
def at_a_glance(folder: str) -> _held.Held:
    """Everything the folder holds that no save keeps, by the light look alone (`look`): for a screen that asks again and
    again. Before anything is removed, `at_stake` is asked. A look that fails holds something (`untold`)."""
    try:
        changed, held = look(folder, wholly=True)
        return replace(held, changes=bool(changed))
    except Exception:
        return _held.Held(untold=True)


@one_call()
def at_stake(folder: str) -> _held.Held:
    """Everything the folder holds that no save keeps, asked afresh, for the moment before it is removed: `look` wholly,
    and a walk of the whole folder for a history git itself does not list. A look that fails for any reason counts as
    holding something (`untold`): nothing is raised, and nothing is removed."""
    try:
        changed, held = look(folder, wholly=True, each=True)
        own, unread = _walked(folder, time.monotonic() + _WALK_MOST)
        left_out = tuple(name for name in held.ignored if name.endswith("/"))  # named there already, as git names them
        own = {name for name in own if f"{name}/" not in left_out}
        return replace(held, changes=bool(changed), own=tuple(sorted({*held.own, *own})),
                       unread=tuple(sorted({*held.unread, *unread})))
    except Exception:  # whatever it was: what cannot be told is never removed, and the person reads that it stays
        return _held.Held(untold=True)


def _walked(folder: str, until: float) -> tuple[set[str], set[str]]:
    """The folders below `folder` that hold a `.git` of any kind and spelling, whether or not it works, and those that
    cannot be read. No link or junction is followed, nor a folder found entered."""
    own: set[str] = set()
    unread: set[str] = set()
    waiting = [("", folder)]
    while waiting:
        name, path = waiting.pop()
        if time.monotonic() > until:
            raise ValueError(_TOO_SLOW)
        try:
            with os.scandir(path) as entries:
                inside = list(entries)
        except OSError:
            if not name:
                raise
            unread.add(name)
            continue
        if name and any(_held.is_a_history(entry.name) for entry in inside):
            own.add(name)
            continue
        waiting += [(f"{name}/{entry.name}" if name else entry.name, entry.path) for entry in inside
                    if entry.is_dir(follow_symlinks=False) and not is_junction(entry.path)
                    and (name or entry.name != ".git")]
    return own, unread


def leads_outside(folder: str, path: str) -> str | None:
    """The part of `path`, inside `folder`, that is a link or junction leading outside the folder, if
    any. Judged by where each part really leads, not by what kind of entry it is: on Windows a
    junction is a folder to most checks."""
    root = os.path.normcase(os.path.realpath(folder))
    parts = [part for part in path.split("/") if part]
    for depth in range(1, len(parts) + 1):
        here = os.path.join(folder, *parts[:depth])
        if not os.path.lexists(here):
            break
        real = os.path.normcase(os.path.realpath(here))
        if real != os.path.normcase(os.path.abspath(here)) and not real.startswith(root + os.sep):
            return "/".join(parts[:depth])
    return None


def _through_link_out(whole: str, name: str, root: str, seen: dict[str, bool]) -> str | None:
    """The folder above `name` (a name git listed, from `whole`; `x/` a folder) that is a link or junction leading
    out of `whole` (`root`: where it really is), as `x/`; None when there is none. Git on Windows walks into a
    junction as into a folder (brief 173). Each folder is looked at once per save (`seen`): one look at what kind
    of entry it is, and where it leads only for a link. What cannot be told is taken as leading out."""
    parts = name.rstrip("/").split("/")
    if not name.endswith("/"):
        parts = parts[:-1]
    for depth in range(1, len(parts) + 1):
        folder = "/".join(parts[:depth])
        if folder not in seen:
            path = os.path.join(whole, *parts[:depth])
            try:
                if os.path.islink(path) or is_junction(path):
                    real = os.path.normcase(os.path.realpath(path, strict=getattr(os.path, "ALLOW_MISSING", False)))
                    seen[folder] = not real.startswith(root + os.sep) and real != root
                else:
                    seen[folder] = False
            except Exception:
                seen[folder] = True
        if seen[folder]:
            return folder + "/"
    return None


def _refuse_links_outside(folder: str, changes: list[dict] | None = None) -> None:
    """Refused in words, naming it, when a change in the folder lies through a link or junction that
    leads outside: git would read the files out there into the history. `changes`, when they were just read."""
    for change in _changes(folder) if changes is None else changes:
        for path in (change["path"], change.get("was", "")):
            found = leads_outside(folder, path) if path else None
            if found:
                raise ValueError(f"This folder holds a link that leads outside it: {_back.named(found)}. Remove the link, then "
                                 "save again.")


_PLAIN_NAME = re.compile(r"[^\\/:*?\"<>|\[\]!#\x00-\x1f]+")


@one_call()
def keep_out(folder: object, name: object) -> bool:
    """Keep the folder `name`, at the top of `folder`, out of the folder's history: one line in the
    history's local list of ignored files (`info/exclude`), which is never shared. So Save, Undo all,
    sharing and the wall for workers all pass it by. Written once. False when the folder's history is
    not kept by the folder itself: there is nothing to keep it out of yet (`ensure_history` takes it).

    Only a plain folder name is taken: no slash, no pattern, nothing git would read as more."""
    if not isinstance(name, str) or not _PLAIN_NAME.fullmatch(name) or name.strip(". ") == "" or name != name.strip():
        raise ValueError("Only a folder at the top of the Workspace's folder can be kept out of its history.")
    whole = _folder(folder)
    own = os.path.join(whole, ".git")
    if not os.path.isdir(own) or os.path.islink(own) or is_junction(own):
        if os.path.lexists(own):
            _kept(whole)  # a `.git` file or link that leads to a history elsewhere is refused there (review 286)
        return False
    exclude = os.path.join(own, "info", "exclude")
    if os.path.islink(exclude) or is_junction(os.path.dirname(exclude)) or os.path.islink(os.path.dirname(exclude)):
        return False  # a list that leads somewhere else is not this folder's to write
    line = f"/{name}/"
    try:
        with open(exclude, encoding="utf-8") as kept:
            listed = kept.read()
    except FileNotFoundError:
        listed = ""
    if line in listed.splitlines():
        return True
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    with open(exclude, "a", encoding="utf-8", newline="\n") as kept:
        kept.write(("" if not listed or listed.endswith("\n") else "\n") + line + "\n")
    return True


def _git_entry(folder: str) -> str | None:
    """The entry of the folder that Windows or git could take for `.git`, or None: a folder, a file, a link or a
    junction, in any capitals, with a trailing dot or space, or by the short name Windows gives it (`GIT~1`)."""
    try:
        for name in (".git", "GIT~1"):  # the disk's own rule
            if os.path.lexists(os.path.join(folder, name)):
                return os.path.join(folder, name)
        with os.scandir(folder) as entries:  # a name the disk keeps as written, which it would not match above
            return next((entry.path for entry in entries if entry.name.rstrip(" .").casefold() in (".git", "git~1")),
                        None)
    except OSError as error:
        raise ValueError(_TRY_AGAIN) from error


def _holds_a_history(entry: str) -> bool:
    """Whether a `.git` git did not take for a history still holds one: a folder itself (not a file or a link, whose
    removal takes no save away) with the marks git looks for (`HEAD`, `objects`, `refs`). Read as files, never by
    git, and no pointer is followed (it could name a server). So a history in a storage format this git does not
    know is told from a `.git` that holds none (review 286, finding 4)."""
    try:
        if not stat.S_ISDIR(os.lstat(entry).st_mode) or is_junction(entry):
            return False
        return (os.path.isfile(os.path.join(entry, "HEAD")) and os.path.isdir(os.path.join(entry, "objects"))
                and os.path.isdir(os.path.join(entry, "refs")))
    except OSError:
        return False


_TOO_LARGE = "This folder is too large for Joyfillia to keep its history: the first save took too long, so none was started."
_NOT_SAVED = ("Something in this folder could not be saved, so no history was started. A file in it may be in use, or "
              "closed to you. Close what uses it, then try again.")
_LEFT = ("The start of a history that Joyfillia made in this folder could not be removed. Close what is using the folder, "
         "then try again.")
_UNFINISHED = "joyfillia-unfinished-history-"
"""How the name begins that a half-made history is given before it is removed, with the mark of the call that made it."""


def _take_back(whole: str, mark: str) -> str:
    """Remove the history this very call started in `whole`, and say what is left of it ('' when nothing). It is this
    call's while it holds the call's own `mark`, and it is only removed while its own files say that it surely has no
    save. It is moved aside first: a move that fails removes nothing."""
    made, aside = os.path.join(whole, ".git"), os.path.join(whole, f"{_UNFINISHED}{mark}")
    if system.is_link(made) or not os.path.isfile(os.path.join(made, mark)) or not _without_a_save(whole):
        return _LEFT
    try:
        os.rename(made, aside)
    except OSError:
        return _LEFT
    try:
        system.remove_tree(aside)
    except OSError:
        with contextlib.suppress(OSError):  # should it stay, no later save takes it in
            Path(aside, ".gitignore").write_text("*\n", encoding="utf-8")
        return f"What is left of it is in {os.path.basename(aside)}, in this folder. You can delete it."
    return ""


def _first_save(whole: str) -> bool:
    """The first save of a folder whose history has none, its notes left out: for every caller, decided here. False
    when it has a save already: nothing is done."""
    if _has_a_save(whole):
        return False
    for name in kept_out_of_history(whole):
        keep_out(whole, name)
    _refuse_links_outside(whole)
    _run(whole, "add", "-A", "--", ".", slow=True)
    _run(whole, *_identity(whole), "commit", "-q", "--no-verify", "--allow-empty", "-m", FIRST_LINE, slow=True)
    return True


@one_call()
def ensure_history(folder: object) -> bool:
    """Give the folder a history if it has none: start one, then a first save of what is there.
    Returns whether the first save was made now. A folder whose history is already kept is left alone. When the
    first save fails, a history started here is taken back (`_take_back`), and the refusal says why."""
    whole = _folder(folder)
    if not _kept(whole):
        entry = _git_entry(whole)
        if entry is not None:
            raise ValueError(_UNREADABLE if _holds_a_history(entry) else _NOT_OURS)
        # Unchecked, and judged by the next git: a history `init` made in a folder with no `.git` holds only git's own.
        _run(whole, "init", "-q", checking=True)
        mark = uuid.uuid4().hex
        try:
            Path(whole, ".git", mark).touch(exist_ok=False)
            made = _first_save(whole)
        except BaseException as failed:
            left = _take_back(whole, mark)
            if not isinstance(failed, (ValueError, OSError)):
                raise
            said = str(failed) if isinstance(failed, ValueError) else _TRY_AGAIN
            why = {_TOO_SLOW: _TOO_LARGE, _TRY_AGAIN: _NOT_SAVED}.get(said, said)
            raise ValueError(f"{why} {left}".strip()) from None
        with contextlib.suppress(OSError):
            os.unlink(os.path.join(whole, ".git", mark))
        return made
    return _first_save(whole)


@one_call()
def changes(folder: object) -> dict:
    """Each file changed, new or removed since the last save. A folder with no history has none,
    and is not given one; nor has one whose history holds no save yet (a first save a killed program cut off): nothing
    changed since a save, and `ensure_history` makes the first. Only when there are any, what no save takes in (`look`):
    `own_history`, folders with a history of their own; `in_its_place`, a file or a link where the saves have such a
    folder; `not_looked_at`, changed files git was told not to look at. These are drawn for a person; the names in
    `changes` are the files' own (`as_shown`)."""
    whole = _folder(folder)
    if not _kept(whole) or _without_a_save(whole):  # read from its files, for the panel asks this every 4 seconds
        return {"history": False, "changes": []}
    found, held = look(whole)
    return {"history": True, "changes": found, **_named_apart(held)}


def as_shown(answer: dict) -> dict:
    """The answer of `changes` for a screen, every name in it with the letters a person could not see written out."""
    return {**answer, "changes": [{**one, **{key: _back.named(one[key]) for key in ("path", "was") if key in one}}
                                  for one in answer["changes"]]}


def _named_apart(held: _held.Held) -> dict:
    """What no save takes in, by name, beside an answer: only the parts there are any of."""
    return {name: [_back.named(one) for one in there] for name, there in
            (("own_history", held.own), ("in_its_place", held.instead), ("not_looked_at", held.marked)) if there}


@one_call()
def save(folder: object, line: object, *, admin: Path | None = None) -> dict:
    """Keep every change in the folder as one save, with the line that says what it is about. `admin`: for a copy,
    its place in the folder's history (`history_copies._copy`). In the answer, only when there are any, what it
    left out, as `changes` names it."""
    if not isinstance(line, str) or not " ".join(line.split()):
        raise ValueError("Say in a line what this save is about.")
    line = " ".join(line.split())
    if len(line) > LONGEST_LINE:
        raise ValueError(f"The line of a save is at most {LONGEST_LINE} letters.")
    whole = _with_history(folder, admin)
    found, held = look(whole)
    _refuse_links_outside(whole, found)
    _run(whole, "add", "-A", "--", ".", slow=True)
    if _run(whole, "diff", "--no-ext-diff", "--cached", "--quiet", check=False).returncode == 0:
        raise ValueError(f"Nothing has changed since the last save. {held.not_in_saves()}".rstrip())
    _run(whole, *_identity(whole), "commit", "-q", "--no-verify", "-m", line, slow=True)
    return {**_saves(whole, 1)["saves"][0], **_named_apart(held)}


# ── undo all (brief 384) ─────────────────────────────────────────────────────

_CHANGING = "A file in this folder changed while Undo all was looking, so nothing was undone. Try again in a moment."


@one_call()
def undo_all(folder: object) -> dict:
    """Bring the folder back to the last save, new files included. Everything is kept first, as one hidden save that
    the list of saves does not show and `bring_back` brings back: its parent is the last save, and what was taken away is
    the difference between the two, each file byte for byte as it was. It is whole before the first file is touched, and
    git removes only what it holds.

    What is new is judged by the rules in force again when this is done (`_left_in`): a file only a rule that goes too
    hides is kept and taken away, and one the last save's rules hide, or a folder that leaves itself out, is neither. A
    folder with a history of its own is left alone. Nothing to take away: nothing is kept. Refused in words, with nothing
    touched, when a file that no save keeps stands where the last save has something else, or a file changes meanwhile.

    The folder's own list forgets the size and the time of each file written (`_forget_sizes`): a setting on line ends
    can give a file another size than it had, and git would call it changed for that alone (brief 393, K2)."""
    whole = _with_history(folder)
    found, held = look(whole)
    if not found:
        return {"kept": None}
    _refuse_links_outside(whole, found)
    with tempfile.TemporaryDirectory(prefix="joyfillia-undo-") as scratch:
        index = os.path.join(scratch, "index")  # the folder's own list of staged files is not touched until all is kept
        last, tree, exact, differs = _everything_now(whole, scratch, index)
        back = ("read-tree", "-m", "-u")  # git's own move from one save to another: it looks at each file's time first
        if _run(whole, *back, "-n", tree, "HEAD", index=index, slow=True, check=False).returncode != 0:
            raise ValueError(_CHANGING)
        kept = None
        if differs:
            kept = _text(_run(whole, *_identity(whole), "commit-tree", exact, "-p", "HEAD", "-m", _UNDONE_LINE)).strip()
        _run(whole, "reset", "-q", "HEAD", slow=True)  # nothing staged, no merge half done; no file is touched
        _forget_sizes(whole, last, {*differs, *(one["path"] for one in found)}.difference(held.marked))
        if kept is not None:
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
            _run(whole, "update-ref", f"{_UNDONE}{stamp}", kept)
            if _run(whole, *back, tree, "HEAD", index=index, slow=True, check=False).returncode != 0:
                raise ValueError("Undo all stopped part-way, perhaps because a file is open in another program. Nothing is lost: "
                                 "what it took away is kept. Close other programs using this folder, then press Undo all again.")
    _run(whole, "update-index", "-q", "--refresh", slow=True, check=False)
    return {"kept": kept}


def _forget_sizes(whole: str, last: Mapping[str, tuple[str, str]], names: Iterable[str]) -> None:
    """Have the folder's own list hold these files as the last save does (`last`), with no size or time, so git compares
    each by what is in it. Done before they are written: nothing after the write can then leave them listed as changed."""
    orders = [f"{last[name][0]} {last[name][1]}\t{name}" for name in sorted(names) if name in last]
    if orders:
        _run(whole, "update-index", "-z", "--index-info", feed=_nul(orders), slow=True)


def _everything_now(whole: str, scratch: str, index: str) -> tuple[dict[str, tuple[str, str]], str, str, list[str]]:
    """The files of the last save; the folder as it is, as a tree of git's (the last save with every change, and every new
    file left in by the rules then in force), as a save would hold it, and once more with each file that differs byte for
    byte as it is on the disk; and those files. The first is what git moves from, in the private list `index`, so it
    knows each file again by the folder's own settings. Refused in words when going back to the last save would delete
    something these do not hold."""
    def git(*args: str, **more):
        return _run(whole, *args, index=index, **more)

    git("read-tree", "HEAD")
    saved = _held.read_index(_text(git("ls-files", "-v", "-s", "-z")))
    git("-c", "core.safecrlf=false", "add", "-u", "--", ".", slow=True)
    rules = os.path.join(scratch, "rules")
    new = _left_in(git, whole, "HEAD", rules, stay=False)
    left = [name for name in new if name.endswith("/")] + _others(git, rules, "--ignored")
    fold = str.casefold if system.is_windows() else str
    stands = _held.in_the_way(set(saved.paths).difference(saved.pointers), left, fold)
    if stands:
        raise ValueError(f"{_back.named(stands.rstrip('/'))} stands where your last save has something else of that name, and no "
                         "save keeps what is in it. Move it out of the folder, then press Undo all again. Nothing was undone.")
    new = [name for name in new if not name.endswith("/")]
    _refuse_hidden_links_outside(whole, new)
    _keep_new(whole, index, new)
    now = _held.read_index(_text(git("ls-files", "-v", "-s", "-z"))).paths
    tree = _text(git("write-tree")).strip()
    differs = [name for name in {**saved.paths, **now} if saved.paths.get(name) != now.get(name)]
    there = {name: now[name] for name in differs if name in now}
    return saved.paths, tree, _byte_for_byte(whole, tree, there, os.path.join(scratch, "exact")), differs


def _byte_for_byte(whole: str, tree: str, files: Mapping[str, tuple[str, str]], index: str) -> str:
    """The tree `tree` with each of these files (its mode and id there) as it is on the disk, whatever git would make of
    its line ends. `index`: the private list it is made in."""
    plain = [name for name, (mode, _) in files.items() if mode in ("100644", "100755")]  # a link is held as it is
    done = _run(whole, "hash-object", "-w", "--no-filters", "--stdin-paths", check=False, slow=True,
                feed=b"".join(_held.quoted(name) + b"\n" for name in plain))
    ids = _text(done).split()
    if done.returncode != 0 or len(ids) != len(plain):
        raise ValueError(_CHANGING)
    orders = [f"{files[name][0]} {exact}\t{name}" for name, exact in zip(plain, ids, strict=True) if exact != files[name][1]]
    if not orders:
        return tree
    _run(whole, "read-tree", tree, index=index)
    _run(whole, "update-index", "-z", "--index-info", index=index, feed=_nul(orders), slow=True)
    return _text(_run(whole, "write-tree", index=index)).strip()


# ── the rules in force when the folder is as it is at a save: one reading, for Undo all and for going back ──


def _others(git, rules: str, *which: str) -> list[str]:
    """The names the private list of `git` does not hold, by the rules in the file `rules`: those left in, or with
    `--ignored` those left out. A folder with a history of its own is one name (`x/`)."""
    return _names(git("ls-files", "-z", "--others", *which, f"--exclude-from={rules}", slow=True))


def _left_in(git, whole: str, save: str, rules: str, *, stay: bool) -> list[str]:
    """The names no save holds that are not left out when the folder is as it is at `save`, whose files the private list
    of `git` holds. `rules`: the file the rules then in force are written to: the computer's, the folder's own, the
    save's, and those of each file of rules that no save holds and that is still there then. `stay`: every such file is
    (going back to an older save takes none away). Else, for Undo all, one that leaves itself out (a language's
    environment, a test's cache), and each that is left out by one of those: any other is new work, and is taken away."""
    _write_rules(git, whole, save, rules)
    found = _others(git, rules)
    beside = _texts(whole, [name for name in found if name.rpartition("/")[2] == ".gitignore"])
    count = {name: text for name, text in beside.items() if stay or _held.hides_itself(_anchored(text, ""))}
    while count:
        _write_rules(git, whole, save, rules, count)
        found = _others(git, rules)
        shown = set(found)
        more = {} if stay else {name: text for name, text in beside.items() if name not in count and name not in shown}
        if not more:
            break
        count.update(more)
    return found


def _texts(whole: str, names: Iterable[str]) -> dict[str, str]:
    """What these files of rules say. One that is a link, or cannot be read, is passed by, as git does."""
    found = {}
    for name in names:
        with contextlib.suppress(OSError), os.fdopen(system.open_read_only(os.path.join(whole, name)), "rb") as opened:
            found[name] = opened.read(1 << 20).decode("utf-8", "replace")
    return found


def _write_rules(git, whole: str, save: str, rules: str, beside: Mapping[str, str] = MappingProxyType({})) -> None:
    """Write to the file `rules` what `_left_in` says. `beside`: the files of rules no save holds, each with its text."""
    try:
        with open(os.path.join(whole, ".git", "info", "exclude"), "rb") as opened:
            own_rules = opened.read(1 << 20).decode("utf-8", "replace")
    except FileNotFoundError:
        own_rules = ""
    with open(rules, "w", encoding="utf-8", newline="\n") as written:  # later lines weigh more, as git reads them
        written.write("\n".join([_global_rules(git), own_rules, *_saved_rules(git, save, beside), ""]))


def _refuse_hidden_links_outside(whole: str, names: list[str]) -> None:
    """As `_refuse_links_outside`, for names no list of changes shows, which may be many: each folder is looked at once."""
    root, seen = os.path.normcase(os.path.realpath(whole)), {}
    for name in names:
        out = _through_link_out(whole, name, root, seen)
        if out is None and os.path.islink(os.path.join(whole, *name.split("/"))):
            out = leads_outside(whole, name)
        if out:
            raise ValueError(f"This folder holds a link that leads outside it: {_back.named(out.rstrip('/'))}. Remove the link, "
                             "then try again.")


def _keep_new(whole: str, index: str, names: list[str]) -> None:
    """Put these new files into the private list, whatever the rules of the moment hide. Past git's time limit, refused
    with the name of the folder that made it too much (on Windows each small file of its own costs about 10 ms, so many
    are written into one pack: `_PACKED`)."""
    if not names:
        return
    packed = ["-c", "core.bigFileThreshold=1", "-c", "core.autocrlf=false"] if len(names) > _PACKED and system.is_windows() else []
    try:
        _run(whole, *packed, "-c", "core.safecrlf=false", "update-index", "--add", "-z", "--stdin", index=index,
             feed=_nul(names), slow=True)
    except ValueError as refused:
        if str(refused) != _TOO_SLOW:
            raise
        sizes = {name: _size_of(os.path.join(whole, name)) for name in names}
        heaviest = _held.heaviest(sizes)
        count, most = sum(name == heaviest or name.startswith(f"{heaviest}/") for name in names), _back.named(heaviest)
        raise ValueError(
            f"Undo all keeps what it takes away, and {most} holds too much to keep in time ({count} "
            f"{'file' if count == 1 else 'files'}). Nothing was undone. Move {most} out of the folder, or delete it if it can be "
            "made again, then press Undo all again.") from None


def _size_of(path: str) -> int:
    """What a file weighs when it is kept: its bytes, and a block for the file itself."""
    try:
        return os.lstat(path).st_size + 4096
    except OSError:
        return 4096


# ── going back: to an older save, or to what one Undo all took away (brief 385) ──

_MOST_COUNTED = 5000
_counted: dict[tuple[str, str], tuple[int, int] | None] = {}
"""How many files one Undo all took away, and how many were saved again since, by its hidden save and the last save:
neither ever changes, so each is counted once (200 rows of 10 000 files take 3 seconds). None: it cannot be read.
Emptied at `_MOST_COUNTED`."""
_LIST_WAIT = 0.2
"""Seconds between two tries to renew the folder's own list, after the files are written."""
_LIST_TRIES = 10
_WHOLE_FOLDER = ("-c", "core.sparseCheckout=false", "-c", "core.safecrlf=false")
"""For the private lists of files `_go_to` makes: every file counts, whatever the folder's settings leave out of sight,
and line ends that would not come back the same stop nothing (the bytes are compared, not written)."""


def _all_undone(whole: str) -> dict[str, _back.Undone]:
    """What each Undo all took away and nobody brought back or let go yet, newest first, by the id of its hidden save.
    Anyone who can write in the folder can break one: it is passed over, and hides no other."""
    listed = [(kept, ref) for kept, ref in (line.split(" ", 1) for line in _text(
        _run(whole, "for-each-ref", "--sort=-refname", "--format=%(objectname) %(refname)", _UNDONE)).splitlines())]
    read: list[str] = []
    _each_half(list(dict.fromkeys(kept for kept, _ in listed)), lambda some: read.append(_text(_run(
        whole, "log", "--no-walk=unsorted", "--ignore-missing", f"--format={_back.UNDONE_FIELDS}", "--stdin",
        feed="".join(f"{kept}\n" for kept in some).encode()))))
    return _back.all_undone(listed, "".join(read))


def _each_half(asked: list[Any], read: Callable[[list[Any]], None]) -> list[Any]:
    """`read` all of `asked` in one git. When git cannot, because one of them is broken, each half alone, and so on: what
    cannot be read even alone is given back."""
    if not asked:
        return []
    try:
        read(asked)
        return []
    except ValueError as refused:
        if str(refused) != _TRY_AGAIN:
            raise
    if len(asked) == 1:
        return asked
    half = len(asked) // 2
    return [*_each_half(asked[:half], read), *_each_half(asked[half:], read)]


def _one_undone(whole: str, kept: object) -> _back.Undone:
    one = _all_undone(whole).get(kept) if isinstance(kept, str) and _AN_ID.fullmatch(kept) else None
    if one is None:
        raise LookupError("That is not something Undo all kept.")
    return one


def _last_save(whole: str) -> str:
    return _text(_run(whole, "rev-parse", "--verify", "-q", "HEAD^{commit}")).strip()


def _differences(whole: str, pairs: Iterable[tuple[str, str]]) -> dict[str, list[_back.Change]]:
    """The changes from one save to another, for each pair (to, from), by the id of the save they lead to."""
    feed = "".join(f"{to} {start}\n" for to, start in dict.fromkeys(pairs) if to != start).encode()
    return _back.differences(_run(whole, "diff-tree", "--stdin", "-r", "-z", "--no-renames", "--raw", feed=feed,
                                  slow=True).stdout) if feed else {}


def _own_beside_the_saves(whole: str) -> tuple[str, ...]:
    """Refused while anything a Save would keep is not saved. Else the folders with a history of their own, which no Save
    takes in and so stop nothing (`look`): nothing is written into them."""
    changed, held = look(whole)
    if changed:
        raise ValueError(_back.SAVE_FIRST)
    return held.own


def _as_asked(last: str, seen: object) -> None:
    """Refused when the last save is not the one the person's question was drawn from (`seen`)."""
    if seen != last:
        raise ValueError(_back.NEWER_SAVE)


@one_call()
def bring_back(folder: object, kept: object, seen: object = None) -> dict:
    """Bring back the files one Undo all took away, each as it was then, as changes not saved yet; every other file
    stays as a newer save has it. Refused while the folder has changes, so nothing is mixed. `seen`: the last save
    when the person was asked. Without it, refused when one of the files was saved again since: nobody was told."""
    whole = _with_history(folder)
    one = _one_undone(whole, kept)
    # git reads this file whatever `_EXACT` says, and the bytes would not be the ones kept. Asked first: by its rules the
    # folder may look changed too, and to save or undo that would not help.
    rules = os.path.join(whole, ".git", "info", "attributes")
    if one.exact and _sets_attributes(rules):
        raise ValueError(_back.OWN_RULES)
    last = _last_save(whole)
    if seen is not None:
        _as_asked(last, seen)
    found = _differences(whole, [(one.kept, one.base), (one.base, last)])
    changing, again = _back.on_top(found.get(one.kept, []), found.get(one.base, []))
    if again and seen is None:
        raise ValueError(_back.SAVED_AGAIN.format(again, "was" if again == 1 else "were"))
    standing = _own_beside_the_saves(whole)
    changing = _back.without_own(changing)[0]
    for name in _back.without_own(changing, standing)[1]:  # left out, it would be let go below and never come back
        raise ValueError(_back.IN_THE_WAY.format(_back.named(name)))
    _go_to(whole, last, changing, exact=one.exact)
    if one.exact and _sets_attributes(rules):  # they came meanwhile: what was written may not be what was kept
        return {"brought_back": one.kept}
    for ref in one.refs:  # last, when every file is in the folder; one that cannot go now stays listed, and nothing is lost
        with contextlib.suppress(ValueError):
            _run(whole, "update-ref", "-d", ref, one.kept, check=False)
    return {"brought_back": one.kept}


@one_call()
def undone(folder: object) -> dict:
    """What each Undo all took away and nobody brought back or let go, the newest `MOST_SAVES`, newest first: when, how
    many files, and how many of them were saved again since (`again`). None goes by time. `seen`, the last save this is
    true for, is given back to `bring_back`."""
    whole = _folder(folder)
    if not _kept(whole) or not _has_a_save(whole):
        return {"seen": None, "undone": []}
    last, found = _last_save(whole), list(_all_undone(whole).values())[:MOST_SAVES]
    new = [one for one in found if (one.kept, last) not in _counted]
    if len(_counted) + len(new) > _MOST_COUNTED:
        _counted.clear()
        new = found

    def count(some: list[_back.Undone]) -> None:
        differ = _differences(whole, [*((one.kept, one.base) for one in some), *((one.base, last) for one in some)])
        for one in some:
            took = _back.without_own(differ.get(one.kept, []))[0]
            _counted[one.kept, last] = len(took), _back.on_top(took, differ.get(one.base, []))[1]

    for broken in _each_half(new, count):
        _counted[broken.kept, last] = None
    counts = [(one, _counted[one.kept, last]) for one in found]
    return {"seen": last, "undone": [{"kept": one.kept, "at": one.at, "files": files[0], "again": files[1]}
                                     for one, files in counts if files]}


@one_call()
def let_go(folder: object, kept: object, yes: object) -> dict:
    """Stop keeping what one Undo all took away: it cannot be brought back after this. Only on the person's own yes
    (`yes` is true itself), and only this one."""
    whole = _with_history(folder)
    one = _one_undone(whole, kept)
    if yes is not True:
        raise ValueError("Nothing was let go: that needs your own yes.")
    for ref in one.refs:
        _run(whole, "update-ref", "-d", ref, one.kept)
    return {"let_go": one.kept}


def _own_line(whole: str, most: int | None = None) -> set[str]:
    """The saves the folder itself was at, one after another: from the last save, each one's first parent (at most
    `most`). A save made beside them, in a copy or by somebody else, and merged in later is none: the folder was never as
    it is there, so going back to it would take out what was saved meanwhile."""
    return set(_text(_run(whole, "rev-list", "--first-parent", *([] if most is None else [f"--max-count={most}"]), "HEAD",
                          slow=True)).split())


def _to_a_save(whole: str, save: object) -> tuple[str, list[_back.Change], list[str]]:
    """The last save, what going back to `save` changes in the folder, and the folders with a history of their own it
    leaves as they are. `save` must be the whole id of a save of this folder's own line (`_own_line`): not a hidden
    save's, nor one of the online copy that was never brought in. Refused while the folder has changes."""
    asked = save if isinstance(save, str) and _AN_ID.fullmatch(save) else None
    if asked is None or asked not in _own_line(whole):
        raise LookupError("That is not a save of this folder.")
    standing = _own_beside_the_saves(whole)
    last = _last_save(whole)
    return last, *_back.without_own(_differences(whole, [(asked, last)]).get(asked, []), standing)


@one_call()
def look_back(folder: object, save: object) -> dict:
    """What bringing back an older save would do, for the question asked first: how many files change, and by name the
    folders with a history of their own, which stay as they are. Only when there are any, files that are left out today
    and would not be any more, by that save's own rules (`let_in`, at most `history_back.NAMED`, and `let_in_count`): the
    next Save would take them in. Refused for every reason `back_to` would be, but a lock, which may be gone by the yes.
    Nothing is changed. `seen`, the last save this is true for, is given back to `back_to`."""
    whole = _with_history(folder)
    last, changing, own = _to_a_save(whole, save)
    if not changing:
        raise ValueError("The folder is already as it was at this save.")
    with tempfile.TemporaryDirectory(prefix="joyfillia-look-") as scratch:
        index = os.path.join(scratch, "index")
        _may_go_to(whole, last, changing, index)
        found = _let_in(whole, str(save), index, os.path.join(scratch, "rules"))
    return {"files": len(changing), "own": [_back.named(name) for name in own], "seen": last, **_back.let_in(found, holds_secrets)}


def _let_in(whole: str, save: str, index: str, rules: str) -> list[str]:
    """The files no save holds that are left out today and would not be with the folder as it is at `save` (`_left_in`).
    `index`: a private list of the last save's files. Asked only of a folder with nothing unsaved, so all it finds is left
    out today. A folder with a history of its own is none of them: no Save takes it in."""
    found = _left_in(lambda *args, **more: _run(whole, *args, index=index, **more), whole, save, rules, stay=True)
    return [name for name in found if not name.endswith("/")]


@one_call()
def back_to(folder: object, save: object, seen: object) -> dict:
    """Make the folder's files as they were at an older save, as changes not saved yet, on top of every save: none is
    removed or rewritten, and the next Save keeps what came back. Files the history leaves out are not touched. `seen`:
    the last save when the person was asked (`look_back`)."""
    whole = _with_history(folder)
    last, changing, _ = _to_a_save(whole, save)
    _as_asked(last, seen)
    _go_to(whole, last, changing, staged=True)
    return {"back_to": save}


def _go_to(whole: str, last: str, changing: list[_back.Change], *, staged: bool = False, exact: bool = False) -> None:
    """Write these changes to what the last save `last` holds into the folder, as changes not saved yet.

    Only after `_may_go_to`: every file written over or taken away is then in the last save, so a stop half-way loses
    nothing. git's two-save write does it, with a private list of files: each file whose time changed since it was
    compared stops it before the first byte, none is written through a link, and the folder's own list is not locked
    meanwhile, so a git that is ended leaves nothing behind.

    `staged`: the folder's own list then says so too, so the next Save keeps even a file that is left out by now. Not
    for what Undo all took away: a file left out by now stays out of the next Save. A lock in the way of that list is met
    before the first byte. Should another program take it meanwhile, the files came back all the same, and that is said.

    `exact`: these changes hold the files byte for byte, as Undo all keeps them, and so they are written. Then git moves
    from the files byte for byte as they are now, taken before they are compared with the last save, or a setting on line
    ends would have it call them changed."""
    if not changing:
        return
    with tempfile.TemporaryDirectory(prefix="joyfillia-back-") as scratch:
        index, wanted = os.path.join(scratch, "index"), os.path.join(scratch, "wanted")
        bytes_now = os.path.join(scratch, "now")
        start = _as_on_the_disk(whole, last, changing, bytes_now) if exact else last
        _may_go_to(whole, last, changing, index)
        _run(whole, *_WHOLE_FOLDER, "read-tree", start, index=wanted)
        orders = [f"{one.to_mode if one.stays else '0'} {one.to}\t{one.path}" for one in
                  sorted(changing, key=lambda one: one.stays)]  # taken away first: a file may become a folder
        _run(whole, *_WHOLE_FOLDER, "update-index", "--add", "-z", "--index-info", index=wanted, feed=_nul(orders))
        target = _text(_run(whole, "write-tree", index=wanted)).strip()
        if staged:
            _refuse_a_lock(whole)
        # Once more, with no git between this and the write: git writes over a file the history leaves out, without a word.
        _back.refuse_in_the_way(whole, changing)
        try:
            done = _run(whole, *_WHOLE_FOLDER, "read-tree", "-m", "-u", start, target, slow=True, check=False,
                        index=bytes_now if exact else index, exact=last if exact else None).returncode == 0
        except ValueError:  # it took too long and was ended: said below, by what is in the folder
            done = False
    if not done or _back.left_behind(whole, changing):
        some, all_of_it = _back.came_back(whole, changing, same_as_saved)
        if not all_of_it:
            raise ValueError(_back.PART_WAY if some else _back.NOT_NOW)
    if staged and not _list_renewed(whole, last, target):
        left_out = _left_out_by_now(whole, [one.path for one in changing if one.stays])
        if left_out:
            raise ValueError(_back.NOT_IN_LIST.format(_back.listed(left_out)))


def _as_on_the_disk(whole: str, last: str, changing: list[_back.Change], index: str) -> str:
    """The last save with each file that will be written over or taken away byte for byte as it is, as a tree of git's.
    `index`: the private list it is made in, which then knows each of them again."""
    _run(whole, *_WHOLE_FOLDER, "read-tree", last, index=index)
    _run(whole, *_WHOLE_FOLDER, "update-index", "--remove", "-z", "--stdin", index=index, slow=True, exact=last,
         feed=_nul(one.path for one in changing if one.is_there))
    return _text(_run(whole, "write-tree", index=index, exact=last)).strip()


def _list_renewed(whole: str, last: str, target: str) -> bool:
    """Make the folder's own list say what the tree `target` holds, its files being written already. Each file's time in
    it stays, so no unchanged file is read again. Another program's lock is waited for, a moment; False when it stays, or
    the list was changed."""
    for attempt in range(_LIST_TRIES):
        if attempt:
            time.sleep(_LIST_WAIT)
        try:
            done = _run(whole, "read-tree", "-i", "-m", last, target, check=False)
        except ValueError:  # it took too long: the files are written, and the person is told of those alone
            return False
        if done.returncode == 0:
            with contextlib.suppress(ValueError):  # only so that the next look is quick
                _run(whole, "update-index", "-q", "--refresh", check=False, slow=True)
            return True
        if b"index.lock" not in done.stderr:
            return False
    return False


def _left_out_by_now(whole: str, names: list[str]) -> list[str]:
    """Those of these files, all in the folder, that its next Save leaves out: its rules, as they are now, hide them and
    its list does not hold them."""
    hidden = set(_names(_run(whole, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", check=False, slow=True)))
    return [name for name in names if name in hidden]


def _may_go_to(whole: str, last: str, changing: list[_back.Change], index: str) -> None:
    """Every reason to refuse, before a byte is written, each naming the file. `index` is made here: a private list of
    the last save's files, in which each file that will be written over or taken away was compared by its bytes, so a
    change git was told not to look at is found."""
    _back.refuse_names(changing, windows=system.is_windows())
    going = {one.path for one in changing if one.is_there}
    for above in dict.fromkeys(one.path.rpartition("/")[0] for one in changing):
        out = leads_outside(whole, above) if above else None
        if out and out not in going:  # a link that is itself taken away is gone before anything is written
            raise ValueError(_back.LINK_OUT.format(_back.named(out)))
    _back.refuse_in_the_way(whole, changing)
    asked = b"".join(f"{one.to}\n".encode() for one in changing if one.stays)
    answers = _text(_run(whole, "cat-file", "--batch-check", feed=asked, slow=True)).splitlines() if asked else []
    sizes = {said[0]: int(said[2]) for said in map(str.split, answers) if len(said) == 3 and said[1] == "blob"}
    _back.refuse_contents(changing, sizes, free=shutil.disk_usage(whole).free)
    _back.refuse_links(changing, {held: _run(whole, "cat-file", "blob", held).stdout for held in _back.links(changing)})
    opened = _back.held_open(whole, changing)
    if opened:
        raise ValueError(_back.OPEN.format(_back.named(opened)))
    _run(whole, *_WHOLE_FOLDER, "read-tree", last, index=index)
    there = [one.path for one in changing if one.is_there]
    _run(whole, *_WHOLE_FOLDER, "update-index", "--remove", "-z", "--stdin", index=index, feed=_nul(there), slow=True)
    unsaved = _names(_run(whole, "diff-index", "--cached", "--name-only", "-z", last, index=index))
    if unsaved:
        raise ValueError(_back.NOT_SAVED.format(_back.named(unsaved[0])))


def _saves(folder: str, most: int) -> dict:
    online = bool(_text(_run(folder, "remote")).strip())
    if not _has_a_save(folder):
        return {"history": True, "online": online, "saves": [], "older": False}
    listed = _text(_run(folder, "log", f"--max-count={most + 1}", "-z", f"--format=%H{_FIELD}%an{_FIELD}%cI{_FIELD}%s", "HEAD"))
    only_here: set[str] | None = None
    if online:
        only_here = set(_text(_run(folder, "rev-list", f"--max-count={most}", "HEAD", "--not", "--remotes")).split())
    found = []
    records = [record for record in listed.split("\0") if record.strip()]
    line_of_its_own = _own_line(folder, most) if most > 1 else set()  # the last alone is never offered
    for place, record in enumerate(records[:most]):
        identity, by, at, line = record.split(_FIELD, 3)
        found.append({
            "id": identity, "line": line, "by": by, "at": at,
            "shared": only_here is not None and identity not in only_here,
            "back": place > 0 and identity in line_of_its_own,
        })
    return {"history": True, "online": online, "saves": found, "older": len(records) > most}


@one_call()
def saves(folder: object, most: object = 50) -> dict:
    """The saves, newest first: each with its line, who made it, when, and whether it is only on this
    computer or also on the folder's online copy (`shared`), and whether it can be brought back (`back`, `back_to`): a
    save of the folder's own line, but the last, where the folder is already. `online` says whether there is an online
    copy, `older` whether there are saves older than the `most` asked for."""
    if isinstance(most, bool) or not isinstance(most, int) or not 1 <= most <= MOST_SAVES:
        raise ValueError(f"Ask for between 1 and {MOST_SAVES} saves.")
    whole = _folder(folder)
    if not _kept(whole):
        return {"history": False, "online": False, "saves": [], "older": False}
    return _saves(whole, most)


# ── the wall: a hidden save before an Agent's terminal step (ledger, 24 November 2026) ──

UNSAVED = "refs/joyfillia/unsaved"
"""The hidden saves of a folder's unsaved work: a chain of commits no branch shows, each the folder as it
was before one of an Agent's terminal steps, its parent the one before."""
UNSAVED_LINE = "Kept by Joyfillia before an Agent's command"
UNSAVED_SECONDS = 5
"""Seconds of the clock a step waits for its hidden save. When they run out first the save is not ended:
it goes on in the background and the step is asked about (the guard); the next step finds it done."""
UNSAVED_KEPT = 50
"""The newest hidden saves always kept."""
UNSAVED_DAYS = 14
"""Of the older hidden saves, the newest of each day is kept for this many days."""
UNSAVED_LARGEST = 50 * 1024 * 1024
"""Bytes of the largest file a hidden save holds. A larger one is left out by name, counted: one film or
disk image must not keep every other file waiting (review 093, re-check 2). Cost: a larger file deleted by a
command cannot be brought back (debt, brief 108's report)."""
UNSAVED_NESTED = 20
"""The most nested histories (a sub-folder with its own `.git`) given a hidden save of their own in one step.
The rest are named, not kept."""
_NAMED = 10
"""The most names of files left out that are given back, for the note."""
_THIN_AT = 100
"""The chain is thinned when it is longer than this, so the work is done once in many steps."""
_FIRST = 2000
"""When more files than this changed, the folders with the fewest changed files are kept first, in a call
of their own, and a hidden save is made of them at once, so a big new folder does not keep the others out."""
_PACKED = 100
"""When more names than this go into the private index in one call, git writes the new files into one pack
(`core.bigFileThreshold=1`) rather than one file of its own each: on Windows each such file costs about 10 ms
(2 000 small files: 19 s; in one pack: 1.6 s, brief 129). Fewer names stay loose, so packs stay few. On Windows only:
elsewhere a loose file costs little, and a call that dies there leaves no unfinished pack (`_clear_dead_packs`).
Written into the folder's own store: the hidden saves are a ref of its history (`UNSAVED`), so its own git must find
them there; a folder of its own made each such call twice as slow (0.8 ms a file more, review 144)."""
_TOGETHER = 8
"""The most nested histories given their hidden saves at the same time: on Windows each call to git takes about
50 ms, so twenty nested histories one after another took 19 s even when nothing had changed (brief 129)."""
_STALE = 60
"""Seconds after which a hidden save's lock no longer touched was left by a program that ended."""
_BEAT = 2
"""Seconds between two touches of the lock while a hidden save goes on."""
_LONGEST = 1800
"""Seconds one call to git of a hidden save may take: it goes on after the step stopped waiting."""
_EMPTY_TREE = _EMPTY_TREES["sha1"]
"""A history of the newer kind of ids (SHA-256) does not know it by this name: its hidden save fails and the step asks."""
_HIDDEN_SAVE_SETTINGS = (
    # A file whose line ends git would change is held as git keeps it, not refused whole (`core.safecrlf=true`
    # makes `add` stop at the first such file, `--ignore-errors` or not).
    "-c", "core.safecrlf=false",
    # Git writes the check sum of the private index, so a damaged one is found (`_sound`); `feature.manyFiles`
    # would leave it out.
    "-c", "index.skipHash=false",
    "-c", "advice.addEmbeddedRepo=false",
    # Bytes held as they are and given back as they are. No attribute of the folder changes them and no filter it
    # names runs: its `.gitattributes` are read from the empty tree instead (git 2.42 or later; an older git stops
    # at the word, so the save fails and the step asks, review 144). Nor the computer's own attributes file, or
    # `core.autocrlf` (git for Windows sets it true for every folder). `.git/info/attributes`, which git always
    # reads, sets the hidden save aside (`_kept`). So a file with mixed line ends comes back byte for byte, and
    # many files can be written into one pack (`_PACKED`), which git never does for a file it might convert.
    f"--attr-source={_EMPTY_TREE}", "-c", "core.attributesFile=", "-c", "core.autocrlf=false",
    # What `HIDDEN_SAVE_UNSAFE` does not set aside, switched off here as `_careful` does the rest.
    "-c", "credential.helper=", "-c", "core.askpass=", "-c", "commit.gpgSign=false", "-c", "sequence.editor=true",
)

_SECRET_NAMES = (
    # `.env` and what follows it but a letter (`.env.local`, `.env~`, `.env copy`), so `.environment.md` is kept.
    ".env", ".env[!a-z]*", ".envrc", "*.env", "env.local",
    ".npmrc", ".netrc", ".pypirc", ".git-credentials", ".htpasswd", ".dockercfg", ".docker/config.json", ".kube/config",
    "kubeconfig", "*.kubeconfig", "*.pem", "*.key", "*.pfx", "*.p12", "*.ppk", "*.jks", "*.keystore", "*.kdbx",
    "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "credentials*", "creds*.json", "service-account*.json",
    "google-credentials*.json", "client_secret*.json", "*.tfvars", "token.txt", "secret.txt",
    # `secrets` as data, never as source (`secrets.py` is kept).
    "secrets", *(f"secrets.{ending}" for ending in ("json", "yaml", "yml", "toml", "env", "ini", "txt", "xml",
                                                    "properties")),
)
_BACKUP_ENDINGS = ("~", ".bak", ".old")
SECRETS = _SECRET_NAMES + tuple(name + ending for name in _SECRET_NAMES for ending in _BACKUP_ENDINGS
                                if not name.endswith("*"))
"""Names of files that hold secrets, and the copies an editor leaves of them (`_BACKUP_ENDINGS`), matched
without regard to capitals at any depth. One list. A hidden save, and
the versions the wall keeps of a folder with no history (`versions.py`), never hold such a file: a copy
would be one more place the secret lies. Cost: such a file deleted by a command cannot be brought back."""


@dataclass(frozen=True)
class Unsaved:
    """What one hidden save did."""

    kept: str | None  # the hidden save that holds the folder now: made now, or the last when nothing changed
    whole: bool       # it finished, every file in it but those left out below; False: time ran out first
    left_out: int = 0  # files that hold secrets, not kept (`SECRETS`)
    unread: int = 0    # files git could not read (shut, held open by another program), not kept
    unread_names: tuple[str, ...] = ()   # of those, at most `_NAMED`, from the folder with /
    too_big: int = 0   # files over `UNSAVED_LARGEST`, not kept
    too_big_names: tuple[str, ...] = ()  # of those, at most `_NAMED`
    nested: tuple[str, ...] = ()         # nested histories, each kept by a hidden save of its own
    nested_left: tuple[str, ...] = ()    # nested histories past `UNSAVED_NESTED`, not kept
    going_on: bool = False  # not whole: the save goes on in the background, one at a time per folder


class NotRead(Exception):
    """The wall left out files git could not read. Only its name, how many and which are noted."""


class TooBig(Exception):
    """The wall left out files over `UNSAVED_LARGEST`. Only its name, how many and which are noted."""


class TooManyNested(Exception):
    """The wall kept no hidden save of nested histories past `UNSAVED_NESTED`. Only its name and theirs are noted."""


@dataclass
class _Found:
    """What the save of one history found, as it goes."""

    kept: str | None = None
    secrets: int = 0
    unread: list[str] = field(default_factory=list)
    too_big: list[str] = field(default_factory=list)
    nested: list[str] = field(default_factory=list)  # names, from that history's folder, with /


def holds_secrets(name: str) -> bool:
    """Whether a file's name says it holds secrets (`SECRETS`): its own name, or for a name given with its
    folder (`.kube/config`), as many of the last parts of its path."""
    parts = name.replace("\\", "/").rstrip("/").lower().split("/")
    return any(fnmatch.fnmatchcase("/".join(parts[-(pattern.count("/") + 1):]), pattern) for pattern in SECRETS)


def _secret_patterns(magic: str) -> list[str]:
    return [f":({magic}glob,icase)**/{pattern}" for pattern in SECRETS]


def _nul(names: Iterable[str]) -> bytes:
    return b"".join(name.encode("utf-8", "surrogateescape") + b"\0" for name in names)


def _names(done) -> list[str]:
    return [name for name in done.stdout.decode("utf-8", "surrogateescape").split("\0") if name]


def _first_files(names: list[str]) -> list[str]:
    """The changed files of the folders with the fewest of them, at most `_FIRST`."""
    folders: dict[str, list[str]] = {}
    for name in names:
        folders.setdefault(name.rstrip("/").rpartition("/")[0], []).append(name)
    chosen: list[str] = []
    for _, files in sorted(folders.items(), key=lambda item: (len(item[1]), item[0])):
        if len(chosen) + len(files) > _FIRST:
            break
        chosen += files
    return chosen


def _anchored(text: str, where: str) -> list[str]:
    """The lines of the ignore rules of the folder `where` (from the top, '' for the top itself), rewritten
    to mean the same from the top: a pattern without a slash matches at any depth below its folder; one
    with a slash, from its folder."""
    escaped = re.sub(r"([\\*?\[\]!#])", r"\\\1", where)
    lines = []
    for raw in text.splitlines():
        line = raw.rstrip("\r")
        while line.endswith(" ") and not line.endswith("\\ "):
            line = line[:-1]
        if not line or line.startswith("#"):
            continue
        negated, body = line.startswith("!"), line.removeprefix("!")
        if not body:
            continue
        if where:
            core = body.removesuffix("/")
            body = f"/{escaped}/{body.lstrip('/')}" if "/" in core else f"/{escaped}/**/{body}"
        lines.append(("!" if negated else "") + body)
    return lines


def _global_rules(git) -> str:
    """The ignore rules of the Owner's own settings for the whole computer, which are trusted."""
    named = _text(git("config", "--global", "--path", "--get", "core.excludesFile", check=False)).strip()
    if not named:
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
        named = os.path.join(config, "git", "ignore")
    try:
        with open(named, "rb") as opened:
            return opened.read(1 << 20).decode("utf-8", "replace")
    except OSError:
        return ""


def _saved_rules(git, saved: str, beside: Mapping[str, str] = MappingProxyType({})) -> list[str]:
    """Every ignore rule of the save `saved`, as one list read from the top, later lines first in weight. `beside`: more
    files of rules, each name with its text."""
    listed = _text(git("ls-tree", "-r", "-z", "--full-tree", saved))
    files = []
    for entry in listed.split("\0"):
        info, tab, name = entry.partition("\t")
        parts = info.split()
        if tab and len(parts) == 3 and parts[1] == "blob" and name.rsplit("/", 1)[-1] == ".gitignore":
            files.append((name, parts[2]))
    texts = dict(beside)
    printed = git("cat-file", "--batch", feed=b"".join(blob.encode() + b"\n" for _, blob in files)).stdout if files else b""
    at = 0
    for name, _ in files:
        header_end = printed.index(b"\n", at)
        size = int(printed[at:header_end].split()[2])
        texts[name] = printed[header_end + 1: header_end + 1 + size].decode("utf-8", "replace")
        at = header_end + 1 + size + 1
    lines: list[str] = []
    for name in sorted(texts, key=lambda name: (name.count("/"), name)):
        lines += _anchored(texts[name], name.rpartition("/")[0])
    return lines


def _state(place: str) -> dict:
    try:
        with open(os.path.join(place, "state.json"), encoding="utf-8") as opened:
            found = json.load(opened)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(place: str, name: str, text: str) -> None:
    passing = os.path.join(place, name + ".new")
    with open(passing, "w", encoding="utf-8") as opened:
        opened.write(text)
    os.replace(passing, os.path.join(place, name))


@one_call()
def keep_unsaved(folder: object, place: str | os.PathLike, *, now: datetime | None = None) -> Unsaved | None:
    """Keep the folder as it is, unsaved work included, in a hidden save (`UNSAVED`), before an Agent's
    terminal step: git's own `add -A` into an index of Joyfillia's own in `place` (the data folder, never
    the folder's own index), `write-tree`, then a commit whose parent is the last hidden save. Git's record
    of sizes and times makes an unchanged file cost nothing. Left out: what git ignores, as from Save; files
    that hold secrets (`SECRETS`), larger than `UNSAVED_LARGEST`, or that git cannot read, counted. A rule to
    ignore that is not in the folder's last save hides nothing: what only such rules hide is added all the same.
    Each nested history under the folder gets a hidden save of its own, by the same call (`UNSAVED_NESTED`).

    The step waits at most `UNSAVED_SECONDS`. A save that takes longer is not ended: it goes on in the
    background, one at a time per folder (a lock in `place`), and the answer says so (`going_on`); the next
    step waits for it within its own time and then makes its own, which is quick. Only a save begun in this
    call is whole for it.

    None when the folder has no history kept by itself, or one this module will not use: the versions
    cover it (`versions.keep_unsaved`). Raises ValueError when git fails."""
    deadline = time.monotonic() + UNSAVED_SECONDS
    whole = _folder(folder)
    place = os.fspath(place)
    os.makedirs(place, exist_ok=True)
    while not _take(place):
        if time.monotonic() >= deadline:
            return Unsaved(_tip(whole), False, going_on=True)  # another step's save goes on
        time.sleep(0.05)
    box: dict = {}
    going = threading.Thread(target=contextvars.copy_context().run, args=(_in_background, whole, place, now, box),
                             daemon=True, name="joyfillia-hidden-save")
    going.start()
    going.join(max(deadline - time.monotonic(), 0))
    if going.is_alive():
        return Unsaved(_tip(whole), False, going_on=True)
    if "error" in box:
        raise box["error"]
    return box.get("done")


def keeping(place: str | os.PathLike) -> bool:
    """Whether a hidden save of the folder whose private place this is goes on now."""
    try:
        return time.time() - os.path.getmtime(os.path.join(os.fspath(place), "busy")) < _STALE
    except OSError:
        return False


def _take(place: str) -> bool:
    """Take the lock of one folder's hidden save. A lock nobody touched for `_STALE` seconds was left by a
    program that ended, and is taken over."""
    busy = os.path.join(place, "busy")
    for _ in range(2):
        try:
            made = os.open(busy, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(busy) < _STALE:
                    return False
                os.remove(busy)
            except OSError:
                pass
            continue
        os.close(made)
        return True
    return False


def _tip(whole: str) -> str | None:
    """The last hidden save, or None when it cannot be read at once."""
    try:
        return _text(_run(whole, "rev-parse", "--verify", "-q", f"{UNSAVED}^{{commit}}", check=False, timeout=2,
                          ending=1, hidden=True)).strip() or None
    except ValueError:
        return None


def _in_background(whole: str, place: str, now: datetime | None, box: dict) -> None:
    """The save, holding the lock and touching it while it goes on; nobody may be waiting for it any more."""
    busy = os.path.join(place, "busy")
    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(_BEAT):
            try:
                os.utime(busy)
            except OSError:
                pass

    beating = threading.Thread(target=beat, daemon=True, name="joyfillia-hidden-save-lock")
    beating.start()
    try:
        try:
            kept = _kept(whole, hidden=True)
        except ValueError:
            kept = False  # a history this module will not use: the versions cover it
        if kept:
            box["done"] = _keep_all(whole, place, now)
    except BaseException as error:  # handed to the step if it still waits; else the next step tries again
        box["error"] = error
    finally:
        stop.set()
        try:
            os.remove(busy)
        except OSError:
            pass


def _keep_all(whole: str, place: str, now: datetime | None) -> Unsaved:
    """The folder's hidden save, then one for each nested history, breadth first, at most `UNSAVED_NESTED`.
    A nested history that cannot be kept is counted as a file not read: the folder's own save holds."""
    shared = _Shared()
    found = _keep_one(whole, place, now, shared)
    unread, too_big, secrets = list(found.unread), list(found.too_big), found.secrets
    waiting = [(name, os.path.join(whole, *name.split("/"))) for name in sorted(found.nested)]
    held: list[str] = []

    def keep_nested(item: tuple[str, str]) -> _Found | Exception:
        name, inner = item
        try:
            if not _kept(inner, hidden=True):
                raise ValueError(_TRY_AGAIN)
            return _keep_one(inner, os.path.join(place, "nested", hashlib.sha256(
                name.encode("utf-8", "surrogateescape")).hexdigest()[:24]), now, shared)
        except (ValueError, OSError) as error:
            return error

    # Several at once (`_TOGETHER`), each with its own index and place, in the order one at a time would take them.
    while waiting and len(held) < UNSAVED_NESTED:
        room = UNSAVED_NESTED - len(held)
        batch, waiting = waiting[:room], waiting[room:]
        for (name, inner), own in zip(batch, _together(keep_nested, batch), strict=True):
            if isinstance(own, Exception):
                unread.append(name + "/")
                continue
            held.append(name)
            unread += [f"{name}/{inner_name}" for inner_name in own.unread]
            too_big += [f"{name}/{inner_name}" for inner_name in own.too_big]
            secrets += own.secrets
            waiting += [(f"{name}/{inner_name}", os.path.join(inner, *inner_name.split("/")))
                        for inner_name in sorted(own.nested)]
    left = [name for name, _ in waiting]
    return Unsaved(found.kept, True, secrets, len(unread), tuple(unread[:_NAMED]), len(too_big),
                   tuple(too_big[:_NAMED]), tuple(held), tuple(left))


def _together(work: Callable[[Any], Any], items: list) -> list:
    """`work` of each item, at most `_TOGETHER` at the same time, the answers in the items' order. The threads are
    daemons, as the save's own is: the engine ends at once even while they run (a pool's threads are waited for at
    the end, up to `_LONGEST` each: review 144, finding 1). What one raises is raised here once all have ended."""
    answers: list = [None] * len(items)
    raised: list[BaseException] = []
    gate = threading.Semaphore(_TOGETHER)

    def one(number: int, item: Any) -> None:
        try:
            answers[number] = work(item)
        except BaseException as error:  # handed to the caller below
            raised.append(error)
        finally:
            gate.release()

    started = []
    for number, item in enumerate(items):
        gate.acquire()
        going = threading.Thread(target=contextvars.copy_context().run, args=(one, number, item), daemon=True,
                                 name="joyfillia-nested-save")
        going.start()
        started.append(going)
    for going in started:
        going.join()
    if raised:
        raise raised[0]
    return answers


def _sound(index: str) -> bool:
    """Whether the private index is whole: git's own check sum at its end matches. Git does not check it
    when it reads, so a cut file would be read as a shorter folder."""
    try:
        with open(index, "rb") as opened:
            data = opened.read()
    except OSError:
        return False
    if len(data) < 32 or data[:4] != b"DIRC" or int.from_bytes(data[4:8], "big") not in (2, 3, 4):
        return False
    return (hashlib.sha1(data[:-20]).digest() == data[-20:]  # git's own check sum, not a secret
            or (len(data) >= 44 and hashlib.sha256(data[:-32]).digest() == data[-32:]))


def _set_aside(index: str) -> None:
    os.replace(index, index + ".damaged")


class _Shared:
    """What every history of one hidden save asks alike, asked once (on Windows each call to git costs about
    50 ms, brief 129): the ignore rules of the Owner's own settings for the whole computer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rules: str | None = None

    def global_rules(self, git) -> str:
        with self._lock:
            if self._rules is None:
                self._rules = _global_rules(git)
            return self._rules


def _keep_one(whole: str, place: str, now: datetime | None, shared: _Shared | None = None) -> _Found:
    """The hidden save of one history (`keep_unsaved`). A private index git cannot read is set aside and made
    again from the last hidden save, once."""
    os.makedirs(place, exist_ok=True)
    index = os.path.join(place, "index")
    if os.path.exists(index + ".lock"):
        os.remove(index + ".lock")  # this lock is held, so it was left by a git that was ended
    if os.path.exists(index) and not _sound(index):
        _set_aside(index)
        return _keep_once(whole, place, index, now, shared)
    try:
        return _keep_once(whole, place, index, now, shared)
    except ValueError:
        if not os.path.exists(index) or _run(whole, "ls-files", "-z", "--", ".", index=index, check=False,
                                             timeout=_QUICK).returncode == 0:
            raise
    _set_aside(index)
    return _keep_once(whole, place, index, now, shared)


_REF_NAME = re.compile(r"refs/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+")


def _without_a_save(path: str) -> bool:
    """Whether the nested history in the folder `path` surely has no save yet, read from its own files: its HEAD
    names a branch that is neither a file nor in `packed-refs`. git refuses such a folder in an index, one
    at a time, so each one cost a call at every step (brief 129). False whenever that cannot be told for sure
    (a `.git` file or link, reftable, a detached HEAD, a name not plain): git is asked as before."""
    marker = os.path.join(path, ".git")
    if not os.path.isdir(marker) or os.path.islink(marker) or os.path.lexists(os.path.join(marker, "reftable")):
        return False
    try:
        with open(os.path.join(marker, "HEAD"), "rb") as opened:
            head = opened.read(1024).decode("utf-8", "replace").strip()
    except OSError:
        return False
    ref = head.removeprefix("ref:").strip()
    if not head.startswith("ref:") or not _REF_NAME.fullmatch(ref) or ".." in ref:
        return False
    if os.path.lexists(os.path.join(marker, *ref.split("/"))):
        return False
    try:
        with open(os.path.join(marker, "packed-refs"), "rb") as opened:
            packed = opened.read()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return all(line.split(b" ", 1)[-1].strip() != ref.encode() for line in packed.splitlines())


def _readable(whole: str, name: str) -> bool:
    """Whether a file of the folder (name with /) can be opened to read, or is not a plain file there."""
    path = os.path.join(whole, *name.split("/"))
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            return True
        with open(path, "rb"):
            return True
    except OSError:
        return not os.path.lexists(path)


def _temporary_packs(packs: str) -> set[str]:
    """The names of the unfinished packs in a store's `pack` folder, of any git."""
    try:
        return {name for name in os.listdir(packs) if name.startswith("tmp_pack_")}
    except OSError:
        return set()


def _clear_dead_packs(packs: str, before: set[str]) -> None:
    """After a packed call that died (a file git could not read), its unfinished pack, as large as what changed, is
    removed from the folder's own store: else each such step left one more (review 144, finding 3). Only a pack made
    since the call began that no program holds open: a git at work keeps its own open until it is whole. Windows
    only, as packing is (`_PACKED`): only there can this program tell that nobody holds a file open."""
    import _winapi

    for name in _temporary_packs(packs) - before:
        path = os.path.join(packs, name)
        try:
            _winapi.CloseHandle(_winapi.CreateFile(path, 0x80000000, 0, 0, 3, 0, 0))  # read, shared with nobody
            os.chmod(path, stat.S_IWRITE)  # git makes it read-only, which Windows will not delete as it is
            os.remove(path)
        except OSError:
            continue  # held open by another git at work, or gone


def _keep_once(whole: str, place: str, index: str, now: datetime | None, shared: _Shared | None = None) -> _Found:
    found = _Found()
    shared = shared if shared is not None else _Shared()
    relinked = [False]  # the nested histories the index holds may have changed (`state["gitlinks"]`)
    touched = [False]  # git was given names for the index, or made it again
    packs_found: list[str] = []
    linked: dict[str, bool] = {}  # folders already looked at in this save: a link or junction leading out or not
    root = os.path.normcase(os.path.realpath(whole))

    def git(*args: str, **more):
        return _run(whole, *_HIDDEN_SAVE_SETTINGS, *args, timeout=_LONGEST, **more)

    def packs() -> str:
        """The `pack` folder of the folder's own store of objects, asked once, only when a call packs."""
        if not packs_found:
            packs_found.append(os.path.join(whole, _text(git("rev-parse", "--git-path", "objects/pack")).strip()))
        return packs_found[0]

    def add(names: Iterable[str]) -> None:
        """Put these names, each one git itself listed, into the private index as they are now (`update-index
        --add --remove`: what the rules of the moment would ignore is added all the same, a saved file in a
        folder a new rule hides; and one call costs in step with the names, where `add` with as many names
        would cost their square). Left out and counted: a file over `UNSAVED_LARGEST`, one that cannot be
        read (shut, or held open by another program). `x/` is a nested history git does not walk into."""
        given: list[str] = []
        folders: set[str] = set()
        for name in names:
            out = _through_link_out(whole, name, root, linked)
            if out is not None:
                # Beyond a junction or link that leads out of the folder: not this folder's, never stored (brief 173).
                # It is named as left out; what the index already held from before stays as it was saved.
                if out not in found.unread:
                    found.unread.append(out)
                continue
            path = os.path.join(whole, *name.rstrip("/").split("/"))
            if name.endswith("/"):
                found.nested.append(name.rstrip("/"))
                if _without_a_save(path):
                    continue  # nothing of it for this index to hold; it has a hidden save of its own
                folders.add(name.rstrip("/"))
                given.append(name.rstrip("/"))  # its last save, as git keeps a nested history; none if it has none
                continue
            try:
                status = os.lstat(path)
            except OSError:
                given.append(name)  # gone: taken away from the index
                continue
            if stat.S_ISREG(status.st_mode) and status.st_size > UNSAVED_LARGEST:
                if name not in found.too_big:
                    found.too_big.append(name)
                continue
            given.append(name)
        relinked[0] = relinked[0] or bool(folders)
        tries = len(folders) + 10
        looked = False
        packed = ["-c", "core.bigFileThreshold=1"] if len(given) > _PACKED and os.name == "nt" else []
        touched[0] = touched[0] or bool(given)
        while given:
            before = _temporary_packs(packs()) if packed else set()
            done = git(*packed, "update-index", "--add", "--remove", "-z", "--stdin", index=index, feed=_nul(given),
                       check=False)
            if packed and done.returncode != 0:
                _clear_dead_packs(packs(), before)
            if done.returncode == 0:
                return
            failed = re.findall(r"^fatal: Unable to process path (.*)$", done.stderr.decode("utf-8", "surrogateescape"),
                                re.MULTILINE)
            if failed and failed[0] in given and failed[0] not in folders and not looked:
                # A file git could not read (shut, or held open by another program): every file is tried once here,
                # and those that cannot be opened are left out together. Only now, not before each save: on Windows
                # the antivirus makes this program's first open of a new file cost about 6 ms, git's not (brief 129).
                looked = True
                unread = {name for name in given if name not in folders and not _readable(whole, name)}
                found.unread += [name for name in given if name in unread and name not in found.unread]
                given = [name for name in given if name not in unread]
                if failed[0] in unread:
                    continue
            tries -= 1
            if not failed or failed[0] not in given or tries < 0:
                raise ValueError(_TRY_AGAIN)  # not one file it could not take: the save as a whole failed
            given.remove(failed[0])
            if failed[0] not in folders and failed[0] not in found.unread:
                found.unread.append(failed[0])  # shut or taken between the look and git's own

    state = _state(place)
    if state.get("folder") != whole:
        state = {"folder": whole}
        for name in ("index", "rules"):
            if os.path.exists(os.path.join(place, name)):
                os.remove(os.path.join(place, name))
    # Both in one call (on Windows each costs about 50 ms, brief 129): an id, or "<name> missing".
    asked = _text(git("cat-file", "--batch-check=%(objectname)", feed=f"{UNSAVED}^{{commit}}\nHEAD^{{commit}}\n".encode()))
    last, head = ([line if _AN_ID.fullmatch(line) else None for line in asked.splitlines()] + [None, None])[:2]
    if not os.path.exists(index) and (last or head):
        git("read-tree", f"{last or head}^{{tree}}", index=index)
        relinked[0] = touched[0] = True
    if head and state.get("head") != head:
        relinked[0] = True
        # A file saved on purpose although git ignores it is followed, as the folder's own index follows it.
        missing = set(_names(git("ls-tree", "-r", "-z", "--name-only", "--full-tree", "HEAD")))
        missing -= set(_names(git("ls-files", "-z", index=index)))
        add(sorted(name for name in missing if not holds_secrets(name) and os.path.lexists(os.path.join(whole, name))))
    listed = git("ls-files", "-z", "-o", "-m", "--exclude-standard", "--", ".", *_secret_patterns("exclude,"),
                 index=index, patterns=True)
    found.unread += re.findall(r"^warning: could not open directory '(.*)': ", listed.stderr.decode(
        "utf-8", "surrogateescape"), re.MULTILINE)  # a folder nobody may read: what is in it cannot be listed
    changed = _names(listed)
    started = last
    made = 0  # hidden saves this call makes
    known = (state.get("kept"), state.get("tree"))
    if len(changed) > _FIRST:
        first = _first_files(changed)
        add(first)
        known = _commit(git, index, last, now, known)  # held at once, while the rest goes on
        made += known[0] != last
        last = found.kept = known[0]
        chosen = set(first)
        changed = [name for name in changed if name not in chosen]
    add(changed)
    # Files that hold secrets are only counted (the listings above and below leave them out), so after the first
    # pass, and only when something else changed or no count is kept: on Windows each listing of a big folder costs
    # about a second for every 20 000 files (brief 129). Cost: a secret file that alone changed is counted later.
    recount = bool(changed) or touched[0] or state.get("head") != head or not isinstance(state.get("secrets"), int)
    secrets = set(_names(git("ls-files", "-z", "-o", "-m", "--exclude-standard", "--", *_secret_patterns(""),
                             index=index, patterns=True))) if recount else set()
    baseline = head or last
    if baseline:
        if state.get("head") == head and isinstance(state.get("exclude"), str):
            excluded = state["exclude"]  # as it was when the folder was last saved, or first seen after
        else:
            exclude = os.path.join(whole, _text(git("rev-parse", "--git-path", "info/exclude")).strip())
            try:
                with open(exclude, "rb") as opened:
                    excluded = opened.read(1 << 20).decode("utf-8", "replace")
            except OSError:
                excluded = ""
        state["exclude"] = excluded
        trusted = shared.global_rules(git)
        made_of = hashlib.sha256("\0".join((baseline, excluded, trusted)).encode("utf-8", "replace")).hexdigest()
        if state.get("rules") != made_of or not os.path.exists(os.path.join(place, "rules")):
            _write(place, "rules", "\n".join([trusted, excluded, *_saved_rules(git, baseline), ""]))
            state["rules"] = made_of
        by_saved_rules = f"--exclude-from={os.path.join(place, 'rules')}"
        if recount:
            secrets |= set(_names(git("ls-files", "-z", "-o", "-m", by_saved_rules, "--", *_secret_patterns(""),
                                      index=index, patterns=True)))
        add(_names(git("ls-files", "-z", "-o", by_saved_rules, "--", ".", *_secret_patterns("exclude,"),
                       index=index, patterns=True)))
    found.secrets = state["secrets"] = len(secrets) if recount else state["secrets"]
    # Nothing given to git and the index file just as the last save of this place left it: its tree is that one.
    same_index = not touched[0] and _index_mark(index) is not None and state.get("index") == _index_mark(index)
    found.kept, tree = _commit(git, index, last, now, known, same_index=same_index)
    state["index"] = _index_mark(index)
    made += found.kept != last
    # Nested histories the index holds change only when it is made again, HEAD moves, or a nested one is given to it.
    if relinked[0] or not isinstance(state.get("gitlinks"), list):
        state["gitlinks"] = [entry.partition("\t")[2] for entry in _text(git("ls-files", "-s", "-z", index=index))
                             .split("\0") if entry.startswith("160000 ")]
    state["tree"] = tree
    # How long the chain is, counted on from the last save of this place while nobody else moved it.
    counted = state.get("count") if state.get("kept") == started and isinstance(state.get("count"), int) else None
    if made and counted is None:
        counted = int(_text(git("rev-list", "--count", "--first-parent", UNSAVED)).strip() or 0)
    elif made:
        counted += made
    state["count"] = counted
    state["kept"] = found.kept
    common: list[str] = []
    kinds = {name: _nested_kind(whole, name, git, common) for name in dict.fromkeys(state["gitlinks"] + found.nested)}
    found.nested = [name for name, kind in kinds.items() if kind == "own"]
    found.unread += [f"{name}/" for name, kind in kinds.items() if kind == "elsewhere"]  # its history is not here
    state["head"] = head
    _write(place, "state.json", json.dumps(state))
    if made and counted > _THIN_AT:  # the chain grew past the mark; an unchanged step costs nothing here
        try:
            _thin(git, now or datetime.now(UTC))
        except ValueError:
            pass  # thinned at a later step
    return found


def _index_mark(index: str) -> list[int] | None:
    """The private index file's time and size, to tell whether anything wrote it since."""
    try:
        facts = os.stat(index)
    except OSError:
        return None
    return [facts.st_mtime_ns, facts.st_size]


def _commit(git, index: str, last: str | None, now: datetime | None,
            known: tuple[object, object] = (None, None), *, same_index: bool = False) -> tuple[str, str]:
    """A hidden save of what the private index holds now, after `last`; `last` itself when nothing changed. With
    its tree. `known`: a hidden save and its tree, as the last save of this place wrote them down, so the tree of
    `last` is not asked of git again when it is that one (on Windows each call costs about 50 ms, brief 129).
    `same_index`: the index is the one that tree was written from, so it is not written again."""
    if same_index and last and known[0] == last and isinstance(known[1], str):
        return last, known[1]
    tree = _text(git("write-tree", index=index)).strip()
    if last:
        last_tree = known[1] if known[0] == last and isinstance(known[1], str) else \
            _text(git("rev-parse", f"{last}^{{tree}}")).strip()
        if last_tree == tree:
            return last, tree
    dated = None if now is None else f"@{int(now.timestamp())} +0000"
    kept = _text(git("-c", f"user.name={_NAME}", "-c", f"user.email={_EMAIL}", "commit-tree", "--no-gpg-sign", tree,
                     *(["-p", last] if last else []), "-m", UNSAVED_LINE, dated=dated)).strip()
    git("update-ref", UNSAVED, kept, last or "")
    return kept, tree


def _nested_history(whole: str, name: str, git, common: list[str] | None = None) -> bool:
    """Whether the sub-folder `name` holds a history of its own that may be given a hidden save
    (`_nested_kind` is "own")."""
    return _nested_kind(whole, name, git, common) == "own"


def _nested_kind(whole: str, name: str, git, common: list[str] | None = None) -> str:
    """What the `.git` of the sub-folder `name` is: "own", a history of its own inside the folder (a folder,
    or a file that points inside the folder, as a submodule's does); "copy", a worktree of the folder's own
    history (it shares the hidden save's name, and is a copy, never walled: the guard); "elsewhere", a file
    that points outside the folder, or back at the folder's own history but for a submodule's `modules/`,
    where Joyfillia writes nothing; "" when there is none. `common`: where
    the folder's own history lives, once asked."""
    marker = os.path.join(whole, *name.split("/"), ".git")
    if os.path.isdir(marker) and not os.path.islink(marker):
        return "own"
    if not os.path.isfile(marker) or os.path.islink(marker):
        return "elsewhere" if os.path.lexists(marker) else ""
    try:
        with open(marker, encoding="utf-8", errors="replace") as opened:
            pointed = opened.read(4096).strip().removeprefix("gitdir:").strip()
    except OSError:
        return "elsewhere"
    target = os.path.realpath(os.path.join(os.path.dirname(marker), pointed))
    common = [] if common is None else common
    if not common:
        common.append(os.path.realpath(os.path.join(whole, _text(git("rev-parse", "--git-common-dir")).strip())))
    if _within(target, os.path.join(common[0], "worktrees")):
        return "copy"
    if _within(target, common[0]) and not _within(target, os.path.join(common[0], "modules")):
        return "elsewhere"  # the folder's own history again (`gitdir: ../.git`): never a second one (review 114)
    return "own" if _within(target, os.path.realpath(whole)) else "elsewhere"


def _within(path: str, folder: str) -> bool:
    path, folder = os.path.normcase(path), os.path.normcase(folder.rstrip("\\/"))
    return path == folder or path.startswith(folder + os.sep)


def _thin(git, now: datetime) -> None:
    """Keep the newest `UNSAVED_KEPT` hidden saves, and of the older ones the newest of each day for
    `UNSAVED_DAYS` days: the chain is made again from them, with their own times."""
    if int(_text(git("rev-list", "--count", "--first-parent", UNSAVED)).strip() or 0) <= _THIN_AT:
        return
    tip = _text(git("rev-parse", UNSAVED)).strip()
    listed = _text(git("log", "--first-parent", "-z", "--format=%T %ct", tip))
    saves = [(entry.split()[0], int(entry.split()[1])) for entry in listed.split("\0") if entry.strip()]
    cutoff = (now - timedelta(days=UNSAVED_DAYS)).timestamp()
    chosen, days = [], set()
    for number, (tree, seconds) in enumerate(saves):
        day = datetime.fromtimestamp(seconds, UTC).date()
        if number < UNSAVED_KEPT or (seconds >= cutoff and day not in days):
            chosen.append((tree, seconds))
        days.add(day)
    parent = None
    for tree, seconds in reversed(chosen):
        parent = _text(git("-c", f"user.name={_NAME}", "-c", f"user.email={_EMAIL}", "commit-tree", "--no-gpg-sign", tree,
                           *(["-p", parent] if parent else []), "-m", UNSAVED_LINE, dated=f"@{seconds} +0000")).strip()
    git("update-ref", UNSAVED, parent, tip)


# ── reading the saves, file by file ──────────────────────────────────────────

_TEXT_MOST = 16_000_000
"""The largest file also compared with its line endings as git keeps them (CRLF read as LF)."""


def _same(path: str) -> str:
    return os.path.normcase(path.replace("\\", "/"))


def _blob_ids(content_size: int, chunks: Iterable[bytes], algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    digest.update(b"blob %d\0" % content_size)
    for chunk in chunks:
        digest.update(chunk)
    return digest.hexdigest()


def same_as_saved(whole: str, mode: str, saved_id: str) -> bool:
    """Whether the file holds what its blob in a save holds: its bytes hashed the way git hashes a blob,
    as they are and with CRLF read as LF (a checkout with autocrlf). Never from git's index, which
    `update-index --skip-worktree` or `--assume-unchanged` can make lie."""
    algorithm = "sha256" if len(saved_id) == 64 else "sha1"
    if mode == "120000":
        if not os.path.islink(whole):
            return False
        target = os.readlink(whole).encode("utf-8", "surrogateescape")
        return _blob_ids(len(target), [target], algorithm) == saved_id
    if mode not in ("100644", "100755") or os.path.islink(whole) or not os.path.isfile(whole):
        return False
    size = os.path.getsize(whole)
    with open(whole, "rb") as file:
        if _blob_ids(size, iter(lambda: file.read(1 << 20), b""), algorithm) == saved_id:
            return True
    if size > _TEXT_MOST:
        return False
    held = Path(whole).read_bytes().replace(b"\r\n", b"\n")
    return _blob_ids(len(held), [held], algorithm) == saved_id


def _holds(folder: str, files: list[tuple[str, str]], saved: str) -> set[str]:
    """Of (name from the folder with /, whole path), the names whose file is in the save `saved` and holds
    what it held there. Nothing, when the history is not kept, has no such save, or cannot be read."""
    try:
        whole = _folder(folder)
        if not _kept(whole, hidden=True) or _run(whole, "rev-parse", "--verify", "-q", f"{saved}^{{commit}}",
                                                 check=False).returncode:
            return set()
        listed = _text(_run(whole, "ls-tree", "-r", "-z", "--full-tree", saved, timeout=_QUICK))
        known: dict[str, tuple[str, str]] = {}
        for entry in listed.split("\0"):
            info, tab, name = entry.partition("\t")
            parts = info.split()
            if tab and len(parts) == 3 and parts[1] == "blob":
                known[_same(name)] = (parts[0], parts[2])
    except Exception:
        return set()
    found: set[str] = set()
    for name, path in files:
        entry = known.get(_same(name))
        try:
            if entry is not None and same_as_saved(path, *entry):
                found.add(name)
        except OSError:
            continue
    return found


def _batches(names: list[str]) -> list[list[str]]:
    """Names in groups short enough for one command line (`_LONGEST_NAMES`)."""
    batches: list[list[str]] = [[]]
    for name in names:
        if batches[-1] and sum(len(given) + 1 for given in batches[-1]) + len(name) > _LONGEST_NAMES:
            batches.append([])
        batches[-1].append(name)
    return batches if batches[0] else []


def _glob_escaped(name: str) -> str:
    return re.sub(r"([\\*?\[\]])", r"\\\1", name)


@one_call()
def regenerable(folder: object, names: Iterable[str]) -> set[str] | None:
    """Of names from the folder (with /; files or folders), those a delete loses nothing of that a program
    cannot make again (review 114): the rules of the folder's last save ignore each whole (the Owner's own
    ignore file for the computer, `info/exclude`, and the `.gitignore` files as saved, never as they are
    now), nothing in it is in the last save, and no file in it is on the secrets list (`SECRETS`).

    Git answers, by those rules alone. None when the folder has no history of its own (the caller has
    `versions.DEPENDENCIES`); nothing when git cannot answer: then each is judged as any file."""
    try:
        whole = _folder(folder)
        if not _kept(whole, hidden=True):
            return None
    except ValueError:
        return None
    wanted = [name for name in dict.fromkeys(name.replace("\\", "/").strip("/") for name in names)
              if name and not any(part in ("", ".", "..") for part in name.split("/"))]
    if not wanted:
        return set()

    def git(*args: str, **more):
        return _run(whole, *args, **more)

    try:
        head = _text(git("rev-parse", "--verify", "-q", "HEAD^{commit}", check=False)).strip() or None
        exclude = os.path.join(whole, _text(git("rev-parse", "--git-path", "info/exclude")).strip())
        try:
            with open(exclude, "rb") as opened:
                excluded = opened.read(1 << 20).decode("utf-8", "replace")
        except OSError:
            excluded = ""
        rules = "\n".join([_global_rules(git), excluded, *(_saved_rules(git, head) if head else []), ""])
        made, path = tempfile.mkstemp(prefix="joyfillia-rules-", suffix=".txt")
        try:
            with os.fdopen(made, "w", encoding="utf-8") as opened:
                opened.write(rules)
            listed: set[str] = set()
            folders_named = [name for name in wanted if os.path.isdir(os.path.join(whole, *name.split("/")))
                             and not os.path.islink(os.path.join(whole, *name.split("/")))]
            files_named = [name for name in wanted if name not in folders_named]
            # A folder is asked with `--directory`, so a whole ignored one is one answer; a file without it:
            # given a lone file deep in an ignored folder, `--directory` makes git's own listing fail (review 117).
            for given, collapse in ((folders_named, ["--directory"]), (files_named, [])):
                for batch in _batches(given):
                    listed |= set(_names(git("ls-files", "-z", "-o", "-i", *collapse, f"--exclude-from={path}",
                                             "--", *batch)))
        finally:
            os.remove(path)
        folders = tuple(name for name in listed if name.endswith("/"))
        found = {name for name in wanted if name in listed or name + "/" in listed
                 or any((name + "/").startswith(inside) for inside in folders)}
        found = {name for name in found if not holds_secrets(name)}
        if head and found:
            for batch in _batches(sorted(found)):  # anything in the last save is not made again by a program
                for saved in _names(git("ls-tree", "-r", "-z", "--name-only", "--full-tree", "HEAD", "--", *batch)):
                    found = {name for name in found if not (saved == name or saved.startswith(name + "/"))}
        if found:
            patterns = [f":(glob,icase){_glob_escaped(name)}/**/{secret}" for name in sorted(found)
                        for secret in SECRETS]
            for batch in _batches(patterns):
                for secret in _names(git("ls-files", "-z", "-o", "--", *batch, patterns=True)):
                    found = {name for name in found if not secret.startswith(name + "/")}
        return found
    except (ValueError, OSError):
        return set()


def _innermost(whole: str, name: str) -> tuple[str, str]:
    """The history a file of the folder belongs to, and its name there: the innermost nested history in a
    folder above it (`_nested_history`), reached without a link that leads outside; else the folder's own."""
    parts = name.split("/")
    common: list[str] = []

    def git(*args: str):
        return _run(whole, *args)

    for cut in range(len(parts) - 1, 0, -1):
        inner = "/".join(parts[:cut])
        try:
            if (os.path.lexists(os.path.join(whole, *parts[:cut], ".git")) and not leads_outside(whole, inner)
                    and _nested_history(whole, inner, git, common)):
                return os.path.join(whole, *parts[:cut]), "/".join(parts[cut:])
        except (OSError, ValueError):
            continue
    return whole, name


def _by_history(folder: str, files: list[tuple[str, str]], saved: str) -> set[str]:
    """`_holds`, each file asked of the history it belongs to (`_innermost`)."""
    try:
        whole = _folder(folder)
    except Exception:
        return set()
    groups: dict[str, list[tuple[str, str, str]]] = {}
    for name, path in files:
        inner, there = _innermost(whole, name.replace("\\", "/"))
        groups.setdefault(inner, []).append((name, there, path))
    found: set[str] = set()
    for inner, members in groups.items():
        held = _holds(inner, [(there, path) for _, there, path in members], saved)
        if saved == UNSAVED:
            held |= _held_earlier(inner, [(there, path) for _, there, path in members if there not in held])
        found |= {name for name, there, _ in members if there in held}
    return found


def _held_earlier(folder: str, files: list[tuple[str, str]]) -> set[str]:
    """Of (name, whole path), those whose bytes now are one of the versions an older hidden save holds."""
    if not files:
        return set()
    try:
        whole = _folder(folder)
        if not _kept(whole, hidden=True):
            return set()
        versions = _chain_versions(whole, [name for name, _ in files])
    except Exception:
        return set()
    found: set[str] = set()
    for name, path in files:
        for _, _, mode, blob in versions.get(name, []):
            try:
                if same_as_saved(path, mode, blob):
                    found.add(name)
                    break
            except OSError:
                break
    return found


@one_call()
def saved_holds(folder: str, files: list[tuple[str, str]]) -> set[str]:
    """Of (name from the folder with /, whole path), those whose file is in the last save, unchanged; a file
    in a nested history, in that one's last save."""
    return _by_history(folder, files, "HEAD")


@one_call()
def unsaved_holds(folder: str, files: list[tuple[str, str]]) -> set[str]:
    """Of (name from the folder with /, whole path), those whose file is in the last hidden save
    (`keep_unsaved`) with exactly the bytes it has now; a file in a nested history, in that one's own."""
    return _by_history(folder, files, UNSAVED)


_NOT_HELD = "The hidden saves do not hold that file."
_IN_THE_WAY = "The file there now cannot be kept first. Move or rename it, then bring this back."
_LONGEST_NAMES = 8000
"""Letters of names given to one call of git on its command line (Windows refuses one over 32 767)."""
_FILE_MODES = ("100644", "100755", "120000")


def _file_name(path: object) -> str:
    """A file's name from the folder, with /; LookupError when it is not a plain name inside it."""
    name = path.replace("\\", "/").strip("/") if isinstance(path, str) else ""
    parts = name.split("/")
    if (not name or os.path.isabs(name) or re.match(r"^[A-Za-z]:", name) or any(part in ("", ".", "..") for part in parts)
            or any(ord(letter) < 32 for letter in name)):
        raise LookupError(_NOT_HELD)
    return name


def _chain_versions(whole: str, names: list[str]) -> dict[str, list[tuple[str, int, str, str]]]:
    """For each name, the versions the chain of hidden saves holds (all that thinning keeps): (the save, its
    time in seconds, mode, blob), newest first, one per change. A save in which the file was gone is not one."""
    found: dict[str, list[tuple[str, int, str, str]]] = {name: [] for name in names}
    if not names or _run(whole, "rev-parse", "--verify", "-q", f"{UNSAVED}^{{commit}}", check=False).returncode:
        return found
    # `log` reads no names from its input; after `--` and literal, a name is only a name.
    printed = "".join(_run(
        whole, "-c", "log.follow=false", "log", "--first-parent", "--root",
        "--no-renames", "--no-abbrev", "--no-ext-diff", "--no-textconv", "--raw", "-z", "--format=%x01%H %ct",
        UNSAVED, "--", *batch, slow=True).stdout.decode("utf-8", "surrogateescape") for batch in _batches(names))
    for record in printed.split("\x01")[1:]:
        header, _, changes = record.partition("\0")
        save, _, seconds = header.partition(" ")
        fields = changes.lstrip("\n").split("\0")
        for at in range(0, len(fields) - 1, 2):
            info = fields[at].lstrip(":").split()
            name = fields[at + 1]
            if len(info) == 5 and name in found and info[4] != "D" and _AN_ID.fullmatch(save):
                found[name].append((save, int(seconds or 0), info[1], info[3]))
    return found


@one_call()
def unsaved_versions(folder: object, path: object) -> list[dict]:
    """The versions of one file the hidden saves hold, newest first: the save that holds it (`save`, for
    `bring_back_unsaved` and `read_unsaved`), when (`at`, UTC, ISO 8601) and its size in bytes. A file of a nested history, from
    that one's own. [] when none holds it."""
    whole = _with_hidden_saves(folder)
    name = _file_name(path)
    inner, there = _innermost(whole, name)
    if inner != whole:
        return unsaved_versions(inner, there)
    versions = [entry for entry in _chain_versions(whole, [name])[name] if entry[2] in _FILE_MODES]
    if not versions:
        return []
    sizes = _text(_run(whole, "cat-file", "--batch-check=%(objectsize)",
                       feed=b"".join(blob.encode() + b"\n" for _, _, _, blob in versions))).split()
    return [{"save": save, "at": datetime.fromtimestamp(seconds, UTC).isoformat(), "size": int(size)}
            for (save, seconds, _, _), size in zip(versions, sizes, strict=True)]


def _with_hidden_saves(folder: object) -> str:
    """The folder, refused in words when the hidden save does not keep its history (`HIDDEN_SAVE_UNSAFE`)."""
    whole = _folder(folder)
    if not _kept(whole, hidden=True):
        raise ValueError("This folder has no history yet.")
    return whole


def _chosen(whole: str, name: str, version: object) -> tuple[str, str, str]:
    """(save, mode, blob) of the newest version the hidden saves hold of `name`, or of the save `version`."""
    versions = [entry for entry in _chain_versions(whole, [name])[name] if entry[2] in _FILE_MODES]
    chosen = versions[:1] if version is None else [entry for entry in versions if entry[0] == version]
    if not chosen or not _AN_ID.fullmatch(chosen[0][3]):
        raise LookupError(_NOT_HELD)
    return chosen[0][0], chosen[0][2], chosen[0][3]


@one_call()
def read_unsaved(folder: object, path: object, version: object = None) -> bytes:
    """What one file held in the hidden saves, as bringing it back would write it, without writing anything:
    the newest version, or the one of the save `version` (`unsaved_versions`). LookupError when none holds it."""
    whole = _with_hidden_saves(folder)
    name = _file_name(path)
    inner, there = _innermost(whole, name)
    if inner != whole:
        return read_unsaved(inner, there, version)
    _, _, blob = _chosen(whole, name, version)
    # As `restore` writes it with the same settings: the bytes held, no attribute or filter applied
    # (`_HIDDEN_SAVE_SETTINGS`); the name is one word given whole.
    return _run(whole, *_HIDDEN_SAVE_SETTINGS, "cat-file", "--filters", f"--path={name}", blob, slow=True).stdout


def _keep_present(whole: str, name: str) -> None:
    """A hidden save of the file as it is now, after the last one, before bringing back writes over it: so
    bringing back loses nothing. Refused in words when what is there cannot be kept."""
    path = os.path.join(whole, *name.split("/"))
    if os.path.isdir(path) and not os.path.islink(path):
        raise ValueError("A folder of that name is in the folder now. Move or rename it first, then bring this back.")
    if holds_secrets(name) or (not os.path.islink(path) and os.path.getsize(path) > UNSAVED_LARGEST):
        raise ValueError(_IN_THE_WAY)

    def git(*args: str, **more):
        return _run(whole, *_HIDDEN_SAVE_SETTINGS, *args, **more)

    if os.path.islink(path):
        mode = "120000"
        blob = _text(git("hash-object", "-w", "--stdin", feed=os.readlink(path).encode("utf-8", "surrogateescape")))
    else:
        mode = "100755" if os.name != "nt" and os.access(path, os.X_OK) else "100644"
        blob = _text(git("hash-object", "-w", "--stdin-paths", feed=name.encode("utf-8", "surrogateescape") + b"\n"))
    blob = blob.strip()
    if not _AN_ID.fullmatch(blob):
        raise ValueError(_TRY_AGAIN)
    last = _text(git("rev-parse", "--verify", "-q", f"{UNSAVED}^{{commit}}", check=False)).strip() or None
    made, index = tempfile.mkstemp(prefix="joyfillia-index-")
    os.close(made)
    os.remove(index)  # git makes it
    try:
        if last:
            git("read-tree", f"{last}^{{tree}}", index=index)
        git("update-index", "--add", "-z", "--index-info", index=index,
            feed=f"{mode} {blob}\t".encode() + name.encode("utf-8", "surrogateescape") + b"\0")
        _commit(git, index, last, None)  # a tree of its own: nothing known of it
    finally:
        for leftover in (index, index + ".lock"):
            if os.path.exists(leftover):
                os.remove(leftover)


@one_call()
def bring_back_unsaved(folder: object, path: object, version: object = None) -> dict:
    """Bring one file back from the hidden saves into the folder, where it was: the newest version they hold,
    or the one of the save `version` (from `unsaved_versions`). When a file of that name is there with other
    bytes (an edit `git restore .` or `git reset --hard` undid), what is there is kept first in a hidden save
    of its own, so nothing is lost. ValueError when it already holds exactly that version, or the way to it
    leads outside the folder through a link; LookupError when no hidden save holds it (or not that save). A
    file of a nested history comes back from that one's own."""
    whole = _with_hidden_saves(folder)
    name = _file_name(path)
    parts = name.split("/")
    inner, there = _innermost(whole, name)
    if inner != whole:
        bring_back_unsaved(inner, there, version)
        return {"brought_back": name}
    save, mode, blob = _chosen(whole, name, version)
    if leads_outside(whole, name):
        raise ValueError("The way to that file leads outside the folder through a link, so it is not brought back.")
    if os.path.lexists(os.path.join(whole, *parts)):
        try:
            unchanged = same_as_saved(os.path.join(whole, *parts), mode, blob)
        except OSError:
            raise ValueError(_IN_THE_WAY) from None  # nobody may read it: it cannot be kept first
        if unchanged:
            raise ValueError("That file is in the folder now, exactly as it was then.")
        _keep_present(whole, name)
    _run(whole, *_HIDDEN_SAVE_SETTINGS, "restore", f"--source={save}", "--worktree", "--pathspec-from-file=-",
         "--pathspec-file-nul", feed=_nul([name]), slow=True)
    return {"brought_back": name}
