"""The guard's cards and order pairs that brief 244's net does not hold, through the hooks only (brief 249).

Written before `guard.before_tool` becomes an ordered list (brief 247, slice 0; review 248), so that slice 1 is a move
a machine checks. The way is `test_guard_hooks.py`'s, and its world and engine are used as they are: every call goes
through `register(ctx)` and the callbacks it kept, state is set the way the engine and the Owner set it (the
environment, `config.yaml`, the store's public classes, files in the folders), and no private name of the add-on is
imported or patched. Rules are numbered as in brief 244's Approach (section 3).

Two more public doors are used here than in the net: a plugin's box tells the add-on at its start that it runs in its
sandbox (`plugin_door.Door.set_paused(False)`, the box's own route), and the Owner's choice for a plugin's action is
kept on the plugin's page (`plugin_shelf.Shelf.set_choice`).
"""

from __future__ import annotations

import json
import os
import shutil

import pytest
from conftest import part
from test_guard_hooks import FILE_TOOLS_ONLY, _git, engine, mission, q, world  # fixtures and helpers of the net

plan = part("plan")
Door = part("plugin_door").Door
Shelf = part("plugin_shelf").Shelf
history = part("history")
versions = part("versions")

TIMER = {"plugin": "timer", "action": "start_timer", "input": {"seconds": 5}}
"""An action of a plugin of the first set, which `register` installs into every new data folder."""


def _box_started(world) -> None:
    """The plugins' box has told the add-on it runs in its sandbox: until then every plugin action is paused."""
    with world.books() as books:
        Door(books.store, world.store_folder).set_paused(False)


def _owner_chooses(world, choice: str) -> None:
    with world.books() as books:
        Shelf(books.store, world.store_folder).set_choice(TIMER["plugin"], TIMER["action"], choice)


def _plugin_in_the_bakery(world, source) -> str:
    """A plugin's folder made in the Workspace's folder: the first set's timer under an id of its own. Its path as
    `plugin_install` takes it, from the Workspace's folder."""
    folder = world.bakery / "plugins" / "cake-timer"
    shutil.copytree(source / "first_set" / "timer", folder)
    manifest = json.loads((folder / "plugin.json").read_text(encoding="utf-8"))
    manifest.update(id="cake-timer", name="Cake timer")
    (folder / "plugin.json").write_bytes(json.dumps(manifest).encode("utf-8"))
    return "plugins/cake-timer"


def _bakery_with_a_history(world) -> None:
    _git(world.bakery, "init", "-q")
    _git(world.bakery, "add", "-A")
    _git(world.bakery, "commit", "-qm", "first")
    world.agent("frank")
    world.stand(world.bakery)


def _hidden_saves_of_the_page(world) -> int:
    return len(history.unsaved_versions(str(world.bakery), os.path.join("site", "index.html")))


def _unsaved_work_cannot_be_kept(world) -> None:
    """A file where the hidden saves are kept, so the wall's hidden save fails before it begins."""
    (world.store_folder / "unsaved").write_bytes(b"")


# ── 14: a plugin's action that goes, and its card ────────────────────────────────────────────────────────────────


def test_14_an_action_the_owner_allowed_goes(world, engine):
    _box_started(world)
    world.agent("frank")
    assert engine.tool("plugin_use", TIMER).kind == "go"
    assert world.requests(waiting=True) == []


def test_14_an_action_the_owner_wants_asked_first_is_a_card_kept_on_the_list(world, engine):
    _box_started(world)
    _owner_chooses(world, "asks_first")
    world.agent("frank")

    verdict = engine.tool("plugin_use", TIMER)

    assert verdict.kind == "ask"
    assert verdict.message.startswith(
        "JoyBot: a plugin's action\nThe plugin timer: start_timer\nWorkspace: Bakery\nInput: {\"seconds\":5}")
    [waiting] = world.requests(waiting=True)
    assert verdict.message.endswith(f"Request {waiting.id}")
    assert (waiting.call_id, waiting.tool, waiting.agent) == (verdict.kwargs["tool_call_id"], "plugin_use", "frank")
    assert verdict.rule_key and verdict.kwargs["tool_call_id"] in verdict.rule_key


# ── 17: a plugin's install, and where nobody watches ─────────────────────────────────────────────────────────────


def test_17_an_install_of_a_plugin_folder_in_the_workspace_is_a_card_kept_on_the_list(world, engine, source):
    world.agent("frank")
    world.stand(world.bakery)

    verdict = engine.tool("plugin_install", {"path": _plugin_in_the_bakery(world, source)})

    assert verdict.kind == "ask"
    assert verdict.message.startswith(
        "JoyBot: installing a plugin\nInstall the plugin cake-timer 1.0.1: look at it on the install sheet.\n"
        "Workspace: Bakery\nIt reaches nothing outside this computer.\nInstall sheet: ")
    [waiting] = world.requests(waiting=True)
    assert verdict.message.endswith(f"Request {waiting.id}")
    assert (waiting.call_id, waiting.tool) == (verdict.kwargs["tool_call_id"], "plugin_install")
    assert waiting.summary == "plugin_install to the install sheet: Install the plugin cake-timer 1.0.1"


