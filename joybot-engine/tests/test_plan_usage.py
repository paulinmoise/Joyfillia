"""Calls made on a subscription plan: counted as plan calls, never shown as $0.00, and in no Budget.
And every call keeps the conversation it belongs to, which is what a Mission's cost is added up from."""

import sqlite3
from decimal import Decimal
from pathlib import Path

import pytest
from conftest import part

guard = part("guard")
store_part = part("store")
books_part = part("books")
budget = part("budget")

EVER = "2000-01-01T00:00:00Z"
USAGE = {"input_tokens": 10, "output_tokens": 5}
CODEX = ("gpt-5.3-codex", "openai-codex", "", USAGE)


class Estimate:
    """What Hermes's own estimate answers."""

    def __init__(self, amount, status):
        self.amount_usd, self.status = amount, status


@pytest.fixture
def hermes_says(monkeypatch):
    import agent.usage_pricing as pricing

    def say(amount, status):
        monkeypatch.setattr(pricing, "estimate_usage_cost", lambda *args, **kwargs: Estimate(amount, status))

    return say


@pytest.fixture
def books(root: Path):
    store = store_part.BrainStore(root / "joybot")
    yield books_part.Books(store)
    store.close()


def record(books, call_id, *, agent="frank", cost=None, billing="unknown", session="s1"):
    return books.record_spend(
        call_id=call_id, agent=agent, kind="turn", model="m", provider="p", tokens={}, cost_usd=cost,
        billing=billing, session_id=session,
    )


# ── what Hermes's estimate means ─────────────────────────────────────────────


def test_a_call_on_a_plan_has_no_price_and_is_told_apart(hermes_says):
    hermes_says(Decimal(0), "included")
    assert guard.price(*CODEX) is None
    assert guard.on_plan(*CODEX) is True


def test_a_priced_call_is_not_a_plan_call(hermes_says):
    hermes_says(Decimal("0.03"), "estimated")
    assert guard.price(*CODEX) == 0.03
    assert guard.on_plan(*CODEX) is False


def test_a_free_model_costs_nothing_and_is_not_on_a_plan(hermes_says):
    hermes_says(Decimal(0), "estimated")
    assert guard.price(*CODEX) == 0.0
    assert guard.on_plan(*CODEX) is False


LISTED = ("prompt", "completion", "input_cache_read", "input_cache_write", "request")


@pytest.mark.parametrize("prices,cost", [
    (("0", "0", None, None, None), 0.0),        # a free model: its list names no price for the cache
    (("0", "0", "0", None, "0"), 0.0),
    (("0", "0", None, "0.000001", None), None),  # another price above $0: not free, so not known
    (("0", "0.000002", None, None, None), None),
    (("0.000001", "0", None, None, None), None),
    (("0", None, None, None, None), None),       # a price that is not said is never $0
    ((None, None, None, None, "0"), None),
    (("0", "0", None, None, "-1"), None),        # the engine's "it varies"
    (("-1", "-1", "-1", None, None), None),
])
def test_a_call_that_reads_the_cache_costs_nothing_only_on_a_free_model(monkeypatch, prices, cost):
    import agent.usage_pricing as pricing

    listed = {"pricing": {name: price for name, price in zip(LISTED, prices) if price is not None}}
    monkeypatch.setattr(pricing, "fetch_model_metadata", lambda *args, **kwargs: {"z/free": listed})
    used = {"input_tokens": 16, "output_tokens": 13, "cache_read_tokens": 256, "cache_write_tokens": 9}

    call = ("z/free", "openrouter", "https://openrouter.ai/api/v1", used)
    assert guard.price(*call) == cost
    assert guard.price("z/other", *call[1:]) is None
    assert guard.on_plan(*call) is False


def test_a_price_of_nothing_on_a_list_read_by_a_bare_name_is_no_proof(monkeypatch):
    import agent.usage_pricing as pricing

    zero = Decimal(0)
    for version, free in (("models.dev", False), ("openrouter-models-api", True), ("openai-compatible-models-api", True)):
        entry = pricing.PricingEntry(zero, zero, source="provider_models_api", pricing_version=version)
        monkeypatch.setattr(pricing, "get_pricing_entry", lambda *args, entry=entry, **kwargs: entry)
        used = {"input_tokens": 16, "output_tokens": 13, "cache_read_tokens": 256}
        assert guard.price("m", "somebody", "", used) == (0.0 if free else None)


