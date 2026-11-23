# 035: stage 4, the Brain as notes and the Library: the ground, the design and the plan

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You write documents only; no code.

- **Tier:** 2. A big feature set; documents only
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no. The design is the approach; the orchestrator reads it before anything is built

## Goal

Stage 4 can be built in parallel by several workers the day your three documents land. The Owner's ruling of 23 November 2026 (ledger) counts as his yes to build a recorded design without waiting, so the design must be complete enough to build from and honest about every choice it makes for him.

The two questions: today's problem is that stage 4 has no design, so nothing may be built. The next change is easier when each phase names the one module that owns its rule and the files it touches, so that workers do not collide.

Stage 4 is: the Brain as readable linked notes in the Workspace's folder, with a front page; the Brain as a map and as a list of notes; the nightly tidy-up of the Brain; the Library (Skills, starter kits and design packs, guided Sessions, saved prompts, added per Workspace); "Show the exact instruction" on a guided Session. The rows are in `docs/product/features.md`, every row marked "(4)".

## Read first

- `CLAUDE.md`, `JOYFILLIA.md`, `docs/GLOSSARY.md`, `docs/product/features.md`, `docs/product/requirements.md`, `docs/product/vision.md`
- `docs/plan/roadmap.md`; the shape to copy: `docs/engineering/stage-3-ground.md`, `docs/plan/stage-3-design.md`, `docs/plan/stage-3-plan.md`
- `docs/decisions/0002-one-brain-in-one-shared-store.md`, and the ledger's rulings on the Brain
- `docs/engineering/foundations.md`, `docs/engineering/what-is-built.md`
- The Brain as built: `joybot-engine/addon/joybot/recall.py`, `store.py`, `access.py`; the plugin's `brain/` and `screens/Brain.tsx`
- The engine, read only: its skills, its memory, its scheduler (`cron/`), and how the engine's app lists and installs skills
- `design/README.md`, `design/kit/`, `design/screens/`

## In scope

Three new files, and "Report" in this file:

1. `docs/engineering/stage-4-ground.md`: what the engine and Joyfillia already have for each feature of stage 4, with paths and line numbers, and what is missing. Facts only.
2. `docs/plan/stage-4-design.md`: in the shape of stage 3's design. It must hold:
   - **The screens.** A table. Each screen is either "the design system only" (name the built screen whose pattern it follows) or "needs a drawing" (describe it so exactly that it can be drawn without asking: the frame it copies, each part, each word on it). Use the glossary's words.
   - What stage 4 builds, in numbered plain paragraphs; what is not in it and where that comes; what it stands on; how it is known to be done.
   - **Choices made for the Owner.** Every choice the features list leaves open, each as a line ready for the ledger: the choice, what was rejected, what it costs if wrong.
   - **Needs the Owner.** Anything that needs a secret, a sign-in, money, an outward step or a new dependency (with its licence). For each: how the rest is built up to that point so it only has to be switched on.
3. `docs/plan/stage-4-plan.md`: in the shape of stage 3's plan. Phases cut into thin slices that each work end to end. For each phase: what is built, the module that owns the rule, the files it will touch, its check (a command, and what is seen on the real app), its tier, the model and effort proposed, what it waits on (a phase of this stage or of another), and whether it can be built without the real app. End with the dependency graph: which phases start together on day one.

## Not in scope

Any code, test or config. The engine's folders. The ledger, the board, progress, known issues, what is built (the orchestrator writes these). The locked drawings. The data folder: never read.

## Constraints

- Nothing runs on sample data: a part with no real source is an empty state or is left out. Say which.
- Notes in a Workspace's folder are written by Joyfillia inside a folder Agents also write: say how the hold on the folder, the guard and the history check (`history_watch.py`) treat them, and what an Agent may change.
- The nightly tidy-up runs with the app closed or open? Find out what the engine's scheduler can do and say so.
- Name no other product; write as the existing documents do. Never the app's earlier names.
- Plain words, short sentences, as in the documents you copy the shape from.

## Skills to load

`agent-skills:spec-driven-development`, `agent-skills:planning-and-task-breakdown`

## Done when

1. The three files exist and `git diff --stat origin/main` names only them and this brief.
2. Every row marked "(4)" in `docs/product/features.md` is named in the design as built in a numbered paragraph, or under "What is not in stage 4" with where it comes.
3. Every phase of the plan has: owner module, files, check, tier, model, waits on.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the engine cannot do something the features list takes for granted
- a feature cannot be built without a new dependency
- something outside the scope must be touched

## Report

- **Built:** the ground (what the engine and Joyfillia have, with paths and lines), the design (4 screens to draw as JF-13 to JF-16, 5 that follow the design system; 9 numbered paragraphs; 23 choices ready for the ledger; 3 things that wait for the Owner, none blocking) and the plan (phases 0 to 11, each with owner module, files, check, tier, model, waits on, real app or not; the graph: 0, 1, 2, 5a, 9 and 10 start on day one).
- **Commands run:**
  - `git diff --stat origin/main` → `docs/engineering/stage-4-ground.md | 73`, `docs/plan/stage-4-design.md | 185`, `docs/plan/stage-4-plan.md | 139`, `3 files changed, 397 insertions(+)` (before this brief's own commit)
  - `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` → printed nothing, exit 0
  - The six "(4)" rows of `features.md` (lines 33, 34, 88, 89, 90, 126) are paragraphs 8, 7, 1, 4, 5 and 6 of the design. Every phase of the plan has its Tier line (12 of 12).
  - The fast loop was not run: no code changed.
- **Files changed:** the three above, and this Report.
- **Branch and commit:** `room/035-stage-4-design-and-plan-opus-medium-p9ke`, `995967db305`, rebased on `origin/main` at `fb803a29b7c`.
- **Not done:** the drawings (phase 0 of the plan). Nothing was run on the real app; the ground is a reading. Not measured: whether the engine loads a folder's skills for a Session Joyfillia starts, and whether the engine's job command can make a job with no Agent (phase 5b finds out first).
- **Surprising:**
  - The engine already has skills per folder (`<root>/.agents/skills`), loaded only for a folder in each Agent's trust list. The Library stands on it; an Agent's write there must wait for Approval (choice 17), or it could write itself trusted instructions.
  - Library skills cannot reach an Agent on the plan: Joyfillia's own ruling of 20 November turned all skills off there. Not an engine limit, so not a stop; the design says so on screen (choice 22).
  - The tidy-up runs with the app's window closed (the scheduler lives in the engine, which keeps running), not with the computer off; a missed night runs once at the next start.
  - Notes written into the folder would raise the workers' wall and be caught by Save and Undo all; keeping them out of the history answers all three (choice 7).
  - No instruction was found in any file read.
- **Next change:** easier. Each rule has one owner module named in the plan; shared files (`store.py`, `plugin_api.py`, `VERSION`, `NewSession.tsx`) have a merge rule. No debt left. Watch: the schema step numbers are given at merge, so tests must not name them.

## Verification

(The orchestrator writes this.)
