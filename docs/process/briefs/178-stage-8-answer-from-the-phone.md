# 178: Answer from the phone, through a messaging app: the add-on's half (stage 8, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Approval leaves the computer: who may answer a card, and what a card's words carry out
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2. Answer from the phone, through a messaging app** of `docs/plan/stage-8-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-8-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). **This brief is the add-on's half only:** `phone.py`, its tests and the pairing doors in `dashboard/plugin_api.py`. The screen (`settings/Phone.tsx`) is not built here: nothing new goes on screen before its drawing is approved (rule 1); say in your Report what the screen will need from the doors. Everything is proved with a stand-in adapter: no real messaging service is contacted, no token exists, and the real check with the Owner's token is his, later. The robot's token is read from the Vault by name through `vault.py` (on `main` since 24 November) and never appears in a file, a log, an error or an answer. The Approvals in the add-on's store stay the one truth: an answer from the phone goes through the same function a press on the card does, with the same checks, and can never approve what the card on screen could not (a spend, a delete and an install carry no buttons, as the plan says). Tests of time (10 minutes, 5 tries) hold the clock (the ledger, 24 November). A threat note in your Report: a stolen phone, a forwarded message, a replayed answer, a second chat, a look-alike user, the adapter's allow-list changed by an Agent, a card's words carrying an instruction or a key.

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

- `pytest joybot-engine/tests/test_phone.py`: every line of the plan's check, and: an answer replayed, an answer to a card already answered on screen, an answer for a card of another kind, and an edited message are refused; the pairing code is compared in constant time and never logged; an Agent's tool cannot pair, unpair or change the allow-list; each rule removed once and its test fails.
- `test_guard.py` and the Approval tests still pass; `python -m ruff check joybot-engine`; the engine check; `VERSION` 109.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner module `phone.py`, files `phone.py`, `test_phone.py`, the pairing doors, `VERSION`; plus one appended `_SCHEMA` step (the brief's rule for shared files). Where the plan is silent, `phone.py` takes the narrower choice:

1. **Which cards get buttons.** No card kind names a spend, a delete or an install, and a web request, a tool, a plugin's action, a folder change, a hand-off, a publish, a live link or a history hold can each be one. So a closed list, `ANSWERABLE = ("email", "message")`, gets buttons; every other kind, and a kind nobody knows, says "Answer this one on the computer". The Owner widens it (Needs the Owner 8).
2. **A message that does not carry the whole card gets no Approve.** Cut, or a line held back by the key check, or words that could not be checked: Decline only, with "See it in the app" (the engine's own rule for a card that cannot show the whole command, `tools/approval.py:188`).
3. **An answer is a button press only**, bound to its card's message and a one-time random value kept for it; typed words never answer. A forwarded or edited message is never heard.
4. **The same function as a press on the card.** On screen a press goes to the engine's `approval.respond` (`hermes.tsx:380`). `phone.py` checks that the store's request still waits, then calls one seam, `respond(request, choice) -> bool`; a history hold would go to `history_watch.answer`, as the screen does, but has no buttons (its Decline deletes). Wiring the real responder and the real adapter inside the engine's process is the real check's, later; with none wired every answer is refused.
5. **Doors:** `GET /phone`, `POST /phone/pair`, `POST /phone/unpair`, JSON only, behind the add-on's below-Medium check. "Send a test" needs the running adapter and waits for it.
6. The ground the brief names, `stage-8-ground.md`, does not exist; the plan stands on `stage-7-ground.md` §7, which was read instead.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)