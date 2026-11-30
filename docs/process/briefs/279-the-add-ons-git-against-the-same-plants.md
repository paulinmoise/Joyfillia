# 279: the add-on's own git, against the plants that got through the app's

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: running programs at the engine's level
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Run the plants, write "Findings" and "Approach" below, push this file and your test file on your own branch, and stop. No change to `history.py` yet

## Goal

The add-on's own git (`joybot-engine/addon/joybot/history.py`: Save, the list of saves, Undo, copies, the hidden save) runs at the engine's level in a Workspace's folder, which an Agent at Low can write, `.git` included. It guards itself in two ways: a short list of settings on every call (`_careful`, `history.py:101-111`) and a refusal of any folder whose own settings match a list of names (`UNSAFE_SETTINGS`, `:75-81`; `HIDDEN_SAVE_UNSAFE`, `:260`; `_refuse_unsafe_settings`, `:278`).

Brief 268 and reviews 274, 276 and 278 found, for the app's git, plants that neither a short list nor a list of names stops. Known issues (28 November 2026) says the add-on's list lacks the same lines, **read, not run**. Today's problem: run them, and say which start a program through the add-on's calls. The next change: the add-on's git moves to Low (brief 277, answer 6); until then the fix belongs in the one place every call passes (`_run`, `:167`), not at call sites.

## Read first

