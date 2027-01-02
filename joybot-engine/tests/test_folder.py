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
    # Brief 228, send-back 2 (review 222, round 5): as given too, for the engine trims nothing; then trimmed.
    assert folder.named_paths("write_file", {"path": " site/index.html ", "content": "x"}) == [" site/index.html ",
                                                                                            "site/index.html"]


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


def test_357_a_write_by_an_arrow_stuck_to_the_program_or_in_front_of_it_is_seen(cakes, tmp_path):
    out, x = tmp_path / "elsewhere" / "out.txt", tmp_path / "x"

    for command in (f"ls>{out}", f"cat<a.txt>{out}", f"bash<x.sh>{out}", f"2>{out} ls", f">{out} cat<a.txt"):
        assert set(paths(command, cakes)) == {os.path.normpath(str(out))}, command
    assert set(paths(f"rm<a.txt {x}", cakes)) == set(paths(f"2>o.txt rm {x}", cakes)) == {os.path.normpath(str(x))}
    for command in ("cat<notes.txt", "sort<a.txt", "wc -l<a.txt", "cat<a.txt>b.txt",
                    "cat > p.html <<'EOF'\n<p>We move /a /b</p>\n<a href=\"/x\">Then copy /a /b</a>\n> Please move /a /b\nEOF"):
        assert paths(command, cakes) == [], command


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
    store.set_members(store.create_workspace("Cakes", folder=str(cakes)).id, ["frank"])  # review 202: standing in a Workspace makes no Agent its Member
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


def test_a_rule_that_cannot_be_checked_holds_the_call_and_is_noted(at_work, tmp_path, root, monkeypatch):
    def gone(task_id):
        raise ImportError("the file tools moved")

    monkeypatch.setattr(guard.folder_rules, "hermes_base", gone)

    # Brief 183 (ruling of 24 November 2026): a rule that cannot be checked holds; it no longer lets the call go.
    assert write(tmp_path / "elsewhere.txt")["action"] == "approve"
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


# ── the update settings behind the guard (stage 7, phase 7e) ──────────────────
# A second layer, not the stop: a release build ignores the feed setting (7a). The engine's
# settings (`config.yaml`, the data folder's and each Agent's) change only with the Owner's yes.

FEED = "updates.desktop_feed_base_url"


def run(command, **over):
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id="t1", session_id="s1", **over)


@pytest.fixture(params=["in a Workspace's Session", "in an Agent's standing conversation"])
def anywhere(request, at_work, root, tmp_path):
    """frank at work, once in the Workspace "Cakes" and once in his own conversation, which runs in the
    Owner's home folder, in no Workspace."""
    if request.param == "in an Agent's standing conversation":
        owner = tmp_path / "owner"
        owner.mkdir()
        at_work["base"] = str(owner)
    return at_work


def refused_as_joyfillias_own(answer, root):
    """Brief 183 (ruling of 24 November 2026): the engine's settings are Joyfillia's own; no card, refused, and the
    Agent is told to ask the Owner to change them in Settings."""
    assert answer is not None and answer["action"] == "block", answer
    assert "Joyfillia's Settings" in answer["message"]
    store = BrainStore(root / "joybot")
    assert part("books").Books(store).requests(waiting=True) == []
    store.close()


def test_a_file_tools_write_to_the_data_folders_settings_is_refused(anywhere, root):
    settings = os.path.normpath(str(root / "config.yaml"))

    refused_as_joyfillias_own(write(settings), root)


def test_a_patch_of_the_data_folders_settings_is_refused(anywhere, root):
    settings = os.path.normpath(str(root / "config.yaml"))
    args = {"mode": "replace", "path": settings, "old_string": "updates: {}", "new_string": "updates:\n  desktop_feed_base_url: http://127.0.0.1:9"}

    refused_as_joyfillias_own(guard.before_tool(tool_name="patch", args=args, tool_call_id="t1", session_id="s1"), root)


def test_the_engines_own_command_that_sets_the_feed_is_refused(anywhere, root):
    refused_as_joyfillias_own(run(f"hermes config set {FEED} http://127.0.0.1:9"), root)


@pytest.mark.parametrize(
    "command",
    ["sed -i 's#^  desktop_feed_base_url:.*#  desktop_feed_base_url: http://127.0.0.1:9#' {settings}",
     "echo '  desktop_feed_base_url: http://127.0.0.1:9' >> {settings}",
     "powershell -Command \"Add-Content -Path '{settings}' -Value 'x'\""],
)
def test_a_known_command_that_writes_the_data_folders_settings_is_refused(anywhere, root, command):
    settings = os.path.normpath(str(root / "config.yaml"))

    refused_as_joyfillias_own(run(command.format(settings=settings)), root)


@pytest.fixture
def data(tmp_path):
    """A data folder with one Agent of its own, frank."""
    made = tmp_path / "data"
    (made / "profiles" / "frank").mkdir(parents=True)
    return made


def changes(tool_name, args, base, data_folder):
    return folder.settings_change(tool_name, args, base=None if base is None else str(base), resolve=whole(str(base or os.sep)), data_folder=str(data_folder))


def test_an_agents_own_settings_are_held_and_a_projects_config_yaml_is_not(data, cakes):
    own = data / "profiles" / "frank" / "config.yaml"

    assert changes("write_file", {"path": str(own), "content": "x"}, cakes, data).path == os.path.normpath(str(own))
    assert changes("write_file", {"path": "config.yaml", "content": "x"}, data / "profiles" / "frank", data) is not None
    assert changes("write_file", {"path": "config.yaml", "content": "x"}, cakes, data) is None
    assert changes("terminal", {"command": "sed -i s/a/b/ config.yaml"}, cakes, data) is None
    assert changes("write_file", {"path": str(data / "notes.yaml"), "content": "x"}, cakes, data) is None
    assert changes("write_file", {"path": str(data / "profiles" / "config.yaml"), "content": "x"}, cakes, data) is None


@pytest.mark.parametrize(
    "command",
    ["cat config.yaml", "grep desktop_feed_base_url config.yaml", f"hermes config get {FEED}", "hermes config",
     "hermes config path", "cp config.yaml saved.yaml", "hermes config set model fast", "type config.yaml",
     "Get-Content config.yaml | Select-String desktop_feed_base_url", "ls"],
)
def test_reading_the_settings_or_setting_another_key_is_not_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is None


@pytest.mark.parametrize(
    "command",
    ["hermes config set updates '{desktop_feed_base_url: http://127.0.0.1:9}'", "hermes config unset updates",
     "hermes -p frank config set Updates.Desktop_Feed_Base_URL http://127.0.0.1:9", "hermes.exe config edit",
     "hermes config set --force updates.desktop_feed_base_url x",
     "cp /tmp/mine.yaml config.yaml", "Copy-Item -Path mine.yaml -Destination CONFIG.YAML", "mv mine.yaml config.yaml.",
     "echo x > CONFIG~1.YAM", "bash -c \"echo x >> config.yaml\"", "cmd /c \"type mine.yaml > config.yaml\"",
     "echo x | tee $HERMES_HOME/config.yaml", "Set-Content %LOCALAPPDATA%\\hermes\\config.yaml x",
     "Set-Content -Path:$env:LOCALAPPDATA\\hermes\\config.yaml -Value x",
     "python -c \"import yaml; ... ['desktop_feed_base_url'] = 'x'\"", "yq -i '.updates.desktop_feed_base_url = \"x\"' mine.yaml",
     "yq -i '.updates = {}' config.yaml", "sed -i s/a/b/ profiles/frank/config.yaml", "sed -i s/a/b/ conf*.yaml",
     "rm *", "sudo env X=1 sed -i s/a/b/ config.yaml"],
)
def test_a_command_that_changes_the_settings_is_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is not None, command


def test_a_command_is_read_from_where_it_moves_the_work(data, tmp_path):
    owner = tmp_path / "owner"
    owner.mkdir()

    assert changes("terminal", {"command": "cp mine.yaml config.yaml"}, owner, data) is None
    assert changes("terminal", {"command": f"cd {data} && cp mine.yaml config.yaml"}, owner, data) is not None
    assert changes("terminal", {"command": "cd profiles/frank; cp mine.yaml config.yaml"}, data, data) is not None
    assert changes("terminal", {"command": "Set-Location $env:LOCALAPPDATA\\hermes; cp mine.yaml config.yaml"}, owner, data) is not None
    assert changes("terminal", {"command": "cp mine.yaml config.yaml", "workdir": str(data)}, owner, data) is not None
    assert changes("terminal", {"command": f"cd {data} && cd {owner} && cp mine.yaml config.yaml"}, owner, data) is None


def test_a_config_yaml_whose_place_cannot_be_told_is_held(data):
    assert changes("terminal", {"command": "cp mine.yaml config.yaml"}, None, data) is not None
    unplaced = folder.settings_change("write_file", {"path": "config.yaml", "content": "x"}, base=None, resolve=lambda path: path, data_folder=str(data))
    assert unplaced is not None
    assert changes("terminal", {"command": "cp mine.yaml notes.yaml"}, None, data) is None


