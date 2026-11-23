# 047: the box a plugin runs in (stage 6, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Other people's code runs inside the app; this is the wall around it
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 1, "The box"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Build the unit tests and the hostile fixture first. The plan's first slice, the fixture measured on the real app with listeners, needs the real app: when your unit tests pass, write exactly how the measuring is run (commands, what to look at) under "Report", and the orchestrator gives you the turn or runs it. One more marked line is decided (ledger, 23 November 2026): a plugin found in the engine app's own `desktop-plugins` folder starts switched off, in `runtime-loader.ts`, provided Joyfillia's own bundled screens are not affected; if they would be, leave it out and say why.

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

- The plan and design of stage 6 were corrected after a second reading (merge 29e915d761a on `main`; `docs/plan/stage-6-design.md`, "Changed after the second reading"). Build phase 1 from the corrected text, above all: the box's session goes through a dead proxy and has DNS prefetch off; the box refuses to open when the app was started with `--no-sandbox`; the measuring of what leaves the box has a positive control (a page outside the box that does reach the network, so a silent wall is not mistaken for a broken probe).

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely; ask before a full suite. Every "On the real app" check of the plan waits: report when the tests pass, and the orchestrator runs it or gives you the turn.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- `pnpm exec vitest run --project electron electron/joyfillia-plugin-box.test.ts` (from `apps/desktop`) passes with a test for every refusal the phase's "Check" lists.
- `pnpm run typecheck` and `pnpm run lint` with no new error.
- `git grep -n "JOYBOT:" -- apps/desktop/electron/main.ts apps/desktop/src` compared with `origin/main` shows exactly the three marked lines the corrected plan names (two in `main.ts`, one in the engine app's `runtime-loader.ts` that starts its disk-door plugins switched off) and no other new one.
- The measuring on the real app is described, ready to run.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner module, files and check are kept. Where the plan is silent or the code chose:

- **The start line hands over** the data folder (`HERMES_HOME`), a getter of `windowsSandboxFallbackActive` and `handleHermesApiRequest` as the add-on's caller. No window: the box listens to `web-contents-created` itself, on every window, so it needs none. The box also refuses on `--no-sandbox` and `ELECTRON_DISABLE_SANDBOX` (`alreadyHasNoSandbox`) and Electron's own switch.
- **One unmarked import** at the top of `main.ts` brings both names in; each `JOYBOT:` comment line names the box file and the start line's comment says it is imported at the top. Marking the import would make three `JOYBOT:` lines in `main.ts`.
- **The dead proxy is a loopback port the box holds** and closes every connection on (no other program can be on it); the bypass rules are `<-loopback>` plus the allowed hosts, so loopback is not let past the proxy implicitly. No page is served until the session's proxy is set.
- **Only the own scheme may be a document**: a main-frame or frame request to an allowed host is refused at the wall too. `wss` is refused like `ws` (the design says https only).
- **The positive control** is the fixture's own page served outside the box by the listener (the brief's corrected wording), since the wall refuses a host on this computer whatever the reach says.
- **The door** forwards `{plugin, workspace, draft, verb, input}` to `/api/plugins/joybot/plugins/door`; phase 3 adds the key and the route.

## Report

