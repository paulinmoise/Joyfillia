# 304: a freer level of "Asks first" is confirmed in Joyfillia's own window

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the setting that decides whether the engine asks a person before a risky command
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, own branch
- **Base:** `origin/main`
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

The chip under the message box sets the engine's `approvals.mode` from the app's window. In "Changes freely" (`smart`) the engine's own model answers the engine's own cards, so a command at Low that drives the app's window can switch the level and then have a risky command run with no question shown (measured, brief 282, known issues). The Owner decided on 6 December 2026 (ledger, item 8): a change to a freer level is confirmed in Joyfillia's own window, not taken from the app's window.

This brief is **approach only** until the Owner has approved the window's drawing. Today's problem: the last known road from the app's window to a command running unasked. Next change: say whether the Approval window and its door can carry a second kind of question ("a setting") without a second window stack, and where the rule "this change loosens" lives.

## Read first

- `docs/process/known-issues.md`: "\"Changes freely\" can be switched on from the app's window"
- `apps/desktop/src/plugins/joybot/chat/AsksFirst.tsx`; `apps/desktop/electron/socket-door.ts` (the `config.set` line, about 282), `socket-relay.ts`, `approval-door.ts`, `approval-window.ts`, `approval-words.ts`, `approval-dialog/`
- The engine, read only: where `approvals.mode` is read and written, every other way it can be set (a config file write, a slash command, a profile's own file, REST), and what else loosens asking (`yolo`, permanent allows, an allow-list)
- Brief 282's Report on slices 4 and 5, and reviews 300 to 302
- The ledger, 6 December 2026, and the rulings on "Asks first" (search "Changes freely")

## In scope

Only this brief's Approach. No code.

## Not in scope

The "Done when" check, existing tests except those whose meaning the change replaces (each named in the report, replaced in the same commit), CI config, the engine's folders, `design/screens/`, and every file not named above. No new dependency.

## Constraints

Your approach must answer:
- Every road by which the app's window (or a command at Low) can make the engine ask less: list each, and which are already closed.
- The shape: the window asks main; main shows the question in its own window with the same press rules as an Approval (a real press, in front, a second after showing); main alone sends `config.set` for a freer value. A change to a more careful level stays free from the app's window.
- What the plan mode's two choices ("Changes freely", "Reads only") mean for this.
- What the person reads in the window: propose the exact words and a plain description of the layout, reusing the Approval window's drawing JF-31 as far as it goes, so the orchestrator can draw it for the Owner.
- The stored level when main is not running, and a level already at "Changes freely" on an older install.
- Slices, tests, risks, and what the orchestrator measures on Windows.

## Threat note (tier 3 only)

Wrong one way, a person cannot loosen an Agent. Wrong the other way, a command loosens the Agent it runs in and is then never asked about.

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
