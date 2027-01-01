# 387: the last small faults of stage 4 (second reading 383, N1 to N6, and three rules no test holds)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2: words and states on the Library's and the Brain's screens; nothing of a person's is written over or removed
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.6 (`claude-sonnet-5-6`), high effort, cloud (why: no Windows needed; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet)
- **Approach first:** no. The two questions of the standard are answered in the Report

## Goal

Stage 4 closes on this. What the Library and the Brain say must be true in the few places the second reading found it is not. Each state is told by its one owner (`library_state.py` for an item, `tidy.py` for a question); the screens only draw it.

## Read first

- `docs/process/briefs/383-stage-4-second-reading.md`, Report: N1 to N6 and "No test holds", each with its lines
- [The code standard](../../engineering/code-standard.md), parts 1 to 4; `docs/GLOSSARY.md`
- `design/screens/JF-13` to `JF-16`; briefs 370, 371 and 372's Reports

## In scope

- **N1** a neighbour skill that was deleted is no longer said to be "changed": one true sentence for changed or removed, with what to do.
- **N2** a saved prompt the Library added and the person then deleted: the Library says it is not there any more, and "Add" adds it again in one press; no question claims "The saved prompt stays". Count and filter agree.
- **N3** a folder inside a larger folder that has a history: the Library does not point to a press that is refused; it says why no Agent uses the skill there.
- **N4** an answer to a Brain question the night has dropped: the card goes, with a sentence, no "Try again".
- **N5** the Library's bar names the Workspace it is in, as JF-15 does.
- **N6** look whether "Brain" stands twice as a title; if so, one, as JF-13 has it.
- Tests for the three rules of "No test holds", each seen failing with its rule taken out.
- The files these need in `joybot-engine/addon/joybot/` (`library.py`, `library_state.py`, `shelf.py`, `prompts.py`, `tidy.py`, their doors), `apps/desktop/src/plugins/joybot/` (`library/`, `brain/`, `screens/`, `shell/Bar.tsx`, `i18n/en/`), and their tests.

## Not in scope

The guard; `history.py`, `history_copies.py`, Save and share, teams (briefs 384 to 386 change them now). New layout. The engine's folders, "Done when", `VERSION`. An existing test that holds the old words is named in the Report before it is changed.

## Constraints

- Every sentence is plain and true, in Joyfillia's words, and never names git. No new dependency. The documents name no other product.
- The Library's shelf is read once per look (brief 368's mend): keep it so.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox. Run only the test files of what you change; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it.

## Skills to load

`agent-skills:test-driven-development` (work on if your machine lacks it)

## Done when

- A new test for each of N1 to N6 (N6: none if there is one title; say so) seen failing first, and the three tests for the unheld rules.
- The stage's add-on files you touch and `src/plugins/joybot/{library,brain,screens,shell,prompts}` pass; `ruff check joybot-engine`, `pnpm run typecheck` and eslint on the changed files give no error; the engine diff (`git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"`) prints nothing.
- "Report", 20 lines at most, with the new sentences quoted. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

1 January 2027, Sonnet 5.6, cloud, Linux. Code commit `9cc365e024`. All six mended, each with a test seen failing first; not seen in the real app. Owners: an item's state `library_state.py`, what is "added" `library.py`; the screens only draw.
- N1: "No Agent uses it: another skill here was changed or removed." and "… Other was changed or removed. Remove it on its own card, and add it again if you want."
- N2: "Its saved prompt is not there any more." and "… “Add to Bakery” saves it again." The card offers "Add", the count leaves it out; a renamed prompt counts as there. A kit's question: "Its saved prompts stay too, except any you have deleted."
- N3: "No Agent uses it: this folder is inside a larger one that has its own history." and "Agents find skills only in a folder that keeps its history. This folder is inside a larger one that has its own history, so Joyfillia cannot keep one for this folder, and no Agent uses the skill here. Give the Workspace a folder that is not inside that larger one."
- N4: "A Memory in that question is gone, so it is not asked any more. Nothing was done." The card goes; no "Try again".
- N5: the bar says "Ready-made things to add to MenyaAI". On Home it still says "a Workspace", also after one is picked in the page's list. N6: there were two titles; the page's own is gone.
- Existing test changed: `library/RemoveItem.test.tsx`, two assertions that held "Its saved prompts stay too." (untrue after a delete).
- Three unheld rules: a test each, and each failed with its rule taken out (`1 failed`, three times).
- Two questions: it solves today's problem; the next reason an item is unused is one entry in `WHYS` and its words.
- Debt: `library.py` was over rule 4's 600 lines and grew, 867 to 887. `VERSION` not raised (not in scope): rule 28 wants it at the merge.
- Checks: screens `Test Files 93 passed (93)`, `Tests 1232 passed (1232)`; typecheck exit 0 (with `--max-old-space-size=6000`); eslint on changed files exit 0; ruff `All checks passed!`; engine diff empty.
- Add-on (library, tidy, prompts, shelf, skill_use, guard_notes, import_cycles): `1 failed, 598 passed, 7 skipped`; the failure, `test_shelf.py::test_every_store_door_is_behind_the_apps_check`, fails on the base too.
- Not run: whole suite, full lint, Windows. `origin/main` (documents only) was merged in for this file and 383's Report.

## Verification

1 January 2027. Report and whole diff read: each state has one owner, the screens only draw it; no test weakened (the two changed assertions held an untrue sentence). Joined. On Windows: `test_shelf`, `test_library_state`, `test_library_remove`: 166 passed, 13 skipped; the test the Report says fails on the base fails on Linux only. Its screens' tests and the real app: with the run before the merge.
