"""The notes folder and the skills of a Workspace's folder (stage 4, phase 2): which paths they are.

No Agent writes into the notes folder (`brain`, or `Brain notes` beside an Owner's own `brain`): the
notes are written from the Brain. A change in the folder's skills (`.agents/skills`, `.hermes/skills`)
waits for the Owner, as a change in `.git` does: a trusted skill is read as instructions.
"""

from __future__ import annotations

import os
import sys

import pytest
from conftest import part

folder = part("folder")
files = part("files")

ON_WINDOWS = sys.platform == "win32"


def whole(base):
    """A stand-in for Hermes's own reading of a path: relative ones from the folder the work runs in."""

    def resolve(path: str) -> str:
        return os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))

    return resolve


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / ".git").mkdir(parents=True)
    (made / "site").mkdir()
    return made


def junction(link, target):
    """A link that needs no administrator: a junction on Windows, a symbolic link elsewhere."""
    if ON_WINDOWS:
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link)


def held(tool_name, args, base, *, workspace=None, **more):
    workspace = workspace or base
    return folder.outside(tool_name, args, base=str(base), resolve=whole(str(base)), workspaces=[("Cakes", str(workspace))], **more)


def write(path, base):
    return held("write_file", {"path": str(path), "content": "x"}, base)


def run(command, base, **more):
    return held("terminal", {"command": command}, base, **more)


def notes(found):
    return found is not None and found.notes


def skills(found):
    return found is not None and found.skills and not found.notes


# ── which folder holds the notes ───────────────────────────────────────────────


def test_the_notes_folder_is_brain_while_there_is_none(cakes):
    assert folder.notes_folder(str(cakes)) == os.path.join(str(cakes), "brain")


def test_the_notes_folder_is_brain_when_it_holds_the_marker(cakes):
    (cakes / "brain").mkdir()
    (cakes / "brain" / ".joyfillia-notes").write_text("")

    assert folder.notes_folder(str(cakes)) == os.path.join(str(cakes), "brain")


def test_an_owner_s_own_brain_folder_leaves_the_notes_to_brain_notes(cakes):
    (cakes / "brain").mkdir()

    assert folder.notes_folder(str(cakes)) == os.path.join(str(cakes), "Brain notes")
    assert not folder.in_notes(str(cakes / "brain" / "mine.md"), str(cakes))
    assert folder.in_notes(str(cakes / "Brain notes" / "Front page.md"), str(cakes))


# ── which paths are in the notes folder ────────────────────────────────────────


@pytest.mark.parametrize(
    "inner",
    ["brain", "brain/x.md", "brain\\x.md", "BRAIN/x.md", "Brain/Front page.md", "brain./x.md", "brain /x.md",
     "brain::$INDEX_ALLOCATION/x.md", "brain/.joyfillia-notes", "brain/sub/deep.md", "b*/x.md", "br?in/x.md"],
)
def test_a_path_in_the_notes_folder_is_in_it_at_any_spelling(cakes, inner):
    assert folder.in_notes(os.path.join(str(cakes), inner), str(cakes))


@pytest.mark.parametrize("inner", ["brainstorm.md", "site/brain/x.md", "brains/x.md", "notes/brain.md", ".agents/skills", "*", "*/x.md", "brain\x00x"])
def test_other_paths_are_not_the_notes(cakes, inner):
    assert not folder.in_notes(os.path.join(str(cakes), inner), str(cakes))


def test_a_short_name_of_brain_notes_is_brain_notes(cakes):
    (cakes / "brain").mkdir()

    assert folder.in_notes(str(cakes / "BRAINN~1" / "x.md"), str(cakes))


def test_the_notes_of_another_folder_are_not_this_folder_s(cakes, tmp_path):
    assert not folder.in_notes(str(tmp_path / "brain" / "x.md"), str(cakes))


# ── which paths are the folder's skills ────────────────────────────────────────


