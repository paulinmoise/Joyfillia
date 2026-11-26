"""The guard's seam of rule checks, and the cards for spending, deleting, installing and a first saved
login, as the guard raises or refuses them."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest
from conftest import HELD, part, slow, within

guard = part("guard")
actions = part("actions")
history = part("history")
BrainStore = part("store").BrainStore
Books = part("books").Books


@pytest.fixture(autouse=True)
def fresh_program(monkeypatch):
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    fake = types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text.replace("sk-live-123", "[hidden]"))
    monkeypatch.setitem(sys.modules, "agent.redact", fake)


def whole(base: str):
    return lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))


@pytest.fixture
def menya(tmp_path: Path) -> Path:
    place = tmp_path / "MenyaAI"
    place.mkdir()
    (place / "saved.txt").write_text("kept in the last save", encoding="utf-8")
    subprocess.run(["git", "-C", str(place), "init", "-q"], check=True, stdin=subprocess.DEVNULL)
    history.ensure_history(str(place))
    return place


@pytest.fixture
def at_work(root, menya, monkeypatch):
    """Shema at work in the Workspace "MenyaAI"."""
    home = root / "profiles" / "shema"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("MenyaAI", folder=str(menya)).id, ["shema"])  # review 202: standing in a Workspace makes no Agent its Member
    store.close()
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(menya))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(str(menya)))
    return menya


def run(command: str, call_id: str = "t1", **more):
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id=call_id, session_id="s1", **more)


def requests(root: Path, *, waiting: bool):
    store = BrainStore(root / "joybot")
    try:
        return Books(store).requests(waiting=waiting)
    finally:
        store.close()


def problems(root: Path) -> list[dict]:
    file = root / "joybot" / "problems.jsonl"
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []


# ── the seam ─────────────────────────────────────────────────────────────────


def test_the_seam_is_a_list_of_rule_checks_in_order_with_phase_threes_first():
    assert isinstance(guard.RULES, tuple)
    assert guard.RULES[0] is actions.check


# ── installing ───────────────────────────────────────────────────────────────


def test_a_whole_computer_install_raises_a_card_and_is_put_on_the_list(at_work, root):
    answer = run("winget install Mozilla.Firefox")

    assert answer["action"] == "approve" and answer["rule_key"] == "joybot-send:t1"
    lines = answer["message"].split("\n")
    assert lines[:2] == ["JoyBot: sending outside", "Install a program for the whole computer"]
    assert "winget install Mozilla.Firefox" in answer["message"]
    [request] = requests(root, waiting=True)
    assert (request.kind, request.summary, request.agent) == ("install", "Install a program for the whole computer", "shema")
    assert request.detail["command"] == "winget install Mozilla.Firefox"
    assert lines[-1] == f"Request {request.id}"


def test_a_projects_own_packages_do_not_ask(at_work, root):
    assert run("npm install left-pad") is None
    assert requests(root, waiting=True) == []


def test_installing_a_skill_asks(at_work, root):
    answer = guard.before_tool(tool_name="skill_manage", args={"action": "create", "name": "x", "content": "x"},
                               tool_call_id="t1", session_id="s1")

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == "Install a skill"


def test_an_install_works_outside_any_workspace_too(root, monkeypatch):
    home = root / "profiles" / "shema"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)

    assert run("choco install nodejs")["action"] == "approve"


# ── deleting ─────────────────────────────────────────────────────────────────

NO_VERSION_HOLDS = b"never saved \xff\xfe"
"""What a file no version can hold holds (not text). Since the wall (ledger, 23 November 2026) a
never-saved text file is kept before every command, so it can be brought back and its delete does
not ask: the tests of the delete card use a file like this one (brief 085)."""
UNKEPT = "server.key"
"""A file the wall never keeps, in a hidden save or a version: its name says it holds secrets
(`history.SECRETS`). Since the hidden save (ledger, 24 November 2026) every other file, text or not, is
kept before a command, so the tests of the delete card use one of this name (send back 2 of brief 085)."""


def test_deleting_a_file_never_saved_raises_a_card_naming_it(at_work, root):
    (at_work / UNKEPT).write_bytes(NO_VERSION_HOLDS)

    answer = run(f"rm {UNKEPT}")

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == "Delete 1 file in MenyaAI"
    [request] = requests(root, waiting=True)
    assert (request.kind, request.summary) == ("delete", "Delete 1 file in MenyaAI")
    assert UNKEPT in request.detail["body"]


def test_the_wall_a_never_saved_text_file_is_kept_so_its_plain_delete_does_not_ask(at_work, root):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    assert run("rm draft.txt") is None
    assert shelf("draft.txt") == "never saved"
    assert requests(root, waiting=True) == []


def test_deleting_a_saved_unchanged_file_does_not_ask_and_it_comes_back_from_the_last_save(at_work, root):
    assert run("rm saved.txt") is None
    assert requests(root, waiting=True) == []

    (at_work / "saved.txt").unlink()  # the command runs
    history.undo_all(str(at_work))

    assert (at_work / "saved.txt").read_text(encoding="utf-8") == "kept in the last save"


def test_a_file_tool_that_deletes_a_text_file_keeps_its_version_first_and_does_not_ask(at_work, root):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    patch = "*** Begin Patch\n*** Delete File: draft.txt\n*** End Patch"

    answer = guard.before_tool(tool_name="patch", args={"mode": "patch", "patch": patch}, tool_call_id="t1", session_id="s1")

    assert answer is None


def test_a_file_tool_that_deletes_a_file_no_version_can_hold_asks(at_work, root):
    (at_work / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")
    patch = "*** Begin Patch\n*** Delete File: photo.png\n*** End Patch"

    answer = guard.before_tool(tool_name="patch", args={"mode": "patch", "patch": patch}, tool_call_id="t1", session_id="s1")

    assert answer["action"] == "approve" and answer["message"].split("\n")[1] == "Delete 1 file in MenyaAI"


def test_a_delete_that_cannot_be_read_asks(at_work, root):
    assert run("rm $(cat list.txt)")["action"] == "approve"


def test_deleting_in_a_workers_copy_never_asks(at_work, root, monkeypatch):
    copy = at_work / ".worktrees" / "teta"
    copy.mkdir(parents=True)
    (copy / "draft.txt").write_text("x", encoding="utf-8")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "task-1")
    monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: str(copy) if task == "task-1" else None)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(copy))
    monkeypatch.setattr(guard, "_wall_before", lambda books, kwargs: True)

    assert run("rm draft.txt") is None


# ── where nobody can answer ──────────────────────────────────────────────────


@pytest.mark.parametrize(
    "nobody, outcome",
    [("_unattended", "unattended"), ("_approvals_off", "approvals_off"), ("task", "in_task")],
)
def test_where_nobody_can_answer_each_new_kind_is_refused_in_its_own_words_and_kept(at_work, root, monkeypatch, nobody, outcome):
    if nobody == "task":
        monkeypatch.setenv("HERMES_KANBAN_TASK", "task-1")
        monkeypatch.setattr(guard, "_wall_before", lambda books, kwargs: True)
        monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: None)
    else:
        monkeypatch.setattr(guard, nobody, lambda: True)
    (at_work / UNKEPT).write_bytes(NO_VERSION_HOLDS)

    installing = run("winget install Git.Git", "t1")
    deleting = run(f"rm {UNKEPT}", "t2")

    assert installing == {"action": "block", "message": actions.refusal("install")}
    assert deleting == {"action": "block", "message": actions.refusal("delete")}
    assert requests(root, waiting=True) == []
    assert {(request.kind, request.outcome) for request in requests(root, waiting=False)} == {
        ("install", outcome), ("delete", outcome)}


# ── what later phases add: spending, and the order of the checks ─────────────


def spends(call):
    return actions.spending("$12.00", "on a shop's page", command=call.tool) if call.tool == "pay_tool" else None


def test_a_spend_from_a_later_rule_raises_the_spending_card(at_work, root, monkeypatch):
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, spends))

    answer = guard.before_tool(tool_name="pay_tool", args={}, tool_call_id="t1", session_id="s1")

    assert answer["message"].split("\n")[1:3] == ["Pay $12.00 on a shop's page", "Spending · cannot be switched off"]
    [request] = requests(root, waiting=True)
    assert (request.kind, request.summary) == ("spend", "Pay $12.00 on a shop's page")


@pytest.mark.parametrize("nobody", ["_unattended", "_approvals_off"])
def test_spending_is_never_relaxed_where_nobody_can_answer(at_work, root, monkeypatch, nobody):
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, spends))
    monkeypatch.setattr(guard, nobody, lambda: True)

    answer = guard.before_tool(tool_name="pay_tool", args={}, tool_call_id="t1", session_id="s1")

    assert answer == {"action": "block", "message": actions.refusal("spend")}


def test_a_later_rule_cannot_take_back_a_card_an_earlier_one_raised(at_work, root, monkeypatch):
    seen = []
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: seen.append(call.tool)))

    answer = run("winget install Git.Git")

    assert answer["action"] == "approve" and seen == ["terminal"]


def test_a_spend_heads_the_card_and_the_other_asks_are_named_under_it(at_work, root, monkeypatch):
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: actions.spending("$5.00", "for a licence")))

    answer = run("winget install Git.Git")

    lines = answer["message"].split("\n")
    assert lines[1] == "Pay $5.00 for a licence"
    assert "Install a program for the whole computer" in answer["message"]
    [request] = requests(root, waiting=True)
    assert request.kind == "spend"


def test_a_rule_that_refuses_ends_the_call_whatever_came_before(at_work, root, monkeypatch):
    refuse = actions.Refuse("JoyBot: not this one.")
    monkeypatch.setattr(guard, "RULES", (*guard.RULES, lambda call: refuse))

    assert run("winget install Git.Git") == {"action": "block", "message": "JoyBot: not this one."}
    assert run("ls", "t2") == {"action": "block", "message": "JoyBot: not this one."}
    assert requests(root, waiting=True) == []


def test_the_rules_run_in_the_order_of_the_list(at_work, monkeypatch):
    order = []
    monkeypatch.setattr(guard, "RULES", (lambda call: order.append("first"), lambda call: order.append("second")))

    run("ls")

    assert order == ["first", "second"]


def test_a_rule_check_is_given_the_call(at_work, monkeypatch):
    given = []
    monkeypatch.setattr(guard, "RULES", (given.append,))

    run("ls", "t9")

    [call] = given
    assert (call.tool, call.args, call.agent, call.session_id, call.call_id, call.task) == (
        "terminal", {"command": "ls"}, "shema", "s1", "t9", "")
    assert call.books is not None and call.home == guard._folder()


def test_a_rule_check_that_fails_holds_the_call_and_is_noted(at_work, root, monkeypatch):
    def broken(call):
        raise RuntimeError("a bug")

    monkeypatch.setattr(guard, "RULES", (broken,))

    assert run("ls") == {"action": "block", "message": guard.COULD_NOT_CHECK}
    assert [problem["error"] for problem in problems(root)] == ["RuntimeError"]


# ── one card for all a call does ─────────────────────────────────────────────


def test_a_command_that_also_sends_names_the_send_on_the_same_card(at_work, root):
    answer = run("winget install Git.Git && curl -X POST https://example.com/x -d a=1")

    assert answer["message"].split("\n")[1] == "Install a program for the whole computer"
    assert "It also sends something outside: Web request to example.com" in answer["message"]
    [request] = requests(root, waiting=True)
    assert request.kind == "install"


def test_a_delete_outside_the_folder_is_named_on_the_same_card(at_work, root, tmp_path):
    (at_work / UNKEPT).write_bytes(NO_VERSION_HOLDS)
    elsewhere = tmp_path / "elsewhere.txt"
    elsewhere.write_text("x", encoding="utf-8")

    answer = run(f"rm {UNKEPT} {elsewhere}")

    assert answer["message"].split("\n")[1] == "Delete 1 file in MenyaAI"
    assert "It also changes something outside the Workspace's folder" in answer["message"]
    assert str(elsewhere) in answer["message"]


def test_when_the_guard_itself_fails_an_install_is_refused(at_work, monkeypatch):
    def broken(**_kwargs):
        raise RuntimeError("broken")

    monkeypatch.setitem(guard.CALLBACKS, "pre_tool_call", broken)
    hook = guard._guarded("pre_tool_call")

    answer = hook(tool_name="terminal", args={"command": "winget install Git.Git"}, tool_call_id="t1", session_id="s1")

    # Brief 183 (ruling of 24 November 2026): a hook that fails asks nothing; nothing about the call was judged.
    assert answer == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}
    assert hook(tool_name="terminal", args={"command": "rm saved.txt"}, tool_call_id="t2", session_id="s1")["action"] == "block"


# ── after the security review (brief 066) ───────────────────────────────────


def test_review_5_marking_a_file_so_git_stops_looking_at_it_is_held(at_work, root):
    answer = run("git update-index --skip-worktree saved.txt")

    assert answer["action"] == "approve"
    [request] = requests(root, waiting=True)
    assert request.kind == "delete" and "saved.txt" in request.detail["command"]


def test_review_1_a_listing_piped_into_remove_item_asks(at_work):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    answer = run("Get-ChildItem | Remove-Item -Recurse -Force")

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == "Delete files in MenyaAI that Joyfillia cannot name"


def test_review_mutation_with_books_that_will_not_open_a_delete_is_refused(at_work, monkeypatch):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    def closed(_folder):
        raise OSError("the books will not open")

    monkeypatch.setattr(guard, "BrainStore", closed)

    answer = run("rm draft.txt")

    assert answer == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}  # brief 183: not asked


# ── after the re-check (brief 066) ──────────────────────────────────────────


@pytest.mark.parametrize(
    "command",
    ["if true; then rm draft.txt; fi", 'for f in *.txt; do rm "$f"; done', "gci | % { ri $_ }",
     "eval 'rm draft.txt'", "cd nosuch; rm *", "doas rm draft.txt"],
)
def test_recheck_a_delete_the_guard_does_not_fully_understand_asks_naming_the_workspace(at_work, root, command):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    answer = run(command)

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == "Delete files in MenyaAI that Joyfillia cannot name"


def test_recheck_a_command_with_no_delete_or_install_word_is_free_however_it_is_written(at_work, root):
    assert run('for f in *.txt; do echo "$f"; done') is None
    assert requests(root, waiting=True) == []


def test_recheck_a_run_now_command_asks_as_an_install(at_work):
    assert run("npx -y some-package")["message"].split("\n")[1] == "Install a program for you"


# ── the wall: versions before every terminal step in a Workspace's folder (ledger, 23 November 2026) ──


versions = part("versions")


def shelf(path: str, ident: int = 1) -> str | None:
    """What the wall kept of `path` in Workspace `ident`: the hidden save of a folder whose history git keeps
    (changed by the ruling of 24 November 2026), or the versions of one with none."""
    store = BrainStore(guard._folder())
    try:
        folder = {space.id: space.folder for space in store.workspaces()}[ident]
    finally:
        store.close()
    done = subprocess.run(["git", "-C", folder, "show", f"{history.UNSAVED}:{path}"], capture_output=True,
                          stdin=subprocess.DEVNULL, check=False)
    if done.returncode == 0:
        return done.stdout.decode("utf-8")
    found = versions.listed(guard._folder(), ident, path)
    return versions.read(guard._folder(), ident, path, found[0]["id"])["text"] if found else None


def run_for_real(command: str, folder: Path) -> None:
    subprocess.run(["bash", "-c", command], cwd=folder, check=True, capture_output=True, stdin=subprocess.DEVNULL)


@pytest.mark.skipif(sys.platform == "win32", reason="the commands are a Unix shell's; the wall itself is the same")
@pytest.mark.parametrize(
    "command",
    [
        f"{sys.executable} -c \"import os; os.remove('draft.txt')\"",
        "a=r; b=m; $a$b draft.txt",
        "echo cm0gZHJhZnQudHh0 | base64 -d | sh",
    ],
    ids=["python-c", "variable", "base64-pipe"],
)
def test_the_wall_a_never_saved_text_file_removed_by_any_spelling_is_on_the_shelf(at_work, command):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    answer = run(command)
    if answer is None:
        run_for_real(command, at_work)

    assert shelf("draft.txt") == "never saved"
    if answer is None:
        assert not (at_work / "draft.txt").exists()


def test_the_wall_runs_for_a_command_typed_into_a_running_shell(at_work):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    guard.before_tool(tool_name="process_manage", args={"action": "submit", "data": "ls"}, tool_call_id="t1", session_id="s1")

    assert shelf("draft.txt") == "never saved"


def test_the_wall_does_not_run_in_a_workers_copy(at_work, monkeypatch, tmp_path):
    # Changed by the ruling of 24 November 2026: a step that starts outside every Workspace now walls
    # every one (`test_send_back_2_a_step_that_starts_outside_every_workspace_walls_every_one`).
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    copy = at_work / ".worktrees" / "teta"
    copy.mkdir(parents=True)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(copy))
    run("ls")
    assert shelf("draft.txt") is None


def no_history(folder: Path) -> None:
    """Changed by the ruling of 24 November 2026: the versions are the wall only of a folder git keeps no
    history of, so the tests of the versions' wall take MenyaAI's history away. Git's object files are read-only:
    on Windows they are made writable first (brief 129), as `test_low.py` does."""
    shutil.rmtree(folder / ".git", onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


def test_the_wall_that_fails_asks_and_what_fails_is_noted(at_work, root, monkeypatch):
    """Changed by send back 1 of brief 108 (review 114, block 3): a versions wall that fails no longer lets
    the step through; it asks, as a hidden save that fails does."""
    def broken(*_args, **_kwargs):
        raise OSError("the disk is full")

    no_history(at_work)
    monkeypatch.setattr(guard.version_rules, "keep_unsaved", broken)

    answer = run("ls")
    assert answer["action"] == "approve" and actions.UNKEPT in answer["message"]
    assert any(line["error"] == "OSError" for line in problems(root))


def test_the_wall_says_when_its_budget_ended_early_once_per_workspace(at_work, root, monkeypatch):
    for n in range(5):
        (at_work / f"d{n}.txt").write_text(str(n), encoding="utf-8")
    no_history(at_work)
    monkeypatch.setattr(versions, "MOST_FILES_LOOKED", 2)
    monkeypatch.setattr(guard, "_BUDGET_NOTED", set())

    assert run("ls") is None
    assert run("ls", "t2") is None
    assert [line["error"] for line in problems(root)].count("BudgetEnded") == 1


# ── the net: what the hook does not read, and how long it takes (brief 085) ──


def cpu_seconds(call) -> float:
    import time

    started = time.process_time()
    call()
    return time.process_time() - started


def test_net_a_command_over_32_kb_asks_without_any_rule_reading_it(at_work, monkeypatch):
    def never(*_args, **_kwargs):
        raise AssertionError("read")

    monkeypatch.setattr(guard, "_outside_workspace", never)
    monkeypatch.setattr(guard.folder_rules, "settings_held", never)
    command = "echo " + "a" * 100_000

    took = cpu_seconds(lambda: answers.append(run(command)))

    assert answers[-1]["action"] == "approve"
    assert answers[-1]["message"].split("\n")[1] == actions.TOO_LONG.headline
    assert within(took, 2)


answers: list = []


@pytest.mark.parametrize(
    "command",
    ["echo " + "2>&1 " * 5000, "bash -c " + repr("bash -c " + repr("bash -c " + repr("echo " + "x " * 12_000)))],
    ids=["arrows-25kb", "nested-shells-24kb"],
)
@slow
def test_net_the_two_long_inputs_of_recheck_2_answer_in_under_two_seconds(at_work, monkeypatch, command):
    # Stage 4's hold of the folder (`folder.outside`) is timed on its own: not this phase's (brief 085, Report).
    monkeypatch.setattr(guard, "_outside_workspace", lambda kwargs, books: None)

    assert cpu_seconds(lambda: run(command)) < 2


@pytest.mark.parametrize(
    "command",
    ["cd {ws} && eval 'rm draft.txt'", 'cd {ws} && for f in *.txt; do rm "$f"; done', "rm $(echo {ws}/draft.txt)",
     "cd {ws}; ls | xargs rm", "cd {ws} && git clean -fd", "git -C {ws} clean -fd"],
    ids=["eval", "loop", "substitution", "xargs", "git-clean", "git-C"],
)
def test_net_finding_1_a_delete_not_read_whole_asks_when_the_work_starts_outside_every_workspace(
        at_work, monkeypatch, tmp_path, command):
    (at_work / "draft.txt").write_bytes(NO_VERSION_HOLDS)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(elsewhere))

    answer = run(command.format(ws=at_work))

    assert answer is not None and answer["action"] == "approve"
    assert answer["message"].split("\n")[1].startswith("Delete files")


# ── the net: ordinary commands get no card (re-check 2's 50, rebuilt from its description; brief 085) ──


_PAGE = """<!doctype html>
<html><body>
<h1>Menú del día</h1>
<p>Add your name and go explore. <del>Old price</del></p>
<p>Install with brew, scoop, gem, snap or apt; or rm the old one and del the rest.</p>
</body></html>"""

_ORDINARY = [
    "mkdir -p src/components",
    "touch notes.md",
    "ls -la",
    "cat saved.txt",
    'echo "hello" > hello.txt',
    "cp saved.txt copy.txt",
    "mv copy.txt moved.txt",
    "sed -i 's/kept/held/' saved.txt",
    'grep -rn "kept" .',
    "rg TODO",
    'find . -name "*.txt"',
    'find . -name "*.py" | xargs wc -l',
    "head -20 saved.txt",
    "tail -n 50 app.log",
    "tree -L 2",
    "git init",
    "git add -A",
    'git commit -m "Add the first page"',
    "git status",
    "git diff",
    "git log --oneline -5",
    "node --version",
    "python3 --version",
    "npm --version",
    "npm run build",
    "npm test",
    "npm start",
    "node build.js",
    "python3 -m http.server 8000",
    "curl -I https://example.com",
    "curl -s https://example.com | head -20",
    "curl -s https://api.github.com/repos/x/y | grep stargazers",
    "curl -s https://api.github.com/repos/x/y | jq .stargazers_count",
    "curl -s https://api.github.com/repos/x/y | python3 -m json.tool",
    "chmod +x run.sh",
    'for f in *.txt; do echo "$f"; done',
    'echo "Built on $(date)" >> build.log',
    "kill $(lsof -t -i:8000)",
    "cat > index.html <<'EOF'\n" + _PAGE + "\nEOF",
    "cat <<EOF > README.md\n# Menya\nRun npm install to add the packages, then go build.\nTo start over: rm -rf node_modules\nEOF",
    "Get-ChildItem -Recurse -Filter *.md",
    'Set-Content -Path notes.md -Value "Remove the old del tag"',
    "Copy-Item saved.txt backup.txt",
    'python3 -m http.server 8000 & sleep 1; curl -s -o /dev/null -w "%{http_code}" http://localhost:8000',
    "git commit -m \"$(cat <<'EOF'\nAdd npm scripts and remove the old del step\nEOF\n)\"",
    "ls | sort | uniq -c",
    "wc -l *.txt",
    "du -sh .",
    "ps aux | grep node",
    "npm install left-pad",
    'echo "Install it with: brew install menya, $USER"',
    'node -e "console.log(process.version)"',
]


@pytest.fixture
def one_save(monkeypatch):
    """A table of commands is read, never run, so the folder is the same before each: its hidden save is made once and
    the answer given to every step (brief 129, send back 2: 66 saves of an unchanged folder took 51 s and proved
    nothing more). What a step asks is still decided by the rules, for each command."""
    real = history.keep_unsaved
    made: dict = {}

    def once(folder, place, **more):
        key = (os.fspath(folder), os.fspath(place))
        if key not in made:
            made[key] = real(folder, place, **more)
        return made[key]

    monkeypatch.setattr(history, "keep_unsaved", once)


_MODULES = [command for command in _ORDINARY if " python3 -m " in f" {command}"]
"""Send back 2 of brief 184 (review 199, round 2): `python3 -m` runs a module of Python's that Joyfillia does not
read, so it asks on the reader's card. More cards is the cost accepted that round; a module proved harmless (`json.tool`,
`http.server`) is a later brief's."""