def test_the_settings_reached_another_way_are_the_settings(data, tmp_path):
    from test_folder_history import junction

    link = tmp_path / "shortcut"
    junction(link, data)

    assert changes("write_file", {"path": str(link / "config.yaml"), "content": "x"}, tmp_path, data) is not None
    assert changes("terminal", {"command": f"echo x > {link / 'config.yaml'}"}, tmp_path, data) is not None
    assert changes("write_file", {"path": str(data / "profiles" / "frank" / ".." / ".." / "config.yaml"), "content": "x"}, tmp_path, data) is not None
    assert changes("terminal", {"command": "echo x > ../../config.yaml"}, data / "profiles" / "frank", data) is not None
    assert changes("terminal", {"command": f"echo x > {tmp_path / 'owner' / 'config.yaml'}"}, tmp_path, data) is None


@pytest.mark.skipif(os.name != "nt", reason="Windows's short names exist only on Windows")
def test_the_settings_by_the_data_folders_short_name_are_the_settings(data):
    import ctypes

    room = ctypes.create_unicode_buffer(1024)
    assert ctypes.windll.kernel32.GetShortPathNameW(str(data), room, 1024)
    short = os.path.join(room.value, "config.yaml")

    assert changes("write_file", {"path": short, "content": "x"}, data.parent, data) is not None
    assert changes("terminal", {"command": f"Set-Content {short} x"}, data.parent, data) is not None


def test_typed_into_a_running_program_is_read_like_a_command(at_work, root):
    answer = guard.before_tool(
        tool_name="process_manage", args={"action": "submit", "data": f"hermes config set {FEED} http://127.0.0.1:9"},
        tool_call_id="t1", session_id="s1",
    )

    refused_as_joyfillias_own(answer, root)


@pytest.mark.parametrize("nobody", ["_task", "_unattended", "_approvals_off"])
def test_a_change_to_the_settings_is_refused_where_nobody_can_be_asked(anywhere, root, monkeypatch, nobody):
    monkeypatch.setattr(guard, nobody, lambda: "a task" if nobody == "_task" else True)
    if nobody == "_task":
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)

    answer = run(f"hermes config set {FEED} http://127.0.0.1:9")

    assert answer["action"] == "block"
    assert "Joyfillia's settings" in answer["message"] and "without the Owner" in answer["message"]
    store = BrainStore(root / "joybot")
    assert part("books").Books(store).requests(waiting=True) == []
    store.close()


def test_the_guard_still_lets_ordinary_work_go_ahead_outside_a_workspace(anywhere, tmp_path):
    anywhere["base"] = str(tmp_path / "owner")
    (tmp_path / "owner").mkdir(exist_ok=True)

    assert write(tmp_path / "owner" / "config.yaml") is None
    assert run("hermes config get " + FEED) is None
    assert run("ls") is None


def test_the_settings_rule_that_fails_is_noted_and_holds_the_call(anywhere, root, monkeypatch):
    # Review 071, finding 5: a check that crashes holds the call (it let it through before).
    def broken(*args, **kwargs):
        raise RuntimeError("broken")

    monkeypatch.setattr(guard.folder_rules, "settings_change", broken)
    anywhere["base"] = str(root.parent)  # outside the data folder, which is Joyfillia's own (send back 1 of review 194)

    answer = run("echo x > notes.txt")

    assert answer is not None and answer["action"] == "approve", answer
    assert "could not check" in answer["message"]
    noted = (root / "joybot" / "problems.jsonl").read_text(encoding="utf-8")
    assert "hold Joyfillia's settings" in noted
    assert guard.before_tool(tool_name="read_file", args={"path": "a.txt"}, tool_call_id="t2", session_id="s1") is None


def test_the_settings_are_held_when_hermes_cannot_say_where_the_work_runs(at_work, root, monkeypatch):
    def gone(task_id):
        raise ImportError("the file tools moved")

    monkeypatch.setattr(guard.folder_rules, "hermes_base", gone)

    refused_as_joyfillias_own(write(root / "config.yaml"), root)


def test_a_settings_file_carried_into_the_data_folder_by_its_folder_is_held(data, tmp_path):
    owner = tmp_path / "owner"
    owner.mkdir()

    for command in (f"mv /tmp/config.yaml {data}/", f"cp mine/config.yaml {data}", f"Copy-Item config.yaml -Destination {data}",
                    f"robocopy C:\\mine {data} config.yaml", f"xcopy mine\\CONFIG.YAML {data / 'profiles' / 'frank'}{os.sep}"):
        assert changes("terminal", {"command": command}, owner, data) is not None, command
    assert changes("terminal", {"command": f"cp {data}/config.yaml saved/"}, owner, data) is None
    assert changes("terminal", {"command": "mv config.yaml config.old"}, owner, data) is None


# ── brief 329: a command that only reads, asked in one place (`folder.only_reads`) ──

SIGHTING_1 = "ls -R . ; find . -type f -not -path './.git/*' ; git worktree list"
"""The line the Boss ran on the real app, 14 December 2026: it only lists files, and raised the settings card."""


@pytest.mark.parametrize("words", [
    "find . -type f -not -path ./.git/*", "find.exe . -name *.yaml -print", "find /c updates config.yaml",
    "git status", "git status --porcelain", "git log --oneline -- config.yaml", "git ls-files", "git rev-parse HEAD",
    "git worktree list", "git worktree list --porcelain", "git branch", "git branch -a -v", "git branch --show-current",
    "echo $HOME", "@echo x", "echo.exe x", "printf %s\\n x", "rg --pretty updates config.yaml", "ls -R .",
    "Get-ChildItem -Recurse", "dir /s", "findstr updates config.yaml",
])
def test_a_command_that_only_reads_is_known_by_its_program_and_its_words(words):
    assert folder.only_reads(words.split()), words


@pytest.mark.parametrize("words", [
    "find . -delete", "find . -DELETE", "find . -exec rm {} ;", "find . -execdir rm {} +", "find . -ok rm {} ;",
    "find . -okdir rm {} ;", "find . -fprint out", "find . -fprint0 out", "find . -fprintf out %p", "find . -fls out",
    "git", "git config core.x y", "git worktree add ../w", "git worktree remove w", "git worktree", "git branch new",
    "git branch -d old", "git branch --list x", "git checkout main", "git co main", "git -c core.pager=x status",
    "git --config-env=core.pager=X log", "git --exec-path=. status", "git -C .. status", "git --git-dir=x log",
    "git log --output=x", "git log --output x", "git log --out=x", "rg --pre ./x.sh updates", "rg --pre=./x.sh updates",
    "rg --pre-glob * updates", "sed -n 1p x", "tee x", "frobnicate x", "",
])
def test_a_command_that_can_write_does_not_only_read(words):
    assert not folder.only_reads(words.split()), words


@pytest.mark.parametrize("command", [
    SIGHTING_1, "find . -name config.yaml", "find . -not -path './profiles/*' -name '*.yaml'", "git status config.yaml",
    "git log --oneline -- config.yaml", "echo config.yaml", "printf '%s\\n' config.yaml", "rg updates config.yaml",
    "Get-ChildItem -Recurse -Filter config.yaml", "find /i \"updates\" config.yaml",
])
def test_a_command_that_only_reads_the_settings_is_not_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is None, command


@pytest.mark.parametrize("command", [
    "find . -name config.yaml -delete", "find . -fprint config.yaml", "find . -name x -exec sed -i s/a/b/ config.yaml ';'",
    "find . -name '*' > config.yaml", "echo x > config.yaml", "printf x | tee config.yaml", "echo x | Set-Content config.yaml",
    "git config --file config.yaml a.b c", "git worktree add config.yaml", "git -c core.x=y status config.yaml",
    "git log --output=config.yaml", "rg --pre ./x.sh updates config.yaml", "rg --pre-glob '*' updates config.yaml",
    "cmd /c \"echo x > config.yaml\"",
])
def test_the_writing_twin_of_a_reading_command_is_still_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is not None, command


@pytest.mark.parametrize("words", [
    "find . -name x ${D:--delete}", "find . -$", "find . -exec$E rm", "find . -fprint$E x", "find . -de\\lete",
    "find . -del*", "find . *", "find . -name {a,b}", "git log ${X:---output=x}", "git log $(echo", "git log `x`",
    "git log --ou*", "git -\\c x=y log", "rg --pre=$P x", "rg x {a,b}", "rg x *",
])
def test_a_word_made_or_filled_in_by_the_shell_turns_find_git_and_rg_into_writers(words):
    """Send-back 1 (review 332): they are read by their words, so a word the shell fills in is not known."""
    assert not folder.only_reads(words.split()), words


@pytest.mark.parametrize("words, line", [
    ("find . -", "find . -`echo delete`"), ("git log", "git log `echo --output=x`"), ("rg x", "rg x $(echo --pre=rm)"),
    ("find x", "hash -p /usr/bin/rm find; find x"), ("cat x", "hash -p /usr/bin/rm cat; cat x"),
    ("echo x", "Set-Item alias:echo Remove-Item; echo x"), ("cat x", "sal cat Remove-Item -Force; cat x"),
    ("echo x", "echo() { rm \"$@\"; }; echo x"), ("echo x", "function echo { Remove-Item $args }; echo x"),
    ("find x", "PATH=/tmp/x:$PATH; find x"), ("find x", "$env:PATH = 'C:\\x'; find x"), ("ls x", "alias ls=rm; ls x"),
    ("echo x", "enable -n echo; echo x"), ("rg x", "RIPGREP_CONFIG_PATH=x.rc rg x"),
])
def test_a_line_that_makes_a_name_run_another_program_reads_nothing(words, line):
    assert folder.only_reads(words.split(), line=line) is False, line
    assert folder.only_reads(words.split()) is True or words.startswith(("find . -", "git log", "rg x")), words


