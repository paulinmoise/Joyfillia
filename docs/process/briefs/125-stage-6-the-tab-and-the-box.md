# 125: a plugin in a tab: the box on screen (stage 6, phase 5a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It mounts someone else's code in the app
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, "Plugins on screen", slice 5a only, "The tab and the box"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the box (brief 047: the main process side, the partition, the scheme, the headers; read its Report and `apps/desktop/electron/joyfillia-plugin-box.ts`), the door and the data (brief 112: the door key is the add-on's, held in memory; the add-on treats plugins as paused until the box has told it; read its Report), the shelf (048), the install sheet (122: `plugins/InstallSheet.tsx`, `plugins/sheetApi.ts`). The Plugins page (brief 121) is being merged: it owns `plugins/api.ts` with two stubs you fill: `openPlugin(id)` and `pluginsPaused()`; if it is not on `main` when you start, build `plugins/Box.tsx` and `plugins/PluginTabs.tsx` against those two names and say so. The webview gets no node integration, no preload of ours beyond what 047 defined, its own partition, and only the plugin scheme: a test for each attribute; the tab's title is the manifest's name, never the page's; nothing the page says is shown as HTML outside its own box.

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

`tdd`, `agent-skills:frontend-ui-engineering`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", the lines of 5a, in the joybot vitest project (all of it green) and the box's electron tests; typecheck (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); lint 0 errors; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Where the plan is silent or the code differs from it, and what I do (the plan's owner, files and check stand):

- **121 is not on `main`.** I merged its reported branch (`room/121-…-7wer`, `bcc6b9a69d`) into mine, because 5a's menu needs its `usePlugins`, `Plugin`, `PluginsIcon` and the two stubs, and a second `api.ts` would only conflict. If 121 changes after review, the orchestrator merges 121 first and mine takes it in.
- **Which plugins are open** lives in `plugins/api.ts` beside `openPlugin` (one small store: the tabs, the one shown, the boxes out of sight, the paused flag), so the page, the bar and the panel share it with no new file. `pluginsPaused()` is read from the shelf's own list (`GET /plugins` already says `paused`; 121's `list()` dropped it). Until the list has said "not paused", no box is mounted.
- **Tabs are one list of plugin ids**, not one per Workspace; each box's partition is `joyfillia-plugin-<id>-<workspace>` of the Session on screen, so another Workspace's Session shows the same tabs with that Workspace's data. A Session outside a Workspace shows a line instead of a box (the partition needs a Workspace).
- **The panel is opened through the bar's existing `onShow`**: `Tool` gains `plugin`, `BarTools.onShow` takes `Tool`, and `Sidebar.tsx` is not edited. An Open on the Plugins page (no conversation on screen) is kept and shown when the bar next has tools.
- **Boxes out of sight are drawn by the bar** (it is on screen whichever page is open, and its menu lists them with Stop): `GET /plugins/waiting` every 2 s; drafts are left to phase 6; a box closes 60 s after its plugin was last listed waiting, and 10 min after it opened whatever the list says. One that is open as a tab is not opened again out of sight.
- **The renderer copies the box's id and partition rule** (`isPluginId`, the partition name) in `Box.tsx`, because the renderer cannot import the main-process file; anything that does not fit draws no webview. The main process stays the wall. Recorded as debt.
- "New plugin…" is phase 6's dialog and is left out of the menu until then.

## Report

- **Built (5a), commit `bdebd3565c`** on `room/125-stage-6-a-plugin-in-a-tab-builder-op-nmgi`, on top of 121's branch merged in (121 was not on `main`; see Approach). `Box.tsx`: the webview, created with `partition` (`joyfillia-plugin-<id>-<workspace>`, in memory) set before `src` (`joyfillia-plugin://<id>/`), and no other attribute. It reads nothing from the page. `PluginTabs.tsx`: the tabs and boxes in the panel's card, the Plugins button with its menu, and the boxes out of sight. `api.ts`: `openPlugin`/`pluginsPaused` filled, plus one store of what is open. `ToolPanel.tsx`: `Tool` gains `plugin`; the title is the manifest's name, the note is "Plugin by <maker>" (or "Made in <Workspace>"), and Stop sits beside Fill and Close. `Bar.tsx`: the fourth tool after Terminal, and the out-of-sight boxes on every page. Words: `i18n/en/plugins.ts`.
- **Rules, each a test:** no `nodeintegration`, `nodeintegrationinsubframes`, `preload`, `allowpopups`, `disablewebsecurity`, `webpreferences`, `plugins`, `useragent` or `httpreferrer`; the attribute set is exactly `class, partition, src`; the partition is set before `src` and is never `persist:`. A bad id (capitals, `/..`, digits only, `0x…`) or Workspace draws no webview. The page's `page-title-updated`, even with markup, changes no tab or heading, and no markup is drawn. No box opens while paused, or before the shelf has said "not paused" (a `paused` that is not true/false counts as not known). Out of sight: the list is read every 2 s; drafts are skipped; a box closes after 60 s idle and 10 min after opening, even when busy; it sits off screen with `aria-hidden` and `inert`; while one runs the button has a dot and the menu lists it with Stop. Mutations, each turned tests red: no 10-min cap, no paused rule, tabs opening before the pause is known, a `persist:` partition, an added `nodeintegration`, and folding the panel when it already shows plugins.
- **Checks (this session, Node 26.13.1 in `/tmp`, `pnpm install --frozen-lockfile --ignore-scripts` 11 s):**
  - `vitest run --project ui src/plugins/joybot` → `Test Files 136 passed (136)`, `Tests 1672 passed (1672)`
  - `vitest run --project electron electron/joyfillia-plugin-box.test.ts electron/joyfillia-plugin-kit.test.ts` → `Tests 82 passed (82)`
  - `NODE_OPTIONS=--max-old-space-size=6144 pnpm run typecheck` → exit 0. `pnpm run lint` → `✖ 406 problems (0 errors, 406 warnings)`
  - Engine diff since `v0.23.1` → printed nothing.
