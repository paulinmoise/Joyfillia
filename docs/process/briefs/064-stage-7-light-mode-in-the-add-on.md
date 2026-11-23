# 064: light mode, in the add-on (stage 7, phase 6a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A setting and the limits it changes
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 6, slice 6a only, "in the add-on"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). 

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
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

- The phase's "Check", its test part: the test file the phase names, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

No departure from the plan's owner module (`attach.py`), files or check. Where the plan is silent:

- **Where the setting lives:** in the first Agent's `config.yaml`, next to the Tasks limit it governs, in a section `joybot: {light_mode: true|false}` (absent means automatic: on when memory is under 9 GiB, which is what an "8 GB" laptop reports; unreadable memory counts as small). The same section remembers the number Joyfillia last wrote (`tasks_written`), so a number the Owner set by hand is told from our own and kept, while ours follows the switch.
- **Light on:** `kanban.max_in_progress` 2. **Off:** the memory's own number (`tasks_at_once`, unchanged).
- **Offered to the screens:** functions in `attach.py` (`read_light_mode`, `write_light_mode`, `agents_at_work`). The app already knows which Agents are busy; the add-on only counts the ones it is handed and gives the limit (2 when light, none otherwise) and how many wait. No HTTP door is built: `plugin_api.py` is a shared file and not in 6a's files. 6b (or whoever holds it) adds the door over these functions.
- Existing signatures (`write_company_settings(root, *, memory_gb)`, `_company_settings`, `tasks_at_once`) keep working as they are; existing tests patch them.

## Report

Commit `7b63fb2ea9` on branch `room/064-stage-7-light-mode-in-the-add-on-bui-3n9c`. Tier 2, turn-based, Sonnet 5.5.

- **Today's problem:** light mode did not exist. Now `attach.py` (the owner) holds it: `light_mode_on(settings, memory_gb)` (the Owner's switch if set, else on below 9 GiB; unreadable memory counts as small), light on gives 2 board Tasks at once, off gives `tasks_at_once(memory)`. A number the Owner set by hand is kept. JoyBot moves only its own two numbers (2, or the memory's), and only when the switch is moved or chosen.
- **Next change:** the interface for 6b and phase 5, no insides needed:
  - `read_light_mode(root, *, memory_gb=None, working=None) -> {on, chosen, memory_gb, tasks_at_once, agents_at_once (2 or None), [at_work, waiting]}`. `working` is the ids of Agents the screens know are busy; the add-on counts each once.
  - `write_light_mode(root, on: True|False|None, *, memory_gb=None) -> bool`. None gives the choice back to the memory. Anything else raises `ValueError`.
  - The switch is kept in the first Agent's `config.yaml` as `joybot: {light_mode: bool}`. Constants `LIGHT_AGENTS = LIGHT_TASKS = 2`, `LIGHT_BELOW_GB = 9`.
  - `write_company_settings` and `_company_settings` are unchanged for existing callers.
- **No HTTP door:** `plugin_api.py` is shared and not in 6a's files. 6b adds the door over the two functions above.
- **Check:** `test_attach.py`: 97 passed (58 before; 39 new tests fail on old `attach.py`, pass on new). Covers: light on gives 2, off gives the memory's number, a hand-set number is kept (on, off, automatic), 8 GB or less is on by itself, junk values are ignored, no empty section is left behind, reading never writes, only the first Agent's folder is written.
- **Whole add-on suite:** mine 14 failed, 2544 passed, 43 skipped. `origin/main` 14 failed, 2496 passed, 43 skipped (48 fewer tests). Both lists are git and clash tests in `test_team_api.py`, `test_team_hold.py` and `test_history_copies.py`. They differ between runs on both branches (rerun alone: mine 6 and 7 failed, main 9). So they are flaky on Linux, not mine. I changed no file they use.
- **Engine untouched:** `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` printed nothing.
- **VERSION:** 68 (`origin/main` was 67 at the merge; the orchestrator renumbers).
- **Not done:** no door, no screen (6b). No Windows-only test was needed. Memory is judged by `psutil` total; the real 8 GB reading on Windows is for 6b's real-app check.
- **Surprising:** nothing. The setup command in the brief gives the interpreter only through `$__HERMES_TEST_PYTHON` inside `run-in-hermes-env`, and `sys.executable` is the bare python. I used the venv one under `/tmp/hh/installs/.../venv/bin/python`.

## Verification

(The orchestrator writes this.)