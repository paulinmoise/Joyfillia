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

**Review of `36d71bc2c3..707ac4648c` (Sonnet 5.5, high, cloud Linux, 5 December 2026). Verdict: pass with should-fix.** F1, F2, F3 and F4 are closed. The fix opened no way to a card in another conversation. Two should-fix, both about a person's ordinary use. Nothing needs the engine changed.

**Ran:** relay, door and work-folders tests 139 of 139; `tsc -p tsconfig.electron.json` 0 errors; 18 probes and 20 mutations of my own (a scratch copy of the test file, deleted; nothing of mine in the diff). Node here is 24 (repo wants 26): installed with engine-strict off.

**S1. Should fix, certain (run).** `socket-relay.ts:547`. The fifth conversation asked about at once is refused (`busy`), not held. Probe: six Inbox yeses in six conversations, engine 60 ms slow: ids 1-4 sent, 5 and 6 told "too much to do at once". A cold resume is slower, so the overlap is likelier than 60 ms. Brief point 4's "Inbox answering five cards quickly". Fix: hold the frame for a free slot (bounded by `ASK_LIMIT_MS` and the 64-frame cap), refuse only at those.

**S2. Should fix, certain (run).** `socket-relay.ts:542-545`. A yes joins an ask already in flight for its conversation, so it is judged by a card list taken before its card existed. Probe: list taken with `card-1`, `card-2` appears, yes for `card-2` at 220 ms: refused with "does not allow this from its window" (wrong words; the card is real), engine asked once. Fails closed; the person clicks again. Fix: on a card miss from a shared ask, ask once fresh; and give that refusal its own words.

**N1. Note, certain (run).** `socket-relay.ts:836`. Mutation: a turn's ask without `profile` (`judgeRun(session, undefined)`) passes all 119 tests. Agents' turns carry `profile` (`socket-door.ts:293,341,373`); asked without it the engine looks in the default profile and answers not found, so the turn is refused (read; not run on the engine). Add `profile: 'writer'` to the turn in the F2 test and assert the ask's params.

**N2. Note, certain (run).** `socket-relay.ts:873`. The wait behind a resume has no timer. Resume never answered: a yes and a turn for that conversation were neither sent nor refused after 4 s; a no passed. Ends with the relay, counts against 64. The engine owes the reply; accept, or cap it at `ASK_LIMIT_MS`.

**N3. Note, likely (read).** `socket-door.ts:630`. A yes naming only `prompt_id`: on the sidecar road `approval.respond` ignores it, `request_id` is None, and `resolve_gateway_approval` pops the OLDEST card of that conversation (`methods_prompt.py:1332-1346`, `tools/approval.py:158-167`). Same conversation, folder judged: not a way across. Fix: a `prompt_id` yes also requires `execution_generation` (the canonical road takes only that exact set, `session_controls.py:969`).

**N4. Note, unsure.** `socket-relay.ts` the record is keyed by conversation id alone. A frame naming profile P2 records that id's folder from P2. Wrong only when one stored id exists in two profiles (`session_registry.py:686-689` says it can). Older than this fix; not tried.

**N5. Note.** Survivor: the `card !== ''` filter on the engine's list (harmless; ids are `uuid4().hex`, `approval_gateway_wait.py:33`).

**Point 1, every field.** The door closes the set to `session_id`, `request_id`, `prompt_id`, `execution_generation` (integer), `profile`, `choice` (`once` or `deny`). `all` and anything else is refused. 15 probes at the relay, all as wanted: another conversation's `request_id` or `prompt_id`; two cards that disagree; a key written twice (JSON.parse takes the last, main sends the text it read, so the engine sees the same); a `\u` escape; a list, an object, a number, `''`, a trailing space, `ONCE`, `session_id` as a list. No card named: refused (nothing falls to the engine's oldest-card pop). The card must be in the list of the conversation the engine answered the resume for. `/approve` is not on `SLASH_COMMANDS`. The answer to the engine's own request is judged by the conversation that asked, as before.

**Point 2, between check and send.** A card added after the list cannot be answered: the engine resolves the named `request_id` only. A card answered meanwhile: the engine resolves 0. Two cards under one id: ids are `uuid4().hex`, so no. The record is re-judged (`again`) at every yes (`mayRun`), so a swapped folder is caught. The other way (S2) is the cost.

**Point 3, profile.** The window can name any profile string; main asks only on the relay's own engine (`label`), as the window's own resume already can. A profile without that conversation: engine error, the yes does not go. Another engine cannot be reached. Left: N4.

**Point 4 and 5.** Held frames: no forever except N2. Frames that never needed asking take no slot (a recorded turn asks nothing; tested). Older tests, before and after: "unknown passes" became "setting up" (F2, as meant); the 64-frame close test moved to `config.get` so it still proves the close, the new test the refusal; the never-waits order and the yeses' `request_id 'r'` changed with the rule. Nothing proved was lost.

**Point 6, mutations.** 20 tried; 17 caught, 3 survive: N1, N5, and one of mine that was not a real loosening. Caught: `every`→`some`, no empty-cards guard, door drops either id, ask with the named id, record skips the card ask, no wait for resume, no release on reply, no cap, asks not shared, cap closes the relay, yes profile dropped, unrecorded turn unasked, empty-id guard.

**Could not check:** the real engine and which road `/api/ws` uses for this app (both read); the hosted-room road; Windows; eslint; the add-on's tests.

## Verification

- **5 December 2026, the orchestrator:** the Report read (taken with `git show`, the branch not merged). Pass with should-fix: F1 to F4 closed. S1, S2, N1 and N2 sent to brief 275's builder as part B's send-back 2. N3 to N5 noted, no change asked.
