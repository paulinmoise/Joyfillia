# 074: Joyfillia's release identity, and where an update may come from (stage 7, phase 7a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Releases: what a build is called and where its updates come from
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 7, slice 7a only, "Joyfillia's release identity, and where an update may come from", the corrected text** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Until the Owner's yes to new top folders, `joyfillia-release/` is built as `joybot-engine/release/` (ledger, 23 November 2026): every path of the plan under `joyfillia-release/` is under `joybot-engine/release/` for you. Briefs 031 and 047 add marked lines to `electron/main.ts` at the same time: keep yours few and apart. No release is built for anyone, nothing is signed, nothing is published.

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

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check" for 7a, each line, with `joybot-engine/release/check-identity.mjs` in the place of the plan's path; the vitest files of the updater and the deep link; typecheck; lint. Show the last lines.
- `pnpm run test:desktop:platforms` is the orchestrator's: ask before running it.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan is followed. Where it is silent, and one departure that waits for a yes:

- **Release or not, decided once at build.** `JOYFILLIA_RELEASE=1` makes a release build. `identity.cjs` gives `releaseValues(env)`: for a release, Joyfillia's Name, its Publisher (a placeholder that throws) and the feed address in the file (empty, so it throws too: no feed, no release); for any other build, the test Name `Joyfillia.JoyfilliaTest`, the test Publisher `CN=Joyfillia Test`, no feed. No other setting is read. The build config calls it under markers; the engine's `CLOUDFLARE_R2_PUBLIC_URL` and the GitHub fallback no longer give Joyfillia a feed.
- **The running app reads the same values from the install stamp**, field `joyfillia` (`release`, `feedBaseUrl`, `packageName`, `publisher`), through one reader in `feed-config.ts`. A stamped build with no such field counts as a release with no feed: updates are refused, never opened (fails closed). Unstamped (dev, tests) is non-release. Phase 2's `backend-env.ts` reads the release flag from the same reader.
- **Departure, waiting for the orchestrator's yes:** nothing in the plan writes that field into the stamp. It needs two marked lines in `apps/desktop/scripts/write-build-stamp.mjs` (`buildStampPayload` adds `joyfillia: releaseValues(env)`), a test in `write-build-stamp.test.mjs`, and the optional field's type in `apps/desktop/electron/install-stamp.ts`. Until that yes, everything else is built and the stamp lines are not.
- **The descriptor check** lives in `app-installer.ts` as a strict reader of the small `.appinstaller` grammar (no DOCTYPE, comments, entities beyond the five, prefixes or text), run on every downloaded descriptor before App Installer opens it: root `Uri` equals the address it was fetched from, exactly one `MainPackage`/`MainBundle` with the stamp's Name and Publisher and a `Uri` on the same origin, and nothing else: no `UpdateSettings` either, so Windows never updates by itself around this check (7d's descriptor writer must write none). main.ts wraps `installer.prepare` with it for both strategies; old tests stay as they are.
- **The scheme** comes from `identity.cjs` (`joyfillia`, `joyfillia-dev` in dev) through `deep-link-protocol.ts`; main.ts, the build config's `protocols` and the Copilot key fragment use it. The relaunch waiter gets the stamp's package Name, so a test build finds itself.
- **Check script scope:** it loads the config three ways (test build; release with the placeholder, which must fail; release with a stand-in Publisher and feed swapped in memory, which must load), scans every value for the maker's name, repository, publisher and the `hermes` scheme, and greps the main bundle (`dist/electron-main.mjs`, or a dev bundle built to a temp folder) for the `hermes` scheme and the maker's publisher. The main bundle still names the maker elsewhere (About box, portal, bootstrap address): out of 7a, reported.

## Report

