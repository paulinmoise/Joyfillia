# 384: no work is lost by a merge, a throw-away or an Undo all (review 382, B1, B2, S1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (work that cannot be brought back)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet). "Done when" compares against it
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first), push, and stop until it is approved

## Goal

Two everyday roads delete a person's work for good, on `main` too. Shut both, and the one that hides a copy. **B1:** a folder inside a copy that has a history of its own (an Agent ran `git init` or `git clone`, or the person's folder already holds such a sub-project) is invisible to the add-on: a merge says it worked and deletes its files; a Save says saved and keeps none of them. **B2:** "Undo all" keeps what the *new* `.gitignore` shows, goes back to the old one, and then deletes what the old one shows: those files are gone. **S1:** a worker that switches branch or detaches drops its copy from every list.

The rule belongs in one place: `history.py` says what a folder holds that is not kept (add one function that answers it, for a Save, an Undo all and a copy alike); `history_copies.py` asks it before anything is removed and never decides by itself. Does it solve today's problem; does it make the next change easier.

## Read first

- `joybot-engine/addon/joybot/history.py`: `_changes`, `save`, `undo_all`, `bring_back`; `history_copies.py`: its opening words, `_copies`/`_copy` and the listing near line 155, `_kept_out`, `_remove`, `merge_copy`, `bring_back_copy`; `copies_archive.py`, `session_copies.py`, `merge_writes.py`, `teams.py` (close all) as callers
- `docs/plan/stage-3-design.md`, paragraph 4: copies are never lost
- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `docs/process/briefs/382-closing-review-of-stage-3.md`, Report: the findings named here, each with its lines

## In scope

- `history.py`, `history_copies.py`, and the callers only where the new answer must be passed on; the words on screen that say why a copy was kept or what a Save leaves out (`i18n/en/copies.ts`, `team.ts`, `shell.ts` and the component that shows them, no new layout: a line where a line stands today); tests
- `bring_back_copy` calls `_copy` outside its `try` (known issues, notes of 374 and 375): mend it here

## Not in scope

Bringing back an old save, and listing what Undo all took away (brief 385). Reports and a team's start (brief 386). The engine's folders, existing tests (a test that holds the old fault is named in the Report before it is changed), CI config, "Done when", `VERSION` (the orchestrator sets it).

## Constraints

- Keep before you remove, always: what would be deleted is either in a save or the kept save, or the act refuses and says what stands in the way, in a sentence a person can act on.
- A sub-project with a history of its own is never added to the folder's history as a whole without the person knowing: decide in the approach what Save does with it (say it is left out, by name, is the default) and why.
- No answer may cost a walk of a large folder on every look: say what it costs on 50,000 files.
- A copy whose branch moved is listed by its place and its lock, can be thrown away with the same warning, and says it left its branch; can its work be merged, say how in the approach.
- git is run only through the add-on's own way of running it (`history._run` and its siblings): its settings are what keep a folder's own git rules from running.
- Every sentence a person reads is plain, true, in Joyfillia's words (`docs/GLOSSARY.md`), and never names git. No new dependency. The documents name no other product.

## Threat note

Work lost is the harm; the one who causes it is an honest Agent or an honest person. Try: a `.git` that is a file, a link or a folder; two levels down; empty, or with no save; a submodule the folder really has; a sub-project under an ignored folder; a name with other letters on Windows; `.gitignore` in a sub-folder, `.git/info/exclude`, a rule added and a rule taken away; a file larger than is kept; a stop between two steps (after the kept save and before the reset; after the reset and before the clean); two presses at once; Undo all twice. An Agent may also do it on purpose to make a copy unmergeable for ever: the person must always have a way out.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, and `ruff`, types and lint for what you touch; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it. Name what only Windows or the real app can show.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing on the base: roads a and b of B1 by merge, by throw-away, by "Save, merge and close all" and by a Session's own merge; Save on a folder holding a sub-project; B2 with a rule added, taken away and changed, and "Bring them back" giving every byte back after each; S1 by `switch -c`, `checkout -b`, `--detach` and a deleted branch.
- `test_history.py`, `test_history_copies.py`, `test_session_copies.py`, `test_copies_archive.py`, `test_merge_writes.py`, `test_team_api.py`, `test_team_close.py` (or the files that hold these today) pass.
- `ruff check joybot-engine` is clean; for a changed screen `pnpm run typecheck` and eslint on the changed files give no error. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report" (30 lines at most) says what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 1 January 2027 on `e00cf18599`; the same day, the orchestrator's two facts from 385 taken in (one hidden save; a lock left behind), and 386's approach read. No code yet. Tried on throwaway folders with the real modules (git 2.56, Python 3.14, Linux). Base: `test_history.py` 56 passed; `test_history_copies.py` 138 passed, 6 skipped; `test_session_copies.py` 38 passed; `test_team_api.py` 94 passed, 1 skipped.

