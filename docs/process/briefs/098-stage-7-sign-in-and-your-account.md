# 098: Sign in, and Your account (stage 7, phase 9)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A sign-in and its token
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 9, "Sign in, and Your account"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: `online.py` (phase 2; its `Problem.extra` holds only the contract's names), the contract and the stand-in. The Vault (stage 5) is not built: write the small interface you need from it in one place, with a fake that keeps the token in memory for the tests, and say in "Not done" exactly what must be joined when the Vault lands; the token is never written to the store, a log, a file in the data folder or the plugin's own storage meanwhile. The drawing is the stage's D1 (`design/screens/JF-26-*.png`; find it by `ls design/screens`).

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

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part: `pytest joybot-engine/tests/test_online_account.py` and the plugin's `account/` tests; the token's value is searched for in every log line, error and answer of the tests and is in none; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written; owner modules, files and check unchanged. Where it is silent:

1. **The Vault's interface, in one place: `online.py`.** `AccountVault` (`keep(name, value)`, `take(name)`, `remove(name)`), the names `ACCOUNT_TOKEN` and `ACCOUNT_EMAIL`, and `account_vault()`, the one function that is joined to stage 5's `vault.py` when it lands. Until then `account_vault()` gives `MemoryVault`: the add-on process's memory only, so the sign-in ends when the engine restarts. Nothing goes to the store, a log, a file or the plugin's storage. The tests use a fresh `MemoryVault` each.
2. **The account's rules in `online.py`, class `Account(client, vault, store)`**: `ask_code`, `sign_in`, `status`, `sign_out(everywhere)`, `ask_delete_code`, `delete`, and `call(work)`, which hands the token to a `Client` call and forgets it when the service says `signed_out`. Phases 10, 12 and 14b use `call`; no door ever returns the token. Anything that cannot be read (an email, a code that is not 8 digits, a token not `acc_…` in the token's shape, an answer without the email) is refused and nothing is kept. A plain sign out removes the token here even when the service cannot be told; sign out everywhere and delete keep it until the service said done.
3. **Doors** under `/online/account` in `plugin_api.py`, in the phase 2 block under a "phase 9" comment (the plan's shared-file note names phase 9 for `plugin_api.py` and `VERSION`). `VERSION` 76.
4. **The page.** `account/Account.tsx` draws D1's Account card, the foot "Delete my account" and the banner "Test service on this computer"; cards 2 to 5 (Pro, Credits, Links, plugins) are phases 3c, 12, 10 and 14b, which add them to this page. `account/api.ts` holds its calls. The route `/account` in `plugin.tsx`. The Owner's picture in `shell/Sidebar.tsx` and the title in `shell/Bar.tsx` are not this phase's files: left under "Not done".

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)