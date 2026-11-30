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

Reviewer: Sonnet 5.5, high, cloud, 30 November 2026. Read `dc77c7de0b`. No code changed. Skill `agent-skills:security-and-hardening` is not in this session's list; its checklist was applied by hand.

**Verdict: pass with should-fix.** The id rule, the link refusals and main's judge hold. Four should-fix, none a regression of the brief's wall.

**Findings (most serious first)**
1. **A race makes a made folder read as "no folder"** (`agent_folders.py:101-122`, `_make`). Two calls for one new Agent (the poll, and the chat's `make_folder` read) both see "missing"; the loser's `mkdir` raises `FileExistsError`, the outer `except` returns None, `listed` answers `folder: null`, and the chat throws `NoAgentFolderError` ("Couldn't open this conversation"). Run, two threads on a barrier: `race results: [None, PosixPath('.../Agents/frank')]`, one label. Certain it happens; the window is milliseconds at a new hire; the next click works. Fix: on `FileExistsError` carry on as found (`made = False`) and let `_real_folder_at` judge it.
2. **A Workspace may be `<home>/Joyfillia` or `Agents`** (`plugin_api.py:136-155` `_existing_folder`). Run: `holds_own` is False and `low._may_label` True for `Joyfillia`, `Agents` and `Agents/frank`. Such a Workspace is labelled Low and its label reaches every Agent's folder. A command at Low can then delete another Agent's folder (see 4), replace `Agents` with a link (both the add-on and main refuse a link), or swap a just-made `Agents/<id>` for a junction between `_real_folder_at` and `label_low` (`:119-131`); the label would then land on the junction's target, which `_may_label` refuses only for home, data and system places. Not run on Windows, so whether `icacls` follows the junction is unproven. Also natural, not hostile: a Workspace made by `/folders/new` named "Agents" before this version is the same folder. Likely, unsure. Fix: refuse as a Workspace a folder that is, holds, or lies in `<home>/Joyfillia/Agents` (one `own_places` rule beside `holds_own`).
3. **A failed label is never retried** (`:119-131`). `label_low`'s False is ignored, and it runs only when this call made the folder. A folder that exists unlabelled (icacls refused once, restored from a backup, made by hand) stays unwritable at Low for good; neither the click path nor a restart relabels it. Certain by reading; Windows unrun. Fix: `label_low` again on the `again` path (one idempotent `icacls`), or once per Agent per run in `listed`.
4. **A folder deleted while the app runs is not remade for a Bot Chat that exists.** `findExistingCanonicalChat` never asks for a folder, the poll never remakes (`_tried`), and main's `again` refuses (real path gone; a remade folder has a new file id, so the old record fails too). Each message reads FOLDER_REFUSED, "A conversation can only work in a Workspace's own folder. Start it from a Workspace…", which is untrue for an Agent's chat. Any Agent's command at Low can remove another Agent's empty folder (recorded debt 2, label per folder). Read, not run; likely. Fix: for step 4, on a refusal of an Agent's own conversation, ask `make_folder` and re-record; and give that refusal its own words.
5. **Test gap, shown by mutation.** `_way_in_is_plain` made to skip `Joyfillia` (start at `Agents`): 15 of 15 still pass. With `Joyfillia` a link the code would `mkdir(parents=True)` through it and refuse only afterwards. (My probe, unmutated: `Joyfillia link: None []`, so the code is right; the test is missing.) Fix: one test, `Joyfillia` a link to a scratch folder, target stays empty.
6. **Notes.** (a) `~/Joyfillia` or `Agents` a link on purpose, or a read-only or full home: no Agent can start a chat and the screen says only "Couldn't open this conversation"; with step 4 old chats follow. (b) Main trusts the add-on for where an Agent's folder is (any listed string passes as itself), the same trust as a Workspace; a check that its parent is `Agents` in `Joyfillia` is cheap. (c) `register` makes and labels every folder before the engine serves: one `icacls` each on a first start, not timed on Windows.

**Point 1, the id as a folder name: nothing found.** Ids come only from folder names under `profiles` (`attach.agent_homes`: `PROFILE_ID_RE.match`, whose `$` takes a trailing newline) and are re-checked with `fullmatch` `[a-z0-9][a-z0-9_-]{0,63}` or `default`. Run: `frank\n`, `\r`, a zero-width space, full-width `ｆ`, `é`, `İ`, `ı`, the Kelvin sign, `CON`, 65 characters, a NUL byte, `frank (Agent)`, `con (Agent)` and `clock$` all give None. No separator, dot, colon, drive or space can be an id. The kept list (`con prn aux nul com0-9 lpt0-9`) is whole for ids; the others (`conin$`, superscripts, a dot) cannot be ids, and are covered anyway. Lower case only, so no `Frank`/`frank` clash; no id holds a space, so ` (Agent)` never clashes. A 64-character id plus ` (Agent)` fits MAX_PATH unless home is long; the make then fails and the Agent has no folder.

**Point 2, making it: nothing found beyond 1 and 5.** Run, each refused with nothing written elsewhere: `Joyfillia` a link, `Agents` a link, a dangling link at the folder, a file at `Joyfillia`, a file at the folder. A folder that exists with content is used as it is (not labelled, finding 3). A home that is itself a link works and lists the real path, which main then accepts. The check and the make are not one step (finding 1; a swap needs a write in `Agents`, which Low has only through finding 2). `/summary`: only the app (Medium or key) passes the door; `make_folder` acts only for an Agent the engine lists, once per call, makes one empty folder, answers no path for any other name. A failed make gives `folder: null` with 200; a listing that throws gives `agents: []`. 101 Agents: first call 46 ms, a poll 40 ms.

**Point 4, the label for Low: as designed, with finding 2.** `label_low` gets only `real`, already shown to be `<real home>/Joyfillia/Agents/<name>` by real path with its parent exactly `Agents`, and only for a folder this call made (so never `Agents`, `Joyfillia` or home, by this code). Inherited by what is made below it. New at Low: the Agents' folders, holding nothing of Joyfillia's (`holds_own`). A Low command can now also remove or fill any Agent's folder (recorded debt 2, plus finding 4).

**Point 5, main's judge: as tight as a Workspace.** `work-folders.ts:172-178`: exact real path, listed path equal to its own real path, no copy, no subfolder, `refuse` and the identity and `again` unchanged, real path handed on. Twelve mutations (listed==real dropped, subfolder, copy, `refuse` skipped, identity, file id 0, non-array `agents`, typed path handed on, `again` identity, case-blind everywhere, Workspace sentence for an Agent, `agents` read as Workspaces): all 12 caught. A window passing an Agent's folder where a Workspace's is meant gains a conversation, or `session.mutate workspace`/`config.get project`, in an empty folder Joyfillia made; no Session, copy or git door (the judge is not used there). Point 6: the resolver is bound once by the plugin, and main judges what any caller sends; the composer with no `cwd` still creates in the engine's folder until slice 4 (known).

**Tests.** Add-on `test_agent_folders.py` 15 of 15; with `test_first_set` and `test_api`'s agent tests, 19 of 19. 23 mutations of `agent_folders.py`: 16 caught; the 7 that survive are overlapping layers (a link is refused by up to three rules at once; the junction test cannot run on Linux) and one equal mutant. Finding 5 is a 24th, found by removing `Joyfillia` from the way-in check. `work-folders.test.ts` + `socket-relay.test.ts` 63 of 63; `canonical-chat-agent-folder`, `brain/api`, `plugin` 36 of 36. No test writes to the real home: a scratch `HOME` stayed free of `Joyfillia` over 14 test files (817 passed, 16 failed). No dependency, secret, debug code or skipped test. `test_api.py` fails the same 11 tests at `e0d1cce405` and here (no git, engine dependencies absent).

**Could not check:** Windows (icacls on a junction, the Low label, device names, a command at Low writing, timing of the race on the real disk), the real app, the full add-on suite (collection errors for missing engine dependencies; the 16 failures in the 14-file run were compared to the baseline only for `test_api.py`).

## Verification

30 November 2026, the orchestrator: the Report read whole; its probes not repeated by me. The reviewer's branch was cut from the builder's, so I took the Report's text and did not merge the branch. My own run of the same head on Windows and on the second app is in brief 275's Verification (green: the folders made and labelled Low, `Agents` itself not; an Agent named "Con" hired and working in its own folder).

- **To 275's builder as one small go before the merge:** finding 1 (two makes racing: the one that finds the folder there takes it), finding 2 (a Workspace may not be, hold or lie in `Joyfillia/Agents`; and what the label does to a junction on Windows, to be shown by a run here), finding 3 (a label that failed is put again on a click), finding 4 (a folder deleted while the app runs: made again on a click, and a true sentence), finding 5 (the missing test).

