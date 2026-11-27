"""Keys moved into the Vault (stage 5, phase 7): "Move them into the Vault" and "Put them back".

Every test makes its own data folder under %TEMP% and refuses one it did not make (the worker's set-up points at
a real one). The keys are made up, in the providers' shapes. After each step every file of the data folder but
the Vault's own, every answer and the log are searched for them and for their fingerprints. No test prints or
keeps the process environment: the key names are taken out of it for each test and put back as they were.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_api import load_api

api = load_api()
vault_keys = api._part("vault_keys")
vault_part = api._part("vault")
store_part = api._part("store")
keycheck = api._part("keycheck")
low = api._part("low")

WINDOWS = os.name == "nt"
vault_windows_only = pytest.mark.skipif(not WINDOWS, reason="the Vault keeps values with Windows' own data protection: off Windows it refuses every value")
level_windows_only = pytest.mark.skipif(not WINDOWS, reason="a caller's integrity level is Windows': off Windows the app asks no caller its level")
MARK = ".jf-vault-keys-test"
COMPANY = {
    "OPENROUTER_API_KEY": "sk-or-v1-" + "7a3f" * 16,
    "ANTHROPIC_API_KEY": "sk-ant-api03-" + "Qm4xZ8" * 15,
    "GOOGLE_API_KEY": "AIzaSy" + "Dk3m9Pq2Lw7Xv4Nb8Rt1Yc5Hf0Gj6Zs" + "Ab3",
    "AGENTMAIL_API_KEY": "am_" + "c0ffee1d" * 8,
}
SECOND = {"OPENAI_API_KEY": "sk-proj-" + "Hx9Lq2Vb7Nc4" * 8, "OPENROUTER_API_KEY": "sk-or-v1-" + "b8e2" * 16}
PLAIN_LINES = "HERMES_LANGUAGE=en\nSOMETHING_ELSE=kept\n"


def made_here(folder: Path, token: str) -> None:
    assert (folder / MARK).read_text(encoding="utf-8") == token, f"not a test's own data folder: {folder}"


@pytest.fixture
def data(monkeypatch) -> Path:
    token = uuid.uuid4().hex
    base = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-vault-keys-test-{token[:8]}"
    home = base / "home"
    home.mkdir(parents=True)
    (home / MARK).write_text(token, encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    for name in vault_keys.KEY_NAMES:  # put back as they were after the test, never read
        monkeypatch.delenv(name, raising=False)
    made_here(home, token)
    assert api._root().resolve() == home.resolve()
    yield home
    made_here(home, token)
    # A sweep's thread may outlive its hook (the note is written after the answer) and it holds the store's file
    # until it ends: Windows will not remove a file a program still has open. Wait for it, then let go of what
    # a test left unclosed.
    import gc
    import threading

    monkeypatch.undo()  # a test may have replaced `threading.Thread`; the names it set are put back here, early
    for thread in threading.enumerate():
        if thread.name == "joyfillia-vault-keys-sweep":
            thread.join(30)
    gc.collect()
    if WINDOWS:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
    shutil.rmtree(base, onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


def agent(root: Path, agent_id: str) -> Path:
    """A second Agent's own folder, as the engine knows a live one."""
    home = root / "profiles" / agent_id
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("", encoding="utf-8")
    assert agent_id in api._part("attach").agent_homes(root)
    return home


def write_env(home: Path, keys: dict[str, str]) -> None:
    lines = PLAIN_LINES + "".join(f"{name}={value}\n" for name, value in keys.items())
    (home / ".env").write_text(lines, encoding="utf-8")


def env_of(home: Path) -> str:
    path = home / ".env"
    return path.read_text(encoding="utf-8") if path.exists() else ""


@pytest.fixture
def refreshed(monkeypatch) -> list:
    """Stands in for resetting the engine's own secret cache in the gateway's process (proved on a gateway)."""
    asked: list = []
    monkeypatch.setattr(vault_keys, "engine_refresh", lambda homes: asked.append(sorted(map(str, homes))) or True)
    return asked


@pytest.fixture
def second(data) -> Path:
    home = agent(data, "agent2")
    write_env(data, COMPANY)
    write_env(home, SECOND)
    return home


def keys_of(root: Path):
    store = store_part.BrainStore(root / "joybot")
    return store, vault_keys.Keys(store, root)


def every_byte_outside_the_vault(root: Path) -> bytes:
    vault = root / "joybot" / "vault"
    return b"".join(path.read_bytes() for path in root.rglob("*") if path.is_file() and vault not in path.parents)


def assert_nowhere(root: Path, values, *texts: str) -> None:
    found = every_byte_outside_the_vault(root)
    for value in values:
        fingerprint = hashlib.sha256(value.encode("utf-8")).hexdigest()
        for shape in (value.encode("utf-8"), value.encode("utf-16-le"), fingerprint.encode("ascii")):
            assert shape not in found
        for text in texts:
            assert value not in text and fingerprint not in text


def every_value() -> list[str]:
    return [*COMPANY.values(), *SECOND.values()]


# ── which keys move, and their names in the Vault ────────────────────────────────────────


def test_the_keys_that_move_are_the_four_providers_and_agentmail():
    names = {name for provider in keycheck.PROVIDERS.values() for name in provider.key_names}
    assert set(keycheck.KEY_NAMES) == names
    assert set(vault_keys.KEY_NAMES) == names | {"AGENTMAIL_API_KEY"}


def test_each_agents_key_has_a_name_of_its_own_in_the_vault():
    assert vault_keys.entry_name("default", "OPENROUTER_API_KEY") == "OpenRouter key"
    assert vault_keys.entry_name("agent2", "OPENROUTER_API_KEY") == "OpenRouter key (agent2)"
    assert vault_keys.entry_name("default", "AGENTMAIL_API_KEY") == "AgentMail key"
    every = {vault_keys.entry_name(one, name) for one in ("default", "agent2") for name in vault_keys.KEY_NAMES}
    assert len({vault_part.command_name(name) for name in every}) == len(every)


# ── Move ─────────────────────────────────────────────────────────────────────────────────


@vault_windows_only
def test_move_leaves_no_line_for_any_key_and_the_vault_gives_each_back(data, second, refreshed, caplog):
    store, keys = keys_of(data)
    try:
        steps = keys.move()
        vault = vault_part.Vault(store)
        for name, value in COMPANY.items():
            assert vault.for_secret_source(vault_keys.entry_name("default", name)) == value
        for name, value in SECOND.items():
            assert vault.for_secret_source(vault_keys.entry_name("agent2", name)) == value
    finally:
        store.close()
    assert all(step.moved for step in steps) and len(steps) == len(COMPANY) + len(SECOND)
    for home in (data, second):
        text = env_of(home)
        assert not any(name in text for name in vault_keys.KEY_NAMES)
        assert PLAIN_LINES in text  # the other lines stay
    answer = json.dumps([step.as_dict() for step in steps])
    assert_nowhere(data, every_value(), answer, caplog.text)
    assert refreshed == [sorted([str(data), str(second)])]


@vault_windows_only
def test_move_switches_the_vaults_source_on_for_each_agent_whose_keys_moved(data, second, refreshed):
    store, keys = keys_of(data)
    try:
        keys.move()
    finally:
        store.close()
    attach = api._part("attach")
    for home in (data, second):
        assert attach.read_settings(home)["secrets"][vault_keys.SOURCE_NAME] == {"enabled": True}


def test_move_with_nothing_to_move_changes_no_settings(data, refreshed):
    store, keys = keys_of(data)
    try:
        assert keys.move() == []
    finally:
        store.close()
    assert "secrets" not in api._part("attach").read_settings(data)


def test_a_key_the_vault_does_not_give_back_the_same_stays_in_its_file(data, refreshed, monkeypatch):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    monkeypatch.setattr(vault_part.Vault, "for_secret_source", lambda self, name: "made-up-other-value-123")
    store, keys = keys_of(data)
    try:
        [step] = keys.move()
        assert not vault_part.Vault(store).entries()  # the copy that did not match is not kept
    finally:
        store.close()
    assert not step.moved and step.why
    assert "OPENROUTER_API_KEY=" in env_of(data)


@vault_windows_only
def test_a_different_value_already_in_the_vault_keeps_the_key_in_its_file(data, refreshed):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    store, keys = keys_of(data)
    try:
        vault_part.Vault(store).add("OpenRouter key", "key", "made-up-earlier-value-456")
        [step] = keys.move()
        assert vault_part.Vault(store).for_secret_source("OpenRouter key") == "made-up-earlier-value-456"
    finally:
        store.close()
    assert not step.moved and "OpenRouter key" in step.why
    assert "OPENROUTER_API_KEY=" in env_of(data)


@vault_windows_only
def test_a_move_stopped_half_way_leaves_every_key_in_one_place_or_the_other_and_goes_on(data, second, refreshed,
                                                                                         monkeypatch):
    real_remove = vault_keys.EngineEnv.remove
    taken = []

    def stops_after_two(self, home, name):
        if len(taken) == 2:
            raise OSError("the computer was switched off")
        taken.append(name)
        real_remove(self, home, name)

    monkeypatch.setattr(vault_keys.EngineEnv, "remove", stops_after_two)
    store, keys = keys_of(data)
    try:
        with pytest.raises(OSError):
            keys.move()
        vault = vault_part.Vault(store)
        for one, home, keys_there in (("default", data, COMPANY), ("agent2", second, SECOND)):
            for name in keys_there:
                in_file = f"{name}=" in env_of(home)
                try:
                    vault.entry(vault_keys.entry_name(one, name))
                    in_vault = True
                except LookupError:
                    in_vault = False
                assert in_file or in_vault, name  # never in neither
        monkeypatch.setattr(vault_keys.EngineEnv, "remove", real_remove)
        steps = keys.move()  # a second press goes on where it stopped
    finally:
        store.close()
    assert all(step.moved for step in steps)
    assert not any(name in env_of(home) for home in (data, second) for name in vault_keys.KEY_NAMES)


