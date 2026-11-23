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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)

### Send back 2 (23 November 2026)

Review 032's Re-check 1 (`room/032-review-of-031-reviewer-sonnet-high-rbw5`, `5ff0c535f5`) still blocks. Closed: the route check, `browser_cdp`, the debugging port, launcher commands, the lint wrap. Open, to fix now (rulings in the ledger, 23 November):

1. **The token at `/`.** A Low program reads it and rewrites `config.yaml` through the engine's `PUT /api/config/raw` (an `mcp_servers` command the engine then starts). Fix in the add-on, no engine edit: set the engine's own `withhold_session_token` on load, so `/` never serves the token (the app already passes it at spawn as `HERMES_DASHBOARD_SESSION_TOKEN`). Then, if the engine lets the add-on add a check to the whole app, refuse every loopback caller below Medium on every route and socket, as the add-on's routes do now. Look for any other place the token can be read at Low (a file, a log) and say what you found.
2. **`diff.external=` pinned empty breaks `git diff`** on git 2.54, and the Review panel hides the error. Drop that pin; pass `--no-ext-diff` to the app's diff commands instead.
3. **A planted filter still runs** during the app's `git status` (`.gitattributes` plus `filter.<name>.clean`). For each `filter.<name>` in the folder's config, the app's git overrides clean, smudge and process with empty values and `required=false`. Also pin `protocol.ext.allow=never`.

Done when, added to the list above:

7. A test for each of 1 to 3, red before the fix.
8. On the real app: the Review panel shows a real diff of a changed file in "Zz check" (picture); a Low probe gets no token from `/` and 401 or 403 from `/api/config/raw`; the app still opens and runs a Session after a restart.
9. Items 4 to 6 again.

This is the last send back. If a fix does not hold, stop and report.