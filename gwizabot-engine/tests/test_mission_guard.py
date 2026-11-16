"""What the hooks do for Missions: a call made inside a Task is kept with that Task."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

guard = part("guard")
store_part = part("store")

USAGE = {"input_tokens": 10, "output_tokens": 5}


@pytest.fixture
def at_home(root: Path, monkeypatch) -> Path:
    """keza's own data folder, as the folder Hermes reports for the calling Agent."""
    home = root / "profiles" / "keza"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.setattr(guard, "price", lambda *_: 0.02)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return home


def calls(root: Path) -> list[tuple]:
    store = store_part.BrainStore(root / "gwizabot")
    try:
        return store.read("SELECT call_id, agent, session_id, task FROM spend ORDER BY call_id")
    finally:
        store.close()


def call(request: str, session: str) -> None:
    guard.on_api_request(
        api_request_id=request, session_id=session, turn_id="t1", api_call_count=1, model="m", provider="p",
        base_url="", usage=dict(USAGE),
    )


def test_a_call_made_inside_a_task_is_recorded_with_that_task(root, at_home, monkeypatch):
    call("r1", "s1")
    monkeypatch.setenv("HERMES_KANBAN_TASK", " t_4f2a ")
    call("r2", "w1")
    guard.on_auxiliary_call(session_id="w1", aux_task="title", started_at=7, model="m", provider="p", usage=dict(USAGE))

    assert calls(root) == [
        ("r1", "keza", "s1", ""),
        ("r2", "keza", "w1", "t_4f2a"),
        ("w1:helper:title:7", "keza", "w1", "t_4f2a"),
    ]
