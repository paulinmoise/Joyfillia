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
import shlex
import shutil
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from . import online

CODEX, CLAUDE = "codex", "claude"
PROGRAMS = (CODEX, CLAUDE)

PROVIDER = "openai"
"""How an Agent on the plan is written in the engine's settings. Not the engine's "openai-codex":
for that one the engine wants a ChatGPT sign-in of its own before it hands the turn over, and
Joyfillia holds none. With this name and the runtime below, the turn goes to the plan's program,
which uses the sign-in in Joyfillia's own folder; the engine's own address for this name is never called."""
RUNTIME = "codex_app_server"
"""The engine's name for "hand the whole turn to the plan's program"."""
MODEL = "gpt-5.5"
"""What an Agent on the plan is given only when the program cannot be asked which models the
Owner's plan offers. The names change with the vendor and with the plan: see `default_model`."""

WORKS_IN_FOLDER, READS_ONLY = ":workspace", ":read-only"
"""The program's own names for its two locks."""

NAMES = {CODEX: "Codex", CLAUDE: "Claude Code"}


def off_key(program: str) -> str:
    """The setting under which a program is kept switched off for the whole Company."""
    return f"plan_off:{program}"


def switched_off(program: str) -> str:
    """What an Agent is told when it reaches for a program the Owner switched off."""
    return f"{NAMES.get(program, program)} is switched off for this Company. Do this part yourself."


def switched_off_for_everyone(program: str) -> str:
    """What an Agent is told when the online service switched the program off for everyone (stage 7,
    phase 13). Fixed text: nothing a notice carries ever reaches an Agent."""
    return (f"Joyfillia's online service has switched {NAMES.get(program, program)} off for everyone, so it is not used."
            " Do this part yourself.")


def cannot_read_what_was_switched_off(program: str) -> str:
    """The same, when what the service switched off was kept but cannot be read: every program is off
    until it is read again. Says what to do; only the Owner's door reads it again."""
    return (f"Joyfillia cannot read what its online service switched off, so {NAMES.get(program, program)} is not used"
            " until it is read again. The Owner can press \"Read the notice again\" in Settings. Do this part yourself.")


OWNER, NOTICE = "owner", "notice"


@dataclass(frozen=True)
class Off:
    """Why a program is off: `by` is `owner` (his switch) or `notice` (the service's, for everyone)."""

    by: str
    sentence: str


def off_by_notice(books, program: str) -> Off | None:
    """Whether the last trusted notice switched the program off. What was kept and cannot be fully read
    switches every program off, and so does a store that cannot be asked: never a way through."""
    try:
        held = online.held_programs_off(books.setting)
    except Exception:  # the store could not be asked: not known is not "not switched off"
        return Off(NOTICE, cannot_read_what_was_switched_off(program))
    if not held.readable:
        return Off(NOTICE, cannot_read_what_was_switched_off(program))
    if program in held.programs:
        return Off(NOTICE, switched_off_for_everyone(program))
    return None


def off(books, program: str) -> Off | None:
    """The one answer to "is this vendor's program switched off for the whole Company": the service's
    notice first, then the Owner's own switch. A notice never writes the Owner's switch and the Owner
    cannot lift a notice. None when neither says off."""
    found = off_by_notice(books, program)
    if found is not None:
        return found
    if books.setting(off_key(program)) == "1":
        return Off(OWNER, switched_off(program))
    return None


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


_BOARD_DB_ENV = "HERMES_KANBAN_DB"


def respell_board_path(*, windows: bool | None = None) -> None:
    """Inside the board's own worker on Windows, spell the board's file with forward slashes.

    For a board Task the engine lets the program write to the board's folder, and writes that folder
    into the program's settings without escaping it: a Windows path's backslashes make the setting
    unreadable and the program stops before it answers (brief 020). Forward slashes name the same
    file for Windows and for every part of the engine that reads it, which turns each into a path.
    Only the spelling changes, never the place: a path that is not plainly a whole Windows path is
    left as it is, and so is every process that is not the board's own worker."""
    if not (_on_windows() if windows is None else windows):
        return
    value = os.environ.get(_BOARD_DB_ENV, "")
    if "\\" not in value or not os.environ.get("HERMES_KANBAN_TASK"):
        return
    if value.startswith(("\\\\?\\", "\\\\.\\")):
        return  # a device path: after this prefix Windows does not read "/" as "\"
    try:
        from agent.delegation_context import is_dispatcher_owned_worker_context
    except ImportError:
        return  # without the engine's own test, it cannot be told this is the board's worker
    path = PureWindowsPath(value)
    if path.is_absolute() and is_dispatcher_owned_worker_context():
        os.environ[_BOARD_DB_ENV] = path.as_posix()


