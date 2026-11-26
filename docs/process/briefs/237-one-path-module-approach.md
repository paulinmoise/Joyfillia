# 237: one path module: the approach, before any code

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It is the question every wall and every net of Joyfillia asks: "is this path inside that folder"
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main` (wave 24, `VERSION` 150)
- **Approach first:** yes, and **only** the approach. You write "Approach" and "Report" in this file and stop. No code, no test, no other file changes

## Goal

The Owner's direction of 27 November 2026 (the ledger, that day: read it first), item 4: **one path module. Every "is this path inside that folder" question goes through one function that follows links and handles letter case, long-path prefixes, shares, short names and `file:` forms. It replaces the separate helpers in `folder`, `handed`, `history`, `history_watch`, `files`, `plugin_shelf`, `stand`, `own_places` and `vault`. Behaviour may only get stricter.**

Today's problem: the same question is answered in nine places, each a little differently, and each review round finds a spelling one of them misses. The next change: with one owner, a new spelling is fixed once and a fuzz test (item 6) has one thing to aim at. Where the rule belongs: one new module of the add-on, which you name.

This job gives the orchestrator and the Owner a plan they can approve. The building comes after, as separate briefs you propose here.

## Read first

- "Rules for every thread" in `CLAUDE.md`; `JOYFILLIA.md`; `docs/GLOSSARY.md`
- The ledger's entry of 27 November 2026 and its rulings of 26 November (`docs/decisions/ledger.md`)
- `docs/engineering/threat-model.md` (which rows are a wall and which a net; Part 4)
- `docs/process/known-issues.md`: every entry that is a spelling of a path (the wave 19 list, the join of 219 and 230 on Windows, the two readings)
- In `joybot-engine/addon/joybot/`: `folder.py`, `handed.py`, `history.py`, `history_watch.py`, `files.py`, `plugin_shelf.py`, `stand.py`, `own_places.py`, `vault.py`, and `low.py` where it asks the same question; their tests in `joybot-engine/tests/`
- `apps/desktop/electron/` where the app asks the same question in TypeScript (`joyfillia-plugin-box.ts`, `plugin-files*.ts`): say whether it is in or out of this module's reach, and why

## In scope

"Approach" and "Report" in this file. Nothing else.

## Not in scope

Any code, test, or other document. The "Done when" check. The engine's folders (read only).

## Constraints

- Facts from the code, with file and line. Where you cannot tell, write "not known" and what would tell.
- Windows is where this runs. You are on Linux: mark every statement about Windows's behaviour as "read, not run", and list what the orchestrator must run on Windows before the plan is approved.
- No new dependency.
- Plain words and short sentences; the glossary's capital words; no other product named; the engine is "the engine".

## Threat note

A wrong answer of this function lets an Agent's action reach Joyfillia's own files, another Agent's home, the Vault or the Owner's files. Replacing nine helpers by one can also loosen a case that one of the nine caught and the new one does not. The plan must show how that is seen before it ships.

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:planning-and-task-breakdown`.

## Done when

"Approach" in this file holds all of:

1. **The inventory.** Every function in the add-on that answers "is this path inside that folder", or normalises a path to answer it: file, line, who calls it, and which of these it handles today: links (symlinks, junctions), letter case, `\\?\` and `\??\` prefixes, shares (`\\host\share`), short names (`PROGRA~1`), `file:` forms, `..` and blank parts, trailing dots and spaces, alternate data streams (`file::$DATA`), device names, drive-relative paths (`C:name`), forward and back slashes, a path that does not exist yet. One table. A count at the end.
2. **Where they disagree.** Each pair of helpers that would answer differently for the same input, with the input.
3. **The one function.** Its name, its module, its signature, what it returns when it cannot tell (it must refuse), whether it touches the file system (and what a file that changes between the question and the use means), and the exact order of its steps.
4. **"Only stricter", shown.** How each later brief proves that no input allowed before is refused wrongly in ordinary work and no input refused before is now allowed: which existing tests stay untouched, and what new test compares old and new answers over a generated set of spellings.
5. **The slices.** The order in which the nine modules move over, one brief each or grouped, each small enough to review and to run on Windows; which goes first and why; what the orchestrator runs on Windows for each.
6. **What it does not solve.** The roads of the threat model that stay a net after this, in one short list.
7. **Risks**, and the questions only the Owner can answer (five at most).

And "Report" (12 lines at most) with the two questions answered.

## Stop and report if

- the nine modules cannot share one function without changing what an ordinary action is allowed to do
- something outside the scope must be touched

## Approach

(The worker writes this.)

## Report

(The worker writes this. 12 lines at most.)

## Verification

(The orchestrator writes this.)
