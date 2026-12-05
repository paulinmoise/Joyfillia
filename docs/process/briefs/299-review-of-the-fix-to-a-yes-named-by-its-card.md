# 299: review of the fix to a yes named by its card (275 part B, send-back 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped second review of when a yes to an Approval, or a turn, may leave Joyfillia's main process
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `707ac4648c` or later. The diff to read is `36d71bc2c3..707ac4648c` (leave out the merge of `main`), in `apps/desktop/electron/socket-relay.ts`, `socket-door.ts`, `main.ts` and their tests
- **Approach first:** no

## Goal

Review 298 (its Report is in `docs/process/briefs/298-review-of-a-conversation-you-can-only-read.md` on `main`) blocked part B on F1: a yes judged by `session_id` while the engine can find the card by `request_id`. The builder's fix: before a yes goes, main asks the engine on its own connection (`session.resume`, then `approval.pending`, in the yes's profile) and lets it go only if every card it names is listed in its own conversation. Also fixed: F2 (a turn in a conversation main has no record of is asked of the engine first; a frame behind its own resume waits), F3 (one ask per conversation, at most 4 conversations asked at once, caps refused in words), F4 (a test for the empty-id guard).

Say whether F1, F2 and F3 are closed, and whether the fix opened anything.

## Read first

- Review 298's Report (above) and the builder's Report for send-back 1 in `docs/process/briefs/275-the-main-socket.md` on the branch
- The engine, read only: `tui_gateway/methods_prompt.py` around lines 1332-1346 and 1519-1546, and whatever else finds a card

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What review 298 already lists as known and recorded.

## Constraints

Look for, by name:

1. **Every field the engine reads to find a card** (`session_id`, `request_id`, `prompt_id`, `all`, no card named, `profile`, `execution_generation`, anything else you find in the engine): for each, a yes that would reach another conversation's card, or a card main did not check, tried against the relay. Types too: a number, a list, a nested object, two fields that disagree, a field written twice in the JSON text.
2. **Between main's check and the yes going out:** can the card list change (a new card in the same conversation, the card answered and another put under the same id), and what does the engine then allow?
3. **The profile.** The yes's `profile` chooses the engine. Can the window name a profile whose engine has no such conversation, or get main to resume a conversation in another profile's engine?
4. **F2's hold and F3's caps.** A frame that waits forever; a refusal that should have been a hold; the 4 conversations used up by frames that never needed asking; a person's ordinary use refused (two Agents answering at once, the Inbox answering five cards quickly).
5. **The 11 older tests the builder changed and the one whose meaning flipped.** Read before and after: was anything they proved lost?
6. **The tests.** Run them. Loosen ten rules of the fix; does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, a person cannot allow anything or cannot write. Wrong the other way, a window driven by a hostile page gets a command allowed in a conversation whose folder main did not judge.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
