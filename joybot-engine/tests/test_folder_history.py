"""The hidden history of a Workspace's folder: an Agent's change inside its `.git` waits for the Owner.

A setting or hook planted in `.git` makes any program that reads the history run what it names, so
a change there is held like a change outside the folder (brief 007).
"""

from __future__ import annotations

import os
import sys

import pytest
from conftest import part

folder = part("folder")
guard = part("guard")
BrainStore = part("store").BrainStore


def whole(base):
    """A stand-in for Hermes's own reading of a path: relative ones from the folder the work runs in."""

    def resolve(path: str) -> str:
        return os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))

    return resolve


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / ".git" / "hooks").mkdir(parents=True)
    (made / "site").mkdir()
    return made


def held(tool_name, args, base):
    return folder.outside(tool_name, args, base=str(base), resolve=whole(str(base)), workspaces=[("Cakes", str(base))])


def junction(link, target):
    """A link that needs no administrator: a junction on Windows, a symbolic link elsewhere."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link)


# ── which names are the history ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "inner",
    [".git", ".git/config", ".git/hooks/pre-commit", ".GIT/config", ".Git/HOOKS/x", ".git./config", ".git /config",
     ".git::$INDEX_ALLOCATION/config", "GIT~1/config", "copies/one/.git", "copies/one/.git/config", "a/b/c/.git/hooks/x",
     ".g*/config", ".gi?/hooks/pre-commit"],
)
def test_a_path_in_the_folder_s_hidden_history_is_the_history(cakes, inner):
    assert folder.in_history(os.path.join(str(cakes), inner), str(cakes))


@pytest.mark.parametrize(
    "inner",
    ["", ".gitignore", ".gitattributes", ".github/workflows/ci.yml", ".gitmodules", "site/.gitkeep", "git/config",
     "my.git/config", "notes.git", "site/index.html", "*", "*/config", "?git/config"],
)
def test_files_whose_name_only_contains_git_are_not_the_history(cakes, inner):
    assert not folder.in_history(os.path.join(str(cakes), inner), str(cakes))


def test_a_history_outside_the_folder_or_the_folder_s_own_name_is_not_this_rule_s(cakes, tmp_path):
    assert not folder.in_history(str(tmp_path / "other" / ".git" / "config"), str(cakes))
    named = tmp_path / ".git"
    assert not folder.in_history(str(named / "a.txt"), str(named))


# ── file tools ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("path", [".git/config", ".git/hooks/pre-commit", ".GIT/config", "./site/../.git/config", ".git",
                                  "copies/one/.git"])
def test_a_file_tool_writing_in_the_history_is_held(cakes, path):
    found = held("write_file", {"path": path, "content": "x"}, cakes)

    assert found is not None and found.history
    assert found.path == os.path.normpath(os.path.join(str(cakes), path))


def test_a_whole_path_to_the_history_is_held_too(cakes):
    found = held("write_file", {"path": str(cakes / ".git" / "config"), "content": "x"}, cakes)

    assert found is not None and found.history


@pytest.mark.parametrize(
    "text",
    ["*** Begin Patch\n*** Update File: .git/config\n@@\n-a\n+b\n",
     "*** Begin Patch\n*** Add File: .git/hooks/pre-commit\n+echo\n",
     "*** Begin Patch\n*** Delete File: .git/hooks/pre-commit\n",
     "*** Begin Patch\n*** Move File: evil.sh -> .git/hooks/pre-commit\n",
     "*** Begin Patch\n*** Move File: .git/hooks/pre-commit -> site/x\n"],
)
def test_a_patch_that_changes_moves_or_removes_in_the_history_is_held(cakes, text):
    found = held("patch", {"mode": "patch", "patch": text}, cakes)

    assert found is not None and found.history


def test_a_patch_that_replaces_text_in_the_history_is_held(cakes):
    found = held("patch", {"mode": "replace", "path": ".git/config", "old_string": "a", "new_string": "b"}, cakes)

    assert found is not None and found.history


def test_a_file_tool_through_a_link_that_leads_into_the_history_is_held(cakes):
    junction(cakes / "shortcut", cakes / ".git")

    found = held("write_file", {"path": "shortcut/config", "content": "x"}, cakes)

    assert found is not None and found.history


@pytest.mark.parametrize("path", [".gitignore", ".gitattributes", ".github/workflows/ci.yml", "site/index.html"])
def test_ordinary_files_with_git_in_the_name_stay_free_to_change(cakes, path):
    assert held("write_file", {"path": path, "content": "x"}, cakes) is None


def test_reading_the_history_is_not_held(cakes):
    assert held("read_file", {"path": ".git/config"}, cakes) is None
    assert held("search_files", {"path": ".git", "pattern": "x"}, cakes) is None


def test_a_change_outside_the_folder_is_still_said_as_outside(cakes, tmp_path):
    found = held("write_file", {"path": str(tmp_path / "other" / ".git" / "config"), "content": "x"}, cakes)

    assert found is not None and not found.history


def test_work_in_no_workspace_is_not_held(cakes, tmp_path):
    found = folder.outside("write_file", {"path": str(cakes / ".git" / "config"), "content": "x"}, base=str(tmp_path),
                           resolve=whole(str(tmp_path)), workspaces=[("Cakes", str(cakes))])

    assert found is None


# ── commands ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "command",
    ["echo [core] > .git/config", "echo x >> .git/config", "echo x >.git/hooks/pre-commit", 'echo x > ".git/config"',
     "Set-Content .git/config x", "Set-Content -Path .git\\config -Value x", "Set-Content -LiteralPath:.git/config x",
     "Add-Content .git/config x", "Out-File -FilePath .git/config", "cp evil.sh .git/hooks/pre-commit",
     "copy evil.cmd .git\\hooks\\pre-commit", "Copy-Item evil.ps1 .git/hooks/pre-commit", "mv evil.sh .git/hooks/pre-commit",
     "Move-Item evil.sh .git/hooks", "move evil.sh .git", "rm .git/hooks/pre-commit", "Remove-Item -Recurse .git",
     "echo x > .GIT/config", "echo x > ./site/../.git/config", "echo x > site/../.git/config", "ls && tee .git/config",
     "touch .git/hooks/post-checkout", "cp evil copies/one/.git", "echo x > .git./config", "cp evil .g*/hooks/pre-commit",
     "cd .git && echo x > config", "Set-Location .git; Set-Content config x", 'echo x > "{cakes}/.git/config"'],
)
def test_a_command_that_writes_moves_or_removes_in_the_history_is_held(cakes, command):
    found = held("terminal", {"command": command.replace("{cakes}", str(cakes))}, cakes)

    assert found is not None and found.history, command


def test_a_command_that_runs_inside_the_history_is_held(cakes):
    found = held("terminal", {"command": "echo x > config", "workdir": ".git"}, cakes)

    assert found is not None and found.history


def test_a_command_through_a_link_that_leads_into_the_history_is_held(cakes):
    junction(cakes / "shortcut", cakes / ".git")

    found = held("terminal", {"command": "echo x > shortcut/config"}, cakes)

    assert found is not None and found.history


@pytest.mark.parametrize(
    "command",
    ["cat .git/config", "type .git\\config", "Get-Content .git/config", "git log", "git status", "git diff",
     "echo node_modules >> .gitignore", "echo '* text=auto' > .gitattributes", "cp ci.yml .github/workflows/ci.yml",
     "Set-Content .gitignore x", "mkdir .github", "rm -rf *", "echo x > site/index.html", "grep -r x .git"],
)
def test_reading_the_history_and_changing_ordinary_files_is_not_held(cakes, command):
    assert held("terminal", {"command": command}, cakes) is None, command


# ── git's own settings ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "command",
    ["git config core.fsmonitor evil.exe", "git config --local core.hooksPath hooks", "git config --add alias.x '!evil'",
     "git config --unset core.editor", "git config --unset-all a.b", "git config --replace-all a.b c",
     "git config --rename-section a b", "git config --remove-section core", "git config -e", "git config --edit",
     "git config set core.fsmonitor evil", "git config unset core.editor", "git config rename-section a b",
     "git config remove-section a", "git config edit", "git config --global core.fsmonitor evil",
     "git config --file .git/config core.fsmonitor evil", "git -C site config core.fsmonitor evil",
     "git --git-dir=.git config core.fsmonitor evil", "git.exe config core.pager evil", "ls && git config a.b c",
     "git config --type=bool core.bare true", "git config --type bool core.bare true",
     "git clone -c core.fsmonitor=evil https://example.com/x.git", "git clone --config core.hooksPath=h https://example.com/x",
     "git clone --config=core.hooksPath=h https://example.com/x", "git clone -ccore.fsmonitor=evil https://example.com/x",
     "git clone --template=evil https://example.com/x", "git init --template evil", "git init -c core.fsmonitor=evil",
     "git submodule add -c core.fsmonitor=evil https://example.com/x", "git submodule add --config a.b=c https://example.com/x"],
)
def test_git_writing_its_own_settings_is_held(cakes, command):
    found = held("terminal", {"command": command}, cakes)

    assert found is not None and found.history, command


@pytest.mark.parametrize(
    "command",
    ["git config core.editor", "git config --get core.editor", "git config --get-all a.b", "git config --get-regexp core",
     "git config --list", "git config -l", "git config --list --show-origin", "git config --show-scope --list",
     "git config get core.editor", "git config list", "git config --global --get user.name",
     "git commit -m 'save'", "git add -A", "git checkout -b work", "git merge main", "git clone https://example.com/x",
     "git init", "git submodule add https://example.com/x", "git -c core.pager=cat log", "git status",
     "git submodule update --init"],
)
def test_reading_git_s_settings_and_ordinary_git_work_are_not_held(cakes, command):
    assert held("terminal", {"command": command}, cakes) is None, command


def test_a_setting_written_says_which_file(cakes):
    found = held("terminal", {"command": "git config core.fsmonitor evil"}, cakes)

    assert found.path == os.path.normpath(str(cakes / ".git" / "config"))


# ── the words ──────────────────────────────────────────────────────────────────


def test_the_owner_and_the_agent_are_told_plainly_that_it_is_the_hidden_history(cakes):
    found = held("write_file", {"path": ".git/config", "content": "x"}, cakes)
    path = os.path.normpath(str(cakes / ".git" / "config"))

    assert found.explained().startswith(f"An Agent wants to change the hidden history of this folder: {path}.")
    assert 'the Workspace "Cakes"' in found.explained() and str(cakes) in found.explained()
    assert "outside that folder" not in found.explained()
    said = found.refusal()
    assert said.startswith('JoyBot: this work is in the Workspace "Cakes"')
    assert "hidden history" in said and path in said and "do not try another way" in said


# ── in the guard ───────────────────────────────────────────────────────────────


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


def write(path, **over):
    return guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"}, tool_call_id="t1", session_id="s1", **over)


def run(command):
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id="t2", session_id="s1")


def test_the_guard_asks_the_owner_before_an_agent_changes_the_history(at_work, cakes, root):
    answer = write(".git/hooks/pre-commit")

    assert answer["action"] == "approve"
    card = answer["message"].split("\n")
    path = os.path.normpath(str(cakes / ".git" / "hooks" / "pre-commit"))
    assert card[0] == "JoyBot: outside the Workspace's folder"
    assert card[1] == f"Change {path}"
    assert card[2].startswith(f"An Agent wants to change the hidden history of this folder: {path}.")
    store = BrainStore(root / "joybot")
    [request] = part("books").Books(store).requests(waiting=True)
    store.close()
    assert (request.kind, request.detail["to"]) == ("folder", path)
    assert card[-1] == f"Request {request.id}"


def test_the_guard_asks_before_a_command_writes_the_history_or_git_s_settings(at_work):
    for command in ("echo [core] > .git/config", "git config core.fsmonitor evil"):
        answer = run(command)
        assert answer["action"] == "approve", command
        assert "hidden history of this folder" in answer["message"], command


@pytest.mark.parametrize("nobody", ["_task", "_unattended", "_approvals_off"])
def test_a_change_to_the_history_is_refused_where_nobody_can_be_asked(at_work, root, monkeypatch, nobody):
    monkeypatch.setattr(guard, nobody, lambda: "a task" if nobody == "_task" else True)
    if nobody == "_task":
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)

    answer = write(".git/config")

    assert answer["action"] == "block"
    assert "hidden history" in answer["message"]
    store = BrainStore(root / "joybot")
    books = part("books").Books(store)
    assert books.requests(waiting=True) == []
    store.close()


def test_the_guard_leaves_reading_the_history_and_ordinary_files_alone(at_work):
    assert guard.before_tool(tool_name="read_file", args={"path": ".git/config"}, tool_call_id="t1", session_id="s1") is None
    assert write(".gitignore") is None
    assert write(".github/workflows/ci.yml") is None
    assert run("git commit -m save") is None
    assert run("cat .git/config") is None
