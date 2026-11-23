"""Memory in use, and the report to copy when something breaks (stage 7, phase 5).

This module owns both rules. The screens show what it answers; they never word a field of the
report or choose a log line.

Memory in use. Read with the engine's process library (psutil), for this user's processes only:
  - the engine: the add-on's own process and its children;
  - an Agent's program: a process whose command line is the engine's (`hermes`, `hermes_cli.main`,
    `tui_gateway`, matched by whole token, never by a piece of a word) and that selects a hired
    Agent's profile with `-p` or `--profile`, with its children;
  - the app: the nearest process above the engine named in APP_NAMES, with its children that are
    neither of the above.
A command line is read only to match it; it is never kept or shown. No process's environment is
read. A figure that cannot be read is None, "not read", never a guess.

The report. Made on this computer from named fields only: versions, memory, settings that are not
secret. Every value is checked against a narrow form first (`_plain`), and one it cannot read is
written "not read". Agents are numbered in it, not named. It holds no words of a conversation, no
Memory, no file, and it is never uploaded: the Owner copies it.

Log lines join it only on the Owner's press (`with_logs=True`): the last LOG_LINES lines of the data
folder's `logs/errors.log`, after
  1. the engine's own removal of keys, called with `force=True` so that the engine's switch
     (`security.redact_secrets`) cannot turn it off. That removal keeps a key's first and last
     characters, so a line it changed is not joined as it left it: the whole word it changed, in
     the line as it was, is written REMOVED (`_marked`); a change that cannot be placed exactly
     leaves the line out. Then
  2. the key check (`secretscan.check_text`): a line it finds anything in is left out, and so is a
     line longer than MOST_LINE_CHARS; a finding it cannot place on a line, a removal that cannot
     run, or anything still found once those lines are out leaves out every line.
What was left out is said in SENTENCES, in plain words; a left-out line is never shown in part.
The screen shows the Owner the whole text before he copies it.

Written debt: no Vault match yet (stage 5's interface joins here as `vault_match`); a process whose
parent's id was taken again by another program may be counted with the wrong one (the figures are
shown, nothing is decided on them); an Agent's program of another install on this computer, of the
same user and the same Agent's id, would be counted as this one's.
"""

from __future__ import annotations

import os
import platform
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from . import attach, secretscan

APP_NAMES = frozenset({"joyfillia", "electron"})
"""The app's own program, by its file name without `.exe`: packaged, and run from source."""
LOG_FILE = Path("logs") / "errors.log"
"""The engine's log of warnings and errors: the fewest words of a conversation of its logs."""
LOG_LINES = 200
MOST_LOG_BYTES = 1024 * 1024
"""At most this much is read from the end of the log."""
MOST_LINE_CHARS = 2000
"""A longer line is left out whole, never cut: a cut could leave half a key that no check knows."""

SENTENCES = {
    "no-log": "There is no log yet.",
    "unreadable": "The log could not be read, so no lines were added.",
    "not-cleaned": "Keys could not be removed from the log lines, so none were added.",
    "not-checked": "The log lines could not be fully checked for keys, so none were added.",
    "too-long": "Longer than Joyfillia checks.",
    "not-placed": "Keys were removed from it in a way Joyfillia could not place exactly.",
    "unsafe": "The report could not be made safely. Nothing was added to it.",
}
"""Why log lines were left out. Shown to the Owner as they are."""

REMOVED = "[a key was removed]"
"""Written in place of what the engine's removal changed, with none of the key's characters."""
_NOT_IN_A_WORD = frozenset(" \t\"'`,;()[]{}<>")

_ENGINE_NAMES = frozenset({"hermes", "hermes-agent", "hermes-acp"})
_EXTENSIONS = (".exe", ".cmd")
_PLAIN = re.compile(r"[A-Za-z0-9 ._+\-()/]{1,64}")
_READ = object()


@dataclass(frozen=True)
class Proc:
    """One process as this module needs it. `rss` is None when it could not be read."""

    pid: int
    ppid: int
    name: str
    argv: tuple[str, ...]
    rss: int | None


@dataclass(frozen=True)
class AgentMemory:
    id: str
    """The Agent's id (its profile). The screen shows the name; the report shows neither."""
    bytes: int | None


