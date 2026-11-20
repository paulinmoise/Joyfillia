# 001: the README says where Joyfillia stands today

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 0. One paragraph in one document, easy to undo
- **Way of working:** turn-based
- **Runs on:** Haiku 5.5 (`claude-haiku-5-5`), low effort, local, its own worktree
- **Approach first:** no

## Goal

`README.md` still describes 19 November 2026 and says the hands-on side is ahead. Stages 1 and 2 have been built since. A person who opens the repository should read where it stands today.

## Read first

- `README.md` lines 10 to 12: the heading "Where it stands" and its paragraph
- `docs/plan/roadmap.md` lines 30 to 34 (what stages 1 and 2 are) and lines 47 to 48 (what is built and what is still open in each)
- `docs/GLOSSARY.md`: use its words (Workspace, Session, Agent, Owner, "a plan")

## In scope

- The one paragraph under "Where it stands" in `README.md` (line 12)
- "Report" in this file

## Not in scope

Everything else: the rest of `README.md`, its tables, every other file, the "Done when" check below, tests, CI config, the engine's folders.

## Constraints

- Keep the paragraph's style: plain words, short sentences, three or four of them, and its last sentence ("No code is written for a stage before its design is approved.") unchanged.
- It starts with the date "20 November 2026." It says stage 1 (the workbench) and stage 2 (your own plan) are built, says in a few words what is still open in each, as the roadmap's lines 47 to 48 do, and says the other six stages are ahead.
- Name no product or company. The roadmap names two vendor programs; this paragraph does not need them.
- State nothing the roadmap does not say.
- No install is needed for this job. Do not run the app's tests.

## Skills to load

None.

## Done when

Run from the root of your worktree. All four must hold.

1. `git diff --stat room/set-this-project-up-as-an-orchestrator-a-bi67...HEAD -- . ":(exclude)docs/process/briefs"` lists `README.md` and nothing else, with fewer than 10 lines changed. (That branch is where your worktree started.)
2. `grep -c "19 November 2026" README.md` prints `0`.
3. `grep -c "^20 November 2026\." README.md` prints `1`.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(not asked for)

## Report

(The worker writes this. 30 lines at most.)

- **Built:** The "Where it stands" paragraph in `README.md` now starts "20 November 2026." It says stage 1 (the workbench) and stage 2 (your own plan) are built, names what is still open in each, and says the other six stages are ahead. The last sentence is unchanged.
- **Commands run:** `grep -c "19 November 2026" README.md` → 0; `grep -c "^20 November 2026\." README.md` → 1; `git diff --stat room/set-this-project-up-as-an-orchestrator-a-bi67...HEAD -- . ":(exclude)docs/process/briefs"` → `README.md | 2 +-`; engine diff against `v0.23.1` → empty. No tests or install run (not needed for this job).
- **Files changed:** `README.md` (one line). This report in the brief file.
- **Branch and commit:** `room/001-readme-where-it-stands-builder-haiku-hr2z`, commit `c78bb289c3` (README). This report is a separate, later change.
- **Not done:** Nothing in the scope. The "Done when" check 1 only passes after the commit, so the work is committed.
- **Surprising:** The `lefthook` pre-commit hook ran and skipped every lint job (no matching staged files). No failures.

## Verification

(The orchestrator writes this: what was run, the result, the date.)

Run by the orchestrator in the worker's worktree on 20 November 2026.

- Check 1: the diff from the starting branch lists `README.md` only, 1 line in, 1 line out. Passes.
- Check 2: `grep -c "19 November 2026" README.md` printed `0`. Passes.
- Check 3: `grep -c "^20 November 2026\." README.md` printed `1`. Passes.
- Check 4: the engine check printed nothing. Passes.
- The diff was read: one paragraph, in scope, no test or check touched, no dependency, no secret, no other product named. Its last sentence is unchanged.
- The fast loop was not run: the change is one paragraph of a document, and the full baseline run was using the computer.
- One fault of form: the worker left its Report uncommitted in its worktree. The orchestrator copied it here.
- The README commit was brought to the orchestrator's branch. Nothing was pushed.
