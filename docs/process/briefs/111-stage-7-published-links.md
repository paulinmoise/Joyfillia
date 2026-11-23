# 111: published links (stage 7, phase 10)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Files leave the computer for a public address
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 10, "Published links"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: `online.py` (`Client.links_publish` and the other link calls; a release talks only to its https service; here everything is proved against the stand-in), `secretscan.py` (`pack(...) -> Packed(findings, data, files, size, left_out)`: publish sends exactly `Packed.data`, shows `left_out` and every finding in plain words, lets the Owner wave through only what is in `WAIVABLE`, one at a time, never a Vault value), the Inbox and Approvals for "an Agent's publish is a send and waits for the Owner". Sign in (phase 9) is being merged: use `online.Account.call(work)` by its interface as written in brief 098's Report (on the branch `origin/room/098-stage-7-sign-in-and-your-account-bui-yecz`); if it is not on `main` when you start, build against that interface and say so. The drawings are `design/screens/JF-28-share-to-the-web.png` and `JF-28-share-to-the-web-b.png` (the key check's finding).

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
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part: `pytest joybot-engine/tests/test_publish.py joybot-engine/tests/test_outside.py` and the plugin's `share/` tests; a file changed between the check and the send is not what is sent; an Agent's publish makes an Approval and sends nothing before the yes; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner modules `publish.py` and `outside.py`, its files and its check. Where it is silent:

