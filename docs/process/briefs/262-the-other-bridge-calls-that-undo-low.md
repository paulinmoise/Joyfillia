# 262: the other bridge calls that undo Low, and what reviews 264 and 265 left of the open refusal

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A net under the most serious open hole; not a wall
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `room/261-the-main-process-refuses-the-one-ste-vmjh` (brief 261's code, reviewed twice, passing on Windows; not on `main` yet)
- **Approach first: yes.** Return part A before any code: for each point below the file and line, the check you will reuse, the callers among the beta's screens that would be refused (from `docs/engineering/the-bridge-and-who-calls-it.md`, re-read against the code), the order of slices, the risks. Stop there and report. I answer, then you build.

## Goal

Known issues, 27 November 2026 (three entries: "Low is switched off by three more calls", "What brief 261's refusals leave", "The open refusal of brief 261: what review 265 left"). A driven window calls the bridge as the page does. Brief 261 refused a text write into the data folder and the opening of programs. These are the roads next to it.

Today's problem: Low can still be switched off from the window in one step. The next change: every door of the bridge that names a path asks the same two questions in the same place (is it Joyfillia's own; would opening it run something), so a new door is one line.

## Read first

- Brief 261 with its Report; reviews 264 and 265 (`docs/process/briefs/264-…`, `265-…` on `main`), every finding and "For a later brief"
- `apps/desktop/electron/fs-ipc.ts` (`refuseDataFolder`, the handlers `openDir`, `rename`, `trash`, and every other handler that takes a path: list them all in part A), `hardening.ts` (`refusesToOpen`), `external-open.ts`, `terminal-ipc.ts`
- `joybot-engine/addon/joybot/low.py:103` and its tests: how the switch is read

## Build, tests first, each seen failing (after my yes to part A)

1. **Every bridge handler that makes, moves, removes or writes a path refuses the data folder**, through the one check: `openDir` (it makes folders), `rename` (both ends), `trash`, and any other you find. Reading is not refused.
2. **The switch must be a regular file the Owner's side wrote.** In `low.py`: a folder or a link named `joybot-low-off` does not switch Low off (it fails towards Low on). Say what else `low.py` could ask cheaply (the file's level is Medium or higher, as the Vault's label check does) and whether to; raise `addon/joybot/VERSION` and the pin in `joybot-engine/tests/test_tool_lines.py`.
3. **Places outside the data folder where a written text file runs at the Owner's level**: the Start-up folders, the Owner's shell profiles (PowerShell, Git's shell, `cmd` AutoRun is registry: say so), the app's state folder (`connection.json`, `active-profile.json`). `writeTextFile`, `rename` and `openDir` refuse them. Give the list and where each path comes from; no path of a real person in the code or tests.
4. **`openDir` opens only a folder**: what it opens is checked after it is made (a folder swapped for `x.bat` is refused), or it shows the place in the file manager instead of opening it. Choose in part A.
5. **On a share, a file is shown in its folder, never opened** (review 265, finding 1; this replaces the `~` rule). No new word on screen: the file manager opens.
6. **`refusesToOpen` fails closed** for a path it cannot read, except the two cases the existing tests hold (a missing local file, a share): review 265, finding 2. A folder whose name ends in a listed kind (`node.js`) opens as a folder.
7. **`terminal.resize`, `cwd`, `dispose`** check the sender as `write` now does.

## Not in scope

Any dialog or new word on a screen; `terminal.start`; the renderer (`apps/desktop/src`); a list of kinds that may open (its own brief, a change of behaviour the Owner sees); the engine's Python folders; any existing test (if one must change, stop and report which and why); known issues, the ledger, the board.

## Constraints

- One place asks "is this Joyfillia's own" and one asks "would opening this run something". No second comparison.
- Fail closed. A refusal answers with an error the callers already handle; nothing crashes the main process.
- Every edit in the engine's app carries a `JOYBOT:` comment that says why. No new dependency. Name no other product outside `docs/process/`.
- Tests take the platform as a parameter where they can, so the Windows rules run on every computer; say what only my Windows run can show.

## Threat note

The attacker is code in the window process, put there by an Agent's command at Low: any bridge call, any arguments, any order, any number of times; it can also write any file inside a Workspace's folder. It cannot write the data folder itself (Low) and cannot make a junction to a folder it cannot write (Windows's rule; unproven here). These refusals do not stop it acting as the Owner on what the screens do. Say so in the Report in one sentence.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- Part A is in the Report and answered by me before code.
- From `apps/desktop`: typecheck and lint pass (0 errors, 431 warnings); `pnpm exec vitest run --project electron electron/fs-ipc electron/external-open electron/terminal-ipc electron/hardening` passes; `pnpm exec vitest run --project ui src/plugins/joybot` passes (2,269); the whole `test:desktop:platforms` shows no test failing that passes on the base.
- From the root: the add-on tests you touched and `joybot-engine/tests/test_low*.py` pass; ruff clean; the engine check prints nothing.
- The Report (35 lines at most): each point with file, line and test; the commands' last lines; the two questions; what is not done; what only Windows or the real app can show, as numbered steps.

## Stop and report if

- the same error or failed check comes a second time
- a screen the beta shows needs a call you would refuse
- an existing test must change
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification