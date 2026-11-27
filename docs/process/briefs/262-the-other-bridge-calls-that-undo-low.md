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

**Part A: the approach.** 27 November 2026, worker (Opus 5.5, high). No code yet. Lines are at `0b09a3009e`. **Five yeses are needed (Q1 to Q5, at the end).**

**Doors that take a path** (`fs-ipc.ts` unless named). They make, move, remove or write: `openDir` :180 (`mkdir -p` :188, then `openPath` :189); `rename` :290 (both ends, same folder); `writeText` :321; `trash` :353; **found: `setting:defaultProjectDir:set`** (`main.ts:16832`, `mkdirSync` of any path at :16837: a second way to make `joybot-low-off` in one step). They read or show, and stay as they are: `readDir` :126, `gitRoot` :145, `reveal` :151, `readFileText`/`readFileDataUrl*` (`main.ts:16109-16151`), `watchPreviewFile`/`watchDirectory` (:16342-16344), `normalizePreviewTarget`. They write where main chooses the folder and the name, so they cannot make the switch: `saveImageBuffer` (`userData/composer-images`, random name, `main.ts:5600`), `savePastedText` (`composer-paste.ts:18`), `logsRoot`/`desktopPluginsRoot` (fixed names; a profile name only), `installDesktop`/`removeDesktop` (a folder name under `desktop-plugins`; the bridge page's section 5 already lists them as candidates to refuse outright: not in this brief). The Owner picks the place in a dialog: `saveTextFileAs`, `selectSavePath`, `saveGatewayFile`, `saveImageFromUrl`. The plugin file door (`pluginFiles:op`) has its own data-folder guard.

**The one check, "is this Joyfillia's own".** `refuseDataFolder` (`fs-ipc.ts:67`) stays the only comparison (it uses `realRoots`, `insideLoose`, `protectedIdentityWithin`). It grows one option, `how`: `write` (today's: the parent must resolve; also the hard-link rule), `make` (the first folder `mkdir -p` would make is checked; its parent must resolve), `move` (no hard-link rule; refused also when the path *holds* a protected place, so a folder above the data folder or above Start-up cannot be renamed or binned, and a copy built elsewhere cannot be renamed into place). One registered closure in `registerFsIpc` calls it, so a new door is one line. `defaultProjectDir:set` gets that line through the same export (`main.ts`, `JOYBOT:`).

**Point 3, the places** (one pure function, every path a parameter, so the Windows list runs in tests on Linux; main passes them in through `FsIpcDeps`, never a real person's path in code or tests). Start-up: `app.getPath('appData')\Microsoft\Windows\Start Menu\Programs\Startup` and `%ProgramData%\…\StartUp` (Windows' default places; a Start-up folder moved by policy is missed). PowerShell: `app.getPath('documents')\PowerShell` and `\WindowsPowerShell`, whole folders (profiles, and modules that load themselves); the app's own terminal on Windows is PowerShell, so a profile there runs at the Owner's level. Git's shell: `home\.bashrc .bash_profile .bash_login .profile .bash_logout`. The app's state folder: `app.getPath('userData')` whole (`connection.json`, `active-profile.json`, and the script `window:openInTerminal` writes there and then runs, `main.ts:14129`). `cmd`'s AutoRun is in the registry: no bridge door writes the registry, so nothing to refuse; a `.reg` file is already refused by the opener. **Q4** adds two I found: `home\.gitconfig` and `home\.config\git` (Git runs the pager, aliases and hooks they name, in the Owner's terminal), and the app's install folder (`path.dirname(app.getPath('exe'))`: a per-user install is the Owner's to write, and the files in `app.asar.unpacked` are run by main at the next start).

