"""An act of the add-on that may take long: started at once, one at a time per key, and watched (brief 330)."""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

long_acts = part("long_acts")
BUSY = "This is being done now. Wait until it is done."
WAIT = 30


def ended(key: str) -> dict:
    """The act's state once it is no longer going."""
    until = time.monotonic() + WAIT
    while time.monotonic() < until:
        now = long_acts.state(key)
        if now is not None and not now["going"]:
            return now
        time.sleep(0.01)
    raise AssertionError(f"{key} was still going after {WAIT} seconds")


def held(gate: threading.Event, answer: dict):
    """Work that waits on a held lock, then answers."""
    def work() -> dict:
        assert gate.wait(WAIT)
        return answer
    return work


def no_problem(error: BaseException) -> None:
    raise AssertionError(f"no problem was expected, got {type(error).__name__}")


def test_a_start_answers_at_once_while_its_work_is_held_and_its_end_is_read_from_its_state():
    gate = threading.Event()
    began = time.monotonic()

    run = long_acts.start("merge:held", held(gate, {"merged": [1]}), busy=BUSY, problem=no_problem)

    assert time.monotonic() - began < 2
    going = long_acts.state("merge:held")
    assert going == {"run": run, "going": True, "result": None, "refused": None, "failed": False}
    gate.set()
    assert ended("merge:held") == {"run": run, "going": False, "result": {"merged": [1]}, "refused": None, "failed": False}


def test_a_second_start_of_the_same_key_is_refused_in_words_while_the_first_goes_on():
    gate = threading.Event()
    first = long_acts.start("merge:twice", held(gate, {"merged": [1]}), busy=BUSY, problem=no_problem)
    second = []

    with pytest.raises(ValueError, match="This is being done now"):
        long_acts.start("merge:twice", lambda: second.append("ran") or {}, busy=BUSY, problem=no_problem)

    gate.set()
    assert ended("merge:twice")["run"] == first and second == []


def test_two_starts_at_the_same_moment_run_the_work_once():
    gate = threading.Event()
    ran, refused = [], []

    def work() -> dict:
        ran.append(1)
        assert gate.wait(WAIT)
        return {}

    def press() -> None:
        try:
            long_acts.start("merge:race", work, busy=BUSY, problem=no_problem)
        except ValueError:
            refused.append(1)

    presses = [threading.Thread(target=press) for _ in range(8)]
    for one in presses:
        one.start()
    for one in presses:
        one.join(WAIT)
    gate.set()
    ended("merge:race")

    assert len(ran) == 1 and len(refused) == 7


def test_another_key_is_not_held_by_one_that_goes_on():
    gate = threading.Event()
    long_acts.start("merge:team-1", held(gate, {}), busy=BUSY, problem=no_problem)

    long_acts.start("merge:team-2", lambda: {"merged": [2]}, busy=BUSY, problem=no_problem)

    assert ended("merge:team-2")["result"] == {"merged": [2]}
    assert long_acts.state("merge:team-1")["going"] is True
    gate.set()
    ended("merge:team-1")


def test_once_ended_the_same_key_starts_again_with_a_new_run():
    first = long_acts.start("merge:again", lambda: {"merged": [1]}, busy=BUSY, problem=no_problem)
    ended("merge:again")

    second = long_acts.start("merge:again", lambda: {"merged": [2]}, busy=BUSY, problem=no_problem)

    assert second != first and ended("merge:again") == {
        "run": second, "going": False, "result": {"merged": [2]}, "refused": None, "failed": False}


@pytest.mark.parametrize("refusal", [ValueError("This folder has unsaved changes."), LookupError("That copy is gone.")])
def test_a_refusal_of_the_work_is_kept_in_its_words(refusal):
    def work() -> dict:
        raise refusal

    long_acts.start("merge:refused", work, busy=BUSY, problem=no_problem)

    assert ended("merge:refused") | {"run": None} == {
        "run": None, "going": False, "result": None, "refused": str(refusal), "failed": False}


def test_a_failure_is_noted_by_its_kind_and_read_as_failed_never_as_going():
    noted = []

    def work() -> dict:
        raise OSError("C:\\Users\\someone\\private path")

    long_acts.start("merge:failed", work, busy=BUSY, problem=noted.append)

    now = ended("merge:failed")
    assert now["failed"] is True and now["refused"] is None and now["result"] is None
    assert [type(error) for error in noted] == [OSError]


def test_an_act_whose_thread_is_stopped_short_is_read_as_failed_not_going():
    def work() -> dict:
        raise SystemExit  # what stops a thread short of an answer

    long_acts.start("merge:cut", work, busy=BUSY, problem=lambda error: None)

    now = ended("merge:cut")
    assert now["going"] is False and now["failed"] is True


def test_an_unknown_key_has_no_state():
    assert long_acts.state("merge:never") is None


def test_when_the_engine_closes_mid_act_the_act_ends_as_it_would_have(tmp_path: Path):
    """A program that ends while an act goes on waits for it: a merge is never cut off by a closing engine.
    A program that is killed takes its acts with it: its state, in memory, goes too, so nothing says "going"."""
    done = tmp_path / "done.txt"
    program = (
        "import importlib.util, sys, time\n"
        f"spec = importlib.util.spec_from_file_location('closing_addon', r'{ADDON_DIR / '__init__.py'}', "
        f"submodule_search_locations=[r'{ADDON_DIR}'])\n"
        "module = importlib.util.module_from_spec(spec); sys.modules['closing_addon'] = module\n"
        "spec.loader.exec_module(module)\n"
        "from closing_addon import long_acts\n"
        "def work():\n"
        "    time.sleep(1)\n"
        f"    open(r'{done}', 'w').write('ended')\n"
        "    return {}\n"
        "long_acts.start('merge:closing', work, busy='busy', problem=lambda error: None)\n"
        "print(long_acts.state('merge:closing')['going'])\n"
    )

    ran = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=WAIT, check=True)

    assert ran.stdout.strip() == "True"  # it was going when the program's last line ran
    assert done.read_text(encoding="utf-8") == "ended"
