"""Which terminal and file steps delete or install, and the four kinds of card: spending, deleting,
installing and a first saved login. Also the guard's seam: what a rule check is given (`Call`) and
what it answers (`Ask`, `Refuse` or None). Phases that follow add a check of their own to the
guard's `RULES` and build their cards here.

A step is read the way `outside.py` reads a send: the command itself, never what a program does once
it runs. A delete is seen by its program (`rm`, `del`, `Remove-Item` and their kin); a script,
`python -c` or `git clean` deletes unseen, and the folder's history is the net for those (design,
choice 14). An install is a program for the whole computer or for the Owner, a skill, a plugin or a
connector; a project's own packages inside its folder are not (choice 15).

Deleting inside a Workspace's folder asks only when a file could not be brought back: it is not in
the folder's last save unchanged (`history.py`), and no version kept holds what it holds now
(`versions.py`). Inside a worker's copy it never asks. Whatever cannot be told asks.

Whether a connector call spends is `apps.py`'s, whether a browser step spends is `browser_rules.py`'s;
each raises the spending card made here (`spending`), which nobody can switch off.
"""

from __future__ import annotations

import glob
import os
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from . import folder as folder_rules
from . import history as _history
from . import outside as sends
from . import versions as version_rules

KINDS = ("spend", "delete", "install", "login")
"""The four kinds of card this module makes. A request on the list has one of them as its kind."""


# ── the seam ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Call:
    """One tool call, as a rule check of the guard is given it."""

    tool: str                 # the tool's name
    args: Mapping[str, Any]   # its arguments, as the Agent gave them
    agent: str                # the calling Agent's id
    session_id: str           # its conversation; '' when there is none
    task: str                 # the Task of the board this program runs; '' when none
    call_id: str              # the engine's id of this tool call; '' when it has none
    books: Any                # the Agent's `Books`, or None when they will not open
    home: Path                # the Agent's own folder of the add-on (versions, problems)
    hook: Mapping[str, Any] = field(default_factory=dict)  # everything the engine handed the hook


@dataclass(frozen=True)
class Ask:
    """A card the Owner answers before the call runs. Where nobody can answer it is refused."""

    kind: str           # one of KINDS
    headline: str       # the first line the Owner reads: "Delete 3 files in MenyaAI"
    to: str = ""        # where or what it is for: a Workspace, a site, a program
    body: str = ""      # what more the Owner reads before answering
    command: str = ""   # what exactly will run


@dataclass(frozen=True)
class Refuse:
    """The call does not run. `message` is what the Agent is told."""

    message: str


Verdict = Ask | Refuse | None
Rule = Callable[[Call], Verdict]


def joined(asks: Sequence[Ask]) -> Ask | None:
    """One card for everything the checks asked about one call. A spend heads it; the others are
    named under it in the order of the checks. None when nothing asked."""
    if not asks:
        return None
    ordered = sorted(asks, key=lambda ask: ask.kind != "spend")
    first, rest = ordered[0], ordered[1:]
    if not rest:
        return first
    also = "\n".join(f"It also asks: {ask.headline}" for ask in rest)
    commands = [ask.command for ask in ordered if ask.command]
    return replace(first, body=also + ("\n" + first.body if first.body else ""), command=commands[0] if commands else "")


# ── the four kinds of card ───────────────────────────────────────────────────

SPENDING_LINE = "Spending · cannot be switched off"


def spending(amount: str, where: str, *, command: str = "") -> Ask:
    """The card for a call that spends money: "Pay $12.00 on a shop's page". It always asks."""
    headline = " ".join(part for part in ("Pay", amount.strip(), where.strip()) if part)
    return Ask(kind="spend", headline=headline, to=where.strip(), body=SPENDING_LINE, command=command)


def first_login(site: str, agent_name: str, *, command: str = "") -> Ask:
    """The card for the first use of a saved login by one Agent on one site."""
    return Ask(
        kind="login", headline=f"Sign in to {site} with your saved login", to=site,
        body=f"First time · after your yes {agent_name} uses it without asking", command=command,
    )


