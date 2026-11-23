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

- **Built:** `identity.cjs` holds Joyfillia's release values and the one rule for its own builds (default variant; bundled with `JOYFILLIA_BUNDLED=1`, Python inside, App Installer updater). Build config, `product-identity.cjs` and the stamp writer use them under markers; engine variants are unchanged. A release with the placeholder Publisher or no feed fails, on both variants, and a release of an engine variant fails. The stamp of Joyfillia's builds carries `joyfillia` (release, Name, Publisher, feed); the bundled identity is baked from the stamp. The app registers only `joyfillia://`; a release reads its feed only from its stamp; every descriptor is checked (Name, Publisher, own address, same origin, nothing else, no `UpdateSettings`), a refused one is deleted, never opened.
- **Commands run** (23 Nov 2026, tools active, after merging `origin/main`):
  - `node joybot-engine/release/check-identity.mjs`: 21 `ok` (8 per Joyfillia variant, 3 engine-variant refusals, the bundle), `check-identity: all checks passed`.
  - vitest of the updater (`feed-config` 8, `app-installer-strategy` 37) and `deep-link-protocol` (2): pass. `write-build-stamp` (11), `bundle-electron-main` new test, `commit-stamp-identity`, `product-identity`: pass.
  - Every other failure in the 55 files I touch or that load the config, stamp or scheme fails the same on the base: mac-sign (2, needs `HERMES_PYTHON`), commit-bundles, a channel manifest test, checkout-source, state-db-preflight, system-proxy-env, side-by-side.windows (at load), and three ozone tests of `bundle-electron-main`.
  - `pnpm run typecheck`: exit 0. `pnpm run lint`: exit 0, 0 errors. Engine untouched: prints nothing.
  - Earlier round: our screens 1204 passed; the add-on 2568 passed (not touched). `pnpm install --frozen-lockfile` at set-up.
