# 017: security review of 015, Get the latest and Share them

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It talks to the folder's online copy over the network with the Owner's own git sign-in
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 015's code before it reaches `main`. Look for any way that a screen, an Agent or a folder's content makes Joyfillia:

- send more than the current branch, or send to a place other than the folder's own online copy
- leave the folder half-merged, or overwrite unsaved work
- hang
- run a program a folder names
- show or log a password, key or token
- share without the Owner's own press

The work is on the local branch `room/015-get-the-latest-and-share-builder-opu-cieb`, with the report at `a8d166b36b`. Read it with git (`git show`, `git diff origin/main...a8d166b36b`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/015-get-the-latest-and-share.md`: the brief, its threat note, its approach and its report
- `docs/decisions/ledger.md`, 21 November 2026: the ruling on the doors' trust in the app's sign-in
- `joybot-engine/addon/joybot/history_online.py`, whole, and how it uses `history.py` and `history_copies.py`
- The doors under `/folders/history/online/` in `dashboard/plugin_api.py`
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx` and `history.ts`

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **What is sent:**
  - a push with a refspec, `--all`, `--mirror` or `--tags` brought in by settings: `remote.*.push`, `push.followTags`, `remote.*.mirror`
  - a branch whose upstream is another remote or another branch
  - a detached `HEAD`
  - a branch name that starts with `-`
- **Where it goes:**
  - `url.*.insteadOf` and `pushInsteadOf`, also in an included config or the global config
  - `remote.*.url` with `ext::`, `fd::`, `file://` or a path to another folder
  - `remote.*.vcs`, `remote.*.receivepack` and `uploadpack`
  - `core.sshCommand`, `GIT_SSH` and `credential.helper` with `!`
  - `http.proxy`, and a proxy from the environment
- **Getting the latest:**
  - unsaved and ignored files in the way
  - a clash
  - a forced update on the online copy
  - a failure part-way
  - a time limit hit part-way
- **Hangs:**
  - a sign-in prompt, from the terminal or a window
  - a server that never answers
  - the Windows launcher, and whether the whole process tree is ended
- **Secrets:** a token in a remote's address or in git's output, and whether it ever reaches a message, a log or the screen.
- **The doors:**
  - the 401 without the app's sign-in
  - the input checks
  - whether an Agent's own `git push` still gets its card
- **Ordinary work refused by mistake:** an ordinary GitHub-style remote over https or ssh with the Owner's existing sign-in; a single `pushurl`.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print the first file's contents.
2. Put Git's own bash first on the PATH if `bash` resolves to WSL.
3. `. .\activate.ps1`

Another worker runs tests on this computer: run only single test files, never the full suite or `test:ui`.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first. Each finding gives:

- where it is (file and line)
- what goes wrong
- how it was shown (a trial that was run, or a reading, said which)
- how sure you are

Then a table with one row per heading in "Constraints", saying what was found or "none found".

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

Brief 017 review of the 015 branch (reviewed at `a8d166b36b`): one finding blocks, two should be fixed before `main`, and the rest are notes. I read the code and ran trials against bare repositories in temporary folders. I did not run the 49 add-on tests or the 1094 vitest tests. The full suite is forbidden here, and the single file needs the branch checked out over my tree. The 2 Windows-only skips are legitimate and would run on this machine. I edited nothing and did not write to the brief's "Report".

#### Findings, most serious first

1. **Blocks. A remote that is a local path, `file://` or `\\server\share` is accepted, and the repository it names runs its hooks on Share.**
   - **Where:** `history_online.py:95-100` (`_refuse_elsewhere` only refuses `-`, `!`, `::`), then `:129` (`_run_reaching`).
   - **What goes wrong:** the folder's remote url is a bare repository inside the folder, for example `./.cache.git`, with hooks in it. When the Owner presses Share, git runs that repository's `pre-receive`, `update` and `post-receive`. The `-c core.hooksPath=` setting does not reach a local push's child process. That is outside the guard: `history_watch` only watches repositories named `.git`, and its first look records an existing url as the baseline. The same applies to a folder that arrives with its `.git` already configured.
   - **How shown:** trial. Share returned `{'shared': 1}` and the hooks wrote a marker file: `pre-receive`, `update`, `reference-transaction`, `post-receive`, `post-update`. A `\\127.0.0.1\nope\x.git` url was not refused either. It reached the network stack and failed in 0.5 s, so on Windows a UNC remote can start an SMB sign-in towards a host the folder names. I did not test the SMB leak itself, only that the address is accepted.
   - **Brief line failed:** "run a program a folder names", and "`remote.*.url` with … `file://` or a path to another folder".
   - **Sure:** certain for the hooks. Likely for the SMB leak.

2. **Should fix. A sign-in window from the Owner's credential helper blocks the call for the full 120 s and is reported wrongly.**
   - **Where:** `history_online.py:132-133`. Only `GIT_TERMINAL_PROMPT=0` is set; `GCM_INTERACTIVE=never` is not.
   - **What goes wrong:** this machine has Git Credential Manager as the system helper (`credential.helper=manager`, v2.7.3). Against an https remote that answers 401, the call waited out the whole limit, and the folder stayed held by `one_at_a_time`. The Owner then sees "took too long" rather than the sign-in sentence. The builder's report lists this as a known risk.
   - **How shown:** trial against a local 401 server with the limit set to 25 s. It ended at 25.7 s with "took too long". With `GCM_INTERACTIVE=never` set, it ended at 1.8 s with the correct sign-in sentence.
   - **Brief line failed:** "A sign-in prompt can never hang the call … from the terminal or a window".
   - **Sure:** certain.

3. **Should fix. Share pushes to whatever branch `branch.<b>.merge` names, and the guard does not hold that setting.**
   - **Where:** `history_online.py:202-205`. `history_watch.ALLOWED` lists `branch.*.merge`.
   - **What goes wrong:** an Agent can change which branch of the online copy Share lands on, for example `main`, without a card. It is a fast-forward only, so nothing is destroyed. But the Owner never chose that branch, and the screen shows no branch name.
   - **How shown:** trial. Branch `feature` with merge set to `refs/heads/main` pushed to the bare repository's `main`.
   - **Brief line failed:** "send … to a place other than the folder's own online copy" and "a branch whose upstream is … another branch".
   - **Sure:** certain that it happens. Whether it counts as a fault depends on the Owner's view of "the branch it follows".

4. **Should fix. `branch.<b>.pushRemote` and `remote.pushDefault` are ignored; Share always pushes to the remote the branch pulls from.**
   - **Where:** `history_online.py:188-205`.
   - **What goes wrong:** in a fork setup, where the branch follows `upstream` and pushes to `fork`, Share pushes to `upstream`. That is the wrong place, or a confusing "sign-in" error if the Owner has no rights there.
   - **How shown:** trial. With `pushRemote` set to a second bare repository, the push went to the followed remote and the "fork" repository stayed empty.
   - **Sure:** certain. How common the setup is among these Owners is unsure.

5. **Note. Pinning `core.sshCommand=ssh -o BatchMode=yes` replaces the Owner's own ssh setup.**
   - **Where:** `history_online.py:47`.
   - **What goes wrong:**
     - An Owner whose global `core.sshCommand` names a key (`-i …`) or a specific ssh program has it silently dropped; `-c` beats global config, which is how git resolves it. Share and Get the latest then fail with "did not accept your sign-in", and nothing the Owner does fixes it.
     - First contact with a new ssh host also fails under BatchMode, with the "could not be reached" sentence.
   - **How shown:** reading. The builder's report also flags the override as a risk.
   - **Sure:** likely.

6. **Note. A push the server declines is described as unreachable.**
   - **Where:** `history_online.py:160`. It matches `\t[rejected]` only, so `[remote rejected]` (a protected branch, a server hook) falls through to "could not be reached… try again".
   - **How shown:** reading.
   - **Sure:** likely.

7. **Note. Ordinary settings are refused with no way to tell which one.**
   - **Where:** `history_online.py:41-42, 58-61`.
   - **What goes wrong:** a local `http.postBuffer` or a local `url.*.insteadOf` makes the online copy unusable. The message names no setting, and a non-technical Owner cannot act on "until they are removed".
   - **How shown:** trial, both refused.
   - **Sure:** certain. It fails closed by design, so this is only friction.

8. **Note. An online copy rewritten with unrelated history is a dead end.**
   - **Where:** `history_online.py:209-228`, `:199-201`.
   - **What goes wrong:** Get the latest gives "try again", Share gives "Get the latest first", for ever. No data is lost.
   - **How shown:** trial.
   - **Sure:** certain.

9. **Note. The cleanup after a timeout has two unbounded steps.**
   - **Where:** `history_online.py:120` and `:148`.
   - **What goes wrong:** the `taskkill` call can raise `TimeoutExpired`, which is not caught. The `started.communicate()` after the kill has no timeout, so an orphan that still holds the pipe would hang the call.
   - **How shown:** reading only. In both of my hang trials (http and ssh) the helper processes were gone afterwards.
   - **Sure:** unsure. I could not trigger either.

10. **Note. Share is the first Owner door that leaves the computer, and its only protection is the engine's token.**
    - **Where:** `plugin_api.py:480`.
    - **What goes wrong:** a program an Agent writes that obtains the token can push with no Approvals card. The card exists only for the Agent's own `git push`. The builder records the same-user limit; what is new is that this door now sends data out.
    - **How shown:** reading `hermes_cli/web_server.py:459-478`. A call with no token gets 401, and none of the new doors is on the public list.
    - **Sure:** unsure how reachable the token is.

11. **Note. Test gap.** Nothing in `test_history_online.py` tries a path, `file://` or UNC remote with hooks (finding 1), a credential-helper window (finding 2), or a `merge` or `pushRemote` that differs from the current branch (findings 3 and 4). The only skips are the two Windows-only tests, which run on this machine. No existing test was changed apart from one import line, and `v0.23.1` engine diff printed nothing.

#### One row per heading in "Constraints"

| Heading | Found |
|---|---|
| What is sent | Nothing extra is sent. `remote.*.push` of `+refs/*:refs/*`, `push.followTags`, `push.default=matching` and `push.recurseSubmodules` set locally left only `refs/heads/main` on the bare repository. A tag and another branch stayed local. A detached `HEAD` gives "no online copy". `branch.*.merge` and `pushRemote` are findings 3 and 4. A branch name starting with `-` I read as safe: the `refs/heads/` prefix and `--` guard it; not run. |
| Where it goes | Finding 1: path, `file://` and UNC remotes are not refused. `url.*.insteadOf` and `http.*` set locally are refused (trial). `ext::` and `::` I read as refused; not run. A single `pushurl` is honoured and the push went to it (trial), as the brief wants. `vcs`, `mirror`, `proxy`, `receivepack` and `uploadpack` I read as refused; not run. `core.sshCommand` is refused by the `_kept` check. I did not test a proxy from the environment. It belongs to the Owner and is passed through. |
| Getting the latest | Unsaved edits: refused, file kept (trial). An ignored file in the way: refused, file intact (trial). A clash: nothing written, both versions returned (trial). A rewritten online history: finding 8, no overwrite. A failure part-way: I read `_write`, `_put_back` and `update-ref` and did not run them. A time limit mid-fetch changes only `refs/remotes`. |
| Hangs | A silent server on http and on ssh: ended at the limit, with `git-remote-http` and `ssh.exe` gone afterwards (trial, Windows). A 401 with Git Credential Manager: hangs the full limit (finding 2). ssh is BatchMode, so no terminal or window prompt. Cleanup edge cases: finding 9. |
| Secrets | No url, stderr or stdout reaches a message; all errors are fixed sentences. The command line holds the remote's name, not its url. I found no logging in the module. Not tested with a real token in the url. |
| The doors | 401 without the app's sign-in, by reading the engine's middleware. I did not run the test. Input checks go through `_folder_of`, and there is no free-text input. `outside.py` is untouched, so an Agent's own `git push` still gets its card. Finding 10. |
| Ordinary work refused by mistake | https, ssh and scp-style addresses, and a single `pushurl`, were not refused (trial). Refused: local `http.postBuffer` and local `insteadOf` (finding 7), a remote with two urls (by design), and, by the existing `UNSAFE_SETTINGS` list, any local `core.sshCommand` or `credential.*`. Finding 5 covers the global `core.sshCommand`. |

My trial folders are left in the temp folder (`trial-*`, `rev017`, `t17`).

## Verification

21 November 2026, orchestrator: findings 1 to 4 rest on trials against bare repositories; 015 is sent back once with findings 1 to 7 and 9; the address rule is a ruling.
