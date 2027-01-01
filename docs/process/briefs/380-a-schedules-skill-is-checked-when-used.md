# 380: a schedule's skill is checked when it is used

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (an Agent nobody watches follows words nobody checked)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (a joined copy, not `main`: 368 and 370 are only there). Branch from it; never push to it
- **Approach first:** yes. Write it under "Approach", push, and stop until it is approved

## Goal

Brief 368 checks a Library skill each time an Agent uses it through the tool `skill_view`: changed since it was added, it is refused, and the Owner is told once. A scheduled run (a Loop, a Routine, the nightly run) puts a skill into its prompt with no tool call (`cron/scheduler_prompt.py`, `_load_cron_skill_parts`), so it is not checked, and nobody watches that run. A skill changed behind the Library's back must not reach a scheduled run.

Today's problem: yes, found by review 377. The next change: easier only if the check stays in `skill_use.py`, one rule with a second caller. Say so if it cannot.

## Read first

- [The code standard](../../engineering/code-standard.md), parts 1 to 4, and [foundations](../../engineering/foundations.md)
- `joybot-engine/addon/joybot/skill_use.py`, `skill_record.py` whole; `library.py`: `changed_skills`, `trusted_folder`, `trust_at_start`
- the engine, read only: `cron/scheduler_prompt.py` lines 203 to 290, `cron/scheduler_preflight.py` lines 312 to 340, how a scheduled run starts and which of the add-on's hooks it passes on the way
- how the add-on starts and stands before a scheduled run today: `loops.py`, `guard.py` (`register_hooks`, `on_agent_loaded`), `attach.py` (the trust lists)
- `docs/engineering/threat-model.md`, the rows on skills and on Loops

## In scope

The add-on and its tests. `VERSION` stays 190 and its pin with it.

## Not in scope

The engine's folders. A person's own `/name` (accepted: the person typed it). The screens. Existing tests' assertions.

## Constraints

- Answer first, with a test that runs the engine's real function: **can** a scheduled run of ours name a Library skill at all today (which door makes such a job, and does it take `skills`)? If no road exists, say so with the proof, propose the test that holds it shut, and stop: that may be the whole brief.
- Fail closed: where it cannot be told whether a skill is as recorded, the run does not get it. The Owner is told once per recorded state, in 368's words.
- The run itself goes on without the skill, or is held whole: propose one, with what the person sees.
- No patch of an engine function unless every other road is named and refused in the Approach.

## Threat note

A page or a file an Agent read tells it to write a skill's words by a script; tonight's run follows them with nobody at the screen. The check must stand between the change and that run, with the Session's start (when trust is given) long past.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

- A Loop's run, built by the engine's real function, holds no skill's words (read so at the approach, 1 January 2027: no run of ours can hold one), with a test that fails when a Loop may name one.
- `joybot-engine/tests/test_guard_hooks.py -k 368`, `test_library.py`, `test_library_state.py`, `test_loops.py`, `test_import_cycles.py` pass, run once each, or fail as they do on the base (named).
- `ruff` clean; the engine's diff against `v0.23.1` empty.

## Stop and report if

- the same error comes a second time; the approach has to change; something outside the scope must be touched

## Approach

**State: approved 1 January 2027, both proposals; the Report is below. What follows is as it was approved.** Written 31 December 2026, base `d8daebdddb`, `VERSION` 190. "Seen" was run here on Linux with the real functions; "read" was only read.

**The answer: no.** No scheduled run of ours can name a Library skill today. The engine's hole is real, but no door of Joyfillia's leads to it.

### The proof

- **The hole (seen).** `_build_job_prompt`, given a job with `skills: ["plain-words"]` and standing in the Workspace, puts the words in the prompt, changed or not. No hook of ours runs before that.
- **Who can make such a job:**

| Door | Takes `skills`? | |
|---|---|---|
| The Loops screen (`POST`, `PUT /loops`) | No: `loops.job_problem` lets only `JOB_FIELDS` through | seen |
| An Agent's `cronjob_manage` (`create`, `update`, `run`) | No, the same rule. The old name `cronjob` is renamed before the hook (`tool_executor.py:452`, `model_tools.py:918`) | seen; the rename read |
| The engine's command line (`cron create --skill`, `cron edit --add-skill`, `suggestions accept`) | Refused to an Agent (`own_places.ENGINE_READS`) | seen |
| An Agent writing `cron/jobs.json` | Refused by the file tool and the terminal (`own_places`). Who gets past that writes any order there and needs no skill | seen |
| The app's window | `api-door.ts` lists only two reads of schedules; `cron.manage` is refused on purpose; `/cron` and `/blueprint` are not on `SLASH_COMMANDS` | read |
| The nightly run | `no_agent`: a script, no prompt, no skill (`install.py`, `NIGHT_JOB`) | read |

