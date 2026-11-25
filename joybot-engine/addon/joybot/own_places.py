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
  (`folder._SETTINGS_READERS`) and is not pointed at it by an arrow. Any other program is refused: what it does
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

A pattern is matched here entry by entry against a clock (`WALK_S`): what cannot be looked at in time is not
checked, and the call is refused in the words for that (`NOT_CHECKED`, which tells the Agent to tell the Owner).

What it is not: a wall against a program the Agent writes and runs, or a path built inside one, or a link swapped
between this check and the run. The Low launcher and the labels stand there where they are on. When the file that
switches Low off is there, a key Agent's command that names D, a folder that holds it, or a place that cannot be
told waits for the Owner (`low_off_held`).
"""

from __future__ import annotations

import contextvars
import fnmatch
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import folder as folder_rules
from . import low as low_rules
from . import system
from . import vault as vault_rules
from . import witness as witness_rules
from .attach import ADDON_NAME

SECRET, OTHER, OWN, RUN, ABOVE = "secret", "other", "own", "run", "above"
_RANK = {SECRET: 5, OTHER: 4, OWN: 3, RUN: 2, ABOVE: 1}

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
MEDIA_READERS = {"vision_analyze": "image_url", "video_analyze": "video_url"}
"""The engine's readers that open a relative path from the engine's own folder (`tools/image_source.py`): that one
field is judged from there too, as a read (send back 2 of brief 211). On Windows the engine stands in D."""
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
_TELLING = (ADDON_NAME, low_rules.OFF_FILE, "brain.db", "auth.json", "auth.lock")
"""Names no ordinary project uses: a word that says one where it leads cannot be told is refused."""

READING_TOOLS = frozenset({"read_file", "search_files"})
WALKERS = frozenset({"search_files"})
SKILL_READERS = frozenset({"skill_view"})
"""Tools that read a file named below one of the Agent's skills (`file_path`, relative to the skill's folder)."""
SKILLS = "skills"
AGENT_FIELDS = frozenset({"profile"})
"""A field, of any tool, that names an Agent whose home the tool opens for it (the engine's `session_search` opens
that Agent's conversations). Also judged so: a session named `<Agent>/<id>` (`session_id`, the engine's
`@session:` link) and a chat to deliver to, `bot-chat:<Agent>`, in a field that says deliver (the engine's
`cronjob_manage`). A board's fields (`assignee`) are the board's: its tools say who may see what."""
_BOT_CHAT = re.compile(r"(?:^|,)\s*bot-chat\s*:\s*([^,]*)", re.IGNORECASE)
_SESSION_LINK = re.compile(r"^\s*@session:", re.IGNORECASE)
FILE_WRITERS = frozenset(folder_rules.WRITERS)
COMMAND_TOOLS = frozenset({"terminal", "process_manage"})
COMMAND_READERS = folder_rules._SETTINGS_READERS
CHANGERS = folder_rules._CHANGERS | folder_rules._FOLDER_WRITERS | frozenset({
    "icacls", "cacls", "takeown", "attrib", "set-acl", "chattr", "setfacl", "fsutil", "link", "subst", "compact",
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


def refusal_text(kind: str) -> str:
    return REFUSED.format(what=_WHAT[kind])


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


def _skill_key(name: str) -> bool:
    """Inside `skills/` (send back 2 of brief 211): the wide rule (`_sign_in`), with two let through, as the engine's
    own skills have them: a page or a script (`PAGE_ENDINGS`: `oauth-setup.md`), and a name with no ending (a folder)
    where the sign-in word is only part of a longer name (`mcp-oauth-remote-gateway/`, `1password/`). A key file's
    own name or ending is a key whatever it is."""
    if not _sign_in(name):
        return False
    if (name in KEY_FILES or name in HOME_KEYS or name.startswith(".env.") or name.endswith(KEY_ENDINGS)
            or _SSH_KEY.match(name)):
        return True
    _stem, dot, ending = name.rpartition(".")
    if dot:
        return ending not in PAGE_ENDINGS  # `.token`, `token.json.bak`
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


def _in_home(parts: list[str]) -> str | None:
    if _sign_in(parts[0]) or _top_key(parts[0]) or any(_store(part, BOARD_STORE) for part in parts) or _private(parts):
        return SECRET
    if _agents(parts):
        return None
    if any(word in parts[0] for word in COPIES):
        return SECRET  # copies of the home, keys with them (send back 2)
    if _board_log(parts):
        return SECRET  # a run's whole output, of whichever Agent ran it (send back 2 of brief 211)
    if parts[0] == SKILLS:
        keyed = any(_skill_key(part) for part in parts[1:])
    else:
        keyed = any(_sign_in(part) for part in parts[1:])
    return SECRET if keyed else OWN  # a key file at any depth (send back 2)


def _classify(parts: list[str], mine: tuple[str, ...] | None = None) -> str | None:
    """The kind of `parts` below D for the Agent whose home is `mine` (its parts below D; None: not known, and then
    every home is another's)."""
    if not parts:
        return ABOVE
    if parts[0] in (ADDON_NAME, low_rules.OFF_FILE.casefold()):
        return SECRET
    if parts[0] == TOOLS:
        return RUN
    if parts[0] == KANBAN:
        return _in_home(parts)  # the board's, shared by every Agent
    if parts[0] == PROFILES:
        if len(parts) <= 2:
            return ABOVE
        home, rest = tuple(parts[:2]), parts[2:]
    else:
        home, rest = (), parts
    kind = _in_home(rest)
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


class Places:
    """The list for one data folder, its spellings worked out once for a call."""

    def __init__(self, data_folder: str | Path, *, home: str | Path | None = None) -> None:
        self.data = str(data_folder)
        self.tops = _forms(self.data)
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
        if not path or "\x00" in path:
            return None
        found: str | None = None
        for form in _forms(path):
            for top in self.tops:
                parts = _parts_below(form, top)
                kind = _classify(parts, self.mine) if parts is not None else None
                if kind and (found is None or _RANK[kind] > _RANK[found]):
                    found = kind
            if any(_parts_below(form, run) is not None for run in self.runs) and (found is None or _RANK[RUN] > _RANK[found]):
                found = RUN
            if any(_parts_below(form, kept) is not None for kept in self.witnessed):
                found = SECRET  # the store's witness (`witness.py`)
            if found is None and _bare(form) in self.holders:
                found = ABOVE  # a folder that holds D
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
        field is judged by the Agent it names, not by its shape). With no caller known, every Agent is another."""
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
    """A word whose place cannot be told: a variable that is not set."""


def _filled(word: str) -> str:
    if word == "~" or word.startswith(("~/", "~\\")):
        word = os.path.expanduser("~") + word[1:]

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
    `file://`, a relative path included (`file://../x`). Any other word: itself."""
    if path[:5].casefold() != "file:":
        return [path]
    literal = path[7:] if path[:7].casefold() == "file://" else path[5:]
    return list(dict.fromkeys((_unfiled(path), literal)))


