# 284: review of "a folder's identity, read whole" (281)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: the guard on file writes
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the diff `main...origin/room/281-a-folder-s-identity-read-whole-opus-ccu8`
- **Approach first:** no

## Goal

The guard told folders apart by `dev` and `ino` read as ordinary numbers; on Windows two folders could round to one, so a Workspace file was refused as "Joyfillia's own folder". The diff reads the identity whole in one function. Say whether it is right, and whether it opened anything.

## Read first

- `docs/process/briefs/281-a-folders-identity-read-whole.md`, whole, with its Report
- The diff: `apps/desktop/electron/plugin-files-guards.ts` (`wholeIdentity`), `plugin-files-ops.ts` (`sameFile`, `identityOrNull`, `refuseMoved`, `refuseChanged`, the exclusive write, the move), `plugin-files.ts` (`resolve`), and the three test files

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents.

## Constraints

Look for, by name:

1. **Both directions.** Different folders now differ. Is there any path where the same folder under another name (a junction, a mount, another spelling, a short name) now reads as different and so is let through where it was refused before?
2. **Two reads where there was one.** `resolve` reads the whole identity and then `lstat` separately; the root reads `stat` and then the identity. Between the two a path can be swapped. For each pair: which outcome can a swap produce, and is every one a refusal? The same for `refuseMoved` (the handle's identity and the path's).
3. **`null`.** `sameFile(null, null)` is false by the new code. Find each caller: is "no identity" always a refusal, and never "nothing to compare, go on"?
4. **Errors.** `wholeIdentity` throws what the read throws; `identity` turns that into null; `identityOrNull` only for a missing entry. Is any error now swallowed that was a refusal before, or thrown where a result (`ok: false`) was promised?
5. **Other comparisons by `ino`** left as numbers anywhere in `apps/desktop/electron/` (the worker left two that only notice a change: agree or not, with the reason).
6. **The tests:** does each new test fail on `main`'s code (run it against `main`'s three source files) and does any assert less than before? The engine's mount test was changed by one line: is what it asserts unchanged?
7. Anything weakened, a dependency, a secret, debug code.

## Threat note (tier 3 only)

Wrong one way, a person's file is refused. Wrong the other way, the data folder, or a file outside a granted folder, is written through a second name or a swapped file.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), and the smallest fix; what you could not check (Windows itself). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

(The reviewer writes this. 40 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
