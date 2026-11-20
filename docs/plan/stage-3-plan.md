# Stage 3, Teams: the plan

Status: **in work.** It follows [the design](stage-3-design.md), approved on 21 November 2026, and stands on [the ground](../engineering/stage-3-ground.md). Stage 3 is tier 3 as a whole (ledger, 21 November 2026).

## How every phase is worked

Each phase is cut into briefs in `docs/process/briefs/`, one per worker, each with a board row. A brief's "Done when" is a command, and for anything on screen a picture of the real app beside its drawing. The orchestrator runs every check again before a result counts, and brings it to `main`. A phase ends with the fast loop; the stage ends with the full run. A choice the Owner would have been asked is made, written in the [ledger](../decisions/ledger.md), and shown at the end.

Where the code goes:

- **The history of a folder** (what changed, save, undo, the list of saves, merging a copy, the online copy) is one new module of the add-on, `joybot-engine/addon/joybot/history.py`. It runs the `git` program with a list of arguments and never through a shell, only on a path inside a Workspace's folder, and it is reached through the add-on's own doors in `dashboard/plugin_api.py`. The engine app's git calls are not used for Joyfillia's screens, because they bypass the guard.
- **The Roadmap** is a table of Joyfillia's own in the store (`store.py`), not the engine's task board, whose columns and fields are not the Roadmap's.
- **A worker** is an Agent whose Mission Task runs in a copy of the Workspace's folder, made the engine's way (workspace kind `worktree`), in place of the scratch folder of today (`board.py:120`).
- **What reacts by itself** (the Boss acting on reports, problems to the Chief of Staff) looks at a Mission's state from the plugin every 10 seconds while the app is open. With the app closed nothing reacts, and the Mission waits.

## Phase 1. History of a folder, at the bottom

`history.py` and its doors: give a folder a history if it has none (the engine's way: `git init` and a first save), what changed since the last save (each file, its kind, who changed it where the add-on knows), save with a line, undo all (a hidden save is made first, so the undo can itself be undone), the list of saves, and whether each is only on this computer.

**Check.** `pytest joybot-engine/tests/test_history.py` passes on a temporary folder: a folder with no history gets one; a change is listed; Save makes a save with the line; Undo all brings the folder back and the hidden save holds what was undone; a path outside the Workspace's folder is refused; a file name that starts with `-` cannot be read as an option.

## Phase 2. A copy of the folder, and merging it back

First, in the guard: an Agent's write inside a Workspace folder's hidden `.git` waits for the Owner's Approval, like a change outside the folder (review 006, 21 November 2026). A setting planted there would make any program that reads the history, the Owner's own terminal included, run what it names.


A copy for one worker, made inside the Workspace's folder; merging a copy back one at a time; a clash stops the merge and leaves the folder exactly as before, with the two versions kept for "Show me both"; a copy with unmerged work is never removed except by "Throw this away" with the Owner's yes; a merged copy is removed.

**Check.** `pytest joybot-engine/tests/test_history_copies.py`: two copies that change different files merge cleanly; two that change the same lines stop, and `git status` of the folder is clean and its files are byte for byte as before; an unmerged copy survives the add-on being loaded again; "throw away" without the yes is refused.

## Phase 3. Save and share, on screen

The view of JF-11 in the Files tool, reached from "See what changed": changes in sentences, Save with the proposed line, Undo all, the list of saves. "Get the latest", "Share them" and "Ask for a review" only with an online copy; a share by an Agent waits on the Approvals screen; the Owner's own press shares.

**Check.** `vitest run --project ui src/plugins/joybot` passes with new tests of the view; on the real app, in a Workspace made for the check, a change made by an Agent is listed and saved, and a picture of the panel stands beside JF-11. A share asked for by an Agent appears on the Approvals screen and goes nowhere until approved.

## Phase 4. A Session becomes a Boss

The dialog of JF-12, opened from a Session when the Owner asks for workers; a Mission started from that Session, its Agent as Boss; one Task per worker, each in its own copy, with the worker's program and effort; the Session marked BOSS, its workers folded under it; one terminal pane per worker, as on JF-02; "Merge what is done" and the clash card.

**Check.** Tests of the dialog and the list pass; on the real app a Session split into three workers makes three copies, each worker changes only its own, "Merge what is done" brings all three into the folder; a picture stands beside JF-02 and JF-12.

## Phase 5. Reports, and the Boss acting on them

A worker's report reaches the Boss's conversation. With "acts on reports by itself" on, the Boss goes on by itself, at most 6 times an hour; the next report waits above the message box. With it off, each report waits for the Owner's click. A switch per worker; workers kept as Sessions when the Boss steps down.

**Check.** Tests of the watcher with a clock: the seventh report in an hour waits; with the switch off nothing is sent; on the real app a finished worker's report appears in the Boss's conversation.

## Phase 6. A Budget for one Mission, and problems to the Chief of Staff

A third kind of Budget in `budget.py`, checked in `guard.py` for every Task of that Mission; runs counted for work on a plan. A worker that fails or stalls is tried once more; after the second failure the Chief of Staff says so in Needs you.

**Check.** `pytest` tests: a Mission over its Budget is held and the Company's and an Agent's Budgets still hold; a Task failed twice raises one line for the Chief of Staff and not two. On the real app a Mission with a Budget of a few cents pauses and asks.

## Phase 7. The Roadmap

The store's table of cards (title, column, priority, area, who is on it, the Session it was handed to); the page of JF-03 under a Workspace's places; a tool for Agents to move their own cards; "Hand to a Session"; "Tidy" by the Chief of Staff.

**Check.** `pytest` tests of the table and the tool (an Agent moves only cards it is on); tests of the page; on the real app a card handed to a Session starts one, and a picture stands beside JF-03.

## Phase 8. A Session on its own copy, and a Mission from Home

The chip "In the folder / On a copy" under a new Session's box, with "Merge into the folder" and "Throw it away"; the Chief of Staff's card on Home ("This is a job for a team"), which starts nothing until pressed.

**Check.** Tests of both; on the real app a Session on a copy leaves the folder untouched until merged; a request typed on Home gets the card, and no Mission exists until it is pressed.

## Phase 9. The proof workflow, and the end of the stage

The proof workflow run twice on the Owner's ChatGPT plan, on two of its models; quality and cost written in [what is built](../engineering/what-is-built.md). The full checks, compared with the baseline. The pictures of the stage shown to the Owner.

**Check.** Both runs are written down; `test:ui` and `test:desktop:platforms` fail in no file that passed in the baseline; the engine's folders are unchanged.

## The order and who builds

Phases 1 and 7 do not depend on each other and start together. Phase 2 follows 1; 3 follows 1; 4 follows 2; 5 and 6 follow 4; 8 follows 2 and 4; 9 is last. Every brief names its model and effort on [the board](../process/board.md). The security review of phases 1 to 3 (shell, files, sharing) is done by a different model from the one that built them.
