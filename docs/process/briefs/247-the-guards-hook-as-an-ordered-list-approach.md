# 247: the guard's main hook as a short ordered list of rules: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard. Behaviour must not change
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** yes. This job is the approach only. Write it and stop; no code

## Goal

The Owner's direction of 27 November 2026, item 12, second half: the guard's main hook becomes a short ordered list of rules, one module owning each rule, and the ten circular imports are removed. Behaviour must not change. Brief 244 (merged) gives the net: `joybot-engine/tests/test_guard_hooks.py`, 88 tests through the hooks the engine calls, and in its Approach the 33 rules in today's order with the module that should own each, and the ten import pairs.

Today's problem: `guard.before_tool` and `_before_tool` are one long function (complexity 38) where the order of rules is the security, and nobody can read the order off the page. The next change: every later rule lands as one entry in a list, in one module, with its place visible.

## Read first

- `docs/process/briefs/244-the-guard-pinned-through-its-public-hooks.md`: Approach (parts 1 to 3) and Report (what the net cannot reach: rules 1, 3, 5, 20's refusal, 23's two, 26's card, 30's uncountable hand-off; four cards not written)
- `joybot-engine/addon/joybot/guard.py`, whole; the modules its rules call
- `docs/engineering/threat-model.md`; the ledger's rulings on the guard of 25 and 26 November 2026 ("one reading", "a command line passes the reader only on a proof")
- `docs/process/known-issues.md`: the clock (`in_time`), the tests that are clock-bound

## Approach (write this, then stop)

1. **The shape.** What a rule is (its signature, what it is handed, what it may answer: nothing, go-and-stop, refuse, a card to add, a change to the arguments), and what the list is. How state that several rules share today (the store once opened, the command once read, the cards gathered, "who would answer") is carried without each rule reaching into another. Show the list as it would read, all 33 entries or fewer if some are one rule, each with its module. Keep it plain: a list and a loop, no framework.
2. **What cannot be expressed as one rule in order** (rules that only gather and are asked later, rules that return early for one tool, the store opening in the middle, the look that must happen before the save): say how each is kept exactly, or why the order may be changed without changing any verdict, with the proof.
3. **The ten circular imports**, pair by pair: which side moves, where the shared thing goes, and whether any deferred import stays and why.
4. **The slices**, each small enough to review in one sitting and each leaving every test green: for each, the rules it moves, the files it touches, the tests that cover it, and what the net does not cover (from 244's Report) with the test you add first, before moving that rule. A slice that moves a rule the net cannot reach needs its own way to show behaviour is unchanged: say which way (a characterisation test through an existing private seam, written before and deleted after; a recorded trace of verdicts over the existing suites' calls compared before and after).
5. **The proof of "behaviour unchanged"** beyond the tests: a way to run every call the existing guard suites make through the old hook and the new one and compare the answers, and what it costs.
6. **Risks**, most serious first, and what would make you stop.
7. **What it does to the lint count:** the functions over complexity 25 and the catch-everything handlers in `guard.py` today, and after.

## In scope

"Approach" in this file.

## Not in scope

Any code or test. The ledger, known issues, the board.

## Constraints

- No verdict, card text, order of rules or log line may change. Where you find today's behaviour wrong, list it; do not plan to fix it here.
- No new dependency.

## Threat note

Who gains if the restructure is wrong: an Agent, when a rule silently falls out of the list or runs after the one it must come before. The approach must make a dropped or reordered rule a failing test.

## Skills to load

`agent-skills:planning-and-task-breakdown`.

## Done when

The Approach holds the seven parts, with file and line for every claim about today's code, and nothing else is changed.

## Stop and report if

- the rules cannot be put in one order without changing a verdict
- something outside the scope must be touched

## Approach

(The worker writes this.)

## Report

(Five lines: what you are least sure of.)

## Verification