WIDE_BOARD = (
    "I have not started. On your plan a Task runs only on Joyfillia's own board, where it can write to its own "
    "folder and the board alone. This one is on another board."
)


def on_narrow_board(board_folder: Path) -> bool:
    """Whether this board worker's board file lies right inside `board_folder`, Joyfillia's own board's
    folder. The engine lets the plan's program write to the folder that holds the board file: for any
    other board that may be the whole data folder (brief 021). A board worker that names no board
    file is not on it either."""
    named = os.environ.get(_BOARD_DB_ENV, "").strip()
    if not named:
        return False
    try:
        return Path(named).resolve().parent == board_folder.resolve()
    except (OSError, ValueError):
        return False


BOARD_TASK_ENV = "JOYFILLIA_BOARD_TASK"
"""'1' only in the board's own worker: the starter then gives the program the small server."""


def mark_board_task() -> None:
    """Flag this process when it is the board's own worker for one Task, and only then: the same
    test the engine makes before it hands the Task's board to the program. Anywhere else a flag this
    process was handed is taken away."""
    owned = False
    if os.environ.get("HERMES_KANBAN_TASK"):
        try:
            from agent.delegation_context import is_dispatcher_owned_worker_context

            owned = is_dispatcher_owned_worker_context()
        except ImportError:
            owned = False  # without the engine's own test, it cannot be told this is the board's worker
    if owned:
        os.environ[BOARD_TASK_ENV] = "1"
    else:
        os.environ.pop(BOARD_TASK_ENV, None)


def board_server(addon_folder: Path) -> Path:
    """The small server of the add-on as the installer places it in the data folder
    (`<data folder>/plugins/joybot`). Each Agent loads its own copy of the add-on, so the path comes
    from the data folder, never from the copy running: every copy then writes and checks the same
    starter (brief 023)."""
    return addon_folder.parent / "plugins" / addon_folder.name / "plan_board_server.py"


BOARD_TOOLS = ("kanban_complete", "kanban_block")
"""The board's two calls a Mission's Task is told to finish with (`board.task_body`, `guard`)."""

_PLAIN = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.:/\\")


def plain(text: str) -> bool:
    """Whether `text` holds only letters, digits, space and - _ . : / \\ . The starter is a Windows
    command file: cmd.exe reads & ^ % ! < > | and quotes on the line itself, and cuts or changes a
    word that holds them (brief 023). Letters are the plain English ones: the starter's own text is
    read by cmd.exe in the computer's old code page."""
    return all(ch in _PLAIN for ch in text)


NOT_PLAIN = (
    "I have not started. On your plan a Task starts only when the names of the folders it uses hold plain "
    "letters, digits, spaces and - _ . : / \\ . A folder this Task uses has another sign in its name."
)
NO_BOARD_STARTER = (
    "I have not started. On your plan a Task needs Joyfillia's own way of starting the plan's program, and "
    "this Agent does not have it as Joyfillia wrote it. Open AI accounts and put this Agent on your plan again."
)
NOT_OWN_FOLDER = (
    "I have not started. On your plan a Task works only in the folder Joyfillia made for it, and this Task "
    "was given another folder. Start the work again from a Mission or a team."
)
READ_ONLY_TASK = (
    "I have not started. I am set to read only, and on your plan a Task of mine could not report that it is "
    "done. Switch me back from read only, or give this Task to another Agent."
)


def _board_words(server: Path) -> list[str]:
    """What the starter adds for a board Task: the small server in place of the engine's whole one,
    the program waits for it, and asks nobody for the two board calls. Only `args` change, so the
    engine's per-Task settings of that server (its board, its Task) still reach it.

    Last, no writable folder besides the Task's own: the engine makes the board's folder writable, and
    that folder holds the board's database, through which a Task could change any card. Coming after
    the engine's words, this replaces them (the program's own settings say so, send back 2). The small
    server runs outside the program's lock and makes the board's writes. Nor the Owner's temporary
    folders (the one TEMP names, and /tmp), which every program of his shares (brief 025)."""
    tools = (f"mcp_servers.hermes-tools.tools.{tool}.approval_mode='approve'" for tool in BOARD_TOOLS)
    return [
        "-c", f"mcp_servers.hermes-tools.args=['-P','{server.as_posix()}']",
        "-c", "mcp_servers.hermes-tools.required=true",
        *(word for setting in tools for word in ("-c", setting)),
        "-c", "sandbox_workspace_write.writable_roots=[]",
        "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true",
        "-c", "sandbox_workspace_write.exclude_slash_tmp=true",
    ]


