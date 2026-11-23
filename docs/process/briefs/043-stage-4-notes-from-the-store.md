# 043: notes from the store (stage 4, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It writes files into the Owner's folders and changes what the folder's history sees
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach. Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 1, "Notes from the store"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). 

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: "How every phase is worked", "Where the code goes", "Files that several phases touch", "Names fixed now", and your phase
- `docs/plan/stage-4-design.md`: what stage 4 builds, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely (and the joybot vitest project, if you change the plugin); ask before the full add-on suite. Every "On the real app" check of the plan is run by the orchestrator after your report.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. Only if you change the plugin: `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases of stage 4 at the same time. The plan's section "Files that several phases touch" is the rule: append your own step to `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase and the design's choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different model follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_notes.py -q -p no:cacheprovider` passes, with a test for every case the phase's "Check" lists.
2. The tests of the files you changed still pass: `pytest joybot-engine/tests -q -p no:cacheprovider -k "history or recall or store or brain"`.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

No departure from the plan's owner module, files or check. Where the plan is silent:

- **Kept out when a folder first gets a history:** `history.ensure_history(folder, kept_out=...)` writes the exclusion after `git init` and before the first save; `/folders/history/start` passes `notes.kept_out(folder)`. History stays ignorant of notes; notes names the folder.
- **Every write** also calls `history.keep_out` first (plain file I/O when `.git` is a folder), so a history started some other way is caught at the next note.
- **Page names** are made safe once, when kept (`notes.page_for`), and checked again before a file is written. A topic past 30 goes to Notes. The Front page and Notes are never a kept page name (Notes is `''`).
- **A topic page with no Memory left** is taken away only if it still starts as Joyfillia writes a page; any other file in the notes folder is the Owner's and left alone (phase 3's fingerprints make this exact).
- **Who** is the name the Owner gave the Agent (`Staff`), else the id written as the screens write it ("Frank noted"); the Owner is "The Owner said" or "The Owner corrected". Days and times are on the computer's clock. "updated" is the newest Memory's time, not now, so a write with nothing changed is identical.
- **The Owner's doors** also take `page` (add, and PATCH to move a Memory to another page), for phase 4.

## Report

**Status: done after the orchestrator's yes (23 November 2026) to two test edits.** Code `e9e9d2dfb6f`, merged with origin/main (`493dd2a855e`), VERSION 68 (`10538d37dba`).

