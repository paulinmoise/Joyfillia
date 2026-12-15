# 331: review of a long merge that does not look like a failed one (brief 330)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer), own worktree. One test file at a time, never the whole suite: other runs may be going. Tools: from the root, in PowerShell, `. .\activate.ps1`. Never start the app.
- **Base:** `origin/main`; the work under review is `origin/room/330-a-long-merge-does-not-look-like-a-fa-xpr3`
- **Approach first:** no

## Goal

Say whether the change of brief 330 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/330-a-long-merge-does-not-look-like-a-fa-xpr3:docs/process/briefs/330-*.md` (find the exact name with `git ls-tree`)
- The diff: `git diff origin/main...origin/room/330-a-long-merge-does-not-look-like-a-fa-xpr3 -- joybot-engine apps/desktop`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3
- The ledger's rulings of 14 December 2026

## What to look at

- The new module `joybot-engine/addon/joybot/long_acts.py`: one act at a time per key. Can two merges of one team run at once (two starts in the same instant; a start while the first is ending; a start from another door, for example the old route or `teams.merge_done` called directly)? Is there any road into the merge that does not pass through it?
- What a person is told: can the team's state say "merged" when a merge failed or was cut short, or keep saying "going" for ever? What happens to a merge when the engine is stopped, killed, or restarted in the middle; is the folder left whole (brief 326's put-back) and does the next ask tell the truth? The builder says a merge's result lives only in the engine's memory: what does a person see after a restart, and can it mislead them into merging twice or believing unmerged work is merged?
- The thread the merge runs on: does it hold the store or a lock that the rest of the add-on needs (a hang of every Session of a Workspace)? Does an exception inside it get said, by kind, and never swallowed? Does it leak the words of an error (paths, a person's text) into a log?
- The route: permission is checked on the start as it was on the old call (who may merge a team); the state that is read back carries nothing a caller of another team or Workspace should not see.
- The existing tests that were changed (`joybot-engine/tests/test_team_api.py`, ten merge calls through a helper; the unsaved-folder test; three tests of the team's foot): compare each with `origin/main` and say whether any assertion was lost or softened.
- The screen: `team/merging.ts` and `TeamPanes.tsx`. Can it show "Merging…" for ever, or hide a refusal the add-on gave in words?

- For each road in the brief's Threat note: is it really closed? Try to break it with a probe or a test of your own (do not commit it; describe it so it can be repeated).
- The code standard: which rules of part 3 does the diff break; did a debt of part 5 grow; does the rule have one owner.
- The tests: do they fail without the behaviour; do they go through the public door; was any existing test weakened, and where an existing test was changed, does it still assert what it asserted.
- Secrets, logs (kinds and counts only), words a person reads (plain, no other product named).

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

**Verdict: pass with should-fix.** No hole, no lost data, no rule broken at a trust boundary. Two should-fix, a few notes. Reviewed `origin/room/330-…-xpr3` against `origin/main` (Sonnet 5.5, high, 14 December 2026).

**1. Should-fix, certain: a clash's file texts ride in every poll of the list.** `plugin_api.py:1713` (`_team`, used by `_line` at 1752) now carries `merge.result`, and for a clash that holds `files`: both versions of each file, up to 300,000 characters each, up to 200 files (`history_copies.py:47-49`). The list is polled every 5 s and `_line` says it carries "no Task's own words". The state stays until the engine restarts or the next merge, even after "keep the folder's version" resolved the clash.
Shown: a scratch test (a team whose two copies differ from the folder in one 270 KB file, one merge, then `GET /missions?today_from=2020-01-01T00:00:00Z`): `LIST BYTES before 856 after 562915`, clash true. Ceiling about 120 MB per poll.
Smallest fix: `_line` sends `merge` without `result.clash.files` (position, agent, title stay); when the foot sees a watched merge end in a clash it reads the page (`GET /missions/{id}`, which keeps the files) once, for the clash card.

**2. Should-fix, likely (read from code and the existing test; the screen test was not run): an end nobody was watching says nothing.** `team/merging.ts` `watchMerge` (`watch === null` returns no news) and `TeamPanes.tsx:186` (`watchMerge(null, merge).watch`); the test "does not show the end of an earlier merge as news" fixes that in place. A merge that ends with a clash, a refusal or a failure while the window was closed, another Session was shown or the foot was not mounted shows no sentence and no clash card: the workers still read "done", the button is back, nothing says why. After an engine restart in the middle the same: `merge` is null, and the foot lets go after two asks in silence. It never says "merged" falsely (each worker's state comes from the store), and a second press cannot double-merge (a merged copy is gone, so it is read as "no longer there", note below). But the constraint "the screen shows the true state when it next asks" is only half kept.
Smallest fix: keep the run ids already shown (a module-level set); on any ask, an act that is not going, is not yet shown, and holds a clash, a refusal or a failure is shown once. A plain success needs nothing: the workers' states say it.

**Notes (no fix needed to merge)**
- `long_acts.py:50` refuses on `thread.is_alive()`, `state` reads "ended" on `answered`: for a moment after the end a press is refused "being merged now" while the list shows the end. Harmless; use one predicate.
- The thread is not a daemon: a graceful stop of the engine waits for a merge that hangs. A killed engine cuts the merge with no put-back (326's put-back runs on errors only); that was true of the old call too. Not probed.
- A merge killed between `merge_copy` and `books.end_copy` leaves a copy that is gone but not ended; the next merge says "its work was not merged" (`teams.py:314`) though it was. Old behaviour, a microsecond window.
- Code standard rule 4: `plugin_api.py` 3265→3288, `TeamPanes.tsx` 224→242, `team/api.ts` 337→349, `teams.py` 411→413 grew (the builder says so). Rule has one owner (`long_acts.py`; `team/merging.ts` for the foot). No debt of part 5 rose.

**The roads of the Threat note**
- Two starts in one instant: 40 threads on a barrier into `long_acts.start`: 1 started, 39 refused. A start while the first ends: see the first note, refused, never two. The merge is reached only through `_merge_now`; `teams.merge_done` has no other caller (grep). The Session copy door (`plugin_api.py:887`, `session_copies.py:310`) goes to `merge_copy`, which `one_at_a_time` guards per folder (so two teams of one Workspace too): by reading only.
- Store held? `_merge_now` keeps its store open for the whole merge, but the store takes `BEGIN IMMEDIATE` per write only: during a held merge `PUT /missions/1/budget` answered 200 in 0.06 s and the list 200.
- Errors: a `RuntimeError` with a path in its words and an `HTTPException(503)` raised in the merge both read `failed: true`; `problems.jsonl` holds only `"error": "RuntimeError"` / `"HTTPException"`, no words. A refusal's words are kept as said, as the old 422 showed them.
- Permission: the route is unchanged and `_a_team` (409 for a non-team, 404) still runs before the start; the start answers `{run, going}` only; the state is read per team in its own list line.
- Tests: the changed ones keep their assertions (10 calls through `merged()`; the unsaved-folder test now reads `refused` for the same words instead of the 422 status; the empty-merge test asserts the same dict plus `failed False`). Mutation: `raise ValueError(busy)` replaced by `pass` makes 2 of 11 `test_long_acts.py` tests fail.

**Ran:** `test_long_acts.py` 11 passed; `test_team_api.py -k "merge or clash or only_a_team or kept_after"` 17 passed (312 s); the engine-untouched diff 0 lines; the probes above (scratch, deleted, not committed). **Not run:** all screen tests, typecheck, eslint (this worktree has no `node_modules`: `vitest` not found), the rest of `test_team_api.py`, a real app, a killed engine.


## Verification

15 December 2026, the orchestrator. The report's branch changed one file, merged. Both should-fix were real: the list's size was measured again on the real app after the fix (2,779 bytes with a clash in it), and brief 330 went back once for them. Nothing of the review was run again by me beyond that.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