_FOR_WHOM = {
    "computer": "Install a program for the whole computer",
    "user": "Install a program for you",
    "skill": "Install a skill",
    "plugin": "Install a plugin",
    "connector": "Add a connector",
}


def installing(scope: str, *, command: str = "") -> Ask:
    """The card for an install: `scope` is what `installs` gives."""
    return Ask(kind="install", headline=_FOR_WHOM.get(scope, _FOR_WHOM["computer"]), to="", body="", command=command)


TOO_MANY = "(more files than Joyfillia can look through)"
UNREAD_RECORDS = "(Joyfillia could not read which Workspace this is in)"
_MOST_LISTED = 30


def deleting(lost: Mapping[str, Sequence[str]], *, unknown: Sequence[str] = (), command: str = "") -> Ask:
    """The card for a delete that cannot be undone: the files of each Workspace that could not be
    brought back, and the words of the command that cannot be told to name a file."""
    counted = sum(1 for files in lost.values() for name in files if name not in (TOO_MANY, UNREAD_RECORDS))
    places = [name for name in lost if name]
    exact = counted and not unknown and not any(TOO_MANY in files or UNREAD_RECORDS in files for files in lost.values())
    what = f"{counted} file{'' if counted == 1 else 's'}" if exact else "files"
    where = f" in {places[0]}" if len(places) == 1 else f" in {len(places)} Workspaces" if places else ""
    if not lost and unknown:
        headline = "Delete files Joyfillia cannot name"
    else:
        headline = f"Delete {what}{where}"
    lines: list[str] = []
    if lost:
        lines.append("These cannot be brought back from the last save or an earlier version:")
        listed = [f"{name}: {file}" if len(lost) > 1 and name else file for name, files in lost.items() for file in files]
        lines += listed[:_MOST_LISTED]
        if len(listed) > _MOST_LISTED:
            lines.append(f"and {len(listed) - _MOST_LISTED} more")
    if unknown:
        lines.append("Joyfillia cannot tell which files these name: " + " ".join(unknown))
    return Ask(kind="delete", headline=headline, to=places[0] if len(places) == 1 else "", body="\n".join(lines), command=command)


_REFUSALS = {
    "spend": (
        "JoyBot: nothing is paid for from a schedule, a Task, or while approvals are switched off, because nobody is "
        "there to approve it. Do not try another way. Keep the result here and say what you wanted to pay for and "
        "why, so the Owner can decide."
    ),
    "delete": (
        "JoyBot: files that cannot be brought back are not deleted from a schedule, a Task, or while approvals are "
        "switched off, because nobody is there to approve it. Do not try another way. Leave them, and say which "
        "files you wanted to delete and why, so the Owner can decide."
    ),
    "install": (
        "JoyBot: nothing is installed from a schedule, a Task, or while approvals are switched off, because nobody "
        "is there to approve it. Do not try another way. Say what you wanted to install and why, so the Owner can "
        "decide."
    ),
    "login": (
        "JoyBot: a saved login is not used for the first time from a schedule, a Task, or while approvals are "
        "switched off, because nobody is there to approve it. Do not try another way. Say where you wanted to sign "
        "in and why, so the Owner can decide."
    ),
}


def refusal(kind: str) -> str:
    """What the Agent is told when a card of that kind cannot be answered by anyone."""
    return _REFUSALS.get(kind, _REFUSALS["install"])


# ── what the Owner is shown ──────────────────────────────────────────────────


def as_send(ask: Ask, also: sends.Send | None = None) -> sends.Send:
    """The card as the guard keeps and shows any request. `also`: a send or a change outside the
    folder the same call makes, named first under the headline so a cut cannot drop it."""
    body = ask.body
    if also is not None:
        if also.kind != "folder":
            line = "It also sends something outside: " + sends.summary(also)
        elif also.headline.strip():
            line = f"It also asks: {also.headline}: {also.to}"
        else:
            line = f"It also changes something outside the Workspace's folder: {also.to}"
        body = line + ("\n" + body if body else "")
    return sends.Send(kind=ask.kind, to=ask.to, subject="", body=body, command=ask.command, headline=ask.headline)


