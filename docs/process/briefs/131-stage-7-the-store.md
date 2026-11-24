# 131: the store, on the app's side (stage 7, phase 14a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Packages made by strangers, fetched and installed
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 14, "The store and sync, on the app's side", part 14a only, "the store"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: `online.py` (the one client), `signing.py` (`verify`, `commit`, `check(accept=)`; brief 088's Report says the store needs a serial order for its keys: read it), the key check (`secretscan.py`), the Library's shelf and screen (`library.py`, 095), the shelf of plugins and its staged token (048), the install sheet (122: `plugins/InstallSheet.tsx`, shown from a staged token). A package from the store is someone else's: the signature and the fingerprint are checked before anything is opened; it is unpacked only by the code that already unpacks for the Library or the plugin shelf (path tricks are theirs to refuse: do not write a second unpacker); a plugin then goes through stage 6's question, never around it; every word from the store is shown as text. Report it sends an id and a reason, nothing else. The drawing is `design/screens/JF-29-store.png`.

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
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check" for 14a, its test part: `pytest joybot-engine/tests/test_shelf.py` and the plugin's tests; an unsigned package, a changed one, one signed by a key that is not the store's, and one whose fingerprint differs are each refused before anything is unpacked; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Built as the plan says where it can be: `shelf.py` owns fetching and the checks before anything is opened; `signing.py` the signature; `library.py` adding an item; stage 6's shelf installing a plugin. Doors in one block of `plugin_api.py` under `/online/store`; `VERSION` one above main. Two places where the brief's premises do not hold on `main` (read 24 November):

1. **No code unpacks a package for the Library or the plugin shelf.** Both take a folder on disk: `library.read_shelf(<kind>/<id>/item.json + files/)` and `plugin_shelf.Shelf.stage(folder)`. The only reader of a pack is `secretscan.unpacked()` (in memory, no limits, no name rules). Proposed: `shelf.py` reads the zip only in the exact shape `secretscan.pack` writes (stored members, no folders, sizes and counts capped, each name passing the owner's own name rule: `plugin_shelf.is_plain_name` / `refuse_case_twins` for a plugin, `library`'s path rule for an item), writes it into a new private folder under the add-on's folder with `open(..., "xb")`, and hands that folder to the owner, which walks and checks it again. Anything else in the zip refuses the whole package. Only after signature and fingerprint pass.
2. **Stage 6's shelf cannot take a plugin from the store.** `plugin_shelf.CAME_FROM` is `first_set`, `workspace`, `link`; the `plugins` table has `CHECK (came_from IN ('first_set','workspace','link'))` (`store.py:523`); `link` needs an https git address, which the stand-in (http on 127.0.0.1) cannot give, and would show a host as the maker instead of the store's maker. Installing a store plugin through stage 6's question needs a fourth source `store` in `plugin_shelf.py` (source `store:<item id>`, maker the store's maker name) and a store step that rebuilds the `plugins` table's CHECK. Both are stage 6's files, outside this brief: **this needs the orchestrator's yes.** Until then I build everything else and stop.

Built now, test-first: list, item page, maker page (every field read failing closed, text stripped of control and direction characters and cut; an unreadable card left out, an unreadable page refused); Report it (an id and a reason, nothing else, searched in the request); fetching a package: base64 and size read, then `signing.check(store, STORE, signed, accept=...)` where `accept` holds the body's `item_id`, `kind` and `sha256` equal to the item asked for and to the SHA-256 of the bytes received, under one lock so packages are checked one at a time in the order served (brief 088). Each refusal (unsigned, changed, another key, another fingerprint) is tested to happen before any file is written.

## Report

