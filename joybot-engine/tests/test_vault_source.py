"""The secret source the add-on registers (stage 5, phase 7): the engine reads each moved key from the Vault.

With the engine's own registry and its own apply step (`agent.secret_sources.registry.apply_all`) into a private
mapping, never the process environment. A data folder of the test's own under %TEMP%, made-up keys only. The proof
with a running gateway is on a throwaway data folder (the brief's report).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

import pytest
from test_api import load_api

api = load_api()
vault_keys = api._part("vault_keys")
vault_part = api._part("vault")
store_part = api._part("store")

from agent.secret_sources import registry  # the engine's own; after the add-on is loaded

WINDOWS = os.name == "nt"
MARK = ".jf-vault-source-test"
KEY = "sk-or-v1-" + "5d1c" * 16
OTHER = "sk-or-v1-" + "e94a" * 16
MAIL = "am_" + "feed5eed" * 8


def made_here(folder: Path, token: str) -> None:
    assert (folder / MARK).read_text(encoding="utf-8") == token, f"not a test's own data folder: {folder}"


@pytest.fixture
def data(monkeypatch) -> Path:
    token = uuid.uuid4().hex
    base = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-vault-source-test-{token[:8]}"
    home = base / "home"
    home.mkdir(parents=True)
    (home / MARK).write_text(token, encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    made_here(home, token)
    yield home
    made_here(home, token)
    if WINDOWS:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
    shutil.rmtree(base, onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


@pytest.fixture
def second(data) -> Path:
    home = data / "profiles" / "agent2"
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("", encoding="utf-8")
    return home


def keep(data: Path, name: str, value: str) -> None:
    store = store_part.BrainStore(data / "joybot")
    try:
        vault_part.Vault(store).add(name, "key", value)
    finally:
        store.close()


@pytest.fixture
def registered():
    """The source in the engine's registry for the test, and the registry as it was after."""
    previous = registry.snapshot_registration(vault_keys.SOURCE_NAME)
    if previous is not None:
        registry.restore_registration(vault_keys.SOURCE_NAME, previous, None)
    assert vault_keys.register_source() is True
    current = registry.get_source(vault_keys.SOURCE_NAME)
    yield current
    registry.restore_registration(vault_keys.SOURCE_NAME, current, previous)


ON = {vault_keys.SOURCE_NAME: {"enabled": True}}


# ── the source gives each Agent its own keys, and nothing else ──────────────────────────


def test_the_source_gives_the_company_its_keys_and_another_agent_its_own(data, second):
    keep(data, "OpenRouter key", KEY)
    keep(data, "AgentMail key", MAIL)
    keep(data, "OpenRouter key (agent2)", OTHER)
    source = vault_keys.VaultSource()
    first = source.fetch(ON[vault_keys.SOURCE_NAME], data)
    other = source.fetch(ON[vault_keys.SOURCE_NAME], second)
    assert first.ok and first.secrets == {"OPENROUTER_API_KEY": KEY, "AGENTMAIL_API_KEY": MAIL}
    assert other.ok and other.secrets == {"OPENROUTER_API_KEY": OTHER}


def test_a_key_missing_from_the_vault_is_left_unset_with_no_fallback(data, second):
    keep(data, "OpenRouter key", KEY)
    assert vault_keys.VaultSource().fetch({}, second).secrets == {}  # not the Company's key


def test_a_folder_that_is_no_agent_gets_nothing(data):
    keep(data, "OpenRouter key", KEY)
    stray = data / "profiles" / "not-made"
    stray.mkdir(parents=True)  # no settings: the engine does not count it as an Agent
    assert vault_keys.VaultSource().fetch({}, stray).secrets == {}


def test_entries_the_owner_kept_under_other_names_are_not_handed_to_the_engine(data):
    keep(data, "Delivery service key", KEY)
    assert vault_keys.VaultSource().fetch({}, data).secrets == {}


def test_a_data_folder_with_no_vault_gives_nothing_and_makes_nothing(data):
    result = vault_keys.VaultSource().fetch({}, data)
    assert result.ok and result.secrets == {}
    assert not (data / "joybot").exists()


# ── it wins over a line left in the old file ─────────────────────────────────────────────


def test_the_vaults_key_beats_a_leftover_line_in_the_old_file(data, registered):
    keep(data, "OpenRouter key", KEY)
    environ = {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"}
    report = registry.apply_all(ON, data, environ=environ)
    assert environ["OPENROUTER_API_KEY"] == KEY
    assert report.provenance["OPENROUTER_API_KEY"].source == vault_keys.SOURCE_NAME


def test_switched_off_in_an_agents_settings_it_gives_nothing(data, registered):
    keep(data, "OpenRouter key", KEY)
    environ: dict = {}
    registry.apply_all({vault_keys.SOURCE_NAME: {"enabled": False}}, data, environ=environ)
    assert environ == {}


def test_registering_twice_keeps_one_source(registered):
    assert vault_keys.register_source() is False
    assert [one.name for one in registry.list_sources()].count(vault_keys.SOURCE_NAME) == 1


def test_the_addons_own_register_puts_the_source_in_place(registered, monkeypatch):
    registry.restore_registration(vault_keys.SOURCE_NAME, registered, None)
    assert registry.get_source(vault_keys.SOURCE_NAME) is None
    addon = api._part("vault_keys").__package__
    init = __import__(addon)
    for name in ("_own_plan_folder",):
        monkeypatch.setattr(init, name, lambda: None)
    monkeypatch.setattr(init.plan, "respell_board_path", lambda: None)
    monkeypatch.setattr(init.plan, "mark_board_task", lambda: None)
    monkeypatch.setattr(init, "register_hooks", lambda ctx: None)

    class Context:
        def register_memory_provider(self, provider):
            pass

    init.register(Context())
    assert registry.get_source(vault_keys.SOURCE_NAME) is not None


# ── it never raises, and says what is wrong in Joyfillia's words ─────────────────────────


def test_an_unreadable_entry_is_a_warning_and_the_other_keys_still_come(data):
    keep(data, "OpenRouter key", KEY)
    keep(data, "AgentMail key", MAIL)
    store = store_part.BrainStore(data / "joybot")
    try:
        (file,) = [row[0] for row in store.read("SELECT file FROM vault_entries WHERE name = 'OpenRouter key'")]
    finally:
        store.close()
    (data / "joybot" / "vault" / file).write_bytes(b"not a protected value")
    result = vault_keys.VaultSource().fetch({}, data)
    assert result.ok and result.secrets == {"AGENTMAIL_API_KEY": MAIL}
    assert result.warnings and "OpenRouter key" in result.warnings[0]
    assert all(MAIL not in line and KEY not in line for line in result.warnings)


def test_a_store_that_will_not_open_is_an_error_in_words_not_an_exception(data, monkeypatch):
    keep(data, "OpenRouter key", KEY)

    def broken(*_args, **_kw):
        raise RuntimeError(f"broken {KEY}")

    monkeypatch.setattr(vault_keys, "BrainStore", broken)
    result = vault_keys.VaultSource().fetch({}, data)
    assert not result.ok and result.secrets == {}
    assert KEY not in result.error and "Vault" in result.error


def test_what_it_tells_to_do_names_no_file_and_no_command():
    source = vault_keys.VaultSource()
    for kind in registry.ErrorKind:
        said = source.remediation(kind, {})
        assert said and "hermes" not in said.lower() and ".env" not in said and "`" not in said
    assert source.label and "hermes" not in source.label.lower()
    assert source.override_existing({}) is True
