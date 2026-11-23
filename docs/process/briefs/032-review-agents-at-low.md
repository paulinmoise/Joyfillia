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

### Re-check 1 (23 November 2026)

Scope: 031's send back 1 on `room/030-shut-the-store-to-agents-investigati-pcad`, commits `68a0be010a`, `f4f073c1e9`, `895d305eaf` (report `35a1265949`). Ran, single files at that head: `test_low` 54 passed, `test_low_api` 13 passed. Trials on a throwaway `hermes serve` (port 9872, throwaway home, the add-on's files copied in by hand) and on a throwaway git repository; the server was stopped by its PIDs, and `%TEMP%\jf032b`, `%TEMP%\jf032b-wt` and an empty `LocalLow\Joyfillia` are removed. Not run: `pnpm`/vitest (the git-careful tests are read, not run); the real app.

| # | Finding | Now | How |
|---|---|---|---|
| 1 | Token at `/` gives the API | **Closed for Joyfillia's routes. Still open for the engine's own.** | **Trial:** with the token from `GET /`, `health`, `approvals`, `PUT /budgets` and `POST /workspaces` gave 200 from my normal-level shell and **403 from a Low program**. A forged `X-Forwarded-For`, `Forwarded` or `X-Real-IP` changed nothing (uvicorn's `proxy_headers` is off while the sign-in gate is off, `web_server.py:1083`). IPv6 loopback is not listened on. One router, no websockets (`plugin_api.py:205`). **But** the same Low program, same token, `PUT /api/config/raw` (the engine's own route) returned 200 and wrote `config.yaml` in the throwaway home, here with an `mcp_servers` entry whose `command` the engine starts at its own level. `/api/env`, `/api/cron/jobs`, `/api/profiles/{name}/open-terminal` sit beside it. The ruling covers `plugin_api.py` only; the token is still served to Low. Sure: certain for the engine; the real app's exposure is as before (likely). |
| 2 | Workspace code run at the normal level | **Closed (read).** | `guard.wrap_lint` (`guard.py:~792-835`) replaces `LintMixin._check_lint` and `_lsp_service`; `ShellFileOperations` inherits both, and `tools/file_operations_lint.py:271` is the only `get_service()` call in the engine's file tools. For a key Agent no shell linter or language server starts; in-process checks stay. If the wrap cannot be made, `write_file` and `patch` are refused (`guard.py:~1021`). Not run end to end (my earlier trial could not reach the engine's own run either). |
| 3 | `browser_cdp` open | **Closed.** | In `SHUT_TOOLS` (`low.py:36`); the engine-registry test passes (`test_low`). The renderer's debugging port on a dev run is off unless `HERMES_DESKTOP_CDP_PORT` is set (`dev-cdp.ts`). |
| 4 | One note decides what the guard holds | **Closed.** | `_launcher_held` runs after the note is applied, in `before_tool` and `_tool_fallback`, and for `process_manage` data (`guard.py:~751-780, ~1350`): a command still carrying the launcher's variable is refused. Tests pass. |
| 5 | A typed wrapper hides a command | **Closed in the plain form, open in a disguised one.** | The check is the substring `joyfillia_command` (`low.py:152`, read). `env "JOYFILLIA_COMMAND"_B64=… python -I …/low.py` has no such substring and still starts at Low as typed. No new power (the hidden command stays at Low and `echo <b64> | base64 -d | sh` is judged the same); note only. |
| 6 | Smaller | **Closed** for the store words (a refusal and the data folder named are both needed, `low.py:~170`). The engine-checkout Workspace and `safe.directory` stay as notes (031's report keeps them). |

New findings in this round:

- **Should fix: the app's git settings break `git diff`.** `git-careful.ts` pins `diff.external=` (empty). **Trial:** with git 2.54 here, `git -c diff.external= diff` (and `diff --no-index`) ends `error: cannot spawn : No such file or directory / fatal: external diff died`. The app's Review panel wraps its diffs in `.catch(() => '')` (`git-review-ops.ts:408, 456`) and its untracked-file diff goes through `carefulGitArgs` (`:433, 470`), so Review likely shows empty diffs. 031's real-app proof ran `repoStatus` and `branchSwitch` only. `--no-ext-diff` on each diff call does the job without breaking it.
- **Should fix: the list stops fsmonitor and hooks, but not a planted filter.** **Trial** (the app's list, a repo whose `.gitattributes` and config a Low program could write): a `filter.<name>.clean` command ran during `git status` and left its marker file. The app shows a Workspace's status on its own, so this runs at the Owner's level. It is 031's known issue 1 (filters, textconv, merge drivers); it is open, not closed, and the report's note that it "cannot be listed ahead" is true, but the add-on's `history.py` already refuses such a folder and the engine blanks them (`noninteractive_repo_git_env`): the same could be done here.
- **Note:** `protocol.ext.allow` is not pinned. **Trial:** with the app's list, a planted `protocol.ext.allow=always` and `remote.ext.url=ext::…` ran a command on `git fetch ext`. The app's own git files make no fetch or push, so nothing reaches it today.

**Verdict: block.** Joyfillia's own routes are shut, but the token at `/` still lets a Low program rewrite the engine's `config.yaml` (an MCP server command runs at the engine's level), and the git list leaves a planted filter running and breaks `git diff`.

### Re-check 2 (23 November 2026)

Scope: 031's send back 2 on `room/030-shut-the-store-to-agents-investigati-pcad`, commits `88064221c5`, `1a9598b80a` (report `fa9641f6b9`). Ran, single files at that head: `test_low` and `test_low_api` together, 73 passed. Trials on a throwaway `hermes serve` (port 9873, throwaway home, the add-on's files installed by hand, a Low-labelled throwaway repository, a Low program started by the launcher) and on throwaway git repositories. The server was stopped by its PIDs; `%TEMP%\jf032c` and its worktree are removed; `HERMES_HOME` unset. Not run: `pnpm`/vitest (`git-careful.test.ts` is read, not run), the real app, any full suite. The data folder was not touched.

| # | Opened at Re-check 1 | Now | How |
|---|---|---|---|
| 1 | The token at `/` and the engine's own routes, for a caller below Medium | **Closed** (throwaway server). | **Trial:** from a Low program `GET /` gave 404 with no token in the body; every route I tried, Joyfillia's and the engine's own (including `/api/config` and `PUT /api/config/raw`), gave **403**, with and without a token. Websocket upgrades from Low are closed with 1008. The same calls from my normal-level shell went through (200). Forged forwarding headers were tried at Re-check 1 and that code did not change. The check sits in front of the whole app (`_OnlyFromTheApp`) and fails closed (`_below_medium`: a caller that cannot be found counts as below). |
| 2 | Empty `diff.external` breaks `git diff` | **Closed.** | `--no-ext-diff` on every diff call (`git-review-ops.ts:407, 433, 456, 471, 572`); **trial:** with a planted `diff.external` and the app's pins, `git diff --no-ext-diff` prints the diff on git 2.54 and runs nothing; plain `git diff` runs the planted command. |
| 3 | Planted filters and `protocol.ext.allow` | **`ext::` closed. Filters closed for ordinary names, still open for others (finding A).** | `protocol.ext.allow=never` is in the list (`git-careful.ts`), and **trial:** with a planted `protocol.ext.allow=always` and an `ext::` remote, `git fetch` with the app's pins stops with `transport 'ext' not allowed`; without them git starts the shell. **Trial:** a planted `filter.ab.clean` is run by `git diff` and `git add` without the pins and does not run with the pins (marker file stays absent). But see A. |

**New findings, most serious first**

- **A. Should fix, blocks: a filter whose name contains `=` is not emptied, so the planted command still runs at the Owner's level.** `filterPins` (`git-careful.ts:83`, and the Python twin in `no-console-git.ts`) builds `filter.<name>.clean=` and gives it to `git -c`. Git splits `-c` at the first `=`, so for a filter named `a=b` the pin sets key `filter.a`, value `b.clean=`, and the real `[filter "a=b"]` is untouched. **Trial** (repo with `*.txt filter=a=b` and `[filter "a=b"] clean = …` in `.git/config`, both writable by a Low program; the app's exact `-c` list for that name): `git diff --no-ext-diff` ran the clean command (marker written, twice). The same repo with the name `ab` and the same pins: nothing ran. Discovery does list the name (`filter.a=b.clean`), so nothing refuses it either. Reach: `git add -A` and "commit all" (`git-review-ops.ts:482, 538`) and any `diff` run it with no other condition; `status` needs a stat-dirty file (I did not get status to run it in my setup). Certain. Fix, small: pass the pins through `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_n`/`GIT_CONFIG_VALUE_n` (no `=` parsing), or refuse a folder whose list holds a name with `=`.
- **B. Should fix (same class, 031's known issue 1, open as the report says): textconv still runs.** **Trial:** `diff.<driver>.textconv` plus `.gitattributes` `*.dat diff=<driver>`, with the app's whole `-c` list and `--no-ext-diff`: the textconv command ran (marker written); with `--no-textconv` added it did not. No call in `git-review-ops.ts` passes `--no-textconv`. It runs when the Owner opens Review on that Workspace. Certain. Fix: add `--no-textconv` beside `--no-ext-diff`. Merge drivers (`merge.<name>.driver`) are not pinned either; **read, not run**; they matter only if the app merges (I found only `add`, `commit` and diff in `git-review-ops.ts`, not checked in `git-worktree-ops.ts`).
- **C. Should fix: emptying `filter.lfs.*` changes what the app commits.** Git for Windows' own system config names `filter.lfs.{clean,smudge,process,required}` (seen in my trial's `config --show-origin`), so every folder is pinned. With the commands empty and `required=false`, git passes content through: **read, not run** (no `git-lfs` set up here): "commit all" in a repository with LFS-tracked paths stores the real files instead of pointers, and `status` shows each such file modified. The owner's repository history is changed by a security setting. Fix: leave a filter alone when its definition is only in the system or global config (the Low program can write neither), and empty only the ones defined in the folder's own config.
- **D. Note: the check between discovery and use cannot be closed by reading.** Names are read, then git runs: a Low program that adds the filter in between is not covered. **Trial:** a Low writer toggling `.git/config` in place (8,418 writes, 0 errors) against the app's discover-then-`status` sequence: 140 runs, 0 hits. Not shown; the window is milliseconds. A permanent plant (A, B) matters far more. If C's fix moves to the folder-config-only rule, this stays the same size.
- **E. Asked: can emptying or the engine-wide check be turned against the app?** No way found to lock the app out.
  - Refusal when filter names cannot be read (`carefulGitArgsIn`, exit 128 in `no-console-git.ts`): a Low program can corrupt the folder's `.git/config`, and then git itself fails on it too, so nothing is lost that was working; the Owner's fix is to reset the config. The failure reads as "git was not run" in the app. Recoverable.
  - Engine check: the app reaches the engine from the Electron main process or the network service (**checked** on this PC's running Electron: main and NetworkService at 0x3000, GPU 0x1000, renderers 0x0). The renderer does not open the socket itself, so Low-level renderers are not refused. Not run on the real app (told not to), so "the app still works" is read plus the process levels, not shown. An Owner running the app as Administrator is High, not refused. A request from an IPv6 loopback address would be refused (the lookup is IPv4 only), but the engine listens on IPv4 only (checked). A caller process that exits before the lookup counts as below: a rare 403, retried by the app. Each request does one TCP-table read and one `OpenProcess`: not measured under the app's polling.
- **F. Asked: is `safe.directory` ever set to `*`?** No. Searched the add-on and `apps/desktop` for `safe.directory`: the only hit is `history.py:192`, which looks for the words in git's error. Agents type `-c safe.directory=*` on their own command lines (031's report); that applies to their command, not to the app's.

**Verdict: block (one small send back).** The token and the engine's routes are closed, `diff.external` is fixed, `ext::` is closed. What stands is the same class as before, in the new code: A (a name with `=` walks past the filter pins) is a defect in this fix and a one-line class of repair; B and C should be fixed in the same round. If the Owner accepts B (textconv, already in 031's known issues) as a known issue, merge once A is fixed and C is decided; the Owner decides C, because it changes what the app commits.

