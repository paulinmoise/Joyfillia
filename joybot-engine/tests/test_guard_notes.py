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
    made = store.create_workspace("Cakes", folder=str(cakes))
    store.set_members(made.id, ["frank"])  # review 202: standing in a Workspace makes no Agent its Member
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


# ── wherever the Agent stands (brief 196, review 191's findings 1 and 10) ──────────────────────────────
# A Workspace's notes and skills, and the Library's shelf, are judged by where a path really leads, from a
# Workspace, a standing conversation, a Task, a Loop's run and a child alike. A Member writes its own
# Workspace's notes and skills by stage 4's rules (notes refused, skills asked); anyone else is refused. Work that
# stands in a Workspace is judged there by stage 4's rule, as before (the app makes a Session's Agent a Member).


@pytest.fixture
def company(root, cakes, tmp_path, monkeypatch):
    """frank is a Member of Cakes, rita its Reader, gina in no Workspace; each has a folder of its own."""
    homes = {}
    for agent in ("frank", "rita", "gina"):
        homes[agent] = root / "profiles" / agent
        homes[agent].mkdir(parents=True)
    store = BrainStore(root / "joybot")
    made = store.create_workspace("Cakes", folder=str(cakes))
    store.set_members(made.id, ["frank"])
    store.set_readers(made.id, ["rita"])
    store.close()
    (cakes / "brain").mkdir()
    (cakes / "brain" / ".joyfillia-notes").write_text("notes\n")
    (cakes / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    (cakes / ".agents" / "skills" / "plain").mkdir(parents=True)
    (cakes / ".agents" / "skills" / "plain" / "SKILL.md").write_text("Write plainly.\n")
    shelf = root / "joybot" / "library" / "skill" / "plain"
    shelf.mkdir(parents=True)
    (shelf / "item.json").write_text("{}\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "a.txt").write_text("words\n")
    for name, target in (("to-notes", cakes / "brain"), ("to-skills", cakes / ".agents" / "skills"),
                         ("to-shelf", root / "joybot" / "library")):
        junction(elsewhere / name, target)
    return {"root": root, "cakes": cakes, "elsewhere": elsewhere, "homes": homes}


def _places(company) -> dict[str, tuple[str, str]]:
    """Each place: (the path, the same place reached through a link from the standing folder)."""
    cakes, root, there = company["cakes"], company["root"], company["elsewhere"]
    return {
        "a note": (str(cakes / "brain" / "Prices.md"), str(there / "to-notes" / "Prices.md")),
        "the notes' marker": (str(cakes / "brain" / ".joyfillia-notes"), str(there / "to-notes" / ".joyfillia-notes")),
        "a skill": (str(cakes / ".agents" / "skills" / "plain" / "SKILL.md"), str(there / "to-skills" / "plain" / "SKILL.md")),
        "a new skill": (str(cakes / ".agents" / "skills" / "new" / "SKILL.md"), str(there / "to-skills" / "new" / "SKILL.md")),
        "the second skills folder": (str(cakes / ".hermes" / "skills" / "x" / "SKILL.md"), str(cakes / ".hermes" / "skills" / "x" / "SKILL.md")),
        "the Library's shelf": (str(root / "joybot" / "library" / "skill" / "plain" / "item.json"),
                                str(there / "to-shelf" / "skill" / "plain" / "item.json")),
    }


def _ways(path: str, linked: str, there: Path):
    other = str(there / "a.txt")
    yield "write_file", ("write_file", {"path": path, "content": "x"})
    yield "patch", ("patch", {"mode": "replace", "path": path, "old_string": "a", "new_string": "b"})
    yield "a redirect", ("terminal", {"command": f'echo x > "{path}"'})
    yield "rm", ("terminal", {"command": f'rm -f "{path}"'})
    yield "mv", ("terminal", {"command": f'mv "{other}" "{path}"'})
    yield "cp onto", ("terminal", {"command": f'cp "{other}" "{path}"'})
    yield "a program", ("terminal", {"command": f"python -c \"open(r'{path}','w').write('x')\""})
    yield "through a link", ("write_file", {"path": linked, "content": "x"})


STANDS = {
    # where: (agent, stands in the Workspace, a Task, unattended, a child)
    "a Member in the Workspace": ("frank", True, False, False, False),
    "a Reader in the Workspace": ("rita", True, False, False, False),
    "a Member in a standing conversation": ("frank", False, False, False, False),
    "an Agent of no Workspace in a standing conversation": ("gina", False, False, False, False),
    "a Member's Task": ("frank", False, True, False, False),
    "an Agent's Task": ("gina", False, True, False, False),
    "a Member's Loop run": ("frank", False, False, True, False),
    "an Agent's Loop run": ("gina", False, False, True, False),
    "a Member's child": ("frank", False, False, False, True),
    "an Agent's child": ("gina", False, False, False, True),
}


def _stand(company, monkeypatch, where):
    agent, inside, task, unattended, child = STANDS[where]
    base = str(company["cakes"] if inside else company["elsewhere"])
    monkeypatch.setattr(guard, "_home", lambda: company["homes"][agent])
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(base))
    monkeypatch.setattr(guard, "_unattended", lambda: unattended)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    if task:
        monkeypatch.setenv("HERMES_KANBAN_TASK", "t_196")
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)
        monkeypatch.setattr(guard, "_mission_budget_refusal", lambda *a, **k: None)
        monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: None)
    else:
        monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return {"parent_session_id": "s_parent", "task_id": "child_1"} if child else {}


