# 282: an Approval is answered in Joyfillia's own window

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: Approval, the press that lets an Agent act outside its limits
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Read, write "Approach" below, push this file on your own branch, and stop. No code before it is approved

## Goal

Today the Owner answers an Agent's Approval card inside the app's window, and the window sends the answer to the engine. A command at Low that drives the window can send the same answer, so an Agent can answer its own card (brief 275, known issues, brief 252). The Owner approved the fix on 30 November 2026 (ledger): the answer is given in a small window that the app's main process draws and owns, as drawn in `design/screens/JF-31-answer-an-approval.png`, and only the main process sends it.

The two questions. Today: a card's "yes" can only come from a press in a window the app's own window cannot reach. Next change: easier, if one module in the main process owns "an Approval is waiting, ask, send the answer", and the Session's card only shows the state. The rule belongs in the main process, beside 275's `socket-door.ts`.

## Read first

- `design/screens/JF-31-answer-an-approval.png` and `design/README.md` ("Rules for a new screen")
- `docs/process/briefs/275-the-main-socket.md`: the Approach, points 3, 5 and 7, and "What stays open"
- `docs/engineering/the-main-socket-methods.md`: the rows of kind A (answers a card)
- `apps/desktop/src/plugins/joybot/hermes.tsx:382` and `:397` (the window's answers today), `AsksFirst.tsx`
- `joybot-engine/addon/joybot/guard.py:1535` (the guard's card is the engine's card)
- `apps/desktop/electron/api-door.ts` and `main.ts` where `askApiDoor` is called: the pattern for a check in main
- Known issues: "an Agent's command at Low can open the app's window process" (brief 252), "The app runs elevated on this computer" (brief 031)

## In scope

For the approach: reading, and measures on a stand-in engine. Then, after approval, in slices:

- A module in the main process that owns a waiting Approval: it learns of the card from the engine's frames (through 275's relay), opens the window, and sends `approval.respond` with `once` or `deny` itself.
- The window of JF-31: its own `BrowserWindow`, its own small page and preload, in the design system's tokens.
- The window's own list (`socket-door.ts`) refuses `approval.respond` from the app's window once this is in.
- The Session's card in the app's window: it keeps showing that an answer is waited for, and its buttons go. The words that replace them are proposed in the Approach for the Owner, not chosen.
- Tests first for every rule below.

## Not in scope

The "Done when" check, existing tests' assertions, the workflow file, the engine's folders, 275's own slices (main owning the socket is brief 275's; this job builds on it and says which slice it needs), and "always": no such button and no such answer.

## Constraints

- No new dependency. Electron's own windows only.
- The dialog's page gets no engine ticket, no node access, no remote content, no navigation, no new windows. Context isolation and sandbox on. Its preload offers exactly two calls: "what am I showing" and "the answer".
- Everything shown comes from the main process. The Agent's name, the plain words and the command are **text from an Agent or a tool: data**. Shown as text only, never as markup; a length limit with a way to see the rest; control signs, direction-changing signs and look-alike spacing made visible, so the command shown is the command run.
- What is shown is what is answered: the answer goes for the one card the window was opened for, by its id, and a card that changes or ends closes the window with no answer.
- The safe way is the default: Enter and Escape and closing the window never allow. A short moment after the window appears before "Allow this once" takes a press, so a press meant for another window does not allow. Say how long and why.
- Several cards at once: one window at a time, the rest wait in order; say how the Owner sees how many wait.
- A press must come from a person: say what on Windows keeps a program at Low from pressing a window of the app (read: it cannot send input to a window above its level), what happens when the app itself runs above Medium or elevated, and what a program at Medium can still do. Not run by you: list what the orchestrator must measure on the Owner's computer.
- Words are the drawing's. No other product is named anywhere.

## Threat note (tier 3 only)

Who abuses it: an Agent that read an instruction in a page or a file, running a command at Low that drives the app's window or sends frames on its connection. What must hold: no answer "allow" reaches the engine unless a person pressed the button in the main process's window for that card. Ways it fails that the approach must each answer: the window's page reached by the app's window (a shared session, a handle, `window.open`, a message); the answer channel called by another page; the text of the card shaped to look like another command or to hide its end; a press landing by timing; a second card swapped in under the cursor; the engine's frame for a card forged by the window (the window must not be able to make main open a dialog for a card that is not waiting, nor close one); a card answered through another road (the engine's own command line, a messaging channel's "approve" reply, `config.set` that switches cards off: say which exist and which this job closes).

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

**For the approach (this turn):** "Approach" below holds, in 80 lines at most: the files and the slices in order, each with its test and its check on the second app; which of 275's slices each needs; an answer to every line of the Threat note and of "Constraints"; the proposed words for the Session's card; what stays open after it; what the orchestrator measures on Windows. Pushed on your branch, nothing else changed.

**For the build (after approval):** written by the orchestrator into this section before the build starts.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Tier 3, turn-based. Read on 30 November 2026 on `main` (`7486e261b0`) and 275's branch (`616691a0ae`). Every claim is "read"; nothing was run (no engine started, to spare the Cloud Credits); slice 0 runs what needs running.

**Where the rule lives.** One module in main, `electron/approval-door.ts`: it knows which cards wait, keeps them in order, shows one, and is the only sender of `approval.respond`. Its window is `electron/approval-window.ts`. The dialog's page is `electron/approval-dialog/` (`index.html`, `dialog.ts`, `dialog.css` with `tokens.css` imported) with its own preload `electron/approval-preload.ts`. `visible-text.ts` is a pure module that both sides use. The app's window keeps only the state. Today: yes, the window can no longer send a "yes". Next change: easier. A new card kind (groups, history holds) is one more source for the same door.

**Slices,** each test first, then the check on the second app (its own data folder).
- **0. Measure, no product code.** On the engine's server with scratch folders, as 275 did. Find the frames of one card: `approval.request` (event), the `approval` server request (`tui_gateway/server.py:704`), `approval.cancelled`, `approval.responded`, `request.cancel` (`server_requests.py:177`). Find whether `approval.respond` sent on a second connection, made by main, settles a card of the window's session (owner road `gateway/session_controls.py:968` with `prompt_id` and `execution_generation`; legacy `methods_prompt.py:1332` with `request_id`). Find whether `slash.exec` or `command.dispatch` with `/approve`, `/yolo` or `/deny` answers a card or switches cards off. The results go in the Report. If a second connection cannot answer, main answers on the relay with its own frame ids and keeps those replies from the window (the approach changes: I stop and report).
- **1. The door, no window.** `approval-door.ts` reads the engine's frames only (a read-only tap on `socket-relay.ts`'s engine-to-window `message`). It confirms each card with its own `approval.pending` and answers on its own connection. Tests (stand-in engine): a card from the engine is queued; the same card sent by the window is ignored; cards stay in order; an end or a change drops the card; the answer carries main's id for the card, never one from a page. Needs 275 slice 1. Second app: start it, raise a card, and read `[approval-door]` in the log (by kind and count, never the command).
- **2. The window of JF-31.** Tests: the window's options (below); the page fills with `textContent` only (a card whose text is markup shows as text); the visible signs; the length limit. Second app: a card shows the dialog as drawn; "Don't allow" denies; Escape and closing deny.
- **3. The press rule.** Tests with fake input events: an allow before 1 s; a press with no input main saw; a press outside Allow's place; a press for a card that changed; a press from another sender. Each sends nothing. Second app: (1) raise a card; (2) click Allow at once (nothing happens), then after a second (it allows); (3) raise two cards (one shows, the count says one more).
- **4. The window refused.** `socket-door.ts` drops its `approval.respond` line and its `SOCKET_DOOR_PARAMS` rule. Tests: from the window, `approval.respond` and an answer frame to an `approval` server request never reach the stand-in engine; main's own answer does. Needs 275 slice 2 (refusal in `fromWindow`); without it this slice waits. Second app: from the window's console, `approval.respond` `once` is refused and the card still waits.
- **5. The window's cards show the state.** The buttons go from the conversation's card (`components/assistant-ui/tool/approval.tsx`, with a `JOYBOT:` comment), the Approvals rows (`books/useAnswers.ts`, for engine cards) and a notification's actions (`store/native-notifications.ts:414`). `answerApproval` in `hermes.tsx:380` becomes "show". Its only bridge call, `showApproval(cardKey)`, makes main bring the dialog forward, and only for a card the engine lists as waiting. Tests: no window code sends `approval.respond`. Second app: each place shows the state and "Show the question".

