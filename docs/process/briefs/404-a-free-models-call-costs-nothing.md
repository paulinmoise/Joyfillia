# 404: a free model's call costs nothing

- **Tier:** 3 by its place (Budgets), small by its size. Reviewed by another model before the merge
- **Way of working:** turn-based
- **Built by:** the orchestrator (the brief costs more than the work), branch `free-calls-cost-nothing`
- **Review:** Sonnet 5.6, high, thread thr_wkjaa8acqm (the reviewer of [399](399-review-of-357.md)), after its part 2

## Goal

A person on a free model is not told "61 calls today have no known price, so no Budget counts them". Seen on the test app on 2 January 2027: of 87 calls on a `:free` model, 78 stood as "unknown".

Why: the price list gives such a model $0 for words in and $0 for words out, and no price for words read from the cache. The engine's estimate then says "unknown" for every call that reads the cache, which is every turn after the first.

## The rule, and where it belongs

`guard.price` alone. When the engine gives no amount, and the price list says $0 in **and** $0 out, and no other price on it is above $0, the call costs $0 and is "priced". In every other case it stays as it is: a price that is not said is never $0.

Today's problem: solved for new calls; old rows stay as they were written. The next change: no harder, one function.

## Threat note

The harm would be a paid call written as free: a Budget that does not hold. So: both main prices must be said and be zero; a model that is not on the list, a price of "it varies" (negative), and a plan stay as before. One gap, accepted: a list that says $0 in, $0 out and "varies" for the cache only, which the engine gives back as "not said". No provider on the list is known to do that.

## Done when

- The new tests fail on the old code: 2 failed, 18 passed; on the new: 20 passed (run 2 January, `test_plan_usage.py`).
- `test_guard.py`, `test_books.py`, `test_light.py`, `test_loop_budget.py`, `test_mission*`'s Budget tests pass; `ruff`; the engine's diff empty.
- On the real app: a new turn on the free model is written with `cost_usd` 0 and "priced", and the count on Home stops growing.

## Review

(The reviewer: what you tried to make a paid call read as free, and a verdict.)

## Verification
