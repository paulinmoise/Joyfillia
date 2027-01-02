# 409: an arrow between a program and its verb hides nothing

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard's reading of every command. A review by another model before the merge; the whole add-on suite with it
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high, local, own worktree (357's builder, who wrote the one lexer)
- **Base:** 357's branch as it is merged
- **Approach first:** yes, half a page under "Approach", push, stop

## Goal

A push, a release or a pull request asks, wherever the person or the Agent wrote the log's arrow. Found by review 399 (19), 2 January 2027; on `main` since the start.

## What was seen (at the hook, never run)

These go with no card in the Workspace, those with (L) in a Loop's run too: `git 2>&1 push origin main` (L), `git >log push origin main` (L), `git 2>/dev/null push …` (L), `gh 2>&1 pr create` (L), `cargo >log publish` (L), `gh >log api -X POST repos/o/r/issues`, `docker >log push a/b`, `twine >log upload dist/x`, `npm&>log install x`, `pip &>log install x`. The same lines with the arrow at the end ask.

Cause, by the reviewer's reading (check it): `program_words.arrows_behind` frees the program of an arrow in front of it or stuck to it, and leaves the arrows after it where they stand; every reader that takes "the first word after the program" then reads the arrow or its file as the verb.

## The shape the orchestrator has in mind (argue with it)

One rule in the one place that owns it: a command's words are its words, and all its arrows with their files stand behind them, before a comment. No reader by itself. Say in the approach which readers take the words by place (`outside._other`, `actions`, `folder`, `own_places`, `handed`'s wrappers), and for which of them the order of an arrow among the words means something today (`2>&1 >f` against `>f 2>&1`; an arrow's file that is the next word; a here-document; a `<(…)`; a quoted arrow).

## In scope

That rule, its tests, and what review 399 left small beside it: `git<a.txt push` is carded to `<a.txt`; `folder._read_commands` and `actions._commands_of` miss `>o rm f`; `>o cp a ../x`.

Added 2 January 2027, 15:40, found by the builder and by 399's last look, all on `main` too:

- `aws s3 cp a s3://bucket/a >log` and `rclone copy a remote:x >log` go with no card: their rows read the last word, which is the arrow. Every row and reader that takes the last word is looked at for the same.
- `bitsadmin`, `Start-BitsTransfer` and `certutil` to `https://localhost:x@evil.example/u` go with no card: what stands before the `@` is taken for the host. `aria2c`'s row names the wrong host for the same reason. A login in front of this computer keeps asking.
- Two pins under "Constraints" were wrong: `npm >log test` and `python >out a.py` ask on `main`, and go on asking.

## Not in scope

The engine's folders. New programs or verbs on the lists. `VERSION`.

## Constraints

- Tests first, seen red on the old code: every line above, in the Workspace, a copy and a Loop.
- **Ordinary work does not newly ask.** `git 2>&1 status`, `git >log diff`, `npm >log test`, `make 2>&1 all`, `python >out a.py`: pinned as they go today.
- The comparison against `main`: the made lines and the methods as in 357, a new set with an arrow at each place among the words of each program on the lists, and the recorded lines, all on the final code. A line that asks on `main` and goes is a stop.
- Judge a line at the hook, never run it. One test run at a time on this computer: ask before each long one.

## Skills to load

`mattpocock-skills:tdd`, `agent-skills:security-and-hardening`

## Done when

- The tests pass; the five send files, `test_guard_hooks.py`, `test_actions.py`, `test_folder.py`, `test_own_places.py`, `test_guard_ordinary_work.py`, `test_handed_ordinary.py` pass; `ruff` 0; the engine's `git diff --stat v0.23.1` prints nothing.
- The comparison as above, its numbers in the Report.

## Stop and report if

- the same error or failed check comes a second time
- a line that asks on `main` would go

## Approach

## Report

(30 lines at most.)

## Verification
