# 249: the guard's restructure, slice 0: the tests that must exist before any rule moves

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard. Tests and one test tool only: no line of the add-on changes
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** no. The approach is brief 247's, slice 0, with the changes of review 248 (both on `main`; the ledger's ruling of 27 November 2026: four slices first). Where they and the code disagree, stop and report

## Goal

Before `guard.before_tool` becomes an ordered list (slice 1) and the ten circular imports go (slices 8 and 9), the tests that would catch a mistake in those slices exist and pass on today's code. Today's problem: the proof named in the plan is not built, and review 248 showed where it would miss. The next change: slice 1 becomes a move that is checked by a machine, not by reading.

## Read first

- `docs/process/briefs/247-the-guards-hook-as-an-ordered-list-approach.md`: parts 1, 2, 4 (slice 0) and 5
- `docs/process/briefs/248-a-review-of-the-plan-for-the-guards-hook.md`: the Report, whole
- `docs/process/briefs/244-the-guard-pinned-through-its-public-hooks.md`: the Report (what the net does not reach)
- `joybot-engine/tests/test_guard_hooks.py` (the pattern to copy: through `register` only)

## Build, in this order, each test seen to do its job

1. **The cycle test** (`test_import_cycles.py`): finds every pair of the add-on's modules that import each other, deferred imports included, and asserts the set is exactly today's ten (named in 244's Approach), written so that later slices only delete names from it. Show it fails when a new pair is added in a scratch copy.
2. **Through the hooks, in `test_guard_rule_order.py`:** the cards and order pairs brief 247's slice 0 lists (21's "cannot read", 14's go and card, 17's card, 29's delete card, and the new order pairs), where they can be reached with public calls. Each that cannot: named in the Report with why.
3. **`plugin_install` refused where nobody watches** (review 248): one test through the hooks that says what is on the Approvals list afterwards. If the request is missing, as the review read, pin it as a strict expected failure with the reason, as 244 did for the message to a chat; do not fix it.
4. **The quiet patch** (review 248): show, by a test or a scratch run described in the Report, whether `setattr(guard, "handoff", …)` at `test_guard_actions.py:735` reaches rule 22 today. Then a small check, run over `joybot-engine/tests`, that lists every place a test patches or reaches a name on `guard` (direct, through a helper, a variable or a table): the census slice 1 will use. Put the list in `docs/process/briefs/249-…` Report as counts by name, and the tool beside the tests.
5. **The trace recorder** (`tests/trace_guard.py`, loaded only with `-p`): records, for every call a test makes to any of the guard's hooks (`pre_tool_call` both, `pre_llm_call`, `transform_llm_output`, and the observers' effects that the plan's slices 4 and 5 would touch), the hook, the call, the answer, **the log notes written**, and what was put on the Approvals list; with temp paths, random names and ports made the same. Run it twice on `main` over the 33 files that call the hook: the two runs must be **identical**, line for line. If they are not, find why and fix the recorder, or list the tests left out and why. Say what it records on Linux for the Vault's rule (review 248: hardly anything) and what the orchestrator must therefore run on Windows.
6. **The pin test's shape** for slice 1 (not the test itself, the list does not exist yet): write in the Report how it will read more than names (review 248), in three lines.

## In scope

New files in `joybot-engine/tests`. "Report" in this file.

## Not in scope

Any file of the add-on, `VERSION` included. Any existing test. The engine's folders. Known issues, the ledger, the board.

## Constraints

- Tests in `test_guard_rule_order.py` import no private name of the add-on and patch nothing, as `test_guard_hooks.py`. The cycle test and the census read source files only.
- No test asserts a time. What needs Windows skips elsewhere with a reason and must really run on Windows: the orchestrator runs every new file there. Files compared as written are written as exact bytes.
- No new dependency.

## Threat note

The risk is a proof with holes: slice 1 passes it and a rule's side effect has moved. The Report says, plainly, which kinds of change the finished slice-0 proof would still not see.

## Skills to load

`tdd`.

## Done when

- `python -m pytest joybot-engine/tests/test_import_cycles.py joybot-engine/tests/test_guard_rule_order.py joybot-engine/tests/test_guard_hooks.py -q -p no:cacheprovider` passes on Linux; ruff passes; `git diff --stat origin/main -- joybot-engine/addon` prints nothing; the engine check prints nothing.
- The two trace runs are identical, and the command that makes and compares them is in the Report.
- The Report (30 lines at most): what was built, what could not be reached, the census counts, what the proof still does not see, and the two questions.

## Stop and report if

- the same error or failed check comes a second time
- the trace cannot be made identical between two runs of the same code
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification