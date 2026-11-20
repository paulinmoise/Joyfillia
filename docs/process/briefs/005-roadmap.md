# 005: the Roadmap (stage 3, phase 7)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A new table, a tool Agents use, and a page; nothing leaves the computer
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

Each Workspace gets a Roadmap that the Owner and his Agents share, as drawn on JF-03: five columns, cards with a priority and an area, Agents moving their own cards, a card handed to a Session in one press, and "Tidy".

## Read first

- `docs/plan/stage-3-design.md`, item 7, and `design/screens/JF-03-roadmap.png` (the drawing to match; it is approved and locked)
- `docs/plan/stage-3-plan.md`, "Where the code goes" and "Phase 7"
- `docs/engineering/stage-3-ground.md`, section 4
- `joybot-engine/addon/joybot/store.py`: how a table and its migration are added (see the `CREATE TABLE` lines and the list of migrations)
- `joybot-engine/addon/joybot/dashboard/plugin_api.py`: the pattern for doors
- How the add-on gives Agents a tool today: find it from `joybot-engine/tests/test_mission_tool.py`
- `apps/desktop/src/plugins/joybot/plugin.tsx` (how a page is registered, line 83) and `screens/Mission.tsx` with its test (the pattern for a page of ours)
- `apps/desktop/src/plugins/joybot/ui/tokens.css` and `design/README.md`, "Rules for a new screen"
- `docs/GLOSSARY.md`

## In scope

- `joybot-engine/addon/joybot/store.py` (one new table and its migration), a new `joybot-engine/addon/joybot/roadmap.py`, doors in `plugin_api.py` under `/roadmap/...`, the Agents' tool for cards, and their tests in `joybot-engine/tests/`
- `joybot-engine/addon/joybot/VERSION`: raise it from 53 to 55 (another job takes 54)
- New files under `apps/desktop/src/plugins/joybot/` for the page and its test; `plugin.tsx` to register it; the Workspace's places in the list so "Roadmap" opens it, with "N in progress"
- "Approach" and "Report" in this file

## Not in scope

The engine's task board and Missions' board code (`board.py`), every file not named above, the engine's folders, the engine's app outside the plugin, existing tests, CI config, lint and type rules, the locked drawings.

## Constraints

- A card: title, column (Idea bank, Backlog, In progress, Testing, Done), priority (Must-have, Nice-to-have, Considering, Unlikely), area (a short word), who is on it (an Agent, or nobody), the Session it was handed to, times. One Workspace's cards are seen only from that Workspace.
- An Agent's tool can add a card, and move or change only a card it is on. The Owner can do everything from the page.
- "Hand to a Session" starts a new Session in the Workspace with the card's title and text as its first message, and marks the card In progress with that Agent on it. Use the existing way the plugin starts a Session in a folder (search `newChatInFolder`).
- "Tidy" sends one message to the Chief of Staff asking it to compare the board with what was really done and move what is wrong, saying what it moved. It changes no card by itself.
- "Testing" shows "Try it" and "Send back" on a card, as drawn; "N need you" in yellow counts cards in Testing. Yellow means only "this needs the Owner".
- Nothing on sample data: a Workspace with no cards shows an honest empty state and "New card".
- Only existing tokens and parts; the look of JF-03.
- No new dependency. No other product named.
- Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`, then `pnpm install --frozen-lockfile` (about 4 minutes). Never print the first file's contents or write them anywhere. Another worker runs tests on this computer: never run the full `test:ui`.

## Skills to load

`tdd`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (1,377 in the baseline, plus yours), with tests that an Agent cannot move a card it is not on and that one Workspace's cards are not seen from another.
2. From `apps/desktop`: `pnpm run typecheck` passes; `pnpm run lint` shows no error; `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of the page's empty state, the five columns, "Hand to a Session" and "Tidy".
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look on the real app is checked by the orchestrator, beside JF-03.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

