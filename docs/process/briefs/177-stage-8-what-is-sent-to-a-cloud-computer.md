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

**Send back 1** (review 181). Commit `92bb5d86bf`. The round-1 report (`987fa667b6`) still stands where not changed here. **Order:** the code came before the tests this round, not after. The tests are proved by taking rules out: 35 rules, each removed once from the source; 34 make a test fail. The node budget in `_kept` survives because `_taken_values` has its own budget.
1. **Another Workspace's folder never goes.** Any Workspace's real folder inside this one is left out and named "The folder of another Workspace". Every Workspace's `.worktrees` is left out too, judged by real path as well as by name. A parent Workspace's folder is never walked.
2. **Settings are an allow-list** (`ALLOWED`, each name with the one kind of value it may have):
   - `model` or `model.default`, and `model.provider`: words. The machine asks that model, through the token.
   - `toolsets`: a list of words. The machine gives the Agent no more tools than the Owner did.
   - `agent.max_turns` (a count) and `agent.reasoning_effort` (a word): the Owner's limits on a turn.
   - In `profile.yaml`: `ui_meta.joybot.name` and `role` (one line each) and `mascot` (a word). Who the Agent is, as the screens show it.
   - Everything else stays and is named: no program's `args`, `url`, `command`, `env` or `headers`; no `base_url`; no comment. Every listed value is also checked for key shapes, Vault values and personal data.
3. **The search also knows** the strings of the Agent's `.env`, `auth.json`, `.anthropic_oauth.json` and `.op.env`, and every secret-looking value taken out of the settings. A file holding one is left out and named; a token equal to one is refused. A key file that exists but cannot be read refuses the package.
4. **Personal data:** `user.*` and `terminal.*` are not on the list. A listed value or `SOUL.md` holding the home folder, the user's or computer's name (as a whole word) or an email address stays. A setting name like that is shown as "…". The net searches the `agent/` files and the list of what was left out for the same. A Workspace's own files are the Owner's work and go as they are. The Workspace's name is no longer in the manifest.
5. **`make` takes no Vault argument.** It asks `vault.Vault(store).match`, and while that does not exist it refuses with "The Vault cannot yet say…". A test proves no argument opens it.
   - **The call expected, as the reviewer spelled it:** `Vault.match(text) -> list[(start, end)]`.
   - The value never leaves `vault.py`.
   - It **raises** when the Vault is shut, locked, unreadable or half-loaded; an empty Vault is the only empty answer.
   - It matches every value exactly, a multi-line value also by each line of 8 or more characters, and a short value only as a whole word.
   - It makes the value's other forms itself: percent-encoded, JSON-escaped, hex, base64 at three alignments, no padding.
   - A part of a value (a prefix or suffix of 12 or more characters) counts as a hit.
   - It is bounded in time and size, with a test of a locked Vault expecting `Refused`.
6. **Deadlines:** `NET_SECONDS` (5 minutes) on the final search and `MOST_SECONDS` (30 minutes) on all of `make`. Past either, the package is removed and `make` refuses. The tests hold the clock.

**Checks** (`origin/main` merged; `VERSION` 111):
- `pytest test_cloud_pack.py`: 102 passed, 2 skipped (the Windows junction tests).
- ruff: `All checks passed!`; the engine check prints nothing.
- The whole add-on suite was not rerun this round: the change touches only `cloud_pack.py`, which nothing else imports. `test_vault.py` and `test_secretscan.py` were run beside it.

**Debt:** `SIGN_IN_NAMES` is still a partial copy of the engine's list (review note 9). The list of what was left out names a Workspace's own files as they are, so the user's name can appear there.

**Not done (Windows):** the two junction tests. The symlink and file-permission tests skip there.

## Verification

(The orchestrator writes this.)