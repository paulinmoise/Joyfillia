# 386: a team starts in any folder, its reports hide nothing, and a long merge is waited for (review 382, S4, S5, S6, N3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (a worker's words reach the Boss; a first save is made)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet). "Done when" compares against it
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first), push, and stop until it is approved

## Goal

Four small faults where a team meets a person. **S4:** a worker's report reaches the Boss with invisible signs kept (hidden letters, direction marks, in file names too): the Owner cannot see what the Boss reads. **S5:** "Merge into the folder" gives up after 30 seconds and says it was not done while it goes on. **S6:** a team on a folder with no history is turned away, though the ledger (21 November) says the folder gets one the first time a team needs it. **N3:** on a copy, an answer made only of Joyfillia's own lines says "The changes are in Save and share", where they are not.

Each rule has its owner: what the Boss reads, `reports.py`, by `shown.visible`, the one list of what does not show; how long a press waits, the one place the other long presses say it; the first save of a team, `teams.py` by `history.py`; the line, the component of brief 379. Does it solve today's problem; does it make the next change easier.

## Read first

- `joybot-engine/addon/joybot/reports.py` (`290-318`), `board.py:391`, `shown.py` (`visible`, `unseen_said`), `teams.py:200-260`
- `apps/desktop/src/plugins/joybot/chat/copies.ts`, and how "Merge what is done", "Save, merge and close all" and `team/api.ts` wait longer; `screens/SplitDialog.tsx:345`; brief 379's Report for the line
- `docs/decisions/ledger.md`, the rulings of 21 and 23 November on the folder's history and the Boss; `design/screens/JF-03`
- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `docs/process/briefs/382-closing-review-of-stage-3.md`, Report: the findings named here, each with its lines

## In scope

- The files above and their tests; the words that change in `i18n/en`

## Not in scope

The Boss merging or sending a worker back: ruled out on 1 January (ledger). What a merge keeps or removes (brief 384). Save and share's rows (brief 385). The engine's folders, existing tests (a test that holds the old fault is named in the Report before it is changed), CI config, "Done when", `VERSION` (the orchestrator sets it).

## Constraints

- **Ruling of the orchestrator, to build by:** the dialog that starts a team says, where the folder has no history, that Joyfillia will start one and make a first save of what is there now, before the press; the press does both and then starts the team. Nothing is started without that sentence having been on screen. A folder too large, or that cannot be kept, is refused in words, and nothing is half made.
- A report is made safe where it is put together for the Boss, once, not at each reader.
- No new layout: a line where a line stands today.
- git is run only through the add-on's own way of running it (`history._run` and its siblings): its settings are what keep a folder's own git rules from running.
- Every sentence a person reads is plain, true, in Joyfillia's words (`docs/GLOSSARY.md`), and never names git. No new dependency. The documents name no other product.

## Threat note

A worker that read a planted page writes a report the Owner cannot see whole: hidden letters that give the Boss orders, a direction mark that turns a file's name round, in the words, the file names, the worker's name, a command's output shown in its pane (brief 363: say whether it has the same fault). Real languages must stay readable: Arabic, Hebrew, Hindi, emoji. A first save of a folder that holds keys or a very large file: what does the existing first save do, and is it said.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, and `ruff`, types and lint for what you touch; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it. Name what only Windows or the real app can show.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing first: hidden letters and marks in every part of a report the Boss reads; a team started in a folder with no history, in an empty one, and in one that is refused, with nothing half made; the merge's wait; N3 on a copy and off one.
- `test_team_reports.py`, `test_team_api.py`, `test_history.py`, the dialog's, `copies.ts`'s and the chat's tests pass.
- `ruff check joybot-engine` is clean; for a changed screen `pnpm run typecheck` and eslint on the changed files give no error. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report" (30 lines at most) says what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

