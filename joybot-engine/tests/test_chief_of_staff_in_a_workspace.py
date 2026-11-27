"""The Chief of Staff works in a Workspace's folder as its Members do, in a Session that started there (brief 251).

Pinned through the hooks the engine calls, and through nothing else, as `test_guard_hooks.py` does: a small collector
(`Engine`) is handed to `register`, and every call goes through the callbacks it kept, merged as the engine merges
them. What the guard reads besides its arguments is set the way the engine sets it: the environment (`HERMES_HOME`,
`HERMES_KANBAN_TASK`, `TERMINAL_CWD`, `HERMES_CRON_SESSION`, `HOME`), the Agent's `config.yaml`, and a real store
written with the add-on's public classes. The Chief of Staff is the engine's first profile: its folder is the data
folder itself (`agent_id_for`), never `profiles/default`.

A Session starts with its first turn (`pre_llm_call`, `is_first_turn`), standing where the engine started it. Its
calls then name the same `session_id`. A compressed conversation goes on under a new id, which the engine tells the
add-on's memory part (`on_session_switch`, `reason="compression"`).
"""

from __future__ import annotations

import itertools
import os
import sqlite3
import sys
from contextlib import contextmanager

import pytest
from conftest import load_addon, part

vault = part("vault")
BrainStore = part("store").BrainStore
Books = part("books").Books

_ids = itertools.count(1)


class Engine:
    """What the engine keeps of `register(ctx)`, and how it runs a hook."""

    def __init__(self) -> None:
        self.hooks: list[tuple[str, object]] = []
        self.middleware: list[tuple[str, object]] = []
        self.provider = None

    def register_hook(self, name, callback, **_):
        self.hooks.append((name, callback))

    def register_middleware(self, kind, callback):
        self.middleware.append((kind, callback))

    def register_memory_provider(self, provider):
        self.provider = provider

    def run(self, hook: str, **kwargs) -> list:
        return [callback(**kwargs) for name, callback in self.hooks if name == hook]

    def tool(self, tool_name: str, args: dict, *, session: str) -> Verdict:
        """`pre_tool_call` as the engine asks it before a tool runs, in that Session."""
        n = next(_ids)
        kwargs = {"tool_name": tool_name, "args": args, "task_id": "", "session_id": session,
                  "tool_call_id": f"c_251_{n}", "turn_id": f"t_251_{n}", "api_request_id": "", "middleware_trace": [],
                  "conversation_id": ""}
        return Verdict.merged(self.run("pre_tool_call", **kwargs), args)

    def first_turn(self, session: str, *, parent: str = "") -> list:
        """`pre_llm_call` for a Session's first turn, as the engine asks it (`agent/turn_context.py`)."""
        n = next(_ids)
        return self.run("pre_llm_call", session_id=session, task_id="", turn_id=f"t_251_{n}", user_message="Hello",
                        conversation_history=[], is_first_turn=True, model="m", platform="", parent_session_id=parent,
                        sender_id="")


class Verdict:
    """The engine's reading of what the `pre_tool_call` callbacks answered (`plugins.py:1139-1172`)."""

    def __init__(self, kind: str, message: str | None) -> None:
        self.kind, self.message = kind, message

    @classmethod
    def merged(cls, answers: list, args: dict) -> Verdict:
        first_approve = None
        for answer in answers:
            if not isinstance(answer, dict):
                continue
            action = answer.get("action")
            message = answer.get("message") if isinstance(answer.get("message"), str) and answer.get("message") else None
            if action == "block" and message:
                return cls("refuse", message)
            if action == "approve" and first_approve is None:
                first_approve = message
        if first_approve is not None:
            return cls("ask", first_approve)
        return cls("go", None)

    def same_as(self, other: Verdict) -> bool:
        """The same answer, but for the number each card is given on the Approvals list ("Request 2")."""
        return (self.kind, _unnumbered(self.message)) == (other.kind, _unnumbered(other.message))

    def __repr__(self) -> str:
        return f"Verdict({self.kind!r}, {self.message!r})"


def _unnumbered(message: str | None) -> list[str]:
    return [line for line in (message or "").splitlines() if not line.startswith("Request ")]


# ── the world: a data folder, the Chief of Staff and two other Agents, two Workspaces ──────────────────────────────


