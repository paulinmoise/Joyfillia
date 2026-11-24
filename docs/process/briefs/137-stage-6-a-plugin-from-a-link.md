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

- **Built (phase 7):** `plugin_link.py` (new) holds the address rules and the fetch. The address is checked on its own first. Then the name is resolved, and the fetch is refused if any address it gives is not public. The repository's advertisement is asked over TLS at that one checked address. Redirects are followed only on the same host, at most 3, each new address put through the same rules. git is then pinned to the checked address (`http.curloptResolve`, `http.followRedirects=false`). One commit is fetched, depth 1, no tags or submodules, LFS off, into a bare history. Every setting that can start a program is switched off on the command line, the Owner's global settings are not read, and every `GIT_*` and proxy variable is dropped. The files are read from the commit with `ls-tree`/`cat-file`, never checked out, and held to the shelf's caps before any file is read. Links and submodules are refused; READMEs and hidden files are left behind. `plugin_shelf.py` gets a phase-7 block (`FETCHING`, `fetch_place`, `drop_fetch_place`, `stage_link`). There are two doors and `VERSION` is 89. On the page, `Shelf.tsx` has "Install from a link" (address, an optional folder, "Look at it") opening the existing `InstallSheet`, and "Look for an update" in the "…" menu of a plugin installed from a link only.
- **Interface for the phases after (8b, 12, the store of stage 7):** `plugin_link.checked_address(text) -> Address(host, path, url)`, `checked_folder`, `named_host`, `is_public`, `link_source(address, folder)` / `read_source(source)` (the shelf's source is `url` or `url#folder`). Also `look(shelf, address, folder, network=None)` gives the sheet's facts plus `staged` and `commit`, and `look_for_update(shelf, id, network=None)` gives `{"up_to_date": true, "commit"}` or those facts. `fetch(..., into, network) -> Fetched(files, commit, source)` takes a `Network` (`reach(address) -> Reached(url, settings)`; `Internet` is the real one). Shelf: `fetch_place()`, `stage_link(files, link=, commit=)`. Doors: `POST /plugins/link/look {address, folder}`, `POST /plugins/{id}/update/look`; the yes is the existing `POST /plugins/install`, which fetches nothing. App: `pluginsApi.lookAtLink`, `pluginsApi.lookForUpdate`.
- **Two questions:** today's problem is solved: a link installs through the same staging and sheet as any install. The next change is easier: the address rule has one owner, the network is a seam (the stand-in), and the shelf only takes a fetched folder from its own place.
- **Checks (24 Nov 2026, code `2839c56ac6`, Linux):**
  - `pytest joybot-engine/tests/test_plugin_link.py` → `147 passed in 3.97s`. Every refused address on the card's list (and 18 more) is refused before any fetch: the stand-in is never asked and no history is made. Each test was seen failing first. Control: with my settings removed, the hook test's fetch breaks, because the planted program runs in place of git's.
  - The whole add-on suite: branch `20 failed, 5132 passed, 107 skipped`; `origin/main` in the same place `24 failed, 4981 passed, 107 skipped`. 3 fail only on the branch (`test_history_copies` ×2, `test_session_copies` ×1). Run 3 times on each tree, they flip on `main` too (branch 2/1/0 failing, main 0/1/1). None of the failures is mine. `test_plugin_shelf` junction ×2 fail on both (`cmd /c mklink`).
  - `vitest run --project ui src/plugins/joybot` → `Test Files 145 passed (145)`, `Tests 1789 passed (1789)` (13 mine, in `apiLink.test.ts` and `ShelfLink.test.tsx`). `pnpm run typecheck` passed with `NODE_OPTIONS=--max-old-space-size=8192` (the default heap ran out of memory here). `pnpm run lint` → `0 errors, 411 warnings`, none in my files.
  - `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` printed nothing.
- **Not done:** installing from a real public https address. That is an outward step and waits for the Owner's yes, so the real `Internet` step (DNS, TLS, git with the pin) has not been run against a server. The real-app picture: there is no app here and no drawing of the page. On Windows, the orchestrator should run `test_plugin_link.py` whole. `test_the_hook_test_s_marker_is_written_when_git_reads_the_settings` skips there on purpose (a shell hook), and the settings test itself does run on Windows.
- **Debt (for known issues, owner `plugin_link.py`):** (1) a fetch is held by its 120 s limit, not by its size on disk, because git's fetch has no size cap; the place is cleared after. (2) The tree listing is read whole before its 20 000-entry cap. (3) There are no proxies, so behind a proxy that must be used, a link cannot be installed. (4) `fetch.fsckObjects=true` refuses a repository with damaged objects as "could not be reached".
- **Departures, written in Approach:** a `.fetching` folder beside `.staging`; the words in `i18n/en/plugins.ts`; `api.ts` gains 2 calls.
- **Surprising:** the commit hook needs `just` and `uv`, so I commit inside `scripts/run-in-hermes-env` with uv on PATH. `timer` is a first-set id, so it cannot be a test plugin's id.
- **Branch:** `room/137-stage-6-a-plugin-from-a-link-builder-4j6i`.
- **Send-back 1 (review 139), code `ab82f0a4c7`, merged with `origin/main`:**
  - (1) `plugin_link` has its own runner, `_run`, and every git call goes through it. git's output is kept up to a byte cap and an entry cap. Its messages are counted and never kept, up to 1 MB and 10 000 lines. Past any cap, git and its children are ended and the look is refused in words. The listing is also held to 16 folders deep and 200 characters a path. Under a 4 GB memory limit the reviewer's repository (folders holding one another, 10^10 lines) and an endless stderr flood are each refused, with Python peaking under 64 MB.
  - (2) `HOME`, `USERPROFILE`, `XDG_CONFIG_HOME` and `CURL_HOME` point at an empty folder in the fetch place. The global and system settings are an empty file, `NETRC` and every `GCM_*` variable are dropped, and `credential.helper=`, `credential.interactive=never` and `http.emptyAuth=false` are on the command line. A 401 server got no Authorization header; a plain git, as control, sent `Basic`.
  - (3) One 15 s deadline covers the whole look-ahead: a timer shuts the TLS socket. Tested on a real TLS server that drips one header byte every 0.1 s; a second look then works.
  - (4) The fetch place is watched while git runs and checked after; past the shelf's limit ×4 git is ended. Read-only files are made writable before removal.
  - (5) A redirect to another owner on the same host is refused, naming where it moved. `Reached.address` carries the final address into the source and the sheet's maker.
  - (6) A 6 000-character path is refused with a sentence, and a write error is a refusal, not a 500.
  - (7) Added the three missing tests. Also from the notes: `fec0::/10` is not public, `bundleURI` is off, and device names, streams, trailing dots and short names are refused.
  - My first round's test now patches `_run` in place of the old `_git`.
  - I removed 16 rules one at a time (two at once where two guards hold the same rule); each made its test fail or hang past its limit.
  - The look-ahead also no longer leans on `history`'s private names. It still uses the shelf's `_host` and `_DEVICES`, the shelf's own rules.
- **Send-back 1, checks:** `test_plugin_link.py` → `172 passed, 1 skipped in 11.54s` (the skip is the Windows-only read-only test). `ruff check joybot-engine` (the repository's settings) → `All checks passed!`. vitest joybot → `145 passed`, `1789 passed`; typecheck exit 0; lint `0 errors, 411 warnings`; the engine diff printed nothing. Not run again: the whole add-on suite.
- **Windows, added:** run `test_the_fetch_place_is_cleared_though_git_marks_its_files_read_only`. With the system settings now empty, Windows git is given `http.sslBackend=schannel`; this, and that the credential manager is never reached, wait for the real fetch.
- **Send-back 2, code `d3ba23cfc1`, merged (VERSION 91):** (1) every refusal about a repository's file is made by `_about_a_file`, which names the file only when its whole path passed the plain-name rule, else "A file in the repository"; the update refusal no longer names the plugin. A test reads the module for any other path put into a sentence. (2) TLS takes the socket over before its handshake; the timer holds that socket and its time limit is what is left: a server that ends its handshake after the deadline is refused. (3) `_run` sums the memory of git and its children with `psutil` (Windows: committed) and ends them past 1 GB. Each test failed first; each fix removed again made its test fail. Checks: `test_plugin_link.py` `182 passed, 1 skipped`; ruff `All checks passed!`; the other plugin tests `257 passed`; vitest `1816 passed`; typecheck 0; lint 0 errors; the engine diff printed nothing. Left to the shelf: its refusals of a manifest still quote the manifest's words (e.g. a host in `reach.network`), for a link as for an Agent's folder since 048.
