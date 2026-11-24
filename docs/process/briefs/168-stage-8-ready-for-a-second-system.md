# 168: Ready for a second system (stage 8, phase 3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. An inventory and one seam; no behaviour changes on Windows
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3. Ready for a second system** of `docs/plan/stage-8-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-8-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Stage 7's phase 7a (the identity check, brief 074) is on `main`. Start with the inventory (a list in your Approach: every Windows-only call of the add-on, its file and line, and which five at most this brief moves behind `system.py`); the rest is named for later briefs. The Vault's seam is not yours (`vault.py` is stage 5's, being merged now: do not touch it). Other builders change `guard.py`, `history.py` and `folder.py` on branches not yet on `main` (briefs 129, 146, 147): do not move callers in those three files; list them for later. If `docs/engineering/stage-8-ground.md` does not exist, the plan and the design are your ground.

The two questions. Today's problem: this part of stage 8 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-8-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-8-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-8-ground.md`: where things are today, with line numbers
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
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- Never commit with the hook off, a docs commit included. In the cloud the hook's tools come from `scripts/run-in-hermes-env`; if the hook cannot find its linter, put the test environment's ruff on PATH and commit again.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report

## Done when

- The phase's "Check", what Linux can run of it: `pytest joybot-engine/tests/test_system.py`; the whole add-on suite compared with `origin/main`'s in the same place (nothing fails that passes there); `node joyfillia-release/check-identity.mjs` for both halves; the updater test for the Mac strategy. What only Windows can show is listed for the orchestrator. `VERSION` 102.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase is followed as written; no departure from its owner module (`system.py`), files or check. Where it is silent:

- **Inventory** of the add-on's Windows-only calls (file:line as on `main` at `c117a73337`). Five moved behind `system.py` by this brief; the rest named for later briefs.

  | # | Where | What | Moved to |
  |---|---|---|---|
  | 1 | `plugin_link.py:419` | git told to use Windows' own TLS (`http.sslBackend=schannel`) | `system.is_windows()` |
  | 1 | `plugin_link.py:501-512` | end git and all it started: `taskkill /T /F`, else `killpg` | `system.end_tree` |
  | 1 | `plugin_link.py:575` | start git in a group of its own (`CREATE_NEW_PROCESS_GROUP` / `start_new_session`) | `system.own_group_kwargs` |
  | 2 | `library.py:396-417` | the trust lock: `msvcrt.locking` / `fcntl.flock` | `system.try_lock`, `unlock` |
  | 3 | `health.py:502-509` | a folder's short 8.3 form, `GetShortPathNameW` | `system.short_path` |
  | 4 | `plan.py:365-367` | no console window (`CREATE_NO_WINDOW`), two callers | `system.hidden_window_kwargs` |
  | 4 | `plan.py:570` | `os.name == "nt"` (`_on_windows`, which the tests patch, stays as a name) | `system.is_windows` |
  | 5 | `plugin_shelf.py:1855-1913` | where an open file or folder really is: `GetFinalPathNameByHandleW`, `CreateFileW`, `msvcrt.get_osfhandle` (`_file_final_path`, `_folder_final_path` stay as names, the tests patch them) | `system.final_path_of_file`, `final_path_of_folder` |
  | later | `folder.py:174-186` | `GetLongPathNameW` (`long_form`); `:619`, `:1395` the drive of a bash path | brief 147's file: after it. `system.long_path` |
  | later | `history.py:105-106, 134` | the same `taskkill` and process group as #1 | brief 146's file: `end_tree`, `own_group_kwargs` exist for it |
  | later | `guard.py` | no call of its own found (its link and junction checks use `os.path.isjunction`, false off Windows) | brief 129's file: nothing to move yet |
  | later | `low.py` (about 120 lines: `icacls` 276-317, `SetNamedSecurityInfoW` 351+, impersonation 416-444, token and integrity 513-650, TCP table 593-613, restricted token 687-735, `CreateProcessAsUserW` 741-791, `os.name` 103, 458, 467, 791, `LOCALAPPDATA` 116) and `dashboard/plugin_api.py:190` (`_below_medium`) | Windows' Low integrity level | phase 4 ("commands with less permission"): its own brief, one counterpart per system |
  | later | `plan.py:220-283, 349, 560-566, 734` | the starter is a `.cmd` file written for `cmd.exe`'s quoting; codex's `[windows] sandbox` setting | phase 4 ("a starter script") |
  | later | `handoff.py:25`, `health.py:118`, `outside.py:78`, `live.py:157`, `folder.py:492` | the program suffixes `.exe .cmd .bat .ps1 .com` | a data rule: `system.program_suffixes()` when a caller needs the Mac's (none) |
  | rule, not a call | `outside.py:73-389`, `folder.py:446, 554-585, 1236, 1332` | PowerShell and `%USERPROFILE%` words in a command line | stay: they read what a command says, on any system |
  | rule, not a call | `store.py:765`, `plan.py:157` | `ntpath.isabs or posixpath.isabs`; `PureWindowsPath` | stay: pure path rules that run anywhere; tested for Mac paths in `test_system.py` |

- **Interface** (fixed names, in `system.py`'s docstring): `current()`, `is_windows()`, `is_mac()`, `own_group_kwargs()`, `end_tree(process, timeout_s)`, `hidden_window_kwargs()`, `try_lock(fd)`, `unlock(fd)`, `short_path(path)`, `final_path_of_file(handle)`, `final_path_of_folder(folder)`. An answer that says "could not tell" is `None` or `False`, never a guess. `current()` reads Python's two names in one place (`_names()`), so a test can be any system.
- **No behaviour change on Windows.** The callers keep the names the existing tests patch. Off Windows: `hidden_window_kwargs()` gives `{}` where `plan.py` gave `{"creationflags": 0}` (the same call); `end_tree` ends a group only when the program leads its own (it never ends this program's own group); `try_lock` says `False` for a computer that cannot lock a file instead of waiting out the time.
- **The seam holds by a test**, not by a promise: `test_system.py` fails when any file but `system.py` and the named `LATER` files reaches a system by itself, so a new Windows-only call goes behind the seam or is named for a brief.
- **Build config:** the Mac half of `electron-builder.config.cjs` already carries Joyfillia's names (stage 7): bundle names, disk image title, scheme, the feed through `publicUrl`. This brief marks the two places that were unmarked (`mac.publish`, the disk image's artwork) and puts the Mac half into `check-identity.mjs`: the config loaded as on a Mac, for both variants, test and release. The updater test for the Mac strategy is `electron/updater/joyfillia-mac.test.ts`.
- **VERSION** is 102, as "Done when" says (`main` has 91); the orchestrator renumbers at the merge.

## Report

Code commit `9c2b1fd13c` (merged with `origin/main` at `36ee168c0e`: `05815538b1`). Cloud, Linux. Tier 2, turn-based, test-first. Node 26 and pnpm 12 came from `./activate`; `pnpm install --frozen-lockfile` took 14 s.

- **Built.** `system.py`, the one seam. Interface, fixed names: `current()`, `is_windows()`, `is_mac()`, `own_group_kwargs()`, `end_tree(process, timeout_s)`, `hidden_window_kwargs()`, `try_lock(fd)`, `unlock(fd)`, `short_path(path)`, `final_path_of_file(handle)`, `final_path_of_folder(folder)`. "Could not tell" is `None` or `False`, never a guess, so a caller refuses. A Mac counterpart (phase 4) is added in this file; no caller changes. Inventory and the list for later briefs: "Approach".
- **Five callers moved:** `plugin_link.py` (end tree, own group, TLS setting), `library.py` (trust lock), `health.py` (short path), `plan.py` (no window, `_on_windows`), `plugin_shelf.py` (final path of a handle and a folder). The names the existing tests patch stay. No existing test changed.
- **Not moved, listed for later:** `history.py` (taskkill, group: brief 146), `folder.py` (long path: 147), `guard.py` (no call of its own; 129), `low.py` and `dashboard/plugin_api.py` (phase 4), the `.cmd` starter in `plan.py` (phase 4).
- **The seam holds by test:** `test_system.py` fails when a file outside `system.py` and the named `LATER` files reaches a system by itself.
- **Build config:** the Mac half already had Joyfillia's names (stage 7). I marked `mac.publish` and the disk image artwork `JOYBOT:`, and put the Mac half into `check-identity.mjs` (config loaded as on a Mac, both variants, test and release, the engine's feed variables set on purpose). Seen failing when a release took the engine's feed (mutation, undone).
- **Updater:** `electron/updater/joyfillia-mac.test.ts`: a release-stamped Mac strategy ignores `config.yaml`'s feed and uses its stamp; a stamp with no feed makes no strategy. It passed at once: the rule is stage 7's; this proves it for the Mac.
- **Checks, real output this session:** `pytest test_system.py`: `35 passed, 4 skipped`. `check-identity.mjs`: `check-identity: all checks passed`. vitest (4 updater files): `Tests 22 passed (22)`. `ruff check joybot-engine`: `All checks passed!`. `pnpm run typecheck` and eslint on my files: clean. Engine diff against `v0.23.1`: prints nothing. VERSION 102 (main: 91).
- **Whole add-on suite, same machine:** mine `21 failed, 5658 passed, 120 skipped`; `origin/main` `14 failed, 5630 passed, 116 skipped`. The failures are the git, junction and `cmd` tests of Linux. The sets differ in `test_history_copies.py` and `test_team_api.py`, but `origin/main` differs from itself between two runs of those two files (11 and 11 failures, different tests), so they flip. None of them calls code I changed. The three tests that touch my files (`test_plan_board_path` unreadable-folder, two `test_plugin_shelf` junction ones) fail identically on `main` (`cmd` is not here).
- **Not done (only Windows can show it; the orchestrator runs these):** in `test_system.py`, the four `windows_only` tests: a launcher and its child ended by `taskkill`, a file and a folder's real path from a handle, a junction followed, a short form naming the same folder. Also the add-on suite on Windows.
- **Surprising.** (1) Mac gap, not mine to fix: `folder._spelled` (folder.py:70-77) folds no case, and a Mac disk is case-insensitive by default: `inside("/users/alice/jf/x", "/Users/Alice/JF")` is `False`. A fence that asks "is this inside the data folder" is passed by a different spelling on a Mac. Needs a seam (`system.same_spelling`) once brief 147 lands, before phase 4. (2) The disk image background and volume icon, and `assets/icon.icns`, are still the engine's artwork: the Owner's to give. (3) `just ruff` could not find its linter in the cloud; I put the test environment's ruff on PATH, hook on.
- **Debt:** none taken. The `LATER` list in `test_system.py` is the owner of what is left; each entry names its brief.
- **Answers.** Today's problem: this part did not exist; now five Windows-only parts sit behind one seam and the rest is named. The next change: phase 4 adds a Mac line beside each function; the callers are done.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the tenth wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,968 passed; the whole add-on suite 6,332 passed and 2 failed, both in brief 168's new `test_system.py` and both faults of joining (the Vault's file was not on the seam test's list; a Mac path through the store cannot keep its form on Windows): fixed in the test file, run again, 64 passed and 5 skipped; platform tests 42 in 26 as `main` that hour. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform, no key. On `main` as `9baaebc5a04`, add-on 104. Not run: the real app (round 4 is owed).
