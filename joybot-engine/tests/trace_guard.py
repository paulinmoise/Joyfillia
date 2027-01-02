"""The guard's trace: every call a test makes to the guard's hooks, what it answered and what it did (brief 249).

A pytest plugin, loaded only by name. From the repository's root, two runs and their comparison:

    set -- $(grep -lE 'before_tool|pre_tool_call' joybot-engine/tests/test_*.py)
    for run in a b; do
      PYTHONHASHSEED=0 PYTHONPATH=joybot-engine/tests python -m pytest "$@" -q -p no:cacheprovider \
        -p trace_guard --trace-guard=/tmp/trace-$run.txt --basetemp=/tmp/trace-tmp
    done
    cmp /tmp/trace-a.txt /tmp/trace-b.txt && echo identical

Brief 247 (part 5) and review 248 (change 5) say what it is for: the same run on `main` and on a slice of the guard's
restructure, then the two files compared line for line. It wraps, once the add-on is loaded, the functions the engine
and the tests call (`ENTRIES`, also where `CALLBACKS` and `_FALLBACKS` hold them, and `_guarded`'s callbacks). The
first of them a call enters is one block: the hook, the call, then what it did in the order it did it, then the answer
or what it raised:

- `note`: each problem noted (`store.note_problem`: the operation and the kind of error), each refusal noted for a
  Loop (`loops.note_refused`);
- `books`: each change to the books (`BOOKS_WRITES`: the Approvals list, spends, hand-offs, settings) and every call
  of `MissionBooks`, with what it gave back;
- `memory`: each of the guard's memories (`_ASKED`, `_REACHED`, `_STOPPED`, `_UNREAD` and the rest) that the call
  changed, as it is after the call.

What the hook's own thread does is seen, and the thread `in_time.within` runs it on (it carries the call's context);
a thread that goes on after the answer, or one started without the context, is not. Two calls of one test that run at
once are written in sorted order, marked `at once`.

Made the same between runs rather than hidden: the random numbers the add-on draws (`uuid.uuid4`, `secrets`), from a
generator seeded with the test's name; the temporary folders (`--basetemp`, required); and `LOCALAPPDATA`, made afresh
beside it (`<basetemp>-local`). Without that, a suite that loads the add-on afresh (the owner API's, the live doors')
writes the store's witnesses to the computer's own folder, past the conftest's, and the second run's store at the same
path is "not the one made here". Hidden, because they are the
clock's or the system's: the run's folders and the repository's (`<tmp>`, `<systmp>`, `<repo>`, `<home>`), ports, git's
ids (a commit's id holds its time), object addresses, times written as text (`<time>`: a row's `asked_at`, a version's
id, the seconds the wall keeps in a setting), a `port` handed as a number, numbers with a fraction in a memory (times), and a long text past `LONGEST` characters (kept as its start, its
length and its hash).
"""

from __future__ import annotations

import base64
import contextvars
import dataclasses
import datetime
import functools
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import sys
import tempfile
import threading
import types
import uuid
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parents[1] / "addon" / "joybot"
REPO = ADDON.parents[2]

ENTRIES = (
    "before_tool", "hand_back", "before_turn", "before_answer_sent", "on_api_request", "on_auxiliary_call",
    "after_loop_answer", "after_loop_call", "after_answer", "after_tool", "on_task_claimed", "on_task_moved",
    "board_call_refusal", "board_call_done", "session_call_refusal", "session_call_done", "_tool_fallback", "_turn_fallback",
    "_answer_fallback",
)
"""The guard's functions the engine, its two servers and the tests call: the hooks, the doors, the fallbacks."""

BOOKS_WRITES = (
    "record_spend", "note_credits_call", "keep_credits_prices", "settle_credits", "set_setting", "open_request",
    "close_request", "change_waiting_request", "open_handoff", "close_handoff", "lose_waiting",
)
LONGEST = 300
_MEMORY = re.compile(r"^_[A-Z][A-Z0-9_]*$")

# ── the random numbers, the same in every run ────────────────────────────────────────────────────────────────────

