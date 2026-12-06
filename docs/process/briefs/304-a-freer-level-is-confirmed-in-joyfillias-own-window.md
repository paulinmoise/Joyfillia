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

Read in the code on 5 December 2026; nothing run. Opus 5.5, high.

**1. Every road from the app's window (or a command at Low) to less asking.** Order of freedom: Reads only < Asks first (`manual`) < Changes freely (`smart`); on the plan, anything but Reads only asks nothing inside the folder.
- Open, closed by this brief: (a) `config.set approvals.mode smart` (`socket-door.ts:283`). (b) `PUT /api/plugins/joybot/agents/{id}/reads-only {false}`: the add-on's whole prefix is one line (`api-door.ts:86`); Reads only to Asks first, and on the plan to "Works in its folder", which asks nothing (`plugin_api.py:1312`). (c) `PUT .../agents/{id}/thinks {plan}` (`AsksFirst.tsx` thinkOn): an Agent not reading only goes from cards to none. (d) `PUT .../plans/new-agents {plan}`: every Agent hired after asks nothing; the window can hire (`profiles.create`) and then write to it.
- Already closed: `approvals.mode off` and `yolo` (`socket-door.ts:283`, tests); `/yolo`, `/approvals`, `/config` (`SLASH_COMMANDS`); `cli.exec` (one command); `plugins.manage` (list only); `session.create` `yolo` (review 289); "always" and session allows, the permanent allow-list: only main's window answers, `once` or `deny` (282, slice 4); `PUT /api/config/raw` and toolsets PUT: not on `api-door.ts`; `config.yaml`, `command_allowlist`, shell hooks, a profile's own files: in the data folder, a wall at Low on Windows; `HERMES_YOLO_MODE` and `--yolo`: main starts the engine.
- **Still open after this brief, wider than it: the Owner's terminal.** `hermes:terminal:start/write` (`preload.ts:585-591`) gives a driven window a shell at the Owner's level, so `hermes config set approvals.mode off` stays one road (known issues, 27 November, (e)). So this closes the last road *through the engine's doors*, not every road. Not closable here; the orchestrator's to brief.

**2. The shape.** One rule, one owner: `electron/asking-level.ts` (pure, no Node, so `socket-door.ts` and `api-door.ts` import it): `Level`, `loosens(from, to, onPlan)`, and the values the window may send because they never loosen. Then:
- The window's doors take only careful values: `config.set approvals.mode` `manual` only; `reads-only` `{true}` only; `thinks` `{key}` only; `plans/new-agents` `{key}` only. A change to a more careful level stays free and immediate.
- A freer choice: the chip calls a new bridge `asking:loosen {agentId, to}` (`preload.ts`, `main.ts`). Main checks the sender as `bringForward` does (an app window's main frame), the id against `AGENT_ID`, reads the current level itself (its own engine connection, `config.get`; `handleHermesApiRequest` for reads-only and thinks), never the window's "from". Not looser: `'not-needed'`.
- New `electron/setting-door.ts` keeps the questions: one per Agent (a second ask waits on the first, no second window), 8 at most, one new question a second. On yes it reads the level again: if it moved since shown, nothing is written (`'kept'`). It writes careful-first-loosest-last: `config.set smart` while Reads only still holds, then `reads_only false`; a failure half-way leaves the careful one. Answers: `changed | kept | refused | failed`.
- **One window stack:** yes. `approval-window.ts` shows a `Question` = `{card}` or `{setting}`; `press()` already ends in one callback, so the door's `answer` becomes the question's own. Same rules for both, unchanged code: a pointer press seen by main or Alt+A, in front and visible, a second after showing with focus, Escape and the close box = "Don't change", no yes with debugging open. What is shown is never swapped; the next shown is the oldest card, then the oldest setting. `DialogWords` stays the page's one shape: `settingWords()` in `approval-words.ts` fills it with no command, so Allow is on once shown (`dialog.ts` `update`: an empty, hidden box reads as read to its end; read, not run: slice 3's first test).

**3. The plan's two choices.** "Reads only" is careful: free. "Works in its folder" from Reads only is the loosening: confirmed, and it writes only `reads_only false`. Today it also writes `config.set smart` (`AsksFirst.tsx` choose with `mode` `manual`), silently changing the key level the Agent gets back later: fixed in slice 2.

