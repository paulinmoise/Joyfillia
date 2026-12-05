# 302: review of the app's window no longer answering an Approval (282 slices 4 and 5)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of the change after which only Joyfillia's own Approval window can answer an Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/282-answer-an-approval-in-joyfillia-s-ow-6mi8` at `5c7e6faefa` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Before this change the app's own window could answer an Approval from six places, so a command at Low that drives that window could allow itself. Slice 4 takes `approval.respond` and the answer to the engine's `approval` request off the window's list in main (`socket-door.ts`), yes and no alike, and removes the relay's judging of a window's yes. Slice 5 replaces every answer button with the notice "Joyfillia asks you in its own window." and a button "Show the question", which calls one new door in main (`approval-window:show`) that only brings main's own Approval window forward.

Say whether any road is left from the app's window (or from anything a command at Low can drive) to a yes at the engine, and whether a person can be left with an Approval they cannot answer.

## Read first

- The builder's Report "Slices 4a, 4 and 5" in `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md` on the branch, and reviews 300 and 301 on `main`
- `apps/desktop/electron/socket-door.ts`, `socket-relay.ts`, `approval-door.ts`, `approval-window.ts`, `main.ts` and the preload; `src/store/prompts.ts`, `store/native-notifications.ts`, `components/assistant-ui/tool/approval.tsx`, `plugins/hermes-bots/group-chat-parts.tsx`, `group-turns.ts`, `plugins/joybot/` (Home, Approvals, Inbox, the notice)
- The engine, read only: every method and frame that settles an approval (`tui_gateway/`, `tools/approval.py`)

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What reviews 300 and 301 and known issues already list (history holds, `groups.approve`, `clarify.respond`, a remote engine's cards, a see-through overlay, a program at Medium).

## Constraints

Look for, by name:

1. **Every road to a yes.** List every engine method, frame, slash command, REST path and event that can settle an approval or change the approval mode (`approval.respond`, an answer to a server request, `/approve`, `/yolo`, `session.*` settings, `config.set`, a batch or nested frame, a method name with other case or spacing, a second connection the window can open itself, a direct connection past the relay, the group road `requestForBot`). For each: is it refused from the window, and by which line and test?
2. **The new door `approval-window:show`.** Who may call it (sender frame check); what an argument does; can it pick, reorder or replace a card; can a call timed with a real press make the person allow a card they did not read (the 1 s rule after focus); its rate limit.
3. **What was removed.** The relay's judging of a window's yes is gone: does main's own door still ask `mayRun` for every yes, and is any check that the removed code did now done nowhere? The tests of brief 275 that were replaced: read each before and after; was anything they proved lost?
4. **Nobody stuck.** A card on screen that main does not hold; the Approval window closed with a card waiting; two cards; the app's window minimised; the engine restarted; the door failing to read. For each: what the person sees and can do.
5. **The notification.** Can a click, an old action id or a platform default action answer anything?
6. **The hand-edited record** `socket-door.window-sends.json` and the scan test over it: is the scan still able to catch a sender that the list does not allow?
7. **The tests.** Run them. Loosen ten rules of slices 4 and 5; does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, a person cannot answer an Approval at all and the Agent's turn hangs. Wrong the other way, a command at Low that drives the app's window allows itself.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

Reviewer: Sonnet 5.5, 5 December 2026, branch `room/282-…-6mi8` at `5c7e6faefa`. Read-only; I changed only this file.

**Verdict: pass with should-fix.** I found no road from the app's window (or anything driving it at Low) to a yes at the engine, other than what the brief already lists and `smart` (note 3). Two should-fix are about a person left with a card they cannot answer.

**Ran** (Linux, Node 24, deps with `--ignore-scripts`): electron `socket-door`, `socket-relay`, `approval-door`, `approval-window`: 208 pass. UI over the changed folders (tool, hermes-bots group tests, joybot screens/ui/books/hermes/plugin, store prompts and notifications, use-desktop-integrations, gateway-event): 92 files, 1,121 pass. Not run: the full `test:ui`, the 8 remote-dial failures the Report names, the add-on's tests. 18 rules of slices 4 and 5 loosened one at a time, each restored (`git status` clean): **18 of 18 made a test fail** (list `approval.respond`; accept an approval answer; accept an error answer; the three sender checks of Show the question; both rate limits; no restore; no flash; no `mayRun`; the record; `yolo`/`approve` in `slash.exec`; `approvals.mode` off; batch; capital letters in a method; a notification with Approve; Approve on an Agent's card).

