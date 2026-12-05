# 300: review of the Approval window (282 slices 2 and 3)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of the one window in which a person allows or refuses what an Agent asks to run
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `main` at `ecc39a7d6d1` or later
- **Approach first:** no

## Goal

Joyfillia's main process owns a small window that shows a waiting Approval and takes the answer. A command an Agent runs works at Low integrity and can drive the app's ordinary window, so the answer must not be takable from there. Slices 2 and 3 are on `main`: the window, its words, the typed command read back from the launcher's line, "Don't allow" and Escape, "Allow this once" and Alt+A behind a press rule (nothing in the first second after the window shows with the focus, one answer per showing, a pointer press main itself saw, the window in front and not hidden). A yes does not leave yet: `main.ts` gives the door a folder check that always answers "still setting up"; the real one is wired next.

Say whether anything but a person at this window can make it send a yes once the real check is wired.

## Read first

- `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md`: the Report (slices 2, 3a, 3b, 3d, the send-backs, the threat notes) and Verification
- `docs/process/known-issues.md`: "The Approval window: what is open after slice 3"
- `apps/desktop/electron/approval-window.ts`, `approval-door.ts`, `approval-preload.ts`, `approval-words.ts`, `launcher-line.ts`, `visible-text.ts`, `approval-dialog/`, the wiring in `main.ts`, `scripts/approval-dialog-build.mjs`; their tests
- `joybot-engine/addon/joybot/low.py` `rewrite` and `guard.py` `_launcher_held`, for what `launcher-line.ts` relies on

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. Known and recorded, not findings: a window drawn at Low over ours that takes no focus; the buttons not reachable by Tab; Allow inert until the folder check is wired.

## Constraints

Look for, by name:

