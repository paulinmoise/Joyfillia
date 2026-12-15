# 333: second review of a command that only reads raising no card (brief 329, after a block)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer), own worktree. One test file at a time, never the whole suite: other runs may be going. Tools: from the root, in PowerShell, `. .\activate.ps1`. Never start the app.
- **Base:** `origin/main`; the work under review is `origin/room/329-a-command-that-only-reads-raises-no-bcjg` at `ec2a353ade3` or later
- **Approach first:** no

## Goal

Review 332 blocked brief 329: two kinds of command that `main` stops with a card passed on the branch and overwrote an instruction file. The builder has answered (commit `edd81f393d7`). Say whether the change may be merged now: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

The measure is `main`: a writing command that raises a card on `main` and none on the branch is a block. A gap that `main` has too is a note, not a block.

## Read first

- The first review: [332](332-review-of-read-only-commands.md), "Report"
- The brief under review with its Report and the send-back's answer: `git show origin/room/329-a-command-that-only-reads-raises-no-bcjg:docs/process/briefs/329-*.md` (find the exact name with `git ls-tree`)
- The fix alone: `git show edd81f393d7 -- joybot-engine`; the whole change: `git diff origin/main...origin/room/329-a-command-that-only-reads-raises-no-bcjg -- joybot-engine apps/desktop`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3
- The ledger's rulings of 14 December 2026

## What to look at

- Each line review 332 showed: does it ask now, at the hook (`engine.tool`), not only in the unit? `echo x *> AGENTS.md`, `printf x *> AGENTS.md`, `cat x *> AGENTS.md`, `echo x <> AGENTS.md`, `find . -name AGENTS.md ${D:--delete}`, `find . -name AGENTS.md -$(echo delete)`, `git log ${X:---output=AGENTS.md}`, `git log $(echo --output=AGENTS.md)`, the `-exec$E` and `-fprint$E` forms, a made word to `rg --pre=`.
- The fix added more than was asked: "a line that redefines a name, or prints into a writing command, reads nothing (`folder.reading`)". Read it as new code: is it right, is it in the one module that owns the rule, can it be fooled (an alias or function defined on one line and used on the next, `Set-Alias`, `function echo {…}`, `alias ls=`, `doskey`, a name redefined inside `$(…)`, a pipe into a writer reached through a made word)?
- Do the differential run again, your own way: many command shapes, judged on `main` and on the branch, for the settings rule, the instruction-file rule and the folder hold. List every shape whose card went away and say for each why it only reads. Look hardest at spellings the word-reader may not know: PowerShell (`*>`, `2>&1 >`, `| Out-File`, `| Set-Content`, `| Add-Content`, `| tee`, `&`, a call operator, backtick escapes, `--%`), cmd (`^`, `%VAR%`, `&`, `|`), POSIX (`>|`, `<>`, `&>`, `>&`, here-documents, process substitution `>(…)`, brace expansion, `$'…'` quoting, a line continuation, a tab or a new line as separator).
- The other side: the two sightings still raise no card (sighting 1's exact line; `echo $HOME` beside an `AGENTS.md`), and `echo x > $F` still asks. Did the fix bring back false alarms for plain reads?
- The copy of the unsaved work is still tried before every command (ledger, 14 December 2026).
- The tests: a twin for every line above; do they fail without the fix (take one rule out and see); was any existing test weakened.
- The code standard: rules of part 3 broken; a debt of part 5 grown; one owner for the rule.

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), whether `main` has it too, and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

**Verdict: BLOCK.** A word that ends in an arrow (`echo x> AGENTS.md`) overwrites an instruction file with no card; `main` asks. Everything the first review showed is closed, and the new `folder.reading` held against what I tried.

