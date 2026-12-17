# 350: a read cannot reach another Agent's keys by going under a folder or by a short name; a refusal with no card becomes a question

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, another Agent's keys
- **Way of working:** turn-based
- **Runs on:** Opus 5.5, high, local, own worktree (Windows short names and the tests' fence are Windows things)
- **Base:** `main` (add-on `VERSION` 185; take 186)
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

Four holes in how the guard judges a command that reads, all older than brief 343 and left open by it:

1. A recursive read at a path that holds Joyfillia's own places goes with no card: `grep -r KEY <data folder>/profiles`, `rg --hidden`, `find … | xargs -0 cat`. The guard judges the path named, not what lies under it.
2. A Windows short name is not recognised: `cat profiles/<name>/ENV~1` prints the keys.
3. Thirty-nine reads are refused with no card (for example `ls "$(cd "$(dirname "$0")" && pwd)"/plugins`): a person has no way to say yes. The rule since brief 343 is "asks, never refuses".
4. A write whose place is a command's output gets the wrong card: `echo hello > "$(cat where.txt)"` asks under "outside the Workspace's folder" with an untrue sentence; it should be the card "a command Joyfillia cannot read".

The two questions: it solves today's problem if each of the four has a test that failed before and passes after, in all three places (outside any Workspace, a Workspace with no instruction file, the Bakery); it makes the next change easier if "what does this read reach" has one owner, as "what does this line write" got one in `bash_writes.py`, and no new list of programs is the answer where a rule about the path can be.

## Read first

- `docs/process/known-issues.md`: "Another Agent's keys can be read by a recursive read or a Windows short name" and "What brief 343 leaves in the guard" (search the titles); also the entry of 30 November on short names in the folder guard's tests.
- `docs/process/briefs/343-*.md` (Approach, both send-backs, Verification) and reviews `344-*.md`, `345-*.md`: what was decided and why, so nothing is undone. The 75 ordinary lines, the 20 globs and the 5 reads that ask by decision are kept tests.
- `joybot-engine/addon/joybot/own_places.py`, `bash_names.py`, `bash_reading.py`, `bash_writes.py`, `handed.py`, `folder.py`, `outside.py`, `actions.py`; `apps/desktop/src/plugins/joybot/cardMarks.ts`.
- `docs/decisions/ledger.md`, 16 and 17 December 2026.

## In scope

The add-on's guard modules named above and a new module if "what a read reaches" needs its own; their tests in `joybot-engine/tests/`; `VERSION` and its pin in `test_tool_lines.py`; `cardMarks.ts` and its test only if a card's first line changes; "Approach" and "Report" here.

## Not in scope

Sends (a later brief, ledger 17 December). Git rewrites of a tracked instruction file (the same later brief). The engine's folders. The check of an answer's files (`sent_files.py`). New words on a card beyond what point 4 needs: a new sentence a person reads is the Owner's to approve; reuse the sentences that exist.

## Constraints

- Tests first. The kept test of ordinary lines (`test_343_ordinary_lines_with_names_keep_their_verdicts`) may gain lines and may not lose or change one without saying so under "Approach" and getting a yes.
- Count the cost to an ordinary person: for every rule you add, say how many of the 75 ordinary lines and of the 3,426 recorded lines newly ask, in each of the three places. A rule that makes `grep -r word .` in a person's own Workspace ask is wrong.
- A test or probe judges a line at the hook and never runs it. Nothing reaches the network.
- **Change nothing shared by the whole Windows session or computer** (shared objects, services, the registry, another program's folders, permissions on anything you did not make). A short name is read with Windows' own call for it, or reasoned from the name's shape; say which, and what happens where short names are switched off on a drive.
- No new dependency. [The code standard](../../engineering/code-standard.md) holds: read parts 1 to 4 first, and name the one module that owns each rule.

## Threat note

An Agent, or text it read on a page, wants another Agent's keys or Joyfillia's own store. It will read the folder above them, let a tool walk down, spell a name the short way Windows keeps for it, or hide the place in a name. What the check proves: each of these asks, in and out of a Workspace and in a Loop (where a question is a refusal), and a person's ordinary reads of their own folder still go.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

On Windows, from the root, tools active:

1. New tests for points 1 to 4 fail on `main` and pass on the branch, each in the three places; for point 3, every one of the thirty-nine either asks or goes, and none is refused with no card.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_guard_hooks.py joybot-engine/tests/test_bash_reads.py joybot-engine/tests/test_own_places.py joybot-engine/tests/test_folder.py joybot-engine/tests/test_handed.py joybot-engine/tests/test_handed_ordinary.py joybot-engine/tests/test_outside.py joybot-engine/tests/test_instructions.py joybot-engine/tests/test_guard_actions.py joybot-engine/tests/test_tool_lines.py joybot-engine/tests/test_import_cycles.py -q -p no:cacheprovider` passes, apart from the two clock-bound tests on record in known issues (name them if they fail, with the sentence they gave).
3. The count of new cards against `main`, in the Report, for the 75 and the 3,426 lines in each place.
4. The engine is untouched: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this: files, order of slices, risks, the check.)

## Report

(The worker writes this. 30 lines at most.)

- **Built:** three lines
- **Commands run:** each with the last lines of its real output
- **Files changed:**
- **The standard:** the owner module; the rules of part 3 the diff touches; whether a debt of part 5 rose or fell; the two questions, a sentence each
- **Branch and commit:**
- **Not done:**
- **Surprising:**
- **Next change:** easier or harder, and any debt left (what, owner, when to revisit)

## Verification

**18 December 2026, send-back 1 of 2. Not merged.**

- Run by me on the branch (`6fd21fc33f6`, merged with `main` in the checking folder): the 14 add-on test files, 3,607 passed, 45 skipped, 1 xfailed, 52 minutes; the engine check printed nothing.
- The product diff read by me (13 files). The two changed lines in `test_own_places.py` accepted: a full path to a key file is still refused; a read through a start that cannot be told asks, as brief 343 ruled.
- One new test failed once in a later run under load (`test_350_reads_through_a_start…`, a Workspace with no instruction file: `find "$(cd "$(dirname "$0")" && pwd)"/cron -name x` refused with "could not check"); alone it passed once (two more reruns were cut off by a time limit). Review 352 measured the cause: the new reading runs inside the guard's 1.0 s limit.
- Review 352 (Sonnet 5.5, high) blocks. Both blocks confirmed by me at the hook, in three places and a Loop's run, judged and never run: `grep -r KEY <D>/profiles/*`, `rg KEY <D>/profiles/*`, `grep -r KEY <D>/profiles/g*`, `echo <D>/profiles | xargs grep -r KEY` go; `grep -r KEY "$X"/profiles`, `D=$(cat where.txt); grep -r KEY $D/profiles`, `zip -r x.zip "$X"/profiles` go. `DIR="$(…)"; ls "$DIR"/plugins` is still refused with no card.
- Sent back with these lines, the clock, home walks and short names by glob. Not run: the real app, hosted, the whole suite.
