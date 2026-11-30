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

**Verdict: pass with should-fix.** The door is a sound base: the card is only ever read on main's own connection, the answer is closed to `once`/`deny` by main's key, and the log is clean. Slice 1 opened no road to an "allow". Five faults must be fixed before slices 2 to 5 rest on it; 1 and 2 touch live sessions as soon as slices 0 and 1 merge. I read the engine's code, I did not run an engine. Ran: `vitest --project electron` approval-door, socket-relay (33 passed), socket-door, api-door, local-gateway.test (88 passed); `ws` stand-in only.

1. **Should fix, likely (read, not run).** `approval-door.ts:344,359`: `session.resume` has no `omit_messages: true`, so each card cycle pulls the whole transcript from the engine (`session_controls.py:704,730` honours the flag) and main `JSON.parse`s it (`heard`). The window sends it (`group-turns.ts:336`). Fix: add the flag.
2. **Should fix, likely (read, not run): a second viewer is not harmless.** The attach fires the `on_session_open` plugin hook (`session_controls.py:700-717`, `session_open.py:128`), re-asks a pending model pick (`session_deferred_pick.py:69`), cancels a pending close (`session_authority.py:378-380`), and commits a policy refresh if the card ended before the look landed (`session_policy_refresh.py:245`). While main holds the session, the window's `session.detach {end_reason}` closes nothing (`session_authority.py:422`) and main's plain detach arms no orphan reap: a conversation closed with a card waiting is never ended. No lease change (`session_authority.py:4`); streams are per transport. Builder's measure reached only the stream and the next prompt. Fix: read with `approval.pending` (`session_ancillary.py:201`: read-only, no attach, takes `profile`); attach only to answer, re-reading text and generation from `prompts` then (the Approach promised that re-read), then detach.
3. **Should fix, certain (read): a real card can be hidden from the person.** (a) At `MOST_SESSIONS`/`MOST_CARDS` (`:173,:377`) the card is dropped, never retried, and `view` has no field for it: the person sees nothing and the Agent hangs until the engine times out (fails closed, not open; an Agent can fill 64 sessions with cards, a driven window cannot cheaply). (b) A lost link with a live engine drops its cards (`:272`) and does not redial; the card returns only if a window frame names the session again. (c) No connect timeout (`:386`): a hung dial hides every card on that route. (d) A failed look is silent for ids outside `PLAIN_ID` and never retried; Agents past the 64th are never tried. Fix: a `view.unseen` count, retry with backoff on lost/cap/failed, and slice 2 shows "a question could not be shown".
4. **Should fix, certain (read): what is shown is not all of what is answered.** `text()` (`:94`) cuts at 64 KiB silently, before the fingerprint, with no flag; I found no engine cap, so "Allow once" runs the whole command. The fingerprint omits `edit` (`session_pending_controls.py:32`: an ACP editor card's file change) and `timeout_s`. Fix: a `cut` flag, keep `edit`, and no `once` for a cut card or one with `edit`.
5. **Note, unsure.** `add` (`:171`) keeps old text when the same prompt id returns: the engine makes ids per request (`session_pending_controls.py:21`), so I found no road; drop and log on mismatch. Two windows with different labels (`{p}` vs `{c,p}`) get two cards for one prompt (dedupe is per label). Session id under two profiles: ids are random, the relay's own Agent is tried first, answer and detach use the profile that was watched; collision not tested.
6. **Note, likely.** `observe` (`:411`): every `session.resume` reply contains `"prompts"`, so main parses each whole reply synchronously. Fix: scan for `"kind":"approval"` first.
7. **Tests.** Of 14 guards broken by hand, 7 were caught (fingerprint, `once`/`deny`, `choices`, settled-drop, `PLAIN_ID`, lost-drop, detach). **Seven survive:** the one-at-a-time guard (the stand-in says `already_resolved`, so the test cannot tell), `MOST_SESSIONS`, `MOST_CARDS`, the `watched` check in `heard` (`:261`), the 64 KiB cut, card dedupe, `MOST_PROFILES`. `main.ts`'s `connect` closure (route, ticket, `ensure`) has no test; only a regex counts the two `reserve` sites. `approvalDoor.close()` is never called on quit. The file is not in `joyfillia-windows.yml:82`. Nothing existing weakened (relay test +57 only); no dependency, secret, `console.*` or debug code; engine untouched.
8. **Log: nothing fails.** Every line is kind and count; an engine reason is logged only if it matches `^[a-z][a-z_]{0,39}$`; the test covers session, command, path, ticket, label. Nit: cap lines repeat per frame, so a driven window can flood the log.
9. **Ticket and window reach: nothing fails.** The ticket is minted in main (`main.ts` `connect`) and goes only into the WebSocket protocols: never a window, never a log; the link closes on `lost`. A frame names only a session id and is read by shape (`sessionNamed`), so text inside a message cannot forge a card. Per failing look the cost is at most 66 calls.

**Slices 2 to 5 must:** (1) show the unseen count and retry; (2) refuse `once` for cut or `edit` cards; (3) read and attach at the press, not stand watching; (4) treat `answer` false as "not given", even when `already_resolved` dropped the card; (5) keep remote engines answerable (no relay, so no door; slice 4 would strand them), and carry slice 0's `slash.exec`/`command.dispatch` `approve`/`yolo` closure; (6) test the caps and `connect`; add the file to the workflow (orchestrator).

**Could not check:** Windows, the real app, a real engine run (findings 1, 2, 6 are read), the hosted run (billing), typecheck and lint.

## Verification

30 November 2026, the orchestrator: the Report read. Nothing of it was run again by me; the engine findings are from the reviewer's reading of the engine's code, not from a run.

- **Sent to 282's builder (send-back 2):** main reads cards without attaching as a second viewer (first shown with a run); no transcript asked for; a card that cannot be kept is never silent, with a redial and a connect limit; what is shown is all of what is answered (no silent cut, the fingerprint covers every field of the yes); the smaller five.
- **Agrees with my walk on the second app** as far as it went: the window's stream and its next prompt were unharmed. The walk did not look at a session's closing, which is where the reviewer found the harm.
- Slices 0 and 1 are not merged until these are in and walked once more.

