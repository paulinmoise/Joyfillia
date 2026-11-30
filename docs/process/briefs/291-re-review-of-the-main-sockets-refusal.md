# 291: re-review of the main socket's refusal (275 slice 2, after review 289)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of what the app's window may ask the engine to do
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `6b572bb403` or later. Read the commits after `231ce08834` (the head review 289 blocked), less the merges of `main`
- **Approach first:** no

## Goal

Review 289 blocked slice 2: the list of what the window may send held 101 names where Joyfillia's screens were seen to send 45, and four of them copied any file, wrote an Agent's environment, let another computer run turns here, or handed the window a ticket. The builder cut the list to what was seen (46 names), gave rules to five lines that had none, put `file.attach` behind the file doors' own refusal, and built the "refused on purpose" table from the engine's own method table. Say whether 289's findings are closed, and whether a driven window can still get more from the engine than a person can through Joyfillia's screens.

## Read first

- `docs/process/briefs/289-review-of-the-main-socket-refusal.md`: its Report
- `docs/process/briefs/275-the-main-socket.md` on the branch: "After review 289" (both parts) and "Slice 3, the approach" in the Report
- `docs/decisions/ledger.md`: the three rulings of 30 November on brief 275
- The diff: `apps/desktop/electron/socket-door.ts`, `socket-relay.ts`, `socket-relay-ipc.ts`, `fs-ipc.ts` (`refuseEngineRead`), the fixture `socket-door.window-sends.json`, the tests, and what the window no longer sends (`src/plugins/hermes-bots/`, `src/plugins/joybot/slashOffer.ts`, `src/lib/desktop-slash-commands.ts`, `src/components/assistant-ui/tool/approval.tsx`)
- The engine, read only: the handler of every method on the list

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Slice 3 is not built: judge its approach only where point 6 asks.

## Constraints

Look for, by name:

1. **289's findings, one by one:** closed, partly or open, with the line that closes each.
2. **The 46 names, line by line, again.** For each: every param the engine's handler reads, and whether the rule lets through only what the window's own callers send. The builder found five lines with no rule after saying all had one (`session.create`, `session.resume`, `prompt.submit`, `profiles.create`, `config.get`): look hardest there and for a sixth. Named by the builder as takeable before the fix: a model address and key, `yolo`, `client_env`, hooks, another `source`, `unattended`, `model_override`, `clone_from`, `share_auth`, `mirror_credentials`. Is each refused now, at every depth the engine reads it, under every spelling?
3. **`file.attach`.** The path passes only through `refuseEngineRead`. The engine falls back to the part of the path before a space: is every such part judged as the engine would read it? `~`, `$HOME`, `%VAR%`, `file://`, quotes, a relative path, a UNC path, a device path, a short name, a junction, a hard link, a path the engine normalises differently from main. The builder says a swap between check and read stays open: how wide is it, and who can do it?
4. **A message's own text.** `prompt.submit` and `session.steer` carry text the engine expands: `@file:`, `@folder:`, `@git:`, `@diff`, `@url:` and whatever else `agent/context_references.py` knows. The builder showed `@file:` reaching the data folder's settings, memories and other conversations when the Session's folder is the home folder. Read the grammar whole: which forms read a file, a folder, run git or open an address, relative to what, held by what. What is the smallest rule in main that refuses a reference into a protected folder without refusing ordinary messages, and can main parse it as the engine does (quotes, spaces, line ranges, escapes)? Any other text the engine expands in these frames (slash commands inside text, attachments by name, templates)?
5. **The answer rule and the question rule** (`clarify.lock` held to a question the engine asked on this relay and has not closed; `ANSWERS_BY_KIND`, the sudo answer of a hidden pane). Can the window open, reuse or forge one?
6. **Slice 3's approach** (a list of folders the add-on writes into the data folder; main compares whole identities; fails closed): one paragraph. What is wrong or missing in it before any code: the moment between a Workspace made and the file written, who may write the file, an old file after a crash, a Bot Chat with no folder.
7. **The tests.** The engine-table test: does a name added to the engine's contracts fail it (try it)? The fixture test: does a new send on neither list fail it (try it)? Does each param rule's test fail when the rule is loosened (try eight, the five late lines among them)? Brief 282's test that the builder changed in the merge (`approval-door.test.ts`: an unlisted `event` frame became a listed `prompt.submit`): does it still prove that the observer never sees what the window sends? The engine app's own tests changed for the cut: was an assertion about safety lost? A dependency, a secret, debug code?
8. **What a person loses:** the lost turn's Discard, a queued message's edit and send-now, redirect, the connection-request answer, a failed slash command's second try, pictures from a remote engine. Is any of them the only way out of a state a person can reach in Joyfillia's own screens?

## Threat note (tier 3 only)

Wrong one way, a screen a person uses stops working with a sentence they cannot act on. Wrong the other way, one line of the list still takes a command, a path, a key or a level of the caller's choosing, and a driven window has the Owner's level again.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); 289's findings each closed, partly or open; each new finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 4 and 6; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
