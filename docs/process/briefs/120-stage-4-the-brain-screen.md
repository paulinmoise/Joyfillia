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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)