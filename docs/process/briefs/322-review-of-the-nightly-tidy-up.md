# 322: review of the nightly tidy-up (brief 321)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a security review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/main`; the work under review is `origin/room/321-the-nightly-tidy-up-opus-high-4ezp`
- **Approach first:** no

## Goal

Say whether the change of brief 321 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/321-the-nightly-tidy-up-opus-high-4ezp:docs/process/briefs/321-the-nightly-tidy-up.md`
- The diff: `git diff origin/main...origin/room/321-the-nightly-tidy-up-opus-high-4ezp -- joybot-engine`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- The job runs unwatched every night. Can anything an Agent can write (a file in a Workspace, a Memory, a setting, the script's own copy in the data folder, the lock file, an environment variable) make it run other code, run for another Company, run twice at once, or never run again?
- The installer: placing twice, an older job, `--remove-night`, an engine part that is missing. The guard that places a job only when `HERMES_HOME` is the folder being installed: can it be fooled (a link, a different spelling of the same path, a trailing separator, case on Windows), and what happens then?
- The night counted from 03:00 to 03:00: the catch-up, a clock that moves (daylight saving, a changed clock), two engines.
- Exact copies of a Memory are deleted for real (the design's choice 12): can two Memories that are not the same to a person be taken for exact copies (signs that do not show, case, spaces, different layers or Workspaces, different authors)?

- For each road in the brief's Threat note: is it really closed? Try to break it with a probe or a test of your own (do not commit it; describe it so it can be repeated).
- The code standard: which rules of part 3 does the diff break; did a debt of part 5 grow; does the rule have one owner.
- The tests: do they fail without the behaviour; do they go through the public door; was any existing test weakened.
- Secrets, logs (kinds and counts only), words a person reads (plain, no other product named).

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

**Pass with should-fix.** No hole found that loses data outside the design or runs other code. Four things should be fixed; the first two before the app ships.

1. **An Agent can stop the job for good, and the installer never starts it again.** `loops.py:143` lets `pause` and `cancel` through with no card. The first Agent's home is the data folder, so its `cronjob_manage` reaches this job. `install.py:96` (`_as_placed`) ignores `enabled` and `state`. `install.py:238` stops `--if-needed` early, so `place_night` runs only on a version raise. Shown with `/tmp/probes/pause.py`: place, then `cronjob(action="pause", job_id=...)` returns success, `enabled False`, `state paused`; `place_night` again says `already placed`. The Approach's risk 3 ("it cannot edit this job") is wrong for that Agent and was not checked. Smallest fix: `_as_placed` also needs `enabled` and not paused, `place_night` resumes the job, and `install_if_needed` calls `place_night` on every start. Also `NIGHT_NOT_PLACED` (line 75) says "the next install tries again", which is false on an up-to-date add-on.
2. **A wrong clock stops the night for years.** `tidy_night.py:63` skips when `last.night >= night`. Probe: run at 2099-01-01, add copies, run at 2026-12-16: returns `''`, nothing merged. Fix: skip only when `last.night == night`.
3. **Exact copies on different pages are merged.** `tidy.py:82` (`_place`) is layer and Workspace only; a Memory has a `page`. Probe: "Flour comes on Mondays" on pages "Suppliers" and "Opening hours": one run gives `Merged 1 copy`, and the second page loses it, deleted for real. Design choice 12 says "one layer and one Workspace", so this is a gap in the design, not in the diff; but this change is what turns it on. Fix: add `memory.page` to `_place`, with a test.
4. **A run that cannot start is silent.** `tidy_night.py:57` and `:68` return `""` with no note when the lock is held, when the computer cannot lock a file, or when the store is missing or is not the one. A lock held for good (nothing but this script takes it) looks the same as a quiet night. Fix: note the kind (`note_problem`) when `try_lock` fails and `StoreNotTheOne` is raised.

**Notes (not blocking).** Exact-copy test `same_words` is not transitive: "Ship Friday", "Ship Friday?", "Ship Friday." all merge into the unsigned one (probe B). A capital after a word with a dot inside ("Mr. bill") counts as the same. Both are small and kept memory has the same words. `scripts/` is first on the script's `sys.path` (no `-I`); only the Owner writes it. `test_tool_lines.py:1097` pins VERSION `161`, so the suite is red at 162; the orchestrator must set it at merge (the builder reported it). The brief's "listed" is met by a count only; the Owner approved that (choice 12).

**Roads of the Threat note.** No input from an Agent-writable file: closed (the script reads only its own folder's parent and `plugins/joybot`; `scripts/`, `plugins/`, `joybot/` are OWN or SECRET in `own_places`; no environment variable is read). Only `tidy.run`: closed. Two at once: closed by the lock, except finding 4. Home guard (`_engine_is_home`): not fooled by a trailing slash, `/./`, a link either way, or a profile folder as the home (probe `/tmp/probes/home.py`: True, True, True, True, False for another folder, True); Windows case not run (`resolve` and `Path` equality). Night 03:00 to 03:00 is right across DST by wall clock; the zone case is the builder's own note.

**Standard.** Rules 1 to 5, 17 to 19, 28, 29, 32 kept. Debt 10 rose by one place (`install.py:87` imports `hermes_cli.profiles` inside a `try`; no test holds the list, no row in foundations yet, said in the builder's Report). No existing test weakened; scope kept (the brief file only gained its Report).

## Verification

Ran (Python 3.12.16, SQLite 3.55.0, venv from `uv`): `pytest joybot-engine/tests/test_install.py joybot-engine/tests/test_tidy_night.py -q -p no:cacheprovider`: `23 passed in 3.77s`. `test_tool_lines.py -k version`: 1 failed (the `161` pin). Probes in `/tmp/probes/` (`pause.py`, `merge.py`, `home.py`), not committed; repeat with `python -I` and the engine on `sys.path`. Not run: the full suite (the builder's 19 failures are the Git-copy files and the pin), the real app, Windows, a real 03:00 tick or catch-up, a changed zone.

## Verification (the orchestrator)

14 December 2026, the orchestrator. `git diff --stat main...<branch>`: one file, the brief. Findings 1 to 4 read against the code of 321 (`tidy_night.py:63` is `>=`; `_as_placed` does not look at enabled): they hold. All four sent to 321 as send-back 1, with the ruling that Memories on different pages are not copies.

Score: done-when=2 scope=2 checks=2 proof=2 strategic=2 record=2
