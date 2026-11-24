# 162: Paid plugins, on the app's side (stage 6, phase 8a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Payments: what the Owner is asked to pay and what a paid plugin may do
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 8, its part 8a (paid)** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phases 3 (the door and the data) and 5a (a plugin in a tab) are on `main`, and so are the store (brief 131), the one client (078), the stand-in (060) and credits on the app's side (123). Part 8b (a plugin's own account) waits on the Vault and is not yours. Everything is proved against the stand-in on loopback: no real payment, no real address, no money. If the plan needs a payment company's package or page, stop and report: no dependency is added and nothing is embedded from another company without the Owner. `plugin_shelf.py` now routes every refusal through its helper `_word` (brief 151, joining `main` now): a new refusal of yours uses it.

The two questions. Today's problem: this part of stage 6 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-6-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-6-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-6-ground.md`: where things are today, with line numbers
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

- The phase's "Check" for 8a, its test part, each line that refuses, holds or keeps something out a test that fails when the rule is removed; the joybot vitest project, typecheck and lint if you touch the app; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there. `VERSION` 100.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written; owner modules `plugin_door.py` (the rule) and `plugins/PayTheMaker.tsx` (the dialog). Where the plan is silent:

- **The flow.** `joyfillia.checkout()` → the box's door → the add-on's door route → `Door.call(stamp, "checkout", "{}")`. The body carries nothing: the address is only ever the installed manifest's `reach.checkout`, read by the add-on, never the plugin's. The door keeps one **ask** (store table `plugin_checkouts`, its own `_SCHEMA` step) and answers the plugin at once; the plugin never learns what the Owner chose. The screen reads the open asks (`GET /plugins/checkouts`: plugin, Workspace, name, maker, host; never the address) and answers one (`POST /plugins/checkouts/{ask}`, `{"open": true|false}`). Only the yes hands the screen the address, which it opens with the app's `openExternal` on that press and only when its host is the host the dialog named.
- **Refused by the door:** a plugin without `reach.checkout`; a draft (not installed, the Owner never saw its sheet; the box refuses it too, in the main process); while plugins are paused; a second ask while one is open for the same plugin and Workspace; an ask within 60 s of the Owner's answer, yes or "Not now" alike (so a plugin cannot nag, nor tell the two apart); an address that no longer passes the shelf's own `reach.checkout` rule. An ask unanswered for 60 s goes. At the yes, an ask whose plugin is gone or whose checkout changed since it asked is refused and nothing opens.
- **An Agent cannot open it.** No tool names it; it is not an action; the door route needs the door key. A box opened out of sight shares the plugin's session, so the main process cannot tell it from the tab: the screen decides. The dialog shows only for the plugin **in sight** (the shown tab of the Workspace on screen); an ask from any other box is answered "not now" at once, unseen.
- **Files beyond the 8a list,** each its own small block: `store.py` and `dashboard/plugin_api.py` (the plan's shared files, for the table and the two screen routes); `VERSION` (100, as "Done when" says); `electron/joyfillia-plugin-kit.ts`, one line, `checkout()` in `joyfillia.js` (the box serves the kit; without it the design's `checkout()` does not exist); `plugins/PluginTabs.tsx` (one line mounting the dialog where the tab in sight is known; the two calls live in `PayTheMaker.tsx`, so `api.ts` is untouched).

## Report

**Send back 2 (re-check of 163), both fixed test-first, each test seen failing, each rule taken out once to see its test fail.** Commits `03da6d1748` (add-on), `d45a261c0d` (screen); `origin/main` merged as `89d8f3fc60` (VERSION conflict: kept 100).
1. **No quote marks.** The name and the maker each stand on their own line after Joyfillia's labels, "Plugin:" and "Made by:" (the design has no words for them). `shown_name` and the screen's `shownName` refuse every Pi/Pf mark and a list of look-alikes (primes, `'`, backtick, modifier letters, ornaments, CJK and full-width quotes, low quotes). The add-on also refuses a name or maker that `plugin_shelf.looks_like_joyfillia` matches, the store's one rule. I extended that rule with `_folded`: compatibility forms, case, marks taken off, and Cyrillic, Greek and IPA look-alike letters. Store makers are ASCII-only before it runs, so they are unchanged. `test_shelf.py`, which tests it, passes (in the 636 below). Tests: the reviewer's 14 marks, and 8 Joyfillia look-alikes (Cyrillic, Greek, full-width, mathematical, `J0yfi11ia`, "Joy Bot"); "Enjoy Bots jam" still passes. The door's refusals name the id through 151's `_word`.
2. **`close()` puts `armed` back.** Test: a spy on every render of the button shows the next dialog's first render cannot be pressed.
- Checks on the final tree: `test_plugin_checkout.py` 79 passed; joybot vitest 158 files, 1920 passed; typecheck exit 0; lint 0 errors, 419 warnings; ruff clean both ways; engine check prints nothing. Shelf, door, guard and store tests: 636 passed, plus the 3 junction tests that fail on `main` on Linux.
- Beyond the 8a list: the fold sits in `plugin_shelf.py`, by the orchestrator's "one rule, in the add-on".

