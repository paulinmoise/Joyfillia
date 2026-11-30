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

(Reviewer, Sonnet 5.5, 30 November 2026. Head `e4ea87ca4d`, base `b5de1507ac3`. Linux, git 2.56.1, OpenSSH 9.2. "run" = I ran it; "read" = read, not run. Windows and the real app are not checked.)

**Verdict: pass with should-fix. Close to a block on N1.** The programs a folder can name no longer start at the Owner's level. N1 is new: the push now goes to a branch name the Agent picks. N2 is a write outside the store. N3 leaves `gh pr create` open. Nothing weakened: no test deleted or skipped (the `gitFor` tests moved to `doorSimpleGit` with the same claims), no dependency, no secret, no debug code.

**F1 to F6:** F1 closed (starts nothing). F2 closed. F3 closed (read; Windows not run). F4 closed (the scan has blind spots, N6). F5 closed. F6 partly (credentials closed; the store check misses subfolders, N2).

**Ran:** `vitest --project electron electron/git-owner electron/git-start-sites electron/git-level`: 4 files, 34 passed. Mutations, each test red without its fix: push in the folder's own `.git` (2 F1 tests fail); any scheme allowed (F2 address test fails); store check dropped, two ways (F6 test fails); default level back (start-sites test fails); subcommand check off (F5 test fails); `fullPathOutside` never refuses (3 F3 tests fail). A first F2 mutation (`file` allowed) stayed green because the host check refuses `file:///` anyway: my mutation was weak, not the test.

**Findings, worst first**
- **N1 (should fix; near block; certain; run).** `git-owner-remote.ts:215`: an upstream push sends `<commit>:<branch.<b>.merge>`, and that value is the folder's, which an Agent at Low writes. Plant: on `feature`, `git config branch.feature.merge refs/heads/main`, then the Owner's Save and share. Run (the app's command form, ssh stand-in): remote `main` moved `e494913` to `c27f5f5` (the Agent's commit). Control: plain `git push` there says "The upstream branch of your current branch does not match the name of your current branch" (push.default=simple), so this is new in slice 3, from dropping simple. The remote and the address are also the folder's (before slice 3 as well). Fix: push only when the target is exactly `refs/heads/<branch>`, else "no upstream" as for none. Better: show the address in the words.
- **N2 (should fix; certain; run). F6's open point is wider than the swap.** `git-owner-remote.ts:134-135` checks `objects` itself only. Plant: `objects/<xx>` (and `objects/pack`) as a link to another folder. Run: the app's fetch form wrote loose objects `<38 hex>` into `/tmp/rv/out3` and, with `transfer.unpackLimit=1`, `pack-<sha>.pack/.idx/.rev` into `out4p`; `store()` passed. On Windows a junction needs no privilege. The remote's bytes land in any folder the Owner can write. The names are fixed and not runnable, so it is not code execution, but it is worse than a failed fetch. An Agent-chosen https remote supplies the bytes. Fix: before the fetch refuse any link or reparse point under `objects` (lstat walk, about 10 lines). Cleaner: fetch into the scratch store with the Workspace's as `GIT_ALTERNATE_OBJECT_DIRECTORIES`, then bring the pack in at Low.
- **N3 (should fix; likely; read).** `git-review-ops.ts:133-149`: gh's own git reads the folder's `.git` at the Owner's level with only read-time checks, the F1 gap, for `gh pr create`: its `git push` (remote.*.receivepack gained after the check) and `git status` (a filter gained after the check). Run: `gh pr view` runs config reads only (git shim log); `pr create` could not run (no token). Fix: push first with `ownerPush`, then `gh pr create --head`, and cut `status`/`push` out of gh's path, or leave `pr create` to the window.
- **N4 (note; likely; read, Windows).** `objects/info/alternates` is read by the Owner-level git, and a UNC path (`\\host\share`) makes Windows try NTLM to a host the Agent chose, at Low as well. Run on Linux: an alternate whose config names programs started nothing (fetch, push; `core.alternateRefsCommand` is emptied). Fix: `store()` refuses a store with `info/alternates` that holds anything but a plain local path.
- **N5 (note; certain/run, and read).** `allowedRemote` is looser than git. `HTTPS://x` and `Ssh://x` pass the check; git: `transport 'HTTPS' not allowed` (fails closed, wrong words). Host and user with `$ ; backtick '` pass (`ssh://h$(x)/r`); OpenSSH 9.2 refuses ("hostname contains invalid characters"), older OpenSSH with `ProxyCommand ... %h/%r` read, not run. Fix: host `[A-Za-z0-9.-]`, user `[A-Za-z0-9._-]`, scheme compared as git does.
- **N6 (note; run).** `git-start-sites.test.ts:53`: four probes pass unseen (a copy of the test, files removed): `promisify(execFile)('git')`; `import { spawn as launch }`; `bin = ['g','it'].join('')` then `spawn(bin)`; a file named `*-test-support.ts` (skipped by name). A direct `execGit(..., { level: 'owner' })` from a new door is not in the scan. The control probe `spawn('git')` fails it. Fix: scan every `child_process` import, and every `level: 'owner'` outside an allow list.