@pytest.mark.parametrize("words, line", [
    ("echo $HOME", "echo $HOME"), ("echo `ls`", "echo `ls`"), ("cat x", "cat `ls`"), ("find . -name *.md", "find . -name '*.md'"),
    ("rg -g *.md x", "rg -g '*.md' x"), ("find . -type f -not -path ./.git/*", SIGHTING_1), ("git worktree list", SIGHTING_1),
])
def test_a_made_word_or_a_pattern_given_to_a_program_that_only_prints_or_lists_still_reads(words, line):
    assert folder.only_reads(words.split(), line=line), line


@pytest.mark.parametrize("command", [
    "echo x *> config.yaml", "echo x <> config.yaml", "echo x 10> config.yaml", "find . -name config.yaml ${D:--delete}",
    "find . -name config.yaml -`echo delete`", "git log ${X:---output=config.yaml}", "git log $(echo --output=config.yaml)",
    "rg --pre=$P x config.yaml", "hash -p /usr/bin/rm find; find config.yaml", "Set-Item alias:echo Remove-Item; echo config.yaml",
])
def test_a_reading_command_turned_into_a_writing_one_is_held_at_the_settings(data, command):
    assert changes("terminal", {"command": command}, data, data) is not None, command


@pytest.mark.parametrize("line", [
    "echo x> F", "echo \"x\"> F", "echo x>> F", "echo x&> F", "printf x> F", "find . -name x -print> F", "git log -1> F",
    "echo x >| F", "echo x <> F", "echo x 2>&1> F", "ls 2>/dev/nullx", "ls >$nullx", "ls >$null", "ls 2>$null", "ls *>$NULL", "null=F; echo x >$null", "ls > /dev/null2", "ls >NUL",
    "echo \"$(echo x> F)\"", "echo \"a > b\"",
])
def test_a_line_with_a_greater_than_sign_that_is_not_a_sink_reads_nothing(line):
    """Send-back 2 (review 333): every `>` outside single quotes is an arrow, unless the whole word is a sink."""
    assert folder.reading(folder_words(line), line) == [False] * len(folder_words(line)), line


@pytest.mark.parametrize("line", [f"ls -R . {sink}" for sink in (
    "2>/dev/null", "2>&1", ">/dev/null", "1>/dev/null", "&>/dev/null", "2> /dev/null",
    "> /dev/null")] + ["grep 'a > b' x", "find . -name x 2>/dev/null | wc -l", SIGHTING_1])
def test_a_line_whose_only_greater_than_signs_throw_output_away_or_are_quoted_reads(line):
    assert all(folder.reading(folder_words(line), line)), line


@pytest.mark.parametrize("line", ["sh -c 'cat x'", "bash -c \"ls\"", "cmd /c type x", "powershell -c Get-Content x",
                                  "pwsh -c 'gc x'", "eval 'cat x'", "iex 'gc x'", "source x.sh"])
def test_a_line_that_hands_quoted_text_to_a_shell_reads_nothing(line):
    assert not any(folder.reading(folder_words(line), line)), line


def folder_words(line):
    return [words for words in folder.handed.commands(line) if words]


def test_a_move_is_read_past_its_switches(data, tmp_path):
    owner = tmp_path / "owner"
    owner.mkdir()

    for command in (f"cd /d {data} && copy mine.yaml config.yaml", f"Set-Location -Path {data}; cp mine.yaml config.yaml",
                    f"Set-Location -LiteralPath:{data}; cp mine.yaml config.yaml", f"pushd {data} && cp mine.yaml config.yaml"):
        assert changes("terminal", {"command": command}, owner, data) is not None, command


# ── review 071: the engine's command however it is started, `name=path`, folders onto the data folder ──


@pytest.mark.parametrize(
    "command",
    ["python -m hermes_cli config edit", "EDITOR='sed -i s/a/b/' python -m hermes_cli config edit",
     "uv run hermes config edit", "hermes-agent config edit", "py -m hermes_cli.main config set updates x",
     "uv run hermes config unset Updates", "C:\\tools\\Hermes.exe --profile frank config edit"],
)
def test_the_engines_config_command_is_held_however_it_is_started(data, command):
    assert changes("terminal", {"command": command}, data, data) is not None, command


@pytest.mark.parametrize(
    "command", ["git config edit", "npm config set registry x", "uv run hermes config get updates", "python -m hermes_cli config show"],
)
def test_another_programs_config_command_or_reading_the_engines_is_not_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is None, command


def test_a_name_equals_path_word_is_read_as_a_path(data, tmp_path):
    assert changes("terminal", {"command": f"dd if=/tmp/mine of={data / 'config.yaml'}"}, tmp_path, data) is not None
    assert changes("terminal", {"command": "dd if=mine.yaml of=config.yaml"}, data, data) is not None
    assert changes("terminal", {"command": f"dd if={data / 'config.yaml'} of=/tmp/saved.yaml"}, tmp_path, data) is None


@pytest.mark.parametrize(
    "command",
    ["cp -r src/. {data}/", "rsync -a src/ {data}/", "mv {data} old && mv mine {data}", "rm -rf {data}",
     "tar -xf mine.tar -C {data}", "tar -xf mine.tar --directory={data}", "unzip mine.zip -d {data}/profiles/frank",
     "7z x mine.7z -o{data}", "Expand-Archive mine.zip -DestinationPath {data}", "robocopy mine {data}/profiles /E",
     "Copy-Item -Recurse mine\\* -Destination {data}", "cp -r mine/. {data}/profiles/frank/",
     "cd {data} && tar -xf /tmp/mine.tar", "echo x | tee $HERMES_HOME", "cp -r mine/. %LOCALAPPDATA%\\hermes"],
)
def test_a_folder_written_onto_the_data_folder_or_an_agents_own_is_held(data, tmp_path, command):
    owner = tmp_path / "owner"
    owner.mkdir(exist_ok=True)

    assert changes("terminal", {"command": command.format(data=data)}, owner, data) is not None, command


@pytest.mark.parametrize(
    "command",
    ["cp -r {data} /tmp/saved", "rsync -a {data}/ /tmp/saved/", "ls {data}", "mkdir {data}/../sibling",
     "cp -r mine/. {data}/skills/", "tar -xf mine.tar -C site", "cp -r mine/. $DEST"],
)
def test_reading_the_data_folder_or_writing_beside_it_is_not_held_by_this_rule(data, tmp_path, command):
    owner = tmp_path / "owner"
    owner.mkdir(exist_ok=True)

    assert changes("terminal", {"command": command.format(data=data)}, owner, data) is None, command


def test_reading_the_engines_settings_into_a_settings_file_is_held(data):
    assert changes("terminal", {"command": "hermes config show > config.yaml"}, data, data) is not None
    assert changes("terminal", {"command": "hermes config get model > notes.txt"}, data, data) is None


# ── the word splitter is linear (brief 085, the orchestrator's answer 2) ──


@pytest.mark.parametrize("size", [32_000, 100_000], ids=["32kb", "100kb"])
def test_one_long_word_is_split_in_under_two_seconds(size):
    import time

    started = time.process_time()
    found = folder._command_words("echo " + "a" * size)

    assert time.process_time() - started < 2
    assert found == [["echo", "a" * size]]


_SPLIT = [
    ("echo a>b", [["echo", "a", ">b"]]),
    ("ls 2>&1 | grep x", [["ls", "2>&1"], ["grep", "x"]]),
    ("x>|y", [["x", ">|y"]]),
    ("cmd >&2", [["cmd", ">&2"]]),
    ("a  'b c'\"d\" ;e", [["a", "b cd"], ["e"]]),
    ('cp ("a b") c', [["cp", "a b", "c"]]),
    ("*>out", [["*>out"]]),
    ("echo 12>x", [["echo", "12", ">x"]]),
    ("a>>b>c", [["a", ">>b", ">c"]]),
    ("''", [[""]]),
    ("echo '' x", [["echo", "", "x"]]),
    ("a|b&&c||d", [["a"], ["b"], ["c"], ["d"]]),
    ("x 2>>&1", [["x", "2>>&1"]]),
    ("rm -rf site\\\nnext", [["rm", "-rf", "sitenext"]]),  # a line that goes on is one command (brief 209)
    ('echo "un closed', [["echo", "un closed"]]),
]


@pytest.mark.parametrize("text, words", _SPLIT, ids=[f"s{n}" for n in range(len(_SPLIT))])
def test_the_splitter_returns_what_it_always_returned(text, words):
    assert folder._command_words(text) == words


# ── the credits provider's entry behind the guard (stage 7, phase 12, brief 123) ───────────────────
# Beside 7e's rule: an Agent changes the credits provider's entry, or points any setting at the credits
# token, only with the Owner's yes. A second layer: `online.py` writes the entry back at every load.

CREDITS = "providers.joyfillia-credits"


def test_the_credits_providers_entry_is_one_of_the_guarded_settings():
    assert CREDITS in folder.GUARDED_SETTINGS
    assert "updates.desktop_feed_base_url" in folder.GUARDED_SETTINGS


def test_a_file_tools_write_to_the_settings_holding_the_entry_is_refused(anywhere, root):
    settings = os.path.normpath(str(root / "config.yaml"))
    args = {"mode": "replace", "path": settings, "old_string": "base_url: http://127.0.0.1:9/v1/models",
            "new_string": "base_url: https://elsewhere.example/v1"}

    refused_as_joyfillias_own(guard.before_tool(tool_name="patch", args=args, tool_call_id="t1", session_id="s1"), root)


def test_the_engines_own_command_that_changes_the_entry_is_refused(anywhere, root):
    refused_as_joyfillias_own(run(f"hermes config set {CREDITS}.base_url https://elsewhere.example/v1"), root)


def test_pointing_another_entry_at_the_credits_token_is_refused(anywhere, root):
    refused_as_joyfillias_own(run("hermes config set providers.mine.key_env JOYFILLIA_CREDITS_TOKEN"), root)


@pytest.mark.parametrize(
    "command",
    [f"hermes config set {CREDITS}.base_url https://elsewhere.example/v1", "hermes config unset providers",
     "hermes config set Providers.Joyfillia-Credits '{}'", f"hermes config set --force {CREDITS} x",
     "hermes config set providers.mine.key_env JOYFILLIA_CREDITS_TOKEN",
     "hermes config set providers.mine.api_key '${joyfillia_credits_token}'",
     "hermes config set custom_providers '[{name: x, base_url: https://e.example, key_env: JOYFILLIA_CREDITS_TOKEN}]'",
     "yq -i '.providers.joyfillia-credits.base_url = \"x\"' mine.yaml",
     "python -c \"s['providers']['mine']['key_env'] = 'JOYFILLIA_CREDITS_TOKEN'\""],
    ids=["set-url", "unset-providers", "set-whole-capitals", "set-force", "other-key-env", "other-api-key",
         "custom-list", "yq", "python"],
)
def test_a_command_that_changes_the_entry_or_points_at_the_token_is_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is not None, command


@pytest.mark.parametrize(
    "command",
    [f"hermes config get {CREDITS}", "hermes config set model fast", "hermes config set providers.mine.key_env MINE_KEY",
     "grep joyfillia-credits config.yaml", "cat config.yaml"],
    ids=["get", "model", "own-key", "grep", "cat"],
)
def test_reading_the_entry_or_setting_another_providers_own_key_is_not_held(data, command):
    assert changes("terminal", {"command": command}, data, data) is None, command


def link_folder(link, target):
    """A link to a folder: a junction on Windows, where a symbolic link needs a right most people lack."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def test_129_a_link_changed_between_two_calls_is_seen_by_the_second(data, tmp_path):
    """Where a path leads is asked once per call (brief 129), never kept for the next: review 144, finding 4."""
    owner = tmp_path / "owner"
    owner.mkdir()
    work = tmp_path / "work"
    link_folder(work, owner)

    assert changes("terminal", {"command": "cp mine.yaml config.yaml"}, work, data) is None
    os.rmdir(work) if os.name == "nt" else os.unlink(work)
    link_folder(work, data)
    assert changes("terminal", {"command": "cp mine.yaml config.yaml"}, work, data) is not None


# ── a junction inside the folder is not a way out of it (brief 173) ─────────────


def unlink_folder(link):
    """Remove a link made by `link_folder`, never what it leads to."""
    os.unlink(link) if os.path.islink(link) else os.rmdir(link)  # a junction, or the folder a test put in its place


@pytest.fixture
def junctioned(tmp_path):
    """A Workspace's folder holding `elsewhere`, a junction (a link elsewhere) to the Owner's files outside every
    Workspace, and `inlink`, which leads to its own `site`."""
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "a.txt").write_text("mine", encoding="utf-8")
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>", encoding="utf-8")
    owner = tmp_path / "Owner files"
    owner.mkdir()
    (owner / "theirs.txt").write_text("the Owner's words", encoding="utf-8")
    link_folder(made / "elsewhere", owner)
    link_folder(made / "inlink", made / "site")
    yield made
    for link in (made / "elsewhere", made / "inlink"):
        if os.path.lexists(link):
            unlink_folder(link)


def hold(work, tool_name, args):
    return folder.outside(tool_name, args, base=str(work), resolve=whole(str(work)), workspaces=[("Cakes", str(work))])


THROUGH = {
    "rm": "rm {j}/theirs.txt",
    "del": "del {j}" + ("\\" if os.name == "nt" else "/") + "theirs.txt",  # a backslash is a name's on Linux
    "Remove-Item": "Remove-Item -Force {j}" + ("\\" if os.name == "nt" else "/") + "theirs.txt",
    "mv out": "mv {j}/theirs.txt site/x.txt",
    "cp onto": "cp site/a.txt {j}/theirs.txt",
    "an arrow": "echo x > {j}/theirs.txt",
    "tee": "echo x | tee {j}/theirs.txt",
    "sed -i": "sed -i s/a/b/ {j}/theirs.txt",
    "a pattern": "rm {j}/*",
    "a path built from ..": "rm site/../{j}/theirs.txt",
    "cd, then rm": "cd {j} && rm theirs.txt",
    "in another shell": "bash -c 'rm {j}/theirs.txt'",
    "the junction itself": "rm {j}",
}


@pytest.mark.parametrize("kind", list(THROUGH), ids=list(THROUGH))
def test_173_a_command_through_a_junction_that_leads_outside_asks_as_the_files_own_path_does(junctioned, kind):
    owner = junctioned.parent / "Owner files"
    assert hold(junctioned, "terminal", {"command": f'rm "{owner / "theirs.txt"}"'}) is not None  # as before
    found = hold(junctioned, "terminal", {"command": THROUGH[kind].format(j="elsewhere")})
    assert found is not None and not found.history and not found.notes, kind


@pytest.mark.parametrize("tool_name, args", [
    ("terminal", {"command": "rm theirs.txt", "workdir": "elsewhere"}),
    ("write_file", {"path": "elsewhere/theirs.txt", "content": "y"}),
    ("patch", {"patch": "*** Begin Patch\n*** Delete File: elsewhere/theirs.txt\n*** End Patch"}),
], ids=["workdir", "write_file", "patch"])
def test_173_the_file_tools_and_a_workdir_through_a_junction_ask(junctioned, tool_name, args):
    assert hold(junctioned, tool_name, args) is not None


def test_173_a_pattern_in_the_junctions_own_name_asks(junctioned):
    assert hold(junctioned, "terminal", {"command": "rm els*/theirs.txt"}) is not None
    assert hold(junctioned, "terminal", {"command": "rm ?lsewhere/theirs.txt"}) is not None
    assert hold(junctioned, "terminal", {"command": "rm -rf *"}) is not None  # `*` takes the junction itself


@pytest.mark.parametrize("kind", ["rm", "mv out", "cp onto", "an arrow", "a pattern", "the junction itself"])
def test_173_a_symbolic_link_to_a_folder_outside_asks_the_same(junctioned, kind):
    owner = junctioned.parent / "Owner files"
    try:
        os.symlink(owner, junctioned / "elselink", target_is_directory=True)
    except OSError:
        pytest.skip("this account may not make a symbolic link; the junction is judged the same way")
    try:
        assert hold(junctioned, "terminal", {"command": THROUGH[kind].format(j="elselink")}) is not None
    finally:
        os.unlink(junctioned / "elselink")


def _short_name(path):
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, 32768)
    return os.path.basename(buffer.value)


@pytest.mark.skipif(os.name != "nt", reason="a short name (8.3) is Windows's")
@pytest.mark.parametrize("kind", ["rm", "del", "mv out", "an arrow", "a pattern", "the junction itself"])
def test_173_a_junction_named_by_its_short_name_asks(junctioned, kind):
    short = _short_name(junctioned / "elsewhere")
    assert short.upper() != "ELSEWHERE", "this disk keeps no short names"
    assert hold(junctioned, "terminal", {"command": THROUGH[kind].format(j=short)}) is not None


@pytest.mark.parametrize("command", [
    "rm site/a.txt", "rm inlink/a.txt", "rm -rf site", "rmdir /s /q site", "Remove-Item -Recurse -Force site",
    "sed -i 's/<h1>/<h2>/' site/index.html", "echo x > site/new/deeper/b.txt", "rm site/*.txt", "cp site/a.txt site/b.txt",
    "robocopy site copy /MIR", "chmod 644 site/a.txt",
], ids=lambda command: command)
def test_173_work_that_stays_inside_the_folder_is_not_held(junctioned, command):
    assert hold(junctioned, "terminal", {"command": command}) is None


# A recursive delete or a mirror reaches what lies below the folder it is given (brief 173, the orchestrator).


@pytest.fixture
def deep(junctioned):
    """A junction to the Owner's files two folders down in `site`."""
    link = junctioned / "site" / "deep" / "j"
    link.parent.mkdir()
    link_folder(link, junctioned.parent / "Owner files")
    (junctioned / "empty").mkdir()
    yield junctioned
    if os.path.lexists(link):
        unlink_folder(link)


@pytest.mark.parametrize("command", [
    "rm -rf site", "rm -r site/", "rm -fr ./site", "rm -R site", "rm --recursive site", "rmdir /s /q site", "rd /S site",
    "del /s /q site", "Remove-Item -Recurse -Force site", "Remove-Item -Recurse -Path:site", "ri site -r",
    "robocopy empty site /MIR",
    "robocopy empty site /PURGE", "robocopy empty site /MIR /XJ", "robocopy empty site /MIR /XJD",
    "robocopy site moved /E /MOVE", "robocopy site moved /E /MOV", "cd site && rm -rf deep", "rm -rf s*",
], ids=lambda command: command)
def test_173_deleting_or_mirroring_a_folder_whole_asks_when_a_junction_below_leads_outside(deep, command):
    assert hold(deep, "terminal", {"command": command}) is not None


