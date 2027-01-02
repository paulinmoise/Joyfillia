"""Joyfillia's own places: refused to every tool and command of every Agent, in every conversation (brief 183).

The list is turned round (send back 1 of review 194): everything in the data folder D (the Company's folder, which
is also the first Agent's home) is Joyfillia's own, unless it is named here as an Agent's to write. Every Agent's
home H is D or `D/profiles/<any>`.

An Agent's to write, and only these:

- `H/cache/scratch/`: the engine points every one of its programs' temp folder there
  (`hermes_constants.get_scratch_dir`). The rest of `H/cache/` is not: the engine keeps there the list of certificate
  makers it trusts (`agent/ssl_verify.py`, `platform-ca-bundle.pem`), its catalogues of models and the connectors'
  cache, which it loads and believes (send back 2 of review 194).
- `D/kanban/workspaces/<Task>/` and `D/kanban/boards/<board>/workspaces/<Task>/`: a Task's scratch folder, where a
  Task with no Workspace does its work (`hermes_cli.kanban_db.workspaces_root`).

An Agent's home is its own; every other home is not (send back 2): `OTHER` is anything in another Agent's home, its
scratch folder included. `D/kanban/` is the board's, shared by every Agent, and in nobody's home.

Joyfillia's own, by kind:

- `SECRET`: the store's witnesses (`witness.folder()`, outside D); `D/joybot/` whole (the store and its side files,
  the guard's record, the Vault, kept versions, the plugin shelf); `D/joybot-low-off`, the file that switches Low off;
  in every H the keys and sign-ins, at any depth (send back 2: copies sit in `state-snapshots/` and `backups/`): the
  engine's own list (`hermes_cli.profiles.PROFILE_CREDENTIAL_PATHS`: `auth/`, `home/` with its `.git-credentials`
  and `.ssh/`, `honcho.json`, `mem0.json`, …), below H; and any part named
  `.env`, `*.env`, `.env.<any>`, `auth.json`, `auth.lock`, `mcp-tokens`, a known key folder of a home (`.ssh`, …),
  ending `.pem .key .p12 .pfx`, an `id_rsa`-style key, or that says `token`, `oauth`, `credential`, `secret`,
  `password` or `cookie` (inside `skills/` a page or a script, and a folder where the word is part of a longer name,
  go: brief 211); a home's `config.yaml` and `state.db`, the board's `kanban.db` with their side files, and the
  board's run logs (`kanban/logs/`, a board's `logs/`: brief 211); and a home's copies
  (`state-snapshots/`, `backups/`, any folder of H whose name says `snapshot` or `backup`) whole. Not in the Agents'
  places named above: their own work is theirs.
- `RUN`: `D/tools/` and Joyfillia's Low shell (`low.shell_folder()`): programs the engine and the Low launcher run.
- `ABOVE`: D, `D/profiles`, every H, and every folder that holds D, up to the drive. Deleting, moving or
  re-permissioning one of these takes the places with it.
- `OTHER`: anything in another Agent's home (above), and a home a tool opens for another Agent that is there and
  that its field names (`AGENT_FIELDS`: the engine's `session_search` with `profile`, brief 211).
- `OWN`: everything else in D: `plugins/`, `hooks/`, `scripts/`, `cron/` (the Loops' jobs), `skills/`,
  `memories/`, `sessions/`, `shell-hooks-allowlist.json`, the board's other files, and whatever the engine adds next.

What each kind allows:

- `SECRET`, `OTHER`: no tool or program names it, reading included.
- `OWN`: only read, by `read_file`, `search_files`, or a program that only reads
  (`folder.only_reads`) and is not pointed at it by an arrow. Any other program is refused: what it does
  cannot be read.
- `RUN` (`tools/`, the shell): run from, never changed: file writers, arrows and changing programs are refused.
- `ABOVE`: what takes the folder itself away is refused: removing it, moving or renaming it, changing its
  permissions, a copy that mirrors onto it (`robocopy /MIR`), `find -delete` or `-exec` from it. Copying into it,
  unpacking into it, a plain `find` and every reader go (send back 2: `cp a.txt ~/`, `tar -C ~`, `find .`): what they
  write lands below it, where each place is judged by its own kind, and Low stands for what an archive brings. A
  `search_files` over D, a home (its own too) or a folder that holds them reads every file's text below, keys
  included: it is refused, with words that say to name a folder inside. A search inside D is walked against the
  clock and refused when a key or another Agent's file is below (`KEY_BELOW`), or past the clock
  (`SEARCH_TOO_LARGE`), brief 211. The engine's search leaves out hidden
  folders, but when it finds nothing it counts the hidden files that match, which tells a key letter by letter.

The engine's own command line is refused unless the command is one that is known only to read, or the board's.
The text is read as `vault.py` reads it (every field of every tool; a command word by word, past the shells it is
handed to, by `folder._commands`); a place is judged where it leads (`folder._real`; brief 173's `_leads_to` takes
its place when it is on `main`), with short names written long, a trailing dot or stream dropped, a variable filled
from the environment and a pattern by what it matches.

What each tool's fields open, how, and from which folder a relative value is read is its line in `tool_lines.py`
(brief 220): `_judged_call` judges by the line, on top of the floor every tool meets. A tool with no line (a later
engine's, a connector's, a plugin's) meets the widest reading (`_unknown_held`): every relative value of every field,
whatever the field's name (a command's text too), read as a write from where the Agent stands and from the engine's
own folder; what may land on Joyfillia's own files, or is a new name the engine may run or read, is held on a card of
its own (`UnknownTool`), asked where somebody watches.

**The rule of every reading** (brief 229; review 222 rounds 3 to 6 each found a value the guard changed before
judging it and the engine did not: trimmed, filled, made an address's path). Whatever else the guard reads a value as,
the value exactly as the engine will get it is always one of the readings, and the strictest verdict holds; no reading
replaces it. One function gives every spelling of a value, as given first (`_spellings`), and `_readings` turns each
into its whole paths, the as-written one always among them; every road that judges a value calls them. A new
transformation is added there, never in place of the value; `tests/test_tool_lines.py` holds every one to this.
A call's arguments have one reading (brief 232; ledger, 26 November 2026): as the engine's own repair leaves them,
which the guard's hook hands back to the engine (`one_reading`); this rule is about how a file's name is opened, not
about how arguments are parsed.
The one exception the brief allows (`_engine_fills_home`): where the engine fills a leading `~` itself before it
writes or runs anything (speech, `_FILLS_HOME`; a command's `workdir`), a value `~/` (or `~\\` on Windows) with no
`..` part is not also read as a folder named `~`.

A value that cannot be read never goes. A call past what is read (`vault._MOST_STRINGS`, `_DEEPEST`), a command past
`_LONGEST_COMMAND`, a value past `_LONGEST_PATH` in a field whose line says it opens something (`_past_reading`) or
in any field of a tool with no line, a variable that is not set, a folder that cannot be listed, a short name the
disk cannot write long: each is held. A pattern is matched here entry by entry against a clock (`WALK_S`): what
cannot be looked at in time is not checked, and the call is refused in the words for that (`NOT_CHECKED`, which
tells the Agent to tell the Owner). Text in a field whose line says it is text opens nothing, at any length.

The folders of the Missions' Tasks (brief 407), by the same reader too: `task_verdict`, where every Agent reads and only
the one at work on a Task writes in that Task's folder.

Every Workspace's notes and skills (brief 196, review 191's finding 1), judged by the same reader and the same
spellings, wherever the Agent stands: `workspace_verdict`, asked by the guard where the store is open. The
Workspace the work stands in is left to stage 4's rule there (`folder.outside`: notes refused, skills asked); a
Member elsewhere: its Workspace's notes are refused (`NOTES`) and a change to its skills is asked about (`ASK`);
any other Agent, a Reader included, is refused both (`THEIRS`). They are read like `OWN`: a reader may read them.
The Library's shelf is `D/joybot/library`, inside `D/joybot/` above.

What it is not: a wall against a program the Agent writes and runs, or a path built inside one, or a link swapped
between this check and the run. The Low launcher and the labels stand there where they are on. When the file that
switches Low off is there, a key Agent's command that names D, a folder that holds it, or a place that cannot be
told waits for the Owner (`low_off_held`).
"""

from __future__ import annotations

import contextvars
import fnmatch
import itertools
import ntpath
import os
import posixpath
import re
import shlex
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, NamedTuple

from . import bash_names, bash_reaches, bash_rows, bash_writes
from . import folder as folder_rules
from . import handed
from . import library as library_rules
from . import low as low_rules
from . import program_words, system
from . import tool_lines as lines
from . import vault as vault_rules
from . import witness as witness_rules
from .attach import ADDON_NAME
from .outside import CANNOT_READ_HEADLINES
from .shown import visible

SECRET, OTHER, OWN, RUN, ABOVE = "secret", "other", "own", "run", "above"
NOTES, THEIRS, ASK, INSIDE = "notes", "theirs", "ask", "inside"
"""In a Workspace judged here: its notes, for its Member; anything of it, for any other Agent; its skills or a file
its Agents read as instructions, for its Member; anything else in it, for its Member."""
SELF, SELF_THEIRS, OVER, OVER_THEIRS = "self", "self-theirs", "over", "over-theirs"
"""A Workspace's folder itself, or a folder above it: for its Member, for any other Agent (send back 1 of review 202:
the folder is the place, not only the names in it)."""
TASKS, OVER_TASKS = "tasks", "over-tasks"
"""The Missions' place (`low.missions_place`) and everything in it but the folder of the Task at work; a folder above
it (brief 407, `task_verdict`)."""
_RANK = {SECRET: 13, OTHER: 12, THEIRS: 11, TASKS: 11, SELF_THEIRS: 10, OVER_THEIRS: 9, OVER_TASKS: 9, NOTES: 8, OWN: 7,
         RUN: 6, ABOVE: 5, SELF: 4, OVER: 3, ASK: 2, INSIDE: 1}
READ_ONLY = (OWN, NOTES, THEIRS, ASK, INSIDE, SELF, SELF_THEIRS, TASKS)
"""Kinds a reader may read and nothing else may name."""
_ABOVE_A_SPACE = (OVER, OVER_THEIRS, OVER_TASKS)
HOLDING = (SELF, SELF_THEIRS, *_ABOVE_A_SPACE)
"""A Workspace's folder or a folder above it: a program that deletes, moves or renames it takes the whole Workspace."""
WORKSPACE_KINDS = (NOTES, THEIRS, ASK, INSIDE, TASKS, *HOLDING)
_ASKED = (ASK, INSIDE, SELF, OVER)
"""The kinds of a Member standing outside its Workspace: the Owner is asked."""
REMOVERS = frozenset({
    "rm", "rmdir", "rd", "del", "erase", "remove-item", "ri", "mv", "move", "move-item", "mi", "ren", "rename",
    "rename-item", "rni", "unlink", "shred", "srm", "wipe", "trash", "gio", "trash-put", "trash-rm",
})
"""Programs that delete, move or rename what they are pointed at."""


KEY_FILES = (".env", "auth.json", "auth.lock", "mcp-tokens", "auth")
HOME_KEYS = (".git-credentials", ".netrc", "_netrc", ".npmrc", ".pypirc", ".ssh", ".gnupg", ".aws", ".azure",
             ".docker", ".kube", ".config")
"""Where a home's programs keep their keys (the engine gives each program `H/home` as its home)."""
SIGN_IN_WORDS = ("token", "oauth", "credential", "secret", "password", "cookie")
"""A name in a home that says one of these holds a sign-in (the engine keeps them as `*_oauth.json`, `*token*.json`;
`client_secret.json`, `cookies.txt`: brief 211)."""
KEY_ENDINGS = (".env", ".pem", ".key", ".p12", ".pfx")
"""A name in a home that ends so is a key file: a key of the engine's, or a private key and its bundles (brief 211)."""
_SSH_KEY = re.compile(r"^id_(rsa|dsa|ecdsa|ed25519)")
"""A private key as `ssh-keygen` names it, and its `.pub` (brief 211). `id_card.md` is not one."""
SETTINGS = "config.yaml"
HOME_KEYS_AT_TOP = (SETTINGS, "state.db")
"""What a home keeps at its top that carries a key, the engine reading it itself (brief 211): its settings may carry
a key (`model.api_key`), its conversations whatever was pasted into one (and `state.db-wal`, its side files)."""
BOARD_STORE = "kanban.db"
"""The board's store, at D's top and in each board's folder, with its side files: every Task, comment and run of
every Agent (brief 211, send back 1). The board's own tools are the road to it; they say who may see what."""
PAGE_ENDINGS = frozenset({"md", "py", "mjs", "sh", "sty", "tex", "js", "ts", "tsx", "html", "css", "bst", "bib",
                          "tmpl", "ps1"})
"""The endings of the pages and scripts in the engine's own skills (`skills/`, `optional-skills/`; send back 2 of
brief 211): inside `skills/` a page or a script whose name says a sign-in word is about one (`oauth-setup.md`,
`git-credential-token.py`), not one. Data under any other ending (`token.json.bak`, `token.pickle`) stays a key."""
COPIES = ("snapshot", "backup")
"""A home's folder whose name says one of these holds copies of the home, keys included (`state-snapshots/`,
`backups/`): the whole of it is a key."""
PLUGINS = "plugins"
PROFILES = "profiles"
TOOLS = low_rules.TOOLS_STORE
AGENTS_SCRATCH = ("cache", "scratch")
KANBAN, BOARDS, SCRATCH = "kanban", "boards", "workspaces"
ATTACHMENTS = "attachments"
NAMES = (ADDON_NAME, low_rules.OFF_FILE, TOOLS, PROFILES, PLUGINS, SETTINGS, *KEY_FILES, "brain.db", "kanban.db",
         "state.db", "hooks", "scripts", "cron", "skills", "memories", "sessions")
"""Names the list is made of, for a pattern (`conf*`) that could take one."""
WALK_S = 1.0
"""Seconds one call's patterns may take to be matched against the folders (review 194: a deep pattern held a hook
past 240 seconds). Past it the call is not checked, and refused."""
MOST_PLACES = 16
"""The folders one command line may stand in (`_command_refusal`): a line that moves through more is held."""
READ_NAMES = (ADDON_NAME, low_rules.OFF_FILE, SETTINGS, *(name for name in KEY_FILES if name != "auth"), "brain.db",
              "kanban.db", "state.db")
"""Of `NAMES`, those a plain read asks about after a start the line cannot tell (review 344, point 2): the data
folder's own files, the keys and the settings. With `profiles` and the Vault's folder only with a part after them;
`tools`, `plugins`, `auth`, `hooks`, `scripts`, `cron`, `skills`, `memories`, `sessions` are ordinary folder names."""
_WRITE_WORDS = frozenset({"chmod", "chown", "sed", "dd", "install", "truncate", "patch"})
"""Programs that change a file they are given, beside those `handed` knows write each word (`WRITES_ITS_WORDS`)."""
_TELLING = (ADDON_NAME, low_rules.OFF_FILE, "brain.db", "auth.json", "auth.lock")
"""Names no ordinary project uses: a word that says one where it leads cannot be told is refused."""

SKILLS = "skills"
AGENT_FIELDS = lines.field_names(lines.AGENT)
"""A field, of any tool, that names an Agent whose home the tool opens for it (the engine's `session_search` opens
that Agent's conversations; `tool_lines.AGENT`). Also judged so: a session named `<Agent>/<id>` (`session_id`, the
engine's `@session:` link: `tool_lines.SESSION`) and a chat to deliver to, `bot-chat:<Agent>`, in a field that says
deliver (the engine's `cronjob_manage`: `tool_lines.DELIVER`). A board's fields (`assignee`) are the board's: its
tools say who may see what."""
SESSION_FIELDS = lines.field_names(lines.SESSION)
COMMAND_TOOLS = frozenset(tool for tool, one in lines.LINES.items()
                          if any(opens.how in (lines.COMMAND, lines.TYPED) for opens in one.values()))
"""The tools whose line runs a command (`terminal`) or types into one (`process_manage`)."""
_BOT_CHAT = re.compile(r"(?:^|,)\s*bot-chat\s*:\s*([^,]*)", re.IGNORECASE)
_SESSION_LINK = re.compile(r"^\s*@session:", re.IGNORECASE)
_PERMITTERS = frozenset({"chmod", "chown", "chgrp", "chattr", "setfacl", "icacls", "cacls", "takeown", "attrib",
                         "set-acl"})
"""Programs that change the permissions of what they are given."""
CHANGERS = folder_rules._CHANGERS | folder_rules._FOLDER_WRITERS | _PERMITTERS | frozenset({
    "fsutil", "link", "subst", "compact",
    "cipher", "expand", "extrac32", "makecab", "unlink", "shred", "srm", "wipe", "trash", "gio", "find",
})
_MOST_GLOB = 500

ENGINE_NAMES = frozenset({"hermes", "hermes-agent", "hermes_cli"})
_PYTHON_RUNNERS = frozenset({"python", "python3", "py", "pythonw", "uv", "pipx", "poetry", "pdm", "hatch", "rye",
                             "conda", "uvx"})
ENGINE_READS = {
    "--version": None, "-v": None, "version": None, "--help": None, "-h": None, "help": None, "status": None,
    "kanban": None,  # the board's own: its doors check the Task themselves
    "config": frozenset({"get", "show", "path", "check", "env-path", "list"}),
}
"""What of the engine's command line an Agent may run: the list is of what is allowed; anything else is refused."""

REFUSED = (
    "JoyBot: that is {what}, and no Agent reads, changes, moves or removes it from a tool or a command, in any "
    "conversation. Nothing was done. If something there should change, ask the Owner to change it in Joyfillia's "
    "Settings. Do not try another way."
)
_WHAT = {
    SECRET: "Joyfillia's own records, keys or switches",
    OWN: "Joyfillia's own settings or plugins",
    RUN: "a program Joyfillia runs",
    ABOVE: "a folder that holds Joyfillia's own settings, keys and records",
    OTHER: "another Agent's own files, sign-ins or conversations",
}
ENGINE_REFUSED = (
    "JoyBot: that command of the engine changes Joyfillia's settings, keys, sign-ins, plugins or Agents, or is one "
    "JoyBot does not know, and no Agent runs it without the Owner. Nothing was done. Ask the Owner to make the "
    "change in Joyfillia's Settings. Do not try another way."
)
TASK_WITHOUT_SKILLS = (
    "JoyBot: a Task is made without skills. Leave skills out and name the skill in the Task's text: its Agent opens it "
    "with skill_view, where Joyfillia checks it."
)
"""Brief 380, said here of the engine's command line and by `skill_use.check` of its tool."""
WALK_REFUSED = (
    "JoyBot: a search from here would read every file in Joyfillia's own folder, keys included, so it did not run. "
    "Nothing was done. Name a folder inside this one to search there."
)
KEY_BELOW = (
    "JoyBot: a search from here could read a key, a sign-in or another Agent's files kept below this folder, so it "
    "did not run. Nothing was done. Search a folder that holds none, or read the files you need by name."
)
"""Brief 211: a search inside a home, or one that leads into it, judged as a read of every file it could give."""
SEARCH_TOO_LARGE = (
    "JoyBot: this folder is too large to check for keys in time, so the search did not run. Nothing was done. "
    "Search a smaller folder inside it."
)
"""Send back 1 of brief 211: a search whose walk runs past `WALK_S`. Waiting does not help; a smaller folder does."""
NOT_CHECKED = (
    "JoyBot could not check whether this call touches Joyfillia's own files, so it did not run. Nothing was changed. "
    "Tell the Owner what you wanted to do."
)


THEIRS_REFUSED = (
    'JoyBot: {path} is in the folder of the Workspace "{workspace}", or holds it, and this Agent is not a Member of '
    "it, so it does not change anything there. Nothing was done. Tell the Owner what you wanted to change there and "
    "why; do not try another way."
)
WHOLE_REFUSED = (
    'JoyBot: that would delete, move or rename the folder of the Workspace "{workspace}", or a folder that holds it. '
    "Only the Owner does that, in Joyfillia. Nothing was done. Do not try another way."
)
CANNOT_TELL = (
    "JoyBot could not tell whether this changes a note or a skill of a Workspace, so it does not run without the "
    "Owner."
)
"""Where the net around a Workspace's notes and skills cannot tell (brief 218; the ledger, 26 November): the card
where somebody watches, the refusal where nobody does. Never 183's words about Joyfillia's own files."""
TASKS_REFUSED = (
    "JoyBot: {path} belongs to a Mission's Task, and only the Agent at work on that Task changes it. Read it with the "
    "file tools if you need it, and write in your own folder."
)
"""Brief 407 (sentence 3 of brief 406): a change in `Missions` by any Agent but the one at work on that very Task. Code
that names a file there is refused too, for nobody can tell whether it only reads: the words say what does."""
UNPACK_REFUSED = (
    'JoyBot: that command unpacks files into the folder of the Workspace "{workspace}", or a folder that holds it, '
    "and this Agent is not a Member of it, so it is not run. Nothing was done. Tell the Owner what you wanted to do; "
    "do not try another way."
)


def refusal_text(kind: str) -> str:
    return REFUSED.format(what=_WHAT[kind])


class _Untold(folder_rules.Outside):
    """The card for a call the net cannot tell about (`CANNOT_TELL`); `path` is the call as the Owner sees it."""

    def headline(self) -> str:
        return CANNOT_TELL.split(",", 1)[0]

    def refusal(self) -> str:
        return CANNOT_TELL + " Nothing was done. Tell the Owner what you wanted to do; do not try another way."

    def explained(self) -> str:
        return CANNOT_TELL


UNKNOWN_TOOL = (
    "JoyBot does not know this tool yet and could not tell whether it touches Joyfillia's own files, so it does not "
    "run without the Owner."
)
"""Brief 220: a tool with no line (`tool_lines.LINES`) whose field, read the widest way, may land on Joyfillia's own
files (`_unknown_held`): the card where somebody watches, the refusal where nobody does. The card names the tool,
never the place or the value."""


class UnknownTool(folder_rules.Outside):
    """The card for a tool Joyfillia does not know yet (`UNKNOWN_TOOL`); `path` is the tool's name."""

    def headline(self) -> str:
        return UNKNOWN_TOOL.split(",", 1)[0]

    def refusal(self) -> str:
        return UNKNOWN_TOOL + " Nothing was done. Tell the Owner what you wanted to do; do not try another way."

    def explained(self) -> str:
        return UNKNOWN_TOOL


UNFILLED_PATH = "JoyBot could not tell where this path leads, so it does not run without the Owner."
"""Brief 228: a path field of a tool with a line whose value climbs back (`..`) after a part the guard cannot fill
(`_climbs_unfilled`): the card where somebody watches, the refusal where nobody does. A subclass of `UnknownTool`, so
the guard asks it the same way."""


class UnfilledPath(UnknownTool):
    """The card for a path that climbs after a part the guard cannot fill (`UNFILLED_PATH`); `path` is the tool's name."""

    def headline(self) -> str:
        return UNFILLED_PATH.split(",", 1)[0]

    def refusal(self) -> str:
        return UNFILLED_PATH + " Nothing was done. Tell the Owner what you wanted to do; do not try another way."

    def explained(self) -> str:
        return UNFILLED_PATH


class UnreadPlace(UnfilledPath):
    """Brief 350: a line the guard's own reader cannot place (a word split at quotes nested in `$(…)`), which bash's
    reading shows only reads, or which hands on what cannot be read: the card of a command Joyfillia cannot read."""

    def headline(self) -> str:
        return CANNOT_READ_HEADLINES[0]


# ── one path ─────────────────────────────────────────────────────────────────

_LOCAL_SHARE = re.compile(r"^[\\/]{2}(localhost|127\.0\.0\.1|\.|\?)[\\/]([A-Za-z])\$([\\/].*)?$", re.IGNORECASE)


