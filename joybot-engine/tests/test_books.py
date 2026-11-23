"""Spending, Approval requests and settings, kept in the store all Agents share."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import ADDON_DIR, part

store_part = part("store")
books_part = part("books")

MIDNIGHT = "2026-11-16T00:00:00Z"
T = {"input_tokens": 1200, "output_tokens": 80, "cache_read_tokens": 0, "cache_write_tokens": 0}
DETAIL = {"to": "anna@example.com", "subject": "Quote", "body": "Dear Anna", "command": "agentmail send"}


class Clock:
    def __init__(self, at: str = "2026-11-16T09:00:00Z") -> None:
        self.at = at

    def __call__(self) -> str:
        return self.at


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def books(root: Path, clock: Clock):
    store = store_part.BrainStore(root / "joybot")
    yield books_part.Books(store, now=clock)
    store.close()


def spend(books, call_id: str, agent: str = "frank", cost: float | None = 0.012, *, kind: str = "turn", model: str = "m"):
    return books.record_spend(call_id=call_id, agent=agent, kind=kind, model=model, provider="p", tokens=T, cost_usd=cost)


def ask(books, call_id: str, agent: str = "frank"):
    return books.open_request(
        call_id=call_id, agent=agent, session_id="s1", tool="terminal", kind="email",
        summary="Email to anna@example.com: Quote", detail=DETAIL,
    )


# ── spending ─────────────────────────────────────────────────────────────────


def test_a_model_call_is_counted_once_however_often_it_is_reported(books):
    assert spend(books, "r1") is True
    assert spend(books, "r1") is False

    assert books.spent(since=MIDNIGHT).company == 0.012


def test_spending_adds_up_per_agent_and_for_the_company(books):
    spend(books, "r1", "frank", 0.25)
    spend(books, "r2", "frank", 0.5)
    spend(books, "r3", "shema", 0.125)

    spent = books.spent(since=MIDNIGHT)

    assert spent.by_agent == {"frank": 0.75, "shema": 0.125}
    assert spent.company == 0.875


def test_only_spending_since_the_given_moment_counts(books, clock):
    clock.at = "2026-11-15T23:59:59Z"
    spend(books, "yesterday", cost=0.5)
    clock.at = MIDNIGHT
    spend(books, "today", cost=0.25)

    assert books.spent(since=MIDNIGHT).company == 0.25
    # The desktop sends its midnight with milliseconds.
    assert books.spent(since="2026-11-16T00:00:00.000Z").company == 0.25


def test_a_call_with_no_known_price_is_counted_apart_and_named(books):
    spend(books, "r1", cost=0.25)
    spend(books, "r2", cost=None, model="x/unknown")
    spend(books, "r3", cost=None, model="x/unknown")

    spent = books.spent(since=MIDNIGHT)

    assert spent.company == 0.25
    assert spent.unpriced_calls == 2
    assert spent.unpriced_models == ("x/unknown",)


def test_a_call_that_cost_nothing_is_priced_not_unpriced(books):
    spend(books, "r1", cost=0.0)

    spent = books.spent(since=MIDNIGHT)

    assert (spent.company, spent.unpriced_calls, spent.by_agent) == (0.0, 0, {"frank": 0.0})


def test_helper_calls_count_towards_the_agent_and_the_company(books):
    spend(books, "r1", "frank", 0.25, kind="turn")
    spend(books, "r2", "frank", 0.125, kind="helper")

    assert books.spent(since=MIDNIGHT).by_agent == {"frank": 0.375}


@pytest.mark.parametrize("call_id", ["", "   ", None])
def test_a_call_without_an_id_is_refused(books, call_id):
    with pytest.raises(ValueError):
        spend(books, call_id)


def test_a_kind_of_call_that_does_not_exist_is_refused(books):
    with pytest.raises(ValueError):
        spend(books, "r1", kind="gift")


def test_tokens_that_are_missing_or_not_numbers_count_as_none(books):
    assert books.record_spend(
        call_id="r1", agent="frank", kind="turn", model="m", provider="p",
        tokens={"input_tokens": "many", "output_tokens": None}, cost_usd=0.5,
    )

    assert books.spent(since=MIDNIGHT).company == 0.5


def test_nothing_spent_is_zero_not_missing(books):
    spent = books.spent(since=MIDNIGHT)

    assert (spent.company, spent.by_agent, spent.unpriced_calls, spent.unpriced_models) == (0.0, {}, 0, ())


# ── settings ─────────────────────────────────────────────────────────────────


def test_a_setting_is_kept_changed_and_removed(books):
    assert books.setting("budget.company_per_day") is None

    books.set_setting("budget.company_per_day", "2.00")
    assert books.setting("budget.company_per_day") == "2.00"

    books.set_setting("budget.company_per_day", "")
    assert books.setting("budget.company_per_day") == ""

    books.set_setting("budget.company_per_day", None)
    assert books.setting("budget.company_per_day") is None


# ── Approval requests ────────────────────────────────────────────────────────


def test_a_request_is_opened_once_per_tool_call(books, clock):
    first = ask(books, "t1")
    clock.at = "2026-11-16T10:00:00Z"
    again = books.open_request(
        call_id="t1", agent="shema", session_id="s1", tool="terminal", kind="web", summary="Something else", detail={},
    )

    assert again == first
    assert (first.agent, first.kind, first.summary, first.asked_at) == (
        "frank", "email", "Email to anna@example.com: Quote", "2026-11-16T09:00:00Z",
    )
    assert first.detail == DETAIL
    assert (first.outcome, first.decided_at) == (None, None)
    assert len(books.requests(waiting=True)) == 1


def test_waiting_requests_come_oldest_first_and_decided_ones_newest_first(books, clock):
    for n, at in enumerate(["09:00:00", "09:05:00", "09:10:00", "09:15:00"], start=1):
        clock.at = f"2026-11-16T{at}Z"
        ask(books, f"t{n}")
    clock.at = "2026-11-16T09:20:00Z"
    books.close_request("t1", "approved")
    clock.at = "2026-11-16T09:25:00Z"
    books.close_request("t3", "declined")

    assert [r.call_id for r in books.requests(waiting=True)] == ["t2", "t4"]
    assert [r.call_id for r in books.requests(waiting=False)] == ["t3", "t1"]


def test_decided_requests_can_be_limited_to_those_since_a_moment(books, clock):
    ask(books, "t1")
    ask(books, "t2")
    clock.at = "2026-11-15T23:00:00Z"
    books.close_request("t1", "approved")
    clock.at = "2026-11-16T09:30:00Z"
    books.close_request("t2", "declined")

    assert [r.call_id for r in books.requests(waiting=False, since=MIDNIGHT)] == ["t2"]


def test_closing_a_request_records_what_became_of_it_and_only_once(books, clock):
    ask(books, "t1")
    clock.at = "2026-11-16T09:30:00Z"

    assert books.close_request("t1", "declined") is True
    assert books.close_request("t1", "approved") is False
    assert books.close_request("never-asked", "approved") is False

    [decided] = books.requests(waiting=False)
    assert (decided.outcome, decided.decided_at) == ("declined", "2026-11-16T09:30:00Z")


def test_an_outcome_that_does_not_exist_is_refused(books):
    ask(books, "t1")

    with pytest.raises(ValueError):
        books.close_request("t1", "maybe")

    assert len(books.requests(waiting=True)) == 1


def test_requests_that_can_no_longer_be_answered_are_marked_lost(books, clock):
    clock.at = "2026-11-16T08:00:00Z"
    ask(books, "old-frank", "frank")
    ask(books, "old-shema", "shema")
    ask(books, "old-answered", "frank")
    books.close_request("old-answered", "approved")
    clock.at = "2026-11-16T09:00:00Z"
    ask(books, "new-frank", "frank")
    clock.at = "2026-11-16T09:05:00Z"

    assert books.lose_waiting(agent="frank", asked_before="2026-11-16T09:00:00Z") == 1

    by_id = {r.call_id: r for r in books.requests(waiting=False)}
    assert (by_id["old-frank"].outcome, by_id["old-frank"].decided_at) == ("lost", "2026-11-16T09:05:00Z")
    assert by_id["old-answered"].outcome == "approved"
    assert [r.call_id for r in books.requests(waiting=True)] == ["old-shema", "new-frank"]

    assert books.lose_waiting(asked_before="2026-11-16T09:00:00Z") == 1
    assert [r.call_id for r in books.requests(waiting=True)] == ["new-frank"]


def test_a_request_without_an_id_is_refused(books):
    with pytest.raises(ValueError):
        ask(books, "")


def test_a_detail_that_was_damaged_reads_as_empty_not_as_an_error(books):
    ask(books, "t1")
    books._store.write(lambda db: db.execute("UPDATE approvals SET detail = 'not json' WHERE call_id = 't1'"))

    [waiting] = books.requests(waiting=True)
    assert waiting.detail == {}


# ── the store itself ─────────────────────────────────────────────────────────


def test_a_store_from_plan_2_gains_the_books_and_keeps_its_memories(root, monkeypatch):
    folder = root / "joybot"
    with monkeypatch.context() as earlier:
        earlier.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:3])
        old = store_part.BrainStore(folder)
        old._db.execute(
            "INSERT INTO memories (text, layer, workspace_id, recorded_by, stated_by_owner, source_kind, recorded_at)"
            " VALUES ('Reports are one page', 'company', NULL, 'owner', 1, 'owner', '2026-11-01T00:00:00Z')"
        )
        assert old._db.execute("PRAGMA user_version").fetchone()[0] == 3
        old.close()

    store = store_part.BrainStore(folder)
    books = books_part.Books(store)

    assert spend(books, "r1") is True
    assert [m.text for m in store.recent(store_part.EVERYTHING)] == ["Reports are one page"]
    store.close()


def test_reading_goes_through_the_store(root):
    store = store_part.BrainStore(root / "joybot")

    assert store.read("SELECT ? + 1", (41,)) == [(42,)]
    store.close()


WRITERS = 4
EACH = 300

WRITER = """
import importlib, sys, types
from pathlib import Path