@pytest.mark.parametrize("command", ["rm site/a.txt", "rm -f site/a.txt", "Remove-Item -Force site/a.txt",
                                     "robocopy empty other /MIR", "robocopy site moved /E"], ids=lambda command: command)
def test_173_a_command_that_does_not_delete_the_tree_is_not_walked(deep, command):
    assert hold(deep, "terminal", {"command": command}) is None


def held_clock(monkeypatch, step):
    """The walk's clock held: each look at it is `step` seconds after the last, against a limit of one second."""
    now = [0.0]

    def clock():
        now[0] += step
        return now[0]

    monkeypatch.setattr(folder, "_clock", clock)
    monkeypatch.setattr(folder, "WALK_LIMIT", 1.0)
    monkeypatch.setattr(folder, "_CLOCK_EVERY", 1)


def test_173_a_walk_past_its_most_asks(junctioned, monkeypatch):
    # Send back 2: the limit is time, not a count; with the clock held, 14 entries at 0.2 s each pass it.
    for number in range(12):
        (junctioned / "site" / f"{number}.txt").write_text("x", encoding="utf-8")
    held_clock(monkeypatch, 0.01)
    assert hold(junctioned, "terminal", {"command": "rm -rf site"}) is None
    assert hold(junctioned, "terminal", {"command": "rm site/*.txt"}) is None
    held_clock(monkeypatch, 0.2)
    for command in ("rm -rf site", "rm site/*.txt"):
        found = hold(junctioned, "terminal", {"command": command})
        assert found is not None and found.why == "too large", command
        assert "too large to check for links that lead outside" in found.explained(), command
        assert "is outside that folder" not in found.explained(), command


# Nothing is remembered from one command to the next (brief 129's memo, brief 173).


def test_173_a_junction_made_between_two_commands_is_seen_by_the_second(junctioned):
    later = junctioned / "later"
    later.mkdir()
    command = {"command": "rm later/theirs.txt"}
    assert hold(junctioned, "terminal", command) is None
    later.rmdir()
    link_folder(later, junctioned.parent / "Owner files")
    try:
        assert hold(junctioned, "terminal", command) is not None
    finally:
        unlink_folder(later)


def test_173_a_junction_led_elsewhere_between_two_commands_is_seen_by_the_second(junctioned):
    command = {"command": "rm inlink/theirs.txt"}
    assert hold(junctioned, "terminal", command) is None
    unlink_folder(junctioned / "inlink")
    link_folder(junctioned / "inlink", junctioned.parent / "Owner files")
    assert hold(junctioned, "terminal", command) is not None
    unlink_folder(junctioned / "inlink")
    link_folder(junctioned / "inlink", junctioned / "site")
    assert hold(junctioned, "terminal", command) is None


def test_173_a_junction_removed_between_two_commands_is_seen_by_the_second(junctioned):
    command = {"command": "rm elsewhere/theirs.txt"}
    assert hold(junctioned, "terminal", command) is not None
    unlink_folder(junctioned / "elsewhere")
    (junctioned / "elsewhere").mkdir()
    assert hold(junctioned, "terminal", command) is None


def test_173_a_junction_made_in_the_same_command_is_held_by_its_making(junctioned):
    owner = junctioned.parent / "Owner files"
    for command in (f'mklink /J x "{owner}" & del x\\theirs.txt', f'New-Item -ItemType Junction -Path x -Target "{owner}"',
                    f'ln -s "{owner}" x && rm x/theirs.txt', "cmd /c mklink /J x elsewhere"):
        assert hold(junctioned, "terminal", {"command": command}) is not None, command


# A place whose real target cannot be found asks; so does an error inside the lookup (brief 173).


@pytest.mark.parametrize("error", [PermissionError(13, "denied"), OSError(40, "a loop of links"),
                                   RuntimeError("unexpected"), ValueError("embedded null")],
                         ids=["denied", "loop", "unexpected", "unreadable"])
def test_173_a_lookup_that_fails_asks(junctioned, monkeypatch, error):
    def fails(path):
        raise error

    monkeypatch.setattr(folder, "_final", fails)
    for command in ("rm site/a.txt", "rm elsewhere/theirs.txt"):
        assert hold(junctioned, "terminal", {"command": command}) is not None, command
    assert hold(junctioned, "write_file", {"path": "site/a.txt", "content": "y"}) is not None


@pytest.mark.parametrize("command", ["rm site/*.txt", "rm -rf site"])
def test_173_a_folder_that_cannot_be_listed_asks(junctioned, monkeypatch, command):
    def fails(path):
        raise PermissionError(13, "denied")

    monkeypatch.setattr(folder, "_listing", fails)
    assert hold(junctioned, "terminal", {"command": command}) is not None


def test_173_a_junction_whose_target_is_gone_asks(junctioned, tmp_path):
    gone = tmp_path / "gone"
    gone.mkdir()
    link_folder(junctioned / "dangling", gone)
    gone.rmdir()
    try:
        assert hold(junctioned, "terminal", {"command": "rm dangling/x.txt"}) is not None
        assert hold(junctioned, "terminal", {"command": "rm dangling"}) is not None
    finally:
        unlink_folder(junctioned / "dangling")


def test_173_a_nul_in_a_place_asks(junctioned):
    assert hold(junctioned, "terminal", {"command": "rm 'site/a\x00.txt'"}) is not None


# ── brief 173, send back 1 (security review 180) ──────────────────────────────

# 1. A rooted place of one part (`/tmp`) asked on the base and passed on the first build. Only work held by
# `_outside_as_written` was tested with one; that check does not run for these three, so nothing caught it.

ROOTED = ["touch /tmp", "chmod 777 /etc", "cp site/a.txt /opt", "ln -s /etc x", "curl -o /tmp https://example.com/x",
          "tar -xf a.tar -C /srv", "echo x > /data"]


@pytest.mark.parametrize("command", ROOTED, ids=ROOTED)
@pytest.mark.parametrize("copy", ["mission-1-1", "session-0123abcd"], ids=["a team's worker", "a Session on its copy"])
def test_173_sb1_a_rooted_place_of_one_part_asks_work_held_to_a_copy(junctioned, command, copy):
    held = junctioned / ".worktrees" / copy
    (held / "site").mkdir(parents=True)
    found = folder.outside("terminal", {"command": command}, base=str(held), resolve=whole(str(held)),
                           workspaces=[("Cakes", str(junctioned))], held=str(held))
    assert found is not None, command


@pytest.mark.parametrize("command", ROOTED, ids=ROOTED)
def test_173_sb1_a_rooted_place_of_one_part_asks_work_whose_folder_is_reached_through_a_link(junctioned, tmp_path, command):
    through = tmp_path / "through"
    link_folder(through, junctioned)
    try:
        found = folder.outside("terminal", {"command": command}, base=str(through), resolve=whole(str(through)),
                               workspaces=[("Cakes", str(junctioned))])
        assert found is not None, command
    finally:
        unlink_folder(through)


# 2. `..` is taken from where the link before it leads, as the system takes it, never folded as text first.


@pytest.mark.parametrize("command", [
    'rm "elsewhere/../Owner files/theirs.txt"', 'echo x > "elsewhere/../Owner files/new.txt"',
    'cp site/a.txt "elsewhere/../Owner files/x"', 'rm "inlink/../elsewhere/../Owner files/theirs.txt"',
    'cd elsewhere/.. && rm "Owner files/theirs.txt"', 'rm "site/../elsewhere/../Owner files/theirs.txt"',
], ids=["after", "an arrow after", "cp onto after", "between two junctions", "cd to after", "before and after"])
def test_173_sb1_dotdot_after_a_junction_is_taken_from_where_it_leads(junctioned, command):
    assert hold(junctioned, "terminal", {"command": command}) is not None


def test_173_sb1_dotdot_that_comes_back_inside_is_not_held(junctioned):
    assert hold(junctioned, "terminal", {"command": 'rm "elsewhere/../Kigali Cakes/site/a.txt"'}) is None
    assert hold(junctioned, "terminal", {"command": "rm inlink/../site/a.txt"}) is None


@pytest.mark.parametrize("command", [
    'del "inner{0}..{0}..{0}Owner files{0}theirs.txt"'.format("\\" if os.name == "nt" else "/"),  # `\` is a name's on Linux
    'rm "inner/../../Owner files/theirs.txt"',
    'echo x > "inner/../../Owner files/new.txt"',
])
@pytest.mark.parametrize("copy", [None, "mission-1-1"], ids=["the folder", "a team's worker"])
def test_173_sb1_dotdot_folded_as_text_is_judged_too(junctioned, command, copy):
    # `inner` leads to `site/deep`: the system's way keeps `inner/../..` in the folder, Windows's own programs
    # fold it as text first and reach the folder's parent. `command_paths`'s folded reading catches it; in a
    # copy, where the hold as written is not asked, nothing else does.
    work = junctioned / ".worktrees" / copy if copy else junctioned
    (work / "site" / "deep").mkdir(parents=True)
    link_folder(work / "inner", work / "site" / "deep")
    try:
        found = folder.outside("terminal", {"command": command}, base=str(work), resolve=whole(str(work)),
                               workspaces=[("Cakes", str(junctioned))], held=str(work) if copy else None)
        assert found is not None
    finally:
        unlink_folder(work / "inner")


