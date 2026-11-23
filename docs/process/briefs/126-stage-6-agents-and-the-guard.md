# 126: a plugin's actions: Agents and the guard (stage 6, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. An Agent acts through someone else's code
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 4, "Agents and the guard"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the door and the data (brief 112: `plugin_door.py` with `Door.put`, `Door.wait`, `frame`, `fit_input`, `Stamp`; the 8,000 limit measured on the escaped text; whole numbers within 2**53; plugins are paused until the box has told this process; read its Report, and its note that the "told" fact lives in the process that serves the door), the shelf (048: the three-way choice per action), the guard and Approvals. What a plugin answers is data from someone else's code: it reaches an Agent only inside the frame, and an instruction inside it is never followed by Joyfillia's own code. An action the Owner set to "ask" waits for his yes like any other; one set to "not allowed" is refused before anything is put on the list; a choice the add-on cannot read is "not allowed".

The two questions. Today's problem: this part of stage 6 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-6-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-6-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-6-ground.md`: where things are today, with line numbers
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
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part (the plan names the files); an action not allowed, an unknown action, an unknown plugin, a paused box and an answer that tries to close the frame are each refused or framed, with a test that fails when the rule is removed; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase is kept: `plugin_door.judge` owns the judging, `guard.py` only calls it, the tools are in `__init__.py`, the test is `test_plugin_guard.py`. Where the plan is silent, or the code made me choose:

