# 159: The Vault on screen (stage 5, phase 9)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The screen where the Owner types keys and passwords
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** the branch `room/153-stage-5-the-vault-builder-opus-high-zv7m`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 9. The Vault on screen** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Your base is the branch `room/153-stage-5-the-vault-builder-opus-high-zv7m` (the Vault, phase 2: not yet on `main`, under review; its Report in `docs/process/briefs/153-stage-5-the-vault.md` there lists the interface you build on; merge it again before you report and say its head). The drawing is `design/screens/JF-20-*.png`: build beside it and list every place you could not match. The "Keys from before" card waits on phase 7 (brief 158, being built): build the card's place and its test against the interface the plan names, and say what is left. The Vault has a sixth door, `take-back`. A value typed on this screen goes to the add-on's door and nowhere else: not into the app's state after the save, a log, an error, the clipboard or a test's output; a test plants a made-up value and searches for it. This brief's file is on `main`: take it with `git checkout origin/main -- docs/process/briefs/159-stage-5-the-vault-on-screen.md`.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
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
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report
- `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part; the joybot vitest project all green; `pnpm run typecheck` exit 0 (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); `pnpm run lint` 0 errors; show the last lines. Every new test seen failing first. What the orchestrator must look at on the real app beside the drawing, as a list.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 9 as written: owner module `settings/vault.ts`, its files, its check. Where it is silent:

- **Doors.** `settings/vault.ts` is the only caller of `/vault*` in the plugin, through `brain/api.ts`'s `call`. It turns the wire's snake_case into the screens' shapes, sends a value only in the body of `add` / `change`, and on a failure throws a fresh `VaultError` carrying only the door's own refusal (422/404 `detail`, which `vault.py` writes without a value) or a fixed sentence: never the bridge's own message. An answer it cannot read (not an object, an entry without a name or with a kind it does not know) is refused, not shown.
- **"Keys from before" (phase 7, brief 158, not built).** The plan names only "`vault_api.py` (move, put back)". I build against `GET /vault/keys-from-before` → `{"left": <int>}` (0 once moved), `POST /vault/move`, `POST /vault/put-back`, all in `settings/vault.ts`. Until those doors answer, the card says it cannot tell and offers no button (an answer it cannot read is never taken as "all moved"). If 158 picks other names or shapes, one function in `settings/vault.ts` changes.
- **The value.** Only the dialog's own field holds it, as a password field with autofill off. On "Add"/"Save" the value is read once, the field and its state are emptied in the same handler, before the door is awaited; a refusal leaves the field empty. "Change" opens with the field empty. Nothing in the plugin writes it to the query cache, a log, the clipboard or an error.
- **Remove and take back** sit in the Change dialog (the drawing shows only "Change" on a row): "Remove" as the quiet red link at its foot, with a confirm; each first-use yes as "<Agent> may use it without asking · Take back".
- **Strings** for the Settings button and the quick action go in `i18n/en/vault.ts` (the plan names no `settings.ts` or `shell.ts`).
- **The bar.** JF-20's bar ("The Vault" and its line) is drawn by `shell/Bar.tsx`, which the phase does not name. I leave `Bar.tsx` alone and list it under "Not done" as a three-line change waiting for a yes.

## Report

**Commits** on `room/159-stage-5-the-vault-on-screen-6jjm`: `3b74890181` (approach), `dce09c03a0` (`settings/vault.ts`, `i18n/en/vault.ts`, `VaultAddDialog`), `9e4992e1cd` (`Vault.tsx`, Workspace dialog, Settings, `plugin.tsx`, `Sidebar.tsx`), `fd6aaf32d2`, `e36eeedac0` (fixes); merged `origin/main` (`1dd5f53ec6`) and the Vault's head `b28cb264fc8`. No add-on file is changed by me; `VERSION` stays the base's 95.

**Done when, run here 24 November 2026 (Linux, tools from `scripts/run-in-hermes-env`):** `pnpm run typecheck` → exit 0. `pnpm run lint` → `✖ 415 problems (0 errors, 415 warnings)`, exit 0. `vitest run --project ui src/plugins/joybot` → `156 passed (156)`, `1913 passed (1913)`. `ruff check joybot-engine` → `All checks passed!`. Engine check → printed nothing. Every new test was seen failing first (a missing module, or a rule taken out). The leak search itself was proved twice: with the value put into React state, 5 tests failed; with the field left filled, 6 failed.
**Add-on suite:** here `91 failed, 5449 passed, 115 skipped, 24 errors`; `origin/main` `16 failed, 5416 passed, 115 skipped`. 72 failures and 24 errors are `test_vault*.py` ("works only on Windows": phase 2 makes them fail off Windows, by design). The other 19 against main's 16 are git copy/merge tests (`test_history_copies`, `test_team_api`, `test_session_copies`, `test_team_hold`, `test_folder_history`, `test_plugin_shelf`, `test_plan_board_path`) that flip run to run on identical code (those three files re-run: mine 7 then 6, main 6 then 8). None is mine.

**What holds, and how it is tested:** the value field is a password field React never holds (an uncontrolled input, `autocomplete=new-password`). It is read once on Add or Save and emptied in the same handler, before the door answers, and it never fills back ("Change" opens empty). Tests plant `zz-planted-…`, then search the page's HTML, every field, every hook state and prop of React's live tree, the console and the clipboard: the value is not found after a save, during a send, after a refusal, after a failure or after Cancel. `settings/vault.ts` sends the value only in the body of `/vault/add` or `/vault/change`. A failure becomes a `VaultError` that carries only the door's words (404/409/413/415/422 `detail`, never one that holds the value) or a fixed sentence. An answer it cannot read is refused. Main sends `Content-Type: application/json` on every call (`electron/main.ts:5406`), so 415 holds for the app.

**The interface (phase 10b and later):** `vaultApi` in `settings/vault.ts`: `list()`, `add({name, kind, value, host?, username?})`, `change(name, kind, {value, host?, username?})`, `remove`, `choose(workspaceId, names)`, `takeBack(name, agentId)`, `keysFromBefore()` → `{state:'left',count}|{state:'moved'}|{state:'unknown'}`, `moveKeys()`, `putKeysBack()`. Plus `VaultEntry`, `VaultError(.refusal)`, `VAULT_KINDS`. The page is at `/vault`, and `LockIcon` is exported from `screens/Vault.tsx`. **The two questions:** today's problem is solved on screen. The next change is easier: one module calls the doors, and 10b adds its own card the same way.

**Not done / left:** (1) `shell/Bar.tsx`: done after the orchestrator's yes (one `/vault` case, its two imports, `Bar.vault.test.tsx` seen failing first). After it: typecheck exit 0, lint 0 errors, vitest `157 passed`, `1914 passed`. (2) "Keys from before" is built against `GET /vault/keys-from-before` → `{left}`, `POST /vault/move`, `POST /vault/put-back`, which the orchestrator has given brief 158 to use. Until 158 lands, the card says it cannot tell and offers no button. If 158 names them differently, `keysFromBefore`/`moveKeys`/`putKeysBack` change. (3) No real app here, so no picture.
**Where it differs from JF-20:** Row lines are built from real fields: a key moved from the AI accounts page will not read "For your AI accounts · checked today" (phase 7 gives no such mark). Remove and take back are in the Change dialog, because the drawing shows only "Change". After the move, the heading stays "Keys from before" and "All keys are in the Vault" is its line. "Teta may use it" means a kept first-use yes, so it is never shown next to "asks first the first time".
**For the orchestrator on the real app:** add a made-up key with a host. Its name is listed, and the value appears nowhere: not on the page, not in Change, not in the log. Add a saved login with a site that ends in a dot, and check that the add-on's sentence shows. Tick a name in a Workspace's dialog, save, reopen, and check it stays ticked. Check Settings' "Open the Vault" and the quick action. Put a picture beside JF-20.

**Surprising:** the commit hook needs `just` and `ruff` on the PATH (the tools environment plus the test venv's `bin`). Node 26 is needed (`.nvmrc`). The sandbox slept once, which stopped a suite run; I ran it again. No instruction was found in any file or output.

**Send back 1 (review 164), 24 November 2026:** merged `origin/room/158-…hvep` (`701c07db1a`); commits `25fd9cbada`, `5c34b96943`. (1) The card follows 158's doors as built: `{left, in_vault}` → "moved" only when `left` is 0 and `in_vault` > 0, and "No keys were found…" when both are 0. Move and put-back answer `{ok, steps, refreshed}`; an `ok` that disagrees with its steps is refused. Each key that did not move is named with the add-on's words, and `refreshed: false` says the Agents use them after a restart. (2) A new Workspace whose names fail stays on that Workspace (no "Create"): "… was made, but its names … could not be saved", with "Try the names again" and "Close". The test shows one `createWorkspace`. (3) `shown()` in `settings/vault.ts` draws a placeholder for text holding `\p{C}`, U+2028 or U+2029. It is used for names, hosts, Agents, Workspace names, steps and refusals; tests plant U+202E, U+200B and `<img onerror>` in each. (4) The change door's echo guard now has a test, which fails with the guard out. (5) "Put them back" asks in Joyfillia's own dialog; emptying a key's host in Change asks once; a name chosen for the Workspace since the dialog opened is kept on save. `IconLock` is in `ui/components/icons.tsx`, and the Bar test fails if the shell imports `screens/Vault`. Each new test was seen failing first. Typecheck exit 0; lint `0 errors, 415 warnings`; vitest `157 passed`, `1951 passed`; engine check printed nothing. Left: the Change dialog's host *field* shows the stored host as typed (`vault.py` refuses such hosts on entry).

## Verification

24 November 2026, by the orchestrator, on Windows, joined with the other six jobs of the twelfth wave in one checkout (`verify/wave-14`): types 0 errors; lint 0 errors; our screens' tests 2,081 passed; the add-on's whole suite 8,011 passed, 1 failed, 2 errors. The two errors were the keys' tests removing their folder while a sweep's thread still held the store (Windows keeps an open file): the test's clean-up now waits for that thread, and the file run again gave 139 passed. The one failure, a key check test of a PDF, passed alone and in its whole file twice (346 passed): written in known issues as a flake to watch. Before the long run the seam test showed one direct check of the system in the shelf (moved onto the seam) and the keys' lock (named as debt). Platform tests: 42 failed in 26 files, as `main`. The diff read: the engine untouched, no package changed, no test deleted or skipped, 15 key-shaped strings are made-up words in two test files. Merged as `502d6272f4e`, `VERSION` 118. Not run: the real app (brief 190).