@pytest.mark.parametrize(
    "inner",
    [".agents/skills/x/SKILL.md", ".hermes/skills/x/SKILL.md", ".AGENTS\\SKILLS\\x\\SKILL.md", ".agents/skills",
     ".agents", ".hermes", ".Agents./skills/x", ".agents /skills", ".agents::$INDEX_ALLOCATION/skills/x",
     "AGENTS~1/skills/x/SKILL.md", "HERMES~1/SKILLS/x", ".a*/skills/x", ".agents/s*/x/SKILL.md",
     ".worktrees/ada/.agents/skills/x/SKILL.md", "shop/.hermes/skills/y", ".agents/*", ".agents/*/x/SKILL.md"],
)
def test_a_path_in_the_folder_s_skills_is_in_them_at_any_spelling(cakes, inner):
    assert folder.in_skills(os.path.join(str(cakes), inner), str(cakes))


@pytest.mark.parametrize("inner", [".agents/notes.md", ".agentsx/skills/x", "skills/x/SKILL.md", "site/agents/skills", ".github/skills"])
def test_other_paths_are_not_the_skills(cakes, inner):
    assert not folder.in_skills(os.path.join(str(cakes), inner), str(cakes))


# ── the rule: the notes are refused ────────────────────────────────────────────


@pytest.mark.parametrize("path", ["brain/x.md", "brain\\Front page.md", "BRAIN/Decisions.md", "brain"])
def test_a_file_tool_writing_into_the_notes_is_refused_and_says_brain_remember(cakes, path):
    found = write(path, cakes)

    assert notes(found)
    assert "brain_remember" in found.refusal()
    assert "do not try another way" in found.refusal()


def test_a_whole_path_into_the_notes_is_refused(cakes):
    assert notes(write(cakes / "brain" / "x.md", cakes))


@pytest.mark.parametrize(
    "text",
    ["*** Begin Patch\n*** Update File: brain/Decisions.md\n@@\n-a\n+b\n*** End Patch\n",
     "*** Begin Patch\n*** Delete File: brain/Decisions.md\n*** End Patch\n",
     "*** Begin Patch\n*** Move File: notes.md -> brain/x.md\n*** End Patch\n"],
)
def test_a_patch_into_the_notes_is_refused(cakes, text):
    found = held("patch", {"mode": "patch", "patch": text}, cakes)

    assert notes(found)
    assert "brain_remember" in found.refusal()


def test_a_patch_that_replaces_text_in_a_note_is_refused(cakes):
    found = held("patch", {"mode": "replace", "path": "brain/x.md", "old_string": "a", "new_string": "b"}, cakes)

    assert notes(found)


@pytest.mark.parametrize(
    "command",
    ["Set-Content brain\\x.md -Value hi", "Set-Content -Path brain\\x.md -Value hi", "echo hi > brain\\x.md",
     "echo hi>brain\\x.md", "echo hi >> brain/x.md", "copy a.md brain\\x.md", "cp a.md brain/x.md",
     "Copy-Item a.md -Destination brain\\x.md", "move brain\\x.md old.md", "move a.md brain\\x.md", "mv brain/x.md /tmp/x.md",
     "del brain\\x.md", "rm -rf brain", "Remove-Item -Recurse brain", "Out-File -FilePath brain\\x.md",
     "cmd /c \"echo hi > brain\\x.md\"", "powershell -Command \"Set-Content brain\\x.md hi\"", "cd brain && echo hi > x.md"],
)
def test_a_command_that_changes_the_notes_is_refused(cakes, command):
    found = run(command, cakes)

    assert notes(found), command
    assert "brain_remember" in found.refusal()


def test_a_command_whose_whole_path_names_the_notes_is_refused(cakes):
    assert notes(run(f'echo hi > "{cakes / "brain" / "x.md"}"', cakes))


def test_a_command_run_in_the_notes_folder_is_refused(cakes):
    assert notes(held("terminal", {"command": "echo hi > x.md", "workdir": "brain"}, cakes))


