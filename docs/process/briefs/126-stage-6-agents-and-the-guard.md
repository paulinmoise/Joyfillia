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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)