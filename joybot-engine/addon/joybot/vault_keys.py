"""Keys moved into the Vault (stage 5, phase 7): which engine keys live in the Vault, and how the engine gets them.

The keys are the model keys of the four providers `keycheck.py` knows and the AgentMail key. Each Agent keeps its
own in its own `.env` file, which a program at Low can read. "Move them into the Vault" (`Keys.move`) keeps each
one in the Vault, reads it back, compares fingerprints in memory, and only then takes its line out of the file.
"Put them back" (`Keys.put_back`) writes each line back, reads it back the same way, and only then forgets it in
the Vault. A run stopped half way leaves every key in the file, in the Vault, or in both; never in neither.

The engine reads the keys through a secret source the add-on registers (`VaultSource`, `joybot_vault`): when an
Agent's home starts, it asks the Vault for that Agent's keys. It beats a line left in the file
(`override_existing`, brief 145), gives nothing for a key the Vault does not hold (no fallback to the file), and
never raises. The engine reads a source once per process per home, so after a move or a put back the door
resets that cache in the gateway's own process (`engine_refresh`).

The `.env` lines are written with the engine's own writers (`remove_env_value`, `save_env_value`), not through
`DELETE /api/env`: behind that door the engine also marks the provider's `env:` source as suppressed
(`hermes_cli/credential_lifecycle.py`), and would then ignore the key the Vault hands it. Each write runs under
that Agent's home and a secret scope of its own, so it never reaches another Agent's environment.

Nothing here writes a key, or its fingerprint, to a log, an answer, an error or a file but the Vault and `.env`.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import threading
import time
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

from agent.secret_sources.base import ErrorKind, FetchResult, SecretSource

from . import in_time
from .attach import (
    ADDON_NAME, VAULT_START, agent_homes, brain_root, place_vault_start, read_settings, remove_vault_start,
    vault_start_on,
)
from .keycheck import KEY_NAMES as MODEL_KEY_NAMES
from .keycheck import PROVIDERS as KEYCHECK_PROVIDERS
from .store import BrainStore
from .vault import FOLDER, NOT_COUNTED, NotCounted, NotSafe, Vault, VaultRefused

SOURCE_NAME = VAULT_START
"""The source's name in the engine, and its section under `secrets:` in each Agent's settings."""
MAIL_KEY = "AGENTMAIL_API_KEY"
KEY_NAMES: tuple[str, ...] = (*MODEL_KEY_NAMES, MAIL_KEY)
COMPANY = "default"
"""The first Agent, whose folder is the data folder itself: its keys are the Company's."""

_LABELS = {
    "OPENROUTER_API_KEY": "OpenRouter key",
    "ANTHROPIC_API_KEY": "Anthropic key",
    "OPENAI_API_KEY": "OpenAI key",
    "GOOGLE_API_KEY": "Google key",
    "GEMINI_API_KEY": "Gemini key",
    MAIL_KEY: "AgentMail key",
}

MOVED = "In the Vault."
PUT_BACK = "Back in its old file."
DIFFERENT_IN_VAULT = ("“{name}” in the Vault holds another key, so this one stayed in its old file. Change or "
                      "remove “{name}” in the Vault first.")
NOT_A_KEY = "“{name}” in the Vault is not a key, so this one stayed in its old file."
NOT_THE_SAME = "The Vault did not give this key back the same, so it stayed in its old file."
STILL_IN_FILE = "This key is in the Vault, but its line could not be taken out of the old file."
DIFFERENT_IN_FILE = ("The old file already holds another key under this name, so “{name}” stays in the Vault. "
                     "Remove one of the two first.")
NOT_WRITTEN = "This key could not be written back to its old file, so it stays in the Vault."
UNREADABLE = "“{name}” in the Vault could not be read, so this Agent thinks without it. Use “Change” in the Vault."
NOT_OPENED = "Joyfillia's Vault could not be opened, so no key came from it."
REMEDY = "Open the Vault in Joyfillia and use “Change”, or press “Put them back”."
NOT_SWITCHED = "This Agent's folder could not be changed, so its keys stayed in its old file."
ALREADY_MOVING = "Joyfillia is already moving the keys. Wait until it has finished, then press again."
IN_SETTINGS = ("This Agent's settings hold their own {name}, which the engine would use before the Vault's, so this "
               "key stayed in its old file. Take the api_key line for it out of that Agent's settings, then press "
               "again.")