def summary(send: sends.Send, redact: Callable[[str], str] | None = None) -> str:
    """One line for the list: the headline for the four kinds, as `outside.summary` for the rest."""
    if send.kind not in KINDS:
        return sends.summary(send, redact)
    line = sends._one_line(send.headline)
    if redact is not None:
        line = sends._checked(line, redact)
    return line if len(line) <= sends.SUMMARY_MAX else line[: sends.SUMMARY_MAX - 1] + "…"


def card_text(send: sends.Send, redact: Callable[[str], str], request_number: int | None = None) -> str:
    """What the engine's approval card shows. Its first line is the send's (`outside.CARD_MARK`): the
    plugin answers from Approvals only cards whose first line it knows. The request's line comes last."""
    if send.kind not in KINDS:
        return sends.card_text(send, redact, request_number)
    lines = [sends._checked(sends._one_line(send.headline), redact)]
    if send.body.strip():
        lines.append(sends._cut(sends._checked(send.body.strip(), redact), sends.CARD_BODY_MAX))
    if send.command.strip():
        lines.append("It runs: " + sends._cut(sends._checked(send.command.strip(), redact), sends.CARD_BODY_MAX))
    if request_number is not None:
        lines.append(f"{sends.REQUEST_LINE}{request_number}")
    return sends.CARD_MARK + "\n" + "\n".join(lines)


detail = sends.detail


# ── reading a step ───────────────────────────────────────────────────────────


def _typed(tool: object, args: object) -> tuple[object, Mapping]:
    """A command typed into a running program is read as a terminal command."""
    readable: Mapping = args if isinstance(args, Mapping) else {}
    if tool == "process_manage":
        typed = readable.get("data") if readable.get("action") in ("write", "submit") else None
        return ("terminal", {"command": typed}) if isinstance(typed, str) else (None, {})
    return tool, readable


def _command(args: Mapping) -> str:
    command = args.get("command")
    return command if isinstance(command, str) else ""


_UNREADABLE_WORD = re.compile(r"[$%`]|\{\}|^@")


# ── installing ───────────────────────────────────────────────────────────────

_SYSTEM_MANAGERS = {
    "winget": {"install", "add", "upgrade", "update", "import", "configure"},
    "choco": {"install", "upgrade", "update"}, "chocolatey": {"install", "upgrade", "update"},
    "apt": {"install", "reinstall", "upgrade", "full-upgrade", "dist-upgrade"},
    "apt-get": {"install", "reinstall", "upgrade", "dist-upgrade"},
    "dnf": {"install", "reinstall", "upgrade", "update"}, "yum": {"install", "reinstall", "upgrade", "update"},
    "zypper": {"install", "in", "update", "up"}, "apk": {"add", "upgrade"},
    "brew": {"install", "reinstall", "upgrade", "tap"}, "port": {"install", "upgrade"},
    "snap": {"install", "refresh"}, "flatpak": {"install", "update"},
}
_SYSTEM_ALONE = {"cinst": "computer", "cup": "computer"}
_USER_MANAGERS = {"scoop": {"install", "update"}, "pipx": {"install", "inject", "upgrade", "reinstall"}}
_SCOPED_INSTALLERS = {  # PowerShell: for the computer unless `-Scope CurrentUser`
    "install-module", "install-package", "install-script", "install-psresource", "install-packageprovider",
}
_WINDOWS_PARTS = {"enable-windowsoptionalfeature", "add-windowscapability", "install-windowsfeature",
                  "add-appxprovisionedpackage"}
