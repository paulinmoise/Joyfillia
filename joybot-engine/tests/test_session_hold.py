"""The hold on a Session that works on its own copy (brief 040).

The engine's folder for a Session follows its Agent's `cd`, so a Session on a copy is not held by
where its work seems to run: the first time the guard sees it in a copy made for a Session, the
Session is bound to that copy in the store, as a team's worker is bound by its Mission. From then on
it is held to that copy, and the wall watches each of its calls.

Only a real copy is taken: one git lists as the Workspace folder's copy, named by the add-on, spelled
as it is on disk and not reached through a junction. A team worker's copy is never a Session's.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from conftest import part

folder = part("folder")
guard = part("guard")
history = part("history")
copies = part("history_copies")
sessions = part("session_copies")
books_part = part("books")
BrainStore = part("store").BrainStore


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture(autouse=True)
def no_children_seen():
    """Who started whom is kept for the whole program: each test starts with none."""
    sessions._parents.clear()
    yield
    sessions._parents.clear()


@pytest.fixture
def cakes(tmp_path) -> Path:
    made = tmp_path / "Kigali Cakes"
    made.mkdir()
    (made / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


@pytest.fixture
def books(tmp_path):
    store = BrainStore(tmp_path / "data" / "joybot")
    try:
        yield books_part.Books(store)
    finally:
        store.close()


def a_session_copy(cakes: Path, books) -> Path:
    return Path(sessions.make(str(cakes), books=books, look=lambda: None, taken_in=lambda _made: None)["path"])


def spaces(cakes: Path) -> list[tuple[str, str]]:
    return [("Cakes", str(cakes))]


def link_folder(link: Path, target: Path) -> bool:
    """A junction on Windows, a link elsewhere. False when this computer will not make one."""
    try:
        if os.name == "nt":
            done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, timeout=30, check=False)
            return done.returncode == 0
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        return False


# ── which folder is a Session's copy ─────────────────────────────────────────


def test_a_real_session_copy_is_found_from_anywhere_inside_it(cakes, books):
    mine = a_session_copy(cakes, books)
    (mine / "site").mkdir()
    for base in (mine, mine / "site"):
        found = sessions.own_copy(str(base), spaces(cakes))
        assert found is not None and os.path.samefile(found, mine)


def test_the_folder_itself_and_places_outside_it_are_no_copy(cakes, books, tmp_path):
    a_session_copy(cakes, books)
    for base in (cakes, cakes / ".worktrees", tmp_path, ""):
        assert sessions.own_copy(str(base), spaces(cakes)) is None


def test_a_folder_merely_named_like_a_copy_is_not_one(cakes):
    fake = cakes / ".worktrees" / "session-0123abcd"
    fake.mkdir(parents=True)
    assert folder.session_copy(str(fake), spaces(cakes)) is not None  # the name alone looks right
    assert sessions.own_copy(str(fake), spaces(cakes)) is None  # git does not list it


def test_a_team_workers_copy_is_never_a_sessions(cakes):
    worker = copies.make_copy(str(cakes), "mission-1-1")["path"]
    assert folder.session_copy(worker, spaces(cakes)) is None
    assert sessions.own_copy(worker, spaces(cakes)) is None


def test_a_name_in_other_capitals_is_not_taken(cakes, books):
    mine = a_session_copy(cakes, books)
    shouted = mine.parent / mine.name.upper()
    assert sessions.own_copy(str(shouted), spaces(cakes)) is None
    other = cakes / ".worktrees" / "SESSION-0123ABCD"
    other.mkdir()
    assert sessions.own_copy(str(other), spaces(cakes)) is None


@pytest.mark.skipif(os.name != "nt", reason="only Windows drops a trailing dot or space from a name")
@pytest.mark.parametrize("tail", [".", " ", ". ", "..."])
def test_a_trailing_dot_or_space_is_not_taken(cakes, books, tail):
    mine = a_session_copy(cakes, books)
    assert sessions.own_copy(str(mine) + tail, spaces(cakes)) is None


def test_a_junction_to_a_copy_is_not_taken(cakes, books):
    mine = a_session_copy(cakes, books)
    other = cakes / ".worktrees" / "session-0123abcd"
    if not link_folder(other, mine):
        pytest.skip("this computer makes no junction")
    assert sessions.own_copy(str(other), spaces(cakes)) is None


def test_a_junction_named_like_a_copy_that_leads_elsewhere_is_not_taken(cakes, tmp_path):
    away = tmp_path / "away"
    away.mkdir()
    (cakes / ".worktrees").mkdir(exist_ok=True)
    fake = cakes / ".worktrees" / "session-0123abcd"
    if not link_folder(fake, away):
        pytest.skip("this computer makes no junction")
    assert folder.session_copy(str(fake), spaces(cakes)) is None
    assert sessions.own_copy(str(fake), spaces(cakes)) is None


# ── a Session is bound to its copy at its first turn, and only then (review 077, finding 3) ──


def test_a_session_is_bound_at_its_first_turn_and_stays_bound_after_a_cd(cakes, books):
    mine = a_session_copy(cakes, books)
    assert os.path.samefile(sessions.held_copy(books, "s1", str(mine), spaces(cakes), may_bind=True), mine)
    # The Agent ran `cd ..\..`: the engine now says it works in the folder itself.
    assert os.path.samefile(sessions.held_copy(books, "s1", str(cakes), spaces(cakes)), mine)


def test_a_session_that_moves_into_an_unbound_copy_does_not_take_it(cakes, books):
    mine = a_session_copy(cakes, books)
    assert sessions.held_copy(books, "s9", str(mine), spaces(cakes)) is None  # not its first turn
    assert sessions.held_copy(books, "s9", str(cakes), spaces(cakes)) is None
    assert os.path.samefile(sessions.held_copy(books, "s1", str(mine), spaces(cakes), may_bind=True), mine)


def test_a_copy_belongs_to_one_session_only_and_is_kept_in_one_row(cakes, books):
    mine = a_session_copy(cakes, books)
    sessions.held_copy(books, "s1", str(mine), spaces(cakes), may_bind=True)
    assert sessions.held_copy(books, "s2", str(mine), spaces(cakes), may_bind=True) is None
    rows = books.store.read("SELECT key, value FROM settings WHERE value IN ('s1', 's2')")
    assert len(rows) == 1 and rows[0][1] == "s1"


def test_a_session_in_the_folder_is_bound_to_nothing(cakes, books):
    a_session_copy(cakes, books)
    assert sessions.held_copy(books, "s1", str(cakes), spaces(cakes), may_bind=True) is None
    assert sessions.held_copy(books, "", str(cakes), spaces(cakes), may_bind=True) is None


def test_a_child_is_held_to_its_parents_copy_and_a_childs_child_too(cakes, books):
    mine = a_session_copy(cakes, books)
    sessions.held_copy(books, "s1", str(mine), spaces(cakes), may_bind=True)
    sessions.bind_child(books, "c1", "s1")
    sessions.bind_child(books, "c2", "c1")
    for child in ("c1", "c2"):
        assert os.path.samefile(sessions.held_copy(books, child, str(cakes), spaces(cakes)), mine)
    sessions.bind_child(books, "c9", "s-unbound")
    assert sessions.held_copy(books, "c9", str(cakes), spaces(cakes)) is None


def test_the_engine_names_the_parent_and_the_child_and_starts_the_child_in_the_parents_folder():
    """What the hold on a child stands on, read in the engine (never edited): a sub-agent is built with
    its own Session id and its parent's (`delegate_tool`), each of its turns names that parent
    (`pre_llm_call`'s `parent_session_id`), and its folder is seeded from its parent's."""
    import inspect

    from agent import turn_context
    from tools import delegate_tool, delegate_tool_child_run

    assert "parent_session_id=parent_sid" in inspect.getsource(delegate_tool._build_child_agent)
    turn = inspect.getsource(turn_context._collect_pre_llm_call_context)
    assert 'parent_session_id=getattr(agent, "_parent_session_id", None)' in turn
    assert "record_session_cwd(self.child_task_id, parent_cwd)" in inspect.getsource(delegate_tool_child_run)


# ── the guard ─────────────────────────────────────────────────────────────────


@pytest.fixture
def on_a_copy(root, cakes, monkeypatch):
    """frank in Session s1, started on a copy of the Workspace "Cakes"."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Cakes", folder=str(cakes)).id, ["frank"])  # review 202: standing in a Workspace makes no Agent its Member
    mine = a_session_copy(cakes, books_part.Books(store))
    store.close()
    where = {"base": str(mine)}

    def resolve(_task_id):
        def whole(path: str) -> str:
            return os.path.normpath(path if os.path.isabs(path) else os.path.join(where["base"], path))

        return whole

    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda _task_id: where["base"])
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", resolve)
    return mine, where


