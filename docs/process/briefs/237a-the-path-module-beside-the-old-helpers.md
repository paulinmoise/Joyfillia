# 237a: the path module, beside the old helpers: no caller changes

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The one function every wall and net will ask
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main` (wave 24, `VERSION` 150, with brief 237's plan merged)
- **Approach first:** no. The approach is the approved plan: `docs/process/briefs/237-one-path-module-approach.md`, "Approach", parts 3, 4 and the row 237a of part 5. Build exactly that. Where the plan and the code disagree, stop and report

## Goal

Slice one of the path module (the Owner's direction of 27 November 2026, item 4; his yes to start it, the ledger, 27 November). Add `joybot-engine/addon/joybot/paths.py` with `where()`, `Where`, `Verdict` and `one_call()` as the plan's part 3 gives them, its own tests, and the three test files of part 4 that compare today's helpers with it. **No caller changes: no rule of Joyfillia behaves differently after this slice.**

Today's problem: nine helpers answer the same question differently. This slice does not fix that yet; it makes the fix provable. The next change gets easier: every later slice moves one module onto a function that is already measured against what it replaces. The rule belongs in `paths.py`; calls into Windows go through `system.py`.

## Read first

- The plan, whole: `docs/process/briefs/237-one-path-module-approach.md` (its inventory table is your list of helpers for the frozen copy)
- The ledger's entry and rulings of 27 November 2026; the ruling of 26 November that a guard change is run on Windows by the orchestrator before it is called reviewed
- `joybot-engine/addon/joybot/folder.py` (`_resolved`, `inside`, `long_form`, `_network`, `_one_look`, `READING_LIMIT`), `system.py` and the seam test in `tests/test_system.py`, `own_places.py` (`_unfiled`)
- `docs/process/known-issues.md`: "Three files still reach the system by themselves"; the Vault's share lookup (you do not fix it here; your module must never do it)

## In scope

- New: `joybot-engine/addon/joybot/paths.py`; `joybot-engine/tests/test_paths.py`, `path_oracle.py`, `path_spellings.py`, `test_paths_old_and_new.py`
- `joybot-engine/addon/joybot/system.py`: only the additions the plan names for 237a (file id, long name, final path of a file by name), with their tests in `test_system.py` added, none changed
- `joybot-engine/addon/joybot/VERSION` raised by one
- "Report" in this file

## Not in scope

Every caller and every existing helper (they stay word for word). Every existing test: `git diff --stat main -- joybot-engine/tests` may show only new files and added lines in `test_system.py`. The engine's folders. The app. Any dependency. Known issues, the ledger, the board.

## Constraints

- Windows is where this runs and you are on Linux. Every test that needs Windows is written to run there and skips elsewhere with a reason (`pytest.mark.skipif`, as `test_tool_lines.py` does). Do not guess Windows's behaviour into an assertion: where the plan says "read, not run" (its D5 to D12 and D14, steps 5, 6 and 10), write the test so that it **prints what Windows did** and asserts only what the plan's hard checks need. The orchestrator runs them on Windows and sends you the exact output.
- The module never opens a share, a drive mapped to one, a link that leads to one, or a device. It never reads a file's contents and never writes. It never raises: any error inside is `UNKNOWN`.
- `UNKNOWN` makes `allows()` false and `reaches()` true.
- No use of `os.path.isjunction`, `realpath`'s missing-path mode, or anything newer than Python 3.11.
- The frozen copy (`path_oracle.py`) is today's helpers copied word for word, each marked allow-list or deny-list from its caller. It says at its top that it is never edited.
- The two hard checks of part 4 have no exceptions list. If one fails, that is a finding: report it, do not weaken the check.
- Tests first: the old-and-new test and `test_paths.py` fail before `paths.py` exists.

## Threat note

A wrong `INSIDE` here will later let an Agent's action into Joyfillia's own files, another Agent's home or the Vault; a wrong `OUTSIDE` on a deny-list does the same. This slice ships no caller, so nothing can be reached through it yet; its job is to make such a fault visible before a caller leans on it. Abuse to think about while writing the generator: a spelling the old helpers refuse and the new one allows. The first hard check proves there is none in the generated set; it proves nothing about spellings the generator does not make, so say in the Report which kinds it makes and which it does not.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

From the root, with the tools active:

- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_paths.py joybot-engine/tests/test_paths_old_and_new.py joybot-engine/tests/test_system.py -q -p no:cacheprovider` passes on Linux (yours) and on Windows (the orchestrator's), with the count of generated cases and the table "newly refused, by kind of spelling" printed.
- Hard check 1 (nothing refused before is allowed now) and hard check 2 (ordinary work is not refused) pass with no exceptions list.
- `git diff --stat main -- joybot-engine/addon` shows only `paths.py`, `system.py` and `VERSION`; `git diff main -- joybot-engine/tests` removes or changes no existing line.
- `& $env:__HERMES_TEST_PYTHON -m ruff check joybot-engine` passes; the engine check prints nothing.
- The time of one `where()` call on an ordinary path and on the longest ordinary command's paths is measured by a test and printed.
- The Report (30 lines at most): the two questions; the kinds of spelling the generator makes and does not; each "read, not run" question of the plan with the test that will answer it on Windows.

## Stop and report if

- the same error or failed check comes a second time
- the plan's function cannot be built as written, or a hard check fails
- something outside the scope must be touched

## Report

- **Built:** `paths.where()` with `Where`, `Verdict`, `one_call()`; `system.py` gains `final_path_by_name`, `long_name`, `file_id`. No caller, no old helper and no old test line changed. Oracle: 12 helpers word for word (rows 2, 7, 15, 18, 20, 22, 24, 25, 29, 31, 34, 38), each allow- or deny-list. Not copied: name rules (9, 10, 13), handle checks (28, 30), low (41-43), inline holders (26, 27), 11, 12, 16, 19, 39, 40: no yes/no on (path, folder), or a handle only Windows has.
- **Read from the plan, not written in it (the orchestrator decides):** step 10's "every reading" is three readings of each text (as written, Windows's letters, links followed). INSIDE needs each inside the same reading of the folder; OUTSIDE needs none inside any. Without that, hard check 1 fails against the text-only helpers. Cost: a Workspace's path written by the other name of a linked folder is UNKNOWN. Added to match today's hold, so hard check 1 holds: a `..` after a part that is not a folder that is there, or a trailing separator on what is not a folder that is there, is UNKNOWN. Two more: on Linux a backslash is also read as a separator, as today's helpers split it; a junction to `\\?\Volume{…}` cannot be opened.
- **Commands run (Linux, Python 3.14.7 as `__HERMES_TEST_PYTHON`):** the Done-when pytest: `148 passed, 18 skipped in 27.80s`; it printed "20000 generated cases (seed 237), 12 old helpers", "hard check 2: 907 ordinary places; 0 refused now that the hold allows; 8 refused by the hold before too" (`sed 's/a/b/'`, `perl -ne 'print if /x/'`: program text, shown), the table (newly refused 4821 of 19989; unknown 7193), "one where() on an ordinary path 0.096 ms; the ordinary line with the most places (12) against its Workspace, the Vault and the data folder, in one call: 1.696 ms". Python 3.11: `60 passed, 11 skipped`. `ruff check joybot-engine`: `All checks passed!`. Engine check: prints nothing. `git diff --stat main -- joybot-engine/addon`: `VERSION`, `system.py` (+69), `paths.py` new; `-- joybot-engine/tests`: `test_system.py | 69 +++`, no line removed, the four new files. Red first: both new files `ERROR` at collection with `paths.py` moved aside. Whole add-on suite (once, Linux): `234 failed, 11895 passed, 241 skipped, 39 errors in 1344.17s`. The same 273 ids on a clean `main` worktree: `225 failed, 9 passed, 39 errors` (the vault files, the team and plan doors: this sandbox, not this work). Of the 9, seven are flaky on `main` itself (3 then 4 of 7 fail on reruns there); one is mine, below.
- **Generator makes:** case (upper, lower, swapped, `ſ`, `K`, `ı`, `ẞ`, `K`), both slashes, mixed, doubled, trailing separator, `.`; `\\?\`, `\??\`, `\\.\`, `//?/`, `//./`, `\\?\UNC\localhost`; shares of this computer (localhost, 127.0.0.1, its name, forward slashes); `file:`, `file:///`, `file://localhost/`, `%xx`, a host, `file://C:/`; trailing dots, spaces, both, per part; `::$DATA`, `:s`, `::$INDEX_ALLOCATION`; blank parts, a blank first part, blanks at either end, `...`, `.. `; six device names at the end and in the middle; a missing tail, a `~1` name in it; relative from W, D and the root, with and without a base; `C:x` from each drive, `\x`, `/c/`; links out, into the Vault, back in, dangling, in from outside, to a share; `..` through links; on Windows a short name and a `subst` drive; then pairs of kinds, seeded.
- **It does not make:** hard links; a mapped network drive; a far host (never written); IPv6 shares (`0--1.ipv6-literal.net`); case-sensitive Windows folders; mounted folders; Unicode normal forms (NFC/NFD), zero-width and bidi signs; variables, `~`, `%X%` (the callers' readings); paths over 260 signs; symbolic links on Windows without the right to make them (junctions only); relative link targets; three kinds at once.
- **Read, not run, and the test that answers it on Windows (each prints what Windows did):** D5, step 6: `test_windows_tells_d5_and_step_6_trailing_dots_spaces_and_streams`; D6, D7, D8, step 5: `test_windows_tells_d6_d7_d8_and_step_5_shares_of_this_computer` (asserts the module never opens a share); D9: `test_windows_tells_d9_a_part_of_dots_and_blanks`; D10, step 10: `test_windows_tells_d10_and_step_10_its_case_table`; D11: `test_windows_tells_d11_short_names`; D12: `test_windows_tells_d12_what_realpath_does_with_a_prefix`; D14: `test_windows_tells_d14_a_drive_relative_name`. The once-facts (8.3, `mklink /D`, `\\localhost\C$`, a free letter, this Python): `test_windows_tells_the_facts_of_this_computer`. `subst`: `test_on_windows_a_subst_drive_reaches_the_folder_it_stands_for`. Time on Windows: `test_on_windows_one_ordinary_path_takes_little_time` and the old-and-new timing test. Expect `test_paths_old_and_new.py` to take a few minutes there (25 s here).
- **Files changed:** `addon/joybot/paths.py` (new), `system.py`, `VERSION` 151; `tests/test_paths.py`, `path_oracle.py`, `path_spellings.py`, `test_paths_old_and_new.py` (new), `test_system.py` (added only). **Branch and commit:** `room/237a-the-path-module-beside-the-old-help-8abw`, `7179d336a6`, then this Report.
- **Stopped, for the orchestrator:** `test_tool_lines.py:1097` asserts `VERSION == "150"`. The brief asks for `VERSION` raised by one, and for no existing test line changed: both cannot hold. Left as the brief says (`VERSION` 151, that test untouched, so it fails). The one-line change to `"151"` is yours to allow.
- **Not done:** nothing run on Windows. `agent-skills:security-and-hardening` is not installed in this sandbox, so it was not loaded.
- **Surprising:** on Python 3.11, 10 tests of `test_system.py` fail on `main` (D15, `os.path.isjunction` in `system.is_link`); on 3.14 they pass. On Windows the oracle's copies open shares of this computer, as today's helpers do; the generator writes no other host. No instruction found in any file.
- **1. Today's problem:** not yet fixed, by design: no caller moves. It is now provable: one function, measured against 12 of today's helpers over 20,000 spellings, with both hard checks passing on Linux.
- **2. The next change:** easier: each slice moves one module onto a function already measured against what it replaces. Debt: `paths.py` reads `folder.READING_LIMIT` and `folder._remote_drive` (GetDriveTypeW) lazily, and `_remote_drive` is not on the plan's list for `system.py`; owner 237d, which moves folder's `ctypes`. `_unfiled` has two copies until 237c.
- **Send-back 1 (Windows: 2 failed, 2 errors), what changed in `where()`:** on Windows a part with a stream (`::$INDEX_ALLOCATION`, `:s`, `::$DATA`) or ending in a dot or a space is now UNKNOWN "cannot be read" (D5 run: `vault.\k` is the Vault, `vault \k` is not; one rule beats guessing which part Windows trims). `C:x` is now always UNKNOWN "a drive-relative name": D14 run showed `C:file.txt` read as `C:\file.txt`, not from the base, so the plan's step 4 ("only from a base on that drive") is wrong on Windows and the old helpers' join had the same hole. Tests changed to match: the stream-is-inside test became `..._a_stream_or_a_part_ending_in_a_dot_or_a_space_cannot_be_told`; the drive-relative test became `..._is_never_told`; new `test_on_windows_a_blank_first_part_from_a_base_cannot_be_told`.
- **Send-back 1, the tests:** the long parameter has short ids (`too long`: the id goes into `PYTEST_CURRENT_TEST`, capped at 32,767 on Windows). D6 now accepts UNKNOWN "a device" for `\\.\C$…` as well as "another computer"; "never opens a share" stays. Hard check 1 now prints its failures counted by kind of spelling.
- **Rule for slices 237b to 237d (the orchestrator accepted it, send-back 2):** a caller that trims a value asks `where()` of it as given and trimmed. A deny-list refuses when either answer reaches; an allow-list allows only when both allow. Hard check 1 asks the same way (`World.given`): the frozen vault code judges the value and the untrimmed value made whole, and the four ` \joybot\vault` failures were `where()` given only the trimmed `\joybot\vault` (the root of drive C).
- **Send-back 1, run on Linux, Python 3.14.7:** Done-when pytest `154 passed, 18 skipped in 28.90s` (20000 cases; hard check 2: 0 refused that the hold allows; newly refused 4821 of 19989). Python 3.11: `66 passed, 11 skipped` three times; once before that the run ended in a `RecursionError` with no summary line, not seen again. ruff: `All checks passed!`; engine check: nothing; addon diff: `VERSION`, `paths.py`, `system.py`; no test line removed. Not run on Windows: only 40 of the 211 failures were in the output, so other kinds may remain; the new count by kind will name them. The VERSION pin is left as you said.
- **Send-back 2:** `file://C:/…` was UNKNOWN because the stream rule met the `file:` of the address read as a name. Its special case (that reading judged as written) is undone by the ruling below. Its Linux simulation test stays, now asking each reading.
- **The ruling of 27 November (third Windows run), built:** `where(..., address=)` is `"never"` (the default), `"always"` or `"either"`; any other value is UNKNOWN. Never: a `file:` text is UNKNOWN "cannot be read" on every system. On Linux it is not read as a plain name, because then `W/file:/…` would be INSIDE and the ruling's twin test says never INSIDE: the stricter of the ruling's two sentences. Always: only the path the address names. Either: as a name, as the path it names and as what follows `file:`, with the strict rule.
- **Which helper got which value (`path_oracle.py`, each with file and line, read on 1ae6f18a9e; no copied block changed):**
  - **never:** `folder.inside` (the file tools' named paths, guard.py:1011-1013; a line's words, actions.py:862-867); the hold (a line's places go to its programs, folder.py:1479); `handed._inside` (a script its shell opens, handed.py:1052); `history_watch._within` (a git pointer, history_watch.py:250); `history._within` (a `gitdir:` target, history.py:1291-1299); `history.leads_outside` (a name git lists); `stand._within` (`sys.path`, the temp folder, stand.py:142, :185); `files._inside` (the Owner's doors, files.py:73, :95); `plugin_shelf.folder_in` (the shelf's door, plugin_shelf.py:1835). Why: the engine's file tools "know no `file:` and join it as a name" (own_places.py:848-849), and no program, git or import decodes one.
  - **either:** `vault.holds` (`tool_refusal` reads every field of every tool, vault.py:439-471); `own_places.Places.inside` (an address as itself, as the path it names and as what follows, own_places.py:846-856).
  - **always:** `plugin_shelf.preview_refusal` (`_preview_targets` decodes every `file:` text, plugin_shelf.py:1982-1990).
  - No caller fitted none of the three.
- **Tests:** the file-address test now asks `"always"` (INSIDE with or without a base, `%20` read as the space, `Path.as_uri()` of a new file), and an address elsewhere is OUTSIDE. Its twins: `..._never_inside_when_it_is_never_decoded` (UNKNOWN or OUTSIDE, on every system) and `..._read_either_way_is_judged_both_ways` (INSIDE on Linux with a base; UNKNOWN on Windows, the stream rule). Also new: an unknown `address` value is UNKNOWN. Hard check 1 asks each helper's value, nothing else changed. Hard check 2 adds three addresses of files in W (`as_uri()` of `file.txt` and of a new `sub/new picture.png`, and `file://` with the path), each allowed for the "always" helper; for "either" it prints the refusals: 2 of 3 for each, on Linux (the `%20` forms).
- **Run on Linux, Python 3.14.7:** Done-when `162 passed, 19 skipped in 28.95s`; both hard checks pass; newly refused 4954 of 19989 (was 4821: "never" now refuses `file:` texts). Python 3.11: `74 passed, 12 skipped`. ruff passes; the engine check prints nothing; the add-on diff is still only `VERSION`, `paths.py`, `system.py`. Red first: the new tests failed with `TypeError` (no `address` keyword). Not run on Windows.

## Verification

(The orchestrator writes this.)