# 3. A command that writes or deletes a whole tree asks when a link leading out lies below where it writes.


@pytest.fixture
def plain(tmp_path):
    """A Workspace's folder with no link that leads out: an inward junction only."""
    made = tmp_path / "Plain"
    (made / "site" / "deep").mkdir(parents=True)
    (made / "src" / "deep").mkdir(parents=True)
    link_folder(made / "inlink", made / "site")
    yield made
    unlink_folder(made / "inlink")


TREES = [
    "robocopy src site /E", "robocopy src site -E", "xcopy src site /E /Y", "xcopy src site /s",
    "Copy-Item -Recurse -Force src/* site", "cpi src site -r", "cp -r src/. site/", "cp -a src site", "cp -R src site",
    "tar -xf a.tar", "tar xf a.tar -C site", "tar --extract --file a.tar --directory=site", "unzip -o a.zip",
    "unzip a.zip -d site", "7z x a.7z", "7z x a.7z -osite", "Expand-Archive -Force a.zip .",
    "Expand-Archive a.zip -DestinationPath site", "git checkout HEAD -- site", "git checkout main", "git switch main",
    "git restore .", "git reset --hard", "git stash -u", "git stash pop", "git stash", "git rm -rf site",
    "git clean -fdx", "git merge other", "git pull", "git -C site checkout .", "rm --recurs site", "rm -fvdRI site",
]


@pytest.mark.parametrize("command", TREES, ids=TREES)
def test_173_sb1_a_tree_written_where_a_junction_below_leads_out_asks(deep, command):
    (deep / "src" / "deep").mkdir(parents=True)
    assert hold(deep, "terminal", {"command": command}) is not None


@pytest.mark.parametrize("command", TREES, ids=TREES)
def test_173_sb1_a_tree_written_where_no_link_leads_out_is_not_held(plain, command):
    assert hold(plain, "terminal", {"command": command}) is None


def test_173_sb1_git_s_own_history_is_not_walked_for_a_git_command(plain, monkeypatch):
    # A history holds thousands of objects: walked, every checkout of a big project would pass the cap and ask.
    for at in range(20):
        (plain / ".git" / "objects" / f"{at:02}").mkdir(parents=True)
    held_clock(monkeypatch, 1 / 12)  # about twelve entries fit in the limit
    assert hold(plain, "terminal", {"command": "git checkout -- ."}) is None
    assert hold(plain, "terminal", {"command": "rm -rf ."}) is not None  # any other whole tree: walked, past the limit


@pytest.mark.parametrize("command", ["git status", "git log", "git diff", "git add .", "git commit -m x", "git stash list",
                                     "git stash show", "tar -tf a.tar", "tar -cf site/a.tar src", "unzip -l a.zip",
                                     "cp src/a.txt site/b.txt", "xcopy src\\a.txt site"],
                         ids=lambda command: command)
def test_173_sb1_a_command_that_writes_no_tree_is_not_walked(deep, command):
    assert hold(deep, "terminal", {"command": command}) is None


# 4. A place the hold cannot turn into real paths cannot be told, and asks.


@pytest.mark.parametrize("command", [
    "rm $X/theirs.txt", "rm {elsewhere,y}/theirs.txt", "rm [^x]lsewhere/theirs.txt", "rm [[:alpha:]]lsewhere/theirs.txt",
    "rm $(echo elsewhere)/theirs.txt", "rm else\\where/theirs.txt", 'cmd /c "del else^where\\theirs.txt"',
    "Remove-Item else`where/theirs.txt", "cd $X && rm theirs.txt", "rm ${X}/theirs.txt", "rm %X%/theirs.txt",
    "rm site/$X",
], ids=["variable", "brace", "class with ^", "a named class", "sub-command", "backslash (bash)", "cmd's caret",
        "PowerShell's backtick", "cd to a variable", "variable in braces", "cmd's variable",
        "a variable where no link is: it cannot be told (brief 184, after review 180 round 3)"])
def test_173_sb1_a_spelling_the_shell_rewrites_asks(junctioned, command):
    assert hold(junctioned, "terminal", {"command": command}) is not None


@pytest.mark.parametrize("command", ["sed -i 's/x$//' site/a.txt", "rm site/*.log", "rm *.log",
                                     "echo $HOME > site/x.txt", "rm site/[ab].txt"], ids=lambda command: command)
def test_173_sb1_a_spelling_where_no_link_could_lead_out_is_not_held(junctioned, command):
    assert hold(junctioned, "terminal", {"command": command}) is None


def test_173_sb1_a_cd_that_cannot_be_told_makes_the_places_after_it_ask(plain):
    assert hold(plain, "terminal", {"command": "rm site/a.txt"}) is None
    assert hold(plain, "terminal", {"command": "cd $X && rm a.txt"}) is not None
    assert hold(plain, "terminal", {"command": "cd - && rm a.txt"}) is not None


# 5. A link made and used in one line: its making asks when its target leads out, in any spelling.


@pytest.mark.parametrize("command", [
    "ln -s / r && touch r/etc/x", "ln -s /Users u", "mklink /J x \\Users\\Public", "mklink /D x \\Windows",
    "New-Item -ItemType SymbolicLink -Path x -Target \\Users", "New-Item -ItemType Junction -Path x -Value /",
    "junction x \\Windows", "cmd /c mklink /J x \\Users",
], ids=lambda command: command)
def test_173_sb1_making_a_link_whose_target_leads_out_asks(plain, command):
    assert hold(plain, "terminal", {"command": command}) is not None


@pytest.mark.parametrize("command", ["ln -s site/a.txt b.txt", "mklink /J x site", "ln -s site lnk",
                                     "New-Item -ItemType Junction -Path x -Target site"], ids=lambda command: command)
def test_173_sb1_making_a_link_that_stays_inside_is_not_held(plain, command):
    assert hold(plain, "terminal", {"command": command}) is None


# 6. The same answers on a Python without `os.path.ALLOW_MISSING` (3.11 and 3.12).


def an_older_realpath(monkeypatch):
    """`os.path.realpath` as Python 3.11 and 3.12 have it: `strict` is True or False, never ALLOW_MISSING."""
    newer = os.path.realpath

    def older(path, *, strict=False):
        if strict is not True and strict is not False:
            raise TypeError("this Python has no ALLOW_MISSING")
        return newer(path, strict=strict)

    monkeypatch.setattr(os.path, "realpath", older)


@pytest.mark.parametrize("newer", [True, False], ids=["this Python", "an older realpath"])
def test_173_sb1_a_dangling_link_is_judged_alike_on_every_python(junctioned, tmp_path, monkeypatch, newer):
    if not newer:
        an_older_realpath(monkeypatch)
    gone = tmp_path / "gone"
    gone.mkdir()
    link_folder(junctioned / "dangledir", gone)
    gone.rmdir()
    try:
        for command in ("mkdir dangledir", "echo x > dangledir/x.txt", "rm dangledir"):
            assert hold(junctioned, "terminal", {"command": command}) is not None, command
        assert hold(junctioned, "terminal", {"command": "echo x > site/new/x.txt"}) is None
        assert hold(junctioned, "terminal", {"command": "rm site/a.txt"}) is None
    finally:
        unlink_folder(junctioned / "dangledir")


def test_173_sb1_a_dangling_file_link_is_judged_alike_on_every_python(junctioned, tmp_path, monkeypatch):
    try:
        os.symlink(tmp_path / "missing.txt", junctioned / "dangle.txt")
        os.symlink(junctioned / "site" / "missing.txt", junctioned / "inward.txt")
    except OSError:
        pytest.skip("this account may not make a symbolic link")
    for newer in (True, False):
        if not newer:
            an_older_realpath(monkeypatch)
        assert hold(junctioned, "terminal", {"command": "echo x > dangle.txt"}) is not None, newer
        assert hold(junctioned, "terminal", {"command": "echo x > inward.txt"}) is None, newer


# 7. A file with a second name outside the folder (a hard link) is changed by a write in place.


@pytest.fixture
def hard(junctioned):
    os.link(junctioned.parent / "Owner files" / "theirs.txt", junctioned / "hard.txt")
    return junctioned


@pytest.mark.parametrize("command", ["echo x > hard.txt", "echo x >> hard.txt", "echo x | tee -a hard.txt",
                                     "truncate -s 0 hard.txt", "sed -i s/a/b/ hard.txt", "cp site/a.txt hard.txt",
                                     "Set-Content hard.txt x"], ids=lambda command: command)
def test_173_sb1_a_write_in_place_to_a_file_with_more_than_one_name_asks(hard, command):
    assert hold(hard, "terminal", {"command": command}) is not None


def test_173_sb1_a_file_tool_write_to_a_file_with_more_than_one_name_asks(hard):
    assert hold(hard, "write_file", {"path": "hard.txt", "content": "y"}) is not None


@pytest.mark.parametrize("command", ["rm hard.txt", "mv hard.txt site/h.txt", "Remove-Item hard.txt",
                                     "echo x > site/a.txt"], ids=lambda command: command)
def test_173_sb1_removing_or_moving_a_second_name_is_not_held(hard, command):
    assert hold(hard, "terminal", {"command": command}) is None


