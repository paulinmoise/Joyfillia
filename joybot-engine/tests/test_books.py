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


# ── a call on credits, priced at what the service charged (stage 7, phase 12, brief 123) ──────────────


REQ = "req_AbCdEfGh12345678"


def credit_charges(*items):
    return {"charges": [dict(item) for item in items]}


def charged(request_id: str = REQ, credits=7):
    return {"request_id": request_id, "found": True, "model": "quick-model", "credits": credits, "at": 1}


def cost_of(books, call_id: str):
    return books.store.read("SELECT cost_usd, billing FROM spend WHERE call_id = ?", (call_id,))


def test_a_call_on_credits_is_priced_at_the_credits_charged_when_the_charge_comes_first(books):
    assert books.note_credits_call(call_id="t1:api:1", request_id=REQ) is True
    assert books.settle_credits(credit_charges(charged(credits=7))) == 1

    spend(books, "t1:api:1", cost=0.5)  # the engine's estimate

    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.07), "priced")]


def test_a_charge_read_after_the_call_was_counted_replaces_the_engines_estimate(books):
    spend(books, "t1:api:1", cost=None)  # the engine could not price it
    books.note_credits_call(call_id="t1:api:1", request_id=REQ)

    books.settle_credits(credit_charges(charged(credits=12)))

    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.12), "priced")]
    assert books.spent(since=MIDNIGHT).company == pytest.approx(0.12)


def test_a_call_not_on_credits_keeps_the_engines_estimate(books):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ)
    books.settle_credits(credit_charges(charged()))

    spend(books, "other", cost=0.5)

    assert cost_of(books, "other") == [(0.5, "priced")]


def test_a_call_whose_charge_is_not_read_yet_is_unpriced_never_free(books):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ)
    spend(books, "t1:api:1", cost=None)

    spent = books.spent(since=MIDNIGHT)
    assert (spent.company, spent.unpriced_calls) == (0.0, 1)
    assert books.unsettled_credits() == [REQ]


@pytest.mark.parametrize("request_id", [
    "", "short", "x" * 65, "req_with space", "req_\nnewline", "req_é_accent", "req/slash/1234", 12345678, None,
    b"req_AbCdEfGh1234",
], ids=["empty", "short", "long", "space", "newline", "accent", "slash", "number", "none", "bytes"])
def test_a_request_id_that_is_not_the_contracts_shape_is_never_kept(books, request_id):
    assert books.note_credits_call(call_id="t1:api:1", request_id=request_id) is False
    assert books.unsettled_credits() == []


def test_a_call_id_that_cannot_be_kept_is_refused(books):
    assert books.note_credits_call(call_id="", request_id=REQ) is False
    assert books.note_credits_call(call_id="x" * 300, request_id=REQ) is False


@pytest.mark.parametrize("item", [
    {**charged(), "credits": -1}, {**charged(), "credits": 1.5}, {**charged(), "credits": True},
    {**charged(), "credits": "7"}, {**charged(), "credits": 10**9}, {**charged(), "found": False},
    {**charged(), "found": "yes"}, {**charged(), "request_id": "req_SomebodyElse0001"},
    {key: value for key, value in charged().items() if key != "credits"}, "not an object",
], ids=["negative", "fraction", "bool", "text", "huge", "not-found", "found-text", "other-id", "no-credits", "text-item"])
def test_a_charge_that_cannot_be_read_in_full_is_not_applied(books, item):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ)
    spend(books, "t1:api:1", cost=None)

    assert books.settle_credits({"charges": [item]}) == 0

    assert cost_of(books, "t1:api:1") == [(None, "unknown")]
    assert books.unsettled_credits() == [REQ]


@pytest.mark.parametrize("answer", [None, [], {"charges": "x"}, {"charges": None}, {}, "text"],
                         ids=["none", "list", "charges-text", "charges-none", "empty", "text"])
def test_an_answer_that_is_not_the_contracts_changes_nothing(books, answer):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ)

    assert books.settle_credits(answer) == 0
    assert books.unsettled_credits() == [REQ]


def test_a_charge_is_applied_once_and_never_changed_by_a_later_answer(books):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ)
    spend(books, "t1:api:1", cost=None)
    books.settle_credits(credit_charges(charged(credits=3)))

    assert books.settle_credits(credit_charges(charged(credits=900))) == 0
    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.03), "priced")]
    assert books.unsettled_credits() == []


