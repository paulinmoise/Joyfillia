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

**Built** (commit `4359f3f2a0`, branch `room/249-the-guard-s-restructure-slice-0-test-yage`; four new files in `joybot-engine/tests`, nothing else):
1. `test_import_cycles.py`: reads the sources (relative imports anywhere, deferred ones, and loaders by a fixed name: `_part("x")`, `import_module(f"{_PACKAGE}.x")`, `spec_from_file_location(.., "x.py")`). Pins today's ten pairs (`KNOWN`, only shrinks) plus `__init__`↔`guard` apart, and loops of any length: none outside the ten. Scratch copy: an added `guard`↔`vault` pair fails (`new: [['guard', 'vault']]`); a loop `shown`→`guard`→`actions` through `_part("guard")` fails.
2. `test_guard_rule_order.py`, 17 tests, through `register` only: cards 14 (go; asks-first card on the list), 17 (card on the list), 21 (too long), 26 ("not kept": 244 called it unreachable; a file where the hidden saves go reaches it), 29 (delete card: `rm .env`); pairs 8/9, 21/22, 22/23 (the look not made), 23/26 (a clean filter put out of action before the hidden save), 25/27, 26/27, 26 with 29 (one card), 29/30 (not counted). 13 mutations of `guard.py` in a scratch copy (each pair swapped, 25 or 29 dropped, 14/17 not listed, …): each failed at least one new test.
3. **`plugin_install` where nobody watches:** a Loop's run or approvals off → refused, and nothing on the list, open or closed (pinned as today); strict xfail for "kept as refused", with review 248's reason. A scratch fix that lists it made the xfail fail, as it should.
4. **The quiet patch:** scratch run, a counting `guard.handoff`: a readable `ls` calls it at `guard.py:1578` (rule 22) and `:1626` (rule 30); codex switched off, at `:1578` only. So today `test_guard_actions.py:735` reaches rule 22. `guard_census.py` (`--sites` for places): **patch 434 places, 84 names, 38 files** (direct 387, variable 28, table? 12, helper 7): `_unattended` 51, `_home` 42, `_approvals_off` 32, `folder_rules.hermes_base` 30, `folder_rules.hermes_resolve` 20, `_REACHED` 18, `_task` 16, `_DECLINES_TOLD` 14, `RULES` 14, `BrainStore` 12, `_OPEN_FAILURE_NOTED` 11, `_thinks_on_plan` 9, `_now` 8, `teams.worker_copy` 8, `price` 7, `_missions_task` 6, `CALLBACKS[pre_tool_call]` 6, `_stopped_mission`, `_STOPPED`, `_mission_budget_refusal` 5 each, 4 each: `_PENDING` `_books` `_folder` `version_rules.keep_unsaved` `loops.current_run` `CALLBACKS[transform_llm_output]`, 62 names at 1-3 (`handoff` 2, `classify` 1). Two name nothing on guard: `settings` (247's quiet one) and `task` (a parameter value never patched). **Read 679 places, 101 names** (`before_tool` 162, `before_turn` 67, `folder_rules` 53). Checked against a run that logged every `monkeypatch` on `guard` (65 files): every name patched on guard is in the census.
5. `trace_guard.py` (`-p trace_guard`): one block per outermost call of 18 entries plus `_guarded`'s callbacks: the call, then in order the notes (`note_problem`, `loops.note_refused`), books writes and every `MissionBooks` call, the memories changed (`_ASKED`, `_REACHED`, `_STOPPED`, `_UNREAD`…), then answer or raise. It fixes `uuid4`/`secrets` per test, `--basetemp` and a fresh `LOCALAPPDATA`; it masks times, ports, git ids, addresses, text past 300 characters (kept as start, length, hash). **Two runs on `main` + this file: identical**, 33,394 lines, 6,824 calls, `77 failed, 3986 passed, 80 skipped, 2 xfailed, 39 errors` both times (Linux baseline, as brief 247 measured: Vault 110; folder history 2, team hold 2, fails closed 1, handed 1). To make and compare (bash, from the root): `set -- $(grep -lE 'before_tool|pre_tool_call' joybot-engine/tests/test_*.py); for r in a b; do PYTHONHASHSEED=0 PYTHONPATH=joybot-engine/tests python -m pytest "$@" -q -p no:cacheprovider -p trace_guard --trace-guard=/tmp/trace-$r.txt --basetemp=/tmp/trace-tmp; done; cmp /tmp/trace-a.txt /tmp/trace-b.txt && echo identical`. **The Vault on Linux:** `test_vault.py` 118 tests → 1 call; `test_vault_source.py` 35 → 8; 16 answers in the Vault's words in all. **The orchestrator on Windows**, `main` then the slice: the same command (`$env:PYTHONHASHSEED=0`) at least over `test_vault*.py test_low*.py test_folder*.py test_guard_hooks.py test_guard_rule_order.py`, and `cmp`.
6. **The pin's shape for slice 1:** (a) `[(e.name, e.rule.__module__, e.rule.__qualname__, e.keeps) for e in TOOL_RULES]` equals a written list in order, each line carrying 244's rule number, the same for the fallback's lists; (b) each `e.rule` *is* `getattr(guard, e.rule.__name__)`: no stand-in, no entry twice; (c) every function `_before_tool` and `before_tool` call on `main` (an AST list written in once) is in exactly one entry.

**Not reached through the hooks:** 20/21, which commute (20 judges `write_file`/`patch`, 21 only `terminal`); 1, 3, 5, 20's refusal, 23's "could not look", 30's uncountable hand-off (as 244); "the fallback never answers go" (needs a raise); the card built after the store closes (review 248, change 2: no answer differs unless the store is busy). 21's card itself comes from rule 29 (`actions.check`); rule 21's own job shows only in 21/22.
**What the proof still does not see:** a call no suite makes; Windows-only paths (Vault, Low, the network paths) until the Windows run; effects on threads without the call's context or after the answer (hidden saves in the background, the history look's own walk); files written (versions, held hooks, the shelf's staging) except where a test reads them; writes to the store not made through `Books` or `MissionBooks`; what the masks hide (a time, a port, a float in a memory); the order of two calls that run at once; a set's order under another hash seed; a rule that only gets slower.
**Surprising:** suites that load the add-on afresh (the owner API's, the live and publish doors, the history door) write the store's witnesses into the computer's own `LOCALAPPDATA\Joyfillia\witness`, past the conftest (553 files here; on Windows, the Owner's real folder). With a fixed `--basetemp` the second run failed 19 more tests ("not the one made here"). The recorder now gives itself a fresh folder. The tests are not changed: for known issues. No instructions found in files.
**Q1, today's problem:** solved. Slice 1 has a machine check: cycles pinned, 17 more order and card tests, each shown to catch a mutation, the census for patch targets, a trace that repeats exactly. **Q2, the next change:** easier: slice 1 runs the command above on both sides and `cmp`s; slices 8 and 9 delete lines from `KNOWN`. Debt: the witness leak (orchestrator, before CI); the strict xfail (its own brief).
**Commands (Linux, Python 3.14.7):** Done when: `103 passed, 3 skipped, 2 xfailed in 9.51s`; ruff `All checks passed!`; both git diffs empty. Full add-on run, once: `211 failed, 12047 passed, 247 skipped, 2 xfailed, 39 errors in 1300.00s`; none in the new files. Vault 224 and `test_team_api.py` 8 as 244 found; the 19 other failures rerun alone: 17 fail again, all Windows-shaped (`\\?\`, `.cmd`, junctions, `.venv/bin/activate`) or the known Linux baseline. Not run: Windows; the app's checks (no app file changed).
**After the Windows run (27 November):** the one failure, `test_order_25_before_27_…` (`'- A cake is 5000.\r\n' == '- A cake is 5000.\n'`), came from the shared `world` of brief 244: `test_guard_hooks.py:113` wrote the notes file with `write_text`. The add-on wrote nothing there; it kept the file as it found it. That one fixture line now writes exact bytes (`write_bytes`); no assertion changed. The four new files were looked through again: no other text written in text mode is compared after a write (the rest are `write_bytes`, counts, or a word looked for in a file). Linux: Done-when `103 passed, 3 skipped, 2 xfailed in 11.70s`; ruff `All checks passed!`. Not run here: Windows.
**The witness leak, suite by suite** (not fixed). A full Linux run with a fresh `LOCALAPPDATA` that names who wrote into it: 848 tests in 45 files left one witness file each (`209 failed, 12049 passed, 247 skipped, 2 xfailed, 39 errors`, the baseline). (a) **The owner API's own copy:** `dashboard/plugin_api.py:37-46` loads the add-on as `joybot_owner_api`, and nobody replaces that copy's `witness.folder`. The loads: `load_api` at `test_api.py:17`, `test_apps_api.py:30`, `test_history_copies.py:494`, `test_history_online.py:740`, `test_inbox_api.py:25`, `test_loop_week_api.py:22`, `test_loops_api.py:19`, `test_mission_api.py:35`, `test_notes.py:669`, `test_notes_back.py:51`, `test_phone.py:737`, `test_plugin_account.py:466`, `test_plugin_build.py:614`, `test_plugin_checkout.py:423`, `test_plugin_door.py:661`, `test_plugin_link.py:628`, `test_plugin_shelf.py:1088`. Borrowed from those: `test_history_watch.py:503`, `test_home_mission.py:12`, `test_library.py:557`, `test_licence.py:15`, `test_live.py:881`, `test_low_api.py:13`, `test_mission_budget_api.py:11`, `test_online_account.py:537`, `test_online_credits.py:489`, `test_online_notices.py:456`, `test_prompts.py:10`, `test_publish.py:522`, `test_roadmap_api.py:9`, `test_session_copies.py:244`, `test_shelf.py:389`, `test_sync.py:756`, `test_team_api.py:17`, `test_team_report_doors.py:10`, `test_tidy.py:476`, `test_vault_api.py:26`, `test_vault_keys.py:23`, `test_vault_source.py:20`, `test_worker_wall.py:287`. (b) **A program a test starts, handed the computer's `LOCALAPPDATA`:** `test_books.py:312`, `test_live.py:84`, `test_plan_board_task.py:757`, `test_plan_session_server.py:36`, `test_measure_hundred.py:331` (one test; the others set their own at `:157`). (c) **One test through the engine's own code**, not followed further: `test_loop_budget.py:223` (`test_a_child_s_spending_counts_against_the_run_it_was_handed_from`). **The one place the fix belongs:** the conftest's `witnesses_of_its_own` (`conftest.py:57-64`). It replaces only its own copy's `witness.folder`. If it also set the test's own `LOCALAPPDATA` (`monkeypatch.setenv`), every copy would get it, because `witness.folder` reads it at each call (`witness.py:75`), and so would every program a test starts. `test_concurrency.py:44` already does this for its own programs. On Windows that variable also places the engine's default folders, so the fix needs its own Windows run.

## Verification

27 November 2026, by the orchestrator, on Windows, the branch joined on `main` in the verification checkout.

- **The three Done-when files:** first run 105 passed, 1 failed (a notes file written in text mode by brief 244's shared fixture, so Windows gave `\r\n`), 2 expected failures; sent back once. After `2256600bb1`: **106 passed, 2 expected failures, in 247 s.**
- **Ruff:** all checks passed. **The add-on diff and the engine check:** both print nothing.
- **The diff read:** four new files in `joybot-engine/tests` and one line of `test_guard_hooks.py` (the fixture's `write_text` became `write_bytes`; no assertion changed). `test_guard_rule_order.py` imports no private name and patches nothing.
- **Not run by me:** the trace recorder on Windows (two runs of `main` compared); it is owed before slice 1 is accepted, on `main` and on the slice, because on Linux it sees almost nothing of the Vault's rule. The 13 changes to `guard.py` in a scratch copy that each fail a test are the worker's.
- **Two expected failures pinned, both on `main` today and in known issues:** a message to a chat goes with no card; a plugin's install refused where nobody watches is not put on the Approvals list.
- **Found by it:** test runs write into the real folder of store witnesses (known issues), with the three ways in and the one place to fix it.

Slice 1 (the ordered list inside the guard) waits until brief 251 is merged: both change `guard.py`. Merged to `main`.
