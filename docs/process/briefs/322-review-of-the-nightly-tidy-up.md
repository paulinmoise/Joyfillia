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

## Verification