def _whole(word: str, cwd: str | None) -> str | None:
    """The whole path a word names, or None when it names none that can be judged (a switch, an address, a relative
    word with no known folder). An `_Unknown` when a variable in it is not set. A `file:` address is its path."""
    word = _unfiled(folder_rules._unprefixed(word))
    if not word or "://" in word or word.lower() in ("nul", "$null", "-") or word.startswith("/dev/"):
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


class _TooLate(Exception):
    """The patterns of one call could not be matched within `WALK_S`."""


_UNTIL: contextvars.ContextVar[float | None] = contextvars.ContextVar("joyfillia_own_places_until", default=None)


def _now() -> float:
    return time.monotonic()


def _in_time() -> None:
    until = _UNTIL.get()
    if until is not None and _now() > until:
        raise _TooLate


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
    """A pattern as the places it may take: what it matches now, and the list's own names its last part could be."""
    if not _PATTERN.search(path):
        return [path]
    _in_time()
    try:
        found, capped = _matches(path)
    except _TooLate:
        raise
    except Exception:
        found, capped = [], True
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


# ── the verdict on one call ──────────────────────────────────────────────────


def _named_strings(tool_name: object, args: object) -> list[tuple[str, bool]]:
    found: list[tuple[str, bool]] = []
    vault_rules._strings(args, found, 0, tool_name in vault_rules._COMMAND_TOOLS)
    return found


def refusal(
    tool_name: object, args: object, *, data_folder: str | Path, base: str | None,
    resolve: Callable[[str], str] | None = None, home: str | Path | None = None,
) -> str | None:
    """The words that refuse a tool call that would touch one of Joyfillia's own places, or None.

    `base` is the folder the work runs in (None: not known); `resolve` turns a path as a file tool names it into the
    whole path the tool would use; `home` is the calling Agent's own folder. A call past what is read
    (`vault._MOST_STRINGS`, `_DEEPEST`) is refused, never passed."""
    token = _UNTIL.set(_now() + WALK_S)
    try:
        return _refusal(tool_name, args, places=Places(data_folder, home=home), base=base, resolve=resolve)
    except _TooLate:
        return NOT_CHECKED
    finally:
        _UNTIL.reset(token)