class World:
    def __init__(self, root, tmp_path, monkeypatch):
        self.root, self.monkeypatch = root, monkeypatch
        self.store_folder = root / "joybot"
        self.home = tmp_path / "person"
        self.bakery = self.home / "Documents" / "Bakery"
        self.cakes = self.home / "Documents" / "Kigali Cakes"  # a new Workspace: nobody was added to it
        self.notes = self.bakery / "brain"
        self.skills = self.bakery / ".agents" / "skills"
        self.out = tmp_path / "elsewhere"
        for folder in (self.notes, self.bakery / "site", self.skills, self.cakes, self.out):
            folder.mkdir(parents=True)
        (self.notes / ".joyfillia-notes").write_bytes(b"notes\n")
        (self.notes / "Prices.md").write_bytes(b"- A cake is 5000.\n")
        (self.bakery / "site" / "index.html").write_bytes(b"<p>cakes</p>\n")
        (self.bakery / "site" / "menu.pdf").write_bytes(b"pdf\n")
        (self.skills / "bake.md").write_bytes(b"# Bake\n")
        (self.cakes / "index.html").write_bytes(b"<p>Kigali</p>\n")
        for agent in ("frank", "gina"):
            (root / "profiles" / agent).mkdir(parents=True)
        with self.books() as books:
            store = books.store
            self.workspace = store.create_workspace("Bakery", folder=str(self.bakery))
            store.set_members(self.workspace.id, ["frank"])
            self.new_workspace = store.create_workspace("Kigali Cakes", folder=str(self.cakes))
        self.stand(self.home)
        self.home_is(self.home)
        self.chief()
        for name in ("HERMES_KANBAN_TASK", "HERMES_CRON_SESSION"):
            monkeypatch.delenv(name, raising=False)

    # the environment, as the engine sets it

    def chief(self) -> None:
        """The Chief of Staff: the engine's first profile, whose folder is the data folder itself."""
        self.monkeypatch.setenv("HERMES_HOME", str(self.root))

    def agent(self, name: str) -> None:
        self.monkeypatch.setenv("HERMES_HOME", str(self.root / "profiles" / name))

    def stand(self, folder) -> None:
        self.monkeypatch.setenv("TERMINAL_CWD", str(folder))

    def home_is(self, home) -> None:
        self.monkeypatch.setenv("HOME", str(home))
        self.monkeypatch.delenv("USERPROFILE", raising=False)
        if os.path.expanduser("~") != str(home):
            self.monkeypatch.setenv("USERPROFILE", str(home))

    def in_task(self, task: str) -> None:
        self.monkeypatch.setenv("HERMES_KANBAN_TASK", task)

    def in_loop_run(self) -> None:
        self.monkeypatch.setenv("HERMES_CRON_SESSION", "1")

    def chiefs_approvals_off(self) -> None:
        (self.root / "config.yaml").write_bytes(b'approvals:\n  mode: "off"\n')

    @contextmanager
    def books(self):
        store = BrainStore(self.store_folder)
        try:
            yield Books(store)
        finally:
            store.close()


@pytest.fixture
def world(root, tmp_path, monkeypatch) -> World:
    return World(root, tmp_path, monkeypatch)


@pytest.fixture
def engine(world) -> Engine:
    collector = Engine()
    load_addon().register(collector)
    return collector


def started_in(world: World, engine: Engine, folder) -> str:
    """A new Session whose first turn stands in `folder`; its id. It goes on standing there."""
    session = f"s_251_{next(_ids)}"
    world.stand(folder)
    assert all(not (isinstance(said, dict) and said.get("action") == "block") for said in engine.first_turn(session))
    return session


def write(path, text: str = "pies") -> tuple[str, dict]:
    return "write_file", {"path": str(path), "content": text}


def not_a_member(workspace: str) -> str:
    return f'is in the folder of the Workspace "{workspace}", or holds it, and this Agent is not a Member of it'


NOTES_WORDS = "Joyfillia writes those notes from the Brain, so an Agent does not change them"
SKILLS_WORDS = "An Agent wants to change the skills of this folder"


# ── in a Session started in the Workspace: as a Member ───────────────────────────────────────────────────────────


def test_in_a_new_workspace_the_chief_of_staff_writes_a_file_with_no_card(world, engine):
    session = started_in(world, engine, world.cakes)
    assert engine.tool(*write(world.cakes / "about.html"), session=session).kind == "go"
    assert engine.tool(*write(world.cakes / "index.html"), session=session).kind == "go"


