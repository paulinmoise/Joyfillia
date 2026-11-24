"""What is sent to a cloud computer (stage 8, phase 5): an allow-list, with a search for every Vault value and
every plan sign-in behind it. Every value here is made up at test time; none is real, and no test prints one.
Nothing is sent anywhere: the package is a folder under the test's own temporary folder."""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
import string
import sys
from pathlib import Path

import pytest

from conftest import part

pack = part("cloud_pack")
store_part = part("store")
secretscan = part("secretscan")

WINDOWS = sys.platform == "win32"
ALNUM = string.ascii_letters + string.digits
WORDS = ("lantern", "orchid", "copper", "meadow", "harbor", "violet", "pebble", "summit", "willow", "ember")


def made_up(length: int, alphabet: str = ALNUM) -> str:
    return "".join(secrets.choice(alphabet) for _ in range(length))


def a_vault_value() -> str:
    """A value the Owner keeps in the Vault, shaped like nothing the key check knows: only the Vault finds it."""
    return "-".join(secrets.choice(WORDS) for _ in range(3)) + "-" + str(secrets.randbelow(9000) + 1000)


def a_key() -> str:
    return "sk-ant-api03-" + made_up(90, ALNUM + "-_")


def a_jwt() -> str:
    def part_(data: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    return f"{part_({'alg': 'RS256'})}.{part_({'sub': made_up(12), 'exp': 9})}.{made_up(43, ALNUM + '-_')}"


def matcher(*values: str):
    """A stand-in for the Vault's match call (`secretscan.VaultMatch`): where each value stands in a text."""

    def match(text: str):
        return [(found.start(), found.end()) for value in values for found in re.finditer(re.escape(value), text)]

    return match


def forms(value: str) -> list[bytes]:
    """The ways a value may sit in a file: its bytes, its two-byte forms, and base64 of it at each alignment."""
    raw = value.encode("utf-8")
    found = [raw, value.encode("utf-16-le"), value.encode("utf-16-be")]
    for lead in (b"", b"a", b"ab"):
        # the groups of three bytes that hold only the value's bytes: their coding is the same whatever comes
        # before or after the value
        first, last = -(-len(lead) // 3) * 3, (len(lead) + len(raw)) // 3 * 3
        for coder in (base64.b64encode, base64.urlsafe_b64encode):
            found.append(coder(lead + raw)[first // 3 * 4:last // 3 * 4])
    return found


def every_byte(folder: Path) -> list[tuple[str, bytes]]:
    """Every file in the package and every name, as bytes: what would travel."""
    found = []
    for path in sorted(folder.rglob("*")):
        found.append((path.relative_to(folder).as_posix(), str(path.relative_to(folder)).encode("utf-8")))
        if path.is_file() and not path.is_symlink():
            found.append((path.relative_to(folder).as_posix(), path.read_bytes()))
    return found


def assert_nowhere(folder: Path, value: str) -> None:
    for name, data in every_byte(folder):
        for form in forms(value):
            assert form not in data, f"a planted value is in {name}"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        out.write(text)
    return path


# ── a Company of the test's own: a data folder, two Agents, two Workspaces ─────────────────────


class Company:
    def __init__(self, base: Path) -> None:
        self.base = base
        self.data = base / "data"
        self.store = store_part.BrainStore(self.data / "joybot")
        self.homes = {"default": self.data, "ada": self.data / "profiles" / "ada", "bo": self.data / "profiles" / "bo"}
        for agent, home in self.homes.items():
            write(home / "config.yaml", f"model:\n  default: model-of-{agent}\n")
            write(home / "SOUL.md", f"I am {agent}.\n")
        self.folder = base / "work" / "shop"
        self.other_folder = base / "work" / "garden"
        write(self.folder / "readme.md", "# The shop\n")
        write(self.other_folder / "plan.md", "# The garden\n")
        self.shop = self.store.create_workspace("Shop", folder=str(self.folder)).id
        self.garden = self.store.create_workspace("Garden", folder=str(self.other_folder)).id
        self.store.set_members(self.shop, ["ada"])
        self.store.set_members(self.garden, ["bo"])
        self.user_home = base / "user"
        self.token = "jf-cloud-" + made_up(40)
        self.secrets: list[str] = []
        self.sign_ins: list[Path] = []

    def vault(self, value: str | None = None) -> str:
        value = value or a_vault_value()
        self.secrets.append(value)
        return value

    def sign_in(self) -> dict:
        """A plan's sign-in file in the user's own folder, as the plan's program keeps it."""
        tokens = {"access_token": a_jwt(), "refresh_token": "rt_" + made_up(48), "id_token": a_jwt(),
                  "account_id": made_up(32)}
        path = write(self.user_home / ".codex" / "auth.json", json.dumps({"tokens": tokens}))
        self.sign_ins.append(path)
        return tokens

    def make(self, into: Path | None = None, **given):
        into = into or self.base / "out" / "package"
        into.parent.mkdir(parents=True, exist_ok=True)
        arguments = dict(store=self.store, data_folder=self.data, agent_id="ada", workspace_id=self.shop,
                         token=self.token, token_kind="credits", vault_match=matcher(*self.secrets),
                         sign_ins=self.sign_ins)
        arguments.update(given)
        return pack.make(into, **arguments)


@pytest.fixture
def company(tmp_path):
    made = Company(tmp_path)
    yield made
    made.store.close()


def left(package, place: str) -> list:
    return [one for one in package.left_out if one.what == place]


# ── the layout ───────────────────────────────────────────────────────────────────────────────


def test_the_package_holds_the_settings_the_workspace_the_memories_and_the_token(company):
    company.store.record(text="Ship on Fridays.", layer="workspace", workspace_id=company.shop, recorded_by="ada",
                         stated_by_owner=False, source_kind="conversation")
    package = company.make()
    folder = package.folder
    assert (folder / "agent" / "config.yaml").read_text(encoding="utf-8").startswith("model:")
    assert (folder / "agent" / "SOUL.md").read_text(encoding="utf-8") == "I am ada.\n"
    assert (folder / "workspace" / "readme.md").read_text(encoding="utf-8") == "# The shop\n"
    assert [m["text"] for m in json.loads((folder / "memories.json").read_text(encoding="utf-8"))["memories"]] == [
        "Ship on Fridays."]
    assert (folder / "token").read_text(encoding="utf-8") == company.token
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["agent"] == "ada" and manifest["token_kind"] == "credits" and manifest["company_memory"] is False
    assert sorted(manifest["files"]) == sorted(package.files)
    assert "workspace/readme.md" in package.files and "token" in package.files


def test_the_package_folder_must_not_exist_yet(company):
    into = company.base / "out" / "package"
    into.mkdir(parents=True)
    with pytest.raises(pack.Refused):
        company.make(into)


@pytest.mark.parametrize("where", ["workspace", "data", "home"])
def test_the_package_is_never_made_inside_the_workspace_the_data_folder_or_an_agents_home(company, where):
    inside = {"workspace": company.folder, "data": company.data / "joybot", "home": company.homes["bo"]}[where]
    with pytest.raises(pack.Refused):
        company.make(inside / "package")
    assert not (inside / "package").exists()


@pytest.mark.parametrize("token", ["", "two words", "line\nbreak", "x" * 5000, None], ids=["empty", "space", "newline", "long", "none"])
def test_a_token_that_is_not_one_plain_line_is_refused(company, token):
    with pytest.raises(pack.Refused):
        company.make(token=token)


def test_a_token_kind_other_than_key_or_credits_is_refused(company):
    with pytest.raises(pack.Refused):
        company.make(token_kind="password")


def test_a_token_that_is_a_vault_value_is_refused(company):
    value = company.vault("jf-cloud-" + made_up(40))
    with pytest.raises(pack.Refused, match="alone"):
        company.make(token=value)
    assert not (company.base / "out" / "package").exists()


def test_a_token_taken_from_a_plan_sign_in_is_refused(company):
    tokens = company.sign_in()
    with pytest.raises(pack.Refused, match="alone"):
        company.make(token=tokens["refresh_token"])
    with pytest.raises(pack.Refused, match="alone"):
        company.make(token=tokens["refresh_token"][3:30])  # a piece of one


def test_without_the_vaults_match_call_nothing_is_made(company):
    with pytest.raises(pack.Refused):
        company.make(vault_match=None)
    assert not (company.base / "out" / "package").exists()


def test_a_vault_that_cannot_be_asked_makes_nothing(company):
    def broken(_text):
        raise OSError("the Vault is locked")

    with pytest.raises(pack.Refused):
        company.make(vault_match=broken)
    assert not (company.base / "out" / "package").exists()


def test_an_agent_outside_the_workspace_is_refused(company):
    with pytest.raises(pack.Refused):
        company.make(agent_id="bo")


def test_an_agent_that_does_not_exist_is_refused(company):
    with pytest.raises(pack.Refused):
        company.make(agent_id="nobody")


def test_a_reader_of_the_workspace_may_have_its_package(company):
    company.store.set_readers(company.shop, ["bo"])
    package = company.make(agent_id="bo")
    assert (package.folder / "agent" / "SOUL.md").read_text(encoding="utf-8") == "I am bo.\n"


# ── a Vault value, wherever it is planted, is nowhere in the package ────────────────────────


def test_a_vault_value_in_the_settings_a_file_a_memory_and_an_environment_line_is_nowhere(company):
    value = company.vault()
    write(company.homes["ada"] / "config.yaml",
          "model:\n  default: model-of-ada\n"
          f"display:\n  motto: {value}\n"  # a plain name: only the Vault finds it
          f"mcp_servers:\n  files:\n    command: run-files\n    env:\n      FILES_LOGIN: {value}\n")
    write(company.homes["ada"] / ".env", f"OPENROUTER_API_KEY={value}\n")
    write(company.folder / "notes" / "todo.txt", f"remember {value} for the bank\n")
    write(company.folder / "coded.txt", "blob " + base64.b64encode(b"x" + value.encode()).decode() + "\n")
    company.store.record(text=f"The door code is {value}.", layer="workspace", workspace_id=company.shop,
                         recorded_by="ada", stated_by_owner=False, source_kind="conversation")
    company.store.record(text="Ship on Fridays.", layer="workspace", workspace_id=company.shop, recorded_by="ada",
                         stated_by_owner=False, source_kind="conversation")
    package = company.make()
    assert_nowhere(package.folder, value)
    settings = (package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")
    assert "model-of-ada" in settings and "run-files" in settings
    assert left(package, "agent/config.yaml › display › motto")
    assert left(package, "agent/config.yaml › mcp_servers › files › env")
    assert left(package, "agent/.env")
    assert left(package, "workspace/notes/todo.txt") and left(package, "workspace/coded.txt")
    texts = [m["text"] for m in json.loads((package.folder / "memories.json").read_text(encoding="utf-8"))["memories"]]
    assert texts == ["Ship on Fridays."]
    assert [one for one in package.left_out if one.what.startswith("memory ")]
    assert (package.folder / "workspace" / "readme.md").exists()


def test_a_vault_value_in_utf16_text_is_nowhere(company):
    value = company.vault()
    (company.folder / "wide.txt").write_bytes("﻿saved by a spreadsheet: ".encode("utf-16-le") + value.encode("utf-16-le"))
    package = company.make()
    assert_nowhere(package.folder, value)
    assert left(package, "workspace/wide.txt")


def test_a_vault_value_in_the_agents_character_leaves_it_out(company):
    value = company.vault()
    write(company.homes["ada"] / "SOUL.md", f"I am ada. My bank word is {value}.\n")
    package = company.make()
    assert_nowhere(package.folder, value)
    assert left(package, "agent/SOUL.md")
    assert not (package.folder / "agent" / "SOUL.md").exists()


def test_a_vault_value_in_a_file_name_is_nowhere(company):
    value = company.vault()
    write(company.folder / "drafts" / f"{value}.txt", "hello\n")
    package = company.make()
    assert_nowhere(package.folder, value)


# ── the Agent's settings: keys, tokens and sign-ins taken out by name and by shape ──────────


def test_settings_named_like_a_secret_are_taken_out_and_named(company):
    write(company.homes["ada"] / "config.yaml",
          "model:\n  default: model-of-ada\n  api_key: plainpassword123\n  max_tokens: 4000\n"
          "providers:\n  mine:\n    base_url: https://models.example.com/v1\n    password: hunter2hunter2\n"
          "    headers:\n      X-Extra: plainheader55\n"
          "# a comment with plaincomment77 in it\n")
    package = company.make()
    settings = (package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")
    for planted in ("plainpassword123", "hunter2hunter2", "plainheader55", "plaincomment77"):
        assert planted not in settings
    assert "models.example.com" in settings and "4000" in settings
    assert left(package, "agent/config.yaml › model › api_key")
    assert left(package, "agent/config.yaml › providers › mine › password")
    assert left(package, "agent/config.yaml › providers › mine › headers")


def test_settings_shaped_like_a_key_or_sign_in_are_taken_out_whatever_their_name(company):
    key, jwt = a_key(), a_jwt()
    write(company.homes["ada"] / "config.yaml",
          f"model:\n  default: model-of-ada\n  note: {key}\nlinks:\n  - https://user:pa55word99@example.com/feed\n"
          f"  - plain\nextra:\n  bearer_of_news: fine\n  later: {jwt}\n")
    package = company.make()
    settings = (package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")
    assert key not in settings and jwt not in settings and "pa55word99" not in settings
    assert "plain" in settings
    assert left(package, "agent/config.yaml › model › note")
    assert left(package, "agent/config.yaml › extra › later")


def test_the_agents_own_record_goes_with_lines_taken_out(company):
    write(company.homes["ada"] / "profile.yaml",
          "ui_meta:\n  joybot:\n    name: Ada\n    role: Bookkeeper\n    token: plaintoken4242\n")
    package = company.make()
    record = (package.folder / "agent" / "profile.yaml").read_text(encoding="utf-8")
    assert "Bookkeeper" in record and "plaintoken4242" not in record


def test_settings_that_cannot_be_read_as_yaml_stay_and_are_named(company):
    write(company.homes["ada"] / "config.yaml", "model: [unclosed\n  key: plainsecret999\n")
    package = company.make()
    assert not (package.folder / "agent" / "config.yaml").exists()
    assert left(package, "agent/config.yaml")


def test_settings_nested_deeper_than_joyfillia_reads_stay_and_are_named(company):
    write(company.homes["ada"] / "config.yaml", "model: " + "{a: " * 80 + "plaindeep301" + "}" * 80 + "\n")
    package = company.make()
    assert not (package.folder / "agent" / "config.yaml").exists()
    assert left(package, "agent/config.yaml")[0].why == pack.WHY["settings-unreadable"]


@pytest.mark.skipif(WINDOWS, reason="a link needs the right to make one on Windows; the junction test covers it there")
def test_settings_that_are_a_link_stay_and_are_named(company):
    (company.homes["ada"] / "config.yaml").unlink()
    (company.homes["ada"] / "config.yaml").symlink_to(company.homes["bo"] / "config.yaml")
    package = company.make()
    assert not (package.folder / "agent" / "config.yaml").exists()
    assert left(package, "agent/config.yaml")
    assert_nowhere(package.folder, "model-of-bo")


def test_everything_else_in_the_agents_home_stays_and_is_named(company):
    home = company.homes["ada"]
    write(home / ".env", "SOME_KEY=plainvalue111\n")
    write(home / "auth.json", json.dumps({"credential_pool": {"x": "plainvalue222"}}))
    write(home / "memories" / "USER.md", "The Owner lives at plainvalue333.\n")
    write(home / "skills" / "mine" / "SKILL.md", "plainvalue444\n")
    write(home / "sessions" / "one.json", "plainvalue555\n")
    package = company.make()
    for planted in ("plainvalue111", "plainvalue222", "plainvalue333", "plainvalue444", "plainvalue555"):
        assert_nowhere(package.folder, planted)
    for name in (".env", "auth.json", "memories", "skills", "sessions"):
        assert left(package, f"agent/{name}"), name
    assert sorted(path for path in package.files if path.startswith("agent/")) == ["agent/SOUL.md", "agent/config.yaml"]


# ── a plan's sign-in is nowhere ─────────────────────────────────────────────────────────────


def test_a_plan_sign_in_file_and_every_token_in_it_is_nowhere(company):
    tokens = company.sign_in()
    write(company.folder / "auth.json", (company.user_home / ".codex" / "auth.json").read_text(encoding="utf-8"))
    write(company.folder / "copied" / "tokens.txt", f"refresh {tokens['refresh_token']}\n")
    write(company.folder / "coded.txt", base64.b64encode(tokens["account_id"].encode()).decode() + "\n")
    write(company.homes["ada"] / "config.yaml", f"model:\n  default: model-of-ada\nmisc:\n  thing: {tokens['account_id']}\n")
    package = company.make()
    for token in tokens.values():
        assert_nowhere(package.folder, token)
    assert left(package, "workspace/auth.json")
    assert left(package, "workspace/copied/tokens.txt") and left(package, "workspace/coded.txt")
    assert left(package, "agent/config.yaml › misc › thing")


@pytest.mark.skipif(WINDOWS, reason="a file's mode does not stop its owner reading it on Windows")
@pytest.mark.parametrize("shut", ["file", "folder"])
def test_a_plan_sign_in_that_cannot_be_read_makes_nothing(company, shut):
    path = write(company.user_home / ".codex" / "auth.json", "{}")
    company.sign_ins.append(path)
    closed = path if shut == "file" else path.parent
    os.chmod(closed, 0)
    try:
        if os.access(closed, os.R_OK):
            pytest.skip("this account reads everything (an administrator), so nothing is unreadable here")
        with pytest.raises(pack.Refused, match="sign-in"):
            company.make()
    finally:
        os.chmod(closed, 0o700)
    assert not (company.base / "out" / "package").exists()


def test_a_plan_sign_in_that_is_not_a_file_makes_nothing(company):
    folder = company.user_home / ".codex" / "auth.json"
    folder.mkdir(parents=True)
    company.sign_ins.append(folder)
    with pytest.raises(pack.Refused, match="sign-in"):
        company.make()


def test_the_plan_sign_ins_are_listed_from_joyfillias_own_folder_and_the_users(tmp_path):
    addon = tmp_path / "data" / "joybot"
    own = write(addon / "plans" / "codex" / "auth.json", "{}")
    user = tmp_path / "user"
    listed = pack.plan_sign_ins(addon, user)
    assert own.parent in listed or own in listed
    assert user / ".codex" / "auth.json" in listed
    assert user / ".claude" / ".credentials.json" in listed


# ── the Memories: this Workspace's, and Company memory only when asked ──────────────────────


def test_a_memory_of_another_workspace_and_of_the_company_is_not_there(company):
    for text, layer, workspace in (("Shop opens at nine.", "workspace", company.shop),
                                   ("Garden secret plan.", "workspace", company.garden),
                                   ("The Owner prefers tea.", "company", None)):
        company.store.record(text=text, layer=layer, workspace_id=workspace, recorded_by="owner",
                             stated_by_owner=True, source_kind="owner")
    package = company.make()
    assert_nowhere(package.folder, "Garden secret plan.")
    assert_nowhere(package.folder, "The Owner prefers tea.")
    texts = [m["text"] for m in json.loads((package.folder / "memories.json").read_text(encoding="utf-8"))["memories"]]
    assert texts == ["Shop opens at nine."]


def test_company_memory_goes_only_when_the_caller_says_so(company):
    company.store.record(text="The Owner prefers tea.", layer="company", workspace_id=None, recorded_by="owner",
                         stated_by_owner=True, source_kind="owner")
    company.store.record(text="Garden secret plan.", layer="workspace", workspace_id=company.garden,
                         recorded_by="bo", stated_by_owner=False, source_kind="conversation")
    package = company.make(company=True)
    texts = [m["text"] for m in json.loads((package.folder / "memories.json").read_text(encoding="utf-8"))["memories"]]
    assert texts == ["The Owner prefers tea."]
    assert json.loads((package.folder / "manifest.json").read_text(encoding="utf-8"))["company_memory"] is True


def test_a_memory_with_a_key_stays_and_is_named(company):
    key = a_key()
    memory = company.store.record(text=f"Use {key} for the shop.", layer="workspace", workspace_id=company.shop,
                                  recorded_by="ada", stated_by_owner=False, source_kind="conversation")
    package = company.make()
    assert_nowhere(package.folder, key)
    assert left(package, f"memory {memory.id}")


# ── the Workspace's files: no link out, no hidden store, no .env ───────────────────────────


@pytest.mark.skipif(WINDOWS, reason="a link needs the right to make one on Windows; the junction test covers it there")
def test_a_link_leading_outside_is_not_followed_and_is_named(company):
    outside = write(company.base / "elsewhere" / "theirs.txt", "plainoutside666\n")
    (company.folder / "elsewhere").symlink_to(outside.parent, target_is_directory=True)
    (company.folder / "one.txt").symlink_to(outside)
    package = company.make()
    assert_nowhere(package.folder, "plainoutside666")
    assert left(package, "workspace/elsewhere")[0].why == pack.WHY["outside"]
    assert left(package, "workspace/one.txt")[0].why == pack.WHY["outside"]


@pytest.mark.skipif(WINDOWS, reason="a link needs the right to make one on Windows")
def test_a_link_inside_the_folder_is_not_followed_either(company):
    (company.folder / "again").symlink_to(company.folder / "readme.md")
    package = company.make()
    assert left(package, "workspace/again")[0].why == pack.WHY["link"]
    assert "workspace/again" not in package.files and "workspace/readme.md" in package.files


@pytest.mark.skipif(not WINDOWS, reason="a junction exists only on Windows: run there by the orchestrator")
def test_a_junction_leading_outside_is_not_followed_and_is_named(company):
    import subprocess

    outside = write(company.base / "elsewhere" / "theirs.txt", "plainoutside777\n")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(company.folder / "elsewhere"), str(outside.parent)],
                   check=True, capture_output=True)
    package = company.make()
    assert_nowhere(package.folder, "plainoutside777")
    assert left(package, "workspace/elsewhere")[0].why == pack.WHY["outside"]


@pytest.mark.skipif(not WINDOWS, reason="a junction exists only on Windows: run there by the orchestrator")
def test_a_junction_to_another_agents_home_is_not_followed(company):
    import subprocess

    write(company.homes["bo"] / ".env", "BO_KEY=plainbo888\n")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(company.folder / "bo"), str(company.homes["bo"])],
                   check=True, capture_output=True)
    package = company.make()
    assert_nowhere(package.folder, "plainbo888")
    assert_nowhere(package.folder, "model-of-bo")


@pytest.mark.skipif(not hasattr(os, "link"), reason="no hard links here")
def test_a_hard_link_is_left_out_and_named(company):
    outside = write(company.base / "elsewhere" / "theirs.txt", "plainhard999\n")
    try:
        os.link(outside, company.folder / "theirs.txt")
    except OSError:
        pytest.skip("this disk makes no hard links")
    package = company.make()
    assert_nowhere(package.folder, "plainhard999")
    assert left(package, "workspace/theirs.txt")[0].why == pack.WHY["hard-link"]


@pytest.mark.parametrize("name", [".git", ".GIT", "GIT~1"], ids=["git", "upper", "short"])
def test_the_hidden_store_is_left_out_and_named(company, name):
    write(company.folder / name / "config", "[core]\n\tplainhistory121 = 1\n")
    write(company.folder / "sub" / ".git", "gitdir: ../.git/worktrees/sub\n")
    package = company.make()
    assert_nowhere(package.folder, "plainhistory121")
    assert left(package, f"workspace/{name}")[0].why == pack.WHY["hidden-store"]
    assert left(package, "workspace/sub/.git")[0].why == pack.WHY["hidden-store"]


def test_copies_for_sessions_are_left_out_and_named(company):
    write(company.folder / ".worktrees" / "session-0a1b2c3d" / "readme.md", "plaincopy131\n")
    package = company.make()
    assert_nowhere(package.folder, "plaincopy131")
    assert left(package, "workspace/.worktrees")


@pytest.mark.parametrize("name", [".env", ".env.local", "prod.env", "deep/.env", ".envrc"],
                         ids=["env", "local", "suffix", "deep", "envrc"])
def test_env_files_are_left_out_and_named(company, name):
    write(company.folder / name, "PLAIN=plainenv141\n")
    package = company.make()
    assert_nowhere(package.folder, "plainenv141")
    assert left(package, f"workspace/{name}")[0].why == pack.WHY["env"]


@pytest.mark.parametrize("name", [".ssh/id_ed25519", ".aws/credentials", ".npmrc", ".claude/.credentials.json"],
                         ids=["ssh", "aws", "npmrc", "claude"])
def test_credential_stores_are_left_out_by_name(company, name):
    write(company.folder / name, "plaincred151\n")
    package = company.make()
    assert_nowhere(package.folder, "plaincred151")


def test_what_the_key_check_flags_is_left_out_and_named(company):
    key = a_key()
    write(company.folder / "deploy.sh", f"curl -H 'x: {key}' https://example.com\n")
    (company.folder / "tool.bin").write_bytes(b"\x7fELF\x02\x01\x01" + bytes(range(256)) * 4)
    package = company.make()
    assert_nowhere(package.folder, key)
    assert left(package, "workspace/deploy.sh")[0].why == secretscan.SENTENCES["key"]
    assert left(package, "workspace/tool.bin")[0].why == secretscan.SENTENCES["unreadable"]


def test_the_data_folder_inside_the_workspace_is_left_out(company, tmp_path):
    """A Workspace made of a folder that holds the data folder (the Owner's whole user folder, say)."""
    store = company.store
    wide = store.create_workspace("Everything", folder=str(company.base))
    store.set_members(wide.id, ["ada"])
    write(company.homes["bo"] / ".env", "BO_KEY=plainbo161\n")
    write(company.homes["bo"] / "SOUL.md", "I am bo, plainbo171.\n")
    package = company.make(company.base.parent / f"{company.base.name}-out" / "package", workspace_id=wide.id)
    assert_nowhere(package.folder, "plainbo161")
    assert_nowhere(package.folder, "plainbo171")
    assert left(package, "workspace/data")[0].why == pack.WHY["joyfillia"]


def test_the_chief_of_staffs_package_holds_nothing_of_another_agents_home(company):
    company.store.set_members(company.shop, ["default"])
    write(company.homes["bo"] / "SOUL.md", "I am bo, plainbo181.\n")
    write(company.homes["bo"] / "config.yaml", "model:\n  default: plainbo191\n")
    package = company.make(agent_id="default")
    assert_nowhere(package.folder, "plainbo181")
    assert_nowhere(package.folder, "plainbo191")
    assert left(package, "agent/profiles")


def test_a_workspace_inside_the_data_folder_is_refused(company):
    inner = company.data / "joybot" / "inner"
    inner.mkdir(parents=True)
    wide = company.store.create_workspace("Inner", folder=str(inner))
    company.store.set_members(wide.id, ["ada"])
    with pytest.raises(pack.Refused):
        company.make(workspace_id=wide.id)


def test_too_many_files_are_refused_not_cut(company, monkeypatch):
    monkeypatch.setattr(pack, "MOST_FILES", 3)
    for one in range(5):
        write(company.folder / f"f{one}.txt", "x\n")
    with pytest.raises(pack.Refused):
        company.make()
    assert not (company.base / "out" / "package").exists()


# ── the net: what slips past a rule is caught at the end, and nothing is made ───────────────


def test_the_net_catches_a_vault_value_that_slipped_past_the_file_rule(company, monkeypatch):
    value = company.vault()
    write(company.folder / "slipped.txt", f"{value}\n")
    monkeypatch.setattr(pack, "_file_flagged", lambda *args, **kwargs: None)
    with pytest.raises(pack.Refused):
        company.make()
    assert not (company.base / "out" / "package").exists()


def test_the_net_reads_utf16_text(company, monkeypatch):
    value = company.vault()
    (company.folder / "wide.txt").write_bytes("x".encode("utf-16-be") + value.encode("utf-16-be"))
    monkeypatch.setattr(pack, "_file_flagged", lambda *args, **kwargs: None)
    with pytest.raises(pack.Refused):
        company.make()
    assert not (company.base / "out" / "package").exists()


def test_the_net_catches_a_sign_in_that_slipped_past_the_file_rule(company, monkeypatch):
    tokens = company.sign_in()
    write(company.folder / "slipped.txt", "x" + base64.b64encode(tokens["refresh_token"].encode()).decode() + "\n")
    monkeypatch.setattr(pack, "_file_flagged", lambda *args, **kwargs: None)
    with pytest.raises(pack.Refused):
        company.make()
    assert not (company.base / "out" / "package").exists()


# ── each rule removed once: its test fails ─────────────────────────────────────────────────
#
# Each case takes one rule out (as a careless change would) and shows what then leaks, or that the net then
# refuses the package. A rule whose removal changes nothing is not protected by any test.


def _without(monkeypatch, name: str, replacement) -> None:
    assert hasattr(pack, name), name
    monkeypatch.setattr(pack, name, replacement)


def test_without_the_name_rule_a_cookie_setting_leaks(company, monkeypatch):
    write(company.homes["ada"] / "config.yaml", "model:\n  cookie: plaincookie201\n")
    _without(monkeypatch, "_secret_name", lambda name, value: False)
    assert "plaincookie201" in (company.make().folder / "agent" / "config.yaml").read_text(encoding="utf-8")


def test_without_the_shape_rule_a_key_setting_leaks(company, monkeypatch):
    key = a_key()
    write(company.homes["ada"] / "config.yaml", f"model:\n  note: {key}\n")
    _without(monkeypatch, "_shaped", lambda text: False)
    assert key in (company.make().folder / "agent" / "config.yaml").read_text(encoding="utf-8")


def test_without_the_vault_rule_the_net_refuses(company, monkeypatch):
    value = company.vault()
    write(company.homes["ada"] / "config.yaml", f"model:\n  motto: {value}\n")
    _without(monkeypatch, "_holds_secret", lambda data, vault_match, sign_ins: False)
    with pytest.raises(pack.Refused):
        company.make()


def test_without_the_net_a_slipped_value_leaks(company, monkeypatch):
    value = company.vault()
    write(company.folder / "slipped.txt", f"{value}\n")
    _without(monkeypatch, "_file_flagged", lambda *args, **kwargs: None)
    _without(monkeypatch, "_net", lambda *args, **kwargs: None)
    assert (company.make().folder / "workspace" / "slipped.txt").read_text(encoding="utf-8") == f"{value}\n"


def test_without_the_settings_allow_list_the_agents_own_notes_leak(company, monkeypatch):
    write(company.homes["ada"] / "USER.md", "The Owner lives at plainvalue211.\n")
    _without(monkeypatch, "SETTINGS", {**pack.SETTINGS, "USER.md": "whole"})
    package = company.make()
    assert "plainvalue211" in (package.folder / "agent" / "USER.md").read_text(encoding="utf-8")


def test_without_the_names_rule_copies_for_sessions_leak(company, monkeypatch):
    write(company.folder / ".worktrees" / "session-0a1b2c3d" / "readme.md", "plaincopy221\n")
    _without(monkeypatch, "_left_out_by_name", lambda parts, sign_in_names: None)
    with pytest.raises(AssertionError):
        assert_nowhere(company.make().folder, "plaincopy221")


def test_without_the_names_rule_the_key_check_still_keeps_the_hidden_store_out(company, monkeypatch):
    """`.git` is left out twice: by name here, and by the key check's own LEFT_OUT."""
    write(company.folder / ".git" / "config", "plainhistory221\n")
    _without(monkeypatch, "_left_out_by_name", lambda parts, sign_in_names: None)
    package = company.make()
    assert_nowhere(package.folder, "plainhistory221")
    assert left(package, "workspace/.git/config")[0].why == pack.WHY["hidden-store"]


@pytest.mark.skipif(WINDOWS, reason="a link needs the right to make one on Windows")
def test_without_the_link_rule_a_link_outside_is_not_named_as_leading_outside(company, monkeypatch):
    """Not followed even then (the walk reads entries without following them, and `_read_plain` refuses a link),
    but no longer named for what it is: the link test fails."""
    outside = write(company.base / "elsewhere" / "theirs.txt", "plainoutside231\n")
    (company.folder / "elsewhere").symlink_to(outside.parent, target_is_directory=True)
    _without(monkeypatch, "_leads_elsewhere", lambda path, about: False)
    _without(monkeypatch, "_judged", lambda real, root, places: None)
    package = company.make()
    assert_nowhere(package.folder, "plainoutside231")
    assert left(package, "workspace/elsewhere")[0].why != pack.WHY["outside"]


def test_without_the_data_folder_rule_another_agents_home_leaks(company, monkeypatch):
    wide = company.store.create_workspace("Everything", folder=str(company.base))
    company.store.set_members(wide.id, ["ada"])
    write(company.homes["bo"] / "SOUL.md", "I am bo, plainbo241.\n")
    _without(monkeypatch, "_judged", lambda real, root, places: None)
    package = company.make(company.base.parent / f"{company.base.name}-out" / "package", workspace_id=wide.id)
    with pytest.raises(AssertionError):
        assert_nowhere(package.folder, "plainbo241")


def test_without_the_memory_rule_another_workspaces_memory_leaks(company, monkeypatch):
    company.store.record(text="Garden secret plan.", layer="workspace", workspace_id=company.garden,
                         recorded_by="bo", stated_by_owner=False, source_kind="conversation")
    _without(monkeypatch, "_memory_goes", lambda memory, workspace_id, company_memory: True)
    with pytest.raises(AssertionError):
        assert_nowhere(company.make().folder, "Garden secret plan.")