**Files.** Add-on: `store.py` (migration 12: table `roadmap_cards` with id, workspace_id, title, text, column, priority, area, agent, session_id, created_by, created_at, updated_at; CHECKs on column and priority; index by workspace), new `roadmap.py` (`Roadmap(store)`: list/add/change/move/delete for the Owner; `for_agent(agent, workspaces)` that sees only the Workspaces the Agent is a Member of and changes only cards it is on), doors in `plugin_api.py`: `GET /roadmap/{workspace_id}`, `POST /roadmap/{workspace_id}/cards`, `PATCH /roadmap/cards/{id}`, `DELETE /roadmap/cards/{id}`, `POST /roadmap/cards/{id}/handed` (marks In progress, the Agent and Session). The tool: one `roadmap` tool (`list`, `add`, `move`, `change`) in `roadmap.py`, listed in `get_tool_schemas` and routed in `handle_tool_call` of `addon/joybot/__init__.py` (the only way the add-on gives Agents a tool; that file is not named in "In scope", but "the Agents' tool" cannot be added without it: two lines). Tests `tests/test_roadmap.py` and `tests/test_roadmap_tool.py`. `VERSION` 53 -> 55.
Desktop: new `roadmap/api.ts`, `roadmap/model.ts` (columns, counts, "N need you"), `screens/Roadmap.tsx` with `Roadmap.test.tsx`, a small `screens/CardDialog.tsx` (new and edit card, "Hand to a Session" with a choice of the Workspace's Agents), i18n words in `i18n/en/` (a new `roadmap.ts` joined where the others are), `plugin.tsx` (route `/roadmap`), `shell/Sidebar.tsx` (a "Roadmap" place above Brain when a Workspace is open, trailing "N in progress"; a `JOYBOT:` comment is not needed, it is the plugin).

**Order of slices.** 1 table + `Roadmap` for the Owner (pytest: cards per Workspace, a Workspace's cards not seen from another, bad column/priority refused). 2 the Agent's rules + tool (pytest: an Agent moves its own card, is refused on a card it is not on, cannot see or add in a Workspace it is not a Member of). 3 doors (pytest through the router, like the existing door tests). 4 page: empty state + "New card", five columns with counts, cards with priority · area and who is on it, Testing with "Try it" / "Send back" and yellow "N need you" (vitest). 5 "Hand to a Session" and "Tidy" (vitest with `startSession` and `sendToChiefOfStaff` stood in for). 6 sidebar place with "N in progress". Then Done when and the fast loop.

**Decisions I will take unless corrected.**
- *Tidy needs the Chief of Staff to move cards it is not on.* The rule "an Agent moves only cards it is on" then blocks Tidy. I propose: the Chief of Staff (`default`) may move any card of any Workspace, as it acts for the Owner; every other Agent only its own. A ledger ruling.
- *"Hand to a Session" and the first message.* `newChatInFolder` only puts the words in the new Session's message box; nothing sends them. I propose to open the Session with `startSession(agent, folder, words)` and send the words with the existing sender (`createSender`, the way Home sends), falling back to leaving them in the box with the Owner told, as Home does. The card is marked In progress with that Agent when the press is made; the Session id is stored when the sender gives it.
- "Try it" opens the card's Session (or a new one in the folder when it has none); "Send back" moves the card to In progress. "Any priority", Search and Inbox in the drawing's top bar: Search and "Any priority" filter on the page; Inbox is the existing one if the Bar has it, else left out (stated in the report).
- Done shows the last 4 and "N more", as drawn.

**Risks.** Brief 004 also raises `VERSION` and may add a migration: if it adds one, the migration numbers collide at merge (whoever merges second renumbers). The sender on a brand-new Session: Home's comment says a fresh conversation can drop a send while connecting; I reuse its waiting, not a new one. No dependency, no engine folder.

**The check.** Done when 1-3 exactly as written, then the fast loop (typecheck, lint, joybot vitest, pytest, the engine diff).

## Report

**Commits:** `df6d6babd4` (add-on: table, rules, doors, tool), `8e2ae7121d` (page, list place, Hand to a Session, Tidy), `da2b8b7a44` (migration fix, folder test).
**Done when, run on 21 Nov 2026:** 1. pytest: `1428 passed in 289.63s` (baseline 1,377 + 51 new; tests prove an Agent cannot move a card it is not on and one Workspace's cards are not seen from another). 2. typecheck `exit 0`; lint `0 errors, 380 warnings`, `exit 0`; joybot vitest `Test Files 67 passed (67)`, `Tests 1048 passed (1048)`, with tests of the empty state, the five columns, Hand to a Session and Tidy. 3. engine diff printed nothing.
**Existing tests changed, both approved by the orchestrator:** `test_mission_tool.py:65` names every Agent tool, so it now names `roadmap` too (extends, weakens nothing). `test_store.py:463` rolled back to `len(_SCHEMA) - 1`, which assumed the folder step is last; it now sets `10`, the version before the folder step, with a comment.
**Approach changes:** `__init__.py` grew 14 lines, not 2 (the tool needs a handler beside its list entry). Migration 12 uses `IF NOT EXISTS`, so a store rolled back below it reopens cleanly. The sidebar count polls the API itself, not through the page's query: the sidebar's existing tests render with no query client, and that broke 12 of them.
**Not done / left out:** the drawing's Inbox button; the icon is the existing grid icon (no board icon exists). Nothing checked on the real app.
**Not seen failing first:** the page's tests were written after the page; the add-on's tests ran before the fixes they caught.
**Security:** every door validates its fields, checks the Workspace exists and puts only a Member on a card; no paths, shell or network. An Agent's tool sees only its Workspaces and changes only its own cards (the Chief of Staff any card). A card an Agent wrote becomes the first message of the Session it is handed to: the Owner presses the button and sees the text first, but it is a channel from one Agent to another.
**Surprising:** the computer restarted mid-job; the environment set itself up again. Nothing in files asked me to do anything.

### Send back 1

**Commits:** `5ee68c0969` (one bar, wider Testing), `7883e73020` (tests use no global `document`).
**One bar:** the app's bar is the plugin's own `shell/Bar.tsx`, so nothing outside the plugin was touched. On `/roadmap` it shows the grid icon, "Roadmap" and "You and your Agents share this board.", the way Brain's title is set. The bar now holds an empty place (`shell/barSlot.ts`) that the open page fills: the Roadmap draws Any priority, Tidy and New card into it through a React portal. The Roadmap's own second bar is gone. With no bar on screen (tests) the controls fall back to a row on the page.
**Search:** the page's own search box is removed, and its words filter with it. The bar already has Search (quick actions) and Approvals, which stand where the drawing has Search and Inbox, so the one bar has one search.
**Testing:** the column is 1.4 times as wide as the others (`grid-cols-[1fr_1fr_1fr_1.4fr_1fr]`), and Try it and Send back sit on one line (`flex-nowrap`).
**New tests:** controls go into the bar and the page draws no title of its own; the buttons sit on one line in the wider column; the bar names the Roadmap with its line and holds the controls.
**Done when, run again on 21 Nov 2026 after `5ee68c0969`:** 1. `1428 passed in 295.80s`. 2. typecheck `exit 0`; lint `0 errors`, `exit 0`; joybot vitest `Test Files 68 passed (68)`, `Tests 1052 passed (1052)`. 3. the engine diff printed nothing. After `7883e73020` (tests only): eslint on both files `exit 0` with no warnings, typecheck `exit 0`, both files' tests `15 passed`.
**Not checked:** the look on the real app (not started from this worktree: it would replace the running engine).

### Send back 2

**Commit:** `8b70d035a7`.
**Why a good send read as a failure (faults 2 and 3):** in the main pane the app's "focused session id" is the selected Session, and a brand-new Session gets one only once the engine has made it, which can be after the sender's 5-second confirm window. My check wanted that id and "busy" together, so a send that went timed out as a failure. On that false failure the sender put the words back in the box and showed the warning. While the new Session is still a draft, "busy" already reads the draft's own turn. The fix (`newSessionSender` in `roadmap/session.ts`) counts the send as gone when the Session on screen starts its turn while it is still the draft (no id) or under a new id. A Session that was already at work before does not count. The card waits up to 30 seconds for the new id; without one it keeps no Session.
**Fault 1:** "Hand to a Session" now saves what the dialog holds first. If the save fails it hands nothing and says "The card could not be saved, so it was not handed to a Session. Try again."
**Tests, seen failing first:** 5 sender tests (counts a draft's turn with no id as gone; leaves the box empty; counts a new id; keeps the words and warns only on a true failure; ignores another busy Session), all failed (`newSessionSender is not a function`); 2 dialog tests (saves before handing; refuses plainly) failed on the real old behaviour. My earlier hand test now answers the save, since Hand saves first.
**Done when, run on 21 Nov 2026 after `8b70d035a7`:** 1. `1428 passed in 354.06s`. 2. typecheck `exit 0`; lint `0 errors, 380 warnings`, `exit 0`; joybot vitest `Test Files 68 passed (68)`, `Tests 1059 passed (1059)`. 3. the engine diff printed nothing.
**Process slip:** a background check run from before the restart of my turn was still alive and overlapped my pytest run for a while. Only the foreground results above are reported.
**Not checked:** the real app.

## Verification

21 November 2026, orchestrator.
- Add-on: `1478 passed` with 004 merged (run after send back 1; the add-on has not changed since).
- In the worker's worktree at `4d0c1dc55f`: `pnpm run typecheck` exit 0; `pnpm run lint` `380 problems (0 errors, 380 warnings)`, the baseline; joybot vitest `Test Files 68 passed (68)`, `Tests 1059 passed (1059)`. With 008 merged beside it: `70 passed`, `1079 passed`, typecheck exit 0.
- The engine diff printed nothing. Removed test lines in send back 2: an import and a stand-in's shape, nothing weakened.
- Real app, Workspace "Zz check": send back 1, one bar and Testing's buttons on one line, as on JF-03. Send back 2: a new card "Price note", words typed in its dialog and not saved, then Hand to a Session to Shema: the new Session received the title and the words, Shema wrote the file, no warning showed, the message box was empty, and the card stands In progress with Shema on it.
Accepted. VERSION resolves to 55 at merge (004 took 54).