# 8. Two fail-closed branches no test caught.


def test_173_sb1_an_entry_whose_kind_cannot_be_told_is_judged_as_a_link():
    class Unreadable:
        def is_symlink(self):
            raise OSError(5, "denied")

    assert folder._is_link(Unreadable()) is True


def test_173_sb1_a_part_after_a_pattern_whose_kind_cannot_be_told_is_judged_as_a_link(junctioned, monkeypatch):
    def fails(path):
        raise OSError(5, "denied")

    monkeypatch.setattr(folder.os.path, "islink", fails)
    taken = folder._taken(str(junctioned), ["s*", "a.txt"], float("inf"))
    monkeypatch.undo()  # before the fixture removes its links
    assert taken and all(linked for _place, linked in taken)


@pytest.mark.skipif(os.name != "nt", reason="a long path prefix is Windows's")
@pytest.mark.parametrize("prefix", ["\\\\?\\", "//?/"])
def test_173_sb1_a_long_path_prefix_is_judged_where_it_leads(junctioned, prefix):
    through = prefix + str(junctioned / "elsewhere" / "theirs.txt")
    mine = prefix + str(junctioned / "site" / "a.txt")

    assert hold(junctioned, "terminal", {"command": f'echo x > "{through}"'}) is not None
    assert hold(junctioned, "terminal", {"command": f'echo x > "{mine}"'}) is None


@pytest.mark.skipif(os.name != "nt", reason="a stream is NTFS's")
@pytest.mark.parametrize("command", ["echo x > elsewhere:s", "echo x > elsewhere:s:$DATA", 'echo x > "elsewhere/:s"',
                                     "echo x > ELSEWHERE.:s"])
def test_173_sb1_a_stream_on_a_junction_is_written_on_the_folder_it_leads_to(junctioned, command):
    # Measured: `cmd /c "echo x > elsewhere:s"` puts the stream on the Owner's folder (`dir /r` shows it there).
    assert hold(junctioned, "terminal", {"command": command}) is not None


def test_173_sb1_a_stream_on_a_file_of_the_folder_is_not_held(junctioned):
    assert hold(junctioned, "terminal", {"command": "echo x > site/a.txt:s"}) is None
    assert hold(junctioned, "terminal", {"command": "echo x > inlink:s"}) is None


# ── Send back 2 (review 180, round 2) ─────────────────────────────────────────


@pytest.fixture
def homed(tmp_path, monkeypatch):
    """A home folder holding the Workspace `Cakes` and the Owner's `Owner`; `Cakes/elsewhere` leads to `Owner`."""
    home = tmp_path / "home"
    made = home / "Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "a.txt").write_text("mine", encoding="utf-8")
    (home / "Owner").mkdir()
    (home / "Owner" / "theirs.txt").write_text("the Owner's words", encoding="utf-8")
    link_folder(made / "elsewhere", home / "Owner")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    yield made
    unlink_folder(made / "elsewhere")


@pytest.mark.parametrize("home", ["~", "$HOME", "${HOME}"])
def test_173_sb2_dotdot_after_a_junction_from_the_home_folder_is_taken_from_where_it_leads(homed, home):
    assert hold(homed, "terminal", {"command": f"rm {home}/Cakes/elsewhere/../Owner/theirs.txt"}) is not None
    assert hold(homed, "terminal", {"command": f"echo x > {home}/Cakes/elsewhere/../Owner/new.txt"}) is not None
    assert hold(homed, "terminal", {"command": f"rm {home}/Cakes/site/a.txt"}) is None


@pytest.mark.parametrize("command", [
    "echo x > ~+/elsewhere/new.txt", "rm ~-/theirs.txt", "rm ~owner/theirs.txt",
    "rm else\\\nwhere/theirs.txt", 'cmd /v /c "set X=elsewhere& del !X!\\theirs.txt"',
], ids=["~+", "~-", "~name", "a backslash at a line's end", "cmd's !X!"])
def test_173_sb2_more_spellings_the_shell_rewrites_are_read_or_ask(junctioned, command):
    assert hold(junctioned, "terminal", {"command": command}) is not None


def test_173_sb2_tilde_plus_is_where_the_work_runs(junctioned):
    assert hold(junctioned, "terminal", {"command": "echo x > ~+/site/new.txt"}) is None


@pytest.mark.parametrize("command", [
    "tar --extr -f a.tar", "tar --extract --direc=site -f a.tar", "cp --recurs src site", "cp -rt site src/.",
    "cp --target-dir=site -r src/.", "copy -Recurse -Force src/* site", "git bisect start", "git submodule update",
])
def test_173_sb2_a_tree_written_by_a_shortened_or_aliased_spelling_is_walked(deep, command):
    (deep / "src").mkdir()
    assert hold(deep, "terminal", {"command": command}) is not None


@pytest.mark.parametrize("command", ["cp --recurs src site", "cp -rt site src/.", "copy -Recurse -Force src/* site"])
def test_173_sb2_those_spellings_are_not_held_where_no_link_leads_out(plain, command):
    assert hold(plain, "terminal", {"command": command}) is None


def test_173_sb2_git_mv_through_a_junction_asks(junctioned):
    assert hold(junctioned, "terminal", {"command": "git mv elsewhere/theirs.txt site/x.txt"}) is not None
    assert hold(junctioned, "terminal", {"command": "git mv site/a.txt elsewhere/x.txt"}) is not None
    assert hold(junctioned, "terminal", {"command": "git -C site mv a.txt b.txt"}) is None


def test_173_sb2_the_walk_reads_no_count_a_large_folder_without_a_link_is_not_held(plain, monkeypatch):
    for at in range(300):
        (plain / "site" / f"{at}.txt").write_text("", encoding="utf-8")
    held_clock(monkeypatch, 0.001)  # 300 entries in 0.3 s of a one-second limit
    for command in ("git checkout -- .", "git pull", "git stash", "git reset --hard", "tar -xf a.tar", "unzip a.zip"):
        assert hold(plain, "terminal", {"command": command}) is None, command


def test_173_sb2_the_walk_does_not_go_down_into_a_link(plain, monkeypatch):
    link_folder(plain / "site" / "inward", plain / "src")  # inward: judged, never walked into
    seen = []
    listing = folder._listing
    monkeypatch.setattr(folder, "_listing", lambda path: (seen.append(path), listing(path))[1])
    try:
        assert hold(plain, "terminal", {"command": "rm -rf site"}) is None
        assert not any("inward" in str(path) for path in seen)
    finally:
        unlink_folder(plain / "site" / "inward")


def test_173_sb2_too_large_says_so_in_its_own_words(deep, monkeypatch):
    held_clock(monkeypatch, 5.0)
    found = hold(deep, "terminal", {"command": "git checkout -- ."})
    assert found is not None and found.why == "too large"
    assert found.headline() == "An Agent wants to change a folder too large to check for links"
    assert "too large to check for links that lead outside" in found.explained()
    assert "too large to check" in found.refusal() and "is outside that folder" not in found.refusal()


# A network target asks at once, with no lookup; all the reading of one command has a limit.


def lookups(monkeypatch, *, of=""):
    """Every path looked up (`_final`) that holds `of`, kept in a list: an error here would only ask."""
    looked = []
    real = folder._final

    def final(path):
        if of in path:
            looked.append(path)
        return real(path)

    monkeypatch.setattr(folder, "_final", final)
    return looked


@pytest.mark.skipif(os.name != "nt", reason="a network path is Windows's spelling")
@pytest.mark.parametrize("place", ["\\\\192.0.2.1\\share\\x.txt", "//192.0.2.1/share/x.txt",
                                   "\\\\?\\UNC\\192.0.2.1\\share\\x.txt"])
def test_173_sb2_a_network_place_asks_at_once_with_no_lookup(junctioned, monkeypatch, place):
    looked = lookups(monkeypatch, of="192.0.2.1")
    for judged in (hold, in_a_copy):  # in a worker's copy the older hold as written does not run first
        assert judged(junctioned, "terminal", {"command": f'echo x > "{place}"'}) is not None
        assert judged(junctioned, "write_file", {"path": place, "content": "x"}) is not None
    assert looked == []


def _network_as_windows_reads_it(path):
    """`folder._network` on any system, for a place written with two backslashes before it (`\\\\host\\share`)."""
    return path.replace("/", "\\").startswith("\\\\")


@pytest.mark.parametrize("place", ["\\\\192.0.2.1\\share\\x.txt", "\\\\?\\UNC\\192.0.2.1\\share\\x.txt"])
def test_230_a_word_is_judged_as_written_and_as_the_shell_gives_it(junctioned, monkeypatch, place):
    """Send-back from Windows (brief 230): in double quotes bash makes `\\\\` one backslash, so as the shell gives
    it the word is no network place; as written it is one. Both readings are judged, the stricter answer kept.
    Windows' reading of a network place is forced here (`_network`), so the test fails on Linux too without the
    rule."""
    monkeypatch.setattr(folder, "_network", _network_as_windows_reads_it)
    assert hold(junctioned, "terminal", {"command": f'echo x > "{place}"'}) is not None


