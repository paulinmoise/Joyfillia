"""Which tool calls send something outside the Company, and what the Owner is shown of them.

Standard library only. It reads a call the way a careful person would, it does not run anything.
It is a rule Agents are held to, not a wall: a send made by clicking in the browser, or by code
the Agent writes and runs itself, is not recognised here.
"""

from __future__ import annotations

import functools
import json
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from itertools import pairwise
from urllib.parse import urlsplit

from . import bash_names, bash_reaches, handed, program_words
from . import send_roads as roads
from . import handoff as handoff_part
from .handoff import Handoff
from . import written

SUMMARY_MAX = 140
BODY_MAX = 4000
CARD_BODY_MAX = 600
CARD_MARK = "JoyBot: sending outside"
# The first line of the card for a change outside the folder of the Workspace the work is in.
FOLDER_MARK = "JoyBot: outside the Workspace's folder"
# The first line of the card for a plugin's action that reaches nothing outside (`plugin_door.card`), and for an
# Agent's publish (`publish_send`): each kind says what it is, not "sending outside" (brief 140).
PLUGIN_MARK = "JoyBot: a plugin's action"
PUBLISH_MARK = "JoyBot: publishing a copy"
# The first line of the card for an Agent's `plugin_install` (`plugin_shelf.install_card`): an install sends nothing,
# whatever the plugin may reach once installed, so it never reads "sending outside" (brief 166, fault 3).
INSTALL_MARK = "JoyBot: installing a plugin"
# The first line of the card for an Agent's change to a file Agents follow, inside the folder or out (`instructions.py`,
# brief 318, review 324): it never reads "outside the Workspace's folder" for a file inside it.
INSTRUCTIONS_MARK = "JoyBot: a file Agents follow"
INSTRUCTIONS_HEADLINE = "An Agent wants to use or change a file that Agents read as instructions"
# The first line of the card for a command no rule can read (`actions.cannot_read`): it says so, not that it sends
# (brief 343, send-back 1).
CANNOT_READ_MARK = "JoyBot: a command Joyfillia cannot read"
CANNOT_READ_HEADLINES = ("Run a command Joyfillia cannot read", "Run a command too long for Joyfillia to read")
CARD_MARKS = (CARD_MARK, FOLDER_MARK, PLUGIN_MARK, PUBLISH_MARK, INSTALL_MARK, INSTRUCTIONS_MARK, CANNOT_READ_MARK)
"""Every first line the app answers a card by (`apps/desktop/src/plugins/joybot/cardMarks.ts` holds the same seven)."""
UNCHECKED = "[could not be checked for secrets]"
UNREADABLE = "This call could not be read, so it is treated as sending something outside."


@dataclass(frozen=True)
class Send:
    kind: str            # 'email' | 'message' | 'web' | 'tool'
    to: str              # who or where: an address, a channel, a host; '' when not known
    subject: str = ""    # '' when there is none
    body: str = ""       # what is sent, as far as the call shows it
    command: str = ""    # the raw command or the tool's name and arguments, for the Owner to read
    headline: str = ""   # for a change in a folder: what it is, when "Change <place>" does not say it
    words: written.Written | None = None  # what it would write into a file Agents follow: shown whole, never cut


# ── reading a command line ───────────────────────────────────────────────────

_URL, _HOSTLIKE, _REMOTE_PATH, _LOCAL_HOSTS = roads.WITH_SCHEME, roads.HOSTLIKE, roads.REMOTE_PATH, roads.LOCAL_HOSTS
# What a command hands to another shell or program is read by one reader (`handed.py`, brief 184).
_program = handed.program
_option, _plain = program_words.option, program_words.plain


def _host(url: str) -> str:
    try:
        return (urlsplit(url if "://" in url else "//" + url).hostname or "").lower()
    except ValueError:
        return ""


def _is_local(host: str) -> bool:
    return host in _LOCAL_HOSTS or host.endswith(".localhost")


# ── the rules for a terminal command ─────────────────────────────────────────

def _agentmail(words: list[str]) -> Send | None:
    actions = []
    for word in words[1:]:
        if word.startswith("-"):
            break
        actions.append(word.split(":")[-1].lower())
    if not roads.MAIL_ACTIONS.intersection(actions):
        return None
    return Send(
        kind="email", to=_option(words, "--to"), subject=_option(words, "--subject"),
        body=_option(words, "--text") or _option(words, "--html"), command="",
    )


@dataclass
class _Request:
    method: str = ""
    data: list[str] | None = None
    urls: list[str] | None = None
    loose: list[str] | None = None      # words that are neither a flag nor a flag's value
    unread: bool = False                # what it sends is written where this cannot read it
    through: bool = False               # it goes through a proxy, or to another address than its URL names
    fed: bool = False                   # what it is fed is its body (`send_roads.Switches.fed`)
    more: list[str] | None = None       # the loose words, where the program takes each for an address
    sent: list[str] | None = None       # every other value it is given but where it keeps its answer (brief 351)

    def __post_init__(self) -> None:
        self.data, self.urls, self.loose, self.more, self.sent = [], [], [], [], []


# PowerShell takes a parameter's name cut short. The names that make a request a send come first.
_POWERSHELL_NAMES = ("-method", "-uri", *roads.POWERSHELL_DATA, *roads.POWERSHELL_VALUE)
_SPLAT = re.compile(r"^@[A-Za-z_]\w*$")


def _powershell_name(typed: str) -> str:
    if typed in _POWERSHELL_NAMES or len(typed) < 2:
        return typed
    return next((name for name in _POWERSHELL_NAMES if name.startswith(typed)), typed)