**Constraint by constraint**
1. Object store (run, plain-git control where noted): `alternates` harmless (N4); `http-alternates`: harmless, read (only the dumb-http walker reads it, from the remote); promisor pack and `.promisor` file: harmless here (the scratch config names no remote, `GIT_NO_LAZY_FETCH=1`; the push over the plant started nothing, run; a lazy fetch itself read, not run); replace ref and `info/grafts`: refused (read from the scratch's own `refs`/`info`; control: grafts and replace apply in the folder); malformed commit-graph: ignored with a message; malformed multi-pack-index: git dies (denial only); crafted delta: not tried, a git bug class; symlink or junction: gets through (N2).
2. The fetch writes into the Workspace's store only (N2). Tracking refs are written at Low. The open point is not one swap: the links can be there from the start.
3. Address: `https→http` redirect refused (run, local TLS server; control with http allowed follows it). Global `url.*.insteadOf` applies (run: `https://example.org/x` went to ssh `jump.example`); the Owner's own, the Agent cannot write it. A repo-local `url.*` is refused. `ssh://-o…`, `[-oX]`, `%2do…`, a `-` path after `host:`: refused by the check or by git (run). A port or user as an option: git blocks a leading `-` (run, host); the port goes as its own argv element (read).
4. ssh: `core.sshCommand=ssh` on the command line beats the Owner's global one; `GIT_SSH_COMMAND` in the app's environment beats both. `~/.ssh/config` is the Owner's, not Low's to write. The git host stands in an empty folder. Credential helpers: the folder's are reset; the Owner's global ones see the Agent's URL, and git keys them by host, so a credential for one host does not go to another (read). But ssh offers its keys to any host, and a helper that opens a window (Git Credential Manager) may ask the Owner to sign in to an Agent-chosen host. Not new; the destination is the folder's (N1).
5. `fullPathOutside`: spellings, links and short names resolved with `realpathSync.native`, capitals folded (read). It checks only the repository, not another Workspace or a Low-writable folder: open only if the Owner's PATH holds one (unusual). `ghEnv` puts `/usr/local/bin` etc. in gh's PATH (relative to the drive root on Windows): read, not run.
6. Map and scan: push after `--` takes `<commit>:<ref>` and the address, `--no-verify` and `--receive-pack` are fixed; fetch has `--upload-pack` fixed, the refspec starts with `+refs/heads/`; `-c`, `--git-dir` are the app's. The window's branch gets only `refFromWindow`. Scan: N6.
7. Environment: `envWithoutRepo` drops `GIT_DIR`, `GIT_CONFIG`, `GIT_CONFIG_COUNT/PARAMETERS`, `GIT_OBJECT_DIRECTORY`. `HOME`, `XDG_*`, `GIT_SSH*`, `GIT_EXEC_PATH`, `PATH` come from the app's start; nothing in `electron/` sets them from the window or the folder (grep).
8. Careful lines: agree with leaving out `diff.external` (the doors pass `--no-ext-diff`), `core.sshCommand=false` (push needs ssh) and `core.quotepath` (parsed output). The six added lines are fine; the cost is unsigned commits from Review.

**Refused now, in the threat note's words:** `http:` and `git://` remotes; a folder, a drive, a UNC share or `file:` remote (shared drive); a remote name outside `[A-Za-z0-9._-]`; `HTTPS://`/`Ssh://` (git's words); a folder with its own `url.*`, `http.*`, `credential.*` (before as well). Ignored, not refused: repo-local `core.sshCommand`, `push.*`, `remote.*.push`; a Git LFS repo's pre-push upload is skipped (`--no-verify`, as hooks were empty before). Jump host through `~/.ssh/config` works.

**Not checked:** Windows (Low, junctions, UNC, 8.3 names, `gh.exe` plants), the real app, `gh pr create` past login, OpenSSH older than 9.2, Git LFS.

## Verification

30 November 2026, the orchestrator: the Report read (the worker's summary and the Report's findings). Nothing of it was run again by me.

- **Sent to 277's builder (slice 3, send-back 1):** N1 (the Owner's push lands on the ref a folder's setting names: the reviewer moved a remote's `main` with it), N2 with N4 (links inside the object store; `alternates`), N3 (`gh pr create` runs its own git on the folder's settings), N5 (the address check against git's own reading), N6 (ways to start git the scan does not see).
- **On Windows, by me, at `e4ea87ca4d9`:** `electron/git-low-windows` 5 passed; `electron/git-owner-sites electron/git-start-sites` 2 files, 7 passed. The larger git set and the real app (a stand-in `gh.exe` in a Workspace, the pre-push plant with a real push, a folder remote's words, an elevated app's new Workspace) wait for the fixes: they would be run twice otherwise.
- **To the beta's notes:** remotes that are now refused (`http:`, `git:`, a folder, a drive, a shared drive, `file:`).

