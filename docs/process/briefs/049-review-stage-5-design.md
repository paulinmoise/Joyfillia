# 049: a second reading of stage 5's design and plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You read and you write findings; you change no design, plan or code.

- **Tier:** 3. The design it reads handles what tier 3 names
- **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, in the cloud. A different model from the one that wrote the design
- **Base:** `main`
- **Approach first:** no

## Goal

Stage 5's design and plan were written by one worker and read by the orchestrator. Builders start from them the same day. Find what is wrong with them before it is built: a wall that does not hold, a rule with two owners, a phase that cannot pass its own check, a claim about the engine that the engine's code does not bear out, two phases that will collide, a choice made for the Owner that he alone should make.

The two questions. Today's problem: a design read once by its own side. The next change: every finding names the one place in the design or plan to change, so the fix is one edit and the builders are told once.

## Read first

- `CLAUDE.md` (the security bar; the tiers), `docs/GLOSSARY.md`
- ``docs/engineering/stage-5-ground.md``, ``docs/plan/stage-5-design.md``, ``docs/plan/stage-5-plan.md``; ``docs/decisions/0005-an-agents-computer-this-one-first-then-the-cloud.md``; ``docs/process/briefs/031-agents-on-a-key-run-at-low.md``
- The engine's and the add-on's files the ground names, wherever a claim decides the design: read the code, do not trust the ground
- `docs/decisions/ledger.md` from 20 November 2026 to its end, for rulings the design must not contradict

## What to look for

- The Vault: can a program at Low, an Agent on the plan, or a connector's result reach a value, by any path the design leaves (the secret source, a command's environment, the scrubbing of output, a value split or encoded in output, the page field, an error text, the move of keys and its half-way states)?
- The rules for apps: is `a tool reads only when its app marks it read-only and its name holds no writing word` enough; can an Agent add or change a connector by a tool or route the design did not list; does the address check hold against a name that resolves differently later?
- Loops: can a run nobody watches spend, send or install by a path the guard does not see; how does the guard know a run is a Loop's?
- Joyfillia's own browser and the Mail connector: are they the smallest thing that works, and what do they open?
- Choice 8 narrows a ruling of the Owner's own (20 November 2026): say whether it must wait for him.

Also, for every stage: a threat the threat model leaves out; a check that would pass while the wall is open; something that would run on sample data; a new dependency not named; another product's name or work; a phase whose "waits on" is wrong, so that it starts too early or needlessly late.

## In scope

"Report" in this file, and nothing else.

## Not in scope

Every other file. Running the app. The data folder.

## Done when

"Report" holds a verdict (build as written; build, with the should-fix findings sent to the builders; or stop these phases until fixed, naming them) and the findings, most serious first. Each finding: the file and line of the design or plan; what is wrong; the code that shows it (path and line) where it rests on the engine; how serious (blocks, should fix, note); how sure (certain, likely, unsure, and what would settle it); the one edit that would fix it. 60 lines at most. Commit the brief on your branch and push the branch.

## Stop and report if

- the documents named are not on your base

## Report

**Verdict: stop phases 8 and 13 until fixed; build the rest with findings 3 to 7 and 9 to 12 sent to their builders now (3, 4, 6, 7 and 11 are day-one phases).** Read from the code of `origin/main` on 23 November 2026; nothing was run. Not found: any path for a connector result to reach a value other than through the ones below.

