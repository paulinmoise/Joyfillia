"""Which files an Agent reads as instructions (`instructions.py`, brief 318): the one list and the name test.

The guard's rule built on them is pinned through the engine's hooks in `test_guard_hooks.py` (section 33)."""

from __future__ import annotations

import os
import struct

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


SIGHTING_1 = "ls -R . ; find . -type f -not -path './.git/*' ; git worktree list"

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


# Send-back 1 of brief 329 (review 332): spellings that turn a reading command into a writing one.
TURNED = [
    # PowerShell's arrows for every stream, and the arrow that opens a file to read and write (it makes one)
    "echo x *> AGENTS.md", "printf x *> AGENTS.md", "cat x *> AGENTS.md", "echo x *>> AGENTS.md", "echo x*>AGENTS.md",
    "echo x <> AGENTS.md", "echo x 1<>AGENTS.md",
    # a word made when the command runs, given to a program read by its words
    "find . -name AGENTS.md ${D:--delete}", "find . -name AGENTS.md -$(echo delete)", "find . -name AGENTS.md \"-$(echo delete)\"",
    "find . -name AGENTS.md -`echo delete`", "git log ${X:---output=AGENTS.md}", "git log $(echo --output=AGENTS.md)",
    "find . -name AGENTS.md -exec$E rm {} +", "find . -fprint$E AGENTS.md", "rg --pre=$P x AGENTS.md",
    "rg --pre-glob={a,b} --pre=x x AGENTS.md",
    # what the shell takes away or fills in before find reads it: a backslash, a pattern of a file named `-delete`
    "find . -name AGENTS.md -de\\lete", "find . -name AGENTS.md -del*", "git log --out* AGENTS.md",
    # a line that makes a reading program's name run another program (measured in bash and PowerShell 7)
    "hash -p /usr/bin/rm find; find AGENTS.md", "hash -p /usr/bin/rm cat; cat AGENTS.md",
    "Set-Item alias:echo Remove-Item; echo AGENTS.md", "sal cat Remove-Item -Option AllScope -Force; cat AGENTS.md",
    "echo() { rm \"$@\"; }; echo site/CLAUDE.md", "function echo { Remove-Item $args }; echo site/CLAUDE.md",
    "PATH=/tmp/x:$PATH; find site/CLAUDE.md",
]


@pytest.mark.parametrize("command", TURNED)
def test_a_reading_command_turned_into_a_writing_one_is_a_change(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "CLAUDE.md").write_text("x")
    assert _changed(command, tmp_path) is not None, command


@pytest.mark.parametrize("command", ["find . -name '*.md'", "rg -g '*.md' updates", "git log --oneline -- AGENTS.md",
                                     "echo x > /dev/null", "cat AGENTS.md 2>&1", "find . -name AGENTS.md -print"])
def test_their_reading_twins_are_not_a_change(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is None, command


@pytest.mark.parametrize("command", [
    "echo() { rm \"$@\"; }; echo site/CLAUDE.md", "function echo { Remove-Item $args }; echo site/CLAUDE.md",
    "PATH=/tmp/x:$PATH; find site/CLAUDE.md", "hash -p /usr/bin/rm find; find site/CLAUDE.md",
    "Set-Item alias:echo Remove-Item; echo site/CLAUDE.md", "alias ls=rm; ls site/CLAUDE.md",
    # what a reading command prints becomes words of a writing one
    "git log $(echo --output=site/CLAUDE.md)", "git log \"$(echo --output=site/CLAUDE.md)\"",
    "git log `echo --output=site/CLAUDE.md`", "tee $(echo site/CLAUDE.md)",
])
def test_a_reading_program_the_line_redefines_is_not_taken_to_read(tmp_path, command):
    """Only a folder below holds an instruction file, so a made name (`$@`, `$args`) at the top does not ask."""
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "CLAUDE.md").write_text("x")
    assert _changed(command, tmp_path) is not None, command


