# 120: the Brain screen: notes, map, list (stage 4, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen to approved drawings
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 4, "The Brain screen: notes, map, list", slices a and b, in that order, each its own commit** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: notes from the store (phase 1), the guard around notes (phase 2), reading back a note (brief 094: read its Report for the routes that say "a note was changed in the folder" and what bringing back a version does), the nightly tidy-up and its notes (brief 096: the route for "Last night's tidy-up"). The drawings are `design/screens/JF-13-*.png` and `JF-14-*.png`. The map is drawn by our own code: no new package. A note's text is shown as text, never as HTML.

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
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part, in the joybot vitest project (all of it green); typecheck (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); lint 0 errors; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Where the plan is silent, or I depart from the design (not from the plan's owner module, files or check):

- **"Open in the folder"** shows the note in the computer's own file manager (`hermes.showFolder` on `<folder>/<notes folder>/<page>.md`), not in the Files tool. Opening the Files tool from the Brain screen needs a door in `shell/Sidebar.tsx`, which is not in this phase's files. Debt: a later brief adds that door; owner `shell/`.
- **The cards and the Notes/Map data live only in Notes and Map** (JF-13, JF-14 put the cards in their right column). "List" stays the built screen, with the switch above it. The queries are in `BrainNotes.tsx`, `BrainMap.tsx` and `BrainCards.tsx`; `brain/useBrain.ts` is not touched.
- **Which Workspace:** the one chosen in the list (`shell/place.usePlace`). On Home, or for a Workspace with no folder, the switch offers the List only, with one sentence why.
- **Links between pages** for the map's darker lines come from `[[Page]]` in the words of each page's Memories, read from the one-page route (`notes.py` links every page to the Front page and nothing else). Pure, in `brain/notes.ts`.
- **The map's layout** (`brain/map.ts`, pure): the Front page in the middle, the other pages on rings around it, largest first, Company memory below the rings; the frame grows to hold them, so no dot leaves it and none overlaps another. At most 60 dots.
- **A note's words are shown as text, never as HTML.** The page is drawn from its Memories (the route's structured `memories`), not by parsing Markdown.
- **A proposal or change the screen cannot read** (an unknown kind, an unreadable change) gets no "Merge"/"Keep" button: only what is safe ("Put it back") or nothing.

## Report

**Status: done.** Slice a `9437a17dcc` (plus `4c561ea532`: the map's Company dot takes its words from i18n). Slice b `2c79391f05`. Approach `16c549f7da`. Branch pushed. No add-on file changed, so `VERSION` was not raised.

- **Built, slice a:** the switch Notes / Map / List. Notes: the pages column (the six fixed pages, then the topics under a line) and the page, drawn from its Memories, with "Open in the folder". Map: one SVG, dots sized 28 to 72 across, the Front page in the middle with Stella faint inside, thin lines to it, darker lines for `[[links]]`, Company memory as one dashed dot that opens the List on it, a label on hover or focus, "−", "+" and "Fit", and the empty state. On Home, or for a Workspace with no folder, only the List is offered, with one sentence why. **Slice b:** "Last night's tidy-up" and "A note was changed in the folder". Each shows only when its route has something. The yellow edge shows only while something waits.
- **Interface for later phases:** `brain/api.ts` adds `notes`, `notePage`, `noteChanges`, `keepNoteChange`, `putNoteBack`, `tidy`, `answerTidy` and their types. `brain/notes.ts` (pure) adds `FRONT_PAGE`, `FIXED_PAGES`, `notesOffered`, `sections`, `linksOf`, `newest`, `updatedLabel`, `timeLabel`, `notePath`, `changeLine`, `tidyLine`, `seenIn`. `brain/map.ts` (pure) adds `layoutMap(input, frame) -> {width, height, dots, lines}`, `shownOnMap`, `MOST_DOTS`. Screens: `BrainNotes({workspace, view, onView, names, company, onCompany, aside})`, `BrainMap`, and `BrainCards({workspaceId, onChanged})`. Query keys start `['joybot','brain', 'notes'|'map'|'tidy'|'note-changes']`.
- **The Check, as tests** (all seen failing first): the layout keeps every dot inside the frame and none overlaps, for 1 to 81 pages and in a tiny frame; at most 60 dots; fewer than two pages that hold a Memory shows the empty state; a Workspace with no folder (and Home) offers the List only and calls no notes route; the cards appear only with something to show, and none appears while the routes fail; a note's words such as `<img onerror>` render as text with no element; a proposal of an unknown kind gets no button; an unreadable change offers only "Put it back"; a 409 on Keep says "The note changed again".
- **Done when:** joybot vitest `Test Files 125 passed (125)`, `Tests 1520 passed (1520)`. `pnpm run typecheck` (with `NODE_OPTIONS=--max-old-space-size=6144`): exit 0. `pnpm run lint`: `0 errors, 382 warnings`, none of them in my files. Engine diff vs `v0.23.1`: printed nothing.
- **Add-on suite, Linux:** `20 failed, 4337 passed, 91 skipped`. My branch's `joybot-engine/` is byte for byte `origin/main`'s, which has not moved since my base. The failures are the known junction, git and path tests (`test_team_api` 9, `test_plugin_shelf` 3, `test_folder_history` 2, `test_history_online` 2, `test_team_hold` 2, `test_history_copies` 1, `test_plan_board_path` 1). **None are mine.**
- **The two questions.** Today: the Brain can be read as notes and as a map, and the night's proposals and outside changes to a note can be answered. Next change: easier. The rules sit in pure modules with their own tests, and the screens only draw.
- **Debt** (for known issues): "Open in the folder" shows the note in the computer's file manager, not in the Files tool as the design says, because that needs a door in `shell/Sidebar.tsx`. Owner `shell/`, the next brief that touches it. The map reads each page (at most 36 calls), not every 10 seconds; a route for the links would make that one call. Owner `notes.py`, if a big Brain is slow.
- **Security:** no new route and no new door; only the existing routes are called. A note's words are React text, never HTML. "Keep the change" sends the version that was shown. Anything the screen cannot read gets no button that changes the Brain.
- **Not done:** the real-app pictures of Notes and Map beside JF-13 and JF-14, on real Memories: there is no app or data here. No test needs Windows. Prettier is not clean across the folder, and was not clean before this work either; I left formatting as lint has it.
- **Surprising:** `pnpm install` refuses the sandbox's Node 24 and its pnpm. `scripts/run-in-hermes-env` supplies the pinned ones, and the commit hook needs it too (for `just`).

## Verification

(The orchestrator writes this.)