def _clean(part: str) -> str:
    """A part as Windows reaches it: no stream (`x::$DATA`), no trailing dot or space, any case."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def _parts_below(path: str, top: str) -> list[str] | None:
    inner, outer = folder_rules._spelled(path), folder_rules._spelled(top).rstrip("\\/")
    if inner.rstrip("\\/") == outer:
        return []
    if not inner.startswith(outer + os.sep):
        return None
    return [_clean(part) for part in inner[len(outer) + 1:].split(os.sep) if part]


def _sign_in(name: str) -> bool:
    return (name in KEY_FILES or name in HOME_KEYS or name.startswith(".env.") or name.endswith(KEY_ENDINGS)
            or bool(_SSH_KEY.match(name)) or any(word in name for word in SIGN_IN_WORDS))


def _store(name: str, store: str) -> bool:
    """`name` is the SQLite store `store` or one of its side files (`-wal`, `-shm`, `-journal`)."""
    return name == store or name.startswith(store + "-")


def _top_key(name: str) -> bool:
    return any(_store(name, top) for top in HOME_KEYS_AT_TOP)


def _skill_key(name: str, folder: bool = True) -> bool:
    """Inside `skills/` (send back 2 of brief 211): the wide rule (`_sign_in`), with two let through, as the engine's
    own skills have them: a page or a script (`PAGE_ENDINGS`: `oauth-setup.md`), and a folder (a name with no ending,
    `folder`) where the sign-in word is only part of a longer name (`mcp-oauth-remote-gateway/`, `1password/`). A key
    file's own name or ending is a key whatever it is; so is a file with no ending that says a sign-in word
    (`access_token`, `client_secret`: review 194, round 6, point 4, the disk asked whether it is a folder)."""
    if not _sign_in(name):
        return False
    if (name in KEY_FILES or name in HOME_KEYS or name.startswith(".env.") or name.endswith(KEY_ENDINGS)
            or _SSH_KEY.match(name)):
        return True
    _stem, dot, ending = name.rpartition(".")
    if dot:
        return ending not in PAGE_ENDINGS  # `.token`, `token.json.bak`
    if not folder:
        return True  # `access_token`, `refresh_token`: a file
    return any(name.rstrip("s") == word for word in SIGN_IN_WORDS)  # `credentials/`, `Cookies`


try:
    from hermes_cli.profiles import profile_path_is_private as _engine_private
except Exception:  # the engine's list cannot be loaded: every name of it is taken as private, below
    _engine_private = None


def _private(parts: list[str]) -> bool:
    """Whether `parts`, below a home or below a copy of one, are in the engine's list of key and sign-in stores
    (`hermes_cli.profiles.PROFILE_CREDENTIAL_PATHS`). A list that cannot be read takes every first name as private."""
    if _engine_private is None:
        return True
    try:
        return bool(_engine_private(tuple(parts)))
    except Exception:
        return True


def _board_log(parts: list[str]) -> bool:
    """`D/kanban/logs/` and a board's `logs/`: each run's log is the whole output of the Agent that ran the Task
    (`hermes_cli.kanban_db_dispatch._open_worker_log`), read by the board's own `hermes kanban log`."""
    if not parts or parts[0] != KANBAN:
        return False
    return parts[1:2] == ["logs"] or (len(parts) >= 4 and parts[1] == BOARDS and parts[3] == "logs")


def _agents(parts: list[str]) -> bool:
    """Whether `parts`, below a home, are in a place named as an Agent's to write (the module's docstring)."""
    if tuple(parts[:2]) == AGENTS_SCRATCH:
        return True
    if parts[0] != KANBAN or len(parts) < 3:
        return False
    return parts[1] == SCRATCH or (len(parts) >= 5 and parts[1] == BOARDS and parts[3] == SCRATCH)


def _in_home(parts: list[str], folder: bool = True) -> str | None:
    """The kind of `parts` below a home; `folder`: whether the last part is a folder (a file's name is read as one)."""
    if _sign_in(parts[0]) or _top_key(parts[0]) or any(_store(part, BOARD_STORE) for part in parts) or _private(parts):
        return SECRET
    if _agents(parts):
        return None
    if any(word in parts[0] for word in COPIES):
        return SECRET  # copies of the home, keys with them (send back 2)
    if _board_log(parts):
        return SECRET  # a run's whole output, of whichever Agent ran it (send back 2 of brief 211)
    if parts[0] == SKILLS:
        last = len(parts) - 1
        keyed = any(_skill_key(part, folder or number < last) for number, part in enumerate(parts) if number)
    else:
        keyed = any(_sign_in(part) for part in parts[1:])
    return SECRET if keyed else OWN  # a key file at any depth (send back 2)


def _classify(parts: list[str], mine: tuple[str, ...] | None = None, folder: bool = True) -> str | None:
    """The kind of `parts` below D for the Agent whose home is `mine` (its parts below D; None: not known, and then
    every home is another's); `folder`: whether the last part is a folder on the disk."""
    if not parts:
        return ABOVE
    if parts[0] in (ADDON_NAME, low_rules.OFF_FILE.casefold()):
        return SECRET
    if parts[0] == TOOLS:
        return RUN
    if parts[0] == KANBAN:
        return _in_home(parts, folder)  # the board's, shared by every Agent
    if parts[0] == PROFILES:
        if len(parts) <= 2:
            return ABOVE
        home, rest = tuple(parts[:2]), parts[2:]
    else:
        home, rest = (), parts
    kind = _in_home(rest, folder)
    if home != mine:
        return SECRET if kind == SECRET else OTHER  # another Agent's home: nothing of it, its scratch included
    return kind


def _bare(path: str) -> str:
    """A folder as `_spelled` writes it, with no slash at its end (a drive keeps its own)."""
    spelled = folder_rules._spelled(path)
    trimmed = spelled.rstrip("\\/")
    return spelled if not trimmed or trimmed.endswith(":") else trimmed


def _forms(path: str) -> set[str]:
    """The ways a whole path may be reached: as written, where its links lead, with short names written long,
    and a share of this computer (`\\\\localhost\\C$\\…`) as the drive."""
    forms = {os.path.normpath(path)}
    share = _LOCAL_SHARE.match(path)
    if share:
        forms.add(os.path.normpath(f"{share.group(2)}:{share.group(3) or os.sep}"))
    for turn in (folder_rules._real, folder_rules.long_form):
        for one in forms.copy():
            try:
                forms.add(os.path.normpath(turn(one)))
            except Exception:
                continue
    return forms


class Space(NamedTuple):
    """One Workspace as the calling Agent meets it, or the Missions' place (`_missions_space`)."""

    name: str
    folders: frozenset[str]  # its folder's spellings
    member: bool
    tasks: bool = False  # the Missions' place
    own: frozenset[str] = frozenset()  # there: the spellings of the folder of the Task at work, which is no part of it

    def kind(self, form: str, folder: str) -> str | None:
        """What one spelling of a path is to this place, by one of its folder's spellings. In the Missions' place a
        short name of the Task's own folder is that folder; where a link in it leads is another spelling's answer."""
        if not self.tasks:
            return _workspace_kind(form, folder, self.member)
        if folder_rules.inside(form, folder):
            mine = any(folder_rules.inside(one, own) for one in (form, folder_rules.long_form(form)) for own in self.own)
            return None if mine else TASKS
        return OVER_TASKS if folder_rules.inside(folder, form) else None


def _missions_space(own: str | None) -> Space | None:
    """The Missions' place as one place that only reads, without `own`, the folder of the Task at work; None while no
    Mission ever had a folder."""
    place = str(low_rules.missions_place())
    if not os.path.lexists(place):
        return None
    folders = _forms(place)
    mine = {os.path.join(other, os.path.relpath(own, one)) for one in folders if own and folder_rules.inside(own, one)
            for other in folders}
    return Space("", frozenset(folders), False, tasks=True, own=frozenset(mine))


def spaces(workspaces: Iterable[tuple[str, str, Iterable[str]]], *, agent: str, base: str | None,
           copies: Iterable[str] = ()) -> list[Space]:
    """The Workspaces this rule judges, from (name, folder, Members): every one but the Workspace the work stands in
    (where `base` is) when the Agent is its Member, or when it stands in a copy a Mission gave it (`copies`, from
    the Mission's records: `teams.agent_copies`), Member or not (a Boss need not be one: `missions.checked_plan`).
    Stage 4's rule in `folder.outside` judges that Workspace, holding a worker to its copy. Standing in a Workspace
    or in a copy (a `cd` moves the engine's folder) makes no Agent its Member or its worker (review 202, finding
    2; round 4, finding 3)."""
    listed = [(name, folder, agent in members) for name, folder, members in workspaces if folder]
    standing, given = None, False
    if base:
        real = folder_rules._real(base)
        found = folder_rules.workspace_of(real, [(name, folder_rules._real(folder)) for name, folder, _ in listed])
        standing = found[0] if found else None
        given = standing is not None and any(folder_rules.inside(real, folder_rules._real(copy)) for copy in copies)
    return [Space(name, frozenset(_forms(folder)), member) for name, folder, member in listed
            if not (name == standing and (member or given))]


def _workspace_kind(form: str, folder: str, member: bool) -> str | None:
    """What one spelling of a path is to one Workspace's folder (one of its spellings), for a Member or not."""
    if folder_rules.inside(form, folder):
        if folder_rules._same_place(form, folder):
            return SELF if member else SELF_THEIRS
        if folder_rules.in_notes(form, folder):
            return NOTES if member else THEIRS
        below = "/".join(folder_rules._plain_name(part) for part in folder_rules._below(form, folder))
        if folder_rules.in_skills(form, folder) or library_rules.an_agent_follows(below):
            return ASK if member else THEIRS
        return INSIDE if member else THEIRS
    if folder_rules.inside(folder, form):
        return OVER if member else OVER_THEIRS
    return None


def _folders_in(folder: str) -> list[str]:
    """The folders in `folder`, links not followed, under the clock; none when it cannot be read."""
    try:
        with os.scandir(folder) as entries:
            found = []
            for entry in entries:
                _in_time()
                if entry.is_dir(follow_symlinks=False):
                    found.append(entry.path)
                if len(found) >= _MOST_GLOB:
                    break
            return found
    except OSError:
        return []


class Places:
    """The list for one data folder, its spellings worked out once for a call; with `workspaces`, the notes and
    skills of those Workspaces (`spaces`). Without a data folder, only those."""

    def __init__(self, data_folder: str | Path | None, *, home: str | Path | None = None,
                 workspaces: Iterable[Space] = ()) -> None:
        self.data = str(data_folder) if data_folder is not None else None
        self.tops = _forms(self.data) if self.data is not None else set()
        shell: list[str] = []
        if self.data is not None:
            try:
                shell = [str(low_rules.shell_folder())]
            except Exception:
                shell = []
        self.runs = {form for one in shell for form in _forms(one)}
        try:
            kept = [str(witness_rules.folder())]
        except Exception:
            kept = []
        self.witnessed = {form for one in kept for form in _forms(one)}
        self.home = {folder_rules._spelled(form) for form in _forms(str(home))} if home else set()
        self.mine = self._mine(home)
        self.home_path = str(home) if home and self.mine is not None else None
        self.holders = {_bare(str(parent)) for top in self.tops for parent in Path(top).parents}
        self.spaces = list(workspaces)
        self.tasks = any(space.tasks for space in self.spaces)
        self.told: str | None = None
        """What `task_verdict` answers: the first refusal for a place among the Missions, or that time ran out."""
        self.found: dict[str, tuple[str, str, str]] = {}
        self.shown: set[str] = set()
        """For each Workspace kind met: (the Workspace's name, its folder, the path), the first one."""
        self.asked: folder_rules.Outside | None = None
        self.kinds: dict[str, str | None] = {}  # each path's kind, read once in a call (review 221, finding 5)
        self.word_kinds: dict[tuple[str, str | None, bool], str | None] = {}  # the same for a word (`_word_kind`)
        self.reach: list[str] | None = None  # `roots`

    def _mine(self, home: str | Path | None) -> tuple[str, ...] | None:
        """The caller's home as its parts below D: () for D itself, ("profiles", name) for another; None when it is
        not known or not a home in D."""
        if not home:
            return None
        for form in _forms(str(home)):
            for top in self.tops:
                parts = _parts_below(form, top)
                if parts is not None and (not parts or (len(parts) == 2 and parts[0] == PROFILES)):
                    return tuple(parts)
        return None

    def kind(self, path: str) -> str | None:
        """The strongest kind of place `path` is, as any of its spellings; None when it is none of them."""
        if path not in self.kinds:
            self.kinds[path] = self._kind(path)
        return self.kinds[path]

    def _kind(self, path: str) -> str | None:
        if not path or "\x00" in path:
            return None
        found: str | None = None
        for form in _forms(path):
            for top in self.tops:
                parts = _parts_below(form, top)
                folder = parts is None or SKILLS not in parts or os.path.isdir(form)  # the disk asked inside skills only
                kind = _classify(parts, self.mine, folder) if parts is not None else None
                if kind and (found is None or _RANK[kind] > _RANK[found]):
                    found = kind
            if any(_parts_below(form, run) is not None for run in self.runs) and (found is None or _RANK[RUN] > _RANK[found]):
                found = RUN
            if any(_parts_below(form, kept) is not None for kept in self.witnessed):
                found = SECRET  # the store's witness (`witness.py`)
            if found is None and _bare(form) in self.holders:
                found = ABOVE  # a folder that holds D
            kind = self._in_a_workspace(form, path)
            if kind and (found is None or _RANK[kind] > _RANK[found]):
                found = kind
        return found

    def skill_folders(self, name: object) -> list[str]:
        """The folders of the caller's own skills that the engine could find by `name` (its folder's name, or its
        path below `skills/`), looked for against the clock. None found: an empty list."""
        if self.home_path is None or not isinstance(name, str) or ":" in name:
            return []
        wanted = [part.casefold() for part in re.split(r"[\\/]+", name.strip()) if part]
        if not wanted or ".." in wanted:
            return []
        found = []
        for folder, inner, _files in os.walk(os.path.join(self.home_path, SKILLS)):
            _in_time()
            below = [part.casefold() for part in Path(folder).parts[-len(wanted):]]
            if below == wanted:
                found.append(folder)
            if len(found) >= _MOST_GLOB:
                break
        return found

    def home_of(self, name: object) -> tuple[str, ...] | None:
        """The home, as its parts below D, of the Agent a tool's field names (the engine's rule: `default` is D, any
        other name `profiles/<name lowercased>`); None when it is no name."""
        if not isinstance(name, str) or not name.strip() or any(mark in name for mark in "\\/:"):
            return None
        canon = name.strip()
        return () if canon.casefold() == "default" else (PROFILES, _clean(canon.lower()))

    def another_agent(self, name: object) -> bool:
        """Whether `name` names an Agent whose home is in D and is not the caller's (send back 2 of brief 211: a
        field is judged by the Agent it names, not by its shape). With no caller known, every Agent is another. With no
        data folder (the Workspaces' check, `workspace_verdict`) there is no home to name: False."""
        if self.data is None:
            return False
        home = self.home_of(name)
        return home is not None and home != self.mine and os.path.isdir(os.path.join(self.data, *home))

    def below(self, real: str) -> list[str] | None:
        """The parts below D of a path already resolved (`os.path.realpath`), or None when it is not in D."""
        for top in self.tops:
            parts = _parts_below(real, top)
            if parts is not None:
                return parts
        return None

    def inside(self, path: str) -> bool:
        """Whether `path` is D or in it, as any of its spellings."""
        return any(_parts_below(form, top) is not None for form in _forms(path) for top in self.tops)

    def _in_a_workspace(self, form: str, path: str) -> str | None:
        best: str | None = None
        for space in self.spaces:
            for folder in space.folders:
                kind = space.kind(form, folder)
                if kind is None:
                    continue
                self.found.setdefault(kind, (space.name, min(space.folders, key=len), path))
                if best is None or _RANK[kind] > _RANK[best]:
                    best = kind
        return best

    def in_a_workspace(self, folder: str | None) -> bool:
        """Whether work running in `folder` is inside one of the Workspaces judged here, or above one: every word is
        read there, since a bare `brain`, `.agents` or the Workspace's name names a place."""
        return folder is not None and any(folder_rules.inside(form, one) or folder_rules.inside(one, form)
                                          for form in _forms(folder) for space in self.spaces for one in space.folders)

    def may_be_one(self, after: str) -> bool:
        """Whether what follows the part of a place that cannot be told says a Workspace judged here: its notes, its
        skills, a file its Agents follow, or its folder's name (`bash_names.untold_ours`' rule, for a Workspace)."""
        parts = [part for part in _SEPARATOR.split(after.replace(bash_names.UNTOLD, "")) if part]
        return bool(parts) and any(_workspace_kind(os.path.join(one, *parts), one, True) in (NOTES, ASK)
                                   or _clean(os.path.basename(one)) in map(_clean, parts)
                                   for space in self.spaces for one in space.folders)

    def roots(self) -> list[str]:
        """Where a move that cannot be placed may have led, read from for a bare name (`_reached`): D, each folder
        in it, each Agent's home and each folder in that home, each folder that holds D. Looked for once a call,
        under the clock; past `_MOST_GLOB` folders, no more."""
        if self.reach is None:
            found: list[str] = []
            if self.data is not None:
                found = [self.data, *_folders_in(self.data)]
                for home in _folders_in(os.path.join(self.data, PROFILES)):
                    found += [home, *_folders_in(home)]
            self.reach = list(dict.fromkeys(found[:_MOST_GLOB])) + sorted(self.holders)
        return self.reach

    def theirs_kept(self, text: str) -> bool:
        """Whether a Workspace judged here that is not the Agent's own is in a repository (`_kept`)."""
        return any(_kept(folder, text) for space in self.spaces if not space.member for folder in space.folders)

    def task_refused(self, path: str | None = None) -> str:
        """The refusal for a place among the Missions; with no `path`, for the Missions' place itself."""
        named = path or min((folder for space in self.spaces if space.tasks for folder in space.folders), key=len)
        self.told = self.told or TASKS_REFUSED.format(path=named)
        return self.told

    def names_a_task(self, text: str) -> bool:
        """Whether text that cannot be read to its end says the Missions' place by its name, or a Mission's folder."""
        return self.tasks and any(_A_MISSIONS_FOLDER.fullmatch(_clean(part)) for part in _SEPARATOR.split(text))

    def in_a_task(self, path: object) -> bool:
        """Whether `path` is in a Task's folder that is there, or is one."""
        return isinstance(path, str) and any(
            len(parts := folder_rules._below(form, folder)) > 1 and os.path.isdir(os.path.join(folder, *parts[:2]))
            for form in _forms(path) for space in self.spaces if space.tasks for folder in space.folders)

    def whole(self, kind: str) -> str:
        """The refusal of deleting, moving or renaming a Workspace's folder or a folder above it: for everyone."""
        if kind == OVER_TASKS:
            return self.task_refused()
        return WHOLE_REFUSED.format(workspace=self.found[kind][0])

    def unpacked(self, kind: str) -> str | None:
        """An archive unpacked where the work runs, there being a Workspace's place (review 202, finding 8)."""
        if kind in (THEIRS, SELF_THEIRS, OVER_THEIRS):
            return UNPACK_REFUSED.format(workspace=self.found[kind][0])
        return self.said(kind)

    def said(self, kind: str) -> str | None:
        """The refusal for a kind of place; for `ASK`, None, the card kept in `asked` (a refusal of another word
        of the same call still wins)."""
        if kind not in WORKSPACE_KINDS:
            return refusal_text(kind)
        name, folder, path = self.found[kind]
        if kind in (TASKS, OVER_TASKS):
            return self.task_refused(path if kind == TASKS else None)
        if kind in _ASKED:
            if self.asked is None or (kind == ASK and not self.asked.skills):
                self.asked = folder_rules.Outside(workspace=name, folder=folder, path=path, skills=kind == ASK,
                                                  elsewhere=True)
            return None
        if kind == NOTES:
            return folder_rules.Outside(workspace=name, folder=folder, path=path, notes=True).refusal()
        return THEIRS_REFUSED.format(path=path, workspace=name)

    def own_home(self, path: str) -> bool:
        return any(folder_rules._spelled(form) in self.home for form in _forms(path))

    def task_files(self, path: str, task: str) -> bool:
        """Whether every spelling of `path` in the data folder is a file the board keeps for `task`
        (`kanban/attachments/<task>/`, or a named board's `kanban/boards/<board>/attachments/<task>/`)."""
        task = _clean(task or "")
        if not task:
            return False
        seen = False
        for form in _forms(path):
            for top in self.tops:
                parts = _parts_below(form, top)
                if parts is None:
                    continue
                kept = (parts[:3] == [KANBAN, ATTACHMENTS, task] and len(parts) > 3) or (
                    len(parts) > 5 and parts[:2] == [KANBAN, BOARDS] and parts[3:5] == [ATTACHMENTS, task])
                if not kept:
                    return False
                seen = True
        return seen

    def sent_media(self, path: str) -> bool:
        """Whether every spelling of `path` that is in the data folder is in the caller's own media folders."""
        if self.mine is None:
            return False
        seen = False
        for form in _forms(path):
            for top in self.tops:
                parts = _parts_below(form, top)
                if parts is None:
                    continue
                mine, rest = tuple(parts[:len(self.mine)]), parts[len(self.mine):]
                if mine != self.mine or not any(tuple(rest[:len(media)]) == media and len(rest) > len(media)
                                                for media in SENT_MEDIA):
                    return False
                seen = True
        return seen


# ── a word of a command ──────────────────────────────────────────────────────

_VARIABLE = re.compile(r"\$env:([A-Za-z_]\w*)|\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)|%([A-Za-z_][\w()]*)%", re.IGNORECASE)
_PATTERN = re.compile(r"[*?\[]")


class _Unknown(str):
    """A word whose place cannot be told: a variable that is not set, or a home that is not this user's (`~name`,
    `~-`)."""


_HOME_SIGN = re.compile(r"\$\{HOME\}|\$HOME(?!\w)|(?i:%USERPROFILE%|\$env:USERPROFILE(?!\w))")
"""The home folder's signs, filled from the home the engine knows (its user's), never from a variable that happens to
be set or not (brief 209)."""


_UNTOLD_HOME = re.compile(r"^~[\w.+-]")
"""`~` before a sign a user's name, `-` or `+` begins with. Before a space, a slash, the end or any other sign it names
no home (the orchestrator's ruling on brief 219: `~ about an hour` is text)."""


def _untold_home(word: str) -> bool:
    """A word that starts with a home that cannot be told: `~name`, `~-`, `~+`."""
    return bool(_UNTOLD_HOME.match(word))


def _file_address(text: str) -> bool:
    """A `file:` address: a path by its own form in any field, which the engine reads as one, from its own folder too
    (send back 2 of brief 211). The one test, outside the fields whose tool means a path, that a text is a path."""
    return text.lstrip()[:5].casefold() == "file:"


def _filled(word: str) -> str:
    """The one place where a word becomes a path (brief 209): the home signs put in place, then the variables of the
    engine's environment. An `_Unknown` when it cannot be told."""
    home = os.path.expanduser("~")
    if word == "~" or word.startswith(("~/", "~\\")):
        word = home + word[1:]
    elif _untold_home(word):
        return _Unknown(word)
    word = _HOME_SIGN.sub(lambda found: home, word)

    def fill(found: re.Match) -> str:
        name = next(group for group in found.groups() if group)
        value = os.environ.get(name)
        if value is None:
            raise KeyError(name)
        return value

    try:
        return _VARIABLE.sub(fill, word)
    except KeyError:
        return _Unknown(word)


_FILE_DRIVE = re.compile(r"^/?([A-Za-z]:)")


def _unfiled(path: str) -> str:
    """A `file:` address as the path it names; any other word as it is (review 194, round 3: the engine's picture
    reader takes that form, and the rule read it as an address)."""
    if path[:5].casefold() != "file:":
        return path
    from urllib.parse import unquote, urlsplit

    address = urlsplit(path)
    local = unquote(address.path)
    if _FILE_DRIVE.match(address.netloc + "/"):
        return address.netloc + local  # `file://C:/x`
    if address.netloc and address.netloc.casefold() != "localhost":
        return f"//{address.netloc}{local}"  # a share
    drive = _FILE_DRIVE.match(local)
    return local[1:] if drive and local.startswith("/") else local


def _unfiled_forms(path: str) -> list[str]:
    """A `file:` address as the path it names (`_unfiled`) and as the engine's picture reader takes it: what follows
    `file://`, a relative path included (`file://../x`). With a `..` part, as itself first: the file tools know no
    `file:` and join it as a name, and the climb takes that part away (review 222, round 6, block 1). With none, the
    address as a name lies under a part named `file:`, which Windows cannot make and nothing of ours is under
    (round 7, should-fix 3). Any other word: itself."""
    if path[:5].casefold() != "file:":
        return [path]
    literal = path[7:] if path[:7].casefold() == "file://" else path[5:]
    itself = (path,) if any(_climb_part(part) for part in _SEPARATOR.split(path)) else ()
    return list(dict.fromkeys((*itself, _unfiled(path), literal)))


_JS_BLANKS = "".join(chr(code) for code in (*range(9, 14), 32, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029,
                                            0x202F, 0x205F, 0x3000, 0xFEFF))
"""What the desktop app's `String.prototype.trim` drops at both ends: Python's blanks and the byte-order mark."""


def _spellings(value: str, tool: object = None) -> list[str]:
    """Every spelling of `value` the guard judges, the value exactly as the engine will get it first (brief 229, the
    module's rule): then trimmed (`strip`: the picture readers trim, `tools/image_source.py:62`); a `file:` address as
    itself, as the path it names and as the picture reader takes it (`_unfiled_forms`); for the preview pane, as the
    engine's normalizer leaves it (backticks dropped, `tools/open_preview_tool.py:24`) and as the app then opens it
    (its `trim`, which drops a byte-order mark too, and `%xx` decoded where the name is not found:
    `apps/desktop/electron/main.ts:5661`, `decodedPathIfMissing`). Each is judged; none stands in for another."""
    found = [value, value.strip()]
    if tool == "desktop_preview":
        from urllib.parse import unquote

        engine = value.strip().strip("`").strip()
        app = engine.strip(_JS_BLANKS)
        found += [engine, app, unquote(app)]
    return list(dict.fromkeys(form for one in found for form in _unfiled_forms(one)))