### What the trials showed

B1 (roads a and b), B2 and S1 happen as the review says. Five more, all reproduced: three roads to the same loss, and two that stop every Save for ever.

1. **`git init` inside a folder that is already saved** (`site/`): no list shows it. The merge says removed, and the saves made in there go with it.
2. **A file marked "do not look at it"** (`update-index --assume-unchanged`, `--skip-worktree`): its change is in no list. The merge says it worked, the folder keeps the old words, the copy is deleted.
3. **Undo all's `reset --hard` deletes too, before the clean:** where the last save has a *file* `out` and the folder now has a sub-project or a left-out folder `out/`, all of `out/` is gone.
4. **A lock left behind is not only Undo all's.** A Save that passes its 120 seconds is ended hard by Joyfillia itself, and leaves `.git/index.lock` too. So does any Agent's git that is ended.
5. **A `git init` with no save inside** stops every Save, Undo all and first history with "Try again in a moment", for ever.

### The rule, and who owns it

`history.py`: **nothing is removed unless a save, or the kept save, holds it.** One function answers what is not held: `left_out(folder, wholly=False)`.

- `own`: folders with a history of their own (new ones, pointers saved earlier whose folder holds anything, and with `wholly` a `.git` of any kind or spelling in any folder git lists).
- `ignored`: files the rules leave out (`_kept_out` moves here).
- `marked`: marked files whose bytes differ from the save.
- It also gives the one sentence that says why. `history_copies.py`, `session_copies.py` and `teams.py` pass it on and decide nothing. `_changes` no longer counts a sub-project as a change.

### B1. What Save does with a sub-project