def _plan_starter_text(addon_folder: Path, which: Callable[[str], str | None]) -> tuple[Path, str]:
    """Where the plan's starter is, and what it says. Raises OSError when the program or the small
    server is not here, or when the path of either is not plain (`plain`)."""
    real = which(CODEX)
    if not real:
        raise OSError("The plan's program is not on this computer.")
    server = board_server(addon_folder)
    if not (plain(real) and plain(str(server))):
        raise OSError("The path of the plan's program or of Joyfillia's small server holds a sign the starter cannot carry.")
    if not server.is_file():
        raise OSError("Joyfillia's small server is not in the data folder.")
    folder = addon_folder / "plans"
    words = _board_words(server)
    if _on_windows():
        added = " ".join(f'"{word}"' for word in words)
        return folder / "plan.cmd", (
            "@echo off\r\nsetlocal DisableDelayedExpansion\r\n"
            'if /I not "%~1"=="app-server" goto plain\r\n'
            # The flag is read late (`!...!`), after cmd.exe has read the line, so a value holding quotes,
            # & or brackets is never run as a command (review 024). That reading ends before `%*`, where a
            # `!` in the engine's words must stay as it came.
            "setlocal EnableDelayedExpansion\r\n"
            f'if "!{BOARD_TASK_ENV}!"=="1" goto board\r\n'
            "endlocal\r\ngoto plain\r\n"
            ":board\r\nendlocal\r\n"
            f'"{real}" %* {added}\r\nexit /b %errorlevel%\r\n'
            f':plain\r\n"{real}" %*\r\nexit /b %errorlevel%\r\n'
        )
    added = " ".join(shlex.quote(word) for word in words)
    return folder / "plan.sh", (
        "#!/bin/sh\n"
        f'if [ "$1" = app-server ] && [ "${{{BOARD_TASK_ENV}:-}}" = 1 ]; then exec "{real}" "$@" {added}; fi\n'
        f'exec "{real}" "$@"\n'
    )


def plan_starter(addon_folder: Path, *, which: Callable[[str], str | None] | None = None) -> str:
    """Write the starter every Agent on the plan names as its program, and give its path. It passes
    every word on as it came; only for a board Task's turn (`app-server` in the board's own worker,
    see `mark_board_task`) it adds the small server's settings for that launch alone."""
    starter, text = _plan_starter_text(addon_folder, which or shutil.which)
    starter.parent.mkdir(parents=True, exist_ok=True)
    starter.write_text(text, encoding="utf-8", newline="")
    if not _on_windows():
        starter.chmod(0o755)
    return str(starter)


def plan_starter_or_none(addon_folder: Path) -> str | None:
    """`plan_starter`, or None when it cannot be written: the Agent then thinks on the plan without
    it. Its Sessions are not touched; its board Tasks do not start (`board_launch_refusal`)."""
    try:
        return plan_starter(addon_folder)
    except OSError:
        return None


def launch_plain(board_folder: Path) -> bool:
    """Whether every value the engine puts on a board Task's launch line besides its own fixed words
    (`codex_app_server.py`: the Task, its run, its claim, the board's file and name, the board's
    folder) is plain."""
    from agent.delegation_context import KANBAN_ENV_KEYS

    words = [os.environ.get(key, "") for key in (*KANBAN_ENV_KEYS, _BOARD_DB_ENV, "HERMES_KANBAN_BOARD")]
    return all(plain(word) for word in [*words, str(board_folder)])


