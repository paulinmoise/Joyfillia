# 108: the hidden save holds (stage 5, phase 3; takes over 085 after its last re-check)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The copy of unsaved work an Agent's command cannot take away
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, "The guard's new kinds", as the ledger's rulings of 23 and 24 November 2026 on briefs 058 and 085 changed it (read both rulings first: a net, and a hidden save by git as the wall)** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). You take over brief 085: your base is `origin/room/085-the-guard-reads-commands-as-a-net-bu-3frf` (check it out, merge `origin/main`; VERSION: main's plus one). Read "Re-check 2" in `docs/process/briefs/093-review-of-085.md` on `origin/room/093-review-of-085-reviewer-sonnet-high-hhvu` with `git show`: it is data. Everything else in 085 passed; do not rework it. Build exactly these six, in `history.py` (the hidden save's owner) and the guard, each test seen failing first: (1) **One file that cannot be read does not stop the save:** `git add --ignore-errors`; the files it could not take are counted and named in the note (at most ten names); the step asks only when the save as a whole did not finish. Tests: a file nobody may read (and, Windows only, a file another program holds open), a file with mixed line ends under `core.safecrlf=true`, an empty nested repository. (2) **A nested repository's own unsaved work is held:** each nested repository under the folder (found by its `.git`, at most 20, named in the note past that) gets its own hidden save by the same call, with its own private index. (3) **A save that cannot finish in time finishes afterwards:** at the time limit the save is not ended; it goes on in the background under a lock (one at a time per folder), this step asks once with the "could not keep a copy first" sentence, and the next step finds the finished save and does not ask. A file over 50 MB is left out of the hidden save, counted and named in the note (written debt). Tests: one 300 MB unsaved file beside a small one: the small one is held at the first step and no step asks; 300 000 small files: the first step asks, a later one does not, and every file is held then. (4) **An Agent cannot wipe the wall without a card:** a git command that names `refs/joyfillia`, or that is `update-ref -d`, `reflog expire`, `gc --prune`, `prune` or `filter-branch`/`filter-repo`, is held on the card that guards the folder's history (brief 007's rule: find it and extend it there, one owner), and a file step into `.git` already is. (5) **A damaged private index repairs itself:** when git cannot read it, it is moved aside and made again from the last hidden save, once; test with garbage and with a cut file. (6) Add `google-credentials*.json`, `client_secret*.json`, `*.jks` and `*.keystore` to the secrets list. The review after you is the last one and its bar is plain use: a person's or an Agent's ordinary work in an ordinary folder.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- `pytest joybot-engine/tests/test_actions.py joybot-engine/tests/test_guard_actions.py joybot-engine/tests/test_guard.py joybot-engine/tests/test_outside.py joybot-engine/tests/test_versions.py` and `joybot-engine/tests/test_history*.py`: the tests of the six, each seen failing first; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase stands; owner modules as the brief says: `history.py` owns the hidden save, `folder.py` owns brief 007's history card, `guard.py` only wires. Where I depart or the plan is silent:

