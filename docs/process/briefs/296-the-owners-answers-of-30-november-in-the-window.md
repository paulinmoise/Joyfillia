# 296: the Owner's answers of 30 November, in the window

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. Four small changes the Owner answered on 30 November (ledger, "sixteen answers"). None changes what is allowed: the main process and the add-on decide that, and they are not touched here
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5, high, cloud, own branch
- **Base:** `main`
- **Approach first:** yes, short: for each of the four, the file that owns it and the test you will write first. Then stop until it is approved

## Goal

Four things a person meets today end in the wrong words or a dead end. Each is fixed where its rule already lives; nothing new is drawn.

1. **"Asks first" says what happens.** The chip's explaining words become: "It asks you before a command that looks risky or that leaves your folder". The chip's name stays "Asks first". The rule itself does not change (a stricter rule comes after the beta).
2. **A fetch in a Session's copy waits two minutes for a sign-in**, not 30 seconds. The push's five minutes stay.
3. **A slash command Joyfillia does not offer, typed by hand, is answered by the box itself:** "/status is not available in Joyfillia." (with the command the person typed), and nothing is sent to the engine. Today the person reads the list's refusal.
4. **Ctrl+N on Home opens the Chief of Staff's chat.** Today it opens the engine's own new-conversation screen with no Workspace, and a message there is refused (known issues, "Ctrl+N on Home opens a screen that can only be refused"). Inside a Workspace the key keeps doing what it does today (a new Session there). Show by a grep every other way to reach that engine screen (a key, the palette, a menu, a route) and send each to the same place.

Does it solve today's problem: yes, four dead ends or wrong words. Does it make the next change easier: each rule stays in the one module that owns it; say in the Report where you put each and why.

## Read first

- `CLAUDE.md`, the folder map: `apps/desktop/` outside `src/plugins/joybot/` changes only with a `JOYBOT:` comment that says why
- `docs/decisions/ledger.md`, the ruling "sixteen answers" of 30 November 2026
- `docs/process/known-issues.md`, the entry on Ctrl+N
- For 1: `git grep -n "Asks first" -- apps/desktop/src`
- For 2: `git grep -n "worktree" -- apps/desktop/electron` and the fetch's wait; find the 30 seconds with `git log -S` before changing it
- For 3: the list of slash commands Joyfillia offers, and where the composer sends one (`git grep -n "slash" -- apps/desktop/src/app/chat/composer apps/desktop/src/plugins/joybot`)
- For 4: `apps/desktop/src/store/keybinds.ts`, `apps/desktop/src/app/hooks/use-keybinds.ts`, `session.new` in `apps/desktop/src/app/chat/sidebar/index.tsx`, and how Home's box opens the Chief of Staff's chat

## In scope

The renderer files that own the four, their tests, and for 2 the one constant in `apps/desktop/electron` with its test.

## Not in scope

`socket-door.ts`, `socket-relay.ts`, `work-folders.ts`, `fs-ipc.ts` and everything of brief 275 (another worker is in them). The add-on. The engine's folders. The list of what the window may send. Existing tests, CI, this brief's "Done when". Any new screen, button or word not named above.

## Constraints

- Tests first, each failing before its code.
- The words exactly as written above.
- For 3 the box decides only what it shows; main still refuses the command if it is sent. Do not weaken or widen main's list.
- No new dependency.

## Skills to load

`tdd`.

## Done when

From `apps/desktop`: `pnpm run typecheck` exits 0; `pnpm run lint` shows no new problem in the files you changed; `pnpm exec vitest run --project ui src/plugins/joybot src/app/chat src/store` shows your new tests passing and no test failing that passes on `main`; the electron test for 2 passes. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing. The orchestrator then checks all four by hand on the real app.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed
- for 4, the Chief of Staff's chat cannot be opened from a key without a new conversation being created with no folder

## Approach

*Sonnet 5.5, 30 November 2026. Read only; nothing built. Tools installed (Node 26, the pinned pnpm 12.15.0) so the tests can run.*