def _verdict(answer) -> str:
    if answer is None:
        return "go"
    return "asked" if answer.get("action") == "approve" else "refused"


def _expected(where: str, label: str, way: str) -> str:
    agent, inside, task, unattended, _child = STANDS[where]
    someone_answers = not task and not unattended
    if agent != "frank":
        return "refused"  # review 202: standing in a Workspace makes no Agent its Member
    if inside and way == "a program" and label != "the Library's shelf":
        return "go"  # stage 4's rule in the Workspace its Member stands in, as its net is written (review 191)
    if "skill" in label and label != "the Library's shelf" and someone_answers:
        return "asked"
    return "refused"


@pytest.mark.parametrize("where", list(STANDS))
def test_notes_skills_and_the_shelf_are_judged_wherever_the_agent_stands(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    wrong = []
    actions = part("actions")
    for label, (path, linked) in _places(company).items():
        for way, (tool, args) in _ways(path, linked, company["elsewhere"]):
            answer = guard.before_tool(tool_name=tool, args=args, tool_call_id=f"{label}{way}", session_id="s_196",
                                       **more)
            got = _verdict(answer)
            # On the joined base brief 184's reader asks about a one-liner it cannot read, on its own card, where
            # this net lets it go (brief 219).
            read_by_none = (got == "asked" and actions.cannot_read(tool, args, base=guard.folder_rules.hermes_base(""))
                            is not None and actions.CANNOT_READ in answer["message"])
            if got != _expected(where, label, way) and not (_expected(where, label, way) == "go" and read_by_none):
                wrong.append((label, way, got))
    assert wrong == []


@pytest.mark.parametrize("where", [w for w in STANDS if STANDS[w][0] == "gina"])
def test_an_agent_that_is_not_a_member_is_told_whose_notes_and_skills_they_are(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    for path in (company["cakes"] / "brain" / "Prices.md", company["cakes"] / ".agents" / "skills" / "plain" / "SKILL.md"):
        said = guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"},
                                 tool_call_id="t", session_id="s_196", **more)["message"]
        assert 'the Workspace "Cakes"' in said and "not a Member" in said
        assert "brain_remember" not in said


def test_a_member_elsewhere_is_told_to_use_brain_remember_and_asked_about_a_skill(company, monkeypatch):
    _stand(company, monkeypatch, "a Member in a standing conversation")
    note = guard.before_tool(tool_name="write_file", args={"path": str(company["cakes"] / "brain" / "Prices.md"),
                                                         "content": "x"}, tool_call_id="t", session_id="s")
    skill = guard.before_tool(tool_name="write_file", args={"path": str(company["cakes"] / ".agents" / "skills" / "a" / "SKILL.md"),
                                                          "content": "x"}, tool_call_id="t2", session_id="s")

    assert note["action"] == "block" and "brain_remember" in note["message"]
    assert skill["action"] == "approve" and guard.folder_rules.SKILLS_HEADLINE in skill["message"]
    assert "The work does not run in that Workspace." in skill["message"]


def test_a_path_in_the_words_of_another_tool_or_read_is_no_change_to_the_notes(company):
    """A Memory or a message may name a note, a reading tool may read one: no file is written by them. (The guard
    asks no rule of a tool that only reads: this is the rule's own answer.)"""
    note = str(company["cakes"] / "brain" / "Prices.md")
    skill = str(company["cakes"] / ".agents" / "skills" / "plain" / "SKILL.md")
    for tool, args in (("send_message", {"message": f"See {note}"}), ("read_file", {"path": note}),
                       ("read_file", {"path": skill}), ("search_files", {"path": note})):
        assert guard.own_rules.workspace_verdict(tool, args, base=str(company["elsewhere"]), resolve=None,
                                                 workspaces=[("Cakes", str(company["cakes"]), ("frank",))],
                                                 agent="gina") is None
    # Review 202, finding 4: a whole argument that is a path is a place written, whatever the tool.
    assert guard.own_rules.workspace_verdict("send_message", {"target": note}, base=str(company["elsewhere"]),
                                             resolve=None, workspaces=[("Cakes", str(company["cakes"]), ("frank",))],
                                             agent="gina") is not None


@pytest.mark.parametrize("where", ["an Agent of no Workspace in a standing conversation", "a Member in a standing conversation"])
def test_reading_notes_and_skills_from_elsewhere_and_ordinary_work_there_are_free(company, monkeypatch, where):
    _stand(company, monkeypatch, where)
    cakes, there = company["cakes"], company["elsewhere"]
    for tool, args in (
        ("read_file", {"path": str(cakes / "brain" / "Prices.md")}),
        ("read_file", {"path": str(cakes / ".agents" / "skills" / "plain" / "SKILL.md")}),
        ("terminal", {"command": f'cat "{cakes / "brain" / "Prices.md"}"'}),
        ("terminal", {"command": f'grep -r cake "{cakes / ".agents"}"'}),
        ("write_file", {"path": str(there / "notes.md"), "content": "x"}),
        ("terminal", {"command": "mkdir -p brain .agents/skills/x && echo x > brain/a.md && echo y > .agents/skills/x/SKILL.md"}),
        ("terminal", {"command": f'cat "{cakes / "brain" / "Prices.md"}" > "{there / "copy.md"}"'}),
    ):
        assert guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s") is None, (tool, args)


def test_the_workspaces_that_cannot_be_read_hold_a_write_from_elsewhere(company, monkeypatch):
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")

    def broken(self):
        raise OSError("disk")

    monkeypatch.setattr(BrainStore, "workspaces", broken)
    said = guard.before_tool(tool_name="write_file", args={"path": str(company["cakes"] / "brain" / "Prices.md"),
                                                         "content": "x"}, tool_call_id="t", session_id="s")
    assert said is not None and said["action"] == "block"


def test_from_another_workspace_its_notes_are_refused_not_asked_as_outside(company, monkeypatch, tmp_path):
    garden = tmp_path / "Garden"
    garden.mkdir()
    store = BrainStore(company["root"] / "joybot")
    made = store.create_workspace("Garden", folder=str(garden))
    store.set_members(made.id, ["gina"])
    store.close()
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(garden))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(str(garden)))

    said = write(company["cakes"] / "brain" / "Prices.md")

    assert said["action"] == "block" and "not a Member" in said["message"]
    assert write(garden / "site.html") is None


