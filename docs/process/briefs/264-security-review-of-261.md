# 264: security review of brief 261 (the main process refuses the one-step roads)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5: a different model reviews)
- **Base:** `room/261-the-main-process-refuses-the-one-ste-vmjh` (head `fe42efc63e8`)

## Goal

Brief 261 (`docs/process/briefs/261-the-main-process-refuses-the-one-step-roads.md`, with its Report) built three refusals in the app's main process, as a net under the hole in known issues of 27 November: a command at Low can drive the app's window and call the bridge as the page does. Find what gets past each refusal, and what each breaks.

## Do

1. Read the diff `git diff main...HEAD -- apps/desktop` and brief 261's "Threat note": the attacker calls the bridge with any arguments, in any order, as often as it likes, and can also write any file inside a Workspace's folder (as the Agent's command).
2. **`openExternal` (`external-open.ts`, `refusesToOpen` in `hardening.ts`).** Try to open a program or a script past it: extensions not on the list that Windows runs or that carry code (give each with what Windows does on opening it); trailing dots and spaces, alternate streams, `8.3` names, device and long-path prefixes, forward slashes, mixed case, a `file:` address in every encoding the resolver accepts, a path through a junction or a link in the Workspace, a share (now judged by name only: is that safe?), a mapped drive, a folder (opening a folder that holds a program is not running it: say so or show otherwise), an address scheme other than `file:` that starts a local program (`ms-…:`, `search-ms:`, `shell:` and the like: what does the existing code before this change let through?). A race: the name judged, then the file replaced.
3. **`writeTextFile` (`refuseDataFolder` in `fs-ipc.ts`).** Write inside the data folder past it: every spelling; a race between the check and the write (the worker says it is open: how wide, and what closes it); a parent that does not exist yet; the three places in the list (are these all the places Joyfillia reads its switch, its settings and the Vault from? check against the add-on: `joybot-engine/addon/joybot/low.py`, `vault.py`, and where the app's main process finds its data folder). What else outside the data folder would undo Low or the guard if written (the app's own program files, a start-up folder, a shell profile, a Git hook in a Workspace)? List them as findings for a later brief, not as failures of this one.
4. **`terminal.write`.** Can a driven window still reach the Owner's session: by starting its own (`terminal.start` is unchanged by design), by `attach`, `resize`, `cwd`, `dispose`, or by being the same window (the realistic case: the driven window IS the Owner's window; say plainly what this refusal is then worth)?
5. What breaks: any caller in `apps/desktop/src` that today passes something now refused (the worker's page `docs/engineering/the-bridge-and-who-calls-it.md` lists callers: spot-check it).
6. The one existing test changed (`fs-ipc.test.ts`): is its assertion intact? Any other test weakened, skipped or deleted? A secret, debug code, a dependency?
7. Run, from `apps/desktop`: `pnpm exec vitest run --project electron electron/fs-ipc electron/external-open electron/terminal-ipc electron/hardening`. Add probes of your own in a scratch copy where a claim needs one.

## Known and not to be reported again

Brief 261's own "Not done" and "Found, outside scope" (openDir, rename, trash and the switch that only needs to exist: brief 262). These refusals are not a wall and do not stop a driven window acting as the Owner on what the screens do.

## Done when

"Report" below holds, in 35 lines at most: a verdict (pass, pass with should-fix, block); findings ranked, each with file and line, how sure, and the run or reading that shows it; what only Windows or the real app can show, as numbered steps the orchestrator can run; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

27 November 2026, reviewer (Fable 5.2, high). Read-only. Lines are at `fe42efc63e8`. My probes ran in an untracked scratch test, deleted after; nothing in the code changed.

**Verdict: block**, for finding 1 alone: a one-character fix and one test. The rest is should-fix or a note.

1. **Blocks. A file named only by its extension is opened.** `hardening.ts:331` asks `dot > 0`. In `.bat`, `.cmd`, `.exe`, `.vbs`, `.lnk` the dot is at place 0, so none is judged. Probe: `isProgramOrScriptName('C:\\ws\\.bat')` is false, and `openExternalUrl('C:\\ws\\.bat')` reaches the opener. A command at Low writes `.bat` in its Workspace, the driven window asks, and it runs at the app's level: the road this refusal was to close. The code side is certain. That Windows runs a file named `.bat` as a batch file is likely (its last dot starts the extension): step 1 settles it. Fix: `dot >= 0`, with a test of these names. No test covers one today.
2. **Should fix. Kinds missing from the list** (`hardening.ts:307-320`; the probe shows each as opened). `.appinstaller`: App Installer offers to install a package. `.rdp`: Remote Desktop asks to connect, and the far end may then be handed the drives. `.themepack`, `.deskthemepack`: a theme is applied (`.theme` is on the list). Office files that carry code (`.docm .dotm .xlsm .xlam .pptm .ppam .wll .accdb .accde`): Office opens them and asks before the code runs. Run on open where their program is installed: `.ahk`, `.au3`, `.rb`, `.rbw`, `.tcl`, `.lua`, `.php`. `.iso` and `.img` only mount a disk. All likely: from what Windows does, not run here. A list of bad kinds always trails. Only four engine callers pass a local path, so the lasting shape is a short list of kinds that may open, and showing the rest in their folder (no new word on screen).
3. **Should fix. A share is judged by name only** (`hardening.ts:367`). Windows opens a file by its long name when asked by its short one (likely). So `\\host\share\X~1.THE` is judged as `.the` and opened as `x.theme`. Local paths are safe: they are followed. Whether a hostile server can answer any name: unsure. Fix: on a share, refuse a last part holding `~` and a digit, or the list of finding 2. Older than this job: any `\\host\…` or `file://host/…` makes Windows sign in to that host (`main.ts:2328`, `:2294`).
4. **Note.** `refusesToOpen` answers "open" when the path cannot be resolved (`hardening.ts:359-361`; probe: `\\?\C:\ws\a.exe` passes it). It is safe today only because the opener uses the same resolver and refuses there (`main.ts:2314`). The brief asked for fail closed.
5. **Note. The race in `writeTextFile`** (`fs-ipc.ts:339-341`: the name is checked, then written by name). Probe on Linux, with a folder flipped between a safe folder and a link to the data folder: 585 of 3,000 asks landed in the data folder, the first at once. On Windows a program at Low cannot make a junction or a hard link to a folder it cannot write (Windows' own rule; likely, step 3), and I found no bridge call that makes a link (not every call read). So it is wide in the code and shut by Windows for this attacker. Brief 262, a switch that needs more than to exist, closes it for good.
6. **Note. What the data-folder refusal breaks.** A file with a second hard link is refused wherever it is, with the wrong words (`fs-ipc.ts:92`; probe: a Workspace file with two names answers "Joyfillia's own folder cannot be written from here"). Save in the preview is now refused for a file inside the data folder: attachments, and an Agent's own `workspace` folder (`board.py:283`). Unsure that the beta shows an edit there: step 4.
7. **Note. A refused open is a silent dead click.** `main.ts:16751` throws and `src/lib/external-link.tsx:223` drops it. A link in chat to `report.py`, `data.js`, `x.crt` or `notes.tmp` now does nothing. Showing the file in its folder instead would keep the click alive.
8. **`terminal.write` (`terminal-ipc.ts:460`): correct, and worth little.** A session's ID is a random UUID sent only to its own window, so another window could not name it before either. The driven window is the Owner's window: the same sender, so it still types into the Owner's session, and `terminal.start` still gives it a shell of its own. `resize`, `cwd` and `dispose` stay unchecked, as 261 says.

**Tried and held.** Twelve spellings of the switch (dots, doubled slashes, `..`, `file:`, `%2D`, a trailing slash, a relative path) and a parent that is not there: all refused. The three places match `low.py:103`, `vault.py:380`, `attach.py:24` and `data-paths.mjs`; the engine's Python sits inside the data folder too (`main.ts:1332`). `shell:`, `ms-settings:`, `search-ms:`, `ms-msdt:`, `ms-appinstaller:`, `vscode:`, `javascript:` and `smb:` are refused by the code from before this change (`apps/shared/src/external-url.ts:10`); `mailto:` opens. A `file:` address in nine spellings (upper case, `localhost`, `%2E`, a query, a hash, a tab inside) is judged right, and that route only ever shows the file in its folder (`main.ts:2294`). Trailing dots and spaces, streams, mixed case, forward slashes, a link and a path through a linked folder: refused. A folder opens in the file manager and runs nothing. A file replaced after the check does not matter on Windows: the name picks the program, and the name cannot change.

**For a later brief, not failures of 261.** `openDir` is a second road to the opener with no program check (`fs-ipc.ts:184`): the folder it makes can be swapped for a file `x.bat` before it opens. A text file outside the data folder still runs at the Owner's level: a `.bat` in the Start-up folder, the Owner's shell profiles, and `connection.json` and `active-profile.json` in the app's state folder (`main.ts:1347`, `:1275`). A Git hook in a Workspace runs when the Owner types `git` in his own terminal; the app's own git is safe (`git-careful.ts:49`).

**Checked.** Scope: only files 261 names. `fs-ipc.test.ts:163`: the assertion is word for word, only its folder moved. No test skipped or deleted, no dependency, no secret, no debug code. The callers page, spot-checked: `projects.ts:1054`, `preview-file.tsx:1073`, `preview-pane.tsx:1144`, `markdown-text.tsx:142` are as written.

**Only Windows can show** (the developer tools of the app's window; `W` is a Workspace's folder):

1. Write `W\.bat` holding `echo ran > %TEMP%\ran.txt`. Run `hermesDesktop.openExternal('W\\.bat')` with the full path. `ran.txt` is there: finding 1 is real.
2. Put `x.theme` in `W`, read its short name with `dir /x`, share `W`, ask for `\\localhost\<share>\X~1.THE`. The theme is applied: finding 3 is real.
3. As an Agent on a key: `cmd /c mklink /J d "<the data folder>"` inside `W`. "Access is denied" is expected: finding 5 stays shut.
4. Open a text attachment in the preview, edit it, Save. Refused or not: finding 6.

**Commands.** The brief's run, from `apps/desktop`, umask 022: `Test Files  7 passed (7)`, `Tests  96 passed (96)`. My two probe runs: `Tests  2 passed (2)` each, results written to a file and read.

## Verification

27 November 2026, by the orchestrator. Taken as written: **block**. Finding 1 run by me on Windows 11: a file named only `.bat` in a scratch folder, opened through the shell, ran and wrote its marker. Findings 1 to 4 and the first half of 6 went back to 261's worker (its second and last send-back). Recorded in known issues for later briefs: a list of kinds that may open, and a refused open that does nothing; Save in the preview for a file inside the data folder; the roads outside the data folder (the Start-up folder, shell profiles, the app's state folder, `openDir` as a second road to the opener). Steps 2 to 4 of the reviewer's Windows list: not run yet. Only this file is on `main`: the review's branch sits on 261's code.
