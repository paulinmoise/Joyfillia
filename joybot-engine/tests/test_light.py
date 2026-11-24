"""Light mode's places: at most two Agents at work at once (stage 7, phase 6b, brief 149).

`light.py` owns the places; `guard.before_turn` asks it once per turn. The engine's before-turn hook can
only refuse a turn, never hold it, so a turn without a place is refused with Joyfillia's own sentence.
Places are kept in the store every Agent's program shares, and a place is never kept by a turn that is
no longer at work. No real data folder is read.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

light = part("light")
store_part = part("store")
guard = part("guard")

CHIEF = "default"


@pytest.fixture
def store(root: Path):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


class Programs:
    """The programs of the Agents, by process id: alive or gone."""

    def __init__(self) -> None:
        self.gone: set[int] = set()

    def alive(self, pid: int, born: float) -> bool:
        return pid not in self.gone


@pytest.fixture
def programs() -> Programs:
    return Programs()


def take(store, programs, agent, session, *, task="", now=1000.0, on=True, pid=None):
    return light.take_place(
        store, agent=agent, session=session, task=task, pid=pid if pid is not None else hash(agent) % 10_000 + 1,
        born=1.0, now=now, light_on=on, alive=programs.alive,
    )


def test_the_chief_of_staff_and_one_more_work_and_a_third_is_refused(store, programs):
    assert take(store, programs, CHIEF, "s-chief") is None
    assert take(store, programs, "frank", "s-frank") is None

    assert take(store, programs, "teta", "s-teta") == light.WAITS


def test_a_second_agent_besides_the_chief_waits_even_while_the_chief_rests(store, programs):
    """One of the two places is kept for the Chief of Staff: the Owner's own line is never shut."""
    assert take(store, programs, "frank", "s-frank") is None

    assert take(store, programs, "teta", "s-teta") == light.WAITS
    assert take(store, programs, CHIEF, "s-chief") is None


def test_the_chief_waits_too_once_both_places_are_taken(store, programs):
    assert take(store, programs, CHIEF, "s-chief-1") is None
    assert take(store, programs, "frank", "s-frank") is None

    assert take(store, programs, CHIEF, "s-chief-2") == light.WAITS


def test_with_light_mode_off_nobody_is_refused(store, programs):
    for agent in (CHIEF, "frank", "teta", "shema"):
        assert take(store, programs, agent, f"s-{agent}", on=False) is None


def test_places_taken_with_light_mode_off_still_count_once_it_is_on(store, programs):
    take(store, programs, CHIEF, "s-chief", on=False)
    take(store, programs, "frank", "s-frank", on=False)

    assert take(store, programs, "teta", "s-teta") == light.WAITS


def test_a_board_task_takes_a_place_but_is_never_refused(store, programs):
    assert take(store, programs, CHIEF, "s-chief") is None
    assert take(store, programs, "frank", "s-task-1", task="t1") is None
    assert take(store, programs, "teta", "s-task-2", task="t2") is None

    assert take(store, programs, "shema", "s-shema") == light.WAITS


def test_the_end_of_a_turn_frees_its_place(store, programs):
    take(store, programs, CHIEF, "s-chief")
    take(store, programs, "frank", "s-frank")

    light.free_place(store, session="s-frank", pid=hash("frank") % 10_000 + 1)

    assert take(store, programs, "teta", "s-teta") is None


def test_a_turn_whose_program_is_gone_frees_its_place(store, programs):
    take(store, programs, "frank", "s-frank", pid=4242)
    programs.gone.add(4242)

    assert take(store, programs, "teta", "s-teta") is None


def test_a_place_not_renewed_for_too_long_is_freed(store, programs):
    take(store, programs, "frank", "s-frank", now=1000.0)

    assert take(store, programs, "teta", "s-teta", now=1000.0 + light.STALE_S - 1) == light.WAITS
    assert take(store, programs, "teta", "s-teta", now=1000.0 + light.STALE_S + 1) is None


def test_a_renewed_place_is_kept(store, programs):
    take(store, programs, "frank", "s-frank", now=1000.0)
    light.renew_place(store, session="s-frank", pid=hash("frank") % 10_000 + 1, now=1000.0 + light.STALE_S - 1)

    assert take(store, programs, "teta", "s-teta", now=1000.0 + light.STALE_S + 1) == light.WAITS


def test_the_next_turn_of_the_same_session_takes_its_own_place_again(store, programs):
    assert take(store, programs, "frank", "s-frank") is None
    assert take(store, programs, "frank", "s-frank") is None
    assert take(store, programs, CHIEF, "s-chief") is None