@dataclass(frozen=True)
class Memory:
    app: int | None
    engine: int | None
    agents: tuple[AgentMemory, ...]
    """Only the Agents whose program is running: those at work."""
    total: int | None
    """The computer's memory."""

    @property
    def in_use(self) -> int | None:
        """All of it added up, or None when any part was not read."""
        parts = [self.app, self.engine, *(agent.bytes for agent in self.agents)]
        return None if any(part is None for part in parts) else sum(parts)

    def as_dict(self) -> dict:
        return {
            "app": self.app,
            "engine": self.engine,
            "agents": [{"id": agent.id, "bytes": agent.bytes} for agent in self.agents],
            "in_use": self.in_use,
            "total": self.total,
        }


@dataclass(frozen=True)
class Report:
    text: str
    """The whole report, exactly what is shown and copied."""
    log_lines: int
    """How many log lines are in it."""
    left_out: tuple[str, ...]
    """Why log lines were left out, one sentence each. Empty when none were, or none were asked for."""

    def as_dict(self) -> dict:
        return {"text": self.text, "log_lines": self.log_lines, "left_out": list(self.left_out)}


# ── memory in use ────────────────────────────────────────────────────────────


def _stem(token: str) -> str:
    name = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
    for extension in _EXTENSIONS:
        if name.endswith(extension):
            return name[: -len(extension)]
    return name


def _is_engine(argv: tuple[str, ...]) -> bool:
    for token in argv:
        lower = token.replace("\\", "/").lower()
        if _stem(token) in _ENGINE_NAMES or lower in ("hermes_cli.main", "tui_gateway"):
            return True
        if lower.startswith("tui_gateway.") or lower == "hermes_cli/main.py" or lower.endswith("/hermes_cli/main.py"):
            return True
    return False


def _profile(argv: tuple[str, ...]) -> str | None:
    """The one profile a command line selects, or None for none or more than one."""
    chosen = set()
    for i, token in enumerate(argv):
        if token in ("-p", "--profile") and i + 1 < len(argv):
            chosen.add(argv[i + 1].strip().lower())
        elif token.startswith("--profile="):
            chosen.add(token.split("=", 1)[1].strip().lower())
    return chosen.pop() if len(chosen) == 1 else None


def _processes() -> list[Proc]:
    """This user's processes, through psutil. Empty when it cannot be used."""
    try:
        import psutil

        me = psutil.Process().username()
    except Exception:
        return []
    found = []
    for process in psutil.process_iter(["pid", "ppid", "name", "username"]):
        try:
            info = process.info
            if info.get("username") != me:
                continue
            try:
                argv = tuple(str(token) for token in process.cmdline())
            except Exception:
                argv = ()
            try:
                rss = int(process.memory_info().rss)
            except Exception:
                rss = None
            found.append(Proc(int(info["pid"]), int(info.get("ppid") or 0), str(info.get("name") or ""), argv, rss))
        except Exception:
            continue  # gone, or not ours to read
    return found


def _total() -> int | None:
    try:
        import psutil

        return int(psutil.virtual_memory().total)
    except Exception:
        return None


def _sum(processes: Iterable[Proc]) -> int | None:
    figures = [process.rss for process in processes]
    if not figures or any(figure is None or figure < 0 for figure in figures):
        return None
    return sum(figures)


def memory_in_use(root: Path, *, processes: Iterable[Proc] | None = None, me: int | None = None, total=_READ) -> Memory:
    """The memory of the app, the engine and each Agent at work. `processes`, `me` and `total` are
    for tests; by default they are read from this computer."""
    found = {process.pid: process for process in (_processes() if processes is None else processes)}
    me = os.getpid() if me is None else me
    hired = {agent_id.lower(): agent_id for agent_id in attach.agent_homes(root)}

    above_me: list[int] = []
    seen = {me}
    at = found[me].ppid if me in found else None
    while at in found and at not in seen:
        seen.add(at)
        above_me.append(at)
        at = found[at].ppid
    app_root = next((pid for pid in above_me if _stem(found[pid].name) in APP_NAMES), None)

    def mark(pid: int) -> str | None:
        """Whose a process is: 'engine', 'app', an Agent's id, or None."""
        seen: set[int] = set()
        while pid in found and pid not in seen:
            seen.add(pid)
            if pid == me:
                return "engine"
            if pid == app_root:
                return "app"
            process = found[pid]
            if pid not in above_me and _is_engine(process.argv):
                agent = hired.get(_profile(process.argv) or "")
                if agent is not None:
                    return "agent:" + agent
            pid = process.ppid
        return None

    groups: dict[str, list[Proc]] = {}
    for pid, process in found.items():
        owner = mark(pid)
        if owner is not None:
            groups.setdefault(owner, []).append(process)

    agents = tuple(
        AgentMemory(owner.split(":", 1)[1], _sum(group))
        for owner, group in sorted(groups.items(), key=lambda item: -(_sum(item[1]) or 0))
        if owner.startswith("agent:")
    )
    return Memory(
        app=_sum(groups.get("app", [])) if app_root is not None else None,
        engine=_sum(groups.get("engine", [])),
        agents=agents,
        total=_total() if total is _READ else total,
    )


