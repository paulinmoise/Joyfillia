# 268: the app's git doors take a folder from the window with no check

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Deleting data
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `room/262-the-other-bridge-calls-that-undo-low-tbwg` (briefs 261 and 262, not on `main` yet)
- **Approach first: yes.** Return part A before any code and stop. I answer, then you build.

## Goal

Known issues, 27 November 2026, "The app's git calls, from a driven window, delete a folder's files in two steps"; review 267 (`docs/process/briefs/267-security-review-of-262.md` on `main`), findings 1 to 3. `git-ipc.ts` registers every handler with no check of where the folder is and no check of who asks. `git.worktreeAdd(folder)` makes any folder a repository with an empty first commit; `git.review.revert(folder)` then runs `git clean -fd`, which removes every untracked file. On the data folder: the Vault and the settings. On any folder that was not a repository: everything in it.

Today's problem: two calls from a driven window destroy a folder. The next change: the git doors ask the same question every other door of the bridge asks, in the same place.

## Read first

- Brief 262 on this branch (Approach and Report): `refusePlace` / `refuseDataFolder` with `how`, `ownerPlaces`, `openVerdict`; briefs 261, 264, 265 for what was tried
- `apps/desktop/electron/git-ipc.ts`, `git-worktree-ops.ts`, `git-review-ops.ts`, `git-careful.ts`, `hardening.ts:542` (`resolveRequestedPathForIpc`), and their tests
- Who calls each git door in `apps/desktop/src` (Joyfillia's screens in `src/plugins/joybot` and the engine's): file and line, and what folder they pass

## Part A (before any code)

1. A table of every git handler: what it changes on disk (nothing / the index / the working files / removes files / makes a repository / talks to a remote), which arguments name a place, who calls it in the beta's screens.
2. For the destructive ones, the rule you propose, and why it is the smallest that closes the hole. Candidates to weigh, not to take on trust:
   - the folder (and every other place named) goes through `refusePlace`, so the data folder, the Owner's places and anything that holds them are refused;
   - **a folder is made a repository only when the Owner chose it** (how does the main process know: a folder picked in a dialog of main's, a Workspace's folder read from the add-on, a project root main already holds?), never because the window named it;
   - `revert` never runs `clean` in a repository whose first commit the app itself made empty, or in one with no tracked files; or it moves what it would remove to the bin instead of deleting;
   - the handlers check the asking window, as the terminal's now do.
   Say for each what an ordinary person loses.
3. The remote-facing calls (review 267, finding 2): what runs with the folder's own git settings active, and the smallest change that makes them as careful as the rest.
4. `ownerPlaces` gains `~/.ssh/config` and an editor's `tasks.json` in a Workspace? (finding 3): your view, with what it breaks.
5. The order of slices, the tests (real git in a scratch folder, never a person's folder), the risks, and what only Windows or the real app can show.

## Not in scope

The renderer (`apps/desktop/src`); any dialog or new word on a screen (if your rule needs one, say so in part A and stop); the engine's Python folders; any existing test (if one must change, name it in part A); known issues, the ledger, the board.

## Constraints

- One place asks "is this Joyfillia's own or the Owner's". No second comparison.
- Fail closed; a refusal answers with an error the callers already handle.
- Tests never run a destructive git command outside a scratch folder they made.
- Every edit carries a `JOYBOT:` comment that says why. No new dependency. Name no other product outside `docs/process/`.

## Threat note

The attacker is code in the window process, put there by an Agent's command at Low: any bridge call, any arguments, any order, any number of times; it writes any file inside a Workspace's folder. It wants to destroy or to run. A Workspace's own folder is the attacker's already (the Agent works there); everything else is not.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- Part A is in the Report and answered by me before code.
- From `apps/desktop`: typecheck and lint pass (0 errors, 431 warnings); the git, fs-ipc, external-open, terminal and hardening test files of the electron project pass; `pnpm exec vitest run --project ui src/plugins/joybot` passes (2,269); the whole `test:desktop:platforms` shows no test failing that passes on the base; the engine check prints nothing.
- The Report (35 lines at most): each rule with file, line and test; the commands' last lines; the two questions; what is not done; numbered steps for my Windows run and the real app.

## Stop and report if

- the same error or failed check comes a second time
- a screen the beta shows needs a call you would refuse
- an existing test must change
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification