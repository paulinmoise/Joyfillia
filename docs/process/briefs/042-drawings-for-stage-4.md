# 042: the four drawings of stage 4 (JF-13 to JF-16)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You draw; you write no code.

- **Tier:** 1. Drawings, easy to redo
- **Way of working:** goal-based: one screen at a time, each looked at after every section and corrected, at most 3 rounds of correction per screen
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree. You are the only thread that uses the design file while you work
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Stage 4's four screens exist as drawings, so the workers who build them have a picture to stand beside: JF-13 (the Brain as notes), JF-14 (the Brain as a map), JF-15 (the Library) and JF-16 (a guided Session before it starts), each exactly as `docs/plan/stage-4-design.md` describes it under "The screens".

The two questions. Today's problem: four screens of stage 4 may not be built before they are drawn. The next change: stages 5, 6 and 7 need drawings too, and their briefs will come to you after this one. Keep each new screen a duplicate of an approved one with only the middle changed, and reuse parts and characters by cloning, so that every later drawing starts from a clean pattern.

## Read first

- `docs/plan/stage-4-design.md`: "The screens", and the four sections "JF-13" to "JF-16". Every part and every word named there is on the drawing
- `design/README.md`, `design/kit/DESIGN.md`, `design/kit/src/styles/tokens.css`
- `design/screens/JF-06-session-files.png`, `JF-07-new-session.png`, `JF-04-home.png` (the book icon at the bottom left), `JF-11-save-and-share.png` and `JF-12-set-up-a-team.png` (how the last two new screens were made: by duplicating an approved one)
- `docs/GLOSSARY.md` for the words

## How to draw

- The drawings are in the Owner's design file, in the Paper app, reached through the Paper tools (`mcp__paper__*`; load them with ToolSearch, and read the guide first: `get_guide` with the topic `paper-mcp-instructions`). The file is the one that holds the artboards named like the pictures in `design/screens/` (JF-01 to JF-12; older names may start with GA). If the Paper tools do not answer or the file is not open, stop and report: the app must be opened by a person.
- Duplicate the approved artboard the design names as the frame (JF-06 for JF-13 and JF-15; your own JF-13 for JF-14; JF-07 for JF-16), rename the copy, and change only what the design describes. Never change an approved artboard.
- Clone existing characters and parts. Read exact values from the artboards (computed styles, the JSX), never from a screenshot. Only the design system's colours: yellow means "this needs the Owner" and nothing else. The characters are flat and front-facing.
- Take a screenshot after every section and fix what is off before the next.
- Call `finish_working_on_nodes` when a screen is done.
- Export each at 2x (2880 x 1800) to `design/screens/JF-13-brain-notes.png`, `JF-14-brain-map.png`, `JF-15-library.png`, `JF-16-guided-session.png`.
- Add the four rows to the table in `design/README.md`, each with the state "Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage".

## In scope

The four new artboards in the design file; the four pictures; the four rows in `design/README.md`; "Report" in this file.

## Not in scope

The approved artboards and their pictures. Any code. The ledger, the board. The design kit's code.

## Constraints

- No other product's look, drawing, icon or name.
- The sample names on a drawing are those of the approved drawings (Moses, MenyaAI, Frank, Shema, Teta, Stella).
- Where the design's description and the frame cannot both hold (a part does not fit, two parts overlap), keep the frame, make the smallest change, and say so in the report.

## Skills to load

None beyond the Paper guide.

## Done when

1. The four pictures exist at 2880 x 1800, and you have looked at each one beside its section of the design and listed, in the report, any part or word of the design that is not on it (the aim is none).
2. `design/README.md` has the four rows.
3. `git diff --stat origin/main` names only the four pictures, `design/README.md` and this brief.

## Stop and report if

- the Paper tools do not answer, or the design file is not open
- an approved artboard would have to change
- a screen cannot be drawn as described

## Report

Done, 23 November 2026, commit `b79c2021b28` (`git diff --stat HEAD~1`: the four pictures and `design/README.md`, 5 files, 4 insertions). Note for check 3: `origin/main` has moved since my base, so diff against the merge base (`git diff --stat origin/main...`), not the tip. Four new artboards in the design file (row under JF-11), each a duplicate of an approved one with only the middle changed; no approved artboard was touched. Exported at 2x, each checked as 2880 x 1800:

- `design/screens/JF-13-brain-notes.png`: copy of JF-06. Brain open in the list, the Session row unselected, tool buttons removed from the bar (no tool panel). Switch Notes/Map/List, "23 Memories", "4 new today", Add. Pages column 260, page in the brightest glass, right column 328 with both yellow-edged cards and Layers (Company memory, MenyaAI, GreenLend, as the built screen's words).
- `design/screens/JF-14-brain-map.png`: copy of JF-13 with Map chosen. Dots 28 to 72 by count, Front page 84 with Stella faint inside, thin links, a dark Prices–Delivery link, dashed "Company memory 9", one dot label shown open (How we work), legend, −, + and Fit.
- `design/screens/JF-15-library.png`: copy of JF-06. Book icon in a white tile, six chips, "Added to MenyaAI: 3", five sections of three cards (tiles in the agent colours of the kit), "A shop page" chosen and white, the right panel with every named line and both buttons.
- `design/screens/JF-16-guided-session.png`: copy of JF-07. List and bar named "Plan a launch week" with "New", the steps card, the link open on a white box with a scroll bar, the helper line, Copy, Change it first, Start and its line, composer and chips unchanged.

Not on the pictures (the design names them as other states of the same screen; drawing them would put two states on one frame):
- JF-13: the right column with nothing waiting (no yellow edge, second card gone).
- JF-14: the empty map state (Stella idle and its sentence).
- JF-15: the right panel's wording for a skill, and the empty search ("Nothing in the Library matches that.").
If the Owner wants these, they are each a duplicate of the drawn artboard with one part changed.

Smallest changes where frame and design met:
- JF-13 and JF-15: the five tool buttons of JF-06's bar removed, since these places have no tool panel; search widened to 220.
- JF-15: the right panel shows "Start a Session with it" next to "Add to MenyaAI", although it appears only after adding, so both are on one drawing.
- JF-16: the character and the title are made smaller (64 px, 36 px) so the card, the open instruction and Start fit above the composer; the "Ways to start" chips are replaced by the guide.
- Sample text I made up, in the sample names only: the Memories, the first line of each page, the card names past the four in the design, and the full instruction text.

`design/README.md`: four rows added to the table. Its "Not designed yet" list still names the Brain as notes and the Library; I left it alone (not in scope), so the orchestrator should update it.

Two questions. Today: stage 4's builders have a picture for each screen. Next change: every new artboard is a named duplicate whose parts can be cloned (the Pages column, the cards, the switch, the steps card), so stages 5 to 7 start from the same pattern.

## Verification

(The orchestrator writes this.)
