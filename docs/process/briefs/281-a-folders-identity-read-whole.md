# 281: a folder's identity, read whole

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard on file writes (which folder is Joyfillia's own)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5, high, cloud, own branch
- **Base:** `main`
- **Approach first:** no. The approach is given below by the orchestrator; if it has to change, stop and report

## Goal

A file in a Workspace is sometimes refused with "Joyfillia's own folder cannot be written from here." although it is not in that folder. The guard tells two folders apart by their identity on the disk (`dev` and `ino`), and reads `ino` as an ordinary number. On Windows that number is often larger than a number can hold exactly, so two different folders can round to the same one. Measured on the Owner's computer, 30 November 2026: of 400 folders made side by side, 369 had an `ino` above 2^53 and 2 pairs rounded to the same number. On the hosted Windows machine the same thing failed two tests of `electron/fs-ipc-data-folder.test.ts` on `main` (run 46304579247), which passed on the run before.

The two questions. Today: no false refusal, and no two files ever taken for one. Next change: easier, if identity is read in one place that every comparison uses. The rule belongs in `apps/desktop/electron/plugin-files-guards.ts`, next to `identity`.

## Read first

- `apps/desktop/electron/plugin-files-guards.ts:191-253`: `identity`, `identityChain`, `overlapsByIdentity`, `protectedIdentityWithin`
- `apps/desktop/electron/plugin-files-ops.ts:130` and its three uses: `sameFile`
- `apps/desktop/electron/fs-ipc.ts:150-200`: where the data folder is refused
- `apps/desktop/electron/plugin-files-hardening.test.ts:388-415`: the engine's test that stands in for a mount by handing back another folder's `dev` and `ino`
- `apps/desktop/electron/fs-ipc-data-folder.test.ts`: the two tests that failed
- `apps/desktop/electron/gateway-connections-store.ts:662` and `update-marker-gate.ts:153`: `ino` used to notice a change, not to tell two files apart

## In scope

- Every place in `apps/desktop/electron/` that tells two files or folders apart by `dev` and `ino` reads them whole (`{ bigint: true }`), through one small function. These are the engine's app files: every changed place carries a `JOYBOT:` comment that says why.
- A test, written first and seen failing, that gives two folders identities which differ only below what a number holds and shows the guard tells them apart: a Workspace beside the data folder is written; the data folder is still refused. And the other way: the same identity is still found (the mount test keeps passing).
- The engine's mount test may be changed only as far as the new way of reading needs (it hands back `dev` and `ino`; it must hand them back in the form now read). What it asserts stays.
- For the two places that only notice a change: say in the Report whether a rounded `ino` can hide a change there. Change them only if it can.
- One line in `docs/process/known-issues.md` is the orchestrator's; do not write it.

## Not in scope

The "Done when" check, existing tests' assertions, the workflow file, the engine's folders, the add-on, and every file not named above. No new refusal and no refusal removed, other than the false one.

## Constraints

- Fail closed stays: a path whose identity cannot be read is treated as it is today.
- No new dependency. No `Number()` of a whole identity anywhere.
- Follow `local-gateway-ticket-identity.test.ts:26-28`, which already compares whole identities.

## Threat note (tier 3 only)

The guard decides which folder may be written from the window. Wrong one way, a person's own file is refused (today's bug). Wrong the other way would be worse: a change that makes two identities compare unequal when they are the same folder (a mount, a junction, another spelling) opens the data folder. The check must show both: different folders differ, and the same folder under another name is still the same. `sameFile` guards against a file swapped between check and use: rounded numbers let a swapped file with a near identity pass as the same; whole numbers close that.

## Skills to load

`tdd`.

## Done when

1. From `apps/desktop`: `pnpm exec vitest run --project electron electron/fs-ipc electron/plugin-files electron/local-gateway-ticket-identity` passes, on your machine and in the hosted run of your branch ("Joyfillia on Windows": read it with `gh run list --branch <your branch> --workflow "Joyfillia on Windows"` and `gh run view <id> --log-failed`; if `gh` is not signed in, say so and stop). In the hosted run no failing name appears that the list in `docs/engineering/what-is-built.md` ("The checks on a hosted Windows machine") does not have.
2. The new test fails on `main` and passes on your branch; the Report shows both outputs' last lines.
3. `pnpm run typecheck` and `pnpm run lint` are clean.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Given by the orchestrator: one function in `plugin-files-guards.ts` reads `dev` and `ino` whole and returns the identity as text; `identity` and `sameFile` use it; the test comes first.

## Report

