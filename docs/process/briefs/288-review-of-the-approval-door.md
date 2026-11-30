# 288: security review of the approval door in main (282, slices 0 and 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of who may answer an Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the diff `main...origin/room/282-answer-an-approval-in-joyfillia-s-ow-6mi8` (head `30773f2156` or later)
- **Approach first:** no

## Goal

Today a person answers an Agent's Approval card in the app's window, and anything that drives the window can answer it too. Brief 282 moves the answer to a small window the main process owns. Slice 1 built the part with no screen: `electron/approval-door.ts`, which learns from the engine's frames that a card may wait, looks at the session on main's own connection, keeps the cards in order, and is to be the only sender of the answer. Nothing calls its `answer` yet and nothing is refused: the window still answers as before. Say whether the door is a sound base for the slices that follow, and whether slice 1 opened anything.

## Read first

- `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md`: the Approach with its corrections, the Report (slices 0 and 1, the fix)
- The diff: `apps/desktop/electron/approval-door.ts`, `socket-relay.ts` (`observe`), `main.ts` (the door's `connect`), and `approval-door.test.ts`
- The engine's side, read only: where `approval.request`, `approval.settled`, `session.resume`, `session.detach` and `approval.respond` are handled (the door's header names the files and lines)

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. The dialog itself (slices 2 to 5) is not built.

## Constraints

Look for, by name:

1. **What the window can make main do.** The window's frames "only tell main which session to look at". Can a driven window make main watch sessions without bound, open connections without bound, call the engine in a loop, or look at a session of another profile or another engine it should not reach? The caps (`MOST_SESSIONS`, `MOST_CARDS`, `MOST_TEXT`): are they held on every path, and what happens at the cap (a real card not kept: is that a way to hide a card from the person, and what does the person see then)?
2. **The Agent found by trying each name.** When the engine answers `not_found`, main asks for the engine's Agents and tries `session.resume` with each. Can a session id exist under two profiles, so the door watches or answers the wrong one? What does a `session.resume` by main do to a session that is not the window's (does it wake it, load it, change who owns it, cost money)? Is the list of names bounded?
3. **A second viewer.** Main's `session.resume` and `session.detach` beside the window's own: any effect on the window's stream, on who may answer (the engine's "owner road"), on a session's lease, on a turn in flight? The builder measured "no harm" on a scratch engine: read the engine's code for the cases the measure did not reach (a detach while the window reconnects, the window's reload, two windows).
4. **The card main keeps is the engine's.** Every field of a card comes from main's own connection, never from a frame the window sent or could shape (the relay's `observe` sees engine-to-window frames: can the window cause the engine to echo text of its choosing in a frame that the door takes for a card?). The fingerprint covers everything that will be shown and answered: name what it leaves out.
5. **`answer`.** `once` or `deny` only, only if the card offers it, one at a time, by main's own key: can a key be guessed or reused, can two answers race, can an answer go to a card that changed (same prompt id, new text), what is sent when the engine's reply is lost, and is a failed answer ever taken as given?
6. **Main's own ticket and connection.** How the ticket is got, that it never passes a window or a log, what closes the connection, what happens when the engine restarts, and whether a lost connection leaves a card shown that no longer waits (or hides one that does).
7. **The log.** By kind and count only: no session, command, path, Agent's name or ticket in any line, on any path including errors.
8. **The tests.** Does each fail when its guard is removed (try five by hand)? What of `main.ts`'s wiring has no test? Was any existing test weakened, skipped or deleted? A dependency, a secret, debug code?

## Threat note (tier 3 only)

Wrong one way, a card never reaches the person, or the door loads the engine with calls. Wrong the other way, the later slices rest on a door a driven window can feed: a card with text of the attacker's choosing, or an answer sent for a card other than the one shown.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; a short list "slices 2 to 5 must"; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

## Verification
