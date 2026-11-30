# 295: review of an Agent's own folder (275 slice 3, step 3, slices 1 to 3)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of a folder Joyfillia makes, labels for Low and lets the engine work in
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `dc77c7de0b` or later. Read the commits `524177f919` (the add-on), `05240b700d` (main's judge), `0267a27e64` (the Bot Chat)
- **Approach first:** no

## Goal

An Agent's own chat (and the Chief of Staff's) works in the home folder today, from where a message can hand the model Joyfillia's own files. The Owner ruled (ledger, 30 November 2026): it works in a folder of its own that Joyfillia makes beside the Workspaces. Built so far: the add-on makes `<home>/Joyfillia/Agents/<agent id>` (with ` (Agent)` added for a name Windows keeps), labels it for Low as a Workspace's folder, and lists it in `/summary` as `agents`; main accepts such a folder exactly as itself; a new Bot Chat is created in it. Not built yet: refusing a create with no folder (slice 4), and old conversations (step 4). Say whether the folder can be made, named or listed somewhere it should not be, and whether main's judge is as tight for it as for a Workspace.

## Read first

- `docs/process/briefs/275-the-main-socket.md` on the branch: "Slice 3, step 3" in the Report (the approach and what was built)
- `docs/decisions/ledger.md`, 30 November 2026: "four answers on where a conversation may work"
- The diff: `joybot-engine/addon/joybot/agent_folders.py`, `__init__.py`, `dashboard/plugin_api.py`; `apps/desktop/electron/work-folders.ts`; `apps/desktop/src/plugins/hermes-bots/canonical-chat.ts`; `apps/desktop/src/plugins/joybot/brain/api.ts`, `hermes.tsx`, `plugin.tsx`; their tests
- How a Workspace's folder is labelled for Low (`_let_low_work_in`) and `own_places.py`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Known and recorded, not findings: a folder is not bound to its own Agent; the Low label does not keep Agents apart; an Agent that already has a Bot Chat keeps it in the home folder until step 4; the new sentence is not shown on screen yet.

## Constraints

Look for, by name:

1. **The id as a folder name.** Where ids come from, what characters they may hold on each system, and whether a hostile or odd id can leave `Agents` or land on another folder: separators, `..`, a drive, a stream (`:`), a trailing dot or space, a name Windows keeps (the list: is it whole; case; with an extension), a very long id, Unicode look-alikes and normalisation, case-blind clashes (`Frank` and `frank`) and the ` (Agent)` suffix clashing with a real id.
2. **Making it.** What is at the place already: a file, a link or junction, a folder owned by someone else, a folder with content. `Agents` or `Joyfillia` itself being a link (a command at Low can write where?). A race between two makes. What is followed, what is refused, and is the check and the make one step?
3. **`/summary` writes.** A read that makes folders, and `make_folder=<id>`: who can call it, for which ids (only profiles the engine lists?), how often, and can it be used to make a folder anywhere else, fill the disk, or learn whether a path exists. What `/summary` answers when a make fails.
4. **The label for Low.** Exactly which folder gets it, inherited by what, and never `Agents`, `Joyfillia` or the home folder by mistake (a link at the place when the label is put). What a command at Low can now write that it could not before.
5. **Main's judge for an Agent's folder** (`work-folders.ts`). Exactly as itself: no copy, no subfolder, not a link or junction; real path handed on; the `work` refusal; recorded from the engine's reply; judged again when something runs. Anything looser than for a Workspace? Can a window pass an Agent's folder where a Workspace's is meant and gain something (a Session, a copy, the git doors)?
6. **The Bot Chat's side.** Where the window gets the folder (a resolver fed by `/summary`): can another plugin or a driven window register or feed it? With no folder nothing is created: is anything created by another path (the composer with no Workspace chosen, a group room, a branch)?
7. **The tests.** Run them. Loosen ten rules; does a test fail each time? The conftest change: does any test still write into the real home folder? A dependency, a secret, debug code, a weakened or skipped test?
8. **What a person loses or meets.** An Agent named after a device, a home folder that is full or read-only, a home folder on a share, a person who deletes `Agents` while the app runs.

## Threat note (tier 3 only)

Wrong one way, an Agent's chat cannot start and a person reads "Couldn't open this conversation" with no way on. Wrong the other way, Joyfillia labels for Low, or lets the engine work in, a folder that is not the one it meant: the home folder again, or a folder an id chose.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 1, 2 and 4 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