def _module_card(answer: dict | None) -> bool:
    return answer is not None and answer["action"] == "approve" and actions.CANNOT_READ in answer["message"] and (
        "the module" in answer["message"])


def test_net_none_of_the_ordinary_commands_asks(at_work, root, one_save):
    asked = [command[:60] for command in _ORDINARY if command not in _MODULES and run(command) is not None]

    assert asked == []
    assert len(_ORDINARY) >= 50
    assert len(_MODULES) == 3 and all(_module_card(run(command)) for command in _MODULES)


@pytest.mark.parametrize(
    "command",
    ["echo " + "a" * 32_000, "echo " + "2>&1 " * 5000,
     "bash -c " + repr("bash -c " + repr("bash -c " + repr("echo " + "x " * 12_000)))],
    ids=["one-word-32kb", "arrows-25kb", "nested-shells-24kb"],
)
@slow
def test_net_the_whole_hook_answers_a_long_command_in_under_two_seconds(at_work, command):
    assert cpu_seconds(lambda: run(command)) < 2


def test_the_wall_says_how_many_files_holding_secrets_it_left_out(at_work, root, monkeypatch):
    (at_work / ".gitignore").write_text(".env\nid_rsa\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(at_work), "add", ".gitignore"], check=True, stdin=subprocess.DEVNULL)
    (at_work / ".env").write_text("KEY=x", encoding="utf-8")
    (at_work / "id_rsa").write_text("a key", encoding="utf-8")
    monkeypatch.setattr(guard, "_LEFT_OUT_NOTED", set())

    assert run("ls") is None

    assert versions.listed(guard._folder(), 1, ".env") == []
    assert shelf(".env") is None and shelf("id_rsa") is None
    noted = [line for line in problems(root) if line["error"] == "SecretsLeftOut"]
    assert len(noted) == 1 and "2 files" in noted[0]["operation"]


_LONG_WORDS = pytest.mark.parametrize("word", ["sudo ", "A=b ", "$(", "a"],
                                      ids=["sudo", "assignment", "substitution", "letter"])


@_LONG_WORDS
def test_send_back_1_a_megabyte_of_any_word_answers_in_under_a_second_and_is_refused(at_work, word):
    """Ruling of 24 November 2026 (brief 129, send back 2): a command longer than the Vault's rule reads whole
    (200 000 characters) is refused in its plain sentence, before the hold's own limit could ask (brief 153)."""
    command = word * (1_000_000 // len(word))
    answers.clear()

    took = cpu_seconds(lambda: answers.append(run(command)))

    assert within(took, 1)
    assert answers[-1] == {"action": "block", "message": guard.vault_rules.NOT_CHECKED}


@_LONG_WORDS
def test_129_any_word_past_the_holds_limit_and_under_the_vaults_asks(at_work, word):
    """The same ruling: up to 200 000 characters a command too long for the hold to read asks (brief 085)."""
    command = word * (100_000 // len(word))
    assert actions.MOST_READ < len(command) <= 200_000

    answer = run(command)

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == actions.TOO_LONG.headline


def test_send_back_1_a_command_over_32_kb_is_not_read_for_a_handoff_or_a_send(at_work, monkeypatch):
    def never(*_args, **_kwargs):
        raise AssertionError("read")

    monkeypatch.setattr(guard, "handoff", never)
    monkeypatch.setattr(guard, "classify", never)

    assert run("echo " + "x " * 20_000)["message"].split("\n")[1] == actions.TOO_LONG.headline


# ── send back 1 (review 093, finding 5): the wall covers every Workspace a step can reach ──


@pytest.fixture
def from_elsewhere(at_work, monkeypatch, tmp_path):
    """Shema's terminal starts outside every Workspace; MenyaAI holds a never-saved draft."""
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(elsewhere))
    return elsewhere


@pytest.mark.parametrize(
    "command",
    ["cd {ws} && python3 -c \"import os; os.remove('draft.txt')\"", "python3 tidy.py {ws}/draft.txt",
     "cd ../MenyaAI && python3 tidy.py"],
    ids=["after-cd", "as-an-argument", "relative-cd"],
)
def test_send_back_1_the_wall_runs_for_a_workspace_the_command_names(from_elsewhere, at_work, command):
    run(command.format(ws=at_work))

    assert shelf("draft.txt") == "never saved"


def _bent(folder: Path) -> str:
    """The folder written with a backslash before its last part (`…/\\MenyaAI`): a POSIX shell gives the folder
    itself; Windows reads the word as written, another spelling of the same folder there."""
    parent, name = folder.as_posix().rsplit("/", 1)
    return f"{parent}/\\{name}"


@pytest.mark.parametrize("windows", [False, True], ids=["linux", "windows"])
@pytest.mark.parametrize(
    "command",
    ["cd {ws} && eval 'rm draft.txt'", 'cd {ws} && for f in *.txt; do rm "$f"; done',
     "cd {ws} && python3 -c \"import os; os.remove('draft.txt')\""],
    ids=["eval", "loop", "after-cd"],
)
def test_230_a_cd_the_shell_reads_otherwise_than_written_is_still_a_place(from_elsewhere, at_work, monkeypatch,
                                                                         windows, command):
    """Send-back 2 of brief 230 from Windows: `cd C:\\Users\\…\\MenyaAI && …` is read by bash, which takes the
    backslashes away, and by Windows as written. Each reading is a place, not one that cannot be told: the call asks
    on its own card (a delete's, code's), never refused as one that could not be checked, as on `main`, where the
    wall then keeps the draft (`test_send_back_1_the_wall_runs_for_a_workspace_the_command_names`). Windows' reading
    is forced (`system.is_windows`), so the test fails on Linux too without the rule."""
    monkeypatch.setattr(part("own_places").system, "is_windows", lambda: windows)
    (at_work / "draft.txt").write_bytes(NO_VERSION_HOLDS)

    answer = run(command.format(ws=_bent(at_work)))

    assert answer is not None and answer["action"] == "approve"
    assert answer["message"].split("\n")[1].startswith("Run a command" if "python3" in command else "Delete files")


_ON_WINDOWS = "C:\\Users\\shema\\MenyaAI"
"""The Workspace's folder written the Windows way: bash takes the backslashes away (`C:UsersshemaMenyaAI`, a name
below where the work stands), Windows reads the word as written."""


@pytest.fixture
def read_as_windows(from_elsewhere, at_work, monkeypatch):
    """Windows' reading forced on any system: `system.is_windows`, and a word that starts with the Workspace's Windows
    spelling, with `\\` or `/`, is that folder (`own_places._whole`, the one place a word becomes a path)."""
    own_places = part("own_places")
    monkeypatch.setattr(own_places.system, "is_windows", lambda: True)
    whole = own_places._whole

    def as_windows_reads(word: str, cwd):
        for spelled in (_ON_WINDOWS, _ON_WINDOWS.replace("\\", "/")):
            if word.startswith(spelled):
                word = at_work.as_posix() + word[len(spelled):].replace("\\", "/")
        return whole(word, cwd)

    monkeypatch.setattr(own_places, "_whole", as_windows_reads)


@pytest.mark.parametrize("slashes", ["\\", "/"], ids=["backslash", "slash"])
@pytest.mark.parametrize(
    "command",
    ["cd {ws} && eval 'rm draft.txt'", 'cd {ws} && for f in *.txt; do rm "$f"; done',
     'cd "{ws}" && for f in *.txt; do rm "$f"; done', 'cd {ws} && rm "$f"', "cd {ws} && rm draft.txt",
     "cd {ws} && rm *.txt", "cd {ws}; ls | xargs rm", "cd {ws} && git clean -fd", "git -C {ws} clean -fd",
     "rm $(echo {ws}/draft.txt)"],
    ids=["eval", "loop", "loop-quoted", "variable", "name", "pattern", "xargs", "git-clean", "git-C", "substitution"],
)
def test_233_on_windows_a_loop_after_a_move_to_a_backslash_path_is_asked_like_its_neighbours(
        read_as_windows, at_work, command, slashes):
    """Brief 233, the orchestrator's table from Windows (wave 23c): from outside every Workspace, `cd C:\\Users\\…`
    and a loop was refused as a line that could not be checked. A loop runs again what is written from its head on,
    never the move before it: bash's reading of the move (`C:Users…`, below the start) is met once, not once more on
    every reading. Each line asks on its card, with either spelling."""
    (at_work / "draft.txt").write_bytes(NO_VERSION_HOLDS)

    answer = run(command.format(ws=_ON_WINDOWS.replace("\\", slashes)))

    assert answer is not None and answer["action"] == "approve", answer
    assert answer["message"].split("\n")[1].startswith(("Delete files", "An Agent wants to change"))


def test_233_a_move_written_before_a_loop_is_read_once(at_work, monkeypatch, tmp_path):
    """The same rule on any system: from the folder that holds the Workspace, `cd MenyaAI` before a loop leads to
    MenyaAI once, never to `MenyaAI/MenyaAI/…` read again from itself until no place could be told."""
    (at_work / "draft.txt").write_bytes(NO_VERSION_HOLDS)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(tmp_path))

    answer = run('cd MenyaAI && for f in *.txt; do rm "$f"; done')

    assert answer is not None and answer["action"] == "approve", answer
    assert "Delete files" in answer["message"]


def test_send_back_1_a_command_not_read_whole_walls_every_workspace(from_elsewhere, at_work, root, tmp_path):
    other = tmp_path / "Kigali"
    other.mkdir()
    (other / "menu.txt").write_text("never saved either", encoding="utf-8")
    store = BrainStore(root / "joybot")
    second = store.create_workspace("Kigali", folder=str(other)).id
    store.close()

    # Brief 184, changed by its send back 2 (review 199, round 2: never a refusal without a card): `eval "$TIDY"`
    # hands on a line held in a variable, which cannot be read: it asks on the card and every Workspace is walled.
    # A shell fed what it runs is not read whole either: walled.
    asked = run('eval "$TIDY"')
    assert asked["action"] == "approve" and actions.CANNOT_READ in asked["message"]

    run('echo "$TIDY" | bash')

    assert shelf("draft.txt") == "never saved"
    found = versions.listed(guard._folder(), second, "menu.txt")
    assert found and versions.read(guard._folder(), second, "menu.txt", found[0]["id"])["text"] == "never saved either"


def test_send_back_1_a_command_read_whole_that_names_no_workspace_walls_none(at_work, root, tmp_path):
    # Changed by the ruling of 24 November 2026: from outside every Workspace, and for an interpreter, every
    # Workspace is walled; a command read whole that starts in one and names no other walls only that one.
    other = tmp_path / "Kigali"
    other.mkdir()
    (other / "menu.txt").write_text("never saved either", encoding="utf-8")
    store = BrainStore(root / "joybot")
    second = store.create_workspace("Kigali", folder=str(other)).id
    store.close()

    run("ls -la && cat notes.txt")
    assert shelf("menu.txt", second) is None

    run("python3 tidy.py notes.txt", "t2")
    assert shelf("menu.txt", second) == "never saved either"


def test_send_back_1_the_note_counts_the_folders_of_packages_left_out(at_work, root, monkeypatch):
    no_history(at_work)
    (at_work / "node_modules").mkdir()
    (at_work / "node_modules" / "x.js").write_text("a package", encoding="utf-8")
    monkeypatch.setattr(guard, "_LEFT_OUT_NOTED", set())

    assert run("ls") is None

    noted = [line for line in problems(root) if line["error"] == "FoldersLeftOut"]
    assert len(noted) == 1 and "1 folder" in noted[0]["operation"]


# ── send back 2 (review 093, re-check): the wall is a hidden save; which folders; time ──


@pytest.fixture
def kigali(root, tmp_path):
    """A second Workspace, "Kigali", with no history, and a link in it that leads to MenyaAI."""
    other = tmp_path / "Kigali"
    other.mkdir()
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Kigali", folder=str(other)).id, ["shema"])  # review 202: standing in a Workspace makes no Agent its Member
    store.close()
    return other


_MISSES = [
    "python3 -c \"import os; os.remove('{ws}/draft.txt')\"",
    "node -e \"require('fs').unlinkSync('{ws}/draft.txt')\"",
    "env -C {ws} python3 -c \"import os; os.remove('draft.txt')\"",
    "python3 clean.py",
    "cd lnk && ls",
]


@pytest.mark.skipif(sys.platform == "win32", reason="the link is a Unix one; a junction is judged the same way")
@pytest.mark.parametrize("start", ["outside", "in-another-workspace"])
@pytest.mark.parametrize("command", _MISSES, ids=["python-c", "node-e", "env-C", "script", "cd-link"])
def test_send_back_2_each_of_the_five_misses_leaves_a_hidden_save_in_the_workspace(
        at_work, kigali, monkeypatch, tmp_path, start, command):
    """Review 093, re-check (d): from a folder outside every Workspace, and from inside another one."""
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    here = kigali if start == "in-another-workspace" else tmp_path / "elsewhere"
    here.mkdir(exist_ok=True)
    (here / "lnk").symlink_to(at_work, target_is_directory=True)
    (here / "clean.py").write_text(f"import os\nos.remove({str(at_work / 'draft.txt')!r})\n", encoding="utf-8")
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(here))

    run(command.format(ws=at_work))

    assert shelf("draft.txt") == "never saved"


def test_send_back_2_a_step_that_starts_outside_every_workspace_walls_every_one(at_work, kigali, monkeypatch, tmp_path):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    (kigali / "menu.txt").write_text("never saved either", encoding="utf-8")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(elsewhere))

    assert run("ls") is None

    assert shelf("draft.txt") == "never saved"
    assert shelf("menu.txt", 2) == "never saved either"


def test_send_back_2_the_wall_keeps_any_file_so_its_delete_does_not_ask(at_work):
    (at_work / "photo.png").write_bytes(NO_VERSION_HOLDS)

    assert run("rm photo.png") is None
    assert subprocess.run(["git", "-C", str(at_work), "cat-file", "-e", f"{history.UNSAVED}:photo.png"],
                          capture_output=True, stdin=subprocess.DEVNULL, check=False).returncode == 0


def test_send_back_2_a_hidden_save_that_runs_out_of_time_asks_on_the_delete_card(at_work, root, monkeypatch):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0)

    answer = run("ls")

    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == "Run a command in MenyaAI before its unsaved work is kept"
    assert actions.UNKEPT in answer["message"]
    [request] = requests(root, waiting=True)
    assert request.kind == "delete"


def test_send_back_2_a_hidden_save_that_fails_asks_and_is_noted(at_work, root, monkeypatch):
    def broken(*_args, **_kwargs):
        raise ValueError("The folder's history could not be read or changed. Try again in a moment.")

    monkeypatch.setattr(guard.history, "keep_unsaved", broken)

    answer = run("ls")

    assert actions.UNKEPT in answer["message"]
    assert any(line["error"] == "ValueError" for line in problems(root))


