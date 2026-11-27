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

27 November 2026, reviewer. **Model: Opus 5.5 (`claude-opus-5-5`), as the environment names it.** Read-only: my probe file is removed and the tree is clean. Real git **2.56.1** (and Debian's 2.39.5 where said), Node 26.12.1. Every "ran" went through the **registered handlers**, 33 door calls per plant, host present and absent.

**Verdict: block.** 4 of the 5 are closed. Finding 3 (submodules) is still open, and two more ways run a program.
**The five:** (1) hooks **closed**: no plant ran for names in an include, in `config.worktree`, with a dot, capitals, a space, non-ASCII letters, `[hook "raw"]` with `COMMAND`, or old `[hook.old]` syntax, across 14 events. (2) lazy fetch **closed**: every child has the variable and the Python host passes it on (taking it out fails the test with the host present too); 2.39.5 honours it (backported), a git older than 2.39.4 does not. (3) **open**, see A. (4) push name **closed**. (5) key command **closed**.

**Findings, most serious first:**
- **A. Blocks, certain: `submodule.<name>.ignore=none` undoes `diff.ignoreSubmodules=all`** (`git-careful.ts:73`). A `-c` default loses to the per-submodule setting, even one in the tracked `.gitmodules` the Agent writes. With a same-size edit in `sub`, the submodule's own filter and hook ran on **11 calls**: `repoStatus`, `review:list` ×2, `review:diff`, `fileDiff`, `review:commitContext`, `review:commit`, `review:push`, `review:createPr`, `branchSwitch`. Host present and absent; also on 2.39.5 (10 calls). Fix: put `--ignore-submodules=all` on each status and diff command line (a command-line option sets git's override), or refuse `submodule.*.ignore`.
- **B. Blocks, certain: an `includeIf` the read cannot see** (`git-careful.ts:169`). The names are read in the main checkout, but `git worktree add` and `git worktree remove` start a child git inside the new worktree, where `includeIf "gitdir:**/worktrees/**"` (or `onbranch:other`, `onbranch:hermes/**`) pulls in a file naming new hooks and filters. Its smudge filter, clean filter and hooks ran on `worktreeAdd` ×2 and `worktreeRemove`, host present and absent, on 2.56.1 and 2.39.5. The filters had this gap before the fix too. Fix: refuse a folder whose local settings hold `includeif.*` (like `TRANSPORT_KEYS`), or add with `--no-checkout` and run the checkout as a careful git in the new worktree.
- **C. Blocks, certain, there since 268's push: a remote that is a local folder runs that folder's hooks.** `remote.origin.url=W/.evil.git` (step 5: `remote.<n>.url`/`pushurl`, `remote.pushDefault` and `branch.*.pushRemote` are all outside `TRANSPORT_KEYS`). `receive-pack` runs in that repository without the `-c` pins: its `hooks/pre-receive` and its `hook.*` lines ran on `review:push` and on `review:commit` with push (`git-review-ops.ts:676`), host present and absent, on 2.56.1 and 2.39.5. Fix shown on plain git: `protocol.file.allow=never` in `remoteGitSettingsIn` gives "transport 'file' not allowed".
- **D. Should fix, certain: step 8 is red.** `git-careful.test.ts:52` ("every setting that can start a program is pinned") still lists 14 keys; the fix adds 3. Updating it adds keys; it weakens nothing.
- **E. Should fix, certain: `exceptSubmodules` has no test.** With it taken out (`git-review-ops.ts:600`) the new file gives 15 passed. Yet plain `git -c diff.ignoreSubmodules=all add -A` ran the submodule's clean filter: the guard is needed but untested.
- **F. Note, certain: `remote.origin.mirror=true`** turns a plain push into a mirror push. `review:commit` with push deleted the remote's `keep` and `release` branches. It runs no program, but it changes what is sent. `remote.<n>.push` with `+` forces the same way (not run).
- **G. Note:** in a partial clone of the Owner's own, `worktreeAdd` from a branch whose files were never fetched fails ("could not fetch … from promisor remote"). The cost is wider than the comment says (`no-console-git.ts:180`). Push and fetch still work.
- **H. Note:** one read per door. The window is the whole door, 20 to 220 ms here (commit with push the longest), the same window the filters have. A name added in it is not pinned.
**Did not run (step 2, 4):** an untracked nested repository (`review:stage` with no path, with it as the path, then commit); `submodule.recurse=true` with switch, revert and worktree; `push.recurseSubmodules=on-demand`; `review:diff` of `sub/s.txt` (it reads the file, starts no git there); `gc.recentObjectsHook` via the commit's auto-maintenance; `maintenance.prefetch`. Other command keys no door reaches: `diff.*.command`/`textconv` (blocked by the flags), `merge.*.driver`, `alias.*.command`, `pager.*`, `trailer.*.cmd`, `*tool.*.cmd`, `sendemail.*`, `uploadpack.packObjectsHook` (protected config only). Not run: the race between `ls-files` and `add`, and paths with a line break or a leading `:` (read: `-z` plus `literal` magic look right).
**Broken by the fix (step 6): nothing.** Status, diff, stage one and all, unstage, commit with push, first push of a new branch (`feat...origin/feat`) and new worktree all work. In a repository with a submodule, commit-all committed `work.txt` and `new.txt`. **Step 7:** each of the five taken out gives `2 failed | 13 passed (15)`; only `exceptSubmodules` out gives 15 passed. No existing test changed.

**Windows** (`W` a Workspace, developer tools; each must not open `calc` after the fix):
1. Add a submodule `W\sub` with `git submodule add`. Inside it, commit `.gitattributes` (`*.txt filter=x`) and `s.txt`, then `git -C W\sub config filter.x.clean calc`. Run `git -C W config -f .gitmodules submodule.sub.ignore none`, change one letter of `s.txt` (same size), then `hermesDesktop.git.repoStatus('W')`.
2. Make `C:\t\e.cfg` with `[hook "e"]`, `event = post-checkout`, `command = calc`. Run `git -C W config "includeIf.gitdir:**/worktrees/**.path" C:/t/e.cfg`, then `worktreeAdd('W',{name:'side'})`.
3. Run `git init --bare W\.r.git` and write a `pre-receive` there that runs `calc`. Then `git -C W remote set-url origin W/.r.git`, `git -C W branch --unset-upstream`, `review.push('W')`.

**Last lines** (from `apps/desktop`, umask 022). Step 8: `Test Files 1 failed | 10 passed (11)`, `Tests 1 failed | 197 passed | 11 skipped (209)`. The new file alone: `Test Files 1 passed (1)`, 15 passed. Probes: their logs give the counts above.

## Verification
