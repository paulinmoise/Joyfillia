# 038: stage 7, the online service and the first public release, and stage 8: the ground, the design and the plan

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You write documents only; no code.

- **Tier:** 3. Accounts, payment, releases; documents only
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no. The design is the approach; the orchestrator reads it before anything is built

## Goal

Everything of stages 7 and 8 that needs no account, no money and no outward step can be built in parallel the day your documents land, and everything else is brought to the Owner as work that is ready to switch on: he supplies a key, a certificate or a yes, and it runs.

The two questions: today's problem is that stages 7 and 8 have no design, and most of stage 7 seems to wait on the Owner. The next change is easier when the line between "built and proved on this computer" and "waits for the Owner" is drawn once, part by part, with one interface between the app and the online service, so the service can be stood up later without changing the app.

Stage 7 is, from `docs/product/features.md` (section 10 and every row marked "(7)" or "Online"), `docs/product/free-and-pro.md` and the roadmap's open work: accounts (sign in with a code sent by email, optional); Free and Pro with payment; hosted models paid with credits; published and live links; the store; sync; a signed installer with updates; the website; the two letters; the broker for many connected apps; a check for keys and passwords before anything is published; memory in use and a report to copy when something breaks; light mode for an 8 GB laptop; an install from nothing on a second laptop; the eight proofs; 100 Agents registered with the app still usable.

Stage 8 is: a Mac version, the phone, voice, an Agent's own computer in the cloud, makers paid from the store.

## Read first

- `CLAUDE.md`, `JOYFILLIA.md`, `docs/GLOSSARY.md`, `docs/product/features.md`, `docs/product/free-and-pro.md`, `docs/product/requirements.md`, `docs/product/vision.md`
- `docs/plan/roadmap.md` (the eight proofs; the open work of stage 7); the shape to copy: `docs/engineering/stage-3-ground.md`, `docs/plan/stage-3-design.md`, `docs/plan/stage-3-plan.md`
- `docs/decisions/0003-a-product-for-the-public-with-its-own-online-service.md`, `0004`, `0005`, `0006`; the ledger, searched for "letter", "release", "installer", "Pro", "credits"
- `docs/engineering/foundations.md`, `docs/engineering/licences.md`, `docs/engineering/what-is-built.md`
- The engine's app, read only: how it is packaged and updated today (`apps/desktop/package.json`, its builder config, its update code), what it offers for the phone (messaging), for voice, and for other platforms
- `design/README.md`, `design/kit/`, `design/screens/`

## In scope

Five new files, and "Report" in this file:

1. `docs/engineering/stage-7-ground.md`: what the engine, its app and Joyfillia already have for each part of stages 7 and 8, with paths and line numbers, and what is missing. Facts only.
2. `docs/plan/stage-7-design.md`: in the shape of stage 3's design. It must hold:
   - **The screens**, as a table: "the design system only" (name the built screen it follows) or "needs a drawing" (described so exactly it can be drawn without asking).
   - **Two lists, part by part.** "Built and proved on this computer": for example the app's side of sign-in, limits of Free and Pro held in the app, the check for keys before publishing, memory in use and the report to copy, light mode, the installer built unsigned, the update feed read from a local address, the website as files, the eight proofs, 100 Agents. "Ready to switch on": what the Owner must supply (which account, which key, which certificate, which domain, what it costs roughly, his yes to which outward step), and the exact switch.
   - **The interface between the app and the online service**: every call, what it carries, what it never carries (keys, sign-ins, the Brain), and how the service is stood in for by a local one in tests without sample data reaching a screen.
   - **The threat model**: accounts and codes by email, the Pro code on two computers, payment callbacks, credits, a published page that holds a key, a live link to the Owner's computer, the update feed (a forged update), sync.
   - What is not in it; what it stands on; how it is known to be done.
   - **Choices made for the Owner**, each as a line ready for the ledger: the choice, what was rejected, what it costs if wrong. Where a vendor must be chosen (payment, email, hosting, signing), give two options with cost and licence, recommend one, and leave the choice to him.
   - **Needs the Owner**: one table of every secret, sign-in, payment, outward step and new dependency, in the order he will meet them.
3. `docs/plan/stage-7-plan.md`: in the shape of stage 3's plan. Phases cut into thin slices. For each: what is built, the module that owns the rule, the files it will touch, its check, its tier, the model and effort proposed, the review it needs, what it waits on (a phase, another stage, or the Owner), and whether it can be built without the real app. End with the dependency graph: which phases start on day one, and which wait for the Owner.
4. `docs/plan/stage-8-design.md` and 5. `docs/plan/stage-8-plan.md`: shorter, same shape. For each of the five parts: what this Windows computer can build and prove now (for example voice through what the engine already has; the phone through the engine's messaging), and what needs a Mac, a rented machine, a store with buyers, or the Owner.

## Not in scope

Any code, test or config. The engine's folders. The ledger, the board, progress, known issues, what is built. The locked drawings. The data folder: never read. No account is opened, nothing is bought, nothing is published.

## Constraints

- Nothing runs on sample data.
- The two letters are named in the roadmap; find what they are in the record and say so. Do not write or send them.
- Name no other product beyond what the existing documents name; a vendor proposed to the Owner is named only in "Choices made for the Owner" and "Needs the Owner". Never the app's earlier names.
- Plain words, short sentences.

## Skills to load

`agent-skills:spec-driven-development`, `agent-skills:planning-and-task-breakdown`, `agent-skills:security-and-hardening`

## Done when

1. The five files exist and `git diff --stat origin/main` names only them and this brief.
2. Every row of section 10 and every row marked "(7)", "Online" or "After release" in `docs/product/features.md`, and stage 7's row of open work in the roadmap, is named in a design: built on this computer, ready to switch on, or left out with where it comes.
3. Every phase of both plans has: owner module, files, check, tier, model, review, waits on.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- something outside the scope must be touched
- the record does not say what the two letters are

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
