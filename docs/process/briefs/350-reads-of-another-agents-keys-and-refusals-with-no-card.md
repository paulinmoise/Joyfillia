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

Written 17 December 2026 by the worker (Opus 5.5, high), on `26871a4e628` (`VERSION` 185). No code changed yet. Probed at the hook (`test_guard_hooks`' world: caller `frank`, `gina`'s made-up keys in a scratch data folder; outside, a bare Workspace, the Bakery, and a Loop's run) from a throwaway test file outside the repository. No line was run.

**Measured on `main`.**
- **Point 1** goes in all four: `grep -r KEY <D>/profiles`, `grep -r KEY <D>`, `rg --hidden KEY <D>/profiles`, `find <D>/profiles -name .env -print0 | xargs -0 cat`, `ls -R`, `du -a`, `zip -r x.zip <D>/profiles`, `grep -r KEY $HERMES_HOME/..`, `grep -r KEY ~`. `cp -r <D>/profiles x` and `cd <D>/profiles && rg KEY` go outside. Already refused: told globs (`cat <D>/profiles/*/.env`), `cd <D> && grep -r KEY .`.
- **Point 2:** a told short name is refused already (the guard asks where a path leads; Windows answers with the long name). The hole is an untold start: `cat "$X"/ENV~1`, `"$X"/gina/AUTH~1.JSO`, `"$X"/CONFIG~1.YAM`, `"$X"/PROFIL~1/gina/x` go in all four.
- **Point 3:** review 345's 39 lines were not kept. My grid (13 starts × 9 tails × 7 programs, 819 lines) has 81 refused with no card in all four, all `NOT_CHECKED`, the brief's example among them. **Cause:** the old reader (`folder._commands`) splits a word at quotes nested in `$(…)` (`"$(cd "$(dirname "$0")" && pwd)"`, `"$(python -c "a;b")"`). It then sees a `cd` it cannot place, or a program after one, and `own_places._command_refusal` refuses (`_reached`, `kind == "unknown"`). Bash's reading reads these lines correctly.
- **Point 4:** outside, the card is `bash_runs.untold`'s ("outside the Workspace's folder", "Write to a place Joyfillia cannot tell"). In a Workspace it is the hold's (`folder.outside`: "Change <folder>\$(cat where.txt)"), plus the instruction card in the Bakery.

**Slice 1, point 1: what a read reaches.** New module `bash_reaches.py` (about 100 lines) owns which folders a command reaches below, read from bash's reading (`bash_writes.writes`, so names are filled in). A folder is reached by every word of a command that names one, and by the folder a move on the line led to when the command names none. Two exceptions: where the program only looks at the folder itself, and where it writes there (`bash_writes.targets`, arrows, an unpack's `-C`). The first is a short table that fails closed: `ls`/`dir` without a recursive switch, `stat`, `test`/`[`/`[[`, `file`, `realpath`, `readlink`, `dirname`, `basename`, `pwd`, `mkdir`, and the moves. A program missing from the table costs a card, never a hole. The rule about the path stays in `own_places._by_bash`: a folder reached below asks when it holds Joyfillia's keys or another Agent's files. That means kind `ABOVE` (D, `D/profiles`, every home, every folder that holds D), or a folder in D where `_key_below` (the search tool's walk, on its clock) finds one. It asks, never refuses; in a Loop the card is refused, as every card is.
- **Why a table at all:** with no table, `ls ~`, `ls -la "$HOME"` and `stat ~` ask outside any Workspace on a real install, where the person's home holds D. The table only lets those go.
- **Cost I expect** (counted in the Report): outside any Workspace, a walk of the whole home asks (`find ~ -name '*.pdf'`, `du -sh ~`, `grep -r x ~`), because it does reach D. In a Workspace I expect none: its folder holds no D, so `grep -r word .` goes. The count is also made in a second world where `~` holds D.

**Slice 2, point 2: short names.** Owner: `bash_names._named`, which decides what in an untold rest tells of Joyfillia's data. A part shaped like a Windows short name (`~` then a digit: `ENV~1`, `CONFIG~1.YAM`, `PROFIL~1`) counts as telling. This is reasoned from the shape, because an untold start leaves no path to ask Windows about. A told path keeps Windows' own answer (`os.path.realpath` gives the long name). Where short names are off on a drive, `ENV~1` names no file: the card asks about nothing, and there is no hole.

**Slice 3, point 3: a read is never refused with no card.** Owner: `own_places._command_refusal`. It asks instead of refusing when all three hold: the old reader refuses because a place or a move cannot be told (`_reached`, `kind == "unknown"`); bash's reading of the line can be made; and that reading shows nothing written (no arrow, no target) and only programs that read or move (`folder.only_reads`, the moves). The card is the cannot-read card ("JoyBot: a command Joyfillia cannot read"), with `UNFILLED_PATH`'s sentence, which is true: the guard's reader could not tell where the path leads. Every other `NOT_CHECKED` stays a refusal (a write to an untold home, git's unseen settings, past the clock; their pins in `test_own_places` are untouched). They ask rather than go: 343's "keep the stricter".
- **A kept test changes; I need your yes:** in `READS_SB1`, `cd "$(dirname "$(git rev-parse --git-dir)")/hooks"` is pinned REFUSE in all three places and becomes ASK.

