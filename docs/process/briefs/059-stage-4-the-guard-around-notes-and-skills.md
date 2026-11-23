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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)