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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)