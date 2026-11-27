# 251: the Chief of Staff is a Member of every Workspace: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It widens who the hold on a Workspace's folder lets in
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. No code

## Goal

Real-app round 5 (brief 236, point 7): a person's first job in a new Workspace cannot be done. New Session says the Chief of Staff "is ready in the folder"; asked to make a small website there, the guard blocks every change because the Chief of Staff is not a Member, no card comes, and no screen offers to make it one. The Owner ruled on 27 November 2026 (the ledger): the Chief of Staff is the one Agent that speaks with the Owner directly and manages every other Agent, so **it is a Member of every Workspace**, the new and the ones there today.

Today's problem: solved when the first job in a new Workspace works with no card and no hiring. The next change: "who may work in this Workspace" keeps one owner; the Chief of Staff is not a special case scattered through the guard.

## Read first

- `docs/GLOSSARY.md` (Chief of Staff, Member, Workspace, Boss), `docs/product/` where Members and the Chief of Staff are described
- `joybot-engine/addon/joybot/access.py` (`CHIEF_OF_STAFF`, `scope_for`, `writable_for`), `store.py:1600-1700` (`create_workspace`, `set_members`), `dashboard/plugin_api.py:456` (`create_workspace`), `own_places.workspace_verdict`, `folder.py` (the hold), and every other place that reads `member_ids` or `reader_ids` (list them)
- `docs/engineering/threat-model.md`: the roads through a Workspace's folder
- The screens that show a Workspace's Members (`apps/desktop/src/plugins/joybot`), and the locked drawings in `design/screens/` for them

## Approach (write this, then stop)

1. **Two ways and their costs:** (a) the Chief of Staff is written into every Workspace's Members (at creation, and once for those there today); (b) the one function that answers "may this Agent work here" says yes for the Chief of Staff. For each: every reader of `member_ids` that changes behaviour (memory scope and where it records, notes and skills, the hold, Tasks, Missions, Budgets, the staff list, counts shown on screen such as "3 Members"), what a person sees, what happens when the Owner removes it from a Workspace's Members, and how the Workspaces there today are brought along (a migration of the store is tier 3 by itself: say what it touches and how it is undone). Recommend one.
2. **What changes on screen**, screen by screen, against the locked drawings: nothing new may be drawn without the Owner's yes. If the recommended way shows the Chief of Staff in a Workspace's Members list, in a count, or in a picker, say exactly where, so the orchestrator can put a drawing to the Owner. If it can be done with no change on screen, say so and prove it.
3. **Memory:** today the Chief of Staff records into Company memory because it is a Member of no Workspace (`access.py`). As a Member of every Workspace, where does what it learns go? The rule must not silently move Company memory into one Workspace or the other way.
4. **The threat:** the Chief of Staff reads the Owner's messages, pages, mail and files; an instruction it picks up now reaches every Workspace's folder with no card inside the folder. What still stops it (the cards for what leaves a folder, sends outward, spends, or touches Joyfillia's own files; the Vault's rule; read-only Agents), and what you would add, if anything, so that being Member of everything is not being unguarded everywhere. Notes of a Workspace: may it write them?
5. **Tests first:** through the guard's public hooks (the pattern of `joybot-engine/tests/test_guard_hooks.py`): a new Workspace, the Chief of Staff writes a file in its folder with no card; outside the folder still a card; another Agent that is not a Member still refused; and the tests for 3.
6. **Slices,** files, and the check on the real app the orchestrator runs (first run, new Workspace, "make a small website here": done, 0 cards).
7. **Risks,** and what would make you stop.

## In scope

"Approach" in this file.

## Not in scope

Any code, test or drawing. Known issues, the ledger, the board.

## Constraints

- Words on screen follow the glossary. Name no other product. No new dependency.

## Threat note

Part 4 is the threat note: it must be answered, not waved at.

## Skills to load

None.

## Done when

