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

import fnmatch
import hashlib
import json
import os
import re
import signal
import subprocess
import tempfile
import time
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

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
_UNDONE_LINE = "Kept by Joyfillia before Undo all"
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

UNSAFE_SETTINGS = (
    "filter.*", "*.textconv", "*.command", "*.cmd", "include.path", "includeif.*", "core.fsmonitor",
    "core.sshcommand", "core.askpass", "core.gitproxy", "core.worktree", "core.alternaterefscommand",
    "credential.*", "gpg.program", "gpg.*.program", "core.hookspath", "core.editor", "core.pager",
    "sequence.editor", "diff.external", "merge.*.driver", "remote.*.uploadpack", "remote.*.receivepack",
    "core.attributesfile",
)
"""Settings of a folder's own history that can start a program or pull in another file. Anyone who
can change a file in the folder can write them, an Agent included, so a folder that has one is
refused. Matched without regard to capitals; `*` stands for any part of a name. The Owner's own
settings for the whole computer are trusted and not looked at."""
_UNSAFE = "This folder's history has settings that could start a program. Joyfillia will not use it until they are removed."

_TRY_AGAIN = "The folder's history could not be read or changed. Try again in a moment."
_no_hooks: str | None = None


def _empty_hooks_folder() -> str:
    """An empty folder of Joyfillia's own, given to git as the place of its hooks, so none runs."""
    global _no_hooks
    if _no_hooks is None or not os.path.isdir(_no_hooks) or os.listdir(_no_hooks):
        _no_hooks = tempfile.mkdtemp(prefix="joyfillia-no-hooks-")
    return _no_hooks


def _careful() -> list[str]:
    """Settings for every call that keep git from starting any program the folder's history names."""
    return [
        "-c", "core.quotepath=off",
        "-c", "core.fsmonitor=false",
        "-c", f"core.hooksPath={_empty_hooks_folder()}",
        "-c", "core.sshCommand=false",
        "-c", "core.editor=true",
        "-c", "core.pager=cat",
        "-c", "diff.external=",
    ]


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


def _run(
    folder: str, *args: str, slow: bool = False, index: str | None = None, check: bool = True,
    timeout: float | None = None, ending: float | None = None, feed: bytes | None = None,
    patterns: bool = False, dated: str | None = None,
):
    """git on `folder`. Refused in words when the program is missing, too slow, or fails. `timeout`, in
    seconds, when it must answer sooner than usual; `ending`, when ending it may take less time than
    usual (`_start_and_wait`); `feed`, what it reads (`--pathspec-from-file=-`). `patterns`: the names
    given are Joyfillia's own patterns (`SECRETS`), never a file's name. `dated`: the time a commit is
    given (`@seconds +0000`)."""
    environment = {key: value for key, value in os.environ.items() if key not in _ELSEWHERE and key not in _PATTERNS}
    environment["GIT_TERMINAL_PROMPT"] = "0"  # nothing waits for a password nobody can type
    if index is not None:
        environment["GIT_INDEX_FILE"] = index
    if dated is not None:
        environment["GIT_AUTHOR_DATE"] = environment["GIT_COMMITTER_DATE"] = dated
    try:
        done = _start_and_wait(
            [_PROGRAM, *([] if patterns else ["--literal-pathspecs"]), "-C", folder, *_careful(), *args], environment,
            timeout or (_SLOW if slow else _QUICK), **({} if ending is None else {"ending": ending}),
            **({} if feed is None else {"feed": feed}),
        )
    except FileNotFoundError:
        raise ValueError(
            "The program that keeps a folder's history (git) is not on this computer. Install it, then try again."
        ) from None
    except subprocess.TimeoutExpired:
        raise ValueError("The folder's history took too long to answer. Nothing more was done; try again.") from None
    if check and done.returncode != 0:
        if b"index.lock" in done.stderr:
            raise ValueError("Something else is changing this folder's history right now. Try again in a moment.")
        raise ValueError(_TRY_AGAIN)
    return done


def _text(done) -> str:
    return done.stdout.decode("utf-8", errors="replace")


def _folder(folder: object) -> str:
    """The whole path of the folder. Refused in words when it is not a folder."""
    if not isinstance(folder, str) or not folder.strip() or not Path(folder).is_dir():
        raise ValueError("This Workspace has no folder to look in.")
    return str(Path(folder).resolve())


