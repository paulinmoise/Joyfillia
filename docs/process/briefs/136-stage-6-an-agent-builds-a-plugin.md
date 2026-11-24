# 136: an Agent builds a plugin (stage 6, phase 6)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. An Agent writes code that then runs in the app
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 6, "An Agent builds a plugin"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the box (047), the shelf (048), the door and the data (112: a draft's data is kept apart; the door key is the add-on's, in memory; paused until the box has told), Agents and the guard (126: `plugin_door.judge`, the Owner's yes recorded by `guard.after_answer` and taken once by `use()`; `plugins_list` scoped to the Agent's Workspaces), the tab and the hidden boxes (125: `plugins/api.ts`, `<Box>`; phase 6 adds the draft family to `pluginPartition`, and must drop a draft's data when its box is opened again after a crash: 112's note), the install sheet (122). The exact tool list in `test_mission_tool.py` grows by your tools and nothing else in that test changes. What an Agent wrote is someone else's code like any other plugin: `plugin_install` raises a card and installs nothing without the Owner's yes on the sheet.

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
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- Other builders change plugin_shelf.py, plugin_api.py and store.py at the same time: add, never reorder; a new store step is appended; merge origin/main before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part: `pytest joybot-engine/tests/test_plugin_build.py`, the plugin's tests, typecheck, lint; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `plugin_shelf.py` (start, check, install), `plugin_starts/` for the four starting points, `plugins/NewPlugin.tsx` and `plugins/DrawingCard.tsx` on screen. Where the plan is silent:

