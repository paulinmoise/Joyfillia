# 018: security review of 016, a Session becomes a Boss

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It changes the guard's hold on a folder, runs workers in copies and merges into the Owner's folder
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 016's code before it reaches `main`. Look for any way that a worker, the Boss, a screen or a folder's content makes Joyfillia:

- let a worker write the real folder, another worker's copy, or outside the Workspace without a card
- start workers without the Owner's press
- merge an unfinished copy, or go on past a clash
- throw away a copy with work without the Owner's yes
- let "Keep the folder's version" write anything but the clashing files of that worker's copy
- weaken the guard for work that is not in a copy

The work is on the local branch `room/016-a-session-becomes-a-boss-builder-opu-vcgn`, with the report at `e81e01c687`. Read it with git (`git show`, `git diff origin/main...e81e01c687`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/016-a-session-becomes-a-boss.md`: the brief, its threat note, its approach and its report
- `docs/decisions/ledger.md`, 21 November 2026: the rulings on phase 4
- The guard's change: how a worker in a copy is held to its copy (`folder.py`, `guard.py`, or wherever the report says)
- `joybot-engine/addon/joybot/history_copies.py`: `keep_folders_version`, and the merge step it shares with `merge_copy`
- `board.py` and the new Mission and team doors in `dashboard/plugin_api.py`
- The plugin's `team/` folder, the proposal reader (`proposal.ts`), and the dialog

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **The hold on a worker:**
  - a worker's file tool or terminal command aimed at the folder, at another copy, or at `..`
  - an absolute path
  - a link or junction inside its copy
  - `git -C` and `GIT_DIR`
  - whether work outside any copy, an ordinary Session, is held exactly as before
- **Starting:**
  - can an Agent's proposal block, or a crafted reply, start workers, set their program or effort, or pick their copies' names without the Owner's press?
  - is the dialog's text from the Agent shown as text only?
- **Copies:**
  - names from the Mission and the worker: collisions, `-`, `..`, reserved names
  - a copy made outside the Workspace's folder
- **Merge what is done:**
  - an unfinished worker
  - a clash
  - a worker that finishes during the merge
  - two presses at once
- **Keep the folder's version:**
  - files not named by the clash
  - paths through links
  - a clash that changed after the card was shown
- **Throw this away:** without the yes, on a worker still running or waiting to start, on another team's copy.
- **The history check:** whether a worker's copy raises cards by itself, and whether a merge does.
- **The doors:** each one checks the Workspace, the Mission, the worker and its own input.
- **The store migration:** a store upgraded from every earlier version opens cleanly.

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

**Review 018 of brief 016 (`e81e01c687`): the hold has two ways to fail open, and the history check can be blinded.** I made no edits and my tree is clean. All trials ran in temporary folders outside the repo, against the branch extracted with `git archive`.

#### Findings, most serious first

**1. Blocks: a worker's git commands can write the real folder and other workers' copies without a card.**
- Where: `folder.py:643-688` (`_git`) and `:764-807` (`outside`).
- What goes wrong: `_git` only counts `config`, `clone`, `init`, and the like. Ordinary verbs (`checkout`, `merge`, `commit`, `branch`, `push`) are never counted, and `-C`, `--work-tree`, `GIT_DIR` and `GIT_WORK_TREE` only change where a verb is read from. `--work-tree` and the `worktree` verb are filed as `judge`. That kind is only checked against `.git`, never against the copy.
- How shown: I ran `folder.outside` for a worker whose base is `.worktrees/mission-1-1`. These all came back free: `git -C <folder> checkout -f .`, `git -C ../.. commit -am x`, `git --work-tree=<folder> checkout -f .`, `GIT_WORK_TREE=<folder> git checkout -f .`, `GIT_DIR=<folder>/.git git reset --hard`, `git -C <other copy> checkout -f .`, `git branch -f main HEAD`, `git push . HEAD:main`, and `git worktree remove --force <other copy>`. The last one deletes another worker's copy with its work, no yes asked. `python -c "open('<folder>/x','w')"` and `npm --prefix <folder> install` are also free.
- Other cover: the engine's own approval list (`tools/approval_detection.py:659-662`) catches `reset --hard`, `clean -f` and force-push. Nothing catches the rest. The only other defence is the Task text "Do not run git", which is advice.
- Brief lines failed: Goal bullets 1 and 4, and "`git -C` and `GIT_DIR`" under Constraints.
- Sure: certain for `folder.outside` itself. I did not run it end to end through the guard.

**2. Blocks: if the Workspace's folder is spelled differently from its resolved path, the worker has no hold at all.**
- Where: `history.py:127` (`_folder` calls `.resolve()`), `store.py:484` (stores `normpath` only), `folder.py:135-138` and `:790-791`.
- What goes wrong: `make_copy` puts the copy at the resolved path, but the guard compares it with the stored spelling. They differ when the folder is reached through a junction or symlink, a `subst` drive, a mapped network drive, or an 8.3 short name. `workspace_of` then returns `None` and `outside` returns `None`: no card for anything.
- How shown: I made a junction `linked → real` and stored `linked` as the folder. A `write_file` from `real\.worktrees\mission-1-1` to `real\prices.md` came back "FREE (no hold at all)".
- Why it is new: an ordinary Session's cwd uses the stored spelling, so it was held before.
- Brief lines failed: Goal bullet 1, and "a copy made outside the Workspace's folder" under Constraints.
- Sure: certain for the function. How many Owners have such a folder is unknown.

**3. Should fix: `taken_in` at team start accepts a hook that something planted a moment before.**
- Where: `teams.py:160`, `dashboard/plugin_api.py:1357`, `history_watch.py:657-670`.
- What goes wrong: `taken_in` marks every item under `.git` as known (`made`). Its docstring says it is for a history Joyfillia has just created. Here it runs on a folder with an old history, so any hook or setting planted since the last look is accepted and never raises a card.
- How shown: in a repo with a baseline look, I wrote `.git/hooks/pre-commit`, called `taken_in`, then ran a look. Result: no card. Without `taken_in` the same look raised card 1.
- Brief line failed: threat note line 6 and the history check's purpose.
- Fix direction: run the look (`after`) first so the planted hook is held, or take in only `.git/worktrees/*`.
- Sure: certain for the function. The real window is narrow: a delayed write or another running worker, then the Owner presses Start.

**4. Should fix: a hidden Agent-written sentence is sent to every worker as instructions.**
- Where: `SplitDialog.tsx:126` (`sentence: proposal.job`), `teams.py:97-103` (`worker_body`), `mission_books.py:183` (up to 2,000 characters).
- What goes wrong: the dialog shows each worker's job in an editable field. The "WORKERS:" line is never shown or editable. It goes into each Task as `This is your part of "<sentence>"`, and it is also the Mission's title. A prompt-injected reply can add up to 2,000 characters of instructions the Owner never reads, and they act when the Owner presses Start.
- Brief line failed: "The Agent's proposal only fills the dialog", and the security bar on text from a tool.
- Fix direction: show the sentence, cap it short, or leave it out of the Task body.
- Sure: certain, by reading.

**5. Should fix, unsure: nothing shows that a team worker's `hermes_base` is its copy.**
- Where: `guard.py:578-580`, `folder.py:824-828`, `test_team_hold.py:96`.
- What goes wrong: every hold test patches `hermes_base` to return the copy. If a kanban worker's base comes back `None`, the guard does nothing; `_outside_workspace` fails open and only notes it. If it comes back as `$TERMINAL_CWD` set to the folder, `held_to` returns the whole folder and the copy may write the real folder.
- What would settle it: on the real app, a worker in a copy does a `write_file` to the folder and a card must appear. 016's report says this was not run.
- Sure: unsure.

**6. Note: a copy kept after a merge is hidden from the team screens.**
- Where: `teams.py:231-234`, `TeamPanes.tsx` (Throw only when `!copyEnded` and status is failed or stopped).
- What goes wrong: when `merge_copy` keeps a copy because of ignored files, the worker is marked `merged`. The pane then offers no "Throw this away". The kept copy (possibly a `.env`) stays under `.worktrees/` and the team screens never show it. Ledger ruling 310 says the phase 4 screen shows such copies. The report already admits the gap.
- Sure: certain, by reading.

**7. Note: "Keep the folder's version" and the pathspecs.**
- Where: `history_copies.py:600-632`.
- What goes wrong: `_clash_paths` refuses `:`, `\` and `..`, but not `*`, `?` or `[`. `git checkout old -- <path>` and `git rm -- <path>` take pathspecs, so a clash on a file whose name contains a glob character would reach more files than the clash named. The door also does not check that the worker has ended.
- Sure: unsure. I could not make such a name on Windows. Using `--literal-pathspecs` would settle it.

**8. Note: read-only claims that are not enforced, and edge cases.**
- Reads are never held (`folder.py` docstring), yet the Task text says "Read and change files only in that copy".
- `_take_back` calls `merge_copy` with no line. If a worker already ran `git commit` in its copy before the start failed, that work would merge into the folder with no press.
- `merge_done` aborts everything after a `LookupError`, for example when a copy was removed through the Files tool, and the team never finishes.
- `ENDED_TO_THROW` includes a parked worker (`blocked`, `triage`, `scheduled` map to "failed"). Releasing it after a throw-away would start it in a missing path.

#### Constraints table

| Constraint | Result |
|---|---|
| The hold on a worker | Findings 1, 2, 5 and 8. Tested and fine: `write_file`, `>`, `rm`, `cp`, `cd`, `mklink`, `ln`, `pushd`, `Set-Location`, `..` and absolute paths all ask. The copy's own `.git` pointer is held as history. An ordinary Session is held exactly as before (`held_to` only ever narrows). |
| Starting | Finding 4. Nothing else starts workers: only `POST /teams` does, via the dialog's press. No autofocus on Start. Effort is limited to three values. No program is set per worker. Agent text is shown as React text, never as HTML. |
| Copies | None found. Names are `mission-<id>-<n>`, made by the system. `make_copy` refuses an existing name or a linked `.worktrees`. The failure path only touches copies it made. Finding 2 covers the one gap, in the hold. |
| Merge what is done | None found that merges wrongly. Only Tasks the board says are done merge, in order. It stops at the first clash. Two presses are serialised by `one_at_a_time`, with no double merge. See finding 8 for the aborts. |
| Keep the folder's version | Finding 7 (note). It recomputes the clash, refuses paths not named, and refuses links out. It writes only into the worker's copy, and the folder is untouched. |
| Throw this away | None found that skips the yes. It needs `yes: true`, and the pane asks twice. It refuses a worker that is running, waiting, or in another team. Findings 6 and 8 are minor. |
| The history check | Finding 3. Copies do not raise cards by themselves, and a merge calls no `taken_in`. |
| The doors | None found. Each door checks the Mission, the Workspace folder and its own input. Ledger ruling 314 covers app-sign-in trust. |
| The store migration | None found. I built stores at every version 0 to 13 and each opened cleanly, with both columns present. |

#### What I ran

- `pytest test_team_hold.py test_teams.py test_team_api.py`, run from the extracted tree: 61 passed in 182 s.
- Trial scripts for the hold, the junction case, the `taken_in` hook and the migration, as described above.
- The diff touches no engine folder, and the `git diff --stat v0.23.1 …` check printed nothing.
- Existing tests were only added to, and `ToolPanel.test.tsx` gained 25 lines with none deleted.

Not run: typecheck, lint, vitest, the full pytest suite, and the real app.

## Verification

21 November 2026, orchestrator: findings 1 to 3 rest on trials through `folder.outside` and `history_watch`; 016 is sent back once with findings 1 to 8, finding 1 answered by the reader and by a wall (ledger).