def _whole(word: str, cwd: str | None) -> str | None:
    """The whole path a word names, or None when it names none that can be judged (a switch, an address, a relative
    word with no known folder). An `_Unknown` when a variable in it is not set. A `file:` address is its path."""
    word = _unfiled(folder_rules._unprefixed(word))
    if not word or "://" in word or word == "-" or word.startswith("/dev/"):  # `nul`, `$null`: brief 335
        return None
    if word.startswith("-") and len(word) > 1:
        return None
    filled = _filled(word)
    if isinstance(filled, _Unknown):
        return filled
    drive = folder_rules._BASH_DRIVE.match(filled)
    if drive and system.is_windows():
        filled = f"{drive.group(1).upper()}:/{drive.group(2)}"
    if not (os.path.isabs(filled) or folder_rules._DRIVE.match(filled) or filled.startswith(("\\\\", "//"))):
        if not cwd:
            return None
        filled = os.path.join(cwd, filled)
    return os.path.normpath(filled)


def _rooted(value: str) -> bool:
    """A value Windows reads from a root (`/`, `\\`, a share) or a drive, not from the folder it is read from."""
    return value[:1] in "/\\" or bool(_FILE_DRIVE.match(value))


def _as_written(value: str, folder: str | None) -> str | None:
    """The path Windows opens for a value as it is given (brief 228, send-backs 1 and 2; review 222, rounds 4 and 5):
    nothing trimmed and no variable filled (`$HOME`, `%USERPROFILE%`, `~x`, `-x` and a part of blanks are names like
    any other), `/` and `\\` alike, joined to `folder` as Python's own Windows rule joins it (`ntpath.join`: a
    drive-relative `C:x` from a folder on drive C is read from that folder, from another drive's it stays `C:x`), and
    each `..` takes the part before it, whatever that part is, without the disk being asked (`ntpath.normpath`). A
    part of dots and blanks other than `.` and `..` (`.. `, `...`) stays a name. `\\\\?\\` and `\\??\\` are passed on as
    written, nothing collapsed. Written as code, so it holds on every system. None for a relative value with no
    folder, or one with a zero byte."""
    if not value or "\x00" in value:
        return None
    windows = system.is_windows()
    if folder_rules._LONG_PATH.match(value):
        return value if windows else value.replace("\\", "/")
    if not folder and not _rooted(value):
        return None
    lexical = ntpath.normpath(ntpath.join(folder, value) if folder else value)
    return lexical if windows else os.path.normpath(lexical.replace("\\", "/"))


def _given(value: str, where: str | None) -> str | None:
    """A value as the guard fills it (home, variables) but as it is given: nothing trimmed (review 222, round 5:
    `" /../x"` trimmed starts at the root, given it climbs out of `where`)."""
    filled = _filled(value)
    if isinstance(filled, _Unknown) or "\x00" in filled:
        return None
    if not os.path.isabs(filled):
        if not where:
            return None
        filled = os.path.join(where, filled)
    return os.path.normpath(filled)


class _TooLate(Exception):
    """The patterns of one call could not be matched within `WALK_S`."""


class _TooDeep(Exception):
    """A command read through more shells put before it than `folder._MAX_DEPTH` (`_done_to`). Brief 184's reader,
    which reads to the same depth, asks about such a line on its card; the Workspaces' check cannot tell it."""


def _done(words: list[str], line: bash_rows.Rest) -> list[tuple[str, str]] | None:
    """`_done_to`, or None for a command read past its depth (`_TooDeep`)."""
    try:
        return _done_to(words, line)
    except _TooDeep:
        return None


_UNTIL: contextvars.ContextVar[float | None] = contextvars.ContextVar("joyfillia_own_places_until", default=None)


def _now() -> float:
    return time.monotonic()


def _in_time() -> None:
    until = _UNTIL.get()
    if until is not None and _now() > until:
        raise _TooLate


def _off_the_clock(make: Callable[[], object]) -> object:
    """`make()`, its time not counted against `WALK_S`: the reading of a command line by brief 184's reader, done
    once in a call for every rule (`handed.remembered`), its length already bounded (`_command_refusal`)."""
    started = _now()
    try:
        return make()
    finally:
        until = _UNTIL.get()
        if until is not None:
            _UNTIL.set(until + _now() - started)  # `_verdict` puts the clock back when the call ends


def _matches(path: str) -> tuple[list[str], bool]:
    """What a pattern matches now, entry by entry against the clock, in any case, hidden names too; and whether the
    look stopped short (too many, or a folder that could not be read)."""
    parts = Path(path).parts
    if not parts:
        return [], False
    current, capped = [parts[0]], False
    for part in parts[1:]:
        if not _PATTERN.search(part):
            current = [os.path.join(place, part) for place in current]
            continue
        wanted, after = part.casefold(), []
        for place in current:
            try:
                with os.scandir(place) as entries:
                    for entry in entries:
                        _in_time()
                        if fnmatch.fnmatchcase(entry.name.casefold(), wanted):
                            after.append(os.path.join(place, entry.name))
                            if len(after) >= _MOST_GLOB:
                                return after, True
            except OSError:
                capped = capped or os.path.isdir(place)
        current = after
    return [place for place in current if os.path.lexists(place)], capped


def _candidates(path: str) -> list[str]:
    """A pattern as the places it may take: itself as written, what it matches now, and the list's own names its last
    part could be. A `[` inside `${…}` is an index (`${BASH_SOURCE[0]}`), not a pattern (review 352, point 3)."""
    if not _PATTERN.search(re.sub(r"\$\{[^}]*\}", "", path)):
        return [path]
    _in_time()
    found = [path]  # a quoted word, or one that matches nothing, is passed as written (`Shop [2]`)
    try:
        matched, capped = _matches(path)
        found += matched
    except _TooLate:
        raise
    except Exception:
        capped = True
    head, last = os.path.split(path)
    if not _PATTERN.search(head):
        found += [os.path.join(head, name) for name in NAMES if fnmatch.fnmatchcase(name, last.casefold())]
    if capped:  # not all of it could be looked at: the folder it starts from stands for it
        fixed = path[: _PATTERN.search(path).start()]
        found.append(fixed if fixed.endswith(("\\", "/")) else os.path.dirname(fixed))
    return found


def _telling(word: str) -> bool:
    lowered = word.casefold()
    return any(name.casefold() in lowered for name in _TELLING)


def _worth_reading(word: str, near: bool) -> bool:
    """Whether a word could name a place on the list: cheap, so that most words of a command are never resolved."""
    if near:
        return True
    lowered = word.casefold()
    return (any(mark in word for mark in "\\/~$%*?[") or ".." in word
            or any(name.casefold() in lowered for name in NAMES))


# ── the engine's own command line ────────────────────────────────────────────


_VERSIONED_PYTHON = re.compile(r"^pythonw?\d+(\.\d+)*$")
_ALIASERS = frozenset({"alias", "set-alias", "new-alias", "sal", "nal", "doskey", "function"})
_ENGINE_HOME = re.compile(r"\b(HERMES_HOME|HERMES_PROFILE|HERMES_KANBAN_[A-Z_]+)\s*=", re.IGNORECASE)
"""A command that sets where the engine keeps its home or its board for the engine it then runs (review 194)."""


def _engine_args(words: list[str]) -> list[str] | None:
    """What follows the engine's name when a command runs its command line, however it is started (`hermes`,
    `hermes.exe`, a full path, `python -m hermes_cli`, `python3.11 -m hermes_cli`, `uv run hermes`,
    `…/hermes_cli/main.py`), or an alias made for it (`Set-Alias h hermes`: refused whole). None: it does not."""
    program = folder_rules._program(words[0])
    if program in ENGINE_NAMES:
        return words[1:]
    if program in _ALIASERS and any(name in word.casefold() for word in words[1:] for name in ENGINE_NAMES):
        return [program]  # what the alias will run cannot be read: judged as an unknown verb
    if program not in _PYTHON_RUNNERS and not _VERSIONED_PYTHON.match(program):
        return None
    for index, word in enumerate(words[1:], 1):
        lowered = word.replace("\\", "/").casefold()
        if word == "-m" and index + 1 < len(words) and words[index + 1].split(".", 1)[0].casefold() in ENGINE_NAMES:
            return words[index + 2:]
        if folder_rules._program(word) in ENGINE_NAMES or lowered.endswith(("hermes_cli/main.py", "hermes_cli/__main__.py")):
            return words[index + 1:]
    return None


def engine_allowed(args: list[str]) -> bool:
    if not args:
        return False  # a chat of its own, with this Agent's home
    verb = args[0].casefold()
    if verb not in ENGINE_READS:
        return False
    allowed = ENGINE_READS[verb]
    if allowed is None:
        return True
    rest = [word for word in args[1:] if not word.startswith("-")]
    return bool(rest) and rest[0].casefold() in allowed


def _task_with_a_skill(args: list[str]) -> bool:
    """Whether the engine's command line makes a Task that names a skill. The engine takes an option cut short, so any
    beginning of `--skill` is one (brief 380). Only `create` takes it, and that word may be spelled another way
    (`cre\\ate`, `${C:-create}`: review 381), so it is not looked for."""
    return args[:1] == ["kanban"] and any(
        len(name) > 2 and "--skill".startswith(name) for name in (word.split("=", 1)[0] for word in args))


# ── the verdict on one call ──────────────────────────────────────────────────


def _named_strings(tool_name: object, args: object) -> list[tuple[str, bool]]:
    found: list[tuple[str, bool]] = []
    vault_rules._strings(args, found, 0, tool_name in vault_rules._COMMAND_TOOLS)
    return found


def refusal(
    tool_name: object, args: object, *, data_folder: str | Path, base: str | None,
    resolve: Callable[[str], str] | None = None, home: str | Path | None = None,
) -> str | UnknownTool | None:
    """The words that refuse a tool call that would touch one of Joyfillia's own places, the card for a tool Joyfillia
    does not know yet (`UnknownTool`, brief 220), or None.

    `base` is the folder the work runs in (None: not known); `resolve` turns a path as a file tool names it into the
    whole path the tool would use; `home` is the calling Agent's own folder. A call past what is read
    (`vault._MOST_STRINGS`, `_DEEPEST`) is refused, never passed."""
    return _verdict(tool_name, args, base=base, resolve=resolve, places=Places(data_folder, home=home))


def workspace_verdict(
    tool_name: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None,
    workspaces: Iterable[tuple[str, str, Iterable[str]]], agent: str, copies: Iterable[str] = (),
) -> str | folder_rules.Outside | None:
    """For the notes and skills of every Workspace (`spaces`): the words that refuse the call, an `Outside` for the
    card that asks the Owner about a Member's change to its Workspace's skills, or None. `copies` are the copies
    Missions gave this Agent, from the Missions' own records. Its patterns are matched against the same clock as
    `refusal`'s (`WALK_S`): past it the call cannot be told, and it asks."""
    places = Places(None, workspaces=spaces(workspaces, agent=agent, base=base, copies=copies))
    if not places.spaces:
        return None
    said = _verdict(tool_name, args, base=base, resolve=resolve, places=places)
    if said == NOT_CHECKED:  # it cannot tell: it asks, in its own words (brief 218)
        typed = folder_rules._command_text(args) if tool_name == "terminal" and isinstance(args, dict) else ""
        return _Untold(workspace="", folder="", path=typed or str(tool_name), elsewhere=True)
    return said or places.asked


def task_verdict(tool_name: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None,
                 own: str | None) -> str | None:
    """Brief 407: the words that refuse a change among the Missions' folders by any Agent but the one at work on that
    very Task, or None. Reading and copying from there go. `own`: the folder recorded for the Task at work, handed in by
    the guard while it may be written; None in a conversation.

    Asked apart from the Workspaces, for the answer to what cannot be told is another: nothing, since `Missions` is
    under every home folder and a card here would stand on ordinary lines of every Agent. Only a word that says the
    place and cannot be read to its end is refused (`_unfinished_task`; the orchestrator's ruling, 2 January 2027). What
    this reading refuses for another reason `refusal` refused before it."""
    space = _missions_space(own)
    if space is None:
        return None
    places = Places(None, workspaces=[space])
    _verdict(tool_name, args, base=base, resolve=resolve, places=places)
    return places.told


def _verdict(tool_name: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None,
             places: Places) -> str | UnknownTool | None:
    """The verdict on one call, against the clock (`WALK_S`): past it, `NOT_CHECKED`. The call is judged as the engine
    will run it (`one_reading`): on what the guard's hook hands back that changes nothing, so a caller that hands a
    call here directly gets the same verdict."""
    token = _UNTIL.set(_now() + WALK_S)
    try:
        return _judged_call(tool_name, one_reading(tool_name, args), base=base, resolve=resolve, places=places)
    except ArgsUnread:
        return ARGS_UNREAD
    except _TooLate:
        places.told = places.told or NOT_CHECKED  # out of time is no answer: refused there too (review 413, N1)
        return NOT_CHECKED
    finally:
        _UNTIL.reset(token)


ARGS_UNREAD = ("Joyfillia could not read this call's arguments the way the tool would get them, so it was not made. "
               "Send each list as a list and each number as a number, and try again.")
"""Brief 232 (a refusal sentence, listed for the Owner): a call whose repair does not stop changing, would change again
once handed to the engine, or leaves a list or a mapping written as text (`one_reading`)."""

REPAIRS = 4
"""The most times the engine's repair is run on one call's arguments before they must have stopped changing."""


class ArgsUnread(Exception):
    """A call's arguments cannot be read the way the tool would get them (`one_reading`): refused, `ARGS_UNREAD`."""


def _engine_coerce() -> Callable[[str, dict], dict] | None:
    """The engine's own repair of a call's arguments (`tools/arg_coercion.py`, `coerce_tool_args`), or None when it
    cannot be loaded. Imported read-only, as `hermes_cli.profiles` is above."""
    try:
        from tools.arg_coercion import coerce_tool_args
    except Exception:
        return None
    return coerce_tool_args


def _parameters(tool_name: str) -> dict | None:
    """The tool's parameters as the engine's registry holds them, or None where it holds none or cannot be read."""
    try:
        from tools.registry import registry

        found = (registry.get_schema(tool_name) or {}).get("parameters")
    except Exception:
        return None
    return found if isinstance(found, dict) else None


def holds_own(folder: str | Path, data_folder: str | Path) -> bool:
    """Whether `folder` is one of Joyfillia's own places by this module's rule (any kind but none: `ABOVE` for D and
    every folder that holds it), or holds one of the others: the Low shell (`RUN`) or the store's witnesses. A Workspace
    may not be such a folder (brief 275, slice 3, step 2; the Owner's answer 4 of 30 November 2026): an Agent working
    there reaches them by a relative path. Every spelling of each counts (`_forms`)."""
    places = Places(data_folder)
    if places.kind(str(folder)) is not None:
        return True
    return any(_parts_below(own, form) is not None
               for form in _forms(str(folder)) for own in (*places.tops, *places.runs, *places.witnessed))


def by_agents_folders(folder: str | Path) -> bool:
    """Whether `folder` is the Agents' own place, `<home>/Joyfillia/Agents` (agent_folders.py), lies in it, or holds it
    (`Joyfillia`, the home folder, the drive), by every spelling (`_forms`). No Workspace may be such a folder, and no
    Workspace's label is put there (`low._may_label` asks the same of the real path): the label is inherited by
    everything below it, so it would reach every Agent's folder, and a command at Low could plant a link or a junction
    among them (review 295, finding 2). Each Agent's own folder gets its label one by one (`low.label_low_held`)."""
    if low_rules.unjudged(folder):
        return True
    return any(low_rules.by_agents_place(form) for form in _forms(str(folder)))


def by_missions_folders(folder: str | Path) -> bool:
    """Whether `folder` is the Missions' place, `<home>/Joyfillia/Missions` (task_folders.py), lies in it, or holds it,
    by every spelling, as `by_agents_folders` says of the Agents'. No Workspace may be such a folder (brief 406): its
    label would reach every Task's folder, and its Agents would work among the Missions' files."""
    if low_rules.unjudged(folder):
        return True
    return any(low_rules.by_missions_place(form) for form in _forms(str(folder)))


def same(one: object, other: object) -> bool:
    """Equal, and of the same kinds all the way down: `1`, `1.0` and `True` are three values here, as they are to a
    tool (Python's `==` makes them one)."""
    if type(one) is not type(other):
        return False
    if isinstance(one, dict):
        return one.keys() == other.keys() and all(same(value, other[key]) for key, value in one.items())
    if isinstance(one, (list, tuple)):
        return len(one) == len(other) and all(same(a, b) for a, b in zip(one, other))
    return one == other


def one_reading(tool_name: object, args: object) -> object:
    """`_one_reading`, never raising anything but `ArgsUnread`: arguments nested too deep to copy or compare (a
    `RecursionError`, found on Windows joining wave 24: the Vault's test of 2,000 levels) cannot be read the way the
    tool would get them, so the call is refused, not left to whatever the engine does with a hook that raised."""
    try:
        return _one_reading(tool_name, args)
    except (RecursionError, MemoryError):
        raise ArgsUnread from None


def _one_reading(tool_name: object, args: object) -> object:
    """The call's arguments as the tool will get them: the one reading the guard judges, shows, records and hands
    back to the engine (brief 232; ledger, 26 November 2026, "one reading").

    The engine repairs a call's arguments by the tool's schema after the guard's hook (`model_tools.py:914`): a JSON
    string made a list or a mapping, a bare value wrapped in a list, a number or a yes given as text made one, a
    renamed field named back. Here its own function runs on a copy, again and again until a pass changes nothing, at
    most `REPAIRS` times; then once more on what the engine will hold after the hook hands it back (the call as given
    with the repaired keys over it, `hermes_cli/plugins.py:1146-1151`), which it repairs again before the tool runs
    (`agent/tool_executor.py:1714` into `model_tools.py:914`). A call still changing, or changing there, raises
    `ArgsUnread`. So does one that still holds, where its schema says list or mapping, a list or a mapping written as
    text (`_left_as_text`): the engine parses a string once, and a list encoded twice reaches the tool as text.

    Where the engine's function cannot be loaded or raises, the call is judged as given, and `_left_as_text` is asked
    of it as given: a list as text is never let go because nothing repaired it. A tool with no schema in the registry
    (a `connectors__` tool, `tools/arg_coercion.py:25-30`) the engine runs as given: so is it read here."""
    if not isinstance(args, dict) or not isinstance(tool_name, str):
        return args
    import copy

    parameters = _parameters(tool_name)
    coerce = _engine_coerce()
    found = None
    if coerce is not None:
        try:
            found = _repaired(coerce, tool_name, args)
        except ArgsUnread:
            raise
        except Exception:
            found = None  # the engine's function raised: as if it were not there
    if found is None:  # no repair: judged as given, and no list as text lets it through unread
        found = copy.deepcopy(args)
        if _left_as_text(found, parameters):
            raise ArgsUnread
    elif parameters is not None and _left_as_text(found, parameters):
        raise ArgsUnread
    return found


def _repaired(coerce: Callable[[str, dict], dict], tool_name: str, args: dict) -> dict:
    import copy

    now = copy.deepcopy(args)
    for _ in range(REPAIRS):
        after = coerce(tool_name, copy.deepcopy(now))
        if not isinstance(after, dict):
            raise ArgsUnread
        if same(after, now):
            break
        now = after
    else:
        raise ArgsUnread  # every pass changed it: it has not stopped
    handed = {**args, **now} if now else dict(args)  # an empty mapping handed back is no change to the engine
    if not same(coerce(tool_name, copy.deepcopy(handed)), now):
        raise ArgsUnread
    return now


def _left_as_text(args: dict, parameters: dict | None) -> bool:
    """Whether a field the schema says is a list or a mapping holds a list or a mapping written as text: the field's
    value, or an item of a list field (a JSON text, decoded as often as it is a JSON string). A field the schema says
    is text, or text as well as a list or a mapping, is never read so: a file's content or a mail's body is text whatever its words are. With no schema, every
    field is asked."""
    properties = (parameters or {}).get("properties") if parameters is not None else None
    for key, value in args.items():
        if parameters is not None:
            schema = _resolved(properties.get(key) if isinstance(properties, dict) else None, parameters)
            if not (_accepts(schema, "array", parameters) or _accepts(schema, "object", parameters)):
                continue
            if _accepts(schema, "string", parameters):
                continue  # text or a list: text is a right answer there (review 222, round 10, point 3)
        values = [value, *(value if isinstance(value, list) else ())]
        if any(isinstance(one, str) and _json_container(one) for one in values):
            return True
    return False


def _resolved(schema: object, root: dict) -> dict:
    if not isinstance(schema, dict):
        return {}
    try:
        from tools.schema_sanitizer import resolve_local_schema_ref

        found = resolve_local_schema_ref(schema, root)
    except Exception:
        found = schema
    return found if isinstance(found, dict) else {}


def _accepts(schema: dict, kind: str, root: dict, depth: int = 0) -> bool:
    """Whether a schema takes a JSON `kind` by its type or any of its branches (as `tools/arg_coercion.py` asks)."""
    if depth > vault_rules._DEEPEST or not schema:
        return False
    found = schema.get("type")
    if found == kind or (isinstance(found, list) and kind in found):
        return True
    return any(_accepts(_resolved(branch, root), kind, root, depth + 1)
               for key in ("anyOf", "oneOf", "allOf") for branch in (schema.get(key) or ()) if isinstance(branch, dict))


def _json_container(text: str) -> bool:
    """Whether `text` is a JSON list or mapping, decoded as often as it is a JSON string, past `vault._DEEPEST` levels
    read as one."""
    import json

    for _ in range(vault_rules._DEEPEST + 1):
        trimmed = text.strip()
        if trimmed[:1] not in ("[", "{", '"'):
            return False
        try:
            text = json.loads(trimmed)
        except (ValueError, RecursionError):
            return False
        if isinstance(text, (list, dict)):
            return True
        if not isinstance(text, str):
            return False
    return True


def _judged_call(tool_name: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None,
                 places: Places) -> str | UnknownTool | None:
    """The verdict by the tool's line (`tool_lines.LINES`): what each of its fields opens, how and from where; then
    the floor every tool meets (`tool_lines`' docstring); then, for a tool with no line, the widest reading."""
    line = lines.line(tool_name)
    typed = _typed(line, args)
    if typed is not None:
        tool_name, args, line = "terminal", {"command": typed}, lines.line("terminal")
    if _past_reading(line, args):
        return NOT_CHECKED
    if _has(line, lines.COMMAND) and isinstance(args, dict):
        return _command_refusal(args, base, places)
    try:
        strings = _named_strings(tool_name, args)
    except vault_rules._TooMuch:
        return NOT_CHECKED
    if any(places.another_agent(name) for name in _agents_named(args)):
        return refusal_text(OTHER)  # another Agent's home, opened by the tool for it (send back 1 of brief 211)
    if _has(line, lines.FILE_WRITE):
        paths = folder_rules.named_paths(tool_name, args)  # the path, and the files a patch's text names
        return (_file_refusal(paths, base, resolve, places, allowed=(), home_filled=True)  # `file_tools_paths.py:153`
                or _unfilled_card(paths, tool_name, places))
    if _has(line, lines.FILE_READ, lines.LIST):
        paths = [value for field in _fields(line, lines.FILE_READ, lines.LIST) for value in lines.values(args, field)]
        found = _file_refusal(paths, base, resolve, places, allowed=(*READ_ONLY, RUN, ABOVE, *_ABOVE_A_SPACE),
                              writes=False)
        if found:
            return found
        card = _unfilled_card(paths, tool_name, places)
        if card:
            return card
        if _has(line, lines.LIST):
            for path in paths or ["."]:
                for whole in _turned(path, base, resolve):
                    if places.kind(whole) == ABOVE:
                        return WALK_REFUSED  # its own home too: a search reads its keys' text (send back 2)
                    try:
                        if _key_below(whole, places):
                            return KEY_BELOW
                    except _TooLate:
                        return SEARCH_TOO_LARGE
        return None
    for field in _fields(line, lines.READ, lines.WRITE):
        opens = line[field]
        for named in lines.values(args, field):
            if not named.strip():
                continue
            for here in _froms(opens.froms, places):
                if opens.how == lines.READ:
                    found = _file_refusal([named], base, resolve, places, here=here, there_only=True, tool=tool_name,
                                          allowed=(OWN, RUN, ABOVE, TASKS, *_ABOVE_A_SPACE))
                else:  # written, as a whole argument that is a path (below), with a home that cannot be told held
                    found = _file_refusal([named], base, resolve, places, allowed=(ABOVE, *_ABOVE_A_SPACE),
                                          here=here, home_filled=tool_name in _FILLS_HOME, tool=tool_name)
                if found:
                    return found
            if lines.ATTACHMENTS in opens.froms:
                found = _attachment_refusal(named, places, tool_name, base)
                if found:
                    return found
    if _has(line, lines.SKILL_FILE) and isinstance(args, dict):
        found = _skill_file_refusal(args, places)
        if found:
            return found
    for text, command in strings:
        if command:
            if len(text) > vault_rules._LONGEST_COMMAND:
                return NOT_CHECKED
            found = [*vault_rules._PATH_WORDS.findall(text), *_quoted(text)]
            words = [word for word in dict.fromkeys(found) if _worth_reading(word, False)]
            if len(words) > vault_rules._MOST_PATH_WORDS:
                return NOT_CHECKED
            for word in words:
                kind = _word_kind(word, base, places, near=False)
                said = NOT_CHECKED if kind == "unknown" else places.said(kind) if kind else None
                if said:
                    return said
        elif len(text) <= vault_rules._LONGEST_PATH and "\n" not in text.strip() and vault_rules._path_like(text.strip()):
            # A whole argument that is a path is judged as a place written (`text_to_speech(output_path=…)`, any tool's,
            # a plugin's or a server's: review 202, finding 4); a path inside a longer text is no path here.
            # A `file:` address is read as a path from the engine's own folder too; any other text only from here.
            # Only an address is a path by its form: in a text field a home that cannot be told is text (brief 219).
            address = _file_address(text)
            here = os.getcwd() if address else None
            # Among the Missions a tool with a line is judged by its line alone (brief 407): a reviewer names an
            # earlier Task's file when it finishes (`kanban_complete(artifacts=…)`), and writes nothing there.
            by_line = (TASKS,) if line is not None else ()
            found = _file_refusal([text], base, resolve, places, allowed=(ABOVE, *_ABOVE_A_SPACE, *by_line), here=here,
                                  writes=address)  # as given and trimmed (`_turned`)
            if found:
                return found
    if line is None and _unknown_held(args, base, places):
        return UnknownTool(workspace="", folder="", path=str(tool_name)[:200], elsewhere=True)
    if line is not None:
        fields = _fields(line, lines.READ, lines.WRITE, lines.SKILL_FILE)
        return _unfilled_card([one for field in fields for one in lines.values(args, field)], tool_name, places)
    return None