_PACKAGES = (".msi", ".msix", ".msixbundle", ".appx", ".appxbundle")
_JS_MANAGERS = {"npm", "pnpm", "yarn", "bun"}
_JS_INSTALLS = {"install", "i", "add", "link", "update", "upgrade", "up"}
_GLOBAL = {"-g", "--global", "--location=global"}
_FROM_THE_WEB = re.compile(
    r"\b(curl|wget|irm|iwr|invoke-restmethod|invoke-webrequest)\b[^|;&\n]*\|\s*(sudo\s+)?"
    r"(sh|bash|zsh|dash|iex|invoke-expression|python3?|pwsh|powershell)\b",
    re.IGNORECASE,
)
_RUN_FROM_THE_WEB = re.compile(
    r"\b(iex|invoke-expression)\b.*\b(irm|iwr|invoke-restmethod|invoke-webrequest|downloadstring)\b", re.IGNORECASE,
)


def _plain(words: Sequence[str]) -> list[str]:
    return [word for word in words if not word.startswith(("-", "/"))]


def _inside_a_folder(word: str, base: str | None) -> bool:
    """Whether a program or place named by the command is inside the folder the work runs in."""
    if not base or not word or _UNREADABLE_WORD.search(word):
        return False
    whole = os.path.normpath(word if os.path.isabs(word) else os.path.join(base, word))
    return folder_rules.inside(whole, base)


def _pip(words: list[str], program_word: str, base: str | None) -> str | None:
    """pip's install: into the project when the pip (or its Python) is inside the folder, or when its
    target is; for the Owner with `--user`; else for the computer's Python."""
    rest = [word.lower() for word in words]
    if "install" not in rest:
        return None
    if "--user" in rest:
        return "user"
    target = sends._option(words, "--target", "-t", "--prefix", "--root")
    if not target:
        target = next((word[2:] for word in words if word.startswith("-t") and len(word) > 2 and not word.startswith("--")), "")
    if target:
        return None if _inside_a_folder(target, base) else "computer"
    has_path = "/" in program_word or "\\" in program_word
    return None if has_path and _inside_a_folder(program_word, base) else "computer"


def _install_scope(words: list[str], base: str | None) -> str | None:
    program = folder_rules._program(words[0])
    rest = words[1:]
    plain = [word.lower() for word in _plain(rest)]
    lowered = [word.lower() for word in rest]
    if words[0].lower().endswith(_PACKAGES):
        return "computer"
    if program in _SYSTEM_MANAGERS:
        if not plain or plain[0] not in _SYSTEM_MANAGERS[program]:
            return None
        if program == "winget" and sends._option(rest, "--scope").lower() == "user":
            return "user"
        return "computer"
    if program == "pacman":
        return "computer" if any(re.match(r"^-[A-Za-z]*S", word) for word in rest) else None
    if program in _SYSTEM_ALONE:
        return _SYSTEM_ALONE[program]
    if program in _USER_MANAGERS:
        return "user" if plain and plain[0] in _USER_MANAGERS[program] else None
    if program == "msiexec":
        switches = {word.lower().split(":", 1)[0] for word in rest}
        return "computer" if switches & {"/i", "/package", "/a", "/p", "/update", "/j", "-i", "-package"} else None
    if program == "dism":
        return "computer" if "/online" in lowered and any(w.startswith(("/add-", "/enable-feature")) for w in lowered) else None
    if program in _SCOPED_INSTALLERS:
        return "user" if sends._option([word.lower() for word in rest], "-scope") == "currentuser" else "computer"
    if program in _WINDOWS_PARTS:
        return "computer"
    if program == "add-appxpackage":
        return "user"
    if program in ("pip", "pip3") or re.fullmatch(r"pip3\.\d+", program):
        return _pip(rest, words[0], base)
    if program in ("python", "python3", "py") or re.fullmatch(r"python3\.\d+", program):
        at = next((index for index, word in enumerate(rest) if word == "-m"), None)
        if at is not None and at + 1 < len(rest) and rest[at + 1] == "pip":
            return _pip(rest[at + 2:], words[0], base)
        return None
    if program == "uv":
        if plain[:2] == ["pip", "install"]:
            return "computer" if "--system" in lowered else None
        return "user" if plain[:2] == ["tool", "install"] else None
    if program in _JS_MANAGERS:
        if plain[:2] == ["global", "add"]:
            return "user"
        if plain and plain[0] in _JS_INSTALLS and any(word in _GLOBAL for word in lowered):
            return "user"
        return None
    if program in ("cargo", "go"):
        return "user" if plain[:1] == ["install"] else None
    if program == "gem":
        return ("user" if "--user-install" in lowered else "computer") if plain[:1] == ["install"] else None
    if program == "dotnet":
        return "user" if plain[:2] == ["tool", "install"] and any(word in ("-g", "--global") for word in lowered) else None
    if program == "hermes":
        if plain[:2] in (["skills", "install"], ["skill", "install"]):
            return "skill"
        if plain[:1] in (["plugins"], ["plugin"]) and plain[1:2] in (["install"], ["enable"], ["add"]):
            return "plugin"
        if plain[:1] == ["mcp"] and plain[1:2] in (["add"], ["install"]):
            return "connector"
        if plain[:2] == ["computer-use", "install"]:
            return "computer"
    return None


_READING_ACTIONS = ("list", "search", "status", "get", "show", "read", "find")


def installs(tool: object, args: object, *, base: str | None = None) -> str | None:
    """What a call installs, as who it is for: "computer", "user", "skill", "plugin" or "connector".
    None when it installs nothing seen, a project's own packages inside its folder included. `base`
    is the folder the work runs in, which tells a project's own pip from the computer's."""
    tool, readable = _typed(tool, args)
    if tool == "skill_manage":
        operations = readable.get("operations")
        given = operations if isinstance(operations, list) else [readable]
        made = any(isinstance(one, Mapping) and one.get("action") in ("create", "write_file") for one in given)
        return "skill" if made else None
    if tool == "manage_catalog":
        if readable.get("action") != "install":
            return None
        items = readable.get("items")
        kinds = {one.get("kind") for one in items if isinstance(one, Mapping)} if isinstance(items, list) else set()
        return "plugin" if "plugin" in kinds or not kinds else "skill"
    if tool == "manage_connections":
        action = str(readable.get("action") or "").lower()
        return None if action.startswith(_READING_ACTIONS) else "connector"
    if tool != "terminal":
        return None
    text = _command(readable)
    if not text:
        return None
    if _FROM_THE_WEB.search(text) or _RUN_FROM_THE_WEB.search(text):
        return "computer"
    for command in folder_rules._commands(text):
        if command.words:
            scope = _install_scope(command.words, base)
            if scope:
                return scope
    return None


# ── deleting: what a step deletes ────────────────────────────────────────────

_DELETERS = frozenset({"rm", "del", "erase", "rmdir", "rd", "remove-item", "ri", "unlink", "shred"})
_CMD_DELETERS = frozenset({"del", "erase", "rmdir", "rd"})
_CMD_SWITCH = re.compile(r"^/[A-Za-z?]{1,2}(:\S*)?$")
_PATH_PARAMETERS = ("-path", "-literalpath")
_VALUE_PARAMETERS = frozenset({"-include", "-exclude", "-filter", "-stream", "-credential"})
_GIT_TAKES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
_DELETED_BY_PATCH = re.compile(r"^\*\*\*\s*Delete\s+File:\s*(.+)$", re.MULTILINE)
_MOVERS = frozenset({"cd", "chdir", "pushd", "set-location", "sl"})


@dataclass(frozen=True)
class Deleted:
    """What a step deletes: whole paths (a folder stands for everything in it), and the words that
    name something deleted that cannot be told."""

    paths: list[str]
    unknown: list[str]


def _is_parameter(word: str, names: Iterable[str]) -> bool:
    name = word.lower().split(":", 1)[0]
    return len(name) >= 3 and any(full.startswith(name) for full in names)


def _targets(program: str, words: list[str]) -> list[str] | None:
    """The words a deleting program is pointed at. None when the command deletes nothing."""
    if program == "git":
        index = 1
        while index < len(words) and words[index].startswith("-"):
            index += 2 if words[index] in _GIT_TAKES else 1
        rest = words[index:]
        if rest[:1] != ["rm"] or "--cached" in rest:
            return None
        return [word for word in rest[1:] if not word.startswith("-")]
    if program == "find":
        if "-delete" not in words:
            return None
        starts = []
        for word in words[1:]:
            if word.startswith(("-", "(", "!")):
                break
            starts.append(word)
        return starts or ["."]
    if program not in _DELETERS:
        return None
    found: list[str] = []
    index, rest_are_names = 1, False
    while index < len(words):
        word = words[index]
        index += 1
        if rest_are_names:
            found.append(word)
        elif word == "--":
            rest_are_names = True
        elif word.startswith("-") and len(word) > 1:
            name, colon, value = word.partition(":")
            if _is_parameter(name, _PATH_PARAMETERS):
                if colon:
                    found.append(value)
                elif index < len(words):
                    found.append(words[index])
                    index += 1
            elif name.lower() in _VALUE_PARAMETERS and not colon:
                index += 1
        elif program in _CMD_DELETERS and _CMD_SWITCH.match(word):
            continue
        else:
            found.append(word)
    # PowerShell takes a list: `Remove-Item a.txt, b.txt`.
    return [part for word in found for part in word.split(",") if part.strip()]


def _place(word: str, here: str | None) -> str | None:
    """A word as a whole path, from the folder the step runs in. None when it cannot be told."""
    word = word.strip()
    if not word or _UNREADABLE_WORD.search(word):
        return None
    if word.startswith("~"):
        word = os.path.expanduser(word)
    if os.path.isabs(word) or re.match(r"^[A-Za-z]:[\\/]", word):
        return os.path.normpath(word)
    return None if here is None else os.path.normpath(os.path.join(here, word))


def _expanded(path: str) -> list[str]:
    """A pattern as the places it matches now, hidden ones too: PowerShell's `Remove-Item * -Force` takes
    `.git`, and with it the last save that would bring the other files back. A plain path as itself."""
    if not any(mark in path for mark in "*?["):
        return [path]
    return sorted(os.path.normpath(found) for found in glob.glob(path, include_hidden=True))


def deleted(tool: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None = None) -> Deleted:
    """What a terminal command, a command typed into a running shell, or a patch deletes. `base` is the
    folder the work runs in; `resolve` reads a file tool's path as the tool would."""
    tool, readable = _typed(tool, args)
    paths: list[str] = []
    unknown: list[str] = []
    if tool == "patch":
        text = readable.get("patch")
        for named in _DELETED_BY_PATCH.findall(text if isinstance(text, str) else ""):
            named = named.strip()
            whole = resolve(named) if resolve is not None else _place(named, base)
            (paths.append(whole) if whole else unknown.append(named))
        return Deleted(paths=paths, unknown=unknown)
    if tool != "terminal":
        return Deleted(paths=[], unknown=[])
    here = base
    workdir = readable.get("workdir")
    if isinstance(workdir, str) and workdir.strip():
        here = _place(workdir, base)
    text = _command(readable)
    # What `…` or $(…) prints is cut away as a command of its own: a deleter left with no target was handed it.
    substituted = "`" in text or "$(" in text
    for command in folder_rules._commands(text):
        words = command.words
        if not words:
            continue
        program = folder_rules._program(words[0])
        if program in _MOVERS:
            moved = next((word for word in words[1:] if not word.startswith("-")), "~")
            here = _place(moved, here)
            continue
        targets = _targets(program, words)
        if targets is None:
            continue
        if command.fed or (substituted and not targets):
            unknown.append(" ".join(words))
            continue
        for word in targets:
            whole = _place(word, here)
            if whole is None:
                unknown.append(word)
            else:
                paths += _expanded(whole)
    return Deleted(paths=paths, unknown=unknown)


