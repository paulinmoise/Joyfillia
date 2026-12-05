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

Reviewer: Sonnet 5.5, 6 December 2026, branch `room/282-…-6mi8` at `7c8cdc1c8c`. Read-only; I changed only this file.

**Verdict: pass with should-fix.** 1 and 2 below are should-fix; neither lets an Agent make the yes. Review 300's findings 1 to 4 are closed as written, with the gaps in 3 to 6. Nothing in 3c lets a yes leave that should not.

**Ran** (Linux, Node 24, deps with `--ignore-scripts`): `vitest --project electron` on approval-window, -door, -words, launcher-line, visible-text, approval-dialog: 6 files, 119 pass. 25 rules loosened one at a time, each restored (`git status` clean): 23 failed a test. The two survivors: the `\d+` of the cut words made `\d*`, and the page's CSS box limit (no test reads `dialog.css`; I made the box unscrollable and Allow stayed off, the safe side). I also drove the real built page in Chromium 156 (a stub bridge), not Electron.

**Findings** (file:line; how shown; how sure; smallest fix)
1. **Should-fix. Allow can be on with the command box wholly below the fold.** `dialog.ts:68-77` reads only the box's own scroll; `dialog.css` `.card` + `footer` (`bottom: 0` does not stick: `.card` is its own scrollport, so the footer sat at y=785 in a 720 window). Real page, 640x720, words with 30 listed files and a 40-word "cannot tell which files" line: command box top 726, `allow.disabled === false`, no "More below". `ALLOW_ON` is true, so Alt+A is taken with the command never on screen. Certain for these words; likely reachable on a real card (the add-on cuts a body at 600 signs, so mine was longer; a long headline, Workspace or Agent name adds the lines). Fix: `IntersectionObserver` (threshold 1) on the box in `update()`; Allow only while it is wholly in view and read.
2. **Should-fix. Debugging doors not noticed.** `approval-window.ts:24,25,33`. I ran `debuggingOpen`: false for `--inspect-wait`, `--inspect-wait=9229`, `--inspect_brk`, `--inspect-publish-uid`, `--debug-port`, and for NODE_OPTIONS `--inspect-wait` / `--inspect_brk`; `hasSwitch` has no `inspect-port` or `inspect-wait`. Node reads `_` as `-` and has `--inspect-wait` since 22. Certain the code skips them; unsure Electron 44 honours them (no Electron run). Fix: argv `/^--?(?:remote[-_]debugging|inspect|debug)/i`, NODE_OPTIONS `/--?(?:inspect|debug)/i`, `hasSwitch` over the same names.
3. **Note. The launcher tail pins the shape, not the places.** `launcher-line.ts:197`. My three tails all returned `ls`: `rm -I /home/x/file` in the python slot; `python` + `/tmp/evil.py` as launcher; `JOYFILLIA_LOW_HOME=''` (and `'/a; curl x; b'` as python). It takes a card line made by something other than `rewrite`; `_launcher_held` (`guard.py:1245`) refuses every typed command with "joyfillia_command", and I found no other door that makes a card's `command`. Certain on the gap, unsure of a road. Fix: pin the launcher word to end `low_launch.py` and the python word to `python(.exe)`.
4. **Note. Cut detection is end-anchored and exact.** `approval-words.ts:53`. A trailing space, newline, CRLF or NBSP after the marker or after `Request N` gives `cutOnCard` false and, after a trailing newline, no command shown with Allow on (probed). The engine's sanitiser (`agent/redact.py:972`) leaves "…" and the ends alone, so I found nothing that adds one today. A real command that ends with those words is refused (safe). Fix: trim, and turn Allow off for a guard card that has an "It runs:" line it cannot read.
5. **Note. The signs test does not cover `visible()`'s own rule.** `shown.py:81`: a combining mark standing on nothing is boxed by the add-on; the page leaves `\u0300ls` and `rm \u0338-rf` as plain text (probed). Lists that grow are caught: classes are pinned, ranges and FILLERS are read from the file (loosening each failed). Unicode data is Node 24's, not Electron 44's.
6. **Note. "To its end" is not "all of it".** A wheel, thumb drag or script scroll to the bottom turns Allow on (probed); a 2,000-sign command is about four screens, so the middle can be skipped. And `executeJavaScript` has no timeout (`approval-window.ts:249,263`): a hung page leaves `armedAt = 0`, so later presses say "too soon" until the next focus. Availability, not a yes.

**Point 1, the scroll rule, in real Chromium.** Wheel to the end: on. Narrower after reading: off (`ResizeObserver`/`resize`); wider, then back: on again (read once stays read). "Show the whole command" after a read: off until its end. A command cut at 2,000: off, then on after the whole is read. A box that fits or is exactly 180 px: on. Zero-width and NBSP runs wrap (no sideways overflow); plain spaces hang and hide nothing. A script scroll to the end: on (CDP only). A longer card in the same showing is a new showing (token, page, second). Main asks the page at every yes, both roads (`approval-window.ts:230`); a page that throws says no; a page that never answers gives neither yes nor retry (6). Open: 1.
**Point 3, debugging.** Noticed: argv `--remote-debugging-port|pipe`, `--inspect[-brk|-port]` (with or without `=`); `hasSwitch` for port, pipe, inspect, inspect-brk (so a switch from config.yaml `electron_flags`, `main.ts:1385`, counts: it runs before `:2003`); NODE_OPTIONS `--inspect[-brk|-port]`; the dev port. Not noticed: 2. `ELECTRON_RUN_AS_NODE` starts no app; `--remote-allow-origins` needs a port. Nothing in the app opens a port after start (no `inspector.open`, no `debugger.attach`); a signal (SIGUSR1) is not read: not checked. The opt-in is read once from `process.env` at `main.ts:2004`; main writes only three fixed variables, so a command at Low cannot set it for a running app; `IS_PACKAGED = app.isPackaged || env` can only add, and the opt-in needs `!packaged` and exactly `1`, so a packaged build cannot honour it.
**Point 4, wiring.** A card is made only in `add()` from `approval.pending` on main's own connection; `send` reads it again, matches the fingerprint, then asks `mayRun` with the engine's `info.cwd`, only for `once`, before `approval.respond`. A throw gives "no" (Allow off for that card, safe), a timeout "setting-up" (Allow stays on), a no is never judged (loosened: tests fail). No `NO_FOLDER_JUDGE_YET` is left; `approval.respond` is sent from one place. The relay's own yes road is slice 4.

**Not checked:** Electron itself (no binary here: findings 1 and 2 are from Chromium and from the code), Windows, AltGr, zoom (a resize stands in), a real add-on card, a packaged build with a switch, SIGUSR1.

## Verification

- **5 December 2026, the orchestrator:** the Report read (taken with `git show`, the branch not merged). Pass with should-fix; review 300's findings closed. Should-fix 1 and 2 and the two small notes (a trailing space after the cut words, a combining mark standing on nothing) sent to brief 282's builder before the merge.
