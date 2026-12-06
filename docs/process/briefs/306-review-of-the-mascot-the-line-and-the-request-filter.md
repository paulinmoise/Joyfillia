# 306: review of the mascot, the "Working in …" line and the request filter (282 slice 6)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a change to the Approval window's page, its content policy and what main lets it load
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/282-answer-an-approval-in-joyfillia-s-ow-6mi8` at `09437d68d8` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Slice 6 of brief 282 puts two things on Joyfillia's own Approval window: the Agent's mascot (each drawn to a static SVG at build time; the page's policy went from `img-src 'none'` to `img-src 'self'`) and the line "Working in {Workspace}, on {conversation}" built from what main reads itself. Because a `file:` page counts every `file:` address as its own, main now cancels every request of the window's session that is not a file inside the page's own folder (`insideDialogFolder` in `guardDialog`).

Say whether the page can be made to load, show or send anything that is not its own, whether the words shown can mislead the person about who asks or where, and whether a person can be left without the window.

## Read first

- The builder's Report on slice 6 and on the request filter in `docs/process/briefs/282-answer-an-approval-in-joyfillias-own-window.md` on the branch; reviews 300 to 302 on `main`
- `apps/desktop/electron/approval-window.ts` (`guardDialog`, `insideDialogFolder`), `approval-words.ts`, `approval-door.ts`, `approval-dialog/`, the build step that draws the mascots, `faces.ts`, `visible-text.ts`, `work-folders.ts`, the wiring in `main.ts`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What reviews 300 to 302 and known issues already list.

## Constraints

Look for, by name:

1. **The request filter.** Every address shape that could pass as "inside the folder" and is not: `..` in any escaping, mixed slashes, a trailing dot or space, short (8.3) names, another drive, `\\?\` and device paths, a share or `file://host/`, an alternate data stream, a link, junction or hard link inside the folder that leads out, case folding, Unicode look-alikes, a redirect, `blob:`/`data:`/`filesystem:`, a service worker, a web socket, a pre-connect or DNS prefetch, a favicon. Is a request ever let through before the check answers, and what does a throw give? Time of check against time of use: can the file be swapped between the check and the load, and by whom (Low cannot write the app's folder: is that true for a development build and for a packaged one)?
2. **The SVGs.** Built from the app's own drawings at build time: can any text from an Agent, a name or a card reach an SVG or its file name? As an `<img>`, can an SVG run script, load something else, or carry a link? Is the list of names fixed on both sides, and what does a name not on it show?
3. **The line.** Workspace and conversation names are data from the engine: every sign that could change what the person reads (direction marks, zero-width, line breaks, look-alikes, a name that itself reads "Stella asks…" or "on your plan"), a very long name, and a conversation whose folder is inside two Workspaces or in none. Does main take any of it from the app's window? The 1.5 s give-up: can a slow lookup show a wrong place rather than none?
4. **The policy and the page.** The whole content security policy after the change, directive by directive; anything `'self'` now reaches on a `file:` page that the filter must hold alone. Inline style or script, `innerHTML`, any way card text becomes markup.
5. **Nobody stuck.** If the filter refuses one of the page's own files (a packaged build keeps the folder inside the app's archive, unpacked): what the person sees; whether the dialog still answers.
6. **The tests.** Run them. Loosen ten rules of slice 6 and the filter; does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, the Approval window shows nothing and no command can be allowed. Wrong the other way, the window a person trusts shows another Agent's face or place, or loads something from outside and leaks or shows what an Agent chose.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

(The reviewer writes this.)

## Verification

(The orchestrator writes this.)
