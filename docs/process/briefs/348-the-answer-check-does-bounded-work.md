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

(The worker writes this: files, order of slices, risks, the check.)

## Report

(The worker writes this. 30 lines at most.)

- **Built:** three lines
- **Commands run:** each with the last lines of its real output
- **Files changed:**
- **The standard:** the owner module; the rules of part 3 the diff touches; whether a debt of part 5 rose or fell; the two questions, a sentence each
- **Branch and commit:**
- **Not done:**
- **Surprising:**
- **Next change:** easier or harder, and any debt left (what, owner, when to revisit)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