def _kept(folder: str, timeout: float | None = None) -> bool:
    """Whether the folder's history is kept, by the folder itself. Refused when it is part of a larger one."""
    done = _run(folder, "rev-parse", "--show-toplevel", check=False, timeout=timeout)
    if done.returncode != 0:
        if b"safe.directory" in done.stderr:
            raise ValueError("This folder belongs to another person on this computer, so its history cannot be kept from here.")
        return False
    top = _text(done).strip()
    if not top or not os.path.samefile(top, folder):
        raise ValueError(
            "This folder is part of a larger history, kept for a folder around it. "
            "Joyfillia only keeps the history of a Workspace's own folder."
        )
    _refuse_unsafe_settings(folder, timeout)
    return True


def _own_settings(folder: str, scope: str, timeout: float | None = None) -> list[tuple[str, str]]:
    """The settings written in the folder's own history, read as text: nothing they name is run, and a
    file they include is not read."""
    done = _run(folder, "config", scope, "--list", "--null", check=False, timeout=timeout)
    if done.returncode != 0:
        raise ValueError(_TRY_AGAIN)
    found = []
    for entry in _text(done).split("\0"):
        if entry:
            key, _, value = entry.partition("\n")
            found.append((key.lower(), value))
    return found


def _refuse_unsafe_settings(folder: str, timeout: float | None = None) -> None:
    """Refused in words when the folder's own history has a setting that can start a program."""
    settings = _own_settings(folder, "--local", timeout)
    if ("extensions.worktreeconfig", "true") in settings:
        settings += _own_settings(folder, "--worktree", timeout)
    for key, _ in settings:
        if any(fnmatch.fnmatchcase(key, unsafe) for unsafe in UNSAFE_SETTINGS):
            raise ValueError(_UNSAFE)


def _with_history(folder: object) -> str:
    """The folder, refused in words when its history is not kept."""
    whole = _folder(folder)
    if not _kept(whole):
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


