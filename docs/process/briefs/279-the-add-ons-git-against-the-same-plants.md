# 279: the add-on's own git, against the plants that got through the app's

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: running programs at the engine's level
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Run the plants, write "Findings" and "Approach" below, push this file and your test file on your own branch, and stop. No change to `history.py` yet

## Goal

The add-on's own git (`joybot-engine/addon/joybot/history.py`: Save, the list of saves, Undo, copies, the hidden save) runs at the engine's level in a Workspace's folder, which an Agent at Low can write, `.git` included. It guards itself in two ways: a short list of settings on every call (`_careful`, `history.py:101-111`) and a refusal of any folder whose own settings match a list of names (`UNSAFE_SETTINGS`, `:75-81`; `HIDDEN_SAVE_UNSAFE`, `:260`; `_refuse_unsafe_settings`, `:278`).

Brief 268 and reviews 274, 276 and 278 found, for the app's git, plants that neither a short list nor a list of names stops. Known issues (28 November 2026) says the add-on's list lacks the same lines, **read, not run**. Today's problem: run them, and say which start a program through the add-on's calls. The next change: the add-on's git moves to Low (brief 277, answer 6); until then the fix belongs in the one place every call passes (`_run`, `:167`), not at call sites.

## Read first

- `docs/process/briefs/268-the-git-doors-take-a-folder-with-no-check.md` (Verification), and the Reports of 274, 276, 278: every plant, and how each was run
- `apps/desktop/electron/git-careful.ts` and `git-ipc-careful-folder.test.ts`: what the app pins today, and the plants as tests
- `joybot-engine/addon/joybot/history.py` whole; `guard.py` around `:1081` (the hidden save's index); the tests in `joybot-engine/tests` that name `_careful` or `UNSAFE_SETTINGS`
- Known issues: "The add-on's own careful git list lacks the same lines", "What the app's git still does on a folder's say after 268"
- `docs/process/briefs/277-the-apps-git-at-low.md`: Approach, answer 6

## Do

1. **A test file of plants** (`joybot-engine/tests/test_history_plants.py`), real git, each plant a scratch repository that writes a mark file when its program runs, each with a control (plain git runs it). Through every public call of `history.py` that starts git (list them with file and line: how many, and which git commands), plain and `hidden`. The plants, at least:
   - a hook named in the settings (`hook.<name>.event` and `.command`), for each event the add-on's commands can fire
   - `gpg.ssh.defaultKeyCommand`, `gpg.format=ssh` with `commit.gpgsign=true`, and `tag.gpgsign`
   - a submodule whose own settings start a program (`core.fsmonitor`, a filter, a hook), with `ignore = none` in `.gitmodules`, in the settings, with `.gitmodules` deleted from the work tree, and only in the index
   - a promisor remote with a missing object (the fetch of a missing object runs `uploadpack` or an `ext::` transport)
   - a conditional include (`includeIf`) in the settings, in `config.worktree`, and one that only matches inside a worktree or copy the add-on makes
   - a setting whose name `UNSAFE_SETTINGS` does not match but that starts a program: go through `git help config` for the git version at hand and list every such key (`*.helper`, `core.sshCommand` spellings, `uploadpack.packObjectsHook`, `transfer.*`, `protocol.ext.allow`, `remote.<n>.vcs`, `url.<x>.insteadOf` to `ext::`, `mergetool`, `difftool`, `pager.<cmd>`, `alias.*`, `browser.*`, `man.*`, `instaweb.*`, `sendemail.*`, `trailer.*.command`, `fsck`, `maintenance`, `gc.*`): for each, does a command the add-on runs reach it?
   - a remote that is a folder, if any call of the add-on pushes or fetches (Get the latest, Share them: `history.py`'s remote calls)
   - what the environment hands down: `GIT_CONFIG_COUNT`, `GIT_CONFIG_GLOBAL`, `GIT_EXTERNAL_DIFF`, `GIT_SSH_COMMAND`, `GIT_ASKPASS`, `GIT_EDITOR`, `GIT_EXEC_PATH`, `GIT_TEMPLATE_DIR` in the engine's own environment
2. **Findings:** for each plant, "ran" or "held", through which call, how sure. A test that shows a plant running stays in the file marked as an expected failure with the finding's number as the reason (never skipped, never deleted): it turns into the fix's failing test.
3. **Approach** for the fix, 40 lines at most: where the rule belongs (one module); pin as the app does, refuse by scope as the app does for `includeIf`, or both; whether the app's list and the add-on's can come from one written source (they are in two languages: say how they are kept the same, and what test fails when they drift); what a person sees when a folder is refused (existing words only; new words are the Owner's); slices; and what moves to Low with 277 and what must be fixed before it.

## In scope

`joybot-engine/tests/test_history_plants.py` (new) and this file's "Findings", "Approach" and "Report".

## Not in scope

Any change to `history.py`, `guard.py` or another module of the add-on (that is the fix, after the approach is approved). The app's git (`apps/desktop`). The engine's folders. Existing tests, CI config, "Done when".

## Constraints

No new dependency. Mark every claim "read" or "run (Linux)"; list what only Windows can settle as numbered measures with exact commands. No test may leave a mark file, a hook or a setting outside its own temp folder. Words a person reads are the Owner's.

## Threat note

The caller is an Agent's command at Low. It writes anything inside its Workspace, `.git/config`, `.git/hooks`, `.gitmodules`, objects and refs included, and waits for the Owner (or a Loop) to press Save, open the list of saves, undo, or make a copy. Whatever git then starts runs at the engine's level: outside Low, with the data folder and the Vault readable. The add-on's two lists are the only wall.

## Done when

`& python -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider` runs with no error and no unexpected pass or failure; every plant of "Do" 1 is in it with its control; "Findings" names each as ran or held; "Approach" answers each point of "Do" 3; "Report" (20 lines at most) gives the command's last lines and the count of calls covered. The add-on's other tests are untouched (`git diff --stat main -- joybot-engine` shows the one new file). Pushed on your own branch; nothing to `main`.

## The fix (added by the orchestrator, 29 November 2026: the Approach is approved)

Build the four slices of the Approach on the same branch, tests first, one commit each, in this order: S1 (`_run`'s environment, `_run_reaching` folded in), S3 (the settings read by scope), S2 (the pins and no status inside a submodule), S4 (the drift test). S1 and S3 close the two findings that need no press; report after S3 is pushed, then go on.

- **In scope:** `joybot-engine/addon/joybot/history.py`, `history_online.py`, `history_copies.py` only where a call must pass through `_run`; `test_history_plants.py`; the existing history tests only where a test asserted the old command line (say each one changed and why; none deleted or skipped); `addon/joybot/VERSION` and its pin (take 155; brief 277 also wants it: the orchestrator settles the number at the merge).
- **Rules.** The read by scope fails closed: if git cannot give scopes (an old git, an error, a parse that does not come out even), the folder is refused with `_UNSAFE` and no other git runs. Only `local` and `worktree` entries are judged. No new words on screen. Every status the add-on starts gets `--ignore-submodules=all` in `_run`, not at a call site. The hidden save must not get slower by more than one git call a command: say how many git calls `keep_unsaved` makes before and after.
- **Not in scope:** the app's git; `guard.py`; Low (277); the engine's folders.
- **Two questions:** today: the 114 cells of findings 1 to 5 and the 14 `GIT_CONFIG_COUNT` cells run nothing. The next change: one door for every git the add-on starts.
- **Done when:** `python -m pytest joybot-engine/tests/test_history_plants.py -q -p no:cacheprovider` shows no failure and no unexpected pass, with exactly the 23 cells of the Owner's environment (`GIT_CONFIG_GLOBAL`, `GIT_EXEC_PATH`, `GIT_TEMPLATE_DIR`) still expected failures; the five history test files give, in the same sandbox, no failure they did not give before; `test_the_two_lists_agree` fails when a key is taken out of either list (shown once, in the Report); `ruff` clean on the touched files; the engine check prints nothing. "Report" for the fix (25 lines at most) under the first, with the Windows commands for the orchestrator. Pushed on your branch; nothing to `main`.
## S5: the call that never checks the folder's settings (added by the orchestrator, 30 November 2026)

Your report names it: `worker_wall.state` runs a status through `history._run` and never asks `_refuse_unsafe_settings`, so a filter named in the Workspace's own settings runs at the engine's level before and after each tool call of a team worker, with no press. The 17 cells left as expected failures instead of 23 are accepted: the pins closed six more, and the plants stay as they are.

**Approach first, 15 lines at most, under "Approach" as "S5", pushed, then stop.** Answer: (1) every caller of `_run` outside the three history modules, and every public call inside them, that reaches git without the settings check: a list with file and line, found by a test that walks them, not by reading alone; (2) where the check belongs so no caller can forget it: in `_run` (what it costs in git calls a command, and how one answer is kept for the length of one public call without being kept across an Agent's next write), or a wrapper every outside caller must use; (3) the plants as tests for each call found; (4) what a team worker sees when its Workspace is refused (existing words only).
## Stop and report if

- the same error comes a second time
- a plant would have to write outside its temp folder to be shown
- a secret or a permission is needed

## Findings

(The worker writes this.)

## Approach

(The worker writes this. 40 lines at most.)

## Report

(The worker writes this. 20 lines at most.)

## Verification

**30 November 2026, the orchestrator, on the Owner's computer, head `89d8e906d7`** (the Report and the last code are on the worker's branch; this section is written on `main` before the merge).

- **The plants file here:** `pytest joybot-engine/tests/test_history_plants.py`: 1,166 passed, 104 skipped, 17 expected failures, **2 failed**, in 20 min 35 s, while other work ran on this computer. The two (`test_held[uploadpack_packobjectshook-keep_folders_version]`, `test_control[hook_worktree_config_true]`) run alone: 2 passed in 8.6 s. Taken as load, not as a fault: the hosted Windows run 46315543054 had none failing in this file (the worker's reading; its failing names against `main`'s list read by me on run 46309385613, not again on this one).
- **The diff since my last read (`5a1cd035d7`):** `history.py` only, 24 lines: the refusal of a `.git` Joyfillia did not make sits before `init`, with the Owner's sentence word for word in one constant; `_as_judged` after `init` is gone, so the next git judges. Tests: 144 lines added, one skip added (a computer that lets no program make a link). Nothing outside the add-on, its tests and this brief. The engine check prints nothing.
- **Open, by my read:** between the look for a `.git` and `init` there is a moment in which one can be planted; review 286 is asked to weigh it.
- **Not yet:** the review by another model (brief 286), the real app (Save and share on a folder with a planted `.git`: the sentence shown), the merge. `VERSION` is 155 on this branch and on 277's; the second to merge takes 156.