@vault_windows_only
def test_counts_say_how_many_keys_are_in_old_files_and_how_many_in_the_vault(data, second, refreshed):
    store, keys = keys_of(data)
    try:
        assert keys.counts() == {"in_old_files": len(COMPANY) + len(SECOND), "in_vault": 0}
        keys.move()
        assert keys.counts() == {"in_old_files": 0, "in_vault": len(COMPANY) + len(SECOND)}
    finally:
        store.close()


# ── Put back ─────────────────────────────────────────────────────────────────────────────


@vault_windows_only
def test_put_back_writes_every_line_back_and_the_vault_forgets_them(data, second, refreshed, caplog):
    store, keys = keys_of(data)
    try:
        keys.move()
        steps = keys.put_back()
        assert vault_part.Vault(store).entries() == []
    finally:
        store.close()
    assert all(step.moved for step in steps) and len(steps) == len(COMPANY) + len(SECOND)
    load_env_file = __import__("agent.secret_scope", fromlist=["load_env_file"]).load_env_file
    assert {k: v for k, v in load_env_file(data / ".env").items() if k in COMPANY} == COMPANY
    assert {k: v for k, v in load_env_file(second / ".env").items() if k in SECOND} == SECOND
    attach = api._part("attach")
    for home in (data, second):
        assert vault_keys.SOURCE_NAME not in attach.read_settings(home).get("secrets", {})
    assert not [path for path in (data / "joybot" / "vault").iterdir() if path.suffix == ".vault"]
    assert all(value not in json.dumps([step.as_dict() for step in steps]) + caplog.text for value in every_value())
    assert len(refreshed) == 2


@vault_windows_only
def test_a_put_back_stopped_half_way_leaves_every_key_in_one_place_or_the_other(data, second, refreshed, monkeypatch):
    store, keys = keys_of(data)
    try:
        keys.move()
        real_remove = vault_part.Vault.remove
        forgotten = []

        def stops_after_one(self, name):
            if forgotten:
                raise OSError("the computer was switched off")
            forgotten.append(name)
            real_remove(self, name)

        monkeypatch.setattr(vault_part.Vault, "remove", stops_after_one)
        with pytest.raises(OSError):
            keys.put_back()
        vault = vault_part.Vault(store)
        for one, home, keys_there in (("default", data, COMPANY), ("agent2", second, SECOND)):
            for name in keys_there:
                try:
                    vault.entry(vault_keys.entry_name(one, name))
                    in_vault = True
                except LookupError:
                    in_vault = False
                assert f"{name}=" in env_of(home) or in_vault, name
        monkeypatch.setattr(vault_part.Vault, "remove", real_remove)
        assert all(step.moved for step in keys.put_back())
        assert vault.entries() == []
    finally:
        store.close()


@vault_windows_only
def test_put_back_keeps_both_when_the_file_already_holds_another_key(data, refreshed):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    store, keys = keys_of(data)
    try:
        keys.move()
        write_env(data, {"OPENROUTER_API_KEY": "sk-or-v1-made-up-newer-key"})
        [step] = keys.put_back()
        assert vault_part.Vault(store).for_secret_source("OpenRouter key") == COMPANY["OPENROUTER_API_KEY"]
    finally:
        store.close()
    assert not step.moved and step.why
    assert "sk-or-v1-made-up-newer-key" in env_of(data)


# ── a key read through the same source as the engine's ──────────────────────────────────


@vault_windows_only
def test_a_kept_key_is_read_from_the_vault_first_then_from_its_file(data, refreshed):
    write_env(data, {"ANTHROPIC_API_KEY": COMPANY["ANTHROPIC_API_KEY"]})
    assert api._kept_key(("ANTHROPIC_API_KEY",)) == COMPANY["ANTHROPIC_API_KEY"]
    store, keys = keys_of(data)
    try:
        keys.move()
    finally:
        store.close()
    assert "ANTHROPIC_API_KEY" not in env_of(data)
    assert api._kept_key(("ANTHROPIC_API_KEY",)) == COMPANY["ANTHROPIC_API_KEY"]
    assert api._kept_key(("OPENAI_API_KEY",)) is None


def test_the_ai_accounts_page_still_finds_a_moved_key_and_names_no_value(data, refreshed, monkeypatch):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    store, keys = keys_of(data)
    try:
        keys.move()
    finally:
        store.close()
    asked = []
    monkeypatch.setattr(keycheck, "check", lambda provider, key, **_: asked.append(provider) or keycheck.OK)
    with TestClient(_app()) as client:
        answer = client.get("/api/plugins/joybot/keys", params={"today_from": "2026-11-24T00:00:00Z", "fresh": True})
    assert answer.status_code == 200
    assert [one["state"] for one in answer.json()["providers"] if one["id"] == "openrouter"] == ["ok"]
    assert asked == ["openrouter"]
    assert COMPANY["OPENROUTER_API_KEY"] not in answer.text


# ── the doors ────────────────────────────────────────────────────────────────────────────


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    return app


@vault_windows_only
def test_the_doors_move_and_put_back_and_answer_names_and_counts_only(data, second, refreshed, caplog):
    with TestClient(_app()) as client:
        before = client.get("/api/plugins/joybot/vault/keys-from-before")
        moved = client.post("/api/plugins/joybot/vault/move", json={})
        after = client.get("/api/plugins/joybot/vault/keys-from-before")
        listed = client.get("/api/plugins/joybot/vault")
        back = client.post("/api/plugins/joybot/vault/put-back", json={})
    assert before.json() == {"left": 6, "in_vault": 0}
    assert moved.status_code == 200 and all(step["moved"] for step in moved.json()["steps"])
    assert moved.json()["refreshed"] is True and moved.json()["ok"] is True
    assert after.json() == {"left": 0, "in_vault": 6}
    assert "OpenRouter key (agent2)" in {entry["name"] for entry in listed.json()["entries"]}
    assert back.status_code == 200 and all(step["moved"] for step in back.json()["steps"])
    assert back.json()["ok"] is True
    for answer in (before, moved, after, listed, back):
        assert all(value not in answer.text for value in every_value())
    assert all(value not in caplog.text for value in every_value())


@pytest.mark.parametrize(("method", "path"), [("GET", "/vault/keys-from-before"), ("POST", "/vault/move"),
                                              ("POST", "/vault/put-back")])
@pytest.mark.parametrize("level", [0x1000, 0x0000, None])
@level_windows_only
def test_a_caller_below_medium_is_refused_at_the_keys_doors(data, second, refreshed, monkeypatch, method, path, level):
    monkeypatch.setattr(low, "caller_level", lambda client, server: level)
    with TestClient(_app(), client=("127.0.0.1", 50123)) as started:
        answer = started.request(method, "/api/plugins/joybot" + path, json={})
    assert answer.status_code == 403
    assert answer.json()["detail"] == api.ONLY_FROM_THE_APP
    assert all(f"{name}=" in env_of(data) for name in COMPANY)  # nothing moved
    assert refreshed == []


@vault_windows_only
def test_the_move_door_says_not_ok_when_a_key_stayed_in_its_file(data, second, refreshed):
    store, _keys = keys_of(data)
    try:
        vault_part.Vault(store).add("OpenRouter key", "key", "sk-or-v1-made-up-other-value")
    finally:
        store.close()
    with TestClient(_app()) as client:
        moved = client.post("/api/plugins/joybot/vault/move", json={})
        left = client.get("/api/plugins/joybot/vault/keys-from-before")
    assert moved.status_code == 200 and moved.json()["ok"] is False
    assert left.json()["left"] == 1
    assert all(value not in moved.text for value in every_value())


def test_the_move_door_takes_no_body_fields(data, second, refreshed):
    with TestClient(_app()) as client:
        answer = client.post("/api/plugins/joybot/vault/move", json={"value": COMPANY["OPENROUTER_API_KEY"]})
    assert answer.status_code == 422
    assert COMPANY["OPENROUTER_API_KEY"] not in answer.text
    assert all(f"{name}=" in env_of(data) for name in COMPANY)


# ── the refresh in the gateway's process ─────────────────────────────────────────────────


def test_the_refresh_reloads_the_launch_home_and_only_hydrates_another_agents(data, second, monkeypatch):
    env_loader = __import__("hermes_cli.env_loader", fromlist=["load_hermes_dotenv"])
    hermes_constants = __import__("hermes_constants", fromlist=["get_process_hermes_home"])
    done: list = []
    monkeypatch.setattr(env_loader, "reset_secret_source_cache", lambda home=None: done.append(("reset", Path(home))))
    monkeypatch.setattr(env_loader, "load_hermes_dotenv", lambda **kw: done.append(("load", Path(kw["hermes_home"]))))
    monkeypatch.setattr(env_loader, "hydrate_profile_secret_sources", lambda home: done.append(("hydrate", Path(home))))
    monkeypatch.setattr(hermes_constants, "get_process_hermes_home", lambda: data)
    assert vault_keys.engine_refresh([data, second]) is True
    assert done == [("reset", data), ("load", data), ("reset", second), ("hydrate", second)]


