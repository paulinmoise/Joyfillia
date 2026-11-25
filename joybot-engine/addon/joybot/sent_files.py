"""A file named in an Agent's answer, or in a tool's text the engine turns into attachments, sent to a chat (brief 212).

The engine sends a local file with no tool call when the final answer names it. It reads the final answer after the
hook `transform_llm_output`, on every road, each with its own readers (`gateway.platforms.base`):

- a channel's chat not streamed: `extract_media`, then `extract_images`, then the `MEDIA:` marks stripped, then
  `extract_local_files` on what is left, in that order (`BasePlatformAdapter`, at the send);
- a channel's chat streamed, `/background`, a Loop's run delivered to a chat, `send_message`: `extract_media`;
- the app's server for a front end elsewhere: `MEDIA_TAG_CLEANUP_RE` on the text before a closing `<|eos|>`
  (`api_server._resolve_media_to_data_urls`);
- a Task's `summary` and `result` (`kanban_watchers._deliver_kanban_artifacts`): `extract_local_files`; its files by
  name (`artifacts`, `metadata.artifacts`).

This module has no pattern of its own (review 213): what the engine would send is found only by running those readers
in that order (`found`), each path is judged by `own_places.sent_kind`, and what is cut is cut where the same reader
found it: a `MEDIA:` mark by its span on the engine's masked copy and on the bare text, a bare path by the words the
engine matched (`extract_local_files` takes them out the same way). After every cut the whole text is read again,
until nothing refused is found or `ROUNDS` runs out; then nothing local is left (`none_sent`), and if even that cannot
be shown, only `HELD` is sent.

What it is not: the picture of a `![...](https://...)` mark is fetched from the web, and is the outside rule's; the
files `text_to_speech` and `image_generate` add to an answer are their tools', judged before they run. The app's chat
reads a `MEDIA:` line itself while it is streamed, on the Owner's own screen (known issues).
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import folder as folder_rules
from . import own_places as own_rules

REFUSED = (
    "JoyBot did not send the file {name}: it is {what}, and no Agent sends it to a chat. The rest of this answer was "
    "sent."
)
NOT_CHECKED = (
    "JoyBot could not check the files named in this answer, so none of them was sent. The rest of this answer was "
    "sent."
)
HELD = "JoyBot could not check the files named in this answer, so neither they nor the answer were sent."
"""The answer, whole, when nothing local could be shown to be left in it."""
TOOL_REFUSED = (
    "JoyBot: the file {name} is {what}, and no Agent sends it to a chat, so this did not run. Nothing was sent. Send "
    "it again without that file."
)
SENDING_FIELDS = {"send_message": ("message",), "kanban_complete": ("summary", "result"),
                  "kanban_request_review": ("summary",)}
"""A tool's text the engine reads for files to send (`tools/send_message_tool.py`, `gateway/kanban_watchers.py`)."""
NAMED_FILES = {"kanban_complete": ("artifacts", "metadata"), "kanban_request_review": ("artifacts", "metadata")}
"""A tool's files the engine sends by name: `artifacts`, and `metadata["artifacts"]`, which the engine joins to them
(`tools/kanban_tools._merge_artifacts`, `hermes_cli/kanban_db._cleaned_artifact_paths`)."""
COMMAND_FIELDS = {"complete": ("--result", "--summary"), "request-review": ("--summary",), "edit": ("--result",)}
"""The engine's own command line for the board (`hermes kanban …`, `hermes_cli/kanban_parser.py`), which an Agent may
run (`own_places.ENGINE_READS`): the same text and `--metadata`'s files."""
ROUNDS = 8
"""How many times a text is cut and read again before nothing local is left in it."""
_NAME_MOST = 80
_UNSAFE = re.compile("[\x00-\x1f\x7f\x85  ]")


@dataclass(frozen=True)
class Refused:
    name: str
    kind: str


Judge = Callable[[str], "str | None"]
"""The kind that keeps a whole path from being sent, or None (`own_places.sent_kind` for the calling Agent: where a
link leads is its rule, `own_places._forms`)."""


def _engine() -> Any:
    from gateway.platforms import base

    return base


