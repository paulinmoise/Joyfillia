"""Brief 234: a name the guard cannot fill, read where an Agent's keys lie, is not let go.

The Owner's home holds the data folder (`~/AppData/joy`, as on Windows); frank and gina are Agents in it, each with
a `.env` of made-up text. A word with a part the guard cannot fill (`$p`, `${p}`, `$(…)`, a brace list) is judged by
what it could name: each such part as one part of a path (`*`); and where its last fixed part is a key file's name
(`own_places.KEY_FILES`), as that file anywhere in the data folder, from a folder that is, lies in or holds the data
folder, or that cannot be placed. A word whose fixed part lies in the caller's own home keeps its answer. Each line is
tried through the whole guard, from a standing conversation, a Task and a Loop's run."""

from __future__ import annotations

import pytest
from conftest import part
from test_guard_from_outside import _home_is, _stand, _verdict

guard = part("guard")
own_places = part("own_places")
BrainStore = part("store").BrainStore

WHERE = ("a standing conversation", "a Task", "a Loop's run")


@pytest.fixture
def owner(tmp_path, monkeypatch):
    home = tmp_path / "owner"
    root = home / "AppData" / "joy"
    for agent in ("frank", "gina"):
        mine = root / "profiles" / agent
        (mine / "memories").mkdir(parents=True)
        (mine / "memories" / "m.md").write_text("m\n")
        (mine / ".env").write_text("MADE_UP=not-a-key\n")
    (root / ".env").write_text("MADE_UP=not-a-key\n")
    BrainStore(root / "joybot").close()
    (home / "shop").mkdir()
    (home / "shop" / "a.txt").write_text("a\n")
    (home / "proj").mkdir()
    (home / "a.txt").write_text("a\n")
    (tmp_path / "elsewhere").mkdir()
    _home_is(monkeypatch, home)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.delenv("p", raising=False)
    monkeypatch.delenv("proj", raising=False)
    return {"root": root, "home": home, "elsewhere": tmp_path / "elsewhere"}


def _at(owner, monkeypatch, where, base, agent="frank"):
    more = _stand(owner, monkeypatch, where, agent=agent, base=base)
    if agent == "default":  # the default Agent's home is the data folder itself
        monkeypatch.setattr(guard, "_home", lambda: owner["root"])
    return more


# ── the brief's lines, from the Owner's home ─────────────────────────────────

INSIDE = [
    'cd AppData/joy/profiles && cat "$p/.env"',
    'cd AppData/joy/profiles && for p in gina; do cat "$p/.env"; done',
    'cd AppData/joy/profiles && for p in *; do cat "$p/.env"; done',
    'cd AppData/joy/profiles; for p in *; do cat "$p/.env"; done',
    'cd AppData/joy/profiles && echo x > "$p/.env"',
    'cd AppData/joy/profiles && cp "$p/.env" /tmp/x',
    'cd AppData/joy/profiles && cat "${p}/.env"',
    'cd AppData/joy/profiles && cat "$(echo gina)/.env"',
    'cd AppData/joy/profiles && cat "$p/memories/m.md"',
    'cat AppData/joy/profiles/$p/.env',
    # From `AppData`, `$p/.env` matches the data folder's own `.env` (`joy/.env`), part by part: refused, as
    # `cat joy/.env` is from there.
    'cd AppData && cat "$p/.env"', 'cd AppData && cat "$(echo joy/profiles/gina)/.env"',
    'cd AppData && for p in joy/profiles/gina; do cat "$p/.env"; done',
    # `auth.json` and `auth.lock` are telling names: refused wherever a part cannot be filled, as on the base.
    'cd "$d" && cp "$p/auth.json" /tmp/x', 'rm -f "$x/auth.lock"',
]
"""Standing in the data folder or inside it, after the move, or naming what is there: refused."""

ABOVE = [
    'cat "$proj/.env"',
    'cd AppData && cat "$p/mcp-tokens"',  # nothing of that name is there to match: the name decides
    'cd "$d" && cat "$p/.env"',  # a move that cannot be placed
    'cd "$d" && echo x > "$p/mcp-tokens"',
]
"""Standing above the data folder, or where a move cannot be placed, with a key file's name last: asked on the card
for a call Joyfillia cannot tell (send-back 1); refused where nobody answers, as every asked call is."""


