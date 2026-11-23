# 100: the add-on inside the package (stage 7, phase 7b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What is shipped and run at first start
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 7, slice 7b, "the add-on inside the package"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Slice 7a is on `main` (brief 074): build Joyfillia's own bundled variant with `JOYFILLIA_BUNDLED=1` (for example `cross-env JOYFILLIA_BUNDLED=1 pnpm run dist:bundled`); the one rule for what is Joyfillia's own build is in `identity.cjs`; `before-build.mjs` holds the stamp and the packaging step equal. Brief 074's Report lists two engine fixture tests that copy a fixed list of files: do not edit them; load what you add only when a build is Joyfillia's. You do not sign or install anything (7c), and you make no certificate. A full package build may take long: say in your Approach how you prove the staging without one, and run one real build only if it fits in 30 minutes.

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
  4. Only if you change the app or the plugin: `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check" for 7b: `pytest joybot-engine/tests/test_install.py`; the staging step's own test; the marked line in `bootstrap-runner.ts` with its test; typecheck; lint; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Where `joyfillia-release/` is written, `joybot-engine/release/` is built (plan, opening). Three slices, test first, in this order.

1. **`install.py --if-needed`** (owner of what is copied). Reads `addon/joybot/VERSION` in the package and `<data folder>/plugins/joybot/VERSION`. Installs when the add-on is missing, older, unreadable, or a link (a link is never trusted or followed; `place_copy` replaces it). Equal or newer: prints one line and touches nothing. Ruling (made for the Owner): a newer add-on in the data folder is left alone, never downgraded. Rejected: always copying the package's add-on. Cost if wrong: an app put back to an older version runs a newer add-on until the next update. The install it runs is the normal one (add-on, Library, web API, Company settings, every Agent) minus the Agents' copy of Git: about 400 MB, too slow before the first window, and the guard already makes it in the background on the first command that needs it (`guard.py:866`, `low.prepare_shell`). `test_install.py`: a new data folder gets the add-on; a second run changes no file; an older one is brought up to date; a newer one is left alone; a link is replaced, its target untouched.
2. **`stage.mjs`** (owner of staging). Departure in how, not where: the engine's bundle step already puts the whole committed tree into the payload (`scripts/bundles/native.py:194`, a `git archive` that leaves out only top-level inert folders), so `joybot-engine/` is in it by accident, tests and all. `stage.mjs` runs that step unedited (`scripts/build/python.mjs scripts/bundles/stage.py --out <out>`, the `payload` script of `package.json`), reads the repo folder from the payload's `manifest.json`, and replaces `<repo>/joybot-engine/` with exactly what `install.py` needs: `install.py`, `addon/joybot/`, `library/`, written from the same git ref's blobs (no working-tree edits, no links, no submodules, nothing outside the folder). Proof without a full build: `node --test joybot-engine/release/stage.test.mjs` with the engine step injected, on a throwaway git repository. A real `stage.mjs` run only if it finishes in 30 minutes. `package.json` is not changed: 7c's `build.ps1` runs `stage.mjs`, then the bundled build with `JOYFILLIA_BUNDLED=1`.
3. **`bootstrap-runner.ts`** (marked): `joyfilliaAddonStep(...)` returns a once-per-process step that, on a bundled payload whose stamp carries the `joyfillia` block, runs the payload's Python `-P <repo>/joybot-engine/install.py --if-needed` with `HERMES_HOME` and `payloadPythonPath`, bounded by a deadline, and logs its lines. Engine variants (no `joyfillia` block) never run it. Ruling (made for the Owner): a failed or timed-out step is logged and the engine starts anyway; the next start tries again. Rejected: refusing to start. Cost if wrong: Joyfillia's screens are missing until the next start; no Agent runs without a guard, since every Agent carries its own copy of the add-on (`attach_all`), and a new data folder has no Agents yet. Test in a new file, `bootstrap-runner-joyfillia-addon.test.ts` (existing tests unchanged).

**Stop point: the plan cannot be built as written in one place.** A bundled build never runs `bootstrap-runner.ts`: `runBootstrap` is only for installs without a payload, and `main.ts:5093` refuses it on a bundled one; the bundled engine is started from `resolveHermesBackendPath` (`main.ts:4861`) through `ensureRuntime` (`main.ts:5063`). So the step needs one marked call in `main.ts`, in `ensureRuntime`'s non-bootstrap branch, which is outside my Files. I build slices 1 to 3 and stop before `main.ts`, waiting for the yes.

`addon/joybot/VERSION` is not raised: no file of the add-on changes.

## Report

- **Built:** (1) `install.py --if-needed`: installs when the data folder's add-on is missing, older, unreadable or a link; equal or newer: one line, nothing touched, never downgrades; skips the Agents' copy of Git (the guard makes it when first needed). (2) `joybot-engine/release/stage.mjs`: runs the engine's bundle step unedited, then replaces the payload's `<repo>/joybot-engine/` with exactly `install.py`, `addon/joybot/`, `library/` from the same commit's blobs; refuses links, submodules, a payload without a manifest, a repo folder outside the payload, a commit missing `install.py` or `VERSION`. (3) `bootstrap-runner.ts` (marked): `joyfilliaAddonStep`, once per start, only with a payload and the stamp's `joyfillia` block; bundled Python `-P <repo>/joybot-engine/install.py --if-needed`, `HERMES_HOME`, `payloadPythonPath`; 120 s deadline; never rejects; a failure is logged and the engine starts. (4) With the orchestrator's yes (24 Nov): `main.ts`, two marked places: `joyfilliaAddonOnce` built once from the stamp, the payload and the data folder, and awaited in `ensureRuntime`'s non-bootstrap branch when `backend.local === 'bundled'`.
- **Tests first, each seen failing:** `test_install.py` 7 (`AttributeError: no attribute 'install_if_needed'`); `stage.test.mjs` 13 (`ERR_MODULE_NOT_FOUND`); `bootstrap-runner-joyfillia-addon.test.ts` 6 (all 6 failed on the old file); `joyfillia-addon-wiring.test.ts` 2 (both failed before the line; with the call removed by a mutation: `1 failed | 1 passed`).
- **Fast loop** (24 Nov 2026, tools active, after merging `origin/main` at `eab660c292f`):
  - `pnpm run typecheck`: exit 0. `pnpm run lint`: exit 0, `0 errors, 381 warnings`, the same count as before my changes, none in my files.
  - Our screens: `Test Files 102 passed (102)`, `Tests 1317 passed (1317)`.
  - Bootstrap, both wiring tests (7a's and mine): `Test Files 5 passed (5)`, `Tests 23 passed | 1 skipped (24)`.
  - `node --test joybot-engine/release/stage.test.mjs`: `tests 13`, `pass 13`, `fail 0`.
  - The add-on: `3703 passed, 9 skipped in 2187.02s`. Engine untouched: prints nothing.
  - Not run: `test:desktop:platforms`, the real app (the orchestrator's).
- **The real staging run: not finished, not retried.** The first try was stopped at the 30-minute cap: about 25 minutes building frontends (rebuilt from a fresh temporary snapshot every time, so a second run is no faster), then the native stage, which was copying the whole uv cache into the payload when it was stopped. No manifest, so my part never ran. It did show the engine's snapshot carries all of `joybot-engine/` (tests, `online/`, `release/`). Folder removed, no process left.
- **What 7c must set** for `node joybot-engine/release/stage.mjs`: `HERMES_PYTHON` = a prepared runtime Python (here the activated `.venv\Scripts\python.exe`; `scripts/build/python.mjs` refuses to run without it). `UV_CACHE_DIR` = a build cache folder of its own, not the shared uv cache: the step copies the whole cache into the payload's `uv-cache/` before pruning it, and `native.py` reads `os.environ["UV_CACHE_DIR"]` with no fallback when no `--cache` is given. Node and git on PATH, the network on a cold cache, and more than 30 minutes. Then build with `cross-env HERMES_DESKTOP_VARIANT=bundled JOYFILLIA_BUNDLED=1 pnpm run dist`, **not** `dist:bundled`: that one runs the engine's `payload` step again and overwrites what `stage.mjs` staged. `joybot-engine/release/README.md` (074's, 7c's) still says `dist:bundled`.
- **Commits:** approach `94df287d024`; slices 1 and 2 `d9918e6eeb3`; slice 3 `150a1fe0a44`; first report `de88e87322e`; merge of `origin/main`; `main.ts` and its wiring test `45d56a16caf`; this report on top. `pnpm install --frozen-lockfile` at set-up (rewrites the shared commit hook, a known issue).
- **Interface for 7c and 7d:** `stage.mjs [--out] [--ref]` (default out `apps/desktop/build/agent-payload`); the payload holds `<manifest runtime.repoDir>/joybot-engine/install.py`; the app runs it before a bundled engine starts; `install.py --if-needed` exits 0 when up to date or installed. `package.json` unchanged.
- **Not raised:** `addon/joybot/VERSION`; no file of the add-on changed.
- **Next change:** easier. What is copied stays in `install.py`, staging in `stage.mjs`, the start in one function with one call. Debt: none.
- **Surprising:** without `stage.mjs`, an engine-made payload already ships the add-on's tests and the stand-in. `dist:bundled` would quietly undo `stage.mjs`.

## Verification

(The orchestrator writes this.)