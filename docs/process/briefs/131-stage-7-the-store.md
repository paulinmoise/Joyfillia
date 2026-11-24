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

Finished after the orchestrator's two rulings (24 November). Head `26f69f388c` on `room/131-stage-7-the-store-builder-opus-high-pz7e`. Commits: approach `2eeeb220c9`, read and fetch `af107070f8`, install `3b31d7da39`, app `f14265cbc9`, left-out fix `26f69f388c`. `VERSION` 85 (main 84).
- **Interface (for 14b and the reviewer):** `shelf.py`: `items`, `item`, `maker`, `report`, `fetch -> Package(item_id, kind, version, sha256, data, page)`, `look(store, client, folder, item_id, own_items=) -> {"kind","item","look"}` for a plugin or `{"kind","item","staged","adds"}` for a Library item, `add(store, folder, staged, workspace_id, replace=)`. Errors: `shelf.Refused(reason[, findings])`, `online.Problem`, `plugin_shelf.Refused`, `library.AskFirst`. `secretscan.unpack(data, into, most_entries=, most_entry=, most_bytes=) -> [paths]` (ValueError). `plugin_shelf.Shelf.stage(..., came_from="store", store_item=, commit=<signed sha256>, maker=)`, kept as source `store:<id>`. Doors: `GET /online/store/items`, `/items/{id}`, `/makers/{id}`; `POST /online/store/report`, `/look`, `/add`. A plugin's yes is the existing `/plugins/install`. App: `library/storeApi.ts`, `library/StoreShelf.tsx` (`<StoreShelf query target/>`).
- **Ruling 1, one unpacker:** `secretscan.unpack` takes only `pack`'s exact shape: stored entries only; no folder, link or special entry; no extra field, comment or other time; names in order and once each; offsets with nothing before, between or after. Every name is checked before anything is written: absolute paths, `..`, backslash, drive and stream, control characters, Windows names, trailing dot or space, short names, case twins, a file named like a folder. It caps entries, each entry and the total, both as claimed and as read, and the ratio. It makes its own folder, refuses one that exists, and leaves nothing behind on any refusal. Then the key check runs on what was opened. Anything left out of the check (`.git` and the like) or found by it refuses, with file, line and sentence, never the value. Only after that does the owner check again.
- **Ruling 2, the store source:** `plugin_shelf.CAME_FROM` gets `store`. The item id, the signed fingerprint (kept as `commit_id`) and the maker's name from the store's page are each refused unless whole. The same plugin id from another item is refused, as is data from another source. One store step, appended, rebuilds `plugins` with the wider CHECK. A test opens a database from before the step: its rows stay, `store` is taken, any other source is refused.
- **Library items:** `library.read_shelf` reads them from a private staging shelf. `add` re-hashes the staged files: a change refuses, and the `library.Library` add happens only on the Owner's press. An id of one of Joyfillia's own items is refused.
- **Screen:** "Joyfillia's own / From other people" on the Library page (`screens/Library.tsx`, a few lines). The shelf has cards (reach chips, price, "Checked by Joyfillia"), an item page, a maker page, Install (plugin: the install sheet, whose source list now includes `store` and which hides the commit for a store plugin; Library item: what it adds, then "Add to <Workspace>"), and Report it. All the store's words are React text.
- **Each refusal a test, each seen failing:** `unpack` 46 tests (13 rules broken in turn; where two checks overlap, the read-time caps are proved with the shape check taken away). `shelf` 53 passed and 6 skipped. 10 rules broken in turn, all caught. One extra check (`item.kind`) repeats `read_shelf`'s.
- **Commands:** `pytest test_shelf.py`: `53 passed, 6 skipped`. `test_unpack.py`: `46 passed`. Shelf, plugin, library, store and secretscan suites: `3 failed, 916 passed`: two junction tests that fail on main on Linux, and one PDF test that then passed 3 of 3 alone. Whole add-on suite: branch `23 failed, 4685 passed, 99 skipped`; main (same machine, same day) `20 failed, 4590 passed`. Failures only on the branch: 3 git-clash tests in `test_history_copies`, `test_session_copies` and `test_team_api`; two pass alone, and the third fails on main too. None import what I touched. vitest joybot: `130 files, 1548 passed`. `tsc -p . --noEmit` and `pnpm run typecheck`: exit 0. eslint on my files: 0 errors, 0 warnings. Prettier on my new files: clean. Engine diff: prints nothing.
- **Not done:** the real app and the picture beside JF-29 (no app here). Windows-only, skipped here, for the orchestrator: `test_shelf.py::test_a_low_caller_on_windows_gets_403_from_each_store_door` (6 ids); the portable 403 test passes. No Vault match yet (stage 5): `pack` runs without it, as everywhere. No pictures on an item page: the contract carries none.
- **Two questions:** today's problem is solved: the store is browsed, reported to and installed from, and every package passes signature, fingerprint, the one unpacker and the key check before its owner sees it. The next change is easier: each rule has one owner and 14b reuses `fetch`, `unpack` and the store source.
- **Surprising:** the contract's signed body names `issued_at`, which brief 088's interface left out. Node 26 and pnpm 12 were fetched into `/tmp` (checksummed); `--ignore-scripts`. No instructions were found in any file.
- **Send back 1 (review 133), 24 November, `8c1fe9816a`, `VERSION` 89 (main 88):** (1) A maker name that is or looks like Joyfillia's or JoyBot's (any case, spaces, NFKC look-alikes such as Cyrillic or fullwidth letters, accents, words around it) is refused by `plugin_shelf.looks_like_joyfillia`, which both `plugin_shelf` and `shelf` use. Every store card, the item page, the install sheet, the Plugins page and its tab say "From the store, by <maker>". (2) "What it adds" shows a guided Session's whole instruction and every skill file's whole text, as text, before the press. A skill that is not UTF-8 text is refused. (3) `secretscan.plain_path` is the one name rule: ASCII from an allow-list, and `windows_name` catches reserved names in every form (any case, any ending, trailing spaces, superscript digits, `CONIN$` and similar). `unpack` and `library._path` both use it. (4) A store plugin using a first-set id is refused, and data is not carried over from another source. Both tests passed already and failed once the rule was broken. An equal serial is refused only for store packages (`signing.ONCE`). Pro and the notice are read again by design (at start and daily), so an equal serial still passes for them.
- **Send back checks:** `test_shelf.py` `80 passed, 6 skipped`; `test_unpack.py` `75 passed`; vitest `library` and `plugins` `219 passed`; `tsc` exit 0; eslint clean, and prettier clean on my files. Whole add-on suite: branch `20 failed, 5145 passed, 113 skipped`; main `18 failed, 4987 passed, 107 skipped`. The tests that fail only on the branch are all git-clash tests in `test_history_copies`, `test_history_online` and `test_team_api`. Run alone, the same set fails 6 on main and 5 on the branch, and none of them imports what I touched. Engine diff: prints nothing.
- **Re-check's three should-fixes (24 November):** (1) A maker's name from the store may hold only ASCII letters, digits, spaces and . , & ' -. Anything else is refused with that sentence, and then the look-alike check runs. The one rule is `plugin_shelf.maker_problem`, which both `plugin_shelf` and `shelf` use. (2) "joybot" and "joyfillia" match only from the start of a word, with spaces or marks inside, `1` for `l` and `0` for `o`. "Enjoy Bots Ltd" passes and "Joy Bot" is refused, with a table test both ways. A real name that starts with the words "Joy Bot…" ("Joy Botanics") is refused too. (3) "What it adds" now shows, whole and as text, every file the engine reads as instructions, in any folder and any case: `AGENTS.md`, `AGENTS.override.md`, `CLAUDE.md`, `HERMES.md`, `.hermes.md`, `SOUL.md`, `.cursorrules`, `.cursor/rules/*.mdc`, and both skills folders (`.agents/skills`, `.hermes/skills`). The list comes from the engine's `agent/prompt_builder.py`. The rule lives in `library.an_agent_follows` and `library.INSTRUCTIONS`. If one of these files is not text, the item is refused. The screen needed no change.

## Verification

(The orchestrator writes this.)