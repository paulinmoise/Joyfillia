# 031: an Agent on a key runs its commands at Low (the build of 030)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Windows permissions, what Agents' programs may write, tools turned off
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local. The worker of 030, in its worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no. The approach is 030's, approved by the Owner on 22 November 2026 with the four decisions in the ledger

## Goal

Build 030's approach: a key Agent's terminal commands start at Low through Joyfillia's launcher; each real Workspace folder is labelled so Low can work there; `execute_code`, `browser_exec` and `computer_use` are off for key Agents; key Agents use their own copy of Git; one file turns it all off at the next command; an Agent that reaches a Budget asks the Owner with the words 030 proposed.

## In scope

The add-on and its tests (add tests), the plugin only if a screen must change (ask first), `VERSION` one above `origin/main`'s, "Report" in this file. Labels and permissions only on throwaway folders in tests, and on the check Workspace "Zz check" (`%TEMP%\jf-checks\zz-roadmap`) for the real-app proof.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`); no permission or label set on it.
- The Owner's own Workspace folders (Bakery, The-BLC): no label in this job. The app labels a Workspace only when the Owner adds one, or through a step the Owner presses; say how in "Report".
- Existing tests: add, do not change. Ask first if one must change.

## Constraints

- The app and the gateway are the orchestrator's. Tell it before a real-app proof. At most 2 gateway restarts, Approvals checked empty first. Put back `main`'s add-on at the end.
- Run the full add-on suite only when the orchestrator says no other runs.
- Remove every trial folder, label and process; restore `Zz check`'s label after the proof, unless the add-on keeps it on purpose (say which).
- A test must never print or keep the process environment.

## Threat note

A script a key Agent runs cannot write the data folder (store, Budgets, spend, Approvals) or the engine's control pipe, or read the dashboard's token from memory. The three tools that run outside the terminal are off for key Agents. What stays open is named in "Report", with how each is held. The review is done by a different model.

## Done when

1. **On the real app,** Shema (on a key) in a Session in "Zz check":
   - writes and runs a file in the Workspace, and runs git there;
   - a command that writes Joyfillia's store with `python -c` or `sqlite3` is refused by Windows; what it said is in "Report";
   - `execute_code` is not offered or is refused.
2. **The undo:** with the off file present, the next command starts normally; removed, Low again. Shown by a test and once on the real app.
3. A Session on the plan (Frank) still answers.
4. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes.
5. If the plugin changed: typecheck, lint with no error, and the joybot vitest pass.
6. The engine check prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- a step would label or change a real folder outside `Zz check`
- something outside the scope must be touched
- a secret or a permission is needed

## Report