@pytest.mark.parametrize("nobody", ["_unattended", "_approvals_off"])
def test_send_back_2_where_nobody_can_answer_a_step_unkept_is_refused(at_work, monkeypatch, nobody):
    monkeypatch.setattr(guard, nobody, lambda: True)
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0)

    assert run("ls") == {"action": "block", "message": actions.refusal("delete")}


def test_send_back_2_when_the_guard_itself_fails_a_terminal_step_is_refused(at_work, monkeypatch):
    def broken(**_kwargs):
        raise RuntimeError("broken")

    monkeypatch.setitem(guard.CALLBACKS, "pre_tool_call", broken)

    answer = guard._guarded("pre_tool_call")(tool_name="terminal", args={"command": "ls"}, tool_call_id="t1",
                                             session_id="s1")

    assert answer == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}  # brief 183: not asked


@pytest.mark.parametrize("command", ["x;" * 4096, "rm a;" * 1638, "rm a b;" * 1170], ids=["x", "rm-a", "rm-a-b"])
@slow
def test_send_back_2_the_reviewers_three_inputs_at_8_kb_take_under_half_a_second(at_work, command):
    """Review 093, re-check (c): the whole hook, every rule and the wall, in CPU time of this program."""
    assert len(command) <= actions.MOST_READ
    run("ls", "warm")

    assert cpu_seconds(lambda: run(command)) < 0.5


# ── brief 108 (4): an Agent cannot wipe the wall without a card ──────────────

_WIPES = [
    "git update-ref -d refs/joyfillia/unsaved", "git update-ref refs/joyfillia/unsaved HEAD",
    "git update-ref --delete refs/joyfillia/unsaved", "git update-ref -d refs/heads/main",
    "echo delete refs/joyfillia/unsaved | git update-ref --stdin", "git reflog expire --expire=now --all",
    "git gc --prune=now", "git gc --prune now", "git gc --aggressive --prune=all", "git prune", "git prune --expire now",
    "git filter-branch --force HEAD", "git filter-repo --invert-paths --path notes.md", "git for-each-ref refs/joyfillia",
    "git -C . prune", "ls && git prune", "git.exe gc --prune=now", "git show refs/joyfillia/unsaved:draft.txt",
    "git branch -f x refs/joyfillia/unsaved", "git -c gc.pruneExpire=now gc --prune",
]
_ORDINARY_GIT = [
    "git gc", "git gc --auto", "git reflog", "git reflog show", "git update-ref refs/heads/work HEAD", "git log",
    "git commit -m 'save'", "git fetch --prune", "git remote prune origin", "git worktree prune", "git status",
]


@pytest.mark.parametrize("command", _WIPES, ids=[f"wipe{number}" for number in range(len(_WIPES))])
def test_108_a_git_command_that_can_wipe_the_wall_is_held_on_the_history_card(at_work, command):
    found = guard.folder_rules.outside("terminal", {"command": command}, base=str(at_work), resolve=whole(str(at_work)),
                                       workspaces=[("MenyaAI", str(at_work))])
    assert found is not None and found.history, command

    answer = run(command)

    assert answer["action"] == "approve", command
    assert "hidden history of this folder" in answer["message"], command


