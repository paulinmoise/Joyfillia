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

## Verification
