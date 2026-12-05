# 302: review of the app's window no longer answering an Approval (282 slices 4 and 5)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of the change after which only Joyfillia's own Approval window can answer an Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/282-answer-an-approval-in-joyfillia-s-ow-6mi8` at `5c7e6faefa` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Before this change the app's own window could answer an Approval from six places, so a command at Low that drives that window could allow itself. Slice 4 takes `approval.respond` and the answer to the engine's `approval` request off the window's list in main (`socket-door.ts`), yes and no alike, and removes the relay's judging of a window's yes. Slice 5 replaces every answer button with the notice "Joyfillia asks you in its own window." and a button "Show the question", which calls one new door in main (`approval-window:show`) that only brings main's own Approval window forward.

Say whether any road is left from the app's window (or from anything a command at Low can drive) to a yes at the engine, and whether a person can be left with an Approval they cannot answer.

## Read first

- The builder's Report "Slices 4a, 4 and 5" in `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md` on the branch, and reviews 300 and 301 on `main`
- `apps/desktop/electron/socket-door.ts`, `socket-relay.ts`, `approval-door.ts`, `approval-window.ts`, `main.ts` and the preload; `src/store/prompts.ts`, `store/native-notifications.ts`, `components/assistant-ui/tool/approval.tsx`, `plugins/hermes-bots/group-chat-parts.tsx`, `group-turns.ts`, `plugins/joybot/` (Home, Approvals, Inbox, the notice)
- The engine, read only: every method and frame that settles an approval (`tui_gateway/`, `tools/approval.py`)

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What reviews 300 and 301 and known issues already list (history holds, `groups.approve`, `clarify.respond`, a remote engine's cards, a see-through overlay, a program at Medium).

## Constraints

Look for, by name:

1. **Every road to a yes.** List every engine method, frame, slash command, REST path and event that can settle an approval or change the approval mode (`approval.respond`, an answer to a server request, `/approve`, `/yolo`, `session.*` settings, `config.set`, a batch or nested frame, a method name with other case or spacing, a second connection the window can open itself, a direct connection past the relay, the group road `requestForBot`). For each: is it refused from the window, and by which line and test?
2. **The new door `approval-window:show`.** Who may call it (sender frame check); what an argument does; can it pick, reorder or replace a card; can a call timed with a real press make the person allow a card they did not read (the 1 s rule after focus); its rate limit.
3. **What was removed.** The relay's judging of a window's yes is gone: does main's own door still ask `mayRun` for every yes, and is any check that the removed code did now done nowhere? The tests of brief 275 that were replaced: read each before and after; was anything they proved lost?
4. **Nobody stuck.** A card on screen that main does not hold; the Approval window closed with a card waiting; two cards; the app's window minimised; the engine restarted; the door failing to read. For each: what the person sees and can do.
5. **The notification.** Can a click, an old action id or a platform default action answer anything?
6. **The hand-edited record** `socket-door.window-sends.json` and the scan test over it: is the scan still able to catch a sender that the list does not allow?
7. **The tests.** Run them. Loosen ten rules of slices 4 and 5; does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, a person cannot answer an Approval at all and the Agent's turn hangs. Wrong the other way, a command at Low that drives the app's window allows itself.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

(The reviewer writes this.)

## Verification

(The orchestrator writes this.)
