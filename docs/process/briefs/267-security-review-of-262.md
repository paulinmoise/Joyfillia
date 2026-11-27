# 267: security review of brief 262 (the other bridge calls that undo Low)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/262-the-other-bridge-calls-that-undo-low-tbwg` (head `a4e9dee9782`); it sits on brief 261's branch (`0b09a3009ec`), reviewed in 264 and 265

## Goal

Brief 262 (`docs/process/briefs/262-the-other-bridge-calls-that-undo-low.md` on this branch: Approach, the orchestrator's answers are in the ledger of 27 November, Report) widened brief 261's net: every bridge door that makes, moves, removes or writes a path asks one check; one function says open, show or refuse; `low.py` takes only a regular file as the switch. Find what still switches Low off or runs something from a driven window in one or two steps, and what an ordinary person now loses.

## Do

1. `git diff 0b09a3009ec..HEAD`. The attacker: code in the window process, any bridge call, any arguments, any order, any number of times; it also writes any file inside a Workspace's folder as the Agent's command at Low.
2. **Every door.** List every `ipcMain.handle` and `ipcMain.on` in `apps/desktop/electron` that takes a path, a folder or a name from the window (not only `fs-ipc.ts`: `main.ts`, the plugin doors, the preview, downloads, images, settings, the updater, the terminal). For each: does it make, move, remove or write; does it go through the check; if not, can it reach the data folder or one of the new protected places? A table. This is the heart of the review: the builder found a fourth door (the default project folder) only by looking; find the fifth.
3. **The check itself** (`refuseDataFolder` with `how`: write, make, move): for `make`, the first folder `mkdir -p` would make; for `move`, a path that holds a protected place; both ends of a rename; every spelling review 264 tried, on the new doors. A rename of a folder ABOVE the data folder; a rename INTO a protected place from a Workspace (a file the Agent wrote becoming a Start-up script).
4. **The protected places**: how each path is found (environment variables a program at Low could have set for the app? a moved Start-up folder; a OneDrive-redirected Documents; PowerShell 5 and 7; `.bashrc`, `.bash_profile`, `.profile`, `.zshrc`); what is missing (the Owner's `.ssh`, `.npmrc`, an editor's settings and tasks, a scheduled task's script, the Desktop: say for each whether a text file there runs without a further act of the Owner).
5. **Open, show, refuse** (`openVerdict`): does "show" ever run something (the file manager selecting `x.bat`; a folder with a `desktop.ini`; a `.lnk`); a share shown: does showing make Windows sign in to that host (older than this job: say so)? Fail closed everywhere review 265's finding 2 asked?
6. **`low.py`**: a regular file only. Who can make a regular file there (the three bridge doors now refuse; what else at Medium that a driven window reaches: a download, an image save, an attachment copy, the engine's own file tools called through the app's socket as the Owner)? Is "an error leaves Low on" true on every path through the function? `VERSION` is 153 and the pin in `test_tool_lines.py` is not moved: the orchestrator moves it.
7. **Tests.** The three existing tests changed (`fs-ipc.test.ts` two, `terminal-pty-dispose.test.ts` one): assertions word for word? Anything else changed, skipped, deleted? Take each new refusal's line out in a scratch copy: which fail no test?
8. Run, from `apps/desktop`: `pnpm exec vitest run --project electron electron/fs-ipc electron/external-open electron/terminal electron/hardening`; from the root: `python -m pytest joybot-engine/tests/test_low.py -q -p no:cacheprovider` (and the other `test_low*` files); ruff.

## Known and not to be reported again

`terminal.start` and `openInTerminal` give a shell at the app's level (the Owner's decision is asked); these refusals are not a wall; a Git hook in a Workspace; a refused or shown file is a click that does less than before; brief 262's own "Still open".

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, block); the table of doors; findings ranked, each with file and line, how sure, and the run or reading that shows it; what only Windows or the real app can show, as numbered steps; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification