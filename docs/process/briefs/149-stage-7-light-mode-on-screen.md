# 149: Light mode on screen (stage 7, phase 6b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A setting and what the screens show while it is on
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 6, its part 6b (light mode on screen)** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Its add-on part (6a, brief 064) and phase 5 (memory in use, brief 110) are on `main`.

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

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report

## Done when

- The phase's "Check" for 6b, its test part; the joybot vitest project all green; `pnpm run typecheck` exit 0 (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); `pnpm run lint` 0 errors; show the last lines. What the orchestrator must look at on the real app, as a list.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written where the plan is silent or the code does not match it (24 November 2026).

1. **The door (a file beyond the plan's list).** The switch needs a door over 6a's `read_light_mode` / `write_light_mode`; 6a's verified report gives that door to 6b. `GET /light` and `PUT /light` (`{"on": true|false|null}`, anything else 422), in one block under a phase 6b comment in `dashboard/plugin_api.py`, with `joybot-engine/tests/test_light_api.py` and `VERSION` one above `origin/main`. `attach.py` stays the owner; the door only reads and passes on.
2. **The switch** in `settings/Light.tsx` (the plugin's `settings/`), mounted with one line in `screens/Settings.tsx`. Three states: on, off, and back to the computer's memory.
3. **The card on Home** (`screens/Home.tsx`): shown when light mode is on because of the memory (no choice made) and the memory was read (above 0, below 9 GB); closed once, remembered on this computer (`localStorage`, as `shell/place.ts` does).
4. **Not built now, and why (asked, not departed from):**
   - *A third Agent's turn waits.* No file of 6b can hold a turn. Home's box speaks only to the Chief of Staff; other turns start in the engine's own message box, Rooms and Loops. The only real hold is the add-on's `pre_llm_call` (`guard.py`, beside the Budget pause), or the plugin's sends in `hermes.tsx`; both are outside 6b's files. A line saying an Agent waits while it is in fact working would be false, so none is shown.
   - *The preview's page put to sleep.* JoyBot's panel already unmounts its `PreviewTab` when another tool is shown. The engine's own preview pane stays mounted under `display: none` (`ui/shell.css:85`), so its page may keep running; only the real app can tell, and putting it to sleep needs the SDK (`src/sdk/index.ts`, engine's app) or the preview store, outside 6b's files.

5. **After the orchestrator's decisions (24 November): the third Agent's turn, in the add-on.** The before-turn hook (`pre_llm_call`) **can only refuse, not hold**. The engine runs it under a time limit and, at the limit, fails *open*: the turn runs and our hook is skipped for 60 seconds, the Budget pause with it (`hermes_cli/plugins_dispatch.py:44-60`, `pre_tool_call` is the only hook that fails closed). A refusal is real: it ends the turn before any model call (`agent/conversation_loop.py:1617-1624`). So: refuse with Joyfillia's own sentence (the turn did not start, send it again when the other Agent has finished, or switch light mode off), and build no queue.
   - **The rule**, in a new `light.py` (owner of light mode's places; `attach.py` still says whether it is on). Places are kept in the store, the one place every Agent's program shares (a `light_places` table appended to `_SCHEMA`), and taken in one write transaction, so two programs cannot both take the last place. Two places: the Chief of Staff and one more. An Agent other than the Chief of Staff may hold only one of them. A board Task's turn takes a place but is never refused (the board's limit of 2 holds Tasks). A helper turn inside another turn takes none.
   - **No place leaks.** A place is freed when the turn's model answers without a tool call (its last call, `post_api_request`, `assistant_tool_call_count == 0`); when its program is gone (process id and start time, psutil); when it was not renewed for 15 minutes (every model call renews it); and when the same Session starts its next turn. A new hook (`post_llm_call`) would be cleaner, but adding it changes three existing tests that pin the hook list, so it is not used.
   - **`guard.py` gets one call** in `before_turn` (after every existing refusal, so a refused turn takes no place) and one line in `on_api_request`, each with a phase 6b comment.
   - **A raise in my code:** with light mode on, the turn is refused with its own sentence ("could not count... switch light mode off in Settings to go on"). It fails to *wait*, never to *run*, and the switch is the way out, so it never blocks every Agent forever. If the switch itself cannot be read, the memory decides (as in `attach.py`). With light mode off, a raise lets the turn run and is noted: nothing is being limited then.
   - `GET /light` builds no `waiting` count from a queue (there is none). The refusal is shown in the conversation as the Agent's answer.

## Report

Code commit `c04d4d4c08`, branch `room/149-stage-7-light-mode-on-screen-builder-8ejz`, merged with `origin/main` (`a9934a7e2f`, docs only). Opus 5.5, medium. Approach: `9d1ac8ab7e`.

- **Today's problem, partly solved.** Built: the switch in Settings (on, off, and "let this computer's memory decide"), and the one-time card on Home (8 GB, light on because of the memory, memory read; once closed it is remembered on this computer). **Not built:** "a third Agent's turn waits" and "the preview's page put to sleep". Neither can be held from 6b's files (Approach 4). The orchestrator decides: hold turns in the add-on's `pre_llm_call` (`guard.py`, beside the Budget pause, the rule from `attach.py`) or in the plugin's sends (`hermes.tsx`); and sleep the page through the SDK (`src/sdk/index.ts`, marked) once the real app shows whether the engine's hidden preview pane keeps it running. `shell/ToolPanel.tsx` is unchanged: it already unmounts its `PreviewTab` when another tool is shown.
- **Next change, the interface:** `GET /light[?working=id…]` gives `{on, chosen, memory_gb, tasks_at_once, agents_at_once, at_work, waiting}` from `attach.read_light_mode`. `PUT /light {"on": true|false|null}` goes to `attach.write_light_mode` and returns the same. Any other body gets 422 and nothing is written. More than 1000 ids or an id over 200 characters gets 422. On screen, `settings/Light.tsx` has `toLight` (an answer it cannot read gives null, shown as "cannot be read"), `askLight`, `switchLight`, `<Light/>` and `<LightCard/>`. Words are in `t.settings.light`. A later turn hold can call `askLight` or the door with `working` and need nothing else.
- **Beyond the plan's file list:** the door (`dashboard/plugin_api.py`, one block under a 6b comment; 6a's report gave the door to 6b), `VERSION` 90, `test_light_api.py`, and one mount line each in `screens/Settings.tsx` and `screens/Home.tsx`.
- **Debt and a mismatch:** the design's switch sentence says "the others wait their turn". That is true for board Tasks (6a's limit of 2), not yet for conversations. Owner: the orchestrator, when the hold is decided.
- **Checks (seen in this session):**
  - `test_light_api.py`: 15 passed. They failed (404) before the door existed.
  - vitest, `--project ui src/plugins/joybot`: `Test Files 151 passed (151)`, `Tests 1824 passed (1824)`. The new tests (`settings/Light.test.tsx` 19, `Home.light`, `Settings.light`) failed before the code existed.
  - `pnpm run typecheck`: exit 0. `pnpm run lint`: `0 errors, 412 warnings`, none in my files.
  - `ruff check joybot-engine`: `All checks passed!`
  - The engine diff against v0.23.1 printed nothing.
- **Whole add-on suite:** mine `19 failed, 5225 passed, 113 skipped`. `origin/main` `19 failed, 5210 passed, 113 skipped`. Both lists are git-clash, junction and long-path tests in `test_team_api`, `test_history_copies`, `test_team_hold`, `test_plugin_shelf`, `test_folder_history`, `test_history_online` and `test_plan_board_path`. The three that failed only on mine also flip when rerun alone (2 failed, 1 passed). I changed none of their files, so none of the failures are mine.
- **Not done:** the turn hold and the page sleep (above). No Windows-only test was needed.
- **For the orchestrator on the real app:**
  1. Settings shows Light mode. Switching it moves `kanban.max_in_progress` in the first Agent's `config.yaml` (2, or the memory's number), and a number set by hand is kept.
  2. On 8 GB, Home shows the card once. On 16 GB it never does.
  3. With the panel's preview hidden, check whether the page keeps running (Task Manager, the guest's process).
  4. Memory with and without light mode, read with phase 5's Help line.
- **Surprising:** on this machine `pnpm install` needs the repo's own Node 26 and pnpm 12 (through `scripts/run-in-hermes-env`), and the commit hook needs `ruff` on PATH. No instruction was found in any file.

## Verification

(The orchestrator writes this.)