_RNG = random.Random(0)


def _token_bytes(n: int | None = None) -> bytes:
    return _RNG.randbytes(32 if n is None else n)


uuid.uuid4 = lambda: uuid.UUID(int=_RNG.getrandbits(128), version=4)
secrets.token_bytes = _token_bytes
secrets.token_hex = lambda n=None: _token_bytes(n).hex()
secrets.token_urlsafe = lambda n=None: base64.urlsafe_b64encode(_token_bytes(n)).rstrip(b"=").decode("ascii")
secrets.choice = lambda seq: _RNG.choice(seq)
secrets.randbelow = lambda n: _RNG.randrange(n)

# ── what is written ──────────────────────────────────────────────────────────────────────────────────────────────

_CALL: contextvars.ContextVar[_Record | None] = contextvars.ContextVar("trace_guard_call", default=None)
_LOCK = threading.Lock()
_STATE = {"test": None, "blocks": [], "open": 0, "at_once": False, "n": 0, "late": 0}
_PLACES: list[tuple[str, str]] = []
_PATTERNS = [
    (re.compile(r"(127\.0\.0\.1|localhost|\[::1\]|0\.0\.0\.0):\d{2,5}"), r"\1:<port>"),
    (re.compile(r"\b[0-9a-f]{40}\b"), "<git-id>"),
    (re.compile(r" at 0x[0-9a-fA-F]+"), " at 0x?"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<time>"),
    (re.compile(r"\b\d{8}T\d{6,12}Z\b"), "<time>"),
    (re.compile(r"\b1[6-9]\d{8}\.\d+\b"), "<time>"),
    (re.compile(r'(\\?"port\\?":\s*)\d{2,5}'), r"\1<port>"),
]


def _places(basetemp: Path, local: Path) -> list[tuple[str, str]]:
    found = []
    for path, name in ((basetemp, "<tmp>"), (local, "<local>"), (Path(tempfile.gettempdir()), "<systmp>"),
                       (REPO, "<repo>"), (Path.home(), "<home>")):
        for one in {str(path), str(path.resolve())}:
            found += [(one.replace("\\", "\\\\"), name), (one, name), (one.replace("\\", "/"), name)]
    return sorted(set(found), key=lambda kept: -len(kept[0]))


def norm(text: str) -> str:
    for place, name in _PLACES:
        text = text.replace(place, name)
    for pattern, put in _PATTERNS:
        text = pattern.sub(put, text)
    if len(text) > LONGEST:
        digest = hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]
        text = f"{text[:200]}…[{len(text)} chars, sha256 {digest}]"
    return text


