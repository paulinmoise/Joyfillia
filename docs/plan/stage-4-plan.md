# Stage 4, the Brain as notes and the Library: the plan

Status: **built, 23 November 2026 to 1 January 2027.** Its closing reviews (358, 359, 383) are answered by briefs 367 to 372 and 387, in `VERSION` 190; what is left to see on the real app stands in [what is built](../engineering/what-is-built.md), stage 4. Written on 23 November 2026 (brief 035). It follows [the design](stage-4-design.md) and stands on [the ground](../engineering/stage-4-ground.md). Stage 4 is tier 3 as a whole: it writes files into the Owner's folders, changes the guard and the hold on a folder, deletes Memories in the night, and makes instructions trusted by Agents.

## How every phase is worked

Each phase is cut into briefs in `docs/process/briefs/`, one per worker, each with a board row. A brief's "Done when" is a command, and for anything on screen a picture of the real app beside its drawing. The orchestrator runs every check again before a result counts, and brings it to `main` one phase at a time. A phase ends with the fast loop; the stage ends with the full run. A choice the Owner would have been asked is made, written in the [ledger](../decisions/ledger.md), and shown at the end.

Where the code goes. Each rule has one owner:

| Rule | The one module that owns it |
|---|---|
| What a page is, which page a Memory is on, how a note is written and read back | `joybot-engine/addon/joybot/notes.py` (new) |
| Which paths are the notes folder and a folder's skills, and what an Agent may do there | `folder.py` (the rule) and `guard.py` (refuse or ask) |
| Keeping a path out of a folder's history | `history.py`, one new function `keep_out(folder, name)` |
| What the tidy-up merges and proposes | `joybot-engine/addon/joybot/tidy.py` (new), pure |
| What a Library item is, and adding it to a Workspace | `joybot-engine/addon/joybot/library.py` (new) |
| Which folders an Agent trusts for skills | `attach.py`, beside the other settings it writes |
| Saved prompts | `joybot-engine/addon/joybot/prompts.py` (new) |
| Everything stored | `store.py`, one new step of `_SCHEMA` per phase that needs one |
| The screens | the plugin: `brain/`, `library/`, `prompts/` (new folders of models and calls), and `screens/` |

**Files that several phases touch, and how they do not collide.** `store.py`: each phase appends its own step to `_SCHEMA`; the step's number is given when it is merged, in merge order, so a test never names a step's number, only what the step makes. `dashboard/plugin_api.py`: each phase adds its routes in one block of its own, under a comment with its phase. `addon/joybot/VERSION`: each phase raises it; the orchestrator sets the final number at each merge. `i18n/en/`: each screen phase writes its own file (`brain.ts`, `library.ts`, `prompts.ts`). `chat/NewSession.tsx` is touched by phases 9 and 8, in that order.