**Read and probed on the base** (`e00cf18599`; Linux, Python 3.14, git 2.56, throwaway folders). Base tests: add-on 787 passed, 1 skipped (`test_team_api`, `test_history`, `test_team_report_doors`, `test_team_reports`, `test_session_copies`, `test_teams`, `test_long_acts`, `test_shown`, `test_task_work`); screens 319 passed (the dialog, `chat/`, `team/`, the thread's own-lines test).

- **S4 holds.** `words()` lets U+202E, U+2066, tag letters and zero-width signs through in the Agent's name, the job's title, the summary and the file names.
- **A worker's pane (brief 363) does not have the fault:** `task_work._seen` already draws commands and output by `shown.visible(lines=True)`, and that keeps Arabic, Hebrew, Hindi, Persian and emoji readable.
- **S5:** one merge can run several git calls of up to 120 s each, so a longer fixed wait only moves the false sentence. "Merge what is done" and "Save, merge and close all" do not wait longer: they go through `long_acts.py` and the screen asks again.
- **S6:** an empty folder works already. **A failed first save leaves a half-made `.git`**, for Save and share and "On a copy" too: seen with a link that leads out, with an inner folder whose own history has no save, and when git is too slow. After the slow one an `index.lock` stays and the next try is refused as well.
- **The first save today** takes in everything that is not ignored, `.env` and `id_rsa` too, and no screen says so. It has no size limit, only git's 120 s (500 MB took 12.5 s here). The words are then "took too long … try again", which does not help.
- **The press of "Start N workers" also gives up at 30 s**, and a first save makes that likelier.

**Slices, each with its failing test first**

1. **S4, `reports.py` by `shown.py`.** `task_work._seen` (line by line, tabs kept) moves to `shown.py` as the public `visible_lines`, and `task_work.py` calls it, so there is one way. `words()` draws the name, title, summary and each file name once, there. The summary is cut again after drawing (4,000 letters), since one sign becomes up to ten. Fails first: each kind of sign in each of the four parts; the scripts above and emoji unchanged; a summary of only hidden letters stays short; the fence still stands twice.
2. **S6, `history.py` (`ensure_history` only).** When this call made the `.git` and the first save fails, that `.git` is removed, only while it holds no save, and the refusal says why in words: too large, or cannot be kept. A `.git` that was there before is never touched. Fails first: the three cases above leave no `.git` and every file byte for byte; a second try works once the cause is gone.
3. **S6, `teams.py` and its door.** `first_save: true` is sent only by the dialog that showed the sentence; without it a folder with no history is refused, so the existing test at `test_team_api.py:226` stays as it is. Everything else is checked first (workers, Budget, board). Then, holding the folder (`one_at_a_time`), the first save is made with the notes folder kept out, the history check takes in what Joyfillia made, and the team starts as today. Fails first: a folder with files, an empty one, a refused one (no Mission, copy, Task or `.git`), a wrong worker (no history made), a second press at the same time.
4. **S6, `SplitDialog.tsx`, `team/api.ts`, `i18n/en/team.ts`.** In the place of today's two lines: "This folder has no history yet. Starting the workers keeps one from now on, and first saves everything in it, files with keys or passwords too. The history stays on this computer unless you share it." Start is then enabled. If the folder could not be read, or the add-on refuses for no history, the folder is read again and the sentence shown before another press. The start waits 180 s, and no answer is said as no answer ("The workers may still be starting. Look at Missions before you press again."), not as "did not start".
5. **S5, the doors, `copies.ts`, `OnACopy.tsx`.** The Session's merge goes through `long_acts`: the door answers with its run, a new door gives its state, and `copiesApi.merge` asks each second until it ends, so the strip gets the same answer as today. A strip that is opened while a merge goes on takes it up. If the engine was closed in between, it says it cannot tell, and that pressing again is safe (it is: `merge_copy` goes on from what is there). `make` ("On a copy") gets the 180 s too. Fails first: a merge held past 30 s is "Merging…" and then done; a refusal and a clash arrive in words; a second press starts nothing.
6. **N3, `i18n/en/shell.ts`.** One sentence, true in both places: "Done. The changes are ready for you to save or merge." Each message is turned into words once and kept, before the add-on has answered whether the Session is on a copy, so two sentences could show the wrong one and keep it. Fails first: the sentence names no place, on a copy and off one.

**Outside the files named, needs your yes:** `dashboard/plugin_api.py` (the doors), `task_work.py` (two lines, slice 1), `OnACopy.tsx`, and `brain/api.ts` for one `LONG_WAIT_MS`, with `history.ts` and `shell/copiesList.ts` using it in place of their own two (same value).

**Existing tests that hold the old fault, to be changed:** `SplitDialog.test.tsx:199` (sent to Save and share, no start); `ownLines.test.ts:156-158` and the third test of `assistant-message.joybot-own-lines.test.tsx` (the untrue sentence); `test_session_copies.py:267` (reads the merge's end from the press itself).

**Risks**
- Slice 2 deletes a `.git`. It is held to: made by this very call, no save in it, no link followed. On Windows git's files are read only, so it is removed by `system.remove_tree`, which handles that.
- Briefs 384 and 385 also change `history.py`; I stay inside `ensure_history`.
- If the first save works and the team then fails, the history stays: it is whole, and deleting a save would be worse. The refusal says so.
- An inner folder with its own saves is kept only as a pointer, so a worker gets it empty. That is B1, brief 384's; not mended here.
- "On a copy" makes its first save without keeping the notes folder out (`session_copies.py:373`). Found, not in scope, left alone unless you say so.
- Only Windows or the real app can show: removing a `.git` with read-only files or one in use, a really long merge, the dialog's look.

**Questions, with what I do if you only say yes**
1. A size limit for the first save? I add none: git's 120 s decides, and the words say "too large".
2. Keys in the first save: say it, or leave such files out? I say it. Left out, the workers would lack a file they need, and Save takes them in today.
3. The merge through `long_acts` (slice 5), or only a 180 s wait? I take `long_acts`.
4. One sentence for N3, or two? I take one.

**The two questions.** Today's problem: the four faults, and the half-made history behind S6. The next change: easier, since each rule stays with one owner (`shown.py`, `history.py`, `long_acts.py`) and a third long press needs no new way.

**The check:** "Done when" as written, plus `test_session_copies.py`, `test_task_work.py`, `test_shown.py`, `test_history_plants.py` (its count of git calls may not rise). `VERSION` is left to you.

## Report

- **Built** (`1be6bedd67`; all six slices as approved):
  - **S4:** every part of a report (name, title, words, file names) is drawn once, in `reports.words`, by `shown.visible_lines`: now the one way, used by a worker's pane too. That pane (brief 363) did not have the fault. Arabic, Hebrew, Hindi, Persian and emoji stay as written.
  - **S6:** the dialog says it ([picture](../daily/2027-01-01-386-a-folder-with-no-history.png)), the press makes the history and the first save, then the team. Without that sentence on screen the add-on refuses.
  - **A failed first save** leaves nothing, for all three callers. The `.git` is taken back only if it holds the mark this call wrote and surely has no save; it is moved aside inside the folder, then removed. If the move fails, nothing is removed and the words say so.
  - **Notes folder:** `ensure_history` itself now keeps it out for all three callers, "On a copy" too. It took a few lines; `notes.kept_out` is gone.
  - **S5:** "Merge into the folder" goes through `long_acts`. Its state is given only to the Session the copy is bound to. A strip opened again takes up a merge that goes on.
  - **N3:** one sentence: "Done. The changes are ready for you to save or merge."
- **Keys and Share: nothing.** `history_online.share` (`:217-245`) pushes the saves as they are. No file is looked at for a key, and nothing is held or asked. So a `.env` in a first save goes online at the first "Share them". (The web page's own publish does check, `publish.py`.) Needs a ruling.
- **Seen failing first:** on the base 52 of the new or changed add-on tests and 18 of the screens'. Ten rules broken on purpose: nine caught at once; the tenth (our own new history raises no card) had a weak test, now mended and caught.
- **Run** (Linux, Python 3.14, Node 26.15.1):
  - `test_team_api` 104 passed, 1 skipped. `test_history`, `test_team_reports`, `test_session_copies`, `test_team_report_doors`, `test_teams`, `test_long_acts`: 238 passed.
  - `test_history_plants` 1,418 passed, 20 xfailed; its count of git calls is unchanged. `test_shown`, `test_task_work`, `test_notes`, `test_import_cycles`, `test_folder`: 1,291 passed, 19 skipped.
  - All our screens: 213 files, 2,705 passed. `typecheck` exit 0. eslint on the changed files: no error. `ruff check joybot-engine`: All checks passed. The engine diff prints nothing.
- **Existing tests changed, beyond the four you approved,** each for the same old fault: `CopyChip.test.tsx:93` and `team/api.test.ts:47` (held the 30 s wait), `copies.test.ts` (read the merge's end from the press), `test_notes.py:533` (the caller named the notes folder).
- **Files beyond your two lists:** `folder.py` (`kept_out_of_history`), `notes.py` (one function out), `team/merging.ts` (one `export`).
- **The standard:** owners `shown.py`, `history.py`, `teams.py`, `long_acts.py`. Rules 2, 7, 8, 13, 16, 20, 29, 30 kept. Rule 4 broken: `history.py` grew by 51 lines (1,993), since I was to stay in `ensure_history`. Rule 28: `VERSION` is yours to raise.
- **The two questions:** today's four faults are solved in tests. The next change is easier: a new part of a report is a line in one table, and a third long press has its way ready.
- **Not done, not seen:** Windows, the real app, a real team or Agent, the whole add-on suite, the build. Only Windows can show a `.git` with read-only files or one in use; only the real app a merge of minutes.
- **Left open:** git's own `init` runs a moment before our mark is written, so a history another program makes in that moment would be taken for ours; it is then removed only if it has no save. "Throw it away" and Save and share's "Start keeping its history" still wait only 30 s.
- **Joining:** tried against the branches as pushed now: 384 and the joint branch give no conflict; 385 gives one, the import lines at the top of `history.py` (keep both).

## Verification

1 January 2027. Report and whole diff read: built as approved; the four extra existing tests held the same old faults and none is weakened; the removal of a half-made history is held to a mark this call wrote. Joined on `origin/joint-191`. **Share and keys: a real gap, ruled and briefed (388).** Waits for its review by another model, the run on Windows, and the real app.

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January, free model:** in a folder with no history the team's window says so; Start made the history and a first save without the notes and without the folder that has its own. A file named with a hidden direction sign stood in the worker's report as `invoice[U+202E]gpj.txt`. "Merge what is done" brought it in.
- **Not run:** a merge of minutes.
