# 046: the first Library (stage 4, phase 10)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. Words and plain files, with one test
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Build **Phase 10, "The first Library"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). These are words the public will read and instructions Agents will follow: plain, short, useful, the Owner's tone as in the built screens (`apps/desktop/src/plugins/joybot/i18n/en/`). Phase 6 (`library.py`) is not built yet: your test checks `item.json` against the format in "Names fixed now", written so that phase 6 can swap in its own loader in one line.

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

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_library_shelf.py -q -p no:cacheprovider` passes: every item fits the format, the counts are 3, 2, 2, 3 and 8, every path in `adds` stays inside the item's `files/` and the Workspace's folder, each guided instruction is under 2,000 characters, and no file holds a word from the test's list of refused names.
2. A starter kit's page opens in a browser as a plain working page with no call to the network (say how you checked).
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

Built phase 10 on branch `room/046-stage-4-the-first-library-builder-so-trwv`. Sonnet 5.5, 23 November 2026.

**What is there.** `joybot-engine/library/<kind>/<id>/item.json` with `files/` for 18 items: 3 skills, 2 starter kits (a shop page; a one-page business plan), 2 design packs, 3 guided Sessions, 8 prompts. 33 files. Test: `joybot-engine/tests/test_library_shelf.py` (13 tests).

**Done when.**
1. `pytest joybot-engine/tests/test_library_shelf.py` passes, 13 tests. Not run: the full suite. I checked the tests can fail: a refused word, a `../x` path and a `<script src=https://…>` were each caught, then restored.
2. The shop page, opened from disk in a real browser (Chrome DevTools): two requests only, `index.html` and `style.css`, both `file:`; "Order" jumps to the order steps. The test also refuses `http:`, `//`, `url(`, `@import` and scripts in every page and style sheet.
3. Engine diff against `v0.23.1` prints nothing.

**The interface phases 6, 7, 8 and 9 build on.**
- Fields: `id`, `kind`, `name`, `line`, `adds`, `skills`, `prompts` on every item; a guided one also has `steps` and `instruction`. Nothing else. `kind` equals its parent folder; `id` equals its folder.
- `adds` are `/` paths inside the item's own `files/`, and every file in `files/` is listed.
- **A skill:** `adds: ["SKILL.md"]` (relative to the skill's folder, not the Workspace's); phase 6 puts it in `.agents/skills/<id>/`.
- **A design pack** adds `design-pack/Design.md`, `design-pack/style.css` and `.agents/skills/follow-the-design-pack/SKILL.md`, a plain file in `adds` (the pack carries its own skill; both packs hold the same one, so replacing works). Phase 6 must trust `.agents/skills` for it as for a skill item.
- **A kit's** `skills` names a skill on the shelf (`plain-words`, `decision-log`). A prompt item holds one `{name, words}` in `prompts`; kits add no prompts.
- Guided and prompt items have no `files/`.
- To use the add-on's loader, change `SHELF_LOADER` in the test, one line.

**Choices I made:** the refused names (earlier names of the app, other products) are kept in the test as SHA-256 digests, so no such name is written in the repository. Skill `adds` is `["SKILL.md"]` as above.

**Not done:** `VERSION` untouched (no add-on code changed). No `pnpm install` (no plugin change). The orchestrator reads every item; the words are mine and the Owner's tone needs his eye.

## Verification

(The orchestrator writes this.)
