# 137: a plugin from a link, copy and update (stage 6, phase 7)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Code fetched from an address a person typed
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 7, "From a link, copy and update"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the shelf (048), the Plugins page (121: "Install from a link" and "Look for an update" were left for you in `plugins/Shelf.tsx`; `plugins/api.ts` has one function per door), the install sheet (122, shown from a staged token), `history.py`'s careful git runner (read how it switches off every program-running setting; brief 108, not on `main` yet, lists more: `core.hooksPath`, `core.fsmonitor`, `core.sshCommand`, `credential.*`, filters, includes: switch each off on your own command line). The address rules are tested on their own before any fetch, and checked again after every redirect and after the name is resolved (a name that resolves to a private, loopback or link-local address is refused: server-side request forgery). A fetched folder is someone else's: it goes to the shelf's existing staging and never further by itself.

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
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- Other builders change plugin_shelf.py, plugin_api.py and store.py at the same time: add, never reorder; a new store step is appended; merge origin/main before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part: `pytest joybot-engine/tests/test_plugin_link.py` (every refused address in the card''s list, each before any fetch) and the plugin's tests; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `plugin_link.py`, files as listed, the check as listed. Where the plan is silent, these choices (no change of owner, file or check):

1. **Redirects and the resolved name.** `plugin_link.checked_address` holds the address rules, pure, before anything reaches out. The real network step then resolves the name and refuses it when any address it gives is loopback, private, link-local or otherwise not public; asks the repository's smart-HTTP advertisement itself, over TLS to that one checked address (the certificate checked against the name); follows a redirect only to the same host, at most 3, each new address put through `checked_address` again; another host is refused. git then fetches the final address with `http.followRedirects=false` and `http.curloptResolve=<host>:443:<checked address>`, so git connects to the address that was checked and to no other (git 2.37 or later; an older git is refused, not trusted). Proxy settings are not used for this fetch (a proxy would resolve the name itself, past the check): behind a proxy that must be used, a link cannot be installed.
2. **Nothing is checked out.** The commit's files are read with `ls-tree` and `cat-file blob`, sizes and count checked from the tree before a blob is read: no checkout, so no filter, attribute or hook has a moment to run. A link or submodule inside the folder is refused. Large files: `GIT_LFS_SKIP_SMUDGE=1` and the LFS filter switched off as well.
3. **git's settings.** On the command line: `history._careful()` plus `protocol.allow=never`, `protocol.https.allow=always`, `credential.helper=` (empty), `core.askPass=`, `submodule.recurse=false`, `fetch.recurseSubmodules=false`, `fetch.fsckObjects=true`, `gc.auto=0`, `maintenance.auto=false`, `core.alternateRefsCommand=`, `http.proxy=`, the LFS filter's three keys empty, `init.templateDir` empty. The Owner's own global settings are not read for this one fetch (`GIT_CONFIG_GLOBAL` at the null file): an `include` or `url.*.insteadOf` there could send it elsewhere; the computer's system settings stay (on Windows they hold how git checks certificates). Every `GIT_*` variable of the process is dropped from git's surroundings.
4. **Where a fetch is made.** `<data folder>/joybot/plugins/.fetching/<token>/`, made and cleared by the shelf (a name beside `.staging`, never an id). The shelf's new `stage_link` takes the fetched folder, stages it as any install, and removes the fetch's folder, installed or not.
5. **A link's source** is the address, plus `#<folder>` when a folder inside it was named; `plugin_link` owns writing and reading it. The maker stays host and path.
6. **The page.** `plugins/Shelf.tsx` (Install from a link, Look for an update) opens the existing `InstallSheet`; two functions in `plugins/api.ts`, one per new door; the words in the plugin's `i18n/en/plugins.ts` under a phase-7 comment (the plan's file list leaves out the words the page needs).

Slices, each test first: the address rules; the resolved name and redirects (the real step, with its socket and resolver stood in for); the fetch on a local repository through the test's stand-in; hooks and filters run nothing; the shelf's `stage_link`; the doors; update; the page. Debt: a fetch is held only by its time limit (120 s), not by its size on disk, as git's fetch has no size cap; the folder is cleared after.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)