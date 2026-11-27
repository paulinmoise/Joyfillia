# 270: security review of brief 268 (the app's git doors)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (deleting data). **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/268-the-git-doors-take-a-folder-6j7f` (head `fd9dd6411a6`); it sits on brief 262 (`a4e9dee9782`, on `main` since 27 November)

## Goal

Brief 268 (`docs/process/briefs/268-the-git-doors-take-a-folder-with-no-check.md` on this branch: Approach, Report with its table of ways a folder's files can redirect git) closes two things: the app's git doors took any folder from the window (review 267, finding 1: `worktreeAdd` then `review.revert` deletes a folder's files), and a Workspace's own git settings could send the app's git to another folder (`core.worktree`). Find a way a driven window, with an Agent writing any file inside a Workspace's folder, still makes the app's git delete, overwrite or run something outside that Workspace.

## Do

1. `git diff a4e9dee9782..HEAD -- apps/desktop`.
2. **Every git handler** in `git-ipc.ts`: does each one that changes anything go through the guard, with all three places asked (the folder named, the work tree, the repository's own folder)? Any handler or code path that reaches git another way (`simple-git`, the review ops, the worktree ops, the updater, the plugin installer's git: the last two are not the window's, say so)?
3. **The pin** (`--git-dir` and `--work-tree` on the command line): does it hold against each row of the builder's table? Try with real git in a scratch folder: a `.git` FILE (`gitdir:`), a `.git` junction or link, `core.worktree`, `GIT_DIR`/`GIT_WORK_TREE`/`GIT_CONFIG_*` in the app's environment, `include.path`/`includeIf`, a worktree's `gitdir` and `commondir` files, submodules (`branchSwitch` with `submodule.recurse`), sparse checkout, a tracked symlink that a checkout follows out of the folder, a tracked path with `..` or a Windows-only spelling (`.git~1`, trailing dot, `con`), hooks and filters after the check (the builder says a filter added between the read and the run is not emptied: how wide?), `core.fsmonitor`, `core.sshCommand`, `core.editor`, the pager, `alternates`.
4. **`revert` with the bin**: what goes to the bin and what is restored; a link among the untracked files; a file replaced by a link between listing and binning; the bin refusing halfway (the builder: earlier files stay in the bin, nothing deleted: true?); a drive with no bin.
5. **"Empty folder" for a new repository**: judged at the init, not before? A race: empty at the check, filled before `git init`; a junction named as the folder.
6. **The read doors** still follow a planted `core.worktree` (the builder's "Still open"): what can a driven window READ with them outside the Workspace (the Vault's files? a diff of any folder it names is already possible through `readFileText`: say whether this adds anything).
7. **The remote-facing calls**: git's safe settings through the environment; refused with an old git. Does any still run a credential helper, an `ssh` command or a hook chosen by the folder?
8. Tests: none existing changed? Take each new line out in a scratch copy: which fail no test (the builder says nine do)?
9. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/git electron/fs-ipc electron/external-open electron/terminal electron/hardening`.

## Known and not to be reported again

The `api` door reaches the engine's routes (brief 269); `terminal.start`; a Git hook when the Owner types `git` in a terminal of their own; the builder's "Still open" except where you can show it is worse than written.

## Done when

"Report" below holds, in 40 lines at most: a verdict; findings ranked with file, line, how sure and the run that shows it; the builder's table re-checked row by row (held / not held / not tried); numbered steps for Windows and the real app; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

27 November 2026, worker (Fable 5.2, high). Diff `a4e9dee978..fd9dd6411a`, electron only. Real git 2.56, Node 26, in scratch folders in `/tmp` (removed). The brief's run (step 9) passes: `Test Files 23 passed (23)`, `Tests 235 passed | 11 skipped (246)`. No existing test changed; the nine take-one-line-out claims I did not re-verify line by line (trusted). My three attack files were removed after.

**Verdict: the brief's goal is NOT met.** Three ways a driven window still makes the app's git write or run **outside** the Workspace, all reproduced through the real registered handlers with the guard active. F1 is a gap in the new guard; F2 and F3 pre-date 268 but sit inside what it claimed to close (267 findings 1 and 2) and are worse than the builder wrote.

**Findings (ranked).**
1. **F1 — `worktreeAdd` escapes through a `.worktrees` junction (important, certain).** `git-worktree-ops.ts:365` (and `:309`,`:322`,`:333`,`:404`) build the new worktree at `<root>/.worktrees/<slug>` and never refuse it. The Agent makes `.worktrees` a junction out of the Workspace; the guard checks only `resolved` and `pinRepo(root)` (`:343`,`:347`), both the Workspace, which pass. `git worktree add` then checks the branch's files out through the link. Shown: with `.worktrees` → the Start-up folder, `worktreeAdd(W,{name,base:'payload'})` wrote `run.bat` into Start-up (runs at the Owner's level at next sign-in); with it → the data folder, `worktreeAdd(W,{existingBranch:'payload'})` wrote the branch into `Company/payload`. The pin does not help: the target dir itself is the escape. Fix: refuse the real path of the worktree parent/target, as the places are refused.
2. **F3 — a folder's `credential.helper` runs a command at the Owner's level on push (important, certain).** `git-careful.ts:47` keeps the credential helper ("the Owner's sign-in") but does not scope it to global, and `reviewPush`/`reviewCommit(push)`/`reviewCreatePr` push through `gitFor` (`:665`,`:589`,`:604`,`:671`) — plain simple-git off Windows, careful env on it, neither touching `credential.helper`. The Agent sets `W/.git/config` `credential.helper = !cmd` and `remote.origin.url` to any https that answers 401; `review.commit(W,'x',true)` or `createPr(W)` runs `cmd`. Shown: a 401 server + `git -c <carefulGitConfig> push` ran the helper and created `/tmp/credtest/PWNED`. `gh`'s own git (`carefulGitEnvFor`) is also not covered. Fix: add `credential.helper=` (empty, resets the multi-valued list) to `carefulGitConfig`, or pin `-c credential.helper=` + the Owner's global helper explicitly.
3. **F2 — read doors `review:list`/`review:diff` overwrite any file via `git diff --output` (important/pre-existing, certain).** `git-ipc.ts:85,88` register these with no `checked`; `git-review-ops.ts:341` (`range = baseRef`) and `:435` (`safe([baseRef,'--',filePath])`) put the window's `baseRef` into git's argv before `--`. `baseRef=--output=<path>` makes git write the diff to that path. Shown: `review:list(W,'lastTurn','--output=<data>/vault.json')` overwrote the Vault with diff-stat; `review:diff(W,'a.txt','lastTurn','--output=<Start-up>/a1.bat')` created a file in Start-up. Content is diff-framed (partial control); the arbitrary overwrite/create outside the Workspace is the hole. This is the builder's "read doors still open" row, and it is a **write** primitive, not a read leak — worse than "nothing is written or run." Fix: pass `--` / reject `baseRef` starting with `-`, or refuse the folder as the mutating doors do. `fileDiff` is safe (filePath is after `--`).

**Builder's table, re-checked.** Held (git-ipc-places tests pass on real git): `.git` file, `.git` link/junction, `core.worktree` (+include), worktree `gitdir`, the command-line pins beating a post-check config change. Held by design, not re-exploited: `GIT_*` from env (comes from main, not the folder); hooks/`fsmonitor`/`sshCommand`/editor/pager/gpg/`ext::` (careful list); filters (emptied) — the filter-added-between-read-and-run race is real and escalates to Owner-level exec on any careful checkout, but pre-dates 268 and 268 narrowed it (revert is now careful on all platforms, was plain). Not tried: submodules, sparse checkout, in-tree symlink a checkout follows, Windows 8.3/device names. **Not held:** `credential.helper` (F3); the read doors (F2 — worse than written); `alternates` stays open but is read-only (no new write). **Not in the table — new:** the `.worktrees` parent-dir junction (F1).

**Windows / real-app steps** (`W` a Workspace; dev tools):
1. F1: `mklink /J W\.worktrees "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"`, then `hermesDesktop.git.worktreeAdd('W',{name:'p',base:'<branch with x.bat>'})` → `x.bat` in Start-up.
2. F3: in `W`, `git remote set-url origin https://github.com/<any-private>.git`, `git config credential.helper "!calc"`, then `hermesDesktop.git.review.commit('W','x',true)` or `review.createPr('W')` → `calc` runs.
3. F2: `hermesDesktop.git.review.list('W','lastTurn','--output=<data folder>\\vault.json')` → the Vault is overwritten; `review.diff('W','work.txt','lastTurn','--output=<Start-up>\\a.bat')` → a file lands in Start-up.

**Commands' last lines** (from `apps/desktop`, step 9): `Test Files 23 passed (23)` / `Tests 235 passed | 11 skipped (246)`. F2 confirm: `victim` went from `PRECIOUS-ORIGINAL` to diff-stat; `planted` created with `+INJECTED-CONTENT`. F3 confirm: `HELPER RAN: get` and `/tmp/credtest/PWNED` created. F1 confirm: `F1 startup has run.bat: true`, `F1b data/payload: [".git","run.bat","work.txt"]`.

## Verification

27 November 2026, by the orchestrator. Taken as written: **the goal is not met**; none of it repeated by me. All three went back to 268's builder (its first send-back). F2 and F3 are on `main` today, older than brief 268: in known issues. The reviewer wrote that its session ran on another model than the one it was started with; I cannot check that from here, and the board keeps what was asked for (Fable 5.2). Only this file is on `main`.
