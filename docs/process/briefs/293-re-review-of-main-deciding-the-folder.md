# 293: re-review of main deciding the folder a conversation works in (275 slice 3, step 1, after review 292)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of which folder the engine may be told to work in
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `beec1672d3` or later. Read the commits `f6be78818d`, `8d4ffa7cc6`, `fce3f3088e` (send-back 1) on top of what review 292 read
- **Approach first:** no

## Goal

Review 292 blocked step 1 as a wall: main judged the real folder but handed the engine the path as typed, so an alias re-pointed after the check moved a conversation to the home folder. The builder now sends the engine the real path main judged, records each conversation's folder when it is created, moved, branched or resumed, and judges it again before anything runs in it; and closed 292's smaller points. Say whether 292's findings are closed, and whether a driven window, with an Agent's commands at Low inside a Workspace helping it, can still make the engine work in a folder a person could not have chosen through Joyfillia's screens.

## Read first

- `docs/process/briefs/292-review-of-main-deciding-the-folder.md`: its Report and Verification
- `docs/process/briefs/275-the-main-socket.md` on the branch: "Slice 3, step 1, send-back 1" in the Report
- `docs/decisions/ledger.md`, 30 November 2026: the rulings on brief 275's slice 3
- The diff: `apps/desktop/electron/work-folders.ts`, `socket-door.ts`, `socket-relay.ts`, `primary-boot-join.ts`, `main.ts`, `fs-ipc.ts`, and their tests
- The engine, read only: the handlers of every method the door now marks as "runs in a conversation", and of `session.create`, `session.mutate`, `session.resume`, `session.branch`, `config.get`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Steps 3 and 4 are not built, and the builder names what stays open until then: messages pass unchecked in a conversation main never recorded (a Bot Chat with no folder, a conversation from before main restarted, a resume whose folder fails the check). Say how wide each of those is today, in one line each; they do not block step 1 unless step 1 made one of them worse than `main`.

## Constraints

Look for, by name:

1. **292's findings, one by one:** closed, partly or open, with the line that closes each.
2. **The real path handed on.** In every frame that names a folder, is the string the engine receives the one main judged, at every depth and spelling the engine reads? Can the window send a second frame that changes the conversation's folder without passing the judge (`session.mutate` with another key, `session.branch`, `session.resume` of another id, `config.set`, a slash command inside a message)? After the hand-off, can the real path itself be swapped (a parent turned into a junction by a command at Low: which parents can Low write)?
3. **The record and the second judge.** What is recorded (path, identity), keyed by what (a session id the window chooses? the engine's answer?), and when. Can the window make main record a folder for a conversation that the engine runs elsewhere: an id reused, a create that failed in the engine but was recorded, two creates racing, an answer frame forged or reordered? Which frames are "runs in a conversation": read the door's list against the engine's handlers and name any that runs a turn, a command or a file read without being judged. The builder says a conversation's copy swapped for a junction is refused on the next message: is it, on every such frame?
4. **The queues and the time limit.** One queue per conversation, three seconds, fail closed. Stops, cancels and Approval answers overtake. Can a frame be sent twice, dropped silently, or pass because the check timed out? Can a stop overtaking a held message leave the engine running what the person stopped? Can a window fill memory with held frames or queues (a cap per relay, per conversation)? The builder changed one assertion of slice 2's test (a ping no longer waits behind a file being checked): was a safety property lost?
5. **`passive`.** `ensureBackend` passes it down. Does any path the window can reach still start the primary engine through main's read? Does anything that should start the engine no longer do so (the builder names sidebar tagging, the install-id read, the window's passive reads)?
6. **`config.get` `project`.** Judged and given the real path. Any other `config.get` or `config.set` key the engine resolves against a folder the window names?
7. **The tests.** Run them. Does each new rule's test fail when the rule is loosened (try ten, the hand-off and the second judge among them)? The Windows table of typed paths: read it for a spelling it misses. A dependency, a secret, debug code, a weakened or skipped test?
8. **What a person loses.** A normal start that sends `cwd_explicit: false` with a named Agent is now refused: does any Joyfillia screen send it? A conversation resumed after the app restarts: can the person still send a message in it today (before steps 3 and 4), and what do they read if not?

## Threat note (tier 3 only)

Wrong one way, an ordinary conversation stops taking messages after a restart or a slow disk and the person reads a sentence they cannot act on. Wrong the other way, the record can be made to disagree with the engine, and a driven window runs turns in the home folder while main believes it is a Workspace.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); 292's findings each closed, partly or open; each new finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 2 and 3 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
