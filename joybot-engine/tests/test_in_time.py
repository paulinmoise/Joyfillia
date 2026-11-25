"""The guard's one limit for a hook, and its store opened for short waits (brief 183)."""

from __future__ import annotations

import contextvars
import sqlite3
import threading
import time
from pathlib import Path

import pytest
from conftest import part

in_time = part("in_time")
store_part = part("store")


def test_work_done_in_time_gives_its_answer():
    assert in_time.within(lambda: 7, seconds=1.0) == (True, 7)


def test_work_that_runs_past_the_limit_is_late_and_does_not_hold_the_caller():
    release = threading.Event()
    started = time.monotonic()

    done, value = in_time.within(lambda: release.wait(10), seconds=0.2)

    assert (done, value) == (False, None)
    assert time.monotonic() - started < 1.0
    release.set()


def test_what_the_work_raises_is_raised_to_the_caller():
    def broken():
        raise ValueError("no")

    with pytest.raises(ValueError):
        in_time.within(broken, seconds=1.0)


def test_the_work_sees_the_callers_context():
    """The engine keeps the calling Agent's folder in a context variable for each turn."""
    which = contextvars.ContextVar("which", default="nobody")
    which.set("frank")

    assert in_time.within(which.get, seconds=1.0) == (True, "frank")


def test_the_limit_is_the_one_light_mode_uses():
    assert part("light").LIMIT_S == in_time.LIMIT_S == 2.0


def test_a_missing_store_is_not_made_by_a_short_open(root: Path):
    with pytest.raises(store_part.StoreMissing):
        in_time.short_store(root / "joybot")
    assert not (root / "joybot" / "brain.db").exists()


def test_a_store_held_by_another_writer_is_opened_for_reading_and_its_write_gives_up_quickly(root: Path):
    store_part.BrainStore(root / "joybot").close()
    holder = sqlite3.connect(str(root / "joybot" / "brain.db"), isolation_level=None)
    holder.execute("BEGIN EXCLUSIVE")
    try:
        store = in_time.short_store(root / "joybot")
        started = time.monotonic()
        with pytest.raises(sqlite3.OperationalError) as raised:
            store.set_setting("x", "1") if hasattr(store, "set_setting") else part("books").Books(store).set_setting("x", "1")
        assert time.monotonic() - started < 1.0
        assert store_part._is_busy(raised.value)
        store.close()
    finally:
        holder.execute("ROLLBACK")
        holder.close()
