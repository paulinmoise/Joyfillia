# 298: review of a conversation you can only read, and a yes judged like a message (275 step 4 part B)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of what Joyfillia's main process lets run in a conversation's folder, and of when a yes to an Approval may leave the app
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `36d71bc2c3` or later. The diff to read is `origin/main...` that branch (part A is already on `main`)
- **Approach first:** no

## Goal

Part B, five slices. (1) Every conversation opened again is recorded with its folder, and what runs in a failing folder is refused. (2) The add-on tells the home folder (VERSION 161) and `startedInHome` says which conversations the drawing JF-32 covers. (3) Such a conversation shows a box that can only be read, in place of the message box. (4) "New Session" from it: an Agent's old chat is renamed "Earlier conversation with {name}" and a fresh chat is made in the Agent's own folder; a Workspace's Session opens the New Workspace dialog. (5) A yes to an Approval is judged like a message, from the window (`approval.respond`, and the window's answer to the engine's own approval request) and through `relay.mayRun` for main's Approval door; with no record, main asks the engine on its own connection.

Main does the refusing. The window's box is only what the person sees: say whether that holds, and whether "may this conversation run here" still has one owner.

## Read first

- `docs/process/briefs/275-the-main-socket.md` on the branch: the Report's part B sections (slices 1 to 5, the threat note)
- `docs/decisions/ledger.md` on `main`: the rulings of 30 November on what main judges and on old home-folder conversations, and the ruling of 5 December on a yes whose folder main cannot learn
- `docs/process/briefs/297-review-of-a-deleted-agent-folder-made-again.md`: its Report, so that nothing closed there is found again
- `apps/desktop/electron/socket-relay.ts`, `socket-door.ts`, `main.ts`, their tests; `apps/desktop/src/plugins/joybot/readOnly.ts`, `afresh.ts`, `chat/ReadOnlyBox*.tsx`, `shell/Sidebar.tsx`, `shell/Bar.tsx`; the `JOYBOT:` change in `apps/desktop/src/app/chat/composer/index.tsx`; `joybot-engine/addon/joybot/dashboard/plugin_api.py`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. Known and recorded, not findings: a folder is not bound to its own Agent; `cli.exec` is not judged; a yes refused from the transcript's own card shows no words (known issues); the Approval window's Allow (brief 282 slice 3) is not built yet; an earlier home-folder chat cannot be found after New Session (known issues).

## Constraints

Look for, by name:

1. **A yes that passes unjudged.** Every road a yes takes from the window to the engine: `approval.respond`; the answer to the engine's own request; any other frame that allows (`always`, `session`, a batch, a resend, a frame with no conversation named, an id in another field). Show each is judged or refused. A no always passes: show nothing can dress a yes as a no.
2. **`mayRun` and main's own question to the engine.** Who can call it; where the folder comes from (never the window); what a record made this way allows afterwards, and whether the window can use it to get a folder recorded that it could not get recorded itself; the 10 seconds; many held yeses at once (a cap, memory); a reply that arrives after the timeout; the engine answering for another conversation than asked.
3. **Slice 1's record.** A resume, a branch, a reopen after a restart, a group room, a conversation the engine lists with no folder: is each recorded or refused, and can a frame slip between the resume and its judgement?
4. **The three older tests the builder changed** (the "never waits" test; two frame tests now answering "deny" instead of "once"). Read the before and after: was anything they proved lost? Say which assertion covers a yes on those paths now.
5. **Read only is drawn, not enforced, in the window.** With the box hidden by a driven window, does main still refuse every frame that would run something in the home folder? Which frames still pass for such a conversation, and should they (reading, a no, a rename, an archive)?
6. **New Session.** The rename then the create: what is left if the app dies between them; can a title be chosen that collides on purpose ("Earlier conversation with X #9") to block it; is the new chat always made in the Agent's own folder and never in the home folder; can the press be triggered without a person (a key, a route, a slash command)?
7. **The add-on's `home`.** What it reveals, to whom; whether a wrong or missing `home` makes every conversation read only or none.
8. **The tests.** Run them. Loosen ten rules; does a test fail each time? A dependency, a secret, debug code, a weakened or skipped test?

## Threat note (tier 3 only)

Wrong one way, a person cannot write in a conversation that is in order, or cannot allow anything. Wrong the other way, a window driven by a hostile page gets a command allowed or a turn run in a folder main did not judge: the home folder, or a Workspace folder that was swapped while a card waited.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 60 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 1, 2, 4 and 5 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