def _switched(words: list[str], row: roads.Switches) -> _Request:
    """A request's words as its row reads them (`send_roads.Switches`): `--name value`, `--name=value`, and a short
    switch glued to its value in a bundle (`-qO-`, `-U"$K"`). An unknown `--name=value` still sends its value."""
    request, index, aside = _Request(), 1, False
    taking = {*row.values, *row.method, *row.data, *row.url, *row.saved, *row.through, *row.unread, *row.unread_at}
    while index < len(words):
        word, own, aside = words[index], aside, not aside and words[index] in row.aside  # `own`: that switch's value
        name, value = program_words.stuck(word, taking)
        if not word.startswith("-") or word == "-":
            request.loose.append(word)
            request.more += [word] if row.aside and not own and not program_words.not_run(word) else []
        elif value is not None or name in taking:
            if value is None:
                index += 1
                value = words[index] if index < len(words) else ""
                request.more += [value] if own else []  # `--interface -o HOST`: `-o` was the value, not a switch
            if name in row.settings:
                request.sent.append(value)  # as written too, whatever it sets
                name, value = program_words.setting(value, taking)
                name = "" if name in row.method and value.upper() not in roads.SENDING else name  # takes no send back
            if name in row.method:
                request.method = value
            elif name in row.data:
                request.data.append(value)
            elif name in row.url:
                request.urls.append(value)
            elif name not in row.saved:
                request.sent.append(value)
            request.through = request.through or name in row.through
            request.unread = request.unread or name in row.unread or (name in row.unread_at and value[:1] == "@")
        index += 1
    request.more = [word for word in program_words.unarrowed(request.more) if re.search(r"\w", word)]
    request.fed = row.fed and (not {*row.unfed} & {*program_words.unarrowed(program_words.run(words))}
                               or any(f"--no-{name.lstrip('-')}" in words for name in row.unfed))
    return request


def _powershell_request(words: list[str]) -> _Request:
    request, index = _Request(), 1
    while index < len(words):
        word = words[index]
        following = words[index + 1] if index + 1 < len(words) else ""
        typed, colon, _ = word.lower().partition(":")
        if word.startswith("-"):
            name = _powershell_name(typed)
            value = word[len(typed) + 1:] if colon else following
            request.through = request.through or name == "-proxy"
            if name == "-method":
                request.method = value
            elif name == "-uri":
                request.urls.append(value)
            elif name in roads.POWERSHELL_DATA:
                request.data.append(value)
            elif name not in roads.POWERSHELL_VALUE:
                index += 1
                continue
            request.sent += [] if name in roads.POWERSHELL_SAVED_TO else [value]
            index += not colon
        else:
            request.unread = request.unread or bool(_SPLAT.match(word))  # `irm @p`: the request is in a variable
            request.loose.append(word)
        index += 1
    return request


def _httpie(words: list[str]) -> _Request:
    """httpie and xh: the method, the address, then items, each sent (`Header:v`, `a=b`, `a==b`, `f@file`)."""
    request = _switched(words, roads.HTTPIE)
    loose, request.loose, raw = request.loose, [], _option(words, "--raw")
    if loose and loose[0].upper() in roads.METHODS:
        request.method, loose = loose[0], loose[1:]
    if loose:
        url, *items = [word for word in _switched(program_words.run(program_words.unarrowed(words)), roads.HTTPIE).loose
                       if word != raw and word.upper() not in roads.METHODS] or loose[:1]
        written = [item for item in loose[1:] if "=" in item or "@" in item]  # beside a `GET`: only what is a body
        request.data += written if request.method.upper() in ("", *roads.SENDING) else filter(roads.HTTPIE_BODY.match, items)
        request.urls, request.sent = [url], request.sent + loose[1:]
        # The first word was the address until brief 357; it still counts as one where it made the line ask.
        (request.urls if request.data or request.method.upper() in roads.SENDING else request.loose).append(loose[0])
    request.data += [raw] if raw else []  # the body, as written
    return request


_REQUESTERS: dict[str, Callable[[list[str]], _Request]] = {
    "curl": lambda words: _switched(words, roads.CURL), "wget": lambda words: _switched(words, roads.WGET),
    "invoke-webrequest": _powershell_request, "invoke-restmethod": _powershell_request, "iwr": _powershell_request,
    "irm": _powershell_request, **dict.fromkeys(("http", "https", "xh", "xhs"), _httpie),
}


def _mail_fields(data: list[str]) -> tuple[str, str, str]:
    """`to`, `subject` and the text of an email given as JSON on the command line, as far as it can be read."""
    for given in data:
        try:
            fields = json.loads(given)
        except ValueError:
            continue
        if not isinstance(fields, dict):
            continue
        to = fields.get("to")
        to = ", ".join(str(one) for one in to) if isinstance(to, list) else str(to or "")
        body = fields.get("text") or fields.get("html") or ""
        return to, str(fields.get("subject") or ""), str(body)
    return "", "", ""


def _web(words: list[str], proxied: bool = False, fed: bool = False) -> Send | None:
    reader = _REQUESTERS.get(_program(words[0]))
    if reader is None:
        return None
    request = reader(words)
    streamed = (fed and request.fed) or any(word.lower().startswith(roads.STREAMED) for word in request.urls + request.loose)
    if not (request.method.upper() in roads.SENDING or request.data or request.unread or streamed):  # data goes whatever the method
        return None
    urls = request.urls + [word for word in request.loose if _URL.match(word)]
    urls = urls or [word for word in request.loose if _HOSTLIKE.match(word)][:1]
    urls += request.more if urls else []  # none that reads as one: it asks, as it did
    detour = proxied or request.through
    outside_urls = [url for url in urls if detour or not _is_local(_host(url))]
    if urls and not outside_urls:
        return None  # a request to this PC
    url = next((one for one in outside_urls if not _is_local(_host(one))), next(iter(outside_urls), ""))
    host = _host(url)
    if host == "api.agentmail.to":
        path = urlsplit(url if "://" in url else "//" + url).path.rstrip("/")
        if path.rsplit("/", 1)[-1] in roads.MAIL_ACTIONS:
            to, subject, body = _mail_fields(request.data)
            return Send(kind="email", to=to, subject=subject, body=body, command="")
    return Send(kind="web", to=host)