@pytest.mark.parametrize("command", _ORDINARY_GIT, ids=[f"ordinary{number}" for number in range(len(_ORDINARY_GIT))])
def test_108_ordinary_git_work_is_not_held_by_the_wall_s_rule(at_work, command):
    assert guard.folder_rules.outside("terminal", {"command": command}, base=str(at_work), resolve=whole(str(at_work)),
                                      workspaces=[("MenyaAI", str(at_work))]) is None, command


def test_108_a_file_step_into_the_hidden_saves_is_held_already(at_work):
    for command in ("rm -rf .git/refs/joyfillia", "rm .git/refs/joyfillia/unsaved"):
        answer = run(command)
        assert answer["action"] == "approve" and "hidden history of this folder" in answer["message"], command


@pytest.mark.parametrize("nobody", ["_unattended", "_approvals_off"])
def test_108_a_wipe_of_the_wall_is_refused_where_nobody_can_answer(at_work, monkeypatch, nobody):
    monkeypatch.setattr(guard, nobody, lambda: True)

    answer = run("git update-ref -d refs/joyfillia/unsaved")

    assert answer["action"] == "block" and "hidden history" in answer["message"]


# ── brief 108: what the hidden save could not hold is noted; a save that goes on asks once ──


def notes_of(root: Path, kind: str) -> list[str]:
    return [line["operation"] for line in problems(root) if line["error"] == kind]


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="a mode of 000 shuts nobody out on Windows or for root")
def test_108_a_file_git_cannot_read_does_not_make_the_step_ask_and_is_noted_by_name(at_work, root):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    shut = at_work / "shut.txt"
    shut.write_text("nobody may read this", encoding="utf-8")
    shut.chmod(0)
    try:
        assert run("ls") is None
        assert run("ls", "t2") is None
    finally:
        shut.chmod(0o644)

    assert shelf("draft.txt") == "never saved"
    [noted] = notes_of(root, "NotRead")
    assert "1 file" in noted and "shut.txt" in noted