@pytest.mark.parametrize(
    "command",
    ["type brain\\x.md", "cat brain/x.md", "copy brain\\x.md site\\x.md", "cp brain/x.md site/", "grep -r price brain",
     "Get-Content brain\\Decisions.md", "echo hi > brainstorm.md"],
)
def test_reading_the_notes_or_copying_out_of_them_is_free(cakes, command):
    assert run(command, cakes) is None, command


def test_a_command_aimed_at_every_file_is_not_aimed_at_the_notes(cakes):
    """`rm -rf *` stays as the hold has always read it: free (a tripwire, not a wall)."""
    assert run("rm -rf *", cakes) is None


def test_reading_a_note_with_the_file_tools_is_free(cakes):
    assert held("read_file", {"path": "brain/x.md"}, cakes) is None
    assert held("search_files", {"pattern": "price", "path": "brain"}, cakes) is None


def test_an_owner_s_own_brain_is_free_and_brain_notes_is_refused(cakes):
    (cakes / "brain").mkdir()

    assert write("brain/mine.md", cakes) is None
    assert notes(write("Brain notes/x.md", cakes))


def test_a_file_tool_through_a_link_into_the_notes_is_refused(cakes):
    (cakes / "brain").mkdir()
    (cakes / "brain" / ".joyfillia-notes").write_text("")
    junction(cakes / "site" / "kept", cakes / "brain")

    assert notes(write("site/kept/x.md", cakes))


def test_the_notes_refusal_wins_over_a_card_for_the_same_command(cakes, tmp_path):
    """A command that also changes something the Owner would be asked about is refused: an
    approval of the card must not carry a write into the notes with it."""
    found = run(f"echo hi > {tmp_path / 'out.txt'} && echo hi > brain/x.md", cakes)

    assert notes(found)


def test_a_note_written_from_outside_the_folder_is_still_the_folder_s_notes(cakes, tmp_path):
    """Work outside every Workspace is not held, as before: the notes rule is the Workspace's."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    assert held("write_file", {"path": "x.md", "content": "x"}, elsewhere, workspace=cakes) is None


# ── the rule: the skills wait for the Owner ────────────────────────────────────


@pytest.mark.parametrize(
    "path",
    [".agents/skills/x/SKILL.md", ".hermes/skills/x/SKILL.md", ".AGENTS\\SKILLS\\x\\SKILL.md", ".agents/skills/x/run.py"],
)
def test_a_file_tool_writing_a_skill_is_asked_about(cakes, path):
    found = write(path, cakes)

    assert skills(found)
    assert found.headline() == "An Agent wants to change the skills of this folder"
    assert "skills" in found.refusal() and "do not try another way" in found.refusal()
    assert "instructions" in found.explained()


@pytest.mark.parametrize(
    "command",
    ["copy evil.md .agents\\skills\\x\\SKILL.md", "echo x > .agents/skills/x/SKILL.md", "mkdir .agents\\skills\\x",
     "Set-Content .hermes\\skills\\x\\SKILL.md hi", "rm -rf .agents", "mklink /J .agents site\\tools",
     "move .agents\\skills\\x old"],
)
def test_a_command_that_changes_the_skills_is_asked_about(cakes, command):
    assert skills(run(command, cakes)), command


@pytest.mark.parametrize("command", ["type .agents\\skills\\x\\SKILL.md", "cat .hermes/skills/x/SKILL.md", "cp .agents/skills/x/SKILL.md site/"])
def test_reading_the_skills_is_free(cakes, command):
    assert run(command, cakes) is None, command


def test_reading_a_skill_with_the_file_tools_is_free(cakes):
    assert held("read_file", {"path": ".agents/skills/x/SKILL.md"}, cakes) is None


def test_a_file_tool_through_a_link_into_the_skills_is_asked_about(cakes):
    (cakes / ".agents" / "skills").mkdir(parents=True)
    junction(cakes / "site" / "tools", cakes / ".agents" / "skills")

    assert skills(write("site/tools/x/SKILL.md", cakes))


def test_the_folder_reached_through_a_link_holds_its_skills_and_notes(cakes, tmp_path):
    """`.AGENTS\\SKILLS` named through a link to the Workspace's folder: the same folder."""
    link = tmp_path / "shortcut"
    junction(link, cakes)

    skill = {"path": str(link / ".AGENTS" / "SKILLS" / "x" / "SKILL.md"), "content": "x"}
    as_hermes = folder.outside("write_file", skill, base=str(cakes), resolve=os.path.realpath, workspaces=[("Cakes", str(cakes))])
    as_written = held("write_file", skill, cakes)

    assert skills(as_hermes)
    assert skills(as_written)  # by its own name, not as a change outside the folder
    assert notes(held("write_file", {"path": str(link / "brain" / "x.md"), "content": "x"}, cakes))