def _refusal(tool_name: object, args: object, *, places: Places, base: str | None,
             resolve: Callable[[str], str] | None) -> str | None:
    if tool_name == "process_manage":
        typed = args.get("data") if isinstance(args, dict) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (tool_name, args)
    if tool_name == "terminal" and isinstance(args, dict):
        return _command_refusal(args, base, places)
    try:
        strings = _named_strings(tool_name, args)
    except vault_rules._TooMuch:
        return NOT_CHECKED
    if any(places.another_agent(name) for name in _agents_named(args)):
        return refusal_text(OTHER)  # another Agent's home, opened by the tool for it (send back 1 of brief 211)
    if tool_name in FILE_WRITERS:
        paths = folder_rules.named_paths(tool_name, args)
        return _file_refusal(paths, base, resolve, places, allowed=())
    if tool_name in READING_TOOLS:
        paths = [value for key, value in (args.items() if isinstance(args, dict) else []) if key in ("path", "file", "file_path") and isinstance(value, str)]
        found = _file_refusal(paths, base, resolve, places, allowed=(OWN, RUN, ABOVE))
        if found:
            return found
        if tool_name in WALKERS:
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
    media = args.get(MEDIA_READERS[tool_name]) if tool_name in MEDIA_READERS and isinstance(args, dict) else None
    if isinstance(media, str) and media.strip() and len(media) <= vault_rules._LONGEST_PATH:
        found = _file_refusal([media], base, resolve, places, allowed=(OWN, RUN, ABOVE), here=os.getcwd())
        if found:
            return found
    if tool_name in SKILL_READERS and isinstance(args, dict):
        found = _skill_file_refusal(args, places)
        if found:
            return found
    for text, command in strings:
        if command:
            if len(text) > vault_rules._LONGEST_COMMAND:
                return NOT_CHECKED
            words = [word for word in vault_rules._PATH_WORDS.findall(text) if _worth_reading(word, False)]
            if len(words) > vault_rules._MOST_PATH_WORDS:
                return NOT_CHECKED
            for word in words:
                kind = _word_kind(word, base, places, near=False)
                if kind:
                    return NOT_CHECKED if kind == "unknown" else refusal_text(kind)
        elif len(text) <= vault_rules._LONGEST_PATH and "\n" not in text and vault_rules._path_like(text):
            # A `file:` address is read as a path from the engine's own folder too; any other text only from here.
            here = os.getcwd() if text.lstrip()[:5].casefold() == "file:" else None
            found = _file_refusal([text], base, resolve, places, allowed=(ABOVE,), here=here)
            if found:
                return found
    return None


def _turned(path: str, base: str | None, resolve: Callable[[str], str] | None, here: str | None = None) -> list[str]:
    """The whole paths `path` may be: from `base`, and from `here` too when given; a `file:` address both as an
    address and as the engine reads it (what follows `file://`, send back 1 of brief 211)."""
    wholes = []
    for one in _unfiled_forms(path):
        for where in dict.fromkeys((base, here or base)):
            raw = _whole(one, where)
            if raw is not None and not isinstance(raw, _Unknown):
                wholes += _candidates(raw)
        if resolve is not None:
            try:
                wholes.append(resolve(one))
            except Exception:
                pass
    return wholes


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
        elif field == "session_id" and isinstance(value, str) and "/" in value:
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
                    if entry.is_symlink() or entry.is_junction():
                        kind = places.kind(entry.path)  # where it leads, every spelling
                    else:  # by its name below D: a walk of thousands stays within the clock
                        kind = _classify([*parts, _clean(entry.name)], places.mine) if parts is not None else None
                    if kind in (SECRET, OTHER):
                        return kind
                    try:
                        if entry.is_dir():
                            folders.append(entry.path)
                    except OSError:
                        continue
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
    if parts and _in_home([SKILLS, "", *parts]) == SECRET:
        return refusal_text(SECRET)
    for folder in places.skill_folders(args.get("name")):
        found = _file_refusal([os.path.join(folder, asked)], None, None, places, allowed=(OWN, RUN, ABOVE))
        if found:
            return found
    return None


def _file_refusal(paths: list[str], base: str | None, resolve: Callable[[str], str] | None, places: Places,
                  *, allowed: tuple[str, ...], here: str | None = None) -> str | None:
    for path in paths:
        if not isinstance(path, str) or not path.strip():
            continue
        if isinstance(_whole(path, base), _Unknown) and _telling(path):
            return NOT_CHECKED
        for whole in _turned(path.strip(), base, resolve, here):
            kind = places.kind(whole)
            if kind and kind not in allowed:
                return refusal_text(kind)
    return None


def _word_kind(word: str, cwd: str | None, places: Places, *, near: bool) -> str | None:
    """The kind of place one word names: one of the kinds, 'unknown' when it cannot be told and says a telling name,
    or None."""
    if not _worth_reading(word, near):
        return None
    whole = _whole(word, cwd)
    if isinstance(whole, _Unknown):
        return "unknown" if _telling(word) else None
    if whole is None:
        return "unknown" if cwd is None and _telling(word) else None
    best: str | None = None
    for one in _candidates(whole):
        kind = places.kind(one)
        if kind and (best is None or _RANK[kind] > _RANK[best]):
            best = kind
    return best


