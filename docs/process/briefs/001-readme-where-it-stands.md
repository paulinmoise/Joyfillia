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

- **Built:**
- **Commands run:**
- **Files changed:**
- **Branch and commit:**
- **Not done:**
- **Surprising:**

## Verification

(The orchestrator writes this: what was run, the result, the date.)
