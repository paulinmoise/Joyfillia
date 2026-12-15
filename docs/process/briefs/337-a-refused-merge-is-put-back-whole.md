# 337: a refused merge is put back whole on Windows, whatever git's line ends

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the merge into the Owner's folder and its put-back (the Owner's files)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (the Owner's computer, Windows), own worktree. One test file at a time, never the whole add-on suite (the hosted Windows run on your pushed branch judges it). Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait, never start a second copy). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`
- **Approach first:** yes, short (ten lines): how "is this file what the merge wrote" is decided, and how a file is put back. Push it and stop until it is approved

## Goal

Review [336](336-review-of-the-merge-of-a-copy-under-load.md) blocked brief 326, which is on `main`: with `core.autocrlf=true`, git's default on Windows, a merge that is refused part-way leaves the files it already wrote in the folder and names them as the person's own ("as you left it: a.txt, c.txt"), while the file that stopped it is unmerged. "Save" would then keep half a merge. The cause: `_holds` and `_put_back` in `history_copies.py` compare the file's raw bytes with git's stored version, and git wrote the file with other line ends. After this brief a refused merge leaves the folder as it was before the merge, on every line-end setting, and still keeps a line a person typed in between.

Name the one place that answers "does this file hold the merge's version" and make every caller ask it. Do not add a second comparison beside the first.

## Read first

- Review 336's "Report", whole (it has the probe that shows the fault and a suggested fix: compare what git would store, restore through git's own line-end conversion)
- Brief 326 (`docs/process/briefs/326-the-merge-of-a-copy-holds-under-load.md`) and brief 320's history of the same family of fault (`versions.py` `_same_line_ends`: CRLF, and `\r\r\n` from text-mode writing)
- `joybot-engine/addon/joybot/history_copies.py`: `merge_copy`, `_holds`, `_put_back`, `_in_use`, `one_at_a_time`; `history.py` (how git is called); `joybot-engine/tests/test_history_copies.py` and its fixture (it sets `GIT_CONFIG_NOSYSTEM=1`, which is why no test met the fault); `test_history_plants.py` (the fence that counts public calls and git starts: a new git call must be registered there)
- "Left open by brief 330" in `docs/process/known-issues.md`

## In scope

- Finding 1 of review 336, tests first: a merge of three files refused at the second (a file held open), under `core.autocrlf` `true`, `input` and `false`, with files that have LF, CRLF, mixed line ends, no final new line, and a `.gitattributes` that sets `eol`. After the refusal: every file is byte for byte what it was before the merge; a line typed into one of them between the check and the refusal is still there; a file the merge made is gone; a file the merge deleted is back. The refusal's words name as "yours" only what a person changed
- Finding 2: a file left under `*.joyfillia-check` by a program killed in `_in_use`. A merge refuses in plain words while one exists, and the words say which file and that nothing was merged; say in the Approach whether the next start can safely move it back by itself (only if nothing by the real name exists)
- The tests run with the setting given by the test itself (a repository-level `core.autocrlf`), so the hosted machine and a builder on Linux meet the same thing
- `VERSION` and its pin (`joybot-engine/tests/test_tool_lines.py`); the fence in `test_history_plants.py` for any new git call

## Not in scope

- The hidden save not taking `one_at_a_time` (a note of the review): write what it would take under "Next change"
- A kill in the middle of the merge itself (known issues, brief 330). Any screen. The engine's folders

## Constraints

- Words a person reads are plain and name no other product; a refusal says what was done and what was not
- No existing test weakened. No new dependency. Engine folders untouched
- Git is called the way `history.py` calls it (its locks, timeouts and environment); count the git starts you add, the merge is already slow under load (brief 330 measured 6.7 s for one copy)
- Proof on this computer, which is Windows with `core.autocrlf=true` in its own git settings: say so in the Report, with the real output

## Threat note (tier 3 only)

What can be lost is the Owner's own work in the folder. Roads: a put-back that overwrites a line typed after the merge began; a put-back that is skipped, so half a merge stays and is saved; a file taken for the merge's that is a person's (deleted or overwritten); a path from git's output used without being held inside the folder (`..`, an absolute path, a link that leads out); a leftover `*.joyfillia-check` an Agent plants to make merges refuse for ever or to have a file of its choosing moved over a real one. For each, the Report says closed, with the test that shows it, or open, with why.

## Skills to load

`tdd`; `diagnosing-bugs` (reproduce review 336's probe first, as a failing test)

## Done when

- The tests of "In scope" pass on this computer and failed before the fix (say which were red)
- `python -m pytest joybot-engine/tests/test_history_copies.py joybot-engine/tests/test_session_copies.py joybot-engine/tests/test_team_report_doors.py joybot-engine/tests/test_history_plants.py joybot-engine/tests/test_tool_lines.py -q -p no:cacheprovider`, one file at a time, pass; the merge tests of `test_team_api.py` (`-k "merge or clash"`) pass
- Your branch's hosted Windows run fails nothing that `main`'s run passes (read it yourself; known flakes there: `test_door`'s hand-over test, `test_stand`'s two engines, `test_secretscan`'s `hex-last`)
- The engine-untouched diff prints nothing; ruff passes on what you touched (if the commit hook says lefthook is not on the PATH, commit from the shell where `activate.ps1` ran, or run ruff by hand and say so; never `--no-verify`)
- The Report lists what you did not run

## Stop and report if

- a secret or a permission is needed
- the same error comes back a second time
- the fix needs a change to how the merge itself is done (not only to how its work is recognised and put back)

## Approach

1. **The one place:** `_as_they_are(folder, changing, merged)` in `history_copies.py` replaces `_holds`. For each path the merge touches it answers one of: `before` (the bytes it had before the merge), `merge` (the bytes git's checkout writes for the merge's version), `missing`, or `other` (a person's). `_put_back`, both its loops, and the `update-ref` put-back ask only it.
2. **Before:** just before `read-tree -m -u`, one `hash-object -w --no-filters --stdin-paths` over the regular files the merge changes or deletes keeps their exact bytes as loose objects (no line-end conversion, so LF, CRLF, mixed and no final new line all come back exactly as they were). `before` = the file's raw id now (one more `hash-object --no-filters --stdin-paths`, failure path only) equals the kept one.
3. **The merge's:** `git --attr-source=<merged tree> cat-file --filters --path=<p> <into>`: the same line-end conversion and `.gitattributes` (`eol`) checkout applies, one call per file, failure path only (`--batch --filters` gives a wrong size in its header on git 2.54, tried). `merge` = the file's bytes equal that. Links: compared by where they lead, as today.
4. **Put back:** `merge` or `missing` → the kept bytes written raw, through a temporary file and `os.replace` (never through a link); a made file that is `merge` → removed; `other` → left and named "yours"; `before` → untouched. Then `read-tree old` as today.
5. **Git starts added:** one on a merge that succeeds (the keep-the-bytes step); on a refused one, two plus one per changed file.
6. **Paths:** `_what_changes` refuses a path from git with `..`, `.`, an empty part, a leading `/`, a drive or a `.git` part (nothing merged); links out stay refused by `_in_the_way`.
7. **Finding 2:** at the start of `merge_copy`, a `*.joyfillia-check` among the folder's changes (the status read it already makes, no git start added) refuses: "A file was left at b.txt.joyfillia-check by an earlier merge that was stopped. Nothing was merged. Move it back to b.txt, or remove it, then merge again." No automatic move back: an Agent could plant one to have Joyfillia put a file of its choosing at a real name past the guard. It does not refuse merges for ever: the person removes it, and any untracked file already blocks a merge today.
8. **Slices, tests first:** (a) the three-file refusal under `autocrlf` true/input/false × LF/CRLF/mixed/no-final-newline, plus `eol` in `.gitattributes`, a made and a deleted file; refused at the second file by holding it open on Windows and by a read-only folder elsewhere; the typed-line test under `autocrlf=true`; red first. (b) the fix. (c) finding 2. (d) the path check. (e) `VERSION` 178 and its pin, the fence.
9. **Risks:** the keep-the-bytes step writes each changed file once more into `.git` (a large file costs its size; removed by git's own clean-up); attributes during checkout are read from the merged index then the folder, mine from the merged tree only: where they differ, a merged file is named "yours" (kept, not lost).
10. **Check:** "Done when" as written, one file at a time, with this computer's own `core.autocrlf=true` shown in the Report.

## Report

(The worker writes this. 30 lines at most.)

- **Built:** three lines
- **Commands run:** each with the last lines of its real output
- **Files changed:**
- **The standard:** the owner module; the rules of part 3 the diff touches; whether a debt of part 5 rose or fell; the two questions, a sentence each
- **Branch and commit:**
- **Not done:**
- **Surprising:**
- **Next change:** easier or harder, and any debt left (what, owner, when to revisit)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