# Brief 179: an api_key in the settings Move cannot match to a provider may be any of them, and settings that cannot
# be read tell nothing: that Agent's keys stay where they are, and its turns wait.
SETTINGS_UNKNOWN = ("This Agent's settings hold an api_key for a provider Joyfillia cannot tell, which the engine may "
                    "use before the Vault's, so this Agent's model keys stayed in their old file. Name the provider "
                    "of that api_key in its settings, or take the line out, then press again.")
SETTINGS_UNREAD = ("This Agent's settings (its config.yaml) could not be read, so Joyfillia cannot tell where its keys "
                   "are read from.")
MOVE_SETTINGS_UNREAD = SETTINGS_UNREAD + " Its keys stayed in their old file: correct that file, then press again."
TURN_SETTINGS_UNREAD = SETTINGS_UNREAD + " This message was not sent: correct that file, then send it again."
TURN_CANNOT_CHECK = ("Joyfillia could not check this Agent's keys, so this message was not sent. Send it again in a "
                     "moment; if this keeps happening, restart Joyfillia.")
# Send backs 1 and 2 (review 165): the engine reads an Agent's old file before anything else, so a line there beside
# a key the Vault holds would win. Where that Agent's keys moved, a copy of the Vault's own key is taken out; a line
# with another key is never deleted: that Agent's turns wait and the Owner decides.
TURN_TWO_KEYS = ("This Agent's old file holds a key different from the one in Joyfillia's Vault under the same name, "
                 "so this message was not sent. The Owner has been told and chooses which one stays.")
TURN_NO_KEY = ("A key in this Agent's old file could not be taken out, so this Agent has no key for now and this "
               "message was not sent. The Owner has been told.")
TURN_WAIT = "Joyfillia is checking this Agent's keys. Send the message again in a moment."
LEFTOVER_TAKEN_OUT = ("A copy of a key in the Vault was found in the old file of {agent}. Joyfillia took the line "
                      "out: the Vault's key is the one used.")
LEFTOVER_STUCK = ("A key in the old file of {agent} could not be taken out, so that Agent has no key until it is. "
                  "Joyfillia tries again before each of its turns.")
LEFTOVER_DIFFERENT = ("The old file of {agent} holds a key different from the one in the Vault under the same name, so "
                      "that Agent's messages wait. Type the right key on the AI accounts page, or remove the "
                      "Vault's one.")
_LOCK = "vault-keys.lock"
HOOK_SECONDS = in_time.LIMIT_S  # the guard's one limit for a hook (brief 183)
"""The most a check before a turn or after a tool call takes: the engine drops a hook after 30 seconds and lets the
turn go. When the check cannot finish in time, the turn is held."""
_HOOK_LOCK_SECONDS = 1.5
_HOOK_BUSY_MS = in_time.BUSY_MS
_PRESS_WAIT_SECONDS = 2.0
_TYPED_WAIT_SECONDS = 10.0
_PROVIDERS = {
    "OPENROUTER_API_KEY": {"openrouter"},
    "ANTHROPIC_API_KEY": {"anthropic"},
    "OPENAI_API_KEY": {"openai", "openai-api"},
    "GOOGLE_API_KEY": {"gemini", "google"},
    "GEMINI_API_KEY": {"gemini", "google"},
}
"""The engine's names for each key's provider, written in small letters."""
_UNNAMED = {"", "auto", "custom", "main"}
"""What a section may say for its provider without naming one: its api_key is then told by its address alone."""


def entry_name(agent_id: str, key_name: str) -> str:
    """The Vault's name for one Agent's key: the Company's plain ("OpenRouter key"), another Agent's with its id."""
    label = _LABELS[key_name]
    return label if agent_id == COMPANY else f"{label} ({agent_id})"


def _host(address: object) -> str:
    if not isinstance(address, str) or not address.strip():
        return ""
    address = address.strip()
    try:
        return urlsplit(address if "://" in address else f"//{address}").hostname or ""  # always in small letters
    except ValueError:
        return ""  # an address that cannot be read tells nothing


def _by_address(address: object) -> set[str] | None:
    """The keys of the provider at that address; an empty set for an address of another provider; None for none."""
    host = _host(address)
    if not host:
        return None
    return {key for provider in KEYCHECK_PROVIDERS.values() for key in provider.key_names
            if _host(provider.url) == host}


