# 348: the guard reads an answer's text once, and its work does not grow with the Agents

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard (what leaves in an answer)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5, high, local, own worktree (the cost is a Windows cost: twelve times Linux's)
- **Base:** `main` (add-on `VERSION` 183; brief 343 will take 184, so take 185 and expect a clash in `VERSION` and the pin in `joybot-engine/tests/test_tool_lines.py` at the merge)
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

An answer that names a `.db`, `.py`, `.log` or extension-less file is judged in time whatever the number of Agents in the Company. Today the guard causes six of the engine's path checks for such an answer, each costing 63 ms with 4 Agents and 287 ms with 20 on Windows, against a limit of 1 second: with about 12 Agents the person reads "JoyBot could not check the files named in this answer" for a file that could have been judged.

The two questions: it solves today's problem if the work per answer is bounded and counted by a test; it makes the next change easier if one module owns "how the guard reads an answer with the engine's readers" and a new reader cannot bring the cost back unseen.

## Read first

- `docs/process/briefs/347-why-the-answer-check-runs-out-of-time.md`: Approach, Report and Verification (the numbers on Windows). Its section 3 is a proposal, not an order: six checks to four is not enough at 20 Agents.
- `docs/process/known-issues.md`: the section that names brief 348.
- `joybot-engine/addon/joybot/sent_files.py`, `sent_rules.py`, `in_time.py`, `guard.py:2290-2360`.
- The engine, read only: `gateway/platforms/base.py` `validate_media_delivery_path` and its callers among the readers the guard uses.
- Brief 340, for a time limit replaced by a bound on work.

## In scope

`joybot-engine/addon/joybot/sent_files.py`, `sent_rules.py`, `guard.py` (only `_answer_in_time` and what it sets), their tests in `joybot-engine/tests/`, `joybot-engine/tests/conftest.py` (loading the engine's readers once per session, as the running engine has them), `VERSION` and its pin, "Approach" and "Report" here.

## Not in scope

The engine's folders. `in_time.LIMIT_S`, the two halves and `HELD`: the time and the late answer do not change. Changing the engine's check in the running process (it would change real sends in other threads). Every file not named above.

## Constraints

- Tests first, bound to work and not to a clock: count readings and path checks (`test_sent_files.py` has a `reads(monkeypatch)` counter near line 501).
- The guard must judge the same paths the engine would send. If you find a way for the guard to learn the paths without the engine's per-Agent check, show in the approach why the engine cannot then send a path the guard did not judge.
- No new dependency. Never run a line that could reach the network.
- [The code standard](../../engineering/code-standard.md) holds: read parts 1 to 4 before changing code.

## Threat note

The limit exists so the engine never sends an answer unchecked when the guard is late. A mend that remembers a reading too long, judges a different text from the one sent, or skips a check to save time lets a file of Joyfillia's own places, the Vault or another Agent's Workspace leave in an answer. The check proves: the same refusals as today for every case of the existing tests, and bounded work.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

On Windows, from the root, tools active:

1. A new test fails on `main` and passes on the branch: for an answer naming the store's `brain.db`, no text goes to the engine's readers twice, and the number of the engine's path checks for one answer is the same with 4 Agents as with 50 (or, if the approach shows that cannot be had without touching the engine, is at most the number the approved approach names).
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_guard_hooks.py joybot-engine/tests/test_sent_files.py joybot-engine/tests/test_tool_lines.py -q -p no:cacheprovider` passes, three times in a row, the third while another test file runs beside it.
3. Brief 347's timing, taken through the guard's own check and not the engine's function alone, written in the Report for 4, 20 and 50 Agents, before and after.
4. The engine is untouched: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Worker, 16 December 2026, Opus 5.5 high, Windows, own worktree. **A decision is needed before code (point 2).**

**1. What I measured and read.**
- **Measured** on `main` with a probe outside the repository (a temporary `HERMES_HOME`, no network): for `Done.\nMEDIA:<root>/joybot/brain.db`, `found` plus `rewrite` make **6 engine path checks** (`validate_media_delivery_path`) over **5 readings of 3 texts**. The result is the same with 4 Agents and with 50. **The number of checks does not grow. The work inside one check does**: about 38 path resolves per Agent (brief 347), so 63 ms with 4 Agents and 632 ms with 50 on Windows.
- **Read:** the engine's `extract_media` makes 2 of these checks by itself for each reading of a text naming an existing file of unknown kind: one in its own scan, one in `_deliverable_tag_spans`. `_cut` makes 2 more (the masked copy and the bare text).
- **Read, and binding:** the existing tests require that `found` calls `BasePlatformAdapter.extract_media` and `extract_images`, looked up at call time (`test_sent_files.py:401, 446, 540`). So each reading of such a text costs at least 2 per-Agent checks, unless the engine's code changes or the guard stops using the engine's reader. That rules out "the same work with 4 Agents as with 50" inside this brief's scope.

**2. The options. I recommend A.**
- **A (in scope, recommended): fewer checks, each text read once.** The bound for the store's answer is **at most 3 path checks and 3 readings, each text once, the same count at 4 and 50 Agents**.
  - By arithmetic for Windows when idle: 0.19 s with 4 Agents, 0.86 s with 20, 1.9 s with 50.
  - This moves the late answer from about 12 Agents to about 20 when idle. It does not solve 50 Agents, or 20 on a busy computer.
- **B (rejected): the guard reads unknown kinds itself.** It would use the engine's patterns and judge every existing file, a superset of what the engine sends, without the per-Agent check. The work would not grow with the Agents.
  - It needs a second copy of `extract_media`'s logic, the space-extension and inline-code rules included. That breaks review 213's rule, "no pattern of its own".
  - On every engine update, the proof that the guard still sees everything the engine sends would rest on a contract test. That is too much risk for the guard.
- **C (out of scope): wrap the engine's check in the running process,** keeping each result for one hook. It still grows with the Agents, and the brief forbids it.
- **What is left after A is the Owner's to decide:**
  - a larger share of the 2 s for the judged step; or
  - a known-issue line saying a Company over about 20 Agents may see "could not check"; or
  - asking the engine's makers to build the denylist once per check, not once per path. The engine's own send also pays 3 checks per answer, so it is slow for the person too.

**3. The slices of A, test first. Owner: `sent_files.py` (how the guard reads an answer with the engine's readers).**
1. **Failing test** (`test_sent_files.py`). The answer naming the store's `brain.db` goes through the guard's hook (`answer`), with the existing `reads(monkeypatch)` counter and a counter on `engine.validate_media_delivery_path`. Run with 4 and with 50 profile folders under the root the engine counts.
   - It asserts: no text read twice; at most 3 checks; the same count at 4 and at 50.
   - Expected red on `main`: 5 readings and 6 checks.
2. **Each text is read once per step.** A context variable `READ` in `sent_files`, beside `UNTIL`, holds `{text: paths}`.
   - `guard._answer_in_time` sets a fresh dict for each step (judged, then fallback) and resets it after. `in_time.within` already copies the context into the step's thread.
   - `found` returns a copy of what it remembered for the exact same text. With no step around it (the tool hooks), nothing is kept.
3. **`_cut` scans once when the mask changes nothing.** When `_mask_media_scan_text(text) == text`, the two scans get the same input, so the second is skipped. The result is the same by construction.
4. **`conftest.py`:** load the engine's readers once per session, before any test, as the running engine has them at start (brief 347, section 2). Only imports, found by measuring which modules the first check loads. Nothing is read from a data folder.
5. `VERSION` 185 and its pin. Clean up, then run the checks of "Done when".

**4. Threat note, how A keeps it.**
- What is kept lasts one step of one hook and is keyed on the exact text, so a different text is always read again.
- The second-scan skip applies only when both inputs are the same string.
- No check of a path is dropped: every path the engine's readers find is still judged.
- The existing tests must all pass unchanged: the same refusals as today.

**5. Risks.** A file that appears between two readings within milliseconds is judged on the first reading. The engine reads again at the send, so this adds no gap. A fallback after a late judged step reads again with its own fresh memory, which costs time but not safety.

**6. The check.** "Done when" 1 with the bound above (3 checks, the same at 4 and 50). Points 2 and 4 as written. Point 3 by brief 347's script through `before_answer_sent`, at 4, 20 and 50 Agents, before and after. Then the fast loop.

## Report

- **Built:** option A. `sent_files.READ` keeps what `found` read, by exact text, for one step of the answer's hook (`guard._answer_in_time` gives each step a fresh one). `_cut` scans once when the mask changes nothing. `conftest.py` loads the engine's readers once per session.
  - For the store's answer: 6 path checks over 5 readings became 3 checks and 3 readings, each text once.
- **Commands run** (Windows, 16 and 17 December; the CPU was 38–100% busy with other work throughout):
  - Point 1, the new test: on `main` `assert 5 == 3` (5 readings, 3 texts); on the branch `1 passed in 7.07s`.
  - Point 2 is **not met**. Run 1: `3 failed, 954 passed`. Run 2: `1 failed, 956 passed`. Run 3, beside `test_store.py` (`83 passed`): `1 failed, 956 passed`.
    - All the failures are clock tests in `test_sent_files.py`: `test_no_form_on_any_road…` in every run; `test_the_hooks_own_work_ends_inside_the_guards_limit…` and `test_an_engine_that_would_stop_waiting_first…` in run 1.
  - Point 3, through the guard's own check (`before_answer_sent`, in a fresh reading memory on the branch), median of 5, `main` → branch:
    - CPU 100%: 4 Agents 2.13 → 0.53 s; 20 Agents 5.61 → 1.29 s; 50 Agents 12.32 → 2.14 s.
    - CPU 38–48%, opposite order: 4 Agents 0.43 → 0.82 s; 20 Agents 1.43 → 1.64 s; 50 Agents 3.22 → 2.07 s.
    - The load is noisier than the change at 4 and 20 Agents. At 50 the branch was faster both times.
    - Through the real hook at 50 Agents with the limit at 20 s, `main` took 20.02 s and held the answer.
  - Point 4: `git diff --stat v0.23.1 -- agent gateway …` printed nothing.
  - Refusals unchanged: the guard's answers for 224 cases (7 places × 16 forms × 2 positions, code spans included) on `main` and the branch. 223 were byte-for-byte the same. The other one was a different case in each of two runs, and each time it was `main` answering late ("could not check").
  - The hook's lint, run by hand: `ruff_runner check --config ruff.pre-commit.toml` on the 5 `.py` files: `All checks passed!`. `just` itself fails here because it calls bash through WSL.
- **Files changed:** `sent_files.py`, `guard.py` (2 lines in `_answer_in_time`), `VERSION` 185, `conftest.py`, `test_sent_files.py`, the pin in `test_tool_lines.py`.
- **The standard:** the owner is `sent_files.py`. Rules 1, 3 (`READ` is public), 28 and 29 kept; rule 30: the test patches the engine's private `_HERMES_ROOT`, with a comment saying why, so debt 15 rose by that one patch.
  - Today's problem: about half the work per answer, not solved for large Companies. The next change is easier: the test counts work, not seconds.
- **Branch and commit:** `room/348-the-answer-check-does-bounded-work-a-mz56`. Code in `32a74c93d89`, main merged in `52dbb434d4f`, this Report in the commit after them.
- **Not done:** Done-when point 2 (above). The fast loop's typecheck, lint, vitest and whole add-on run were not run: no TypeScript changed, and the whole add-on run takes more than 2 hours here.
- **Surprising, and why the clock tests still fail (measured, one round):**
  - I timed all 160 answers of one run of `test_no_form_on_any_road…` on each side. Slowest: 0.978 s on `main` with the CPU at 100%, against the judged half's 1 s; 0.549 s on the branch with the CPU at 53%.
  - The work in that test: 250 checks and 1,149 readings on `main`, 133 and 398 on the branch. So the cause is the test's real 1 s half against a busy processor; the change shrinks the work, but the test still races the clock.
  - Not measured: the two deadline tests of run 1, and the store's case in `test_guard_hooks.py`.
  - `activate.ps1` stopped working mid-job: its setup re-resolves the lock file and tried to download with no network. From then on I used a copy without the install step, outside the repository (`python -m pm.environments`).
- **Next change:** what is left is the engine's per-Agent cost (known issues, the Owner's three choices). No new debt beyond debt 15's one patch.

## Verification

17 December 2026, the orchestrator, on this computer (Windows 11). The builder's thread lost its connection many times and had not written its Report when I checked; its code was committed in its worktree (`32a74c93d89`, main merged in `52dbb434d4f`), so I verified from that.

- **Product diff read by me** (`sent_files.py`, `guard.py`, tests' `conftest.py`; about 35 lines): the memory of a reading is a context variable set fresh for each step of the hook and reset after it, keyed on the exact text; the second scan is skipped only when the masked text is the same string. The limit, its halves and `HELD` are untouched. No dependency, no key (scan: 0), the engine untouched.
- **`check348`** (five test files): 1,112 passed, **1 failed**, 31 skipped: `test_sent_files.py::test_no_form_on_any_road_sends_a_refused_file_and_the_rest_arrives`, with "JoyBot could not check the files". That test is on record as failing now and then on `main` since 27 November.
- **Branch against `main`, the same commands one after the other (`check348b`):** that test alone: branch failed 1 of 5, `main` 3 of 5. The store's case first: branch failed 1 of 4, `main` 4 of 4. The whole of `test_sent_files.py`: 1 failed on each.
- **"Done when":** point 1 (the counting test) is in the diff and passed in my run; point 2 (three runs in a row with no failure) is **not met**: the two clock-bound tests fail less often, not never. Point 3 (the timing through the guard at 4, 20 and 50 Agents) is the builder's to report and **not run by me**. Point 4 holds.
- **Decision:** merged as `VERSION` 185 (`d5016b43c54`) because it is better than `main` on every measure taken and changes no rule; the two tests stay open in known issues with these numbers. Not seen on the real app (the scratch Company has too few Agents to show it).

- **Added after the builder's Report arrived (17 December):** its numbers agree with mine: the three runs of "Done when" each had a clock-bound failure in `test_sent_files.py`; the cause it measured is that the slowest answer of `test_no_form_on_any_road…` takes 0.98 s on `main` and 0.55 s on the branch on a busy processor, against a limit of 1 s. Its timings through the guard (4, 20, 50 Agents) and its comparison of 224 answers were **not rerun by me**.

Score: done-when=1 scope=2 checks=2 proof=1 strategic=2 record=2
