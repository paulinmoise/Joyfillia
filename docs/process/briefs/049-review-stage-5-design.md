# 049: a second reading of stage 5's design and plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You read and you write findings; you change no design, plan or code.

- **Tier:** 3. The design it reads handles what tier 3 names
- **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, in the cloud. A different model from the one that wrote the design
- **Base:** `main`
- **Approach first:** no

## Goal

Stage 5's design and plan were written by one worker and read by the orchestrator. Builders start from them the same day. Find what is wrong with them before it is built: a wall that does not hold, a rule with two owners, a phase that cannot pass its own check, a claim about the engine that the engine's code does not bear out, two phases that will collide, a choice made for the Owner that he alone should make.

The two questions. Today's problem: a design read once by its own side. The next change: every finding names the one place in the design or plan to change, so the fix is one edit and the builders are told once.

## Read first

- `CLAUDE.md` (the security bar; the tiers), `docs/GLOSSARY.md`
- ``docs/engineering/stage-5-ground.md``, ``docs/plan/stage-5-design.md``, ``docs/plan/stage-5-plan.md``; ``docs/decisions/0005-an-agents-computer-this-one-first-then-the-cloud.md``; ``docs/process/briefs/031-agents-on-a-key-run-at-low.md``
- The engine's and the add-on's files the ground names, wherever a claim decides the design: read the code, do not trust the ground
- `docs/decisions/ledger.md` from 20 November 2026 to its end, for rulings the design must not contradict

## What to look for

- The Vault: can a program at Low, an Agent on the plan, or a connector's result reach a value, by any path the design leaves (the secret source, a command's environment, the scrubbing of output, a value split or encoded in output, the page field, an error text, the move of keys and its half-way states)?
- The rules for apps: is `a tool reads only when its app marks it read-only and its name holds no writing word` enough; can an Agent add or change a connector by a tool or route the design did not list; does the address check hold against a name that resolves differently later?
- Loops: can a run nobody watches spend, send or install by a path the guard does not see; how does the guard know a run is a Loop's?
- Joyfillia's own browser and the Mail connector: are they the smallest thing that works, and what do they open?
- Choice 8 narrows a ruling of the Owner's own (20 November 2026): say whether it must wait for him.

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