def _unfilled_card(values: list, tool_name: object, places: Places) -> UnfilledPath | None:
    """The card for a path field of a tool with a line whose value climbs after a part the guard cannot fill
    (review 222, round 3, should-fix 3: `$X/../`, `%X%/../`, `-x/../` before another Agent's picture went), where
    neither reading (`_readings`) found a place to refuse; or that holds a zero byte, which a tool written in C reads
    up to that byte (round 4, should-fix 4)."""
    if places.data is not None and any(isinstance(one, str) and (_climbs_unfilled(one) or "\x00" in one)
                                       for one in values):
        return UnfilledPath(workspace="", folder="", path=str(tool_name)[:200], elsewhere=True)
    return None


_OWN_FILES = frozenset(_clean(name) for name in (low_rules.OFF_FILE, SETTINGS, *KEY_FILES, "brain.db", BOARD_STORE,
                                                 "state.db"))
_OWN_NAMES = frozenset(_clean(name) for name in NAMES)


def _past_reading(line: dict[str, lines.Opens] | None, args: object) -> bool:
    """Whether a field whose line says it opens something gives a value too long to read (`_LONGEST_PATH`): held,
    never skipped, whatever the field opens (review 222: the engine's path library makes a long path short). A
    command and what is typed have their own limit (`_LONGEST_COMMAND`); code and a patch's text over more than one
    line are not one path. Brief 228 (review 222, round 3, should-fix 4): a web or `data:` address in a field that
    reads or sends is read by its head, not its length, and code that is text (`_text`) is not a path either."""
    for field, opens in (line or {}).items():
        if opens.how in (lines.TEXT, lines.COMMAND, lines.TYPED):
            continue
        for value in lines.values(args, field):
            if len(value) <= vault_rules._LONGEST_PATH:
                continue
            if opens.how in (lines.RUNS, lines.FILE_WRITE) and "\n" in value.strip():
                continue
            if opens.how in (lines.READ, lines.SEND) and _text(value) and not _words(value):
                continue  # a whole address
            if opens.how == lines.RUNS and _text(value):
                continue
            return True
    return False


def _unknown_held(args: object, base: str | None, places: Places) -> bool:
    """For a tool with no line (brief 220, turned round by brief 228): every string, every key of every mapping and
    every number, at any depth (`_every_value`), is held unless it is shown to be text (`_text`). Nothing is skipped
    because it could not be read: not a long value, not text over several lines, not a field by its name, not a value
    that starts with a variable, `~` or `-`. The orchestrator's rulings on brief 220 and on 228's approach:

    - anywhere, a value that climbs (`..`) after a part the guard cannot fill, and a value too long to read that is
      not text, are held (`_climbs_unfilled`, review 222 rounds 1 and 3);
    - a value with a zero byte is held anywhere: a tool written in C reads the name up to it (review 222, round 4);
    - clause 2: where the engine's process stands in the data folder itself or in the engine's own install
      (`_engine_stands_in_joyfillias`), every value that is not text is held, whatever its name or form, whole paths
      included: a new `colorsys.py` there is imported by the engine, a new `.container-mode` read at its start
      (review 222, block 4). A key of one word is not text, so there every call with an argument is held; only `{}`
      goes (review 222, round 4);
    - clause 1: a value that is not text, read as written from where the Agent stands and where the engine stands, is
      held when it lands in the data folder outside the Agent's own places and names what is there or is a new name
      the engine may run or read (`_names_there`, `new=True`); of words, the first word is read so (a tool nobody
      knows may split on the blank). Every word would make two of review 222's 22 ordinary calls ask (`Fix
      .env.example`, `select * from sessions …`), so the orchestrator's answer keeps the first (send-back 1). Each value is read as written, as Windows opens it, and as the
      guard fills it (`_lands_on_ours`); the stricter holds.

    Under clause 1 a whole path or a drive's is the floor's, read by its form; a home, a variable and a `file:` address
    are read as written too (brief 229: `file:/../colorsys.py` went). A tool with no line is not
    read from the Agent's home: the engine's tools read a relative path from where its process stands; a tool that
    reads from the home says so on its line."""
    if places.data is None:
        return False
    folders = [one for one in dict.fromkeys((base, os.getcwd())) if one]
    standing = None  # asked once, when a value that is not an address is met
    listed: dict[str, frozenset[str]] = {}
    for found in _every_value(args):
        value = found.strip()
        if "\x00" in found:
            return True  # a tool written in C reads the name up to that byte (review 222, round 4)
        if not value:
            continue
        if _climbs_unfilled(value):
            return True  # where it lands cannot be told (review 222, round 3, block 2)
        text = _text(value)
        if text and not _words(value):
            continue  # a whole web or `data:` address: read by its head
        if not text and len(value) > vault_rules._LONGEST_PATH:
            return True  # too long to read: held, never skipped (review 222, block 1)
        if standing is None:
            standing = _engine_stands_in_joyfillias(places)
        if standing and not text:
            return True
        # every word would ask on two of review 222's 22; a value that is not text: every spelling, as given first
        names = [_BLANK.split(value, 1)[0]] if text else _spellings(found)
        if any(_lands_on_ours(name, folders, places, listed) for name in names):
            return True
    return False


def _lands_on_ours(name: str, folders: list[str], places: Places, listed: dict[str, frozenset[str]]) -> bool:
    """Clause 1 for one value: each of its spellings (`_spellings`, as given first), read from each folder as
    written (`_as_written`: no tool fills a variable or reads a switch, and the file tools join `file:` as a name:
    review 222, round 6, block 1) and, when it is relative once filled, in every reading (`_readings`), lands in the
    data folder and names what is there or a new name the engine may run or read (`_names_there`). A spelling that is
    a whole path or a drive's is the floor's, by its form."""
    for folder in folders:
        wholes: list[str | None] = []
        for one in _spellings(name):
            if _relative(one):
                wholes += _readings(one, folder)
            elif not _rooted(one):
                wholes.append(_as_written(one, folder))  # a home, a filled variable, a `file:` address as written
        for whole in dict.fromkeys(one for one in wholes if one):
            for one in _candidates(whole):
                if places.kind(one) is not None and _names_there(one, folder, listed, new=True):
                    return True
    return False


def _every_value(value: object, depth: int = 0):
    """Every string, every key of every mapping and every number of a call, as text, at any depth (brief 228). Past
    `vault._DEEPEST` levels it raises `vault._TooMuch`: a call not read whole is refused, never passed."""
    if depth > vault_rules._DEEPEST:
        raise vault_rules._TooMuch
    _in_time()
    if isinstance(value, str):
        yield value
    elif isinstance(value, (bool, int, float)):
        yield str(value)
    elif isinstance(value, dict):
        for key, one in value.items():
            yield key if isinstance(key, str) else str(key)
            yield from _every_value(one, depth + 1)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from _every_value(one, depth + 1)


# ── what is shown to be text (brief 228) ─────────────────────────────────────

_BLANK = re.compile(r"\s")
_END_WINDOWS_DROPS = re.compile(r"[\s.]+$")
_WEB_ADDRESS = re.compile(r"https?://[a-z0-9-]+(?:\.[a-z0-9-]+)*(?::\d+)?(?:[/?#][^\s\\]*)?",
                          re.IGNORECASE)
_SEPARATOR = re.compile(r"[\\/]")


def _text(value: str) -> bool:
    """Whether a value is shown to be text: it cannot land on a file of ours, whatever a tool does with it. With no
    `..` part (`_climb_part`), one of three forms:

    1. words (`_words`): a name with a blank in it, which nothing of the engine, Python or a shell opens, in the folder
       itself;
    2. a whole web address: `http` or `https`, `://` and a host, a port of digits, no blank and no `\\`: as a name, a
       new folder `http:` (a stream on Windows), never one of ours. Any other scheme is read as written: a file
       library may read `local://config.yaml` as a local file (review 222, round 4);
    3. a `data:` address, at the value's start in any case: a folder `data:`, or a stream of a file named `data`."""
    value = value.strip()
    if any(_climb_part(part) for part in _SEPARATOR.split(value)):
        return False
    return _words(value) or bool(_WEB_ADDRESS.fullmatch(value)) or value[:5].casefold() == "data:"


def _words(value: str) -> bool:
    """Words: with the ends a tool or Windows drops taken off (blanks, dots), a blank or a line break is left, and the
    first word has no `/`, `\\` or `:` (no folder, no drive, no Windows stream)."""
    trimmed = _END_WINDOWS_DROPS.sub("", value.strip())
    if not _BLANK.search(trimmed):
        return False
    return not any(sign in _BLANK.split(trimmed, 1)[0] for sign in "/\\:")


def _climb_part(part: str) -> bool:
    """`..`, and what Windows reads as it: a part of dots and blanks only, two dots or more."""
    return part.count(".") >= 2 and not part.strip(" .")


def _climbs_unfilled(value: str) -> bool:
    """Whether a value climbs (`_climb_part`) after a part the guard cannot fill: a variable that is not set, a home
    that cannot be told (`~name`), or a first part that is a switch (`-x`). Where it lands cannot be told: a tool may
    fill it, Windows drops `x\\..` before it opens the file (review 222, round 3)."""
    for one in _spellings(value):  # as given, trimmed, a `file:` address's paths
        unfilled = False
        for at, part in enumerate(_SEPARATOR.split(one)):
            if unfilled and _climb_part(part):
                return True
            unfilled = unfilled or isinstance(_filled(part), _Unknown) or (at == 0 and part.startswith("-"))
    return False


def _engine_install() -> str | None:
    """The folder that holds the engine's code (the packaged app keeps it at `<data folder>/hermes-agent`), or None
    when it cannot be found."""
    try:
        import hermes_cli
        return str(Path(hermes_cli.__file__).resolve().parent.parent)
    except Exception:
        return None


def _engine_stands_in_joyfillias(places: Places) -> bool:
    """Whether the engine's process stands in the data folder itself, or in the engine's own install kept inside the
    data folder (the packaged app's `<data folder>/hermes-agent`) or a folder of it: every relative name written
    there may be read or run by the engine (review 222, block 4). Brief 223 moves the process into a folder of its
    own; this is the wall for where that did not happen. A developer's copy of the engine outside the data folder is
    not this case: there the narrowed reading stands. Not known: held."""
    try:
        here = _forms(os.getcwd())
    except Exception:
        return True
    if any(_parts_below(form, top) == [] for form in here for top in places.tops):
        return True
    install = _engine_install()
    if install is None:
        return True
    if not places.inside(install):
        return False
    return any(folder_rules.inside(form, one) for form in here for one in _forms(install))


def _relative(value: str) -> bool:
    """A value read from a folder: not a whole path, a home, a drive's or a `file:` address once its variables and
    home are filled. One that cannot be filled is read as written (brief 228: `$X/colorsys.py`, `~x/.env`)."""
    filled = _filled(value)
    shown = value if isinstance(filled, _Unknown) else filled
    return not (not shown or os.path.isabs(shown) or shown[0] in "\\/" or _FILE_DRIVE.match(shown)
                or _file_address(shown) or "\x00" in shown)


def _names_there(path: str, folder: str, listed: dict[str, frozenset[str]], *, new: bool = False) -> bool:
    """Whether `path`, read from `folder`, names what is there: a climb out of it (`..`); a name with more after it
    that is in the folder or is one of Joyfillia's (`NAMES`); a single name that is a file there or one of Joyfillia's
    own files. A word of ordinary text names nothing there (`Reset your password`, `10:30`, `3/4 cup`)."""
    parts = _parts_below(path, folder)
    if parts and any(bash_names.SHORT_NAME.search(part) for part in parts):
        longer = folder_rules.long_form(path)  # a Windows short name, written long against the disk (review 222)
        parts = _parts_below(longer, folder) if longer != path else None
        if parts and any(bash_names.SHORT_NAME.search(part) for part in parts):
            parts = None
    if parts is None:
        return True  # out of the folder by `..`, or maybe a short name the disk cannot say of what: no text does that
    if not parts:
        return new  # the folder itself (`.`): held for a tool with no line, which may write into it by any name
    if folder not in listed:
        try:
            listed[folder] = frozenset(_clean(entry) for entry in os.listdir(folder))
        except (FileNotFoundError, NotADirectoryError):
            listed[folder] = frozenset()
        except OSError:
            return True  # a folder that cannot be listed may hold any name: held, never read as empty (review 222)
    if len(parts) == 1:
        return parts[0] in _OWN_FILES or os.path.isfile(path) or (new and _runnable_name(parts[0]))
    return (parts[0] in _OWN_NAMES or parts[0] in listed[folder]
            or (new and (_runnable_name(parts[0]) or _runnable_name(parts[-1]))))  # a new folder (review 222, round 2)


_RUN_OR_READ_ENDINGS = (".py", ".pyc", ".pyw", ".pth", ".pyd", ".so", ".dylib", ".dll", ".exe", ".com", ".cmd", ".bat",
                        ".ps1", ".vbs", ".js", ".mjs", ".cjs", ".toml", ".yaml", ".yml", ".json", ".cfg", ".ini", ".env",
                        ".vbe", ".jse", ".wsf", ".wsh", ".msc", "-journal", "-wal", "-shm")
"""Endings of a new file the engine, Python or the system may run or read as settings (the orchestrator's ruling on
send-back 1 of brief 220), the other endings a Windows shell tries for a bare program's name, and a store's side
files (review 222, round 2)."""
_OWN_FOLDERS = frozenset({ADDON_NAME, TOOLS, PROFILES, PLUGINS, KANBAN, "hooks", "scripts", "cron", SKILLS, "memories",
                          "sessions"})
_ENGINE_NAMES = frozenset({
    # read with file and line by review 222 (`tests/engine_names_review222.txt`)
    "active_profile", "gateway.parked", "soul.md", "agents.md", "claude.md", "agents.override.md", "pairing",
    "pending_messages", "skill-bundles", "skins", "mcp-installs", "lsp", "bin", "desktop-plugins", "venv", "home",
    "node_modules",
    # of the 71 it found and did not read: those the engine opens at the top of the data folder, a home or its install
    "a2a_audit.jsonl", "a2a_conversations", "assets", "backups", "bot-desktop", "browser-profile", "byterover",
    "cache", "checkpoints", "chrome-debug", "cli-config.yaml.example", "dashboard-themes", "desktop-ssh",
    "disk-cleanup", "free_tier", "gateway", "gateway-service", "gateway-starts.log", "gateway.lock", "gateway.pid",
    "google_chat_user_oauth_pending", "google_chat_user_tokens", "hermes", "hermes-agent", "hermes_cli", "images",
    "interrupt_debug.log", "locales", "locks", "logs", "models", "node", "optional-mcps", "optional-skills", "pastes",
    "pending", "pets", "plugin-catalog", "plugin-data", "profile-exports", "projects.db", "proxy", "response_store.db",
    "runs_idempotency.db", "sandboxes", "serve_restart_pending", "session-exports", "shared", "spawn-trees", "state",
    "terminal-sessions", "ui-tui", "vault", "verification_evidence.db", "web", "worker-outboxes", "moa-traces",
    # the folders at the top that hold three of the others
    "telemetry", "installs", "hosted-room-attachments",
})
"""Names the engine opens by a fixed name at the top of the data folder, an Agent's home or its install, as it stands
at v0.23.1 (review 222, round 2). A later engine's new name is the cost known issues names."""


def _runnable_name(name: str) -> bool:
    """A new name (as `_clean` writes it: any case, no trailing dot, space or stream) a tool with no line may not make
    where it lands in the data folder: one that starts with a dot, ends as a program, a settings file or a store's side
    file, is a bare name of Joyfillia's own folders or of the engine's (`_ENGINE_NAMES`), or is a key's by its name
    (`KEY_FILES`, `HOME_KEYS`, `KEY_ENDINGS`, an `id_rsa`)."""
    return (name.startswith(".") or name.endswith((*_RUN_OR_READ_ENDINGS, *KEY_ENDINGS)) or name in _OWN_FOLDERS
            or name in _ENGINE_NAMES or name in KEY_FILES or bool(_SSH_KEY.match(name)))


def _has(line: dict[str, lines.Opens] | None, *hows: str) -> bool:
    return bool(line) and any(opens.how in hows for opens in line.values())


def _fields(line: dict[str, lines.Opens] | None, *hows: str) -> list[str]:
    return [field for field, opens in (line or {}).items() if opens.how in hows]


def _typed(line: dict[str, lines.Opens] | None, args: object) -> str | None:
    """What a call types into a running command (`tool_lines.TYPED`, when its `action` is write or submit)."""
    if not isinstance(args, dict) or args.get("action") not in ("write", "submit"):
        return None
    typed = [args.get(field) for field in _fields(line, lines.TYPED) if args.get(field) is not None]
    return next((one if isinstance(one, str) else str(one) for one in typed), None)  # the engine types `str(data)`


_app_paths = ntpath if system.is_windows() else posixpath
"""How the desktop app takes a name apart: Node's `path` is Windows's on Windows, where `C:report.pdf`'s base name is
`report.pdf` (review 222, round 9, should-fix 2a)."""

_WEB = re.compile(r"https?://", re.IGNORECASE)


def _attachment_refusal(named: str, places: Places, tool: object, base: str | None) -> str | None:
    """The preview pane's last try (`tool_lines.ATTACHMENTS`): a relative name found nowhere else is shown from
    `<data folder>/attachments/<its base name>` when a file is there (`apps/desktop/electron/hardening.ts:474-484`),
    every spelling of it (`_spellings`). Refused as a read of that file is. Only where the app would try it
    (`apps/desktop/electron/main.ts:5660-5685`, `:5763-5767`; round 9, should-fix 2b): never for a web address, and
    never for a name the app finds first (`_app_finds_first`)."""
    if places.data is None:
        return None
    folder = os.path.join(places.data, "attachments")
    for one in _spellings(named, tool):
        text = one.strip(_JS_BLANKS)
        if not text or text[:5].casefold() == "file:" or _WEB.match(text) or ntpath.isabs(text) or os.path.isabs(text):
            continue
        if _app_finds_first(text, base or os.getcwd()):
            continue
        name = _app_paths.basename(text.replace("\\", "/").rstrip("/"))
        whole = os.path.join(folder, name)
        if name in ("", ".", "..") or not os.path.isfile(whole):
            continue
        kind = places.kind(whole)
        if kind and kind not in (OWN, RUN, ABOVE, OVER, OVER_THEIRS):
            said = places.said(kind)
            if said:
                return said
    return None


def _app_finds_first(text: str, here: str) -> bool:
    """Whether the preview pane finds `text` before it tries `attachments/` (review 222, round 10, point 5), looking as
    the app looks: a leading `~`, `~/` or `~\\` filled from the Owner's home only, never read as a folder named `~`
    where the work stands (`main.ts:5627-5639`, `hardening.ts:429-430`), anything else from where the work stands
    (`hardening.ts:452-456`), found when it is a file or a folder (`fs-probes.ts:6-24`: a named pipe is neither); then
    `<the Owner's home>/<the name as given>`, found when it is a file (`hardening.ts:474-484`, `main.ts:5678-5685`)."""
    home = os.path.expanduser("~")
    if text == "~":
        first = home
    elif text.startswith(("~/", "~\\")):
        first = os.path.join(home, text[2:])
    else:
        first = os.path.join(here, text)
    return os.path.isfile(first) or os.path.isdir(first) or os.path.isfile(os.path.join(home, text.replace("\\", "/")))


def _froms(froms: frozenset[str], places: Places) -> list[str | None]:
    """The folders, besides where the Agent stands, a relative value is read from (`tool_lines.ENGINE`, `HOME`);
    [None] for where the Agent stands only."""
    heres: list[str | None] = []
    if lines.ENGINE in froms:
        heres.append(os.getcwd())
    if lines.HOME in froms and places.home_path:
        heres.append(places.home_path)
    if lines.OWNER in froms:
        heres.append(os.path.expanduser("~"))
    return heres or [None]


def _turned(path: str, base: str | None, resolve: Callable[[str], str] | None, here: str | None = None,
            *, there_only: bool = False, home_filled: bool = False, tool: object = None) -> list[str]:
    """The whole paths `path` may be: every spelling of it (`_spellings`, as given first), each from `base`, and
    from `here` too when given, in every reading (`_readings`). With `there_only`, from `here` only what names what
    is there (`_names_there`): a read finds nothing else (review 194, round 6, point 5)."""
    wholes = []
    listed: dict[str, frozenset[str]] = {}
    for one in _spellings(path, tool):
        for where in dict.fromkeys((base, here or base)):
            for raw in _readings(one, where, home_filled=home_filled):
                found = _candidates(raw)
                if there_only and where is not None and where == here and here != base:
                    found = [whole for whole in found if _names_there(whole, where, listed)]
                wholes += found
        if resolve is not None:
            try:
                wholes.append(resolve(one))
            except Exception:
                pass
    return wholes


def _readings(value: str, where: str | None, *, home_filled: bool = False) -> list[str]:
    """Every whole path one spelling of a value may be, read from `where` (briefs 228 and 229); the strictest verdict
    of them holds, and none replaces another:

    1. as Windows opens it, nothing filled (`_as_written`): the value as the engine gets it, always first;
    2. as the guard reads it: home and variables filled (`_whole` for a trimmed value, `_given` for one as given);
    3. for a value that starts with `~`, as `os.path.expanduser` fills it, then as Windows opens it.

    `home_filled`: the field is written and the engine's own code fills a leading `~` there (`_FILLS_HOME`, speech).
    Then, and only for a value `_engine_fills_home` names (`~/` then no `..` part; `~\\` too on Windows, as POSIX
    fills no `~\\`), the first reading is left out (brief 229: speech to `~/Music/hello.mp3` goes). Any other home
    sign, or a climb, keeps it (`~/../config.yaml` is refused)."""
    raws = [] if home_filled and _engine_fills_home(value, backslash=system.is_windows()) else [_as_written(value, where)]
    raws.append(_whole(value, where) if value == value.strip() else _given(value, where))
    if value.startswith("~"):
        raws.append(_as_written(os.path.expanduser(value), where))
    return list(dict.fromkeys(raw for raw in raws if raw is not None and not isinstance(raw, _Unknown)))


def _engine_fills_home(value: str, *, backslash: bool) -> bool:
    """The one exception to the module's rule (brief 229): a value the engine fills itself before it opens anything,
    `~` alone or `~/` (`~\\` too where `backslash`) then no `..` part. Its as-written reading, a folder named `~`
    where the value is read from, is then never opened, and with no climb Windows cannot take `~` away."""
    return (value == "~" or value.startswith(("~/", "~\\") if backslash else "~/")) and not any(
        _climb_part(part) for part in _SEPARATOR.split(value))


_FILLS_HOME = frozenset({"vision_analyze", "video_analyze", "video_generate", "text_to_speech"})
"""The tools with a line whose engine code fills a leading `~` where it opens the file (review 222, round 6, block 2):
the picture reader (`tools/image_source.py:81`), the video reader (`tools/vision_tools.py:1079`), the one video maker
that reads a file (`plugins/video_gen/xai/__init__.py:91`) and speech (`tools/tts_tool.py:383`). Not
`delegate_task` (`agent/image_routing.py:550`, a plain `Path`), `image_generate` (two makers open the path as it is:
`plugins/image_gen/openai/__init__.py:118`, `plugins/image_gen/openrouter/__init__.py:186-192`) nor the preview pane
(the app fills only `~` and `~/`, `apps/desktop/electron/main.ts:5627-5636`). It matters only for a write (`_readings`):
a read loses nothing by the as-written reading, which is held only for what is there."""


def _agents_named(args: object, depth: int = 0):
    """Every Agent a call names by a field (`AGENT_FIELDS`, a session `<Agent>/<id>`, a `bot-chat:<Agent>` delivery),
    in any field at any depth that the reader reads (`vault._DEEPEST`)."""
    if depth > vault_rules._DEEPEST:
        return
    items = args.items() if isinstance(args, dict) else enumerate(args) if isinstance(args, list) else ()
    for key, value in items:
        field = str(key).casefold()
        if field in AGENT_FIELDS and value is not None and not (isinstance(value, str) and not value.strip()):
            yield value
        elif field in SESSION_FIELDS and isinstance(value, str) and "/" in value:
            yield _SESSION_LINK.sub("", value).partition("/")[0]
        elif field.endswith("deliver") and isinstance(value, str):
            yield from (found.group(1) for found in _BOT_CHAT.finditer(value) if found.group(1).strip())
        if isinstance(value, (dict, list)):
            yield from _agents_named(value, depth + 1)


