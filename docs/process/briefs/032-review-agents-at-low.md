# 032: security review of 031, an Agent on a key runs its commands at Low

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Windows integrity levels, the guard's view of a command, tools turned off
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 031's code before it reaches `main`. Look for any way a key Agent, its command, a Task's text or a file makes Joyfillia:

- run a key Agent's command at a level above Low, or write the data folder (store, Budgets, spend, Approvals), the engine's control pipe, or read the dashboard's token
- judge something other than what the Agent typed: the guard must judge the original command, never Joyfillia's wrapper. Can an Agent forge or reuse the note that maps a wrapper to its original, or type a wrapper itself to be judged as something else?
- wrap a command twice, or not at all
- leave `execute_code`, `browser_exec` or `computer_use` reachable for a key Agent
- turn the Low launcher off without the Owner (the off file `joybot-low-off` in the data folder)
- set git's `safe.directory` to `*`, or otherwise loosen git's protections, for an Agent's command
- label a folder the Owner did not choose, or leave a Low label behind
- copy anything into Joyfillia's Git copy that is not Git's own

The work is on the local branch `room/030-shut-the-store-to-agents-investigati-pcad` (031's commits after `306587ec2e`, report at its head, in the shared repository). Read it with git (`git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/030-shut-the-store-to-agents.md` (the approach) and `031-agents-on-a-key-run-at-low.md` (the brief and report) on that branch
- `docs/decisions/ledger.md`, 22 November 2026: the Owner's ruling on 030
- The add-on's `low.py`, the middleware and `guard.py` changes, `install.py` (the Git copy)
- Read only, never edit: `agent/tool_executor.py`, around `_run_agent_tool_execution_middleware`, and how the engine registers a middleware

## In scope

"Report" in this file. Trials in throwaway folders under `%TEMP%`, removed after, with every label put back.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything. The data folder is never read, copied, printed or labelled (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real app.

## Constraints

Check each of these by name:

- **The level:** a command started through the launcher is at Low (S-1-16-4096); its children too; an elevated parent.
- **What Low cannot do:** write a stand-in data folder by `sqlite3`, `python -c`, PowerShell, move, delete; open the engine's pipe; read another process's memory.
- **What Low can do:** the stand-in Workspace and copies, git, Python, Node, pnpm.
- **The guard's view:** the wrapper-to-original note: where it lives, who can write it, a forged or reused one, a wrapper the Agent types; a hold (a write outside the Workspace, a send) still held through the real middleware order.
- **Double wrap:** two registrations of the middleware.
- **The three tools:** off for key Agents, on for plan Agents as before.
- **The off file:** who can create it; an Agent at Low cannot; an Agent at the normal level through another tool cannot (the three tools are off).
- **git:** `safe.directory`, hooks, `core.fsmonitor` at Low; the history guard still holds.
- **Labels:** only on a Workspace the Owner chose; undone.
- **The Git copy:** only Git's own folders; where it lives; whether an Agent at Low can change it.
- **Secrets:** none in logs, errors, tests; a test that keeps the environment.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first. Each finding gives:

- where it is (file and line)
- what goes wrong
- how it was shown (a trial that was run, or a reading, said which)
- how sure you are

Then a table with one row per heading in "Constraints", saying what was found or "none found". Then a one-line verdict: block, should-fix, or pass.

## Stop and report if

- the same error or failed check comes a second time
- a step would touch a real folder's permissions or labels
- something outside the scope must be touched
- a secret or a permission is needed

## Report

Reviewed `room/030-shut-the-store-to-agents-investigati-pcad` at `f6b695452d` (code the same as `4bc3e9300f`; the head only adds 031's report). Changed files: `low.py`, `guard.py`, `install.py`, `dashboard/plugin_api.py`, `VERSION`, two test files. Ran, single files in a temporary copy of that commit: `test_low` 38 passed, `test_low_api` 4, `test_register` 16 (`test_guard` not run). Trials in `%TEMP%\jf032-trial`, a throwaway server on port 9871 with a throwaway home; all removed (folders, worktree, server, BITS jobs). The data folder and the real app were not touched.

### Findings, most serious first

1. **A Low program can read the dashboard's token from `GET /`, and with it call every route of Joyfillia's own API.** Blocks.
   - Where: `hermes_cli/web_server_dashboard.py:128-146` (the token is served at `/` unless gated or withheld; its own comment calls it "readable by any loopback peer"), `plugin_api.py` (51 mutating routes, none with a check of its own), `plugin_api.py:139-150, 286-297, 327-350`, `low.py:270-298`.
   - What goes wrong: from a Low process the token gives full API access. That means `PUT /budgets` (`:601`), answering Approvals, and `POST /workspaces` with any `folder`: `label_low` then labels that folder Low (only the data folder, home itself, the Git copy, drives and Windows folders are refused). A folder under home that something runs at the normal level (the Startup folder) becomes writable at Low. Every other file-system shut in 031 is then beside the point.
   - Shown: **trial, on a throwaway `hermes serve`.** From a launcher-started Low process (`C:\Python314`), `GET /` gave a 43-character token; `/api/config` and `/api/env` went from 401 without it to 200 with it. **Reading, not run:** that Joyfillia's routes accept the same token (the add-on was not installed in the throwaway), and that the real app's backend does not withhold it. 031's report says the token at `/` was "not checked"; the brief's goal names it.
   - Sure: certain for the engine; likely for the real app (its desktop reads the token the same way, per the code comment).

2. **A file a Low program plants in the Workspace can be run at the normal level by the engine's own helpers.** Should fix; blocks if finding 1 is closed and this is not.
   - Where: `tools/file_operations_lint.py:174-195` (`npx tsc`, rustfmt, language servers run the Workspace's own toolchain in a "trusted" Workspace: the session's git worktree, `agent/lsp/workspace.py:186`); the engine's `cli-config.yaml.example:610-618` says so.
   - What goes wrong: a Low command writes `node_modules/.bin/tsc.cmd` (or a `.venv` python, `rust-toolchain.toml`); a later `write_file` of a `.ts` file by the same Agent makes the engine run it at the normal level, where the data folder is writable.
   - Shown: **trial for the primitive only.** Written at Low into a stand-in Workspace (a git repo), `npx tsc --noEmit x.ts` run from my normal-level shell executed it at `High Mandatory Level`. **Not shown end to end:** through the engine's `ShellFileOperations.write_file` the shell linter was skipped ("LSP server handles .ts") in this setup, and the language server could not be installed, so the engine's own run of the planted file was not reproduced. (A first run of mine looked like a hit and was not: the file came from my own manual `npx`.)
   - Sure: certain that Low can plant it; unsure that the engine runs it without a language server present.

3. **`browser_cdp` is not turned off for key Agents.** Should fix.
   - Where: `low.py:36` (`SHUT_TOOLS` names three tools); `tools/browser_cdp_tool.py` is a raw CDP passthrough (`Browser.setDownloadBehavior` plus a download writes a file anywhere at the browser's level), available whenever a CDP endpoint is configured.
   - Shown: reading only (no browser run). Sure: likely.

4. **Everything the guard holds for a wrapped command depends on one note hitting.** Should fix (small).
   - Where: `guard.py:754-760` (`before_tool` judges the typed command), but `_tool_fallback` (`guard.py` ~1290, when `before_tool` fails) and every other hook still read the wrapper.
   - What goes wrong: **trial:** `classify("terminal", wrapper)` returns None for a wrapper of `curl -X POST …` (a plain one returns a Web send). So if the note misses (another hook changing the string) or `before_tool` fails, a wrapped send or outside write is not held.
   - Sure: likely, small reach (needs a failure).

5. **A wrapper the Agent types itself hides a command from the guard.** Note.
   - Where: `low.py:127-146`, `guard.py:787-801`. **Trial:** a typed `# list files` + `JOYFILLIA_COMMAND_B64=<send> python -I …/low.py` classifies as None. This is the same result as the existing `echo <b64> | base64 -d | sh`, so no new class; but 031 puts a decoder at a known path. The wrapper is started at Low as typed, once (read and tested by 031).

6. **Smaller.**
   - `low.py:164`: any "readonly database" in output adds the ask-the-Owner words, even for the Agent's own sqlite file.
   - A Workspace the Owner picks that holds the engine's checkout (or a venv the engine runs) lets Low edit code that runs at the normal level.
   - In an Administrator-owned Workspace git needs `safe.directory`; Joyfillia sets none, but Agents type `-c safe.directory=*` themselves (031's report).

### By heading in "Constraints"

| Heading | Found |
|---|---|
| The level | Trial: launcher child at `S-1-16-4096`, 1 privilege enabled, Administrators deny-only, from an elevated parent (tests also pass). None found. |
| What Low cannot do | Trial: `Set-Content`, new file, the off file in an unlabelled stand-in data folder all refused; junction and hard link to it refused; WMI process create, scheduled-task cmdlets and COM, `reg add HKCU…\Run` refused. BITS jobs can be created at Low (owner MIC Low); a notify command did not run in 40 s. `explorer.exe <file>` ran nothing. Not rerun: the engine's pipe and process memory (030's trials); my Startup-folder write test was malformed. **But** findings 1 and 2 give a Low program a way around the shut. |
| What Low can do | Trial: wrote in the labelled stand-in Workspace; 031's report covers git, Python, Node, pnpm. None found. |
| The guard's view | Findings 4 and 5. Order read in `tool_executor.py:754-830` (middleware first, hook after on the wrapper); a note cannot be forged without the in-flight wrapper's uuid, and an equal string runs the same command. |
| Double wrap | None found: the chain runs the middleware twice, the second sees `made_here` (`middleware.py:162-216` read; `test_low` passes). |
| The three tools | Three are blocked for key Agents, plan Agents as before (read; tests pass). `browser_cdp` is left open: finding 3. |
| The off file | Low cannot create it (trial). A normal-level file tool needs a held Approval; the hold fails open if the store cannot be read (`guard.py:725-730`, existing). None new. |
| git | No `safe.directory`, hooks or `fsmonitor` set by the code. The add-on's and the engine's automatic git calls are hardened (`history.py:84-92`, `noninteractive_repo_git_env`), read only. See smaller finding 3. |
| Labels | Only on create or re-choose; undone on change of folder; no delete exists. But the API takes any folder and, with finding 1, a Low program can call it. |
| The Git copy | `low.py:47,199-225`: only `bin cmd etc mingw64 usr`, at `%LOCALAPPDATA%\Joyfillia\shell` (normal level; Low cannot write it); swapped in whole. None found. |
| Secrets | None in the code; `test_low.py` builds `dict(os.environ…)` for children and prints none. None found. |

**Verdict: block.** Finding 1 defeats the goal on a backend that serves its token at `/`; close it (or prove the real app withholds it) before merging.

## Verification

(The orchestrator writes this.)
