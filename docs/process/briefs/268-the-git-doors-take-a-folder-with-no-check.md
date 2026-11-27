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

## Report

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

## Verification