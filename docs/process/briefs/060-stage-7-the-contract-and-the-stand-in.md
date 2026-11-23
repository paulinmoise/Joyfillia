# 060: the contract with the online service, and the stand-in (stage 7, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The one interface to the online service
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 1, "The contract, and the stand-in", as corrected after the second reading** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Until the Owner's yes to new top folders, `joyfillia-online/` is built as `joybot-engine/online/` (the plan's header says so; `joybot-engine/online/site/` already exists from phase 15).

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

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests the way brief 057 proved (52 seconds, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import sys;print(sys.executable)"`, then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. The whole add-on suite takes about three minutes there: run it before you report, and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail on Linux on main too; say which failures are yours, which are not).
- What only Windows can prove (paths, junctions, short names, labels, a program at Low): write the test, let it skip off Windows with a reason, and list every such test under "Not done" so the orchestrator runs it on Windows. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build the add-on part only, and say under "Not done" exactly what is left, unless `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes: then build it all.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part: the contract tests the phase names, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner modules, files and check unchanged (built under `joybot-engine/online/`). Where the plan is silent:

1. **Signatures.** The stand-in signs with Ed25519 through the cryptography library already installed with the engine (ledger, 23 November 2026, no yes needed); everything else is the standard library. The signed shape (`{key_id, payload, signature}`, payload naming `purpose`, `key_id`, `serial`, `issued_at`, `expires_at`) and the purposes `pro`, `notice`, `store` are fixed in `v1.md`, for phase 2b to check.
2. **Three addresses.** The stand-in listens on three loopback ports: the service, published copies, live visitors (design choice 9: a page never shares the service's address).
3. **Calls the table implies but does not name**, added to the contract: `POST /v1/pro/replace-code` (a renewed code ends the old one), `POST /v1/credits/starter`, `GET /v1/share/plugins[/{id}]` (the receiving side), `POST /v1/payments/callback`, the reviewer's queue (`/v1/queue…`, `/queue`), and the broker's stand-in sign-in page. The models endpoint is `POST /v1/models/chat/completions`, the shape the engine already speaks to a provider.
4. **Stricter, not looser:** a computer name with the shape of a web address (`evil.example`) is also left out of the email, since mail programs turn it into a link; a body field the contract does not list is refused, and `v1.md` carries the field list as a JSON block the add-on's tests can read.
5. **A third computer asks first:** `409 two_computers` with the two names, then `move: true` moves Pro.
6. **Against any address:** each test starts a fresh stand-in in a subprocess; another copy is reached with `JOYFILLIA_CONTRACT_URL` plus a harness file for what only a test may do (outbox, clock, keys, signed callbacks, stored data).

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)