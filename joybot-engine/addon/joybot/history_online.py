"""The folder's online copy, for the Owner's own screens: Get the latest, and Share them.

The online copy is the folder's own remote, the one its current branch follows (`branch.<b>.remote`
and `branch.<b>.merge`, written in the folder's own settings). With none, there is no online copy and
nothing here does anything.

Every git call goes through `history._run`, with its careful settings. The folder's own settings are
not trusted (an Agent can write them), so before any call that reaches the online copy, a setting that
could send the folder somewhere else or start a program is refused, by name: `url.*.insteadOf`, a
helper (`remote.*.vcs`), a mirror, a proxy, any `http.*`, and a remote with more than one address. An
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
nothing else: no force, no tags, no other branch.
"""

from __future__ import annotations

import fnmatch
import os
import re
import subprocess
from urllib.parse import quote

from . import history as _history
from . import history_copies as _copies
from .history import _changes, _identity, _kept, _own_settings, _run, _text
from .history_copies import one_at_a_time

JOINED_LINE = "Brought in the latest from the online copy"
"""The line of the save made when getting the latest joins two lines of work."""

_REFUSED = (
    "url.*.insteadof", "url.*.pushinsteadof", "remote.*.vcs", "remote.*.mirror", "remote.*.proxy", "http.*",
)
"""Settings of the folder's own history that could send what is shared, or the Owner's sign-in, to
another place than the online copy the folder names. Matched without regard to capitals."""
_NETWORK = (
    "-c", "protocol.ext.allow=never", "-c", "protocol.fd.allow=never", "-c", "gc.auto=0", "-c", "maintenance.auto=false",
)
"""Added to the careful settings of `history._run` for a call that reaches the online copy, and no more."""
_NO_WINDOW = {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_ASKPASS": "", "SSH_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never"}
"""Nothing asks for a sign-in: not git in a terminal, not a program that asks for a password, not the
Owner's credential manager in a window. A sign-in he already gave is used as it is."""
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
_UNKNOWN_SERVER = (
    "This computer has not met the online copy's server before. Connect to it once with git on this computer, then try again."
)
_NOT_AN_ONLINE_ADDRESS = (
    "This folder's online copy is at an address Joyfillia does not use. It shares only over https, ssh or git addresses."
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


def _setting(folder: str, key: str) -> str:
    return _text(_run(folder, "config", "--local", "--get", key, check=False)).strip()


def _followed(folder: str) -> tuple[str, str, str] | None:
    """The current branch, the remote it follows and that remote's branch, or None when the folder
    has no online copy. Read as text from the folder's own settings."""
    done = _run(folder, "symbolic-ref", "-q", "HEAD", check=False)
    head = _text(done).strip()
    if done.returncode != 0 or not head.startswith("refs/heads/"):
        return None
    name = head[len("refs/heads/"):]
    remote = _setting(folder, f"branch.{name}.remote")
    merge = _setting(folder, f"branch.{name}.merge")
    if not remote or remote == "." or not merge.startswith("refs/heads/"):
        return None
    return name, remote, merge


def _addresses(folder: str, remote: str, key: str) -> list[str]:
    return _text(_run(folder, "config", "--local", "--get-all", f"remote.{remote}.{key}", check=False)).splitlines()


def _refuse_elsewhere(folder: str, remote: str) -> None:
    """Refused in words when the folder's own settings could send it elsewhere (see the top)."""
    settings = _own_settings(folder, "--local")
    if ("extensions.worktreeconfig", "true") in settings:
        settings += _own_settings(folder, "--worktree")
    for key, _ in settings:
        if any(fnmatch.fnmatchcase(key, refused) for refused in _REFUSED):
            raise ValueError(_elsewhere(key))
    urls, pushurls = _addresses(folder, remote, "url"), _addresses(folder, remote, "pushurl")
    if len(urls) != 1 or len(pushurls) > 1:
        raise ValueError(_ONE_ADDRESS)
    if not all(_is_online_address(address) for address in urls + pushurls):
        raise ValueError(_NOT_AN_ONLINE_ADDRESS)


def _is_online_address(address: str) -> bool:
    """Whether an address is one an online copy may have (see `_SCP_ADDRESS`)."""
    if _ONLINE_ADDRESS.fullmatch(address):
        return True
    return "://" not in address and "::" not in address and bool(_SCP_ADDRESS.fullmatch(address))


def _online_folder(folder: object) -> tuple[str, str, str, str]:
    """The folder and its online copy (branch, remote, remote's branch), refused in words when it has
    none or when its settings could send it elsewhere."""
    whole = _history._with_history(folder)
    followed = _followed(whole)
    if followed is None:
        raise ValueError("This folder has no online copy.")
    _refuse_elsewhere(whole, followed[1])
    return (whole, *followed)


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
    is; with none, ssh that never asks. Given as GIT_SSH_COMMAND, which comes before the careful
    `core.sshCommand=false` every history call carries."""
    given = os.environ.get("GIT_SSH_COMMAND", "").strip() or _owners_setting("core.sshCommand")
    if given:
        return given
    program = os.environ.get("GIT_SSH", "").strip()
    return f'"{program}"' if program else _SSH_NEVER_ASKS


def _run_reaching(folder: str, *args: str) -> subprocess.CompletedProcess:
    """git on `folder` as `history._run` runs it (the same careful settings and surroundings), for a
    call that reaches the online copy. Nothing asks for a sign-in, and its time limit ends every
    program the call started."""
    environment = {key: value for key, value in os.environ.items() if key not in _history._ELSEWHERE}
    environment.update(_NO_WINDOW)
    environment["GIT_SSH_COMMAND"] = _ssh_command()
    command = [_history._PROGRAM, "--literal-pathspecs", "-C", folder, *_history._careful(), *args]
    try:
        return _history._start_and_wait(command, environment, _history._SLOW)
    except FileNotFoundError:
        raise ValueError(
            "The program that keeps a folder's history (git) is not on this computer. Install it, then try again."
        ) from None
    except subprocess.TimeoutExpired:
        raise ValueError("The online copy took too long to answer. Nothing more was done; try again.") from None


def _reach(folder: str, *args: str, rejected: str | None = None):
    """One call that reaches the online copy. What it prints is read only to tell a failed sign-in
    from anything else, then dropped: it is never shown, logged or kept. A push the online copy
    turned down because it has newer saves is refused with `rejected`."""
    done = _run_reaching(folder, *_NETWORK, *args)
    if done.returncode == 0:
        return done
    if rejected is not None and b"\t[rejected]" in done.stdout:
        raise ValueError(rejected)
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


def status(folder: object) -> dict:
    """Whether the folder has an online copy: a remote that its current branch follows. Nothing is
    reached over the network."""
    whole = _history._folder(folder)
    if not _kept(whole):
        return {"online": False}
    return {"online": _followed(whole) is not None}


def _pushed_to(folder: str, name: str, remote: str) -> str:
    """The remote git itself would push this branch to: `branch.<b>.pushRemote`, then
    `remote.pushDefault`, then the remote the branch follows."""
    for key in (f"branch.{name}.pushRemote", "remote.pushDefault"):
        found = _text(_run(folder, "config", "--get", key, check=False)).strip()
        if found:
            return found
    return remote


def share(folder: object) -> dict:
    """Send the saves that are only on this computer to the online copy: the current branch to the
    branch of the same name, on the remote git itself pushes it to, and nothing else. No force, no
    tags, no other branch. Refused when the branch follows a branch of another name, and with "Get
    the latest first" when the online copy has saves this computer does not."""
    whole, name, remote, merge = _online_folder(folder)
    followed = merge[len("refs/heads/"):]
    if followed != name:
        raise ValueError(
            f"This branch, {name}, follows {followed} on the online copy. "
            "Joyfillia shares only to the branch of the same name, so nothing was sent."
        )
    target = _pushed_to(whole, name, remote)
    if target != remote:
        _refuse_elsewhere(whole, target)
    with one_at_a_time(whole):
        count = int(_text(_run(whole, "rev-list", "--count", "HEAD", "--not", "--remotes")).strip() or 0)
        if count == 0:
            return {"shared": 0}
        # What was last seen online must be within this computer's saves. When nothing was seen
        # yet, the online copy itself refuses a push that is not a step forward.
        seen = _commit(whole, _seen(target, f"refs/heads/{name}"))
        if seen is not None and not _within(whole, seen, "HEAD"):
            raise ValueError(_GET_THE_LATEST_FIRST)
        _reach(
            whole, "push", "--porcelain", "--no-follow-tags", "--recurse-submodules=no", "--no-verify",
            "--no-signed", "--", target, f"refs/heads/{name}:refs/heads/{name}", rejected=_GET_THE_LATEST_FIRST,
        )
        return {"shared": count}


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


def review_address(folder: object) -> dict:
    """The address of the code-hosting site's page for a new review request, for the branch just
    shared: from the folder's online copy (the remote git itself pushes this branch to), https or ssh
    on a known site only. Nothing is reached over the network. `{"address": None}` for no online
    copy, a branch that follows another name, a setting that could send it elsewhere, or any address
    that is not a known site's: the button is then not shown."""
    try:
        whole, name, remote, merge = _online_folder(folder)
        if merge[len("refs/heads/"):] != name:
            return {"address": None}
        target = _pushed_to(whole, name, remote)
        if target != remote:
            _refuse_elsewhere(whole, target)
        # The address git really pushes to: `pushurl` first, then `url`.
        found = _site_and_path((_addresses(whole, target, "pushurl") or _addresses(whole, target, "url"))[0])
        return {"address": _review_page(*found, name) if found else None}
    except (ValueError, IndexError):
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


def get_latest(folder: object) -> dict:
    """Bring in what others shared to the online copy. Worked out first without writing. Refused
    while anything is unsaved; on a clash nothing is written and both versions of each clashing file
    come back; if writing fails part-way the folder is put back. Moving forward makes no save;
    joining two lines of work makes one, with a plain line."""
    whole, _, remote, merge = _online_folder(folder)
    with one_at_a_time(whole):
        seen = _seen(remote, merge)
        _reach(
            whole, "fetch", "--quiet", "--no-tags", "--recurse-submodules=no", "--no-write-fetch-head",
            "--", remote, f"+{merge}:{seen}",
        )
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
        changing = _copies._what_changes(whole, old, target)
        why = _copies._in_the_way(whole, changing)
        if why:
            raise ValueError(why)
        busy = _copies._in_use(whole, changing)
        if busy:
            raise ValueError(f"A file is open in another program: {busy}. Nothing was brought in; close it, then try again.")
        _copies._write(whole, old, target, changing)
        if _run(whole, "update-ref", "-m", JOINED_LINE, "HEAD", target, old, check=False).returncode != 0:
            _copies._put_back(whole, old, changing, [])
            raise ValueError("Something else changed this folder's history at the same time. Nothing was brought in; try again.")
        return {"brought_in": count, "saved": saved, "clash": []}
