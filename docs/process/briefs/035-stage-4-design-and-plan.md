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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