@pytest.mark.parametrize("where, outcome", [("a Loop's run", "unattended"), ("approvals off", "approvals_off")])
def test_17_where_nobody_watches_an_install_is_refused_and_nothing_waits(world, engine, source, where, outcome):
    """What the list holds today: nothing waits. The next test says what it should hold."""
    world.agent("frank")
    world.stand(world.bakery)
    if where == "a Loop's run":
        world.in_loop_run()
    else:
        world.approvals_off("frank")

    verdict = engine.tool("plugin_install", {"path": _plugin_in_the_bakery(world, source)})

    assert verdict.kind == "refuse" and "installing a plugin waits for the Owner's Install" in verdict.message
    assert world.requests(waiting=True) == []


@pytest.mark.xfail(strict=True, reason="review 248: `guard._plugin_install` returns before `open_request` when "
                                       "nobody watches (`guard.py:1731-1733`), though its words say the call is "
                                       "kept on the list, decided; a refused send and a refused plugin action are")
def test_17_where_nobody_watches_an_install_is_kept_on_the_list_as_refused(world, engine, source):
    world.agent("frank")
    world.stand(world.bakery)
    world.in_loop_run()

    verdict = engine.tool("plugin_install", {"path": _plugin_in_the_bakery(world, source)})

    [kept] = [one for one in world.requests(waiting=False) if one.call_id == verdict.kwargs["tool_call_id"]]
    assert kept.outcome == "unattended"


# ── 21: a command too long to read ───────────────────────────────────────────────────────────────────────────────

TOO_LONG = "Run a command too long for Joyfillia to read"
LONG = " # " + "x" * (9 * 1024)
"""A comment that takes a command past `actions.MOST_READ` (8 KB)."""


def test_21_a_command_too_long_to_read_is_asked_and_kept_on_the_list(world, engine):
    verdict = engine.tool("terminal", {"command": "ls" + LONG})

    assert verdict.kind == "ask"
    assert verdict.message.split("\n")[1:3] == [
        TOO_LONG, "Joyfillia reads a command of at most 8 KB. Approve only if you expected this one."]
    [waiting] = world.requests(waiting=True)
    assert waiting.summary == TOO_LONG and verdict.message.endswith(f"Request {waiting.id}")


# ── 26: the unsaved work that could not be kept ──────────────────────────────────────────────────────────────────

UNKEPT_HEADLINE = "Run a command in Bakery before its unsaved work is kept"


def test_26_a_command_whose_unsaved_work_could_not_be_kept_is_asked(world, engine):
    _bakery_with_a_history(world)
    _unsaved_work_cannot_be_kept(world)

    verdict = engine.tool("terminal", {"command": "ls"})

    assert verdict.kind == "ask"
    assert verdict.message.split("\n")[1:3] == [
        UNKEPT_HEADLINE, "Joyfillia could not keep a copy of the unsaved work in this folder first."]
    [waiting] = world.requests(waiting=True)
    assert waiting.kind == "delete" and waiting.detail["to"] == "Bakery"


# ── 29: the delete card ──────────────────────────────────────────────────────────────────────────────────────────


def test_29_deleting_a_file_no_save_or_version_holds_is_asked_on_the_delete_card(world, engine):
    world.agent("frank")
    world.stand(world.bakery)
    (world.bakery / ".env").write_bytes(b"KEY=abc\n")  # a file that holds secrets: no version keeps it

    verdict = engine.tool("terminal", {"command": "rm .env"})

    assert verdict.kind == "ask"
    assert verdict.message.split("\n")[1:5] == [
        "Delete 1 file in Bakery", "These cannot be brought back from the last save or an earlier version:", ".env",
        "All 1 file is listed."]
    [waiting] = world.requests(waiting=True)
    assert waiting.kind == "delete"


# ── which rule speaks first, or acts first: the pairs brief 244 lacks ────────────────────────────────────────────


def test_order_8_before_9_a_file_of_anothers_workspace_sent_from_a_stopped_missions_task_gets_the_sends_words(
        world, engine):
    florist = world.home / "Florist"
    florist.mkdir()
    (florist / "menu.pdf").write_bytes(b"pdf\n")
    with world.books() as books:
        books.store.set_members(books.store.create_workspace("Florist", folder=str(florist)).id, ["hana"])
    world.agent("frank")
    world.in_task(mission(world, state="stopped"))

    verdict = engine.tool("send_message", {"target": "telegram", "message": f"MEDIA:{florist / 'menu.pdf'}"})

    assert verdict.kind == "refuse"
    assert "the file menu.pdf is a file of a Workspace this Agent is not part of" in verdict.message


