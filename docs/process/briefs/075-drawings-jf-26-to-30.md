# 075: the five drawings of stage 7 (JF-26 to JF-30)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You draw; you write no code.

- **Tier:** 1. Drawings, easy to redo
- **Way of working:** goal-based: one screen at a time, each looked at after every section and corrected, at most 3 rounds of correction per screen
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree. You are the only thread that uses the design file while you work
- **Base:** `origin/main` at the commit that holds this brief: in your worktree, `git fetch origin` and `git merge origin/main` first (your earlier branches are merged; merge origin/main first)
- **Approach first:** no

## Goal

Stage 7's five drawings exist: JF-26 (Your account, D1), JF-27 (Get Pro, D2), JF-28 (Share to the web, with the key check's finding as its second state, D3), JF-29 (the store, in the Library, D4) and JF-30 (the website: home, and prices, D5), each exactly as `docs/plan/stage-7-design.md` describes it under "The screens" and D1 to D5 (the corrected design). Where a drawing has two states, both are on the picture or it has a second picture with `-b` at the end of its name. You drew JF-13 to JF-25; work the same way.

The two questions. Today's problem: five screens of stage 7 may not be built before they are drawn. The next change: these are the last drawings of the plan. Keep each new screen a duplicate of an approved one with only the middle changed, and reuse parts and characters by cloning, so that every later drawing starts from a clean pattern.

## Read first

- `docs/plan/stage-7-design.md`: "The screens", and D1 to D5. Every part and every word named there is on the drawing
- `design/README.md`, `design/kit/DESIGN.md`, `design/kit/src/styles/tokens.css`
- `design/screens/JF-06-session-files.png`, `JF-07-new-session.png`, `JF-04-home.png` (the book icon at the bottom left), `JF-11-save-and-share.png` and `JF-12-set-up-a-team.png` (how the last two new screens were made: by duplicating an approved one)
- `docs/GLOSSARY.md` for the words

## How to draw

- The drawings are in the Owner's design file, in the Paper app, reached through the Paper tools (`mcp__paper__*`; load them with ToolSearch, and read the guide first: `get_guide` with the topic `paper-mcp-instructions`). The file is the one that holds the artboards named like the pictures in `design/screens/` (JF-01 to JF-12; older names may start with GA). If the Paper tools do not answer or the file is not open, stop and report: the app must be opened by a person.
- Duplicate the approved artboard the design names as the frame (each section of the design names its frame), rename the copy, and change only what the design describes. Never change an approved artboard.
- Clone existing characters and parts. Read exact values from the artboards (computed styles, the JSX), never from a screenshot. Only the design system's colours: yellow means "this needs the Owner" and nothing else. The characters are flat and front-facing.
- Take a screenshot after every section and fix what is off before the next.
- Call `finish_working_on_nodes` when a screen is done.
- Export each at 2x (2880 x 1800) to `design/screens/JF-26-your-account.png`, `JF-27-get-pro.png`, `JF-28-share-to-the-web.png`, `JF-29-store.png`, `JF-30-website.png`.
- Add the five rows to the table in `design/README.md`, each with the state "Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage".

## In scope

The five new artboards in the design file; the five pictures; the five rows in `design/README.md`; "Report" in this file.

## Not in scope

The approved artboards and their pictures. Any code. The ledger, the board. The design kit's code.

## Constraints

- JF-30 is a web page, not the app: no frame of the app around it. It follows the look of `joybot-engine/online/site/` (phase 15, on `main` soon; read `site.css` on the branch `origin/room/056-stage-7-the-website-as-files-builder-r8hu` if it is not there yet) and the design kit's colours and letters. Prices and limits come from `docs/product/free-and-pro.md` and nowhere else.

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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