def first_turn(session="s1", parent=""):
    return guard.before_turn(
        session_id=session, task_id="", turn_id=f"{session}-u1", is_first_turn=True, parent_session_id=parent,
    )


def write(path, call="t1", session="s1"):
    return guard.before_tool(tool_name="write_file", args={"path": str(path), "content": "x"}, tool_call_id=call, session_id=session)


def test_the_guard_lets_a_session_change_its_own_copy(on_a_copy):
    mine, _ = on_a_copy
    assert write(mine / "prices.md") is None


def test_the_guard_asks_before_a_session_on_a_copy_changes_the_folder_or_its_history(on_a_copy, cakes):
    mine, _ = on_a_copy
    assert write(cakes / "prices.md")["action"] == "approve"
    assert write(cakes / ".git" / "config", call="t2")["action"] == "approve"
    assert write(mine / ".git", call="t3")["action"] == "approve"


def test_after_a_cd_out_of_its_copy_the_session_is_still_held_to_it(on_a_copy, cakes):
    mine, where = on_a_copy
    first_turn()
    assert write(mine / "prices.md") is None
    where["base"] = str(cakes)  # `cd ..\..`
    assert write("prices.md", call="t2")["action"] == "approve"


def test_a_session_in_the_folder_itself_is_held_as_before(on_a_copy, cakes):
    _, where = on_a_copy
    where["base"] = str(cakes)
    assert write("prices.md", session="s9") is None


