# 284: review of "a folder's identity, read whole" (281)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: the guard on file writes
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the diff `main...origin/room/281-a-folder-s-identity-read-whole-opus-ccu8`
- **Approach first:** no

## Goal

The guard told folders apart by `dev` and `ino` read as ordinary numbers; on Windows two folders could round to one, so a Workspace file was refused as "Joyfillia's own folder". The diff reads the identity whole in one function. Say whether it is right, and whether it opened anything.

## Read first

- `docs/process/briefs/281-a-folders-identity-read-whole.md`, whole, with its Report
- The diff: `apps/desktop/electron/plugin-files-guards.ts` (`wholeIdentity`), `plugin-files-ops.ts` (`sameFile`, `identityOrNull`, `refuseMoved`, `refuseChanged`, the exclusive write, the move), `plugin-files.ts` (`resolve`), and the three test files

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents.

## Constraints

Look for, by name:

1. **Both directions.** Different folders now differ. Is there any path where the same folder under another name (a junction, a mount, another spelling, a short name) now reads as different and so is let through where it was refused before?
2. **Two reads where there was one.** `resolve` reads the whole identity and then `lstat` separately; the root reads `stat` and then the identity. Between the two a path can be swapped. For each pair: which outcome can a swap produce, and is every one a refusal? The same for `refuseMoved` (the handle's identity and the path's).
3. **`null`.** `sameFile(null, null)` is false by the new code. Find each caller: is "no identity" always a refusal, and never "nothing to compare, go on"?
4. **Errors.** `wholeIdentity` throws what the read throws; `identity` turns that into null; `identityOrNull` only for a missing entry. Is any error now swallowed that was a refusal before, or thrown where a result (`ok: false`) was promised?
5. **Other comparisons by `ino`** left as numbers anywhere in `apps/desktop/electron/` (the worker left two that only notice a change: agree or not, with the reason).
6. **The tests:** does each new test fail on `main`'s code (run it against `main`'s three source files) and does any assert less than before? The engine's mount test was changed by one line: is what it asserts unchanged?
7. Anything weakened, a dependency, a secret, debug code.

## Threat note (tier 3 only)

Wrong one way, a person's file is refused. Wrong the other way, the data folder, or a file outside a granted folder, is written through a second name or a swapped file.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), and the smallest fix; what you could not check (Windows itself). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

**Verdict: pass with one should-fix (tests only). Nothing blocks.** Reviewed `main...origin/room/281-a-folder-s-identity-read-whole-opus-ccu8`. Linux, Node 24.22.1 (repo wants 26; installed with engine-strict off).

**Ran**
- Branch: `vitest run --project electron electron/fs-ipc electron/plugin-files electron/local-gateway-ticket-identity` -> `Test Files 10 passed (10)`, `Tests 173 passed (173)`.
- `main`'s three source files put back, new tests kept: `Tests 3 failed | 37 passed (40)`. Failing: both swap tests in `plugin-files-identity.test.ts` (`expected { ok: true, … } to match { ok: false, error: 'outside-folder' }`) and the data-folder test (`Joyfillia's own folder cannot be written from here.`). The identity file's third test (same identity still the same) is a control and passes on `main`, as designed. Branch files restored; tree clean.

**Constraints, by number**
1. **Both directions: nothing opens.** `${dev}:${ino}` from bigint is, below 2^53, the same text as from numbers; above it the text is exact, so only false equals go away. A junction, mount or short name has the same real `dev`/`ino`, so it still matches (the mount test and the data-folder mirror case, both pass). The only other place an identity string is built is `plugin-files-guards.ts:205`; no mixed forms. `roots.map(identity)` passes extra args, but `identity` takes one (`:213`), so `follow` is never set by an index. Read, plus the runs above.
2. **Two reads: every swap outcome is a refusal or harmless.**
   - `plugin-files.ts:283` (root: `stat` then id): `id` is never used for a root; `requireFile` refuses folders, `requireChild` refuses the root. Harmless.
   - `plugin-files.ts:319-321` (id by `lstat`, then `lstat`): file→link swapped between gives a refusal at `:322`. File→other file gives `id` of the old one with `stat` of the new; `refuseMoved` then finds `opened != id` and refuses. Link→file: `opened != id`, refuses. One change: `main` took that swap (both from one lstat), the branch refuses. Fail closed, no fix.
   - `plugin-files-ops.ts:164-171` (`refuseMoved`): a second `fstat` of the same handle cannot differ; the path read is after the realpath as before.
3. **`null`:** the 5 callers (`ops.ts:169,182,272,273,462`) all refuse on null. `:273` unlinks only on a true match, as before. `resolved.id` is null only where `stat` is null, and those paths return earlier. No "nothing to compare, go on".
4. **Errors:** `identity` still swallows to null as before; `identityOrNull` rethrows all but ENOENT like `lstatOrNull`; the rename check still `.catch(() => null)` as `main`. In `resolve` the raw throw is the same one `lstat` threw. Nothing swallowed that was a refusal; no throw where `ok:false` was promised.
5. **`ino` as a number left:** only `gateway-connections-store.ts:662` and `update-marker-gate.ts:153`. I agree with the worker: rounding alone cannot hide a change; a replacement also needs the same `mtimeMs` (and size / body). `desktop-plugins-root.ts:204` `sameFile` compares bytes, not identity.
6. **Tests:** new ones fail on `main` (above); no assertion removed. The mount test's one-line change (`{ bigint: true }`) keeps its assertions (`protected` on every op); on Linux it is invisible (passes on `main`'s code too), it matters only on Windows.
7. No weakened check, dependency, secret or debug code. `plugin-files.ts` is not named in the brief, but the worker said so and its three edits are `JOYBOT:`-marked.

**Finding (should fix)**
- `plugin-files-identity.test.ts`: only existing-file `writeText` and `readText` are tested with a near identity. The same change also sits in rename's landed check (`ops.ts:459-462`), `refuseChanged` (`:182`, used by rename and trash) and the create-new `wx` path (`:268-273`) with no near-identity test; a typo there would pass. How shown: read, not run (mutation not tried). Smallest fix: one test each for rename and the `wx` create, with the same stand-in. Likely, not certain.

**Notes**
- `ops.ts` ↔ `guards.ts` now import each other. Both use the other only inside functions, and the tests load fine; I did not check the packaged Electron bundle.

**Not checked:** Windows itself (real >2^53 `ino`, ReFS, junctions, hosted run); the tests there use a stand-in disk. Done-when 3 (`typecheck`, `lint`) and 4 not run by me. Hosted run 46309883372 is the worker's, not rechecked.

## Verification

30 November 2026, the orchestrator: the Report read whole. Its run against `main`'s source files matches mine for the data-folder test. The should-fix (near-identity tests for rename, trash and the create-new write) went to 281's builder as a follow-up. Nothing in the Report blocks; 281 merged.
