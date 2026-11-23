"""The history of a Workspace's folder, for the Owner's own screens: what changed since the last
save, save, undo all (which can itself be undone), and the list of saves.

The history is kept by the `git` program on the computer. It is run with a list of arguments, never
through a shell, always with a time limit, and always on the folder it is given (`-C`). File names
never reach it as arguments: every call names the whole folder (`-- .`), and `--literal-pathspecs`
makes even that a name, not a pattern. What git prints is read, never shown or logged: a refusal is
in Joyfillia's own words.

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
import os
import re
import signal
import subprocess
import tempfile
from datetime import UTC, datetime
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
) -> subprocess.CompletedProcess:
    """Run `command` for at most `limit` seconds. When the limit passes, the whole tree of programs it
    started is ended, and the wait after that has a limit too: `ending` seconds at each step
    (`_ENDING`). Raises subprocess.TimeoutExpired.

    stdin is always empty. Inside the engine's worker, stdin is the engine's control pipe, which a
    thread of the worker is always reading; on Windows a program given that pipe hangs at its start
    (brief 016c)."""
    ending = _ENDING if ending is None else ending
    started = subprocess.Popen(
        command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment, cwd=cwd,
        **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}),
    )
    try:
        stdout, stderr = started.communicate(timeout=limit)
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
    timeout: float | None = None, ending: float | None = None,
):
    """git on `folder`. Refused in words when the program is missing, too slow, or fails. `timeout`, in
    seconds, when it must answer sooner than usual; `ending`, when ending it may take less time than
    usual (`_start_and_wait`)."""
    environment = {key: value for key, value in os.environ.items() if key not in _ELSEWHERE}
    environment["GIT_TERMINAL_PROMPT"] = "0"  # nothing waits for a password nobody can type
    if index is not None:
        environment["GIT_INDEX_FILE"] = index
    try:
        done = _start_and_wait(
            [_PROGRAM, "--literal-pathspecs", "-C", folder, *_careful(), *args], environment, timeout or (_SLOW if slow else _QUICK),
            **({} if ending is None else {"ending": ending}),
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


def _kept(folder: str) -> bool:
    """Whether the folder's history is kept, by the folder itself. Refused when it is part of a larger one."""
    done = _run(folder, "rev-parse", "--show-toplevel", check=False)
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
    _refuse_unsafe_settings(folder)
    return True


def _own_settings(folder: str, scope: str) -> list[tuple[str, str]]:
    """The settings written in the folder's own history, read as text: nothing they name is run, and a
    file they include is not read."""
    done = _run(folder, "config", scope, "--list", "--null", check=False)
    if done.returncode != 0:
        raise ValueError(_TRY_AGAIN)
    found = []
    for entry in _text(done).split("\0"):
        if entry:
            key, _, value = entry.partition("\n")
            found.append((key.lower(), value))
    return found


def _refuse_unsafe_settings(folder: str) -> None:
    """Refused in words when the folder's own history has a setting that can start a program."""
    settings = _own_settings(folder, "--local")
    if ("extensions.worktreeconfig", "true") in settings:
        settings += _own_settings(folder, "--worktree")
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
