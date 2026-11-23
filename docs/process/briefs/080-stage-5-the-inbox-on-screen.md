# 080: the Inbox on screen (stage 5, phase 12a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. Where the Owner approves and declines
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 12, slice 12a only, "The Inbox"** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 5 is on `main` (`inbox.py`, `dashboard/inbox_api.py`). The drawing is `design/screens/JF-17-inbox.png`. Approve and Decline keep working exactly as on Approvals today: move the parts, do not rewrite the rule, and keep every existing test of Approvals passing where it stands or moved whole with its file.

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

- The phase's "Check" for 12a, its test part, in the joybot vitest project; typecheck; lint; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Where it departs from the plan or the plan is silent (owner module and files unchanged):

1. `books/` gets one new file, `books/inbox.ts`: the call for `/inbox` and a second, small one for `/inbox/notes/{id}/read` (the plan says "one call"; reading a note is the only way it leaves For your info), and `useInbox`, built on `useBooks.ts`'s existing refresh (its helper is exported, nothing else changes there).
2. `/approvals` stays the address and renders `Inbox`; no second route. `Approvals.tsx` keeps its screen and its tests where they stand; `Inbox` reuses its `Detail` (Approve and Decline unchanged) and `OutcomeMark`, which become exports.
3. A request in Needs you is answered from the full request `useApprovals` already has, matched by number, so the answer path is today's `useAnswers`.
4. Needs you items that are not requests (a Budget, an Agent waiting, a Mission) send the Owner where Home answers them: Settings, the conversation, the Mission.
5. The count on the list's row and the bar's button stays the number of waiting requests; showing the whole Needs you there needs `useInbox` in `Sidebar` and `Bar`, whose tests mock `useBooks` without it. Named as debt in the report.
6. Renaming "Approvals" to "Inbox" in the list and the bar changes assertions of existing tests in `shell/Bar.test.tsx` and `shell/Sidebar.test.tsx`: asked of the orchestrator before it is done.

## Report

**Status: built.** Commits: approach `985ac530e9e`, the screen `ff7be42ba21`, the rename and count `0c8bf11181a`. `pnpm install --frozen-lockfile` was run (it rewrites the shared commit hook).

**Built.** `screens/Inbox.tsx` at `/approvals`: three tabs (Needs you with a yellow count, For your info with a grey count, Done), one card per item (face, bold line, soft line, time at the right), the chosen item at the right. A request uses Approvals' own `Detail` and `useAnswers`: Approve and Decline unchanged, and the request leaves at once. A Budget opens Settings, an Agent waiting its conversation, a Mission ask the Mission. A note opens its in-app address and is marked read; an address leaving the app is never followed. Done shows a tick or a cross. Loading, unreachable, stale and "part unreadable" each say so. "Inbox" with a tray icon and its line replaces "Approvals" in the list, the bar, quick actions and the tool panel's list. The count on the list's row and the bar's button is now all of Needs you (`useInbox`), the waiting requests until the Inbox is known: the debt is closed.

**Changed test lines, the orchestrator's ruling, 23 November 2026** (the label only, 'Approvals' → 'Inbox'):
- `shell/Bar.test.tsx`: 32; 122; 130 ('Inbox: 2 waiting for you'); 133 ('Inbox2'); 158 (was 151)
- `shell/Sidebar.test.tsx`: 289 (was 279); 1051, 1053, 1064 (was 1041, 1043, 1054); 1083, 1089 (was 1062, 1068). Added: a mock of `books/inbox` beside the existing `useBooks` mock, and its reset in `beforeEach`
- Added tests: Sidebar "counts everything in Needs you…" (list row and bar both get 3 when requests are 1); Bar "names the Inbox with its tray and its line"

**Interface for later phases.** `InboxItem` (`id`, `kind`, `line`, `at`, `agentId`, `ref`, `link`, `read`, `outcome`, `note`) mirrors `inbox.py`'s `Item`; sections come only from the add-on. A new card kind (phase 15) adds its kind to `InboxKind`, its soft line in `text.kinds` and its detail branch in `Inbox.tsx`. `useInbox(waitingAgents)` is shared by the list and the page (one query). `Detail` and `OutcomeMark` are exports of `Approvals.tsx`.

**Outside the plan's file list (accepted or small):** `i18n/index.ts`, `books/useBooks.ts` (one `export`), `ui/components/icons.tsx` (`IconInbox`). The reminder's button now reads "Open the Inbox" (`i18n/en/approvals.ts`, the orchestrator's yes, 24 November 2026); no test line changed, none names it; `books` tests 65 passed, typecheck clean.

**Checks run, 23 Nov 2026** (from `apps/desktop`, tools active, after the last code change):
- `pnpm exec vitest run --project ui src/plugins/joybot`: `Test Files 92 passed (92)`, `Tests 1258 passed (1258)`
- `pnpm run typecheck`: no errors. `pnpm run lint`: `0 errors and 85 warnings potentially fixable` (380 warnings, none new errors)
- engine diff `git diff --stat v0.23.1 -- agent gateway … ":(top,glob)*.py"`: printed nothing
- The new shell tests were seen red first (6 failed), then green. The screen's tests were not run red first; a mutation check made 2 of them fail, then the code was restored.

**Not run:** the real-app check and the picture beside JF-17 (the orchestrator's). JF-17's computer-step picture and "Allow this step / Stop" are phase 15's.

**Send-back after review 102 (24 Nov 2026)**, on `origin/main` merged in (fast-forward). Each test seen failing first (11 failed), then passing:
1. The request at the right never changes under the Owner (`Inbox.tsx`): at first the oldest waiting request, as Approvals chose; once shown it is kept in state until the Owner picks another or it is answered. Tests: the reviewer's case ([7], then [9, 7]: Approve answers 7), an older item arriving, oldest first, moves only on a pick or an answer.
2. A note's address is checked by `isInsideLink` in `books/inbox.ts`, the add-on's `_LINK` and `MAX_LINK` in one place; the screen's own pattern is gone. Tests: backslash, two slashes, outside, space, no slash, 201 characters refused.
3. A request card whose request is no longer waiting says "No longer waiting", its detail says "This request is no longer waiting for you.", no buttons, and it is not counted.
Fast loop after the change: joybot vitest `102 passed`, `1330 passed`; typecheck clean; lint 0 errors (after fixing one in the new mock); engine diff empty. Review note 6 (the list's count) not changed: not asked.

**Two questions.** Today's problem: the Inbox exists on screen and in the list and bar. The next change: easier; the add-on alone decides sections, and a new card kind is three small additions.

## Verification

(The orchestrator writes this.)