The Approach holds the seven parts, each claim about today's code with file and line, and nothing else is changed.
## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Read on `main` at 7c457e301f. Every line number below is from that commit.

**Why it fails today.** The guard's Workspace check builds `(name, folder, member_ids)` for every Workspace (`guard.py:975`) and hands it to `own_places.workspace_verdict` (`own_places.py:1112`). `own_places.spaces` (`own_places.py:502-519`) leaves out the Workspace the work stands in only when the Agent is its Member (`:518-519`). The Chief of Staff (`access.CHIEF_OF_STAFF = "default"`, `access.py:19`) is never a Member: New Session skips it (`Sessions.tsx:137`) and the Workspace dialog hides it (`WorkspaceDialog.tsx:36`). So every file in the folder is `THEIRS` (`own_places.py:531`) and refused with `THEIRS_REFUSED` (`own_places.py:265-268`). That refusal is the "she is not a Member" of brief 236, point 7. The hold itself (`folder.outside`, `folder.py:1952`) does not look at Members.

### 1. Two ways and their costs. Recommended: (b)

**(a) The Chief of Staff written into every Workspace's Members.** This needs a row in `workspace_agents` (`store.py:227-232`) at `create_workspace` (`store.py:1600`, `plugin_api.py:456`), plus a schema step for the Workspaces there today (`_bring_up_to_date`, `store.py:1225-1243`).
- **Memory moves without anyone saying so.** `writable_for` gives Company memory only to a Chief of Staff in no Workspace (`access.py:38`). `home_for` sends it to its oldest Workspace (`access.py:48-50`). `target_for("Company")` is refused once it has one (`access.py:64-66`). From the first Workspace on, everything it learns, including the engine's own memory notes (`__init__.py:514`), goes into the oldest Workspace and not into Company memory. Part 3 forbids exactly this.
- **Changes in the guard and the work:**
  - The hold is fixed.
  - The Library trusts each Workspace's skills for its Members (`library.py:595`), so the Chief of Staff would follow every Workspace's skills: a skill planted in one Workspace would steer it in all of them.
  - It can become a team worker or a Mission Task (`teams.py:147,203`, `mission_books.py:410`, `SplitDialog.tsx:69`).
  - A Mission whose Boss is another Agent could start with the Chief of Staff as its only other Member (`plugin_api.py:1644`).
  - Cloud packing (`cloud_pack.py:1007`) and the relative paths of plugins (`plugin_shelf.py:1995`) open to it.
  - On the Roadmap it must name a Workspace for every card it adds (`roadmap.py:223-231`).
  - It can be put on any card (`plugin_api.py:2031`).
- **What a person sees.** Many screens change against the locked drawings (part 2). The worst cases:
  - A new Workspace no longer "offers every Agent" (ledger, line 147; `Sessions.tsx:114-116`): the Chief of Staff is its only Member, so New Session offers only Stella.
  - Home loses each Workspace's "spent today" (`home.ts:89,98`: any Member in two Workspaces blanks the amount).
  - Quick actions, the Library and Roadmap hand-offs start with Stella, because the store sorts Members by id (`store.py:1579`) and they take `memberIds[0]` (`QuickActions.tsx:81`, `Library.tsx:119`, `Roadmap.tsx:78`, `usePromptActions.tsx:33`).
- **Removing it.** No screen can: the dialog hides it and keeps the ids it hides (`WorkspaceDialog.tsx:109-110,122`). A PATCH of `member_ids` without it deletes the row (`store.py:1673`), and that Workspace breaks again with no message.
- **Bringing today's Workspaces along.** Step 16 would be `INSERT OR IGNORE INTO workspace_agents SELECT id, 'default', 'member' FROM workspaces`. Wherever it is already a Reader (a Mission's Boss, `plugin_api.py:1651-1656`), IGNORE leaves it a Reader, and REPLACE erases that it was one. Undoing it means deleting `('default','member')` rows, and nothing tells the migration's rows apart from rows written later by hand. The step runs in the opening transaction and rolls back whole if it fails (`store.py:1229-1243`).

