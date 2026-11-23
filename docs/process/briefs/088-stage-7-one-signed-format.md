# 088: one signed format for the contract, the stand-in and the add-on (stage 7)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What the app trusts as signed by the service
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phases 1, 2 and 2b where they meet: the signed things (a Pro token, a notice, a store package)** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Brief 078 found that `signing.py` (phase 2b, on `main`, reviewed) checks a different signed format and key shape from the one the contract `joybot-engine/online/contract/v1.md` and the stand-in issue (phase 1, on `main`), so nothing the stand-in signs can be checked. Your base is 078's branch `origin/room/078-stage-7-the-one-client-builder-opus-pybz` (check it out and merge `origin/main`; VERSION: main's plus two). The ruling (ledger, stage 7 design, choice 25): `signing.py` is the one owner of what a valid signature is: a key per purpose, key ids, serials, end dates, rotation. So the contract and the stand-in change to issue exactly what `signing.py` checks, not the other way round: nothing is released, so the contract costs nothing to change, and `signing.py` passed a security review. First write, in your Approach, the two formats side by side and what moves. Then: (a) `v1.md` describes the one format, field by field; (b) the stand-in signs with test keys made at start-up and hands their public halves the way a release would be handed them; (c) `signing.py` takes the public keys from `online.handed()` and drops its own reading of `.env` (the `.env` rule lives once, in `online.py`); any exception from `check()` still means not trusted; (d) a test goes the whole way for each purpose: the stand-in issues, `online.Client` fetches, `signing.check` accepts; a token of one purpose is refused for another; a changed byte, an ended date, a serial seen before and an unknown key id are each refused. If you find `signing.py` cannot check something the plan's later phases need (3c, 13, 14a), say so in "Not done" rather than widening it.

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

- `pytest joybot-engine/tests/test_signing.py joybot-engine/tests/test_online.py` and the contract's tests: all pass, with the whole-way tests of (d), each seen failing first; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

**The two formats, side by side.** `signing.py` (stays, reviewed) against the contract and stand-in (moves):

| | `signing.py` (the one format) | `v1.md` and the stand-in today |
|---|---|---|
| A signed thing | one line, `<key id>.<payload>.<signature>` | a JSON object `{key_id, payload, signature}` |
| Encoding | base64url, no padding, the one canonical form | base64 with padding |
| Payload | exactly `{purpose, key, serial, ends, body}` | `{purpose, key_id, serial, issued_at, expires_at, …}`, the purpose's fields flat beside them |
| End date | `ends`, ISO 8601 with a zone | `expires_at`, whole seconds |
| Keys handed | `{"pro": [{"id", "key"}], …}`, `key` base64url of the 32 bytes | `{"pro": [{"key_id", "public_key", "algorithm"}], …}`, base64 |

**What moves.** Only the contract and the stand-in. `pro_token`, `notice` and `signed` become the line (a string). `issued_at` and each purpose's fields go into `body`; times in `body` stay whole seconds, the contract's own rule, so only `ends` is ISO 8601 (it is `signing.py`'s). `public-keys.json` is written in exactly the shape of `JOYFILLIA_PUBLIC_KEYS`, so a test hands its text as the app would. The stand-in keeps its own small signer and reader written from `v1.md` (it stands for the service and does not import the add-on); the whole-way tests prove the two agree.

**Where the plan is silent, decided here:**

- **Store packages are signed when served, not at admission.** `signing.py` keeps one high-water serial per purpose and says the service must sign when it serves; a package signed at admission and served later would be refused after a newer one. The stand-in does what `signing.py` requires.
- **The keys from `online.py`.** `online.handed()` refuses when the flag or the address is missing, but a Pro token must be checked with no connection, and with no address handed. So `online.py` gets `handed_keys_text()`: the same source refusal (`.env` and the loader's other layers, any of the four values), then the keys' text or `None`. `handed()` uses it for `keys_text`, so the rule is written once. `signing.handed_keys()` calls it and drops its own `.env` reader. An `online.Problem` with code `env` becomes `Refused("env")` with `signing.py`'s sentence naming the value and where (`online` adds `name` and `where` to that problem's `extra`); anything else that goes wrong is a refusal too. Stricter than today: a `.env` naming any of the four, or another layer of the loader naming one, now refuses everything signed.
- **Existing tests.** `test_signing.py` and `test_online.py` stay as they are. In `test_contract.py`, four places read the old format: the `verify()` helper, the one-byte edit, the 30- and 7-day arithmetic, and the key field's name. They must change to read the line (the ruling's own cost: "the contract's tests are rewritten once more"); what each one claims stays.

**Order of slices (each test seen failing first):** whole-way tests in `test_signing.py` (pro, notice, store; a token for another purpose; a changed byte; an ended date; a serial seen before; an unknown key id) → the stand-in's signer, keys file and store-at-serve → `test_contract.py`'s helpers and `v1.md` → `online.handed_keys_text()` and `signing.py` taking it (a test: another layer naming the keys refuses `check`) → `VERSION` 70.

**The check:** the brief's "Done when", as written.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)