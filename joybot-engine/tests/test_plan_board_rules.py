"""The plan's program may report a board Task done, and nothing else more (brief 023).

The program waits for the engine's own tools before its first answer (`required`), so a board Task is
offered `kanban_complete` at all. Its two board calls, `kanban_complete` and `kanban_block`, run
without a question nobody could answer; every other tool keeps the rule it had. Settings written by
an earlier version are brought up to date before a turn on the plan, without the engine's writer.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib

import pytest
from conftest import part

plan = part("plan")

BOARD_TOOLS = {"kanban_complete": {"approval_mode": "approve"}, "kanban_block": {"approval_mode": "approve"}}


@pytest.fixture
def written(tmp_path, monkeypatch):
    """Joyfillia's own folder with today's settings, as written on Windows."""
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(plan, "_on_windows", lambda: True)
    return plan.write_settings(tmp_path) / "config.toml"


def kept(written) -> dict:
    return tomllib.loads(written.read_text(encoding="utf-8"))


def test_the_program_waits_for_the_engines_tools_and_lets_only_the_two_board_calls_through(tmp_path, written):
    tools = kept(written)["mcp_servers"]["hermes-tools"]

    assert tools["required"] is True
    assert tools["tools"] == BOARD_TOOLS
    assert "default_tools_approval_mode" not in tools
    assert kept(written)["approval_policy"] == "never"
    assert plan.shut_in(tmp_path) is True


def test_everything_the_engine_wrote_for_its_tools_is_still_there(tmp_path, written):
    tools = kept(written)["mcp_servers"]["hermes-tools"]

    assert tools["args"] == ["-P", "-m", "agent.transports.hermes_tools_mcp_server"]
    assert tools["env"]["HERMES_QUIET"] == "1"
    assert tools["startup_timeout_sec"] == 30.0


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("required = true", "required = false"),
        ("required = true\n", ""),
        ('[mcp_servers.hermes-tools.tools.kanban_block]\napproval_mode = "approve"', ""),
        ('approval_mode = "approve"', 'approval_mode = "auto"'),
        ("required = true", 'required = true\ndefault_tools_approval_mode = "approve"'),
        (
            "[mcp_servers.hermes-tools.tools.kanban_complete]",
            '[mcp_servers.hermes-tools.tools.web_search]\napproval_mode = "approve"\n\n'
            "[mcp_servers.hermes-tools.tools.kanban_complete]",
        ),
        (
            "[mcp_servers.hermes-tools.tools.kanban_complete]",
            '[mcp_servers.hermes-tools.tools.kanban_create]\napproval_mode = "approve"\n\n'
            "[mcp_servers.hermes-tools.tools.kanban_complete]",
        ),
        ('[mcp_servers.hermes-tools.tools.kanban_block]\napproval_mode = "approve"', '[mcp_servers.hermes-tools.tools.kanban_block]\napproval_mode = "approve"\nenabled = false'),
    ],
)
def test_one_board_rule_changed_and_the_program_is_no_longer_shut_in(tmp_path, written, old, new):
    text = written.read_text(encoding="utf-8")
    assert old in text
    written.write_text(text.replace(old, new, 1), encoding="utf-8")

    assert plan.shut_in(tmp_path) is False


def _as_an_earlier_version_wrote_it(written) -> str:
    """Today's file without the board rules: what an Agent already on the plan has."""
    text = written.read_text(encoding="utf-8")
    text = text.replace("required = true\n", "", 1)
    text = text[: text.index(plan._BOARD_RULES_MARK)].rstrip() + "\n"
    written.write_text(text, encoding="utf-8")
    assert plan.shut_in(written.parent.parent.parent) is False
    return text


def test_settings_of_an_earlier_version_are_brought_up_to_date_and_the_rest_is_left_as_it_was(tmp_path, written, monkeypatch):
    before = _as_an_earlier_version_wrote_it(written)
    # Whoever brings it up to date is not the one who first wrote it: the engine's tools keep their folder.
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "profiles" / "keza"))

    assert plan.bring_up_to_date(tmp_path) is True

    assert plan.shut_in(tmp_path) is True
    after = kept(written)
    old = tomllib.loads(before)
    del after["mcp_servers"]["hermes-tools"]["required"], after["mcp_servers"]["hermes-tools"]["tools"]
    assert after == old


