# 030: shut Joyfillia's store to Agents' programs (an investigation and an approach)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Windows permissions on the Owner's data folder; what Agents' programs may write
- **Way of working:** turn-based. Find out, try on throwaway folders, and propose. Build nothing in the add-on yet
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** this brief is the approach

## Goal

The Owner ruled on 22 November 2026 (ledger): the data folder is shut to Agents' programs with Windows' own permissions, so no Agent can write Joyfillia's store, Budgets or spend with a script. When an Agent needs more Budget, it asks the Owner, who raises it with his own press.

Review 029 showed the hole: an Agent on a key with the terminal can run `sqlite3` or `python -c` and write the store (known issue "An Agent's script can write Joyfillia's own store").

## The hard part

The engine, the gateway and an Agent's terminal all run as the same Windows user. A plain permission on the folder cannot tell them apart. So the approach must find what Windows offers to tell them apart, for example:

- running an Agent's terminal commands at a lower integrity level, or with a restricted token, while the data folder keeps the normal level (a lower process cannot write up);
- the Workspace's folder, and the folders the Agent must write, labelled so that a lower process can still write there;
- how the plan's program already does it on Windows (its sandbox), and whether Joyfillia can start key Agents' commands the same way from the add-on, without editing the engine.

## Questions the approach must answer

1. Where an Agent's terminal command is started (read only, never edit the engine: find it with `rg`), and what the add-on can change about how it starts: a hook, a setting, a wrapper, the environment.
2. Which Windows mechanism fits, shown on throwaway folders under `%TEMP%`: a process started the chosen way cannot write a file in a stand-in "data folder", and can still write in a stand-in "Workspace" and its copies, its temp folder, and run git, Python, node and pnpm there.
3. What breaks: the engine's own writes, the board, the Brain, the gateway, a Session's preview, an install of packages, git's own files. Name each and whether it still works.
4. How it is undone, in one step, if it goes wrong on the Owner's computer.
5. "An Agent asks for more Budget": how it reaches the Owner with what is already built (the Approvals screen and its cards), and what new words it needs. No new screen part unless drawn and approved.
6. The slices, the tests, the real-app proof, and the cost if wrong.

## In scope

Trials in throwaway folders under `%TEMP%`, removed after. "Approach" in this file. No change to the add-on, the plugin or the data folder.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied, printed, or given a permission (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`).
- Any change to a real folder's permissions or labels.
- A new dependency or tool installed.

## Constraints

- Another worker (027) may run the full add-on suite: run no full suite.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
- Restore every permission and label you set on a throwaway folder, and delete it.

## Threat note

The goal is that a script an Agent runs cannot change the Owner's Budgets, spend or Approvals. The approach must say what it still leaves open (for example the dashboard on localhost, which review 029 could not test), and how each is held.

## Skills to load

`diagnosing-bugs`, `agent-skills:security-and-hardening`

## Done when

"Approach" names:
- the mechanism, with a trial on throwaway folders that turns it on and off;
- what still works and what breaks, each tried or said to be read;
- the one-step undo;
- how an Agent asks for more Budget;
- the slices, the tests, the proof, the cost if wrong;
- what stays open.

## Stop and report if

- the only way needs the engine changed (then say what the change would be)
- a step would touch a real folder's permissions
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Verification

(The orchestrator writes this.)
