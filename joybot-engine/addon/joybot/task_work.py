"""What a Task did: the commands its Agent ran, and what each printed (brief 363).

The one rule owned here: which part of a Task's own conversation may leave the engine's store, and how. Hermes keeps
each try at a Task as a conversation in the store of the Agent that worked on it. `calls` reads the tries the board
names (`board.conversations`) and hands on the calls that ran a command, each with its result, and nothing else: no
message, no instruction, no thought, no other tool's call. The team's door (`dashboard/plugin_api.py`) calls it for a
worker's pane; it knows nothing of teams, so a Mission's page can call it for any Task.

- **Whose conversation.** The board can be written by an Agent at work, so what it names is checked: the conversation
  must be in this Agent's own store, be a board Task's (never a chat with the Owner), and have worked in this Task's
  own folder. One that fails is read past.
- **Read only.** The engine's own reader is used, opened read only. A store no program has open is read without the
  files SQLite would otherwise make beside it, and a store that is locked is waited for `WAIT_S` at most.
- **What it says.** Each text has its secrets hidden by the engine's redactor again (what an Agent on the plan ran is
  stored as it was printed), is cut, and has every sign that does not show written by its code (`shown.visible`).
- **Not a command.** What a person reads as a command is worked out by the window (`work.ts`), the one place for it.

`hermes_state.SessionDB` is not published for add-ons (docs/engineering/foundations.md): without it, or with a store
that cannot be read, the answer is None, and the screen says so. Nothing here raises, writes or logs.
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from . import paths, shown
from .board import Conversation
from .outside import UNCHECKED

COMMAND_TOOLS = frozenset({"terminal", "exec_command"})
"""The tools that run a command: the engine's own, and the plan's program's. `work.ts` (`runsCommand`) draws the same
two; `worker-calls.cases.json` holds both sides to it."""
MOST_CALLS = 40
MOST_TRIES = 3
MOST_MESSAGES = 400
"""How far back one try is read, in messages of any kind."""
COMMAND_MAX = 1_000
OUTPUT_MAX = 1_500
ALL_OUTPUT_MAX = 20_000
"""The most of one Task's output handed on, the newest first; an older one past it is `CUT` alone."""
CUT = "…"
WAIT_S = 0.25
"""How long a store that is locked is waited for: the panes ask every few seconds, and keep what they last showed."""
_LOOKED_AT = 16_000
"""How much of one text is searched for secrets. Far more than is shown of it, so a key cut in two at the far end of
the search is never in what is shown."""


def calls(tries: Sequence[Conversation], *, home: Path, place: str) -> list[dict] | None:
    """The last commands run in those tries, oldest first, or None when the store cannot be read. `home` is the
    Agent's own folder, `place` the folder the Task worked in. Each is `{id, tool, command, result}`; `result` is
    None while the command runs, else what the engine kept of `output`, `error`, `exit_code` and `status`."""
    if not tries:
        return []
    store = Path(home) / "state.db"
    try:
        before = _beside(store)
        found: list[dict] = []
        db = _reader(before)(db_path=store, read_only=True)
        try:
            for one in reversed(tries[-MOST_TRIES:]):
                if len(found) < MOST_CALLS and _is_store(one.store, store):
                    found = _calls_of(db, one, place) + found
        finally:
            db.close()
        if not before.whole and _beside(store) != before:
            return None  # a program began to write while it was read as a file nobody writes: read again next time
        return _told(found[-MOST_CALLS:])
    except Exception:
        return None


def _is_store(named: str, store: Path) -> bool:
    """Whether the board names this store. The same words are the same store, before `paths` is asked: it answers for
    no path with a device's name in it, and an Agent may be called Con."""
    same = os.path.normcase(os.path.normpath(named)) == os.path.normcase(os.path.normpath(store))
    return same or paths.where(named, str(store)).allows()


# ── reading the engine's store ───────────────────────────────────────────────


class _Beside:
    """A store's file as it is now, and SQLite's working files beside it."""

    def __init__(self, store: Path) -> None:
        self.names = frozenset(end for end in ("-wal", "-shm", "-journal") if Path(f"{store}{end}").exists())
        entry = store.stat()
        self.file = (entry.st_ino, entry.st_size, entry.st_mtime_ns)

    @property
    def whole(self) -> bool:
        """Whether a program has the store open: every working file it needs is there, so reading makes none."""
        return "-journal" in self.names or {"-wal", "-shm"} <= self.names

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Beside) and (self.names, self.file) == (other.names, other.file)

    __hash__ = None


def _beside(store: Path) -> _Beside:
    return _Beside(store)


