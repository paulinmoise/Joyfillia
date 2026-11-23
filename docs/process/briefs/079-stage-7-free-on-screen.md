# 079: Free's limits on screen (stage 7, phase 3b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. What the Owner is told at a limit
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, slice 3b only, "Free on screen"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Slice 3a is on `main` (`licence.py`; `GET /licence` answers each limit as `{used, limit, may, sentence}`; `POST /workspaces` and `POST /teams` refuse with HTTP 402 and the sentence in `detail`). The drawing is `design/screens/JF-27-get-pro.png`; its "I have a Pro code" field and "Buy on the website" belong to 3c: draw the buttons, leave them without an action and say so.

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

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely; ask before a full suite. Every "On the real app" check of the plan waits: report when the tests pass, and the orchestrator runs it or gives you the turn.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. C:\Users\WD\AppData\Local\Temp\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `C:\Program Files\PowerShell\7;C:\Users\WD\AppData\Local\Programs\Cloudroom\resources\app.asar.unpacked\node_modules\bb-app\host-daemon\dist;C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot\bin;C:\Python314\Scripts\;C:\Python314\;C:\Windows\system32;C:\Windows;C:\Windows\System32\Wbem;C:\Windows\System32\WindowsPowerShell\v1.0\;C:\Windows\System32\OpenSSH\;C:\Program Files\PowerShell\7-preview\preview;C:\ProgramData\chocolatey\bin;C:\Program Files\GitHub CLI\;C:\Program Files\Git\cmd;C:\Program Files\Docker\Docker\resources\bin;C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin;C:\Program Files\PowerShell\7\;C:\Program Files\nodejs\;C:\Users\WD\AppData\Local\Programs\OpenAI\Codex\bin;C:\Program Files\cursor\resources\app\bin;C:\Users\WD\.local\bin;C:\Users\WD\scoop\shims;C:\Users\WD\AppData\Local\Microsoft\WindowsApps;C:\Users\WD\AppData\Local\Programs\Antigravity\bin;C:\Program Files\Obsidian;C:\Users\WD\.bun\bin;C:\Users\WD\stripe-cli;C:\Users\WD\ffmpeg\ffmpeg-8.1.2-essentials_build\bin;C:\Users\WD\Downloads\maestro\maestro\bin;C:\platform-tools;C:\Users\WD\AppData\Roaming\npm = "C:\Program Files\Git\bin;" + C:\Program Files\PowerShell\7;C:\Users\WD\AppData\Local\Programs\Cloudroom\resources\app.asar.unpacked\node_modules\bb-app\host-daemon\dist;C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot\bin;C:\Python314\Scripts\;C:\Python314\;C:\Windows\system32;C:\Windows;C:\Windows\System32\Wbem;C:\Windows\System32\WindowsPowerShell\v1.0\;C:\Windows\System32\OpenSSH\;C:\Program Files\PowerShell\7-preview\preview;C:\ProgramData\chocolatey\bin;C:\Program Files\GitHub CLI\;C:\Program Files\Git\cmd;C:\Program Files\Docker\Docker\resources\bin;C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin;C:\Program Files\PowerShell\7\;C:\Program Files\nodejs\;C:\Users\WD\AppData\Local\Programs\OpenAI\Codex\bin;C:\Program Files\cursor\resources\app\bin;C:\Users\WD\.local\bin;C:\Users\WD\scoop\shims;C:\Users\WD\AppData\Local\Microsoft\WindowsApps;C:\Users\WD\AppData\Local\Programs\Antigravity\bin;C:\Program Files\Obsidian;C:\Users\WD\.bun\bin;C:\Users\WD\stripe-cli;C:\Users\WD\ffmpeg\ffmpeg-8.1.2-essentials_build\bin;C:\Users\WD\Downloads\maestro\maestro\bin;C:\platform-tools;C:\Users\WD\AppData\Roaming\npm`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check" for 3b, its test part, in the joybot vitest project; typecheck; lint; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

(Sonnet 5.5, 23 November 2026. Set up: `pnpm install --frozen-lockfile` was run, so the shared commit hook is rewritten.)

