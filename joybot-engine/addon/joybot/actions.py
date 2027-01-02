"""Which terminal and file steps delete or install, and the four kinds of card: spending, deleting,
installing and a first saved login. Also the guard's seam: what a rule check is given (`Call`) and
what it answers (`Ask`, `Refuse` or None). Phases that follow add a check of their own to the
guard's `RULES` and build their cards here.

The net and the wall (ledger, 23 and 24 November 2026). Reading a command is a net, not a wall: a shell
can run any program and a program can delete, so no list of spellings is ever finished. The wall: before
an Agent's terminal step, the unsaved work of each Workspace it can reach (`reaches`) is kept, by git in a
hidden save (`history.keep_unsaved`), or as versions for a folder with no history (`versions.py`), so the
Owner can bring it back whatever the command did. A step whose hidden save could not be made is asked
about (`unkept`). For installs the wall is the Low level a key's Agent runs at, and a plan's own box.

The net is for commands written the ordinary way. What this module reads whole (plain commands joined
by `;`, `&&`, `||`, `|`, `&` or a new line) it judges exactly. A form it does not read whole (a block,
`eval`, a script handed to a shell, a substitution, a variable) asks when a delete or install word
stands in it, saying it cannot tell which files. A page or a file's text being written (a
here-document or quoted words handed to a program of `PRINTERS`) is not read as commands; the same
text handed to a shell or an interpreter is. A command over `MOST_READ` (8 KB) is not read at all:
it asks.

What the net does not read, and the wall covers (review 066, re-check 2, finding 3): a program named
through a variable, an alias, a pattern or an escape (`$a$b`, `/bin/r?`, `$'\x72\x6d'`); text decoded
and run (`base64 -d | sh`); a delete inside an interpreter's code (`python -c "os.remove(…)"`); a file
overwritten (`> draft.txt`, `mv a draft.txt`). What git ignores, a file whose name says it holds
secrets, and in a folder with no history a file that is not text or larger than a version holds, lost
that way is gone with no card: a known cost of the ruling.

A delete is seen by its program (`rm`, `del`, `Remove-Item` and their kin, `DELETE_WORDS`). An install
is a program for the whole computer or for the Owner, a skill, a plugin or a connector; a project's own
packages inside its folder are not (design, choice 15). Deleting asks only when a file could not be
brought back: it is not in the folder's last save, or its last hidden save, unchanged (`history.py`),
and no version kept holds what it holds now (`versions.py`). Inside a worker's copy it never asks. A word that cannot be told
asks wherever the work starts.

Whether a connector call spends is `apps.py`'s, whether a browser step spends is `browser_rules.py`'s;
each raises the spending card made here (`spending`), which nobody can switch off.
"""

from __future__ import annotations

import fnmatch
import functools
import glob
import json
import os
import re
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from . import bash_made, bash_names
from . import folder as folder_rules
from . import handed
from . import history as _history
from . import outside as sends
from . import versions as version_rules
from .shown import visible
from .written import Written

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
    words: Written | None = None  # what it would write into a file Agents follow: shown whole, never cut (brief 368)
    refused: str = ""   # what the Agent is told where nobody can answer; '': `refusal(kind)`


@dataclass(frozen=True)
class Refuse:
    """The call does not run. `message` is what the Agent is told."""

    message: str


Verdict = Ask | Refuse | None
Rule = Callable[[Call], Verdict]


def also_asks(headline: str, to: str = "") -> str:
    """The line under a card's headline that names a second question about the same call."""
    return f"It also asks: {headline}" + (f": {to}" if to else "")


def joined(asks: Sequence[Ask]) -> Ask | None:
    """One card for everything the checks asked about one call. A spend heads it; the others are
    named under it in the order of the checks. None when nothing asked."""
    if not asks:
        return None
    ordered = sorted(asks, key=lambda ask: ask.kind != "spend")
    first, rest = ordered[0], ordered[1:]
    if not rest:
        return first
    also = "\n".join(also_asks(ask.headline) for ask in rest)
    commands = [ask.command for ask in ordered if ask.command]
    return replace(first, body=also + ("\n" + first.body if first.body else ""), command=commands[0] if commands else "",
                   words=next((ask.words for ask in ordered if ask.words is not None), None))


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


def _shown_name(name: str) -> str:
    """A file name on the card, each character that would add a line, turn the text around or hide written
    as "?": the one list of what the Owner cannot see (`shown.visible`)."""
    return visible(name, mark="?")


_DRAWN = {"\n": "[new line]", "\r": "[return]", "\t": "[tab]"}


def drawn(text: str) -> str:
    """Text with each mark that would add a line to the card or turn its text around drawn by its name: `[new line]`,
    `[tab]`, `[U+202E]` (review 199), by the one list of what the Owner cannot see (`shown.visible`)."""
    return visible("".join(_DRAWN.get(c, c) for c in text))


_PART_MOST = 300
"""The most of the part that cannot be read a card shows, when the whole command does not fit."""


def _shown_command(command: str) -> str:
    """The command as the card shows it: whole, its marks drawn by name; past what a card holds, its first part and a
    plain line saying how much is not shown."""
    shown = drawn(command.strip())
    if len(shown) <= sends.CARD_BODY_MAX:
        return shown
    head = shown[: sends.CARD_BODY_MAX - 60]
    return f"{head} … ({len(shown) - len(head)} more characters not shown)"


def deleting(
    lost: Mapping[str, Sequence[str]], *, unknown: Sequence[str] = (), command: str = "", where: str = "",
) -> Ask:
    """The card for a delete that cannot be undone: the files of each Workspace that could not be
    brought back, and the words of the command that cannot be told to name a file. `where`: the
    Workspace the work runs in, named when the files cannot be."""
    counted = sum(1 for files in lost.values() for name in files if name not in (TOO_MANY, UNREAD_RECORDS))
    places = [name for name in lost if name]
    exact = counted and not unknown and not any(TOO_MANY in files or UNREAD_RECORDS in files for files in lost.values())
    what = f"{counted} file{'' if counted == 1 else 's'}" if exact else "files"
    in_where = f" in {places[0]}" if len(places) == 1 else f" in {len(places)} Workspaces" if places else ""
    if not lost and unknown:
        headline = f"Delete files in {where} that Joyfillia cannot name" if where else "Delete files Joyfillia cannot name"
    else:
        headline = f"Delete {what}{in_where}"
    lines: list[str] = []
    if lost:
        lines.append("These cannot be brought back from the last save or an earlier version:")
        listed = [_shown_name(f"{name}: {file}" if len(lost) > 1 and name else file)
                  for name, files in lost.items() for file in files]
        lines += listed[:_MOST_LISTED]
        # Always said, so a list cut short is never read as the whole of it.
        if len(listed) > _MOST_LISTED:
            lines.append(f"and {len(listed) - _MOST_LISTED} more not listed")
        else:
            lines.append(f"All {len(listed)} file{' is' if len(listed) == 1 else 's are'} listed.")
    if unknown:
        lines.append("Joyfillia cannot tell which files these name: " + " ".join(_shown_name(word) for word in unknown))
    to = places[0] if len(places) == 1 else "" if places else where
    return Ask(kind="delete", headline=headline, to=to, body="\n".join(lines), command=command)


UNKEPT = "Joyfillia could not keep a copy of the unsaved work in this folder first."
"""Said on the delete card when the wall's hidden save (`history.keep_unsaved`) ran out of time or failed."""


def unkept(workspaces: Sequence[str], *, command: str = "") -> Ask:
    """The card for a terminal step that runs before the wall could keep the unsaved work of the
    Workspaces named ('' when which cannot be told). Where nobody can answer it is refused, as a delete."""
    named = [name for name in dict.fromkeys(workspaces) if name]
    where = f" in {named[0]}" if len(named) == 1 else f" in {len(named)} Workspaces" if named else ""
    lines = [UNKEPT]
    if len(named) > 1:
        lines.append("Workspaces: " + ", ".join(_shown_name(name) for name in named))
    lines.append("What this command deletes or changes there may not come back. Approve only if you expected it.")
    return Ask(kind="delete", headline=f"Run a command{where} before its unsaved work is kept",
               to=named[0] if len(named) == 1 else "", body="\n".join(lines), command=command)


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
    "folder": (  # `instructions.check`: the one rule check whose card is a change in a Workspace's folder
        "JoyBot: a file that Agents read as instructions is not changed from a schedule, a Task, or while approvals "
        "are switched off, because nobody is there to approve it. Do not try another way. Say what you wanted to "
        "change in it and why, so the Owner can decide."
    ),
}


def refusal(kind: str) -> str:
    """What the Agent is told when a card of that kind cannot be answered by anyone."""
    return _REFUSALS.get(kind, _REFUSALS["install"])


# ── what the Owner is shown ──────────────────────────────────────────────────


def as_send(ask: Ask, also: sends.Send | None = None) -> sends.Send:
    """The card as the guard keeps and shows any request. `also`: a send or a change outside the
    folder the same call makes, named first under the headline so a cut cannot drop it; not when the card asks the same
    already (the skills, held here and by `instructions.check`, brief 368)."""
    lines = ask.body.split("\n")
    said = "" if also is None else also_asks(also.headline, also.to)
    if also is not None and also.headline.strip():
        lines = [line for line in lines if line != also_asks(also.headline)]
    body = "\n".join(lines)
    if also is not None and said not in lines and (ask.headline, ask.to) != (also.headline, also.to):
        if also.kind != "folder":
            line = "It also sends something outside: " + sends.summary(also)
        elif also.headline.strip():
            line = said
        else:
            line = f"It also changes something outside the Workspace's folder: {also.to}"
        body = line + ("\n" + body if body else "")
    words = ask.words if ask.words is not None or also is None else also.words
    return sends.Send(kind=ask.kind, to=ask.to, subject="", body=body, command=ask.command, headline=ask.headline, words=words)