def test_the_wall_raises_one_card_when_the_folder_changes_during_a_sessions_call(on_a_copy, cakes, root):
    _mine, _ = on_a_copy
    first_turn()
    args = {"command": "echo x"}
    assert guard.before_tool(tool_name="terminal", args=args, tool_call_id="t1", session_id="s1", task_id="") is None
    (cakes / "prices.md").write_text("changed behind its back\n", encoding="utf-8")
    guard.after_tool(tool_name="terminal", args=args, result="", tool_call_id="t1", session_id="s1", task_id="")
    store = BrainStore(root / "joybot")
    try:
        waiting = books_part.Books(store).requests(waiting=True, limit=100)
    finally:
        store.close()
    cards = [one for one in waiting if "Something changed outside" in f"{one.summary} {one.detail}"]
    assert len(cards) == 1 and "prices.md" in str(cards[0].detail)


def test_a_session_on_a_copy_is_told_so_each_turn(on_a_copy):
    mine, _ = on_a_copy
    answer = first_turn()
    assert answer is not None and str(mine) in answer["context"] and "Do not run git" in answer["context"]
    other = guard.before_turn(session_id="s9", task_id="", turn_id="u2", is_first_turn=True)  # the copy is s1's
    assert other is None or "copy" not in other.get("context", "")


def test_a_session_that_moved_into_an_unbound_copy_is_not_bound_by_its_tool_calls(on_a_copy, cakes):
    mine, where = on_a_copy
    assert write(mine / "prices.md", session="s9") is None  # inside the copy: the path holds it there
    where["base"] = str(cakes)
    assert write("prices.md", call="t2", session="s9") is None  # it never took the copy
    where["base"] = str(mine)
    first_turn("s1")  # the Session the copy was made for still takes it
    where["base"] = str(cakes)
    assert write("prices.md", call="t3", session="s1")["action"] == "approve"


# ── the hold fails closed (review 077, finding 1) ──────────────────────────


def test_a_sessions_call_is_held_when_its_binding_cannot_be_read(on_a_copy, cakes, monkeypatch):
    _mine, where = on_a_copy
    first_turn()
    where["base"] = str(cakes)

    def broken(*_args, **_kwargs):
        raise RuntimeError("the store is locked")

    monkeypatch.setattr(guard.session_copies, "held_copy", broken)
    # Brief 183: the wall's look that fails holds the call itself, in its own words, before the folder's card.
    assert write("prices.md", call="t2") == {"action": "block", "message": guard.COULD_NOT_CHECK}