**Findings** (file:line; how shown; how sure; smallest fix)
1. **Should-fix. The Approval window is still owned by the app's main window.** `main.ts:1988` `parent = mainWindow`; the Report (case c) says "it opens with no parent". `approval-window.test.ts:426-429` pins that a given parent is kept; the test of c (`:837`) and the Xvfb run use a stand-in `open`, not this line. With the app minimised or hidden to tray, a Windows owned window goes with its owner. `bringForward` (`approval-window.ts:394`) restores only the sender (any `chatWindows` window, e.g. a session window), not `mainWindow`; the flash is on `mainWindow` (`main.ts:2010-2016`), which is hidden when in the tray. Person sees nothing; the Agent waits. Likely (read, not run; Windows behaviour of `show()` on a window whose owner is hidden is unchecked). Fix: `parent: null` at `main.ts:1988`, and a test that reads that line; or restore the dialog's parent in `bringForward`.
2. **Should-fix. A dialog page that does not load or hangs has no second road now.** `approval-window.ts:190` logs "the page did not load" and nothing else; `armedAt` stays 0 until the page calls `shown`, so Allow, Escape and the close box all say "too soon" and the close box never closes. `executeJavaScript` (`:274`, review 301 finding 6) has no timeout. Before slice 5 the card in the app was a second road; now it is "Show the question", which brings the same window. Unsure it can happen in a packaged build (a missing `dist/approval-dialog`; a hung page). Fix: one reload when `shown` is not heard within a few seconds, a timeout on `executeJavaScript`, and a test.
3. **Note. `config.set approvals.mode smart` is still on the list** (`socket-door.ts:283`, Owner's yes of 30 November, "Asks first: carefully or smartly"). A command at Low that drives the window can move manual to smart; `tools/approval.py:882-898` then lets a guardian model say yes for the engine's own pattern cards. I did not establish whether Joyfillia's guard cards go through it. Not new in 282. Unsure. `off` is refused (loosened: test fails).
4. **Note. The record is hand-edited and the scan is partly blind.** A plain `g.request('approval.respond')` in `src/` fails the scan test ("now sends approval.respond: on neither the list nor the refused table", probed). A name held in an array or built (`api/client.ts:50` `ATTACH_REQUIRED`; `:156` `` `${kind}.respond` ``, which would send an approval answer if anything called `respond` on an approval request; nothing does now) is not seen. What really holds is the relay's refusal, tested. No new recorded run. Fix: one recorded run on Windows.
5. **Note. `session.interrupt` (listed) denies every waiting card of a conversation** (`tui_gateway/methods_session_interrupt.py:65-67`): a no from the window, never a yes. Existing.
6. **Note. No test pins "Show the question, then a press within a second".** By code the focus event re-arms (`approval-window.ts:184`) so that press is refused; on a window already in focus no event comes and nothing changes. A call every second pulls the window to the front each time: annoyance, no yes.
7. **Note. Docs.** `docs/engineering/the-main-socket-methods.md` row `approval.respond` still says once/deny (the builder already named it). The sentence `ownWindow.notThere` is the Owner's to give.

**Point 1. Every road to a yes, and what refuses it.** `approval.respond`, any params: not listed (`socket-door.ts:25-27`; tests `socket-door.test.ts:99`, `socket-relay.test.ts:1196`). An answer or a refusal to the engine's `approval` request: no shapes for kind `approval` (`:443`, `:491`; relay test `:1196`). Batch, other case, spaces, other alphabets: `answerOf` and `PLAIN_METHOD` (tests; loosened). A frame with `method` and `result`: the engine reads a response only with no `method` (`tui_gateway/server_requests.py:430`), and main forwards the frame written again. `/approve`, `/yolo`: `slash.exec` takes five commands only (`:131`), and `prompt.submit` has no approval text in the engine (`methods_prompt.py:820-1300`). `config.set`: see 3. `session.*`, `session.create` fields: no `yolo`. Group road `requestForBot` and plugins' kit: same relay. A second or direct connection: the window gets a relay address, the local token is empty (`local-gateway.ts:258`); voice streams carry sound; REST: `api-door.ts` has no config or approval route, `/api/env` takes five key names. Plugin sockets (`plugin-ws-url.ts`) I did not read through; remote engines are out of scope.
**Point 2. `approval-window:show`.** Heard only from the main frame of a `chatWindows` window (`main.ts:2009`, `approval-window.ts:394`); refused from the dialog, a subframe, another sender, no frame (test `:782`; loosened). The handler and the preload pass nothing; extra arguments are ignored (test `:766`). It cannot pick, reorder or replace a card: it shows `view.current`, or reopens the window with it. A press after it: see 6; the card's words never change by this call. Limits: once a second for the same card, a new card at once, one look-again a second (all three loosened, tests fail).
**Point 3. What was removed.** The door asks `mayRun` for every `once`, after reading the card again, before `approval.respond` (`approval-door.ts:804`; loosened: test fails); a no is never judged. The relay's card checks ("names a card that waits", "names none") are done by the door's own read by `prompt_id` and fingerprint. Nothing the removed code checked is now done nowhere. The replaced tests of 275 I read before and after: each tested the window's yes, which no longer exists, or became a refusal test; none lost a property that still applies.
**Point 4 and 5.** Notification: no actions, the listener is gone, nothing else consumes `onNotificationAction`; old ids answer nothing (tests; loosened). Two cards, a closed dialog, a restart, a failed read: the window shows the next card, "Show the question" reopens it, the app says `notThere`. Findings 1 and 2 are the gaps.

**Could not check:** Windows, a real Electron app, a notification click, a real add-on card, plugin sockets, the full `test:ui`.

## Verification

- **5 December 2026, the orchestrator:** the Report read (taken with `git show`; the reviewer's branch changes only this file). Pass with should-fix: no road found from the app's window to a yes. Should-fix 1 (the Approval window's parent) and 2 (a dialog page that hangs), a test for note 6, the stale row of note 7, and a measurement of note 3 (`approvals.mode smart`) sent to brief 282's builder before the merge.