def _changes(folder: str) -> list[dict]:
    listed = _text(_run(folder, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."))
    parts = listed.split("\0")
    found: list[dict] = []
    at = 0
    while at < len(parts):
        entry = parts[at]
        at += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if "R" in code or "C" in code:
            found.append({"path": path, "kind": "renamed", "was": parts[at] if at < len(parts) else ""})
            at += 1
        elif code == "??" or "A" in code:
            found.append({"path": path, "kind": "new"})
        elif "D" in code:
            found.append({"path": path, "kind": "removed"})
        else:
            found.append({"path": path, "kind": "changed"})
    return found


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


def _refuse_links_outside(folder: str) -> None:
    """Refused in words, naming it, when a change in the folder lies through a link or junction that
    leads outside: git would read the files out there into the history."""
    for change in _changes(folder):
        for path in (change["path"], change.get("was", "")):
            found = leads_outside(folder, path) if path else None
            if found:
                raise ValueError(f"This folder holds a link that leads outside it: {found}. Remove the link, then save again.")


_PLAIN_NAME = re.compile(r"[^\\/:*?\"<>|\[\]!#\x00-\x1f]+")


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
    if os.path.isdir(own) and not os.path.islink(own) and not os.path.isjunction(own):
        exclude = os.path.join(own, "info", "exclude")
    elif os.path.isfile(own):
        # A copy's history lives elsewhere; git says where its list is (shared by all its copies).
        if not _kept(whole):
            return False
        exclude = os.path.join(whole, _text(_run(whole, "rev-parse", "--git-path", "info/exclude")).strip())
    else:
        return False
    if os.path.islink(exclude) or os.path.isjunction(os.path.dirname(exclude)) or os.path.islink(os.path.dirname(exclude)):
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


def ensure_history(folder: object, kept_out: tuple[str, ...] | list[str] = ()) -> bool:
    """Give the folder a history if it has none: start one, then a first save of what is there.
    Returns whether the first save was made now. A folder whose history is already kept is left alone.
    The folders named in `kept_out` are kept out of the history before anything is saved."""
    whole = _folder(folder)
    if not _kept(whole):
        _run(whole, "init", "-q")
    for name in kept_out:
        keep_out(whole, name)
    if _has_a_save(whole):
        return False
    _refuse_links_outside(whole)
    _run(whole, "add", "-A", "--", ".", slow=True)
    _run(whole, *_identity(whole), "commit", "-q", "--no-verify", "--allow-empty", "-m", FIRST_LINE, slow=True)
    return True


def changes(folder: object) -> dict:
    """Each file changed, new or removed since the last save. A folder with no history has none,
    and is not given one."""
    whole = _folder(folder)
    if not _kept(whole):
        return {"history": False, "changes": []}
    return {"history": True, "changes": _changes(whole)}


def save(folder: object, line: object) -> dict:
    """Keep every change in the folder as one save, with the line that says what it is about."""
    if not isinstance(line, str) or not " ".join(line.split()):
        raise ValueError("Say in a line what this save is about.")
    line = " ".join(line.split())
    if len(line) > LONGEST_LINE:
        raise ValueError(f"The line of a save is at most {LONGEST_LINE} letters.")
    whole = _with_history(folder)
    _refuse_links_outside(whole)
    _run(whole, "add", "-A", "--", ".", slow=True)
    if _run(whole, "diff", "--no-ext-diff", "--cached", "--quiet", check=False).returncode == 0:
        raise ValueError("Nothing has changed since the last save.")
    _run(whole, *_identity(whole), "commit", "-q", "--no-verify", "-m", line, slow=True)
    return _saves(whole, 1)["saves"][0]


def undo_all(folder: object) -> dict:
    """Bring the folder back to the last save, new files included. What is taken away is first kept as
    a hidden save, not in the list of saves, which `bring_back` brings back. Files git is told to
    ignore are neither kept nor removed. Nothing changed: nothing is done."""
    whole = _with_history(folder)
    if not _changes(whole):
        return {"kept": None}
    _refuse_links_outside(whole)
    with tempfile.TemporaryDirectory(prefix="joyfillia-undo-") as scratch:
        index = os.path.join(scratch, "index")  # the folder's own list of staged files is not touched
        _run(whole, "read-tree", "HEAD", index=index)
        _run(whole, "add", "-A", "--", ".", index=index, slow=True)
        tree = _text(_run(whole, "write-tree", index=index)).strip()
    kept = _text(_run(whole, *_identity(whole), "commit-tree", tree, "-p", "HEAD", "-m", _UNDONE_LINE)).strip()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    _run(whole, "update-ref", f"{_UNDONE}{stamp}", kept)
    _run(whole, "reset", "-q", "--hard", "HEAD", slow=True)
    _run(whole, "clean", "-q", "-f", "-d", "--", ".", slow=True)
    return {"kept": kept}


def bring_back(folder: object, kept: object) -> dict:
    """Bring back what one Undo all took away. Refused while the folder has changes, so nothing is mixed."""
    whole = _with_history(folder)
    if not isinstance(kept, str) or not _AN_ID.fullmatch(kept):
        raise LookupError("That is not something Undo all kept.")
    listed = _text(_run(whole, "for-each-ref", "--format=%(objectname) %(refname)", _UNDONE))
    named = [line.split(" ", 1)[1] for line in listed.splitlines() if line.split(" ", 1)[0] == kept]
    if not named:
        raise LookupError("That is not something Undo all kept.")
    if _changes(whole):
        raise ValueError("Save or undo what changed first, then bring this back.")
    _run(whole, "restore", f"--source={kept}", "--worktree", "--", ".", slow=True)
    for ref in named:
        _run(whole, "update-ref", "-d", ref)
    return {"brought_back": kept}


def _saves(folder: str, most: int) -> dict:
    online = bool(_text(_run(folder, "remote")).strip())
    if not _has_a_save(folder):
        return {"history": True, "online": online, "saves": []}
    listed = _text(_run(folder, "log", f"--max-count={most}", "-z", f"--format=%H{_FIELD}%an{_FIELD}%cI{_FIELD}%s", "HEAD"))
    only_here: set[str] | None = None
    if online:
        only_here = set(_text(_run(folder, "rev-list", f"--max-count={most}", "HEAD", "--not", "--remotes")).split())
    found = []
    for record in listed.split("\0"):
        if not record.strip():
            continue
        identity, by, at, line = record.split(_FIELD, 3)
        found.append({
            "id": identity, "line": line, "by": by, "at": at,
            "shared": only_here is not None and identity not in only_here,
        })
    return {"history": True, "online": online, "saves": found}


def saves(folder: object, most: object = 50) -> dict:
    """The saves, newest first: each with its line, who made it, when, and whether it is only on this
    computer or also on the folder's online copy. `online` says whether there is an online copy."""
    if isinstance(most, bool) or not isinstance(most, int) or not 1 <= most <= MOST_SAVES:
        raise ValueError(f"Ask for between 1 and {MOST_SAVES} saves.")
    whole = _folder(folder)
    if not _kept(whole):
        return {"history": False, "online": False, "saves": []}
    return _saves(whole, most)


# ── the wall: a hidden save before an Agent's terminal step (ledger, 24 November 2026) ──

UNSAVED = "refs/joyfillia/unsaved"
"""The hidden saves of a folder's unsaved work: a chain of commits no branch shows, each the folder as it
was before one of an Agent's terminal steps, its parent the one before."""
UNSAVED_LINE = "Kept by Joyfillia before an Agent's command"
UNSAVED_SECONDS = 5
"""Seconds of the clock one hidden save may take, every call to git together. When they run out first,
the step is asked about (the guard)."""
UNSAVED_KEPT = 50
"""The newest hidden saves always kept."""
UNSAVED_DAYS = 14
"""Of the older hidden saves, the newest of each day is kept for this many days."""
_THIN_AT = 100
"""The chain is thinned when it is longer than this, so the work is done once in many steps."""
_FIRST = 2000
"""When more files than this changed, the folders with the fewest changed files are kept first, in a call
of their own, so a big new folder that runs out the time does not keep the others out."""
_LAST_STEPS = 1.0
"""Seconds of `UNSAVED_SECONDS` kept for writing the hidden save once its files are in."""
_STALE = 60
"""Seconds after which a lock on the hidden save's own index is left over, not another step's."""

SECRETS = (".env", ".env.*", ".envrc", ".npmrc", ".netrc", ".pypirc", ".git-credentials", "*.pem", "*.key", "*.pfx",
           "*.p12", "*.ppk", "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "*.kdbx", "credentials*",
           "creds*.json", "service-account*.json")
"""Names of files that hold secrets, matched without regard to capitals at any depth. A hidden save, and
the versions the wall keeps of a folder with no history (`versions.py`), never hold such a file: a copy
would be one more place the secret lies. Cost: such a file deleted by a command cannot be brought back."""


@dataclass(frozen=True)
class Unsaved:
    """What one hidden save did."""

    kept: str | None  # the hidden save that holds the folder now: made now, or the last when nothing changed
    whole: bool       # every unsaved file is in it; False when time ran out first, or another step held it
    left_out: int = 0  # files that hold secrets, not kept (`SECRETS`)


class _OutOfTime(Exception):
    pass


def holds_secrets(name: str) -> bool:
    """Whether a file's name says it holds secrets (`SECRETS`)."""
    name = name.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].lower()
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in SECRETS)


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


