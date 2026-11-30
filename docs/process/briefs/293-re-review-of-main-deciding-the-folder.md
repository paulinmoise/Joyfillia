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

Reviewer: Sonnet 5.5, high, cloud, 30 November 2026. Branch read: `origin/room/275-…-kfw2` at `beec1672d3`, then re-read at `f8bcb167e8` (with `71e7d4154a`, `5828b3d984`). No code changed. The skill `agent-skills:security-and-hardening` is not in this session's list; its checklist was applied by hand.

**Verdict (unchanged at `f8bcb167e8`): block, small fix, on the second judge (N1, N2). Pass for the rest.** Main now hands the engine the real path, and the judge on create, move and `config.get project` is sound. But the record behind the second judge can be rewritten by the window, so "a swapped copy is refused on the next message" holds only against an honest window.

**292's findings**
1. Typed path handed on: **closed** (`socket-relay.ts:540`, `sendWith`). Run: on real links an alias re-pointed after create moves nothing (`socket-relay.test.ts:598`, passes).
2. Create with no `cwd` passes: **open**, builder-named (step 3). The home folder is still one omitted key away, so step 1 is not a wall yet.
3. `complete.path`: **closed** (`socket-door.ts:290`). The engine lists `policy.cwd` (`gateway/session_complete_path.py:38`), so a swapped copy lists the target's names (N4).
4. `cwd_explicit`: **closed** (`socket-door.ts:233`). 5. Time limit: **closed** (`socket-relay.ts:96-99`). 6. Words and the fresh read on a miss: **closed** (`work-folders.ts:163`); the sentence stays the Owner's. 7. File id 0: **closed** (`work-folders.ts:157`). 9. `passive`: **closed** (`primary-boot-join.ts:42`, `main.ts:10469`; read, not run).
8. Tests: **partly**. 22 mutations, 19 caught. Survived: dropping `again`'s real-path compare and `judge`'s second stat (both redundant with the file-id compare), and removing the 64-frame cap (no test). Nothing tests N1 to N3.

**New findings, most serious first**
- **N1 (blocks, certain on the relay, engine read not run).** `socket-relay.ts:577` records a create's folder from the request, not from the reply. The engine's `session.create` with a `title` returns the existing session in its own folder (`gateway/session_controls.py:482-488`, `resolve_titled_session` takes an id or a title, ignores `cwd`). The window renames any session, then creates with that title and a Workspace as `cwd`; main re-records the session as that Workspace. Shown: probe on real links. A copy session, copy swapped for a link to a folder holding `SECRET`, next submit refused (as built); one create with `title` = the session id, the same submit reaches the engine, and the copy lists `[ 'SECRET' ]`. Fix: record a create from the reply's `info.cwd`, judged as a resume is, never replacing a record (`replace=false`), and only when it equals the folder judged.
- **N2 (blocks, certain, shown).** `awaited` is keyed by the id the window picks (`:491`, `:572`) and any reply with that id spends it, a ping too. Two creates with one id: the copy session is recorded as the Workspace. Or an id taken by a ping leaves a session unrecorded. Probe: copy session recorded as the Workspace, swapped, submit passes. Fix: the N1 fix removes the harm; also refuse a frame whose id is already in flight on that relay.
- **N3 (should fix, certain by reading).** `MOST_RECORDED` 4096 drops the oldest (`:244`); a create adds two keys, and `hidden` creates are allowed, so about 2,048 creates drop any record, and that conversation passes unchecked. Fix: raise the cap (entries are small) and count creates per relay; real close is steps 3 and 4.
- **N4 (should fix, design, read; Windows not run).** The second judge runs at message time only. A copy's path is Low-writable for the whole turn: a command at Low does `cd ..`, renames the copy, makes a junction to the home folder, and the turn's next command runs there (an `approval.respond` too, which is never re-judged). The Workspace root cannot be swapped this way (its parents are not Low-writable); only a copy can. `complete.path` and `rollback.list` read `policy.cwd` unjudged. Fix: write it as debt in the ledger, or refuse copies in step 1; only the engine can bind its folder by handle.
- **N5 (should fix, certain, builder-named).** Stop and `prompt.cancel` overtake a held `prompt.submit` (`socket-door.ts:214`). The engine finds nothing to cancel (`session_controls.py:930`), then the message runs. Needs a slow check (up to 3 s). Fix: when a stop or cancel arrives and that conversation's lane holds a submit or steer, answer the held frame with an error instead of sending it, then send the stop.
- **N6 (note).** Memory: `MOST_HELD` counts frames, not bytes: 64 frames of 8 MB, each kept three times, is over 1 GB per relay. `awaited` keys on an id of any length, 256 of them. Fix: cap the id at 128 characters in the door; a byte cap on held frames.
- **N7 (note).** Every `session.mutate` but the move is re-judged (`socket-door.ts:208`), `archive` and `rename` too. A conversation whose Workspace folder is gone cannot be archived; it reads the folder sentence. The person can still move it.

