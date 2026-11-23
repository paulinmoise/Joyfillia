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

- **Built** (commit `2e67c0b771`, approach `c0026ebbc4`): in `online.py` (owner), the Vault's interface and `Account`; `test_online_account.py` (69 tests); six doors under `/online/account` in `plugin_api.py` (one block, marked phase 9); `VERSION` 76; plugin `account/Account.tsx`, `account/SignIn.tsx`, `account/api.ts`, `i18n/en/account.ts`, route `/account` in `plugin.tsx`; 18 vitest cases. No existing test changed. No dependency. Nothing written to `store.py`.
- **The interface for 10, 12, 14b (and 3c):** `online.Account(client, vault, store)`: `ask_code(email)`, `sign_in(request_id, code)`, `status()`, `sign_out(everywhere)`, `ask_delete_code()`, `delete(request_id, code)`, and `call(work)`. `work(client, token)` makes one `Client` call as the account; a `signed_out` answer forgets the token. Vault: `AccountVault` (`keep`, `take`, `remove`), names `ACCOUNT_TOKEN` and `ACCOUNT_EMAIL`, `account_vault()`. Doors: `GET /online/account`; `POST /online/account/code`, `/sign-in`, `/sign-out`, `/delete-code`, `/delete`. A refusal is a 422 carrying the add-on's sentence. No door returns the token. The page: later phases add their cards between the Account card and the foot of `Account.tsx`.
- **Check, each line a test (against the stand-in):** a code read from the outbox signs in (also typed with spaces); five wrong codes lock it (the right one then gets `code_locked`, and nothing is kept); sign out removes the token, and the service refuses it after; sign out everywhere ends a second computer's token too; delete uses a fresh code, and a wrong code deletes nothing; signing out everywhere from another computer shows signed out here. Refused before sending: an email, code or request id it cannot read. Kept nothing: a sign-in answer that cannot be read (8 shapes). The computer's name is sent only in the contract's shape. **The token, searched for:** in every answer, error (`str`, `repr`, `extra`), log record at DEBUG level, stdout and stderr, and every file under the test's folder (data folder, store, stand-in): found in none, both through `Account` and through the doors.
- `pytest joybot-engine/tests/test_online_account.py`: `69 passed in 11.89s`. The token and door tests alone: `15 passed, 54 deselected`. vitest `src/plugins/joybot/account`: `Test Files 3 passed (3)`, `Tests 18 passed (18)`. Whole joybot vitest project: `105 passed`, `1335 passed`. `test_online.py` together with mine: `190 passed`. Typecheck exit 0 (it needs `NODE_OPTIONS=--max-old-space-size=5500` here; at Node's default heap it aborts). eslint and the commit hooks (ruff 0.15.22, desktop lint) pass.
- **Whole add-on suite, on the final commit:** `16 failed, 3684 passed, 74 skipped`. `origin/main` in the same place: `17 failed, 3614 passed, 74 skipped`. Every failure is in `test_folder_history`, `test_history_copies`, `test_history_online`, `test_plan_board_path`, `test_plugin_shelf`, `test_team_api` or `test_team_hold` (git, junctions, `cmd`). The names that differ from main's run are all in `test_history_copies` and `test_team_api`. Each of them failed in at least one of my repeat runs on `origin/main`. None are mine.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"`: prints nothing.
- **Two questions:** today's problem is solved: sign in, Your account's Account card, sign out, sign out everywhere and delete work end to end against the stand-in. The next change gets easier: later phases call `Account.call` and never touch the token or the Vault. Joining the Vault changes one function.
- **Rules where the plan was silent (also in Approach):** a plain sign out removes the token here even when the service cannot be told, and says so. Sign out everywhere and delete keep the token until the service answers `{"done": true}`. Any other answer is `unreadable`. A kept token that is not in the `acc_…` shape counts as signed out, and is removed.
- **Debt:** until stage 5, `account_vault()` is `MemoryVault`, so a sign-in ends when the engine restarts. Owner: stage 5's Vault brief. `status()` asks the service each time the page opens, with phase 2's 15-second limit, so a page opened offline waits that long. Owner: this module; revisit with 3c.
- **Surprising:** (1) The stand-in reads a code with `\d{8}`, which in Python also matches non-ASCII digits. Its HMAC check still refuses them, but `[0-9]` would be exact (phase 1's file). (2) `wrong_account` (a delete code sent to another email) had no sentence; I added one in `online.py`. (3) The plan's phase 9 file list leaves out `plugin_api.py` and `VERSION`; its shared-file note names them. (4) The skills `tdd`, `security-and-hardening` and `frontend-ui-engineering` were not in this session's list. I worked test-first without them. The vitest files were written just after their components, not before.
- **Not done:** (1) **Joining the Vault:** when stage 5's `vault.py` lands, `online.account_vault()` returns it. The Vault must give `keep(name, value)`, `take(name)` (the exit for `online.py` the design names) and `remove(name)` for `ACCOUNT_TOKEN` and `ACCOUNT_EMAIL`. Then run `test_online_account.py` with that Vault in place of `MemoryVault`, plus a test that the token is in the Vault's protected file and nowhere else. (2) **Shell files not this phase's:** the Owner's round picture in `shell/Sidebar.tsx` must open `/account`, and `shell/Bar.tsx` needs the title "Your account" with its icon. Until then the page is reached only by its route. The words are in `i18n/en/account.ts`, imported directly; `i18n/index.ts` was not touched. (3) **Real app:** not run (no app or Windows here). The banner "Test service on this computer" and a picture beside D1 (JF-26) are for the real-app round. (4) No Windows-only test.
- **Send back 1 (review 106), commit `e7f271306a`, after merging `origin/main` (`VERSION` stays 76; main is 75).** Every new test was seen failing first, apart from the Windows-only ones (they skip here). (1) `Account.call` forgets the kept token only while it is still the one that call used (`_forget_if`, under one lock). A new sign-in made while an old call is in flight stays. (2) Only a `401 signed_out` for a request that carried the account token forgets it. The client now puts `Problem.sent_with` on every refusal from the service: a SHA-256 fingerprint of the bearer token, or `None`. `signed_out` at 400, 403, 409, 500 or 503, or for a live ticket, forgets nothing. `status`, `sign_out` and `delete` use the same rule. (3) Signing in while signed in first ends the old token on the service, before the new code is used. If the service cannot end it, the answer is `still_signed_in` with its own sentence, the old sign-in is kept and the code is not used. A new code that then fails leaves this computer signed out (written in `sign_in`'s docstring). (4) New search test: 28 error paths built from the service's answer or from the request, each run with the stand-in's live token in play. The token is searched for in each error's text, repr, attributes, `extra` and printed traceback, in the log, stdout, stderr and every file. A door test does the same for door answers. The reviewer's plant (the token in `extra` on the unreadable-email path): `test_the_token_is_in_the_vault_and_in_no_file_log_error_or_answer` still passed and the new test failed. With the plant removed, all pass. (5) Windows-only: `test_a_caller_below_medium_gets_403_from_each_account_door` (6 doors, caller level mocked to Low) and `test_a_real_command_at_low_gets_403_from_each_account_door` (a real server, each door called from a program the Low launcher starts). Both skip off Windows with a reason. Their logic was tried once here with a throwaway test that faked `os.name`: 403 at Low and not 403 at Medium, all 6 doors. A new test that runs everywhere checks that each `/online/account` door has the caller check. (6) The Owner's round picture and name in the wide sidebar are one button, "Your account", that opens `/account` and is marked while open. `/account` is one of the sidebar's pages, so no Agent is marked on it. The bar names it "Your account", with a person icon (`account/AccountIcon.tsx`). The narrow rail's picture still opens Settings: an existing test asserts that behaviour, so it is left. **Existing tests:** no label changes were needed. New cases were appended to `Sidebar.test.tsx` (2) and `Bar.test.tsx` (1). One case of my own unmerged search test changed: its refused sign-in is now `"1234567"`, refused before sending, because a real code now ends the kept sign-in first.
- **Send-back checks:** `test_online_account.py` together with `test_online.py`: `207 passed, 7 skipped`. Whole add-on suite: `17 failed, 3700 passed, 81 skipped`, all in the same git, junction and `cmd` files as main's 17. Joybot vitest: `Test Files 105 passed`, `Tests 1338 passed`. `pnpm run typecheck`: exit 0 (larger heap). `pnpm run lint`: exit 0, 0 errors, none in the changed files. ruff and the commit hooks pass. The engine diff prints nothing. **For Windows (orchestrator):** the 7 skipped tests above, plus vitest `account/` and `shell/`. Not done: finding 5 (tie `delete` to the request id from `ask_delete_code`) was not asked for. The service holds it today (`wrong_account`).

## Verification

(The orchestrator writes this.)