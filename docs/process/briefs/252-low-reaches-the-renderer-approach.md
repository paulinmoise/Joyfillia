# 252: a program at Low can reach the app's renderer and GPU process: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A way round the wall that keeps an Agent's command at Low out of Joyfillia's own settings
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. You may probe with real processes in a scratch folder; no code of the add-on or the app changes

## Goal

Brief 238 (part 5) found that on Windows the app's renderer and GPU process are open to a program at Low: every right, by their own access lists. An Agent's command runs at Low so that it cannot reach Joyfillia's settings, Budgets, Approvals or the Vault; if it can drive the renderer, it can ask for anything the renderer may ask, with the app's own standing (brief 250: without ever holding the door's key). The Owner ruled on 27 November 2026 that this gets its own approach now.

Today's problem: nobody has shown how far the hole reaches or what closes it. The next change: the door key (250) and the Low wall mean what they say only once this is closed or its limit is written down.

## Read first

- `docs/process/briefs/238-an-app-above-medium-and-its-engine.md`, part 5 (how it was seen), and `250-…` (part 5: what the hole lets a Low program do with the door)
- `docs/engineering/threat-model.md`: the roads that pass through the app
- `apps/desktop/electron/main.ts`: how the windows are made (sandbox, context isolation, the preload, the session's request hook), which `JOYBOT:` edits are there; `hardening.ts`; the plugin box (`joyfillia-plugin-box.ts`)
- `joybot-engine/addon/joybot/low.py`: how a command is started at Low and what labels it sets
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one

## Approach (write this, then stop)

1. **Reproduce and measure**, on a second app of your own (own data folder on a short path, own ports, never 5174, 9222, 5195 or 9345): for each of the app's processes (main, renderer, GPU, utility, the plugin box's, the engine's, a command's at Low) its integrity level, whether it is in a sandbox of the browser's own, and what a program at Low is granted on it (open with which rights; read or write memory; make a thread; duplicate a handle). The exact calls and their answers. Say what is the browser engine's own design (a renderer is meant to run low and be reachable by its peers) and what is ours to change.
2. **How far it reaches.** From a program at Low, what can actually be done through each open process, shown or argued from the code with file and line: read the page's memory (what secrets live there: tokens, the door's header once 250 is built, a key typed by the Owner); make the renderer call the app's bridge (`window.…` exposed by the preload: list each call and what it can do); reach the engine's web API with the app's standing; reach main. Stop at reading memory of your own scratch app; write nothing harmful, keep nothing.
3. **The ways to close or narrow it**, each with what it costs and what it breaks: an access list on the processes the app starts; the app's processes in a job or a different label; a "no read up / no write up" label on them; the browser engine's own switches; starting commands at Low under another identity or in a container of Windows's own (an app container, a restricted token) so they cannot open the user's processes at all; narrowing what the renderer may ask of main and of the engine so that driving it gains little. Which of these the engine's maker's app already has and we must not edit, and which need a `JOYBOT:` edit.
4. **Recommend one**, with slices, tests on Windows with real processes written first, and what the orchestrator checks on the real app. If nothing closes it without a new dependency or a change in the engine's folders, say so, and give what narrows it most.
5. **What stays open after it**, and who owns each.

## In scope

"Approach" in this file. Scratch probes outside the repository.

## Not in scope

Any code or test in the repository. The app that is open on this computer and its engine (never stopped, never restarted, never probed: probe only processes you started). The Owner's data folders: never read, never listed, their paths never written. Known issues, the ledger, the board.

## Constraints

- A probe opens a process, asks what it is granted, and at most reads memory of your own scratch app to show it can. No injected code is left running; no tool is downloaded; no new dependency.
- No key or token in any output: say where, never the value. Kill only processes you started, by PID, and remove your scratch folders when done.
- Name no other product outside this file.

## Threat note

The attacker is an Agent's command at Low, as the same user. What it gains today is the question of part 2. The approach itself is sensitive: it is written for the Owner's record, with calls and answers, not as a recipe; leave out anything that only an attacker needs.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

The Approach holds the five parts, each claim about today's code with file and line, each claim about Windows with what you ran and its answer; nothing else in the repository changed; every process you started is stopped and your scratch folders are gone.

## Stop and report if

- a probe would touch a process you did not start
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Report

(Five lines: what you are least sure of.)

## Verification