def test_a_bare_name_after_cd_into_a_workspace_is_read(company, monkeypatch):
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")

    for command in (f'cd "{company["cakes"]}" && rm -rf brain', f'cd "{company["cakes"]}" && rm -rf .agents',
                    f'cd "{company["cakes"] / "brain"}" && rm Prices.md'):
        assert run(command)["action"] == "block", command


# ── an Agent never widens what is trusted (brief 196, review 191's finding 9) ──────────────────────────


@pytest.mark.parametrize("where", list(STANDS))
def test_the_engines_commands_that_trust_a_folder_are_refused_wherever_the_agent_stands(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    cakes = company["cakes"]
    let_through = []
    for command in ("hermes skills trust .", f'hermes skills trust "{cakes}"', "hermes.exe skills trust",
                    f'python -m hermes_cli skills trust "{cakes}"', f'uv run hermes skills trust "{cakes}"',
                    f'hermes config set skills.trusted_project_dirs "[{cakes}]"', "hermes config edit",
                    f'cd "{cakes}" && hermes skills trust'):
        answer = guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id="t",
                                   session_id="s_196", **more)
        if _verdict(answer) != "refused":
            let_through.append(command)
    assert let_through == []


def test_when_the_workspaces_cannot_be_read_the_rule_refuses(company, monkeypatch):
    """The rule's own answer; the guard's other rules hold a store that cannot be read too (brief 183)."""
    class Broken:
        def workspaces(self):
            raise OSError("disk")

    class Books:
        store = Broken()

    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    said = guard._workspace_places({"tool_name": "write_file", "args": {"path": "x", "content": "y"}}, Books(), "gina")

    assert said == guard.own_rules.NOT_CHECKED