def summary(send: sends.Send, redact: Callable[[str], str] | None = None) -> str:
    """One line for the list: the headline for the four kinds, as `outside.summary` for the rest."""
    if send.kind not in KINDS:
        return sends.summary(send, redact)
    line = sends._one_line(send.headline)
    if redact is not None:
        line = sends._checked(line, redact)
    return line if len(line) <= sends.SUMMARY_MAX else line[: sends.SUMMARY_MAX - 1] + "…"


def card_text(send: sends.Send, redact: Callable[[str], str], request_number: int | None = None) -> str:
    """What the engine's approval card shows. Its first line is the send's (`outside.CARD_MARK`), or the cannot-read
    card's own (`outside.card_mark`): the plugin answers from Approvals only cards whose first line it knows. The
    request's line comes last."""
    if send.kind not in KINDS:
        return sends.card_text(send, redact, request_number)
    lines = [sends._checked(sends._one_line(send.headline), redact)]
    if send.body.strip():
        lines.append(sends._cut(sends._checked(send.body.strip(), redact), sends.CARD_BODY_MAX))
    lines += sends.words_shown(send, redact)
    if send.command.strip():
        lines.append("It runs: " + _shown_command(sends._checked(send.command.strip(), redact)))
    if request_number is not None:
        lines.append(f"{sends.REQUEST_LINE}{request_number}")
    return sends.card_mark(send) + "\n" + "\n".join(lines)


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


MOST_READ = 8 * 1024
"""The longest command read, in characters: no ordinary command is that long (send back 2 of brief 085).
A longer one is not read at all: it asks (`TOO_LONG`)."""
TOO_LONG = Ask(
    kind="install", headline=sends.CANNOT_READ_HEADLINES[1],
    body="Joyfillia reads a command of at most 8 KB. Approve only if you expected this one.",
)


CANNOT_READ = sends.CANNOT_READ_HEADLINES[0]
"""The headline of the card for a step that hands on what cannot be read (`handed.untold`, brief 184)."""


def cannot_read(tool: object, args: object, *, base: str | None = None) -> Ask | None:
    """The card for a terminal step, or a command typed into a running program, that no rule can read: too long
    (`TOO_LONG`), or handing another shell or program what cannot be read (an encoded command, a line in a variable,
    a shell fed its commands, a one-liner, a script that cannot be opened: `handed.untold`). None when it can be read.
    `base`: the folder the work runs in, where a script it runs is read from."""
    tool, readable = _typed(tool, args)
    if tool != "terminal":
        return None
    text = _command(readable)
    if len(text) > MOST_READ:
        return replace(TOO_LONG, command=text)
    here = handed.working_folder(readable, base)
    why, part = handed.remembered(("reading", text, here), lambda: handed.reading(text, here))
    why = why or bash_made.made_then_run(text, here)  # a file the line makes, run by any spelling (brief 343)
    answer = None
    if why:
        # Past what a card holds it shows the command's first part: the part that cannot be read is named.
        fits = len(drawn(text.strip())) <= sends.CARD_BODY_MAX
        named = f" The part it cannot read: {drawn(part)[:_PART_MOST]}." if part and not fits else ""
        answer = Ask(kind="install", headline=CANNOT_READ, command=text,
                     body=f"Joyfillia cannot tell what it would do: {why}.{named} Approve only if you expected it.")
    return answer


one_call = handed.one_call
"""While the guard judges one tool call (`handed.one_call`): the guard asks `cannot_read` twice (its own look and the
rule check) and the reading has a deadline of its own, so the second answer is the first (review 199)."""


def unread(tool: object, args: object, *, base: str | None = None) -> bool:
    """Whether a terminal step, or a command typed into a running program, is read by no rule (`cannot_read`)."""
    return cannot_read(tool, args, base=base) is not None


_UNREADABLE_WORD = re.compile(r"[$%`]|\{\}|^@")


# ── the tripwire, and what counts as a simple command ────────────────────────
# A command is judged exactly only when all of it is understood (`_simple`). Any other command that
# names a delete or an install anywhere in its text, also inside quotes, blocks, here-strings and
# substitutions, asks (`_tripwire`). Listing every way a shell can spell a delete cannot be finished.

DELETE_WORDS = frozenset({"rm", "rmdir", "del", "erase", "rd", "unlink", "shred", "remove-item", "ri", "srm", "rimraf",
                          "trash", "trash-put"})
"""The programs that delete, in both shells, with their short names. Also, in `_tripwire`: `git clean`,
`find -delete`, `rsync --delete` and `--remove-source-files`, `robocopy /MIR`, `/PURGE` and `/MOV`,
`gio trash`, `tar --remove-files`, `zip -m` and `7z -sdel`."""
INSTALL_WORDS = frozenset({
    "winget", "choco", "chocolatey", "cinst", "scoop", "msiexec", "apt", "apt-get", "dnf", "yum", "zypper", "apk",
    "brew", "snap", "flatpak", "pacman", "pipx", "gem", "dism", "mshta", "regsvr32", "npx", "pnpx", "bunx", "uvx",
    "dlx", "install-module", "install-package", "install-script", "install-psresource", "install-packageprovider",
    "add-appxpackage", "add-appxprovisionedpackage", "enable-windowsoptionalfeature", "add-windowscapability",
    "install-windowsfeature",
})
"""The programs that install, and the run-a-package-now runners. Also, in `_tripwire`: `install` or `add`
beside a package manager, a package file (`.msi`...), and a fetch beside anything that runs a script."""
_MANAGERS = frozenset({"pip", "pip3", "npm", "pnpm", "yarn", "bun", "cargo", "go", "dotnet", "uv", "hermes", "nvm",
                       "volta", "pyenv", "rustup", "mise", "asdf", "fnm", "rbenv", "nodenv", "conda", "mamba",
                       "micromamba", "deno", "composer", "nix-env"})
"""Programs that install when given an install word (`_INSTALL_VERBS`); `_install_scope` reads them exactly."""
_INSTALL_VERBS = frozenset({"install", "add", "create", "require", "exec", "--install-extension", "--install"})
_FETCH_WORDS = frozenset({"curl", "wget", "irm", "iwr", "invoke-restmethod", "invoke-webrequest", "downloadstring",
                          "downloadfile", "downloaddata", "start-bitstransfer"})
_SCRIPT_RUNNERS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd", "iex",
                             "invoke-expression", "invoke-command", "icm", "scriptblock", "eval", "source", "busybox",
                             "python", "python3", "py", "node", "nodejs", "perl", "ruby", "php", "deno", "bun", "lua",
                             "rscript", "mshta", "wscript", "cscript"})
_CONTINUATION = re.compile(r"[\\`^]\r?\n")
_ESCAPES = re.compile(r"[\\'\"`^]")
_EXECUTABLE = re.compile(r"\.(exe|cmd|bat|ps1|com)$")


def _tokens(text: str) -> set[str]:
    """Every word of a text, line continuations undone, read both with escapes and quotes taken out
    (`r\\m`, `r''m`, `` r`m `` are `rm`) and with them as breaks (`C:\\tools\\rm.exe` holds `rm`); and, where
    bash decodes a quote (`$'\\x72m'`), each word as the reader names it (`handed.pieces`, review 344 point 4)."""
    text = _CONTINUATION.sub("", text)
    found = {word.lower() for words in handed.commands(text) for word in words} if "$'" in text or '$"' in text else set()
    text = text.lower()
    for variant in (_ESCAPES.sub("", text), _ESCAPES.sub(" ", text)):
        for token in re.findall(r"[a-z0-9_.\-]+", variant):
            found |= {token, _EXECUTABLE.sub("", token), token.strip(".")}
    return found


def _tripwire(text: str) -> tuple[bool, bool]:
    """Whether a word that deletes, and one that installs, appears anywhere in the text."""
    tokens = _tokens(text)
    deletes = bool(tokens & DELETE_WORDS) or "-delete" in tokens or (
        "git" in tokens and "clean" in tokens) or ("rsync" in tokens and any(
            t.startswith("--del") or t == "--remove-source-files" for t in tokens)) or (
        "robocopy" in tokens and bool(tokens & {"mir", "purge", "mov", "move"})) or (
        "gio" in tokens and bool(tokens & {"trash", "remove"})) or ("tar" in tokens and "--remove-files" in tokens) or (
        "zip" in tokens and any(t == "--move" or re.match(r"^-[a-z0-9]*m", t) for t in tokens)) or (
        "7z" in tokens and "-sdel" in tokens)
    installs = bool(tokens & INSTALL_WORDS) or (bool(tokens & _MANAGERS) and bool(tokens & _INSTALL_VERBS)) or (
        bool(tokens & {"dpkg", "rpm"}) and any(re.match(r"^-[a-z]*[iuf]", t) or t == "--install" for t in tokens)) or (
        "--install-extension" in tokens) or ("nix" in tokens and {"profile", "install"} <= tokens) or (
        bool(tokens & _JS_MANAGERS) and any(t.startswith("--global") or re.match(r"^-[a-z]*g[a-z]*$", t) for t in tokens)) or any(
        token.endswith(_PACKAGES) for token in tokens) or (
        bool(tokens & _FETCH_WORDS) and bool(tokens & _SCRIPT_RUNNERS) and _from_the_web(text))
    return deletes, installs


