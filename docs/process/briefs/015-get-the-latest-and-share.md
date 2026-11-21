# 015: Get the latest, and Share them (stage 3, phase 3, second part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It talks to the folder's online copy over the network with the Owner's own git sign-in
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

In Save and share (JF-11), a Workspace whose folder has an online copy gets two buttons:

- **"Get the latest":** brings in what others shared.
- **"Share them":** sends the saves that are only on this computer.

Only the Owner's own press shares. An Agent that runs `git push` already gets a card on Approvals (`outside.py`, around line 456), and that stays as it is.

## Read first

- `docs/plan/stage-3-design.md`, item 6
- `design/screens/JF-11-save-and-share.png`: approved and locked; match it
- `docs/process/briefs/008-save-and-share-panel.md`, "Verification", and the ledger ruling on its feet: this job moves the foot below the card, as drawn
- `joybot-engine/addon/joybot/history.py`, whole: the careful runner, the link check, `saves` with "Only here" and "Shared"
- `joybot-engine/addon/joybot/history_copies.py`: how a merge is worked out without writing, a clash is returned, and a failure is rolled back. Getting the latest needs the same care
- `docs/process/briefs/006-review-history-of-a-folder.md`, `013-review-copies-and-merge.md`, `009-review-guard-the-folders-history.md`, "Report": what the reviews of this ground found
- `joybot-engine/addon/joybot/dashboard/plugin_api.py`: the doors under `/folders/history/`, and how a door is protected from being called by anything but the app
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx` and `history.ts`, with their tests

## In scope

- `history.py`, or a new `history_online.py` beside it (your choice; say which in the approach)
- New doors under `/folders/history/online/...`
- `SaveAndShare.tsx` and `history.ts`, the words in `i18n/en/`, and the tests for all of these
- `joybot-engine/addon/joybot/VERSION`: raise it to 61 (014 takes 60)
- "Approach" and "Report" in this file

## Not in scope

- "Ask for a review". It needs an account on a code-hosting site and comes with stage 5's accounts (ledger, 21 November 2026). Do not show it.
- "Save, merge and close all": phase 4.
- The guard's rules.
- The engine's folders, the engine's app outside the plugin.
- Existing tests: add, do not change.
- CI config, lint and type rules, the locked drawings.

## Constraints

- **The online copy** is the folder's own remote, the one its current branch follows. With no remote, or no followed branch, neither button shows, and nothing says "online".
- **Get the latest:**
  - Fetch, then bring the followed branch in.
  - Work it out first without writing, as the copy merge does.
  - If unsaved changes are in the way, or there is a clash, stop with the folder exactly as it was. Say so in one sentence, and on a clash give both versions as the copy merge does.
  - Never leave a half-done state.
  - A clean bring-in that only moves forward needs no save. One that joins two lines of work makes a save with a plain line.
- **Share them:**
  - Push the current branch to its followed branch, and nothing else: no force, no tags, no other branches.
  - If the online copy has moved on, say "Get the latest first" and push nothing.
  - After it, those saves show "Shared".
- **Who can press.** Both doors answer only the app's own calls. In the approach, say how a door is kept from an Agent's terminal (for example, a `curl` to the dashboard), and prove it with a test. If no protection exists today, stop and report.
- **Sign-in.** The Owner's own git sign-in is used as it is. A sign-in prompt can never hang the call: no terminal prompt, and a time limit. A failure to sign in is one plain sentence. No password, key or token is read, printed, logged or stored.
- **Settings and hooks.** Every git call follows `history.py`'s careful rules. The network calls add only what they need. `remote.*.url` and `pushurl` are read from the folder's own settings; a `url.*.insteadOf` or a `remote.*.url` that runs a program (`ext::`, a `!` command) is refused.
- **The foot** sits below the white card, on the glass, as drawn: "N saves are only on this computer", and "Share them" on the right.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

  Other workers run tests on this computer: never run the full `test:ui`.

## Threat note

What could go wrong:

- A push sends more than the current branch: tags, other branches, or a force.
- A push or fetch goes to a place the folder's settings were changed to point at: `insteadOf`, `pushurl`, `ext::`.
- Get the latest leaves a half-done merge, or overwrites unsaved work.
- A sign-in prompt hangs the app.
- A key or token appears in a log or an error.
- An Agent calls the share door itself and so skips Approval.

The tests use a bare repository in a temporary folder as the online copy, and must show that none of these happens.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours, with a test for each line of the threat note.
2. From `apps/desktop`:
   - `pnpm run typecheck` passes.
   - `pnpm run lint` shows no error.
   - `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of: the buttons hidden with no online copy; Share pressed; "Get the latest first"; a clash on Get the latest; the foot below the card.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look on the real app is checked by the orchestrator, beside JF-11, with a bare repository on this computer as the online copy.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 21 November 2026 by the builder. **Two things need a yes first: Q1 and Q2 at the foot.**

