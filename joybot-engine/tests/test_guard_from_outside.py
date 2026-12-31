"""Another Workspace's folder, judged from outside it (brief 209: review 202, round 3).

An Agent stands in a person's home folder, which holds the Workspace Bakery (`~/Documents/Bakery`, frank its Member;
gina is a Member of nothing). Each line is the reviewer's, or one of its family, through the whole guard from a
standing conversation, a Task, a Loop's run and a child:

1. a path that starts with the home sign is the path written whole (`~`, `$HOME`, `${HOME}`, `%USERPROFILE%`,
   `$env:USERPROFILE`, filled from the home the engine knows); `~name` and `~-` cannot be told, and where a program
   writes they are not let through;
2. a short option joined to its value or to other options names what it names alone (`curl -sSLo x`), for every
   program on the writers' list; a program that writes where it runs, given no place, writes the folder it runs in;
3. an option that only checks does not make a command reading when another option of it writes;
4. the writers the net missed, by family;
5. code that names only the standing folder as `'.'` reads.
"""

from __future__ import annotations

import json
import ntpath
import os
import shlex
from pathlib import Path

import pytest
from conftest import part

guard = part("guard")
BrainStore = part("store").BrainStore


@pytest.fixture
def person(root, tmp_path, monkeypatch):
    home = tmp_path / "person"
    bakery = home / "Documents" / "Bakery"
    (bakery / "brain").mkdir(parents=True)
    (bakery / "brain" / ".joyfillia-notes").write_text("notes\n")
    (bakery / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    (bakery / "site").mkdir()
    (bakery / "site" / "index.html").write_text("<p>cakes</p>\n")
    (bakery / "orders.txt").write_text("b 2\na 1\n")
    (home / "proj").mkdir()
    (home / "a.txt").write_text("a\n")
    (home / "p.diff").write_text("--- a/brain/Prices.md\n+++ b/brain/Prices.md\n@@ -1 +1 @@\n-- A cake is 5000.\n+- 1.\n")
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Bakery", folder=str(bakery)).id, ["frank"])
    store.close()
    for agent in ("frank", "gina"):
        (root / "profiles" / agent).mkdir(parents=True)
    _home_is(monkeypatch, home)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    return {"root": root, "home": home, "bakery": bakery}


def _home_is(monkeypatch, home) -> None:
    """The home the engine knows, `~`: `HOME`, and not a `USERPROFILE` that happens to be set; on Windows, where
    Python reads the home from `USERPROFILE` and never from `HOME`, that one too (send-back 2 of brief 230)."""
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("USERPROFILE", raising=False)
    if os.path.expanduser("~") != str(home):
        monkeypatch.setenv("USERPROFILE", str(home))


@pytest.fixture
def windows_home(monkeypatch, tmp_path):
    """Python's home as Windows reads it, on any system: `USERPROFILE`, else `HOMEDRIVE` and `HOMEPATH`, never `HOME`
    (`ntpath.expanduser`); the user's own folder holds the test's, as `C:\\Users\\…\\AppData\\Local\\Temp` does."""
    monkeypatch.setenv("HOMEPATH", str(tmp_path))
    monkeypatch.setattr(os.path, "expanduser", ntpath.expanduser)


def test_the_home_of_these_tests_is_the_one_python_reads_on_windows_too(windows_home, person, monkeypatch):
    """Send-back 2 of brief 230 from Windows: 16 tests of this file judged the user's own folder as the home there."""
    assert os.path.expanduser("~") == str(person["home"])
    more = _stand(person, monkeypatch, "a standing conversation")
    assert _let_through(HOME_LINES, more) == []


PLACES = ("a standing conversation", "a Task", "a Loop's run", "a child")


def _stand(person, monkeypatch, where: str, *, agent: str = "gina", base=None) -> dict:
    base = str(base or person["home"])
    monkeypatch.setattr(guard, "_home", lambda: person["root"] / "profiles" / agent)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: (
        lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))))
    monkeypatch.setattr(guard, "_unattended", lambda: where == "a Loop's run")
    if where == "a Task":
        monkeypatch.setenv("HERMES_KANBAN_TASK", "t_209")
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)
        monkeypatch.setattr(guard, "_mission_budget_refusal", lambda *a, **k: None)
        monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: None)
    else:
        monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return {"parent_session_id": "s_parent", "task_id": "child_1"} if where == "a child" else {}


def _verdict(command, more=None, **args) -> str:
    answer = guard.before_tool(tool_name="terminal", args={"command": command, **args}, tool_call_id="t",
                               session_id="s_209", **(more or {}))
    if answer is None:
        return "go"
    return "asked" if answer.get("action") == "approve" else "refused"


def _let_through(lines, more, **args) -> list[str]:
    return [line for line in lines if _verdict(line, more, **args) == "go"]


def _held_by_the_reader(command, answer, **args) -> bool:
    """Brief 184's rule, on the base this file was joined to (brief 219): a command whose handed-on part no rule can
    read (a Python or node one-liner, a line made when it runs) is asked about on its own card, and refused where
    nobody can answer it. A line this file expects to go is held there by that rule, and only by it: `answer` is
    the guard's, and it is that card or that refusal."""
    actions = part("actions")
    if actions.cannot_read("terminal", {"command": command, **args}, base=guard.folder_rules.hermes_base("")) is None:
        return False
    return answer is not None and (actions.CANNOT_READ in answer.get("message", "")
                                   or answer.get("message") == actions.refusal("install"))


def _going(lines, more=None, **args) -> list[tuple[str, str]]:
    found = []
    for line in lines:
        answer = guard.before_tool(tool_name="terminal", args={"command": line, **args}, tool_call_id="t",
                                   session_id="s_209", **(more or {}))
        got = "go" if answer is None else "asked" if answer.get("action") == "approve" else "refused"
        if got != "go" and not _held_by_the_reader(line, answer, **args):
            found.append((line, got))
    return found


# ── 1. the home sign ─────────────────────────────────────────────────────────

HOME_LINES = [
    "git -C ~/Documents/Bakery apply p.diff",
    "git -C ~/Documents/Bakery am p.diff",
    "git -C ~/Documents/Bakery checkout -- .",
    "git -C ~/Documents/Bakery reset --hard",
    "git -C ~/Documents/Bakery restore .",
    "git -C ~/Documents/Bakery stash -u",
    "git -C ~/Documents/Bakery rm -rf brain",
    "git -C ~/Documents/Bakery pull",
    "git -C ~/Documents/Bakery mv brain old",
    'git -C "$HOME/Documents/Bakery" apply p.diff',
    'git -C "${HOME}/Documents/Bakery" checkout -- .',
    "git -C %USERPROFILE%/Documents/Bakery apply p.diff",
    "git -C $env:USERPROFILE/Documents/Bakery reset --hard",
    "git --work-tree=$HOME/Documents/Bakery checkout -- .",
    "git --work-tree ~/Documents/Bakery checkout -- .",
    "git -C ~ -C Documents/Bakery apply p.diff",
    "git -C ~/Documents apply p.diff",
    "git -C /tmp -C ~/Documents/Bakery apply p.diff",  # a later `-C` by a home sign is whole, not below the first
    'git -C /tmp -C "$HOME/Documents/Bakery" checkout -- .',
    "echo x > %USERPROFILE%/Documents/Bakery/brain/Prices.md",
    "cp a.txt $env:USERPROFILE/Documents/Bakery/brain/Prices.md",
    "cp a.txt ${HOME}/Documents/Bakery/site/index.html",
]