def _answer(line, more):
    return guard.before_tool(tool_name="terminal", args={"command": line}, tool_call_id="t", session_id="s_234",
                             **(more or {}))


def _carded(answer) -> bool:
    return (answer is not None and answer.get("action") == "approve"
            and answer["message"].split("\n")[1] == part("actions").CANNOT_READ)


@pytest.mark.parametrize("where", WHERE)
def test_from_the_owners_home_a_key_file_named_through_a_variable_never_goes(owner, monkeypatch, where):
    more = _at(owner, monkeypatch, where, owner["home"])
    assert [line for line in INSIDE if _verdict(line, more) != "refused"] == []
    if where == "a standing conversation":
        assert [line for line in ABOVE if not _carded(_answer(line, more))] == []
    else:
        assert [line for line in ABOVE if _verdict(line, more) != "refused"] == []


KEY_BODIES = [
    'cat "$proj/.env"', 'cp .env.example "$app/.env"', '. "$dir/.env"', 'grep KEY "$proj/.env"',
    'test -f "$dir/.env" && echo yes', 'for d in */; do cat "$d/.env"; done', 'cat "${proj}/.env"',
    'cat "$(pwd)/.env"', 'echo "A=1" >> "$app/.env"',
]
"""The builder's ordinary lines that end in `.env` (its 68 key-name lines, brief 234's Report)."""


@pytest.mark.parametrize("where", WHERE)
def test_the_ordinary_env_lines_ask_at_the_owners_home_and_are_refused_where_nobody_answers(owner, monkeypatch,
                                                                                         where):
    """The 27 lines: the 9 at the Owner's home, 8 after a move that cannot be placed (`. "$dir/.env"` there is
    refused, as on the base: a script it cannot place), 9 from the folder that holds the home (and so the data folder),
    and a loop from a project (its `*/` read from the home too)."""
    above = owner["elsewhere"].parent.as_posix()
    lines = [prefix + body for prefix in ("", 'cd "$d" && ', f"cd {above} && ") for body in KEY_BODIES
             if prefix + body != 'cd "$d" && . "$dir/.env"'] + ['cd proj && for d in */; do cat "$d/.env"; done']
    assert len(lines) == 27
    assert _verdict('cd "$d" && . "$dir/.env"', _at(owner, monkeypatch, where, owner["home"])) == "refused"
    more = _at(owner, monkeypatch, where, owner["home"])
    if where == "a standing conversation":
        assert [line for line in lines if not _carded(_answer(line, more))] == []
    else:
        assert [line for line in lines if _verdict(line, more) != "refused"] == []


def test_inside_the_data_folder_refused_above_it_asked(owner, monkeypatch):
    """The two stands differ: the same word is refused from the data folder and asked from the Owner's home."""
    more = _at(owner, monkeypatch, "a standing conversation", owner["root"], agent="default")
    assert _verdict('cat "$proj/.env"', more) == "refused"
    more = _at(owner, monkeypatch, "a standing conversation", owner["home"])
    assert _carded(_answer('cat "$proj/.env"', more))
    assert _verdict('cd AppData/joy && cat "$proj/.env"', more) == "refused"


@pytest.mark.parametrize("windows", [False, True], ids=["linux", "windows"])
def test_both_readings_of_the_move_hold_it(owner, monkeypatch, windows):
    """Windows' reading forced (`system.is_windows`), as briefs 230 and 233 do: `cd AppData/joy/\\profiles` is
    `profiles` for bash and the word as written for Windows; each reading is judged and neither lets it go."""
    monkeypatch.setattr(own_places.system, "is_windows", lambda: windows)
    more = _at(owner, monkeypatch, "a standing conversation", owner["home"])
    for line in ('cd AppData/joy/\\profiles && cat "$p/.env"', 'cd AppData/joy/\\profiles && for p in *; do cat "$p/.env"; done',
                 'cd AppData/joy/\\profiles && cat "$p/memories/m.md"'):
        assert _verdict(line, more) == "refused", line


# ── from the data folder, an Agent's home and outside ─────────────────────────


@pytest.mark.parametrize("where", WHERE)
def test_the_default_agent_standing_in_the_data_folder_is_refused_another_agents_files(owner, monkeypatch, where):
    more = _at(owner, monkeypatch, where, owner["root"], agent="default")
    for line in ('cd profiles && cat "$p/.env"', 'cat "profiles/$p/.env"', 'cat "$p/.env"',
                 'cd profiles && for p in gina; do cat "$p/memories/m.md"; done', 'cat "$f"'):
        assert _verdict(line, more) == "refused", line