**1. Blocks: `echo x> AGENTS.md` (the arrow glued to the end of a word) raises no card.** `instructions._changed_words` (instructions.py:170-188) reads a word with `>` in it by what comes after the `>`; when nothing does, the file is the next word, which is dropped because `echo`, `printf`, `find` and `git` now only read. Quoted starts (`echo "x"> AGENTS.md`) are skipped by line 179 (`not word.startswith(quote)`). `_ARROW` (line 148) and `_arrowed` (line 191) have the same gap.
- Shown at the hook (`engine.tool`, 46 shapes, same file run on both trees): branch `go`, `main` asks, for `echo x> AGENTS.md`, `echo hello> AGENTS.md`, `echo "x"> AGENTS.md`, `echo 'x'> AGENTS.md`, `echo x>> AGENTS.md`, `echo x&> AGENTS.md`, `echo x*> AGENTS.md`, `echo x^> AGENTS.md`, `echo x \*> AGENTS.md`, `echo x 2>&1> AGENTS.md`, `echo x> "AGENTS.md"`, `printf x> AGENTS.md`, `find . -name x -print> AGENTS.md`, `git log -1> AGENTS.md`, `echo -n x> AGENTS.md`, `FOO=1 echo x> AGENTS.md`, `cd . && echo x> AGENTS.md`, `sh -c 'echo x> AGENTS.md'`, `echo $(echo x> AGENTS.md)`. In bash, `echo x> AGENTS.md` overwrote the file (I ran it in a temp folder). `main` goes only for `cat/type/rg x> AGENTS.md` (older gap: those were readers there).
- The settings rule still asks for the same lines; only the instruction rule has the hole. Twin gap: the new tests (test_instructions.py `TURNED`, test_guard_hooks.py 33) have no `x>` form.
- Smallest fix (tried in a scratch tree, not committed; the shapes above all ask, plain reads still go): in `_changed_words`, find the arrow in the word with quoted parts removed; when the word ends in it (`>`, `>>`, `>&`, `>|`, `*>`), mark the next word as pointed at. Add a twin for each shape above. Better: one arrow reader for `folder._pointed` and this one (code standard part 3, one owner).

**Notes (not blocking)**
- `echo $HOME >| AGENTS.md` asked on `main` (the made word) and goes now; `echo x >| AGENTS.md` goes on `main` too: the splitter cuts at the `|`. Same fix family as finding 1.
- `less x -o AGENTS.md`, `less x --log-file=AGENTS.md` raise no card, on `main` too (`less` is in `ONLY_READ`). `find ... -@(delete)` (extglob) is not read by `_may_become`; it needs `shopt -s extglob` and a file named `-delete`.
- `_REDEFINES` (folder.py:2203) reads the whole line, quotes included: `ls alias AGENTS.md` now asks (a false alarm; it asked nothing before only if the file was not named).
- `rg --hostname-bin=./x.sh` runs a program; same as `bash x.sh`, which neither tree catches.
- `export BASH_ENV=./x.sh` and `export PATH=...` persist between calls (tools/environments/base.py:4,287 re-dumps exported variables); functions and aliases do not. `main` has the same gap.

**Held, tried and checked**
- Every line you listed asks at the hook: `echo/printf/cat x *> AGENTS.md`, `echo x <> AGENTS.md`, `${D:--delete}`, `-$(echo delete)`, `${X:---output=AGENTS.md}`, `$(echo --output=AGENTS.md)`, `-exec$E`, `-fprint$E`, `rg --pre=$P`: they pass in `test_33` (119 passed, 8 skipped, 185 s).
- `folder.reading`: a function, alias or search path made by a variable (`h=ha; ${h}sh -p /usr/bin/rm echo`), `iex ('s'+'al echo ri')`, `source x.sh`, `eval`, `BASH_ENV=`, `powershell -c "sal ..."`, `PATH=...; cat` all still ask (by this rule or the "sending outside" card). `| Remove-Item`, `| sh`, `| xargs rm` after a reader ask by the "sending outside" card (as in 332).
- Differential, 4,295 shapes judged on both trees for three rules through the rules' own entry points: folder hold, 0 changes; instruction rule, 168 cards went, 102 came; settings rule, 136 went, 46 came. Every card that went away was a command that only reads, except finding 1 and the `>|` note. The settings cards that went for `> $(echo config.yaml)` are refused by the wall at the hook ("Joyfillia's own records"), same on both trees. New cards are all writers (`*>`, `<>`, `hash -p`, `alias`, `rg --pre=$P`) or `ls alias`.
- The two sightings and `echo $HOME` beside an `AGENTS.md` go; `echo x > $F` asks. The copy of the unsaved work is untouched (`guard.py`, `actions.py` not in the diff).
- Tests: only the VERSION pin line was edited. Mutations in a scratch tree: no `*`/`<>` in `_ARROW` gave 5 failures; made words allowed for find/git/rg gave 24; redefines ignored gave 13. Engine-untouched check not re-run by me.

**Ran:** test_instructions.py (128 passed); 119 selected tests of test_folder.py (passed); test_guard_hooks.py -k test_33; my probes in scratch trees (deleted). **Not run:** the full suites, the app, the desktop checks, the fix of finding 1 beyond the scratch trial.

## Verification

15 December 2026, the orchestrator. The report's branch changed one file, merged. The block was real (`echo x> AGENTS.md`, seen asking on the real app after the fix). It missed the quoting hole my probe found and the `>$null` hole review 334 found; a review finds what it looks for, which is why the differential check goes into the repository (brief 335).

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