def name_of(path: str) -> str:
    """The file's name alone, safe to put on one line: never the folders it is in."""
    name = re.split(r"[\\/]+", path.rstrip("\\/"))[-1] if path else ""
    name = _UNSAFE.sub("?", name).strip() or "?"
    return name if len(name) <= _NAME_MOST else name[:_NAME_MOST - 1] + "…"


def _expanded(path: str) -> str:
    return os.path.expanduser(path)


def _whole(path: str) -> str:
    """Where `path` leads: how two spellings of one file are told to be the same."""
    return os.path.realpath(_expanded(path))


def _api_paths(text: str) -> list[str]:
    """The app's server: every `MEDIA:` mark in the bare text before a closing `<|eos|>`."""
    base = _engine()
    start = base._terminal_sentinel_start(text)
    scan = text[:start] if start >= 0 else text
    return [base._normalize_media_tag_path(match.group("path")) for match in base.MEDIA_TAG_CLEANUP_RE.finditer(scan)]


def found(text: str) -> list[str]:
    """Every local path the engine would send from `text` on any road, read by its own readers in its own order."""
    base = _engine()
    adapter = base.BasePlatformAdapter
    media, rest = adapter.extract_media(text)
    paths = [path for path, _voice in media]
    rest = base._strip_media_directives(adapter.extract_images(rest)[1]).strip()
    paths += adapter.extract_local_files(rest)[0]
    paths += adapter.extract_local_files(text)[0]  # a Task's summary and result, read whole
    paths += _api_paths(text)
    return [_expanded(path) for path in dict.fromkeys(path for path in paths if path)]


def _cut(text: str, wanted: Callable[[str], bool]) -> str:
    """`text` less every mark of a path `wanted` takes, where the engine's readers found it."""
    base = _engine()
    spans = []
    for scan in (base._mask_media_scan_text(text), text):
        for match in base.MEDIA_TAG_CLEANUP_RE.finditer(scan):
            if wanted(base._normalize_media_tag_path(match.group("path"))):
                spans.append(match.span())
        for match, safe, end in base._extensionless_media_matches(scan):
            if wanted(safe) or wanted(base._normalize_media_tag_path(match.group("path"))):
                spans.append((match.start(), end))
    cut = base._delete_spans(text, spans)
    home = os.path.expanduser("~")
    for path in found(cut):
        if not wanted(path):
            continue
        written = [path, *(["~" + path[len(home):]] if home and path.startswith(home + os.sep) else [])]
        for words in written:  # as `extract_local_files` takes a bare path out: the words it matched
            cut = cut.replace(words, "")
    return cut


