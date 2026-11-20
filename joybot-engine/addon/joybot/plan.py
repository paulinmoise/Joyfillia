"""The Owner's own plans: the vendors' programs on this computer, and how an Agent thinks on one.

A plan the Owner already pays for is reached through its vendor's own program, never through a
sign-in that Joyfillia holds. For the ChatGPT plan the engine hands an Agent's whole turn to the
Codex program. That program is given a folder of Joyfillia's own (its settings and its sign-in), so
the Owner's own setup of the program is never opened and none of his plug-ins come along. Claude
Code is only handed single Tasks (see `handoff`), in the Owner's own setup of it.

Inside the plan's program JoyBot's guard sees nothing. What holds an Agent there is the program's
own lock, set in the settings this file writes: files in the Workspace's folder, and nothing sent.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

CODEX, CLAUDE = "codex", "claude"
PROGRAMS = (CODEX, CLAUDE)

PROVIDER = "openai-codex"
"""The engine's name for "the ChatGPT plan"."""
RUNTIME = "codex_app_server"
"""The engine's name for "hand the whole turn to the plan's program"."""
MODEL = "gpt-5.5"
"""What an Agent on the plan thinks with until the Owner picks another."""

WORKS_IN_FOLDER, READS_ONLY = ":workspace", ":read-only"
"""The program's own names for its two locks."""

NAMES = {CODEX: "Codex", CLAUDE: "Claude Code"}


def off_key(program: str) -> str:
    """The setting under which a program is kept switched off for the whole Company."""
    return f"plan_off:{program}"


def switched_off(program: str) -> str:
    """What an Agent is told when it reaches for a program the Owner switched off."""
    return f"{NAMES.get(program, program)} is switched off for this Company. Do this part yourself."


def before_key(agent: str) -> str:
    """The setting under which an Agent's model on a key is kept while it thinks on the plan."""
    return f"before_plan:{agent}"


NEW_AGENTS_KEY = "plan_new_agents"
"""'1' when a new Agent starts on the plan."""

_ASK_S = 20.0
_SIGN_IN_S = 15 * 60
_HOME_ENV = "CODEX_HOME"

Run = Callable[[list[str], dict[str, str] | None, float], tuple[int, str]]


def own_folder(addon_folder: Path) -> Path:
    """Joyfillia's own folder for the Codex program, inside the data folder."""
    return addon_folder / "plans" / CODEX


def use_own_folder(addon_folder: Path) -> None:
    """Point this process, and every program it starts, at Joyfillia's own folder. Called when the
    add-on loads: without it the engine would open the Owner's own setup of the program."""
    os.environ[_HOME_ENV] = str(own_folder(addon_folder))


def on_this_computer(name: str) -> bool:
    """Whether that program can be started here. Looks on the PATH; starts nothing."""
    return shutil.which(name) is not None


def _hidden() -> dict:
    # No console window flashes up on Windows.
    return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def _run(words: list[str], env: dict[str, str] | None, timeout_s: float) -> tuple[int, str]:
    done = subprocess.run(  # the words are fixed here and the program's path was found on the PATH
        words, env=env, capture_output=True, text=True, timeout=timeout_s, stdin=subprocess.DEVNULL,
        encoding="utf-8", errors="replace", check=False, **_hidden(),
    )
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def _env(folder: Path) -> dict[str, str]:
    return {**os.environ, _HOME_ENV: str(folder)}


@dataclass(frozen=True)
class Program:
    name: str
    installed: bool
    version: str = ""
    signed_in: bool | None = None
    """None when the program could not be asked."""


def _version(text: str) -> str:
    for word in text.split():
        if word[:1].isdigit():
            return word.strip("()")
    return ""