**Built, test-first, in thin slices.** Where the rule lives: the add-on decides (`licence.py`); `licence/` only shows and asks.
- `licence/model.ts`: reads `GET /licence` (a bad shape reads as "no answer"), words the two lines (`freeLine` for JF-04, `willBeLine` for JF-05), `mayStart` for steps the plugin runs itself (null answer = may: a check, not a wall), `limitSentence` for a 402 from a door.
- `licence/useLicence.ts`: `useLicence(watch)` (shared, no provider), `refusalBefore(kind, asked)`, `askLicence`. `licence/getPro.ts`: `openGetPro(why?)`, **an empty body: 3c replaces it**, no caller changes.
- Home: "2 of 3 Workspaces on Free", and "See Pro" only once no more may be made (wording from the locked drawing JF-04; the design's "Get Pro for more" is the add-on's sentence). New Workspace: "This will be 3 of 3 Workspaces on Free"; at the limit the add-on's sentence and Get Pro stand where the form was (covers the rail "+", Home "New" and quick actions in one place), and a 402 from the door shows the same.
- Agents: `hire.ts` asks `mayHire` before `create` (not when finishing a half-hired Agent); `Hired` has `limit` for the sentence; `HireDialog` shows it with Get Pro and keeps the form.
- Sessions: **one owner, `startSession` in `hermes.tsx`** (send-back 1): it counts the folder's open Sessions itself (`sessionsIn`, minus the standing conversations from `conversations.ts`'s new `standingIds()`), asks `refusalBefore('sessions', …)`, and on a no starts nothing, tells the Owner (`host.notify`) and returns the sentence. It is now async and gives `null | sentence`. The Roadmap's hand-over stops with `LimitMet` (the dialog shows the sentence); the "+" shows the returned sentence with Get Pro and does not add the Agent as a Member. A prompt, the quick action and the Roadmap's "Try it" call the same door, so they are covered and need no code of their own. Workers: `SplitDialog` asks before anything is written, and shows a 402 from `/teams`.

**Interface for later phases (3c and on):** `openGetPro(why?)` in `licence/getPro.ts` (3c fills it in); `Licence`/`Limit` and `mayStart` in `licence/model.ts`; `refusalBefore(kind, {openSessions?, workers?})`. 3c's "I have a Pro code" and "Buy on the website" are not drawn here (the dialog is 3c's); Get Pro and See Pro are buttons with no action yet.

**Departures from the plan's file list (needed for the messages to show or the checks to run):** `hermes.tsx` (one line: `mayHire`), `hiring/HireDialog.tsx`, `shell/Sessions.tsx`, `screens/SplitDialog.tsx`, and for send-back 1 `conversations.ts`, `roadmap/session.ts`, `screens/Roadmap.tsx`. Nothing outside the plugin; no existing test changed (the new ones are beside them, `*.licence.test.tsx`).

**Send-back 2 (review 102):** the Brain's new-Workspace dialog (`screens/WorkspaceDialog.tsx`) now shows the add-on's sentence with Get Pro on a 402, through `limitSentence` in `licence/model.ts`, the one place that turns a 402 into the sentence. Every caller of `POST /workspaces` (`createWorkspace`: New Workspace on Home, this dialog) and of `POST /teams` (`teamApi.start`: the split dialog) now uses it; there are no others. Test first (`WorkspaceDialog.licence.test.tsx`, seen failing on "That didn't work. Try again."). Fast loop after: typecheck 0; joybot 103 files, 1320 tests; lint 0 errors.

**Not done:** "On the real app" and the picture beside JF-04 wait for the orchestrator.

**Ran:** `vitest run --project ui src/plugins/joybot`: 100 files, 1289 tests passed (after send-back 1). `pnpm run typecheck`: exit 0. `pnpm run lint`: 0 errors (380 warnings, all in files not touched). Engine diff against v0.23.1: prints nothing. Not run: the add-on's pytest (no add-on file changed), the full suites, the real app.

## Verification

(The orchestrator writes this.)