def test_a_refresh_that_fails_says_so_and_never_raises(data, monkeypatch):
    env_loader = __import__("hermes_cli.env_loader", fromlist=["reset_secret_source_cache"])

    def broken(home=None):
        raise RuntimeError("no engine here")

    monkeypatch.setattr(env_loader, "reset_secret_source_cache", broken)
    assert vault_keys.engine_refresh([data]) is False


# ── the piece that puts the source in place at the engine's start ───────────────────────


@vault_windows_only
def test_move_puts_the_piece_in_each_moved_agents_folder_and_put_back_takes_it_away(data, second, refreshed):
    attach = api._part("attach")
    attach.edit_settings(data, lambda settings: settings.update(plugins={"enabled": ["joybot"]}) or True)
    store, keys = keys_of(data)
    try:
        keys.move()
        for home in (data, second):
            piece = home / "plugins" / "joybot_vault"
            assert (piece / "plugin.yaml").is_file() and (piece / "__init__.py").is_file()
            settings = attach.read_settings(home)
            assert "joybot_vault" in settings["plugins"]["enabled"]
            assert settings["secrets"]["joybot_vault"] == {"enabled": True}
            assert vault_keys.moved(home)
        assert attach.read_settings(data)["plugins"]["enabled"] == ["joybot", "joybot_vault"]
        keys.put_back()
    finally:
        store.close()
    for home in (data, second):
        assert not (home / "plugins" / "joybot_vault").exists()
        settings = attach.read_settings(home)
        assert "joybot_vault" not in settings.get("plugins", {}).get("enabled", [])
        assert "joybot_vault" not in settings.get("secrets", {})
        assert not vault_keys.moved(home)
    assert attach.read_settings(data)["plugins"]["enabled"] == ["joybot"]  # the add-on's own web API stays


@vault_windows_only
def test_attaching_again_keeps_the_piece_as_new_as_the_add_on_and_adds_none_where_keys_did_not_move(data, second,
                                                                                                    refreshed):
    attach = api._part("attach")
    write_env(second, {})  # agent2 has no key: nothing of it moves
    store, keys = keys_of(data)
    try:
        keys.move()
    finally:
        store.close()
    piece = data / "plugins" / "joybot_vault"
    (piece / "__init__.py").write_text("stale", encoding="utf-8")
    report = attach.attach_all(data, attach._VAULT_START_SOURCE.parent, write_setting=lambda home: False)
    assert report.failed == []
    assert attach.fingerprint(piece) == attach.fingerprint(attach._VAULT_START_SOURCE)
    assert not (second / "plugins" / "joybot_vault").exists()


# ── a key typed after the move goes into the Vault ───────────────────────────────────────


NEWER = "sk-or-v1-" + "f00d" * 16


@vault_windows_only
def test_a_key_typed_after_the_move_goes_into_the_vault_not_the_old_file(data, second, refreshed):
    store, keys = keys_of(data)
    try:
        keys.move()
        assert keys.save("default", "OPENROUTER_API_KEY", NEWER) == "vault"
        assert vault_part.Vault(store).for_secret_source("OpenRouter key") == NEWER
        assert keys.save("agent2", "OPENAI_API_KEY", SECOND["OPENAI_API_KEY"] + "x") == "vault"
        assert keys.save("default", "OPENAI_API_KEY", "sk-proj-made-up-new-one") == "vault"  # a new name too
        assert "OpenAI key" in {entry.name for entry in vault_part.Vault(store).entries()}
    finally:
        store.close()
    assert not any(name in env_of(home) for home in (data, second) for name in vault_keys.KEY_NAMES)
    assert api._kept_key(("OPENROUTER_API_KEY",)) == NEWER
    assert refreshed[-1] == [str(data)]


