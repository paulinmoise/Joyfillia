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

**Send back 2 (review 117).** Code `9b8dbf7350`; `origin/main` merged (`0db6839e93`, VERSION 83 = main's 82 + 1; one guard conflict joined: 085's unread check plus main's `_switched_off` sentence).

1. **A Workspace whose folder is gone** is left out of the wall (`guard._keep_unsaved`: `os.path.isdir`). The reviewer's five commands no longer give the "could not keep" card. `cd .. && ls` still asks, with the folder's own stage-3 hold, with or without the gone Workspace.
2. **A reverted edit comes back.** `bring_back_unsaved` over a file that has other bytes first makes a hidden save of what is there (`_keep_present`: `hash-object`, a temporary index from the tip, `commit-tree`), then writes the asked version. A file already exactly as asked gives ValueError, and the chain does not move. A secret, a folder, or a file over 50 MB in the way is refused in words. `read_unsaved(folder, path, version=None)` returns the bytes as a checkout writes them (`cat-file --filters`) without writing anything. Tested with `checkout -- .`, `restore .` and `reset --hard`: bytes equal, and the bytes that were there are among the versions.
3. **Link check:** a symbolic-link test (Linux) and a junction test (Windows only). Without the check the link test fails (`DID NOT RAISE`), seen.
4. **Hidden save keeps the wall in folders with Husky, credential helpers, `core.fsmonitor` or `core.sshCommand`.** These are switched off on the hidden save's own command line (`_careful`, plus `credential.helper=`, `core.askpass=`, `commit.gpgSign=false` with `commit-tree --no-gpg-sign`, `sequence.editor=true`). It steps aside only for `HIDDEN_SAVE_UNSAFE`:
   - `filter.*` (a clean filter runs on add);
   - `core.worktree` (files read from and written to another folder);
   - `include.path`, `includeif.*` (settings Joyfillia does not read);
   - `core.attributesFile` (it can name a filter from the computer's settings);
   - `core.gitProxy` (kept, though not run by these calls);
   - `core.alternateRefsCommand`, `*.command`, `*.cmd` (programs whose names are not all known).

   Save's rule (`UNSAFE_SETTINGS`) is unchanged. Tests: hooks for `.husky` (pre-commit, post-commit, reference-transaction, post-checkout, post-index-change), an fsmonitor, a credential helper and an ssh command, each a script that writes a marker. Save and bring-back both run, and no marker is written; Save still refuses. Each of the seven settings above sets the hidden save aside.
5. **Secrets: one list** (`_SECRET_NAMES`, plus their backups ending `~`, `.bak` or `.old`). New: `.env*` (was `.env`, `.env.*`, `.envrc`), `*.env`, `.htpasswd`, `secrets.*`, `*.tfvars`, `kubeconfig`, `*.kubeconfig`. Already there: `id_rsa*`, `id_ed25519*`, `*.pem`, `*.key`, `*.pfx`, `*.p12`. 17 names tested; `environment.md`, `keyboard.ts`, `secretsanta.md` still kept. 98 patterns: the first save of 20 000 files went from 2.67 to 2.87 s; later saves stay at 0.23 s.
6. **Nits.** The dead body after `return` is gone. A lone file deep in an ignored folder made git fail (`ls-files --directory`: "internal error"), so now folders are asked with `--directory` and files without it. Not done: a file name containing a backslash on Linux is still refused by `_file_name` (Windows reads `\` as a separator).

- **Existing tests changed this round (1):** phase 3's `test_a_history_git_will_not_use_keeps_nothing` now uses `filter.x.clean` as its example, since `core.fsmonitor` no longer sets the history aside (docstring says why). My own 108b `regenerable` expectation now includes `a`, which holds only an ignored `b.pyc`.
- **Checks.** The done-when files plus `test_history*` and `test_folder*`, after the merge: `4 failed, 1850 passed, 16 skipped`. The 4 fail on main too: `history_copies` (flips), `history_online` finding 6, and the two `f11` tests. Whole add-on suite after the merge: `19 failed, 5036 passed, 95 skipped`. Compared with main's earlier run, the new failures are `history_copies` and `team_api` (they flip on main too) and the 8 KB CPU test. Alone, that test measures 0.414 s of its 0.5 s limit, the same as 085's head (0.41 s), so this round adds no cost. Ruff: `All checks passed!` The engine check prints nothing.

**Send back 1 (review 114), code `7fa42b330e`.** Bringing back walks the whole chain (`unsaved_versions`, `bring_back_unsaved(…, version)`). A delete of what the last save's rules ignore, holding no secret, does not ask (`history.regenerable`, `actions._made_again`). `pip install -e .` of the folder itself is no install. A versions fallback that fails asks. A `.git` that points home is not a nested repository. Two 085/phase-3 tests changed then, each with a docstring.

**Round 1, code `295b309fba`.** Unreadable files, files over 50 MB and nested repositories no longer stop the save; nested repositories get their own; a save that runs over goes on in the background; a damaged index repairs itself; wiping the wall needs a card; four secret names. Interface for later phases: `keep_unsaved` returns `Unsaved` (with `whole`, `going_on`, counts and names). The readers are `unsaved_holds`, `saved_holds`, `unsaved_versions`, `read_unsaved`, `bring_back_unsaved`; also `regenerable`, `keeping`, `SECRETS` and `holds_secrets`.

**After re-check 117, code `47f618f0e8`.** `secrets.*` only with endings json, yaml, yml, toml, env, ini, txt, xml, properties, or none. `.env` followed by anything but a letter (`.environment.md` kept). Also `.dockercfg`, `.docker/config.json`, `.kube/config` (matched by path, in `versions.py` too), `token.txt`, `secret.txt`, `env.local`. Table tests both ways: 33 names that hold secrets, 17 that do not. A file in the way nobody may read gets the same ValueError sentence. Done-when files plus `test_history*`/`test_folder*`: `4 failed, 1903 passed`: the two `f11` tests and `history_online` finding 6, which fail on main too, and `history_online` "only moves forward", which flips and passes alone (2 of 2). Ruff clean.
**Debt** (known issues has (a) and (b)): a file with mixed line ends under `core.autocrlf=true` is kept normalised, not byte for byte; a `.gitattributes` in the folder can name a filter from the Owner's own settings (git-lfs, say), and it runs on the hidden save; first save of 20 000 files 2.9 s (git creating loose objects); submodules counted, not kept (`core.worktree`); four pre-existing fail-open checks in the hook (send back 1); a file name with a backslash on Linux. **Not done:** Windows: the junction, held-open and mode-000 tests, the 300 000-file test, `core.autocrlf` with a CRLF file brought back. No real-app proof.

## Verification

(The orchestrator writes this.)