- **Built:** `electron/joyfillia-plugin-box.ts`, the wall of phase 1 as the corrected design says, with two marked lines in `main.ts` and one in `runtime-loader.ts`, the hostile fixture and its measuring tools (`joyfillia-plugin-box-fixture/measure/README.md`). Reviewed by brief 101: pass with should-fix; this is the send-back.
- **Send-back after review 101** (each test seen failing first; each new guard proved by removing it, 12 of 12 went red):
  1. `fixture.js` is in the repository through a `.gitignore` exception for `joyfillia-plugin-box-fixture/plugin/*.js` (with a `JOYBOT:` comment), not a forced add; a test fails when a file `index.html` loads is not tracked by git.
  2. A switched-off plugin runs no code: the marked line moved from `readFolderIdentity` (back to the engine's own line) to `loadDiskPlugin`, which still reads the file (an oversize file is still reported) but imports it only once the Owner switches its **folder** on (its row is the folder's name until then; no code runs to learn its id). Switching the folder on also switches on what it loads, so the catalog's "turn on after install" still works (tested). Test: a top level that writes a marker leaves none.
  3. Electron tells no webRequest step that can still cancel which address was connected (`ip` is only on `onBeforeRedirect` and `onCompleted`). So the dead proxy takes **every** host; the bypass list is `<-loopback>` alone. WebRTC is off because: UDP only through a proxy (`disable_non_proxied_udp`), the proxy is HTTP-only and dead, nothing bypasses it, and the content policy adds `webrtc 'block'` (honoured or not by Chromium: the real-app run says). The fixture tries STUN over UDP and TURN over TCP (tested present). The manifest's hosts lose addresses, `localhost`, one-label and `.local` names.
  4. The door: at most 2 calls in flight per box, 1 `files.save` a second, the declared length refused before reading, the body read capped and handed on as UTF-8 **text** (`inputJson`), never parsed in the main process: the add-on's door route parses it (phase 3).
  5. `isPluginId` refuses an all-digit or `0x` id ("Chromium reads it as an address in a standard scheme's host").
  6. The served file is read once, its size and sha256 checked against `files.json`, and those bytes served; a list entry without a hash opens nothing.
  7. Tests for the HID, USB and serial choosers, screen capture, Bluetooth pairing and chooser, and `will-redirect`. None was removed: each guards a door.
- **The engine's tests switched on, as the Owner would** (one line each, by the folder's name now, since that is the row he sees): `runtime-loader.test.ts` 283 `big`, 340 `small`, 472 `gone-soon` (tests 477, 499), 1030-1031 `aaa-hang` and `bbb-ok`, 1096-1097 `alpha` and `beta`, 1127 `stale-folder`, 1163 `replaceable`. **Beyond your yes, same kind:** `runtime-loader-install-origin.test.ts:49`, one set-up line `$pluginDecisions.set({ 'accent-picker': true })` (its 4 reads of a catalog record need the folder on), and `src/lib/browser-desktop-plugins.test.ts:79`, `setPluginEnabled('notes', true)`: that test already failed with the first marked line and neither the first round nor the review ran it. Revert them if that is not what you meant.
- **Commands run** on the merged tree (`origin/main` merged twice: at the start, and again after the wave of 24 November landed; no lockfile change):
  - `pnpm exec vitest run --project electron electron/joyfillia-plugin-box.test.ts`: `Tests 52 passed (52)`.
  - `vitest --project ui` on the three runtime-loader files, `radio-plugin.test.ts` and `browser-desktop-plugins.test.ts`: `Tests 56 passed (56)`.
  - `pnpm run typecheck`: exit 0. `pnpm run lint`: 0 errors (86 warnings, none in the files of this brief: `eslint` on them alone printed nothing).
  - Engine diff since `v0.23.1`: nothing. `JOYBOT:` in `main.ts` and `src`: 232 on `origin/main`, 235 here, the three named.
- **Not done:** a filtering proxy, so a plugin with a host reaches nothing today. Cost: a CONNECT proxy in the box (about 120 lines and its tests) that admits only an allowed host on 443, resolves the name itself, refuses this computer and private ranges as `online.py` does, connects to the checked address, and is then the only bypass; it also closes the rebinding window. The real-app measuring is the orchestrator's.
- **Surprising:** the shelf merged from 048 (`plugin_shelf.py:86`) accepts `1234` and `0xabc` as ids, so it would install a plugin the box refuses to open; that rule belongs to phase 2 and was not touched here. A loaded plugin switched off on its own row stops registering but is imported again at the next start while its folder stays on.
- **Next change: easier.** Interface: `isPluginId`, `parseBoxPartition` / `boxPartition` / `boxStartUrl`, `boxIdentityOf`, `readBoxSite`, `isAllowedHostName`, `KIT_PATH`, `answerDoor` with `DoorLimits` and `AddonRequest.inputJson` (phase 3 adds the key and parses), `wallAllows` and `proxyConfigFor` (the filtering proxy replaces the dead one there). Debt: the filtering proxy above (owner: the box, phase 8b or before any plugin with a host ships).

## Verification

(The orchestrator writes this.)