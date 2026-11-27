# 261: the app's main process refuses the one-step roads from a driven window (the parts that show nothing new on screen)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A net under the most serious open hole
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** no. The approach is brief 259's part 5 and part 7 (on `main`), slice 1, **less everything that asks with a dialog**: a dialog is new on screen and waits for the Owner's yes to a drawing. Where 259 and the code disagree, stop and report

## Goal

Known issues, 27 November 2026: an Agent's command at Low can drive the app's window process, and through the app's bridge reach, in one step each, a shell at the app's own level, any file opened with its program, and a text file written anywhere (the switch that turns Low off included). No wall closes that for the beta (brief 259). This job takes away what can be taken away without drawing anything new: the main process refuses the asks no screen of Joyfillia needs.

Today's problem: not solved (a driven window is still the Owner's screen); three one-step roads become two fewer or narrower. The next change: each refusal sits in the handler that owns the call, as `refuseDoorKey` does today, so the later dialogs are one more branch in the same place.

## Read first

- `docs/process/briefs/259-low-and-the-window-process-a-second-approach.md`: parts 5 and 7; `docs/process/known-issues.md`, the entry of 27 November on this hole
- `apps/desktop/electron/`: the handlers for `writeTextFile`, `openExternal`, `terminal.start`, `terminal.write` (`terminal-ipc.ts:369-460`), their tests (`fs-ipc.test.ts` and beside), and `refuseDoorKey` in `hardening.ts` with its tests (the pattern to copy)
- `JOYFILLIA.md` rule 5: every edit in the engine's app carries a `JOYBOT:` comment that says why

## Build, tests first, each seen failing

1. **`writeTextFile` refuses any path inside the data folder** (Joyfillia's own settings, the switch that turns Low off, the Vault's folder): as written, through a link or junction, by a short name, with a long-path prefix, in another letter case. First show, by reading and by a test of today's behaviour, which of Joyfillia's own screens and which of the engine's write there through this call today; if any screen the beta shows needs it, stop and report which.
2. **`openExternal` with a local path refuses programs and scripts**: by extension (give the list and where it comes from), and a link or shortcut that resolves to one; a `file:` address is judged as the path it names. Web addresses unchanged. Other local files: **unchanged in this job** (259 would ask with a dialog: not now). Say in the Report which screens call it with a local path today.
3. **`terminal.write` refuses a session another window started**, as attach already does (`terminal-ipc.ts:457`).
4. **`terminal.start`: not changed in this job.** In the Report, say who calls it in the beta's screens (file and line), so the Owner can choose between no own terminal in the beta and a terminal behind a dialog.
5. Slice 0 of 259 as a reading, not a run: from the code, the list of bridge calls Joyfillia's beta screens make, and the list no screen of the beta makes at all (candidates to refuse outright later). A table in the Report or in `docs/engineering/the-bridge-and-who-calls-it.md`.

## In scope

`JOYBOT:`-marked edits in the handlers named above and in `hardening.ts`; tests beside them; the new docs page if needed; "Report" in this file.

## Not in scope

Any dialog, any word on a screen, the renderer (`apps/desktop/src`), `terminal.start`'s behaviour, the add-on, the engine's Python folders, any existing test (none changed, skipped or deleted; if one must, stop). Known issues, the ledger, the board.

## Constraints

- A refusal answers the caller with an error the existing callers already handle; nothing is thrown that crashes the main process. Fail closed: a path that cannot be resolved is refused.
- "Inside the data folder" is asked in one place; reuse what `refuseDoorKey` uses. Do not write a new path comparison if one is there.
- No new dependency. Name no other product outside `docs/process/`.

## Threat note

The attacker is code running in the window process, put there by an Agent's command at Low: it calls the bridge exactly as the app's own page does, with any arguments, in any order, as often as it likes. These refusals do not stop it acting as the Owner on what the screens legitimately do (answering a card, raising a Budget): say so in the Report, in one sentence, so nobody reads this job as a wall.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- From `apps/desktop`: `pnpm run typecheck` and `pnpm run lint` pass (0 errors, the warning count unchanged); your new tests and the existing tests of the files you touched pass; `pnpm exec vitest run --project ui src/plugins/joybot` passes; the platform tests of the files you touched (`pnpm run test:desktop:platforms` or the part of it that covers `electron/`: say which you ran) show nothing that passed before failing now.
- The engine check prints nothing; every edit carries a `JOYBOT:` comment.
- The Report (30 lines at most): each of the five points with file, line and test; the commands and their last lines; the two questions; what is not done; what only Windows or the real app can show (the orchestrator runs it there).

## Stop and report if

- the same error or failed check comes a second time
- a screen the beta shows needs one of the calls you would refuse
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification