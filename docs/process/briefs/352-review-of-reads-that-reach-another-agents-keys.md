# 352: review of brief 350 (a read that reaches another Agent's keys; refusals with no card)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, another Agent's keys
- **Way of working:** turn-based, one turn
- **Runs on:** Sonnet 5.5, high, local, own worktree (a different model from the builder's)
- **Base:** `main` (add-on `VERSION` 185). The work under review is the local branch `room/350-a-read-cannot-reach-another-agents-keys-b-ncn9` or whatever `git branch --list 'room/350*'` prints, at its head (`6fd21fc33f6` or later)
- **Approach first:** no

## Goal

Say whether brief 350's change may merge: does it close the four holes it names without opening one, and without making an ordinary person's reads ask. The two questions of the standard, a sentence each.

## Read first

- `docs/process/briefs/350-reads-of-another-agents-keys-and-refusals-with-no-card.md` on the branch: brief, Approach, Report. The orchestrator's three decisions on the approach: a walk gets the same verdict and card as a direct read of the place it reaches; a fully known path to keys is refused, an untold start asks; one kept line (`cd "$(dirname "$(git rev-parse --git-dir)")/hooks"`) moves from refused to ask.
- `git diff main...<the branch>` for `joybot-engine/addon/joybot/` first, then the tests.
- `docs/process/known-issues.md`: "Another Agent's keys can be read by a recursive read or a Windows short name", "What brief 343 leaves in the guard".
- Reviews `344-*.md` and `345-*.md`, for the bar and the way of probing.

## In scope

"Report" in this file. Throwaway probe files in your worktree, removed before you finish.

## Not in scope

Changing any code or test of the branch. The engine's folders.

## Constraints

- Judge every line at the hook (`engine.tool("terminal", {"command": line})` as the tests do); never run a line. Nothing reaches the network.
- Change nothing shared by the whole Windows session or computer.
- Never read, copy or print the data folder; the tests' made-up world is the only data.

## Threat note

Look hardest for: a walk the new module does not know (a program missing from its table, a flag that makes a plain program walk, a pipe that feeds names to a reader, a glob that opens downwards, `tar`, `zip`, `cp -r` out of the folder, `python -c` walking); a short name in other shapes (`PROFIL~1`, mixed case, in the middle of a path, with a trailing dot or space); a kept test whose expected verdict was loosened (refused to ask, ask to go) beyond the one line approved, each named; a read the change turned from refused to ask that reaches a key file; and ordinary lines that now ask (`grep -r word .`, `ls -R src`, `find . -name '*.py'`, `rg TODO` in a person's own Workspace and outside one).

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

"Report" holds, 40 lines at most: the verdict (pass, pass with should-fix, or block), each finding with the exact line probed, the verdict it got and the one it should get, in which of the three places and in a Loop; every changed expectation of an existing test, named; what you did not check.

## Stop and report if

- a secret or a permission is needed
- the branch cannot be found or does not import

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