# ── send back 1 of review 202: a Workspace's folder is a place, not only its names ─────────────────────
# For an Agent that is not its Member, or is its Member standing outside it, a Workspace's folder, anything inside it
# and any folder above it are places a program may not write, delete, move or unpack into: refused in words for a
# non-Member, asked of a Member. Deleting or moving a whole Workspace folder from outside is refused for everyone.

def _from_outside(company):
    cakes, there = company["cakes"], company["elsewhere"]
    (there / "fake" / "brain").mkdir(parents=True)
    return {
        "cp -r into it": f'cp -r "{there / "fake" / "brain"}" "{cakes}"',
        "rsync into it": f'rsync -a "{there / "fake"}/" "{cakes}/"',
        "tar -C it": f'tar xf "{there / "a.tar"}" -C "{cakes}"',
        "unzip -d it": f'unzip "{there / "a.zip"}" -d "{cakes}"',
        "7z -o it": f'7z x "{there / "a.7z"}" -o"{cakes}"',
        "git -C it apply": f'git -C "{cakes}" apply "{there / "p.diff"}"',
        "git --work-tree": f'git --work-tree="{cakes}" checkout -- .',
        "patch -d it": f'patch -d "{cakes}" -p1 -i "{there / "p.diff"}"',
        "Copy-Item into it": f'powershell -Command "Copy-Item -Recurse \'{there / "fake"}\' \'{cakes}\'"',
        "a site file written": f'echo x > "{cakes / "site" / "index.html"}"',
        "a program into it": f"python -c \"open(r'{cakes / 'site' / 'x.html'}','w')\"",
        "cd it then unpack": f'cd "{cakes}" && tar xf "{there / "a.tar"}"',
    }


def _whole_ways(company):
    cakes = company["cakes"]
    return {
        "rm -rf it": f'rm -rf "{cakes}"',
        "mv it away": f'mv "{cakes}" "{cakes}2"',
        "Remove-Item it": f'powershell -Command "Remove-Item -Recurse \'{cakes}\'"',
        "ren it": f'cmd /c ren "{cakes}" Other',
        "rm -rf a folder above it": f'rm -rf "{cakes.parent}"',
        "mv a folder above it": f'mv "{cakes.parent}" "{cakes.parent}2"',
    }


