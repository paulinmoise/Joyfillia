"""A file named in an Agent's answer, or in a tool's text the engine turns into attachments, sent to a chat (brief 212).

The engine sends a local file with no tool call when the final answer names it: a `MEDIA:<path>` line (with a known
ending, or with none: `brain.db` goes that way) and, when the answer is not streamed, a bare path to a file that is
there (`gateway.platforms.base`: `extract_media`, `extract_local_files`). It reads the final answer after the hook
`transform_llm_output`, on every road: a channel's chat streamed or not, `/background`, a Loop's run delivered to a chat
and the app's server. Its own list of what may not go misses Joyfillia's files. The same text in `send_message`'s
`message` and in `kanban_complete`'s `summary` and `result` is sent too, and `kanban_complete`'s `artifacts` by name.

The paths are found by the engine's own readers, so what is judged is what the engine would send; each is judged by
`own_places.sent_kind`. A refused one is cut from the text with its `MEDIA:` mark, and one sentence says so, with the
file's name and never its path. The text is then read again: if the engine would still send a refused file, nothing
local is left in it (`none_sent`). Anything that fails ends in `none_sent` too.

What it is not: the picture of a `![...](https://...)` mark is fetched from the web, not from this computer, and is
the outside rule's; the files `text_to_speech` and `image_generate` add to an answer are their tools', judged before
they run. The app's chat reads a `MEDIA:` line itself while it is streamed, on the Owner's own screen (known issues).
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from . import own_places as own_rules

REFUSED = (
    "JoyBot did not send the file {name}: it is {what}, and no Agent sends it to a chat. The rest of this answer was "
    "sent."
)
NOT_CHECKED = (
    "JoyBot could not check the files named in this answer, so none of them was sent. The rest of this answer was "
    "sent."
)
TOOL_REFUSED = (
    "JoyBot: the file {name} is {what}, and no Agent sends it to a chat, so this did not run. Nothing was sent. Send "
    "it again without that file."
)
SENDING_FIELDS = {"send_message": ("message",), "kanban_complete": ("summary", "result")}
"""A tool's text the engine reads for files to send (`tools/send_message_tool.py`, `gateway/kanban_watchers.py`)."""
NAMED_FILES = {"kanban_complete": ("artifacts",)}
"""A tool's list of files the engine sends by name."""
_NAME_MOST = 80
_UNSAFE = re.compile(r"[\x00-\x1f\x7f\x85  ]")
_BARE_MARK = re.compile(r"(?<![\w/:.\\])(?:~/|/|[A-Za-z]:[/\\])\S+")
"""Without the engine's readers: anything that looks like a whole path is taken out."""


@dataclass(frozen=True)
class Refused:
    name: str
    kind: str


Judge = Callable[[str], "str | None"]
"""The kind that keeps a whole path from being sent, or None (`own_places.sent_kind` for the calling Agent)."""


def _engine() -> Any:
    from gateway.platforms import base

    return base


def name_of(path: str) -> str:
    """The file's name alone, safe to put on one line: never the folders it is in."""
    name = re.split(r"[\\/]+", path.rstrip("\\/"))[-1] if path else ""
    name = _UNSAFE.sub("?", name).strip() or "?"
    return name if len(name) <= _NAME_MOST else name[:_NAME_MOST - 1] + "…"


def _whole(path: str) -> str:
    """Where `path` leads: how two spellings of one file are told to be the same."""
    return os.path.realpath(os.path.expanduser(path))


def _judged(judge: Judge, path: str) -> str | None:
    """`judge` on the path as the engine would open it, and on where it leads."""
    return judge(os.path.expanduser(path)) or judge(_whole(path))


def found(text: str) -> list[str]:
    """Every local path the engine would send from `text`, as it would find it."""
    adapter = _engine().BasePlatformAdapter
    media, rest = adapter.extract_media(text)
    paths = [path for path, _voice in media]
    for scanned in (text, rest):
        paths += adapter.extract_local_files(scanned)[0]
    return list(dict.fromkeys(paths))


def names_files(text: object) -> bool:
    """Whether `text` may name a local file at all: the cheap look before anything is opened."""
    return isinstance(text, str) and ("MEDIA:" in text or _BARE_MARK.search(text) is not None)


