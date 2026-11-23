# 055: stage 7 (and 8)'s design and plan, corrected after the second reading

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change documents only; no code.

- **Tier:** 3. The documents decide what tier 3 work is built
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** no

## Goal

A second model read stage 7 (and 8)'s design and plan and wrote findings in `docs/process/briefs/051-review-stages-7-and-8-design.md` under "Report". Each finding names the one edit that fixes it. Apply them, so that builders who start from these documents build the corrected thing.

The two questions. Today's problem: builders are starting from documents with known faults. The next change: each fix goes in the one place the rule is written (the design's paragraph, its threat row, the plan's phase), and nowhere is the old text left to contradict it.

## Read first

- `docs/process/briefs/051-review-stages-7-and-8-design.md`: the findings, all of them
- ``docs/plan/stage-7-design.md``, ``docs/plan/stage-7-plan.md``, ``docs/plan/stage-8-design.md``, ``docs/plan/stage-8-plan.md``
- The code a finding points at, before you accept or refuse it: read it yourself
- `docs/decisions/ledger.md`, 23 November 2026, for the rulings a finding cites

## In scope

``docs/plan/stage-7-design.md``, ``docs/plan/stage-7-plan.md``, ``docs/plan/stage-8-design.md``, ``docs/plan/stage-8-plan.md``; "Report" in this file.

## What to do

1. For each finding: check it against the code. If it holds, make its edit in the design and the plan. If it does not hold, change nothing and say why in the report, with the path and line.
2. A phase the reviewer says must stop: write at the top of that phase in the plan, in bold, "Not to be started until: <what>", and correct "The order" at the foot.
3. Where a finding moves a rule to a new owner module or changes the files of a phase, correct the plan's owner table and its list of shared files.
4. Where a fix is a new choice the Owner would have been asked, add it to "Choices made for the Owner" as a line ready for the ledger, and where it is his alone, to "Needs the Owner".
5. Add at the foot of the design a short section "Changed after the second reading (23 November 2026)": one line per finding, saying what changed and where, or "not changed" and why.
6. Finding 8 is the ledger's own ruling: apply it exactly. Stage 5's and stage 6's designs are being corrected at the same time (briefs 053 and 054); where stage 7 leans on the Vault or the plugin contract, name the interface, not its insides.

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

**All 17 findings applied; none refused.** Commit `90f051dc`. I checked each one against the code it cites (`app-installer.ts:121-188`, `main.ts:3492,3667,17357`, `deep-link-protocol.ts`, `before-build.mjs:123`, `scripts/msix-shared.mjs:44`, `guard.py:149-164`, `install-stamp.ts`, `install.py`, `folder.py`, `redact.py`, `tool_executor.py:1101`, `transcription_tools.py:202-277`, `gateway/run.py:2235`). Each finding is answered one line at a time at the foot of `stage-7-design.md`, "Changed after the second reading". Stage 8's design points there. No two findings conflicted, and no new Owner-only need came up.

Two edits go one line beyond what the finding wrote:
- (6) The engine loads the data folder's `.env` over its environment (`hermes_cli/env_loader.py:652-659`). So `online.py` also refuses the values it is handed when `.env` names them.
- (9) "Images that decode" uses the standard library only. Pillow is installed with the engine, but its licence is outside MIT and Apache-2.0.

The new choices are 22 to 28, each ready for the ledger. Moved to the Owner: the lifetime price offline (Needs 11), the package's Name and Publisher (Needs 6), and phone answers for spends and deletes (stage 8, Needs 8). Deleted from Needs: the cryptography yes. Stage 7's Needs list is renumbered; the plan's references are updated.

**What the builders already at work must be told:**
- **Everyone:** until the Owner says yes to the two folders, `joyfillia-online/x` is `joybot-engine/online/x` and `joyfillia-release/x` is `joybot-engine/release/x`. The phases that raise `VERSION` merge one after another. `main.ts`, `electron-builder.config.cjs`, `backend-env.ts` and `folder.py` are now shared files.
- **0, 6a, 8:** unchanged.
- **1 (contract):** add `GET /v1/credits/charges` and a request id on each turn. Add the email limits in numbers and the rule for the computer's name. A Pro code moves at most once in 7 days. The live password is sent once and kept only as a slow salted hash; five tries close the link. Every signed thing names its purpose, key id, serial and end date.
- **2b (new, day one):** `signing.py`. 3c, 13 and 14a now wait on it, not on the Owner.
- **3a:** the check now covers all four counts (Sessions and Agents through `/licence`).
- **4 (key check):** pack first, then check the packed bytes, and the caller sends exactly those. Refuse links, junctions, hard links and streams. Skip nothing; open archives; refuse unknown binary files. Add the JWT shape and plan sign-in token shapes. New tests for each.
- **7a: STOP, then restart from the corrected text.** Added: the feed rule for release builds, the descriptor's Name and Publisher check, the link scheme in `main.ts`, `deep-link-protocol.ts` and `before-build.mjs`, and a placeholder Publisher that fails a release build.
- **7e:** now a second layer, not the stop. It covers Agents outside a Workspace too. Phase 12 later adds the credits provider's entry to it.
- **15:** builds under `joybot-engine/online/site/`.
- **Not yet started:** 2 adds `backend-env.ts` and the `.env` refusal. 5 makes the report from named fields; log lines only on a press. 7d and 12 are stopped behind their "Not to be started until" lines. 9 and 12 build against the Vault's interface.
- **Stage 5 (brief 053):** stage 7 needs two Vault calls beyond the three that stage 5's plan lists: a value taken back for `online.py`, and a match call that never returns the value. Both are named in stage 7's "What it stands on".
- **Stage 8:** phase 1 gets a new `voice.py` that pins the local provider. Phase 2 hardens pairing and redacts each card. Phase 3 leaves the Vault's seam to stage 5. Phase 7 waits only on stage 7's phase 1.

**Checks:** `git diff --stat main` names only the four documents in scope, and this brief from its own commit. A script confirmed that every phase and sub-phase of both plans still has owner module, files, check, tier, model, review and waits on (the four parent headings 3, 6, 7, 14 carry them in their sub-phases). Nothing was run beyond reading; no code was changed.

**Surprising:** none.

## Verification

(The orchestrator writes this.)