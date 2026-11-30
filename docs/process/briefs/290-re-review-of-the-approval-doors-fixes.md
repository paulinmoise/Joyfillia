# 290: re-review of the approval door's fixes (282, after review 288)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of who may answer an Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** five commits on `origin/room/282-answer-an-approval-in-joyfillia-s-ow-6mi8`: `9cb00f003f`, `b6121feca4`, `a359d3b041`, `c3fa761981`, `7f35b8bbc5` (head `914140b69c` or later). Read them as the diff `30773f2156..914140b69c` less the brief
- **Approach first:** no

## Goal

Review 288 passed the door with five should-fix points. The fixes changed how the door works: main no longer watches a session as a second viewer; it reads the waiting cards with `approval.pending`, again every 2 seconds while cards wait and at once when the window sees `approval.settled`; it attaches only to send an answer, on a connection of that answer's own, which it then drops. Say whether each of 288's five points is closed, and whether the new way opened anything. Nothing calls the door's `answer` yet; the window still answers as before.

## Read first

- `docs/process/briefs/288-review-of-the-approval-door.md`: its Report
- `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md` on the branch: "After review 288" in the Report, and the Approach's corrections
- The five commits: `apps/desktop/electron/approval-door.ts`, `approval-door.test.ts`, `main.ts`, `socket-relay.ts`
- The engine, read only: `approval.pending`, `session.resume` with `omit_messages`, the owner road for `approval.respond`, what a dropped connection does to a session it attached to

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. What review 288 already covered and the fixes did not touch.

## Constraints

Look for, by name:

1. **288's five points, one by one:** closed, partly, or open, with the line that closes each.
2. **The poll.** Every 2 seconds while cards wait: what it costs the engine (does `approval.pending` load a session, touch a lease, write anything, wake anything), whether it can run without end (a card the engine lists for ever, a timed-out card the engine still lists), whether a driven window can start or multiply it, and what bounds it.
3. **The attach to answer.** A connection of the answer's own: what the engine does on attach (the hook, the settings re-read, a pending close held off) and on the drop (does the session end as the builder measured; can a drop at the wrong moment lose the answer, send it twice, or leave the session open for ever). Between "main read the card" and "main sent the answer", what can change (the card's text, a new card with the same prompt id, the session ended), and is every such change a refusal to send?
4. **Which card ended.** A card leaves when a later read no longer lists it. Can a read that fails, times out or comes back short (the engine busy, a cap) make main drop a card that still waits, so the person never sees it? Can a card answered elsewhere stay shown?
5. **The redial.** After a lost engine main redials at 1, 2, 4, 8, 16 and 32 s, through the same call the window's start uses, which can start the engine. Can main's redial start an engine the app meant to stay stopped (on quit, during an update, when the person closed the Company), or race the window's own start so two engines come up? What stops the redial on quit?
6. **`observe` reads only a frame's first 4 KiB,** in the engine's key order. Can a frame carry what the door needs past that point, or be shaped by the window's own requests so the door misses a session with a card? A miss must be only "main looks later" (the poll), never "main never looks": is that true?
7. **The fingerprint and the limits:** every field of the yes is covered; a text past 64 KiB or a card with an `edit` can be denied but never allowed. Any field of the engine's card that changes what is agreed to and is still outside?
8. **The tests:** does each new test fail when its fix is undone (try six)? Was anything from before weakened, skipped or deleted? A dependency, a secret, debug code? The log: still by kind and count only.

## Threat note (tier 3 only)

Wrong one way, the door hides a waiting card or keeps the engine busy for ever. Wrong the other way, an answer goes to a card other than the one read, or main brings an engine up that was meant to be down.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 30 lines at most: a verdict (pass, pass with should-fix, or block); 288's five points each closed, partly or open; each new finding with file and line, how it is shown, how sure, and the smallest fix; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the commits are not what this brief describes

## Report

## Verification
