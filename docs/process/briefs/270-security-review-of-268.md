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

(The worker writes this.)

## Verification