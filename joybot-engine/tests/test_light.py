"""Light mode's places: the Chief of Staff and one more Agent at work at once (stage 7, phase 6b, brief 149).

`light.py` owns the places; `guard.before_turn` asks it before and after its other rules. The engine's
before-turn hook can only refuse a turn, never hold it, so a turn without a place is refused with
Joyfillia's own sentence, within light mode's own limit of 2 s. With light mode off nothing is opened.
No real data folder is read; the conftest gives every test a 16 GB computer unless it asks for another.
"""

from __future__ import annotations

import shutil
import sqlite3
import time
from pathlib import Path

import pytest
from conftest import part

light = part("light")
store_part = part("store")
guard = part("guard")
attach = part("attach")

CHIEF = "default"


@pytest.fixture
def folder(root: Path) -> Path:
    """The store of a data folder, made with every table."""
    store_part.BrainStore(root / "joybot").close()
    return root / "joybot"


class Programs:
    """The programs of the Agents, by process id: alive or gone."""

    def __init__(self) -> None:
        self.gone: set[int] = set()

    def alive(self, pid: int, born: float) -> bool:
        return pid not in self.gone


@pytest.fixture
def programs() -> Programs:
    return Programs()


PIDS = {CHIEF: 11, "frank": 12, "teta": 13, "shema": 14}


def take(folder, programs, agent, session, *, now=1000.0, pid=None):
    return light.take(folder, agent=agent, session=session, pid=pid or PIDS[agent], born=1.0, now=now,
                      alive=programs.alive)


def test_the_chief_of_staff_and_one_more_work_and_a_third_is_refused(folder, programs):
    assert take(folder, programs, CHIEF, "s-chief") is None
    assert take(folder, programs, "frank", "s-frank") is None

    assert take(folder, programs, "teta", "s-teta") == light.WAITS


def test_the_chiefs_place_is_the_chiefs_alone(folder, programs):
    """Another Agent never takes the Chief's place, even while the Chief rests."""
    assert take(folder, programs, "frank", "s-frank") is None

    assert take(folder, programs, "teta", "s-teta") == light.WAITS
    assert take(folder, programs, CHIEF, "s-chief") is None


def test_a_second_turn_of_the_chief_waits_while_the_first_holds_the_chiefs_place(folder, programs):
    assert take(folder, programs, CHIEF, "s-chief-1") is None

    assert take(folder, programs, CHIEF, "s-chief-2") == light.WAITS
    assert take(folder, programs, "frank", "s-frank") is None


def test_looking_gives_the_same_answer_and_writes_nothing(folder, programs):
    take(folder, programs, "frank", "s-frank")

    assert light.look(folder, agent="teta", session="s-teta", now=1000.0, alive=programs.alive) == light.WAITS
    assert light.look(folder, agent=CHIEF, session="s-chief", now=1000.0, alive=programs.alive) is None
    assert light.places(folder) == [("frank", "s-frank")]


def test_a_turn_whose_program_is_gone_frees_its_place(folder, programs):
    take(folder, programs, "frank", "s-frank")
    programs.gone.add(PIDS["frank"])

    assert take(folder, programs, "teta", "s-teta") is None


def test_a_place_not_renewed_for_too_long_is_freed(folder, programs):
    take(folder, programs, "frank", "s-frank", now=1000.0)

    assert take(folder, programs, "teta", "s-teta", now=1000.0 + light.STALE_S - 1) == light.WAITS
    assert take(folder, programs, "teta", "s-teta", now=1000.0 + light.STALE_S + 1) is None


def test_a_place_renewed_for_ever_is_freed_at_the_longest_life_of_a_turn(folder, programs):
    take(folder, programs, "frank", "s-frank", now=1000.0)
    db = sqlite3.connect(folder / "brain.db")
    db.execute("UPDATE light_places SET seen = ?", (1000.0 + light.LONGEST_S + 5,))
    db.commit()
    db.close()

    assert take(folder, programs, "teta", "s-teta", now=1000.0 + light.LONGEST_S - 1) == light.WAITS
    assert take(folder, programs, "teta", "s-teta", now=1000.0 + light.LONGEST_S + 1) is None


def test_the_next_turn_of_the_same_session_takes_its_own_place_again(folder, programs):
    assert take(folder, programs, "frank", "s-frank") is None
    assert take(folder, programs, "frank", "s-frank") is None
    assert light.places(folder) == [("frank", "s-frank")]


def test_a_refused_turn_takes_no_place(folder, programs):
    take(folder, programs, "frank", "s-frank")
    take(folder, programs, "teta", "s-teta")

    assert light.places(folder) == [("frank", "s-frank")]


