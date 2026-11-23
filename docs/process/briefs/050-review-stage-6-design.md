# 050: a second reading of stage 6's design and plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You read and you write findings; you change no design, plan or code.

- **Tier:** 3. The design it reads handles what tier 3 names
- **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, in the cloud. A different model from the one that wrote the design
- **Base:** `main`
- **Approach first:** no

## Goal

Stage 6's design and plan were written by one worker and read by the orchestrator. Builders start from them the same day. Find what is wrong with them before it is built: a wall that does not hold, a rule with two owners, a phase that cannot pass its own check, a claim about the engine that the engine's code does not bear out, two phases that will collide, a choice made for the Owner that he alone should make.

The two questions. Today's problem: a design read once by its own side. The next change: every finding names the one place in the design or plan to change, so the fix is one edit and the builders are told once.

## Read first

- `CLAUDE.md` (the security bar; the tiers), `docs/GLOSSARY.md`
- ``docs/engineering/stage-6-ground.md``, ``docs/plan/stage-6-design.md``, ``docs/plan/stage-6-plan.md``; the engine app's ``apps/desktop/electron/main.ts`` and its plugin loader, read only
- The engine's and the add-on's files the ground names, wherever a claim decides the design: read the code, do not trust the ground
- `docs/decisions/ledger.md` from 20 November 2026 to its end, for rulings the design must not contradict

## What to look for

- The box: with the settings the design lists, can a page in the web view still reach the network, the Owner's files, another plugin, the app's own session or the engine's address (think of the custom scheme marked privileged, service workers, the cache, redirects, DNS prefetch, WebRTC, `webview` attributes set from the page that embeds it, a new window, a download, a navigation inside the scheme)?
- The one door: is `who is asking` really taken from the session; can the page that embeds the web view, or another renderer, call the door or the add-on's route behind it as any plugin?
- An action's answer reaching an Agent: is the frame enough, and is the cut done before or after the text can do harm?
- Install from a link and from an Agent's folder: file kinds, sizes, links, the copy of the kit, an update that changes reach.
- Do the two marked lines in `main.ts` really suffice, by the code?

Also, for every stage: a threat the threat model leaves out; a check that would pass while the wall is open; something that would run on sample data; a new dependency not named; another product's name or work; a phase whose "waits on" is wrong, so that it starts too early or needlessly late.

## In scope

"Report" in this file, and nothing else.

## Not in scope

Every other file. Running the app. The data folder.

## Done when

"Report" holds a verdict (build as written; build, with the should-fix findings sent to the builders; or stop these phases until fixed, naming them) and the findings, most serious first. Each finding: the file and line of the design or plan; what is wrong; the code that shows it (path and line) where it rests on the engine; how serious (blocks, should fix, note); how sure (certain, likely, unsure, and what would settle it); the one edit that would fix it. 60 lines at most. Commit the brief on your branch and push the branch.

## Stop and report if

- the documents named are not on your base

## Report

**Verdict: build, with the findings below sent to the builders now.** No phase must stop. F1 must be answered before phase 1 merges (not before it starts); F7 and F12 change the plan's order and files. Read as: design `stage-6-design.md` = D, plan `stage-6-plan.md` = P. Not run: the app; every claim about Chromium's behaviour is marked as such. Both questions: today's problem is a wall whose check cannot see its own holes; the next change is easier if the plan's owner table (P:21-31) is made true once (F12).