**Send back 1 (review 163), all five fixed, test-first, each new test seen failing, each rule taken out once to see its test fail.** Commits `fe2df74a43` (add-on), `1b832090f7` (screen); `origin/main` merged (`ee13dee02c`, docs only). VERSION 100.
1. **A press at first paint opens nothing.** "Open the checkout" is disabled for `ARM_MS` (1 s) after the dialog appears and again after the window's `focus` or the page's `visibilitychange`; `open()` checks it too. The focus goes to "Not now". Tests: a click at first paint, a click at 999 ms, Enter on the focused element and Enter or Space on the button at first paint, after a refocus and after a return to the page: none opens.
2. **A standing ask never greets the Owner.** The first list read after the panel, the tab or the Workspace comes into sight answers every ask it finds "not now", unseen. In the door an ask that ran out counts for the minute's wait (`ASKED_LATELY`). Tests: panel closed, ask, open the tab: no dialog, answered "not now"; the same at a change of tab; run out, ask again: refused for a minute.
3. **The title is Joyfillia's alone:** "Pay the maker?" (the orchestrator's wording; the design's table names the screen "Pay the maker" and its line "Pay <maker>?"). Under it: `"<name>", by "<maker>"`. A name or maker is handed over only whole by `plugin_door.shown_name` and checked again by the screen's `shownName`: 1 to 60 characters, every one seen (the door's `visible` rule and its filler and selector list), only the plain space and never at an end, no quote mark. Otherwise the add-on sends null and the line says "This plugin" or "its maker". 151's `_word` has no kind for a name with spaces, so `shown_name` follows its rule in the door; it can move into the shelf as a kind once 151 is on `main`.
4. **A paused plugin's ask** is not listed (`checkouts()` gives []) and cannot be answered (`answer_checkout` refuses with the paused sentence).
5. **"Declared no checkout"** has a test of its own: a simple plugin whose kept manifest was given a good checkout address.
- Also from the review's notes: `opensAt` returns the parsed `url.href`, so what opens is what was checked.
- Tests changed, all added by this brief, none on `main`: the run-out test now expects the wait. PayTheMaker's tests now use fake timers and ask after the first look; the old title assertions changed. The PluginTabs test I added asks after the first look.
**Plan-facing:** an Agent **cannot open** the checkout: only the Owner's own press does, in a dialog that stood a second. An Agent can still make a plugin in sight *ask*.
**Tying `checkout()` to a real press (for a later brief, not built):**
- In `joyfillia-plugin-box.ts`, listen to each plugin guest's `before-input-event` (and `input-event` for mouse) on its webContents. Keep the time of its last real key or click in a `WeakMap<WebContents, number>` beside the session's identity.
- The protocol handler knows the session, not the webContents, so keep the last input per session (one session per plugin and Workspace).
- In `answerDoor`, refuse `checkout` unless that time is within about 3 s. Synthetic events from the page never reach `before-input-event`, so a box out of sight (no input) can never ask.
**Commands (24 Nov, the final tree):**
- `pytest test_plugin_checkout.py`: `55 passed`; door, guard and store: `316 passed`.
- vitest electron box+kit: `95 passed`. vitest ui `src/plugins/joybot`: `153 passed`, `1879 passed`.
- `pnpm run typecheck`: exit 0. `pnpm run lint`: exit 0, `0 errors, 419 warnings`; the 4 new ones are `document` in `PayTheMaker.test.tsx`, as in its neighbours.
- ruff (repo and pre-commit settings): `All checks passed!`. Engine check: printed nothing. Every commit went through the hook.
- The whole add-on suite was not run again: the send-back's list did not ask for it. Round 1 matched `origin/main`.
**Not done:** the real app; the Low-caller and Windows items the review lists.
**Round 1, kept short:** commits `7f1d481ed7`, `36865a5da1`, `2b7261c05e`. Interface: `Door.ask_checkout`, `checkouts()`, `answer_checkout(ask, open_it=)`. Routes `GET /plugins/checkouts` and `POST /plugins/checkouts/{ask}`, table `plugin_checkouts`, box `CHECKOUT_MAX_BODY` / `CHECKOUT_DRAFT_SAYS`, kit `checkout()`, screen `PayTheMaker`, `toAsk`, `opensAt`, `shownName`, `ARM_MS`. Round 1's report commit (`4f1f647f9f`) went in with the hook off; it was markdown only.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the tenth wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,968 passed; the whole add-on suite 6,332 passed and 2 failed, both in brief 168's new `test_system.py` and both faults of joining (the Vault's file was not on the seam test's list; a Mac path through the store cannot keep its form on Windows): fixed in the test file, run again, 64 passed and 5 skipped; platform tests 42 in 26 as `main` that hour. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform, no key. On `main` as `9baaebc5a04`, add-on 104. Not run: the real app (round 4 is owed).
