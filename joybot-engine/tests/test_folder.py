"""The hold on a Workspace's folder."""

from __future__ import annotations

import os

import pytest
from conftest import part

folder = part("folder")


def whole(base):
    """A stand-in for Hermes's own reading of a path: relative ones from the folder the work runs in."""

    def resolve(path: str) -> str:
        return os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))

    return resolve


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    return made


def check(tool_name, args, base, workspaces):
    return folder.refusal(tool_name, args, base=str(base), resolve=whole(str(base)), workspaces=workspaces)


# ── which files a call names ───────────────────────────────────────────────────


def test_writing_a_file_names_that_file():
    assert folder.named_paths("write_file", {"path": " site/index.html ", "content": "x"}) == ["site/index.html"]


def test_a_patch_names_its_one_file_or_every_file_in_its_headers():
    assert folder.named_paths("patch", {"mode": "replace", "path": "a.txt", "old_string": "x", "new_string": "y"}) == ["a.txt"]
    text = "*** Begin Patch\n*** Update File: site/a.html\n@@\n*** Add File: b.txt\n*** Delete File: c.txt\n*** Move File: d.txt -> ../e.txt\n"
    assert folder.named_paths("patch", {"mode": "patch", "patch": text}) == ["site/a.html", "b.txt", "c.txt", "d.txt", "../e.txt"]


@pytest.mark.parametrize(
    ("tool_name", "args"),
    [("read_file", {"path": "a.txt"}), ("terminal", {"command": "rm a.txt"}), ("write_file", None), ("write_file", {"path": 7}), ("patch", {})],
)
def test_a_call_that_names_no_file_to_change_names_none(tool_name, args):
    assert folder.named_paths(tool_name, args) == []


# ── inside and outside ─────────────────────────────────────────────────────────


def test_a_folder_holds_itself_and_what_is_in_it_and_not_a_folder_that_starts_the_same(cakes):
    assert folder.inside(str(cakes), str(cakes))
    assert folder.inside(str(cakes / "site" / "index.html"), str(cakes))
    assert not folder.inside(str(cakes) + " 2", str(cakes))
    assert not folder.inside(str(cakes.parent), str(cakes))


def test_the_workspace_of_some_work_is_the_closest_folder_that_holds_it(cakes):
    workspaces = [("Everything", str(cakes.parent)), ("Cakes", str(cakes)), ("No folder", "")]

    assert folder.workspace_of(str(cakes / "site"), workspaces) == ("Cakes", str(cakes))
    assert folder.workspace_of(str(cakes.parent / "bread"), workspaces) == ("Everything", str(cakes.parent))
    assert folder.workspace_of(os.path.abspath(os.sep), [("Cakes", str(cakes))]) is None


# ── the rule ───────────────────────────────────────────────────────────────────


def test_a_change_inside_the_workspaces_folder_goes_ahead(cakes):
    workspaces = [("Cakes", str(cakes))]

    assert check("write_file", {"path": "site/index.html", "content": "x"}, cakes, workspaces) is None
    assert check("write_file", {"path": str(cakes / "prices.txt"), "content": "x"}, cakes, workspaces) is None
    assert check("patch", {"mode": "patch", "patch": "*** Add File: site/new.html\n"}, cakes / "site", workspaces) is None


def test_a_change_outside_the_folder_is_refused_in_words_that_name_the_workspace_and_the_file(cakes, tmp_path):
    outside = tmp_path / "elsewhere" / "notes.txt"

    said = check("write_file", {"path": str(outside), "content": "x"}, cakes, [("Cakes", str(cakes))])

    assert said is not None
    assert said.startswith('JoyBot: this work is in the Workspace "Cakes"')
    assert str(cakes) in said and str(outside) in said
    assert "do not try another way" in said


def test_a_path_that_climbs_out_of_the_folder_is_refused(cakes):
    assert check("write_file", {"path": "../stolen.txt", "content": "x"}, cakes, [("Cakes", str(cakes))]) is not None
    assert check("write_file", {"path": "site/../../stolen.txt", "content": "x"}, cakes, [("Cakes", str(cakes))]) is not None


def test_a_patch_is_refused_when_any_file_it_names_is_outside(cakes):
    text = "*** Update File: site/a.html\n@@\n*** Move File: site/b.html -> ../b.html\n"

    assert check("patch", {"mode": "patch", "patch": text}, cakes, [("Cakes", str(cakes))]) is not None


def test_work_that_is_in_no_workspace_is_not_held(cakes, tmp_path):
    home = tmp_path / "home"
    home.mkdir()

    assert check("write_file", {"path": str(tmp_path / "anywhere.txt"), "content": "x"}, home, [("Cakes", str(cakes))]) is None


def test_reading_and_commands_are_not_this_rules_to_judge(cakes, tmp_path):
    workspaces = [("Cakes", str(cakes))]

    assert check("read_file", {"path": str(tmp_path / "other.txt")}, cakes, workspaces) is None
    assert check("terminal", {"command": f"echo x > {tmp_path / 'other.txt'}"}, cakes, workspaces) is None


def test_nothing_is_held_while_the_folder_of_the_work_is_not_known(cakes, tmp_path):
    said = folder.refusal(
        "write_file", {"path": str(tmp_path / "x.txt"), "content": "x"}, base=None, resolve=whole(str(cakes)), workspaces=[("Cakes", str(cakes))]
    )

    assert said is None


# ── in the guard ───────────────────────────────────────────────────────────────

guard = part("guard")
BrainStore = part("store").BrainStore


@pytest.fixture
def at_work(root, cakes, monkeypatch):
    """frank at work in the Workspace "Cakes": the store knows its folder, and Hermes's file tools
    are stood in for by a reader that starts from that folder."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    store = BrainStore(root / "joybot")
    store.create_workspace("Cakes", folder=str(cakes))
    store.close()
    where = {"base": str(cakes)}
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: where["base"])
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(where["base"]))
    return where


def write(path, **over):
    return guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"}, tool_call_id="t1", session_id="s1", **over)


def test_the_guard_lets_a_file_tool_change_a_file_in_the_workspaces_folder(at_work, cakes):
    assert write(cakes / "site" / "index.html") is None
    assert write("prices.txt") is None


def test_the_guard_refuses_a_file_tool_that_would_change_a_file_outside_it(at_work, tmp_path):
    answer = write(tmp_path / "elsewhere.txt")

    assert answer["action"] == "block"
    assert answer["message"].startswith('JoyBot: this work is in the Workspace "Cakes"')


def test_the_guard_holds_nothing_for_work_outside_every_workspace(at_work, tmp_path):
    at_work["base"] = str(tmp_path)

    assert write(tmp_path / "anywhere.txt") is None


def test_the_guard_does_not_judge_reading_or_commands_by_this_rule(at_work, tmp_path):
    assert guard.before_tool(tool_name="read_file", args={"path": str(tmp_path / "x.txt")}, tool_call_id="t1", session_id="s1") is None
    assert guard.before_tool(tool_name="terminal", args={"command": "ls"}, tool_call_id="t2", session_id="s1") is None


def test_a_rule_that_cannot_be_checked_holds_nothing_and_is_noted(at_work, tmp_path, root, monkeypatch):
    def gone(task_id):
        raise ImportError("the file tools moved")

    monkeypatch.setattr(guard.folder_rules, "hermes_base", gone)

    assert write(tmp_path / "elsewhere.txt") is None
    noted = (root / "joybot" / "problems.jsonl").read_text(encoding="utf-8")
    assert "hold the Workspace's folder" in noted