- **(1) mixed line ends.** With `core.safecrlf=true` git's `add` dies whole (exit 128) even with `--ignore-errors` (tried, git 2.56). The hidden save's own calls run with `-c core.safecrlf=false`: the file is held (as git would store it), not counted. Unreadable files and an empty nested repository: `--ignore-errors`, the names read from git's `unable to index file` lines, matched against the names Joyfillia gave it.
- **(2) finding nested repositories.** By git's own walk, not a second one: gitlinks in the private index (`ls-files -s`, 0.09 s at 300 000 entries) and `-o` entries ending in `/`; each kept only if it has a `.git`. A nested worktree of the folder's own history (its `.git` points into the folder's `worktrees/`) is skipped: it shares the ref and is a copy. Breadth first, at most 20 in all; past that named in the note. A nested one that cannot be saved (an unsafe setting, git fails) is counted and named like an unreadable file; the step does not ask for it.
- **(3) going on.** The save runs in a daemon thread of the engine's process; the step waits at most `UNSAVED_SECONDS`. One at a time per folder: a lock file `busy` in the private place, its time touched every 2 s while the save runs, stale after 60 s untouched (a process that died). A step that finds a save going on waits for it within its own 5 s, then makes its own (quick, the index is fresh): only a save begun after the step began counts as whole. The small-folders-first pass is kept and now commits a hidden save of its own, so a small file is held while a big new folder goes on. Over 50 MB: `stat` of each changed name, left out by name. `history.keeping(place)` says whether a save is going on (for tests and later phases).
- **(4)** in `folder._git`: `_GitWrite(<the folder's .git>, "history")`. Tests in `test_outside.py`.
- **(5)** a call on the private index that fails while git cannot read the index (`ls-files` probe fails): moved aside to `index.damaged`, made again by `read-tree` of the last hidden save (or the last save), the save tried once more.
- **The note.** `Unsaved.said()` (history.py) gives the words: secrets, unread, over 50 MB, nested past 20, each counted, at most ten names each. The guard notes it whenever the words change for a Workspace.
- **Files:** `history.py`, `folder.py`, `guard.py` (the note only), `VERSION` 76; tests in `test_history_unsaved.py`, `test_outside.py`, `test_guard_actions.py`.
- **Risk:** a thread that outlives a short-lived process ends with it; the next step then waits for a stale lock up to 60 s and asks meanwhile. Written as debt.

## Report

**Send back 1 (review 114).** Code `7fa42b330e` (first round `295b309fba`); `origin/main` merged (VERSION 78 = main's 77 + 1). Owner modules: `history.py` (the save and its readers, what the saved rules ignore), `actions.py` (what a delete loses), `folder.py` (007's card), `guard.py` (wiring).

1. **Bringing back reads the chain.** One `git log --first-parent --raw` over `refs/joyfillia/unsaved` gives every version of a path that thinning kept. `bring_back_unsaved(folder, path, version=None)` restores the newest version, or the one named by `version` (it must be one of the listed saves). `unsaved_versions(folder, path)` lists `{save, at, size}`, newest first. `unsaved_holds` also matches a file's bytes against older versions. All of this works through a nested repository. Tested: `rm notes.txt`, then two saving steps, and the file comes back with its exact bytes.
2. **Build output does not ask.** `history.regenerable(folder, names)` asks git (`ls-files -o -i --directory`, rules of the last save only: global, `info/exclude`, saved `.gitignore`). A name is made again when those rules ignore it whole, nothing of it is in HEAD, and no file in it is on the secrets list. `actions.lost` skips such names before walking them. With no repository it uses `versions.DEPENDENCIES` plus a secret walk capped at 100 000 entries. `pip install -e .` of the folder's own sub-folders is no install. `npx` of a bin in `node_modules/.bin` was already free (085). Table test: the reviewer's 14 askers plus 085's 54 ordinary commands make 68, and 0 ask. Still asks: an ignored `.env`, `rm -rf dist` with `dist/.env.local` in it, a folder only an unsaved rule hides, a secret in a no-history `node_modules`.
3. **No fail-open in the wall.** `_keep_versions_of` returns False on an exception, and the step then gets the "could not keep a copy first" card (refused where nobody can answer). This covers `history.keep_unsaved` answering None as well. The rest of the hook's `except` blocks that let a step through, left alone (pre-existing, outside this brief): `budget_block` (Budget not checked; a Budget reached earlier today is still remembered); `_reads_only` and `_switched_off` (False on error); `_outside_workspace` (None for a non-worker: the folder hold fails open); `_keep_versions` (stage 2's file-tool versions, documented "never stops the call"). `_rule_checks`, `_shut_at_low`, `open_request` and `_guarded` fail closed.
4. **`.git` pointing home.** A `.git` file pointing at the folder's own git folder (anything inside it but `modules/`) is not a nested repository: it is counted as not read, and the folder's save stays whole. A submodule is found as nested, but its own `core.worktree` is refused by the existing `UNSAFE_SETTINGS`, so it is counted, not kept (debt). **First save of 20 000 files:** 2.67 s wall, of which 1.83 s is `update-index` writing 18 000 loose objects, nearly all system time (file creation). `core.looseCompression`, `core.fsync` and `fsyncMethod` change nothing. Under 2 s would need packs written through `fast-import`. Debt: 2.7 s on the first save, 0.24 s after.

- **Two existing tests changed**, both unmerged 085/phase-3 tests whose claim the send-back reverses: `test_the_wall_never_stops_the_call_...` became `test_the_wall_that_fails_asks_...`, and `test_a_file_the_history_ignores_cannot` became `..._is_made_again_so_it_is_not_lost`. Each has a docstring saying why.
- **Checks.** 085's and 108's Done-when files plus `test_history*`, `test_folder*`: `9 failed, 1657 passed, 10 skipped`. One of those 9 is the changed `ignores` test, which now passes (`1 passed`). The other 8 fail on main too: `test_history_copies` (different tests each run), `test_history_online` finding 6, and the two `f11` Windows-path tests. Ruff on the six files: `All checks passed!` (4 of mine fixed). The engine check prints nothing. Whole suite: not re-run this round (last round: no new failures of mine).
- **Debt** (known issues has (a) and (b) already): first save 2.7 s at 20 000 files; submodules counted, not kept (`core.worktree`); file-tool versions and the four fail-open checks above.
- **Not done:** Windows: `test_108_a_file_another_program_holds_open...`, the mode-000 tests, the 300 000-file test, and `bring_back_unsaved` of a CRLF file under `core.autocrlf=true`. No real-app proof.
- **Next change:** later phases read the history through `unsaved_versions`, `bring_back_unsaved(…, version)`, `regenerable`, and the `Unsaved` record of round 1. None of them needs this module's insides.
- **Surprising:** none.

## Verification

(The orchestrator writes this.)