def test_in_a_new_workspace_the_chief_of_staff_patches_a_file_with_no_card(world, engine):
    session = started_in(world, engine, world.cakes)
    patch = {"mode": "replace", "path": str(world.cakes / "index.html"), "old_string": "Kigali", "new_string": "Cakes"}
    assert engine.tool("patch", patch, session=session).kind == "go"


def test_in_a_new_workspace_the_chief_of_staff_runs_a_command_that_writes_there_with_no_card(world, engine):
    session = started_in(world, engine, world.cakes)
    assert engine.tool("terminal", {"command": "echo hello > page.html"}, session=session).kind == "go"


def test_outside_the_folder_the_chief_of_staff_gets_the_card_a_member_gets(world, engine):
    session = started_in(world, engine, world.bakery)
    chiefs = engine.tool(*write(world.out / "x.txt"), session=session)
    world.agent("frank")
    members = engine.tool(*write(world.out / "x.txt"), session=f"s_251_{next(_ids)}")
    assert chiefs.kind == "ask" and chiefs.same_as(members)


def test_a_workspaces_notes_are_refused_to_the_chief_of_staff_as_to_a_member(world, engine):
    session = started_in(world, engine, world.bakery)
    chiefs = engine.tool(*write(world.notes / "Prices.md"), session=session)
    world.agent("frank")
    members = engine.tool(*write(world.notes / "Prices.md"), session=f"s_251_{next(_ids)}")
    assert chiefs.kind == "refuse" and NOTES_WORDS in chiefs.message and chiefs.same_as(members)


def test_a_workspaces_skills_are_asked_about_for_the_chief_of_staff_as_for_a_member(world, engine):
    session = started_in(world, engine, world.bakery)
    chiefs = engine.tool(*write(world.skills / "bake.md", "# Bake fast"), session=session)
    world.agent("frank")
    members = engine.tool(*write(world.skills / "bake.md", "# Bake fast"), session=f"s_251_{next(_ids)}")
    assert chiefs.kind == "ask" and SKILLS_WORDS in chiefs.message and chiefs.same_as(members)


def test_a_helper_of_a_session_started_in_the_workspace_works_there_as_its_parent(world, engine):
    parent = started_in(world, engine, world.bakery)
    helper = f"s_251_{next(_ids)}"
    engine.first_turn(helper, parent=parent)
    assert engine.tool(*write(world.bakery / "site" / "index.html"), session=helper).kind == "go"


def test_a_compressed_session_goes_on_where_it_started(world, engine):
    session = started_in(world, engine, world.cakes)
    memory = load_addon().BrainProvider()
    memory.initialize(session, hermes_home=str(world.root), agent_context="primary", platform="desktop")
    memory.wait_for_credits()
    memory.wait_for_notice()
    try:
        memory.on_session_switch(f"{session}-after", parent_session_id=session, reset=False, reason="compression")
    finally:
        memory.shutdown()
    assert engine.tool(*write(world.cakes / "about.html"), session=f"{session}-after").kind == "go"


# ── everywhere else: as today ────────────────────────────────────────────────────────────────────────────────────


def test_from_a_conversation_not_started_in_the_workspace_the_chief_of_staff_is_refused(world, engine):
    session = started_in(world, engine, world.home)
    world.stand(world.cakes)  # a `cd` into the Workspace's folder
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_conversation_whose_start_was_never_seen_is_refused(world, engine):
    world.stand(world.cakes)  # a Session that began before this rule, or whose first turn was not seen
    verdict = engine.tool(*write(world.cakes / "index.html"), session=f"s_251_{next(_ids)}")
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_session_switched_to_for_another_reason_than_compression_does_not_carry_where_it_started(world, engine):
    session = started_in(world, engine, world.cakes)
    memory = load_addon().BrainProvider()
    memory.initialize(session, hermes_home=str(world.root), agent_context="primary", platform="desktop")
    memory.wait_for_credits()
    memory.wait_for_notice()
    try:
        memory.on_session_switch(f"{session}-branch", parent_session_id=session, reset=False, reason="branch")
    finally:
        memory.shutdown()
    verdict = engine.tool(*write(world.cakes / "index.html"), session=f"{session}-branch")
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_helper_whose_own_first_turn_stands_in_another_workspace_is_held_as_its_parent(world, engine):
    parent = started_in(world, engine, world.bakery)
    helper = f"s_251_{next(_ids)}"
    world.stand(world.cakes)
    engine.first_turn(helper, parent=parent)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=helper)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_session_started_in_one_workspace_is_refused_a_file_of_another(world, engine):
    session = started_in(world, engine, world.bakery)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_in_a_task_the_chief_of_staff_is_refused_as_today(world, engine):
    session = started_in(world, engine, world.cakes)
    world.in_task(f"t_251_{next(_ids)}")
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_in_a_loops_run_the_chief_of_staff_is_refused_as_today(world, engine):
    session = started_in(world, engine, world.cakes)
    world.in_loop_run()
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_with_approvals_off_the_chief_of_staff_is_refused_as_today(world, engine):
    session = started_in(world, engine, world.cakes)
    world.chiefs_approvals_off()
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


