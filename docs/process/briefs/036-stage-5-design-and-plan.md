# 036: stage 5, connected apps, the Vault and the Owner's desk: the ground, the design and the plan

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You write documents only; no code.

- **Tier:** 3. Secrets, permissions, control of the computer; documents only
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no. The design is the approach; the orchestrator reads it before anything is built

## Goal

Stage 5 can be built in parallel by several workers the day your three documents land. The Owner's ruling of 23 November 2026 (ledger) counts as his yes to build a recorded design without waiting, so the design must be complete enough to build from and honest about every choice it makes for him.

The two questions: today's problem is that stage 5 has no design, so nothing may be built. The next change is easier when each phase names the one module that owns its rule (the guard owns what an Agent may do; the Vault owns secrets) and the files it touches.

Stage 5 is, from `docs/product/features.md` (every row marked "(5)") and the roadmap's open work:

- Connectors: a built-in set, any other added by its address, switched on per conversation, named with `@`, paused in one conversation; connectors already set up on the computer in a vendor's program found and offered; two accounts of the same app.
- For each connected app: read only, read and write, or everything; ask before it sends or deletes; single actions switched off; a list of what was done.
- The Vault: keys and passwords in Windows' protected storage, handed to a Session by name and never shown to a model; chosen per Workspace; saved logins typed into the page. Keys moved into Windows' protected storage.
- Approval before spending, deleting files, the first use of a saved login, and installing software.
- One Inbox: Needs you, For your info, Done.
- Loops: work that repeats, with a calendar, quiet runs on a model of their own, and Pause.
- An Agent browses for the Owner, and an Agent controls this computer, each step behind Approval, after the five checks of decision 0005.
- "Ask for a review" in Save and share (ledger, 21 November 2026: it waits for stage 5).

## Read first

- `CLAUDE.md`, `JOYFILLIA.md`, `docs/GLOSSARY.md`, `docs/product/features.md`, `docs/product/requirements.md`
- `docs/plan/roadmap.md`; the shape to copy: `docs/engineering/stage-3-ground.md`, `docs/plan/stage-3-design.md`, `docs/plan/stage-3-plan.md`
- `docs/decisions/0005-an-agents-computer-this-one-first-then-the-cloud.md`; the ledger from 20 November 2026 to its end, above all the rulings on brief 030 and 031 (an Agent on a key runs at Low; `execute_code`, `browser_exec` and `computer_use` are off for key Agents)
- `docs/process/briefs/030-shut-the-store-to-agents.md` and `031-agents-on-a-key-run-at-low.md`; `docs/process/known-issues.md`
- As built: `joybot-engine/addon/joybot/guard.py`, `outside.py`, `budget.py`, `keycheck.py`, `access.py`; the plugin's `screens/Approvals.tsx`, `screens/Home.tsx` (Needs you), `settings/keys.ts`, `screens/AccountKeys.tsx`
- The engine, read only: its connectors (MCP) catalogue and how the app shows it, its scheduler (`cron/`), its browser and computer-use tools, where it keeps keys
- `design/README.md`, `design/kit/`, `design/screens/`

## In scope

Three new files, and "Report" in this file:

1. `docs/engineering/stage-5-ground.md`: what the engine and Joyfillia already have for each feature of stage 5, with paths and line numbers, and what is missing. Facts only.
2. `docs/plan/stage-5-design.md`: in the shape of stage 3's design. It must hold:
   - **The screens.** A table. Each screen is either "the design system only" (name the built screen whose pattern it follows) or "needs a drawing" (describe it so exactly that it can be drawn without asking: the frame it copies, each part, each word on it).
   - What stage 5 builds, in numbered plain paragraphs; what is not in it and where that comes; what it stands on; how it is known to be done.
   - **The threat model**, one section: for each part, who could abuse it, what they gain, and what stops them. Cover: a secret reaching a model, a log, a picture or a file; a connector's tool result carrying instructions; an Agent at Low or on the plan reaching the Vault; a Loop that spends with nobody watching; an Agent's click on the Owner's screen.
   - **Choices made for the Owner.** Every choice left open, each as a line ready for the ledger: the choice, what was rejected, what it costs if wrong.
   - **Needs the Owner.** Anything that needs a secret, a sign-in, money, an outward step or a new dependency (with its licence, known vulnerabilities, install scripts). For each: how the rest is built up to that point so it only has to be switched on. Windows' protected storage must be reached without a new dependency if the standard library or what is already installed can do it; say what you found.
3. `docs/plan/stage-5-plan.md`: in the shape of stage 3's plan. Phases cut into thin slices. For each phase: what is built, the module that owns the rule, the files it will touch, its check (a command, and what is seen on the real app), its tier, the model and effort proposed, the review it needs, what it waits on (a phase of this stage or another; brief 031 must be on `main` first where it matters), and whether it can be built without the real app. End with the dependency graph: which phases start together on day one.

## Not in scope

Any code, test or config. The engine's folders. The ledger, the board, progress, known issues, what is built. The locked drawings. The data folder and any real key: never read.

## Constraints

- Nothing runs on sample data.
- How the five checks of decision 0005 are run, one by one, is part of the plan; "an Agent controls this computer" is its last phase and is off until all five pass.
- The migration of keys into protected storage must be undoable and must never print or log a key; say how it is proved without showing one.
- Name no other product beyond what the existing documents name. Never the app's earlier names.
- Plain words, short sentences.

## Skills to load

`agent-skills:spec-driven-development`, `agent-skills:planning-and-task-breakdown`, `agent-skills:security-and-hardening`

## Done when

1. The three files exist and `git diff --stat origin/main` names only them and this brief.
2. Every row marked "(5)" in `docs/product/features.md`, and stage 5's row of open work in the roadmap, is named in the design as built in a numbered paragraph, or under "What is not in stage 5" with where it comes.
3. Every phase of the plan has: owner module, files, check, tier, model, review, waits on.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the engine cannot do something the features list takes for granted
- something outside the scope must be touched

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
