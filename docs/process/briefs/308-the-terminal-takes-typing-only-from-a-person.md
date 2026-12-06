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

(The worker writes this: files, order of slices, risks, the check.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
