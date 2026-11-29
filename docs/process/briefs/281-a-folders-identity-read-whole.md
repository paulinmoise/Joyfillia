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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
