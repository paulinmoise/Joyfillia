# 177: What is sent to a cloud computer (stage 8, phase 5)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Secrets and personal data: what leaves this computer for a rented machine
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5. What is sent to a cloud computer** of `docs/plan/stage-8-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-8-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Stage 5's Vault (`vault.py`, brief 153) is on `main` since 24 November: read it and its known issues first. Nothing is sent anywhere in this job: `cloud_pack.py` only makes the package, in a folder the caller gives, and no code of this phase opens a connection. **The rule is an allow-list, not a search:** the package holds only what the plan names (the Agent's settings with every key, token and sign-in taken out by name and by shape, its one Workspace's files, the Memories that Workspace may read, the one key or credits token made for it and given by the caller); everything else is left out by default, and the search for every Vault value and every plan sign-in file is the net behind it. Name in your Approach, before code, what counts as "the Agent's settings" file by file, and for each file whether it goes, goes with lines taken out, or stays. A Workspace's files: follow no junction or link out of the folder (brief 173 is closing that hole in the hold; do not depend on it: judge by the real path yourself, through `system.py` if it is on `main` by then, and leave out what leads outside, naming it); leave out the hidden store, `.env` files and whatever the key check (`secretscan.py`, stage 7 phase 4) flags, each named in a list the caller gets, never silently. A threat note in your Report: who could gain what from a package made wrong.

The two questions. Today's problem: this part of stage 8 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-8-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-8-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-8-ground.md`: where things are today, with line numbers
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
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- Never commit with the hook off, a docs commit included. In the cloud the hook's tools come from `scripts/run-in-hermes-env`; if the hook cannot find its linter, put the test environment's ruff on PATH and commit again.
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

- `pytest joybot-engine/tests/test_cloud_pack.py`: the plan's check, and: a Vault value in an Agent's settings, in a Workspace file, in a Memory and in an environment line is searched for in the whole package, as bytes and base64, and is not there; a plan sign-in file is not there; a Memory of another Workspace and of the Company layer the Workspace may not read is not there; a junction and a link leading outside are not followed; the hidden store and `.env` are left out and named; the package of one Agent holds nothing of another Agent's home; each rule removed once and its test fails.
- `python -m ruff check joybot-engine`; the engine check; `VERSION` 108.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `cloud_pack.py`, files `cloud_pack.py`, `test_cloud_pack.py`, `VERSION`, check `pytest test_cloud_pack.py`. Where the plan is silent:

**One call.** `cloud_pack.make(into, *, store, data_folder, agent_id, workspace_id, token, token_kind, vault_match, sign_ins, company=False) -> Package` writes into `into` (must not exist yet, and must lie outside the Workspace, the data folder and every Agent's home) and returns `Package(folder, files, left_out)`; each `LeftOut` is a place (never a value) and a plain sentence. Anything it cannot read or judge is `Refused` (words safe to show) and the half-made folder is removed. `plan_sign_ins(addon_folder, user_home)` lists the plan sign-in files to hand it. Layout: `agent/` (settings), `workspace/` (its files), `memories.json`, `token`, `manifest.json` (what is inside, what was left out, the token's kind).

**The Agent's settings, file by file** (its home: the data folder for the Chief of Staff, `profiles/<id>` otherwise, found by `attach.agent_homes`):
- `config.yaml`, `profile.yaml`: **go, with lines taken out.** Read as YAML (a file that does not parse, is a link, or is over 1 MB: refused). Taken out, each named by its place: any setting whose name says key, token, secret, password, sign-in, credential, cookie, auth, or is `env` or `headers` (the whole block); any value the key check flags (a key's or sign-in's shape, a JWT, a password in an address, a long random value) or the Vault's match call finds. Written back as plain YAML, so comments do not travel.
- `SOUL.md`: **goes whole** if the key check and the Vault find nothing in it; else stays, named.
- Everything else in the home **stays**, named: `.env`, `auth.json` and every sign-in store, `memories/` (the engine's own notes, the Agent's Private notes: not the Brain), `skills/`, `plugins/`, `sessions/`, `state.db`, `logs/`, `cron/`, `profiles/` (other Agents), and anything unknown.

**The Workspace's files.** Walked from its folder's real path; no link, junction or other reparse point is followed (each named, saying whether its real path leads outside); a hard link is left out (it may be a file outside); a folder whose real path is the data folder or an Agent's home, or a file that is a plan sign-in file, is left out. Left out by name and named: `.git` in every Windows spelling (the hidden store, through `folder._history_name`), `.worktrees`, `.env` files, the plan sign-in files' names, the usual credential folders (`.ssh`, `.aws`, …), and what `secretscan` leaves out. Each remaining file is packed alone by `secretscan.pack` with the Vault's match call, and what it returns is what is written; any finding leaves the file out, named with the check's sentence. Over 20 000 files or 500 MB: refused.

**The Memories.** The Agent must be a Member or Reader of the Workspace, or refused. This Workspace's Memories go. **Departure, silent in the plan:** Company memory goes only when the caller passes `company=True`; nothing in the store records a Workspace's yes for it, and the rented machine is a new place, so the default is out. A Memory the key check or the Vault flags stays, named by its number.

**The token.** Given by the caller, `token_kind` `key` or `credits`; refused if it is not one plain line, or if the Vault or a sign-in file holds it.