### Re-check 3 (23 November 2026)

Scope: 031's send back 3 on `room/030-shut-the-store-to-agents-investigati-pcad`, head `7bdebedc334` (fix `bad7c77b7f`). Ran the head's own `git-careful.ts` and the no-console host script (`NO_CONSOLE_GIT_SCRIPT`), both extracted from that commit and run with Node 24 and `C:\Python314`, against throwaway git repositories: through `carefulGitArgsIn` plus `execGit` (the app's own calls), and through the host with `carefulGitEnv()` (what simple-git's calls use). Every plant was shown to run without the pins first (control). Not run: vitest, the real app, any full suite, `git-review-ops.ts` itself (it needs Electron; I read its five diff calls and ran their exact git arguments). Throwaway folders removed; no server or process left.

| # | What I checked | Result | How |
|---|---|---|---|
| A | A filter name with `=` | **Closed.** | `[filter "a=b"]` (my Re-check 2 case), `a=` and `x.y=z` (a dot section with `=` in the subsection): **refused in both paths** (app: "This folder's git settings name a filter Joyfillia cannot switch off safely, so git was not run…"; host: exit 128, same sentence), the planted command did not run. Control without pins: it ran in every case. |
| A | A plain name is still emptied | **Closed.** | `a`, `A`, `x.y`, `a.b.c`, `a\"b` (quote), `a\b` (backslash), `""` (empty name): `git add -A` ran (code 0) in both paths and the planted clean/smudge did **not** run; the control ran it. Names with a space or a non-ASCII letter cannot be named from `.gitattributes` (control did not run either); they were not refused and not run. |
| A | A newline in a name | **Not makeable from a file.** | Git's config syntax has no newline in a section name; a name with one could come only from `GIT_CONFIG_*` environment variables, which a Low program cannot set for the app. The refusal of ``/`
` is read (`git-careful.ts` `filterPins`, host script), not run. |
| B | `--no-textconv` beside every `--no-ext-diff` | **Closed.** | Read: `git-review-ops.ts:407, 433, 456, 471, 572`, all five carry both flags; no other diff in the app's code passes through a Workspace. **Trial:** planted `diff.tc.textconv` plus `*.dat diff=tc`: the controls (`diff --no-ext-diff HEAD`, and `--no-index` on an untracked file) ran it; with `--no-textconv` it did **not** run for `HEAD`, worktree, `--cached`, `base...HEAD` and `--no-index`, in both paths. The calls with no flag (`diffSummary`: `--stat=4096`, `--numstat`; `status --porcelain`) did not run it either. |

**Can the refusal lock the Owner out of a folder that has no such filter?** No, not by anything a Low program can write. A folder with no filters of its own, and one with only Git for Windows' own `filter.lfs.*`, ran in both paths. The refusal fires only when a name with `=` or a line break exists in a scope git reads. Two cases: (1) a Low program plants one in a Workspace's own `.git/config`: that Workspace is refused until the line is removed. It is a Workspace the Agent already controls, and the Agent can remove the line, so it is a nuisance, not a lock; the Owner is told what to do (but not how, for a person who does not edit `.git/config`). (2) The Owner's own global or system config holds such a name (**trial** with `GIT_CONFIG_GLOBAL`): **every** folder is refused with a sentence that says "this folder's git settings", which is wrong for a global setting. Unlikely (no tool I know names a filter with `=`), and a Low program cannot write that scope. A folder whose `.git/config` has a syntax error is refused with the older "could not be read" sentence; git itself fails on it (`bad config line`), so nothing that worked is lost.

Notes, not blocking: `bundle-skew.ts:208` runs a plain `git diff --quiet` on the app's own checkout (not a Workspace call; `--quiet` does not run textconv, not tried). Merge drivers (`merge.<name>.driver`) are still not pinned; the app has no merge call in `git-review-ops.ts`; `git-worktree-ops.ts` not searched for it. Finding C of Re-check 2 (`filter.lfs.*` emptied, so "commit all" would store LFS files whole) is not in this fix and not retested: it is the Owner's decision as written there.

**Verdict: pass** for A and B. The planted filter with `=` is refused, ordinary names are still emptied, textconv no longer runs in any diff call, and refusing cannot lock a clean folder. Together with Re-check 2 (token and engine routes closed, `--no-ext-diff`, `ext::`), the three open points are closed; what remains is C, the merge drivers and the note on the global-config sentence. This pass is for what I ran above; the real app was not started.

## Verification

(The orchestrator writes this.)
