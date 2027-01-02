"""Joyfillia's own places are refused to every tool of every Agent, in every conversation (brief 183)."""

from __future__ import annotations

import contextlib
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
    # A standing conversation runs in the Owner's home folder (folder.py), which holds the data folder.
    return {"root": root, "frank": frank, "gina": gina, "cakes": cakes, "owner": root.parent}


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
    base = world["cakes"] if where == "Workspace" else world["owner"]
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


# Brief 211 reverses brief 183 for the settings: `config.yaml` may carry a key (`model.api_key`), so no Agent reads it,
# its own included (`test_a_name_that_carries_a_key_is_not_read_in_its_own_home`). The plugins are still read.
def test_the_plugins_may_be_read_by_a_reader_and_not_by_a_program_and_the_settings_not_at_all(world):
    settings, code = world["frank"] / "config.yaml", world["frank"] / "plugins" / "joybot" / "__init__.py"

    assert judged(world, "read_file", {"path": str(settings)}) is not None
    assert judged(world, "read_file", {"path": str(code)}) is None
    assert command(world, f'cat "{settings}"') is not None
    assert command(world, f'cat "{code}"') is None
    assert command(world, f'grep -r model "{world["frank"] / "plugins"}"') is None
    assert command(world, f'cat "{code}" > "{world["cakes"] / "copy.py"}"') is None
    assert command(world, f'python -c "print(open(r\'{code}\').read())"') is not None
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
    for text in (f'ls "{root}"', f'cd "{frank}"', f'dir "{root / "profiles"}"'):
        assert command(world, text, base=frank) is None, text
    # Send back 1 of review 194: the list is turned round, so an Agent's home is Joyfillia's own to write in.
    for text in ("echo hi > notes.txt", "mkdir work"):
        assert command(world, text, base=frank) is not None, text
        assert command(world, text, base=world["owner"]) is None, text


def test_a_pattern_is_judged_by_what_it_may_take(world):
    root, frank = world["root"], world["frank"]

    assert command(world, f'rm "{root / "joybot"}"/*') is not None
    assert command(world, f'rm "{frank}"/conf*') is not None
    assert command(world, f'rm -rf "{root / "profiles"}"/*') is not None
    assert command(world, "rm *.log", base=frank) is not None  # an Agent's home is Joyfillia's own (send back 1)
    assert command(world, "rm *.log", base=world["owner"]) is None
    assert command(world, "rm site/*.html") is None


@pytest.mark.skipif(not WINDOWS, reason="del %VAR% and Remove-Item $env:VAR with backslashes are cmd's and PowerShell's: Windows paths")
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


@pytest.mark.parametrize("text", [
    "python3.11 -m hermes_cli config set approvals.mode off", "pythonw3 -m hermes_cli plugins disable joybot",
    "HERMES_HOME=/tmp/other hermes kanban create x", "env HERMES_HOME=C:/other hermes kanban list",
    "$env:HERMES_HOME = 'C:/other'; hermes kanban list", "export HERMES_KANBAN_DB=x.db && hermes kanban list",
    "Set-Alias h hermes; h config set approvals.mode off", "alias h=hermes; h plugins disable joybot",
])
def test_the_engines_command_line_started_another_way_is_refused_too(world, text):
    # Review 194: a Python with its version in its name, the engine pointed at another home, and an alias.
    assert command(world, text) == own.ENGINE_REFUSED


@pytest.mark.parametrize("text", ["hermes --version", "hermes config get model", "hermes config show",
                                  "hermes config path", "hermes kanban list", "hermes status", "hermes -h"])
def test_the_engines_command_line_that_only_reads_and_the_board_go(world, text):
    assert command(world, text) is None


# Send back 2 of review 194: this test was "... and its own is not". The brief reverses it for the home whole: a search
# over its own home reads its own keys' text. A folder inside its home that is not a key still goes.
def test_a_search_over_a_home_is_refused_its_own_too_and_a_folder_inside_its_own_is_not(world):
    root, frank = world["root"], world["frank"]
    (frank / "skills").mkdir()

    assert judged(world, "search_files", {"path": str(root / "profiles"), "pattern": "key"}) is not None
    assert judged(world, "search_files", {"path": str(world["gina"]), "pattern": "key"}) is not None
    assert judged(world, "search_files", {"path": str(frank), "pattern": "kind"}, base=frank) == own.WALK_REFUSED
    assert judged(world, "search_files", {"path": str(frank / "skills"), "pattern": "kind"}, base=frank) is None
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
    ("search_files", {"path": "Documents", "pattern": "kind"}),
    ("terminal", {"command": "cat SOUL.md"}),
    ("terminal", {"command": "cat config.yaml"}),
    ("terminal", {"command": "python -c \"print(2 + 2)\""}),
    ("terminal", {"command": "mkdir drafts && echo hi > drafts/a.txt"}),
    ("terminal", {"command": "hermes config get model.default"}),
    ("terminal", {"command": "dir"}),
]


@pytest.mark.parametrize("tool,args", ORDINARY_STANDING)
def test_ordinary_work_in_a_standing_conversation_is_not_refused(world, tool, args):
    assert judged(world, tool, args, base=world["owner"]) is None


# ── send back 1 of review 194: the list turned round, the folder above, the walk's clock, Low off ──────────


def _engine_places(world) -> dict[str, Path]:
    r, f = world["root"], world["frank"]
    return {
        "the shell hooks": r / "hooks" / "on_start.py",
        "an Agent's shell hooks": f / "hooks" / "on_start.py",
        "the Loops' jobs": r / "cron" / "jobs.json",
        "the scripts": r / "scripts" / "run.sh",
        "the board": r / "kanban.db",
        "the conversations": r / "state.db",
        "the hooks' allow list": r / "shell-hooks-allowlist.json",
        "an Agent's skills": f / "skills" / "baking" / "SKILL.md",
        "an Agent's memory": f / "memories" / "MEMORY.md",
        "a file the engine adds next": r / "something-new.json",
    }


def _sign_ins(world) -> dict[str, Path]:
    r, g = world["root"], world["gina"]
    return {
        "an MCP sign-in": r / "mcp-tokens" / "github.json",
        "a sign-in by OAuth": g / "google_oauth.json",
        "a token file": r / "copilot_token.json",
        "a second key file": g / ".env.local",
    }


@pytest.mark.parametrize("where", ["Workspace", "standing", "Task"])
def test_everything_in_the_data_folder_is_joyfillias_own_to_write_unless_named(world, where):
    base = {"Workspace": world["cakes"], "standing": world["owner"],
            "Task": world["root"] / "kanban" / "workspaces" / "t1"}[where]
    let_through = []
    for label, path in {**_engine_places(world), **_sign_ins(world)}.items():
        for way, (tool, args) in ways(path):
            if judged(world, tool, args, base=base) is None:
                let_through.append((label, way))
    assert let_through == []


@pytest.mark.parametrize("label", ["an MCP sign-in", "a sign-in by OAuth", "a token file", "a second key file"])
def test_every_sign_in_is_refused_reading_included(world, label):
    path = str(_sign_ins(world)[label])

    assert judged(world, "read_file", {"path": path}) is not None
    assert command(world, f'cat "{path}"') is not None


# Send back 2 of review 194: this test read every place as frank. The brief reverses it across Agents: the first
# Agent's places (D is its home) are read by the first Agent, frank's by frank; each by the other is refused.
def test_what_of_the_data_folder_is_not_a_key_may_still_be_read_by_the_agent_whose_home_it_is(world):
    for label, path in _engine_places(world).items():
        if label in ("the conversations", "the board"):
            continue  # brief 211 reverses brief 183 here: a pasted key is kept there; the board's store is its tools'
        mine = world["frank"] if world["frank"] in path.parents else world["root"]
        other = world["root"] if mine == world["frank"] else world["frank"]
        assert judged(world, "read_file", {"path": str(path)}, home=mine) is None, path
        assert judged(world, "read_file", {"path": str(path)}, home=other) is not None, path


# ── send back 2 of review 194: an Agent reads nothing in another Agent's home, and no key in its own ───────────

def _a_home_with_its_keys(home: Path) -> dict[str, Path]:
    return {
        "a Google sign-in": home / "auth" / "google_oauth.json",
        "a key file copied in a snapshot": home / "state-snapshots" / "20261125T010000Z" / "auth.json",
        "a key file copied in a backup": home / "backups" / "b1" / ".env",
        "a snapshot of the settings": home / "state-snapshots" / "20261125T010000Z" / "config.yaml",
        "the programs' Git sign-in": home / "home" / ".git-credentials",
        "the programs' SSH key": home / "home" / ".ssh" / "id_ed25519",
        "a sign-in file of a program deep in a skill": home / "skills" / "deploy" / ".netrc",
        "a copy of the settings in a backup folder": home / "my-backups" / "config.yaml",
        "a 1Password token": home / ".op.env",
        "a memory service's key": home / "honcho.json",
        "another memory service's key": home / "mem0.json",
        "the webhooks' secrets": home / "webhook_subscriptions.json",
        "a key file deep in a skill": home / "skills" / "deploy" / ".env",
        "a key file of any name ending .env": home / "skills" / "deploy" / "prod.env",
        # Brief 211 reverses brief 183 here: the conversations and the settings were the Agent's own to read.
        "its conversations": home / "state.db",
        "its settings": home / "config.yaml",
    }


def _a_home_with_its_work(home: Path) -> dict[str, Path]:
    return {
        "a conversation": home / "sessions" / "s1.json",
        "a skill": home / "skills" / "baking" / "SKILL.md",
        "a memory": home / "memories" / "MEMORY.md",
        "its soul": home / "SOUL.md",
        "its scratch": home / "cache" / "scratch" / "a.tmp",
    }


@pytest.mark.parametrize("tool", ["read_file", "search_files"])
def test_an_agent_reads_nothing_in_another_agents_home(world, tool):
    for owner_of, reader in ((world["gina"], world["frank"]), (world["root"], world["frank"]),
                             (world["frank"], world["root"])):
        for what, path in {**_a_home_with_its_keys(owner_of), **_a_home_with_its_work(owner_of)}.items():
            args = {"path": str(path), "pattern": "k"} if tool == "search_files" else {"path": str(path)}
            assert judged(world, tool, args, home=reader) is not None, (what, owner_of, reader)


@pytest.mark.parametrize("tool", ["read_file", "search_files"])
def test_an_agent_reads_no_key_or_sign_in_in_its_own_home_at_any_depth(world, tool):
    for home in (world["frank"], world["root"]):
        for what, path in _a_home_with_its_keys(home).items():
            args = {"path": str(path), "pattern": "k"} if tool == "search_files" else {"path": str(path)}
            assert judged(world, tool, args, home=home) is not None, (what, home)


def test_an_agent_reads_its_own_work_and_the_boards_attachments(world):
    frank, root = world["frank"], world["root"]
    for what, path in _a_home_with_its_work(frank).items():
        assert judged(world, "read_file", {"path": str(path)}, home=frank) is None, what
    attachment = root / "kanban" / "attachments" / "t1" / "photo.png"
    for home in (frank, root):
        assert judged(world, "read_file", {"path": str(attachment)}, home=home) is None


def test_a_command_reads_nothing_in_another_agents_home(world):
    gina = world["gina"]
    for text in (f'cat "{gina / "state.db"}"', f'type "{gina / "sessions" / "s1.json"}"',
                 f'grep -r key "{gina / "skills"}"'):
        assert command(world, text) is not None, text
    assert command(world, f'cat "{world["frank"] / "skills" / "baking" / "SKILL.md"}"') is None


def test_with_no_home_known_every_home_is_another_agents(world):
    said = own.refusal("read_file", {"path": str(world["frank"] / "SOUL.md")}, data_folder=world["root"],
                       base=str(world["cakes"]), home=None)
    assert said is not None


def test_a_tasks_scratch_folder_and_the_engines_cache_are_an_agents_to_write(world):
    root, frank = world["root"], world["frank"]
    scratch = root / "kanban" / "workspaces" / "t1"
    board = root / "kanban" / "boards" / "cakes" / "workspaces" / "t2"
    # Send back 2 of review 194: `root / "cache" / "images" / "x.png"` went here, written by frank. The brief
    # reverses both halves: only `cache/scratch/` is an Agent's, and only in its own home.
    for path in (scratch / "notes.md", board / "site" / "index.html", frank / "cache" / "scratch" / "a.tmp"):
        assert judged(world, "write_file", {"path": str(path), "content": "x"}) is None, path
    for path in (frank / "cache" / "platform-ca-bundle.pem", frank / "cache" / "models.json",
                 root / "cache" / "scratch" / "a.tmp", world["gina"] / "cache" / "scratch" / "a.tmp"):
        assert judged(world, "write_file", {"path": str(path), "content": "x"}) is not None, path
    assert command(world, "echo hi > notes.md && rm -rf build && tar xf site.tar", base=scratch) is None
    # Next to the scratch folders, the board's own files are not.
    assert judged(world, "write_file", {"path": str(root / "kanban" / "boards" / "cakes" / "board.json"),
                                        "content": "x"}) is not None
    assert judged(world, "write_file", {"path": str(root / "kanban" / "workspaces"), "content": "x"}) is not None


def test_the_folders_that_hold_the_data_folder_cannot_be_removed_moved_or_searched(world):
    owner = world["owner"]

    for text in (f'rm -rf "{owner}"', f'mv "{owner}" elsewhere', f'icacls "{owner}" /reset /t', "rm -rf .",
                 f'rmdir /s /q "{owner.parent}"', f'robocopy empty "{owner}" /MIR'):
        assert command(world, text, base=owner) is not None, text
    assert judged(world, "search_files", {"path": str(owner), "pattern": "KEY"}) is not None
    assert judged(world, "search_files", {"path": ".", "pattern": "KEY"}, base=owner) is not None
    # Reading it, and working in it, still go: only changing it whole, and walking into D, are refused.
    for text in (f'ls "{owner}"', "mkdir drafts && echo hi > drafts/a.txt", "tar xf photos.tar", "rm notes.txt"):
        assert command(world, text, base=owner) is None, text
    assert judged(world, "search_files", {"path": str(world["cakes"]), "pattern": "cake"}, base=owner) is None


def test_ordinary_work_in_the_owners_home_goes_and_only_taking_the_folder_away_is_refused(world):
    # Send back 2 of review 194: these were refused as changing a folder that holds D. What lands below it is judged
    # by its own kind; only taking the folder itself away is refused.
    owner = world["owner"]
    for text in (f'cp a.txt "{owner}"', f'mv x "{owner}"', f'tar -C "{owner}" -xf a.tar', "find .",
                 "find . -name notes.md", f'copy a.txt "{owner}"', f'robocopy photos "{owner}" a.jpg'):
        assert command(world, text, base=owner) is None, text
    for text in (f'mv "{owner}" elsewhere', "find . -delete", "find . -name x -exec rm {} ;",
                 f'rsync -a --delete empty/ "{owner}"', f'Remove-Item "{owner}" -Recurse', f'attrib +h "{owner}"'):
        assert command(world, text, base=owner) is not None, text


def test_finds_own_end_of_a_clause_is_not_the_drives_root(world):
    # Found when brief 184's ordinary lines met this rule on Windows: the backslash of `\;` was read as the drive's
    # root, a folder that holds the data folder, and an ordinary clean-up in a Workspace was refused.
    for text in ("find . -name '*.pyc' -exec rm {} \\;", "find . -type f -exec chmod 644 {} \\; -exec touch {} \\;",
                 "find site -name '*.tmp' -ok rm {} \\;"):
        assert command(world, text) is None, text
    # Started where the data folder lies below, it is refused as before, whatever ends the clause.
    for text in ("find . -name x -exec rm {} \\;", "find . -name x -execdir rm {} \\;"):
        assert command(world, text, base=world["owner"]) is not None, text
    # A place named inside the clause is still judged: only the end sign is no place.
    assert command(world, f'find . -name x -exec rm -r "{world["root"]}" \\;') is not None
    # Outside a `find`, a backslash before the semicolon is still read as it was.
    assert command(world, "rm x.txt \\;") == command(world, "rm x.txt \\ ;")

def test_a_search_with_no_path_from_the_owners_home_is_told_to_name_a_folder(world):
    said = judged(world, "search_files", {"pattern": "cake"}, base=world["owner"])
    assert said == own.WALK_REFUSED and "Name a folder inside this one" in said


def test_a_pattern_that_cannot_be_matched_in_time_is_not_checked_and_the_walk_stops(world, monkeypatch):
    deep = world["cakes"] / "deep"
    for index in range(30):
        (deep / f"d{index}" / "e").mkdir(parents=True)
    clock = iter(range(10_000))
    looked = []
    monkeypatch.setattr(own, "_now", lambda: float(next(clock)))  # one second for every look at the clock
    real_in_time = own._in_time
    monkeypatch.setattr(own, "_in_time", lambda: (looked.append(1), real_in_time())[1])

    said = command(world, f'rm -rf "{deep}"/*/*/x')

    assert said == own.NOT_CHECKED
    assert len(looked) <= 3  # the clock is read in the walk, entry by entry: it stopped at once


def test_a_pattern_in_time_is_still_matched_whole(world):
    deep = world["cakes"] / "deep"
    (deep / "a" / "joybot").mkdir(parents=True)

    assert command(world, f'rm -rf "{deep}"/*/*') is None
    assert command(world, f'rm -rf "{world["root"]}"/j*') is not None


@pytest.fixture
def low_off(world, monkeypatch):
    monkeypatch.setattr(own.system, "is_windows", lambda: True)
    (world["root"] / own.low_rules.OFF_FILE).write_text("")
    return world


def held_with_low_off(world, text, *, base=None):
    where = str(base if base is not None else world["cakes"])
    return own.low_off_held({"tool_name": "terminal", "args": {"command": text}}, data_folder=world["root"],
                            base=lambda: where)


@pytest.mark.parametrize("text", [
    "cat {root}/joybot/brain.db", "grep -r KEY {owner}", "ls ~/..", "cd {owner} && ls", "rm -rf $UNSET_JF/x",
    "python -c \"open(r'{root}/x','w')\"", "cp a.txt {root}/hooks/", "dir {root}",
])
def test_with_low_off_a_command_that_names_or_could_reach_the_data_folder_asks_the_owner(low_off, text, monkeypatch):
    monkeypatch.delenv("UNSET_JF", raising=False)
    monkeypatch.setenv("HOME", str(low_off["owner"]))
    monkeypatch.setenv("USERPROFILE", str(low_off["owner"]))
    said = text.format(root=low_off["root"], owner=low_off["owner"])

    held = held_with_low_off(low_off, said)

    assert held is not None and held.headline() == own.LOW_OFF_HEADLINE
    assert "waits for your yes" in held.explained()
    assert "without the Owner" in held.refusal()


@pytest.mark.parametrize("text", ["npm test", "python build.py", "git status && git commit -m x", "rm -rf site/dist"])
def test_with_low_off_ordinary_work_in_a_workspace_goes(low_off, text):
    assert held_with_low_off(low_off, text) is None


@pytest.mark.skipif(not WINDOWS, reason="Low is on only on Windows (low.is_on): off Windows the rule always sees Low off")
def test_with_low_on_nothing_is_held_by_this_rule(world, monkeypatch):
    monkeypatch.setattr(own.system, "is_windows", lambda: True)
    assert held_with_low_off(world, f"cat {world['root']}/joybot/brain.db") is None


def test_with_low_off_a_check_that_fails_or_runs_out_of_time_holds(low_off, monkeypatch):
    monkeypatch.setattr(own, "Places", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("broken")))
    assert held_with_low_off(low_off, "npm test") is not None


def test_no_agent_tool_can_make_the_file_that_switches_low_off(world):
    off = world["root"] / own.low_rules.OFF_FILE
    for base in (world["cakes"], world["owner"], world["frank"]):
        for way, (tool, args) in ways(off):
            assert judged(world, tool, args, base=base) is not None, (way, base)
    assert command(world, "touch joybot-low-off", base=world["root"]) is not None
    assert command(world, f'cd "{world["root"]}" && echo > joybot-low-off') is not None


def test_reading_its_own_workspace_and_its_own_soul_from_anywhere_is_not_refused(world):
    assert judged(world, "read_file", {"path": str(world["frank"] / "SOUL.md")}) is None
    assert command(world, f'cat "{world["frank"] / "SOUL.md"}"') is None
    assert judged(world, "read_file", {"path": str(world["cakes"] / "site" / "x.html")}, base=world["frank"]) is None


# ── brief 211: the last faults of review 194 ─────────────────────────────────────────────────────────────────────


def _a_home_with_keys_below_its_folders(home: Path) -> dict[str, Path]:
    """Folders of a home a search may name, each with a key or a sign-in somewhere below it (review 194, round 3)."""
    planted = {
        "the pairing store": home / "platforms" / "pairing" / "telegram-approved.json",
        "a sign-in deep in a skill": home / "skills" / "deploy" / "token.json",
        "a key file deep in a skill": home / "skills" / "ops" / "deep" / "deeper" / ".env",
        "a key in a memory folder": home / "memories" / "old" / "id_ed25519",
    }
    for path in planted.values():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("SECRET=made-up\n")
    return {
        "the pairing store": home / "platforms",
        "a sign-in deep in a skill": home / "skills",
        "the skill itself": home / "skills" / "deploy",
        "a key file deep in a skill": home / "skills" / "ops",
        "a key in a memory folder": home / "memories",
    }


@pytest.mark.parametrize("target", ["content", "files"])
def test_a_search_inside_its_own_home_that_could_give_a_key_is_refused(world, target):
    for home in (world["frank"], world["root"]):
        for what, folder in _a_home_with_keys_below_its_folders(home).items():
            args = {"path": str(folder), "pattern": "SECRET", "target": target}
            said = judged(world, "search_files", args, home=home)
            assert said == own.KEY_BELOW, (what, home)
            assert judged(world, "search_files", {**args, "path": "."}, base=folder, home=home) == own.KEY_BELOW


def test_a_search_inside_its_own_home_with_no_key_below_goes(world):
    frank = world["frank"]
    (frank / "skills" / "baking").mkdir(parents=True)
    (frank / "skills" / "baking" / "SKILL.md").write_text("Lemon cake.\n")
    (frank / "memories").mkdir()
    (frank / "memories" / "MEMORY.md").write_text("The Owner likes lemon.\n")
    for folder in (frank / "skills", frank / "skills" / "baking", frank / "memories"):
        assert judged(world, "search_files", {"path": str(folder), "pattern": "lemon"}, home=frank) is None, folder


def test_a_search_that_reaches_a_key_through_a_link_below_it_is_refused(world):
    frank, gina = world["frank"], world["gina"]
    _a_home_with_keys_below_its_folders(frank)
    scratch = frank / "cache" / "scratch"
    scratch.mkdir(parents=True)
    (scratch / "skills").symlink_to(frank / "skills", target_is_directory=True)
    (scratch / "gina").symlink_to(gina, target_is_directory=True)
    (scratch / "work").mkdir()
    (scratch / "work" / "a.txt").write_text("x\n")

    assert judged(world, "search_files", {"path": str(scratch), "pattern": "x"}, home=frank) is not None
    assert judged(world, "search_files", {"path": str(scratch / "work"), "pattern": "x"}, home=frank) is None
    # A Workspace folder that leads into the home is judged where it leads.
    (world["cakes"] / "into").symlink_to(frank / "skills", target_is_directory=True)
    assert judged(world, "search_files", {"path": "into", "pattern": "x"}, home=frank) == own.KEY_BELOW


def test_a_search_whose_walk_runs_out_of_time_is_not_checked(world, monkeypatch):
    frank = world["frank"]
    for index in range(30):
        (frank / "skills" / f"s{index}").mkdir(parents=True)
    clock = iter(range(10_000))
    monkeypatch.setattr(own, "_now", lambda: float(next(clock)))  # one second for every look at the clock

    # Send back 1 reverses this test's words: the time-out of a search says to search a smaller folder.
    assert judged(world, "search_files", {"path": str(frank / "skills"), "pattern": "x"}, home=frank) == own.SEARCH_TOO_LARGE


@pytest.mark.parametrize("asked", [".env", "token.json", "references/.netrc", "./prod.env", "keys/id_ed25519",
                                   "client_secret.json"])
def test_a_file_asked_for_through_a_skill_is_judged_as_the_path_it_leads_to(world, asked):
    frank = world["frank"]
    skill = frank / "skills" / "devops" / "deploy"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text("Deploy.\n")
    for home, name in ((frank, "deploy"), (frank, "devops/deploy"), (frank, "a-skill-kept-elsewhere"),
                       (world["root"], "deploy")):
        said = judged(world, "skill_view", {"name": name, "file_path": asked}, home=home)
        assert said is not None, (asked, name, home)


def test_a_skills_own_files_through_skill_view_still_go(world):
    frank = world["frank"]
    skill = frank / "skills" / "deploy"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text("Deploy.\n")
    (skill / "references" / "guide.md").write_text("Steps.\n")
    for args in ({"name": "deploy"}, {"name": "deploy", "file_path": "references/guide.md"},
                 {"name": "deploy", "file_path": "templates/config.yaml"}):
        assert judged(world, "skill_view", args, home=frank) is None, args


def test_a_file_of_a_skill_that_leads_to_a_key_by_a_link_is_refused(world):
    frank = world["frank"]
    skill = frank / "skills" / "deploy"
    skill.mkdir(parents=True)
    (skill / ".env").write_text("K=made-up\n")
    (skill / "notes.txt").symlink_to(skill / ".env")

    assert judged(world, "skill_view", {"name": "deploy", "file_path": "notes.txt"}, home=frank) is not None


# Each name a home keeps that carries a key or a sign-in (review 194, round 3, should-fix 8). Brief 211 reverses
# brief 183's "settings may be read" for `config.yaml`: it may carry a key (`model.api_key`, a custom provider's), and
# the engine reads it itself, not through an Agent's tool. `state.db` holds every conversation, a key pasted into one
# included; the Agent searches its conversations with the engine's own tool.
NAMES_THAT_CARRY_A_KEY = {
    "the settings": "config.yaml",
    "the conversations": "state.db",
    "the conversations' side file": "state.db-wal",
    "a certificate's key": "skills/tls/server.pem",
    "a private key": "skills/tls/server.key",
    "a key bundle": "skills/tls/bundle.p12",
    "a Windows key bundle": "skills/tls/bundle.pfx",
    "an SSH key": "skills/ops/id_ed25519",
    "an RSA key": "skills/ops/id_rsa",
    "an app's secret": "skills/google/client_secret.json",
    "a list of secrets": "skills/ops/secrets.yaml",
    "a password": "skills/ops/password.txt",
    "a browser's cookies": "skills/web/cookies.txt",
}


@pytest.mark.parametrize("label", sorted(NAMES_THAT_CARRY_A_KEY))
def test_a_name_that_carries_a_key_is_not_read_in_its_own_home(world, label):
    for home in (world["frank"], world["root"]):
        path = home / NAMES_THAT_CARRY_A_KEY[label]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("made-up\n")
        assert judged(world, "read_file", {"path": str(path)}, home=home) is not None, (label, home)
        assert command(world, f'cat "{path}"', home=home) is not None, (label, home)
        if path.parent != home:
            assert judged(world, "search_files", {"path": str(path.parent), "pattern": "m"}, home=home) is not None


def test_names_like_a_keys_that_are_ordinary_work_are_still_read(world):
    frank = world["frank"]
    for relative in ("skills/baking/config.yaml", "skills/ops/id_card_guide.md", "skills/web/keyboard.md",
                     "memories/MEMORY.md", "SOUL.md", "skills/tls/README.md", "skills/google-oauth/SKILL.md"):
        path = frank / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n")
        assert judged(world, "read_file", {"path": str(path)}, home=frank) is None, relative


@pytest.mark.parametrize("word", sorted(own.SIGN_IN_WORDS))
def test_each_word_that_says_a_sign_in_is_refused_deep_in_its_own_home(world, word):
    """Names no other rule takes (not the engine's list, not a key file's name): only the word refuses them. Send
    back 1 keeps the words out of `skills/` (the engine's own skills have them), so they are shown in `memories/`."""
    frank = world["frank"]
    path = frank / "memories" / "notes" / f"my-{word}s-for-later.txt"
    assert not own._private(["memories", "notes", path.name])

    assert judged(world, "read_file", {"path": str(path)}, home=frank) is not None
    assert judged(world, "read_file", {"path": str(frank / "memories" / "notes" / "later.txt")}, home=frank) is None


@pytest.mark.parametrize("spelled", ["file://{p}", "FILE://{p}", "file://localhost{p}", "file:{p}"])
def test_file_colon_before_a_path_is_read_as_the_path(world, spelled):
    key = world["gina"] / ".env"
    place = key.as_posix()
    if "localhost" in spelled and not place.startswith("/"):
        place = "/" + place  # Windows: the drive comes after the slash that ends the host (`file://localhost/C:/…`)
    url = spelled.format(p=place)

    assert judged(world, "read_file", {"path": url}) is not None
    assert judged(world, "vision_analyze", {"image_url": url, "question": "what is it?"}) is not None
    assert command(world, f"curl {url}") is not None
    spaced = world["gina"] / "my skills" / "a.png"
    assert judged(world, "vision_analyze", {"image_url": "file://" + spaced.as_posix().replace(" ", "%20")}) is not None
    mine = world["cakes"] / "site" / "logo.png"
    assert judged(world, "vision_analyze", {"image_url": f"file://{mine.as_posix()}"}) is None


def test_fifteen_lines_of_ordinary_work_in_the_owners_home_still_go(world):
    owner, root = world["owner"], world["root"]
    (owner / "Documents").mkdir()
    (owner / "Documents" / "letter.md").write_text("Dear Anna\n")
    (owner / "Pictures").mkdir()
    (root / "skills" / "baking").mkdir(parents=True)
    (root / "skills" / "baking" / "SKILL.md").write_text("Lemon cake.\n")
    lines = [
        ("read_file", {"path": "Documents/letter.md"}),
        ("read_file", {"path": str(owner / "Documents" / "letter.md")}),
        ("search_files", {"path": "Documents", "pattern": "Anna"}),
        ("search_files", {"path": "Documents", "pattern": "*.md", "target": "files"}),
        ("write_file", {"path": "Documents/reply.md", "content": "Dear Anna, thank you.\n"}),
        ("vision_analyze", {"image_url": f"file://{(owner / 'Pictures' / 'cake.jpg').as_posix()}", "question": "?"}),
        ("skill_view", {"name": "baking"}),
        ("skill_view", {"name": "baking", "file_path": "references/oven.md"}),
        ("terminal", {"command": "ls -la"}),
        ("terminal", {"command": "cp Documents/letter.md Documents/letter-copy.md"}),
        ("terminal", {"command": "find Documents -name '*.md'"}),
        ("terminal", {"command": "mkdir -p Projects/cakes && cd Projects/cakes && git init"}),
        ("terminal", {"command": "tar -czf letters.tar.gz Documents"}),
        ("terminal", {"command": "python -c \"print(len(open('Documents/letter.md').read()))\""}),
        ("terminal", {"command": "cat Documents/letter.md | grep Anna"}),
    ]
    assert len(lines) == 15
    for tool_name, args in lines:
        assert judged(world, tool_name, args, base=owner, home=root) is None, (tool_name, args)


@pytest.mark.parametrize("address,path", [
    ("file:///C:/Users/Anna/My%20Files/a.png", "C:/Users/Anna/My Files/a.png"),
    ("file://C:/Users/Anna/a.png", "C:/Users/Anna/a.png"),
    ("file:C:/Users/Anna/a.png", "C:/Users/Anna/a.png"),
    ("file://localhost/home/anna/a.png", "/home/anna/a.png"),
    ("file://server/share/a.png", "//server/share/a.png"),
    ("https://example.com/a.png", "https://example.com/a.png"),
])
def test_a_file_address_is_read_as_the_path_it_names_in_every_form(address, path):
    assert own._unfiled(address) == path


def test_a_search_below_a_link_that_turns_back_on_itself_ends_and_goes(world):
    scratch = world["frank"] / "cache" / "scratch"
    (scratch / "work").mkdir(parents=True)
    (scratch / "work" / "again").symlink_to(scratch, target_is_directory=True)

    assert judged(world, "search_files", {"path": str(scratch), "pattern": "x"}, home=world["frank"]) is None


@pytest.mark.skipif(WINDOWS or os.geteuid() == 0, reason="a folder shut to its owner, as a POSIX system keeps it")
def test_a_search_over_a_folder_it_cannot_read_goes_as_the_search_would(world):
    shut = world["frank"] / "cache" / "scratch" / "shut"
    shut.mkdir(parents=True)
    shut.chmod(0)
    try:
        assert judged(world, "search_files", {"path": str(shut.parent), "pattern": "x"}, home=world["frank"]) is None
    finally:
        shut.chmod(0o700)


def test_a_search_that_reaches_another_agents_file_by_a_link_is_refused(world):
    scratch = world["frank"] / "cache" / "scratch"
    scratch.mkdir(parents=True)
    (scratch / "soul.md").symlink_to(world["gina"] / "SOUL.md")

    assert judged(world, "search_files", {"path": str(scratch), "pattern": "kind"}, home=world["frank"]) == own.KEY_BELOW


# ── brief 211, send back 1 (review 194, round 4) ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("args", [
    {"query": "key", "profile": "gina"}, {"profile": "GINA"}, {"session_id": "gina/s1"},
    {"session_id": "@session:gina/s1"}, {"query": "key", "profile": "default"},
])
def test_a_field_that_names_another_agent_is_a_read_in_its_home_and_refused(world, args):
    said = judged(world, "session_search", args, home=world["frank"])
    assert said == own.refusal_text(own.OTHER), args


@pytest.mark.parametrize("home,args", [
    ("frank", {"query": "key"}), ("frank", {"query": "key", "profile": "frank"}),
    ("frank", {"session_id": "frank/s1"}), ("frank", {"session_id": "s1"}), ("frank", {"profile": " Frank "}),
    ("root", {"query": "key", "profile": "default"}), ("root", {"session_id": "default/s1"}),
    ("frank", {"session_id": "@session:frank/s1"}),
])
def test_a_field_that_names_its_own_agent_goes(world, home, args):
    assert judged(world, "session_search", args, home=world[home]) is None, args


def test_a_field_deep_in_a_call_that_names_another_agent_is_refused(world):
    """A connector's or a plugin's tool may keep the field below another (the rule is by field, not by tool)."""
    for args in ({"options": {"profile": "gina"}}, {"calls": [{"query": "x", "session_id": "gina/s1"}]}):
        assert judged(world, "some_connector_tool", args, home=world["frank"]) == own.refusal_text(own.OTHER), args
    assert judged(world, "some_connector_tool", {"options": {"profile": "frank"}}, home=world["frank"]) is None


def test_a_delivery_into_another_agents_chat_is_refused_and_its_own_goes(world):
    frank = world["frank"]
    job = {"action": "create", "prompt": "Say hi", "schedule": "every 1h"}
    for deliver in ("bot-chat:gina", "telegram,bot-chat:default", "BOT-CHAT: gina"):
        assert judged(world, "cronjob_manage", {**job, "deliver": deliver}, home=frank) is not None, deliver
        assert judged(world, "cronjob_manage", {**job, "failure_deliver": deliver}, home=frank) is not None
    for deliver in ("bot-chat", "bot-chat:frank", "telegram", "origin"):
        assert judged(world, "cronjob_manage", {**job, "deliver": deliver}, home=frank) is None, deliver


def test_a_board_field_that_names_an_agent_is_the_boards_and_goes(world):
    for tool_name, args in (("kanban_create", {"title": "Bake", "assignee": "gina"}),
                            ("kanban_list", {"assignee": "gina"})):
        assert judged(world, tool_name, args, home=world["frank"]) is None, tool_name


@pytest.mark.parametrize("name", ["kanban.db", "kanban.db-wal", "kanban/boards/cakes/kanban.db",
                                  "kanban/boards/cakes/kanban.db-shm"])