- **A second bar, not one to lean on.** The engine finds a Library skill only from the folder the run stands in. A Loop may not set `workdir`, and the prompt is built before a job's folder is applied (`scheduler.py:2575`, `:2590`). Standing elsewhere, the same job got no words, even with `workdir` set to the Workspace (seen). An Agent whose own default folder is a Workspace would pass this bar (read).
- **What is left:** a person who adds a skill to a schedule by hand with the engine's own command line. I would accept it as a person's `/name` is; the Loops screen already marks such a job (`holds_more`).

### Proposal 1: the test that holds it shut (on the branch)

`joybot-engine/tests/test_skill_use.py`, 12 cases:
1. The engine's function serves a changed skill to a job that names one. It says why the doors stay shut, and fails the day the engine changes this.
2. A Loop made through the real door, with every field a Loop may hold and a prompt that names the skill, run for a Member standing in the Workspace: the real prompt holds none of the skill's words. `skills` and `skill` are refused on making and on changing.
3. Nine calls of an Agent that would put a skill on a schedule are all refused.

With `skills` and `skill` let into `JOB_FIELDS` for a moment, 6 of the 12 fail (seen; put back). The first "Done when" line is met in its first half; "holds an unchanged one's" cannot be, since no run of ours holds any. **I ask to read that line as case 2.**

If you agree, this closes 380 as written. Then for you: known issues, "A schedule's skill is not checked", becomes "no door makes one; held by `test_skill_use.py`".

### Found on the way: a Task on the board has the same hole, and that road is open

- An Agent in an ordinary conversation may call `kanban_create` with `skills: ["plain-words"]` and `workspace_path` set to the Workspace: **no card, no refusal** (seen at the hook).
- The Task's Agent gets those skills put into its prompt with no `skill_view` (`gateway/session_kanban.py:385`). With a real Task on a real board and the engine's real function, a changed skill was served and the Owner was not told (seen; not run through a whole gateway).
- Nobody watches a Task either. It is the threat note's case, by another road. A Mission's own Tasks never name skills (`board.py`), and a Mission's Task may not call `kanban_create`.

### Proposal 2: shut that road here too (needs your yes: it is a Task, not a schedule)

- **Rule:** `kanban_create` that names any skill is refused: leave `skills` out, and the Task's Agent opens the skill itself. That goes through `skill_view`, where 368 checks it at the moment of use. Nothing is lost but a shortcut.
- **Where:** a branch of `skill_use.check`, already an entry of the guard's `RULES`. No new import of an engine part, no patch, `guard.py` unchanged. Its docstring then says the whole rule: a Library skill reaches an unwatched Agent only through the checked tool.
- **Refused instead:** checking the skill when the Task is made (it can change before the Task runs); refusing only the Library's names (one name can lead to several skills).
- **One new sentence, to the Agent only:** "JoyBot: a Task is made without skills. Leave skills out and name the skill in the Task's text: its Agent opens it with skill_view, where Joyfillia checks it."
- **Left open:** a Task already on the board that names a skill.
- **Slices:** the failing test at the hook; the rule; the docstring; "Done when" and `test_tool_lines.py`, `test_mission_guard.py`.

### The rest of what the brief asks

- **If a schedule may one day name a skill:** hold the run whole, never go on without it. A run that lacks its orders gives a wrong result that looks right. The person would see 368's sentence once in For your info. I have not designed the place: by then the prompt is built, so it would have to be the engine's published `llm_execution` step, not a patch.
- **The two questions.** Today's problem: for schedules there is none to mend, only a door to keep shut; for Tasks, proposal 2 mends it. The next change: easier, since the rule stays in `skill_use.py` and a door that opens fails a test.
- **Ran** (Python 3.13.18, SQLite 3.55.0): the new file with `test_library`, `test_library_state`, `test_loops`, `test_loops_api`, `test_import_cycles`: 345 passed, 1 skipped. `test_guard_hooks.py -k 368`: 194 passed. `ruff` clean on the new file. The engine's diff against `v0.23.1`: empty.
- **Not run:** a real gateway firing a Loop or a Task, Windows, the app's own door tests.

