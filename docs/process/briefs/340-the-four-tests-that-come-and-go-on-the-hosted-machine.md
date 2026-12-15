# 340: the four tests that come and go on the hosted machine are made steady

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2: tests of security code (the door, the stand, the secret scan, the cloud pack). No product behaviour is meant to change; a check must never get weaker
- **Way of working:** goal-based, a limit of 4 rounds (one round: a change, then hosted runs)
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (the Owner's computer, Windows), own worktree. One test file at a time, never the whole suite here: the whole suite is judged on the hosted Windows machine, which runs on a push to a `room/**` branch (workflow "Joyfillia on Windows", about 30 minutes; set `GH_REPO=paulinmoise/Joyfillia` before any `gh`, and never act on the `upstream` repository). Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait). Never start the app. Never stop or touch the Owner's open app or its engine. The commit hook may say "Can't find lefthook in PATH": run `ruff check` and `ruff format --check` on the touched files by hand.
- **Base:** `origin/main`
- **Approach first:** yes. For each of the four tests: what the hosted logs show, the cause you can prove, and the change you propose. Stop until it is approved

## Goal

Four tests of the add-on pass here and fail now and then on the hosted machine. Each time one fails, a reviewer or the orchestrator has to prove again that it is not the change under test: a red run that means nothing teaches everyone to stop reading red runs. Find the cause of each and remove it, so a red hosted run again means a broken rule.

The four (all under `joybot-engine/tests/`):

1. `test_door.py::test_the_vaults_hand_over_never_fails_while_door_files_come_and_go`
2. `test_stand.py::test_two_real_gateways_at_once…` (the full name is in the file)
3. `test_secretscan.py::test_a_pdf_dictionary_with_a_key_written_twice_is_searched_under_each_reading` (`[hex-last]` and `[hex-first]`)
4. `test_cloud_pack.py::test_a_workspace_of_two_thousand_small_files_is_packaged_in_one_ask`

The two questions. Today: yes, when ten hosted runs in a row show none of the four. The next change: easier, when the cause is named in one place. If the cause is a real race or a real time limit in the product's code (the door's hand-over, the scan's time budget, the pack), that is a finding about the product: write it in the Approach and stop; do not hide it in the test.

## Read first

- "A third flake of the hosted machine" and the lines around it in [known issues](../known-issues.md) (search for `hex-last`)
- The failing output itself: `gh run view <id> --log-failed` for runs 49433784460 (`test_door`, `hex-last`), 49450501469 (`test_cloud_pack`), 49483629946 (`hex-first`); find a run with `test_stand` among the recent ones (`gh run list --workflow "Joyfillia on Windows" --limit 30`). Hosted logs are public: print nothing from the environment.
- The four tests and the code each one drives
- `.github/workflows/` (read only): how the suite is cut in eight parts
- [The code standard](../../engineering/code-standard.md), parts 1 to 4

## In scope

- The four tests, and helpers only they use.
- The product's code under them only if the cause is there and the Approach was approved saying so. Then `joybot-engine/addon/joybot/VERSION` is raised and the pin in `tests/test_tool_lines.py` moved (ask the orchestrator for the number: other branches are raising it too).

## Not in scope

The workflow files and every other CI setting. Any other test. The engine's folders. A retry wrapper, a `skip`, an `xfail`, a `flaky` mark, a new dependency, a longer time limit with no cause proven, fewer files or fewer rounds in a test that proves a bound: each of these weakens a check. The seventeen names of `D:\jf-r5\kit\base-main.txt` that fail on every hosted run are another job.

## Constraints

A test must still fail when the rule it protects is broken: for each test you change, break the rule on purpose once, show the test red, and put the rule back. If a test measures time on a shared machine, measure the thing itself (a count of asks, of files opened, of steps) where the rule is about work done, and keep a time limit only where time is the rule. Never print a key, a token or the environment in a test: the logs are public.

## Skills to load

`diagnosing-bugs` for each cause. `tdd` if the product's code changes.

## Done when

On your branch, ten hosted runs of the workflow in a row (re-run the same commit: `gh run rerun <id>` or an empty commit) in which none of the four names is among the failures, and no name fails that does not fail on `main` (compare with the list of 17 the orchestrator keeps; ask for it in your report if you cannot read `D:\jf-r5\kit\base-main.txt`). For each changed test: the output of the run where the rule was broken on purpose and the test went red. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the cause is in the product's code (a real race, a real limit)
- a cause cannot be proven for one of the four after two rounds: say so, with what you ruled out; an honest "not found" is a result
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Worker, 16 December 2026, Opus 5.5 high. Hosted failures counted over the 24 runs of "Joyfillia on Windows" since 14 December in which the add-on's tests ran: cloud pack 8, stand 5, door hand-over 4, secret scan 3. Each cause below was proven on this computer, with probes kept outside the repository. **One of the four is in the product's code (cloud pack): the brief says stop there, so nothing is built until this is approved.**

**1. `test_cloud_pack` 2,000 files: a product defect, not a flake.**
- Hosted: `Refused: … took too long` (runs 49418861787, 49450501469, 49483629946). The whole part ran in 13.6 min, so the 30-minute `MOST_SECONDS` was not reached. The limit hit was `NET_SECONDS` (5 min), in `_net`.
- Proven here: the test alone takes 377 s. Profile: 282 s of it are 2,006 calls of `_read_plain` inside `_net`, about 140 ms per 17-byte file. Cause: `_read_plain` calls `opened.read(most + 1)`, and `_net` passes `MOST_BYTES` (500 MB), so Python makes a 500 MB buffer for every file. Measured `read(most+1)` on a 17-byte file: 0.7 ms at 64 KB, 16 ms at 25 MB, 122 ms at 500 MB.
- Effect for a person: a Workspace of about 2,000 or more small files is refused as "too slow" on an ordinary computer. The same pattern, smaller, is in `secretscan._read` (`room + 1`, up to 25 MB, about 16 ms a file), on the same path.
- Proposed (tier 2, product code, test first): one bounded reader, `read_at_most(opened, most)`, that reads 1 MiB pieces until the end of the file or `most + 1` bytes. It goes in `secretscan` (cloud_pack already imports it), and both `_read` and `_read_plain` use it. The rule stays the same (a file past `most` is still refused, never cut). The new test measures work, not time: with `tracemalloc`, reading a small file with `most` = 500 MB peaks under 2 MiB; it is red with today's code. The 2,000-file test is not changed and should then take about 1 minute here. Raise `VERSION` (177 on main today) and the pin: **the orchestrator gives the number.** `notes.py` (300 KB limit) and `plugin_shelf.py` have the same shape; not touched, named in the report.
- Break on purpose: put `read(most + 1)` back; the new test goes red.

**2. `test_door` hand-over: the test's fixed window.**
- Hosted: `assert still_running` fails with empty stderr: the churn child ended normally. It is told to run 60 s. The test sleeps 2 s, then does 2,000 hand-overs; here that is 16.6 s (8 ms each, mostly SQLite writes). On the hosted machine it passes 58 s. Not a product limit: a hand-over is rare in real use.
- Proposed (test only): the churn runs until the test closes its stdin (with a 15-minute safety stop). It prints one line after its first keep and forget, and the test waits for that line instead of `sleep(2)`. Same 2,000 hand-overs, and `still_running` keeps its meaning (the churn did not die). The check gets stronger, because the overlap is now proven rather than assumed.
- Break on purpose: locally make `for_secret_source` refuse while a `.door` file is in the folder; the test goes red.

**3. `test_stand` two gateways: the test does not wait for "their processes are gone".**
- Hosted: one of the first two folders still exists after the third gateway started. Proven here: when the test ends a gateway, its own child processes (`git.exe`, `python3.exe`, seen with their parent) still stand in its folder. `rmdir` fails with WinError 32 (in use) for 50 to 200 ms. Waiting on the real gateway's process handle is not enough (the first sweep still missed in 4 of 8 rounds). The product's one-shot sweep is right to leave a folder that is in use. On the hosted machine the children evidently live longer than the third gateway's start (not seen there; the logs hold only the assertion).
- Proposed (test only): after the `with` and before the third start, wait (bounded at 60 s) until nothing holds either folder. The check opens the folder with no sharing, through `ctypes`, on Windows only, and closes it again without removing it. Past 60 s it fails, saying the folder is still held. The sweep is still the only thing that removes the folders.
- Break on purpose: locally make `stand.sweep` skip removal; the test goes red.

**4. `test_secretscan` PDF read twice: a random key, not the machine.**
- Hosted: an extra `('pdf-words', False)` in `hex-last` (runs 49433784460, 49468230324) and `hex-first` (49483629946). Proven here over 800 random keys: 10 of 400 `hex-first` and 6 of 400 `hex-last` give it, on this computer, with no load.
- Mechanism: the wrong reading (ASCII85 of the hex digits) makes random bytes. Sometimes those bytes hold a string followed by `'`, the PDF's one-byte "show" operator, with odd bytes in it, and `_pdf_words` rightly asks. The product is behaving as designed: it asks about a page it cannot read, and the Owner can let it through.
- Proposed (test only): a fixed made-up key in the test, checked on both readings, with a comment saying why it is fixed. The equality `== {("key", True)}` stays exact.
- Break on purpose: locally keep only the first reading (`[:1]` in `_pdf_stream`); `hex-last` goes red.

**Order.** One commit per test: secretscan, door, stand, then the product fix and its test. Each file is run alone here, and each is broken once on purpose. Then push and run the hosted workflow 10 times on the same commit.

**Risks.** The stand wait needs `ctypes`, which is in the standard library. A hosted run can still show a fifth flake that none of these cover; it is reported, not chased. `psutil` was used only in a probe, never in a test.

**Surprising.** The `_gateway` helper reads the probe file as soon as it exists; once here it was still empty (`JSONDecodeError`). It is not one of the four, and it is out of scope; named for the orchestrator.

**Decisions for the orchestrator.** (a) Approve the product fix in `secretscan` and `cloud_pack`, and give the `VERSION` number. (b) Approve the three test-only fixes.

## Report

- **Built:** one bounded reader, `secretscan.read_at_most` (1 MiB pieces, the same bytes as `read(most + 1)`), used by `secretscan._read` and `cloud_pack._read_plain`; `VERSION` 180, pin moved. Test-only: the PDF test uses a fixed made-up key; the door's churn runs until it is told to stop (and is reaped in a finally); the two-gateway test waits until no program holds the ended folders (60 s, then fails naming holders); the stand probe writes its file beside and renames it whole.
- **For the person (known issues):** a Workspace of about 2,000 or more small files was refused as "took too long" when packed for the cloud computer: each file's last check made a 500 MB buffer.
- **Commands run (here, one file at a time):** `test_secretscan.py` 355 passed, 8 skipped; `test_cloud_pack.py` 141 passed, 6 skipped (the unchanged 2,000-file test: 50.4 s, was 377 s); `test_tool_lines.py` 522 passed, 1 skipped; `test_stand.py` 27 passed, 1 skipped; door test 1 passed (18.1 s); ruff check: all passed on every touched file; the engine check prints nothing.
- **Red before the fix (today's code):** `assert 524421106 < 2097152` (cloud pack net read), `assert 26347434 < 2097152` (key check read).
- **Broken on purpose, then put back:** PDF test, only the first reading kept: `FAILED …[hex-last]`, 1 failed, 1 passed. Door, the hand-over refuses while a `.door` file is there: `VaultRefused`, 1 failed. Two gateways, the sweep removes nothing: `AssertionError: assert (not True)`, 1 failed. Probe file, the old write with a 1 s gap: `JSONDecodeError: Expecting value`, 1 failed; the new write with the same gap: 1 passed. Reader, back to one `read(most + 1)`: both memory tests red (the figures above). The growing-file test is red under it too, but only because the test's wrapper grows the file between calls.
- **Files changed:** `addon/joybot/{secretscan,cloud_pack}.py`, `VERSION`; `tests/test_{secretscan,cloud_pack,door,stand,tool_lines}.py`.
- **The standard:** owner of the read: `secretscan` (what a check reads), with `cloud_pack` calling it rather than holding its own copy. Today: four causes removed, not hidden. Next change: easier, because the read and its limit live in one place.
- **Branch and commit:** `room/340-the-four-hosted-tests-that-come-and-xnfp`. Product fix with its tests alone in `311aeadc962`; test-only fixes in `1aefba539f3` (PDF), `7c9eb811d18` (door), `a3318f275a4` (stand wait), `55859a8fd38` (probe file). Pushed.
- **Not done:** "Done when", ten hosted runs. **Blocked:** every run of the repository, `main` included, has ended in `startup_failure` with no job started since 15 December 17:48 (latest: 49607045360 on this branch). Actions is enabled. A spending limit or payment block is likely but unverified: the billing API needs a scope this login lacks. This needs the Owner. The tests have not run on the hosted machine.
- **Surprising:** `ruff format --check` already fails on `test_secretscan.py` and `test_door.py` on `main` (older lines); not reformatted here. `notes.py` (300 KB) and `plugin_shelf.py` read the same way; not touched.
- **Next change:** a review of `311aeadc962` by another model (tier 3). Debt: none added.

## Verification

Run by the orchestrator, 16 December 2026, on this computer.

- **The touched test files** (`test_secretscan.py`, `test_cloud_pack.py`, `test_door.py`, `test_stand.py`, `test_tool_lines.py`) in a clean checkout of the branch merged with `main`: **1,067 passed, 16 skipped** in 8 minutes 1 second (the 2,000-file test is in it; before the fix that test alone took over 6 minutes on the builder's run). The engine-untouched diff printed nothing.
- **The product diff, read by me** (a model that did not build it; 20 lines): `secretscan.read_at_most(opened, most)` reads in pieces of 1 MiB until `most + 1` bytes or the file's end, so it hands back what `read(most + 1)` handed back; both callers keep their own open, their checks of the file's identity and their "past the limit: refused whole" line. No limit changed. No new door, no new input from outside.
- **The test diffs, read by me:** no skip, no retry, no longer limit; the door still does 2,000 hand-overs; the stand's wait fails with program names only; the fixed key is plainly made up. The builder's "rule broken on purpose, test red" outputs are its claim; not re-run by me.
- **"Done when" is NOT met:** ten hosted runs in a row. The hosted machine starts no job: GitHub answers "your account is locked due to a billing issue" (run 49609822408; [known issues](../known-issues.md)). **Hosted: not run.**
- **Decision:** merged into `main` as VERSION 180 all the same, because the product fix removes a fault a person meets (a Workspace of about 2,000 small files refused by the cloud pack) and the test changes cannot make the product worse. The brief stays **open** on the board until the ten runs are seen; if one of the four names shows again, it comes back.

Score: (when the ten hosted runs are in)