def _other(words: list[str]) -> Send | None:
    """Pushing code, copying files to another computer, the computer's own mail commands."""
    program = _program(words[0])
    if program == "git":
        rest = next((words[at:] for at in range(1, len(words)) if not words[at].startswith("-")
                     and words[at - 1] not in roads.GIT_VALUE_FLAGS), [])
        if rest and rest[0] == "push":
            return Send(kind="web", to=(_plain(rest[1:]) or [""])[0])
        if rest and rest[0] == "send-email":
            return Send(kind="email", to=_option(rest, "--to"), subject=_option(rest, "--subject"))
        return None
    if program == "gh":
        actions = [word.lower() for word in _plain(words[1:])[:2]]
        if actions[:1] == ["api"]:
            method = _switched(program_words.run(words), roads.GH_API).method
            sends = any(roads.GH_API_SENDS.match(f"{name} {value}") or (not method and name in roads.GH_API_FIELDS)
                        for name, value in program_words.switches(words, roads.GH_API_TAKES))
        else:
            sends = len(actions) == 2 and actions[1] in roads.GH_ACTIONS
        return Send(kind="web", to="github.com") if sends else None
    if program in ("ssh", "plink", "ssh-copy-id"):
        index = 1
        while index < len(words) and words[index].startswith("-"):
            index += 2 if words[index] in roads.SSH_VALUE_FLAGS else 1
        if index >= len(words):
            return None
        host = words[index].rsplit("@", 1)[-1].lower()
        return None if _is_local(host) else Send(kind="web", to=host)
    plain = _plain(words[1:])
    if program == "aws":
        to_bucket = plain[:1] == ["s3"] and len(plain) >= 4 and plain[1] in ("cp", "mv", "sync") and plain[-1].startswith("s3://")
        return Send(kind="web", to=_host(plain[-1])) if to_bucket else None
    if program == "rclone":
        remote = roads.RCLONE_REMOTE.match(plain[-1]) if len(plain) >= 3 and plain[0] in roads.RCLONE_SENDS else None
        return Send(kind="web", to=remote.group(1)) if remote else None
    if roads.PUBLISHERS.get(program) and plain[:1] == [roads.PUBLISHERS[program]]:
        return Send(kind="web", to="")
    if program in ("scp", "rsync", "sftp"):
        for word in plain:
            if found := _REMOTE_PATH.match(word):
                return Send(kind="web", to=found.group(1).lower())
            if program == "sftp":
                return Send(kind="web", to=word.rsplit("@", 1)[-1].lower())
        return None
    if program in roads.MAILERS:
        to = _option(words, "-To", "-to") or next((word for word in plain if "@" in word), "")
        return Send(kind="email", to=to, subject=_option(words, "-s", "-Subject", "-subject"))
    return _road(words)


def _terminal(command: str, depth: int = 0, here: str | None = None, given: bool = False, top: bool = True) -> Send | None:
    *each, other = program_words.fed(pieces := handed.pieces(command, top=top), given)  # `given`: what runs it feeds it
    lexed, behind = [words for _, words in pieces], [*(sign for sign, _ in pieces[1:]), ""]  # `behind`: the signs after each
    told = bash_names.given_back(whole := [words for *_, words in bash_names.bracketed(command)])  # brief 411
    renamed = [*map(program_words.bare, [] if depth else bash_names.renamed(command, lexed)), *whole]  # brief 343
    inner = [[one for line in handed.read(words, here).lines for one in handed.commands(line)] if renamed else [] for words in lexed]
    judged = program_words.within(handed.as_bash(command).commands if renamed else (), lexed, inner)  # by its own input, below
    for words, fed, sign in [*zip(lexed, each, behind), *((words, other and tuple(words) not in judged, "") for words in renamed)]:
        read = handed.read(words, here)
        found = None
        cut = _program(read.words[0]) if program_words.verb_cut_off(read.words) else ""
        if read.untold and not read.from_file or cut in roads.WITH_A_VERB and not (sign[:1] == "(" and cut in told):
            found = Send(kind="tool", to="", subject="", body=UNREADABLE, command="")
        elif read.words and _program(read.words[0]) == "agentmail":
            found = _agentmail(read.words)
        elif read.words:
            loose = program_words.unarrowed(read.words) or read.words  # no arrow is its last word, or in the name on its card
            found = (_handoff_send(read.words) or _web(loose, read.proxied, fed) or _web(read.words, read.proxied, fed) or _other(loose) or _other(read.words))
        if found is None and depth < handed.MAX_DEPTH:  # what a shell or a program is handed to run is a command line of its own
            runner = _program(read.words[0]) if read.words else ""
            fed = fed or runner in roads.FEEDS or (runner in roads.UNQUOTES and any("<" in line for line in read.lines))
            found = next((send for line in read.lines if (send := _terminal(
                line, depth + 1, here, fed, top and program_words.bash_reads(words, line))) is not None), None)
        if found is not None:
            return replace(found, command=command)
    return replace(found, command=command) if (found := _by_bash(command, here)) else None


def _road(words: list[str]) -> Send | None:
    """A program of `send_roads.ROADS` that always sends (`telnet`, `nc`, an upload): to the host its row reads."""
    args = [word for before, word in pairwise(words) if not before.endswith(("<", ">", ">|"))]  # no arrow's file
    road = next((one for one in roads.ROADS.get(_program(words[0]), ()) if one.sends == roads.ALWAYS
                 and (not one.form or program_words.has_switch(args, one.form, one.takes, one.value))), None)
    if road is None or any(re.match(road.unless, word) for word in args):
        return None
    hosts = [_host(found.group(1)) for word in args if (found := re.search(road.host, word))]
    host = next((one for one in hosts or [""] * road.blind if not _is_local(one)), None)  # a local one hides no other
    return None if host is None else Send(kind="web", to=host)