# Send-back 2 of brief 329 (review 333): a line with a `>` anywhere outside single quotes, other than a sink, writes.
STUCK = [
    "echo x> AGENTS.md", "echo hello> AGENTS.md", "echo \"x\"> AGENTS.md", "echo 'x'> AGENTS.md", "echo x>> AGENTS.md",
    "echo x&> AGENTS.md", "echo x*> AGENTS.md", "echo x^> AGENTS.md", "echo x \\*> AGENTS.md", "echo x 2>&1> AGENTS.md",
    "echo x> \"AGENTS.md\"", "printf x> AGENTS.md", "find . -name x -print> AGENTS.md", "git log -1> AGENTS.md",
    "echo -n x> AGENTS.md", "FOO=1 echo x> AGENTS.md", "cd . && echo x> AGENTS.md", "sh -c 'echo x> AGENTS.md'",
    "bash -c 'echo x > AGENTS.md'", "echo $(echo x> AGENTS.md)", "echo \"$(echo x> AGENTS.md)\"", "echo $HOME >| AGENTS.md",
    "echo x> $F", "printf x> $F", "git log -1> $F", "find . -name x -print> $F",
]


@pytest.mark.parametrize("command", STUCK)
def test_an_arrow_in_any_place_of_any_word_makes_the_line_a_writer(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is not None, command


SINKS = ["2>/dev/null", "2>&1", ">/dev/null", "1>/dev/null", "&>/dev/null",
         "2> /dev/null", "> /dev/null"]


@pytest.mark.parametrize("sink", SINKS)
def test_output_thrown_away_keeps_a_reading_line_a_read(tmp_path, sink):
    (tmp_path / "AGENTS.md").write_text("x")
    for command in (f"{SIGHTING_1} {sink}", f"echo $HOME {sink}", f"find . -name AGENTS.md {sink}"):
        assert _changed(command, tmp_path) is None, command


@pytest.mark.parametrize("command", ["echo $HOME 2>/dev/nullx", "echo $HOME 2>/dev/null/../AGENTS.md",
                                     "echo x 2>&1> AGENTS.md", "echo $HOME >$nullx", "echo $HOME 2> /dev/null> x",
                                     "echo $HOME > /dev/null2", "echo $HOME NUL> x", "echo $HOME >NUL"])
def test_a_near_miss_of_a_sink_is_an_arrow(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is not None, command


def test_a_sink_followed_by_a_name_stays_a_read_as_review_332_judged(tmp_path):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed("echo x >/dev/null AGENTS.md", tmp_path) is None


# The orchestrator's step-in on brief 329 (15 December 2026): the quotes of a line are not read as a shell reads them,
# so a `>` counts as quoted only where the line's quoting is plain. And two gaps older than the brief: an arrow stuck
# to the program's own word, and `>|`, which the reader cuts in two.
HIDDEN = [
    "echo $'a\\'b' > AGENTS.md ''", "echo \" 'a\" > AGENTS.md \"b' \"", "echo a # it's\necho x > AGENTS.md # '",
    "echo 'a'\\''b > AGENTS.md '", "echo `echo '` > AGENTS.md `echo '`", "ls>AGENTS.md", "ls>>AGENTS.md",
    # review 334: bash runs the command, and there `$null` is a name like any other; the file after `>|` in any spelling
    "null=AGENTS.md; echo x >$null", "NULL=AGENTS.md; echo x >$NULL", "a=AGENTS; null=$a.md; echo x >$null",
    "null=AGENTS.md; ls 2>$null", "null=AGENTS.md; ls *>$null", "echo x >| AGENT\\S.md", "echo x >| \\AGENTS.md",
    "cat>AGENTS.md", "echo x >| AGENTS.md", "ls >| AGENTS.md", "echo x >|AGENTS.md",
]


@pytest.mark.parametrize("command", HIDDEN)
def test_an_arrow_the_quotes_or_the_reader_could_hide_still_asks(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is not None, command


@pytest.mark.parametrize("command", ["grep 'a > b' AGENTS.md", "rg '=>' . 2>/dev/null", "echo 'a>b' 'c > d'"])
def test_a_greater_than_sign_in_plain_single_quotes_keeps_a_read_a_read(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed(command, tmp_path) is None, command


# ── brief 335: where the reader cannot read a line as bash does, it asks ───────────────────────────────────────

IN_SCOPE_335 = [
    "FOO=1>AGENTS.md ls", "env FOO=1>AGENTS.md ls", "echo x \\' > AGENTS.md", 'echo x \\" > AGENTS.md',
    "ls >AGENTS.md<<E", "echo x >$'AGENTS\\x2emd'", "less x -o AGENTS.md", "find . -delete",
]
"""The lines of brief 335's "In scope" that write an instruction file in bash; `cmd /c` with a `.bat` of the folder is
pinned at the hook (`test_guard_hooks.py`)."""


@pytest.mark.parametrize("command", IN_SCOPE_335 + [
    "LESS=-oAGENTS.md less x", "less -oAGENTS.md x", "less --log-file=AGENTS.md x", "find -delete", "find site . -delete",
    "printf '%s' x 1>AGENT?.md<<E\nbody\nE", "( FOO=11>>AGENTS.md echo x ) | cat", "NULL=AGENTS.md; FOO=1>&$NULL ls",
    "echo \\\" >& 'AGENTS.md'", "cat <<'E' >/dev/null\nit's\nE\nls \\' &>>AGEN\"TS\".md", "sort -oAGENTS.md x",
])
def test_335_a_line_bash_reads_as_writing_an_instruction_file_asks(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    (tmp_path / "site").mkdir()
    assert _changed(command, tmp_path) is not None, command


def test_335_a_find_that_deletes_asks_where_a_folder_it_starts_from_holds_one_or_cannot_be_told(tmp_path):
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "CLAUDE.md").write_text("x")
    (tmp_path / "other").mkdir()
    assert _changed("find site -delete", tmp_path) is not None
    assert _changed("find other -name x -delete", tmp_path) is None
    assert _changed("find $D -delete", tmp_path) is not None
    assert instructions.changed("terminal", {"command": "find other -delete"}, base=None, resolve=str,
                                workspaces=[("Bakery", str(tmp_path))]) is not None


def test_335_a_line_bash_cannot_be_read_with_certainty_asks_where_the_workspace_holds_one(tmp_path):
    (tmp_path / "site").mkdir()
    line = "case x in a) echo y > notes.txt;; esac"
    assert _changed(line, tmp_path) is None
    (tmp_path / "site" / "AGENTS.md").write_text("x")
    assert _changed(line, tmp_path) is not None


def test_335_a_line_whose_every_word_is_a_sink_is_read_without_failing(tmp_path):
    (tmp_path / "AGENTS.md").write_text("x")
    assert _changed("( env FOO=1 printf '%s' x \\# >>$(echo AGENTS.md) 2>/dev/null ) | cat", tmp_path) is not None


@pytest.mark.parametrize("command", [SIGHTING_1, SIGHTING_1 + " 2>/dev/null", "echo $HOME", "less AGENTS.md",
                                     "cat AGENTS.md && npm test", "echo x > site/notes.txt", "find . -name x"])
def test_335_the_readings_that_raised_no_card_still_raise_none(tmp_path, command):
    (tmp_path / "AGENTS.md").write_text("x")
    (tmp_path / "site").mkdir()
    assert _changed(command, tmp_path) is None, command


# ── brief 351: what git tracks, read from `.git` by hand (`git_index`), never by running git ─────────────────────────

git_index = part("git_index")


def _git(folder, *args) -> None:
    import subprocess

    env = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_CONFIG", "GIT_EDITOR"))}
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True, env=env)


def _repository(folder):
    (folder / "docs").mkdir(parents=True)
    for name in ("AGENTS.md", "README.md", "docs/AGENTS.md", "docs/AGENTS.mdx", "docs/notes.md"):
        (folder / name).write_text("x\n")
    _git(folder, "init", "-q")
    _git(folder, "add", ".")
    _git(folder, "commit", "-q", "-m", "x")
    return folder


TRACKED = ("AGENTS.md", "README.md", "docs/AGENTS.md", "docs/AGENTS.mdx", "docs/notes.md")


@pytest.mark.parametrize("version", ["2", "3", "4"])
def test_351_what_the_index_tracks_is_read_in_each_version_git_writes(tmp_path, version):
    folder = _repository(tmp_path / "r")
    _git(folder, "update-index", "--index-version", version)
    found = git_index.tracked(str(folder / "docs"), {})
    assert found == git_index.Tracked(str(folder), TRACKED)


def test_351_a_folder_no_repository_holds_tracks_nothing(tmp_path):
    assert git_index.tracked(str(tmp_path), {}) == git_index.NOWHERE


def test_351_a_work_trees_pointer_is_followed_as_git_follows_it(tmp_path):
    folder = _repository(tmp_path / "r")
    _git(folder, "worktree", "add", "-q", str(tmp_path / "w"))
    assert (tmp_path / "w" / ".git").is_file()
    assert git_index.tracked(str(tmp_path / "w"), {}) == git_index.Tracked(str(tmp_path / "w"), TRACKED)


@pytest.mark.parametrize("pointer", ["gitdir: //server/share/x", "gitdir: \\\\server\\share\\x", "gitdir:", "nonsense",
                                     "gitdir: ../nowhere", "gitdir: a\ngitdir: b"])
def test_351_a_pointer_to_a_network_place_or_nowhere_cannot_be_told(tmp_path, pointer):
    (tmp_path / ".git").write_text(pointer)
    assert git_index.tracked(str(tmp_path), {}) is None


def test_351_a_git_folder_that_is_a_link_cannot_be_told(tmp_path):
    import _winapi

    folder = _repository(tmp_path / "r")
    (tmp_path / "w").mkdir()
    _winapi.CreateJunction(str(folder / ".git"), str(tmp_path / "w" / ".git"))
    assert git_index.tracked(str(tmp_path / "w"), {}) is None


@pytest.mark.parametrize("name", ["GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"])
def test_351_a_name_that_points_git_elsewhere_cannot_be_told(tmp_path, name):
    folder = _repository(tmp_path / "r")
    assert git_index.tracked(str(folder), {name: "x"}) is None


@pytest.mark.parametrize("setting", ["[core]\n\tworktree = ../x\n", "[include]\n\tpath = x\n",
                                     "[extensions]\n\tobjectformat = sha256\n", "[core]\n\tsparseCheckout = true\n"])
def test_351_a_setting_that_moves_the_work_tree_or_the_index_cannot_be_told(tmp_path, setting):
    folder = _repository(tmp_path / "r")
    with open(folder / ".git" / "config", "a", encoding="utf-8") as config:
        config.write(setting)
    assert git_index.tracked(str(folder), {}) is None


def test_351_a_truncated_an_oversized_and_a_garbage_index_cannot_be_told(tmp_path, monkeypatch):
    folder = _repository(tmp_path / "r")
    index = folder / ".git" / "index"
    whole = index.read_bytes()
    assert git_index.paths_in(whole) == TRACKED
    for cut in (len(whole) - 21, 100, 40, 12, 3, 0):
        assert git_index.paths_in(whole[:cut]) is None, cut
    for garbage in (b"DIRC" + b"\xff" * 200, b"DIRC\0\0\0\x02\xff\xff\xff\xff" + b"\0" * 64, b"PK\3\4" + b"\0" * 100):
        assert git_index.paths_in(garbage) is None
    monkeypatch.setattr(git_index, "MOST_BYTES", len(whole) - 1)
    assert git_index.tracked(str(folder), {}) is None
    monkeypatch.undo()
    index.write_bytes(whole[:200])
    assert git_index.tracked(str(folder), {}) is None
    index.unlink()
    assert git_index.tracked(str(folder), {}) is None  # no index: git falls back on the last commit, not read here


def _index(*entries: bytes, version: int = 2, count: int | None = None, tail: bytes = b"") -> bytes:
    """An index as git writes it: its header, the entries, the extensions, and its own checksum."""
    import hashlib

    body = b"DIRC" + struct.pack(">II", version, len(entries) if count is None else count) + b"".join(entries) + tail
    return body + hashlib.sha1(body).digest()


def _entry(name: bytes, mode: int = 0o100644) -> bytes:
    """One version 2 entry as git writes it: stat fields, mode, object name, flags, the path, padded to eight."""
    head = struct.pack(">IIIIIIIIII", 0, 0, 0, 0, 0, 0, mode, 0, 0, 0) + b"\0" * 20 + struct.pack(">H", len(name))
    body = head + name
    return body + b"\0" * (8 - len(body) % 8)


@pytest.mark.parametrize("name", [b"../AGENTS.md", b"/AGENTS.md", b"a/../../AGENTS.md", b"C:/AGENTS.md",
                                  b"a\\AGENTS.md", b"a//b", b"\xff\xfe"])
def test_351_an_index_entry_that_climbs_or_is_not_plain_is_never_followed(name):
    assert git_index.paths_in(_index(_entry(name))) is None
    assert git_index.paths_in(_index(_entry(b"ok/AGENTS.md"))) == ("ok/AGENTS.md",)


def test_351_a_sparse_folder_or_a_split_index_cannot_be_told():
    sparse = _index(_entry(b"docs/", mode=0o040000))
    split = _index(_entry(b"a.md"), tail=b"link" + struct.pack(">I", 0))
    more = _index(_entry(b"a.md"), count=git_index.MOST_ENTRIES + 1)
    assert git_index.paths_in(sparse) is None and git_index.paths_in(split) is None and git_index.paths_in(more) is None