def _keys_of(section: dict, name: object, address: object) -> set[str] | None:
    """Which keys an api_key in that section stands for: by its key_env, then the provider it names (its own, or
    its name under `providers` or `custom_providers`), compared without case, then its address. None when that
    cannot be told: no provider named, or a custom one, and no address."""
    key_env = section.get("key_env")
    if isinstance(key_env, str) and key_env.strip():
        return {key_env.strip()} & set(_PROVIDERS)
    names = {one.strip().lower() for one in (name, section.get("provider")) if isinstance(one, str)}
    named = {key for key, providers in _PROVIDERS.items() if names & providers}
    if named:
        return named
    by_address = _by_address(address)
    if by_address is not None:
        return by_address
    provider = section.get("provider")
    provider = provider.strip().lower() if isinstance(provider, str) else ""
    if name is None and provider not in _UNNAMED and not provider.startswith("custom"):
        return set()  # a provider the engine knows by that name, with a key of its own
    return None


def settings_keys(home: Path) -> set[str] | None:
    """The model keys an api_key in that Agent's settings stands for, which the engine ranks above the Vault: under
    `model`, `auxiliary.*`, `custom_providers` or `providers.<id>` (the places the engine's own clean-up reads),
    `delegation`, `fallback_model` or `fallback_providers`. Settings that are no mapping raise, like unreadable ones. None
    when an api_key's provider cannot be told: it may stand for any of them. Raises when the settings cannot be read.
    Read only; no value is kept."""
    settings = read_settings(Path(home), strict=True)

    def entries(value: object) -> list[tuple[object, object]]:
        return list(value.items()) if isinstance(value, dict) else [
            (one.get("name") if isinstance(one, dict) else None, one) for one in value] if isinstance(value, list) else []

    def one_or_many(value: object) -> list:
        return [value] if isinstance(value, dict) else list(value) if isinstance(value, list) else []

    # (name, section, the fields that hold a key, the field that holds its address). In the keyed `providers`,
    # `api` is the address, not a key (the engine's clean-up); elsewhere it is an older name for api_key.
    places = [(None, settings.get("model"), ("api_key", "api"), "base_url"),
              *((None, one, ("api_key", "api"), "base_url") for _name, one in entries(settings.get("auxiliary"))),
              *((name, one, ("api_key", "api"), "base_url") for name, one in entries(settings.get("custom_providers"))),
              *((name, one, ("api_key",), "api") for name, one in entries(settings.get("providers"))),
              # One section or a list of them; their provider may be empty (delegation: the parent's).
              *((None, one, ("api_key",), "base_url") for place in ("delegation", "fallback_model", "fallback_providers")
                for one in one_or_many(settings.get(place)))]
    found: set[str] = set()
    for name, section, fields, address in places:
        if not isinstance(section, dict) or not any(
                isinstance(section.get(field), str) and section[field].strip() for field in fields):
            continue
        keys = _keys_of(section, name, section.get(address) or section.get("base_url"))
        if keys is None:
            return None
        found |= keys
    return found


def _same(one: str, other: str) -> bool:
    """Whether two keys are the same, by fingerprints compared in memory and never kept."""
    return hmac.compare_digest(hashlib.sha256(one.encode("utf-8")).digest(),
                               hashlib.sha256(other.encode("utf-8")).digest())


def _agent_of(root: Path, home: Path) -> str | None:
    wanted = Path(home).resolve()
    return next((agent for agent, folder in agent_homes(root).items() if folder.resolve() == wanted), None)


def _vault_kept(root: Path) -> bool:
    return (Path(root) / ADDON_NAME / FOLDER).is_dir()


def _try_lock(handle) -> bool:
    handle.seek(0)
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _unlock(handle) -> None:
    handle.seek(0)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def holding(root: Path, *, wait: float):
    """One move of keys at a time, in every process of this data folder: a lock file in the add-on's own folder,
    held for the whole run. Refused with ALREADY_MOVING when another run holds it longer than `wait` seconds."""
    folder = Path(root) / ADDON_NAME
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / _LOCK, "a+b") as handle:
        deadline = time.monotonic() + wait
        while not _try_lock(handle):
            if time.monotonic() >= deadline:
                raise VaultRefused(ALREADY_MOVING)
            time.sleep(0.05)
        try:
            yield
        finally:
            _unlock(handle)


@dataclass(frozen=True)
class Leftover:
    """A line found in an Agent's old file for a key the Vault holds: whether it held the Vault's own value, and
    whether it is gone now."""

    agent: str
    key: str
    same: bool
    removed: bool


@dataclass(frozen=True)
class Step:
    """What happened to one Agent's key: its name, never its value."""

    agent: str
    key: str
    moved: bool
    why: str

    def as_dict(self) -> dict:
        return asdict(self)


# ── the old files, through the engine's own reader and writers ────────────────────────────