def board_launch_refusal(addon_folder: Path, settings: dict, board_folder: Path, *, which: Callable[[str], str | None] | None = None) -> str | None:
    """Why a board Task's turn on the plan may not start, or None. It starts only when every word the
    engine puts on its launch line is plain, the Agent names Joyfillia's plan starter as its program,
    that starter says exactly what Joyfillia writes today, and this worker is flagged. Asked only of a
    board Task: a Session is never asked."""
    if not launch_plain(board_folder):
        return NOT_PLAIN
    model = settings.get("model") if isinstance(settings.get("model"), dict) else {}
    named = str(model.get("codex_bin") or "").strip()
    which = which or shutil.which
    real = which(CODEX)
    if real and not (plain(real) and plain(str(board_server(addon_folder)))):
        return NOT_PLAIN
    try:
        starter, text = _plan_starter_text(addon_folder, which)
    except OSError:
        return NO_BOARD_STARTER  # the program or the small server is not here
    if named and Path(named).name in ("reads-only.cmd", "reads-only.sh") and Path(named).parent == starter.parent:
        return READ_ONLY_TASK
    try:
        same = bool(named) and Path(named).resolve() == starter.resolve() and starter.read_bytes() == text.encode("utf-8")
    except OSError:
        same = False
    if not same or os.environ.get(BOARD_TASK_ENV) != "1":
        return NO_BOARD_STARTER
    return None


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
    # The file is Joyfillia's alone and is written whole each time: whatever the program added to it
    # by itself (a folder it was told to trust, a switch it turned) is gone again.
    tables = [_NO_APPS, _NO_SKILLS, *([_WINDOWS_LOCK] if _on_windows() else [])]
    if session_server(addon_folder).is_file():
        tables.append(_session_server_table(addon_folder))
    (folder / "config.toml").write_text("\n\n".join([_NEVER_ASKS, *tables]) + "\n", encoding="utf-8")
    report = migrate({}, codex_home=folder, discover_plugins=False, default_permission_profile=lock)
    if report.errors or not report.written:
        raise OSError("The settings of the plan's program could not be written.")
    return folder


SESSION_SERVER = "joyfillia"
"""The name of Joyfillia's small server for a Session on the plan in the program's settings (brief 026)."""
_SESSION_PASSED_ON = ["HERMES_HOME", "HERMES_SESSION_ID", BOARD_TASK_ENV]
"""What the program hands the small server from its own environment, by name: the Agent's folder and
the Session the engine started it for, and the board Task's flag. Nothing else."""


def session_server(addon_folder: Path) -> Path:
    """The small server for a Session on the plan, as the installer places it in the data folder: the
    same for every Agent's copy of the add-on, like `board_server`."""
    return board_server(addon_folder).with_name("plan_session_server.py")


def _session_server_entry(addon_folder: Path, command: str, pythonpath: str | None) -> dict:
    """The small server's settings for the program. It is started as the engine's own server is, by the
    engine's Python with the same `PYTHONPATH`, and the program waits for it (it answers in well under a
    second). It may offer `mission_plan` alone, which runs without asking: on a key that call is never
    asked either, and under `approval_policy = "never"` a call that would ask is refused."""
    return {
        "command": command,
        "args": ["-P", session_server(addon_folder).as_posix()],
        "env_vars": list(_SESSION_PASSED_ON),
        **({"env": {"PYTHONPATH": pythonpath}} if pythonpath else {}),
        "enabled_tools": ["mission_plan"],
        "required": True,
        "startup_timeout_sec": 10.0,
        "tool_timeout_sec": 120.0,
        "tools": {"mission_plan": {"approval_mode": "approve"}},
    }


def _session_server_table(addon_folder: Path) -> str:
    """`_session_server_entry` as the settings file's text, with the values the engine's writer gives its
    own server (`sys.executable`, `PYTHONPATH`)."""
    import sys

    entry = _session_server_entry(addon_folder, sys.executable, os.environ.get("PYTHONPATH") or None)
    text = json.dumps  # a JSON string is a TOML string
    lines = [
        "# Written by Joyfillia. Its own small server, so that a Boss on the plan can hand over its Plan (brief 026).",
        f"[mcp_servers.{SESSION_SERVER}]",
        f"command = {text(entry['command'])}",
        f"args = [{', '.join(text(word) for word in entry['args'])}]",
        f"env_vars = [{', '.join(text(name) for name in entry['env_vars'])}]",
        *([f"env = {{ PYTHONPATH = {text(entry['env']['PYTHONPATH'])} }}"] if "env" in entry else []),
        f"enabled_tools = [{', '.join(text(tool) for tool in entry['enabled_tools'])}]",
        "required = true",
        f"startup_timeout_sec = {entry['startup_timeout_sec']}",
        f"tool_timeout_sec = {entry['tool_timeout_sec']}",
        "",
        f"[mcp_servers.{SESSION_SERVER}.tools.mission_plan]",
        'approval_mode = "approve"',
    ]
    return "\n".join(lines)