**Point 2, the real path.** Every folder-taking frame is rewritten to the judged real path at every depth the engine reads: `session.create.cwd`, `mutate` `workspace.cwd`, `config.get project.cwd`; `row_cwd` and other spellings cannot pass the allow list. A branch takes the parent's folder; a resume takes the stored one. After the hand-off the real path can be swapped only if a Low-writable parent holds it: the Workspace root, no; a copy, yes (N4). No second frame changes a folder without the judge, except by making main believe a different one (N1, N2). `config.set` takes two keys; slash commands are an allow list without a folder.

**Point 3, the record.** Keyed by the engine's `session_id` and `stored_session_id` from the reply, but valued from the window's request (N1, N2). Recorded after success only: an engine error is not recorded; a resume whose judge says no or times out stays unrecorded. A forged engine frame is not possible; a reordered or duplicated id is (N2). Frames that run without a judge: `approval.respond`, `clarify.lock`, `session.resume`, `complete.path`, `rollback.list`, `process.kill`, `file.attach` (path-judged, slice 2). "Refused on every such frame": no (N1 to N4).

**Point 4.** One lane per conversation, 3 s, fail closed: held. A frame cannot be sent twice or dropped but by a closed relay. The slice 2 ping assertion: no safety property lost; the stop is N5. **Point 5.** The window cannot start the primary through main's read (the join throws when no boot is up or in flight). The window can send `passive` itself, which only lowers what it can do. **Point 6.** `config.get project` is the only key that takes a folder; `config.set` takes none.

**Unbuilt gaps, how wide today.** A Bot Chat with no folder: every run frame unchecked, home folder. A conversation from before main restarted: unchecked until its resume is seen; resumed into a Workspace it is recorded. A resume that judges "no" or times out: unchecked for good, the same as `main`.

**Point 8, what a person loses.** `cwd_explicit: false` with a named Agent and a `cwd`: Joyfillia's Workspace flow sends `true` (`use-session-actions/index.ts:566`); the engine app's plain new chat sends `false` with an inherited `cwd` and fails the folder judge anyway. Not walked. After a restart, a message in a resumed conversation passes unless its Workspace is gone (then the folder sentence) or a check exceeds 3 s (then "still setting up", retry works).

**Re-read at `f8bcb167e8` (the sentence, and the add-on tests).** `learnt`, `record` and `awaited` are untouched, so N1 to N7 stand: I ran both probes again on this head, same result (submit reaches the engine through the swapped copy, which lists `SECRET`). The 5 electron test files: 110 passed.
- **Does the choice of sentence tell the window something?** No new fact. With the real judge and a Workspace list, I sent six folders: a missing one, an existing non-Workspace, a file, and a copy of a refused Workspace all read the general words; a listed Workspace that main refuses reads the home words; one that passes reaches the engine. The home words appear only when the real path equals a listed Workspace's real path and main's refusal throws (`work-folders.ts:191-195`); every earlier "no" (type, missing, not a folder, file id 0, not listed) is the same general sentence, so no existence oracle. The window can already list its Workspaces through the add-on and sees that refusal at creation, and "refused or not" shows in whether the create works. It does learn that an alias leads to a listed Workspace, which it could read anyway. Timing is not equalised (a listed folder runs the refusal), not a new leak.
- **N8 (note, certain).** The home words are wrong for a listed Workspace that main refuses for any other reason: on a share or a WSL path, inside a system root, or when a read in the refusal fails once (`fs-ipc.ts:156-174`, any throw is the same). The person reads "cannot be your whole home folder" about a folder that is not their home. Fix: say the home words only when the folder holds Joyfillia's own files (a flag from `refuseDataFolder`), else the general words; or give the general words a "holds" clause.
- **Add-on tests (`5828b3d984`).** The whole-drive test posts `tmp_path.anchor`: the same rule, "/" here; not weakened. The version pin 155 to 157 matches `VERSION` (157, since `c849dbed96`); not weakened. Neither ran here (add-on suite not run).

**Run.** 5 test files in `electron/` (4 changed, plus `fs-ipc-work-folder`): 109 passed, in a scratch install outside the repo. Probes ran as throwaway tests, deleted. Diff: no dependency, secret or debug code. **Not checked:** Windows (junction, `ino` on non-NTFS, case compare), the real app, the engine's duplicate-id behaviour, the screens' words.

## Verification

30 November 2026, the orchestrator: the Report read whole (both parts); its probes not repeated by me.

- **My own run the same day,** `f8bcb167e8` merged with `main`, on Windows: the step's main-process tests, 13 files, 254 passed, 10 skipped; typecheck 0. On the second app: a new Session in "Bakery site" shows its branch and runs `mkdir`; after a reload the resumed Session takes a message and runs it; 13 routes with no alert; one refusal in the log, my own probe. So the fix costs a person nothing I could see; it does not yet hold against a driven window.
- **Sent to 275's builder as send-back 2 of 2:** N1 and N2 (the record from the engine's reply, never replaced, an id in flight refused), N3 (nothing forgotten into passing), N5 (a stop drops the held message), N8 (the home-folder sentence only when true); N6 and N7 with them.
- **N4 recorded as debt** (known issues): inside one turn a command at Low can swap its own copy for a junction.
- **Step 1 is not merged.**

