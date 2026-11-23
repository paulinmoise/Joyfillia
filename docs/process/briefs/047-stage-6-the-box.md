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

- **Built:** `electron/joyfillia-plugin-box.ts`, the wall of phase 1 as the corrected design says (attach overwrite and `src` check, `WeakMap` identity, three permission handlers with only `clipboard-sanitized-write`, downloads, pop-ups, dialogs and navigation refused, the dead proxy with `disable_non_proxied_udp`, the network wall with resolved-address check and redirects, `files.json`-only serving with the content policy and `X-DNS-Prefetch-Control: off`, the door with 30 calls a second and 2 MB / 25 MB, nothing opened without the sandbox). Two marked lines in `main.ts`; one in `runtime-loader.ts`. The hostile fixture and its measuring tools in `electron/joyfillia-plugin-box-fixture/` (`measure/README.md` is the real-app run, step by step).
- **Commands run** (from `apps/desktop` unless said; `pnpm install --frozen-lockfile` was run first, as the brief says):
  - `pnpm exec vitest run --project electron electron/joyfillia-plugin-box.test.ts`: `Tests 38 passed (38)`. Four of five deliberate breaks of the code went red (permission, private address, stamp, sandbox); the fifth (no "is it listed" check) still refuses, by the size check below it.
  - `pnpm run typecheck`: no error. `pnpm run lint`: `0 errors, 380 warnings`, none in my files.
  - `pnpm exec vitest run --project ui src/plugins/joybot`: `Tests 1204 passed (1204)`.
  - pytest of `joybot-engine/tests` (root): `2568 passed, 7 skipped in 2148.76s`.
  - Engine diff since `v0.23.1` (root): printed nothing.
  - `JOYBOT:` lines in `main.ts` and `src`: 218 on `origin/main`, 221 at HEAD; the three new are the two in `main.ts` and the one in `runtime-loader.ts`. Nothing outside the fixture folder names it.
  - `vitest --project ui src/contrib/runtime-loader-joyfillia-off.test.ts src/contrib/runtime-loader.test.ts src/contrib/runtime-loader-install-origin.test.ts`: the new test passes 4/4; **8 existing tests of `runtime-loader.test.ts` fail** (`Tests 8 failed | 36 passed (44)`).
- **Files changed:** `electron/joyfillia-plugin-box.ts`, `.test.ts`, `joyfillia-plugin-box-fixture/` (plugin and measure), `electron/main.ts` (an import and two marked lines), `src/contrib/runtime-loader.ts` (one marked line), `src/contrib/runtime-loader-joyfillia-off.test.ts`.
- **Branch and commit:** `room/047-stage-6-the-box-builder-opus-high-gt7u`; `7e8df23f999` (the box), `ad4dd488515` (the runtime-loader line alone, so it can be dropped or kept).
- **Not done:** the measuring on the real app (orchestrator's; `measure/README.md`). The 8 failing engine tests: they load a plugin dropped in `desktop-plugins` and expect it on, which is exactly what the ledger's line turns off. Bundled screens are not affected (`joybot` still loads, tested). Changing them (one line each: a saved "on" decision in their setup) needs your yes; otherwise drop `ad4dd488515`.
- **Surprising:** Chromium skips the proxy for loopback unless told `<-loopback>`; without it a preconnect to `127.0.0.1` would go direct. Electron cannot cancel a `loadURL` the embedder makes after attach; the wall still refuses any document but the plugin's own. The box can only check the address the session resolves before the request, not the one the socket then uses (a small DNS-rebinding window, as the design's wording allows).
- **Next change: easier.** The interface for phases 3, 5a, 6 and 8b: `JOYFILLIA_PLUGIN_SCHEME`, `parseBoxPartition` / `boxPartition` / `boxStartUrl` (the families and the one `src`), `boxIdentityOf(session)` (who is asking), `readBoxSite` (the installed layout), `KIT_PATH` (reserved, answers 404 now), `answerDoor` and `AddonRequest` (phase 3 adds the key where the request is built), `wallAllows` (8b adds the key header beside it). Debt: none taken.

## Verification

(The orchestrator writes this.)