class EngineEnv:
    """One Agent's `.env`, read with the engine's one tokenizer and written with its own writers."""

    @staticmethod
    @contextmanager
    def _in(home: Path):
        """That Agent's home, and a secret scope of its own: the engine then publishes a write to the process
        environment only for the home the process was started on, and never another Agent's line there."""
        from agent.secret_scope import reset_secret_scope, set_secret_scope
        from hermes_constants import reset_hermes_home_override, set_hermes_home_override

        home_token = set_hermes_home_override(str(home))
        scope_token = set_secret_scope({}, profile_home=str(home))
        try:
            yield
        finally:
            reset_secret_scope(scope_token)
            reset_hermes_home_override(home_token)

    def read(self, home: Path) -> dict[str, str]:
        from agent.secret_scope import load_env_file

        return load_env_file(Path(home) / ".env")

    def remove(self, home: Path, name: str) -> None:
        from hermes_cli.config import remove_env_value

        with self._in(home):
            remove_env_value(name)

    def write(self, home: Path, name: str, value: str) -> None:
        from hermes_cli.config import save_env_value

        with self._in(home):
            save_env_value(name, value)


def _switch_source(home: Path, on: bool) -> bool:
    """The piece that puts the source in place at the engine's start, in that Agent's folder and switched on in
    its settings, or taken away (`attach.py` does the placing)."""
    return place_vault_start(home) if on else remove_vault_start(home)


def moved(home: Path) -> bool:
    """Whether that Agent's keys are read from the Vault."""
    return vault_start_on(home)


def _process_home() -> Path | None:
    """The home the engine process started on (the first Agent's, as the app starts it); None when it cannot tell.
    The engine reads that home's keys once for the whole process and every other Agent's per turn."""
    try:
        from hermes_constants import get_process_hermes_home

        return Path(get_process_hermes_home()).resolve()
    except Exception:
        return None


def engine_refresh(homes: Iterable[Path]) -> bool:
    """Make the engine read the source again in this process (the gateway's, where the doors run): its cache is
    reset for each home; the home the process started on is loaded again as the engine itself does after its
    plugins are found, and another Agent's is only hydrated, which never touches the process environment.
    False when any of it could not be done: then the change is seen at the next start."""
    try:
        from hermes_cli import env_loader
        from hermes_constants import reset_hermes_home_override, set_hermes_home_override
    except Exception:
        return False
    launch = _process_home()
    if launch is None:
        return False
    every = True
    for home in homes:
        token = None
        try:
            token = set_hermes_home_override(str(home))
            env_loader.reset_secret_source_cache(home)
            if Path(home).resolve() == launch:
                env_loader.load_hermes_dotenv(hermes_home=home)
            else:
                env_loader.hydrate_profile_secret_sources(home)
        except Exception:
            every = False
        finally:
            if token is not None:
                reset_hermes_home_override(token)
    return every


# ── Move and Put back ─────────────────────────────────────────────────────────────────────