def _key_below(top: str, places: Places) -> str | None:
    """SECRET or OTHER when a search from `top`, a folder in D or one that leads there, could give a file of that kind
    (brief 211: the engine's search names, counts and prints what is below). Every entry below is judged where it
    leads, links followed, against the clock: a walk that runs out of time raises `_TooLate`. None when there is none,
    or `top` is not in D."""
    if not places.inside(top):
        return None
    seen: set[str] = set()
    folders = [top]
    while folders:
        real = os.path.realpath(folders.pop())
        if real in seen:
            continue
        seen.add(real)
        parts = places.below(real)
        try:
            with os.scandir(real) as entries:
                for entry in entries:
                    _in_time()
                    try:
                        is_folder = entry.is_dir()
                    except OSError:
                        is_folder = False
                    if entry.is_symlink() or entry.is_junction():
                        kind = places.kind(entry.path)  # where it leads, every spelling
                    else:  # by its name below D: a walk of thousands stays within the clock
                        kind = _classify([*parts, _clean(entry.name)], places.mine, is_folder) if parts is not None else None
                    if kind in (SECRET, OTHER):
                        return kind
                    if is_folder:
                        folders.append(entry.path)
        except OSError:
            continue  # a folder the search cannot read either
    return None


def _skill_file_refusal(args: dict, places: Places) -> str | None:
    """A file asked for through a skill (`file_path`), judged as the path it leads to (review 194, round 3, block 2):
    below the calling Agent's own skill of that name when it is found there, where it is judged whole, a link where
    it leads; and wherever the skill is kept, as a file below a skill of a home, where a key's name is a key."""
    asked = args.get("file_path")
    if not isinstance(asked, str) or not asked.strip():
        return None
    asked = _unfiled(asked.strip())
    parts = [_clean(part) for part in re.split(r"[\\/]+", asked) if part not in ("", ".")]
    if parts and _in_home([SKILLS, "", *parts], folder=False) == SECRET:  # it names a file
        return refusal_text(SECRET)
    for folder in places.skill_folders(args.get("name")):
        # every spelling, as given first: the engine joins it untrimmed, though it refuses a `..` itself
        # (`skills_tool_plugin.py:77`)
        joined = [os.path.join(folder, one) for one in [*_spellings(args["file_path"]), asked]]
        found = _file_refusal(list(dict.fromkeys(joined)), None, None, places, allowed=(OWN, RUN, ABOVE))
        if found:
            return found
    return None


def _file_refusal(paths: list[str], base: str | None, resolve: Callable[[str], str] | None, places: Places,
                  *, allowed: tuple[str, ...], here: str | None = None, writes: bool = True,
                  there_only: bool = False, home_filled: bool = False, tool: object = None) -> str | None:
    for path in paths:
        if not isinstance(path, str) or not path.strip():
            continue
        if isinstance(_whole(path, base), _Unknown) and (_telling(path) or (writes and _untold_home(_unfiled(path.strip())))):
            return NOT_CHECKED
        for whole in _turned(path, base, resolve, here, there_only=there_only, home_filled=home_filled, tool=tool):
            kind = places.kind(whole)
            if kind and kind not in allowed:
                said = places.said(kind)
                if said:
                    return said
    return None


def _word_kind(word: str, cwd: str | None, places: Places, *, near: bool) -> str | None:
    """The kind of place one word names: one of the kinds, 'unknown' when it cannot be told and says a telling name,
    or None. Read once in a call for each folder it is read from (review 221, finding 5)."""
    key = (word, cwd, near)
    if key not in places.word_kinds:
        places.word_kinds[key] = _read_word_kind(word, cwd, places, near=near)
    return places.word_kinds[key]


def _read_word_kind(word: str, cwd: str | None, places: Places, *, near: bool) -> str | None:
    if not _worth_reading(word, near):
        return None
    whole = _whole(word, cwd)
    if isinstance(whole, _Unknown) and _telling(word):
        return "unknown"
    if whole is None and cwd is None and _telling(word):
        return "unknown"
    best: str | None = None
    # The word as the program gets it, whatever the guard reads it as (brief 229: `cat "-/../…"`, `"file:/../…"` and
    # `"a://b/../../…"` were read as a switch or an address, and went): every spelling, as written, from `cwd`.
    filled = _candidates(whole) if isinstance(whole, str) and not isinstance(whole, _Unknown) else []
    given = [found for one in _spellings(word) for written in [_as_written(one, cwd)] if written and written != whole
             for found in _candidates(written)]
    for one in [*filled, *given]:
        kind = places.kind(one)
        if kind and (best is None or _RANK[kind] > _RANK[best]):
            best = kind
    return best


_GLUED = re.compile(r"^-[A-Za-z]([\\/~.].*|[A-Za-z]:.*)$")
_QUOTED = re.compile(r"'([^'\n]+)'" + r'|"([^"\n]+)"')


def _quoted(text: str) -> list[str]:
    """The strings quoted inside a program's text, whole: a path with a space in it (`open(r'C:/Kigali Cakes/x')`)
    that the words alone split (brief 196)."""
    return [one or other for one, other in _QUOTED.findall(text) if (one or other).strip()]


def _pieces(word: str) -> list[str]:
    """A word, and the paths inside it when it is more than a path (`open(r'C:/x','w')`, `--db=x`), a quoted one
    with a space in it whole."""
    inner = [piece for piece in [*vault_rules._PATH_WORDS.findall(word), *_quoted(word)] if piece != word]
    glued = _GLUED.match(word)  # `-oC:/x`, `-o/x`: a program's option with its folder joined to it (`7z x -o"W"`)
    if glued:
        inner.append(glued.group(1))
    return [word, *dict.fromkeys(inner)]


def _strongest(kinds) -> str | None:
    best = None
    for kind in kinds:
        if kind == "unknown":
            return kind
        if kind and (best is None or _RANK[kind] > _RANK[best]):
            best = kind
    return best


# ── what a command does to the places it names (send back 2 of review 202: reading is reading) ─────────────

WRITES, TREE, UNPACK, GONE, PERMITS, UNTOLD = "writes", "tree", "unpack", "gone", "permits", "untold"
"""How one command touches a place it names: writes a file there; writes a tree into it (a folder copied, git's
work-tree verbs, `find -exec`, and what code or a script names, since what it does there cannot be told); unpacks into it what a file holds (an archive; `git apply`, `git am` and `patch`, which
write where the patch says); deletes, moves or renames it; changes its permissions; or builds a place that cannot be
told (`UNTOLD`: code that names the home and builds a path past reading), which asks where a Workspace lies under
the home (brief 218). A place it names
and is none of these to, it reads, whatever the program's name: the list is of what is known to write."""
_UNPACKERS = frozenset({"tar", "unzip", "7z", "7za", "7zr", "expand-archive"})
_FILE_MOVERS = frozenset({"mv", "move", "move-item", "mi"})
_COMPRESSORS = frozenset({"gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz", "zstd", "unzstd", "lz4", "compress",
                          "uncompress"})
_CODE_OPTIONS = {
    "python": ("-c",), "python3": ("-c",), "py": ("-c",), "pythonw": ("-c",), "node": ("-e", "--eval", "-p", "--print"),
    "bun": ("-e", "--eval"), "deno": ("eval",), "ruby": ("-e",), "perl": ("-e", "-E"), "php": ("-r",), "lua": ("-e",),
    "rscript": ("-e",),
}
"""Programs handed their code in the command: what the code names it may write, and that cannot be told from what it
only reads (the ruling: a rule that cannot tell holds or asks)."""
_OUTPUT_OPTIONS = frozenset({"--output", "--output-file", "--outfile", "--out", "--output-dir", "--output-directory",
                             "--log-file", "-outfile"})
_GIT_READS = frozenset({
    "log", "show", "diff", "status", "blame", "annotate", "grep", "ls-files", "ls-tree", "ls-remote", "cat-file",
    "rev-parse", "rev-list", "describe", "shortlog", "whatchanged", "help", "version", "range-diff", "name-rev",
    "for-each-ref", "show-ref", "check-ignore", "check-attr", "count-objects", "var", "verify-commit", "verify-tag",
    "show-branch", "merge-base", "diff-tree", "diff-files", "diff-index", "cherry",
})
"""git's verbs that only look: any other verb writes where git works (`-C`, `--work-tree`, `--git-dir`)."""
_FIND_GONE = frozenset({"-delete"})
_FIND_RUNS = frozenset({"-exec", "-execdir", "-ok", "-okdir"})
_FIND_WRITES = frozenset({"-fprint", "-fprint0", "-fprintf", "-fls"})
_CODE_MARKS = re.compile(r"[()\[\]{}=,'$" + '"' + r"]|::")
_KEYWORDS = frozenset({"do", "then", "else", "elif", "if", "while", "until", "!", "{", "time"})
"""A shell's words before a command: what follows is the command (`for f in W/*; do rm "$f"; done`)."""
_FIND_LOOKS = frozenset({"-delete", "-depth", "-maxdepth", "-mindepth", "-xdev", "-mount", "-print"})


class _Writer(NamedTuple):
    """How one program says what it writes (brief 209, review 202's round 3: a list of writers is a net, so the
    shape is read once, here, for every program on it)."""

    files: frozenset[str] = frozenset()  # options whose value is a file it writes (`-o`, `--output`, `-out`, `-f`)
    folders: frozenset[str] = frozenset()  # options whose value is the folder it writes in (`-C`, `--prefix`, `-d`)
    values: frozenset[str] = frozenset()  # its other options that always take a value (`curl -H x`: a cluster
    # ends there). Only sure ones: a value read where there is none would hide the next word
    loose: Callable[[list[str]], list[str]] | None = None  # which loose words it writes
    here: bool | frozenset[str] = False  # writes where it runs when nothing names another place: always (True),
    # or when one of these options or first loose words is given (`curl -O`, `npm install`)
    how: str = WRITES  # how it touches its folders and loose words: writes, writes a tree, or unpacks
    needs: frozenset[str] = frozenset()  # loose words written only with one of these options (`yq -i`)
    clusters: bool = True  # short options may be joined (`-sSLo x`); False: one dash names a long option (`-out`)


def _every(loose: list[str]) -> list[str]:
    return loose


def _rest(loose: list[str]) -> list[str]:
    """All but the first: what it reads comes first (`uniq in out`); an option's value read as a loose word only
    adds a place to judge, never hides one."""
    return loose[1:]


def _from_third(loose: list[str]) -> list[str]:
    return loose[2:]  # `rclone copy from to`, `docker cp from to`, `bitsadmin /transfer job url to`


def _set(*names: str) -> frozenset[str]:
    return frozenset(names)


def _short(letters: str) -> frozenset[str]:
    return frozenset("-" + letter for letter in letters)


_EDITOR = _Writer(values=_short("cSuUiTst") | _set("--cmd"), loose=_every)  # `-w x` is loose: written too
_CODE_OUT = _Writer(files=_set("-o"), clusters=False)  # compilers: their `-o x` writes x
_PS_PATH = _Writer(files=_set("-path", "-literalpath"), loose=_every)
_WRITERS: dict[str, _Writer] = {
    # downloads: what an option names, else where they run
    "curl": _Writer(files=_set("-o", "--output", "-D", "--dump-header", "-c", "--cookie-jar", "--trace",
                               "--trace-ascii", "--stderr", "--libcurl", "--etag-save", "--hsts", "--alt-svc"),
                    folders=_set("--output-dir"), values=_short("HdXuAeFTbxrmwKEUQtzYyCP"),
                    here=_set("-O", "--remote-name", "--remote-name-all")),
    "wget": _Writer(files=_set("-O", "--output-document", "-o", "--output-file", "-a", "--append-output"),
                    folders=_set("-P", "--directory-prefix"), values=_short("eiBtTwQUlADRIX"), here=True),
    "aria2c": _Writer(files=_set("-o", "--out", "-l", "--log"), folders=_set("-d", "--dir"), values=_short("ixjsk"),
                      here=True),
    # an output option (and the GNU tools whose `-o` writes)
    "sort": _Writer(files=_set("-o", "--output", "--o"), values=_short("ktST")),
    "shuf": _Writer(files=_set("-o", "--output"), values=_short("ni")),
    "iconv": _Writer(files=_set("-o", "--output"), values=_short("ft")),
    "pandoc": _Writer(files=_set("-o", "--output"), values=_short("ftrw")),
    "gcc": _CODE_OUT, "g++": _CODE_OUT, "cc": _CODE_OUT, "clang": _CODE_OUT, "ld": _CODE_OUT,
    "go": _Writer(files=_set("-o"), folders=_set("-C"), here=_set("build"), clusters=False),
    "psql": _Writer(files=_set("-o", "--output", "-L", "--log-file"), values=_short("cdfhpUvFPRT")),
    "pg_dump": _Writer(files=_set("-f", "--file"), values=_short("dhpUFntNTZjES")),
    "gpg": _Writer(files=_set("-o", "--output"), values=_short("ruf")),
    "gpg2": _Writer(files=_set("-o", "--output"), values=_short("ruf")),
    "ssh-keygen": _Writer(files=_set("-f"), values=_short("tbCNPmEOaZnIVzsDwrY")),
    "openssl": _Writer(files=_set("-out", "-keyout"), clusters=False),
    "ffmpeg": _Writer(values=_set("-i", "-f", "-c", "-codec", "-c:v", "-c:a", "-vcodec", "-acodec", "-b:v", "-b:a",
                                  "-vf", "-af", "-filter_complex", "-map", "-ss", "-t", "-to", "-r", "-s", "-ar", "-ac",
                                  "-loglevel", "-v", "-metadata", "-preset", "-crf", "-threads", "-pix_fmt"),
                      loose=_every, clusters=False),  # every loose word is an output
    "strace": _Writer(files=_set("-o", "--output"), values=_short("epsuEPXIa")),
    "split": _Writer(values=_short("lbnCat"), loose=_rest, here=True),  # `split in prefix`, else `xaa` here
    "csplit": _Writer(files=_set("-f", "--prefix"), values=_short("bn"), here=True),
    "uniq": _Writer(values=_short("fsw"), loose=_rest), "xxd": _Writer(values=_short("cglso"), loose=_rest),
    "convert": _Writer(loose=program_words.last_of_two, clusters=False), "magick": _Writer(loose=program_words.last_of_two, clusters=False),
    "cmake": _Writer(folders=_set("-B", "--build"), clusters=False),
    "cargo": _Writer(folders=_set("--target-dir"), here=_set("build", "new", "init")),
    "tsc": _Writer(files=_set("--outFile", "--outfile"), folders=_set("--outDir", "--outdir")),
    "dos2unix": _Writer(loose=_every), "unix2dos": _Writer(loose=_every), "sponge": _Writer(loose=_every),
    "mkfifo": _Writer(loose=_every, values=_short("m")), "mknod": _Writer(loose=_every, values=_short("m")),
    "mktemp": _Writer(folders=_set("-p", "--tmpdir"), loose=_every),
    "yq": _Writer(loose=_every, needs=_set("-i", "--inplace")),
    "ruby": _Writer(loose=_every, values=_short("eIrCEF"), needs=_set("-i")),  # `ruby -i -pe … x` edits x
    "docker": _Writer(loose=_from_third, how=TREE),  # `docker cp c:/x here`
    "rclone": _Writer(loose=_from_third, how=TREE),  # `rclone copy|sync from to`: sync deletes there too
    "venv": _Writer(loose=_every), "virtualenv": _Writer(loose=_every, values=_short("p")),  # `python -m venv x`
    "prettier": _Writer(loose=_every, needs=_set("--write", "-w")),
    # editors run with a command
    "vim": _EDITOR, "vi": _EDITOR, "nvim": _EDITOR, "ex": _EDITOR, "ed": _Writer(values=_short("p"), loose=_every),
    "nano": _Writer(values=_short("oQYT"), loose=_every), "code": _Writer(loose=_every),
    "notepad": _Writer(loose=_every), "emacs": _Writer(values=_short("lfLtd"), loose=_every),
    # a folder option, else where they run
    "npm": _Writer(folders=_set("--prefix", "-C"), here=True), "pnpm": _Writer(folders=_set("-C", "--dir"), here=True),
    "yarn": _Writer(folders=_set("--cwd"), here=True),
    "make": _Writer(folders=_set("-C", "--directory"), values=_short("fIoW"), here=True),
    "ninja": _Writer(folders=_set("-C"), values=_short("fjkld"), here=True),
    "pip": _Writer(folders=_set("-t", "--target", "-d", "--dest", "--prefix", "--root", "-w", "--wheel-dir"),
                   values=_short("rce"), here=_set("download", "wheel")),
    "uv": _Writer(loose=lambda loose: loose[1:] if loose[:1] == ["venv"] else [], here=_set("venv")),
    # unpackers: into the folder an option names, else where they run
    "cpio": _Writer(files=_set("-O", "-F", "--file"), folders=_set("-D", "--directory"), values=_short("HIREMC"),
                    here=_set("-i", "--extract"), how=UNPACK),
    "unrar": _Writer(loose=lambda loose: [one for one in loose[2:] if one.endswith(("/", "\\"))],
                     here=_set("x", "e"), how=UNPACK),
    "jar": _Writer(here=_set("-x", "--extract", "x", "xf", "xvf"), how=UNPACK),
    "cabextract": _Writer(folders=_set("-d", "--directory"), values=_short("F"), here=True, how=UNPACK),
    # PowerShell's and cmd's (PowerShell's parameters read whole: `-Path x`, `-Path:x`, any start of the name)
    "set-itemproperty": _PS_PATH, "sp": _PS_PATH, "export-clixml": _PS_PATH,
    "start-transcript": _Writer(files=_set("-path", "-literalpath", "-outputdirectory"), loose=_every),
    "start-bitstransfer": _Writer(files=_set("-destination"), loose=_rest),
    "compress-archive": _Writer(files=_set("-destinationpath"), loose=_rest),
    "replace": _Writer(loose=_rest), "certutil": _Writer(loose=program_words.last_of_two, clusters=False),
    "bitsadmin": _Writer(loose=_from_third),
}
"""The writers' list (brief 209). By family, a family the shape already reads needs no line: an output option, a
folder option and a program that writes where it runs are read by `_written`; the GNU tools' own `--output=x` by
`_OUTPUT_OPTIONS` for any program. `black` is left out: this list cannot tell `black --check x`, which only reads."""
_SAME_AS = {"bsdtar": "tar", "gtar": "tar", "gsed": "sed", "gpatch": "patch", "mawk": "awk", "nawk": "awk"}
"""A program read as another one is (`bsdtar` is `tar`)."""
_POWERSHELL = frozenset({"set-itemproperty", "sp", "export-clixml", "start-transcript", "start-bitstransfer",
                         "compress-archive"})


def _options(words: list[str], writer: _Writer) -> tuple[list[tuple[str, str | None]], list[str]]:
    """Each option one program is given (its name, and its value when it names a place) and its loose words, as the
    program reads them: a cluster of short letters, the last taking the rest or the next word (`folder.clustered`);
    `--long=value` or `--long value`; with `clusters` False one dash names a long option (`-out x`, `-o=x`, `-ox`);
    PowerShell's `-Name:value` by any start of the name. An option it does not know is a flag: a value of one is
    then read as a loose word, never the other way round."""
    taking = writer.files | writer.folders
    powershell = folder_rules._program(words[0]) in _POWERSHELL
    options: list[tuple[str, str | None]] = []
    loose: list[str] = []
    given = words[1:]
    at = 0

    def take(name: str, value: str) -> None:
        nonlocal at
        if not value and at < len(given):
            value, at = given[at], at + 1
        options.append((name, value if name in taking else None))

    while at < len(given):
        word = given[at]
        at += 1
        if word == "--":
            loose += given[at:]
            break
        if powershell and word.startswith("-") and len(word) > 1:
            name, _colon, value = word.partition(":")
            named = next((one for one in taking if len(name) > 2 and one.startswith(name.lower())), None)
            if named:
                take(named, value)
            else:
                options.append((name.lower(), None))
            continue
        if word.startswith("--") or (word.startswith("-") and len(word) > 1 and not writer.clusters):
            name, eq, value = word.partition("=")
            named = name if name in taking | writer.values else next(
                (one for one in taking if one.startswith("--") and len(name) > 3 and one.startswith(name)), None)
            glued = None if named or writer.clusters else next(
                (one for one in taking if len(one) == 2 and word.startswith(one) and len(word) > 2), None)
            if glued:
                options.append((glued, word[2:]))  # `-ofile`, `-Bbuild`
            elif named:
                take(named, value if eq else "")
            else:
                options.append((name, None))
            continue
        if word.startswith("-") and len(word) > 1:
            letters = "".join(one[1] for one in taking | writer.values if len(one) == 2 and one[1] != "-")
            found = folder_rules.clustered(word, letters)
            stop = word.index(found[0], 1) if found else len(word)
            options += [("-" + letter, None) for letter in word[1:stop]]
            if found:
                take("-" + found[0], found[1])
            continue
        if word.startswith("+") and writer is _EDITOR:
            continue  # `vi +wq x`: a command, not a file
        loose.append(word)
    return options, loose


def _written(program: str, words: list[str]) -> list[tuple[str, str]]:
    """What a program on the writers' list writes: the files and folders its options name, the loose words it
    writes, and the folder it runs in (`.`) when it writes there and nothing names another place."""
    writer = _WRITERS.get(program)
    if writer is None:
        return []
    options, loose = _options(words, writer)
    named = {name for name, _value in options}
    found = [(value, WRITES) for name, value in options if name in writer.files and value is not None]
    found += [(value, writer.how) for name, value in options if name in writer.folders and value is not None]
    written = writer.loose(loose) if writer.loose and (not writer.needs or writer.needs & named) else []
    found += [(word, writer.how) for word in written]
    here = writer.here is True or bool(writer.here and (writer.here & named or (loose[:1] and loose[0] in writer.here)))
    return found + ([(".", writer.how)] if here and not found else [])


def _loose(given: list[str]) -> list[str]:
    return [folder_rules._value_of(word) for word in given if word and not word.startswith("-")]


def _find_done(words: list[str]) -> list[tuple[str, str]]:
    """`find` reads, but for `-delete` (its roots deleted in), `-exec` and its brothers (anything done in its roots)
    and `-fprint` and its brothers (the file they name written)."""
    roots: list[str] = []
    index = 1
    while index < len(words) and (words[index] in ("-H", "-L", "-P") or words[index].startswith("-O")):
        index += 1
    while index < len(words) and not words[index].startswith(("-", "(", "!", "\\(")):
        roots.append(words[index])
        index += 1
    roots = roots or ["."]
    rest = words[index:]
    choosing = any(word.startswith("-") and word not in _FIND_LOOKS for word in rest)
    found = [(root, TREE if choosing else GONE) for root in roots] if _FIND_GONE & set(rest) else []
    found += [(root, TREE) for root in roots] if _FIND_RUNS & set(rest) else []
    found += [(rest[at + 1], WRITES) for at, word in enumerate(rest[:-1]) if word in _FIND_WRITES]
    return found


def _git_done(words: list[str]) -> list[tuple[str, str]]:
    where, verb, after = folder_rules._git_verb(words)
    git_dir = folder_rules._value_after(words[1:], ("--git-dir",))
    found = [(value, WRITES) for value in [folder_rules._value_after(after, tuple(folder_rules._GIT_PLACE_OPTIONS))]
             if value]
    if not verb or verb in _GIT_READS:
        return found
    found += [(git_dir, WRITES)] if git_dir else []
    how = UNPACK if verb in ("apply", "am") else TREE  # `clean` deletes in the tree, not the folder
    if verb in folder_rules._GIT_TREE_VERBS:  # `apply --check`, `stash list`, `reset --soft`: it only looks there
        tree = folder_rules._git_tree(words)
        found += [(place, how) for place in tree]
        below = folder_rules._long_value(after, "--directory") if verb in ("apply", "am") else None
        found += [(folder_rules._joined(place, below), UNPACK) for place in tree if below]
    else:
        found += [(where, WRITES)]
    found += [(place, GONE) for place in folder_rules._git_moved(words)]
    if verb in folder_rules._GIT_TARGETS:
        found += [(word, WRITES) for word in _loose(after)]
    return found


def _patch_done(words: list[str]) -> list[tuple[str, str]]:
    """`patch` writes where the patch says, below its folder (`-d`, `--directory`, else where it runs), and the file
    it is given."""
    given = words[1:]
    into = folder_rules._value_after(given, ("-d",), joined=("-d",)) or folder_rules._long_value(given, "--directory")
    found = [(into or ".", UNPACK)]
    takes = ("-i", "--input", "-D", "-F", "-p", "-V", "-Y", "-z", "-B", "-d", "--directory")
    skip = False
    for word in given:
        if skip:
            skip = False
            continue
        if word in ("-o", "--output", "-r", "--reject-file"):
            skip = True
            found.append((given[given.index(word) + 1] if given.index(word) + 1 < len(given) else "", WRITES))
            continue
        if word in takes:
            skip = True
            continue
        if not word.startswith("-"):
            found.append((word, WRITES))
            break
    return found


