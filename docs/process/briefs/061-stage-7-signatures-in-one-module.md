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

- **Commits:** `18c8954fb3` (signing.py, its tests, the store's step, VERSION 67); `bfd79295ed` (send-back 1: short test ids; a sturdier forgery).
- **Today's problem:** solved. `signing.check(store, purpose, text, *, keys=None, home=None, now=None)` returns `Signed(purpose, key, serial, ends, body)` or raises `Refused` (`.reason`: keys, env, form, purpose, key, signature, ended, serial; one sentence, never the thing or a key).
- **The next change:** easier. 3c, 13 and 14a call `check()` with `PRO`, `NOTICE` or `STORE`; the format and `JOYFILLIA_PUBLIC_KEYS` are in the module's docstring; `signing.sign()` and `public_key_text()` let the stand-in (phase 1) and tests make signed things in the one format. Phase 1 must sign with `sign()`'s format, and phase 2's `backend-env.ts` must hand `JOYFILLIA_PUBLIC_KEYS` as written; the orchestrator holds both to it.
- **Check, `test_signing.py`:** `47 passed in 1.18s`, 40 runs in a row. Cases: every one-byte edit of the line refused, a payload edited and encoded again refused; a Pro token as a notice refused; an old serial after a newer one refused (kept in the store, across reopening, per purpose, not raised by a refused thing); an expired one refused; the next key passes once shipped, not before, and the old one is refused once retired; unreadable keys, one key under two purposes, keys named in `.env` refuse everything. Removing any one guard fails at least one test (7 guards tried).
- **Whole suite, Linux:** branch `15 failed, 2542 passed, 43 skipped`; `origin/main` (c503f54e76) `19 failed, 2491 passed, 43 skipped`. All 15 are git clash/history and path tests; the two that failed only on the branch fail on main too when re-run (4 to 6 of 7 each run, both trees). None is mine.
- **Engine untouched:** `git diff --stat v0.23.1 -- agent gateway ...` printed nothing.
- **Send-back 1:** the 300,000-character parameter became a test id longer than Windows allows; now ids are short names, same values. A flake found then: the "forged" signature replaced its last two characters with `AA`, unchanged about 1 time in 32; now one middle character is always changed, and the test asks for `signature` exactly.
- **Not done:** nothing needs Windows beyond the orchestrator's run of `test_signing.py`. No TypeScript in this phase.
- **Debt:** until `online.py` lands, `signing.py` makes the `.env` refusal itself (both the launch and the active data folder). Owner: phase 2; then `signing.py` takes the handed values from `online.py`.
- **Surprising:** the engine loads more than the data folder's `.env` into the environment (`.op.env`, external secret sources, a project `.env` next to the install, `hermes_cli/env_loader.py:652-720`). Any of them could set `JOYFILLIA_PUBLIC_KEYS`; only `.env` is refused, as the design says. For phase 2 and the security review. The skills `tdd` and `agent-skills:security-and-hardening` were not in this session's list; worked test-first without them.

**After the review (069)**

- **Finding 1, fixed.** The `.env` refusal now reads the file with the engine's own reader, `hermes_cli.env_loader._dotenv_assignments` (`env_loader.py:454-481`: BOM stripped, UTF-16 rewritten, NULs dropped, its dotenv parser at `:350-364`), imported without editing the engine. A name counts in upper case on every system (Windows has one variable for every case, `:159-164`; elsewhere it refuses a little more). Anything unreadable or unparsable, or that reader missing, refuses everything. New tests: BOM, single-quoted, lower-case, tabs, `export` with a tab, UTF-16, an unreadable `.env`, and an ordinary BOM `.env` that refuses nothing. Before the fix, 4 of the 6 forms passed the check (seen failing); the folding and fail-closed lines each fail a test when removed.
- **Written in `signing.py`'s header for 2, 3c, 13 and 14a:** any exception from `check()` means not trusted; one serial high-water mark per purpose, so the service signs when it serves, and `check()` raises the mark before the caller's own checks; expiry reads this computer's clock (a limit, for phase 16); the other loader layers that can set the variable (a `.env` beside the install, external secret sources, the managed `.env`; `.op.env` only fills), with phase 2 to check the variable's source.
- **Check:** `test_signing.py` `55 passed in 1.60s`. Whole suite, Linux: `22 failed, 2543 passed, 43 skipped`, all in the same six git, junction and path files as `origin/main`'s failures; `test_team_api.py` alone gave 11 and 8 failures here, 9 and 7 on `origin/main` (cb6685177d), so it flakes on both. Engine diff against `v0.23.1`: empty. VERSION 68 (`origin/main` is at 67).
- **New coupling:** `_dotenv_assignments` is a private function of the engine. If an engine update renames it, every signed thing is refused (fail closed) and `test_signing.py` fails. It belongs in foundations' "Engine functions that are not promised to stay" (the orchestrator's file).
- **For Windows:** the `bom` and `lower-case` cases, plus a real BOM `.env` written by Notepad or PowerShell 5.1.

## Verification

(The orchestrator writes this.)