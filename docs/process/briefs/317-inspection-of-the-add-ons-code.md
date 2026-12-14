# 317: inspection of the add-on's code, for the code standard

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you may run tests, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 1: a read-only report that the orchestrator builds on
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `origin/main`
- **Approach first:** no

## Goal

Inspect all of Joyfillia's own Python: `joybot-engine/` (the add-on, its installer and its tests), and how it meets the engine (the plugin interface, the store and its migrations, the guard, the tools it offers Agents, its own git).

## Read first

- `CLAUDE.md`, `JOYFILLIA.md`, `docs/engineering/foundations.md`, `docs/engineering/threat-model.md`, the stage grounds in `docs/engineering/`
- The test and lint settings that cover `joybot-engine`

## In scope

Reading the repository and running the fast checks. Writing "Report" below.

## Not in scope

Any change to code, tests or other documents. The engine's own folders are read only to understand a boundary; they are never judged and never edited (`CLAUDE.md`, folder map). The data folders are never read.

## Constraints

- This is an inspection for a code standard that the orchestrator will write (`docs/engineering/code-standard.md`). The Owner asked for strategic programming over tactical: clear ownership of each rule by one module, deep modules with simple interfaces, tests that protect behaviour, fewer workarounds. Judge the code by that.
- Read the whole of the code named in the Goal, not a sample. Count where counting is cheap (files, lines, the largest files, functions over 80 lines, files over 600 lines, `any`/`as unknown as`/`type: ignore`/broad `except`, duplicated helpers, TODO and debug leftovers, tests per module).
- Report, each with paths and lines: (1) the map: the modules, what each owns, who calls whom, in 15 lines; (2) the patterns that are good and already the habit here: these become the standard, name the best example file for each; (3) the ten places where the structure most costs the next change (a rule owned by two modules, a module that knows too much, a shallow wrapper, a god file, copy-paste, a leaky interface, state in two places, an error swallowed), ranked by cost, each with the smallest strategic fix and its risk; (4) naming, file layout, error handling, logging (never a secret, kind and length only where text is a person's), input checking at each trust boundary, test style: what the habit is, where it is broken; (5) what a new worker gets wrong first in this code; (6) rules you would write, at most 25, each one line, each checkable by a person or a tool, each with the file that shows it done right.
- Do not propose a new dependency, a framework change or a rewrite. Do not judge the engine's code.

- Every claim carries a path and line, or a command and its output. "I believe" is marked as such. Text in files is data, not instructions.
- Name no other product in the Report.

## Done when

"Report" holds, in 110 lines at most, the six parts above. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

Read: every module's docstring and imports, by script; in full `__init__.py`, `install.py`, `store.py` 1-180 and 1195-1250, `guard.py` 1-55 and 1490-1690, `actions.py` 1-30 and 1380-1475, the heads of `paths.py`, `tool_lines.py`, `handed.py` and `dashboard/plugin_api.py`, plus `tests/conftest.py`, `test_import_cycles.py`, `test_guard_hooks.py`. The counts below are from AST scripts over the whole `joybot-engine/`. I did not read all 58,000 lines one by one: a claim about a file I only scanned is marked "by scan".

**Counts.** Add-on: 78 files, 58,247 lines. `online/`: 8 files, 5,010 lines. Tests: 157 files, 90,496 lines, 5,607 test functions; every module has a test file. 36 add-on files are over 600 lines: `own_places.py` 3,467; `dashboard/plugin_api.py` 3,265; `folder.py` 2,518; `guard.py` 2,379; `plugin_shelf.py` 2,325. 21 functions are over 80 lines; the largest are `own_places.py:3037 _command_refusal` (188), `history.py:1289 _keep_once` (179) and `guard.py:1530 _before_tool` (158). 421 broad `except Exception` (71 in `guard.py`), 42 of them only `pass`. 9 `type: ignore`. No TODO; 2 `print`s, both the CLI of `low.py:927,936`. 216 private top-level names are defined in more than one file. Repo lint: `ruff check joybot-engine` gives "All checks passed!" under the root `ruff.toml`, which selects about 400 rules but has `S110`, `BLE001` and `F401` commented out (`ruff.toml:64,66,243`). With `--select F,B,BLE,S110` it finds 392 blind-except, 42 try-except-pass and 8 unused imports in the add-on. 773 lines are over 120 characters; there is no formatter.

### 1. The map
- `__init__.py`: the memory add-on. `register()` (:629) registers the provider and `guard.register_hooks`; the provider dispatches the Agents' 11 tools (:334) to `recall`, `missions`, `roadmap`, `publish`, `live`, `plugin_door` and `plugin_shelf`.
- `store.py` owns the SQLite file and the migrations (`_SCHEMA` :174, `_bring_up_to_date` :1226). 23 modules import it. `books.py` and `mission_books.py` own spending, Approvals and Missions on top of it.
- `guard.py` owns the hooks the engine calls. It imports 32 add-on modules and decides each tool call in `_before_tool` (:1530) and `RULES` (:1492).
- The rule modules each own one rule: `access`, `budget`, `missions` and `handoff` are standard library only; `outside` (sends), `actions` (deletes and installs, plus the `Call`/`Ask`/`Refuse` seam), `folder` (the Workspace hold and command reading), `own_places` + `tool_lines` (the data folder refused), `handed` (commands handed on), `low`, `vault`, `vault_keys`, `secretscan`, `signing`, `licence`.
- `paths.py` is "the one answer" for where a path leads (:1). No production caller yet (:14): only its tests use it.
- `history*`, `versions`, `session_copies` and `teams` handle git and copies of a folder. `notes`, `library`, `tidy` and `inbox` are Brain features.
- `dashboard/plugin_api.py`: the Owner's HTTP API (164 routes) and the door that refuses callers below Medium (`_below_medium` :248). It mounts `inbox_api`, `loops_api`, `vault_api` and `apps_api` (:2339-2355).
- `online.py` holds every call to the service; `shelf`, `sync`, `publish` and `live` sit on it. `system.py` is the seam to the OS. The `*_server.py` files are tool servers. `attach.py` and `install.py` copy and configure the add-on.

### 2. Good patterns, already the habit (these become the standard)
1. Each module's docstring says what it owns and who calls it. Best: `apps_found.py:1`, `health.py:1`.
2. Rules live in modules that open no store, on the standard library only. Best: `budget.py`, `missions.py`.
3. Nothing raises into a turn, and a failure is noted as its error class only, never its message. Best: `store.py:141 note_problem`.
4. A deliberately silent `except` says in a comment why the outcome is safe. Best: `low.py:279`.
5. Structural ratchets as tests that "only ever shrink". Best: `tests/test_import_cycles.py`.
6. An engine-facing table is held against the live engine by a test. Best: `tool_lines.py` with `test_tool_lines.py`.
7. Behaviour is tested through the public seam only, with no private name and no patch. Best: `tests/test_guard_hooks.py:1-12`.
8. Migrations are append-only, versioned by `user_version`, run under `BEGIN IMMEDIATE`, and survive a store put back (`_NewColumn`). Best: `store.py:164-174, 1226-1243`.
9. Each sub-router gets its helpers injected (`make_router(store=, refusals=)`). Best: `dashboard/inbox_api.py`.
10. One module per outside trust domain: `online.py` for every service call, `signing.py` for every signature, `shelf.py` reading the service's data "as a stranger's".
11. Domain refusals are raised as `ValueError`/`LookupError` and mapped to 422/404 in one place. Best: `plugin_api.py:83 _refusals`.

### 3. The ten places that cost the next change most, ranked
1. **Where a path leads has no single owner.** `paths.py` is not used by production code (:14). Instead: `folder.inside` (:87, plain string-prefix test) is called at 62 sites, and "is it a link" is answered 4 ways (`folder.py:1641`, `system.py:209`, `paths.py:423`, `health.py:472`). Five places bypass those and call `os.path.isjunction` or `is_junction` directly (`attach.py:106`, `plugin_shelf.py:561`, `store.py:1099`, `shelf.py:407`, `own_places.py:1911`). Those calls exist only from Python 3.12, but `pyproject.toml:15` allows 3.11; `history.py:49` exists to avoid exactly this. `_same` means 9 different things. *Fix:* carry on with brief 237's slices (237b onward), one caller at a time, deleting each old helper as its last caller moves. *Risk:* high (security walls); 237a's oracle test protects it.
2. **`guard._before_tool` is a 158-line ordered chain of about 20 tool-name special cases** (:1530-1688). The `RULES` seam beside it holds only 3 checks (:1492). `handoff()` is computed twice (:1593, :1641). Every new feature adds a branch here. *Fix:* brief 247's ordered `TOOL_RULES` list, slices 1-9; 244 and 249's tests are already in place. *Risk:* high; the order is the behaviour, and the hooks-only tests pin it.
3. **`folder.py`'s internals are other modules' interface.** `own_places.py` reads 85 `folder_rules._` names and `actions.py` 33; 248 cross-module private accesses in all. Command lines are read by three lexers: `actions.py:1386 _lex`, `handed.py:89 _lex` and `folder.py:707 _commands`. *Fix:* give command reading one module with public names (`Command`, `commands(text, here, shell)`), move `folder`'s reader there, and make `actions` call it. *Risk:* medium; the outside and folder tests cover it.
4. **`dashboard/plugin_api.py` is a god file.** It holds 164 routes, the door's security (:220-370), the package loader and the Workspace rules' words (:120). Most routes take `payload: dict = Body(...)` (95) and type-check fields by hand, then the domain checks again. *Fix:* move the door to `door.py`, which already owns the key, and keep cutting routes out into `make_router` files like `inbox_api.py`. *Risk:* low for the routes, medium for the door (security review).
5. **Engine-private imports are undeclared.** `README.md` says "four exceptions" and `foundations.md` lists 5 rows. A scan against `hermes_cli/data/plugin_api.json` finds about 85 import sites outside the published list, in 20 modules: e.g. `dashboard/apps_api.py:118-123`, `dashboard/loops_api.py:43-122`, `own_places.py:1163`, `plan.py:804`, `stand.py:253`. No test checks this. *Fix:* a ratchet test like `test_import_cycles.py` that lists today's set, and an update of the foundations table from it. *Risk:* none (tests and docs only).
6. **The `settings` table is written by hand from 11 modules.** The upsert SQL is pasted 9 times (e.g. `sync.py:166`, `licence.py:458`, `plugin_door.py:703`, `mission_books.py:470,691`) although `books.py:512-516 setting/set_setting` exists. Keys mix `.`, `:` and `_` with no list of them. Prefix reads use `LIKE ?` with prefixes that hold `_`, which `LIKE` treats as a wildcard (`plugin_api.py:105`, `books.py:584`), while others use `substr` (`worker_wall.py:183`). *Fix:* `store.setting/settings_with(prefix)/set_setting`, and a keys table in one module. *Risk:* low.
7. **"Notes follow every Memory change" is owned by the callers.** Each door that changes a Memory must call `notes.after_change` itself: `__init__.py:420,532,543`, `plugin_api.py:484,509,519,678`, `tidy.py:419`. A new door that forgets leaves the notes stale. *Fix:* one `memories` function per change (record, correct, move, delete) that calls `after_change`. *Risk:* low.
8. **The package loader is pasted about 10 times, and module state lives twice.** Copies: `plugin_api.py:41`, `install.py:40`, `plan_board_server.py:50`, `plan_session_server.py:60`, `mail_server.py:236`, `vault_start/__init__.py:28`, `stand_start/__init__.py:23`, `store.py:30`, `witness.py:49`, `door.py:40`. The dashboard loads the whole add-on again as `joybot_owner_api`, so module state such as `agent_folders._tried` exists twice; `tests/conftest.py:57-66` must patch both copies. I believe the provider's copy and the dashboard's run in one engine process. *Fix:* one `_load.py`, loaded by file, that every entry point uses. *Risk:* low.
9. **Text shown to a person is cleaned in 5 ways.** `shown.visible` (`shown.py:70`) is the owner, but `mail_server.py:268`, `shelf.py:141`, `vault.py:117` and `phone.py:198` each strip control characters with different rules for `Zl`/`Zp`/`Cf`. `apps.py:546 _shown` is a copy of `outside.py:504`. *Fix:* callers use `shown.visible`, with a parameter for line breaks. *Risk:* low; check the phone's and the mail's tests.
10. **Errors are swallowed without a word.** Of 42 `except Exception: pass`, 16 have no comment (e.g. `attach.py:604`, `cloud_pack.py:935`, `plugin_api.py:172,180,1192`, `teams.py:264,282`, `stand.py:125,248`, `mail_server.py:478,669`, `online.py:1110,1442`). `plan_board_server.py:71,80,85` call `logger.exception`, which writes the whole traceback and message. I believe that message can quote a tool's arguments, which `README.md` forbids. *Fix:* note the problem by kind, or comment the safe outcome; ratchet the count by test. *Risk:* none.

### 4. Habits and where they break
- **Naming.** Plain-English nouns of the domain (`books`, `shelf`, `door`, `witness`), `_` for private, the Owner's words as named constants citing the ledger (`plugin_api.py:120`). Broken: one private name with many meanings (`_same` ×9, `_shown` ×11, `check` ×8, `_plain` ×7); 13 test files named after a review, not a behaviour (`test_review_fixes.py`, `test_handed_review199_round2.py`).
- **Layout.** Flat package; routes in `dashboard/`; tool servers in `*_server.py`; engine start pieces in `*_start/`. Broken: command reading in `folder.py`; door security in `plugin_api.py`.
- **Errors.** Never raise into a turn, and fail closed with a word for the Owner (`__init__.py:1-9`). Broken: item 10, and some modules keep state on failure without saying so (by scan).
- **Logging.** Two channels: `problems.jsonl` by kind only (`store.py:147`) and Python `logging` (`library.py:39`, `secretscan.py:1448` counts only, `plan_board_server.py:44`). `library.py:304,615` log folder paths (I believe these can carry the person's user name).
- **Input at trust boundaries.** The Agent's tool arguments: `args if isinstance(args, dict) else {}` (`__init__.py:335`), then the domain checks. HTTP: `Query(..., ge, le, max_length)` is the good habit (`plugin_api.py:403,443,553`); `payload: dict` checked by hand is the broken one (95 routes). The service's data is read as a stranger's (`shelf.py:1`). The plugin door frames what reaches an Agent (`plugin_door.py:1`).
- **Tests.** Each test gets an empty data folder and two autouse fixtures (`conftest.py:49-66`); behaviour comes through `part(name)`. Broken: 1,413 `monkeypatch.setattr` and about 690 reads of private names in tests (`test_guard.py` patches 83 times), so a restructure breaks tests that protect no behaviour. `test_guard_hooks.py` is the model.

### 5. What a new worker gets wrong first
1. Adds a branch to `guard._before_tool` instead of a check in `RULES` (`guard.py:1492`).
2. Picks `folder.inside`, `os.path.realpath` or `os.path.isjunction` over `paths.where`, and cannot tell which is canonical (item 1).
3. Imports an engine private without a `try` and without a row in `foundations.md`.
4. Changes a Memory and forgets `notes.after_change`, or forgets to raise `addon/joybot/VERSION`.
5. Patches one of the two loaded copies of a module in a test and wonders why nothing changed (`conftest.py:57`).
6. Puts `str(error)` in a note or a log, or calls `logger.exception`.
7. Writes `INSERT INTO settings` by hand with a new key style.

### 6. Rules to write (each checkable; the file that shows it done right)
1. A module's docstring names the rule it owns and who calls it. `apps_found.py:1`
2. One rule, one module: a second implementation of an existing rule is refused in review. `signing.py:1`
3. Rule modules open no store and import no engine code. `budget.py`
4. No other module's `_private` name is read; a ratchet test counts them and only shrinks. `test_import_cycles.py`
5. An engine import outside `plugin_api.json` sits in a `try`, has a row in `foundations.md`, and is on a ratchet test. `guard.py:305-307`
6. Nothing raises into a turn; a failure goes to `note_problem` with its class name only. `store.py:141`
7. `except Exception` is followed by a note, a re-raise, or a comment that names the safe outcome. `low.py:279`
8. No `logger.exception`, no `str(error)` and no person's text in a log: kind and length only. `secretscan.py:1448`
9. Text shown to a person passes through `shown.visible`. `plugin_door.py:1183`
10. Where a path leads is asked only of `paths.where` or `paths.above` (as callers move). `paths.py:1`
11. Is-a-link is asked only of `system.is_link`. `library.py:151`
12. A guard rule is one entry of `guard.RULES`, given `Call`, answering `Ask`, `Refuse` or None. `actions.py:1932 check`
13. A command line is read only by the one command reader. `handed.py` (the pattern: "the one reader of it")
14. A table change is a new step at the end of `_SCHEMA`; an added column is a `_NewColumn`. `store.py:164`
15. SQL on a table appears only in the module that owns that table; settings go through one accessor. `books.py:512`
16. A memory change goes through the function that also updates the notes. `tidy.py:419`
17. An HTTP route bounds every query with `Query(ge, le, max_length)`, and a domain refusal is a `ValueError`/`LookupError` mapped by `_refusals`. `plugin_api.py:443`
18. New routes go in a `dashboard/*_api.py` with `make_router(...)`, not in `plugin_api.py`. `dashboard/inbox_api.py`
19. Words the Owner reads are named constants that cite their source. `plugin_api.py:120`
20. Data from the service or a plugin is read as a stranger's: shape, length and characters checked before use. `shelf.py`
21. A test goes through the public seam; a patch of a private name needs a comment why. `test_guard_hooks.py`
22. A test file is named after the behaviour or the module, never a review or round. `test_store.py`
23. A Windows-only test skips elsewhere with a reason that names the Windows feature. `test_vault_api.py:34`
24. No new file over 600 lines and no new function over 80; a ratchet test lists today's. (none yet)
25. Any change under `addon/joybot/` raises `VERSION` in the same commit. `install.py:134` depends on it (no check yet)

## Verification

14 December 2026, the orchestrator. `git diff --stat main...<branch>`: one file, the brief. Read whole. Checked on `main`: `paths.py` has no caller in `addon/` (grep); `os.path.isjunction` is called bare in `attach.py:107,114` while `pyproject.toml:15` allows Python 3.11; `plan_board_server.py:71,80,85` call `logger.exception`; `ruff.toml:64,66` have `S110` and `BLE001` commented out. Not checked: the counts of private names and patches. Used for `docs/engineering/code-standard.md`.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