def _tar_done(words: list[str]) -> list[tuple[str, str]]:
    given = words[1:]
    found = [(place, UNPACK) for place in folder_rules._tree_words(words)]
    first = given[0] if given else ""
    looks = bool(re.fullmatch(r"-?[A-Za-z]*[xtd][A-Za-z]*", first)) or any(
        folder_rules._long(word, "--extract", "--get", "--list", "--diff", "--compare") for word in given)
    archive = folder_rules._value_after(given, ("-f", "--file"), joined=("--file=",))
    if archive is None and re.fullmatch(r"-?[A-Za-z]*f[A-Za-z]*", first) and not first.startswith("--"):
        archive = given[1] if len(given) > 1 else None
    if archive and not looks:
        found.append((archive, WRITES))
    if any(folder_rules._long(word, "--remove-files") for word in given):
        found += [(word, GONE) for word in _loose(given) if word != archive]
    return found


_STANDING = frozenset({".", "./", ".\\", "~", "~/", "~\\"})
"""The standing folder or the home named alone in code (`os.listdir('.')`, `os.path.expanduser('~')`): reading
(brief 209), but where the code removes or writes a tree (`_bare_changed`). What code joins to the home is read from
the home as well, and what it joins to the standing folder from there (`_code_places`)."""
_HOME_IN_CODE = re.compile(r"(?i)\b(?:home|homedir|gethomedir|homepath|homedrive|userprofile|expanduser|expand_path)\b")
"""The ways code names the home: `os.path.expanduser`, `Path.home()`, `os.homedir()`, `Dir.home`, `File.expand_path`,
the variables `HOME` and `USERPROFILE` read by any name (`os.environ['HOME']`, `process.env.HOME`, `$ENV{HOME}`).
Looked for with the strings taken out (`_names_home`): `'welcome home'` and `/home/gina/a.json` name no home."""
_HOME_VARIABLE = re.compile(r"(?i)\s*(?:home|userprofile|homepath|homedrive)\s*")
"""A string that is only the name of the home's variable (`os.environ['HOME']`, `getenv("USERPROFILE")`)."""
_CWD_IN_CODE = re.compile(r"(?i)\b(?:getcwdb?|cwd|pwd|getwd)\b|\b(?:abs|real)path\s*\(\s*S\s*\)")
"""The ways code names the standing folder (`os.getcwd()`, `Path.cwd()`, `process.cwd()`, `Dir.pwd`,
`os.path.abspath('.')`), with the strings taken out."""
_UP_IN_CODE = re.compile(r"\b(?:parent|parents|dirname)\b")
_REMOVES_IN_CODE = re.compile(
    r"(?i)(?<![\w-])(?:rmtree|remove_tree|removedirs|rmdir|rmdirsync|rmsync|rm|rm_rf|rm_r|rm_f|unlink|unlinksync|"
    r"remove|remove_dir|remove_entry|remove_entry_secure|remove-item|del|rd|emptydir|emptydirsync|mv|move|rename|"
    r"renamesync|shred|send2trash)(?![\w-])")
_TREES_IN_CODE = re.compile(r"(?i)(?<![\w-])(?:copytree|copy_tree|cpsync|copysync|cp_r|cp|rsync|xcopy|robocopy|"
                            r"copy-item)(?![\w-])")
"""Calls and programs (a shell-out's too) that remove, move, or copy a tree onto what they are given: beside a bare
`.` or `~` in code they take the folder, and whatever Workspace lies below it (brief 218)."""
_HOME_CALL = re.compile(r"(?i)[\w.$:]*\b(?:home|homedir|gethomedir|expanduser|expand_path)\b(?:\s*\([^()]*\))?"
                        r"|[\w.$:]*\b(?:HOME|USERPROFILE|HOMEPATH)\b")
_CODE_STRING = re.compile(r"(?i)(?:(?<!\w)([rbuf]{1,2}))?('''|\"\"\"|'|\"|`)")
_FORMAT_INSIDE = re.compile(r"\$\{|#\{|\$(?!HOME\b|\{HOME\}|env:USERPROFILE\b)\w")
_CODE_WORDS = frozenset({
    "import", "from", "as", "for", "in", "if", "else", "elif", "not", "and", "or", "is", "None", "True", "False",
    "with", "print", "return", "lambda", "def", "while", "try", "except", "finally", "pass", "await", "async", "of",
    "const", "let", "var", "new", "true", "false", "null", "undefined", "require", "typeof", "puts", "do", "end", "my",
    "use", "say", "then", "S", "H",
})
_IMPORTS = re.compile(r"\b(?:import|from)\b[^;\n]*")


def _without_strings(code: str) -> tuple[str, bool]:
    """The code with each string put as `S`, and whether a string is a format the reader cannot fill (`f"{…}"`, `` `${…}` ``, `"#{…}"`, `"$x"`)."""
    text, formats, _ = _strings_out(code)
    return text, formats


def _strings_out(code: str) -> tuple[str, bool, list[tuple[str, bool]]]:
    """`_without_strings`, and each string's inside with whether it is a format."""
    out: list[str] = []
    insides: list[tuple[str, bool]] = []
    formats = False
    at = 0
    while True:
        found = _CODE_STRING.search(code, at)
        if not found:
            out.append(code[at:])
            return "".join(out), formats, insides
        quote = found.group(2)
        end = found.end()
        while end < len(code) and not code.startswith(quote, end):
            end += 2 if code[end] == "\\" else 1
        inside = code[found.end():end]
        format_ = ("f" in (found.group(1) or "").lower() and "{" in inside) or bool(_FORMAT_INSIDE.search(inside))
        formats = formats or format_
        insides.append((inside, format_))
        out += [code[at:found.start()], " S "]
        at = end + len(quote)


def _names_home(code: str) -> bool:
    """Whether code names the home: one of its names outside the strings, inside a format the code fills
    (`f"{Path.home()}"`, `` `${os.homedir()}` ``, `"$ENV{HOME}"`), or a string that is only its variable's name."""
    text, _, insides = _strings_out(code)
    return bool(_HOME_IN_CODE.search(text)) or any(
        (format_ and _HOME_IN_CODE.search(inside)) or _HOME_VARIABLE.fullmatch(inside) for inside, format_ in insides)


_BUILDS = re.compile(r"[+/%]|(?i:\b(?:join|joinpath|resolve|path|chdir|__add__|concat|format)\s*\()")
"""What makes a path of more than one piece, with the strings taken out: code with none of these builds no path from
the home, whatever names it gives (`home = os.path.expanduser('~'); print(home)`)."""


def _built_past_reading(code: str) -> bool:
    """Whether code that names the home builds a path the reader cannot follow with certainty: a name it is given a
    value by (`h = …`, `for f in …`), a format, or a call it does not know joined to a path (the ruling of 25
    November: certain, or it asks). Strings and the home's own names are what it follows, joined by `+`, `/`,
    `join(…)` or `,`. Code that joins nothing (`_BUILDS`) builds no path, and is followed (brief 218)."""
    text, formats = _without_strings(code)
    if formats or re.search(r"\.format\s*\(|\bS\s*%", text):
        return True
    if not _BUILDS.search(text):
        return False
    text = _HOME_CALL.sub(" H ", text)
    depth = 0
    for at, sign in enumerate(text):
        depth += (sign in "([{") - (sign in ")]}")
        near = text[at - 1:at + 2]
        if sign == "=" and (":=" in near or "+=" in near or (depth == 0 and not re.search(r"[=!<>]=|=[=>]", near))):
            return True
    if re.search(r"[)\]]\s*[+/]|[+/]\s*[\w.]+\s*[(\[]", text):  # a call's answer joined to a path
        return True
    for joined in re.finditer(r"(?i)\b(?:join|joinpath|resolve|path)\s*\(|(?-i:\b[HS])\s*\.\s*\w+\s*\(", text):  # or a call on the home or a string
        depth, end = 1, joined.end()
        while end < len(text) and depth:
            depth += (text[end] == "(") - (text[end] == ")")
            end += 1
        if re.search(r"[\w.\]]\s*[(\[]", text[joined.end():end - 1]):  # a call or an item inside a join
            return True
    words = list(re.finditer(r"[A-Za-z_$][\w$]*", text))
    imported = [(found.start(), found.end()) for found in _IMPORTS.finditer(text)]
    for number, word in enumerate(words):
        before, after = text[:word.start()].rstrip(), text[word.end():].lstrip()
        bound = (any(start <= word.start() < end for start, end in imported)  # `import os, sys`, `from x import y`
                 or (number and words[number - 1].group() == "as"))
        if (word.group() in _CODE_WORDS or bound or before.endswith(".") or after.startswith(("(", ".", "["))
                or (after.startswith("=") and not after.startswith("=="))):
            continue
        return True  # a name given its value somewhere the reader does not follow
    return False


def _bare_changed(code: str, named: list[str]) -> list[tuple[str, str]]:
    """The standing folder or the home named alone in code that removes, moves or copies a tree (`shutil.rmtree('.')`,
    `fs.rmSync(os.homedir(), …)`, `os.system('rm -rf ~')`): the bare name is that folder taken whole, or written
    into (brief 218). `named` are the code's pieces."""
    how = GONE if _REMOVES_IN_CODE.search(code) else TREE if _TREES_IN_CODE.search(code) else None
    if how is None:
        return []
    found = [("." if piece[:1] == "." else "~", how) for piece in dict.fromkeys(named) if piece in _STANDING]
    text = _HOME_CALL.sub(" H ", re.sub(r"\b(?:require|import)\s*\(\s*S\s*\)", "os", _without_strings(code)[0]))
    if re.search(r"(?:^|[(,\[+])\s*H\s*(?:[,)\]]|$)", text):  # the home's call alone, as a whole argument
        found.append(("~", how))
    return list(dict.fromkeys(found))


def _code_places(text: str) -> list[tuple[str, str]]:
    """What code names, each a tree it may write: every piece of path in it; where the code names the home, each
    read from the home as well, and where it names the standing folder, from there (a piece that starts with a sign
    `/` too, and from the folder above when the code goes up); a bare `.` or `~` the code removes or copies onto
    (`_bare_changed`). Code that names the home and builds a path past reading cannot be told: `UNTOLD`, judged by
    the caller where a Workspace lies under the home (brief 218)."""
    quoted = _quoted(text)
    named = _pieces(text)[1:]
    pieces = [piece for piece in named if piece not in _STANDING and (piece not in "/\\" or piece in quoted)]
    if not pieces and not named:
        return [(text, TREE)]
    found = [(piece, TREE) for piece in pieces] + _bare_changed(text, named)
    plain = [piece for piece in pieces if not piece.startswith(("~", "$", "%")) and not re.match(r"[A-Za-z]:|[/\\]{2}", piece)]
    stripped = _without_strings(text)[0]
    if _CWD_IN_CODE.search(stripped) or any(piece[:1] == "." and piece in _STANDING for piece in named):
        above = _UP_IN_CODE.search(stripped) or ".." in named
        found += [(start + piece.lstrip("/\\"), TREE) for piece in plain if piece[:1] in "/\\"
                  for start in ("./", *(("../",) if above else ()))]
        found += [("../" + piece, TREE) for piece in plain if piece[:1] not in "/\\" and above]
    if any(piece.startswith("~") for piece in named) or _names_home(text):
        found += [("~" + piece if piece[:1] in "/\\" else "~/" + piece, TREE) for piece in plain]
        if _built_past_reading(text):
            found.append((text, UNTOLD))
    return found


def _code_done(program: str, words: list[str]) -> list[tuple[str, str]]:
    options = _CODE_OPTIONS.get(program, ())
    code = [words[at + 1] for at, word in enumerate(words[:-1]) if word in options]
    found: list[tuple[str, str]] = []
    for text in code:
        found += _code_places(text)
    module = words.index("-m") + 1 if "-m" in words[:-1] else 0
    if module and words[module] in _WRITERS:  # `python -m venv x`, `python -m pip install -t x`
        found += _written(words[module], words[module:])
    return found


_SQLITE_CODE = frozenset({"-cmd", "-init"})
_SQLITE_TAKES = _SQLITE_CODE | frozenset({"-separator", "-nullvalue", "-newline", "-mmap", "-vfs", "-maxsize",
                                          "-pagecache", "-lookaside", "-heap"})


def _sqlite_done(words: list[str]) -> list[tuple[str, str]]:
    """`sqlite3 db "…"`: the database file is written; what its commands name may be (`.output x`, `.backup x`,
    `vacuum into 'x'`, `attach 'x'`), as code is."""
    found: list[tuple[str, str]] = []
    loose: list[str] = []
    given = words[1:]
    at = 0
    while at < len(given):
        word = given[at]
        at += 1
        if word.startswith("-") and len(word) > 1:
            name = "-" + word.lstrip("-").lower()
            if name in _SQLITE_TAKES:
                value = given[at] if at < len(given) else ""
                at += 1
                found += [(piece, TREE) for piece in _pieces(value)[1:]] if name in _SQLITE_CODE else []
            continue
        loose.append(word)
    found += [(word, WRITES) for word in loose[:1]]
    return found + [(piece, TREE) for text in loose[1:] for piece in _pieces(text)[1:]]


_AWK_WRITES = re.compile(r"print.*[>|]|\|\s*getline|getline\s*<|system\s*\(", re.DOTALL)
"""An `awk` script that may write. Where its `print` ends is not looked for: a `;` in a string or a pattern does not end
it, and a script may hold a quote that is no string's (review 381)."""


def _awk_values(given: list[str]) -> list[str]:
    """What `awk` is given for its names, where its script writes: `-v n=x`, `-vn=x`, `--assign=n=x`, and `n=x` among
    its files. It may write to any of them (review 378)."""
    if not any(_AWK_WRITES.search(word) for word in given):
        return []
    return [found[1] for word in given if (found := re.match(r"(?:-v|--assign=)?[A-Za-z_]\w*=(.*)", word, re.DOTALL))]


def _script_done(program: str, words: list[str]) -> list[tuple[str, str]]:
    """`sed` and `awk`: every file they are given when they edit in place; else what their script writes (`w x`,
    `print > "x"`). Where part of a script cannot be told, that is the script's own sign (`$3`, `$p`: review 376): the
    paths in it are judged, not its whole text nor the sign alone, but where it runs a command."""
    given = words[1:]
    if program == "sed" and any(re.match(r"^-[nrsuzEl]*i", word) or folder_rules._long(word, "--in-place")
                                for word in given):
        return [(word, WRITES) for word in _loose(given)]
    if program != "sed" and folder_rules._writes_every_word(program, words):  # `awk -i inplace`
        return [(word, WRITES) for word in _loose(given)]
    scripts = [given[at + 1] for at, word in enumerate(given[:-1]) if word in ("-e", "--expression")]
    if not scripts and not any(word in ("-f", "--file") for word in given):
        scripts = _loose(given)[:1]
    values = [] if program == "sed" else _awk_values(given)
    return [(value, TREE) for value in values] + [(piece, TREE) for text in scripts for piece in [text, *_pieces(text)[1:]]
            # `system()`, sed's `e`
            if bash_names.UNTOLD not in piece or "system" in text or (piece.strip(bash_names.UNTOLD) and piece is not text)]


def _linked(targets: list[str], name: str, line: object) -> list[tuple[str, str]]:
    """The link `name`, and what it leads to as a place written: its whole tree where the rest of the line says the
    link's name (`ln -s ~/Documents b && cp x b/Bakery/y`), since what is written through it is not followed."""
    said = _SEPARATOR.split((name if name.strip("./\\") else targets[0]).rstrip("/\\"))[-1]
    how = TREE if isinstance(line, bash_rows.Rest) and bash_rows.says(said, line.others(), line.text) else WRITES
    return [(name, WRITES), *((place, how) for one in targets for place in bash_reaches.leads_to(one, name))]


def _done_to(words: list[str], line: list[str], depth: int = 0) -> list[tuple[str, str]]:
    """Each place one command writes, deletes, moves, unpacks into or changes the permissions of, and how. `line` is
    every other word of the command line: what a program is handed by `xargs` or `$(…)` comes from there. A shell put
    before the command is read through to `folder._MAX_DEPTH`, under the one clock (review 221, round 2): past the
    clock `_TooLate`, past the depth `_TooDeep`."""
    _in_time()
    while len(words) > 1 and words[0] in _KEYWORDS:
        words = words[1:]
    program = folder_rules._program(words[0])
    if program in _SAME_AS:
        program = _SAME_AS[program]
        words = [program, *words[1:]]
    pointed = folder_rules._pointed(words)
    given = [word for word, arrow in pointed if not arrow]
    found = [(word, WRITES) for word, arrow in pointed if arrow]
    found += [(word, WRITES) for word in folder_rules._option_values(program, words)]
    found += [(word.split("=", 1)[1] if "=" in word else (given[at + 1] if at + 1 < len(given) else ""), WRITES)
              for at, word in enumerate(given) if word.split("=", 1)[0].lower() in _OUTPUT_OPTIONS]
    if _CODE_MARKS.search(words[0]) and words[0] not in ("[", "[["):  # not a program but code (`[IO.File]::WriteAllText`, `'W/x','y'`)
        return found + [(piece, TREE) for word in words for piece in _pieces(word)]
    if program in sends_shells():
        start = next((at for at, word in enumerate(words[1:], 1) if not word.startswith(("-", "/"))), None)
        if start is not None and " " not in words[start]:  # `cmd /c ren "W" x`: the quotes are lost when the line is split again
            if depth >= folder_rules._MAX_DEPTH:
                raise _TooDeep  # `sh sh sh sh cp …`
            found += _done_to(words[start:], line, depth + 1)
        return found
    found += _written(program, words)
    writer = True
    if program == "find":
        found += _find_done(words)
    elif program == "git":
        found += _git_done(words)
    elif program == "patch":
        found += _patch_done(words)
    elif program == "tar":
        found += _tar_done(words)
    elif program in _UNPACKERS:
        found += [(place, UNPACK) for place in folder_rules._tree_words(words)]
        lowered = [word.lower() for word in _loose(given)]
        if program.startswith("7z") and lowered[:1] and lowered[0] in ("a", "u", "d", "rn"):
            found += [(word, WRITES) for word in _loose(given)[1:2]]
    elif program in _PERMITTERS:
        found += [(word, PERMITS) for word in _loose(given)]
    elif program in _FILE_MOVERS:
        target = folder_rules._copy_targets({"move": "copy", "mi": "copy-item", "move-item": "copy-item"}.get(
            program, "cp"), given)
        found += [(word, WRITES) for word in target]
        found += [(word, GONE) for word in _loose(given)
                  if word not in target and not (program == "move" and folder_rules._SWITCH.match(word))]
    elif program in REMOVERS:
        loose = _loose(given)
        if program == "gio":
            loose = loose[1:] if loose[:1] and loose[0] not in ("list", "info", "cat", "tree", "mime") else []
        found += [(word, GONE) for word in loose]
    elif program in folder_rules._COPIERS:
        hard = folder_rules._hard_links(program, words) or (program == "cp" and any(  # `cp -s`: links, each to one it reads
            folder_rules._long(word, "--symbolic-link") or re.fullmatch(r"-[A-Za-z]*s[A-Za-z]*", word) for word in given))
        found += [(word, WRITES) for word in (_loose(given) if hard else folder_rules._copy_targets(program, given))]
        found += [(word, TREE) for word in folder_rules._tree_words(words)]
        if program == "rsync" and any(folder_rules._long(word, "--recursive", "--archive")
                                      or re.fullmatch(r"-[A-Za-z]*[ra][A-Za-z]*", word) for word in given):
            found += [(word, TREE) for word in folder_rules._copy_targets(program, given)]
        if program == "rsync" and any(folder_rules._long(word, "--remove-source-files") for word in given):
            target = folder_rules._copy_targets(program, given)
            found += [(word, GONE) for word in _loose(given) if word not in target]
        if program == "install" and any(word in ("-d", "--directory") for word in given):
            found += [(word, WRITES) for word in _loose(given)]
    elif program == "ln":
        loose = _loose(given)
        symbolic = any(folder_rules._long(word, "--symbolic") or re.fullmatch(r"-[A-Za-z]*s[A-Za-z]*", word)
                       for word in given)
        named = folder_rules._value_after(given, ("-t", "--target-directory"), clusters=True)
        name = named or (loose[-1] if len(loose) > 1 else ".")
        targets = [word for word in loose if word != name] or [name]
        found += _linked(targets, name, line) if symbolic else [(word, WRITES) for word in loose]
    elif program in ("junction", "junction64") or (
            program in folder_rules._LINK_MAKERS and any(word.lower() in folder_rules._MKLINK_SWITCHES for word in given)):
        # Windows's link makers: with `/H` a hard link, both names one file; with `/J` or `/D`, the name first
        loose = [word for word in given if word.lower() not in folder_rules._MKLINK_SWITCHES]
        hard = any(word.lower() == "/h" for word in given)
        found += [(word, WRITES) for word in loose] if hard or not loose[1:] else _linked(loose[1:], loose[0], line)
    elif program in ("sed", "awk", "gawk"):
        found += _script_done(program, words)
    elif program == "perl" and folder_rules._writes_every_word(program, words):
        found += [(word, WRITES) for word in _loose(given)]
    elif program in _CODE_OPTIONS:
        found += _code_done(program, words)
        writer = False
    elif program in _COMPRESSORS:
        loose = _loose(given)
        if not any(word in ("-c", "--stdout", "-t", "--test", "-l", "--list") for word in given):
            recursive = any(word in ("-r", "--recursive") for word in given)
            found += [(word, TREE if recursive else WRITES) for word in loose]
    elif program == "zip":
        loose = _loose(given)
        found += [(word, WRITES) for word in loose[:1]]
        if any(word in ("-m", "--move") for word in given):
            found += [(word, GONE) for word in loose[1:]]
    elif program == "dd":
        pass
    elif program in ("sqlite3", "sqlite"):
        found += _sqlite_done(words)
    elif program in ("new-item", "ni") and (made := bash_rows.new_link(words)):
        leads, name, hard = made
        found += [(word, WRITES) for word in (*leads, name)] if hard else _linked(leads, name, line)
    elif program in CHANGERS or folder_rules._writes_every_word(program, words):
        found += [(word, WRITES) for word in _loose(given)]
    else:
        writer = False
    if writer and line and (any("$" in word for word in words[1:]) or not _loose(given)):
        # handed its places by `xargs` or `$(…)`: the places the rest of the line names stand for them
        how = GONE if program in REMOVERS else PERMITS if program in _PERMITTERS else WRITES
        found += [(word, how) for word in (line.take(how) if isinstance(line, bash_rows.Rest) else line)]
    return found


def sends_shells() -> frozenset[str]:
    """The shells, as the one reader of what a command hands on names them (`handed.SHELLS`, brief 184)."""
    return frozenset(folder_rules.handed.SHELLS)


def _judged(kind: str, how: str, places: Places, *, standing: bool) -> str | None:
    """The answer for one place of a Workspace, by how it is touched (send back 2 of review 202). A folder above a
    Workspace is refused only what deletes, moves or re-permissions it, or writes a tree or unpacks into it; an
    archive or a patch unpacked in the very folder the work stands in goes (the Owner's list of ordinary work). A
    Workspace's own folder is also refused a file put into it; inside it, anything that writes there."""
    if kind in HOLDING:
        if how == GONE:
            return places.whole(kind)
        if how == UNPACK:
            return None if kind in _ABOVE_A_SPACE and standing else places.unpacked(kind)
        if how == WRITES and kind in _ABOVE_A_SPACE:
            return None  # a single file put into a folder above
        return places.said(kind)
    return places.unpacked(kind) if how == UNPACK else places.said(kind)


_POPS = frozenset({"popd", "pop-location"})
_MOVES = bash_rows.MOVES
"""Commands that move the work: the shell's own `cd` (the one a move can be certain of: `_certain`), and the others."""
_UNPLACED = re.compile(r"[$`*?\[\]{}%!]")
"""Signs in a `cd`'s word that the shell fills or matches when it runs: where it leads cannot be placed (brief 230)."""
def _moved(words: list[str], cwd: str | None, searched: bool = False, made: bool = False) -> tuple[str | None, bool]:
    """Where a move leaves the work, read by `_whole` (the one place a word becomes a path), and whether it is lost:
    led to a place that cannot be placed (`cd ~name`, `cd -`, `popd`, `cd "$d"`, `cd $(…)`, a pattern, a word
    `CDPATH` or `cdable_vars` may lead elsewhere when `searched`, a word `made` when it runs: `` cd `echo x` ``):
    what follows by a bare name is then held where a judged place may be (brief 230)."""
    if folder_rules._program(words[0]) in _POPS or made:
        return None, True
    target = folder_rules.cd_word(words)
    if target is None:
        return os.path.expanduser("~"), False
    if not _placeable(target, searched):
        return None, True
    whole = _whole(target, cwd)
    if whole is None or isinstance(whole, _Unknown):
        return None, True
    return whole, False


