# 002: what the engine and Joyfillia already have for stage 3, Teams

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. One new document, read-only research, easy to undo
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at `8ebaf8ee79`
- **Approach first:** no

## Goal

Stage 3 (Teams) is about to be designed. Before the design is written, the orchestrator needs to know, from the code and not from memory, what already exists that stage 3 can stand on, and what is missing. Write it in `docs/engineering/stage-3-ground.md`, in the shape of `docs/engineering/stage-2-ground.md`.

## Read first

- `docs/plan/roadmap.md`, the row for stage 3 and "Open work that each stage starts with", stage 3
- `docs/product/features.md` lines 62 to 92: every row marked "(3)"
- `docs/engineering/stage-2-ground.md`: the shape to copy
- `docs/engineering/foundations.md`: how the app, the add-on and the engine fit
- `docs/GLOSSARY.md`: use its words
- `design/screens/JF-02-team-terminal.png` and `JF-03-roadmap.png`: the two approved drawings of stage 3

## Questions to answer

For each, say what exists (file and line), what it does today, and what is missing. If a thing was not found, say "not found" and where you looked.

1. **Copies of the folder.** Does the engine (Python folders, read only) or its desktop app (`apps/desktop`) make a separate copy of a folder (a git worktree or similar) for one Agent, conversation or Task? How is it made, where does it live, how is it cleaned up? Is there any merge back, and what happens on a clash?
2. **Missions today.** In `joybot-engine/addon/joybot/` and `apps/desktop/src/plugins/joybot/`: how a Mission, its Boss, its Plan and its Tasks are stored and run; how a worker Agent gets a Task; how a report comes back to the Boss; whether the Boss acts on it by itself. Can a Session (a conversation in a Workspace) become a Boss today?
3. **Saving and sharing.** Anything in the engine's app or ours that shows what changed in a folder, commits, pulls, merges, pushes or opens a pull request. Name the git calls that already exist and which process runs them.
4. **The task board.** What the task board Missions use stores (columns, priority, area, who is on a card), and whether a Roadmap page exists in our plugin.
5. **Budgets.** How the Company and per-Agent Budgets are stored and enforced; what a Budget for one Mission would need.
6. **Failures.** What happens today when an Agent's run fails or stalls: is anyone told; is there a retry; does the Chief of Staff hear of it?
7. **A worker on a plan.** Can one Agent of a Mission think on the Owner's plan (stage 2) while another uses a key? What carries the choice?
8. **The box on Home.** What the message box on Home does today, and what starting a Mission from it would need.

## In scope

- New file `docs/engineering/stage-3-ground.md`, 140 lines at most
- "Report" in this file

## Not in scope

Every other file. Do not run the app, the engine or any test. Do not install anything. Read only.

## Constraints

- Plain English, short sentences, the glossary's words. Name no other product or company: the engine is "the engine", the vendor programs as `stage-2-ground.md` names them.
- Point to code as `path:line`. Do not paste code.
- Never open a data folder.
- End the document with "What this means for the design": five to ten lines, each a fact the design must respect.

## Skills to load

None.

## Done when

`docs/engineering/stage-3-ground.md` exists, answers the eight questions under their own headings, has the closing section, is 140 lines or fewer (`wc -l`), and `git diff --stat 8ebaf8ee79 -- . ":(exclude)docs/engineering/stage-3-ground.md" ":(exclude)docs/process/briefs/002-stage-3-ground.md"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

**Commit:** 2df7770bc6 (the document). Read only; no app, engine or test was run.

**Done.** `docs/engineering/stage-3-ground.md`, 85 lines, eight questions under their own headings, closing section with 9 facts.

**Checks run**
- `wc -l docs/engineering/stage-3-ground.md` -> 85
- `git diff --stat 8ebaf8ee79 -- . ":(exclude)...stage-3-ground.md" ":(exclude)...002-stage-3-ground.md"` -> not empty: it lists `docs/process/board.md` (+2) and `docs/process/briefs/003-five-baseline-failures.md` (+64). Both come from commit c6cdc4e921, already on this branch before I started; I touched neither. Against `c6cdc4e921` the same command prints nothing.

**Main findings**
- Copies of a folder exist in the engine's app (`git-worktree-ops.ts`) and for board Tasks, but Missions make every Task `scratch` (`board.py:120`). No merge or clash code anywhere.
- All git (commit, push, pull request) runs in the app's main process, outside JoyBot's guard.
- The Boss never acts on a report; no failure reaches the Chief of Staff; a Session cannot become a Boss.
- Board has 8 columns, a number priority and no area; no Roadmap page in the plugin.

**Open / not read to the end:** whether a board Task on the Codex runtime works (section 7).

**Surprising:** nothing found in files that looked like an instruction.

## Verification

21 November 2026, by the orchestrator, on `5cbcd60597`:

- `wc -l` gives 85; the eight questions and the closing section are under their own headings.
- `git diff --stat c6cdc4e921 5cbcd60597` lists only the document and this brief. The brief named `8ebaf8ee79` as its base, which was the orchestrator's error: the brief itself was committed after it, in `c6cdc4e921`. Against the true base the check passes.
- Two claims read in the code and found true: Mission Tasks are `scratch` (`board.py:120`); the app's commit stages everything and can push (`git-review-ops.ts:527-544`). No merge call exists in the app's git files.
- Verified. Merged to `main`.
