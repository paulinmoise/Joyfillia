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

Reviewer: Sonnet 5.5, high, cloud, 30 November 2026. Read `origin/room/275-…-kfw2` at `10959a90fe` (commits `120772ab06`, `18c554f53f`, `9f7732ef5e`). No code changed. Skill `agent-skills:security-and-hardening` is not in this session's list; its checklist was applied by hand.

**Verdict: pass with should-fix.** N1, N2, N3 and N5 are closed against the 293 probes. One new way round the record (a request with no id) is a should-fix, not a regression.

**Closed**
- **N1 closed** (`socket-relay.ts:695-731`, `learnt`). Both 293 probes run again on real links (`socket-relay.test.ts:694`, passes). The title-create returns the swapped copy, nothing replaces the record, and the next submit is refused. Records come only from replies. A reply is read only without `method`, so an engine request or notification is never read as a reply. The engine's reply shape matches the code: create goes through `resume` (`gateway/session_controls.py:631-740`), with `session_id`, `stored_session_id`, `revision`, `info.cwd`. A move carries `revision` from the database (`hermes_state_runtime.py:551`). A replay returns the old receipt with the old revision, which does not win. Equal, missing or non-number revisions all read as "not newer", so the old record stays and never drops. An error reply records nothing.
- **N2 closed** (`:570`, `:405`, `:687`). Run: ids 1, 1.0, 1e0 collapse to one key, `-0` and `0` too, `"1"` stays apart (the engine echoes types, `tui_gateway/ws.py` `_ok`). A safe-integer id or a string of 128 characters or fewer is accepted; longer closes the relay. Only the engine's reply, or main's own refusal of that very id, frees one. The window has no frame that frees an id. An engine request with an id equal to an in-flight one frees nothing (run). A hung id holds one of 4,096 on that relay only, and a reload gives a clean relay.
- **N3 closed** (`:570`, `:136`). Nothing is removed once kept. An entry that resolves to "none" only ever removes itself. The window cannot delete (`delete` is not in `MUTATION_PAYLOADS`). A cap fill is a real but costly lock: `hidden` creates are allowed and each named-folder create adds a record, so a driven window can fill 65,536. This is read, not run, and rate is the engine's.
- **N5 closed** (`:542`, `:647`). A stop or a cancel marks only its own session's held `prompt.submit`, `session.steer` and `slash.exec`. Each such request is answered once with the error, and its id is freed. A dropped frame cannot reach the engine through `queued`, because only frames that passed the check go in. A frame already sent when the stop arrives is not recalled, so the stop follows it in order.
- **N6 caps.** Held frames (64): closes. Held bytes (16 MB): closes. Awaited (256), in flight (4,096), record cap: refuse and keep the relay. Id over 128 characters: closes. Closing loses nothing a person typed. A normal burst never reaches 64 held frames, and the window's own client never sends a long id.

**New findings, most serious first**
1. **No id means no record (should fix, certain, run).** `socket-door.ts:569` (`isShortId` accepts a missing or `null` id) and `socket-relay.ts:537` (`expect` returns on a null id). The engine runs such a request and replies with `id: null` (`gateway/session_controls.py:298`). Probe: a create of a Workspace's copy with no `id` (and one with `id: null`), the copy swapped for a link, then a submit. The submit reaches the engine, unrefused. A driven window gets an unrecorded conversation in the guarded folder, not only the home folder (step 3's known case). Smallest fix: refuse (or close) a listed request without a string or number id. The window's client always sends one. The builder did not make this worse, but N1's wall is not shut while it stands.
2. **Test gaps (note, run).** Two loosenings survive: the `'method' in message` check in `learnt` (an engine request carrying an in-flight id), and `idKey` dropping the type (`1` and `"1"`). A third test could pin each.
3. **A move through another spelling of the id (unsure, read, not run).** A move records under the reply's `session_id`, which is the id the window sent. The engine changes the policy of the lineage's target (`hermes_state_mutation_prepared.py:86-98`). If a window moves a conversation by an earlier id of its lineage, main records that id, and the id the turns use keeps its old folder. Fix: also record the target, or judge both. It needs the engine run with a reset conversation to settle.
4. **Words (note).** The in-flight, awaited and record-cap refusals reuse the list's sentence, "Not on the list of what this app may send to its engine." At 65,536 records only an app restart helps, and the person cannot know that. At the cap a create with no folder is refused too, though it records nothing (`room`, `:570`). A Bot Chat cannot start then.

**Mutations (19 loosened; each run of 111 tests).** Caught: create replaces, equal revision replaces, no id check, a reply does not free its id, no record cap, cap refuses a kept resume, `prompt.cancel` not a stop, a stop drops every lane, slash or steer not a turn, branch not inherited, dropped turn not answered, longer ids allowed, resume `named` always false, a failing folder not kept, no in-flight cap, no awaited cap. Survived: the two in finding 2.

**Run.** The four changed test files: 111 passed, in a scratch install outside the repo. The probes were throwaway tests, deleted. Diff: no dependency, secret or debug line. The 2,000-request burst test still tests its point (a burst reaches the engine whole); only the cap was raised to 4,096 and its own test added. Slice 2's ordering assertion at `socket-relay.test.ts:506` now ends in the drop, which is N5.

**Not checked:** Windows (junction, file id), the real app, the real engine's behaviour with a reset conversation (finding 3), the cap fill rate.

## Verification

30 November 2026, the orchestrator: the Report read whole; its probes not repeated by me. My own run of the same head on Windows and on the second app is in brief 275's Verification (green). Finding 1 (a listed request with no `id`), finding 2 (two untested loosenings), finding 3 (ids after a reset, to settle by reading the engine) and finding 4 (the words) went to 275's builder as one small go; the merge of steps 1 and 2 waits for it.