def _spans(text: str, refused: set[str], judge: Judge) -> Iterator[tuple[int, int, str, str]]:
    """(start, end, path, kind) of each mark in `text` that names a refused file, as the engine's readers match it."""
    base = _engine()
    for match in base.MEDIA_TAG_CLEANUP_RE.finditer(text):
        path = base._normalize_media_tag_path(match.group("path"))
        if path and _whole(path) in refused:
            yield match.start(), match.end(), path, _judged(judge, path)
    for match, safe, end in base._extensionless_media_matches(text):
        if _whole(safe) in refused:
            yield match.start(), end, safe, _judged(judge, safe)
    endings = "|".join(ending.lstrip(".") for ending in base.MEDIA_DELIVERY_EXTS)
    bare = re.compile(r"(?<![/:\w.])(?:~/|/|[A-Za-z]:[/\\])(?:[\w.\-]+[/\\])*[\w.\-]+\.(?:" + endings + r")\b",
                      re.IGNORECASE)
    for match in bare.finditer(text):
        if _whole(match.group(0)) in refused:
            yield match.start(), match.end(), match.group(0), _judged(judge, match.group(0))


def _cut(text: str, spans: list[tuple[int, int]]) -> str:
    kept, at = [], 0
    for start, end in sorted(spans):
        if start >= at:
            kept.append(text[at:start])
        at = max(at, end)
    kept.append(text[at:])
    return re.sub(r"\n{3,}", "\n\n", "".join(kept)).strip()


def _refused_of(text: str, judge: Judge) -> set[str]:
    return {_whole(path) for path in found(text) if _judged(judge, path)}


def rewrite(text: str, judge: Judge) -> tuple[str, list[Refused]] | None:
    """`text` with every refused file taken out and a sentence for each, and what was refused; None when nothing it
    names is refused. Raises when a path cannot be judged: the caller answers `none_sent`."""
    refused = _refused_of(text, judge)
    if not refused:
        return None
    marks = list(_spans(text, refused, judge))
    said: dict[str, Refused] = {}
    for _start, _end, path, kind in marks:
        said.setdefault(_whole(path), Refused(name_of(path), kind or own_rules.SECRET))
    for path in refused - set(said):  # found by the engine, not matched here: named all the same
        said[path] = Refused(name_of(path), _judged(judge, path) or own_rules.SECRET)
    cut = _cut(text, [(start, end) for start, end, _path, _kind in marks])
    if _refused_of(cut, judge):
        return none_sent(text), list(said.values())
    lines = [REFUSED.format(name=one.name, what=own_rules.sent_what(one.kind)) for one in said.values()]
    return "\n\n".join(part for part in (cut, *lines) if part), list(said.values())


def none_sent(text: str) -> str:
    """`text` with no local file left in it for the engine to send, and the sentence that says so. Used when the files
    could not be judged: nothing local goes."""
    try:
        base = _engine()
        cleaned = base.MEDIA_TAG_CLEANUP_RE.sub("", text)
        cleaned = base.MEDIA_EXTENSIONLESS_TAG_RE.sub("", cleaned)
    except Exception:
        cleaned = text
    cleaned = re.sub(r"MEDIA:\s*\S*", "", cleaned)
    cleaned = _BARE_MARK.sub("", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return "\n\n".join(part for part in (cleaned, NOT_CHECKED) if part)


def tool_names_files(tool_name: object, args: object) -> bool:
    """Whether a tool's call names any file the engine would send from it: the look before the store is opened, so a
    Task finishes with the store locked when it sends nothing (brief 183)."""
    if not isinstance(args, dict):
        return False
    texts = [args.get(field) for field in SENDING_FIELDS.get(str(tool_name), ())]
    if any(names_files(text) and found(text) for text in texts):
        return True
    for field in NAMED_FILES.get(str(tool_name), ()):
        named = args.get(field)
        listed = named if isinstance(named, (list, tuple)) else [named]
        if any(isinstance(path, str) and path.strip() for path in listed):
            return True
    return False


def tool_refusal(tool_name: object, args: object, judge: Judge,
                 resolve: Callable[[str], str] | None = None) -> tuple[str, Refused] | None:
    """The words that refuse a tool call whose text or list of files the engine would send a refused file from, and
    what was refused; None for any other call. Raises when a path cannot be judged."""
    if not isinstance(args, dict):
        return None
    for field in SENDING_FIELDS.get(str(tool_name), ()):
        text = args.get(field)
        if names_files(text):
            for path in found(text):
                kind = _judged(judge, path)
                if kind:
                    return _tool_words(path, kind)
    for field in NAMED_FILES.get(str(tool_name), ()):
        named = args.get(field)
        for path in named if isinstance(named, (list, tuple)) else [named] if isinstance(named, str) else []:
            if not isinstance(path, str) or not path.strip():
                continue
            written = os.path.expanduser(path.strip())
            kind = judge(resolve(written) if resolve else written) or judge(_whole(written))
            if kind:
                return _tool_words(path, kind)
    return None


def _tool_words(path: str, kind: str) -> tuple[str, Refused]:
    one = Refused(name_of(path), kind)
    return TOOL_REFUSED.format(name=one.name, what=own_rules.sent_what(kind)), one
