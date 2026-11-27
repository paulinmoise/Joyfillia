# 272: second security review of brief 268 (the app's git doors), after its send-back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (deleting data, running programs). **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5). Say in your Report which model you are, if you can tell
- **Base:** `room/268-the-git-doors-take-a-folder-6j7f` (head `1db4d084d95`)

## Goal

Review 270 (`docs/process/briefs/270-security-review-of-268.md` on `main`, Report) found three ways a driven window, with an Agent writing any file in its Workspace, still made the app's git write or run outside the Workspace: F1 a worktree through a `.worktrees` junction, F2 `--output` through the read doors, F3 the folder's `credential.helper` on push. The builder's answer is the commits after `fd9dd6411a` on this branch (brief 268's Report, its last part, with two tables). Say whether each is closed, and find the fourth.

## Do

1. `git diff fd9dd6411a..HEAD -- apps/desktop`.
2. **Repeat review 270's three attacks** through the registered handlers with real git in scratch folders: each must now fail. Then vary each:
   - F1: a junction at `.worktrees` itself, above it, at the slug; a `.worktrees` FILE; the swap between the check and git's write (the builder says this race stays open: how wide, with a loop that swaps; what would close it: git's own refusal to write through a link, a fresh folder main makes with a random name, a lock?); `worktreeRemove` on a path that is a junction to elsewhere (does it follow and delete?); names (`con`, `..`, a separator, a trailing dot, 255 characters).
   - F2: every handler argument in the builder's table: is each one after `--` or checked as a ref? Try `--output`, `-O`, `--ext-diff`, `--no-index` with two outside paths, `@{...}` forms, a ref name that git accepts and that still starts an option after some transformation, a path argument that begins with `:(` (pathspec magic: `:(top)`, `:(exclude)`, `:(attr:...)`), a file path with `..`.
   - F3: the refused keys (`credential.*`, `http.*`, `url.*`, `protocol.*`, a remote's `uploadpack`/`receivepack`/`proxy`/`vcs`): by `include.path` and `includeIf`, in a worktree's config, in `.git/config.worktree`, through the environment (`GIT_CONFIG_COUNT`), by case and by a subsection the match misses. Every other setting in the builder's table that names a program or file: which still runs on push, fetch, commit, checkout, diff (`core.askPass`, `core.sshCommand`, `gpg.program` with `commit.gpgSign`, `diff.external`, `diff.<driver>.textconv` with a planted `.gitattributes` on the READ doors, `merge.<driver>.driver`, `core.pager`, `core.editor`, `sequence.editor`, `uploadpack.packObjectsHook`, `core.hooksPath`, `core.fsmonitor`, `remote.<name>.url` as `ext::` or a local path with `uploadpack`, an alias)? Show each with a run.
3. **What an ordinary person loses**: a repository whose own settings hold `http.postBuffer` or a `url.insteadOf` cannot push or fetch from the app. Is refusing right, or would resetting those keys do with less loss? Your view, one paragraph.
4. Tests: none existing changed? The builder says of two overlapping checks that taking either out fails no test: is the overlap real, or is one of them dead?
5. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/git electron/fs-ipc electron/external-open electron/terminal electron/hardening`.

## Known and not to be reported again

The `api` door (brief 269); `terminal.start`; a hook when the Owner types `git` in a terminal of their own.

## Done when

"Report" below holds, in 40 lines at most: a verdict (the goal met or not); findings ranked with file, line, how sure and the run that shows it; numbered steps for Windows and the real app; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification