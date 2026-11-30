# 292: review of main deciding the folder a conversation works in (275 slice 3, step 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of which folder the engine may be told to work in
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `e8018d09a7` or later. Read the commits `51afec8381` to `977cb74375` (steps 1a to 1d) and `8037298093` (a test made cheaper). Later commits on the branch (step 2, the add-on) are not this review
- **Approach first:** no

## Goal

Until this step the window's `cwd` was trusted: a driven window could start a conversation in any folder, the home folder and the data folder's parents among them, and the engine then reads and writes there. Step 1 makes the app's main process the judge. `session.create`, `session.mutate` with `workspace`, and `complete.path` are held until main judges the folder they name: an absolute path, whose real path is a Workspace's own folder or `<folder>/.worktrees/session-<8 hex>`, never a subfolder, passing main's refusal under a new `work` kind (not inside and not holding Joyfillia's own folders or the protected places), the same identity at the start and the end of the check. Main reads the Workspaces from the add-on's `/summary` itself, only when its primary connection is its local engine, and fails closed with "Joyfillia is still setting up. Try again in a moment." Say whether a driven window can still make the engine work in a folder a person could not have chosen through Joyfillia's screens.

## Read first

- `docs/process/briefs/275-the-main-socket.md` on the branch: the Report's part on slice 3 step 1, and "Approach B"
- `docs/decisions/ledger.md`, 30 November 2026: "which folder a conversation may start in is decided by main" and "four answers on where a conversation may work"
- `docs/process/briefs/291-re-review-of-the-main-sockets-refusal.md`: its Report, point 6
- The diff: `apps/desktop/electron/work-folders.ts`, `fs-ipc.ts` (the `work` kind), `socket-door.ts`, `socket-relay.ts`, `main.ts`, and their tests
- The engine, read only: the handlers of `session.create`, `session.mutate`, `session.resume`, `complete.path`, and every other method on the door's list that reads a folder or a path

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Steps 2 to 4 (the add-on's own refusal, an Agent's own folder, old conversations read-only) are not built: a create with no `cwd` still passes and old conversations in the home folder still run. Name them only where they change the verdict on step 1.

## Constraints

Look for, by name:

1. **Every frame that names a folder.** The builder holds three methods. Read the engine's handler of every name on the door's list: does any other take a `cwd`, a `workspace`, a path or a folder at any depth or under another spelling (`working_dir`, `workdir`, `path`, `root`, a nested object, an array)? Is a frame with the key twice, or with a non-string value, judged as the engine would read it?
2. **The judge** (`work-folders.ts`). The path as typed against the path as resolved: a relative path, `~`, `%VAR%`, a UNC path, `\\?\`, a device path, a short (8.3) name, a trailing dot or space, mixed case, forward slashes, an alternate data stream, a drive-relative path (`C:folder`). Junctions, symbolic links and mount points at the leaf and at any parent. Is the folder the engine opens the folder main judged: what does main hand on, the typed path or the real one, and can the folder be swapped after the check (who can, at what level, how wide is the window)? "The same identity at the start and the end": what is the identity made of on Windows, and is it enough?
3. **A copy by name.** `<folder>/.worktrees/session-<8 hex>` is recognised by real path and exact name, not by the add-on's list, because an Agent's commands can write inside the Workspace. Then an Agent's command at Low can make that folder itself, or make it a junction: what does main do with each? Is anything gained by a conversation that starts there (it is inside the Workspace either way)?
4. **The `work` kind in `fs-ipc.ts`.** "Not inside, and not holding": does the holding test cover every protected place the other kinds cover, and the data folder wherever it is configured? A Workspace on another drive, at a drive's root, on a network share.
5. **Main's read of `/summary`.** The credential (a grant per request, the door key above Medium): one main already holds, never one the window supplies? Can the window choose the address, the port, the profile, or make main read another engine (the builder closed `hermes:connections:set-primary`: is it closed on every path, a remote primary, a second window, a race at start-up)? What is cached, for how long, and what happens to a Workspace made or removed a moment ago? Can a large or malformed answer hang or crash main? Does main ever start an engine to read?
6. **Failing closed.** Every error path of the judge and of the read: a throw, a time-out, a rejected promise, the engine restarting mid-check. Does a held frame ever pass by default, get sent twice, or hang the relay for the other frames? Is the held frame's order against later frames of the same conversation kept?
7. **`complete.path`.** The new rule on the word (no absolute path, `~`, drive or `..`): can a completion still list a folder outside the judged one (a junction inside the Workspace, a UNC word, an encoded separator)?
8. **The tests.** Does each new test fail when its rule is loosened (try eight)? A dependency, a secret, debug code, a weakened or skipped test?
9. **What a person loses.** A Workspace that is the whole Documents, AppData or home folder can start no conversation; the window's own default folder is refused when it is no Workspace. Which of Joyfillia's own screens send a folder that will now be refused, and does the person read a sentence they can act on?

## Threat note (tier 3 only)

Wrong one way, a person's ordinary Workspace starts no conversation and they read a sentence they cannot act on. Wrong the other way, a driven window still starts the engine in the home folder or beside the data folder, and a message there hands the model Joyfillia's own files and keys.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 1, 2 and 5 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