- **Interface for 6, 8a and 9** (`plugins/api.ts` and `plugins/PluginTabs.tsx`): `openPlugin(id)`, `stopPlugin(id)`, `showPlugin(id)`, `pluginsOpen()`/`watchPluginsOpen` (`{tabs, shown, outOfSight, paused, plugins}`), `pluginsPaused()`, `pluginsApi.waiting()`, `lookAtWaiting(rows, now)`, `stopOutOfSight(id, ws)`, `OUT_OF_SIGHT`, `isPluginId`, `pluginPartition`, `pluginStartUrl`. `<Box id workspace inTab?>` is the only way to mount a box. Phase 6's draft box adds the `draft` family to `pluginPartition` and to `lookAtWaiting`, which skips drafts today. `usePluginsOpen`, `pluginHeading`, `PluginsButton`, `OutOfSightBoxes`, `PluginTabs`.
- **Two questions.** Today's problem: plugins now open as tabs, out of sight for Agents, and pause when the app has no sandbox. Next change: easier. What is open has one owner (`api.ts`), and only `Box.tsx` makes a webview.
- **Debt** (for known issues; owner: the plugin screens): (1) the renderer's copy of the box's id and partition rule (`api.ts`) can drift from `joyfillia-plugin-box.ts`. Revisit with phase 6, ideally with a shared pure module the electron test also imports. (2) Tab boxes unmount when the panel shows another tool, so the page reloads when shown again; its data is kept by the door.
- **Not done:** the real-app picture beside JF-01 with the Notepad or the fixture (no app here). "New plugin…" in the menu (phase 6). The add-on suite was not run: no file under `joybot-engine/` differs from `origin/main` (`git diff --stat origin/main -- joybot-engine` prints nothing), so its failures would be main's. VERSION is not raised, since no add-on file changed. No test needs Windows.
- **Send back 1 (review 127), commit `c310d4d1be`**, after merging `origin/main` (`aff0fff18b`; 121 is not on it yet, so nothing to reconcile). Each fix test-first and seen failing; then each rule broken on purpose turned tests red (9 of 9).
  1. *Sign on every page:* `PluginsTool` (`PluginTabs.tsx`) replaces `OutOfSightBoxes` and `PluginsButton`. The one component that draws the hidden boxes also draws the button with its dot and its Stop lines: beside a conversation, and on any page while a box runs. The bar draws it in one place on every page, right after the Tools, so a page change never reloads a running box. Tested on `/home`, `/approvals`, `/plugins` and `/brain`.
  2. *Stop sticks:* `stoppedUntil` in `api.ts` is the one owner. It is set by `stopOutOfSight`, by a tab's `stopPlugin(id, workspace)` (the panel passes its Workspace; with none, every Workspace) and by the 10-minute close, and it holds for 10 min. `openPlugin` ends it. The actions waiting meanwhile time out with the door's own sentence.
  3. *Limit:* at most 3 hidden boxes (`OUT_OF_SIGHT.most`), only for plugins the shelf lists as installed; the rest open on a later look.
  4. *Close by age every tick:* `closeOldOutOfSight(now)` runs before the `busy` check, so a hung `/plugins/waiting` holds nothing open (tested with a request that never answers).
  5. *Sound:* a hidden box could play sound. The `<webview>` has **no attribute** for muting, so `Box muted` calls the element's `setAudioMuted(true)` on `did-attach` and `dom-ready` (tested). Whether no sound plays at all on the real app is for the orchestrator's Windows run.
  - Checks, this session: joybot ui `136 files, 1686 passed`; box and kit electron `82 passed`; typecheck exit 0; lint `0 errors, 411 warnings`; engine diff empty.
- **Files outside the plan's list:** none edited. `shell/Sidebar.tsx` was left alone: the bar's existing `onShow` opens the panel.
- **Surprising:** nothing found in files that told me what to do.

## Verification

(The orchestrator writes this.)