# 113: Guided Sessions, and "Show the exact instruction" (stage 4, phase 8)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen to an approved drawing
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 8, "Guided Sessions, and Show the exact instruction"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the Library's shelf (`library.py`), its screen (brief 095: `libraryApi`, `AsksToReplace`, `sentenceOf`, `useLibrary`, `wordsOfAdding`; "Start a Session with it" opens an ordinary Session today: a guided item opens as JF-16 after you), saved prompts (phase 9), and `startSession` in its one place (it checks Free's limit and returns the sentence when refused: show it). The drawing is `design/screens/JF-16-guided-session.png`. The instruction shown is the Library's own text, unchanged, as text: never rendered as HTML.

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

`tdd`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part, in the joybot vitest project; typecheck; lint; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's approach holds: `library.py` already reads `instruction` as written (never stripped or changed) and the screen is `chat/GuidedSession.tsx`. Where the plan is silent:

- `library/api.ts` gains `guidedOf(item)`: the guided parts of an item (`name`, `line`, `steps`, `instruction`) only when the kind is `guided`, there are steps and the instruction is non-empty words; anything else is null and nothing guided is shown (fail closed). The screen takes only what `guidedOf` gives.
- `chat/GuidedSession.tsx` owns the waiting guided start: `startGuided(item, agentId, folder)` keeps the item for that folder and Agent, then calls `startSession` (Free's limit: its sentence is returned, and nothing is kept). `NewSession` asks `useGuided(draft)` and draws `GuidedSession` in its place. "Start" sends `instruction` through `host.composer.submit` unchanged; "Change it first" puts it in the box with `setDraft` and the Session is ordinary; both forget the item. The instruction is a React text node in a `pre-wrap` box, never HTML.
- `shell/QuickActions.tsx` gains a `useGuidedActions` hook beside `usePromptActions`: the shelf's guided items as "Do" rows for the Workspace the list shows.
- A new test `joybot-engine/tests/test_library_guided.py` holds the owner's half: the instruction comes off the shelf byte for byte (spaces, line breaks, non-Latin letters).
- **Departure (waits for a yes):** "Start a Session with it" on the Library screen calls `startSession` directly in `screens/Library.tsx` (phase 7's file, not named in this phase). Opening JF-16 from the Library needs that one call to become `startGuided` for a guided item. I build everything else first and stop before touching that file.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)