def test_108_files_over_the_largest_size_are_noted_by_name_and_the_step_does_not_ask(at_work, root, monkeypatch):
    monkeypatch.setattr(history, "UNSAVED_LARGEST", 100)
    (at_work / "film.mov").write_bytes(b"x" * 200)
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    assert run("ls") is None

    assert shelf("draft.txt") == "never saved"
    [noted] = notes_of(root, "TooBig")
    assert "1 file" in noted and "film.mov" in noted


def test_108_at_most_ten_names_are_noted(at_work, root, monkeypatch):
    monkeypatch.setattr(history, "UNSAVED_LARGEST", 100)
    for number in range(12):
        (at_work / f"film{number:02}.mov").write_bytes(b"x" * 200)

    assert run("ls") is None

    [noted] = notes_of(root, "TooBig")
    assert "12 files" in noted and "film09.mov" in noted and "film10.mov" not in noted


def test_108_nested_histories_past_the_most_are_noted_by_name(at_work, root, monkeypatch):
    monkeypatch.setattr(history, "UNSAVED_NESTED", 1)
    for name in ("one", "two"):
        (at_work / name).mkdir()
        subprocess.run(["git", "-C", str(at_work / name), "init", "-q"], check=True, stdin=subprocess.DEVNULL)
        (at_work / name / "x.txt").write_text(name, encoding="utf-8")

    assert run("ls") is None

    [noted] = notes_of(root, "TooManyNested")
    assert "two" in noted


def test_108_a_save_that_goes_on_asks_once_and_the_next_step_finds_it_and_does_not_ask(at_work, root, monkeypatch):
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0)

    first = run("ls")

    assert first["action"] == "approve" and actions.UNKEPT in first["message"]
    place = guard._folder() / "unsaved" / "1"
    for _ in range(300):
        if not history.keeping(place):
            break
        __import__("time").sleep(0.1)
    monkeypatch.setattr(history, "UNSAVED_SECONDS", HELD)  # the next step waits for the save that went on
    assert run("ls", "t2") is None
    assert shelf("draft.txt") == "never saved"


def test_108_a_plain_delete_of_an_unsaved_file_in_a_nested_history_does_not_ask(at_work):
    proj = at_work / "proj"
    proj.mkdir()
    subprocess.run(["git", "-C", str(proj), "init", "-q"], check=True, stdin=subprocess.DEVNULL)
    (proj / "new.txt").write_text("never saved", encoding="utf-8")

    assert run("rm proj/new.txt") is None
    assert subprocess.run(["git", "-C", str(proj), "cat-file", "-e", f"{history.UNSAVED}:new.txt"],
                          capture_output=True, stdin=subprocess.DEVNULL, check=False).returncode == 0



# ── brief 108, send back 1 (review 114, block 3): no fail-open ────────────────


@pytest.mark.parametrize("nobody", ["_unattended", "_approvals_off"])
def test_108b_a_versions_wall_that_fails_is_refused_where_nobody_can_answer(at_work, monkeypatch, nobody):
    def broken(*_args, **_kwargs):
        raise OSError("the disk is full")

    no_history(at_work)
    monkeypatch.setattr(guard.version_rules, "keep_unsaved", broken)
    monkeypatch.setattr(guard, nobody, lambda: True)

    assert run("ls") == {"action": "block", "message": actions.refusal("delete")}


