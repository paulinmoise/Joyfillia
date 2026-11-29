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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
