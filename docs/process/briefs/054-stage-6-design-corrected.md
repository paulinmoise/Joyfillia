# 054: stage 6's design and plan, corrected after the second reading

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change documents only; no code.

- **Tier:** 3. The documents decide what tier 3 work is built
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** no

## Goal

A second model read stage 6's design and plan and wrote findings in `docs/process/briefs/050-review-stage-6-design.md` under "Report". Each finding names the one edit that fixes it. Apply them, so that builders who start from these documents build the corrected thing.

The two questions. Today's problem: builders are starting from documents with known faults. The next change: each fix goes in the one place the rule is written (the design's paragraph, its threat row, the plan's phase), and nowhere is the old text left to contradict it.

## Read first

- `docs/process/briefs/050-review-stage-6-design.md`: the findings, all of them
- ``docs/plan/stage-6-design.md``, ``docs/plan/stage-6-plan.md``
- The code a finding points at, before you accept or refuse it: read it yourself
- `docs/decisions/ledger.md`, 23 November 2026, for the rulings a finding cites

## In scope

``docs/plan/stage-6-design.md``, ``docs/plan/stage-6-plan.md``; "Report" in this file.

## What to do

1. For each finding: check it against the code. If it holds, make its edit in the design and the plan. If it does not hold, change nothing and say why in the report, with the path and line.
2. A phase the reviewer says must stop: write at the top of that phase in the plan, in bold, "Not to be started until: <what>", and correct "The order" at the foot.
3. Where a finding moves a rule to a new owner module or changes the files of a phase, correct the plan's owner table and its list of shared files.
4. Where a fix is a new choice the Owner would have been asked, add it to "Choices made for the Owner" as a line ready for the ledger, and where it is his alone, to "Needs the Owner".
5. Add at the foot of the design a short section "Changed after the second reading (23 November 2026)": one line per finding, saying what changed and where, or "not changed" and why.
6. F12: the ledger (23 November 2026) decided that a plugin found in the engine app's own plugins folder starts switched off, by one more marked line; give it its phase (phase 1) and say three marked lines wherever the documents say two. Two builders are already at work, on phase 1 (the box, brief 047, not started yet) and phase 2 (the shelf, brief 048, started): your report says exactly what each must be told.

## Not in scope

Any code. Every other file. The ledger, the board. Rewriting what no finding touches.

## Done when

1. Every finding of the report is answered in "Changed after the second reading".
2. `git diff --stat main` names only the documents in scope and this brief.
3. The plan's every phase still has owner module, files, check, tier, model, review, waits on.
4. Commit on your branch and push the branch.

## Stop and report if

- two findings ask for edits that cannot both be made
- a finding shows the stage cannot be built without something only the Owner can give, that the design did not already name

## Report

(The worker writes this. 30 lines at most: which findings were applied, which refused and why, what the builders already at work must be told, phase by phase.)

## Verification

(The orchestrator writes this.)