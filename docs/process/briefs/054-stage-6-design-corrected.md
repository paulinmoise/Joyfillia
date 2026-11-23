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

**Applied, each checked against the code first:** F1 to F11 whole; F12 whole but one sub-claim; F13 (a) (b) (c) (d) (f). Each answered, with where it went, in "Changed after the second reading" at the foot of the design. No two findings collided; none needs anything only the Owner can give. No phase had to stop (the reading named none); phase 1 may merge only after its net-log measuring and positive control pass (F1).
**Refused, with the reason:** F12(a)'s "second door" `<home>/plugins/<name>/desktop/plugin.js`: the engine app copies it into the same `desktop-plugins` folder and it already starts off (`apps/desktop/src/contrib/runtime-loader.ts:564-568`, `:679`), so the one marked line covers both; the threat row now says so. F13(e) needs no design change: `apps/desktop/electron-builder.config.cjs:114` ships only `dist`, `assets`, `public`, `package.json`; phase 1's check now says no built file imports the fixture.
**Plan:** owner table (box, kit, `runtime-loader.ts`, shelf, door, link rows), shared files (all of F12(b)), layout (`files.json`, `.staging`, the draft family, `.door-key`), phases 1-7, 9, 11, 12 and "The order" (7 waits on 5b; ten workers, not eight). Every phase keeps owner, files, check, tier, model, review, waits on. Choices 17-24 added for the ledger; nothing new is the Owner's alone.
**Tell 047 (the box, not started), before it starts:** build the new phase 1 of the plan, not the old. In short: two partition families (`joyfillia-plugin-` and `joyfillia-draft-`); its own `will-attach-webview` that overwrites preferences, checks `src` and records a `WeakMap<Session,{id,workspace,draft}>`; `session.protocol.handle` per plugin session, never the default session's; privileges exactly `standard, secure, supportFetchAPI`; request, check and device handlers, `will-download` cancelled; `clipboard-sanitized-write` granted, nothing else; a dead proxy with `proxyBypassRules` for allowed hosts, `X-DNS-Prefetch-Control: off`, port 443 only, resolved loopback, private and link-local refused, redirects walled; serve only paths in `files.json` (layout in the plan), `/kit/` reserved for phase 3; nothing opens while `windowsSandboxFallbackActive`; door limits 30/s, 2 MB, `files.save` 25 MB; the start line hands over window, add-on caller and sandbox flag. The third marked line (`runtime-loader.ts:679`) is now in the plan's phase 1, as 047 already says; Done when's grep should name both files. The first slice gains the net log, WebRTC over TCP, prefetch/preconnect and the positive control. Not phase 1's: the door key and the kit (phase 3).
**Tell 048 (the shelf, started), now:** (1) write `files.json` (path, size, sha256) beside each installed version; (2) refuse names Windows treats specially (`nul.js`, `con`, `a.js:x`, `a.js.`, `PROGRA~1`) and any file at `kit/`; the shelf no longer copies a kit; (3) `reach.network` refuses IP addresses, `localhost`, single-label and `.local` names, ports and user names; (4) install stages first: copy to `.staging\<token>\`, check and hash there; the screens' door becomes "stage a folder → facts and a token" and "install a token"; (5) the maker is stored as its source and shown "Made in <Workspace>", not "You"; (6) "reaches nothing" = no host, account or checkout, `reach.files` does not count; starting choice Asks first for host, account or checkout; (7) an update reports changed actions and sets their choice back to the starting one. Its check grows by those cases (plan, phase 2's Check).
**Later phases** start from the corrected plan; no brief for them exists yet.
**Not run:** no code, app or tests (documents only). `git diff --stat main` names the two documents and this brief.

## Verification

(The orchestrator writes this.)