def _from_the_web(text: str) -> bool:
    """Whether a text fetches from somewhere other than this computer: a fetch command that names a place
    elsewhere, or none it can be told from, or a fetch word anywhere but as a command's program
    (`DownloadString`, a fetch inside a script handed to a shell)."""
    found = len(_FETCHES.findall(text))
    local = 0
    for piece in _lex(text) if found else []:
        command = _through(piece.words) or _UNSEEN
        if command.words and folder_rules._program(command.words[0]) in _FETCH_WORDS:
            if _fetches_the_web(command.words):
                return True
            local += 1
    return found > local


_KEYWORDS = frozenset({
    "if", "then", "else", "elif", "fi", "for", "while", "until", "do", "done", "case", "esac", "function", "select",
    "foreach", "foreach-object", "%", "where-object", "?", "!", ".", "source", "eval", "invoke-command", "icm",
    "invoke-expression", "iex", "start-job", "trap", "try", "catch", "finally", "switch", "param", "begin", "process",
    "end", "coproc", "{", "}", "[[",
})
"""First words that open a block, run a string, or run in the current shell: never a simple command."""
_NOT_SIMPLE_TEXT = re.compile(r"\$|`|<<|<\(|>\(|@['\"(]|%[A-Za-z_]\w*%")
_SIMPLE_JOINS = frozenset({"", ";", "\n", "&&", "||", "|", "&"})
_TILDE_KNOWN = re.compile(r"^~([\\/]|$)")


# ── text that is written or printed, not run ─────────────────────────────────
# A page or a file's text an Agent writes is not read as commands (ledger, 23 November 2026): the body of
# a here-document and the quoted words handed to a program that only writes or prints them. Text handed
# to a shell, an interpreter, `eval`, a pipe, or a substitution that is run, is read.

PRINTERS = frozenset({"cat", "tee", "echo", "printf", "write-output", "write-host", "set-content", "add-content",
                      "out-file"})
"""The programs that only write or print the text they are handed."""
_FREE_BEFORE = frozenset({"", ";", "\n", "&&", "||", "&"})
_HEREDOC = re.compile(r"<<(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([A-Za-z0-9_.\-]+))")
_RUNS_INSIDE = re.compile(r"\$\(|`")


_HEAD = 400
"""How far into a command its program and git's verb are looked for: the rest is never sliced again."""
_PIPES_ON = re.compile(r"(?<!\|)\|(?!\|)|[<>]\(")


@dataclass
class _Frame:
    """Where the scanner is: a command context (`root`, `subst` for `$(`, `tick` for a backtick, `group`
    for `(`), or a quote (`dq`, `sq`). A command context keeps the command it is in."""

    kind: str
    start: int = 0               # where its current command starts
    before: str = ""             # what stood before that command
    spans: list[tuple[int, int]] = field(default_factory=list)  # quoted text of that command, maskable
    runs: bool = False           # that command holds a substitution that is run, a group, `>(` or `<(`
    opened: int = 0              # where a quote or a substitution opened


@dataclass
class _Marker:
    """A here-document's marker, waiting for the end of its line."""

    match: re.Match
    frame: _Frame
    enclosing: _Frame | None     # inside a substitution: the command context around it
    piped: bool = False          # its command already ran a group, a substitution or `>(` when it was met


_HEAD_WORDS = 8


def _head(text: str, start: int, end: int) -> list[str]:
    """The first words (at most `_HEAD_WORDS`) of the command written from `start` to `end`, past
    `NAME=value`."""
    words = text[start:min(end, start + _HEAD)].split(None, _HEAD_WORDS)
    return [word for word in words[:_HEAD_WORDS] if not _assignment(word)]


def _program_of(words: list[str]) -> str:
    return folder_rules._program(words[0]) if words and words[0][:1] not in "'\"" else ""


def _takes_text(text: str, frame: _Frame | None, at: int) -> bool:
    """Whether a substitution opened at `at` in the command of `frame` gives text to a printer or to git's
    message (`git commit -m "$(cat <<'EOF' … EOF)"`), not a command, a value git runs, or a name."""
    if frame is None or frame.kind != "root" or frame.runs:
        return False
    words = [word for word in _head(text, frame.start, at) if word not in ('"', "'")]
    program = _program_of(words)
    if not words:
        return False
    if program in PRINTERS:
        return True
    if program != "git":
        return False
    verbs = [word for word in words[1:] if not word.startswith("-")]
    return verbs[:1] in (["commit"], ["tag"]) and not any(
        word in ("-c", "--config-env") or word.startswith("--config-env=") for word in words[:words.index(verbs[0])])


def _written(text: str) -> list[tuple[int, int]]:
    """The places of the text that are only written or printed, in one pass: each here-document's marker
    and body handed to a program of `PRINTERS` whose output is not run, and the quoted words of such a
    program's command at the top of the line. Quotes, `$(…)` inside double quotes and backticks are
    followed, so that text which runs is never taken for text."""
    regions: list[tuple[int, int]] = []
    stack = [_Frame("root")]
    pending: list[_Marker] = []
    line_piped = False  # the line of the markers waiting pipes the output on, or runs a group or `>(`
    index, length = 0, len(text)

    def command_ends(frame: _Frame, after: str) -> None:
        if (frame.kind == "root" and frame.spans and frame.before in _FREE_BEFORE and not frame.runs
                and after not in ("|", "|&") and _program_of(_head(text, frame.start, index)) in PRINTERS):
            regions.extend(frame.spans)
        frame.spans, frame.runs = [], False

    while index < length:
        frame, ch = stack[-1], text[index]
        if frame.kind == "sq":
            if ch == "'":
                stack.pop()
                stack[-1].spans.append((frame.opened + 1, index))
            index += 1
            continue
        if frame.kind == "dq":
            if ch == "\\":
                index += 2
            elif ch == '"':
                stack.pop()
                if not frame.runs:
                    stack[-1].spans.append((frame.opened + 1, index))
                index += 1
            elif text.startswith("$(", index) or ch == "`":
                frame.runs = True
                outer = stack[-2]
                outer.runs = outer.runs or not _takes_text(text, outer, frame.opened)
                step = 2 if ch == "$" else 1
                stack.append(_Frame("subst" if ch == "$" else "tick", start=index + step, opened=frame.opened))
                index += step
            else:
                index += 1
            continue
        # A command context.
        if ch == "\\":
            index += 2
        elif ch in "'\"":
            stack.append(_Frame("sq" if ch == "'" else "dq", opened=index))
            index += 1
        elif ch == "@" and text[index + 1:index + 2] in ("'", '"') and text[index + 2:index + 3] in ("\n", "\r"):
            end = text.find("\n" + text[index + 1] + "@", index)  # a PowerShell here-string
            end = length if end < 0 else end
            if text[index + 1] == "'" or not _RUNS_INSIDE.search(text, index, end):
                frame.spans.append((index + 2, end))
            else:
                frame.runs = True
            index = end + 3
        elif text.startswith("<<", index) and not text.startswith("<<<", index) and text[index - 1:index] != "<" and (
                marker := _HEREDOC.match(text, index)):
            enclosing = next((outer for outer in reversed(stack[:-1]) if outer.kind not in ("dq", "sq")), None)
            pending.append(_Marker(marker, frame, enclosing, piped=frame.runs))
            index = marker.end()
        elif text.startswith("$(", index) or (ch == "`" and frame.kind != "tick"):
            frame.runs = frame.runs or not _takes_text(text, frame, index)
            step = 2 if ch == "$" else 1
            stack.append(_Frame("subst" if ch == "$" else "tick", start=index + step, opened=index))
            index += step
        elif ch == "(" or text.startswith((">(", "<("), index):
            frame.runs = True
            line_piped = line_piped or bool(pending)
            index += 1 if ch == "(" else 2
            stack.append(_Frame("group", start=index, opened=index))
        elif (ch == ")" and frame.kind in ("subst", "group")) or (ch == "`" and frame.kind == "tick"):
            stack.pop()
            index += 1
        elif ch == "\n" and pending:
            index = _bodies(text, index, pending, regions, piped=line_piped)
            pending, line_piped = [], False
        elif ch in ";\n&|":
            doubled = ch in "&|" and text[index + 1:index + 2] == ch
            joint = ch * 2 if doubled else ch
            if joint == "|":
                line_piped = line_piped or bool(pending)
            command_ends(frame, joint)
            index += 2 if doubled else 1
            frame.start, frame.before = index, joint
        else:
            index += 1
    del stack[1:]  # an unclosed quote or substitution: nothing in it was taken for text
    command_ends(stack[0], "")
    return regions