def test_a_first_turn_whose_binding_cannot_be_kept_does_not_run(on_a_copy, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("the store is locked")

    monkeypatch.setattr(guard.session_copies, "held_copy", broken)
    answer = first_turn()
    assert answer is not None and answer["action"] == "block"


# ── a sub-agent of a Session on a copy (review 077, finding 2) ─────────────


def test_a_sub_agent_of_a_session_on_a_copy_is_held_to_the_same_copy(on_a_copy, cakes):
    mine, where = on_a_copy
    first_turn()
    first_turn("c1", parent="s1")  # started in the copy: it does not take it, it is held through s1
    where["base"] = str(cakes)  # the child was started in, or moved to, the folder itself
    assert write("prices.md", session="c1")["action"] == "approve"
    where["base"] = str(mine)
    assert write(mine / "notes.md", call="t2", session="c1") is None


def test_a_sub_agent_of_a_session_in_the_folder_is_held_as_before(on_a_copy, cakes):
    _, where = on_a_copy
    where["base"] = str(cakes)
    first_turn("c5", parent="s5")
    assert write("prices.md", session="c5") is None


# ── a Session on a copy on the plan (review 077, note 5) ───────────────────


def test_a_session_on_a_copy_on_the_plan_is_bound_told_and_held(on_a_copy, cakes, monkeypatch):
    mine, where = on_a_copy
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    monkeypatch.setattr(guard, "_plan_run", lambda *_args, **_kwargs: None)
    answer = first_turn()
    assert answer is not None and str(mine) in answer["context"]
    where["base"] = str(cakes)
    assert write("prices.md")["action"] == "approve"


# ── the wall keeps one card per Session copy (review 077, note 5) ──────────


def test_each_sessions_copy_has_its_own_card_of_the_wall(cakes, books):
    wall = part("worker_wall")
    one, two = a_session_copy(cakes, books), a_session_copy(cakes, books)
    found = []
    for number, copy in enumerate((one, two)):
        key = f"s{number}:t1"
        assert wall.before_call(books, key, str(cakes), str(copy))
        (cakes / "prices.md").write_text(f"changed {number}\n", encoding="utf-8")
        found.append(wall.after_call(books, key, worker="Frank", agent="frank", tool="terminal", unwatched=False, redact=lambda t: t))
    assert None not in found and found[0] != found[1]


def test_a_sub_agent_started_in_an_unbound_copy_does_not_take_it(on_a_copy, cakes):
    _, where = on_a_copy
    first_turn("c6", parent="s6")  # s6 is in no copy; its child starts in s1's copy before s1 does
    first_turn()
    where["base"] = str(cakes)
    assert write("prices.md", session="s1")["action"] == "approve"
    assert write("prices.md", call="t2", session="c6") is None


def test_a_first_turn_in_the_folder_runs_when_the_binding_cannot_be_read(on_a_copy, cakes, monkeypatch):
    _, where = on_a_copy
    where["base"] = str(cakes)

    def broken(*_args, **_kwargs):
        raise RuntimeError("the store is locked")

    monkeypatch.setattr(guard.session_copies, "held_copy", broken)
    answer = first_turn()
    assert answer is None or answer.get("action") != "block"


def test_a_first_turn_on_a_copy_does_not_run_when_the_books_will_not_open(on_a_copy, monkeypatch):
    from contextlib import contextmanager

    @contextmanager
    def no_books():
        yield None

    monkeypatch.setattr(guard, "_books", no_books)
    answer = first_turn()
    assert answer is not None and answer["action"] == "block"


def test_a_place_is_named_like_a_copy_from_its_path_alone(cakes):
    copy = cakes / ".worktrees" / "session-0123abcd"
    for named in (copy, copy / "src", f"{copy}.", f"{copy} ", str(copy).upper()):
        assert sessions.named_like_one(str(named))
    for other in (cakes, cakes / ".worktrees" / "mission-1-1", cakes / "session-0123abcd", f"{copy}0", None):
        assert not sessions.named_like_one(None if other is None else str(other))