**Decisions wanted:** (1) is 380 closed by the test, with "Done when" read as above; (2) proposal 2 here, in a brief of its own, or not.

## Report

1 January 2027, Opus 5.6, cloud, Linux. Code: `e909767c59` (and `0f39680572`, the schedules' test). `VERSION` stays 190.

**Built.** `skill_use.check` refuses a `kanban_create` that names any skill, in the approved sentence, also when the books cannot be read. `[]`, `null`, a blank text and a list of blanks go as before; a text, a comma-joined text, a dict (`{}` too) and a number refuse. No new import, `guard.py` unchanged. Schedules: held shut by tests, no code.

**Every road that makes or changes a Task with a skill**
- `kanban_create`: refused. It and `cronjob_manage` are the only tools of the engine with a skill field at any depth, and no older name leads to `kanban_create`; a test reads both from the engine, so a new one fails it.
- A Mission's own tools: a Plan that names skills makes Tasks without them, and so does a team (real board). A Mission's Task is refused `kanban_create`. An Agent on the plan is offered only `kanban_complete` and `kanban_block`.
- Command line, `hermes -s`, `chat --skills`, `hermes -p <Agent> kanban …`: refused.
- `kanban swarm`: goes and may name a skill, but gives each Task a scratch folder, where the engine finds no Workspace's skill (seen).
- `kanban boards import`: goes and keeps the skills, but the Task loses its folder and is parked (seen).
- **OPEN: `hermes kanban create … --workspace dir:<Workspace> --skill plain-words` goes with no card** (also `--skill=`, `--ski`). The real command stored that Task here. **Not mended:** it needs a rule that reads the command line, not this branch. A Mission's Task passes there too, though `kanban_create` is refused to it. Three `xfail(strict)` cases hold it: they fail the day it is mended. With Low on, the data folder is shut to the terminal (threat model, row 1), so it should fail on Windows: not measured. Off Windows, or with Low off, it is open.

**A Task already on the board that names a skill.** Our own app cannot have made one: `board.py` has the only two `create_task` calls and neither gives `skills`, and the window's doors list no board route. An Agent can have: by `kanban_create` until this change, by the command line still. Such a Task still gets the skill unchecked when it runs.

**Ran, once each** (Python 3.13.18, SQLite 3.55.0; four runs side by side, each with its own home, data and temp folder)
- `test_skill_use.py`: 39 passed, 3 xfailed. With the rule taken out: 11 failed.
- `test_guard_hooks.py -k 368`: 194 passed. `test_tool_lines.py`: 514 passed, 9 skipped. `test_mission_guard.py` and `test_import_cycles.py`: 36 passed.
- `ruff` clean on both files. The engine's diff against `v0.23.1`: empty.

**Files:** `skill_use.py`, new `tests/test_skill_use.py`, this brief.
**The standard.** Owner: `skill_use.py`. Rules 7, 8, 11, 29, 30, 32 kept; no count of part 5 rose. Today's problem: yes for the tool, not for the command line. The next change: easier, a new tool that takes skills fails a test.
**For you.** Known issues: the open line above, and the Tasks already there. A next brief: one reader of `hermes kanban` lines (`sent_files._board_commands` has the start of one) that refuses `create` with a skill.
**Not run:** the whole suite, Windows, a real gateway running a Task.

## Verification

Run by the orchestrator on Windows on the joined copy: its tests in the whole add-on suite W3 (16,345 passed; the one failure was a test's folder name, mended, 69 passed alone), types 0, lint 0 errors, our screens 2,695 passed, build 0, the engine's diff empty. Merged 1 January 2027 as `ac214f81f65`, `VERSION` 190. **Not run on the real app:** a schedule with a Library skill (its tests only).

1 January 2027. Diff read whole. The road the Report left open (the engine's command line, `hermes kanban create --skill`) shut by the orchestrator on the joined copy with tests seen failing first; the three known failures are real tests now. On Windows: `test_skill_use.py` 51 passed, `test_import_cycles.py` 3 passed, `ruff` clean, the engine's diff empty. "Done when", first line, read as: a Loop's run holds no skill's words. Owed: the whole suite over the joined copy; a look by another model with the next review.
