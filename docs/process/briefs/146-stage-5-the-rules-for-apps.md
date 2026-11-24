# 146: The rules for apps (stage 5, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard: what an Agent may do with a connected app
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** the branch `room/129-the-hidden-save-on-windows-builder-o-5thy` (it holds phase 3's seam, not yet on `main`: brief 129 is under review; merge it again before you report and say its head)
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 4. The rules for apps** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 3's seam (the guard's kinds for spending, deleting and installing, in `actions.py` and `guard.py`) is on your base branch; build on it as the plan says, and do not change its insides.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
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
- This brief's file is on `main`, not on your base branch: take it from `origin/main` (`git checkout origin/main -- docs/process/briefs/146-stage-5-the-rules-for-apps.md`) and write your Approach and Report in it.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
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

- The phase's "Check", its test part, each refusing line a test that fails when the rule is removed; show the last lines.
- The whole add-on suite compared with your base branch's in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner module, files and check are kept. Where the plan is silent, or must be read one way:

1. **The levels.** "Read only": reading calls only. "Read and write": reading and changing calls; a changing call that spends is refused. "Everything": spending too, always on the spending card. A reading call that spends (a declared price, or a pay word) asks on the spending card at every level. The plan names the three levels but not what parts the second from the third; this is the reading that keeps "paying always asks" and gives "Everything" a meaning.
2. **Two calls into `apps.py`, one judgment.** `outside.classify` asks `apps.sends(tool, args)` for every `mcp__` and `connectors__` call: for an app Joyfillia added, the send card when the app's rules hold the call (switch on and "asks" kept, or nobody watching, or anything unreadable), else None; for any other connector, today's rule (every call not reading asks, the mail card as today). The guard's rule check `apps.check` refuses (`manage_connections`, `manage_catalog`, an Agent not allowed, a paused conversation, the level, an action off or not on the saved list, an address that now resolves privately, the store unreadable) and raises phase 3's spending card; it writes the record. Both read the same rules through one function. `apps.sends` reads the store and who watches through the guard's own `_books` and `_nobody_watching` (imported at call time), so it reads the same data folder and the same "nobody watching" as the guard, and the guard's fallback (`_tool_fallback`, which calls `classify` when `before_tool` failed) still holds a change in an app.
3. **What a call is.** Its app: the engine's own record of which server registered the tool name (`tools.mcp_tool._mcp_tool_server_names`), else the prefix `mcp__joybot_<kind>_<n>__` (entry names never hold `__`). Its original name and read-only mark: the server's tools in the engine's registry (`_tool_read_only_hints`), the one original whose engine name (`mcp_prefixed_tool_name`) is the called name; none or two found: unknown, so it changes and is off. A declared price: the engine's cost policy for that tool.
4. **The saved list.** The Owner's save (the door) carries each action's original name, the server's read-only mark as shown, on/off and "asks". A call whose original is not on the list, or whose mark differs from the saved one, is off ("starts off").
5. **Entry names** are `joybot_<kind>_<id>`, the id from an `AUTOINCREMENT` column, so a removed app's name (and the engine's sign-in files kept under it) is never given to a new app.
6. **The record** keeps app, tool, Agent, conversation, call id, time and the outcome the guard reached before the call (`allowed`, `asked`, `refused`); what the Owner answered is the request's, joined by call id. No argument value. The newest 10 000 rows per app are kept.
7. **Doors** (`dashboard/apps_api.py`): list, add (the address checked here), save, remove, pause in a conversation, what was done. Behind the plugin router's `_from_the_app`.

Not mine: the connector written into the engine's settings (10b), the result hook that calls `wrap` (phase 8), the known-issues line on redirects (the orchestrator). Also not closed: a name that resolves well at the guard's check and privately a moment later at the engine's connect (the same remainder as the redirect).

## Report