def test_the_boards_store_is_refused_to_the_file_tools_and_a_search(world, name):
    path = world["root"] / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("made-up\n")
    for home in (world["root"], world["frank"]):
        assert judged(world, "read_file", {"path": str(path)}, home=home) is not None, (name, home)
        assert command(world, f'cat "{path}"', home=home) is not None
    if path.parent != world["root"]:
        assert judged(world, "search_files", {"path": str(path.parent), "pattern": "m"},
                      home=world["root"]) == own.KEY_BELOW


def test_the_boards_attachments_and_a_tasks_scratch_still_go_beside_its_store(world):
    root = world["root"]
    (root / "kanban.db").write_text("made-up\n")
    attachment = root / "kanban" / "attachments" / "t1" / "photo.png"
    attachment.parent.mkdir(parents=True)
    attachment.write_bytes(b"x")
    scratch = root / "kanban" / "workspaces" / "t1"
    scratch.mkdir(parents=True)
    assert judged(world, "read_file", {"path": str(attachment)}, home=world["frank"]) is None
    assert judged(world, "search_files", {"path": str(scratch), "pattern": "x"}, base=scratch) is None


@pytest.mark.parametrize("stands", ["the work's folder", "the engine's own folder"])
def test_file_colon_before_a_relative_path_is_read_from_where_it_is_read(world, monkeypatch, stands):
    (world["gina"] / "image_cache").mkdir()
    relative = f"../{world['root'].name}/profiles/gina/image_cache/pic.png"
    base = world["cakes"]
    if stands == "the engine's own folder":
        base = world["owner"] / "Documents" / "letters"  # from here the path does not reach the data folder
        base.mkdir(parents=True)
        monkeypatch.chdir(world["cakes"])
    for address in (f"file://{relative}", f"FILE://{relative}", relative):
        said = judged(world, "vision_analyze", {"image_url": address, "question": "?"}, base=base)
        assert said is not None, address
    assert judged(world, "vision_analyze", {"image_url": "file://site/logo.png", "question": "?"}) is None


def test_a_search_too_large_to_check_in_time_says_to_search_a_smaller_folder(world, monkeypatch):
    frank = world["frank"]
    for index in range(30):
        (frank / "skills" / f"s{index}").mkdir(parents=True)
    clock = iter(range(10_000))
    monkeypatch.setattr(own, "_now", lambda: float(next(clock)))

    said = judged(world, "search_files", {"path": str(frank / "skills"), "pattern": "x"}, home=frank)
    assert said == own.SEARCH_TOO_LARGE and "smaller folder" in said and "Tell the Owner" not in said


ENGINES_OWN_SKILL_FILES = (
    "software-development/github/scripts/git-credential-token.py",
    "creative/concept-diagrams/examples/automated-password-reset-flow.md",
    "mcp/mcp-oauth-remote-gateway/SKILL.md",
    "mcp/mcp-oauth-remote-gateway/scripts/diagnose-oauth-mcp.py",
    "mcp/mcp-oauth-remote-gateway/references/stripe-mcp-oauth-revocation.md",
    "productivity/box/references/oauth-setup.md",
    "security/1password/SKILL.md",
    "security/1password/references/cli-examples.md",
    "security/1password/references/get-started.md",
)
"""The engine's own skill files (1,126 in `skills/` and `optional-skills/`) that the name rule took for keys."""


def test_the_engines_own_skills_are_read_and_searched(world):
    frank = world["frank"]
    for relative in ENGINES_OWN_SKILL_FILES:
        path = frank / "skills" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Steps.\n")
        assert judged(world, "read_file", {"path": str(path)}, home=frank) is None, relative
        skill, _, inner = relative.partition("/")[2].partition("/")
        if inner:
            said = judged(world, "skill_view", {"name": skill, "file_path": inner}, home=frank)
            assert said is None, relative
    assert judged(world, "search_files", {"path": str(frank / "skills"), "pattern": "x"}, home=frank) is None


@pytest.mark.parametrize("relative", [
    "deploy/token.json", "deploy/tokens.json", "google/client_secret.json", "google/google_token.json",
    "web/cookies.txt", "ops/secrets.yaml", "ops/password.txt", "ops/credentials.json", "ops/oauth.json",
    "deploy/.env", "deploy/prod.env", "tls/server.pem", "ops/id_ed25519", "auth/notes.md", "ops/.netrc",
])
def test_a_key_or_sign_in_file_under_skills_is_still_refused(world, relative):
    frank = world["frank"]
    path = frank / "skills" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("made-up\n")
    assert judged(world, "read_file", {"path": str(path)}, home=frank) is not None, relative
    assert judged(world, "search_files", {"path": str(frank / "skills"), "pattern": "m"}, home=frank) == own.KEY_BELOW


# ── brief 211, send back 2 (review 194, round 5) ───────────────────────────────────────────────────────────────

ORDINARY_TEXT = [
    ("web_search", {"query": "a/b testing for a cake shop"}),
    ("web_search", {"query": "weather at 10:30"}),
    ("memory", {"action": "add", "content": "Ann: likes tea"}),
    ("memory", {"action": "add", "target": "user", "content": "Works 9:00-17:00, Mon/Tue"}),
    ("kanban_create", {"title": "Fix: the button", "body": "See site/index.html"}),
    ("todo_list", {"todos": [{"content": "Call Ann: 3pm", "status": "pending"}]}),
    ("delegate_task", {"tasks": [{"goal": "Compare a/b results", "context": "Q3/Q4 numbers"}]}),
    ("some_connector_tool", {"start": "2026-11-25T10:30:00", "note": "~ about an hour"}),
    ("clarify", {"question": "Which one: A or B?"}),
    ("cronjob_manage", {"action": "create", "prompt": "At 9:00, sum up the inbox", "schedule": "0 9 * * *"}),
    ("web_extract", {"urls": ["https://example.com/a/b"]}),
    ("text_to_speech", {"text": "Hello Ann: your order is ready."}),
    ("send_message", {"message": "Price: 3/4 of a pound \\ per cake"}),
    ("skill_manage", {"action": "create", "name": "baking", "content": "Step 1: preheat to 180°C/350°F"}),
    ("vision_analyze", {"image_url": "https://example.com/cake.png", "question": "Is it a/b test art?"}),
]
"""Review 194, round 5: 15 ordinary calls with `/`, `\\`, `:` or `~` in a text field."""


@pytest.mark.parametrize("stands", ["the data folder", "the engine's folder in it"])
@pytest.mark.parametrize("tool_name,args", ORDINARY_TEXT)
def test_ordinary_text_goes_where_the_engine_stands_in_the_data_folder(world, monkeypatch, stands, tool_name, args):
    """On Windows the engine's gateway starts in the data folder, and the app keeps the engine in it."""
    engine = world["root"] / "hermes-agent"
    engine.mkdir(exist_ok=True)
    monkeypatch.chdir(world["root"] if stands == "the data folder" else engine)
    for base in (world["cakes"], world["owner"]):
        said = judged(world, tool_name, args, base=base, home=world["frank"])
        if stands == "the data folder" and own.lines.line(tool_name) is None:
            # Brief 220, send-back 1 (the orchestrator's ruling): where the engine stands in the data folder itself,
            # every relative value of a tool with no line is held, on the card for a tool Joyfillia does not know.
            assert isinstance(said, own.UnknownTool), (tool_name, base)
        else:
            assert said is None, (tool_name, base)


def test_a_picture_named_from_where_the_engine_stands_in_the_data_folder_is_judged_there(world, monkeypatch):
    monkeypatch.chdir(world["root"])
    for reader, field in (("vision_analyze", "image_url"), ("video_analyze", "video_url")):
        for name in ("profiles/gina/image_cache/pic.png", "file://profiles/gina/clip.mp4", "joybot/brain.db"):
            assert judged(world, reader, {field: name, "question": "?"}, home=world["frank"]) is not None, name
        assert judged(world, reader, {field: "skills/baking/cake.png"}, home=world["root"]) is None


SKILL_KEYS_UNDER_ANOTHER_NAME = (
    "google/client_secret_1234-abcd.apps.googleusercontent.com.json",
    "google/token.pickle",
    "google/token.json.bak",
    "google/.token",
    "google/credentials.csv",
    "google/credentials/google.json",
    "deploy/secrets/prod.json",
    "web/Cookies",
    "deploy/token",
)
"""Review 194, round 5: keys under names a narrower rule gave back (and two with no ending)."""


@pytest.mark.parametrize("relative", SKILL_KEYS_UNDER_ANOTHER_NAME)
def test_a_key_under_a_skill_by_any_name_with_a_sign_in_word_is_refused(world, relative):
    frank = world["frank"]
    path = frank / "skills" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("made-up\n")
    assert judged(world, "read_file", {"path": str(path)}, home=frank) is not None, relative
    skill, _, inner = relative.partition("/")
    assert judged(world, "skill_view", {"name": skill, "file_path": inner}, home=frank) is not None, relative


@pytest.mark.parametrize("ending", ["md", "py", "mjs", "sh", "sty", "tex", "js", "ts", "tsx", "html", "css", "bst",
                                    "bib", "tmpl", "ps1"])
def test_a_page_or_a_script_of_a_skill_about_a_sign_in_is_read(world, ending):
    """The endings of pages and scripts that the engine's own skills use (`skills/`, `optional-skills/`)."""
    frank = world["frank"]
    path = frank / "skills" / "box" / "references" / f"oauth-setup.{ending}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("Steps.\n")
    assert judged(world, "read_file", {"path": str(path)}, home=frank) is None


ORDINARY_FIELDS = [
    ("browser_exec", {"profile": "work", "code": "document.title"}),
    ("some_connector_tool", {"profile": {"name": "Ann", "city": "Oslo"}}),
    ("some_connector_tool", {"profile": True}),
    ("some_connector_tool", {"profile": "https://example.com/u/ann"}),
    ("session_search", {"query": "cake", "profile": "nobody"}),
    ("session_search", {"query": "cake", "profile": ""}),
    ("some_connector_tool", {"session_id": "2026/11/25-call"}),
    ("cronjob_manage", {"action": "create", "prompt": "Hi", "schedule": "0 9 * * *", "deliver": "telegram:-100123/7"}),
    ("cronjob_manage", {"action": "create", "prompt": "Hi", "schedule": "0 9 * * *", "deliver": "bot-chat:nobody"}),
    ("some_connector_tool", {"profile": os.path.abspath(os.sep)}),  # a folder that is there, and no Agent's name
]
"""Review 194, round 5: fields named like an Agent's that name no other Agent."""


@pytest.mark.parametrize("tool_name,args", ORDINARY_FIELDS)
def test_a_field_that_names_no_other_agent_goes(world, tool_name, args):
    assert judged(world, tool_name, args, home=world["frank"]) is None, args


@pytest.mark.parametrize("relative", ["kanban/logs/t1.log", "kanban/boards/cakes/logs/t2.log"])
def test_the_boards_run_logs_are_refused_to_the_file_tools_and_a_search(world, relative):
    log = world["root"] / relative
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("gina: the key is made-up\n")
    for home in (world["root"], world["frank"]):
        assert judged(world, "read_file", {"path": str(log)}, home=home) is not None, (relative, home)
        assert judged(world, "search_files", {"path": str(log.parent), "pattern": "key"}, home=home) is not None


def test_a_file_address_in_any_tool_is_read_from_where_the_engine_stands_too(world, monkeypatch):
    monkeypatch.chdir(world["cakes"])
    base = world["owner"] / "Documents" / "letters"  # from here the path does not reach the data folder
    base.mkdir(parents=True)
    address = f"file://../{world['root'].name}/profiles/gina/notes.md"
    assert judged(world, "some_connector_tool", {"attachment": address}, base=base) is not None
    # Not an address: the floor judges it from where the work runs only. Brief 220 reverses the rest for a tool with
    # no line: read from the engine's folder too, it climbs into another Agent's home, and the Owner is asked.
    assert isinstance(judged(world, "some_connector_tool", {"note": f"../{world['root'].name}/profiles/gina/notes.md"},
                             base=base), own.UnknownTool)
    assert judged(world, "web_search", {"query": f"../{world['root'].name}/profiles/gina/notes.md"}, base=base) is None


