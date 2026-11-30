# 294: third read of main's record of a conversation's folder (275 slice 3, step 1, after review 293)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of which folder the engine may be told to work in
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `10959a90fe` or later. Read the commits after `f8bcb167e8`, less the merge of `main`
- **Approach first:** no

## Goal

Review 293 blocked step 1 on two findings: main recorded a conversation's folder from the window's request (N1), keyed by an id the window picks (N2), so a driven window could rewrite the record the second judge relies on. The builder now records only from the engine's reply, never lets a create replace a record, lets a resume or a move replace one only with a newer revision, refuses a request id already in flight, drops no record (N3: at the cap, refuse), and makes a stop drop the held message of its conversation (N5). Say whether N1, N2, N3 and N5 are closed, and nothing else was opened by the fix.

## Read first

- `docs/process/briefs/293-re-review-of-main-deciding-the-folder.md`: its Report and Verification
- `docs/process/briefs/275-the-main-socket.md` on the branch: "send-back 2 of 2" in the Report
- The diff: `apps/desktop/electron/socket-relay.ts`, `socket-door.ts`, `work-folders.ts`, and their tests
- The engine, read only: the replies of `session.create`, `session.resume`, `session.mutate`, `session.branch` (what `info.cwd`, the session id and the revision are, and when the engine answers from an old receipt)

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Steps 3 and 4 are not built; what the builder lists as open until then (a conversation main does not keep, a create with no folder, inside one turn) is known and does not block, unless this fix made one of them worse.

## Constraints

1. **N1.** Run 293's two probes again on this head (a create with the `title` of an existing session; a copy swapped for a link, then a message). Then look for a third way to make the record disagree with the engine: a reply frame the window can cause for another conversation's id; an engine notification mistaken for a reply; a reply read at the wrong depth or spelling; the revision rule (can the window make main keep an old folder after the engine moved, or take a new one the engine did not take: equal revisions, a missing revision, a revision that is not a number, a resume racing a move); a branch (the parent's record: which parent, read from whom); an error reply.
2. **N2.** An id in flight is refused and the reply frees it. Ids that compare equal to the engine but not to main, or the other way (a number and its string, `1` and `1.0`, a long number, `null`, a missing id, a batch). Can the window free an id itself, or hold 4,096 forever and lock a person out?
3. **N3.** No record dropped; at 65,536 a frame that needs a new record is refused. Can a driven window fill it to lock a person out of new conversations, how fast, and what does the person read? Is a record ever removed (a deleted conversation), and can removal be used to make a conversation "not recorded" and so pass?
4. **N5.** A stop or cancel drops the held message, steer or slash command of its conversation and the window is told. Which frames count as a stop; can a stop for one conversation drop another's; can a dropped frame still reach the engine through the second queue; is the window's request answered exactly once?
5. **The caps (N6)** fail closed and close the connection where the builder says. One line each: right size, and does closing lose a person's work?
6. **The tests.** Run them. Loosen eight rules of this fix; does a test fail each time? A dependency, a secret, debug code, a weakened or skipped test (the builder raised one cap to 4,096 because an existing test sends 2,000 requests: was that test's point kept)?

## Threat note (tier 3 only)

Wrong one way, a person's conversation stops taking messages, or new ones cannot start, with words they cannot act on. Wrong the other way, the record can still be made to disagree with the engine and the second judge guards the wrong folder.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); N1, N2, N3 and N5 each closed, partly or open with the line; each new finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
