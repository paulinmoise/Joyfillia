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
from urllib.parse import urlsplit

from . import handoff as handoff_part
from .handoff import Handoff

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
CARD_MARKS = (CARD_MARK, FOLDER_MARK, PLUGIN_MARK, PUBLISH_MARK, INSTALL_MARK)
"""Every first line the app answers a card by (`apps/desktop/src/plugins/joybot/cardMarks.ts` holds the same five)."""
UNCHECKED = "[could not be checked for secrets]"
UNREADABLE = "This call could not be read, so it is treated as sending something outside."


@dataclass(frozen=True)
class Send:
    kind: str            # 'email' | 'message' | 'web' | 'tool'
    to: str              # who or where: an address, a channel, a host; '' when not known
    subject: str         # '' when there is none
    body: str            # what is sent, as far as the call shows it
    command: str         # the raw command or the tool's name and arguments, for the Owner to read
    headline: str = ""   # for a change in a folder: what it is, when "Change <place>" does not say it


# ── reading a command line ───────────────────────────────────────────────────

_SEPARATORS = ";\n|&()`"
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://\S+$")
_HOSTLIKE = re.compile(r"^(localhost|[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(:\d+)?(/\S*)?$")
_REMOTE_PATH = re.compile(r"^(?:[^@/\\:\s]+@)?([A-Za-z0-9][A-Za-z0-9.-]+):")
# Programs that only run another program: their flags that take a value, and how many words of
# their own stand before the program they run.
_WRAPPERS: dict[str, tuple[frozenset[str], int]] = {
    "sudo": (frozenset({"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U", "--user", "--group"}), 0),
    "env": (frozenset({"-u", "-C", "-S", "--unset", "--chdir"}), 0),
    "time": (frozenset({"-f", "-o", "--format", "--output"}), 0),
    "timeout": (frozenset({"-k", "-s", "--kill-after", "--signal"}), 1),
    "nice": (frozenset({"-n", "--adjustment"}), 0),
    "ionice": (frozenset({"-c", "-n", "-p"}), 0),
    "stdbuf": (frozenset({"-i", "-o", "-e"}), 0),
    "xargs": (frozenset({"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "--max-args", "--max-procs", "--replace",
                         "--delimiter", "--arg-file", "--max-lines", "--max-chars", "--eof"}), 0),
    "exec": (frozenset({"-a"}), 0),
    "start": (frozenset({"/d"}), 0),
    "nohup": (frozenset(), 0), "call": (frozenset(), 0), "command": (frozenset(), 0), "winpty": (frozenset(), 0),
    "setsid": (frozenset(), 0),
}
_FIND_RUNS = {"-exec", "-execdir", "-ok", "-okdir"}
_PROXY_NAMES = {"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"}
_RUNNERS = {"npx", "pnpx", "bunx", "uvx"}
_POWERSHELLS = {"powershell", "pwsh"}
_SHELLS = {"bash", "sh", "zsh", "dash", "cmd"} | _POWERSHELLS
_SHELL_VALUE_FLAGS = {"--rcfile", "--init-file", "-executionpolicy", "-ex", "-ep", "-windowstyle", "-w",
                      "-workingdirectory", "-wd", "-configurationname", "-inputformat", "-outputformat", "-version",
                      "-psconsolefile", "-settingsfile", "-custompipename"}
_EXTENSIONS = (".exe", ".cmd", ".bat", ".ps1")
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}
_SENDING = {"POST", "PUT", "PATCH", "DELETE"}
_METHODS = _SENDING | {"GET", "HEAD", "OPTIONS"}
_MAX_DEPTH = 3


def _commands(text: str) -> list[list[str]]:
    """The command line as a list of commands, each a list of words. Quotes are honoured; nothing is run."""
    commands: list[list[str]] = []
    words: list[str] = []
    word: list[str] = []
    quote = ""
    started = False

    def end_word() -> None:
        nonlocal started
        if started:
            words.append("".join(word))
        word.clear()
        started = False

    def end_command() -> None:
        nonlocal words
        end_word()
        if words:
            commands.append(words)
        words = []

    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\" and quote == '"' and i + 1 < len(text) and text[i + 1] in '"\\':
                word.append(text[i + 1])
                i += 1
            elif ch == quote:
                quote = ""
            else:
                word.append(ch)
        elif ch in "'\"":
            quote, started = ch, True
        elif ch in "\\`" and text[i + 1: i + 3] == "\r\n":
            i += 2  # a line continued, the shell's way or PowerShell's
        elif ch in "\\`" and text[i + 1: i + 2] == "\n":
            i += 1
        elif ch in " \t\r":
            end_word()
        elif ch in _SEPARATORS:
            end_command()
        else:
            word.append(ch)
            started = True
        i += 1
    end_command()
    return commands


@functools.lru_cache(maxsize=4096)
def _program(word: str) -> str:
    """Remembered: a long command asks it of the same few words thousands of times (brief 129)."""
    name = re.split(r"[/\\]", word.lower())[-1]
    for extension in _EXTENSIONS:
        if name.endswith(extension):
            return name[: -len(extension)]
    return name


def _unwrapped(words: list[str]) -> tuple[list[str], bool]:
    """The words from the program on: without `NAME=value`, `sudo`, `timeout 30` and the like, or an
    `npx` in front. And whether a proxy was named on the way, which sends a "local" request elsewhere."""
    rest, proxied = list(words), False
    while rest:
        if _ASSIGNMENT.match(rest[0]):
            proxied = proxied or rest[0].split("=", 1)[0].upper() in _PROXY_NAMES
            rest = rest[1:]
            continue
        program = _program(rest[0])
        if program == "find":
            runs = next((index for index, word in enumerate(rest) if word in _FIND_RUNS), None)
            if runs is None:
                break
            rest = rest[runs + 1:]
            continue
        if program not in _WRAPPERS:
            break
        value_flags, own_words = _WRAPPERS[program]
        rest = rest[1:]
        while rest and (rest[0].startswith("-") or (program == "start" and re.match(r"^/[A-Za-z]+$", rest[0]))):
            takes_value = rest[0] in value_flags or rest[0].lower() in value_flags
            rest = rest[2:] if takes_value else rest[1:]
        rest = rest[own_words:]
        if program == "start" and rest and rest[0] == "":
            rest = rest[1:]  # the window's title, given empty
    if rest and _program(rest[0]) in _RUNNERS:
        rest = rest[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[1:]
    return rest, proxied


def _shell_command(program: str, words: list[str]) -> str | None:
    """The command line a shell is handed to run. '': none that can be judged here, such as a script
    file. None: it is there but cannot be read (PowerShell's encoded form)."""
    given = words[1:]
    if program == "cmd":
        at = next((index for index, word in enumerate(given) if word.lower() in ("/c", "/k")), None)
        return "" if at is None else " ".join(given[at + 1:])
    index = 0
    while index < len(given):
        word = given[index]
        flag = word.lower()
        if not word.startswith(("-", "+")):
            # PowerShell runs loose words as a command; the other shells take them as a script file.
            return " ".join(given[index:]) if program in _POWERSHELLS else ""
        if program in _POWERSHELLS:
            if flag == "-ec" or (len(flag) >= 2 and "-encodedcommand".startswith(flag)):
                return None
            if len(flag) >= 2 and "-command".startswith(flag):
                return " ".join(given[index + 1:])
            if len(flag) >= 2 and "-file".startswith(flag):
                return ""
        elif re.match(r"^-[A-Za-z]*c$", word):
            return " ".join(given[index + 1:])
        takes_value = flag in _SHELL_VALUE_FLAGS or (program not in _POWERSHELLS and re.match(r"^[-+][A-Za-z]*[oO]$", word))
        index += 2 if takes_value else 1
    return ""


def _option(words: list[str], *names: str) -> str:
    """The value of `--name value` or `--name=value`; '' when it is not given."""
    for index, word in enumerate(words):
        for name in names:
            if word == name:
                return words[index + 1] if index + 1 < len(words) else ""
            if word.startswith(name + "="):
                return word[len(name) + 1:]
    return ""


def _host(url: str) -> str:
    try:
        return (urlsplit(url if "://" in url else "//" + url).hostname or "").lower()
    except ValueError:
        return ""


def _is_local(host: str) -> bool:
    return host in _LOCAL_HOSTS or host.endswith(".localhost")


# ── the rules for a terminal command ─────────────────────────────────────────

_MAIL_ACTIONS = {"send", "reply", "reply-all", "forward"}


def _agentmail(words: list[str]) -> Send | None:
    actions = []
    for word in words[1:]:
        if word.startswith("-"):
            break
        actions.append(word.split(":")[-1].lower())
    if not _MAIL_ACTIONS.intersection(actions):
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

    def __post_init__(self) -> None:
        self.data, self.urls, self.loose = [], [], []


_CURL_DATA_LONG = ("--data", "--data-raw", "--data-binary", "--data-urlencode", "--data-ascii", "--json", "--form",
                   "--form-string", "--upload-file")
_CURL_VALUE_LONG = ("--header", "--output", "--user", "--user-agent", "--referer", "--cookie", "--cookie-jar",
                    "--max-time", "--connect-timeout", "--proxy", "--retry", "--cacert", "--cert", "--key",
                    "--write-out", "--dump-header", "--range", "--config", "--resolve", "--oauth2-bearer",
                    "--connect-to", "--proxy-user", "--preproxy", "--socks4", "--socks4a", "--socks5",
                    "--socks5-hostname")
_CURL_THROUGH = ("--proxy", "--resolve", "--connect-to", "--preproxy", "--socks4", "--socks4a", "--socks5",
                 "--socks5-hostname")
_CURL_VALUE_SHORT = "oHuAebcwxmKEDrCYyzQtPU"
_WGET_DATA = ("--post-data", "--post-file", "--body-data", "--body-file")
_WGET_VALUE = ("--header", "--output-document", "--output-file", "--user", "--password", "--user-agent", "--tries",
               "--timeout", "-O", "-o", "-U", "-t", "-T", "-P")
_POWERSHELL_DATA = ("-body", "-infile", "-form")
_POWERSHELL_VALUE = ("-headers", "-contenttype", "-outfile", "-useragent", "-credential", "-timeoutsec",
                     "-sessionvariable", "-websession", "-proxy", "-authentication", "-token")
# PowerShell takes a parameter's name cut short. The names that make a request a send come first.
_POWERSHELL_NAMES = ("-method", "-uri", *_POWERSHELL_DATA, *_POWERSHELL_VALUE)
_SPLAT = re.compile(r"^@[A-Za-z_]\w*$")


def _powershell_name(typed: str) -> str:
    if typed in _POWERSHELL_NAMES or len(typed) < 2:
        return typed
    return next((name for name in _POWERSHELL_NAMES if name.startswith(typed)), typed)


def _curl(words: list[str]) -> _Request:
    request = _Request()
    index = 1
    while index < len(words):
        word = words[index]
        following = words[index + 1] if index + 1 < len(words) else ""
        name, _, attached = word.partition("=")
        if word.startswith("--"):
            if name == "--request":
                request.method = attached if "=" in word else following
                index += "=" not in word
            elif name in _CURL_DATA_LONG:
                request.data.append(attached if "=" in word else following)
                index += "=" not in word
            elif name == "--url":
                request.urls.append(attached if "=" in word else following)
                index += "=" not in word
            elif name in _CURL_VALUE_LONG:
                request.unread = request.unread or name == "--config"
                request.through = request.through or name in _CURL_THROUGH
                index += "=" not in word
        elif word.startswith("-") and len(word) > 1:
            for position, letter in enumerate(word[1:], start=1):
                rest = word[position + 1:]
                if letter == "X":
                    request.method = rest or following
                elif letter in "dFT":
                    request.data.append(rest or following)
                elif letter == "K":
                    request.unread = True
                elif letter == "x":
                    request.through = True
                elif letter not in _CURL_VALUE_SHORT:
                    continue
                index += not rest
                break
        else:
            request.loose.append(word)
        index += 1
    return request


def _wget(words: list[str]) -> _Request:
    request = _Request()
    index = 1
    while index < len(words):
        word = words[index]
        following = words[index + 1] if index + 1 < len(words) else ""
        name, _, attached = word.partition("=")
        if name == "--method":
            request.method = attached if "=" in word else following
            index += "=" not in word
        elif name in _WGET_DATA:
            request.data.append(attached if "=" in word else following)
            index += "=" not in word
        elif word in _WGET_VALUE:
            index += 1
        elif not word.startswith("-"):
            request.loose.append(word)
        index += 1
    return request


def _powershell_request(words: list[str]) -> _Request:
    request = _Request()
    index = 1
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
            elif name in _POWERSHELL_DATA:
                request.data.append(value)
            elif name not in _POWERSHELL_VALUE:
                index += 1
                continue
            index += not colon
        else:
            request.unread = request.unread or bool(_SPLAT.match(word))  # `irm @p`: the request is in a variable
            request.loose.append(word)
        index += 1
    return request


def _httpie(words: list[str]) -> _Request:
    request = _Request()
    loose = [word for word in words[1:] if not word.startswith("-")]
    if loose and loose[0].upper() in _METHODS:
        request.method, loose = loose[0], loose[1:]
    if loose:
        request.urls.append(loose[0])
        request.data.extend(item for item in loose[1:] if "=" in item or "@" in item)
    return request


_REQUESTERS: dict[str, Callable[[list[str]], _Request]] = {
    "curl": _curl, "wget": _wget, "invoke-webrequest": _powershell_request, "invoke-restmethod": _powershell_request,
    "iwr": _powershell_request, "irm": _powershell_request, "http": _httpie, "https": _httpie,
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


def _web(words: list[str], proxied: bool = False) -> Send | None:
    reader = _REQUESTERS.get(_program(words[0]))
    if reader is None:
        return None
    request = reader(words)
    method = request.method.upper()
    if not (method in _SENDING or (not method and request.data) or request.unread):
        return None
    urls = request.urls + [word for word in request.loose if _URL.match(word)]
    if not urls:
        urls = [word for word in request.loose if _HOSTLIKE.match(word)][:1]
    detour = proxied or request.through
    outside_urls = [url for url in urls if detour or not _is_local(_host(url))]
    if urls and not outside_urls:
        return None  # a request to this PC
    url = outside_urls[0] if outside_urls else ""
    host = _host(url)
    if host == "api.agentmail.to":
        path = urlsplit(url if "://" in url else "//" + url).path.rstrip("/")
        if path.rsplit("/", 1)[-1] in _MAIL_ACTIONS:
            to, subject, body = _mail_fields(request.data)
            return Send(kind="email", to=to, subject=subject, body=body, command="")
    return Send(kind="web", to=host, subject="", body="", command="")


_GIT_VALUE_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
_GH_ACTIONS = {"create", "comment", "merge", "close", "reopen", "edit", "delete", "upload", "review", "set", "run",
               "rerun", "cancel", "enable", "disable", "sync", "fork"}
_GH_API_FIELDS = ("-f", "-F", "--field", "--raw-field", "--input")
_MAILERS = {"mail", "mailx", "sendmail", "mutt", "send-mailmessage"}
_SSH_VALUE_FLAGS = set("-b -c -D -E -e -F -I -i -J -L -l -m -O -o -p -Q -R -S -W -w -B".split())
_PUBLISHERS = {"npm": "publish", "pnpm": "publish", "yarn": "publish", "bun": "publish", "cargo": "publish",
               "twine": "upload", "docker": "push", "podman": "push", "gem": "push"}
_RCLONE_SENDS = {"copy", "sync", "move", "copyto", "moveto", "bisync"}
_RCLONE_REMOTE = re.compile(r"^([A-Za-z0-9_-]{2,}):")  # two letters at least: `C:` is a drive


def _plain(words: list[str]) -> list[str]:
    return [word for word in words if not word.startswith("-")]


def _other(words: list[str]) -> Send | None:
    """Pushing code, copying files to another computer, the computer's own mail commands."""
    program = _program(words[0])
    if program == "git":
        rest, index = [], 1
        while index < len(words):
            if words[index] in _GIT_VALUE_FLAGS:
                index += 1
            elif not words[index].startswith("-"):
                rest = words[index:]
                break
            index += 1
        if rest and rest[0] == "push":
            return Send(kind="web", to=(_plain(rest[1:]) or [""])[0], subject="", body="", command="")
        if rest and rest[0] == "send-email":
            return Send(kind="email", to=_option(rest, "--to"), subject=_option(rest, "--subject"), body="", command="")
        return None
    if program == "gh":
        actions = [word.lower() for word in _plain(words[1:])[:2]]
        if actions[:1] == ["api"]:
            method = _option(words, "-X", "--method").upper()
            fields = any(word.split("=", 1)[0] in _GH_API_FIELDS for word in words)
            sends = method in _SENDING or (not method and fields)
        else:
            sends = len(actions) == 2 and actions[1] in _GH_ACTIONS
        return Send(kind="web", to="github.com", subject="", body="", command="") if sends else None
    if program in ("nc", "ncat", "netcat"):
        if any(word == "--listen" or re.match(r"^-[A-Za-z]*l", word) for word in words[1:]):
            return None
        host = next((word.lower() for word in _plain(words[1:]) if not word.isdigit()), "")
        return None if _is_local(host) else Send(kind="web", to=host, subject="", body="", command="")
    if program in ("ssh", "plink", "ssh-copy-id"):
        index = 1
        while index < len(words) and words[index].startswith("-"):
            index += 2 if words[index] in _SSH_VALUE_FLAGS else 1
        if index >= len(words):
            return None
        host = words[index].rsplit("@", 1)[-1].lower()
        return None if _is_local(host) else Send(kind="web", to=host, subject="", body="", command="")
    if program in ("ftp", "lftp", "tftp"):
        host = _host(next((word for word in _plain(words[1:]) if _URL.match(word) or _HOSTLIKE.match(word)), ""))
        return None if host and _is_local(host) else Send(kind="web", to=host, subject="", body="", command="")
    if program == "aws":
        plain = _plain(words[1:])
        to_bucket = plain[:1] == ["s3"] and len(plain) >= 4 and plain[1] in ("cp", "mv", "sync") and plain[-1].startswith("s3://")
        return Send(kind="web", to=_host(plain[-1]), subject="", body="", command="") if to_bucket else None
    if program == "rclone":
        plain = _plain(words[1:])
        remote = _RCLONE_REMOTE.match(plain[-1]) if len(plain) >= 3 and plain[0] in _RCLONE_SENDS else None
        return Send(kind="web", to=remote.group(1), subject="", body="", command="") if remote else None
    if _PUBLISHERS.get(program) and _plain(words[1:])[:1] == [_PUBLISHERS[program]]:
        return Send(kind="web", to="", subject="", body="", command="")
    if program in ("scp", "rsync", "sftp"):
        for word in _plain(words[1:]):
            found = _REMOTE_PATH.match(word)
            if found:
                return Send(kind="web", to=found.group(1).lower(), subject="", body="", command="")
            if program == "sftp":
                return Send(kind="web", to=word.rsplit("@", 1)[-1].lower(), subject="", body="", command="")
        return None
    if program in _MAILERS:
        to = _option(words, "-To", "-to") or next((word for word in _plain(words[1:]) if "@" in word), "")
        return Send(kind="email", to=to, subject=_option(words, "-s", "-Subject", "-subject"), body="", command="")
    return None


def _terminal(command: str, depth: int = 0) -> Send | None:
    for words in _commands(command):
        words, proxied = _unwrapped(words)
        if not words:
            continue
        program = _program(words[0])
        if program == "eval" and depth < _MAX_DEPTH:
            found = _terminal(" ".join(words[1:]), depth + 1)
        elif program in _SHELLS and depth < _MAX_DEPTH:
            # What the shell is handed to run is a command line of its own.
            inner = _shell_command(program, words)
            if inner is None:
                found = Send(kind="tool", to="", subject="", body=UNREADABLE, command="")
            else:
                found = _terminal(inner, depth + 1) if inner else None
        elif program == "agentmail":
            found = _agentmail(words)
        else:
            found = _handoff_send(words) or _web(words, proxied) or _other(words)
        if found is not None:
            return replace(found, command=command)
    return None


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


def _handoffs(command: str, depth: int = 0) -> list[Handoff]:
    found: list[Handoff] = []
    for words in _commands(command):
        words, _ = _unwrapped(words)
        if not words:
            continue
        program = _program(words[0])
        if program == "eval" and depth < _MAX_DEPTH:
            found += _handoffs(" ".join(words[1:]), depth + 1)
        elif program in _SHELLS and depth < _MAX_DEPTH:
            inner = _shell_command(program, words)
            found += _handoffs(inner, depth + 1) if inner else []
        else:
            handed = handoff_part.read(words)
            found += [handed] if handed is not None else []
    return found


def handoff(tool_name: object, args: object) -> Handoff | None:
    """The hand-off that call starts, if it starts one: one that may do more than file tools
    before one that may not. None for any other call, and for anything that cannot be read."""
    try:
        readable: Mapping = args if isinstance(args, Mapping) else {}
        if tool_name == "terminal":
            command = readable.get("command")
        elif tool_name == "process_manage" and readable.get("action") in ("write", "submit"):
            command = readable.get("data")
        else:
            return None
        found = _handoffs(command) if isinstance(command, str) else []
    except Exception:
        return None
    return next((handed for handed in found if not handed.file_tools_only), found[0] if found else None)


# ── tools that are a send by their name ──────────────────────────────────────

_MESSAGE_TOOLS = {"discord", "discord_admin", "feishu_drive_reply_comment", "feishu_drive_add_comment", "a2a_call",
                  "a2a_orchestrate", "meet_say"}
_ACTION_TOOLS = {"discord", "discord_admin"}
_READING = ("list", "get", "read", "search", "fetch")
_INSIDE_DELIVERY = {"", "local", "origin"}
_TO_KEYS = ("to", "channel_id", "channel", "recipient", "recipients", "chat_id", "user_id", "target", "agent", "url")
_BODY_KEYS = ("text", "body", "content", "message", "html", "prompt")


def _field(args: Mapping, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = args.get(key)
        if isinstance(value, list) and value:
            return ", ".join(str(one) for one in value)
        if isinstance(value, (str, int)) and not isinstance(value, bool) and str(value).strip():
            return str(value)
    return ""


def _mail_recipients(args: Mapping, *, reply: bool) -> str:
    """Everyone an email tool's call goes to: the copies and hidden copies too, which an Agent
    could otherwise add unseen. A reply names no address, so it is said in words who gets it."""
    named = [_field(args, _TO_KEYS)]
    if reply and not named[0]:
        to_all = args.get("replyAll") is True or args.get("reply_all") is True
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
    to, body = _field(args, _TO_KEYS), _field(args, _BODY_KEYS)
    last = tool_name.rsplit("__", 1)[-1].lower()
    is_mail = "mail" in tool_name.lower() and any(word in last for word in ("send", "reply", "forward"))
    if not is_mail:
        return Send(kind="tool", to=to, subject="", body=body, command=shown)
    everyone = _mail_recipients(args, reply="reply" in last)
    return Send(kind="email", to=everyone, subject=_field(args, ("subject",)), body=body, command=shown)


def _shown(tool_name: str, args: Mapping) -> str:
    try:
        return f"{tool_name} {json.dumps(dict(args), ensure_ascii=False, default=str)}"
    except (TypeError, ValueError):
        return tool_name


def classify(tool_name: str, args: Mapping[str, object]) -> Send | None:
    """What this tool call sends outside the Company. None: it sends nothing outside. Never raises.

    A call that cannot be judged because a rule failed counts as a send: the Owner is asked.
    """
    try:
        return _classify(tool_name, args)
    except Exception:
        if not isinstance(tool_name, str) or not tool_name:
            return None
        return Send(kind="tool", to="", subject="", body=UNREADABLE, command=tool_name)


def _classify(tool_name: object, args: object) -> Send | None:
    if not isinstance(tool_name, str) or not tool_name:
        return None
    readable: Mapping = args if isinstance(args, Mapping) else {}
    if tool_name == "terminal":
        command = readable.get("command")
        return _terminal(command) if isinstance(command, str) else None
    if tool_name == "process_manage":
        # Typed into a program that is already running: a shell there runs it like any command.
        typed = readable.get("data")
        return _terminal(typed) if readable.get("action") in ("write", "submit") and isinstance(typed, str) else None

    shown = _shown(tool_name, readable)
    to, body = _field(readable, _TO_KEYS), _field(readable, _BODY_KEYS)
    if tool_name in _MESSAGE_TOOLS:
        action = readable.get("action")
        if tool_name in _ACTION_TOOLS and isinstance(action, str) and action.lower().startswith(_READING):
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
        if not isinstance(deliver, str) or deliver.strip().lower() in _INSIDE_DELIVERY:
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
    if request_number is not None:
        lines.append(f"{REQUEST_LINE}{request_number}")
    return card_mark(send) + "\n" + "\n".join(lines)


def card_mark(send: Send) -> str:
    """The card's first line, by the kind of request: one of `CARD_MARKS`."""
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
        "body": _cut(_checked(send.body, redact), BODY_MAX),
        "command": _cut(_checked(send.command, redact), BODY_MAX),
    }