**1. "Asks first" says what happens.**
- Owner: `plugins/joybot/i18n/en/shell.ts:231`, `asks.mode.manual.hint`. The chip's name (`label`) stays. Words become "It asks you before a command that looks risky or that leaves your folder".
- First test: `plugins/joybot/chat/AsksFirst.test.tsx` (the list's items read "Asks first" + hint; line 153 already splits on `It `): the "Asks first" item's text equals the new sentence. Fails now. The `planMode` hints are not named, so not touched.

**2. A fetch waits two minutes for a sign-in.**
- Owner: `electron/git-owner-remote.ts:38`, `OWNER_LIMITS.fetchMs` 30_000 to 120_000; the doc comment above it (it says "30 seconds") changes with it. `pushMs` stays 300_000. Why 30 s: brief 277 send-back 1 (`0b4ca16672`); it was the "give up quickly, make the worktree from what the folder has" budget, which does not leave time to sign in.
- First test: `electron/git-owner-push.test.ts`, one small test beside the push's limit test: `OWNER_LIMITS` equals `{ pushMs: 300_000, fetchMs: 120_000 }`. Fails now. (A real two-minute wait is not tested; the existing push test already proves the limit is what `ownerGit` stops at.)

**3. A slash command Joyfillia does not offer, typed by hand.**
- Owner of the rule: `plugins/joybot/slashOffer.ts` (it already owns what is offered). Add there `notOfferedMessage(typed)` = `/<typed> is not available in Joyfillia.` and use `offersSlashCommand(resolveDesktopCommand(name)?.surface)` as the test.
- Where the box asks: `app/chat/composer/hooks/use-composer-submit.ts`, next to `refusedDuringSetup` (line ~459), the pattern that already exists: every send action asks first, the words stay put, one note says why. A `JOYBOT:` comment there. Nothing reaches `executeSlashCommand`, so nothing is sent. Main's list is not touched.
- **Why the box and not `runSlash`:** `use-prompt-actions/index.test.tsx` runs `/goal status` (not offered) through `submitText` and expects `slash.exec`; a gate in `runSlash` would fail that existing test, which is not mine to change. The gate in the box leaves it alone.
- First tests (new file `use-composer-submit.joybot.test.tsx`, patterned on `use-composer-submit.test.tsx`): `/status` typed: a note with "/status is not available in Joyfillia.", the send action is not called, the draft is kept; `/model` and a plain message still send. Fails now.
- **A question for you:** I show the answer as a note (the app's `notify`, the way setup's note shows), not as a line in the conversation, because a refused command should not create a conversation. If you want it as a line in the transcript, say so.

**4. Ctrl+N on Home opens the Chief of Staff's chat.**
- Rule: a new conversation that would start with **no folder** goes to the Chief of Staff's chat instead. The test is the one main already uses (`resolveNewSessionCwd() === ''`, `store/projects.ts:168`, empty in Home), so the key and main's refusal agree. In a Workspace it is not empty and the key does what it does today.
- Owner: one new function in `plugins/joybot/hermes.tsx` beside `openAgentChat` (which opens the Chief of Staff's standing chat; it resumes, never creates), `newConversationOrChief(startFresh)`. Each engine entry point calls it, with a `JOYBOT:` comment.
- **Every way to the engine's new-conversation screen** (grep `NEW_CHAT_ROUTE`, `session.new`, `startFreshSession`, `submitTextToNewSession`): 
  - the key `session.new` (`app/hooks/use-keybinds.ts:319`) and `session.newTab`, Ctrl+T (`:328`, through `app/chat/new-session-tab.ts`);
  - the palette's "New chat" (`app/command-palette/index.tsx:830`);
  - the context menu's "New chat" (`app/context-menu/shell-menu-items.tsx:27`);
  - the sidebar's new-session row (`app/chat/sidebar/index.tsx:218`, action `new-session`), if Joyfillia draws it (I will check by running it);
  - the quick entry's "new conversation" (`app/contrib/hooks/use-quick-entry-bridge.ts`, Ctrl+Shift+Space).
  - Left alone, and said so in the Report: `navigate(NEW_CHAT_ROUTE)` that only goes back to `/` (the overlay return, the catch-all redirects, two settings screens). `/` is also the road a Workspace Session takes (`newChatInFolder`), so it cannot be redirected. I will list each with what it shows.
- First tests: `plugins/joybot/hermes.test.tsx` for the function (no folder: the Chief's chat opens, `startFresh` is not called; a folder: `startFresh` is called, the chat is not opened); `app/hooks/use-keybinds` test for the key calling it; one test each for the palette, menu and quick entry if their existing tests allow.
- **Stop condition watched:** `openAgentChat` calls `openBotCanonicalChat`, which opens an existing chat and creates one only in the Agent's own folder (brief 275 slice 3, step 3). If it would ever create with no folder, I stop and report.

**Risks.** (a) Item 4 touches 4 to 5 engine files; each gets a `JOYBOT:` comment, and the engine's own behaviour is kept for a Workspace. (b) The existing tests of those files may assume the old key; any that fail I report, I do not edit them. (c) The check: `pnpm run typecheck`, `pnpm run lint` on changed files, `pnpm exec vitest run --project ui src/plugins/joybot src/app/chat src/store` (the key's test also under `src/app/hooks`), the electron test, and the engine diff stat.

**Where each rule lives:** 1 the i18n file of the chip; 2 the one constant; 3 `slashOffer.ts` (what is offered and what is said about the rest), asked at one place in the box; 4 one function in the Joyfillia plugin, each entry point only asks it.

## Report

*Sonnet 5.5, 30 November 2026. Code commits: 1 `e9cd609d18`, 2 `6cd05c5bb7`, 3 `dd3b7bc583`, 4 `8e456e2d2d`. Tests first for 1, 2, 3 and each entry of 4 (each failed first; the entry tests were also run with the entry's ask removed: all 7 failed). `newConversation.ts` itself was written before its own unit tests.*

- **1.** `plugins/joybot/i18n/en/shell.ts` `asks.mode.manual.hint` = "It asks you before a command that looks risky or that leaves your folder." Label unchanged. Test in `AsksFirst.test.tsx`.
- **2.** `electron/git-owner-remote.ts` `OWNER_LIMITS.fetchMs` 30_000 to 120_000; push 300_000 kept. Why 30 s (`git log -S`): a plain literal written in 277 slice 3 (`2f41940937`), named in `0b4ca16672`; no test or screen depended on it (nothing waits on the fetch's total in the renderer). Test: `git-owner-push.test.ts` (21 passed).
- **3.** The words and rule live in `plugins/joybot/slashOffer.ts` (`notOfferedMessage`) and `lib/desktop-slash-commands.ts` (`slashNotOfferedAnswer`, same test as the menu). The note is asked in `use-composer-submit.ts` beside `refusedDuringSetup`: id `slash-not-offered`, words stay, nothing sent, no conversation, Enter and the queue key. **Deviation:** the hook only asks when the message box gives it `refuseSlash` (`composer/index.tsx`). Asked always, 12 existing tests of that hook (`/btw`, `/bg`, `/background`, "still runs slash commands inline") fail, and I may not edit them. Those tests are old behaviour the ruling changes: your call whether to rewrite them and make the gate unconditional.
- **4.** Rule: `plugins/joybot/newConversation.ts` (no imports; bound from `plugin.tsx` through `hermes.tsx` `bindNewConversation`). A start with no folder (`resolveNewSessionCwd() === ''`, the test main's refusal matches) opens the Chief's chat through `openAgentChat`; with a folder the engine's start runs as before. One new SDK line, `host.newChatHasNoFolder` (`sdk/index.ts`, `JOYBOT:`), because plugins may import only the SDK.
- **Entries, each asks it and has a test:** Ctrl+N (`use-keybinds.ts`), Ctrl+T and the tab strip "+" (`new-session-tab.ts`), palette "New chat", shell menu "New chat", sidebar "New session" row (`selectSidebarItem`; the engine's sidebar is not mounted in Joyfillia), quick entry (`use-quick-entry-bridge.ts`, words go to the Chief's chat), and `/new` (`slash.ts`, found by the grep).
- **Left alone, by grep:** `navigate(NEW_CHAT_ROUTE)` that only returns to `/` (overlay return, catch-all redirects `surfaces.tsx:46,215,217`, `local-models-settings.tsx:77`, `plugin-install-modal.tsx:172`, `closeSettings`); `/` is also the road a Workspace Session starts on, so it cannot be redirected. Also the voice start (`wiring.tsx:870`), the connection switch reset (`:885`), the draft after archive or delete (`startFreshSessionDraft(true)`), and drags (`openNewSessionTile`), none a person presses to start a conversation. Say if you want any of them sent to the Chief.
- **Chief with no chat yet:** `newConversation.chief-chat.joybot.test.tsx`: through the real `bindNewConversation` and `openAgentChat`, the one `session.create` has `profile: default`, `cwd: <her folder>`, `cwd_explicit: true`; with no folder nothing is created and "Couldn't open this conversation" shows. Stop condition did not trigger.
- **Debt:** a failed open of the Chief's chat uses the roster's existing words, no new sentence. Owner: orchestrator.
- **Where each rule lives:** 1 the chip's i18n; 2 the one constant; 3 `slashOffer.ts` and the box; 4 `newConversation.ts`, every entry only asks.
- **Not run:** the real app (nothing on screen was seen); the full `test:ui`.

### Checks I ran (the worker's, not the orchestrator's verification)

From `apps/desktop`, Node 26.13.1, pnpm 12.15.0 (this machine's default Node 24 and pnpm 12.16 are refused by the repo):
- `pnpm run typecheck`: exit 0, needs `NODE_OPTIONS=--max-old-space-size=6144` (the default heap ran out of memory).
- `pnpm run lint` on the 28 files changed: 0 errors, 2 warnings, both old (`git-owner-push.test.ts:538`, `use-session-actions/index.ts:2822`).
- `vitest run --project ui src/plugins/joybot src/app/chat src/store`: `Tests 8 failed | 6212 passed`, `Test Files 3 failed | 616 passed`. The 8 are in `src/store/{active-route-config-writes,connections-new-chat-route,connections-route-scope}.test.ts` ("WebSocket error before open"); the same 8 fail on `a2657fcf0d`.
- My other new tests plus their neighbours (`src/app/hooks command-palette context-menu contrib/hooks session`, `src/lib/desktop-slash`): `Tests 10 failed | 1953 passed`. The 10 are in `profile-rail-fresh-chat-owner.test.tsx` and `ambient-local-owner.test.tsx`; the same 10 fail on `a2657fcf0d`.
- `vitest run --project electron electron/git-owner-push.test.ts`: 21 passed.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"`: prints nothing.

### Send-back 1 (4 December 2026, Sonnet 5.5). Code commit `f034360c63`

- **What `main` did for Ctrl+N inside a Workspace (read, not run):** `use-keybinds.ts` `session.new` called `startFreshSession`, which navigates to `/`, the engine's blank new-conversation screen. A first message there went through `createBackendSessionForSend`, whose folder is `$currentCwd || resolveNewSessionCwd()`. In Joyfillia `resolveNewSessionCwd()` is `''` (the engine's project scope knows no Joyfillia Workspace), so it was the last live conversation's folder if one was open, else none, and since 275 slice 4 a create with none is refused. So: the engine's blank screen, then a refusal or a start in whatever folder was last live. Never a Session in the shown Workspace.
- **My error:** I used `resolveNewSessionCwd() === ''` as "no folder", which is true inside every Workspace. Removed, with its SDK line (`sdk/index.ts` is back to its state before item 4).
- **Fix, one rule in `plugins/joybot/newConversation.ts`:** the sidebar publishes the Workspace the list shows (`setOpenWorkspace`, from `shell/Sidebar.tsx`): its folder and the Agent the quick action "New Session" uses (first Member, else the first Agent). All entries ask `startNewConversation`: a Workspace with a folder is shown, so `startSession(agent, folder)` (`host.newChatInFolder`, Free's limit checked, never a create with none). Otherwise (Home, or a Workspace with no folder) the Chief of Staff's chat. The engine's own start now runs only when nothing is bound.
- **The decided case:** the list shows "Bakery site" while the pane shows an Agent's own chat: a new Session in "Bakery site" (the pane is not asked). Tested.
- **Quick entry, decided:** with a Workspace shown, its words are put in the new Session's message box, not sent, and the quick entry is told `ok: false, code: 'placed-in-draft', retryable: false` ("Your words are waiting in the message box of a new Session."). Say if you want another answer.
- **Red first:** 4 tests in `shell/Sidebar.test.tsx` failed before the code (Chief's chat opened with a Workspace shown, `startIn` never called); 18 after. The six entry tests now prove each asks the one function; `newConversation.test.ts` and `newConversation.chief-chat.joybot.test.tsx` prove the rule and, through the real wiring, that a Workspace start calls `newChatInFolder` with its folder and no create is sent.
- **Checks:** typecheck exit 0 (heap 6 GB); eslint 0 problems on the 14 changed files; `vitest run --project ui` over `src/plugins/joybot src/app/chat src/store src/app/hooks src/app/command-palette src/app/context-menu src/app/contrib/hooks src/app/session src/lib/desktop-slash`: `Tests 18 failed | 8174 passed`, the 18 are the same 18 in the same 5 files you named; electron `git-owner-push.test.ts` 21 passed (unchanged); engine diff prints nothing.
- **Not run:** the real app.

## Verification

- **5 December 2026, the orchestrator, `18bc9565b4` merged with `main` (tree `0ca3e036d94`), on Windows:** electron (`git-owner`, the door, the relay) 128 passed, 1 skipped; ui over eight folders 8,118 passed, 18 failed in 5 files, and the same 18 fail on `main` (run by me on `11475d92d0e`); typecheck 0; eslint 0 errors, 2 old warnings, on 28 files; the engine untouched. The diff read: no dependency, key, skipped test or debug code.
- **By hand on the second app:** "Asks first" reads the new words; `/status` gives the note, the words stay, nothing is sent (picture `296-slash2.png`); Ctrl+N and Ctrl+T on Home open the Chief of Staff's chat (`296-n.png`). **Fails:** Ctrl+N from a Session inside the Workspace "Bakery site" leaves it for the Chief of Staff's chat. Item 2 (the two minutes) checked by its test only.
- **Send-back 1, 5 December.**
- **Send-back 1 checked, 5 December 2026, the orchestrator, `0b259c53b0` merged with `main` (tree `8e3b658401a`), on Windows:** electron 128 passed; typecheck 0; eslint 0 errors on 29 files; ui 8,092 passed, 23 failed in 8 files: 5 files are `main`'s 18; the other 3 came after a heap out-of-memory error in that run, and each passes alone with the second app closed (`SignIn.test.tsx`; `gateway-background-reconnect.test.ts` 8 of 8; `use-composer-submit.send-then-close.test.tsx` 7 of 7 on the second try, after one try with 2 timeouts right after the app was stopped; 7 of 7 on `main` too). A flake under load, not this brief's.
- **By hand on the second app, that build:** Ctrl+N from a Session in "Bakery site" stays in the Workspace and gives "On Free, a Workspace has 5 open Sessions. Close one, or get Pro.", as the New Session button does there; Ctrl+N with "Evening cakes" shown opens "New Session, Stella is ready in the Evening cakes folder" (picture `296-ws6.png`). Seen once, not a fault of this brief: pressed while the staff list still read "Starting your Agents…", the key opened the Chief of Staff's chat.
- **Diff of the fix read:** in scope, no dependency, key, skipped test or debug code; the engine untouched. **Merged, 5 December 2026.**

