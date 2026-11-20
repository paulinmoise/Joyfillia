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

(The worker writes this, commits it, and stops until it is approved.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