def _placeable(target: str, searched: bool) -> bool:
    """Whether a move's word is written out: no sign the shell fills or matches, no home that cannot be told, and,
    where `CDPATH` or `cdable_vars` may be at work (`searched`), a word the shell does not look up there (`/x`, `./x`,
    `../x`, `~/x`). Outside Windows a backslash is the shell's own sign (`jo\\y` is `joy`)."""
    if target == "-" or _untold_home(target) or _UNPLACED.search(_filled(target)):
        return False
    if "\\" in target and not system.is_windows():
        return False
    relative = not (target.startswith(("/", "~", ".")) or folder_rules._DRIVE.match(target))
    return not (searched and relative)


def _certain(command, wrapped: bool, searched: bool, words: list[str]) -> bool:
    """Whether a move certainly happened for what follows it in its `&&` chain (brief 230): the shell's own `cd`,
    written in the line itself (not handed to a shell, not behind a program read through), to a place written out,
    at a command's start (the line's, or after `;`, a line's end, `&&` or a bracket: not after `||`, `|` or `&`),
    and `&&` after it: nothing of that chain runs if it failed. `words`: one of its readings (`folder.readings`);
    a move certain by each led to one of their places."""
    if not (command.top and command.plain and not wrapped and words and folder_rules._program(words[0]) == "cd"):
        return False
    target = folder_rules.cd_word(words)
    if target is not None and not _placeable(target, searched):
        return False
    before = command.before
    return (before in ("", "&&") or before[-1] in ";\n(") and command.after == "&&"


def _a_keyword_before_a_move(words: list[str]) -> bool:
    """`do cd $d`, `then cd x`: a shell's word before a move, which is read again as the move it is (`handed.read`)."""
    at = 0
    while at < len(words) - 1 and words[at] in _KEYWORDS:
        at += 1
    return at > 0 and folder_rules._program(words[at]) in _MOVES


def _aliases_a_move(words: list[str]) -> bool:
    """`alias x='cd …'`: a name that, used later on the line, makes a move this reader cannot place."""
    return folder_rules._program(words[0]) == "alias" and any(
        folder_rules._program(part) in _MOVES for word in words[1:] for part in re.split(r"[\s=;&|()'\"]+", word))


def _chained(sign: str) -> bool:
    """Whether a command after `sign` is in the same `&&` chain as the one before it (a pipe is part of it)."""
    return sign.replace("(", "") in ("&&", "|", "|&")


def _bounded(wheres: list) -> list:
    """The folders a line may stand in, each once; past `MOST_PLACES` one place that cannot be told (brief 230:
    `cd a; cd b; cd c; cd d; cd e; pwd` went on both sides)."""
    wheres = list(dict.fromkeys(wheres))
    return wheres if len(wheres) <= MOST_PLACES else [(None, True)]


_LOOP_HEADS = frozenset({"for", "select", "foreach"})
"""A loop's head names the words it goes through; it reads none of them (`_reached`)."""
_REPEATING = frozenset({"for", "while", "until", "select", "do", "foreach", "foreach-object", "%", "trap", "function",
                        "goto"})


def _repeats(line: list) -> int | None:
    """Where a line with a move may start to run commands again after a move written after them: the first loop,
    `trap` or function; a line's start where `goto` may jump back to a label before it. None where nothing runs again.
    What is written before it runs once (brief 233: `cd C:\\Users\\x && for …`, bash's `C:Usersx` is below where the
    work stands, and read again from itself it led one folder deeper on every reading)."""
    programs = [folder_rules._program(command.words[0]) if command.words else None for command, _wrapped in line]
    if not set(programs) & _MOVES:
        return None
    if "goto" in programs:
        return 0
    return next((number for number, ((command, _wrapped), program) in enumerate(zip(line, programs))
                 if program in _REPEATING or command.after.startswith("()")), None)


_MAKES_A_REPOSITORY = re.compile(r"\b(?:init|clone|worktree|submodule)\b|\.git\b|GIT_DIR|GIT_WORK_TREE|"
                                 r"GIT_COMMON_DIR|--git-dir|--work-tree|--separate-git-dir", re.IGNORECASE)


def _kept(path: object, text: str) -> bool:
    """Whether git working in `path` may find a repository (the orchestrator on brief 230): a `.git`, or a folder
    git takes for one, at it or above it, looked for on disk under the one clock; a line that may make one or name
    one elsewhere (`git init`, `GIT_DIR`, `--work-tree`); git's place handed by the environment; a place that cannot
    be looked at. In none, git's whole-tree commands change nothing there."""
    if (not isinstance(path, str) or isinstance(path, _Unknown) or not path or _MAKES_A_REPOSITORY.search(text)
            or os.environ.get("GIT_DIR") or os.environ.get("GIT_WORK_TREE")):
        return True
    folder = os.path.normpath(path)
    try:
        while True:
            _in_time()
            if os.path.lexists(os.path.join(folder, ".git")) or (
                    os.path.isfile(os.path.join(folder, "HEAD")) and os.path.isdir(os.path.join(folder, "objects"))):
                return True
            above = os.path.dirname(folder)
            if above == folder:
                return False
            folder = above
    except OSError:
        return True


def _git_unseen(words: list[str], text: str) -> str | None:
    """The place git works in (`-C`, `--work-tree`) when it is told a command that is none of its own (`bash_reaches.GIT_OWN`)
    and that no alias defined on the line names: it runs what a settings file says that this reader cannot read for
    certain, a repository's own or a home's (`HOME=<folder> git x`), read-only or not (brief 230). None: git's own."""
    where, verb, _after = folder_rules._git_verb(words)
    if not verb or verb.startswith("-") or verb in bash_reaches.GIT_OWN:
        return None
    if re.search(r"alias\." + re.escape(verb) + r"(?![\w-])", text, re.IGNORECASE):
        return None  # defined on the line: judged as the line it runs (`handed._git`)
    return where


def _git_near(where: str, cwd: str | None, text: str, places: Places, *, workspaces: bool) -> bool:
    """Whether a judged place is near git told a command not its own: the folder git works in is one of the places
    or holds one, or the line hands git another home (`HOME=`, `XDG_CONFIG_HOME=`), or it cannot be told."""
    if re.search(r"(?:^|[\s;&|(])(?:HOME|XDG_CONFIG_HOME|\$env:HOME|\$env:USERPROFILE)\s*=", text, re.IGNORECASE):
        return True
    whole = _whole(where, cwd) if where not in ("", ".") else cwd
    if not isinstance(whole, str) or isinstance(whole, _Unknown):
        return True
    return places.in_a_workspace(whole) if workspaces else places.kind(whole) is not None


def _git_tree_how(program: str, words: list[str], how: str) -> bool:
    """Whether a change is git's whole tree, which needs a repository (`git apply` writes outside one too)."""
    return program == "git" and how == TREE and folder_rules._git_verb(words)[1] != "apply"


def _unplaced_goes(word: str, how: str, program: str, words: list[str], kept: Callable[[], bool]) -> bool:
    """After a move that cannot be placed: whether a change a command makes where it stands without naming it goes
    (brief 230). A build tool's write where it stands (`make`, `npm i`, `git clone`: `_BUILD_TOOLS`) names nothing
    there; git's whole tree (`git pull`, `git reset --hard`) goes unless a judged place is in a repository (`kept`).
    Anything named on the line, a download named by its address (`curl -O`, `wget`), an unpack or a delete is
    held."""
    if word != "." or "." in words[1:]:
        return False
    return (how == WRITES and program in _BUILD_TOOLS) or (_git_tree_how(program, words, how) and not kept())


_BUILD_TOOLS = frozenset({"make", "cmake", "ninja", "meson", "npm", "pnpm", "yarn", "bun", "npx", "cargo", "go", "pip",
                     "pip3", "uv", "poetry", "mvn", "gradle", "dotnet", "git"})
"""Programs whose write where they stand is named by the folder's own files, not by the line (`_unplaced_goes`)."""


def _changes(kind: str, arrow: bool, program: str, words: list[str], word: str) -> bool:
    """Whether a word of a command, naming a place of `kind`, changes it or reads what only its reader may."""
    return (kind in (SECRET, OTHER)
            or (kind in READ_ONLY and (arrow or not bash_writes.only_reads(words)))  # the one question (brief 335)
            or (kind == RUN and (arrow or program in CHANGERS) and word is not words[0])
            or (kind == ABOVE and word is not words[0] and (arrow or _takes_away(program, words, word))))


def _reached(word: str, arrow: bool, program: str, words: list[str], places: Places) -> bool:
    """After a move that cannot be placed: whether a relative word, read from where such a move may have led, names
    a place the command is refused there (brief 230). Read from the data folder, each Agent's home in it and each
    folder that holds it; only what is there counts, so `make clean` and `npm run build` go."""
    if places.data is None:
        return False
    for piece in _pieces(word):
        if _whole(piece, None) is not None or _whole(piece, os.sep) is None:
            continue  # a whole path, judged as written; or no path
        for root in places.roots():
            kind = _word_kind(piece, root, places, near=True)
            if kind in (None, "unknown") or not _changes(kind, arrow, program, words, word):
                continue
            whole = _whole(piece, root)
            if isinstance(whole, str) and any(os.path.lexists(one) for one in _candidates(whole)):
                return True
    return False


_READ_THROUGH = {"builtin": frozenset(), "busybox": frozenset(), "doas": frozenset({"-a", "-C", "-u"})}
"""Programs put before a command that run it as it is, read through (review 202, round 5): what follows their own
options is the command. `eval` runs its words joined (`_through`)."""
_NOT_READ_THROUGH = frozenset({
    "su", "runuser", "sg", "chroot", "pkexec", "run0", "gsudo", "runas", "psexec", "script", "watch", "flock",
    "unshare", "nsenter", "firejail", "bwrap", "fakeroot", "proot", "unbuffer", "systemd-run", "parallel", "sem",
    "proxychains", "proxychains4", "torsocks", "faketime", "caffeinate", "rlwrap", "chronic", "strace", "ltrace",
    "valgrind", "chrt", "taskset", "numactl", "cpulimit", "trickle", "entr", "catchsegv",
})
"""Programs put before a command that this reader does not read through with certainty (their own options, a
command handed as one word, a command after a place): a line that has one asks where a judged Workspace is near (the
work stands in or above one) or is named on the line (`_names_a_workspace`), and goes elsewhere (brief 218; the
ruling of 25 November: certain, or it asks). The rest of the family is brief 184's reader's (step 2)."""


def _through(words: list[str]) -> str | None:
    """The line a program put before the command runs, to be read again; None when it is not one of those read
    through."""
    program = folder_rules._program(words[0])
    if program == "trap":  # its line runs later, from where the work then stands (`_repeats`)
        rest = words[2:] if words[1:2] == ["--"] else words[1:]
        return rest[0] if len(rest) > 1 and rest[0] != "-" and not rest[0].startswith("-") else None
    if program == "eval":
        rest = words[2:] if words[1:2] == ["--"] else words[1:]  # `eval --`: the end of its options (review 221)
        return " ".join(rest)  # as the shell does: the words joined, read again
    if program not in _READ_THROUGH:
        return None
    rest = words[1:]
    while rest and rest[0].startswith("-"):
        rest = rest[2:] if rest[0] in _READ_THROUGH[program] else rest[1:]
    return shlex.join(rest)


def _names_a_workspace(commands: list[list[str]], cwd: str | None, places: Places) -> bool:
    """Whether any word of the line names a judged Workspace's place: its folder, a folder above it, anything in it."""
    return any(_word_kind(one, cwd, places, near=False) in WORKSPACE_KINDS
               for words in commands for word in words for one in _pieces(word))


_A_MISSIONS_FOLDER = re.compile(r"missions|mission-\d+(?:-\d+)?")
"""`Missions` and a Mission's folder in it, as `_clean` leaves a name (`task_folders.make`)."""


def _unfinished_task(word: str, cwd: str | None, places: Places) -> str | None:
    """The refusal for a place written whose word cannot be read to its end, when what is told of it says the Missions'
    place: its told start leads there, or what follows names it (brief 407). Elsewhere, and for a Workspace, None."""
    if not places.tasks:
        return None
    start, _, after = word.partition(bash_names.UNTOLD)
    if start and _word_kind(start + "x", cwd, places, near=True) == TASKS:
        return places.task_refused(_shown_place(start, cwd))
    return places.task_refused() if places.names_a_task(after) else None


def _shown_place(start: str, cwd: str | None) -> str | None:
    """The told start of a place as a refusal shows it."""
    whole = _whole(start, cwd)
    return visible(str(whole)) if whole else None


def _only_text(words: list[str], word: str, whole: object, places: Places) -> bool:
    """Whether a word of a script or of code that lands among the Missions is only text there, as far as can be told:
    `sed 's|a|../img|'` from a Task's folder. What code does with its words cannot be told (`TREE`), so one is a place
    only when it says the Missions' place by its name or is in a Task's folder that is there (brief 407)."""
    first = next((one for one in words if one not in _KEYWORDS), words[0])
    return (places.tasks and bool(folder_rules._program(first) in _HANDED_TEXT or _CODE_MARKS.search(first))
            and not places.names_a_task(word) and not places.in_a_task(whole))


_HANDED_TEXT = frozenset({*_CODE_OPTIONS, "sed", "awk", "gawk", "sqlite3", "sqlite"})
"""Programs handed a script or code, whose words `_done_to` reads as places (`TREE`)."""


def _untold(word: str, cwd: str | None, lost: bool) -> bool:
    """Whether a place a program writes cannot be told: it starts with a home that is not known (`~name/x`,
    `~-/x`), or it is read from a folder a `cd` to one moved to."""
    if any(_untold_home(one) for one in _pieces(word)):
        return True
    return lost and cwd is None and _whole(word, None) is None and _whole(word, os.sep) is not None


def _as_written_and_read(commands: list, depth: int = 0) -> list[tuple[object, bool]]:
    """Each command of a line as written, with whether a program put before it is read through (`_through`); after
    one that is, the commands it runs, read the same way (review 221: nothing given with the line is lost)."""
    found: list[tuple[object, bool]] = []
    for command in commands:
        again = _through(command.words) if command.words and depth < folder_rules._MAX_DEPTH else None
        found.append((command, again is not None))
        if again is not None:
            found += [(replace(inner, top=False, plain=False), through)  # no move it makes is certain (brief 230)
                      for inner, through in _as_written_and_read(folder_rules._commands(again), depth + 1)]
    return found


def _workdir_as_given(workdir: object, base: str | None) -> str | None:
    """Where a command runs, from its `workdir` exactly as given (brief 229, the module's rule): as written from
    `base`, when that is another place than the guard's own reading of it (`_whole`, trimmed and filled). The engine
    trims nothing and reads no switch (review 222, rounds 5 and 6: `" /../…"`, `-x/../…`, `file:/../…`). None: the
    same place, or none."""
    if not isinstance(workdir, str) or not workdir.strip():
        return None
    if _engine_fills_home(workdir, backslash=False):
        return None  # the engine's `cd` fills `~` and `~/` (`tools/environments/base.py:457-466`); `~\\` it quotes
    given = (_as_written(workdir, base) or "").rstrip()  # a trailing blank: the folder's own name, or dropped
    filled = _whole(workdir.strip(), base)
    return given if given and (not isinstance(filled, str) or isinstance(filled, _Unknown) or given != filled) else None


def _command_refusal(args: dict, base: str | None, places: Places, *,
                     as_given: bool = False) -> str | UnfilledPath | None:
    text = folder_rules._command_text(args)
    if not text:
        return None
    if len(text) > vault_rules._LONGEST_COMMAND:
        return NOT_CHECKED
    if _ENGINE_HOME.search(text):
        return ENGINE_REFUSED
    workdir = args.get("workdir")
    given = None if as_given else _workdir_as_given(workdir, base)
    if given:
        found = _command_refusal({**args, "workdir": given}, base, places, as_given=True)
        if found and not isinstance(found, (UntoldPlace, UnreadPlace)):
            return found
    asked = found if given else None  # a card waits for a refusal the folder as read may find (review 344, point 2)
    cwd = base
    lost = False
    if isinstance(workdir, str) and workdir.strip():
        cwd = _whole(workdir.strip(), base)
        if isinstance(cwd, _Unknown):
            cwd, lost = None, _untold_home(workdir.strip())
    workspaces = places.data is None
    if not workspaces:  # a Workspace's places judge a walk by what it does (`_done_to`)
        acting = _acting_find(text, cwd, places)
        if acting:
            return acting
    text = _find_ended(text)
    # Each command as written and, where a program before it is read through, what it runs as well (review 221):
    # what is given with the line (`GIT_WORK_TREE=…`, `doas -C …`) is judged on the line as written, so a wrapper
    # read through next cannot forget to carry it.
    line = _as_written_and_read(_off_the_clock(lambda: folder_rules._commands(text)))
    commands = [command for command, _wrapped in line]
    rest = bash_rows.Rest(commands, text)
    named_here: dict[str | None, bool] = {}
    unplaced = False  # a place the reader cannot tell (`_CANNOT_PLACE`), kept while the rest is read: a refusal wins
    waiting: str | None = None
    """A refusal for a Workspace's place, kept while the rest is read: deleting or moving the whole Workspace said
    further on (inside `powershell -Command "…"`, after `cmd /c`) is told in its own words."""
    untold = False
    """For a Workspace's places: something the reader cannot tell, kept while the rest is read (a refusal still
    wins); `workspace_verdict` asks with `CANNOT_TELL` (brief 218)."""
    home_holds = workspaces and places.in_a_workspace(os.path.expanduser("~"))

    def judged_done(line: bash_rows.Rest, words: list[str], cwd: str | None, lost: bool) -> str | None:
        """What one command does to a Workspace's places (`_done_to`), its words as the reader reads them or as bash
        fills them in (`_by_bash`): one judging of both (brief 367). `line`: the rest of its line. The words that
        refuse at once, or None (`waiting`, `untold`)."""
        nonlocal waiting, untold
        program, placed = folder_rules._program(words[0]), not (lost and cwd is None)
        near = places.in_a_workspace(cwd)
        if program in _NOT_READ_THROUGH and not near and cwd not in named_here:
            named_here[cwd] = _names_a_workspace([[*one.words, *one.named] for one in commands], cwd, places)
        if _through(words) is not None or (program in _NOT_READ_THROUGH and (
                near or named_here[cwd] or _names_a_workspace([words], cwd, places))):
            untold = True  # a program put before the command that is not read through, or read past the depth
            if places.tasks and any(_word_kind(one, cwd, places, near=False) == TASKS for word in words for one in _pieces(word)):
                waiting = waiting or places.said(TASKS)  # it names a place among the Missions (brief 407)
            return None
        unseen = _git_unseen(words, text) if program == "git" else None
        if unseen is not None and (near or _git_near(unseen, cwd, text, places, workspaces=True)):
            untold = True  # an alias or a program git finds in settings it is not shown (brief 230)
            return None
        done = _done(words, line.at(line.number, (cwd, lost)))
        if done is None:
            untold = True  # read past its depth
            return None
        for word, how in [(form, how) for one, how in done for form in dict.fromkeys((one, bash_names.by_other_shells(one, text)))]:
            if not word:
                continue
            if how == UNTOLD:
                untold = untold or home_holds  # code that builds from the home, a Workspace under the home
                continue
            if bash_names.UNTOLD in word:  # part of it cannot be filled in (brief 367)
                if said := _unfinished_task(word, cwd, places):
                    waiting = waiting or said
                    continue
                start, _, after = word.partition(bash_names.UNTOLD)
                kind = _word_kind(start + "*", cwd, places, near=True) if start else None  # where the told start may lead
                if start and kind not in WORKSPACE_KINDS:
                    continue
                if kind in HOLDING or places.may_be_one(after) or (
                        not start and how != WRITES and not after.strip("\\/") and not bash_names.SETS_THERE.match("".join(words[:2]))):
                    untold = True  # it may lead to a Workspace, names a file of one, or nothing of it is told
                    continue
                if not start:
                    continue  # one file written where nothing tells of a Workspace: goes (rows of briefs 351 and 354)
                word = start + "x"
            if _untold(word, cwd, lost):
                if not placed and _unplaced_goes(word, how, program, words, lambda: places.theirs_kept(text)):
                    continue
                untold = True  # where a program writes, a place that cannot be told is not let through
                waiting = waiting or _unfinished_task(bash_names.UNTOLD + word, cwd, places)
                continue
            kind = _strongest(_word_kind(one, cwd, places, near=near) for one in _pieces(word))
            if kind == "unknown":
                untold = True
                continue
            if kind not in WORKSPACE_KINDS:
                continue
            whole = _whole(word, cwd)
            if how == TREE and kind in (TASKS, OVER_TASKS) and _only_text(words, word, whole, places):
                continue
            if kind in _ABOVE_A_SPACE and _git_tree_how(program, words, how) and not _kept(whole, text):
                continue  # git's whole tree from a folder above a Workspace that is in no repository: none
            standing = (base is not None and isinstance(whole, str) and not isinstance(whole, _Unknown)
                        and folder_rules._same_place(whole, base))
            said = _judged(kind, how, places, standing=standing)
            if said and how == GONE and kind in HOLDING:
                return said
            waiting = waiting or said
        return None

    def judged_from(number: int, command, wrapped: bool, cwd: str | None, lost: bool) -> str | None:
        """One command, judged standing in `cwd`; `lost`: put there by a move that cannot be placed (`_moved`)."""
        nonlocal waiting, untold
        words = command.words
        for place in command.named:  # a GIT_DIR or GIT_CONFIG… given with it
            kind = _word_kind(place, cwd, places, near=True)
            if kind == "unknown" and workspaces:
                untold = True
                continue
            if kind == "unknown":
                return NOT_CHECKED
            said = (_judged(kind, WRITES, places, standing=False) if kind in WORKSPACE_KINDS
                    else places.said(kind) if kind else None)
            if said:
                return said
        if not words:
            return None
        program = folder_rules._program(words[0])
        engine = _engine_args(words)
        if engine is not None and not engine_allowed(engine):
            return ENGINE_REFUSED
        if engine is not None and _task_with_a_skill(engine):
            return TASK_WITHOUT_SKILLS
        if program in _MOVES or _a_keyword_before_a_move(words):
            return None  # where what follows is read from (`_moved`)
        placed = not (lost and cwd is None)
        if workspaces:
            if wrapped:
                return None  # what it runs is judged next, read through (`_as_written_and_read`)
            if command.defined:
                return None  # defined to run later (`git config alias.co checkout`): judged when it runs (review 221)
            return judged_done(rest.at(number, (cwd, lost)), words, cwd, lost)
        done = _done(words, rest.at(number, (cwd, lost))) or []  # past its depth: brief 184's card holds it
        if any(word and how != UNTOLD and _untold(word, cwd, lost)
               and (placed or not _unplaced_goes(word, how, program, words, lambda: _kept(places.data, text)))
               for word, how in done):
            return _CANNOT_PLACE  # where a program writes, a home that cannot be told (review 202's case; brief 219)
        here = places.kind(cwd) if cwd is not None else None
        near = here is not None
        # Unpacking into a folder that holds D from outside it goes (`tar -C ~`, send back 2 of review 194):
        # what it writes lands below, judged by its own kind. Every other place keeps the refusal.
        unseen = _git_unseen(words, text) if program == "git" else None
        if unseen is not None and (near or _git_near(unseen, cwd, text, places, workspaces=False)):
            return NOT_CHECKED  # an alias or a program git finds in settings it is not shown (brief 230)
        holder = here == ABOVE and not places.inside(cwd)
        if here is not None and not holder and folder_rules._unpacks_here(program, words) and places.said(here):
            return places.said(here)
        for word, arrow in [(words[0], False), *folder_rules._pointed(words)]:
            if not placed and program not in _LOOP_HEADS and _reached(word, arrow, program, words, places):
                return _CANNOT_PLACE  # a bare name where a move that cannot be placed may have led (brief 230)
            kind = _strongest(_word_kind(one, cwd, places, near=near) for one in _pieces(word))
            if kind is None:
                continue
            if kind == "unknown":
                return _CANNOT_PLACE
            said = places.said(kind) if _changes(kind, arrow, program, words, word) else None
            if said:
                return said
        return None

    # Where the work stands (brief 230): a move the shell certainly makes (`_certain`) replaces the folders for the
    # rest of its `&&` chain, as nothing in that chain runs if it failed; any other move adds the folder it may lead
    # to. Where the chain ends (`;`, a line's end, `||`, `&`, a bracket) the folders it started from stand again.
    # The folders are a set; past `MOST_PLACES` they are one place that cannot be told (`_bounded`). A line that may
    # run a command again after a move written after it (a loop, `trap`, a function: `_repeats`) is judged again from
    # there, from the folders the first reading stood in there and every folder a move from there on led to, until no
    # reading meets a new one. What is written before it runs once, and is read once (brief 233); the folders before
    # it that stand again where a chain ends are where the work is after the loop, not where it runs again.
    first = (cwd, lost)
    as_written = bash_reaches.cd_as_written(text)
    searched = bash_reaches.cd_searched(text)
    again = _repeats(line)
    begin, start, kept = 0, [(cwd, lost)], None
    for _reading in range(MOST_PLACES + 2):
        wheres, passed, met = list(start), kept, []
        for number in range(begin, len(line)):
            command, wrapped = line[number]
            _in_time()  # one clock for the whole line, in both checks (review 221)
            if number == again and not begin:
                start, kept = list(wheres), passed  # where it stands when it reaches what runs again
            if command.top and passed is not None and not _chained(command.before):
                wheres, passed = _bounded([*passed, *wheres]), None
            for cwd, lost in tuple(wheres):
                said = judged_from(number, command, wrapped, cwd, lost)
                unplaced = unplaced or said is _CANNOT_PLACE
                if said and said is not _CANNOT_PLACE:
                    return said
            words = command.words
            if words and _aliases_a_move(words):
                wheres = _bounded([*wheres, (None, True)])  # `alias x='cd …'; x`: where it leads cannot be placed
                met.extend(wheres[-1:] if again is not None and number >= again else ())
                continue
            if not words or folder_rules._program(words[0]) not in _MOVES:
                continue
            made = command.after[:1] in ("`", "(")  # `` cd `echo x` ``, `cd $(…)`: its word is made when it runs
            # `cd hom\e`: bash leads to `home`; on Windows the word as written leads to `hom`'s `e` as well.
            read_as = folder_rules.readings(command, system.is_windows())
            moved = [_moved(list(one), where, searched, made) for one in read_as for where, _lost in wheres]
            if as_written and all(_certain(command, wrapped, searched, list(one)) for one in read_as):
                passed, wheres = _bounded([*(passed or []), *wheres]), _bounded(moved)
            else:
                wheres = _bounded([*wheres, *moved])
            if again is not None and number >= again:  # where the next time round may start: led to, or past the bound
                met.extend([*moved, *[where for where in wheres if where == (None, True)]])
        if again is None:
            break
        grown = _bounded([*start, *met])
        if set(grown) <= set(start):
            break
        begin, start = again, grown
    seen = frozenset(word for command in commands for word in (*command.words, *command.named))
    if waiting:
        return waiting  # nothing read further on may turn it into a card
    said = _by_bash(text, *first, places, workspaces=workspaces, seen=seen, judged_done=judged_done,
                    as_read=frozenset(tuple(command.words) for command in commands))
    if said and not workspaces and not isinstance(said, UntoldPlace):
        return said
    if unplaced:
        return _unplaced(text, first[0])
    return waiting or said or (_unplaced(text, first[0]) if untold else None) or asked