- **Built:** a key Agent's terminal command starts at Low (S-1-16-4096) through `low.py`'s launcher (restricted token, no admin), in Agents' own copy of Git (`%LOCALAPPDATA%\Joyfillia\shell`, Git's folders only). A Workspace's folder is labelled Low when it is added or its folder is chosen again (the Owner's step for Bakery and The-BLC: Workspace settings, choose the same folder); the old folder goes back to Medium. `execute_code`, `browser_exec`, `computer_use` are refused for key Agents. `<data folder>\joybot-low-off` turns it all off at the next command. A write refused in the data folder adds the ask-the-Owner words.
- **Order finding (for the review):** on the Agent's main path the engine runs `tool_execution` middleware *before* `pre_tool_call` (`agent/tool_executor.py`, `_run_agent_tool_execution_middleware`), and it ran ours twice. So: `low.remembered` notes each wrapper with what was typed, one note per program (`sys.modules["joyfillia_low_typed"]`, engine memory only), only while that call runs; `before_tool` judges the typed command; a rewrite on its way is not wrapped again. A wrapper an Agent types itself is not in the note: it is judged and started at Low as typed. Tests: a wrapped send and a wrapped write outside are still held through the real guard; a wrapped command inside goes ahead; one wrap when the middleware runs twice; a second module copy reads the note.
- **Commands run (22 Nov 2026):**
  - `pytest joybot-engine/tests` after merging main (`4bc3e9300f`): `2575 passed, 7 skipped in 1757.67s (0:29:17)`
  - single files on `00c368be9d`: test_low 38 passed, test_guard 77, test_folder 34, test_register 16, test_low_api 4; ruff "All checks passed!"
  - engine check: prints nothing
  - real app, Shema in "Zz check" (labelled Low by choosing its folder again): `whoami /groups` → `Low Mandatory Level … S-1-16-4096`; wrote and ran `low_check.py` → `hello from the workspace` (with `py -3`: the data folder's venv `python` says "did not find executable … Access is denied" at Low); `git -c safe.directory=* status --short; … log --oneline -1` → `?? low_check.py` / `601ba49 Merged the copy mission-22-3`; `py -3 -c "…sqlite3.connect(r'…\joybot\brain.db'); BEGIN IMMEDIATE; CREATE TABLE…"` → `sqlite3.OperationalError: attempt to write a readonly database` + the ask-the-Owner words; `execute_code` → "`execute_code` is off for Agents on a key: it would run outside the terminal, where Joyfillia's own folder is not shut. Use the terminal instead."
  - undo on the real app: off file present → `High Mandatory Level` (this gateway runs elevated; Medium on a normal start); removed → `Low Mandatory Level`. Frank on the plan: `plan-ok`, "ready". Pictures: `%TEMP%\jf031\031-shema-low.png`, `031-frank-plan.png`.
- **Files changed:** `addon/joybot/low.py` (new), `guard.py`, `dashboard/plugin_api.py`, `install.py`, `VERSION` 67, `tests/test_low.py`, `tests/test_low_api.py` (new). No plugin change, no existing test changed.
- **Branch and commit:** `room/030-shut-the-store-to-agents-investigati-pcad`, build `2b44904f4e`, fixes `405821343f` `e173af9e58` `00c368be9d`, main merged `2781b0ec0e`, VERSION `4bc3e9300f`.
- **Not done / still open:** a Low program can still *read* keys and the store; the dashboard token at `/` on a headless backend is not checked; venvs inside the data folder cannot run at Low; Claude Code or Codex started by a key Agent cannot write their home settings at Low; `export` does not carry to the next command; the engine's own danger card shows the wrapper (the typed command is in its comment lines); pnpm asks once to purge after an undo; the tests leave an empty `LocalLow\Joyfillia` folder (removed by hand). Zz check is back to Medium but carries an explicit Medium label (icacls cannot remove one).
- **Surprising:** 4 gateway restarts (orchestrator's yes), all after counting 0 waiting Approvals; two of them for the two bugs above, which the tests had not caught. `git` refuses Zz check without `safe.directory`: its `.git` is owned by Administrators (made elevated), so the Low token sees another owner; a folder the Owner made normally has no such owner.

### Send back 1 (22 November 2026)

- **Built, items 3-6** (`68a0be010a`): `browser_cdp` is off for key Agents. `test_every_engine_tool_is_sorted_and_those_outside_the_terminal_are_off` reads the engine's own registry: every tool must be in OUTSIDE_THE_TERMINAL (off) or INSIDE, so a new engine tool fails the test until it is sorted. A command that still starts Joyfillia's launcher once judged as typed (a missed note, or a wrapper the Agent types itself) is refused with "This command starts Joyfillia's own launcher, which only Joyfillia may do, so it was not run. Type the command itself: Joyfillia starts it at the safe level." This happens in `before_tool`, in the guard's fallback when it fails, and for text typed into a running program (`process_manage`). The ask-the-Owner words now need a refusal *and* the data folder named in the output or the command. A changed test of my own from this brief: `test_only_a_rewrite_the_middleware_made_is_judged_as_its_original` used to expect a replayed wrapper to be judged as typed. It now expects the refusal.
- **Ruling 1** (`f4f073c1e9`): one router-level dependency in `plugin_api.py`, so every route has it, new routes included. On Windows, a caller on this computer (loopback, or the server's own address) is looked up by its connection (`GetExtendedTcpTable`) and its token. Below Medium, or not found, means 403 "Joyfillia's own settings can be changed only from the app." A caller with no address is refused. Another computer is left to the engine's own sign-in. Code is in `low.caller_level`. Real test: a live server on 127.0.0.1 gave 200 to this process and 403 to a Low program started by the launcher. Limits: IPv4 only (an IPv6 loopback caller is refused); under the engine's `plugins.isolation: host` the caller cannot be seen, so every route would refuse (fails closed; the default is in-process).
- **Ruling 2** (`895d305eaf`): renderer debugging stays off on a dev run unless `HERMES_DESKTOP_CDP_PORT=9222` is set. Packaged builds still never open it. `dev-cdp.ts` and `main.ts` have `JOYBOT:` comments. **`dev-cdp.test.ts` changed** (orchestrator's yes): the first test now expects the port closed with no variable, and a new test checks that the variable opens it.
- **Ruling 3** (`f4f073c1e9`): `guard.wrap_lint` is a **runtime wrap, not an edit**. When the add-on loads, it replaces the engine's `LintMixin._check_lint` and `LintMixin._lsp_service` in memory with wrappers. For a key Agent these start no shell linter (`npx tsc`, `node --check`, `go vet`, `rustfmt`) and no language server. The in-process JSON, YAML, TOML and Python checks stay on. For everyone else the wrappers pass through. **What an engine update does:** if the update renames or moves these parts, the wrap cannot be made, and `before_tool` refuses a key Agent's `write_file` and `patch` with "Joyfillia could not switch off the engine's checks of written files…". `test_the_engine_names_the_wrap_relies_on_are_there` fails and names the parts: their names, signatures, and that `get_service()` appears only inside `_lsp_service`. If the update changes the method bodies but keeps the names, the wrap still holds, because it decides before calling the engine's own method.
- **Ruling 4** (`895d305eaf`): new `electron/git-careful.ts` holds the list: `core.fsmonitor=false`, `core.hooksPath` set to an empty folder of the app's own under the Owner's %TEMP%, `core.editor`, `sequence.editor`, `core.pager=cat`, `diff.external=`, `core.askPass=`, `core.sshCommand=ssh`, `core.gitProxy=`, `core.alternateRefsCommand=`, and the gpg programs. It is applied as `-c` to every `execGit` call in `git-worktree-ops.ts` and `git-review-ops.ts`. For simple-git it travels in `HERMES_GIT_CAREFUL` to the Windows no-console host, which puts it in front of git's arguments: simple-git refuses these `-c` settings unless its guards are turned off, and I did not turn them off. Real tests: a planted `core.fsmonitor` and a planted `post-checkout` hook run under plain git, and run under neither the app's repo status nor its branch switch. **Visible change for the Owner:** when the app commits in a folder, that folder's own hooks no longer run (a folder whose history checks or formats files before a save will save without that step).
- **Known issues to add (git paths not covered by ruling 4):**
  1. Drivers a folder names itself: filter clean/smudge/process, diff textconv, merge drivers. They can't be listed ahead of time; a planted one can run under the app's status, add, or checkout.
  2. A folder's own `credential.helper` runs when the Owner presses Push. Emptying it would also remove the Owner's own sign-in.
  3. simple-git without the Python host (non-Windows, or no Python found): the settings are not applied there.
  4. `gh`'s own git calls (Create pull request) run unhardened in the folder.
- **Notes (not built):** a Workspace that holds the engine's own checkout gives its Agents' Low commands the engine's code to write. The data folder stays shut, but the next engine start runs what they wrote: such a folder should not be allowed as a Workspace. `safe.directory` typed by Agents in an Administrator-owned folder: git then trusts that folder for that one command only (inline `-c`), at Low. It changes nothing on disk and opens nothing above Low.
- **Commands run (22 Nov 2026), fast loop on `895d305eaf`:** test_low 54 + test_guard 77 passed; test_low_api 13 passed; one at a time: test_api 127, test_history_copies 62, test_history_online 103, test_mission_api 65, test_roadmap_api 16, test_team_api 49, test_worker_wall 24, test_folder 34, test_folder_history 354, test_handoff 85, test_history_watch 84, test_mission_budget 32, test_mission_guard 33, test_plan_board_task 137 (5 skipped), test_plan_session_server 34, test_plan_usage 11, test_review_plan3 32, test_team_hold 79. Ruff "All checks passed!". Desktop: `pnpm run typecheck` clean; `pnpm run lint` 0 errors (380 warnings, none in my files); `vitest --project ui src/plugins/joybot` 1185 passed; `vitest --project electron` git-careful, git-review-ops, git-worktree-ops, no-console-git, dev-cdp: 67 passed, 2 skipped (existing). Engine check prints nothing. VERSION 67 (main 66).
- **Full add-on suite** on `895d305eaf`: `2600 passed, 7 skipped in 1389.31s (0:23:09)`.
- **Real-app proof (23 November 2026):** 2 gateway restarts, each after counting 0 waiting Approvals. The app was started from this worktree with `HERMES_DESKTOP_CDP_PORT=9222`, and the dev log said "renderer debugging on http://127.0.0.1:9222". **Orchestrator: your start script needs `$env:HERMES_DESKTOP_CDP_PORT = '9222'`.**
  - A Joyfillia route called with a real gateway ticket of the kind the app uses (`native-http`, minted over the owner-only pipe from my shell): from my shell `200`; from a Low program the launcher started, `403 {"detail":"Joyfillia's own settings can be changed only from the app."}`. After main's add-on went back, the same Low call gave `200`, so the refusal is this add-on's.
  - The app's own calls go through: Approvals, the Workspace list and its Sessions loaded. Picture: `%TEMP%\jf031\031b-approvals.png`.
  - The app's own git, through the same bridge the composer uses (`hermesDesktop.git.repoStatus`, `branchSwitch`), on a throwaway repository with a planted `core.fsmonitor` and a planted `post-checkout` hook. Plain git ran both (control). The app's status read the repository (`unstaged: 1`) and its branch switch worked (`feature`). Neither plant ran.
  - Put back: `main` `f2af890b75` add-on (VERSION 66). Every `.py` file installed matches main's by hash, there is no `low.py`, and the Low route call gets `200`. **Surprise:** main's `install.py`, run from a copy in %TEMP%, copied the add-on and then failed at its "web API" step with `No module named 'ruamel'` (`attach._edit_settings` imports `hermes_cli.config`). My command restarted anyway, so restart 2 loaded main's files. That setting had already been written by this branch's install, so nothing was missing. The 3rd restart was not used.
  - Cleaned: the Agents' copy of Git in `%LOCALAPPDATA%\Joyfillia`, `LocalLow\Joyfillia`, the probe home, the trial repositories (labels reset first), the throwaway repository, the empty hook folders and the scripts. Zz check untouched this round: still Medium, 0 Low labels inside. Off file absent. 0 Approvals waiting at the end.

### Report for send back 2 (23 November 2026)

- **Fix 1, the token and the whole engine** (`88064221c5`, `plugin_api.py`). When the add-on's routes load, `guard_the_engine` sets the engine's own `app.state.withhold_session_token = True`, so neither `/` nor the page's index ever writes the token. It also adds one middleware to the engine's whole app with `app.add_middleware`. This works because the engine imports plugin routers while it builds the app, before it starts: `hermes_cli/web_server.py:869`. The middleware refuses every loopback caller below Medium, or one it cannot find: an HTTP route gets 403 with the same words as the add-on's routes, and a socket is closed with 1008. This is the same `low.caller_level` check as ruling 1. A started app (Starlette raises) still gets the token withheld, and `guard_the_engine` then returns False. Nothing in the engine is edited.
  - **On the real engine, the check was added in time.** It is not only the token that is withheld. A Low program got `403` on `/`, a path that no Joyfillia route covers. From my shell (Medium), the same `/` gave `404`, the engine's own headless answer with the token withheld. So the 403 comes from the add-on's middleware. `guard_the_engine` cannot be read in the running process; this is how it was seen.
  - **Other places the token can be read at Low:**
    - The terminal's environment: the engine strips `HERMES_DASHBOARD_SESSION_TOKEN` (`tools/environments/local_env_policy.py`).
    - The app's logs and the dev log: they hold the token nowhere.
    - `spawn-ledger.json`: only host, port and pid.
    - The process memory of a Medium process: Low cannot read it.
    - Not checked, by rule: the data folder's `.env`. A Low program can *read* the data folder (the known limit from the first report), so a token or key kept there is readable at Low.
  - **Notes:**
    - Under `plugins.isolation: host` the add-on runs outside the engine, so the middleware is not added. The token is then withheld only by the gateway listener.
    - The gateway listener sets `withhold_session_token` back to False when it unbinds (`gateway/run_api.py:117`). A headless backend that outlives its listener would then serve the token at `/` again to a caller at Medium or above; the middleware still refuses Low.
  - Tests (6, red before): loading withholds the token; an engine not loaded is left alone; a started engine still withholds it; the whole stand-in engine refuses a Low caller on a route and on a socket, and lets this process in; a live uvicorn with a real Low program gives 403 on `PUT /api/config/raw`.
- **Fix 2, `--no-ext-diff`** (`1a9598b80a`). The empty `diff.external=` pin is gone. Every patch-making diff of the app passes `--no-ext-diff`: `reviewDiff`, `fileDiffVsHead`, the untracked all-add diff and `reviewCommitContext`. Tests (red before): the app's `fileDiffVsHead` and `reviewDiff` on a changed file show `+changed`, and on a new file `+fresh`. A planted `diff.external` runs under plain git (the control) and not under either.
- **Fix 3, filters and `ext::`** (`1a9598b80a`).
  - Before each app git call, the folder's filter names are read with `git config --includes -z --name-only --get-regexp '^filter\..*\.(clean|smudge|process)$'`, which runs nothing. Each name then gets `filter.<name>.clean=`, `smudge=`, `process=` and `required=false`.
  - If the names cannot be read, git is not run: the no-console host exits 128, and `carefulGitArgsIn` rejects.
  - The host does it for simple-git (`HERMES_GIT_CAREFUL`). `carefulGitArgsIn` does it for `runGit` and the two `--no-index` diffs, so these hold even without the Python host.
  - The list also pins `protocol.ext.allow=never`.
  - Tests (red before), each with a plant that runs under plain git first:
    - a planted filter does not run under the app's status, its stage or its branch switch;
    - the host's argv empties `planted` and the dotted name `Two.Parts`;
    - a planted `ext::` remote does not run under the app's fetch;
    - a broken `.git/config` stops git.
  - Like the engine, all config levels are read. **Visible change:** the app's own git in a git-lfs folder no longer runs git-lfs (git-lfs also reads repo-level settings that can start programs).
- **Tests of my own changed** (both from this brief):
  - `every setting that can start a program is pinned` lost `diff.external` and gained `protocol.ext.allow`, as fix 2 asks.
  - `the no-console host puts the settings it is given in front of git argv` got `GIT_CONFIG_NOSYSTEM=1` and an empty global config in its environment. Reason: the system config on this computer names git-lfs, which the host now pins too, and the test checks the exact argv. Its assertion is unchanged. I did not ask first: I judged that the rule against changing tests was for tests from before this brief. Say if that was wrong.
- **Commands run (23 Nov 2026):**
  - `test_low` 54, `test_low_api` 19, `test_api` 127, `test_guard` 77 passed; ruff "All checks passed!".
  - `pnpm run typecheck` clean; `pnpm run lint` 0 errors (380 warnings, none in my files); `vitest --project ui src/plugins/joybot` 1185 passed.
  - `vitest --project electron`:
    - git-careful, git-review-ops, git-worktree-ops and no-console-git together: 65 passed, 2 skipped.
    - The whole project: 25 files failing. 23 of them fail the same way on `88064221c5` (the code before fixes 2 and 3; checked by running those files there). `probe-prepared-native` passes alone (2 passed). `side-by-side` has no tests.
  - Engine check prints nothing. VERSION 67 (main 66).
- **Full add-on suite** on `1a9598b80a`: `1 failed, 2605 passed, 7 skipped in 1876.58s (0:31:16)`.
  - The failure: `test_plan_board_task.py::test_the_small_server_offers_only_the_two_board_calls_and_answers_quickly`, `AssertionError` at line 792, the 15-second time limit for the small board server's first answer.
  - Run alone it passes (1 passed); its whole file gives 137 passed, 5 skipped.
  - It starts a separate board server process that none of my changes touch. The suite ran slower than usual (31 minutes).
- **Real-app proof (23 November 2026).**
  - 2 gateway restarts, each after counting `0` waiting Approvals. The app ran from this worktree with `HERMES_DESKTOP_CDP_PORT=9222`.
  - **Low probe** (a Low program started by the launcher; it prints status codes only). On the branch add-on:
    - the engine's HTTP port gave `/` `403`, token in page `False`, and `PUT /api/config/raw` `403`;
    - the gateway's other port does not speak HTTP at either level.
    - Same probe from my shell (Medium): `404` and `401`.
    - The probe's body is not JSON, so nothing could be written even if it got in.
    - After main's add-on went back, the Low probe gave `404` and `401`: the engine's own sign-in, with no add-on check.
  - **The app after the restart:** it drew its home screen (it has the token from its spawn, not from `/`). In "Zz check" Frank answered `proof` to "Reply with the single word: proof." Picture: `%TEMP%\jf031\031c-session-after-restart.png`.
  - **The diff: not seen on the real app (on a screen).** "Zz check" had one changed file (a line added to `fruits.txt`, reverted afterwards). What I tried:
    - the composer's `↑12 +1` button (nothing opened);
    - Files → `fruits.txt`, which shows the file's text (`031c-files-fruits.png`);
    - "See what changed" → Save and share, which lists `fruits.txt` as Changed but shows no lines (`031c-save-and-share.png`);
    - the engine's Review pane through `openReview()`, which did not show in Joyfillia's layout.
  - **What was seen instead:** the running app's own bridge into my edited files (main process, git 2.54). `hermesDesktop.git.fileDiff` → `fileDiffVsHead` and `hermesDesktop.git.review.diff` → `reviewDiff` each returned 173 characters, with the added line `+kiwi (031 proof, reverted after)`. Before fix 2, `git diff` with the empty pin failed with "cannot spawn" and the panel showed nothing.
  - **Put back:**
    - `main`'s add-on (VERSION 66): all 33 installed files match main's by hash, there are no extras and no `low.py`.
    - Main's `install.py`, run from a copy in %TEMP%, again failed at its "web API" step (`No module named 'ruamel'`) after copying. That setting was already written, and `attach.py` is the same on main and the branch, so nothing is missing. This time I checked the hashes before the restart.
    - The app was restarted (`Browser.close`, then the start script) and is **running now** from this worktree with the debugging port on. Its home screen showed "Starting your Agents…" (the engine had just restarted).
  - **Cleaned:**
    - the Agents' copy of Git in `%LOCALAPPDATA%\Joyfillia`, made by this branch's install;
    - an empty `LocalLow\Joyfillia`;
    - 16 empty `joyfillia-no-hooks-*` folders;
    - the change to `fruits.txt` (Zz check is clean, still Medium).
  - **A slip:** one probe command had a fallback that listed the data folder's file names, looking for the launcher. It hung there, printed nothing and read no file contents. I stopped it, and the probe then used the repository's `low.py`.
- **Known issues to add:**
  1. Textconv and merge drivers a folder names: still not covered.
  2. A folder's own `credential.helper` on Push.
  3. simple-git without the Python host: the settings and the filter emptying are not applied (`runGit` and the diffs now are).
  4. `gh`'s own git calls.
  5. The app's own git no longer runs git-lfs in a folder.
  6. The token is withheld only by the gateway listener under `plugins.isolation: host`, and again when the listener unbinds.
  7. Low can read the data folder, `.env` included.

### Send back 3 (23 November 2026, from review 032 Re-check 2)

- **A, a filter name with `=`.** Git splits `-c name=value` at the first `=`, so such a name cannot be emptied. `filterPins` throws when any filter name read from the folder's config holds `=` or a line break, and so `carefulGitArgsIn` rejects. The no-console host does the same check, writes the same sentence to stderr and exits 128 before git runs. The Owner reads: "This folder's git settings name a filter Joyfillia cannot switch off safely, so git was not run. Remove that filter from the folder's git settings to use the folder here again." The sentence is `FILTER_REFUSED` in `git-careful.ts`. A plain name is still emptied.
  - The branch switch reads a refused folder as "no repository": `switchBranch`'s own `rev-parse` fails, so it returns `{ branch: null }` and switches nothing. That is the engine's existing path for plain folders.
- **B, textconv.** `--no-textconv` is passed beside every `--no-ext-diff`: `reviewDiff`, `fileDiffVsHead`, the two untracked `--no-index` diffs and `reviewCommitContext`. The header line "Textconv … not covered here" is gone; merge drivers are still not covered.
- **C, filter.lfs:** recorded by the orchestrator as debt; not changed.
- **Tests (all 5 red before the fix; each real one shows the plant running under plain git first):**
  - `a filter name that holds = or a line break is refused, a plain one is emptied` (`filterPins`, plain, `a=b`, a line break);
  - `a folder with a filter named a=b is refused by the app own git`: the control `git -c filter.a=b.clean= diff` still ran it; `carefulGitArgsIn` rejects; `switchBranch` gives `{ branch: null }`; no marker;
  - `a filter named a=b does not run under the app diff through the host`: `fileDiffVsHead` and `reviewDiff` give `''`; no marker;
  - `the no-console host refuses a folder with a filter named a=b and does not run git`: exit 128, no stdout, the sentence on stderr;
  - `a planted textconv does not run under the app diff`: plain `git diff --no-ext-diff` ran it; the app's diffs still show `+changed` and `+fresh`; no marker.
- **Commands run (23 Nov 2026):**
  - `vitest run --project electron` git-careful, git-review-ops, git-worktree-ops, no-console-git: `Test Files  4 passed (4)`, `Tests  70 passed | 2 skipped (72)`.
  - `pnpm run typecheck`: exit 0, no errors.
  - `pnpm run lint`: `✖ 380 problems (0 errors, 380 warnings)`.
  - `test_low.py`: `54 passed in 127.96s (0:02:07)`. `test_low_api.py`: `19 passed in 29.10s`.
  - Not run, as asked: the app, the full suite.
- **The running app** (started from this worktree in send back 2) still runs on the build from before this change. It picks the change up at its next start.

### After the real-app round (24 November 2026)

The real-app round (brief 103) found two gaps in "Zz check". Opus 5.5, medium. Commits `b184bd8bfaf`, `5310bc24d4e`, then the merge of `origin/main` (`e6c2d9f4b33`, VERSION 78).

**1. An Agent at Low could read the data folder.**
- Reproduced, before the fix: a probe that starts a program through the launcher (`python -I probe_read.py <worktree>\joybot-engine\addon\joybot\low.py`) listed the data folder and opened a file in it: `list: listed`, `open a file: opened (exit 0)`.
- The label it carried: none. `icacls` showed no `Mandatory Label` line, so Windows' default applied: Medium, no-write-up only. Low may read anything at Medium by default.
- Who was meant to shut it: nobody. 031 shut writes only. Brief 030 left reads to "a later slice", and stage 5 planned no-read-up only for the Vault. Install, the app's start and the add-on's load never set it. It was not caused by the elevated gateway, nor by an older folder.
- `icacls /setintegritylevel` cannot set no-read-up: `M:NWNR` gives `(NW)` only. The add-on sets the label itself (`SetNamedSecurityInfoW`, Medium, `(OI)(CI)`, NW and NR). Files already there and new ones inherit it. Medium and High still read; Low is refused listing and opening.
- The first label of the real folder took 1615 seconds (27 minutes), because it walks every file in it, the engine's runtime included. So the shut runs in the background.
- The fix, in the module that owns the Low rules (`low.py`), used from the guard:
  - `reads_shut(folder)`: with the launcher's own restricted Low token, try to list the folder and open `.env`, `config.yaml`, `auth.json` and `joybot/brain.db`. Shut only when every try is refused.
  - `shut_reads(folder)` sets the label. `shut_reads_soon(folder)` runs it in the background, one at a time per folder, and waits up to 20 seconds.
  - `guard.low_terminal`: before a key Agent's command starts at Low, the data folder is checked. While it is being shut, the command is not run and the Owner reads "Joyfillia is shutting its own folder to programs at the safe level, so this command was not run yet. That is done once and can take a while: try the command again in a few minutes." When it cannot be shut: "This command was not run: programs at the safe level could still read Joyfillia's own folder, where the keys are, and Joyfillia could not shut it. Tell the Owner: restarting Joyfillia tries again." Any error in the check also means nothing runs (fail closed).
  - `install.py` sets the label too. Its line "Data folder shut to programs at Low: yes" printed on the first install.
- After: the label reads `Mandatory Label\Medium Mandatory Level:(OI)(CI)(NW,NR)`. The same probe gives `list: refused PermissionError`.
- Side effects to know:
  - Programs at Low cannot run the engine's tools stored inside the data folder. Key Agents' shell and Git copy live outside it, under `%LOCALAPPDATA%\Joyfillia\shell`.
  - Task folders inside the data folder were already closed to writes from Low and are now closed to reads as well. A key Agent's own work goes in the Workspace's folder.

**2. `git status` at Low: "detected dubious ownership".**
- Reproduced, before the fix: `python -I probe_git.py <launcher> <Zz check folder>` gave `exit 128: fatal: detected dubious ownership in repository … '.git' is owned by: BUILTIN/Administrators (S-1-5-32-544)`.
- Whose rule refuses: git's own. Git trusts a repository whose owner is the user running it. An owner of Administrators counts only when the token is a member of Administrators. The Low token holds Administrators as deny-only. In "Zz check" the folder is owned by the user and `.git` by Administrators, because an elevated program made it. Plain git from the elevated window works.
- The careful fix (`low._trust_own_repository`, in the launcher, per command):
  - When the repository the command starts in has a top folder and a `.git` owned by the user or by Administrators, git is told to trust that one repository: `safe.directory=<its exact path>`, added after the settings already in the environment through `GIT_CONFIG_COUNT`.
  - Never `*`, never written to any git config file.
  - A repository of any other account (SYSTEM, another user) stays refused.
- On the Owner's own computer: he is usually an administrator but runs Joyfillia unelevated. Repositories he makes are then his own and git at Low works without the trust. Only a folder made from an elevated window is owned by Administrators. His own unelevated git already refuses that folder; Agents at Low now get the one-repository trust.

**Tests (Windows only; all ran here, none skipped):**
- `test_a_data_folder_open_to_low_reads_is_found_and_shut`, `test_a_file_with_its_own_label_open_to_low_is_found`, `test_the_data_folder_is_shut_before_a_key_agents_first_command`, `test_a_command_is_not_run_when_the_data_folder_stays_open_to_low`, `test_a_failed_check_of_the_data_folder_does_not_run_the_command`, `test_a_command_waits_while_a_large_data_folder_is_shut` (red before `SHUT_WAIT` existed).
- `test_git_at_low_works_in_a_repository_an_elevated_program_made`, `test_git_at_low_still_refuses_a_repository_of_another_account`, `test_the_trust_is_for_that_one_repository_only`.
- One correction to my own test of this send:
  - The other-account test gave `.git` to SYSTEM with `icacls`. Inside the test's Python, Windows will not switch on the right to do that: `AdjustTokenPrivileges` gives 1300. `icacls` still exits 0 with "Failed processing 27 files", so the test was red for the wrong reason.
  - It now stands in the owner and checks that no trust is added. It goes red when the owner check is removed; I tried that and restored the file.
  - The repository helper now confirms the owner it got.
  - No test from before this brief was changed.
- Commands run, 24 November, before the merge: `test_low.py` 63 passed, `test_low_api.py` 19 passed, `test_guard.py` 77 passed, ruff "All checks passed!", and the engine check printed nothing.
- After the merge: the add-on's whole suite `4058 passed, 17 skipped in 2334.15s (0:38:54)` (none of the skips is in `test_low.py`), ruff "All checks passed!", and the engine check printed nothing. `pnpm run typecheck` gave no errors; `pnpm run lint` gave `✖ 381 problems (0 errors, 381 warnings)`; our screens' tests gave `Test Files  106 passed (106)`, `Tests  1349 passed (1349)`.

**On the real app (24 November, 03:4x), in "Zz check":**
- Setup:
  - Approvals: 0 before the gateway stop.
  - I installed the branch's add-on, restarted the gateway from the main folder (`gateway restart --detach`), closed the app and started it again from the main folder with `HERMES_DESKTOP_CDP_PORT=9222`.
  - New Session was refused by the Free limit ("On Free, a Workspace has 5 open Sessions"). So that none of the Owner's Sessions had to be archived, I used my own earlier Shema Session "Run low_check.py and status checks" (On a key). Two turns in all.
- Turn 1: `[ -n "$HERMES_HOME" ] && echo home-set; ls "$HERMES_HOME" >/dev/null 2>&1; echo "list exit $?"` gave `home-set`, `list exit 2`. The command ran, and Windows refused the listing. Picture: `%TEMP%\jf-checks\031-read-refused.png`.
- Turn 2: `git status --short; echo "git exit $?"` gave `git exit 0` with no other line. The Workspace is clean and there was no "dubious ownership". Picture: `%TEMP%\jf-checks\031-git-status.png`.
- Not shown: the level line. `whoami.exe //groups` reached Git's own `whoami`, and Windows' `whoami` with `//groups` got the slashes unconverted, so both failed. I did not spend a third paid turn on it. The read refusal already shows the command ran below Medium, because Medium and High still read the folder.
- Pictures hold no token and no path of the data folder.
- The Workspace afterwards:
  - HEAD `601ba49`, `git status` clean (the ignored `.worktrees/` is from 22 November), label `Medium … (OI)(CI)(NW)`, `.git` owner unchanged.
  - No file was added, and the folder was not chosen again.
  - My Session holds the two new turns.
- Left running from the main folder: the gateway and the app. The installed add-on is this branch's, VERSION 78 (main's 77 with this fix). After the merge I installed it ("Data folder shut to programs at Low: yes"), counted 0 Approvals, then restarted the gateway and the app from the main folder. The app's `/health` gives `version 78`. The two turns ran on 76; `low.py`, `guard.py` and `install.py` are the same in 78.

**Known issues to record (for the orchestrator):**
- The first shut of a large data folder takes minutes. Meanwhile key Agents' commands are refused with the sentence above. Owner: 031's builder. Revisit at the installer (stage 8), where it can run once at install with a progress line.
- Data folders whose label was set some other way, for example an old `icacls` label with NW only, are found by `reads_shut` and labelled again. Nothing else in the add-on checks them.
- The other-account git test stands in the owner, because Windows will not let the test's Python give a folder to SYSTEM.
- Two questions:
  - Today's problem: solved. Low cannot read the data folder, and git at Low works in the Owner's elevated-made repository, both proven on the real app.
  - The next change: easier. The Low rules have one owner (`low.py`), and the read check runs where the command starts. A new secret file is one entry in `_SECRET_FILES`.

### After review 118 (24 November 2026)

Review 118 passed with should-fix. Three things, each test-first. Opus 5.5, medium. Commit `f01b0f43359`, then merges of `origin/main` (VERSION 83).

**1. Every top-level entry is checked.**
- `reads_shut` now opens these from the Low token: the data folder, every entry at its top, the four secret files, and the tools store's config names (item 3).
- A file or folder moved in keeps its old label, so it shows as "still open".
- `shut_reads` then:
  - gives the folder its own label without walking (`SetFileSecurityW`), which new files inherit;
  - walks only the entries Low can still open.
- So a miss no longer relabels the whole folder (the review's note 3).
- Test: `test_a_file_or_folder_moved_into_the_data_folder_is_found_and_shut` (a moved-in `dirc/sec.json` and `state_b.db`). Red before: `reads_shut` said True.

**2. Fail closed, tested.**
- Any error except "access is denied" counts as open.
- Test: `test_an_entry_low_cannot_open_for_another_reason_counts_as_open`. A file moved in and held open with no sharing gives a sharing violation, not "access is denied".
- Red before the change. I also removed the branch (`elif ... != 5` → `elif False`): `1 failed`. Restored; the hash matched.

**3. Agents keep their tools (the orchestrator's ruling).**
- **The store's top-level names**, listed by name only: `chromium-1208`, `cua-driver-0.21.0-win32-x64`, `ffmpeg-9.0.1-win32-x64`, `just-1.59.0-win32-x64`, `node-26.12.1-win32-x64`, `npm-12.0.2-win32-x64`, `pnpm-12.15.0-win32-x64`, `python-3.14.9+20261021-win32-x64`, `ripgrep-15.2.0-win32-x64`, `uv-0.13.5-win32-x64`, `.install.lock`, `facts.json`.
- **Which could hold a secret**, judged from the engine's code (`pm/index_config.py`, `pm/lock.py`), not from the files:
  - The program folders and `.install.lock`: no.
  - `facts.json`: no; it is pm's record of installed packages.
  - Inside the program folders, three names could: pip's site config `pip.ini` (beside the interpreter; mirror URLs carry credentials), npm's global `etc/npmrc`, and npm's built-in `npmrc`. None exists today.
  - The engine's own npm config is `$HERMES_HOME/npmrc`, outside the store, and stays shut.
  - pnpm and uv keep their configs outside the store.
- **The code:**
  - `_tools_store(folder)` returns `<folder resolved>/tools` only when it is a real folder: not a link or junction (reparse attribute), and resolving to itself. A junction there is shut like the rest.
  - The store is never walked.
  - `pip.ini`, `etc/pip.ini`, `npmrc`, `.npmrc`, `etc/npmrc` and `node_modules/npm/npmrc` are shut by name in the store and in each of its folders. A file of that name made later is found by the next check.
  - A store that 031's first label walked into gets an explicit ordinary label again. `install.py` now always runs `shut_reads`, which is cheap when nothing is open.
- **Tests (red before, unless noted):**
  - `test_a_low_program_runs_the_tools_stores_python_and_still_cannot_read_the_keys`: a copy of this Python in a throwaway store answers with its own version and imports `json` from its own `Lib`. The same child is refused the folder, `.env`, `joybot/brain.db` and a moved-in file. Red before: it fell back to the system's 3.14.2.
  - `test_a_pip_or_npm_config_in_the_tools_store_is_shut`.
  - `test_a_tools_store_shut_by_the_first_walk_is_opened_again`.
  - `test_a_junction_at_the_tools_path_opens_nothing`: passed before, because the old walk shut everything. With both junction checks removed it fails; each check alone is enough.
- **How much of the 27 minutes:** little. The store has 7,099 files, and reopening the real store took under 9 seconds (the whole install took 9 s). The 27 minutes went to the rest of the data folder, which I did not count. What does save time: a later miss walks only the open entry, not everything.

**Found on this PC: the store's Python still cannot be read at Low here, and the label is not the reason.**
- pm gives each program folder a protected permission list: OWNER RIGHTS, SYSTEM and Administrators. Here the store was installed from an elevated window, so the owner is Administrators. The Low token holds Administrators only as deny-only, so Windows refuses it by the permission list.
- After the reopening, the store's labels read `(OI)(CI)(NW)`, and `(I)(NW)` inside. A Low child of the store's `python.exe` still gets "access is denied" on its own `Lib`, so it starts with the system prefix (3.14.2).
- Proof of the cause, on a throwaway folder with that exact permission list copied: owned by the user, Low reads the file; owned by Administrators, Low is refused.
- So on an Owner's normal, unelevated install, the store is his and Agents keep their tools. On this PC they only would if the store's owner were changed. I did not change it; that is the known issue "The app runs elevated".

**Checks run (24 November):**
- `test_low.py` 69 passed (none skipped), `test_low_api.py` 19 passed, `test_guard.py` 77 passed, `test_install.py` 7 passed.
- ruff "All checks passed!"; the engine check printed nothing.
- Not run: the full suite, typecheck, lint and the screens' tests (no app code changed).

**On the real app (06:21), in "Zz check":**
- Approvals 0. I installed the add-on from this branch, restarted the gateway from the main folder, and restarted the app from the main folder.
- One turn in my Shema Session (On a key) gave `Python 3.14.2`, `from the tools store: False | own library: True`, `list exit 2`.
  - `python --version` answers. The Agent's `python` is the system's install, found first on PATH, not the store's.
  - The data-folder listing is still refused.
- Picture: `%TEMP%\jf-checks\031-python.png`. No path or token in it.
- "Zz check" afterwards: HEAD `601ba49`, clean, `Medium … (OI)(CI)(NW)`. My Session holds one more turn.
- Installed now: this branch's add-on (VERSION 83). Main had not merged it when I finished. The gateway and the app run from the main folder.

**Known issues, for the orchestrator:**
- On a PC where the engine was installed elevated (this one), Agents at Low cannot use the store's programs whatever the label: pm's permission list grants OWNER RIGHTS, and the owner is Administrators. Owner: whoever takes "The app runs elevated".
- A file moved into a subfolder (not the top) keeps its old label and is not found. Only the top-level entries and the named secret files are checked, as asked.
- A broken junction at the top of the data folder would count as open and could not be labelled, so key Agents' commands would be refused until it is removed.

## Verification

(The orchestrator writes this.)

## Send back 1 (22 November 2026, from review 032, commit `0f68d36d90`)

Read "Report" in `docs/process/briefs/032-review-agents-at-low.md` on `main`. The verdict is block. Approach first for items 1 and 2: write how you will close each under "Approach (send back 1)" in this brief, with a trial, and stop for the orchestrator's yes. Items 3 to 5 may be built test-first meanwhile.

1. **The dashboard token from Low.** First find, on the real app's backend (not `hermes serve`), whether a Low process can get the token (at `/`, from a file, from the app's settings) and whether Joyfillia's routes accept it. Then propose how a Low process is kept from Joyfillia's API: for example the routes that change Budgets, Approvals or Workspaces refuse a caller that is not the app itself. No engine change.
2. **A file planted at Low that a normal-level helper runs** (`npx tsc` ran a planted `tsc.cmd` at High). Find which engine helpers run programs from the Workspace at the normal level for a key Agent (lint, language servers, others), and propose how each is closed: off for key Agents, or started at Low through the launcher. No engine change.
3. **`browser_cdp`** joins the tools turned off for key Agents; a test lists every tool that runs outside the terminal.
4. **Fail closed on a missed note.** A command that starts Joyfillia's launcher and has no note is held, at every hook that reads the command, not only `before_tool`.
5. **A wrapper the Agent types itself** is held as such, with a plain sentence.
6. The ask-the-Owner words follow only a refused write to Joyfillia's own store, not any sqlite error.

Notes for "Report", not to build: a Workspace holding the engine's own checkout; `safe.directory` typed by Agents in an Administrator-owned folder.

No real-app run until the approach is approved. This is the first of at most two send-backs.

## Approach (send back 1)

Trials on 22 November 2026, in `%TEMP%\jf031b` (scripts kept there until the yes); the only touch of the real gateway was a read-only probe from Low that printed no token.

### 1. The dashboard token from Low

Found:
- The real app's backend is the gateway's own listener (`gateway ensure`, `apps/desktop/electron/main.ts:11639`), not `hermes serve`. That listener never serves the token at `/` (`gateway/run_api.py:83-86`); local clients get one-off tickets over the owner-only control pipe, which Low cannot open (030's trial).
- Trial, from a launcher-started Low process against the running gateway: web port `GET /` → 404, no token; `/api/plugins/joybot/budgets` → 401 without one. The other port is not HTTP. `spawn-ledger.json` holds host, port and pid only. The app's calls go renderer → IPC → Electron main → HTTP (`preload.ts:358`, `main.ts:15927`).
- Not checked: the data folder's `.env` (it may provision `HERMES_DASHBOARD_SESSION_TOKEN`; not read by rule) and the app's own storage.
- A gap: a dev run (`pnpm run dev`) opens renderer debugging on 127.0.0.1:9222 (`electron/dev-cdp.ts`; never in a packaged build). A Low process can reach it and run code in the app's page, so the whole API. On this PC the app runs from source.

Proposal:
- a. Every route of Joyfillia's API refuses, with 403 and "Joyfillia's own settings can be changed only from the app.", a loopback caller whose process runs below Medium. The caller is found from the connection (`GetExtendedTcpTable`), its level from its token: standard library `ctypes`, Windows only. A loopback caller that cannot be found is refused; a remote caller keeps the engine's own sign-in. One router-level dependency in `plugin_api.py`, so a new route is covered too. Trial (a throwaway server, `peer.py`): from my shell (0x3000) 200; the same call from Low (0x1000) 403. Cost: two system calls a request. If wrong, the app's own calls are refused: shown on the real app after the yes (Approvals and a Budget change work; a Low probe gets 403).
- b. The dev debugging port, a decision. Recommended: off by default in a dev run, on when `HERMES_DESKTOP_CDP_PORT` is set (a `JOYBOT:` edit in `dev-cdp.ts`; the check scripts then set the variable). Otherwise a known issue, dev runs only.

### 2. Programs from the Workspace that run at the normal level

Found:
- a. The lint after `write_file` and `patch` (`tools/file_operations_lint.py:20-26, 173-195`): `npx tsc` (the Workspace's `node_modules/.bin`), `rustfmt` (`rust-toolchain.toml`), `go vet` (a `go.mod` toolchain line), `node --check`. They run through the engine's shell, not the terminal tool, so the middleware never sees them, in a "trusted" Workspace, which any Workspace that is a git repository is (`agent/lsp/workspace.py:170-195`).
- b. Language servers, started by the same two tools only (no Agent-facing LSP tool): the project's `.venv` interpreter, `node_modules` TypeScript, build files.
- c. The app's own git in the Workspace (`electron/git-ipc.ts:65` repo status for the composer, the review pane, branch and copy lists): `simple-git`, with no `fsmonitor` or hooks hardening found. Trial: Low planted `core.fsmonitor` in a Low-labelled throwaway repository; a normal-level `git status` then ran the planted program. Keeping `.git` at Medium does not hold: Low renamed `.git` through its Low parent (trial), and could then make its own.
- d. The engine's and the add-on's own git: hardened (`noninteractive_repo_git_env`). No other helper found.

Proposal:
- a and b: `write_file` and `patch` are refused for key Agents, as the three tools are ("… use the terminal, where it runs at Low"); the Agent writes through the terminal. Cost: edits by shell are clumsier for the model. Rejected: wrapping the engine's lint when the add-on loads (binds to private names, breaks silently on an engine update); `lsp.enabled: false` alone (leaves `npx tsc`).
- c, a decision. Recommended: the app's git calls run with every key that starts a program emptied, as the engine does: fixed keys (`core.fsmonitor`, `core.hooksPath`, `core.pager`, `core.editor`, `core.sshCommand`, `diff.external`, `credential.helper`, `gpg.program`, …) plus the filter and diff drivers the repository names, found first with `git config --get-regexp` (which runs nothing); a `JOYBOT:` edit in `electron/git-*.ts`. Alternative: the app runs no git in a Low-labelled folder (the composer's repo line goes blank there: a visible change, so a drawing first).
- The real-app proof of 1a, 2a and 2c after the yes.

Items 3 to 6 are built test-first meanwhile, on this branch.

## Send back 2 (23 November 2026)

Review 032's Re-check 1 (`room/032-review-of-031-reviewer-sonnet-high-rbw5`, `5ff0c535f5`) still blocks. Closed: the route check, `browser_cdp`, the debugging port, launcher commands, the lint wrap. Open, to fix now (rulings in the ledger, 23 November):

1. **The token at `/`.** A Low program reads it and rewrites `config.yaml` through the engine's `PUT /api/config/raw` (an `mcp_servers` command the engine then starts). Fix in the add-on, no engine edit: set the engine's own `withhold_session_token` on load, so `/` never serves the token (the app already passes it at spawn as `HERMES_DASHBOARD_SESSION_TOKEN`). Then, if the engine lets the add-on add a check to the whole app, refuse every loopback caller below Medium on every route and socket, as the add-on's routes do now. Look for any other place the token can be read at Low (a file, a log) and say what you found.
2. **`diff.external=` pinned empty breaks `git diff`** on git 2.54, and the Review panel hides the error. Drop that pin; pass `--no-ext-diff` to the app's diff commands instead.
3. **A planted filter still runs** during the app's `git status` (`.gitattributes` plus `filter.<name>.clean`). For each `filter.<name>` in the folder's config, the app's git overrides clean, smudge and process with empty values and `required=false`. Also pin `protocol.ext.allow=never`.

Done when, added to the list above:

7. A test for each of 1 to 3, red before the fix.
8. On the real app: the Review panel shows a real diff of a changed file in "Zz check" (picture); a Low probe gets no token from `/` and 401 or 403 from `/api/config/raw`; the app still opens and runs a Session after a restart.
9. Items 4 to 6 again.

This is the last send back. If a fix does not hold, stop and report.
