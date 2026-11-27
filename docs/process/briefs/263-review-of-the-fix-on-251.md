# 263: review of the orchestrator's fix on brief 251 (review 260's two findings)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (the guard). **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `fix/251-review-260` (head `796f8fa8700`)

## Goal

Review 260 (`docs/process/briefs/260-security-review-of-251-round-3.md` on `main`, "Report") passed brief 251 with two should-fix findings. Both send-backs to the builder were used, so the orchestrator made the fix: one commit, the head of this branch, on top of the builder's `9643e391c4`. The builder of a change is never its reviewer: you are.

## Do

1. Read the one commit (`git show 796f8fa8700`): `guard.py` (`_keep_start`, the new `else`), `session_copies.py` (`_program_start`), two tests in `joybot-engine/tests/test_chief_of_staff_in_a_workspace.py`.
2. Does it close finding 1 and finding 2 of review 260, as that report's own "Fix" lines ask? Take each new line out in a scratch copy: does a test fail?
3. Does it open anything? Think of: a Session whose true first turn this program sees *after* a later turn (two programs, W16 of review 260); a Helper whose parent is known only to the store; a Session that is rightly started in a Workspace now refused (name each case and say whether it fails shut).
4. Run `python -m pytest joybot-engine/tests/test_chief_of_staff_in_a_workspace.py joybot-engine/tests/test_access.py joybot-engine/tests/test_session_copies.py joybot-engine/tests/test_guard.py -q -p no:cacheprovider` and ruff on `joybot-engine`.

## Not in scope

Anything review 260 already settled; `VERSION` (the orchestrator raises it at the merge).

## Done when

"Report" below holds, in 20 lines at most: a verdict (pass, pass with should-fix, block); findings with file, line, how sure, and the run that shows it; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

**Verdict: pass.** The fix closes both findings of review 260, each as its "Fix" line asks, and each new line fails its own test when taken out. It opens nothing that goes; every new refusal fails shut. Reviewer: Opus 5.5, high, Linux, 27 November 2026. Reviewed commit `796f8fa870` (the brief's "head `9643e391c41`" is the builder's commit under it). No code changed.

**Taken out in a scratch copy** (`test_chief_of_staff_in_a_workspace.py`; at the head `42 passed`). The `else` in `guard.py:1970-1973`: `1 failed, 41 passed` (`test_a_later_turn_the_busy_store_would_not_take_still_keeps_no_workspace`). `or _parent(books, session_id)` in `session_copies.py:191`: `1 failed, 41 passed` (`test_a_helpers_own_first_turn_that_names_no_parent_does_not_choose_its_start`).

**Probes** (a scratch test file, run on the head and on `9643e391c4`; not committed). A Helper of a Home Session whose parent only the store knows (program's memory emptied), reopened in Kigali Cakes: refused (base: goes). The same with busy books at that first turn: refused (base: goes). A Helper of a Cakes Session reopened in Cakes: goes. A Session truly started in Cakes, busy books at its first and a later turn: goes (`setdefault` keeps the true place). Two programs (W16), A sees the first turn busy and B a later one: if A writes first the row is Cakes and both go; if B writes first the row is `"0"` and Cakes is refused. Both orders give the same on base and head, so the fix does not touch finding 3(c).

**Findings** (no blocks, no should-fix)
1. **Note, certain.** A rightly started Session now refused, each failing shut with the "not a Member" message: (a) its true first turn reaches this program after a later turn with busy books. The only road found is an emptied history; with open books the base already wrote `"0"`. (b) A top-level Session that the store knows as a child (the engine's "misrouted child") goes by that parent, even where its own program saw the start.
2. **Note, certain.** `_parent` taken out of `keep_start` (`session_copies.py:162`) still fails no test (as in review 260). With this fix, a reopened Helper would then get a `"0"` row and be refused in its parent's Workspace too. That fails shut.
3. **Note, certain.** `_starts` now gains an entry at every later turn, not only at first turns: one string per Session seen in the program's life, as `_parents` already does.
4. **Nit, certain.** `test_chief_of_staff_in_a_workspace.py:585`: one blank line between two tests, where the rest of the file has two. Ruff as set up does not flag it.
5. **Note (environment).** In this sandbox, a merge test in `test_session_copies.py` failed in 3 of 6 four-file runs: "The merge stopped part-way…". It failed the same way on base `9643e391c4` (2 of 2 runs) and passes alone (`28 passed`). This change touches no merge.

**Commands** (Python 3.14.7 from `uv.lock`). The four files: `161 passed in 12.85s` (the last run; earlier runs had the one merge failure of note 5). `ruff check joybot-engine`: `All checks passed!`. The engine check prints nothing. The diff from `9643e391c4` is 3 files under `joybot-engine/`, with no key, skip or loosened check. Not run: the whole suite, the real app.

## Verification