"""The Owner's own plans: Joyfillia's own folder for the plan's program, and how an Agent thinks."""

from __future__ import annotations

import os
import tomllib

import pytest
from conftest import part

plan = part("plan")


def running(answers):
    """A stand-in for starting a program: `answers` maps the words after its path to (code, text)."""
    asked = []

    def run(words, env, timeout_s):
        asked.append((tuple(words[1:]), (env or {}).get("CODEX_HOME")))
        return answers[tuple(words[1:])]

    return run, asked


def test_a_program_that_is_not_on_the_computer_is_not_asked_anything():
    run, asked = running({})

    assert plan.look("codex", "unused", run=run, which=lambda name: None) == plan.Program("codex", installed=False)
    assert asked == []


def test_codex_is_asked_about_its_sign_in_only_in_joyfillias_own_folder(tmp_path):
    own = plan.own_folder(tmp_path)
    own.mkdir(parents=True)
    run, asked = running({("--version",): (0, "codex-cli 0.170.0\n"), ("login", "status"): (0, "Logged in using ChatGPT")})

    found = plan.look("codex", tmp_path, run=run, which=lambda name: "C:/bin/codex.exe")

    assert found == plan.Program("codex", installed=True, version="0.170.0", signed_in=True)
    assert asked[1] == (("login", "status"), str(own))


def test_before_joyfillia_has_a_folder_of_its_own_codex_is_not_signed_in_and_is_not_asked(tmp_path):
    run, asked = running({("--version",): (0, "codex-cli 0.170.0")})

    found = plan.look("codex", tmp_path, run=run, which=lambda name: "codex")

    assert found.signed_in is False
    assert [words for words, _ in asked] == [("--version",)]


def test_codex_that_says_it_is_not_logged_in_is_not_signed_in(tmp_path):
    plan.own_folder(tmp_path).mkdir(parents=True)
    run, _ = running({("--version",): (0, "codex-cli 0.170.0"), ("login", "status"): (1, "Not logged in")})

    assert plan.look("codex", tmp_path, run=run, which=lambda name: "codex").signed_in is False


def test_claude_code_tells_its_sign_in_itself(tmp_path):
    run, asked = running({("--version",): (0, "2.1.329 (Claude Code)"), ("auth", "status"): (0, '{"loggedIn": true, "email": "x"}')})

    found = plan.look("claude", tmp_path, run=run, which=lambda name: "claude")

    assert found == plan.Program("claude", installed=True, version="2.1.329", signed_in=True)
    assert asked[1][1] is None  # asked in the Owner's own setup of it: hand-offs run there


def test_a_program_that_cannot_be_asked_is_neither_signed_in_nor_signed_out(tmp_path):
    def run(words, env, timeout_s):
        raise TimeoutError

    found = plan.look("claude", tmp_path, run=run, which=lambda name: "claude")

    assert (found.installed, found.version, found.signed_in) == (True, "", None)


def test_the_settings_are_written_in_joyfillias_own_folder_with_the_lock_and_no_connected_app(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))

    folder = plan.write_settings(tmp_path)

    written = tomllib.loads((folder / "config.toml").read_text(encoding="utf-8"))
    assert folder == tmp_path / "plans" / "codex"
    assert written["default_permissions"] == ":workspace"
    assert list(written["mcp_servers"]) == ["hermes-tools"]
    assert "plugins" not in written
    assert plan.lock_of(tmp_path) == ":workspace"


def test_the_lock_can_be_reads_only_and_nothing_else(tmp_path):
    plan.write_settings(tmp_path, lock=plan.READS_ONLY)
    assert plan.lock_of(tmp_path) == ":read-only"

    with pytest.raises(ValueError):
        plan.write_settings(tmp_path, lock=":danger-no-sandbox")
    assert plan.lock_of(tmp_path) == ":read-only"


def test_no_settings_no_lock(tmp_path):
    assert plan.lock_of(tmp_path) is None


def test_the_process_is_pointed_at_joyfillias_own_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", "C:/Users/someone/.codex")

    plan.use_own_folder(tmp_path)

    assert os.environ["CODEX_HOME"] == str(tmp_path / "plans" / "codex")


class Started:
    def __init__(self, code=None):
        self.code, self.killed = code, False

    def poll(self):
        return self.code

    def kill(self):
        self.killed = True


@pytest.fixture(autouse=True)
def nothing_signing_in():
    plan.cancel_sign_in()
    yield
    plan.cancel_sign_in()


def test_signing_in_starts_the_programs_own_sign_in_in_joyfillias_own_folder(tmp_path):
    started = []

    def popen(words, env, **more):
        started.append((words, env["CODEX_HOME"]))
        return Started()

    assert plan.start_sign_in(tmp_path, which=lambda name: "codex", popen=popen) is True

    assert started == [(["codex", "login"], str(plan.own_folder(tmp_path)))]
    assert plan.sign_in_state() == "waiting"
    assert plan.lock_of(tmp_path) == ":workspace"


def test_a_second_press_does_not_start_a_second_sign_in(tmp_path):
    started = []

    def popen(words, env, **more):
        started.append(words)
        return Started()

    plan.start_sign_in(tmp_path, which=lambda name: "codex", popen=popen)
    plan.start_sign_in(tmp_path, which=lambda name: "codex", popen=popen)

    assert len(started) == 1


def test_signing_in_keeps_a_lock_the_owner_had_set(tmp_path):
    plan.write_settings(tmp_path, lock=plan.READS_ONLY)

    plan.start_sign_in(tmp_path, which=lambda name: "codex", popen=lambda *a, **k: Started())

    assert plan.lock_of(tmp_path) == ":read-only"


def test_without_the_program_no_sign_in_starts(tmp_path):
    assert plan.start_sign_in(tmp_path, which=lambda name: None) is False
    assert not plan.own_folder(tmp_path).exists()


@pytest.mark.parametrize(("code", "state"), [(0, "none"), (1, "failed")])
def test_a_sign_in_that_ended_is_no_longer_waiting(tmp_path, code, state):
    process = Started()
    plan.start_sign_in(tmp_path, which=lambda name: "codex", popen=lambda *a, **k: process)
    process.code = code

    assert plan.sign_in_state() == state
    assert plan.sign_in_state() == "none"  # told once


def test_cancelling_stops_the_programs_sign_in(tmp_path):
    process = Started()
    plan.start_sign_in(tmp_path, which=lambda name: "codex", popen=lambda *a, **k: process)

    plan.cancel_sign_in()

    assert process.killed is True
    assert plan.sign_in_state() == "none"


def test_taking_joyfillia_out_signs_out_there_and_removes_the_folder(tmp_path):
    folder = plan.write_settings(tmp_path)
    run, asked = running({("logout",): (0, "")})

    plan.take_out(tmp_path, run=run, which=lambda name: "codex")

    assert asked == [(("logout",), str(folder))]
    assert not folder.exists()


def test_taking_out_removes_the_folder_even_when_the_program_is_gone(tmp_path):
    folder = plan.write_settings(tmp_path)

    plan.take_out(tmp_path, which=lambda name: None)

    assert not folder.exists()


KEY_MODEL = {"provider": "openrouter", "default": "z-ai/glm-5.3-flash", "base_url": "https://openrouter.ai/api/v1"}


def test_an_agent_put_on_the_plan_thinks_through_the_plans_program_and_its_key_model_is_given_back():
    settings = {"model": dict(KEY_MODEL), "memory": {"provider": "joybot"}}

    before = plan.to_plan(settings)

    assert before == KEY_MODEL
    assert settings["model"] == {"provider": "openai", "default": plan.MODEL, "openai_runtime": "codex_app_server"}
    assert plan.on_plan(settings) is True
    assert settings["memory"] == {"provider": "joybot"}


def test_an_agent_already_on_the_plan_has_no_key_model_to_give_back():
    settings = {"model": dict(KEY_MODEL)}
    plan.to_plan(settings)

    assert plan.to_plan(settings) is None


def test_the_engines_own_way_of_using_the_plan_is_not_thinking_on_the_plan():
    # Without the plan's program the engine would hold the sign-in itself, which Joyfillia never does.
    assert plan.on_plan({"model": {"provider": "openai", "default": "gpt-5.5"}}) is False


def test_an_agent_goes_back_to_the_model_it_had_on_a_key():
    settings = {"model": dict(KEY_MODEL)}
    before = plan.to_plan(settings)

    assert plan.to_key(settings, before) is True
    assert settings["model"] == KEY_MODEL
    assert plan.on_plan(settings) is False


@pytest.mark.parametrize("back", [None, {}, {"provider": "openai", "default": "gpt-5.5"}, {"provider": "openrouter"}])
def test_an_agent_with_nothing_on_a_key_to_go_back_to_stays_where_it_is(back):
    settings = {"model": dict(KEY_MODEL)}
    plan.to_plan(settings)

    assert plan.to_key(settings, back) is False
    assert plan.on_plan(settings) is True


def test_an_agent_on_a_key_is_not_moved():
    settings = {"model": dict(KEY_MODEL)}

    assert plan.to_key(settings, {"provider": "openrouter", "default": "other"}) is False
    assert settings["model"] == KEY_MODEL


