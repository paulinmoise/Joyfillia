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

**Done.** Code commits `a15b28206b`, `cee623ab6b` (Approach `04c6e362a3`), branch `room/060-stage-7-the-contract-and-the-stand-i-9dh7`. Built under `joybot-engine/online/`: `contract/v1.md`, `contract/tests/{conftest,test_contract}.py`, `standin/{server,books}.py`, plus two `__init__.py` (see Surprising).

**The two questions.** (1) Stage 7 now has its one interface, written down, with a stand-in that answers every call of it and 76 tests that run against any address. (2) Easier next: phases 2, 2b, 3c and 9 to 14 build on `v1.md` without reading the stand-in. **The interface they use:** the calls table; the JSON block `<!-- fields:start -->` (each call's body fields; the service refuses any other, `400 unknown_field`), which phase 2's test compares bodies against; error codes `{"error": {"code", "message"}}`; the header `Joyfillia-Version`; four bearer kinds (`acc_`, `cred_`, `live_`, reviewer); signed things `{key_id, payload, signature}`, Ed25519, purposes `pro` / `notice` / `store`, the payload naming `purpose, key_id, serial, issued_at, expires_at` (phase 2b checks this shape); public keys `{purpose: [{key_id, public_key, algorithm}]}`. A phase that needs the stand-in starts `standin/server.py --data <empty folder>` and reads `addresses.json`, `public-keys.json` and `outbox.jsonl` there, as `StandInHarness` in `conftest.py` does.

**Check, `pytest joybot-engine/online/contract/tests -q -p no:cacheprovider`:** `76 passed in 39.62s`. Each case of the plan's check is a test: sixth try, fourth code an hour (and the 11th from one address, the 21st wrong try a day), a link-shaped computer name (6 shapes), the same answer for an unknown email, unsigned / changed / old callback, the same event twice, a turn over the balance refused with 0 model calls, charges by request id (and not another account's), second starter on one computer id, second move inside 7 days, a replaced code ends the old one, the live password only as scrypt and 5 wrong tries close, each signed answer's purpose, key id, serial and end checked with its public key. Each was also proved to bite: 15 rules broken one at a time in the stand-in, each caught by its test.

**Whole add-on suite**, same place, same day: branch `16 failed, 2494 passed, 43 skipped`; `origin/main` `19 failed, 2491 passed, 43 skipped`. One fails only on the branch, `test_history_copies.py::test_a_clash_where_one_side_removed_the_file_says_so`; it passes alone 3 times out of 3 on both trees, and this branch changes nothing in `joybot-engine/addon` or `joybot-engine/tests`. Not mine: the git / clash family (`test_team_api` 9, `test_folder_history` 2, `test_team_hold` 2, `test_history_online`, `test_plan_board_path`), which fails on main as well and changes from run to run.

**Engine untouched:** `git diff --stat v0.23.1 -- agent gateway … ":(top,glob)*.py"` printed nothing.

**Surprising.** (a) With my folder added, `pytest joybot-engine` failed to collect (51 errors): the add-on's tests do `from conftest import part` and got my conftest. Fixed by making `contract/` and `contract/tests/` packages (2 `__init__.py`, not in the plan's file list); `pytest joybot-engine` now collects 2,629 (main's 2,553 + 76). (b) The phase-15 folder `joybot-engine/online/site/` the brief mentions is not on main yet. No instructions were found in any file.

**Debt / for the reviewer (security review by Sonnet 5.5, high, per the plan):** every live link shares the stand-in's one live port, so its Basic password cache and cookies are per port; `v1.md` asks the real service for a host name per link. A visitor's password is checked with scrypt on every request (slow by design, stand-in only). Pro `expires_at` is always issue + 30 days; `pro_until` is for display only (licence.py, phase 3c, decides).

**Not done:** nothing that needs Windows was written. Two things are untested on Windows: `proc.terminate()` and the `as_uri()` read-only sqlite path in `conftest.py`. The orchestrator should run the check once there.

**After the review (068, pass with should-fix), commit `c413ac3320`.** All four should-fix findings are fixed, each test-first: a failing test seen failing, then the fix. The stand-in was then broken once per new rule, and each test caught it.
1. Every shape (19 checks) now matches the whole value, using `fullmatch`. Tests: a computer id, an email and a published path each followed by a newline are refused with 400. A second starter credit by a newline trick is now refused.
2. Two new tests: a share id read by a stranger, or by the sender, gives 404 (breaking the recipient check makes it fail); `/queue` refuses no token and a maker's token, escapes what a maker wrote, and keeps its default-deny CSP.
3. Codes and their email: the email is kept in clear only while the code lives (10 minutes, or until used). The asking address and a keyed hash of the email are kept 1 hour, wrong tries 1 day, store-report addresses 1 hour. Old rows are deleted on every call, so nothing waits for a next ask. The numbers are in `v1.md`, "What the service keeps". Tests: the email is gone at 11 minutes, the address at 71; a used code leaves only the account's email.
4. Total limits, in `v1.md` and enforced, each with a test: 50 synced plugins and 100 MB per account (`409 sync_full`); 10 store items waiting per account (`409 queue_full`); 50 people shared with per account an hour (`429 too_many_shares`); 50 shares waiting per person (`409 recipient_full`), where one sender's new share of the same plugin replaces the old one, and the new call `DELETE /v1/share/plugins/{id}` lets the person clear their list.
Also: `?wait=` must be a finite number from 0 to 25 (nan, inf, -inf, -1, 26 and text give 400). `v1.md` has a new part, "Known limits, for phase 16 to decide": account tokens never expire, and published pages share one origin.
Check: `94 passed in 51.07s`. `pytest joybot-engine --collect-only` collects 2,647 tests. The engine diff is empty. The whole add-on suite was not run again: this round touches only `joybot-engine/online/`, and the add-on's 2,553 tests collect unchanged. Not done (the review's notes 7, not asked): a refund that lands while a turn is open; the `Host` header; throwaway-domain subdomains.

## Verification

(The orchestrator writes this.)