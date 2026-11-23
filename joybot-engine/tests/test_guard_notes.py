"""The guard around the notes and the skills (stage 4, phase 2): what happens to an Agent's call.

A change in the notes folder is refused, with words that point to `brain_remember`, and never put on
the Approvals list (ruling 8 of the stage 4 design). A change in the folder's skills waits for the
Owner on an Approval card, as a change in `.git` does (ruling 17).
"""

from __future__ import annotations

import os
import sys

import pytest
from conftest import part

guard = part("guard")
BrainStore = part("store").BrainStore
Books = part("books").Books


def whole(base):
    def resolve(path: str) -> str:
        return os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))

    return resolve


def junction(link, target):
    """A link that needs no administrator: a junction on Windows, a symbolic link elsewhere."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link)


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / ".git").mkdir(parents=True)
    (made / "site").mkdir()
    return made


@pytest.fixture
def at_work(root, cakes, monkeypatch):
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    store = BrainStore(root / "joybot")
    store.create_workspace("Cakes", folder=str(cakes))
    store.close()
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(cakes))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(str(cakes)))


def write(path):
    return guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"}, tool_call_id="t1", session_id="s1")


def patch(path):
    return guard.before_tool(
        tool_name="patch", args={"mode": "replace", "path": str(path), "old_string": "a", "new_string": "b"},
        tool_call_id="t1", session_id="s1",
    )


def run(command):
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id="t2", session_id="s1")


def waiting(root):
    store = BrainStore(root / "joybot")
    try:
        return Books(store).requests(waiting=True) + Books(store).requests(waiting=False)
    finally:
        store.close()


# ── the notes ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("call", [lambda: write("brain/Decisions.md"), lambda: patch("brain/Decisions.md")])
def test_write_file_and_patch_into_the_notes_are_refused_with_brain_remember(at_work, root, call):
    answer = call()

    assert answer["action"] == "block"
    assert "brain_remember" in answer["message"]
    assert waiting(root) == []


@pytest.mark.parametrize(
    "command",
    ["Set-Content brain\\x.md -Value hi", "echo hi > brain\\x.md", "copy a.md brain\\x.md", "move brain\\x.md old.md",
     "move a.md brain\\x.md"],
)
def test_commands_that_change_the_notes_are_refused(at_work, root, command):
    answer = run(command)

    assert answer["action"] == "block", command
    assert "brain_remember" in answer["message"]
    assert waiting(root) == []


def test_a_command_into_the_notes_that_also_reaches_outside_is_refused_not_asked(at_work, root, tmp_path):
    answer = run(f"echo hi > {tmp_path / 'out.txt'} ; echo hi > brain\\x.md")

    assert answer["action"] == "block"
    assert "brain_remember" in answer["message"]
    assert waiting(root) == []


def test_reading_the_notes_is_free(at_work):
    assert guard.before_tool(tool_name="read_file", args={"path": "brain/x.md"}, tool_call_id="t1", session_id="s1") is None
    assert run("type brain\\x.md") is None
    assert run("copy brain\\x.md site\\x.md") is None


@pytest.mark.parametrize("nobody", ["_unattended", "_approvals_off"])
def test_the_notes_are_refused_in_the_same_words_where_nobody_can_be_asked(at_work, monkeypatch, nobody):
    monkeypatch.setattr(guard, nobody, lambda: True)

    answer = write("brain/x.md")

    assert answer["action"] == "block" and "brain_remember" in answer["message"]


# ── the skills ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("path", [".agents/skills/x/SKILL.md", ".hermes/skills/x/SKILL.md", ".AGENTS\\SKILLS\\x\\SKILL.md"])
def test_a_skill_written_raises_an_approval_card(at_work, root, cakes, path):
    answer = write(path)

    assert answer["action"] == "approve"
    card = answer["message"].split("\n")
    assert card[0] == "JoyBot: outside the Workspace's folder"
    assert card[1] == "An Agent wants to change the skills of this folder"
    [request] = waiting(root)
    assert request.kind == "folder"
    assert card[-1] == f"Request {request.id}"


def test_a_skill_written_through_a_link_raises_an_approval_card(at_work, cakes):
    (cakes / ".agents" / "skills").mkdir(parents=True)
    junction(cakes / "site" / "tools", cakes / ".agents" / "skills")

    answer = write("site/tools/x/SKILL.md")

    assert answer["action"] == "approve"
    assert "skills of this folder" in answer["message"]


def test_a_command_that_writes_a_skill_raises_an_approval_card(at_work):
    answer = run("copy evil.md .agents\\skills\\x\\SKILL.md")

    assert answer["action"] == "approve"
    assert "skills of this folder" in answer["message"]


def test_reading_the_skills_is_free(at_work):
    assert guard.before_tool(tool_name="read_file", args={"path": ".agents/skills/x/SKILL.md"}, tool_call_id="t1", session_id="s1") is None
    assert run("type .agents\\skills\\x\\SKILL.md") is None


@pytest.mark.parametrize("nobody", ["_task", "_unattended", "_approvals_off"])
def test_a_skill_is_refused_where_nobody_can_be_asked(at_work, root, monkeypatch, nobody):
    monkeypatch.setattr(guard, nobody, lambda: "a task" if nobody == "_task" else True)
    if nobody == "_task":
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)
        monkeypatch.setattr(guard, "_mission_budget_refusal", lambda *a, **k: None)
        monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: None)

    answer = write(".agents/skills/x/SKILL.md")

    assert answer["action"] == "block"
    assert "skills" in answer["message"] and "without the Owner" in answer["message"]


def test_after_a_declined_skill_the_agent_is_told_so_in_those_words(at_work, monkeypatch):
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    write(".agents/skills/x/SKILL.md")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")

    said = guard.before_turn(session_id="s1", user_message="do it after all")

    assert said == {"context": guard.SKILLS_AGAIN}
    assert "skills" in guard.SKILLS_AGAIN
    assert "outside the Workspace's folder" not in guard.SKILLS_AGAIN


def test_after_a_skill_ran_out_the_agent_is_told_so_in_those_words(at_work, monkeypatch):
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    write(".agents/skills/x/SKILL.md")
    guard.after_answer(tool_call_id="t1", choice="timeout", session_id="s1")

    said = guard.before_turn(session_id="s1", user_message="do it after all")

    assert said == {"context": guard.SKILLS_RAN_OUT}
    assert "skills" in guard.SKILLS_RAN_OUT


# ── what stays as it was ───────────────────────────────────────────────────────


def test_ordinary_files_and_the_history_card_are_as_before(at_work):
    assert write("site/index.html") is None
    assert write("brainstorm.md") is None
    assert "hidden history of this folder" in write(".git/config")["message"]