def test_settings_already_up_to_date_are_not_written_again(tmp_path, written):
    first = written.stat().st_mtime_ns, written.read_text(encoding="utf-8")

    assert plan.bring_up_to_date(tmp_path) is False

    assert (written.stat().st_mtime_ns, written.read_text(encoding="utf-8")) == first


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('approval_policy = "never"', 'approval_policy = "on-request"'),
        ("apps = false", "apps = true"),
        ("[windows]", "[mcp_servers.mail]\ncommand = \"mail\"\n\n[windows]"),
        ("required = true", 'required = true\ndefault_tools_approval_mode = "approve"'),
    ],
)
def test_settings_that_were_changed_otherwise_are_never_brought_up_to_date(tmp_path, written, old, new):
    text = written.read_text(encoding="utf-8")
    if old == "required = true":
        written.write_text(text.replace(old, new, 1), encoding="utf-8")
    else:
        _as_an_earlier_version_wrote_it(written)
        written.write_text(written.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    changed = written.read_text(encoding="utf-8")

    assert plan.bring_up_to_date(tmp_path) is False

    assert written.read_text(encoding="utf-8") == changed
    assert plan.shut_in(tmp_path) is False


def test_no_settings_and_unreadable_settings_are_left_alone(tmp_path, written):
    written.write_text("this is [not settings", encoding="utf-8")
    assert plan.bring_up_to_date(tmp_path) is False
    assert written.read_text(encoding="utf-8") == "this is [not settings"

    written.unlink()
    assert plan.bring_up_to_date(tmp_path) is False
    assert not written.exists()


def test_settings_whose_engine_tools_cannot_be_found_are_not_written(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    from hermes_cli import codex_runtime_plugin_migration

    real = codex_runtime_plugin_migration.migrate

    def writes_the_tools_under_another_name(config, *, codex_home, **kwargs):
        report = real(config, codex_home=codex_home, **kwargs)
        settings = codex_home / "config.toml"
        settings.write_text(settings.read_text(encoding="utf-8").replace("[mcp_servers.hermes-tools]", "[mcp_servers.other]"), encoding="utf-8")
        return report

    monkeypatch.setattr(codex_runtime_plugin_migration, "migrate", writes_the_tools_under_another_name)

    with pytest.raises(OSError):
        plan.write_settings(tmp_path)
    assert plan.shut_in(tmp_path) is False


def test_a_turn_on_the_plan_brings_the_settings_up_to_date_before_it_is_checked(tmp_path, written, monkeypatch):
    guard = part("guard")
    _as_an_earlier_version_wrote_it(written)
    monkeypatch.setattr(guard, "_folder", lambda: tmp_path)

    assert guard._plan_run("keza", "", {}, None) is None

    assert plan.shut_in(tmp_path) is True


@pytest.mark.skipif(shutil.which("codex") is None, reason="the plan's program is not on this computer")
def test_the_plans_program_reads_the_settings(tmp_path, written):
    """The program itself accepts every setting written here. Nothing is started, nobody signs in."""
    env = {**os.environ, "CODEX_HOME": str(written.parent)}
    done = subprocess.run(
        [shutil.which("codex"), "mcp", "list", "--json"], env=env, capture_output=True, text=True, timeout=60,
        stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace", check=False,
    )

    assert done.returncode == 0, done.stderr[-2000:]
    assert "hermes-tools" in done.stdout


# ── a board Task on the plan runs only on Joyfillia's own board ───────────────


@pytest.fixture
def board_task(tmp_path, written, monkeypatch):
    """A board worker of an Agent on the plan, with the settings up to date and the boards in a temporary home."""
    guard = part("guard")
    monkeypatch.setattr(guard, "_folder", lambda: tmp_path)
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_j023")
    return guard


def test_a_board_task_on_joyfillias_board_runs_on_the_plan(board_task, tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_KANBAN_DB", (tmp_path / "home" / "kanban" / "boards" / "joyfillia" / "kanban.db").as_posix())

    assert board_task._plan_run("keza", "t_j023", {}, None) is None


@pytest.mark.parametrize(
    "where",
    [
        "kanban.db",  # Hermes's first board: its folder is the whole data folder
        "kanban/boards/other/kanban.db",
        "kanban/boards/joyfillia/workspaces/kanban.db",
        "kanban/boards/joyfillia/../../../kanban.db",
    ],
)
def test_a_board_task_anywhere_else_does_not_start_on_the_plan(board_task, tmp_path, monkeypatch, where):
    monkeypatch.setenv("HERMES_KANBAN_DB", str(tmp_path / "home" / where))

    assert board_task._plan_run("keza", "t_j023", {}, None) == plan.WIDE_BOARD


def test_a_board_task_with_no_board_named_does_not_start_on_the_plan(board_task, monkeypatch):
    monkeypatch.delenv("HERMES_KANBAN_DB", raising=False)

    assert board_task._plan_run("keza", "t_j023", {}, None) == plan.WIDE_BOARD


def test_a_session_on_the_plan_is_not_asked_about_any_board(board_task, monkeypatch):
    monkeypatch.delenv("HERMES_KANBAN_DB", raising=False)

    assert board_task._plan_run("keza", "", {}, None) is None
