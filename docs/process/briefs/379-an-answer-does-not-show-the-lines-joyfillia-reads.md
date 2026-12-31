# 379: an answer does not show the lines Joyfillia reads (`CHANGED:`, `SAVE:`)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1 (a screen; no permission, no data)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), medium effort, cloud (why: screens only; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (a joined copy, not `main`: 362 is only there). "Done when" compares against it. Branch from it; never push to it
- **Approach first:** no. Say it in the Report

## Goal

Brief 362 teaches an Agent to end its answer with `CHANGED: <path> | <what is different>` lines and one `SAVE:` line. Save and share reads them. A person who does not read code sees them raw at the foot of the answer. They must not be drawn, while the answer runs in or after, and nothing else of the answer may go missing.

Today's problem: raw machine lines in every answer that changed a file. The next change: one place in the plugin says which lines of an answer are Joyfillia's own, so the next such line is added in one row.

## Read first

- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `joybot-engine/addon/joybot/own_words.py` whole: the layout, where in an answer the lines are read (`_MOST_LINES`), what passes
- `docs/process/briefs/362-*.md`, its Report; the ledger's ruling of 1 January 2027 on `CHANGED:`
- `docs/engineering/foundations.md` for how our plugin draws an answer (search "transcript", "assistant", "markdown"); how the screen already hides a line of ours, if it does (search the plugin for the split's lines, `team/proposal.ts`)

## In scope

`apps/desktop/src/plugins/joybot/` and its tests. If the answer can only be reached outside the plugin, stop and report the smallest hook, with its place, before changing it.

## Not in scope

The add-on, the engine's folders, existing tests' assertions, what the engine keeps of the answer (the transcript stays whole), every file not named.

## Constraints

- The rule is one pure function: an answer's text in, the text to draw out. It takes away only what `own_words.py` would read: a whole line at the answer's end, in exactly the layout, outside a code block. A line in the middle, in a quote, in a code block, or not in the layout is drawn as it is.
- While an answer runs in, a last line that is becoming one of ours (`CHA`, `CHANGED: site/in`) is not drawn and then taken away: no flicker. An ordinary line that begins the same is drawn as soon as it cannot be ours any more.
- Copying the answer gives the words that were drawn. An answer of only such lines shows one plain sentence in place of an empty bubble ("Done. The changes are in Save and share."), from `i18n/en/`.
- Free text of an Agent is data: no pattern whose cost grows with the square of a long answer.
- A picture of an answer before and after, drawn from the real component with made-up data, saved under `docs/process/daily/` as `2027-01-01-379-an-answer-without-the-lines.png`.

## Done when

- `pnpm exec vitest run --project ui` over the files you touched and their neighbours passes, with tests for each point above, seen failing first; `pnpm run typecheck` and `pnpm run lint` pass.
- The add-on's fixtures of the layout (`joybot-engine/tests/test_own_words.py`) and yours agree: one test names the same lines on both sides, or says why it cannot.

## Stop and report if

- the same error comes a second time; something outside the scope must be touched; a new dependency would be needed

## Report

(The worker writes this. 30 lines at most: built; commands run and what they gave; files changed; the standard and the two questions; not done; what only Windows or the real app can show.)

## Verification

(The orchestrator writes this.)