- **The two edits, as approved, nothing more:** `test_recall.py:130` adds `"page"` to the exact set of the tool's words. `test_books.py:258-261` writes the old row with plain SQL against the store held at step 3, in place of `record()`. Both pass alone (`2 passed in 4.91s`). **Done-when 2 run again: `800 passed, 2 skipped, 1816 deselected in 2404.00s (0:40:03)`.** The first run's two failures, below, are kept as the record. Lint: my first commits from Git Bash ran no hook ("Can't find lefthook in PATH"), so the pre-commit lint (`just ruff`, the hook's own command) was run by hand afterwards on every file changed: `All checks passed!`. The test-edit commit `685d44c9254` ran the hook: `✓ lint python`.
- **After 059 reached main (merge with origin/main, VERSION 69):** `notes.notes_folder` now takes the folder from `folder.notes_folder`, and `MARKER`/`FOLDER_NAMES` are `folder.py`'s `NOTES_MARK`, `NOTES`, `NOTES_BESIDE`. It keeps two refusals: the named folder exists unmarked (the Owner's own `Brain notes`), or it leads outside. 059's reviewed rule already keeps a marked `Brain notes`, so the first row of the table below now agrees. A new test pins that, and that both modules give the same answer. Merge conflicts: `_SCHEMA` (main's steps first, then my step), `in_workspace` beside `every_memory`, and the routes blocks (both kept). Results after this merge: Done-when 1 gives `66 passed in 24.88s`. Done-when 2 gives `891 passed, 2 skipped, 2300 deselected in 2589.91s`. `test_notes`, `test_folder_notes`, `test_guard_notes` and `test_tidy` together give `264 passed`. The engine check prints nothing.
- **Not mine, found at the merge:** 044's `tidy.run(write_notes=...)` has no caller passing `notes.refresh`, and a tidy "Merge" deletes Memories without `notes.after_change`. Phase 5b, or whoever wires the tidy routes: `write_notes=lambda w: notes.refresh(store, w.id)`, and `notes.after_change(store, ws_id)` after each answer that changes a Memory.
- **Same answer as 059's `folder.notes_folder`?** (before 059's review) Not in every case. They agree when `brain` is marked, when nothing is there, and when an unmarked `brain` sits beside a free or marked `Brain notes`. They differ in three cases: (a) `brain` gone and `Brain notes` marked (mine says `Brain notes`, 059 says `brain`); (b) both taken by the Owner (mine None, 059 `Brain notes`); (c) the chosen folder leads outside (mine None, 059 the path). The change once 059 is on main is about 5 lines: `notes.notes_folder` takes the name from `folder.notes_folder` and keeps only its two refusals on top (an unmarked `Brain notes` of the Owner's, a link leading outside), and the three names become `folder.py`'s. That takes 059's rule for (a).

- **Done when 1:** `pytest joybot-engine/tests/test_notes.py` gives `65 passed in 46.11s`, after the merge. It covers every case in the phase's Check, the doors, the two routes and `keep_out`.
- **Done when 2:** `-k "history or recall or store or brain"` gives `2 failed, 798 passed, 2 skipped, 1816 deselected in 1310.68s`:
  - `test_recall.py::test_the_tools_ask_for_what_the_provider_reads` asserts the tool takes exactly `{"text", "stated_by_owner", "workspace"}`. The plan adds `page`. Proposed fix: add `"page"` to that set.
  - `test_books.py::test_a_store_from_plan_2_gains_the_books_and_keeps_its_memories` runs today's `record()` against a store held at schema step 3. `memories.page` does not exist there, so the insert fails. Any new column on `memories` breaks this test. Proposed fix: write the old row with plain SQL instead of `record()`. Bending `store.py` to skip a column that is missing would be the wrong fix.
- **Done when 3:** the engine check prints nothing (after the merge).
- Not run: the plugin checks (no plugin change; `pnpm install` not run), lint (no ruff in the environment), the whole add-on suite. The real-app check is the orchestrator's.
- **TDD, honestly:** tests were written before the code, but the first run came after the code because the environment was still installing. Their first red was not seen.

**Interface for phases 3, 4, 5** (`notes.py`):
- Names: `MARKER`, `FOLDER_NAMES`, `PAGES`, `NAMED`, `MAX_TOPICS`.
- `page_name(asked)` (pure; `''` is Notes) and `page_for(store, ws, asked)` (with existing topics and the limit).
- `pages(memories) -> [Page(name, memories, count, .file)]` and `render(pages, name, names) -> {file: text}`; `line(memory, names)` for one line.
- `notes_folder(folder)`, `kept_out(folder)`, `notes_of(store, ws) -> Notes`, `refresh(store, ws) -> changed files | None`, `after_change(store, *ws_ids)`, which never raises and notes a problem.
- Store: `Memory.page`, `record(page=)`, `set_page`, `in_workspace`, `folder`.
- History: `keep_out(folder, name)`, `ensure_history(folder, kept_out=)`.
- Routes: `GET /notes?workspace_id`, `GET /notes/page?workspace_id&page`. Memory routes take `page` (POST, PATCH).
- Phase 3 can map a line to its Memory by its place: a page's lines follow `Page.memories` in order.

**The two questions.** It solves today's problem (notes exist). The next change is easier: one owner module, and `after_change` is the one call each door makes. Tidy (phase 5) calls `refresh` per Workspace.

**Debt.** Taking away an old topic page judges by its header. Phase 3's fingerprints should replace that (owner: phase 3). Another program holding a note open can make a write fail. The Memory is still kept, the problem is noted, and the next change writes the note again.

**Security.** Checked by tests: page-name path traversal and reserved names, a junction or link in place of the notes folder, a linked `info/exclude`, Company memory never written, writes atomic. Not checked: whether the Files tool renders note Markdown as HTML. Agents can already write `.md` files into the folder, so this adds no new door.

**Surprising.** On this computer, `python3` in Git Bash writes CRLF in text mode; I fixed this in my own files. The `-k` run takes about 22 minutes here.

## Verification

(The orchestrator writes this.)