def _by_bash(command: str, here: str | None) -> Send | None:
    """What bash's reading shows a line sends (`bash_reaches.network`): `> /dev/tcp/host/80`, and `_made`."""
    sockets, commands = bash_reaches.network(command, here)
    host = next((one for one in sockets if not (one and _is_local(one.lower()))), None)
    found, proxied = None if host is None else Send(kind="web", to=host), bool(roads.PROXY_SET.search(command))
    return found or next((send for words in commands if words and (send := _made(program_words.bare(words), proxied))), None)


def _made(words: list[str], proxied: bool = False) -> Send | None:
    """A request, a name looked up or git's address (`send_roads.MADE`) holding a part filled in when it runs
    (`$(cat .env)`, `$KEY`): a key may leave in it. Where it saves its answer (`saved`) is not sent. A local address
    is no proof behind a detour (`through`, or a proxy the line sets)."""
    program, lowered = _program(words[0]), [word.lower() for word in words]
    if program in _REQUESTERS:
        request = _REQUESTERS[program](words)
        sent = [*request.urls, *request.loose, *request.data, *request.sent, request.method]  # curl sends the method as written
        asked = request.urls + request.loose
        local = all((_URL.match(word) or _HOSTLIKE.match(word)) and _is_local(_host(word)) for word in asked)
        if asked and local and not (proxied or request.through):
            return None
    else:
        road = next((one for one in roads.ROADS.get(program, ()) if one.sends == roads.MADE
                     and (not one.form or set(one.form) & set(lowered[1:]))), None)
        if road is None:
            return None
        rest = words[next((at for at, word in enumerate(lowered) if word in road.form), 0) + 1:]
        if road.address is None:
            sent = [word for at, word in enumerate(rest)
                    if word.split("=", 1)[0] not in road.saved and not (at and rest[at - 1] in road.saved)]
        else:
            sent = _plain([word for at, word in enumerate(rest) if not at or rest[at - 1] not in road.takes])
            sent = sent[road.address:road.address + 1] + [word for word in rest if "://" in word]
    if (named := next((word for word in sent if roads.FILLED_IN.search(word)), None)) is None:
        return None
    hosts = [_host(word) for word in (named, *sent) if "://" in word]
    return Send(kind="web", to=next((host for host in hosts if not _is_local(host)), "") or named)


# ── hand-offs to the Owner's own Claude Code or Codex program ────────────────

HANDOFF_NOTE = (
    "This hands the work to another program with more than file tools. What that program then does is not "
    "put to you again, and is in no Budget."
)


def handoff_send(handed: Handoff, command: str = "") -> Send:
    """A hand-off as something the Owner is asked about, the way a send is."""
    return Send(kind="handoff", to=handoff_part.NAMES.get(handed.program, handed.program), subject="", body=HANDOFF_NOTE,
                command=command)


def _handoff_send(words: list[str]) -> Send | None:
    """A hand-off that may do more than read and write files is treated as sending outside."""
    handed = handoff_part.read(words)
    return handoff_send(handed) if handed is not None and not handed.file_tools_only else None


def _handoffs(command: str, depth: int = 0, here: str | None = None) -> list[Handoff]:
    found: list[Handoff] = []
    for words in handed.commands(command):
        read = handed.read(words, here)
        started = handoff_part.read(read.words) if read.words else None
        found += [started] if started is not None else []
        if depth < handed.MAX_DEPTH:
            for line in read.lines:
                found += _handoffs(line, depth + 1, here)
    return found


def handoff(tool_name: object, args: object, *, base: str | None = None) -> Handoff | None:
    """The hand-off that call starts, if it starts one: one that may do more than file tools
    before one that may not. None for any other call, and for anything that cannot be read.
    `base`: the folder the work runs in, where a script it runs is read from."""
    try:
        readable: Mapping = args if isinstance(args, Mapping) else {}
        if tool_name == "terminal":
            command = readable.get("command")
        elif tool_name == "process_manage" and readable.get("action") in ("write", "submit"):
            command = readable.get("data")
        else:
            return None
        here = handed.working_folder(readable, base) if tool_name == "terminal" else base
        found = _handoffs(command, here=here) if isinstance(command, str) else []
    except Exception:
        return None
    return next((handed for handed in found if not handed.file_tools_only), found[0] if found else None)


# ── tools that are a send by their name ──────────────────────────────────────

