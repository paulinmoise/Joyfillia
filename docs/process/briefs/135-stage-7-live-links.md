# 135: live links (stage 7, phase 11)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A program on this computer shown to the internet
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 11, "Live links"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: published links (brief 111: `publish.py`, the Share dialog with "Show it live" saying "Not available yet.", the rule that an Agent's card names everything or cannot be approved), `online.py` and sign in (098), Free's limits (079). A live link passes a visitor's request to one loopback address and one port and nothing else: never the engine's port, the dashboard's, the app's debug port or any port the Owner did not see named with the program listening on it; the host name, the path and the headers that go through are an allow-list; an answer's headers that could set something for another site are dropped. An Agent's request for a live link is a send: a card, the Owner's yes, the port and the program named on it.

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
- Other builders change plugin_shelf.py, plugin_api.py and store.py at the same time: add, never reorder; a new store step is appended; merge origin/main before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part: `pytest joybot-engine/tests/test_live.py` and the `share/` tests; a request for another port, for the engine's port, with a changed host, after the end time and after Stop is refused, each with a test that fails when the rule is removed; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `live.py`, its check unchanged. Where the plan is silent:

- **Files beyond the phase's list**, each where the plan's owner table or this brief already puts the rule: `outside.py` (owner of "a live link is a send": the card for the Agent's tool `show_live`), `dashboard/plugin_api.py` (one block of doors under `/online/live`, kept apart from phase 10's `/online/links`), `__init__.py` (the tool's schema and dispatch, two lines beside `publish_copy`), `VERSION` (89), plugin `share/api.ts` and `i18n` words if the dialog needs them. No store step: nothing of a live link is kept on disk (the ticket and the password live only in the process that opened the link).
- **Which port may be shown** (`live.target(port)`): 1024 to 65535; exactly one program listens on it, on a loopback or any-address socket, read with the engine's psutil; that program is not this process, an ancestor of it (the app, its debug port), the app's own (`joyfillia`, `electron`) or an engine process (`hermes`, `hermes_cli.main`, `tui_gateway` on its command line, read only to match); not 9222 or 9229 (debuggers). Anything that cannot be read refuses. Start takes the program the Owner was shown and refuses when the port's program is another now; every visitor request checks again that the same process (pid and start time) is still the only listener.
- **What goes through** (allow-lists): methods GET HEAD POST PUT PATCH DELETE OPTIONS; a path that starts with one `/`, printable ASCII, no `#`, 8 KB at most; a request that names a host (`Host`, `X-Forwarded-Host`, `Forwarded`, an absolute path) is refused; request headers from a fixed list (no `Authorization`, `Cookie` only to the program, no `Origin`/`Upgrade`); `Host` is always `localhost:<port>`. Answer headers from a fixed list; `Set-Cookie` only host-only (no `Domain`), `Location` only a path on the same program; no `Access-Control-*`, `Strict-Transport-Security`, `Clear-Site-Data`, `Link`, `Alt-Svc`.
- **Ending**: a local deadline from the hours chosen, checked before every forward and bounding each wait; Stop now sets a flag first (nothing more is forwarded, even if the service cannot be reached), then `DELETE` at the service; `410` from the service ends the relay.
- **An Agent's request** (`show_live`: port, program, hours, title): the card names port, program and hours, or says it cannot be approved and `live.py` refuses; at the yes `live.py` refuses unless the program on the port is the one the card named. Its relay runs in the Agent's own program (alive while the app is open); the Share dialog stops it at the service.
- **Order**: port rule, relay and allow-lists with the stand-in (tests first) → start/stop/end/Free → card and tool → doors → dialog's live tab.

## Report

**Built** in `4013e94ae6` (Opus 5.5, high), on the approach above. Owner module `live.py`; the card in `outside.py`; doors under `/online/live`; Share dialog's live tab; `VERSION` 89. No store step, no dependency.
**Interface for later phases:** `live.target(port) -> Target(address, port, program)`, `live.start(account, client, port=, program=, hours=, password=, title=) -> shown`, `live.stop(account, id)`, `live.running()`, `live.suggest_password()`; refusals are `online.Problem` with the add-on's sentence. The tool `show_live` (port, program, hours, title) is a send of kind `live` (`outside.live_send`, `live_shown_whole`). Doors: `GET /online/live/target?port=`, `POST /online/live/start`, `POST /online/live/{id}/stop`, `GET /online/live`. Plugin: `shareApi.liveTarget/liveStart/liveStop/liveRunning`; `ShareDialog` takes `previewPort` (the Session preview's port).
**Done when:** `pytest joybot-engine/tests/test_live.py` → `89 passed in 31.24s`. Share vitest → `Test Files 2 passed (2) / Tests 27 passed (27)`. Mutation check (each rule removed, its tests run): another port `7 failed`, engine's port `3 failed`, changed host `5 failed`, end time `1 failed`, Stop `1 failed` (with the service unreachable; with it reachable the service's own close still holds). Engine `git diff --stat v0.23.1 …` printed nothing. `tsc -p . --noEmit` clean (needs `NODE_OPTIONS=--max-old-space-size=12288` here; the default heap runs out), eslint on the changed files clean, commit hooks passed.
**Whole add-on suite, same place:** branch `19 failed, 5075 passed, 107 skipped`; `origin/main` `20 failed, 4985 passed, 107 skipped`. Only one failure comes from this branch: `test_mission_tool.py::test_every_agent_is_offered_the_tool_beside_the_brains_two`, an existing test that lists every Agent tool and now also gets `show_live`. **Needs your yes** to add `"show_live"` after `"publish_copy"` in its list (phase 10 changed the same list the same way with the orchestrator's yes, `9fd56b475f`). Not changed. The other branch-only failures (`test_history_copies` clash, `test_team_api` clash names) flip on both trees from run to run (rerun alone: main 3 to 5 failing, branch 3 to 4 failing, never the same set); I touched neither module.
**Two questions.** (1) Today's problem: live links now exist end to end against the stand-in's relay (page through the relay: start plus one visit `0.10s call`). (2) The next change: every rule is in `live.py`, behind the interface above; the card's words are in `outside.py`. The account page (D1, "Your links") can list and stop links using `running()` and the stop door alone.
**Not done:** the real app from source (no app here), the relay's load time on it, the picture. No test skips off Windows, but `test_live.py` reads sockets through psutil, so running it on Windows is still needed. The security review by another model.
**Debt (owner `live.py`, revisit at phase 16):** the relay runs in the process that opened the link. An Agent's link runs in that Agent's `hermes serve` and ends with it; the service still lists it, and Stop closes it there. A program that itself passes requests on (a dev server's proxy to another port) cannot be seen from here; the Owner sees the program's name. Only one `Set-Cookie` per answer, because the contract's headers carry one value per name. A request already passed on when Stop is pressed finishes, up to 25 s.
**Surprising:** pnpm 12 and Node 26 are needed. The plain `pnpm install` failed; `scripts/run-in-hermes-env` supplies the right versions. The commit hook needs ruff 0.15.22 on PATH. Existing test files: in `ShareDialog.test.tsx` the mock object gained the four live functions, and in `api.test.ts` the import line gained two names; no assertion changed. "Not available yet." still shows on the live tab when there is no preview, so its existing test holds as it is.

**After the orchestrator's yes:** `show_live` added to the list in `test_mission_tool.py` (`3122bd242d`).
**Send back 1 (review 138), `77de60e6c4`.** (1) A cookie's `Path` is put under the link's own prefix (the path of the address the service gave: `/<id>/` where links share a host, `/` on a host of their own), and a cookie with no `Path` gets that prefix. A path-only `Location` gets the prefix too. Tested with two links on Pro. The contract (phase 1's file) does not say this yet; phase 16 should do the same on the real service. (2) Tests at `live.handle` itself for `BODY_MAX`, `ANSWER_BODY_MAX`, the time limit, and that `Authorization` is never passed on. (3) One deadline for the whole answer, checked before every read (`read1`, the socket's timeout set to the time left). Each link's watcher cuts off any connection past its deadline once a second, and Stop cuts off every one at once. A program that drips its answer is answered `504` within about 2 s at a 1 s limit. (4) An Agent's link is shared through the store, not memory. Its record (`live.link:<id>`: link, port, program, path, end, who opened it; never the ticket or the password) is in `settings`. Stop in any process sets `live.stop:<id>`. The opening process's watcher reads that flag each second, and every request checks it before being passed on. A store that cannot be read counts as Stop. The dialog lists an Agent's link ("Opened by Frank. The password was given to Frank.") and Stop there ends it, even with the service unreachable. Also: after connecting, the process holding the program's end of the connection must be the link's own (process id and start time), or nothing is sent. The card and the dialog show the program's full path beside its name; the name is cut at 40 characters and the path at 160 in the middle. The card cannot be approved when the program named, at its path, is not the one on the port now. Start requires the path too.
**Checks:** `test_live.py` `114 passed`. Each new rule removed in turn makes its tests fail: cookie `5 failed`, location `2 failed`, BODY_MAX, ANSWER_BODY_MAX, authorization, Stop cut-off, the store's flag, the store unreadable, the program after connecting, the card's check, the name cut and the path at Start `1 failed` each, the drip deadline `1 failed`. With the drip rule removed only the drip test fails: the old socket timeout still stops a program that sends nothing. Share vitest `28 passed`; types, lint, ruff clean. The time-limit tests use the wall clock: they measure waits, not work.
**Whole add-on suite after merging origin/main (docs only, VERSION 89 kept):** `21 failed, 5098 passed, 107 skipped`. None of the failures comes from this branch: the five that did not fail on main's earlier run (history, session and team copies) flip when rerun alone (1 or 2 of 5 fail each time), and this branch does not touch their modules. Engine diff prints nothing.

## Verification

(The orchestrator writes this.)