def test_a_refused_turn_takes_no_place(store, programs):
    take(store, programs, CHIEF, "s-chief")
    take(store, programs, "frank", "s-frank")
    take(store, programs, "teta", "s-teta")
    light.free_place(store, session="s-frank", pid=hash("frank") % 10_000 + 1)

    assert take(store, programs, "shema", "s-shema") is None


def test_a_program_that_cannot_be_looked_at_keeps_its_place(store, programs):
    """Not knowing whether a program is gone fails to "wait", never to "run"."""
    def unknown(pid, born):
        raise OSError("cannot look")

    take(store, programs, "frank", "s-frank")

    assert light.take_place(store, agent="teta", session="s-teta", task="", pid=7, born=1.0, now=1000.0,
                            light_on=True, alive=unknown) == light.WAITS


def test_the_sentence_says_the_turn_did_not_start_and_what_to_do():
    assert "did not start" in light.WAITS and "Settings" in light.WAITS and "light mode off" in light.WAITS


# ── in the before-turn hook ────────────────────────────────────────────────


@pytest.fixture
def company(root: Path, monkeypatch):
    """A data folder on an 8 GB computer, each Agent's program a live process of its own."""
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(part("attach"), "installed_memory_gb", lambda: 7.8)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.setattr(light, "_alive", lambda pid, born: True)
    pids = {"default": 11, "frank": 12, "teta": 13}

    def be(agent: str) -> None:
        home = root if agent == "default" else root / "profiles" / agent
        home.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(guard, "_home", lambda: home)
        monkeypatch.setattr(light, "_me", lambda: (pids[agent], 1.0))

    return be


def turn(session: str, **more):
    return guard.before_turn(session_id=session, user_message="hello", **more)


def last_call(session: str, tools: int):
    guard.on_api_request(api_request_id=f"{session}-{tools}", session_id=session, turn_id="t", api_call_count=1,
                         model="free", provider="openrouter", base_url="https://openrouter.ai/api/v1",
                         usage={"input_tokens": 1, "output_tokens": 1}, assistant_tool_call_count=tools)


def test_the_hook_refuses_a_third_agents_turn(company):
    company("default")
    assert turn("s-chief") is None
    company("frank")
    assert turn("s-frank") is None

    company("teta")

    assert turn("s-teta") == {"action": "block", "message": light.WAITS}


def test_the_hook_frees_the_place_when_the_model_answers_without_a_tool(company):
    company("default")
    turn("s-chief")
    company("frank")
    turn("s-frank")
    last_call("s-frank", tools=1)
    company("teta")
    assert turn("s-teta") == {"action": "block", "message": light.WAITS}

    company("frank")
    last_call("s-frank", tools=0)
    company("teta")

    assert turn("s-teta") is None


def test_a_helper_turn_inside_another_turn_takes_no_place(company):
    company("default")
    turn("s-chief")
    company("frank")
    turn("s-frank")

    assert turn("s-frank-helper", parent_session_id="s-frank") is None


def test_with_light_mode_switched_off_the_hook_refuses_nobody(company, root):
    part("attach").write_light_mode(root, False, memory_gb=7.8)
    for agent in ("default", "frank", "teta"):
        company(agent)
        assert turn(f"s-{agent}") is None


def test_places_that_cannot_be_counted_refuse_with_light_mode_on(company, monkeypatch):
    """A raise in the rule fails to "wait", with a sentence that names the way out."""
    company("frank")
    monkeypatch.setattr(light, "take_place", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("broken")))

    assert turn("s-frank") == {"action": "block", "message": light.UNCOUNTED}
    assert "light mode off" in light.UNCOUNTED


def test_places_that_cannot_be_counted_let_the_turn_run_with_light_mode_off(company, monkeypatch, root):
    part("attach").write_light_mode(root, False, memory_gb=7.8)
    company("frank")
    monkeypatch.setattr(light, "take_place", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("broken")))

    assert turn("s-frank") is None


def test_a_switch_that_cannot_be_read_leaves_it_to_the_memory(company, monkeypatch):
    monkeypatch.setattr(part("attach"), "read_settings", lambda home: (_ for _ in ()).throw(OSError("unreadable")))
    company("default")
    turn("s-chief")
    company("frank")
    turn("s-frank")
    company("teta")

    assert turn("s-teta") == {"action": "block", "message": light.WAITS}


def test_a_turn_refused_by_a_budget_takes_no_place(company, monkeypatch, root):
    company("frank")
    monkeypatch.setattr(guard, "_reached_now", lambda agent, books, now: object())
    monkeypatch.setattr(guard, "pause_message", lambda found: "stopped by a Budget")

    assert turn("s-frank") == {"action": "block", "message": "stopped by a Budget"}
    opened = store_part.BrainStore(root / "joybot")
    try:
        assert light.places(opened) == []
    finally:
        opened.close()
