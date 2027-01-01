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

- **Built:** the lines at the end of an answer are not drawn, while it runs in or after. An answer of only such lines says "Done. The changes are in Save and share." What the engine keeps is untouched.
- **Approach:** no hook was needed. `toRuntimeMessage` already hands every message to our `chat/words.ts` before it is drawn, and Copy takes its words from there. The rule is `textToDraw` in the new `chat/ownLines.ts`; the next such line is one row in `OWN_LINES`.
- **Commands run** (Linux, Node 26.15.1, pnpm 12.15.0; code of `0a5aada910`):
  - Without the rule: 14 of 35 in `ownLines.test.ts` failed, and 3 of 3 in the thread's test. With it, all our screens and the engine's thread: `Test Files 277 passed (277)`, `Tests 3083 passed (3083)`.
  - `pnpm run typecheck`: exit 0 with `NODE_OPTIONS=--max-old-space-size=5000`; without it Node ran out of memory here (exit 134).
  - `pnpm run lint`: exit 0, `435 problems (0 errors, 435 warnings)`, none in the files of this brief.
- **Agreement with the add-on:** one test reads `ANSWER` out of `test_own_words.py` as data and holds ours equal to it. By hand, not kept as a test: 4,000 made-up answers through the add-on's real `read()` and ours took the same number of lines from each.
- **Files changed:** new `chat/ownLines.ts`, `chat/ownLines.test.ts`, the picture, and `components/assistant-ui/thread/assistant-message.joybot-own-lines.test.tsx`; changed `chat/words.ts`, `i18n/en/shell.ts` (one sentence).
- **For your eye, scope:** that thread test is outside the plugin's folder. It draws the engine's Thread, which our lint forbids inside the plugin; it stands beside the engine's other `joybot` tests. No engine file was changed.
- **Where the brief and `own_words.py` differ:** the add-on also reads lines in a quote or a code block. They are drawn, as the brief says, and are still read.
- **Drawn although it looks like ours,** because the add-on does not take it: an eleventh file, an earlier `SAVE:`, a line with an empty part, a line that a later step came after.
- **Not drawn although the add-on may refuse it later:** a sentence over 140 letters, or about a file the Agent did not change.
- **The standard:** owner `ownLines.ts` (157 lines); rules 1, 2, 7, 20, 29, 30, 32 kept; no count of part 5 rose. Rule 31: the one file read as text is read for its fixture, not to prove a behaviour.
- **The two questions:** today's problem is solved in tests and in the drawn picture. The next change is easier: one row. The numbers 10 and 60 now stand on both sides; only the example answer is held by a test.
- **Not done:** not run: the real app, Windows, a real Agent, the add-on's suite (not touched), `test:ui` whole, the platform tests.
- **Known gap, outside the scope:** voice conversation reads the kept text (`use-composer-voice.ts`), so it would say the lines aloud. That needs a brief of its own.
- **Only the real app can show:** a live answer running in, and an answer reopened from history.

## Verification

Run by the orchestrator on Windows on the joined copy: its tests in the whole add-on suite W3 (16,345 passed; the one failure was a test's folder name, mended, 69 passed alone), types 0, lint 0 errors, our screens 2,695 passed, build 0, the engine's diff empty. Merged 1 January 2027 as `ac214f81f65`, `VERSION` 190. Real app: a live answer showed none of the lines, and the stored answer holds them.

1 January 2027. Diff read, its picture seen: the lines are gone, the rest of the answer stands, an answer of only such lines says one sentence. Joined. Owed: our screens' tests, types and lint on Windows; the real app with a live Agent. Voice reads the kept text aloud: known issues.
