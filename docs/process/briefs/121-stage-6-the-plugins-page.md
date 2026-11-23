# 121: the Plugins page (stage 6, phase 5b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen to an approved drawing
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, "Plugins on screen", slice 5b only, "The Plugins page"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the shelf (brief 048: `plugin_shelf.py` and its six doors: list, stage, install, set a choice, copy, remove; read its Report for their shapes) and the box (brief 047). Slice 5a (the tab and the box) and 5c (the install sheet) are other briefs: "Open" calls one function you export and leave as a stub that 5a fills (`openPlugin(id)` in `plugins/api.ts`); say so in the Report. You make `plugins/api.ts` and `plugins/Shelf.tsx`, the route in `plugin.tsx`, and the words; another builder (brief 122) adds `plugins/InstallSheet.tsx` to the same folder at the same time and also needs `plugins/api.ts`: you own that file; export the shelf's calls one function per door so they can import them. A plugin's name, maker and description come from someone else's manifest: shown as text, never as HTML, cut to a length.

The two questions. Today's problem: this part of stage 6 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-6-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-6-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-6-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part, in the joybot vitest project (all of it green); typecheck (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); lint 0 errors; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 5b is the approach; no departure from its owner (`plugins/`), files or check. Where it is silent:

- **Today's problem / next change:** the page has no screen and no calls. `plugins/api.ts` is the one place the shelf's six doors and their snake_case shapes are read (strictly: a plugin row it cannot read is left out and counted, never shown half-read); 5a (menu), 5c (sheet) and 7 (link) import it and `usePlugins`. Text from a manifest goes through one `cut()` (control and bidi characters removed, a length) and is only ever rendered as React text.
- **The pause flag** has no channel to the page yet (the box holds it in the main process; adding one is outside my files). `api.ts` exports `pluginsPaused()` and `openPlugin(id)` as stubs (false, no-op) that 5a fills; the page already shows the line and disables Open when paused.
- **Files beyond the list:** `plugins/usePlugins.ts` (the list as a query, shared with 5a's menu), `plugins/PluginsIcon.tsx` (the Bar's puzzle piece; 5a's button may reuse it), `i18n/en/plugins.ts`, and a three-line `/plugins` case in `shell/Bar.tsx` so the bar names the page (without it the bar calls it a conversation).
- **The three-way choice** is a radio group of three buttons ("Allowed", "Asks first", "Not allowed"); the drawing of the page does not exist.
- **Left to phase 7:** "Install from a link" and "Look for an update". "Copy to change it" copies into the open Workspace (or the one picked, as the Library does).

## Report

- **Built (5b):** the page at `/plugins` (`plugins/Shelf.tsx`): one glass row per plugin with name, maker, version, description, the reach chip ("Reaches nothing outside its box" / "Talks to a, b and N more"; files the Owner picks do not count), Open, Copy to change it, a "…" menu with Remove (asks: keep data / delete data / keep it), and an unfolding "What Agents may do" with the three-way choice per action. "Plugins are paused…" line and Open off while `pluginsPaused()`. Route in `plugin.tsx`, a bar title in `shell/Bar.tsx` (3 lines, new test beside the old), words in `i18n/en/plugins.ts`.
- **Interface for 5a, 5c, 7 (`plugins/api.ts`, mine):** `pluginsApi.list / look / install / setChoice / copy / remove` (one per door); types `Plugin`, `Manifest`, `Looked` (the sheet's facts, `staged` token, `fingerprint`, `new`/`removed` reach, `changedActions`, `newActions`, `choices`), `Reach`, `Choice`; `cut(words, max)` and `MAX` (every word of a manifest goes through it: one line, no control or direction characters, a length); `why(error)` (the add-on's 422/404 sentence, cut). `usePlugins()` (`plugins/usePlugins.ts`) is the shared list query; `PluginsIcon` is the puzzle piece. 5c and 7 add no call of their own.
- **Stubs 5a fills:** `openPlugin(id)` (does nothing) and `pluginsPaused()` (false). No channel carries the box's sandbox flag to the page yet, and adding one is outside my files. The page already acts on both.
- **Strict reading:** a row the add-on gives that cannot be read whole is left out and counted ("N plugins could not be read…"), never shown half read; an unknown choice reads as "Not allowed". Text is only ever React text (a test feeds `<img onerror>` and `<script>`).
- **Two questions:** it solves the page and the calls. The next change is easier: the shapes are read in one place, so a new door field is one edit; the hook and `cut` are shared, not copied.
- **Checks (21 Nov 2026 session, `b25167bdf8`, Node 26.13.1 from nodejs.org in `/tmp`; `pnpm install --frozen-lockfile --ignore-scripts` 11 s):**
  - `vitest run --project ui src/plugins/joybot` → `Test Files 125 passed (125)`, `Tests 1512 passed (1512)`. My 49 tests in 5 files; each failed first (no module / no route).
  - `pnpm run typecheck` → no output (passed). `pnpm run lint` → `0 errors, 381 warnings` (none in my files; `eslint` on them prints nothing).
  - Engine diff `git diff --stat v0.23.1 -- agent gateway …` → printed nothing.
  - Against the real doors: a throwaway add-on test dumped `GET /plugins`, `/plugins/look`, `/install`, the choice and `copy` answers; every one read through `api.ts` with `unreadable` 0. The throwaway test is deleted.
- **Files:** new `plugins/{Shelf,api,usePlugins,PluginsIcon}` with tests `Shelf.test.tsx`, `api.test.ts`, `register.test.ts`; `i18n/en/plugins.ts`; `shell/Bar.plugins.test.tsx`; changed `plugin.tsx`, `shell/Bar.tsx`. No add-on file, so `VERSION` is not raised.
- **Not done:** the real-app picture beside JF-01 (no app here); the add-on suite (no add-on file changed; not run, so no comparison with `origin/main`); "Install from a link" and "Look for an update" (phase 7); the install sheet (5c). No test needs Windows.
- **Surprising:** `pnpm install` refuses Node 24 (`engines` wants ≥26): I used a Node 26 in `/tmp`. The doors still rest on the app's sign-in alone (048's debt): install and set-choice must be gated by phases 3 to 6, not by this page's buttons.
- **Branch:** `room/121-stage-6-the-plugins-page-builder-son-7wer`, code `b25167bdf8`.

## Verification

(The orchestrator writes this.)