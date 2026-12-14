# NNN: title

You are a worker. Your rules are `.claude/agents/builder.md` (`reviewer.md` if this is a review) and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 0, 1, 2 or 3, and why in a few words
- **Way of working:** turn-based, or goal-based with a limit of N rounds
- **Runs on:** model, effort, local or cloud, own worktree or shared
- **Base:** the branch or commit the worker starts from. "Done when" compares against it
- **Approach first:** yes or no. If yes, write your approach under "Approach" and stop until it is approved

## Goal

One or two sentences: the outcome, and why it matters. Then the two questions: does it solve today's problem; does it make the next change easier or harder, and where the rule belongs.

## Read first

Exact paths, with line numbers where it helps. Nothing is pasted here.

## In scope

What may be changed.

## Not in scope

What must not be touched. Always: the "Done when" check, existing tests, CI config, the engine's folders, and every file not named above.

## Constraints

The pattern to follow (name an existing file to copy). Security notes. No new dependency without the Owner's yes.

[The code standard](../../engineering/code-standard.md) holds: read parts 1 to 4 before changing code. Name the one module that owns the rule you change.

## Threat note (tier 3 only)

What could go wrong, who could abuse it, and what the check proves.

## Skills to load

By name. Only the ones this job needs.

## Done when

A command, and the result that counts as a pass. Or what is seen on the real app, and exactly where to look. Written before the work starts. The worker may not change it.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this when "Approach first" is yes: files, order of slices, risks, the check.)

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