def test_order_21_before_22_a_hand_off_too_long_to_read_is_asked_as_unread_not_refused_as_switched_off(world, engine):
    world.set(plan.off_key(plan.CODEX), "1")

    verdict = engine.tool("terminal", {"command": "codex exec 'fix it'" + LONG})

    assert verdict.kind == "ask" and verdict.message.split("\n")[1] == TOO_LONG


def test_order_22_before_23_a_switched_off_hand_off_is_refused_before_the_hidden_history_is_looked_at(world, engine):
    _git(world.bakery, "init", "-q")
    world.agent("frank")
    world.stand(world.bakery)
    assert engine.tool("terminal", {"command": "ls"}).kind == "go"  # the first look records what is there
    planted = world.bakery / ".git" / "hooks" / "pre-commit"
    planted.write_bytes(b"#!/bin/sh\necho planted\n")
    world.set(plan.off_key(plan.CODEX), "1")

    verdict = engine.tool("terminal", {"command": "codex exec 'fix it'"})

    assert verdict.message == "Codex is switched off for this Company. Do this part yourself."
    assert planted.exists()  # not looked at: rule 22 answered first
    assert engine.tool("terminal", {"command": "ls"}).kind == "go"
    assert not planted.exists()


def test_order_23_before_26_a_setting_that_would_run_a_program_is_put_out_of_action_before_the_hidden_save(
        world, engine):
    """A clean filter sets the hidden save aside (`history.HIDDEN_SAVE_UNSAFE`). Looked at first, it is out of action
    by the time the save runs, so the save is made; saved first, there would be no second hidden save."""
    _bakery_with_a_history(world)
    page = world.bakery / "site" / "index.html"
    page.write_bytes(b"<p>tarts</p>\n")
    assert engine.tool("terminal", {"command": "ls"}).kind == "go"
    assert _hidden_saves_of_the_page(world) == 1
    with open(world.bakery / ".git" / "config", "ab") as config:
        config.write(b'[filter "x"]\n\tclean = cat\n')
    page.write_bytes(b"<p>pies</p>\n")

    assert engine.tool("terminal", {"command": "ls"}).kind == "go"

    assert "filter" not in (world.bakery / ".git" / "config").read_text(encoding="utf-8")
    assert _hidden_saves_of_the_page(world) == 2
    [held] = world.requests(waiting=True)
    assert held.kind == "folder" and "setting filter.x.clean" in held.detail["body"]


def test_order_25_before_27_a_write_to_the_notes_is_refused_after_its_earlier_text_was_kept(world, engine):
    world.agent("frank")
    world.stand(world.bakery)

    verdict = engine.tool("write_file", {"path": str(world.notes / "Prices.md"), "content": "x"})

    assert verdict.kind == "refuse" and 'is in the notes of the Workspace "Bakery"' in verdict.message
    [kept] = versions.listed(world.store_folder, world.workspace.id, os.path.join("brain", "Prices.md"))
    assert versions.read(world.store_folder, world.workspace.id, os.path.join("brain", "Prices.md"),
                         kept["id"])["text"] == "- A cake is 5000.\n"


def test_order_26_before_27_a_command_the_notes_refuse_still_left_a_hidden_save(world, engine):
    _bakery_with_a_history(world)
    (world.bakery / "site" / "index.html").write_bytes(b"<p>tarts</p>\n")

    verdict = engine.tool("terminal", {"command": f"echo x >> {q(world.notes / 'Prices.md')}"})

    assert verdict.kind == "refuse" and 'is in the notes of the Workspace "Bakery"' in verdict.message
    assert _hidden_saves_of_the_page(world) == 1


def test_order_26_with_29_an_install_whose_unsaved_work_could_not_be_kept_is_one_card_naming_both(world, engine):
    _bakery_with_a_history(world)
    _unsaved_work_cannot_be_kept(world)

    verdict = engine.tool("terminal", {"command": "pip install requests"})

    assert verdict.kind == "ask"
    assert verdict.message.split("\n")[1:3] == ["Install a program for the whole computer",
                                                 f"It also asks: {UNKEPT_HEADLINE}"]
    assert len(world.requests(waiting=True)) == 1


def test_order_29_before_30_a_hand_off_that_also_installs_is_asked_and_not_counted_as_running(world, engine):
    verdict = engine.tool("terminal", {"command": "pip install requests && " + FILE_TOOLS_ONLY, "background": True})
    assert verdict.kind == "ask" and verdict.message.split("\n")[1] == "Install a program for the whole computer"

    for _ in range(2):
        assert engine.tool("terminal", {"command": FILE_TOOLS_ONLY, "background": True}).kind == "go"
    third = engine.tool("terminal", {"command": FILE_TOOLS_ONLY, "background": True})
    assert third.kind == "refuse" and third.message.startswith("Two hand-offs are already running.")
