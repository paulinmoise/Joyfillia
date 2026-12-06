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

## Verification
