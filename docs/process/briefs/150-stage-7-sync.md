# 150: Sync, on the app's side (stage 7, phase 14b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The Owner's data sent to the online service
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 14, its part 14b (sync)** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). The store (14a, brief 131), Sign in (phase 9, brief 098), the one client (brief 078) and the stand-in (brief 060) are on `main`. Everything is proved against the stand-in; nothing is sent to any real address.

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

- The phase's "Check" for 14b, its test part, each line that refuses, holds or keeps something on this computer a test that fails when the rule is removed; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Built as the plan says: `sync.py` owns the rule, `online.py` makes the calls (`Account.call`, the token stays in the Vault), `secretscan.py` packs, checks and opens, stage 6's shelf installs after its own question. Doors in one block of `plugin_api.py` under `/online/sync`, `VERSION` one above main. Where the plan is silent (24 November):

1. **"The Owner's own plugins"** are the installed plugins made in one of his Workspaces (`came_from = workspace`). The first set is on every computer already; a store or link plugin comes again from its own place, so neither is sent. A plugin is sent as its installed copy (`Shelf.files_of`), each file held to the shelf's own `files.json` list, packed by `secretscan.pack` with exactly the listed paths; the bytes sent are the bytes checked. A finding of the key check stops that plugin, with file, line and sentence, never the value; nothing is waved through in sync (stricter than publishing; the Owner removes it and syncs again).
2. **The switch** is a setting in the store, off until the Owner turns it on. Off: nothing is sent and nothing is fetched. On: `POST /online/sync/run` sends each own plugin whose fingerprint changed since it was last sent, then reads the list. Nothing runs on its own in the background in this phase.
3. **The other computer.** Each listed plugin (and each plugin shared with this account's email) that is not installed here at that fingerprint, not this computer's own last send, and not turned down at that fingerprint, is fetched; the SHA-256 of the bytes must equal the list's and the answer's `sha256`, else `Refused("fingerprint")` before anything is written. Then `secretscan.unpack` into a new folder of sync's own (`<add-on folder>/sync/offers/<token>/`), the key check on what was opened, `plugin_shelf.check_folder` for the manifest. That is the card: "A plugin came from your other computer: Timer. It can: …", "Install" and "Not here". "Install" hands the opened folder to `Shelf.stage`, whose sheet and `/plugins/install` (with `seen`) are the yes. "Not here" is remembered by name and fingerprint (a share is also taken off the service's list). Sharing sends a synced own plugin's name and 1 to 20 emails, nothing else.
4. **Departure, needs the orchestrator's yes (outside the plan's files): stage 6's shelf cannot take a synced plugin.** `plugin_shelf.CAME_FROM` is `first_set, workspace, link, store`, and `plugins.came_from` has a CHECK of those four. `workspace` needs a folder inside a Workspace, `link` an https git address, `store` a store item id; none is true of a synced plugin, and borrowing one would show a false maker. Proposed, as ruling 2 on brief 131 did for the store: two sources in `plugin_shelf.py`, `sync` (source `sync:<name>`, maker "From your other computer", commit the fingerprint) and `shared` (source `shared:<sender's email>/<name>`, maker "Shared by <email>", the email read failing closed), with the same id rule as the store (no first-set id, data never carried over from another source), and one appended step in `store.py`'s `_SCHEMA` rebuilding `plugins` with the wider CHECK. Until the yes I build and test everything else (sending, the switch, the list, fetching, the fingerprint, opening, the key check, the card's data, the doors, the screens) and stop before the hand-off to `Shelf.stage`.

The check, each line a test that fails when the rule is removed: two data folders signed in to one account at the stand-in; a plugin from the first waits on the second until yes (nothing in `plugins` before it, installed after the sheet's yes); keys in `.env`, `auth.json` and the Vault, a sign-in token, and a Memory in the Brain are in no request (every body and header searched); a package changed in the stand-in's database, or answered with another `sha256`, is refused and nothing is written; switch off sends and fetches nothing; a plugin holding a key shape is not sent.

## Report

Done, 24 November. Branch `room/150-stage-7-sync-builder-opus-high-a7jq`, head `db7675d670` (merged with `origin/main` `077672ea79`). Commits: approach `be026643d4`, sync and doors `dbec90571c`, install step `27ff4b369e`, screens `d9b6c7f5c4`. `VERSION` 93, as the orchestrator said.
- **Interface (for the phases after this one and the reviewer):** `sync.py`: `is_on(store)`, `switch(store, on, folder=)`, `run(store, account, folder) -> {on, sent: {sent, same, refused}, offers: {offers, refused}}`, `state(store, folder) -> {on, offers: [card]}` (makes no call), `share(store, account, folder, plugin_id, emails)`, `not_here(store, account, folder, offer)`, `look(store, folder, offer) -> stage 6's sheet facts with "staged"`. A card is `{offer, kind: sync|shared, from, plugin, fingerprint}`. Errors: `sync.Refused(reason[, findings])`, `online.Problem`, `plugin_shelf.Refused`. Doors are in one block of `plugin_api.py`: `GET /online/sync` and `POST /online/sync/switch|run|share|not-here|look`. The yes is the existing `/plugins/install`. On screen: `account/syncApi.ts`, `account/SyncCard.tsx` (D1 card 5), `screens/SyncOffers.tsx` (on Approvals).
- **The rule:** only plugins with `came_from = workspace` are sent. Each goes as its installed copy, every file held to the shelf's `files.json` with nothing beside it. `secretscan.pack` packs exactly those paths and the checked bytes are what is sent. A key finding stops that plugin, never waived. The switch is off by default; off sends and fetches nothing and throws away cards. On arrival, the SHA-256 of the bytes must equal both the list's and the answer's `sha256` before anything is written. Then `secretscan.unpack`, the key check, `plugin_shelf.check_folder`, and the id must equal the listed name. `look` re-checks the opened folder, then hands it to `Shelf.stage`.
- **Ruling (orchestrator, 24 November):** `plugin_shelf.CAME_FROM` gains `sync` (source `sync`, maker `MAKER_SYNC`) and `shared` (source `shared:<email>`). The email must be one plain-ASCII address of at most 254 characters, and is stored lower-case. Commit = the package's fingerprint. The existing rules hold: no first-set id, data never carried over from another source, the source never changes on update. One appended `_SCHEMA` step widens the CHECK; its test finds the step by content, not number. Screens: the sheet says "From your other computer"; for a shared plugin, "Shared with you by" with the email apart in `<q>`. Shelf and tab do the same, and the fingerprint is not shown as a commit.
- **Check, each line a test, and each seen failing with its rule removed (19 mutations):** a plugin waits as a card, nothing is in `plugins` until `install_staged` with the sheet's `seen`, and another `seen` is refused. Keys in `.env`, `auth.json` and the Vault, a plan sign-in token and a Memory are in no request (path, headers, body and each packed file searched). A package changed in the stand-in's database, another `sha256`, another name, a forged zip shape or a key shape is each refused and leaves nothing. Switch off sends and fetches nothing. A link plugin, an unsent plugin, or bad emails send nothing on share.
- **Commands:** `pytest test_sync.py`: `66 passed, 6 skipped`. `ruff check joybot-engine`: `All checks passed!`. Whole add-on suite: branch `19 failed, 5276 passed, 119 skipped`; `origin/main` in a clean worktree, same machine `23 failed, 5206 passed, 113 skipped`. Two fail only on the branch: `test_history_online::test_get_the_latest_that_only_moves_forward_makes_no_save` and `test_team_api::test_only_the_files_the_clash_named_are_kept_from_the_folder[paths5]`. Run alone, both flip on main too (main 1 of 3 failed; the team set fails 4 to 6 of 7 on both sides), and neither imports what I touched. The rest are git, junction and Windows-path tests that fail on main. vitest joybot: `152 files, 1821 passed`. `tsc -p . --noEmit`: exit 0 (needs `--max-old-space-size=8192` here). eslint on touched files: 0 errors. The 15 warnings are all in two existing test files I did not change, `Box.test.tsx` and `PluginTabs.test.tsx`. Prettier is clean on my new files. The existing files were not clean on main and were left unformatted. Engine diff: prints nothing.
- **Not done:** the real app and a picture (no app here). Windows-only, skipped here, for the orchestrator: `test_sync.py::test_a_low_caller_on_windows_gets_403_from_each_sync_door` (6 ids). The portable 403 test passes. No Vault match yet (stage 5): `pack` runs without it, as in 14a.
- **Debt:** a refused listed plugin is fetched again at each run (up to 25 MB). Owner: sync.py; revisit once the real service exists. Sync runs only when Your account's switch turns on or the Approvals screen opens; there is no timer.
- **Two questions:** today's problem is solved: own plugins follow the Owner, and nothing installs without his press on stage 6's sheet. The next change is easier: one owner module, card and sheet data in stage 6's own shape, and the sources added rather than borrowed.
- **Send back 1 (review 157), 24 November, fix `5aa0149f49`, head after merge `e3730db8a2`; `VERSION` 93 stays.**
  - **The switch.** `share`, `not_here`, `look` (and `run`) now start with `_need_on(store)`. `NOT_BEHIND_THE_SWITCH` = `is_on`, `switch`, `state`, and a test reads `sync.py` and fails if any other public call starts otherwise.
  - **Sharing closed.** No drawing gives sharing a press, so `POST /online/sync/share` answers 403 to every caller. A source scan proves no other add-on module calls sync's share or `share_plugin(`.
  - **One email limit.** `plugin_shelf.read_sender` (80 characters, one plain-ASCII address) is the one reader; sync reads with it and its own check. The screens use `sheetApi.wholeSender` (80): the sheet, the Plugins page, the tab and the card refuse rather than cut. Tested with the reviewer's padded address.
  - **Refused arrivals.** They are remembered (`sync.refused`, at most `MOST_REMEMBERED` = 100), not fetched again, and answerable "Not here" on the Approvals screen; a refused share is taken off the service's list. A run fetches at most 10 packages and stops after 50 MB. One name listed many times is one card. `state` takes no lock and writes nothing.
  - **Words.** An arriving plugin stage 6 refuses gets `NOT_A_PLUGIN`, and an unpack refusal gets a fixed sentence too. 151's `_word` is not on main yet; stage 6's own refusals from `look` will speak through it once 151 lands. "Not sent:" lists only own plugins, by a plain id; arrivals are a count.
  - **Also from note 6:** `look` compares the copy stage 6 made with the offer's fingerprint.
  - **Tests:** each new rule and the five reported ones were removed in turn and a test failed (Python 19, screens 6). The cap on remembered entries is held on write; the test reads what is stored.
  - **Two tests of my own changed:** the doors test now expects `refused` in `state` and a 403 from share; `syncApi.test`'s expectation no longer lists arrivals under "Not sent".
  - **Commands:** `pytest test_sync.py`: `85 passed, 6 skipped`; with the shelf and store suites: `2 failed, 361 passed`, the two Linux junction tests known on main. vitest joybot: `157 files, 1874 passed`. `pnpm run typecheck`: exit 0. eslint and prettier on my files: clean. `ruff check joybot-engine`: `All checks passed!`. Engine diff: nothing.
- **Surprising:** this machine is aarch64, so Node 26 (arm64, checksum OK) and pnpm 12.23.0 were fetched into `/tmp`, with `--ignore-scripts`. No instructions were found in any file.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the ninth wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,935 passed; the whole add-on suite 6,109 passed, 1 failed and 1 error, both faults of joining (the shelf's sentence test did not know the source key `shared:`; a test folder of the Low tests was removed while a test still stood in it, after light mode's fixture changed the order): fixed in the tests, the two files run again, 259 passed; platform tests 42 failed in 26 files, one more than the baseline of 41 in 25: the engine's own PTY probe, which failed the same way on `main` that hour. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform, no key. On `main` as `8b856bd3d01`, add-on 92. Not run: the real app (round 4 is owed).