def look(name: str, addon_folder: Path, *, run: Run = _run, which: Callable[[str], str | None] = shutil.which) -> Program:
    """What is known of one program, without starting a turn in it."""
    path = which(name)
    if not path:
        return Program(name, installed=False)
    try:
        _, said = run([path, "--version"], None, _ASK_S)
        version = _version(said)
    except Exception:
        version = ""
    try:
        if name == CODEX:
            folder = own_folder(addon_folder)
            # Asked only of Joyfillia's own folder. Before the first sign-in there is none.
            signed_in = folder.is_dir() and run([path, "login", "status"], _env(folder), _ASK_S)[0] == 0
        else:
            code, said = run([path, "auth", "status"], None, _ASK_S)
            signed_in = code == 0 and json.loads(said).get("loggedIn") is True
    except Exception:
        signed_in = None
    return Program(name, installed=True, version=version, signed_in=signed_in)


_LOOKED: dict[str, tuple[float, Program]] = {}
_LOOK_KEPT_S = 300.0


def looked(name: str, addon_folder: Path, *, fresh: bool = False) -> Program:
    """`look`, asked at most every five minutes unless `fresh`: each asking starts the program once
    or twice, and the chips under every message box read this too."""
    kept = _LOOKED.get(name)
    if fresh or kept is None or time.monotonic() - kept[0] > _LOOK_KEPT_S:
        kept = (time.monotonic(), look(name, addon_folder))
        _LOOKED[name] = kept
    return kept[1]


def write_settings(addon_folder: Path, *, lock: str = WORKS_IN_FOLDER) -> Path:
    """Make Joyfillia's own folder for the program and write its settings there: the lock, and the
    engine's own tools (web search, pictures, skills), which pass JoyBot's guard. Written by the
    engine's own writer; nothing of the Owner's connected apps is copied in."""
    if lock not in (WORKS_IN_FOLDER, READS_ONLY):
        raise ValueError("The program's lock is 'works in its folder' or 'reads only'.")
    from hermes_cli.codex_runtime_plugin_migration import migrate

    folder = own_folder(addon_folder)
    folder.mkdir(parents=True, exist_ok=True)
    report = migrate({}, codex_home=folder, discover_plugins=False, default_permission_profile=lock)
    if report.errors or not report.written:
        raise OSError("The settings of the plan's program could not be written.")
    return folder


