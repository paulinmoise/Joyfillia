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

- A scheduled run built by the engine's real function never holds the words of a Library skill changed after it was added, and holds an unchanged one's: a test for each, the first seen failing.
- `joybot-engine/tests/test_guard_hooks.py -k 368`, `test_library.py`, `test_library_state.py`, `test_loops.py`, `test_import_cycles.py` pass, run once each, or fail as they do on the base (named).
- `ruff` clean; the engine's diff against `v0.23.1` empty.

## Stop and report if

- the same error comes a second time; the approach has to change; something outside the scope must be touched

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most: built; commands run and what they gave; files changed; the standard and the two questions; not done; what only Windows or the real app can show.)

## Verification

(The orchestrator writes this.)
