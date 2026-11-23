# 081: the Library's shelf and adding (stage 4, phase 6)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What an Agent trusts as a skill
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 6, "The Library's shelf and adding"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 2 (the guard around the notes and the skills, `folder.py`), phase 9 (`prompts.py`: hand Library prompts to `Prompts(store).save(...)`) and phase 10 (the first Library, `joybot-engine/library/`) are on `main`. Review 067 suggested that the Library records a hash of each skill it adds and that the trust list covers only those: build that, in `library.py`, and say in your Report how phase 3 and the guard can use it.

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-4-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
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

`tdd`, `agent-skills:security-and-hardening`

## Done when

- `pytest joybot-engine/tests/test_library.py`: every case of the phase's "Check", and a skill whose files changed since the Library added it is no longer trusted; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written; owner modules, files and check unchanged. Where it is silent:

- **Where the shelf is installed:** `install.py` copies `joybot-engine/library/` to `<data folder>/joybot/library/` with `attach.place_copy` (whole or nothing, a second run changes nothing). Not inside `plugins/joybot`: that copy's fingerprint is the add-on's, and every Agent would get the shelf too.
- **Reading the shelf fails closed:** besides the plan's three (unknown field, a path out, a file missing), an item is left out for a link anywhere in it, a file under `files/` not listed in `adds`, a duplicate key or id, a wrong type, a kit path into the notes, the skills, `.git` or `design-pack/`, a design-pack path outside `design-pack/` and one skill folder, and a skill it names that is not on the shelf.
- **The hash (review 067):** each skill folder the Library writes is recorded with a SHA-256 over its paths and bytes. The engine trusts a whole folder, not a skill, so `library.py` offers a folder for trust only while its `.agents/skills` holds exactly the recorded skill folders, each with its recorded hash, `.hermes/skills` holds nothing, and no link is in either. One changed or extra skill takes the whole folder off every Member's list at the next trust update.
- **The trust list:** `library.py` says which folders each Agent may trust; `attach.py` writes them into `skills.trusted_project_dirs`, and removes only entries it wrote (kept under `joybot.library_trusted`), so a folder the Owner trusted by hand is never touched. Written on add, remove, Members changed, and by a route `POST /library/trust` that phase 3 or the guard can call.
- **Design packs:** a second pack is refused with `AskFirst` (409 on the route) until asked again with `replace: true`; replacing removes the first pack's skill folder and its listed files, then adds the second. Removing a pack removes its skill folder and leaves its files. A kit's skills are added and recorded as skill items of their own.

## Report

**Done.** Code commit `964c45882c` on `room/081-stage-4-the-library-shelf-builder-op-yp68` (the approach is commit `974236a5bc`). Files: `library.py` (new), `attach.py`, `store.py` (one step: `library_added`, `library_skills`), `plugin_api.py` (one block, plus a trust update in the Members route), `install.py`, `test_library.py` (new), `VERSION` 69.

- `pytest joybot-engine/tests/test_library.py`: `69 passed, 1 skipped in 1.47s`. Every line of the Check is a test: a kit copies and replaces none; `../x`, absolute, drive and UNC paths are left out (and logged); a skill lands in `.agents/skills` and every Member's list names the folder, a Reader's does not, a Member taken out loses it; removing a kit leaves its files; a second design pack raises `AskFirst` (409 on the route) until `replace`. Also tested: a skill changed since the Library added it is no longer trusted.
- Whole add-on suite: mine `14 failed, 3133 passed, 50 skipped`; `origin/main` in the same place `14 failed, 3064 passed, 49 skipped`. None of the failures are mine. They are all git, junction or copy tests. Five of them change between runs: `test_a_clash_where_one_side_removed_the_file_says_so` and `test_get_the_latest_that_only_moves_forward_makes_no_save` pass alone on my branch; `test_only_a_workers_own_copy_still_there_is_kept_into` fails alone on `main` too.
- `git diff --stat v0.23.1 -- agent gateway … ":(top,glob)*.py"`: printed nothing.

**The interface (for phases 7, 8, 10, 3 and the guard):** `library.read_shelf(path) -> Shelf(items, left_out)`; `library.installed_shelf(root)`; `Item.as_dict()` (guided items carry `steps` and `instruction` exactly as written, for phase 8); `Library(store, shelf)` with `.item(id)`, `.added(ws)`, `.add(ws, id, replace=False) -> Added(copied, skipped, skills, prompts, replaced, already)`, `.remove(ws, id)`, `.trusted_folder(ws)`, `.trust(root)`; `library.skill_digest(folder)`; `library.AskFirst`. Routes: `GET /library?workspace_id=` gives `{items, added}`; `GET /library/{id}`; `POST /library/add {workspace_id, item_id, replace}`; `POST /library/remove`; `POST /library/trust`. In `attach.py`: `library_trust(settings, folders)` (pure) and `write_library_trust(root, by_agent)`. They remove only entries listed in `joybot.library_trusted`, so a folder the Owner trusted by hand stays.

**The hash (review 067):** each skill folder the Library writes is recorded with a SHA-256 of its paths and bytes. The engine trusts a whole folder, not one skill. So a folder is offered for trust only while `.agents/skills` holds exactly the recorded folders, each with its hash, `.hermes/skills` is empty, and there is no link anywhere in either. Otherwise the folder comes off every list at the next `trust`. Putting the same bytes back makes it trusted again.

**How phase 3 and the guard use it:** the guard (phase 2), after the Owner approves an Agent's write into a folder's skills, should call `Library(store, Shelf({}, [])).trust(root)` or `POST /library/trust`. Trust needs no shelf, only the records. Phase 3 can call the same when it takes in an Owner's change. **Debt:** until one of them does, a skill changed after an approved write stays trusted until the next add, remove or Members change. The fix belongs to the guard's owner (`guard.py`); revisit at phase 11's security review.

**Not done:** `test_skills_reached_through_a_junction_are_not_trusted` skips off Windows; the orchestrator runs it on Windows. The two real-app checks (a kit's files in Files; a Member on a key using the skill) wait for the real app. Phase 10's `test_library_shelf.py` still has its own `SHELF_LOADER`; swapping it for `library.read_shelf` is phase 10's file. My `test_the_real_shelf_loads_whole` loads all 18 items through `library.py`, with nothing left out.

**Surprising:** the shelf is installed at `<data folder>/joybot/library`, not inside `plugins/joybot`, because that copy goes to every Agent and its fingerprint is the add-on's. Writes go through no link: a kit whose `site` is a link out writes nothing and lists the file as skipped.

## Verification

(The orchestrator writes this.)