- **Built:** `wholeIdentity` (`plugin-files-guards.ts`) reads `dev` and `ino` with `{ bigint: true }` from a path (followed or not) or an open handle, and returns `dev:ino` as text. The guard's `identity` and the ops' `sameFile` both use it. `Resolved` now carries `id`, the checked file's whole identity. Errors are handled as before (fail closed).
- **Today:** a Workspace beside the data folder is written. The data folder, and a folder with its whole identity, are still refused. A file swapped at the open for one whose `ino` differs only below 2^53 is refused (`outside-folder`), where `main` writes it and reads it.
- **Tests (written first, seen red):** `fs-ipc-data-folder.test.ts` > "tells folders apart by their whole identity…". New `plugin-files-identity.test.ts`: a near-identity swap is not written and not read; the same identity still is. Mount test: `home` read with `{ bigint: true }` only; what it asserts is unchanged.
  - On `main`'s code: `Caused by: Error: Joyfillia's own folder cannot be written from here.` / `Tests 1 failed | 8 passed (9)`. Identity file: `expected { ok: true, path: 'notes/a.md', …}` / `Tests 2 failed | 1 passed (3)` (the control passes).
  - On the branch: `Tests 9 passed (9)` and `Tests 3 passed (3)`.
- **Commands run (Linux, Node 26.13.1, pnpm 12.15.0):**
  - Done when 1: `Test Files 10 passed (10)`, `Tests 173 passed (173)`.
  - `pnpm run typecheck`: exit 0. It needs a larger heap here (`NODE_OPTIONS=--max-old-space-size=5500`): the 2 GB default runs out of memory.
  - `pnpm run lint`: `0 errors, 431 warnings`, the same count as before. My files: 0 warnings.
  - Engine check: prints nothing.
  - Mutation (identity made random): 4 tests fail, including the new one and the mount test.
- **Hosted run 46309883372 at `669d2fa012`:**
  - The app: `Tests 4 failed | 292 passed | 8 skipped (304)`. All 4 names are on the list (`git-ipc-places` ×2, `git-worktree-ops` ×2). `fs-ipc-data-folder.test.ts (9 tests)` passes, including the two names run 46304579247 lost.
  - The add-on: 15 failing names, all on the list's 17.
  - Not run there: `electron/plugin-files` and `electron/local-gateway-ticket-identity`. The workflow (out of scope) runs only `electron/fs-ipc` of the three paths.
  - The first hosted run, 46307894752 at `edcf05cbaf`, failed the new test: the guard asked under the long name `runneradmin`, while the stand-in knew only `RUNNER~1`. The stand-in now knows each folder by its real whole identity. The assertions are unchanged.
- **Change only noticed:** `gateway-connections-store.ts:662` (`mtimeMs:size:ino`) and `update-marker-gate.ts:153` (`hash(body, ino, mtimeMs)`): a rounded `ino` can't hide a change by itself. A replacement would also need the same `mtimeMs`, to about a microsecond, and the same size or body. An in-place rewrite with those already goes unseen today, rounding or not. Not changed.
- **Files changed:** `plugin-files-guards.ts`, `plugin-files-ops.ts`, `plugin-files.ts`, `plugin-files-hardening.test.ts` (one line), `fs-ipc-data-folder.test.ts`, new `plugin-files-identity.test.ts`.
- **Branch and commit:** `room/281-a-folder-s-identity-read-whole-opus-ccu8`, at `edcf05cbaf` and `669d2fa012`.
- **Not done:** none of the Done-when list was skipped. Two of its paths were not run on Windows (above).
- **Surprising:**
  - `plugin-files.ts` is not named in the brief, but the checked identity is read there (`resolve`): 3 small `JOYBOT:` edits.
  - `plugin-files-ops.ts` now imports from `plugin-files-guards.ts`, which already imports from it. The cycle is safe: both use each other only inside functions.
  - The commit hook needs `just`. I installed the version pinned in `pm/lock.json` and checked its hash. The hook was not skipped.
  - `git-ipc-places` > "an empty folder is made a repository…": agreed, the same short-name versus long-name difference (`runneradmin` against `RUNNER~1`). Not mine.
- **Next change:** easier. Identity is read in one function, and its type takes only whole stats. Any new comparison calls `wholeIdentity`. No debt left.

## Verification

**30 November 2026, the orchestrator, on the Owner's computer and on the hosted Windows run.**

- **The measure that started it** (this computer): 400 folders made side by side, 369 with an `ino` above 2^53, 2 pairs with the same rounded number.
- **Done when 1:** `pnpm exec vitest run --project electron electron/fs-ipc electron/plugin-files electron/local-gateway-ticket-identity` at `669d2fa012`: 10 files, 150 passed, 23 skipped. Hosted run 46309883372 at the same head, read by me: the add-on's failing names are all on `main`'s list (17 there), the app's job fails only `git-ipc-places` and `git-worktree-ops` (on the list), `fs-ipc-data-folder.test.ts` passes with the new test and the two that failed on `main`. The branch's copy of the workflow did not run `electron/plugin-files` there, so `plugin-files-identity.test.ts` is proven on this computer and on Linux, not on the hosted machine.
- **Done when 2:** with `main`'s three source files put back, the new data-folder test fails with "Joyfillia's own folder cannot be written from here" (run here at `edcf05cbaf`); the two swap tests fail on `main`'s code by the reviewer's run (284), not rerun by me.
- **Done when 3:** the types pass in the hosted run's "Types" step. `eslint` on the six changed files, here, in the merged checkout: exit 0. The whole `pnpm run lint`: not run by me (the worker's report: 0 errors).
- **Done when 4:** the engine check prints nothing, run on the merged checkout.
- **The diff read:** in scope but for `plugin-files.ts` (three small edits, needed to carry the identity, each with a `JOYBOT:` comment); no test weakened, no dependency, no secret.
- **Review 284** (Sonnet 5.5, another thread): pass with one should-fix, tests only: no near-identity test for rename, trash and the create-new write. Sent to the builder as a follow-up on the same branch; recorded on the board.
- **Not seen on the real app:** the refusal came and went with which folders were made when, so there is no step that shows it on demand; the proof is the measure, the tests and the hosted run.
- Merged to `main` on 30 November 2026.