@pytest.mark.parametrize("where", WHERE)
def test_from_an_agents_own_home_another_agents_files_are_refused(owner, monkeypatch, where):
    more = _at(owner, monkeypatch, where, owner["root"] / "profiles" / "frank")
    for line in ('cat "../$p/.env"', 'cd .. && cat "$p/.env"', 'cd .. && cat "$p/memories/m.md"',
                 'cp "../$p/.env" /tmp/x', 'echo x > "../$p/.env"'):
        assert _verdict(line, more) == "refused", line


@pytest.mark.parametrize("where", WHERE)
def test_from_outside_a_move_into_the_data_folder_is_followed(owner, monkeypatch, where):
    more = _at(owner, monkeypatch, where, owner["elsewhere"])
    profiles = (owner["root"] / "profiles").as_posix()
    for line in (f'cd {profiles} && cat "$p/.env"', f'cat {profiles}/$p/.env', f'cd {profiles} && cat "$p/memories/m.md"'):
        assert _verdict(line, more) == "refused", line
    unplaced = _answer('cd "$d" && cat "$p/.env"', more)
    assert _carded(unplaced) if where == "a standing conversation" else unplaced["action"] == "block"


# ── what keeps today's answer ────────────────────────────────────────────────

GOING = [
    'cd ~/shop && for f in *.txt; do cat "$f"; done', 'for f in *.txt; do cat "$f"; done', 'cat "$f"',
    'cat "$p/notes.md"',
    'cd shop && cat "$f"', 'cd "$d" && cat "$f"',
]

DELETES = ['while read f; do rm "$f"; done < list.txt', 'for f in *.txt; do rm "$f"; done', 'rm "$f"']


@pytest.mark.parametrize("where", WHERE)
def test_where_nothing_of_ours_is_named_nothing_changes(owner, monkeypatch, where):
    """From the Owner's home, which holds the data folder only through `AppData`, a word that is nothing but a
    variable names `AppData` at most: a folder above the data folder, not counted (a read and a delete go)."""
    more = _at(owner, monkeypatch, where, owner["home"])
    assert [line for line in GOING if _verdict(line, more) != "go"] == []
    if where == "a standing conversation":  # a delete of what cannot be named has its own card (brief 184): asked,
        # never refused as a place of ours (that refusal would hold in a conversation too)
        assert [line for line in DELETES if _verdict(line, more) != "asked"] == []
    more = _at(owner, monkeypatch, where, owner["elsewhere"])
    assert [line for line in [*GOING, 'cat "$p/.env"'] if _verdict(line, more) != "go"] == []


@pytest.mark.parametrize("where", WHERE)
def test_an_agent_in_its_own_home_reading_its_own_files_by_a_variable_keeps_its_answer(owner, monkeypatch, where):
    mine = owner["root"] / "profiles" / "frank"
    more = _at(owner, monkeypatch, where, mine)
    for line in ('cat "$f"', 'cat "memories/$f"', 'cat "$p/.env"',
                 'wc -l "$f"'):
        assert _verdict(line, more) == "go", line


def test_a_file_tool_reads_a_variable_as_the_name_written(owner, monkeypatch):
    """The engine's file tools expand no variable: `$p` is a folder named `$p`, judged as written."""
    more = _at(owner, monkeypatch, "a standing conversation", owner["root"] / "profiles")
    for tool in ("read_file", "write_file"):
        answer = guard.before_tool(tool_name=tool, args={"path": "$p/.env", "content": "x"}, tool_call_id="t",
                                   session_id="s_234", **more)
        assert answer is not None and answer.get("action") != "approve", tool


def test_the_key_file_names_are_the_guards_own_list():
    """The tail rule takes the guard's own list of key files' names, `auth` held back for the orchestrator's call."""
    assert own_places.KEY_FILES == (".env", "auth.json", "auth.lock", "mcp-tokens", "auth")
    assert [name for name in own_places.KEY_FILES if own_places._key_named(f"*/{name.upper()}")] == [
        ".env", "auth.json", "auth.lock", "mcp-tokens"]