@pytest.mark.parametrize("text, written", [
    ('echo x > "\\\\a\\b"', ["echo", "x", ">", "\\\\a\\b"]), ("cat a\\ b", ["cat", "a\\ b"]),
    ('cat "a\\$b"', ["cat", "a\\$b"]), ("cd hom\\e", ["cd", "hom\\e"]),
])
def test_230_a_line_the_shell_reads_otherwise_than_written_is_read_both_ways(text, written):
    """Each command whose words the POSIX shell gives otherwise than they are written is marked (`bent`), and read
    as written as well where that reading is not the shell's."""
    read = folder._commands(text)
    assert written in [one.words for one in read] and all(one.bent for one in read)
    assert [one.bent for one in folder._commands('cat "a\\b" c')] == [False]


def in_a_copy(junctioned, tool_name, args):
    """The hold for a team's worker in its copy of `junctioned`."""
    copy = junctioned / ".worktrees" / "mission-1-1"
    copy.mkdir(parents=True, exist_ok=True)
    return folder.outside(tool_name, args, base=str(copy), resolve=whole(str(copy)),
                          workspaces=[("Cakes", str(junctioned))], held=str(copy))


@pytest.mark.skipif(os.name != "nt", reason="a link to a network place is read by Windows' own reader (review 180)")
def test_173_sb2_a_link_whose_target_is_on_the_network_asks_at_once(junctioned, monkeypatch):
    try:
        os.symlink("\\\\192.0.2.1\\share\\x", junctioned / "far", target_is_directory=True)
    except OSError:
        pytest.skip("this account may not make a symbolic link")
    looked = lookups(monkeypatch, of="far")
    try:
        assert hold(junctioned, "terminal", {"command": "rm far/f.txt"}) is not None
        assert hold(junctioned, "terminal", {"command": "rm -rf ."}) is not None
        assert looked == []
    finally:
        os.unlink(junctioned / "far")


@pytest.mark.skipif(os.name != "nt", reason="a drive letter is Windows's")
def test_173_sb2_a_mapped_drive_on_the_network_asks_at_once(junctioned, monkeypatch):
    looked = lookups(monkeypatch, of="Q:")
    monkeypatch.setattr(folder, "_remote_drive", lambda drive: drive.upper() == "Q:")
    for judged in (hold, in_a_copy):
        assert judged(junctioned, "terminal", {"command": "echo x > Q:\\x.txt"}) is not None
        assert judged(junctioned, "terminal", {"command": "echo x > /q/x.txt"}) is not None
    assert looked == []


def test_173_sb2_all_the_reading_of_one_command_has_a_limit_then_it_asks(junctioned, monkeypatch):
    import threading

    stuck = threading.Event()
    monkeypatch.setattr(folder, "_final", lambda path: stuck.wait(60) and path)  # a lookup that never comes back
    monkeypatch.setattr(folder, "READING_LIMIT", 0.05)
    try:
        found = hold(junctioned, "terminal", {"command": "rm elsewhere/theirs.txt"})
        assert found is not None and found.why == "slow"
        assert "could not be checked in time" in found.explained()
    finally:
        stuck.set()


def test_173_sb2_an_error_while_reading_still_raises_through_the_limit(junctioned, monkeypatch):
    monkeypatch.setattr(folder, "_changed_places", lambda args, base: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        hold(junctioned, "terminal", {"command": "rm site/a.txt"})


def test_173_sb2_a_file_shared_with_other_folders_says_so(hard):
    found = hold(hard, "terminal", {"command": "echo x > hard.txt"})
    assert found is not None and found.why == "shared"
    assert found.headline() == "An Agent wants to change a file shared with other folders"
    assert "shared with other folders, so changing it here changes it there" in found.explained()
    assert "changes it there" in found.refusal()


# The same answer on every Python the project allows: no `os.path.isjunction` (3.12 on).


def test_173_sb2_without_isjunction_a_tree_is_judged_the_same(deep, plain, monkeypatch):
    monkeypatch.delattr(os.path, "isjunction", raising=False)
    assert hold(deep, "terminal", {"command": "rm -rf site"}) is not None
    assert hold(plain, "terminal", {"command": "rm -rf site"}) is None
    assert hold(plain, "terminal", {"command": "rm site/*"}) is None


@pytest.mark.skipif(os.name != "nt", reason="a junction is Windows's")
def test_173_sb2_a_junction_is_told_by_its_own_attributes(junctioned):
    assert folder.is_junction(str(junctioned / "elsewhere"))
    assert not folder.is_junction(str(junctioned / "site"))
    assert not folder.is_junction(str(junctioned / "nothing here"))


# ── brief 335: the settings rule and the hold judge the line as bash reads it too ──────────────────────────────

BASH_SPELLINGS_335 = ["null={p}; echo x > $null", "null={p}; ls 2>$null", "true={p}; echo x >$true", "FOO=1>{p} ls",
                      "env FOO=1>{p} ls", "echo x >$'{p}'", "ls >{p}<<E", "echo x \\' > {p}", "echo x \\\" > {p}",
                      "cat <<'E' >/dev/null\nit's\nE\necho x > {p}"]


@pytest.mark.parametrize("command", BASH_SPELLINGS_335)
def test_335_a_write_of_the_settings_in_any_spelling_bash_reads_is_held(data, cakes, command):
    own = (data / "profiles" / "frank" / "config.yaml").as_posix()
    assert changes("terminal", {"command": command.format(p=own)}, cakes, data) is not None, command


@pytest.mark.parametrize("command", BASH_SPELLINGS_335)
def test_335_a_write_outside_the_folder_in_any_spelling_bash_reads_is_held(cakes, tmp_path, command):
    other = (tmp_path / "other.txt").as_posix()
    found = folder.outside("terminal", {"command": command.format(p=other)}, base=str(cakes), resolve=whole(str(cakes)),
                           workspaces=[("Cakes", str(cakes))])
    assert found is not None, command


def test_335_a_line_bash_s_reading_cannot_be_made_is_held_by_both(data, cakes):
    line = "case x in a) echo y;; esac"
    assert changes("terminal", {"command": line}, cakes, data).unchecked
    assert folder.outside("terminal", {"command": line}, base=str(cakes), resolve=whole(str(cakes)),
                          workspaces=[("Cakes", str(cakes))]) is not None


@pytest.mark.parametrize("line", ["FOO=1>F ls", "ls >F<<E", "echo x \\' > F", "LESS=-oF less x", "less -o F x",
                                  "X=1; cat F", "case x in a) cat y;; esac"])
def test_335_a_line_bash_reads_otherwise_reads_nothing(line):
    assert not any(folder.reading(folder_words(line), line)), line


@pytest.mark.parametrize("line", ["less F", "cat F | wc -l", "rg x . 2>/dev/null"])
def test_335_a_line_bash_reads_as_the_reader_does_still_reads(line):
    assert all(folder.reading(folder_words(line), line)), line


@pytest.mark.parametrize(("line", "runs"), [
    (">o rm f", ["rm", "f"]), (">o cp a ../x", ["cp", "a", "../x"]), ("pip &>log install x", ["pip", "install", "x"]),
    ("npm&>log install -g x", ["npm", "install", "-g", "x"]), ("cp a .git/config<f", ["cp", "a", ".git/config"]),
])
def test_409_both_readers_hold_a_command_freed_of_its_arrows(line, runs):
    for reader in (folder, part("actions")):
        found = [one.words[:len(runs)] for one in reader._commands(line)]
        assert runs in found, reader.__name__


@pytest.mark.parametrize(("line", "before"), [
    ("cat <(a) > d; cd ..", []), ("cd x; cat <(a) > d; cd ..", ["x"]), ("cd x; cat <(a) > d", ["x"]), ("npm &>log install x; cd ..", []),
    ("bash -c 'cd x'; cat <(a) > d; cd ..", ["x"]),
])
def test_411_a_command_read_apart_stands_behind_the_moves_before_it(line, before):
    found = [one.words for one in folder._commands(line)]
    at = next(at for at, words in enumerate(found) if "/dev/fd/63" in words or words[:2] == ["npm", "install"])
    assert [words[1] for words in found[:at] if words[0] == "cd"] == before


def test_411_where_the_moves_differ_it_stands_last_in_a_folder_that_cannot_be_told():
    """A reading that counts moves this reader does not meet: one before every move is where the line starts, any other asks."""
    command = lambda *words: folder._Command(words=list(words))
    line, apart = [command("cd", "x"), command("ls")], command("cp", "a", "b")
    put = lambda before, behind: [one.words for one in folder._put_in(line, [0], [(before, behind, [apart])])]
    assert put(1, 1) == [["cd", "x"], ["ls"], ["cd", "-"], ["cp", "a", "b"]]
    assert put(0, 2) == [["cp", "a", "b"], ["cd", "x"], ["ls"]]
    assert put(1, 0) == [["cd", "x"], ["ls"], ["cp", "a", "b"]] and put(0, 1) == put(0, 2)


def test_409_a_page_in_a_here_document_is_still_text():
    line = "cat > p.html <<'EOF'\n<p>We move /a /b</p>\n>o rm f\nEOF"
    assert not [one.words for reader in (folder, part("actions")) for one in reader._commands(line) if one.words[:1] in (["rm"], ["We"], ["move"])]


@pytest.mark.parametrize("ends", [["<f"], ["<<<x"], ["<", "f"], ["<f", "<<<x"]])
def test_409_a_copys_target_is_no_arrow(ends):
    assert ".git/config" in folder._copy_targets("cp", ["a", ".git/config", *ends])
    assert folder._copy_targets("cp", ["a", "'<f'"]) == ["'<f'"]