def lock_of(addon_folder: Path) -> str | None:
    """The lock written in Joyfillia's own folder. None when there are no settings."""
    import tomllib

    try:
        kept = tomllib.loads((own_folder(addon_folder) / "config.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    lock = kept.get("default_permissions")
    return lock if lock in (WORKS_IN_FOLDER, READS_ONLY) else None


# ── signing in ────────────────────────────────────────────────────────────────────────────────

_signing: dict[str, object] = {}


def sign_in_state() -> str:
    """'none', 'waiting' (the program's page is open in the Owner's browser) or 'failed'."""
    process = _signing.get("process")
    if process is None:
        return "none"
    code = process.poll()  # type: ignore[attr-defined]
    if code is None:
        if time.monotonic() - float(_signing["started"]) > _SIGN_IN_S:  # type: ignore[arg-type]
            cancel_sign_in()
            return "failed"
        return "waiting"
    _signing.clear()
    _LOOKED.pop(CODEX, None)  # what was known of the sign-in is old now
    return "none" if code == 0 else "failed"


def start_sign_in(addon_folder: Path, *, which: Callable[[str], str | None] = shutil.which, popen=subprocess.Popen) -> bool:
    """Start the program's own sign-in, which opens its page in the Owner's browser. The sign-in is
    kept by the program in Joyfillia's own folder; nothing of it passes through here. False when
    the program is not installed."""
    path = which(CODEX)
    if not path:
        return False
    if sign_in_state() == "waiting":
        return True
    folder = write_settings(addon_folder, lock=lock_of(addon_folder) or WORKS_IN_FOLDER)
    process = popen(
        [path, "login"], env=_env(folder), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, **_hidden(),
    )
    _signing.update(process=process, started=time.monotonic())
    _LOOKED.pop(CODEX, None)
    return True


def cancel_sign_in() -> None:
    process = _signing.pop("process", None)
    _signing.clear()
    if process is not None and process.poll() is None:  # type: ignore[attr-defined]
        process.kill()  # type: ignore[attr-defined]


def take_out(addon_folder: Path, *, run: Run = _run, which: Callable[[str], str | None] = shutil.which) -> None:
    """Sign out of the program in Joyfillia's own folder and remove the folder."""
    cancel_sign_in()
    folder = own_folder(addon_folder)
    path = which(CODEX)
    if path and folder.is_dir():
        try:
            run([path, "logout"], _env(folder), _ASK_S)
        except Exception:
            pass  # the folder goes either way, and the sign-in with it
    if folder.is_dir() and not folder.is_symlink():
        shutil.rmtree(folder, ignore_errors=True)
    _LOOKED.pop(CODEX, None)


# ── how an Agent thinks ───────────────────────────────────────────────────────────────────────

def on_plan(settings: dict) -> bool:
    """Whether these settings of an Agent make it think on the ChatGPT plan."""
    model = settings.get("model")
    return isinstance(model, dict) and model.get("provider") == PROVIDER and model.get("openai_runtime") == RUNTIME


def model_of(settings: dict) -> str:
    model = settings.get("model")
    return str(model.get("default") or "") if isinstance(model, dict) else ""


def to_plan(settings: dict, *, model: str = MODEL) -> dict | None:
    """Make the Agent think on the plan. Gives back the model it had on a key, to be kept for the
    way back; None when it was on the plan already or had no model."""
    before = settings.get("model") if isinstance(settings.get("model"), dict) else None
    was_on_plan = on_plan(settings)
    settings["model"] = {"provider": PROVIDER, "default": model, "openai_runtime": RUNTIME}
    return None if was_on_plan or not before else dict(before)


def to_key(settings: dict, back: dict | None) -> bool:
    """Put the Agent on `back`, the model it had on a key. False, and nothing changed, when it is
    not on the plan or `back` is no model on a key."""
    if not on_plan(settings) or not back or not back.get("default") or back.get("provider") == PROVIDER:
        return False
    settings["model"] = {name: value for name, value in back.items() if name != "openai_runtime"}
    return True


# ── how many runs a day ───────────────────────────────────────────────────────────────────────

RUNS_KEY = "plan.runs_per_day"
DEFAULT_RUNS = 100
"""A turn on the plan has no price, so no Budget stops an Agent that runs away there. This does."""
_MOST_RUNS = 10000
_RUNS_REFUSAL = "A limit of runs is a whole number from 1 to 10,000, or empty for no limit."


def checked_runs(value: object) -> int | None:
    """A limit the Owner gave. None and '' mean no limit; nonsense is refused in words."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(_RUNS_REFUSAL)
    try:
        runs = float(value)
    except ValueError:
        raise ValueError(_RUNS_REFUSAL) from None
    # The range is asked first: it also turns away "not a number" and "without end".
    if not 1 <= runs <= _MOST_RUNS or runs != int(runs):
        raise ValueError(_RUNS_REFUSAL)
    return int(runs)


def read_runs(setting: Callable[[str], str | None]) -> int | None:
    """The limit that is kept. One that cannot be read is the default, never "no limit"."""
    try:
        kept = setting(RUNS_KEY)
    except Exception:
        return DEFAULT_RUNS
    if kept is None:
        return DEFAULT_RUNS
    if kept == "":
        return None
    try:
        return checked_runs(kept) or DEFAULT_RUNS
    except ValueError:
        return DEFAULT_RUNS


def runs_message(limit: int) -> str:
    """What the Agent says to the Owner when the day's runs on the plan are used up."""
    return (
        f"I have stopped. Today's limit of {limit:,} runs on your plan is used up. "
        "You can raise it in Settings, under Budgets, or I carry on tomorrow."
    )
