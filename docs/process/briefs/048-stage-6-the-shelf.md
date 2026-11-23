# 048: the shelf of plugins (stage 6, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It installs software and handles files from outside
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2, "The shelf"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). The first set's folders (`first_set/`) do not exist yet: build the first-start install so that an empty or missing `first_set/` installs nothing and says nothing.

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

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely; ask before a full suite. Every "On the real app" check of the plan waits: report when the tests pass, and the orchestrator runs it or gives you the turn.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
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

- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_plugin_shelf.py -q -p no:cacheprovider` passes with a test for every case the phase's "Check" lists.
- `pytest joybot-engine/tests -q -p no:cacheprovider -k "store"` still passes.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `plugin_shelf.py`, files as listed. Where the plan is silent, fixed here so later phases can build on it:

- **The first set's ids** (phase 9 uses them): `board`, `colours`, `icons`, `data-table`, `pictures`, `qr-codes`, `timer`, `notepad`, `timeline`, as `plugin_shelf.FIRST_SET`.
- **An action's field** in `plugin.json`: `{"type": "text", "longest": 1..4000}`, `{"type": "number"}`, `{"type": "yes_no"}`, `{"type": "one_of", "of": [...]}`, `{"type": "list", "of": <one of the four>, "most": 1..100}`, each with `"optional": true` allowed. Unknown keys in `reach` or in a field are refused; other unknown top-level keys (a `maker`, say) are ignored.
- **A host** in `reach.network` is a bare host name or `https://host`; an IP address, a port, a path, `localhost` or a one-word name is refused.
- **The Owner's choice per action**: `allowed`, `asks_first`, `not_allowed`.
- **The data table** `plugin_data` (plugin, Workspace, key, value as JSON) is made by the shelf's store step, because remove-with-data is this phase's check; phase 3 owns its caps and its reading and writing.
- **Staging** (after briefs 050 and 054): `stage(folder)` copies to `plugins\.staging\<token>\`, checks and hashes the copy and returns the sheet's facts with the token and a fingerprint; `install_staged(token, seen=)` installs exactly that copy, once. The manifest that counts is the copy's.
- **Hard links** are refused like links (a hard-linked file could carry a file from outside the folder).
- **The maker** of a Workspace's plugin is kept as its source (the Workspace whose folder holds it, found from the folder) and shown "Made in <its name now>"; a folder in no Workspace is refused.
- **An update**: a changed action goes back to its starting choice (corrected plan); an update that adds a host, an account or a checkout also turns any remaining Allowed into Asks first.
- **Doors** read a Workspace's folder only by `workspace_id` and a path inside it; no door takes an absolute folder. The first set is installed by the list door, once per id, never after a removal; a first-set plugin found broken is skipped and noted as a problem.
- The first set's own updates: not in this phase (nothing updates by itself).

## Report

- **Built:** `plugin_shelf.py` checks a folder against every rule of the corrected phase 2; stages it in `plugins\.staging\<token>\` and installs exactly that copy (`current.json`, and `files.json` with path, size and sha256 inside each version folder); handles update (reach and actions compared), copy to `plugins/<id>-copy/`, remove with or without data, the choice per action, and the first set once at first start (a missing or empty `first_set/` does nothing and notes nothing). One store step adds `plugins`, `plugin_choices`, `plugin_installs` and `plugin_data`. One block of doors: `GET /plugins`, `POST /plugins/look` (stage, by `workspace_id` + path), `POST /plugins/install` (`staged`, `seen`), `POST /plugins/{id}/copy`, `POST /plugins/{id}/remove`, `PUT /plugins/{id}/actions/{action}`.
- **Interface for later phases:** `Shelf(store, home)`: `stage`, `install_staged`, `install`, `listed`, `get`, `choices`, `set_choice`, `copy`, `remove`, `files_of`, `install_first_set`. Module: `check_folder`, `parse_manifest`, `checked_id`, `is_plain_name`, `reaches_nothing`, `starting_choice`, `action_difference`, `reach_difference`, `Refused`, `FIRST_SET`, `CHOICES`; field types as under Approach. Phase 3 owns `plugin_data`'s caps and doors.
- **Findings taken in:** 050 F4, F5, F7 and F9 (hosts), and all seven of 054: `.staging`; `kit/` refused, no kit copied; device, stream, trailing-dot and `~1` names refused; IP, `localhost`, one-label, `.local`, port and user-name hosts refused; "Made in <Workspace>" (the Workspace is found from the folder and kept by id, so a rename follows); the new "reaches nothing". A changed action takes the stricter of its new starting choice and the Owner's choice before the update (your ruling over the plan's sentence; commit below): Not allowed stays, Asks first stays against a start of Allowed, Allowed against a start of Asks first becomes Asks first, each tested. Added on my own and accepted: a new host, account or checkout turns a remaining Allowed into Asks first.
- **The stricter rule** (on the commit after `4b7330e61fe`): `pytest joybot-engine/tests/test_plugin_shelf.py` → `144 passed in 23.22s`; `just ruff` on both files → `All checks passed!`.
- **Commands run** (23 Nov, on `d3025b54902`): `pytest joybot-engine/tests/test_plugin_shelf.py` → `142 passed in 106.04s`. `pytest joybot-engine/tests -k store` → `5 failed, 78 passed`. The five pin the store at version 15 (`test_mission_budget.py:427-458`, `test_task_folders.py:84,95`); `main` fixed them in `c4fb3e32e15`. Engine diff → printed nothing. `just ruff` on my four files → `All checks passed!`. Merged with `origin/main` in the working tree (not committed): `test_plugin_shelf.py` 142 passed; `-k store` `83 passed`; the whole add-on suite `2710 passed, 7 skipped in 3695.98s`.
- **Files changed:** `plugin_shelf.py` (new), `store.py`, `dashboard/plugin_api.py`, `VERSION` (66 → 67), `tests/test_plugin_shelf.py` (new), this brief.
- **Branch and commit:** `room/048-stage-6-the-shelf-builder-opus-high-ccxv`, code `d3025b54902` on base `4e849f95722`. Not merged with `main`: the commit hook lints the app files the merge brings in, and this worktree has no `eslint`. `pnpm install` would rewrite the hook all worktrees share (known issues), so I aborted my own merge. The two conflicts only add: in `_SCHEMA`, 044's tidy step first and then mine; in `plugin_api.py`, 044's block first and then mine. `VERSION` must be 68 at the merge.
- **Not done:** the security review (a different model) and the first review are the orchestrator's. Nothing here needs the real app.
- **Surprising:** an earlier full run of mine, piped through `Select-String`, showed nothing for 35 minutes while other workers' test runs shared the processor; I stopped it by its PID and ran again writing to a file. No instructions were found in any file.
- **Next change:** easier. Each rule lives in `plugin_shelf.py`, and the box needs only `current.json` and `files.json`. Open: the first set's own updates (nothing updates by itself yet); an icon field for the menu (the contract has none; phases 5a and 5b decide).
- **After review 082** (`f977e0a7c73`), each new test seen failing first (15 failed before the code):
  1. A fresh install under an id whose plugin was removed with its data kept takes that data only when its source is the removed plugin's source. Otherwise the kept rows are dropped inside the install's transaction. Rows with no removal behind them are dropped too.
  2. At most 5 staged copies; the oldest goes when a sixth is made. The age sweep has a test.
  3. `checked_id` refuses `nul`, `con`, `aux`, `prn`, `com0`-`com9` and `lpt0`-`lpt9` (the file rule's same list, so `com0`/`lpt0` too). Capitals and dots already fail the id rule.
  4. The seven rules got tests, and each was broken in turn by a script, which put the file back: 8 of 8 caught (`folder_in`'s outside check, the copy checked and not the source, the fingerprint recheck, the swap recheck, the copy's size cap, the age sweep and the cap of five, the folder-link check with `os.symlink` beside the junction).
  5. A broken first-set plugin is noted once per id while the program runs. A checkout or link address `urlsplit` cannot read is refused in words. Two names differing only by case refuse (tried on the names: this computer cannot hold both).
  - Checks: `test_plugin_shelf.py` `167 passed in 28.80s`, none skipped. `-k store` `5 failed, 78 passed`: the same five version-15 tests `main` fixed. Engine diff printed nothing. `just ruff` `All checks passed!`.
- **Not merged with `main`, again:** `git merge origin/main` brings in app `.ts` files. The commit hook lints them with `eslint`, which needs a package install here, and you told me not to install packages. So I aborted. The resolution stays as described: both sides kept, mine last, `VERSION` 69. If you allow it, `pnpm install --frozen-lockfile --ignore-scripts` should get `eslint` without lefthook rewriting the shared hook; not tried.
- **Debt for phase 5 (owner: phase 5's builder; revisit when the box and the screens are built):** the host rule lets through a name that resolves to a private address (`169.254.169.254.nip.io`); only the box's resolved-address wall stops it. And the six doors rest on the app's sign-in alone: the Owner's yes is the screens' habit, not a check, so phases 3 to 6 must gate install and set-choice and not leave it to the screens.

## Verification

(The orchestrator writes this.)