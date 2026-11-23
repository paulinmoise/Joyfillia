# 044: the nightly tidy-up, its rules (stage 4, phase 5, slice a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It deletes Memories
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach. Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, slice a only ("the rules")** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Slice b (the night: the script, `install.py`, the scheduler's job) is another brief and is not yours; build the run so that slice b only has to call it, and so that writing the notes again is one call to a function that phase 1 (`notes.py`, built at the same time by another worker) will provide: take it as a parameter, do not import it.

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: "How every phase is worked", "Where the code goes", "Files that several phases touch", "Names fixed now", and your phase
- `docs/plan/stage-4-design.md`: what stage 4 builds, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely (and the joybot vitest project, if you change the plugin); ask before the full add-on suite. Every "On the real app" check of the plan is run by the orchestrator after your report.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. Only if you change the plugin: `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases of stage 4 at the same time. The plan's section "Files that several phases touch" is the rule: append your own step to `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase and the design's choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different model follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_tidy.py -q -p no:cacheprovider` passes, with a test for every case the phase's "Check" lists for the rules and the routes.
2. `pytest joybot-engine/tests -q -p no:cacheprovider -k "store or recall or brain or access"` still passes.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Owner module, files and check as the plan says. Where the plan is silent, chosen here (no departure):

- **What counts as a copy.** Words compared after `casefold`, with punctuation and runs of spaces set aside (word boundaries kept: "ice cream" is not "icecream"). Exact copies merge only inside one layer and one Workspace. The one kept: the Owner's own hand (`stated_by_owner`) first, then the oldest (`recorded_at`, then id).
- **Near copy** ("Maybe the same"): two Memories in the same layer and Workspace, not exact copies, sharing more than half the words of the longer one. Proposed as a pair. Not across Workspaces: "Merge" deletes one, and a Memory is not deleted for one in another place.
- **Seen in 2 Workspaces:** the same words (exact, as above) in Workspace memory of two or more Workspaces, and not already in Company memory. One proposal per wording.
- **Answers.** `merge` (keep one by the same rule, delete the other), `keep-both`, `move` (the one kept by the same rule moves to Company memory, the copies in the other Workspaces are deleted: every Agent reads Company memory), `leave`. An answered proposal is never made again: a pair by its two ids, a wording by its words. A proposal one of whose Memories is gone is out of date: not listed, and answering it does nothing and says so.
- **Safety of the deletes.** The night deletes a copy only if, inside the same transaction, the copy and the one kept still have the words and place the night read (the Owner may correct one meanwhile). That check lives in `store.py` (a new `delete_copies`), the rule of what is a copy stays in `tidy.py`.
- **The night's line.** One row per local date. A second run the same night adds what it did; a run that did nothing leaves the row as it is. Line: "Nothing to tidy", or "Merged 3 copies · 2 things to look at" (singulars too).
- **The run** `tidy.run(store, night=..., write_notes=None)`: `write_notes` is called once per Workspace with the `Workspace`; slice b passes phase 1's function (or a small wrapper). One Workspace's notes failing does not stop the others or undo the merges; the failed Workspace ids come back in the result.
- **Routes:** `GET /tidy` (the last night, and the proposals waiting with their Memories), `POST /tidy/proposals/{id}` with `{"answer": ...}`.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