**"Would opening this run something": one function.** `refusesToOpen` (`hardening.ts:364`) becomes a wrapper over `openVerdict(raw) → open | show | refuse`, so its existing tests keep their answers. `show` means the file manager opens on the folder holding it (`showItemInFolder`, which never starts a program). Point 5: a share is `show` (a program's name on a share stays `refuse`). Point 6: the resolver's failure is `refuse` (`hardening.ts:374`); a local folder whose name ends in a listed kind (`node.js`) is `show`, not `open`: **Q3**. Main's `openLocalFilesystemPath` (`main.ts:2310`) asks the same function through one small tested step in `external-open.ts`: `show` → `showItemInFolder`, else `openPath` as today. The `file:` route already only shows (`main.ts:2294`).

**Point 4, `openDir`: I choose "show it in the file manager".** It makes the folder (through the one check, `make`), then `showItemInFolder`, never `openPath`. Checking after making leaves a race between the check and the open, and the attacker may try any number of times; showing has none. Cost: the engine's "Open plugins folder", "Open logs" and an attachment's folder (`plugins-tab.tsx:86`, `assistant-message.tsx:953`, `preview-attachment.tsx:115`) select the folder in its parent instead of opening it. No beta screen calls `openDir`.

**Point 2, `low.py:103`.** Off only when `os.lstat` says a regular file and no reparse point (a link or a junction); anything else, an error included, leaves Low on. VERSION 151 → 152, the pin at `test_tool_lines.py:1097`. The level check: **not worth it now**. Every write through the bridge is made by main at Medium, so a Medium label cannot tell the Owner's side from a driven window; a Low-labelled file reaches the data folder only by a move across folders, and no door moves across folders. It would add a security call to every command.

**Point 7.** One `sessionFor(event, id)` in `terminal-ipc.ts` for `attach`, `write`, `resize` (:471), `cwd` (:485), `dispose` (:495).

**Who would be refused, from the bridge page re-read against the code.** Joyfillia's folder calls none of `openDir`, `rename`, `trash`, `defaultProjectDir:set`. `writeText` callers (`projects.ts:1054`, preview Save `preview-file.tsx:1073`): an `IDEA.md` in a project is untouched; Saving a file in the preview inside the new places (a `.bashrc`, a PowerShell profile) is refused with the error the preview already shows. Engine screens the beta hides: `file-actions.ts` rename and bin in the data folder or the new places; `sessions-settings.tsx:404` a default project folder inside them. No beta screen needs a refused call: I do not stop on that rule.

**Slices, each test seen failing first:** (1) `low.py`; (2) the `how` option and `rename`, `trash`, `openDir`'s making, `defaultProjectDir:set`; (3) the places; (4) `openVerdict`, points 5 and 6; (5) `openDir` shows; (6) the terminal. Then the done-when run.

**Risks.** The new places make Save refuse files an Owner might edit (low). `refuseDataFolder`'s `make` refuses a path whose parent cannot be resolved (fail closed). The words: no new words on screen, so these places answer with the data folder's words ("Joyfillia's own folder cannot be written from here."), slightly wrong for Start-up: **Q5**. Only Windows can show: junctions and short names in the new places; whether Explorer selects rather than opens; whether `openPath` of a missing `x` starts a program named `x.bat` beside it (today's opener checks that the file is there first, `main.ts:2320`, so only a race could reach it).

**Questions.**
- **Q1 (existing tests).** Three must change, or points 1 and 7 cannot land: `fs-ipc.test.ts:148` and `:179` rename and bin a plain file inside their own data folder (`hermesHome: scratch`) and expect success; the fix is the one 261 had approved: that plain file goes in a folder outside the data folder, assertions word for word. `terminal-pty-dispose.test.ts:131` and `:137` dispose with an event that names no window (`{}`); the fix is `{ sender }`, the window that started it.
- **Q2 (the `~` rule).** Point 5 replaces it, but 261's test `external-open-programs.test.ts:229` holds it (a short name on a share refused). Keep it (no test changes; `report~1.pdf` on a share stays a dead click) or change that test to expect `show`? I propose: change it.
- **Q3.** A folder named `node.js` is shown in its folder, not opened: opening it by name races a swap for a script of that name. Yes?
- **Q4.** Add `.gitconfig`, `.config\git` and the app's install folder to the places? I propose yes.
- **Q5.** Reuse the data folder's words for the new places (no new words), or a new neutral sentence? I propose reuse, recorded as debt.

## Verification