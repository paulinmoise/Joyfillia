# 052: the five drawings of stage 5 (JF-17 to JF-21)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You draw; you write no code.

- **Tier:** 1. Drawings, easy to redo
- **Way of working:** goal-based: one screen at a time, each looked at after every section and corrected, at most 3 rounds of correction per screen
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree. You are the only thread that uses the design file while you work
- **Base:** `origin/main` at the commit that holds this brief: in your worktree, `git fetch origin` and `git merge origin/main` first (your branch of 042 is merged)
- **Approach first:** no

## Goal

Stage 5's five screens exist as drawings, so the workers who build them have a picture to stand beside: JF-17 (the Inbox), JF-18 (Connected apps), JF-19 (one app's permissions), JF-20 (the Vault) and JF-21 (Loops), each exactly as `docs/plan/stage-5-design.md` describes it under "The screens". You drew JF-13 to JF-16 (brief 042, merged); work the same way.

The two questions. Today's problem: five screens of stage 5 may not be built before they are drawn. The next change: stages 6 and 7 need drawings too, and their briefs will come to you after this one. Keep each new screen a duplicate of an approved one with only the middle changed, and reuse parts and characters by cloning, so that every later drawing starts from a clean pattern.

## Read first

- `docs/plan/stage-5-design.md`: "The screens", and the five sections "JF-17" to "JF-21". Every part and every word named there is on the drawing
- `design/README.md`, `design/kit/DESIGN.md`, `design/kit/src/styles/tokens.css`
- `design/screens/JF-06-session-files.png`, `JF-07-new-session.png`, `JF-04-home.png` (the book icon at the bottom left), `JF-11-save-and-share.png` and `JF-12-set-up-a-team.png` (how the last two new screens were made: by duplicating an approved one)
- `docs/GLOSSARY.md` for the words

## How to draw

- The drawings are in the Owner's design file, in the Paper app, reached through the Paper tools (`mcp__paper__*`; load them with ToolSearch, and read the guide first: `get_guide` with the topic `paper-mcp-instructions`). The file is the one that holds the artboards named like the pictures in `design/screens/` (JF-01 to JF-12; older names may start with GA). If the Paper tools do not answer or the file is not open, stop and report: the app must be opened by a person.
- Duplicate the approved artboard the design names as the frame (each section of the design names its frame), rename the copy, and change only what the design describes. Never change an approved artboard.
- Clone existing characters and parts. Read exact values from the artboards (computed styles, the JSX), never from a screenshot. Only the design system's colours: yellow means "this needs the Owner" and nothing else. The characters are flat and front-facing.
- Take a screenshot after every section and fix what is off before the next.
- Call `finish_working_on_nodes` when a screen is done.
- Export each at 2x (2880 x 1800) to `design/screens/JF-17-inbox.png`, `JF-18-connected-apps.png`, `JF-19-app-permissions.png`, `JF-20-vault.png`, `JF-21-loops.png`.
- Add the five rows to the table in `design/README.md`, each with the state "Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage". Also take "the Brain as notes" and "the Library" out of the "Not designed yet" list in that file, if it is still there: they are drawn now.

## In scope

The five new artboards in the design file; the five pictures; the five rows in `design/README.md`; "Report" in this file.

## Not in scope

The approved artboards and their pictures. Any code. The ledger, the board. The design kit's code.

## Constraints

- No other product's look, drawing, icon or name.
- The sample names on a drawing are those of the approved drawings (Moses, MenyaAI, Frank, Shema, Teta, Stella).
- Where the design's description and the frame cannot both hold (a part does not fit, two parts overlap), keep the frame, make the smallest change, and say so in the report.

## Skills to load

None beyond the Paper guide.

## Done when

1. The five pictures exist at 2880 x 1800, and you have looked at each one beside its section of the design and listed, in the report, any part or word of the design that is not on it (the aim is none).
2. `design/README.md` has the five rows.
3. `git diff --stat origin/main` names only the five pictures, `design/README.md` and this brief.

## Stop and report if

- the Paper tools do not answer, or the design file is not open
- an approved artboard would have to change
- a screen cannot be drawn as described

## Report

Done, 23 November 2026, commit `2a87a78623a` (`git diff --stat origin/main...`: the five pictures and `design/README.md`, 6 files changed, 6 insertions, 1 deletion). Merged `origin/main` first; diff against the merge base, as with 042. Five new artboards in a row under stage 4's, each a named duplicate of an approved one; no approved artboard touched. Each exported at 2x and read as 2880 x 1800:

