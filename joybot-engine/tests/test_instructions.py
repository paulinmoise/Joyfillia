"""Which files an Agent reads as instructions (`instructions.py`, brief 318): the one list and the name test.

The guard's rule built on them is pinned through the engine's hooks in `test_guard_hooks.py` (section 33)."""

from __future__ import annotations

import pytest
from conftest import part

instructions = part("instructions")
library = part("library")
notes = part("notes")

READ_BY_THE_ENGINE = ["AGENTS.md", "AGENTS.override.md", "CLAUDE.md", ".hermes.md", "HERMES.md", ".cursorrules",
                      "SOUL.md"]
READ_BY_OTHER_TOOLS = ["CLAUDE.local.md", "GEMINI.md", "copilot-instructions.md", ".windsurfrules", ".clinerules"]


@pytest.mark.parametrize("name", READ_BY_THE_ENGINE + READ_BY_OTHER_TOOLS)
def test_every_name_agents_of_the_common_tools_read_is_on_the_one_list(name):
    assert name.casefold() in instructions.INSTRUCTIONS
    assert instructions.named(name)


def test_the_library_reads_the_same_list():
    assert library.an_agent_follows("GEMINI.md") and library.an_agent_follows("docs/Copilot-Instructions.md")


@pytest.mark.parametrize("spelled", [
    "agents.MD", "Agents.Md", "AGENTS.md.", "AGENTS.md ", "AGENTS.md. .", "AGENTS.md:evil", "AGENTS.md::$DATA",
    "HERMES~1.MD", "CURSOR~2", "AGENTS~1.MD", "COPILO~1.MD", "A*.md", "AGENT?.md", "[Aa]gents.md", "*.md", "*",
])
def test_a_name_is_taken_in_every_spelling_windows_reaches_it_by(spelled):
    assert instructions.named(spelled), spelled


@pytest.mark.parametrize("plain", ["notes.txt", "agents-list.md", "README.md", "AGENTS.mdx", "x.md", "brain",
                                   "B*.txt", "index.html", ""])
def test_an_ordinary_name_is_not_taken(plain):
    assert not instructions.named(plain), plain


def test_a_pattern_aimed_at_everything_is_taken_only_where_the_folder_holds_an_instruction_file(tmp_path):
    (tmp_path / "notes.txt").write_text("x\n")
    assert not instructions.named("*", folder=str(tmp_path))
    assert not instructions.named("*.md", folder=str(tmp_path))
    (tmp_path / "Agents.md").write_text("x\n")
    assert instructions.named("*", folder=str(tmp_path))
    assert instructions.named("*.md", folder=str(tmp_path))


def test_a_pattern_in_a_folder_that_cannot_be_listed_is_taken(tmp_path):
    assert instructions.named("*.md", folder=str(tmp_path / "not-there"))


def test_a_rule_of_cursor_is_taken_by_its_place():
    assert instructions.follows("site/.cursor/rules/style.mdc")
    assert not instructions.follows("site/rules/style.mdc")


def test_a_notes_page_named_like_a_new_instruction_file_is_written_under_another_name():
    assert notes.page_name("GEMINI").casefold() != "gemini"


@pytest.mark.parametrize("path", [
    ".claude/settings.json", "site/.codex/config.toml", ".gemini/settings.json", ".cursor/mcp.json", ".claude",
    ".Claude./hooks/x.sh", "CLAUDE~1/settings.json", ".claude:x/settings.json", ".c*",
])
def test_a_path_inside_a_coding_tools_settings_folder_is_taken(path):
    assert instructions.follows(path), path
    assert library.an_agent_follows(path)


@pytest.mark.parametrize("path", [".config/x.json", "site/claude/notes.md", "cursor.txt", ".github/workflows/x.yml"])
def test_a_path_outside_those_folders_is_not_taken(path):
    assert not instructions.follows(path), path


@pytest.mark.parametrize("path", [
    ".clinerules/a.md", ".mcp.json", "site/.MCP.json", ".windsurf/rules/a.md", ".roo/rules/a.md",
    ".github/instructions/a.instructions.md", "QWEN.md", ".hermes/config.yaml", "site/.hermes/x.md",
])
def test_the_other_tools_rule_folders_and_the_engines_own_are_taken(path):
    assert instructions.follows(path), path


@pytest.mark.parametrize("word", ["${X}TS.md", "$(echo AGENTS).md", "{AGENTS,b}.md", "`echo AGENTS`.md",
                                  "('AGEN'+'TS.md')", "$NAME"])
def test_a_name_made_when_the_command_runs_is_taken_where_the_folder_holds_an_instruction_file(tmp_path, word):
    (tmp_path / "notes.txt").write_text("x\n")
    assert not instructions.named(word, folder=str(tmp_path))
    (tmp_path / "AGENTS.md").write_text("x\n")
    assert instructions.named(word, folder=str(tmp_path))


# ── brief 329: a command that only reads, beside an instruction file ─────────────────────────────────────────────


def _changed(command, folder):
    return instructions.changed("terminal", {"command": command}, base=str(folder), resolve=str,
                                workspaces=[("Bakery", str(folder))])


@pytest.mark.parametrize("command", ["echo $HOME", "echo ${HOME}/x", "printf '%s' $USER", "echo {a,b}", "echo `ls`",
                                     "find . -type f -not -path './.git/*'", "git worktree list"])
def test_a_made_name_or_a_pattern_given_to_a_command_that_only_reads_is_not_a_change(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is None, command


@pytest.mark.parametrize("command", ["echo x > $F", "echo x >> `echo AGENTS`.md", "echo $HOME | tee $F",
                                     "find . -name AGENTS.md -delete", "find . -fprint AGENTS.md", "git worktree add $F",
                                     "echo `rm AGENTS.md`", "echo `date`"])
def test_its_writing_twin_is_still_a_change(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is not None, command
