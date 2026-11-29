# 278: a short review of the orchestrator's second fix on 268 (review 276's findings A, B, D, E)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (running programs at the Owner's level)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud. The fix was written by the orchestrator (Fable 5.2). Say which model your environment names
- **Base:** `fix/268-review-274` (head `522b32c6d22`). The diff: `git diff ceca7d33ea0..522b32c6d22 -- apps/desktop/electron` (three files, 117 lines)

## Goal

Review 276 (`docs/process/briefs/276-review-of-the-fix-for-274.md` on `main`, Report) blocked the first fix with A (a submodule's own `ignore=none` beats `diff.ignoreSubmodules`), B (a conditional include read only inside a new worktree), C (a remote that is a folder runs its hooks), and should-fix D and E. This diff answers A, B, D and E. **C is left open on purpose** (ledger, 28 November 2026; known issues; brief 277): do not report it again. Say whether A and B are closed, whether the diff broke a door, and what it missed. A short job: one hour.

## What the diff does

- **A:** `carefulGitSettingsIn` (`git-careful.ts`) reads the names of `submodule.<name>.*` from the settings and from the work tree's `.gitmodules` (`gitmodulesKeys`) and adds `submodule.<name>.ignore=all` for each (`submodulePins`), on git's command line.
- **B:** the same read now asks for each setting's scope (`--show-scope`); an `includeif.*` key at scope `local` or `worktree` refuses the folder (`PLACE_BLOCKED`), so no git runs there. The Owner's global ones pass.
- **D:** the pinned list in `git-careful.test.ts` has the three added keys.
- **E:** the submodule plant in `git-ipc-careful-folder.test.ts` now has a filter, a same-size edit and `ignore = none` in `.gitmodules` and in the settings; a new plant covers B. On Windows, with each of the three pieces taken out, the plant's test failed.

## Do

1. **A, through the registered handlers, real git, host present and absent:** review 276's Windows step 1 (its plant), on every door. Then the ways around the names: a submodule whose name differs from its path; a name with a dot, a space, capitals, non-ASCII letters; a submodule in the index with no line in `.gitmodules` and none in the settings (what does git then use for it, and does `diff.ignoreSubmodules=all` hold?); `.gitmodules` as a link to another file, or unreadable, or malformed (the door must refuse, not run plain); a nested submodule; `submodule.<name>.ignore` set inside an included file.
2. **B:** review 276's Windows step 2 on every door. Then: `include.path` (unconditional: is what it brings read and switched off?) pointing at a file that itself holds an `includeIf`; an `includeIf` in `config.worktree`; one written with other capitals; `--show-scope` on the oldest git you can get (the read must fail closed where git does not know it: say from which version it exists). Does the refusal also stop the read doors (it should: say what the screen then shows)?
3. **Parsing:** `--show-scope -z --name-only` gives scope and name in turn. Can a name or a value shift the pairs (a name with a line break; an empty name)? Can a setting given on the command line or in the environment appear with a scope that changes the answer?
4. **Broken by the diff:** an ordinary repository, one with a real submodule (`git submodule add`), and one where the Owner's GLOBAL settings hold an `includeIf`: status, diff, stage, commit, push, new worktree, switch all work?
5. The trimmed door list in `git-ipc-careful-folder.test.ts` (22 calls, one for each git command a door runs; `git-ipc-careful.test.ts` still asks every door in every form): is any git command a door runs missing from it?
6. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/git-careful.test.ts electron/git-ipc-careful-folder`.

## Done when

"Report" below holds, in 25 lines at most: a verdict (pass, pass with should-fix, or block); findings ranked with file, line, how sure and the run; the command's last lines; your model. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

27 November 2026, reviewer. **Model: Opus 5.5 (`claude-opus-5-5`), as the environment names it.** Read-only: my probe files are removed, no code changed. Real git 2.56.1, Node 26.13.1, Linux. Every "ran" went through the **registered handlers**, the 32 calls of the old door list (plus `worktreeAdd` from `origin/main`), host present and absent.

**Verdict: block.** B is closed. A is closed for every form asked, except one way round it. Nothing broken.

- **1. Blocks, certain: `.gitmodules` taken out of the work tree undoes A** (`git-careful.ts:243`). When the file is not in the work tree, git reads `:.gitmodules` (the index), then `HEAD:.gitmodules`. The app reads only the work-tree file, so it pins nothing, and `ignore = none` from the index or HEAD wins again. The plant is 276's step 1 with `.gitmodules` deleted (A2), or also `git rm --cached` (A3). The submodule's filter and hook ran on **7 calls**: `repoStatus`, `review:list` ×2 (likely uncommitted and lastTurn), `review:commitContext`, `review:push`, `review:createPr`, `review:commit`. Host present and absent, both forms. Fix: also read `--blob=:.gitmodules` and `--blob=HEAD:.gitmodules` (with `GIT_NO_LAZY_FETCH`), or refuse a folder whose index has a gitlink when the work tree has no `.gitmodules`. The test plant (E) covers only the work-tree file.
- **2. Should fix, certain: the refusal is silent on the read doors.** With B planted, `repoStatus` gives `null`, `review:list` gives `{files:[]}`, the diffs give `""`, the branch lists give `[]`. So the screen shows no git and no changes, not why. The write doors give "This place cannot be written from here." A malformed `.gitmodules` gives the same empty reads, and on the write doors "The folder's git filters could not be read", which names the wrong thing.
- **3. Note, certain: the trimmed list (step 5).** It drops forms that are separate git commands: `diff --stat <ref>` over the whole work tree (`review:list` lastTurn; in item 1 it ran the plant on its own), `checkout HEAD -- .` (revert all), `reset -q HEAD` (unstage all), `worktree add <dir> <branch>`, and the second `--no-index` call site (`fileDiff` on a new file, `git-review-ops.ts:585`). No list, old or new, asks `worktreeAdd` from a remote branch (`fetch`, `worktree add --track -b`, `remote set-branches`, `branch --set-upstream-to`) or `gh`'s own git (no `gh` in the tests). I ran the `origin/main` form: it held.

**Held (ran):** A: a name unlike its path, with a dot, a space, capitals and `ü`; `.gitmodules` as a link to another file, or a broken link (git reads nothing); malformed (refused, no git run); a gitlink with no `.gitmodules` and no settings (`diff.ignoreSubmodules=all` holds); `ignore = none` in an included file; an empty name (git ignores it). B: 276's step 2; `include.path` to a file holding the `includeIf` (scope `local`); `includeIf` in `config.worktree` (scope `worktree`); `[INCLUDEIF …]`/`PATH` (git lowercases them). Also held: `push.recurseSubmodules=on-demand` and `.gitmodules` `fetchRecurseSubmodules = true`, with the submodule's `pre-push`, `uploadpack` and `receivepack` (the pinned `submodule.recurse=false` beats them). Nested submodules were not run on their own: the outer one is never entered.
**Parsing (step 3):** each record is `scope NUL name NUL`. Neither part can hold a NUL. A subsection cannot hold a line break (the parser refuses it). The app's own `-c` lines name no `includeif`, `filter`, `hook` or `submodule.*.*` key, and `envWithoutRepo` strips `GIT_CONFIG_PARAMETERS`/`COUNT`. **Oldest git:** `--show-scope` exists from git 2.26.0 (from the release notes; I did not run an older git). An unknown option exits 129, which is not 0 or 1, so the read fails closed.
**Broken (step 4): nothing.** In an ordinary repository, one with `git submodule add`, and with a GLOBAL `includeIf` (`gitdir:/**`, `onbranch:main`; its include took effect): status, list, diff, stage, unstage, commit with push, push, new worktree, remove and switch all worked, host present and absent.
**Last lines** (from `apps/desktop`, umask 022): `Test Files  2 passed (2)`, `Tests  27 passed | 11 skipped (38)`.

**Second look** (27 November 2026, Opus 5.5, head `658464ec3f5`, read-only). **Finding 1 is closed.** I ran these through the handlers, the fix's 27 calls, host present and absent: 12 of 12 ran nothing.
- **Deleted from the work tree**, with and without `git rm --cached`: nothing ran. Plain git ran the plant in both.
- **Unborn `HEAD`** (`--orphan`, `.gitmodules` only in the index): nothing ran. Plain git ran the plant.
- **Unmerged `.gitmodules`** (three stages, names `alpha`/`beta`, file deleted): nothing ran. Git gives an unmerged `.gitmodules` no name and ignores the submodule, and the HEAD copy is also read.
- **`.gitmodules` as a folder:** refused. The read doors give empty, the write doors "filters could not be read" (finding 2 again). **A broken link:** the doors work and git reads nothing from it.
- **Missing blob:** reading `:.gitmodules` with the blob missing cannot fetch it (`execGit` always sets `GIT_NO_LAZY_FETCH`). I found no other way round the same read.
- **Note:** any failed blob read counts as "not there" (`git-careful.ts`, `kept.map`). That is safe only because git's own read fails the same way. A narrower check would refuse when the object is in the index but cannot be read.
- **Last lines:** `Test Files  2 passed (2)`, `Tests  30 passed | 11 skipped (41)`.

**Third look** (27 November 2026, Opus 5.5, head `e07bc17ff64`, read-only). **Block: finding 1 is closed for status and diff, but open through `branchSwitch`** (`git-worktree-ops.ts:658`, and `:367` for `worktreeAdd` to the default branch). Checked through the handlers, host present and absent.
- **Held:** `.gitmodules` deleted (S1), also with `git rm --cached` (S2), and unborn `HEAD` (S4) ran nothing, on the 33 calls of the old list plus `worktreeAdd` from `origin/main`. Commit, revert (one file and all), stage, unstage, push and worktree add/remove all held.
- **Ran:** `git switch <branch>` without `-q` prints the local changes, using a diff of its own that `--ignore-submodules` cannot reach (switch has no such option). With no name pinned, it went into the submodule: its filter and hook ran on `branchSwitch` in S1, S2, S4, and S7 (a second branch at the same commit). Even a switch to the branch already checked out ran them.
- **Why the test missed it:** its `other` branch has no submodule, so the diff after the switch is empty.
- **Fix, tried on plain git:** `switch -q` starts nothing. With `submodule.sub.ignore=all` pinned it also starts nothing.
- **Plain git, with the app's settings:** `commit -m`, `commit -am`, `checkout HEAD -- .`, `reset -q HEAD` and `worktree add` start no git in the submodule.
- **Last lines:** `Test Files  2 passed (2)`, `Tests  30 passed | 11 skipped (41)`.

**Fourth look** (29 November 2026, Opus 5.5, head `bb9ca05d807`, read-only). **Pass: the third-look finding is closed.** Checked through the handlers, host present and absent, on the four plants: deleted (S1), with `git rm --cached` (S2), unborn `HEAD` (S4), and a second branch at the same commit (S7).
- **Doors, in order:** `branchSwitch` to `main` (the branch already out; in S4 the switch from the unborn branch), to `twin`, `worktreeAdd {existingBranch: 'main'}` from `twin` (the second site: it switched the main checkout and returned the root), `twin` again, then `other`. All 5 succeeded and started nothing, in 8 of 8 runs. Plain `git switch twin` ran the plant in all four.
- **Other switch or checkout sites:** in the git doors only `checkout HEAD -- <path|.>` (revert), which the third look found starts nothing. The rest are in `desktop-plugin-install.ts`, not the git doors.
- **Last lines:** `Test Files  2 passed (2)`, `Tests  30 passed | 11 skipped (41)`.

## Verification