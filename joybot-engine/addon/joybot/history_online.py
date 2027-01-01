"""The folder's online copy, for the Owner's own screens: Get the latest, and Share them.

The online copy is the folder's own remote, the one its current branch follows (`branch.<b>.remote`
and `branch.<b>.merge`, written in the folder's own settings). With none, there is no online copy and
nothing here does anything.

Every git call goes through `history._run`, with its careful settings. The folder's own settings are
not trusted (an Agent can write them, at any moment), so they are judged by one function, `_online_folder`, before every
call that reaches the online copy: read once from the files, and a setting that could send the folder somewhere else or
start a program is refused, by name: `url.*.insteadOf`, a helper (`remote.*.vcs`), a mirror, a proxy, any `http.*`, and a
remote with more than one address. The call itself is then given the settings that were judged and never opens the
folder's files of them (`_settled`), so one written after the judging turns nothing and starts nothing. An
address is used only when it is https://, ssh://, git:// or scp-style `user@host:path`: a path,
file:// or a Windows share names a history on this computer or the network, which runs its own hooks.
The network calls add only what they need: no `ext::` or `fd::`, no housekeeping, no sign-in asked for
in a terminal or a window, the Owner's own way of starting ssh (or one that never asks), and a time
limit that ends every program the call started.

What the online copy or git says is read only to tell a failed sign-in from anything else, and is
never shown, logged or kept: it can hold an address with a name and a token in it.

Get the latest fetches the followed branch only, then brings it in the way a copy is merged back
(`history_copies`): worked out without writing, refused while anything is unsaved, nothing written on
a clash, and the folder put back if writing fails part-way. Share them pushes the current branch to
the branch of the same name, on the remote git itself pushes it to (`pushRemote`, `pushDefault`), and
nothing else: no force, no tags, no other branch. Before that, everything that would go is looked at for keys
(`share_look.py`), against what the online copy itself says it has; what is found is asked about, and the saves sent
are the ones looked at, by their id, to the address that was asked and looked at: the folder is judged again right before
the send, and nothing goes when that address, or the branch, is another by then (brief 394).
"""

from __future__ import annotations

import contextlib
import fnmatch
import os
import re
import subprocess
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from . import history as _history
from . import history_copies as _copies
from . import merge_writes as _writes
from . import share_look as _look
from .history import Setting, _changes, _identity, _kept, _run, _text
from .history_copies import one_at_a_time

_ASK, _LOOK, _PRESS = 30, 30, 150
"""Seconds one press of Share may take to ask the online copy what it has, to look at what would go, and in all; the
send has what is left of the last, `history._SLOW` at most. With the seconds that ending a call may take, the press is
answered before the window stops waiting (`LONG_WAIT_MS`, brain/api.ts)."""
JOINED_LINE = "Brought in the latest from the online copy"
"""The line of the save made when getting the latest joins two lines of work."""

_REFUSED = (
    "url.*.insteadof", "url.*.pushinsteadof", "remote.*.vcs", "remote.*.mirror", "remote.*.proxy", "http.*",
)
"""Settings of the folder's own history that could send what is shared, or the Owner's sign-in, to
another place than the online copy the folder names. Matched without regard to capitals."""
_SSH_NEVER_ASKS = "ssh -o BatchMode=yes"
"""ssh, when the Owner has no ssh command of his own: it never asks for a password or about a server."""
_ONLINE_ADDRESS = re.compile(r"(?:https|ssh|git)://(?:[^\s/\\@]+@)?[A-Za-z0-9][^\s/\\@]*(?:/[^\s\\]*)?", re.IGNORECASE | re.ASCII)
_SCP_ADDRESS = re.compile(r"(?:[^\s@/\\:]+@)?[A-Za-z0-9][^\s@/\\:]+:[^\s\\]*")
"""The only kinds of address an online copy may have: https://, ssh://, git:// and scp-style
`user@host:path`. A path, file://, a Windows share, a drive and everything else are refused (ledger,
21 November 2026): a history on this computer runs its own hooks when it is shared to."""
_SIGN_IN_FAILED = re.compile(
    rb"authentication failed|could not read (username|password)|terminal prompts disabled|permission denied|"
    rb"invalid username or password|http basic: access denied|403 forbidden|returned error: 40[13]",
    re.IGNORECASE,
)
_SIGN_IN = "The online copy did not accept your sign-in. Sign in to it with git on this computer, then try again."
_UNREACHABLE = "The online copy could not be reached. Nothing was changed; try again."
_GET_THE_LATEST_FIRST = "The online copy has newer saves. Get the latest first."
_DECLINED = "The online copy declined these saves."
_NOT_ALL_HERE = (
    "This folder holds only the newest of its saves, and the online copy does not have the older ones either, "
    "so it declined these. Nothing was sent."
)
_NOT_ONLINE_YET = "The online copy does not have this branch yet, so there is nothing newer to get."
_UNKNOWN_SERVER = (
    "This computer has not met the online copy's server before. Connect to it once with git on this computer, then try again."
)
_NOT_AN_ONLINE_ADDRESS = (
    "This folder's online copy is at an address Joyfillia does not use. It shares only over https, ssh or git addresses."
)
_MOVED = (
    "The online copy this folder names, or the branch it is on, was changed while Joyfillia was at work. "
    "Nothing was sent and nothing was brought in. Try again."
)
_ONE_ADDRESS = "This folder's online copy must have exactly one address. Joyfillia will not use it until it does."


def _elsewhere(key: str) -> str:
    """The refusal of one of the folder's settings, naming the setting and never its value. A part of
    the name that is itself an address (`url.<address>.insteadOf`) is not shown either."""
    parts = key.split(".")
    if parts[0] in ("url", "http") and len(parts) > 2:
        key = f"{parts[0]}.<address>.{parts[-1]}"
    return (
        f"This folder's history has a setting that could send it somewhere other than its online copy: the setting {key}. "
        "Joyfillia will not use the online copy until it is removed."
    )


def _own(settings: list[Setting], key: str) -> list[str]:
    """What the folder's own settings give for `key`, the one that counts last."""
    return [value or "" for scope, name, value in settings if scope in _history._OWN_SCOPES and name == key]


def _followed(folder: str, settings: list[Setting]) -> tuple[str, str, str] | None:
    """The current branch, the remote it follows and that remote's branch, or None when the folder
    has no online copy. Read as text from the folder's own settings."""
    done = _run(folder, "symbolic-ref", "-q", "HEAD", check=False)
    head = _text(done).strip()
    if done.returncode != 0 or not head.startswith("refs/heads/"):
        return None
    name = head[len("refs/heads/"):]
    remote, merge = ((_own(settings, f"branch.{name}.{key}") or [""])[-1] for key in ("remote", "merge"))
    if not remote or remote == "." or not merge.startswith("refs/heads/"):
        return None
    return name, remote, merge


def _refuse_elsewhere(settings: list[Setting], remote: str) -> str:
    """Refused in words when the folder's own settings could send it elsewhere (see the top); else the one address
    git pushes to on that remote: `pushurl` first, then `url`."""
    own = [key.lower() for scope, key, _ in settings if scope in _history._OWN_SCOPES]
    for key in own:
        if any(fnmatch.fnmatchcase(key, refused) for refused in _REFUSED):
            raise ValueError(_elsewhere(key))
    urls, pushurls = _own(settings, f"remote.{remote}.url"), _own(settings, f"remote.{remote}.pushurl")
    if len(urls) != 1 or len(pushurls) > 1:
        raise ValueError(_ONE_ADDRESS)
    if not all(_is_online_address(address) for address in urls + pushurls):
        raise ValueError(_NOT_AN_ONLINE_ADDRESS)
    address = (pushurls or urls)[0]
    if f"remote.{address}.url".lower() in own:
        raise ValueError(_elsewhere("remote.<address>.url"))  # a remote named like the address is asked instead of it
    return address


def _is_online_address(address: str) -> bool:
    """Whether an address is one an online copy may have (see `_SCP_ADDRESS`)."""
    if _ONLINE_ADDRESS.fullmatch(address):
        return True
    return "://" not in address and "::" not in address and bool(_SCP_ADDRESS.fullmatch(address))


@dataclass(frozen=True)
class _Online:
    """A folder and its online copy, as its settings were when they were judged."""

    folder: str
    branch: str
    remote: str
    """The remote the branch follows, and `merge`, that remote's branch: where the latest comes from."""
    merge: str
    target: str
    """The remote a share goes to, and `address`, the one address it has for that."""
    address: str
    begins: bytes
    """The list of the saves that this computer's history begins with, when it does not hold the older ones; empty when it
    does. The ask, the look and the send all go by this one: a save hidden for the look alone would go unseen."""
    settings: list[Setting] = field(compare=False, repr=False)
    """Every setting that was judged; they may hold a sign-in, so they are never printed."""


def _online_folder(folder: object, *, sending: bool) -> _Online:
    """The one judging of a folder and its online copy, made anew from the files each time it is asked: refused in words
    when it has none, or when its settings could send it elsewhere or start a program. `sending`: for a share, which goes
    to the branch of the same name only, on the remote git itself pushes it to; that remote is judged too."""
    whole = _history._with_history(folder)
    settings = _history._refuse_unsafe_settings(whole)
    followed = _followed(whole, settings)
    if followed is None:
        raise ValueError("This folder has no online copy.")
    name, remote, merge = followed
    target, address = remote, _refuse_elsewhere(settings, remote)
    if sending:
        other = merge[len("refs/heads/"):]
        if other != name:
            raise ValueError(
                f"This branch, {name}, follows {other} on the online copy. "
                "Joyfillia shares only to the branch of the same name, so nothing was sent."
            )
        target = _pushed_to(settings, name, remote)
        if target != remote:
            address = _refuse_elsewhere(settings, target)
    return _Online(whole, name, remote, merge, target, address, _begins(whole), settings)


def _begins(folder: str) -> bytes:
    place = Path(folder) / ".git" / "shallow"
    return place.read_bytes() if place.is_file() else b""


def _still(before: _Online, *, sending: bool) -> _Online:
    """The folder judged again, for what comes next; refused when its branch or its online copy is not what it was."""
    now = _online_folder(before.folder, sending=sending)
    if now != before:
        raise ValueError(_MOVED)
    return now


_GIVEN = ("core.", "fetch.", "pack.", "protocol.", "push.", "remote.", "ssh.", "transfer.")
"""The folder's own settings that a call which reaches the online copy is given, by how they begin: how it is reached
and how saves are packed. The rest say nothing to such a call."""


@contextlib.contextmanager
def _settled(at: _Online) -> Iterator[dict[str, str]]:
    """The environment of a call that reaches the online copy, and of the look at what would go, in which git reads the
    settings that were judged and no file of the folder's settings: one written meanwhile turns nothing.

    git reads a folder's settings from the place its shared files are in (`GIT_COMMON_DIR`). That place is here one of
    Joyfillia's own, outside the folder, for this one call. The saves are still the folder's own (`GIT_OBJECT_DIRECTORY`),
    and so are its branches and its name (`GIT_DIR`), by which the Owner's own settings may choose. The settings judged go
    in the environment, not in a file: an address may hold a sign-in. The file says only how the folder's saves and
    branches are kept, which git takes from nowhere else."""
    kept = Path(at.folder) / ".git"
    given = [(key, "true" if value is None else value) for scope, key, value in at.settings
             if scope in _history._OWN_SCOPES and key.startswith(_GIVEN)]
    with tempfile.TemporaryDirectory(prefix="joyfillia-online-", ignore_cleanup_errors=True) as made:
        place = Path(made)
        (place / "refs").mkdir()
        how_kept = "".join(f"\t{name} = {value}\n" for name in ("objectformat", "refstorage")
                           for value in _own(at.settings, f"extensions.{name}")[-1:] if re.fullmatch("[a-z0-9]+", value))
        (place / "config").write_text(f"[core]\n\trepositoryformatversion = 1\n[extensions]\n{how_kept}", encoding="ascii")
        if at.begins:
            (place / "shallow").write_bytes(at.begins)
        yield {
            "GIT_SSH_COMMAND": _ssh_command(), "GIT_DIR": kept.as_posix(), "GIT_COMMON_DIR": place.as_posix(),
            "GIT_OBJECT_DIRECTORY": (kept / "objects").as_posix(), "GIT_CONFIG_COUNT": str(len(given)),
            **{f"GIT_CONFIG_KEY_{number}": key for number, (key, _) in enumerate(given)},
            **{f"GIT_CONFIG_VALUE_{number}": value for number, (_, value) in enumerate(given)},
        }