def show(value, *, memory: bool = False):
    """`value` as plain data with the run's own names and numbers taken out."""
    if isinstance(value, str):
        return norm(value)
    if isinstance(value, bool) or value is None or isinstance(value, int):
        return value
    if isinstance(value, float):
        return "<number>" if memory else value
    if isinstance(value, (bytes, bytearray)):
        return norm(f"<bytes {len(value)} sha256 {hashlib.sha256(value).hexdigest()[:16]}>")
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return "<time>"
    if isinstance(value, os.PathLike):
        return norm(os.fspath(value))
    if isinstance(value, BaseException):
        return {"raised": type(value).__name__, "words": norm(str(value))}
    if isinstance(value, dict):
        return {norm(str(k)): "<port>" if k == "port" and isinstance(v, int) else show(v, memory=memory)
                for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, (set, frozenset)):
        return sorted((show(v, memory=memory) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
    if isinstance(value, (list, tuple)):
        return [show(v, memory=memory) for v in value]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {type(value).__name__: {f.name: show(getattr(value, f.name), memory=memory)
                                       for f in dataclasses.fields(value)}}
    if callable(value):
        return f"<{getattr(value, '__qualname__', type(value).__name__)}>"
    return norm(f"<{type(value).__name__} {value!r}>")


def _line(kind: str, value) -> str:
    return f"  {kind} {json.dumps(show(value), sort_keys=True, ensure_ascii=False)}"


class _Record:
    def __init__(self, hook: str, args: tuple, kwargs: dict, memories: dict):
        self.hook, self.memories, self.test, self.closed = hook, memories, _STATE["test"], False
        self.lines = [_line("call", {"args": list(args), **kwargs})]
        with _LOCK:
            _STATE["at_once"] |= _STATE["open"] > 0
            _STATE["open"] += 1

    def add(self, kind: str, value) -> None:
        if not self.closed:
            self.lines.append(_line(kind, value))

    def close(self, kind: str, value, memories: dict) -> None:
        for name in sorted(set(self.memories) | set(memories)):
            if self.memories.get(name) != memories.get(name):
                self.lines.append(f"  memory {name} {memories.get(name, '<gone>')}")
        self.lines.append(_line(kind, value))
        self.closed = True
        with _LOCK:
            _STATE["open"] -= 1
            if self.test is not None and self.test == _STATE["test"]:
                _STATE["blocks"].append((self.hook, self.lines))
            else:
                _STATE["late"] += 1


# ── the wraps ────────────────────────────────────────────────────────────────────────────────────────────────────


def _memories(guard) -> dict[str, str]:
    kept = {}
    for name, value in list(vars(guard).items()):
        if _MEMORY.match(name) and isinstance(value, (dict, set, list, bool)):
            try:
                kept[name] = json.dumps(show(value, memory=True), sort_keys=True, ensure_ascii=False)
            except Exception as error:  # a memory changed by another thread while read
                kept[name] = f"<unread {type(error).__name__}>"
    return kept


def _entry(hook: str, fn, guard):
    if getattr(fn, "__trace_guard__", None) is not None:
        return fn

    @functools.wraps(fn)
    def run(*args, **kwargs):
        if _CALL.get() is not None or _STATE["test"] is None:
            return fn(*args, **kwargs)
        record = _Record(hook, args, kwargs, _memories(guard))
        token = _CALL.set(record)
        try:
            answer = fn(*args, **kwargs)
        except BaseException as error:
            record.close("raised", error, _memories(guard))
            raise
        finally:
            _CALL.reset(token)
        record.close("answer", answer, _memories(guard))
        return answer

    run.__trace_guard__ = fn
    return run


def _effect(kind: str, label: str, fn, *, method: bool = True):
    if getattr(fn, "__trace_guard__", None) is not None:
        return fn

    @functools.wraps(fn)
    def run(*args, **kwargs):
        record = _CALL.get()
        if record is None:
            return fn(*args, **kwargs)
        called = {"args": list(args[1:] if method else args), **kwargs}
        try:
            answer = fn(*args, **kwargs)
        except BaseException as error:
            record.add(kind, {label: called, "raised": error})
            raise
        record.add(kind, {label: called, "gave": answer})
        return answer

    run.__trace_guard__ = fn
    return run


def _copies() -> list[str]:
    """Each name the add-on is loaded under in this program (the tests load it as `joybot_addon`; a server, its own)."""
    return sorted(name[: -len(".guard")] for name, module in list(sys.modules.items())
                  if name.endswith(".guard") and Path(getattr(module, "__file__", "") or "").resolve() == ADDON / "guard.py")


def install() -> None:
    for package in _copies():
        guard = sys.modules[f"{package}.guard"]
        for name in ENTRIES:
            fn = getattr(guard, name, None)
            if callable(fn):
                wrapped = _entry(name, fn, guard)
                setattr(guard, name, wrapped)
                for table in (guard.CALLBACKS, getattr(guard, "_FALLBACKS", {})):
                    for key, held in list(table.items()):
                        if held is fn:
                            table[key] = wrapped
        guarded = guard._guarded
        if getattr(guarded, "__trace_guard__", None) is None:
            def engine_hook(hook, _guarded=guarded, _guard=guard):
                return _entry(f"engine:{hook}", _guarded(hook), _guard)

            engine_hook.__trace_guard__ = guarded
            guard._guarded = engine_hook
        books = sys.modules.get(f"{package}.books")
        for name in BOOKS_WRITES:
            if books is not None and hasattr(books.Books, name):
                setattr(books.Books, name, _effect("books", name, getattr(books.Books, name)))
        missions = sys.modules.get(f"{package}.mission_books")
        if missions is not None:
            for name, fn in list(vars(missions.MissionBooks).items()):
                if isinstance(fn, types.FunctionType) and not name.startswith("_"):
                    setattr(missions.MissionBooks, name, _effect("books", f"MissionBooks.{name}", fn))
        loops = sys.modules.get(f"{package}.loops")
        if loops is not None:
            loops.note_refused = _effect("note", "loops.note_refused", loops.note_refused, method=False)
        store = sys.modules.get(f"{package}.store")
        if store is None:
            continue
        real = getattr(store.note_problem, "__trace_guard__", store.note_problem)

        def noted(folder, *, agent, operation, error, _real=real):
            record = _CALL.get()
            if record is not None:
                record.add("note", {"agent": agent, "error": type(error).__name__, "operation": operation})
            return _real(folder, agent=agent, operation=operation, error=error)

        noted.__trace_guard__ = real
        for name, module in list(sys.modules.items()):
            if (name == package or name.startswith(package + ".")) and getattr(module, "note_problem", None) in (
                    real, store.note_problem):
                module.note_problem = noted


# ── pytest ───────────────────────────────────────────────────────────────────────────────────────────────────────


def pytest_addoption(parser):
    parser.addoption("--trace-guard", metavar="PATH", help="write the guard's trace here (brief 249)")


def pytest_configure(config):
    path, basetemp = config.getoption("--trace-guard"), config.getoption("basetemp")
    if not path or not basetemp:
        raise pytest.UsageError("trace_guard needs --trace-guard=PATH and --basetemp=FOLDER")
    local = Path(basetemp).with_name(Path(basetemp).name + "-local")
    shutil.rmtree(local, ignore_errors=True)
    local.mkdir(parents=True)
    os.environ["LOCALAPPDATA"] = str(local)
    _PLACES[:] = _places(Path(basetemp), local)
    config._trace_guard_out = open(path, "wb")  # closed at the end of the session


def pytest_plugin_registered(plugin, manager):
    """As soon as the tests' conftest is loaded: the add-on loaded through it and wrapped, before any test file
    is imported and keeps a function of the guard's by its own name."""
    if getattr(plugin, "__file__", None) and Path(plugin.__file__).resolve() == Path(__file__).with_name("conftest.py"):
        plugin.load_addon()
        install()


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    install()
    _RNG.seed(int.from_bytes(hashlib.sha256(item.nodeid.encode("utf-8")).digest()[:8], "big"))
    with _LOCK:
        _STATE.update(test=item.nodeid, blocks=[], open=0, at_once=False, outcome={})


def pytest_runtest_logreport(report):
    if report.nodeid == _STATE["test"]:
        outcome = "xfailed" if hasattr(report, "wasxfail") and report.skipped else \
            "xpassed" if hasattr(report, "wasxfail") else report.outcome
        if report.when == "call" or outcome != "passed":
            _STATE["outcome"][report.when] = outcome


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    yield
    with _LOCK:
        blocks, at_once, outcome = _STATE["blocks"], _STATE["at_once"], dict(_STATE["outcome"])
        _STATE.update(test=None, blocks=[])
    out = item.config._trace_guard_out
    if at_once:
        blocks = sorted(blocks, key=lambda block: (block[0], block[1]))
    lines = [f"{item.nodeid}" + (" (at once)" if at_once else "")]
    for n, (hook, body) in enumerate(blocks, 1):
        lines.append(f"  #{'' if at_once else n} {hook}")
        lines += ["  " + line for line in body]
    lines.append(f"  outcome {json.dumps(outcome, sort_keys=True)}")
    out.write(("\n".join(lines) + "\n").encode("utf-8", "surrogatepass"))


def pytest_sessionfinish(session):
    out = getattr(session.config, "_trace_guard_out", None)
    if out is not None:
        out.write(f"late calls not written: {_STATE['late']}\n".encode())
        out.close()
