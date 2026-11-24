# 167: Sales, and makers' earnings (stage 8, phase 7)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Money: what a maker is owed and when it is paid
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 7. Sales, and makers' earnings** of `docs/plan/stage-8-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-8-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Stage 7's phase 1 (the contract and the stand-in, brief 060) is on `main`: read `joyfillia-online/contract/` and `joyfillia-online/standin/` first and build version 2 beside version 1 without changing what version 1 promises. The stand-in records and pays in tests only: no real payment, no payment company, no real address, no dependency. If `docs/engineering/stage-8-ground.md` does not exist, the plan and the design are your ground.

The two questions. Today's problem: this part of stage 8 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-8-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-8-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-8-ground.md`: where things are today, with line numbers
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
- Never commit with the hook off, a docs commit included. In the cloud the hook's tools come from `scripts/run-in-hermes-env`; if the hook cannot find its linter, put the test environment's ruff on PATH and commit again.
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

- The phase's "Check": `pytest joyfillia-online/contract/tests -q`, each line that refuses or holds money back a test that fails when the rule is removed; version 1's tests untouched and green; show the last lines.
- `python -m ruff check` on what you wrote, with the repository's settings. No add-on file changes, so `VERSION` stays.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner module `joybot-engine/online/contract/` and `standin/` (the plan's `joyfillia-online/`, per stage 7's folder rule); files `contract/v2.md`, `contract/tests/test_contract_v2.py`, `standin/books.py`; its check. Where the plan is silent:

- **The rules live in `books.py`, and the v2 tests call it directly.** The plan names `books.py` but not `server.py` or `conftest.py`, so the stand-in records sales, refunds, earnings, payouts and payout-detail codes in its own database (`books.setup`, which `server.py` already runs), and no `/v2/` route is answered yet. `v2.md` writes the calls (`/v2/...`, their fields, their errors) so the routes and an over-the-wire harness come next in one small brief that touches `server.py` and `conftest.py` (the orchestrator's call; not taken here, it would depart from the plan's files).
- **Version 1 is not touched**: new tables only, v1's functions unchanged; v1.md, server.py, conftest.py, test_contract.py unchanged.
- **Not invented:** the maker's share (terms for makers, Needs the Owner 6) is passed in by the caller with each sale, never a constant; payout details are only the payment company's reference for the maker (no bank number, no address). A deleted maker's held earnings: written as a known limit for phase 8.
- **Fail closed:** every value is checked for type and shape (a bool is not a whole number, ids by one pattern, cents bounded); an unknown sale, a second refund, an unconfirmed detail change, a stale or locked code all refuse or change nothing.
- Slices, each test-first: a sale counted once; a refund inside 30 days never paid; payout only after the period, once, only to confirmed details, debts from a later chargeback carried; payout details changed only with a code (10 minutes, one use, 5 tries, 3 an hour, one maker's code never another's); the numbers in `v2.md` read back against `books.py`.

## Report

**Commits:** `ea628b67b5` approach; `0ef2f62239` books, v2.md, books tests; `9b108a655e` `/v2/` served (the orchestrator's yes); `6f463f7b5b` send-back 1 (review 175); merges of `origin/main`. Files: `contract/v2.md`, `contract/tests/test_contract_v2.py` (80 tests), `contract/tests/conftest.py` (adds `hold()` and `run_payouts()`), `standin/books.py`, `standin/server.py` (one "Version 2" block; v1's signature check moved into a helper; the version header checked on `/v2/`; `clock.json` may hold `at`). No add-on file: `VERSION` stays. v1.md and test_contract.py untouched.

**Today's problem:** solved. A sale is counted once. A refund inside 30 days means it is never paid. A payout takes only sales 30 days old or more, each once, only to confirmed details, less what a later chargeback took back. Payout details change only with an 8-digit code: 10 minutes, one use, locked after 5 wrong tries, 3 an hour, kept as a keyed hash. A maker reads and changes only its own; no answer carries `account_ref`; no route pays; payouts happen only in the test harness.

**Send-back 1:**
1. Deleting the account calls the new `books.forget_maker`, which deletes `payout_details`, the waiting codes and the asks. Tested through `/v1/account/delete` (the reference is gone from the database, and a payout run afterwards pays only the other maker). **The deleted maker's sales stay in the books, unpaid**; past payouts keep the reference they were paid to, as the record. Both are the Owner's to decide (v2.md "Known limits"). v1.md and `site/privacy.html` still say everything is deleted: they are other phases' files, so not changed.
2. New test, books and served: a new sale after a payout does not pay the old sale again. With `_ready_sales`'s `payout_id IS NULL` removed, 3 tests fail. Removing the maker-list filter in `run_payouts`, or the `AND payout_id IS NULL` on its UPDATE, fails nothing: the first only narrows the loop, the second guards again inside the same transaction. The rule lives in `_ready_sales` alone.
3. Served, with the clock held (`hold()`): code expiry (`410` at 600 s, `200` at 599 s), one use, 3 asks an hour, the debt after a chargeback, a sale and a refund sent twice, a new sale after a payout. Two concurrent tests: one sale sent 8 times at once is counted once; the right code sent 8 times at once gives one `200` and seven `404`, and one "changed" email. Both start on a barrier and assert counts only, so this computer's speed doesn't matter. To make expiry answer `410` over the wire, pruning now erases a code's hash and details at 10 minutes and the bare request at 1 hour. I changed my own branch's prune test to match; no test from `main` was changed.
4. The emailed code says it changes where Joyfillia pays you, and names no payout detail. A sale of a `free` item (or any price kind not known) is `409 not_for_sale`. v2.md: amounts are whole US cents, one currency.
**Rule removed, test fails:** forget_maker, the paid clause, pruning the request too early, a free item sold, the email's words, the clock not held, the hourly limit, a code reused; the earlier 13 books and 12 server rules.

**Interface for phase 8:** the books functions (`record_sale`, `record_sale_refund`, `earnings`, `run_payouts`, `payouts_of`, `ask/confirm_payout_details`, `prune_payout_codes`, `forget_maker`; `Refused.keep` = commit before answering) and the 5 `/v2/` calls; a staging harness gives `hold()` and `run_payouts()`. **Next change:** easier: one owner module, numbers read back against v2.md, the share from the terms.

**Done when** (on `6f463f7b5b`):
- `pytest joybot-engine/online/contract/tests -q`: `174 passed in 21.86s` (v1's 94 unchanged). Add-on tests that start the stand-in (11 files): `1141 passed, 48 skipped`.
- `python -m ruff check joybot-engine`: `All checks passed!`. Engine `git diff --stat v0.23.1 …`: nothing.
- Whole add-on suite (before send-back 1): 17 failed against main's 18; the extra ones are git merge tests that also fail alone on `origin/main`.

**For Windows (orchestrator):** the contract tests as a whole, especially the 8-thread races and `run_payouts` taking `BEGIN IMMEDIATE` on the stand-in's database file while the stand-in holds it open.
**Surprising:** the first docs commit went in before the hook was installed in the cloud copy; every later commit ran it.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the tenth wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,968 passed; the whole add-on suite 6,332 passed and 2 failed, both in brief 168's new `test_system.py` and both faults of joining (the Vault's file was not on the seam test's list; a Mac path through the store cannot keep its form on Windows): fixed in the test file, run again, 64 passed and 5 skipped; platform tests 42 in 26 as `main` that hour. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform, no key. On `main` as `9baaebc5a04`, add-on 104. Not run: the real app (round 4 is owed).
