# Progress

Where the building stands, for a session that starts with no memory. What Joyfillia can do is in [what is built](../engineering/what-is-built.md); what comes after is in the [roadmap](../plan/roadmap.md). This page holds only the work in hand.

## Now

The orchestrator is thr_ibmsgk9igz (in the main folder), since 23 November 2026. [The board](board.md) has every job; this is the short form, as of 23:40 on 24 November.

- **On `main` today (`502d6272f4e` and docs after it, `VERSION` 118):** twelve waves of 24 November. The last: the first set joined with the kit's file calls (172), the faults of real-app round 3 (166), answer from the phone, the add-on's half (178), keys moved into the Vault (158, 179), the Vault on screen (159), what is sent to a cloud computer (177).
- **Joined in `jf-verify` on `verify/wave-15`, the full check running since 23:31 (VERSION 125):** a junction inside a Workspace is not a way out (173, passed review 180).
- **Two more holes on `main`, each being built at tier 3 with a security review by another model after:** an Agent can overwrite the add-on's store and so remove its own limits (183); nothing behind `cmd //c` is read (184, built on 173's branch).
- **Also running:** Loops on screen (185, reported; review 189); Mail (186, cloud); `Vault.match` and the cloud package's oracle (187, sent back once; review 188 reads the delta); real-app round 4 (190, the one real-app user).
- **Owed by the orchestrator:** the 17 slow tests alone on a quiet computer (`JOYFILLIA_SLOW_TESTS=1`), numbers into "what is built"; "what is built" for 24 November.
- **How a wave is checked:** `%TEMP%\jf-msgs\run-all.ps1` in `jf-verify` (80 to 90 minutes), then the diff read for the engine, packages, deleted tests, skips and keys, then `git merge --no-ff` in the main folder. A branch is joined with `%TEMP%\jf-msgs\join.ps1`. Before the long check, run `test_system.py`, `test_plugin_shelf.py` and `test_store.py` alone: they are where a join shows first.
- **The real app:** runs from the main folder, debug port 9222; 190 installs the add-on of `main` after counting Approvals as 0.

## Next

- Wave 15's check read and merged; 183 and 184 merge `origin/main`, are reviewed, then join. After them one debt brief: `history.py`, `vault_keys.py` and `folder.py` onto the seam (`system.py`).
- What round 4 finds becomes briefs. A way to repair a damaged store if 183 reports none.
- Next builders, each with a brief: stage 5 phase 8 (after 183 and 184; read brief 053's corrections), 10b the apps page, 11, 13, 15, 16, 17; `Vault.match` wired into publish, report, live titles and the phone; the phone's real adapter and its screen (needs a drawing); stage 6 phases 8b and 12; stage 7 phases 6b, 7c and 7d (certificates: the Owner), 16, 17; stage 4 phase 11; stage 8 phases 1, 4, 6, 8.
- Small jobs written down: the install sheet's choices are read-only where the drawing lets the Owner set them; "Open in the folder" on the Brain screen; fold `plugins/sheetApi.ts` into `plugins/api.ts`; 136's four later jobs; the guard's older `except` blocks that let through (183 takes the store's; the before-turn parts named in 179's Report remain); 096 and 100 still owe a review.
- The reviewers' Reports are on their own branches (`origin/room/1NN-…`), not on `main`.
- For the Owner, kept for the end: the list under "Needs the Owner" in stage 7's design; test certificates for 7c; `@tabler/icons` as a direct package; a later version of the engine under the app, to close the WebRTC lookup; whether to rotate the model key and messaging token seen in 023's chat; the drawings (per-action press for apps, sharing a plugin, the Library's words, comments' departures from JF-25, the Loops menu and words, the phone's screen, the install sheet's sentence about files given to a plugin); the money of a deleted maker's sales and the maker's share; the gateway on this computer runs as administrator; the reversal of "the Owner is asked before an Agent writes its settings" (now refused with no card).
## Done

- 023 and 025 (board Tasks on the plan), 026 (a Boss on the plan makes a Plan), 027 (a Budget for one Mission), with reviews 024, 028 and 029. Verified and merged on 22 November 2026.

- 019: a slow git call ends on time on Windows. Verified and merged on 21 November 2026.

- 015, with review 017: Get the latest and Share them. Verified on the real app and merged on 21 November 2026.
- 014: the right words on a hidden-history card. Verified and merged on 21 November 2026.
- 010 and 011, with reviews 012 and 013: copies and merging back; the history check. Verified and merged on 21 November 2026.
- 007, with review 009: the guard on a folder's hidden history. Verified and merged on 21 November 2026.
- 005: the Roadmap. Verified and merged on 21 November 2026.
- 008: Save and share, on screen. Verified and merged on 21 November 2026.
- 004: the history of a folder, with review 006. Verified and merged on 21 November 2026.
- 002: what the engine and Joyfillia have for stage 3 ([the ground](../engineering/stage-3-ground.md)). Verified on 21 November 2026.
- 001: the README says where Joyfillia stands today. Verified on 20 November 2026.

## Log

One dated line per session, newest last.

- 20 November 2026: the system was designed, approved and written; the baseline of the checks was taken at `8400f5a769`.
- 20 November 2026, later: the first end-of-session review; three edits applied at the Owner's word; the set-up was pushed to `main`; the work was handed over to a new conversation.
- 21 November 2026: stage 3's ground was read by a worker and verified; its design and two drawings were made for the Owner's yes.
- 21 November 2026, later: the Owner approved stage 3; 004 and 005 were started; the PC restarted, the main folder had been renamed, and every worktree's link was repaired.
- 21 November 2026, night: 005 and 008 checked on the real app and merged; review 009 found ways around 007's guard, which went back once; 010 and 011 briefed and started.
- 21 November 2026, morning: phase 2 finished; every security piece went back once or twice from a review by a different model before it was merged; 011 seen on the real app.
- 22 November 2026: 016 and 016c merged (a team of workers in copies, the wall holds a call it cannot check); board Tasks on the plan merged (023, 025) after review 024's block and two re-checks.
- 23 November 2026: 027 and 026 merged; 030 ruled by the Owner and built as 031, sent back twice after review 032; 033 built, 034 reviewing; strategic programming made the default; handed over to a new session with the Owner's direction to build the rest in parallel.
- 23 November 2026 (evening): eleven jobs built in the cloud and here, joined on Windows in one checkout; eight security reviews, two blocks, all sent back and fixed; drawings JF-17 to JF-30 recorded; the cloud allowance and a host restart each cut the work once, nothing lost.
- 24 November 2026 (night): ten jobs merged after a joined run on Windows (`63c9cfa6da0`, VERSION 75); nine reviews read; the key check and the guard's command reader each blocked a third time, so their rule was changed in the ledger (find accidents; a net with versions as the wall) and each rebuilt by a new thread; one signed format ruled; seven more builders started.
- 24 November 2026: third and fourth waves merged (VERSION 82, then 84); twelve reviews read, each block closed before its merge; 108 fails on Windows and goes to brief 129; the fifth wave (seven jobs) under check.
- 24 November 2026 (evening): waves 11 to 14 merged (VERSION 92, 104, 113, 118): the Vault and its screen, keys moved into it, sync, light mode, paid plugins, the second system, sales, the hidden save on Windows, rules for apps and Loops, the first set joined, the phone's add-on half, the cloud package; three holes found on `main` by reviews (a junction, the store open to an Agent, `cmd //c`) each given a tier 3 brief.
