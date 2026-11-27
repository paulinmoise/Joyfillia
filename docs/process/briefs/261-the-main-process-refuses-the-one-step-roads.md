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

27 November 2026, worker (Opus 5.5, high). Code commit `9970a6b8d9`. **Stopped on point 1**: an existing test must change (below). Points 2, 3, 5 done; 4 read.

1. **`writeTextFile`, built and held, not on this branch.** Branch `room/261-held-writetext-data-folder`, commit `fc45bd1c75`: `refuseDataFolder` (`fs-ipc.ts:64`, called at `:339`), built from the plugin file door's comparison (`plugin-files-guards.ts`: `realRoots`, `insideLoose`, `loopbackShare`, `protectedIdentityWithin`). The data folder list is shared with that door. `refuseDoorKey` asks only a name, so there was no "inside" check to reuse. Test `fs-ipc-data-folder.test.ts`, 8 tests: the off switch as written; `..`; a folder link or junction; a file link; a link to nothing; a hard link; `\\?\`, `\\.\` and `\\?\UNC\localhost`; another case (win32 and darwin rules); a folder that does not resolve. First run red: today the off switch **is written**. All 8 pass. **Stop:** existing `fs-ipc.test.ts:150` writes `plain.txt` inside its own data folder (`hermesHome: scratch`) and fails (1 failed, 147 passed). Fix, needing your yes: that test's plain file goes outside its data folder. Callers today: `store/projects.ts:1054` (IDEA.md in a project folder; it catches errors) and the preview's Save (`preview-file.tsx:1073`; it shows the error). Neither needs the data folder: Workspaces sit outside it.
2. **`openExternal`, done.** `refusesToOpen` (`hardening.ts:339`) is called for bare paths (`external-open.ts:97`) and `file:` (`:126`). It answers `invalid`, the answer callers already get for a bad path. It checks the name as written, as resolved and as real (`realpathSync.native`, which also expands short names); a link that leads nowhere is refused. List (`hardening.ts:307`): Windows' default PATHEXT, Outlook's Level 1 blocked attachment types, `.sh` (Git for Windows), Mac and Linux launchers and installers. Shortcuts (`.lnk`, `.url`, `.desktop`) are refused as a kind. Test `external-open-programs.test.ts`, 6, red then green. Local-path callers: only engine screens (`preview-pane.tsx:1144`, `preview-artifact.tsx:73`, `preview-browser-bar.tsx:106`, `markdown-text.tsx:142`); Joyfillia's five pass web addresses. This also closes `saveImageBuffer` (any short extension, `main.ts:5600`) followed by an open.
3. **`terminal.write`, done.** `terminal-ipc.ts:460`. Test `terminal-ipc-write.test.ts`, 3, red then green.
4. **`terminal.start`, unchanged.** Called at `ToolPanel.tsx:122` (`wantTerminal`, `hermes.tsx:516`); drawn at `ToolPanel.tsx:317`; started at `terminal-session-attempt.ts:165`.
5. **Slice 0 as a reading:** `docs/engineering/the-bridge-and-who-calls-it.md`. No renderer code calls `getGatewayWsUrl` or `stopFindInPage`.

**Found, outside scope (stop):** `low.py:103` treats Low as off when `joybot-low-off` **exists**, a folder included. So `hermes:fs:openDir` (`fs-ipc.ts:175`, `mkdir -p` on any path) switches Low off in one step. `hermes:fs:rename` can turn any data-folder file into the switch; `hermes:fs:trash` can bin Joyfillia's settings. The held `refuseDataFolder` fits all three: one more brief.

**Commands** (from `apps/desktop`; umask 022, since this sandbox's 0077 fails 2 `hardening.test.ts` tests before and after): typecheck `EXIT 0` (needs `NODE_OPTIONS=--max-old-space-size=12288` here, else out of memory). Lint `✖ 431 problems (0 errors, 431 warnings)`, the same before. Touched files and new tests: `Test Files 10 passed`, `Tests 97 passed`. Joybot: `Test Files 181 passed`, `Tests 2269 passed`. Full `test:desktop:platforms`: `6 failed | 4461 passed | 49 skipped`. The same 6 fail without my changes (`backend-probes-runtime`, `channel-build-version`, `managed-ssh-update`, `portal-session-live`, `source-backend`, `stage-native-deps`). Engine check prints nothing. Every edit carries `JOYBOT:`.

**Two questions for you.** (a) Yes to the one fixture change, so point 1 lands? (b) For the beta: no terminal of your own, or a terminal behind a dialog?

**Not done:** the dialogs; `terminal.resize`, `.cwd` and `.dispose` still have no sender check; Office files with macros (`.docm`, `.xlsm`) are not refused; a race between the check and the write (a folder swapped for a junction) is not closed.

**Only Windows or the real app can show:** short names and junctions (argued from `realpath.native`); the `\\?\` path through the real resolver; refusals called from the window's developer tools.

**Threat note:** these refusals do not stop a driven window acting as you on what the screens do: answering a card, raising a Budget.

**After the orchestrator's yes (a).** Held branch brought in (`714de0c7ab`; a pull with rebase made it a straight line, same content); fixture `091223c9ec`. The only line changed is the plain file's folder at `fs-ipc.test.ts:163`, now a temp folder outside the data folder, with a `JOYBOT:` comment. The assertion line is word for word; no other test changed.
Done-when rerun: typecheck `EXIT 0`. Lint `✖ 431 problems (0 errors, 431 warnings)`. Touched files: `Test Files 15 passed`, `Tests 236 passed`. Joybot: `Test Files 181 passed`, `Tests 2269 passed`. `test:desktop:platforms`: `6 failed | 4469 passed | 49 skipped`, the same 6 sandbox failures as before. Engine check prints nothing.

**Send-back 1** (commit `a3f46eae48`). (1) `refusesToOpen` (`hardening.ts:352`) now takes `platform` and `fs` as parameters. A Windows share (`\\server\…`, `//server/…`, `:336`) is judged by its name as written and as resolved lexically, and never followed, so the check never waits on a share. A local path is followed as before. **Still refused for not resolving: one case only.** A local path whose last part is a link or junction that cannot be followed (it leads nowhere or loops; `lstat` says link). Nothing is there to open. **Let through, judged by name:** a share. Windows chooses the program by the name it is given, and following a link on a share from this computer is off by default. Also let through: a local path that fails for any other reason (not there, no access, a disk error, a broken folder above). The opener then says "not found" or shows the system's error, as before.
Tests (`external-open-programs.test.ts`): a share is never followed on win32 (a mutation without the share line turns it red); a failure that is not a link goes on (EACCES, EPERM, UNKNOWN, EIO, ENOENT, ENOTDIR, on win32 and linux); a link that cannot be followed is refused whatever the error code; a short name is followed to its long name. (2) The case test checks whether `COMPANY` already is the data folder. Where it is (Windows), the door itself refuses and no switch is made. Elsewhere it makes `COMPANY` as another folder. The win32 and darwin rules run on every computer.
**Skipped on Windows (8), none ours:** `hardening.test.ts:156`, `:446`, `:477`, `:502`, `:553`, `:583`, `:608`, `:651`, all `runIf(platform !== 'win32')`. They test POSIX file modes (owner-only 0600, chmod, the stale temp file), which Windows does not have. No refusal test is skipped anywhere.
**Stays for your Windows run:** the `sameFolder` branch of the case test; the share case of `external-open.test.ts:117`; real links, junctions and short names. **Still open:** a drive letter mapped to a share is followed like a local disk and can wait on the network: a path cannot tell it from a local disk without asking the system.
Done-when rerun: typecheck `EXIT 0`; lint `0 errors, 431 warnings`; touched files `Test Files 7 passed`, `Tests 96 passed`; joybot `Tests 2269 passed`; platforms `6 failed | 4473 passed | 49 skipped`, the same 6; engine check prints nothing.

**Send-back 2 (review 264)**, commit `cd93344952`, each test seen failing first:
1. `hardening.ts:339`: `dot >= 0`. `.bat`, `.cmd`, `.exe`, `.vbs` and `.lnk` are now judged, by name and through `openExternalUrl` (`external-open-programs.test.ts`, "named only by its extension").
2. `hardening.ts:319-325`: added `.appinstaller .rdp .themepack .deskthemepack` (programs of Windows' own that act on open), Office's code-carrying kinds, and `.ahk .au3 .rb .rbw .tcl .lua .php` (scripts their language runs on open). `.xll .mdb .mde` were already there. `.iso` and `.img` stay off. Still one list (173 kinds, no duplicates); the other files that name `appinstaller` are the updater's.
3. `:347`: on a share, a last part holding `~` and a digit is refused; a `~` inside a folder name, or before a letter, is not. 4. `:374`: a `device-path` refusal from the resolver (`\\?\`, `\\.\`, `\\?\UNC\`, `//?/`) is refused by `refusesToOpen` itself. The missing-file and share tests are unchanged.
5. `fs-ipc.ts:65`: `HARD_LINK_BLOCKED`, its own words, used once (`:106`). It is asked after the data-folder checks, so a file seen inside the data folder keeps the data folder's words. **Also mended:** it now reads the real file, so a link leading to a file with two names, which passed before, is refused. **One test of mine changed:** 261's own hard-link test (`fs-ipc-data-folder.test.ts`, not on `main`) now expects the new words, and covers a file with two names in a Workspace and a link to one. No test from `main` changed beyond the approved fixture line.
Done-when rerun: typecheck `EXIT 0`; lint `0 errors, 431 warnings`; touched files `Test Files 7 passed`, `Tests 100 passed`; joybot `Tests 2269 passed`; platforms `6 failed | 4477 passed | 49 skipped`, the same 6; engine check prints nothing.
**For your Windows run:** the new tests make real files named `.bat` and so on, a file hard link and a file symbolic link; `nlink` as Windows reports it; the `COMPANY` branch, as before; review 264's steps 1 and 2 on the real app (`W\.bat` refused; `\\localhost\<share>\X~1.THE` refused).

## Verification

27 November 2026, by the orchestrator. **Merged to `main`** together with brief 262, which sits on it. Two send-backs (two Windows failures; review 264's block: a file named only `.bat`, which I ran on Windows: it runs). Reviews 264 (block) and 265 (pass with should-fix, taken into 262). Run by me on Windows at the fixed head: touched tests 92 passed, 8 skipped; types pass; lint 0 errors, 431 warnings; screens 2,269; the whole main-process project fails the same 41 tests as `main`; the engine check prints nothing. **On the real app**, called from the window as a driven window would: opening `.bat`, `run.cmd` and `RUN.CMD` as a `file:` address in a Workspace: each refused, no script ran (a marker file was not written); a text write of the Low switch into the data folder, in another letter case and with a long-path prefix: each refused; an ordinary write in the Workspace: goes. Not a wall: known issues.