def _bodies(text: str, line_end: int, pending: list[_Marker], regions: list[tuple[int, int]], *, piped: bool) -> int:
    """Read the bodies of the here-documents whose markers stand on the line ending at `line_end`, in
    order; where scanning goes on: the end of the last body's end line. A body and its marker are text
    (added to `regions`) only when the line holds that one marker, the program it is handed to is a
    printer, nothing on its line pipes the output on, the body runs nothing (`$(…)` or a backtick in a
    body whose end word is not quoted), and, inside a substitution, that substitution gives text
    (`_takes_text`) and nothing after the body pipes it on."""
    at = line_end + 1
    for waiting in pending:
        match = waiting.match
        dash, word = match.group(1), next(group for group in match.groups()[1:] if group is not None)
        quoted = match.group(4) is None or "\\" in match.group(0)
        body, body_end, resume = at, len(text), len(text)
        while at < len(text):
            stop = text.find("\n", at)
            stop = len(text) if stop < 0 else stop
            line = text[at:stop]
            if (line.lstrip("\t") if dash else line) == word:
                body_end, resume = at, stop
                at = stop + 1
                break
            at = stop + 1
        frame = waiting.frame
        text_only = (
            len(pending) == 1 and not waiting.piped and not piped
            and _program_of(_head(text, frame.start, match.start())) in PRINTERS
            and (quoted or not _RUNS_INSIDE.search(text, body, body_end))
        )
        if frame.kind in ("subst", "tick"):
            after = text.find("\n", resume + 1)
            text_only = text_only and _takes_text(text, waiting.enclosing, frame.opened) and not _PIPES_ON.search(
                text, resume, len(text) if after < 0 else after)
        elif frame.kind != "root":
            text_only = False
        if text_only:
            regions += [(match.start(), match.end()), (body, resume)]
        if resume == len(text):
            return resume
    return resume


@functools.lru_cache(maxsize=16)  # the rules of one step read its line several times
def _as_commands(text: str) -> str:
    """The command line with what is only written or printed taken out (`_written`)."""
    regions = sorted(_written(text))
    if not regions:
        return text
    kept, at = [], 0
    for start, end in regions:
        if start >= at:
            kept.append(text[at:start])
            at = end
    kept.append(text[at:])
    return "".join(kept)


def _unquoted(text: str) -> str:
    """The text with what is inside quotes blanked."""
    out, quote = [], ""
    for ch in text:
        if quote:
            quote = "" if ch == quote else quote
            out.append(" ")
        elif ch in "'\"":
            quote = ch
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


@functools.lru_cache(maxsize=16)
def _simple(text: str, depth: int = 0) -> bool:
    """Whether every part of a command line is understood: plain commands joined by `;`, `&&`, `||` or a
    pipe; no block, no `eval`, no substitution or variable, no here-string, no shell reading a script
    from a pipe or a here-string, no nested shell deeper than read, no tilde form not expanded, no
    escape that hides a program's name, and every working-folder option read."""
    if depth > folder_rules._MAX_DEPTH or _CONTINUATION.search(text) or _NOT_SIMPLE_TEXT.search(text):
        return False
    if _escaped_quote(text):
        return False  # a shell that does not take `\\'` as a letter reads another line (review 093, finding 7)
    if any(mark in _unquoted(folder_rules._PARENTHESISED.sub(r" \1 ", text)) for mark in "{}()"):
        return False
    for piece in _lex(text):
        if piece.before not in _SIMPLE_JOINS:
            return False
        words = piece.words
        if not words:
            continue
        command = _through(words)
        if command is None:
            return False
        plain = [word for word in words if not folder_rules._GIT_PLACE.match(word) and not _assignment(word)]
        if plain and folder_rules._program(plain[0]) in _KEYWORDS:
            return False
        if any(word.startswith("~") and not _TILDE_KNOWN.match(word) for word in words):
            return False
        if not command.words:
            continue
        first = command.words[0]
        program = folder_rules._program(first)
        unescaped = folder_rules._program(first.replace("\\", ""))
        if "\\" in first and unescaped != program and unescaped in (
                DELETE_WORDS | INSTALL_WORDS | handed.SHELLS | _KEYWORDS | _MANAGERS):
            return False  # `r\\m`: an escape that hides a program's name, not a Windows folder
        if program in _KEYWORDS:
            return False
        handed_on = handed.read(words)
        if (handed_on.untold and not handed_on.from_file) or handed_on.reader:
            return False  # it cannot be read, or it reads its script from what it is fed
        if any(not _simple(line, depth + 1) for line in handed_on.lines):
            return False
        if program == "git" and any(
                word in ("--work-tree", "--git-dir", "--exec-path") or word.startswith(("--work-tree=", "--git-dir="))
                or "alias." in word.lower() for word in command.words[1:]):
            return False
        if words and folder_rules._program(words[0]) == "env" and any(
                word in ("-S", "--split-string") or word.startswith("--split-string=") for word in words):
            return False
    return True


_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _escaped_quote(text: str) -> bool:
    """Whether a backslash stands before a quote outside quotes: the Unix shells take it as a letter,
    PowerShell and `cmd` do not, so the line reads two ways."""
    quote, index = "", 0
    while index < len(text):
        ch = text[index]
        if quote:
            quote = "" if ch == quote else quote
        elif ch == "\\" and text[index + 1:index + 2] in ("'", '"'):
            return True
        elif ch in "'\"":
            quote = ch
        index += 1
    return False


def _assignment(word: str) -> bool:
    return bool(_ASSIGNMENT.match(word))


def _untold(text: str) -> str:
    """A command not fully understood, as it is named on the card."""
    line = " ".join(text.split())
    return line if len(line) <= 200 else line[:199] + "…"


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
_USER_MANAGERS = {"scoop": {"install", "update"}, "pipx": {"install", "inject", "upgrade", "reinstall", "run"}}
_SCOPED_INSTALLERS = {  # PowerShell: for the computer unless `-Scope CurrentUser`
    "install-module", "install-package", "install-script", "install-psresource", "install-packageprovider",
}
_WINDOWS_PARTS = {"enable-windowsoptionalfeature", "add-windowscapability", "install-windowsfeature",
                  "add-appxprovisionedpackage"}
_PACKAGES = (".msi", ".msix", ".msixbundle", ".appx", ".appxbundle")
_VERSION_MANAGERS = frozenset({"nvm", "volta", "pyenv", "rustup", "mise", "asdf", "fnm", "rbenv", "nodenv"})
_EDITORS = frozenset({"code", "code-insiders", "codium", "cursor"})
_JS_MANAGERS = {"npm", "pnpm", "yarn", "bun"}
_JS_INSTALLS = {"install", "i", "add", "link", "update", "upgrade", "up"}
_GLOBAL = {"-g", "--global", "--location=global"}
_FETCHES = re.compile(
    r"\b(curl|wget|irm|iwr|invoke-restmethod|invoke-webrequest|downloadstring|downloadfile|downloaddata|"
    r"start-bitstransfer)\b",
    re.IGNORECASE,
)
_RUNS_TEXT = re.compile(r"\b(iex|invoke-expression)\b|<\(", re.IGNORECASE)
_SCRIPT_SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd", "source", "."})
_INTERPRETERS = re.compile(r"^(python[\d.]*|py|node|nodejs|perl|ruby|php|deno|bun)$")


def _local_only(words: Iterable[str]) -> bool:
    """Whether the places named among the words are all on this computer (`localhost`, `127.0.0.1`...),
    and there is at least one. A word that may be a site elsewhere (`example.com`, `x.sh`) is not."""
    hosts = [sends._host(word) for word in words
             if "://" in word or sends._HOSTLIKE.match(word) or word.startswith(("127.", "[::1]"))]
    return bool(hosts) and all(host in sends._LOCAL_HOSTS or host.startswith("127.") for host in hosts)


def _fetches_the_web(words: list[str]) -> bool:
    """Whether a command is a fetch from somewhere other than this computer."""
    return bool(words) and folder_rules._program(words[0]) in _FETCH_WORDS and not _local_only(words[1:])


def _runs_from_the_web(text: str) -> bool:
    """Whether a command line fetches something from the web and runs a script in the same line: piped
    into a shell, an expression runner or an interpreter reading its script from what it is fed, run
    from a substitution (`sh -c "$(curl …)"`, `bash <(curl …)`), or downloaded and then run by a shell."""
    if not _FETCHES.search(text):
        return False
    if not _from_the_web(text):
        return False
    commands = _commands(text)
    if _RUNS_TEXT.search(text):
        return True
    for command in commands:
        words = command.words
        if not words:
            continue
        program = folder_rules._program(words[0])
        if program in _SCRIPT_SHELLS or words[0].startswith(("./", ".\\")) or _EXECUTABLE.search(words[0].lower()):
            return True  # run by a shell, or a file run straight after a fetch in the same line
        if _INTERPRETERS.match(program):
            flags = [word for word in words[1:] if word.startswith("-")]
            plain = [word for word in words[1:] if not word.startswith("-")]
            if "-m" not in flags and (not plain or "-" in words[1:] or {"-c", "-e"} & set(flags)):
                return True
    return False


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
    if _only_the_folder(words, base):
        return None  # `pip install -e .`: the project itself, from its own folder (review 114)
    has_path = "/" in program_word or "\\" in program_word
    return None if has_path and _inside_a_folder(program_word, base) else "computer"


_PIP_TAKES = frozenset({
    "-r", "--requirement", "-c", "--constraint", "-t", "--target", "--platform", "--python-version", "--implementation",
    "--abi", "--root", "--prefix", "--src", "--upgrade-strategy", "-C", "--config-settings", "--global-option",
    "-i", "--index-url", "--extra-index-url", "-f", "--find-links", "--progress-bar", "--log", "--proxy", "--retries",
    "--timeout", "--exists-action", "--trusted-host", "--cert", "--client-cert", "--cache-dir", "--report", "--python",
})