def test_an_estimate_that_fails_is_neither_priced_nor_on_a_plan(monkeypatch):
    import agent.usage_pricing as pricing

    def broken(*args, **kwargs):
        raise RuntimeError("moved")

    monkeypatch.setattr(pricing, "estimate_usage_cost", broken)
    assert guard.price(*CODEX) is None
    assert guard.on_plan(*CODEX) is False
    assert guard.on_plan("m", "p", "", None) is False


# ── the books ────────────────────────────────────────────────────────────────


def test_a_call_on_a_plan_is_recorded_as_on_plan_not_as_zero_dollars(books):
    record(books, "c1", billing="on_plan")
    record(books, "c2", billing="on_plan", agent="shema")
    record(books, "c3", cost=0.02, billing="priced")
    record(books, "c4")

    spent = books.spent(since=EVER)

    assert (spent.on_plan_calls, spent.on_plan_by_agent) == (2, {"frank": 1, "shema": 1})
    assert (spent.unpriced_calls, spent.unpriced_by_agent, spent.unpriced_models) == (1, {"frank": 1}, ("m",))
    assert (spent.company, spent.by_agent) == (0.02, {"frank": 0.02})


def test_a_plan_call_never_carries_an_amount(books):
    record(books, "c1", cost=0.0, billing="on_plan")
    spent = books.spent(since=EVER)
    assert (spent.by_agent, spent.on_plan_calls) == ({}, 1)


def test_plan_calls_are_in_no_budget(books):
    for n in range(40):
        record(books, f"c{n}", billing="on_plan")
    spent = books.spent(since=EVER)
    assert budget.reached("frank", spent, budget.Budgets(company_per_day=0.01, agent_per_day=0.01)) is None


def test_a_billing_word_nobody_knows_is_refused(books):
    with pytest.raises(ValueError):
        record(books, "c1", billing="gift")


def test_every_call_keeps_the_conversation_it_belongs_to(books):
    record(books, "c1", cost=0.02, billing="priced", session="s1")
    record(books, "c2", cost=0.05, billing="priced", session="s2")
    record(books, "c3", billing="on_plan", session="s2")
    record(books, "c4", session="s3")

    mission = books.spent(since=EVER, sessions=["s2", "s3"])

    assert (mission.company, mission.on_plan_calls, mission.unpriced_calls) == (0.05, 1, 1)
    assert books.spent(since=EVER, sessions=[]).company == 0
    assert books.spent(since=EVER).company == pytest.approx(0.07)


def test_calls_counted_by_an_older_version_keep_their_meaning(root: Path):
    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db")
    for step in store_part._SCHEMA[:5]:
        for statement in step:
            old.execute(statement)
    old.execute("PRAGMA user_version = 5")
    insert = (
        "INSERT INTO spend (call_id, agent, at, kind, model, provider, input_tokens, output_tokens,"
        " cache_read_tokens, cache_write_tokens, cost_usd) VALUES (?, 'frank', '2026-11-16T09:00:00Z', 'turn', 'm', 'p', 0, 0, 0, 0, ?)"
    )
    old.execute(insert, ("old-priced", 0.04))
    old.execute(insert, ("old-unknown", None))
    old.commit()
    old.close()

    store = store_part.BrainStore(folder)
    try:
        spent = books_part.Books(store).spent(since=EVER)
        assert (spent.company, spent.unpriced_calls, spent.on_plan_calls) == (0.04, 1, 0)
    finally:
        store.close()


# ── the hook ─────────────────────────────────────────────────────────────────


def test_the_hook_records_a_plan_call_with_its_conversation(root: Path, monkeypatch, hermes_says):
    hermes_says(Decimal(0), "included")
    monkeypatch.setattr(guard, "_home", lambda: root)
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)

    guard.on_api_request(
        api_request_id="r1", session_id="s7", turn_id="t1", api_call_count=1, model="gpt-5.3-codex",
        provider="openai-codex", base_url="", usage=dict(USAGE),
    )

    store = store_part.BrainStore(root / "joybot")
    try:
        spent = books_part.Books(store).spent(since=EVER, sessions=["s7"])
        assert (spent.on_plan_calls, spent.on_plan_by_agent, spent.company, spent.unpriced_calls) == (1, {"default": 1}, 0, 0)
    finally:
        store.close()