# ── the report ───────────────────────────────────────────────────────────────


def _plain(value: object) -> str:
    """The value when it is a short plain word or number, else "not read"."""
    text = str(value).strip() if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
    return text if _PLAIN.fullmatch(text) else "not read"


def _addon_version() -> object:
    return (Path(__file__).resolve().parent / "VERSION").read_text(encoding="utf-8").strip()


def _engine_version() -> object:
    """The engine's version from its install stamp; never asked of git or the network."""
    import hermes_cli

    return hermes_cli.__version__


def _read(field) -> str:
    try:
        return _plain(field())
    except Exception:
        return "not read"


def _size(figure: int | None) -> str:
    if figure is None:
        return "not read"
    if figure >= 1024**3:
        return f"{figure / 1024**3:.1f}".removesuffix(".0") + " GB"
    return f"{round(figure / 1024**2)} MB"


def _fields(root: Path, memory: Memory) -> list[str]:
    system = " ".join(_read(part) for part in (platform.system, platform.release)) + f" ({_read(platform.machine)})"
    try:
        light = attach.read_light_mode(root)
        light_line = (f"on, {_plain(light['tasks_at_once'])} Tasks at once" if light["on"] is True
                      else f"off, {_plain(light['tasks_at_once'])} Tasks at once" if light["on"] is False else "not read")
    except Exception:
        light_line = "not read"
    try:
        hired = str(len(attach.agent_homes(root)))
    except Exception:
        hired = "not read"
    of_all = f" of {_size(memory.total)}" if memory.total is not None else ""
    lines = [
        "Joyfillia report",
        f"Joyfillia add-on: {_read(_addon_version)}",
        f"Engine: {_read(_engine_version)}",
        f"Python: {_read(platform.python_version)}",
        f"System: {system}",
        f"Memory in use: {_size(memory.in_use)}{of_all}",
        f"  Joyfillia: {_size(memory.app)}",
        f"  The engine: {_size(memory.engine)}",
        *(f"  Agent {number}: {_size(agent.bytes)}" for number, agent in enumerate(memory.agents, 1)),
        f"Agents at work: {len(memory.agents)}",
        f"Agents hired: {hired}",
        f"Light mode: {light_line}",
    ]
    return lines


def _engine_removal(text: str) -> str:
    """The engine's own removal of keys, forced on whatever its settings say."""
    from agent.redact import redact_sensitive_text

    cleaned = redact_sensitive_text(text, force=True)
    if not isinstance(cleaned, str):
        raise TypeError("the engine's removal did not answer with text")
    return cleaned


def _last_lines(root: Path) -> tuple[list[str] | None, str | None]:
    """The log's last lines, or None and the sentence why not."""
    path = root / LOG_FILE
    try:
        if not path.is_file() or path.is_symlink():
            return None, "no-log" if not path.exists() else "unreadable"
        with path.open("rb") as log:
            log.seek(0, os.SEEK_END)
            size = log.tell()
            log.seek(max(0, size - MOST_LOG_BYTES))
            data = log.read(MOST_LOG_BYTES)
    except OSError:
        return None, "unreadable"
    lines = data.decode("utf-8", "replace").splitlines()
    if size > MOST_LOG_BYTES and lines:
        lines = lines[1:]  # the first may be cut
    return lines[-LOG_LINES:], None