- **Files changed:** the plan's list; with the yes, `write-build-stamp.mjs` (+test), `install-stamp.ts`, `product-identity.cjs`, `bundle-electron-main.mjs` (+test, `productIdentity` exported); `identity.d.cts`. No engine test changed (the deep-link test's import line gained two names).
- **Branch and commit:** `room/074-stage-7-release-identity-builder-opu-nvbs`. First round: code `569668435b3` and `d10c435c3d6`, merge of `origin/main` `d67f641709c`. Send back 1: code `669ed1e9884`, report `b53ea3da757`, merge of `origin/main` `c4753939eba`. Last slice (service address and keys): `700b24316c6`, then this report's commit on top.
- **Not done:** `test:desktop:platforms` and the real app (the orchestrator's).
- **The engine maker's name, for its own job:** `electron/main.ts:1801` and `:16984` (About box copyright); `electron/portal-session.ts:29` (portal); `electron/backend-health.ts:156`, `:158` (portal status, Discord); `electron/update-stop-remedy.ts:11`, `electron/remote-lifecycle.ts:269`, `electron/hub-iframe-policy.ts:15`, `:17` (docs, install, skills hub); `electron/updater/system-proxy-env.ts:42` (assets host); `electron/bootstrap-runner.ts:232` (bootstrap download from the maker's GitHub). All under `apps/desktop/`.
- **The connector return link:** the vendor gateway opens `hermes://connections/done?op=…`, which Joyfillia no longer receives (the next poll still reads the accounts). Places: `tools/connectors/gateway/wire.py:240` (the engine's, never edited), `apps/desktop/src/lib/deeplink-routes.ts:41` (the route), `apps/desktop/src/components/assistant-ui/connector-tool.tsx:42`, `apps/shared/src/gateway-contract.generated.ts:6344`, `apps/shared/src/gateway-contract.openrpc.json:641`.
- **Send back 1 (review 086), each test seen failing first:** (1) `withJoyfilliaDescriptorCheck`'s `open` reads and checks the file again and opens a fresh copy, in a new folder, of the very bytes that passed; a test rewrites the file during teardown and it is refused, never opened. (2) `before-build.mjs` calls `checkJoyfilliaStamp`, the rule in `identity.cjs` (`assertStampAgrees`): a stamp made without the release flag packaged with it (and the reverse, a missing stamp, other values, a Joyfillia stamp in an engine variant) fails with a plain sentence. (3) `electron/updater/joyfillia-wiring.test.ts` reads `main.ts`: with the old `resolveFeedBaseUrl(readUpdatesFeedBaseFromConfig(...))` put back, or the wrapper dropped, it fails (both mutants run). Notes: the package `Uri` sits under the feed's path; both versions are four numbers; the signing publisher must equal the package Publisher or the config fails; `JOYFILLIA_RELEASE` other than `1`/`0`/unset fails (written before its test; shown failing by a mutation). Engine channel builds not updating: in the README.
- **Send back 1 checks** (23 Nov 2026): `check-identity.mjs` 25 `ok`, all passed; vitest over 44 files I touch or that load the config, stamp or `before-build.mjs`: 316 passed, 7 failed, all 7 the known base failures (three ozone tests of `bundle-electron-main`, a channel manifest test, checkout-source, state-db-preflight, system-proxy-env); `before-build-release` 4, `joyfillia-wiring` 2, `app-installer-strategy` 44 pass; typecheck exit 0; lint exit 0, 0 errors; engine untouched.
- **078 against this stamp block:** they share only `release` (boolean, same meaning). 078's reader (`backend-env.ts` `joyfilliaOnlineEnv`) also needs `serviceUrl` (string), `version` (string) and `publicKeys` (object), which this block does not write; this block's `packageName`, `publisher`, `feedBaseUrl` it ignores. So on any Joyfillia build today 078 sees a block it cannot read and hands `JOYFILLIA_RELEASE=1` with nothing, online off, test builds included. They also differ on a stamp with no block: 078 hands non-release, this reader counts a stamped build without a block as a release with no feed. 078 reads the stamp itself, not through `joyfilliaReleaseFromStamp`. 078's comment says phase 17 writes the block; it is written now, by `write-build-stamp.mjs`. Not changed here. After the last slice the block also carries `serviceUrl` and `publicKeys` (all three purposes, or null); still not `version` (the app knows it), and a stamp with no block stays a release with nothing. 078 should take both from `joyfilliaReleaseFromStamp` rather than read the stamp.
- **Last slice (orchestrator, 23 November 2026):** `serviceUrl` and `publicKeys` added to the stamp block. `identity.cjs` holds them (empty and null now); `releaseValues` gives them to a release only, the service held to a canonical https base and the keys to `signing.py`'s rule (purposes pro, notice, store; ids `[A-Za-z0-9_-]{1,64}` once per purpose; keys canonical base64url of 32 bytes, one purpose each), normalised to all three purposes; a test build gets '' and null. The stamp writer writes them through `releaseValues`; `assertStampAgrees` (before-build) holds both equal, and an older stamp without them fails. `joyfilliaReleaseFromStamp` reads them: missing = offline; a release's service must be canonical https, a trial build's https or this computer's own address; a malformed value or key list makes the whole block a release with nothing. The two https checks in `feed-config.ts` are now one helper. Tests first: 10 seen failing for the right reason, then passing. Two of my own earlier tests (`write-build-stamp.test.mjs` block shape, `feed-config.test.ts` exact objects) were extended with the two fields; no engine test changed. Does it make the next change easier: yes, 078 has one reader for everything the client needs.
- **Surprising:** `side-by-side.windows.test.mjs` copies a fixed file list and will need `identity.cjs` once its base failure is fixed. The engine CLI alias is still `hermes`. Mac disk image background `nous-dmg-2b.tiff` (stage 8).
- **Next change:** easier. Interface: `identity.cjs` (`identity`, `releaseValues`, `isJoyfilliaVariant`, `isJoyfilliaBuild`); the stamp's `joyfillia` field, read only through `feed-config.ts`'s `joyfilliaReleaseFromStamp` (phase 2's `backend-env.ts` too) and `resolveJoyfilliaFeedBaseUrl`; `app-installer.ts` (`verifyJoyfilliaDescriptor`, `withJoyfilliaDescriptorCheck`); `deep-link-protocol.ts` (`deepLinkProtocol`, `deepLinkSchemes`). 7b–7d build with `JOYFILLIA_BUNDLED=1`; 7d's descriptor: self `Uri` `<feed>/win32/<channel>/<channel>.appinstaller`, one main package, no `UpdateSettings`. No debt.

## Verification

(The orchestrator writes this.)