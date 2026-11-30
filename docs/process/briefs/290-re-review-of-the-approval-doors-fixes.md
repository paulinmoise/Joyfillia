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

**Verdict: pass with should-fix.** The reader is now harmless to the engine and the answer is tightly checked. One real way remains for a card to stay hidden (1), and the redial can start an engine (2). 288's five points: **1 omit_messages closed, 2 second viewer closed, 3 hidden card partly, 4 shown = answered closed, 5 note partly.** Read the five commits and the engine; ran the electron tests (approval-door + socket-relay: 52 passed) in a throwaway worktree.

**288's points, with the closing line** (`approval-door.ts`; the commit messages number them in the other order)
1. Closed: `:674` `omit_messages: true`; test catches its removal (3 fail).
2. Closed: reads are `approval.pending` (`gateway/session_ancillary.py:201`: needs the session live or `not_found`, no attach, no write, no `snapshot`, no lease). The attach lives only in `send` (`:674`), dropped at `:702`; removing the drop fails 2 tests.
3. Partly. Closed: `unseen`, redial 1 to 32 s, connect limit (`:377`, test fails without it). **Open: finding 1.** Nit: past 64 + 1024 put-off sessions the session is only logged (`:607`), not counted in `unseen`.
4. Closed: cut flag, `edit` refused (`:685`), fingerprint takes command, description, choices, ids, profile, `edit`; left out `kind`, `execution_generation`, `timeout_s` change nothing agreed (the engine re-checks the generation and `prompt_id` is exact, `session_pending_controls.py:68`). Each of 4 tests fails when undone.
5. Partly. Dedupe across labels closed (`:254`, 3 tests fail without it). Same prompt id with new text still keeps the old card and old fingerprint (`:254` returns true): every press then says `changed`, and the person never sees the new text. Fails closed; no road found in the engine (ids are per request). Dedupe ignores `label`, so two engines with equal session and prompt ids would merge (unsure; random ids).

**New findings**
1. **Should fix, certain (run).** `:565`: a first read that fails or times out (engine busy, `no answer in time`, `error`) calls `untrack`; the poll covers only tracked sessions, and `approval.request` is one frame. The card is never shown and not counted in `unseen`. Scratch test: mute `approval.pending`, then answer; 1.5 s later, no card. The old test "read again" (`test:608`) sends a second frame by hand, which hides this. Fix: keep the session tracked after a failure that is not `not_found` (retry on the poll, with a bound; count it in `unseen`).
2. **Should fix, likely (read).** `main.ts:24`: the door's `ensure` is the window's start call (`ensureBackend` without `passive`), so a redial, or an `answer` after the engine died, starts the engine through `startHermes`. Fenced: `localBackendLifecycle.assertCanStart()` (`main.ts:11653`, after quit began) and the update wait (`waitForUpdateToFinish`, parks, not refuses). Not fenced: a stop the app made for another reason (reconnect teardown, `main.ts:3760`). Single-flight (`joinPrimaryBoot`, the pool) stops two engines. The door only needs a running engine: dial the existing descriptor, never `ensure`. `close()` runs at `will-quit` (`main.ts:16644`), after the quit teardown, so it is not what stops a redial on quit; the lifecycle fence is.
3. **Note, likely (run).** A card that timed out stays listed (`approval.pending` never calls `snapshot`; only attach, answer, active-list do), so the poll runs for as long as it is listed: 1 call per 2 s per card, cheap, bounded only by a window opening or the person pressing (press: attach, `gone`, dropped, fail closed). Scratch test: 10+ polls per second at 50 ms. A driven window cannot multiply it: one interval, one `reading` guard per session, at most 64 sessions.
4. **Note, likely (read).** `send` calls `session.resume` first. If the session ended between read and press, `authorize` mounts it again from the store (`session_authority.py:210`), fires `on_session_open`, finds no prompt (`gone`), and the drop arms the close again. No lost or double answer. Fix: `approval.pending` on the answer's own link first.
5. **Note, unsure.** Discovery is by frames only; the poll never finds a session it was not told of. A missed frame is "never looks" until the next frame, not "looks later". `observe` itself is sound: the head scan stops at `"payload"`, and a look-alike object nested in a payload did not make main look (scratch test), but no test guards it: removing the cut left all 34 passing.

**Tests (12 undone by hand):** caught: omit, poll off, edit, cut, ended-drop, no hang-up, dedupe, fingerprint, connect limit, redial cap. **Survive:** a failed read dropping a known card (`:557`, nothing tests that it stays), the pre-payload cut in `sessionNamed`. Nothing weakened, skipped or deleted; no dependency, secret, `console.*`; the log is kind and count only (cap and redial lines repeat per frame: nit). The file is still not in `joyfillia-windows.yml` (orchestrator).

**Could not check:** Windows, a real engine run (the engine claims are read, plus the builder's measures), typecheck and lint, "closed the Company" (no such event in main; the nearest is the profile-deletion gate, which `ensureBackend` does honour), the hosted run.

## Verification

30 November 2026, the orchestrator: the Report read. Nothing of it was run again by me.

- **Sent to 282's builder as one more small go** (new findings, not a repeat of a send-back): a failed first read must not hide a card for good; the door never starts an engine and stops redialling when the quit begins; a test for each of the two mutations that survived.
- **Agrees with my walk:** after I killed the second app's engine with a card waiting, an engine was running again 12 seconds later. I could not tell whose start it was; the reviewer's reading says it can be the door's.
- Slices 0 and 1 stay off `main` until these are in.