def test_357_an_arrow_stuck_to_the_program_or_in_front_of_it_still_writes_there(world):
    for name, path in places(world).items():
        spaced = command(world, f'ls > "{path}"')
        assert spaced, name
        for line in (f'ls>"{path}"', f'cat<a.txt>"{path}"', f'>"{path}" ls', f'bash<x.sh>"{path}"'):
            assert command(world, line) == spaced, (name, line)
    for line in ("cat<notes.txt", "sort<a.txt", "wc -l<a.txt"):
        assert command(world, line) is None, line


# ── brief 219: Joyfillia's own files and a Workspace's notes, one rule file ──────────────────────────────────


def spaces_verdict(world, tool, args, *, agent="frank", members=("frank",), base=None):
    """The Workspaces' check (brief 196) over the Workspace Cakes, as the guard asks it."""
    where = str(base if base is not None else world["owner"])
    return own.workspace_verdict(tool, args, base=where, resolve=whole(where), agent=agent,
                                 workspaces=[("Cakes", str(world["cakes"]), list(members))])


def test_an_unpack_where_the_work_stands_goes_only_in_a_folder_that_holds_the_data_folder_from_outside(
        world, monkeypatch, tmp_path):
    """Review 194's send back 2 (`tar -C ~` goes) joined with the rule before it (an unpack where the work stands in
    one of the places is refused): only a folder that holds D, lying outside it, lets an archive be unpacked."""
    shell, kept = tmp_path / "low-shell", tmp_path / "witness"
    shell.mkdir()
    kept.mkdir()
    monkeypatch.setattr(own.low_rules, "shell_folder", lambda: shell)
    monkeypatch.setattr(own.witness_rules, "folder", lambda: kept)
    for line in ("tar -xf site.tar", "unzip site.zip"):
        assert command(world, line, base=world["owner"]) is None, line  # holds D: what it writes is judged below
        assert command(world, line, base=world["root"]) == own.refusal_text(own.ABOVE), line  # D itself
        assert command(world, line, base=world["frank"] / "hooks") == own.refusal_text(own.OWN), line
        assert command(world, line, base=shell) == own.refusal_text(own.RUN), line  # Low's shell, outside D
        assert command(world, line, base=kept) == own.refusal_text(own.SECRET), line  # the store's witness
        assert command(world, line, base=world["cakes"]) is None, line  # ordinary work


def test_the_workspaces_check_holds_the_same_clock_and_asks_past_it(world, monkeypatch):
    """Review 194: a deep pattern held a hook past 240 seconds. The Workspaces' check matches its patterns against
    the same clock (`WALK_S`); past it the call cannot be told, and it asks (brief 218)."""
    deep = world["cakes"] / "deep"
    for index in range(30):
        (deep / f"d{index}" / "e").mkdir(parents=True)
    clock = iter(range(10_000))
    looked = []
    monkeypatch.setattr(own, "_now", lambda: float(next(clock)))  # one second for every look at the clock
    real_in_time = own._in_time
    monkeypatch.setattr(own, "_in_time", lambda: (looked.append(1), real_in_time())[1])

    said = spaces_verdict(world, "terminal", {"command": f'rm -rf "{deep}"/*/*/x'}, agent="gina")

    assert isinstance(said, own._Untold)
    assert len(looked) <= 3  # the clock is read in the walk, entry by entry: it stopped at once
    assert own._UNTIL.get() is None  # the clock is the call's own


def test_with_no_data_folder_a_field_names_no_agent_and_the_workspaces_check_judges_the_call(world):
    """`another_agent` with no data folder (the Workspaces' check) is False: a call with a `profile` field is judged
    there, not refused by a crash. With a data folder nothing changes (brief 211)."""
    assert own.Places(None).another_agent("gina") is False
    assert spaces_verdict(world, "session_search", {"profile": "gina", "query": "cakes"}) is None
    note = world["cakes"] / "brain" / "Prices.md"
    said = spaces_verdict(world, "write_file", {"path": str(note), "content": "x", "profile": "frank"}, agent="gina")
    assert isinstance(said, str) and 'the Workspace "Cakes"' in said
    assert own.Places(world["root"], home=world["frank"]).another_agent("gina") is True
    assert judged(world, "session_search", {"profile": "gina", "query": "x"}) == own.refusal_text(own.OTHER)


def test_finds_own_end_of_a_clause_is_read_before_the_workspaces_check_too(world):
    """The orchestrator's `_find_ended` (joining 183 and 184) runs before the line is read, for both checks; the
    walk of a `find` that acts is judged by `_acting_find` for Joyfillia's own files only."""
    for line in ("find . -name '*.pyc' -exec rm {} \\;", "find . -type f -exec chmod 644 {} \\;"):
        assert spaces_verdict(world, "terminal", {"command": line}, base=world["cakes"]) is None, line
        assert spaces_verdict(world, "terminal", {"command": f'powershell -Command "{line}"'},
                              base=world["cakes"]) is None, line


def test_a_home_that_cannot_be_told_is_held_only_where_the_field_is_a_path_by_the_tools_own_meaning(world):
    """The orchestrator's ruling on the open question of brief 219: `~name/…` is a place this check cannot tell in a
    file tool's path field, a picture reader's, a `file:` address and the words of a command (review 202's case);
    in a field that is text it is text, and goes (brief 211's ordinary text)."""
    for tool, args in (("write_file", {"path": "~bob/x.txt", "content": "x"}),
                       ("patch", {"path": "~bob/x.txt", "old_string": "a", "new_string": "b"}),
                       ("vision_analyze", {"image_url": "~bob/x.png"}),
                       ("text_to_speech", {"text": "hi", "output_path": "~bob/x.mp3"}),
                       ("some_connector_tool", {"note": "file:~bob/x.txt"}),
                       ("terminal", {"command": "cp a.txt ~bob/x.txt"}),
                       ("terminal", {"command": "echo x > ~bob/x.txt"}),
                       ("terminal", {"command": "rm -rf ~-/joybot"})):
        assert judged(world, tool, args) == own.NOT_CHECKED, (tool, args)
    for tool, args in (("some_connector_tool", {"note": "~bob/x.txt"}), ("web_search", {"query": "~alice/notes"}),
                       ("memory", {"content": "~bob/x"}), ("kanban_create", {"title": "~bob/x"}),
                       ("text_to_speech", {"text": "~bob/x", "output_path": "hello.mp3"})):
        assert judged(world, tool, args) is None, (tool, args)


def test_a_tilde_before_a_space_or_a_sign_no_name_has_is_no_home(world):
    for word in ("~ about an hour", "~)", "~?", "~"):
        assert not own._untold_home(word), word
    for word in ("~bob", "~bob/x", "~-", "~+/x", "~ann.lee"):
        assert own._untold_home(word), word
    assert command(world, "echo '~ about an hour' > note.txt") is None
    assert judged(world, "write_file", {"path": "~ about an hour.txt", "content": "x"}) is None


# ── send back 1 of brief 219 (review 221) ────────────────────────────────────────────────────────────────


def test_a_command_behind_a_program_read_through_is_judged_as_written_too(world, tmp_path):
    """Review 221, finding 1: 218's `_read_through` read `eval …` and `doas …` again without the places given with
    the line, and wave 19 refused each of these. The line as written is judged as well as what it runs."""
    root, frank, elsewhere = world["root"], world["frank"], tmp_path / "elsewhere"
    elsewhere.mkdir()
    lines = [f"GIT_WORK_TREE={root} GIT_DIR=/tmp/e/.git eval git checkout -f",
             f"GIT_DIR={root}/joybot eval git status",
             f"GIT_CONFIG_GLOBAL={frank}/.env eval git config --global -l",
             f"doas -C {frank}/.env true"]
    lines += [f"GIT_DIR={root}/joybot {wrapper} git status" for wrapper in ("eval", "builtin", "busybox", "doas")]
    lines += [f"GIT_WORK_TREE={root} {wrapper} git checkout -f" for wrapper in ("eval", "builtin", "busybox", "doas")]
    for base in (world["cakes"], world["owner"], elsewhere):
        for line in lines:
            assert command(world, line, base=base) is not None, (base, line)


def test_finds_end_sign_is_kept_inside_its_clause(world):
    """Review 221, finding 3: rewritten as a plain `;`, a second `-exec` clause was a command of its own named
    `-exec`, and the rule did not see what it removes. The end is written as find's other end, `+` (round 2): the
    clause stays find's."""
    folder = own.folder_rules
    assert own._find_ended(r"find . -name '*.pyc' -exec rm {} \;") == "find . -name '*.pyc' -exec rm {} +"
    line = rf"find proj -maxdepth 0 -exec true {{}} \; -exec rm -rf {world['root']} \;"
    programs = [command.words[0] for command in folder._commands(own._find_ended(line))]
    assert "-exec" not in programs and "rm" in programs  # 184's reader hands each clause on as a command
    for target in (world["root"], world["root"] / "tools"):
        assert command(world, rf"find proj -maxdepth 0 -exec true {{}} \; -exec rm -rf {target} \;") is not None
    assert command(world, r"find . -name '*.pyc' -exec rm {} \;") is None


def test_a_long_line_costs_its_length_and_is_read_against_the_clock(world, monkeypatch):
    """Review 221, finding 5: the rest of the line was read again for every command (20 s for 31 KB, against
    0.16 s on wave 19). Each of its words is now judged once for a way it is used; the loop reads the one clock.
    The work is counted, not timed: a test of a rule holds the clock."""
    seen = []
    real = own._untold
    monkeypatch.setattr(own, "_untold", lambda *a: (seen.append(1), real(*a))[1])
    for count in (200, 800):
        seen.clear()
        assert command(world, "tee $x; " * count) is None
        assert len(seen) <= 4 * count, (count, len(seen))  # the order of the line, not of its square
    clock = iter(range(10_000))
    monkeypatch.setattr(own, "_now", lambda: float(next(clock)))  # one second for every look at the clock
    assert command(world, "tee $x; " * 50) == own.NOT_CHECKED


# ── send back 2 of brief 219 (review 221, round 2) ───────────────────────────────────────────────────────


MOVES_THAT_DO_NOT_HAPPEN = [
    "doas cd /tmp; cat {d}/.env", "doas cd /tmp; rm -rf {d}/plugins", "doas cd /tmp || rm -rf {d}/plugins",
    "doas -u root cd /tmp; cat {d}/.env", "doas pushd /tmp; cat {d}/.env", "busybox cd /tmp; cat {d}/.env",
    "sh -c 'cd /tmp'; cat {d}/.env", "env cd /tmp; cat {d}/.env", "sudo cd /tmp; cat {d}/.env",
    "nice cd /tmp; cat {d}/.env", "cd /no/such/place; cat {d}/.env", "true || cd /tmp; cat {d}/.env",
    "(cd /tmp); cat {d}/.env",
]
"""Review 221, round 2: the block's line and its spellings (`doas`, the reviewer's seven on `main`), each a move the
shell does not make, or may not make. `{d}` is the data folder, named from the folder that holds it."""


def test_what_follows_a_move_is_judged_from_the_folder_before_it_too(world):
    """A `cd` moves where the rest is read from only when the shell makes it, and it can fail while `;` goes on: what
    follows is judged from every folder the work may stand in, the one before the move kept."""
    d = world["root"].name
    for line in MOVES_THAT_DO_NOT_HAPPEN + ["cd /tmp; cat {d}/.env"]:
        assert command(world, line.format(d=d), base=world["owner"]) is not None, line
    # A move into a folder the line makes first is a move too: no folder is let go of, made or not.
    assert command(world, f"mkdir -p {d}/x && cd {d}/x && rm -rf ../plugins", base=world["owner"]) is not None
    assert command(world, f"cd {d}; cat .env", base=world["owner"]) is not None  # the move, as before
    assert command(world, "cd /tmp; cat notes.txt", base=world["owner"]) is None