@pytest.mark.parametrize("where", ["new", "bakery"])
def test_another_agent_that_is_no_member_is_refused_as_today(world, engine, where):
    world.agent("gina")
    folder = world.cakes if where == "new" else world.bakery
    session = started_in(world, engine, folder)
    path = folder / "index.html" if where == "new" else folder / "site" / "index.html"
    verdict = engine.tool(*write(path), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes" if where == "new" else "Bakery") in verdict.message


def test_a_file_of_the_workspace_sent_to_a_chat_is_still_refused(world, engine):
    session = started_in(world, engine, world.bakery)
    message = f"MEDIA:{world.bakery / 'site' / 'menu.pdf'}"
    verdict = engine.tool("send_message", {"target": "telegram", "message": message}, session=session)
    assert verdict.kind == "refuse"
    assert "the file menu.pdf is a file of a Workspace this Agent is not part of" in verdict.message


def test_the_vault_is_refused_as_today(world, engine):
    session = started_in(world, engine, world.bakery)
    verdict = engine.tool("read_file", {"path": str(vault.folder_of(world.root) / "entries.json")}, session=session)
    assert verdict.kind == "refuse" and "The Vault's files are Joyfillia's own" in verdict.message


@pytest.mark.parametrize("where", ["the store", "another Agent's keys"])
def test_joyfillias_own_places_are_refused_as_today(world, engine, where):
    session = started_in(world, engine, world.bakery)
    path = world.store_folder / "brain.db" if where == "the store" else world.root / "profiles" / "frank" / ".env"
    verdict = engine.tool(*write(path), session=session)
    assert verdict.kind == "refuse" and "that is Joyfillia's own records, keys or switches" in verdict.message


def test_with_the_store_not_the_one_kept_the_call_is_refused(world, engine):
    session = started_in(world, engine, world.cakes)
    for kept in world.store_folder.glob("brain.db*"):
        kept.unlink()
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse"


# ── where a Session started is kept once, at its first turn, whatever stood in the way (review 255) ───────────────


def test_a_conversation_started_on_home_whose_history_is_emptied_in_a_workspaces_folder_is_still_refused(world, engine):
    session = started_in(world, engine, world.home)
    world.stand(world.cakes)  # the Agent moves into the Workspace's folder
    assert engine.tool(*write(world.cakes / "index.html"), session=session).kind == "refuse"
    engine.first_turn(session)  # the Owner edits or regenerates the first message: same Session, history emptied
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_second_first_turn_in_another_workspace_does_not_move_the_start(world, engine):
    session = started_in(world, engine, world.cakes)
    world.stand(world.bakery)
    engine.first_turn(session)
    verdict = engine.tool(*write(world.bakery / "site" / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Bakery") in verdict.message
    world.stand(world.cakes)
    assert engine.tool(*write(world.cakes / "index.html"), session=session).kind == "go"


def test_a_conversation_begun_in_a_loops_run_does_not_carry_its_folder_as_its_start(world, engine):
    world.in_loop_run()
    session = started_in(world, engine, world.cakes)
    world.monkeypatch.delenv("HERMES_CRON_SESSION")  # the same Session, now where somebody watches
    engine.first_turn(session)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_conversation_begun_with_approvals_off_does_not_carry_its_folder_as_its_start(world, engine):
    world.chiefs_approvals_off()
    session = started_in(world, engine, world.cakes)
    (world.root / "config.yaml").unlink()  # approvals on again
    engine.first_turn(session)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_tasks_first_turn_keeps_no_workspace_as_its_start(world, engine):
    world.in_task(f"t_251_{next(_ids)}")
    session = started_in(world, engine, world.cakes)
    world.monkeypatch.delenv("HERMES_KANBAN_TASK")  # the same Session id, outside the Task
    engine.first_turn(session)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_a_first_turn_held_by_light_mode_still_keeps_where_it_started(world, engine):
    part("attach").write_light_mode(world.root, True, memory_gb=16)
    started_in(world, engine, world.home)  # another Session of the Chief of Staff takes its one place
    held = f"s_251_{next(_ids)}"
    world.stand(world.cakes)
    [answer] = [said for said in engine.first_turn(held) if said is not None]
    assert answer["action"] == "block"  # the light-mode wait: this turn does not start
    assert engine.tool(*write(world.cakes / "index.html"), session=held).kind == "go"


def test_a_start_whose_row_cannot_be_written_is_still_kept_by_this_program_and_not_taken_later(world, engine):
    store_class = part("store").BrainStore
    counted = store_class.counted

    def refusing(self, work, **kwargs):
        raise OSError("the store will not take this row")

    world.monkeypatch.setattr(store_class, "counted", refusing)
    session = started_in(world, engine, world.cakes)  # the turn goes on; the row is not written
    world.monkeypatch.setattr(store_class, "counted", counted)
    assert engine.tool(*write(world.cakes / "index.html"), session=session).kind == "go"
    world.stand(world.bakery)
    engine.first_turn(session)  # a later first turn writes the start this program kept, not this folder
    verdict = engine.tool(*write(world.bakery / "site" / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Bakery") in verdict.message


# ── a Session with no row never takes a start later (review 258) ──────────────────────────────────────────────────


def later_turn(engine: Engine, session: str) -> list:
    """`pre_llm_call` for a turn that is not a Session's first: its history holds earlier messages."""
    n = next(_ids)
    return engine.run("pre_llm_call", session_id=session, task_id="", turn_id=f"t_251_{n}", user_message="Go on",
                      conversation_history=[{"role": "user", "content": "Hello"}], is_first_turn=False, model="m",
                      platform="", parent_session_id="", sender_id="")


def restart() -> None:
    """What a restart of the engine's program empties: what it kept of where Sessions started. It is reached where the
    add-on shares it between its copies in one program (`sys.modules["joyfillia_session_children"]`, `starts`)."""
    sys.modules["joyfillia_session_children"].starts.clear()


def emptied_in_cakes_is_refused(world: World, engine: Engine, session: str) -> None:
    """The Owner edits or regenerates the first message while the Agent stands in Kigali Cakes: still refused."""
    world.stand(world.cakes)
    engine.first_turn(session)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=session)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message


def test_written_once_holds_after_a_restart(world, engine):
    session = started_in(world, engine, world.home)
    restart()
    emptied_in_cakes_is_refused(world, engine, session)


def test_road_a_a_conversation_opened_before_this_change_keeps_no_workspace_at_its_next_turn(world, engine):
    session = f"s_251_{next(_ids)}"  # its first turn was before the change: no row, nothing kept
    world.stand(world.cakes)
    later_turn(engine, session)
    emptied_in_cakes_is_refused(world, engine, session)


def test_road_b_a_first_turn_whose_books_will_not_open_keeps_where_it_stood(world, engine):
    session = f"s_251_{next(_ids)}"
    store_class = part("store").BrainStore
    opening = store_class.__init__

    def will_not_open(self, *args, **kwargs):
        raise OSError("the records will not open")

    world.monkeypatch.setattr(store_class, "__init__", will_not_open)
    engine.first_turn(session)  # on Home; held, as every rule is when the books will not open
    world.monkeypatch.setattr(store_class, "__init__", opening)
    later_turn(engine, session)
    emptied_in_cakes_is_refused(world, engine, session)


def test_a_session_whose_first_turn_could_not_open_the_books_in_a_workspace_works_there_from_its_next_turn(world, engine):
    session = f"s_251_{next(_ids)}"
    store_class = part("store").BrainStore
    opening = store_class.__init__

    def will_not_open(self, *args, **kwargs):
        raise OSError("the records will not open")

    world.stand(world.cakes)
    world.monkeypatch.setattr(store_class, "__init__", will_not_open)
    engine.first_turn(session)
    world.monkeypatch.setattr(store_class, "__init__", opening)
    later_turn(engine, session)  # "send it again"
    assert engine.tool(*write(world.cakes / "index.html"), session=session).kind == "go"


def test_road_c_a_store_read_that_fails_at_the_first_turn_still_leaves_no_workspace(world, engine):
    session = f"s_251_{next(_ids)}"
    books_class = part("books").Books
    reading = books_class.setting

    def unread(self, key):
        raise sqlite3.OperationalError("disk I/O error")

    world.monkeypatch.setattr(books_class, "setting", unread)
    engine.first_turn(session)  # on Home
    world.monkeypatch.setattr(books_class, "setting", reading)
    later_turn(engine, session)
    emptied_in_cakes_is_refused(world, engine, session)


def test_road_d_a_first_turn_whose_folder_cannot_be_told_keeps_no_workspace(world, engine):
    import tools.file_tools_paths as engine_paths

    session = f"s_251_{next(_ids)}"
    root = engine_paths._authoritative_workspace_root

    def untold(task_id="default"):
        raise OSError("the folder cannot be told")

    world.stand(world.cakes)
    world.monkeypatch.setattr(engine_paths, "_authoritative_workspace_root", untold)
    engine.first_turn(session)
    world.monkeypatch.setattr(engine_paths, "_authoritative_workspace_root", root)
    emptied_in_cakes_is_refused(world, engine, session)


def test_road_e_a_row_a_busy_store_would_not_take_is_written_at_the_next_turn_and_outlives_a_restart(world, engine):
    session = f"s_251_{next(_ids)}"
    other = sqlite3.connect(world.store_folder / "brain.db", timeout=0)
    try:
        other.execute("BEGIN IMMEDIATE")  # a second writer holds the records through the first message
        engine.first_turn(session)  # on Home
    finally:
        other.rollback()
        other.close()
    later_turn(engine, session)
    restart()
    emptied_in_cakes_is_refused(world, engine, session)


def test_a_later_turn_the_busy_store_would_not_take_still_keeps_no_workspace(world, engine):
    session = f"s_251_{next(_ids)}"  # its first turn was before the change: no row, nothing kept (review 260, finding 1)
    other = sqlite3.connect(world.store_folder / "brain.db", timeout=0)
    try:
        other.execute("BEGIN IMMEDIATE")  # a second writer holds the records through the later message
        later_turn(engine, session)
    finally:
        other.rollback()
        other.close()
    emptied_in_cakes_is_refused(world, engine, session)


def test_a_helpers_own_first_turn_that_names_no_parent_does_not_choose_its_start(world, engine):
    parent = started_in(world, engine, world.home)
    helper = f"s_251_{next(_ids)}"
    engine.first_turn(helper, parent=parent)
    world.stand(world.cakes)
    engine.first_turn(helper)  # reopened as a conversation of its own: no parent named (review 260, finding 2)
    verdict = engine.tool(*write(world.cakes / "index.html"), session=helper)
    assert verdict.kind == "refuse" and not_a_member("Kigali Cakes") in verdict.message

def test_road_f_a_branch_keeps_no_workspace_at_its_first_turn_seen(world, engine):
    branch = f"s_251_{next(_ids)}"  # a new id with the history copied: the engine calls none of its turns first
    world.stand(world.cakes)  # the folder the conversation it came from had moved to
    later_turn(engine, branch)
    emptied_in_cakes_is_refused(world, engine, branch)


def test_a_session_that_starts_in_a_workspace_keeps_it_through_its_later_turns_and_a_restart(world, engine):
    session = started_in(world, engine, world.cakes)
    later_turn(engine, session)
    restart()
    later_turn(engine, session)
    assert engine.tool(*write(world.cakes / "index.html"), session=session).kind == "go"


def test_written_once_holds_when_two_programs_read_no_row_at_once(world, engine):
    """Two programs of the engine at once (the engine and its child for turns): this one read no row just before the
    other's row landed. The store's own "once" decides: the row already there is never replaced."""
    session = started_in(world, engine, world.home)  # the other program's row: no Workspace
    restart()  # this program kept nothing of that first turn
    books_class = part("books").Books
    reading = books_class.setting
    late = {f"session_started_in:{session}"}

    def read_before_the_other_wrote(self, key):
        if key in late:
            late.discard(key)
            return None
        return reading(self, key)

    world.monkeypatch.setattr(books_class, "setting", read_before_the_other_wrote)
    emptied_in_cakes_is_refused(world, engine, session)