def _owners_setting(key: str) -> str:
    """One of the Owner's own git settings for the whole computer (trusted), never the folder's."""
    environment = {name: value for name, value in os.environ.items() if name not in _history._ELSEWHERE}
    for scope in ("--global", "--system"):
        try:
            done = _history._start_and_wait(  # stdin empty: see `_start_and_wait`
                [_history._PROGRAM, "config", scope, "--includes", "--get", key], environment, _history._QUICK,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        found = done.stdout.decode("utf-8", errors="replace").strip()
        if done.returncode == 0 and found:
            return found
    return ""


def _ssh_command() -> str:
    """How ssh is started: the Owner's own way (his GIT_SSH_COMMAND, core.sshCommand or GIT_SSH) as it
    is; with none, ssh that never asks. Given as GIT_SSH_COMMAND (`_settled`), which comes before
    the careful `core.sshCommand=false` every history call carries."""
    given = os.environ.get("GIT_SSH_COMMAND", "").strip() or _owners_setting("core.sshCommand")
    if given:
        return given
    program = os.environ.get("GIT_SSH", "").strip()
    return f'"{program}"' if program else _SSH_NEVER_ASKS


def _reach(
    folder: str, settled: dict[str, str], *args: str, rejected: str | None = None, within: float | None = None,
):
    """One call that reaches the online copy, in the environment of `_settled`. What it prints is read only to tell a
    failed sign-in from anything else, then dropped: it is never shown, logged or kept. A push the online copy
    turned down because it has newer saves is refused with `rejected`. `within`: the seconds it may take, when that
    is less than usual."""
    limit = None if within is None else min(within, _history._SLOW)
    done = _run(folder, *args, reaching=settled, check=False, timeout=limit)  # `history._run`: nothing asks for a sign-in
    if done.returncode == 0:
        return done
    if rejected is not None and b"\t[rejected]" in done.stdout:
        raise ValueError(rejected)
    if b"(shallow update not allowed)" in done.stdout:
        raise ValueError(_NOT_ALL_HERE)
    if b"couldn't find remote ref" in done.stderr:
        raise ValueError(_NOT_ONLINE_YET)
    if b"\t[remote rejected]" in done.stdout or b"hook declined" in done.stderr.lower():
        raise ValueError(_DECLINED)
    if b"host key verification failed" in done.stderr.lower():
        raise ValueError(_UNKNOWN_SERVER)
    raise ValueError(_SIGN_IN if _SIGN_IN_FAILED.search(done.stderr) else _UNREACHABLE)


def _seen(remote: str, merge: str) -> str:
    """Where this computer keeps what it last saw of the followed branch."""
    return f"refs/remotes/{remote}/{merge[len('refs/heads/'):]}"


def _commit(folder: str, ref: str) -> str | None:
    done = _run(folder, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}", check=False)
    return _text(done).strip() if done.returncode == 0 else None


def _within(folder: str, older: str, newer: str) -> bool:
    return _run(folder, "merge-base", "--is-ancestor", older, newer, check=False).returncode == 0


@_history.one_call()
def status(folder: object) -> dict:
    """Whether the folder has an online copy: a remote that its current branch follows. Nothing is
    reached over the network."""
    whole = _history._folder(folder)
    if not _kept(whole):
        return {"online": False}
    return {"online": _followed(whole, _history._refuse_unsafe_settings(whole)) is not None}


def _pushed_to(settings: list[Setting], name: str, remote: str) -> str:
    """The remote git itself would push this branch to: `branch.<b>.pushRemote`, then
    `remote.pushDefault`, then the remote the branch follows. The Owner's own settings count here too."""
    for wanted in (f"branch.{name}.pushremote", "remote.pushdefault"):
        found = [value for _, key, value in settings if key == wanted][-1:]
        if found and found[0]:
            return found[0]
    return remote


def _online_now(at: _Online, settled: dict[str, str]) -> dict[str, str]:
    """The branches the online copy at this address has now, each with the id of its last save, as it says itself: what
    this computer remembers of it can be old, of another place, or written by an Agent."""
    listed = _text(_reach(at.folder, settled, "ls-remote", "--heads", "--", at.address, within=_ASK))
    pairs = (line.split("\t", 1) for line in listed.splitlines() if "\t" in line)
    return {name.removeprefix("refs/heads/"): one for one, name in pairs if _history._AN_ID.fullmatch(one)}


def _reader(folder: str, settled: dict[str, str], ends: float) -> _look.Git:
    """git for one look, which ends when the clock says `ends`."""
    def git(*args: str, feed: bytes | None = None) -> bytes:
        left = ends - time.monotonic()
        if left <= 0:
            raise _look.OutOfTime
        try:
            return _run(folder, *_look.AS_SENT, *args, feed=feed, timeout=left, reaching=settled).stdout
        except ValueError:
            if time.monotonic() >= ends:
                raise _look.OutOfTime from None
            raise
    return git


@_history.one_call()
def share(folder: object, yes: object = None) -> dict:
    """Send the saves that are only on this computer to the online copy: the current branch to the
    branch of the same name, on the remote git itself pushes it to, and nothing else. No force, no
    tags, no other branch. Refused when the branch follows a branch of another name, and with "Get
    the latest first" when the online copy has saves this computer does not.

    Everything that would go is looked at first. When something may hold a key, or could not be looked at, nothing is
    sent and `ask` says what (`share_look.Look`) with the `id` of the question; `yes`, that id, sends exactly what it
    was asked about. `shared`: how many saves were on no online copy this computer remembers, as the list of saves counts
    them; the online copy may have lacked more, and the question's `saves` says how many go."""
    began = time.monotonic()
    at = _online_folder(folder, sending=True)
    whole, name = at.folder, at.branch
    with one_at_a_time(whole):
        only_here = _text(_run(whole, "rev-list", f"refs/heads/{name}", "--not", "--remotes")).split()
        if not only_here:
            return {"shared": 0}
        last, seen = only_here[0], _commit(whole, _seen(at.target, f"refs/heads/{name}"))  # the branch's last comes first
        # What was last seen online must be within this computer's saves. When nothing was seen
        # yet, the online copy itself says what it has.
        if seen is not None and not _within(whole, seen, last):
            raise ValueError(_GET_THE_LATEST_FIRST)
        about = (whole, at.target, at.address, name, last, at.begins)
        if not _look.answered(yes, about):
            with _settled(at) as settled:
                has = _online_now(at, settled)
                here = _look.here(lambda *args, feed: _run(whole, *_look.AS_SENT, *args, feed=feed).stdout, has.values())
                if name in has and not (has[name] in here and _within(whole, has[name], last)):
                    raise ValueError(_GET_THE_LATEST_FIRST)
                ends = time.monotonic() + _LOOK
                looked = _look.look(
                    _reader(whole, settled, ends), last=last, online=here, branch=None if name in has else name, ends=ends)
            if not looked.clean:
                return {"shared": 0, "ask": {"id": _look.ask(about), **looked.as_dict()}}
        at = _still(at, sending=True)
        with _settled(at) as settled:  # in it, the name of the remote stands for the address just judged, and no other
            _reach(
                whole, settled, *_look.AS_SENT, "push", "--porcelain", "--no-follow-tags", "--recurse-submodules=no",
                "--no-verify", "--no-signed", "--", at.target, f"{last}:refs/heads/{name}",
                rejected=_GET_THE_LATEST_FIRST, within=_PRESS - (time.monotonic() - began),
            )
        return {"shared": len(only_here)}


_REVIEW_SITES = ("github.com", "gitlab.com")
"""The code-hosting sites whose page for a new review request Joyfillia knows. Any other host: no button."""
_WEB_ADDRESS = re.compile(r"(?:https|ssh)://(?:[^\s/\\@]+@)?([^\s/\\@:]+)(/[^\s\\?#]*)", re.IGNORECASE | re.ASCII)
_SCP_REVIEW = re.compile(r"(?:[^\s@/\\:]+@)?([A-Za-z0-9.-]+):([^\s\\?#]+)")
_NAME_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _site_and_path(address: str) -> tuple[str, str] | None:
    """The site and the project's path (`owner/name`) an online copy's address names, when it is a
    known site over https or ssh; None for anything else. The address's user part, port and query are
    dropped or refuse it; nothing of a sign-in is ever returned."""
    found = _WEB_ADDRESS.fullmatch(address)
    if found is None and "://" not in address and "::" not in address:
        found = _SCP_REVIEW.fullmatch(address)
    if found is None:
        return None
    host, path = found.group(1).lower(), found.group(2).strip("/")
    if host not in _REVIEW_SITES:
        return None
    path = path.removesuffix(".git")
    parts = path.split("/")
    if len(parts) < 2 or not all(_NAME_PART.fullmatch(part) for part in parts):
        return None
    if host == "github.com" and len(parts) != 2:
        return None
    return host, path


def _review_page(host: str, path: str, branch: str) -> str:
    """The site's page for a new review request from `branch`. The branch name is escaped whole, so
    it cannot end the path, start a query or add one; a name with an empty or dot part is refused."""
    if any(part in ("", ".", "..") for part in branch.split("/")):
        raise ValueError("This branch's name cannot be put in an address.")
    if host == "github.com":
        return f"https://github.com/{path}/compare/{quote(branch, safe='/')}?expand=1"
    return f"https://gitlab.com/{path}/-/merge_requests/new?merge_request%5Bsource_branch%5D={quote(branch, safe='')}"


@_history.one_call()
def review_address(folder: object) -> dict:
    """The address of the code-hosting site's page for a new review request, for the branch just
    shared: from the folder's online copy (the remote git itself pushes this branch to), https or ssh
    on a known site only. Nothing is reached over the network. `{"address": None}` for no online
    copy, a branch that follows another name, a setting that could send it elsewhere, or any address
    that is not a known site's: the button is then not shown."""
    try:
        at = _online_folder(folder, sending=True)
        found = _site_and_path(at.address)
        return {"address": _review_page(*found, at.branch) if found else None}
    except ValueError:
        return {"address": None}


def _joined(folder: str, old: str, theirs: str) -> tuple[str | None, list[dict]]:
    """Two lines of work joined without touching the folder, as a copy is merged back: the new save,
    or None and the clashing files with this computer's version and the online one."""
    _copies._new_enough(folder)
    _copies._refuse_merge_rules(folder)
    empty = _copies._EMPTY_TREE.get(_text(_run(folder, "rev-parse", "--show-object-format")).strip())
    if empty is None:
        raise ValueError(_history._TRY_AGAIN)
    done = _run(
        folder, f"--attr-source={empty}", "-c", f"core.attributesFile={_copies._empty_attributes_file()}",
        "-c", "rerere.enabled=false", "merge-tree", "--write-tree", "-z", old, theirs, slow=True, check=False,
    )
    if done.returncode == 1:
        clashes = _copies._clashes(folder, _text(done))
        return None, [{"path": one["path"], "here": one["folder"], "online": one["copy"]} for one in clashes]
    tree = _text(done).split("\0", 1)[0].strip()
    if done.returncode != 0 or not _history._AN_ID.fullmatch(tree):
        raise ValueError(_history._TRY_AGAIN)
    joined = _text(_run(folder, *_identity(folder), "commit-tree", tree, "-p", old, "-p", theirs, "-m", JOINED_LINE))
    return joined.strip(), []


@_history.one_call()
def get_latest(folder: object) -> dict:
    """Bring in what others shared to the online copy. Worked out first without writing. Refused
    while anything is unsaved; on a clash nothing is written and both versions of each clashing file
    come back; if writing fails part-way the folder is put back. Moving forward makes no save;
    joining two lines of work makes one, with a plain line."""
    at = _online_folder(folder, sending=False)
    whole, seen = at.folder, _seen(at.remote, at.merge)
    with one_at_a_time(whole):
        with _settled(at) as settled:
            _reach(
                whole, settled, "fetch", "--quiet", "--no-tags", "--recurse-submodules=no", "--no-write-fetch-head",
                "--", at.remote, f"+{at.merge}:{seen}",
            )
        _still(at, sending=False)  # the fetch may have taken minutes, and writing in the folder goes by its settings
        theirs, old = _commit(whole, seen), _commit(whole, "HEAD")
        if theirs is None or old is None:
            raise ValueError(_history._TRY_AGAIN)
        if _within(whole, theirs, old):
            return {"brought_in": 0, "saved": False, "clash": []}
        if _changes(whole):
            raise ValueError("This folder has unsaved changes. Save or undo them first, then get the latest.")
        count = int(_text(_run(whole, "rev-list", "--count", f"{old}..{theirs}")).strip() or 0)
        target, saved = theirs, False
        if not _within(whole, old, theirs):
            joined, clash = _joined(whole, old, theirs)
            if joined is None:
                return {"brought_in": 0, "saved": False, "clash": clash}
            target, saved = joined, True
        changing = _writes._what_changes(whole, old, target)
        why = _writes._in_the_way(whole, changing)
        if why:
            raise ValueError(why)
        busy = _writes._in_use(whole, changing)
        if busy:
            raise ValueError(f"A file is open in another program: {busy}. Nothing was brought in; close it, then try again.")
        _writes._write(whole, old, target, changing)
        if _run(whole, "update-ref", "-m", JOINED_LINE, "HEAD", target, old, check=False).returncode != 0:
            _writes._put_back(whole, old, target, changing, [])
            raise ValueError("Something else changed this folder's history at the same time. Nothing was brought in; try again.")
        return {"brought_in": count, "saved": saved, "clash": []}
