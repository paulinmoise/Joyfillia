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

(The worker writes this. 30 lines at most. Name each picture's path.)

## Verification

(The orchestrator writes this.)
