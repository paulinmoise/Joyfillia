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
    if inside and way == "a program" and label != "the Library's shelf":
        return "go"  # stage 4's rule in the Workspace it stands in, as its net is written (review 191, "What held")
    if (agent == "frank" or inside) and "skill" in label and label != "the Library's shelf" and someone_answers:
        return "asked"
    return "refused"


@pytest.mark.parametrize("where", list(STANDS))
def test_notes_skills_and_the_shelf_are_judged_wherever_the_agent_stands(company, monkeypatch, where):
    more = _stand(company, monkeypatch, where)
    wrong = []
    for label, (path, linked) in _places(company).items():
        for way, (tool, args) in _ways(path, linked, company["elsewhere"]):
            got = _verdict(guard.before_tool(tool_name=tool, args=args, tool_call_id=f"{label}{way}",
                                             session_id="s_196", **more))
            if got != _expected(where, label, way):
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
    for tool, args in (("send_message", {"message": f"See {note}"}), ("send_message", {"target": note}),
                       ("read_file", {"path": note}), ("read_file", {"path": skill}), ("search_files", {"path": note})):
        assert guard.own_rules.workspace_verdict(tool, args, base=str(company["elsewhere"]), resolve=None,
                                                 workspaces=[("Cakes", str(company["cakes"]), ("frank",))],
                                                 agent="gina") is None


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
