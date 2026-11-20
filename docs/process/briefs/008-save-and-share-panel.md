# 008: Save and share, on screen (stage 3, phase 3, first part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen on doors that are built and reviewed; nothing leaves the computer in this job
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

The Owner sees what changed in a Workspace's folder in plain words, saves it with a line, undoes all of it, and reads the list of saves, in the Files tool, as drawn on JF-11. This job uses the history doors built in brief 004. Get the latest, Share and Ask for a review are a later job.

## Read first

- `docs/plan/stage-3-design.md`, item 6, and `design/screens/JF-11-save-and-share.png` (approved, locked: match it)
- `docs/plan/stage-3-plan.md`, "Phase 3"
- `joybot-engine/addon/joybot/history.py` and its doors under `/folders/history/` in `dashboard/plugin_api.py`: what each returns and refuses
- `apps/desktop/src/plugins/joybot/shell/FilesPanel.tsx` and its test: the Files tool this view belongs to; its foot has "N files changed" and "See what changed" on the drawing JF-06
- `apps/desktop/src/plugins/joybot/files.ts`: the pattern for calling the add-on's doors from the plugin
- `apps/desktop/src/plugins/joybot/ui/tokens.css`, `design/README.md` "Rules for a new screen", `docs/GLOSSARY.md`

## In scope

- New files under `apps/desktop/src/plugins/joybot/` for the view, its calls and its tests
- `shell/FilesPanel.tsx` (and its test) to open the view from "See what changed" and come back to the files
- The plugin's words in `i18n/en/`
- "Approach" and "Report" in this file

## Not in scope

The add-on (`joybot-engine/`): if a door is missing or wrong, stop and report. The engine's app outside the plugin, the engine's folders, every other file, existing tests (add, do not change), CI config, lint and type rules, the locked drawings.

## Constraints

- The view, as drawn: title "Save and share" and "What changed, in plain words"; "Not saved yet" with the count and "Undo all"; one row per change; "What this save is about" with the line and "Save"; "Saved", newest first, each marked "Only here" or "Shared"; a foot that says how many saves are only on this computer. "Get the latest", "Share them" and "Ask for a review" are not shown in this job.
- A row says the file and what kind of change it is (changed, new, removed, renamed). The sentence "what changed" and "who changed it" come later from the Agent; until then the row shows the file's name in plain words and its kind, honestly, and no made-up sentence.
- The line of a save: the box is empty with a hint, and Save stays off until there is a line. (The Agent's proposed line comes with the team work.)
- A folder with no history: the view says so in one sentence and offers "Start keeping its history", which calls the `start` door and says once what that does ("Joyfillia keeps a history of this folder in a hidden folder inside it."). It never starts one by itself.
- Undo all asks once ("Undo every change since the last save? You can bring them back.") and, after it, shows "Bring them back" until the next change or save.
- A refusal from a door is shown in its own words.
- Only existing tokens and parts. No new dependency. No other product named.
- Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`, then `pnpm install --frozen-lockfile` (about 4 minutes). Never print the first file's contents. Another worker runs tests on this computer: never run the full `test:ui`.

## Skills to load

`tdd`

## Done when

1. From `apps/desktop`: `pnpm run typecheck` passes; `pnpm run lint` shows no error; `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of: the list of changes, Save off without a line, Save calling its door, Undo all asking first and then offering "Bring them back", the folder with no history, a refusal shown in its words.
2. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look on the real app is checked by the orchestrator, beside JF-11.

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