def test_a_program_that_cannot_be_looked_at_keeps_its_place(folder):
    """Not knowing whether a program is gone fails to "wait", never to "run"."""
    def unknown(pid, born):
        raise OSError("cannot look")

    light.take(folder, agent="frank", session="s-frank", pid=12, born=1.0, now=1000.0, alive=unknown)

    assert light.take(folder, agent="teta", session="s-teta", pid=13, born=1.0, now=1000.0, alive=unknown) == light.WAITS


def test_the_sentence_says_the_turn_did_not_start_and_what_to_do():
    assert "did not start" in light.WAITS and "Settings" in light.WAITS and "light mode off" in light.WAITS


def test_a_locked_store_is_waited_for_at_most_the_limit_and_the_turn_is_refused(folder, root):
    """The engine runs a turn whose hook passes its own limit (30 s) and skips every hook of the add-on.
    Light mode gives up long before, and refuses."""
    holder = sqlite3.connect(folder / "brain.db", isolation_level=None)
    holder.execute("BEGIN EXCLUSIVE")
    noted = []
    try:
        start = time.monotonic()
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(light, "memory_gb", lambda: 7.8)
            patch.setattr(light, "_me", lambda: (12, 1.0))
            kwargs = {"session_id": "s-frank"}
            first = light.before_rules(folder, root, agent="frank", task="", kwargs=kwargs, note=lambda *a: noted.append(a))
            second = light.after_rules(folder, root, agent="frank", task="", kwargs=kwargs, note=lambda *a: noted.append(a))
        took = time.monotonic() - start
    finally:
        holder.execute("ROLLBACK")
        holder.close()

    assert light.UNCOUNTED in (first, second)
    assert took < 3.0, took
    assert noted


# ── in the before-turn hook ────────────────────────────────────────────────


@pytest.fixture
def company(root: Path, folder: Path, monkeypatch):
    """A data folder on an 8 GB computer, each Agent's program a live process of its own."""
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(light, "memory_gb", lambda: 7.8)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.setattr(light, "_alive", lambda pid, born: True)

    def be(agent: str) -> None:
        home = root if agent == CHIEF else root / "profiles" / agent
        home.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(guard, "_home", lambda: home)
        monkeypatch.setattr(light, "_me", lambda: (PIDS[agent], 1.0))

    return be


def turn(session: str, **more):
    return guard.before_turn(session_id=session, user_message="hello", **more)


def model_call(session: str, tools: int):
    guard.on_api_request(api_request_id=f"{session}-{tools}-{time.monotonic_ns()}", session_id=session, turn_id="t",
                         api_call_count=1, model="free", provider="openrouter", base_url="https://openrouter.ai/api/v1",
                         usage={"input_tokens": 1, "output_tokens": 1}, assistant_tool_call_count=tools)


def test_the_hook_refuses_a_third_agents_turn(company):
    company(CHIEF)
    assert turn("s-chief") is None
    company("frank")
    assert turn("s-frank") is None

    company("teta")

    assert turn("s-teta") == {"action": "block", "message": light.WAITS}


def test_the_hook_frees_the_place_when_the_model_answers_without_a_tool(company):
    company("frank")
    turn("s-frank")
    model_call("s-frank", tools=1)
    company("teta")
    assert turn("s-teta") == {"action": "block", "message": light.WAITS}

    company("frank")
    model_call("s-frank", tools=0)
    company("teta")

    assert turn("s-teta") is None


def test_a_board_task_takes_no_place_and_is_never_refused(company, folder, monkeypatch):
    company("frank")
    turn("s-frank")
    company("teta")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    monkeypatch.setattr(guard, "_before_turn_rules", lambda **kwargs: None)

    assert turn("s-task") is None
    assert light.places(folder) == [("frank", "s-frank")]


def test_a_board_task_never_takes_the_chiefs_place(company, monkeypatch):
    company("frank")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    monkeypatch.setattr(guard, "_before_turn_rules", lambda **kwargs: None)
    turn("s-task-1")
    turn("s-task-2")
    monkeypatch.delenv("HERMES_KANBAN_TASK")
    company(CHIEF)

    assert turn("s-chief") is None


def test_a_helper_turn_counts_with_its_parents_place(company, folder):
    company("frank")
    turn("s-frank")

    assert turn("s-frank-helper", parent_session_id="s-frank") is None
    assert light.places(folder) == [("frank", "s-frank")]