class Keys:
    """The engine keys of the data folder `root`, whose store is `store`."""

    def __init__(self, store: BrainStore, root: Path, *, env: EngineEnv | None = None,
                 refresh: Callable[[Iterable[Path]], bool] | None = None) -> None:
        self._store = store
        self._root = Path(root)
        self._env = env or EngineEnv()
        self._refresh = refresh
        self.refreshed = True

    def _homes(self) -> dict[str, Path]:
        return agent_homes(self._root)

    def _in_file(self, home: Path) -> dict[str, str]:
        return {name: value for name, value in self._env.read(home).items() if name in KEY_NAMES and value.strip()}

    def _done(self, homes: list[Path]) -> None:
        refresh = self._refresh or engine_refresh
        self.refreshed = bool(refresh(homes)) if homes else True

    def counts(self) -> dict[str, int]:
        """How many keys are still in an old file, and how many of the Agents' keys are in the Vault."""
        vault = Vault(self._store)
        names = {entry.name for entry in vault.entries() if entry.kind == "key"}
        in_files = in_vault = 0
        for agent, home in self._homes().items():
            in_files += len(self._in_file(home))
            in_vault += sum(entry_name(agent, key) in names for key in KEY_NAMES)
        return {"in_old_files": in_files, "in_vault": in_vault}

    def move(self) -> list[Step]:
        """Every Agent's keys from its old file into the Vault. One run at a time (`holding`): a press waits a moment
        for a check that holds the lock, then is told the keys are already moving."""
        with holding(self._root, wait=_PRESS_WAIT_SECONDS):
            vault, steps, touched = Vault(self._store), [], []
            for agent, home in self._homes().items():
                found = self._in_file(home)
                try:
                    in_settings = settings_keys(home)  # the engine would read a settings key first
                except Exception:
                    steps.extend(Step(agent, key, False, MOVE_SETTINGS_UNREAD) for key in found)
                    found.clear()
                    continue
                for key in [key for key in found if key in _PROVIDERS and (in_settings is None or key in in_settings)]:
                    why = SETTINGS_UNKNOWN if in_settings is None else IN_SETTINGS.format(name=_LABELS[key])
                    steps.append(Step(agent, key, False, why))
                    found.pop(key)
                if not found:
                    continue
                try:
                    place_vault_start(home)  # before any line leaves the file
                except Exception:
                    steps.extend(Step(agent, key, False, NOT_SWITCHED) for key in found)
                    found.clear()
                    continue
                touched.append(home)
                try:
                    steps.extend(self._move_one(vault, agent, home, key, value) for key, value in found.items())
                finally:
                    found.clear()
                if not self._holds(vault, agent):
                    _switch_source(home, False)  # nothing of it went in (a Vault that cannot be shut): as it was
            self._done(touched)
            return steps

    def _holds(self, vault: Vault, agent: str) -> bool:
        """Whether the Vault holds any of that Agent's engine keys."""
        kept = {entry.name for entry in vault.entries() if entry.kind == "key"}
        return any(entry_name(agent, key) in kept for key in KEY_NAMES)

    def _move_one(self, vault: Vault, agent: str, home: Path, key: str, value: str) -> Step:
        name = entry_name(agent, key)
        try:
            kept = vault.entry(name)
        except LookupError:
            kept = None
        if kept is not None and kept.kind != "key":
            return Step(agent, key, False, NOT_A_KEY.format(name=name))
        if kept is None:
            try:
                vault.add(name, "key", value)
            except VaultRefused as refused:
                return Step(agent, key, False, str(refused))
        why = None
        try:
            back = vault.for_secret_source(name)
        except NotCounted as refused:
            back, why = None, str(refused)  # not compared: the record of hand-overs was not kept, said as it is
        except (VaultRefused, LookupError):
            back = None
        if back is None or not _same(back, value):
            if kept is None:
                vault.remove(name)  # a copy that is not the same, or not checked, is not kept
                return Step(agent, key, False, why or NOT_THE_SAME)
            return Step(agent, key, False, why or DIFFERENT_IN_VAULT.format(name=name))
        self._env.remove(home, key)
        if key in self._in_file(home):
            return Step(agent, key, False, STILL_IN_FILE)
        return Step(agent, key, True, MOVED)

    def put_back(self) -> list[Step]:
        """Every Agent's key in the Vault back into its old file, and forgotten in the Vault. One run at a time."""
        with holding(self._root, wait=_PRESS_WAIT_SECONDS):
            vault, steps, touched = Vault(self._store), [], []
            kept = {entry.name for entry in vault.entries() if entry.kind == "key"}
            for agent, home in self._homes().items():
                mine = [key for key in KEY_NAMES if entry_name(agent, key) in kept]
                if not mine:
                    continue
                touched.append(home)
                steps.extend(self._put_back_one(vault, agent, home, key) for key in mine)
                if not self._holds(vault, agent):
                    _switch_source(home, False)
            self._done(touched)
            return steps

    def _put_back_one(self, vault: Vault, agent: str, home: Path, key: str) -> Step:
        name = entry_name(agent, key)
        try:
            value = vault.for_secret_source(name)
        except VaultRefused as refused:
            return Step(agent, key, False, str(refused))
        current = self._env.read(home).get(key)
        if current and current.strip() and not _same(current, value):
            return Step(agent, key, False, DIFFERENT_IN_FILE.format(name=name))
        if current is None or not _same(current, value):
            self._env.write(home, key, value)
        back = self._env.read(home).get(key)
        if back is None or not _same(back, value):
            return Step(agent, key, False, NOT_WRITTEN)
        vault.remove(name)
        return Step(agent, key, True, PUT_BACK)

    # ── a key typed on the AI accounts page or in Settings, once keys are moved ──────────────

    def _agent(self, agent: object, key: object) -> tuple[str, Path, str]:
        if not isinstance(key, str) or key not in KEY_NAMES:
            raise VaultRefused("That is not one of the keys Joyfillia keeps for the engine.")
        home = self._homes().get(agent) if isinstance(agent, str) else None
        if home is None:
            raise LookupError("There is no such Agent.")
        return agent, home, key

    def where(self, agent: str) -> dict:
        """Whether that Agent's keys are read from the Vault, and which of its keys the Vault holds (names only)."""
        home = self._homes().get(agent) if isinstance(agent, str) else None
        if home is None:
            raise LookupError("There is no such Agent.")
        kept = {entry.name for entry in Vault(self._store).entries() if entry.kind == "key"}
        return {"moved": moved(home),
                "in_vault": [key for key in KEY_NAMES if entry_name(agent, key) in kept]}

    def save(self, agent: str, key: str, value: str) -> str:
        """Keep a key the Owner typed where the engine reads it: in the Vault when that Agent's keys are moved (its
        switch is on: "vault"), else nothing is written here and the caller saves it in the old file as before
        ("file"). A line left in the old file under that name is taken out, so it can never be read instead."""
        agent, home, key = self._agent(agent, key)
        with holding(self._root, wait=_TYPED_WAIT_SECONDS):
            if not moved(home):
                return "file"
            vault, name = Vault(self._store), entry_name(agent, key)
            try:
                kept = vault.entry(name)
            except LookupError:
                kept = None
            if kept is not None and kept.kind != "key":
                raise VaultRefused(NOT_A_KEY.format(name=name))
            if kept is None:
                vault.add(name, "key", value)
            else:
                vault.change(name, value)
            if not _same(vault.for_secret_source(name), value):
                raise VaultRefused(NOT_THE_SAME)
            if key in self._in_file(home):
                self._env.remove(home, key)
            self._done([home])
            return "vault"

    def forget(self, agent: str, key: str) -> str:
        """Remove a key the Owner asked to remove: from the Vault when it is that Agent's keys' place ("vault"),
        with any line left in the old file; else "file", and the caller removes it from the old file as before."""
        agent, home, key = self._agent(agent, key)
        with holding(self._root, wait=_TYPED_WAIT_SECONDS):
            if not moved(home):
                return "file"
            vault, name = Vault(self._store), entry_name(agent, key)
            try:
                if vault.entry(name).kind == "key":
                    vault.remove(name)
            except LookupError:
                pass
            if key in self._in_file(home):
                self._env.remove(home, key)
            self._done([home])
            return "vault"

    def refresh_for(self, name: str) -> bool | None:
        """After an engine key's entry was changed in the Vault: take a line left for it in the old file out, and
        make the engine read it again for its Agent. None when the entry is not one of the Agents' keys."""
        for agent, home in self._homes().items():
            if any(entry_name(agent, key) == name for key in KEY_NAMES):
                self.leftovers([home])
                self._done([home])
                return self.refreshed
        return None

    # ── a line in an old file beside a key the Vault holds (send backs 1 and 2, review 165) ──

    def leftovers(self, homes: Iterable[Path], *, wait: float = _PRESS_WAIT_SECONDS,
                  tell: bool = True) -> list[Leftover]:
        """Look at those Agents' old files for lines under a name the Vault holds, under the one lock. Only where that
        Agent's keys moved (its switch is on), and only a line holding exactly the Vault's own value, is taken out,
        with the writer the move uses, and the file read again. A line with another key is never deleted: it is
        found, and the Owner decides. With the switch off nothing is touched: the old file is that Agent's place."""
        found: list[Leftover] = []
        looked: set[str] = set()
        with holding(self._root, wait=wait):
            vault = Vault(self._store)
            kept = {entry.name for entry in vault.entries() if entry.kind == "key"}
            by_home = {Path(home).resolve(): agent for agent, home in self._homes().items()}
            for home in homes:
                agent = by_home.get(Path(home).resolve())
                if agent is None or not moved(home):
                    continue
                looked.add(agent)
                lines = self._in_file(home)
                for key, value in lines.items():
                    name = entry_name(agent, key)
                    if name not in kept:
                        continue
                    try:
                        same = vault.is_same_key(name, value)  # compared, not handed over: no count, no write
                    except (VaultRefused, LookupError):
                        same = False  # cannot be compared: never deleted
                    if not same:
                        found.append(Leftover(agent, key, False, False))
                        continue
                    try:
                        self._env.remove(home, key)
                    except Exception:
                        pass
                    found.append(Leftover(agent, key, True, key not in self._in_file(home)))
                lines.clear()
        gone = {one.agent for one in found if one.removed}
        if gone:
            # The engine's writer also takes the name out of the process environment for the home the process
            # started on: the source is read again, so that Agent has the Vault's key, not none.
            homes_by_agent = self._homes()
            self._done(sorted({homes_by_agent[agent] for agent in gone}, key=str))
        for agent in looked - {one.agent for one in found if not one.removed}:
            _TOLD.difference_update({(str(self._root), agent, "two"), (str(self._root), agent, "stuck")})
        if tell:
            self.tell(found)
        return found

    def tell(self, found: list[Leftover]) -> None:
        """For your info: a line taken out each time; two different keys, or a line that cannot be taken out, once
        until it is settled. No value is in any note."""
        from .inbox import Inbox

        for agent in sorted({one.agent for one in found}):
            mine = [one for one in found if one.agent == agent]
            kind = "two" if any(not one.same for one in mine) else "stuck" if any(not one.removed for one in mine) \
                else "out"
            told = (str(self._root), agent, kind)
            if told in _TOLD:
                continue
            words = {"two": LEFTOVER_DIFFERENT, "stuck": LEFTOVER_STUCK, "out": LEFTOVER_TAKEN_OUT}[kind]
            try:
                Inbox(self._store).add_note("key", words.format(agent=_shown(agent)), agent=agent)
            except Exception:
                continue  # the note may be lost; the hold is the caller's answer
            if kind != "out":
                _TOLD.add(told)


