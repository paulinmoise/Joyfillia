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


def test_reading_is_not_this_rules_to_judge(cakes, tmp_path):
    workspaces = [("Cakes", str(cakes))]

    assert check("read_file", {"path": str(tmp_path / "other.txt")}, cakes, workspaces) is None


# ── commands ───────────────────────────────────────────────────────────────────


def paths(command, base, **more):
    return folder.command_paths({"command": command, **more}, str(base))


def test_a_command_that_stays_in_the_folder_names_no_place(cakes):
    for command in ("ls", "npm install", "python build.py --out site", "mkdir site/img && touch site/img/a.txt", "echo hi > notes.txt", "rmdir /S /Q old", "cd site && ls"):
        assert paths(command, cakes) == [], command


def test_a_command_names_the_place_it_writes_to_through_an_arrow(cakes, tmp_path):
    out = tmp_path / "elsewhere" / "out.txt"

    assert paths(f"echo x > {out}", cakes) == [os.path.normpath(str(out))]
    assert paths(f"echo x >>{out}", cakes) == [os.path.normpath(str(out))]
    assert paths(f'dir 2>"{out}"', cakes) == [os.path.normpath(str(out))]
    assert paths("build > /dev/null 2>&1", cakes) == []


def test_a_command_names_the_places_a_changing_program_is_pointed_at(cakes, tmp_path):
    other = tmp_path / "other"

    assert paths(f"rm -rf {other}", cakes) == [os.path.normpath(str(other))]
    assert paths(f"Remove-Item -Recurse '{other}'", cakes) == [os.path.normpath(str(other))]
    assert paths("cp site/a.html ../a.html", cakes) == [os.path.normpath(str(cakes.parent / "a.html"))]
    assert paths("ls && mv notes.txt ~/notes.txt", cakes) == [os.path.normpath(os.path.join(os.path.expanduser("~"), "notes.txt"))]


def test_a_command_that_moves_the_work_elsewhere_names_where(cakes, tmp_path):
    assert paths(f"cd {tmp_path} && npm install", cakes) == [os.path.normpath(str(tmp_path))]
    assert paths("ls", cakes, workdir=str(tmp_path)) == [os.path.normpath(str(tmp_path))]
    assert paths("ls", cakes, workdir=str(cakes / "site")) == [os.path.normpath(str(cakes / "site"))]


def test_a_command_that_only_reads_from_outside_names_no_place(cakes, tmp_path):
    assert paths(f"cat {tmp_path / 'other.txt'}", cakes) == []
    assert paths(f"python {tmp_path / 'tool.py'} --fast", cakes) == []
    assert paths("curl https://example.com/a/../b", cakes) == []


def test_a_command_is_held_when_a_place_it_names_is_outside_the_folder(cakes, tmp_path):
    workspaces = [("Cakes", str(cakes))]
    found = folder.outside("terminal", {"command": f"echo x > {tmp_path / 'other.txt'}"}, base=str(cakes), resolve=whole(str(cakes)), workspaces=workspaces)

    assert found is not None and found.workspace == "Cakes" and found.path == os.path.normpath(str(tmp_path / "other.txt"))
    assert "outside that folder" in found.explained()
    assert folder.outside("terminal", {"command": "echo x > site/a.txt"}, base=str(cakes), resolve=whole(str(cakes)), workspaces=workspaces) is None
    assert folder.outside("terminal", {"command": f"rm {tmp_path / 'x'}"}, base=str(tmp_path), resolve=whole(str(tmp_path)), workspaces=workspaces) is None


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


def test_the_guard_asks_the_owner_before_a_file_tool_changes_a_file_outside_it(at_work, tmp_path, root):
    answer = write(tmp_path / "elsewhere.txt")

    assert answer["action"] == "approve"
    card = answer["message"].split("\n")
    assert card[0] == "JoyBot: outside the Workspace's folder"
    assert card[1] == f"Change {os.path.normpath(str(tmp_path / 'elsewhere.txt'))}"
    assert 'the Workspace "Cakes"' in card[2]
    store = BrainStore(root / "joybot")
    [request] = part("books").Books(store).requests(waiting=True)
    store.close()
    assert (request.kind, request.detail["to"]) == ("folder", os.path.normpath(str(tmp_path / "elsewhere.txt")))
    assert card[-1] == f"Request {request.id}"


