# 078: the add-on's one client of the online service (stage 7, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Everything the app says to the online service passes here
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2, "The add-on's one client"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 1 (the contract `joybot-engine/online/contract/v1.md` and the stand-in) and phase 2b (`signing.py`) are on `main`: build against them, start the stand-in in your tests the way the contract's own tests do, and read `signing.py`'s header (any exception from `check()` means not trusted; check where the public keys came from).

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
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

- The phase's "Check", each line a test, in `joybot-engine/tests/test_online.py`; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase holds: owner `online.py`, its files, its check. Only where it is silent:

- **The names, fixed here** (the plan has no "names fixed now" section). The app hands `JOYFILLIA_RELEASE` (`1` or `0`), `JOYFILLIA_SERVICE_URL`, `JOYFILLIA_PUBLIC_KEYS` (exactly `signing.py`'s shape), and a fourth, `JOYFILLIA_APP_VERSION`: the contract makes every call carry the app's version, which the add-on cannot know (its own `VERSION` is not the app's). Same rule as the three. Departure, small: four values, not three.
- **The address rule.** Release: only an `https` address that is not this computer's (a release never reaches the stand-in). Non-release: only `http(s)://127.0.0.1` or `[::1]`, any port. Never a user, query or fragment. A flag that is not `1` or `0`, or missing, is unreadable: every call refuses.
- **Where the values came from.** Refused (every call, with the sentence) when the data folder's `.env` (launch and active folder, read by the engine's own reader as `signing.py` does) names any of the four, and also when the engine's loader says a dotenv layer or an external secret source set one (`launch_dotenv_keys`, `managed_dotenv_keys`, `source_supplied_names`), as 069's note 5 asks. Anything that cannot be read counts as naming them.
- **The calls.** One function per contract call the add-on makes (not the models endpoint, the payment callback, `replace-code` or the queue). `online.py` keeps its own copy of the contract's fields block; a test holds it equal to `v1.md`, and a body is checked against it before anything is sent. Path parts are checked against a strict shape, so no `/` or `..` reaches the path. `http.client`, a time limit on every call, no redirects followed, the answer read up to a cap. A service that does not answer, or answers what cannot be read, ends in the add-on's own sentence; an error code becomes `online.Problem(code, sentence, extra)`.
- **This computer's id**: made once with `secrets`, kept in the store's existing `settings` table (no schema step), handed to the calls that need it.
- **Doors under `/online/`**: one now, `GET /online` (ready or off, the sentence, whether it is the test service on this computer). Phases 9 to 14 add theirs.
- **The app**: `backend-env.ts` hands the four from a `joyfillia` block of the install stamp (`release`, `serviceUrl`, `publicKeys`, `version`), under a `JOYBOT:` marker; no stamp hands `JOYFILLIA_RELEASE=0` only; a stamp whose block cannot be read hands release with no address, so the add-on goes offline. Writing that block into the stamp is phase 17's (`write-build-stamp.mjs` is not in my files).
- **Not touched:** `signing.py` still makes its own `.env` check (its file is 2b's, not in this phase's list); recorded as debt for the orchestrator.
- **Order of slices:** fields table vs contract; address and flag; the source refusal; transport and sentences against the stand-in; every call's body caught and compared; key and Memory in no request; the door; `backend-env.ts`.

## Report

- **Built** (commit `02279d99cc`, approach `f6e26f5195`): `online.py` (owner), `test_online.py` (88 tests), the door `GET /online` in `plugin_api.py` (one block, marked phase 2), `VERSION` 69, `backend-env.ts` (`JOYBOT:` marked) and 6 new vitest cases. No existing test changed; no dependency; nothing in `store.py`.
- **The interface for 3c, 9 to 14:** `online.Client()` has one method per contract call the add-on makes (`CALLS`, 37), named for the call (`code`, `sign_in`, `pro_activate`, `links_publish`, `live_next`, `sync_put`, `notices`…). Each returns the service's JSON dict, or raises `online.Problem` (`.code`, `.status`, `.extra`; `str()` is the add-on's own sentence). Codes of its own: `env`, `release`, `version`, `address`, `not_in_contract`, `too_large`, `unreachable`, `unreadable`. Also `computer_id(store)`, `handed()` (with `.keys_text` for `signing.py`), `state()`. Env names fixed here: `JOYFILLIA_RELEASE`, `JOYFILLIA_SERVICE_URL`, `JOYFILLIA_PUBLIC_KEYS`, `JOYFILLIA_APP_VERSION`. All of it is in the module's header.
- **Check, each line a test:** every request body caught on the way out and compared with `v1.md`'s fields block, for all 37 calls against the stand-in; `FIELDS` held equal to the contract; a made-up key (in `.env` and the store) and a Memory appear in no request and nothing the stand-in keeps; a loopback override refused in release; a non-loopback address refused in a test build (12 forms); `.env` naming the address makes all 37 calls refuse with the sentence, with nothing sent (also BOM, export, quoted, tab, lower-case, UTF-16, unreadable, and the engine loader's other layers); no answer, a closed port, a hang-up, or an answer that can't be read each end in the add-on's sentence. Mutations of each rule were seen failing tests.
- `pytest joybot-engine/tests/test_online.py`: `88 passed in 20.66s`. Contract tests: `94 passed`. vitest `electron/backend-env.test.ts`: `Tests 21 passed (21)`; with the spread removed, 2 fail. `pnpm run typecheck`: exit 0 (it needed `NODE_OPTIONS=--max-old-space-size=12288` here; at the default, node aborts). eslint and the commit hooks (ruff, desktop lint) pass.
- **Whole add-on suite:** branch `17 failed, 3149 passed, 49 skipped`; `origin/main` in the same place `17 failed, 3061 passed, 49 skipped`. The 5 names that differ are all in `test_history_copies`, `test_history_online` and `test_team_api`. On `origin/main`, 1 to 3 of those same 5 failed in each of three runs. None are mine.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"`: prints nothing.
- **Departures (in Approach):** a fourth value, the app's version, because the contract makes every call carry it. The source check covers the loader's other layers, not only `.env`, as 069's note 5 asked.
- **Two questions:** it solves today's problem (the one client exists and refuses what it cannot read). It makes the next change easier: phases call `Client` methods and never build a request.
- **Debt:** `signing.py` still runs its own `.env`-only check and reads `JOYFILLIA_PUBLIC_KEYS` itself. It should take `online.handed().keys_text`. Owner: whoever next holds `signing.py` (3c). The stamp's `joyfillia` block (`release`, `serviceUrl`, `publicKeys`, `version`) has no writer yet. Owner: phase 17 (`write-build-stamp.mjs`).
- **Surprising:** (1) `signing.py`'s signed form (`key.payload.sig`, base64url; keys `{id, key}`) is not the contract's or the stand-in's (`{key_id, payload, signature}`, base64; keys `{key_id, public_key, algorithm}`). So 3c, 13 and 14a cannot check a stand-in token as things stand; the orchestrator must pick one. (2) The plan has no "names and layouts fixed now" section. (3) The skills `tdd` and `security-and-hardening` were not in this session's list; I worked test-first without them. (4) pnpm and node come from `scripts/run-in-hermes-env`, not the machine's own.
- **Send-back 1 (brief 089).** Each new test was seen failing first (34 Python, 7 vitest); then each rule was broken on purpose and seen caught. (1) One deadline per call: a watchdog cuts the socket and reads are in pieces, checked against it. Drips in the headers and in the body each end at the limit; a test counts what the service had sent when the call gave up. Caps: 256 KB for a call that returns no package, 40 MB for the four that do (store package, synced plugin, shared plugin, live `next`), 16 KB for any error. (2) `Problem.extra` keeps only `computers` (at most 2 `{name ≤ 40, last_seen int}`), `next_move_at` (int) and `fields` (at most 20 names), and only for their own codes. (3) Only a missing stamp means non-release. A stamp with no block is offline. The app always writes all four values; unstamped, it copies the developer's own values from its own environment, which is how a run from source reaches the stand-in. (4) `main.ts`: `resolveHermesBackend` is now a one-line wrapper (`withJoyfilliaOnlineEnv`) over the renamed `resolveHermesBackendPath`, so the launcher path, the bootstrap path and every other start get the four values written last (`JOYBOT:` marked). Tests cover each path's shape, plus a source test that only the wrapper calls the paths. (5) A certificate that fails ends in `certificate`, with its own sentence. The address the socket really connected to is checked before the TLS hello: a release refuses anything that isn't a global address, a test copy anything that isn't loopback. A resolver stub mapping the service's name to 127.0.0.1 is refused, and the listener received 0 bytes. An empty version in a test copy now reads as `0.0.0-dev`.
- Send-back 1 checks: `test_online.py` `121 passed`; vitest `backend-env` and `backend-spawn-env` `27 passed`; the 27 electron test files that read `main.ts`: 413 passed, 1 failed (`portal-session-live`: its Electron fixture under xvfb fails here with my changes stashed too); `pnpm run typecheck` exit 0 (bigger heap); eslint and ruff clean. Whole add-on suite: `16 failed, 3183 passed, 49 skipped` against main's 17 failed. The 3 names that differ are in `test_history_copies`, `test_history_online` and `test_team_api`, and each flips on `origin/main` too (the new one: 1 of 3 runs failed on main).
- **Send-back 1, the stamp's block (orchestrator, after 089).** 074's head (`c4753939eb`) has `joyfilliaReleaseFromStamp` but no `serviceUrl` or `publicKeys` yet, so I did **not** merge it; `backend-env.ts` is written against the reader's type. `JoyfilliaOnlineRelease {release, serviceUrl, publicKeys}` is that reader's shape once it has those fields. `joyfilliaOnlineReleaseFromStamp` reads nothing of the block: no stamp is non-release; any stamp, with or without a block, is a release with nothing (offline). **At the merge with 074:** its body becomes a call to `joyfilliaReleaseFromStamp`, and its test's last case changes to a stamped non-release build. The app's version now comes from the app itself (`setJoyfilliaAppVersion(app.getVersion())` in `main.ts`, marked, before any start); the environment's value is never handed on. Checks: vitest `backend-env` 26 passed, 10 new cases seen failing first; the 27 electron files that read `main.ts`: 413 passed, 1 failed (`portal-session-live`, as before); typecheck exit 0; eslint clean. The add-on side did not change.
- **Merged 074** (`79e4c25f39`, no conflict; `main.ts` keeps both sides). `joyfilliaOnlineReleaseFromStamp` is now a call to `joyfilliaReleaseFromStamp`, and `JoyfilliaOnlineRelease` is a `Pick` of its type. Its test's last case is now a stamped trial build: its own loopback address and its keys. vitest `backend-env`, `backend-spawn-env`, `feed-config` and `joyfillia-wiring`: 41 passed. Electron files that read `main.ts`: 415 passed, 1 failed (`portal-session-live`, as before). Typecheck exit 0; eslint clean.
- **The Windows flake (orchestrator, 24 November).** Cause, measured here: `http.client` sends a request's headers and body in two `send()` calls. The stub `_one_answer` answered after one `recv`, so for `pro_activate` (the only call answered by a stub that has a body) the body sometimes came after that `recv` (1 run in 20 on Linux, more under load). Closing with it unread sends a reset: on Linux the client still read the queued answer, then got `ConnectionResetError`. On Windows a reset discards what the client has not read yet (documented Winsock behaviour, not run here), hence `unreachable`. Fix, test-first: the stub reads the request to its `Content-Length`, answers, half-closes, and closes only after the client has; a new test, which failed on the old stub, checks that nothing is answered before the body arrives and that the end is clean. `test_online.py` 122 passed, 5 runs. `online.py` unchanged, on purpose: `http.client` stops reading at a complete answer (`read1` closes at `Content-Length` or the last chunk), so a later reset is never seen; a reset is seen only when the answer was not read whole, and taking that as the answer would accept a cut one. Note for 088 and phase 16: the stand-in refuses `411` and `413` before reading the body, which is the same close-with-unread case for a client.
- **Not done:** no Windows-only test. On Windows also: a spawn through `HERMES_DESKTOP_HERMES` with a lower-case `joyfillia_*` variable in the parent environment (the app writes upper case; Windows keeps one variable per name). On Windows the orchestrator runs `test_online.py`, the vitest file and the `.env` forms (lower-case names are one variable there).

## Verification

(The orchestrator writes this.)