def _marked(before: str, after: str) -> str | None:
    """`before` with the part the engine's removal changed written as REMOVED, or None when that part
    cannot be placed exactly. The part runs from the first character that differs to the last, and
    out to the ends of the words it touches: the removal keeps a key's first and last characters,
    and those are the key's too."""
    most = min(len(before), len(after))
    start = 0
    while start < most and before[start] == after[start]:
        start += 1
    same_end = 0
    while same_end < most - start and before[-1 - same_end] == after[-1 - same_end]:
        same_end += 1
    end = len(before) - same_end
    if end <= start:
        return None  # nothing of the line was taken away, only added to: there is no part to place
    while start > 0 and before[start - 1] not in _NOT_IN_A_WORD:
        start -= 1
    while end < len(before) and before[end] not in _NOT_IN_A_WORD:
        end += 1
    return before[:start] + REMOVED + before[end:]


def _plural(count: int) -> str:
    return f"{count} line{'' if count == 1 else 's'} left out"


def _clean_lines(root: Path) -> tuple[list[str], list[str]]:
    """The log lines that may join the report, and the sentences for what was left out."""
    lines, why = _last_lines(root)
    if lines is None:
        return [], [SENTENCES[why]]
    left_out: dict[str, int] = {}
    short = [line for line in lines if len(line) <= MOST_LINE_CHARS]
    if len(short) < len(lines):
        left_out[SENTENCES["too-long"]] = len(lines) - len(short)
    if not short:
        return [], [f"{_plural(count)}: {sentence}" for sentence, count in left_out.items()]
    try:
        removed = _engine_removal("\n".join(short)).split("\n")
    except Exception:
        return [], [SENTENCES["not-cleaned"]]
    if len(removed) != len(short):
        return [], [SENTENCES["not-checked"]]  # lines no longer match lines: none can be placed
    cleaned = []
    for before, after in zip(short, removed, strict=True):
        line = before if before == after else _marked(before, after)
        if line is None:
            left_out[SENTENCES["not-placed"]] = left_out.get(SENTENCES["not-placed"], 0) + 1
        else:
            cleaned.append(line)
    if not cleaned:
        return [], [f"{_plural(count)}: {sentence}" for sentence, count in left_out.items()]
    try:
        findings = secretscan.check_text("errors.log", "\n".join(cleaned))
    except Exception:
        return [], [SENTENCES["not-checked"]]
    if any(not 1 <= finding.line <= len(cleaned) for finding in findings):
        return [], [SENTENCES["not-checked"]]
    found_on: dict[int, str] = {}
    for finding in findings:
        found_on.setdefault(finding.line, secretscan.SENTENCES.get(finding.kind, SENTENCES["not-checked"]))
    for sentence in found_on.values():
        left_out[sentence] = left_out.get(sentence, 0) + 1
    kept = [line for number, line in enumerate(cleaned, 1) if number not in found_on]
    try:
        again = secretscan.check_text("errors.log", "\n".join(kept)) if kept else ()
    except Exception:
        again = (None,)
    if again:
        return [], [SENTENCES["not-checked"]]
    return kept, [f"{_plural(count)}: {sentence}" for sentence, count in left_out.items()]


def make_report(root: Path, *, with_logs: bool = False, memory: Memory | None = None) -> Report:
    """The report to copy. Log lines only when the Owner pressed for them (`with_logs`)."""
    memory = memory_in_use(root) if memory is None else memory
    fields = _fields(root, memory)
    if with_logs:
        kept, left_out = _clean_lines(root)
        logs = [f"Log lines (the last {LOG_LINES} of {LOG_FILE.as_posix()}, keys removed): {len(kept)}", *kept]
        report = _checked(fields + logs + [f"({sentence})" for sentence in left_out], len(kept), tuple(left_out))
        if report is not None:
            return report
        fields = fields + ["Log lines: not added.", f"({SENTENCES['not-checked']})"]
        left = (SENTENCES["not-checked"],)
    else:
        fields = fields + ["Log lines: not added."]
        left = ()
    # The key check read the whole report and found something: the log lines went. If it still finds
    # anything in the named fields, nothing is given but the sentence why.
    return _checked(fields, 0, left) or Report(SENTENCES["unsafe"] + "\n", 0, (SENTENCES["unsafe"],))


def _checked(lines: list[str], log_lines: int, left_out: tuple[str, ...]) -> Report | None:
    """The report, once the key check has read all of it and found nothing; else None."""
    text = "\n".join(lines) + "\n"
    try:
        clean = not secretscan.check_text("report", text)
    except Exception:
        clean = False
    return Report(text, log_lines, left_out) if clean else None
