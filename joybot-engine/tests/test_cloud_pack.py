"""What is sent to a cloud computer (stage 8, phase 5): an allow-list, with a search for every Vault value and
every plan sign-in behind it. Every value here is made up at test time; none is real, and no test prints one.
Nothing is sent anywhere: the package is a folder under the test's own temporary folder."""

from __future__ import annotations

import base64
import json
import os
import secrets
import shutil
import string
import sys
from pathlib import Path
from urllib.parse import quote

import pytest

from conftest import part

pack = part("cloud_pack")
store_part = part("store")
vault_part = part("vault")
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
        self.user_home = base / "Users" / "marigold"
        self.token = "jf-cloud-" + made_up(40)
        self.secrets: list[str] = []
        self.sign_ins: list[Path] = []

    def vault(self, value: str | None = None) -> str:
        """A value kept in the Vault: a row of the store and a file the Vault's own reader opens (the stand-in for
        Windows' protection, `scrambled`)."""
        value = value or a_vault_value()
        self.secrets.append(value)
        file = secrets.token_hex(16) + ".vault"
        folder = Path(self.store.folder) / vault_part.FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file).write_bytes(scrambled(json.dumps({"value": value}).encode("utf-8"), protect=True))
        name = f"Entry {len(self.secrets)}"
        self.store.write(lambda db: db.execute(
            "INSERT INTO vault_entries (name, command_name, kind, host, file, added_at, changed_at)"
            " VALUES (?, ?, 'key', NULL, ?, 'now', 'now')", (name, vault_part.command_name(name), file)))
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
                         token=self.token, token_kind="credits", sign_ins=self.sign_ins, user_home=self.user_home)
        arguments.update(given)
        return pack.make(into, **arguments)


def scrambled(data: bytes, *, protect: bool) -> bytes:
    """The stand-in for Windows' data protection (`vault._crypt`): what is on disk is not the value."""
    return bytes(byte ^ 0x5A for byte in data)


@pytest.fixture
def company(tmp_path, monkeypatch):
    """A Company whose Vault is the real one (`vault.Vault(store).match`, the only way `make` reaches a Vault; no
    argument of `make` can give it one), with Windows' protection replaced by a stand-in."""
    made = Company(tmp_path)
    monkeypatch.setattr(vault_part, "_crypt", scrambled)
    vault_part._ASKED.clear()
    yield made
    made.store.close()
    vault_part._ASKED.clear()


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
    assert_refused_for_a_vault_value(company, "the token", token=value)


def test_a_token_taken_from_a_plan_sign_in_is_refused(company):
    tokens = company.sign_in()
    with pytest.raises(pack.Refused, match="alone"):
        company.make(token=tokens["refresh_token"])
    with pytest.raises(pack.Refused, match="alone"):
        company.make(token=tokens["refresh_token"][3:30])  # a piece of one


def test_until_the_vault_has_its_match_call_nothing_is_made(company, monkeypatch):
    assert pack.MATCH_CALL == "asking"
    monkeypatch.delattr(vault_part.Vault, pack.MATCH_CALL)
    with pytest.raises(pack.Refused) as refused:
        company.make()
    assert str(refused.value) == pack.NO_MATCH_CALL
    assert not (company.base / "out" / "package").exists()


@pytest.mark.parametrize("name", ["vault_match", "match", "vault"])
def test_no_argument_opens_make_for_a_vault_of_its_own(company, monkeypatch, name):
    import inspect

    monkeypatch.delattr(vault_part.Vault, pack.MATCH_CALL)
    assert not [one for one in inspect.signature(pack.make).parameters if "vault" in one or "match" in one]
    with pytest.raises(TypeError):
        company.make(**{name: lambda _text: []})
    assert not (company.base / "out" / "package").exists()


def test_a_vault_that_cannot_be_asked_makes_nothing(company, monkeypatch):
    def locked(_vault, _caller):
        raise OSError("the Vault is locked")

    monkeypatch.setattr(vault_part.Vault, pack.MATCH_CALL, locked)
    with pytest.raises(pack.Refused) as refused:
        company.make()
    assert str(refused.value) == pack.NO_VAULT
    assert not (company.base / "out" / "package").exists()


def test_make_asks_the_vaults_own_call_once_as_cloud_pack_and_makes_a_package(company, monkeypatch):
    company.vault()
    real, asked, texts = vault_part.Vault.asking, [], []

    def spied(vault, caller):
        asked.append((type(vault).__name__, caller))
        opened = real(vault, caller)
        ask = opened.__class__.__call__
        monkeypatch.setattr(opened.__class__, "__call__", lambda self, text: texts.append(1) or ask(self, text))
        return opened

    monkeypatch.setattr(vault_part.Vault, "asking", spied)
    package = company.make()
    assert "workspace/readme.md" in package.files
    assert asked == [("Vault", "cloud_pack")] and texts


def test_a_workspace_of_two_thousand_small_files_is_packaged_in_one_ask(company, monkeypatch):
    company.vault()
    for number in range(2_000):
        write(company.folder / "notes" / f"{number // 100:02}" / f"note-{number}.md", f"Note {number}: ship it.\n")
    monkeypatch.setattr(vault_part, "MOST_ASKS", 1)
    package = company.make()
    assert len([one for one in package.files if one.startswith("workspace/notes/")]) == 2_000
    with pytest.raises(pack.Refused) as refused:
        company.make(company.base / "out" / "second")
    assert str(refused.value) == pack.ASKED_TOO_OFTEN