1. **Sign in is not on `main`.** `publish.py` takes the account by brief 098's interface, `account.call(work)` with `work(client, token)`; the doors build `online.Account(online.Client(), online.account_vault(), store)` when `online` has it, and until 098 is merged answer "You are signed out. Sign in again." (fails closed). The tests use a small stand-in of that interface, signed in at the stand-in with a code read from its outbox.
2. **What is checked is what is sent.** `publish.check(folder, chosen, waived)` has `secretscan.pack` pack and check, and holds the `Packed` in the add-on's memory under a random id for 10 minutes (4 at most, the oldest dropped). `publish(id, title)` and `update(link, id)` send exactly that pack's bytes, unpacked from `Packed.data` into the contract's `files`. Nothing is read from the folder at the send. A pack with findings has no data and cannot be sent. Waiving: the Owner names one finding id per press; the dialog checks again with the ids pressed so far; ids not in `WAIVABLE` are never let through (secretscan's rule). A name the contract's `files` cannot carry stops the publish before anything is sent, named in plain words.
3. **Which link is this folder's** (for Update): kept in the store's `settings` (`publish.link:<id>` = Workspace and chosen paths), so no `_SCHEMA` step.
4. **Free's fourth link:** `free_limit` from the service is shown in `publish.py`'s own words, the same as the stand-in's ("On Free you have 3 published links. Take one down, or get Pro.").
5. **An Agent's publish.** `publish.py` gives the Agent's tool (`PUBLISH_TOOL`, `publish_copy`, files of a Workspace the Agent is a Member of) and its handler; `outside.classify` reads `publish_copy` as a send (kind `publish`), so the guard asks the Owner on the Approvals screen and nothing is sent before the yes. At the yes the handler packs and checks then: an Agent can never waive a finding; any finding refuses with the findings in plain words and sends nothing. The card names the Workspace, the files and the title; the files' count and the key check are read at the send, on the bytes sent, not at the card (a check at the card would be old by the yes). **Not built here:** listing the tool in `BrainProvider.get_tool_schemas` and its dispatch, two lines in `__init__.py`, which the plan's files do not name. Left for the orchestrator to place.
6. **Doors** under `/online/links` in `plugin_api.py`, one block marked phase 10; `VERSION` one above main's.
7. **The dialog** `share/ShareDialog.tsx` (the Publish tab and the key check's state, JF-28 and JF-28-b) if pnpm and vitest run here in time; the live tab is phase 11's.

## Report

- **Built** (approach `16a19dc54c`; add-on `3d34c4dbba`, fix `133692aeca`; plugin `e04457cb27`): `publish.py` (owner, new); `outside.py` reads `publish_copy` as a send (kind `publish`, "Publish a copy to a link anyone can open: <title>"); five doors under `/online/links` in `plugin_api.py`, one block marked phase 10; `VERSION` 78 (main 77); `test_publish.py` (41), 6 cases appended to `test_outside.py`; plugin `share/ShareDialog.tsx`, `share/api.ts`, `i18n/en/share.ts` (imported directly, as 098 did) and 18 vitest cases. No existing test changed, no dependency, no `_SCHEMA` step.
- **Sign in is not on `main`.** Built against 098's interface, `account.call(work)`; `publish.account_for(store)` builds `online.Account(online.Client(), online.account_vault(), store)` once it exists, and until then refuses with "You are signed out. Sign in again." The tests use a stand-in of that interface, signed in at the stand-in from its outbox.
- **The interface for phase 11 and later:** `publish.check(folder, chosen, *, waived, vault_match, workspace_id) -> Checked(id, findings, files, size, left_out, names, problem, chosen, workspace_id)`; `shown(checked)` for screens; `publish(account, check_id, title, *, store)`, `update(account, link_id, check_id, *, title)`, `take_down(account, link_id, *, store)`, `links(account, *, store) -> {links, live, published_limit}`; `kept_link`, `links_of`; `PUBLISH_TOOL` and `use_tool(store, agent, args, *, account)`. A refusal is `online.Problem` with `publish.py`'s sentence (`check_again`, `findings`, `names`, `empty`, `too_many`, `title`, `free_limit`). Doors: `POST /online/links/check`, `POST /online/links/publish`, `PUT` and `DELETE /online/links/{link_id}`, `GET /online/links`; 422 with the sentence. The dialog's live tab is a stub with "Not available yet." for phase 11.
- **Check, each line a test, against the stand-in:** the stand-in holds exactly the chosen files byte for byte, and the request's files are the pack's own bytes; a planted key blocks the publish, and no request, refusal or stand-in row holds it; a file changed after the check (even to a key) is not what is sent; a fourth link on Free is refused with "On Free you have 3 published links. Take one down, or get Pro."; take down removes it; an Agent's publish makes a waiting Approval (kind `publish`), sends nothing and makes no account call before the yes, and publishes at the yes. Also: a Vault value is never let through; the Owner lets findings through one at a time; an Agent cannot (no `waived`), is refused in a Task, publishes only from a Workspace it is a Member of, names nothing out of its folder, updates only its Workspace's link; a refusal names file, line and kind in plain words, never the value; a held pack is sent once, kept if the send fails, and two presses send it once.
- `pytest joybot-engine/tests/test_publish.py joybot-engine/tests/test_outside.py`: `148 passed in 7.38s`. The six plan lines with `-rA`: `6 passed, 35 deselected`. vitest `src/plugins/joybot/share`: `Test Files 2 passed (2)`, `Tests 18 passed (18)`. Whole joybot vitest project: `Test Files 108 passed (108)`, `Tests 1367 passed (1367)`. `pnpm run typecheck` exit 0 (heap 5500 MB); `pnpm run lint` exit 0, 0 errors, none in my files; ruff and the commit hooks pass.
- **Whole add-on suite:** mine `16 failed, 4021 passed, 76 skipped`; `origin/main` in a worktree here `18 failed, 3972 passed, 76 skipped`. All failures are in `test_folder_history`, `test_history_copies`, `test_history_online`, `test_plan_board_path`, `test_plugin_shelf`, `test_team_api`, `test_team_hold` (git, junctions, `cmd`). The three names in my run that are not in main's run (`test_a_clash_where_one_side_removed_the_file_says_so`, `…kept_from_the_folder[prices.md]`, `test_only_a_workers_own_copy_still_there_is_kept_into`) each failed on `origin/main` in repeat runs. None are mine.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"`: prints nothing.
- **Two questions:** today's problem is solved in the add-on and the dialog: check, publish, update, take down and the key check's state work end to end against the stand-in. The next change is easier: the rule "what is checked is what is sent" lives once in `publish.py`; phase 11 adds its tab and `live.py` beside the same doors, 14b can reuse `check`'s pattern.
- **Debt:** (1) Packs are held in the add-on process's memory, so a restart means checking again (owner `publish.py`). (2) No Vault on `main`: the doors pass no `vault_match`; when stage 5 lands, `check` must be given the Vault's match call (owner `publish.py`, with stage 5's brief). (3) Until stage 5, 098's `MemoryVault` is per process, so an Agent's publish in another process than the doors finds no sign-in and is refused (098's debt).
- **Surprising:** the plan's "the service's sentence" for Free's fourth link meets phase 2's rule that `online.py` shows its own words; `publish.py` words it, with the stand-in's sentence. The skills `tdd`, `security-and-hardening` and `frontend-ui-engineering` were not in this session's list; I worked test-first without them. The system's Node 24 is refused by the lockfile (`node >=26`); the pinned Node 26 under the tools folder works, and `pnpm install` then took 15 s.
- **Not done:** (1) **The Agent's tool is not listed:** `PUBLISH_TOOL` in `BrainProvider.get_tool_schemas` and `publish_copy` → `publish.use_tool(self._opened(), self._agent, args)` in `handle_tool_call` are two lines in `__init__.py`, outside the plan's files. Until then an Agent cannot call it; the guard and the handler are tested. (2) **Opening the dialog:** "Share" on the preview's bar and a file's menu are not this phase's files; `ShareDialog` takes `workspaceId`, `chosen`, `title`, `subtitle`, `onClose`, `onOpenFile`. (3) **Real app:** not run (no app or Windows here): a page published to the stand-in opened in a browser, and a picture beside JF-28 and JF-28-b. (4) No Windows-only test was needed; `test_a_link_out_of_the_folder_is_refused` skips where the computer refuses to make a link.
- **The orchestrator's yes: the tool listed** (commit `5e2124c4d3`). `__init__.py`: `publish.PUBLISH_TOOL` in `get_tool_schemas`, and `publish_copy` sent to `publish.use_tool` through `_publish` (no store: refused in words). It runs inside `handle_tool_call`'s own catch, so nothing raises into a session (tested with `use_tool` made to raise). Tests first, seen failing: the tool is offered once; a call makes a waiting Approval (kind `publish`, its call id), sends nothing and makes no account call, then publishes at the yes; five unreadable calls are refused in words. `test_publish.py`: `50 passed`. Whole suite: `19 failed, 4027 passed, 76 skipped`. **One is mine and waits for a yes:** `test_mission_tool.py::test_every_agent_is_offered_the_tool_beside_the_brains_two` pins the exact list of tools (`brain_remember, brain_search, mission_plan, roadmap`), so any new tool breaks it; the change asked for is to append `"publish_copy"` to that list. I have not changed it. The other 18 are in the git, junction and `cmd` files; the names new against main's run (`test_the_copy_doors_make_list_merge_and_throw_away`, `test_finding_5_the_folders_own_attributes_file_does_not_settle_a_clash`, `test_get_the_latest_that_only_moves_forward_makes_no_save`) each failed on `origin/main` in repeat runs.
- **The orchestrator's yes to the list** (commit `9fd56b475f`): `"publish_copy"` appended to the exact list in `test_mission_tool.py::test_every_agent_is_offered_the_tool_beside_the_brains_two`; nothing else in it changed. That file with `test_publish`, `test_provider`, `test_roadmap_tool`, `test_outside`: `215 passed`. Whole suite: `16 failed, 4030 passed, 76 skipped`, every failure in `test_folder_history`, `test_history_copies`, `test_history_online`, `test_plan_board_path`, `test_plugin_shelf`, `test_team_api`, `test_team_hold` (git, junctions, `cmd`), as on main; none mine.
- **Merged `origin/main` `f11793273e`** (merge `c133423bdc`, then `7c6bd0cc39`): conflicts in `VERSION` (now 83), `__init__.py` (imports: both `online` and `publish`, and `CHIEF_OF_STAFF`), `plugin_api.py` (main's 3c, 9 and 13 blocks kept whole; the phase 10 block after them). Main's removal of `licence/getPro.ts` kept. No two paths differ only by case. Sign in is now on main: `publish.account_for` gives the real `online.Account`, and a new test signs in through it at the stand-in and publishes (signed out first: refused, nothing sent). Checks: `test_publish.py` `51 passed`; with `test_outside`, `test_mission_tool`, `test_online_account`, `test_api`: `386 passed, 7 skipped`; joybot vitest `123 passed (123)`, `1481 passed (1481)`; typecheck exit 0; eslint on `share/` exit 0; engine diff prints nothing. Whole suite: mine `19 failed, 4395 passed, 91 skipped`; `origin/main` here `17 failed, 4340 passed, 91 skipped`; all in the git, junction and `cmd` files, and each name only in my run was seen failing on main earlier in this session.

## Verification

(The orchestrator writes this.)