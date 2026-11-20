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

**Files**

- New `apps/desktop/src/plugins/joybot/history.ts`: the calls to the six doors under `/folders/history/` (`changes`, `saves`, `save`, `undoAll`, `bringBack`, `start`) through `call` from `brain/api.ts`, turning the wire shape into the plugin's (`was`, `by`, `at`, `shared`). Plus two pure helpers: the plain words of a path (`site/index.html` → name "index.html", place "site") and the count of saves only on this computer. `brain/api.ts` itself is not touched.
- New `shell/SaveAndShare.tsx` and `shell/SaveAndShare.test.tsx`: the view.
- `shell/FilesPanel.tsx`: a foot as on JF-06, "N files changed" and "See what changed" (count from the `changes` door, read every 4 s like the list; nothing shown when the door fails or there is no history, so the existing tests, which do not mock it, still pass unchanged). "See what changed" swaps the body for `SaveAndShare`; its "Back to the files" returns. New tests added to `FilesPanel.test.tsx`; none changed.
- `i18n/en/shell.ts`: the words, under `panel.files.saves`.

**The view, top to bottom, as JF-11:** heading row; "Not saved yet" + "N changes since your last save" + "Undo all"; one row per change: file icon, the file's name in bold, its path in mono under it, a tag Changed / New / Removed / Renamed (renamed says "was old/name"); no "who" column and no sentence, until the Agent supplies them. "What this save is about": empty box with the hint, Save off until a line is typed (trimmed), then `save`, the line cleared, both lists read again. "Saved", "Newest first": line, "by · when" (when as the Files tool already writes it: 11:42 today, 19 Nov earlier), tag "Only here" or "Shared". Foot: "N saves are only on this computer" (nothing when 0). Not shown: Get the latest, Share them, Ask for a review.

- **No history** (`history: false`): one sentence "This folder has no history yet.", the explanation once ("Joyfillia keeps a history of this folder in a hidden folder inside it."), and "Start keeping its history" which calls `start`; nothing is started without the press.
- **Undo all**: the existing `Dialog` part asks "Undo every change since the last save? You can bring them back." On yes, `undoAll`; the `kept` id is held in state and "Bring them back" shows in place of Undo all. It goes away after a save, or when the list of changes is no longer empty (a new change). Pressing it calls `bringBack(kept)`.
- **Refusals**: every door's error message is shown in a `role="alert"` line in its own words (the add-on's text arrives as the Error's message, as in FilesPanel's `create`).

**Decision needed: the heading.** On JF-11 "Save and share / What changed, in plain words" replaces "Files / Everything in…" in the panel's own header, which is drawn by `shell/ToolPanel.tsx`, outside my scope. (a) In scope: the view draws its heading as the first row inside the white card, under the panel header that still says "Files". Close to the drawing, not the same. (b) Match the drawing: a few lines in `ToolPanel.tsx` (+ one added test) so FilesPanel can tell it which view is shown and the header reads "Save and share". I recommend (b); I build (a) unless told otherwise.

**Order of slices (each: failing test, code, pass):** 1 `history.ts` helpers; 2 the list of changes with kinds; 3 Save off without a line, Save calls its door; 4 Undo all asks, then "Bring them back"; 5 no history and "Start keeping its history"; 6 a refusal in its words; 7 the saves list and foot; 8 the FilesPanel foot and going there and back.

**Risks:** the saves list is cut at 50, so the foot's count could be short on a long history: it asks for 200 (the add-on's most) and says "200 or more" at the cap. Two quick presses of Save: the button is off while a call runs. Undo all on changes the Agent is still making: the add-on handles that; the view only reads again.

**Check:** "Done when" as written, then the fast loop's first five.

## Report

**Commit:** `80c9c97426` (code). Approach `3eea9cc83c`, approved with (b).

**What was built.** `history.ts`: the six doors and three helpers. `whenLabel` moved here from FilesPanel so both views share it. `shell/SaveAndShare.tsx`: the view of JF-11 without Get the latest, Share them or Ask for a review. FilesPanel's foot shows "N files changed" and "See what changed", which swaps in the view; "Back to the files" (in the view's foot) returns. A file opened from quick actions also returns. ToolPanel's heading reads "Save and share / What changed, in plain words" while the view is open. It resets on another tool or Workspace. The words are in `i18n/en/shell.ts`.

**Tests added.** `history.test.ts` (3), `SaveAndShare.test.tsx` (13): the list of changes with their kinds; Save off without a line; Save calls its door; Undo all asks first, then "Bring them back", gone after a new change or a save; no history and "Start keeping its history"; a refusal in its own words (from Save, and from the list); the saves and the foot. Also 2 in `FilesPanel.test.tsx` and 2 in `ToolPanel.test.tsx`. No existing test was changed. Additions to the existing test files: a `../history` mock in FilesPanel's, and two buttons in ToolPanel's FilesPanel mock.

**Checks, all run in this session, from `apps/desktop` unless said:**
- `pnpm run typecheck`: `exit: 0`
- `pnpm run lint`: `✖ 380 problems (0 errors, 380 warnings)`. None of the warnings is in my files.
- `pnpm exec vitest run --project ui src/plugins/joybot`: `Test Files 65 passed (65) / Tests 1048 passed (1048)`
- add-on tests (root): `1427 passed, 2 skipped in 566.14s`
- engine untouched (root): `git diff --stat v0.23.1 -- …` printed nothing

**Not done / differs from the drawing.**
- No "who changed it" column and no sentence: both wait for the Agent, as the brief says.
- Both feet (the files' and the view's) are inside the white card. On JF-06 and JF-11 they sit below it, on the glass, which ToolPanel would have to draw.
- Not looked at on the real app: that is the orchestrator's check.

**Surprising.**
- My Python edits wrote Windows line endings. I put them back to LF before committing.
- The commit hook needs the activated shell (`just`). A plain `git commit` fails with exit 127.
- TDD slip: in slice 1 I wrote `history.ts` before seeing its test fail. Every later slice was seen red first.

## Verification

21 November 2026, orchestrator, in the worker's worktree at `f49cb07bf7`:
- `pnpm run typecheck`: exit 0. `pnpm run lint`: `380 problems (0 errors, 380 warnings)`, the baseline.
- `pnpm exec vitest run --project ui src/plugins/joybot`: `Test Files 65 passed (65)`, `Tests 1048 passed (1048)`.
- The diff touches only the plugin and this brief; the one removed test line widens a mock's props. No engine folder, no dependency, no secret, no debug code.
- On the real app, Workspace "Zz check" (a folder made for the check): a folder with no history showed the sentence and "Start keeping its history", which made the first save; a changed and a new file were listed with their kinds; Save stayed off until a line was typed and then saved; Undo all asked in the app's own dialog, undid both, showed "Bring them back", which brought both back; a file Shema made from the conversation was listed and saved. Pictures beside JF-11 match it except: the rows show the file's name where the Agent's sentence will go, the feet sit inside the card, and the first save's line is cut short.
- Not seen on the real app: a refusal (covered by the tests).
Accepted. The feet are moved below the card in the job that adds Share them and Ask for a review to that foot (ledger, 21 November 2026).