**The constraints.**
- No new dependency: Electron's own `BrowserWindow`, `ipcMain`, `session`.
- The dialog: `sandbox`, `contextIsolation`, no `nodeIntegration`, no `webviewTag`. Its own in-memory partition `approval-dialog`, with every permission refused. `will-navigate` and `will-redirect` are stopped and `setWindowOpenHandler` denies all. A content policy of `default-src 'none'` with its own script and style only. No ticket and no address reach the page. No devtools in a packaged app. A fixed size, not resizable, with the app's window as parent and not modal (the Owner can still look at the Session).
- The preload exposes exactly two calls, `shown()` and `answer(choice)`. `choice` is `'once'` or `'deny'`; anything else is dropped. Main takes them only when the sender is this dialog's `webContents`, from its main frame, at its own `file:` address.
- Shown text (the Agent's name, the plain words, the command) is data, built by main from the engine's card and `profiles.list`. It is shown with `textContent` only. Control signs (C0, C1), direction signs (U+200E/F, U+061C, U+202A-202E, U+2066-2069), zero-width signs (U+200B-200D, U+2060, U+FEFF) and look-alike spaces (U+00A0, U+2000-200A, U+202F, U+205F, U+3000) are each shown as a boxed `U+XXXX`. A tab shows as `⇥` and a new line as `↵`. The text is set left to right and in monospace. After 2,000 signs it is cut, with "Show the whole command" (inside the dialog, scrolled). Its end is the box's edge, so nothing hides past it.
- What is shown is what is answered. Each showing gets a token from main. Before it sends, main reads `approval.pending` again: the card must still wait with the same text (a hash). If it changed or ended, the window closes and no answer is sent.
- The safe way is the default. Focus starts on the text, not on a button. Enter does nothing. Escape, the close box and "Don't allow" send `deny`. Allow takes a press only 1 s after the window is shown and focused. The 1 s starts again on every focus, every card and every change of text. Why 1 s: a click or a key aimed at the composer as the window appears lands inside that second. It is long enough for a double click, and short enough not to slow a person who reads first.
- Several cards: one window. The rest wait in the order they came. Below the badge: "2 more are waiting". When one is answered, the next shows, with its own 1 s.
- A press from a person: main accepts `once` only if it saw, through `webContents` `input-event` (the browser side, fed by the computer's own input), a left mouse down and up inside Allow's place, both after the 1 s. Allow's place comes from main's fixed layout constants, never from the page. Without that, "once" from the page is dropped and logged.

**Corrections from the orchestrator (30 November 2026), each carried into its slice.**
- *Slice 3, allow without a mouse:* the door's rule is "an input main saw", not "a mouse press". A key main sees on the dialog's `webContents` (`before-input-event`, the browser side) counts under the same 1 s, token and hash check. Never Enter or Space alone. Proposed: Alt+A, shown on the button. Nothing of it is built before the Owner's yes. A program at Low cannot send keys to a Medium window, any more than clicks (measure 2 covers keys too).
- *Slice 2, Escape and the close box take the 1 s too:* inside the first second nothing is answered, "no" included, and the window stays.
- *Slice 3, a cut command is not allowed unseen:* when the text passes the limit, Allow is taken only after "Show the whole command" was opened in this showing. Main keeps that with the token.

**Windows and who can press** (read; not run here). A program at Low cannot send input to a window of a higher level: no `SendInput` into it, no posted mouse messages, no hooks, and no UI Automation to it without `uiAccess`. So it cannot press the dialog of an app at Medium. With the app elevated (High), programs at Medium cannot press it either. A program at Medium (any ordinary program of the Owner's, and an Agent's command when Low is off) can press a Medium app's dialog. The press rule does not stop it. A screen reader's "activate" may come as an accessibility action rather than input, and then it is not taken.

**The threat note, line by line.**
- *The dialog's page reached by the app's window:* not a shared session (its own partition), not a handle (main makes the window; both windows deny `window.open`), not a message (the preload listens to no `postMessage`; IPC goes only to main).
- *The answer channel called by another page:* the sender is checked. A false call still needs a press main saw.
- *Text shaped to hide its end or look like another command:* the visible signs, left to right, the length limit, one box.
- *A press by timing:* the 1 s rule, started again on focus.
- *A second card under the cursor:* one card per showing, the 1 s again, and the answer bound by main's token.
- *A forged frame:* main learns only from the engine's direction and checks with its own `approval.pending`. The window has no call that opens a card that is not waiting, and none that closes one.
- *Other roads.* `approval.respond` and server-request answers from the window: closed by slice 4. `config.set` `yolo` and `approvals.mode off`: refused by 275's list. `session.interrupt`: denies all, which is safe. The engine's command line: `cli.exec` is held to one command by 275. The engine settles a card only inside its own process (`tools/approval.py:144`, read). Messaging channels' `/approve` (`gateway/slash_commands.py:1210`) and the API server's run route (`api_server_runs.py:1400`) answer their own sessions for their own allowed senders: not closed here. `slash.exec` `/approve`: run in slice 0.

**Proposed words for the Owner** (none chosen): on the Session's card, "Joyfillia asks you in its own window." and a button "Show the question". In the dialog: "2 more are waiting", "Show the whole command", and, for the engine's own command cards, "{Agent} asks to run a command".

**What stays open after slice 5.**
- The dialog's own page process is reachable from Low, like every page process (brief 252). Code put there can show other text or swap the labels of the two buttons. It cannot send "once" without a person's real press in Allow's place. The wall is 252's.
- A program at Low may draw a click-through window over the dialog. To measure.
- With Low off, or from any program at Medium, the dialog can be pressed.
- "Asks smartly" lets a model approve the engine's own command cards, never the guard's (`tools/approval.py:1154`, no `smart` there, read). The window may still set it.
- The window still answers a history hold (`booksApi.answerHold`, a route through `api-door.ts`), `groups.approve`, `clarify.respond`, `connection.respond` and `prompt.resolve_unknown`.
- The development run's open debugging port.

**The orchestrator measures on the Owner's computer** (not run by me):
1. From the add-on's Low launcher: open the dialog's page process (expected: yes) and main (expected: no).
2. From Low, while a card waits: `SendInput` clicks, posted mouse messages to the dialog, UI Automation Invoke on Allow, and bringing the dialog to the front. Expected for each: the card still waits.
3. The same from a Medium program, with the app at Medium (expected: it presses), then elevated (expected: it does not).
4. A click-through topmost window from Low over the dialog: does it draw above, and does the click pass through?
5. Allow pressed within 1 s does nothing. Enter or Space typed in the composer as a card appears answers nothing.
6. The screen reader of the computer: can it press Allow?

## Report

**Slices 0 and 1, 30 November 2026, Opus 5.5, code commit `7c2f4f9f98`** (built on 275's `616691a0ae`, `main` merged).

**Slice 0, run** on the engine's own server: scratch data folder, add-on installed by `install.py`, a stand-in model on the loopback, and two connections, each with a ticket minted as main mints one.
1. **Main's own connection can answer, once it watches the session.** Without that it got `permission_denied`: the engine takes an answer only from a viewer (`gateway/session_authority.py:1067`). After `session.resume` it got `{"status":"resolved"}` and the command ran. The approach stands: main subscribes, and `session.detach`es when no card is left.
2. **One kind of frame, listed by both:** the engine's card and the guard's card are both the event `approval.request` (`prompt_id`, `execution_generation`, `command`, `description`, `choices`). The guard's `command` is `<terminal> (plugin approval rule)`; its `description` is the guard's card (headline, the command, `Request N`). `approval.pending` and `session.resume` (`prompts`) list both.
3. **`approval.settled`** goes to every viewer whenever a waiting card ends, whatever answered it (`gateway/session_pending_controls.py:63`, `:85`; `/approve`: `gateway/session_commands.py:516`). The door closes the card on it. When main answered, the window's own subscription heard `approval.settled` through the relay, so its card clears.
4. The owner road takes exactly `session_id`, `execution_generation`, `prompt_id`, `choice`; `request_id` is refused. With `server_requests: true`, no `approval` server request came (events only).
5. **Found, serious: `slash.exec` `/approve` from the window answered the card, and the folder was deleted.** `slash.exec` `/yolo` turned on "all commands auto-approved" for the session; `command.dispatch` `yolo` flipped it back. Both methods are on 275's list (`socket-door.ts`). Refusing `approval.respond` (slice 4) does not close this road. The list's `slash.exec` and `command.dispatch` lines must refuse `approve`, `yolo` and their like (`deny` is safe). That is 275's file, outside this go: I did not touch it.
6. **Not measured** (needs Windows): what a screen reader's "activate" arrives as; keys from Low.

**Slice 1, built.** `electron/approval-door.ts`: main learns which session may hold a card only from the engine's frames to the window. It looks at that session on its own connection and reads the card there, so the window can name a session but never write a card. It keeps cards in order, drops them on `approval.settled` or when its connection is lost, and `answer(key, fingerprint, choice)` sends only `once` or `deny`, only a choice the card offers, one at a time. `socket-relay.ts`: a label per relay and a read-only `observe` of engine text frames (`engineDial` shared). `main.ts` wiring: its own connection's ticket is minted in main by `localGatewayDial` for the relay's engine and profile, and goes only into its own dial. Nothing calls `answer` yet and nothing is refused: the window answers as before.
- Tests: `approval-door.test.ts` 12 (with the real relay: main answers, the window hears it settle; the log never holds a command, path, session, prompt, ticket or label) and `socket-relay.test.ts` +2. I wrote the door's tests before its code but did not run them until the code existed. Then I broke two of its rules on purpose: 2 tests failed, so the tests catch it.
- `vitest --project electron electron/approval-door electron/socket-relay electron/socket-door electron/api-door electron/local-gateway.test`: 5 files, 118 passed. Typecheck exit 0 (with `NODE_OPTIONS=--max-old-space-size=5500`: the first project ran out of heap at the default). Lint exit 0, 0 errors, no warning in my files. The engine check printed nothing.
- **The real door on the scratch engine:** the engine's card (`rm -rf` outside) was answered `once` by main's connection. The folder was deleted, `always` was refused, and the window heard `approval.settled`. The guard's card ("sending outside") was answered `deny`.
- Hosted run 46326845167 (head `7c2f4f9f98`): Types pass. App tests fail 8 names, all 8 also failing on `main`'s run 46313216451: the 4 git names on the list, and 4 of the folder guard's (`plugin-files` 2, `-hardening` 1, `-ipc` 1). `socket-relay` (18) and `socket-door` (21) pass there. The add-on's job did not run (no add-on change).

**Debt and notes.** (1) The workflow lists test files by name and does not run `electron/approval-door`; adding it is a `.github` change, for you. (2) Remote engines have no relay, so the door does not see their cards. (3) `approvalDoor.close()` is not called on quit (the process ends its sockets). (4) The pre-commit hook needs `just`. Here it came from the test setup's tool folder; I did not skip it.
- Today's problem: not yet; slice 1 alone leaves the window able to answer. Next change: easier. Slices 2 and 3 call `view`, `onChange` and `answer`; slice 4 removes one list line, plus the `slash.exec` lines from finding 5.

**Send-back 1, 30 November 2026, commit `f366caffdd`.** *Cause, run on the scratch engine with a second Agent `frank`:* the window's relay is the first Agent's connection and reaches `frank`'s session by adding `profile: "frank"` to each call (`gateway/session_controls.py:313-327`). The card's frame names no profile. Main's `session.resume` without it got `not_found`. With `profile` (or a ticket for `frank`'s home) it found the card. The session id was the same in both (`session_id` = `stored_session_id`). A second viewer's `session.resume` and `session.detach` did not disturb the window: it got every event, and its next prompt ran. *Fix:* on `not_found`, main asks the engine for its Agents (`profiles.list`) and tries `session.resume` with each. The profile comes from the engine, never the window, and is named in the answer and the detach. Log lines now give the reason by kind: the engine's reason (`not_found`, `permission_denied`), or `no answer in time`, `not connected`, `connection lost`. Never a session, a command, an Agent's name or a ticket. *Tests first:* 3 new (a named Agent's card found, answered and left; no profile holds it, so `could not look at a session: not_found`; no answer in time, then a second look works). All 3 failed before the fix, the second with exactly your line. *Checks:* the five files 121 passed; typecheck exit 0; lint exit 0 (no warning in my files); the engine check printed nothing. The real door on the scratch engine, `frank`, the engine's `rm -rf` card: answered `once` by main, the folder gone, the window heard `approval.settled`; and with the window answering instead, main logged the end. **The hosted run (46329808027) did not start: GitHub refused the job for billing ("recent account payments have failed or your spending limit needs to be increased"). Not run.**
*Your walk* (as before: `frank`, his Workspace, Asks first, `rm -rf` of a folder). Expect, in `desktop.log`, when the card comes: `[approval-door] watching a session (1 watched)`, then `[approval-door] a card waits (1 waiting)`. When you press Run in the window: `[approval-door] a card ended (0 waiting)`, then `[approval-door] stopped watching a session (0 watched)`. If the conversation ends while the card waits, the same two lines. If the engine stops: `[approval-door] lost the engine` (with `: its cards are no longer shown (0 waiting)` if a card waited). A failure reads `[approval-door] could not look at a session: <reason>`.

**After review 288, 30 November 2026.** Commits: point 2 `9cb00f003f`, 1 `b6121feca4`, 4 `a359d3b041`, 3 `c3fa761981`, 5 `7f35b8bbc5`. Each point's tests came first and failed without its fix (1: 9 of 21; 2: 1; 3: 5; 4: 3; 5: 4). One more test in 4 (a changed time limit is still allowed) passes both ways: it guards against a fingerprint that takes in too much. The Approach's slice 1 stands. Slice 0's "main subscribes, then detaches" is replaced.
1. **The claim, then the fix, in the same run.** Scratch engine, orphan grace 3 s, a plugin counting `on_session_open`. In each case the window left first, then (no card): old door (watch, then detach): the session was **not** ended, 1 open; `approval.pending` only: ended, 0; attach, then drop: ended, 1. **Now** main only reads (`approval.pending`). It attaches only to send an answer, on a connection of that answer's own, which it then drops (never `session.detach`). Real door, real engine, with a card waiting and the window gone: reading only, the session was not ended, 0 opens, the same as with no door at all (the engine keeps a session whose card waits). After a `deny`: ended by `ws_orphan_reap`, 1 open. **What the attach costs:** one `on_session_open` (the add-on registers none), one re-read of the Agent's settings, and a pending close is held off until the drop arms it again. A close with an `end_reason` (CLI) would not be armed again; the window never sends one. **How main learns a card ended:** it reads again every 2 s while cards wait, and at once on the window's `approval.settled`. That covers sessions no window has open. *Surprising:* `approval.pending` still lists a card that timed out until the engine next tidies up (a resume, an answer, the window's state poll). Pressing it then finds it gone: nothing is sent and it is dropped.
2. Every `session.resume` of main's carries `omit_messages: true`, and a test checks every one.
3. **Slice 2 will show:** "N more may be waiting" when `view.unseen` > 0 (cards past 256, sessions put off past 64; a put-off session is read when one frees). "Joyfillia lost the engine and is trying again", with no Allow, while `view.reconnecting` is true: it redials after 1, 2, 4, 8, 16 and 32 s, then gives up. A connection that has not opened after 15 s is closed and counts as a failure.
4. **The card's fields** (`gateway/session_pending_controls.py:18-37`): `command` and `description` are shown, and in the fingerprint whole, even past 64 KiB. A card longer than that is marked `cut`: allow refused, deny taken. `choices`, `prompt_id`, the session and its Agent: in the fingerprint. `edit`: in the fingerprint for an allow. It is what allow would write and is never shown (`approval.pending` does not carry it), so allow is refused when it is found at the press; deny stays. Not part of the yes: `kind` (only `approval` is read), `execution_generation` (which turn; the engine checks it on the answer), `timeout_s` (when the engine stops waiting).
5. One card per session and prompt across labels. `observe` reads only a frame's first 4 KiB, in the engine's key order (checked against real frames): an event's `type` and `session_id` come before its `payload`. A reply whose result starts with `session_id` triggers a read, because its `prompts` come after the transcript. `approvalConnector` is tested with the stand-in engine and a minted ticket. `approvalDoor.close()` is in `will-quit`.
- **Checks:** the five files, 140 passed; typecheck exit 0; lint exit 0 (0 errors; none of the 426 warnings is in my files); the engine check printed nothing. Hosted run: not tried (billing).
- **On the second app, `desktop.log`** (each case was run on the scratch engine with the real door; the window answered in the first case, and main's `deny` answered in the two-card case, logging `answered deny` in place of `a card ended`). *A card of the first Agent:* `[approval-door] a card waits (1 waiting)`; Run in the window: `a card ended (0 waiting)`. *Two at once:* `a card waits (1 waiting)`, `(2 waiting)`; then `a card ended (1 waiting)`, `(0 waiting)`. *Engine stopped:* `lost the engine: its cards are no longer shown (0 waiting)`, `could not reach the engine: <kind>` up to 6 times, `gave up on the engine (1 sessions not read)` after about 74 s. In the app a redial goes through `ensure`, which can start the engine again: then `the engine is back`, and the card returns if it still waits. *Reload while a card waits:* no line; the card stays and the reloaded window hears it settle.
- Today's problem: the second viewer is gone, and no card is silent. Next change: easier. Slices 2 and 3 read `view.unseen`, `reconnecting`, `cut` and `canAllow`, and `answer` already refuses what they must not allow.

**After re-review 290, 30 November 2026.** Commits `fee88a5c46` (1), `267edd754b` (1, note 5), `cc0ef69315` (2). Each new test failed without its fix, except one: the test that `engineReady` cuts a redial's wait short was written after its code (in the sweep commit), so I never saw it fail. The two mutations the reviewer found surviving now fail a test each (both checked by applying the mutation).
1. A session main was told of stays tracked after a failed read. It is read again after 1, 2, 4… 32 s, counted in `unseen` meanwhile, then `gave up on a session: <reason>`. A card already shown stays shown while reads fail. *Note 5:* yes, a card main was never told of can exist: one raised before the window connected, or in a session no window has open. Main now lists each Agent's live sessions (`session.active_list`, read-only) every time its reader connects and whenever the window's start finds the engine, and reads the ones marked waiting. On the scratch engine it found two cards (the first Agent's and Frank's) with no card frame at all.
2. The door never starts an engine. `approvalConnector` has no start function: it dials only what the window's own start found (`approvalEngineFound`, at the window's two dials), and forgets it when a ticket cannot be minted. `approvalDoor.close()` now runs on `localBackendLifecycle.signal`'s abort, the fence the window's start obeys, before the quit's teardown. After that it reads, redials and answers nothing.
- **The engine killed with a card waiting** (what to expect): `lost the engine: its cards are no longer shown (0 waiting)`, then `could not reach the engine: no engine running` (the door asked no one to start one). Any start that follows is the window's: its own start lines come first, then `[approval-door] the engine is back` if the door was still in its wait. After the door has given up, the sweep finds the card again without that line.
- *Not fixed, as you said:* a card that timed out but is still listed keeps the 2 s poll going. It stops when the engine next tidies up (the window's resume or state poll, or a press, which finds the card gone). The answer's `session.resume` can mount a session that ended between the read and the press: that is for slice 3.
- **Checks:** the five files, 148 passed; typecheck exit 0; lint exit 0 (none of the warnings is in my files); the engine check printed nothing.
- Today's problem: yes, no card is lost to a failed read, and the door starts no engine. Next change: easier. The engine's start has one owner (the window's), and the door is told of it at one place.

**Slice 2, 30 November 2026** (after the Owner's answers 1 to 3; `main` merged). Commits:
- `70d2c73cb5`: the `the engine is back` fix;
- `c48f3c20e5`: the words, the visible signs, and the Agent's name in one place;
- `ac3b832893` and `35762dd9ef`: the window.

**What it does.** When a card waits, main opens its own window over the app's (`approval-window.ts`). Its page (`approval-dialog/`) asks main what to show and fills itself as text only.
- "Don't allow", Escape and the close box answer `deny`, never in the first second after the window shows and has the focus.
- Enter and Space do nothing.
- An allow from the page is not taken (slice 3).
- The next card reloads the page with a new token; when no card is left, the window closes.

**Tests:**
- `approval-window.test.ts` (9): opens one window with words and a token; nothing in the first second; after it, button, Escape and close box each deny; Enter and Space do nothing, allow not taken; only the own page, frame, address and token is heard; the next card reloads, and no card closes; the options; the guards; main.ts's wiring.
- `approval-dialog/dialog.test.ts` (6): text only; boxed signs; cut with "Show the whole command"; buttons with the token and focus on the text; Allow off with the Owner's sentence 5; nothing to press.
- `approval-words.test.ts` (5) and `visible-text.test.ts` (4).
- `agentName.test.ts` (2), and the door's `agentOf` (1).
- `approval-dialog-build.test.mjs` (2). Written together with its code, not first.
- The fix's test failed first: "the window's start finding the engine again cuts a redial's wait short" now checks the line.

**Checks:** the ten electron files, 240 passed; `--project ui src/plugins/joybot`, 2275 passed (`agents.ts` now uses the shared name rule); typecheck exit 0; lint exit 0 (none of the warnings is in my files); the engine check printed nothing.

**Run end to end on Linux** (real Electron 44 under Xvfb, the real bundle from `bundle-electron-main.mjs`, the real door, the engine on a scratch data folder):
- The engine's `rm -rf` card was read, shown, and "Don't allow" clicked.
- The engine took `deny`, the stand-in window heard `approval.settled`, the dialog closed, and the folder stayed.
- In the page: no `require`, no `process`, only `shown` and `answer`.

**Choices I made, for you to check:**
1. A guard card's title is "{Agent} asks to {headline}" when the headline starts with one of the guard's verbs (Delete, Run, Install, Sign, Add, Pay, Change, Stop, Send, Publish); otherwise the headline as written ("Email to …").
2. The line under the title is the drawing's tail: "{Agent} is waiting. Nothing happens until you choose."
3. The command shown is only the guard's last "It runs:" line, so a file named like one cannot pass for it.
4. A card cut past 64 KiB, or holding an `edit`, shows the Owner's sentence 5 and Allow is off.
5. The window has the system's frame (its close box). The drawing's blurred backdrop cannot be drawn by a separate window.

**Gaps against JF-31:**
- "Who is asking" has the name and its initial, not the mascot, and no "Working in {Workspace}, on {conversation}" line: main does not know those yet.
- The badge, buttons and footer note are the drawing's.

**Not run on Linux:**
- Windows: the look, the frame, the parent window staying behind, the focus rule with a real close box and a real Escape. Only Escape was sent by the test tool; the close box is covered by the unit test only.
- The installed app and the second app, a screen reader, input from Low.

**Today's problem:** a person answers "no" in a window no Agent can drive; the window's own cards still answer until slices 4 and 5. **Next change:** easier. Slice 3 adds the press rule in one module (`approval-window.ts`, the `once` branch and `before-input-event`); the words and the page do not change.

**Slice 2, send-back 1, 4 December 2026, commits `e8a0209377` and `8e70b6a05a`.**

*1. The tests' address (`e8a0209377`).* `approval-window.test.ts` now builds its page address with `pathToFileURL(path.join(os.tmpdir(), 'approval-dialog', 'index.html'))`: a drive letter on Windows, a root on Linux. The code and its check (`ownPage`, `fileURLToPath` at `approval-window.ts:116`) are unchanged. 9 passed on Linux. Not run on Windows.

*2. The command's words (`8e70b6a05a`).* Under "The command, as Frank wrote it" the window now shows only what the Agent typed. "Show the whole command" opens the launcher's whole line, under "The whole command, as it runs".
- **Who owns "what the Agent typed":** `joybot-engine/addon/joybot/low.py` `rewrite` (line 147), the one place the launcher line is made. It writes a header, each typed line as a comment, then the typed command coded in URL-safe base64 (`JOYFILLIA_COMMAND_B64`). The launcher decodes that and runs exactly it (`_command_from_code`, line 769).
- **Main reads it in one place:** `electron/launcher-line.ts` `typedCommand`. The text shown is the decoded command, not the comment. It is given only when the comment lines are exactly what `rewrite` writes for that decoded command (Python's line splitting, rebuilt). Otherwise main shows the whole line, as before.
- **Why the short text cannot differ from what runs:** it is the text the launcher runs. A line of this shape is only made by `rewrite`: the guard refuses any typed command containing "joyfillia_command", with Low on or off (`guard.py` `_launcher_held`, line 1245, called at 1165 and in the fallback at 2235). When the engine hides a secret in the comment it shows, the two copies differ, so nothing short is shown and the hidden secret is not revealed.
- **Tests first:** `electron/launcher-line.test.ts` (5):
  - the header is the one the add-on writes, word for word (it reads `low.py`);
  - a launcher line gives back exactly the command the launcher runs;
  - a command that is not a launcher line has no typed command of its own;
  - when the comment lines and the coded command differ, the coded one runs, so nothing short is shown;
  - a coded command that is not exactly what the add-on writes is not read.
  The launcher lines in these tests were made by the real `rewrite`, with Windows paths that have spaces. The words got one new test ("a command that runs through the launcher: …") plus a line on the engine card test. The page got one new test ("a launcher line: the Agent's typed command first; …"). All three failed before the code.
- **On the real page (Electron 44 under Xvfb, the real bundle, preload and guards; a stand-in door holding a real `rewrite` line):** before the press, "The command, as Frank wrote it" / `rm -rf relay-check-s4`. After "Show the whole command", "The whole command, as it runs" / the whole line. Pictures are in this sandbox only: `/tmp/dlgh3/out/typed-1.png` and `typed-2.png`.
- **For the Owner:** "The whole command, as it runs" is new wording. A label was needed because the whole line under "as Frank wrote it" was the fault. It needs his yes, or his words.

*Checks, 4 December, Linux:*
- electron, 11 files (approval-door, approval-window, approval-dialog, approval-words, launcher-line, visible-text, approval-dialog-build, socket-relay, socket-door, api-door, local-gateway): 242 passed;
- `--project ui src/plugins/joybot`: 2,275 passed;
- typecheck: exit 0;
- eslint on the 7 changed files: 0 problems. The full `pnpm run lint`: 0 errors, 427 warnings, none in these files;
- the engine check printed nothing.

*Not run on Linux:* the Windows test run, and a real card at Low on Windows (Low runs only there, so no engine card here carried a launcher line).

*3. Slice 3, the approach for the folder judge (no code now).* The window's yes goes out on main's own connection (`approval-door.ts` `send`), so nothing judges the conversation's folder on the way. Per the ruling of 30 November ("a yes is judged like a turn; a no always passes"), in slice 3:
- main hands the door the same folder judge the relay gets (`work-folders.ts`, whole, through `relayWorkFolders` on 275's branch);
- before it sends `once`, the door asks that judge about the card's conversation (its session and Agent, from the door's own record, never from the window);
- when the judge refuses, the door does not send the yes, and the window shows the folder sentence;
- `deny` never asks the judge.
Tests first: a yes for a conversation whose folder fails is refused with the sentence; the same yes passes when the folder passes; a no passes either way. The order is fixed by 275: slice 3 waits for `relayWorkFolders` on `main`.

*4. The two JF-31 gaps (no code).* Neither may come from a window: an Agent at Low can drive the app's window and its relay, so whatever the window says is data. Main must read both from the engine or the add-on, on its own connection.
- **The mascot.**
  - Where it lives: the Agent's `ui_meta.joybot.mascot` in `profiles.list`, which main already calls for the name (`agentOf`). The default when none is saved is `mascotFor(id)` in `agents.ts`; the reading is `faceOf`.
  - Moving those two pure functions next to `agentName.ts` would let main name the mascot the same way the screens do.
  - The drawing is the cost. The mascots are React drawings (`src/plugins/joybot/ui/mascots/art.tsx`), and the window's page has no React and a strict CSP. Main would need each drawing as a static file in `dist/approval-dialog/`, made at build time from `art.tsx`. Or the page gets a small renderer for that art data.
  - Rough size: one build step and one name lookup. Main sends only a name from a fixed list, never the drawing's data.
- **"Working in {Workspace}, on {conversation}".**
  - The conversation's title: `session.active_list` gives `title` for each live session (`tui_gateway/session_registry.py:657`). The door already calls it per Agent on its sweep, so it can keep the title with the card. Cheap.
  - The Workspace: the Agent's Workspace is in the Brain's register. The screens read it through the add-on's `/api/plugins/joybot/summary` and `placeInWorkspaces` (first Workspace the Agent is a Member of; the Chief of Staff is in none). Main has no such call today. It would need its own request to that route on the engine's address, with main's own credential, plus a test that the window cannot change it.
  - Rough size: a new door into the add-on from main, so Tier 3 again. I would do the title first, and the Workspace after slice 3.

*Strategic questions.*
- **Today's problem:** solved. The Owner reads what the Agent typed, and the whole line is one press away. The Windows test failure is gone.
- **Next change:** easier. "What the Agent typed" has one reader in main, pinned to its one writer in the add-on by a test. If `rewrite` changes its header or its coding, that test fails first, and the window falls back to the whole line rather than a wrong short one.

**Slice 3, approach, 5 December 2026. No code yet.** Built on `main` at `fb22906855` (slice 2 merged).

*1. Allow this once, and Alt+A. One owner: `approval-window.ts`.*
- **The press rule stays where it is.** The window's `deny(how)` becomes `press(choice, how)`, with the same rule for both answers:
  - nothing is answered until a full second after the page has the card and the window has the focus;
  - blur resets the second;
  - one answer per showing.
- **What sends a yes:**
  - **Alt+A**, read by main in the window's `before-input-event`: a key-down with Alt and the letter A, no Ctrl, Meta or Shift, and not a held-down repeat. Main stops the key there, so the page never sees it.
  - **The Allow button.** It still arrives as `answer('once', token)` from the page, checked as today (own page, own frame, own address, this showing's token).
  - Enter and Space still answer nothing.
- **The window checks the card first.** A yes is not sent when the card shows "Joyfillia does not allow this from its window." (`canAllow` false); the door refuses it too.
- **The log** gains `the window answered allow (button|Alt+A)`, by kind only.
- **A small fix to slice 2's rule.** When the door could not send an answer, the window starts a fresh second. Today it stays unarmed until the next focus, so every later press says "too soon".
- **Tests first** (fake window and clock, as in slice 2):
  - Alt+A after the second sends `once`;
  - Alt+A in the first second, after a blur, as a repeat, with Ctrl, or on a card that may not be allowed sends nothing;
  - Allow from the page sends `once` after the second;
  - a second press in the same showing sends nothing;
  - the page never receives Alt+A.

*2. The folder judged before a yes. One owner: `approval-door.ts` `send`.*
- **Where the check sits.** For `once` only: after the card is read again on main's own connection and its fingerprint checked, and before `approval.respond`, the door runs `await deps.mayRun(card.sessionId, result.info?.cwd)`.
  - The folder is the one the engine gave main on main's own connection, never one from a window.
  - On "yes" the door sends. On "setting-up" or "no", or if the call throws, it sends nothing and `send` returns `folder`, with the judgement.
  - `deny` never calls the judge.
- **What the window shows when a yes is refused.**
  - The door keeps the sentence on the card: a new field `refused`, from `deps.folderWords(judgement)`. It then calls `changed()`.
  - The window opens a fresh showing: a new token and a new second. The sentence appears where "Joyfillia does not allow this from its window." appears today (`cannotAllow`).
  - **"no":** Allow goes off for that card. "Don't allow" still works.
  - **"setting-up":** the sentence "Joyfillia is still setting up. Try again in a moment." shows, and Allow stays on for a later try.
  - Both sentences are the ones the relay shows, from the one `folderWords`, so the window and the relay always say the same thing.
- **The log** gains `an allow was refused: the folder` (or `still setting up`). It never names a path.
- **Building before 275 part B is on `main`.**
  - `mayRun` and `folderWords` are required parts of what the door is given (the `Judgement` type is already on `main` in `work-folders.ts`).
  - My tests give the door stand-ins for both: a yes passes; "no" and "setting-up" send nothing and show their sentence; a judge that throws sends nothing; a no is never judged; the folder the judge gets is the engine's `info.cwd` from main's connection.
  - The `main.ts` wiring (`mayRun: (id, cwd) => socketRelay.mayRun(id, cwd)`, plus `folderWords`) lands when part B merges: a one-line change, plus a test that reads `main.ts`.
  - If slice 3 must merge first, `main.ts` gives the door a judge that always answers "setting-up". Then no yes leaves the window until the real judge is wired: closed, never open.
  - `approvalDoor` is created before `socketRelay` in `main.ts`, so the wiring calls the relay through a function that runs only when a yes is pressed.

*3. The Chief of Staff's name. One owner: `src/plugins/joybot/agentName.ts`.*
- **Cause.** The screens rename the Chief of Staff in `asChiefOfStaff` (`agents.ts:311`). Main's `agentOf` uses only `agentName`, so it shows "Default".
- **Fix: one rule, one source of words.**
  - `agentName.ts` gets `CHIEF_OF_STAFF_ID` (moved from `agents.ts`, which re-exports it) and `shownName(id, row, chiefOfStaff)`.
  - `shownName` gives the Chief of Staff the given label when its name is still its id, or its id written as a name. Otherwise it gives `agentName`. When the list cannot be read, it gives the id written as a name, except for the Chief of Staff.
  - `asChiefOfStaff` takes its name from `shownName`.
  - The door's `agentOf` uses it with the label from `i18n/en/shell.ts` `roster.chiefOfStaff.name`: "Stella", the one place the word is written. That file has no imports, so main can read it as `agentName.ts` is read.
- **Tests first:**
  - `agentName.test.ts`: the Chief of Staff with no name is "Stella", with a name the Owner gave keeps it, and with the list unreadable is "Stella"; Frank stays "Frank";
  - `approval-door.test.ts`: the `default` card names "Stella";
  - the existing `asChiefOfStaff` tests unchanged and passing.

*4. Kept:* "The whole command, as it runs".

*Order of thin slices, each pushed and reported:* 3a the name; 3b Allow and Alt+A, with the door's stand-in judge; 3c the judge's wiring, once 275 part B is on `main`. Each gets the fast loop. 3b gets a run in Electron under Xvfb, with the real page and Alt+A sent as real input.

*Threat note: who can make the window say yes.*
- **Who can.** Only a press that reaches the window itself: a mouse click on Allow, or Alt+A typed into it, at least a second after it showed with the focus. The input comes from Windows to the window's own webContents, which main owns.
  - A command at Low cannot send input or window messages to a window at the Owner's level (Windows' UIPI).
  - The app's window, which a command at Low can drive (briefs 252, 275), has no road to this window. The channel answers only this window's own main frame, on its own page address.
  - The page has no socket, no Node, and only `shown` and `answer`.
- **A forged page** (another window, a frame, a webview, a page loaded from elsewhere):
  - its `answer` is refused by the sender, frame and address check, and logged as a call from outside;
  - the window cannot be navigated, open windows, attach webviews, or be given permissions (`guardDialog`);
  - the page's CSP allows only its own script.
- **A second window:** main makes only one. Any other webContents fails the sender check.
- **A replayed token:**
  - a token belongs to one showing, a random UUID made new on every load, and is known only to that page;
  - one answer per showing;
  - the door then checks the card's key and fingerprint and reads the card again on its own connection, so a card that changed or was answered gets nothing.
- **A yes in the wrong folder:** judged by the same `mayRun` as a turn. "setting-up", "no" or an error sends nothing.
- **What is left, not closed by this slice:**
  - Anything running at the Owner's own level can press the window, as it can press the app. That is outside the guard's promise.
  - If a command at Low can draw windows on the Owner's desktop, it might draw misleading text over this window without taking the focus. Windows does not stop drawing over another window. The window's own words stay underneath, and a window that takes the focus resets the second.
  - On Windows I have not checked whether Low can draw such a window there. That check needs the Windows machine.

*Strategic questions.*
- **Today's problem:** the Owner can say yes where no Agent can press, and a yes is judged like a turn.
- **Next change:** easier. The press rule stays in one module, the folder judgement in one, and the name rule in one, each used by both the screens and main. Slices 4 and 5 (the app's own cards stop answering) only remove code.

**Slices 3a and 3b, 5 December 2026, commits `b18b18e55d` (3a) and `781e1fdf2e` (3b), on `main` at `fb22906855`.**

*3a. The Chief of Staff's name.*
- **One rule:** `shownName(id, name, chiefOfStaff)` in `src/plugins/joybot/agentName.ts`, with `CHIEF_OF_STAFF_ID` moved there (`agents.ts` re-exports it).
  - The Chief of Staff gets the label while its name is still its id, in either spelling. A name the Owner gave is kept.
  - The screens' `asChiefOfStaff` and the door's `agentOf` both use it. `agentOf` also uses it when the list of Agents cannot be read.
- **One place for the word:** "Stella" is read from `i18n/en/shell.ts` (`roster.chiefOfStaff.name`), which the screens read too. It is listed in `tsconfig.electron.json` with a JOYBOT line; it has no imports.
- **Tests first** (all failed before the code):
  - `agentName.test.ts`: "gives the Chief of Staff its label while its name is still its id, in either spelling"; "keeps a name the Owner gave the Chief of Staff, and every other Agent's name";
  - `approval-door.test.ts`: the existing naming test now expects "Stella" for `default`; new test "the Chief of Staff is \"Stella\" even when the list of Agents cannot be read";
  - the `asChiefOfStaff` tests in `agents.test.ts` are unchanged and pass.

*3b. Allow this once, Alt+A, and the folder judged before a yes.*
- **The window** (`approval-window.ts`):
  - `deny(how)` became `press(choice, how)`: one rule for both answers. Nothing in the first second after the card shows with the focus; blur resets it; one answer per showing.
  - **Alt+A** is read by main in `before-input-event` and never reaches the page. It answers nothing when held down, or with Ctrl (that is AltGr), Shift or Meta.
  - A card whose Allow is off sends no yes from the button or from Alt+A.
  - A choice other than `once` or `deny` is refused (`a choice the window does not offer was not taken`).
  - **The fix to the rule:** when the door did not take an answer, a fresh second starts, so the next press is heard.
- **The door** (`approval-door.ts` `send`):
  - For `once` only, after the card is read again and its fingerprint checked, and before `approval.respond`: `deps.mayRun(card.sessionId, result.info?.cwd)`, the folder the engine names on main's own connection.
  - "yes" sends. "setting-up", "no" or a judge that throws sends nothing.
  - `mayRun` and `folderWords` are required inputs. `deny` is never judged.
- **The stand-in:** `main.ts` gives the door `NO_FOLDER_JUDGE_YET` (in `approval-door.ts`, with a JOYBOT line in `main.ts`). It answers "setting-up" to every yes, so no yes leaves the window. 3c replaces it with `socketRelay.mayRun` and `folderWords`.
- **The refused yes, your question.**
  - The card is the same card: the fingerprint is checked before the judge is asked. A card that changed is never judged: `send` returns `changed`, the door reads it again, and the window shows the new card from the start.
  - A refused yes keeps the card's key and fingerprint, and adds `refused`, the sentence from `folderWords`.
  - The window then shows that same card again from the start: a new token and a new second.
  - **"no":** Allow goes off, and the folder sentence takes the place of "Joyfillia does not allow this from its window.".
  - **"setting-up":** Allow stays on, and "Joyfillia is still setting up. Try again in a moment." shows in the same place (a new `refusal` field in the words).
  - A no still passes.
- **Log:**
  - `the window answered allow (button|Alt+A)`;
  - `an allow was refused: the folder`;
  - `an allow was refused: still setting up`;
  - never a folder.
- **Tests first** (12 failed before the code):
  - window: "after the first second, \"Allow this once\" and Alt+A each answer once for the card shown"; "Alt+A answers nothing in the first second, after a blur, held down, or with Ctrl, Shift or Meta, and never reaches the page"; "a card that may not be allowed: Allow and Alt+A send nothing; \"Don't allow\" still does"; "one answer per showing: a second press sends nothing while the door answers"; "when the door did not take an answer, a fresh second starts and the next press is sent"; "a yes the folder judge refused shows the same card again from the start, with the sentence: a new token, a new second";
  - window, changed: "Enter and Space answer nothing; a choice other than once or deny is not taken". It replaced slice 2's "the allow is not taken from the page in this slice"; Enter and Space are still checked;
  - door: "a yes is judged by the folder the engine names on main's own connection, after the card is read again, before it is sent"; "a yes the folder judge refuses is not sent: the card stays, Allow goes off, and it says why in the folder's words" (run with "no" and with a judge that throws); "a yes while Joyfillia is still setting up is not sent; Allow stays on, and a later yes the judge passes is sent"; "until the folder judge is wired, main's door sends no yes at all: \"still setting up\"; a no still passes" (it also reads `main.ts`);
  - door, a guard that passed before the code: "a no is never judged, and a card that changed is not judged: it is read again and shown from the start";
  - words: "a yes main refused for the folder says why …"; page: "a yes main could not send yet says why, and Allow stays on".
- **End to end on Linux** (Electron 44 under Xvfb; the real bundle, window, preload, page and door; the engine on a scratch data folder raising a real `rm -rf` card in a test folder):
  - The window said "Stella asks to run a command".
  - **Alt+A sent as real input** with `main.ts`'s stand-in: `answered allow (Alt+A)`, then `an allow was refused: still setting up`. The page showed the sentence with Allow on. The folder stayed. The judge was asked with the engine's own folder (`/tmp/s0/work`), not one from a window.
  - Then with a judge that says yes, Alt+A again: `answered once`. The engine ran the command, the test folder was gone, and the window closed.
  - Picture (in this sandbox only): `/tmp/dlge3/out/e2e3-1.png`.
- **Checks, 5 December, Linux:**
  - electron, 11 files: 263 passed;
  - `--project ui src/plugins/joybot`: 2,295 passed;
  - typecheck: exit 0;
  - eslint on the 13 changed files: 0 problems;
  - the engine check printed nothing.
- **Not run on Linux:**
  - Windows: Alt+A with a real frame and keyboard (whether Alt opens the system menu first), AltGr, and the close box;
  - a real mouse;
  - the installed app.

*The overlay (no code). Assume a command at Low can draw a window over ours without taking the focus: UIPI stops its input, not its drawing.*
- **What a person could be fooled into:** a yes to a command other than the one they read. The overlay draws a harmless command ("ls notes") exactly over the command box, or a different Agent over "Who is asking". The real card is, for example, a delete in Documents. The window's layout is fixed and public, so lining it up is easy.
  - The person's click reaches our Allow (an overlay can let clicks pass through), or they press Alt+A, which goes to our focused window.
  - Main sends exactly the card it showed (the fingerprint), so the yes goes to the real command: the one the person did not read.
  - The overlay cannot turn on an Allow that main turned off, and cannot answer by itself.
- **Ways to make it harder, with what Electron gives:**
  1. **Keep the window on top while a card waits** (`setAlwaysOnTop(true, 'screen-saver')` and `moveTop()` at each showing).
     - Cost: a few lines. The window stays above every other app until the Owner answers; that is the drawing's intent, but it covers other work.
     - Gain: small against an active attacker. On Windows all on-top windows share one band, and a window at Low can put itself above ours again.
     - Worth it only together with 2.
  2. **Refuse a press when the window is not the foreground window, or the page is hidden** (`isFocused()` and the page's `document.visibilityState` at the press). Chromium marks a page hidden when its window is fully covered.
     - Cost: a few lines and a test. The press rule already resets on blur.
     - Gain: catches an overlay that takes the focus or covers the whole window. It does not catch a see-through overlay that takes no focus: Chromium does not count those as covering.
  3. **At the press, check what lies above the window** (Windows: walk the windows above ours in z-order and refuse when a visible window of another process overlaps the card).
     - Gain: the only real detection. Click-through overlays still sit in that order.
     - Cost: native code. Electron has no such call, so it needs a native add-on or a new dependency (the Owner's yes, Tier 3), and runs on Windows only.
     - False refusals: the Windows magnifier, notification toasts, input-method windows and Game Bar would block a yes. Each needs an allow-list or words that say why.
- **My view:** 2 now, as a slice of its own (cheap, and it closes the focus-taking case). Then 3 only if your Windows check shows a see-through overlay works. 1 adds little on its own.

*Strategic questions.*
- **Today's problem:** the Owner can say yes where no Agent can press. No yes leaves the window until the folder judge is wired. The window names Stella as the screens do.
- **Next change:** easier.
  - 3c is one line in `main.ts` (`mayRun: (id, cwd) => socketRelay.mayRun(id, cwd)`, plus `folderWords`), plus removing `NO_FOLDER_JUDGE_YET`; the door's tests already cover the real behaviour through stand-ins.
  - The press rule, the folder judgement and the name rule each live in one module.

**Slice 3d, 5 December 2026, commit `a77b589d32`: the overlay, way 2.**

- **What it does** (`approval-window.ts` `press`, `inFront`):
  - At a yes (the button or Alt+A), after the one-second rule, main checks that the Approval window is the window in front (`isFocused()`) and asks its own page for `document.visibilityState`. Chromium sets that to `hidden` when the window is fully covered or minimized.
  - It checks the focus again after the page answers.
  - Only a "yes" from both lets the yes go to the door. A page that does not answer counts as no.
  - Otherwise nothing is sent. The log says `an allow was refused: the window was not in front`. The same card shows again from the start: a new token, its own second, Allow still on, and one sentence where the window's notes go.
  - A no is never checked and never held back.
- **The proposed sentence, for the Owner** (`approval-words.ts` `NOT_IN_FRONT`, where the window's other words are): "Nothing was allowed: this window was not in front. Read the command again, then allow it." "Read the command again" is on purpose: the sentence sends the person back to what main shows.
- **Tests first** (3 failed before the code):
  - `approval-window.test.ts`: "a yes from a window that is not in front, or whose page is hidden, is not sent: the card shows again from the start, with one sentence" (run three ways: another window in front before main is told, the page hidden, the page not answering); "the window asks its own page whether it is shown, and only for a yes: a no is never held back";
  - `approval-words.test.ts`: "a yes the window held back because it was not in front says so, with Allow left on".
- **In real Electron** (Xvfb, the real bundle, preload, page and its CSP; a stand-in door):
  - The CSP does not block main's question, and the page answered `visible`.
  - Alt+A in front was sent.
  - With the page's answer made `hidden` (Xvfb does not track covered windows, so it was made so by hand), Alt+A was held back, and the page showed the sentence. Picture in this sandbox only: `/tmp/dlg3d/out/notice.png`.
- **Checks, 5 December, Linux** (after merging `main`):
  - electron, 11 files: 266 passed;
  - `--project ui src/plugins/joybot`: 2,295 passed;
  - typecheck: exit 0;
  - eslint on the 4 changed files: 0 problems;
  - the engine check printed nothing.
- **Not run:** Windows. Still to check there: whether Electron's Chromium marks the page `hidden` when another window fully covers ours, and whether a window that takes the focus is seen at the press.
- **What it does not catch, for known issues:**
  - A window drawn over ours that takes no focus, lets clicks pass through, and does not cover the whole window (or is see-through, which Chromium does not count as covering). Over the command box, such an overlay can still make a person allow a command they did not read.
  - Closing it needs way 3 (a native check of the windows above ours at the press): native code, the Owner's yes.
  - The same gap exists for the app's own window today.
- **Strategic questions.**
  - **Today's problem:** an overlay that takes the focus or covers the window can no longer turn a press into a yes.
  - **Next change:** easier. The check is one function (`inFront`), called only for a yes. Way 3, if it comes, goes in the same place.

**Slice 3, send-back 1, 5 December 2026, commit `99b1d91616`: two allows nobody pressed.**

*Could I make it happen? No.* On Linux (Electron 44 under Xvfb, the real window, preload, page and CSP, a stand-in door that answers "still setting up" as `main.ts` does), I sent each of your steps over CDP, alone and in order, with every click, pointer, key and focus event in the page recorded:
- Alt+A (`rawKeyDown`/`keyUp` 'a' with Alt);
- `Emulation.setDeviceMetricsOverride` 1440×900 with `Page.captureScreenshot`;
- F24 down and up, then focusing the window;
- Tab three times, then Space and Enter;
- Allow given the focus by script, then Space (and its key up alone) and Enter.

None reached `answer('once')`. Main swallowed Space and Enter on key down, and Chromium dropped what followed. Tab did put the focus on Allow (before this fix). I could not reproduce your two lines. The code roads are below; the new log lines name which road a phantom takes, if it comes again.

*What could reach `bridge.answer('once')` before this fix (from the code):* `allow.onclick` answered for any click on Allow:
- **a click a key makes** on a focused Allow (Enter on key down; Space on key up; `detail === 0`). Tab put Allow in the focus. Main swallows Enter and Space on key down, which held on Linux; it was not proven on Windows;
- **a click from accessibility:** a screen reader's or UI Automation's "invoke" on the button, `detail === 0`, no pointer;
- **a scripted click** (`element.click()`, untrusted). The page has none, but nothing refused one;
- **a click left from a pointer press made before the page was shown again**, or a press begun elsewhere and let go on Allow. Main had no sight of any pointer.

A resize (the 1440×900 override) and focus arriving produce no click in Chromium. That held on Linux.

*The fix.*
1. **The page** (`dialog.ts`): `once` is said to come from a pointer only for a trusted click with `detail > 0`, after a trusted main-button (or touch) pointer down and up on Allow with the same pointer, in this showing. Each press is spent by one click; a reload is a new page with no press. Any other click on Allow is sent as what it is (`keyboard`, `no-press`, `untrusted`) so main can log it, never as a press.
2. **The focus:** when the window shows, the focus is on the card's text (`<main id="card" tabindex="-1">`), which no key activates. Deny and Allow have `tabindex="-1"`: Tab no longer reaches them (on the real page it now leaves the focus on the body). A mouse press on them does not move the focus (`mousedown` default prevented). Escape (no) and Alt+A (yes) are main's keys. "Show the whole command" stays reachable by Tab; it only shows text.
3. **Main** (`approval-window.ts`), with its own sight of input (Electron's `input-event` on the window), now:
   - records a left-button (or touch) down and up in this showing;
   - takes the page's `once` only when the page says `pointer` and main saw such a press in the last second;
   - spends the press with every page `once`;
   - logs each refusal by kind: `an allow from the page was refused: keyboard`, `no-press`, `untrusted`, `unknown`, or `no press seen by main`.

   The answers say how they came: `the window answered allow (button)` (a pointer) and `(Alt+A)`. A no needs no pointer. The preload passes the page's word (a short string) and nothing else.

*Tests first* (7 failed before the code):
- page (`dialog.test.ts`):
  - "a pointer pressed and let go on Allow, then its click: \"once\", said to come from a pointer";
  - "a click a key made (detail 0), a click with no press on Allow, or an untrusted one is never \"pointer\"";
  - "a press from before the page was shown again does not count: a reload is a new showing";
  - "no button can hold the focus: none is in the tab order, a press does not move the focus, and the text holds it";
  - changed: "the buttons ask main for an answer …". A bare `click()` on Allow is now sent as `untrusted`; before, it was a plain `once`;
- window (`approval-window.test.ts`):
  - "an allow from the page with no press main saw, or that the page does not say a pointer made, is refused and logged by kind";
  - "main counts only a left press, down then up, in this showing, and only for a moment after it";
  - "\"Don't allow\" from the page needs no pointer: a no always passes";
  - changed: the earlier tests that allow from the page now make the press first (a helper, `allow(run, token)`); what each checks is unchanged;
  - changed: the `main.ts` wiring test now pins the IPC line with the page's word.

*In real Electron* (the same harness, after the fix):
- a scripted `click()` on Allow: `refused: untrusted`;
- Tab: the focus stays on the body;
- Space and Enter on Allow given the focus by script: nothing;
- the screenshot override and F24: nothing;
- a CDP mouse click on Allow (`mousePressed`/`mouseReleased`, as your run sends): main saw `mouseDown`/`mouseUp`, the page sent `pointer`, `answered allow (button)`;
- Alt+A: `answered allow (Alt+A)`.

*Checks, 5 December, Linux* (after merging `main`):
- electron, 11 files: 273 passed;
- `--project ui src/plugins/joybot`: 2,295 passed;
- typecheck: exit 0;
- eslint on the 6 changed files: 0 problems;
- the engine check printed nothing.

*What to capture on Windows, if a phantom comes again:* the log line at that second.
- `refused: keyboard`: a click a key or accessibility made.
- `refused: untrusted`: a script.
- `refused: no-press`: a click without a pointer press on Allow (a replay).
- `refused: no press seen by main`: the page saw a press that main did not.
- If nothing is logged, no click reached Allow at all.
- In each case, note what your driver did at that second (screenshot, F24, `SetForegroundWindow`) and whether any accessibility tool was running.

*Not run:* Windows; a real mouse; pen (on Windows pen should come as mouse or pointer input; to check); touch (taken as `touchStart`/`touchEnd`; untested).

*Cost:*
- A screen-reader user cannot allow with the screen reader's "activate". Their road is Alt+A, which screen readers pass through. Their road to a no is Escape.
- Keyboard users no longer Tab to the buttons; Escape and Alt+A are the keys the Owner chose.

*Strategic questions.*
- **Today's problem:** no road but a real pointer press on Allow or main's Alt+A can make a yes. Each other road is refused and named in the log.
- **Next change:** easier. The rule for a press has one owner in main (`answer`, with `input-event`), and the page only reports what it saw.

**Slice 3e, 5 December 2026, commit `deeb44bbfd`: review 300's should-fix.** Built on `main` at `b74cc9222a`. Every item had a test that failed first; item 5 is a test of today's page, shown to fail by loosening the policy for one run.

*1. Invisible signs* (`visible-text.ts`).
- The window's list is now Unicode's classes `Cc Cf Cs Co Cn Zl Zp`, `Default_Ignorable_Code_Point`, `shown.py`'s `FILLERS`, and every space but the plain one (`Zs`; the add-on does not mark look-alike spaces, the window does).
- Tests:
  - "every sign the add-on marks on its cards, the window marks too" reads `UNSEEN`, `DEFAULT_IGNORABLE` and `FILLERS` from `shown.py` and checks all 1,114,112 code points. Before the fix: 954,543 not marked;
  - "the blank braille pattern, the Hangul fillers and the variation selectors show as boxed codes".
- **Cost:** an emoji's own variation selector (U+FE0F) and joiner now show as codes in a command. The add-on lets those through inside an emoji; the window marks more, never less.

*2. A cut command* (`approval-words.ts`, `approval-door.ts`).
- For a JoyBot card, the engine's `command` field holds only its label, `<terminal> (plugin approval rule)` (`tools/approval.py:1265`). The command is in the add-on's text alone, cut there at 540 signs with "… (N more characters not shown)" (`actions.py:175-182`). So "Show the whole command" cannot give the rest.
- When the card's last `It runs:` line ends with exactly those words, the door turns Allow off for that card (`cutOnCard`, one reading of a guard card shared by the words and the door). The window says why.
- **Proposed sentence, for the Owner** (`TOO_LONG_TO_SHOW`): "This command is too long to show here in full, so Joyfillia does not allow it from this window."
- Tests: "a command the add-on cut on its card: Allow is off, and the window says why"; "only the add-on's own words at the very end of its command line mark a cut"; door: "a JoyBot card whose command the add-on cut can be refused but never allowed: Allow is off from the start".
- **Open:** where the Owner says yes to such a command once the app's window no longer can (slices 4 and 5) is a product question.

*3. A hidden tail* (`dialog.ts`, `approval-window.ts`).
- **I chose: Allow stays off until the box was scrolled to its end, with a visible mark under the box.** It is the simpler of the two: a box that grows to a limit still needs this rule past the limit.
- A command cut at the window's 2,000 signs also keeps Allow off until "Show the whole command" showed it, and then until that was scrolled to its end.
- Read once stays read, but only at the height it was read. **The real page showed why:** at first draw the command fit; when the page's font loaded, the box grew past its 180 px and Allow was still on. Now the page checks again when the fonts load, on resize, and on scroll.
- **Main enforces it on both roads.** At a yes (the button or Alt+A), main asks the page whether its Allow is on (`ALLOW_ON`, after the in-front check). If it is off, nothing is sent; the log says `an allow was refused: the command was not shown to its end`; a fresh second starts.
- **Proposed mark, for the Owner** (`moreBelow`): "More below. Scroll to the end of the command to allow it."
- The footer now sticks at the window's edge (`bottom: 0`, was `-24px`). With the mark, the page can be taller than the window, and the footer was cut.
- Tests:
  - page: "a command taller than its box: Allow off and \"more below\" shown until the box is scrolled to its end"; "a command that fits shows Allow on and no mark; one Allow may not press stays off even when read"; "a command cut at the window's limit: Allow off until \"Show the whole command\" showed it, then read to its end"; "a command that grows after it was read (its font arrived) turns Allow off again until the new end is reached";
  - window: "a yes while the page's Allow is off (the command not yet shown to its end) is not sent; a fresh second, then it is".
- **In real Electron** (Xvfb, real page, a 32-line command): Alt+A before scrolling was refused with the mark showing. After a mouse wheel to the end, Allow was on and Alt+A answered. Pictures in this sandbox only: `/tmp/dlg3e/out/tall-1.png`, `tall-2.png`.

*4. The launcher line's tail* (`launcher-line.ts`).
- `LAUNCHER_TAIL` is the text `rewrite` writes after the coded command. Each place (`home`, `cwd`, `python`, `launcher`) is one word as `shlex.quote` writes it: bare safe signs, or single-quoted with `'"'"'` for a quote. Every `{cwd}` is the same word.
- Anything added, missing or changed means the whole line is shown.
- Tests:
  - "the tail main reads is the one the add-on writes, word for word" rebuilds the tail from `low.py`'s own f-strings;
  - "a tail with anything added, missing or changed is not read: the whole line is shown" (seven tails);
  - "the places may be any word shlex.quote writes: plain, quoted, or quoted with a quote inside".
- The real `rewrite` lines in the existing tests still read.
- The words test's own launcher line had a made-up short tail; it now has the full one.

*5. The page's policy* (`dialog.test.ts`).
- "the page's policy: its own script and style only, nothing loaded, sent or framed; no script or handler in the page" reads the meta tag and checks: every directive, exactly; that the policy comes before the script; one script, `dialog.js`, empty; one stylesheet; no `<style>`, no `on…=`, no `javascript:`.
- It failed when I added `'unsafe-inline'` for one run, and passed once the page was restored.

*6. The debugging port: answers, no code.*
- **Where it is read:** `HERMES_DESKTOP_CDP_PORT` is read only in `electron/dev-cdp.ts` `resolveDevCdpPort`, called at `main.ts:956`. The switch is added at `main.ts:959`.
- **Does a packaged build open it from that variable? No.**
  - Packaged is checked first (`app.isPackaged`, or `HERMES_DESKTOP_IS_PACKAGED`), and closes the port whatever the environment says.
  - It also needs a dev server.
- **But Chromium's own switch on the command line opens it anyway.**
  - I started an Electron 44 app that never asks for a port, with `--remote-debugging-port=9444` on its command line. `http://127.0.0.1:9444/json/version` answered, and the app saw `app.commandLine.hasSwitch('remote-debugging-port')` as true.
  - Not shown on a packaged build: none is built here.
  - This repo's build config sets no Electron fuses. As far as I know, no fuse covers this switch; the inspect fuse covers `--inspect`.
  - Who could pass it: whoever starts the program. A Low process starting it would start it at Low. When the app is already running, a second start's switches are not used (one instance).
- **What a refusal would take (small, one module):**
  - At start, main notes `debuggable = app.commandLine.hasSwitch('remote-debugging-port') || app.commandLine.hasSwitch('remote-debugging-pipe') || DEV_CDP.port !== null`.
  - It hands that to `createApprovalWindow`. `press('once')` refuses with a log line and a sentence (the Owner's words). A no still passes.
  - Stronger, for a packaged build: refuse to start, or start again without the switch, when it is present. Nothing legitimate passes it to the packaged app.
- **How you would still check by hand in development:**
  - (a) An opt-in honoured only when not packaged (the same gate as `dev-cdp.ts`), for example `HERMES_DESKTOP_APPROVAL_UNDER_CDP=1`. It is logged at start and on every yes ("an allow with a debugging port open (development)").
  - (b) Or keep the refusal always, and check yeses with a harness that drives the real window from main (`webContents.sendInputEvent`, as my runs do). The debugging port is then used only to watch, never to press.
  - My view: (a) for your hand checks, plus the packaged refusal.

*Checks, 5 December, Linux:*
- electron, 12 files (`dev-cdp` added): 298 passed;
- `--project ui src/plugins/joybot`: 2,295 passed;
- typecheck: exit 0;
- eslint on the 12 changed code and test files: 0 problems;
- the engine check printed nothing.

*Not run:* Windows; a real card the add-on cut; a packaged build with the switch.

*Strategic questions.*
- **Today's problem:** the person cannot allow a command whose end, or hidden signs, they were not shown. The short launcher form appears only for the exact line `rewrite` makes.
- **Next change:** easier.
  - The guard card is read in one place for the words and the door.
  - The window's list of unseen signs is tested against the add-on's, so the two cannot drift.
  - The "shown to its end" rule is one page state that main reads at every yes.

**Slice 3c, 5 December 2026, commit `d8a4a3be2d`.** Built on `main` at `fc8f52a3926` (brief 275 part B) and merged.

*1. The folder judge wired.*
- `main.ts` hands the door `mayRun: (sessionId, engineCwd) => socketRelay.mayRun(sessionId, engineCwd)` and the relay's own `folderWords`.
- `NO_FOLDER_JUDGE_YET` is gone, from `main.ts` and from `approval-door.ts`.
- `socketRelay` is made after the door; the door calls it only when a yes is pressed.

*2. 275's note: the door answers only a card it read itself, for that same conversation.* It does. Test: "the door answers only a card it read itself, with approval.pending, for that same conversation: the window's frame only names where to read".
- The window's frames name session `s1` with their own prompt and command, and session `s2`, where nothing waits.
- The door's only card is the engine's, as `approval.pending` listed it on main's own connection for `s1` (`p-engine`, `rm -rf old-site`). Nothing is made for `s2`.
- The judge is asked for `s1`, `session.resume` and `approval.respond` go to `s1`, and the engine records `p-engine` answered once.
- Where this lives: a card is made only in `add()`, from `approval.pending`'s own list for that tracked session (`approval-door.ts`). `observe` only learns which session to read. `send` reads the card again with `session.resume` on that session and matches the prompt and the fingerprint before the judge is asked.
- It passed when written, so it guards behaviour already there.

*3. With the relay's own judge.* Test: "with the relay's own judge: a yes in a Workspace's folder is sent; one elsewhere is refused in the relay's words". It uses a real `createSocketRelay` with a stand-in folder judge.
- A conversation whose engine folder is in a Workspace: the yes is sent.
- One elsewhere: nothing is sent, Allow goes off, and the card carries `folderWords({ verdict: 'no' })`.
- It passed when written.
- The test that failed first: "main.ts hands the door the relay's folder judge and its words; the stand-in is gone".

*4. No yes while the app can be driven from outside* (`approval-window.ts` `debuggingOpen`, `allowUnderDebugging`).
- **Open** means any of:
  - on the command line: `--remote-debugging-port`, `--remote-debugging-pipe`, `--inspect`, `--inspect-brk`, `--inspect-port` (with or without `=`);
  - `app.commandLine.hasSwitch` for the same names;
  - `--inspect` in `NODE_OPTIONS`;
  - the development debugging port (`DEV_CDP.port`, `HERMES_DESKTOP_CDP_PORT` on a dev server).
- `main.ts` works this out once, when it makes the window.
- While open, every yes (button or Alt+A) is refused before the page is asked anything. The log says `an allow was refused: a debugging port is open`, and a fresh second starts. A no passes. No new words on screen.
- **The variable: `JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING=1`.**
  - Honoured only when the build is not packaged (`IS_PACKAGED` false, the same test `dev-cdp.ts` uses) and only for the value `1`.
  - Each yes it lets through is logged: `an allow with a debugging port open (development)`.
- Tests (all failed first):
  - "a debugging switch, an inspector or the dev port counts as open; nothing else does";
  - "the variable lets a yes through only in a build that is not packaged";
  - "with a debugging port open the window allows nothing, by Alt+A or the button; \"Don't allow\" passes";
  - "with the variable, in a build that is not packaged, a yes goes through and each one is logged";
  - "main.ts tells the window whether a debugging port is open, and whether the variable may let a yes through".
- Not done, as you asked: a packaged build refusing to start with the switch.

*End to end on Linux* (Electron 44 under Xvfb; the real bundle, window, page, door and relay `mayRun`, with a stand-in folder judge that takes the scratch work folder; the engine on a scratch data folder raising a real `rm -rf` card for a test folder; the gate worked out as `main.ts` does; Alt+A sent as real input):
- **No switch:** `answered allow (Alt+A)`, then `answered once`. The judge was asked with the engine's folder (`/tmp/s0/work`). The test folder was deleted.
- **`--remote-debugging-port=9555`:** `an allow was refused: a debugging port is open`. The judge was never asked, and the test folder stayed.
- **The same, with `JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING=1`:** `an allow with a debugging port open (development)`, then `answered once`, and the test folder was deleted.

*Checks, 5 December, Linux* (after merging `main`):
- electron, 12 files: 320 passed;
- `--project ui src/plugins/joybot`: 2,330 passed;
- typecheck: exit 0;
- eslint on the 5 changed files: 0 problems;
- the engine check printed nothing.

*What you should see on Windows (3e and 3c together):*
- Your dev run with the debugging port: every yes refused with `an allow was refused: a debugging port is open`, until you start it with `JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING=1`. Then each yes logs `an allow with a debugging port open (development)` before it is sent.
- A yes in a conversation started from a Workspace: `the window answered allow (…)`, then `answered once`, and the command runs.
- A yes in a conversation whose folder main refuses: `an allow was refused: the folder`, Allow off, and the relay's folder sentence on the card.
- From 3e:
  - a command taller than its box: Allow off and "More below…" until the box is scrolled to its end;
  - a JoyBot card with "… (N more characters not shown)": Allow off with the too-long sentence;
  - unseen signs (for example U+2800) boxed.

*Strategic questions.*
- **Today's problem:** a yes from the window is judged by the same folder rule as a turn. No yes leaves the window while the app can be driven from outside, unless a builder asked in a development build.
- **Next change:** easier.
  - The folder rule has one owner (`socketRelay.mayRun`), shared by the relay and the door.
  - The debugging rule is two small functions in the window's module, worked out once in `main.ts`. The Owner's possible "refuse to start" would sit beside it.

**Review 301's should-fix, 5 December 2026, commit `83b957ced0`.** Built on the branch with `main` merged (`4fcf488d9b`). Each item had a test that failed first.

*1. The command box below the window's edge.*
- **The cause** (as review 301 said): the card was taller than the window, and the page, not the card, scrolled. So the sticky footer had nothing to stick to, and Allow read only the box's own scroll.
- **The layout** (`dialog.css`):
  - the card is the window's one scroller (`height: 100%`, `overflow-y: auto`; `html, body` do not scroll);
  - nothing inside it shrinks to fit;
  - the footer sticks to the window's bottom edge, with no padding or margin under it.
- **The rule** (`dialog.ts` `update`): Allow is on only while the box is read to its end *and* wholly in view, between the card's top and the footer's top.
  - It is re-checked on the card's scroll and on its resize, so it is not latched: scroll the box away and Allow goes off again.
  - "More below" moved into the footer, so it is always in view while Allow is off.
- **Main's question at a yes covers it:** `ALLOW_ON` reads the page's `allow.disabled`, which now includes "in view". Alt+A with the box out of view is refused (`an allow was refused: the command was not shown to its end`).
- **Tests:**
  - "a command box below the fold, under the footer, or above the top: Allow off and the mark shown, until it is wholly in view";
  - "the card is the window's one scroller and the footer sticks to its bottom edge".
- **On the real page** (Electron 44 under Xvfb; the real bundle and window module; a guard card listing 30 files, 640×720):
  - **Shown:** the box's top at 625, under the footer (573 to 693, the window's edge). Allow off, "More below" in the footer.
  - **Alt+A:** refused; nothing reached the door.
  - **After wheeling the card down:** the box at 527, the footer at 610. Allow on, the mark gone; Alt+A answered `once`.
  - Pictures, in this sandbox only: `/tmp/282-r301-below-fold.png` and `/tmp/282-r301-in-view.png`.
- **Can the box be too tall to fit above the footer?** No. The box is capped at 180 px, and the window is 640×720 and cannot be resized.

*2. Debugging switches matched by their start, not by full names* (`approval-window.ts`).
- **Command line:** any argument that starts with `remote-debugging`, `inspect` or `debug-port`, in any case, with dashes or underscores, after `--`, `-` or `/`.
- **`NODE_OPTIONS`:** the same names after `-` or `--`.
- **`hasSwitch`:** asks every known name in both spellings: `remote-debugging-port`, `-pipe`, `-address`, `-targets`, `inspect`, `inspect-brk`, `inspect-port`, `inspect-wait`, `inspect-publish-uid`, `inspect-brk-node` and `debug-port`.
- **Test:** "every form of a debugging switch counts, by its start: dashes or underscores, one dash or a slash, any case". It includes `--inspect-wait=9229`, `--inspect_brk`, `/remote-debugging-port=9222` and `--remote_debugging_port`, plus ordinary switches that must stay closed.

*3. The cut words with spaces or line ends after them* (`approval-words.ts` `guardParts`).
- Trailing spaces and line ends are dropped from each line and from the card's end before reading, so the "N more characters not shown" line and `Request N` are still found.
- **Test:** "the add-on's cut words are read with spaces or line ends after them, or after the request line". It covers a space, a no-break space and `\r` after the marker, and `\n`, `\r\n`, ` \n` and `\n\n` after the card. The command is still found each time.

*4. A combining mark standing on nothing is boxed* (`visible-text.ts`), as in `shown.py` `visible()`.
- This applies at the start of a text, after a space, after a quote, or after a sign already shown as its code. On a letter it stays part of the letter.
- **Test:** "a combining mark that stands on nothing is shown as its code; on a letter it stays" (`̀ls` and `rm ̸-rf` now boxed).
- **Your question: no, the list test cannot catch a new rule in `visible()`.** It reads only the add-on's lists (classes, ranges, fillers).
  - **Added:** a pin, the sha256 of `shown.py` from `_unseen` to the end of `visible()` (the helpers included). Any change to that code fails "shown.py's visible() and its helpers are the ones the window follows…", until someone checks `visible-text.ts` and pins the new digest.
  - **One rule is stricter here on purpose:** `shown.py` lets a joiner or a selector through inside an emoji; the window boxes it everywhere. The same test asserts this.

*Also:*
- My 3e and 3c reports said 6 December; corrected to 5 December.
- My first real-page runs hung after Alt+A. The cause was my harness, not the app: it left out `debugging`, and the error box that followed froze main under Xvfb. The real `main.ts` passes it, and TypeScript requires it.

*Checks, 5 December, Linux:*
- electron, 11 files (door, window, page, words, launcher line, signs, relay, its door, api door, gateway, dev port): 324 passed;
- `--project ui src/plugins/joybot`: 2,330 passed;
- typecheck: exit 0;
- eslint on the 7 changed code and test files: 0 problems;
- the commit hook passed;
- the engine check printed nothing.

*Not run:* Windows; zoom; a real card long enough to push the box below the fold (the add-on cuts the body at 600 signs; mine was written to be long).

*Strategic questions.*
- **Today's problem:** a yes needs the command box on screen and read to its end. Every debugging switch counts, whatever its form. The cut words survive stray spaces. Signs the add-on boxes are boxed here too.
- **Next change:** easier.
  - The "seen" rule is still one page state that main asks at every yes.
  - The debugging names are one pattern used by all three checks.
  - A change to the add-on's sign rules now fails a test instead of drifting silently.

**What is left of 282: approach, 5 December 2026. No code yet.** Read on `main` at `7d33d19cda` (merged into this branch, a fast-forward). Tier 3, turn-based.

*Where the rule lives.* Main's door (`approval-door.ts`) is already the one sender of a yes that works. What is left takes every other road away from the app's window, and leaves that window showing only the state. The lock is the window's own list (`socket-door.ts`). The screens change so nobody presses a button that can no longer work.

*Every place the app's window answers a card today* (read):
- **The conversation's card:** `components/assistant-ui/tool/approval.tsx:349-356` (Run, Reject).
- **Home's waiting list:** `screens/Home.tsx:340`.
- **Approvals:** `screens/Approvals.tsx:243`, whose `Detail` the Inbox also shows. Both use `books/useAnswers.ts`, which calls `answerApproval` in `hermes.tsx:410`.
- **A notification's Approve and Reject:** made in `use-message-stream/gateway-event/server-requests.ts:419`, sent by `store/native-notifications.ts:390`.
- **A group chat's question:** `plugins/hermes-bots/group-chat-parts.tsx:421`, sent by `group-turns.ts:837`.
- **The answer frame to the engine's own `approval` request:** `store/prompts.ts` `answerApproval` → `respondToServerRequest`.
- **All of them reach the engine through two lines of 275's list:** `approval.respond` (`socket-door.ts:26`, `:400`) and an answer to an open `approval` request (`answersYes`, `:615`).
- `/approve` and `/yolo` (slice 0, finding 5) are already off 275's list.

*Slices, in order.* Each is test first and checked on the second app. 4 and 5 merge together: 5 alone leaves the lock open, and 4 alone leaves buttons that fail.

**4a. Measure, no product code** (scratch engine, as in slice 0). When the engine raises a card as an `approval` request to the window, does main's own `approval.respond` settle it, end that request (`request.cancel`) and let the turn go on? If not, the turn waits until the engine's own timeout. Then 4 stops, and I report before refusing that road.

**4. The window refused** (`socket-door.ts`, `socket-relay.ts`).
- The `approval.respond` line goes from the list, `once` and `deny` alike.
- The window's answer to an open `approval` request is refused.
- The window's-yes code that only served those two goes: `answersYes`, `yes`, and the relay's judging of a window's yes. `mayRun` stays, and the door asks it.
- **Why the no goes too:**
  - one owner;
  - a no from Low would be harmless but confusing (it would end the Owner's dialog);
  - nothing on screen sends one any more.
- **Tests:**
  - from the window, `approval.respond` `once` and `deny`, and an answer frame to an `approval` request, never reach the stand-in engine;
  - the window is told `REFUSAL` ("Joyfillia does not allow this from its window.");
  - main's own answer still settles the card;
  - 275's tests of the window's yes are replaced by these refusals, each named in the report. None is skipped.
- **Second app:** from the window's console, `approval.respond` `once` is refused and the card still waits. Allow in the dialog runs it.

**5. The app's window shows the state** (each file outside the plugin gets a `JOYBOT:` comment).
- **5a. One new door, "Show the question":**
  - `ipcMain.handle('approval-window:show')` in main.ts, exposed by the main preload. It takes no argument.
  - It is heard only from the app's own main window and frame, like the window's other calls.
  - If a card waits, main shows, restores and focuses its own window. It never names, reorders or picks a card: one that could would let Low swap the card under the cursor.
  - At most once a second. The focus starts the 1 s rule, as today.
  - **Tests:**
    - with no card, nothing opens;
    - with a card, the window is focused and the same card stays;
    - another sender is refused;
    - a second call within 1 s does nothing.
- **5b. The conversation's card:** Run and Reject give way to "Joyfillia asks you in its own window." and a button "Show the question". The card still shows what is asked. The group chat's approval question gets the same; its other questions are untouched.
- **5c. Home, Approvals, Inbox:** an engine card gets the same line and button in place of Approve and Decline. `hermes.tsx` `answerApproval` is deleted. A history hold keeps its buttons: the add-on's road, not this job (it stays open).
- **5d. The notification:** no Approve or Reject on an Approval's notification. A click opens the conversation, as today, and calls "Show the question".
- **Tests:** each place shows the line and the button for an engine card and has no Run, Approve or Allow; the button calls the bridge.
- **Second app:** a card shown in each place; "Show the question" brings the dialog forward; Allow there runs the command, and every place clears on `approval.settled`.

**6. The two JF-31 gaps**, after 4 and 5. Both come only from what main reads itself, never from the window.
- **6a. The mascot.**
  - A build step (`approval-dialog-build`) draws each mascot's `SMALL` art to a static SVG in the dialog's folder with `react-dom/server`, already in the app: no new dependency.
  - `faceOf` and `mascotFor` move to a pure module both sides import, as `agentName.ts` did.
  - Main sends only a name from the fixed list (`names.ts`), read from `profiles.list`. The page shows `mascots/<name>.svg` or, for a name not on the list, the initial.
  - The page's policy goes from `img-src 'none'` to `img-src 'self'`. The policy test changes with it, and says why. An SVG shown as an image runs no script.
- **6b. "Working in {Workspace}, on {conversation}".**
  - The title comes from `session.active_list`, which the door's sweep already reads.
  - The Workspace is the one whose folder holds the conversation's folder as main recorded it (`work-folders.ts` reads `/summary`, which carries `name` and `folder`). That is better than "the Agent's first Workspace": it is where the command runs.
  - Both are data: signs boxed, one line, cut at 60 signs with "…".
- **Tests:**
  - names and words come from main's reads only;
  - a title with a direction sign is boxed;
  - an unknown mascot shows the initial;
  - an image from anywhere else is refused by the policy.

*Words.* Every word in 4 and 5 is already approved (ledger, 30 November 2026, answers 2 and 5).
- **For the Owner, 6b only** (the drawing has one case: "Working in Launch week, on the pricing page"):
  1. A conversation in an Agent's own folder, or the Chief of Staff's own chat: "Working in its own folder, on {conversation}".
  2. No title yet: "Working in {Workspace}".
  3. Neither known: no line.

*Risks.*
- **4a may fail:** then the turn waits on the engine's timeout and the approach changes. I would stop and report.
- **A remote engine has no relay,** so the door never sees its cards. With the buttons gone, a remote engine's card cannot be answered in Joyfillia at all. Your call: accept, or keep the old buttons for a remote engine only. I recommend accepting: the beta runs a local engine.
- **A group member reached through another source** (`requestForBot`): to check in 4a that every one goes through the relay. One that does not keeps a window road open.
- **Removing the window-yes code in the relay** touches 275's tested area. The door's own `mayRun` tests stay as the guard.
- **"Show the question" is a new door.** Its worst use from Low is bringing the dialog forward; the 1 s rule covers a press landing as it appears.

*Still open after 6* (as before): history holds, `groups.approve`, `clarify.respond` and `connection.respond` from the window; a click-through window drawn by Low; any program at Medium; a screen reader's "activate".

*What the orchestrator measures on Windows:*
- from the window, every answer is refused and the card still waits;
- "Show the question" from each place, with the app minimised or behind another program (Windows' foreground rule may only flash the taskbar);
- a notification's click;
- the mascot and the line on the dialog against JF-31.

*Strategic questions.*
- **Today's problem:** after 4 and 5, no yes and no no reach the engine from the app's window; only main's dialog answers. 6 closes the drawing's two gaps.
- **Next change:** easier. One sender, one window, one small "show" door. Six button handlers and the window's yes judging in the relay are removed, not added to.

**Slices 4a, 4 and 5: report, 5 December 2026.** Commit `bafc14d0e9` on this branch. Tier 3, turn-based. Stopped before 6, as asked.

*4a. Measured on the scratch engine, no product code.* Three cards: the first Agent with once, Frank with once, the first Agent with deny.
- Each card reached the window as an event (`approval.request`). The engine's own `approval` request never reached the window on the app's road: zero in all three.
- Main read the card with `session.resume` and answered with `approval.respond` on its own connection. The engine said `resolved` each time.
- Each time: one `approval.settled`, the turn finished, and the window's `approval.pending` then listed nothing.
- Once ran the command (the test folder was gone). Deny did not (the folder stayed).
- Every local connection, group members included, goes through main's relay (`hermes:gateway:ws-url-for` → `socketRelay.reserve`). A remote engine goes direct.
- So 4a settled 4. No stop was needed.

*Remote engine (correction 1), for known issues.* A remote engine has no relay. Main's door never sees its cards. With the buttons gone, a remote engine's card cannot be answered in Joyfillia at all. Accepted: the beta runs a local engine. No old road was kept for it.

*4. The window refused* (`socket-door.ts`, `socket-relay.ts`, both with `JOYBOT:` comments).
- `approval.respond` is off the list in every shape, once and deny alike. It is in the refused-on-purpose table.
- An answer frame to an open `approval` request is refused: the `approval` kind is gone from `ANSWERS_BY_KIND`.
- The window is told "Joyfillia does not allow this from its window." Main asks the engine nothing.
- Removed from the relay: the window's-yes code (`answersYes`, `yes`, `CARD_GONE`, the card checks, `askShared`'s cards). `judgeRun` and `mayRun` stay: a turn is still judged, and the door still asks `mayRun` before a yes.

*5. The app's window shows the state.*
- **5a. "Show the question"** (`approval-window.ts` `bringForward`; `main.ts` `approval-window:show`; the main preload's `showApprovalQuestion`; `global.d.ts`):
  - It takes no argument. A test sends one and it is ignored.
  - It is heard only from a main frame of the app's own windows (`chatWindows`). It is refused from the dialog's own page, a subframe, another sender, or a call with no frame.
  - It never names or picks a card: main shows its own current one.
  - The rate limit is once a second for the same card. A new card is shown at once, so the first press after a new card is never swallowed (tested).
  - When main holds no card, it looks again once (`lookAgain`: one read of each engine main already reads, 3 s at most; it dials nothing new), then answers `none`.
  - It restores a minimised app window. The dialog opening by itself also flashes the app on the taskbar (`flashFrame`, stopped on focus).
- **5b. The card in a conversation** (`tool/approval.tsx`): Run, Reject and the left swipe are gone. The card shows what is asked, then "Joyfillia asks you in its own window." and "Show the question". Enter and Escape find no button and answer nothing (tested). In a room, the approval card shows who asks and what, and the same notice; clarify questions are untouched. The bots pane may not import Joyfillia's files (the plugin fence in `eslint.config.mjs`), so Joyfillia's plugin hands the notice in at `register` (`bindGroupApprovalNotice`), the same way it already hands in the Agent's folder. No lint rule was loosened.
- **5c. Home, Approvals, the Inbox:** an Agent's request shows the same line and button. A history hold keeps Approve and Decline, answered by the add-on (its road, out of this job). The plugin's `answerApproval` is deleted. **Changed from my approach:** the store's `answerApproval` is deleted too, not left without callers. A ready answer to a card, with nothing calling it, invites the next change to wire it back.
- **5d. The notification:** an Approval's notification has no Approve or Reject. Nothing in the app's window listens for a notification's action any more (`respondToApprovalAction` and its listener are gone). Tests: the notification carries no actions, and the old ids `approve`, `approve:<id>`, `reject` and `reject:<id>`, if main sent them back, send nothing and leave the card. Main's notification code is untouched: it only carries ids back to the window, and on Linux the body is `default`, a click. **Changed from my approach:** the click does not call "Show the question". It opens the conversation, whose card offers it. The dialog has already opened by itself when the card came.

*Correction 3: nobody is left with a card they cannot answer.*
- **(a) The app shows a card that main does not hold.** Main looks again first. If it still has none, the person reads, under the button: "Joyfillia's own window does not have this question. It may have been answered already; if not, try again in a moment." **This sentence is new and is the Owner's to give.** No approved sentence fit. It is in `i18n/en/approvals.ts` (`ownWindow.notThere`), marked "Proposed". A refused call and a missing bridge show the same sentence.
- **(b) The close box while a second card waits.** The close box answers "Don't allow" for the card shown. The window then shows the next card (a test pinned this; it passed when written, as it guards what was there). If the window is gone and a card still waits, "Show the question" opens it again with that card (tested).
- **(c) The app's main window minimised.** The dialog does not depend on it: it opens with no parent. "Show the question" restores the app's window.
- **On real Electron windows** (Linux, Xvfb with a window manager), with the real dialog page and real IPC from an app window, the stand-in door shown by name:
  - (a): `none`, after one look again;
  - a card arrives: the dialog opens and has focus, and the app was flashed;
  - (b): the close box answered deny, and the second card opened in the dialog (picture `/tmp/282-slice5-second-card.png` on the sandbox: "Frank asks to run a command", `rm -rf ~/Pictures`);
  - the dialog destroyed with card two waiting, then two presses at once: both `shown`, one bring-forward logged, and the dialog is back;
  - (c): the app window minimised (`isMinimized` true), a press: `shown`, the app is restored and the dialog has focus;
  - the dialog's own page has no `hermesDesktop` bridge.
  - **Not shown here:** the whole app; Windows' foreground rule; the taskbar flash on a real taskbar; a notification's click. These are for your Windows run.

*Tests of 275 (and older) that were replaced: old meaning → new.* Each was replaced in this same commit. None skipped.
- `socket-door.test.ts`:
  - "approval.respond answers once or deny, one card…" → "approval.respond is not on the list in any shape…".
  - "an Approval's yes runs in its conversation, by either road; a no runs nothing" → "no answer to a card leaves the window, by either road…".
  - Changed in place: the shapes test and the by-kind test now expect once, deny and an error answer to be refused; the beta-sends list lost its two `approval.respond` lines.
- `socket-relay.test.ts`:
  - "a stop, an Approval answer and another conversation's frames never wait" → "a stop, an answer to the engine's own request…", using a `secret` request.
  - "an Approval's yes in a conversation whose folder fails is refused like a turn…; a no always passes" → "from the window, no answer to a card reaches the engine by either road, yes or no; the window is told so and main asks nothing".
  - "a yes for a conversation main keeps no record of…" → "a turn for…".
  - "a yes main cannot ask about…" → "a turn main cannot ask about…".
  - "a yes goes only for cards that wait in the conversation it names…" and "a yes whose card is missing from a list taken before it asks once more…" → deleted, with the window's yes they tested. What they guarded now lives in the door: `send` re-reads the card with `session.resume` and checks its fingerprint (door test "the door answers only a card it read itself…"), plus the new refusal test above.
  - "…at the limit; a no passes" → "…; an answer the engine waits for passes".
  - Changed in place: four tests now use a turn or a `secret` request in place of an approval.
- `approval.test.tsx` (the conversation's card):
  - "renders run/reject controls" → "says the card is answered in Joyfillia's own window and offers Show the question, never Run or Reject".
  - "answers … once … on Run", "answers … deny on Reject", "falls back to the approval.respond RPC…", "hands focus back…" and "leaves focus alone…" → "Show the question asks main to show its own window, with nothing in the call, and answers nothing", and "a left swipe answers nothing". The focus hand-back served an answer pressed here. A card now leaves only when the engine settles it.
  - "renders only Once and Deny for a Smart DENY owner override" → "offers no answer for a Smart DENY owner override either".
  - "renders only choices explicitly supplied…" → "offers no answer even for the choices the gateway event supplies".
  - "keeps a failed request in front and releases held Enter…", "drains exact cards with held Enter…" and "answers only the front live server request on each held Enter event" → "Enter, held Enter and Escape answer no card, by either road, and leave the draft alone".
  - The three "offers neither Always allow nor Allow this session" cases now expect Show the question.
- `approval.joybot.test.tsx`:
  - "offers only Approve and Decline" (a send, a folder change, a plugin's action, a publish) → "sends the Owner to Joyfillia's own window" for each.
  - "offers Run and Reject…" (the engine's own, another add-on, a quoted marker) → "does the same for…".
  - "answers once/deny when the Owner presses the matching button" → "answers nothing when the Owner presses Show the question, by either road".
- `approval.joybot-words.test.tsx`: "the card's two words for a send" (Approve, Decline) → "the card's words" (the line and the button).
- `tool-feed-chrome.test.tsx` and `tool-group.test.tsx`: the card stays visible and in the same place; they now find Show the question, not Run and Reject.
- `group-chat-parts.test.tsx`: "submits the clicked choice at once" (#91706) and "offers only Allow once and Deny" → "shows who asks and what, the bound notice, and no choice that answers", and "offers no choice either when no notice is bound".
- `group-turns.test.ts`:
  - "routes approvals through approval.respond with the session and choice" → "sends no answer to an approval from the room", once and deny.
  - "keeps pending prompts independent from mention attention…": the approval now leaves when the snapshot drops it, not on a deny from the room.
- `native-notifications.test.ts`: the six tests of `respondToApprovalAction` (once, the exact request, deny, unknown ids, no gateway, a gone runtime) → "nothing here answers a card from a notification". `use-desktop-integrations.test.tsx` adds that the old ids send nothing.
- `prompts.test.ts`: the four tests of the store's `answerApproval` (#55433's deadline, its retry, no retry, the live request answered without an RPC) → "nothing in the store answers a card".
- `hermes.test.tsx` (the plugin): the 14 tests of `answerApproval` (finding the card by its request number on the last line, the full wait, the first Agent's empty profile, the engine's own questions left alone, …) → "has no road of its own to the engine". Main's door now reads and checks the card itself.
- `useAnswers.test.tsx`: "answers every other card in the engine, as before" → "sends nothing for an Agent's request, yes or no".
- Approvals, Home and Inbox tests: answered as listed in my earlier slices' notes (Approve/Decline → Show the question; "when an answer does not take" → "when Joyfillia's own window does not have it"; held cards keep Approve and Decline).

*Tests written after the code, or green when written.*
- `AskedInOwnWindow.test.tsx` was written after the component. I broke the code on purpose (`notThere` only on `refused`), and a test failed.
- Close box (b) and the held-card tests passed when written: they guard what was there.
- Every other new test failed first, for the reason named.

*The window's record of a run.* `socket-door.window-sends.json` is the record of 30 November's run of every path. I took `approval.respond` out of it **by hand**, with a dated note in its "what" line. Nothing in the window sends it now, and the scan test requires every recorded name to have a sender. A new recorded run would replace the note.

*Checks, run in this session, 5 December 2026, Linux sandbox.*
- Engine check: prints nothing.
- `pnpm run typecheck`: exit 0.
- eslint on all 45 changed files: 0 errors. 5 warnings, all in old lines of `use-desktop-integrations.test.tsx`.
- Electron (approval, socket, api-door, local-gateway, launcher-line, visible-text, dev-cdp, notification): 25 files, 351 passed, 1 skipped (skipped before).
- `--project ui src/plugins/joybot`: 189 files, 2,319 passed.
- ui over `components/assistant-ui/tool`, `components/assistant-ui/thread`, `lib/keybinds`, `store`, `app/contrib/hooks`, `use-message-stream`, `plugins/hermes-bots`: 5,012 passed, 2 skipped, 8 failed. The 8 are in `active-route-config-writes`, `connections-new-chat-route` and `connections-route-scope`. They fail the same way on an untouched copy of this branch's head (`bbcb2a23ca`), here: a dial to a remote gateway that the sandbox refuses. Not from this change, and not in the baseline list. Worth a line in known issues if Windows passes them.
- The full `test:ui` run was not run (it closes a phase; for your run).

*Open, for you.*
- **The Owner's sentence** for case (a), above.
- **Two engine end-to-end specs** still click the old buttons: `e2e/core/interactive-prompts.spec.ts` (approval once and deny) and `e2e/core/webapp-gateway-attach.spec.ts`. They are in no Joyfillia check and were never in the baseline. I did not rewrite them blind: they now need to answer in the Approval window. A brief of their own if you want them.
- **The methods table** in `docs/engineering/the-main-socket-methods.md` (the `approval.respond` row, about line 134) still describes 275's once/deny. It is your record to update.
- **Leftovers that do nothing:** the engine's `notifications.native.approveAction`/`rejectAction` words (every locale) and the bots pane's `allowOnce`/`deny` labels are no longer shown. I left the engine's other locales alone.
- **Still open after 6, as before:** history holds, `groups.approve`, `clarify.respond` and `connection.respond` from the window; a click-through window drawn by Low; any program at Medium; a screen reader's "activate".

*What to measure on Windows.*
- From the app's console, `approval.respond` once and deny: refused, and the card still waits. Allow in the dialog runs it.
- "Show the question" from the card in a conversation, Home, Approvals, the Inbox and a room, with the app behind another program and minimised. Windows' foreground rule may only flash the taskbar.
- The close box with two cards waiting.
- A notification's click: it opens the conversation, it answers nothing, and it has no buttons.
- Case (a) on the real app: a card shown in the app after main has dropped it.

*Strategic questions.*
- **Today's problem:** solved for a local engine. No yes and no no leave the app's window by any road: the list refuses both, and no screen draws a button that sends one. The one place to answer is main's dialog, which every place can bring forward. A remote engine's cards cannot be answered (accepted).
- **Next change:** easier. Six answer handlers, the relay's yes judging and two `answerApproval`s are gone (1,695 lines out, 1,206 in, most of them tests). What is left is one owner (main's door), one small door to show it, and one notice component used in five places. Slice 6 builds only on what main reads.

**Review 302's should-fix: report, 5 December 2026.** Commit `f99ceae22f` on this branch. Slice 6 not started.

*Item 3 first, as it could stop the rest: `config.set approvals.mode smart` (measured; no code).*
- **Read.** Joyfillia's guard asks through a plugin rule (`guard.py`: `"action": "approve"`). The engine takes that through `request_tool_approval` → `_run_approval_gate` → `_human_decision(_ACTION_GATE, …)`, called without `smart`, so the default `False` holds (`tools/approval.py:1155`, `:917`). The engine's own pattern cards (`check_all_command_guards`, `:1322`) and `execute_code` (`:1413`) pass `smart=approval_mode == "smart"`.
- **Run on the scratch engine.** Current add-on (161). A stand-in guardian model that always says APPROVE. The mode was set through the window's own road (`config.set`).

| Mode | Card | Card shown | Guardian asked | Command ran |
|---|---|---|---|---|
| manual | the engine's `rm -rf` (pattern) | yes | 0 | no |
| manual | guard: a send outside | yes, "JoyBot: sending outside" | 0 | no |
| smart | the engine's `rm -rf` (pattern) | **no** | 1 | **yes, the folder was deleted** |
| smart | guard: a send outside | yes, "JoyBot: sending outside" | 0 | no |

- **Answer to your question: no.** A card raised by Joyfillia's guard does not go through smart mode, so this is not a road to a yes on a guard card. I did not stop.
- **But for your decision, it is a road to a yes without the person:** a window driven from Low can switch the mode to smart (on the list since 30 November, "Asks first: carefully or smartly"). The engine's own model may then say yes to the engine's own dangerous-command cards, and the person sees no card. Not new in 282. Closing it would need a decision: for example, the mode set only through a door of main's own, as with "Show the question", and not from the window's socket. I wrote no code for it.

*Item 1: the Approval window's parent* (`approval-window.ts` `approvalWindowOptions`, `main.ts`, both with `JOYBOT:` comments).
- My last report was wrong. It said the window opens with no parent, but main passed the app's main window; my harness had used its own parentless `open`.
- It is now owned by no window. `approvalWindowOptions` no longer takes a parent at all, so main cannot pass one.
- **Tests:** the options have no `parent`, keep their own taskbar button (`skipTaskbar` not set) and are not always on top. Main's `open` names no parent; this test failed first.
- **What keeps it findable:** its own taskbar button titled "Joyfillia"; the focus when it opens and at each "Show the question"; the app's taskbar flash.
- **Change from what was approved, listed:** the brief's constraints said "with the app's window as parent and not modal". Now it has no parent. So it no longer always sits over the app's window: clicking the app can cover it, and "Show the question" brings it back. It also no longer goes away when the app is minimised or hidden in the tray, which is the point. "Not always on top" is unchanged: the review of slice 3d set option 1 aside, and the drawing does not ask for it.

*Item 2: a dialog page that fails to load or hangs* (`approval-window.ts`, `approval-words.ts`, `main.ts`).
- **The new rule:**
  - A page that has not shown its card within 5 s is loaded once more.
  - So is a page that does not answer main's question at a press within 2 s. Every `executeJavaScript` now has that limit, which also closes review 301's finding 6. The press is not answered.
  - Before loading again, main ends the page's process (`forcefullyCrashRenderer`). On real Electron, a hung page did not load again in its own process. Main loads once the process is gone, or after half a second.
  - If it fails again: the window goes, nothing is answered, and the card still waits. Main tells the person in a message box of its own.
  - The window does not reopen by itself for that card, which would only fail again. "Show the question" gives it one more try. A new card opens as usual.
- **Words, the Owner's to give.** The sentence in the box: "Joyfillia could not show the question in its own window. Nothing was allowed. Try "Show the question" again." (`approval-words.ts` `PAGE_NOT_SHOWN`, marked "Proposed"). Its one button: "OK". The title is "Joyfillia". No approved sentence fit.
- **Tests, all of which failed first:**
  - a page that does not show its card: reloaded at 5 s in a new process, then the person is told, nothing answered; the same card is not reopened by the door; "Show the question" tries again;
  - a page in time is never reloaded;
  - a new card after a failed one opens;
  - a page that hangs at an allow: no answer, reloaded at 2 s in a new process, then the person is told.
- **On real Electron windows** (Linux, Xvfb with a window manager, the real dialog page, `approvalWindowOptions` as main uses it):
  - The window opened with parent `none`. With the app minimised, the dialog stayed visible.
  - A page made to hang (a script that never ends), then Alt+A: no answer. At 2 s, "the page did not answer: loading it once more". Then the page showed the card again (`rm -rf ~/a` read back from the page). Picture: `/tmp/282-r302-after-hang.png` on the sandbox.
  - A page address that does not exist: reloaded at 5 s, then at 10 s the window went and the person was told. The same card again opened nothing.
  - The message box itself was not shown (a stand-in `tell`).

*Item 4: "Show the question", then a press within a second.*
- When it brings forward a window that was not in front, the window's second now starts again, whether or not Electron reports the focus. Before, a window that lost the focus without the event kept its old second.
- **Tests:**
  - "Show the question" from behind, then Allow and Escape at once: both refused; a second later Allow is heard. This passed before the change, because the focus event already restarts the second.
  - The window not given the focus (Windows may only flash): no press is heard until it has the focus for a second. This failed first.
- A window already in front is not restarted, on purpose: a call every second would otherwise stop every answer.

*Item 5:* `docs/engineering/the-main-socket-methods.md`. The `approval.respond` row now says it has no window caller since 282: only main's door sends it, and the window is refused in every shape. The `approval.pending` row loses Joyfillia's deleted caller. Both say they were edited by hand, not scanned again.

*Checks, run today, Linux:*
- `pnpm run typecheck`: exit 0.
- eslint on the four files: 0 errors, 0 warnings.
- Electron (approval, socket, api-door, local-gateway, launcher-line, visible-text, dev-cdp, notification): 357 passed, 1 skipped (skipped before).
- Engine check: prints nothing.
- No file under `src/` changed in this round, so the ui tests were not run again.

*Open, for you:*
- The `smart` decision (item 3).
- The two sentences for the Owner: `PAGE_NOT_SHOWN` with "OK", and `ownWindow.notThere`.
- On Windows: the window with the app minimised and in the tray; its taskbar button; the message box.

*Strategic questions.*
- **Today's problem:** a card can no longer vanish with the app's window, and a broken or hung page no longer leaves a card nobody can answer: one new try, then the person is told.
- **Next change:** easier. All of the window's questions to the page go through one call with one limit (`ask`), and every failure goes through one place (`broken`). The window's owner is fixed in its options, not in main.

**Slice 6: report, 6 December 2026.** Commit `abb48bfc31` on this branch, with `main` merged first (a fast-forward to `b343a665dd`). Tier 3, turn-based. Built on the Owner's yes of 6 December (ledger, items 6, 9 and 10).

*6a, the mascot.*
- `src/plugins/joybot/faces.ts` (new): the face rule moved out of `agents.ts` unchanged (`isMascot`, `mascotFor`, `assignFaces`), so main can read it, as it reads `agentName.ts`. Its only imports are `agentName` and the mascot names. `agents.ts` imports it and still exports `assignFaces` and `mascotFor`. One new function, `faceInList(id, profiles)`: the face from `profiles.list` (`ui_meta.joybot.mascot`, no two alike).
- `scripts/approval-dialog-build.mjs` `drawMascots`: draws each mascot's `SMALL` art to `approval-dialog/mascots/<name>.svg` with the app's own `react-dom/server`. Called by `bundleApprovalDialog`. No new dependency.
- The page: `<img id="mascot">` next to the initial. `dialog.ts` sets `mascots/<name>.svg` only for a name on the fixed list; any other name, or none, shows the initial. `approval-words.ts` checks the list too.
- **The policy: `img-src 'none'` became `img-src 'self'`.** This needs its own review.

*6b, "Working in …".*
- `approval-words.ts` `workingLine`: the four forms the Owner gave. Each name is cut at 60 signs with "…". The page shows the line as text, every hidden sign boxed, on one line (CSS ellipsis past the width).
- Where the words come from, all on main's side:
  - the title: `session.active_list` on main's own connection, the row whose `id` is the card's session;
  - the place: the folder the relay recorded and judged for that conversation (new `socket-relay.ts` `keptFolder`), matched against the add-on's Workspaces (new `work-folders.ts` `placeOf`; a copy in `.worktrees` counts as its Workspace; an Agent's own folder gives "its own folder").
- The door's `agentOf` became `whoOf` (name, face, title, place). The window's `nameOf` became `whoOf`. `main.ts` wires `placeOf` with a `JOYBOT:` comment.
- **The place waits at most 1.5 s** (`PLACE_MS`), then there is no line. I found this while reading the diff: the add-on's list alone may take 5 s, and the window counts a page that shows nothing for 5 s (`LOAD_MS`) as broken. A test covers it.
- `tsconfig.electron.json` lists `faces.ts` and `names.ts`, as it lists `agentName.ts` (`JOYBOT:` comment).
- `PAGE_NOT_SHOWN`'s comment now says the Owner approved it. The plugin's `ownWindow.notThere` still says "Proposed": that file is outside this slice's scope, so I left it.

*Tests changed (none deleted):*
- `approval-door.test.ts`, "the Agent a card belongs to is named …": `agentOf(card)` → `(await whoOf(card)).name`. Same meaning.
- `approval-door.test.ts`, "the Chief of Staff is "Stella" even when the list … cannot be read": the same through `whoOf`. Added: no face and no line when the list cannot be read.
- `approval-window.test.ts`, the set-up: `nameOf: 'Frank'` → `whoOf` with a whole Who. The first window test now also checks `mascot` and `working`.
- `dialog.test.ts`, "markup in a card is shown, never run": `img, b` counted 0 in the page → `img:not(#mascot), b` counts 0, and the mascot slot has no `src`. The page now has one image of its own.
- `dialog.test.ts`, the policy test: `img-src` `'none'` → `'self'`, with the reason and the measurement below in its comment.
- The door's stand-in engine now gives titles and `ui_meta`. `YES` has `placeOf: null`.

*New tests (each failed first):*
- faces: the module's imports; one rule shared with `agents.ts`; `faceInList`; `isMascot` refuses `Frank`, `../frank`, `frank.svg`.
- words: the four forms, plus no line for a title with no place or for an own folder with no title; the cut at 60 (an emoji counts as one sign); a mascot only from the list.
- page: the drawing for a listed name, the initial for every other; the line boxes U+202E; no line when main gives none.
- build: eight files, each `<svg xmlns=…>`, with no script, foreignObject, image, use, a, style, `on…=`, href, javascript: or @import, and every `url(` pointing inside the file.
- door: name, face, title and place come from main's reads, never the window's frame (the frame names "Mallory", a title, a cwd and a mascot); a title that is not text gives none; a slow place gives no place within the limit.
- relay `keptFolder`; work-folders `placeOf` (Workspace, copy, own folder, other folder, unreadable list, a name that is not text).
- The 1.5 s test was written in the same step as its code, so I did not see it fail first.
- The first run of the words tests ran in the background and its output was lost. They passed on the next run, after the code was in.

*Checks, run today on Linux:*
- Typecheck: exit 0.
- eslint on the 19 changed files: no output.
- The electron tests (approval-words, approval-door, approval-window, dialog, work-folders, socket-relay, socket-door, the build script): 275 passed. The door's file alone again after the limit: 55 passed.
- `--project ui src/plugins/joybot`: 190 files, 2324 passed.
- Engine check: prints nothing.
- The commit hook's lint passed.

*Run in real Electron* (Xvfb, the real page built by `bundleApprovalDialog`, `approvalWindowOptions` and `guardDialog`, a stand-in `whoOf`). Pictures: `/tmp/slice6-frank.png`, `/tmp/slice6-initial.png`, `/tmp/slice6-long.png` in the cloud sandbox.
- Frank, mascot `frank`: the drawing loaded; "Working in Launch week, on the pricing page"; one line. It matches JF-31.
- Zed, mascot `nobody`: no `src`, the initial "Z"; "Working in its own folder, on notes".
- Teta, with a 70-sign Workspace name and a title holding U+202E: the name is cut with "…", the sign is boxed, and the line stays one line.
- **Images tried from the page itself:**
  - a `data:` SVG: refused (a policy violation, `img-src`);
  - an `http://127.0.0.1` SVG: refused;
  - `mascots/stella.svg`: loaded;
  - `file:///tmp/…/elsewhere.svg`, outside the page's folder: **loaded**.

*Finding for the policy review: on a `file:` page, `'self'` is every `file:` address.* Chromium counts every `file:` address as the page's own. So `img-src 'self'` lets the page load an image from any local path. On Windows that may include a network share (`file://server/…`), which can leak the person's sign-in hash. I could not measure that here.
- Today nothing can reach it. Only the page's own script sets an image, from the fixed list of names, and every card text goes in as text, never markup.
- It is not new to this slice: `script-src 'self'` and `style-src 'self'` already have the same breadth.
- My approach said "an image from anywhere else is refused by the policy". That is true for every place except other `file:` paths.
- **Proposed fix (not built: it is outside this slice's scope, and brief 303 touches `approval-window.ts`):** in `guardDialog`, a request filter on the dialog's own session (`webRequest.onBeforeRequest`) that cancels every address outside the page's folder. That covers script, style and image at once.

*Choices for you to check:*
- A title with no known place shows no line. The Owner's forms do not cover it.
- With the list of Agents unreadable, no face is guessed: the initial is shown.
- The face in the window comes from `ui_meta` in `profiles.list`. The app's screens also use a recent look kept only in the app (`hermes.tsx`, `looks[name].mascot`), so a face chosen a moment ago may not be in the window yet. Main cannot read that look.
- A conversation main never recorded has no place, so no line. Examples: one opened in no window, or one opened before the app started. Main reads its folder only on a yes (`mayRun`), and the line is drawn before that.

*Strategic questions.*
- **Today's problem:** the window now shows who asks the way the app does (the same face, from the same rule) and where they work, from main's reads only. It closes the two JF-31 gaps.
- **Next change:** easier. The face rule has one owner (`faces.ts`) for both sides. Where a conversation works has one reader (`keptFolder` and `placeOf`). The page's images are built, not hand-copied, so a new mascot reaches the window with no change here. Harder in one way: the dialog's `'self'` policy should get the request filter above before the page loads anything more.

**Slice 6, the request filter: report, 6 December 2026.** Commit `0f343abbe2`, built on the branch after `main` was merged (`90fff10a45`). Built on the orchestrator's decision of 6 December on the `file:` finding.

*What changed.*
- `approval-window.ts`, inside `guardDialog`: the window's own session (`webRequest.onBeforeRequest`) cancels every request except a `file:` address inside the page's folder. The check is the new `insideDialogFolder(address, folder)`, next to the guard. It never rejects; any doubt is a no.
  1. As text, before the disk is touched, so a share is never reached: `file:` only; no host (`file://server/…`); no `//` form; no escaped `/` or `\` (`%2F`, `%5C`); `..` and `%2e%2e` resolved. On Windows also: a drive path only, no second colon (a stream), no device name (`con`, `nul.svg`, `com1`), case as Windows reads it. The path must be inside the folder, not the folder itself.
  2. Only then both real paths, so a link inside the folder that leads out is refused. A file that is not there is refused.
- `guardDialog` takes the folder as a third argument. The one caller in `main.ts` passes `path.join(APP_ROOT, 'dist', 'approval-dialog')`, the folder `page` is in (`JOYBOT:` comment). Nothing else in `main.ts` changed.
- `approvals.ts` (plugin i18n): `ownWindow.notThere` now says the Owner approved it (ledger, item 9). Only that line.

*What the page legitimately loads, pinned* (`approval-dialog-build.test.mjs`, the page built in full by `bundleApprovalDialog`):
- the built folder holds exactly `index.html`, `dialog.css`, `dialog.js`, `mascots/` and the eight `mascots/<name>.svg`;
- `index.html` names only `dialog.css` and `dialog.js`;
- every `url(` in `dialog.css` is a `data:font/` (the fonts are inside the style), with no `@import`;
- `dialog.js` makes one address, `` `mascots/ ``, and names no scheme.
- The real run below saw the same: `index.html`, `dialog.js`, `dialog.css`, and the mascots shown. The fonts made no request.

*Tests (each failed first: 4 failed before the code, 44 passed after):*
- New, this system: the page's four kinds of file load. Refused: an image, a script and a style from a folder beside it; a file above it; `..` plain, in a sub-folder, `%2e%2e` and `%2E%2E`; `..%2F` and `..%5C`; a link to a file outside; a junction to a folder outside; four share shapes; the folder itself, with and without `/`; a missing file; `https`, `http`, `ws`, `data:`, `blob:`, `devtools:`, `about:blank`, text that is no address, and nothing.
- New, Windows rules on every machine (a stand-in for the disk): a mascot and `c:/PROGRAM FILES/…/Dialog.JS` pass. Refused: another drive, a folder named like the page's (`approval-dialog-other`), `..`, `%2e%2e`, `..%5C`, a share by host, `////`, `%5C%5C`, `localhost` to another place, `\\?\` escaped, a stream, `con`. **The disk was asked for none of those.** A link out, as the disk reports it, is refused by its real path.
- New: the guard hands each request to the filter and cancels on doubt (a URL that is not text).
- Changed: "the dialog's page may not go anywhere, open anything or be given any permission" now passes the folder and a stand-in `webRequest`. Its assertions are the same: navigation, a new window and every permission are still refused.
- Changed: the `main.ts` wiring test's `guardDialog(…)` pattern now includes the folder. Added: `page` is `index.html` in that same folder.

*Real Electron* (Xvfb, the real page built by `bundleApprovalDialog`, the real `guardDialog` on the dialog's partition, every request logged as it was answered). The log is in `/tmp/slice6-filter-run.txt` in the cloud sandbox; the picture is `/tmp/slice6-filter-frank.png`.

| From the page | Before the filter | Now |
|---|---|---|
| `data:` image | refused (policy) | refused (policy) |
| `http://127.0.0.1` image | refused | refused |
| `mascots/stella.svg` | loaded | loaded |
| `file:` image from another folder | **loaded** | **refused** (request cancelled) |

Also refused now:
- a script from another folder (refused, never ran) and a style from another folder;
- `../../../` and `%2e%2e/…` out of the page (Chromium resolved both before the filter; the filter cancelled them);
- `file://server/share/x.svg` and `file:////server/share/x.svg`.

As before, a navigation to another file stays refused (the page stayed on `index.html`), and `window.open` is refused. A `fetch` of the page's own `dialog.css` is refused by the policy (`connect-src 'none'`): the filter never saw it.

The three cards (Frank, the initial "Z", the long line) show as in the first slice 6 run. The fonts and the mascot still load.

*Not measured here, for your Windows run:*
- A real `\\server\share` address. Here it is cancelled by its text before the disk is read, so no network call is made.
- **A packaged build.** There the folder is `…\resources\app.asar\dist\approval-dialog`; `dist/**` is unpacked (`electron-builder.config.cjs`). The filter compares the real paths of the folder and of the file with Electron's own `fs.promises.realpath`, which knows asar. I could not run it on a packaged build here. If that real path fails, the page does not load: the window then says `PAGE_NOT_SHOWN` and nothing is allowed. That fails safe, but it would be visible.

*Checks, run today on Linux:*
- Typecheck: exit 0.
- eslint on the five changed files: no output.
- approval-window, approval-door, the page and the build script: 124 passed.
- The commit hook's lint passed.
- Engine check: prints nothing.
- The plugin's screen tests were not run again: its one change is a comment, and its i18n folder has no tests of its own. The typecheck covered it.

*Strategic questions.*
- **Today's problem:** the page can load only its own files, whatever its policy says about `file:`. The breadth of `'self'` on a `file:` page is closed for images, scripts and styles at once.
- **Next change:** easier. The rule has one owner (`insideDialogFolder`), tested on both systems' path rules. The list of what the page loads is pinned, so a new file the page needs fails a test until it is named.

**Slice 6, review 306's should-fix: report, 6 December 2026.** Commit `c75758ebe8`, then `main` merged (`16b1ccc3a3`; only records came in). Each item had a test that failed first.

*1. A slow engine read no longer costs the card* (`approval-door.ts`).
- `whoOf` is now limited as a whole: `WHO_MS`, 1.5 s, raced against the reads (now `readWho`). Past it, the Agent's name alone (`nameFromId`, `shownName`): no face (the page shows the initial), no place, no title. Nothing read late is ever shown.
- The place keeps a limit of its own inside: `PLACE_MS`, now 1 s. A slow place costs only the line, not the face.
- Tests:
  - each read hanging in turn, with a short limit: `profiles.list`, `session.active_list`, and a connection that never opens. Each gives the name alone in under 1 s, even though `placeOf` answered at once.
  - with the default limits: the place hanging gives the face and the title, no place, in under 1.5 s. Then `session.active_list` hanging gives the name alone in 1.4 to 2.5 s, well inside the window's 5 s.
- When the name alone is shown, it is the id written as a name. An Agent the Owner renamed shows as its id until the engine answers in time. It is the same as when the list cannot be read.

*2. The rules that survived a loosening are now pinned, each alone* (`approval-window.ts`).
- The address's text rules are one function, `refusedAsText`, which `insideDialogFolder` calls first. Each rule returns its own reason, and a test checks each reason: `not a file address`, `a host`, `the // form`, `an escaped slash`.
- `guardDialog` takes its check as an argument (`insideDialogFolder` by default; `main.ts` unchanged). A test gives it a check that throws, for the page's own file, which the real check allows: the request is cancelled.
- The same chain no longer leaves a throwing callback unhandled (finding 4). A test listens for unhandled rejections.
- **I removed each of the five rules in turn**, the four text rules and the cancel-on-throw: each removal failed one test (44 of 45 passing). Restored after.

*3. The smaller notes.*
- **Device names:** `conin$`, `conout$` and `clock$` are added. The name is read on its part before the first dot with the spaces after it dropped, as Windows does. The Windows test now refuses 16 more names (`CON`, `prn.svg`, `com¹.js`, `CONIN$.svg`, `clock$`, `nul .svg`, `con.`, `aux .x.y`, …) without reading the disk.
- **A mascot that fails to load** shows the initial (`dialog.ts`, the image's `error`). Only for this card's own drawing: a late failure of an earlier card's drawing changes nothing (tested). On real Electron, with `teta.svg` removed from the built page, the filter cancelled the request and the card showed "T". The filter's rows were as before. Picture: `/tmp/slice6-mascot-missing.png` in the cloud sandbox.
- **The unquoted title: nothing changed.** "Working in {Workspace}, on {conversation}" is the Owner's sentence; quote marks would change his words, so that is his to give (one line in `workingLine`). What holds today:
  - the line is its own element under the name, and the name comes from `profiles.list`;
  - each name in the line is cut at 60 characters, and hidden characters are boxed;
  - a title that reads ", on …" or "Stella asks …" can only make that one line read oddly. The card's title, the name and the command are separate elements, filled by main.
- **A right-to-left name: nothing changed.** Every explicit direction mark (U+202A–E, U+2066–9, U+200E–F) is boxed, so it cannot act. What is left is the ordinary reordering a strong right-to-left letter does to its neighbours. That stays inside `#working`, a block of its own, and cannot reach the name, the title or the command.
  - Isolating each name inside the line would need the words to carry the names apart from the sentence: a change to `approval-words.ts` and the page. I can build it if you want; I judged it not needed.
- Not changed:
  - a folder listed in two Workspaces shows the first in the list (finding 6);
  - an app folder on a share gets no window (finding 2: it fails safe);
  - the packaged run is yours (finding 2).

*Checks, run today on Linux, before the merge of `main` (only records came in):*
- Typecheck: exit 0. eslint on the six changed files: no output. The commit hook's lint passed.
- Electron tests (approval-words, approval-door, approval-window, the page, work-folders, socket-relay, socket-door, debugging-door, the build script): 298 passed.
- Engine check: prints nothing.
- Nothing under `src/` changed since the last screen-test run (2324 passed after the merge of 303), so it was not run again.

## Verification

(The orchestrator writes this: what was run, the result, the date.)


**Slices 0 and 1, 30 November 2026, the orchestrator, on the Owner's computer** (the Report is on the worker's branch; this is written on `main` before the merge).

- **First look, head `4948f42f9e4`:** the five test files: 109 passed, 9 skipped; lint and the electron types clean. On the second app the door logged `could not look at a session` when a card of an Agent that is not the first one came: main never saw the card. Sent back (1).
- **After the fix, head `30773f21561`** (main-process bundle rebuilt from it, the second app with its own data folder): a card raised in Frank's Session at "Asks first" (a recursive delete). `desktop.log`, by kind only: `watching a session (1 watched)`, `a card waits (1 waiting)`; "Run" pressed in the window; `a card ended (0 waiting)`, `stopped watching a session (0 watched)`. The folder was gone from the disk; a further message in the same Session was answered.
- **Not run by me after the fix:** the test files and types again (the builder's report: 121 passed, clean); no hosted run (GitHub's billing, known issues). **Not walked:** a card of the first Agent, two cards at once, the engine stopped while a card waits, a reload of the window while a card waits.
- **Next:** review 288 by another model; then the merge of slices 0 and 1. Slice 2 on waits for the Owner's answers.

30 November 2026, the orchestrator, after re-review 290's two fixes (`e86d991665`). All on the Owner's computer.

- **The diff since `914140b69c` read:** `approval-door.ts`, its test, `main.ts` (47 lines) and the brief. The connector has no start function any more; main tells it what the window's own start found, at the window's two dials; the door closes on the fence the window's start obeys. Three older tests were replaced by tests of the new shape (the connector that started engines is gone, so its test is); none skipped. No dependency, no `console`, no key.
- **Tests on the head merged with `main` (local merge, `main` with 279 in it):** the five electron files: 139 passed, 9 skipped; `--project ui src/api`: 223 passed; `eslint` on the three files: exit 0; `pnpm run typecheck`: exit 0; the engine check prints nothing.
- **The real app** (the second app, built from that merge). In Frank's own chat a command that deletes a folder raised a card: the log says `a card waits (1 waiting)`. I stopped the second app's engine by its process ids with the card waiting:
  - `lost the engine: its cards are no longer shown (0 waiting)`, then `could not reach the engine: no engine running` four times in nine seconds. The door started nothing.
  - The start that followed was the app's own: two of the window's calls failed, the log says `forgot stale canonical endpoint for primary "default"; re-ensuring`, and twelve seconds later `gateway is ready`.
  - No `the engine is back` line was written. A second card raised after the restart was logged (`a card waits (1 waiting)`), and my Reject on it as `a card ended (0 waiting)`. So the door reads again after a restart; it does not say so in the log. Small, for slice 2's builder.
  - The Owner's own app and its engine were not touched.
- **Not walked:** a failed first read on the real app (the test holds it), a card of the first Agent, two cards at once, the quit with a card waiting.
- **Merged to `main`: slices 0 and 1.** Nothing calls the door's `answer` yet; the window answers as before. `electron/approval-door` is added to the hosted workflow's list (no hosted run starts: GitHub's billing, known issues). Slice 2 on waits for the Owner's answers.

- **Slice 2, 5 December 2026, the orchestrator, `9d76075aaf` merged with `main` (tree `e1daf4365e5`), on Windows:** ui 2,500 passed; typecheck 0; eslint 0 on 15 files; engine untouched; electron 185 passed, 6 failed, all `approval-window.test.ts`, `File URL path must be absolute` (the test's address, not the window). By hand on the second app: a recursive delete at "Asks first" opened the window, drawn like JF-31 (picture `282-dialog.png`); "Don't allow" by a real mouse press answered deny, the window closed, the folder stayed. Fault: the command shown is the launcher's whole line, not what the Agent typed. **Send-back 1.** Not merged.
- **Slice 2, send-back 1 checked and merged, 5 December 2026.** The branch head `0bf29bbf2fc` merged with `main` (`44485285192`), on Windows: electron (the Approval files, the door, the relay, `launcher-line`, `visible-text`, the gateway) 205 passed, 9 skipped (the 6 that failed now pass); ui 2,516 passed, 2 failed under load (`socket-door-group-sync.test.ts`, `Vault.test.tsx`), each passes alone with the second app closed; typecheck 0; eslint 0 on 17 files; the engine untouched; the diff read for keys, packages, skipped tests.
- **By hand on the second app, that build:** `rm -rf cake-check-282` at "Asks first" in a Session of "Evening cakes": the window shows `$ rm -rf cake-check-282` under "The command, as Default wrote it" (picture `282-win2.png`); "Show the whole command" opens the launcher's line under "The whole command, as it runs"; "Allow this once" pressed by a real mouse: `an allow from the window was not taken`, nothing ran; "Don't allow": `the window answered deny (button)`, `answered deny (0 waiting)`, the window closed, the folder unchanged.
- **One fault, for slice 3:** the window names the Chief of Staff "Default"; the app's screens call them "Stella" (`asChiefOfStaff` in `agents.ts`). In known issues.
- **Slice 3 (3a the name, 3b Allow and Alt+A, 3d the window in front), 5 December 2026, the orchestrator.** First run, `db28786230` merged with `main`, on Windows: electron 222 passed; ui 2,520; typecheck 0; eslint 0. By hand, the window driven over CDP and put in front with `SetForegroundWindow`: "Stella asks to run a command"; behind other windows an Allow is refused with "Nothing was allowed: this window was not in front…" (Chromium does mark the covered page hidden on Windows); in front, Allow reaches the door and the stand-in answers "still setting up"; Escape refuses. **Found:** two `the window answered allow (button)` lines that no click of mine made (15:15:57 and 15:16:00). Sent back.
- **Send-back 1 answered (`99b1d91616`):** not reproduced by the builder; every road from the page to a yes without a pointer press closed (keyboard, script, accessibility invoke, a left-over click; main sees the press itself). My run of the branch head `320b47a991` merged with `main`, on Windows: electron 229 passed, 9 skipped; ui 2,520 of 2,520; typecheck 0; eslint 0 on 13 files; the engine untouched; the diff read. By hand on one card, in this order: the window put in front and left 6 s (nothing); a screenshot over CDP (nothing); Alt+A (`answered allow (Alt+A)`, `refused: still setting up`); 8 s idle (nothing); a click on Allow (`answered allow (button)`, `refused: still setting up`); 8 s idle (nothing); Escape (`answered deny (Escape)`, `0 waiting`). The two unpressed allows were not explained and did not come again. **Merged, 5 December 2026: no yes can leave the window yet** (`main.ts` gives the door a check that always answers "still setting up"; 3c wires the real one after brief 275 part B).
- **Not run:** a real keyboard and mouse, AltGr, touch, a screen reader. **Owed before 3c:** a review of slices 2 and 3 by another model.
- **Slices 3e and 3c (Allow made real), 5 December 2026, the orchestrator.** Reviews by another model: 300 (the window; pass with should-fix, answered by 3e) and 301 (3e and 3c; pass with should-fix, answered in `69f907826c`). My run of `69f907826c` merged with `main` (`388b78cd227`), on Windows: electron (the Approval files, the door, the relay, `launcher-line`, `visible-text`, the gateway) 271 passed, 9 skipped; ui 2,555 of 2,555; typecheck 0; eslint 0 on 13 files; the engine untouched; the diff read for keys, packages, skipped tests.
- **By hand on the second app** (the window driven over the development debugging port, so with `JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING=1`; every yes logged `an allow with a debugging port open (development)`): a click on Allow: `answered once`, the folder `allow-check-3` deleted (on `7c8cdc1c8c` also by Alt+A, `allow-check-2`); a 70-name command: Allow off with "More below. Scroll to the end of the command to allow it.", Alt+A `refused: the command was not shown to its end`; on the last build Allow comes on only when the card is scrolled so the box is whole in view and the box is read to its end; the Workspace's folder swapped while the card waited: `an allow was refused: the folder`, with "A conversation can only work in a Workspace's own folder…" on the card; without the variable: a click and Alt+A both `refused: a debugging port is open`, Escape still refuses. Pictures `282-final.png`, `282-final-long2.png`.
- **Not run:** a real keyboard and mouse, AltGr, touch, zoom, a screen reader; a card the add-on cut; a packaged build. **Merged, 5 December 2026.** The app's own window can still send a yes through the relay (judged like a turn): closing that road is this brief's next slices.
- **My rig, not the product:** the second app started straight from the test script fails with "no folder the engine could be started in safely" (three times); started on its own it comes up.
- **Slices 4a, 4 and 5 (only Joyfillia's own window answers), 5 December 2026, the orchestrator.** Review 302 by another model: pass with should-fix (no road from the app's window to a yes), answered in `f99ceae22f`. My run of `4d0f2eed3e` merged with `main` (`ba732872e9b`), on Windows: electron (the Approval files, the door, the relay, `visible-text`, `launcher-line`, the gateway, `work-folders`) 309 passed, 9 skipped; ui over `src/api`, `src/plugins`, `src/components/assistant-ui`, `src/store`, `src/app/contrib`, `src/app/session/hooks`, `src/lib/keybinds`: 9,192 passed, 18 failed in 5 files of the engine's remote-connection tests; the same 18 fail on `main` (`3a90b5f722d`) run alone, so not from this change; typecheck 0; eslint 0 errors on 44 files; the engine untouched; the diff read for keys, packages, skipped or deleted tests.
- **By hand on the second app, that build:** a recursive delete in a Session of "Evening cakes" raised a card. The conversation's card shows "Joyfillia asks you in its own window." and one button, "Show the question"; no Run or Reject. From the app's window, `approval.respond` with the card's real id, `once` and `deny`: both answered "Joyfillia does not allow this from its window." (`refused approval.respond (not on the list)`), the card still waiting. "Show the question": `the window was brought forward`. The app's window minimised: the Approval window stays on screen (it has no owner window); "Show the question" restores the app and the Approval window is in front. Allow by a click: `answered once`, the folder deleted, the app's card gone. A second card refused with Escape. Picture `282-s5-card.png`.
- **Not seen:** the notice on Home, Approvals and in a group chat (with a card waiting, Home and the Inbox showed no answer button at all; the Inbox showed "Stella is waiting for you." with "Open conversation"); the close box with two cards; a notification's click; the message box after a page that fails twice; a card the app shows and main does not hold; the tray. **Merged, 5 December 2026.** Slice 6 waits for the Owner's sentences.
- **Slice 6 (the mascot, "Working in …", the request filter), 6 December 2026, the orchestrator.** Sent back once (a `file:` page counts every `file:` address as its own: main now cancels every request of the window's session outside the page's folder). Review 306 by another model: pass with should-fix, answered in `9e8ee870007`. My run of that head merged with `main` (`a7d17bec86e`), on Windows: electron (the Approval files, the door, the relay, `visible-text`, `launcher-line`, the gateway, `work-folders`, `debugging-door`) 339 passed, 9 skipped; ui `src/api`, `src/plugins/joybot` 2,549 of 2,549; typecheck 0; eslint 0 on 17 files; the engine untouched; the diff read for keys, packages, skipped tests (`tsconfig.electron.json` gains two files of the plugin, no rule loosened).
- **By hand on the second app:** a recursive delete in a Session of "Evening cakes": the window shows Stella's mascot (`mascots/stella.svg`) and "Working in Evening cakes, on Build tiny cake shop website" (picture `docs/process/daily/2026-12-06-282-slice6.png`). From the window's page, on the build before the last fix: `mascots/frank.svg` loaded; an image by `file:` from another folder, by `..`, by `%2f`-escaped `..`, by a share-shaped address, a `data:` image and a web address were each refused. On the last build: Allow by a click, `answered once`, the folder deleted.
- **Not run:** a real packaged build (the filter reads real paths inside the app's archive: if that fails there, the window does not load and nothing can be allowed); a slow engine read on the real app; an unknown mascot; a long or right-to-left name. **Merged, 6 December 2026. Brief 282 is done.**
