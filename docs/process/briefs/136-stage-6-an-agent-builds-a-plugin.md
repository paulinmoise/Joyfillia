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

**Built** (approach `941296c417`; add-on `ca402f7119`; screens `dfa376b4dc`; send back `f58713eca3`; send back 1 `f8d2a5cab9`; send back 2 `6abf08e127`). Today's problem: solved for the add-on, the draft box and "New plugin…"; four wirings wait (jobs below). Next change: easier: one owner per rule, and the interface below is all later phases need.
- **Interface.** `plugin_shelf`: `start / check / install_asked(store, home, args, agent=)` (the three tools, strings for the Agent), `TOOL_SCHEMAS`, `ask_install(...) -> InstallAsk` and `install_card` (the guard's only calls), `Shelf.write_draft(folder, id, workspace_id)` (`.drafts/<workspace>/<id>/` + `files.json`), `Shelf.remove_draft`, `Shelf.tidy_drafts(at_start=, keep=)`, `Shelf.mark_asked / asked / drop_staged`, `_answer(plugin_id, **answer)` (the one way the three tools answer), `VAULT_BUILT`, `CONTRACT`. `plugin_door.DRAFT_ACTIONS_PER_MINUTE`. Route `GET /plugins/asked` (the staged installs Agents asked for: the sheet's facts, `staged`, `request`). Renderer: `pluginPartition(id, ws, draft)`, `pluginsOpen().drafts`, `stopOutOfSight(id, ws, now, draft)`, `<Box draft>`, `NewPlugin`, `NewPluginHere`, `requestFor`, `DrawingCard`, `isDrawingPicture`.
- **Rules held, each a test** (`test_plugin_build.py`, 45): the starting points pass the shelf as written; account refused until the Vault; a folder outside the Workspace, or in one the Agent is not in, refused; the folder is named by its id; a draft of an installed id gets the draft stamp and none of its data; draft data a crash left is dropped when the check opens the box; a page error holding an instruction comes back escaped inside the frame, and so do refusals naming the plugin's files; no example or no answer fails the check; paused refuses; `plugin_install` raises one card, stages and installs nothing (the tool only reports); it is refused in a Task and for a broken folder; read only may `plugin_check` but not start or install. **Send back:** two Workspaces checking one id each keep their own draft, and neither reads the other's; a Workspace number that is not one is refused (the door's own rule); a draft has its own 60 a minute per Workspace, and the installed plugin keeps its 60.
- **Send back, outside phase 6's files, by your order:** the box serves `.drafts/<workspace>/<id>` (`joyfillia-plugin-box.ts`, one rule plus a Workspace check). Its test's `draft()` helper now takes the Workspace (3 callers), and it has 2 new tests. "New plugin…" adds one item to the exact list at `PluginTabs.test.tsx:205`. The dialog is loaded only when opened, so the ToolPanel tests' SDK mock is untouched. The plan's layout line (`.drafts\<id>\`) needs your edit.
- **Departures.** (1) A page's own errors outside an action have no channel to the add-on: the check returns the shelf's refusals, each handler's error, and "did not answer". (2) **Tool order:** you asked for mine after `plugins_list, plugin_use`, but `test_plugin_guard.py:484` (main too) asserts those two are last. So `test_mission_tool.py` lists mine before them; say if that guard test may change instead. (3) Draft boxes are a list of their own (`drafts`), because `open.test.ts` pins `outOfSight` without drafts.

**Send back 1** (review 142), each test-first and seen failing; mutations re-run: copy unchecked 5 fail, frame removed 3, `folder_in` removed 7, tidy off 2.
1. Every answer of the three tools comes from `_answer`. Once the folder or the shelf's record of it is read, it goes through `frame`; the guard's refusals of `plugin_install` too. Tested with `INJECTION` in version, name, a `maker` key, says, description, start and a host.
2. `plugin_start` writes nothing. It returns the contract and each file as `{path, content}`, and refuses (by reading only) a `plugins/<id>` that is a link, a file or not empty. The test writes the files and runs `plugin_check`. `plugin_check` and `plugin_install` now copy in one walk that opens no link: on POSIX by `O_NOFOLLOW` and folder handles; elsewhere each folder's identity is compared before and after, and again once a file is open. They refuse a link at every level and compare the copy with what was checked. `stage` keeps `_copy_checked`, which now copies through that walk and compares each file with the walk (phase 2's test patches it). `install_asked` no longer reads the folder: it answers from the shelf's record. A swap test covers a folder, a file and the top folder, for both tools: nothing outside is copied.
3. A draft goes when its box closes (`/plugins/door/closed`). At an Agent's start, drafts older than 2 min go. Always: older than 10 min go, then oldest first down to `MOST_DRAFTS` 10 and `MOST_DRAFT_BYTES` 50 MB.
4. The box clears a draft session's storage (`clearStorageData`) when its box closes. Chosen over a new name per check. `joyfillia-plugin-box.ts` is Joyfillia's own file, so no `JOYBOT:` mark; its fake session gained `clearStorageData`.
5. All six outside cases, and the install one, are plugins named by their id outside the Workspace: they fail with `folder_in` removed. 6. Unattended and approvals off are tested, beside a Task.
**Send back 2.** On Windows (the path walk) every folder and file the copy opens has its real path read from its handle (`GetFinalPathNameByHandleW` through ctypes; a folder is opened following a junction, never the junction itself). It is refused unless it is the checked folder or inside it, and refused when that path cannot be read. Tests: two fake a handle's answer (a file, a folder), one passes honest answers and refuses an unknown one. A Windows-only test swaps a real junction in, for check and install; it skips elsewhere, with a reason. Mutations: file check removed, 2 fail; folder check removed, 1 fails.
**For Windows** (the orchestrator): `test_on_windows_a_junction_swapped_in_while_it_is_read_reads_nothing_outside` (2), the swap with a junction from a Low process (the path walk narrows the window there; POSIX closes it); `test_plugin_start_refuses_a_plugin_folder_that_is_a_link` (skips without link rights); item 4 on the real app. On every system `_walk` may still list, without reading them, the names in a folder swapped mid-walk; the copy then refuses.

**Jobs for later** (each needs a file outside phase 6)
- Start sends the request as the Owner's message, and to a Member other than the Session's Agent: needs an export from `src/plugins/joybot/hermes.tsx`. Today it goes into the message box, and only the Session's Agent is offered.
- The drawing card mounted above the message box with a picture of the draft: needs a capture of a hidden draft box in `electron/joyfillia-plugin-box.ts`, and a mount in the Session screen.
- The Approvals card opens the install sheet from `GET /plugins/asked`: needs the Approvals screen (`src/plugins/joybot/screens/`, the approvals view) to mount `plugins/InstallSheet.tsx`.
- A page's errors outside an action reach `plugin_check`: needs a report verb in `electron/joyfillia-plugin-kit.ts` and the box, and its door route.
- Not run: the real-app walk and pictures (no app here). No Windows-only tests were added.

**Checks** (this session, Linux, after send back 2): `test_plugin_build.py` → `72 passed, 2 skipped` (the Windows-only junction test). Box and kit → `85 passed`; whole joybot UI project → `1803 passed` (after send back 1; send back 2 touched no TypeScript). `pnpm run typecheck` passes (needs `NODE_OPTIONS=--max-old-space-size=8192` here); lint → `0 errors`. `python -m ruff check joybot-engine` → `All checks passed!`, and so does the pre-commit config. Engine `git diff --stat v0.23.1 …` prints nothing. Add-on suite: branch `19 failed, 5058 passed, 109 skipped`; `origin/main` earlier, same place, `23 failed, 4982 passed, 107 skipped`. Every failure is a git, junction or long-path test. Three are not in main's list, all git-merge tests that flip. `test_history_copies::test_a_clash_is_not_settled_by_the_folders_own_merge_rules` and `::test_a_merged_copy_is_gone_with_its_branch` each gave 1 failed and 2 passed when run alone; `test_team_api` `[paths0]` flipped before. None of their files are mine. `origin/main` merged (docs only).

## Verification

(The orchestrator writes this.)