def _only_the_folder(words: list[str], base: str | None) -> bool:
    """Whether pip installs only folders inside the one the work runs in (`.`, `./pkg`, `-e .`), named as
    folders, from no list of requirements and no other index."""
    given = words[words.index(next(word for word in words if word.lower() == "install")) + 1:]
    named: list[str] = []
    skip = False
    for at, word in enumerate(given):
        if skip:
            skip = False
            continue
        option, eq, value = word.partition("=")
        if option in ("-e", "--editable"):
            named.append(value if eq else (given[at + 1] if at + 1 < len(given) else ""))
            skip = not eq
        elif option in _PIP_TAKES:
            return False  # a list, an index or a place of its own: judged as any install
        elif not word.startswith("-"):
            named.append(word)
    return bool(named) and all(
        word and (word.startswith((".", "/", "\\")) or "/" in word or "\\" in word) and "://" not in word
        and "+" not in word.split("/", 1)[0] and _inside_a_folder(word, base)
        and os.path.isdir(os.path.join(base or "", word))
        for word in named)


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
    if program in ("mshta", "regsvr32"):
        return "computer"
    if program in ("pnpm", "yarn", "bun") and plain[:1] in (["dlx"], ["x"]):
        return "user"
    if program in _JS_MANAGERS and (plain[:1] == ["create"] or (program == "npm" and plain[:1] in (["exec"], ["x"]))
                                    or (plain[:1] == ["init"] and len(plain) > 1)):
        return "user"  # a package fetched now and run: `npm create vite`, `npm init vite`, `npm exec`
    if program in _VERSION_MANAGERS and (plain[:1] == ["install"] or plain[:2] == ["toolchain", "install"]):
        return "user"
    if program in ("conda", "mamba", "micromamba"):
        return "user" if plain[:1] == ["install"] else None
    if program == "deno":
        if plain[:1] == ["install"]:
            return "user"
        return "user" if plain[:1] == ["run"] and any("://" in word for word in plain[1:]) else None
    if program == "nix-env":
        return "user" if any(word in ("--install", "-i") or re.match(r"^-i[A-Za-z]*$", word) for word in rest) else None
    if program == "nix":
        return "user" if plain[:2] == ["profile", "install"] else None
    if program in _EDITORS:  # in `_JUDGED`, not in `_MANAGERS`: "code" is an everyday word
        return "user" if any(word.startswith("--install-extension") for word in lowered) else None
    if program == "composer":
        return "user" if plain[:2] == ["global", "require"] else None
    if program == "dpkg":
        return "computer" if any(word in ("-i", "--install") for word in lowered) else None
    if program == "rpm":
        return "computer" if any(re.match(r"^-[iUF]", word) or word in ("--install", "--upgrade") for word in rest) else None
    if words[0].lower().endswith((".exe", ".msi")) and re.search(r"setup|install", program):
        return "computer"
    if program == "pipx" and plain[:1] == ["run"]:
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
        return "user" if plain[:2] in (["tool", "install"], ["tool", "run"]) else None
    if program in _JS_MANAGERS:
        if plain[:2] == ["global", "add"]:
            return "user"
        if plain and plain[0] in _JS_INSTALLS and any(
                word in _GLOBAL or word.startswith("--global") or re.match(r"^-[a-z]*g[a-z]*$", word) for word in lowered):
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


_SKILL_WRITES = frozenset({"create", "write_file", "edit", "patch"})
_READING_ACTIONS = ("list", "search", "status", "get", "show", "read", "find")


def installs(tool: object, args: object, *, base: str | None = None) -> str | None:
    """What a call installs, as who it is for: "computer", "user", "skill", "plugin" or "connector".
    None when it installs nothing seen, a project's own packages inside its folder included. `base`
    is the folder the work runs in, which tells a project's own pip from the computer's."""
    tool, readable = _typed(tool, args)
    if tool == "skill_manage":
        operations = readable.get("operations")
        given = operations if isinstance(operations, list) else [readable]
        # Editing an installed skill rewrites the instructions an Agent follows: it counts as installing one.
        made = any(isinstance(one, Mapping) and one.get("action") in _SKILL_WRITES for one in given)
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
    if len(text) > MOST_READ:
        return "computer"  # not read at all (`check` asks with TOO_LONG first)
    text = _as_commands(text)
    if not _simple(text):
        # Not all of it is understood: an install named anywhere in it asks.
        return "computer" if _tripwire(text)[1] else None
    if _runs_from_the_web(text) or _fetch_handed_on(text):
        return "computer"
    if _runs_now_fetching(text, base):
        return "user"
    for command in _commands(text, here=handed.working_folder(readable, base)):
        if command.words:
            scope = _install_scope(command.words, base)
            if scope:
                return scope
            program = folder_rules._program(command.words[0])
            known = program in _HARMLESS or program in _JUDGED or bool(_INTERPRETERS.match(program))
            if not known and _tripwire(" ".join(command.words[1:]))[1]:
                return "computer"  # a program not known runs an install it is handed
    return None


_RUNS_NOW = frozenset({"npx", "pnpx", "bunx", "uvx"})
_JUDGED = (_MANAGERS | _EDITORS | {"nix", "dpkg", "rpm"} | INSTALL_WORDS | set(_SYSTEM_MANAGERS) | set(_USER_MANAGERS) | _SCOPED_INSTALLERS | _WINDOWS_PARTS
           | _JS_MANAGERS | {"pacman", "msiexec", "dism", "cinst", "cup", "gem", "add-appxpackage"})
"""Programs whose installs `_install_scope` reads exactly."""
_READERS = frozenset({
    "less", "more", "head", "tail", "cat", "grep", "egrep", "fgrep", "rg", "findstr", "select-string", "sls", "jq",
    "json_pp", "convertfrom-json", "out-host", "out-string", "out-null", "sort", "wc",
})
"""What a fetch may be piped into without counting as running it: a pager, a search, a JSON printer."""


def _runner_at(raw: list[str]) -> int | None:
    """Where `npx`, `pnpx`, `bunx` or `uvx` stands among the words, past `sudo` and the like; None when none."""
    for at, word in enumerate(raw):
        if _assignment(word) or word.startswith("-"):
            continue
        program = folder_rules._program(word)
        if program in _RUNS_NOW:
            return at
        if program not in handed.RUNNERS:
            return None
    return None


def _runs_now_fetching(text: str, base: str | None) -> bool:
    """Whether a run-now command of the line may fetch: all do, except `npx name` where `name` is already
    in `node_modules/.bin` of the folder it runs in or one above it (review 093, finding 8). A folder that
    cannot be followed (`cd` elsewhere, uncertain) fetches."""
    here = base
    for piece in _lex(text):
        raw = piece.words
        if not raw:
            continue
        program = folder_rules._program(raw[0])
        if program in _MOVERS or program in _BACK:
            plain = [word for word in raw[1:] if not word.startswith("-")]
            here = _place(plain[0], here) if plain and program in _MOVERS and here else None
            continue
        at = _runner_at(raw)
        if at is None:
            continue
        if folder_rules._program(raw[at]) != "npx" or not _installed_here(raw[at + 1:], here):
            return True
    return False


def _installed_here(given: list[str], here: str | None) -> bool:
    """Whether `npx` given these words runs a tool already in `node_modules/.bin`, with no version asked
    for and no package named to fetch."""
    if not here or any(word in ("-p", "--package") or word.startswith("--package=") for word in given):
        return False
    name = next((word for word in given if not word.startswith("-")), "")
    if not name or "@" in name.lstrip("@") or not re.fullmatch(r"[@A-Za-z0-9._/-]+", name) or ".." in name:
        return False
    tool = name.rsplit("/", 1)[-1]
    scoped = name.startswith("@")
    if scoped and not re.fullmatch(r"@[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", name):
        return False
    place = os.path.abspath(here)
    while True:
        modules = os.path.join(place, "node_modules")
        if any(os.path.isfile(os.path.join(modules, ".bin", tool + ending)) for ending in ("", ".cmd", ".ps1")) and (
                not scoped or _own_bin(os.path.join(modules, *name.split("/"), "package.json"), tool)):
            return True
        parent = os.path.dirname(place)
        if parent == place:
            return False
        place = parent


def _own_bin(manifest: str, tool: str) -> bool:
    """Whether the package whose `package.json` is at `manifest` gives the program `tool` itself: a scoped
    package's tool in `node_modules/.bin` may be another package's of the same name (review 093)."""
    try:
        with open(manifest, encoding="utf-8") as opened:
            given = json.load(opened).get("bin")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(given, str) or isinstance(given, dict) and tool in given


def _fetch_handed_on(text: str) -> bool:
    """Whether what a fetch prints is piped into anything but a reader."""
    fetched = False
    for piece in _lex(text):
        raw = piece.words
        if not raw:
            continue
        command = _through(raw) or _UNSEEN
        if not command.words:
            continue
        program = folder_rules._program(command.words[0])
        if piece.before == "|" and fetched:
            json_printer = bool(re.match(r"^python[\d.]*$|^py$", program)) and "json.tool" in command.words
            if program not in _READERS and not json_printer:
                return True
        fetched = _fetches_the_web(command.words) or (piece.before == "|" and fetched)
    return False


# ── deleting: what a step deletes ────────────────────────────────────────────

_DELETERS = frozenset({"rm", "del", "erase", "rmdir", "rd", "remove-item", "ri", "unlink", "shred", "rimraf", "trash",
                       "trash-put"})
_CMD_DELETERS = frozenset({"del", "erase", "rmdir", "rd"})
_CMD_SWITCH = re.compile(r"^/[A-Za-z?]{1,2}(:\S*)?$")
_PATH_PARAMETERS = ("-path", "-literalpath")
_VALUE_PARAMETERS = frozenset({"-include", "-exclude", "-filter", "-stream", "-credential"})
_GIT_TAKES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
_DELETED_BY_PATCH = re.compile(r"^\*\*\*\s*Delete\s+File:\s*(.+)$", re.MULTILINE)
_MOVERS = frozenset({"cd", "chdir", "pushd", "set-location", "sl", "push-location", "pushl"})
_BACK = frozenset({"popd", "pop-location", "popl"})
"""Go back to a folder Joyfillia does not follow: what runs after is in an uncertain folder."""
def _braces(word: str) -> bool:
    """Whether a word may be a brace expansion (`{a,b}`, `{1..3}`): it then names other words."""
    return "{" in word and "}" in word and ("," in word or ".." in word)


_MAKERS = (folder_rules._CHANGERS | {"git", "tee", "tee-object", "expand-archive", "7z"}) - _DELETERS
"""Programs that make, move or change names: a delete after one of them in the same line may take
a file that is not what Joyfillia sees now."""
MOST_MATCHES = 2000
"""The most places one pattern is expanded to. Beyond it, the pattern asks."""


@dataclass(frozen=True)
class Deleted:
    """What a step deletes: whole paths (a folder stands for everything in it), and the words that
    name something deleted that cannot be told."""

    paths: list[str]
    unknown: list[str]


def _is_parameter(word: str, names: Iterable[str]) -> bool:
    name = word.lower().split(":", 1)[0]
    return len(name) >= 3 and any(full.startswith(name) for full in names)


def _git_verb(words: list[str]) -> tuple[str, list[str]]:
    """git's verb and the words after it, past its own options."""
    index = 1
    while index < len(words) and words[index].startswith("-"):
        index += 2 if words[index] in _GIT_TAKES else 1
    rest = words[index:]
    return (rest[0].lower(), rest[1:]) if rest else ("", [])


def _deletes_unseen(program: str, words: list[str]) -> bool:
    """A program that deletes what Joyfillia cannot list: `git clean`, `robocopy /MIR` or `/PURGE`,
    `rsync --delete`, `find -delete`."""
    lowered = [word.lower() for word in words[1:]]
    if program == "git":
        verb, rest = _git_verb(words)
        return verb == "clean" and not any(word in ("-n", "--dry-run") or re.match(r"^-[a-z]*n", word) for word in rest)
    if program == "robocopy":
        return any(word in ("/mir", "/purge", "/mov", "/move") for word in lowered)
    if program == "rsync":
        return any(word == "--del" or word.startswith(("--delete", "--remove-source-files", "--remove-sent-files"))
                   for word in lowered)
    if program == "tar":
        return "--remove-files" in lowered
    if program == "zip":
        return any(word == "--move" or re.match(r"^-[a-z0-9]*m", word) for word in lowered)
    if program in ("7z", "7za", "7zr"):
        return "-sdel" in lowered
    return program == "find" and "-delete" in lowered


def _targets(program: str, words: list[str]) -> list[str] | None:
    """The words a deleting program is pointed at. None when the command deletes nothing."""
    if program == "git":
        verb, rest = _git_verb(words)
        if verb != "rm" or "--cached" in rest:
            return None
        return [word for word in rest if not word.startswith("-")]
    if program == "gio":
        plain = [word for word in words[1:] if not word.startswith("-")]
        return plain[1:] if plain[:1] in (["trash"], ["remove"]) else None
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
    # PowerShell takes a list (`Remove-Item a.txt, b.txt`), a Unix shell one name (`a.txt,b.txt`): both are named.
    named: list[str] = []
    for word in found:
        parts = [part for part in word.split(",") if part.strip()]
        named += [word, *parts] if len(parts) > 1 or word.endswith(",") else [word]
    return [word.rstrip(",") for word in named if word.rstrip(",")]


def _place(word: str, here: str | None) -> str | None:
    """A word as a whole path, from the folder the step runs in. None when it cannot be told."""
    word = word.strip()
    if not word or _UNREADABLE_WORD.search(word) or _braces(word):
        return None
    if word.startswith("~"):
        word = os.path.expanduser(word)
    if os.path.isabs(word) or re.match(r"^[A-Za-z]:[\\/]", word):
        return os.path.normpath(word)
    return None if here is None else os.path.normpath(os.path.join(here, word))


MOST_FOLDERS_WALKED = 2000
"""The most folders one pattern may look in, counted whether or not anything matches."""
MOST_PATTERN_SECONDS = 1.0
"""The most time one pattern may take."""


@dataclass
class _Walk:
    """What the patterns of one command line have spent: they share `MOST_FOLDERS_WALKED` and
    `MOST_PATTERN_SECONDS`, and a pattern met again is not walked again (review 093, finding 4)."""

    folders: int = 0
    started: float = field(default_factory=lambda: time.monotonic())  # read when made: a test can hold the clock
    seen: dict[str, list[str] | None] = field(default_factory=dict)


def _expanded(path: str, walk: _Walk | None = None) -> list[str] | None:
    """A pattern as the places it matches now, hidden ones too: PowerShell's `Remove-Item * -Force` takes
    `.git`, and with it the last save that would bring the other files back. A plain path as itself.
    None when the pattern matches more than `MOST_MATCHES`, or the patterns of the line look in more than
    `MOST_FOLDERS_WALKED` folders, or take more than `MOST_PATTERN_SECONDS`: the delete then asks."""
    if not any(mark in path for mark in "*?["):
        return [path]
    walk = walk if walk is not None else _Walk()
    if path not in walk.seen:
        walk.seen[path] = _walked(path, walk)
    return walk.seen[path]


def _walked(path: str, walk: _Walk) -> list[str] | None:
    drive, rest = os.path.splitdrive(path)
    rooted = rest[:1] in ("/", "\\")
    parts = [part for part in re.split(r"[\\/]", rest) if part]
    current = [drive + (os.sep if rooted else "")] if drive or rooted else [""]
    started = walk.started
    for index, part in enumerate(parts):
        last = index == len(parts) - 1
        walk.folders += len(current)
        if walk.folders > MOST_FOLDERS_WALKED or time.monotonic() - started > MOST_PATTERN_SECONDS:
            return None
        if not glob.has_magic(part):
            current = [os.path.join(place, part) for place in current]
            continue
        found: list[str] = []
        for place in current:
            if time.monotonic() - started > MOST_PATTERN_SECONDS:
                return None
            try:
                with os.scandir(place or ".") as entries:
                    for entry in entries:
                        if fnmatch.fnmatch(entry.name, part) and (last or entry.is_dir(follow_symlinks=False)):
                            found.append(os.path.join(place, entry.name))
            except OSError:
                continue
            if len(found) > MOST_MATCHES:
                return None
        current = found
    return sorted(os.path.normpath(place) for place in current if os.path.lexists(place))



_SPLIT_AT = ";\n&|()`"
_BEFORE_AN_ARROW = re.compile(r"^(?:\d|\*)?>?$")
_AN_ARROW_SO_FAR = re.compile(r"^(?:\d|\*)?>>?$")


@dataclass(frozen=True)
class _Piece:
    """One command of a line: its words, quotes taken out (`folder.py`'s way of cutting words), what
    stood before it (`|`, `||`, `&&`, `&`, `;`, a new line, `(`...), what stands after it, and how deep
    in parentheses it is."""

    words: list[str]
    before: str
    parens: int
    after: str = ""


def _lex(text: str) -> list[_Piece]:
    """A command line cut into commands and words in one pass, quotes honoured; nothing is run. Linear
    in the length of the line, however long one word is. An arrow starts a word of its own (`x>file`
    is `x` and `>file`); `2>&1`, `>|` and `>&` are one word; a quoted path in parentheses is that path."""
    text = folder_rules._PARENTHESISED.sub(r" \1 ", text)
    pieces: list[_Piece] = []
    words: list[str] = []
    word: list[str] = []
    started, quote, before, depth, index = False, "", "", 0, 0
    while index < len(text):
        ch = text[index]
        index += 1
        if quote:
            if ch == quote:
                quote = ""
            else:
                word.append(ch)
        elif ch == "\\" and text[index:index + 1] in ("'", '"'):
            word.append(text[index])  # `'it'\\''s'`: a quote taken as a letter, the Unix shell's way
            started = True
            index += 1
        elif ch in "'\"":
            quote, started = ch, True
        elif ch == ">" and not (len(word) <= 2 and _BEFORE_AN_ARROW.match("".join(word))):
            words.append("".join(word))
            word, started = [ch], True
        elif ch in "|&" and started and len(word) <= 3 and _AN_ARROW_SO_FAR.match("".join(word)):
            word.append(ch)
        elif ch in " \t\r" or ch in _SPLIT_AT:
            if started:
                words.append("".join(word))
            word, started = [], False
            if ch in _SPLIT_AT:
                pieces.append(_Piece(words, before, depth))
                words = []
                doubled = ch in "|&" and text[index:index + 1] == ch
                before = ch * 2 if doubled else ch
                index += 1 if doubled else 0
                depth += 1 if ch == "(" else -1 if ch == ")" and depth else 0
        else:
            word.append(ch)
            started = True
    if started:
        words.append("".join(word))
    pieces.append(_Piece(words, before, depth))
    return [replace(piece, after=pieces[at + 1].before) if at + 1 < len(pieces) else piece
            for at, piece in enumerate(pieces)]


_MOST_IN_FRONT = 64
"""The most words that may stand in front of a command's program (`NAME=value`, `sudo -E`, `env -i`...).
More are not looked through (`outside._unwrapped` takes time that grows with their square): the
command is then not read whole."""
_UNSEEN = folder_rules._Command(words=[])


def _through(words: list[str]) -> folder_rules._Command | None:
    """The command from its program on (`folder_rules._looked_through`). None when more than
    `_MOST_IN_FRONT` words stand in front of it."""
    in_front = 0
    for word in words:
        if not (_assignment(word) or word.startswith("-") or folder_rules._program(word) in handed.RUNNERS):
            break
        in_front += 1
        if in_front > _MOST_IN_FRONT:
            return None
    return folder_rules._looked_through(words)


def _commands(text: str, depth: int = 0, here: str | None = None) -> list[folder_rules._Command]:
    """Every command a line runs, past `sudo`, `env` and the like, the ones it hands to another shell or program
    (`bash -c`, `cmd /c`, `powershell -Command`, a script, an `npm run`: `handed.read`) included, to
    `handed.MAX_DEPTH`. `here`: the folder it runs in, where a script is read from."""
    # Kept for the step being judged only: a script it runs may change before the next (review 199).
    return list(handed.remembered(("actions", text, depth, here), lambda: _commands_of(text, depth, here)))


def _commands_of(text: str, depth: int, here: str | None = None) -> tuple[folder_rules._Command, ...]:
    found: list[folder_rules._Command] = []
    for piece in _lex(text):
        if not piece.words:
            continue
        command = _through(piece.words) or _UNSEEN
        if command.words or command.named:
            found.append(command)
        if not command.words:
            continue
        if depth < handed.MAX_DEPTH:
            for line in handed.read(piece.words, here).lines:
                found += _commands(line, depth + 1, here)
    for _before, _behind, line in folder_rules.freed(text):
        found += _commands(line, depth + 1, here)
    return tuple(found)


_HARMLESS = frozenset({
    "echo", "printf", "write-host", "write-output", "grep", "egrep", "fgrep", "rg", "findstr", "select-string", "sls",
    "man", "help", "get-help", "which", "where", "type", "get-command", "gcm", "ls", "dir", "cat", "gc", "get-content",
    "less", "more", "head", "tail", "git", "jq", "sort", "wc", "test", "[",
}) | PRINTERS
"""Programs known not to run the words they are given: a delete word among them is only a word."""


def _working_folder(raw: list[str], here: str | None) -> str | None:
    """The folder a command works in once `env -C`/`--chdir` and `git -C` are read."""
    for index, word in enumerate(raw):
        value = None
        if word in ("-C", "--chdir") and index + 1 < len(raw):
            value = raw[index + 1]
        elif word.startswith("--chdir="):
            value = word.split("=", 1)[1]
        if value is None or not any(folder_rules._program(before) in ("env", "git") for before in raw[:index]):
            continue
        here = _place(value, here)
        if here is not None and not os.path.isdir(here):
            here = None
    return here


def _writes_a_file(words: list[str]) -> bool:
    """Whether a redirect of the command writes a file: not `2>&1`, not into nothing."""
    for index, word in enumerate(words[1:], 1):
        arrow = folder_rules._REDIRECT.match(word)
        if not arrow:
            continue
        target = word[arrow.end():] or (words[index + 1] if index + 1 < len(words) else "")
        if not (target.startswith("&") or arrow.group(0).endswith("&") or handed.nowhere(target)):
            return True
    return False


@dataclass
class _Reading:
    here: str | None
    made: bool = False          # an earlier command of the line made, moved or changed names
    chained: bool = False       # `here` follows a `cd` after `&&` that may not have run: true only in its chain
    paths: list[str] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    walk: _Walk = field(default_factory=_Walk)  # shared by every pattern of the line, nested shells too


def _read_line(text: str, reading: _Reading, *, fed: bool = False, depth: int = 0) -> None:
    """Read one command line into `reading`, following where the work goes (`cd`)."""
    substituted = "`" in text or "$(" in text
    handed_over, stood = set(), [reading.here]  # `stood`: where the work stands, at first and after each move

    def inside(line: str, here: str | None, piped: bool) -> None:
        shell = _Reading(here=here, made=reading.made, walk=reading.walk)
        _read_line(line, shell, fed=piped, depth=depth + 1)
        reading.paths += shell.paths
        reading.unknown += shell.unknown
        reading.made = reading.made or shell.made

    for piece in _lex(text):
        if reading.chained and piece.before != "&&":
            reading.here, reading.chained = None, False  # the chain a `cd` was followed in has ended
            stood[-1] = None
        raw = piece.words
        if not raw:
            continue
        command = _through(raw)
        if command is None:
            reading.unknown.append(_untold(" ".join(raw)))
            continue
        words = command.words
        if not words:
            continue
        program = folder_rules._program(words[0])
        piped = fed or command.fed or piece.before == "|"
        handed_on = handed.read(raw, reading.here)
        if depth < handed.MAX_DEPTH:
            for line in handed_on.lines:
                handed_over.add(line)
                inside(line, reading.here, piped)
        if program in handed.SHELLS:
            continue
        if program in _MOVERS or program in _BACK:
            plain = [word for word in words[1:] if not word.startswith("-") and not _CMD_SWITCH.match(word)]
            # A `cd` in a pipe or in the background runs in a shell of its own; one after `&&` or `||`
            # may not run; one before `||` runs what follows only when it failed (re-check 2, finding 2).
            # In a chain of `&&` only, a `cd` that does not run stops what follows it too: it is followed
            # until the chain ends (`reading.chained`).
            chained = piece.before == "&&" and piece.after in ("&&", "")
            uncertain = piped or piece.before in ("||", "&") or piece.after in ("|", "||", "&") or (
                piece.before == "&&" and not chained)
            reading.chained = reading.chained or chained
            if program in _BACK or not plain or plain[0] == "-" or piece.parens > 0 or uncertain:
                reading.here = None  # back to a folder not followed, or a group whose folder is left behind
            else:
                reading.here = _place(plain[0], reading.here)
            if reading.here is not None and not os.path.isdir(reading.here):
                reading.here = None  # a cd that fails leaves the work where it was, which is then uncertain
            if bash_names.moves(words):
                stood.append(reading.here)
            continue
        here = _working_folder(raw, reading.here)
        if _deletes_unseen(program, words):
            reading.unknown.append(" ".join(words))
        targets = _targets(program, words)
        if targets is None:
            if not _deletes_unseen(program, words) and (program in _MAKERS or _writes_a_file(words)):
                reading.made = True
            if program not in _HARMLESS and _tripwire(" ".join(words[1:]))[0]:
                reading.unknown.append(_untold(" ".join(words)))  # a program not known runs a delete it is handed
            continue
        if piped or (substituted and not targets):
            reading.unknown.append(" ".join(words))
            continue
        for at, given in enumerate(targets):
            if _the_shells_own(given, last=at == len(targets) - 1):
                reading.unknown.append(given)
                continue
            # A backslash is an escape on a Unix shell and a folder's mark on Windows: both are named.
            spellings = [given] + ([given.replace("\\", ""), given.replace("\\", "/")] if "\\" in given else [])
            for word in dict.fromkeys(spellings):
                whole = _place(word, here)
                if whole is None or reading.made:
                    reading.unknown.append(word if whole is None else whole)
                    continue
                matched = _expanded(whole, reading.walk)
                if matched is None:
                    reading.unknown.append(whole)
                else:
                    reading.paths += matched
    # `git &>log clean -fdx`: this lexer splits at the `&`. Each is read once, where it stood (brief 411): behind as many
    # moves as stand before it. Where this reader counts other moves than the one that gives the line, that cannot be told.
    for before, behind, line in folder_rules.freed(text):
        if line not in handed_over:
            inside(line, stood[before] if not before or len(stood) == before + behind + 1 else None, fed)


def _the_shells_own(word: str, *, last: bool) -> bool:
    """Whether a delete's word is read by the shell's own pattern rules, which Joyfillia does not follow:
    brackets (`d[1].txt`, `[[:alpha:]]`, quoted or escaped: PowerShell reads them too), `**`, or a
    backslash before a space (`sp\\ ace.txt`: a word that ends in one with more words after it)."""
    return "[" in word or "**" in word or (word.endswith("\\") and not last)


def deleted(tool: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None = None) -> Deleted:
    """What a terminal command, a command typed into a running shell, or a patch deletes. `base` is the
    folder the work runs in; `resolve` reads a file tool's path as the tool would.

    A delete whose targets cannot be told exactly is unknown, so it asks: fed by a pipe, `xargs` or
    `find`, a pattern in braces, a folder that is uncertain after `cd -`, `popd` or a group in
    parentheses, a name an earlier command of the line may have made or moved, or a program that
    deletes what cannot be listed (`git clean`, `robocopy /MIR`, `rsync --delete`)."""
    tool, readable = _typed(tool, args)
    if tool == "patch":
        paths: list[str] = []
        unknown: list[str] = []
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
    if len(text) > MOST_READ:
        return Deleted(paths=[], unknown=[_untold(text[:400])])  # not read at all
    read = _as_commands(text)
    if not _simple(read):
        # Not all of it is understood: a delete named where a command stands asks, without guessing which files.
        return Deleted(paths=[], unknown=[_untold(text)] if _tripwire(read)[0] else [])
    reading = _Reading(here=here)
    _read_line(read, reading)
    return Deleted(paths=list(dict.fromkeys(reading.paths)), unknown=list(dict.fromkeys(reading.unknown)))


