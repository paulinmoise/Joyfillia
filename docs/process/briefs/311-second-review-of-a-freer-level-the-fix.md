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

7 December 2026, Sonnet 5.5, high. Read `06f2083653` (change `9af389e7a4..`) with all of `setting-door.ts` and `asking-level.ts`; changed no code. **Verdict: pass with should-fix.** Both blocked roads are shut; the new rule opened no road to asking less with no yes.

**Review 310's findings**
- **1 closed.** Probe on the real door (stand-in engine): team `{lead a on plan, [b Asks first, c Changes freely]}` gave 1 question naming b and c, nothing written; yes wrote both; no gave `kept`, nothing written; c failing second gave `failed` and `partlyChanged([b],[c])`. Variants: lead also a worker, worker twice, empty, team of one that is the lead, a stray key: all `refused`. A worker already on the plan (also read only) is left out, all-on-plan gives `not-needed`. A page's "lead" is stored and never read or shown (`approval-window.ts:215` names workers only).
- **2 closed.** `level smart` on {manual, plan} is a question; the table below. 4 closed: `moved` is its own answer, the chip says it, `loosened()` rejects so a team does not start. 6 closed for a window that cannot open (`approval-window.ts` `giveUp`, test fails without it); not for the wear-down below.
- **3 closed.** Main (`setting-door.ts` read), the chip (`AsksFirst.tsx:59`) and the words read anything but exactly `manual`/`smart` as freest. The engine itself returns only manual/smart/off (`agent_factory._load_approval_mode` maps the rest to manual), so "other" is `off`. From `off`: manual/smart written at once (tightens), asking to keep `off` is refused. No tightening is refused. The chip shows `off` as "Changes freely"; clicking that is a no-op (`next === shown`), so nobody is told a question was asked when none was.

**Table** (probe: 12 states x 4 asks, then checked the written result against `looser`; e=engine m/s/o, R=reads only, P=plan). 48 of 48 pairs right: asked exactly when a part loosens, nothing loosening written at once.
- m--: smart ask, plan ask; manual/works none. m-P: smart ask. s--, s-P: manual written at once; plan ask (s--). Smart/works none.
- mR-, mRP, sR-, sRP: every ask but a no-op is a question (one part tightens, another loosens: asked).
- o--, o-P: manual or smart written at once; works none; plan refused (o--). oR-, oRP: manual/smart ask; works/plan refused (engine would stay `off`).

**New findings**
1. **Should fix, likely.** `approval-words.ts:233`: the engine rise is named only when both levels have the same freedom. {manual, reads only, plan} to level smart reads "From Reads only to Works in its folder"; the engine's manual to smart is not said (run). Fix: also name it when to.engine ranks above from.engine.
2. **Note, certain.** `setting-door.ts` `ask`: no back-off after `kept` or `moved`. A driven page can re-ask every second, each time bringing the window forward, to wear a person down. Never unasked: each ask is judged afresh and `drop`/`moved` set no state. Fix: refuse the same ask for 60 s after a no.
3. **Note, certain.** A team's yes writes one worker after another (`write`): a crash of main between two leaves the first on the plan and says nothing (a failure says who). A single `level smart` from reads only writes the engine, then read only; a failure between leaves the engine at smart under read only (still reads only) and the chip says "didn't save".
4. **Note.** One `off` worker refuses the whole team start with the generic failure line; the chip hint for `off` ("judged by its model") is not true of `off`.

**Point 5.** Labels are main's own (`approvalLabel`, local, no connection id); tried: the Agent's, `''`, `default`; the window never sends one. `profile` is always the validated id (not for `default`, where the launch profile is the Agent). The page chooses only an id that passes `^[a-z0-9][a-z0-9_-]{0,63}$`; names are the engine's, per id. The engine honours `profile` on any connection (`server.py` `_profile_scoped`). A wrong label cannot reach another engine; I did not prove the fallback dials the same engine on Windows.

**Tests.** Electron, 8 files (`asking-level`, `setting-door`, `api-door`, `socket-door`, `approval-window`, `approval-words`, `approval-door`, `socket-relay`): 346 passed. UI `AsksFirst`, `plans`, `SplitDialog`: 68 passed. 20 rules loosened one at a time (looser's 3 parts; other read as manual, in main and in the chip; the `off` refusal, team and single; moved check; moved to kept; no `partlyChanged`; lead among workers; duplicates; third label; no drop on open failure; team written with no question; no-op writes kept; plan written at once; chip moved line; `loosened` not rejecting moved; hidden words): each failed a test, 20 of 20. Replaced tests are stricter, none deleted: the lead and read-only free-pass tests fixed the bug; `kept` for moved now `moved`; "anything but smart is manual" now "freer than both".

**Not checked.** Windows, the real engine and window, the packaged build, the full suite, typecheck and lint (not needed to read the change); the add-on's route list (cleared in 310). Installed with `--ignore-scripts` on Node 24.22 (repo wants 26).

## Verification

7 December 2026, the orchestrator. Read the Report from the reviewer's branch (`git diff --stat main...` showed this file only; not merged). Verdict: pass with should-fix. The should-fix (words that hide the engine's rise for an Agent that reads only on the plan) sent to brief 304's builder as send-back 2 of 2. The three notes written in known issues. My own run of the same head on Windows and the real app is in brief 304's Verification.