**Names fixed now, so phases can start together:** the notes folder is `brain` (or `Brain notes` where a `brain` of the Owner's own exists), marked by the file `brain/.joyfillia-notes`; a page file is `<page name>.md`; a Workspace's skills are in `.agents/skills/`; a design pack is in `design-pack/`. A Library item is a folder `joybot-engine/library/<kind>/<id>/` with `item.json`: `id`, `kind` (`skill`, `starter-kit`, `design-pack`, `guided`, `prompt`), `name`, `line` (what it does, one sentence), `adds` (files, from the item's own `files/` folder, as paths in the Workspace's folder), `skills` (ids of skills it also adds), `prompts` (name and words), and for a guided Session `steps` (three to five lines) and `instruction` (the exact words). A skill item holds its `SKILL.md` under `files/`.

## Phase 0. The four drawings

JF-13 (the Brain as notes), JF-14 (the Brain as a map), JF-15 (the Library) and JF-16 (a guided Session before it starts), drawn in the Owner's design file exactly as the design describes them, exported to `design/screens/`, added to the table in `design/README.md`, and recorded in the ledger as approved by the ruling of 23 November 2026.

- **Owner:** `design/`. **Files:** `design/screens/JF-13-brain-notes.png`, `JF-14-brain-map.png`, `JF-15-library.png`, `JF-16-guided-session.png`; `design/README.md`.
- **Check:** the four pictures exist at 2880 x 1800, use only the design system's colours and characters, and each part named in the design is on its picture (the orchestrator reads them side by side with the design).
- **Tier** 1. **Model** Opus 5.5, medium (drawing needs judgement of the look). **Waits on** nothing. **Real app** not needed.

## Phase 1. Notes from the store

`notes.py`: the pages of a Workspace from its Memories (six fixed, up to 30 topic pages), each Memory one line with who and when, links in double brackets, the Front page; a page name made safe for a Windows file name (no `/ \ : * ? " < > |`, no `..`, no reserved name such as `CON`); writing the notes folder with only changed files written, each written whole or not at all; the marker file; the notes folder kept out of the history through `history.keep_out`, now and when a folder first gets a history. A new step in `_SCHEMA` adds `page` to a Memory (empty meaning Notes). `brain_remember` takes `page`. The notes of a Workspace are written again after every change of its Memories, by each door that changes one (the Agent's tools, the Agent's own notes, the Owner's doors). Two routes: the pages of a Workspace, and one page.

- **Owner:** `notes.py`. **Files:** `notes.py` (new), `store.py`, `recall.py`, `__init__.py`, `history.py`, `dashboard/plugin_api.py`, `joybot-engine/tests/test_notes.py` (new), `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_notes.py` passes on a temporary folder: Memories become the six pages and a topic page; the Front page links each page; a Memory with a line break stays one line; a page named `../x` or `CON` is written safely inside the notes folder; an existing `brain` folder with no marker leads to `Brain notes`; Company memory is never written; the folder's local ignore list names the notes folder, and `git status` of the folder does not list a note; a second write with nothing changed touches no file. On the real app: a Memory recorded in a Workspace appears in `brain/` in the Files tool within ten seconds.
- **Tier** 3. **Model** Opus 5.5, medium; its review Opus 5.5, high. **Waits on** nothing. **Real app** not needed until its last check.

## Phase 2. The guard around the notes and the skills

In `folder.py`: whether a path is in a Workspace's notes folder, and whether it is in its `.agents/skills` or the engine's second skills folder beside it, at any spelling (a junction, a short name, a different case), as the history's paths are read today. In `guard.py`: an Agent's file write or command that changes the notes folder is refused, with words that point to `brain_remember`; one that changes a folder's skills waits for the Owner's Approval, as a change in `.git` does. A worker in a copy is held the same way inside its copy.

- **Owner:** `folder.py` (the rule), `guard.py` (what happens). **Files:** `folder.py`, `guard.py`, `outside.py` (the card's words), their tests (`joybot-engine/tests/test_folder*.py`, `test_guard*.py`), `VERSION`.
- **Check:** `pytest joybot-engine/tests -q -k "folder or guard"` passes, with new tests: `write_file` and `patch` into `brain/` are refused and say `brain_remember`; `Set-Content`, `>`, `copy` and `move` naming `brain\x.md` are refused; `.agents/skills/x/SKILL.md` and `.AGENTS\SKILLS` through a junction raise an Approval card; reading either is free; the Owner's own file doors are not held. On the real app: an Agent asked to write a note is refused in words, and asked to write a skill raises a card on Approvals.
- **Tier** 3. **Model** Opus 5.5, high. **Waits on** nothing (the names are fixed above). **Real app** not needed until its last check.

## Phase 3. Reading back what changes in a note

`notes.py` remembers what it wrote (a new step in `_SCHEMA`: each note file, its fingerprint and when). Before writing a file again it compares: a file that differs from what it wrote is never written over; the difference is kept as a change waiting for the Owner. A change made through the Owner's file door (`/folders/file/write` on a path in the notes folder) is taken in at once as his own hand: a changed line corrects its Memory, a new line records one stated by him on that page, a removed line deletes its Memory. Routes: the changes waiting, and the answer "Keep the change" or "Put it back".

- **Owner:** `notes.py`. **Files:** `notes.py`, `store.py`, `dashboard/plugin_api.py` (the file door calls `notes`; two new routes), `joybot-engine/tests/test_notes_back.py` (new), `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_notes_back.py`: a line changed through the Owner's door corrects the Memory and marks it his; a removed line deletes it; a file changed on disk by a test (as another program would) is not written over, its change waits, "Keep the change" takes it in as recorded from the folder and not as the Owner's hand, "Put it back" restores it from the store; a line whose page or meaning cannot be read is kept waiting, never guessed. On the real app: a price changed in a note in the Files tool shows on the List; the same change made by another program waits on the Brain screen.
- **Tier** 3. **Model** Opus 5.5, medium; its review Opus 5.5, high. **Waits on** phase 1. **Real app** not needed until its last check.

## Phase 4. The Brain screen: notes, map, list

Slice a: the switch of three on the Brain screen; "Notes" with the pages column and the page as on JF-13; "Map" as on JF-14, drawn by our own code (dots sized by Memories, lines for links, Company memory as one dot, at most 60 dots, the empty state); "List" as built. Slice b: the right column's cards, "Last night's tidy-up" and "A note was changed in the folder", each shown only when its route has something.

- **Owner:** the plugin's `brain/` (the pages and the map's layout as plain functions). **Files:** `brain/api.ts`, `brain/notes.ts` (new), `brain/map.ts` (new) and their tests, `screens/Brain.tsx`, `screens/BrainNotes.tsx` (new), `screens/BrainMap.tsx` (new), `screens/BrainCards.tsx` (new, slice b), `i18n/en/brain.ts`.
- **Check:** `pnpm exec vitest run --project ui src/plugins/joybot` passes with new tests: the map's layout keeps every dot inside the frame and never puts two on one spot; fewer than two pages shows the empty state; a Workspace with no folder offers the List only; the cards appear only with something to show. `pnpm run typecheck` and `pnpm run lint` pass. On the real app: pictures of Notes and Map beside JF-13 and JF-14, on a Workspace with real Memories.
- **Tier** 2. **Model** Opus 5.5, medium. **Waits on** phase 0 (JF-13, JF-14) and phase 1 for slice a; phases 3 and 5 for slice b. **Real app** needed for the pictures.

## Phase 5. The nightly tidy-up

Slice a, the rules: `tidy.py`, pure, over a list of Memories: exact copies after setting aside case, spaces and punctuation, inside one layer and one Workspace, with the one kept (the Owner's first, then the oldest); near copies (most words shared) as proposals; a Memory found in two or more Workspaces as a proposal for Company memory. A new step in `_SCHEMA` keeps proposals, their answers, and one line per night. The run: merge, write the proposals, write every Workspace's notes again (through `notes`, when phase 1 is in), write the line. Slice b, the night: a script placed by `install.py` under the data folder's `scripts/`, and one job of the engine's scheduler, at 03:00, with no Agent, catching up once after a missed night, made the engine's own way (its job command, or its job store if the command cannot make a job with no Agent: the builder finds out first and writes which in the brief). Routes: the last night and its proposals; "Merge", "Keep both", "Move to Company memory", "Leave it".

- **Owner:** `tidy.py` (what is merged and proposed). **Files:** `tidy.py` (new), `store.py`, `dashboard/plugin_api.py`, `joybot-engine/install.py`, `joybot-engine/addon/joybot/tidy_night.py` (new, the script that is copied), `joybot-engine/tests/test_tidy.py` (new), `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_tidy.py`: two copies differing only in case and a full stop become one, and the Owner's wins over an older Agent's; "Orders before noon" and "Orders not before noon" are proposed, never merged; a Memory in two Workspaces is proposed, and nothing reaches Company memory until "Move to Company memory"; a second run the same night changes nothing; a run on an empty Brain writes "Nothing to tidy". On the real app: with the window closed, the job run by hand through the engine's own command merges two copies made on purpose, and in the morning the Brain screen shows the line; the engine's list of jobs shows it at 03:00.
- **Tier** 3 (it deletes Memories). **Model** Opus 5.5, high. **Waits on** nothing for slice a; phase 1 for slice b's note writing. **Real app** needed for slice b.

## Phase 6. The Library's shelf and adding

`library.py`: read the shelf (`joybot-engine/library/`, copied with the add-on), each item checked against the format above (unknown fields, a path that leads out, a file missing: the item is left out and said in the log); add an item to a Workspace: a starter kit's files copied where no file of that name exists, the skipped ones listed; a skill copied to `.agents/skills/<id>/`; a design pack to `design-pack/` with its skill, a second one asked about and replacing the first; a prompt handed to `prompts` (phase 9, when it is in). A new step in `_SCHEMA` keeps what was added to which Workspace. `attach.py` writes `skills.trusted_project_dirs` for each Member of a Workspace that has Library skills, and again when Members change. Removing: a skill's folder removed; a kit's files left. Routes: the shelf, one item, add, remove.

- **Owner:** `library.py`; `attach.py` for the trust list. **Files:** `library.py` (new), `attach.py`, `store.py`, `dashboard/plugin_api.py` (and the Members route calls the trust update), `joybot-engine/install.py` (copies the shelf), `joybot-engine/tests/test_library.py` (new, with items made in the test's own folder), `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_library.py`: a kit copies its files and replaces none; an item whose file path is `../x` or absolute is left out; a skill lands in `.agents/skills` and every Member's settings list the folder, and a Member taken out loses it; removing a kit leaves its files; a second design pack is refused until asked. On the real app: a starter kit added to a Workspace made for the check shows its files in Files, and a Member on a key uses the added skill in a new conversation.
- **Tier** 3. **Model** Opus 5.5, medium; its review Opus 5.5, high. **Waits on** phase 2 (an Agent must not be able to write a trusted skill before any folder is trusted). **Real app** not needed until its last check.

## Phase 7. The Library's screen

The book tile at the bottom left of the list, as drawn on JF-04 and JF-06; the Library page of JF-15: chips by kind, the grid of cards, the chosen item on the right with what it adds, "Add to <Workspace>", "Added", "Start a Session with it"; from Home, the Workspace asked for; the line on skills about the plan.

- **Owner:** the plugin's `library/`. **Files:** `library/api.ts`, `library/model.ts` (new) and their tests, `screens/Library.tsx` (new), `shell/Sidebar.tsx` (the tile), `plugin.tsx` (the route), `i18n/en/library.ts` (new).
- **Check:** `pnpm exec vitest run --project ui src/plugins/joybot` passes with tests of the page (the chips narrow, an added item shows "Added", a search with no match says so, a skill says the plan line); typecheck and lint pass. On the real app: a picture beside JF-15, on the real shelf.
- **Tier** 2. **Model** Sonnet 5.5, medium (one module to a drawing). **Waits on** phase 0 (JF-15) and phase 6. **Real app** needed for the picture.

## Phase 8. Guided Sessions, and "Show the exact instruction"

A guided item started from the Library or Quick actions opens a new Session in that Workspace as on JF-16: the title, the steps, "Show the exact instruction" with "Copy" and "Change it first", "Start". "Start" sends the instruction, unchanged, as the Owner's first message; the instruction stays readable from that first message. "Change it first" puts it in the message box and the Session is an ordinary one.

- **Owner:** `library.py` (the instruction, unchanged); the plugin's `chat/GuidedSession.tsx` for the screen. **Files:** `chat/GuidedSession.tsx` (new) and its test, `chat/NewSession.tsx`, `library/api.ts`, `shell/QuickActions.tsx`, `i18n/en/library.ts`.
- **Check:** vitest passes with a test that the text sent equals the item's `instruction` byte for byte, and that "Change it first" sends nothing; typecheck and lint pass. On the real app: a guided Session started, its first message read in the conversation and compared with the shelf's file; a picture beside JF-16.
- **Tier** 2. **Model** Opus 5.5, medium. **Waits on** phases 0 (JF-16), 6, 7, and 9 (both touch `NewSession.tsx`). **Real app** needed.

## Phase 9. Saved prompts

`prompts.py` and a new step in `_SCHEMA`: a Workspace's prompts, at most 50, a name and the words, the Owner's alone (no Agent tool reaches them). Routes: list, save, rename, delete. On screen: "Save as a prompt" in the row actions of the Owner's message; a "Prompts" group in Quick actions; the newest four among the "Ways to start" of a new Session; a prompt fills the message box and sends nothing.

- **Owner:** `prompts.py`; the plugin's `prompts/`. **Files:** `prompts.py` (new), `store.py`, `dashboard/plugin_api.py`, `joybot-engine/tests/test_prompts.py` (new), `prompts/api.ts` (new) and its test, `chat/OwnerHeading.tsx`, `shell/QuickActions.tsx`, `chat/NewSession.tsx`, `i18n/en/prompts.ts` (new), `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_prompts.py` (the 51st is refused with words; an empty name or words is refused; a Workspace's prompts are not seen in another) and vitest (a prompt fills the box and sends nothing; the four newest show as ways to start) pass. On the real app: a message saved as a prompt is found in Quick actions and starts a new Session's box.
- **Tier** 2. **Model** Sonnet 5.5, medium. **Waits on** nothing. **Real app** needed for its last check.

## Phase 10. The first Library

The items of the design's paragraph 9, written new in Joyfillia's words, in the format above, under `joybot-engine/library/`. Each skill is a short `SKILL.md`; each kit's files are plain and work when opened; each guided instruction is under 2,000 characters and tells the Agent to ask one question at a time.

- **Owner:** the shelf, `joybot-engine/library/`. **Files:** `joybot-engine/library/**` (new), `joybot-engine/tests/test_library_shelf.py` (new).
- **Check:** `pytest joybot-engine/tests/test_library_shelf.py`: every item loads through `library.py` (once phase 6 is in; before it, through a check of `item.json` against the format), counts match the design (3, 2, 2, 3, 8), and no file names another product or any earlier name of the app (a list of words the test refuses). The orchestrator reads every item.
- **Tier** 1. **Model** Sonnet 5.5, medium. **Waits on** nothing for writing; phase 6 for its last check. **Real app** not needed.

## Phase 11. The end of the stage

The design's "How it is known to be done", run on the real app in a Workspace made for the check, with pictures beside the four drawings. A security review of phases 1, 2, 3, 5 and 6 (file writing, the guard, deleting Memories, trusted instructions) by a different model from the one that built each. The full checks, compared with the baseline. Memories and Approvals looked at before and after, and what the run made deleted.

- **Owner:** the orchestrator. **Files:** none of the code; the record ([what is built](../engineering/what-is-built.md), the ledger, the board).
- **Check:** `pnpm run test:ui` and `pnpm run test:desktop:platforms` fail in no file that passed in the baseline; `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing; the pictures stand beside their drawings.
- **Tier** 3. **Model** the orchestrator; the security review Opus 5.5, high, by a thread that built none of it. **Waits on** every phase. **Real app** needed.

## The order and who builds

```
day one:  P0 drawings   P1 notes   P2 guard   P5a tidy rules   P9 prompts   P10 first Library
              |            |          |              |              |              |
              |            +--> P3 reading back      |              |              |
              |            +--------------------> P5b the night     |              |
              |                       |                             |              |
              |                       +--> P6 Library shelf <-------+--------------+ (P6 hands prompts to P9; P10's last check)
              +--> P4a notes and map (also P1)
              |    P4b cards (P3, P5b)
              +--> P7 Library screen (also P6)
              +--> P8 guided Sessions (also P6, P7, P9)
                                     P11 the end (all)
```

Six phases start together on day one: 0, 1, 2, 5a, 9 and 10, each in its own worktree, within the Owner's standing yes of eight workers. Phase 3 and 5b follow 1; 6 follows 2; 4a follows 0 and 1; 4b follows 3 and 5b; 7 follows 0 and 6; 8 follows 0, 6, 7 and 9; 11 is last. Only one worker at a time uses the real app. Every brief names its model and effort on [the board](../process/board.md). Nothing here waits on another stage: stage 3's history module (`history.py`) is built, and the Inbox of stage 5 is not needed.
