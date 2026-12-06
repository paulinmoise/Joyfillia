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

**Verdict: pass with should-fix.** Reviewed `09437d68d8` (`origin/main...`). Nothing found that lets the page load, show or send anything not its own. Two things can leave a person without the window (1, 2). Paths are under `apps/desktop/electron/`.

**Findings**
1. **Should fix, likely.** `approval-door.ts:852-885` (`whoOf`). Only the place waits 1.5 s. `link.ready`, `profiles.list` and the new `session.active_list` can each take up to `CALL_MS` (30 s), and the card is not sent until `whoOf` returns. The window gives the page `LOAD_MS` (5 s), then reloads it, then shows `PAGE_NOT_SHOWN` and there is no other place to answer. Slice 6 adds a second engine call to this wait. Fix: race the whole `whoOf` (or just the title call) against `PLACE_MS` and fall back to name only. Settle it with a test where `session.active_list` never answers.
2. **Should fix, unsure (not measured).** `approval-window.ts:167`. In a packaged build the folder is inside `app.asar`, and the filter uses `fs.promises.realpath`. If that throws there, every request is cancelled and the dialog never loads, so no command can be allowed, ever. It fails safe but is total. The report says it was not run packaged, and I could not either. Fix: before release, run the packaged build once on Windows and check the mascot and the answer. Also `164` refuses an app folder on a share (`\\server\…`): no window at all.
3. **Note (tests).** I loosened ten rules of the filter. Six fail a test. Four pass: no-host check, `//` check, `%2f/%5c` check, `protocol` check, and the `cancel: true` on a throw. Other layers cover the first four (`fileURLToPath` throws, the drive test), so they hold, but none is pinned alone. The throw branch can't be reached, as `insideDialogFolder` never rejects. Of nine slice-6 loosenings (mascot list in words and in page, cut at 60, trim, no line without place, three policy edits, title from the frame) all fail a test except one: the production 1.5 s `PLACE_MS` (`approval-door.ts:102`, tests pass their own `placeMs`). Fix: one test on the default.
4. **Note.** `approval-window.ts:182`: if `callback` throws in the first handler, the second does not catch it (unhandled rejection). `133`: `DEVICE_NAME` lacks `conin$`, `conout$`, `clock$`. Neither matters unless someone can write the folder.
5. **Note, unsure.** The line is unquoted, so a title or Workspace name may contain ", on " or "Stella asks to…". Hidden signs are boxed and each name is cut at 60, and the real name stays above. A strong right-to-left letter can still reorder neighbours; `#working` has no `unicode-bidi: isolate`. Low risk; quoting the title would settle it.
6. **Note.** `work-folders.ts:202`: a folder in two Workspaces (or one listed twice) shows the first in the list; untested. `dialog.ts:58`: if a listed mascot fails to load, the avatar is blank and the initial is hidden; the dialog still answers.

**1. The filter.** I read every shape you named. `..` (plain, `%2e`, `.%2e`), `%2f/%5c`, mixed slashes, share, `file://host/`, `\\?\`, devices, a stream (`:`), another drive, case and a link out are each refused by text first or by the real path after. Trailing dot or space and 8.3 names: they either stay inside the same file or fail safe. The check is async and Electron waits for its answer, so nothing passes early; an error cancels. `data:`, `blob:`, a socket and a service worker are stopped by the policy (`default-src 'none'`, `connect-src 'none'`), and the page has no favicon, prefetch or preconnect. Time of check against use: the swap needs a write in `dist/approval-dialog`; whoever can write there can replace `dialog.js` itself, so the filter adds nothing against it. At Low, Windows refuses writes to folders of a higher level, which covers a dev checkout and a per-user install. I could not run this on Windows. One edge: JS case folding differs from NTFS (Kelvin sign), only useful with write access.

**2. The SVGs.** I built them and counted the tags: `svg g defs radialGradient stop circle ellipse path rect`; no `href`, `style`, script, event attribute or link; the only address is `xmlns`. Names come from the keys of `SMALL`; no Agent text, name or card reaches an SVG or its file name. The list is fixed on both sides (`approval-words.ts`, `dialog.ts`); a name not on it shows the initial (both loosenings fail a test). As an `<img>` an SVG runs no script and loads nothing.

**3. The line.** Nothing comes from the window. The folder is the engine's own create/resume reply (`socket-relay.ts:1067-1083`) judged by main; the title is from main's `session.active_list`; the name is from `profiles.list`. Hidden signs and direction marks are boxed in the page; each name is cut at 60 in main. The 1.5 s limit gives no line, never another place; each lookup is for its own session id. Two Workspaces: first wins (6).

**4. The policy and the page.** `default-src 'none'; script-src 'self'; style-src 'self'; font-src data:; img-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'`. `object`, `frame`, `media`, `worker`, `manifest` fall to `'none'`. `frame-ancestors` is ignored in a meta tag (harmless). The three `'self'` and the fonts' `data:` are the only ways in; `'self'` means any `file:` path, held by the filter alone. No `innerHTML`, `insertAdjacent`, `setAttribute` or `eval` in `dialog.ts`; text goes in as text nodes.

**5. Nobody stuck.** See 1 and 2. If the filter refuses the page's own file, the person sees the message box `PAGE_NOT_SHOWN`; the card waits; the dialog cannot answer.

**6. Ran:** electron project, 7 files (approval-window, approval-door, approval-words, work-folders, socket-relay, dialog, build script): 227 passed. Mutations were applied and reverted in a scratch worktree.

**Not checked:** Windows, a packaged build, a real Electron run, DevTools in dev, whether an Agent can set its own `ui_meta` face or a conversation title. Node here was 24 (the repo wants 26; install with engine-strict off).

## Verification

- **6 December 2026, the orchestrator:** the Report read (taken with `git show`; the reviewer's branch changes only this file). Pass with should-fix: nothing found that lets the page load, show or send what is not its own. Should-fix 1 (the whole of `whoOf` limited, so a slow engine read cannot cost the card) and tests for the rules that survived a loosening sent to brief 282's builder before the merge. Should-fix 2 (a packaged build never run) recorded in known issues.