def _saved_rules(git, saved: str) -> list[str]:
    """Every ignore rule of the save `saved`, as one list read from the top, later lines first in weight."""
    listed = _text(git("ls-tree", "-r", "-z", "--full-tree", saved))
    files = []
    for entry in listed.split("\0"):
        info, tab, name = entry.partition("\t")
        parts = info.split()
        if tab and len(parts) == 3 and parts[1] == "blob" and name.rsplit("/", 1)[-1] == ".gitignore":
            files.append((name.count("/"), name, parts[2]))
    files.sort()
    if not files:
        return []
    printed = git("cat-file", "--batch", feed=b"".join(blob.encode() + b"\n" for _, _, blob in files)).stdout
    lines: list[str] = []
    at = 0
    for _, name, _ in files:
        header_end = printed.index(b"\n", at)
        size = int(printed[at:header_end].split()[2])
        body = printed[header_end + 1: header_end + 1 + size]
        at = header_end + 1 + size + 1
        lines += _anchored(body.decode("utf-8", "replace"), name.rpartition("/")[0])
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


def keep_unsaved(folder: object, place: str | os.PathLike, *, now: datetime | None = None) -> Unsaved | None:
    """Keep the folder as it is, unsaved work included, in a hidden save (`UNSAVED`), before an Agent's
    terminal step: git's own `add -A` into an index of Joyfillia's own in `place` (the data folder, never
    the folder's own index), `write-tree`, then a commit whose parent is the last hidden save. Git's record
    of sizes and times makes an unchanged file cost nothing. Left out: what git ignores, as from Save, and
    files that hold secrets (`SECRETS`), counted. A rule to ignore that is not in the folder's last save
    hides nothing: what only such rules hide is added all the same. At most `UNSAVED_SECONDS` in all.

    None when the folder has no history kept by itself, or one this module will not use: the versions
    cover it (`versions.keep_unsaved`). Raises ValueError when git fails."""
    deadline = time.monotonic() + UNSAVED_SECONDS
    whole = _folder(folder)
    place = os.fspath(place)

    def git(*args: str, reserve: float = 0.0, **more):
        remaining = deadline - reserve - time.monotonic()
        if remaining <= 0:
            raise _OutOfTime
        try:
            return _run(whole, *args, timeout=remaining, ending=1, **more)
        except ValueError:
            if time.monotonic() >= deadline - reserve:
                raise _OutOfTime from None
            raise

    try:
        if not _kept(whole, timeout=max(deadline - time.monotonic(), 0.001)):
            return None
    except ValueError:
        if time.monotonic() >= deadline:
            return Unsaved(None, False)
        return None
    os.makedirs(place, exist_ok=True)
    index = os.path.join(place, "index")
    if os.path.exists(index + ".lock"):
        if time.time() - os.path.getmtime(index + ".lock") < _STALE:
            return Unsaved(None, False)  # another step is keeping this folder right now
        os.remove(index + ".lock")
    state = _state(place)
    if state.get("folder") != whole:
        state = {"folder": whole}
        for name in ("index", "rules"):
            if os.path.exists(os.path.join(place, name)):
                os.remove(os.path.join(place, name))
    last = head = None
    complete, left_out, kept = False, 0, None
    try:
        last = _text(git("rev-parse", "--verify", "-q", f"{UNSAVED}^{{commit}}", check=False)).strip() or None
        head = _text(git("rev-parse", "--verify", "-q", "HEAD^{commit}", check=False)).strip() or None
        adding = _LAST_STEPS
        if not os.path.exists(index) and (last or head):
            git("read-tree", f"{last or head}^{{tree}}", index=index, reserve=adding)
        if head and state.get("head") != head:
            # A file saved on purpose although git ignores it is followed, as the folder's own index follows it.
            missing = set(_names(git("ls-tree", "-r", "-z", "--name-only", "--full-tree", "HEAD", reserve=adding)))
            missing -= set(_names(git("ls-files", "-z", index=index, reserve=adding)))
            missing = {name for name in missing if not holds_secrets(name) and os.path.lexists(os.path.join(whole, name))}
            if missing:
                git("add", "-A", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", index=index,
                    feed=_nul(sorted(missing)), reserve=adding)
        secrets = set(_names(git("ls-files", "-z", "-o", "-m", "--exclude-standard", "--", *_secret_patterns(""),
                                 index=index, patterns=True, reserve=adding)))
        left_out = len(secrets)
        changed = _names(git("ls-files", "-z", "-o", "-m", "--exclude-standard", "--", ".",
                             *_secret_patterns("exclude,"), index=index, patterns=True, reserve=adding))
        if len(changed) > _FIRST:
            git("add", "-A", "--pathspec-from-file=-", "--pathspec-file-nul", index=index,
                feed=_nul(_first_files(changed)), reserve=adding)
        git("add", "-A", "--", ".", *_secret_patterns("exclude,"), index=index, patterns=True, reserve=adding)
        baseline = head or last
        if baseline:
            exclude = os.path.join(whole, _text(git("rev-parse", "--git-path", "info/exclude", reserve=adding)).strip())
            try:
                with open(exclude, "rb") as opened:
                    excluded = opened.read(1 << 20).decode("utf-8", "replace")
            except OSError:
                excluded = ""
            if state.get("head") == head and isinstance(state.get("exclude"), str):
                excluded = state["exclude"]  # as it was when the folder was last saved, or first seen after
            state["exclude"] = excluded
            trusted = _global_rules(git)
            made_of = hashlib.sha256("\0".join((baseline, excluded, trusted)).encode("utf-8", "replace")).hexdigest()
            if state.get("rules") != made_of or not os.path.exists(os.path.join(place, "rules")):
                _write(place, "rules", "\n".join([trusted, excluded, *_saved_rules(git, baseline), ""]))
                state["rules"] = made_of
            by_saved_rules = f"--exclude-from={os.path.join(place, 'rules')}"
            secrets |= set(_names(git("ls-files", "-z", "-o", "-m", by_saved_rules, "--", *_secret_patterns(""),
                                      index=index, patterns=True, reserve=adding)))
            left_out = len(secrets)
            hidden = _names(git("ls-files", "-z", "-o", by_saved_rules, "--", ".", *_secret_patterns("exclude,"),
                                index=index, patterns=True, reserve=adding))
            if hidden:
                git("add", "-A", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", index=index,
                    feed=_nul(hidden), reserve=adding)
        complete = True
    except _OutOfTime:
        if os.path.exists(index + ".lock"):
            os.remove(index + ".lock")  # left by the call that was ended
    try:
        if not os.path.exists(index):
            return Unsaved(last, False, left_out)
        tree = _text(git("write-tree", index=index)).strip()
        if last and _text(git("rev-parse", f"{last}^{{tree}}")).strip() == tree:
            kept = last
        else:
            dated = None if now is None else f"@{int(now.timestamp())} +0000"
            kept = _text(git("-c", f"user.name={_NAME}", "-c", f"user.email={_EMAIL}", "commit-tree", tree,
                             *(["-p", last] if last else []), "-m", UNSAVED_LINE, dated=dated)).strip()
            git("update-ref", UNSAVED, kept, last or "")
    except _OutOfTime:
        return Unsaved(last, False, left_out)
    if complete:
        state["head"] = head
        _write(place, "state.json", json.dumps(state))
        try:
            _thin(git, now or datetime.now(UTC))
        except (_OutOfTime, ValueError):
            pass  # thinned at a later step
    return Unsaved(kept, complete, left_out)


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
        parent = _text(git("-c", f"user.name={_NAME}", "-c", f"user.email={_EMAIL}", "commit-tree", tree,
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
        if not _kept(whole) or _run(whole, "rev-parse", "--verify", "-q", f"{saved}^{{commit}}", check=False).returncode:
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


def saved_holds(folder: str, files: list[tuple[str, str]]) -> set[str]:
    """Of (name from the folder with /, whole path), those whose file is in the last save, unchanged."""
    return _holds(folder, files, "HEAD")


def unsaved_holds(folder: str, files: list[tuple[str, str]]) -> set[str]:
    """Of (name from the folder with /, whole path), those whose file is in the last hidden save
    (`keep_unsaved`) with exactly the bytes it has now."""
    return _holds(folder, files, UNSAVED)


def bring_back_unsaved(folder: object, path: object) -> dict:
    """Bring one file back from the last hidden save into the folder, where it was. Refused when a file of
    that name is there now, so nothing is overwritten; LookupError when the hidden save does not hold it."""
    whole = _with_history(folder)
    name = path.replace("\\", "/").strip("/") if isinstance(path, str) else ""
    parts = name.split("/")
    if (not name or os.path.isabs(name) or re.match(r"^[A-Za-z]:", name) or any(part in ("", ".", "..") for part in parts)
            or any(ord(letter) < 32 for letter in name)):
        raise LookupError("The last hidden save does not hold that file.")
    if _run(whole, "rev-parse", "--verify", "-q", f"{UNSAVED}^{{commit}}", check=False).returncode:
        raise LookupError("The last hidden save does not hold that file.")
    found = _text(_run(whole, "cat-file", "--batch-check", feed=f"{UNSAVED}:{name}\n".encode("utf-8", "surrogateescape")))
    if found.split()[1:2] != ["blob"]:
        raise LookupError("The last hidden save does not hold that file.")
    if os.path.lexists(os.path.join(whole, *parts)):
        raise ValueError("A file of that name is in the folder now. Move or rename it first, then bring this back.")
    if leads_outside(whole, name):
        raise ValueError("The way to that file leads outside the folder through a link, so it is not brought back.")
    _run(whole, "restore", f"--source={UNSAVED}", "--worktree", "--pathspec-from-file=-", "--pathspec-file-nul",
         feed=_nul([name]), slow=True)
    return {"brought_back": name}