**It leaves it out, by name, and saves the rest.** A new pointer is never written: it names a save that exists nowhere else, so it looks kept and is not. Pointers saved earlier stay as they are. Rejected: taking the files in as ordinary ones (it would pass by the sub-project's own rules, its `.env` included, and split its history); refusing the Save (one `git init` would block the person).

- **Save and share**, one line under the save box: "Not in your saves: app. It has a history of its own."
- **Merge:** the rest is merged and the copy stays: "Merged. The copy is kept, because app has a history of its own and is not in the folder. Move what you need into the folder, then throw the copy away."
- **Before any removal** everything is asked afresh: changes, saves not in the folder, `left_out(wholly)`, and a whole walk for a `.git` or a folder that cannot be read. Any of them: the copy stays.
- **Throw it away** always works after the yes, so no Agent can make a copy stay for ever. The list and the question now name the sub-project instead of "Nothing new". The Session's strip and a team's failed start read the same answer.
- **Marked files, in a copy:** the marks are taken off before its save, only for files that are there, so the work comes in as any change. In the person's own folder they are theirs: named, not touched.

### B2. Undo all

**It judges by the rules of the last save, the ones in force when it is done, and keeps everything before it touches a byte.**

1. A private list: the last save, each changed file, and each new file the *last save's* rules do not hide (`_saved_rules`, already built for the wall).
2. Refused, naming it, when a left-out file or a sub-project stands where the last save has a file or a folder; when a way leads out through a link.
3. A dry run of step 5. Then **one** hidden save.
4. Its ref is written, `refs/joyfillia/undone/<time>`, as today.
5. `read-tree -m -u <kept> HEAD` with the private list, in place of `reset --hard` and `clean`. git removes only what the kept save holds, and refuses before writing if a file changed since it was kept. Then the folder's own list is set to the last save.

**What 385 stands on, kept true and held by a test:** all that was taken away sits in that one hidden save; its first parent is the save the folder went back to; everything taken away is the difference between the two, and nothing else is in it. It is whole before the first byte is touched, so nothing is ever added to it or put on top of it.

Tried with a rule added, taken away, changed, in a new rules file, and in a sub-folder; a file turned folder and the reverse; a marked file; a sub-project beside it: the folder is at its last save and every byte comes back. A file written late is never lost: a changed one refuses the undo, a new one stays.

- **A rule taken away:** `.env` showed as new only because its rule went. It is neither kept nor removed, as the last save would have it.
- **Stops:** before 4, nothing happened. Between 4 and 5, nothing is removed. Inside 5, all is in the kept save, and a second press finishes. The folder's own lock is held only for the last short step.
- **Rejected:** keeping more after the `reset` (the review's "should"): a stop or a slow disk then falls in the middle, and the kept save is rewritten. Leaving the hidden files on the disk: "Bring them back" then refuses.
- **The price:** with a new rules file that hides `node_modules`, those files go into the kept save: 50,000 files, 5 seconds and 200 MB here; slower on Windows. Past git's 120 seconds it refuses with nothing touched. An `.env` under a brand new rule goes into the kept save too, on this computer only (Share sends the branch alone).

### A lock nobody holds

**What the trials showed.** Whether a file is open proves nothing: a git that waits for its editor has the lock for minutes with the file closed. "Some git is running" is too wide: Joyfillia's own looks, and other programs' gits in other folders, would hold it for ever. What does tell them apart: **only a git that was started before the lock was made, and is at work in this very history, can hold it.**

**Nobody holds it** only when all of these are true. What cannot be told counts as held.

1. It is a plain file, and the same one, untouched, for 30 seconds. This only covers programs that lock without a git of their own, for a blink. It never decides alone.
2. No running git program that is older than the lock is at work here: by the folder it stands in, its words, or its settings that name a history (psutil, which the add-on reads in `health.py` today). Found in all three ways of starting it; gone once it was ended; 3 ms here.
3. No program has the file open. On Windows a file in use refuses the move in the next step.
4. The folder is on this computer's own disk. On a shared drive the holder may be another computer.

**Who removes it: Joyfillia, and only when a change it was asked for meets the lock.** Never a look, a timer, or an Agent. In the one place every such call goes through (`history._run`): git has refused before it changed anything, so the lock is moved aside, looked at once more (the same file, else it is put back), deleted, and the call runs once again. So Save, Undo all, a merge, 385's `bring_back` and 386's first save all get it, and neither of those two functions is touched.

**When it is held, or cannot be told:** "Another program has not finished changing this folder's history. Close it, or restart this computer, then try again." After a restart no older git is left, so the next press goes through. Under 30 seconds: today's "Try again in a moment", which is then true.

**Not covered:** a git that runs inside Windows' own Linux, on a Windows folder, is not seen: its lock counts as nobody's after 30 untouched seconds if its editor stands open that long. A shared drive's lock stays until the person removes it. The locks beside the branches (`HEAD.lock`) are held for a blink and stop a save too; the same function can take them later. I propose a known issue for the three.

### S1. A copy that left its branch

- **Listed** when it stands at `.worktrees/<good name>` and has Joyfillia's lock, or its branch is there, or it is on it. Still checked by `_admin` before git runs in it.
- **Its work is what it holds now.** Merge brings in the save the copy stands on, whatever branch or none; for every other copy that is the same save as today. Saves it left behind on its first branch may be an idea the Agent dropped, so they are never merged unasked: the copy stays and says how many.
- **No common start with the folder** (`--orphan`): refused in words, with where its files are.
- **Row and question:** "It left the line of saves it began on. Merging brings in what it holds now."
- Throwing away removes the copy and its own branch. A branch the Agent made stays: it is not ours.

`bring_back_copy` (the copy's, not 385's `bring_back`): `_copy` goes inside the `try`, and the half-made copy is removed by the place `worktree add` was given.

### What it costs on 50,000 files in 5,000 folders (here; Windows will be slower)

- **Each look today:** 118 ms for the folder, 235 ms for a copy.
- **Added to each look:** 37 ms (one read of git's list). For a copy also 16 ms (one look for `.git` in each folder).
- **Only before a removal:** the whole walk, 73 ms. **Only at Undo all:** about 140 ms, plus what is kept.

### Files

- `history.py`: `left_out`, `save`, `undo_all`, `_changes`, and `_run`'s own part for every `add` (`_submodules_left_out`), which now leaves out new sub-projects too. So the first save gets it and **`ensure_history` is not touched** (386's), nor `bring_back` (385's).
- New `history_lock.py`: whose a lock is. The decision is pure; the programs, the clock and the disk are handed in. New `history_holds.py`, pure: from git's lists to the answer and its sentence.
- `history_copies.py` is at 599 lines: `_listed` and `_admin` move to a new `copies_found.py`, the rule of which folders are our copies.
- `session_copies.py`, `teams.py`, `plugin_api.py`: the answer passed on.
- Screens: `SaveAndShare.tsx`, `Copies.tsx`, `copiesList.ts`, `chat/copies.ts`, `team/api.ts`, `history.ts` and the three words files. One line where a line stands today.

### Slices, each with the tests seen failing first

1. **B1, never removed:** roads a and b, two levels down, `.git` as folder, file and link, empty, with no save, a real submodule, under a left-out folder, in a saved folder; by merge, by Session merge, by "Save, merge and close all"; `drop_unused`; the list before a throw-away.
2. **B1, Save:** sub-project named and left out, the rest saved, with and without a save inside; first history; an old pointer kept.
3. **Marked files**, both marks, by merge and by Undo all.
4. **B2:** the cases above, "Bring them back" byte for byte after each; the two refusals; a stop before, between and after; a late write; two presses at once; Undo all twice.
5. **The lock:** a git ended hard in the middle of a Save and of Undo all, then the next press goes through; a commit with its editor open is never touched, started in each of the three ways; a git in another folder, or started later, does not count; a lock that changes or is replaced between two looks stays; a lock that is a link or a folder; programs that cannot be read; two presses at once.
6. **S1:** `switch -c`, `checkout -b`, `--detach`, a deleted branch, `--orphan`: listed, merged, thrown away, saves left behind.
7. **`bring_back_copy`**, then the doors and the screens. "Done when", the Report.

### Existing tests that must change (named, not touched yet)

- `test_history_plants.py` pins how many git calls each call makes, and the history's files. The numbers of `changes`, `save`, `undo_all`, `ensure_history` (one more listing for each `add`), `copies`, `make_copy`, `merge_copy`, `throw_away`, `kept_files` and `bring_back_copy` move; the new files join its list. No plant is loosened.
- I found no test that holds B1, B2 or S1.

### Risks

- **With 386.** One of its cases changes under mine: a folder with an inner `git init` that holds no save will no longer fail its first save; it is left out by name. 386's test for a failed first save needs another cause (a link that leads out, a slow git). Its slice 2 also removes the lock with the whole `.git`; the two do not meet.
- **With 385.** Its contract holds (above). We both edit `history.py`, `SaveAndShare.tsx` and the pinned numbers. Whoever joins second runs both sets.
- **`_saved_rules` rewrites rules to one list.** If it reads an odd pattern otherwise than git, the file is kept and removed, or left and shown. Neither loses it.
- **Still open:** saves made with no branch and then left by switching back stand only in git's own log of moves; they go with the copy. And an Agent writing in the instant between the last look and the removal: the doors refuse while a call runs.
- **Only Windows or the real app can show:** `.GIT` and `GIT~1`, junctions, a file in use half-way through Undo all, line ends under git's Windows setting, the speed.

### The two questions

Today's problem: yes, each road is shut before anything is removed. The next change: easier, since whoever adds a removal asks one function. Against it: `history.py` (1,942 lines) grows by about 70; the brief puts the rule there. I name it as debt, with 385's.

### Questions, each with my proposal

1. **Marked files and the two `reset --hard` cases** were not in the review. Take them in? I propose yes: same loss, same function.
2. **Saves left behind** on a copy's first branch: keep the copy and say so, never merge them unasked. Agreed?
3. **Undo all keeps what a brand new rule hid** (`node_modules`, `.env`) at the price above. Agreed?
4. **The wait:** the screen gives up on Undo all after 30 seconds. I propose 180 for that press, by the one `LONG_WAIT_MS` that 386 proposes.
5. **The lock:** Joyfillia removes it by the four conditions, without asking the person. Agreed? The other choice is a question to the person, who cannot know the answer.
6. **The three new files** and the screens' files "In scope" does not name.

## Report

- **Built.** Nothing is removed unless a save holds it, by one rule in `history.py` (`look`, `at_stake`). A copy with a sub-project, a file its history leaves out, a folder nobody may read, a save left behind, or a look that failed stays and says why. Save leaves a sub-project out by name. Undo all takes away only what its one hidden save holds (its first parent is the save gone back to: 385's contract). A changed file marked "do not look" comes in with a copy's merge; in the folder it is only named. A copy that left its branch is listed, merged as it stands, and thrown away without the Agent's branch. `bring_back_copy` leaves no half-made copy. A lock nobody holds goes at the next change.
- **The lock, by your four conditions.** Only `GIT_DIR`, `GIT_INDEX_FILE` and `GIT_WORK_TREE` are read, only of programs named git, and nothing of them is kept, logged or shown. Once in a call: a second lock in the same call is told ("Try again in a moment") and stays. The log line, under `joyfillia.history_lock`: "a lock nobody held was removed from the history of Kigali Cakes, 99 seconds old": the name of the Workspace's folder, never its path. It is written in `history_lock.free`, where the age is known, and not in `_run`. It is its own commit, `6614108e92`, but it needed three more after it: the lock's part of `79f634e20f`, `6230e2a1dd` and `026256448c`. I did not rewrite pushed commits.
- **Joined with 385 and 386** (`origin/joint-191` at `3028631bbb`, a merge, `984ad7549e`; what I changed on top is `39c6b68e45`). `bring_back` and going back to an older save now ask one function, `_own_beside_the_saves`: refused only for what a Save would take in. A sub-project there never stopped them, since `_changes` no longer lists it. I did find a fault beside it, and mended it: an older save with files at `app/` was written into a sub-project standing at `app` now. An older save now leaves that folder alone and names it in the question. What Undo all took is refused instead ("in the way: app"), because leaving it out would have let it go for good. Six tests, each road before and after Undo all. Small: about 25 lines in `history.py` and `history_back.py`.
- **Commands run** (Linux, 1 January 2027). The add-on's new tests were seen failing first; of the lock's first 17, 10 fail with the old `history.py`, and the 4 for your conditions failed before their code. Not seen failing: the screens' new tests, and the Session and team tests of a copy that left its branch. They were written with or after their code.
  - Before the merge. The files of "Done when", with the new ones (archive and merge-write tests live in `test_history_copies`, close-all in `test_team_api`) and `test_history_plants` whole: all pass but `test_history_online.py::test_send_back_1_finding_6_a_push_the_online_copy_declines_says_so`, known from review 382.
  - The rest of the add-on's tests (148 files): 13,820 passed, 13 failed. 11 of them fail on the base here too. 2 were mine (`test_system.py`, direct questions about the system): mended, the file passes.
  - Screens: 2,694 passed. Typecheck (its four parts run side by side: one run ran out of memory), eslint on the changed files, `ruff check joybot-engine`: no error. The engine diff prints nothing. Diff read for keys: none.
  - **On the code merged with 385 and 386:** the files of "Done when", the new ones and 385's: all pass but the same online test. Screens 2,735 passed; typecheck, eslint (44 files) and ruff clean; the engine diff prints nothing. The rest of the add-on's tests: 13,908 passed, 11 failed, none mine: 9 failed on the first base here too, 2 on `joint-191` itself (`test_system.py`).
  - **Merged once more, with 388** (`joint-191` at `09ac011d91`, merge `fcaa38c961`, no conflict): "Done when", `test_history`, `test_history_back`, `test_history_plants`, `test_api`, 388's two files and `test_system`: 3,343 passed, 3 failed, the online test and the two of `joint-191` in `test_system.py`. The whole panel and the other screens: 2,747 passed. Typecheck clean, eslint no error, the engine diff prints nothing. The rest of the add-on's tests were not run again after this merge.
- **Existing tests changed:** `history.test.ts`, one line: Undo all now waits 180 s (it held the 30 s fault). `test_history_plants.py`, the counts, old to new: `ensure_history` 9 to 10, fresh 10 to 11, `changes` 3 to 4, `save` 12 to 14, `undo_all` 14 to 21, `make_copy` 17 to 18, `merge_copy` 39 to 43, a merge that changes a saved file 40 to 44, `kept_files` 8 to 11, `keep_folders_version` 31 to 33, `bring_back_copy` 33 to 34; public calls 31 to 37; the three new files join its lists. `bring_back` 15 to 16, `look_back` 11 to 12, `back_to` 17 to 18 (the look); public calls 41 with 385's. No plant was loosened. `test_history.py` and `test_team_api.py`, one cause each: 386 made a first save fail with an inner `git init`, which now goes through, so git's refusal is stood in for, and a new test holds that a team starts beside such a folder. 386's sentence for that failure named the same cause; it now says "A file in it may be in use, or closed to you. Close what uses it, then try again."
- **Who takes "no changes" for "nothing at stake", and what each asks now.** `_remove` and `drop_unused`: `at_stake` and the saves. `teams._take_back`: saves, changes, left out and sub-projects, all known to be none. `teams._copy_in_the_way`: `held`. Only what may be written or saved, so `_changes` is enough: `make_copy`, `merge_copy` (on the folder), `keep_folders_version`, `teams.start`, `may_close`, `_not_in`, `get_latest` (it refuses what it would write over), `merge_writes._put_back`, `own_words`. `bring_back`, `look_back`, `back_to`: `look`, by `_own_beside_the_saves`. The guard's watch (`worker_wall`, `history_watch`, `keep_unsaved`) has its own look and never used `_changes`. The night: no use found.
- **Cost on 50,000 files in 5,000 folders:** a look at the folder 160 ms (was 118), at a copy about 270 (was 235), before a removal 280. Undo all of one file 3.2 s, not the "about 140 ms" of my approach: it reads every file again, as before this brief (the base was not timed). With 50,000 files behind a new rule: 6.9 s.
- **The standard.** Owner: `history.py`; `history_holds` (words), `history_lock` (whose a lock is), `copies_found` (which folders are copies). Rules touched: 1, 2, 4, 5, 8, 14, 16, 18, 20, 28 (`VERSION` is yours), 29, 30. **Debt that rose:** `history.py` 1,942 to 2,150 lines before the merge, 2,405 with 385's and 386's (rule 4; owner: whoever next splits it, Undo all and the look first) and one more private read, `folder._network` (debt 6, until brief 237d).
- **Two questions.** Today's problem: yes, each road is shut before anything is removed. The next change: easier, whoever adds a removal asks one function; harder in one way, `history.py` is longer.
- **For known issues:** (1) "Saves made in a copy on no branch, and then left by switching away, are on no list. They go when the copy is merged or thrown away." (2) "A lock left by a git inside Windows' own Linux is not told from one in use, and may be removed after 30 untouched seconds. A lock on a shared drive stays until a person removes it. `HEAD.lock` and the branches' locks are not looked at." (3) the online test above.
- **For whoever joins:** `LONG_WAIT_MS` is now the one in `brain/api.ts`. `ensure_history` itself is untouched. `test_system.py` fails twice on `joint-191` itself, without my work: 385's `history_back.py` and one line of `_may_go_to` ask the system directly. I left it: the fix belongs in `system.py`.
- **Not done, not seen:** nothing was looked at on the real app, and there is no picture. Only Windows can show `.GIT` and `GIT~1`, junctions, a file in use in the middle of Undo all, a lock a program has open, line ends, and the speed.
- **Branch and commits:** `room/384-no-work-is-lost-by-a-merge-or-an-und-agnx`. Slice 1 `b911047051`, 4 `23ea7e7ebf`, 3 `0679ef06a6`, 6 `b263a065f0`, 7 `e2e939ce08` and `591be9951c`, 5 `6614108e92`, `79f634e20f` and `6230e2a1dd`. **Surprising:** nothing.

## Verification

1 January 2027, the Boss.

- Read, whole: the add-on's diff, the screen's, and what came with the join (the folder with its own history that stands where an older save had files). In scope. No new dependency, no key, no test loosened; the raised counts in `test_history_plants.py` are the new git calls, named.
- The lock: removed without asking, by the four conditions, as ruled; the log line names the Workspace's folder only.
- Joined on `joint-191` (`2745640a21c`) with 385, 386 and 388; no conflict left.
- **Not run here:** every test, types, screens, the real app (the computer is held by the whole suite of 190).
- The two failures in `test_system.py` are 385's, and go to brief 391. Waits for: review by another model (390).

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January:** a Session's copy held a folder with its own history and one save in it. "Merge into the folder" brought the work in, kept the copy and said why, by name. "Throw it away" then removed it whole, read-only files too. "Undo all" left such a folder alone, and the panel names it.
- **Not run on the real app:** a lock left by a stopped git; a file held open during a merge.