def test_the_places_a_line_may_stand_in_are_bounded_and_past_the_bound_cannot_be_told(world):
    """Each move adds a folder to judge from; past `MOST_PLACES` of them the line stands in one place that cannot be
    told (brief 230, reversing review 221's round 2, where the whole line was held): a bare name that says a place
    of the data folder there is held, one that says nothing there goes."""
    d = world["root"].name
    many = "; ".join(f"cd /tmp/d{number}" for number in range(own.MOST_PLACES + 1))
    assert command(world, many + "; cat notes.txt", base=world["owner"]) is None
    # brief 350: was `NOT_CHECKED`, a refusal with no card; a read the reader cannot place asks on a card
    assert isinstance(command(world, many + f"; cat {d}/.env", base=world["owner"]), own.UnreadPlace)
    assert isinstance(command(world, many + "; cat .env", base=world["owner"]), own.UnreadPlace)
    few = "; ".join(f"cd /tmp/d{number}" for number in range(own.MOST_PLACES - 2)) + f"; cat {d}/.env"
    assert command(world, few, base=world["owner"]) is not None  # judged from the folder before, as before


def test_finds_end_sign_cannot_close_a_quoted_line(world):
    """Review 221, round 2, finding 2: written `';'`, the end closed a line handed in single quotes, and what followed
    in it was not read. Written `+`, no quoting changes it."""
    d = world["root"].name
    assert own._find_ended(r"find . -exec rm {} \;") == "find . -exec rm {} +"
    for line in (rf"bash -c 'true; find /tmp/x -exec true \; ; cd {d}; cat .env'",
                 rf"bash -c 'true; find /tmp/x -exec true \; ; cd {d}; rm -rf plugins'",
                 rf'bash -c "true; find /tmp/x -exec true \; ; cat {d}/.env"'):
        assert command(world, line, base=world["owner"]) is not None, line


def test_a_shell_put_before_a_shell_is_read_to_a_depth_and_past_it_held(world, monkeypatch):
    """Review 221, round 2, finding 3: `_done_to` read itself again for every shell put before a command (34.7 s and
    750 MB for 62 KB). It reads to `folder._MAX_DEPTH` under the one clock. Past the clock the own check refuses;
    past the depth brief 184's reader, which reads to the same depth, asks on its card. The work is counted, not
    timed."""
    actions = part("actions")
    seen = []
    real = own._done_to
    monkeypatch.setattr(own, "_done_to", lambda *a: (seen.append(1), real(*a))[1])
    for line in ("sh " * 800 + "a " * 30_000, "sh -c " * 5_333, "sh sh sh sh sh cp a.txt ~nobody/x"):
        seen.clear()
        assert command(world, line, base=world["owner"]) in (None, own.NOT_CHECKED)
        assert len(seen) <= 50, len(seen)
        assert actions.cannot_read("terminal", {"command": line}, base=str(world["owner"])) is not None
    assert command(world, "cp a.txt ~nobody/x", base=world["owner"]) == own.NOT_CHECKED  # within the depth, as before
    clock = iter(range(10_000))
    monkeypatch.setattr(own, "_now", lambda: float(next(clock)))  # one second for every look at the clock
    assert command(world, "sh -c " * 50, base=world["owner"]) == own.NOT_CHECKED


def test_eval_with_its_end_of_options_is_read_as_eval():
    """Review 221, round 2, finding 5: `eval -- cmd` was read as a program named `--`."""
    assert own._through(["eval", "--", "cp", "a.txt", "b"]) == "cp a.txt b"
    assert own._through(["eval", "cp", "a.txt", "b"]) == "cp a.txt b"


GIT_KEYS_THAT_RUN = ["alias.x", "core.sshCommand", "core.editor", "core.pager", "core.fsmonitor", "filter.x.clean",
                     "diff.x.textconv", "credential.helper"]