- `design/screens/JF-17-inbox.png`: copy of JF-10. Inbox row active with its yellow 2, tray icon, both lines of the bar, "Inbox 2" kept. Left column 392 with the three tabs and both cards (Mutoni chosen, white with a dark edge; Frank). Hero: heading, a 560 x 280 drawn Mail window with a yellow ring round Send, "Seen at 18:42…", the three facts, "Allow this step", "Stop", "Turn off this computer for Mutoni".
- `design/screens/JF-18-connected-apps.png`: copy of JF-10, no list row active. "Your apps" with its line and the three rows; Add an app (Calendar, Drive, Notes, "See all 66"); Found on this computer; the browser and this computer.
- `design/screens/JF-19-app-permissions.png`: JF-18 with JF-12's dialog layer. Mail (work): level choice, "Ask before it sends or deletes", who may use it, the actions list, what was done, Remove this app, Cancel, Save.
- `design/screens/JF-20-vault.png`: copy of JF-10. In the Vault (three rows with Change), how your Agents use them, Add to the Vault, Keys from before with "Move them into the Vault".
- `design/screens/JF-21-loops.png`: copy of JF-03. Loops bar, week "23 – 29 November" with ‹ ›, "New Loop", seven columns with Monday (today) bold and in the brightest glass, the run cards as named, four Loop rows with Pause and ⋯, one paused with the grey "Paused" and "Go on".

Not on the pictures (other states of the same screen; each is a duplicate with one part changed):
- JF-17: the contents of the "For your info" and "Done" tabs.
- JF-18: "Look on this computer" before anything was looked for.
- JF-20: "All keys are in the Vault" / "Put them back" after the move.

Smallest changes where frame and design met:
- JF-21: JF-03's sidebar is a Workspace's and has no "Loops" row, so it was replaced by the Company sidebar of JF-10 (as on JF-17) with Loops active. The Roadmap's bar tools (filter, Tidy, New card) removed.
- JF-21: today is Monday 23 November, so Monday's column holds both "done" and "quiet · nothing new". Tuesday to Thursday's inbox checks read "planned".
- JF-17 and JF-21 use Mutoni and Ganza, named by the design and on JF-10.
- Sample text I made up, in the sample names only: JF-21's fourth, paused Loop ("Prices at other shops", Shema), the schedules, models and budgets of the three other Loop rows past the first, and the Mail window's subject line.

`design/README.md`: five rows added; "the Brain as notes" and "the Library" removed from "Not designed yet". The line still names "the Vault", which JF-20 now draws; the brief did not ask to remove it, so I left it for the orchestrator.

Two questions. Today: every stage-5 screen has a picture to build beside. Next change: each is a named duplicate with clonable parts (the item list and tabs, the facts block, the app rows, the week calendar, the Loop row), so stages 6 and 7 start from the same pattern.

### Report after the correction

23 November 2026, commit `0d9d9fae8bf`. Merged `origin/main` and read the corrected JF-18 to JF-21 sections, "Changed after the second reading" and brief 053's list for 052. Changed only words, then re-exported the four pictures (each read back as 2880 x 1800):

- `design/screens/JF-18-connected-apps.png`: Notes row "Teta may use it · asks before it changes anything".
- `design/screens/JF-19-app-permissions.png`: switch "Ask before it changes anything", line "Sending and deleting are changes. Paying always asks."; the dimmed JF-18 behind the dialog carries the same Notes line.
- `design/screens/JF-20-vault.png`: the bar line, the big card's line, the "How your Agents use them" text, and row 3's soft line "Only for api.delivery.example · used by name in MenyaAI", each word for word.
- `design/screens/JF-21-loops.png`: "Check the support inbox" reads "Thinks quickly on a key". My own sample "Prices at other shops" (Shema, paused) now also reads "on a key", since checking shop pages would use an app; "Monday sales summary" and "Weekly AI news digest" use no app and stay "on your plan".

The "Found on this computer" card stays drawn on JF-18, as the design says (drawn, hidden in the app while switched off). JF-17 needed no change. `design/README.md`: "the Vault" taken out of "Not designed yet".

## Verification

(The orchestrator writes this.)