def test_unsettled_calls_are_asked_at_most_a_hundred_at_once_and_only_for_a_day(books, clock):
    for number in range(120):
        books.note_credits_call(call_id=f"t{number}:api:1", request_id=f"req_{number:014d}")
    assert len(books.unsettled_credits()) == 100

    clock.at = "2026-11-17T09:00:01Z"
    assert books.unsettled_credits() == []


def test_old_records_of_calls_on_credits_are_let_go(books, clock):
    books.note_credits_call(call_id="old:api:1", request_id="req_OldOldOld00001")
    clock.at = "2026-11-30T09:00:00Z"
    books.note_credits_call(call_id="new:api:1", request_id=REQ)

    kept = books.store.read("SELECT key FROM settings WHERE key LIKE ?", (books_part.CREDITS_CALL_KEY + "%",))
    assert kept == [(books_part.CREDITS_CALL_KEY + "new:api:1",)]


# ── the wrapper round the engine's call to the model ──


class Answer:
    def __init__(self, id):
        self.id = id


def wrapper(books, fetched, *, credits_url="http://127.0.0.1:9/v1/models", notes=None):
    from contextlib import contextmanager

    @contextmanager
    def open_books():
        yield books

    def fetch(store, request_ids):
        fetched.append(list(request_ids))
        return credit_charges(*(charged(rid, 5) for rid in request_ids))

    return books_part.credits_middleware(
        open_books, (lambda operation, error: notes.append(operation)) if notes is not None else None,
        is_credits=lambda base_url: base_url == credits_url, fetch=fetch,
    )


def test_the_wrapper_reads_the_request_id_of_a_call_on_credits_and_settles_it(books):
    fetched: list = []
    calls: list = []
    answer = Answer(REQ)

    def next_call(payload=None):
        calls.append(payload)
        return answer

    got = wrapper(books, fetched)(request={"model": "quick-model"}, next_call=next_call,
                                  base_url="http://127.0.0.1:9/v1/models", api_request_id="t1:api:1")

    assert got is answer and len(calls) == 1
    books_part.wait_for_settling()
    assert fetched == [[REQ]]
    spend(books, "t1:api:1", cost=0.9)
    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.05), "priced")]


def test_the_wrapper_leaves_a_call_to_another_provider_alone(books):
    fetched: list = []
    answer = Answer(REQ)

    got = wrapper(books, fetched)(request={}, next_call=lambda payload=None: answer,
                                  base_url="https://openrouter.ai/api/v1", api_request_id="t1:api:1")

    assert got is answer and fetched == []
    assert books.unsettled_credits() == []


@pytest.mark.parametrize("bad_id", ["stream-" + "0" * 70, "req bad", None, 42, "x" * 10_000],
                         ids=["stream-stub", "space", "none", "number", "huge"])
def test_the_wrapper_keeps_no_request_id_it_cannot_read_and_still_returns_the_answer(books, bad_id):
    fetched: list = []
    notes: list = []
    answer = Answer(bad_id)

    got = wrapper(books, fetched, notes=notes)(request={}, next_call=lambda payload=None: answer,
                                               base_url="http://127.0.0.1:9/v1/models", api_request_id="t1:api:1")

    assert got is answer and fetched == []
    assert books.unsettled_credits() == []
    assert notes == ["read a call on credits"]


def test_the_wrapper_never_raises_into_the_turn_when_the_service_cannot_be_asked(books):
    notes: list = []
    answer = Answer(REQ)

    def fetch(store, request_ids):
        raise RuntimeError("no answer")

    from contextlib import contextmanager

    @contextmanager
    def open_books():
        yield books

    wrapped = books_part.credits_middleware(open_books, lambda operation, error: notes.append(operation),
                                            is_credits=lambda base_url: True, fetch=fetch)
    got = wrapped(request={}, next_call=lambda payload=None: answer, base_url="x", api_request_id="t1:api:1")
    books_part.wait_for_settling()

    assert got is answer
    assert books.unsettled_credits() == [REQ]  # asked again after the next call on credits
    assert notes == ["read a call on credits"]


def test_the_wrapper_lets_the_models_own_failure_through_untouched(books):
    def next_call(payload=None):
        raise ConnectionError("the model is away")

    with pytest.raises(ConnectionError):
        wrapper(books, [])(request={}, next_call=next_call, base_url="http://127.0.0.1:9/v1/models",
                           api_request_id="t1:api:1")



# ── send back 1 (review 124): an estimate until the charge comes, one charge per request id, the read after the turn ──


PRICES = {"quick-model": 2, "large-model": 12}


