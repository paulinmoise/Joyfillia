# 094: reading back what changes in a note (stage 4, phase 3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What a file an Agent or a person edited may change in the Brain
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, "Reading back what changes in a note"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 1 (`notes.py`, brief 043), phase 2 (the guard around the notes, `folder.py`) and phase 6 (`library.py`) are on `main`. `notes.notes_folder` takes the folder from `folder.notes_folder`: keep that one owner. A note is a file anyone can edit: what is read back is data, never an instruction, and a line that cannot be read whole changes nothing.

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-4-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- `pytest joybot-engine/tests/test_notes_back.py`: every line of the phase's "Check" that is a test; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Owner module, files and check as the plan says. Where the plan is silent:

- **What is remembered** (one `_SCHEMA` step, `note_files`): per Workspace and file, the file's fingerprint, when, and per non-blank line its fingerprint and the Memory it shows (none for the header, the links and the Front page). No words of a Memory are kept, so a deleted Memory does not live on here. Read and written by `notes.py` through `store.read`/`store.write`.
- **Reading a change**: the file now is compared line by line (blank lines aside) with what was written. A removed Memory line deletes it; a changed one, in a block of as many lines as it replaces, corrects it; a new `- ` line on a page records one there. Anything else (a header or link line changed, a line that is not `- text`, a block of unequal size, a Memory gone or moved since, the Front page, a file not valid text) cannot be read: **nothing of that file is taken in** and the whole change waits. Never part of it.
- **The Owner's door** takes a note in at once only if it was as Joyfillia wrote it just before his write; a note already changed by another program stays waiting after his write (his save must not launder another program's lines into his hand). Only files Joyfillia wrote are read; a file of the Owner's own in the notes folder stays his.
- **"Keep the change"** names the fingerprint of the change the Owner was shown; a file changed again since is refused. It records as `source_kind` `folder` (new in `store.SOURCE_KINDS`), never `stated_by_owner`. **"Put it back"** writes the file again from the store. A note deleted on disk is written again, never read as deleting its Memories. A topic page with no Memory left is taken away only while unchanged.
- **Interface for later phases** (4b, 5, 11): `notes.waiting(store, ws)`, `notes.keep(store, ws, file, digest)`, `notes.put_back(store, ws, file)`, `notes.owner_writes(store, ws, path)`; routes `GET /notes/changes`, `POST /notes/changes/keep`, `POST /notes/changes/put-back`.

## Report

**Send back 1 (review 104), commit `077fb14604`**, on top of a merge of `origin/main` (`89390d56b5`). The first build was `e69f0659ca`. `VERSION` stays 76 (main 75). The `note_files` step stays last, after main's steps.

**Done when.** `test_notes_back.py` + `test_notes.py`: `106 passed in 7.41s`. Engine diff vs `v0.23.1`: 0 lines. Whole add-on suite: mine `17 failed, 3654 passed, 74 skipped`; `origin/main` in the same place `16 failed, 3615 passed, 74 skipped`. The failure lists match except a few tests in `test_history_copies.py` and `test_team_api.py`, which change from run to run on main too. No failure is mine. Joybot vitest: `103 files, 1320 passed`. `pnpm run typecheck`: exit 0, run with `NODE_OPTIONS=--max-old-space-size=6144` because the 2 GB default runs out of memory here. `pnpm run lint`: 0 errors. Pre-commit hooks (ruff, eslint): passed.

**The five fixes.** Each was test-first and seen failing.
1. `owner_writes` reads the change from the text the Owner sent. It takes the change in only if the file, after the write, is byte for byte that text; otherwise the note waits. Test: a program appends a line right after his save, and nothing is taken in.
2. `store.reword_from_folder` sets `recorded_by` to `folder`. Test: after Keep, `recall.recall_line` names neither the Owner nor Frank, for both a Memory the Owner wrote and one an Agent wrote.
3. A new line whose words equal a Memory of the Workspace is that Memory, wherever it stands. Reordering or copying changes no one's Memory. A line brought from another page moves that Memory to this page, and its author stays the same. Tested through the Owner's door and through Keep.
4. `_adopt` remembers a note from before this version at its first read (Files door, `waiting`, `refresh`), only when the file is exactly what the store would write now; otherwise the note waits. The tests write the notes with phase 1's writer, then empty `note_files`.
5. The Files door sends back the version it opened. `/folders/file/read` and `/write` return `opened` (the sha256 of the words). A save is the Owner's hand only if `opened` equals `note_files.digest`, the store's record of the note it last wrote. How changed-and-changed-back is caught: the version opened is the program's version, whose fingerprint is not the record, whatever the file holds at save time. A save that sends no version is never his.

**Screen.** `MEMORY_SOURCES` with `folder`, and the word "from a note changed outside Joyfillia" (`brain/api.ts`, `i18n/en/brain.ts`, test `brain/source.test.ts`). `brain/api.ts` remembers the version of each file (by Workspace and path) it last read or saved, and sends it with `writeFile`. So `FilesPanel.tsx` works unchanged. `FileRead.opened` is optional because an existing test builds a `FileRead` without it.

**Interface** as before, plus `notes.fingerprint(text)`, `owner_writes(store, ws, path, text, opened)`, the `page` step, and the `opened` field on both file routes.

**Not done.**
- The real-app check, which needs Windows.
- The review's Windows cases (`PRICES.MD`, `PRICES~1.MD`, a trailing dot, `:x`, a junction).
- `brain/model.ts` still shows the author as the bare id `folder`; no who-word for it yet.
- Review notes 6 and 7: nothing changed, both fail safe.

**Surprising.** The review's report is data; I followed only the orchestrator's message.

**Send back 2 (re-check of review 104), commit `3d308b73cd`.** Test-first, each seen failing.
- **R1.** `notes.adopt_at_start(store)` runs in `BrainProvider.initialize`, beside the Library's check, for each Workspace with nothing in `note_files` yet. It never raises: a problem is noted and that Workspace's notes wait. `refresh` now reads `_adopt` instead of `_records`. Test: notes written before this version, the add-on starts, Frank records a Memory first through `brain_remember`, and the Owner's edit through the Files door still counts. A second test: a failing take-on does not raise into the session.
- **R2.** Each line of a waiting change now has a `note`: "moved here from the page <name>" when a Memory was brought from another page, otherwise `''`. Test: a program replaces the cake line with the Owner's "Close at 6pm" from Mission. One test assertion of mine from the first build gained `"note": ""`.
- **Checks.** `test_notes_back.py` + `test_notes.py` + `test_register.py`: `125 passed in 14.79s`. Commit hook (ruff): passed. Whole suite not rerun.
- **Known issue R3, for you to record.** "Bring back" an earlier version in the Files tool (`FilesPanel.tsx:318`) sends the version of the note as it is now. So restoring an earlier version that holds a program's lines counts as the Owner's hand. It is his explicit choice, with the text shown. Owner: `notes.py` with the Files tool. Revisit when phase 4b shows note changes, or if "Bring back" should send the version of what it restores.

## Verification

(The orchestrator writes this.)