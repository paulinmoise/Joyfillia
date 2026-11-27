"""The secret source the add-on registers (stage 5, phase 7): the engine reads each moved key from the Vault.

With the engine's own registry and its own apply step (`agent.secret_sources.registry.apply_all`) into a private
mapping, never the process environment. A data folder of the test's own under %TEMP%, made-up keys only. The proof
with a running gateway is on a throwaway data folder (the brief's report).
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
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
vault_windows_only = pytest.mark.skipif(not WINDOWS, reason="the Vault keeps values with Windows' own data protection: off Windows it refuses every value")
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


@vault_windows_only
def test_the_source_gives_the_company_its_keys_and_another_agent_its_own(data, second):
    keep(data, "OpenRouter key", KEY)
    keep(data, "AgentMail key", MAIL)
    keep(data, "OpenRouter key (agent2)", OTHER)
    source = vault_keys.VaultSource()
    first = source.fetch(ON[vault_keys.SOURCE_NAME], data)
    other = source.fetch(ON[vault_keys.SOURCE_NAME], second)
    assert first.ok and first.secrets == {"OPENROUTER_API_KEY": KEY, "AGENTMAIL_API_KEY": MAIL}
    assert other.ok and other.secrets == {"OPENROUTER_API_KEY": OTHER}


@vault_windows_only
def test_a_key_missing_from_the_vault_is_left_unset_with_no_fallback(data, second):
    keep(data, "OpenRouter key", KEY)
    assert vault_keys.VaultSource().fetch({}, second).secrets == {}  # not the Company's key


@vault_windows_only
def test_a_folder_that_is_no_agent_gets_nothing(data):
    keep(data, "OpenRouter key", KEY)
    stray = data / "profiles" / "not-made"
    stray.mkdir(parents=True)  # no settings: the engine does not count it as an Agent
    assert vault_keys.VaultSource().fetch({}, stray).secrets == {}


@vault_windows_only
def test_a_folder_that_is_no_agent_never_opens_the_vault(data, monkeypatch):
    keep(data, "OpenRouter key", KEY)
    stray = data / "profiles" / "not-made"
    stray.mkdir(parents=True)

    def opened(*_args, **_kw):
        raise AssertionError("the Vault was opened for a folder that is no Agent")

    monkeypatch.setattr(vault_keys, "BrainStore", opened)
    result = vault_keys.VaultSource().fetch({}, stray)
    assert result.ok and result.secrets == {}


@vault_windows_only
def test_entries_the_owner_kept_under_other_names_are_not_handed_to_the_engine(data):
    keep(data, "Delivery service key", KEY)
    assert vault_keys.VaultSource().fetch({}, data).secrets == {}


def test_a_data_folder_with_no_vault_gives_nothing_and_makes_nothing(data):
    result = vault_keys.VaultSource().fetch({}, data)
    assert result.ok and result.secrets == {}
    assert not (data / "joybot").exists()


# ── it wins over a line left in the old file ─────────────────────────────────────────────


@vault_windows_only
def test_the_vaults_key_beats_a_leftover_line_in_the_old_file(data, registered):
    keep(data, "OpenRouter key", KEY)
    environ = {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"}
    report = registry.apply_all(ON, data, environ=environ)
    assert environ["OPENROUTER_API_KEY"] == KEY
    assert report.provenance["OPENROUTER_API_KEY"].source == vault_keys.SOURCE_NAME


@vault_windows_only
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


@vault_windows_only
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


@vault_windows_only
def test_a_store_that_will_not_open_is_an_error_in_words_not_an_exception(data, monkeypatch):
    keep(data, "OpenRouter key", KEY)

    def broken(*_args, **_kw):
        raise RuntimeError(f"broken {KEY}")

    monkeypatch.setattr(vault_keys, "BrainStore", broken)
    result = vault_keys.VaultSource().fetch({}, data)
    assert not result.ok and result.secrets == {}
    assert KEY not in result.error and "Vault" in result.error


@vault_windows_only
def test_a_vault_folder_no_longer_shut_to_agents_programs_hands_no_key_and_says_the_vaults_sentence(data, monkeypatch):
    keep(data, "OpenRouter key", KEY)
    keep(data, "AgentMail key", MAIL)
    real, calls = vault_part.Vault._still_shut, []

    def open_at_the_second(self):  # the label lost between two keys: the first one read is not handed either
        calls.append(1)
        if len(calls) > 1:
            raise vault_part.NotSafe(vault_part.LEFT_OPEN)
        return real(self)

    monkeypatch.setattr(vault_part.Vault, "_still_shut", open_at_the_second)
    result = vault_keys.VaultSource().fetch({}, data)
    assert result.ok and result.secrets == {}
    assert result.warnings == [vault_part.LEFT_OPEN]
    assert all(KEY not in line and MAIL not in line for line in result.warnings)
    assert vault_keys.kept_key(data, ("OPENROUTER_API_KEY",)) is None


# ── the piece that puts the source in place at the engine's start ───────────────────────


def placed(data: Path) -> Path:
    """The add-on and the piece in an Agent's plugins folder, as `attach.py` places them."""
    addon = Path(vault_keys.__file__).resolve().parent
    plugins = data / "plugins"
    shutil.copytree(addon, plugins / "joybot", ignore=shutil.ignore_patterns("__pycache__"))
    assert api._part("attach").place_vault_start(data)
    return plugins / "joybot_vault"


