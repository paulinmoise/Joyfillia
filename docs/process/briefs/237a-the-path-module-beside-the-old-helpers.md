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
- **Send-back 1:** on Windows a part with a stream or ending in a dot or a space is UNKNOWN "cannot be read" (D5 run: `vault.\k` is the Vault, `vault \k` is not); `C:x` is always UNKNOWN (D14 run: `C:file.txt` was read as `C:\file.txt`, not from the base; the plan's step 4 was wrong on Windows). The long parameter got short ids (`PYTEST_CURRENT_TEST` is capped at 32,767 signs); D6 also accepts "a device" for `\\.\C$…`.
- **Rule for slices 237b to 237d (the orchestrator accepted it, send-back 2):** a caller that trims a value asks `where()` of it as given and trimmed. A deny-list refuses when either answer reaches; an allow-list allows only when both allow. Hard check 1 asks the same way (`World.given`): the frozen vault code judges the value and the untrimmed value made whole, and the four ` \joybot\vault` failures were `where()` given only the trimmed `\joybot\vault` (the root of drive C).
- **Send-back 2 and the ruling of 27 November, built:** `where(..., address=)` is `"never"` (default: a `file:` text is UNKNOWN on every system, so never INSIDE on Linux either), `"always"` (only the path it names) or `"either"`; any other value is UNKNOWN. The special case of send-back 2 is undone. Twin tests for each value; hard check 1 asks each helper's value.
- **Which helper got which value (`path_oracle.py`, each with file and line, read on 1ae6f18a9e; no copied block changed):**
  - **never:** `folder.inside` (the file tools' named paths, guard.py:1011-1013; a line's words, actions.py:862-867); the hold (a line's places go to its programs, folder.py:1479); `handed._inside` (a script its shell opens, handed.py:1052); `history_watch._within` (a git pointer, history_watch.py:250); `history._within` (a `gitdir:` target, history.py:1291-1299); `history.leads_outside` (a name git lists); `stand._within` (`sys.path`, the temp folder, stand.py:142, :185); `files._inside` (the Owner's doors, files.py:73, :95); `plugin_shelf.folder_in` (the shelf's door, plugin_shelf.py:1835). Why: the engine's file tools "know no `file:` and join it as a name" (own_places.py:848-849), and no program, git or import decodes one.
  - **either:** `vault.holds` (`tool_refusal` reads every field of every tool, vault.py:439-471); `own_places.Places.inside` (an address as itself, as the path it names and as what follows, own_places.py:846-856).
  - **always:** `plugin_shelf.preview_refusal` (`_preview_targets` decodes every `file:` text, plugin_shelf.py:1982-1990).
  - No caller fitted none of the three.
- **Review 242, finding 1 (`C|`):** `_FILE_DRIVE` takes `[:|]` and writes `:`, for `file:///C|/`, `file://C|/` and `file:C|/`, and for what follows `file:`. Found with it: elsewhere than Windows, `file:///C:/x` was read as `C:/x` from the base; it is now `/C:/x` from the root, as `unquote` gives it. Generator: new kind `file:///C|/` (Windows). Failed first: `test_on_windows_a_drive_written_with_a_bar_in_a_file_address_is_the_drive` (4 cases, simulation) and `test_elsewhere_a_drive_in_a_file_address_is_a_name_of_the_root`. On Windows: `test_on_windows_a_file_address_with_a_bar_drive_names_the_file` (W1, prints `url2pathname`).
- **Finding 2 (links in links):** `MOST_HOPS` (40) now counts every link of one reading, however deep, as the Linux kernel does; past it, UNKNOWN "too many links". The clock is read at each part `_follow` walks (`_tick`), so kept lookups cannot spin past it. Failed first: `test_links_inside_links_are_answered_in_time_and_never_outside[24]` (killed after 30 s; now 0.6 ms, UNKNOWN "too many links"; `[2]` INSIDE) and `test_the_clock_is_read_while_links_are_followed_even_when_each_lookup_is_kept`. Junctions on Windows, links elsewhere.
- **Finding 3 (`either`):** the address is read as a name only when a part climbs (`..`, or dots and blanks only), as `own_places._unfiled_forms` does; otherwise as the path it names and as what follows `file:`. On Windows what follows (`/C:/x`) has its drive read as the decoder reads it. This is my reading, not run: `\C:\x` names nothing else, so reading it as `C:\x` adds a strict reading and hides none. `test_windows_tells_how_it_opens_the_raw_readings_of_a_file_address` prints what Windows opens. Hard check 2 now asserts, for each helper marked "either", that the three addresses of files in W are OUTSIDE of its folder. Failed first: the simulation test (`either` was UNKNOWN). On Linux the Vault test passed before the change; it is a Windows finding.
- **Finding 4 (above):** built, about 25 lines and 15 of tests: `paths.above(path, folder, *, base=None, address="never")`, the same readings and verdicts, containment turned round, and the path's own file number against the folder's chain. UNKNOWN reaches. Failed first: `test_above_says_whether_a_path_is_a_folder_above_that_folder`. Not in the oracle: `vault.holds` with `walks` is still not asked (for the slice that moves it).
- **Finding 5 (separator):** `_final` joins the tail with one separator, also below a drive's root. Failed first: `test_on_windows_a_part_below_a_drives_root_is_joined_with_one_separator`. On Windows: `test_on_windows_a_new_file_on_a_drive_laid_on_the_vault_reaches_it` (W3, `subst`).
- **Note (`bool`):** `bool(Where)` raises `TypeError`. Failed first: `test_a_where_cannot_be_asked_as_true_or_false`.
- **Run on Linux, review round:** Done-when `174 passed, 21 skipped in 28.49s` (Python 3.14.7); both hard checks pass; newly refused 4954 of 19989. Python 3.11: `86 passed, 14 skipped`. ruff passes; the engine check prints nothing; the add-on diff is still `VERSION`, `paths.py`, `system.py`; no copied block of the oracle changed. Not run on Windows.
- **Fifth Windows run (1 failed, my own expectation):** `test_a_file_address_read_either_way_is_judged_both_ways` now expects UNKNOWN for `Path.as_uri()` with `"either"` on every system (what follows `file:` keeps `%20` on Windows too); nothing else changed.

## Verification

(The orchestrator writes this.)

27 November 2026, by the orchestrator, on Windows, the branch joined on `main` in the verification checkout. Six Windows runs in all; two send-backs, one stepping-in (the ruling on `file:` addresses, the ledger), two review rounds (briefs 242 and 243).

- **The Done-when files on the final join** (`087ff82b84`): `test_paths.py`, `test_paths_old_and_new.py`, `test_system.py`: 179 passed, 16 skipped. Both hard checks hold: nothing an old helper refused is allowed, and of 925 ordinary places and 3 file addresses none is newly refused.
- **The whole add-on suite on the join:** 12,344 passed, 92 skipped, 2 failed in 2 h 10 min. Both failures pass alone and neither touches the module, which nothing calls yet: `test_plan_board_task` (the small server, the known clock-bound one) and `test_health` `test_the_key_check_holds_when_the_engine_removal_lets_a_key_through` (`assert 4 == 2` inside the whole run only; now in known issues).
- **Ruff:** all checks passed. **The engine check:** prints nothing.
- **The diff read:** the add-on changes `VERSION` (151), `paths.py` (new) and `system.py` (69 lines added) only. No test line that was on `main` is removed, but for the `VERSION` pin in `test_tool_lines.py:1097`, which I changed from 150 to 151 at the merge. No dependency, no key, no debug code.
- **Review 242** blocked on two findings; I reproduced both on Windows (a drive written `C|`; links inside links: 1.77 s at 16 levels). The builder fixed them; on Windows the `C|` address is INSIDE and 16, 20 and 24 levels answer UNKNOWN at once. **Review 243:** pass with should-fix; its two deciding cases, run on Windows, do not block.
- **Times on Windows:** about 1 ms for one question, 10 ms for the busiest ordinary line.
- **Not done:** nothing asks the module yet, so nothing is seen on the real app. Open for the next slices: known issues, "The path module before its callers move" and the three spellings found by review 243.

Merged to `main`.