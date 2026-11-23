# 037: stage 6, Plugins: the ground, the design and the plan

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You write documents only; no code.

- **Tier:** 3. Other people's code running in the app; documents only
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no. The design is the approach; the orchestrator reads it before anything is built

## Goal

Stage 6 can be built in parallel by several workers the day your three documents land. The Owner's ruling of 23 November 2026 (ledger) counts as his yes to build a recorded design without waiting, so the design must be complete enough to build from and honest about every choice it makes for him.

The two questions: today's problem is that stage 6 has no design. The next change is easier when the box a plugin lives in, and the one door its actions pass through, are decided once, so that every plugin of the first set, the store of stage 7 and an Agent that builds a plugin all use the same contract.

Stage 6 is, from `docs/product/features.md` (every row marked "(6)"):

- Plugins: small apps in tabs beside the conversation, each shut in a box of its own, with actions an Agent can use. What a plugin may reach is shown before it is installed. The Owner sets what an Agent may do with each.
- An Agent builds a plugin: it asks once, shows a drawing first, builds, checks, and installs with the Owner's yes. Four starting points: simple, talks to one service, own account, paid.
- Copy a plugin to change it; install one from a link to its source.
- A first set of Joyfillia's own: a board, colours, icons, a data table, pictures, QR codes, a timer, a notepad, a timeline.
- A maker charges for a plugin through the maker's own checkout.
- A board that shows every preview tab side by side, at three sizes.
- Comments pinned on a page and sent to the Agent in one go, each with a picture of its spot.

## Read first

- `CLAUDE.md`, `JOYFILLIA.md`, `docs/GLOSSARY.md`, `docs/product/features.md`, `docs/product/requirements.md`
- `docs/plan/roadmap.md`; the shape to copy: `docs/engineering/stage-3-ground.md`, `docs/plan/stage-3-design.md`, `docs/plan/stage-3-plan.md`
- `docs/engineering/foundations.md`: how Joyfillia's own screens are a bundled plugin of the engine's app, and how the tool panel and its tabs work (`apps/desktop/src/plugins/joybot/shell/ToolPanel.tsx`, `plugin.tsx`)
- The engine's app, read only: how it finds, loads and isolates its plugins, its preview and its browser tool; Electron's settings for the window (sandbox, context isolation, webviews or frames, content security policy)
- The guard and Approval: `joybot-engine/addon/joybot/guard.py`, `outside.py`; the ledger's rulings on what an Agent may reach
- `design/README.md`, `design/kit/`, `design/screens/`

## In scope

Three new files, and "Report" in this file:

1. `docs/engineering/stage-6-ground.md`: what the engine's app and Joyfillia already have for each feature, with paths and line numbers, and what is missing. Facts only.
2. `docs/plan/stage-6-design.md`: in the shape of stage 3's design. It must hold:
   - **The screens.** A table. Each screen is either "the design system only" (name the built screen whose pattern it follows) or "needs a drawing" (describe it so exactly that it can be drawn without asking).
   - **The contract of a plugin**, one section: its files and manifest, the box it runs in, what it can and cannot reach, how it declares what it needs, how an Agent's action reaches it and passes the guard, where it keeps its data, how it is installed, copied, updated and removed. One contract for Joyfillia's own first set, for a plugin an Agent builds, and for the store of stage 7.
   - What stage 6 builds, in numbered plain paragraphs; what is not in it and where that comes; what it stands on; how it is known to be done.
   - **The threat model**, one section: a plugin that reads the Owner's files or keys, calls out to the network, draws over the app, sends an Agent instructions through an action's result, or pretends to be Joyfillia; an install from a link; what stops each.
   - **Choices made for the Owner**, each as a line ready for the ledger: the choice, what was rejected, what it costs if wrong.
   - **Needs the Owner.** Anything that needs a secret, a sign-in, money, an outward step or a new dependency (with its licence, MIT or Apache-2.0 only). The first set (QR codes, a data table, a timeline and the rest) must be designed on what is already installed where that is possible; list anything that is not.
3. `docs/plan/stage-6-plan.md`: in the shape of stage 3's plan. Phases cut into thin slices. For each phase: what is built, the module that owns the rule, the files it will touch, its check (a command, and what is seen on the real app), its tier, the model and effort proposed, the review it needs, what it waits on, and whether it can be built without the real app. The first set is cut so that each small plugin is one worker's job once the box exists. End with the dependency graph: which phases start together on day one.