# ── a worker in its copy ───────────────────────────────────────────────────────


@pytest.fixture
def copy(cakes):
    made = cakes / ".worktrees" / "ada"
    made.mkdir(parents=True)
    (made / ".git").write_text("gitdir: ../../.git/worktrees/ada\n")
    return made


def test_a_worker_is_refused_the_notes_inside_its_copy(cakes, copy):
    found = held("write_file", {"path": "brain/x.md", "content": "x"}, copy, workspace=cakes, held=str(copy))

    assert notes(found)


def test_a_worker_is_refused_the_folder_s_own_notes_too(cakes, copy):
    found = held("write_file", {"path": str(cakes / "brain" / "x.md"), "content": "x"}, copy, workspace=cakes, held=str(copy))

    assert notes(found)


def test_a_worker_s_change_to_the_skills_in_its_copy_is_asked_about(cakes, copy):
    found = held("write_file", {"path": ".agents/skills/x/SKILL.md", "content": "x"}, copy, workspace=cakes, held=str(copy))

    assert skills(found)


def test_a_worker_s_command_into_the_notes_of_its_copy_is_refused(cakes, copy):
    assert notes(run("echo hi > brain\\x.md", copy, workspace=cakes, held=str(copy)))


def test_work_in_a_copy_that_is_no_worker_s_is_held_in_the_copy_too(cakes, copy):
    assert notes(held("write_file", {"path": "brain/x.md", "content": "x"}, copy, workspace=cakes))
    assert skills(held("write_file", {"path": ".hermes/skills/x", "content": "x"}, copy, workspace=cakes))


# ── the Owner's own file doors are not held ────────────────────────────────────


def test_the_owner_s_own_file_door_writes_notes_and_skills(cakes):
    files.write_file(str(cakes), "brain/Decisions.md", "- Orders before noon\n", new=True)
    files.write_file(str(cakes), ".agents/skills/plain/SKILL.md", "Write in plain words.\n", new=True)

    assert (cakes / "brain" / "Decisions.md").read_text() == "- Orders before noon\n"
    assert (cakes / ".agents" / "skills" / "plain" / "SKILL.md").read_text() == "Write in plain words.\n"


# ── what only Windows can show ─────────────────────────────────────────────────


def short(path):
    """The whole 8.3 short form of a path that exists (Windows only): every part of it short."""
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    assert ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, 32768)
    return buffer.value


@pytest.mark.skipif(not ON_WINDOWS, reason="a junction and an 8.3 short name exist only on Windows")
def test_windows_a_real_junction_and_short_name_into_the_skills_are_asked_about(cakes):
    (cakes / ".agents" / "skills").mkdir(parents=True)
    junction(cakes / "site" / "tools", cakes / ".agents" / "skills")
    assert skills(write("site\\tools\\x\\SKILL.md", cakes))
    assert skills(write(os.path.join(short(cakes / ".agents"), "skills", "x", "SKILL.md"), cakes))


@pytest.mark.skipif(not ON_WINDOWS, reason="8.3 short names exist only on Windows")
def test_windows_every_part_short_and_the_end_not_there_yet_is_still_the_skills(cakes):
    """The parents short, `.agents` short, `skills` and the file not made yet: the long form of the
    longest part that exists, then the rest."""
    (cakes / ".agents").mkdir()
    shorts = short(cakes / ".agents")

    longs = os.path.join(folder.long_form(str(cakes / ".agents")), "skills", "x")
    assert os.path.normcase(folder.long_form(os.path.join(shorts, "skills", "x"))) == os.path.normcase(longs)
    assert folder.in_skills(os.path.join(shorts, "skills", "x", "SKILL.md"), str(cakes))
    assert skills(write(os.path.join(shorts, "skills", "x", "SKILL.md"), cakes))
    assert skills(run(f'echo x > "{os.path.join(shorts, "skills", "x", "SKILL.md")}"', cakes))
    (cakes / ".hermes").mkdir()
    assert skills(write(os.path.join(short(cakes / ".hermes"), "skills", "y"), cakes))


@pytest.mark.skipif(not ON_WINDOWS, reason="8.3 short names exist only on Windows")
def test_windows_the_notes_spelled_in_short_names_are_refused(cakes):
    (cakes / "brain").mkdir()
    (cakes / "brain" / ".joyfillia-notes").write_text("")
    parent = short(cakes)

    assert folder.in_notes(os.path.join(parent, "brain", "x.md"), str(cakes))
    assert notes(write(os.path.join(parent, "brain", "x.md"), cakes))
    assert notes(write(os.path.join(short(cakes / "brain"), "new", "x.md"), cakes))
    assert notes(run(f'Set-Content "{os.path.join(parent, "BRAIN", "x.md")}" hi', cakes))


@pytest.mark.skipif(not ON_WINDOWS, reason="8.3 short names exist only on Windows")
def test_windows_brain_notes_spelled_in_short_names_are_refused(cakes):
    (cakes / "brain").mkdir()  # the Owner's own: the notes are in `Brain notes`
    (cakes / "Brain notes").mkdir()

    assert notes(write(os.path.join(short(cakes / "Brain notes"), "x.md"), cakes))
    assert notes(write(os.path.join(short(cakes), "BRAINN~1", "x.md"), cakes))
    assert not folder.in_notes(os.path.join(short(cakes), "brain", "mine.md"), str(cakes))


@pytest.mark.skipif(not ON_WINDOWS, reason="a different case reaching the same folder needs Windows's file system")
def test_windows_a_real_brain_folder_named_in_capitals_is_the_notes(cakes):
    (cakes / "brain").mkdir()
    (cakes / "brain" / ".joyfillia-notes").write_text("")

    assert folder.notes_folder(str(cakes)).lower() == str(cakes / "brain").lower()
    assert notes(write("BRAIN\\x.md", cakes))
    assert notes(run("Set-Content BRAIN\\x.md hi", cakes))


# ── after the review (brief 067) ───────────────────────────────────────────────


@pytest.mark.parametrize(
    "inner",
    ["brain/.joyfillia-notes", "BRAIN/.Joyfillia-Notes", "brain/.joyfillia-notes.", "Brain notes/.joyfillia-notes"],
)
def test_067_1_the_marker_is_refused_in_either_folder_even_beside_an_owner_s_own_brain(cakes, inner):
    (cakes / "brain").mkdir()  # the Owner's own: free, but its marker is not

    assert notes(write(inner, cakes)), inner
    assert notes(run(f'touch "{inner}"', cakes)), inner
    assert notes(run(f'rm "{inner}"', cakes)), inner


def test_067_1_the_owner_s_own_brain_stays_free_but_for_the_marker(cakes):
    (cakes / "brain").mkdir()

    assert write("brain/mine.md", cakes) is None
    assert run("rm brain/mine.md", cakes) is None


def test_067_1_a_marker_in_brain_never_moves_the_notes_away_from_brain_notes(cakes):
    """Joyfillia already writes `Brain notes` (marked). A marker appearing in the Owner's `brain` (by a
    program the guard cannot see) does not make `brain` the notes, nor free `Brain notes`."""
    (cakes / "brain").mkdir()
    (cakes / "Brain notes").mkdir()
    (cakes / "Brain notes" / ".joyfillia-notes").write_text("")
    (cakes / "brain" / ".joyfillia-notes").write_text("")

    assert folder.notes_folder(str(cakes)) == os.path.join(str(cakes), "Brain notes")
    assert notes(write("Brain notes/Front page.md", cakes))
    assert notes(run("rm -rf 'Brain notes'", cakes))


def test_067_1_with_both_folders_marked_both_are_held(cakes):
    for name in ("brain", "Brain notes"):
        (cakes / name).mkdir()
        (cakes / name / ".joyfillia-notes").write_text("")

    assert notes(write("brain/x.md", cakes))
    assert notes(write("Brain notes/x.md", cakes))


@pytest.mark.parametrize("inner", ["?rain/a.md", "[b]rain/a.md", "*ain/a.md", "*rain*/a.md", "?????/a.md", "[a-c]rain"])
def test_067_2_any_pattern_that_takes_brain_is_aimed_at_the_notes(cakes, inner):
    assert folder.in_notes(os.path.join(str(cakes), inner), str(cakes)), inner
    assert notes(run(f"echo x > {inner}", cakes)), inner


@pytest.mark.parametrize("inner", ["?agents/skills/x", "[.]agents/skills/x", "*gents/skills/x", ".?ermes/skills/y", "*agents*/s?ills/x"])
def test_067_2_any_pattern_that_takes_agents_or_hermes_is_aimed_at_the_skills(cakes, inner):
    assert folder.in_skills(os.path.join(str(cakes), inner), str(cakes)), inner


@pytest.mark.parametrize("command", ["rm -rf *", "rm -rf **", "chmod -R 644 *"])
def test_067_2_a_bare_star_stays_free(cakes, command):
    assert run(command, cakes) is None, command


@pytest.mark.parametrize(
    "command",
    ["cp -l brain/a.md hard", "cp --link brain/a.md hard", "cp -al brain kept", "ln brain/a.md hard", "link brain/a.md hard",
     "mklink /H hard brain\\a.md", "fsutil hardlink create hard brain\\a.md",
     "New-Item -ItemType HardLink -Path hard -Target brain\\a.md", "rsync -a --link-dest=brain site/ kept/"],
)
def test_067_3_a_hard_link_made_from_a_note_is_a_change_to_it(cakes, command):
    assert notes(run(command, cakes)), command


@pytest.mark.parametrize(
    "command",
    ["cp -l .agents/skills/x/SKILL.md y", "fsutil hardlink create y .agents\\skills\\x\\SKILL.md", "ln .hermes/skills/x/SKILL.md y",
     "New-Item -ItemType HardLink -Path y -Value .agents\\skills\\x\\SKILL.md"],
)
def test_067_3_a_hard_link_made_from_a_skill_is_asked_about(cakes, command):
    assert skills(run(command, cakes)), command


def test_067_3_an_ordinary_copy_out_of_the_notes_stays_free(cakes):
    assert run("cp brain/a.md site/a.md", cakes) is None
    assert run("cp -r brain site/kept", cakes) is None


def test_067_4_in_a_worker_s_copy_the_notes_are_named_by_the_workspace(cakes, copy):
    """The Workspace's notes are `Brain notes` (its own `brain` is the Owner's); the copy has no notes
    of its own (they are kept out of the history), so its name is taken from the Workspace."""
    (cakes / "brain").mkdir()

    as_worker = held("write_file", {"path": "Brain notes/a.md", "content": "x"}, copy, workspace=cakes, held=str(copy))
    assert notes(as_worker)
    assert held("write_file", {"path": "brain/a.md", "content": "x"}, copy, workspace=cakes, held=str(copy)) is None
    assert notes(held("write_file", {"path": "Brain notes/a.md", "content": "x"}, copy, workspace=cakes))
