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

Done on 23 November 2026. Seven pictures at 2880x1800, five rows in `design/README.md` (commit f1cc737d6f4). Each is a copy of an approved or earlier drawing, named as the design says.

- `design/screens/JF-26-your-account.png`: a copy of JF-18. Home's list, "Your account", and the six cards (Account, Joyfillia Pro, Credits, Your links, plugins on other computers, "Delete my account"). Only the signed-in Free state is drawn. The email maya@greenlend.com is the design's own words, though the owner panel shows Moses.
- `design/screens/JF-27-get-pro.png`: a copy of JF-05 with the dialog emptied and refilled. Stella at the top left; "You've reached Free's limit of 3 Workspaces"; the Free and Pro table with its seven rows; the three prices; "Refunded within 30 days."; "I have a Pro code" and "Buy on the website"; the foot line. No yellow. Not drawn: the title opened by hand ("Joyfillia Pro") and the Pro code field.
- `design/screens/JF-28-share-to-the-web.png`: a copy of JF-12 (a Session behind the dialog). "Publish a copy" chosen, with its text, "12 files, 2.4 MB", "Publish" and "1 of 3 links on Free".
- `design/screens/JF-28-share-to-the-web-b.png`: the key check. "Publish" is off, and a red-ink card lists two findings. `config.js`, line 12, matches a Vault key: only "Open the file". `notes.md`, line 4, only looks like a key: "This is not a secret" and "Open the file". No value is shown. Not drawn: "Show it live" (the four chips, the password, "localhost:5173, run by node") and both "afterwards" states.
- `design/screens/JF-29-store.png`: a copy of JF-15. "Joyfillia's own | From other people", with From other people chosen; the kinds now read Plugins, Starter kits, Design packs, Guided Sessions, Prompts; the header's search field is kept. Six cards, each with icon, name, kind, maker, one line, reach chips, "Free" or "Sold on the maker's site", and "Checked by Joyfillia". On the right, the chosen card's page: pictures, what it does, the full reach, versions, "The maker's page", "Install" and "Report it". Not drawn: the maker's page itself.
- `design/screens/JF-30-website.png`: home, with no app frame. site.css's look (from the 056 branch): dotted canvas, glass bar and main. Stella beside "Joyfillia"; the sentence; "Download for Windows 11"; the three blocks; a picture of the app (a cropped copy of JF-01); foot links Documents, Prices, Privacy, Terms. The drawing is wider than site.css's 760 px page.
- `design/screens/JF-30-website-b.png`: prices. The same table and three prices as JF-27; credits $20/$50/$100 (2,000/5,000/10,000), packs $10/$25 (1,000/2,500), the starter credit (50 credits, once, quick model, 30 days), and "What a usual turn costs".

Made up, to be checked:
- "Version 1.0 · 182 MB".
- The store's items, makers and versions: names from JF-10 and the approved sample names.
- The second finding's file.
- The JF-28 subtitle "Launch week · the pricing page".
- The turn costs: "about 2" is the design's quick-model number and "about 3" its picker example. "The everyday model" and "about 12 credits" for the model that thinks it through are mine, because which models are offered is still open in free-and-pro.md.
- The credit counts come from the stage-7 design's ruling 7, not from free-and-pro.md, which does not yet hold them.

No approved artboard was changed.

Check: `git diff --stat origin/main...` (against the merge base) names only `design/README.md`, the pictures in `design/screens/` and briefs. It also shows 072's four pictures and brief, because 072 is not on main yet; 075 alone adds the seven pictures, the README rows and this brief.

## Verification

(The orchestrator writes this.)