def test_a_vault_that_stopped_answering_makes_nothing_in_its_own_words(company, monkeypatch):
    value = company.vault()
    write(company.folder / "notes" / "keys.txt", "the key: " + value + "\n")
    monkeypatch.setattr(vault_part, "MOST_FINDS", 1)
    assert_refused_for_a_vault_value(company, "workspace/notes/keys.txt")
    with pytest.raises(pack.Refused) as refused:
        company.make()
    assert str(refused.value) == pack.VAULT_STOPPED


def test_a_vault_whose_value_cannot_be_read_makes_nothing(company, monkeypatch):
    company.vault()

    def refused(data: bytes, *, protect: bool) -> bytes:
        raise vault_part.NotSafe("Windows would not")

    monkeypatch.setattr(vault_part, "_crypt", refused)
    with pytest.raises(pack.Refused) as refused_make:
        company.make()
    assert str(refused_make.value) == pack.NO_VAULT
    assert not (company.base / "out" / "package").exists()


def _vault_forms(value: str) -> dict[str, str]:
    return {"reversed": value[::-1], "hex": value.encode().hex(), "percent": quote(value, safe=""),
            "split": "\n".join(value[at:at + 6] for at in range(0, len(value), 6)), "part": value[:16],
            "json": json.dumps(value)[1:-1]}


@pytest.mark.parametrize("form", sorted(_vault_forms("x" * 30)))
def test_a_vault_value_in_another_form_or_in_part_in_a_workspace_file_refuses_the_package(company, form):
    value = company.vault()
    write(company.folder / "notes" / "keys.txt", "the key: " + _vault_forms(value)[form] + "\n")
    assert_refused_for_a_vault_value(company, "workspace/notes/keys.txt")


def test_one_guess_among_many_files_refuses_the_same_way_as_one_file(company):
    """Review 188's oracle: one file per guess. Whichever file holds the value, the answer is the same sentence,
    and no package (nor a list of what was left out) exists to tell which."""
    value = company.vault("jfk" + made_up(37))
    answers = []
    for right in (3, 17):
        folder = company.folder / f"guesses-{right}"
        for number in range(20):
            letter = value[15] if number == right else "#"
            write(folder / f"guess-{number:02}.txt", value[:15] + letter + "\n")
        with pytest.raises(pack.Refused) as refused:
            company.make(company.base / "out" / f"package-{right}")
        answers.append(str(refused.value))
        assert not (company.base / "out" / f"package-{right}").exists()
        for path in folder.iterdir():
            path.unlink()
        folder.rmdir()
    assert answers == [pack.VAULT_FOUND, pack.VAULT_FOUND]
    assert "guess" not in pack.VAULT_FOUND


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


def assert_refused_for_a_vault_value(company, where: str, **given) -> None:
    """`make` refuses in the one sentence, leaves nothing, and the Vault's record (for the Owner) says where."""
    with pytest.raises(pack.Refused) as refused:
        company.make(**given)
    assert str(refused.value) == pack.VAULT_FOUND
    assert not (company.base / "out" / "package").exists()
    finds = vault_part.Vault(company.store).finds()
    assert finds and finds[0]["where"].startswith(where), finds[0]["where"] if finds else "no find"


def _plant_setting(company, value):
    write(company.homes["ada"] / "config.yaml", f"model:\n  default: {value}\n")


def _plant_file(company, value):
    write(company.folder / "notes" / "todo.txt", f"remember {value} for the bank\n")


def _plant_base64(company, value):
    write(company.folder / "coded.txt", "blob " + base64.b64encode(b"x" + value.encode()).decode() + "\n")


def _plant_memory(company, value):
    company.store.record(text=f"The door code is {value}.", layer="workspace", workspace_id=company.shop,
                         recorded_by="ada", stated_by_owner=False, source_kind="conversation")


def _plant_utf16(company, value):
    (company.folder / "wide.txt").write_bytes("\ufeffsaved by a spreadsheet: ".encode("utf-16-le")
                                              + value.encode("utf-16-le"))


def _plant_character(company, value):
    write(company.homes["ada"] / "SOUL.md", f"I am ada. My bank word is {value}.\n")


def _plant_name(company, value):
    write(company.folder / "drafts" / f"{value}.txt", "hello\n")


PLANTED = {"setting": (_plant_setting, "agent/config.yaml"), "file": (_plant_file, "workspace/notes/todo.txt"),
           "base64": (_plant_base64, "workspace/coded.txt"), "memory": (_plant_memory, "memory "),
           "utf16": (_plant_utf16, "workspace/wide.txt"), "character": (_plant_character, "agent/SOUL.md"),
           "name": (_plant_name, "a name that holds the secret itself")}


@pytest.mark.parametrize("where", sorted(PLANTED))
def test_a_vault_value_wherever_it_would_go_refuses_the_whole_package(company, where):
    value = company.vault()
    plant, place = PLANTED[where]
    plant(company, value)
    assert_refused_for_a_vault_value(company, place)
    rows = company.store.read("SELECT caller, found_at, entries FROM vault_finds")
    places = sorted((Path(company.store.folder) / vault_part.FOLDER / vault_part.PLACES).iterdir())
    assert len(rows) == 1 and len(places) == 1
    kept = repr(rows).encode("utf-8") + b"".join(one.read_bytes() for one in places)
    assert all(form not in kept for form in forms(value))


