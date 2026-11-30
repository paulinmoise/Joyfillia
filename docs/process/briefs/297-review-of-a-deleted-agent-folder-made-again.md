# 297: review of a deleted Agent folder made again, and two more frames judged (275 step 3 slice 4 and step 4 part A)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of when Joyfillia's main process asks for a folder to be made, and of what it lets run in a conversation's folder
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `dfa8e91260` or later. Read the commits `c40fcb65fd` (a create with no folder is refused; on `main`, not reviewed yet), `d35eb3258e` (part A) and `dfa8e91260` (three sentences)
- **Approach first:** no

## Goal

Three changes, all in the path that decides where a conversation may work. (1) Main refuses a new conversation that names no folder. (2) When a person's turn meets an Agent's own folder that was deleted, main asks the add-on to make it again (`make_folder=<id>` on `/summary`) and judges it afresh; before, the chat stayed refused until a restart. (3) `file.attach` and `clarify.lock` are judged like a turn; `clarify.lock` names no conversation, so main keeps the conversation of each open question. Say whether any of the three lets something run, be made or be read where it should not, or stops something a person needs.

Does it solve today's problem; does it make the next change easier or harder: say in one line each whether "may this conversation run here" still has one owner.

## Read first

- `docs/process/briefs/275-the-main-socket.md` on the branch: the Report's "Step 3, slice 4" and "Step 4, part A"
- `docs/process/briefs/295-review-of-an-agents-own-folder.md`: its Report, so that nothing closed there is found again
- The diff `7068e9b83e..dfa8e91260` and `b9d840aec9..c40fcb65fd`: `apps/desktop/electron/socket-door.ts`, `socket-relay.ts`, `work-folders.ts`, `main.ts` (`readWorkspaces`); `joybot-engine/addon/joybot/agent_folders.py` (`place`), `dashboard/plugin_api.py`; their tests

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Known and recorded, not findings: a folder is not bound to its own Agent; the Low label does not keep Agents apart; `cli.exec` is not judged (it names an Agent, not a conversation); `complete.path` and an `approval.respond` `once` are not judged yet (decided, built next); old conversations in the home folder still run (part B).

## Constraints

Look for, by name:

1. **`remade`.** Who can cause a folder to be made: only a frame from the window in a conversation whose recorded folder is an Agent's place? Can a driven window make a folder for an Agent it chooses, for an id that is no Agent, at a path it chooses, or many times a second (a rate limit; the disk)? Can `place` be made to point outside `Agents` (the id, the home folder being a link, a place listed by a hostile or stale `/summary` answer; main trusts which fields of that answer)? Is the folder judged after it is made, by real path, with the same rules as a new chat's? A link or junction planted at the place between the make and the judge.
2. **Never a Workspace.** Show that a deleted and re-made Workspace folder, a subfolder, a copy, or a folder that only looks like an Agent's place (case, short names, a trailing dot or space on Windows) stays refused and that nothing is asked of the add-on for it.
3. **`agentAt` and the empty id.** An Agent listed with a folder and no place; two Agents whose places are the same on a case-blind disk; `default`.
4. **`clarify.lock`.** The conversation kept per open question: where it comes from (the engine's frame, never the window's), when it is dropped, its cap, and what happens for a question whose frame names no conversation or one main does not keep. Can the window answer one conversation's question so that it is judged against another's folder? Does it still never wait behind held frames, and can that lane be used to get ahead of a judgement?
5. **`file.attach`.** Judged against the recorded folder before the engine stages the file; the path check that was there still holds.
6. **A create with no folder.** Every shape: no `cwd`, empty, whitespace, not text, no params, `params: null`, `cwd_explicit` without `cwd`; a group room; a branch of a conversation. Is anything a person does today now refused that should not be?
7. **The words.** The three sentences changed: do any tests or screens still expect the old ones; does a refusal now say something untrue for its case?
8. **The tests.** Run them. Loosen ten rules; does a test fail each time? A dependency, a secret, debug code, a weakened or skipped test?

## Threat note (tier 3 only)

Wrong one way, a person's chat with an Agent is refused with no way on. Wrong the other way, a window that is driven by a hostile page gets main to make or accept a folder that is not an Agent's own, or lets a file or an answer act in a folder that was swapped.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 1, 2 and 4 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
