# 385: a save can always be brought back, and so can what Undo all took away (review 382, S2, S3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (it writes over a person's files)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet). "Done when" compares against it
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first), push, and stop until it is approved

## Goal

The panel says "A save can always be brought back", as the approved drawing JF-11 does, and no button does it. "You can bring them back" after Undo all holds only until the person leaves the view or any file changes. Make both true: in "Saved", a save can be brought back; what Undo all took away stays listed until it is brought back or the person lets it go.

The rule belongs in `history.py` (what a folder can go back to, and how nothing is lost on the way); the panel only asks it. Does it solve today's problem; does it make the next change easier.

## Read first

- `design/screens/JF-11-save-and-share.png`; `docs/plan/stage-3-design.md`, paragraph 6
- `joybot-engine/addon/joybot/history.py`: `save`, `undo_all`, `bring_back`, `_saves`, `_UNDONE`; its doors in `joybot-engine/addon/joybot/dashboard/plugin_api.py`
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx`, `history.ts`, `i18n/en/shell.ts`, and brief 365's part "Copies" in the same panel (the same shape of row and question)
- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `docs/process/briefs/382-closing-review-of-stage-3.md`, Report: the findings named here, each with its lines

## In scope

- `history.py` (new functions and `bring_back`), its doors, `SaveAndShare.tsx` and the parts it is made of, their words, tests
- One proposal picture beside JF-11, in `docs/process/daily/`, at the approach: the row with its control, the question, the line for what was undone

## Not in scope

What `undo_all`, `_changes` and a copy's removal keep or delete (brief 384 changes them at the same time: do not touch those functions, call them). Going back part of a save, comparing saves, anything online. The engine's folders, existing tests (a test that holds the old fault is named in the Report before it is changed), CI config, "Done when", `VERSION` (the orchestrator sets it).

## Constraints

- **Ruling of the orchestrator, to build by:** bringing back an old save makes the folder's files as they were at that save, as changes not saved yet, on top of everything: no save is ever removed or rewritten, and the next Save keeps it. It is refused while the folder has changes not saved, with the sentence that says so. Files the history never kept are not touched. The person is asked once, in a question that says what will change (how many files) and that the newer saves stay.
- What Undo all took away: one row each, with when and how many files, "Bring them back"; kept ones are not removed by time. Say in the approach how one is let go, or that none is.
- The panel never reads a list kept only on the screen.
- `RemoveItem.tsx` is the pattern for a question that holds what it was opened about.
- git is run only through the add-on's own way of running it (`history._run` and its siblings): its settings are what keep a folder's own git rules from running.
- Every sentence a person reads is plain, true, in Joyfillia's words (`docs/GLOSSARY.md`), and never names git. No new dependency. The documents name no other product.

## Threat note

A press that writes over work is the harm. Try: a save that holds a link out of the folder or a name Windows cannot write; files in use; a file the history leaves out standing where the old save has a file or a folder; a folder now where a file was; two windows; an Agent writing while it runs; a stop half-way (what does the person see, and can they go on); an id that is not a save of this folder, a hidden ref's id, a remote's commit; a copy's folder in place of the folder.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, and `ruff`, types and lint for what you touch; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it. Name what only Windows or the real app can show.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing first: back to an older save and forward again, byte for byte; refused with unsaved changes; each row of the threat note that the sandbox can show; what Undo all took away listed after the panel is closed, after a save, after a second Undo all, and brought back.
- `test_history.py`, the history's door tests and the panel's tests (`SaveAndShare*.test.tsx`, `history.test.ts`) pass.
- `ruff check joybot-engine` is clean; for a changed screen `pnpm run typecheck` and eslint on the changed files give no error. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report" (30 lines at most) says what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 1 January 2027 on `e00cf18599`. No code yet. The picture for the Owner: [2027-01-01-bring-a-save-back.png](../daily/2027-01-01-bring-a-save-back.png).

### What a trial showed (git 2.56, throwaway folders, Linux)

**Today's "Bring them back" itself loses or changes work.** It writes the whole folder as it was (`restore --source=<kept> -- .`, `history.py:726`). That was nearly safe while the button lived for seconds. It is not once a row stays for weeks:

- **A newer save is taken out of the folder.** Undo all, save something else, bring back: a file changed by the newer save goes back to its old words, and a file it added is removed. Both stay in the save.
- **A file the history leaves out is written over,** with no word and no copy: `keys.txt`, ignored now and a saved file then. This one is lost for good.
- **A change git was told not to look at** (`update-index --assume-unchanged`) is written over, because the list of changes is empty. Also lost for good.

An old save brought back the same way would do the last two as well. git's own two-save write (`read-tree -m -u`) also writes over ignored files, and replaces a folder that holds one. So the checks must be ours, before git writes.

### The rule, and who owns it

`history.py`: **a folder goes back to what a save or an Undo all holds only from a folder with nothing unsaved, and only after every file it will write or remove is known to be in the last save.** One private function, `_go_to(folder, last, target)`, does it for both. Four public calls, each in `one_call()`:

- `look_back(folder, save)`: how many files would change, and `seen` (the last save at that moment). Writes nothing.
- `back_to(folder, save, seen)`: does it. Refused when the last save is no longer `seen`, so the question's number was true for what is done.
- `undone(folder)`: what each Undo all took away, newest first: id, when, how many files.
- `let_go(folder, kept)`: see "Letting go".

`bring_back(folder, kept)` keeps its name and answer, and changes inside: it brings back **only the files that Undo all took away**, each as it was then. A newer save's other files stay. Where a newer save changed the same file, the brought-back one shows as a change not saved, and the newer one is still in "Saved".

What can be decided without git or the disk (is a name plain and one Windows can write, does a link lead out, what stands in the way) goes in a **new file, `history_back.py`**: pure functions with their own tests, platform handed in, importing nothing of `history`.

### How it writes

1. **Is it a save of this folder:** a whole id, a commit itself, and in the last save's own past (`merge-base --is-ancestor`). A hidden save's id, a remote's commit that was never brought in, a tag, a word: one refusal, 404. A copy's folder is refused by `_with_history`, as today.
2. **Nothing unsaved:** `_changes`; then each file to be changed or removed is compared with the last save by its bytes (`same_as_saved`), which the trick above cannot fool.
3. **Refused before a byte is written, naming the first file:**
   - a file the history leaves out standing where a file or a folder must go, or inside a folder that must become a file;
   - a way that leads out through a link, and a link in the save that leads out of the folder;
   - on Windows, a name it cannot write (`aux.md`, `a?b`, a dot or blank at the end), and a file open in another program;
   - a file's content missing from the history, or not enough room on the disk.
4. **The write:** git's two-save write, with a private list of files in a temporary place. git then checks each file's time once more, writes each file with the save's own rules for line ends, and never writes through a link. The folder's own list is not locked while it runs.
5. **After it, for a save:** the folder's own list is set to that save, all as changes not saved. So the next Save keeps exactly that save, even a file it held that is ignored now (tried: without this, Save misses it). For Undo all's files the list stays at the last save, so a file now ignored does not slip into the next Save.
6. **Undo all's hidden save is dropped last,** when every file is in the folder.

A folder inside the save that has its own history is never written or removed. The question says so by name.

**A stop half-way** (the engine ends, the disk fills, two minutes pass). Tried by ending git in the middle: some files were as in the old save, the rest as in the last one, and nothing was locked. Every file it replaced is in the last save, so nothing is lost. The person sees those files under "Not saved yet", and Undo all goes back. When Joyfillia itself is still there it says: "It stopped part-way. Nothing is lost: what came back is under Not saved yet. Use Undo all, then try again." I put nothing back by itself: an Agent may have written in between, and one story serves a stop and a crash.

**What stays open:** an Agent that writes in the moment between step 2 and git's own write of that file. git refuses it if the file's time changed before it began; within the write itself (about 1 second for 10,000 files here) a change to a file not yet written can be lost. The same gap is in every merge today. Closing it needs Agents held during the write; I do not propose that here.

### Letting go

Each row has "Let them go", after a question that says they cannot be brought back. It is the only thing that removes a row without bringing it back: nothing goes by time or by number. The door asks for `yes: true`, as throwing a copy away does, and removes only that row's hidden save. Without it the rows could only grow.

### The screen

- **"Taken away by Undo all"**, between the save box and "Copies", only when there is something in it. The three newest are shown, then "Show all 12". It has its own query every 30 seconds and after each press, so the 4-second ones cost nothing more.
- **"Saved":** each row but the newest has "Bring it back". The press first asks `look_back`; the question holds that answer and never changes under the person (`RemoveItem.tsx`). If a save was made meanwhile, it is refused and asked again with the new number.
- A refusal is shown in the part where the press was. The `kept` state and its effect leave `SaveAndShare.tsx`. Nothing is kept only on the screen.
- The wait for these two presses is 180 seconds, longer than git's own limit, as for the online copy.

Words, as in the picture. Refused with unsaved changes: "Save or undo what changed first, then bring this back." (today's sentence).

### Files

- `history.py`, new `history_back.py`; `plugin_api.py`: four doors under `/folders/history/` (`look-back`, `back-to`, `undone`, `let-go`), the two that write in `one_at_a_time`, and `let-go` too.
- `history.ts`; new `shell/Saved.tsx` (the list moves out of `SaveAndShare.tsx`, which gets shorter) and `shell/Undone.tsx`; `i18n/en/shell.ts`.
- Tests: `test_history.py`, new `test_history_back.py`, `test_api.py`; `history.test.ts`, `SaveAndShare.test.tsx`, new `Saved.test.tsx`, `Undone.test.tsx`.

### Slices, each with the tests seen failing first

1. **`bring_back` made safe.** A newer save's files stay; an ignored file in the way, and a hidden change, are refused and keep their bytes. These three fail on the base.
2. **`look_back` and `back_to`.** Back and, after a Save, forward again byte for byte (text, CRLF, binary, empty, deep folders, an executable file); every older save still listed with the same id; the next Save holds exactly the old save; refused with unsaved changes, with an old `seen`, with each wrong id.
3. **The threat note**, one test a row: links, odd names (platform handed in), a folder where a file was and the reverse, two presses at once, a file written between the look and the press, git ended in the middle and then Undo all and a second try.
4. **`undone` and `let_go`.** Listed after a save, after a second Undo all, and read by a fresh process; gone once brought back; let go only with `yes`, and only that one.
5. **The doors**, then **the screen:** closed and opened again, the question holding still, both refusals, two windows.
6. "Done when", the Report.

### Existing tests that must change (named, not touched yet)

- `SaveAndShare.test.tsx`: "then offers 'Bring them back' until the next change" and "stops offering 'Bring them back' after a save" hold the old fault (S2).
- `test_history_plants.py`: it pins how many git calls each call makes and how many public calls there are. `bring_back` rises from 6, the four new calls are added to its lists, and 31 becomes 35. No other number changes.

### Risks

- **Brief 384** changes `undo_all` at the same time. I rely on one thing: **the hidden save's first parent is the save Undo all went back to, and all it took away is in the difference between the two.** If 384 keeps the files in a second hidden save on top of the first, they must be one. Please pass this on. Whoever joins second runs both sets of tests.
- **"Always" has edges:** the list shows the newest 200 saves, so an older one has no button; and a save is refused for the reasons in step 3. I propose a known issue for the 200, not a longer list here.
- **Cost:** counting 200 rows of 10,000 files each took 3.2 seconds the first time, so each count is remembered by its id, which never changes. The look at a save took under 0.2 seconds on 50,000 files; the write of 10,000, 1 second.
- **Only Windows and the real app can show:** a file in use, names that differ only by case, links and junctions, long paths, speed with an antivirus, the look.

### The two questions

Today's problem: yes, both sentences on the panel become true, and a loss in today's button ends. The next change: easier, since anything that puts saved files back has one checked road. Against it: `history.py` is 1,942 lines and the standard says it may not grow; it will, by about 120. The brief puts the rule there, and existing tests call `history.bring_back`. I name it as debt; splitting that file is a brief of its own, after 384.

### Seen on the way, not mine to fix

Ending git in the middle of Undo all's `reset` left `.git/index.lock`. From then on every Save and Undo all says "Something else is changing this folder's history right now. Try again in a moment.", for ever. It belongs to 384 or a known issue.

### Questions, each with my proposal

1. **The picture:** the Owner's yes to the part, its place, and its words.
2. **"Let them go":** build it, as above? The other choice is no such button, and rows that only grow.
3. **Files only:** "Bring them back" brings the files Undo all took away, and leaves newer saves' other files alone. Agreed?
4. **The new files and the changed tests** named above, which "In scope" does not list by name.

## Report

1 January 2027, Opus 5.6, high, Linux. Commits: `364bb8ea58` (slice 1, stands alone), `cbf3eefe17` (slices 2 to 4, doors), `06b4c325fd` (slices 5 and 6).

**Built**
- **Slice 1, the fault that lost work:** `bring_back` writes only the files that Undo all took away. Refused, and named: a file the history leaves out in the way, a change git was told not to look at, a newer save's file in the way, a newer save since the person was asked (`seen`).
- **An older save:** `look_back` (how many files, writes nothing), then `back_to`. All comes back as changes not saved yet; no save is removed or rewritten.
- **What Undo all took away:** `undone` lists it with when, how many files, and how many were saved again since. The press says that number before it writes. `let_go` needs `yes: true`.
- **Screen:** `Undone.tsx` (the part can be taken away whole: the file, its words, its query in `SaveAndShare.tsx`), `Saved.tsx`, and the line on older saves, shown only when there are some (`saves` now answers `older`).
- **After a stop half-way,** by git or by the engine: Undo all keeps the half-way state in a hidden save of its own, the first row is still there, and it then brings all back. Tested for both roads.

**The two questions.** Today's problem: yes, both sentences on the panel are true. The next change: easier, one checked road (`history._go_to`) writes saved files back. Owner of the rule: `history.py`; its pure decisions: `history_back.py`.

**Ran** (Python 3.14, SQLite 3.55, node 26)
- `test_history`, `test_history_back`: 140 passed. `test_api`, `test_import_cycles`: 141. `test_history_plants`: 1,607 passed, 23 xfailed (20 before; 3 are the new calls under the kept finding 6). `test_history_copies`: 138 passed, 6 skipped.
- `test_history_online`: 130 passed, 2 skipped, 1 failed: `…a_push_the_online_copy_declines…`, which fails the same on the base.
- Screens, `shell/`, `history.test.ts`, `CloseAll.test.tsx`: 448 passed. `typecheck` exit 0, eslint exit 0, `ruff` clean, the engine diff prints nothing.
- The add-on's new tests were seen failing first, except: `test_history_back.py` (its module did not exist yet), and the stop half-way of slice 1, the Agent writing in between and the full disk (written after the code). The screen's were written beside the code. 18 rules of the add-on broken on purpose: 17 caught; the eighteenth (a full disk) got its test. None was broken on the screen.
- A walk in a browser, real screen and real add-on on a made-up folder: each road above, two windows too. Not the real app.

**Tests changed:** the two in `SaveAndShare.test.tsx`; the pins in `test_history_plants.py` (`bring_back` 6 to 15 git calls, 31 to 35 public calls).

**Not as agreed**
- `history.py` grew by 180 lines, not 120. Debt, yours: the split after 384 to 386.
- One more new file than named: `shell/press.tsx`, 25 lines, what both parts do alike with a press.
- The door takes a `bring-back` without `seen`, as existing tests do. It is then refused when a file was saved again since. The panel always sends `seen`.

**At the join with 384:** if a folder with its own history shows in `_changes` but Save leaves it out, both roads would say "Save or undo what changed first" for ever. They must ask what 384 makes for this. Joint has moved by 9 commits (387); not merged here.

**Not seen, only Windows or the real app can show:** a file open in another program, names that differ by case, junctions, long paths, speed with an antivirus (`back_to` starts git 17 times). Still open: a file an Agent writes during git's own write can be lost, as in a merge. `VERSION` untouched.

## Verification

1 January 2027, the Boss.

- Read, whole: the add-on's diff, the screen's, the tests changed. In scope. No new dependency, no key, no check loosened, no engine file. The raised pins in `test_history_plants.py` are the new git calls, counted.
- Joined on `joint-191` (`66de2a6c26b`) over 386. Two conflicts, both import lines or the wait: both imports kept; 385's own `FILES_WAIT_MS` dropped for `LONG_WAIT_MS` of `brain/api.ts`, the one place.
- Run here on the join: `ruff` clean; `joybot.history` imports. **Not run here:** every test, types, screens, the real app. The computer is held by the whole suite of 190.
- Seen and left: `bring_back` still answers a call with no `seen`; the panel always sends it. To go when `history.py` is split.
- Open until 384 joins: its warning on a folder with its own history. Passed on to 384.
- Waits for: review by another model with 384, then my Windows run and the walk.

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January:** "Undo all" took three files and offered them back; "Bring them back" gave every byte, one file with Windows line ends and one without. An older save was refused while changes stood unsaved, in words; after a Save it came back, and "Undo all" gave the newest again.
- **Seen, small:** the red line "Save or undo what changed first" stays on screen after the Save that answers it, until the next press.