**4. What the person reads** (JF-31's window, 640 by 720, same badge, sections, footer; for the Owner's yes):
- Badge "Needs your answer". Title "Let {Agent} change things more freely?" Plain "You chose this in Joyfillia. Nothing changes until you answer here."
- Section label "Which Agent" (now a word from main, was fixed "Who is asking"): the initial and the name.
- Section "What will change": bold "From “{from}” to “{to}”", then one line per case:
  - to Changes freely: "{Agent} will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you. In all of {Agent}'s conversations."
  - Reads only to Asks first: "{Agent} will be able to change files and run commands. It asks you before a command that looks risky or that leaves its folder."
  - to Works in its folder, or onto the plan: "{Agent} will change files and run commands in its Workspace's folder without asking you. It cannot send anything."
  - new Agents on the plan: title "Start new Agents on your plan?", the same line for every Agent hired from now on.
- No command box, no "more below". Note "This window is Joyfillia's own. An Agent cannot press it." Buttons "Don't change" and "Change it" with Alt+A.
- Under the chip while it waits: "Answer in Joyfillia's window to change this." Refused or failed: the chip's own `failed` line.
- **For the Owner:** today's hint "It asks you only before a command that looks risky" is not true of `smart`: its model allows the engine's risky-looking commands without a card (282, measured). The words above say so.

**5. Stored level.** It lives in the Agent's `config.yaml` and the add-on's store, both in the data folder (a wall at Low). Without main nothing reaches the engine from the window, so nothing loosens. A question when the app quits, or whose page fails twice, is dropped: nothing changes ("Nothing was changed", the PAGE_NOT_SHOWN box with that word). An Agent already at Changes freely on an older install is kept as is: who set it cannot be known, and a silent reset undoes a person's choice. Rejected: a one-time reset to Asks first (the Owner may prefer it; one line).