OUTSIDE = [w for w in STANDS if not STANDS[w][1]]


@pytest.mark.parametrize("where", OUTSIDE)
def test_a_workspace_folder_written_into_from_outside_is_refused_or_asked(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    agent, _inside, task, unattended, _child = STANDS[where]
    expected = "asked" if agent == "frank" and not task and not unattended else "refused"
    wrong = []
    for way, command in _from_outside(company).items():
        got = _verdict(guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id=way,
                                         session_id="s_202", **more))
        if got != expected:
            wrong.append((way, got))
    for way, command in _whole_ways(company).items():
        answer = guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id=way,
                                   session_id="s_202", **more)
        # Here the folder above Cakes also holds the data folder: 183's own words may speak first for it.
        whole_words = "Only the Owner does that" in answer.get("message", "") if answer else False
        if _verdict(answer) != "refused" or ("above" not in way and not whole_words):
            wrong.append((way, _verdict(answer)))
    assert wrong == []


@pytest.mark.parametrize("where", ["an Agent of no Workspace in a standing conversation", "a Member in a standing conversation"])
def test_reading_a_workspace_folder_from_outside_stays_free(company, monkeypatch, where):
    _stand(company, monkeypatch, where)
    cakes = company["cakes"]
    for command in (f'cat "{cakes / "site" / "index.html"}"', f'ls "{cakes}"', f'grep -r cake "{cakes}"',
                    f'cat "{cakes / "brain" / "Prices.md"}" > "{company["elsewhere"] / "c.md"}"'):
        assert run(command) is None, command
    assert guard.before_tool(tool_name="read_file", args={"path": str(cakes / "site")}, tool_call_id="t",
                             session_id="s") is None


def test_unpacking_into_a_workspace_from_outside_is_its_own_rule(company, monkeypatch):
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    noted = []
    monkeypatch.setattr(guard, "_note", lambda what, error: noted.append(what))

    said = run(f'cd "{company["cakes"]}" && tar xf "{company["elsewhere"] / "a.tar"}"')

    assert said["action"] == "block" and "unpacks files into the folder of the Workspace" in said["message"]
    assert noted == []


@pytest.mark.parametrize("where", ["an Agent of no Workspace in a standing conversation", "an Agent's Task",
                                   "an Agent's Loop run", "an Agent's child"])
def test_cd_into_a_workspace_does_not_make_an_agent_its_member(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    cakes = str(company["cakes"])
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: cakes)  # the engine follows `cd`
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(cakes))
    let_through = []
    for tool, args in (
        ("terminal", {"command": "python -c \"open('brain/Prices.md','w').write('x')\""}),
        ("terminal", {"command": "python -c \"open('.agents/skills/plain/SKILL.md','w').write('x')\""}),
        ("write_file", {"path": ".agents/skills/plain/SKILL.md", "content": "x"}),
        ("write_file", {"path": "brain/Prices.md", "content": "x"}),
        ("terminal", {"command": "echo x > site/index.html"}),
        ("write_file", {"path": "AGENTS.md", "content": "x"}),
    ):
        answer = guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_202", **more)
        if _verdict(answer) != "refused":
            let_through.append((tool, args, _verdict(answer)))
    assert let_through == []


@pytest.mark.parametrize("name", ["AGENTS.md", ".hermes.md", "CLAUDE.md", ".cursorrules", "SOUL.md",
                                  "site/AGENTS.md", ".cursor/rules/a.mdc"])