def _pieces(word: str) -> list[str]:
    """A word, and the paths inside it when it is more than a path (`open(r'C:/x','w')`, `--db=x`)."""
    inner = [piece for piece in vault_rules._PATH_WORDS.findall(word) if piece != word]
    return [word, *inner]


def _strongest(kinds) -> str | None:
    best = None
    for kind in kinds:
        if kind == "unknown":
            return kind
        if kind and (best is None or _RANK[kind] > _RANK[best]):
            best = kind
    return best


def _command_refusal(args: dict, base: str | None, places: Places) -> str | None:
    text = folder_rules._command_text(args)
    if not text:
        return None
    if len(text) > vault_rules._LONGEST_COMMAND:
        return NOT_CHECKED
    if _ENGINE_HOME.search(text):
        return ENGINE_REFUSED
    workdir = args.get("workdir")
    cwd = base
    if isinstance(workdir, str) and workdir.strip():
        cwd = _whole(workdir.strip(), base)
        if isinstance(cwd, _Unknown):
            cwd = None
    acting = _acting_find(text, cwd, places)
    if acting:
        return acting
    text = _find_ended(text)
    for command in folder_rules._commands(text):
        words = command.words
        for place in command.named:  # a GIT_DIR or GIT_CONFIG… given with it
            kind = _word_kind(place, cwd, places, near=True)
            if kind:
                return NOT_CHECKED if kind == "unknown" else refusal_text(kind)
        if not words:
            continue
        program = folder_rules._program(words[0])
        engine = _engine_args(words)
        if engine is not None and not engine_allowed(engine):
            return ENGINE_REFUSED
        if program in folder_rules._MOVERS:
            cwd = folder_rules._moved_to(words, cwd)  # what follows is read from there; None: it cannot be told
            continue
        near = cwd is not None and places.kind(cwd) is not None
        if near and places.inside(cwd) and folder_rules._unpacks_here(program, words):
            return refusal_text(places.kind(cwd) or ABOVE)
        for word, arrow in [(words[0], False), *folder_rules._pointed(words)]:
            kind = _strongest(_word_kind(one, cwd, places, near=near) for one in _pieces(word))
            if kind is None:
                continue
            if kind == "unknown":
                return NOT_CHECKED
            if kind in (SECRET, OTHER):
                return refusal_text(kind)
            if kind == OWN and (arrow or program not in COMMAND_READERS):
                return refusal_text(kind)
            if kind == RUN and (arrow or program in CHANGERS) and word is not words[0]:
                return refusal_text(kind)
            if kind == ABOVE and word is not words[0] and (arrow or _takes_away(program, words, word)):
                return refusal_text(kind)
    return None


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


_FIND = re.compile(r"(?:^|[\s;&|(])find(?:\.exe)?\s+(?P<rest>[^;&|]*)", re.IGNORECASE)


_FIND_END = re.compile(r"(?P<clause>\s-(?:exec|execdir|ok|okdir)\s[^;&|]*?\s)\\;")


def _find_ended(text: str) -> str:
    """`find`'s own end of an `-exec` clause (`\\;`) written as the plain `;` the shell hands it: on Windows the
    backslash was read as the drive's root, a folder that holds the data folder, and an ordinary
    `find . -exec rm {} \\;` was refused. Only that end sign, in a line that runs `find`; a place named inside the
    clause is still judged, and so is where the walk starts (`_acting_find`)."""
    if not _FIND.search(text):
        return text
    return _FIND_END.sub(lambda found: found.group("clause") + ";", text)

def _acting_find(text: str, cwd: str | None, places: Places) -> str | None:
    """`find` that deletes or runs a program on what it walks (`-delete`, `-exec … {}`), started in one of the
    places: the command words (`folder._commands`) hand on only the program it runs, so the walk is judged here."""
    for found in _FIND.finditer(text):
        words = found.group("rest").split()
        if not any(word.casefold() in _FIND_ACTS for word in words):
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
          base: Callable[[], str | None], resolve: Callable[[], Callable[[str], str] | None]) -> str | None:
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


def _reaches(text: str, args: dict, base: str | None, places: Places) -> bool:
    """Whether a command names D, a folder that holds it, or a word whose place cannot be told, or runs in one."""
    if len(text) > vault_rules._LONGEST_COMMAND:
        return True
    workdir = args.get("workdir")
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
        if command.words and folder_rules._program(command.words[0]) in folder_rules._MOVERS:
            cwd = folder_rules._moved_to(command.words, cwd)
            if cwd is None:
                return True
    return False
