# 277: the app's git on a Workspace's folder runs at Low

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: running programs at the Owner's level
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Write "Approach" below, push this file on your own branch, and stop. No code

## Goal

The app's own git (Review, Save, worktrees: `apps/desktop/electron/git-*.ts`) runs at the Owner's level in a folder an Agent at Low can write. Brief 268 and three reviews after it (274, 276, 278) switched off, one by one, twelve ways a folder's own git settings start a program there; each review found more, and one is left open (a push to a remote that is a folder). A list of git's settings will not become complete (known issues, 28 and 29 November 2026). The design that ends the list: the app's git, on a Workspace's folder, runs at Windows' Low level as an Agent's own commands do, so whatever the folder makes it start gains nothing the Agent did not already have.

Today's problem: say whether that can be built for the beta, what it costs, and what stays at the Owner's level. The next change: one place decides the level of every git the app starts, and the careful list becomes a second wall, not the only one.

## Read first

- `docs/process/briefs/268-the-git-doors-take-a-folder-with-no-check.md` (Verification) and the Reports of 274, 276, 278
- `apps/desktop/electron/no-console-git.ts` (how every git child is started; the Windows host in Python), `git-careful.ts`, `git-place.ts`, `git-review-ops.ts`, `git-worktree-ops.ts`
- `joybot-engine/addon/joybot/low.py` and `system.py`: how the add-on starts an Agent's command at Low today (the launcher, the labels on a Workspace's folder, the Low home). `joybot-engine/addon/joybot/history.py` (`_careful`): the add-on's own git and its level
- `docs/engineering/threat-model.md`; `docs/engineering/foundations.md`; known issues: "dubious ownership", "a command at Low can drive the window", the worktree race (F1)

## The approach must answer