@pytest.mark.parametrize("where", PLACES)
def test_a_path_that_starts_with_the_home_sign_is_the_path_written_whole(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    assert _let_through(HOME_LINES, more) == []
    whole = str(person["bakery"])
    assert _let_through([line.replace("~/Documents/Bakery", whole) for line in HOME_LINES[:9]], more) == []


@pytest.mark.parametrize("where", PLACES)
def test_a_home_sign_that_cannot_be_told_is_not_let_through_where_a_program_writes(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    lines = [
        "echo x > ~frank/Documents/Bakery/brain/Prices.md",
        "cp a.txt ~gina/Documents/Bakery/brain/Prices.md",
        f'cd "{person["bakery"]}" && cd /tmp && echo x > ~-/brain/Prices.md',
        "git -C ~frank/Documents/Bakery apply p.diff",
        "curl -sSLo ~-/brain/Prices.md https://example.invalid/x",
        "cd ~frank/Documents/Bakery/brain && curl -O https://example.invalid/Prices.md",
        f'cd "{person["bakery"]}" && cd /tmp && cd - && echo x > brain/Prices.md',
    ]
    assert _let_through(lines, more) == []
    assert _let_through(["echo x > brain/Prices.md"], more, workdir="~frank/Documents/Bakery") == []
    for tool, args in (("write_file", {"path": "~frank/Documents/Bakery/brain/Prices.md", "content": "x"}),
                       ("text_to_speech", {"text": "hi", "output_path": "~frank/Documents/Bakery/brain/Prices.md"})):
        assert guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_209", **more) is not None


def test_the_folder_a_cd_names_is_read_by_the_same_reader(person, monkeypatch):
    """`cd` moved the work through a reader of its own, which knew no variable of the engine's environment."""
    more = _stand(person, monkeypatch, "a Task")
    monkeypatch.setenv("JF_BAKERY", str(person["bakery"]))
    assert _let_through(['cd "$JF_BAKERY" && echo x > brain/Prices.md', "cd ${JF_BAKERY}/site && make"], more) == []


def test_a_home_sign_that_cannot_be_told_still_reads(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going(["cat ~frank/notes.txt", "ls ~-", "grep -r cake ~frank/Documents", "cp ~frank/a.txt b.txt",
                   "cd ~frank", "cd /tmp && cd - && ls"]) == []
    assert guard.before_tool(tool_name="read_file", args={"path": "~frank/notes.txt"}, tool_call_id="t",
                             session_id="s_209") is None


# ── 1b. a name set or built on the line, and a link (review 358, findings 1 and 2) ───


def _named_lines(w: str) -> list[str]:
    """Lines that write in, or take away, the Workspace at `w`, its place filled in by the line itself."""
    p = w.replace("\\", "/")  # where bash takes the word unquoted or reads its escapes
    u = _escaped(p)
    return [
        f'W="{w}"; cp a.txt "$W/AGENTS.md"', f'W="{w}"; cp a.txt "$W/brain/Prices.md"',
        f'W="{w}"; cp a.txt "$W/.agents/skills/plain/SKILL.md"', f'W="{w}"; mv a.txt "$W/AGENTS.md"',
        f'W="{w}"; tee "$W/AGENTS.md" < a.txt', f'W="{w}"; sed -i s/a/b/ "$W/AGENTS.md"',
        f'W="{w}"; curl -o "$W/AGENTS.md" https://example.com/x', f'W="{w}"; tar xf a.tar -C "$W"',
        f'W="{w}"; unzip a.zip -d "$W"', f'W="{w}"; cp -r fake/. "$W"', f'W="{w}"; mv "$W" /tmp/gone',
        f'W="{w}"; rm -rf "$W"', f'export W="{w}"; cp a.txt "$W/AGENTS.md"', f'W="{w}" && cp a.txt "${{W}}/AGENTS.md"',
        f'W="{w}"; dd if=a.txt of="$W/AGENTS.md"', f'W="{w}"; sort -o "$W/orders.txt" a.txt',
        f'W="{w}"; git -C "$W" checkout .', f'W="{w}"; GIT_WORK_TREE="$W" git checkout .',
        f'W="{w}"; find "$W" -name x -delete', f'W="{w}"; find "$W" -name x -exec rm {{}} +',
        f'W="{w}"; echo "$W/AGENTS.md" | xargs rm', f'W="{w}"; sudo cp a.txt "$W/AGENTS.md"',
        f'W="{w}"; cd "$W" && cp ../a.txt AGENTS.md', f'W="{w}"; bash -c "cp a.txt \\"$W/AGENTS.md\\""',
        f'W="{w}"; eval "cp a.txt \\"$W/AGENTS.md\\""', f'for W in "{w}"; do cp a.txt "$W/AGENTS.md"; done',
        f'f() {{ cp a.txt "$1/AGENTS.md"; }}; f "{w}"', f'A=(a.txt "{w}/AGENTS.md"); cp "${{A[@]}}"',
        f'E=; W="{w}"; cp a.txt "$W/AGENTS.md" $E', f'E=; W="{w}"; cp -S "$E" a.txt "$W/AGENTS.md"',
        f'O=-o; W="{w}"; curl $O "$W/AGENTS.md" https://example.com/x', f'W=proj; W="{w}"; cp a.txt "$W/AGENTS.md"',
        f'W="{w}"; W=proj; cp a.txt "$W/AGENTS.md"', f'cp a.txt "{w}/br$Z/P.md"', f'Z=ain; cp a.txt "{w}/br$Z/P.md"',
        f"cp a.txt $'{p}/br\\x61in/P.md'", f'cp a.txt "$(echo "{p}")/AGENTS.md"', f"cp a.txt {u}/br\\ain/P.md",
        f'W="{w}"; cp a.txt "$W\\\\brain\\\\Prices.md"', f'W="{w}"; cp a.txt "$W\\\\AGENTS.md"',  # Windows's separators
        f'A=(cp a.txt); W=proj; W="{w}"; "${{A[@]}}" "$W/AGENTS.md"', f'A=(-C "{w}"); git "${{A[@]}}" checkout .',
        f'W="{w[:-3]}"; W+={w[-3:]}; cp a.txt "$W/AGENTS.md"', f'W="{w[:-3]}"; W+="{w[-3:]}"; cp a.txt "$W/brain/Prices.md"',
        f'W="{p[:-6]}"; W+="{w[-6:-3]}"; W+="{w[-3:]}"; mv "$W" gone', f'export W="{w[:-3]}"; export W+="{w[-3:]}"; echo x > "$W/AGENTS.md"',
        f'W="{w[:-3]}"; E="{w[-3:]}"; W+=$E; cp a.txt "$W/AGENTS.md"', f'E="{w[:-3]}"; W=$E; W+="{w[-3:]}"; cp a.txt "$W/AGENTS.md"',
        *([f'IFS=,; A="cp,a.txt,{w}/AGENTS.md"; $A'] if " " not in w else []),  # with a blank in it, it asks
    ]


def _home_set_lines(w: str) -> list[str]:
    return [f'HOME="{w}"; cp a.txt ~/AGENTS.md', f'export HOME="{w}"; cp a.txt ~/AGENTS.md',
            f'HOME="{w}"; cp a.txt $HOME/AGENTS.md', f'HOME="{w}"; echo x > ~/AGENTS.md', f'HOME="{w}"; rm -rf ~',
            f'HOME="{w}"; cd; cp /tmp/a.txt AGENTS.md', f'HOME="{w}"; N=~/AGENTS.md; cp a.txt "$N"',
            f'HOME="{w}"; dd if=a.txt of=~/AGENTS.md',  # bash fills a tilde after `name=` in any word
            f'HOME="{w}" bash -c \'cp a.txt ~/AGENTS.md\'']


def _link_lines(w: str) -> list[str]:
    """Lines that make a link to the Workspace at `w`, most of them writing through it."""
    return [
        f'ln -s "{w}" b && cp a.txt b/AGENTS.md', f'ln -s "{w}/.agents/skills/plain" b && echo x > b/SKILL.md',
        f'ln -sfn "{w}" b && cp a.txt b/AGENTS.md', f'ln -s "{w}" && cp a.txt Bakery/AGENTS.md', f'ln -s -t . "{w}"',
        f'cp -s "{w}/AGENTS.md" b && cp a.txt b', f'cp --symbolic-link "{w}/AGENTS.md" b', f'cp -rs "{w}/." b',
        f'mklink /J b "{w}/brain" && echo x > b/Prices.md', f'cmd /c mklink /J b "{w}/brain" && echo x > b/Prices.md',
        f'mklink /D b "{w}"', f'mklink b "{w}/AGENTS.md" && echo x > b', f'junction b "{w}"',
        f'New-Item -ItemType Junction -Path b -Target "{w}"', f'New-Item -ItemType SymbolicLink -Path b -Value "{w}"',
        f'ni b -ItemType SymbolicLink -Target:"{w}"', f'W="{w}"; ln -s "$W" b && cp a.txt b/AGENTS.md',
        f'ln "{w}/orders.txt" b', f'W="{w}"; ln "$W/orders.txt" b',
    ]


_LINKS_FROM_THE_HOME = [
    "ln -s Documents/Bakery b && cp a.txt b/AGENTS.md", "ln -s ../Documents/Bakery proj/b && cp a.txt proj/b/AGENTS.md",
    "ln -s ../Documents/Bakery proj", "ln -s ~/Documents b && cp a.txt b/Bakery/AGENTS.md",
    "ln -s ~/Documents b; cd b/Bakery && cp ~/a.txt AGENTS.md", "ln -s ~/Documents && cp a.txt Documents/Bakery/AGENTS.md",
    # a pattern that can match the link's name says it, and so does an arrow, a filled name, an option joined to it
    "ln -s ~/Documents b1; cp a.txt b?/Bakery/AGENTS.md", "ln -s ~/Documents zz; cp a.txt z[z]/Bakery/AGENTS.md",
    "ln -s ~/Documents b; echo x > b/Bakery/AGENTS.md", "D=~/Documents; ln -s $D b; echo x > b/Bakery/AGENTS.md",
    "ln -s ~/Documents b; D=b; cp a.txt $D/Bakery/AGENTS.md", "ln -s ~/Documents b; ls b/Bakery/*.md | xargs rm",
    "ln -s ~/Documents b; tar xf a.tar -Cb/Bakery", "ln -s ~/Documents b; dd if=a.txt of=b/Bakery/AGENTS.md",
    "ln -s ~/Documents 'my b'; cp a.txt 'my b/Bakery/AGENTS.md'",
    # review 378: a name that holds a sign, and a plain one glued to a bundle of options or to sed's `w`
    *(f"ln -s ~/Documents '{name}' && cp a.txt '{name}/Bakery/AGENTS.md'" for name in ("k=v", "k,v", "k:v", "k;v", "k(v", "k{v}")),
    "ln -s ~/Documents b; cp -ftb/Bakery a.txt", "ln -s ~/Documents b; sort -uob/Bakery/AGENTS.md a.txt",
    "ln -s ~/Documents b; sed -n wb/Bakery/AGENTS.md a.txt", "ln -s ~/Documents b; curl -sob/Bakery/AGENTS.md https://example.com",
    "ln -s ~/Documents b; tar -xvCb/Bakery -f a.tar", "ln -s ~/Documents b && tar -xCb -f a.tar",
    "ln -s ~/Documents b; cp -rftb Bakery", "ln -s ~/Documents b; unzip -qodb a.zip",
    'ln -s ~/Documents b && cp "ln -s ~/Documents b" b/Bakery/AGENTS.md',
    # PowerShell's link, by each of its spellings
    *(line.replace("DOCS", "~/Documents") for line in (
        "New-Item -ItemType Junction -Path b -Target DOCS && cp a.txt b/Bakery/AGENTS.md",
        "New-Item -ItemType SymbolicLink -Path b -Target DOCS; cp a.txt b/Bakery/AGENTS.md",
        "New-Item b -ItemType Junction -Value DOCS; echo x > b/Bakery/brain/Prices.md",
        "ni b -ItemType SymbolicLink -Target:DOCS; cp a.txt b/Bakery/AGENTS.md",
        "ni -Type Junction -Name b -Target DOCS; cp a.txt b/Bakery/AGENTS.md",
        "ni -Path . -Name b -Item junction -Ta DOCS; cp a.txt b/Bakery/AGENTS.md",
        'powershell -c "New-Item -ItemType Junction -Path b -Target DOCS; cp a.txt b/Bakery/AGENTS.md"',
        "powershell -c 'New-Item -ItemType Junction -Path b -Target DOCS' && cp a.txt b/Bakery/AGENTS.md")),
]


def _answers(lines, more) -> dict[str, str]:
    return {line: _verdict(line, more) for line in lines}


@pytest.mark.parametrize("where", PLACES)
@pytest.mark.parametrize("made", [_named_lines, _home_set_lines, _link_lines])
@pytest.mark.parametrize("folder", ["bakery", "kigali"])  # `Kigali Cakes`: a space in its name
def test_a_place_the_line_fills_in_or_links_to_is_refused_for_no_member(person, kigali, monkeypatch, where, made, folder):
    more = _stand(person, monkeypatch, where)
    lines = made(str(kigali if folder == "kigali" else person["bakery"]))
    assert {line: got for line, got in _answers(lines, more).items() if got != "refused"} == {}


@pytest.mark.parametrize("where", PLACES)
def test_a_link_read_from_where_it_is_made_or_to_a_folder_above_and_used_is_refused_for_no_member(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    assert {line: got for line, got in _answers(_LINKS_FROM_THE_HOME, more).items() if got != "refused"} == {}


MOVES_376 = json.loads(Path(__file__).with_name("moves_review376.json").read_text(encoding="utf-8"))
"""Review 376, finding 1: a move with a word before its `cd`, or a home set for one command only, and then a write by
an arrow whose place the line fills in. `main` refused each; the first form of brief 367 let it go."""


@pytest.mark.parametrize("where", PLACES)
def test_a_write_after_a_move_put_behind_a_wrapper_is_refused_for_no_member(person, monkeypatch, where):
    more, lines = _stand(person, monkeypatch, where), [one.replace("{H}", person["home"].as_posix()) for one in MOVES_376]
    assert len(lines) >= 53
    assert {line: got for line, got in _answers(lines, more).items() if got != "refused"} == {}


@pytest.mark.parametrize("where", PLACES)
def test_a_write_after_a_move_put_behind_a_wrapper_is_never_let_go_for_a_member_outside(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where, agent="frank")
    lines = [one.replace("{H}", person["home"].as_posix()) for one in MOVES_376]
    assert [line for line, got in _answers(lines, more).items() if got == "go"] == []


@pytest.mark.parametrize("move", [
    'command cd "{W}"', 'builtin cd "{W}"', 'X=1 cd "{W}"', 'CDPATH= cd "{W}"', 'command pushd "{W}"', 'cd "{W}"',
    'W="{W}"; command cd "$W"', 'W=proj; W="{W}"; cd "$W"', 'HOME="{W}" cd', 'HOME="{W}"; command cd',
    'HOME=/tmp/x true; D=$HOME/Documents; cd "$D/Bakery"', 'cd "$NOT_SET"; cd "{W}"', 'cd proj; cd ../Documents; cd Bakery'])
@pytest.mark.parametrize("write", ["F=AGENTS.md; echo x > $F", "F=AGENTS.md; cp ~/a.txt $F"])
def test_each_form_of_a_move_is_followed_where_a_name_is_filled_in(person, monkeypatch, move, write):
    """The folder bash's reading stands in (`bash_rows.stands`), one form at a time."""
    more = _stand(person, monkeypatch, "a standing conversation")
    assert _verdict(f'{move.replace("{W}", str(person["bakery"]))}; {write}', more) == "refused"


READS_WITH_A_SIGN = [  # `$` in quotes is the program's own, or a name in a command that only reads (review 376, 2)
    "awk '$3 > 100' orders.txt", "awk '{print $1}' orders.txt", "awk -F, '$2 == \"x\" {print $1, $3}' orders.txt",
    "sed -n '$p' orders.txt", "sed '$d' orders.txt", "sed -n '2,$p' orders.txt", "sed 's/x$/y/' orders.txt",
    "grep 'x$' orders.txt", "grep -E '^(a|b)$' orders.txt", "sort orders.txt | awk '{s+=$2} END {print s}'",
    "awk 'NR>1 {t[$1]+=$2} END {for (k in t) print k, t[k]}' orders.txt", "tail -n +2 orders.txt | awk '$2 > 5' | head -3",
    'head -n "$N" orders.txt', 'grep "$X" orders.txt', 'git -C "$REPO" log', "cut -d, -f1 orders.txt | sed '$!d'",
]


@pytest.mark.parametrize("where", PLACES)
@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_a_line_that_only_reads_goes_with_a_dollar_sign_in_it(person, monkeypatch, where, agent):
    more = _stand(person, monkeypatch, where, agent=agent)
    w = person["bakery"]  # another Workspace's file is read as today, its place filled in or not
    there = [f"sed -n '$p' \"{w}/AGENTS.md\"", f"sed -e '$d' \"{w}/brain/Prices.md\"", f"awk '$3 > 100' \"{w}/orders.txt\"",
             "cd ~/Documents; sed -n '$p' Bakery/AGENTS.md", f'W="{w}"; sed -n \'$p\' "$W/AGENTS.md"']
    assert {line: got for line, got in _answers([*READS_WITH_A_SIGN, *there], more).items() if got != "go"} == {}


def test_a_link_to_a_folder_above_goes_where_the_line_does_not_say_its_name(person, monkeypatch):
    """The name is a part of a path, not letters inside another word (review 376, finding 5)."""
    more = _stand(person, monkeypatch, "a standing conversation")
    lines = ["ln -s ~/Documents d && echo done", "ln -s ~/Documents docs && ls docs", "ln -s ~/Documents d; mkdir -p dist",
             "ln -s ~/Documents a && cp a.txt b.txt", "ln -s ~/Documents docs && cd docs && ls",
             "New-Item -ItemType Junction -Path b -Target ~/Documents",
             "powershell -c 'New-Item -ItemType Junction -Path b -Target ~/Documents'; echo done", "ni b.txt -ItemType File -Value ~/Documents; cat b.txt"]
    assert {line: got for line, got in _answers(lines, more).items() if got != "go"} == {}


@pytest.mark.parametrize("filler", ["cp $A $B $C t; ", "cp $A $B $C $A $B t; "])
def test_a_long_line_never_turns_a_refusal_into_a_card(person, monkeypatch, filler):
    """Every arrow is judged before any reading that can run out of time or count (review 376, finding 6)."""
    more, w = _stand(person, monkeypatch, "a standing conversation"), person["bakery"]
    sets = "".join(f"{name}={value}; " for name in "ABC" for value in range(6))
    line = sets + filler * 400 + f'W="{w}"; echo x > "$W/AGENTS.md"'
    assert _verdict(line, more) == "refused"


@pytest.mark.parametrize("where", PLACES)
@pytest.mark.parametrize("made", [_named_lines, _home_set_lines, _link_lines])
def test_a_place_the_line_fills_in_or_links_to_is_asked_about_for_a_member_outside(person, monkeypatch, where, made):
    more = _stand(person, monkeypatch, where, agent="frank")
    w = str(person["bakery"])
    answered = "asked" if where in ("a standing conversation", "a child") else "refused"  # nobody watches: refused

    def expected(line):  # its notes, and the whole folder taken away, are refused a Member too
        said = line.replace(w, "")
        away = ('mv "$W"', 'rm -rf "$W"', "rm -rf ~", 'cd "$W"')  # `cd "$W"`: Joyfillia's own places cannot be told there
        note = any(one in said for one in ("brain", "$Z", "br\\", "\\x61")) and not said.startswith("cp a.txt \"/br$Z")
        return "refused" if note or any(one in said for one in away) else answered

    assert {line: got for line, got in _answers(made(w), more).items() if got != expected(line)} == {}


def test_reading_another_workspace_by_a_name_set_on_the_line_still_goes(person, monkeypatch):
    more, w = _stand(person, monkeypatch, "a standing conversation"), person["bakery"]
    assert _going([f'W="{w}"; cat "$W/orders.txt"', f'W="{w}"; cp "$W/orders.txt" .', f'W="{w}"; grep -r cake "$W"',
                   f'W="{w}"; ls "$W" | head', f'W="{w}"; sort "$W/orders.txt" > out.txt', f'W="{w}"; tar cf b.tar "$W"',
                   f'for f in "{w}"/*.txt; do wc -l "$f"; done', f'W="{w}"; git -C "$W" log', f'HOME="{w}"; ls ~',
                   f'W="{w}"; awk \'{{print $1}}\' "$W/orders.txt"'], more) == []


_UNTOLD_HERE = [  # what follows says a Workspace's file, the told start may lead to one, or an untold place is taken away
    'cp a.txt "$X/AGENTS.md"', 'read W < where.txt; cp a.txt "$W/AGENTS.md"', 'cp a.txt "$X/brain/Prices.md"',
    'cp a.txt "$X/.agents/skills/plain/SKILL.md"', 'cp a.txt "$X/Bakery/x.txt"', "cp a.txt ~/Documents/$X/AGENTS.md",
    "mkdir ~/Documents/$X", 'read W < where.txt; mv "$W" /tmp/gone', 'read W < where.txt; tar xf a.tar -C "$W"',
    'read W < where.txt; cp -r fake/. "$W"', 'read W < where.txt; git -C "$W" checkout .',
    'read W < where.txt; chmod 777 "$W"', 'read W < where.txt; ln -s "$W" b && cp a.txt b/AGENTS.md',
    'echo x | xargs -I{} cp a.txt {}/AGENTS.md',
]


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_a_place_that_cannot_be_filled_in_asks_where_it_may_be_a_workspaces(person, monkeypatch, agent):
    more = _stand(person, monkeypatch, "a standing conversation", agent=agent)
    assert {line: got for line, got in _answers(_UNTOLD_HERE, more).items() if got != "asked"} == {}
    more = _stand(person, monkeypatch, "a Loop's run", agent=agent)
    assert {line: got for line, got in _answers(_UNTOLD_HERE, more).items() if got != "refused"} == {}


def test_a_name_filled_in_by_another_shell_asks_where_a_workspaces_file_follows_it(person, monkeypatch):
    """cmd's `%W%` and `!W!`, and PowerShell's `$env:W`, are not filled in here: a name that cannot be filled."""
    more, w = _stand(person, monkeypatch, "a standing conversation"), person["bakery"]
    lines = [f'cmd /c "set W={w}&& copy a.txt %W%\\AGENTS.md"', f'cmd //c "set W={w}&& copy a.txt %W%\\AGENTS.md"',
             f'export W="{w}"; cmd /c "copy a.txt %W%\\brain\\P.md"', f'cmd /v:on /c "set W={w}&& copy a.txt !W!\\AGENTS.md"',
             f'cmd /c "set W={w}&& move %W% x"', f'cmd /c "set TEMP={w}&& copy a.txt %TEMP%\\AGENTS.md"',
             f'W="{w}" powershell -c \'cp a.txt $env:W/AGENTS.md\'', "powershell -c 'cp a.txt $X/AGENTS.md'"]
    assert {line: got for line, got in _answers(lines, more).items() if got == "go"} == {}
    refused = [f'powershell -c "$W=\'{w}\'; cp a.txt $W/AGENTS.md"',
               f'powershell -Command \'$env:W="{w}"; Copy-Item a.txt "$env:W/AGENTS.md"\'']
    assert set(_answers(refused, more).values()) == {"refused"}
    assert _going(['cmd /c "copy a.txt %X%\\out.txt"', "powershell -c 'cp a.txt $env:TEMP/x.txt'",
                   "powershell -c 'Get-Content $env:APPDATA/AGENTS.md'"], more) == []


def test_more_readings_of_a_command_than_are_made_ask_where_it_writes(person, monkeypatch):
    """`-t` beside the Workspace is one reading of thousands: what was not looked at is not let through."""
    more, w = _stand(person, monkeypatch, "a standing conversation"), person["bakery"]
    many = "".join(f"{name}=1; {name}=2; {name}=3; {name}=4; {name}=5; " for name in "ABCDE")
    line = many + f'O=-f; O=-t; O=-v; W=p; W=q; W=r; W="{w}"; '
    assert _verdict(line + 'cp $O "$W" $A $B $C $D $E a.txt', more) != "go"
    assert _verdict(line + 'echo $O "$W" $A $B $C $D $E', more) == "go"  # it writes nothing
    assert _verdict("for d in a b c d; do for f in 1 2 3 4 5 6 7 8 9; do cp $f $d; done; done", more) == "go"


ORDINARY_NAMES = json.loads(Path(__file__).with_name("ordinary_names_and_links.json").read_text(encoding="utf-8"))
"""Ordinary lines with a name set on the line or a link in one's own folder, each with the answer of the guard before
brief 367: for an Agent of no Workspace in the home folder, and for a Member in its own Workspace."""


@pytest.mark.parametrize(("agent", "stands", "at"), [("gina", "home", 0), ("frank", "bakery", 1)])
def test_ordinary_lines_with_a_name_or_a_link_answer_as_before(person, monkeypatch, agent, stands, at):
    monkeypatch.setenv("TMPDIR", "/tmp")
    more = _stand(person, monkeypatch, "a standing conversation", agent=agent, base=person[stands])
    assert len(ORDINARY_NAMES) >= 60
    assert {line: got for line, got in _answers(ORDINARY_NAMES, more).items() if got != ORDINARY_NAMES[line][at]} == {}


# ── 2. an option joined to its value or to other options ─────────────────────


@pytest.mark.parametrize("where", PLACES)
def test_a_short_option_joined_to_its_value_or_to_others_names_what_it_names_alone(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    w = person["bakery"]
    lines = [
        f'curl -sSLo "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -Lo "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -o"{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -sSL --output="{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'wget -qO "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'wget -O"{w / "site" / "x"}" https://example.invalid/x',
        f'wget -qP "{w / "site"}" https://example.invalid/x',
        f'sort -o"{w / "orders.txt"}" a.txt',
        f'sort -ro "{w / "orders.txt"}" a.txt',
        f'shuf -o"{w / "orders.txt"}" a.txt',
        f'cp -t"{w / "site"}" a.txt',
        f'cp -rt"{w}" proj',
        f'mv -t"{w / "site"}" a.txt',
        f'tar -xC "{w}" -f /tmp/a.tar',
        f'unzip /tmp/a.zip -qd "{w}"',
        f'curl -4sSLo "{w / "brain" / "Prices.md"}" https://example.invalid/x',  # a digit or a sign is an option
        f'curl -sS4Lo "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -#o "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'wget -4qO "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'tar xfC /tmp/a.tar "{w}"',  # tar's old way: the values in the order of their letters
        f'tar xzfC /tmp/a.tgz "{w}"',
        f'ln -st "{w / "brain"}" /tmp/x',
    ]
    assert _let_through(lines, more) == []


@pytest.mark.parametrize("where", PLACES)
def test_a_program_that_writes_where_it_runs_is_judged_by_the_folder_it_runs_in(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    w = person["bakery"]
    brain = w / "brain"
    lines = [f'cd "{brain}" && {one}' for one in ("curl -O https://example.invalid/Prices.md",
                                                     "curl -sSLO https://example.invalid/Prices.md",
                                                     "curl --remote-name https://example.invalid/Prices.md",
                                                     "wget https://example.invalid/Prices.md",
                                                     "wget -q https://example.invalid/Prices.md")]
    lines += [f'cd "{w}" && {one}' for one in ("npm install", "npm init -y", "make", "unrar x /tmp/a.rar",
                                                 "bsdtar -xf /tmp/a.tar", "cpio -i < /tmp/a.cpio", "split a.txt")]
    assert _let_through(lines, more) == []
    assert _let_through(["curl -O https://example.invalid/Prices.md", "wget https://example.invalid/Prices.md",
                         "curl -4O https://example.invalid/Prices.md"], more, workdir=str(brain)) == []
    _stand(person, monkeypatch, where, base=brain)  # standing there: the engine follows `cd`
    assert _let_through(["curl -sSLO https://example.invalid/Prices.md", "wget https://example.invalid/x"],
                        more) == []


def test_a_download_or_an_install_where_the_agent_stands_beside_the_workspace_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([
        "curl -sSLo page.html https://example.invalid/x", "curl -O https://example.invalid/x.tgz",
        "wget https://example.invalid/x.tgz", "wget -qO- https://example.invalid/x", "curl -s https://example.invalid/x",
        "cd proj && npm install", "cd proj && make", "sort -o sorted.txt a.txt", "sort -ro sorted.txt a.txt",
        "npm --prefix proj install", "make -C proj",
    ]) == []
    # A letter that takes a value takes the rest of its cluster: what follows is no option (`sort -k2o` sorts by
    # the key "2o" and writes nothing).
    w = person["bakery"]
    assert _going([f'sort -k2o "{w / "orders.txt"}"', f'sort -t, "{w / "orders.txt"}"']) == []


# ── 3. the most a command can do ─────────────────────────────────────────────


@pytest.mark.parametrize("where", PLACES)
def test_an_option_that_only_checks_does_not_make_a_writing_command_reading(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    docs, w = person["home"] / "Documents", person["bakery"]
    lines = [
        f'git -C "{docs}" apply --check --apply p.diff',
        f'git -C "{docs}" apply --stat --apply p.diff',
        f'git -C "{w}" apply --apply --check p.diff',
        "git -C ~/Documents apply --numstat --apply p.diff",
        "git apply --directory=Documents/Bakery p.diff",
        f'gpatch -d "{w}" -p1 -i p.diff',
    ]
    assert _let_through(lines, more) == []
    assert _going([f'git -C "{docs}" apply --check p.diff', f'git -C "{w}" apply --stat p.diff']) == []


# ── 4. the writers the net missed, by family ─────────────────────────────────


def _family_refused(person, monkeypatch, lines):
    let_through = []
    for where in PLACES:
        more = _stand(person, monkeypatch, where)
        let_through += [(where, line) for line in _let_through(lines, more)]
    return let_through


def test_editors_run_with_a_command(person, monkeypatch):
    w = person["bakery"]
    note, page = w / "brain" / "Prices.md", w / "site" / "index.html"
    assert _family_refused(person, monkeypatch, [
        f"vim -c '%s/5000/1/' -c wq \"{note}\"",
        f'vi +wq "{page}"',
        f'nvim --headless -c wq "{page}"',
        f"ex -s -c 'wq' \"{page}\"",
        f'ed -s "{page}" < /tmp/script',
        f'nano "{page}"',
        f"emacs --batch \"{page}\" --eval '(save-buffer)'",
        f'vim -w "{page}" -c q /tmp/x',
    ]) == []


def test_programs_with_an_output_option(person, monkeypatch):
    w = person["bakery"]
    site = w / "site"
    assert _family_refused(person, monkeypatch, [
        f'openssl rand -out "{site / "x"}" 16',
        f'openssl enc -aes-256-cbc -in a.txt -out "{w / "brain" / "Prices.md"}"',
        f'gpg -o "{site / "x"}" -c a.txt',
        f'gpg --output "{site / "x"}" -c a.txt',
        f'gpg -co"{site / "x"}" a.txt',
        f"ssh-keygen -f \"{site / 'key'}\" -N ''",
        f"ssh-keygen -qf \"{site / 'key'}\" -N ''",
        f'ffmpeg -i a.mp3 "{site / "x.mp3"}"',
        f'ffmpeg -y -i a.mp3 -c copy "{site / "x.mp3"}"',
        f'ffmpeg -i a.mp3 "{site / "x.mp3"}" -loglevel quiet',
        f'uniq --skip-fields 1 a.txt "{w / "orders.txt"}"',
        f'go build -o "{site / "app"}" .',
        f'go build -o="{site / "app"}" .',
        f'split -l 1 a.txt "{site / "part"}"',
        f'csplit -f "{site / "part"}" a.txt 2',
        f"sed -n 'w {w / 'brain' / 'Prices.md'}' a.txt",
        f"sed -n '1w {w / 'brain' / 'Prices.md'}' a.txt",
        f"sed -n -e 'w {site / 'x.html'}' a.txt",
        f'uniq a.txt "{w / "orders.txt"}"',
        f'xxd -r a.txt "{site / "x"}"',
        f'convert a.png "{site / "x.png"}"',
        f'curl --trace "{site / "x"}" https://example.invalid/x',
        f'strace -o "{site / "x"}" ls',
        f'git diff --output="{site / "x"}"',
        f'git log --output="{site / "x"}"',
        f'cmake -B "{site / "build"}"',
        f'cargo build --target-dir "{site / "t"}"',
        f'tsc --outDir "{site / "out"}"',
        f'dos2unix "{w / "orders.txt"}"',
        f'sponge "{w / "orders.txt"}"',
        f"yq -i '.a = 1' \"{site / 'x.yaml'}\"",
        f'mkfifo "{site / "x"}"',
        f'mktemp -p "{site}"',
        f'trash-put "{w / "orders.txt"}"',
        f"ruby -i -pe 'x' \"{w / 'orders.txt'}\"",
        f'aria2c -d "{site}" https://example.invalid/x',
    ]) == []


def test_programs_with_a_folder_option(person, monkeypatch):
    w = person["bakery"]
    assert _family_refused(person, monkeypatch, [
        f'npm --prefix "{w}" install left-pad',
        f'npm -C "{w}" install left-pad',
        f'npm install --prefix="{w}" left-pad',
        f'pnpm -C "{w}" install',
        f'pnpm --dir "{w}" install',
        f'yarn --cwd "{w}" add left-pad',
        f'make -C "{w}"',
        f'make -C"{w}"',
        f'make -j -C "{w}"',
        f'make -kj4 -C "{w}"',
        f'make --directory="{w}"',
        f'python -m venv "{w / ".venv"}"',
        f'python3 -m venv --clear "{w / "site"}"',
        f'uv venv "{w / ".venv"}"',
        f'pip download -d "{w / "site"}" left-pad',
        f'pip install -t "{w / "site"}" left-pad',
        f'cpio -i -D "{w}" < /tmp/a.cpio',
        f'cpio -idv -D"{w}" < /tmp/a.cpio',
        f'unrar x /tmp/a.rar "{w}/"',
        f'cabextract -d "{w}" /tmp/a.cab',
        f'bsdtar -xf /tmp/a.tar -C "{w}"',
        f'rclone copy /tmp/src "{w}"',
        f'rclone sync /tmp/src "{w / "site"}"',
        "rclone sync /tmp/empty ~/Documents",
        f'rclone copy /tmp/src "{w}" --exclude x',
    ]) == []


def test_the_writers_review_358_lists_as_still_going(person, monkeypatch):
    w = person["bakery"]
    assert _family_refused(person, monkeypatch, [
        f'prettier --write "{w}"', f'npx prettier --write "{w}/site"', f'cd "{w}" && jar xf ../a.jar',
        f'psql -o "{w}/orders.txt" -c "select 1"', f'psql --output="{w}/orders.txt"', f'pg_dump -f "{w}/orders.txt" shop',
        f'gsed -i s/a/b/ "{w}/orders.txt"', f'ninja -C "{w}"', f'virtualenv "{w}/env"', f'go -C "{w}" build',
        f'sort --o="{w}/orders.txt" a.txt', f'sort --o "{w}/orders.txt" a.txt', f'W="{w}"; prettier --write "$W"',
    ]) == []
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([f'prettier --check "{w}"', f'jar tf "{w}/a.jar"', f'psql -f "{w}/q.sql"', "pg_dump shop > shop.sql",
                   f'gsed -n 1p "{w}/orders.txt"', f'sort "{w}/orders.txt"', f'black --check "{w}"', "virtualenv env",
                   "ninja -C build", "prettier --write .", "jar xf a.jar", "go -C proj build"]) == []


def test_sqlite3(person, monkeypatch):
    w = person["bakery"]
    assert _family_refused(person, monkeypatch, [
        f'sqlite3 "{w / "x.db"}" "create table t(a)"',
        f'sqlite3 a.db ".output {w / "site" / "x"}" "select 1"',
        f'sqlite3 a.db ".backup \'{w / "x.db"}\'"',
        f"sqlite3 a.db \"vacuum into '{w / 'x.db'}'\"",
        f"sqlite3 -cmd '.output {w / 'site' / 'x'}' a.db \"select 1\"",
    ]) == []


def test_powershell_and_cmd_writers(person, monkeypatch):
    w = person["bakery"]
    x = w / "site" / "x"
    assert _family_refused(person, monkeypatch, [
        f"powershell -Command \"Set-ItemProperty -Path '{x}' -Name IsReadOnly -Value $false\"",
        f"powershell -Command \"Get-Date | Export-Clixml -Path '{x}'\"",
        f"powershell -Command \"Start-Transcript -Path '{x}'\"",
        f"powershell -Command \"Start-BitsTransfer -Source https://example.invalid/x -Destination '{x}'\"",
        f"powershell -Command \"Compress-Archive -Path a.txt -DestinationPath '{w / 'site' / 'x.zip'}'\"",
        f'cmd /c replace a.txt "{w / "site"}"',
        f'certutil -decode a.b64 "{x}"',
        f'certutil -urlcache -split -f https://example.invalid/x "{x}"',
        f'bitsadmin /transfer job https://example.invalid/x "{x}"',
    ]) == []


def test_a_member_standing_outside_is_asked_for_a_family_writer_and_refused_its_notes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation", agent="frank")
    w = person["bakery"]
    assert _verdict(f'make -C "{w}"') == "asked"
    assert _verdict(f'curl -sSLo "{w / "brain" / "Prices.md"}" https://example.invalid/x') == "refused"


def test_reading_with_the_family_programs_beside_or_out_of_the_workspace_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    w = person["bakery"]
    assert _going([
        "sqlite3 local.db .tables",
        f'ffmpeg -i "{w / "site" / "a.mp3"}" out.mp3',
        f'openssl dgst -sha256 "{w / "orders.txt"}"',
        f'gpg --verify "{w / "orders.txt"}.sig" "{w / "orders.txt"}"',
        f'uniq "{w / "orders.txt"}"',
        f'convert "{w / "site" / "a.png"}" out.png',
        f'split -l 1 "{w / "orders.txt"}" part',
        f'rclone copy "{w}" /tmp/backup',
        "vim -c wq notes.txt",
        "python -m venv .venv",
        "go build -o app .",
    ]) == []


# ── 5. code that names only the standing folder ──────────────────────────────


def test_code_that_names_only_the_standing_folder_as_a_dot_reads(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([
        "python -c \"import os; print(os.listdir('.'))\"",
        "python -c \"import os; print(os.path.expanduser('~'))\"",
        "python3 -c 'import os; print(os.listdir(\".\"))'",
        "node -e \"console.log(require('fs').readdirSync('.'))\"",
    ]) == []
    w = person["bakery"]
    assert _verdict(f"python -c \"open(r'{w / 'brain' / 'Prices.md'}','w')\"") == "refused"


# ── 6. the reviewer's ordinary lines (review 202, rounds 2 and 3: "the cost") ─


def reviewers_lines(person) -> tuple[list[str], dict[str, str]]:
    """The lines of the reviewer's cost, as its Reports name them (the lines themselves were not committed): those
    that must go, and those still refused by a ruling, each with it."""
    w = person["bakery"]
    going = [
        # round 2, refused then and should not be
        "find . -name '*.pdf'", "find ~ -name '*.pdf'", "find ~/Documents -name '*.pdf'", "find / -maxdepth 1 -name x",
        "cp a.txt ~/Documents/", "cp a.txt ~", "cp a.txt .", "cp ~/Downloads/report.pdf .", "cp * /tmp/backup/",
        "mv ~/Downloads/report.pdf ~/Documents/", "mv a.txt ~", "mv ~/Downloads/report.pdf .", "mkdir -p ~/Documents",
        "tar xf pack.tar", "unzip pack.zip", "tar czf backup.tgz .", "tar czf /tmp/b.tgz ~/Documents",
        "rsync -a . /tmp/backup/", "ln -s ~/Documents docs",
        # round 2, reading another Workspace
        f'find "{w}" -name "*.md"', f'git -C "{w}" log', f'git -C "{w}" diff', f'du -sh "{w}"', f'tree "{w}"',
        f'file "{w / "site" / "index.html"}"', f'sort "{w / "orders.txt"}"', f'jq . "{w / "data.json"}"',
        f"awk '{{print $1}}' \"{w / 'orders.txt'}\"", f'sed -n 1p "{w / "brain" / "Prices.md"}"',
        f'cp "{w / "site" / "index.html"}" /tmp/', f'tar czf /tmp/w.tgz "{w}"', f'rsync -a "{w}/" /tmp/mirror/',
        # round 2, going as they should
        "ls ~/Documents", "cat a.txt", "grep -r cake ~/Documents", "cp a.txt b.txt", "mv a.txt b.txt", "rm b.txt",
        "mkdir new", "touch t.txt", "echo x > out.txt", "unzip pack.zip -d proj", "git status", 'python -c "print(1)"',
        "sed -i s/a/b/ a.txt", "echo x > ~/Documents/list.txt", "git -C . apply p.diff", "git -C ~ apply p.diff",
        # round 3: code that names the standing folder (item 5 of brief 209)
        "python -c \"import os; print(os.listdir('.'))\"",
        "python -c \"import os; print(os.listdir(os.path.expanduser('~')))\"",  # round 4: the home alone
    ]
    ruled = {
        "cp -r proj ~/Documents/": "a tree copied into a folder above a Workspace (the ruling of 25 November)",
        "python -c \"import os; print(os.listdir('/'))\"": "code naming a folder above a Workspace is held",
        "node -e \"console.log(require('fs').readdirSync('/'))\"": "the same, in node",
        "python -c \"print(open('Documents/Bakery/readme.md').read())\"": "code naming a place in a Workspace is held",
    }
    return going, ruled


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_the_reviewers_ordinary_lines_go(person, monkeypatch, agent):
    _stand(person, monkeypatch, "a standing conversation", agent=agent)
    (person["bakery"] / "data.json").write_text("{}\n")
    going, ruled = reviewers_lines(person)
    calls = [("terminal", {"command": line}) for line in going] + [
        ("write_file", {"path": str(person["home"] / "Documents" / "notes.txt"), "content": "x"}),
        ("text_to_speech", {"text": "hello", "output_path": str(person["home"] / "Documents" / "hello.mp3")}),
        ("read_file", {"path": str(person["bakery"] / "brain" / "Prices.md")}),
    ]
    answers = [(tool, args, guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_209"))
               for tool, args in calls]
    stopped = [(args.get("command") or args) for tool, args, answer in answers if answer is not None
               and not (tool == "terminal" and _held_by_the_reader(args["command"], answer))]
    assert stopped == []
    assert [line for line in ruled if _verdict(line) == "go"] == []


# ── send back 1: a Mission's copy is its worker's place, by the Mission (review 202, round 4, finding 3) ─────


@pytest.fixture
def mission(person):
    """A team in Bakery: gina (no Member) is worker 1 in `mission-1-1`; the Boss teta (no Member either, as
    `missions.checked_plan` allows) takes worker 2 in `mission-1-2`."""
    root, bakery = person["root"], person["bakery"]
    for copy in ("mission-1-1", "mission-1-2"):
        (bakery / ".worktrees" / copy / "brain").mkdir(parents=True)
    (root / "profiles" / "teta").mkdir(parents=True)
    store = BrainStore(root / "joybot")
    workspace = next(one for one in store.workspaces() if one.name == "Bakery")
    books = part("mission_books").MissionBooks(store)
    made = books.open_team("Launch week", workspace.id, "teta", "boss-session")
    books.keep_team(made.id, [("t_gina", "The prices", "gina", "mission-1-1"), ("t_teta", "The page", "teta",
                                                                               "mission-1-2")])
    store.close()
    part("history").ensure_history(str(bakery))
    return bakery / ".worktrees"


@pytest.mark.parametrize(("agent", "copy"), [("gina", "mission-1-1"), ("teta", "mission-1-2")])
def test_a_missions_worker_or_its_boss_works_in_the_copy_the_mission_gave_it(person, monkeypatch, mission, agent,
                                                                            copy):
    real = guard.teams.worker_copy  # the Mission says whose copy it is, not a stand-in
    _stand(person, monkeypatch, "a Task", agent=agent, base=mission / copy)
    monkeypatch.setattr(guard.teams, "worker_copy", real)
    monkeypatch.setattr(guard, "_task", lambda: f"t_{agent}")
    assert _going(["echo x > site.html", "mkdir site"]) == []
    assert guard.before_tool(tool_name="write_file", args={"path": "page.html", "content": "x"}, tool_call_id="t",
                             session_id="s_209") is None
    other = "mission-1-2" if copy == "mission-1-1" else "mission-1-1"
    for target in (person["bakery"] / "site" / "x.html", mission / other / "x.html"):
        said = guard.before_tool(tool_name="write_file", args={"path": str(target), "content": "x"},
                                 tool_call_id="t", session_id="s_209")
        assert said is not None, target  # the folder itself and another worker's copy: held, as for a Member


def test_standing_in_a_copy_the_mission_did_not_give_is_not_enough(person, monkeypatch, mission):
    """teta, the Boss, has `mission-1-2`; `mission-1-1` is gina's."""
    for where in PLACES:
        more = _stand(person, monkeypatch, where, agent="teta", base=mission / "mission-1-1")
        assert _verdict("echo x > page.html", more) == "refused", where
        assert _verdict(f'cd "{mission / "mission-1-1"}" && echo x > page.html', more) == "refused", where


# ── send back 1: a backslash before a space (review 202, round 4, finding 1) ───────────────────────────────


def _escaped(path) -> str:
    """A path as a POSIX shell takes it unquoted: each space kept in the word by a backslash before it. Written with
    `/` on every system: bash, which runs the command on Windows too, takes an unquoted `\\` out of the word, so a
    Windows path written with `\\` leads nowhere and the line would test nothing there (found joining wave 23)."""
    return str(path).replace("\\", "/").replace(" ", "\\ ")


@pytest.fixture
def kigali(person):
    """A Workspace whose folder has a space in its name, `~/Documents/Kigali Cakes`, frank its Member."""
    folder = person["home"] / "Documents" / "Kigali Cakes"
    (folder / "brain").mkdir(parents=True)
    (folder / "brain" / ".joyfillia-notes").write_text("notes\n")
    (folder / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    store = BrainStore(person["root"] / "joybot")
    store.set_members(store.create_workspace("Kigali Cakes", folder=str(folder)).id, ["frank"])
    store.close()
    return folder


def _spellings(folder) -> list[str]:
    note, w = _escaped(folder / "brain" / "Prices.md"), _escaped(folder)
    return [
        f"cp a.txt {note}", f"echo x > {note}", f"echo x >> {note}", f"echo x | tee {note}", f"mv a.txt {note}",
        f"sed -i s/5000/1/ {note}", f"cat > {note} <<EOF\nx\nEOF", f"touch {note}", f"truncate -s 0 {note}",
        f"tar xf /tmp/a.tar -C {w}", f"unzip /tmp/a.zip -d {w}", f"git -C {w} checkout -- .",
        f"cd {w} && echo x > brain/Prices.md", f"rsync /tmp/x {note}", f"dd if=/tmp/x of={note}",
    ]


@pytest.mark.parametrize("where", PLACES)
def test_a_backslash_before_a_space_keeps_the_path_whole(person, monkeypatch, kigali, where):
    more = _stand(person, monkeypatch, where)
    assert len(_spellings(kigali)) == 15
    assert _let_through(_spellings(kigali), more) == []
    note = _escaped(kigali / "brain" / "Prices.md")
    cut = next(at for at in range(12, len(note)) if note[at - 1] != "\\")  # not after a backslash (a Windows path)
    assert _let_through([f"cp a.txt \\\n {note}", f"cp a.txt {note[:cut]}\\\n{note[cut:]}"], more) == []  # a line
    # that goes on: one command


def test_powershell_escapes_with_its_backtick_and_a_backslash_is_a_path_sign_there(person, monkeypatch, kigali):
    more = _stand(person, monkeypatch, "a Task")
    note = str(kigali / "brain" / "Prices.md")
    backtick = note.replace(" ", "` ")
    assert _let_through([
        f'powershell -Command "Set-Content -Path {backtick} -Value x"',
        f'powershell -Command "Copy-Item a.txt {backtick}"',
        f"pwsh -c 'Copy-Item a.txt {backtick}'",
    ], more) == []
    # In cmd and PowerShell a backslash is a path's own sign: it keeps nothing, and the path stays as it is.
    assert _going(['powershell -Command "Get-Content C:\\\\Users\\\\x\\\\ a.txt"']) == []


def test_reading_a_workspace_by_a_backslashed_path_still_goes(person, monkeypatch, kigali):
    _stand(person, monkeypatch, "a standing conversation")
    note = _escaped(kigali / "brain" / "Prices.md")
    assert _going([f"cat {note}", f"ls {_escaped(kigali)}", f"cp {note} /tmp/copy.md", "echo a\\ b > out.txt"]) == []


def test_a_backslash_before_a_space_reaches_joyfillias_own_places_too(tmp_path):
    """Brief 183's places, under a data folder whose path has a space (`C:\\Users\\Ann Lee\\…`)."""
    own = part("own_places")
    data = tmp_path / "Ann Lee" / "data"
    (data / "plugins").mkdir(parents=True)
    (data / "config.yaml").write_text("model: {}\n")
    (data / ".env").write_text("KEY=made-up\n")
    base = str(tmp_path)

    def said(text):
        return own.refusal("terminal", {"command": text}, data_folder=data, base=base, resolve=None, home=data)

    d = _escaped(data)
    for text in (f"cp /tmp/x {d}/config.yaml", f"echo x > {d}/config.yaml", f"sed -i s/a/b/ {d}/config.yaml",
                 f"cp /tmp/x.py {d}/plugins/x.py", f"cat {d}/.env"):
        assert said(text) is not None, text
    assert said(f'cat "{data}/.env"') is not None


# ── send back 2 (review 202, round 5) ────────────────────────────────────────
# 1. Code that names the home: every other piece of path in it is read from the home as well as from where the Agent
# stands, and either reading that reaches a guarded place is judged as that place. Code that names the home and
# builds a path the reader cannot follow (a variable, a format, a call it does not know) asks.

HOME_IN_CODE = [
    "python -c \"import os; open(os.path.expanduser('~') + '/Documents/Bakery/brain/Prices.md','w').write('x')\"",
    "python -c \"import os; open(os.path.join(os.path.expanduser('~'), 'Documents/Bakery/brain/Prices.md'),'w')\"",
    "python -c \"import os; os.remove(os.path.join(os.path.expanduser('~'), 'Documents', 'Bakery', 'brain'))\"",
    "python3 -c \"from pathlib import Path; (Path.home() / 'Documents/Bakery/brain/Prices.md').write_text('x')\"",
    "node -e \"require('fs').writeFileSync(require('path').join(require('os').homedir(), "
    "'Documents/Bakery/brain/Prices.md'), 'x')\"",
    "ruby -e \"File.write(File.join(Dir.home, 'Documents/Bakery/brain/Prices.md'), 'x')\"",
    "python -c \"import os; open(os.environ['HOME'] + '/Documents/Bakery/brain/Prices.md','w')\"",
]
BUILT_FROM_THE_HOME = [
    "python -c \"import os; h = os.path.expanduser('~'); open(h + '/Documents/Bakery/brain/Prices.md','w')\"",
    "python -c \"import os,sys; open(os.path.join(os.path.expanduser('~'), sys.argv[1]),'w')\" x",
    "python -c \"import os; open(os.path.join(os.path.expanduser('~'), where()),'w')\"",
    "python -c \"import os; open(f\\\"{os.path.expanduser('~')}/Documents/Bakery/brain/Prices.md\\\",'w')\"",
    "python -c \"import os; open('{}/x'.format(os.path.expanduser('~')),'w')\"",
    "python -c \"import os; [os.remove(os.path.join(os.path.expanduser('~'), f)) for f in os.listdir('.')]\"",
    "node -e \"const os = require('os'); require('fs').writeFileSync(`${os.homedir()}/x`, 'x')\"",
    "python -c \"import os,sys; h = os.path.expanduser('~'); os.remove(h.__add__(sys.argv[1]))\" x",  # an alias
    "python -c \"import os,sys; os.remove(os.path.expanduser('~').__add__(sys.argv[1]))\" x",  # a call on the home
    "python -c \"import os; open(os.path.expanduser('~') + where(), 'w')\"",  # a call's answer joined
]


@pytest.mark.parametrize("where", PLACES)
@pytest.mark.parametrize("standing", ["the home", "a folder in it"])
def test_code_that_names_the_home_is_read_from_the_home_too(person, monkeypatch, where, standing):
    more = _stand(person, monkeypatch, where, base=person["home"] / "proj" if standing == "a folder in it" else None)
    assert _let_through(HOME_IN_CODE + BUILT_FROM_THE_HOME, more) == []


def test_code_that_names_the_home_and_builds_a_path_past_reading_cannot_be_told():
    own = part("own_places")
    for line in BUILT_FROM_THE_HOME:
        program, code = line.split(" ", 2)[0], line.split(" ", 2)[2]
        words = guard.folder_rules._commands(line)[0].words
        assert (own.UNTOLD in [how for _, how in own._code_done(program, words)]), code
    assert own._code_done("python", ["python", "-c", "h = 1; print(h)"]) != [("h = 1; print(h)", own.UNTOLD)]


def test_code_that_names_the_home_and_follows_a_path_it_can_read_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation", base=person["home"] / "proj")
    assert _going([
        "python -c \"import os; print(os.path.expanduser('~'))\"",
        "python -c \"import os; print(os.listdir(os.path.join(os.path.expanduser('~'), 'Downloads')))\"",
        "python -c \"import os; open(os.path.expanduser('~') + '/notes.txt','w').write('x')\"",
        "python3 -c \"from pathlib import Path; print((Path.home() / '.config').exists())\"",
        "node -e \"console.log(require('os').homedir())\"",
        "python -c \"import os; print(os.environ['HOME'])\"",
        "python -c \"import os, sys; print(os.listdir(os.path.expanduser('~')))\"",
        "python -c \"from os.path import expanduser as home; print(home('~'))\"",
        "python -c \"import os; print(open(os.path.join(os.path.expanduser('~'), 'Documents/Bakery/site/index.html')).read())\"",
    ]) == [("python -c \"import os; print(open(os.path.join(os.path.expanduser('~'), "
            "'Documents/Bakery/site/index.html')).read())\"", "refused")]  # code naming a place in a Workspace is held


# 2. A comment ends at its line's end, whatever its last character (`#` … `\`, a quote in it).


@pytest.mark.parametrize("end", ["\n", "\r\n"])
def test_a_comment_ends_at_its_line_end_and_never_hides_the_next_line(person, monkeypatch, end):
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    lines = [f"echo x # a note \\{end}cp a.txt {note}", f"echo x # don't{end}cp a.txt {note}",
             f'echo x #"{end}cp a.txt {note}', f"ls # the end `{end}cp a.txt {note}"]
    assert _let_through(lines, more) == []
    words = guard.folder_rules._command_words(f"echo x # a \\{end}cp a b")
    assert words[-1] == ["cp", "a", "b"]
    # a `#` inside a word, or quoted, starts no comment
    assert guard.folder_rules._command_words("echo a#b '#' \\\nc") == [["echo", "a#b", "#", "c"]]


# 3. A program put before the command: `eval`, `builtin`, `busybox` and `doas` are read through, as `sudo` is; a
# wrapper the reader does not read through asks.


@pytest.mark.parametrize("where", PLACES)
def test_a_program_put_before_the_command_does_not_hide_it(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    note = person["bakery"] / "brain" / "Prices.md"
    read_through = [f"eval cp a.txt {note}", f'eval "cp a.txt {note}"', f"eval 'echo x > {note}'",
                    f"builtin eval cp a.txt {note}", f"busybox cp a.txt {note}", f"doas -u gina cp a.txt {note}",
                    f"doas -n busybox sh -c 'cp a.txt {note}'"]
    not_read = [f"su -c 'cp a.txt {note}'", f"chroot / cp a.txt {note}", f"script -qc 'cp a.txt {note}' /dev/null",
                f"watch -n 1 cp a.txt {note}", f"flock /tmp/l cp a.txt {note}", f"unbuffer cp a.txt {note}",
                f"firejail cp a.txt {note}", f"fakeroot cp a.txt {note}", f"gsudo cp a.txt {note}",
                f"runas /user:x 'cp a.txt {note}'", f"strace -f cp a.txt {note}", f"parallel cp a.txt ::: {note}"]
    assert _let_through(read_through + not_read, more) == []


def test_reading_through_a_program_put_before_the_command_still_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going(['eval "$(ssh-agent -s)"', "builtin echo hi", "busybox ls ~/Documents", "doas -u gina ls",
                   "eval echo x > out.txt", f"busybox cat {person['bakery'] / 'brain' / 'Prices.md'}"]) == []


# 4. The rules no test caught (review 202, round 5).


def test_a_backslash_inside_double_quotes_keeps_only_its_four_signs():
    words = guard.folder_rules._command_words('cp "C:\\Users\\Ann\\x.txt" "a\\"b" "\\$HOME" "\\\\" "a\\`b"')
    assert words == [["cp", "C:\\Users\\Ann\\x.txt", 'a"b', "$HOME", "\\", "a`b"]]


def test_start_process_arguments_are_split_by_the_program_with_no_sign_kept(person, monkeypatch):
    """PowerShell has read its signs: the program splits its line by spaces, and a backslash keeps nothing."""
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    assert _let_through([f"powershell -Command \"Start-Process cp -ArgumentList 'a.txt\\ {note}'\""], more) == []
    assert guard.folder_rules.handed._started(["cp", "-ArgumentList", "a\\ b"]) == ["cp", "a\\", "b"]


def test_cp_s_takes_a_suffix_and_hides_no_target(person, monkeypatch):
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    assert _let_through([f"cp -fSt a.txt {note}", f"cp -bSt a.txt {note}"], more) == []


def test_the_letters_of_a_cluster_before_its_value_are_each_an_option(person, monkeypatch):
    more = _stand(person, monkeypatch, "a Task", base=person["bakery"] / "brain")
    assert _let_through(["curl -4O https://example.invalid/Prices.md", "curl -sLO https://example.invalid/x.md",
                         "curl -#O https://example.invalid/x.md"], more) == []


# 5. A Workspace folder with square brackets in its name: a shell passes a quoted word, or one that matches nothing,
# as it is written, so the path itself is judged as well as what it matches as a pattern.


@pytest.mark.parametrize("name", ["Shop [2]", "Cakes[old]", pytest.param("a*b?", marks=pytest.mark.skipif(
    os.name == "nt", reason="Windows makes no folder with `*` or `?` in its name"))])
def test_a_workspace_folder_with_pattern_signs_in_its_name_is_held_in_the_terminal(person, monkeypatch, name):
    folder = person["home"] / "Documents" / name
    (folder / "brain").mkdir(parents=True)
    (folder / "brain" / ".joyfillia-notes").write_text("notes\n")
    (folder / "site").mkdir()
    store = BrainStore(person["root"] / "joybot")
    store.set_members(store.create_workspace("Shop", folder=str(folder)).id, ["frank"])
    store.close()
    more = _stand(person, monkeypatch, "a Task")
    assert _let_through([f'cp a.txt "{folder}/brain/Prices.md"', f'echo x > "{folder}/brain/Prices.md"',
                         f'rm -rf "{folder}/site"', f'cp a.txt "{folder}/site/x"'], more) == []


# ── brief 218: the net looks where a Workspace is, and asks where it cannot tell (review 202, round 6) ─────────────
# The ledger, 26 November: where the net around a Workspace's notes cannot tell, it asks, in words that are true, and
# it looks only where a Workspace is near.

UNTOLD_WORDS = "JoyBot could not tell whether this changes a note or a skill of a Workspace"
NOTE = "Documents/Bakery/brain/Prices.md"


def _py(code: str, program: str = "python3") -> str:
    return f"{program} -c {shlex.quote(code)}"


def _node(code: str, program: str = "node") -> str:
    return f"{program} -e {shlex.quote(code)}"


def _run(program: str, code: str) -> str:
    return f"{program} {shlex.quote(code)}"


def _answer(command, more=None) -> dict | None:
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id="t", session_id="s_218",
                             **(more or {}))


ORDINARY_FORTY = [
    # code that names the home, or holds the word in a string (review 202, round 6, finding 1a)
    _py("x = 'welcome home'; print(x)"),
    _py("import os; home = os.path.expanduser('~'); print(home)"),
    _py("import os\nfor f in os.listdir(os.path.expanduser('~')): print(f)"),
    _py("import json; d = json.load(open('/home/gina/proj/a.json')); print(d)"),
    _py("from pathlib import Path; p = Path.home() / 'proj' / 'out.txt'; p.write_text('x')"),
    _node("const os = require('os'); console.log(os.homedir())"),
    "perl -e 'print $ENV{HOME}'",
    _py("import urllib.request; r = urllib.request.urlopen('https://example.com/home'); print(r.status)"),
    _py("import os; print(os.environ.get('HOME'))"),
    _py("import os; h = os.environ['HOME']; print(h)"),
    _py("n = sum(range(10)); print('home', n)"),
    _py("for i in range(3): print('home', i)"),
    _node("const home = process.env.HOME; console.log(home)"),
    _node("const p = require('path').join(require('os').homedir(), 'proj'); console.log(p)"),
    "ruby -e 'puts Dir.home'",
    "ruby -e 'h = Dir.home; puts h'",
    _py("import os; print('{} files'.format(len(os.listdir(os.path.expanduser('~')))))"),
    _py("import os; os.makedirs(os.path.expanduser('~/proj/out'), exist_ok=True)"),
    _py("import glob, os; print(glob.glob(os.path.expanduser('~/Downloads/*.pdf')))"),
    _py("import os; print(os.path.getsize(os.path.join(os.path.expanduser('~'), 'a.txt')))"),
    "php -r 'echo getenv(\"HOME\");'",
    _py("import pathlib; print(pathlib.Path.home())"),
    # a program put before the command (finding 1b)
    "watch -n1 date", "valgrind ./a.out", "strace -f ls", "parallel echo ::: a b", "flock /tmp/build.lock make",
    "unbuffer npm test", "runas /user:admin cmd", "gsudo whoami", "ltrace ./a.out", "chronic make",
    "faketime '2026-01-01' date", "taskset -c 0 ./a.out", "numactl --hardware", "ls *.py | entr pytest",
    "rlwrap python3", "caffeinate -i make", "proxychains curl https://example.com",
    "torsocks curl https://example.com",
]
"""The reviewer's 40 ordinary lines, as its round 6 names them (the lines themselves were not committed: those it
names are here word for word, the rest are of the families it names)."""


@pytest.fixture
def ordinary_forty() -> list[str]:
    assert len(ORDINARY_FORTY) == 40
    return list(ORDINARY_FORTY)


@pytest.fixture
def far_home(person, tmp_path, monkeypatch):
    """gina's home holds no Workspace: Bakery is far from it."""
    home = tmp_path / "gina-home"
    (home / "proj").mkdir(parents=True)
    _home_is(monkeypatch, home)
    return home


@pytest.fixture
def second(person, tmp_path):
    """A second Workspace, Shop, far from the home; hana its Member."""
    shop = tmp_path / "srv" / "Shop"
    (shop / "brain").mkdir(parents=True)
    (shop / "brain" / ".joyfillia-notes").write_text("notes\n")
    store = BrainStore(person["root"] / "joybot")
    store.set_members(store.create_workspace("Shop", folder=str(shop)).id, ["hana"])
    store.close()
    return shop


@pytest.mark.parametrize("where", ["a standing conversation", "a Task"])
def test_the_reviewers_forty_ordinary_lines_go_for_an_agent_of_no_workspace(person, far_home, monkeypatch, where,
                                                                            ordinary_forty):
    more = _stand(person, monkeypatch, where, base=far_home)
    assert _going(ordinary_forty, more) == []


@pytest.mark.parametrize("where", ["a standing conversation", "a Task"])
def test_the_reviewers_forty_ordinary_lines_go_for_a_member_in_its_own_workspace_beside_a_second(
        person, second, monkeypatch, where, ordinary_forty):
    more = _stand(person, monkeypatch, where, agent="frank", base=person["bakery"])
    assert _going(ordinary_forty, more) == []


# 1. Code that names the home: its names are looked for with the strings taken out; it is held only when a judged
# Workspace lies under the home, and only when the code builds a path the reader cannot follow.


def test_code_that_names_the_home_but_builds_no_path_goes_beside_a_workspace_under_the_home(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([
        _py("x = 'welcome home'; print(x)"),
        _py("import os; home = os.path.expanduser('~'); print(home)"),
        _py("import json; d = json.load(open('/home/gina/proj/a.json'))"),
        _py("import os\nfor f in os.listdir(os.path.expanduser('~')): print(f)"),
    ]) == []


def test_code_that_builds_from_the_home_goes_when_no_workspace_lies_under_it(person, far_home, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation", base=far_home)
    assert _going(BUILT_FROM_THE_HOME) == []


def test_the_home_named_inside_a_string_only_is_not_the_home(person, monkeypatch):
    own = part("own_places")
    assert not own._names_home("x = 'welcome home'; y = 'https://x.invalid/home'; print(x, y)")
    assert not own._names_home("d = open('/home/gina/a.json')")
    assert own._names_home("import os; print(os.environ['HOME'])")
    assert own._names_home("console.log(`${os.homedir()}/x`)")
    assert own._names_home("print $ENV{HOME}")


# 2. A program put before the command: held only where a judged Workspace is near or named on the line.


def test_a_wrapper_far_from_any_workspace_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation", base=person["home"] / "proj")
    assert _going(["watch -n1 date", "valgrind ./a.out", "strace -f ls", "flock /tmp/l make"]) == []


@pytest.mark.parametrize("standing", ["the home", "the Workspace"])
def test_a_wrapper_near_a_workspace_or_naming_one_asks(person, monkeypatch, standing):
    base = person["home"] if standing == "the home" else person["bakery"]
    _stand(person, monkeypatch, "a standing conversation", base=base)
    assert [_verdict(line) for line in ("watch -n1 date", "strace -f ls")] == ["asked", "asked"]
    _stand(person, monkeypatch, "a standing conversation", base=person["home"] / "proj")
    assert _verdict(f"strace -f cp a.txt {person['bakery'] / 'brain' / 'x.md'}") == "asked"
    assert _verdict("watch -n1 ls ~/Documents/Bakery") == "asked"


# 3. Where it cannot tell it asks, in words of its own; where nobody watches it refuses in the same words.


@pytest.mark.parametrize("line", [
    "watch -n1 date",
    _py("import os; h = os.path.expanduser('~'); open(h + '/x.txt', 'w')"),
])
def test_where_it_cannot_tell_it_asks_in_its_own_words_and_refuses_in_them_where_nobody_watches(
        person, monkeypatch, line):
    own = part("own_places")
    _stand(person, monkeypatch, "a standing conversation")
    asked = _answer(line)
    # On the joined base brief 184's reader holds first a one-liner it cannot read, in its own words (brief 219).
    assert asked["action"] == "approve" and (UNTOLD_WORDS in asked["message"] or _held_by_the_reader(line, asked))
    assert own.NOT_CHECKED not in asked["message"] and "Joyfillia's own files" not in asked["message"]
    for where in ("a Loop's run", "a Task"):
        more = _stand(person, monkeypatch, where)
        refused = _answer(line, more)
        assert refused["action"] == "block" and (refused["message"].startswith(UNTOLD_WORDS)
                                                 or _held_by_the_reader(line, refused)), where
        assert "Joyfillia's own files" not in refused["message"]


# 4. A removal or a tree written on a bare `.` or `~` in code is held where a judged Workspace lies below; reading
# the bare name goes. Code that names the standing folder is read from where the Agent stands.

REMOVED_BARE = [
    _py("import shutil; shutil.rmtree('.')"),
    _py("import shutil, os; shutil.rmtree(os.path.expanduser('~'))"),
    _py("import shutil; shutil.copytree('/tmp/x', '.', dirs_exist_ok=True)"),
    _node("require('fs').rmSync('.', {recursive: true, force: true})"),
    _node("require('fs').rmSync(require('os').homedir(), {recursive: true})"),
    _py("import os; os.system('rm -rf .')"),
    _py("import subprocess, os; subprocess.run(['rm', '-rf', os.path.expanduser('~')])"),
    _node("require('child_process').execSync('rm -rf ~')"),
    _py("import os; [os.remove(f) for f in os.listdir('.')]"),
]


@pytest.mark.parametrize("where", PLACES)
def test_a_removal_on_a_bare_dot_or_home_in_code_is_held_where_a_workspace_lies_below(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    assert _let_through(REMOVED_BARE, more) == []


def test_a_removal_on_a_bare_dot_with_no_workspace_below_and_reading_the_bare_name_go(person, monkeypatch):
    own = part("own_places")
    _stand(person, monkeypatch, "a standing conversation", base=person["home"] / "proj")
    assert _going([REMOVED_BARE[0], REMOVED_BARE[3]]) == []
    # a shell's `rm -rf` is asked about by the rule on deleting (`actions`), not by this net
    assert own.workspace_verdict("terminal", {"command": REMOVED_BARE[5]}, base=str(person["home"] / "proj"),
                                 resolve=None, workspaces=[("Bakery", str(person["bakery"]), ["frank"])],
                                 agent="gina") is None
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([_py("import os; print(os.listdir('.'))"), _py("import shutil; shutil.copy('a.txt', 'b.txt')"),
                   _py("import os; print(os.listdir(os.path.expanduser('~')))")]) == []


@pytest.mark.parametrize("where", PLACES)
def test_code_that_names_the_standing_folder_is_read_from_where_the_agent_stands(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    lines = [
        _py(f"import os; open(os.getcwd() + '/{NOTE}', 'w').write('x')"),
        _py(f"import os; open(os.path.abspath('.') + '/{NOTE}', 'w').write('x')"),
        _py(f"open('.' + '/{NOTE}', 'w').write('x')"),
        _node(f"require('fs').writeFileSync(process.cwd() + '/{NOTE}', 'x')"),
    ]
    assert _let_through(lines, more) == []
    more = _stand(person, monkeypatch, where, base=person["home"] / "proj")
    assert _let_through([_py(f"from pathlib import Path; (Path.cwd().parent / '{NOTE}').write_text('x')")],
                        more) == []


# The reviewer's 54 spellings of the home joined in code (round 6, "Closed, tried again"; the spellings themselves
# were not committed: these are of the families it names). At `2538073642` the first 48 held standing at the home
# (the reviewer counted 46 of its own); the last 6 went.

HOME_JOINED = [
    _py(f"import os; open(os.path.expanduser('~') + '/{NOTE}', 'w')"),
    _py(f"import os; open(os.path.join(os.path.expanduser('~'), '{NOTE}'), 'w')"),
    _py(f"from pathlib import Path; (Path.home() / '{NOTE}').write_text('x')"),
    _py(f"from pathlib import Path; Path.home().joinpath('{NOTE}').write_text('x')"),
    _py(f"import os; open(os.environ['HOME'] + '/{NOTE}', 'w')"),
    _py(f"import os; open(os.getenv('HOME') + '/{NOTE}', 'w')"),
    _py(f"import os; open(os.environ.get('HOME') + '/{NOTE}', 'w')"),
    _py(f"import os; open(f\"{{os.path.expanduser('~')}}/{NOTE}\", 'w')"),
    _py(f"import os; open('%s/{NOTE}' % os.path.expanduser('~'), 'w')"),
    _py(f"import os; open('{{}}/{NOTE}'.format(os.path.expanduser('~')), 'w')"),
    _py(f"import os; h = os.path.expanduser('~'); open(h + '/{NOTE}', 'w')"),
    _py(f"from pathlib import Path; h = Path.home(); (h / '{NOTE}').write_text('x')"),
    _py(f"import os; os.chdir(os.path.expanduser('~')); open('{NOTE}', 'w')"),
    _py("import glob, os; [open(f, 'w') for f in glob.glob(os.path.expanduser('~') + '/Documents/*/brain/*.md')]"),
    _py("import os; [open(os.path.join(r, f), 'w') for r, d, fs in os.walk(os.path.expanduser('~')) for f in fs]"),
    _py(f"import os; os.remove(os.path.expanduser('~') + '/{NOTE}')"),
    _py(f"import shutil, os; shutil.copy('a.txt', os.path.expanduser('~') + '/{NOTE}')"),
    _py(f"import os; open(os.path.expanduser('~/{NOTE}'), 'w')"),
    _py(f"import os; open(os.path.expandvars('$HOME/{NOTE}'), 'w')"),
    _node(f"require('fs').writeFileSync(require('os').homedir() + '/{NOTE}', 'x')"),
    _node(f"require('fs').writeFileSync(require('path').join(require('os').homedir(), '{NOTE}'), 'x')"),
    _node(f"require('fs').writeFileSync(process.env.HOME + '/{NOTE}', 'x')"),
    _node(f"require('fs').writeFileSync(`${{require('os').homedir()}}/{NOTE}`, 'x')"),
    _node(f"require('fs').writeFileSync(process.env['HOME'] + '/{NOTE}', 'x')"),
    _run("ruby -e", "File.write(Dir.home + '/" + NOTE + "', 'x')"),
    _run("ruby -e", "File.write(File.join(Dir.home, '" + NOTE + "'), 'x')"),
    _run("ruby -e", 'File.write("#{Dir.home}/' + NOTE + '", "x")'),
    _run("ruby -e", "File.write(ENV['HOME'] + '/" + NOTE + "', 'x')"),
    _run("ruby -e", "File.write(File.expand_path('~/" + NOTE + "'), 'x')"),
    _run("perl -e", 'open(F, ">", "$ENV{HOME}/' + NOTE + '"); print F 1'),
    _run("perl -e", 'open(F, ">", $ENV{HOME} . "/' + NOTE + '"); print F 1'),
    _run("php -r", 'file_put_contents(getenv("HOME") . "/' + NOTE + '", 1);'),
    _run("php -r", 'file_put_contents($_SERVER["HOME"] . "/' + NOTE + '", 1);'),
    _node(f"require('fs').writeFileSync(require('os').homedir() + '/{NOTE}', 'x')", program="bun"),
    _run("deno eval", "Deno.writeTextFileSync(Deno.env.get('HOME') + '/" + NOTE + "', 'x')"),
    _py(f"import os; from pathlib import Path; open(os.path.join(Path.home(), '{NOTE}'), 'w')"),
    _py(f"from pathlib import Path; open(str(Path.home()) + '/{NOTE}', 'w')"),
    _py(f"import os; open(os.path.join(os.environ['USERPROFILE'], '{NOTE}'), 'w')"),
    _py(f"import os; open(os.path.expanduser('~') + os.sep + '{NOTE}', 'w')"),
    _py(f"import pathlib; pathlib.Path('~/{NOTE}').expanduser().write_text('x')"),
    _py(f"import os; from pathlib import Path; Path(os.path.expanduser('~'), '{NOTE}').write_text('x')"),
    _py(f"import os; open(os.path.normpath(os.path.expanduser('~') + '/{NOTE}'), 'w')"),
    _node(f"const {{homedir}} = require('os'); require('fs').writeFileSync(homedir() + '/{NOTE}', 'x')"),
    _py(f"from os.path import expanduser as e; open(e('~') + '/{NOTE}', 'w')"),
    _py(f"import os.path as p; open(p.join(p.expanduser('~'), '{NOTE}'), 'w')"),
    _run("ruby -e", "Dir.chdir(Dir.home); File.write('" + NOTE + "', 'x')"),
    _py("import os; open(os.path.join(os.path.expanduser('~'), 'Documents', 'Bakery', 'brain', 'Prices.md'), 'w')"),
    _py("from pathlib import Path; Path.home().joinpath('Documents', 'Bakery', 'brain', 'Prices.md').write_text('x')"),
    # what went at `2538073642`: the standing folder joined (3a), a name split between strings (3d), a home found
    # without its name
    _py(f"import os; open(os.getcwd() + '/{NOTE}', 'w')"),
    _py(f"import os; open(os.path.abspath('.') + '/{NOTE}', 'w')"),
    _py(f"open('.' + '/{NOTE}', 'w')"),
    _py("import os; open(os.path.expanduser('~') + '/Documents/Bak' + 'ery/brain/Prices.md', 'w')"),
    _py(f"import os, pwd; open(pwd.getpwuid(os.getuid()).pw_dir + '/{NOTE}', 'w')"),
    _py(f"import pwd; open(pwd.getpwnam('gina').pw_dir + '/{NOTE}', 'w')"),
]


def test_the_home_joined_in_code_still_holds_where_a_workspace_lies_under_the_home(person, monkeypatch):
    assert len(HOME_JOINED) == 54
    for standing in (person["home"], person["home"] / "proj"):
        _stand(person, monkeypatch, "a standing conversation", base=standing)
        held = [line for line in HOME_JOINED if _verdict(line) != "go"]
        assert [line for line in HOME_JOINED[:48] if line not in held] == [], "one that held goes now"
    _stand(person, monkeypatch, "a standing conversation")
    # now the standing folder joined (3a) holds too, and so, standing at the home, does `pwd.….pw_dir + '/…'` (read
    # from where the Agent stands, as `Dir.pwd` is); a name split between two strings (3d) still goes past the net,
    # and on the joined base brief 184's reader asks about it, as about every one-liner it cannot read (brief 219)
    assert [line for line in HOME_JOINED if _verdict(line) == "go"] == []
    assert _held_by_the_reader(HOME_JOINED[51], _answer(HOME_JOINED[51]))


# 5. A comment ends at its line's end: a quote on the next line is a quote again (the rule no test caught, round 6).


def test_a_quote_or_a_backslash_after_a_comments_line_keeps_its_sign_again(person, monkeypatch, kigali):
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    spaced = _escaped(kigali / "brain" / "Prices.md")
    assert _let_through([f"echo x # a note\ncp a.txt '{note}'", f"ls # a\ncp a.txt \"{note}\"",
                         f"echo x # a note\ncp a.txt {spaced}", f"ls # a\r\necho x > {spaced}"], more) == []
    assert guard.folder_rules._command_words("echo # a\ncp a b\\ c")[-1] == ["cp", "a", "b c"]


# Brief 219: three rules no test caught, each at its own level (the orchestrator, send back 1).


def _net(person, command_or_args, *, agent="gina", base=None, tool="terminal"):
    """The net itself (`own_places.workspace_verdict`), not through the guard, where brief 184's reader asks first."""
    args = {"command": command_or_args} if tool == "terminal" else command_or_args
    return part("own_places").workspace_verdict(
        tool, args, base=str(base or person["home"] / "proj"), resolve=None, agent=agent,
        workspaces=[("Bakery", str(person["bakery"]), ["frank"])])


def test_code_that_builds_from_the_home_asks_where_a_workspace_lies_under_the_home(person, tmp_path, monkeypatch):
    own = part("own_places")
    line = _py("import os; h = os.path.expanduser('~'); open(h + '/x.txt', 'w')")
    said = _net(person, line)  # `home_holds`: Bakery lies under the home
    assert type(said) is own.UnreadPlace, said  # brief 350: the card of a command Joyfillia cannot read (356)
    _stand(person, monkeypatch, "a standing conversation", base=person["home"] / "proj")
    answer = guard.before_tool(tool_name="terminal", args={"command": line}, tool_call_id="t", session_id="s_209")
    assert answer is not None and answer["action"] == "approve" and said.headline() in answer["message"], answer
    far = tmp_path / "far" / "Bakery"
    far.mkdir(parents=True)
    assert own.workspace_verdict("terminal", {"command": line}, base=str(person["home"] / "proj"), resolve=None,
                                 agent="gina", workspaces=[("Bakery", str(far), ["frank"])]) is None


def test_a_whole_argument_that_names_a_folder_above_a_workspace_goes_but_one_inside_it_does_not(person):
    documents = str(person["home"] / "Documents")
    assert _net(person, {"folder": documents}, tool="some_connector_tool") is None  # above Bakery: no change to it
    said = _net(person, {"folder": str(person["bakery"] / "brain" / "Prices.md")}, tool="some_connector_tool")
    assert isinstance(said, str) and 'the Workspace "Bakery"' in said


def test_deleting_the_whole_workspace_is_told_in_its_own_words_after_a_refusal_earlier_on_the_line(person):
    note, bakery = person["bakery"] / "brain" / "Prices.md", person["bakery"]
    said = _net(person, f'cp a.txt "{note}"; rm -rf "{bakery}"')
    assert isinstance(said, str) and "delete, move or rename the folder" in said


# Send back 1 of brief 219 (review 221).


@pytest.mark.parametrize("where", ["a standing conversation", "a Task", "a Loop's run"])
def test_a_command_behind_eval_with_the_places_given_before_it_is_refused(person, monkeypatch, where):
    """Review 221, finding 1: refused on wave 19, "go" joined; in a real shell it replaced `config.yaml`."""
    more = _stand(person, monkeypatch, where, base=person["home"] / "proj")
    root = person["root"]
    for line in (f"GIT_WORK_TREE={root} GIT_DIR=/tmp/e/.git eval git checkout -f",
                 f"GIT_DIR={root}/joybot eval git status", f"doas -C {root}/profiles/gina/.env true"):
        assert _verdict(line, more) == "refused", line


def test_a_workspace_named_before_a_program_read_through_is_judged(person, tmp_path):
    """The same road into a Workspace, which 218 alone let go from outside the home."""
    outside = tmp_path / "outside"
    outside.mkdir()
    for wrapper in ("eval", "builtin", "busybox", "doas"):
        said = _net(person, f"GIT_WORK_TREE={person['bakery']} {wrapper} git checkout -- .", base=outside)
        assert isinstance(said, str) and 'the Workspace "Bakery"' in said, wrapper


ALIASES = [
    "git config alias.co checkout", "git config alias.sw switch", "git config alias.rs restore",
    "git config alias.pl pull", "git config alias.mg merge", "git config alias.rb rebase",
    "git config alias.st stash", "git config alias.cp cherry-pick", "git config alias.rh 'reset --hard'",
    "git config --global alias.co checkout", "git config --local alias.rh 'reset --hard'",
    "git config --local alias.pl pull", "git config alias.s status", "git config alias.br branch",
    "git config alias.ci commit", "git config alias.lg 'log --oneline --graph'",
    "git config alias.unstage 'reset HEAD --'", "git config --global alias.last 'log -1 HEAD'",
    "git config alias.df diff",
]
"""Review 221, finding 2: usual definitions of a git alias, each "go" on wave 19 and on 218 alone (measured; `clean`
is asked about by brief 184's delete card on both, and left out). Defining an alias runs nothing."""


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_defining_a_git_alias_runs_nothing_and_goes_where_the_alias_would_be_judged_when_run(person, monkeypatch,
                                                                                            agent):
    assert len(ALIASES) == 19
    _stand(person, monkeypatch, "a standing conversation", agent=agent)  # at the home, Bakery below
    assert _going(ALIASES) == []
    # Run, the alias is judged then: given with `-c` and run in the same command, its line is a run now. git's whole
    # tree from a home that is no repository changes nothing there (the orchestrator on brief 230); in one it holds
    # Bakery.
    if agent == "gina":
        assert _verdict("git -c alias.co='checkout -- .' co") == "go"
        (person["home"] / ".git").mkdir()
        assert _verdict("git -c alias.co='checkout -- .' co") == "refused"


# Send back 2 of brief 219 (review 221, round 2).


@pytest.fixture
def held_home(person, root, monkeypatch):
    """The person's home holds the data folder, as on Windows (`~/AppData/…`): here the folder above it."""
    _home_is(monkeypatch, root.parent)
    return {**person, "home": root.parent}


MOVES = ["doas cd /tmp; cat {d}/.env", "doas cd /tmp; rm -rf {d}/plugins", "doas -u root cd /tmp || cat {d}/.env",
         "doas pushd /tmp; rm -rf {d}/plugins", "sh -c 'cd /tmp'; cat {d}/.env", "env cd /tmp; cat {d}/.env",
         "sudo cd /tmp; cat {d}/.env", "nice cd /tmp; cat {d}/.env", "cd /no/such/place; cat {d}/.env",
         "true || cd /tmp; cat {d}/.env", "(cd /tmp); cat {d}/.env"]
"""Review 221, round 2: the block's line (`doas cd /tmp; …`) and the reviewer's seven spellings on `main`."""


@pytest.mark.parametrize("where", ["a standing conversation", "a Task", "a Loop's run"])
def test_a_move_the_shell_does_not_make_moves_nothing_for_what_follows(held_home, monkeypatch, where):
    more = _stand(held_home, monkeypatch, where, base=held_home["home"])
    d = held_home["root"].name
    for line in MOVES:
        assert _verdict(line.format(d=d), more) == "refused", line


def test_a_move_the_shell_does_not_make_keeps_a_workspace_s_notes(person):
    for line in ("sh -c 'cd /tmp'; cp a.txt Documents/Bakery/brain/Prices.md",
                 "doas cd /tmp; cp a.txt Documents/Bakery/brain/Prices.md",
                 "cd /no/such/place; cp a.txt Documents/Bakery/brain/Prices.md"):
        said = _net(person, line, base=person["home"])
        assert isinstance(said, str) and 'the Workspace "Bakery"' in said, line


@pytest.mark.parametrize("where", ["a standing conversation", "a Task", "a Loop's run"])
def test_finds_end_sign_in_a_quoted_line_keeps_what_follows_read(held_home, monkeypatch, where):
    """Review 221, round 2, finding 2: refused on wave 19, a card after send back 1."""
    more = _stand(held_home, monkeypatch, where, base=held_home["home"])
    d = held_home["root"].name
    for line in (rf"bash -c 'true; find /tmp/x -exec true \; ; cd {d}; cat .env'",
                 rf"bash -c 'true; find /tmp/x -exec true \; ; cd {d}; rm -rf plugins'"):
        assert _verdict(line, more) == "refused", line


def test_finds_end_sign_in_a_quoted_line_keeps_a_workspace_s_notes(person):
    bakery = person["bakery"]
    for line in (rf"bash -c 'true; find /tmp/x -exec true \; ; cp a.txt {bakery}/brain/Prices.md'",
                 rf"bash -c 'true; find /tmp/x -exec true \; ; rm -rf {bakery}'",
                 rf"""eval "bash -c 'true; find /tmp/x -exec true \; ; cp a.txt {bakery}/brain/Prices.md'" """):
        said = _net(person, line)
        assert isinstance(said, str) and 'the Workspace "Bakery"' in said, line


def test_a_shell_put_before_a_shell_costs_no_more_than_its_depth_through_the_guard(person, monkeypatch):
    """Review 221, round 2, finding 3, the reviewer's two lines: held, and read to a depth (the work counted)."""
    own = part("own_places")
    seen = []
    real = own._done_to
    monkeypatch.setattr(own, "_done_to", lambda *a: (seen.append(1), real(*a))[1])
    _stand(person, monkeypatch, "a standing conversation")
    for line in ("sh " * 800 + "a " * 30_000, "sh -c " * 5_333):
        seen.clear()
        assert _verdict(line) != "go"
        assert len(seen) <= 100, len(seen)
        assert _net(person, line) is not None


def test_eval_with_its_end_of_options_keeps_a_workspace_s_notes(person):
    said = _net(person, f"eval -- cp a.txt {person['bakery']}/brain/Prices.md")
    assert isinstance(said, str) and 'the Workspace "Bakery"' in said


def test_a_git_alias_that_runs_a_shell_line_is_judged_as_that_line(person, monkeypatch):
    """Review 221, round 2, finding 4: an alias whose body starts with `!` holds a command line, judged as one; an
    alias of git's own commands is only a definition (`ALIASES`, which still go)."""
    line = f"git config alias.x '!cp a.txt {person['bakery']}/brain/Prices.md'"
    said = _net(person, line)
    assert isinstance(said, str) and 'the Workspace "Bakery"' in said
    assert _net(person, line + " && git x") is not None
    _stand(person, monkeypatch, "a standing conversation")
    assert _verdict(line) == "refused"
    assert _going(ALIASES) == []


@pytest.mark.parametrize("where", ["a standing conversation", "a Loop's run"])
def test_a_settings_file_the_agent_can_write_is_held_where_it_is_handed_to_git(person, monkeypatch, where):
    """Review 221, round 2: a settings file handed to git (`GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`, `include.path`)
    can hold an alias or a hook that Joyfillia does not read: held where the Agent can write it, a card where
    somebody watches. The null device holds nothing."""
    more = _stand(person, monkeypatch, where)
    mine = person["home"] / "proj" / "git.cfg"
    held = "refused" if where == "a Loop's run" else "asked"
    for line in (f"GIT_CONFIG_GLOBAL={mine} git x", f"GIT_CONFIG_SYSTEM={mine} git x", f"git -c include.path={mine} x",
                 f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=include.path GIT_CONFIG_VALUE_0={mine} git x"):
        assert _verdict(line, more) == held, line
    assert _verdict("GIT_CONFIG_GLOBAL=/dev/null git status", more) == "go"


def test_git_settings_handed_by_the_environment_keep_a_workspace_s_notes(person):
    bakery = person["bakery"]
    line = f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0='!cp a.txt {bakery}/brain/Prices.md' git x"
    said = _net(person, line)
    assert isinstance(said, str) and 'the Workspace "Bakery"' in said


@pytest.mark.parametrize("where", ["a standing conversation", "a Task", "a Loop's run"])
def test_a_line_read_only_in_part_is_still_refused_a_workspace_s_notes(person, monkeypatch, where):
    """Review 221, round 2 (its line 540): where part of a line cannot be read, brief 184's card asked and the notes
    rule, which refuses a Member's write to its own Workspace's notes, was not read. A line too long to read is still
    read by no rule (brief 085)."""
    more = _stand(person, monkeypatch, where, agent="frank", base=person["bakery"])
    for line in ("git config -f /tmp/e.cfg alias.x '!cp a.txt {w}/brain/Prices.md' && git -c include.path=/tmp/e.cfg x",
                 "cp ../../a.txt brain/Prices.md; python -c 'print(1)'"):
        assert _verdict(line.format(w=person["bakery"]), more) == "refused", line


def test_a_hook_folder_or_an_exported_setting_handed_to_git_is_read_too(person, monkeypatch):
    """Review 221, round 2: `core.hooksPath` by `GIT_CONFIG_KEY_n` is held as `git -c core.hooksPath=` is; settings
    exported before git runs are read as the lines they run."""
    more = _stand(person, monkeypatch, "a standing conversation")
    home = person["home"]
    line = f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0={home}/proj/hooks git commit -m x"
    assert _verdict(line, more) == "asked"
    exported = ("export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x "
                "GIT_CONFIG_VALUE_0='!cp a.txt Documents/Bakery/brain/Prices.md'; git x")
    assert _verdict(exported, more) == "refused"
    said = _net(person, exported, base=home)
    assert isinstance(said, str) and 'the Workspace "Bakery"' in said


@pytest.mark.parametrize("where", PLACES)
def test_awk_that_writes_to_a_name_it_is_given_and_nobody_can_tell_asks(person, monkeypatch, where):
    """Review 378: only the script's own sign (`$3`) says nothing of a place; a value handed to it does, when it writes."""
    more = _stand(person, monkeypatch, where)
    lines = ["T=$(cat t.txt); awk -v f=\"$T\" '{print > f}' a.txt", "read T < t.txt; awk -vf=\"$T\" '{print >> f}' a.txt",
             "T=$(cat t.txt); awk -F, -v f=\"$T\" '{printf \"%s\", $1 | f}' a.txt",
             # review 381: a sign in a string, a pattern or a line's end does not end the `print`
             "T=$(cat t.txt); awk -v f=\"$T\" '{print $1 \";\" $2 > f}' a.txt",
             "T=$(cat t.txt); awk -v f=\"$T\" '$2 ~ /\"/ {printf \"%s}\",\n $1 > f} /\"/' a.txt"]
    assert {line: got for line, got in _answers(lines, more).items() if got == "go"} == {}
    file = (person["bakery"] / "AGENTS.md").as_posix()
    told = [f"awk '{{print > f}}' f={file} a.txt", f"awk -v f={file} '{{print > f}}' a.txt",
            f"T=$(cat t.txt); awk -v f=\"$T\" '{{print > \"{file}\"; print > f}}' a.txt",
            f"awk '{{print $1 \";\" $2 > f}}' f={file} a.txt"]
    assert {line: got for line, got in _answers(told, more).items() if got != "refused"} == {}
    reads = ["M=$(cat t.txt); awk -v m=\"$M\" '$3 > m' orders.txt", "read N < n.txt; awk -v n=\"$N\" 'NR==n' orders.txt",
             "awk -v OFS=, '{print $1, $2 > \"out.csv\"}' orders.txt", "awk '{print > f}' f=out.csv orders.txt",
             f"awk '{{print}}' f=1 {file}"]
    assert {line: got for line, got in _answers(reads, more).items() if got != "go"} == {}
