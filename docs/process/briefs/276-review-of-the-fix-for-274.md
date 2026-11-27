# 276: review of the orchestrator's fix for review 274's five findings (brief 268, the app's git doors)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (running programs at the Owner's level)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud. The fix was written by the orchestrator (Fable 5.2); 268 itself by another Opus thread. Say which model your environment names
- **Base:** `fix/268-review-274` (head `ceca7d33ea0`). The diff to review: `git diff e0ce0295934..ceca7d33ea0 -- apps/desktop/electron` (four files)

## Goal

Review 274 (`docs/process/briefs/274-third-look-at-268.md` on branch `origin/review/274-third-look-at-268`, Report) blocked 268 with five ways a folder's own settings ran a program at the Owner's level through the bridge's git doors. Both of 268's send-backs were used, so the orchestrator wrote the fix. Say for each of the five whether it is closed, whether the fix broke a door, and what the sixth is.

## What the fix does (check each; do not take it on trust)

1. **Hooks named in settings** (`hook.<name>.command`, git 2.54 on): `carefulGitSettingsIn` (`git-careful.ts`) reads the names with the filters' in one call (`NAMED_KEYS`) and adds `hook.<name>.enabled=false` for each (`hookPins`).
2. **A missing object makes git fetch:** `GIT_NO_LAZY_FETCH=1` in every child: `execGit` (`no-console-git.ts`), `carefulGit`'s simple-git (`git-review-ops.ts`), and the environment `gh` gets (`carefulGitEnvFor`).
3. **A submodule's own settings:** `diff.ignoreSubmodules=all` and `status.submoduleSummary=false` in `carefulGitConfig`, and every `git add` of the doors leaves out the index's entries of mode 160000 (`exceptSubmodules`, `git-review-ops.ts`). The cost, accepted for the beta: a change inside a submodule does not show in Review.
4. **The branch's name as an option of push:** the first push sends `refs/heads/<name>:refs/heads/<name>` (`firstPush`).
5. **`gpg.ssh.defaultKeyCommand`:** emptied in `carefulGitConfig`.

The new test file is `git-ipc-careful-folder.test.ts`: each plant, a control on plain git, then every door through the registered handlers, host present and absent. On Windows with git 2.54 it gave 9 failed of 15 before the fix and 15 passed after.

## Do

1. For each of the five: plant it as review 274 did (its numbered Windows steps name the settings), run every door through the registered handlers with real git, host present and absent. Does anything run? Use the newest git you can get and say its version; say what an older git does.
2. **Hooks:** every way a setting names a hook that the read misses: another scope or an include (`include.path`, `includeIf`), a worktree's own config (`extensions.worktreeConfig`), a name with odd letters, case, a dot, `=`; a name added between the read and the run (say how wide that window is; the filters have the same one). Is `enabled=false` honoured for every event, and by the newest git? Is there a second family of settings that starts a program which neither list has (walk `git help --config` of the newest git for every key whose value is a command or a program: list those not pinned, each with whether a door can reach it)?
3. **No lazy fetch:** does any door's child lack the variable (the Windows host path: does the Python host pass the environment on)? Does a door that must fetch (the new worktree's base, push) still work in an ordinary repository? What breaks in a partial clone of the Owner's own?
4. **Submodules:** an untracked folder with its own `.git` inside the Workspace (not yet in the index) and `review:stage` with no path, or with that folder as the path; a submodule added to the index between `ls-files` and `add`; a path with odd letters, a line break, a leading `:`; `review:commit`'s own `git commit`; `review:revert`'s `checkout`; `branchSwitch` and `worktreeAdd` (a checkout that would populate a submodule); `review:diff` of a path inside a submodule. Does any start a git inside it?
5. **Push:** a branch name with every sign git accepts; the plain `git push` taken when the branch has an upstream (`branch.<name>.remote`, `branch.<name>.merge`, `remote.<n>.push`, `push.default`, `remote.pushDefault` named by the folder): can any of these make push run a program or send somewhere the Owner did not choose? `TRANSPORT_KEYS` refuses some: which are left?
6. **What the fix broke:** the ordinary flows still work (status, diff, stage one and all, unstage, commit, commit and push, first push of a new branch, new worktree, switch). A repository with a submodule: does commit-all still commit the outer change?
7. The tests: does `git-ipc-careful-folder.test.ts` fail when each fix is taken out, one at a time (five runs)? No existing test changed?
8. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/git electron/no-console-git`.

## Known and not to be reported again

The worktree race (F1); the wrong words on a refused push; the `api` door (269); the main socket (275); `terminal.start`; that the add-on's own list (`joybot-engine/addon/joybot/history.py`, `_careful`) lacks the same lines (it gets its own brief: say only if a door of THIS diff reaches it).

## Done when

"Report" below holds, in 35 lines at most: a verdict (pass, pass with should-fix, or block); findings ranked with file, line, how sure, and the run; numbered steps for Windows; the commands' last lines; your model. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification