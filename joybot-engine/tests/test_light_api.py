"""Light mode's door for the screens (stage 7, phase 6b, brief 149).

`attach.py` owns light mode (6a): whether it is on, the limit of Tasks, the count of Agents at work.
The door only reads it and passes a switch on; anything that is not a yes, a no or "back to the
computer's memory" is refused, and nothing is written then. No real data folder is read.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_mission_api import load_api, serve


@pytest.fixture
def data(root: Path, monkeypatch) -> Path:
    """A data folder with the first Agent's settings."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    (root / "config.yaml").write_text("", encoding="utf-8", newline="\n")
    return root


@pytest.fixture
def api(data, monkeypatch):
    """The doors, on a computer of 8 GB (the memory as the door's own copy of the add-on reads it)."""
    module = load_api("light_api_under_test")
    monkeypatch.setattr(module._part("attach"), "installed_memory_gb", lambda: 7.8)
    return serve(module)


def settings_text(root: Path) -> str:
    return (root / "config.yaml").read_text(encoding="utf-8")


def test_the_door_reads_light_mode_on_an_8_gb_computer(api):
    answer = api.get("/light")

    assert answer.status_code == 200
    body = answer.json()
    assert body["on"] is True and body["chosen"] is None
    assert body["memory_gb"] == 7.8 and body["agents_at_once"] == 2 and body["tasks_at_once"] == 2


def test_the_door_counts_the_agents_at_work_it_is_told_of(api):
    body = api.get("/light", params=[("working", "stella"), ("working", "frank"), ("working", "teta"), ("working", "frank")]).json()

    assert body["at_work"] == 3 and body["waiting"] == 1


def test_the_switch_is_written_and_read_back(api, data):
    off = api.put("/light", json={"on": False})

    assert off.status_code == 200 and off.json()["on"] is False and off.json()["chosen"] is False
    assert api.get("/light").json()["on"] is False

    back = api.put("/light", json={"on": None})

    assert back.status_code == 200 and back.json()["chosen"] is None and back.json()["on"] is True


@pytest.mark.parametrize(
    "body",
    [{"on": "true"}, {"on": 1}, {"on": 0}, {"on": []}, {"on": {}}, {}, {"on": True, "extra": 1}, [True], "on", None],
    ids=["text", "one", "zero", "list", "map", "empty", "extra", "array", "word", "null"],
)
def test_anything_but_yes_no_or_back_is_refused_and_nothing_is_written(api, data, body):
    before = settings_text(data)

    answer = api.put("/light", json=body)

    assert answer.status_code == 422
    assert settings_text(data) == before


def test_too_many_names_at_work_are_refused(api):
    answer = api.get("/light", params=[("working", f"agent-{n}") for n in range(1001)])

    assert answer.status_code == 422


def test_a_name_too_long_is_refused(api):
    assert api.get("/light", params={"working": "x" * 201}).status_code == 422
