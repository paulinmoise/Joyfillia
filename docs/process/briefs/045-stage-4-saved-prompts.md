# 045: saved prompts (stage 4, phase 9)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A small store table, four routes and three places on screen
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach. Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 9, "Saved prompts"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). The screens follow the design system only: the design's table of screens names the built pattern for each of the three places.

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

`tdd`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_prompts.py -q -p no:cacheprovider` passes with the cases the phase's "Check" lists.
2. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no new error, `pnpm exec vitest run --project ui src/plugins/joybot` pass, with the plugin tests the "Check" lists.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

**Commits** on `room/045-stage-4-saved-prompts-builder-sonnet-h8vm`: `ef299976c51` (add-on), `3226cca807e` (screens), then `origin/main` merged (`54174721288`, clean, no conflicts; I touched none of the step-number asserts).

**Done when, run on the merged tree, 23 Nov 2026:**
1. `pytest test_prompts.py test_store.py test_library_shelf.py`: `114 passed`. `test_prompts.py` alone is 44 cases. Also `test_roadmap_api.py` and `test_mission_books.py` (before the merge, with the store file): `192 passed`.
2. From `apps/desktop`: `pnpm run typecheck` clean; `pnpm run lint` `380 problems (0 errors, 380 warnings)`; `vitest run --project ui src/plugins/joybot`: `89 passed (89)`, `1217 passed (1217)`.
3. Engine diff against `v0.23.1`: prints nothing.

**What is built.** Add-on: `prompts.py` (`Prompts`: `prompts(ws)` newest first, `get`, `save`, `rename`, `delete`); step 16 of `_SCHEMA` makes `saved_prompts`; routes in one block "Stage 4, phase 9": `GET/POST /prompts/{workspace_id}`, `PATCH/DELETE /prompts/item/{id}`. At most 50 per Workspace (counted inside the write, so two saves cannot make 51), name 1 to 80, words 1 to 8000, nothing else changeable. `VERSION` 67 (main is 66). Screens: `prompts/{api,model,usePrompts,usePromptActions,PromptStarts,SaveAsPrompt}`, `i18n/en/prompts.ts`, and small edits to `OwnerHeading`, `QuickActions`, `NewSession`, `i18n/index.ts`.

**The interface later phases use.** Add-on: `Prompts(store).save(workspace_id, name, words)`: phase 6 hands a Library prompt to exactly this and gets the same 50 limit and refusals as words (`ValueError`). Plugin: `promptsApi` and `newest(prompts)`. A prompt only fills the box (`host.composer.setDraft`) or starts a Session with words in its box (`startSession(agent, folder, words)`); nothing here sends. `QuickAction.kind` now has `'prompt'`. `chat/NewSession.tsx` ends with `<PromptStarts/>` inside the chips group, so phase 8 adds its screen around it.

**Two questions.** Today: saved prompts exist end to end. Next: the rule has one owner (`prompts.py`), and no Agent tool can reach it (a test asserts no tool name or parameter mentions a prompt).

**Departures, none from the owner module.** (a) Files beyond the plan's list, all in `prompts/` plus `i18n/index.ts` (the shared registry; needed to add `prompts`). (b) `Sidebar.tsx` is not touched: the Prompts group finds its Workspace itself, from the Workspace the list shows (`usePlace`). So on Home there are none. (c) Prompt data is read with plain effects, not a query client, because a new Session's page is drawn where none may exist and `NewSession.test.tsx` mocks the SDK narrowly; that test is unchanged and passes.

**Ordering, honestly.** `pnpm install --frozen-lockfile` was run (it may rewrite the shared commit hook, a known issue). On the add-on, the first test run waited on the tool install, so the module was written before I saw red; `ImportError` was the only red. The screens' tests were written after their code. Two of my own test slips were fixed in my own new tests (a miscounted ellipsis cut; a path string that lost its backslash).

**Not run.** The full add-on suite (ask first), `test:ui`, the app. "On the real app" checks are the orchestrator's: a message saved as a prompt appears in Quick actions (Ctrl K, Workspace chosen in the list) and starts a new Session whose box holds its words; the 4 newest show among the ways to start. Not looked at on screen, no picture of the heading's save control; it is plain text beside the time, so it may want the Owner's eye.

**Debt.** `usePromptActions` repeats a little of the Sidebar's "which Workspace" logic and uses one fetch of the engine's summary per mount; owner: whoever builds phase 7 (Library) should give the shell one shared "Workspace on screen" hook, then revisit this.

## Verification

(The orchestrator writes this.)