# ── how many runs a day ──────────────────────────────────────────────────────


@pytest.mark.parametrize(("given", "kept"), [(None, None), ("", None), ("  ", None), (1, 1), ("250", 250), (40.0, 40), (10000, 10000)])
def test_a_limit_of_runs_is_a_whole_number_or_no_limit(given, kept):
    assert plan.checked_runs(given) == kept


@pytest.mark.parametrize("given", [0, -3, 2.5, "many", 10001, True, [], float("nan"), float("inf")])
def test_nonsense_is_not_a_limit_of_runs(given):
    with pytest.raises(ValueError, match="whole number from 1 to 10,000"):
        plan.checked_runs(given)


def test_a_limit_that_was_never_set_or_cannot_be_read_is_the_default_and_never_no_limit():
    def broken(key):
        raise OSError

    assert plan.read_runs(lambda key: None) == 100
    assert plan.read_runs(broken) == 100
    assert plan.read_runs(lambda key: "nonsense") == 100
    assert plan.read_runs(lambda key: "") is None
    assert plan.read_runs(lambda key: "30") == 30


def test_the_words_when_the_runs_are_used_up_say_where_to_raise_the_limit():
    assert plan.runs_message(1500) == (
        "I have stopped. Today's limit of 1,500 runs on your plan is used up. "
        "You can raise it in Settings, under Budgets, or I carry on tomorrow."
    )


# ── the models the plan offers ───────────────────────────────────────────────


@pytest.fixture
def nothing_remembered(monkeypatch):
    monkeypatch.setattr(plan, "_MODELS", {})


OFFERED = [
    {"id": "gpt-a", "displayName": "GPT A", "isDefault": False},
    {"id": "gpt-b", "displayName": "GPT B", "isDefault": True},
    {"id": "gpt-old", "displayName": "Old", "hidden": True},
    {"displayName": "nameless"},
]


def test_the_plans_models_are_the_programs_own_list_without_the_hidden_ones(tmp_path, nothing_remembered):
    assert plan.models(tmp_path, asked=lambda folder: OFFERED) == [
        {"id": "gpt-a", "name": "GPT A", "default": False},
        {"id": "gpt-b", "name": "GPT B", "default": True},
    ]


def test_an_agent_put_on_the_plan_gets_the_model_the_program_itself_starts_on(tmp_path, nothing_remembered):
    assert plan.default_model(tmp_path, asked=lambda folder: OFFERED) == "gpt-b"


def test_with_no_default_named_it_is_the_first_the_plan_offers(tmp_path, nothing_remembered):
    assert plan.default_model(tmp_path, asked=lambda folder: [{"id": "gpt-x"}, {"id": "gpt-y"}]) == "gpt-x"


def test_a_program_that_cannot_be_asked_leaves_the_fallback_and_is_asked_again_next_time(tmp_path, nothing_remembered):
    def broken(folder):
        raise OSError("the program did not start")

    assert plan.default_model(tmp_path, asked=broken) == plan.MODEL
    assert plan.default_model(tmp_path, asked=lambda folder: OFFERED) == "gpt-b"


def test_the_list_is_asked_for_once_and_then_remembered(tmp_path, nothing_remembered):
    asked = []

    def listed(folder):
        asked.append(folder)
        return OFFERED

    plan.models(tmp_path, asked=listed)
    plan.models(tmp_path, asked=listed)
    assert len(asked) == 1

    plan.models(tmp_path, asked=listed, fresh=True)
    assert len(asked) == 2


# ── the settings that hold the program in ────────────────────────────────────


@pytest.fixture
def written(tmp_path, monkeypatch):
    """Joyfillia's own folder with its settings as they are written on Windows."""
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(plan, "_on_windows", lambda: True)
    return plan.write_settings(tmp_path) / "config.toml"


def test_the_settings_never_ask_have_a_lock_and_leave_the_accounts_connected_apps_off(tmp_path, written):
    kept = tomllib.loads(written.read_text(encoding="utf-8"))

    assert kept["approval_policy"] == "never"
    assert kept["default_permissions"] == ":workspace"
    assert kept["features"] == {"apps": False, **dict.fromkeys(plan._SWITCHED_OFF, False)}
    assert {"plugins", "remote_plugin", "browser_use", "computer_use"} <= set(plan._SWITCHED_OFF)
    assert kept["skills"] == {"include_instructions": False, "bundled": {"enabled": False}}
    assert kept["windows"] == {"sandbox": "unelevated"}
    assert list(kept["mcp_servers"]) == ["hermes-tools"]
    assert plan.shut_in(tmp_path) is True


