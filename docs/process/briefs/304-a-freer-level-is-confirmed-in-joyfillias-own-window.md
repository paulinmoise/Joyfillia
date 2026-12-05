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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
