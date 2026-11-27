# 265: second security review of brief 261, after its last send-back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/261-the-main-process-refuses-the-one-ste-vmjh` (head `0b09a3009ec`)

## Goal

Review 264 (`docs/process/briefs/264-security-review-of-261.md` on `main`, "Report" and "Verification") blocked brief 261 on finding 1. Five fixes went back to the builder; they are the commits after `fe42efc63e8` on this branch. Say whether each is closed and whether the fixes opened anything.

## Do

1. `git diff fe42efc63e8..HEAD -- apps/desktop`. Brief 261's Report (its last part) says what was done.
2. For each of the five (a file named only by its kind; the kinds added; a short name on a share; a device or long-path prefix; a hard-linked file's own words): closed? Take the fixing line out in a scratch copy: does a test fail? Probe round each: `..bat`, `. bat`, `.bat.`, `.BAT `, `x.bat::$DATA`, a name that is only dots; `~` rules that refuse an ordinary file (`report~1.pdf` on a share: is refusing it acceptable, and is it only on a share?); a prefix form the new check misses (`\\?\UNC\`, `//?/`, `\??\`); the builder's own extra fix (the hard-link check now reads the real file: right? can it be made to read the wrong one?).
3. Anything an ordinary person does that is now refused and was not before this branch: list each with how sure.
4. Was any test from `main` changed beyond `fs-ipc.test.ts:163`? The builder changed one of its own tests' expected words: is the new expectation at least as strict?
5. Run, from `apps/desktop`: `pnpm exec vitest run --project electron electron/fs-ipc electron/external-open electron/terminal-ipc electron/hardening`.

## Not to be reported again

What review 264 recorded for later briefs (the list of kinds that may open, the race, Save in the preview, the terminal, `openDir`, places outside the data folder).

## Done when

"Report" below holds, in 20 lines at most: a verdict (pass, pass with should-fix, block); findings with file, line, how sure and the run that shows it; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

**Verdict: pass with should-fix.** 27 November 2026, reviewer (Fable 5.2, high), read-only; lines are at `0b09a3009ec`. Review 264's blocker is closed. All five are closed as asked, and each fixing line taken out turns a test red. The should-fix is finding 1: the share rule. Probes and mutations ran in a scratch copy (a second worktree in `/tmp`, removed after); nothing in the code changed.

**The five.**
1. **Named only by its kind** (`hardening.ts:339`): closed. `dot > 0` again fails "a file named only by its extension". Refused by probe: `.bat`, `..bat`, `.bat.`, `.BAT `, `x.bat::$DATA`, `.bat::$DATA`, `x.txt:y.bat`, `x.bat\.`, `file:///C:/ws/%2Ebat`. Not refused, and right: `. bat` (Windows reads no kind after a space: likely) and a name of only dots (it cannot exist).
2. **Kinds added** (`:319-323`): closed. Each of the three lines removed fails "the kinds review 264 found missing". 173 kinds, none twice.
3. **A short name on a share** (`:347`, `:382`): closed for the short names Windows itself makes; the old `return false` fails its test. The rest is finding 1.
4. **A prefix** (`:374`): closed. `return false` fails "a device or long-path prefix". Refused: `\\?\C:\`, `\\.\`, `\\?\UNC\` in either case, `//?/`, `/\?\`, `\\?\GLOBALROOT\`, `\\?\Volume{…}\`. `\??\` with backslashes is not read as a path and is answered invalid; as `/??/C:/…` it resolves to `C:\??\C:\…`, a name Windows cannot hold (likely). A `file:` address cannot spell a prefix: the reader refuses it and `main.ts:2253` returns without opening.
5. **A hard link** (`fs-ipc.ts:104-107`): closed, and reading the real file is right. Four mutations (no check; the name asked, not the real file; the data folder's words; the check put first again) each fail the hard-link test. Probe: a link, a chain of two links and a path through a linked folder, each to a file with two names, are refused in the new words; a file with one name, a link to one and a new file are allowed. I found no way to make it read a file other than the one the write lands in, the known race aside.

**Findings.**
1. **Should fix. The share rule misses some short names and refuses some ordinary ones** (`hardening.ts:347`, `/~\d/`). Missed, certain in the code (probe with Windows' path rules: `\\nas\share\X0ABCD~K.THE` and `\\nas\share\NOTES.TXT` reach the opener). The usual file server of a Linux box or a home storage box shapes a short name `Annnn~n.AAA`, with a letter after `~` 26 times in 36 (read in its source, `source3/smbd/mangle_hash2.c`; its newer versions make short names only when set to: likely). A short name set by hand has no `~` at all (unsure: it needs rights on the server). Kinds a short name hides, since their three-letter cut is not on the list: `theme themepack settingcontent-ms library-ms searchconnector-ms website diagcab jnlp docm xlsm pptm accdb` and 28 more. As in 264's finding 3, all of it rests on Windows opening by the long name: 264's step 2, still not run. Refused though ordinary, certain: `\\nas\photos\IMG_20240101_120000~2.jpg` (phones name an edited photo so: likely), `report~1.pdf`, a folder `trip~2`. That is only on a share, on Windows: `C:\ws\report~1.pdf` and a mapped drive are followed as before. Acceptable for a beta, not good. One rule mends both sides: on a share, refuse a last part that fits eight-and-three and holds `~`. The lasting one, since this is the second patch on "a share is judged by its name": on a share, show the file in its folder and never open it. It belongs with the later brief on kinds that may open.
2. **Note.** `refusesToOpen` still answers "open" for a path the rules cannot read for any other reason (`:374`, code `invalid-path`). Safe, because both openers refuse by the same rules (`main.ts:2253`, `:2314`). `return true` there passes all 76 tests of the three files (run), and is the fail-closed 261 asked for.
3. **Note, unsure.** `x.vbſ` (a long s) is not refused; whether Windows reads it as `.vbs` I cannot say from here. Older than this send-back. Windows settles it: make the file, open it from the developer tools.

**Now refused, and not before this branch** (certain in the code, by probe or by the builder's own test). From this send-back: `.xlsm .docm .pptm .accdb` (ordinary Office files), `.rdp .php .rb .lua .tcl .ahk`; a file or folder named only `.tmp`, `.app`, `.url`; finding 1's names on a share; Save on a link to a file with two names. Older, and not in 264: a folder whose name ends in a listed kind (`node.js`, `my.app`), since the check never asks whether it is a folder. Each is a click that does nothing, which is known. A `\\?\` path was refused before this branch too.

**Tests.** Of the tests on `main`, only `fs-ipc.test.ts:163` differs (the modified files against the merge base). The builder's changed hard-link test is stricter than before: it still demands a refusal in exact words, covers two more files, forbids the data folder's words for them and demands those words for a name inside the data folder. Nothing skipped or deleted; no dependency, secret or debug code; every edit carries `JOYBOT:`; only files in 261's scope moved.

**Commands** (from `apps/desktop`, umask 022, node 26.12.1, pnpm 12.15.0). The brief's run: `Test Files  7 passed (7)`, `Tests  100 passed (100)`. Ten mutation runs: each `Tests  1 failed`, the test named above; the eleventh is finding 2's, and passes. Three probe files: `Tests  1 passed (1)` each, their results written to a file and read. Lint on the four changed files: no output. Typecheck: not run.

## Verification

27 November 2026, by the orchestrator. Taken as written: **pass with should-fix**; none of it repeated by me. 261's two send-backs are used, so the should-fix goes to the next brief, not back: on a share a file is shown in its folder and never opened (finding 1), `refusesToOpen` fails closed (finding 2), a folder whose name ends in a listed kind opens as a folder. In known issues. Only this file is on `main`.
