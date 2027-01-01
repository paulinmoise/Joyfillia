# 384: no work is lost by a merge, a throw-away or an Undo all (review 382, B1, B2, S1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (work that cannot be brought back)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet). "Done when" compares against it
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first), push, and stop until it is approved

## Goal

Two everyday roads delete a person's work for good, on `main` too. Shut both, and the one that hides a copy. **B1:** a folder inside a copy that has a history of its own (an Agent ran `git init` or `git clone`, or the person's folder already holds such a sub-project) is invisible to the add-on: a merge says it worked and deletes its files; a Save says saved and keeps none of them. **B2:** "Undo all" keeps what the *new* `.gitignore` shows, goes back to the old one, and then deletes what the old one shows: those files are gone. **S1:** a worker that switches branch or detaches drops its copy from every list.

The rule belongs in one place: `history.py` says what a folder holds that is not kept (add one function that answers it, for a Save, an Undo all and a copy alike); `history_copies.py` asks it before anything is removed and never decides by itself. Does it solve today's problem; does it make the next change easier.

## Read first

- `joybot-engine/addon/joybot/history.py`: `_changes`, `save`, `undo_all`, `bring_back`; `history_copies.py`: its opening words, `_copies`/`_copy` and the listing near line 155, `_kept_out`, `_remove`, `merge_copy`, `bring_back_copy`; `copies_archive.py`, `session_copies.py`, `merge_writes.py`, `teams.py` (close all) as callers
- `docs/plan/stage-3-design.md`, paragraph 4: copies are never lost
- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `docs/process/briefs/382-closing-review-of-stage-3.md`, Report: the findings named here, each with its lines

## In scope

- `history.py`, `history_copies.py`, and the callers only where the new answer must be passed on; the words on screen that say why a copy was kept or what a Save leaves out (`i18n/en/copies.ts`, `team.ts`, `shell.ts` and the component that shows them, no new layout: a line where a line stands today); tests
- `bring_back_copy` calls `_copy` outside its `try` (known issues, notes of 374 and 375): mend it here

## Not in scope

Bringing back an old save, and listing what Undo all took away (brief 385). Reports and a team's start (brief 386). The engine's folders, existing tests (a test that holds the old fault is named in the Report before it is changed), CI config, "Done when", `VERSION` (the orchestrator sets it).

## Constraints

- Keep before you remove, always: what would be deleted is either in a save or the kept save, or the act refuses and says what stands in the way, in a sentence a person can act on.
- A sub-project with a history of its own is never added to the folder's history as a whole without the person knowing: decide in the approach what Save does with it (say it is left out, by name, is the default) and why.
- No answer may cost a walk of a large folder on every look: say what it costs on 50,000 files.
- A copy whose branch moved is listed by its place and its lock, can be thrown away with the same warning, and says it left its branch; can its work be merged, say how in the approach.
- git is run only through the add-on's own way of running it (`history._run` and its siblings): its settings are what keep a folder's own git rules from running.
- Every sentence a person reads is plain, true, in Joyfillia's words (`docs/GLOSSARY.md`), and never names git. No new dependency. The documents name no other product.

## Threat note

Work lost is the harm; the one who causes it is an honest Agent or an honest person. Try: a `.git` that is a file, a link or a folder; two levels down; empty, or with no save; a submodule the folder really has; a sub-project under an ignored folder; a name with other letters on Windows; `.gitignore` in a sub-folder, `.git/info/exclude`, a rule added and a rule taken away; a file larger than is kept; a stop between two steps (after the kept save and before the reset; after the reset and before the clean); two presses at once; Undo all twice. An Agent may also do it on purpose to make a copy unmergeable for ever: the person must always have a way out.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, and `ruff`, types and lint for what you touch; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it. Name what only Windows or the real app can show.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing on the base: roads a and b of B1 by merge, by throw-away, by "Save, merge and close all" and by a Session's own merge; Save on a folder holding a sub-project; B2 with a rule added, taken away and changed, and "Bring them back" giving every byte back after each; S1 by `switch -c`, `checkout -b`, `--detach` and a deleted branch.
- `test_history.py`, `test_history_copies.py`, `test_session_copies.py`, `test_copies_archive.py`, `test_merge_writes.py`, `test_team_api.py`, `test_team_close.py` (or the files that hold these today) pass.
- `ruff check joybot-engine` is clean; for a changed screen `pnpm run typecheck` and eslint on the changed files give no error. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report" (30 lines at most) says what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

## Report

## Verification