**Stopped part-way, as the brief says: installing needs a yes on two departures (Approach, commit `docs(131): approach`).** Code commit `af107070f8`, branch `room/131-stage-7-the-store-builder-opus-high-pz7e`.
- **Built:** `shelf.py` (new): list, item page, maker page, Report it, and `fetch()` of a package. Doors in one block, `GET /online/store/items`, `/items/{id}`, `/makers/{id}`, `POST /online/store/report`. `VERSION` 85. No store step: nothing new is kept (the serial is `signing.py`'s existing table).
- **Interface for 14b and the install step:** `items(client, q=, kind=) -> {items, left_out}`, `item(client, id)`, `maker(client, id)`, `report(client, id, reason)`, `fetch(store, client, id) -> Package(item_id, kind, version, sha256, data)`. Errors: `shelf.Refused(reason)` (a `ValueError`, its sentence for the Owner) or `online.Problem`. A card is `id, maker_id, kind, name, line, reaches, price{kind[, url, host]}, checked`. The header of `shelf.py` says it in full.
- **Rules held, each a test, each broken in turn (6 of 6 caught):** `fetch` checks under one lock from asking to remembering, so packages are checked in the order served (088's limit). `signing.check(..., accept=)` passes only when the signed body is exactly `issued_at, item_id, kind, sha256, version`, names the item and kind asked for, and its `sha256` equals both the SHA-256 of the bytes received and the item page's. Refused before any zip is opened or any file is made (a test fails if either happens): unsigned (missing, empty, null), changed bytes (even with a page changed to match), a stranger's key under the store's id, an unknown key id, the Pro key, `purpose` pro, a different fingerprint, another item or kind, an extra field, an older serial, unreadable base64, too large, a store that cannot be written. A refused package does not raise the serial. Every word is read failing closed against the contract: an unreadable card is left out and counted, and an unreadable page is refused. Control and format characters (direction marks, zero-width) are taken out. `<b>` stays text. A maker's price address must be https, a plain host name, with no user or port. Report it sends `{item_id, reason}` with no token; this is checked on the wire, through the add-on and through the doors.
- `pytest test_shelf.py`: `27 passed in 2.70s`. With `test_signing`, `test_online` and `test_api`: `361 passed in 36.02s`. ruff on `shelf.py` and `test_shelf.py`: `All checks passed!`; `plugin_api.py` passed before and after.
- **Whole add-on suite (Linux, same machine):** branch `21 failed, 4616 passed, 93 skipped`; `origin/main` `20 failed, 4590 passed, 93 skipped`. Failures only on the branch: 2 in `test_history_copies`, 1 in `test_session_copies`, 1 in `test_team_api`. Run again on their own, two pass. The other two fail on `main`'s worktree too (`1 failed, 1 passed`, twice). These are the git-clash tests 078 and 088 called flaky, and none of them imports what I touched. None of the failures are mine.
- `git diff --stat v0.23.1 -- agent gateway ... ":(top,glob)*.py"`: prints nothing.
- **Needs the orchestrator (Approach 1 and 2):** (1) no existing code unpacks a package for the Library or the plugin shelf: both take a folder. I propose a strict reader in `shelf.py`: only `secretscan.pack`'s shape, with the owner's name rules, written with `xb` into a private folder, then the owner checks that folder again. (2) Stage 6's shelf takes no `store` source, and its table's CHECK refuses one (`store.py:523`). A store plugin cannot go through stage 6's question without a fourth source in `plugin_shelf.py` and a store step that rebuilds that CHECK. Both files are outside this brief.
- **Not done:** the install of plugins and Library items (waits on the above); the plugin's `library/` "From other people" shelf and its vitest (not started, so it is built once with Install: browsing alone is half the screen); the real-app picture beside JF-29; the security review. No test needs Windows.
- **Two questions:** today's problem is solved in part: the store can be read, reported to, and a package fetched and trusted. The next change is easier: one module owns the store's words and the trust in a package, and its interface is written in its header. Installing then only adds "unpack, hand to the owner".
- **Surprising:** the stand-in signs `issued_at` into every body. The contract says so too, but brief 088's interface left it out. No instructions were found in any file.

## Verification

(The orchestrator writes this.)