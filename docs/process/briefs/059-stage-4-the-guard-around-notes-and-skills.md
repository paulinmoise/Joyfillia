# 059: the guard around the notes and the skills (stage 4, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and the hold on a folder
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2, "The guard around the notes and the skills"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Brief 031 (an Agent on a key runs at Low) and brief 058 (stage 5's rule seam in `guard.py`) change `guard.py` at the same time and are not on `main` yet: keep your change to `guard.py` to the few lines that call your rule in `folder.py`, so the merge is small.

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-4-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests the way brief 057 proved (52 seconds, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import sys;print(sys.executable)"`, then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. The whole add-on suite takes about three minutes there: run it before you report, and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail on Linux on main too; say which failures are yours, which are not).
- What only Windows can prove (paths, junctions, short names, labels, a program at Low): write the test, let it skip off Windows with a reason, and list every such test under "Not done" so the orchestrator runs it on Windows. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build the add-on part only, and say under "Not done" exactly what is left, unless `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes: then build it all.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part: the folder and guard test files you add or extend, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner module, files and check unchanged. Where it is silent:

- **Which folder is the notes folder** is answered in `folder.py` (`notes_folder(folder)`): `brain`, unless a `brain` without the marker `.joyfillia-notes` is already there (the Owner's own), then `Brain notes`. While no `brain` exists, `brain` is held, so an Agent cannot make one first and push the notes aside. Phase 1's writer should ask this function, not decide again.
- **What counts as changing it**: the places the history rule already reads (file tools' paths; a command's arrows, what a changing program is pointed at, a copy's destination, writing options, `workdir`, a move into the folder with `cd`). Copying out of it, `cat`, `type` and `read_file` are free. Only the notes folder at the top of the Workspace's folder, or of the copy the work is held to.
- **Skills**: `.agents/skills` and `.hermes/skills` (the engine's two, `agent/skill_utils.py:517`), and `.agents` or `.hermes` themselves, at any depth, as `.git` is: a copy's root and a nested project's root load their own.
- **Any spelling**: case, trailing dots and spaces, `::$INDEX_ALLOCATION`, an 8.3 short name, a shell pattern aimed at the name, and the path with links followed (`os.path.realpath`), as `in_history` reads them.
- **Refuse wins**: the notes check runs before every other, so a command that also changes something the Owner is asked about is refused, never approved with the note write inside it. Skills are asked after the history, on the same card kind (`Outside(skills=True)`, its own headline).
- **guard.py**: one `if` that blocks with `Outside.refusal()` when `notes` is set (no request recorded: ruling 8, no card), and one line choosing the "ask again" note for a skills card. Nothing else.

## Report

**Done.** Code commit `33245befe5` on `room/059-stage-4-the-guard-around-notes-and-s-jkze`; approach `344429efd9`. Files: `folder.py`, `guard.py` (+8 lines), `VERSION` 66 → 67, new `tests/test_folder_notes.py`, `tests/test_guard_notes.py`. `outside.py` was not needed: the card's words live beside the history's, in `folder.Outside`.

**Today's problem: solved.** An Agent's `write_file`, `patch` or command that changes the notes folder is refused with words naming `brain_remember`, and is not put on Approvals (ruling 8). A change in `.agents/skills`, `.hermes/skills`, or `.agents`/`.hermes` themselves (any depth) raises an Approval card headed "An Agent wants to change the skills of this folder"; where nobody can be asked it is refused. Reading is free. A worker is held the same way in its copy, and is refused the Workspace's own notes too. The Owner's file doors are not held (tested). A refusal wins over a card for the same command.

**Next change: easier.** The interface for phases 1, 3 and 6 is in `folder.py`: `notes_folder(folder) -> str` (where the notes go: `brain`, or `Brain notes` beside an unmarked `brain`), `in_notes(path, folder)`, `in_skills(path, folder)`, constants `NOTES`, `NOTES_BESIDE`, `NOTES_MARK`, `SKILLS`, `SKILLS_HEADLINE`, and `Outside.notes` / `Outside.skills`. Phase 1's writer should call `notes_folder` and not decide the name again. The guard only reads `Outside.notes`; brief 031 and 058's merge with `guard.py` meets 3 small hunks.

**Checks run (this session, Linux):**
- Plan check `pytest joybot-engine/tests -q -k "folder or guard"`: `9 failed, 820 passed, 4 skipped`; main in the same place: `8 failed, 686 passed`. All 9 failures are on main too, or flip from run to run on main (below).
- New files alone: `135 passed, 2 skipped in 2.40s`.
- Whole suite: mine `15 failed, 2630 passed, 45 skipped in 173.51s`; `origin/main` `13 failed, 2497 passed, 43 skipped in 166.56s`. Failures that differ are all in `test_history_copies.py` and `test_team_api.py` (git merges, which touch neither rule). The 7 "only on mine" run alone: `4 failed, 3 passed` on mine and `3 failed, 4 passed` on main: flaky, not mine. Failing on both: `test_f11_*` long paths, `test_plan_board_path`, `test_team_hold` link tests (Linux).
- `git diff --stat v0.23.1 -- agent gateway … "*.py"`: printed nothing. `ruff check` on the four files: all passed.

**Choices the plan left open** (in "Approach"): an unmarked `brain` is the Owner's own; while none exists `brain` is held. `cd brain` and `workdir: brain` are refused (as `cd .git` is held), so a command must read notes with `read_file`. A bare `*` is not aimed at the notes (an existing test keeps `rm -rf *` free); `b*` is. A NUL path stays the history rule's (asked), as an existing test requires.

**Not done (Windows only, skip here with a reason):** `test_windows_a_real_junction_and_short_name_into_the_skills_are_asked_about`, `test_windows_a_real_brain_folder_named_in_capitals_is_the_notes`. The link tests run here with symbolic links. The real-app check (an Agent refused a note in words; a skill raising a card on Approvals) is not run: no app here.

**Limits, as for `.git`:** a tripwire on what a call names, not a wall. A program the Agent writes and runs, or `git clean -X` (removes ignored files, the notes among them), is not seen; the store stays the record and phase 1 writes the notes again.

**Surprising:** nothing found in files that read as an instruction.

**Send back 1** (`5f25e020ec`): a path spelled all in short names (`KIGALI~1\AGENTS~1\skills\x\SKILL.md`) did not sit under the long-named folder, so the "outside as written" answer came back first. That was still a card, but labelled "outside the folder", not the skills. Fix in `folder.py`: `long_form(path)` writes the longest part that exists in its long form (`GetLongPathNameW`, links not followed), then the rest as written. `in_notes` and `in_skills` read both spellings, and the skills are checked right after the notes, before the as-written answer. New Windows-only tests (skip here, **not run**): `test_windows_every_part_short_and_the_end_not_there_yet_is_still_the_skills`, `test_windows_the_notes_spelled_in_short_names_are_refused`, `test_windows_brain_notes_spelled_in_short_names_are_refused`; the failing one is unchanged except that it now uses the `short()` helper. Linux: new files `135 passed, 5 skipped`; `-k "folder or guard"` `8 failed, 821 passed`, the same failures as main. Seen, not changed (not this phase's rule): a short-spelled path into the folder, `.git` included, is asked about as "outside the folder" by the as-written check. It fails closed, but the card says the wrong thing.

## Verification

(The orchestrator writes this.)
**After the review (067)** (`e8dcdd12ea`). One failing test per finding, each seen failing (24 failed), then the fix, all in `folder.py`:
1. Marker: `brain/.joyfillia-notes` and `Brain notes/.joyfillia-notes` are refused at any spelling, even beside an Owner's own `brain` (`in_notes`). `notes_folder` now answers `Brain notes` once that folder holds the marker, so a marker appearing in `brain` does not move the notes. Any folder holding the marker is held, both when both do. Phase 1's writer puts the marker in the folder it writes. Tests `test_067_1_*`.
2. Patterns: any pattern that takes the name counts (`?rain`, `[b]rain`, `*ain`, `?agents`, `*gents`, `.?ermes`); only a bare `*` (or `**`) stays free (`rm -rf *` still free). Tests `test_067_2_*`.
3. Hard links: `cp -l`, `cp --link`, `cp -al` count what they copy from as changed; `link` and `fsutil hardlink` count every word; rsync's `--link-dest` names a place it changes. `ln`, `mklink /H` and `New-Item -ItemType HardLink` were already held (tests now pin them). This also holds the same links made from `.git` and from outside the folder. Tests `test_067_3_*`.
4. A copy's notes name comes from the Workspace's folder (`in_notes(..., named_by=)`): in a copy of a Workspace whose notes are `Brain notes`, `Brain notes/a.md` is refused and `brain/a.md` is free. Test `test_067_4_*`.
Linux: new files `171 passed, 5 skipped`; whole suite `12 failed, 2669 passed, 48 skipped`, every failure also failing or flaky on main (git merge files, `f11` long paths, board path, link/junction holds). Lint passed. For Windows: the 5 `test_windows_*` again; `fsutil`/`mklink /H` are read as text and tested here. Still debt, as the orchestrator records: commands the guard cannot see (programs, `$(…)`, `find -delete`, `git clean`, a destination of `.`), and instruction files such as `AGENTS.md` (a job of its own).
