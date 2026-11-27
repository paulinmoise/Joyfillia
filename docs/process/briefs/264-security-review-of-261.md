# 264: security review of brief 261 (the main process refuses the one-step roads)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5: a different model reviews)
- **Base:** `room/261-the-main-process-refuses-the-one-ste-vmjh` (head `fe42efc63e8`)

## Goal

Brief 261 (`docs/process/briefs/261-the-main-process-refuses-the-one-step-roads.md`, with its Report) built three refusals in the app's main process, as a net under the hole in known issues of 27 November: a command at Low can drive the app's window and call the bridge as the page does. Find what gets past each refusal, and what each breaks.

## Do

1. Read the diff `git diff main...HEAD -- apps/desktop` and brief 261's "Threat note": the attacker calls the bridge with any arguments, in any order, as often as it likes, and can also write any file inside a Workspace's folder (as the Agent's command).
2. **`openExternal` (`external-open.ts`, `refusesToOpen` in `hardening.ts`).** Try to open a program or a script past it: extensions not on the list that Windows runs or that carry code (give each with what Windows does on opening it); trailing dots and spaces, alternate streams, `8.3` names, device and long-path prefixes, forward slashes, mixed case, a `file:` address in every encoding the resolver accepts, a path through a junction or a link in the Workspace, a share (now judged by name only: is that safe?), a mapped drive, a folder (opening a folder that holds a program is not running it: say so or show otherwise), an address scheme other than `file:` that starts a local program (`ms-…:`, `search-ms:`, `shell:` and the like: what does the existing code before this change let through?). A race: the name judged, then the file replaced.
3. **`writeTextFile` (`refuseDataFolder` in `fs-ipc.ts`).** Write inside the data folder past it: every spelling; a race between the check and the write (the worker says it is open: how wide, and what closes it); a parent that does not exist yet; the three places in the list (are these all the places Joyfillia reads its switch, its settings and the Vault from? check against the add-on: `joybot-engine/addon/joybot/low.py`, `vault.py`, and where the app's main process finds its data folder). What else outside the data folder would undo Low or the guard if written (the app's own program files, a start-up folder, a shell profile, a Git hook in a Workspace)? List them as findings for a later brief, not as failures of this one.
4. **`terminal.write`.** Can a driven window still reach the Owner's session: by starting its own (`terminal.start` is unchanged by design), by `attach`, `resize`, `cwd`, `dispose`, or by being the same window (the realistic case: the driven window IS the Owner's window; say plainly what this refusal is then worth)?
5. What breaks: any caller in `apps/desktop/src` that today passes something now refused (the worker's page `docs/engineering/the-bridge-and-who-calls-it.md` lists callers: spot-check it).
6. The one existing test changed (`fs-ipc.test.ts`): is its assertion intact? Any other test weakened, skipped or deleted? A secret, debug code, a dependency?
7. Run, from `apps/desktop`: `pnpm exec vitest run --project electron electron/fs-ipc electron/external-open electron/terminal-ipc electron/hardening`. Add probes of your own in a scratch copy where a claim needs one.

## Known and not to be reported again

Brief 261's own "Not done" and "Found, outside scope" (openDir, rename, trash and the switch that only needs to exist: brief 262). These refusals are not a wall and do not stop a driven window acting as the Owner on what the screens do.

## Done when

"Report" below holds, in 35 lines at most: a verdict (pass, pass with should-fix, block); findings ranked, each with file and line, how sure, and the run or reading that shows it; what only Windows or the real app can show, as numbered steps the orchestrator can run; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification