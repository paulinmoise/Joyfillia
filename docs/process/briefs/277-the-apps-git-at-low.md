# 277: the app's git on a Workspace's folder runs at Low

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: running programs at the Owner's level
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Write "Approach" below, push this file on your own branch, and stop. No code

## Goal

The app's own git (Review, Save, worktrees: `apps/desktop/electron/git-*.ts`) runs at the Owner's level in a folder an Agent at Low can write. Brief 268 and three reviews after it (274, 276, 278) switched off, one by one, twelve ways a folder's own git settings start a program there; each review found more, and one is left open (a push to a remote that is a folder). A list of git's settings will not become complete (known issues, 28 and 29 November 2026). The design that ends the list: the app's git, on a Workspace's folder, runs at Windows' Low level as an Agent's own commands do, so whatever the folder makes it start gains nothing the Agent did not already have.

Today's problem: say whether that can be built for the beta, what it costs, and what stays at the Owner's level. The next change: one place decides the level of every git the app starts, and the careful list becomes a second wall, not the only one.

## Read first

- `docs/process/briefs/268-the-git-doors-take-a-folder-with-no-check.md` (Verification) and the Reports of 274, 276, 278
- `apps/desktop/electron/no-console-git.ts` (how every git child is started; the Windows host in Python), `git-careful.ts`, `git-place.ts`, `git-review-ops.ts`, `git-worktree-ops.ts`
- `joybot-engine/addon/joybot/low.py` and `system.py`: how the add-on starts an Agent's command at Low today (the launcher, the labels on a Workspace's folder, the Low home). `joybot-engine/addon/joybot/history.py` (`_careful`): the add-on's own git and its level
- `docs/engineering/threat-model.md`; `docs/engineering/foundations.md`; known issues: "dubious ownership", "a command at Low can drive the window", the worktree race (F1)

## The approach must answer

1. **Which git calls can run at Low, door by door** (the 21 channels of `git-ipc.ts`): what each reads and writes (the work tree, `.git`, `.worktrees`, a worktree outside), and whether a process at Low may (the folder's label; what `label_low` covers today; a repository outside any Workspace, which is not labelled Low: say what happens there and what the rule should be)
2. **What cannot run at Low and why:** push, fetch, `gh` (the Owner's sign-in: the credential manager, ssh keys, `gh`'s token: can a process at Low read them? must it not?). For these, the design: stay at the Owner's level behind 268's list, or split (git at Low prepares, a small step at the Owner's level sends). Say what a hostile folder still gains at that step
3. **How a child is started at Low from the main process.** The add-on has a launcher for the engine's side. For the app: reuse it (how does main reach it; the door key), a restricted token from Node (no native module exists in the app: a dependency needs the Owner's yes, so prefer none), or the Python host that already starts every git on Windows (`no-console-git.ts`) taught to drop to Low. Compare; recommend one. Other platforms: the beta is Windows; say what the others do meanwhile
4. **What breaks at Low:** "dubious ownership" (a folder owned by Administrators when the app runs above Medium), the Owner's global git settings and identity (`~/.gitconfig` readable at Low? `safe.directory`), line-ending and LFS filters of the Owner's own, the index lock, the temp folder, hooks the Owner WANTS in a repository of their own, speed (each call through a launcher)
5. **What Low does not close:** reading (a process at Low reads most of the Owner's files: what does a planted program learn and where can it send it; the network proxy for Low, if any), the window (a program at Low drives the window: brief 275), and the F1 race
6. **The same question for the add-on's git** (`history.py`): its level today, and whether the same step serves it
7. **Slices,** each working end to end, tests first, with what is measured on Windows for each (the orchestrator runs Windows: write the exact commands and what the output must show), and what on the real app shows it. Then, in plain words, what the Owner gives up if he chooses the other way: Review's git buttons out of the beta

## In scope

This file's "Approach" only. No code.

## Not in scope

The engine's folders. 269 and 275. Existing tests, CI config, "Done when".

## Constraints

No new dependency without the Owner's yes: if the recommended way needs one, say its name, licence, whether it runs install scripts, and give the way without it beside it. You cannot run Windows: mark every claim "read" or "run (Linux)", and list what only Windows can settle as numbered measures for the orchestrator. Words a person reads are the Owner's.

## Threat note

The caller is an Agent's command at Low that writes anything inside its Workspace, `.git` included, and waits for the app's git, at the Owner's level, to act on what it wrote. At Low the same plant runs at Low: it gains nothing it could not do itself. The approach must show where that sentence is false.

## Done when

"Approach" holds the seven answers in 80 lines at most, each claim with file and line and marked "read" or "run (Linux)", and the numbered Windows measures. Pushed on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Report

(The worker writes this after a build. 30 lines at most.)

## Verification