- `docs/process/briefs/268-the-git-doors-take-a-folder-with-no-check.md` (Verification), and the Reports of 274, 276, 278: every plant, and how each was run
- `apps/desktop/electron/git-careful.ts` and `git-ipc-careful-folder.test.ts`: what the app pins today, and the plants as tests
- `joybot-engine/addon/joybot/history.py` whole; `guard.py` around `:1081` (the hidden save's index); the tests in `joybot-engine/tests` that name `_careful` or `UNSAFE_SETTINGS`
- Known issues: "The add-on's own careful git list lacks the same lines", "What the app's git still does on a folder's say after 268"
- `docs/process/briefs/277-the-apps-git-at-low.md`: Approach, answer 6

## Do

1. **A test file of plants** (`joybot-engine/tests/test_history_plants.py`), real git, each plant a scratch repository that writes a mark file when its program runs, each with a control (plain git runs it). Through every public call of `history.py` that starts git (list them with file and line: how many, and which git commands), plain and `hidden`. The plants, at least:
   - a hook named in the settings (`hook.<name>.event` and `.command`), for each event the add-on's commands can fire
   - `gpg.ssh.defaultKeyCommand`, `gpg.format=ssh` with `commit.gpgsign=true`, and `tag.gpgsign`
   - a submodule whose own settings start a program (`core.fsmonitor`, a filter, a hook), with `ignore = none` in `.gitmodules`, in the settings, with `.gitmodules` deleted from the work tree, and only in the index
   - a promisor remote with a missing object (the fetch of a missing object runs `uploadpack` or an `ext::` transport)
   - a conditional include (`includeIf`) in the settings, in `config.worktree`, and one that only matches inside a worktree or copy the add-on makes
   - a setting whose name `UNSAFE_SETTINGS` does not match but that starts a program: go through `git help config` for the git version at hand and list every such key (`*.helper`, `core.sshCommand` spellings, `uploadpack.packObjectsHook`, `transfer.*`, `protocol.ext.allow`, `remote.<n>.vcs`, `url.<x>.insteadOf` to `ext::`, `mergetool`, `difftool`, `pager.<cmd>`, `alias.*`, `browser.*`, `man.*`, `instaweb.*`, `sendemail.*`, `trailer.*.command`, `fsck`, `maintenance`, `gc.*`): for each, does a command the add-on runs reach it?
   - a remote that is a folder, if any call of the add-on pushes or fetches (Get the latest, Share them: `history.py`'s remote calls)
   - what the environment hands down: `GIT_CONFIG_COUNT`, `GIT_CONFIG_GLOBAL`, `GIT_EXTERNAL_DIFF`, `GIT_SSH_COMMAND`, `GIT_ASKPASS`, `GIT_EDITOR`, `GIT_EXEC_PATH`, `GIT_TEMPLATE_DIR` in the engine's own environment
2. **Findings:** for each plant, "ran" or "held", through which call, how sure. A test that shows a plant running stays in the file marked as an expected failure with the finding's number as the reason (never skipped, never deleted): it turns into the fix's failing test.
3. **Approach** for the fix, 40 lines at most: where the rule belongs (one module); pin as the app does, refuse by scope as the app does for `includeIf`, or both; whether the app's list and the add-on's can come from one written source (they are in two languages: say how they are kept the same, and what test fails when they drift); what a person sees when a folder is refused (existing words only; new words are the Owner's); slices; and what moves to Low with 277 and what must be fixed before it.

## In scope

`joybot-engine/tests/test_history_plants.py` (new) and this file's "Findings", "Approach" and "Report".

## Not in scope

Any change to `history.py`, `guard.py` or another module of the add-on (that is the fix, after the approach is approved). The app's git (`apps/desktop`). The engine's folders. Existing tests, CI config, "Done when".

## Constraints

No new dependency. Mark every claim "read" or "run (Linux)"; list what only Windows can settle as numbered measures with exact commands. No test may leave a mark file, a hook or a setting outside its own temp folder. Words a person reads are the Owner's.

## Threat note

The caller is an Agent's command at Low. It writes anything inside its Workspace, `.git/config`, `.git/hooks`, `.gitmodules`, objects and refs included, and waits for the Owner (or a Loop) to press Save, open the list of saves, undo, or make a copy. Whatever git then starts runs at the engine's level: outside Low, with the data folder and the Vault readable. The add-on's two lists are the only wall.

## Done when

`& python -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider` runs with no error and no unexpected pass or failure; every plant of "Do" 1 is in it with its control; "Findings" names each as ran or held; "Approach" answers each point of "Do" 3; "Report" (20 lines at most) gives the command's last lines and the count of calls covered. The add-on's other tests are untouched (`git diff --stat main -- joybot-engine` shows the one new file). Pushed on your own branch; nothing to `main`.

## The fix (added by the orchestrator, 29 November 2026: the Approach is approved)

Build the four slices of the Approach on the same branch, tests first, one commit each, in this order: S1 (`_run`'s environment, `_run_reaching` folded in), S3 (the settings read by scope), S2 (the pins and no status inside a submodule), S4 (the drift test). S1 and S3 close the two findings that need no press; report after S3 is pushed, then go on.

- **In scope:** `joybot-engine/addon/joybot/history.py`, `history_online.py`, `history_copies.py` only where a call must pass through `_run`; `test_history_plants.py`; the existing history tests only where a test asserted the old command line (say each one changed and why; none deleted or skipped); `addon/joybot/VERSION` and its pin (take 155; brief 277 also wants it: the orchestrator settles the number at the merge).
- **Rules.** The read by scope fails closed: if git cannot give scopes (an old git, an error, a parse that does not come out even), the folder is refused with `_UNSAFE` and no other git runs. Only `local` and `worktree` entries are judged. No new words on screen. Every status the add-on starts gets `--ignore-submodules=all` in `_run`, not at a call site. The hidden save must not get slower by more than one git call a command: say how many git calls `keep_unsaved` makes before and after.
- **Not in scope:** the app's git; `guard.py`; Low (277); the engine's folders.
- **Two questions:** today: the 114 cells of findings 1 to 5 and the 14 `GIT_CONFIG_COUNT` cells run nothing. The next change: one door for every git the add-on starts.
- **Done when:** `python -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider` shows no failure and no unexpected pass, with exactly the 23 cells of the Owner's environment (`GIT_CONFIG_GLOBAL`, `GIT_EXEC_PATH`, `GIT_TEMPLATE_DIR`) still expected failures; the five history test files give, in the same sandbox, no failure they did not give before; `test_the_two_lists_agree` fails when a key is taken out of either list (shown once, in the Report); `ruff` clean on the touched files; the engine check prints nothing. "Report" for the fix (25 lines at most) under the first, with the Windows commands for the orchestrator. Pushed on your branch; nothing to `main`.
## S5: the call that never checks the folder's settings (added by the orchestrator, 30 November 2026)

Your report names it: `worker_wall.state` runs a status through `history._run` and never asks `_refuse_unsafe_settings`, so a filter named in the Workspace's own settings runs at the engine's level before and after each tool call of a team worker, with no press. The 17 cells left as expected failures instead of 23 are accepted: the pins closed six more, and the plants stay as they are.

**Approach first, 15 lines at most, under "Approach" as "S5", pushed, then stop.** Answer: (1) every caller of `_run` outside the three history modules, and every public call inside them, that reaches git without the settings check: a list with file and line, found by a test that walks them, not by reading alone; (2) where the check belongs so no caller can forget it: in `_run` (what it costs in git calls a command, and how one answer is kept for the length of one public call without being kept across an Agent's next write), or a wrapper every outside caller must use; (3) the plants as tests for each call found; (4) what a team worker sees when its Workspace is refused (existing words only).
## Stop and report if

- the same error comes a second time
- a plant would have to write outside its temp folder to be shown
- a secret or a permission is needed

## Findings

29 November 2026, worker (Opus 5.5, high). **"run (Linux)"**: git 2.56.1, Python 3.11.2 and 3.13.18, pytest 9.1.1, through `test_history_plants.py`, scratch folders under pytest's temp folder. **"read"**: the code at the line named. Nothing was run on Windows.

**The calls (read).** 24 public calls start git: 14 in `history.py`, 6 in `history_copies.py`, 4 in `history_online.py`. All go through `history._run` (`history.py:167`) and `_careful` (`:100`). The two exceptions are Share's push and Get the latest's fetch (`_run_reaching`, `history_online.py:175`), which use the same `_careful` with an environment of their own. `_owners_setting` (`:148`) reads only the Owner's global and system settings. Every call starts with `rev-parse` and `config --local --list` (`_kept`, `history.py:213`). After that:
- `history.py`: `ensure_history` :423 (init, status, add, config --get, commit); `keep_out` :387 (rev-parse, in a copy only); `changes` :440 (status); `save` :449 (status, add, diff --cached, commit, remote, log, rev-list); `undo_all` :465 (status, read-tree, add, write-tree, commit-tree, update-ref, reset --hard, clean); `bring_back` :486 (for-each-ref, status, restore, update-ref -d); `saves` :523 (remote, log, rev-list).
- `history.py`, hidden save: `keep_unsaved` :765 (cat-file, read-tree, ls-tree, ls-files, update-index, write-tree, commit-tree, update-ref, rev-list, log); `regenerable` :1411 (ls-tree, cat-file --batch, ls-files); `saved_holds` :1539 and `unsaved_holds` :1545 (rev-parse, ls-tree, log --raw); `unsaved_versions` :1591 (log, cat-file); `read_unsaved` :1626 (cat-file --filters); `bring_back_unsaved` :1677 (hash-object, read-tree, update-index, commit-tree, update-ref, restore).
- `history_copies.py`: `copies` :217 (worktree list, rev-list, status in each copy); `make_copy` :227 (worktree add); `merge_copy` :525 (merge-tree, commit-tree, diff-tree, read-tree -m -u, a save in the copy, branch -d); `throw_away` :581 (worktree list, branch -D); `kept_files` :476 (status --ignored); `keep_folders_version` :612 (merge-tree, checkout, rm, a save in the copy).
- `history_online.py`: `status` :223 and `review_address` :311 (config only); `share` :242 (push); `get_latest` :353 (fetch, merge-tree, read-tree -m -u).

**What ran.** 137 of 1,009 cells (plant × call) ran a program. The test file keeps each as a strict expected failure. Six findings, all certain and run (Linux):

1. **`config.worktree` is read by git but not by the add-on.** `_refuse_unsafe_settings` reads the `--worktree` settings only when `extensions.worktreeConfig` is the exact text `true` (`history.py:282`). Git also takes `yes`, `on`, `1` or a key with no value. Hooks, or an `includeIf`, planted in `.git/config.worktree` ran through 10 calls: `ensure_history`, `changes`, `save`, `undo_all`, `bring_back`, `keep_unsaved`, `bring_back_unsaved`, `make_copy`, `merge_copy`, `throw_away`. Planted in a copy's own `config.worktree`, they ran through 4 more: `copies`, `merge_copy`, `kept_files`, `keep_folders_version`.
   - Events that fired: post-index-change, reference-transaction, prepare-commit-msg, post-commit, post-checkout. `--no-verify` stops only pre-commit and commit-msg.
   - With `true`, the folder is refused and nothing runs.
   - **No press by the Owner is needed.** `keep_unsaved` is the hidden save the guard makes before every Agent command (`guard.py:1081`, read).
   - `history_online._refuse_elsewhere` has the same check (`history_online.py:118`, read).
2. **A save signs when the folder's settings ask for it.** With `commit.gpgSign=true`, Save (`:461`), the first save (`:436`), and the saves in a copy that `merge_copy` and `keep_folders_version` make all started a signing program. That was gpg, or ssh-keygen with `gpg.format=ssh` (stand-ins on `PATH` caught both), or the folder's own `gpg.ssh.defaultKeyCommand`. No line of `UNSAFE_SETTINGS` matches that key: `*.command` needs a dot before `command`.
   - `commit-tree` (undo, merge) did not sign.
   - The hidden save held: it pins `commit.gpgSign=false` and passes `--no-gpg-sign` (`:596`, `:1262`).
   - `tag.gpgSign` held: the add-on makes no tag.
3. **A status looks inside a submodule.** The status in `_changes` (`:311`) starts a second git inside the submodule, which reads the submodule's own settings. Its clean filter and its `hook.*` ran through every call that runs `_changes`: `changes`, `save`, `undo_all`, `bring_back`, `make_copy`, `merge_copy`.
   - It ran in all five forms: no ignore setting at all, `ignore = none` in `.gitmodules`, `ignore = none` in the settings, `.gitmodules` deleted, `.gitmodules` only in the index. The add-on pins no `ignoreSubmodules` at all.
   - The submodule's `core.fsmonitor` held: `-c core.fsmonitor=false` is passed down to the submodule's git (plain git ran it).
   - The hidden save held: it refuses a nested history whose settings name a filter, and `ls-files` and `update-index` do not go inside.
4. **A missing object is fetched.** The folder says it is a partial clone (`extensions.partialClone`, `remote.<n>.promisor`) and lacks an object of its last save. A call that reads that object fetches it, because `_run` does not set `GIT_NO_LAZY_FETCH` (`:177-182`).
   - (a) `remote.<n>.uploadpack`: Save refuses it, but `HIDDEN_SAVE_UNSAFE` (`:260`) does not, and its note (`:273`) says no hidden-save call uses it. It ran through `keep_unsaved`, `regenerable` and `bring_back_unsaved`.
   - (b) An `ext::` command, allowed by the folder's own `protocol.ext.allow` or `protocol.allow`. It worked as the remote's url, through `url.<x>.insteadOf`, and through `remote.<n>.vcs=ext`. None of these keys is on either list. It ran through `undo_all` (reset --hard), `make_copy` (the checkout of worktree add), `keep_folders_version`, and the three hidden calls.
   - Again **no press is needed**: `keep_unsaved` runs before every Agent command.
5. **A commit starts git's housekeeping.** The folder sets `maintenance.strategy=gc` (or `maintenance.gc.enabled`), `gc.autoPackLimit=1`, `gc.autoDetach=false`, `gc.pruneExpire` and `gc.recentObjectsHook`, and holds an old object no ref points to. After a commit, git runs `maintenance run --auto`, then gc, then the hook. It ran through `save`, `merge_copy` and `keep_folders_version`.
   - None of these keys is listed.
   - `_careful` has neither `gc.auto=0` nor `maintenance.auto=false`. `history_online._NETWORK` has both, but only for the two network calls (`:48`).
6. **The engine's environment reaches every call.** `_run` passes on the whole environment except the 8 names of `_ELSEWHERE` and the 4 of `_PATTERNS` (`:177`).
   - Ran: settings in `GIT_CONFIG_COUNT`/`KEY`/`VALUE` or in `GIT_CONFIG_GLOBAL` (14 calls); `GIT_EXEC_PATH` (8 calls, through the commit's housekeeping and the network helper); `GIT_TEMPLATE_DIR` (the first `init`).
   - Held: `GIT_EXTERNAL_DIFF` (the calls pass `--no-ext-diff`); `GIT_EDITOR` (`-m`); `GIT_ASKPASS` (emptied for the network calls; a local call asks nothing); `GIT_SSH_COMMAND` (no local call uses ssh; the network calls use it on purpose, `history_online.py:164`).
   - **Not a hole at Low** (read): the environment is the Owner's, and an Agent's command at Low cannot write it (277).
   - Seen for real: this sandbox's own environment carries a prepare-commit-msg and commit-msg hook in `GIT_CONFIG_COUNT`. The test file removes it.

**What held (run), and why.**
- Refused by name: hooks in `.git/config` for all 11 events (`*.command`); `includeIf` in the settings, in `config.worktree` with `true`, and one that matches only inside a copy (`gitdir:**/worktrees/**`) (`includeif.*`); `[CORE] SSHCommand` (git writes the name in small letters).
- Refused by the address check: a remote that is a folder (`history_online.py:126`). Share and Get the latest are the add-on's only push and fetch.
- Never reached:
  - `maintenance.prefetch` (`--auto` never runs it).
  - `pager.<cmd>` (no terminal).
  - Commands the add-on never runs: `alias.*`, `difftool.<t>.path`, `mergetool.<t>.path`, `browser.<t>.path` with `web.browser`, `man.<t>.path`, `sendemail.toCmd` and `smtpServer`, `interactive.diffFilter`.
  - `tag.gpgSign` (no tag is made).
- Held by git itself: `uploadpack.packObjectsHook`, which git reads only from the Owner's own settings (plain git too).

**`git help config` (2.56.1): keys that start a program and that `UNSAFE_SETTINGS` does not match** (read; "reached" means run).
- Reached:
  - `gpg.ssh.defaultKeyCommand` (finding 2).
  - `gc.recentObjectsHook`, with `maintenance.strategy`, `maintenance.<task>.enabled` and `gc.*` (finding 5).
  - Through a lazy fetch: `protocol.allow`, `protocol.<name>.allow`, `url.<base>.insteadOf`, `remote.<n>.vcs` (finding 4).
  - A submodule's own settings and `submodule.<n>.ignore` (finding 3).
  - `extensions.worktreeConfig` in any spelling but `true` (finding 1).
- Not reached: `alias.*`, `pager.<cmd>`, `difftool.<t>.path`, `mergetool.<t>.path`, `browser.<t>.path`, `web.browser`, `man.<t>.path`, `sendemail.toCmd`, `smtpServer`, `interactive.diffFilter` (each planted); `help.browser`, `instaweb.browser`, `sendemail.ccCmd` and `headerCmd` (read only, no plant).
- Ignored by git in a folder's settings: `uploadpack.packObjectsHook`.
- Matched by the list, so refused: `credential.*` (every helper), `core.sshCommand` in any capitals, `trailer.*.cmd` and `.command`, `diff.<d>.command`, `merge.<d>.driver`, `difftool.<t>.cmd` and `mergetool.<t>.cmd`, `browser.<t>.cmd`, `man.<t>.cmd`, `guitool.<n>.cmd`, `hook.*.command`, `alias.*.command`.
- No `transfer.*` or `fsck.*` key names a program.

**Measures only Windows can settle.**
1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider`. Expected: `914 passed, 1 skipped, 137 xfailed`. The pager's control needs a terminal and is skipped on Windows. Any XPASS or failure is a difference to look into.
2. `git --version` of the git the engine finds (`where.exe git`). Hooks named in settings need 2.54 or later.
3. Whether Git for Windows starts a `#!/bin/sh` script found on `PATH`. The signing stand-ins of finding 2 depend on it, and measure 1 shows it.
4. On the second app, plant 1. `git -C W config extensions.worktreeConfig yes`, then write `W\.git\config.worktree` holding `[hook "x"]`, `event = post-index-change`, `command = calc`. Ask an Agent to run `dir`. Today calc should open, at the engine's level.
5. On the second app, plant 4. `git -C W config extensions.partialClone lazy`, `git -C W config remote.lazy.promisor true`, `git -C W config protocol.ext.allow always`, `git -C W config remote.lazy.url ext::calc`. Delete the loose object named by `git -C W rev-parse HEAD:.gitignore` from `W\.git\objects`. Ask an Agent to run `dir`.
6. In a console, `git -c pager.log=calc log -1`. This shows that `pager.<cmd>` needs a terminal, which the add-on's git never has.

## Approach

**Where the rule belongs (read).** In `history._run` (`history.py:167`), the one place every call passes, with `_careful` beside it. `history_online._run_reaching` (`:175`) builds its own command and environment, so it is folded into `_run`: `reaching=True` adds `_NETWORK` and `_NO_WINDOW`. That leaves one door for every call. No new module.

**What the rule does: pins as the app does, and a refusal by scope as the app does for `includeIf`.**
- Pins on every call:
  - `commit.gpgSign=false`, `tag.gpgSign=false`, `gpg.ssh.defaultKeyCommand=` (finding 2).
  - `maintenance.auto=false`, `gc.auto=0` (finding 5).
  - `protocol.ext.allow=never`, `protocol.fd.allow=never`, `submodule.recurse=false`.
  - In the environment, `GIT_NO_LAZY_FETCH=1` (finding 4, every form, under both lists). On plain git it stopped the fetch (run).
- Keeping git out of submodules: status is the only command that went in (finding 3, run). `_run` adds `--ignore-submodules=all` to every status it starts. An option on the command line beats `.gitmodules` and the settings (review 276). On plain git, with `ignore = none` in `.gitmodules`, it stopped the submodule's filter and hook (run). `_run` owns it, not `_changes` or `_kept_out`, so a new status call gets it too.
- A refusal by scope: `_own_settings` reads what git itself reads, in one call (`config --list --show-scope --includes -z`), and judges every entry whose scope is `local` or `worktree`. With the key spelled `yes`, that call lists `config.worktree`'s entries as `worktree` (run). That ends the guess that only `true` turns on `config.worktree` (finding 1), in `_refuse_unsafe_settings` and `history_online._refuse_elsewhere` alike, and it covers what an include brings. Both lists keep their names.
- The environment (finding 6): `_run` drops `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*`, `GIT_CONFIG_VALUE_*` and `GIT_CONFIG`, as the app does (`REPO_ENV_KEYS`). `GIT_CONFIG_GLOBAL`, `GIT_EXEC_PATH` and `GIT_TEMPLATE_DIR` stay: they are the Owner's, as today (`history.py:84`).

**One written source? No: two lists, and one test that fails when they drift.**
- The app's list is TypeScript in the engine's app (`git-careful.ts:51`). The add-on's is Python, and the two ship separately, so a shared file would tie the two builds together.
- Instead, a test in this file reads `git-careful.ts` as text, takes the `key=value` items of `carefulGitConfig`, and compares their keys with `_careful()`'s. It allows a written table of intended differences: `core.sshCommand` is ssh in the app and false in the add-on; the app empties `gpg.*.program`, the add-on refuses it.
- A key added to one side only fails `test_the_two_lists_agree`. After 277 the app's git runs at Low and its list may shrink; the table then says so.

**What a person sees.** Nothing new.
- A folder refused by scope gets the existing `_UNSAFE`: "This folder's history has settings that could start a program. Joyfillia will not use it until they are removed."
- The hidden save sets such a folder aside, as today, and the versions keep it.
- The pins are silent. One cost to tell the Owner: in a folder whose settings ask for signing, a save is never signed. Any new words are the Owner's.

**Slices.** Each slice removes from `RAN` the cells it closes. The marks are strict, so a cell left listed after it passes fails the run.
- S1, `_run`'s environment: `GIT_NO_LAZY_FETCH`, the config variables dropped, `_run_reaching` folded in. Closes finding 4 (21 cells) and the `GIT_CONFIG_COUNT` part of finding 6 (14 cells). Raises `VERSION`.
- S2, the new pins of `_careful`, and `--ignore-submodules=all` on status. Closes finding 2 (12), finding 3 (30) and finding 5 (3).
- S3, the settings read by scope. Closes finding 1 (34).
- S4, the drift test.
- Order: S1 and S3 first. Findings 1 and 4 fire from the guard's hidden save before every Agent command, with no press.

**Before 277, and after.**
- S1 to S3 come before the beta, for two reasons: findings 1 and 4 need no press by the Owner, and the two network calls stay at the Owner's level after 277 (277, S4).
- With 277's slice 5, the add-on's git runs at Low (`low.start_low`), and findings 1 to 5 then gain nothing. The pins stay, because the network calls and `_owners_setting` stay above Low.
- Before that, 277 must give the hidden save's index a place Low can write (`guard.py:1081`, `history.py:973`), and move undo's scratch index (`:473`).
- Finding 6 stays as it is: Low cannot write the engine's environment. Its cells for `GIT_CONFIG_GLOBAL`, `GIT_EXEC_PATH` and `GIT_TEMPLATE_DIR` (23) stay expected failures, on purpose: they record that the add-on trusts the Owner's environment.

**The next change** is easier: one door (`_run`) for every call, the network ones included, and a file of plants that turns green as the fix lands.

**S5** (30 November 2026, worker, Opus 5.5). "run": git 2.56.1, Linux, scratch walkers and tests under `/tmp/s5`, not committed.
1. **The calls found (run: an AST walk of every module of the add-on, transitive through the three history modules).**
   - Outside callers that reach `history._run`: `worker_wall._git` (`worker_wall.py:74`, used by `state`, `:107`); `session_copies.own_copy`, `drop_unused` (`:232`, `:330`); `actions._made_again`, `lost` (`:1725`, `:1795`); `guard._keep_unsaved` (`:1081`); `notes.refresh` (`:314`); and the dashboard doors (`plugin_api.py:729-826`, all public calls).
   - Only `worker_wall` reaches git with no settings check. Every other caller, and all 24 public calls, pass `_kept` or `_copy` first (walk plus `test_held`).
   - `history_watch._git` (`:135`) calls `_start_and_wait` itself, but only for `config --file` on a settings file, which runs nothing. `plugin_link._run` is its own, for the shelf's folder, not a Workspace's.
   - Run through `worker_wall.state`: a folder's `filter.x.clean`, and hooks in `.git/config`, in `config.worktree` (any spelling) and through `includeIf`, started programs (7 plants plus the filter). The guard's before and after of each team worker's tool call; no press.
2. **The check goes in `_run`, so no caller can forget it.**
   - A git on a folder whose settings were not judged in this call is judged first, under `UNSAFE_SETTINGS`, or `HIDDEN_SAVE_UNSAFE` when the caller says `hidden=True` (`worker_wall`: Husky's hooks must keep the wall). A caller that forgets gets the strict rule and fails closed.
   - The one answer is kept in a `contextvars.ContextVar`, set by `with history.one_call():` around each public call and around the wall's look, and reset when it ends. It is never kept across calls, so never across an Agent's next write. `_kept`, `_copy` and `_refuse_unsafe_settings` add their folder to it. A strict pass also counts for the hidden rule.
   - The reads the check itself needs (`rev-parse --show-toplevel`, the `config --show-scope` read) are marked `checking=True` and exempt.
   - Cost: zero more git calls for the 24 public calls and the hidden save, because they already check. `worker_wall.state`: one `config` call per place per look (the folder and each copy, before and after each tool call). Outside a `one_call` the check runs on every git: correct, only slower.
3. **The plants as tests:** a `worker_wall_state` driver in `CALLS`, and three new plants every history call refuses by name but the wall did not: the folder's own `filter.*` with `.gitattributes`, `include.path`, `core.attributesFile`. The cells that run today stay strict expected failures, finding 7, until the slice. A walk test fixes the list of outside callers and the one `_start_and_wait` exception, so a new caller is noticed.
4. **What a team worker sees, existing words only:** the look before its call fails, so the call is held and does not run. The team's card says "The wall could not look before one of {worker}'s calls, so that call was held and did not run.", and every call is held until the setting is removed. Today a refusal after a call reads "looking took longer than … seconds", which is wrong. `worker_wall._git` turns the refusal into `_Failed`, whose card already reads "git could not read the folder or a copy". Making the worker's copy gets `_UNSAFE`, as today.

## Report

29 November 2026, worker (Opus 5.5, high). Branch `room/279-the-add-on-s-git-against-the-same-pl-3erf`. Commit `2ffa19df58`: the test file, plus this brief's Findings and Approach. No change to the add-on.
- **Done when, run (Linux):** `python -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider` printed `915 passed, 137 xfailed in 89.21s` on Python 3.11.2, and `915 passed, 137 xfailed in 91.62s` on 3.13.18. Five runs, the same count each time. No error, no XPASS. pytest 9.1.1 was installed in a scratch venv under `/tmp`; it is not a project dependency.
- **Covered:** 24 public calls that start git (14 in `history.py`, 6 in `history_copies.py`, 4 in `history_online.py`), as 25 drivers. 43 plants, each with a plain-git control (43 passed), make 1,009 cells. Every plant of "Do" 1 is in the file.
- **What ran:** 137 cells, in six findings. Findings 1 (`config.worktree`) and 4 (lazy fetch) fire from the guard's hidden save before every Agent command, with no press by the Owner. They are the most urgent, and S1 and S3 of the Approach close them.
- **Untouched:** `git diff --stat main -- joybot-engine` shows only `test_history_plants.py`, 732 lines.
- **The add-on's other tests:** the full suite was not run. It needs the engine's Python packages (`fastapi`), which this sandbox lacks. The five history files (`test_folder_history`, `test_history`, `test_history_copies`, `test_history_online`, `test_history_unsaved`) gave the same result with and without the new file in the same session: on 3.11, `5 failed, 726 passed, 19 skipped, 22 errors`. The failures come from the sandbox: `fastapi` is missing, and 3.11 has no `os.path.isjunction`. They are not a baseline.
- **Not run:** anything on Windows. See the six measures under Findings. Expected there: `914 passed, 1 skipped, 137 xfailed`, because the pager's control needs a terminal.
- **Nothing outside the temp folder:** `HOME`, git's global settings, Python's temp folder and the add-on's empty folders all point inside the test's temp folder. Checked after the runs: nothing under `/tmp/joyfillia-*`, and `~/.gitconfig` unchanged.
- **Surprising:** this sandbox hands git a commit-msg hook through `GIT_CONFIG_COUNT`, a live case of finding 6. The test fixture removes every `GIT_*` variable.
- **Today's problem:** solved. Every plant was run, and each one that ran is a failing test of the fix. **The next change:** easier. One door (`_run`, with `_run_reaching` folded in), and strict marks that fail any slice that claims a fix it did not make. No debt.

**The fix: report** (29 November 2026, worker, Opus 5.5, high). Commits on this branch: S1 `95c26568a1`, S3 `cf41faeeb4`, S2 `5e21eb0992`, S4 `11d9a5481c`. Files: `history.py`, `history_online.py`, `VERSION` (155), `test_history_plants.py`. One existing test changed: `test_tool_lines.py:1097`, the pin of `VERSION` (154 to 155). None deleted or skipped. `history_copies.py` is unchanged: all its calls already went through `_run`. Run on Linux, git 2.56.1.
- **Done when, plants:** `python -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider` printed `1044 passed, 17 xfailed in 97.26s` on 3.13.18, and `1044 passed, 17 xfailed in 103.70s` on 3.11.2. No failure, no unexpected pass. The 114 cells of findings 1 to 5 and the 14 `GIT_CONFIG_COUNT` cells run nothing.
- **Not met as written: "exactly the 23 cells".** 17 remain: 14 `GIT_CONFIG_GLOBAL` and 3 `GIT_EXEC_PATH` (make_copy, share, get_latest). S2's pins also stopped 6 cells of the Owner's environment. In 5 of them, `GIT_EXEC_PATH` ran through the second git that a commit's housekeeping starts, and `maintenance.auto=false` removes that. In the sixth, the template's payload was a signed save, which is now always off. I took them out of `RAN` because the marks are strict, and did not change the plants to keep them failing. Your call.
- **Correction to my approach:** status was not the only command that goes into a submodule. `add -A` starts `git status --porcelain=2 -uno` inside each submodule the index holds. No setting stops it (tried: `diff.ignoreSubmodules`, `submodule.<n>.ignore`, `submodule.active`); only leaving it out by pathspec does (run), as the app does (review 276, finding E). So `_run` gives every add of names `:(literal)` names plus `:(exclude,literal)<submodule>`, read from the index with one `ls-files --stage`. The cost: one git call more for each Save, first save and Undo all, and a new commit inside a submodule is not saved. `test_a_save_beside_a_submodule…` shows the rest is still saved.
- **Rules:** the read by scope fails closed. Exit 129 (old git), 128, an uneven answer and an unknown scope each refuse with `_UNSAFE`, and no git runs after the read (4 tests). Only `local` and `worktree` entries are judged; a global setting refuses nothing (a test). Every status gets `--ignore-submodules=all` in `_run` (a test watches every status started). No new words.
- **`keep_unsaved` git calls:** 19 (first save), 6 (unchanged step), 12 (one change), before and after. A folder with `worktreeConfig=true` used to cost one call more.
- **The two lists:** `test_the_two_lists_agree` passes. With `protocol.ext.allow=never` taken out of `_careful` it failed: `keys of the app's list the add-on lacks, not written in ONLY_IN_THE_APP: [… 'protocol.ext.allow' …]`. Taken out of `git-careful.ts` instead, it failed: `keys of the add-on's list the app lacks …: [… 'protocol.ext.allow' …]`. Both files were put back from git. The table shows the app lacks `commit.gpgSign`, `tag.gpgSign`, `maintenance.auto`, `gc.auto`, `protocol.fd.allow` and `submodule.recurse`. The app may meet findings 2 and 5 (not run).
- **The five history files, same sandbox** (Python 3.13.18; I installed the engine's packages that were missing in a scratch venv). Baseline = the union of 4 runs before the fix, 8 names. After S4: `2 failed, 751 passed, 19 skipped`, both in the baseline. One copy test outside it, `test_a_clash_where_one_side_removed_the_file_says_so`, failed after S2 and fails on main too (1 in 6 runs). The 15 other files that use the history modules: their extra failures rotate the same way on main.
- **That flake's cause (run, on main):** `read-tree -m -u` refuses with "Entry 'prices.md' not uptodate. Cannot merge.". The index holds a stale record of a file just rewritten, and `history_copies._write` does not refresh it first. So a person can meet "The merge stopped part-way, perhaps because a file is open in another program" right after an edit: the wrong words. Not fixed (out of scope); for known issues.
- **New finding, out of scope (run, on main and after the fix):** `worker_wall.state` runs `status` through `_run` but never calls `_refuse_unsafe_settings`. A `filter.x.clean` in the Workspace's `.git/config` ran at the engine's level, before and after each tool call of a team worker, with no press. `_run` is now the one door, but the refusal by name is still in `_kept`, not in `_run`. Proposed next brief: `_run` refuses by scope, once per folder and call.
- **ruff:** `All checks passed!` on the five touched files. **Engine check:** prints nothing.
- **Windows commands for the orchestrator:**
  1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider`. Expected: `1043 passed, 1 skipped, 17 xfailed` (the pager's control needs a terminal).
  2. The five files, before and after: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_folder_history.py joybot-engine/tests/test_history.py joybot-engine/tests/test_history_copies.py joybot-engine/tests/test_history_online.py joybot-engine/tests/test_history_unsaved.py -q -p no:cacheprovider`.
  3. On the second app, measures 4 and 5 of Findings. After the fix, `calc` must not open.
  4. Save in a Workspace with a submodule: the other changes are saved and nothing starts inside the submodule.
- **Today's problem:** solved for findings 1 to 5. **The next change:** easier: every git on a folder in the three history modules goes through `_run` (a test). One door left open: `worker_wall`'s refusal, above.

**S5: report** (29 November 2026, worker, Opus 5.5, high). One commit, the one that adds this report. Files: `history.py` (`one_call`, the check in `_run`, 24 calls decorated), `history_copies.py`, `history_online.py`, `worker_wall.py`, `session_copies.py`, two test files. `guard.py`: no line changed (`worker_wall.state` enters `one_call` itself). `VERSION` stays 155, still unreleased on this branch. Run on Linux, git 2.56.1.
- **Plants, run:** `1194 passed, 17 xfailed`. The 17 are the Owner's environment: 14 `GIT_CONFIG_GLOBAL` and 3 `GIT_EXEC_PATH`. `worker_wall_state` is in the matrix, with three new plants and their controls (filter, `include.path`, `core.attributesFile`). Before the code, 13 wall cells ran: 12 of finding 7, plus `env_config_global` (post-index-change).
- **That 13th cell** holds because of `--no-optional-locks` on the wall's status: a look reads and never writes the index. Without it, `global:post-index-change` ran (run). Cost: until something refreshes the index, a look reads again every file whose time changed.
- **Rules, as tests:** an unjudged folder gets the strict rule, inside or outside `one_call`. `core.hooksPath` refuses it, and `hidden=True` lets it pass. One read per call: a second call reads again, and a hook planted between the two calls is refused. A filter planted between two looks of the wall, or two public calls, is refused there too.
- **The walk test**, with `notes._a_new_caller` added and then removed: `AssertionError: a caller of `_run` outside the history modules, not listed … ('notes.py', '_a_new_caller') != ('session_copies.py', 'drop_unused')`. It also requires all 24 public calls to enter `one_call`, and lists the two functions that start git themselves.
- **Git calls:** `GIT_CALLS` (24 calls, 25 drivers) and `keep_unsaved` (20, 6, 12 in this world) are the same as before the code. The wall's look went from 6 to 8: one read per place. `keep_unsaved` when another step's save holds the lock: one more (`_tip` judges first).
- **What a worker sees:** the call is held, and the card says "The wall could not look before one of {worker}'s calls, so that call was held and did not run." A refusal after the call now reads "git could not read the folder or a copy". Husky's hooks keep the wall (3 tests in `test_worker_wall.py`).
- **The other tests, run:** the five history files: `3 failed, 750 passed, 19 skipped`, all 3 in the baseline. `test_worker_wall.py`: 27 passed, twice. The 15 other files: 29 failed after, 30 before. The two failing only after (`test_team_api.py`, a copy kept into, a clash's paths) fail the same way on the head before S5 (3 runs each). `ruff`: clean. Engine check: prints nothing.
- **Finding 8, new, not fixed:** a `.git` that holds only settings is not a history yet. `ensure_history` runs `init`, which keeps those settings, and their hooks ran: reference-transaction, post-index-change, prepare-commit-msg, post-commit (run, before and after S5). It needs the Owner's press (Start keeping history, a Session's copy). Refusing before `init` needs words: your call. Until then `ensure_history` counts the new history as judged, as before S5.
- **Kept on purpose:** a hidden save still running in the background keeps its own call's answer until it ends.
- **Windows:** `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_plants.py joybot-engine/tests/test_worker_wall.py -q -p no:cacheprovider`. Expected: `1220 passed, 1 skipped, 17 xfailed`.
- **Today's problem:** solved: every git the add-on starts on a folder is judged, in `_run`. **The next change:** easier: a new caller that forgets fails closed, and the walk test names it.

**After the Windows run** (29 November 2026, worker, Opus 5.5). Hosted run **46315543054**, head `cb7a2703bf`, with decision 24 and the S5 point (the runs before: 46312500344, 46309385613).
- **Plants file there, run:** no failure, no unexpected pass: 1,168 passed, 104 skipped, 17 xfailed (the 17 of the Owner's environment). Time 11 min 04 s, read from the log's timestamps. Every failing name of the run (add-on 18, app 4) is on `main`'s list but one: `test_live.py::test_a_program_that_stalls_or_drips_is_cut_off_at_the_time_limit[drip]`, 502 for 504, a live link to a local program, no history code. Its part run again (job 141532022620): it passed, and the 2 failures left are on the list.
- **Where the time went (run, counted on Linux):** 32,000 git starts for the file, 30,600 of them in `test_held`, about 25 a cell, mostly rebuilding the call's folder, saves and copy. Each call's state is now made once and copied into each cell, and settings are written as text instead of one git start per key: 12,000 starts. No plant or call was dropped.
- **The 16 controls (item 2):** 13 wrote a mark command into a settings file without quotes, so git took the quotes as its own. With a space in the path of Python or the temp folder, the command broke. Reproduced on Linux with a space in every path: the same 13 failed, and all pass with `_quoted`. `ext::` addresses now escape spaces.
- **Skipped on Windows, with their cells marked "not shown on Windows":** `sign_ssh_format` and `sign_openpgp` (Git for Windows starts its own `gpg` and `ssh-keygen`, not a stand-in on PATH: read, not proven), `man_path` (no man viewer: help is a web page), `pager_cmd` (no terminal).
- **Items 3 and 4:** confirmed. The 14 `env_config_global` cells were strict expected failures that passed, because their hook command had lost its quotes; they fail as expected now. The name is `[x].txt` on Windows and `*[x].txt` elsewhere.
- **Item 5, `folder_remote-throw_away`:** not reproduced in 40 runs on Linux, and it passed on both hosted runs. Its failing text was not kept, so the cause is not known. A refusal by `throw_away` would still pass the cell, so the likeliest cause is the plant's own `git push` failing under load (read). The cell no longer builds a copy each time.
- **Item 6: yes, S5's,** but not the extra git call. The check's read inside `_run` did not pass on the caller's `ending` (the wall: 1 second; default: 10), so a stuck read was ended with 10-second steps. The look took 15.0 s on the hosted machine, against its limit of 6. Now the read gets the caller's `ending`, and its time comes out of the caller's `timeout` (2 tests). Simulated on Linux: 15.0 s before, 3.0 s after. It passes on the hosted run. No limit was raised.
- **Also fixed:** the copied copy's `.git` pointer is rewritten in place. Git for Windows hides `.git`, and Windows refuses to make a hidden file anew.
- **Linux, run:** plants `1272 passed, 17 xfailed`; `test_worker_wall.py` and `test_session_copies.py` 55 passed; the five history files: no failure outside the baseline (6 of its 13 fail); `ruff` clean; engine check prints nothing.
- **S5 point:** `_as_judged` after `init` is gone. A folder with no `.git` costs one settings read more (table: 9 to 10), not one per git (a test).
- **Decision 24:** in `_kept`'s "no history" branch, before `init`, any entry Windows or git could take for `.git` (folder, file, link or junction; any capitals, a trailing dot or space, `GIT~1`) is refused with `_NOT_OURS`, the Owner's sentence. Refused, nothing run, `.git` left as it was: finding 8's four plants (only `config` with hooks, only `hooks/`, an empty `.git`, a `.git` file pointing elsewhere), S5's two, 12 spellings, a link. Controls: plain `init` runs the first two's programs; an empty `.git` starts nothing, and plain git refuses the pointer by itself. `_kept`'s `rev-parse` still runs first; it runs no hook (read). On Windows `GIT~1` may be another entry's short name (`g it`): refused too, never let through.
- **Callers of `ensure_history` (read):** `/folders/history/start` and `/sessions/copies/make` give the words as a 422 through `_refusals()`, no retry; Save and share shows them. The new Session's copy (`chat/AsksFirst.tsx:343`) catches every error and shows "The copy could not be made. Try again.": the words are lost and it invites a retry that is refused again. App code, so not changed: for the orchestrator.
- **Still open of finding 8:** nothing known through `ensure_history`. A `.git` git takes for a history goes through `_kept`'s judging, as before. **Today's problem:** solved. **The next change:** easier: one check, one sentence, before any git.
- **For the Owner's run:** `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider`. Expected: `1168 passed, 104 skipped, 17 xfailed`.

**After review 286** (30 November 2026, worker, Opus 5.5). Head `c7d14d37b8`, `main` merged; one commit per fix (`9e7ed40eba`, `752e1dfc1d`, `bb1ae9eff6`, `c7d14d37b8`). **Windows: not run.** Hosted run 46334561598 started no job: GitHub said "recent account payments have failed or your spending limit needs to be increased". That is the Owner's billing.
- **Finding 2:** `_kept`'s one read also asks `--absolute-git-dir` (no git more). The answer must be the folder's own `.git`, a real folder (not a link or junction), as the same folder on the disk (`samefile`). A copy passes only with the place `history_copies._copy` found by `_admin` (`save(…, admin=)`); history_copies is the only caller that saves in a copy. Run: 5 calls refused, the other history's branch unchanged, a link refused. Control: plain git commits this folder's files onto the other history's branch. Words proposed for the Owner: "This folder's `.git` leads to a history kept in another folder. Joyfillia only keeps the history of a Workspace's own folder."
- **What it costs:** a Workspace that is itself a worktree of another history is refused (before, its saves went into that history). `keep_out`'s branch for one is gone (table: 3 git calls to 1). A copy still gets "…itself a copy…" (`_a_copy`). Three test helpers that saved straight into a copy now pass its place.
- **Finding 3:** the three keys join `UNSAFE_SETTINGS` and the hidden save's list, whose calls opened them too (`diff.orderFile=` cannot be emptied: git stops). The search, run: 17 settings that name a path, each set to a FIFO, every call of the table. Only these three were opened. Not opened: `commit.template` (`-m`), `gpg.ssh.allowedSignersFile`, `gpg.ssh.revocationFile`, `user.signingKey`, `blame.ignoreRevsFile`, `init.templateDir`, `http.cookieFile`, `http.sslCAInfo`, `http.sslCert` (no remote in the table), `trace2.*` (not read from a folder), `core.notesRef`, `notes.displayRef`. Tests: 30 cells and 3 controls, skipped on Windows (no FIFO).
- **Also found (run), not fixed:** a FIFO in the folder itself named `.gitignore` or `.gitattributes` holds `status` and `add` until the limit; one named `.mailmap` holds `log`. Not a setting. `-c log.mailmap=false` in `_careful` would close `.mailmap` (the saves list prints `%an`, which no mailmap changes); the other two need git at Low.
- **Finding 4:** `ensure_history` tells the cases apart by files, never by git. A real `.git` folder with `HEAD`, `objects` and `refs` gets `_UNREADABLE`, the orchestrator's interim sentence; anything else gets the Owner's sentence word for word. No pointer is followed (it could name a server), and removing a `.git` file or link takes no save away. Run: `reftable-v9` and format 2 refused with the interim sentence, `.git` untouched. Control: plain git cannot read them, and their objects are there. Proposed for the Owner: "This folder's history could not be read by the git on this computer: it may be newer, or damaged. Nothing was changed."
- **`log.showSignature=false`** is in `_careful`; the one pin in `_chain_versions` is now that. Run: `saves()` with a signed save and the setting on starts no `gpg`. Control: plain `git log` starts the stand-in. The app's git does not pin it: written in `ONLY_IN_THE_ADD_ON`, for the orchestrator.
- **Finding 1, the add-on's git at Low (read: 277's Approach, answer 6; `low.py`):** each git through `low.start_low` in the engine's process, with pipes. **Could move:** the reads, `save`, and the copies' git, all inside the Workspace, which `label_low` covers. **Cannot:** `share` and `get_latest` (the Owner's sign-in must not reach Low), and the hidden save and undo (their private index sits in the data folder and the engine's temp, both shut to Low). **Breaks:** dubious ownership above Medium (`safe.directory` through the environment, as `_trust_own_repository`), and no change on systems without Low.
- **Finding 5 (read on the web, not run):** `GIT_NO_LAZY_FETCH` first comes in git 2.45.0 (its release notes' drafts). An older git ignores it and nothing checks the version, so a folder with a promisor remote could make the hidden save's git fetch over https or from a folder (ssh, ext and fd are off).
- **Your two plants under load (read):** a cell's git has the add-on's limit (30 or 120 s), and reaching it is a refusal, which passes; so a cell fails only when a program ran or an unexpected error came. A control's plain git has 60 s, which heavy load could reach. Without their failing text I cannot say which.
- **Linux, run:** plants `1319 passed, 17 xfailed`; the five history files: no failure outside the baseline; ruff clean; engine check prints nothing. Each new test fails without its fix (run).
- **Flaky, the same before these changes (run, 3 rounds each):** two `test_session_copies` tests (the folder byte for byte; refused while a call runs), and `test_team_api`'s clash tests (7 or 8 of 77 fail each run, different names, with the merge stopping part-way).
- **Your Windows run's two failed controls (30 November):** not state from an earlier cell, but the clock. `_status_control` fired a hook only when `status` rewrote the index, which it did only if the files and the index shared a tick of the clock; a slow run broke that (run (Linux): a 1.2 s gap, never fired; none, always). Now a clean file whose time no longer matches makes `status` write the index every time. Test: four status-only controls with the index's time moved on (failed before, pass now); all 48 controls pass with `base()` slowed by 1.1 s (run, not kept). A control that fails now prints what plain git read (names, no values). Expected on Windows: `1184 passed, 139 skipped, 17 xfailed`.
- **Today's problem:** findings 2, 3 and 4 and the signature are closed on Linux; Windows is not run. **The next change:** easier: one rule decides where a history may be kept (`_kept_in`), and the words tell a real history from an empty `.git`.

## Verification

**30 November 2026, the orchestrator, on the Owner's computer, head `89d8e906d7`** (the Report and the last code are on the worker's branch; this section is written on `main` before the merge).

- **The plants file here:** `pytest joybot-engine/tests/test_history_plants.py`: 1,166 passed, 104 skipped, 17 expected failures, **2 failed**, in 20 min 35 s, while other work ran on this computer. The two (`test_held[uploadpack_packobjectshook-keep_folders_version]`, `test_control[hook_worktree_config_true]`) run alone: 2 passed in 8.6 s. Taken as load, not as a fault: the hosted Windows run 46315543054 had none failing in this file (the worker's reading; its failing names against `main`'s list read by me on run 46309385613, not again on this one).
- **The diff since my last read (`5a1cd035d7`):** `history.py` only, 24 lines: the refusal of a `.git` Joyfillia did not make sits before `init`, with the Owner's sentence word for word in one constant; `_as_judged` after `init` is gone, so the next git judges. Tests: 144 lines added, one skip added (a computer that lets no program make a link). Nothing outside the add-on, its tests and this brief. The engine check prints nothing.
- **Open, by my read:** between the look for a `.git` and `init` there is a moment in which one can be planted; review 286 is asked to weigh it.
- **Not yet:** the review by another model (brief 286), the real app (Save and share on a folder with a planted `.git`: the sentence shown), the merge. `VERSION` is 155 on this branch and on 277's; the second to merge takes 156.

30 November 2026, the orchestrator, second run, before the merge. All on the Owner's computer (Windows 11).

- **The plants file on the branch's head (`e4d9b41bda`):** `pytest joybot-engine/tests/test_history_plants.py`: **1,184 passed, 139 skipped, 17 expected failures, 0 failed**, in 17 min 10 s. The two controls that failed in the run before (the clock) pass.
- **The touched test files on `main` merged with the branch (local merge):** seven files (`test_history.py`, `test_history_copies.py`, `test_history_online.py`, `test_session_copies.py`, `test_tool_lines.py`, `test_worker_wall.py`, `test_folder_history.py`): 1,177 passed, 3 skipped, **3 failed**, in 19 min 29 s. The three, all in `test_history_copies.py`, fail every time with the branch and pass on `main`: they save in a copy by calling `history.save` without the copy's place, which review 286's fix now refuses ("leads to a history kept in another folder"). Two of them run only on Windows, so the builder's Linux run could not show them. The add-on's own saves in a copy all pass the place (`history_copies.py`, read by me), so the product is right and the tests were behind: I gave the two calls the copy's place, as the builder had done for the others (2 lines, mine). After it: `test_history_copies.py` 62 passed. The whole of the add-on's tests (over two hours) was not run: the Owner's ruling of 30 November.
- **The engine check** on the merged state prints nothing. `main` had not touched the add-on since the branch left it.
- **The real app** (the second app, its own data, on `main` merged with the branch; the scratch Workspace "Evening cakes", which had no history). I put a `.git` folder in its folder holding only a settings file that names three programs, each of which would write a line into a marks file:
  - Files, "See what changed", "Start keeping its history": the view says in red "This folder already holds the start of a history Joyfillia did not make. Remove its `.git` folder, then try again." The marks file was not made; the `.git` folder was left as I put it.
  - A new Session, the chip "In the folder", "On a copy": the same sentence beside the chip, as an alert; the chip stays on "In the folder". No marks file. This is also the first sight on the real app of the copy chip's fix (`183f9cd201`): before it the chip said "The copy could not be made. Try again."
  - With my `.git` removed: "On a copy" says "This folder had no history, so Joyfillia started one to make the copy." and the copy is made; back to "In the folder" drops it.
  - Pictures kept outside the repository (the second app's shots, `279-c`, `279-h`).
- **Seen, for the Owner's words:** the sentence shows the two marks around `.git` as typed (the screen does not draw them as code). It joins his open answer on 279's sentences.
- **Not walked on the real app:** the sentence for a `.git` that leads elsewhere, the one for an unreadable history, a worktree, sharing online. They are covered by the plants file only.
- **Merged to `main`.** `VERSION` 155. 277 takes 156.