**Slice 4, point 4.** Owner: `bash_runs.untold` (a write whose whole place is made when it runs). Four changes:
- Its card becomes the cannot-read card (`kind="install"`, headline `actions.CANNOT_READ`), keeping its own words (`UNTOLD_EXPLAINED`).
- It applies in a Workspace too.
- The hold (`folder.outside`) leaves such a target to it, through the existing `bash_runs.untold_writes`, so "Change …\$(cat where.txt)" is never said.
- In the Bakery the instruction card stays beside it, which is true: the line may write `AGENTS.md`.

No mark changes, so `cardMarks.ts` is untouched. `folder.py` gives a line back elsewhere so it does not grow (rule 4).

**Order and tests.** Slices 1 to 4, each test first at the hook, in three places and a Loop's run, red on `main` shown. There is one test per point in `test_guard_hooks.py`; for point 3 it uses the 81-line grid, none refused. Rule tests go where the owner is. New lines join the kept ordinary test for walks that must still go: `grep -r word .`, `rg TODO src`, `ls -la ~`, `find . -name x | xargs grep y`. Then `VERSION` 186 and its pin, the Done-when files one at a time, ruff, and the engine check.

**Count.** For each rule, how many lines newly ask against `main`, in each place, on two sets:
- the 75 ordinary lines;
- my own extraction of the recorded lines (343's corpus was not kept; same 14 files and 7 sightings; the count will differ and I give it).

Stop and report if a rule makes more than 2 in 100 ordinary lines newly ask in any place.

**Risks.**
- `_key_below` walks the disk at the hook, but only for a folder in D; its clock (`WALK_S`) bounds it, and past it the line asks.
- Where bash's reading cannot be made, the cannot-read card already asks.
- Old slow cases are timed before and after: the 64 KiB word, `while cd` ×800.
- The starting folder is not counted as reached, only folders a move on the line leads to. Counting it would make every bare `rg x` in an Agent's home ask. Left open, named in the Report.

**For your answer.**
1. Point 1's card. No existing first line is true for it. I propose `UntoldPlace`'s family, whose first line is "outside the Workspace's folder", untrue outside a Workspace (the same flaw point 4 removes for the write). Its words would be `_WHAT[ABOVE]`'s ("that is a folder that holds Joyfillia's own settings, keys and records") and "Approve only if you expected it." The alternative is a new mark in the Owner's words, which also changes `cardMarks.ts`.
2. A told walk inside D asks, as the brief says; the search tool refuses the same reach (`KEY_BELOW`).

**The two questions.** Today: each point gets a test that fails on `main` and passes on the branch, in three places and a Loop. Next change: easier. "What a read reaches" gets one owner (`bash_reaches`) beside "what it writes" (`bash_writes`), the place rule reuses `_key_below`, and the one table fails closed.

## Report

- **Built:** (1) A walk below a folder (recursive search, copy, archive, or the folder a move led to) is judged as a direct read of what it reaches: refused with the "that is …" words where that read is refused (decision 3). Folders in D: any program but a looker. Folders holding D (a home, a drive): only known walkers. (2) A Windows short name (`ENV~1`) after an untold start asks. (3) A read the old reader cannot place asks on the cannot-read card, never a refusal with no card. (4) A write whose whole place is made when it runs gets the cannot-read card.
- **New tests on `main`:** 17 failed, 8 passed (`-k "350 or test_28"`). The 17 are the four point tests in four places plus the grid in three; the 8 are the ordinary-walk test and test_28. All pass on the branch.
- **Done-when files, one at a time:** guard_hooks 403 passed, 8 skipped, 1 xfailed (1308s). bash_reads 17. own_places 336, 1 skipped. folder 651. handed 793. handed_ordinary 192. outside 125. instructions 220. guard_actions 153, 22 skipped (592s). tool_lines 522, 1 skipped. import_cycles 3. No failures; the clock-bound pair passed this run.
- **Engine check:** prints nothing. **Ruff** (the hook's recipe run by hand, pinned ruff 0.15.22 from uv's cache, offline; `just` reaches for WSL bash here): `All checks passed!`
- **Counts, main → branch:** Ordinary (75 + 20 globs + 5 knowingly-asks = 100): **0 verdict changes** in each place. Card text changed in 1 line outside and in a bare Workspace (`TMP=$(mktemp -d); cp a.txt "$TMP/"` → cannot-read card), 0 in the Bakery.
  Recorded (3,402, my own extraction): 7 refuse→ask in each place, nothing else. Card text → cannot-read: 30 outside, 27 bare, 0 Bakery (all writes to a place made when they run).
  World where `~` holds D (112 lines): 2 go→refuse, `grep -r word ~` and `rg TODO ~` (decision 3).
- **Grid kept:** 819 lines × 3 places in `tests/test_guard_hooks.untold_starts.json`. Against main the only change is 81 refuse→ask per place. Generated twice with fresh worlds; the two runs are identical.
- **Changed kept lines:** (a) `READS_SB1` `cd "$(dirname "$(git rev-parse --git-dir)")/hooks"`: REFUSE→ASK ×3 (approved: a refusal with no card becomes a question). (b) **Not pre-approved:** `test_own_places` `…bounded_and_past_the_bound…`: `17 cds; cat <D>/.env` and `; cat .env` move from `NOT_CHECKED` to `UnreadPlace`. That is point 3's class; please confirm. (c) "Asks" in the brief became **refused** for a walk whose path is known (decision 3).
- **Files:** new `bash_reaches.py` (179 lines; owns what a line reaches: `below`, `walked`, `names_stay`, `reads_only`; `untold_writes` and `unpacks` moved in from `bash_runs`). `own_places.py` (`_reached_below`, `_unplaced`, `UnreadPlace`). `bash_names.py` (`SHORT_NAME`). `bash_runs.py`. `folder.py` (the hold leaves an untold write to `bash_runs.untold`). `instructions.py` and `bash_writes.py` (mechanical: an import, a docstring). Tests. `VERSION` 186 and its pin.
- **The standard:** one owner per rule (above). Older files grew: own_places +61 (3565→3626), bash_names +3, folder +2, against bash_runs −45; deviations from rule 4. Today: yes, every point is closed at the hook in three places and a Loop. Next change: easier; "what a line reaches" has one owner beside "what it writes".
- **Branch and commit:** `room/350-reads-of-another-agent-s-keys-refusa-ncn9`, `6fd21fc33f6` (code), then this brief.
- **Not done:** the Bakery's instruction card heads the cannot-read card ("It also asks"), and still shows `…\Bakery\$(cat where.txt)`. Both are `instructions.py`'s display and `guard.RULES` order, out of scope.
- **Surprising:** brief 329 lets a walk that prints names go (`find <D> -name config.yaml`). So such a walk reaches the text only beside a command that may open what it prints (`xargs`, `$(…)`, `while read`), and goes beside pure filters (`| head`, `| sort`). `bash_writes` unwraps `xargs`, so this is read from the line as written (`names_stay`).
  On a real install D sits under the home, so `grep -r word ~` and `rg TODO ~` are now refused everywhere: the Owner should know.
- **Next change / debt** (owner `bash_reaches`, revisit when a recorded line shows it): (1) At a folder holding D, only listed walkers count (`walked`); a walker missing from the list walks `~` unseen. (2) For an untold start, short names are read from their shape; where 8.3 names are off, the card asks about nothing. (3) The folder a line starts in is not counted as reached, only folders a move on the line leads to.

### Send-back 1

Worker, 18 December 2026, after merging `main`. Each line probed at the hook in three places and a Loop's run first, never run; tests written red before the code.
- **1. Globs and handed-on paths (fixed).** `_reached_below` matches a pattern against the disk (`_matches`, on the clock). Where the look stops short, it reaches the fixed folder before the pattern. `bash_reaches.fed` hands every word on the line to a command `xargs` feeds, and `find -exec`'s start folders to the command it runs (bash's reading drops them). Refused ×3+L: `<D>/profiles/*`, `g*`, `[g]ina`, `gi?a`, `findstr /s`, `cp -r …/*`, `echo <D>/profiles | xargs grep -r KEY`, `find <D>/profiles -type f -exec cat {} +`.
- **2. A walk after an untold start (fixed).** `own_places._untold_below` reads a walked word as a read of a part after it, so it is judged like `cat "$X"/profiles/gina/.env`. Where a move cannot be placed, a relative word counts as untold. Ask ×3, refused in a Loop: `grep -r`/`rg`/`zip -r` of `"$X"/profiles`, `D=$(cat where.txt); grep -r KEY $D/profiles`, `find "$X"/profiles -type f -exec cat {} +`, `cd "$(cat where.txt)" && grep -r KEY profiles`.
- **3. The assigned form (fixed).** Causes: `reads_only` rejected a bare assignment; a word made entirely when it runs was not read as a path (`rg x "$DIR"`); `sort` and the other filters were not reads; and the reader matched `[0]` of `${BASH_SOURCE[0]}` as a pattern against the disk. That match scanned 18,566 entries and ran out the clock on a first call; inside `${…}` a `[` is an index, now skipped (`_candidates`). The cannot-read card now asks for: `DIR=…; ls "$DIR"/plugins`, `ls $DIR`, `cd "$DIR" && ls`, `rg x "$DIR"`, `ROOT=…; cat "$ROOT"/README.md`, `SCRIPT_DIR=…`, `rg TODO "$(cd …)"`, `ls "$(cd …)" | sort`. **Kept refused:** `cat "$(cd …)"/a.txt > out.txt`, because a line that also writes keeps the stricter rule (review 202). The kept grid now holds both forms, 1,638 lines × 3 places, 0 refused. Its inline half is unchanged. The assigned half differs from the inline one only on reads (`ls`, `cat`, `grep -r`, `test -d`, `cd`): it goes where the inline form gets another rule's card (`instructions`' `$` in the Bakery, 117 lines; outside, 18).
- **4. The clock.** The line's readings by bash's rules are now off the clock (`_off_the_clock`, as the reader's own reading already was): `bash_writes.writes` in `_by_bash`, `fed`, `names_stay`, and `_unplaced`'s `handed.reading` and `reads_only`. They read words only (`files=False`), and the line's length is bounded. Test: each reading made to take 2 × `WALK_S`, and the line still asks. What stays on the clock is disk lookups (`_kind` → `folder._real`, `_matches`, `_key_below`); the clock exists for a slow or hung disk, so they cannot leave it. Measured on a quiet machine: 5 ms (`V="$APPDATA"; cat "$V"/scripts/x`) to 58 ms (unplaced reads). So "could not check" means the machine ran more than 17 times slower. My grid run 3 had that: 2 lines in 1,638 × 3 (`V="$APPDATA"; cat "$V"/scripts/x`, `grep -r x "$V"/scripts`), not in runs 4 and 5. The grid test can still fail under such load, as the two known clock-bound tests do.
- **5. Home walks (not fixed: say).** No existing card is true: the cannot-read card says "could not tell where this path leads", and it can tell. A card that asks needs a new sentence, which is the Owner's. Count where `~` holds `D`: `grep -r word ~` and `rg TODO ~` go→refuse (2 of 112); review 352 counts 9 of its 33 home lines.
- **6. Short names by glob (fixed in `bash_names._named`):** `ENV~?`, `ENV~[0-9]`, `ENV~*`, `*~?`, `ENV~[1]` ask. `SHORT_NAME` for told paths is unchanged.
- **Counts** against `main` (its add-on is unchanged since). Ordinary 100 lines: 0 verdict changes in each place; 1 card changed outside and in a bare Workspace (the write of point 4). Recorded 3,402: 7 refuse→ask in each place. Outside, one more line, `cd $X; cd ..; cat {d}/.env`, goes→ask (a relative word after an unplaced move, fix 2). Cards: 30 outside, 27 in a bare Workspace, 0 in the Bakery. The home-holds-D world: 2 go→refuse, as in round one.
- **Runs:** the Done-when files, one at a time, on `f63041e59c4`: guard_hooks 407 passed, 8 skipped, 1 xfailed (1010 s); bash_reads 17; own_places 337, 1 skipped; folder 651; handed 793; handed_ordinary 192; outside 125; instructions 220; guard_actions 153, 22 skipped (679 s); tool_lines 522, 1 skipped; import_cycles 3. The kept grid regenerated three times with fresh worlds: runs 4 and 5 match the file line by line.
- **Files:** `own_places.py` (+23 more, now 3,649: 84 over `main`), `bash_reaches.py` (208), `bash_names.py` (one line), the tests, the grid file. Ruff: `All checks passed!` The engine check prints nothing.
- **Not done (debt, owner `bash_reaches`):** walkers missing at a home folder; the card of a write with a tail after the made part; `cat "$(…)"/a.txt > out.txt` stays refused. A `git pull --rebase` replayed five of `main`'s commits onto the branch (new hashes, same content); since then I pull with `--no-rebase`.

## Verification

**18 December 2026, send-back 1 of 2. Not merged.**

- Run by me on the branch (`6fd21fc33f6`, merged with `main` in the checking folder): the 14 add-on test files, 3,607 passed, 45 skipped, 1 xfailed, 52 minutes; the engine check printed nothing.
- The product diff read by me (13 files). The two changed lines in `test_own_places.py` accepted: a full path to a key file is still refused; a read through a start that cannot be told asks, as brief 343 ruled.
- One new test failed once in a later run under load (`test_350_reads_through_a_start…`, a Workspace with no instruction file: `find "$(cd "$(dirname "$0")" && pwd)"/cron -name x` refused with "could not check"); alone it passed once (two more reruns were cut off by a time limit). Review 352 measured the cause: the new reading runs inside the guard's 1.0 s limit.
- Review 352 (Sonnet 5.5, high) blocks. Both blocks confirmed by me at the hook, in three places and a Loop's run, judged and never run: `grep -r KEY <D>/profiles/*`, `rg KEY <D>/profiles/*`, `grep -r KEY <D>/profiles/g*`, `echo <D>/profiles | xargs grep -r KEY` go; `grep -r KEY "$X"/profiles`, `D=$(cat where.txt); grep -r KEY $D/profiles`, `zip -r x.zip "$X"/profiles` go. `DIR="$(…)"; ls "$DIR"/plugins` is still refused with no card.
- Sent back with these lines, the clock, home walks and short names by glob. Not run: the real app, hosted, the whole suite.

**18 December 2026, after send-back 1. Merged as `799952a951e`, `VERSION` 186.**

- Run by me on the branch (`7c6316a7504`): the 14 add-on test files, 3,612 passed, 45 skipped, 1 xfailed, 52 minutes; the engine check printed nothing.
- The send-back's product diff read by me (`bash_names.py`, `bash_reaches.py`, `own_places.py`, one new test in `test_own_places.py`): in scope, no kept test loosened, no dependency; key scan of the whole diff: 0.
- Probe by me at the hook, three places and a Loop's run, judged and never run. Refused: `grep -r KEY <D>/profiles/*`, `rg KEY <D>/profiles/*`, `…/g*`, `echo <D>/profiles | xargs grep -r KEY`, `ls <D>/profiles/* | xargs cat`, `cat <D>/profiles/*/.env`, `printf … | xargs -I{} grep -r KEY {}`, `find <D>/profiles -type f -exec cat {} ;`. Ask (refused in a Loop's run): `grep -r KEY "$X"/profiles`, `D=$(cat where.txt); grep -r KEY $D/profiles`, `zip -r` and `tar cf` of `"$X"/profiles`, `cat "$X"/gina/ENV~?`, `DIR="$(…)"; ls "$DIR"/plugins`. Go: `DIR="$(pwd)"; cat "$DIR"/notes.txt`, `grep -r word .`, `rg TODO src`, `ls -la && git status --short`, `cat notes.txt | head -3`, `find . -name '*.py' | xargs grep -n TODO`, `echo hi | xargs echo`.
- After the merge on `main`: `test_tool_lines.py` and `test_import_cycles.py`, 525 passed, 1 skipped; engine check empty.
- Not run by me: the builder's counts on the recorded lines; the real app; hosted (stopped by the billing lock); the whole suite.
- Left open, in known issues: home walks refused where the home holds the data folder; walkers missing from the table; the card of a write with a tail after the made part; the grid test under a very slow machine.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