def test_with_light_mode_off_nothing_is_opened_and_nothing_is_written(company, folder, monkeypatch, root):
    attach.write_light_mode(root, False, memory_gb=7.8)

    opened = []
    monkeypatch.setattr(light, "_connect", lambda *args, **kwargs: opened.append(args) or (_ for _ in ()).throw(AssertionError()))
    for agent in (CHIEF, "frank", "teta"):
        company(agent)
        assert turn(f"s-{agent}") is None
        model_call(f"s-{agent}", tools=1)
        model_call(f"s-{agent}", tools=0)
    monkeypatch.undo()

    assert opened == []

    db = sqlite3.connect(folder / "brain.db")
    try:
        assert db.execute("SELECT COUNT(*) FROM light_places").fetchone()[0] == 0
    finally:
        db.close()


def test_a_16_gb_computer_has_light_mode_off_by_itself(root, folder, monkeypatch):
    def no_store(*_args, **_kwargs):
        raise AssertionError("opened")

    monkeypatch.setattr(light, "_connect", no_store)

    assert light.after_rules(folder, root, agent="frank", task="", kwargs={"session_id": "s"}, note=lambda *a: None) is None


def test_the_switch_is_read_once_until_it_changes(root, monkeypatch):
    attach.write_light_mode(root, True, memory_gb=16)
    reads = []
    real = attach.read_settings
    monkeypatch.setattr(attach, "read_settings", lambda home: reads.append(home) or real(home))

    assert light.light_on(root) is True
    assert light.light_on(root) is True
    assert len(reads) == 1

    monkeypatch.setattr(attach, "read_settings", real)
    attach.write_light_mode(root, False, memory_gb=16)

    assert light.light_on(root) is False


def test_places_that_cannot_be_counted_refuse_with_light_mode_on(company, monkeypatch):
    """A raise in the rule fails to "wait", with a sentence that names the way out."""
    company("frank")
    monkeypatch.setattr(light, "take", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("broken")))

    assert turn("s-frank") == {"action": "block", "message": light.UNCOUNTED}
    assert "light mode off" in light.UNCOUNTED


def test_a_switch_that_cannot_be_read_leaves_it_to_the_memory(company, monkeypatch):
    monkeypatch.setattr(attach, "read_settings", lambda home: (_ for _ in ()).throw(OSError("unreadable")))
    company(CHIEF)
    turn("s-chief")
    company("frank")
    turn("s-frank")
    company("teta")

    assert turn("s-teta") == {"action": "block", "message": light.WAITS}


def test_a_turn_refused_by_a_budget_takes_no_place(company, folder, monkeypatch):
    company("frank")
    monkeypatch.setattr(guard, "_reached_now", lambda agent, books, now: object())
    monkeypatch.setattr(guard, "pause_message", lambda found: "stopped by a Budget")

    assert turn("s-frank") == {"action": "block", "message": "stopped by a Budget"}
    assert light.places(folder) == []


def test_a_turn_light_mode_refuses_runs_none_of_the_other_rules(company, monkeypatch):
    """So a one-time note of another rule (go on after a pause, ask again) is not used up by a refused turn."""
    company("frank")
    turn("s-frank")
    company("teta")
    ran = []
    monkeypatch.setattr(guard, "_before_turn_rules", lambda **kwargs: ran.append(kwargs) or {"context": "a one-time note"})

    assert turn("s-teta") == {"action": "block", "message": light.WAITS}
    assert ran == []


# ── send back 2 of review 194: light mode opens the store through the same door as every other opener ──────────


def test_light_mode_never_makes_a_store_that_was_removed(folder, programs):
    witness = part("witness")
    assert witness.read(folder) is not None  # the store was made, and witnessed
    for name in ("brain.db", "brain.db-wal", "brain.db-shm"):
        (folder / name).unlink(missing_ok=True)

    with pytest.raises(store_part.StoreNotTheOne):
        light.look(folder, agent="teta", session="s-teta", now=1000.0, alive=programs.alive)
    assert not (folder / "brain.db").exists()


def test_light_mode_refuses_an_older_copy_of_the_store(folder, programs):
    copy = folder.parent / "older.db"
    store = store_part.BrainStore(folder)
    store.close()
    shutil.copy(folder / "brain.db", copy)
    store = store_part.BrainStore(folder)
    part("books").Books(store).set_setting("x.y", "1")
    store.close()
    for side in ("brain.db-wal", "brain.db-shm"):
        (folder / side).unlink(missing_ok=True)
    shutil.copy(copy, folder / "brain.db")

    with pytest.raises(store_part.StoreNotTheOne):
        light.look(folder, agent="teta", session="s-teta", now=1000.0, alive=programs.alive)
