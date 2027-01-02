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

Sonnet 5.6, high, 2 January 2027, `3a6dac26097`. From reading alone, nothing run. **Verdict: merge with should-fix (1, 2).**
No paid call found that reads as free on the road the brief describes (OpenRouter): $0 needs both main prices said as zero, and any other price above $0 keeps "unknown", `request` and the higher tiers included.
1. **Decide before the merge: a free model loses the brake of a Loop and of a Mission.** Both count each call with no price as a run at $0.05 (`loops.py:395`, `mission_books.py:711`). Written $0, a free call counts as nothing: a Loop's Budget per run ($0.50 unless set) is never reached, against `loop_reached`'s own "a Loop never runs with no limit". To keep it, both queries count `cost_usd IS NULL OR cost_usd = 0`. I did not check what else bounds a run.
2. `addon/joybot/VERSION` is not raised (rule 28).
Small, all in what the engine gives, and as on `main` for a call that reads no cache:
- A cache price of "-1" (varies) is dropped before the rule sees it: $0. The brief's accepted gap.
- Fees the engine never reads (`image`, `web_search`, `internal_reasoning`) are not seen.
- A provider other than OpenRouter or a custom one is looked up by the bare name, which the list gives to the first `vendor/name` it holds: a paid model may read another's $0.
- A provider's own "unknown" (`get_usage_cost`) is overruled by the list. None in the repository has one.
Time: the second look comes from memory or the disk cache. Only where the first fetch failed with no cache at all does it try the network again (up to 5 s to connect, 10 to read). An old list is used when a fetch fails, as the engine itself does.
Nothing else that reads "unknown" loses a warning it needs: Home, Settings, the sidebar and Missions' cost lines stop counting these calls, which is the goal.

**What became of it:** 1 is mended (both brakes count a call with no price or at $0 as $0.05), 2 done at the join. A second look at the last ten lines (the import, and where Stella hears of unseen notes): merge.

## Verification

The orchestrator, 2 January 2027, `VERSION` 194 on the Owner's computer.

- `test_guard.py`, run on the joined branch, failed once: a price the engine knows had come to depend on a second name of the engine's. Mended (`89df43dbbca`): 77 passed. `test_plan_usage.py` 21, `test_loop_budget.py` 23, `test_mission_budget.py` 33, its API 20, `test_budget.py` 36, `test_books.py` 85 passed.
- On the real app, free model: a call and its helper are written as 0.0, and Home's "88 calls today have no known price" stayed at 88.
- Stella's sentence did not work at first. The engine keeps a conversation's standing instructions as they were at its first message, and her chat on Home never ends. The sentence now goes with each question and names the Workspaces. The same question three times: "Our notes say nothing" (before), then an offer to ask, of the wrong Workspace, then the right one.
