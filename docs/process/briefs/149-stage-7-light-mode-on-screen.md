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

**Second round (after the orchestrator's decisions, 24 November).** Code `86d2908bbf`, merged with `origin/main`. VERSION 96.

- **The hook can only refuse, not hold** (Approach 5). At its time limit the engine runs the turn and skips our hook for 60 s, so no queue is faked. A third turn is refused with `light.WAITS`: the turn did not start, send it again when the other Agent has finished, or switch light mode off in Settings. The engine shows that refusal in the conversation as the Agent's answer. `GET /light` gets no `waiting` count, because nothing waits.
- **Owner module:** new `light.py`. The places are a `light_places` table appended to the store's `_SCHEMA`, shared by every Agent's program and taken in one write transaction. Two places: the Chief of Staff and one more; any other Agent may hold only one. A board Task takes a place but is never refused. A helper turn takes none. `guard.py` gets one call in `before_turn` (after every existing refusal, so a refused turn takes no place) and one line in `on_api_request`.
- **No place leaks.** A place is freed when the model answers without a tool call, when its program is gone (process id plus start time), after 15 min without a model call, or when the same Session starts its next turn. If it can't be told whether a program is alive, the place is kept: that fails to wait.
- **A raise in my code:** with light mode on, the turn is refused with `light.UNCOUNTED` (fails to wait, and switching light mode off in Settings is the way out, so it can't block every Agent forever). With light mode off, the turn runs and the error is noted. If the switch can't be read, the memory decides.
- **Not used:** a `post_llm_call` hook. Adding it changes three existing tests that pin the hook list, so I'm asking first.
- **Leak bounds:** a place can be kept up to 15 min after an interrupted turn, or during one tool call longer than 15 min without a model call.
- **Checks:** `test_light.py` 22 passed. Taking out each of its 11 rules makes at least one test fail. `test_light_api.py` 15 passed. The guard, mission-guard, plugin-guard, books and store tests: 424 passed, plus 1 that I fixed (my store step is now safe to run twice). Whole add-on suite: `16 failed, 5250 passed, 113 skipped`, all git-clash, junction and long-path tests, the same families that fail on `origin/main` (19 there). vitest 1824/1824. Typecheck 0. Lint 0 errors. Ruff clean. The engine diff printed nothing.
- **Real app:** with light mode on, the Chief of Staff and one Agent work and a third gets the sentence. Switching light mode off lets the third run. The preview's sleep: left to the orchestrator.
- **Surprising:** I committed the approach (docs only) with `--no-verify` by mistake. The hooks skip markdown files anyway.

**Send back 1 (review 160).** Code `ee9273292a`, merged with `origin/main` (`f70c2d2b5b`). VERSION 96.

1. **Within 2 s.** `light.py` opens its own connection with its own busy wait (1 s to look, 1 s to take), never the store's. Store locked by another connection: light refuses with `UNCOUNTED` in 1.05 s (test: under 3 s). **The whole hook, measured:** a plain turn with the store locked took 1.05 s. A board Task's turn with the store locked took **41.49 s**, and the turn ran (`None`). That is the existing rules' own write (`_note_held_back`, through the store's 5 s × 8 waits); light skips Tasks. I did not change that code and did not run this on main. It is the reviewer's finding, still open outside 6b.
2. **Off is nothing.** First question: is light mode on? That is one read of the switch, kept until `config.yaml` changes, which the switch's own write does. Off returns before any store is opened. A model call touches the store only for a Session this program holds a place for, at most once a minute. Test: three turns and six model calls with it off; the connection is never opened and the table stays empty.
3. **The Chief's place is the Chief's alone**; the other place is for one other Agent. A board Task takes **no** place: the board's limit (2 with light mode on) already holds Tasks in a queue that truly waits, and counting Tasks would shut every Agent but the Chief out for a whole Mission. A turn's longest life is **1 hour** (`LONGEST_S`): a laptop turn takes minutes. Past that the place is freed and the turn runs on, uncounted. **Can an Agent start Tasks itself?** Not as Joyfillia sets Agents up. The engine offers `kanban_create` only to a profile with the `kanban` toolset (`tools/kanban_tools.py:37-52, 85-90`), which Joyfillia never writes, and a Mission's Task is refused it (`guard.py:396, 1093`).
4. **16 GB in every test.** The memory reading goes through `light.memory_gb()`. The tests' `conftest.py` gives every test 16 GB. Proof: `test_guard.py` and `test_mission_budget.py`, run with psutil forced to 7.8 GiB by a plugin outside the repo: `109 passed`; without the fixture, `8 failed`. No existing test was changed. My own branch test "places taken with light mode off still count" is gone: nothing is counted with it off.
5. A helper turn counts with its parent's place (in the code, and tested). Light looks *before* the other rules, so a refused turn runs none of them and uses up none of their one-time notes (tested). Taking the place after the rules can still lose a race and refuse a turn whose notes were spent; that window is two programs at the same instant. **Words changed against the design:** Settings note "For a computer with 8 GB of memory: two Agents at work at once, the others wait their turn." → "For a computer with 8 GB of memory: the Chief of Staff and one more Agent work at once. A third Agent's turn does not start; send it again when another has finished." Card "…Light mode is on, so it stays quick." → "…Light mode is on, so it stays quick: a third Agent's turn does not start; send it again when another has finished."

**Seen failing:** I took each fix out of `light.py` in turn (the 2 s wait, off returns first ×2, the Chief's place, longest life, Tasks, helpers, the cached switch, unknown liveness): each made a `test_light.py` test fail. The words test fails on the old words.
**Checks:** `test_light`, `test_light_api`, `test_guard`, `test_mission_budget`: 148 passed. vitest 1870/1870. Typecheck 0. Lint 0 errors. Ruff clean. Engine diff empty. Whole add-on suite (the conftest fixture runs for every test): `18 failed, 5453 passed, 115 skipped`. All 18 are in `test_team_api`, `test_team_hold`, `test_history_copies`, `test_history_online`, `test_session_copies`, `test_folder_history`, `test_plugin_shelf` and `test_plan_board_path`: the git-clash, junction and long-path families that fail on Linux on main too.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the ninth wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,935 passed; the whole add-on suite 6,109 passed, 1 failed and 1 error, both faults of joining (the shelf's sentence test did not know the source key `shared:`; a test folder of the Low tests was removed while a test still stood in it, after light mode's fixture changed the order): fixed in the tests, the two files run again, 259 passed; platform tests 42 failed in 26 files, one more than the baseline of 41 in 25: the engine's own PTY probe, which failed the same way on `main` that hour. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform, no key. On `main` as `8b856bd3d01`, add-on 92. Not run: the real app (round 4 is owed).
