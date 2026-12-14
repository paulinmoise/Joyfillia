"""tidy_night.py: one night's tidy-up for the Company whose data folder the script sits in, as the engine's
scheduler runs it at 03:00 with no Agent."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pytest
from conftest import part

night_part, store_part, tidy = part("tidy_night"), part("store"), part("tidy")

ZONE = datetime.now().astimezone().tzinfo


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=ZONE)


@pytest.fixture
def brain(root: Path) -> Path:
    """A Company's Brain with one Workspace and two copies of one Memory, made on purpose."""
    folder = root / "joybot"
    store = store_part.BrainStore(folder)
    try:
        bakery = store.create_workspace("Bakery")
        for text in ("Orders before noon are ready the same day.", "orders before noon are ready the same day"):
            store.record(text=text, layer="workspace", workspace_id=bakery.id, recorded_by="frank",
                         stated_by_owner=False, source_kind="conversation")
    finally:
        store.close()
    return folder


def memories(folder: Path) -> int:
    store = store_part.BrainStore(folder)
    try:
        return store.memory_count()
    finally:
        store.close()


def nights(folder: Path) -> list[tuple]:
    store = store_part.BrainStore(folder)
    try:
        return store.read("SELECT night, merged, proposed, line FROM tidy_nights ORDER BY night")
    finally:
        store.close()


def test_a_night_counts_from_three_in_the_morning_to_three_the_next():
    assert night_part.night_of(at("2026-12-15T03:00:00")) == "2026-12-15"
    assert night_part.night_of(at("2026-12-15T23:59:00")) == "2026-12-15"
    assert night_part.night_of(at("2026-12-16T02:59:00")) == "2026-12-15"


def test_the_night_merges_two_copies_made_on_purpose_and_writes_one_line(brain):
    said = night_part.run_night(brain, at("2026-12-15T03:00:00"))

    assert said == "Merged 1 copy"
    assert memories(brain) == 1
    assert nights(brain) == [("2026-12-15", 1, 0, "Merged 1 copy")]


def test_a_second_run_the_same_night_does_nothing(brain):
    night_part.run_night(brain, at("2026-12-15T03:00:00"))
    ran = []

    said = night_part.run_night(brain, at("2026-12-15T09:30:00"), run=lambda *a, **k: ran.append(1))

    assert said == "" and ran == []
    assert nights(brain) == [("2026-12-15", 1, 0, "Merged 1 copy")]


def test_nights_missed_while_the_computer_was_off_are_caught_up_once(brain):
    night_part.run_night(brain, at("2026-12-11T03:00:00"))

    first = night_part.run_night(brain, at("2026-12-15T09:12:00"))
    second = night_part.run_night(brain, at("2026-12-15T09:13:00"))

    assert first == "Nothing to tidy" and second == ""
    assert [row[0] for row in nights(brain)] == ["2026-12-11", "2026-12-15"]


def test_a_catch_up_after_midnight_counts_for_the_night_it_missed_and_the_next_night_still_runs(brain):
    night_part.run_night(brain, at("2026-12-16T01:00:00"))
    night_part.run_night(brain, at("2026-12-16T03:00:00"))

    assert [row[0] for row in nights(brain)] == ["2026-12-15", "2026-12-16"]


def test_a_night_run_once_by_a_clock_set_years_ahead_does_not_stop_the_nights_after_it(brain):
    night_part.run_night(brain, at("2099-01-01T03:00:00"))
    store = store_part.BrainStore(brain)
    try:
        bakery = store.workspaces()[0]
        for text in ("Rye comes on Fridays.", "rye comes on Fridays"):
            store.record(text=text, layer="workspace", workspace_id=bakery.id, recorded_by="frank",
                         stated_by_owner=False, source_kind="conversation")
    finally:
        store.close()

    assert night_part.run_night(brain, at("2026-12-16T03:00:00")) == "Merged 1 copy"


def test_a_brain_folder_whose_store_is_missing_is_noted_by_kind_and_the_night_did_not_run(root):
    (root / "joybot").mkdir()

    assert night_part.run_night(root / "joybot", at("2026-12-15T03:00:00")) == night_part.FAILED

    assert store_part.last_problem(root / "joybot")["operation"] == "tidy"
    assert store_part.last_problem(root / "joybot")["error"] == "StoreMissing"
    assert not (root / "joybot" / "brain.db").exists()


def test_a_store_that_is_not_the_one_made_here_is_noted_by_kind(brain):
    for file in brain.glob("brain.db*"):
        file.unlink()

    assert night_part.run_night(brain, at("2026-12-15T03:00:00")) == night_part.FAILED

    assert store_part.last_problem(brain)["error"] == "StoreNotTheOne"


def test_a_failure_inside_the_tidy_up_is_noted_by_its_kind_and_does_not_raise(brain):
    def breaks(*_args, **_kwargs):
        raise sqlite3_error("disk I/O error near a Memory's words")

    said = night_part.run_night(brain, at("2026-12-15T03:00:00"), run=breaks)

    assert said == night_part.FAILED
    problem = store_part.last_problem(brain)
    assert (problem["operation"], problem["error"]) == ("tidy", "OperationalError")
    assert "Memory" not in (brain / store_part.PROBLEMS_FILE).read_text(encoding="utf-8")
    assert nights(brain) == []
    assert night_part.run_night(brain, at("2026-12-16T03:00:00")) == "Merged 1 copy"


def sqlite3_error(message: str) -> Exception:
    import sqlite3

    return sqlite3.OperationalError(message)


def test_a_company_with_no_brain_yet_is_left_alone(root):
    assert night_part.run_night(root / "joybot", at("2026-12-15T03:00:00")) == ""
    assert not (root / "joybot" / "brain.db").exists()


def test_while_another_run_holds_the_night_this_one_does_nothing(brain):
    system = part("system")
    handle = os.open(brain / night_part.LOCK, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
    try:
        assert system.try_lock(handle)
        said = night_part.run_night(brain, at("2026-12-15T03:00:00"))
        system.unlock(handle)
    finally:
        os.close(handle)

    assert said == "" and memories(brain) == 2 and nights(brain) == []
    assert store_part.last_problem(brain) is None  # another run has the night: nothing went wrong