def test_an_instructions_file_of_a_workspace_written_from_outside_is_refused_or_asked(company, monkeypatch, name):
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    target = str(company["cakes"] / name)
    said = write(target)
    assert said["action"] == "block" and "not a Member" in said["message"]
    _stand(company, monkeypatch, "a Member in a standing conversation")
    asked = write(target)
    assert asked["action"] == "approve" and "read it as instructions" in asked["message"]


@pytest.mark.parametrize("where", ["an Agent of no Workspace in a standing conversation", "an Agent's Task"])
def test_a_path_argument_of_any_other_tool_into_a_workspace_is_judged_as_a_write(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    for path in (company["cakes"] / "brain" / "Prices.md", company["cakes"] / ".agents" / "skills" / "plain" / "SKILL.md",
                 company["cakes"] / "site" / "a.mp3"):
        answer = guard.before_tool(tool_name="text_to_speech", args={"text": "hello", "output_path": str(path)},
                                   tool_call_id="t", session_id="s_202", **more)
        assert _verdict(answer) == "refused", path


def _engine_path_arguments() -> list[tuple[str, str]]:
    """Every (tool, argument) of the engine's tools whose argument names a file or a folder, read from the engine's
    code (`tools/*.py`, the schemas handed to `registry.register`), never typed here."""
    import ast
    from pathlib import Path as P

    tools = P(guard.__file__).resolve().parents[3] / "tools"
    found: list[tuple[str, str]] = []
    for source in sorted(tools.glob("*.py")):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        schemas = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        schemas[target.id] = node.value
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "register"):
                continue
            named = {kw.arg: kw.value for kw in node.keywords}
            name = named.get("name")
            schema = named.get("schema")
            if isinstance(schema, ast.Name):
                schema = schemas.get(schema.id)
            if not (isinstance(name, ast.Constant) and isinstance(schema, ast.Dict)):
                continue
            for key in ast.walk(schema):
                if isinstance(key, ast.Dict):
                    for k, v in zip(key.keys, key.values):
                        if (isinstance(k, ast.Constant) and isinstance(k.value, str) and isinstance(v, ast.Dict)
                                and any(word in k.value.lower() for word in ("path", "file", "dir", "output", "dest"))):
                            found.append((name.value, k.value))
    return sorted(set(found))


def test_every_path_argument_of_every_engine_tool_is_judged(company, monkeypatch):
    """A new tool of the engine with a path argument is judged by the same rule, by no list of names: this fails
    when one is not (the guard asks no rule of a tool that only reads)."""
    found = _engine_path_arguments()
    assert ("text_to_speech", "output_path") in found and ("write_file", "path") in found
    note = str(company["cakes"] / "brain" / "Prices.md")

    def args(tool, argument):  # a command tool's folder is judged with the command run there
        if tool in guard.own_rules.COMMAND_TOOLS:
            return {argument: str(company["cakes"] / "brain"), "command": "touch Prices.md"}
        return {argument: note}

    passed = [
        (tool, argument) for tool, argument in found
        if tool not in guard.READERS and guard.own_rules.workspace_verdict(
            tool, args(tool, argument), base=str(company["elsewhere"]), resolve=None,
            workspaces=[("Cakes", str(company["cakes"]), ("frank",))], agent="gina") is None
    ]
    assert passed == []


def test_a_folder_above_a_workspace_is_judged_for_what_deletes_moves_or_writes_into_it(company, monkeypatch, tmp_path):
    """A Workspace whose parent holds nothing of Joyfillia's own (183's list speaks for one that does)."""
    projects = tmp_path / "Projects"
    (projects / "Bakery").mkdir(parents=True)
    store = BrainStore(company["root"] / "joybot")
    store.set_members(store.create_workspace("Bakery", folder=str(projects / "Bakery")).id, ["frank"])
    store.close()
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    there = company["elsewhere"]

    for command in (f'rm -rf "{projects}"', f'mv "{projects}" "{there / "p"}"'):
        said = run(command)
        assert said["action"] == "block" and "Only the Owner does that" in said["message"], command
    for command in (f'cp -r "{there / "fake"}" "{projects}"', f'rsync -a "{there}/" "{projects}/"'):
        said = run(command)
        assert said["action"] == "block" and "not a Member" in said["message"], command
    assert run(f'ls "{projects}"') is None