def test_the_guard_asks_before_a_command_that_writes_outside_the_folder(at_work, tmp_path):
    command = f"echo x > {tmp_path / 'elsewhere.txt'}"
    answer = guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id="t5", session_id="s1")

    assert answer["action"] == "approve"
    assert answer["message"].startswith("JoyBot: outside the Workspace's folder\nChange ")


def test_a_change_outside_the_folder_is_refused_where_nobody_can_be_asked(at_work, tmp_path, root, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)

    answer = write(tmp_path / "elsewhere.txt")

    assert answer["action"] == "block"
    assert answer["message"].startswith('JoyBot: this work is in the Workspace "Cakes"')
    store = BrainStore(root / "joybot")
    books = part("books").Books(store)
    assert books.requests(waiting=True) == []
    [request] = books.requests(waiting=False, limit=5)
    store.close()
    assert (request.kind, request.outcome) == ("folder", "unattended")


def test_after_a_declined_change_the_agent_is_told_it_may_ask_again(at_work, tmp_path):
    write(tmp_path / "elsewhere.txt")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")

    said = guard.before_turn(session_id="s1", user_message="do it after all")

    assert said == {"context": guard.CHANGE_AGAIN}


# ── read only ──────────────────────────────────────────────────────────────────


def set_reads_only(root, agent="frank", on=True):
    store = BrainStore(root / "joybot")
    part("books").Books(store).set_setting(guard.reads_only_key(agent), "1" if on else None)
    store.close()


def test_an_agent_set_to_read_only_changes_nothing(at_work, cakes, root):
    set_reads_only(root)

    for tool_name, args in (
        ("write_file", {"path": "site/index.html", "content": "x"}),
        ("patch", {"mode": "replace", "path": "a.txt", "old_string": "x", "new_string": "y"}),
        ("terminal", {"command": "ls"}),
        ("execute_code", {"code": "1"}),
        ("a_tool_nobody_has_heard_of", {}),
    ):
        answer = guard.before_tool(tool_name=tool_name, args=args, tool_call_id="t1", session_id="s1")
        assert answer == {"action": "block", "message": guard.READS_ONLY}, tool_name


def test_an_agent_set_to_read_only_still_reads_searches_and_remembers(at_work, cakes, root):
    set_reads_only(root)

    for tool_name, args in (("read_file", {"path": "a.txt"}), ("search_files", {"pattern": "x"}), ("web_search", {"query": "x"}), ("brain_search", {"query": "x"}), ("clarify", {"question": "?"})):
        assert guard.before_tool(tool_name=tool_name, args=args, tool_call_id="t1", session_id="s1") is None, tool_name


def test_read_only_is_one_agents_and_can_be_taken_back(at_work, cakes, root):
    set_reads_only(root, agent="shema")
    assert write(cakes / "a.txt") is None

    set_reads_only(root)
    assert write(cakes / "a.txt")["action"] == "block"
    set_reads_only(root, on=False)
    assert write(cakes / "a.txt") is None


def test_the_guard_holds_nothing_for_work_outside_every_workspace(at_work, tmp_path):
    at_work["base"] = str(tmp_path)

    assert write(tmp_path / "anywhere.txt") is None


def test_the_guard_does_not_judge_reading_or_a_command_that_stays_inside_by_this_rule(at_work, tmp_path):
    assert guard.before_tool(tool_name="read_file", args={"path": str(tmp_path / "x.txt")}, tool_call_id="t1", session_id="s1") is None
    assert guard.before_tool(tool_name="terminal", args={"command": "ls"}, tool_call_id="t2", session_id="s1") is None


def test_a_rule_that_cannot_be_checked_holds_nothing_and_is_noted(at_work, tmp_path, root, monkeypatch):
    def gone(task_id):
        raise ImportError("the file tools moved")

    monkeypatch.setattr(guard.folder_rules, "hermes_base", gone)

    assert write(tmp_path / "elsewhere.txt") is None
    noted = (root / "joybot" / "problems.jsonl").read_text(encoding="utf-8")
    assert "hold the Workspace's folder" in noted


# ── earlier versions ───────────────────────────────────────────────────────────


def test_the_guard_keeps_what_a_file_held_before_a_file_tool_changes_it(at_work, cakes, root):
    (cakes / "prices.txt").write_text("June", encoding="utf-8")

    assert write(cakes / "prices.txt") is None
    assert write(cakes / "new.txt") is None

    versions = part("versions")
    [kept] = versions.listed(root / "joybot", 1, "prices.txt")
    assert versions.read(root / "joybot", 1, "prices.txt", kept["id"])["text"] == "June"
    assert versions.listed(root / "joybot", 1, "new.txt") == []
