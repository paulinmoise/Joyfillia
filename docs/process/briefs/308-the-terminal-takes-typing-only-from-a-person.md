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

**Slice 0, the measuring switch: 6 December 2026, Opus 5.5, code commit `4c6288c86a`** (`main` at `972d88b0fd` merged). No judging code.
- **Built:** `electron/terminal-measure.ts`. Under `JOYFILLIA_TERMINAL_MEASURE=1`, an unpackaged build logs two things to `desktop.log` as `[terminal-measure]` lines. (a) Each write from the terminal's page with no keyDown that main saw on that window in the second before it. (b) Each query the shell sends (cursor position, device attributes, colour, version, window and mode queries, DECRQSS) and each switch of the modes in question (?1, ?9, ?66, ?1000–1016, ?2004). Each line gives the kind and the length only: digits become `n` and text becomes `text`. Sessions are labelled T1, T2…, never by id. 300 lines per session at most; the end of a session counts writes with and without a key. `IS_PACKAGED`, which includes `HERMES_DESKTOP_IS_PACKAGED`, wins over the switch. `terminal-ipc.ts` and `main.ts` feed it (`JOYBOT:` comments). Nothing is refused.
- **Tests first:** `terminal-measure.test.ts` (12) and `terminal-ipc-measure.test.ts` (1). Seen failing with no module, then with main not wired (the wiring test). Three expected lengths were my miscounts; I corrected them to the real lengths.
- **Checks:**
  - `vitest --project electron` on `terminal-measure`, `terminal-ipc*` and `approval-window`: 6 files, 67 passed.
  - `tsc -p tsconfig.electron.json`: exit 0. `pnpm run typecheck` exit 2: `tsc -p .` and the electron config pass; 19 errors come from `tsconfig.e2e.json`, all in `tests/` and `tests-js/` (implicit `any`), none in my files. Not compared with `main`. Only the app's packages are installed here.
  - `pnpm run lint`: exit 0, 0 errors; none of the 418 warnings is in my files. Nine regexes match ESC and C0 bytes on purpose. Each has a per-line `no-control-regex` exception with its reason, as in `socket-door.ts`.
  - The engine check printed nothing. The pre-commit hook is not installed in this sandbox, so it did not run; it would run the same eslint, which I ran by hand.
- **Decision 2, the right-click Paste:** the terminal's right-click menu is drawn in the page (`app-context-menu.tsx:191-198`, a `DropdownMenu`), so it is refused. Main builds a native Edit menu (`main.ts`, `role: 'paste'`), but Windows hides it (`autoHideMenuBar`). Its Paste is Chromium's `webContents.paste()` with no callback in main. If wanted, slice 3 can replace that role with a `click` that goes through main's paste door.
- **Decision 4, the provider disconnect:** it can be reached. Joyfillia links to `/settings?tab=providers&pview=keys` (`setup/Welcome.tsx:30`, `screens/NewMissionDialog.tsx:16`, `screens/AccountKeys.tsx:19`). That page's nav has "accounts", where a CLI-managed provider shows the button. The command comes from the engine (`provider.disconnect_command`), not from a person. Once it is refused, the person: (1) presses Disconnect; (2) confirms "Disconnect {X}? This runs "{command}" in the terminal to clear the credential."; (3) is taken back to the conversation with the notice "Running {X} disconnect in the terminal…"; (4) sees nothing run. Those words are wrong after the refusal, so this is for the Owner.
- **Decision 3, W2 over the debugging port:** `Input.dispatchKeyEvent` reaches main as real, so it covers what does not depend on Windows' own layout:
  - Covered: US keys, held keys (`autoRepeat`), modifiers, Ctrl+symbol, Alt+digit, Shift+Tab, the numpad, F-keys with modifiers. Mouse rows are covered through `Input.dispatchMouseEvent`.
  - It only plays back the `key` and `text` it is given, so Spanish dead keys and AltGr as Windows makes them, Japanese MS-IME, Win+H voice typing, the On-Screen Keyboard and Narrator stay **not run**.
  - Closer, with no new dependency: a SendInput script at Medium, with scan codes and the Spanish layout or MS-IME active, goes through Windows' own translation and covers dead keys, AltGr and the IME. Voice typing, the On-Screen Keyboard and Narrator stay not run.
- **Today's problem:** not yet; slice 0 only measures. **Next change: easier.** Slice 2's output tracker can start from `shellAsked`, and the log tells the reply table what to hold.
- *Surprising:* none.

**Slice 1, `real-press.ts`: 7 December 2026, code commit `4131f10253`** (`main` at `64f03cac4e` merged; 304 not on `main` yet). Correction to slice 0: W1 showed that the debugging port's keys do **not** reach main as keys.
- `electron/real-press.ts` holds `pointerStep` (the Approval window's press rule, moved word for word), `isKeyDown`, `isMouseActivity`, and `watchPresses` (one listener of each kind per window). In `approval-window.ts`, only the body of the `input-event` listener changed (4+/6-); the press stays the showing's own. The measure now reads `watchPresses` instead of its own listeners.
- Tests first: `real-press.test.ts` (7) failed with no module, then passed. The Approval tests were unchanged: before and after, `approval-window`, `-words` and `-door` passed 116 of 116. With `pointerStep` broken on purpose, 9 Approval tests failed.
- Checks: `real-press`, `terminal-measure`, `terminal-ipc*` and `approval-*` passed 145 in 9 files. Lint: 0 errors, none of the 418 warnings is mine. Typecheck: the same 19 e2e errors in `tests/` as in slice 0, none in my files. The engine check printed nothing.
- W1 finding 3, for slice 2: the page may write exactly `ESC [ I` and `ESC [ O`, and only while main has seen the shell turn `?1004` on and not off. Three fixed bytes cannot type a command. Stripping `?1004` from the output would change what ConPTY asked for.
- Finding 4: an absolute path with spaces is taken (`terminal-ipc.ts:144`: it exists, so it gets bash's spec). If the path were missing, the fallback would be pwsh, not cmd. Likely the cmd run's app was still open: the app holds one instance, so a second `pnpm run dev` hands off to it. Quit every Joyfillia window first.
- Finding 5: not reproduced. `dispose` calls `ended` (`terminal-ipc.ts:267`), and `terminal-ipc-measure.test.ts` checks it. Still to learn: whether that `dispose(id)` returned `true`, and whether the app quit within ~0.1 s (the log flushes every 120 ms).
- Today's problem: not yet; nothing is refused. Next change: easier. Slice 2 reads `watchPresses` for keys, and its tests inject keys at that point (W1 finding 1).

## Verification

(The orchestrator writes this: what was run, the result, the date.)
