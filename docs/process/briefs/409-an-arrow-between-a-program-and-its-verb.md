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

Worker, 2 January 2027, Opus 5.6. Base 357 (`9e6792b5d00`) with `main` merged. **From reading alone: no test, no probe was run.**

**The cause is as the reviewer read it, and there are two more.** (a) `program_words.arrows_behind` stops at the program: arrows after it stay among the words. (b) `npm&>log`: `program_words.arrows` takes the front for `npm&`, so no rule knows the program. (c) The lexers of `folder` and `actions` split at the `&` of `&>` (`pip`, then `>log install x`), and a plain command that starts with a bare arrow is never freed, because those two read a here-document's text as commands.

**Your shape, with one change: read both ways, not replaced.** `handed.read` already hands on a command whose program an arrow hides once more, freed. It will do so for every arrow in front of a word. Replacing the words would be simpler, but it lets lines go that ask today: `>log x; python a.py` (a program not known may write `a.py`), or a quoted arrow in the plain words of `folder` and `actions` (`git -C '<dir' push`: read by its look, the arrow takes the verb with it). So a line asks as it does today, or as the same line with its arrows at the end does, whichever is stricter. What that leaves: `2>/dev/null npm test` goes on asking, as on `main`.

**Where each rule goes**

1. `arrows_behind`: the command's words, then all its arrows with their files in the order written, then a comment. Asked of the whole command, so `sudo -u >log root git push` is freed too; not of a group's word (`do`, `{`, `if`), whose line is freed when it is read.
2. `arrows`: a `&` right before a `>` belongs to the arrow.
3. `handed.marked(text)`, new, about 4 lines: the one lexer's commands by their words. `folder._read_commands` and `actions`' loops over `_lex` hand `handed.read` the marked words where theirs are equal, so `>o rm f` and `>o cp a ../x` are freed, and `<p>We move /a /b</p>` in a here-document stays text. Their two lexers keep `&>` whole, as the one lexer does.
4. `outside._other`: the name on a push's card is taken from words without arrows (`git<a.txt push`).

**Readers that take words by place:** `outside._other` (git's verb, gh's two, ssh, aws, rclone, the publishers), `_agentmail`, `_road`, `_made`; `actions._git_verb`, `_install_scope` and the paid and sign-in verbs; `folder._git_verb`, `_copy_targets`, `_tree_words`, `_old_tar_value`; `own_places` through `folder._commands` and `_git_verb`; `handed._through`, `_package`, `_git`, `_python`, `_unix_shell`, `_sql_or_make`; `handoff.read`; `instructions` through `handed.commands`. None is changed but for 4.

**Where an arrow's order means something:** `2>&1 >f` against `>f 2>&1`: kept, they move together. The file as the next word: moves with its arrow. A here-document or `<<<`: its text is that next word, never looked into. An arrow left open at the end (`<(…)`, `>|f`, whose rest the lexer cut off): stays last. A quoted or escaped arrow: no arrow for marked words; for plain ones only one more reading. A comment: stays last.

**What newly asks:** only a line that asks with its arrows at the end. The ordinary lines of the brief are pinned, with `find . -name x 2>/dev/null -print`, `grep -r x 2>/dev/null .`, `cat >f <<EOF`, `tar 2>&1 xf a.tar`, `docker 2>&1 build .`, `cargo >log test`.

**Slices, each red first:** 1. rules 1 and 2, with the sends. 2. rule 3, with the installs and the folder lines. 3. the card. 4. the comparison: a set with an arrow (`2>&1`, `>log`, `> log`, `2>/dev/null`, `&>log`, `<a.txt`, `<<<x`, quoted) at each place among the words of every program on the lists, alone and in `bash -c`, `do`, `sudo`; then made, methods, recorded, and the recorded lines that hold an arrow at the hook.

**Risks**

- A freed line takes one of the three levels: a line three deep with an arrow in its middle may newly say "too deep". Counted in the recorded lines; if one ordinary line does, I stop and say so.
- More lines are read twice: the times for 100,000 characters again, with an arrow after every word.
- `python >out a.py`: what a command writes is not held against itself read freed (357's `hidden`).
- `handed.py` grows by about 6 lines (2,253 now). It needs your yes.

**Left open, to be named:** `git > >(tee log) push`: the lexer ends the command at `(`, so the verb stands alone; as on `main`. `cat<< EOF` and `cat<<\EOF` leave their text unmarked (review 399, 15).

**The two questions.** Today: an arrow hides no verb. Next: a new rule or program reads words by place and need not know of arrows.

## Report

(30 lines at most.)

## Verification