def _tidy(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _bad(judge: Judge, paths: list[str]) -> dict[str, tuple[str, str]]:
    """{where it leads: (as written, kind)} of each path `judge` refuses."""
    bad: dict[str, tuple[str, str]] = {}
    for path in paths:
        kind = judge(path)
        if kind:
            bad.setdefault(_whole(path), (path, kind))
    return bad


def rewrite(text: str, judge: Judge) -> tuple[str, list[Refused]] | None:
    """`text` with every refused file taken out and a sentence for each, and what was refused; None when nothing it
    names is refused. Raises when a path cannot be judged: the caller answers `none_sent`."""
    refused: dict[str, Refused] = {}
    current = text
    for _round in range(ROUNDS):
        bad = _bad(judge, found(current))
        if not bad:
            break
        for where, (path, kind) in bad.items():
            refused.setdefault(where, Refused(name_of(path), kind))
        current = _cut(current, lambda path: _whole(path) in bad)
    else:
        return _none_sent(current), list(refused.values())
    if not refused:
        return None
    lines = [REFUSED.format(name=one.name, what=own_rules.sent_what(one.kind)) for one in refused.values()]
    said = "\n\n".join(part for part in (_tidy(current), *lines) if part)
    if _bad(judge, found(said)):
        return HELD, list(refused.values())
    return said, list(refused.values())


def _none_sent(text: str) -> str:
    """`text` cut until the engine's readers find no local path in it at all, with `NOT_CHECKED`; `HELD` alone when
    that cannot be reached within `ROUNDS`."""
    current = text
    for _round in range(ROUNDS):
        if not found(current):
            said = "\n\n".join(part for part in (_tidy(current), NOT_CHECKED) if part)
            return said if not found(said) else HELD
        current = _cut(current, lambda path: True)
    return HELD


def none_sent(text: str) -> str:
    """What is sent of an answer whose files could not be judged: `text` unchanged when the engine would send no local
    file from it, else cut until it would send none (`NOT_CHECKED` said), else `HELD` alone. Never raises."""
    try:
        if not found(text):
            return text
        return _none_sent(text)
    except Exception:
        return HELD


# ── a tool's text, list of files, or the engine's command line for the board ─


def _field(args: dict, name: str) -> list[str]:
    """The files a tool names in `name`: a list, one path, or `metadata`'s `artifacts`."""
    value = args.get(name)
    if name in ("metadata", "--metadata"):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                return [value]
        value = value.get("artifacts") if isinstance(value, dict) else None
    listed = value if isinstance(value, (list, tuple)) else [value]
    return [one.strip() for one in listed if isinstance(one, str) and one.strip()]


def _board_commands(tool_name: object, args: object) -> list[dict]:
    """Each `hermes kanban complete|request-review|edit` in a command, as {field: value} the way a tool is called."""
    text = args.get("data") if tool_name == "process_manage" and isinstance(args, dict) else None
    if tool_name == "terminal" and isinstance(args, dict):
        text = folder_rules._command_text(args)
    if not isinstance(text, str) or "kanban" not in text.casefold():
        return []
    calls = []
    for command in folder_rules._commands(text):
        engine = own_rules._engine_args(command.words) if command.words else None
        if not engine or engine[0].casefold() != "kanban":
            continue
        verb = next((word for word in engine[1:] if word.casefold() in COMMAND_FIELDS), None)
        if verb is None:
            continue
        options = (*COMMAND_FIELDS[verb.casefold()], "--metadata")
        given: dict[str, str] = {}
        words = engine[1:]
        for index, word in enumerate(words):
            name, equals, value = word.partition("=")
            if name in options:
                given[name] = value if equals else (words[index + 1] if index + 1 < len(words) else "")
        calls.append(given)
    return calls


def _calls(tool_name: object, args: object) -> list[tuple[list[str], list[str]]]:
    """(texts, files) the engine would send from this call."""
    if not isinstance(args, dict):
        return []
    tool = str(tool_name)
    if tool in SENDING_FIELDS or tool in NAMED_FILES:
        texts = [args[name] for name in SENDING_FIELDS.get(tool, ()) if isinstance(args.get(name), str)]
        files = [path for name in NAMED_FILES.get(tool, ()) for path in _field(args, name)]
        return [(texts, files)]
    return [([value for name, value in given.items() if name != "--metadata"], _field(given, "--metadata"))
            for given in _board_commands(tool, args)]


def tool_names_files(tool_name: object, args: object) -> bool:
    """Whether a tool's call names any file the engine would send from it: the look before the store is opened, so a
    Task finishes with the store locked when it sends nothing (brief 183). Raises when the engine cannot be read."""
    return any(files or any(found(text) for text in texts) for texts, files in _calls(tool_name, args))


def tool_refusal(tool_name: object, args: object, judge: Judge,
                 resolve: Callable[[str], str] | None = None) -> tuple[str, Refused] | None:
    """The words that refuse a tool call whose text or files the engine would send a refused file from, and what was
    refused; None for any other call. Raises when a path cannot be judged."""
    for texts, files in _calls(tool_name, args):
        for text in texts:
            for path in found(text):
                kind = judge(path)
                if kind:
                    return _tool_words(path, kind)
        for path in files:
            written = _expanded(path)
            kind = judge(resolve(written) if resolve else written) or judge(written)
            if kind:
                return _tool_words(path, kind)
    return None


def _tool_words(path: str, kind: str) -> tuple[str, Refused]:
    one = Refused(name_of(path), kind)
    return TOOL_REFUSED.format(name=one.name, what=own_rules.sent_what(kind)), one
