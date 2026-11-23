# 072: the four drawings of stage 6 (JF-22 to JF-25)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You draw; you write no code.

- **Tier:** 1. Drawings, easy to redo
- **Way of working:** goal-based: one screen at a time, each looked at after every section and corrected, at most 3 rounds of correction per screen
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree. You are the only thread that uses the design file while you work
- **Base:** `origin/main` at the commit that holds this brief: in your worktree, `git fetch origin` and `git merge origin/main` first (your branches of 042 and 052 are merged)
- **Approach first:** no

## Goal

Stage 6's four screens exist as drawings: JF-22 (what this plugin may reach, the install sheet), JF-23 (New plugin, a dialog over a Session), JF-24 (the preview board) and JF-25 (comments on a page), each exactly as `docs/plan/stage-6-design.md` describes it under "The screens" (the corrected design, after the second reading). You drew JF-13 to JF-21 (briefs 042 and 052, merged); work the same way.

The two questions. Today's problem: four screens of stage 6 may not be built before they are drawn. The next change: stage 7 needs five drawings too, and its brief comes to you after this one. Keep each new screen a duplicate of an approved one with only the middle changed, and reuse parts and characters by cloning, so that every later drawing starts from a clean pattern.

## Read first

- `docs/plan/stage-6-design.md`: "The screens", and the four sections marked "(needs a drawing)". Every part and every word named there is on the drawing
- `design/README.md`, `design/kit/DESIGN.md`, `design/kit/src/styles/tokens.css`
- `design/screens/JF-06-session-files.png`, `JF-07-new-session.png`, `JF-04-home.png` (the book icon at the bottom left), `JF-11-save-and-share.png` and `JF-12-set-up-a-team.png` (how the last two new screens were made: by duplicating an approved one)
- `docs/GLOSSARY.md` for the words

## How to draw

- The drawings are in the Owner's design file, in the Paper app, reached through the Paper tools (`mcp__paper__*`; load them with ToolSearch, and read the guide first: `get_guide` with the topic `paper-mcp-instructions`). The file is the one that holds the artboards named like the pictures in `design/screens/` (JF-01 to JF-12; older names may start with GA). If the Paper tools do not answer or the file is not open, stop and report: the app must be opened by a person.
- Duplicate the approved artboard the design names as the frame (each section of the design names its frame), rename the copy, and change only what the design describes. Never change an approved artboard.
- Clone existing characters and parts. Read exact values from the artboards (computed styles, the JSX), never from a screenshot. Only the design system's colours: yellow means "this needs the Owner" and nothing else. The characters are flat and front-facing.
- Take a screenshot after every section and fix what is off before the next.
- Call `finish_working_on_nodes` when a screen is done.
- Export each at 2x (2880 x 1800) to `design/screens/JF-22-plugin-may-reach.png`, `JF-23-new-plugin.png`, `JF-24-preview-board.png`, `JF-25-comments-on-a-page.png`.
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

Done, 23 November 2026, commit `bac26161408` (`git diff --stat origin/main...`: the four pictures and `design/README.md`, 5 files, 4 insertions). Merged `origin/main` first. Four new artboards in a row under stage 5's, each a named duplicate of an approved one; no approved artboard touched. Each exported at 2x and read back as 2880 x 1800:

- `design/screens/JF-22-plugin-may-reach.png`: copy of JF-12, its dialog layer kept and the sheet made 560 wide in the brightest glass. Icon 48 px, "Exchange rates", "from git.example.org/ana/rates", version and a 12-character commit; "What it may reach" with its own box, "Talks to api.example.com" and its small line, "Saves a file where you choose"; "What Agents may do with it", two actions on "Asks first" with the three-way choice and the note; the grey key line, "Don't install" and "Install and allow api.example.com".
- `design/screens/JF-23-new-plugin.png`: copy of JF-12 (its size and frame). "New plugin", the line, "What should it do?" with a two-line sample, the four tiles with Simple chosen, the builder picker (Frank, the Session's Agent, chosen; Shema, Teta), "Cancel" and "Start".
- `design/screens/JF-24-preview-board.png`: copy of JF-01, the preview filled to the work (Fill shown pressed, the conversation hidden). Size choice and "One page" · "Board" with Board chosen, "4 pages open"; four frames side by side at Desktop, each with its title strip and ×, "Delivery" on "Loading…", a horizontal scroll bar.
- `design/screens/JF-25-comments-on-a-page.png`: copy of JF-01. "Picture" and "Comment" (pressed, dark) in the preview's header; the strip "3 comments", "Send to Frank", "Clear"; three numbered ink pins, one with the 260 px card ("Your comment", "Delete"); the cross pointer.

Not on the pictures (other states of the same screen; each is a duplicate with one part changed):
- JF-22: the rows for an account and a checkout (the sample plugin has neither), the "Made in <Workspace>" and "Joyfillia" maker lines, "Reaches nothing outside its box." for a plugin with no reach, and the update marks ("New since the version you have", the struck reach, "Changed since the version you have").
- JF-23: "Your own account" greyed with "Comes with the Vault" (drawn as available, since stage 5 builds the Vault first).
- JF-24: pressing a frame's title back to "One page".

Smallest changes where frame and design met:
- JF-24: the frames' pages are drawn small by hand, since the design tool does not scale a copy of the page.
- JF-25: the preview's header has no room beside the new buttons in JF-01's panel width, so the back and reload arrows are taken out and the address reads "index.html"; JF-01's "Comment" chip in the panel's foot is removed (the button is now in the header); Frank's live pointer is removed (the pointer is the cross in comment mode).
- JF-22 sits over JF-12's Session (the design says "over the window"); the design names no window.
- Sample text I made up, in the sample names only: the plugin "Exchange rates", its address, version, commit and two actions; the New plugin request; the comment text; the Cakes and Contact pages' contents.

Two questions. Today: stage 6's builders have a picture for each new screen. Next change: the install sheet, the tile picker, the board frame and the comment pin are clonable parts for stage 7's store screens.

## Verification

(The orchestrator writes this.)