_TOLD: set[tuple[str, str, str]] = set()
"""What the Owner was told of in this process and is not settled yet: once, not at every turn."""


def _shown(agent: str) -> str:
    return "the first Agent" if agent == COMPANY else agent


def _engine_lines(home: Path) -> bool:
    """Whether that Agent's old file holds any line for an engine key (read without opening the store)."""
    try:
        return any(name in KEY_NAMES and value.strip() for name, value in EngineEnv().read(home).items())
    except Exception:
        return False


def _sweep_in_time(root: Path, homes: list[Path]) -> tuple[list[Leftover] | None, str | None]:
    """The sweep, for a hook, in at most HOOK_SECONDS: (what it found, None), or (None, the hold to answer) when it
    could not finish in time. It runs on a thread of its own with the store opened for short waits; the answer
    comes as soon as the lines are settled, and the note is written after it, and may be lost."""
    deadline = time.monotonic() + HOOK_SECONDS
    box: dict = {}
    settled = threading.Event()

    def work() -> None:
        try:
            store = BrainStore(Path(root) / ADDON_NAME, attempts=1, busy_ms=_HOOK_BUSY_MS)
        except Exception:
            box["hold"] = TURN_WAIT
            settled.set()
            return
        try:
            keys = Keys(store, root)
            box["found"] = keys.leftovers(homes, wait=_HOOK_LOCK_SECONDS, tell=False)
            settled.set()
            keys.tell(box["found"])
        except VaultRefused:
            box["hold"] = TURN_WAIT  # a move or a put back holds the lock: its lines are leaving or coming back
        except Exception:
            box["hold"] = TURN_NO_KEY
        finally:
            settled.set()
            store.close()

    worker = threading.Thread(target=work, name="joyfillia-vault-keys-sweep", daemon=True)
    worker.start()
    if not settled.wait(max(0.0, deadline - time.monotonic())) or "found" not in box:
        return None, box.get("hold", TURN_WAIT)  # never "go" when it could not finish
    worker.join(max(0.0, deadline - time.monotonic()))  # the note, if there is time for it
    return box["found"], None