@pytest.fixture
def piece_modules():
    """The piece loads the add-on's files under a name of its own; that name is taken away after the test."""
    yield
    for name in [one for one in sys.modules if one == "joybot_vault_start_parts" or one.startswith("joybot_vault_start_parts.")]:
        del sys.modules[name]
    sys.modules.pop("joybot_vault_piece_under_test", None)


def load_piece(folder: Path):
    spec = importlib.util.spec_from_file_location("joybot_vault_piece_under_test", folder / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_engine_finds_the_placed_piece_as_a_plugin_it_loads_at_start_when_switched_on(data):
    from hermes_cli import plugins_discovery

    placed(data)
    found = {manifest.name: manifest for manifest in plugins_discovery.scan_directory(data / "plugins", "user")}
    piece = found["joybot_vault"]
    assert piece.kind == "standalone" and found["joybot"].kind == "exclusive"
    assert plugins_discovery.gate_manifest(piece, set(), {"joybot", "joybot_vault"}).action == "load"
    assert plugins_discovery.gate_manifest(piece, set(), {"joybot"}).action == "placeholder"  # off: not loaded


@vault_windows_only
def test_the_placed_piece_puts_the_source_in_place_without_running_the_addons_own_start(data, registered,
                                                                                       piece_modules, monkeypatch):
    registry.restore_registration(vault_keys.SOURCE_NAME, registered, None)
    folder = placed(data)
    keep(data, "OpenRouter key", KEY)
    load_piece(folder).register(object())
    source = registry.get_source(vault_keys.SOURCE_NAME)
    assert source is not None and type(source).__module__ == "joybot_vault_start_parts.vault_keys"
    assert "joybot_vault_start_parts" in sys.modules and sys.modules["joybot_vault_start_parts"].__dict__.get("register") is None
    environ: dict = {}
    registry.apply_all(ON, data, environ=environ)
    assert environ == {"OPENROUTER_API_KEY": KEY}
    registry.restore_registration(vault_keys.SOURCE_NAME, source, None)


@vault_windows_only
def test_a_piece_that_cannot_put_the_source_in_place_says_so_and_hands_nothing(data, registered, piece_modules,
                                                                              caplog):
    registry.restore_registration(vault_keys.SOURCE_NAME, registered, None)
    folder = placed(data)
    keep(data, "OpenRouter key", KEY)
    (data / "plugins" / "joybot" / "vault_keys.py").write_text("raise ImportError('made-up broken copy')\n",
                                                                encoding="utf-8")
    piece = load_piece(folder)
    piece.register(object())
    assert registry.get_source(vault_keys.SOURCE_NAME) is None
    assert piece.NOT_IN_PLACE in caplog.text and KEY not in caplog.text
    environ = {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"}  # the line is not the engine's either: see the move
    registry.apply_all(ON, data, environ=environ)
    assert environ == {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"}  # nothing from the Vault, no error raised


# ── what the guard says to an Agent's tool reaching the piece or the switch ─────────────


guard = api._part("guard")


@pytest.fixture
def at_work(data, monkeypatch):
    """agent2 at work in the Workspace "Cakes", whose folder is not its own folder."""
    home = data / "profiles" / "agent2"
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("", encoding="utf-8")
    cakes = data.parent / "Kigali Cakes"
    cakes.mkdir()
    store = store_part.BrainStore(data / "joybot")
    try:
        store.create_workspace("Cakes", folder=str(cakes))
    finally:
        store.close()
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(cakes))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve",
                        lambda task_id: lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(str(cakes), path)))
    return home


def _write(path: Path) -> dict | None:
    return guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"}, tool_call_id="t1",
                             session_id="s1")


@pytest.mark.parametrize("where", ["plugins/joybot_vault/__init__.py", "config.yaml", "plugins/joybot/vault_keys.py"])
def test_an_agent_changing_the_piece_or_its_switch_waits_for_the_owner(at_work, where):
    # Brief 183 reverses the card: an Agent's plugins and settings are Joyfillia's own, refused with no card
    # (ledger, 24 November 2026). The name is kept so the change reads in the history.
    answer = _write(at_work / where)
    assert answer is not None and answer["action"] == "block"
    assert answer["message"].startswith("JoyBot: that is Joyfillia's own")


@pytest.mark.parametrize("where", ["plugins/joybot_vault/__init__.py", "config.yaml"])
def test_where_nobody_can_answer_an_agent_changing_the_piece_or_its_switch_is_refused(at_work, monkeypatch, where):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    assert _write(at_work / where)["action"] == "block"