def test_a_call_whose_charge_is_not_read_counts_at_the_engines_estimate_until_it_comes(books):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ, estimate=2)
    spend(books, "t1:api:1", cost=0.4)

    assert cost_of(books, "t1:api:1") == [(0.4, "priced")]
    assert books.spent(since=MIDNIGHT).company == pytest.approx(0.4)

    books.settle_credits(credit_charges(charged(credits=7)))
    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.07), "priced")]


def test_on_a_model_the_engine_cannot_price_it_counts_at_the_usual_turn_until_the_charge_comes(books):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ, estimate=12)
    spend(books, "t1:api:1", cost=None)

    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.12), "priced")]

    books.settle_credits(credit_charges(charged(credits=3)))
    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.03), "priced")]


@pytest.mark.parametrize("estimate", [-1, 1.5, True, "2", 10**9], ids=["negative", "fraction", "bool", "text", "huge"])
def test_an_estimate_that_cannot_be_read_is_not_kept(books, estimate):
    assert books.note_credits_call(call_id="t1:api:1", request_id=REQ, estimate=estimate) is True
    spend(books, "t1:api:1", cost=None)

    assert cost_of(books, "t1:api:1") == [(None, "unknown")]


def test_a_request_id_shown_twice_pays_once_and_the_second_call_counts_at_its_own_estimate(books):
    books.note_credits_call(call_id="t1:api:1", request_id=REQ, estimate=2)
    books.note_credits_call(call_id="t1:api:2", request_id=REQ, estimate=12)
    assert books.credits_call_repeated("t1:api:1") is False
    assert books.credits_call_repeated("t1:api:2") is True
    assert books.unsettled_credits() == [REQ]

    assert books.settle_credits(credit_charges(charged(credits=7))) == 1
    spend(books, "t1:api:1", cost=None)
    spend(books, "t1:api:2", cost=None)
    spend(books, "t1:api:3", cost=None)

    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.07), "priced")]
    assert cost_of(books, "t1:api:2") == [(pytest.approx(0.12), "priced")]  # its own estimate, never the charge
    assert books.settle_credits(credit_charges(charged(credits=7))) == 0


def test_the_usual_turn_of_a_model_is_read_from_the_prices_kept(books):
    assert books.credits_usual_turn("quick-model") is None  # nothing kept yet

    books.keep_credits_prices(PRICES)

    assert books.credits_usual_turn("quick-model") == 2
    assert books.credits_usual_turn("other-model") == 12  # a model not priced counts at the dearest
    assert books.credits_usual_turn(None) == 12


@pytest.mark.parametrize("prices", [{"quick-model": -1}, {"quick-model": "2"}, {"": 2}, ["quick-model"], {"a": True}],
                         ids=["negative", "text", "empty-name", "list", "bool"])
def test_prices_that_cannot_be_read_are_not_kept(books, prices):
    books.keep_credits_prices(PRICES)

    books.keep_credits_prices(prices)

    assert books.credits_usual_turn("quick-model") is None


def test_the_charge_is_read_after_the_call_returns_and_the_estimate_counts_meanwhile(books):
    import threading

    books.keep_credits_prices(PRICES)
    asked = threading.Event()
    answer_now = threading.Event()
    answer = Answer(REQ)
    from contextlib import contextmanager

    @contextmanager
    def open_books():
        yield books

    def fetch(store, request_ids):
        asked.set()
        assert answer_now.wait(10)
        return credit_charges(*(charged(rid, 5) for rid in request_ids))

    wrapped = books_part.credits_middleware(open_books, None, is_credits=lambda base_url: True, fetch=fetch)
    got = wrapped(request={"model": "large-model"}, next_call=lambda payload=None: answer, base_url="x",
                  api_request_id="t1:api:1")

    assert got is answer  # back to the engine before the service was asked for the charge
    spend(books, "t1:api:1", cost=None)
    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.12), "priced")]
    answer_now.set()
    books_part.wait_for_settling()
    assert asked.is_set()
    assert cost_of(books, "t1:api:1") == [(pytest.approx(0.05), "priced")]


def test_the_wrapper_notes_a_request_id_that_came_back_twice(books):
    notes: list = []
    wrapped = wrapper(books, [], notes=notes)
    for engine_id in ("t1:api:1", "t1:api:2"):
        wrapped(request={}, next_call=lambda payload=None: Answer(REQ), base_url="http://127.0.0.1:9/v1/models",
                api_request_id=engine_id)
    books_part.wait_for_settling()

    assert notes == ["a request id came back twice"]