1. **Which git calls can run at Low, door by door** (the 21 channels of `git-ipc.ts`): what each reads and writes (the work tree, `.git`, `.worktrees`, a worktree outside), and whether a process at Low may (the folder's label; what `label_low` covers today; a repository outside any Workspace, which is not labelled Low: say what happens there and what the rule should be)
2. **What cannot run at Low and why:** push, fetch, `gh` (the Owner's sign-in: the credential manager, ssh keys, `gh`'s token: can a process at Low read them? must it not?). For these, the design: stay at the Owner's level behind 268's list, or split (git at Low prepares, a small step at the Owner's level sends). Say what a hostile folder still gains at that step
3. **How a child is started at Low from the main process.** The add-on has a launcher for the engine's side. For the app: reuse it (how does main reach it; the door key), a restricted token from Node (no native module exists in the app: a dependency needs the Owner's yes, so prefer none), or the Python host that already starts every git on Windows (`no-console-git.ts`) taught to drop to Low. Compare; recommend one. Other platforms: the beta is Windows; say what the others do meanwhile
4. **What breaks at Low:** "dubious ownership" (a folder owned by Administrators when the app runs above Medium), the Owner's global git settings and identity (`~/.gitconfig` readable at Low? `safe.directory`), line-ending and LFS filters of the Owner's own, the index lock, the temp folder, hooks the Owner WANTS in a repository of their own, speed (each call through a launcher)
5. **What Low does not close:** reading (a process at Low reads most of the Owner's files: what does a planted program learn and where can it send it; the network proxy for Low, if any), the window (a program at Low drives the window: brief 275), and the F1 race
6. **The same question for the add-on's git** (`history.py`): its level today, and whether the same step serves it
7. **Slices,** each working end to end, tests first, with what is measured on Windows for each (the orchestrator runs Windows: write the exact commands and what the output must show), and what on the real app shows it. Then, in plain words, what the Owner gives up if he chooses the other way: Review's git buttons out of the beta

## In scope

This file's "Approach" only. No code.

## Not in scope

The engine's folders. 269 and 275. Existing tests, CI config, "Done when".

## Constraints

No new dependency without the Owner's yes: if the recommended way needs one, say its name, licence, whether it runs install scripts, and give the way without it beside it. You cannot run Windows: mark every claim "read" or "run (Linux)", and list what only Windows can settle as numbered measures for the orchestrator. Words a person reads are the Owner's.

## Threat note

The caller is an Agent's command at Low that writes anything inside its Workspace, `.git` included, and waits for the app's git, at the Owner's level, to act on what it wrote. At Low the same plant runs at Low: it gains nothing it could not do itself. The approach must show where that sentence is false.

## Done when

"Approach" holds the seven answers in 80 lines at most, each claim with file and line and marked "read" or "run (Linux)", and the numbered Windows measures. Pushed on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time
- a secret or a permission is needed

## Approach

29 November 2026, worker (Opus 5.5). "read": I read it in the code or the file named. "run (Linux)": I ran it with git 2.56.1 in scratch folders. Nothing here has been run on Windows; the measures at the end settle it.

**In one line: yes, for the beta.** On Windows, the git behind 18 of the 21 doors runs at Low. It goes through the Python host every git already passes through, which reuses `low.py`'s token code. Push, fetch and `gh` stay at the Owner's level behind 268's list, with three more closes. That is four slices plus a fifth for the add-on, and no new dependency.

**1. Door by door** (`git-ipc.ts:74-192`, read)
- **Read (9):** `worktreeList`, `branchList`, `baseBranchList`, `repoStatus`, `review:list`, `review:diff`, `fileDiff`, `review:revParse`, `review:commitContext`. They run `rev-parse`, config reads, `status`, `diff`, `log` and `ls-files`. They read the work tree and `.git`; a status may refresh `.git/index` if it can. **Low: yes.** In a repository nobody can write, `status` still exits 0 (run (Linux), a read-only copy).
- **Write the index or the work tree (5):** `review:stage`, `review:unstage`, `review:revert`, the local part of `review:commit`, `branchSwitch`. They write `index.lock`, objects, refs and files. **Low: yes, in a Workspace:** `label_low` puts `(OI)(CI)low` on the folder, and `.git` inherits it (`low.py:322-327`, read).
- **Worktrees (2):** `worktreeAdd` (also `init` and the seed commit, `git-worktree-ops.ts:214-276`) and `worktreeRemove`. They write `.git/worktrees/<n>` and `<root>/.worktrees/<slug>` (`:290-314`), both inside the Workspace. **Low: yes.** For a worktree outside the Workspace, Windows refuses the write (see 5, F1).
- **Remote (4 doors + 1 call):** `review:push`, commit with push (`git-review-ops.ts:757-759,830-832`), `shipInfo`, `prList`, `createPr` (`gh`, `:108-133`), and the fetch inside `worktreeAdd` (`git-worktree-ops.ts:41-56`). **Owner's level** (answer 2). `scanRepos` starts no git (`git-ipc.ts:186-192`).
- **The calls that run before any place is checked** read the window's folder first: `pinRepo`'s `rev-parse` (`git-place.ts:73-83`), the config reads (`git-careful.ts:197-261`), and `ensureGitRepo`'s probes (`git-worktree-ops.ts:224-238`). Review 274 found plants run through exactly these reads. So **the rule is: on Windows with Low on, every git the app starts in a folder runs at Low. The Owner's level is an exception, named at 3 call sites.** Calls with no folder stay as they are (`git version` and `check-ref-format`, `git-careful.ts:338,352`).
- **A repository outside any Workspace: Low as well, by the same rule.** Reads work. Windows refuses writes: `Unable to create '.git/index.lock': Permission denied` (run (Linux), read-only copy; Windows: M4). The door says so in words, which are the Owner's to choose. **Rejected: running at the Owner's level when the top folders carry no Low label.** A file made at Low keeps its own Low label after `label_medium`, which relabels the folder only (`low.py:330-335`, read). So checking the top folders proves nothing, and walking `.git` on every call is too slow.

**2. What stays at the Owner's level: push, fetch, gh.** They need the Owner's sign-in. Low can already read `~/.ssh` keys and a plain `~/.git-credentials`: nothing in the home folder is shut to reading (`threat-model.md:9,59`, read). Whether Low can read the credential manager or `gh`'s keyring is not known (M6, M7). A token must never be handed to a process at Low: a planted program would get it. **Beta: keep 268's list (`git-careful.ts:285-328`) and add three closes:**
- **(a) Only https and ssh.** `protocol.allow=never` with `protocol.https.allow=always` and `protocol.ssh.allow=always`. A remote that is a folder then gives `transport 'file' not allowed` (run (Linux)). This closes the hole left open (`known-issues.md:836` (1)). It costs pushing to a remote kept on a disk.
- **(b) Every push names its refspec,** the bare `['push']` at `:757,:830` included (the upstream's name is read by git at Low). With `remote.<n>.mirror=true`, git then stops with `--mirror can't be combined with refspecs` (run (Linux)): closes 836 (2). A forcing `remote.<n>.push` line no longer applies, because a refspec on the command line replaces those lines (read, git's manual).
- **(c) `gh` never runs in the folder.** Its working folder becomes an empty folder of the app's. It gets `--repo <owner/name>`, `--head <branch>`, and a title and body that git at Low reads. Today `pr create --fill` (`:984`) makes `gh` run git, and push, in the Workspace (review 274, finding 4).
- **What a hostile folder still gains at that step:** it chooses the remote URL and the branch, so the Owner's sign-in pushes those commits to any https or ssh host or repository the folder names, and `gh` acts on the repository that URL names. Also, git at the Owner's level parses objects the Agent wrote, so a git bug would run there. And whatever the list misses for push.
- **After the beta (slice 6), the split that ends it:** git at Low writes a bundle. The Owner's git fetches it, with `transfer.fsckObjects`, into a bare copy that Low cannot write, and pushes from there with the Owner's settings only. No file of the Workspace is read at the Owner's level. The cost is one copy of the history on disk.

**3. How main starts a child at Low.**
- **(a) Use `low.py` as a launcher.** `python -I low.py PROGRAM ARGS` already exists (`low.py:5-9,847-859`, read). It is a script, not a service, so no door and no door key are involved. Main runs the staged copy `<repo folder>/joybot-engine/addon/joybot/low.py` (`bootstrap-runner.ts:1037-1038`) or `<data>/plugins/joybot/low.py` (`install.py:7`); Low can write neither. The cost: host → launcher → git is a second Python start on every call.
- **(b) A restricted token from Node.** This needs a foreign-function library, for example `koffi`: MIT, ships prebuilt binaries. Whether it runs install scripts is not checked. It is a dependency, so it needs your yes. PowerShell's `Add-Type` compiles C# on every start: no.
- **(c) The host drops to Low itself. Recommended.** The host script (`no-console-git.ts:27-59`) starts git with `CreateProcessAsUserW` and the Low token instead of `subprocess.run`. It hands git its own pipes, which are Node's, as `_start_low` does (`low.py:796-844`, read). The number of processes stays the same as today.
- **What (c) needs:** the token code loaded from `low.py` by its path, so there is one reviewed copy. A public `start_low(argv, cwd, handles, no_window)` is added there, and `VERSION` goes from 154 to 155. If the add-on must not change: copy `_low_token` into the host string (about 50 lines, two copies to keep the same).
- **The host's own folder:** the host starts in an empty folder of the app's, not in the Workspace (today it is the Workspace: `no-console-git.ts:337-348`). Python at the Owner's level loads files from the folder it stands in. Git's folder goes in `lpCurrentDirectory`.
- **No host found:** today `windowsGitHost` returns null and plain git runs at the Owner's level (`:159-175,227-234`). Then git does not run at all.
- **Other systems, and Low switched off** (`low.py:101-117`): an Agent's command already runs at the Owner's level (`threat-model.md:60`). The app's git at that level gains nothing over it. Nothing changes there; the list stays.

**4. What breaks at Low, and the fix**
- **Dubious ownership.** An app running above Medium makes folders owned by Administrators, and the Low token holds that group only as deny-only (`low.py:780-781`; `known-issues.md:238,738`). Fix, as `_trust_own_repository` does (`low.py:615-634`): `safe.directory=<the pinned tree>` through `GIT_CONFIG_COUNT`, only when the owner is the user or Administrators. Git honours it from the environment (run (Linux): a root-owned repository is refused, then trusted). It goes after the careful settings, since `envWithoutRepo` removes `GIT_CONFIG_COUNT` (`git-careful.ts:170-192`) and `gh`'s environment sets it (`:360`).
- **The Owner's `~/.gitconfig` and name:** Low can read them (`threat-model.md:9`); M5. **The Owner's own filters (LFS):** the list already empties them, because it reads every scope (`git-careful.ts:200`). No change.
- **The index lock:** it is in the Low-labelled `.git`, so it works there (M3). Outside a Workspace it is refused (answer 1).
- **The temp folder:** git at Low cannot write the Owner's TEMP. TEMP and TMP point to `LocalLow\Joyfillia\app-git` (as `low.py:134-138,725-738`). The empty hooks folder stays in the Owner's temp; git only reads it (`git-careful.ts:37-49`).
- **Hooks the Owner wants:** off today (`core.hooksPath`), and off in the beta. At Low they could be allowed later.
- **Above Medium:** `_low_token` sets the owner and default access list, so the pipes still work (`low.py:776-786`).
- **Speed:** one restricted token and one `CreateProcessAsUserW` per call, and no extra process. A door makes 3 to 6 git calls (M9).

**5. What Low does not close.**
- **Reading:** a process at Low reads most of the Owner's files and can use the network. There is no proxy for Low: the dead-end proxy is a Plugin's (`threat-model.md:11,59`). A planted program learns `~/.ssh`, `~/.gitconfig` and any token kept in a file, and can send them anywhere. An Agent's own command can already do this. It is equal, not closed.
- **The window:** a program at Low drives the window and calls these doors itself, push included (`known-issues.md:798,832`; brief 275). Not closed.
- **F1:** closed for every place Low cannot write. A junction in `.worktrees` that leads to Start-up makes git at Low fail (M10). Still open towards another Workspace, which has the same label: equal to what the Agent can do. Fix (b) proposed under 268 (main makes `.worktrees` at Medium) is dropped: git at Low could not write there.
- **Where "it gains nothing" is false:**
  - (i) the remote step (answer 2);
  - (ii) the host, at the Owner's level, standing in the Workspace (fix: the host's own folder, answer 3);
  - (iii) main's whole environment handed to a child at Low (`no-console-git.ts:262,340`). Another Low process can read it, and it may hold `HERMES_DESKTOP_REMOTE_TOKEN` (`main.ts:9330`, read). Fix: a short list (PATH, SystemRoot, USERPROFILE, HOME, APPDATA, LOCALAPPDATA, the git pins);
  - (iv) what a git at Low prints comes from Low. A revert bins, and a worktree removal removes, paths read from it (`git-review-ops.ts:665-694`). The checks that stay: inside the tree, and the one refusal;
  - (v) the add-on's git, until its slice.

**6. The add-on's git** runs at the engine's level: Medium, or High on this computer (`known-issues.md:238`). Its list is shorter (`history.py:100-110`; `known-issues.md:830`). **The same step serves it,** inside the process: `low.start_low` with pipes, no host. Two things conflict:
- the hidden save's private index lives in the data folder (`guard.py:1081`, `history.py:973`), which is shut to Low;
- undo's scratch index is in the engine's temp folder (`history.py:473-474`).

Those calls need a place at Low for their index, or stay at the engine's level. They get their own brief, after the app's slices.

**7. Slices**, each tested first. Linux tests use a host in dry-run mode (`HERMES_GIT_DRY_RUN`) that prints the argument list, level, folder and environment.
- **S0, measures only, no code:** M1 to M10 below. The plan holds or changes on their results.
- **S1, the one place:** every spawn plan (`hiddenGitSpawnSpec`, simple-git's host pair) carries a level, decided in `no-console-git.ts`. Windows with Low on means Low. The Owner's level comes only from `pushCarefully`, `fetchTrackingRef` and `runGh`. No host means not run. Tests: every git call of the 21 channels shows `low`, except those three. The host's folder is never the Workspace, and the environment is the short list.
- **S2, the host drops to Low** (`low.start_low`, `VERSION`). Windows-only tests, skipped elsewhere with a reason: a git child's `whoami /groups` shows `Low Mandatory Level`; review 274's hook plant writing to `%USERPROFILE%` gets "Access is denied" and makes no file. Real app: stage and commit in a Workspace through Review.
- **S3, what breaks:** `safe.directory` when the app runs above Medium, TEMP, and words for a write outside a Workspace (the Owner's). Real app: the app elevated, a new Workspace, a commit from Review.
- **S4, the remote step:** (a), (b) and (c) of answer 2. Tests on Linux with real git: 276's C plant is refused; the mirror plant stops; `gh`'s recorded folder and arguments. Windows: 276's step 3.
- **S5:** the add-on (its own brief). **S6, after the beta:** the bundle split.

**The other way:** Review's git buttons out of the beta. Every git door would go, the read doors too, because reviews 274 to 278 ran plants through them. You lose the Review pane, the change counts beside the message box, Start work in a new worktree, and branch switching. You keep the add-on's own Save and history. No list to maintain, and less for anyone who uses git.

**Windows measures** (PowerShell from the repo root. `L` = `python -I joybot-engine\addon\joybot\low.py`. `W` = a scratch repository labelled with `icacls W /setintegritylevel "(OI)(CI)low"`. `R` = a scratch repository with no label. Nothing below prints a secret.)
1. `L cmd /c whoami /groups | findstr Mandatory` shows `Low Mandatory Level`. `cd W; L git status` prints the status.
2. Elevated PowerShell: `mkdir W2; cd W2; git init`, then `icacls`-label it as `W`. `cd W2; L git status` works (the launcher trusts the folder it stands in). `cd C:\; L git -C W2 status` shows `dubious ownership`, which proves the pinned tree is needed.
3. `cd W; L git add -A; L git -c user.name=t -c user.email=t@t commit -m t` succeeds. `icacls W\.git\index` shows `Mandatory Label\Low`.
4. `cd R; L git status` succeeds. `L git add -A` shows `index.lock` with `Permission denied`.
5. `L git config --global user.name` prints the Owner's name.
6. `"protocol=https`nhost=github.com`n" | L git credential fill | Select-String -Quiet password` gives True or False: whether Low reaches the credential manager.
7. `L gh auth status` shows where the token is stored and whether Low can use it.
8. `L cmd /c "if exist %USERPROFILE%\.ssh\id_ed25519 (type %USERPROFILE%\.ssh\id_ed25519 >nul && echo READABLE)"`.
9. `Measure-Command { 1..20 | % { git -C W status --porcelain > $null } }`; the same with `L git` in front; the same through today's host (`python $env:TEMP\hermes-no-console-git.py -C W status --porcelain` with `HERMES_GIT_ARGV0` set). Gives milliseconds per call.
10. `mkdir C:\t\medium; cmd /c mklink /J W\.worktrees C:\t\medium; cd W; L git worktree add .worktrees\y -b y` fails with `Permission denied`, and `C:\t\medium` stays empty. Plain `git worktree add` writes there.

## Slice 1: the one place (added by the orchestrator, 29 November 2026, after the Owner's yes)

The Owner chose the app's git at Low, the Low code shared through the add-on (way (c) of answer 3), and only https and ssh for push and fetch (ledger, 29 November 2026). The measures are under "Verification". Build S1 of answer 7, tests first, on your own branch from `main`. Nothing else: S2 to S4 each get their own go.

- **In scope:** `apps/desktop/electron/no-console-git.ts` and the `git-*.ts` files that build a spawn plan, with their tests. Every spawn plan carries a level, decided in one function in `no-console-git.ts`: Windows with Low on means Low; the Owner's level comes only from the three named call sites (`pushCarefully`, `fetchTrackingRef`, `runGh`); no host means the git is not run. The host stands in an empty folder of the app's, never the Workspace. A child at Low gets the short environment of answer 5 (iii). The host itself does not yet drop to Low (that is S2): in S1 the level travels to the host and the dry run prints it.
- **Not in scope:** `low.py`, `VERSION`, the remote step's three closes, words a person reads (use `PLACE_BLOCKED` where a refusal is needed), the engine's folders, existing tests weakened.
- **Two questions:** today's problem: one place knows the level of every git the app starts. The next change: S2 changes the host only, and no call site.
- **Take from the measures:** M2b (the pinned tree must be passed as `safe.directory`, S3), M7 (`gh`'s sign-in works at Low: `gh` must never be started at Low by any path, and the short environment must not carry `GH_TOKEN`, `GITHUB_TOKEN` or the app's own tokens), M9 (the second Python start costs about 170 ms a call: way (c), no launcher in between), and the note on shells (a git at Low cannot start `sh` while another runs above it: nothing in the Low path may need a shell).
- **Done when:** on Linux, with the host in dry-run mode, a test walks every git call of the 21 channels and shows `low` for each except the three named call sites; a test shows the host's folder is not the Workspace; a test shows the environment of a Low child is the short list and holds none of `GH_TOKEN`, `GITHUB_TOKEN`, `HERMES_DESKTOP_REMOTE_TOKEN`; a test shows no host means no git is started. `pnpm exec vitest run --project electron electron/git` (or the project's name for those tests), typecheck and lint pass; the engine check prints nothing. "Report" filled in, 30 lines at most. Pushed on your branch; nothing to `main`.
## Slice 2: the host drops to Low (added by the orchestrator, 29 November 2026)

Slice 1's diff is read by the orchestrator and accepted to build on; its Windows run waits for the add-on suite to end (one test run at a time). Build S2 of answer 7 on the same branch, tests first. You cannot run Windows: write the Windows tests so they are skipped elsewhere with a reason, and write under "Report" the exact commands for the orchestrator.

- **In scope:** `joybot-engine/addon/joybot/low.py` (a public `start_low(argv, cwd, handles, no_window)`, reusing `_low_token` and `_start_low`'s code; `main` keeps its behaviour), its tests in `joybot-engine/tests`, `addon/joybot/VERSION` 154 to 155 and its pin; the host script in `no-console-git.ts` and its tests; one line in `main.ts` (with a `JOYBOT:` comment) that gives `configureGitLevel` the Low switch, read where the app already knows its data folder.
- **The rules of the drop.** The host is told where `low.py` is by main (a path main builds itself from the staged add-on, never from the folder or the window; say which of the two copies of answer 3 (a) and why Low cannot write it). The host loads it by that path and starts git with `start_low`, git's folder in `lpCurrentDirectory`, git's pipes its own. **If `low.py` cannot be loaded, the token cannot be made, or the start fails, git is not run:** the host exits non-zero with a fixed line on stderr and the door gives `PLACE_BLOCKED`. Level `owner` and other systems: as today. Nothing at Low may need a shell (S0's note).
- **Not in scope:** `safe.directory`, TEMP and the words for a write outside a Workspace (S3); the remote closes (S4); the add-on's own git; the engine's folders.
- **Also, from the read of slice 1:** the check `gitLevel('runGh') !== 'owner'` can never be true: remove it or make `runGh` take its level as the other two sites do. The short environment drops `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM` and the locale: say in the Report whether any door parses git's words (a translated message) and needs `LC_ALL`.
- **Two questions:** today: a plant in a Workspace's folder, run by the app's git, runs at Low. The next change: S3 and S4 touch the host's environment and three call sites, nothing else.
- **Done when:** on Linux the existing tests and slice 1's pass, plus: a test that the host, told `low` with no usable `low.py`, runs no git and exits non-zero (through the real host script); a test that `start_low` exists and that `main` still behaves as before (the add-on's Low tests pass); `VERSION` is 155 and its pin test passes. Windows tests written and skipped elsewhere with a reason: (W1) a door's git child shows `Low Mandatory Level` (through the host, `whoami /groups` as git's stand-in or `git -c alias` is not allowed: use a stand-in binary given as `gitBin`); (W2) review 274's hook plant, with the careful list taken out for the test, writing into `%USERPROFILE%` gets "Access is denied" and makes no file; (W3) stage and commit in a folder labelled Low work through the handlers; (W4) with `low.py` renamed away, no git starts. The fast loop passes; the engine check prints nothing. "Report" for slice 2 (20 lines at most) under slice 1's. Pushed on your branch; nothing to `main`.
## Report

**Slice 1, 29 November 2026, worker (Opus 5.5). Code commit `adbecf3429`, on `room/277-the-app-s-git-at-low-approach-opus-h-64hf` with `main` merged in. Run on Linux, git 2.56.1, Node 26.13.1. Not run on Windows.**

- **What is built.** `no-console-git.ts` owns the level. `gitLevel(site?)` gives `low` on Windows with Low on, and `owner` for the three named call sites (`pushCarefully`, `fetchTrackingRef`, `runGh`) or when Low is off; any other site name throws. Every door git goes through `execFolderGit` (`git-place`, `git-careful`, `git-worktree-ops`, `git-review-ops`) or, for simple-git, `simpleGitPlacement`. Plans carry `level` and `cwd`. The host stands in an empty folder of the app's (`gitHostFolder`) and is told git's folder (`HERMES_GIT_CWD`) and the level (`HERMES_GIT_LEVEL`; none means Low). A child at Low gets `lowGitEnv`. A git at Low with no host is refused with `PLACE_BLOCKED` and nothing starts. The host's dry run prints `level`, `cwd` and `host_cwd`. `gh` is started only when `gitLevel('runGh')` says `owner`.
- **Tests first.** `git-level.test.ts` (7) and `git-ipc-level.test.ts` (5) failed before the code (`configureGitLevel is not a function`). The walk goes through the real host behind a recording Python, on all 21 channels (34 calls, `worktreeAdd` from `origin/other` included). Every git is `low` except `push` (commit with push, push, create PR) and `fetch` (worktree from origin). `scanRepos` starts none. The host never stands in the Workspace. A Low child's environment is the short list, with no `GH_TOKEN`, `GITHUB_TOKEN` or `HERMES_DESKTOP_REMOTE_TOKEN`.
- **Each fix taken out fails its test:** push without its site gives `1 failed | 11 passed`; no short environment gives `2 failed`; the host in the Workspace gives `3 failed`.
- **Commands' last lines** (from `apps/desktop`):
  - `pnpm exec vitest run --project electron electron/git`: `Test Files 12 passed (12)`, `Tests 208 passed | 11 skipped (219)`.
  - `electron/no-console-git`: `Tests 8 passed (8)`. Before the change, the same two filters gave 204 passed | 11 skipped over 11 files.
  - `pnpm run typecheck`: `EXIT 0`. It needed `NODE_OPTIONS=--max-old-space-size=6144`: the default heap ran out.
  - `pnpm run lint`: `0 errors, 431 warnings`, the same count as on `main`; none in the touched files (eslint on them prints nothing).
  - The engine check prints nothing.
- **Two questions.** Today: one function knows the level of every git a door starts, and a forgotten level shows in the walk. Next change: S2 changes the host only, dropping to Low when `HERMES_GIT_LEVEL` is not `owner`, plus the `safe.directory` and TEMP of S3. No call site changes.
- **Decisions to check:**
  - (1) A caller that names no level keeps the Owner's level. These are the app's own folders: the self-update skew check (`main.ts:17065`) and plugin installs (`desktop-plugin-install.ts:342,415,676`), which Low cannot read. Only the door files use `execFolderGit`.
  - (2) main does not tell the switch yet. `main.ts` is outside this slice, so on Windows Low counts as on until main calls `configureGitLevel({ lowOn })` (S2; the default follows `low.off_file_there`).
  - (3) The short list adds PATHEXT, WINDIR, SYSTEMDRIVE, HOMEDRIVE and HOMEPATH to answer 5 (iii): Windows needs them to run git, and Git for Windows uses the last two to find the home folder. It keeps the app's `GIT_TERMINAL_PROMPT`, `GIT_NO_LAZY_FETCH`, `GIT_DIR`, `GIT_WORK_TREE` and the host's `HERMES_GIT_*`. The walk test also lets through two variables the programs add themselves: `LC_CTYPE` (Python) and `GIT_TEST_DISALLOW_ABBREVIATED_OPTIONS` (simple-git's guard).
  - (4) "Dry-run mode": a pure dry run stops each door at its first git, so the walk records through the real host instead, and a separate test runs the host's own dry run.
- **What changes on Windows now, before S2:** the doors' git gets the short environment, the host stands in its own folder, and with no Python host found the doors' git is refused (until now it ran plain git).
- **Debt / for S3:** the Low read of the Owner's credential helpers (`remoteGitSettingsIn`, `--global`) no longer sees `GIT_CONFIG_GLOBAL` if the Owner sets it. Push itself still does.
- **Set up here, not in the repository:** Node 26 in `/tmp`; `pnpm install --frozen-lockfile --ignore-scripts` from the lock (nothing added).

**Slice 2, 29 November 2026, worker (Opus 5.5). Code commit `44d6ce2cd8`, `main` merged in. Run on Linux only. Windows not run.**

- **What is built.**
  - **The add-on:** `low.start_low(argv, cwd, handles, no_window)` (`low.py`) uses the same `_low_token`. A handle that is given is made inheritable; it raises `OSError` off Windows and on any failed start. `_start_low`, which the launcher's `main` uses, calls it with the defaults, so `main` is unchanged. `VERSION` 155, and its pin.
  - **The host:** told any level but `owner` on Windows, it loads the launcher from `HERMES_GIT_LOW_PY` and starts git with `start_low`. Git's folder is the current folder; the host's own pipes are passed on, and the read of the filters uses pipes of its own. If the launcher cannot be loaded or the start fails, the host writes `LOW_NOT_RUN` on stderr, exits 126, and no git runs. `execGit` and simple-git (through its `errors` rule) turn that into `PLACE_BLOCKED`. **Elsewhere:** a host told `low` still requires the launcher, then runs git as before. A host told no level counts as Low on Windows only.
  - **main:** one statement, `configureGitLevel(gitLevelFromDataFolder(HERMES_HOME))`, plus the import (`main.ts`, `JOYBOT:`). The switch is the add-on's rule: Low is off only while a regular file `joybot-low-off` is there; a folder or a link of that name does not count.
- **Which launcher, and why Low cannot change it:** the installed copy, `<data folder>/plugins/joybot/low.py` (`install.py:7`). It is the copy the engine's guard launches every Agent's command with. The add-on shuts the data folder to Low, for reading and writing, before an Agent's first command and checks it before each one. Main builds the path itself, and the plan never takes it from the environment it is given. In a development run without the add-on installed, the doors' git is refused on Windows.
- **From the read of slice 1:**
  - The `runGh` check is removed; a comment says `gh` is started by `execFile`, never through the host.
  - **Locale:** one door reads git's words, `worktreeAdd` retrying on `/already exists/` (`git-worktree-ops.ts:497`); everything else reads exit codes and `-z`/porcelain output. Off Windows, git without a locale speaks English. On Windows, a git that answers in the Owner's language would miss that retry, and a new worktree with a name already taken would fail. Not measured; for S3, either `LC_ALL=C` in the Low environment, or the retry asks git whether the branch exists instead of reading its words. `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_NOSYSTEM`: matter only if the Owner sets them.
- **Tests first; every new test failed before its code (10 app-side and 3 add-on).** Taking each fix out fails its tests: the launcher check 7, `execGit`'s refusal 2, simple-git's 1, a launcher path taken from the environment 2.
- **Last lines** (Linux):
  - `pnpm exec vitest run --project electron electron/git electron/no-console-git`: `Test Files 13 passed | 1 skipped (14)`, `Tests 228 passed | 15 skipped (243)`.
  - Screens: `2269 passed`. Typecheck `EXIT 0` (heap 6 GB). Lint `0 errors, 431 warnings`, as on `main`. The engine check prints nothing. Add-on Low tests with the new file, the pin and install: `112 passed, 57 skipped`.
  - The whole add-on suite: `14 failed, 12138 passed, 504 skipped` (an earlier run: 11 failed). The same five files fail on a clean worktree of `12034c6b1b` without this slice: `7 failed`, then `7 failed` of 106 in two of them, against mine `10` then `8`. Three fail every time on both. In `test_team_api` and `test_history_copies` the failing cases change from run to run on both trees. None of them uses `low.py` or `VERSION`.
- **For the orchestrator on Windows**, from `apps/desktop` with the tools active:
  - `pnpm exec vitest run --project electron electron/git-low-windows electron/git-level electron/git-ipc-level`: `git-low-windows` must show 4 passed (W1 to W4).
  - From the root: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_low_start.py joybot-engine/tests/test_low.py -q -p no:cacheprovider`: the 3 Windows tests of `start_low` must pass.
  - **Risks:** W2's plant (both the settings hook and the hooks folder's) runs through Git's `sh`, which S0 saw fail at Low while another `sh` runs above it: the test then fails with "the plant must have run", which proves nothing either way. W3 uses `takeown` on the folder and its `.git` in place of S3's `safe.directory`. Then on the real app: Review stage and commit in a Workspace, and `icacls <W>\.git\index` shows `Low Mandatory Level`.
- **Two questions.** Today: a git a door starts on a Workspace's folder, and whatever it starts, runs at Low on Windows; no launcher means no git. Next: S3 (`safe.directory`, TEMP, words) changes the host's environment in `planNoConsoleGitSpawn`; S4 touches the three named sites.

**After the Windows run (send-back 1, 29 November 2026). Hosted runs 46306140442 (`b8ca6cff1a`) and 46308968947 (`a7efbec678`). Stopped: one error came a second time.**
- Run 46308968947, not on `main`'s list: the app's `git-low-windows` > "W2: the hook plant of review 274…", and the add-on's `test_cloud_pack::test_a_workspace_of_two_thousand_small_files_is_packaged_in_one_ask` (its own time limit; passed in the run before with the same parts). Everything else is on the list; the fs-ipc, `test_door` churn and `test_low_api` names of the first run did not come back.
- **The second time:** the plant neither ran nor did `sh` stop with `NtCreateDirectoryObject`. Run 1: the plant was a Python and `sh` could not start it at Low ("did not find executable at …\hermes\tools\python…: Access is denied"). Run 2: the plant is `sh` lines; stderr empty, no mark. Not known: whether the hook fired at all. W1, W3, W4 and the first W2 pass on the hosted machine.
- Fixed, by test file: the 8 git tests not about Low import `git-tests-at-owner-level.ts` first (the Owner's level, unchanged assertions; the app's default stays Low). `git-level.test.ts`: test Python and short start environment (`git-level-test-support.ts`), a portable stand-in git, "no level" refused on Windows, the off-Windows launcher test skipped on Windows with its reason, its owner half on both. `git-ipc-level.test.ts`: the recorder is a venv with a `.pth`; on Windows a stand-in `start_low` at the Owner's level; on Windows libuv's LOGONSERVER, TEMP, USERDOMAIN, USERNAME are allowed (Node adds them to every child). `git-low-windows.test.ts`: W2 split; the first uses `cmd` (`copy nul`) with a control write in the Workspace, as Python cannot start at Low there. `test_low_start.py`: the folder read from its own line (a Python at Low warns on the same pipe).
- `no-console-git.test.ts` passes on the hosted machine, "app quit kills…" included.

**Slice 3, 30 November 2026, worker (Opus 5.5). Commits `e7ac637e5d` to `44e2b2bdc7`, `main` merged first. Linux and hosted Windows; Low itself and the real app not run.**
- **F3, closed.** `gh`, and a git when there is no host, start only by a full path whose spelling and real path both lie outside the folder, its tree and its `.git` (`fullPathOutside`, `programInFolder` in `no-console-git.ts`). A bare name is looked up only on PATH's full folders, skipping the folder. Not found means "no `gh`" or the place refusal. `gh` runs from the app's empty folder, with `GIT_DIR` and `GIT_WORK_TREE` set. Shown by `git-owner-sites.test.ts`, four cases: a `gh.exe`/`gh.cmd` stand-in with `.` first on PATH; one at a full path inside the folder; one outside, which must start from the empty folder; a planted `git` when there is no host. Open: "outside" means outside this repository, not outside every Workspace. Other bare names with a folder a person or an Agent can write as their working folder: none. `taskkill`, `powershell.exe`, `cmd.exe` and `curl` are bare but run from the app's own working folder. The gateway, sign-in export and uninstall run from the app's folders. `bootstrap-runner`'s git runs in the engine's install tree.
- **F1, closed (one commit with F2, `2f41940937`: one module, `git-owner-remote.ts`).** The Owner's push and fetch run in a bare repository of the app's own, in the Owner's temp, with an empty config. They get the Workspace's objects through `GIT_OBJECT_DIRECTORY` and run from the empty folder. Read at Low first: the checks, the address (read once and given as the URL), the commit and the store. Push: `<commit>:refs/heads/<b>` after `--`, `--no-verify`, `--receive-pack=git-receive-pack`. Fetch: `--upload-pack=git-upload-pack`; no tags, submodules, FETCH_HEAD, maintenance or commit-graph. Afterwards the tracking ref and the upstream are written at Low, and the careful settings are read again first. Setting by setting, these are not read at all because the config is empty: `credential.*`, `http.*`, `url.*`, `protocol.*`, `remote.*.uploadpack`/`receivepack`, proxies, `hook.*`, `core.hooksPath` and the rest of `core.*`. The Owner's system and global settings still apply, so his credential helpers work as today. Shown by `git-owner-push.test.ts`: the plants are written as the Owner's git starts (`hook.planted.event` pre-push and reference-transaction, a hook in the folder, `remote.origin.receivepack`/`uploadpack`, `url.<decoy>.insteadOf`). Plain git runs them and goes to the decoy. The app runs none and reaches the remote. Found and fixed: after "Start work in a new worktree", every push, fetch and `gh` was refused, because `git config --worktree` fails without `extensions.worktreeConfig`.
- **F2, closed (decision 18).** `allowedRemote` lets through `https://`, `ssh://` and the scp form. It refuses a folder, a drive, `file:`, `git:`, `http:`, a `name::` helper, a leading `-` and whitespace, with `REMOTE_NOT_ALLOWED`. `protocol.allow=never` with https and ssh on, given by argument. Shown: with a folder remote, the review's `post-receive` plant runs under plain git. In the app, a folder or `file://` remote gets the words, no Owner-level git starts, and no mark is left. The tests reach remotes through a stand-in ssh (`git-remote-test-support.ts`).
- **F4 and F5, closed.** `level` is required in `planNoConsoleGitSpawn`, `hiddenGitSpawnSpec` and `execGit`, and a test checks the file has no default. `OWNER_LEVEL_SITES` maps `pushCarefully` to `push` and `fetchTrackingRef` to `fetch`; `execFolderGit` refuses any other subcommand at those sites. `gh` left the list and now follows its own rule in `runGh`. `gitFor` is removed; its tests moved to `doorSimpleGit`. `git-start-sites.test.ts` reads every main-process file and fails on a git or `gh` started another way; a probe file showed it catches one. Open: a start under a name that mentions neither git nor gh is not seen.
- **The Approach's slice 3, done in code, not tried at Low.** When the host drops to Low it adds:
  - `safe.directory` for the repository top, when the user or Administrators own it (through `GIT_CONFIG_*`);
  - `TEMP`/`TMP` at `%USERPROFILE%\AppData\LocalLow\Joyfillia\app-git\tmp`.

  The worktree retry now asks `show-ref`, tested with `LANG=de`. Added careful lines: `commit.gpgSign`, `tag.gpgSign`, `maintenance.auto`, `gc.auto`, `protocol.fd.allow`, `submodule.recurse`. `gpg.ssh.defaultKeyCommand` was already in the list. Not taken from the add-on's `_careful`:
  - `diff.external=`: simple-git refuses it, it breaks git 2.54, and the doors pass `--no-ext-diff`;
  - `core.sshCommand=false`: push needs ssh, and the scratch config never reads the folder's;
  - `core.quotepath=off`: it changes the output the doors parse.

  Open: the host calls `low.py`'s private helpers (`_repository_of`, `_user_sid`, `_owner_sid`); `low.py` is not edited. The words for a write outside a Workspace are not done.
- **F6, closed.** The Owner's credential helpers are read at the Owner's level from the empty folder, with no repository named. The walk test allows that and nothing else. The object store must really lie inside the repository: a junction or `commondir` pointing out is refused (the test fails without the fix). Open: Low could swap a folder between the check and the fetch's write.
- **F8, left for slice 4.** It needs `STARTUPINFOEX` with `PROC_THREAD_ATTRIBUTE_HANDLE_LIST` in `start_low`. That means a raise of `addon/joybot/VERSION`, a file outside this slice's list. It also needs a Windows test that a fourth inheritable handle does not reach the child.
- **Checks.** Hosted run 46324674319 (`44e2b2bdc7`) had one new name, and it was mine: the F6 walk test failed on Windows' short temp name. Fixed in `18ecb6f848`; run 46326771765 (`5e8c74e37d`) has no failing name outside `main`'s list. App: 8 failures, the 4 listed names plus the 4 plugin-files names. Add-on: only listed names. Not ours: `test_loop_week_api::test_the_real_engine_plans_a_loop_made_through_the_door`. It ran at 23:55 UTC on a Sunday, so the week it asks about held one run; the test has a date edge. Four plugin-files names (`plugin-files`: trash, persists; `plugin-files-ipc`; `plugin-files-hardening`) fail on `main`'s run 46313216451 too, but are not in `what-is-built.md`'s list. Everything else is on the list. Linux: `electron/git electron/no-console-git` 245 passed and 16 skipped (Windows only). Typecheck clean; lint 0 errors. The engine check prints nothing.
- **Yours on Windows** (from `apps/desktop`):
  - F3, the review's (a): a `gh.exe` copied into a Workspace with Review open is never started, and Review says there is no `gh`. Also run `pnpm exec vitest run electron/git-owner-sites`.
  - F1, the review's (c): on the real app, commit and push to an https remote. Add `hook.p.event pre-push` and a `hook.p.command` that writes a mark, then push again: there must be no mark, and the push must land.
  - F2: point the remote at a folder; the push gives the words.
  - F4 and F5: `pnpm exec vitest run electron/git-start-sites`.
  - The Approach's slice 3: with the app elevated, make a new Workspace and commit through Review. There must be no "dubious ownership", and the `LocalLow\Joyfillia\app-git\tmp` folder must exist.
  - W1 to W4: `pnpm exec vitest run electron/git-low-windows`.
- **Two questions.** Today: the Owner-level starts take nothing from the folder that can start a program or pick a place, and remotes are https or ssh only. Next: easier, because one module owns the Owner's push and fetch, one map owns the sites, and a test fails on a new way in. Harder: the host depends on `low.py`'s private helpers.

## Verification

**S0, the Windows measures. The orchestrator ran them on 29 November 2026, in a session above Medium (member of Administrators: yes), with the launcher `python -I joybot-engine\addon\joybot\low.py`, in scratch repositories under the second app's data. `W` labelled Low, `R` not.**

| # | Result |
|---|---|
| 1 | The launcher's child shows `Mandatory Label\Low Mandatory Level`. `git status` in `W` prints the change |
| 2 | From another folder, `git -C W status` at Low: `fatal: detected dubious ownership` (`W` is owned by Administrators, the user at Low is not). The pinned tree must be given as `safe.directory` |
| 3 | `add` works. The commit first failed, and the cause was my session, not git at Low: the session sets a commit hook through `GIT_CONFIG_*`, the hook starts `sh`, and `sh` at Low stops with `NtCreateDirectoryObject(\BaseNamedObjects\msys-…): 0xC0000022`. With those variables removed the commit works at Low (log went from 1 to 2). `.git\index` and the branch file carry the Low label |
| 4 | In `R`, `status` works; `add` gives `Unable to create '…/.git/index.lock': Permission denied` |
| 5 | The Owner's global git name is readable at Low |
| 6 | No saved sign-in for github.com in git's credential store, at either level (False, False): nothing learnt about whether Low reaches the credential manager |
| 7 | `gh auth status` succeeds at the Owner's level and **at Low**: a program at Low can use `gh`'s sign-in today |
| 8 | No ssh private key on this computer: not measured |
| 9 | One `status`: 51 ms plain, 222 ms through the launcher (20 runs each). Through today's host: not measured |
| 10 | `git worktree add` at Low through a junction to a folder at Medium: `could not create leading directories … Permission denied`; the Medium folder stayed empty |

What follows from them: the plan holds. Two things are new. (a) Any program of Git's shell family (`sh`, `bash`) fails at Low while another one runs above Low on the same computer (measured: `sh -c "echo hi"` at Low gave the same error while my session's shells ran). The app's careful list already starts no shell; an Agent's own shell command at Low is a separate question, written in known issues to be checked on the real app. (b) Measure 7: `gh`'s sign-in is not kept from Low. Low does not make this worse, but "push stays at the Owner's level" does not keep that sign-in from a planted program; it is in known issues for the Owner.

## Stepped in (the orchestrator, 30 November 2026)

The hook plant's test (W2) failed the same way twice for the worker, and the same way on the Owner's computer, so the cause was looked for here. A probe copy of the test showed: `git status` at Low ran and **did not rewrite the index**, so git never asked for the `post-index-change` hook: nothing ran, nothing was refused, the test showed nothing. The Workspace's tracked file is changed, and a status rewrites the index only for a file whose time changed and whose content did not. `git add new.txt` at Low does write the index; on this computer the hook's `sh` then stops with `NtCreateDirectoryObject` (another Git shell runs above Low), on a machine with none above it the plant runs. Fix, test only, commit `b5de1507ac3` on the branch: the test fires the event with an add, and the command from the settings ends in `true` so the arguments git adds after it do not break the `fi`.

Run here at `b5de1507ac3` (the test file) and `ffaf8d60af6` (the rest): `electron/git-low-windows` 5 passed (W1 to W4); `electron/git electron/no-console-git` 14 files, 236 passed, 9 skipped. The four variables the walk test now allows on Windows (`LOGONSERVER`, `TEMP`, `USERDOMAIN`, `USERNAME`) are accepted: a child started by Node with an almost empty environment gets them, with `HOMEDRIVE`, `HOMEPATH`, `PATH`, `SYSTEMDRIVE`, `SYSTEMROOT`, `USERPROFILE` and `WINDIR` (run here). So the git host at Low always knows the Owner's temp folder and home: slice 3 starts from that.

Still owed before the merge: the hosted run of `b5de1507ac3`, the add-on's Low tests here, the real app (Review, stage and commit at Low; the label of `.git\index`), a review by another model.
