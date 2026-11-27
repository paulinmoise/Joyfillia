# 274: third look at brief 268 (the app's git doors): the diff of its last send-back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (running programs at the Owner's level, deleting data). **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5). Say which model your environment names
- **Base:** `room/268-the-git-doors-take-a-folder-6j7f` (head `671eae20376`)

## Goal

Review 272 (`docs/process/briefs/272-second-security-review-of-268.md` on `main`, Report) confirmed F1 to F3 closed and showed F4: the simple-git doors ran plain git with the folder's own settings when the careful helper was absent (a planted `pre-commit` hook and `core.fsmonitor` ran). The builder's answer is `git diff 1db4d084d95..HEAD -- apps/desktop`: every Review door through one `carefulGit` on every platform, pinned by `GIT_DIR` and `GIT_WORK_TREE`, failing closed; and git's repository variables from the Owner's environment ignored. Say whether F4 is closed, whether the rewrite reopened F1 to F3, and find the fifth.

## Do

1. **F4.** Through the registered handlers, real git, scratch folders, with the Windows host present and absent: plant a hooks folder and `core.hooksPath`, every hook name git knows that a door could trigger (`pre-commit`, `prepare-commit-msg`, `commit-msg`, `post-commit`, `post-checkout`, `post-merge`, `pre-push`, `post-index-change`, `reference-transaction`, `pre-auto-gc`), `core.fsmonitor`, a filter, `diff.external`, a `textconv` driver with a planted `.gitattributes`, `core.pager`, `core.editor`, `gpg.program` with `commit.gpgSign`, an alias. Does any run, on any door (the builder's table of doors: check it is complete against `git-ipc.ts`)?
2. **How the settings go in.** simple-git's `config` option with its guards "opened only for those kinds of setting": which guards were opened, and does that let the WINDOW pass a setting or an option through any argument (`unsafe` options in simple-git: `allowUnsafeCustomBinary`, `allowUnsafeProtocolOverride`, `allowUnsafePack`, `allowUnsafeConfigPaths` or whatever this version names them)? Can a value from the window reach `-c`, `--upload-pack`, `--receive-pack`, `--exec`, `-u`?
3. **The pin by environment** (`GIT_DIR`, `GIT_WORK_TREE`): what else of git's environment does the child inherit from the app (`GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`, `GIT_CONFIG_COUNT`, `GIT_EXEC_PATH`, `GIT_SSH_COMMAND`, `GIT_ASKPASS`, `GIT_EXTERNAL_DIFF`, `GIT_PAGER`, `GIT_EDITOR`, `GIT_TEMPLATE_DIR`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_NAMESPACE`, `GIT_CEILING_DIRECTORIES`)? The builder says the app now ignores git's repository variables: all of them, in every child? Can a program at Low have set any of them for the app (it cannot write the Owner's environment; say so if that is the whole answer)?
4. **F1 to F3 again**, each with one run through the handlers at this head: still refused?
5. **Fail closed**: no repository, filters unreadable, the helper absent, git missing, git too old: what does each door answer, and is any answer a plain-git run?
6. **The F1 race** stays open by the builder's word (three ways to close it, each needing Windows). Your view of the three in one paragraph; which is smallest and safe.
7. Tests: none existing changed? `git-ipc-careful.test.ts`: does it fail when `carefulGit` is replaced by plain simple-git for one door?
8. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/git electron/fs-ipc electron/external-open electron/terminal electron/hardening`.

## Known and not to be reported again

The `api` door (brief 269); `terminal.start`; the blunt refusal of `http.*` and `url.*` and its wrong words on screen; a hook when the Owner types `git` in a terminal of their own.

## Done when

"Report" below holds, in 35 lines at most: a verdict (the goal met or not, apart from the race); findings ranked with file, line, how sure and the run; numbered steps for Windows and the real app; the commands' last lines; your model. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification