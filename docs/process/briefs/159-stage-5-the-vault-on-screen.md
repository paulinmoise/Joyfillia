# 159: The Vault on screen (stage 5, phase 9)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The screen where the Owner types keys and passwords
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** the branch `room/153-stage-5-the-vault-builder-opus-high-zv7m`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 9. The Vault on screen** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Your base is the branch `room/153-stage-5-the-vault-builder-opus-high-zv7m` (the Vault, phase 2: not yet on `main`, under review; its Report in `docs/process/briefs/153-stage-5-the-vault.md` there lists the interface you build on; merge it again before you report and say its head). The drawing is `design/screens/JF-20-*.png`: build beside it and list every place you could not match. The "Keys from before" card waits on phase 7 (brief 158, being built): build the card's place and its test against the interface the plan names, and say what is left. The Vault has a sixth door, `take-back`. A value typed on this screen goes to the add-on's door and nowhere else: not into the app's state after the save, a log, an error, the clipboard or a test's output; a test plants a made-up value and searches for it. This brief's file is on `main`: take it with `git checkout origin/main -- docs/process/briefs/159-stage-5-the-vault-on-screen.md`.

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

- The phase's "Check", its test part; the joybot vitest project all green; `pnpm run typecheck` exit 0 (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); `pnpm run lint` 0 errors; show the last lines. Every new test seen failing first. What the orchestrator must look at on the real app beside the drawing, as a list.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 9 as written: owner module `settings/vault.ts`, its files, its check. Where it is silent:

- **Doors.** `settings/vault.ts` is the only caller of `/vault*` in the plugin, through `brain/api.ts`'s `call`. It turns the wire's snake_case into the screens' shapes, sends a value only in the body of `add` / `change`, and on a failure throws a fresh `VaultError` carrying only the door's own refusal (422/404 `detail`, which `vault.py` writes without a value) or a fixed sentence: never the bridge's own message. An answer it cannot read (not an object, an entry without a name or with a kind it does not know) is refused, not shown.
- **"Keys from before" (phase 7, brief 158, not built).** The plan names only "`vault_api.py` (move, put back)". I build against `GET /vault/keys-from-before` → `{"left": <int>}` (0 once moved), `POST /vault/move`, `POST /vault/put-back`, all in `settings/vault.ts`. Until those doors answer, the card says it cannot tell and offers no button (an answer it cannot read is never taken as "all moved"). If 158 picks other names or shapes, one function in `settings/vault.ts` changes.
- **The value.** Only the dialog's own field holds it, as a password field with autofill off. On "Add"/"Save" the value is read once, the field and its state are emptied in the same handler, before the door is awaited; a refusal leaves the field empty. "Change" opens with the field empty. Nothing in the plugin writes it to the query cache, a log, the clipboard or an error.
- **Remove and take back** sit in the Change dialog (the drawing shows only "Change" on a row): "Remove" as the quiet red link at its foot, with a confirm; each first-use yes as "<Agent> may use it without asking · Take back".
- **Strings** for the Settings button and the quick action go in `i18n/en/vault.ts` (the plan names no `settings.ts` or `shell.ts`).
- **The bar.** JF-20's bar ("The Vault" and its line) is drawn by `shell/Bar.tsx`, which the phase does not name. I leave `Bar.tsx` alone and list it under "Not done" as a three-line change waiting for a yes.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)