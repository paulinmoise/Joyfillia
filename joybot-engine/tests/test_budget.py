"""The two daily Budgets, as rules. No store and no Hermes here."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from conftest import part

budget = part("budget")
Spent = part("books").Spent


def spent(company: float = 0.0, unpriced: int = 0, **by_agent: float) -> Spent:
    return Spent(company=company, by_agent=dict(by_agent), unpriced_calls=unpriced, unpriced_models=())


def settings(**values: str):
    names = {"company": budget.COMPANY_KEY, "agent": budget.AGENT_KEY}
    kept = {names[name]: value for name, value in values.items()}
    return kept.get


# ── reading and writing the amounts ──────────────────────────────────────────


def test_budgets_never_set_start_at_two_dollars_and_one_dollar():
    assert budget.read_budgets(settings()) == budget.Budgets(company_per_day=2.00, agent_per_day=1.00)


def test_budgets_are_read_as_they_were_set():
    assert budget.read_budgets(settings(company="5.50", agent="0.25")) == budget.Budgets(5.5, 0.25)


def test_an_emptied_budget_means_no_limit_not_zero():
    budgets = budget.read_budgets(settings(company="", agent=""))

    assert budgets == budget.Budgets(company_per_day=None, agent_per_day=None)


@pytest.mark.parametrize("damaged", ["abc", "-4", "0", "nan", "inf", "1e999", "2,50", " "])
def test_a_budget_that_cannot_be_read_falls_back_to_the_default_not_to_no_limit(damaged):
    assert budget.read_budgets(settings(company=damaged, agent=damaged)) == budget.Budgets(2.00, 1.00)


def test_a_setting_that_cannot_be_fetched_falls_back_to_the_default():
    def broken(_key):
        raise OSError("the store is locked")

    assert budget.read_budgets(broken) == budget.Budgets(2.00, 1.00)


@pytest.mark.parametrize("value", [0, -1, "abc", 10001, float("nan"), float("inf"), True, [2], 0.004])
def test_an_amount_that_makes_no_sense_is_refused_in_words(value):
    with pytest.raises(ValueError) as refusal:
        budget.checked_amount(value)

    assert str(refusal.value) == "A Budget is an amount in dollars from $0.01 to $10,000, or empty for no limit."


def test_amounts_are_kept_to_the_cent():
    assert budget.checked_amount(1.239) == 1.24
    assert budget.checked_amount("2") == 2.0
    assert budget.checked_amount(" 0.5 ") == 0.5
    assert budget.checked_amount(10000) == 10000.0
    assert budget.checked_amount(0.01) == 0.01
    assert budget.store_value(2) == "2.00"
    assert budget.store_value(0.1 + 0.2) == "0.30"


def test_no_amount_means_no_limit():
    assert budget.checked_amount(None) is None
    assert budget.checked_amount("") is None
    assert budget.checked_amount("   ") is None
    assert budget.store_value(None) == ""


def test_what_is_stored_reads_back_as_the_same_budget():
    for amount in (None, 0.01, 1.24, 2.0, 10000.0):
        kept = budget.store_value(amount)
        assert budget.read_budgets(settings(company=kept, agent=kept)) == budget.Budgets(amount, amount)


# ── the day ──────────────────────────────────────────────────────────────────


def test_the_day_starts_at_local_midnight():
    seoul = datetime(2026, 11, 16, 0, 30, tzinfo=ZoneInfo("Asia/Seoul"))
    kigali = datetime(2026, 11, 16, 23, 59, tzinfo=ZoneInfo("Africa/Kigali"))

    assert budget.start_of_day(seoul) == "2026-11-15T15:00:00Z"
    assert budget.start_of_day(kigali) == "2026-11-15T22:00:00Z"


def test_a_minute_before_midnight_still_belongs_to_the_day_before():
    late = datetime(2026, 11, 15, 23, 59, 59, tzinfo=ZoneInfo("Asia/Seoul"))

    assert budget.start_of_day(late) == "2026-11-14T15:00:00Z"


def test_the_day_needs_a_clock_that_knows_its_time_zone():
    with pytest.raises(ValueError):
        budget.start_of_day(datetime(2026, 11, 16, 0, 30))


# ── when a Budget is reached ─────────────────────────────────────────────────


def test_an_agent_under_both_budgets_carries_on():
    assert budget.reached("frank", spent(1.99, frank=0.99), budget.Budgets(2.0, 1.0)) is None


def test_reaching_the_company_budget_stops_every_agent():
    everyone = spent(2.0, frank=0.10, shema=1.90)

    assert budget.reached("frank", everyone, budget.Budgets(2.0, 5.0)) == budget.Reached("company", 2.0, 2.0)
    assert budget.reached("teta", everyone, budget.Budgets(2.0, 5.0)) == budget.Reached("company", 2.0, 2.0)


def test_reaching_its_own_budget_stops_only_that_agent():
    everyone = spent(1.25, frank=1.02, shema=0.23)

    assert budget.reached("frank", everyone, budget.Budgets(2.0, 1.0)) == budget.Reached("agent", 1.0, 1.02)
    assert budget.reached("shema", everyone, budget.Budgets(2.0, 1.0)) is None


def test_the_company_budget_is_named_first_when_both_are_reached():
    assert budget.reached("frank", spent(2.5, frank=1.5), budget.Budgets(2.0, 1.0)).which == "company"


def test_with_no_limit_nothing_is_ever_reached():
    assert budget.reached("frank", spent(900.0, frank=900.0), budget.Budgets(None, None)) is None
    assert budget.reached("frank", spent(900.0, frank=0.5), budget.Budgets(None, 1.0)) is None
    assert budget.reached("frank", spent(1.0, frank=1.0), budget.Budgets(2.0, None)) is None


def test_unpriced_calls_do_not_count_towards_a_budget():
    assert budget.reached("frank", spent(0.0, unpriced=400), budget.Budgets(0.01, 0.01)) is None


def test_the_pause_message_names_the_budget_what_was_spent_and_what_to_do():
    assert budget.pause_message(budget.Reached("company", 2.0, 2.03)) == (
        "I have stopped. Today's Company Budget of $2.00 is used up ($2.03 spent). "
        "You can raise it in Settings, under Budgets, or I carry on tomorrow."
    )
    assert budget.pause_message(budget.Reached("agent", 1.0, 1.02)) == (
        "I have stopped. My Budget for today, $1.00, is used up ($1.02 spent). "
        "You can raise it in Settings, under Budgets, or I carry on tomorrow."
    )


def test_a_refused_tool_is_told_to_stop_and_tell_the_owner():
    reached = budget.Reached("agent", 1.0, 1.02)

    assert budget.tool_refusal(reached) == (
        budget.pause_message(reached) + " Do not call any more tools. Tell the Owner this now."
    )


def test_large_amounts_are_written_with_thousands_separators():
    assert "$1,250.00" in budget.pause_message(budget.Reached("company", 1250.0, 1300.5))
    assert "$1,300.50" in budget.pause_message(budget.Reached("company", 1250.0, 1300.5))