**The net, last.** Every file written is read again: raw, as UTF-16 both ways, and every base64 run decoded; each reading is put to the Vault's match call and searched for every string taken from the plan sign-in files. Any hit: the whole package is removed and refused. `vault_match` is required: the Vault has no match call yet (stage 5's interface, `secretscan.VaultMatch`), so until it does the caller cannot make a package. That is the fail-closed way round, and named in the report.

**Slices, each test first:** layout and token → settings → Workspace walk → links → Memories → the net → each rule removed once. **Risks:** a junction is proved only on Windows (test skips off Windows, listed); YAML that writes a value back escaped is why each value is checked before it is written, not only by the net. `VERSION` 108 as "Done when" says.

## Report

**Send back 2, the last** (review 181, round 2). The failing tests came first this time. In commit `90e8e26665`, 18 new tests fail and 104 pass: every rule below except the Memory page, which the code already checked. The code is in `66b45aaa4e`. Earlier rounds: `987fa667b6` (built) and `e5191f7923` (send back 1); their reports are in the history.
1. **A listed name's value is checked against what that name can be** (`ALLOWED`, `_of_kind`):
   - `model`: the engine keeps no list of model names, so a pattern: letters, digits, `.` `-` `:`, at most three `/`, at most 64 signs, no run of 16 letters and digits.
   - `model.provider`: one of the engine's providers (`CANONICAL_PROVIDERS`), the plan's or the credits'.
   - `toolsets`: names from the engine's `toolsets.TOOLSETS`.
   - `agent.reasoning_effort`: `VALID_REASONING_EFFORTS` or `none`. `agent.max_turns`: empty, or 1 to 1000.
   - The Agent's name, role and mascot (free text): at most 80 signs, no `=`, no address, no `@` or backslash, no word of a secret's name, no run of 16 letters and digits.
   - An engine list that cannot be read is empty, so nothing of that kind goes.
2. **The key files of every home are searched:** the data folder's and every Agent's `.env`, `auth.json` and every file on the engine's `PROFILE_CREDENTIAL_PATHS`. A value of one anywhere in the package leaves that file out, and the token is refused when it equals one. A short whole value is searched too when its name says it is a key (`SHOP_PASSWORD=plainpw`). A short value under another name (`…_PROVIDER=openrouter`) is not.
3. **The store and the data folder are tied:** refused unless the store's folder is `<data folder>/joybot`.
4. **Tests for the two survivors:** a Memory with a key on its page, and the package walked into itself (the package-place refusal is now `_place_refusal`, so a test can take it out).
5. **Tests removed in earlier rounds, and what holds each rule now:**
   - `…named_like_a_secret…` and `…shaped_like_a_key…`: `test_only_the_listed_settings_go_and_everything_else_is_named`, `test_a_listed_setting_shaped_like_a_key_stays`.
   - `…own_record_goes_with_lines_taken_out`: `…own_record_goes_with_only_its_name_role_and_character`.
   - `…nested_deeper…`: `…with_more_values_than_joyfillia_reads…` and `test_a_setting_that_holds_itself_stays_and_is_named`.
   - `…without_the_vaults_match_call…`: `test_until_the_vault_has_its_match_call_nothing_is_made` and `test_no_argument_opens_make_for_a_vault_of_its_own`.
   - `…without_the_name_rule_a_cookie…`: `test_without_the_allow_list_a_programs_arguments_leak`.
   - `…names_rule_copies_for_sessions_leak`: `…stay_out_by_their_real_path` and `test_without_both_rules_copies_for_sessions_leak`.
   - `…shape_rule_a_key_setting_leaks`: `test_without_the_shape_rule_a_key_in_a_memory_leaks`. In a listed field the kind rule now stops a key first.
   - Four tests of this round changed their premises because the kinds are stricter. Each still holds its rule.
**Checks:**
- `pytest test_cloud_pack.py`: 124 passed, 2 skipped (the Windows junction tests).
- Each rule taken out of the source once: 51 mutations. 50 make a test fail. The node budget survives because `_taken_values` has its own.
- ruff: `All checks passed!`; the engine check prints nothing; `VERSION` 117; `origin/main` merged.
**Not done:**
- `system.py` is now on `main`. Its real-path calls answer only on Windows, so the walk still judges by `os.path.realpath`, which follows a junction on Windows too. Moving onto `system.py` is a follow-up.
- The Owner's full name is not known to the personal-data check (only the system's user name, the computer's name, the home folder and an email address).
- The junction tests run only on Windows.

## Verification

24 November 2026, by the orchestrator, on Windows, joined with the other six jobs of the twelfth wave in one checkout (`verify/wave-14`): types 0 errors; lint 0 errors; our screens' tests 2,081 passed; the add-on's whole suite 8,011 passed, 1 failed, 2 errors. The two errors were the keys' tests removing their folder while a sweep's thread still held the store (Windows keeps an open file): the test's clean-up now waits for that thread, and the file run again gave 139 passed. The one failure, a key check test of a PDF, passed alone and in its whole file twice (346 passed): written in known issues as a flake to watch. Before the long run the seam test showed one direct check of the system in the shelf (moved onto the seam) and the keys' lock (named as debt). Platform tests: 42 failed in 26 files, as `main`. The diff read: the engine untouched, no package changed, no test deleted or skipped, 15 key-shaped strings are made-up words in two test files. Merged as `502d6272f4e`, `VERSION` 118. Not run: the real app (brief 190).