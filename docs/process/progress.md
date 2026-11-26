# Progress

Where the building stands, for a session that starts with no memory. What Joyfillia can do is in [what is built](../engineering/what-is-built.md); what comes after is in the [roadmap](../plan/roadmap.md). This page holds only the work in hand.

## Now

The orchestrator is thr_ibmsgk9igz (in the main folder), since 23 November 2026. [The board](board.md) has every job; this is the short form, as of 21:20 on 26 November.

- **On `main` (`a6bf9e9e8bd` and docs after it, `VERSION` 148):** twenty-two waves. Since wave 19: a plugin with the Owner's own account (215, wave 20); the Vault says where a login goes and counts every hand-over (224, 227, wave 21); the engine's process stands in an empty, closed folder (223, wave 22). ["What is built"](../engineering/what-is-built.md) is up to wave 21.
- **Open on `main`, tier 3, in known issues:** the ways past the wall listed under "On `main` since wave 19". Nobody is told the guard cannot be switched off until they are merged shut.
- **The guard's stack is not on `main` and fails on Windows.** 219 + 230 (command lines; review 221: pass with should-fix) and, on top of 219, 220 + 228 + 229 + 232 (tool calls; review 222 round 10: pass with should-fix, after the design changed to **one reading**, ledger 26 November). Every round was on Linux. Joined here (`verify/wave-23`, `verify/wave-23b`), the guard's own test files fail on Windows: see known issues. 230's builder (thr_gjgvwn2cw4) is on its second and last send-back: one line of the 85-line table, 21 in `test_guard_from_outside.py`, 3 in `test_guard_actions.py`. 232's builder (thr_bywz8fjp5s) is on its second and last: two tables of `test_tool_lines.py`; it then takes 230's fix by a merge.
- **Ruling of the evening:** a change to the guard is run on Windows by the orchestrator when the builder first reports, before the reviewer's first round.
- **How a wave is checked:** `run-all.ps1` in `jf-verify`, about two hours. Known flakes are in known issues (two add-on tests on time; two platform test files). Scripts: never keep a path in `$root` (the tools' set-up overwrites it); write long checks to a file from a detached process, a shell call ends at ten minutes.

## Next

**The Owner's direction of 27 November 2026 governs (ledger, that day). Read it before anything below.** No new feature briefs; stage 8 parked; ask before more than 4 workers.

1. Wave 23: read `%TEMP%\jf-msgs\verify-all.txt` (ended about 00:50 on 27 November). If it holds: diff, merge (`VERSION` 149). If not: parked. 234 is parked. 232 waits for the Owner's word (recommended: merge).
2. Real-app round 5 on a new data folder from the first run, before any build brief. Walk every screen of Settings and list every string that names the engine, its maker or its cloud; find what "send diagnostics" sends and to whom, and switch it off.
3. Security core, each tier 3 with its approach first, in order: the one path module; file tools and connector tools at Low, then the one reader; the fuzz test on Windows; the threat model page.
4. Designs for the Owner's yes: the first run (a plan beside the key; "another provider"; the key-file sentence); failure screens in Joyfillia's words, "Joyfillia couldn't start" first; the shelf with no "talks to" and account and paid plugins marked not working.
5. Code quality: tests through the guard's public hooks; then the hook as an ordered list of rules; the lint gate for the security path, counted daily.
6. Speed and proof: Windows-only tests skip elsewhere with a reason; the two CI jobs with their cost (wait for his yes); cards per ordinary session; the trial merge of the engine's next release; the package's own name, author and address.
7. Every day: the one page for the Owner and the cloud spend.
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
- 25 November 2026: waves 15 and 16 merged (VERSION 125, 129); stages 4 and 6 had their closing security reviews, each finding given a brief; five rulings on the guard (the system's wall, the reader certain or asking, the net between Workspaces, the record outside the store, the hooks' time); real-app round 4 found three dead first-set plugins and keys that never reached a plugin; the account's weekly limit stopped the workers for 17 hours.
- 26 November 2026: waves 17 and 18 merged (VERSION 138, 141); the guard's five jobs each passed a security review by another model (183 with 211, 184, 196 with 209 and 218, 212, 214); six rulings; two lines of the guard meet in one file and are joined by a brief of their own; Windows showed four things the cloud could not.
- 26 November 2026, afternoon: waves 19 and 20 merged (VERSION 145, 146); the reviews of the join and of the tool table found three ways past the wall that are on `main`; the same workaround seen a fifth time became two design fixes (the engine stands in an empty folder, 223; an unknown tool is held unless its values are text, 228); two builders reached their two send-backs and fresh workers took over.
- 26 November 2026, evening: wave 22 merged (223, `VERSION` 148); the design of the tool-call guard changed to one reading (232), review 222 round 10 passed it; wave 23 (219 + 230) and 232 failed on Windows at the join and went back with the output; ruling: a guard change is run on Windows before it is called reviewed.
- 27 November 2026, 00:30: the Owner set a new direction (local-only beta, a smaller security core, real-app round 5 first, a daily page, 4 workers); recorded in the ledger; 234 parked; the plugin proxy written into known issues.
- 27 November 2026: wave 24 merged (220, 228, 229, 232; `VERSION` 150) after the full check on Windows; one real failure found and fixed (arguments nested too deep raised out of the hook). Next: real-app round 5 on a new data folder.
- 27 November 2026, morning: real-app round 5 (brief 236) part done on a new data folder: an app started at High cannot talk to its engine (the Owner's computer has account control off); the failure screen shows the engine's words and a command; 15 lines in Settings name the engine's maker; the first run stops at the key. A working session waits for a model key.
- 27 November 2026, 08:00: round 5 done with a model key (brief 236): the Chief of Staff cannot work in a new Workspace; 0 to 3 cards a job; target proposed: 0 cards inside the Workspace's folder. Brief 238's approach merged (a key between the app and its engine); brief 239 builds it; 237a (path module, slice one) still running.
