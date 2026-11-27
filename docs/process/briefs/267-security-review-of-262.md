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

27 November 2026, reviewer (Fable 5.2, high). Read-only; nothing in the code changed. Lines at `a4e9dee978`; base `0b09a3009ec`. My one destructive probe ran in `/tmp`, on a fake data folder, removed after.

**Verdict: pass with should-fix.** Brief 262 does what it declares: the three fs doors, the fourth (default project folder), `low.py`, `openVerdict` and the terminal are closed, fail-closed, and well-tested (each refusal has an asserting test). The should-fix is the **fifth door the review was asked to find: the git bridge doors reach the data folder with no check.** It does not switch Low off or run a program, but a driven window loses the whole data folder in two calls.

**The doors (every `ipcMain.handle`/`on` that takes a path, name or folder from the window).**
| Door (file) | make/move/remove/write | through the check? | reaches data folder / a protected place? |
|---|---|---|---|
| `openDir`, `rename`, `writeText`, `trash` (`fs-ipc.ts`) | make / move / write / move | **yes** (`refusePlace`) | refused |
| `setting:defaultProjectDir:set` (`main.ts:16848`) | make | **yes** | refused |
| `git:worktreeAdd` → `ensureGitRepo` git init (`git-ipc.ts:44`, `git-worktree-ops.ts:186,194`) | **writes `.git`/`.worktrees/` in any folder** | **no** | **yes — inits a repo in the data folder** |
| `git:review:revert` → `checkout .` + `clean -fd` (`git-ipc.ts:86`, `git-review-ops.ts:497,503-506`) | **removes untracked files/dirs** | **no** | **yes — wipes the data folder** |
| `git:review:stage/commit/unstage` (`:80,92,84`) | write (index/worktree) | no | yes (cwd is window-chosen) |
| `plugin:installDesktop`/`removeDesktop`, `saveImageBuffer`, `savePastedText`, `saveClipboardImage`, `saveGatewayFile`, `logsRoot`, `desktopPluginsRoot` | write | no (main picks folder+name) | fixed subfolder / random name — cannot name the switch |
| `saveTextFileAs`, `selectSavePath`, `selectPaths`, `saveImageFromUrl`, `defaultProjectDir:pick`, downloads (`will-download`) | write | n/a | the Owner picks the path in a dialog |
| `pluginFiles:op` | make/move/write | its own data-folder guard | refused |
| read/show only: `readDir`, `gitRoot`, `reveal`, `readFileText`, `readFileDataUrl*`, `watchPreviewFile`, `normalizePreviewTarget`, `logs:reveal`, every `git:*` list/diff/status | — | — | read (not refused, by design) |

**Findings, ranked.**
1. **Should-fix (certain; pre-existing, out of 262's declared scope, but the hole the review asks for). The git doors are an ungated road into the data folder.** `git-ipc.ts` registers every handler with no `refusePlace` and no sender check; `resolveRequestedPathForIpc` (`hardening.ts:542`) hardens only path *syntax*, not the root. Two calls from a driven window: `git.worktreeAdd('<data folder>')` runs `git init` + an `--allow-empty` root commit there (`git-worktree-ops.ts:186-224`), then `git.review.revert('<data folder>')` runs `git clean -fd` (`git-review-ops.ts:503,506`), which **permanently deletes every untracked file** — the Vault, `config`, logs. Shown on real git in `/tmp`: a fake data folder with `vault.json`/`config.yaml`/`logs/` → after init + `clean -fd`, only `.git` remained (`Removing config.yaml / logs/ / vault.json`). It does **not** switch Low off (no regular file named `joybot-low-off` is made) and does **not** run a program (`git-careful.ts` empties hooks/filters/pager for the app's git); the harm is data loss. Fix: route the git doors' cwd (and worktree/tree ends) through the same `refusePlace('move'/'make')`, or restrict them to a known project root. 262's part-A inventory and `the-bridge-and-who-calls-it.md` cover only `fs-ipc.ts`; `git-ipc.ts` was never inventoried.
2. **Note (certain). `gh` runs without careful-git in a window-chosen cwd.** `reviewShipInfo`/`reviewPrList`/`reviewCreatePr` (`git-review-ops.ts:85,625,763`) shell `gh` (which shells `git`) in `repoPath` with the folder's own config active — unlike every other git call here. Narrow (needs a real GitHub remote + auth), so a note, but it is the one git path careful-git does not cover.
3. **Note (low). `ownerPlaces` omits `~/.ssh/config` and an editor's `tasks.json`.** `fs-ipc.ts:66` protects `.gitconfig` (runs when the Owner types `git`) but not `~/.ssh/config` (runs when the Owner `ssh`s — same bar) nor `.vscode/tasks.json` `runOn:folderOpen`. Each needs a further Owner act, so weaker than Start-up/profiles; worth adding for parity. OneDrive-redirected Documents and PowerShell 7 are handled (`app.getPath('documents')`).
4. **Note (expected, named in the brief). The version pin fails.** `test_tool_lines.py:1097` still pins `151`; `VERSION` is `153` → `1 failed, 513 passed`. Brief item 6 says the orchestrator moves it at the merge. No builder fault.

**Checked and sound.** `low.py:101` `off_file_there`: `os.lstat` + `S_ISREG` and no reparse point; a folder, symlink, junction or `OSError` all leave Low on (`is_on` → `nt and not False`); `test_low_switch.py` (6) covers each. `openVerdict` (`hardening.ts:370`) fails closed: an unreadable path and a `statSync` error → `refuse`; only the kept missing-local-file case → `open` (review 265 finding 2). Share → `show`, never followed (finding 1 of 265). `sessionFor` (`terminal-ipc.ts:448`) uses `event?.sender?.id`, so `resize`/`cwd`/`dispose` reject another window and an event naming none; `terminal-ipc-window.test.ts` proves it. No test deleted or skipped; the three changed match the approved Q1/Q2 word-for-word; every edit carries `JOYBOT:`.

**Only Windows / the real app can show** (developer tools; the data folder is `%LOCALAPPDATA%\…`):
1. `hermesDesktop.git.worktreeAdd('<data folder>')` then `hermesDesktop.git.review.revert('<data folder>')`: the data folder's files are gone, `.git` remains — finding 1 on Windows (shown on Linux git here).
2. `writeTextFile`/`rename`/`openDir` into the Start-up folder, a PowerShell profile, `.gitconfig`, `userData`: each refused, also by an 8.3 short name and a junction (262's own list).
3. A hand-made folder `joybot-low-off` in the data folder: the next command still runs at Low.

**Commands (last lines).** From `apps/desktop`, umask 022, node 26.13.1: `Test Files 15 passed (15)`, `Tests 139 passed (139)`. From root (test-env python): `test_low*.py` → `59 passed, 54 skipped`; `test_tool_lines.py` → `1 failed, 513 passed, 9 skipped` (the pin, finding 4). Ruff `All checks passed!`. Engine untouched (`git diff --stat v0.23.1 -- agent gateway …`): empty.

## Verification

27 November 2026, by the orchestrator. Taken as written: **pass with should-fix**; none of it repeated by me yet. Finding 1 (the git doors) is wider than the data folder: the same two calls on any folder that is not yet a repository bin every file in it, the Owner's documents included. It is older than brief 262 and gets its own brief, 268, approach first. Findings 2 and 3 go with it. Only this file is on `main`.
