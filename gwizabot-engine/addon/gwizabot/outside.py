"""Which tool calls send something outside the Company, and what the Owner is shown of them.

Standard library only. It reads a call the way a careful person would, it does not run anything.
It is a rule Agents are held to, not a wall: a send made by clicking in the browser, or by code
the Agent writes and runs itself, is not recognised here.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from urllib.parse import urlsplit

SUMMARY_MAX = 140
BODY_MAX = 4000
CARD_BODY_MAX = 600
CARD_MARK = "GwizaBot: sending outside"
UNCHECKED = "[could not be checked for secrets]"
UNREADABLE = "This call could not be read, so it is treated as sending something outside."


@dataclass(frozen=True)
class Send:
    kind: str            # 'email' | 'message' | 'web' | 'tool'
    to: str              # who or where: an address, a channel, a host; '' when not known
    subject: str         # '' when there is none
    body: str            # what is sent, as far as the call shows it
    command: str         # the raw command or the tool's name and arguments, for the Owner to read


# ── reading a command line ───────────────────────────────────────────────────

_SEPARATORS = ";\n|&()`"
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://\S+$")
_HOSTLIKE = re.compile(r"^(localhost|[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(:\d+)?(/\S*)?$")
_REMOTE_PATH = re.compile(r"^(?:[^@/\\:\s]+@)?([A-Za-z0-9][A-Za-z0-9.-]+):")
_PREFIXES = {"sudo", "env", "time", "nohup", "call", "exec", "command"}
_RUNNERS = {"npx", "pnpx", "bunx", "uvx"}
_SHELLS = {"bash", "sh", "zsh", "dash", "powershell", "pwsh", "cmd"}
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
        elif ch == "\\" and i + 1 < len(text) and text[i + 1] == "\n":
            i += 1  # a line continued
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


def _program(word: str) -> str:
    name = re.split(r"[/\\]", word.lower())[-1]
    for extension in _EXTENSIONS:
        if name.endswith(extension):
            return name[: -len(extension)]
    return name


def _unwrapped(words: list[str]) -> list[str]:
    """The words from the program on: without `NAME=value`, `sudo` and the like, or an `npx` in front."""
    rest = list(words)
    while rest and (_ASSIGNMENT.match(rest[0]) or _program(rest[0]) in _PREFIXES):
        rest = rest[1:]
    if rest and _program(rest[0]) in _RUNNERS:
        rest = rest[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[1:]
    return rest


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

    def __post_init__(self) -> None:
        self.data, self.urls, self.loose = [], [], []


_CURL_DATA_LONG = ("--data", "--data-raw", "--data-binary", "--data-urlencode", "--data-ascii", "--json", "--form",
                   "--form-string", "--upload-file")
_CURL_VALUE_LONG = ("--header", "--output", "--user", "--user-agent", "--referer", "--cookie", "--cookie-jar",
                    "--max-time", "--connect-timeout", "--proxy", "--retry", "--cacert", "--cert", "--key",
                    "--write-out", "--dump-header", "--range", "--config", "--resolve", "--oauth2-bearer")
_CURL_VALUE_SHORT = "oHuAebcwxmKEDrCYyzQtP"
_WGET_DATA = ("--post-data", "--post-file", "--body-data", "--body-file")
_WGET_VALUE = ("--header", "--output-document", "--output-file", "--user", "--password", "--user-agent", "--tries",
               "--timeout", "-O", "-o", "-U", "-t", "-T", "-P")
_POWERSHELL_DATA = ("-body", "-infile", "-form")
_POWERSHELL_VALUE = ("-headers", "-contenttype", "-outfile", "-useragent", "-credential", "-timeoutsec",
                     "-sessionvariable", "-websession", "-proxy", "-authentication", "-token")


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
            elif name in _CURL_VALUE_LONG and "=" not in word:
                index += 1
        elif word.startswith("-") and len(word) > 1:
            for position, letter in enumerate(word[1:], start=1):
                rest = word[position + 1:]
                if letter == "X":
                    request.method = rest or following
                elif letter in "dFT":
                    request.data.append(rest or following)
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
        name, colon, _ = word.lower().partition(":")
        if word.startswith("-"):
            value = word[len(name) + 1:] if colon else following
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


def _web(words: list[str]) -> Send | None:
    reader = _REQUESTERS.get(_program(words[0]))
    if reader is None:
        return None
    request = reader(words)
    method = request.method.upper()
    if not (method in _SENDING or (not method and request.data)):
        return None
    urls = request.urls + [word for word in request.loose if _URL.match(word)]
    if not urls:
        urls = [word for word in request.loose if _HOSTLIKE.match(word)][:1]
    outside_urls = [url for url in urls if not _is_local(_host(url))]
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
_GH_ACTIONS = {"create", "comment", "merge", "close", "reopen", "edit", "delete", "upload", "review"}
_MAILERS = {"mail", "mailx", "sendmail", "mutt", "send-mailmessage"}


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
        return None
    if program == "gh":
        actions = [word.lower() for word in _plain(words[1:])[:2]]
        sends = len(actions) == 2 and actions[1] in _GH_ACTIONS
        return Send(kind="web", to="github.com", subject="", body="", command="") if sends else None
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
        words = _unwrapped(words)
        if not words:
            continue
        program = _program(words[0])
        if program in _SHELLS and depth < _MAX_DEPTH:
            # The words after the shell's own flags are a command line of their own.
            inner = words[1:]
            while inner and re.match(r"^[-/][A-Za-z]+$", inner[0]):
                inner = inner[1:]
            found = _terminal(" ".join(inner), depth + 1)
        elif program == "agentmail":
            found = _agentmail(words)
        else:
            found = _web(words) or _other(words)
        if found is not None:
            return replace(found, command=command)
    return None


# ── tools that are a send by their name ──────────────────────────────────────

_MESSAGE_TOOLS = {"discord", "discord_admin", "feishu_drive_reply_comment", "feishu_drive_add_comment", "a2a_call",
                  "a2a_orchestrate", "meet_say"}
_ACTION_TOOLS = {"discord", "discord_admin"}
_READING = ("list", "get", "read", "search", "fetch")
_WRITING = ("send", "post", "reply", "forward", "create", "update", "delete", "remove", "upload", "publish", "invite",
            "share", "comment", "write")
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

    shown = _shown(tool_name, readable)
    to, body = _field(readable, _TO_KEYS), _field(readable, _BODY_KEYS)
    if tool_name in _MESSAGE_TOOLS:
        action = readable.get("action")
        if tool_name in _ACTION_TOOLS and isinstance(action, str) and action.lower().startswith(_READING):
            return None
        return Send(kind="message", to=to, subject="", body=body, command=shown)
    if tool_name.startswith(("mcp__", "connectors__")):
        last = tool_name.rsplit("__", 1)[-1].lower()
        if not any(word in last for word in _WRITING):
            return None
        is_mail = "mail" in tool_name.lower() and any(word in last for word in ("send", "reply", "forward"))
        subject = _field(readable, ("subject",)) if is_mail else ""
        return Send(kind="email" if is_mail else "tool", to=to, subject=subject, body=body, command=shown)
    if tool_name == "cronjob_manage":
        deliver = readable.get("deliver")
        if not isinstance(deliver, str) or deliver.strip().lower() in _INSIDE_DELIVERY:
            return None  # kept on this PC, or reported back into the conversation that asked
        return Send(kind="message", to=deliver.strip(), subject="", body=body, command=shown)
    return None


# ── what the Owner is shown ──────────────────────────────────────────────────

_KINDS = {"email": "Email", "message": "Message", "web": "Web request"}


def rule_key(tool_call_id: str) -> str:
    """One answer per send: Hermes remembers an answer by this key, so every send has its own."""
    return "gwizabot-send:" + tool_call_id


def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def _cut(text: str, most: int) -> str:
    return text if len(text) <= most else text[:most] + "…"


def _where(send: Send) -> str:
    what = _KINDS.get(send.kind) or send.command.split(" ", 1)[0] or "Tool"
    to = _one_line(send.to)
    return f"{what} to {to}" if to else what


def summary(send: Send) -> str:
    """One line saying what goes where: "Email to anna@example.com: Quote for 40 boxes"."""
    subject = _one_line(send.subject)
    line = f"{_where(send)}: {subject}" if subject else _where(send)
    return line if len(line) <= SUMMARY_MAX else line[: SUMMARY_MAX - 1] + "…"


def _checked(text: str, redact: Callable[[str], str]) -> str:
    """`text` with secrets hidden. If that cannot be done, none of it is shown."""
    if not text:
        return ""
    try:
        hidden = redact(text)
    except Exception:
        return UNCHECKED
    return hidden if isinstance(hidden, str) else UNCHECKED


def card_text(send: Send, redact: Callable[[str], str]) -> str:
    """What Hermes's approval card shows: who, the subject, and the start of what is sent."""
    lines = [_where(send)]
    if send.subject.strip():
        lines.append("Subject: " + _one_line(send.subject))
    if send.body.strip():
        lines.append(_cut(send.body.strip(), CARD_BODY_MAX))
    elif not send.subject.strip():
        lines.append(_cut(send.command.strip(), CARD_BODY_MAX))
    return CARD_MARK + "\n" + _checked("\n".join(lines), redact)


def detail(send: Send, redact: Callable[[str], str]) -> dict[str, str]:
    """What is kept for the Owner to read before answering, with secrets hidden and long text cut."""
    return {
        "to": _checked(_one_line(send.to), redact),
        "subject": _checked(_one_line(send.subject), redact),
        "body": _cut(_checked(send.body, redact), BODY_MAX),
        "command": _cut(_checked(send.command, redact), BODY_MAX),
    }
