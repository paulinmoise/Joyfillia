# 301: review of Allow made real (282 slices 3e and 3c)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of the change after which a yes leaves Joyfillia's Approval window
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/282-answer-an-approval-in-joyfillia-s-ow-6mi8` at `7c8cdc1c8c` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Review 300 (its Report is in `docs/process/briefs/300-review-of-the-approval-window.md` on `main`) passed the window with four should-fix items. Slice 3e answers them: one list of invisible signs, Allow off for a command the add-on cut, Allow off until the command box was scrolled to its end, the launcher line's tail pinned, a test of the page's content security policy. Slice 3c wires the real folder check (`socketRelay.mayRun`, `folderWords`) into the door, removes the stand-in that refused every yes, and refuses every yes while a debugging switch or the development debugging port is present, unless `JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING=1` in an unpackaged build.

Say whether review 300's findings 1 to 4 are closed, and whether anything in 3c lets a yes leave that should not.

## Read first

- Review 300's Report and the builder's Report for slices 3e and 3c in `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md` on the branch
- `apps/desktop/electron/approval-window.ts`, `approval-door.ts`, `approval-words.ts`, `launcher-line.ts`, `visible-text.ts`, `approval-dialog/`, `dev-cdp.ts`, the wiring in `main.ts`, `socket-relay.ts` (`mayRun`, `folderWords`); `joybot-engine/addon/joybot/shown.py`, `low.py` `rewrite`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What review 300 lists as known and recorded.

## Constraints

Look for, by name:

1. **The scroll rule.** Can Allow be on while part of the command is out of view: the font loading late, a resize, zoom, a very wide line with no break, "Show the whole command" opened after the scroll, a card replaced by a longer one in the same showing, a box exactly at its limit, a scroll made by script or by the keyboard without the person seeing the end? Does main ask the page at every yes, and what if the page does not answer?
2. **The cut command.** Every shape of the add-on's "more characters not shown" line, and a command that itself ends with those words: is a real command wrongly refused, or a cut one allowed?
3. **The debugging refusal.** Every way Electron or Node opens a debugging or inspection door (switches with `=` and without, `--inspect-brk`, `--inspect-port`, `NODE_OPTIONS`, `ELECTRON_RUN_AS_NODE`, a switch added by `app.commandLine` elsewhere in the code, `--remote-allow-origins`, a port opened after start): which are noticed? The opt-in variable: can a packaged build honour it; can a command at Low set it for a running app?
4. **The wiring.** The door answers only a card it read itself for that conversation; `mayRun` is asked for every yes and never for a no; what a throw, a timeout or "setting up" from `mayRun` gives; that no path still holds the old stand-in or skips the check.
5. **Invisible signs and the launcher tail.** The test that reads `shown.py`: would it fail if the add-on's list grew? Seven altered tails show the whole line: try three more of your own.
6. **The tests.** Run them. Loosen ten rules of 3e and 3c; does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, a person cannot allow an ordinary command. Wrong the other way, a yes leaves for a command the person did not read to its end, in a folder main did not judge, or pressed by something that is not a person.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 3 and 4 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
