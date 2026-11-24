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
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from agent.secret_sources.base import ErrorKind, FetchResult, SecretSource

from .attach import (
    ADDON_NAME, VAULT_START, agent_homes, brain_root, place_vault_start, remove_vault_start, vault_start_on,
)
from .keycheck import KEY_NAMES as MODEL_KEY_NAMES
from .store import BrainStore
from .vault import FOLDER, NotSafe, Vault, VaultRefused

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


def entry_name(agent_id: str, key_name: str) -> str:
    """The Vault's name for one Agent's key: the Company's plain ("OpenRouter key"), another Agent's with its id."""
    label = _LABELS[key_name]
    return label if agent_id == COMPANY else f"{label} ({agent_id})"


def _same(one: str, other: str) -> bool:
    """Whether two keys are the same, by fingerprints compared in memory and never kept."""
    return hmac.compare_digest(hashlib.sha256(one.encode("utf-8")).digest(),
                               hashlib.sha256(other.encode("utf-8")).digest())


def _agent_of(root: Path, home: Path) -> str | None:
    wanted = Path(home).resolve()
    return next((agent for agent, folder in agent_homes(root).items() if folder.resolve() == wanted), None)


def _vault_kept(root: Path) -> bool:
    return (Path(root) / ADDON_NAME / FOLDER).is_dir()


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


def engine_refresh(homes: Iterable[Path]) -> bool:
    """Make the engine read the source again in this process (the gateway's, where the doors run): its cache is
    reset for each home; the home the process started on is loaded again as the engine itself does after its
    plugins are found, and another Agent's is only hydrated, which never touches the process environment.
    False when any of it could not be done: then the change is seen at the next start."""
    try:
        from hermes_cli import env_loader
        from hermes_constants import get_process_hermes_home, reset_hermes_home_override, set_hermes_home_override

        launch = Path(get_process_hermes_home()).resolve()
    except Exception:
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
        """Every Agent's keys from its old file into the Vault."""
        vault, steps, touched = Vault(self._store), [], []
        for agent, home in self._homes().items():
            found = self._in_file(home)
            if not found:
                continue
            _switch_source(home, True)  # before any line leaves the file
            touched.append(home)
            try:
                steps.extend(self._move_one(vault, agent, home, key, value) for key, value in found.items())
            finally:
                found.clear()
        self._done(touched)
        return steps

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
        try:
            back = vault.for_secret_source(name)
        except (VaultRefused, LookupError):
            back = None
        if back is None or not _same(back, value):
            if kept is None:
                vault.remove(name)  # a copy that is not the same is not kept
                return Step(agent, key, False, NOT_THE_SAME)
            return Step(agent, key, False, DIFFERENT_IN_VAULT.format(name=name))
        self._env.remove(home, key)
        if key in self._in_file(home):
            return Step(agent, key, False, STILL_IN_FILE)
        return Step(agent, key, True, MOVED)

    def put_back(self) -> list[Step]:
        """Every Agent's key in the Vault back into its old file, and forgotten in the Vault."""
        vault, steps, touched = Vault(self._store), [], []
        kept = {entry.name for entry in vault.entries() if entry.kind == "key"}
        for agent, home in self._homes().items():
            mine = [key for key in KEY_NAMES if entry_name(agent, key) in kept]
            if not mine:
                continue
            touched.append(home)
            steps.extend(self._put_back_one(vault, agent, home, key) for key in mine)
            if not any(entry_name(agent, key) in {entry.name for entry in vault.entries()} for key in KEY_NAMES):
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
        return {"moved": moved(home), "in_vault": [key for key in KEY_NAMES if entry_name(agent, key) in kept]}

    def save(self, agent: str, key: str, value: str) -> str:
        """Keep a key the Owner typed: in the Vault when that Agent's keys are moved ("vault"), else nothing is
        written here and the caller saves it in the old file as before ("file"). A line left in the old file
        under that name is taken out, so it can never be read instead."""
        agent, home, key = self._agent(agent, key)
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
        """Remove a key the Owner asked to remove: from the Vault when that Agent's keys are moved ("vault"),
        with any line left in the old file; else "file", and the caller removes it from the old file as before."""
        agent, home, key = self._agent(agent, key)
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
        """After an engine key's entry was changed in the Vault: make the engine read it again for its Agent.
        None when the entry is not one of the Agents' keys."""
        for agent, home in self._homes().items():
            if any(entry_name(agent, key) == name for key in KEY_NAMES):
                self._done([home])
                return self.refreshed
        return None


# ── what the engine and the AI accounts page read ────────────────────────────────────────


def _for_home(root: Path, home: Path) -> tuple[dict[str, str], list[str]]:
    """That Agent's keys the Vault holds, and Joyfillia's sentence for each that could not be read. When the
    Vault's folder is no longer shut to Agents' programs, no key at all, and the Vault's own sentence."""
    agent = _agent_of(root, home)
    if agent is None or not _vault_kept(root):
        return {}, []
    store = BrainStore(Path(root) / ADDON_NAME)
    try:
        vault = Vault(store)
        kept = {entry.name for entry in vault.entries() if entry.kind == "key"}
        values, said = {}, []
        for key in KEY_NAMES:
            name = entry_name(agent, key)
            if name not in kept:
                continue
            try:
                values[key] = vault.for_secret_source(name)
            except NotSafe as refused:
                return {}, [str(refused)]  # a value read a moment before is not handed either
            except (VaultRefused, LookupError):
                said.append(UNREADABLE.format(name=name))
        return values, said
    finally:
        store.close()


def kept_key(root: Path, names: Iterable[str]) -> str | None:
    """The Company's key under the first of those names the Vault holds, read as the engine's source reads it;
    None when the Vault holds none of them (the old file is then the caller's to read)."""
    values, _said = _for_home(Path(root), Path(root))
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
            values, said = _for_home(brain_root(home), home)
        except Exception:
            return result.fail(NOT_OPENED, ErrorKind.INTERNAL)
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
