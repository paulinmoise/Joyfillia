# 287: security review of the app's git at Low, slice 3 (277)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of who may start a program at the Owner's level
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the commits of slice 3 on `origin/room/277-the-app-s-git-at-low-approach-opus-h-64hf`: `b5de1507ac3..` its head (`e4ea87ca4d` or later), less what came in by merging `main`. Slices 1 and 2 were reviewed in brief 283
- **Approach first:** no

## Goal

Review 283 found that the three sites left at the Owner's level (push, fetch, `gh`) still started what a Workspace's folder named. Slice 3 says it closed that: the Owner's push and fetch run in a bare repository of the app's own with an empty config, reading the Workspace's objects through `GIT_OBJECT_DIRECTORY`; the address is read once at Low and given as the URL; remotes are https or ssh only; `gh` and git start only by a full path outside the folder; the level is a required argument and a test fails on a new way to start git. Say whether each of 283's findings F1 to F6 is closed, and whether the new shape opened anything.

## Read first

- `docs/process/briefs/283-review-of-the-apps-git-at-low.md`, its Report whole
- `docs/process/briefs/277-the-apps-git-at-low.md`: the Approach, "Slice 3" in the Report
- The diff: `apps/desktop/electron/git-owner-remote.ts` (new), `no-console-git.ts` (`fullPathOutside`, `programInFolder`, `execFolderGit`, `OWNER_LEVEL_SITES`, the host script), `git-review-ops.ts` (`runGh`, `pushCarefully`, `fetchTrackingRef`), `git-worktree-ops.ts`, `git-careful.ts`, and the tests `git-owner-push.test.ts`, `git-owner-sites.test.ts`, `git-start-sites.test.ts`, `git-remote-test-support.ts`

## In scope

Reading and running (Linux; plain git as the control). Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests, the workflow or other documents.

## Constraints

Look for, by name:

1. **The objects are the folder's.** The Owner-level git reads objects an Agent can write (`GIT_OBJECT_DIRECTORY`). What in an object store, or beside it, can make a push or a fetch start a program, open another place or write outside: `objects/info/alternates` and `http-alternates` (a path or a URL of the Agent's choosing), a promisor remote and lazy fetch, `objects/pack/*.promisor`, a replace ref, grafts, a commit-graph or multi-pack-index that is malformed, a pack with a crafted delta, a symlink or junction inside `objects`. For each: "refused", "harmless here, because" or "gets through", shown with a plant where you can.
2. **What the fetch writes.** A fetch at the Owner's level writes into the Workspace's object store (or where?). Can a name in the remote's answer, a ref, a tag, a pack's index or the store's own links make it write outside the store? The Report names one open point (a folder swapped between the check and the write): how wide is it, and is the outcome ever worse than a failed fetch?
3. **The address.** Read once at Low, checked by `allowedRemote`, given as the URL. Can what is checked differ from what git dials: `url.*.insteadOf` and `pushInsteadOf` in the Owner's global settings (the bare repository's config is empty, but global and system settings are still read: is that right, and what of them can an Agent influence), a scp-form address that git reads as a local path or as an option, capitals and whitespace, `ssh://` with a host that starts with `-`, a port or a user that carries an option, percent-encoding, a redirect from https to another transport (`http.followRedirects`), a submodule URL?
4. **ssh and credentials at the Owner's level.** `core.sshCommand`, `GIT_SSH`, `GIT_SSH_COMMAND`, `ssh` found on PATH (which PATH, can the folder be in it), the Owner's `~/.ssh/config` (not the Agent's to write: say so if true). Credential helpers "read at the Owner's level from the empty folder": can the folder still add or reorder a helper, and does a helper see a URL of the Agent's choosing (a credential for one host sent to another)?
5. **`gh` and full paths.** `fullPathOutside` and `programInFolder`: spellings (short names, capitals, `\\?\`, a junction from outside into the folder, a path on PATH that is a link into a Workspace, another Workspace's folder, a folder the Agent can write that is no Workspace, such as its own Low home or TEMP). "Outside" means outside this repository, not outside every place an Agent can write: what does that leave open in practice on Windows, where PATH is the Owner's?
6. **The map and the scan.** `OWNER_LEVEL_SITES` and `execFolderGit`: can a site's allowed subcommand be given options that turn it into something else (`push --exec`, `--receive-pack`, `-c`, `--upload-pack`, `-o`, a refspec that starts with `-`, `fetch --upload-pack`, `--config-env`)? Does everything after the subcommand come from the app, never from the folder or the window? `git-start-sites.test.ts`: write three ways to start git or `gh` it does not see.
7. **Environment.** What the Owner-level git inherits: `GIT_*` variables from the app's own environment, `GIT_CONFIG_*`, `HOME`, `XDG_CONFIG_HOME`, `GIT_EXEC_PATH`, `GIT_TEMPLATE_DIR`, `PATH`. Is anything of it settable from the window or the folder?
8. **F4, F5, F6 and the careful lines:** as 283 asked. Is each closed; does each new test fail without its fix (try five); was any test weakened, skipped or deleted; a dependency, a secret, debug code. The lines not taken from the add-on's list (`diff.external`, `core.sshCommand`, `core.quotepath`): agree or not, with the reason.

## Threat note (tier 3 only)

Wrong one way, Save and share stops working for an ordinary repository (a remote on a local server over `http:`, a folder remote on a shared drive, ssh through a jump host): say which ordinary set-ups are now refused. Wrong the other way, an Agent at Low writes into a folder and the Owner's next push runs its program at the Owner's level, or sends the Owner's sign-in to a server the Agent chose.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 45 lines at most: a verdict (pass, pass with should-fix, or block); F1 to F6 each "closed", "partly" or "open"; each new finding with file and line, the plant and the control's output (or "read, not run"), how sure, and the smallest fix; the ordinary set-ups that are refused; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

## Verification