**F1. The wall does not cover DNS prefetch, preconnect or WebRTC over TCP; the check cannot see them. Blocks phase 1's merge. Likely (Chromium behaviour, not read here).** D:110-111 say every network path "passes the session" and WebRTC is held by `disable_non_proxied_udp` "with no proxy set". `webRequest` does not see `<link rel=dns-prefetch/preconnect>` (the CSP at D:113 does not cover them either), and that policy stops non-proxied UDP only, so TURN-over-TCP may still go direct. P:54,60 listen on `127.0.0.1` only: a DNS lookup of `secret.evil.test` never reaches a loopback listener, and with no positive control "the listener saw nothing" proves nothing. Settles it: the fixture with a `dns-prefetch` link and a `turn:…?transport=tcp` server, with Electron's `netLog` on. Fix (D:110): give the session a dead proxy for everything except the allowed hosts (`session.setProxy`, `proxyBypassRules`) and send `X-DNS-Prefetch-Control: off`; (P:60) add the netLog check, the TCP try, and a positive control (the same fixture with the listener's host in its reach must log a request).

**F2. `sandbox: true` is void when the app falls back to `--no-sandbox`. Should fix. Certain that it exists.** `main.ts:1075-1090` appends `--no-sandbox` for the whole app after two aborted boots or a GPU breakpoint on Windows, sticky per version (`windows-sandbox-fallback.ts:20-35`). A hostile page then has no OS sandbox behind it, and D:108, D:249 ("cannot read the Owner's files") rest on it. Fix (D:108, threat row 249): the one start line passes `windowsSandboxFallbackActive`; when set, no plugin box opens and the Plugins page says why.

**F3. How "who is asking comes from the session" is wired is not written, and the engine's code does not give it for free. Should fix. Certain.** Electron gives a `Session` no name (`preview-guest-throttle.ts:62-66`), so identity must be recorded in `will-attach-webview` (`main.ts:11990`); the engine's hook ignores every partition but the preview's (`preview-guest-throttle.ts:70-72`), so nothing else strips a webview's `preload`, `webpreferences`, `allowpopups`, `disablewebsecurity` or `src` set by the page that embeds it. The engine's one custom handler is `protocol.handle` on the default session (`main.ts:1863`): a builder who copies it makes the door callable from the main window and gives plugin sessions nothing. The privilege list at `main.ts:1804` is not given at all. Fix (D:106-113, one paragraph): in `will-attach-webview` force every preference, cancel unless `src` is `joyfillia-plugin://<id>/` of an installed plugin, keep a `WeakMap<Session,{id,workspace}>`; `session.protocol.handle` per plugin session, closing over that identity, never the URL host; privileges exactly `standard, secure, supportFetchAPI` (no `bypassCSP`, `allowServiceWorkers`, `corsEnabled`, `codeCache`); also the sync check handler, the device handler (USB, HID, serial are not in the request handler), `will-download`; the tab shows the manifest's name, never the guest's title or favicon.

**F4. Serving by path is the wrong rule. Should fix. Likely.** D:113 and P:60 list `..`, `%2e%2e`, drive letter, backslash. Windows device names (`/nul.js`, `/con`), `:stream` names, trailing dots and short names are not in it; `fs` on a name the plugin chooses is the door. Fix (D:113, P:33): the shelf writes `files.json` (path, size, hash) into each installed version; the box serves only listed paths and refuses the rest.

**F5. Install and update act on a folder an Agent can still write. Should fix. Certain (the text is silent).** D:163-166: the sheet is shown from "the folder", the Owner says yes, then the files are copied. An Agent that keeps running changes `plugin.json` between the two. Also D:166: an update's sheet shows changes of reach only; an action whose `says`, `input` or `changes` changed keeps its stored "Allowed". Fix (D:163-166): install copies to a staging folder, hashes it, shows the sheet from the staging copy, and the yes moves exactly that; a fetched commit is kept, not fetched again; an action that changed reverts to its starting choice and is marked on the sheet.

**F6. Plugin-written text reaches an Agent unframed in three places. Should fix. Certain.** D:143 frames only `plugin_use` answers, as a sentence with the manifest's `name` (up to 40 plain characters, the plugin's own) and does not say the answer is escaped. `plugins_list` (to be put on `READERS`, `guard.py:652-657`) returns descriptions and `says`; `plugin_check` (P:133) returns "every page error", plugin-written. A length cut (4,000 and 8,000 characters) is no cut against an instruction. Also the Approval card (D:140) must show the whole input of an internet plugin's action, up to 12 × 4,000 characters, or the Owner approves what he cannot read. Fix (D:143): one framing function in `plugin_door.py` used by all three, JSON-escaped, naming the plugin by its id; for a plugin with a host, an action's total input at most what the card shows in full.

**F7. Phase 9 cannot pass its own check, and the starting-choice rule has a hole. Should fix. Certain.** P:179,197: "Reach: nothing" and "its reach is nothing", but Data table and Pictures use `files.pick`/`save` (D:127, 198-199), which is `reach.files`. D:152-155 give a starting choice only for "reaches nothing" and "internet": Data table's `add_row` has neither. P:197 uses `plugin_check`, built in phase 6 (P:133), which comes after 9 (P:262). Fix (D:152): "reaches nothing" means no host, no account, no checkout; files the Owner picks do not count; (P:197) check with the shelf's own check, and 9 waits on 6 only for the real-app line, or drop it.