def _rooms(monkeypatch) -> list[Path]:
    """Every work folder the Vault makes for a package, as it is made."""
    rooms, workroom = [], vault_part.Vault.workroom

    def made(self):
        rooms.append(workroom(self))
        return rooms[-1]

    monkeypatch.setattr(vault_part.Vault, "workroom", made)
    return rooms


def test_a_refused_make_writes_nothing_where_an_agent_can_list_it(company, monkeypatch):
    """The package is built in the Vault's work folder, which no Agent's tool may list or read, and moved to
    `into` only whole and clean: the folder of `into`, watched at every file read of a refused make, stays empty."""
    value = company.vault()
    write(company.folder / "notes" / "todo.txt", f"remember {value} for the bank\n")
    for number in range(6):
        write(company.folder / "notes" / f"plain{number}.txt", f"plain words {number}\n")
    into = company.base / "out" / "package"
    into.parent.mkdir(parents=True, exist_ok=True)
    seen, rooms, read_plain = [], _rooms(monkeypatch), pack._read_plain

    def watched(path, most):  # the folder, and the store an Agent's tool can still read until brief 183
        seen.append((sorted(os.listdir(into.parent)), company.store.read("SELECT count(*) FROM vault_finds")))
        return read_plain(path, most)

    monkeypatch.setattr(pack, "_read_plain", watched)
    with pytest.raises(pack.Refused) as refused:
        company.make(into)
    assert str(refused.value) == pack.VAULT_FOUND
    assert len(seen) > 6 and all(one == ([], [(0,)]) for one in seen)
    assert os.listdir(into.parent) == [] and company.store.read("SELECT count(*) FROM vault_finds") == [(1,)]
    [room] = rooms
    assert room.parent == Path(company.store.folder) / vault_part.FOLDER / vault_part.WORKROOM
    data_folder = Path(company.store.folder).parent
    for tool, args in (("read_file", {"path": str(room / "manifest.json")}), ("search_files", {"path": str(room)}),
                       ("terminal", {"command": f"ls {room}"})):
        assert vault_part.tool_refusal(tool, args, data_folder=data_folder) is not None, tool
    assert not room.exists() and list(room.parent.iterdir()) == []


def test_a_clean_make_is_built_in_the_work_folder_and_moved_whole(company, monkeypatch):
    rooms = _rooms(monkeypatch)
    package = company.make()
    [room] = rooms
    assert not room.exists() and (package.folder / "manifest.json").is_file()
    assert list(room.parent.iterdir()) == []


def test_with_the_clock_held_the_steps_before_a_refusal_do_not_depend_on_which_file_hit(company, monkeypatch):
    """A guess in the third file, in the fifteenth, or in none: the same files read, the same texts asked, in the
    same order, up to the last step (refused, or made)."""
    monkeypatch.setattr(pack, "_now", lambda: 0.0)
    monkeypatch.setattr(vault_part, "_clock", lambda: 0.0)
    value = company.vault()
    filler = "plain" + "q" * (len(value) - 5)
    rooms, steps = _rooms(monkeypatch), []
    read_plain, asked = pack._read_plain, vault_part.Asking.__call__

    def spoken(path) -> str:
        path = os.fspath(path)
        return path.replace(os.fspath(rooms[-1]), "<room>") if rooms else path

    def reading(path, most):
        steps.append(("read", spoken(path)))
        return read_plain(path, most)

    def asking(self, text):
        steps.append(("ask", spoken(self.place)))
        return asked(self, text)

    monkeypatch.setattr(pack, "_read_plain", reading)
    monkeypatch.setattr(vault_part.Asking, "__call__", asking)
    runs = {}
    for hit in (3, 15, None):
        for number in range(20):
            write(company.folder / "letters" / f"{number:02}.txt", f"line {value if number == hit else filler}\n")
        steps.clear()
        try:
            company.make(company.base / "out" / "package")
            outcome = "made"
        except pack.Refused as refused:
            outcome = str(refused)
        runs[hit] = (list(steps), outcome)
        shutil.rmtree(company.base / "out" / "package", ignore_errors=True)
    assert [runs[hit][1] for hit in (3, 15, None)] == [pack.VAULT_FOUND, pack.VAULT_FOUND, "made"]
    assert len(runs[None][0]) > 40
    assert runs[3][0] == runs[15][0] == runs[None][0]