**Where the code goes.** A new `joybot-engine/addon/joybot/history_online.py`, beside `history.py`. It runs every git call through `history._run` with its careful settings, and reuses the merge helpers of `history_copies.py` without editing that file: `_what_changes`, `_in_the_way`, `_in_use`, `_write` (with its put-back), `_clashes`, `_new_enough`, `_refuse_merge_rules`. `history.py` and `history_copies.py` are not changed. `saves` keeps its meaning: an existing test expects `online: true` for any remote, followed or not.

**Three new doors** in `plugin_api.py`, each built like the copy doors (`_store`, `_refusals`, `_folder_of`):
- `/folders/history/online/status`: `{online}`. True only when the current branch follows a branch of a named remote (`branch.<b>.remote` is not `.`, and `branch.<b>.merge` is set). It reads only; no network.
- `/folders/history/online/get-latest`: `{brought_in, saved, clash}`.
- `/folders/history/online/share`: `{shared}`, the number of saves sent.
The two that change things hold the folder with `one_at_a_time`.

**Who can press: the protection exists, and it is the engine's.** Every `/api/plugins/` call passes the engine's `auth_middleware` (`hermes_cli/web_server.py:459`). It answers 401 unless the call carries the app's session token, or the app's one-use ticket (`dashboard_auth/native_http.py`). Seen today on this computer, on the running engine, without reading any secret:
- `curl` to `/api/plugins/joybot/folders/history/changes` with no token got **401**.
- `GET /` got **404**, with no token in the page.
- `host-desktop-serve.token` does not exist in the engine's lock folder.

The test: a new `joybot-engine/tests/test_history_online.py` mounts the joybot router on the engine's own `hermes_cli.web_server.app`. A POST to the share door with no token, and with a wrong one, gets 401, and the bare repository is unchanged. With the right token, the same call shares. If the engine's app will not load inside our tests, I stop and report rather than test a copy of the middleware.

