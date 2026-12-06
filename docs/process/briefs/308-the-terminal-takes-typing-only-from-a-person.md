# 308: the terminal in the app's window takes typing only from a person

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: shell access at the Owner's own level, reachable from the app's window
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, own branch
- **Base:** `origin/main`
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

The app's own window can start and write the Owner's terminal (`hermes:terminal:start` and `write` in `preload.ts`). It runs at the Owner's level, not fenced. A command at Low that drives the app's window could type into it and do anything the Owner can, for example switch asking off for an Agent. The Owner decided on 7 December 2026 (ledger, item 5): the terminal takes typing only from a real key press of a person, judged by main.

**Approach only until approved.** Today's problem: the widest known road past every question. Next change: say whether main's judging of "a real press" for the Approval window can be one module both use, and where the rule lives.

## Read first

- `docs/process/known-issues.md`: "The Owner's terminal in the app's window is a road past every question"
- `apps/desktop/electron/preload.ts` (the terminal bridge), every `hermes:terminal:*` handler in `main.ts` and what they start; the terminal's screen code (find it under `apps/desktop/src`), and every other caller of the bridge (an Agent's terminal view, a Session's Terminal tool, the preview, a plugin)
- `apps/desktop/electron/approval-window.ts`: how main sees a real pointer press and Alt+A (`before-input-event`, the press seen by main)
- Brief 282's Report on slices 3 and 4, reviews 300 to 302

## In scope

Only this brief's Approach. No code.

## Not in scope

The "Done when" check, existing tests except those whose meaning the change replaces (each named in the report, replaced in the same commit), CI config, the engine's folders, `design/screens/`, and every file not named above. No new dependency.

## Constraints

Your approach must answer:
- Every terminal the app's window can start or write, whose level each runs at, and which of them an Agent's own commands already use (those are fenced by the guard and Low: say so, and whether this brief touches them).
- How main can know a write came from a person: key events main sees itself on the window that owns the terminal (`before-input-event`), matched to what the window then asks to write; what a script in the window, a synthetic event, an accessibility tool, a paste, a drag, an input method (composed text, dead keys, AltGr) and a held key look like to main. What can be proved and what cannot.
- Paste: a person pastes commands often. Propose the rule (for example Ctrl+V or the menu seen by main, main reads the clipboard itself) and what a command at Low can do to the clipboard beforehand.
- Start, resize and close: which need judging.
- What the person sees when typing is not taken: use approved words or list the sentence for the Owner.
- What stays open after this (a program at the Owner's level; the app's window driven by real synthetic input at the OS level, which Low cannot send to a Medium window: say whether Windows guarantees that).
- Slices, tests, risks, what the orchestrator measures on Windows.

## Threat note (tier 3 only)

Wrong one way, a person cannot type or paste in their own terminal. Wrong the other way, a command an Agent runs types as the Owner.

## Skills to load

`agent-skills:security-and-hardening`, `tdd`.

## Done when

"Approach" holds the answers above in 80 lines at most, pushed on your own branch. Nothing else changed.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Read on Linux, 6 December 2026; nothing run. **Today's problem:** after slices 1 to 4, anything that is not a key press main saw on the terminal's window is refused, so a script in the window can no longer type a command of its own. One road stays until slice 5 (below). **Next change: easier.** One module says what main saw a person do on a window. It is `electron/real-press.ts`, and the Approval window and the terminal both read it. Each keeps its own rule for what a press may do.