1. **Phase 8, design 117-121, choice 12, plan 101-109. Blocks.** Certain. The value sits in a command's environment, so the command can send it (`curl`), write it to a Workspace file (Save and share then publishes it) or print it encoded; the scrub is exact-match only. "A model never receives a value" and JF-20's "No Agent ever reads them" are false. Fix at design 121: each use of `$VAULT_X` asks (the card shows the command) unless the entry names the one host it is for and the command's only target is that host; refused in a Loop and a Task (they are missing from design 129); JF-20 says "an Agent's program cannot read the Vault's files; a key you let a command use, that command can send".
2. **Phases 4 and 8, plan 62, 101. Blocks phase 8.** Certain. Both register `transform_tool_result` (the wrap and the scrub); the engine takes the first string and drops the rest, each callback gets the original (`model_tools.py:873-889`, `tools/terminal_tool_result.py:135-148`). Both hooks are fail-open: an error leaves the value in. `post_tool_call` fires with the raw result first (`model_tools.py:985`); the bridged connector batch returns with no transform (`model_tools.py:938`). Fix at plan 11 (where code goes): `vault.py` owns the one result hook, calling the wrap and then the scrub, fail-closed (an error replaces the whole result); also register values with the engine's exact list (`agent/redact.py:54-91`) so spill files are covered.
3. **Phase 4, design choice 4 (173), plan 62. Should fix.** Certain. `outside.py:666` reads only the text after the last `__`: `mcp__x__send__ok` reads "ok" and is not held; a name over 64 characters is cut to 55 plus a hash (`tools/mcp_tool_schema.py:172-183`) and the word can fall off. A deny-list of words misses `archive`, `move`, `trash`, `dispatch`, `purge`, `execute`, and "ask before it sends or deletes" is word-based too. The read-only mark is rewritten on every `tools/list_changed` (`tools/mcp_tool_registration.py:84-87`, `tools/mcp_tool_health.py:154`), so a server can turn a tool "read-only" later. Fix at plan 62: a call reads only if the hint is true AND its original tool name (from the engine's registry, not the prefixed name) starts with a reading verb; everything else "changes" and asks when the switch is on; a tool not on the list the Owner last saved starts off.
4. **Phase 4 and 10a, design 102. Should fix.** Certain. `outside.py:669` knows mail by `"mail" in tool_name`: an app the Owner calls "Work" gives a generic send that names the first `to` only, no cc or bcc. A typed name "Mail (work)" becomes `Mail__work_` (`mcp_tool_schema.py:150`), and two names can collapse into one. Fix at plan 62: apps.py picks each entry's engine key itself (`joybot_mail_1`, no `__`), maps a call to its app by that key and builds the Mail card from the app's kind; the Mail server takes fixed fields only (to, cc, bcc, subject, body), no attachment by path.
5. **Design 100-106, 187 (choice 18), 175 (choice 6). Should fix, the Loop default and JF-21 do not work as drawn.** Likely (settle: which Agents JF-18 means). An Agent on the plan is offered only the tools of the servers in the program's settings and sends nothing (`plan_session_server.py:3-6`, stage 2 design item 6). Apps, `cronjob_manage` and the guard's `_before_tool` never reach it, yet a Loop defaults to the plan and "Check the support inbox" is drawn. Fix at design 100: say apps are for Agents on a key only (and change the default and the drawing), or add a plan-program tool server, which is a new unplanned phase.
6. **Phase 4, design 100, plan 62. Should fix.** Certain for the code, likely to be reached. The address is checked once, at add. The engine's connector transport follows redirects (`tools/mcp_tool_transport.py:469, 554, 582`) and no `mcp_*` file checks a private address, so a name that later resolves to `127.0.0.1`, or a 302 to the dashboard's port, is reached. Fix at plan 62: the guard resolves the host before every call and refuses a private one; record the redirect remainder in known issues and tell the Owner.
7. **Phase 6, design 129, plan 80. Should fix.** Certain. A job is more than a sentence: `script`, `no_agent`, `monitor_script`, `monitor_url`, `enabled_toolsets`, `workdir`, `deliver` (`cron/job_definition.py:13-19`, `tools/cronjob_tools.py:906-913`); the scheduler runs a script and fetches a monitor URL with no guard. The per-run Budget hangs on Joyfillia's row, so a job from `cronjob_manage` after a yes, or from the engine's own schedules page (`apps/desktop/src/app/cron/`), has none. Fix at plan 80: `loops.py` keeps an allow-list of job fields and refuses the rest, the card shows every field, and a job with no row gets the default Budget and the same refusals; keyed on the cron context (`guard.py:611-622` imports `tools.approval._unattended_contexts`, private; it fails towards asking, so add a test that fails if it disappears).
8. **Phase 13, design 127, choice 20, plan 183-190. Blocks.** Likely (settle: start the browser and read its port). A driver on `websockets` means a debugging port on loopback; a Low program can find and drive the signed-in browser and read its cookies, the door 031 closed for the app (ledger, 22 November). Also: no scheme limit (`file:`, `javascript:`, `chrome:`), the private-address check is by URL only (as 6), downloads are open, Enter in a field sends a form without a click (choice 21), and what a step is (a submit, an email field) is known only inside the server while `browser_rules.py` sits in the engine, with no named way to raise the card. Fix at plan 183: `--remote-debugging-pipe`; http and https only; every request and redirect checked with the browser's own request hook; downloads off; the rules module imported by the server, which asks the guard as `plan_session_server.py` does.
9. **Phase 11b, design choice 8 (177) and 204, plan 156. Should fix.** Certain. Choice 8 narrows the Owner's own ruling, and it must wait for him: ledger, 23 November, item (1) says the button is built switched off, while design 204 says it "reads nothing until pressed" and 11b has no off switch. Fix at plan 156: the same off-in-code constant as phase 16, changed only on his yes; and keep the scheme, host and path of an address only (`~/.claude.json` holds tokens and `?api_key=` in the same file; one with a query or user part is "Not yet").
10. **Phase 2, plan 46 and 29. Should fix.** Certain. The one check of the wall is "unreadable to a Low child (Windows only, skipped elsewhere)", and the phase says "Without the real app: yes": a builder on Linux passes by skipping. Nothing is said if Low can also read the Credential Manager entry. Fix at plan 46: the Low test runs on the Owner's computer in the orchestrator's verification, a skip counts as a fail, and phase 1 stops for the Owner if neither store holds.
11. **Phases 3 and 4, plan 52, 62, design 111. Should fix.** Certain. "Does this connector call send, delete or spend" has three owners: `outside.py:595` (`_WRITING`), apps.py (choice 4), actions.py (choice 16). Phase 4 raises "a spend" but does not wait on 3. And `outside.classify` still holds every send whatever the app's switch says (`outside.py:664-675`), so "off" changes nothing for sends. Fix at plan 52: apps.py owns connector tool kinds and replaces `_WRITING`; actions.py covers terminal and file steps only and asks apps.py about a spend.
12. **Plan 12, 156, 188. Should fix.** Certain. Phases 3, 4 and 6 start together and each says "the first to land adds the seam": three builders write it at once. `apps_api.py` is touched by 4, 11b and 13, against "doors in their own file". Fix at plan 12: phase 3 owns the seam, 4 and 6 rebase on it; browser doors go in `browser_api.py`.
13. **Phase 15, plan 203-217, design 131. Should fix.** Likely (settle: from a Low command, run the driver's `status` on its default pipe). The driver is a daemon on a named pipe, kept alive by a task from sign-in (`tools/computer_use/cua_backend_daemon.py:98-131`, `cua_backend.py:205-211`); a Low program that reaches it clicks with no card. The design says only that Low cannot start it. Fix at plan 217: add a sixth check, "a Low program cannot reach the driver's pipe"; if it can, stop.
14. **Notes.** (a) Deleting is caught by command name (`folder.py:233-240`): `python -c`, a script or `git clean` delete unseen, so design 112's "the Done list names every file" is not complete; the net is the folder's history. (b) Sign-in tokens are per profile (`tools/mcp_oauth.py:413-430`): "Mutoni and Stella may use it" may mean two sign-ins; add this to phase 1 question 4. (c) A card's picture of the screen is kept in the store; say for how long. (d) Phase 3's real-app proof on a key needs 031. (e) Phase 7 waits on 031 and does not need it.

## Verification

(The orchestrator writes this.)