# 310: review of a freer level being confirmed in Joyfillia's own window (brief 304)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a change to permissions: which roads can make an Agent ask less
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/304-approach-a-freer-level-confirmed-in-5cb8` at `9af389e7a4` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Brief 304 closes the road from the app's window to an Agent that asks less. A change that loosens (to "Changes freely", away from "Reads only", onto a plan that asks less, a default for new Agents, a team start) is no longer taken from the app's window: main holds it (`setting-door.ts`), shows the question in Joyfillia's own Approval window (drawing JF-33, words in the ledger of 7 December) with the same press rules as a card, and sets the engine itself only after a person's yes. The ledger's rule: nothing moves an Agent to asking less unless a person answered in Joyfillia's own window or confirmed a default that covers it.

Say whether any road is left by which code in the app's window, or a command at Low that drives it, makes an Agent ask less with no person's yes; whether the question can mislead about what changes and for whom; and whether a person can be left unable to change a level at all.

## Read first

- Brief 304 with the builder's Report, on the branch; the ledger of 6 and 7 December; "Changes freely from the app's window" and "The Approval window" in `docs/process/known-issues.md`; reviews 300 to 302 and 306 on `main`
- `apps/desktop/electron/setting-door.ts`, `asking-level.ts`, `api-door.ts`, `socket-door.ts`, `socket-relay.ts`, `approval-door.ts`, `approval-window.ts`, `approval-words.ts`, `approval-dialog/`, the wiring in `main.ts` and `preload.ts`
- `apps/desktop/src/plugins/joybot/loosen.ts`, `chat/AsksFirst.tsx`, `plans/api.ts`, `screens/AiAccounts.tsx`, `SplitDialog.tsx`, `AccountAgents.tsx`
- `design/screens/JF-33-confirm-a-freer-level.png`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. The Owner's terminal in the app's window (brief 308). What the reviews named above and known issues already list.

## Constraints

Look for, by name:

1. **Every road to asking less.** List each engine call, on both doors (the API door and the socket), that can change `approvals.mode`, the reads-only flag, a plan's level, the default for new Agents, a team's start, or anything else that decides whether a card is shown (a per-Agent or per-conversation override, an allow-list, a "remember" or "always" answer, a config file write, a profile switch, a command typed as a message, a slash command, an import or restore, a second window, a deep link). For each: is it judged by main, and by which rule? A road that is not on the list is refused by default: check that, not only the ones named.
2. **The rule "this loosens".** One owner (`asking-level.ts`)? Every pair of from and to: which need a yes. What does an unknown, missing, mis-cased or new value count as (it must count as loosening)? Is the "from" read by main from the engine, or taken from the page? Time of check against time of use: the level changes between the question and the yes, two questions for the same Agent, a yes for a question that was replaced.
3. **What main sets.** After a yes main writes the engine itself: exactly what was shown, for exactly who was shown? Can the page choose the Agent, the value or the scope after the question was built? What if the write fails, or half of a team's writes fail: what does the person read, and what state is left?
4. **The window and its press rules.** The same rules as a card (first second, in front, a real press, Escape and the close box mean no)? A card and a setting question waiting together: order, count, can one be answered as the other, can a setting question hide a card for ever or be used to make a person press yes on a card?
5. **The words.** Names of Agents, plans and teams are data: every sign that changes what is read (direction marks, zero-width, line breaks, look-alikes, a name that reads as part of the sentence), a very long name, 60 signs cut mid-pair. Does the sentence always say the truth about what changes ("Changes freely" as corrected on 7 December)? New Agents and a team of one.
6. **Tightening stays free.** A change to asking more needs no window: check it cannot be dressed as one that loosens, or the other way round.
7. **Nobody stuck.** The window fails to show twice: the level stays, the person is told. Can a person always still tighten? Can a flood of setting questions from the page keep the window up or bury a card (a limit, one per Agent)?
8. **The tests.** Run them. Loosen ten rules of this brief; does a test fail each time? Name the tests that were changed rather than added, and why.

## Threat note (tier 3 only)

Wrong one way, a command at Low switches an Agent to "Changes freely" through the app's window and then runs anything with no question: the whole Approval is void. Wrong the other way, a person cannot set a level any more, or says yes to a sentence that names another Agent or another level than the one changed.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 45 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found (point 1 as a list of roads); what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

6 December 2026, Sonnet 5.5, high. Read at `9af389e7a4`; ran its tests; changed no code. **Verdict: block.** Two roads to asking less with no yes are open; the rest holds.

**Findings** (file lines are on the 304 branch)
1. **Block, certain (run). A team ask names its own "lead"; any Agent already on the plan will do.** `setting-door.ts:278-296`: a worker whose level after is no freer than `max(own, lead)` is written with no question; the lead is the page's word (`SplitDialog.tsx:174` sends `boss.id`; `readAsk` checks only the shape). Probe: `team{lead:'A' (on plan), agentIds:[B,C]}` gave `changed`, 0 questions, `thinks plan` written for B (Asks first) and C (Changes freely). So code at Low that has one Agent on the plan puts every other Agent on it. The test `setting-door.test.ts:531` fixes this as wanted. The ledger (6 Dec) says one ask for the whole start, not a free pass past the lead. Fix: drop the `now` list; ask for every worker that loosens (main cannot know the team). If a free pass is wanted, main must read who the lead of those workers is from the add-on, not the page. Partial writes also stay unsaid: a "kept" or "failed" after `now` were written leaves those workers on the plan, and the person is told nothing.
2. **Block, certain (run). An Agent on the plan can be given "Changes freely" with no question, then put back on a key from the window.** `setting-door.ts:306`: `freedom(on plan)=3` whatever the engine level, so `level smart` for an on-plan Agent (3 to 3) is written at once. `PUT thinks key` is a careful value the window may write, and `to_key` restores only `model` (`plan.py:689`, `plugin_api.py:1451`), so `approvals.mode: smart` stays: the Agent is at Changes freely on a key, never confirmed. Probe: `level smart` on an on-plan Agent, `changed`, 0 questions, engine `smart` written. Fix: in `loosens`/`judge` compare the engine setting too (a change of `engine` to `smart` loosens when it was `manual`, on a plan or not), or ask when the engine value rises whatever `onPlan` is.
3. **Should fix, likely.** `setting-door.ts:546`: the engine's `off` is read as "Asks first". Words then say "From Asks first" for an Agent that asks nothing; `level manual` on it is `not-needed` and does not write. Brief point 2 says unknown must count as loosening. Fix: read `off` (and any value but `manual`/`smart`) as a level above `smart`, or refuse. Reaching `off` needs the Owner's terminal (brief 308), so it does not open a road alone.
4. **Should fix, certain.** A yes whose levels moved since the question is answered `kept` and the chip says nothing (`setting-door.ts:217-219`; the chip stays quiet on `kept`): the person pressed "Change it", nothing changed, nothing is said. Fix: a separate answer `moved` with a line.
5. **Note, certain.** The words say "You chose this in Joyfillia" for any question, also one a driven page raised; the Agent's name and face are page-writable (`profiles.configure` `ui_meta`), so a question can show another Agent's name. A team of one reads "they"; 16 long names fill the title and push the buttons' text below the fold, with Allow on (no "more below" for settings). Names themselves are shown safely (`visible-text.ts`, signs as codes; `cut` is by sign, so a joiner can end a cut name, shown as a code).
6. **Note.** A question never expires and nothing frees an Agent whose question is not shown for a reason other than a failed page (`window = opened()` throwing): that Agent's asks are refused until the app quits. Tightening is never blocked (window not modal, careful values free).

**Point 1, every road to asking less (from the window or Low)**
- Closed and tested: `config.set approvals.mode` takes `manual` only (`socket-door.ts:285`), `off`, `yolo`, other keys refused; add-on `reads-only` `{true}`, `thinks` `{key}`, `plans/new-agents` `{key}` only, bytes refused (`api-door.ts:265-285`); trailing slash, `%2e`, `%2f`, empty segment refused by `plainPath`; query ignored for matching; slash commands on the allow list; `plugins.manage` list only; `session.create` has no `yolo`; cards answered only by main's window; `profiles.configure` writes `ui_meta` which the guard never reads.
- Open (the findings): team lead (1), engine setting on a plan then back (2).
- Judged by main by the rule `loosens`/`freedom`: level, thinks, new-agents, team asks. The hire path (`hires`, 10 min, still at a new Agent's level, default read by main) is covered by the ruling and holds: an existing name cannot be created again (`FileExistsError`).
- Not on the list, not checked in depth: the add-on's whole `/api/plugins/joybot` prefix is one line. In `plugin_api.py` I found no other write of `reads_only`, `on_plan` or `new_agents`; the plugin door needs the box's stamp and key. Other roads you named (config file write, profile files, import or restore, deep link, second window) are in the data folder or not on a door I could find; not exhaustively read. The Owner's terminal is out of scope (308).

**Point 2, the rule.** One owner, `asking-level.ts`, pure, tested per pair; main reads "from" itself (`engineAsking.read`: engine, add-on reads-only, plans), never the page's. At a yes it reads again and writes nothing if any target moved (tested, killed by mutation). Two asks for one Agent: the same ask joins, another is refused. Gaps: findings 2 and 3 (the plan hides the engine level; `off` reads as `manual`).

**Point 3, what main writes.** The question holds the targets built before it was shown; the page cannot change Agent, value or scope after (`answer` takes a key and a choice). Order: engine first, read only taken back last (tested). A half-way single-Agent failure leaves it careful and the chip's failure line shows. A team's half-way failure leaves some workers on the plan and says only "could not make that change" (finding 1).

**Points 4 to 7, short.** Same press path for both kinds (one `press`); a shown setting is never swapped, a waiting card goes next, so a setting delays a card by one answer at most. A new waiting question reloads the page and restarts its first second (up to 8, one a second): annoyance, not a road. Dropped after two page failures with a box ("Nothing was changed"). Careful values never need a window. Not run: the real window on Windows or Linux Electron (the builder reports a Linux run), the real engine's `profile` handling on main's own connection (read in `server.py`: `profile` is honoured by `config.get/set`).

**Point 8, tests.** Run on Linux, Node 24.22 (the repo wants 26; the engine's Python setup of `vitest.config.ts` skipped, not needed by these files): electron project, 8 files (`asking-level`, `setting-door`, `api-door`, `socket-door`, `approval-window`, `approval-words`, `approval-door`, `socket-relay`): 336 passed. UI: `AsksFirst`, `plans/api`, `SplitDialog`, `AiAccounts.plan`: 62 passed. 15 rules loosened one at a time (plan weaker; `WINDOW_MAY_WRITE` smart, readsOnly false, thinks plan; `socket-door` smart; no moved check; any sender; write all with no question; reverse write order; hire time; card swap; smart read as manual; no 8 cap; api body check off; answer without a choice check): each failed a test, 15 of 15. No test says a lead must be checked or an on-plan engine change must ask, so findings 1 and 2 pass every test. Tests replaced rather than added match the builder's list (`socket-door.test` smart line; 4 in `AsksFirst.test`; `SplitDialog.test`); no test deleted or skipped; no CI, hook or lint change; engine, add-on and `design/` not touched.

**Could not check.** Windows; the packaged build; the real engine; the add-on's whole route list; remote engines.

## Verification

7 December 2026, the orchestrator. Read the Report from the reviewer's branch (`git diff --stat main...` showed this file only; the branch is not merged). The Report's own date line says 6 December; it was written on 7 December. Verdict: block. Findings 1 to 4 and 6 sent back to brief 304's builder the same day (send-back 1 of 2), with a sixth point of mine (the window shows a letter where the Agent has a mascot). Finding 5 is recorded for the Owner's page. Not run by me: the reviewer's two probes (they are the builder's to run again after the fix, and mine on the real app before the merge).
