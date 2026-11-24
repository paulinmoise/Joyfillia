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


def test_counts_say_how_many_keys_are_in_old_files_and_how_many_in_the_vault(data, second, refreshed):
    store, keys = keys_of(data)
    try:
        assert keys.counts() == {"in_old_files": len(COMPANY) + len(SECOND), "in_vault": 0}
        keys.move()
        assert keys.counts() == {"in_old_files": 0, "in_vault": len(COMPANY) + len(SECOND)}
    finally:
        store.close()


# ── Put back ─────────────────────────────────────────────────────────────────────────────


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
def test_a_caller_below_medium_is_refused_at_the_keys_doors(data, second, refreshed, monkeypatch, method, path, level):
    monkeypatch.setattr(low, "caller_level", lambda client, server: level)
    with TestClient(_app(), client=("127.0.0.1", 50123)) as started:
        answer = started.request(method, "/api/plugins/joybot" + path, json={})
    assert answer.status_code == 403
    assert answer.json()["detail"] == api.ONLY_FROM_THE_APP
    assert all(f"{name}=" in env_of(data) for name in COMPANY)  # nothing moved
    assert refreshed == []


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
def test_a_caller_below_medium_is_refused_at_the_doors_for_one_agents_keys(data, second, refreshed, monkeypatch,
                                                                           method, path):
    monkeypatch.setattr(low, "caller_level", lambda client, server: 0x1000)
    with TestClient(_app(), client=("127.0.0.1", 50123)) as started:
        answer = started.request(method, "/api/plugins/joybot" + path,
                                 json={"agent": "default", "key": "OPENROUTER_API_KEY", "value": NEWER})
    assert answer.status_code == 403
    assert not (data / "joybot" / "vault").exists() or not list((data / "joybot" / "vault").glob("*.vault"))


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
def test_a_line_written_after_the_move_is_taken_out_before_the_turn_and_that_turn_is_held(data, second, refreshed,
                                                                                       monkeypatch, who):
    moved_both(data)
    home = data if who == "default" else second
    in_vault = (COMPANY if who == "default" else SECOND)["OPENROUTER_API_KEY"]
    monkeypatch.setenv("OPENROUTER_API_KEY", in_vault)  # as the Vault's source handed it
    add_line(home, "OPENROUTER_API_KEY", LEFTOVER)
    assert engine_reads(home, "OPENROUTER_API_KEY") == (LEFTOVER, LEFTOVER)  # the fault: the file comes first
    assert vault_keys.before_turn(home) == vault_keys.TURN_HELD
    assert LEFTOVER not in engine_reads(home, "OPENROUTER_API_KEY")  # the Vault's or, until it is read again, none
    assert refreshed[-1] == [str(home)]  # and it is read again (the gateway proof: the Vault's key comes back)
    assert "OPENROUTER_API_KEY" not in env_of(home)
    assert vault_keys.before_turn(home) is None  # the next turn goes, on the Vault's key
    [note] = [one for one in notes_of(data) if one[2] == who]
    assert note[0] == "key" and LEFTOVER not in note[1] and in_vault not in note[1]


def test_a_line_with_the_vaults_own_value_is_taken_out_and_the_turn_goes(data, second, refreshed):
    moved_both(data)
    add_line(data, "ANTHROPIC_API_KEY", COMPANY["ANTHROPIC_API_KEY"])
    assert vault_keys.before_turn(data) is None
    assert "ANTHROPIC_API_KEY" not in env_of(data)


def test_a_line_that_cannot_be_taken_out_leaves_that_agent_no_key_and_the_owner_is_told(data, second, refreshed,
                                                                                     monkeypatch):
    moved_both(data)
    add_line(second, "OPENROUTER_API_KEY", LEFTOVER)
    monkeypatch.setattr(vault_keys.EngineEnv, "remove", lambda self, home, name: None)  # a writer that cannot write
    assert vault_keys.before_turn(second) == vault_keys.TURN_NO_KEY
    assert vault_keys.before_turn(second) == vault_keys.TURN_NO_KEY  # every turn, until it is taken out
    assert any(note[2] == "agent2" and "could not" in note[1] for note in notes_of(data))
    assert all(LEFTOVER not in note[1] for note in notes_of(data))


def test_after_any_tool_call_a_line_in_another_agents_old_file_is_taken_out(data, second, refreshed):
    moved_both(data)
    add_line(second, "OPENROUTER_API_KEY", LEFTOVER)  # the first Agent's tool wrote the second Agent's file
    vault_keys.after_tool(data)
    assert "OPENROUTER_API_KEY" not in env_of(second)
    assert any(note[2] == "agent2" for note in notes_of(data))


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


def test_the_ai_accounts_check_asks_about_the_key_the_engine_really_uses(data, second, refreshed, monkeypatch):
    moved_both(data)
    add_line(data, "OPENROUTER_API_KEY", LEFTOVER)
    assert api._kept_key(("OPENROUTER_API_KEY",)) == COMPANY["OPENROUTER_API_KEY"]
    assert "OPENROUTER_API_KEY" not in env_of(data)  # taken out first: the engine now uses the Vault's
    add_line(data, "OPENROUTER_API_KEY", LEFTOVER)
    monkeypatch.setattr(vault_keys.EngineEnv, "remove", lambda self, home, name: None)
    assert api._kept_key(("OPENROUTER_API_KEY",)) is None  # stuck: that Agent has no key, never the file's


def test_changing_a_key_on_the_vault_page_takes_a_leftover_line_out(data, second, refreshed):
    moved_both(data)
    add_line(second, "OPENROUTER_API_KEY", LEFTOVER)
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
    assert refused and set(refused) == {vault_keys.ALREADY_MOVING}


@pytest.mark.parametrize("first", ["move", "put-back"])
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


def test_a_typed_key_goes_into_the_vault_whenever_it_holds_that_agents_key_whatever_the_switch_says(data, second,
                                                                                                 refreshed):
    moved_both(data)
    api._part("attach").edit_settings(second, lambda settings: settings.pop("secrets", None) is not None)
    assert not vault_keys.moved(second)
    store, keys = keys_of(data)
    try:
        assert keys.save("agent2", "OPENROUTER_API_KEY", NEWER) == "vault"
        assert keys.forget("agent2", "OPENAI_API_KEY") == "vault"
        assert keys.where("agent2")["moved"] is True
    finally:
        store.close()
    assert "OPENROUTER_API_KEY" not in env_of(second)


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
