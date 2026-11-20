# 012: security review of 011, the history check after an Agent's tool call

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 011's code before it reaches `main`. Look for any way that an Agent can leave a code-running hook or setting in a Workspace folder's hidden history, past this check, for the Owner's own git to run. Look also for anything ordinary that is now wrongly held, and anything that could lose or corrupt the Owner's own history.

The work is on the local branch `room/011-history-check-after-a-turn-builder-o-wzrp`:

- `3ae48c037c`: the work
- `8fefc8462e`: the merge of main
- `024a8d0439`: the report

Read it with git (`git show`, `git diff b881bb98d5 024a8d0439`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/011-history-check-after-a-turn.md`: the brief, its threat note, its approach and its report
- `docs/process/briefs/009-review-guard-the-folders-history.md`, "Report" and "Re-check": what the guard before this one let through, and why this check exists
- `docs/decisions/ledger.md`, 21 November 2026: the rulings on the history check
- The diff: `git diff b881bb98d5 024a8d0439`
- `joybot-engine/addon/joybot/history_watch.py`, whole
- How `guard.py` calls it, before and after a tool call
- The new door in `dashboard/plugin_api.py`
- The change in `books.py`
- `apps/desktop/src/plugins/joybot/books/useAnswers.ts` and `api.ts`

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **Plants the check can miss:**
  - a hook or setting written in the same call that the check reads its "before"
  - a hook with a name git runs that is not in a list (every name git runs from `hooks/`)
  - `core.hooksPath` pointing outside `.git`
  - `include.path` and `includeIf`, with a relative path, a `~` path, or a chain of includes
  - the config of a copy under `.worktrees/` (`config.worktree`, `extensions.worktreeConfig`)
  - a `.git` file that points elsewhere
  - a history moved by `--separate-git-dir`
  - a nested history
- **Gaming the check:**
  - a race between the check and a command that keeps running after its call ends
  - symlinks and junctions inside `.git` or `hooks/`
  - a very large file
  - a file the check cannot read (permissions, locked by another program)
- **Keep and Remove:**
  - Keep restores exactly what was held, and only that
  - Remove deletes only the held thing
  - neither can be steered by an id or path from the request to touch a file outside `joyfillia-held/` or outside the folder's history
- **The new door:** who can call it, and whether its input is checked.
- **The `books.py` change:** a held card must survive a restart, and no other kind of card may be kept by mistake.
- **The allow-list of settings:** every key git or its tools write on init, clone, worktree add, fetch and pull that is wrongly held. Every code-running key that is wrongly free.
- **Where nobody can be asked:** a Task, a schedule, or Approvals switched off.
- **What the log holds:** nothing from the folder printed whole.
- **Speed:** a call with nothing new runs no git process.
- **Ordinary work wrongly held:** the Owner's own `git commit`, `git pull`, `git worktree add` between calls; Joyfillia's own history module (Save, Undo all, copies).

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

### Review of brief 011 (commit range `024a8d0439`, against `b881bb98d5`)

**Not run:** the builder's own tests. I did not check the work out; I ran my own trials on a `git archive` copy in a temp folder, with single test files only.

Trials T1 to T8 and T11 to T12 ran against the real `history_watch.py`. The `remote.*.url` push trial and the allow-list trial ran against plain git. "Read" means I read the code only.

#### Findings, most serious first

**F1. One file can switch the watch off for a whole Workspace.** `history_watch.py:124` (`_settings`), `:237` (`before`), `:296` (`after`).
- **What goes wrong:**
  - `_look` raises if any config file it visits is not valid git config. `after` catches that, writes a note and holds nothing for that Workspace.
  - An Agent can add a `.worktrees/x/.git` file that says `gitdir: ../../junk`, where `junk/config` is garbage. Every later look then fails, and a real hook can be planted at will.
  - `before()` aborts its whole loop on the first failing folder, so no "before" is stored for any later Workspace.
  - Other cases:
    - A hook or config the check cannot open or read (a Windows sharing lock).
    - A git run that takes longer than 10 seconds.
  - I did not run those two, but they take the same path.
- **How shown:** trial T1. The poisoned look raised `ValueError`, and the guard notes it and goes on.
- **How sure:** certain for the garbage config; likely for locks and timeouts.
- **Serious:** blocks. The check fails open, and the Agent controls the failure.

**F2. A config padded past 1 MiB can be rewritten without the check noticing.** `:56` (`_HASHED`), `:90` (`_hash`).
- **What goes wrong:** a file over 1 MiB is known only by size, mtime and inode. The Agent pads `.git/config` with comments in one call. In the next call it overwrites the padding in place with `[core] fsmonitor = evil`, keeping the size, and sets the old mtime back. The files compare equal, so nothing is read.
- **How shown:** trial T3. `core.fsmonitor=evil` was live and there was no card.
- **How sure:** certain.
- **Serious:** blocks.

**F3. A write after the call has ended is taken in as the Owner's.** `:233` (`before`).
- **What goes wrong:** anything that changes the history between two calls is taken in without a card. A delayed write is enough: `Start-Process`, a scheduled task, or a program that sleeps and then writes. The builder listed this gap, but it is the simplest way past the check.
- **How shown:** trial T8. A hook written between calls got no card and stayed live.
- **How sure:** certain.
- **Serious:** blocks, or at least a ruling by the Owner. Fixing it means treating a between-call change as an Agent's while an Agent session is open. That will produce false cards when the Owner works in the same folder.

**F4. The allow-list lets `remote.*.url` and `branch.*.remote` through, and a push runs code.** `:43` (`ALLOWED`).
- **What goes wrong:** the Agent writes `remote.origin.url = ../evil.git` into `config`, where `evil.git` is a repo it made with a `pre-receive` hook. The Owner's `git push` runs that hook. `branch.<x>.remote` can name a path the same way. The same keys also let the Agent redirect a push to a server it chooses.
- **How shown:** a trial with plain git. The push created the file the hook writes. I did not run the add-on on it; by reading, `fnmatch` accepts those keys.
- **How sure:** certain for the push; certain for the allow-list match.
- **Serious:** blocks, or at least should fix.

**F5. When the hold fails, the thing stays live, "Remove" does nothing, and the Owner is never reminded.** `:293` (`_put_aside`), `:344` (`answer`).
- **What goes wrong:**
  - The Agent makes the hold fail on purpose:
    - It creates a file named `.git/joyfillia-held`, so the hook cannot move.
    - It creates `.git/config.lock`, so `git config --unset-all` fails.
    - It uses a non-UTF-8 key or value.
  - The card says "could not put out of action", but the item stays live.
  - Decline filters out items with no `aside`, so it closes the card and removes nothing.
  - The next `before` takes the live item in as known.
- **How shown:** trials T7 and T7b. The hook and `fsmonitor` stayed live after Decline, and the next call did not warn again.
- **How sure:** certain.
- **Serious:** should fix. The Owner is told once, but the plant is never undone.

**F6. Nested histories, `.git/modules/*` and copies beyond the first 100 are not watched.** `:152` (`_look`), `:55` (`_MOST_COPIES`).
- **What goes wrong:**
  - A repo in a subfolder (`sub/.git`) with a `fsmonitor` config or a hook is not seen. An editor that scans subfolders for repos runs it.
  - Submodule gitdirs under `.git/modules/` are not seen.
  - Linked worktrees outside `.worktrees/` are not seen.
  - Anything sorted after the 100th entry of `.worktrees/` is not seen. The Agent pads the folder with 100 empty entries and a `zzz` copy that points at an evil gitdir.
- **How shown:** trial T4 (nested; no card), trial T12 (copy beyond 100; no card). The rest is by reading.
- **How sure:** certain. The brief's Constraints name "a nested history".
- **Serious:** should fix.

**F7. A `.git` pointer aimed at the Owner's other repo makes Joyfillia hold, and possibly delete, that repo's own hooks and settings.** `:100` (`_pointed`), `:293`, `:344`.
- **What goes wrong:** the Agent writes `.worktrees/x/.git` with `gitdir: <the Owner's other repo>/.git`. Joyfillia sees that repo's hooks and config as "new" and moves its `pre-commit` aside. It also unsets settings such as `commit.gpgsign` there. If the Owner then answers Remove, the hook is deleted. Keep restores values, but not the file's layout.
- **How shown:** trial T5. The hook and `gpgsign` were gone from the other repo, and after Remove the hook was deleted.
- **How sure:** certain.
- **Serious:** should fix. It can lose the Owner's own history data.

**F8. Keep and Remove check the recorded path by its name only, not by what it resolves to or by its content.** `:360` (`_check`), `:354` (`_keep`).
- **What goes wrong:**
  - **Remove steered outside the folder.** The Agent replaces `.git/joyfillia-held/<id>` with a junction to another folder. `os.remove(aside)` then deletes a file in that folder, named like the hook. The Agent chooses the hook's name, so it can pick a victim's name. Keep would move such a file into `hooks/`.
  - **Keep reinstalls swapped bytes.** The held hook's hash is not stored. The Agent edits the held file while the card waits, and Keep reinstalls the edited bytes and then trusts them.
  - **Settings not checked at all.** `_check` returns at once for settings, and `git config --add` follows a symlinked config path.
- **How shown:** trial T6 (`report.docx` in another folder was deleted by Remove) and trial T11 (the swapped bytes were installed). The settings part is by reading.
- **How sure:** certain for T6 and T11. Likely for the settings part.
- **Serious:** should fix.

**F9. Ordinary git work is wrongly held.** `:43`.
- **What goes wrong:** keys git itself writes are not on the list. I saw these in real git output:
  - `git clone --filter` writes `remote.origin.promisor` and `remote.origin.partialclonefilter`.
  - `git clone --sparse` writes `core.sparsecheckout` and `core.sparsecheckoutcone` to `config.worktree`.
  - `git maintenance register` writes `maintenance.*`.
  - By reading: `submodule.*`, `branch.*.rebase`, `branch.*.pushremote` and `core.untrackedCache` are also held.
- **How shown:** I listed what git wrote and compared it with `ALLOWED`. I did not run these through the watch.
- **How sure:** likely.
- **Serious:** note. The cost is a card, and the hold is only for what is new.

**F10. A card is told apart only by the end of its `call_id`.** `books.py:321`, `api.ts` (`isHistoryHold`).
- **What goes wrong:** a real tool call whose id ends in `:history` is never expired by `lose_waiting`. The screen then sends its answer to the history door, which returns 404, so the Owner cannot answer it. Tool call ids come from the model provider, not from Joyfillia.
- **How shown:** reading.
- **How sure:** unsure. A trial with a crafted id would settle it.
- **Serious:** note.

**F11. Setting values are stored in clear.** `:216` (`_remember`), `:301` (`_put_aside` records).
- **What goes wrong:** values go into the store's settings (`history_watch:<id>`, `history_hold:<id>`). A value such as `http.extraHeader` may be a secret. The card text itself has no values. Hook names and keys the Agent chose are shown to the Owner as written.
- **How shown:** reading.
- **How sure:** likely.
- **Serious:** note.

#### One row per heading in Constraints

| Heading | Result |
|---|---|
| Plants the check can miss | F3 (delayed write), F6 (nested history, `.git/modules`, copies past 100, worktrees elsewhere). `hooks/` is covered by name (every non-`.sample` file). `core.hooksPath`, `include.path` and `includeIf` were not run; by reading, each is held, and an include chain deeper than 5 is cut at its first link, which is held. `config.worktree` and `commondir` are read. A `gitdir:` pointer and `--separate-git-dir` are followed; see F7. |
| Gaming the check | F1 (a file it cannot read, a garbage config, a timeout), F2 (a very large file). Symlinks in `.git` or `hooks/`: no gap found by reading, only a hash of the link. A race with a running command: F3. |
| Keep and Remove | F7, F8, F5. Request ids and paths from the request cannot steer them: the record comes from the store. |
| The new door | `request_id` is an `int`. `choice` is checked in `answer()`. I did not test who can call it; I assume the same dashboard auth as the other doors. Not run. |
| The `books.py` change | A held card survives a restart. Other kinds are not wrongly kept, except by a tool call id ending in `:history` (F10). |
| The allow-list of settings | Wrongly free: `remote.*.url`, `branch.*.remote` (F4). Wrongly held: F9. |
| Where nobody can be asked | The card opens with the "nobody was asked" line. It is named after the Agent, not the Chief of Staff, as the builder said. I did not look at Needs you. |
| What the log holds | The notes are fixed text. Other `OSError` messages carry a path the Agent can name. Values are not logged. |
| Speed | A call with nothing new runs no git, by reading and by the builder's test. Every call reads and hashes all watched files. |
| Ordinary work wrongly held | The Owner's `commit`, `pull` and `worktree add` between calls are taken in. F9 lists keys that are held when git writes them during an Agent call. I did not run Joyfillia's history module through the watch; by reading, its `-c` flags are not written to config. |

### Re-check of brief 011 at `f0f9e8340a`: F1, F2, F3, F4, F5, F7, F8 and F10 are closed, F6 is only partly closed, and the fixes add one new fail-open

**One new blocker (N1):** an Agent can still turn the watch off for a Workspace by making `.git/hooks` unlistable. It is the F1 class again, on a path the fix did not cover.

I read the code with git from a `git archive` copy of `f0f9e8340a`. I ran my own trials (T1 to T18) and not the builder's tests. I did not run the real app or the screens.

#### Verdict per finding

| # | Verdict | Evidence |
|---|---|---|
| F1 | **Fixed for what it named; a sibling is open (N1)** | T1: the garbage-config pointer now raises an "unreadable" card, and a hook planted afterwards is held. |
| F2 | **Fixed** | T3: the padded config is hashed whole. A card was raised and `fsmonitor` was not live. |
| F3 | **Fixed** | T8: a hook written between calls is held at the next look. A write after the last call of a turn is only caught at the next call (reading). |
| F4 | **Fixed** | T9: `remote.*.url` and `branch.*.remote` are held. `submodule.*.url` stays free by ruling (note). |
| F5 | **Fixed, with two side effects** | T7 and T7b: the item is carded and retried. Decline removes it, or says it could not while `config.lock` is there. The plant stays live until the Owner answers. The card still says "has put it out of action" next to "not put out of action". |
| F6 | **Partly fixed** | See N2 and N3. |
| F7 | **Fixed** | T5: only the Agent's pointer file is held. The Owner's other repo keeps its hook and `gpgsign` through Keep and Remove. |
| F8 | **Fixed** | T6: the junction swap deleted nothing. T11: swapped bytes are not kept; the card is replaced by one saying "changed". The card from T6 can no longer be answered (every answer gives 404). |
| F9 | **Fixed (reading)** | I read the new allow-list. T15b: a clone inside the folder gets a card for `remote.origin.url` and `branch.*.remote`, which is the F4 ruling's cost. I did not run `clone --filter` through the watch. |
| F10 | **Fixed (reading)** | A hold is known by its `history_hold:<id>` record, and the `hold` field is sent only for holds. I did not run the screen tests. |

#### New problems from the fixes

**N1. An unlistable `hooks/` folder turns the watch off for the whole Workspace (blocks).** `history_watch.py:366`, with the same unguarded `scandir` at `:341`, `:293` and `:301`.
- `look()` calls `os.scandir(hooks)` with no guard. `PermissionError` escapes, `_watch` notes it, and nothing is held for that Workspace.
- T13 and T13b: after `icacls <hooks> /deny <user>:(RD)`, scandir raises.
- A hook written by name still exists and git ran it (T13b).
- A `core.fsmonitor` plant in `config` in the same state was not held either.
- A nested folder made unlistable the same way is skipped silently (T14): the walk's `except OSError: continue` leaves no card and no note.
- Certain.

**N2. A nested history is held only at a look more than 30 seconds after the last walk.** `:261`, `_WALK_EVERY`.
- A walk happens at the call's "before" look, so the "after" look seconds later reuses the cache. A nested plant in a call is never held at that call.
- T17b: no card on the planting call; a card on the next look after the interval.
- T4b: the planted nested hook ran with no card, on an ordinary `git commit` in the next call.
- This answers your question: yes, an Agent can plant and use a nested hook inside that window. It gives the Agent code execution it had in the same call anyway, but no later check sees it. It also leaves the Owner's exposure open until the next look. The Owner's exposure is the real risk: an editor that scans subfolders can run a nested `fsmonitor`.
- Fix: always walk at the "after" look, or walk when a call's tool can write files.

**N3. Places the walk never looks.** `:73`, `:70`, `:71`.
- T4c: a hook in `node_modules/x/.git`, one seven folders down, and one under `.worktrees/w/inner` got no card, even after the walk was redone.
- T16: with more than 20,000 folders the walk stops and raises one "too many folders" card. A nested hook planted past the cap raised nothing more. If the Owner presses Approve on that card, the blindness is permanent for that folder.
- A big legitimate project (`.venv`, `target`, and similar) may get this card as a false alarm.
- Likely to matter, not tried on a real big folder.

**N4. Ordinary work now carded, by the ruling.**
- T15b and T18: `git clone` into the folder, and the Owner's own `git remote add`. The clone's `remote.origin.url` and `branch.*.remote` are unset until Keep, so a `git pull` there fails until the Owner answers.
- T18: the Owner's `commit`, `worktree add`, `branch`, `user.name`, `autocrlf` and `pull.rebase` are not held.
- A stuck card (T6) that returns 404 on every answer is cosmetic but has no way out.

I did not look at concurrent Agent programs writing the memory at once. I did not look at the door's auth.

**Verdict for 011:** not ready to merge. Fix N1 (guard every `scandir`, and make the failure itself a card) and N2 (walk at the "after" look). N3 and N4 can be a ruling.

## Verification

21 November 2026, orchestrator: the findings rest on trials the reviewer ran (T1 to T8, T11, T12) and are specific; 011 is sent back once with F1 to F10, and F3 answered by a ruling. Each finding's trial becomes a test in 011, which I check at verification.

Re-check, 21 November 2026, orchestrator: N1 and N2 block; 011 sent back a second time with N1, N2, part of N3, F5's words and the card with no record. N4 stays as ruled.