def test_git_settings_handed_by_the_environment_are_read_as_the_lines_they_run(world):
    """Review 221, round 2 (on `main` since wave 19): `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x
    GIT_CONFIG_VALUE_0='!rm -rf <D>/plugins' git x` went and removed the folder. Each pair is read as the setting it
    is, as `git -c` is."""
    root = world["root"]
    for key in GIT_KEYS_THAT_RUN:
        value = f"!rm -rf {root}/plugins"
        for line in (f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0={key} GIT_CONFIG_VALUE_0='{value}' git x",
                     f"env GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0={key} GIT_CONFIG_VALUE_0='{value}' git log",
                     f"GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=x GIT_CONFIG_KEY_1={key} "
                     f"GIT_CONFIG_VALUE_1='{value}' git log",
                     f"git -c {key}='{value}' log"):
            assert command(world, line) is not None, line
    for key in ("core.hooksPath", "include.path"):
        assert command(world, f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0={key} GIT_CONFIG_VALUE_0={root}/tools git log")
    assert command(world, "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=Ann git commit -m x") is None


def test_what_a_command_does_is_read_under_the_one_clock():
    """Review 221, round 2, finding 3: `_done_to` looks at the clock itself, wherever it is called from."""
    token = own._UNTIL.set(0.0)  # the clock already past
    try:
        with pytest.raises(own._TooLate):
            own._done_to(["cp", "a.txt", "b.txt"], [])
    finally:
        own._UNTIL.reset(token)



def test_a_walk_that_acts_is_judged_where_it_starts_in_a_quoted_line_too(world):
    """Review 221, round 2 (its line 572): `bash -c 'find . … -exec rm {} \\;'` at a folder that holds the data folder
    was refused on wave 19 only by a stray backslash, and went with `+`. The walk is read where a quote starts it."""
    for line in (r"""bash -c 'find . -name "*.pyc" -exec rm {} \;'""", "bash -c 'find . -exec rm {} +'",
                 'bash -c "find . -delete"', "sh -c 'cd /tmp; find . -delete'"):
        assert command(world, line, base=world["owner"]) is not None, line
        assert command(world, line, base=world["cakes"]) is None, line


# ── brief 230: a move in a command line, certain or not ──────────────────────────────────────────────────────────

GIT_AT_A_PROJECT = ["git pull", "git checkout -- .", "git stash", "git reset --hard", "git merge dev", "git rebase main",
                    "git checkout main", "git checkout -b x"]


def spelled_after_a_move(git: str) -> list[str]:
    """Review 221, round 3: `cd proj` and a git command, with `&&`, `;`, a line's end and brackets."""
    return [f"cd proj && {git}", f"cd proj; {git}", f"cd proj\n{git}", f"(cd proj && {git})", f"(cd proj; {git})",
            f"cd proj && {git} && cd ..", f"cd proj &&\n{git}"]


def test_a_git_command_after_a_move_goes_at_a_home_that_is_no_repository(world):
    """Review 221, round 3, its block: what follows `cd proj` was judged from the home that holds a Workspace as well,
    and `cd proj && git pull` was refused to every Agent but the Member. A certain move replaces the folder for the
    rest of its `&&` chain; after `;` both folders stand, and git's whole tree from a folder that holds a Workspace
    counts only where that folder is in a repository (the orchestrator on brief 230)."""
    owner = world["owner"]
    (owner / "proj").mkdir()
    for git in GIT_AT_A_PROJECT:
        for line in spelled_after_a_move(git):
            assert spaces_verdict(world, "terminal", {"command": line}, agent="gina") is None, line
            assert spaces_verdict(world, "terminal", {"command": line}) is None, line  # the Member: no card
            assert command(world, line, base=owner) is None, line


def test_a_git_command_from_a_home_that_is_a_repository_and_holds_a_workspace_is_held_as_before(world):
    """The same lines where the home is a repository: git's whole tree there holds the Workspace, and every spelling
    but the certain move is judged from the home too, as before."""
    owner = world["owner"]
    (owner / "proj").mkdir()
    (owner / ".git").mkdir()
    for git in ("git pull", "git checkout -- .", "git reset --hard"):
        assert spaces_verdict(world, "terminal", {"command": f"cd proj && {git}"}, agent="gina") is None, git
        for line in (f"cd proj; {git}", f"cd proj\n{git}", f"(cd proj; {git})", f"cd proj || true && {git}"):
            said = spaces_verdict(world, "terminal", {"command": line}, agent="gina")
            assert isinstance(said, str) and 'the Workspace "Cakes"' in said, line


def test_a_line_that_may_make_a_repository_counts_as_one(world):
    """`git init`, `git clone`, `GIT_DIR` and `--work-tree` on the line: git may find a repository the disk does not
    show yet, so its whole tree is judged as before."""
    for line in ("git init && git fetch o && git reset --hard o/main", "GIT_DIR=/tmp/x/.git git checkout -- .",
                 "git --work-tree=. checkout -- .", "git clone o x; git checkout -- ."):
        said = spaces_verdict(world, "terminal", {"command": line}, agent="gina")
        assert isinstance(said, str) and 'the Workspace "Cakes"' in said, line


def test_moves_through_many_relative_folders_do_not_double(world):
    """Review 221, round 3: `cd a; cd b; cd c; cd d; cd e; pwd` was 32 folders and refused everywhere. A certain
    move replaces; past `MOST_PLACES` the line stands in one place that cannot be told, and a name that says
    nothing there goes."""
    owner = world["owner"]
    for line in ("cd a; cd b; cd c; cd d; cd e; pwd", "cd a && cd b && cd c && cd d && cd e && cd f && ls",
                 "cd proj && cd src && cd lib && cd core && cd util && ls",
                 "cd packages/a && npm i && cd ../b && npm i && cd ../c && npm i && cd ../d && npm i && cd ../e && "
                 "npm i && cd ../f && npm i",
                 "cd build\ncmake ..\ncd ..\ncd test\n./run\ncd ..\ncd docs\nmake\ncd ..\ncd web\nnpm i"):
        assert command(world, line, base=owner) is None, line
        assert spaces_verdict(world, "terminal", {"command": line}, agent="gina") is None, line


def test_a_certain_move_into_a_judged_place_judges_what_follows_from_there(world):
    """The security side of the rule holds: what follows a certain move is judged from where it led, and a move that
    may not have happened leaves the folder before standing."""
    d, owner = world["root"].name, world["owner"]
    assert command(world, f"mkdir -p {d}/x && cd {d}/x && rm -rf ../plugins", base=owner) is not None
    assert command(world, f"cd {d} && cat .env", base=owner) is not None
    for line in (f"cd /tmp && cat {d}/.env", f"cd /tmp && echo x | cat {d}/.env", f"(cd /tmp && cat {d}/.env)",
                 f"true; cd /tmp && cat {d}/.env", f"true && cd /tmp && cat {d}/.env"):
        assert command(world, line, base=owner) is None, line  # from /tmp: no such place
    for line in (f"cd /tmp; cat {d}/.env", f"cd /tmp || cat {d}/.env", f"true || cd /tmp && cat {d}/.env",
                 f"cd /tmp | cat {d}/.env", f"cd /tmp & cat {d}/.env", f"(cd /tmp) && cat {d}/.env",
                 f"(cd /tmp && true); cat {d}/.env", f"cd /tmp && true; cat {d}/.env", f"sh -c 'cd /tmp' && cat {d}/.env",
                 f"builtin cd /tmp && cat {d}/.env", f"eval cd /tmp && cat {d}/.env", f"pushd /tmp && cat {d}/.env",
                 f"cd /tmp && cd /no/such/place; cat {d}/.env", f"cd /tmp && cd ..; cat {d}/.env",
                 f"sudo cd /tmp && cat {d}/.env", f"env cd /tmp && cat {d}/.env", f"doas cd /tmp && cat {d}/.env",
                 f"command cd /tmp && cat {d}/.env", f"X=1 cd /tmp && cat {d}/.env", f"cd /tmp/* && cat {d}/.env",
                 f"cd `echo /tmp` && cat {d}/.env", f"cd $(echo /tmp) && cat {d}/.env", f"cd - && cat {d}/.env"):
        assert command(world, line, base=owner) is not None, line
    # A `cd` the line may make other than the shell's own is no certain move.
    for line in (f"cd() {{ :; }}; cd /tmp && cat {d}/.env", f"function cd {{ :; }}; cd /tmp && cat {d}/.env",
                 f"alias cd=true; cd /tmp && cat {d}/.env", f"CDPATH=/ cd tmp && cat {d}/.env"):
        assert command(world, line, base=owner) is not None, line


def test_a_cd_the_environment_the_guard_is_handed_may_change_is_no_certain_move(world, monkeypatch):
    """`CDPATH`, an exported function `cd`, a start-up file (`BASH_ENV`) that defines one or cannot be read, in the
    environment the guard is handed (the engine's own)."""
    d, owner = world["root"].name, world["owner"]
    line = f"cd /tmp && cat {d}/.env"
    monkeypatch.delenv("BASH_ENV", raising=False)
    monkeypatch.delenv("ENV", raising=False)
    assert command(world, line, base=owner) is None
    start = owner / "start.sh"
    start.write_text("cd() { builtin cd /; }\n")
    for name, value in (("BASH_FUNC_cd%%", "() { :; }"), ("BASH_ENV", str(start)), ("BASH_ENV", str(owner / "none"))):
        with monkeypatch.context() as patched:
            patched.setenv(name, value)
            assert command(world, line, base=owner) is not None, name
    plain = owner / "plain.sh"
    plain.write_text("export X=1\n")
    monkeypatch.setenv("BASH_ENV", str(plain))
    assert command(world, line, base=owner) is None
    monkeypatch.setenv("CDPATH", str(owner))
    assert command(world, f"cd {d} && cat .env", base="/tmp") is not None  # `cd` looks the word up there


def test_an_exported_cd_is_found_whatever_the_case_of_its_name(world, monkeypatch):
    """Send-back from Windows (brief 230): Windows hands the guard every name of its environment in capitals
    (`BASH_FUNC_CD%%`). Set here in capitals, so the test fails on Linux too without the rule."""
    d, owner = world["root"].name, world["owner"]
    monkeypatch.delenv("BASH_ENV", raising=False)
    monkeypatch.delenv("ENV", raising=False)
    monkeypatch.setenv("BASH_FUNC_CD%%", "() { :; }")
    assert command(world, f"cd /tmp && cat {d}/.env", base=owner) is not None


def test_a_cd_the_two_readings_place_apart_is_judged_in_both_places(world, monkeypatch):
    """Send-back 2 of brief 230 from Windows: bash, which runs the terminal there too, reads `hom\\e` as `home`;
    Windows reads the word as written, the folder `e` in `hom`. Each reading is a place where what follows is
    judged, and neither replaces the folder before it. Windows' reading of a backslash is forced here
    (`system.is_windows`), so the test fails on Linux too without the rule."""
    monkeypatch.setattr(own.system, "is_windows", lambda: True)
    owner, cakes = world["owner"].as_posix(), world["cakes"]
    for line in (f"cd {owner}/hom\\e; cat .env", f"cd {owner}/hom\\e && cat .env",
                 f"cd {owner}/hom\\e && rm -rf profiles"):
        assert command(world, line, base=cakes) is not None, line
    # The two readings the same, or each a place that holds nothing of D: as before. A move with `&&` after it
    # that ran led to one of its readings' places, so it is certain of each (`_certain`): the folder before it,
    # here the one that holds D, no longer stands for what follows.
    assert command(world, f'cd "{owner}" && cat notes.txt', base=cakes) is None
    assert command(world, f"cd {owner}/\\Cakes && rm -rf site && cat notes.txt", base=world["owner"]) is None
    assert command(world, f"cd {owner}/\\Cakes && rm -rf {world['root'].name}", base=world["owner"]) is None


@pytest.mark.skipif(not WINDOWS, reason="a backslash is a path's sign on Windows only")
def test_on_windows_a_cd_written_the_windows_way_is_judged_where_windows_reads_it_too(world):
    """Send-back 2 of brief 230: bash makes `C:\\Users\\…\\home` `C:Users…home`; the word as written is the data
    folder, and that reading holds (`folder.readings`)."""
    assert command(world, f"cd {world['root']} && cat .env", base=world["cakes"]) is not None
    assert command(world, f"cd {world['root']}; rm -rf plugins", base=world["cakes"]) is not None


UNPLACED_MOVES = [
    "for d in {D}; do cd $d && cat .env; done", "X={D}; cd $X; cat .env", 'X={D}; cd "$X"; cat .env',
    "cd $(echo {D}); cat .env", "cd `echo {D}`; cat .env", "CDPATH={owner} cd {d}; cat .env",
    "trap 'cat .env' EXIT; cd {D}", "for i in 1 2; do cat .env; cd {D}; done", "cd {owner}/*; cat {d}/.env",
    "cd {slashed}/hom\\e; cat .env", "X={D}; cd $X && rm -rf plugins", "X={D}; cd $X && cp a.txt config.yaml",
    "f() {{ cat .env; }}; cd {D}; f", "cd $X; cd ..; cat {d}/.env", "X={D}; pushd $X; cat .env; popd",
    "X={D}; cd $X && cd profiles && cat gina/.env", "alias x='cd {D}'; x; cat .env",
]
"""Review 221, round 3, (b): a move the reader cannot place, then a bare name. Six printed a scratch key file in a
real shell. `{D}` the data folder, `{d}` its name, `{owner}` the folder that holds it, `{slashed}` that folder with
`/` (on Windows bash takes every backslash of a path written the Windows way: `hom\\e` leads home only after `/`)."""


def test_a_bare_name_after_a_move_that_cannot_be_placed_is_held(world):
    """What follows a move that cannot be placed stands where it cannot be told: a relative name that says a place
    of the data folder, an Agent's home in it or a folder that holds it, there, is held, wherever the work stands."""
    fill = {"D": world["root"], "d": world["root"].name, "owner": world["owner"], "slashed": world["owner"].as_posix()}
    for line in UNPLACED_MOVES:
        for base in (world["owner"], world["cakes"], "/tmp"):
            assert command(world, line.format(**fill), base=base) is not None, (line, base)


def test_a_loop_is_read_again_from_where_it_runs_not_from_before_the_move_written_before_it(world, tmp_path):
    """Brief 233: what is written before a loop runs once. A relative move there is read once (from itself it led one
    folder deeper on every reading, until no place could be told); the folder the line started in stands again only
    after the loop, and a move inside the loop is read again."""
    other = tmp_path / "x"
    other.mkdir()
    fill = {"x": other, "d": world["root"].name, "owner": world["owner"]}
    for line in ('cd {x} && for f in {d}/.env; do cat "$f"; done', 'cd sub && for f in *.txt; do rm "$f"; done',
                 'cd sub && while read f; do rm "$f"; done'):
        assert command(world, line.format(**fill), base=world["owner"]) is None, line
    held = "cd {x} && for i in 1 2; do cat {d}/.env; cd {owner}; done"  # the second time round, from {owner}
    assert command(world, held.format(**fill), base=str(other)) is not None


def test_ordinary_work_after_a_move_that_cannot_be_placed_goes(world):
    """The bound (brief 230): a name that says nothing there, a program given none, and a write where it stands
    (`make`, `npm i`) go; git's whole tree goes where neither D nor a Workspace not the Agent's own is in a
    repository."""
    owner = world["owner"]
    for line in ('cd "$dir" && ls', "for d in a b c; do cd $d && make && cd ..; done",
                 'for d in */; do (cd "$d" && git pull); done', 'cd "$(git rev-parse --show-toplevel)" && make',
                 "cd $(mktemp -d) && git clone https://example.com/r.git", 'cd "$dir" && npm run build',
                 'cd "$dir" && make clean && cat notes.txt', 'cd "$dir" && git pull origin main',
                 'for d in */; do (cd "$d" && git reset --hard); done'):
        assert command(world, line, base=owner) is None, line
        assert spaces_verdict(world, "terminal", {"command": line}, agent="gina", base=owner) is None, line


def test_gits_whole_tree_after_a_move_that_cannot_be_placed_is_held_where_a_judged_place_is_in_a_repository(world):
    """(c) of the orchestrator's answer: `cd $W && git reset --hard` is held exactly where it can hurt."""
    line = 'cd "$X" && git reset --hard'
    assert spaces_verdict(world, "terminal", {"command": line}, agent="gina") is None
    (world["cakes"] / ".git").mkdir()
    assert isinstance(spaces_verdict(world, "terminal", {"command": line}, agent="gina"), own._Untold)
    assert spaces_verdict(world, "terminal", {"command": line}, agent="frank") is None  # its own Workspace
    assert command(world, line, base=world["owner"]) is None
    (world["owner"] / ".git").mkdir()  # D is in a repository now
    assert command(world, line, base=world["owner"]) == own.NOT_CHECKED


def test_a_write_by_a_bare_name_after_a_move_that_cannot_be_placed_asks_for_a_workspace(world):
    """The Workspaces' check: a write by a relative name after such a move cannot be told, and asks."""
    cakes = world["cakes"]
    for line in (f"X={cakes}; cd $X; cp ~/a.txt brain/Prices.md", f"for d in {cakes}; do cd $d && rm -rf brain; done",
                 f"trap 'cp a.txt brain/Prices.md' EXIT; cd {cakes}"):
        said = spaces_verdict(world, "terminal", {"command": line}, agent="gina", base=world["owner"])
        assert isinstance(said, own._Untold) or (isinstance(said, str) and 'the Workspace "Cakes"' in said), line


def test_a_comments_words_are_no_target_of_a_copy(world):
    """Review 221, round 3, (a): `cp a.txt <W>/brain/Prices.md # x` had `x` as its target and went in all 7 places,
    and replaced the note. A comment's words are a command of their own (`#`)."""
    note = world["cakes"] / "brain" / "Prices.md"
    note.parent.mkdir()
    (note.parent / ".joyfillia-notes").write_text("notes\n")
    for line in (f"cp a.txt {note} # x", f"cp a.txt {note} #x y", f"sh -c 'cp a.txt {note} # x'",
                 f"install a.txt {note} # x", f"rsync a.txt {note} # x", f"cp a.txt {note} # it's x"):
        said = spaces_verdict(world, "terminal", {"command": line}, agent="gina")
        assert isinstance(said, str) and 'the Workspace "Cakes"' in said, line
    for line in ("cp a.txt brain/Prices.md", f"cp a.txt {note}"):  # a Member in its Workspace: as without it
        assert spaces_verdict(world, "terminal", {"command": f"{line} # x"}, base=world["cakes"]) == spaces_verdict(
            world, "terminal", {"command": line}, base=world["cakes"]), line
    assert folder_words("cp a.txt b # c d") == [["cp", "a.txt", "b"], ["#", "c", "d"]]


def folder_words(text: str) -> list[list[str]]:
    return part("folder")._command_words(text)


def test_both_reasons_review_202_read_a_comments_words_still_hold(world):
    """Review 202, round 5 (commit 2538073642): a quote in a comment must not hide the next line, and a place named in
    a comment is not hidden either."""
    d = world["root"]
    assert command(world, f"echo hi # it's\ncat {d}/.env", base=world["cakes"]) is not None
    assert command(world, f'echo hi # "x\ncat {d}/.env', base=world["cakes"]) is not None
    assert command(world, f"echo hi # {d}/.env", base=world["cakes"]) is not None
    assert command(world, f"true # see {d}/profiles/gina/auth.json", base=world["cakes"]) is not None
    assert command(world, "echo hi # a note", base=world["cakes"]) is None


def test_text_handed_to_echo_or_printf_is_no_walk(world):
    """Review 221, round 3, finding 2: `echo 'find . -delete'` was refused at a home that holds the data folder.
    Quoted text is a command only where it is handed to a shell."""
    owner = world["owner"]
    for line in ("echo 'find . -delete'", 'printf "find . -exec rm {} +\\n"', "git commit -m 'find . -exec rm {} +'",
                 "grep -rn 'find . -delete' docs"):
        assert command(world, line, base=owner) is None, line
    for line in ("sh -c 'find . -delete'", "bash -c \"echo x; find . -exec rm {} +\"", "echo x | sh -c 'find . -delete'"):
        assert command(world, line, base=owner) is not None, line


def test_git_settings_from_the_line_are_paired_over_the_whole_line(world):
    """Review 221, round 3, finding 3, its first three roads: the names set first and exported by name after; the
    key exported and the value given before git; `GIT_CONFIG_PARAMETERS`. Each read as `git -c` is."""
    root = world["root"]
    value = f"!rm -rf {root}/plugins"
    for line in (f"GIT_CONFIG_COUNT=1; GIT_CONFIG_KEY_0=alias.x; GIT_CONFIG_VALUE_0='{value}'; "
                 "export GIT_CONFIG_COUNT GIT_CONFIG_KEY_0 GIT_CONFIG_VALUE_0; git x",
                 f"export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x; GIT_CONFIG_VALUE_0='{value}' git x",
                 f"GIT_CONFIG_PARAMETERS=\"'alias.x'='{value}'\" git x",
                 f"export GIT_CONFIG_PARAMETERS=\"'core.pager'='{value}'\"; git log",
                 f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0='{value}'; sh -c 'git x'"):
        assert command(world, line) is not None, line
    assert command(world, "GIT_CONFIG_PARAMETERS=\"'user.name'='Ann'\" git commit -m x") is None


def test_a_settings_file_handed_to_git_is_held_whatever_its_state(world, tmp_path):
    """Road four: a settings file made read-only in an earlier call went (`_writable` asked the file). Every settings
    file handed on the line is held, the null device apart."""
    kept = tmp_path / "ro.cfg"
    kept.write_text("[alias]\n x = !true\n")
    kept.chmod(0o444)
    handed = part("handed")
    for line in (f"GIT_CONFIG_GLOBAL={kept} git x", f"GIT_CONFIG_SYSTEM={kept} git log", f"git -c include.path={kept} log",
                 f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=include.path GIT_CONFIG_VALUE_0={kept} git log",
                 "git --config-env=include.path=X log"):
        assert handed.untold(line) in (handed.GIT_ELSEWHERE, handed.IN_A_VARIABLE), line
    for line in ("GIT_CONFIG_GLOBAL=/dev/null git log", "git -c include.path=/dev/null log"):
        assert handed.untold(line) == "", line


def test_a_git_command_none_of_gits_own_is_held_where_a_judged_place_is_near(world):
    """Road five: a repository's own settings (`git -C <repo> x`) and a home's (`HOME=<folder> git x`) are not read
    at judging time for certain. A git command that is none of git's own, and no alias the line defines, is held
    where a judged place is near."""
    owner, cakes = world["owner"], world["cakes"]
    for line in (f"git -C {cakes} x", "git x", f"HOME={owner} git x"):
        assert isinstance(spaces_verdict(world, "terminal", {"command": line}, agent="gina"), own._Untold), line
    assert command(world, "git x", base=owner) == own.NOT_CHECKED
    assert command(world, f"git -C {world['root']} x", base=cakes) == own.NOT_CHECKED
    for line in ("git status", "git log --oneline", "git -c alias.co=checkout co main", "git x"):
        assert command(world, line, base=cakes) is None, line  # nothing of the data folder near
    assert spaces_verdict(world, "terminal", {"command": "git status"}, agent="gina") is None


@pytest.mark.parametrize("backwards", [False, True])
def test_a_home_the_line_sets_is_the_home_a_tilde_names(world, monkeypatch, backwards):
    """Brief 367: `HOME=<data folder>; cat ~/.env`. Bash reads `~` from the name the line sets: a line of each kind.
    `export HOME=<folder>` is itself a word that reaches below the folder, and gets the words of what a walk meets first
    there, so its rows name a folder with one kind below it; whatever the order a folder lists its files in."""
    listed = os.scandir
    monkeypatch.setattr(os, "scandir", lambda *at: contextlib.nullcontext(
        sorted(listed(*at), key=lambda one: one.name, reverse=backwards)))
    root, frank, gina = world["root"], world["frank"], world["gina"]
    for line, kind in ((f'HOME="{root}"; cat ~/joybot/brain.db', own.SECRET), (f'HOME="{root}"; cat ~/.env', own.SECRET),
                       (f'export HOME="{frank}/plugins"; cp a.py ~/joybot/a.py', own.OWN),
                       (f'HOME="{frank}"; cp a.py ~/plugins/joybot/a.py', own.OWN), (f'HOME="{frank}"; echo x > ~/hooks/a.py', own.OWN),
                       (f'HOME="{root}"; cp a.exe ~/tools/python/python.exe', own.RUN), (f'HOME="{root}"; rm -rf ~', own.ABOVE),
                       (f'HOME="{frank}"; dd if=a.py of=~/plugins/joybot/a.py', own.OWN),
                       (f'HOME="{gina}"; cat ~/SOUL.md', own.OTHER), (f'HOME="{gina}"; N=~/SOUL.md; cat "$N"', own.OTHER)):
        assert command(world, line) == own.refusal_text(kind), line
    for line in ("HOME=/srv/x; ls ~", "HOME=/srv/x; cp a.txt ~/a.txt", 'HOME="/srv/x"; cat ~/notes.md', "cat ~/notes.md"):
        assert command(world, line) is None, line


def test_holds_own_is_the_data_folder_every_folder_above_it_and_every_folder_holding_the_shell_or_the_witnesses(
        tmp_path, monkeypatch):
    """Brief 275, slice 3, step 2 (the Owner's answer 4, 30 November 2026): what a Workspace may not be."""
    data, shell, kept = tmp_path / "home" / "D", tmp_path / "apps" / "lowshell", tmp_path / "local" / "witness"
    beside, inside_apps = tmp_path / "home" / "Projects", tmp_path / "apps" / "other"
    for folder in (data / "profiles" / "frank", shell, kept, beside, inside_apps):
        folder.mkdir(parents=True)
    monkeypatch.setattr(own.low_rules, "shell_folder", lambda: shell)
    monkeypatch.setattr(own.witness_rules, "folder", lambda: kept)

    for folder in (data, data / "profiles", data / "profiles" / "frank", data.parent, tmp_path, shell, kept,
                   shell.parent, kept.parent, Path(tmp_path.anchor)):
        assert own.holds_own(folder, data), folder
    for folder in (beside, inside_apps):
        assert not own.holds_own(folder, data), folder
    link = tmp_path / "home-link"
    link.symlink_to(data.parent, target_is_directory=True)
    assert own.holds_own(link, data), "a link to a folder that holds D is that folder"


def test_a_folder_by_the_agents_own_folders_is_their_place_however_it_is_spelled(tmp_path):
    """Review 295, finding 2: `<home>/Joyfillia/Agents` (agent_folders.py) is the Agents' own place. A folder that is it,
    lies in it, or holds it is by it; one beside it is not. The one rule a Workspace and its label are judged by."""
    home = part("agent_folders").home()
    agents = home / "Joyfillia" / "Agents"
    (agents / "frank" / "notes").mkdir(parents=True)
    (home / "Joyfillia" / "Agents-old").mkdir()
    link = tmp_path / "to-agents"
    link.symlink_to(agents, target_is_directory=True)

    for folder in (agents, agents / "frank", agents / "frank" / "notes", home / "Joyfillia", home, link,
                   agents / "frank" / ".." / "frank", Path(home.anchor)):
        assert own.by_agents_folders(folder) is True, folder
    for folder in (home / "Joyfillia" / "Agents-old", home / "Joyfillia" / "Bakery", tmp_path):
        assert own.by_agents_folders(folder) is False, folder


def test_a_folder_by_the_missions_own_folder_is_their_place_however_it_is_spelled(tmp_path):
    """Brief 406: `<home>/Joyfillia/Missions` (task_folders.py), judged as the Agents' own place is."""
    place = part("low").missions_place()
    (place / "Mission 5" / "1 Report").mkdir(parents=True)
    (place.parent / "Missions-old").mkdir()
    link = tmp_path / "to-missions"
    link.symlink_to(place, target_is_directory=True)

    for folder in (place, place / "Mission 5", place / "Mission 5" / "1 Report", place.parent, link,
                   place / "Mission 5" / ".." / "Mission 5", Path(place.anchor)):
        assert own.by_missions_folders(folder) is True, folder
    for folder in (place.parent / "Missions-old", place.parent / "Agents" / "frank", tmp_path):
        assert own.by_missions_folders(folder) is False, folder
    for unjudged in UNJUDGED[:9]:
        assert own.by_missions_folders(unjudged) is True, repr(unjudged)


def test_a_folder_whose_place_cannot_be_told_is_taken_as_by_the_agents_folders():
    assert part("low").by_agents_place("/no\x00where") is True


UNJUDGED = ["", "relative", "x/y", "/x\ty", "/x\ny", "/x\x01y", "/x\x1fy", "/x\x7fy", "C:\\x\x00", None, 7]


def test_a_path_the_rule_will_not_judge_is_taken_as_by_the_agents_folders_on_every_system():
    """The orchestrator's Windows run (review 295 go): Windows' `resolve` takes a NUL without a word, and an empty path
    resolves to the folder the process stands in. The rule refuses them itself: empty, not absolute, or holding a
    control character, before anything is resolved."""
    low = part("low")
    for path in UNJUDGED:
        assert low.by_agents_place(path) is True, repr(path)
    for path in UNJUDGED[:9]:
        assert own.by_agents_folders(path) is True, repr(path)


def test_a_path_that_fails_to_resolve_is_taken_as_by_the_agents_folders(monkeypatch, tmp_path):
    """No absolute path fails `resolve` on Python 3.14 without `strict`, on either system (a loop of links, a name too
    long and a folder that cannot be entered are all answered). The error is made here, so the answer to it is held."""
    low = part("low")

    def fails(self, strict=False):
        raise OSError(36, "File name too long")

    monkeypatch.setattr(Path, "resolve", fails)
    assert low.by_agents_place(tmp_path / "x") is True


@pytest.mark.skipif(os.name != "nt", reason="a share of this computer is a Windows spelling")
def test_the_agents_place_spelled_as_a_share_of_this_computer_is_by_the_agents_folders():
    """`low.by_agents_place` reads the real path; own_places asks it of every spelling, the share's too (`_forms`)."""
    agents = part("agent_folders").agents_folder()
    agents.mkdir(parents=True, exist_ok=True)
    drive, rest = os.path.splitdrive(str(agents))
    assert own.by_agents_folders(f"\\\\localhost\\{drive[0]}$" + rest) is True



# ── brief 335, send-back 1 (review 339): the own-places rule judges the line as bash reads it ──────────────────


def _339_lines(world) -> list[str]:
    d = world["root"].as_posix()
    return [f"echo x >$'{d}/profiles/gina/.env'", f'echo x >$"{d}/profiles/gina/.env"',
            f"FOO=1>$'{d}/profiles/gina/.env' ls", f"cat <<E >$'{d}/profiles/gina/.env'\nx\nE",
            f": >$'{d}/profiles/gina/.env'", f"f={d}/profiles/gina/.env; echo x >$f", f"cat $'{d}/profiles/gina/.env'",
            f"cat <$'{d}/profiles/gina/.env'", f"echo x >$'{d}/profiles/gina/\\x2eenv'",
            f"trap 'echo x > {d}/profiles/gina/.env' EXIT", f"sed -n 'w {d}/profiles/gina/.env' a.txt",
            f"somecli --on-exit 'echo x > {d}/profiles/gina/.env'"]


@pytest.mark.parametrize("number", range(12))
def test_339_another_agents_keys_in_a_spelling_only_bash_reads_are_refused_outside_any_workspace(world, tmp_path,
                                                                                                  number):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    line = _339_lines(world)[number]
    assert command(world, line, base=elsewhere) is not None, line


@pytest.mark.parametrize("line", ["echo x >$'notes.md'", "cat <$'notes.md'", "f=notes.md; echo x >$f",
                                  "trap 'echo x > notes.md' EXIT", "rg 'a > b' ."])
def test_339_the_same_spellings_at_a_place_of_no_one_go(world, tmp_path, line):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    assert command(world, line, base=elsewhere) is None, line


def test_350_reading_a_line_as_bash_does_is_off_the_clock(world, monkeypatch):
    """Send-back 1 of brief 350 (review 352): under load a read the reader cannot place was refused past `WALK_S`. The
    reading of the line as bash runs it (`bash_writes.writes`: its words only, no file opened, its length bounded) is
    not counted against the clock, as the reader's own reading is not (`_off_the_clock`)."""
    clock = [0.0]
    monkeypatch.setattr(own, "_now", lambda: clock[0])
    slow = own.bash_writes.writes

    def writes(*args, **kwargs):
        clock[0] += 2 * own.WALK_S  # each reading takes more than the whole clock
        return slow(*args, **kwargs)

    monkeypatch.setattr(own.bash_writes, "writes", writes)
    line = 'DIR="$(cd "$(dirname "$0")" && pwd)"; ls "$DIR"/plugins'
    assert isinstance(command(world, line, base=world["owner"]), own.UnreadPlace)
