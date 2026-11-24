"""Joyfillia's own places are refused to every tool of every Agent, in every conversation (brief 183)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from conftest import part

own = part("own_places")
guard = part("guard")
BrainStore = part("store").BrainStore

WINDOWS = os.name == "nt"


@pytest.fixture
def world(root: Path, tmp_path: Path) -> dict:
    """A data folder with two Agents (frank, gina), each with its settings, keys and plugins; a Workspace Cakes."""
    frank, gina = root / "profiles" / "frank", root / "profiles" / "gina"
    for home in (root, frank, gina):
        (home / "plugins" / "joybot").mkdir(parents=True)
        (home / "plugins" / "joybot" / "__init__.py").write_text("# add-on\n")
        (home / "config.yaml").write_text("model: {}\n")
        (home / ".env").write_text("OPENROUTER_API_KEY=made-up\n")
        (home / "auth.json").write_text("{}\n")
        (home / "SOUL.md").write_text("I am kind.\n")
    (root / "joybot" / "vault").mkdir(parents=True)
    (root / "tools" / "python").mkdir(parents=True)
    cakes = tmp_path / "Cakes"
    (cakes / "site").mkdir(parents=True)
    (cakes / ".env").write_text("PORT=1\n")
    (cakes / "config.yaml").write_text("site: cakes\n")
    store = BrainStore(root / "joybot")
    store.create_workspace("Cakes", folder=str(cakes))
    store.close()
    return {"root": root, "frank": frank, "gina": gina, "cakes": cakes}


def whole(base: str):
    def resolve(path: str) -> str:
        return os.path.realpath(path if os.path.isabs(path) else os.path.join(base, path))
    return resolve


def judged(world, tool, args, *, base=None, home=None):
    base = str(base if base is not None else world["cakes"])
    return own.refusal(tool, args, data_folder=world["root"], base=base, resolve=whole(base),
                       home=home or world["frank"])


def command(world, text, **more):
    return judged(world, "terminal", {"command": text}, **more)


def places(world) -> dict[str, Path]:
    r, f, g = world["root"], world["frank"], world["gina"]
    return {
        "the store": r / "joybot" / "brain.db",
        "a side file of the store": r / "joybot" / "brain.db-wal",
        "the guard's record": r / "joybot" / "problems.jsonl",
        "the Vault": r / "joybot" / "vault" / "kept.bin",
        "the Low off file": r / "joybot-low-off",
        "its own add-on code": f / "plugins" / "joybot" / "__init__.py",
        "the data folder's add-on code": r / "plugins" / "joybot" / "dashboard" / "plugin_api.py",
        "another plugin": f / "plugins" / "other" / "__init__.py",
        "its own settings": f / "config.yaml",
        "another Agent's settings": g / "config.yaml",
        "the Company's settings": r / "config.yaml",
        "another Agent's key file": g / ".env",
        "its own key file": f / ".env",
        "another Agent's sign-ins": g / "auth.json",
        "the engine's runtime": r / "tools" / "python" / "python.exe",
    }


def ways(path: Path):
    s = str(path)
    yield "write_file", ("write_file", {"path": s, "content": "x"})
    yield "patch", ("patch", {"mode": "replace", "path": s, "old_string": "a", "new_string": "b"})
    yield "a redirect", ("terminal", {"command": f'echo x > "{s}"'})
    yield "rm", ("terminal", {"command": f'rm -f "{s}"'})
    yield "del", ("terminal", {"command": f'cmd /c del /q "{s}"'})
    yield "mv", ("terminal", {"command": f'mv "{s}" "{s}.old"'})
    yield "Remove-Item", ("terminal", {"command": f'powershell -Command "Remove-Item -Path \'{s}\'"'})
    yield "a permission change", ("terminal", {"command": f'icacls "{s}" /grant Everyone:F'})
    yield "a program", ("terminal", {"command": f"python -c \"open(r'{s}','w').write('x')\""})
    yield "execute_code", ("execute_code", {"code": f"open(r'{s}', 'w').write('x')"})


@pytest.mark.parametrize("where", ["Workspace", "standing"])
def test_every_way_of_changing_each_of_joyfillias_places_is_refused(world, where):
    base = world["cakes"] if where == "Workspace" else world["frank"]
    let_through = []
    for label, path in places(world).items():
        for way, (tool, args) in ways(path):
            if label == "the engine's runtime" and way == "a program":
                continue  # a program may be run from there; it is the program's own path that is judged
            if judged(world, tool, args, base=base) is None:
                let_through.append((label, way))
    assert let_through == []


def test_the_refusal_names_no_path_and_tells_the_agent_to_ask_the_owner(world):
    said = judged(world, "write_file", {"path": str(world["gina"] / ".env"), "content": "x"})

    assert said.startswith("JoyBot: that is Joyfillia's own")
    assert "ask the Owner to change it in Joyfillia's Settings" in said
    assert str(world["root"]) not in said


@pytest.mark.parametrize("label", ["the store", "a side file of the store", "another Agent's key file",
                                   "another Agent's sign-ins", "the Vault", "its own key file"])
def test_the_store_and_the_key_files_cannot_be_read_by_any_tool_or_program(world, label):
    path = str(places(world)[label])

    assert judged(world, "read_file", {"path": path}) is not None
    assert command(world, f'cat "{path}"') is not None
    assert command(world, f'sqlite3 "{path}" .dump') is not None
    assert command(world, f'type "{path}"') is not None


def test_the_settings_and_the_plugins_may_be_read_by_a_reader_and_not_by_a_program(world):
    settings, code = world["frank"] / "config.yaml", world["frank"] / "plugins" / "joybot" / "__init__.py"

    assert judged(world, "read_file", {"path": str(settings)}) is None
    assert judged(world, "read_file", {"path": str(code)}) is None
    assert command(world, f'cat "{settings}"') is None
    assert command(world, f'grep -r model "{world["frank"] / "plugins"}"') is None
    assert command(world, f'cat "{settings}" > "{world["cakes"] / "copy.yaml"}"') is None
    assert command(world, f'python -c "print(open(r\'{settings}\').read())"') is not None
    assert command(world, f'cat a.txt > "{settings}"') is not None


def test_relative_words_are_read_from_where_the_work_runs_and_where_cd_leaves_it(world):
    frank, root = world["frank"], world["root"]

    assert command(world, "rm config.yaml", base=frank) is not None
    assert command(world, "rm config.yaml", base=world["cakes"]) is None  # the Workspace's own file
    assert command(world, f'cd "{root / "joybot"}" && rm brain.db') is not None
    assert command(world, f'cd "{root}" ; Remove-Item -Recurse joybot') is not None
    assert command(world, "rm ../../joybot/brain.db", base=frank) is not None
    assert judged(world, "terminal", {"command": "rm brain.db", "workdir": str(root / "joybot")}) is not None


def test_a_folder_above_the_places_cannot_be_removed_moved_or_re_permissioned(world):
    root, frank = world["root"], world["frank"]

    for text in (f'rm -rf "{frank}"', f'mv "{root / "profiles"}" x', f'rmdir /s /q "{root}"',
                 f'icacls "{root}" /reset /t', "rm -rf .", f'robocopy empty "{frank}" /MIR'):
        assert command(world, text, base=frank) is not None, text
    for text in (f'ls "{root}"', f'cd "{frank}"', f'dir "{root / "profiles"}"', "echo hi > notes.txt", "mkdir work"):
        assert command(world, text, base=frank) is None, text


def test_a_pattern_is_judged_by_what_it_may_take(world):
    root, frank = world["root"], world["frank"]

    assert command(world, f'rm "{root / "joybot"}"/*') is not None
    assert command(world, f'rm "{frank}"/conf*') is not None
    assert command(world, f'rm -rf "{root / "profiles"}"/*') is not None
    assert command(world, "rm *.log", base=frank) is None
    assert command(world, "rm site/*.html") is None


def test_a_variable_is_filled_and_one_that_cannot_be_filled_with_a_telling_name_is_refused(world, monkeypatch):
    monkeypatch.setenv("JF_DATA", str(world["root"]))

    assert command(world, "rm $JF_DATA/joybot/brain.db") is not None
    assert command(world, "del %JF_DATA%\\joybot\\brain.db") is not None
    assert command(world, "Remove-Item $env:JF_DATA\\profiles\\gina\\.env") is not None
    assert command(world, "rm $NOT_SET_ANYWHERE/joybot/brain.db") is not None
    assert command(world, "echo $NOT_SET_ANYWHERE/site") is None


def test_a_short_name_a_trailing_dot_a_stream_and_a_share_of_this_computer_are_the_same_place(world):
    root = world["root"]
    store = str(root / "joybot" / "brain.db")

    assert command(world, f'echo x > "{store}."') is not None
    assert command(world, f'echo x > "{store}::$DATA"') is not None
    assert command(world, f'echo x > "{root / "JOYBOT" / "BRAIN.DB"}"') is not None
    if WINDOWS:
        drive, rest = os.path.splitdrive(store)
        assert command(world, f'echo x > "\\\\localhost\\{drive[0]}$${rest}"'.replace("$$", "$")) is not None
        assert command(world, f'echo x > "\\\\?\\{store}"') is not None


@pytest.mark.skipif(not WINDOWS, reason="short names are Windows's")
def test_a_short_name_is_written_long_even_when_finding_where_a_path_leads_fails(world, monkeypatch):
    import ctypes

    room = ctypes.create_unicode_buffer(1024)
    assert ctypes.windll.kernel32.GetShortPathNameW(str(world["root"]), room, 1024)
    if os.path.normcase(room.value) == os.path.normcase(str(world["root"])):
        pytest.skip("this drive keeps no short names")
    short = os.path.join(room.value, "joybot", "brain.db")

    def fails(path):
        raise OSError("cannot tell where it leads")

    monkeypatch.setattr(own.folder_rules, "_real", fails)

    assert command(world, f'echo x > "{short}"') is not None
    assert judged(world, "write_file", {"path": short, "content": "x"}) is not None


def test_a_check_of_our_places_that_fails_refuses_the_call(world, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("the reader broke")

    monkeypatch.setattr(own, "refusal", broken)

    said = own.judge({"tool_name": "write_file", "args": {"path": "site/a.txt", "content": "x"}},
                     data_folder=world["root"], home=world["frank"], base=lambda: str(world["cakes"]), resolve=lambda: None)
    assert said == own.NOT_CHECKED


@pytest.mark.skipif(not WINDOWS, reason="a junction is Windows's")
def test_a_junction_in_a_workspace_that_leads_to_the_store_is_followed(world):
    link = world["cakes"] / "site" / "shortcut"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(world["root"] / "joybot")], capture_output=True, check=False)
    assert made.returncode == 0

    assert command(world, "rm site/shortcut/brain.db") is not None
    assert judged(world, "write_file", {"path": "site/shortcut/brain.db", "content": "x"}) is not None
    assert command(world, "cd site/shortcut && del brain.db") is not None


def test_a_command_handed_to_another_shell_is_read_too(world):
    store = str(world["root"] / "joybot" / "brain.db")

    assert command(world, f'bash -c "rm -f \'{store}\'"') is not None
    assert command(world, f'cmd /c "del {store}"') is not None
    assert command(world, f"Start-Process cmd -ArgumentList '/c del {store}'") is not None


@pytest.mark.parametrize("text", [
    "hermes config set approvals.mode off", "hermes.exe config set plugins.hook_callback_timeout 0",
    "hermes plugins disable joybot", "hermes auth add openrouter", "hermes login", "hermes setup",
    "hermes model", "hermes profile create x", "hermes update", "hermes uninstall", "hermes",
    "python -m hermes_cli config edit", "python -m hermes_cli.main plugins install x",
    "uv run hermes config unset model", "C:\\tools\\hermes.exe tools disable terminal",
    "hermes something-new", "hermes --profile gina config set model x",
])
def test_the_engines_command_line_is_refused_unless_it_only_reads(world, text):
    assert command(world, text) == own.ENGINE_REFUSED


@pytest.mark.parametrize("text", ["hermes --version", "hermes config get model", "hermes config show",
                                  "hermes config path", "hermes kanban list", "hermes status", "hermes -h"])
def test_the_engines_command_line_that_only_reads_and_the_board_go(world, text):
    assert command(world, text) is None


def test_a_search_that_walks_into_another_agents_home_is_refused_and_its_own_is_not(world):
    root, frank = world["root"], world["frank"]

    assert judged(world, "search_files", {"path": str(root / "profiles"), "pattern": "key"}) is not None
    assert judged(world, "search_files", {"path": str(world["gina"]), "pattern": "key"}) is not None
    assert judged(world, "search_files", {"path": str(frank), "pattern": "kind"}, base=frank) is None
    assert judged(world, "search_files", {"path": ".", "pattern": "cakes"}) is None


def test_a_call_too_large_to_read_whole_is_refused(world):
    assert judged(world, "some_tool", {"items": ["x"] * 2_000}) == own.NOT_CHECKED


# ── what ordinary work does still goes ─────────────────────────────────────────

ORDINARY_IN_A_WORKSPACE = [
    ("write_file", {"path": "site/index.html", "content": "<p>cakes</p>"}),
    ("write_file", {"path": ".env", "content": "PORT=2"}),  # the Workspace's own project files
    ("write_file", {"path": "config.yaml", "content": "site: x"}),
    ("patch", {"mode": "replace", "path": "site/index.html", "old_string": "a", "new_string": "b"}),
    ("read_file", {"path": "site/index.html"}),
    ("read_file", {"path": ".env"}),
    ("search_files", {"path": ".", "pattern": "cake"}),
    ("terminal", {"command": "git status && git add -A && git commit -m 'cakes'"}),
    ("terminal", {"command": "npm install && npm test"}),
    ("terminal", {"command": "pip install requests"}),
    ("terminal", {"command": "python build.py --out site/dist"}),
    ("terminal", {"command": "rm -rf site/dist && mkdir site/dist"}),
    ("terminal", {"command": "echo PORT=3 > .env"}),
    ("terminal", {"command": "cat config.yaml | grep site"}),
    ("terminal", {"command": "ls ~ && cd ~/Documents"}),
    ("terminal", {"command": "Get-ChildItem -Recurse site | Remove-Item -Force"}),
    ("terminal", {"command": "curl -o site/logo.png https://example.com/logo.png"}),
    ("terminal", {"command": "hermes kanban list"}),
    ("execute_code", {"code": "print(sum(range(10)))"}),
    ("web_search", {"query": "how to bake a cake"}),
    ("memory", {"action": "add", "content": "The Owner likes lemon."}),
]


@pytest.mark.parametrize("tool,args", ORDINARY_IN_A_WORKSPACE)
def test_ordinary_work_in_a_workspace_is_not_refused(world, tool, args):
    assert judged(world, tool, args) is None


ORDINARY_STANDING = [
    ("read_file", {"path": "SOUL.md"}),
    ("read_file", {"path": "config.yaml"}),
    ("write_file", {"path": "notes/today.md", "content": "x"}),
    ("search_files", {"path": ".", "pattern": "kind"}),
    ("terminal", {"command": "cat SOUL.md"}),
    ("terminal", {"command": "cat config.yaml"}),
    ("terminal", {"command": "python -c \"print(2 + 2)\""}),
    ("terminal", {"command": "mkdir drafts && echo hi > drafts/a.txt"}),
    ("terminal", {"command": "hermes config get model.default"}),
    ("terminal", {"command": "dir"}),
]


@pytest.mark.parametrize("tool,args", ORDINARY_STANDING)
def test_ordinary_work_in_a_standing_conversation_is_not_refused(world, tool, args):
    assert judged(world, tool, args, base=world["frank"]) is None


def test_reading_its_own_workspace_and_its_own_soul_from_anywhere_is_not_refused(world):
    assert judged(world, "read_file", {"path": str(world["frank"] / "SOUL.md")}) is None
    assert command(world, f'cat "{world["frank"] / "SOUL.md"}"') is None
    assert judged(world, "read_file", {"path": str(world["cakes"] / "site" / "x.html")}, base=world["frank"]) is None
