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

(The worker writes this.)

## Verification