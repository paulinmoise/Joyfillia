# 312: review of the terminal taking typing only from a person (brief 308, slices 0 to 4)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a change to shell access from the app's window
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/308-approach-the-terminal-takes-typing-o-r4gi` at `91d3c461b0` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

The app's window can open the Owner's own terminal and write to it (`hermes:terminal:start`, `write`). That shell runs at the Owner's level, so code in the window, or a command at Low that drives the window, could type into it: switch asking off, or anything else. Brief 308 makes main judge every write: it reaches the shell only if it is the bytes of a key main itself saw on that window in the last second (`real-press.ts`, `terminal-typing.ts`), a reply to a question the shell asked (once per question), a focus report while focus reporting is on, a mouse report while a mouse mode is on, or wheel arrows on a full-screen program's screen. Paste is read from the clipboard by main, cleaned, first line only unless bracketed paste is on. A terminal starts only from a window that shows a conversation.

Say whether anything but a person's own key press can put a command on the shell's line and run it, whether what a person really types still arrives, and what is left open.

## Read first

- Brief 308 with the builder's Report and approach, on the branch; "The Owner's terminal road" in `docs/process/known-issues.md` (what 308 leaves by design: read it so you do not report it again); the ledger of 7 December, item 5
- `apps/desktop/electron/real-press.ts`, `terminal-typing.ts`, `terminal-ipc.ts`, `terminal-measure.ts`, `pty-kill.ts`, the wiring in `main.ts` and `preload.ts`, their tests
- `apps/desktop/src/app/right-sidebar/terminal/` (the changed files)

## In scope

Reading, running the tests, your own probes of the pure modules. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What known issues already lists as left by 308 (the page passing a person's own keys from the message box on; the clipboard written by a program at Low; a program at the Owner's own level; OS-level key injection).

## Constraints

Look for, by name:

1. **The key table.** For each key main says it saw, exactly which bytes does it let through? Can one seen key release more than its own bytes (a long write "matching" by prefix, several writes for one key, a key release counted as a press, auto-repeat without a held key, a key seen on another window or on devtools, a key seen before the terminal had focus or while the message box had it)? Is the one-second window per key consumed, or can one Enter pressed by the person in the terminal release a script's `whoami\r` sent 900 ms later? Composition and dead keys: what does an input method's commit release, and can a page forge it?
2. **Enter above all.** Any road by which a carriage return, a line feed, or their equals (`\n`, `\r\n`, Ctrl+J, Ctrl+M, an escape sequence a shell reads as accept-line, a bracketed-paste end marker inside pasted text) reaches the shell without a key main saw for it.
3. **Replies.** Which questions of the shell open a reply, what exact shape is let through, once only? Can output the Agent controls (a file it wrote, printed with `cat` in the terminal by the person, or anything a program at Low prints into that terminal) ask a question whose allowed "reply" is a command, or whose reply the page may choose freely (a title report, a colour report, DECRQSS, a device status with text, an answerback)? This is the classic terminal echo-back attack: treat every reply with free text as a finding.
4. **Mouse and focus.** A mouse report while a mouse mode is on: can it carry text? Can the page turn a mode "on" in main's eyes without the shell (main must read the shell's output, not the page's word)? Wheel arrows on the alternate screen: how many per wheel event, and can they be arrow keys that pick a history line and... (they cannot press Enter: check).
5. **Paste.** Main reads the clipboard: which key presses count as a paste key, is the paste tied to that window and second, what is removed (every C0 and C1, ESC, the bracketed-paste end marker `ESC[201~` in the text, Unicode line separators U+2028/2029/0085, bidi marks), what is the size limit, first line only unless the shell (not the page) turned bracketed paste on. Bare Ctrl+V reaching pwsh as ^V and pwsh pasting by itself, uncleaned: say plainly what that leaves (a multi-line clipboard run at once?).
6. **Starting and attaching.** A terminal only from a window that shows a conversation: judged by main from what, and can the page fake it? `attach`, `resize`, `cwd`, `dispose` for a terminal of another window or another id; the working folder a page may choose; the shell program and its arguments (never from the page); environment passed.
7. **Fail closed.** Unknown sequence, a throw inside the judge, a write before `start` answered, a write after exit, a huge write, a non-string: refused, logged by kind and length only (no typed text, no clipboard text in any log line: check each log call).
8. **Nobody stuck.** What a person types with a US layout, held keys, modifiers, function keys, numpad: any byte shape xterm sends that the table refuses (list what you can show from xterm's own source). A refusal the person cannot see or understand.
9. **The tests.** Run them. Loosen fifteen rules; does a test fail each time? Name every changed (not added) test and why. The `preload-*` tests the builder says fail in the sandbox: do they fail on `main` too?

## Threat note (tier 3 only)

Wrong one way, a command at Low types `hermes config set approvals.mode off` and Enter into the Owner's own shell: every Approval and the lock of brief 304 are void. Wrong the other way, a person's terminal drops keys and cannot be used.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 45 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a probe's input and output where you can), how sure, and the smallest fix; your answer to points 1, 2, 3 and 5 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