def _session_server_as_written(addon_folder: Path, servers: dict) -> bool:
    """Whether the small server is absent, or there exactly as Joyfillia writes it beside the engine's,
    with its file still in the data folder: the program waits for it, and a file that is gone would stop
    every Session with the engine's own error instead of Joyfillia's words."""
    if SESSION_SERVER not in servers:
        return True
    if not session_server(addon_folder).is_file():
        return False
    engine = servers.get("hermes-tools") if isinstance(servers.get("hermes-tools"), dict) else {}
    command = engine.get("command")
    env = engine.get("env") if isinstance(engine.get("env"), dict) else {}
    return isinstance(command, str) and servers[SESSION_SERVER] == _session_server_entry(
        addon_folder, command, env.get("PYTHONPATH") or None
    )


_NEVER_ASKS = (
    "# Written by Joyfillia. The program never stops to ask: nobody could answer it from an Agent's turn,\n"
    "# and a question that is not answered is a refusal. What its lock forbids simply does not happen.\n"
    'approval_policy = "never"'
)
# Every switch of the program that brings the Agent something from outside its folder and the engine's
# own tools. `apps` is written first, by itself.
_SWITCHED_OFF = (
    "plugins",
    "remote_plugin",
    "plugin_sharing",
    "tool_suggest",
    "skill_mcp_dependency_install",
    "browser_use",
    "browser_use_external",
    "browser_use_full_cdp_access",
    "in_app_browser",
    "in_app_local_automation",
    "computer_use",
)
_NO_APPS = (
    "# Written by Joyfillia. The apps connected to the Owner's ChatGPT account (mail, code hosting, drives and\n"
    "# the rest) come with the sign-in. With them an Agent could send without being asked, so they are off.\n"
    "[features]\napps = false\n"
    "# The plugins of the account and of the Owner's own setup, and the program's ways to drive a browser or\n"
    "# the whole computer, come with the sign-in too. Each is a way out of the folder, so each is off.\n"
    + "\n".join(f"{switch} = false" for switch in _SWITCHED_OFF)
)
_NO_SKILLS = (
    "# Written by Joyfillia. The program would offer the Agent the skills kept in the Owner's own folders.\n"
    "# They are his, written for his own work, and no Agent is shown them.\n"
    "[skills]\ninclude_instructions = false\n\n[skills.bundled]\nenabled = false"
)
_WINDOWS_LOCK = (
    "# Written by Joyfillia. On Windows the program has no lock until it is told which one: without this,\n"
    "# every command is refused. This one needs no administrator.\n"
    '[windows]\nsandbox = "unelevated"'
)


def _on_windows() -> bool:
    return os.name == "nt"


NOT_SHUT_IN = (
    "I have not started. The settings that keep the plan's program in its folder are not as Joyfillia wrote them. "
    "Open AI accounts and put this Agent on your plan again, or give it a key."
)