**Known limit, for the record and not fixed here (it is the engine's).** The engine's own comments say two things:
- A dashboard started in a mode that serves the token on `GET /` gives it to any program on this computer.
- The ticket socket is owner-only, so it is open to any program running as the same Windows user.

An Agent's terminal runs as that user, and a program the Agent writes is not read by the guard. So the doors hold against a `curl` from the terminal, but not against a determined program. Every Owner door today has the same limit: Save, Undo all, throw a copy away, and answering a card. I will add it to known issues only if the orchestrator wants that.

**Settings refused before any network call**, beyond `UNSAFE_SETTINGS`. Read as text from the folder's own `--local` and `--worktree` settings:
- `url.*.insteadof` and `url.*.pushinsteadof`.
- `remote.*.vcs`: it runs a helper program.
- `remote.*.mirror`.
- `remote.*.proxy` and every `http.*`: a proxy, turning off the certificate check, or an extra header could take the Owner's sign-in somewhere else.
- A `remote.<r>.url` or `pushurl` that starts with `-`, has `::` in it (`ext::`, `fd::` or any helper), or starts with `!`.

Every network call also adds only:
- `-c protocol.ext.allow=never -c protocol.fd.allow=never`
- `-c core.sshCommand="ssh -o BatchMode=yes"`: today `_careful` sets `false`, which would make every ssh remote fail. BatchMode means ssh never asks for a password.
- `-c gc.auto=0 -c maintenance.auto=false`
- the environment of `_run`: `GIT_TERMINAL_PROMPT=0`, with no `GIT_DIR` and the like.
- `_SLOW` (120 s) as the time limit.

**Get the latest:**
1. `fetch --no-tags --recurse-submodules=no <remote> +refs/heads/<b>:refs/remotes/<remote>/<b>`. This changes only the remote-tracking ref, never the folder's files.
2. Already in: `{brought_in: 0}`.
3. Any unsaved change, checked after the fetch: "This folder has unsaved changes. Save or undo them first, then get the latest." Nothing written.
4. Only forward: `_in_the_way`, `_in_use`, `_write(old, theirs)`, then `update-ref HEAD theirs old`. No save is made.
5. Two lines of work: worked out with `merge-tree` exactly as `merge_copy` does: no attributes read, `rerere` off. On a clash nothing is written, and it returns `clash: [{path, here, online}]`, both versions as `_clashes` gives them. When clean: `commit-tree` with both parents and the line "Brought in the latest from the online copy", then written as above.
6. A failure part-way puts the folder back (`_write`/`_put_back`). The check is that HEAD, the index and every file are byte for byte as before.

**Share them:**
1. No save only here: `{shared: 0}`.
2. If the remote-tracking ref is not an ancestor of HEAD, the answer is "The online copy has newer saves. Get the latest first." Nothing is sent.
3. Otherwise: `push --porcelain --no-follow-tags --recurse-submodules=no --no-verify --no-signed <remote> refs/heads/<b>:refs/heads/<merge-b>`. No `+`, so there is no force. One refspec only: no tags, no other branch.
4. A rejection because the online copy moved on in the meantime gives the same "Get the latest first".
5. Afterwards the saves show "Shared": push updates the remote-tracking ref, and `saves` reads `--not --remotes`.

**What git says is never shown.** stderr is read to sort a failure, then dropped. It can hold a URL with a name and token in it. Two sentences:
- Sign-in, matched on `Authentication failed`, `could not read Username`, `terminal prompts disabled` or `Permission denied`: "The online copy did not accept your sign-in. Sign in to it with git on this computer, then try again."
- Anything else: "The online copy could not be reached. Nothing was changed; try again."

A timeout gives the existing "took too long" sentence.

**The screen** (`SaveAndShare.tsx`, `history.ts`, `i18n/en/shell.ts`):
- `historyApi` gets `onlineStatus`, `getLatest` and `share`. Status is read every 4 s like the rest.
- With `online: false`, neither button exists.
- "Get the latest" sits in the panel's heading row, as drawn. The foot sits below the white card, on the glass: the dot, "N saves are only on this computer", and "Share them" on the right. "Share them" shows only when online and the count is over 0. "Back to the files" stays in the foot: existing tests use it, and I put it left of "Share them".
- A refusal is the one-sentence alert that is already there. A clash adds the sentence and "Show me both", which opens the existing `Dialog` with each clashing file's two versions, "On this computer" and "Online", as plain text.
- "Ask for a review" is not shown.

**Order of slices**, each a failing test first:
1. status and the settings refusals.
2. share: sends one branch only, no tags, no force, "Get the latest first", then "Shared".
3. get-latest: forward only, two lines of work, unsaved work, a clash, and the put-back.
4. sign-in: no prompt, the time limit, no token in any message.
5. the doors, and the 401 test.
6. `history.ts`.
7. the screen: hidden with no online copy, Share pressed, "Get the latest first", the clash, the foot below the card.
8. VERSION to 61.

Every line of the threat note gets a test against a bare repository in `tmp_path`:
- a tag and a second branch are not on the bare repository after Share.
- a rewritten line of work is refused, and the bare repository's ref is unchanged.
- `insteadOf`, `pushurl` to elsewhere, `ext::` and `remote.*.vcs` are refused, and nothing reaches the decoy bare repository.
- unsaved work and a clash: the folder is unchanged.
- an https remote to a closed local port, with a fake `user:token@` in its URL: the call ends within the limit, and the token is in no message.
- an Agent's call: the 401 test.

**Risks:**
- Git Credential Manager may open its own sign-in window, which is the Owner's sign-in used as it is. It cannot hang the call past 120 s, but its window may outlive the killed git.
- Pinning `core.sshCommand` replaces a `core.sshCommand` the Owner set for the whole computer, if any.
- Loading the engine's app in our tests may be slow or need set-up. If it fails I stop (above).

**The check:** "Done when" 1 to 3, then the fast loop.

**Q1. A file outside "In scope".** The white card and the heading row are drawn by `shell/ToolPanel.tsx`, which is not listed. The foot cannot sit below the card, and "Get the latest" cannot sit in the heading, without touching it. I propose a small change: ToolPanel gives two empty places, one in the heading and one below the card, through a React context. SaveAndShare draws its button and its foot into them with `createPortal`. When there is no such place, as in its own tests, it draws them where they are now. Tests are added to `ToolPanel.test.tsx` and none are changed. The Files tool's own foot ("N files changed") stays in the card. Yes?

**Q2. Something not drawn.** The clash's "Show me both" dialog is not on JF-11. It is plain: the existing `Dialog`, one block per file, two read-only texts. Is that acceptable, or should the clash show only the sentence with the files named, until a drawing exists?

## Report

Builder, 21 November 2026. Commits `856ff45bfa` (the work) and `c5f3273d11` (one test without `document`).

**What was built.**
- `history_online.py`: `status`, `get_latest` and `share`, as in the approach.
- The three doors under `/folders/history/online/`.
- In `history.ts`: `onlineStatus`, `getLatest` and `share`.
- In Save and share: "Get the latest" in the heading, and the foot below the card, which holds the count, "Back to the files" and "Share them". A clash is one sentence naming the files.
- `ToolPanel.tsx`: two places (Q1). Its own status foot steps aside while Save and share is open.
- VERSION is 61.

**Tests added.**
- `test_history_online.py`, 49 tests. Every line of the threat note is tested against a bare repository: tags, other branches and force are never sent; `insteadOf`, `pushurl`, `ext::`, `fd::`, a helper, a proxy, `http.*` and a leading `-` or `!` are refused; unsaved work, a clash and a part-way failure leave the folder as it was; a silent online copy cannot hang the call; a refused sign-in gives one sentence with no token; the 401 test runs on the engine's own app.
- `SaveAndShare.test.tsx` (7), `history.test.ts` (1), new `ToolPanel.places.test.tsx` (2).
- No existing test was changed. The only edited line is the import line in `SaveAndShare.test.tsx`.

**Checks run (last lines).**
- Add-on suite: `2024 passed, 2 skipped in 699.83s`. Afterwards the online tests alone, after lint-only edits: `49 passed`.
- `pnpm run typecheck`: exit 0. `pnpm run lint`: `380 problems (0 errors, 380 warnings)`, the baseline.
- `vitest … src/plugins/joybot`: `Test Files 72 passed (72)`, `Tests 1094 passed (1094)`.
- Engine check: printed nothing.
- Not run: the full `test:ui` (forbidden here), and the real app (the orchestrator's check).

**Differs from the approach.**
- The time limit now ends the whole tree of git processes (`_run_reaching`, `taskkill /T`). On Windows, `git` is a launcher. Ending only the launcher left git and its helper holding the output, and the call hung. The hang test caught it.
- A remote with more than one address is refused: two pushurls would push to both. A single plain `pushurl` is honoured, as the brief reads.
- The 401 test treats the add-on as enabled (the engine's separate consent gate). The sign-in check under test is not touched.

**Not done.** "Ask for a review" and "Show me both" are not built (Q2). After a successful Get the latest or Share nothing is said: the lists update.

**Surprising.**
- `history._run` has the same Windows hang on its own time limit. It is not fixed here.
- Known limit (approach): a program an Agent writes can reach the engine's credentials as the same Windows user.
- Running Prettier rewrapped existing lines. I restored my six files and applied my edits again, without Prettier.
- Test-first slip: `history.ts` was written before its test.

### Send back 1 (21 November 2026, from review 017)

Read `docs/process/briefs/017-review-get-the-latest-and-share.md`, "Report". Fix, test-first with the review's own trials:

1. **Finding 1.** The online copy's address (`url` and `pushurl`) is accepted only over `https://`, `ssh://`, scp-style `user@host:path` and `git://`. These are refused with one sentence: a local path, `file://`, a Windows share (`\\server\share`, `//server/share`), a drive path, and anything else (ledger, 21 November 2026). A test for each, including the review's trial of a bare repository with hooks inside the folder.
2. **Finding 2.** Set `GCM_INTERACTIVE=never`, beside `GIT_TERMINAL_PROMPT=0`, plus whatever else stops a sign-in window, so a refused sign-in comes back at once with the sign-in sentence. Use a test server that answers 401, as the review did.
3. **Finding 3.** Share pushes only to the branch of the same name on the online copy. If the branch follows a branch with another name, Share refuses with a sentence naming both, and pushes nothing.
4. **Finding 4.** Honour `branch.<b>.pushRemote` and `remote.pushDefault`, git's own choice of where to push. The remote they name goes through every refusal in this module, the address rule included.
5. **Finding 5.** Do not replace the Owner's own `core.sshCommand` from the global config. Set BatchMode only when he has none, for example through `GIT_SSH_COMMAND` when nothing else is set. A first contact with an unknown ssh host is one sentence saying so.
6. **Finding 6.** `[remote rejected]` and a server hook's refusal say "The online copy declined these saves", not "could not be reached".
7. **Finding 7.** A refusal of the folder's settings names the setting, for example "the setting http.postBuffer", never its value.
8. **Finding 9.** The `taskkill` call has its own time limit and its `TimeoutExpired` is caught. `communicate()` after a kill has a time limit too.

Findings 8, 10 and 11 stay as notes; finding 11 is answered by the tests above. `VERSION` stays 61. Done when is unchanged. This is the first of at most two send-backs. Commit from the activated PowerShell, with Git's bash first on the PATH.

### Send back 1: report

Builder, 21 November 2026. `origin/main` merged into the branch (`5f2976432d`, VERSION kept at 61). Fix: `3dfbd8a37e`, in `history_online.py` and its test file only. Each item was seen failing first, except where noted.

| Item | What changed | Shown by |
|---|---|---|
| 1 | Only `https://`, `ssh://`, `git://` and scp-style `user@host:path` addresses are used, for `url` and `pushurl` alike. Everything else is refused with one sentence: paths, `file://`, `\\server`, `//server`, drives, `http://`, `ssh://-o…`. | 30 refusals, 6 allowed kinds, and the review's trial (a bare history with five hooks inside the folder: no hook runs) |
| 2 | `GCM_INTERACTIVE=never`, plus empty `GIT_ASKPASS` and `SSH_ASKPASS`, plus `SSH_ASKPASS_REQUIRE=never` | A credential helper that waits like a window unless it is told `never`. Red: it took the full 40 s limit. Green: the sign-in sentence in under 10 s |
| 3 | Share pushes only `refs/heads/<b>:refs/heads/<b>`. A branch that follows another name is refused, naming both | The review's trial (`feature` following `main`), and `live` |
| 4 | `branch.<b>.pushRemote`, then `remote.pushDefault`, are honoured. That remote passes every refusal | A push to the fork, with the followed copy unchanged; a fork with a path or a proxy; a URL given as `pushRemote` |
| 5 | The `-c core.sshCommand` pin is gone. `GIT_SSH_COMMAND` is set to the Owner's own (his environment, then global or system `core.sshCommand`, then `GIT_SSH`); with none, `ssh -o BatchMode=yes`. "Host key verification failed" gives a sentence of its own | The Owner's ssh program was run, without BatchMode; the default was seen in the call's surroundings; a host-key stand-in |
| 6 | `[remote rejected]` or "hook declined" gives "The online copy declined these saves." | A `pre-receive` hook that refuses |
| 7 | A refused setting is named, e.g. "the setting http.postbuffer". A part of the name that is an address shows as `<address>`. A value is never shown | 4 cases, with a password and a token in the values |
| 8 | `taskkill` has a 10 s limit and its `TimeoutExpired` is caught. `communicate()` after the kill has a 10 s limit | `taskkill` made to time out: the call still ends with "took too long" |

**How the tests reach a bare history now.** The folder names an allowed address. The test's own global settings, standing in for the Owner's trusted ones, map it to the bare history with `insteadOf`.

**Checks run (last lines).**
- Add-on suite: `2080 passed, 2 skipped in 859.99s`.
- `pnpm run typecheck`: exit 0. `pnpm run lint`: `380 problems (0 errors, 380 warnings)`.
- `vitest … src/plugins/joybot`: `Test Files 72 passed (72)`, `Tests 1098 passed (1098)`.
- Engine check: printed nothing.
- Not run: the full `test:ui`, and the real app.

**Surprising.**
- This test environment already sets `GCM_INTERACTIVE=never`, `GIT_ASKPASS=` and `GIT_TERMINAL_PROMPT=0`. That is why real Credential Manager never hung in my first try at item 2. The test clears them, as on the Owner's computer.
- The guard already holds `branch.*.pushRemote` and `remote.pushDefault`: they are not on `history_watch.ALLOWED`.
- Git's own `sh` puts its own `ssh` ahead of the PATH, so a fake `ssh` on the PATH is not run. The test reads the call's surroundings instead.

### Send back 2 (21 November 2026, from the orchestrator's run on the real app). The last

**What works on the real app.** The online copy was a `git://` address on this computer.
- Share sent "A price note", and every save then read "Shared".
- Get the latest brought in a save made in another copy: the file arrived and the save shows in the list.

**What failed.** A push that hangs was made on purpose, by the Windows git daemon deadlocking on a push. Pressing Share then gave this:

1. **The app gives up first.** The bridge that carries the plugin's calls gives up after 30 s by default. The add-on waits up to `history._SLOW` (120 s). After 30 s the panel stops, while git goes on pushing for 90 s more. The Owner cannot know whether his saves went.
2. **Raw text on the screen.** The panel showed, in red: "Error invoking remote method 'hermes:api': Error: Timed out connecting to Joyfillia backend after 30000ms". That is not plain words, and it names the engine.
3. **The wrong word while busy.** For the whole wait, the Save button read "Saving…", though nothing was being saved.

**Fix, test-first:**

1. Get the latest and Share pass a time limit longer than the add-on's own, so the add-on's own "took too long" sentence is what the Owner sees.
   - The bridge already takes one: `request?.timeoutMs`, in `apps/desktop/electron/main.ts` near line 15871.
   - Add the option to `call` in `brain/api.ts` if it has none.
   - Plugin code only; the engine's app is not edited.
2. Any failure that is not the add-on's own sentence shows one plain sentence and never the raw text. Example: "The online copy did not answer. Your saves are still on this computer. Try again in a moment." This covers a failure of the bridge and a time-out. Test it for Share and for Get the latest.
3. While Share or Get the latest runs:
   - Only the button pressed shows that it is busy.
   - Save keeps its own word.
   - The other buttons cannot be pressed.

First merge `origin/main` into your branch, keeping both send-back sections in this file. `VERSION`: raise it to 62 only if the add-on changes. Done when is unchanged. Write "Send back 2: report" below this section. This is the second and last send-back.

### Send back 2: report

Builder, 21 November 2026. `origin/main` (`f94ef44006`) merged into the branch (`ce020e14c2`), with both send-back sections kept. Fix: `9bc4d602ac`, in the plugin only. The add-on did not change, so `VERSION` stays 61. All 7 new tests were seen failing first.

| Item | What changed | Shown by |
|---|---|---|
| 1 | `call` (`brain/api.ts`) takes a `timeoutMs`, and the bridge already uses it. Get the latest and Share pass 180 s. That outlasts the add-on's longest wait: 120 s for git, plus up to 10 s to end it and 10 s to wait for it. So the add-on's own "took too long" sentence is what arrives. The engine's app is not edited; I checked that it does not cap the limit (`resolveTimeoutMs`) | `call` hands the limit to the bridge; both online doors send 180 s |
| 2 | `history.ts` turns a failure into one of two things. A refusal from the add-on (422) becomes an Error with only its sentence. Anything else becomes `NoAnswer`, which carries no raw text. For a `NoAnswer`, Share and Get the latest show "The online copy did not answer. Your saves are still on this computer. Try again in a moment." The other actions show their usual "That did not work. Try again." | The raw bridge time-out, a 503, a broken fetch and a bare string all give `NoAnswer`, with no raw text. The real 422 shape gives the add-on's sentence. The panel shows the plain sentence for Share and for Get the latest |
| 3 | One `doing` state replaces `busy`. Only the pressed button changes its word: "Sharing…", "Getting the latest…", or "Saving…" for Save alone. Every other button cannot be pressed meanwhile, Back to the files included | For Share and for Get the latest, while the answer waits: the pressed button reads busy; Save still reads "Save"; Save, Undo all, Back to the files and the other online button are off. All come back afterwards |

**One existing test line changed.** In `history.test.ts`, the two expectations for the get-latest and share doors now include `timeoutMs: 180_000`. Item 1 changes exactly that call, so the old expectation could not stay. Those lines were written in this brief. No test was removed or skipped.

**Checks run (last lines).**
- Add-on suite: `2080 passed, 2 skipped in 1013.47s`.
- `pnpm run typecheck`: exit 0. `pnpm run lint`: `380 problems (0 errors, 380 warnings)`, the same as before.
- `vitest … src/plugins/joybot`: `Test Files 72 passed (72)`, `Tests 1105 passed (1105)`.
- Engine check: printed nothing.
- Not run: the full `test:ui`, and the real app with a hanging push.

**Surprising.**
- The raw text was not only a time-out problem. On the real app, every refusal reaches the panel as "Error invoking remote method 'hermes:api': Error: 422: {…}". Before, the panel showed that whole message. That was true for Save, Undo all and Start too. Since this fix, `history.ts` gives the panel only the add-on's sentence.
- `refusal()` reads only 422s. A 404 from the add-on, such as a Workspace that is gone, now shows the plain sentence, not the add-on's words.
- "Sharing…" and "Getting the latest…" are new words on screen. They follow "Saving…", as item 3 asks.

## Verification

21 November 2026, orchestrator, in the worker's worktree at `24a61dce6f`:

- **Checks.**
  - Add-on tests: `2080 passed, 2 skipped`.
  - The engine diff printed nothing.
  - Typecheck: exit 0.
  - Lint: `380 problems (0 errors, 380 warnings)`.
  - Our screens' tests: `Test Files 72 passed (72)`, `Tests 1105 passed (1105)`. A first run had five files that could not start while another worker ran its tests; the run again passed.
- **The diff.** The only test lines changed are two expectations this brief wrote itself in its first round. No test was skipped or removed, no dependency was added, and no secret is in it.
- **The real app.** A Workspace with a `git://` online copy on this computer:
  - Share sent a save, and every save then read "Shared".
  - Get the latest brought in a save made in another copy: the file arrived, the save is listed and reads "Shared".
  - With a push made to hang on purpose, only Share read "Sharing…" and Save kept its word.
  - After 2 minutes the panel said "The online copy took too long to answer. Nothing more was done; try again." No git process was left running.
  - A Share after that sent the save.

Pictures in the check folder: `015-get-latest.png`, `015-share-slow.png`, `015-share-done.png`. Ask for a review is not part of this brief (ledger). Accepted.