def test_an_agent_reading_the_vaults_files_is_refused_by_the_vaults_own_rule(at_work, data):
    answer = guard.before_tool(tool_name="read_file", args={"path": str(data / "joybot" / "vault" / "x.vault")},
                               tool_call_id="t1", session_id="s1")
    assert answer["action"] == "block"


@vault_windows_only
def test_the_guard_holds_a_turn_whose_agents_old_file_got_a_line_beside_the_vaults_key(at_work, data, monkeypatch):
    monkeypatch.setattr(vault_keys, "engine_refresh", lambda homes: True)
    (at_work / ".env").write_text(f"OPENROUTER_API_KEY={KEY}\n", encoding="utf-8")
    store = store_part.BrainStore(data / "joybot")
    try:
        assert all(step.moved for step in vault_keys.Keys(store, data).move())
    finally:
        store.close()
    (at_work / ".env").write_text(f"OPENROUTER_API_KEY={OTHER}\n", encoding="utf-8")
    answer = guard.before_turn(session_id="s1", user_message="hello")
    assert answer == {"action": "block", "message": vault_keys.TURN_TWO_KEYS}  # send back 2: never deleted
    assert f"OPENROUTER_API_KEY={OTHER}" in (at_work / ".env").read_text(encoding="utf-8")
    (data / ".env").write_text(f"OPENROUTER_API_KEY={OTHER}\n", encoding="utf-8")  # nothing of the Company's is held
    (at_work / ".env").write_text(f"OPENROUTER_API_KEY={KEY}\n", encoding="utf-8")  # a copy of the Vault's own
    guard.after_tool(tool_name="write_file", session_id="s1", tool_call_id="t9")
    assert "OPENROUTER_API_KEY" not in (at_work / ".env").read_text(encoding="utf-8")
    assert f"OPENROUTER_API_KEY={OTHER}" in (data / ".env").read_text(encoding="utf-8")


def test_what_it_tells_to_do_names_no_file_and_no_command():
    source = vault_keys.VaultSource()
    for kind in registry.ErrorKind:
        said = source.remediation(kind, {})
        assert said and "hermes" not in said.lower() and ".env" not in said and "`" not in said
    assert source.label and "hermes" not in source.label.lower()
    assert source.override_existing({}) is True


# ── brief 179: the switch read as the engine reads it; the guard when the keys' check fails ─────


@pytest.mark.parametrize("section", [{"enabled": True, "timeout_seconds": 5}, {"enabled": 1}, {"enabled": "yes"},
                                     {"enabled": True}, {"enabled": False}, {"enabled": 0}, {}, "enabled", None])
@vault_windows_only
def test_joyfillia_says_moved_exactly_when_the_engine_reads_the_vaults_source(data, registered, section):
    keep(data, "OpenRouter key", KEY)
    environ: dict = {}
    registry.apply_all({vault_keys.SOURCE_NAME: section}, data, environ=environ)
    engine_reads_it = environ.get("OPENROUTER_API_KEY") == KEY
    assert api._part("attach").vault_source_enabled({"secrets": {vault_keys.SOURCE_NAME: section}}) is engine_reads_it


@vault_windows_only
def test_the_guard_holds_a_turn_whose_agents_settings_cannot_be_read(at_work, data, monkeypatch):
    monkeypatch.setattr(vault_keys, "engine_refresh", lambda homes: True)
    (at_work / ".env").write_text(f"OPENROUTER_API_KEY={KEY}\n", encoding="utf-8")
    store = store_part.BrainStore(data / "joybot")
    try:
        assert all(step.moved for step in vault_keys.Keys(store, data).move())
    finally:
        store.close()
    (at_work / ".env").write_text(f"OPENROUTER_API_KEY={OTHER}\n", encoding="utf-8")
    (at_work / "config.yaml").write_text("model: [not closed\n  provider: {\n", encoding="utf-8")
    answer = guard.before_turn(session_id="s1", user_message="hello")
    assert answer == {"action": "block", "message": vault_keys.TURN_SETTINGS_UNREAD}
    guard.after_tool(tool_name="write_file", session_id="s1", tool_call_id="t9")  # never raises
    assert f"OPENROUTER_API_KEY={OTHER}" in (at_work / ".env").read_text(encoding="utf-8")


def test_a_keys_check_that_raises_holds_the_turn_and_takes_nothing_else_of_the_guard_with_it(at_work, monkeypatch):
    def broken(_home):
        raise RuntimeError("made-up failure")

    monkeypatch.setattr(vault_keys, "before_turn", broken)
    monkeypatch.setattr(vault_keys, "after_tool", broken)
    assert guard.before_turn(session_id="s1", user_message="hello") == {
        "action": "block", "message": vault_keys.TURN_CANNOT_CHECK}
    looked: list[str] = []
    monkeypatch.setattr(guard, "_look_after", looked.append)
    guard.after_tool(tool_name="write_file", session_id="s1", tool_call_id="t9")
    assert looked == ["write_file"]  # the rest of the step after a tool call still ran