def test_108b_a_hidden_save_that_answers_nothing_for_a_history_falls_back_and_a_failure_there_asks(at_work, monkeypatch):
    def broken(*_args, **_kwargs):
        raise ValueError("cannot walk")

    monkeypatch.setattr(guard.history, "keep_unsaved", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(guard.version_rules, "keep_unsaved", broken)

    answer = run("ls")

    assert answer["action"] == "approve" and actions.UNKEPT in answer["message"]


# ── brief 108, send back 1 (review 114, block 2): ordinary harmless commands do not ask ──

_REVIEW_114_ASKED = [
    "rm -rf node_modules", "rm -rf dist", "rm -rf build", "rm -rf target", "rm -rf __pycache__", "rm -rf .next",
    "Remove-Item -Recurse -Force node_modules", "Remove-Item -Recurse -Force dist", "del /s /q build",
    "rmdir /s /q dist", "rm temp.log", "rm -f *.pyc", "pip install -e .", "npx vitest",
]


@pytest.fixture
def shop(at_work):
    """MenyaAI as an ordinary project: its saved rules ignore build output, and the output is there, with a
    real-sized `node_modules` (more files than a delete looks through) and its own `vitest`."""
    (at_work / ".gitignore").write_text(
        "node_modules/\ndist/\nbuild/\ntarget/\n__pycache__/\n.next/\n*.pyc\n*.log\n", encoding="utf-8")
    (at_work / "pyproject.toml").write_text("[project]\nname = 'menya'\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(at_work), "add", ".gitignore", "pyproject.toml"], check=True, stdin=subprocess.DEVNULL)
    subprocess.run(["git", "-C", str(at_work), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "rules"],
                   check=True, stdin=subprocess.DEVNULL)
    for package in range(30):
        here = at_work / "node_modules" / f"p{package}"
        here.mkdir(parents=True)
        for number in range(100):
            (here / f"f{number}.js").write_text("x", encoding="utf-8")
    (at_work / "node_modules" / ".bin").mkdir()
    (at_work / "node_modules" / ".bin" / "vitest").write_text("#!/bin/sh\n", encoding="utf-8")
    for name in ("dist/app.js", "build/out.o", "target/debug/app", "__pycache__/a.cpython-312.pyc", ".next/cache.json",
                 "temp.log", "a.pyc", "b.pyc"):
        (at_work / name).parent.mkdir(parents=True, exist_ok=True)
        (at_work / name).write_text(name, encoding="utf-8")
    return at_work


def test_108b_of_sixty_six_ordinary_harmless_commands_at_most_two_ask(shop, one_save):
    table = _REVIEW_114_ASKED + _ORDINARY
    assert len(table) >= 66

    asked = [command[:60] for number, command in enumerate(table)
             if command not in _MODULES and run(command, f"t{number}") is not None]

    assert len(asked) <= 2, asked  # the three lines of `python3 -m` ask on the reader's card (`_MODULES`)
    assert not set(asked) & set(_REVIEW_114_ASKED), asked


def test_108b_a_secret_the_saved_rules_ignore_still_asks(shop):
    (shop / ".env").write_text("KEY=x", encoding="utf-8")
    with open(shop / ".gitignore", "a", encoding="utf-8") as rules:
        rules.write(".env\n")
    subprocess.run(["git", "-C", str(shop), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "env"],
                   check=True, stdin=subprocess.DEVNULL)
    assert history.regenerable(str(shop), [".env", "temp.log"]) == {"temp.log"}  # ignored by the saved rules

    assert run("rm .env")["action"] == "approve"


def test_108b_an_ignored_folder_with_a_secret_inside_still_asks(shop):
    (shop / "dist" / ".env.local").write_text("KEY=x", encoding="utf-8")

    assert run("rm -rf dist")["action"] == "approve"


def test_108b_a_path_only_the_unsaved_rules_hide_still_asks(shop):
    with open(shop / ".gitignore", "a", encoding="utf-8") as rules:
        rules.write("photos/\n")
    (shop / "photos").mkdir()
    (shop / "photos" / "cake.raw").write_bytes(b"\x00" * 10)
    history.UNSAVED_LARGEST, largest = 5, history.UNSAVED_LARGEST  # so the hidden save cannot hold it either
    try:
        assert run("rm -rf photos")["action"] == "approve"
    finally:
        history.UNSAVED_LARGEST = largest


def test_108b_without_a_history_dependency_folders_do_not_ask_but_a_secret_in_one_does(at_work):
    no_history(at_work)
    (at_work / "node_modules" / "p").mkdir(parents=True)
    for number in range(2500):
        (at_work / "node_modules" / "p" / f"f{number}.js").write_text("x", encoding="utf-8")

    assert run("rm -rf node_modules") is None
    (at_work / "node_modules" / "p" / ".env").write_text("KEY=x", encoding="utf-8")
    assert run("rm -rf node_modules", "t2")["action"] == "approve"


def test_108b_pip_installing_the_folder_itself_does_not_ask_but_a_package_from_the_web_does(at_work):
    for command in ("pip install -e .", "pip install .", "pip3 install --editable ./"):
        assert run(command) is None, command
    assert _module_card(run("python -m pip install -e .", "t2"))  # `-m pip`: a module not read (`_MODULES`)
    for command in ("pip install requests", "pip install -e . requests", "pip install -r requirements.txt",
                    "pip install -e git+https://example.com/x.git#egg=x"):
        assert run(command)["action"] == "approve", command


# ── brief 108, send back 2 (review 117) ──────────────────────────────────────


@pytest.fixture
def gone(root, tmp_path):
    """A second Workspace, "Gone", whose folder was moved away."""
    folder = tmp_path / "Gone"
    folder.mkdir()
    store = BrainStore(root / "joybot")
    store.create_workspace("Gone", folder=str(folder))
    store.close()
    folder.rmdir()
    return folder


@pytest.mark.parametrize("command", ["python script.py", "npm test", "npm run build", "make", "cd .. && ls"],
                         ids=["python", "npm-test", "npm-build", "make", "cd-up"])
def test_108c_a_workspace_whose_folder_is_gone_is_left_out_of_the_wall_without_a_card(at_work, gone, command):
    (at_work / "script.py").write_text("print(1)", encoding="utf-8")
    (at_work / "draft.txt").write_text("never saved", encoding="utf-8")

    answer = run(command)

    if command.startswith("cd .."):
        # Leaving the folder is the folder's own hold (stage 3), with or without "Gone"; the wall adds nothing.
        assert actions.UNKEPT not in answer["message"] and "Gone" not in answer["message"]
    else:
        assert answer is None
    assert shelf("draft.txt") == "never saved"