def test_a_vault_value_only_in_what_stays_by_the_allow_list_is_nowhere_and_the_package_is_made(company):
    value = company.vault()
    write(company.homes["ada"] / "config.yaml",
          "model:\n  default: model-of-ada\n"
          f"display:\n  motto: {value}\n"
          f"mcp_servers:\n  files:\n    command: run-files\n    env:\n      FILES_LOGIN: {value}\n")
    write(company.homes["ada"] / ".env", f"OPENROUTER_API_KEY={value}\n")
    package = company.make()
    assert_nowhere(package.folder, value)
    settings = (package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")
    assert "model-of-ada" in settings and "run-files" not in settings
    assert left(package, "agent/config.yaml › display") and left(package, "agent/config.yaml › mcp_servers")
    assert left(package, "agent/.env")
    assert vault_part.Vault(company.store).finds() == []


# ── the Agent's settings: only the names on the module's list, each with its kind of value ──


def test_only_the_listed_settings_go_and_everything_else_is_named(company):
    hook = "https://hooks.example.com/services/" + made_up(24)
    write(company.homes["ada"] / "config.yaml",
          "model:\n  default: anthropic/model-of-ada\n  provider: openrouter\n  base_url: https://models.example.com/v1\n"
          "toolsets:\n  - file\n  - browser\nagent:\n  max_turns: 40\n  reasoning_effort: high\n  gateway_timeout: 99\n"
          "mcp_servers:\n  files:\n    command: run-files\n    args: ['--api-key', 'plainargkey301']\n"
          "  site:\n    url: https://tools.example.com/mcp?api_key=plainquery302\n"
          "  shell:\n    command: 'curl -H \"Authorization: Bearer plainbearer303\" https://example.com'\n"
          f"hooks:\n  chat: {hook}\nnotes: the password is plainnote304\n"
          "# a comment with plaincomment305 in it\n")
    package = company.make()
    settings = (package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")
    for planted in ("plainargkey301", "plainquery302", "plainbearer303", hook, "plainnote304", "plaincomment305",
                    "run-files", "models.example.com", "gateway_timeout"):
        assert_nowhere(package.folder, planted)
    import hermes_yaml

    assert hermes_yaml.safe_load(settings) == {
        "model": {"default": "anthropic/model-of-ada", "provider": "openrouter"},
        "toolsets": ["file", "browser"], "agent": {"max_turns": 40, "reasoning_effort": "high"}}
    for place in ("model › base_url", "agent › gateway_timeout", "mcp_servers", "hooks", "notes"):
        assert left(package, f"agent/config.yaml › {place}")[0].why == pack.WHY["not-listed"], place


@pytest.mark.parametrize("value", ["two words", "https://example.com/x", ["a", "b c"], 5], ids=["space", "url", "list", "number"])
def test_a_listed_setting_with_a_value_of_another_kind_stays(company, value):
    import hermes_yaml

    write(company.homes["ada"] / "config.yaml", hermes_yaml.safe_dump({"model": {"default": value}}))
    package = company.make()
    assert left(package, "agent/config.yaml › model › default")[0].why == pack.WHY["wrong-kind"]


def test_a_listed_setting_shaped_like_a_key_stays(company):
    key = "sk-" + made_up(40)
    write(company.homes["ada"] / "config.yaml", f"model:\n  default: {key}\n")
    package = company.make()
    assert_nowhere(package.folder, key)
    # a key's run of letters and digits is no model's name: the kind rule stops it first, the shape rule second
    assert left(package, "agent/config.yaml › model › default")[0].why in (pack.WHY["wrong-kind"], pack.WHY["secret-value"])


def test_the_agents_own_record_goes_with_only_its_name_role_and_character(company):
    write(company.homes["ada"] / "profile.yaml",
          "ui_meta:\n  joybot:\n    name: Ada\n    role: Bookkeeper\n    mascot: owl\n    token: plaintoken4242\n"
          "  desktop:\n    theme: dark\n")
    package = company.make()
    record = (package.folder / "agent" / "profile.yaml").read_text(encoding="utf-8")
    assert "Bookkeeper" in record and "owl" in record and "plaintoken4242" not in record and "dark" not in record


def test_settings_that_cannot_be_read_as_yaml_stay_and_are_named(company):
    write(company.homes["ada"] / "config.yaml", "model: [unclosed\n  key: plainsecret999\n")
    package = company.make()
    assert not (package.folder / "agent" / "config.yaml").exists()
    assert left(package, "agent/config.yaml")


def test_settings_with_more_values_than_joyfillia_reads_stay_and_are_named(company, monkeypatch):
    monkeypatch.setattr(pack, "_MOST_NODES", 50)
    write(company.homes["ada"] / "config.yaml", "extra:\n" + "".join(f"  k{one}: v{one}\n" for one in range(60)))
    package = company.make()
    assert not (package.folder / "agent" / "config.yaml").exists()
    assert left(package, "agent/config.yaml")[0].why == pack.WHY["settings-unreadable"]


def test_a_setting_that_holds_itself_stays_and_is_named(company):
    write(company.homes["ada"] / "config.yaml", "extra: &loop\n  again: *loop\n")
    package = company.make()
    assert not (package.folder / "agent" / "config.yaml").exists()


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
    write(home / "USER.md", "The Owner's notes: plainvalue556.\n")
    package = company.make()
    for planted in ("plainvalue111", "plainvalue222", "plainvalue333", "plainvalue444", "plainvalue555", "plainvalue556"):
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
    assert left(package, "agent/config.yaml › misc")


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


# ── a listed name's value is checked against what that name can be (review 181, round 2) ────

HEX40 = "0123456789abcdef0123456789abcdef01234567"


@pytest.mark.parametrize("file, text, place", [
    ("config.yaml", f"model:\n  default: {HEX40}\n", "model › default"),
    ("config.yaml", f"model: {HEX40}\n", "model"),
    ("config.yaml", "model:\n  provider: hunter2-xyzcorp-abcd\n", "model › provider"),
    ("config.yaml", "toolsets:\n  - file\n  - hunter2-xyzcorp-abcd\n", "toolsets"),
    ("config.yaml", "agent:\n  reasoning_effort: hunter2\n", "agent › reasoning_effort"),
    ("config.yaml", "agent:\n  max_turns: 999999\n", "agent › max_turns"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    role: token=abcd1234efgh5678\n", "ui_meta › joybot › role"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    role: see hooks.example.com/x?key=abcd\n", "ui_meta › joybot › role"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    role: the password is hunter\n", "ui_meta › joybot › role"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    role: level=3 helper\n", "ui_meta › joybot › role"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    role: see hooks.example.com/x\n", "ui_meta › joybot › role"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    name: " + "Ada " * 21 + "\n", "ui_meta › joybot › name"),
    ("profile.yaml", "ui_meta:\n  joybot:\n    mascot: abcdefghijklmnop1234\n", "ui_meta › joybot › mascot"),
], ids=["model-hex", "model-plain-hex", "provider", "toolset", "effort", "turns", "role-equals", "role-url",
        "role-password", "role-equals-only", "role-address-only", "name-long", "mascot-run"])
def test_a_listed_value_that_is_not_what_its_name_can_be_stays(company, file, text, place):
    write(company.homes["ada"] / file, text)
    package = company.make()
    found = left(package, f"agent/{file} › {place}")
    assert found and found[0].why in (pack.WHY["wrong-kind"], pack.WHY["secret-value"]), place
    for planted in (HEX40, "hunter2-xyzcorp-abcd", "abcd1234efgh5678", "hooks.example.com", "password is", "level=3",
                    "abcdefghijklmnop1234", "999999"):
        assert_nowhere(package.folder, planted)


def test_listed_values_that_are_what_their_names_can_be_go(company):
    import hermes_yaml

    write(company.homes["ada"] / "config.yaml",
          "model:\n  default: anthropic/claude-sonnet-4.5\n  provider: openrouter\n"
          "toolsets:\n  - file\n  - browser\nagent:\n  max_turns: 40\n  reasoning_effort: high\n")
    write(company.homes["ada"] / "profile.yaml",
          "ui_meta:\n  joybot:\n    name: Ada\n    role: Bookkeeper for the shop\n    mascot: owl\n")
    package = company.make()
    assert hermes_yaml.safe_load((package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")) == {
        "model": {"default": "anthropic/claude-sonnet-4.5", "provider": "openrouter"},
        "toolsets": ["file", "browser"], "agent": {"max_turns": 40, "reasoning_effort": "high"}}
    assert hermes_yaml.safe_load((package.folder / "agent" / "profile.yaml").read_text(encoding="utf-8")) == {
        "ui_meta": {"joybot": {"name": "Ada", "role": "Bookkeeper for the shop", "mascot": "owl"}}}


# ── the key files of every home are searched (round 2) ─────────────────────────────────────


@pytest.mark.parametrize("home, file", [("default", ".env"), ("bo", ".env"), ("bo", "auth.json"),
                                        ("bo", "google_token.json")], ids=["data-env", "bo-env", "bo-auth", "bo-google"])
def test_a_key_of_any_home_is_nowhere_and_is_refused_as_the_token(company, home, file):
    value = "otherkey" + made_up(16)
    text = f"SOME_PROVIDER_KEY={value}\n" if file == ".env" else json.dumps({"token": value})
    write(company.homes[home] / file, text)
    write(company.folder / "pasted.txt", f"{value}\n")
    package = company.make()
    assert_nowhere(package.folder, value)
    assert left(package, "workspace/pasted.txt")[0].why == pack.WHY["found"]
    with pytest.raises(pack.Refused, match="alone"):
        company.make(company.base / "out2" / "package", token=value)


def test_a_short_plain_whole_value_of_a_key_file_is_nowhere(company):
    write(company.homes["bo"] / ".env", "SHOP_PASSWORD=plainpw\nHERMES_INFERENCE_PROVIDER=openrouter\n")
    write(company.folder / "pasted.txt", "it is plainpw\n")
    write(company.homes["ada"] / "config.yaml", "model:\n  provider: openrouter\n")
    package = company.make()
    assert_nowhere(package.folder, "plainpw")
    assert left(package, "workspace/pasted.txt")[0].why == pack.WHY["found"]
    assert "openrouter" in (package.folder / "agent" / "config.yaml").read_text(encoding="utf-8")


# ── the store and the data folder are one Company's (round 2) ──────────────────────────────


def test_a_store_of_another_data_folder_is_refused(company, tmp_path):
    elsewhere = store_part.BrainStore(tmp_path / "elsewhere" / "joybot")
    try:
        shop = elsewhere.create_workspace("Shop", folder=str(company.folder))
        elsewhere.set_members(shop.id, ["ada"])
        with pytest.raises(pack.Refused, match="data folder"):
            company.make(store=elsewhere, workspace_id=shop.id)
    finally:
        elsewhere.close()
    assert not (company.base / "out" / "package").exists()


# ── the two rules no test held (round 2) ───────────────────────────────────────────────────


def test_a_memory_with_a_key_on_its_page_stays_and_is_named(company):
    key = "sk-" + made_up(40)
    memory = company.store.record(text="Plain words.", layer="workspace", workspace_id=company.shop,
                                  recorded_by="ada", stated_by_owner=False, source_kind="conversation", page=key[:60])
    package = company.make()
    assert_nowhere(package.folder, key[:60])
    assert left(package, f"memory {memory.id}")[0].why == pack.WHY["memory"]


def test_the_package_inside_the_workspace_is_never_walked_into_itself(company, monkeypatch):
    """The second wall: were the refusal of a package inside the Workspace taken out, the walk still cannot walk
    into the package: it is not there while the walk runs (built in the Vault's work folder, moved at the end)."""
    monkeypatch.setattr(pack, "_place_refusal", lambda real_target, root, joyfillia: None)
    target, seen = company.folder / "out", []
    read_plain = pack._read_plain

    def watched(path, most):
        seen.append(os.path.lexists(target))
        return read_plain(path, most)

    monkeypatch.setattr(pack, "_read_plain", watched)
    package = company.make(target)
    assert seen and not any(seen)
    assert not (package.folder / "workspace" / "out").exists()


# ── other Workspaces' folders never go (review 181, finding 1) ─────────────────────────────


def test_another_workspaces_folder_inside_this_one_is_left_out_and_named(company):
    inner = company.folder / "inner"
    write(inner / "plan.md", "plaininner401\n")
    write(inner / ".worktrees" / "session-0a1b2c3d" / "copy.md", "plaininnercopy402\n")
    other = company.store.create_workspace("Inner", folder=str(inner))
    company.store.set_members(other.id, ["bo"])
    package = company.make()
    assert_nowhere(package.folder, "plaininner401")
    assert_nowhere(package.folder, "plaininnercopy402")
    assert left(package, "workspace/inner")[0].why == pack.WHY["other-workspace"]
    assert (package.folder / "workspace" / "readme.md").exists()


def test_this_workspace_inside_another_sends_nothing_of_the_other(company):
    write(company.base / "work" / "outer-notes.md", "plainouter403\n")
    outer = company.store.create_workspace("Outer", folder=str(company.base / "work"))
    company.store.set_members(outer.id, ["bo"])
    package = company.make()
    assert_nowhere(package.folder, "plainouter403")
    assert_nowhere(package.folder, "# The garden")
    assert (package.folder / "workspace" / "readme.md").read_text(encoding="utf-8") == "# The shop\n"


# ── the Agent's own keys and what was taken out of its settings are searched for (finding 3) ──


def test_a_value_of_the_agents_own_env_or_sign_in_file_is_nowhere(company):
    own_env, own_auth = "plainenvkey" + made_up(12), "pool-" + made_up(30)
    write(company.homes["ada"] / ".env", f"SOME_PROVIDER_KEY={own_env}\nPLAIN_FLAG=true\n")
    write(company.homes["ada"] / "auth.json", json.dumps({"credential_pool": {"x": [{"access_token": own_auth}]}}))
    write(company.folder / "pasted.txt", f"my key is {own_env}\n")
    write(company.folder / "pasted2.txt", f"{own_auth}\n")
    package = company.make()
    assert_nowhere(package.folder, own_env)
    assert_nowhere(package.folder, own_auth)
    assert left(package, "workspace/pasted.txt")[0].why == pack.WHY["found"]
    assert left(package, "workspace/pasted2.txt")[0].why == pack.WHY["found"]


def test_a_value_taken_out_of_the_settings_is_nowhere(company):
    secret = "plainarg" + made_up(12)
    write(company.homes["ada"] / "config.yaml",
          f"model:\n  default: model-of-ada\nmcp_servers:\n  files:\n    args: ['--api-key', '{secret}']\n")
    write(company.folder / "notes.md", f"the files tool uses {secret}\n")
    package = company.make()
    assert_nowhere(package.folder, secret)
    assert left(package, "workspace/notes.md")[0].why == pack.WHY["found"]


def test_a_short_value_of_a_secret_setting_is_nowhere(company):
    write(company.homes["ada"] / "config.yaml", "providers:\n  mine:\n    password: pw4u9x7q\n")
    write(company.folder / "notes.md", "the password is pw4u9x7q\n")
    package = company.make()
    assert_nowhere(package.folder, "pw4u9x7q")
    assert left(package, "workspace/notes.md")[0].why == pack.WHY["found"]


def test_the_agents_character_with_a_value_taken_out_of_its_settings_stays(company):
    secret = "plainarg" + made_up(12)
    write(company.homes["ada"] / "config.yaml", f"mcp_servers:\n  files:\n    args: ['--api-key', '{secret}']\n")
    write(company.homes["ada"] / "SOUL.md", f"I use {secret} for files.\n")
    package = company.make()
    assert_nowhere(package.folder, secret)
    assert left(package, "agent/SOUL.md")[0].why == pack.WHY["found"]


@pytest.mark.parametrize("where", ["env", "auth", "settings"])
def test_a_token_equal_to_one_of_the_agents_keys_is_refused(company, where):
    value = "jf-own-" + made_up(30)
    if where == "env":
        write(company.homes["ada"] / ".env", f"SOME_PROVIDER_KEY={value}\n")
    elif where == "auth":
        write(company.homes["ada"] / "auth.json", json.dumps({"key": value}))
    else:
        write(company.homes["ada"] / "config.yaml", f"providers:\n  mine:\n    api_key: {value}\n")
    with pytest.raises(pack.Refused, match="alone"):
        company.make(token=value)
    assert not (company.base / "out" / "package").exists()


def test_an_agents_key_file_that_cannot_be_read_makes_nothing(company):
    (company.homes["ada"] / ".env").mkdir()
    with pytest.raises(pack.Refused, match="key files"):
        company.make()


# ── personal data does not go in the settings (finding 4) ──────────────────────────────────


def test_the_users_name_email_home_and_computer_do_not_go(company, monkeypatch):
    monkeypatch.setattr(pack, "_computer_name", lambda: "DESKTOP-JF01")
    home = str(company.user_home)
    write(company.homes["ada"] / "config.yaml",
          "model:\n  default: model-of-ada\nagent:\n  reasoning_effort: desktop-jf01\n"
          f"user:\n  name: Marigold\n  email: marigold@example.com\nterminal:\n  cwd: {home}/projects\n")
    write(company.homes["ada"] / "profile.yaml",
          "ui_meta:\n  joybot:\n    name: Ada\n    role: Works for Marigold\n    mascot: Desktop-JF01 owl\n")
    package = company.make()
    for planted in ("marigold@example.com", home, "Works for Marigold", "desktop-jf01"):
        assert_nowhere(package.folder, planted)
    assert left(package, "agent/config.yaml › user")[0].why == pack.WHY["not-listed"]
    assert left(package, "agent/config.yaml › terminal")[0].why == pack.WHY["not-listed"]
    assert left(package, "agent/profile.yaml › ui_meta › joybot › role")[0].why == pack.WHY["personal"]
    assert left(package, "agent/config.yaml › agent › reasoning_effort")[0].why == pack.WHY["wrong-kind"]
    assert left(package, "agent/profile.yaml › ui_meta › joybot › mascot")[0].why == pack.WHY["personal"]
    assert "Ada" in (package.folder / "agent" / "profile.yaml").read_text(encoding="utf-8")


def test_the_agents_character_with_the_users_home_stays(company):
    write(company.homes["ada"] / "SOUL.md", f"I keep my notes in {company.user_home}.\n")
    package = company.make()
    assert left(package, "agent/SOUL.md")[0].why == pack.WHY["personal"]


def test_a_setting_named_after_the_user_is_not_named_in_the_list(company):
    write(company.homes["ada"] / "config.yaml", "model:\n  default: model-of-ada\nmarigold_projects: 3\n")
    package = company.make()
    assert left(package, "agent/config.yaml › …")
    assert not [one for one in package.left_out if "marigold" in one.what.casefold()]


def test_the_workspaces_own_files_go_as_they_are(company):
    write(company.folder / "marigold-cv.md", "Marigold, marigold@example.com\n")
    package = company.make()
    assert (package.folder / "workspace" / "marigold-cv.md").read_text(encoding="utf-8") == "Marigold, marigold@example.com\n"


def test_the_net_catches_personal_data_that_slipped_past_the_settings_rule(company, monkeypatch):
    write(company.homes["ada"] / "config.yaml", f"terminal:\n  cwd: {company.user_home}\n")
    monkeypatch.setattr(pack, "_kept", lambda file, value, *args, **kwargs: value)
    with pytest.raises(pack.Refused, match="personal"):
        company.make()
    assert not (company.base / "out" / "package").exists()


# ── the search has a deadline (finding 6) ──────────────────────────────────────────────────


def _clock(monkeypatch) -> None:
    import itertools

    ticks = itertools.count()
    monkeypatch.setattr(pack, "_now", lambda: float(next(ticks)))


def test_a_final_search_past_its_deadline_makes_nothing(company, monkeypatch):
    for one in range(5):
        write(company.folder / f"f{one}.txt", "x\n" * 50)
    _clock(monkeypatch)
    monkeypatch.setattr(pack, "NET_SECONDS", 3)
    with pytest.raises(pack.Refused) as refused:
        company.make()
    assert str(refused.value) == pack.TOO_SLOW
    assert not (company.base / "out" / "package").exists()


def test_the_same_package_is_made_within_the_deadline(company, monkeypatch):
    for one in range(5):
        write(company.folder / f"f{one}.txt", "x\n" * 50)
    _clock(monkeypatch)
    assert company.make().files


def test_making_a_package_past_its_whole_deadline_makes_nothing(company, monkeypatch):
    _clock(monkeypatch)
    monkeypatch.setattr(pack, "MOST_SECONDS", 3)
    with pytest.raises(pack.Refused) as refused:
        company.make()
    assert str(refused.value) == pack.TOO_SLOW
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


def test_without_the_allow_list_a_programs_arguments_leak(company, monkeypatch):
    write(company.homes["ada"] / "config.yaml", "mcp_servers:\n  files:\n    args: ['--api-key', 'plainargkey201']\n")
    _without(monkeypatch, "_kept", lambda file, value, *args, **kwargs: value)
    assert "plainargkey201" in (company.make().folder / "agent" / "config.yaml").read_text(encoding="utf-8")


def test_without_the_kind_rule_a_hook_address_leaks(company, monkeypatch):
    write(company.homes["ada"] / "profile.yaml", "ui_meta:\n  joybot:\n    role: https://hooks.example.com/plainhook202\n")
    _without(monkeypatch, "_of_kind", lambda kind, value: True)
    assert "plainhook202" in (company.make().folder / "agent" / "profile.yaml").read_text(encoding="utf-8")


def test_without_the_shape_rule_a_key_in_a_memory_leaks(company, monkeypatch):
    key = "sk-" + made_up(40)
    company.store.record(text=f"Use {key}.", layer="workspace", workspace_id=company.shop, recorded_by="ada",
                         stated_by_owner=False, source_kind="conversation")
    _without(monkeypatch, "_shaped", lambda text: False)
    assert key in (company.make().folder / "memories.json").read_text(encoding="utf-8")


def test_without_the_vault_rule_the_net_refuses(company, monkeypatch):
    value = company.vault()
    write(company.homes["ada"] / "config.yaml", f"model:\n  default: {value}\n")
    _without(monkeypatch, "_holds_secret", lambda data, search, where="": False)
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


def test_without_the_names_rule_copies_for_sessions_stay_out_by_their_real_path(company, monkeypatch):
    """Copies for Sessions are left out twice: by name, and by their real path among the places that never go."""
    write(company.folder / ".worktrees" / "session-0a1b2c3d" / "readme.md", "plaincopy221\n")
    _without(monkeypatch, "_left_out_by_name", lambda parts, sign_in_names: None)
    package = company.make()
    assert_nowhere(package.folder, "plaincopy221")
    assert left(package, "workspace/.worktrees")[0].why == pack.WHY["copies"]


def test_without_both_rules_copies_for_sessions_leak(company, monkeypatch):
    write(company.folder / ".worktrees" / "session-0a1b2c3d" / "readme.md", "plaincopy222\n")
    _without(monkeypatch, "_left_out_by_name", lambda parts, sign_in_names: None)
    _without(monkeypatch, "_judged", lambda real, root, places: None)
    with pytest.raises(AssertionError):
        assert_nowhere(company.make().folder, "plaincopy222")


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
    judged = pack._judged
    _without(monkeypatch, "_judged", lambda real, root, places: judged(
        real, root, tuple(place for place in places if place[1] != pack.WHY["joyfillia"])))
    package = company.make(company.base.parent / f"{company.base.name}-out" / "package", workspace_id=wide.id)
    with pytest.raises(AssertionError):
        assert_nowhere(package.folder, "plainbo241")


def test_without_the_memory_rule_another_workspaces_memory_leaks(company, monkeypatch):
    company.store.record(text="Garden secret plan.", layer="workspace", workspace_id=company.garden,
                         recorded_by="bo", stated_by_owner=False, source_kind="conversation")
    _without(monkeypatch, "_memory_goes", lambda memory, workspace_id, company_memory: True)
    with pytest.raises(AssertionError):
        assert_nowhere(company.make().folder, "Garden secret plan.")


def test_without_the_personal_rule_the_users_name_goes(company, monkeypatch):
    write(company.homes["ada"] / "profile.yaml", "ui_meta:\n  joybot:\n    role: Works for Marigold\n")
    _without(monkeypatch, "_personal", lambda text, search: False)
    assert "Marigold" in (company.make().folder / "agent" / "profile.yaml").read_text(encoding="utf-8")


def test_without_the_taken_values_rule_a_settings_secret_in_a_note_goes(company, monkeypatch):
    secret = "plainarg" + made_up(12)
    write(company.homes["ada"] / "config.yaml", f"mcp_servers:\n  files:\n    args: ['--api-key', '{secret}']\n")
    write(company.folder / "notes.md", f"{secret}\n")
    _without(monkeypatch, "_taken_values", lambda value, secret_place, found, count: None)
    with pytest.raises(AssertionError):
        assert_nowhere(company.make().folder, secret)


def test_without_the_own_key_files_an_env_value_in_a_note_goes(company, monkeypatch):
    own = "plainenvkey" + made_up(12)
    write(company.homes["ada"] / ".env", f"SOME_PROVIDER_KEY={own}\n")
    write(company.folder / "pasted.txt", f"{own}\n")
    _without(monkeypatch, "_key_files", lambda homes: [])
    with pytest.raises(AssertionError):
        assert_nowhere(company.make().folder, own)


# ── the net reads each file in bounded pieces (brief 340) ─────────────────────────────────────────────


def test_the_nets_read_of_a_small_file_makes_no_buffer_the_size_of_the_package_limit(tmp_path):
    import tracemalloc

    small = write(tmp_path / "note.md", "Note 1: ship it.\n")
    tracemalloc.start()
    try:
        assert pack._read_plain(str(small), pack.MOST_BYTES) == b"Note 1: ship it.\n"
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 2 * 1024 * 1024


def test_a_file_at_the_limit_is_read_and_one_byte_over_is_refused_whole(tmp_path):
    assert pack._read_plain(str(write(tmp_path / "at.txt", "x" * 10)), 10) == b"x" * 10
    with pytest.raises(pack._Skip) as over:
        pack._read_plain(str(write(tmp_path / "over.txt", "x" * 11)), 10)
    assert str(over.value) == pack.secretscan.SENTENCES["too-large"]
    assert pack._read_plain(str(write(tmp_path / "empty.txt", "")), 10) == b""


def test_a_file_that_cannot_be_read_is_skipped_as_unreadable(tmp_path):
    with pytest.raises(pack._Skip) as missing:
        pack._read_plain(str(tmp_path / "not-there.txt"), 10)
    assert str(missing.value) == pack.WHY["unreadable"]