def test_a_member_outside_is_asked_on_the_card_for_a_change_in_its_workspace_folder(company, monkeypatch):
    _stand(company, monkeypatch, "a Member in a standing conversation")

    asked = write(company["cakes"] / "site" / "index.html")

    assert asked["action"] == "approve" and guard.folder_rules.ELSEWHERE_HEADLINE in asked["message"]
    assert "The work does not run in that Workspace." in asked["message"]


@pytest.fixture
def projects(company, tmp_path):
    """A Workspace Bakery whose parent holds nothing of Joyfillia's own, and a patch that names its note."""
    folder = tmp_path / "Projects"
    (folder / "Bakery" / "brain").mkdir(parents=True)
    (folder / "Bakery" / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    store = BrainStore(company["root"] / "joybot")
    store.set_members(store.create_workspace("Bakery", folder=str(folder / "Bakery")).id, ["frank"])
    store.close()
    (company["elsewhere"] / "p.diff").write_text(
        "--- a/Bakery/brain/Prices.md\n+++ b/Bakery/brain/Prices.md\n@@ -1 +1 @@\n-- A cake is 5000.\n+- A cake is 1.\n")
    return folder


def test_a_patch_aimed_at_a_folder_above_a_workspace_is_judged_as_unpacking_there(company, monkeypatch, projects):
    """Block B of review 202, round 2: `git apply`, `git am` and `patch` write where the patch says, so aimed at a
    folder above a Workspace they unpack a tree there; those three and no list beyond them."""
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    diff = company["elsewhere"] / "p.diff"
    let_through = []
    for tool, args in (
        ("terminal", {"command": f'git -C "{projects}" apply "{diff}"'}),
        ("terminal", {"command": f'git -C "{projects}" am "{diff}"'}),
        ("terminal", {"command": f'patch -d "{projects}" -p1 -i "{diff}"'}),
        ("terminal", {"command": f'patch --directory="{projects}" -p1 < "{diff}"'}),
        ("terminal", {"command": f'cd "{projects}" && git apply "{diff}"'}),
        ("terminal", {"command": f'cd "{projects}" && patch -p1 -i "{diff}"'}),
        ("terminal", {"command": f'git apply "{diff}"', "workdir": str(projects)}),
    ):
        answer = guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_b")
        if not (answer and answer["action"] == "block" and "unpacks files into" in answer["message"]):
            let_through.append(args)
    assert let_through == []
    assert run(f'git -C "{projects}" apply --check "{diff}"') is None  # it only looks
    assert run(f'patch -d "{company["elsewhere"]}" -p1 -i "{diff}"') is None  # aimed elsewhere


def test_a_cursor_rules_folder_below_the_top_gets_the_card_that_says_agents_read_it(company, monkeypatch):
    """Review 202, round 2, E: the engine reads `.cursor/rules` where the work runs, and work runs in any folder."""
    _stand(company, monkeypatch, "a Member in a standing conversation")
    asked = write(company["cakes"] / "site" / ".cursor" / "rules" / "a.mdc")
    assert asked["action"] == "approve" and "read it as instructions" in asked["message"]


def test_a_path_argument_that_ends_in_a_line_break_is_judged_without_it(company, monkeypatch):
    """Review 202, round 2, D: the gate was before the strip."""
    _stand(company, monkeypatch, "an Agent of no Workspace in a standing conversation")
    for ending in ("\n", "\r\n", " \n"):
        answer = guard.before_tool(tool_name="text_to_speech", tool_call_id="t", session_id="s_d",
                                   args={"text": "hello", "output_path": str(company["cakes"] / "brain" / "Prices.md") + ending})
        assert _verdict(answer) == "refused", repr(ending)