def test_written_again_the_settings_are_the_same_and_what_the_program_added_is_gone(tmp_path, written):
    first = written.read_text(encoding="utf-8")
    written.write_text(first + "\n[projects.'c:\\somewhere']\ntrust_level = \"trusted\"\n", encoding="utf-8")

    plan.write_settings(tmp_path)

    assert written.read_text(encoding="utf-8") == first


def test_elsewhere_than_windows_nothing_is_said_about_windows(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(plan, "_on_windows", lambda: False)

    kept = tomllib.loads((plan.write_settings(tmp_path) / "config.toml").read_text(encoding="utf-8"))

    assert "windows" not in kept and plan.shut_in(tmp_path) is True


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('approval_policy = "never"', 'approval_policy = "on-request"'),
        ("apps = false", "apps = true"),
        ("\nplugins = false", "\nplugins = true"),
        ("remote_plugin = false\n", ""),
        ("computer_use = false", "computer_use = true"),
        ("include_instructions = false", "include_instructions = true"),
        ("[skills]\ninclude_instructions = false", "[skills]"),
        ("[features]\napps = false", "[features]"),
        ('default_permissions = ":workspace"', 'default_permissions = ":danger-no-sandbox"'),
        ('sandbox = "unelevated"', 'sandbox = "none"'),
        ("[windows]", "[windows]\n\n[mcp_servers.mail]\ncommand = \"mail\"\n\n[other]"),
        ("[windows]", "[plugins.\"github@openai-curated\"]\nenabled = true\n\n[windows]"),
    ],
)
def test_one_setting_changed_and_the_program_is_no_longer_shut_in(tmp_path, written, old, new):
    text = written.read_text(encoding="utf-8")
    assert old in text
    written.write_text(text.replace(old, new), encoding="utf-8")

    assert plan.shut_in(tmp_path) is False


def test_settings_that_are_missing_or_cannot_be_read_are_not_shut_in(tmp_path, written):
    written.write_text("this is [not settings", encoding="utf-8")
    assert plan.shut_in(tmp_path) is False

    written.unlink()
    assert plan.shut_in(tmp_path) is False


# ── one Agent that only reads ────────────────────────────────────────────────


def test_the_starter_adds_the_reads_only_lock_only_when_the_program_takes_turns(tmp_path, monkeypatch):
    monkeypatch.setattr(plan, "_on_windows", lambda: True)

    starter = plan.reads_only_starter(tmp_path, which=lambda name: "C:/bin/codex.exe")

    text = open(starter, encoding="utf-8", newline="").read()
    assert starter.endswith("reads-only.cmd")
    assert text == '@echo off\r\nif /I "%~1"=="app-server" ("C:/bin/codex.exe" %* -c default_permissions=:read-only) else ("C:/bin/codex.exe" %*)\r\n'


def test_elsewhere_the_starter_is_a_shell_script(tmp_path, monkeypatch):
    monkeypatch.setattr(plan, "_on_windows", lambda: False)

    starter = plan.reads_only_starter(tmp_path, which=lambda name: "/usr/bin/codex")

    text = open(starter, encoding="utf-8").read()
    assert starter.endswith("reads-only.sh") and text.startswith("#!/bin/sh\n")
    assert 'exec "/usr/bin/codex" "$@" -c default_permissions=:read-only' in text


def test_no_starter_without_the_program(tmp_path):
    with pytest.raises(OSError):
        plan.reads_only_starter(tmp_path, which=lambda name: None)


def test_an_agent_on_the_plan_is_given_the_reads_only_lock_and_the_companys_lock_again():
    settings = {"model": dict(KEY_MODEL)}
    plan.to_plan(settings, model="gpt-b")

    assert plan.set_reads_only(settings, "C:/joy/reads-only.cmd") is True
    assert settings["model"] == {"provider": "openai", "default": "gpt-b", "openai_runtime": "codex_app_server", "codex_bin": "C:/joy/reads-only.cmd"}
    assert plan.on_plan(settings) is True
    assert plan.set_reads_only(settings, "C:/joy/reads-only.cmd") is False

    assert plan.set_reads_only(settings, None) is True
    assert "codex_bin" not in settings["model"]


def test_an_agent_on_a_key_gets_no_starter_and_going_back_to_a_key_leaves_none():
    settings = {"model": dict(KEY_MODEL)}
    assert plan.set_reads_only(settings, "C:/joy/reads-only.cmd") is False and settings["model"] == KEY_MODEL

    before = plan.to_plan(settings, model="gpt-b", starter="C:/joy/reads-only.cmd")
    assert settings["model"]["codex_bin"] == "C:/joy/reads-only.cmd"
    plan.to_key(settings, before)
    assert settings["model"] == KEY_MODEL