def _moved_or_none(home: Path) -> bool | None:
    """Whether that Agent's keys are read from the Vault; None when its settings cannot be read: cannot tell."""
    try:
        return moved(home)
    except Exception:
        return None


def before_turn(home: Path) -> str | None:
    """Before an Agent's turn (the guard's `pre_llm_call`): None when it may go. Where that Agent's keys moved, a
    copy of the Vault's own key in its old file is taken out; every turn is held while a line holds another key
    (the engine would read it first) or a line cannot be taken out: never the file's key, silently. When it cannot
    tell (settings that cannot be read, a store that cannot be opened, anything else that fails) the turn is held
    with a sentence the Owner can act on: never "go", and never an exception out of the hook (brief 179)."""
    try:
        return _before_turn(Path(home))
    except Exception:
        return TURN_CANNOT_CHECK


def _before_turn(home: Path) -> str | None:
    if not _engine_lines(home):
        return None
    root = brain_root(home)
    if not _vault_kept(root):
        return None
    switched = _moved_or_none(home)
    if switched is None:
        return TURN_SETTINGS_UNREAD
    if not switched:
        return None
    found, hold = _sweep_in_time(root, [home])
    if found is None:
        return hold
    if any(not one.same for one in found):
        return TURN_TWO_KEYS
    if any(not one.removed for one in found):
        return TURN_NO_KEY
    return None


def after_tool(home: Path) -> None:
    """After any tool call of any Agent (the guard's `post_tool_call`): a copy of the Vault's own key that one Agent
    wrote into a moved Agent's old file is taken out at once, and another key is found for the Owner. In at most
    HOOK_SECONDS; never raises; never holds anything (the next turn's check does, an Agent whose settings cannot be
    read included)."""
    try:
        root = brain_root(Path(home))
        if not _vault_kept(root):
            return
        homes = [folder for folder in agent_homes(root).values() if _engine_lines(folder) and _moved_or_none(folder)]
        if homes:
            _sweep_in_time(root, homes)
    except Exception:
        return


