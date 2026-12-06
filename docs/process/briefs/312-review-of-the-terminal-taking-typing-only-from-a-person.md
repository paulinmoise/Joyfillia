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

**Review of 308 at `91d3c461b0`, 6 December 2026, Sonnet 5.5. Read and probed on Linux; not run on Windows. Verdict: BLOCK until F1 and F2 are fixed (both small). Then pass with the should-fixes.**
- **F1 (certain). A free-text command can reach the line with no key: the X10 mouse report.** `terminal-typing.ts:377` takes `ESC[M` plus 3 bytes in 0x20–0xff, up to 64 reports per write (`:385`), not spent, while any mouse mode is on and the pointer moved in the last second (`:514`). Probe: `?1000h` in output, a `mouseMove`, then `ESC[Mech ESC[Mo P ESC[MWNE ESC[MD` is "taken as a mouse report". Real bash readline given those bytes put `echo PWNED` on the line (my own Enter ran it; probes were run in the thread, not committed). A mode is set by anything the shell prints: a file the Agent wrote, `cat` by the person. With 308's known forwarded Enter, a script now runs any text, not only keys the person typed. Fix: refuse the `ESC[M` form (SGR `?1006` is digits only), or allow one report per mouse event main saw with button and coordinates checked against the window's size.
- **F2 (certain in logic, likely in effect). Multi-line paste can run with no Enter.** `bracketedPaste()` is "some output once printed `ESC[?2004h`" (`:535`, `terminal-ipc.ts:566`). `cat` of a file with that sequence turns it on for any shell, for good (probe: true). Then `preparePaste` (`:571`) writes `ESC[200~ line1 CR line2 CR ESC[201~`. In a shell that ignores bracketed paste (cmd, Windows PowerShell 5.1, the fallbacks in `terminal-ipc.ts:151`) each CR is Enter. Clipboard poisoning is "known and left", but known-issues says the text "waits for Enter": this breaks that. Fix: first line only always (smallest); or accept the mode only when set after the last prompt return, which main cannot see.
- **F3 (likely, not run: no pwsh). Page-chosen `cwd` is injected into a remote Windows command.** `terminal-ipc.ts:414-416` puts the page's `cwd` into `buildWindowsInteractiveCommand`; `psLiteral` (`windows-remote-lifecycle.ts:16`) doubles only ASCII `'`. PowerShell also reads U+2018, U+2019, U+201A and U+201B as quotes, so `x’;calc;’` ends the string and runs on the Owner's remote host: a command with no key. Pre-existing, on a road 308 calls "types nothing". Fix: double all four, or never take the remote `cwd` from the page.
- **F4 (certain). Paste cleaning is short of the brief.** `:560` removes C0 and C1 but not U+2028/2029, bidi marks (U+202A–E, U+2066–9, U+200E/F) or zero-width characters. Probe: all survive. A poisoned clipboard can show one command and hold another. `isPrintable` (`:281`) lets U+2028/2029 through the input-method path too. Fix: add them to the class.
- **F5 (certain). Tests do not guard the replies.** I loosened 39 rules, one at a time. 25 failed a test. 14 passed: eight of the nine reply shapes made "any text" (only `setting` is caught), DA1 included; the 16-per-kind cap; the 10 s lifetime; the wheel count (100); a dead key's 2 characters; "Enter releases `whoami\r`"; `once('destroyed')` removed in `terminal-ipc.ts:484`. Fix: one test per reply shape that refuses a text-carrying look-alike; and one for "Enter, then a longer write".
- **F6 (note). Wheel arrows are not spent.** `:518`: any click or wheel in the window opens one second of unlimited Up/Down (100 per write) while an alt-screen mode is on (stale after a crash or a `cat`). Up recalls the person's own history; it cannot press Enter. Spend one write per wheel event.
- **F7 (note). Nobody-stuck gaps.** xterm's own table matched `terminal-typing.ts` for 1570 US-layout key chords (fuzz against `Keyboard.ts` of xterm 6.0.0; 6 misses, all Ctrl+Shift+Win). But text with no key down is refused with no word on screen: voice typing, the Win+. emoji panel, handwriting (`CoreBrowserTerminal.ts:1192`, `insertText`), and an input method commit over 32 characters. Fix: draw the dim note on a refused write when a key was seen; W2 to measure.
- **F8 (note). Log and limits.** Log lines are unbounded: a CSI with 200k intermediates or OSC digits logs 200 KB (`writeShape :45-48`). `keyKind :303` prints a multi-character `key` whole (probe: `hunter2!`). `writeShape` costs 0.76 s per 5 MB write and there is no size cap before judging, so the page can stall main. A throw in `take` is not logged. Fix: cap a write at about 4 KB before judging; cap the log line.
- **F9 (note). Start.** `cwd` is the page's choice and starts are unlimited. Git-prompt tooling at Owner level can run a Workspace's `.git/config` at prompt time (308 approach §8g). It is not in known-issues "what brief 308 leaves": add it.
- **Point 1.** Each key releases only its own write (exact match, `:293`), once, with older keys; keyUp, other windows and keys older than 1 s release nothing. After a person's Enter in the terminal, `whoami\r` at 900 ms is refused (probe), a bare `\r` is taken if the Enter was typed elsewhere (the known forwarding). An input method key releases any 32 printable characters; a dead key, 2. A page cannot forge either key.
- **Point 2.** Enter, `\n`, Ctrl+J/M and Alt+Enter come only from their own key. No reply shape, focus report or arrow holds a C0 byte; X10 excludes below 0x20. The end marker in pasted text is removed (ESC is stripped). F2 is the one other road to a CR.
- **Point 3.** Replies are digits, `;`, `:`, `$y`, `rgb:` hex, or a DCS final letter: never title, DECRQSS text, answerback or `CSI 21t`. Once per question, 16 per kind, 10 s. Nothing free; only F5 (tests).
- **Point 5.** Paste: Ctrl+V (with no Alt), Cmd+V, Shift+Insert, any window key from the last second (also one pressed in the message box), spent. 64 KiB, first line unless bracketed (F2). Bare Ctrl+V gives pwsh its own uncleaned paste (text on the line, multi-line into one buffer; I believe it waits for Enter, not measured), so F4's characters can arrive that way.
- **Point 6, 7.** Start: `chatWindows` membership and main frame, not fakable by the page. `attach`, `resize`, `cwd`, `dispose`, `write` and `paste` bind to the starting window. Shell and arguments are main's. Non-strings are coerced, never rejected; a write before `start` answered or after dispose returns false.
- **Point 9.** Changed tests: `terminal-ipc-write.test.ts` (one test replaced, as named) and 2-line `mayStartTerminal` edits in `terminal-gateway-owner`, `-ipc-window`, `-ipc-write`, `terminal-pty-dispose`. Nothing else. The five `preload-*` failures ("window is not defined") are identical on `main` in my harness. In it 84 terminal tests pass; `approval-door` and `pty-kill` tests could not load (no `ws`, `node-pty`).
- **Not checked:** Windows (ConPTY, pwsh, IME, UIA, SendInput, the docked devtools' keys, whether PSReadLine reads CSI `R` as F3), the real app's `before-input-event` fields, the repo's own test config.

## Verification

7 December 2026, the orchestrator. Read the Report from the reviewer's branch (`git diff --stat main...` showed this file only; not merged). Verdict: block on F1 (an old-form mouse report carries free bytes) and F2 (a multi-line paste can run without Enter once any output switched bracketed paste on). F1 to F5 and the smaller notes sent to brief 308's builder as send-back 1 of 2, with two rulings of mine (only the SGR mouse form; a paste is always one line: ledger). Not run by me: the reviewer's two probes (bash on Linux); my own Windows run and walk of the same head are in the message to the builder and go into brief 308's Verification.