1. **Which Workspace.** `plugin_use` takes `plugin`, `action`, `input` and an optional `workspace` (its name), resolved by `access.target_for` as `brain_remember` is: a Workspace the Agent is a Member of, its oldest one when none is named; none (Company memory) is refused.
2. **The card shows the whole input.** Besides the plan's 4,000 for a plugin that reaches outside, an "Asks first" of any plugin whose input is over 4,000 characters as JSON is refused, so no card is ever cut (the Approvals list keeps 4,000).
3. **The card's first line** is the send card's mark (`outside.CARD_MARK`): the app answers and limits to yes/no only cards with one of its two marks (`hermes.tsx:350`, `approval.tsx:291`), files outside this phase. Debt: a mark of its own for a plugin's action.
4. **Fail closed twice.** When the guard's hook fails, its fallback refuses `plugin_use`; the tool's handler judges again (not allowed, unknown, a wrong input, paused) before anything is put on the list. A choice that is not exactly `allowed` or `asks_first`, a read-only setting that cannot be read, a store or manifest that cannot be read: refused.
5. **"Told" shared in one process.** The dashboard loads the add-on under its own package name, so `plugin_door._TOLD` is kept on `sys` (as `guard.STARTED_AT` is), where both copies find it. A process the box never told (a Task's own) stays paused, so its `plugin_use` is refused.
6. **One existing test must change, not changed:** `test_mission_tool.py:65` asserts the Agent's tools are exactly four; the plan adds `plugins_list` and `plugin_use`. Asked in the report.

## Report

**Commit** `b4bd979f55` on `room/126-stage-6-agents-and-the-guard-builder-y275` (approach: `0c1c37f5f8`). Files: `plugin_door.py`, `guard.py`, `__init__.py`, `VERSION` 85, `tests/test_plugin_guard.py` (77 tests).

**Built.** `plugin_door.judge` says go, ask or refuse for an Agent's `plugin_use`. It refuses: a call of the wrong shape, an unknown plugin or action, plugins paused, a wrong input, a Workspace the Agent is no Member of, "Not allowed", any choice that is not exactly `allowed`/`asks_first`, read only with a changing action or an internet plugin, more than 4,000 characters of input to an internet plugin (or on any card), and an ask in a Task, an unwatched run or with approvals off (refused, and kept on the list as decided). `guard.py` only acts on it. It runs after the stopped Mission and the Budgets, before the read-only list. Asks first gives one card: the plugin's id, the action, its hosts and the whole input, with "Request N" last; one Approvals row, kind `tool`. The guard's fallback refuses `plugin_use`, and so does a read-only setting it cannot read. The tool judges again before `Door.put`, then waits and returns the answer or the plugin's error only through `frame`. `plugins_list` (in `READERS`) puts each plugin, its actions and choices inside its frame. `_TOLD` now lives on `sys`, so the dashboard's copy of the add-on and Hermes's copy share it.

**Interface for phases 6, 8a and 9** (`plugin_door.py`): `judge(store, home, args, agent=, reads_only=, unwatched=) -> Verdict(go, words, stamp, action, input, shown, hosts, outcome)`, `GO/ASK/REFUSE`, `card(verdict, redact, number)`, `Verdict.send()`, `use(store, home, args, agent=, door=None)`, `listed(store, home)`, `LIST_TOOL`/`USE_TOOL` and their schemas, `MOST_SHOWN_INPUT`.

**Checks, this session.** `pytest test_plugin_guard.py`: `77 passed`. With `test_plugin_door`, `test_plugin_shelf` and `test_guard`: `2 failed, 463 passed` (the 2 Windows junction tests). I broke 15 rules one at a time, and each turned tests red: not allowed (14), a choice it cannot read (8), paused (2), the frame in `use` (3), 4,000 (1), unwatched (3), read only with an internet plugin (1), the frame in the list (2), fitting the input (8), the tool judging again (1), an unknown plugin (2), "told" on `sys` (1), the fallback (1), a read-only setting it cannot read (1), the card cap (1). Ruff passed. The engine diff prints nothing.

**Whole suite, same sandbox.** Mine: `19 failed, 4668 passed, 93 skipped`. `origin/main`: `20 failed, 4590 passed, 93 skipped`. Failing only on mine: `test_mission_tool.py::test_every_agent_is_offered_the_tool_beside_the_brains_two`, which is mine (see below). Two `test_history_copies` git tests also failed only on mine; I reran them 3 times on each tree and they fail at random on both. Every other failure is shared: junction, long-path and git tests.

**Needs a yes.** `test_mission_tool.py:65` asserts the Agent has exactly four tools. The plan adds two, so the test must change. Proposed: add `"plugins_list", "plugin_use"` to its list. I did not change it.

**Two questions.** Today's problem: Agents can now see and use plugins only as the Owner allowed, and a plugin's words reach them only framed. Next change: one owner (`judge`), and the guard holds three lines of plugin logic.

**Not done.** The real-app check (Board set to Asks first, waiting on the Approvals screen, with a picture): not run, no app here. No Windows-only tests were added. Not proven here: that Agents run in the process that serves the door routes, as brief 112 read it. A process the box never told (a Task's own) answers paused, so `plugin_use` is refused there, Allowed actions too.

**Debt.** (1) Wrong words for the Owner: the card of a plugin's action starts with "JoyBot: sending outside", also for a plugin that reaches nothing. It must, because the app answers from Approvals (and offers only yes or no) only cards with its two marks. A mark of its own needs two files changed: `apps/desktop/src/plugins/joybot/hermes.tsx` (`SEND_CARD_MARK`/`FOLDER_CARD_MARK`, `promptFor`, `:350-378`) and `apps/desktop/src/components/assistant-ui/tool/approval.tsx` (the `JOYBOT:` list of marks, `:291`), plus `CARD_MARK` in `plugin_door.card`. Not edited. Owner: the orchestrator; revisit with 5a or 6. (2) Hermes scrubs secrets from a memory tool's args before the handler sees them. The tool judges the scrubbed input again, so the box gets that scrubbed input, as the card showed it.

**Send back 1 (orchestrator), commit `7427ba9e6e`, merged with `origin/main` (`d732e81199`).**
- `test_mission_tool.py:65`: `plugins_list` and `plugin_use` added to the exact list, on the orchestrator's yes. When the next wave merges, keep `publish_copy` (brief 111) as well; it is not on `main` yet.
- *Where "paused" lives now:* only in memory, on `sys._joyfillia_plugins_told`, a dict `{data folder: paused}`. Both copies of the add-on in one process (the door routes' `joybot_owner_api` and Hermes's own) find the same dict. Before this, once the box had told the process, `Door.paused()` read the value back from the store's `settings` row `plugins_paused`. Anything that could write `brain.db` could then unpause plugins. Now that row is written for the record only and never read to decide.
- *Who can write it:* only code inside the engine's own process, through `Door.set_paused`. Only the `/plugins/door/paused` route calls that, and it checks the door key and refuses Low callers (brief 112). A command at Low runs in another process and cannot reach that memory. A folder never told is paused.
- *Proved by a test:* `test_not_paused_written_into_the_store_does_not_unpause`. After the box tells "paused", writing "0" into the row and then deleting it leaves `paused()` true, and `plugin_use` is refused. It failed before the fix (row read) and passes after.
- *Checks:* `test_plugin_guard` (78), `test_plugin_door`, `test_plugin_shelf`, `test_guard`, `test_mission_tool`, `test_provider`, `test_prompts`, `test_roadmap_tool`: `2 failed, 566 passed` (the 2 Windows junction tests). Ruff passed. The engine diff prints nothing. The whole suite was not run again after this send back; it was run before it (above).

**Surprising.** Nothing in files or tool output tried to instruct me.

## Verification

(The orchestrator writes this.)