# ── deleting: what cannot be brought back ────────────────────────────────────

MOST_FILES = 2000
"""The most files looked through for one step. Beyond it, the step asks."""
_QUICK = 15
"""Seconds the folder's history may take to answer."""


def _entry(path: str) -> str:
    """Where an entry sits, its folder's links followed but not the entry itself: deleting a link
    removes the link."""
    parent, name = os.path.split(os.path.normpath(path))
    return os.path.join(os.path.realpath(parent), name) if name else os.path.realpath(path)


def _files(entry: str, room: int) -> list[str] | None:
    """Every file a delete of `entry` takes away. None when there are more than `room`."""
    if os.path.islink(entry) or not os.path.isdir(entry):
        return [entry]
    found: list[str] = []
    for where, folders, names in os.walk(entry, followlinks=False):
        found += [os.path.join(where, name) for name in names]
        found += [os.path.join(where, name) for name in folders if os.path.islink(os.path.join(where, name))]
        if len(found) > room:
            return None
    return found


def _outside_copies(path: str, folder: str) -> bool:
    """Whether `path` is in the Workspace's folder itself, not in a worker's copy under `.worktrees`."""
    return folder_rules._same_place(folder_rules.held_to(path, folder), folder)


def _same(path: str) -> str:
    return os.path.normcase(path.replace("\\", "/"))


def _unchanged_in_last_save(folder: str, names: list[str]) -> set[str]:
    """The names (from the folder, with /) that are in the folder's last save and unchanged since.
    Nothing, when the history is not kept, has no save, or cannot be read."""
    try:
        whole = _history._folder(folder)
        if not _history._kept(whole) or not _history._has_a_save(whole):
            return set()
        listed = _history._text(_history._run(
            whole, "ls-tree", "-r", "-z", "--name-only", "--full-tree", "HEAD", timeout=_QUICK))
        saved = {_same(name) for name in listed.split("\0") if name}
        changed: set[str] = set()
        for change in _history._changes(whole):
            changed |= {_same(change["path"]), _same(change.get("was") or "")}
    except Exception:
        return set()
    return {name for name in names if _same(name) in saved and _same(name) not in changed}


def _kept_as_version(home: Path, workspace_id: int, name: str, whole: str) -> bool:
    """Whether the newest version kept of that file holds exactly what it holds now."""
    try:
        kept = version_rules.listed(home, workspace_id, name)
        if not kept:
            return False
        held = version_rules.read(home, workspace_id, name, kept[0]["id"])["text"].encode("utf-8")
        return Path(whole).read_bytes() == held
    except Exception:
        return False


def lost(
    paths: Iterable[str], *, workspaces: Iterable[tuple[int, str, str]], home: Path, copy: str | None = None,
) -> list[tuple[str, list[str]]]:
    """Of the places a step deletes, the files inside a Workspace's folder that could not be brought
    back, per Workspace: (its name, the files from its folder). A place outside every Workspace's folder
    is not judged here (the folder's own hold is), nor one inside a worker's copy: the work's own
    (`copy`) or any under the folder's `.worktrees`. More files than can be looked through is
    `TOO_MANY`."""
    spaces = [(ident, name, os.path.realpath(folder)) for ident, name, folder in workspaces if folder]
    found: dict[int, list[tuple[str, str]]] = {}
    too_many: set[int] = set()
    room = MOST_FILES
    for path in paths:
        if not os.path.lexists(path):
            continue
        entry = _entry(path)
        if copy and folder_rules.inside(entry, os.path.realpath(copy)):
            continue
        holding = [space for space in spaces if folder_rules.inside(entry, space[2])]
        if not holding:
            continue
        ident, _name, folder = max(holding, key=lambda space: len(space[2]))
        if not _outside_copies(entry, folder):
            continue
        files = _files(entry, room)
        if files is None:
            too_many.add(ident)
            continue
        room -= len(files)
        found.setdefault(ident, []).extend(
            (os.path.relpath(file, folder).replace("\\", "/"), file)
            for file in files if _outside_copies(file, folder)
        )
    answer: list[tuple[str, list[str]]] = []
    for ident, name, folder in spaces:
        if ident not in found and ident not in too_many:
            continue
        files = found.get(ident, [])
        saved = _unchanged_in_last_save(folder, [rel for rel, _ in files])
        gone = sorted({rel for rel, whole in files if rel not in saved and not _kept_as_version(home, ident, rel, whole)})
        if ident in too_many:
            gone.append(TOO_MANY)
        if gone:
            answer.append((name, gone))
    return answer


