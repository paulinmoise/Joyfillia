# 053: stage 5's design and plan, corrected after the second reading

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change documents only; no code.

- **Tier:** 3. The documents decide what tier 3 work is built
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** no

## Goal

A second model read stage 5's design and plan and wrote findings in `docs/process/briefs/049-review-stage-5-design.md` under "Report". Each finding names the one edit that fixes it. Apply them, so that builders who start from these documents build the corrected thing.

The two questions. Today's problem: builders are starting from documents with known faults. The next change: each fix goes in the one place the rule is written (the design's paragraph, its threat row, the plan's phase), and nowhere is the old text left to contradict it.

## Read first

- `docs/process/briefs/049-review-stage-5-design.md`: the findings, all of them
- ``docs/plan/stage-5-design.md``, ``docs/plan/stage-5-plan.md``
- The code a finding points at, before you accept or refuse it: read it yourself
- `docs/decisions/ledger.md`, 23 November 2026, for the rulings a finding cites

## In scope

``docs/plan/stage-5-design.md``, ``docs/plan/stage-5-plan.md``; "Report" in this file.

## What to do

1. For each finding: check it against the code. If it holds, make its edit in the design and the plan. If it does not hold, change nothing and say why in the report, with the path and line.
2. A phase the reviewer says must stop: write at the top of that phase in the plan, in bold, "Not to be started until: <what>", and correct "The order" at the foot.
3. Where a finding moves a rule to a new owner module or changes the files of a phase, correct the plan's owner table and its list of shared files.
4. Where a fix is a new choice the Owner would have been asked, add it to "Choices made for the Owner" as a line ready for the ledger, and where it is his alone, to "Needs the Owner".
5. Add at the foot of the design a short section "Changed after the second reading (23 November 2026)": one line per finding, saying what changed and where, or "not changed" and why.
6. Finding 9: "Look on this computer" is built switched off, by one constant in its own module that only a reviewed commit changes after the Owner's yes (ledger, 23 November 2026). Finding 5: say plainly what an Agent on the plan can and cannot do with a connected app in stage 5, and make JF-21's sample Loop one that works by that answer.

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

**All 14 findings of 049 applied; none refused.** Each was read against the code first: 2 (`model_tools.py` 873-889, 975-985; `tools/terminal_tool_result.py` 136-147), 3 (`outside.py` 664-675; `tools/mcp_tool_schema.py` 172-183; `tools/mcp_tool_registration.py` 76-87), 4 (`mcp_tool_schema.py` 147-150), 5 (`plan_session_server.py` 3-6), 6 (`tools/mcp_tool_transport.py` 469, 554, 582), 7 (`cron/job_definition.py` 13-19; `guard.py` 611-622), 13 (`cua_backend_daemon.py` 129-131; `cua_backend.py` 205-211), 14 (`folder.py` 233-240; `mcp_oauth.py` 413-430). 8 and 13 are "likely" in 049; their fixes cost little and are kept with a measuring step. No two fixes conflicted. Each finding has a line in the design's new foot section. Only the design, the plan and this brief changed.

Choices: 3, 4, 5, 12, 14, 16, 18, 20, 21 rewritten; 24 to 29 added, ready for the ledger. Choice 8 is now "his alone", built off. Needs the Owner gains two rows: the redirect remainder (6), and "if neither store holds" (10).

The two questions. Today: builders now start from documents with each fault fixed. Next change: each rule now has one owner (`vault.py` the one result hook, `apps.py` connector kinds, `actions.py` terminal/file kinds and cards, phase 3 the seam, `browser_api.py` the browser's doors), so the next fix also goes in one place.

**What the builders already at work must be told:**
- **Phase 1:** q1 gains a stop. If Low reads both the labelled file and Credential Manager, stop and go to the Owner. q4 also measures whether one app given to two Agents needs a sign-in per Agent.
- **Phase 3:** you own the guard's seam; merge first. Connector spending moves to `apps.py`; you keep terminal/file deletes and installs and the four cards. The real-app proof on a key needs 031.
- **Phase 4 (most changed):** you name entries yourself (`joybot_mail_1`). "Reads" = read-only mark + original registry name starting with a reading verb. The switch is "Ask before it changes anything", with per-action "asks"; a tool added later starts off. Replace `_WRITING` for connector calls (`outside.py` is now in your files). Build Mail's card from the app's kind, naming to/cc/bcc. Resolve the host before every call. Offer the wrap but register no result hook (`__init__.py` out of your files). Rebase on 3's seam.
- **Phase 5, phase 14:** unchanged.
- **Phase 6:** add the job-field allow-list and refusals. A job with no row gets the default Budget. Add a test that fails if `_unattended_contexts` disappears. The card shows every field. Rebase on 3's seam.
- **Brief 052 (drawings):** JF-18 Notes row "asks before it changes anything". JF-19's switch "Ask before it changes anything", with line "Sending and deleting are changes. Paying always asks.". JF-20: the bar line, the big card line, the inner panel text and row 3's soft line. JF-21: "Check the support inbox" reads "Thinks quickly on a key". The "Found on this computer" card is drawn but hidden while switched off.
- **Phases 8 and 13:** not to be started until this brief is verified (and 4, resp. 8, merged); bold lines at their tops. Phase 8 now waits on 4. 13 drops `websockets` for a pipe; its doors are in `browser_api.py`.
- **Later phases:** 2 (Low test re-run on the Owner's computer; a key may name its host), 7 (031 wait dropped), 9 (the host field), 10a (fixed fields), 10b (entry names, switch wording), 11a and 12b ("Apps work on a key only"), 11b (built off), 15 and 16 (a sixth check).

Checks: `git diff --stat main` before this report named only the two documents. Every phase still has owner, files, check, tier, model, review and waits on (grep: 20 each, phase 17's files inline). Nothing was run; documents only.

## Verification

(The orchestrator writes this.)