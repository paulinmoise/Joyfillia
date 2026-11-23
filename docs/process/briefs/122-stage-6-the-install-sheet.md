# 122: the install sheet of a plugin (stage 6, phase 5c)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen to an approved drawing; it shows what a stranger's plugin may reach
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, "Plugins on screen", slice 5c only, "The install sheet"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the shelf (brief 048: a staged token, what is new in reach, which actions changed; read its Report). Another builder (brief 121) makes `plugins/api.ts` and the Plugins page at the same time: you make only `plugins/InstallSheet.tsx`, its test and its words, and take the shelf's calls as props or from a small file of your own (`plugins/sheetApi.ts`) so the two branches do not collide; say in the Report what to fold into `plugins/api.ts` later. The sheet lists exactly the manifest's reach: nothing is summarised away, a new host and a changed action are marked, Install sends the token that was shown and no other. Every word from the manifest is text, never HTML, and cut to a length; a host is shown in a form that cannot be mistaken (punycode beside odd letters).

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
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:frontend-ui-engineering`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part, in the joybot vitest project (all of it green); typecheck (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); lint 0 errors; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

- **Built** (commit `e7aa00949a`, base `20813685c0`, branch `room/122-stage-6-the-install-sheet-builder-so-kkjz`): `plugins/InstallSheet.tsx`, `plugins/sheetApi.ts`, `plugins/InstallSheet.test.tsx`, `i18n/en/installSheet.ts` (+ two lines in `i18n/index.ts`). No engine file, no Python, no `VERSION`.
- **Interface for later phases (6, 7):** `<InstallSheet look={Look | null} onInstall={({staged, seen}) => void} onCancel busy? error? />`. The caller gets a `Look` from `lookAtPlugin(workspaceId, path)` (or, for a link, `parseLook(<the shelf's answer>)`), calls `installLook({staged, seen})` in `onInstall`, closes the sheet, and shows `error` / `busy` itself. `look = null` means "could not be read": the sheet offers no Install.
- **Fold into `plugins/api.ts` later:** `lookAtPlugin` and `installLook` (two calls to `/plugins/look` and `/plugins/install`; `sheetApi.ts` uses `brain/api`'s `call`). Keep `parseLook`, `plain` and `hostShown` in `sheetApi.ts`: the sheet owns "text, cut, refused if unreadable".
- **Rules held (each a test, each broken in turn: 5 of 5 caught):** Install sends the staged token and the fingerprint of the look, no other; a changed look sends its new token; every manifest word is React text, stripped of control and direction characters and cut (name 60, maker 120, sentence 200, host 120); a host with letters outside a to z is shown with its punycode beside it, a punycode host and an unreadable host are marked; a new host is marked, a removed one is struck through, a changed action is marked; hosts, account, both file kinds and a checkout are all listed, nothing summarised; an unknown choice shows as Not allowed; a token that is not 32 lower-case hex, an unknown reach kind, an unknown file kind, an unknown choice, a missing maker or fingerprint refuse the whole look.
- **Choices on the sheet are shown, not pressed:** `/plugins/install` takes no choice, so the drawing's three-way control is read-only here (`role=radiogroup`, `aria-readonly`); the Plugins page changes one later. If the Owner should set them before the yes, the shelf's install needs to take them: not built.
- **Departures from the drawing's words:** "Install and allow N addresses" for 2 or 3 hosts (one host is named, as drawn). Words added that the design lacks: "No longer in this version" (beside the struck-through reach), the odd-host line, "Installing…" is defined but not drawn. A plugin's icon: none exists in the manifest, so the puzzle tile is always drawn.
- **Commands (24 Nov, Node 26.13.1 fetched into /tmp; `pnpm install --frozen-lockfile --ignore-scripts` took 11 s):** `vitest run --project ui src/plugins/joybot/plugins` → `Tests 39 passed (39)`. Whole joybot project → `Test Files 122 passed (122) / Tests 1502 passed (1502)`. `pnpm run typecheck` (6144 MB) → no output, exit 0. `pnpm run lint` → `0 errors, 381 warnings` (none in my files; `eslint` on them prints nothing). `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` → prints nothing.
- **Not done:** the real-app picture beside JF-22 (no app here); the add-on suite not run (no Python touched); the mounting of the sheet from a caller (5b's page, phase 6's Approval card, phase 7's link field). No test needs Windows.
- **Surprising:** the repo wants Node 26, the cloud image has 24: `pnpm install` refused until I put 26 on the PATH. No instructions were found in any file.
- **Next change:** easier. The sheet is props in and a callback out; the shelf's wire shape is read in one function.

## Verification

(The orchestrator writes this.)