**Slices**, each test first, each end to end:
1. `asking-level.ts` and the doors: the window's `config.set smart`, `reads-only false`, `thinks plan`, `new-agents plan` refused. Replaces `socket-door.test.ts:43` (smart passes) and `AsksFirst.test.tsx:98`, `:170` in the same commit; the chip says "not changed" until slice 3.
2. `setting-door.ts`, the bridge, main's reads and writes; `AsksFirst.tsx` calls it for a freer choice, the plan chip fixed.
3. The window's `Question`, `settingWords`, the page's section label; the words after the Owner approves the drawing.
4. `thinks` and `new-agents` onto the plan through the same question (or a brief of its own: the orchestrator's choice).
Tests: `asking-level.test.ts` (each pair, plan); `socket-door`, `api-door` (refused and careful passes); `setting-door.test.ts` (sender, `not-needed`, one per Agent, order of writes, half-way failure, level moved); `approval-window.test.ts` (each press rule for a setting, no swap, card first); `approval-words.test.ts`; `AsksFirst.test.tsx`.

**Risks.** A careful change blocked by a wrong `loosens` (tests per pair). The window's own `config.get` read is a lie it can tell itself only. A queue that hides a card: cards go first. Two writes not atomic: careful-first order. Debt: the terminal road above.

**Measured on Windows by the orchestrator:** the chip to Changes freely opens the window, in front, with the words; Alt+A or a click under a second does nothing; "Change it" sets `smart` (the chip and `config.get` agree); "Don't change", Escape and the close box leave `manual`; a card waiting shows first, then the setting; from a scratch Low command driving the window (as in 282) `config.set smart` and `reads-only false` are refused and logged; Reads only to Asks first, and on the plan, the same; the app quit with a question open changes nothing.

## Report

6 December 2026, Opus 5.5, high. Slices 1, 2 and 4's doors built; slice 3 (page, words) not started. Commits `af27228dfa` (slice 1), `8981f726f6` (slices 2 and 4). Nothing merges before slice 3.

- **Built.** `asking-level.ts`: the one rule (`loosens`, `WINDOW_MAY_WRITE`). Doors: `config.set approvals.mode` takes `manual` only; the add-on's `reads-only {true}`, `thinks {key}`, `plans/new-agents {key}` only, no `upload` (`api-door.ts`). `setting-door.ts`: one question per Agent, 8 at most, one new a second, heard only from an app window's main frame; main reads the level itself (`engineAsking`: its own engine connection, `handleHermesApiRequest`); at a yes it reads again, writes nothing if it moved, else careful-first (read only taken back last). Bridge `askToLoosen` (`preload.ts`, `main.ts`, `global.d.ts`). Chip: freer and "onto the plan" ask main; careful written directly; plan's "Works in its folder" no longer writes `smart`.
- **One change inside the approach:** an ask that does not loosen but the window may not write (an Agent that reads only, onto the plan) is written by main with no question.
- **Replaced tests (old meaning, then new):** `socket-door.test.ts` "the frames the beta sends are on the list": `config.set smart` passed, now `manual` there and `smart` in the refused list. `AsksFirst.test.tsx`: "writes a setting for commands to the engine, and takes read only back" (wrote `smart`, took read only back), now "writes only the careful setting…, never takes read only back". "change the setting, show it at once…" (Changes freely written and shown), now "ask main…, keep the level shown until it is answered…, then show it". "go back and say so when the change is not taken" (a freer change failing), now a careful one; the freer failure has its own test. "puts the Agent on the plan and shows it at once", now "asks main to put the Agent on the plan, and shows it once it is changed".
- **Stop and report, outside scope:** four other callers put Agents on the plan through `plans/api.ts` and are now refused by the door: the hire (`hermes.tsx` `startThinking`, when new Agents start on the plan), team start (`SplitDialog.tsx`), `AccountAgents.tsx`, `AiAccounts.tsx` (new Agents). Not changed. Proposal: `plans/api.ts` sends "plan" through `askToLoosen`, one place. Two decisions: a hire would ask once per Agent although new Agents on the plan was already confirmed (main could pass an Agent hired since, seen as `profiles.create` in the relay); a team start with several workers hits the one-a-second limit.
- **Proposed word, the Owner's:** under the chip "Answer in Joyfillia's window to change this." (`i18n/en/shell.ts`).
- **Debt:** `socket-door.ts` imports nothing, so `manual` is written there; `asking-level.test.ts` holds the two equal. Until slice 3 a question waits unseen and the chip says so.
- **Checks (Linux, Node 26.12.1).** `vitest --project electron` on the 9 door, relay, approval and new files: 287 passed. The 24 files that read `main.ts`/`preload.ts`: 559 passed, 1 failed (`portal-session-live`: `xauth command not found`; fails the same without the change). `vitest --project ui src/plugins/joybot`: 189 files, 2324 passed. `tsc -p .` and `tsconfig.electron.json`: exit 0. `tsconfig.e2e.json`: 19 errors, all in `tests-js/` and `tests/install/`, the same 19 without the change (types missing from this install). `eslint` on every changed file: clean. Engine and add-on: `git diff origin/main...HEAD` on their folders prints nothing.
- **Teeth:** 5 of 5 rules of the setting door broken one at a time each failed a test; the 7 new chip tests fail on the old chip.
- **Not run:** the real engine (main's `config.get`/`config.set` on its own connection tried against stand-ins only; whether the engine takes `profile` on a connection dialled for another Agent is for the Windows measure), Windows, the add-on's tests (not changed), the full `test:ui`.
- **Today / next:** closes the engine's doors to a freer level from the window. Next: slice 3 plugs a `setting` question into the Approval window through `view`/`answer`; the rule lives in one module.

**Round 2, 6 December 2026** (the orchestrator's decisions 1 to 5). Commit `cf1f58c704`. Slice 3 not started; `main` not merged.

- **`plans/api.ts` is the one place that sends "plan" to main** (`loosen.ts` holds the bridge call). The chip, the hire, team start (`SplitDialog.tsx`), `AccountAgents.tsx`, `AiAccounts.tsx` work again. Each shows only "Answer in Joyfillia's window to change this." while waiting. On "kept" nothing is said and a team is not started; on a failure the screen's own failure line.
- **How main knows an Agent is new:** `socket-door.ts` marks a `profiles.create` frame with its name; `socket-relay.ts` tells main (`hired`) only on the engine's own answer to that request id, `ok: true` with the same name, from a local engine (a label with no connection). The engine creates a name only when no Agent has it (`methods_profiles.py`, `FileExistsError`), and the window has no road to delete an Agent, so an old Agent never looks new. Main then puts it on the plan with no question only if: created at most 10 minutes ago, still at a new Agent's level (Asks first, not reading only, on a key), and "new Agents on the plan" is the default, read by main. Used once.
- **Rule for a team start:** one ask for the whole start. Each worker going onto the plan whose level after it is no freer than its own now or its lead's now (`freedom`) is written by main with no question; the rest are one question, `kind: 'team'`, naming the lead and those workers; a yes writes them all, or nothing if any moved. A lead that reads only gives nothing. Workers going back on a key are written by the window, first.
- **No rate-limit failure:** a new question now waits for its second after the last one, instead of being refused. Eight waiting is still the cap.
- **For the Owner, slice 3's words (the place is built, no words):** the team question, e.g. "Let {names} work on your plan for this team?" with "On your plan they change files and run commands in the Workspace's folder without asking you. They cannot send anything."
- **Replaced tests (old meaning, then new):** `SplitDialog.test.tsx` "starts the workers exactly as the Owner left them…": `setThinks(shema, plan)` per worker, now one `putTeamOnPlan(default, [shema])`. `setting-door.test.ts` "at most one new question a second…": refused within the second, now "a new question waits for its second…". `AsksFirst.test.tsx` "asks main to put the Agent on the plan…" (round 1's): the bridge called from the chip, now through `plansApi.setThinks`.
- **Checks (Linux, Node 26.12.1):** `vitest --project ui src/plugins/joybot`: 191 files, 2333 passed. Electron: 11 door, relay, approval, gateway and new files, 350 passed, 3 skipped. `tsc` app and electron: exit 0; e2e: the same 19 errors in `tests-js/`, none elsewhere. `eslint` on the 17 changed files: clean. Engine and add-on: no diff.
- **Teeth:** 9 rules broken one at a time (the default read, the hire, its 10 minutes, its one use, the new Agent's level, the lead rule twice, a team naming its lead, the relay's name check): all failed a test after one test was added for a worker one step past its lead. The 10 new screen tests fail on the old screens.
- **Read, not run:** a new Agent copies the first Agent's provider and model but not the plan's runtime key `on_plan` needs (`_inherit_launch_model`), so it likely does not start on the plan by itself. Not run: the real engine, Windows, the full `test:ui`.

**Slice 3, 7 December 2026** (JF-33 approved). `main` merged (`9d419320da`, no conflict). Opus 5.5, high.

- **Built.** `approval-window.ts`: a `Question` is a card or a setting; same press rules (one road: `press`); a setting shown stays while it waits, else a waiting card first; "N more" counts both; a setting whose page fails twice is dropped (`setting-door.ts` `drop`, answer 'kept') and main says "Joyfillia could not show the question in its own window. Nothing was changed." `approval-words.ts` `settingWords`: the ledger's words; names from main's reads (`approval-door.ts` `namesOf`, profiles.list within 1.5 s, else ids), cut at 60, data; mascot only from the list. Page: section labels from main's words; no "Which Agent" for a team or new Agents; no key mark. Request filter, CSP and loads unchanged. `main.ts`: `onChange` to the window, `settings`, `namesOf`.
- **Word choices, the Owner's to change:** new Agents' line is the team's line ("On your plan they…"); a team of one still reads "they". Not in front, for a setting: "Nothing was changed: this window was not in front. Read the question again, then change it." (twin of the card's sentence). The chip says nothing more on 'kept' (main's box already says "Nothing was changed" on a drop).
- **Item 4.** Changed: `shell.ts` `asks.mode.smart.hint`. Left: `planNote` and `planMode` (the plan, not this level); `features.md:31` (a label list); `stage-2-design.md:41` (true); `beta-notes.md:15` (about Asks first); ledger line 169 (a past ruling, the orchestrator's); onboarding and help (no text on the level in `i18n/en`); the engine's own `hermes-bots` locales.
- **Replaced tests:** none. New: 10 window, 7 words, 2 page, 1 setting door (`drop`), 1 `namesOf`, 1 chip hint. 18 of them run on the old code: all 18 failed; the chip's failed before its word changed; the page's two and the `main.ts` one were not run red.
- **Teeth:** 6 rules broken one at a time (never swap, card first, the drop, the setting's sentence, cut at 60, the mascot list): each failed a test.
- **Real Electron (Linux, Xvfb), the real window, page, guard and setting door, engine in memory:** a picture per kind (to Changes freely; Reads only to Asks first; Works in its folder; onto the plan; new Agents; a team of two). Too soon: Escape, close box, Alt+A, a mouse click inside the second: 4 × "a press came too soon", level unchanged. App window in front then Alt+A and a click: refused, unchanged. Hidden at the yes: "not in front", shown again with the sentence. Escape and the close box after the second: 'kept'. A mouse press on "Change it": 'changed', engine set to smart.
- **Checks (Linux, Node 26.12.1):** electron project: 5142 passed, 15 failed (the same 15 as on `main`: preload `window`, xauth, uv, release identity, kernel version, file modes, a Hermes string). `ui src/plugins/joybot`: 192 files, 2339 passed. Typecheck: the same 19 errors, all in `tests-js/` and `tests/install/`. eslint on the 14 changed files: clean. Engine, add-on and `design/`: no diff.
- **Not run:** Windows, the real engine, the full `test:ui`. Today/next: one window and one press rule for both; the next kind of question is a `Question` case.

**Send-back 1, 7 December 2026** (review 310: block). Opus 5.5, high. Each fix test-first; `main` not merged (only records since).

1. **Team: no free pass.** The lead is the page's word: not read, gives nothing. Every worker going onto the plan is in the one question; nothing written before the yes; "kept" moves nobody. A write failing half-way: 'failed', and main's box names who changed. Proposed: "Joyfillia could not put the whole team on your plan. On your plan now: {names}. Not changed: {names}." (`approval-words.ts` `partlyChangedWords`).
2. **Whole level, part by part.** `asking-level.ts` `looser`: engine rise, read only taken back, onto the plan, each on its own. `level smart` on the plan asks; words name the engine's levels ("From Asks first to Changes freely"), not "Works in its folder" twice. A worker that reads only onto the plan is now asked too.
3. **Engine `off`/unknown/missing/mis-cased** = 'other', freer than smart (main and chip read exact `manual`/`smart`). Leaving it is written at once; an ask that keeps it is refused. The chip shows it as "Changes freely" (no new words); choosing "Changes freely" then does nothing, "Asks first" writes manual.
4. **`moved`** answer; the chip says your sentence. `loosened()` rejects on `moved` (`NotLoosened`), so other screens show their failure line and a team does not start.
5. **Window cannot open:** a setting is dropped at once with the same box; a card unchanged.
6. **Stella's letter:** her mascot is on the list (`faceInList` always gives one); the letter means the names read failed. `namesOf` dialled only the nameless first-engine label, while main keeps engines under the label the window's start used (often `default`). Now names are read on the setting door's connection, which tries the Agent's, then '' and `default`. Likely cause, not proven on Windows.
- **Buttons:** cannot leave the window: 16 names of 60 signs, page 1443 px in 720, buttons at 652–700 (footer sticks). "What will change" is below the fold until scrolled.
- **Replaced tests (old, new):** `setting-door.test.ts:531` "a worker that only takes what its lead already has… no question" (fixed the bug as wanted), now "the lead a page names gives no free pass…". `:539` "a worker that reads only is written at once", now "…is in the question too". "slice 4: … a question when it does not read only", now "also one that reads only". Two moved tests: 'kept', now 'moved'. "anything but smart is read as the careful setting", now "…freer than both". `asking-level.test.ts`: read only / plan hiding a rise "do not loosen", now they do. `AsksFirst.test.tsx` "reads anything it does not know as the careful setting", now "only manual is Asks first". `approval-window.test.ts` main.ts box: same box, now via `tellInBox`. `approval-door` `namesOf` test, now `namesIn` (pure).
- **Red:** the 22 new or replaced tests all fail on `9af389e7a4`'s code; nothing else does.
- **Probes again** (`/tmp/jf-probe`, the real door, engine in memory). Finding 1, team {lead ann on the plan, [bo Asks first, cleo Changes freely]}: old `changed`, 0 questions, written `bo thinks plan`, `cleo thinks plan`; now waiting, 1 question naming bo and cleo, nothing written; "Don't change": `kept`, nothing written. Finding 2, `level smart` for dee on the plan: old `changed`, 0 questions, `dee engine smart`; now 1 question, nothing written; "Don't change": `kept`, nothing written.
- **Checks (Linux, Node 26.12.1):** electron project: 5150 passed, 17 failed: the same 15 as before, plus `local-gateway-python` and `probe-prepared-native` (child processes timing out under load; both pass run alone). `ui src/api src/plugins/joybot`: 232 files, 2567 passed. Typecheck: the same 19 errors in `tests-js/`, `tests/install/`. eslint on the changed files: clean. Engine, add-on, `design/`: no diff.
- **Not run:** Windows, the real engine (so item 6's cause is not proven there), the full `test:ui`.
- **Today / next:** the rule is the whole level in one module (`looser`); a team is asked whole. Next change to a level needs no new exception.

**Send-back 2, 7 December 2026** (review 311's should-fix only). Opus 5.5, high. Only `approval-words.ts` and its test changed.

- **Fix.** `levelChange()`: the words name each part a yes loosens. Read only taken back and the plan by the chip's levels; the engine's setting by the ledger's "Changes freely" sentence whenever it rises and the chip's levels do not already say it (on a plan or not). Review 311's case now reads "From Reads only to Works in its folder", the plan's sentence, then the engine's part. An engine at `off` is named "Changes freely", as the chip names it.
- **Proposed sentences, the Owner's to change:** (a) after the chip's line when the engine also rises: "Its own setting also goes from “Asks first” to “Changes freely”: off your plan, {Agent} will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you." ("off your plan, " only when on the plan); (b) onto the plan while still reading only (until now "From Asks first to Asks first"): title "From “On a key” to “On your plan”", "{Agent} still reads only. Once it may change files, on your plan it changes them and runs commands in its Workspace's folder without asking you. It cannot send anything."
- **Test:** over all 51 pairs `looser` asks about (12 states, an `off` target refused), each part that loosens is named and no level goes to itself; plus review 311's case word for word. Both failed before the fix; 3 branches removed one at a time each fail it. Run: `pnpm exec vitest run --project electron electron/approval-words.test.ts -t "over every pair"` (from `apps/desktop`). Replaced tests: none.
- **Checks (Linux, Node 26.12.1):** the 6 approval and setting electron files: 214 passed. Typecheck: the same 19 errors in `tests-js/`, `tests/install/`. eslint on both files: clean. Real Electron: review 311's case shown (picture in my Report message).
- **Not run:** Windows, the real engine, the full suites (only `approval-words.ts` changed).

## Verification

(The orchestrator writes this: what was run, the result, the date.)

7 December 2026, the orchestrator, on Windows 11. Merged as `2e4cbc82f2`.

- Final head `12c49dbea8` merged on `main`: electron (Approval, doors, relay, setting door, asking level, API door and others) 15 files, 452 passed, 9 skipped; ui `src/api src/plugins/joybot` 232 files, 2567 passed; typecheck exit 0; eslint exit 0 on 32 files; the engine check prints nothing; no dependency change; nothing outside `apps/desktop/electron`, the plugin, `global.d.ts` and docs.
- Reviews by another model: 310 (block: a team's "lead" named by the page; an Agent on a plan set to "Changes freely" unasked), fixed; 311 (pass with should-fix: words that hid the engine's rise), fixed. Both builders' probes of the two blocked roads show them closed; review 311 ran its own.
- Real app, real engine, scratch data, on head `06f2083653` (the head after it changed only `approval-words.ts` and its test, which I ran but did not walk): the chip's corrected hint; "Changes freely" raises JF-33's question with Stella's mascot (picture: `docs/process/daily/2026-12-07-304-window.png`); Escape gives `kept`; "Change it" with the window in front gives `changed`; pressed while the window was not in front it was refused by main, the question came back, the chip said "Answer in Joyfillia's window to change this."; "Reads only" to "Asks first" asks too. From the app's window: 22 `config.set` tries on `approvals.mode` for two Agents refused by main and 10 on other keys by the engine; 12 shapes of read only false refused; "manual" and read only true written freely; `askToLoosen` with `off`, `yolo`, an unknown kind, `../default`, an empty team, a team of 200: refused; a team naming `default` as lead for two Agents: one question naming both, Escape, `kept`.
- Not run: hire and team start from their own screens by hand; "New Agents" default; a plan (the scratch Company has none); the page failing twice; two questions and a card waiting together; a packaged build; a real keyboard (presses were sent over the development debugging port, each logged as such).