addon, folder, tag, count = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
package = types.ModuleType("gb")
package.__path__ = [str(addon)]
sys.modules["gb"] = package
store_part = importlib.import_module("gb.store")
books_part = importlib.import_module("gb.books")

store = store_part.BrainStore(folder)
books = books_part.Books(store)
for n in range(count):
    # Every third call is reported by two programs: it must be counted once.
    call_id = f"shared-{n}" if n % 3 == 0 else f"{tag}-{n}"
    books.record_spend(call_id=call_id, agent=f"agent-{tag}", kind="turn", model="m", provider="p",
                       tokens={"input_tokens": 10, "output_tokens": 1}, cost_usd=0.25)
store.close()
"""


def test_two_programs_recording_spend_at_once_lose_nothing(root, tmp_path):
    folder = root / "joybot"
    script = tmp_path / "writer.py"
    script.write_text(WRITER)

    writers = [
        subprocess.Popen(
            [sys.executable, str(script), str(ADDON_DIR), str(folder), str(tag), str(EACH)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        for tag in range(WRITERS)
    ]
    outcomes = [(writer.wait(timeout=180), writer.stderr.read()) for writer in writers]

    assert [code for code, _ in outcomes] == [0] * WRITERS, [err[-400:] for _, err in outcomes]

    store = store_part.BrainStore(folder)
    shared = len(range(0, EACH, 3))
    own = (EACH - shared) * WRITERS
    assert store.read("SELECT count(*) FROM spend") == [(shared + own,)]
    assert books_part.Books(store).spent(since="2000-01-01T00:00:00Z").company == (shared + own) * 0.25
    assert store.read("PRAGMA integrity_check") == [("ok",)]
    store.close()


def test_a_request_from_a_run_nobody_watches_can_be_closed_as_such(books):
    ask(books, "t1")

    assert books.close_request("t1", "unattended") is True
    assert [r.outcome for r in books.requests(waiting=False)] == ["unattended"]


def test_requests_that_outlived_the_longest_wait_are_closed_as_timed_out(books, clock):
    clock.at = "2026-11-15T08:00:00Z"
    ask(books, "yesterday")
    clock.at = "2026-11-16T08:30:00Z"
    ask(books, "this-morning")
    clock.at = "2026-11-16T09:00:00Z"

    assert books.lose_waiting(asked_before="2026-11-15T08:55:00Z", outcome="timed_out") == 1

    assert [(r.call_id, r.outcome) for r in books.requests(waiting=False)] == [("yesterday", "timed_out")]
    assert [r.call_id for r in books.requests(waiting=True)] == ["this-morning"]
    with pytest.raises(ValueError):
        books.lose_waiting(asked_before="2026-11-16T09:00:00Z", outcome="maybe")