- **Built:** `joybot-engine/release/identity.cjs` holds Joyfillia's Name, placeholder Publisher, test Name/Publisher, feed, scheme and titles; the build config takes them under markers for Joyfillia's own product identity (a release with the placeholder or no feed fails; a release of an engine variant fails). The running app registers only `joyfillia://`; the Copilot key opens it. A release-stamped build reads its feed only from its stamp; every downloaded descriptor is checked (Name, Publisher, own address, same origin, nothing else, no `UpdateSettings`) and a refused one is deleted, never opened.
- **Commands run** (23 Nov 2026, tools active):
  - `node joybot-engine/release/check-identity.mjs`: 11 `ok` lines, last `check-identity: all checks passed`, exit 0.
  - vitest `feed-config.test.ts`, `app-installer-strategy.test.ts`, `deep-link-protocol.test.ts`: all pass (8, 37, 2). The whole `electron/updater` folder: 3 fail, all 3 fail the same on the base code (`checkout-source`, `state-db-preflight`, `system-proxy-env`).
  - 29 engine test files that load the config, `before-build.mjs` or the scheme: 5 fail, the same 5 as on the base code (mac-sign needs `HERMES_PYTHON`, commit-bundles, a channel manifest test, checkout-source, side-by-side.windows at load).
  - `pnpm run typecheck`: exit 0. `pnpm run lint`: exit 0, `0 errors`; my files clean.
  - Engine untouched: prints nothing. `git grep -n "JOYBOT:"` lists each change in the nine files.
  - Our screens' tests: `Tests 1204 passed (1204)`. The add-on's tests: `2568 passed, 7 skipped in 2172.96s` (not touched by this job).
  - `pnpm install --frozen-lockfile` was run at set-up (it rewrites the shared commit hook).
- **Files changed:** the plan's list, plus `joybot-engine/release/identity.d.cts` (types for the app's TypeScript). The deep-link test's import line gained two names; no existing assertion changed.
- **Branch and commit:** `room/074-stage-7-release-identity-builder-opu-nvbs`, `569668435b3` (approach `0a64386fc78`).
- **Not done, waits for the orchestrator's yes:** the departure under Approach: writing `joyfillia: releaseValues(env)` into the install stamp (two marked lines in `write-build-stamp.mjs`, gated by `isJoyfilliaBuild`, a test, the type in `install-stamp.ts`). Until then every stamped build counts as a release with no feed and does not update by itself (fails closed). `test:desktop:platforms` and the real app: the orchestrator's.
- **Surprising:**
  - Joyfillia's identity lives only in product-identity's default variant; the engine's `bundled` variant (the one with Python inside and the App Installer updater) is still named for the engine maker. 7b–7d need a bundled Joyfillia build: a plan gap for `product-identity.cjs`. The engine's own tests pin the bundled variant to `hermes`, so I kept the engine variants unchanged rather than edit them.
  - The main bundle still names the maker elsewhere (About box copyright, portal and docs addresses, bootstrap's GitHub address). The check greps only the scheme and the publisher. The Mac disk image background is `nous-dmg-2b.tiff` (stage 8).
  - The engine's connector gateway returns on `hermes://connections/done`; on Joyfillia that link no longer reaches the app (the next poll still reads the accounts). The engine's CLI alias is still `hermes`.
  - `side-by-side.windows.test.mjs` copies a fixed list of files; once its base failure is fixed it also needs `identity.cjs`.
- **Next change:** easier. Interface for 7b, 7d, phase 2 and stage 8: `identity.cjs` (`identity`, `releaseValues(env)`, `isJoyfilliaBuild`); `feed-config.ts` (`joyfilliaReleaseFromStamp(stamp)`: the one reader of release or not, for `backend-env.ts` too; `resolveJoyfilliaFeedBaseUrl`); `app-installer.ts` (`verifyJoyfilliaDescriptor`, `withJoyfilliaDescriptorCheck`); `deep-link-protocol.ts` (`deepLinkProtocol`, `deepLinkSchemes`). 7d's descriptor writer must write the self `Uri` `<feed>/win32/<channel>/<channel>.appinstaller`, one main package, no `UpdateSettings`. No debt beyond the waiting stamp lines.

## Verification

(The orchestrator writes this.)