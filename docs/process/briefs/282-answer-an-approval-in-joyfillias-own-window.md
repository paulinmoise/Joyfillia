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

(The worker writes this: files, order of slices, risks, the check.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)


**Slices 0 and 1, 30 November 2026, the orchestrator, on the Owner's computer** (the Report is on the worker's branch; this is written on `main` before the merge).

- **First look, head `4948f42f9e4`:** the five test files: 109 passed, 9 skipped; lint and the electron types clean. On the second app the door logged `could not look at a session` when a card of an Agent that is not the first one came: main never saw the card. Sent back (1).
- **After the fix, head `30773f21561`** (main-process bundle rebuilt from it, the second app with its own data folder): a card raised in Frank's Session at "Asks first" (a recursive delete). `desktop.log`, by kind only: `watching a session (1 watched)`, `a card waits (1 waiting)`; "Run" pressed in the window; `a card ended (0 waiting)`, `stopped watching a session (0 watched)`. The folder was gone from the disk; a further message in the same Session was answered.
- **Not run by me after the fix:** the test files and types again (the builder's report: 121 passed, clean); no hosted run (GitHub's billing, known issues). **Not walked:** a card of the first Agent, two cards at once, the engine stopped while a card waits, a reload of the window while a card waits.
- **Next:** review 288 by another model; then the merge of slices 0 and 1. Slice 2 on waits for the Owner's answers.

