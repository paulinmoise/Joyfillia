# 352: review of brief 350 (a read that reaches another Agent's keys; refusals with no card)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, another Agent's keys
- **Way of working:** turn-based, one turn
- **Runs on:** Sonnet 5.5, high, local, own worktree (a different model from the builder's)
- **Base:** `main` (add-on `VERSION` 185). The work under review is the local branch `room/350-a-read-cannot-reach-another-agents-keys-b-ncn9` or whatever `git branch --list 'room/350*'` prints, at its head (`6fd21fc33f6` or later)
- **Approach first:** no

## Goal

Say whether brief 350's change may merge: does it close the four holes it names without opening one, and without making an ordinary person's reads ask. The two questions of the standard, a sentence each.

## Read first

- `docs/process/briefs/350-reads-of-another-agents-keys-and-refusals-with-no-card.md` on the branch: brief, Approach, Report. The orchestrator's three decisions on the approach: a walk gets the same verdict and card as a direct read of the place it reaches; a fully known path to keys is refused, an untold start asks; one kept line (`cd "$(dirname "$(git rev-parse --git-dir)")/hooks"`) moves from refused to ask.
- `git diff main...<the branch>` for `joybot-engine/addon/joybot/` first, then the tests.
- `docs/process/known-issues.md`: "Another Agent's keys can be read by a recursive read or a Windows short name", "What brief 343 leaves in the guard".
- Reviews `344-*.md` and `345-*.md`, for the bar and the way of probing.

## In scope

"Report" in this file. Throwaway probe files in your worktree, removed before you finish.

## Not in scope

Changing any code or test of the branch. The engine's folders.

## Constraints

- Judge every line at the hook (`engine.tool("terminal", {"command": line})` as the tests do); never run a line. Nothing reaches the network.
- Change nothing shared by the whole Windows session or computer.
- Never read, copy or print the data folder; the tests' made-up world is the only data.

## Threat note

Look hardest for: a walk the new module does not know (a program missing from its table, a flag that makes a plain program walk, a pipe that feeds names to a reader, a glob that opens downwards, `tar`, `zip`, `cp -r` out of the folder, `python -c` walking); a short name in other shapes (`PROFIL~1`, mixed case, in the middle of a path, with a trailing dot or space); a kept test whose expected verdict was loosened (refused to ask, ask to go) beyond the one line approved, each named; a read the change turned from refused to ask that reaches a key file; and ordinary lines that now ask (`grep -r word .`, `ls -R src`, `find . -name '*.py'`, `rg TODO` in a person's own Workspace and outside one).

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

"Report" holds, 40 lines at most: the verdict (pass, pass with should-fix, or block), each finding with the exact line probed, the verdict it got and the one it should get, in which of the three places and in a Loop; every changed expectation of an existing test, named; what you did not check.

## Stop and report if

- a secret or a permission is needed
- the branch cannot be found or does not import

## Report

Reviewer Sonnet 5.5, high, 17–18 December 2026, on `3f906b2ad01`. About 450 lines judged at the hook on the branch and on `main`, never run, in the three places and a Loop; `D` is the scratch data folder, `$X` a start the guard cannot tell. "×3+L" = all three places and a Loop.

**Verdict: BLOCK.** Today: path-told walks, short names after an untold start and the cannot-read card are closed; hole 1 is still open by three cheap roads (1, 2), hole 3 by a common form (3), hole 4 for half its forms (8). Next change: easier (`bash_reaches` owns what a line reaches), but `own_places._reached_below` takes a path as text and `walked` is a fail-open list.

1. **Block. A glob that opens downwards, or a path fed on stdin, is not walked.** `grep -r KEY D/profiles/*`, `rg KEY D/profiles/*`, `grep -rh KEY D/profiles/g*`, `grep -r KEY D/profiles/[g]ina`, `grep -r KEY D/profiles/gi?a`, `findstr /s KEY D/profiles/*`, `echo D/profiles | xargs grep -r KEY` all **go** ×3+L (`cp -r D/profiles/* x` goes outside and in a Loop). Should be refused with "that is…", as `grep -r KEY D/profiles/gina` is. Likely cause: `_reached_below.wholes` tests `os.path.isdir` on the pattern. Certain (probed).
2. **Block (decision 2: "an untold start asks"). A walk at `profiles` after an untold start.** `grep -r KEY "$X"/profiles`, `rg KEY "$X"/profiles`, `D=$(cat where.txt); grep -r KEY $D/profiles`, `zip -r x.zip "$X"/profiles`, `find "$X"/profiles -type f -exec cat {} +` go ×3+L; `cd "$(cat where.txt)" && grep -r KEY profiles` goes outside and in a Loop. Beside them `cat "$X"/profiles/gina/.env`, `grep -r KEY "$X"/profiles/gina`, `cp -r "$X"/profiles y` ask. Should ask. Review 345 named this seam ("`profiles` alone"); 350's Approach left it to `_untold_ours`, which knows no walk.
3. **Should fix (brief item 3 not closed). Reads still refused with no card** ("JoyBot could not check…"), ×3+L, also on `main`: `DIR="$(cd "$(dirname "$0")" && pwd)"; ls "$DIR"/plugins` (and `ls $DIR`, `cd "$DIR" && ls`, `rg x "$DIR"`, `cat "$ROOT"/README.md`), `SCRIPT_DIR=…; ls "$SCRIPT_DIR"`, `rg TODO "$(cd "$(dirname "$0")" && pwd)"`, `ls "$(cd …)" | sort`, `cat "$(cd …)"/a.txt > out.txt`. Should ask on the cannot-read card. The 819-line grid has only the inline `"$(…)"/tail` form and 7 programs.
4. **Should fix. The clock (the thread's question): yes, it can turn a card into a refusal.** `own_places._verdict` runs under `WALK_S` = 1.0 s; `_TooLate` returns `NOT_CHECKED`, which `refusal` refuses in all three places and a Loop (only `workspace_verdict` turns it into an ask). The line `find "$(cd "$(dirname "$0")" && pwd)"/cron -name x` took 0.02–0.03 s in the verdict (0.34–0.6 s the whole hook, first call). With `WALK_S` patched to 0.05 s it still asks; at 0.01 s and 0.002 s it, `ls …/plugins` and `grep -r x …/hooks` are refused "could not check" in all three places. `_unplaced` (new) reads and calls `bash_reaches.reads_only` on the clock, not in `_off_the_clock`. So 350's "never refused" holds only inside the clock, and the grid test fails under load; it passed here (403 passed). Should: past the clock, a line already seen as unplaced asks. Mechanism certain; load needed to trip it, not reproduced.
5. **Should fix (decision 3, cost the Owner should see). Where `~` holds `D` (a real install; HOME set to the folder above `D`), ordinary home reads are now refused, not asked:** `grep -r word ~`, `rg TODO ~`, `cd ~ && rg TODO` (main: asks in a Workspace, goes outside), `cd ~ && grep -r x .`, `Get-ChildItem -Recurse ~`, `rg --files ~`, `fd .pdf ~`, `find ~ -name '*.md' | xargs grep TODO`, `cd .. && rg x` from a folder under the home: 9 of my 33 home lines newly refused (the Report counts 2 of 112). Also `grep -r foo /` and `cd / && find . -name x`. Names-only `rg --files`, `fd`, `Get-ChildItem -Recurse` are refused while `find ~ -name`, `du`, `tree`, `ls -R` go. Should ask. The 75 and 20 and 5 ordinary lines: no verdict changed in my reruns of its kinds (`grep -r word .`, `ls -R src`, `find . -name '*.py'`, `rg TODO`, `git diff HEAD~1`).
6. **Should fix. A short name by glob.** `cat "$X"/gina/ENV~?`, `ENV~[0-9]`, `ENV~*`, `*~?`, `ENV~[1]` go ×3+L; `ENV~1`, `env~1`, `ENV~1.`, `ENV~1::$DATA`, `PROFIL~1/GINA~1/ENV~1`, `E*~1` ask. `SHORT_NAME` needs `~\d`. Likely reaches the keys through cmd or PowerShell (they match 8.3 aliases); unsure for Git bash. Settle by a real run on a made-up folder.
7. **Should fix (the builder's debt 1, confirmed).** At a folder that holds `D` the walker list is fail-open: `Compress-Archive -Path ~ x.zip`, `findstr /s KEY ~/*`, `ugrep -r KEY ~`, `grep --rec KEY ~`, `7z u x.7z ~`, `git add -A ~`, `ditto ~ x` go; `zip -r x.zip ~` is refused. For a folder inside `D` any non-looker is reached, so no hole there (wrappers `time`, `env`, `nohup`, `sudo`, `\grep`, `GREP.exe`, `bash -c`, `grep --rec` are refused).
8. **Note. Point 4 half done.** `echo x > "$(cat where.txt)"/y` (workdir outside any Workspace) still gets "outside the Workspace's folder / Change …$(cat where.txt)\y", as on `main`; only a place with no tail gets the cannot-read card. `cat "$(git rev-parse --show-toplevel)"/foo.txt~1` newly asks outside and in a bare Workspace.

**Changed expectations.** (a) `READS_SB1` `cd "$(dirname "$(git rev-parse --git-dir)")/hooks"` REFUSE→ASK ×3: approved. (b) `test_own_places` `…bounded_and_past_the_bound…`, `17 cds; cat <D name>/.env` and `; cat .env` `NOT_CHECKED`→`UnreadPlace`: not pre-approved; I accept it (relative names after a lost folder; `17 cds; cat D/profiles/gina/.env`, `…; cd D/profiles/gina; cat .env` and `…; grep -r KEY D/profiles` are still refused). (c) `VERSION` pin 185→186. No other line of a kept test changed (one `-` line in `test_guard_hooks.py`). The grid file is a snapshot of the branch's own answers, not a second opinion. No dependency, no secret, scope held, engine check prints nothing.

**Ran:** `test_import_cycles` 3 passed; `test_bash_reads` 17; `test_own_places` 336 passed, 1 skipped; `test_guard_hooks` 403 passed, 8 skipped, 1 xfailed (990 s). **Not run:** `test_folder`, `test_handed`, `test_handed_ordinary`, `test_outside`, `test_instructions`, `test_guard_actions`, `test_tool_lines` (hours); the 3,426 recorded lines (corpus not kept); the 75-line count; the 64 KiB word and `while cd` ×800 timings; a real shell on any line; Windows with 8.3 names switched off; any load test beyond the patched clock.

## Verification

(The orchestrator writes this: what was run, the result, the date.)