def shut_in(addon_folder: Path) -> bool:
    """Whether the settings in Joyfillia's own folder still hold the program in: it asks nobody, it
    has a lock, the account's connected apps, its plugins and the Owner's own skills are off, and no connected app of anyone's was added
    beside the engine's own tools. Read before every turn on the plan: what is not there, or cannot
    be read, is not shut in."""
    import tomllib

    try:
        kept = tomllib.loads((own_folder(addon_folder) / "config.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    features = kept.get("features") if isinstance(kept.get("features"), dict) else {}
    servers = kept.get("mcp_servers") if isinstance(kept.get("mcp_servers"), dict) else {}
    windows = kept.get("windows") if isinstance(kept.get("windows"), dict) else {}
    skills = kept.get("skills") if isinstance(kept.get("skills"), dict) else {}
    return (
        kept.get("approval_policy") == "never"
        and kept.get("default_permissions") in (WORKS_IN_FOLDER, READS_ONLY)
        and features.get("apps") is False
        and all(features.get(switch) is False for switch in _SWITCHED_OFF)
        and skills.get("include_instructions") is False
        and set(servers) <= {"hermes-tools", SESSION_SERVER}
        and _session_server_as_written(addon_folder, servers)
        and not kept.get("plugins")
        and (not _on_windows() or windows.get("sandbox") in ("unelevated", "elevated"))
    )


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


def to_plan(settings: dict, *, model: str = MODEL, starter: str | None = None) -> dict | None:
    """Make the Agent think on the plan. Gives back the model it had on a key, to be kept for the
    way back; None when it was on the plan already or had no model. With `starter` (see
    `reads_only_starter`) the Agent's program is started with the lock that only reads."""
    before = settings.get("model") if isinstance(settings.get("model"), dict) else None
    was_on_plan = on_plan(settings)
    settings["model"] = {"provider": PROVIDER, "default": model, "openai_runtime": RUNTIME}
    if starter:
        settings["model"]["codex_bin"] = starter
    return None if was_on_plan or not before else dict(before)


def set_reads_only(settings: dict, starter: str | None) -> bool:
    """Give an Agent on the plan the lock that only reads (`starter`), or the Company's lock again
    (None). True when its settings changed; False for an Agent that is not on the plan."""
    if not on_plan(settings):
        return False
    model = dict(settings["model"])
    if (model.get("codex_bin") or None) == starter:
        return False
    if starter:
        model["codex_bin"] = starter
    else:
        model.pop("codex_bin", None)
    settings["model"] = model
    return True


def reads_only_starter(addon_folder: Path, *, which: Callable[[str], str | None] = shutil.which) -> str:
    """Write the small starter that starts the plan's program with the lock that only reads, and
    give its path. The lock in the settings is the whole Company's; the engine lets each Agent
    name the program it starts, so an Agent that only reads names this starter in its place. It
    adds one setting when the program is started to take turns, and nothing otherwise."""
    real = which(CODEX)
    if not real:
        raise OSError("The plan's program is not on this computer.")
    folder = addon_folder / "plans"
    folder.mkdir(parents=True, exist_ok=True)
    reads = f"-c default_permissions={READS_ONLY}"
    if _on_windows():
        starter = folder / "reads-only.cmd"
        text = f'@echo off\r\nif /I "%~1"=="app-server" ("{real}" %* {reads}) else ("{real}" %*)\r\n'
        starter.write_text(text, encoding="utf-8", newline="")
    else:
        starter = folder / "reads-only.sh"
        text = f'#!/bin/sh\nif [ "$1" = app-server ]; then exec "{real}" "$@" {reads}; else exec "{real}" "$@"; fi\n'
        starter.write_text(text, encoding="utf-8", newline="")
        starter.chmod(0o755)
    return str(starter)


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


# ── the models the plan offers ────────────────────────────────────────────────────────────────


def _asked_models(addon_folder: Path) -> list[dict]:
    """The program's own list for the plan that is signed in, in Joyfillia's own folder. It starts
    the program for a moment and starts no turn."""
    from agent.transports.codex_app_server import CodexAppServerClient

    with CodexAppServerClient(codex_home=str(own_folder(addon_folder))) as client:
        client.initialize(client_name="joyfillia")
        answer = client.request("model/list", {}, timeout=20)
    listed = answer.get("data") if isinstance(answer, dict) else None
    return [one for one in listed if isinstance(one, dict)] if isinstance(listed, list) else []


_MODELS: dict[str, tuple[float, list[dict]]] = {}
_MODELS_KEPT_S = 3600.0


def models(addon_folder: Path, *, asked: Callable[[Path], list[dict]] = _asked_models, fresh: bool = False) -> list[dict]:
    """The models the Owner's plan offers: `{"id", "name", "default"}`, the program's own order.
    Empty when the program cannot be asked. Asked at most once an hour."""
    key = str(addon_folder)
    kept = _MODELS.get(key)
    if not fresh and kept and time.monotonic() - kept[0] < _MODELS_KEPT_S:
        return kept[1]
    try:
        found = [
            {"id": str(one.get("id") or one.get("model") or ""), "name": str(one.get("displayName") or one.get("id") or ""),
             "default": one.get("isDefault") is True}
            for one in asked(addon_folder) if not one.get("hidden")
        ]
        found = [one for one in found if one["id"]]
    except Exception:
        found = []
    if found:
        _MODELS[key] = (time.monotonic(), found)
    return found


def default_model(addon_folder: Path, *, asked: Callable[[Path], list[dict]] = _asked_models) -> str:
    """The model the program itself starts on for this plan, else the first it offers, else `MODEL`."""
    found = models(addon_folder, asked=asked)
    return next((one["id"] for one in found if one["default"]), found[0]["id"] if found else MODEL)