**(b) One function answers "may this Agent work in this Workspace's folder", and it says yes for the Chief of Staff.** It lives in `access.py` next to `scope_for`. No row and no migration.
- **Readers that change:**
  - Only the guard's Workspace check, `guard.py:975`. It passes `(agent,)` or `()` as the third field, from `access.works_in(...)`, instead of `member_ids`. `own_places.spaces` and its 162 test calls stay unchanged.
  - Memory changes separately in slice 4 (part 3).
- **Readers that keep the stored rows:**
  - The Library's trust (`library.py:595`).
  - Teams and Mission Tasks (`teams.py:147,203`, `mission_books.py:410`), the Mission check (`plugin_api.py:1644,1651`) and cards (`plugin_api.py:2031`).
  - Cloud packing (`cloud_pack.py:1007`) and plugins' relative paths (`plugin_shelf.py:1995`).
  - The Roadmap. The Chief of Staff already sees and moves every card (`roadmap.py:248-259`).
  - A file sent to a chat (`own_places.py:3345-3354`).
  - Everything the screens read (`plugin_api.py:114-115`).
  - `staff.py:104,128,187`, `light.py:173,179`, `notes.py:200` and `history_watch.py:55` compare ids and read no Members.
- **Budgets.** Unchanged. On Home, a Workspace's "spent today" adds up its Members (`home.ts:98`), so the Chief of Staff's spend in a Workspace is not in that Workspace's amount. That is true today; it shows more now. It is debt for the screen's owner, not for this job.
- **What a person sees.** Stella does the job instead of refusing. Nothing drawn changes (part 2).
- **Removing it.** No screen offers it, as today. A PATCH listing or omitting `default` changes nothing in the folder. If the Owner later wants to keep it out of one Workspace, that is a new design (a "kept out" row), not part of this job.
- **Bringing today's Workspaces along.** Nothing to migrate. The answer is computed, so every Workspace, old and new, is covered once the add-on loads. Undo is reverting the code.
- **Two limits I recommend**, both inside `works_in` (part 4): (T1) only where somebody watches; (T2) only in a Session that started in that Workspace.

**Recommendation: (b).** It solves today's problem with one changed line in the guard and one function. It moves no memory and changes no screen, and it keeps "who may work here" in `access.py` as the brief asks.

### 2. What changes on screen

**With (b): nothing.** Proof: the screens learn Members only from `member_ids` and `reader_ids` in the Workspace answer (`plugin_api.py:114-115`, read in `brain/api.ts:218-219`). Those are built from `workspace_agents` rows (`store.py:1585-1586`). (b) writes no row and does not touch `_workspace` or `Workspace` (`store.py:110-123`). So everything that reads `memberIds` gets the same list as today:
- the Brain's layers ("Frank, Shema and Teta", JF-13; `Brain.tsx:467-476`);
- the staff list inside a Workspace (JF-07 shows no Stella; `Sidebar.tsx:143`);
- the rail tile's faces (`Sidebar.tsx:671`);
- Home's rows, counts, tint and spend (JF-04; `home.ts:81-98`);
- the New Session chooser (`Sessions.tsx:114-116`) and the Workspace dialog (JF-05; `WorkspaceDialog.tsx:36`);
- the Mission and team dialogs (`NewMissionDialog.tsx:45,117`, `SplitDialog.tsx:69,134`);
- the Roadmap, the Library, quick actions, saved prompts and plugins (`Roadmap.tsx:78,273`, `Library.tsx:119`, `QuickActions.tsx:81`, `usePromptActions.tsx:33`, `NewPlugin.tsx:183`).

No file under `apps/desktop` is touched, and the screen tests run unchanged.

**One question for the Owner, not needed for today's problem.** In a Workspace that already has Members, New Session offers only those Members (`Sessions.tsx:114-116`), so Stella cannot be started there from the "+". Offering her there would add a line to the New Session chooser. That needs a drawing first.

