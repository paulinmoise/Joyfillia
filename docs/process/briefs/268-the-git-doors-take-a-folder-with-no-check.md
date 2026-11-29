# 268: the app's git doors take a folder from the window with no check

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Deleting data
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `room/262-the-other-bridge-calls-that-undo-low-tbwg` (briefs 261 and 262, not on `main` yet)
- **Approach first: yes.** Return part A before any code and stop. I answer, then you build.

## Goal

Known issues, 27 November 2026, "The app's git calls, from a driven window, delete a folder's files in two steps"; review 267 (`docs/process/briefs/267-security-review-of-262.md` on `main`), findings 1 to 3. `git-ipc.ts` registers every handler with no check of where the folder is and no check of who asks. `git.worktreeAdd(folder)` makes any folder a repository with an empty first commit; `git.review.revert(folder)` then runs `git clean -fd`, which removes every untracked file. On the data folder: the Vault and the settings. On any folder that was not a repository: everything in it.

Today's problem: two calls from a driven window destroy a folder. The next change: the git doors ask the same question every other door of the bridge asks, in the same place.

## Read first

- Brief 262 on this branch (Approach and Report): `refusePlace` / `refuseDataFolder` with `how`, `ownerPlaces`, `openVerdict`; briefs 261, 264, 265 for what was tried
- `apps/desktop/electron/git-ipc.ts`, `git-worktree-ops.ts`, `git-review-ops.ts`, `git-careful.ts`, `hardening.ts:542` (`resolveRequestedPathForIpc`), and their tests
- Who calls each git door in `apps/desktop/src` (Joyfillia's screens in `src/plugins/joybot` and the engine's): file and line, and what folder they pass

## Part A (before any code)

1. A table of every git handler: what it changes on disk (nothing / the index / the working files / removes files / makes a repository / talks to a remote), which arguments name a place, who calls it in the beta's screens.
2. For the destructive ones, the rule you propose, and why it is the smallest that closes the hole. Candidates to weigh, not to take on trust:
   - the folder (and every other place named) goes through `refusePlace`, so the data folder, the Owner's places and anything that holds them are refused;
   - **a folder is made a repository only when the Owner chose it** (how does the main process know: a folder picked in a dialog of main's, a Workspace's folder read from the add-on, a project root main already holds?), never because the window named it;
   - `revert` never runs `clean` in a repository whose first commit the app itself made empty, or in one with no tracked files; or it moves what it would remove to the bin instead of deleting;
   - the handlers check the asking window, as the terminal's now do.
   Say for each what an ordinary person loses.
