# 146: The rules for apps (stage 5, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard: what an Agent may do with a connected app
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** the branch `room/129-the-hidden-save-on-windows-builder-o-5thy` (it holds phase 3's seam, not yet on `main`: brief 129 is under review; merge it again before you report and say its head)
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 4. The rules for apps** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 3's seam (the guard's kinds for spending, deleting and installing, in `actions.py` and `guard.py`) is on your base branch; build on it as the plan says, and do not change its insides.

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
- This brief's file is on `main`, not on your base branch: take it from `origin/main` (`git checkout origin/main -- docs/process/briefs/146-stage-5-the-rules-for-apps.md`) and write your Approach and Report in it.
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
- `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part, each refusing line a test that fails when the rule is removed; show the last lines.
- The whole add-on suite compared with your base branch's in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner module, files and check are kept. Where the plan is silent, or must be read one way:

1. **The levels.** "Read only": reading calls only. "Read and write": reading and changing calls; a changing call that spends is refused. "Everything": spending too, always on the spending card. A reading call that spends (a declared price, or a pay word) asks on the spending card at every level. The plan names the three levels but not what parts the second from the third; this is the reading that keeps "paying always asks" and gives "Everything" a meaning.
2. **Two calls into `apps.py`, one judgment.** `outside.classify` asks `apps.sends(tool, args)` for every `mcp__` and `connectors__` call: for an app Joyfillia added, the send card when the app's rules hold the call (switch on and "asks" kept, or nobody watching, or anything unreadable), else None; for any other connector, today's rule (every call not reading asks, the mail card as today). The guard's rule check `apps.check` refuses (`manage_connections`, `manage_catalog`, an Agent not allowed, a paused conversation, the level, an action off or not on the saved list, an address that now resolves privately, the store unreadable) and raises phase 3's spending card; it writes the record. Both read the same rules through one function. `apps.sends` reads the store and who watches through the guard's own `_books` and `_nobody_watching` (imported at call time), so it reads the same data folder and the same "nobody watching" as the guard, and the guard's fallback (`_tool_fallback`, which calls `classify` when `before_tool` failed) still holds a change in an app.
3. **What a call is.** Its app: the engine's own record of which server registered the tool name (`tools.mcp_tool._mcp_tool_server_names`), else the prefix `mcp__joybot_<kind>_<n>__` (entry names never hold `__`). Its original name and read-only mark: the server's tools in the engine's registry (`_tool_read_only_hints`), the one original whose engine name (`mcp_prefixed_tool_name`) is the called name; none or two found: unknown, so it changes and is off. A declared price: the engine's cost policy for that tool.
4. **The saved list.** The Owner's save (the door) carries each action's original name, the server's read-only mark as shown, on/off and "asks". A call whose original is not on the list, or whose mark differs from the saved one, is off ("starts off").
5. **Entry names** are `joybot_<kind>_<id>`, the id from an `AUTOINCREMENT` column, so a removed app's name (and the engine's sign-in files kept under it) is never given to a new app.
6. **The record** keeps app, tool, Agent, conversation, call id, time and the outcome the guard reached before the call (`allowed`, `asked`, `refused`); what the Owner answered is the request's, joined by call id. No argument value. The newest 10 000 rows per app are kept.
7. **Doors** (`dashboard/apps_api.py`): list, add (the address checked here), save, remove, pause in a conversation, what was done. Behind the plugin router's `_from_the_app`.

Not mine: the connector written into the engine's settings (10b), the result hook that calls `wrap` (phase 8), the known-issues line on redirects (the orchestrator). Also not closed: a name that resolves well at the guard's check and privately a moment later at the engine's connect (the same remainder as the redirect).

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)