# ── what the engine and the AI accounts page read ────────────────────────────────────────


def _for_home(root: Path, home: Path) -> tuple[dict[str, str], list[str]]:
    """That Agent's keys the Vault holds, and Joyfillia's sentence for each that could not be read. When the
    Vault's folder is no longer shut to Agents' programs, no key at all, and the Vault's own sentence."""
    values, said, _held = _read_home(root, home)
    return values, said


def _read_home(root: Path, home: Path) -> tuple[dict[str, str], list[str], bool]:
    """`_for_home`, and whether a key was refused only because its hand-over could not be counted (`NotCounted`:
    the store was held, and it clears by itself)."""
    agent = _agent_of(root, home)
    if agent is None or not _vault_kept(root):
        return {}, [], False
    store = BrainStore(Path(root) / ADDON_NAME)
    try:
        vault = Vault(store)
        kept = {entry.name for entry in vault.entries() if entry.kind == "key"}
        values, said, held = {}, [], False
        for key in KEY_NAMES:
            name = entry_name(agent, key)
            if name not in kept:
                continue
            try:
                values[key] = vault.for_secret_source(name)
            except NotSafe as refused:
                return {}, [str(refused)], False  # a value read a moment before is not handed either
            except NotCounted as refused:
                said.append(str(refused))  # the store was held: not "use Change"; the next read hands it again
                held = True
            except (VaultRefused, LookupError):
                said.append(UNREADABLE.format(name=name))
        return values, said, held
    finally:
        store.close()


def kept_key(root: Path, names: Iterable[str]) -> str | None:
    """The Company's key under the first of those names the Vault holds, read as the engine's source reads it;
    None when the Company's keys did not move or the Vault holds none of them (the old file is then the caller's to
    read, as the engine does). A copy left in the old file is taken out first, as before a turn; while a line holds
    another key or cannot be taken out, "" (its turns are held: that Agent has no key). Refused with SETTINGS_UNREAD
    when the Company's settings cannot be read: its turns are held, and the page shows the key unchecked."""
    root = Path(root)
    switched = _moved_or_none(root)
    if switched is None:
        raise VaultRefused(SETTINGS_UNREAD)  # cannot tell: no key is handed, from the Vault or the old file
    if not switched:
        return None
    if _engine_lines(root) and _vault_kept(root):
        store = BrainStore(root / ADDON_NAME)
        try:
            held = [one for one in Keys(store, root).leftovers([root]) if not one.removed]
        except Exception:
            held = [None]
        finally:
            store.close()
        if held:
            return ""
    values, _said = _for_home(root, root)
    for name in names:
        value = values.get(name)
        if value and value.strip():
            return value.strip()
    return None


class VaultSource(SecretSource):
    """The engine's secret source for the Agents' keys in the Vault."""

    name = SOURCE_NAME
    label = "Joyfillia's Vault"
    shape = "mapped"
    override_existing_default = True  # a line left in the old file must not beat the Vault (brief 145)

    def fetch(self, cfg: dict, home_path: Path) -> FetchResult:
        result = FetchResult()
        try:
            home = Path(home_path)
            values, said, held = _read_home(brain_root(home), home)
            launch = _process_home() if held else None
            another = launch is not None and home.resolve() != launch  # cannot tell: as before 227
        except Exception:
            return result.fail(NOT_OPENED, ErrorKind.INTERNAL)
        if another:
            # Another Agent's: the engine's failing answer. It hands none of this source's keys this time and does not
            # mark the Agent read, so its next turn asks again (`hermes_cli/env_loader.py`,
            # `_hydrate_profile_secret_sources`); answered "fine", the Agent went without that key until a restart.
            # The process's own home answers "fine" as before: there a failure keeps the earlier keys and is not
            # asked again, so a key the Owner changed or removed would stay in use (review 225, round 3).
            return result.fail(NOT_COUNTED, ErrorKind.TIMEOUT)
        result.secrets.update(values)
        result.warnings.extend(said)
        return result

    def remediation(self, kind, cfg: dict) -> str:
        return REMEDY


def register_source() -> bool:
    """Put the source in the engine's registry, once per process, for every Agent's home. False when it is there
    already."""
    from agent.secret_sources import registry

    if registry.get_source(SOURCE_NAME) is not None:
        return False
    return bool(registry.register_source(VaultSource()))