## Not in scope

Any code, test or config. The engine's folders. The ledger, the board, progress, known issues, what is built. The locked drawings. The data folder: never read.

## Constraints

- Nothing runs on sample data.
- Nothing from another product: no code, file, wording, drawing or name. Only MIT and Apache-2.0 code inside.
- Name no other product beyond what the existing documents name. Never the app's earlier names.
- Plain words, short sentences.

## Skills to load

`agent-skills:spec-driven-development`, `agent-skills:planning-and-task-breakdown`, `agent-skills:security-and-hardening`

## Done when

1. The three files exist and `git diff --stat origin/main` names only them and this brief.
2. Every row marked "(6)" in `docs/product/features.md` is named in the design as built in a numbered paragraph, or under "What is not in stage 6" with where it comes.
3. Every phase of the plan has: owner module, files, check, tier, model, review, waits on.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the engine's app cannot shut a plugin in a box without an edit that is more than a marked line or two
- something outside the scope must be touched

## Report

**Done, documents only. Commit `32268232fec`** on `room/037-stage-6-design-and-plan-opus-high-g4nm`, base `b4ef9536a66`.

- **Built:** `docs/engineering/stage-6-ground.md` (83 lines), `docs/plan/stage-6-design.md` (290), `docs/plan/stage-6-plan.md` (272).
- **The main finding:** the engine app's own plugins are not a box. Its loader says they run "with FULL app authority" (`runtime-loader.ts:21-35`), and a standalone one in `<data folder>\desktop-plugins` starts switched on (`:538-541`). So the design builds Joyfillia's own box: a `<webview>` on a session of its own per plugin and Workspace, with the network wall at the session, and one door whose caller is read from the session. Cost: one new main-process file plus **two marked lines in `main.ts`** (starting it, and the privileged-scheme list at `:1804`). That is inside the stop rule, so I did not stop.
- **Rejected:** a sandboxed frame in the window. The window has no content policy, and a frame's own navigation and WebRTC are not walled from the page.
- **Found:** the engine already has pinned comments, each with a picture of its spot, sent to the message box unsent (`lib/preview-annotate/flush.ts:18-40`). Joyfillia hides that button (`ui/shell.css:88-95`). Preview sizes exist; a board of all tabs does not.
- **Screens:** 4 need a drawing (install sheet, New plugin, preview board, comments), each described so it can be drawn without asking. Everything else follows a built screen.
- **Choices for the Owner:** 16 ledger-ready lines. **Needs the Owner:** one yes, offered and not decided (start the engine app's disk-door plugins switched off; one more marked line). No new dependency: `qrcode` 1.5.4 and `@tabler/icons` 3.49.0 are already installed and MIT as published. Their licences were not read from installed files: this worktree has no `node_modules`. `lucide-react` is ISC, so it is not used.
- **Plan:** phases D and 1 to 12. Day one: D (drawings), 1 (the box), 2 (the shelf), with no shared file. The first set is nine one-worker briefs after 1 to 3. 8b (own account) waits on stage 5's Vault.

**Done when, as run:**
1. `git diff --stat origin/main` → 5 files: my 3, plus `ledger.md` and `board.md`. Those two come from `origin/main` moving on after my base (`f31a5ae6dcb`, `fb803a29b7c`), not from me. `git diff --stat origin/main...HEAD` → `3 files changed, 645 insertions(+)`, only my three. The brief is the second commit.
2. All 7 "(6)" rows (`features.md:59,60,121-125`) are paragraphs 1-11 of "What stage 6 builds"; the store and sharing go under "What is not in stage 6".
3. A grep of the plan's tables → 13 phases, each with all 7 fields: Owner, Files, Check, Tier, Model, Review, Waits on.
4. Engine check → printed nothing.

Fast loop: not run. No code changed, and the brief says documents only.

**Two questions:** today's problem is solved: stage 6 has a design and a plan. The next change gets easier: the box, the manifest and the one door are decided once, for the first set, an Agent's build, a link and stage 7's store.

**Surprising:** phase 1 has to measure WebRTC on the real app, because the session's wall does not see it. No instruction was found in any file read.

## Verification

(The orchestrator writes this.)
