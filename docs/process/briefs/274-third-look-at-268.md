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

27 November 2026, reviewer. **Model: the environment names Fable 5.2 (`claude-fable-5-2`).** Diff `1db4d084d95..671eae2037`: `apps/desktop/electron` and brief 268 only. Read-only: no code changed; my probe file is removed and the tree is clean. Real git 2.56.1 (2.39.5 where said), Node 26.12.1, scratch folders in `/tmp`. Every "ran" below went through the **registered handlers**: all 21 channels of `git-ipc.ts` (the builder's table misses none that starts git; `scanRepos` starts none), 35 argument shapes, each with the Windows host present and absent.

**Verdict: F4 as review 272 showed it is closed, and F1 to F3 still refuse. The goal is NOT met: five more ways run a program the folder names at the Owner's level, and three of them work from doors that only read.**

**Findings, ranked. All block; all certain and run, except where "unsure" says what settles it.**
1. **Hooks named in the settings (the fifth).** Git 2.54 and later reads `hook.<name>.command` and `hook.<name>.event` from `.git/config`; `core.hooksPath` does not stop them, and `carefulGitConfig` (`git-careful.ts:51-68`) has no `hook.*` line. 21 of 35 door calls ran the plant, host present and absent: also `repoStatus`, `review:list`, `review:commitContext`, `fileDiff` (a status rewrites the index: `post-index-change`). With git 2.39.5: 0 of 35. Unsure for the Owner's machine: the pin is 2.53.0+3 (`pm/lock.json:192`), but `resolveGitBinary` (`main.ts:3230`) takes the git that is installed; `git --version` there settles it. Fix, shown on plain git: `-c hook.<event>.enabled=false` for each event.
2. **A missing object makes every door fetch (the F3 class, through the read doors).** A folder that names a promisor remote (`extensions.partialClone`, `remote.<n>.promisor`) and lacks one blob: git fetches it during a status or a diff. `remoteGitSettingsIn` (`git-careful.ts:175`) guards only push, fetch and `gh`. Its `remote.<n>.uploadpack` ran on 11 of 19 calls (`repoStatus`, `review:list`, `review:diff`, `fileDiff`, `review:commitContext`, `review:commit`, `review:revert`), and with an https remote answering 401 its `credential.helper` ran on the same 11. Git 2.39.5 too (plain run). Fix, shown: `GIT_NO_LAZY_FETCH=1` in every child's environment.
3. **A submodule's own settings.** `W/sub/.git/config` with a filter, `diff.external` or a hook: 12 of 19 calls ran them (`repoStatus`, `review:list`, `review:diff`, `fileDiff`, `review:commitContext`, `review:stage`, `review:commit`), on git 2.56.1 and 2.39.5. The filter names are read from the outer repository only (`git-careful.ts:134`), and `--no-ext-diff` is not handed down. The submodule's `core.fsmonitor` did not run, as send-back 1 says; its "closed for the calls that write" does not hold for filters. No fix tried: `--ignore-submodules` does not cover `add`.
4. **The branch's own name becomes an option of push. New in send-back 1.** `git-review-ops.ts:713,786` hand `status.current` to `git push -u origin`. With `.git/HEAD` at `refs/heads/--receive-pack=<shell line>` (git accepts the name) and `push.default=current`, the line ran on `review:push`, `review:commit` with push, and `review:createPr`. Before `9013ee0552` simple-git refused it ("--receive-pack is not permitted", run); `pushCarefully` (`:655`) has no such guard. Fix, shown: push `refs/heads/<name>:refs/heads/<name>`, or `--end-of-options`.
5. **`gpg.ssh.defaultKeyCommand`.** With `commit.gpgSign=true` and `gpg.format=ssh`, `review:commit` ran it (2.56.1 and 2.39.5). The list pins the four programs (`git-careful.ts:62-65`), not this key; `gpg.program` and the two others did not run. Fix, shown: `gpg.ssh.defaultKeyCommand=`. The add-on's list (`history.py:105`) has neither this nor `hook.*`: read, not run.
6. **Note: "ignores git's repository variables" is true of the asking only.** `envWithoutRepo` is used at `git-place.ts:82` and `git-careful.ts:138,180`. simple-git's children get five variables (`GIT_SSH_COMMAND`, `GIT_SSH`, `GIT_ASKPASS`, `SSH_ASKPASS`, `GIT_TERMINAL_PROMPT`) and the pin. Every other child (`runGit` `git-worktree-ops.ts:19`, fetch `:46`, revert `git-review-ops.ts:613`, push `:658`, the `--no-index` diff `:530,573`) gets the app's whole environment, all 15 of the brief's names included; the command line beats `GIT_DIR` and `GIT_WORK_TREE` only. Run with a recording git. A program at Low cannot write the Owner's environment, and main puts no `GIT_*` there (`main.ts:796,1113,1316` set other names): that is the whole answer for Low.
7. **Note: the new test.** `git-ipc-careful.test.ts` fails when `review:stage` or `review:commit` goes back to plain simple-git (`4 failed | 63 passed`, each). It passes with `review:revParse` plain: its plants cannot see a call that fires no hook and no fsmonitor. With `pinnedEnv` taken out of `carefulGit` (`git-review-ops.ts:214`) all of `electron/git` passes (`175 passed`): the Review doors' pin has no test. No test from before 268 changed; 268's own two got new line breaks, one `core.autocrlf` line and one test.

**F4 (step 1).** A hooks folder and `core.hooksPath` with 24 hook names (the brief's ten among them), `core.fsmonitor`, two filters (clean, smudge, process) with `.gitattributes`, `diff.external`, a textconv and a diff driver, `core.pager`, `pager.*`, `core.editor`, `gpg.program` with `commit.gpgSign`, 18 aliases, a merge driver: none ran on any of the 70 calls. Plain git ran the hooks, the fsmonitor, the filters, the textconv and the driver.
**Settings and options (step 2).** Opened in simple-git (`git-review-ops.ts:173-183`, `:213`): ask-pass, ssh command, editor, filter, fsmonitor, git proxy, gpg program, hooks path, pager, protocol, custom binary. Still shut: pack (`--upload-pack`, `--receive-pack`, `--exec`), config paths, alias, credential helper, external diff, include, template. No value from the window reached `-c` or an option: `--output=…` as a path, a path in a list, a ref, a base, a branch or a message was refused or read as a path or as the message; the Vault stand-in was untouched. Finding 4 comes from the folder, not the window.
**F1 to F3 (step 4).** F1: `.worktrees` as a link to Start-up and to the data folder, three calls refused, both folders empty. F2: seven read calls gave the empty answer. F3: eight transport settings, one through an include: commit-and-push and push refused, nothing ran, nothing pushed. Reopened only by findings 2 and 4.
**Fail closed (step 5).** No repository, a broken `.git/config`, a filter name with `=`, git missing, a git that always fails: reads gave their empty answer, writes rejected, no plant ran on any of the 350 calls. A git too old for `--path-format` ends in the refusal: read, not run.
**The race (step 6).** (a) alone is not safe: a handle on `.worktrees` stops the swap of that folder, but the new folder is Low too, so the Agent plants a junction inside it while the checkout runs, and Git for Windows reads a junction as a folder. (c) is safe but moves every worktree and needs a product decision, and the Agent must still write there. **(b) is the smallest that is safe:** main makes `.worktrees` and the new folder at Medium, git checks out, then main gives the new folder Low. Read, not run; it needs Windows.

**Windows and the real app** (`W` a Workspace, developer tools; `calc` stands for the program). Each opens `calc` today and must not after the fix.
1. `git --version` of the app's git. Then `git -C W config hook.x.event post-index-change`, `git -C W config hook.x.command calc`, change a tracked file, `hermesDesktop.git.repoStatus('W')`.
2. `git -C W config extensions.partialClone e`, `remote.e.promisor true`, `remote.e.url <a bare repository>`, `remote.e.uploadpack calc`; delete the object file of `git rev-parse HEAD:work.txt`; `review.diff('W','work.txt','worktree',null,false)`.
3. A repository `W\sub` with a committed `s.txt` and `.gitattributes` (`*.txt filter=x`), added to `W` and committed; `git -C W\sub config filter.x.clean calc`; change `s.txt`; `repoStatus('W')`.
4. `W\.git\HEAD` = `ref: refs/heads/--receive-pack=calc;#`, that ref file holding a commit, `push.default current`, `origin` a bare repository; `review.push('W')`.
5. `git -C W config commit.gpgSign true`, `gpg.format ssh`, `gpg.ssh.defaultKeyCommand calc`; `review.commit('W','x',false)`.

**Commands' last lines** (from `apps/desktop`, umask 022). Step 8: `Test Files 24 passed (24)`, `Tests 314 passed | 11 skipped (325)`. My probes: every one `passed`; the counts above are from their logs.

## Verification