def hides_changes(tool: object, args: object) -> bool:
    """Whether a command marks files so git stops looking at their changes (`git update-index
    --skip-worktree` or `--assume-unchanged`): a file changed after it would look saved."""
    tool, readable = _typed(tool, args)
    if tool != "terminal":
        return False
    for command in _commands(_command(readable)):
        words = command.words
        if words and folder_rules._program(words[0]) == "git":
            verb, rest = _git_verb(words)
            if verb == "update-index" and any(word in ("--skip-worktree", "--assume-unchanged") for word in rest):
                return True
    return False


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


_NEVER_MADE_AGAIN = (".git", ".worktrees")
"""Folders a delete of is never judged made again, whatever their name: the history and the workers' copies."""
MOST_LOOKED_IN_DEPENDENCIES = 100_000
"""The most entries looked through in a dependency folder of a folder with no history, for a secret in it."""


def _made_again(entries: list[tuple[str, int, str]]) -> set[str]:
    """Of (entry, Workspace, its folder), the entries a delete of loses only what a program makes again
    (review 114): in a folder with a history, what git's rules of the last save ignore whole, holding no
    secret (`history.regenerable`); in one with none, a folder of packages or builds by name
    (`versions.DEPENDENCIES`) with no file on the secrets list in it."""
    found: set[str] = set()
    by_folder: dict[str, list[tuple[str, str]]] = {}
    for entry, _ident, folder in entries:
        name = os.path.relpath(entry, folder).replace("\\", "/")
        if name not in (".", "") and not name.startswith("../") and not any(
                part.lower() in _NEVER_MADE_AGAIN for part in name.split("/")):
            by_folder.setdefault(folder, []).append((name, entry))
    for folder, named in by_folder.items():
        try:
            ignored = _history.regenerable(folder, [name for name, _ in named])
        except Exception:
            continue  # cannot be told: judged as any file
        if ignored is not None:
            found |= {entry for name, entry in named if name in ignored}
            continue
        for name, entry in named:
            if any(part in version_rules.DEPENDENCIES for part in name.split("/")) and _holds_no_secret(entry):
                found.add(entry)
    return found


def _holds_no_secret(entry: str) -> bool:
    """Whether no file on the secrets list is in `entry` (looked through up to `MOST_LOOKED_IN_DEPENDENCIES`)."""
    if _history.holds_secrets(entry):
        return False
    if os.path.islink(entry) or not os.path.isdir(entry):
        return True
    looked = 0
    for _where, folders, names in os.walk(entry, followlinks=False):
        looked += len(folders) + len(names)
        if looked > MOST_LOOKED_IN_DEPENDENCIES or any(_history.holds_secrets(name) for name in names):
            return False
    return True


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
    entries: list[tuple[str, int, str]] = []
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
        entries.append((entry, ident, folder))
    made_again = _made_again(entries)
    for entry, ident, folder in entries:
        if entry in made_again:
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
        saved = _history.saved_holds(folder, files) | _history.unsaved_holds(folder, files)
        gone = sorted({rel for rel, whole in files if rel not in saved and not _kept_as_version(home, ident, rel, whole)})
        if ident in too_many:
            gone.append(TOO_MANY)
        if gone:
            answer.append((name, gone))
    return answer


# ── the check the guard runs ─────────────────────────────────────────────────


def working_folder(hook: Mapping[str, Any]) -> str | None:
    """The whole path of the folder a terminal step starts in: the terminal's own, or the `workdir` it
    is given. None when it cannot be told."""
    try:
        base = folder_rules.hermes_base(str(hook.get("task_id") or ""))
    except Exception:
        return None
    args = hook.get("args")
    workdir = args.get("workdir") if isinstance(args, Mapping) and hook.get("tool_name") == "terminal" else None
    here = _place(workdir, base) if isinstance(workdir, str) and workdir.strip() else base
    return os.path.realpath(here) if here else None


_RUNNERS = frozenset({"npx", "bunx", "pnpx", "make", "env", "xargs", "nohup", "time", "watch", "parallel"})
"""Programs that run another program or a script the command does not show whole."""
_RUNS_SCRIPTS = frozenset({"run", "run-script", "exec", "x", "dlx", "test", "start", "restart", "stop"})
"""What `npm`, `pnpm`, `yarn` and `bun` are told when they run a script of the project's."""
_SCRIPT_FILE = re.compile(r"\.(sh|bash|zsh|py|pyw|js|mjs|cjs|ts|rb|pl|php|ps1|psm1|bat|cmd|vbs|wsf|lua|r)$", re.IGNORECASE)


def _runs_code(words: list[str]) -> bool:
    """Whether a command runs code that may reach any place without naming it: an interpreter or a shell
    with a script or code (`python clean.py`, `node -e …`, `bash x.sh`), a script file run itself, a
    project's script (`npm run`), or a program that runs another (`env`, `xargs`, `make`)."""
    program = folder_rules._program(words[0])
    if _INTERPRETERS.match(program) or program in _RUNNERS:
        return True
    if program in _SCRIPT_SHELLS:
        # A line handed to it is read (`handed.read`); a script file is not looked into here, so it may reach any place.
        return not handed.read(words, None, files=False).lines
    if program in _JS_MANAGERS:
        return any(word in _RUNS_SCRIPTS for word in words[1:2])
    word = words[0]
    return "/" in word or "\\" in word or bool(_SCRIPT_FILE.search(word))


def reaches(hook: Mapping[str, Any], base: str | None) -> list[str] | None:
    """The places a terminal step names, as whole paths, read from where it starts and from every folder
    it goes to (`cd`, followed through a link too): the wall runs for each Workspace they reach. None when
    the command is not read whole, or runs code that may reach any place without naming it (`_runs_code`):
    it may reach any Workspace."""
    tool, readable = _typed(hook.get("tool_name"), hook.get("args"))
    if tool != "terminal":
        return []
    text = _command(readable)
    if len(text) > MOST_READ:
        return None
    read = _as_commands(text)
    if not _simple(read):
        return None
    places: list[str] = [base] if base else []
    looked: dict[str, str] = {}  # each path asked once: on Windows each ask opens it (brief 129)
    for command in _commands(read):
        if not command.words or command.fed or _runs_code(command.words):
            return None  # it may name any place: unread, fed more words by `xargs`, or running code
        for word in command.words:
            for given in (word, word.split("=", 1)[-1]) if "=" in word else (word,):
                if not given or given.startswith("-"):
                    continue
                for here in dict.fromkeys(places[:1] + places[-1:]):
                    whole = _place(given, here)
                    if whole is not None:
                        if whole not in looked:
                            looked[whole] = os.path.realpath(whole)
                        real = looked[whole]
                        places += [real, whole] if real != whole else [whole]
                        break
    return list(dict.fromkeys(places))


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
    # A word that cannot be told asks wherever the work starts (re-check 2, finding 1), except in a
    # worker's copy: its own, or any under a Workspace's `.worktrees`.
    here = os.path.realpath(base) if base else ""
    in_a_copy = bool(here) and (bool(copy) and folder_rules.inside(here, os.path.realpath(copy)) or any(
        folder_rules.inside(here, os.path.realpath(folder)) and not _outside_copies(here, os.path.realpath(folder))
        for _, _, folder in spaces))
    holding = [] if not here or in_a_copy else [
        (len(os.path.realpath(folder)), name) for _, name, folder in spaces
        if folder_rules.inside(here, os.path.realpath(folder))
    ]
    unknown = [] if in_a_copy else found.unknown
    if not gone and not unknown:
        return None
    return deleting(dict(gone), unknown=unknown, command=shown, where=max(holding)[1] if holding else "")


HIDES = Ask(
    kind="delete", headline="Stop the folder's history from seeing a file's changes",
    body=("After this, a file that is changed and then deleted would look saved, and be deleted without asking. "
          "Approve only if you expected it."),
)


def check(call: Call) -> Ask | None:
    """Phase 3's rule check: a card when the call installs, or deletes what could not be brought back."""
    tool, readable = _typed(call.tool, call.args)
    if tool not in ("terminal", "patch", "skill_manage", "manage_catalog", "manage_connections"):
        return None
    shown = _command(readable) if tool == "terminal" else sends._shown(str(call.tool), call.args or {})
    base = _base(call) if tool in ("terminal", "patch") else None
    not_read = cannot_read(tool, readable, base=base)
    if not_read is not None:
        return not_read
    asks: list[Ask] = []
    scope = installs(tool, readable, base=base)
    if scope:
        asks.append(installing(scope, command=shown))
    if hides_changes(tool, readable):
        asks.append(replace(HIDES, command=shown))
    if tool in ("terminal", "patch"):
        removal = _deleting(call, tool, readable, base, shown)
        if removal is not None:
            asks.append(removal)
    return joined(asks)


def at_a_glance(tool: object, args: object) -> Ask | None:
    """When the guard itself failed: an install, any delete, or a mark that hides a file's changes from
    the history, read without looking at the disk."""
    try:
        tool, readable = _typed(tool, args)
        shown = _command(readable) if tool == "terminal" else str(tool)
        not_read = cannot_read(tool, readable)
        if not_read is not None:
            return not_read
        if hides_changes(tool, readable):
            return replace(HIDES, command=shown)
        scope = installs(tool, readable)
        if scope:
            return installing(scope, command=shown)
        found = deleted(tool, readable, base=None, resolve=lambda path: path)
        if found.paths or found.unknown:
            return deleting({}, unknown=[*found.paths, *found.unknown], command=shown)
    except Exception:
        return Ask(kind="install", headline="Joyfillia could not read this step", body=sends.UNREADABLE, command=str(tool))
    return None
