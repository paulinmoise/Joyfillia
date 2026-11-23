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

**Send-back 2 (re-check 092), done.** Commit `61d018d03d` on top of `02e419ef1d`. The report for send-back 1 is commit `1e081ce096`; the first report is `b113740f24`. Each item got a failing test first; I saw all 7 fail.

1. **The skill hash stops at the shelf's limits.** `skill_digest` checks each file's size and refuses more than `MAX_FILES` (50) files or `MAX_FILE` (1 MB) for one file. It reads in 64 KB pieces and returns None if a file grows or shrinks while being read. Past a limit the skill counts as changed, never as an error, and the log names the file. Tests: `test_a_skill_past_the_shelfs_byte_limit…`, `…file_limit…`, `test_a_skill_at_the_limits_is_still_hashed`.
2. **Any error checking one Workspace costs only that Workspace's trust.** `trusted_folder` catches `Exception` around each skill and logs the skill folder's path. `trust_by_agent` catches `Exception` for each Workspace and logs its folder. The other Workspaces are still checked. Tests: the reviewer's case, `test_one_huge_sparse_file_in_one_workspace_leaves_another_workspace_trusted`: a 1 TB sparse file in Bakery's skill, and Garden's Member teta keeps Garden. Also `test_any_error_while_checking_one_workspace…` (a `RuntimeError`).
3. **A trust lock.** `Library.trust` checks and writes under `_trust_lock`, the file `<data folder>/joybot/library-trust.lock`, held for the engine's processes (`flock` here, `msvcrt.locking` on Windows). If the lock is not taken within 30 s, it raises `TimeoutError`; the session's start then takes the Library off its Agent. Tests: `test_two_trust_updates_at_once_do_not_overlap` (the order is check, write, check, write) and `test_a_trust_lock_that_cannot_be_taken…`.
4. **Replacing a pack deletes nothing through a link.** On Linux and macOS, `_unlink_inside` opens each folder refusing a link (`O_NOFOLLOW`), checks the file is a plain file, and deletes it through that handle. Windows has no such handle, so there it checks again that each parent is a real folder, and that the file is inside the Workspace's folder, just before the delete. Test: `test_replacing_a_pack_does_not_delete_through_a_folder_swapped_for_a_link`, which swaps `design-pack` for a link between the bytes check and the delete.

**Checks:**
- `pytest test_library.py test_provider.py`: `122 passed, 1 skipped in 6.68s`.
- The engine diff since `v0.23.1` printed nothing.
- I did not run the whole suite this round: the brief asked for these two files. The diff touches only `library.py` and its test.

**Debt for you to record (still standing from send-back 1):**
- Within one running session, a changed skill stays trusted until the session ends.
- The real app must show that `initialize` runs before the engine builds its skills index. Re-check 092 read that it does (`agent/memory_manager.py:949-961`).
- `save_config` still replaces `config.yaml` with no lock against the Owner's own edit. The trust lock only orders Joyfillia's own updates.
- On Windows the pack delete keeps a small race: a check, then the delete.

**For Windows (the orchestrator):** the lists from reviews 083 and 092. Also: the lock with `msvcrt.locking` across two engine processes; finding 1 with an NTFS sparse file (the 1 TB test skips off Linux and macOS); the junction test.

## Verification

(The orchestrator writes this.)