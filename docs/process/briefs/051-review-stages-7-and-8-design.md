# 051: a second reading of stage 7 (and 8)'s design and plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You read and you write findings; you change no design, plan or code.

- **Tier:** 3. The design it reads handles what tier 3 names
- **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, in the cloud. A different model from the one that wrote the design
- **Base:** `main`
- **Approach first:** no

## Goal

Stage 7 (and 8)'s design and plan were written by one worker and read by the orchestrator. Builders start from them the same day. Find what is wrong with them before it is built: a wall that does not hold, a rule with two owners, a phase that cannot pass its own check, a claim about the engine that the engine's code does not bear out, two phases that will collide, a choice made for the Owner that he alone should make.

The two questions. Today's problem: a design read once by its own side. The next change: every finding names the one place in the design or plan to change, so the fix is one edit and the builders are told once.

## Read first

- `CLAUDE.md` (the security bar; the tiers), `docs/GLOSSARY.md`
- ``docs/engineering/stage-7-ground.md``, ``docs/plan/stage-7-design.md``, ``docs/plan/stage-7-plan.md``, ``docs/plan/stage-8-design.md``, ``docs/plan/stage-8-plan.md``; ``docs/product/free-and-pro.md``; ``docs/decisions/0003-a-product-for-the-public-with-its-own-online-service.md``
- The engine's and the add-on's files the ground names, wherever a claim decides the design: read the code, do not trust the ground
- `docs/decisions/ledger.md` from 20 November 2026 to its end, for rulings the design must not contradict

## What to look for

- The line between `built and proved on this computer` and `ready to switch on`: is anything on the first list that in truth needs the Owner, an account, money or an outward step; is anything on the second that could be built and proved now?
- The interface between the app and the online service: does any call carry a key, a sign-in or the Brain; can the stand-in service let sample data reach a screen; can the service's address be changed by an Agent or a setting in the data folder?
- Free and Pro held in the app: can the limits or the Pro code be got round by editing a file, the clock or the store, and does it matter?
- Updates and the installer: a forged feed, a downgrade, the release identity fixes (publisher, link scheme, feed address).
- The key check before publishing, published and live links, sync: what leaks.
- Each item under `Needs the Owner`: is it truly his, and is the order right?

Also, for every stage: a threat the threat model leaves out; a check that would pass while the wall is open; something that would run on sample data; a new dependency not named; another product's name or work; a phase whose "waits on" is wrong, so that it starts too early or needlessly late.

## In scope

"Report" in this file, and nothing else.

## Not in scope

Every other file. Running the app. The data folder.

## Done when

"Report" holds a verdict (build as written; build, with the should-fix findings sent to the builders; or stop these phases until fixed, naming them) and the findings, most serious first. Each finding: the file and line of the design or plan; what is wrong; the code that shows it (path and line) where it rests on the engine; how serious (blocks, should fix, note); how sure (certain, likely, unsure, and what would settle it); the one edit that would fix it. 60 lines at most. Commit the brief on your branch and push the branch.

## Stop and report if

- the documents named are not on your base

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this.)