**1. What the window can start or write.** (a) The Owner's terminal: `hermes:terminal:start/write` (`terminal-ipc.ts:369,466`). node-pty runs a local shell, or `ssh` to a gateway, at main's own level: Medium, or High with account control off. Nothing fences it. Its only callers are `use-terminal-session.ts` (`terminal-session-attempt.ts:332`, and the `$terminalInjection` of the engine app's provider disconnect at `:608`). Every window that loads `preload.ts` can call `start`: the main window, session windows, the pet, the HUD and the wake indicator. Since briefs 261 and 262, `write/resize/cwd/dispose` are bound to the window that started the session. (b) An Agent's terminal view (`use-agent-terminal.ts`) is read only, with no PTY. (c) A Session's Terminal tool runs in the engine, behind the guard and Low. (d) The preview guests and the Approval window have their own preloads with no terminal. A plugin in the main window shares the window's bridge, so it is (a). **This brief touches only (a).** (b) and (c) are already fenced and stay untouched.

**2. What main can prove.** `before-input-event` and `input-event` fire in main for input the browser process hands one webContents. A script in the page, a `dispatchEvent`, a UI Automation `SetValue` on xterm's textarea and code that Low put into the renderer (brief 252) all reach `write` with no such event, so they are refused. *Proved:* a byte is taken only against a real key that this window got. *Not proved:* that the person aimed that key at the terminal. In the same webContents, a page holding code can forward keys typed into the composer to the terminal, dropping some of them to spell a command and using the person's Enter. This is closed only by slice 5. Input that comes the OS's way, such as SendInput, osk.exe, or a debugger's `Input.dispatchKeyEvent` (dev runs; brief 307), looks real to main.

**3. The rule** (`electron/terminal-typing.ts`, pure). Each keyDown, held repeats included, on the window that owns the session is queued for 1 s. A write is taken only if it equals one encoding of a queued key, as xterm.js writes it:
- a printable key gives its `key`, or ESC+`key` with Alt;
- AltGr (Ctrl+Alt on a printable key) gives the character;
- Ctrl+letter gives its control code;
- Enter, Backspace, Tab, Escape, the arrows, Home, End, PageUp, PageDown, Insert, Delete and F1 to F12 give their CSI or SS3 forms, with their modifiers.

The write spends that key and every older one, so nothing is reordered. *Dead keys:* the next key's write may carry one more printable character. *Input methods* (key `Process`): printable text only, at most 32 characters, no control character. The text cannot be checked, but it cannot press Enter. *Replies with no key:* main already passes the output (`terminal-output-gate.ts`), so it tracks the queries and modes there. It takes one reply of the right shape per query (cursor position `6n`, device attributes, OSC 10, 11 and 12 colours). Focus reports are taken only with mode 1004 on. Mouse reports are taken only with a mouse mode on and after a real mouse event on that window. Everything else is refused. A log line gives the kind once a second and never the content.

**4. Paste.** It is taken only for Ctrl+V, Ctrl+Shift+V or Shift+Insert seen by main in the last second. The page calls a new `terminal.paste(id)` that carries no text. Main reads the clipboard itself, removes every control character, and writes the text. Several lines go in wrapped as a bracketed paste if the shell asked for that (`?2004h`). Otherwise only the first line goes in. Nothing pasted runs until the person presses Enter. *Before the paste:* a command at Low can probably write the clipboard (Windows' integrity level does not stop it, and the launcher sets no job UI limit; W4 measures it). So the line may hold someone else's text, but it sits on the prompt line, unrun. Closing that is the add-on launcher's `JOB_OBJECT_UILIMIT_WRITECLIPBOARD`, a later brief. *Refused:* the right-click menu's Paste, Ctrl+R and Ctrl+W, because main cannot see which item was clicked, and a click that pastes would put text before the person's own command. Also refused: a drop of a file, because main sees no drop. The provider-disconnect injection is refused too. If that settings screen can be reached in Joyfillia, it needs a drawing (rule 1).

**5. Start, resize, close.** `start` types nothing. It is taken only from the main window and session windows, not the pet, the HUD or the wake indicator, and it needs no press. `resize`, `cwd`, `attach` and `dispose` stay bound to the window that started the session, with no press. Changing the size or closing the shell costs no one more than a lost shell.

**6. What the person sees.** A refused write that no one typed shows nothing, because nobody pressed anything. Sentences for the Owner, printed dimmed in the terminal at most once every 10 s: "Only the first line was pasted. Paste one line at a time." · "To paste here, press Ctrl+V." · "Dropping files here is off. Type or paste the path." No approved words exist yet.

**7. One module.** `real-press.ts` takes `watch(webContents)` once and keeps what main saw: the last left-button or touch press, and the keyDowns. Consumers can still prevent a key. `approval-window.ts:478-501` moves onto it, and its tests stay unchanged and must pass before and after. Alt+A, Escape and `PRESS_MS` stay in the Approval window. Matching keys to bytes stays in `terminal-typing.ts`.

**8. What stays open.** (a) A program at the Owner's own level can do anything. (b) SendInput from Low into a Medium window: Windows documents that SendInput obeys UIPI and fails silently into a higher window. Microsoft does not service integrity levels as a security boundary, and uiAccess programs (On-Screen Keyboard, Narrator) step over UIPI. So it is not guaranteed, only measured (W4). (c) The key forwarding of §2. (d) Input-method text swapped mid-composition. (e) A poisoned clipboard. (f) Low reading keys out of renderer memory (brief 252). (g) A shell prompt that runs `git` in a Workspace's folder at the Owner's level, through the Owner's own profile.

**Slices** (each one test first):
- **0.** W1, before any code.
- **1.** `real-press.ts` and the Approval window on it. No behaviour change; the Approval tests are unchanged and pass.
- **2.** `terminal-typing.ts`, the output tracker, and `write` judged. `terminal-ipc-write.test.ts` "types into a session the asking window started" is replaced in the same commit by "…only for a key main saw".
- **3.** The paste door, and the page's paste, menu, drop and injection paths. The tests whose meaning changes are named and replaced in that commit: candidates are `clipboard.test.ts`, `terminal-context-menu.test.ts`, `terminal-drop.test.ts` and the injection case in `use-terminal-session.test.tsx`.
- **4.** The sentences once the Owner has given the words, and `start` limited to the main window and session windows.
- **5.** (Recommended; the Owner decides.) The terminal moves into its own `WebContentsView` with main's own page. Main then knows the keys went to the terminal, which closes §2's forwarding. It is large: tabs, themes, history and selection-to-chat all move.

**Risks.** The table misses an encoding, so the person loses a character. Load delays a write past 1 s. ConPTY or pwsh waits for a refused reply at start and hangs. Each is caught by W1 and W2, and a refused shape is logged.

**Windows measures (the orchestrator):**
- **W1.** The queries ConPTY, pwsh 7, Windows PowerShell, cmd and Git bash send at start, and xterm's replies.
- **W2.** Typing on the US and Spanish layouts (dead keys, AltGr `@#€`), Japanese MS-IME, a held Backspace, Win+H voice typing, the On-Screen Keyboard, Narrator, and vim mouse and htop.
- **W3.** Ctrl+V, Ctrl+Shift+V and Shift+Insert, and whether pwsh 7 turns on `?2004h`.
- **W4.** From Low through the launcher: SendInput into the app (expect blocked), a clipboard write (expect allowed), and `osk.exe` started from Low.
- **W5.** In a dev run's devtools: `hermesDesktop.terminal.write(id,'whoami\r')` and a dispatched KeyboardEvent, both refused.

**The check:** W1 to W5 and the fast loop.

## Report

**Send-back 2 of review 313, Opus 5.5.** Commit `1edf28e1e3`. The report on send-back 1 is in `372b0ed796`.
- **1. `terminal-ownership` timeout: not caused by this brief; nothing fixed.** Send-back 1 changed no file under `src/`: `git diff 91d3c461b0 372b0ed796 -- apps/desktop/src` is empty, and the test imports only `src/` stores. Here it passes, and its first test takes 4.1 s. Of that, 4.0 s is `loadStores()`, which loads the store modules fresh after `vi.resetModules()`; the test's own steps take 56 ms. With `main`'s `src/` files put back, `loadStores()` takes 4.0 to 4.2 s, the same as my head. A Windows machine 3 to 4 times slower crosses the 15 s `testTimeout` on that cold load. Likely a cold transform cache. Rerun it once on Windows; if it fails again on `main` too, it belongs in known issues.
- **N1:** the paste is the first line with something in it, cut to 65,536 before cleaning. The cleaning reads each sign once and drops a marker as its `~` arrives, nested ones included. The loop is gone. Tested on 1 MB of nested markers plus 1 MB of line ends: 59 ms here, limit 250 ms. The old code took 124 s on the same test.
- **N2:** a local or remote folder with U+2018 to U+201B opens ("Maria’s files"). Control characters, DEL included, are refused everywhere.
  - `psLiteral` doubles all five quote signs (a `JOYBOT:` comment). A test models PowerShell's tokenizer and checks that each sign gives one literal holding the folder, and that `buildWindowsInteractiveCommand` keeps `’;calc;’` inside. A second test runs real PowerShell, only where it exists (skipped here; it runs on Windows).
  - Remote POSIX: `cd '<folder with ' as '\''>' 2>/dev/null; exec "$SHELL" -l`. A test runs it in `sh` with `cd` stubbed: `it's here'; touch …; '` comes back as one word.
- **N3:** leading blank lines are skipped. Blank means only spaces, hidden signs or markers. The note shows only when a later line had something in it, or the line was cut. `lines` counts lines with something in them.
- **N4: the reviewer's 17 loosenings.** The Report names 16; 13 are pinned, each now failing 1 test when loosened:
  - setting final, setting digits;
  - no mouse mode needed, 64 reports raised to 6,400, 65 reports accepted;
  - wheel older than 1 s, wheel arrows A to Z, a move counted as a wheel turn;
  - focus taking `ESC[Z`, cursor digits ×1000, DA1 length ×100, `WRITE_MAX` ×1000, DEL in a folder.
  - The setting reply is now only one of the six replies xterm.js 6 sends (`InputHandler.ts:3427-3433`). My own older test of `0;1m` became `0m`.
  - **Left, 3:** the `isComposing` path needs a key main saw, so it is not a no-key path. The log's shape read and token clip only shape the log line, and the 120-sign reason clip (pinned in send-back 1) bounds it.
  - This send-back's own rules, each loosened on purpose: blank first line pasted (3 tests fail), note for blank lines (4), not cut before cleaning (1), one nesting level only (5), `psLiteral` doubling only `'` (2), local quote folder refused again (2).
- **6. The note** "Only the first line was pasted…" is drawn inside the terminal: `showTypingNote` (`typing-notes.ts:21`) calls `term.write` with a dim line, and the terminal uses WebGL, so it is pixels, not page text. It is not a notice. It shows at most once per 10 s per kind and terminal, and stays until it scrolls off or the shell redraws over it.
  - **Not checked:** ConPTY repaints from its own buffer, which does not hold the note, so on Windows it may be overwritten at once. A screenshot right after the paste would settle it.
- **N5, still passing the cleaning (none makes a line end):** U+00AD, U+034F, U+061C, U+115F, U+1160, U+17B4, U+17B5, U+180E, U+2061 to U+2064, U+3164, U+FFA0, the variation selectors (U+FE00 to U+FE0F, U+E0100 to U+E01EF) and the tag signs (U+E0000 to U+E007F). A cut at 65,536 can split a surrogate pair.
- **Checks, this run, Linux:**
  - The one command below: 514 passed, 4 skipped (mine is the PowerShell test; 3 are the engine's Windows-only tests).
  - `src/plugins/joybot`: 2342 passed.
  - eslint on the 6 files: clean.
  - typecheck: only the 19 known errors in `tests-js/` and `tests/`.
  - The engine check printed nothing.
  - Not mine: `managed-ssh-update.test.ts` expects "Remote Hermes updated"; it fails the same way without my change (the rename).
- **The one command** (from `apps/desktop`): `pnpm exec vitest run --project electron --project ui electron/terminal electron/real-press electron/relay-port-forward electron/preload electron/desktop-profile-preload electron/preview-guest-preload electron/ps-literal-quotes electron/windows-remote-lifecycle electron/approval src/app/right-sidebar/terminal`
- **Today's problem:** a large clipboard no longer freezes main, and a person's folder with ’ opens. **Next change: easier.** Each rule on what reaches the shell with no key now has a test that breaks when it is loosened, and the remote quoting is fixed in `psLiteral` itself, the one place that owns it.
- *Surprising:* none.

## Verification

(The orchestrator writes this: what was run, the result, the date.)

7 December 2026, the orchestrator, on Windows 11. Merged as `ce0bc2c4d9`.

- Final head `f9173eb8fc` merged on `main`: electron (Approval, setting door, real-press, terminal, pty-kill, preload, ps-literal-quotes, windows-remote-lifecycle, relay-port-forward) 27 files, 377 passed, 2 failed; the two are the engine's own `windows-remote-lifecycle` tests and fail the same way on `main` (run twice each side). The real-PowerShell test of the folder quoting ran here and passed. ui `src/app/right-sidebar` and the chat folder: 404 passed, 1 failed: `terminal-ownership.test.ts` "a failed first start retries…", which sits on its 15 s limit on this machine: three passes on the head, one pass and two failures on `main`. typecheck 0; eslint 0 on 27 files; the engine check prints nothing; no dependency change. The five `preload-*` tests broken since brief 275 pass again.
- Reviews by another model: 312 (block: an old-form mouse report carries free bytes; a multi-line paste can run without Enter), fixed; 313 (pass with should-fix: a slow cleaning of a large paste, a folder rule that was too wide by my instruction, a note for a blank first line, loosenings no test caught), fixed, 13 of them pinned.
- Real app, real engine, scratch data, development build. From the page (pwsh and cmd): `whoami` + CR, a letter, CR, LF, an SGR mouse report with no mode on, the old mouse form once and 20 times, an arrow, a device reply, a cursor report, a bracketed paste, ^V, a number, an empty write, 5000 signs, a paste with no key, a write to another id: all refused and logged by kind and length; only the two focus reports passed. Real key presses at OS level (the test window checked to be in front before each key), pwsh and cmd: a typed `mkdir` ran; a held key, Backspaces, arrows, Home, End, Tab, Shift+Tab, Escape, Ctrl+C, Ctrl+L, F1, F2, F5, Ctrl+F5, Shift+F6, Delete, numpad 0 and 1: no refusal line. Paste with real keys: one line with Ctrl+Shift+V and with Shift+Insert waits on the line for Enter; two lines, and two blank lines then two lines: only the first, the second never ran, the note "Only the first line was pasted. Paste one line at a time." is drawn in the terminal (picture: `docs/process/daily/2026-12-07-308-terminal.png`). A page script writing `mkdir …` + CR, a bare CR and a letter every 40 ms to its own terminal while I pressed real Enter and letters: 0 of about 370 writes passed. A start with a folder holding U+2019: refused on head `372b0ed796`, taken (as an ordinary folder) on the final head.
- Measured on slice 0: keys sent over the debugging port are not seen by main as key presses; mouse clicks sent that way are.
- Not run: Windows PowerShell and Git Bash with the rule on; the Spanish layout, AltGr, dead keys, an input method, voice typing, the emoji panel; right-click Paste and a file drop (their notes); vim and less with the mouse; a remote engine's terminal; a packaged build.
