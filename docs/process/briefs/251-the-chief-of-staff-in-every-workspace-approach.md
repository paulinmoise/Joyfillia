# 251: the Chief of Staff is a Member of every Workspace: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It widens who the hold on a Workspace's folder lets in
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. No code

## Goal

Real-app round 5 (brief 236, point 7): a person's first job in a new Workspace cannot be done. New Session says the Chief of Staff "is ready in the folder"; asked to make a small website there, the guard blocks every change because the Chief of Staff is not a Member, no card comes, and no screen offers to make it one. The Owner ruled on 27 November 2026 (the ledger): the Chief of Staff is the one Agent that speaks with the Owner directly and manages every other Agent, so **it is a Member of every Workspace**, the new and the ones there today.

Today's problem: solved when the first job in a new Workspace works with no card and no hiring. The next change: "who may work in this Workspace" keeps one owner; the Chief of Staff is not a special case scattered through the guard.

## Read first

- `docs/GLOSSARY.md` (Chief of Staff, Member, Workspace, Boss), `docs/product/` where Members and the Chief of Staff are described
- `joybot-engine/addon/joybot/access.py` (`CHIEF_OF_STAFF`, `scope_for`, `writable_for`), `store.py:1600-1700` (`create_workspace`, `set_members`), `dashboard/plugin_api.py:456` (`create_workspace`), `own_places.workspace_verdict`, `folder.py` (the hold), and every other place that reads `member_ids` or `reader_ids` (list them)
- `docs/engineering/threat-model.md`: the roads through a Workspace's folder
- The screens that show a Workspace's Members (`apps/desktop/src/plugins/joybot`), and the locked drawings in `design/screens/` for them

## Approach (write this, then stop)

1. **Two ways and their costs:** (a) the Chief of Staff is written into every Workspace's Members (at creation, and once for those there today); (b) the one function that answers "may this Agent work here" says yes for the Chief of Staff. For each: every reader of `member_ids` that changes behaviour (memory scope and where it records, notes and skills, the hold, Tasks, Missions, Budgets, the staff list, counts shown on screen such as "3 Members"), what a person sees, what happens when the Owner removes it from a Workspace's Members, and how the Workspaces there today are brought along (a migration of the store is tier 3 by itself: say what it touches and how it is undone). Recommend one.
2. **What changes on screen**, screen by screen, against the locked drawings: nothing new may be drawn without the Owner's yes. If the recommended way shows the Chief of Staff in a Workspace's Members list, in a count, or in a picker, say exactly where, so the orchestrator can put a drawing to the Owner. If it can be done with no change on screen, say so and prove it.
3. **Memory:** today the Chief of Staff records into Company memory because it is a Member of no Workspace (`access.py`). As a Member of every Workspace, where does what it learns go? The rule must not silently move Company memory into one Workspace or the other way.
4. **The threat:** the Chief of Staff reads the Owner's messages, pages, mail and files; an instruction it picks up now reaches every Workspace's folder with no card inside the folder. What still stops it (the cards for what leaves a folder, sends outward, spends, or touches Joyfillia's own files; the Vault's rule; read-only Agents), and what you would add, if anything, so that being Member of everything is not being unguarded everywhere. Notes of a Workspace: may it write them?
5. **Tests first:** through the guard's public hooks (the pattern of `joybot-engine/tests/test_guard_hooks.py`): a new Workspace, the Chief of Staff writes a file in its folder with no card; outside the folder still a card; another Agent that is not a Member still refused; and the tests for 3.
6. **Slices,** files, and the check on the real app the orchestrator runs (first run, new Workspace, "make a small website here": done, 0 cards).
7. **Risks,** and what would make you stop.

## In scope

"Approach" in this file.

## Not in scope

Any code, test or drawing. Known issues, the ledger, the board.

## Constraints

- Words on screen follow the glossary. Name no other product. No new dependency.

## Threat note

Part 4 is the threat note: it must be answered, not waved at.

## Skills to load

None.

## Done when

The Approach holds the seven parts, each claim about today's code with file and line, and nothing else is changed.
## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most.)

## Verification