**Review of `origin/main...36d71bc2c3` (Sonnet 5.5, high, cloud Linux, 5 December 2026). Verdict: block, on F1 only.** Part B is otherwise well built; F1 is a small fix. Main does the refusing; the window's box is only what a person sees (point 5). "May this conversation run here" has one owner in the relay's record, except for F1 and F2.

**Ran:** door, relay and work-folders tests 135 of 135. `tsc -p tsconfig.electron.json` 0 errors. `eslint` on five changed files clean. `src/plugins/joybot` and `src/app/chat/composer` 3,045 of 3,045. **Not run:** the add-on's tests (this machine has Python 3.11 and no pytest; `test_api.py` needs 3.12); Windows; the real app and engine. No dependency, secret, debug code, skipped or deleted test in the diff.

**Mutations: 13 tried, 12 caught, 1 survived** (F4). Caught: `approval.respond` left out of `RUNS_IN_SESSION`; the ask for a yes switched off; the answer road's yes unmarked; a resume never replacing a record; the door's record outranking the window's; "could not ask" read as no; no 10 s timer; `approval.respond` made to wait; `startedInHome` as "starts with"; 1 title try; the box for any conversation; the sidebar marking any conversation.

**F1. Blocks, certain at the relay (run), likely at the engine (read).** `socket-door.ts:400-409` (fields), `:612-626`; `socket-relay.ts:744-749`. A yes is judged by `session_id` alone, but the engine can answer by another field. `approval.respond` also carries `request_id` (`hermes.tsx:419` sends it). When `session_id` is not a live id, the engine looks the card up by `request_id` in every live session (`tui_gateway/methods_prompt.py:1332-1346` and `1519-1546`). A window names a conversation main judges as fine (its stored id, or a closed one's old id, both recorded) and the `request_id` of a card waiting in a conversation whose folder was swapped or is the home. Probe: A recorded at `/w/a`, B recorded at `/home/x`. A yes for B is refused with the folder words. `{session_id:'sA', request_id:'cardB', choice:'once'}` reaches the engine unchanged (`engine got: approval.respond id 11`). That is the threat note's case: a card allowed in a folder main did not judge. The engine's canonical road scopes a prompt to its session (`session_pending_controls.py:66-70`), so it is safe only if `/api/ws` uses that one; Joyfillia's own caller sends the other shape, so assume not. Fix: the relay learns `request_id → session_id` from the engine's `approval.pending` replies and approval events (the way it learns `openRequests`), and refuses a yes whose `request_id` or `prompt_id` is unknown or belongs to another conversation. Add the test.

**F2. Should fix, likely (needs the real engine for the second case).** `socket-relay.ts:759-768`. A frame that runs something in a conversation main keeps no record of passes unjudged: `prompt.submit`, `session.steer`, `slash.exec`, `file.attach`, `complete.path`, `branch`. The yes now asks the engine; a turn does not. Also nothing holds a conversation's frames behind its own `session.resume`: the record exists only when the reply arrives. Probe: `prompt.submit` for an id never seen, then `session.resume` of B and, at once, `prompt.submit` for B: all three reach the engine (`[[1,"prompt.submit"],[2,"session.resume"],[3,"prompt.submit"]]`). The engine's ids are stored ids (`session_controls.py:729`), so frame 3 may run in B's folder, the home, before main knows it. The builder's test keeps this on purpose (`socket-relay.test.ts:738`). It was F4 of review 297, and "Rejected: letting an unrecorded conversation's yes pass" is the ruling's own reason. Fix: hold any `runs` frame with no record through the same `asking` path (`askedRun`), and keep a lane per conversation while its resume or create is awaited.

**F3. Should fix, certain (run).** `socket-relay.ts:744-749, 820`. Each held yes opens its own connection and `session.resume` on the engine; nothing joins two asks for one conversation or caps them across windows. Probe: 70 yeses for 70 unknown conversations opened 65 connections at once, then closed the relay with 1008 "too many frames waiting on a check", and the person's whole chat connection drops. An Inbox answered in a burst or a driven window does this. Fix: one pending ask per conversation id (share the promise), a cap of about 4 own connections for the process, and the 64-frame cap counted apart from asks.

**F4. Note, certain (run).** `socket-relay.ts:392`. The survivor: the `sessionId === ''` guard in `mayRun`. Harmless (a resume of '' is an engine error) but untested; add one line to the `mayRun` test.

**F5. Note, read.** `socket-door.ts:281-283, 368`: `config.set approvals.mode smart` passes for any conversation, home included. The engine then approves low-risk commands with no card, so no yes is judged. The person's own "asks first" setting, ruled earlier, and not per conversation. Say so in the ledger or accept it.

**F6. Note, read.** `afresh.ts` tries ten titles ("…", "#2" to "#9"), then says it could not start. A driven window can rename ten chats to those titles (`rename` passes the door). The home chat then stays read only. Needs a driven window; nothing runs.

**F7. Note, read.** `mayRun` and `folderWords` have no caller in the app (`grep`: only tests); brief 282 slice 3 must call them and needs its own test that the door asks before `approval.respond`.

**Point 1, every road of a yes.**
- `approval.respond` `once`: judged by the record; with none, asked. `always`, `session`, `all` and any other field are refused by `fields` (`:400`). F1 is the one gap.
- The answer to the engine's own request: judged against the conversation that asked (`openRequests`, kept per relay). An answer carries no `params` (`isListedAnswer` allows only `jsonrpc`, `id`, `result`), so no `session_id` can ride on it. No conversation named: not sent (tested).
- A batch is refused. A resend finds its id spent. A frame with no `session_id` is refused (required).
- A no is exact: only `choice === 'deny'` is unmarked, and the rewritten text is what the engine reads (`send: JSON.stringify(read)`), so a duplicate key cannot dress a yes as a no.
- A refused yes spends its request id, so the person cannot then deny it (the card waits out its timeout). Known (the builder's point 2).

**Point 2, `mayRun` and the ask.**
- Who calls: only main's code, nobody yet (F7). The folder comes from the engine's reply on main's own connection; the window supplies only `session_id` and `profile`, which it can already send to its own resume. A record made this way allows what a resume would (turns, answers); the window can get nothing recorded that its own resume would not. Revision -1 is replaced by any real answer (mutation 5 caught).
- 10 s: tested with a shortened limit; a late reply is dropped (`done`), a late connection closed.
- Many yeses: F3.
- The engine answering for another conversation: `askedRun` records under the asked id and does not check `result.session_id`. The engine's resume echoes the id (`session_controls.py:729`), so only a wrong engine could mislead; the same trust as a turn's `info.cwd`.

**Point 4, the three older tests.** I read before and after.
- "never waits": the order of the last two frames is no longer fixed; the first three still go first. The property (nothing waits behind a held frame) is kept.
- The two "frame" tests: `once` became `deny`. Nothing about the list's rewrite or "an answer passes once" was lost (the spent id is the same for any choice; mutation 3 catches a yes unmarked).
- A yes on those paths is now asserted by the door test "an Approval's yes runs in its conversation…" and by the relay tests at `:1308` (both roads, a decoy reply, no conversation) and "a yes main cannot ask about". The answered-once rule is not asserted for a yes in particular; it does not depend on the choice.

**Point 5, read only is drawn, not enforced.** With the box hidden, main still refuses every frame that runs something in a recorded failing folder (turn, steer, slash, file, `complete.path`, rewind, compress, branch, and a yes). It does not for a conversation with no record (F2). What still passes for a home conversation: reading and resume, a no, an interrupt, `process.kill`, a rename, an archive, `config.set`, `rollback.list`. Right for all; a rename and an archive run nothing. A move to a Workspace's folder passes the judge as a folder and makes the chat usable there: by design, and it needs a person's click in the engine's own picker.

**Point 6, New Session.** Between the rename and the open, the old chat is "Earlier conversation with X" and no "Bot Chat" exists; the next open of the Agent's row makes one in the Agent's own folder (the builder's engine-store test, not rerun). The new chat is made through the create the door refuses without a folder (`no-folder`), so never in the home. A press needs the button; a driven window can click it as it can anything. F6 for the collision.

**Point 7, `home`.** It is the home path to the window that already runs on this computer; nothing logs it. A missing or wrong `home` draws no box: the message box stays, and main still refuses with words, which fails safe. Wrong the other way needs `home` to name a working folder, which `agents_place().parent.parent` cannot (it is above `Joyfillia/Agents`). A path spelt differently from the engine's (8.3 names, a junction) is not read-only on screen: not run, Windows.

**Point 8, tests.** 13 mutations, one survivor (F4). The three changed tests: point 4.

**Could not check:** Windows, the real app and engine (F1's engine road, F2's pipelined frame), the add-on's tests.

## Verification

- **5 December 2026, the orchestrator:** the Report read (taken from the reviewer's branch with `git show`, the branch not merged). Verdict block on F1. F1, F2, F3 and the untested guard (F4) sent back to brief 275's builder as part B's send-back 1. F1 not shown on the real engine by me yet: to be tried on the second app once the fix is there (a yes with another conversation's `request_id`).