_CANNOT_PLACE = "cannot place"
"""What the reader says of a word or a move it cannot place (`judged_from`): judged once the line is read (`_unplaced`)."""


def _unplaced(text: str, cwd: str | None) -> str | UnreadPlace:
    """Brief 350: where the reader cannot place a word (for a Workspace's places too: `workspace_verdict` asks its
    own card for `NOT_CHECKED`), a line that bash's reading shows only reads
    (`bash_reaches.reads_only`), or that hands on what cannot be read (`handed.reading`: the cannot-read card asks it
    anyway), asks on the cannot-read card; any other is refused, as before. Never a plain read refused with no card."""
    unread = _off_the_clock(lambda: handed.remembered(("reading", text, cwd), lambda: handed.reading(text, cwd))[0])
    if unread or _off_the_clock(lambda: bash_reaches.reads_only(text, cwd)):  # readings of the line: off the clock
        return UnreadPlace(workspace="", folder="", path=visible(text)[:_CUT], elsewhere=True)
    return NOT_CHECKED


def _by_bash(text: str, cwd: str | None, lost: bool, places: Places, *, workspaces: bool,
             seen: frozenset[str] = frozenset(), judged_done: Callable | None = None,
             as_read: frozenset[tuple[str, ...]] = frozenset(), depth: int = 0) -> str | UntoldPlace | None:
    """The line as bash runs it (`bash_writes.writes`, reviews 339 and 342), judged beside the reader's: every place a
    command's arrows write, and every word of it and value it sets, each as every value bash may fill it in to; and
    the backstop, what a single word writes read as a line (`bash_writes.kept_written`). Each is judged as a place of
    its kind, as the reader judges one, writes and reads (`_changes`); a word the reader read as it is (`seen`) is
    the reader's; one whose start cannot be told, by what follows it (`bash_names.untold_ours`). For a Workspace's
    places, what a program does with its words is asked again of the words as bash fills them in (`judged_done`), and
    of a line it hands on (brief 367); a command the reader read as it is, on a line bash fills nothing in, is the
    reader's (`as_read`). Moves are followed where they can be told; from where they cannot, relative words
    are the reader's. Where bash's reading cannot be made, the guard's own card asks first (`handed.reading`)."""
    reading = lambda: bash_writes.writes(text, cwd, home=places.home_path)
    told = reading() if depth else _off_the_clock(reading)  # as the reader's own; a line handed on is on the clock
    if told.untold:
        return None
    start = None if lost else cwd
    stands = bash_rows.stands(told.done, start)
    ours = _names_ours(text, places)
    stay = _off_the_clock(lambda: bash_reaches.names_stay(text))  # a walk that prints names reaches only names
    fed = _off_the_clock(lambda: bash_reaches.fed(text, told.done, cwd))  # `xargs`, `find -exec` (review 352)
    untold: UntoldPlace | None = None  # asked once the rest is read: a refusal further on comes first
    for number, done in enumerate(told.done):
        _in_time()
        here = stands[number][0]
        words = done.command.words
        program = folder_rules._program(words[0]) if words else ""
        changes = program in handed.WRITES_ITS_WORDS or program in _WRITE_WORDS
        items = [(one, True, False, True) for one in done.written] + [(one, False, False, False) for one in done.taken]
        if not workspaces:  # a Workspace's places: what a word of a program does is the reader's (`_done_to`)
            items += [(one, False, one.word in seen, changes) for one in done.words]
        for (filled, arrow, read, writes), stood in itertools.product(items, stands[number]):
            word = filled.word
            for value in filter(None, filled.values):
                if bash_names.UNTOLD in value:
                    if not workspaces and untold is None and _untold_ours(value, writes, ours):
                        untold = UntoldPlace(workspace="", folder="", path=visible(word)[:_CUT], elsewhere=True)
                    if workspaces and arrow and (said := _unfinished_task(value, stood, places)):
                        return said
                    continue
                if read and value == word:
                    continue  # the reader read it as it is
                kind = _strongest(_word_kind(one, stood, places, near=False) for one in _pieces(value))
                if kind in (None, "unknown"):
                    continue  # nothing of ours, or a place the reader judges itself (`judged_from`)
                if workspaces:  # among the Missions what `<` takes is only read (brief 407)
                    judged = kind in WORKSPACE_KINDS and (arrow or not places.tasks)
                    said = _judged(kind, WRITES, places, standing=False) if judged else None
                else:
                    said = places.said(kind) if _changes(kind, arrow, program, words or [value], word) else None
                if said:
                    return said
        if workspaces:
            continue  # every arrow first: what a program does with its words may run out of time (review 376)
        given = (*done.words[1:len(words)], *fed)
        if untold is None and (word := _untold_below(program, given, stay, ours, here)):
            untold = UntoldPlace(workspace="", folder="", path=visible(word)[:_CUT], elsewhere=True)
        reached = _reached_below(program, given, here, here != start, places, alone=stay)
        if reached:
            return reached
    return untold or (_by_rows(told.done, stands, text, places, judged_done, as_read, depth) if workspaces else None)


def _by_rows(line: tuple[bash_writes.Done, ...], stands: list[tuple[str | None, ...]], text: str, places: Places,
             judged_done: Callable, as_read: frozenset[tuple[str, ...]], depth: int) -> str | None:
    """What each command of a line does to a Workspace's places, by every reading of its words (`bash_rows.rows`), from
    every folder it may stand in."""
    rest = bash_rows.Rest([one.command._replace(words=[value for word in one.words for value in word.made()],
                                       written=[value for word in one.written for value in word.made()])
                  for one in line], text)
    filled_in = any(done.filled() for done in line)
    for number, done in enumerate(line):
        words = done.command.words
        coded = words and set(words) & set(_CODE_OPTIONS.get(folder_rules._program(words[0]), ()))
        if coded or not (filled_in or tuple(words) not in as_read):
            continue  # code, whose quotes are not told: brief 184's card
        for row in bash_rows.rows(done, lambda own: _done(own, bash_rows.Rest([], text)) != []):
            for here in stands[number]:
                _in_time()
                if said := _row_said(row, words, here, places, rest.at(number, (here, False)), judged_done, depth):
                    return said
    return None


def _row_said(row: list[str], words: list[str], here: str | None, places: Places, line: bash_rows.Rest, judged_done: Callable,
              depth: int) -> str | None:
    """One reading of a command as bash fills it in (`bash_names.readings`): the git folders named in front of it, what
    it does (`judged_done`), and the lines it hands on that the reader read unfilled, or that cmd or PowerShell read."""
    for place in folder_rules._named(row):
        kind = _word_kind(place, here, places, near=True)
        if said := _judged(kind, WRITES, places, standing=False) if kind in WORKSPACE_KINDS else None:
            return said
    row = list(itertools.dropwhile(handed._ASSIGNMENT.match, row))
    if not row or folder_rules._program(row[0]) in _MOVES:
        return None
    through = _through(row)
    if through is None and (said := judged_done(line, row, here, False)):
        return said
    fresh = row != words or folder_rules._program(row[0]) in bash_rows.FILL_THEMSELVES  # the reader's own reading had it unfilled
    lines = [through] if through is not None else handed.read(row, here, files=False).lines if fresh else ()
    for one in lines if depth < folder_rules._MAX_DEPTH and bash_names.UNTOLD not in "".join(row) else ():
        if said := _by_bash(one, here, False, places, workspaces=True, judged_done=judged_done, depth=depth + 1):
            return said
    return None


def _untold_below(program: str, given: tuple, alone: bool, ours: bool, here: str | None) -> str | None:
    """Send-back 1 (review 352): a word whose start cannot be told that a command reaches below, read as a read of a
    part after it (`grep -r KEY "$X"/profiles` as `cat "$X"/profiles/gina/.env`, which asks: brief 343). Where the
    line stands cannot be told, a relative word starts there (`cd "$(cat where.txt)" && grep -r KEY profiles`)."""
    for one in bash_reaches.below(program, given, alone=alone):
        values = [value if bash_names.UNTOLD in value or here is not None or _rooted(value)
                  else bash_names.UNTOLD + "/" + value for value in one.values if value]
        if any(bash_names.UNTOLD in value and _untold_ours(value.rstrip("/\\") + "/x", False, ours) for value in values):
            return one.word
    return None


def _reached_below(program: str, given: tuple, here: str | None, moved: bool, places: Places, *,
                   alone: bool) -> str | None:
    """Brief 350, the orchestrator's decision: a command that reaches below a folder (`bash_reaches.below`: a walk, a
    recursive search, a copy or an archive of it; where a move on the line led, when it names no place there) gets
    the verdict and the words of a read of what it reaches: a key or another Agent's file below a folder in D, found
    as the search tool finds it (`_key_below`), or below D itself for a folder that holds D that a walker walks
    (`bash_reaches.walked`). Past the clock, the search tool's words (`SEARCH_TOO_LARGE`). A start that cannot be
    told is the untold rule's (`_untold_below`). A pattern reaches what it matches now (`_matches`), or the folder
    before it where the look stops short (review 352)."""

    def wholes(found: list) -> list[str]:
        values = [whole for whole in (_whole(value, here) for one in found for value in one.told())
                  if isinstance(whole, str)]
        for whole in [one for one in values if _PATTERN.search(one)]:
            matched, capped = _matches(whole)
            values += matched
            if capped:
                values.append(str(Path(*itertools.takewhile(lambda part: not _PATTERN.search(part), Path(whole).parts))))
        return values

    named = wholes(bash_reaches.below(program, given, alone=alone))
    walked = bash_reaches.walked(program, given, alone=alone)
    near = [whole for whole in named if os.path.isdir(whole) and places.inside(whole)]
    far = [str(places.data) for whole in wholes(walked) if os.path.isdir(whole) and _bare(whole) in places.holders]
    if moved and here is not None and bash_reaches.walks_here(program) and not any(map(os.path.exists, named)):
        if places.inside(here):
            near.append(here)  # `cd <D>/profiles && rg KEY`: it walks where it stands
        elif walked and _bare(here) in places.holders:
            far.append(str(places.data))  # `cd ~ && rg KEY`
    for top in dict.fromkeys(near + far):
        try:
            kind = _key_below(top, places)
        except _TooLate:
            return SEARCH_TOO_LARGE
        if kind:
            return places.said(kind)
    return None


def _untold_ours(value: str, writes: bool, named: bool) -> bool:
    """`bash_names.untold_ours` for a place a command writes (every name of `NAMES`, and `..`: planting a hook is the
    threat) or only reads (`READ_NAMES`, `profiles` and the Vault with a part after them; review 344, point 2)."""
    if writes:
        return bash_names.untold_ours(value, NAMES, named)
    return bash_names.untold_ours(value, READ_NAMES, named, followed=(PROFILES, vault_rules.FOLDER), climbs=False)


UNTOLD_PLACE = ("JoyBot could not tell where this path leads: part of it is only made when the command runs, and what "
                "follows it may be one of Joyfillia's own files")
"""Brief 343, send-back 1 (review 344, point 2): the card for a place whose start cannot be told where what follows may
be Joyfillia's (`_untold_ours`): asked where somebody watches, refused where nobody does, never refused outright."""


class UntoldPlace(UnfilledPath):
    """The card for such a place (`UNTOLD_PLACE`); `path` is the word as the command writes it."""

    def headline(self) -> str:
        return UNTOLD_PLACE.split(":", 1)[0]

    def refusal(self) -> str:
        return (f"{UNTOLD_PLACE}: {self.path}. Nothing was done. Write the whole path, or tell the Owner what you wanted "
                "to do.")

    def explained(self) -> str:
        return f"{UNTOLD_PLACE}: {self.path}. Approve only if you expected it."


def _names_ours(text: str, places: Places) -> bool:
    """Whether a line names the data folder, the Agent's home by its name (`HERMES_HOME`) or a telling name."""
    low = text.replace("\\", "/").casefold()
    return ("hermes_home" in low or any(name.casefold() in low for name in _TELLING)
            or any(top.replace("\\", "/").casefold() in low for top in places.tops))


_RENAMERS = frozenset({"mv", "move", "move-item", "mi", "rename-item", "rni", "ren", "rename"})
_INTO = frozenset({
    "cp", "copy", "xcopy", "robocopy", "copy-item", "cpi", "rsync", "install", "mkdir", "md", "touch", "tee",
    "tee-object", "new-item", "ni", "tar", "unzip", "expand-archive", "7z", "7za", "7zr", "sed", "set-content",
    "add-content", "ac", "out-file", "export-csv", "epcsv", "dd", "truncate", "expand", "extrac32", "makecab", "find",
})
"""Changing programs that, given a folder, write below it: judged below, by `_takes_away`'s other rules."""
_REMOVERS = CHANGERS - _INTO - _RENAMERS
"""Programs that take away, or change the permissions or the kind of, the folder they are given: every changing
program (`CHANGERS`, where the system's own are named) that does not only write below it."""
_MIRROR = re.compile(r"^/(mir|purge|move|mov)$", re.IGNORECASE)
_FIND_ACTS = frozenset({"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprintf", "-fls"})


_FIND = re.compile(r"(?:^|[\s;&|(\'\"`])find(?:\.exe)?\s+(?P<rest>[^;&|]*)", re.IGNORECASE)
"""`find` anywhere a quote may start it: where its end sign is written as its other end (`_find_ended`)."""
_FIND_RUN = re.compile(r"(?:^|[\s;&|(`])find(?:\.exe)?\s+(?P<rest>[^;&|]*)", re.IGNORECASE)
"""`find` at the start of a line or a command: a quoted line counts only where it is handed to a shell (`_lines`),
not where it is text given to `echo`, `printf`, `git commit -m` or `grep` (brief 230)."""


_FIND_END = re.compile(r"(?P<clause>\s-(?:exec|execdir|ok|okdir)\s[^;&|]*?\s)\\;")


def _find_ended(text: str) -> str:
    """`find`'s own end of an `-exec` clause (`\\;`) written as its other end, `+`: on Windows the
    backslash was read as the drive's root, a folder that holds the data folder, and an ordinary
    `find . -exec rm {} \\;` was refused. Only that end sign, in a line that runs `find`; a place named inside the
    clause is still judged, and so is where the walk starts (`_acting_find`)."""
    if not _FIND.search(text):
        return text
    return _FIND_END.sub(lambda found: found.group("clause") + "+", text)  # find's other end: no quote closes it

def _acting_find(text: str, cwd: str | None, places: Places) -> str | None:
    """`find` that deletes or runs a program on what it walks (`-delete`, `-exec … {}`), started in one of the
    places: the command words (`folder._commands`) hand on only the program it runs, so the walk is judged here."""
    texts = [text, *_lines(text)] if re.search(r"['\"]find", text, re.IGNORECASE) else [text]
    for found in (one for line in texts for one in _FIND_RUN.finditer(line)):
        words = found.group("rest").split()
        if not any(word.strip("'\"`").casefold() in _FIND_ACTS for word in words):  # `bash -c "find . -delete"`
            continue
        starts = []
        for word in words:
            if word.startswith(("-", "(", "!")):
                break
            starts.append(word.strip("'\""))
        for start in starts or ["."]:
            kind = _word_kind(start, cwd, places, near=True)
            if kind:
                return NOT_CHECKED if kind == "unknown" else refusal_text(kind)
    return None


def _lines(text: str, depth: int = 0) -> list[str]:
    """The lines a command line hands to a shell or another program (`bash -c '…'`), each read as its own, to the
    reader's depth, under the one clock; no file is read (`handed.read`)."""
    if depth >= folder_rules._MAX_DEPTH:
        return []
    found: list[str] = []
    for words in folder_rules._command_words(text):
        _in_time()
        for line in folder_rules.handed.read(words, None, files=False).lines:
            found += [line, *_lines(line, depth + 1)]
    return found


def _takes_away(program: str, words: list[str], word: str) -> bool:
    """Whether `program`, given the folder `word` that holds D, takes that folder away (send back 2 of review 194:
    copying into it, unpacking into it and a plain `find` do not)."""
    if program in _REMOVERS:
        return True
    if program in _RENAMERS:
        given = [one for one in words[1:] if not one.startswith("-")]
        return bool(given) and word is not given[-1]  # moved away, not moved into
    if program == "robocopy":
        return any(_MIRROR.match(one) for one in words[1:])
    if program == "rsync":
        return any(one.startswith(("--delete", "--remove-source")) for one in words[1:])
    return False  # `find -delete` and `-exec`: `_acting_find`, which sees the walk the command words hand on


def judge(kwargs: dict[str, Any], *, data_folder: str | Path, home: str | Path | None,
          base: Callable[[], str | None], resolve: Callable[[], Callable[[str], str] | None]) -> str | UnknownTool | None:
    """`refusal` for one tool call as the guard's hook is handed it. Anything that fails refuses (`NOT_CHECKED`)."""
    try:
        try:
            where = base()
        except Exception:
            where = None
        try:
            reader = resolve()
        except Exception:
            reader = None
        return refusal(kwargs.get("tool_name"), kwargs.get("args"), data_folder=data_folder, base=where,
                       resolve=reader, home=home)
    except Exception:
        return NOT_CHECKED


# ── a file sent to a chat (brief 212) ────────────────────────────────────────

NOT_ITS_WORKSPACE = "not_its_workspace"
"""A file in the folder of a Workspace the Agent is neither Member nor Reader of: `access.scope_for`, the rule a read of
the Brain already uses. The closest Workspace that holds the file decides (`folder.workspace_of`)."""
SENT_MEDIA = (("cache", "images"), ("cache", "audio"), ("cache", "videos"), ("cache", "documents"),
              ("cache", "screenshots"), ("cache", "generated"), ("image_cache",), ("audio_cache",), ("video_cache",),
              ("document_cache",), ("browser_screenshots",), ("downloads", "connectors"))
"""Where the engine keeps, in an Agent's own home, the pictures, sound and documents its tools make or fetch to be sent
(`gateway.platforms.base.MEDIA_DELIVERY_SAFE_ROOTS`): sent from its own home, never from another's."""
_SENT_WHAT = {
    SECRET: "one of Joyfillia's own records, keys or switches",
    OWN: "one of Joyfillia's own files",
    RUN: "a program Joyfillia runs",
    ABOVE: "a folder that holds Joyfillia's own files",
    OTHER: "another Agent's own file",
    NOT_ITS_WORKSPACE: "a file of a Workspace this Agent is not part of",
}


def sent_what(kind: str) -> str:
    return _SENT_WHAT[kind]


def sent_kind(path: str, *, data_folder: str | Path, home: str | Path | None, workspaces: Any, agent: str,
              task: str = "") -> str | None:
    """Why the file at the whole path `path` may not be sent to a chat in an Agent's answer or message, or None.

    A send hands the file to a person, where a read keeps it in the conversation: nothing in the data folder goes but
    the Agent's own scratch, a Task's scratch and its own media (`SENT_MEDIA`), and every spelling of the path, where
    its links lead included, must be one of those. Another Agent's home and a Workspace the Agent cannot read are
    refused too. `workspaces` is the store's list of Workspaces. The files the board keeps for `task`, the Task the
    Agent works on (`kanban/attachments/<task>/`), go too: the engine sends them from there (review 213)."""
    places = Places(data_folder, home=home)
    found = places.kind(path)
    if found == OWN and (places.sent_media(path) or places.task_files(path, task)):
        found = None
    if found is not None:
        return found
    return NOT_ITS_WORKSPACE if _strangers(path, workspaces, agent) else None


def _strangers(path: str, workspaces: Any, agent: str) -> bool:
    from .access import scope_for

    readable = scope_for(agent, workspaces).workspace_ids
    held = [(space.id, form) for space in workspaces if space.folder for form in _forms(space.folder)]
    for form in _forms(path):
        closest = folder_rules.workspace_of(form, held)
        if closest is not None and closest[0] not in readable:
            return True
    return False


# ── with Low switched off (send back 1 of review 194) ───────────────────────

LOW_OFF_HEADLINE = "A command with the safe level switched off"
_CUT = 300


@dataclass
class LowOff:
    """A key Agent's command, with the file that switches Low off there, that names D, a folder that holds it, or a
    place that cannot be told: `path` is the command, cut. It waits for the Owner."""

    path: str

    def headline(self) -> str:
        return LOW_OFF_HEADLINE

    def explained(self) -> str:
        return (
            f"{self.path}\nThe safe level for Agents' commands is switched off on this computer, and this command "
            "names Joyfillia's own folder, a folder that holds it, or a place JoyBot cannot tell. JoyBot cannot see "
            "what a program does there, so it waits for your yes."
        )

    def refusal(self) -> str:
        return (
            "JoyBot: the safe level for commands is switched off on this computer, and this command names Joyfillia's "
            "own folder or a place JoyBot cannot tell, so it is not run from here without the Owner. Tell the Owner "
            "what you wanted to do; do not try another way to do it."
        )


def low_off_held(kwargs: dict[str, Any], *, data_folder: str | Path, base: Callable[[], str | None]) -> LowOff | None:
    """With Low off (the off file in D, on Windows), a command that names D, a folder that holds it, or a word that
    cannot be told waits for the Owner: the reader is all that stands between it and the store then. None for any
    other call, and while Low is on. A check that fails holds the command."""
    tool_name, args = kwargs.get("tool_name"), kwargs.get("args")
    if tool_name == "process_manage":
        typed = args.get("data") if isinstance(args, dict) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (None, None)
    if tool_name != "terminal" or not isinstance(args, dict) or not system.is_windows():
        return None
    text = folder_rules._command_text(args)
    if not text:
        return None
    token = _UNTIL.set(_now() + WALK_S)
    try:
        if low_rules.is_on(data_folder):
            return None
        try:
            where = base()
        except Exception:
            where = None
        return LowOff(path=text[:_CUT]) if _reaches(text, args, where, Places(data_folder)) else None
    except Exception:
        return LowOff(path=text[:_CUT])
    finally:
        _UNTIL.reset(token)


def _reaches(text: str, args: dict, base: str | None, places: Places, *, as_given: bool = False) -> bool:
    """Whether a command names D, a folder that holds it, or a word whose place cannot be told, or runs in one."""
    if len(text) > vault_rules._LONGEST_COMMAND:
        return True
    workdir = args.get("workdir")
    given = None if as_given else _workdir_as_given(workdir, base)
    if given and _reaches(text, {**args, "workdir": given}, base, places, as_given=True):
        return True
    cwd = _whole(workdir.strip(), base) if isinstance(workdir, str) and workdir.strip() else base
    cwd = None if isinstance(cwd, _Unknown) else cwd
    for command in folder_rules._commands(text):
        if cwd is not None and places.kind(cwd) is not None:
            return True
        for word in [*command.named, *command.words]:
            for piece in _pieces(word):
                if not _worth_reading(piece, False):
                    continue
                whole = _whole(piece, cwd)
                if isinstance(whole, _Unknown):
                    return True
                if whole is not None and any(places.kind(one) for one in _candidates(whole)):
                    return True
                if any(places.kind(one) for one in (_as_written(spelled, cwd) for spelled in _spellings(piece)) if one):
                    return True  # the word as the program gets it (brief 229)
        if command.words and folder_rules._program(command.words[0]) in folder_rules._MOVERS:
            cwd = folder_rules._moved_to(command.words, cwd)
            if cwd is None:
                return True
    return False