def _field(args: Mapping, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = args.get(key)
        if isinstance(value, list) and value:
            return ", ".join(str(one) for one in value)
        if isinstance(value, (str, int)) and not isinstance(value, bool) and str(value).strip():
            return str(value)
    # Only a mapping is given: it is shown as written, never left off the card (review 222, round 8).
    return next((_written(args[key]) for key in keys if isinstance(args.get(key), Mapping) and args[key]), "")


def _written(value: object) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return str(value)


def _mail_recipients(args: Mapping, *, reply: bool) -> str:
    """Everyone an email tool's call goes to: the copies and hidden copies too, which an Agent
    could otherwise add unseen. A reply names no address, so it is said in words who gets it."""
    named = [_field(args, roads.TO_KEYS)]
    if reply and not named[0]:
        # Given as text (`"true"`, even `"false"`) or as a number it is a yes to a connector that reads any value
        # but no, nothing or empty as yes, and `"true"` to the engine where the connector's schema says yes or no
        # (review 222, round 8): only those three are the sender alone.
        to_all = any(args.get(key) not in (None, False, "") for key in ("replyAll", "reply_all"))
        named[0] = "everyone on the message it answers" if to_all else "the sender of the message it answers"
    for key in ("cc", "bcc"):
        copies = _field(args, (key,))
        if copies:
            named.append(f"{key} {copies}")
    return ", ".join(one for one in named if one)


def connector_card(tool_name: str, args: Mapping) -> Send:
    """The card for a call of a connector Joyfillia did not add, which `apps.py` holds: a mail's names every
    recipient. Whether it is held is never decided here (stage 5, phase 4)."""
    shown = _shown(tool_name, args)
    to, body = _field(args, roads.TO_KEYS), _field(args, roads.BODY_KEYS)
    last = tool_name.rsplit("__", 1)[-1].lower()
    is_mail = "mail" in tool_name.lower() and any(word in last for word in ("send", "reply", "forward"))
    if not is_mail:
        return Send(kind="tool", to=to, subject="", body=body, command=shown)
    everyone = _mail_recipients(args, reply="reply" in last)
    return Send(kind="email", to=everyone, subject=_field(args, ("subject",)), body=body, command=shown)


def _shown(tool_name: str, args: object) -> str:
    try:
        return f"{tool_name} {json.dumps(dict(args), ensure_ascii=False, default=str)}"
    except (TypeError, ValueError):
        return tool_name


def classify(tool_name: str, args: Mapping[str, object], *, base: str | None = None) -> Send | None:
    """What this tool call sends outside the Company. None: it sends nothing outside. Never raises.

    A call that cannot be judged because a rule failed counts as a send: the Owner is asked. `base`: the folder the
    work runs in, where a script the command runs, or its `package.json`, is read from (`handed.py`).
    """
    try:
        return _classify(tool_name, args, base)
    except Exception:
        if not isinstance(tool_name, str) or not tool_name:
            return None
        return Send(kind="tool", to="", subject="", body=UNREADABLE, command=tool_name)


def _classify(tool_name: object, args: object, base: str | None = None) -> Send | None:
    if not isinstance(tool_name, str) or not tool_name:
        return None
    readable: Mapping = args if isinstance(args, Mapping) else {}
    if tool_name == "terminal":
        command = readable.get("command")
        return _terminal(command, here=handed.working_folder(readable, base)) if isinstance(command, str) else None
    if tool_name == "process_manage":
        # Typed into a program that is already running: a shell there runs it like any command.
        typed = readable.get("data")
        if readable.get("action") in ("write", "submit") and isinstance(typed, str):
            return _terminal(typed, here=base)
        return None

    shown = _shown(tool_name, readable)
    to, body = _field(readable, roads.TO_KEYS), _field(readable, roads.BODY_KEYS)
    if tool_name in roads.MESSAGE_TOOLS:
        action = readable.get("action")
        if tool_name in roads.ACTION_TOOLS and isinstance(action, str) and action.lower().startswith(roads.READING):
            return None
        return Send(kind="message", to=to, subject="", body=body, command=shown)
    if tool_name.startswith(("mcp__", "connectors__")):
        # Stage 5, phase 4: what a connector call does, and whether it is held, is `apps.py`'s; no word list here.
        from . import apps

        return apps.sends(tool_name, readable)
    if tool_name == PUBLISH_TOOL_NAME:
        return publish_send(readable, shown)
    if tool_name == LIVE_TOOL_NAME:
        return live_send(readable, shown)
    if tool_name == "cronjob_manage":
        deliver = readable.get("deliver")
        if not isinstance(deliver, str) or deliver.strip().lower() in roads.INSIDE_DELIVERY:
            return None  # kept on this PC, or reported back into the conversation that asked
        return Send(kind="message", to=deliver.strip(), subject="", body=body, command=shown)
    return None


# ── stage 7, phase 10: an Agent's publish (brief 111) ────────────────────────
# `publish.py` owns the tool and the publishing; this file owns that it is a send. The guard asks the
# Owner before the call runs, so nothing leaves before the yes; the key check runs at the send, on
# the bytes sent, and an Agent can never let a finding through.

PUBLISH_TOOL_NAME = "publish_copy"
PUBLISH_TO = "a link anyone can open"
PUBLISH_CHECKED = ("Joyfillia checks the files for keys and passwords when it sends them. If it finds one,"
                   " nothing is sent.")
PUBLISH_NOT_WHOLE = ("Publish a copy: not every file fits on this card, so this cannot be approved here."
                     " Nothing will be sent.")
PUBLISH_FOLDER_CARD = ("Publish a copy: an Agent publishes only files it names one by one, so a whole folder cannot"
                       " be approved here. Nothing will be sent.")
PUBLISH_FILES_ONLY = ("An Agent publishes only the files the Approval card names, one by one, so nothing was sent."
                      " To publish a folder, ask the Owner to publish it from the Share dialog, where every file is"
                      " listed.")
PUBLISH_FROM_DIALOG = ("Not every file could be shown to the Owner on the Approval card, so nothing was sent. Name"
                       " fewer files, or ask the Owner to publish from the Share dialog, where every file is listed.")


def publish_title(value: object) -> str:
    """The title as the card shows it and as it is sent: one line, single spaces. `publish.py` sends this."""
    return _one_line(value) if isinstance(value, str) else ""


def publish_card_subject(title: object, redact: Callable[[str], str]) -> str:
    """The title exactly as the card shows it, after the secrets are hidden. `publish.py` sends nothing when
    this is not the title it sends: the Owner said yes to what the card showed."""
    return _checked(publish_title(title), redact)


def publish_names(files: object) -> list[str] | None:
    """The names an Agent gave, each once, in the form the pack reads them (`\\` as `/`, no spaces around);
    None when they cannot be read."""
    if not isinstance(files, list) or not files or not all(isinstance(one, str) and one.strip() for one in files):
        return None
    names: list[str] = []
    for one in files:
        name = one.replace("\\", "/").strip()  # as `secretscan` reads a chosen name, so two names are never one
        if not name.isprintable():
            return None
        if name not in names:
            names.append(name)
    return names


def _publish_body(args: Mapping) -> tuple[str, bool]:
    """The card's body for a publish, and whether every file in it is shown. The list is cut here, by whole
    names, so the card's own cut (CARD_BODY_MAX) never falls inside it."""
    workspace = _plain_text(args.get("workspace")) or "its Workspace"
    link = _plain_text(publish_link(args))
    files = args.get("files")
    if files is None:  # an Agent names files one by one: refused at the tool (`publish.py`)
        what, whole = f"the whole folder of {workspace}.", False
    else:
        names = publish_names(files)
        if names is None:
            what, whole = f"files of {workspace} that could not be read.", False
        else:
            count = len(names)
            head = f"{count} {'file or folder' if count == 1 else 'files or folders'} from {workspace}: "
            room = CARD_BODY_MAX - len(PUBLISH_CHECKED) - len("A copy of ") - len("Updates the published link  with ")\
                - len(link) - len(head) - len(" …and 9999 more files.") - 2
            shown: list[str] = []
            for name in names:
                if len(", ".join([*shown, name])) > room:
                    break
                shown.append(name)
            whole = len(shown) == count
            what = head + ", ".join(shown) + ("." if whole else f" …and {count - len(shown)} more files.")
    first = f"Updates the published link {link} with {what}" if link else f"A copy of {what}"
    body = first + "\n" + PUBLISH_CHECKED
    return body, whole and fits_on_card(body)


def fits_on_card(text: str, redact: Callable[[str], str] | None = None) -> bool:
    """Whether `text` is shown whole as a card's body: the card cuts its body at `CARD_BODY_MAX`, after hiding secrets
    (`_checked`). A card that would not show whole cannot be approved (ruling of 24 November 2026, briefs 111 and
    119): publish and an Agent's Loop ask this one helper. Text whose secrets cannot be hidden is not shown at all."""
    shown = text.strip() if redact is None else _checked(text.strip(), redact)
    return shown != UNCHECKED and len(shown) <= CARD_BODY_MAX


def publish_link(args: Mapping) -> object:
    """The link an Agent's `publish_copy` updates, as the card and `publish.py` both read it, or None for a new
    copy. A link that holds nothing but spaces and quotes (`""`, as a model writes an empty choice) names no link:
    the card then says "A copy of", and a new copy is published. Anything else is handed on as given, and
    `publish.py` refuses what is not one of this Workspace's links."""
    link = args.get("link")
    if isinstance(link, str) and not link.strip().strip("\"'").strip():
        return None
    return link


def publish_shown_whole(args: object) -> bool:
    """Whether the card for this `publish_copy` call names every file that would go, one by one. When not,
    the Owner's yes on it is not enough: `publish.py` refuses (PUBLISH_FILES_ONLY for no names,
    PUBLISH_FROM_DIALOG otherwise). That a name is a file and not a folder is known only at the pack:
    `publish.py` sends nothing unless the pack holds exactly the names listed here (`publish_names`)."""
    try:
        return _publish_body(args if isinstance(args, Mapping) else {})[1]
    except Exception:
        return False


def _plain_text(value: object) -> str:
    return _one_line(value) if isinstance(value, str) else ""


def publish_send(args: Mapping, command: str) -> Send:
    """What an Agent's `publish_copy` call sends, in the Owner's words. Whatever cannot be read is said
    to be unread, never left out: the call is a send whatever its arguments are. When not every file can
    be shown, the card's first line says so (PUBLISH_NOT_WHOLE)."""
    body, whole = _publish_body(args)
    headline = "" if whole else PUBLISH_FOLDER_CARD if args.get("files") is None else PUBLISH_NOT_WHOLE
    return Send(kind="publish", to=PUBLISH_TO, subject=publish_title(args.get("title")), body=body,
                command=command, headline=headline)


# ── stage 7, phase 11: an Agent's live link (brief 135) ──────────────────────
# `live.py` owns the tool and the relay; this file owns that it is a send and what its card names: the
# port, the program listening on it and the hours. A card that cannot name all three says it cannot be
# approved, and `live.py` opens nothing for it.

LIVE_TOOL_NAME = "show_live"
LIVE_TO = "people with the link and its password"
LIVE_HOURS = (1, 2, 4, 8)
LIVE_NOT_WHOLE = ("Show it live: this request does not name a port, the program on it and the hours plainly, so it"
                  " cannot be approved here. Nothing will be opened.")
LIVE_NOT_WHOLE_REFUSED = ("The Approval card could not name the port, the program on it and the hours, so nothing was"
                          " opened. Name all three plainly, or ask the Owner to show it live from the Share dialog.")
LIVE_TITLE_NOT_SHOWN = ("The Approval card could not show this title as it would be sent, so nothing was opened."
                        " Choose a plainer title.")
LIVE_UNSEEN = ("Show it live: Joyfillia could not look at that port, so this cannot be approved here. Nothing will"
               " be opened.")
LIVE_NOT_THERE = ("Show it live: the program named here is not the one on that port now, so this cannot be approved"
                  " here. Nothing will be opened.")
LIVE_CHECKED = ("Only that program on that port is reached, never Joyfillia's own. At the yes Joyfillia checks it is"
                " still the program on that port; if not, nothing is opened.")
_LIVE_PROGRAM = re.compile(r"[A-Za-z0-9._ +()-]{1,64}")


def live_title(value: object) -> str:
    """The title as the card shows it and as it is sent: one line, single spaces."""
    return _one_line(value) if isinstance(value, str) else ""


def live_card_subject(title: object, redact: Callable[[str], str]) -> str:
    """The title exactly as the card shows it, after the secrets are hidden."""
    return _checked(live_title(title), redact)


LIVE_NAME_SHOWN = 40
"""A program's name on the card is cut to this many characters."""
LIVE_PATH_SHOWN = 160
"""A program's full path on the card is cut in the middle to this many characters."""
LIVE_PATH_MAX = 1024
LIVE_SEEN: Callable[[int], dict] | None = None
"""Set by `live.py`: what is on a port now (`program`, `path`), or a refusal with its sentence. The card reads
it to say whether the program named is the one there; without it the card cannot say, and cannot be approved."""


def _live_parts(args: Mapping) -> tuple[int, str, str, int] | None:
    """The port, the program, its full path and the hours, when each can be read plainly; else None."""
    port, program, path, hours = args.get("port"), args.get("program"), args.get("path"), args.get("hours")
    if type(port) is not int or not 1 <= port <= 65535 or type(hours) is not int or hours not in LIVE_HOURS:
        return None
    if not isinstance(program, str) or not _LIVE_PROGRAM.fullmatch(program.strip()):
        return None
    if not isinstance(path, str) or not path.strip() or len(path) > LIVE_PATH_MAX or not path.isprintable():
        return None
    return port, program.strip(), path.strip(), hours


def live_shown_whole(args: object) -> bool:
    """Whether the card for this `show_live` call names the port, the program, its full path and the hours.
    When not, the Owner's yes on it is not enough: `live.py` refuses."""
    try:
        return isinstance(args, Mapping) and _live_parts(args) is not None
    except Exception:
        return False


def _cut_name(text: str, most: int) -> str:
    return text if len(text) <= most else text[: most - 1] + "…"


def _cut_middle(text: str, most: int) -> str:
    if len(text) <= most:
        return text
    half = (most - 1) // 2
    return text[:half] + "…" + text[-(most - 1 - half):]


def _live_mismatch(port: int, program: str, path: str) -> str:
    """'' when the program named, at its path, is the one on the port now; else the card's headline."""
    if LIVE_SEEN is None:
        return LIVE_UNSEEN
    try:
        seen = LIVE_SEEN(port)
    except Exception as refused:
        return f"Show it live: {refused} Nothing will be opened."
    if (not isinstance(seen, dict) or str(seen.get("program", "")).casefold() != program.casefold()
            or os.path.normcase(str(seen.get("path", ""))) != os.path.normcase(path)):
        return LIVE_NOT_THERE
    return ""


def live_send(args: Mapping, command: str) -> Send:
    """What an Agent's `show_live` call opens, in the Owner's words: the port, the program the visitor reaches
    and its full path, and for how long. Whatever cannot be read, or a program that is not the one on the port
    now, makes the card say it cannot be approved."""
    parts = _live_parts(args)
    if parts is None:
        return Send(kind="live", to=LIVE_TO, subject=live_title(args.get("title")), body="",
                    command=command, headline=LIVE_NOT_WHOLE)
    port, program, path, hours = parts
    body = (f"Shows localhost:{port}, run by {_cut_name(program, LIVE_NAME_SHOWN)} ({_cut_middle(path, LIVE_PATH_SHOWN)}),"
            f" for {hours} {'hour' if hours == 1 else 'hours'}, while Joyfillia is open.\n{LIVE_CHECKED}")
    return Send(kind="live", to=LIVE_TO, subject=live_title(args.get("title")), body=body, command=command,
                headline=_live_mismatch(port, program, path))


# ── what the Owner is shown ──────────────────────────────────────────────────

_KINDS = {"email": "Email", "message": "Message", "web": "Web request", "handoff": "Hand-off",
          "publish": "Publish a copy", "live": "Show it live"}


def rule_key(tool_call_id: str) -> str:
    """One answer per send: Hermes remembers an answer by this key, so every send has its own."""
    return "joybot-send:" + tool_call_id


def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def _cut(text: str, most: int) -> str:
    return text if len(text) <= most else text[:most] + "…"


def _where(send: Send) -> str:
    to = _one_line(send.to)
    if send.kind in ("publish", "live") and send.headline.strip():
        return _one_line(send.headline)
    if send.kind == "folder":
        if send.headline.strip():
            return _one_line(send.headline)
        return f"Change {to}" if to else "Change outside the folder"
    what = _KINDS.get(send.kind) or send.command.split(" ", 1)[0] or "Tool"
    return f"{what} to {to}" if to else what


def summary(send: Send, redact: Callable[[str], str] | None = None) -> str:
    """One line saying what goes where: "Email to anna@example.com: Quote for 40 boxes".
    Secrets are hidden before the line is cut, so no part of one is left at the cut."""
    subject = _one_line(send.subject)
    if send.kind == "folder" and send.headline.strip() and send.to.strip():
        subject = subject or _one_line(send.to)  # the headline does not name the place: the line does
    line = f"{_where(send)}: {subject}" if subject else _where(send)
    if redact is not None:
        line = _checked(line, redact)
    return line if len(line) <= SUMMARY_MAX else line[: SUMMARY_MAX - 1] + "…"


HIDDEN = "[hidden]"
# A sign-in written on the command line, which a hider of keys does not know as a secret.
_SIGN_INS = (
    (re.compile(r"""(?<![\w-])(--user|--proxy-user|-u|-U)(\s+|=)(["'])([^:"']+):[^"']*\3"""), r"\1\2\3\4:" + HIDDEN + r"\3"),
    (re.compile(r"""(?<![\w-])(--user|--proxy-user|-u|-U)(\s+|=)([^\s:"']+):\S+"""), r"\1\2\3:" + HIDDEN),
    (re.compile(r"""(?<![\w-])(--password)(\s+|=)(["'])[^"']*\3"""), r"\1\2\3" + HIDDEN + r"\3"),
    (re.compile(r"""(?<![\w-])(--password)(\s+|=)[^\s"']\S*"""), r"\1\2" + HIDDEN),
    (re.compile(r"""(://[^/\s:@"']+):[^@\s/"']+@"""), r"\1:" + HIDDEN + "@"),
)


def _checked(text: str, redact: Callable[[str], str]) -> str:
    """`text` with secrets hidden. If that cannot be done, none of it is shown."""
    if not text:
        return ""
    try:
        for sign_in, shown in _SIGN_INS:
            text = sign_in.sub(shown, text)
        hidden = redact(text)
    except Exception:
        return UNCHECKED
    return hidden if isinstance(hidden, str) else UNCHECKED


def words_shown(send: Send, redact: Callable[[str], str]) -> list[str]:
    """What the call would write (`written.py`), for the card and the kept request: whole, its secrets masked."""
    return [] if send.words is None else [written.drawn(send.words, lambda text: _checked(text, redact))]


def words_problem(send: Send, redact: Callable[[str], str], card: str) -> str | None:
    """Why the Owner cannot be shown those words whole, as the Agent is told it; None when he can, or has none to see.
    `card`: the whole card. The engine hides secrets in it once more before it is drawn, and a secret may begin in one
    line and end in another (review 378)."""
    if send.words is None:
        return None
    shown = written.drawn(send.words, lambda text: _checked(text, redact))
    return written.problem(send.words, lambda text: _checked(text, redact), unchecked=UNCHECKED) or (
        None if shown in _checked(card, redact) else written.WOULD_HIDE)


REQUEST_LINE = "Request "


def card_text(send: Send, redact: Callable[[str], str], request_number: int | None = None) -> str:
    """What Hermes's approval card shows: who, the subject, and the start of what is sent.
    Each part has its secrets hidden before it is cut.

    The last line names the request on the list, when there is one. Hermes lists a waiting card by
    its text alone, so that line is how another screen answers this card and no other. It comes
    last, after everything the Agent wrote, so nothing an Agent sends can pass for it."""
    lines = [_checked(_where(send), redact)]
    if lines == [UNCHECKED]:
        lines = [UNCHECKED]  # nothing can be checked, so it is said once
    else:
        if send.subject.strip():
            lines.append("Subject: " + _checked(_one_line(send.subject), redact))
        if send.body.strip():
            lines.append(_cut(_checked(send.body.strip(), redact), CARD_BODY_MAX))
        elif not send.subject.strip():
            lines.append(_cut(_checked(send.command.strip(), redact), CARD_BODY_MAX))
        lines += words_shown(send, redact)
    if request_number is not None:
        lines.append(f"{REQUEST_LINE}{request_number}")
    return card_mark(send) + "\n" + "\n".join(lines)


def card_mark(send: Send) -> str:
    """The card's first line, by the kind of request: one of `CARD_MARKS`."""
    if send.kind == "folder" and send.headline == INSTRUCTIONS_HEADLINE:
        return INSTRUCTIONS_MARK
    if send.headline in CANNOT_READ_HEADLINES:
        return CANNOT_READ_MARK
    return {"folder": FOLDER_MARK, "publish": PUBLISH_MARK}.get(send.kind, CARD_MARK)


HISTORY_HEADLINE = "Something appeared in this folder's hidden history that would make git run a program"
HISTORY_UNREAD_HEADLINE = "Joyfillia could not read this folder's hidden history"
HISTORY_HELD = "Joyfillia has put it out of action. Approve keeps it, Decline removes it."
HISTORY_PARTLY = (
    "Joyfillia put out of action what it could. What is marked above is still active. "
    "Approve keeps all of it, Decline removes all of it."
)
HISTORY_NOT_HELD = "Joyfillia could not put it out of action, so it is still active. Approve keeps it, Decline removes it."
HISTORY_TOO_MANY = (
    "it has more folders than Joyfillia can look through, so a history deep inside may not be seen. This is a notice: "
    "there is nothing to approve, and it comes back while the folder is this big."
)
HISTORY_UNREAD = "Until it can be read, Joyfillia cannot see what is in it. Approve if you expected this; it will be asked about again when it changes."
HISTORY_NOBODY_ASKED = "Found after work nobody was watching. Nobody was asked at the time."


def history_send(where: str, places: list[str], *, nobody_asked: bool, held: str = "all") -> Send:
    """The card for what appeared in a folder's hidden history, or what of it could not be read: what
    it is and where, and one true line on whether it is out of action (`held`: all, some, none, unread,
    notice). Values of settings are never in it: they may hold a key."""
    if held == "notice":
        lines = [HISTORY_UNREAD_HEADLINE + ":", *places]
    elif held == "unread":
        lines = [HISTORY_UNREAD_HEADLINE + ":", *places, HISTORY_UNREAD]
    else:
        ending = {"all": HISTORY_HELD, "some": HISTORY_PARTLY, "none": HISTORY_NOT_HELD}[held]
        lines = [HISTORY_HEADLINE + ":", *places, ending]
    if nobody_asked:
        lines.append(HISTORY_NOBODY_ASKED)
    return Send(kind="folder", to=where, subject="", body="\n".join(lines), command="")


def detail(send: Send, redact: Callable[[str], str]) -> dict[str, str]:
    """What is kept for the Owner to read before answering, with secrets hidden and long text cut."""
    return {
        "to": _checked(_one_line(send.to), redact),
        "subject": _checked(_one_line(send.subject), redact),
        "body": "\n".join([_cut(_checked(send.body, redact), BODY_MAX), *words_shown(send, redact)]),
        "command": _cut(_checked(send.command, redact), BODY_MAX),
    }
