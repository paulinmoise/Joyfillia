# 015: Get the latest, and Share them (stage 3, phase 3, second part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It talks to the folder's online copy over the network with the Owner's own git sign-in
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

In Save and share (JF-11), a Workspace whose folder has an online copy gets two buttons:

- **"Get the latest":** brings in what others shared.
- **"Share them":** sends the saves that are only on this computer.

Only the Owner's own press shares. An Agent that runs `git push` already gets a card on Approvals (`outside.py`, around line 456), and that stays as it is.

## Read first

- `docs/plan/stage-3-design.md`, item 6
- `design/screens/JF-11-save-and-share.png`: approved and locked; match it
- `docs/process/briefs/008-save-and-share-panel.md`, "Verification", and the ledger ruling on its feet: this job moves the foot below the card, as drawn
- `joybot-engine/addon/joybot/history.py`, whole: the careful runner, the link check, `saves` with "Only here" and "Shared"
- `joybot-engine/addon/joybot/history_copies.py`: how a merge is worked out without writing, a clash is returned, and a failure is rolled back. Getting the latest needs the same care
- `docs/process/briefs/006-review-history-of-a-folder.md`, `013-review-copies-and-merge.md`, `009-review-guard-the-folders-history.md`, "Report": what the reviews of this ground found
- `joybot-engine/addon/joybot/dashboard/plugin_api.py`: the doors under `/folders/history/`, and how a door is protected from being called by anything but the app
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx` and `history.ts`, with their tests

## In scope

- `history.py`, or a new `history_online.py` beside it (your choice; say which in the approach)
- New doors under `/folders/history/online/...`
- `SaveAndShare.tsx` and `history.ts`, the words in `i18n/en/`, and the tests for all of these
- `joybot-engine/addon/joybot/VERSION`: raise it to 61 (014 takes 60)
- "Approach" and "Report" in this file

## Not in scope

- "Ask for a review". It needs an account on a code-hosting site and comes with stage 5's accounts (ledger, 21 November 2026). Do not show it.
- "Save, merge and close all": phase 4.
- The guard's rules.
- The engine's folders, the engine's app outside the plugin.
- Existing tests: add, do not change.
- CI config, lint and type rules, the locked drawings.

## Constraints

- **The online copy** is the folder's own remote, the one its current branch follows. With no remote, or no followed branch, neither button shows, and nothing says "online".
- **Get the latest:**
  - Fetch, then bring the followed branch in.
  - Work it out first without writing, as the copy merge does.
  - If unsaved changes are in the way, or there is a clash, stop with the folder exactly as it was. Say so in one sentence, and on a clash give both versions as the copy merge does.
  - Never leave a half-done state.
  - A clean bring-in that only moves forward needs no save. One that joins two lines of work makes a save with a plain line.
- **Share them:**
  - Push the current branch to its followed branch, and nothing else: no force, no tags, no other branches.
  - If the online copy has moved on, say "Get the latest first" and push nothing.
  - After it, those saves show "Shared".
- **Who can press.** Both doors answer only the app's own calls. In the approach, say how a door is kept from an Agent's terminal (for example, a `curl` to the dashboard), and prove it with a test. If no protection exists today, stop and report.
- **Sign-in.** The Owner's own git sign-in is used as it is. A sign-in prompt can never hang the call: no terminal prompt, and a time limit. A failure to sign in is one plain sentence. No password, key or token is read, printed, logged or stored.
- **Settings and hooks.** Every git call follows `history.py`'s careful rules. The network calls add only what they need. `remote.*.url` and `pushurl` are read from the folder's own settings; a `url.*.insteadOf` or a `remote.*.url` that runs a program (`ext::`, a `!` command) is refused.
- **The foot** sits below the white card, on the glass, as drawn: "N saves are only on this computer", and "Share them" on the right.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

  Other workers run tests on this computer: never run the full `test:ui`.

## Threat note

What could go wrong:

- A push sends more than the current branch: tags, other branches, or a force.
- A push or fetch goes to a place the folder's settings were changed to point at: `insteadOf`, `pushurl`, `ext::`.
- Get the latest leaves a half-done merge, or overwrites unsaved work.
- A sign-in prompt hangs the app.
- A key or token appears in a log or an error.
- An Agent calls the share door itself and so skips Approval.

The tests use a bare repository in a temporary folder as the online copy, and must show that none of these happens.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours, with a test for each line of the threat note.
2. From `apps/desktop`:
   - `pnpm run typecheck` passes.
   - `pnpm run lint` shows no error.
   - `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of: the buttons hidden with no online copy; Share pressed; "Get the latest first"; a clash on Get the latest; the foot below the card.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look on the real app is checked by the orchestrator, beside JF-11, with a bare repository on this computer as the online copy.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, commits it, and stops until it is approved.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
