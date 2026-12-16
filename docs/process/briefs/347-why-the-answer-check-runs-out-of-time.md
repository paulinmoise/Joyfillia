# 347: why the check of an answer's files runs out of its time

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard (what leaves in an answer)
- **Way of working:** goal-based, 3 rounds at most: one cause, measured
- **Runs on:** Opus 5.5, high, cloud (the Owner's yes of 16 December; a diagnosis by reading and measuring work, which needs neither Windows nor the real app, and leaves this computer's processor to brief 343's builder and its checks)
- **Base:** `main` (add-on `VERSION` 183)
- **Approach first:** this job is the diagnosis and the proposed mend. No product code is changed

## Goal

Find why `joybot-engine/tests/test_guard_hooks.py::test_answer_a_file_of_joyfillias_own_places_the_vault_or_anothers_workspace_is_taken_out[the store]` now and then gets "JoyBot could not check the files named in this answer…" where it expects "JoyBot did not send the file brain.db". On Windows under load it failed 4 of 4 and 1 of 2 runs. The safe side holds (nothing is sent), but a person on a slow computer may read the vaguer sentence in ordinary use, and nobody knows.

The limit itself is known: `guard._answer_in_time` (`joybot-engine/addon/joybot/guard.py:2329`) gives the hook half of 2 seconds (`in_time.LIMIT_S`). What is not known is what work fills a second for this one case and not for its neighbours.

The two questions: it solves today's problem if the cause is named with numbers; it makes the next change easier if the mend you propose measures work, not time, where the rule is about work (brief 340 is the model: `docs/process/briefs/340-*.md`).

## Read first

- `docs/process/known-issues.md`: the section titled '"JoyBot could not check the files named in this answer" comes now and then in a test', and the older entry that names `_answer_in_time` and brief 244's promise.
- `joybot-engine/addon/joybot/guard.py:2290-2360`, `in_time.py`, `sent_files.py`, `sent_rules.py`, and whatever they call for "the store" case (follow the test's parameters).
- The test and its fixtures in `joybot-engine/tests/test_guard_hooks.py`.
- Brief 340 and its report, for how a time limit was replaced by a bound on work.

## In scope

"Approach" and "Report" in this file. Measuring scripts you write stay outside the repository.

## Not in scope

Any product code, any test, any check. The engine's folders.

## Constraints

- You are on Linux; the failure was seen on Windows. Do not claim to have reproduced it unless you did. What you can do: count the work of the case (files opened, bytes read, processes started, imports done on the first call, locks waited on) against its neighbours in the same parametrised test, and slow the machine on purpose (other processes at work) to see which step grows.
- Say for each finding whether it is measured, read in the code, or a guess.
- Never run a line that could reach the network.
- Load `diagnosing-bugs` and follow it: one cause shown, not a list of maybes.

## Threat note

The limit exists so the engine never sends an answer unchecked when the guard is late. A mend that lengthens the time, or answers before the check is done, opens that hole again. The proposal must keep: late means nothing is sent.

## Skills to load

`diagnosing-bugs`.

## Done when

"Approach" holds, in one page:

1. The step that takes the time for "the store" and not for the other cases, with its numbers (work counted, and time with and without load), and how it was measured.
2. Whether an ordinary person's first answer after starting the app does the same work (read in the code: is it first-call work, or every call).
3. The mend proposed: which module owns it, the failing test that would be written first (bound to work, not to a clock), and what it costs if wrong.
4. What must be tried on Windows to confirm, as exact commands the orchestrator can run.

## Stop and report if

- two rounds bring no progress
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