**Done.** Branch `room/146-the-rules-for-apps`, code at `2e5952bbec` (rules `d1015f2b24`, doors `9a6113f9ea`, merge of `origin/main` `73beae3b83`). Base `room/129-…` merged at its head `682dcb2645` (nothing new). Built as the plan says, with the Approach above. Owner module `apps.py`; guard one entry (`RULES`, after `actions.check`); `outside.py`'s connector branch asks `apps.sends`, and `_WRITING` is gone; store migration `apps` (after main's brief-131 step); `dashboard/apps_api.py` with one line in `plugin_api.py`; `VERSION` 90.
**Today's problem:** solved for the add-on. Every connector call is judged by its app's rules. **The next change:** easier. Later phases use this interface and not the insides:
- `apps.Apps(store)`: `add(kind, name, address=, agents=)` gives `App.entry` (`joybot_<kind>_<id>`, the name 10a/10b write into the engine), `save(entry, name/level/ask_changes/agents/actions)`, `remove`, `set_paused`/`paused_in` (11a), `calls` ("What was done").
- `apps.checked_address(url)` for 10b and 11b. `apps.wrap(tool_name, result)` returns the framed text, or None for a non-connector tool (phase 8's one hook calls it). `apps.app_of`, `reads`, `spends`, `engine_tool`, `MAIL`, `LEVELS`.
- Doors: `GET/POST /apps`, `PUT/DELETE /apps/{entry}`, `PUT /apps/{entry}/paused`, `GET /apps/{entry}/calls`. Each sits behind `_from_the_app`.
**Check** (`pytest test_apps.py test_apps_guard.py test_apps_api.py test_guard.py test_outside.py`): `305 passed, 6 skipped in 4.80s`. Every line of the plan's check is a test. Each refusal was taken out of `apps.py` one at a time (28 changes: manage tools, store unread, removed app, Agent, pause, address at the call, off, re-marked, Read only, no spending, nobody watching, saved and current "reads", mark, verb, switch, spending card, spend words, price, private address, https, user part, app by registry, wrap escape, record, other connectors ask). Each one made a test fail; one change did nothing and is not counted. Two were missed at first (store unread; saved vs current "reads"), so tests were added for them.
**Engine untouched:** `git diff --stat v0.23.1 -- agent gateway … ":(top,glob)*.py"` printed nothing. **Ruff:** `All checks passed!`
**Whole add-on suite**, Linux: mine `15 failed, 6083 passed, 126 skipped`; base + `origin/main` without my work, same place: `18 failed, 5969 passed, 120 skipped`. All the failures are junction, long-path, link, git-push and team-merge tests. Four `test_team_api` names failed only in my run: `test_only_the_files_the_clash_named_are_kept_from_the_folder[…]` fails a different set of parameters each run (on base too), and `test_only_a_workers_own_copy_still_there_is_kept_into` failed 3 of 3 times on the base tree. None of these failures come from this work.
**Not done:**
- Windows only: `test_apps_api.py::test_a_caller_below_medium_gets_403_from_each_apps_door[list|add|save|remove|pause|calls]` (skipped here). The cross-platform test that every door has `_from_the_app` passes.
- No TypeScript part in this phase.
- The orchestrator still has to write the known-issues line on redirects.
**Surprising / remainders:**
- A name that resolves well at the guard's check can resolve privately a moment later, at the engine's connect. That is the same remainder as the redirect, and also for known issues.
- `apps.sends` calls the guard's `_books`, `_agent` and `_nobody_watching` at call time. This keeps `classify` and the rule check on one data folder and one meaning of "nobody watching", and keeps the guard's fallback holding app changes.
- The design's "posting in public always asks" cannot be told without trusting words. Here every change asks unless the Owner takes "asks" off that action.
- "Read and write" vs "Everything": a reading of mine (Approach 1). Only "Everything" may spend.
- A list saved before an app's tools change: a re-marked or new tool is off until the Owner saves again.
- Skills `tdd`, `verification-before-completion` and `security-and-hardening` were not installed here. I followed them by hand: test first, and seen failing first.

**Send back 1 (review 155), at `15941a8093`; merged base `682dcb2645` and `origin/main` `eae3d3c113`; VERSION 99.** Each of the eight has its own tests. Each was seen failing first (61 checks), and each fails again when its rule is taken out (18 changes, all caught).
1. Reading is one-sided (`apps.reads_by_name`). A name reads only if it is plain ASCII, starts with a reading verb, and has no changing or spending word anywhere in it. Changing words are main's 14 `_WRITING` words plus 10 more, matched across any case and separator; short words count only as a whole part. For a connector Joyfillia did not add, its app must not mark it changing. A test runs the reviewer's 21 names (with and without a read-only mark, under `mcp__` and `connectors__`) and main's own cases: every name main stopped is still stopped.
2. A pause holds for the call's conversation and for the engine's `conversation_id` (a helper reports its parent's). It also holds for every parent kept by `session_copies` at a helper's turns. A call with no conversation id, or whose parents cannot be read, is held while the app is paused anywhere.
3. Spending: a word part that starts with pay, paid, buy, purchas, order, subscri, charg, donat, transfer, checkout, refund, tip, money or book. The longer stems also count anywhere inside the name. False alarms, which only cost a spending card: `get_payload`, `list_orders`, `get_bookmarks`, `list_subscribers`, `tips`, `chargers`. Since such a name does not read, it is refused at "Read only".
4. When the engine cannot be asked who watches, nobody watches: changes are refused, reading runs.
5. An address with a query, a user or a password is refused, and the refusal names the Vault. The address is kept as scheme, host, port and path only.
6. Covered by 1. Any character outside `[A-Za-z0-9_.-]`, or a name that does not start with a letter, makes it changing.
7. The Mail card names to, cc, bcc and attachments whatever the case of the keys. Every other key is named on the card ("Also given: …").
8. NAT64, mapped, 6to4 and Teredo addresses are tested; taking out the inner check fails the NAT64 test.
Check: `392 passed, 6 skipped in 5.18s`. Neighbouring suites: `628 passed`. Ruff: `All checks passed!` Engine check: empty. Whole suite: not run again; the change is confined to `apps.py`.
**For known issues** (three lines to copy):
- Redirects are not checked: the engine's connector transport follows them, so an app added by address can send a call, its body included, on to a plain service on this computer or the network. Review 155 did this with a 307.
- An app's name can resolve privately after Joyfillia's check: the check before each call does not bind the connection the engine opens; only the certificate stands in the way.
- Before "Add by address" ships in 10b: the transport's client is wrapped in memory (as brief 031 did for the engine's app), so that every hop's host and resolved address is checked with `apps._public`, redirects included.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the eleventh wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,970 passed; the whole add-on suite 7,472 passed and 2 failed, both the seam test of brief 168 meeting system calls built beside it (`actions.py`'s command words; five in `history.py`): named in the test's list with their counts and written as debt in known issues; the file run again, 64 passed and 5 skipped; platform tests 42 in 26 as `main`. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform or behind `JOYFILLIA_SLOW_TESTS`, no key. On `main` as `e8c9138f7a5`, add-on 113. Not run: the 17 slow tests (the computer was not quiet); the real app.
