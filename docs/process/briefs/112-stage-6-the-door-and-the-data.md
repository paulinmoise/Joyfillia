# 112: the door and the data of a plugin (stage 6, phase 3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What a plugin may ask of Joyfillia
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, "The door and the data"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the box (brief 047: the main process never parses a door call's body; it forwards it as text, `inputJson`, with at most 2 calls in flight per plugin and one `files.save` a second; the add-on's door route parses it: that is you) and the shelf (brief 048: `plugin_shelf.py`, the `plugins`, choices and `plugin_data` tables; kept data is not inherited by another source; all six shelf doors rest on the app's sign-in alone, so install and set-choice must be checked by you where this phase calls them). Also from 047's review: the shelf's id rule accepts all-digit and `0x` ids that the box refuses to open: make `plugin_shelf.checked_id` refuse them too, with a test (allowed in this brief). A plugin is someone else's code: every field of a door call is checked for type and size before use, a plugin reaches only its own data and only the Workspace it was opened in, and nothing a plugin sends is shown to an Agent as an instruction.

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
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part (the plan names the files); a call for another plugin's data, another Workspace, an unknown action, a body that is not the shape, and one over the cap are each refused with a sentence and change nothing; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `plugin_door.py` (add-on) and `joyfillia-plugin-kit.ts` (main process); files as listed. Where the plan is silent:

1. **The key travels in the body, not a header.** `callAddon` (main.ts's `handleHermesApiRequest`) forwards only method, path and body, so the box sends `{key, plugin, workspace, draft, verb, inputJson}`; the add-on compares the key in constant time before it reads anything else. No change to main.ts.
2. **The door answers 200 with `{ok, value}` or `{ok: false, error: <sentence>}`** for everything the plugin did wrong, because `callAddon` throws on a 4xx and the box would lose the sentence. Only a missing or wrong key is a 403.
3. **Routes**, in one block of `plugin_api.py`: `POST /plugins/door` and `POST /plugins/door/answer` (the box sends `actions.answer` there), `POST /plugins/door/paused` (the box's start, with the key), `POST /plugins/door/closed` (a draft box closed: its data dropped), all four behind the key; `GET /plugins/waiting` for the renderer (which plugin, which Workspace, nothing more); the shelf's list gains `paused`.
4. **Verbs** the add-on knows: `data.get/set/list/remove`, `actions.take`, `actions.answer`. Every other verb is refused in words (`files.*`, `checkout` are later phases; `kit.*` and `look` never reach the add-on). Each body must be exactly its shape: an extra field (a `plugin` or `workspace` named in the body included) is refused.
5. **Waiting actions live in the store** (`plugin_waiting`), because `plugin_use` runs in the Agent's process and the door in the web server's. `put` checks the input against the action and the 60-a-minute cap; `wait` polls until the answer or 20 s, then removes the call. Phase 4 calls `put`, `wait` and `frame`.
6. **The key is made at the add-on's first use in a process** (a new one each start, written atomically to `plugins/.door-key`), never at import, so loading `plugin_api.py` in a test never writes into a real data folder. The box reads the file on every door call.
7. **The kit's `qr` and `icons`** are answered in the main process as the plan says; it parses only those two tiny bodies (capped at 4 KB), never a call that goes to the add-on.
8. `checked_id` refuses all-digit and `0x` ids, matching the box.

Risk: the TS part needs Node 26 and pnpm 12 (fetched into `/tmp`, not the repo); if the install or the electron vitest project does not run here in 15 minutes, the kit is left under "Not done".

## Report

**Commits**, one branch, `room/112-stage-6-the-door-and-the-data-builde-992h`: `d15bd9a272` (add-on: `plugin_door.py`, store step, routes, `checked_id`, VERSION 78); `b7dc2e12c4`, `3cf65a3f1f` (the kit); `d7c4ffaa09`, `3b80f74d9f` (the box: door key in each call, `actions.answer` to the answer route, paused told at start with retries, a closed draft box drops its data, `/kit/joyfillia.js` served, `kit.*` answered in the main process); `6716874a1d` removes phase 1's line refusing `/kit/joyfillia.js`, merged in `2a34ebb293` on the orchestrator's yes; `79e449a5df` meets its condition (`/kit/joyfillia.js` served with the box's type and headers; `/kit/`, other names, `..`, `%2e%2e`, `%2f`, `%5c`, `//` and upper case refused) and adds the icons test. A call goes without `key` when the box cannot read one, and the add-on refuses it.

**Checks, seen in this session.** `pytest test_plugin_door.py`: `114 passed`. Each of these is refused with a sentence and changes nothing (the store's rows are checked after): another plugin's data, another Workspace, an unknown verb, a body that is not the shape, one over the cap. A call without the key gets 403 on all four key routes, with or without a sign-in header. Mutations of the rules (key, draft table, frame, numeric ids, 20 MB, rate, shape, answer by another, 8,000 cut, a box serving any `/kit/` path, an icon loader that raises) each turned tests red. Box and kit vitest: `78 passed`. Whole add-on suite: mine `20 failed, 4084 passed`; `origin/main` `18 failed, 3972 passed`. The 15 shared failures are junction, `cmd` and Windows-path tests. The 8 that differ are git `history_copies`/`team_api`/`history_online` tests; rerun 3 to 8 times each, every one also fails on main. None is mine. Typecheck: exit 0 (needs `NODE_OPTIONS=--max-old-space-size=8192`; the default heap ran out). Lint: 0 errors, none of the warnings in my files. UI vitest `src/plugins/joybot`: `1349 passed`. The engine diff prints nothing.

**The door key, for the reviewer.**
- *What it protects:* the add-on's four key routes, `/plugins/door`, `/door/answer`, `/door/paused` and `/door/closed`. Without the key, a caller cannot speak as any plugin to its data in any Workspace, take or answer its waiting actions, set the paused flag, or drop a draft's data. The app's sign-in is not enough: the renderer and the engine app's runtime plugins hold it too. The key widens no plugin's network reach and no route returns it.
- *Where it lives:* `<data folder>/joybot/plugins/.door-key`, 64 hex characters. `plugin_door.make_door_key` writes it whole (temp file, then `os.replace`; mode 0600 where the system honours it, the data folder's ACL on Windows). A new key is made on the add-on's first use in each process (`ensure_door_key`, from `GET /plugins` and `GET /plugins/waiting`), never at import.
- *Who reads it:* the add-on, per call, compared with `hmac.compare_digest`; the box in the main process, per call (`readDoorKey`). The box sends it in the body because `callAddon` forwards no headers, so it crosses loopback to the engine inside the body. Whether the engine logs bodies was not checked. Never sent to the renderer or a plugin. Any program running as the same user can read the file, an Agent's command at Low included (Windows' default label stops writing up, not reading). But `_below_medium` refuses a Low caller on every route, so the key alone gets it nothing; a Medium program the Owner runs could use it, as with the sign-in (design: accepted). Not checked (Windows real app): whether the renderer's `hermesDesktop` bridge can read it.

**The interface for phases 4, 6, 8a and 9** (`plugin_door.py`): `Stamp(plugin, workspace, draft)`; `Door(store, home).put(stamp, action, input, manifest=None) -> call`, `.wait(call) -> {"output"}|{"error"}` (still the plugin's words) or `NoAnswer`; `frame(plugin_id, value)`, the only way a plugin's words reach an Agent; `fit_input`, `shape_answer`, `Door.call(stamp, verb, input_json)`, `PAUSED`. `joyfillia.js`: `data.get/set/list/remove`, `actions.on`, `kit.qr`, `kit.icons`. Later verbs go in `_VERBS` and the kit script. The door answers 200 with `{ok, value|error}`, because `callAddon` loses a 4xx's words.

**Two questions answered.** Today's problem: the door, the data and the kit exist, behind the key. Next change: each rule has one owner (`plugin_door.py`, `joyfillia-plugin-kit.ts`), and the shelf's id rule matches the box's.

**The QR library:** no gap. `qrcode` 1.5.4 is a direct dependency of `apps/desktop` (`package.json:147`). esbuild bundled the kit with it inline, and run from `/tmp` with no `node_modules` the bundle drew a QR code; `kit.icons` returned `[]` there.

**Not done.** The real-app checks, Windows only: the fixture's door call for another id's data, and whether the `hermesDesktop` bridge can read `.door-key`. Not run. No Windows-only tests were added.

**Send back 1 (review 116), each fix test-first and seen failing.**
- (1) `hardening.ts` `sensitiveFileBlockReason` (marked `JOYBOT:`) refuses `.door-key` in any case, with trailing dots or spaces, as a `:`/`::$DATA` stream, and the add-on's temp name `.door-key.<32 hex>`. The resolver then refuses a real `.door-key` file and a link to it under another name, because the real path is checked again. Not covered by the name rule: an 8.3 short name (`DOOR-K~1`) and a hard link. The short name should be caught by the second check, if Windows' `realpath` returns the long name; that needs proving on Windows. A hard link has a real path of its own, so the second check would not see it. The existing names in the function cover case only, nothing else.
- (2) Whole numbers are bounded to ±2**53 where they are first read: `parse_body`'s `parse_int`/`parse_float`, `_fits` for an Agent's input, and the call id. The door route catches `ArithmeticError` as a refusal. A call id of 10**30, a 400- or 5,000-digit number and `1e999` are each refused with a sentence; mutations of each bound turned tests red.
- (3) The cut measures the escaped text as it stands in the frame (`_escaped`, shared with `frame`). 8,000 emoji, accents or `<` now frame in at most 8,000 characters, cut, not emptied.
- Checks: `test_plugin_door.py` + `test_plugin_shelf.py` `2 failed, 295 passed` (the 2 are the Windows junction tests). Box, kit and hardening vitest `2 failed, 126 passed`: the 2 are `writeSecretFileAtomic`/`tightenSecretFileMode` file-mode tests, which fail the same way on the untouched file in this sandbox. Typecheck exit 0, lint 0 errors, ruff passed, the engine diff is empty, VERSION 78 (main 77).
- Other secrets of the add-on in the data folder that the renderer has no need to read (not fixed here, for the orchestrator): the plan program's own sign-in in `joybot/plans/codex/` (by that program's convention `auth.json`; read from `plan.py`, the file was not looked at); and `joybot/brain.db` with its `-wal`/`-shm`, the whole store (every Memory, plugin data, waiting inputs, settings). The engine's own `.env` files are already refused.

**Send back 2: stopped before building (the key in memory, handed through the engine's environment).** Read from the code: the engine the box talks to is the local gateway. `main.ts:11741`: "`hermes gateway ensure` below IS the attach-or-start step for the canonical local gateway"; every API call, the add-on's routes included, goes to it (`main.ts:15921`). It is a detached owner the app never stops: `local-gateway.ts:22` "outlives a dev session", `:40` "Never retain/kill its detached owner". It may have been started by an earlier run of the app, by `hermes gateway` on the command line, or by an auto-start task (`local-gateway.test.ts:644`). So yes, the app attaches to an engine it did not start, and on every start after the first it usually does. A key made per run and handed through the environment reaches only a gateway the app starts in that run. From the second start on, the box's key is not the gateway's, every door route refuses, and the Owner sees "Plugins work only inside Joyfillia. Close Joyfillia and open it again." Doing that does not help, because the gateway stays. Nothing was built for send back 2; options are with the orchestrator.

**Send back 2, corrected (the add-on owns the key and holds it in memory; the file only tells the box).** This replaces "Where it lives" and "Who reads it" above. Each fix was written test-first and seen failing.
- *The add-on* (`plugin_door.py`): `ensure_door_key(home)` makes the key once per process and holds it in memory. `key_matches` compares against that memory with `hmac.compare_digest` and never reads the file to decide. On first make it writes the file whole (temp file, then `os.replace`). When a call is refused for a wrong key, and the file is missing or says something else, it writes the file again, at most once a minute (`HEAL_EVERY_S`). Removed: `make_door_key`, `door_key`, and the per-call read. Only a key route makes the key (door, answer, paused, closed); the list and waiting routes no longer do. A profile gateway that serves no door call should never write its own key over the serving gateway's file.
- *Does healing help an attacker?* No. A rewrite only puts the true key back, at most once a minute, and only after a refused call. Writing their own value into the file gets them refused, because the add-on compares against memory. Reading the file to get the key gains nothing from healing: the file already holds the key. Who can read it is the exposure, and that is unchanged (see the terminal, below). The one cost: a program that keeps deleting the file makes the add-on write it once a minute. That is a small disk write, not an opening.
- *The box* (`joyfillia-plugin-box.ts`, `createDoorKeys`): keeps the key it learned in memory. It reads the file with node's `fs` only when it has none, and once more after a 403. If the file says nothing new, or the retry is refused again, it gives up. A plugin then gets 503 with `DOOR_KEY_REFUSED_SAYS`: "Plugins cannot reach Joyfillia right now. Try again in a minute; if it goes on, close Joyfillia and open it again." The key's only source is that file read; nothing from the renderer or a plugin reaches it, and the body's `key` field from a plugin is dropped as before. Paused at start: if no file exists yet, the box waits one round (15 s). After that it calls without a key; the add-on makes its key, writes the file and refuses, and the box learns the key from the file. The closed call goes through the same holder. The errors the box sees carry the add-on's 403 text (`NOT_THE_BOX`), never the request body.
- *Tests added.* Add-on: an attacker's 64 hex characters in the file are refused, at the module and at the route, and the true key passes; after the file is trashed the true key still passes; the file is written again at most once a minute; the key appears in no log line, no response and no settings row (caplog plus every response body). Box: keeps the key and reads again only after a refusal; with no key it learns from the refusal and passes; a second refusal gives the sentence and never the key; a failure that is not a 403 still says "could not answer"; paused with no file at start; paused retries while the add-on is down. Mutations: compare against the file → 5 red; no heal → 1 red; heal on every call → 1 red.
- *Tests removed* (they tested the per-call read this ruling ends). Add-on: `test_the_door_key_is_made_once_per_start_and_kept_in_its_file`, `test_no_key_file_matches_nothing`. Box: "hands every door call the key… read again on every call", "sends a call without a key it cannot read…", "tells nothing without a key, and tries again later". Each is replaced by a test above.
- *The name rule at the file doors.* `hardening.ts` now owns one rule, `isDoorKeyName`. The read rule uses it as before, and it is kept: the read doors (`readFileText`, `readFileDataUrl`, `readFileDataUrlForAttach`, `readPluginSource`, `pluginFiles:op`) all go through it. `fs-ipc.ts` applies it, each place marked `JOYBOT:`: to `hermes:fs:rename` (the source and the new name), `hermes:fs:writeText` and `hermes:fs:trash`. Each checks the name as given and the real path, which catches a link and should catch a Windows 8.3 name (not proven on Windows). There is no copy door. One test per door: every spelling is refused, the key file is untouched, and a plain file still works.
- *IPC doors that take a path and are not covered:*
  - **`hermes:terminal:start` / `hermes:terminal:write`: NOT safe.** They start a shell on this computer for the renderer and type what it sends (`terminal-ipc.ts:369,402`). Any script in the renderer can run `type …\.door-key` there, so no file-name rule can close this. The key still protects against a runtime plugin's network calls and an Agent at Low. Against the renderer it protects only as far as the renderer cannot reach the terminal door. This is for the orchestrator and the Owner.
  - `hermes:window:openInTerminal`: opens a visible terminal for the Owner. It reads nothing back to the renderer.
  - `hermes:fs:readDir`, `hermes:watchDirectory`, `hermes:git:scanRepos`, `hermes:fs:gitRoot`: return names and events, never file contents.
  - `hermes:fs:reveal`, `hermes:fs:openDir`, `hermes:openExternal`, `hermes:openPreviewInBrowser`: show a place to the Owner's own eye. Nothing is read back.
  - `hermes:watchPreviewFile`: reports that a file changed, not what it holds (not traced further).
  - `hermes:saveTextFileAs`, `hermes:selectSavePath`, `hermes:saveGatewayFile`: the path comes from a save dialog the Owner confirms. `saveGatewayFile` asks the engine's file route for a path. Whether that route would serve `.door-key` was not checked; the bytes go only to the file the Owner picks.
  - `hermes:saveImageBuffer`, `hermes:savePastedText`, `hermes:saveClipboardImage`, `hermes:saveImageFromUrl`: write only into the app's own composer folders.
  - `hermes:git:*` (including `review:revert` and `worktreeAdd`/`worktreeRemove`): act on files git tracks in a repository. The data folder is not a repository.
  - `hermes:plugin:installDesktop`, `hermes:plugin:removeDesktop`: kept inside the plugins root, with names checked.
- *Checks, this session.* `test_plugin_door.py` + `test_plugin_shelf.py`: `2 failed, 300 passed`; the 2 are the known Windows junction tests. Vitest for box, kit, hardening, fs-ipc and plugin-files-ops: `2 failed, 138 passed`; the 2 are the known `writeSecretFileAtomic`/`tightenSecretFileMode` file-mode tests. Typecheck: exit 0 (with the larger heap). Lint: 0 errors, and no warnings in these files. `just ruff` on the three Python files: passed. The engine diff prints nothing. VERSION is 78 (main 77).
- *Two questions.* Today's problem: a key someone writes into the file no longer opens the door, and a trashed file no longer closes it. Next change: the key has one owner (the add-on's memory), the box has one way to learn it (`createDoorKeys`), and the file name rule has one home (`isDoorKeyName`).

**The re-check's two should-fixes (orchestrator, after review), test-first, each seen failing.**
- *(1) Paused until told.* `Door.paused()` is true until the box has told this process (`_TOLD`, in memory, per data folder). In that window `put` refuses with the "Plugins are paused" sentence. What an earlier process was told stays in the settings table, but is not trusted. Test: a "new process" (`_TOLD` cleared, the stored value "0") answers paused and refuses a put; once told, every `Door` of the process is unpaused. At the route, the list says paused until the box has told. Breaking the rule turns 2 tests red.
- *Found while doing it, and fixed in the box:* the engine outlives the app, so it can start again while the app stays open. The box told paused only at its start, so after an engine restart plugins would have stayed paused until the Owner reopened Joyfillia. Now, when the box replaces a key it held with a new one that works, which means a new engine, it tells paused again (`createDoorKeys(read, renewed)`). It learns the new key at the next door call, and a plugin that answers actions makes one every second. Test: after a restart, a plugin's `actions.take` passes with the new key and the box tells paused with it.
- *(2) The lock.* `ensure_door_key` makes and writes the key under `_KEYS_LOCK`. Test: 8 threads on a fresh folder (barrier start, a slowed `token_hex`) get one key, and the file equals memory. Without the lock it fails; with it, it passed 10 runs out of 10.
- *Missing test added:* a key file of 63 or 65 characters, non-hex, upper case, empty, or with a space is read as no key. It passed at once: the rule was already there, only the test was missing.
- *Tests adjusted, all written in this brief:*
  - The `door` and `key` fixtures now tell paused false first, as the box does at every start.
  - Two route tests that put through the test's own copy of the module tell it first.
  - The box test "keeps the key it learned…" now counts only door calls, since a paused call now follows a new key.
- *Checks, this session:*

  | Check | Result |
  |---|---|
  | `test_plugin_door.py`, `test_plugin_shelf.py` and `test_store.py` | 366 passed, 2 failed (the Windows junction tests) |
  | Box, kit, hardening, fs-ipc and plugin-files-ops tests | 139 passed, 2 failed (the known file-mode tests) |
  | Typecheck | exit 0 |
  | Lint | 0 errors |
  | `just ruff` | passed |
  | Engine check | prints nothing |

- *For phase 4:* the "told" memory belongs to the process that serves the door routes. An Agent's `put` must run in that same process; from what I read, Agents run inside the gateway, which serves those routes. If a later phase calls `put` from another process, that process will always answer paused. That is the safe side, but it would look like a bug.

**Debt.** (1) `kit.icons` answers nothing in a packaged app until the Owner says yes to declaring `@tabler/icons` in `apps/desktop/package.json`; a test shows it returns nothing and never raises. (2) A draft's data left by a crash stays until that draft box next closes; phase 6 should drop it when one opens.

**Surprising.** Phase 1's test listed `/kit/joyfillia.js` as refused, as a placeholder. Node 26 and pnpm 12.15.0 were fetched into `/tmp` for the install (16 s). In Electron a standard scheme turns `\` into `/`, so `/kit\joyfillia.js` may serve the kit itself there. That is harmless, but only the Node test shows it refused.

## Verification

(The orchestrator writes this.)