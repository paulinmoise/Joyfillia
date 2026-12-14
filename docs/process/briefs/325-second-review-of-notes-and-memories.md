# 325: second review of a Memory and a note showing what they say: the fix after review 323 (brief 320)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a security review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/main`; the work under review is `origin/room/320-notes-and-memories-show-what-they-sa-mkiz`
- **Approach first:** no

## Goal

Say whether the change of brief 320 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/320-notes-and-memories-show-what-they-sa-mkiz:docs/process/briefs/320-notes-and-memories-show-what-they-say.md`
- The diff: `git diff origin/main...origin/room/320-notes-and-memories-show-what-they-sa-mkiz -- joybot-engine`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

Review 323 blocked this change; its Report is in `docs/process/briefs/323-review-of-notes-and-memories-showing-what-they-say.md` on `main`. The builder then changed the branch. Read only what changed since, and what the changes could have broken:

- Finding 1 of 323 (the block): `shown.visible` raised on signs in pairs. Is it closed for every text? Try runs, pairs, and signs at the start and the end; try very long text (is the time still linear?); try text with unpaired surrogates and with the highest code points.
- Finding 2: the oldest of 20 kept versions, put back, was taken as the Owner's typing. Is the order now right in the write route, and is there a new way to make a put-back look like typing (two saves in a row, a version made by the put-back itself)?
- Finding 3 and the orchestrator's ruling: one `U+200C` or `U+200D` passes only directly between two letters or marks (and inside an emoji sequence); one `U+200E` or `U+200F` passes only directly beside a letter; never doubled, never at the start or the end. Does the code do exactly this? Can the allowed signs now hide or reorder anything a person would be fooled by (for example a right-to-left mark beside a letter that flips a number or a file name; a joiner between two Latin letters that makes two different Memories look the same)? Say what an attacker gains, if anything.
- The builder says cards still draw an allowed joiner as a code (`[U+200C]`) because the shared table and `brain/notes.ts` are outside its scope. Say what exactly must change in the app for cards to match, as a list of files and lines.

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