1. **Every road to `door.answer(…, 'once')`.** The IPC channel (who may send: sender, frame, address; a second window; the app's ordinary window; a webview; a navigated or reloaded page; devtools), the token per showing, the pointer press main saw (can a press on "Don't allow", on the text, or in another window count; down in one showing and up in the next), Alt+A (auto-repeat, AltGr, a key held while the window appears, a synthetic key from a Low process: say what Windows allows), the first second (a clock set back, focus arriving twice, a card replaced while the window is shown).
2. **Two allows that nobody pressed** were logged once on Windows before `99b1d91616` (Verification has the log). From the code as it was at `db28786230` and as it is now: what could have produced `the window answered allow (button)` with no pointer event, and is that road closed now?
3. **What the person reads is what runs.** `typedCommand`: a launcher line whose comments differ from the coded command, odd line ends, bidirectional or invisible characters, a very long command, a command that itself contains the launcher's markers; `visible-text.ts`. Can an Agent make the window show a harmless command for a harmful one? The fingerprint: is the card answered the card shown?
4. **The page.** Its content security policy, the preload's surface, what the page can ask of main, text set as text and never as markup, the build script.
5. **The door.** A yes for a card that changed or ended; the resume and the card read again on main's own connection; what a failed or slow engine gives; that a no is never held back and nothing answers `always` or `session`.
6. **The tests.** Run them. Loosen ten rules; does a test fail each time? A dependency, a secret, debug code, a weakened or skipped test?

## Threat note (tier 3 only)

Wrong one way, a person cannot answer an Approval. Wrong the other way, a command at Low, a hostile page in the app's window, or an Agent's wording gets a yes the person did not give or gave to other words.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 60 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- `main` is not what this brief describes

## Report

Reviewer: Sonnet 5.5, 5 December 2026, `main` at `0eafa3948f` (code as of `ecc39a7d6d`). Read-only; the only file I changed is this one.

**Verdict: pass with should-fix.** I found no road by which a Low process, the app's ordinary window, a webview or a second window can make the window send `once`. Four should-fix items below; none opens a road to a yes alone.

**Ran:** `vitest --project electron` on `approval-window`, `approval-door`, `approval-words`, `launcher-line`, `visible-text` and `approval-dialog/dialog` tests: 86 + 32 pass (Linux, Node 24, deps with `--ignore-scripts`). 37 rules loosened one at a time, each restored (`git status` clean): 30 made a test fail. Survivors are in finding 6.

**Findings** (file:line; how shown; how sure; smallest fix)
1. **Should-fix. The page marks fewer invisible signs than the add-on.** `visible-text.ts:85-88`. I ran its ranges: U+2800, U+3164, U+115F/1160/FFA0, U+FE00-FE0F, U+E0100-E01EF, U+034F, U+180E, U+17B4/5, U+1680, U+FFFC, U+1D173 are not marked; `shown.py:23-51` marks them. A card whose command is shown from the launcher line (the engine's own cards, e.g. the recursive delete) has only this list. Certain. Fix: `\p{C}`, `\p{Zl}`, `\p{Zp}`, `\p{Zs}`, `\p{Default_Ignorable_Code_Point}` plus `shown.py`'s FILLERS.
2. **Should-fix. A cut command can be allowed.** `approval-words.ts:188-200` + `actions.py:175-183`. For a JoyBot card the window shows only the add-on's `It runs:` line, cut at 540 signs with "… (N more characters not shown)"; `whole` is emptied, the door's `cut` (64 KB) does not apply, so Allow stays on and nothing shows the rest. Likely (read, not run on a real card; whether the card's `command` field holds the whole line is not checked). Fix: Allow off when that sentence ends the line, or show the whole under "Show the whole command".
3. **Should-fix. The command box can hide its tail.** `dialog.css:104-117`: `max-height: 180px; overflow-y: auto; white-space: pre-wrap`; plain spaces are not marked, and the cut at 2000 signs (`visible-text.ts:120`) shows no "more" mark. `ls` + 1,500 spaces + the harmful part lies below a scroll bar. Likely (CSS read, not rendered). Fix: mark runs of spaces, or grow the box, or mark "more below".
4. **Should-fix (defence in depth). The launcher line's tail is not checked.** `launcher-line.ts:15`: `[^\n]*$` after `JOYFILLIA_LOW_HOME=`. Whoever gets a card whose command is `header + comments + a coded line + any tail` would show the harmless typed command while the tail runs (`$ ls`; the whole line is one click away). Only `guard.py:1245` (`_launcher_held`, any command with `joyfillia_command`) stops an Agent typing one. I found no other door that makes a card's `command`. Certain on the gap, unsure of a live road. Fix: match the tail against exactly what `low.py:163-166` writes.
5. **Nit. The clock is `Date.now`** (`approval-window.ts:110`). Set back, `now() - pressedAt` is negative and passes `<= PRESS_MS` (`:323`); set forward, the first second ends early (`:149`). Low cannot set the clock. Certain. Fix: `performance.now()`.
6. **Nit. Rules no test pins.** The blur reset (`:211`), `isFocused()` in `inFront` (`:197`), `showing.down &&` (`:231`, a mouseUp with no mouseDown counts), left-only for down (`:229`), `trusted` on pointerdown and pointerup (`dialog.ts:90,94`), the policy in `index.html:5` (no test reads it), `edit` in the fingerprint (`approval-door.ts:802`, redundant with `:798`). Each is a second layer, so none opens a road alone. Fix: a test each.
7. **Note. Availability, not a yes.** (a) The window is owned by `mainWindow` (`approval-window.ts:52`): minimising or hiding the app hides it, and `:271` never shows it again for the same card. (b) After a press, `armedAt = 0` (`:156`) until the door returns (up to 30 s + 15 s): Escape in that time is dropped. The door never holds a no back; the window does. (c) `main.ts:16739` applies the app's translucency to every window, so the app's window can fade the dialog to 30% (`shared/src/translucency.ts:181`, floor 0.3). (d) `hermes:capturePreview` (`main.ts:16454`) takes any web contents id with no type check: it can read the dialog's pixels, not press it. (e) `approval-words.ts:193`: a last body line "It runs: x" in an Agent's email text (`outside.py:869`, not drawn) shows as "The command, as … wrote it".

**Point 1: every road to `door.answer(…, 'once')`.** Only `press()` calls it, from three roads.
- *IPC.* `ownPage` (`:122`) needs the sender to be the dialog's own web contents, its main frame, at the exact file address. The app's window, a webview (its sender differs), a navigated page (`guardDialog`, `will-navigate` and the others) and a second window are refused. The other IPC that takes a web contents id from the window checks `webview` and `hostWebContents` (`preview-guest-throttle.ts:121`, `preview-guest-offscreen.ts:27`, `commandFocusedGuest`), except capture (7d). Devtools: off when packaged (`:70`), closed again (`main.ts:1983`). The token is new per `load()`; a reload gets the same token but a new second.
- *Page and pointer.* Main wants a left press, down then up in this showing (`:225-234`; `load()` resets `down`, so down in one showing and up in the next counts for nothing), within 1 s, spent by each `once` (`:326`); and the page says `pointer` (trusted down and up on Allow, same pointer id, `detail > 0`). **A press on the text, on "Don't allow" or on the empty card counts as main's press**: main does not check where. The page's word decides, so a yes needs script in the dialog page, and I found no way to put script there. Tightening: compare the event's position with Allow's rectangle.
- *Alt+A* (`:241-245`): refused for auto-repeat, Ctrl (AltGr, so Polish Alt Gr+A is refused), Shift, Meta, in the first second, after a blur. A key held while the window appears gives only auto-repeats. A key from a Low process: Windows UIPI refuses `SendInput`, `PostMessage` and UI Automation into a window above Low, so I found none. Same-level (Medium) input is as good as a person's.
- *The first second:* `show` and `focus` both re-arm; a card replaced makes a new showing (`seen: false`, `armedAt: 0`); the clock is finding 5.
- **Where it breaks.** (i) With `HERMES_DESKTOP_CDP_PORT` on a dev server (`main.ts:959`), any local process, Low too, can send input to the dialog; never packaged (`dev-cdp.ts`). The Verification drove the dialog over that port, so it measured a build that is not the packaged one. (ii) Commands not at Low: Low off, an Agent on the plan, tools outside `SHUT_TOOLS`. (iii) `main` still lets the app's window send `approval.respond` over the relay (`socket-door.ts:26,398`), so the road the brief set out to close is open until that slice; the window is not whole.

**Point 2: the two allows nobody pressed.** At `db28786230`, `allow.onclick` (`dialog.ts:79`) sent `once` on any `click` event: script `.click()`, UI Automation Invoke or an accessibility default action, a keyboard activation of a button that was in the tab order and took focus on a press (Enter and Space keyDown were stopped, a keyUp was not). Main did not look. The session used CDP and a screen-driving tool, so a synthetic click is the likeliest cause; I cannot show it (unsure; the tool's log or `how` in the log line would). Closed now: only a trusted pointerdown and pointerup on Allow, a click with `detail > 0` and a mouseUp main saw count (`dialog.ts:89-103`, `approval-window.ts:319-339`); a UIA or script click is named `keyboard` or `untrusted` and refused. **Left open:** synthetic real mouse input from a Medium tool is the same as a hand.

**Point 3: what the person reads is what runs.** `typedCommand` is right where it matters: the comments must equal what `rewrite` writes for the decoded text (`splitlines` ends match, `ignoreBOM`, canonical re-coding, strict UTF-8; I loosened four of these and tests fail each time), so a comment that differs shows the whole line. Not closed: findings 1 to 4. Homoglyphs (Cyrillic `а`) are marked by no one. A very long command: above 64 KB Allow is off (`approval-door.ts:307`); the card shown is the card answered (the fingerprint is rechecked on a fresh read, `:801`; `edit` blocks a yes).

**Page (point 4).** The policy (`default-src 'none'`, own script and style only), two calls in the preload with length limits, text set with `textContent` and text nodes, no `innerHTML`, no new dependency, no `console`, no skipped test. The build script only copies and bundles.

**Could not check:** Windows, a real mouse, AltGr, touch, a screen reader; that `frame.url`, `mainFrame` identity and `input-event` behave in the Electron build as the tests assume (the orchestrator's run says they do); rendering of findings 2 and 3; the engine's real `approval.pending` card; who sets the Agent's name when the relay's label is the window's (`main.ts:7752`).

## Verification

- **5 December 2026, the orchestrator:** the Report read (taken with `git show`, the branch not merged). Pass with should-fix. Findings 1 to 4 and the untested content security policy sent to brief 282's builder as slice 3e, before 3c. True and noted: my hand checks drove the window over the development debugging port, which a packaged build must not open; the builder is asked to show whether it can. The app's own window can still send a yes through the relay (judged like a turn since 275 part B): that road closing is brief 282's later slice.