def _reader(beside: _Beside) -> Any:
    """The engine's reader of a store, opened so that it makes no file beside it and does not wait long.

    Opening read only is not enough: SQLite makes `-wal` and `-shm` beside a store that has none, even then. A store
    with none is one nobody has open, and is read as a file that does not change (`immutable`), which makes nothing."""
    from hermes_state import SessionDB

    if not callable(getattr(SessionDB, "_connect_read_only", None)):
        raise AttributeError("the engine opens its store another way now")
    if not beside.whole and beside.names:
        raise FileNotFoundError("a working file is missing: reading would make it")

    class Reader(SessionDB):
        def _connect_read_only(self, timeout: float) -> sqlite3.Connection:
            if beside.whole:
                return super()._connect_read_only(timeout=min(timeout, WAIT_S))
            still = sqlite3.connect(
                Path(self.db_path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True, check_same_thread=False,
                timeout=WAIT_S, isolation_level=None,
            )
            still.row_factory = sqlite3.Row
            return still

    return Reader


def _calls_of(db: Any, one: Conversation, place: str) -> list[dict]:
    """The commands of one try, oldest first, as the engine stored them. [] for a conversation that is not this
    Task's own."""
    session = db.get_session(one.session_id)
    if not session or "kanban" not in (session.get("source"), session.get("created_source")):
        return []
    if not paths.where(session.get("cwd"), place).allows():
        return []
    # A long conversation goes on in a new one, and what it put away is still what the Task did.
    last = db.get_compression_tip(one.session_id) or one.session_id
    messages = db.get_messages(last, latest=True, limit=MOST_MESSAGES, include_compacted=True, include_ancestors=True)
    found: list[dict] = []
    waiting: dict[str, dict] = {}
    for message in messages:
        if message.get("role") == "tool":
            call = waiting.pop(str(message.get("tool_call_id") or ""), None)
            if call is not None:
                call["result"] = _result(message.get("content"))
            continue
        asked = message.get("tool_calls") if message.get("role") == "assistant" else None
        for number, call in enumerate(asked if isinstance(asked, list) else []):
            tool, command = _command(call)
            if command:
                # Named by where it stands: a tool's own id may come back in a later turn.
                found.append({"id": f"{message.get('id')}-{number}", "tool": tool, "command": command, "result": None})
                waiting[str(call.get("id") or "")] = found[-1]
    if one.ended:
        for call in waiting.values():
            call["result"] = {}  # its try is over: it runs no more, and what it printed was never written down
    return found


def _command(call: Any) -> tuple[str, str]:
    """The tool and the command of a stored call; no command for any other tool's."""
    asked = call.get("function") if isinstance(call, dict) else None
    tool = asked.get("name") if isinstance(asked, dict) else None
    if tool not in COMMAND_TOOLS:
        return "", ""
    given = asked.get("arguments")
    if isinstance(given, str):
        try:
            given = json.loads(given)
        except ValueError:
            return "", ""
    command = given.get("command") if isinstance(given, dict) else None
    return (tool, command) if isinstance(command, str) and command.strip() else ("", "")


def _result(content: Any) -> dict:
    """What a command gave, from the engine's words for it: its own fields, or the text as it is. The engine may add a
    line of its own after them, which is not the command's."""
    text = content if isinstance(content, str) else ""
    try:
        said, _ = json.JSONDecoder().raw_decode(text.lstrip())
    except ValueError:
        said = None
    if not isinstance(said, dict):
        return {"output": text}
    result = {key: said[key] for key in ("output", "error") if isinstance(said.get(key), str)}
    if isinstance(said.get("exit_code"), int) and not isinstance(said["exit_code"], bool):
        result["exit_code"] = said["exit_code"]
    if said.get("status") == "blocked":
        result["status"] = "blocked"
    return result


# ── what is handed on ────────────────────────────────────────────────────────


def _told(found: list[dict]) -> list[dict]:
    """Those calls as the window may have them: secrets hidden, cut, every sign shown, the newest outputs first."""
    hide = _hider()
    left = ALL_OUTPUT_MAX
    for call in reversed(found):
        call["command"] = _start(call["command"], COMMAND_MAX, hide)
        result = call["result"] or {}
        for key, cut in (("error", _start), ("output", _end)):
            if result.get(key):
                result[key] = cut(result[key], OUTPUT_MAX, hide) if left > 0 else CUT
                left -= len(result[key])
    return found


def _hider() -> Callable[[str], str]:
    """Hides the secrets in a text. When that cannot be done, nothing of the text is shown."""
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        return lambda text: UNCHECKED
    return lambda text: redact_sensitive_text(text, force=True, redact_url_credentials=True)


def _start(text: str, most: int, hide: Callable[[str], str]) -> str:
    """The start of a text. A long one keeps its last sign too: the quote that closes the shell the plan's program
    wraps around a command, which the window takes off (`work.ts`, `plainCommand`)."""
    safe = hide(text[:_LOOKED_AT])
    seen = _seen(safe[:most])
    if max(len(seen), len(safe)) <= most and len(text) <= _LOOKED_AT:
        return seen
    return seen[: most - 2] + CUT + (text[-1] if text[-1] in "'\"" else "")


def _end(text: str, most: int, hide: Callable[[str], str]) -> str:
    """The end of a text: what a command printed last says how it went."""
    safe = hide(text[-_LOOKED_AT:])
    seen = _seen(safe[-most:])
    return seen if max(len(seen), len(safe)) <= most and len(text) <= _LOOKED_AT else CUT + seen[1 - most:]


def _seen(text: str) -> str:
    """`text` with every sign that does not show written by its code; its line ends and tabs stay."""
    return "\n".join(
        "\t".join(_drawn(part) for part in line.split("\t")) for line in text.replace("\r\n", "\n").split("\n")
    )


def _drawn(part: str) -> str:
    # Plain letters all show: most output is only that, and is not looked at sign by sign.
    return part if part.isascii() and part.isprintable() else shown.visible(part, lines=True)