- **The tools.** `plugin_start {id, kind, name?, workspace?}`, `plugin_check {path, examples: {action: input}, workspace?}`, `plugin_install {path, workspace?}`. The Workspace is chosen as `plugin_use` chooses it (`access.target_for`); the folder must be inside that Workspace's folder (`folder_in`). Bodies live in `plugin_shelf.py`; `__init__.py` only dispatches; the shelf imports `plugin_door` inside the functions (the door already imports the shelf).
- **plugin_check** copies the checked folder to `.drafts/<id>/` with its `files.json`, drops any draft data and waiting calls left for (id, Workspace) (112's note: a crash left them; the check is what opens a draft box), puts every declared action on the door's list with the draft stamp and the draft's own manifest, waits for each (the waits overlap: 20 s in all, not per action), and returns one report through `plugin_door.frame`: the shelf's refusals, each action's answer or error, an action with no example. An action with no example is a failed check, not skipped.
- **Page errors.** No channel carries a page's own errors (outside an action) from the box to the add-on, and the box and kit are phase 1 and 3 files. What comes back is every refusal the shelf makes and every error a plugin's handler answers (the kit's `actions.answer` with `error`), plus "did not answer". Errors at page load: under "Not done", owner the box.
- **plugin_install** asks: the guard calls `plugin_shelf.ask_install`, which stages the folder (`Shelf.stage`, as `/plugins/look` does) and keeps the request; the guard raises the card (kind `plugin`) naming the plugin and its reach, and puts it on the Approvals list. The tool itself never installs: after the card it only reports whether the Owner installed that staged copy. Installing stays the sheet's route (`/plugins/install` with the token and fingerprint). New route `GET /plugins/asked`: the staged installs Agents asked for, for the screen to open the sheet. In a Task, a run nobody watches or with approvals off: refused, as a send. `plugin_check` is a reader (`READERS`); `plugin_start` writes and is not.
- **"own account"** is written in `plugin_starts/account/` and refused by `plugin_start` until the Vault exists (one constant in the shelf).
- **Screen.** `pluginPartition(id, workspace, draft)` and `lookAtWaiting` open draft boxes out of sight; `Box` takes `draft`. `NewPlugin.tsx` (JF-23) writes the request into the Session as the Owner's message; `DrawingCard.tsx` as the design describes. Wiring the sheet into the Approvals card and the drawing card's picture source need files of other phases: under "Not done" if so.

## Report

**Built** (commits `ca402f7119` add-on, `dfa376b4dc` screens; approach `941296c417`). Today's problem: solved for the add-on and the draft box; the screens are built and tested, two wirings wait (below). Next change: easier: one owner per rule, and the interface below is all later phases need.
- **Interface.** `plugin_shelf`: `start / check / install_asked(store, home, args, agent=)` (the three tools, strings for the Agent), `TOOL_SCHEMAS`, `ask_install(...) -> InstallAsk` and `install_card` (the guard's only calls), `Shelf.write_draft(folder, id)` (`.drafts/<id>/` + `files.json`), `Shelf.mark_asked / asked / drop_staged`, `VAULT_BUILT`, `CONTRACT`. Route `GET /plugins/asked` (staged installs Agents asked for: the sheet's facts, `staged`, `request`). Renderer: `pluginPartition(id, ws, draft)`, `pluginsOpen().drafts`, `stopOutOfSight(id, ws, now, draft)`, `<Box draft>`, `NewPlugin`, `NewPluginHere`, `requestFor`, `DrawingCard`, `isDrawingPicture`.
- **Rules held, each a test** (`test_plugin_build.py`, 35): starting points pass the shelf as written; account refused until the Vault; folder outside the Workspace or in one the Agent is not in refused; folder must be named by its id; draft of an installed id gets the draft stamp and none of its data, the installed box takes nothing; draft data left by a crash dropped when the check opens the box; page error with an instruction comes back escaped inside the frame, and so do refusals naming the plugin's files; no example or no answer fails; paused refuses; `plugin_install` raises one card, stages, installs nothing (the tool only reports), refused in a Task and for a broken folder; read only may `plugin_check`, not start or install; a staged copy changed after asking is not offered.
- **Departures.** (1) Page errors outside an action have no channel from the box to the add-on (box and kit are phases 1/3): the check returns the shelf's refusals, each handler's error, and "did not answer". (2) My three tools sit before `plugins_list, plugin_use` in the tool list, because `test_plugin_guard.py` pins those two as last. (3) Draft boxes are a list of their own (`drafts`), not inside `outOfSight`, because `open.test.ts` pins `outOfSight` without drafts.

**Not done**
- "New plugin…" in the Plugins menu: `PluginTabs.test.tsx:205` pins the menu items exactly; adding the item changes that test. Needs your yes; then one `<button role="menuitem">` opening `NewPluginHere`.
- Start sends to the Session's message box (Owner presses Send), and offers only the Session's Agent: sending as his message, or to another Member, needs an export from `hermes.tsx` (not this phase's file).
- The drawing card is not mounted and has no picture source: capturing a hidden draft box needs the main process (box file). The sheet is not opened from the Approvals card: `GET /plugins/asked` gives it what it needs; the Approvals screen is not this phase's file.
- The real-app walk and pictures: not run (no app here). No Windows-only tests added.

**Debt.** A draft's actions count against the installed plugin's 60 a minute (the door counts by id). `.drafts/<id>` is one folder for every Workspace (the fixed layout): two Workspaces checking one id at once overwrite each other's draft. Owner: plugin_door / the plan; revisit with phase 12.

**Checks** (this session, Linux): `pytest test_plugin_build.py` → `35 passed in 7.45s`. Plugins' vitest → `Test Files 10 passed (10) / Tests 205 passed (205)`; whole joybot project → `146 passed / 1802 passed`. `pnpm run typecheck` passes (needs `NODE_OPTIONS=--max-old-space-size=8192` here, else node aborts); `pnpm run lint` → `0 errors`. Engine `git diff --stat v0.23.1 …` prints nothing. Add-on suite: branch `20 failed, 5020 passed, 107 skipped`; `origin/main` in the same place `23 failed, 4982 passed, 107 skipped`. Every failure is a git, junction or long-path test. Three show only on the branch (`test_history_copies` unsaved work; `test_team_api` clash `[paths0]`, `[paths2]`), but they also flip on their own: rerun alone they gave 5 failed and then 4 failed out of 7, and main fails other cases of the same tests. None are mine. `main` had not moved, so no merge was needed.

## Verification

(The orchestrator writes this.)