**With (a), for comparison.** Stella would appear in:
- the Brain's Layers line (JF-13);
- the JoyBot staff list of every Workspace (JF-07);
- every rail tile's faces;
- the New Session chooser.

It would also drop the "$1.84" amounts on Home (JF-04). Each of these would need a drawing.

### 3. Memory

The rule, all in `access.py`. Slice 4 is separate from today's problem, and the Owner may keep it for later.
1. **No place named:** the Chief of Staff records into Company memory, as today, wherever it works (`home_for`, `access.py:45-53`; also the engine's memory notes, `__init__.py:514`). Nothing moves. Today's code takes Company memory away from a Chief of Staff that is a Member of anything (`access.py:38,64`). The rewrite gives Company memory to the Chief of Staff unconditionally, so a stray stored row cannot move it either.
2. **A Workspace named:** it records into that Workspace (`target_for`, `access.py:56-72`). Today that is refused. This is the "writes" half of the glossary's Member. Joyfillia rewrites that Workspace's notes from it (`notes.after_change`).
3. **Reading:** Company memory and every Workspace (`scope_for`, `access.py:29-32`, used by recall and search, `__init__.py:307,425`). This is the "reads" half.
4. **Its briefing** (`recall.py:122-133`) says: what holds for one Workspace, record there by naming it; what holds for the whole Company goes into Company memory.
5. **No Memory is moved in either direction.** There is no migration, and every Memory keeps its `layer` and `workspace_id`.
6. **Widening item 3 must not widen sends.** A file sent to a chat is judged by `scope_for` (`own_places.py:3346-3348`), and a message to a chat has no card (`test_guard_hooks.py:343`, xfail; ledger point 9 is open). So `_strangers` moves to the stored Member and Reader rows, and a test pins that the Chief of Staff still cannot send a Workspace's file to a chat.
7. **Callers that follow `writable_for`/`target_for`** and open to the Chief of Staff with it: publishing a copy (`publish.py:441`, still the publish card, `outside.py:551-552`) and plugins made in a Workspace (`plugin_door.py:1253,1264,1360`, `plugin_shelf.py:1820`). Slice 4 reads each and lists its card in a test. If any of them acts with no card for a Member, I stop and report.

### 4. The threat

**What changes.** Today the Chief of Staff can change no file in any Workspace's folder (`own_places.py:531`). After (b), in a Session the Owner watches and that started in Workspace W, it changes W's ordinary files with no card, as every Member does. An instruction it picked up from a mail, a page or a chat can do the same there.

**What still stops it, unchanged:**
- **Outside W's folder:** the hold asks, and where nobody watches it refuses (`folder.py:1952`, `guard.py:914-956`).
- **W's notes:** refused to every Agent, Members included (`folder.py:374-379`; `own_places.py:527`). *May it write them?* No; nobody does. It records with `brain_remember`; the slice 4 rule in part 3 decides where; Joyfillia writes the notes.
- **W's skills and the files Agents follow:** a card (`own_places.py:529-530`, `folder.Outside.skills`). A planted instruction for Frank needs the Owner's yes.
- **The folder's hidden history and git's settings:** held (`folder.py:1961-1962`).
- **Deleting what cannot be brought back, and installing:** a card (`actions.py:1932`). Every file a tool changes is kept first (`guard.py:998`), so the Owner can go back.
- **Sending outward** (mail, publishing, the network tools the net knows): a card (`outside.py:511`). The exception is a message to a chat, which is open today for every Agent (point 9). Item 6 of part 3 keeps Workspace files out of that.
- **Spending:** Budgets (`guard.py:1538`) and the spend cards (`actions.check`).
- **Joyfillia's own files:** refused (`own_places.refusal`, `own_places.py:1099`). The Vault: no tool of an Agent reaches it (`vault.py`), unchanged. An Agent set to read only stays read only (`guard.py:1558`), the Chief of Staff included.

**What I add, so that Member of everything does not mean unguarded everywhere:**
- **(T1) Only where somebody watches.** In a Task, a Loop's run, an unattended run or with approvals off (`guard.py:838-847,1850`), `works_in` is no for the Chief of Staff: today's refusal. The roads that read mail and chats with nobody watching cannot change a Workspace's folder. This takes nothing away that it has today.
- **(T2) Only in a Session that started in W.** At a Session's first turn (`pre_llm_call`, where the copy is bound today: `guard.py:1905,1923`), the add-on records once which Workspace its folder is in. It uses a `settings` row, the same way `session_copies._claim` records a copy (`session_copies.py:107-111`); there is no new table. Helpers inherit their parent's place (`session_copies._parent`, `:126-127`). A conversation that `cd`s into W later is not W's: the standing conversation, Home's box and the chat apps. There the Chief of Staff gets today's refusal. One conversation that reads a hostile page therefore reaches one folder, the one the Owner opened it in, and never every Workspace's folder.
- **Kept on the stored rows:** the Library's trust (`library.py:595`). A skill planted in one Workspace does not become the Chief of Staff's instruction in all of them.

**What is left, said plainly.** Inside a watched Session the Owner started in W, an injected instruction can overwrite W's ordinary files with no card, which is what every Member can do today. The kept versions bring them back. In slice 4, naming a Workspace lets it plant a Memory that W's Members recall. That is no wider than today's Company memory, which every Agent reads. The threat model gets one line under "Part 3. The named holes" saying so.

### 5. Tests first

All are written and seen failing before any code. The guard's tests go into `joybot-engine/tests/test_guard_hooks.py`, section 13, through the hooks only. A helper `world.chief()` points `HERMES_HOME` at the data folder itself, as the engine runs its first profile (`agent_id_for`, `__init__.py:39-44`). A Session starts with `_turn(engine, session_id=…, is_first_turn=True)` (`test_guard_hooks.py:924-929`) while standing in the folder.
1. A new Workspace with no Members: the Chief of Staff's Session starts in its folder, then `write_file` into it goes, and so does a terminal command that writes there. No card.
2. The same Session writing outside the folder: asked.
3. Gina, not a Member, in that new Workspace and in Bakery: still refused, in `NOT_A_MEMBER_WORDS`. The tests at `:461-481` stay unchanged.
4. The Chief of Staff in its Bakery Session: the notes are refused in the notes' words, and a skill is asked.
5. (T1) The same write in a Loop's run (`world.in_loop_run()`), in a Task, and with approvals off: refused.
6. (T2) A Session that started at `world.home`, then stands in Bakery: refused. A Session started in Bakery writing into a second Workspace: refused. A Helper of a Bakery Session (`parent_session_id`): goes.
7. The store cannot be read when the Session's place is read: refused (brief 183).
8. The Chief of Staff sending a Bakery file to a chat: refused, before and after slice 4 (`:336-341`'s pattern).

For memory, in `test_access.py` and through the memory provider:
- with no place named, it records into Company memory with two Workspaces, and also with a stray `default` Member row;
- naming "Bakery" records there;
- `scope_for` covers every Workspace;
- Frank's `home_for` and `target_for` are unchanged;
- the count of Company memories is the same before and after;
- the briefing says to name a Workspace.

### 6. Slices, files, the check

0. **Tests**, seen failing: `test_guard_hooks.py`, `test_access.py`.
1. **The rule:** `access.works_in(agent_id, workspace, *, watched, started_in)`. Members always. The Chief of Staff for every Workspace when `watched` and `started_in == workspace.id`. Then `guard._workspace_places` (`guard.py:966-987`) uses it.
2. **Where a Session started:** recorded at the first turn and read by the guard. It is recorded for every Session, a plain fact the guard hands to `access`, so the guard has no Chief of Staff case. File: `session_copies.py` (it already owns a Session's first-turn binding) and `guard.py`.
3. **The record:** `docs/GLOSSARY.md` (Chief of Staff: a Member of every Workspace; it changes a folder's files in a Session started there), a hole line in `threat-model.md`, `what-is-built.md`, `VERSION`. The orchestrator writes the ledger's Ruling.
4. **Memory (part 3), its own yes:** `access.py`, `recall.py`, `own_places._strangers`.

No file under `apps/desktop`. No new dependency, no schema step.

**The check on the real app**, run by the orchestrator:
1. First run on a fresh data folder. New Workspace on an empty folder; New Session (Stella).
2. Type "make a small website here, plain HTML and CSS, no installs". The files appear in the folder, Approvals shows 0 new cards, and Stella says she is done.
3. In the same Session, "save a copy in my Documents folder": exactly one card.
4. On Home, ask Stella to change a file in that Workspace: refused, with nothing done (T2).

Keep a picture of each step.

### 7. Risks, and what would make me stop

- **The first turn may not stand in the folder.** If `pre_llm_call`'s first turn of a New Session does not yet stand in the Workspace's folder, T2 cannot bind. I stop and report: the approach would change.
- **Compression.** If compressing a conversation starts a new id that names no parent (known hole 10 for copies), a long Session falls back to today's refusal in the middle of work. I check how the engine marks it. If the place cannot be carried over, I stop and report.
- **Existing Sessions.** Chief of Staff Sessions started before the change have no place recorded, so they still refuse. The Owner starts a new Session. This is reported, not fixed.
- **Install cards.** "Make a website" may lead Stella to install packages. That card is the install rule (`actions.py:1932`), by design, not this one. The real-app prompt says "no installs".
- **Its home is the data folder.** The Chief of Staff's home is the data folder itself (`__init__.py:44`). If the guard's own-places rule then refuses its writes in a test for a reason other than Members, I stop.
- **I also stop if:**
  - an existing test's assertion would have to change;
  - any screen file would have to change;
  - a schema step turns out to be needed;
  - a Chief of Staff check is needed anywhere in the guard outside `access`;
  - a plugin action from a Workspace runs with no card for a Member (slice 4).

## Report

Approach (de9be5d9a1): way (b). Built in round 1, fixed after review 255 (round 2) and review 258 (round 3, this report). Round 2's report said `OR REPLACE` fails a test. That was wrong: I ran it before adding the in-program keep, and did not run it again after.

- **The rule:** in a watched Session that started in a Workspace's folder, the Chief of Staff changes its files as Members do. `access.works_in` (`access.py:44`); the guard gives it two facts (`guard.py:983-992`). Notes are refused in the Member's words; skills, and writing outside the folder, give the Member's card.
- **Round 3, where a Session started** (`guard.py:614`, `:1949-1977`; `session_copies.py:130-215`). The first turn's folder is kept in this program before the books open: "none" in a Task, where nobody watches, or where the folder can't be told (`guard.py:1969`). At every turn, a Session with no row and no parent gets one: what this program kept, else `"0"` (`keep_start`, `session_copies.py:157-166`). A Helper keeps nothing and goes by its parent. `"0"` and `"00"` are compared as numbers, so both read as none.
- **Finding 1, written once.** The reviewer's test is `test_written_once_holds_after_a_restart`, with the keep emptied the way the add-on shares it: `sys.modules["joyfillia_session_children"].starts.clear()`. In round 3 `keep_start` writes only where no row is read, so `OR REPLACE` alone no longer reaches that test (it passes). The store's own "once" now decides only when two programs both read "no row". Test: `test_written_once_holds_when_two_programs_read_no_row_at_once` (`Books.setting` answers "no row" once for that key). It passes at the head and fails with `OR REPLACE`.
- **Finding 2, the six roads,** one test each (`test_road_a` to `test_road_f`), each ending with an emptied first turn in Kigali Cakes: refused. All six failed at ef8d0558d7 (the write went). For (e), a second writer holds `brain.db` with `BEGIN IMMEDIATE` through the first turn. Two more tests:
  - `…could_not_open_the_books_in_a_workspace_works_there_from_its_next_turn` failed before (refused for good, round 1's finding 3). Now it goes.
  - The order: `…starts_in_a_workspace_keeps_it_through_its_later_turns_and_a_restart`. A real start is never overwritten by "none".
- **Point 3, debt:** the add-on has no place where a Session is deleted (no `on_session_delete`), so rows are still never removed. Left as debt.
- **Mutations at the head.** Each is one line replaced with `/tmp/mutate.py`, then `python -m pytest joybot-engine/tests/test_chief_of_staff_in_a_workspace.py -q -p no:cacheprovider`, then the file put back.
  - M1, `OR REPLACE` at `session_copies.py:181`: `1 failed, 39 passed` (the two-programs test).
  - M2, the row kept only at first turns (`guard.py:1971`): `3 failed, 37 passed` (roads a, e, f).
  - M3, no program keep (`session_copies.py:154`): `12 failed, 28 passed`.
  - M4, every turn writes `"0"` ahead of the kept folder (`:166`): `11 failed, 29 passed`.
  - M5, the folder kept only once the books open (`guard.py:1969`): `1 failed, 39 passed` (the Workspace case; roads b to d stay refused, through the every-turn `"0"`).
- **Checks (Linux):**
  - Done-when: `138 passed, 3 skipped, 1 xfailed`. Adding `test_guard.py` gives `215 passed`.
  - The 21 files: `1 failed, 2856 passed, 145 skipped`. The failure is `test_session_copies.py::…merge_and_throw_away` (`KeyError: 'merged'`); alone it gave pass, pass, fail. Review 258 saw it fail 4 of 5 times on `main`.
  - My own break, fixed: a keep that noted a second problem when the books won't open (`test_guard.py`'s "noted once").
  - Ruff: `All checks passed!`. The engine check and the apps diff print nothing. VERSION 151.
- **Commits:** 3db6811b84, and a merge of `origin/main` at 7a5a2a8292 (no rebase, no force).
- **Left open:**
  - A conversation from before this change whose very next turn is the emptied first one, inside a Workspace's folder, still takes that folder once.
  - The same holds after a lost row and a restart, with no turn in between.
  - Rows and the program keep are never removed.
- **Next change:** easier: one owner. A fourth fact kept per Session should get its own record, removed with the Session.
- **Questions for the Owner:** should New Session offer Stella in a Workspace that has Members (a drawing)? Should he be able to keep her out of one Workspace (a later design)?

## Verification

27 November 2026, by the orchestrator. **Merged to `main`** with the fix for review 260 (commit `796f8fa8700`, made by the orchestrator after the builder's two send-backs, reviewed in 263: pass); `VERSION` 152. Run by me on Windows: the Done-when files 141 passed, 1 expected failure; with the fix the chief, access, session-copies and guard files 161 passed; the guard suites 2,072 passed, 24 skipped, 3 failed (two in `test_sent_files.py`, which fails some runs alone on `main` too; one locked-store hook test that passes alone, 112 passed); ruff clean; the engine check prints nothing. **On the real app** (a second app on the combined build, at Medium, pictures kept outside the repository): a new Workspace on an empty folder, a New Session with Stella, "make a small website here": two files written, **0 cards**. From Home, the same folder: refused ("not a Member"), the file unchanged. The first message of a Home conversation from before the update, edited to ask for the change and rerun: refused, the file unchanged. **Not run on the real app:** a `cd` and then a regenerated first message (W2), a Helper's conversation reopened (W13), a real compression (W6, W15), a busy store at the first message (W7, W11, W14), the spellings of the folder (W4), a branch (W9), W10, W16. The whole add-on suite: not run on this build. Seen: Stella's refusal advises "add me to the Workspace", which no screen offers.
