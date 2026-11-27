# 244: the guard's behaviour, pinned by tests that go through its public hooks only

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard. Tests only: no line of the add-on changes
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** yes. Write the Approach and stop

## Goal

The Owner's direction of 27 November 2026, item 12: before the guard is simplified, tests that go through its public hooks only; then (a later job) the main hook becomes a short ordered list of rules, one module owning each, and the ten circular imports go, with behaviour unchanged. This job is the first half: a net of tests that will still run, unchanged, after `guard.py` is taken apart, because they touch nothing but what the engine itself calls.

Today's problem: solved when a restructure that changes any verdict fails a test here. The next change: far easier; today many tests reach into private functions (`_before_tool`, `own_places._judged_call`) and would have to be rewritten with the code, which proves nothing.

## Read first

- `joybot-engine/addon/joybot/__init__.py` (`register`: which hooks the add-on gives the engine) and `guard.py` (the hooks' entry points; `_before_tool` at about line 1515 is the one to be taken apart)
- `docs/engineering/threat-model.md`: the roads, to choose what the net must hold
- `joybot-engine/tests/test_guard_from_outside.py` and `test_guard_ordinary_work.py`: tests that already come close; say what they cover and do not repeat it
- `docs/process/known-issues.md`: the clock-bound tests, so yours are not

## Approach (write this, then stop)

1. The public surface: every hook and entry the engine calls, with file and line, and what it is handed and returns.
2. The ten circular imports: name each pair (how you found them), since the later job removes them.
3. The rules `_before_tool` applies today, in order, as a numbered list, each with the module that should own it.
4. The table of tests you will write: for each rule, calls that must pass, ask, and refuse, through the hook, with a real folder on disk and a real store where the rule needs one; and for each pair of neighbouring rules, one call that shows the order (the earlier rule wins).
5. How many tests, how long they run, what needs Windows (those skip elsewhere with a reason), and what you cannot reach through the public surface (say why; do not reach in).

## In scope

After approval: new test files in `joybot-engine/tests`. "Approach" and "Report" in this file.

## Not in scope

Any file of the add-on, `VERSION` included. Any existing test. The engine's folders. Known issues, the ledger, the board.

## Constraints

- A test imports only what the engine imports, plus fixtures. No private name (a leading underscore) of the add-on is imported or patched.
- If a test shows the guard doing something wrong today, do not fix it and do not write the test to expect the wrong thing silently: mark it in the Report with the call and the verdict.
- No new dependency.

## Threat note

The risk is a net with holes that gives false comfort: a restructure that drops a rule and stays green. The Report says which rules have no test through the hooks and why.

## Skills to load

`tdd`.

## Done when

- First: the Approach, complete, and nothing else changed.
- After approval: `python -m pytest joybot-engine/tests -q -p no:cacheprovider -k "<your files>"` passes on Linux; ruff passes; `git diff --stat origin/main -- joybot-engine/addon` prints nothing; the engine check prints nothing. For five rules of your choice, taken out in a scratch copy one at a time, a test of yours fails: named in the Report.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this when "Approach first" is yes.)

## Report

(The worker writes this. 30 lines at most: built, commands run with the last lines of their real output, files changed, branch and commit, not done, surprising, and the two questions.)

## Verification