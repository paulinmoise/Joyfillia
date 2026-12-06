# 311: second review of a freer level confirmed in Joyfillia's own window: the fix after review 310 (brief 304)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a fix to permissions
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/304-approach-a-freer-level-confirmed-in-5cb8` at `06f2083653` or later. Read the change `9af389e7a4..` that head, with the whole of `setting-door.ts` and `asking-level.ts` as they now stand
- **Approach first:** no

## Goal

Review 310 (on `main`: `docs/process/briefs/310-review-of-a-freer-level-confirmed-in-the-window.md`) blocked brief 304 on two roads to asking less with no yes: a team start that named its own "lead", and an Agent on a plan given "Changes freely" unasked. The builder changed the rule: `looser` in `asking-level.ts` now judges each part of a level on its own (the engine's setting, read only, on the plan); a team start asks for every worker that loosens and writes nothing before the yes; an engine value that is not exactly `manual` or `smart` counts as freer than "Changes freely"; a yes whose levels moved answers `moved`; a window that cannot open drops the question.

Say whether findings 1 to 4 and 6 of review 310 are closed, and whether the new rule opened anything.

## Read first

- Review 310's Report; brief 304's Report on the branch (the part on send-back 1)
- `apps/desktop/electron/asking-level.ts`, `setting-door.ts`, `approval-words.ts`, `api-door.ts`, `socket-door.ts`, their tests; `src/plugins/joybot/chat/AsksFirst.tsx`, `loosen.ts`, `screens/SplitDialog.tsx`

## In scope

Reading and running the tests and your own probes. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What review 310 already cleared and did not change since.

## Constraints

Look for, by name:

1. **The two blocked roads, run again.** Your own probe of each on the new head, and three variants of each (a lead that is also a worker; a worker listed twice; an Agent on the plan with read only on; an empty team; a team of one that is the lead).
2. **`looser`, every case.** The full table of before and after over (engine: manual, smart, other) x (read only: yes, no) x (on plan: yes, no): for each pair, asked or written at once, and is that right? Any pair where one part tightens and another loosens in the same change (it must ask). Any change that is written at once and leaves the Agent asking less than before by any reading.
3. **"Other" engine values.** `off`, missing, null, a number, `Smart`, `manual ` with a space, an object: read as freest everywhere (main, the chip, the words)? Is any ask refused that a person needs to tighten? Does the chip showing "Changes freely" for `off` ever lead to a write of `smart` being called tightening and then to a person believing a question is asked when none is?
4. **Nothing before the yes, nothing half-said.** A team start: writes only after the yes; `kept` and `moved` write nothing; a failure half-way says who was changed. Order of writes and what a crash between two writes leaves.
5. **The names main reads.** The builder changed where main reads Agents' names (the setting door's own connection, three labels tried). Can the page now influence which names or which Agent's level main reads? Can a wrong label make main read another engine's Agent of the same id and judge "from" on the wrong one?
6. **The dropped question and `moved`.** Can either be used by a driven page to make a later ask pass unasked, or to wear a person down (ask, drop, ask)?
7. **The tests.** Run them. Loosen ten rules of the fix; does a test fail each time? Name every test that was replaced and say whether the new one is at least as strict.

## Threat note (tier 3 only)

Wrong one way, a command at Low moves an Agent to asking less through the app's window with no person's yes, and the Approval is void. Wrong the other way, a person cannot tighten, or is told a level that is not the real one.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 35 lines at most: a verdict (pass, pass with should-fix, or block); for each of review 310's findings 1 to 4 and 6: closed or not, shown how; the table of point 2 in compact form; each new finding with file and line, how it is shown, how sure, and the smallest fix; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