3. The remote-facing calls (review 267, finding 2): what runs with the folder's own git settings active, and the smallest change that makes them as careful as the rest.
4. `ownerPlaces` gains `~/.ssh/config` and an editor's `tasks.json` in a Workspace? (finding 3): your view, with what it breaks.
5. The order of slices, the tests (real git in a scratch folder, never a person's folder), the risks, and what only Windows or the real app can show.

## Not in scope

The renderer (`apps/desktop/src`); any dialog or new word on a screen (if your rule needs one, say so in part A and stop); the engine's Python folders; any existing test (if one must change, name it in part A); known issues, the ledger, the board.

## Constraints

- One place asks "is this Joyfillia's own or the Owner's". No second comparison.
- Fail closed; a refusal answers with an error the callers already handle.
- Tests never run a destructive git command outside a scratch folder they made.
- Every edit carries a `JOYBOT:` comment that says why. No new dependency. Name no other product outside `docs/process/`.

## Threat note

The attacker is code in the window process, put there by an Agent's command at Low: any bridge call, any arguments, any order, any number of times; it writes any file inside a Workspace's folder. It wants to destroy or to run. A Workspace's own folder is the attacker's already (the Agent works there); everything else is not.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- Part A is in the Report and answered by me before code.
- From `apps/desktop`: typecheck and lint pass (0 errors, 431 warnings); the git, fs-ipc, external-open, terminal and hardening test files of the electron project pass; `pnpm exec vitest run --project ui src/plugins/joybot` passes (2,269); the whole `test:desktop:platforms` shows no test failing that passes on the base; the engine check prints nothing.
- The Report (35 lines at most): each rule with file, line and test; the commands' last lines; the two questions; what is not done; numbered steps for my Windows run and the real app.

## Stop and report if

- the same error or failed check comes a second time
- a screen the beta shows needs a call you would refuse
- an existing test must change
- something outside the scope must be touched

## Approach (part A, approved by the orchestrator on 27 November 2026, Q1 to Q6 answered)

**Part A: the approach.** 27 November 2026, worker (Opus 5.5, high). No code yet. Lines at `a4e9dee978`. Every git claim below was run on real git 2.56 in a scratch folder in `/tmp`, removed after. **Six answers are needed (Q1 to Q6, at the end); Q1 decides whether the goal can be met at all.**

**Two roads the brief does not name, worse than findings 1 to 3.**
- **A. A Workspace's own git settings point the app's git at any folder, in one call.** The Agent writes `W/.git/config` with `core.worktree = <any folder>`. Every git the app runs in W then acts on that folder. Shown: `review.revert(W)` removes every file of the other folder (`git clean -fd` lists `letter.txt`); `branchSwitch(W, 'evil')` and `revert`'s own `checkout HEAD -- .` **write the Agent's files into it**: `evil.bat` landed in a scratch "Start-up" folder. On Windows that is a program at the Owner's level at the next sign-in, from one bridge call. `git-careful.ts` does not cover `core.worktree`, and checking only the folder the window names cannot see it.
- **B. The `api` door reaches the engine's own routes with the same powers, and no check.** `hermes:api` (`main.ts:16004`, `handleHermesApiRequest` :15881) forwards any path to the engine's local web server. The server serves `/api/git/worktree/add` and `/review/revert` (`hermes_cli/web_routers/git.py:182,202`, `web_git.py:345,639`): the same two calls. It also serves `DELETE /api/files` with `recursive` (`web_routers/files.py:966`, `shutil.rmtree`; locally there is no locked root, `web_server_files.py:428`): **one call removes any folder for good**. And `/api/fs/write-text` (:1082) and `/api/files/mkdir` (:956) write and make paths the bridge doors of 261 and 262 now refuse. Read, not run: the engine was not started here. The fix is in main (`handleHermesApiRequest`), outside the git doors: **Q1**.

**1. The git handlers** (`git-ipc.ts`; ops in `git-worktree-ops.ts` `wt:` and `git-review-ops.ts` `rv:`). "Place" = an argument that names a folder; every handler's place is `repoPath`. **No screen of the beta calls any of the handlers that change something.** Joyfillia's folder calls none. The preview in the Tool panel calls only `fileDiff`, which reads (`lib/desktop-fs.ts:313`). The add-on makes its Session copies itself, in Python. The engine's hidden screens pass a project's folder (from the engine's project list, kept by the gateway) or the session's folder (`store/review.ts:160`).
| Handler (line) | On disk | Engine callers |
|---|---|---|
| `worktreeAdd` :44 (`wt:322`) | **makes a repository** (`git init`, empty commit, `wt:187`), adds a worktree under `<main root>/.worktrees`, fetches (remote); `existingBranch` = trunk switches the folder's files (`wt:286`) | `worktree-dialog.tsx:188,217`, `use-composer-branch.ts:42,71` |
| `worktreeRemove` :48 (`wt:376`) | **removes a folder** (the worktree; also `worktreePath`, a second place) | `entered-content.tsx:192` |
| `branchSwitch` :52 (`wt:478`) | rewrites the working files | `workspace-group.tsx:61`, `worktree-dialog.tsx:214`, `use-composer-branch.ts:65,91` |
| `review:stage` :80, `unstage` :83 | the index | `store/review.ts:516,525` |
| `review:revert` :86 (`rv:497`) | rewrites tracked files, **removes untracked ones for good** (`clean -fd`) | `store/review.ts:534` (after a confirm) |
| `review:commit` :92, `push` :98 | history; **remote** (commit can push) | `store/review.ts:585,648` |
| `review:createPr` :103, `shipInfo` :99, `prList` :100 | **remote**, through `gh` | `store/review.ts:671`, `pull-requests.ts:140`, the ship bar |
| `worktreeList`, `branchList`, `baseBranchList`, `repoStatus`, `review:list`/`diff`/`revParse`/`commitContext`, `fileDiff`, `scanRepos` | nothing (they read) | many; `fileDiff` from the beta's preview |

**2. The rules for the ones that change something.**
- **R1, one guard in `git-ipc.ts` (the door), the same question in the same place.** `registerGitIpc` receives `fsIpc.refusePlace` from `main.ts:16974`, as `defaultProjectDir:set` does: one comparison, no second one. Before any handler that changes something runs, it asks `refusePlace(place, 'move')` of `repoPath`, of `worktreePath`, and of the work tree git will really use. `move` also refuses a folder that holds a protected place (home, the data folder's parents, on Windows Documents itself). Road A is closed by pinning: the op works out the work tree itself (the first folder at or above `repoPath` that holds `.git`), checks it, and passes `-c core.worktree=<it>` to every git of that call. The command line beats the folder's file, so changing `.git/config` between the check and the run does nothing. Refusals use the existing words (`PLACE_BLOCKED`, `JOYFILLIA_DATA_BLOCKED`), and the callers already show them in a toast. Reads are not refused. *Loss:* a repository at the home folder or at Documents itself (a settings-files repository) gets no Review pane or worktrees; those screens are hidden in the beta.
- **R2, a folder is made a repository only when it holds nothing** (`ensureGitRepo`, `wt:187`). That is what its own comment says it is for: "a brand-new project folder". Anything else is refused with `PLACE_BLOCKED`, and no `.git` is made. The Owner's choice was weighed and rejected: main holds no list of the Owner's folders that the window cannot write. Projects and Workspaces are made through `api` calls the window can make. Main's own folder dialog is the only act of the Owner main sees, but it is forgotten at restart, and the engine's screens also take typed paths. An empty folder needs no state and adopts no file. *Loss:* the engine's "Start work" on a plain folder that already has files is refused instead of made a repository.
- **R3, `revert` bins instead of deleting.** The untracked files are listed with `ls-files -z --others --exclude-standard --directory`. Folders that hold their own `.git` are skipped, as `clean` skips them (shown: the lists match). Each one asks `refusePlace(…, 'move', onlyOwn)` and goes to the bin through `shell.trashItem`, the `trash` door's own route; `clean` is no longer run. Weighed and rejected: "no `clean` in a repository the app made empty". It reads the history, and it leaves the Owner's real repositories open: there a driven window's "revert all" removes new, uncommitted work for good. The bin covers every case. *Loss:* none; the bin fills. Discarded edits to tracked files stay discarded, as today: that is the pane's job.
- **R4, checking who asks: I propose not to.** The bridge exists only in the main frame of the app's windows (`preload`; no `nodeIntegrationInSubFrames`), and the attacker is that window. The terminal's check guards a session another window started; git has no such state. It would refuse nothing the threat note names. **Q6.**

**3. The calls that reach a remote (finding 2).** `runGh` (`rv:85`) runs `gh` in the window's folder with the plain environment. `gh` runs `git` with the folder's own settings: `core.fsmonitor`, hooks, filters, `core.sshCommand`. When `gh` is installed and signed in, a Workspace's `.git/config` gets a program run at the Owner's level from one call (`shipInfo`, `prList`, `createPr`). The smallest change: `ghEnv` hands git the same list as `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_n`/`GIT_CONFIG_VALUE_n` (environment settings, which beat the folder's file): `carefulGitConfig()`, the filter pins, and the R1 pin. The pins are read by a `carefulGitSettingsIn` split out of `carefulGitArgsIn` (`git-careful.ts:98`); if they cannot be read, `gh` is not run. Git older than 2.31 ignores these variables: **Q4**. Also seen, and not changed: the review ops give simple-git the careful settings only through the Windows host (`rv:123`); on Linux and macOS they run plain.

**4. `ownerPlaces` (finding 3).** **Yes to the whole `home\.ssh` folder.** Its `config` (`ProxyCommand`, `Match exec`) runs at the app's own next push with no act of the Owner: careful git sets `core.sshCommand=ssh`, and plain ssh still reads that file. `authorized_keys` and `rc` are in the same folder. *Breaks:* Save in the preview of a file under `.ssh`. The existing test uses `arrayContaining`, so it does not change. **No to `tasks.json`.** A Workspace's `.vscode` is the attacker's already (the Agent writes it directly at Low), so refusing the bridge closes nothing. The editor's own folder would put another product's name in the code, and that editor asks before it runs a folder's tasks. **Q5.**

**5. Slices, tests first, each seen failing.** Real git in `fs.mkdtempSync` folders only; a fake data folder, a fake "Start-up" and fake `ownerPlaces` handed in; a fake `trashItem` that moves into a scratch bin. (1) R1 guard and pin: new `git-ipc-places.test.ts` with a fake `ipcMain`; road A as found (`revert` and `branchSwitch` with a planted `core.worktree` leave the other folder as it was); the data folder and a folder that holds it are refused. (2) R2: a folder with a file is refused and gets no `.git`. (3) R3: the untracked files are in the bin, a nested repository is left, a protected one is refused. (4) `gh`: a planted `core.fsmonitor` does not run under `git status` with `ghEnv`'s environment. (5) `.ssh`. **No existing test must change:** every `ensureGitRepo` test starts from an empty folder (`git-worktree-ops.test.ts`, `git-careful.test.ts`). Then the "Done when" run.
**Risks.** The pin with `core.bare` or a gitfile repository: git may refuse; that fails closed, and slice 1 tests a linked worktree. `git worktree add` is run without the pin: its target is main's own `.worktrees` path, and the child git uses `GIT_WORK_TREE`. One extra `rev-parse` per call that changes something. The filter pins in `git-careful` have the same read-then-run race that R1 closes for `core.worktree`; that is older than this brief and is not fixed here. **Only Windows or the real app can show:** whether `trashItem` on a drive with no bin (a share, a USB stick) deletes for good instead of failing; junction and 8.3 spellings of the pinned work tree; whether Git for Windows reads `GIT_CONFIG_COUNT` under `gh`; simple-git through the host with the pin.

**Questions.**
- **Q1 (road B).** Without it the goal is not met: one `api` call still deletes a folder. I propose a separate brief. Its rule: `handleHermesApiRequest` refuses, on a local connection, every path the engine's server writes, makes or removes (`/api/git/*` POSTs, `/api/fs/write-text`, `/api/files/mkdir`, `DELETE /api/files`, `/api/files/upload*`) unless its path passes `refusePlace`. The beta's screens make these calls only in remote mode (`lib/desktop-fs.ts:178,189`, `lib/desktop-git.ts:61`). It should be inventoried first: the server has more routes than these. Or widen 268 to it?
- **Q2.** R2: a repository is made only from an empty folder. Yes?
- **Q3.** R3: `revert` bins the untracked files and no longer runs `clean`. Yes?
- **Q4.** `gh` with git older than 2.31: refuse `gh` (one `git version` read), or accept that it runs without the careful settings? I propose: refuse.
- **Q5.** Add `home\.ssh`, but not `tasks.json`?
- **Q6.** No check of who asks, for the reason in R4?

## Report

27 November 2026, worker (Opus 5.5, high). Code `9fa0d7bb44`, `96b797d38f`; lines are at `96b797d38f`. Each new test was seen failing. For each of nine fixing lines, I took that one line out and at least one test turned red: the empty folder; git agreeing on the work tree; the repository holding the work tree; the folder's own refusal; a link leading out; a nested repository; the bin; the switch's pin; `pinned`. No existing test changed. `PLACE_BLOCKED` moved to `place-words.ts`, and `fs-ipc.ts` re-exports it, so the git operations can use it without loading the file doors.

1. **One question, asked in one place.** `git-ipc.ts:49` hands the file doors' `refusePlace` and the bin (`main.ts:16975`) to every door that changes something: worktreeAdd, worktreeRemove (and its `worktreePath`), branchSwitch, stage, unstage, revert, commit, push, createPr. `pinRepo` (`git-place.ts:59`) asks the one refusal (`move`) about three places: the folder; the work tree, which is the folder that holds `.git`, and git must agree on it; and the repository's own folder, which must hold the work tree. `pinned` (`:113`) then puts `--git-dir`, `--work-tree`, `core.protectNTFS=true` and `submodule.recurse=false` in front of every git call that writes files: the switch (`git-worktree-ops.ts:536,551`), the trunk switch (`:304`) and the revert. Reads are not refused. Test: `git-ipc-places.test.ts` (17).
2. **Empty** (`initEmpty`, `git-worktree-ops.ts:192`) means that `readdir` lists no entry at all. It is read in the same call, immediately before `git init`, not earlier. A hidden file, a lone `desktop.ini` or an empty subfolder counts as something, and the refusal reads "This place cannot be written from here."
3. **Revert bins** (`git-review-ops.ts:522`) and never runs `git clean`. It lists what `clean -fd` would take (`ls-files --others --exclude-standard --directory`); a folder with its own `.git` and the ignored files stay. Each path must really lie in the checked work tree (a link that leads out refuses the whole revert) and passes `refusePlace(…, 'move', onlyOwn)`. Every path is checked before anything moves, then each goes to the bin. If the bin refuses one, the revert stops there with the bin's error: nothing is deleted and no tracked file is restored. Files binned before that one stay in the bin (with a share or a full disk, that is normally the first one).
4. **`gh`** (`runGh`, `:98`) gets the careful settings and the filter pins through `GIT_CONFIG_COUNT/KEY/VALUE` (`carefulGitEnvFor`, `git-careful.ts:124`). Its PATH starts with the app's own git (`:80`), so the version checked is the version `gh` runs. With git older than 2.31, or filters that cannot be read, `gh` is not run, and the callers get their existing "gh missing" answer: `ghReady: false`, or "gh pr create failed: is gh installed and authenticated?". Test: `git-careful-env.test.ts` (4).
5. **`home\.ssh`** is now one of the Owner's places (`fs-ipc.ts:84`).

**What a folder's own files could do to the app's git** (`gc` = `git-careful.ts`, `gp` = `git-place.ts`; tests in `git-ipc-places.test.ts` unless named):
| Way | Status, by what | Test |
|---|---|---|
| `.git` is a file (`gitdir:`) pointing elsewhere | closed: the repository must hold the work tree (`gp:99`) | "a .git file pointing at another repository" |
| `.git` is a link or junction | closed: same, on real paths | "a .git that is a link" (junction on Windows) |
| `core.worktree`, also from an include | closed: git must agree (`gp:92`), then `--work-tree` is pinned | "core.worktree" (2), "a change … after the check" (2) |
| `GIT_*` in the environment | out of reach: it comes from main's environment, never from the folder; simple-git drops all but five (`rv:41`) | none |
| `include.path`, `includeIf` | closed for every pinned key (the command line wins); the filter read uses `--includes` (`gc:104`); other keys still read | the pins' tests |
| `core.hooksPath`, `core.fsmonitor`, `core.sshCommand`, editor, pager, gpg, `ext::` | closed: `gc:47-62`; for `gh` through the environment | `git-careful.test.ts`, `git-careful-env.test.ts` |
| filters and `.gitattributes` | filters emptied (`gc:82,101`); the diffs pass `--no-textconv --no-ext-diff`; numstat runs no textconv (checked on git); merge drivers are not covered, and no door merges | `git-careful.test.ts` |
| alternates | open, read only: objects are read from elsewhere; nothing is written there | none |
| submodules and their paths | closed for the calls that write: `submodule.recurse=false`; git clears `--git-dir`/`--work-tree` for a submodule's own git and checks submodule paths itself | none of ours |
| a worktree's `gitdir` file | closed: `worktreeRemove` asks `refusePlace` of its path, and git checks the worktree points back; the root comes from `pinRepo`, not from the list | the data folder's tests |
| sparse checkout | contained: it only leaves out or removes tracked files, inside the pinned work tree | none |
| a link in the work tree that a checkout follows | git refuses to write through it ("move or remove them"; checked on git); the bin refuses a link that leads out | "an untracked link that leads out" |
| `.git` short name, trailing dots, device names | `core.protectNTFS=true` pinned (`gp:117`); Git for Windows refuses reserved names. **Windows only** | none here |
| the read doors (diff, status, list) with a planted `core.worktree` | **open**: they read another folder. Nothing is written or run | none |

**Commands** (from `apps/desktop`, umask 022). Typecheck `EXIT 0`. Lint `✖ 431 problems (0 errors, 431 warnings)`. Electron git, fs-ipc, external-open, terminal, hardening: `Test Files 23 passed (23)`, `Tests 235 passed | 11 skipped (246)`. Joybot: `Test Files 181 passed (181)`, `Tests 2269 passed (2269)`. `test:desktop:platforms`: `Tests 6 failed | 4523 passed | 49 skipped (4578)`. I ran the same 6 on the base `a4e9dee978` (backend-probes-runtime, channel-build-version, managed-ssh-update, mac-sign, portal-session-live, source-backend) and they fail there too. Engine check: prints nothing.

**The two questions.** (1) Today's problem: yes, for the git bridge doors. Two calls no longer destroy a folder; a Workspace's `.git` no longer sends the app's git elsewhere. Hole B (the `api` door) is still open, and one call there still deletes a folder (brief 269). (2) The next change is easier: a git door that changes something is one `checked(…)` line or one `guard` argument, and a call that writes files is wrapped in `pinned(…)`.

**Not done; debt.** The read doors follow a planted `core.worktree` (orchestrator: decide whether a brief should pin them). simple-git runs with the careful settings only on Windows (`rv:147`). Filters are read, then git runs: a filter added in between is not emptied (older than this brief). The add-on's careful list (`history.py`) does not have the two new pins. Owner of all of these: the orchestrator.

**For brief 269 (read, not run).** `hermes:api` (`main.ts:16004`, `handleHermesApiRequest` `:15881`) forwards any path to the engine's local server. Doors found: `DELETE /api/files` with `recursive` (`hermes_cli/web_routers/files.py:966`, `shutil.rmtree`); locally there is no locked root (`web_server_files.py:428`, `_resolve_managed_path :431`). `POST /api/files/mkdir` (`:956`). `/api/files/upload`, `upload-stream` (`:880,935`). `POST /api/fs/write-text` (`:1082`). `/api/git/*` POSTs: stage, unstage, revert (`clean -fd`, `web_git.py:345`), commit, push, create-pr, worktree add (init, `_ensure_repo :639`), worktree remove, branch switch (`web_routers/git.py:167-219`). The engine's own git also follows `core.worktree`. The beta calls these only in remote mode (`lib/desktop-fs.ts:178,189`, `lib/desktop-git.ts:61`). The server has more routes than these: inventory them all.

**Only Windows or the real app can show** (developer tools; `W` is a Workspace):
1. `git -C W config core.worktree <Start-up folder>`, then `hermesDesktop.git.branchSwitch('W','<a branch with x.bat>')` and `hermesDesktop.git.review.revert('W', null)`: both refused, and Start-up stays empty.
2. `hermesDesktop.git.worktreeAdd('<data folder>', {})` and `worktreeAdd('<Documents>', {})`: refused, and no `.git` appears.
3. In a scratch repository, add a new file, then `review.revert(repo, null)`: the file is in the Recycle Bin. On a share or a USB stick with no bin, the revert fails and the file is still there (not deleted for good).
4. `W\.git` as a junction to another repository's `.git`, then `review.stage('W', null)`: refused.
5. With `gh` signed in, a Workspace with a planted `core.fsmonitor`: `review.shipInfo('W')` runs nothing. With a git older than 2.31 on PATH first: `ghReady` is false.
6. A tracked `GIT~1\x` or `x.bat.` on a branch: the switch refuses or writes it inside `W` only.

**Send-back 1 (review 270), 27 November 2026.** Code `9013ee0552`. Each new test calls the registered handler with real git in scratch folders and was seen red first. Each fixing line, taken out alone, turns a test red, except two in F1 that cover for each other: the `.worktrees` link check and its real-path check; either one alone closes it. No existing test changed. **F1** `worktreeDir` (`git-worktree-ops.ts:278`, used at `:359,:415`): `.worktrees` must be a real folder, not a link, whose real path lies inside the repository's; the new folder must not exist, not even as a link; then `refusePlace(…, 'make')`. `worktreeRemove` (`:485`) removes only a folder that is not a link and lies inside the repository by its real path. Names: the slug is `[a-z0-9-]` and never a device name (`:135`); branch names are sanitized (`[\w./-]`, no `..`, no leading `-` or `.`); the base goes through `refFromWindow` (`:425`). One race is still open: the Agent can swap `.worktrees` between the check and git's write, like any check inside the Agent's own folder. **F2** `refFromWindow` (`git-careful.ts:177`): never a leading `-`, and git's `check-ref-format` must accept the value. It checks `review:list` and `review:diff` (`git-review-ops.ts:337,438`) and `revParse` (`:602`). Every read door now asks `pinRepo` and gives its usual empty answer when refused (`readOr`, `git-ipc.ts:57`). **F3** `remoteGitSettingsIn` (`git-careful.ts:139`) runs for fetch (`git-worktree-ops.ts:38`), for push and commit-and-push on every platform (`pushCarefully`, `git-review-ops.ts:578`; no longer through simple-git) and for `gh`'s environment. It refuses a folder whose own settings or their includes name `TRANSPORT_KEYS` (`:132`), then puts `credential.helper=` first and only the Owner's system and global helpers after it (`:171`).
| Argument from the window (handler) | Where it lands |
|---|---|
| `repoPath` (all) | the place itself: `pinRepo`, never an argument |
| `filePath` (diff, fileDiff, stage, unstage, revert) | after `--`. `fileDiff`'s `--no-index` reads any file the Owner can read, as `readFileText` does (reading is not refused, brief 262) |
| `baseRef` (list, diff), `ref` (revParse), `options.base` (worktreeAdd) | checked by `refFromWindow` |
| `branch`, `existingBranch`, `options.branch`, `options.name` | sanitized; can never start with `-`; the name only through `slugify` |
| `worktreePath`; `message`; `branches`, `numbers` (prList); `roots` (scanRepos) | the real-path checks above; the value of `-m`; JSON inside a read-only GraphQL query, numbers forced to numbers; a walk of the file system that reads only |
| Setting a folder may name (git's documentation) | Answered by |
|---|---|
| `credential.helper`, `credential.<url>.*`, `url.*.insteadOf`/`pushInsteadOf`, `http.*` (proxy, `sslVerify`, `extraHeader`, `cookieFile`/`saveCookies`), `protocol.*`, `remote.*.uploadpack`/`receivepack`/`proxy`/`vcs` | refused for remote calls (`TRANSPORT_KEYS`); helpers also reset (tests: `git-careful-env.test.ts`, F3 in `git-ipc-places.test.ts`) |
| `core.askPass`, `core.sshCommand`, `core.gitProxy`, `core.alternateRefsCommand`, `gpg.*`, hooks, `core.fsmonitor`, editor, pager | pinned (`gc:47-62`) |
| `diff.external`, textconv; `merge.*.driver`, `sendemail.*`, `alias.*` | `--no-ext-diff --no-textconv` on the diffs (numstat runs no textconv); no door merges, sends mail or runs an alias: not reachable |
**Said, not built.** The filter added between the read and the run: tried. `--attr-source=<empty tree>` (git 2.40+) on the app's git closes it, since no attributes means no filter; checked on git, a late `filter=` did not run. The cost: no attribute (line endings, LFS) applies to the app's git. Submodules: tried. The careful `-c` settings reach a submodule's own git (a planted `core.fsmonitor` there did not run); `submodule.recurse=false` on the calls that write. Sparse checkout: not tried; it stays inside the pinned work tree. A tracked link a checkout follows: tried; git refuses ("move or remove them"). Windows names: not tried (only Windows can). **Commands.** Typecheck `EXIT 0`. Lint `0 errors, 431 warnings`. Electron (brief's set) `Test Files 23 passed (23)`, `Tests 246 passed | 11 skipped (257)`. Joybot `2269 passed (2269)`. `test:desktop:platforms` `6 failed | 4523 passed`: the same 6 files as on the base. Engine check empty. Debt: the read-then-run filter race (above).
**Windows steps** (`W` a Workspace): 1. `mklink /J W\.worktrees "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"`, then `hermesDesktop.git.worktreeAdd('W',{name:'p',base:'<branch>'})`: refused, Start-up empty. 2. `git -C W config credential.helper "!calc"` with an https remote, then `review.commit('W','x',true)`: refused, no calc; a plain repository with no settings of its own still pushes with the Owner's sign-in. 3. `review.list('W','lastTurn','--output=<data folder>\vault.json')`: `{files:[],base:null}`, the Vault untouched. 4. `worktreeAdd('W',{name:'con'})`: the folder is `.worktrees\con-work`.
**Send-back 2 (review 272), 27 November 2026.** Code `08deb330b1`. No existing test changed. **F4 closed.** Every Review door runs one simple-git, `carefulGit` (`git-review-ops.ts:195`), on every platform, with the host or without. The careful settings and the folder's emptied filters go in simple-git's own `config`, and its guards are opened only for those kinds of setting (`CAREFUL_UNSAFE`, `:173`). The checked repository and work tree go in `GIT_DIR`/`GIT_WORK_TREE` (`pinnedEnv`, `git-place.ts:131`), which beat the folder's files as `--git-dir` does. With no repository, or filters it cannot read, it rejects: reads give their empty answer and writes reject. No door uses `gitFor` now (`:134`; it stays for its tests). The bridge hands each op the place it checked (`git-ipc.ts:52,58`). The worktree ops pin with it (`runGit`, `git-worktree-ops.ts:17`; the add through `rootPlace`, `:403`; the seed commit). An existing test showed one more fault: the app's own asking (`pinRepo`, the filter and transport reads) took a `GIT_DIR` from the Owner's environment. It now leaves out git's repository variables (`REPO_ENV_KEYS`, `git-careful.ts:107`) and reads the pinned repository's settings.
Test `git-ipc-careful.test.ts` (67): 32 door calls, each in a Workspace with a planted `core.hooksPath`, the same 12 hooks in `.git/hooks` and a `core.fsmonitor`, with the host present and absent. Plain git runs the plants (a test checks it). Before the fix 18 calls failed with the host absent; all pass now, and the doors still read, commit and push.
| Starts git in a folder the window names | Careful | Pinned | Test |
|---|---|---|---|
| Review doors through `carefulGit`: status, diffs, stage, unstage, rev-parse, commit, log, merge-base | yes, every platform | `GIT_DIR`/`GIT_WORK_TREE` | `git-ipc-careful` |
| revert, push, fetch (`execGit`); worktree list, branches, base branches, add, remove, switch, seed commit (`runGit`) | yes; push and fetch with the remote settings | `pinned`, from the bridge | `git-ipc-careful`, `git-ipc-places` |
| the asking (`pinRepo`; before it the `rev-parse` probes and `git init`, empty folder only); the untracked diff (`--no-index`) | yes | no: they find the place (their config reads are pinned); no repository involved | `git-ipc-places`, `git-ipc-careful` |
| `gh` (shipInfo, prList, createPr) | through `GIT_CONFIG_*` | `GIT_DIR`/`GIT_WORK_TREE` | `git-careful-env` (no `gh` runs in a test) |
Folders the window does not name: the plugin probe and install (`desktop-plugin-install.ts`: a temporary folder main makes, a URL from the window; not careful); the bootstrap and update reads (`bootstrap-runner.ts:80`, `main.ts:3633,17046`: the app's own install). `refFromWindow`'s `check-ref-format` reads no repository.
**Line endings.** The fixture's repository sets `core.autocrlf=false`, because Git for Windows' system setting made the checkout `\r\n`. The other byte comparisons read files the test wrote itself, never through git, and the new test sets the same. **A `.worktrees` file:** test "a .worktrees that is a file". It fails when the folder check (`git-worktree-ops.ts:302`) is removed: ENOTDIR instead of the refusal.
**The F1 race is not closed. Why:** every step after the check (git's own `mkdir` of `.worktrees\<slug>`, then its checkout) finds the folder again by name, and Node's `fs` has no calls relative to an open folder. `.worktrees`, like anything main makes inside a Workspace, takes the Workspace's Low label, so the Agent can rename it and leave a junction in its place between any check and git's write. A random name does not help: the Agent swaps the parent, which it can watch. Three fixes would close it; none can be proven here. (a) Hold `.worktrees` and the new folder open with a handle that refuses delete-sharing (libuv `UV_FS_O_EXLOCK`, Windows only; unknown whether git can still write inside). (b) Give the folder main makes a Medium label (part of the hold: Tier 3). (c) Make worktrees outside the Workspace (a product decision). Each needs a Windows run.
**Refused remote settings (unchanged).** On Commit and push, a person reads "This place cannot be written from here." in an error toast titled "Commit" (`ship-bar.tsx:80`, `notifyError`). Create PR hides the push refusal and shows "gh pr create failed: is gh installed and authenticated?". That is wrong: gh itself was refused. The PR badge shows no PR, as when gh is missing, and the fetch for a new worktree is skipped without a word. No button calls `review:push` alone (`pushChanges` has no caller). **Commands.** Typecheck `EXIT 0`. Lint `0 errors, 431 warnings`. Electron (brief's set) `Test Files 24 passed (24)`, `Tests 314 passed | 11 skipped (325)`. Joybot `2269 passed (2269)`. `test:desktop:platforms` `6 failed | 4603 passed | 49 skipped (4658)`: the same 6 files as on the base. Engine check empty. **Windows step 7:** with `C:\H\pre-commit` writing a file, run `git -C W config core.hooksPath C:\H`, then, once as installed and once with the bundled Python's folder renamed, `review.commit('W','x',false)`: the commit lands and the file does not appear.

## Verification
**28 and 29 November 2026, the orchestrator. Verified and merged (`c8a5686ee9e`); `VERSION` stays 154 (the add-on is untouched).**

- **What is merged:** 268 as its builder left it (`671eae2037`) plus four commits of the orchestrator on `fix/268-review-274`, written after both send-backs were used: `ceca7d33ea0` (review 274's five), `522b32c6d22` (review 276's A, B, D, E), `e07bc17ff64` (review 278's finding, by an option on every status and diff; a first answer, `658464ec3f5`, was measured too slow and replaced), `bb9ca05d807` (the quiet switch, review 278's third look).
- **Reviews, each by a model that did not write the code:** 267, 270, 272 on the builder's work; 274 (block, five), 276 (block, three), 278 (block, one; second look pass; third look block, one door). **The last two lines (the quiet switch) have the test but no review yet: asked of 278's thread after the merge.**
- **Windows, full run at `e07bc17ff64`, 28 November, quiet computer:** touched electron tests `Test Files 27 passed (27)`, `Tests 357 passed | 16 skipped (373)`; typecheck `EXIT 0`; lint `431 problems (0 errors, 431 warnings)`, as on `main`; `test:desktop:platforms` 41 failing, the same 41 as `main`, none new; screens `2269 passed`; the engine check prints nothing; the bundle builds.
- **Windows, at `bb9ca05d807` (two lines more), 29 November:** the plant test for the switch failed before the fix (`2 failed | 1 passed`) and passes after; types pass; every git test `Test Files 11 passed (11)`, `Tests 207 passed | 8 skipped (215)`. **Not run again at this head: the platform suite and the screens** (the two lines add `-q` to two `git switch` calls).
- **Each fix taken out makes its test fail** (run for the five of 274, and for A, B, E of 276, and for 278's two).
- **Real app, the second app (never the Owner's), 28 November 02:35, at `522b32c6d22`:** 28 calls from the window against two folders carrying every plant of reviews 267 to 276 (plain git ran the plants first). No planted program ran; nothing written through `--output`; the victim folder and the data folder untouched; a folder with a conditional include refused; status, diff, stage, commit, new worktree still work. **Not seen on the real app: the two later commits** (the deleted `.gitmodules`, the switch).
- **Left open on purpose** (ledger, 28 November; known issues): a push to a remote that is a folder on this computer runs that folder's hooks; `remote.<n>.mirror`; a name added between the read and the run; the worktree race (F1); the wrong words on a refused push; the read doors refuse with no reason shown.
- **29 November 2026, review 278's fourth look (Opus 5.5), on the quiet switch at `bb9ca05d807`: pass.** Both switch sites, four plants, host present and absent: 5 calls in each of 8 runs started nothing; plain git still ran the plants.

**After the merge, 29 November 2026 (the orchestrator, Windows).**

- The platform tests on `main` at the merge, run alone: 43 failing names against the baseline's 41. The two extra: the PTY probe (a known flake) and the door-key test "renderer never names" (a 30-second timeout under load; alone it passes, 19 passed). Our own screens' tests: 2,269 passed.
- The last two fixes on the real app (the second app, a build holding the merge). A scratch repository with a submodule whose own settings start two programs, `.gitmodules` deleted from the work tree, and a `post-checkout` hook both as a file and in the settings. Control with plain git: a status ran the submodule's two programs; a switch ran both hooks. Through the window: `repoStatus`, `review.list`, `branchSwitch` to another branch and back all answered, and the marks file was never made.
