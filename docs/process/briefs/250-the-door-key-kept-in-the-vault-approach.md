# 250: the key between the app and its engine, made by the engine and kept in the Vault: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The door that keeps a program at Low out of Joyfillia's own settings, and the Vault
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. You may probe with real processes in a scratch folder; no code of the add-on or the app changes

## Goal

On a computer where the app runs above Medium (Windows's account control off, as on the Owner's own, or "Run as administrator"), every call of the app to its engine is refused and Joyfillia is dead (brief 236, point 2; brief 238). Brief 239 stopped rightly: the app does not start its engine, it joins one that may already run, so a key the app makes cannot work. The Owner ruled on 27 November 2026 (the ledger): **the engine makes the key and it is kept in the Vault**; the rule "no key is written to a file by Joyfillia's code" is lifted for this one key only.

After the job that follows this approach: a caller whose level Windows will not let the engine read passes the door only if it shows the key the running engine made; a caller whose level can be read is judged exactly as today; a program at Low cannot get the key.

## Read first

- Briefs 238 (the reproduction, the options, part 4, part 5) and 239 (its Report: options B1 to B3)
- `joybot-engine/addon/joybot/dashboard/plugin_api.py:181-230` (`_below_medium`), `low.py` (`caller_level`, `DATA_FOLDER_OPEN`, how the data folder is labelled)
- `vault.py`, `vault_keys.py`, and their tests: how the Vault keeps a value, who may open it, what it needs to be opened (the Owner present? a Windows protection tied to the user?), and `vault.tool_refusal`
- `apps/desktop/electron/local-gateway.ts:16-40` and `:605`, `backend-env.ts`, and in `main.ts` the request helper and the session's request hook that 238's part 4 names
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one

## Approach (write this, then stop)

1. **"In the Vault", exactly.** The ways it can be meant (an entry kept by the Vault's own code; a file in the Vault's folder; something else), and for each: who can read it and how (the engine's process at Medium; the app's main process at Medium or High; a program at Low; an Agent's tool), what the Vault needs to open, what happens before the Owner has made a Company or when the Vault cannot be opened, and whether the app's main process can read it **without** going through the door the key is for. Recommend one. If "in the Vault" as the Vault is built today cannot serve the app's main process, say so plainly with the evidence and give the nearest thing that keeps the Owner's intent (the Vault's protection and the Vault's rule over this key).
2. **The life of the key:** made when (the add-on's load), replaced when (each engine start), read by the app when (each start, each reconnect, after an engine restart), and what the app does when the key it holds is refused (read again once; then the failure screen).
3. **The door:** `_below_medium` stays the one owner of the verdict and `low.caller_level` unchanged. The key's check (constant-time compare; the header never reaches the route behind; never sent to a remote engine; never to the renderer). A readable caller at Low is refused even with the right key.
4. **Proof with real processes** (the tests to be written first): Low with and without the key; an unreadable caller without, with a wrong one, with the right one; a readable caller as today; app closed and opened again while the engine runs (the case that stopped 239); an engine started from a shell; a second profile. And: a program at Low cannot read the key from where it is kept (try it), nor from the engine's environment, a log, an error, a command's environment.
5. **What it does not fix:** the renderer and GPU process open to Low (238, part 5; its own brief). Say whether that hole lets a program at Low use the key through the app, and how.
6. **Slices,** each working end to end, the add-on first; files; the check for each; what the orchestrator runs on the real app (a second app above Medium on its own folder and ports: Home reads Missions, a message sends, 0 "only from the app" lines in two minutes, Low still gets 403).
7. **Risks,** most serious first, and what would make you stop.

## In scope

"Approach" in this file. Scratch probes outside the repository.

## Not in scope

Any code or test in the repository. The app that is open on this computer and its engine (never stopped, never restarted; before any gateway of your own is stopped, count Approvals as 0 on it). The Owner's data folders: never read, never listed, their paths never written. Ports 5174, 9222, 5195, 9345. Known issues, the ledger, the board.

## Constraints

- No key or token in any output, file or picture: say where, never the value.
- Kill only processes you started, by PID. No new dependency.
- Name no other product outside this file.

## Threat note

Who gains if this is wrong: an Agent's command at Low, which must not reach Joyfillia's settings, Budgets, Approvals or the Vault through the local web API. Putting the door's key in the Vault ties two walls together: say what breaks in each if the other fails.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

The Approach holds the seven parts, each claim about today's code with file and line, each claim about Windows with what you ran and its output; nothing else in the repository changed; every process you started is stopped.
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