@vault_windows_only
def test_a_typed_key_the_vault_does_not_give_back_the_same_is_refused_and_the_old_line_stays(data, refreshed,
                                                                                            monkeypatch):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    store, keys = keys_of(data)
    try:
        keys.move()
        write_env(data, {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"})
        monkeypatch.setattr(vault_part.Vault, "for_secret_source", lambda self, name: "made-up-other-value-123")
        with pytest.raises(vault_part.VaultRefused) as refused:
            keys.save("default", "OPENROUTER_API_KEY", NEWER)
    finally:
        store.close()
    assert NEWER not in str(refused.value)
    assert "OPENROUTER_API_KEY=sk-or-v1-made-up-leftover" in env_of(data)  # nothing taken out on a failed save


def test_before_any_move_a_typed_key_is_left_to_the_old_file_and_nothing_is_written(data, refreshed):
    store, keys = keys_of(data)
    try:
        assert keys.save("default", "OPENROUTER_API_KEY", NEWER) == "file"
        assert keys.forget("default", "OPENROUTER_API_KEY") == "file"
        assert vault_part.Vault(store).entries() == []
    finally:
        store.close()
    assert env_of(data) == "" and refreshed == []


@vault_windows_only
def test_a_line_written_in_the_old_file_after_the_move_is_taken_out_when_the_key_is_saved(data, refreshed):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    store, keys = keys_of(data)
    try:
        keys.move()
        write_env(data, {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"})
        keys.save("default", "OPENROUTER_API_KEY", NEWER)
    finally:
        store.close()
    assert "OPENROUTER_API_KEY" not in env_of(data)


@vault_windows_only
def test_removing_a_key_after_the_move_removes_it_from_the_vault_and_any_leftover_line(data, refreshed):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    store, keys = keys_of(data)
    try:
        keys.move()
        write_env(data, {"OPENROUTER_API_KEY": "sk-or-v1-made-up-leftover"})
        assert keys.forget("default", "OPENROUTER_API_KEY") == "vault"
        assert vault_part.Vault(store).entries() == []
        assert keys.where("default") == {"moved": True, "in_vault": []}
    finally:
        store.close()
    assert "OPENROUTER_API_KEY" not in env_of(data)


@pytest.mark.parametrize(("agent", "key"), [("nobody", "OPENROUTER_API_KEY"), ("default", "PATH"),
                                            ("default", "API_SERVER_KEY"), (7, "OPENROUTER_API_KEY")])
def test_only_an_agents_engine_keys_are_kept_this_way(data, refreshed, agent, key):
    store, keys = keys_of(data)
    try:
        with pytest.raises((LookupError, ValueError)):
            keys.save(agent, key, NEWER)
        with pytest.raises((LookupError, ValueError)):
            keys.forget(agent, key)
    finally:
        store.close()


@vault_windows_only
def test_the_keys_doors_for_one_agent_keep_a_typed_key_and_answer_names_only(data, second, refreshed, caplog):
    with TestClient(_app()) as client:
        before = client.post("/api/plugins/joybot/vault/keys/save",
                             json={"agent": "default", "key": "OPENROUTER_API_KEY", "value": NEWER})
        client.post("/api/plugins/joybot/vault/move", json={})
        saved = client.post("/api/plugins/joybot/vault/keys/save",
                            json={"agent": "agent2", "key": "AGENTMAIL_API_KEY", "value": NEWER})
        where = client.get("/api/plugins/joybot/vault/keys/agent2")
        removed = client.post("/api/plugins/joybot/vault/keys/remove",
                              json={"agent": "agent2", "key": "AGENTMAIL_API_KEY"})
        unknown = client.post("/api/plugins/joybot/vault/keys/save",
                              json={"agent": "x", "key": "OPENROUTER_API_KEY", "value": NEWER})
        extra = client.post("/api/plugins/joybot/vault/keys/save",
                            json={"agent": "default", "key": "OPENROUTER_API_KEY", "value": NEWER, "host": "x.example"})
    assert before.json() == {"kept": "file", "refreshed": True}
    assert saved.json() == {"kept": "vault", "refreshed": True}
    assert where.json() == {"moved": True, "in_vault": ["OPENROUTER_API_KEY", "OPENAI_API_KEY", "AGENTMAIL_API_KEY"]}
    assert removed.json()["kept"] == "vault"
    assert unknown.status_code == 404 and extra.status_code == 422
    for answer in (before, saved, where, removed, unknown, extra):
        assert NEWER not in answer.text and all(value not in answer.text for value in every_value())
    assert NEWER not in caplog.text


@pytest.mark.parametrize(("method", "path"), [("GET", "/vault/keys/default"), ("POST", "/vault/keys/save"),
                                              ("POST", "/vault/keys/remove")])
@level_windows_only
def test_a_caller_below_medium_is_refused_at_the_doors_for_one_agents_keys(data, second, refreshed, monkeypatch,
                                                                           method, path):
    monkeypatch.setattr(low, "caller_level", lambda client, server: 0x1000)
    with TestClient(_app(), client=("127.0.0.1", 50123)) as started:
        answer = started.request(method, "/api/plugins/joybot" + path,
                                 json={"agent": "default", "key": "OPENROUTER_API_KEY", "value": NEWER})
    assert answer.status_code == 403
    assert not (data / "joybot" / "vault").exists() or not list((data / "joybot" / "vault").glob("*.vault"))


@vault_windows_only
def test_changing_an_agents_engine_key_on_the_vault_page_makes_the_engine_read_it_again(data, second, refreshed):
    with TestClient(_app()) as client:
        client.post("/api/plugins/joybot/vault/move", json={})
        changed = client.post("/api/plugins/joybot/vault/change",
                              json={"name": "OpenRouter key (agent2)", "value": NEWER})
        client.post("/api/plugins/joybot/vault/add", json={"name": "Delivery key", "kind": "key", "value": NEWER})
        other = client.post("/api/plugins/joybot/vault/change", json={"name": "Delivery key", "value": NEWER + "y"})
    assert changed.json()["refreshed"] is True and refreshed[-1] == [str(second)]
    assert "refreshed" not in other.json()


# ── send back 1 (review 165): a line left in the old file never beats the Vault ──────────


LEFTOVER = "sk-or-v1-" + "badd" * 16  # made up: what an Agent, or a line that stayed, puts in the old file


def engine_reads(home: Path, name: str) -> tuple:
    """The key as the engine's own two readers take it for that Agent: its old file first, then the environment."""
    from agent.credential_pool import get_env_prefer_dotenv
    from hermes_cli.config import get_env_value_prefer_dotenv
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    token = set_hermes_home_override(str(home))
    try:
        return get_env_value_prefer_dotenv(name), get_env_prefer_dotenv(name)
    finally:
        reset_hermes_home_override(token)


def notes_of(root: Path) -> list[tuple[str, str, str]]:
    store = store_part.BrainStore(root / "joybot")
    try:
        return [tuple(row) for row in store.read("SELECT kind, line, agent FROM inbox_notes ORDER BY id")]
    finally:
        store.close()


def add_line(home: Path, name: str, value: str) -> None:
    with (home / ".env").open("a", encoding="utf-8") as file:
        file.write(f"{name}={value}\n")


def moved_both(data: Path) -> None:
    store, keys = keys_of(data)
    try:
        assert all(step.moved for step in keys.move())
    finally:
        store.close()


@pytest.mark.parametrize("who", ["default", "agent2"])
@vault_windows_only
def test_a_line_with_another_key_written_after_the_move_holds_every_turn_and_is_never_deleted(data, second,
                                                                                           refreshed, monkeypatch,
                                                                                           who):
    # Send back 2 changed this rule (round 3 took the line out): two different keys, the Owner decides.
    moved_both(data)
    home = data if who == "default" else second
    in_vault = (COMPANY if who == "default" else SECOND)["OPENROUTER_API_KEY"]
    monkeypatch.setenv("OPENROUTER_API_KEY", in_vault)  # as the Vault's source handed it
    add_line(home, "OPENROUTER_API_KEY", LEFTOVER)
    assert engine_reads(home, "OPENROUTER_API_KEY") == (LEFTOVER, LEFTOVER)  # the fault: the file comes first
    assert vault_keys.before_turn(home) == vault_keys.TURN_TWO_KEYS
    assert vault_keys.before_turn(home) == vault_keys.TURN_TWO_KEYS  # every turn: the file's key never goes out
    assert f"OPENROUTER_API_KEY={LEFTOVER}" in env_of(home)
    [note] = [one for one in notes_of(data) if one[2] == who]  # told once
    assert note[0] == "key" and LEFTOVER not in note[1] and in_vault not in note[1]


@vault_windows_only
def test_a_copy_of_the_vaults_own_key_written_after_the_move_is_taken_out_and_read_again(data, second, refreshed,
                                                                                        monkeypatch):
    moved_both(data)
    monkeypatch.setenv("OPENROUTER_API_KEY", SECOND["OPENROUTER_API_KEY"])
    add_line(second, "OPENROUTER_API_KEY", SECOND["OPENROUTER_API_KEY"])
    assert vault_keys.before_turn(second) is None
    assert "OPENROUTER_API_KEY" not in env_of(second)
    assert refreshed[-1] == [str(second)]  # read again: the engine's writer also took it out of the environment


@vault_windows_only
def test_a_line_with_the_vaults_own_value_is_taken_out_and_the_turn_goes(data, second, refreshed):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    assert vault_keys.before_turn(data) is None
    assert "ANTHROPIC_API_KEY" not in env_of(data)


@vault_windows_only
def test_a_line_that_cannot_be_taken_out_leaves_that_agent_no_key_and_the_owner_is_told(data, second, refreshed,
                                                                                     monkeypatch):
    moved_both(data)
    add_line(second, "OPENROUTER_API_KEY", SECOND["OPENROUTER_API_KEY"])  # send back 2: only a copy is taken out
    monkeypatch.setattr(vault_keys.EngineEnv, "remove", lambda self, home, name: None)  # a writer that cannot write
    assert vault_keys.before_turn(second) == vault_keys.TURN_NO_KEY
    assert vault_keys.before_turn(second) == vault_keys.TURN_NO_KEY  # every turn, until it is taken out
    assert any(note[2] == "agent2" and "could not" in note[1] for note in notes_of(data))
    assert all(value not in note[1] for note in notes_of(data) for value in every_value())


@vault_windows_only
def test_after_any_tool_call_a_line_in_another_agents_old_file_is_seen(data, second, refreshed):
    moved_both(data)
    add_line(second, "OPENROUTER_API_KEY", SECOND["OPENROUTER_API_KEY"])  # the first Agent's tool wrote a copy
    vault_keys.after_tool(data)
    assert "OPENROUTER_API_KEY" not in env_of(second)  # a copy of the Vault's own: taken out
    add_line(second, "OPENROUTER_API_KEY", LEFTOVER)  # another key: never deleted, the Owner told (send back 2)
    vault_keys.after_tool(data)
    assert f"OPENROUTER_API_KEY={LEFTOVER}" in env_of(second)
    assert any(note[2] == "agent2" and "different" in note[1] for note in notes_of(data))


@vault_windows_only
def test_a_line_for_a_key_the_vault_does_not_hold_is_left_alone(data, second, refreshed):
    moved_both(data)
    add_line(data, "GEMINI_API_KEY", "made-up-gemini-line")  # never moved: the old file is still its place
    assert vault_keys.before_turn(data) is None
    vault_keys.after_tool(data)
    assert "GEMINI_API_KEY=made-up-gemini-line" in env_of(data)


def test_before_any_vault_the_turn_check_opens_nothing(data, second, refreshed, monkeypatch):
    def opened(*_args, **_kw):
        raise AssertionError("the store was opened")

    monkeypatch.setattr(vault_keys, "BrainStore", opened)
    assert vault_keys.before_turn(data) is None
    vault_keys.after_tool(data)


@vault_windows_only
def test_the_ai_accounts_check_asks_about_the_key_the_engine_really_uses(data, second, refreshed, monkeypatch):
    moved_both(data)
    add_line(data, "OPENROUTER_API_KEY", COMPANY["OPENROUTER_API_KEY"])
    assert api._kept_key(("OPENROUTER_API_KEY",)) == COMPANY["OPENROUTER_API_KEY"]
    assert "OPENROUTER_API_KEY" not in env_of(data)  # a copy, taken out first: the engine now uses the Vault's
    add_line(data, "OPENROUTER_API_KEY", LEFTOVER)
    assert api._kept_key(("OPENROUTER_API_KEY",)) is None  # two keys: its turns are held, so no key (send back 2)
    assert f"OPENROUTER_API_KEY={LEFTOVER}" in env_of(data)
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    monkeypatch.setattr(vault_keys.EngineEnv, "remove", lambda self, home, name: None)
    assert api._kept_key(("OPENROUTER_API_KEY",)) is None  # stuck: that Agent has no key, never the file's


@vault_windows_only
def test_changing_a_key_on_the_vault_page_takes_a_leftover_line_out(data, second, refreshed):
    moved_both(data)
    add_line(second, "OPENROUTER_API_KEY", NEWER)  # send back 2: the line goes once it is the Vault's own key
    with TestClient(_app()) as client:
        client.post("/api/plugins/joybot/vault/change", json={"name": "OpenRouter key (agent2)", "value": NEWER})
    assert "OPENROUTER_API_KEY" not in env_of(second)


# ── send back 1: Move and Put them back never run at the same moment ─────────────────────


def where_each_key_is(data: Path, second: Path) -> dict:
    store = store_part.BrainStore(data / "joybot")
    try:
        names = {entry.name for entry in vault_part.Vault(store).entries()}
    finally:
        store.close()
    found = {}
    for agent, home, keys in (("default", data, COMPANY), ("agent2", second, SECOND)):
        for key in keys:
            found[(agent, key)] = (f"{key}=" in env_of(home), vault_keys.entry_name(agent, key) in names)
    return found


def test_two_moves_and_two_put_backs_at_once_never_leave_a_key_in_neither_place(data, second, refreshed,
                                                                               monkeypatch):
    import threading
    import time

    def slowly(real):  # widens the moment between reading one place and forgetting the other, as review 165 did
        def run(*args, **kwargs):
            time.sleep(0.005)
            return real(*args, **kwargs)

        return run

    monkeypatch.setattr(vault_keys.EngineEnv, "remove", slowly(vault_keys.EngineEnv.remove))
    monkeypatch.setattr(vault_part.Vault, "remove", slowly(vault_part.Vault.remove))
    refused: list[str] = []
    for _round in range(15):
        start = threading.Barrier(4)

        def press(what: str) -> None:
            store = store_part.BrainStore(data / "joybot")
            try:
                keys = vault_keys.Keys(store, data)
                start.wait()
                try:
                    keys.move() if what == "move" else keys.put_back()
                except vault_part.VaultRefused as refusal:
                    refused.append(str(refusal))
            finally:
                store.close()

        presses = [threading.Thread(target=press, args=(what,)) for what in ("move", "put-back", "move", "put-back")]
        for one in presses:
            one.start()
        for one in presses:
            one.join(60)
        for place, (in_file, in_vault) in where_each_key_is(data, second).items():
            assert in_file or in_vault, f"{place} is in neither place"
    assert set(refused) <= {vault_keys.ALREADY_MOVING}  # send back 2: a press now waits up to 2 s before refusing


@pytest.mark.parametrize("first", ["move", "put-back"])
@vault_windows_only
def test_a_press_that_lands_inside_another_never_loses_the_key_it_is_moving(data, second, refreshed, monkeypatch,
                                                                            first):
    import threading

    if first == "put-back":
        moved_both(data)
    real_remove, real_forget, other, said = vault_keys.EngineEnv.remove, vault_part.Vault.remove, [], []

    def press_the_other() -> None:  # the Owner's second press, run to its end inside the first one's step
        if other:
            return
        other.append(1)

        def run() -> None:
            store = store_part.BrainStore(data / "joybot")
            try:
                keys = vault_keys.Keys(store, data)
                keys.put_back() if first == "move" else keys.move()
            except vault_part.VaultRefused as refusal:
                said.append(str(refusal))
            finally:
                store.close()

        thread = threading.Thread(target=run)
        thread.start()
        thread.join(60)

    def remove_line(self, home, name):  # the move: read back the same, about to take the line out
        press_the_other()
        return real_remove(self, home, name)

    def forget(self, name):  # the put back: line read back the same, about to forget the Vault's copy
        press_the_other()
        return real_forget(self, name)

    monkeypatch.setattr(vault_keys.EngineEnv, "remove", remove_line)
    monkeypatch.setattr(vault_part.Vault, "remove", forget)
    store, keys = keys_of(data)
    try:
        keys.move() if first == "move" else keys.put_back()
    finally:
        store.close()
    for place, (in_file, in_vault) in where_each_key_is(data, second).items():
        assert in_file or in_vault, f"{place} is in neither place"
    assert said == [vault_keys.ALREADY_MOVING]


def test_a_second_press_while_the_keys_are_moving_is_told_so_and_changes_nothing(data, second, refreshed):
    with vault_keys.holding(data, wait=0):
        with TestClient(_app()) as client:
            moved = client.post("/api/plugins/joybot/vault/move", json={})
            back = client.post("/api/plugins/joybot/vault/put-back", json={})
    for answer in (moved, back):
        assert answer.status_code == 422 and answer.json()["detail"] == vault_keys.ALREADY_MOVING
    assert all(f"{name}=" in env_of(data) for name in COMPANY)


# ── send back 1: points 3, 4 and 5 ───────────────────────────────────────────────────────


@vault_windows_only
def test_a_typed_key_goes_where_the_engine_reads_it_when_the_switch_is_off(data, second, refreshed):
    # Send back 2 reversed round 3's point 3: with the switch off the engine reads the old file, not the Vault.
    moved_both(data)
    api._part("attach").edit_settings(second, lambda settings: settings.pop("secrets", None) is not None)
    assert not vault_keys.moved(second)
    store, keys = keys_of(data)
    try:
        assert keys.save("agent2", "OPENROUTER_API_KEY", NEWER) == "file"
        assert keys.forget("agent2", "OPENAI_API_KEY") == "file"
        assert keys.where("agent2")["moved"] is False
        assert keys.save("default", "OPENROUTER_API_KEY", NEWER) == "vault"  # the Company's switch is on
    finally:
        store.close()


@vault_windows_only
def test_put_back_forgets_nothing_in_the_vault_when_its_line_was_not_written(data, refreshed):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    moved_both(data)

    class WritesNothing(vault_keys.EngineEnv):
        def write(self, home, name, value):  # the engine's writer returns quietly when it may not write
            return None

    store = store_part.BrainStore(data / "joybot")
    try:
        [step] = vault_keys.Keys(store, data, env=WritesNothing()).put_back()
        assert step.moved is False and step.why == vault_keys.NOT_WRITTEN
        assert vault_part.Vault(store).for_secret_source("OpenRouter key") == COMPANY["OPENROUTER_API_KEY"]
    finally:
        store.close()


def test_a_move_when_the_vault_cannot_be_shut_leaves_everything_as_it_was_the_switch_included(data, second,
                                                                                            refreshed, monkeypatch):
    before = {home: env_of(home) for home in (data, second)}

    def not_safe(self, *_args, **_kw):
        raise vault_part.NotSafe(vault_part.LEFT_OPEN)

    monkeypatch.setattr(vault_part.Vault, "add", not_safe)
    store, keys = keys_of(data)
    try:
        steps = keys.move()
    finally:
        store.close()
    assert steps and all(not step.moved and step.why == vault_part.LEFT_OPEN for step in steps)
    for home in (data, second):
        assert env_of(home) == before[home]
        assert not vault_keys.moved(home) and not (home / "plugins" / "joybot_vault").exists()
    with TestClient(_app()) as client:
        assert client.post("/api/plugins/joybot/vault/move", json={}).json()["ok"] is False


@vault_windows_only
def test_an_agent_whose_folder_cannot_be_changed_keeps_its_keys_and_the_others_move(data, second, refreshed,
                                                                                  monkeypatch):
    real = vault_keys.place_vault_start

    def refuses_agent2(home):
        if Path(home) == second:
            raise PermissionError("made-up: this folder cannot be written")
        return real(home)

    monkeypatch.setattr(vault_keys, "place_vault_start", refuses_agent2)
    store, keys = keys_of(data)
    try:
        steps = keys.move()
    finally:
        store.close()
    assert all(step.moved for step in steps if step.agent == "default")
    assert {step.why for step in steps if step.agent == "agent2"} == {vault_keys.NOT_SWITCHED}
    assert env_of(second).count("_API_KEY=") == len(SECOND)
    assert refreshed and str(data) in refreshed[-1]


# ── send back 2 (review 165, round 2): the sweep takes out only a copy of the Vault's own key, where it moved ──


def owner_keeps(data: Path, name: str, value: str) -> None:
    """The Owner's own entry on the Vault page, with no press on Move."""
    store = store_part.BrainStore(data / "joybot")
    try:
        vault_part.Vault(store).add(name, "key", value)
    finally:
        store.close()


@vault_windows_only
def test_the_owners_own_vault_entry_never_takes_a_key_out_of_an_old_file_that_did_not_move(data, second, refreshed):
    owner_keeps(data, "OpenRouter key", "sk-or-v1-" + "0e0e" * 16)  # his own key, under the drawing's own name
    assert not vault_keys.moved(data)
    assert vault_keys.before_turn(data) is None
    vault_keys.after_tool(second)
    assert f"OPENROUTER_API_KEY={COMPANY['OPENROUTER_API_KEY']}" in env_of(data)  # the engine still has its key
    assert engine_reads(data, "OPENROUTER_API_KEY")[0] == COMPANY["OPENROUTER_API_KEY"]
    assert api._kept_key(("OPENROUTER_API_KEY",)) == COMPANY["OPENROUTER_API_KEY"]  # what the engine really uses
    store, keys = keys_of(data)
    try:
        assert keys.save("default", "OPENROUTER_API_KEY", NEWER) == "file"  # a typed key: where the engine reads
        assert keys.forget("default", "ANTHROPIC_API_KEY") == "file"
        assert keys.where("default")["moved"] is False
    finally:
        store.close()


@vault_windows_only
def test_the_same_value_under_that_name_stays_in_the_old_file_while_the_switch_is_off(data, second, refreshed):
    owner_keeps(data, "OpenRouter key", COMPANY["OPENROUTER_API_KEY"])
    assert vault_keys.before_turn(data) is None
    vault_keys.after_tool(data)
    with TestClient(_app()) as client:  # "Change" on the Vault page runs the sweep itself
        client.post("/api/plugins/joybot/vault/change", json={"name": "OpenRouter key",
                                                              "value": COMPANY["OPENROUTER_API_KEY"]})
    assert f"OPENROUTER_API_KEY={COMPANY['OPENROUTER_API_KEY']}" in env_of(data)


@vault_windows_only
def test_a_key_move_left_in_its_old_file_is_never_deleted_and_its_turns_wait_for_the_owner(data, second, refreshed):
    owner_keeps(data, "OpenRouter key", "sk-or-v1-" + "0e0e" * 16)
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    assert steps[("default", "OPENROUTER_API_KEY")].moved is False  # "this one stayed in its old file"
    vault_keys.after_tool(second)  # any Agent's next tool call
    assert f"OPENROUTER_API_KEY={COMPANY['OPENROUTER_API_KEY']}" in env_of(data)
    assert vault_keys.before_turn(data) == vault_keys.TURN_TWO_KEYS
    assert vault_keys.before_turn(data) == vault_keys.TURN_TWO_KEYS  # every turn, until he chooses
    assert f"OPENROUTER_API_KEY={COMPANY['OPENROUTER_API_KEY']}" in env_of(data)
    told = [note for note in notes_of(data) if note[2] == "default"]
    assert len(told) == 1 and "different" in told[0][1]  # told once
    assert all(value not in told[0][1] for value in every_value())


@vault_windows_only
def test_a_key_put_back_leaves_beside_another_line_is_never_deleted(data, refreshed):
    write_env(data, {"OPENROUTER_API_KEY": COMPANY["OPENROUTER_API_KEY"]})
    moved_both(data)
    add_line(data, "OPENROUTER_API_KEY", LEFTOVER)
    store, keys = keys_of(data)
    try:
        [step] = keys.put_back()
    finally:
        store.close()
    assert step.why == vault_keys.DIFFERENT_IN_FILE.format(name="OpenRouter key")  # "Remove one of the two first"
    vault_keys.after_tool(data)
    assert vault_keys.before_turn(data) == vault_keys.TURN_TWO_KEYS
    assert f"OPENROUTER_API_KEY={LEFTOVER}" in env_of(data)


def test_a_key_is_never_in_neither_place_over_moves_put_backs_typed_keys_and_sweeps_in_any_order(data, second,
                                                                                                refreshed):
    import random

    def places(agent: str, home: Path, key: str) -> set[str]:
        store = store_part.BrainStore(data / "joybot")
        try:
            vault = vault_part.Vault(store)
            try:
                in_vault = {vault.for_secret_source(vault_keys.entry_name(agent, key))}
            except LookupError:
                in_vault = set()
        finally:
            store.close()
        line = next((one.split("=", 1)[1] for one in env_of(home).splitlines() if one.startswith(f"{key}=")), None)
        return in_vault | ({line} if line else set())

    homes = {"default": data, "agent2": second}
    watched = [("default", "OPENROUTER_API_KEY"), ("default", "ANTHROPIC_API_KEY"), ("agent2", "OPENROUTER_API_KEY"),
               ("agent2", "OPENAI_API_KEY")]
    for seed in range(12):
        chance = random.Random(seed)
        for _step in range(14):
            before = {one: places(one[0], homes[one[0]], one[1]) for one in watched}
            agent_id, key = chance.choice(watched)
            what = chance.choice(["move", "put_back", "save", "forget", "turn", "tool", "line", "own"])
            store, keys = keys_of(data)
            try:
                if what == "move":
                    keys.move()
                elif what == "put_back":
                    keys.put_back()
                elif what == "save":
                    value = f"sk-typed-{seed}-{_step}"
                    if keys.save(agent_id, key, value) == "file":
                        vault_keys.EngineEnv().write(homes[agent_id], key, value)
                    before[(agent_id, key)] = {value}
                elif what == "forget":
                    if keys.forget(agent_id, key) == "file":
                        vault_keys.EngineEnv().remove(homes[agent_id], key)
                    before[(agent_id, key)] = None  # removed on purpose
                elif what == "turn":
                    vault_keys.before_turn(homes[agent_id])
                elif what == "tool":
                    vault_keys.after_tool(homes[agent_id])
                elif what == "line":  # a line written over the old one: another key, or a copy of one it held
                    copies = sorted(before[(agent_id, key)] or {"sk-line"})
                    vault_keys.EngineEnv().write(homes[agent_id], key, chance.choice([f"sk-line-{seed}-{_step}", *copies]))
                    before[(agent_id, key)] = None
                else:  # the Owner's own entry on the Vault page
                    try:
                        vault_part.Vault(store).add(vault_keys.entry_name(agent_id, key), "key", f"sk-own-{seed}")
                    except vault_part.VaultRefused:
                        pass  # an entry under that name already: nothing changes
            finally:
                store.close()
            for one in watched:
                if before[one]:
                    assert before[one] <= places(one[0], homes[one[0]], one[1]), f"seed {seed}: {what} lost {one}"


@vault_windows_only
def test_a_settings_key_for_the_same_provider_keeps_that_key_in_its_old_file_and_changes_nothing(data, second,
                                                                                                 refreshed):
    settings = data / "config.yaml"
    settings.write_text("model:\n  provider: openrouter\n  default: made-up/model\n  api_key: sk-or-v1-made-up-in-"
                        "settings\n", encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    stayed = steps[("default", "OPENROUTER_API_KEY")]
    assert stayed.moved is False and stayed.why == vault_keys.IN_SETTINGS.format(name="OpenRouter key")
    assert "sk-or-v1-made-up" not in stayed.why
    assert f"OPENROUTER_API_KEY={COMPANY['OPENROUTER_API_KEY']}" in env_of(data)
    assert steps[("default", "ANTHROPIC_API_KEY")].moved is True  # the others move
    assert steps[("agent2", "OPENROUTER_API_KEY")].moved is True  # another Agent's settings are its own
    model = api._part("attach").read_settings(data)["model"]  # read only: the settings key is as it was
    assert model["api_key"] == "sk-or-v1-made-up-in-settings" and model["provider"] == "openrouter"


@pytest.mark.parametrize("settings", [
    "providers:\n  openrouter:\n    api_key: sk-or-v1-made-up-in-settings\n",
    "custom_providers:\n- name: mine\n  key_env: OPENROUTER_API_KEY\n  api_key: sk-or-v1-made-up-in-settings\n",
    "auxiliary:\n  vision:\n    provider: openrouter\n    api_key: sk-or-v1-made-up-in-settings\n",
])
def test_each_place_the_engine_keeps_a_settings_key_is_looked_at(data, second, refreshed, settings):
    (data / "config.yaml").write_text(settings, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    assert steps[("default", "OPENROUTER_API_KEY")].why == vault_keys.IN_SETTINGS.format(name="OpenRouter key")


@vault_windows_only
def test_the_turn_check_answers_within_its_time_while_the_store_is_held_by_another_writer(data, second, refreshed):
    import sqlite3
    import time

    owner_keeps(data, "OpenRouter key", "sk-or-v1-" + "0e0e" * 16)
    store, keys = keys_of(data)
    try:
        keys.move()  # the Company's OpenRouter key stays beside the Owner's own: its turns are held
    finally:
        store.close()
    holder = sqlite3.connect(data / "joybot" / store_part.STORE_FILE, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")  # another writer holds the store: the note cannot be written
    try:
        started = time.monotonic()
        answer = vault_keys.before_turn(data)
        took = time.monotonic() - started
    finally:
        holder.execute("ROLLBACK")
        holder.close()
    assert answer == vault_keys.TURN_TWO_KEYS  # the hold is kept; the note may be lost
    assert took < vault_keys.HOOK_SECONDS + 1.0


# ── brief 227, send-back 2: the turn check compares, it hands nothing over ────────────────────
# Since brief 224 every hand-over is counted, which writes the store. The turn check only compares the Vault's key
# with a line of an Agent's old file: it needs no count and no write, so another writer holding the store changes
# nothing in its answer. Windows' protection is stood in for (`test_vault_hand_overs.py`), so these run everywhere,
# and the Vault's clock is held: a count that is asked for is refused at once, never waited for.


@pytest.fixture
def stood_in(monkeypatch) -> list:
    monkeypatch.setattr(vault_part, "_crypt", lambda data, *, protect: bytes(byte ^ 0x5A for byte in data))
    monkeypatch.setattr(vault_part, "_shut", lambda folder: True)
    monkeypatch.setattr(vault_part.Vault, "_ready", lambda self: self._folder.mkdir(parents=True, exist_ok=True))
    ticks = [1000.0]

    def clock() -> float:
        ticks[0] += 1.0
        return ticks[0]

    monkeypatch.setattr(vault_part, "_clock", clock)
    monkeypatch.setattr(vault_part, "_sleep", lambda wait: None)
    monkeypatch.setattr(store_part, "_WRITE_WAIT_S", 0.0)
    asked: list = []
    real = vault_part.Vault._count

    def count(self, name, where, to):
        asked.append((name, to))
        return real(self, name, where, to)

    monkeypatch.setattr(vault_part.Vault, "_count", count)
    return asked


def turn_check_while_held(data: Path) -> str | None:
    import sqlite3

    holder = sqlite3.connect(data / "joybot" / store_part.STORE_FILE, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")  # another writer holds the store
    try:
        return vault_keys.before_turn(data)
    finally:
        holder.execute("ROLLBACK")
        holder.close()


def test_the_turn_check_says_two_keys_differ_while_the_store_is_held_and_counts_nothing(data, second, refreshed,
                                                                                         stood_in):
    owner_keeps(data, "OpenRouter key", "sk-or-v1-" + "0e0e" * 16)
    store, keys = keys_of(data)
    try:
        keys.move()  # the Company's OpenRouter key stays beside the Owner's own: its turns are held
    finally:
        store.close()
    stood_in.clear()
    assert turn_check_while_held(data) == vault_keys.TURN_TWO_KEYS
    assert stood_in == []  # compared, not handed over: no count asked for


def test_the_turn_check_takes_out_a_copy_of_the_vaults_own_key_while_the_store_is_held(data, second, refreshed,
                                                                                        stood_in):
    moved_both(data)
    add_line(data, "OPENROUTER_API_KEY", COMPANY["OPENROUTER_API_KEY"])  # a copy of the Vault's own: to take out
    stood_in.clear()
    assert turn_check_while_held(data) is None
    assert "OPENROUTER_API_KEY=" not in env_of(data)
    assert stood_in == []


def test_a_key_handed_to_the_engine_is_still_counted(data, second, refreshed, stood_in):
    moved_both(data)
    store = store_part.BrainStore(data / "joybot")
    try:
        assert vault_part.Vault(store).for_secret_source("OpenRouter key") == COMPANY["OPENROUTER_API_KEY"]
    finally:
        store.close()
    assert stood_in[-1:] == [("OpenRouter key", "secret source")]


@vault_windows_only
def test_a_sweep_that_cannot_finish_in_its_time_holds_the_turn(data, second, refreshed, monkeypatch):
    import time

    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])  # a copy of the Vault's own: to take out
    real = vault_keys.EngineEnv.remove
    monkeypatch.setattr(vault_keys, "HOOK_SECONDS", 0.5)  # the clock held: a writer slower than the limit

    def slow(self, home, name):
        time.sleep(1.5)
        return real(self, home, name)

    monkeypatch.setattr(vault_keys.EngineEnv, "remove", slow)
    started = time.monotonic()
    assert vault_keys.before_turn(data) == vault_keys.TURN_WAIT  # never "go"
    assert time.monotonic() - started < 1.2
    time.sleep(1.5)  # the sweep ends on its own; the next turn goes
    monkeypatch.setattr(vault_keys.EngineEnv, "remove", real)
    assert vault_keys.before_turn(data) is None


@vault_windows_only
def test_a_busy_lock_never_lets_a_turn_go(data, second, refreshed):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    with vault_keys.holding(data, wait=0):
        assert vault_keys.before_turn(data) == vault_keys.TURN_WAIT
        assert f"ANTHROPIC_API_KEY={COMPANY['ANTHROPIC_API_KEY']}" in env_of(data)
    assert vault_keys.before_turn(data) is None


@vault_windows_only
def test_the_sweep_takes_nothing_out_while_another_run_holds_the_lock(data, second, refreshed):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    store, keys = keys_of(data)
    try:
        with vault_keys.holding(data, wait=0):
            with pytest.raises(vault_part.VaultRefused):
                keys.leftovers([data], wait=0)
            assert f"ANTHROPIC_API_KEY={COMPANY['ANTHROPIC_API_KEY']}" in env_of(data)
    finally:
        store.close()


@vault_windows_only
def test_a_press_waits_a_moment_for_a_sweep_before_saying_already_moving(data, second, refreshed):
    import threading
    import time

    def sweep_holds_briefly() -> None:
        with vault_keys.holding(data, wait=0):
            started.set()
            time.sleep(0.5)

    started = threading.Event()
    sweep = threading.Thread(target=sweep_holds_briefly)
    sweep.start()
    started.wait(5)
    store, keys = keys_of(data)
    try:
        assert all(step.moved for step in keys.move())  # waited, then moved: not "already moving"
    finally:
        store.close()
        sweep.join(5)


# ── brief 179: the last two fail-opens of review 165 ─────────────────────────────────────

BROKEN_SETTINGS = "model: [not closed\n  provider: {\n"  # text the engine's reader cannot read


@vault_windows_only
def test_settings_that_cannot_be_read_hold_the_turn_and_no_hook_raises(data, second, refreshed):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    (data / "config.yaml").write_text(BROKEN_SETTINGS, encoding="utf-8")
    with pytest.raises(Exception):
        api._part("attach").read_settings(data)  # the fault: these settings cannot be read
    assert vault_keys.before_turn(data) == vault_keys.TURN_SETTINGS_UNREAD  # cannot tell: held, never "go"
    assert f"ANTHROPIC_API_KEY={COMPANY['ANTHROPIC_API_KEY']}" in env_of(data)  # nothing touched
    assert vault_keys.after_tool(data) is None  # never raises
    add_line(second, "OPENROUTER_API_KEY", SECOND["OPENROUTER_API_KEY"])  # the other Agent is still swept
    vault_keys.after_tool(second)
    assert "OPENROUTER_API_KEY" not in env_of(second)
    assert all(value not in vault_keys.TURN_SETTINGS_UNREAD for value in every_value())


@vault_windows_only
def test_with_settings_that_cannot_be_read_the_ai_accounts_page_is_refused_in_words(data, second, refreshed):
    moved_both(data)
    (data / "config.yaml").write_text(BROKEN_SETTINGS, encoding="utf-8")
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault_keys.kept_key(data, ("OPENROUTER_API_KEY",))  # no key handed: the page shows it unchecked
    assert str(refused.value) == vault_keys.SETTINGS_UNREAD


@vault_windows_only
def test_a_turn_check_that_fails_in_any_other_way_holds_the_turn(data, second, refreshed, monkeypatch):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])

    def no_thread(*_args, **_kw):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(vault_keys.threading, "Thread", no_thread)
    assert vault_keys.before_turn(data) == vault_keys.TURN_CANNOT_CHECK
    assert vault_keys.after_tool(data) is None


@pytest.mark.parametrize("section", [
    {"enabled": True, "timeout_seconds": 5},  # the reviewer's case: one more word in the section
    {"enabled": True, "override_existing": True},
    {"enabled": 1}, {"enabled": "yes"}, {"enabled": "true"},
    {"enabled": True},
    {"enabled": False}, {"enabled": 0}, {"enabled": ""}, {"enabled": None}, {}, {"timeout_seconds": 5},
    "enabled", None, ["enabled"],
])
def test_the_switch_is_read_as_the_engine_reads_it(section):
    engine_says = vault_keys.VaultSource().is_enabled(section)  # what the engine's registry asks this source
    assert api._part("attach").vault_source_enabled({"secrets": {vault_keys.SOURCE_NAME: section}}) is engine_says


@pytest.mark.parametrize("settings", [None, "on", [], {"secrets": None}, {"secrets": ["joybot_vault"]},
                                      {"secrets": {"other": {"enabled": True}}}])
def test_settings_with_no_switch_are_off(settings):
    assert api._part("attach").vault_source_enabled(settings) is False


@vault_windows_only
def test_with_one_more_word_in_the_switch_the_keys_are_still_moved_and_a_copy_is_taken_out(data, second, refreshed):
    moved_both(data)
    text = (data / "config.yaml").read_text(encoding="utf-8")
    assert "joybot_vault:\n    enabled: true\n" in text
    (data / "config.yaml").write_text(text.replace("joybot_vault:\n    enabled: true\n",
                                                   "joybot_vault:\n    enabled: true\n    timeout_seconds: 5\n"),
                                      encoding="utf-8")
    assert vault_keys.moved(data) is True
    store, keys = keys_of(data)
    try:
        assert keys.where("default")["moved"] is True
        assert keys.save("default", "GEMINI_API_KEY", "made-up-gemini-typed") == "vault"  # where the engine reads
    finally:
        store.close()
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    assert vault_keys.before_turn(data) is None
    assert "ANTHROPIC_API_KEY" not in env_of(data)  # the sweep is on: the file's line never sits beside the Vault's


@vault_windows_only
def test_a_store_that_cannot_be_opened_holds_the_turn(data, second, refreshed, monkeypatch):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])

    def will_not_open(*_args, **_kw):
        raise store_part.sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(vault_keys, "BrainStore", will_not_open)
    assert vault_keys.before_turn(data) == vault_keys.TURN_WAIT  # never "go"
    assert vault_keys.after_tool(data) is None
    assert f"ANTHROPIC_API_KEY={COMPANY['ANTHROPIC_API_KEY']}" in env_of(data)


@pytest.mark.parametrize("press", ["move", "put_back"])
@vault_windows_only
def test_put_back_waits_for_the_lock_as_move_does(data, second, refreshed, monkeypatch, press):
    import time
    import types

    if press == "put_back":
        moved_both(data)
    (data / "joybot").mkdir(exist_ok=True)
    held = open(data / "joybot" / vault_keys._LOCK, "a+b")  # another run holds the lock
    assert vault_keys._try_lock(held)
    waited: list[float] = []

    def sleep(seconds: float) -> None:  # the clock held: the other run ends at the press's first wait
        waited.append(seconds)
        vault_keys._unlock(held)

    monkeypatch.setattr(vault_keys, "time", types.SimpleNamespace(monotonic=time.monotonic, sleep=sleep))
    store, keys = keys_of(data)
    try:
        steps = getattr(keys, press)()  # waited, then ran: not "already moving"
    finally:
        store.close()
        held.close()
    assert waited and steps and all(step.moved for step in steps)


@vault_windows_only
def test_the_hooks_open_the_store_for_short_waits_only(data, second, refreshed, monkeypatch):
    moved_both(data)
    opened: list[dict] = []
    waits: list[float] = []
    real_store, real_leftovers = vault_keys.BrainStore, vault_keys.Keys.leftovers

    def store(folder, **kw):
        opened.append(kw)
        return real_store(folder, **kw)

    def leftovers(self, homes, **kw):
        waits.append(kw.get("wait", vault_keys._PRESS_WAIT_SECONDS))
        return real_leftovers(self, homes, **kw)

    monkeypatch.setattr(vault_keys, "BrainStore", store)
    monkeypatch.setattr(vault_keys.Keys, "leftovers", leftovers)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    assert vault_keys.before_turn(data) is None
    add_line(second, "OPENROUTER_API_KEY", SECOND["OPENROUTER_API_KEY"])
    vault_keys.after_tool(data)
    assert len(opened) == 2 and len(waits) == 2
    for kw, wait in zip(opened, waits):
        busy = kw.get("busy_ms", 5000) / 1000 * kw.get("attempts", 5)  # the store's own defaults when not given
        assert busy + wait < vault_keys.HOOK_SECONDS  # the store and the lock are each given up within the hook's time


# ── brief 179, point 4: an api_key in the settings whose provider Move cannot tell ──────────

MODEL_KEYS = [key for key in COMPANY if key != "AGENTMAIL_API_KEY"]


@pytest.mark.parametrize(("settings", "stays"), [
    ("model:\n  provider: OpenRouter\n  api_key: made-up-in-settings\n", {"OPENROUTER_API_KEY"}),
    ("providers:\n  OpenRouter:\n    api_key: made-up-in-settings\n", {"OPENROUTER_API_KEY"}),
    ("auxiliary:\n  vision:\n    provider: ANTHROPIC\n    api_key: made-up-in-settings\n", {"ANTHROPIC_API_KEY"}),
    ("custom_providers:\n- name: mine\n  base_url: https://OpenRouter.ai/api/v1\n  api_key: made-up-in-settings\n",
     {"OPENROUTER_API_KEY"}),
    ("custom_providers:\n- name: local\n  base_url: http://localhost:8080/v1\n  api_key: made-up-in-settings\n",
     set()),  # another provider's key: every key moves
    ("model:\n  provider: deepseek\n  api_key: made-up-in-settings\n", set()),
])
@vault_windows_only
def test_a_settings_key_is_matched_to_its_provider_without_case_and_by_its_address(data, second, refreshed,
                                                                                 settings, stays):
    (data / "config.yaml").write_text(settings, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {step.key: step for step in keys.move() if step.agent == "default"}
    finally:
        store.close()
    assert {key for key, step in steps.items() if not step.moved} == stays
    for key in stays:
        assert steps[key].why == vault_keys.IN_SETTINGS.format(name=vault_keys._LABELS[key])


@pytest.mark.parametrize("settings", [
    "model:\n  default: made-up/model\n  api_key: made-up-in-settings\n",  # no provider named
    "model:\n  provider: auto\n  api_key: made-up-in-settings\n",
    "custom_providers:\n- name: mine\n  api_key: made-up-in-settings\n",  # another name, no address
    "auxiliary:\n  vision:\n    provider: custom\n    api_key: made-up-in-settings\n",
])
@vault_windows_only
def test_a_settings_key_whose_provider_cannot_be_told_keeps_that_agents_model_keys_and_says_why(data, second,
                                                                                               refreshed, settings):
    (data / "config.yaml").write_text(settings, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    for key in MODEL_KEYS:
        assert steps[("default", key)].moved is False
        assert steps[("default", key)].why == vault_keys.SETTINGS_UNKNOWN
        assert f"{key}={COMPANY[key]}" in env_of(data)
    assert steps[("default", "AGENTMAIL_API_KEY")].moved is True  # no model section holds the AgentMail key
    assert all(step.moved for (who, _key), step in steps.items() if who == "agent2")  # its settings are its own
    assert "made-up-in-settings" not in vault_keys.SETTINGS_UNKNOWN
    assert "made-up-in-settings" in (data / "config.yaml").read_text(encoding="utf-8")  # read only


@vault_windows_only
def test_settings_that_cannot_be_read_keep_that_agents_keys_in_its_old_file(data, second, refreshed):
    (data / "config.yaml").write_text(BROKEN_SETTINGS, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    for key in COMPANY:
        assert steps[("default", key)].moved is False and steps[("default", key)].why == vault_keys.MOVE_SETTINGS_UNREAD
    assert env_of(data).count("_API_KEY=") == len(COMPANY)
    assert all(step.moved for (who, _key), step in steps.items() if who == "agent2")


@vault_windows_only
def test_the_engines_id_for_openai_is_matched_too(data, second, refreshed):
    (second / "config.yaml").write_text("model:\n  provider: openai-api\n  api_key: made-up-in-settings\n",
                                        encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    assert steps[("agent2", "OPENAI_API_KEY")].why == vault_keys.IN_SETTINGS.format(name="OpenAI key")
    assert steps[("agent2", "OPENROUTER_API_KEY")].moved is True


# ── brief 179, send back 1 (review 165, round 4) ─────────────────────────────────────────


@pytest.mark.parametrize("text", ["- model\n- provider\n", "openrouter\n", "42\n"])
@vault_windows_only
def test_settings_that_are_no_mapping_hold_the_turn_as_settings_that_cannot_be_read(data, second, refreshed, text):
    moved_both(data)
    add_line(data, "OPENROUTER_API_KEY", LEFTOVER)  # another key: the engine would start on it
    (data / "config.yaml").write_text(text, encoding="utf-8")
    assert api._part("attach").read_settings(data) == {}  # the fault: the engine's reader sees an empty file
    assert vault_keys.before_turn(data) == vault_keys.TURN_SETTINGS_UNREAD
    assert vault_keys.after_tool(data) is None
    with pytest.raises(vault_part.VaultRefused):
        vault_keys.kept_key(data, ("OPENROUTER_API_KEY",))
    assert f"OPENROUTER_API_KEY={LEFTOVER}" in env_of(data)


@pytest.mark.parametrize("text", ["- model\n", "openrouter\n", "42\n"])
def test_move_keeps_the_keys_of_an_agent_whose_settings_are_no_mapping_and_says_why(data, second, refreshed, text):
    (data / "config.yaml").write_text(text, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {(step.agent, step.key): step for step in keys.move()}
    finally:
        store.close()
    assert {steps[("default", key)].why for key in COMPANY} == {vault_keys.MOVE_SETTINGS_UNREAD}
    assert env_of(data).count("_API_KEY=") == len(COMPANY)


@pytest.mark.parametrize("text", ["", "{}\n", "# only a note\n"])
def test_an_empty_settings_file_is_still_read_as_empty(data, text):
    (data / "config.yaml").write_text(text, encoding="utf-8")
    assert api._part("attach").read_settings(data, strict=True) == {}


@vault_windows_only
def test_a_sweep_that_fails_for_another_reason_holds_the_turn(data, second, refreshed, monkeypatch):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])

    def fails(self, homes, **kw):
        raise RuntimeError("made-up failure")

    monkeypatch.setattr(vault_keys.Keys, "leftovers", fails)
    assert vault_keys.before_turn(data) == vault_keys.TURN_NO_KEY  # never "go"
    assert f"ANTHROPIC_API_KEY={COMPANY['ANTHROPIC_API_KEY']}" in env_of(data)


def test_where_no_vault_folder_exists_the_turn_goes_whatever_the_settings(data, second, refreshed, monkeypatch):
    (data / "config.yaml").write_text(BROKEN_SETTINGS, encoding="utf-8")  # nothing moved: the old file is the place

    def opened(*_args, **_kw):
        raise AssertionError("the store was opened")

    monkeypatch.setattr(vault_keys, "BrainStore", opened)
    assert not (data / "joybot" / "vault").exists()
    assert vault_keys.before_turn(data) is None
    assert vault_keys.after_tool(data) is None


@pytest.mark.parametrize(("settings", "stays"), [
    ("model:\n  provider: openrouter\n  api: made-up-in-settings\n", {"OPENROUTER_API_KEY"}),  # the older word
    ("auxiliary:\n  vision:\n    provider: anthropic\n    api: made-up-in-settings\n", {"ANTHROPIC_API_KEY"}),
    ("providers:\n  openrouter:\n    api: https://openrouter.ai/api/v1\n", set()),  # there `api` is the address
    ("providers:\n  mine:\n    api: https://OPENROUTER.AI/api/v1\n    api_key: made-up-in-settings\n",
     {"OPENROUTER_API_KEY"}),
])
@vault_windows_only
def test_the_older_word_api_is_a_key_except_in_the_keyed_providers_where_it_is_the_address(data, second, refreshed,
                                                                                           settings, stays):
    (data / "config.yaml").write_text(settings, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {step.key: step for step in keys.move() if step.agent == "default"}
    finally:
        store.close()
    assert {key for key, step in steps.items() if not step.moved} == stays


@pytest.mark.parametrize(("settings", "stays"), [
    ("delegation:\n  provider: openrouter\n  model: made-up/model\n  api_key: made-up-in-settings\n",
     {"OPENROUTER_API_KEY"}),
    ("delegation:\n  provider: ''\n  base_url: https://api.anthropic.com\n  api_key: made-up-in-settings\n",
     {"ANTHROPIC_API_KEY"}),
    ("fallback_model:\n  provider: OpenRouter\n  model: made-up/model\n  api_key: made-up-in-settings\n",
     {"OPENROUTER_API_KEY"}),
    ("fallback_model:\n- provider: gemini\n  model: made-up\n  api_key: made-up-in-settings\n", {"GOOGLE_API_KEY"}),
    ("fallback_providers:\n- provider: anthropic\n  model: made-up\n  api_key: made-up-in-settings\n",
     {"ANTHROPIC_API_KEY"}),
    ("delegation:\n  provider: ''\n  api_key: made-up-in-settings\n", set(MODEL_KEYS)),  # cannot tell
    ("delegation:\n  provider: ''\n  model: ''\n  api_key: ''\n", set()),  # the engine's default: no key
])
@vault_windows_only
def test_delegation_and_the_fallbacks_are_looked_at_too(data, second, refreshed, settings, stays):
    (data / "config.yaml").write_text(settings, encoding="utf-8")
    store, keys = keys_of(data)
    try:
        steps = {step.key: step for step in keys.move() if step.agent == "default"}
    finally:
        store.close()
    assert {key for key, step in steps.items() if not step.moved} == stays