# ── the check the guard runs ─────────────────────────────────────────────────


def _base(call: Call) -> str | None:
    try:
        return folder_rules.hermes_base(str(call.hook.get("task_id") or ""))
    except Exception:
        return None


def _resolve(call: Call) -> Callable[[str], str] | None:
    try:
        return folder_rules.hermes_resolve(str(call.hook.get("task_id") or ""))
    except Exception:
        return None


def _deleting(call: Call, tool: object, readable: Mapping, base: str | None, shown: str) -> Ask | None:
    found = deleted(tool, readable, base=base, resolve=_resolve(call) if tool == "patch" else None)
    if not found.paths and not found.unknown:
        return None
    if call.books is None:
        # Which Workspace a place is in cannot be read: everything named asks.
        named = [path for path in found.paths if os.path.lexists(path)]
        if not named and not found.unknown:
            return None
        return deleting({"": [*named, UNREAD_RECORDS]} if named else {}, unknown=found.unknown, command=shown)
    from . import teams

    try:
        copy = teams.worker_copy(call.books.store, call.task)
    except Exception:
        copy = None
    spaces = [(space.id, space.name, space.folder) for space in call.books.store.workspaces() if space.folder]
    gone = lost(found.paths, workspaces=spaces, home=call.home, copy=copy)
    # A word that cannot be told asks only for work in a Workspace's folder, outside any worker's copy.
    here = os.path.realpath(base) if base else ""
    in_a_folder = not here or (
        not (copy and folder_rules.inside(here, os.path.realpath(copy)))
        and any(folder_rules.inside(here, os.path.realpath(folder)) and _outside_copies(here, os.path.realpath(folder))
                for _, _, folder in spaces)
    )
    unknown = found.unknown if in_a_folder else []
    if not gone and not unknown:
        return None
    return deleting(dict(gone), unknown=unknown, command=shown)


def check(call: Call) -> Ask | None:
    """Phase 3's rule check: a card when the call installs, or deletes what could not be brought back."""
    tool, readable = _typed(call.tool, call.args)
    if tool not in ("terminal", "patch", "skill_manage", "manage_catalog", "manage_connections"):
        return None
    shown = _command(readable) if tool == "terminal" else sends._shown(str(call.tool), call.args or {})
    base = _base(call) if tool in ("terminal", "patch") else None
    asks: list[Ask] = []
    scope = installs(tool, readable, base=base)
    if scope:
        asks.append(installing(scope, command=shown))
    if tool in ("terminal", "patch"):
        removal = _deleting(call, tool, readable, base, shown)
        if removal is not None:
            asks.append(removal)
    return joined(asks)


def at_a_glance(tool: object, args: object) -> Ask | None:
    """When the guard itself failed: an install, or any delete, read without looking at the disk."""
    try:
        tool, readable = _typed(tool, args)
        shown = _command(readable) if tool == "terminal" else str(tool)
        scope = installs(tool, readable)
        if scope:
            return installing(scope, command=shown)
        found = deleted(tool, readable, base=None, resolve=lambda path: path)
        if found.paths or found.unknown:
            return deleting({}, unknown=[*found.paths, *found.unknown], command=shown)
    except Exception:
        return Ask(kind="install", headline="Joyfillia could not read this step", body=sends.UNREADABLE, command=str(tool))
    return None
