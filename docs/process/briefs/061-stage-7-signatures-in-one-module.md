# 061: signatures, in one module (stage 7, phase 2b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Every signature check of the app
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2b, "Signatures, in one module"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). It uses the cryptography library already installed with the engine (Apache-2.0; the ledger of 23 November 2026 records that this is not a new dependency). No key that will ever be used for real is made, written or committed: tests make their own throwaway keys in memory.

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

- The phase's "Check", its test part: the signing test file the phase names, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner module, files and check are kept. It is silent on three names other phases share; they are fixed here, in `signing.py`'s docstring, and nowhere else:

- **The signed thing** is one line of text: `<key id>.<payload>.<signature>`. The payload is UTF-8 JSON `{"purpose", "key", "serial", "ends", "body"}` in base64url without padding; the signature is Ed25519 over the payload's bytes, base64url without padding. Both base64 parts must be canonical, so every byte of the line counts. Purposes: `pro`, `notice`, `store`. `ends` is ISO 8601 with a zone. The stand-in (phase 1) and tests make it with `signing.sign()`; the add-on never holds a private key.
- **The keys handed by the app** (phase 2's environment): `JOYFILLIA_PUBLIC_KEYS`, JSON `{"pro": [{"id": "...", "key": "<base64url of the 32-byte public key>"}, ...], "notice": [...], "store": [...]}`. A list per purpose holds the current key and, before a rotation, the next. Any unreadable value, a key id twice in a purpose, or one public key under two purposes, refuses everything. Until `online.py` lands, `signing.py` reads the variable itself and refuses it when the data folder's `.env` names it (the same rule `online.py` will own; then `signing.py` takes the values from it).
- **The store** gets one step, the table `signed_serials (purpose, serial, seen_at)`. Equal serial passes (the same token read again); lower is refused; the highest is raised only by a thing that passed every other check, in one transaction.

Interface for 3c, 13, 14a: `signing.check(store, purpose, text, *, keys=None, now=None) -> Signed(purpose, key, serial, ends, body)`, or `signing.Refused` with `.reason` and a sentence.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)