**F8. Clipboard: the design refuses what two plugins need. Should fix. Certain.** D:109 refuses every permission; Colours and Icons "press copies" (D:196-197). The engine grants `clipboard-sanitized-write` only by name, because it is otherwise denied (`main.ts:6745-6756`). Fix (D:109): grant `clipboard-sanitized-write` to plugin sessions, nothing else of the clipboard.

**F9. Install from a link has no rule for where the address points. Should fix. Certain that it is missing.** P:154 tests the form of the address only. `history_online.py:56` accepts any host; the runner at `history.py:86-92` is pinned for the Owner's own folder, not for an unknown repository (no redirect rule, no LFS skip, no user-info rule). Loopback, private and link-local addresses, IP literals, ports and redirects are SSRF, a named class of the security bar. Same hole in D:86: a manifest may declare `127.0.0.1`, `localhost` or a name that rebinds to it. Fix (D:86, D:164, P:154): refuse IP literals, single-label and `.local` names, ports other than 443, user-info, and any redirect off the first host, for both; `GIT_LFS_SKIP_SMUDGE=1`; test each.

**F10. The stamp is trusted from anything that holds the app's sign-in; the door has no limits of its own. Should fix. Likely.** D:119 and threat row 261 name only an Agent's program. The renderer and the engine's runtime plugins also hold the sign-in and call the add-on directly (`runtime-loader.ts:21-35`; ground §1): they can read any plugin's rows or answer a waiting action as any plugin. D:146's 60 a minute is for Agents' actions; the plugin's own door calls, `data.set` up to 1 MB and `files.save(bytes)` have no rate or size cap. Fix (D:119, 261): the main process adds a secret the renderer never holds, which the add-on's door route and its answer route check; cap calls a second and body size per plugin at the door.

**F11. A draft box has the same partition and stamp as an installed plugin of the same id. Should fix. Likely.** P:133, D:106: the Agent's draft of "board" (or of an update) gets `joyfillia-plugin-board-<ws>`, so its "throwaway data" is the real data. Fix (D:106, P:33): drafts use their own prefix and the stamp says `draft`.

**F12. The plan's owner table is not true, and a ledger ruling has no phase. Should fix. Certain.** (a) Ledger 23 Nov (line 363): desktop-plugins start switched off by one more marked line, at `runtime-loader.ts:672-683` (`defaultEnabled: marker ? false : undefined`); no phase owns it and P:242 and D:223,241 still say "two". The loader also reads a second door, `<home>/plugins/<name>/desktop/plugin.js` (`runtime-loader.ts:15-20`), absent from ground §1 and threat row 260. (b) P:31 names four shared files; also shared: `plugin_shelf.py` (2,3,6,7,8b), `plugin_door.py` (3,4,8a), `joyfillia-plugin-box.ts` (1,3,8a,8b), `guard.py` (4,6), `ToolPanel.tsx` and `shell.css` (5a,10,11; 10 and 11 start together), `Shelf.tsx` (5b,7), i18n. (c) Phase 7 edits 5b's `Shelf.tsx` but waits on 2 and 5c, not 5b (P:158). (d) The kit has two owners: D:121 serves it at `/kit/`, P:84 copies it into every install from `first_set/kit/`; copies never get a fix. Fix (P:21-33, 84, 158, 242): add the rows and the phase 1 file; 7 waits on 5b; the box serves one kit from the app bundle; the check counts three marked lines.

**F13. Notes. Unsure unless said.** (a) P:116: an out-of-sight box has no Stop and closes only when idle a minute; add an absolute cap and a chip. (b) P:225: comment mode state is a private `useState` (`preview-pane.tsx:341-346`); the only handle is the hidden button; add to phase 11 "stop and report if it needs an edit outside the plugin". (c) Whether one marked line suffices: for the wall likely; the line must also hand over the window for dialogs, an add-on caller and the sandbox flag (F2), none exported from `main.ts`; phase 1's first slice settles it. (d) "Maker: You" (D:28) also shows for a folder an Agent copied from the internet. (e) The fixture (P:59) sits in `electron/`: check `electron-builder.config.cjs` does not ship it. (f) P:270 counts eight workers; ledger line 36 says ten.

## Verification

(The orchestrator writes this.)