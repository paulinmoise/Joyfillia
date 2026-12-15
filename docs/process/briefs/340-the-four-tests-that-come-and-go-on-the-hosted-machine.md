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

## Report

## Verification

## Score
