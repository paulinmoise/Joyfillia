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

Reviewer: Sonnet 5.5, high, cloud, 30 November 2026. Branch read: `origin/room/275-…-kfw2` at `e8018d09a7`. No code changed.

**Verdict: block as a wall; pass as a first piece.** Step 1 judges a folder when a frame names one. It does not make the engine work only in a folder a person could have chosen, because of finding 1 (certain) and the two builder-named gaps below.

**Findings, most serious first**

1. **Main hands the engine the typed path, not the judged real path, and the engine keeps that string.** `work-folders.ts:117-146` accepts any name whose real path is a Workspace (the test "a link to a Workspace is it" asserts it). `socket-door.ts:525` forwards the typed `cwd`. The engine stores it unresolved (`gateway/session_policy.py` `build_policy`) and starts every command with `Popen(cwd=<that string>)` (`tools/environments/local.py:1168`). A command at Low in a Workspace makes an alias inside it (a junction, no privilege needed) to the Workspace. The driven window creates a session at the alias: judged `yes`. The Agent re-points the alias at the home folder. Every later command and file tool of that session works in home. No race: it is permanent. Same for a copy: its path can be swapped for a junction after the check. Shown: `node --experimental-strip-types /tmp/probe292/alias.mjs` printed `judge(alias) = yes`, then after the retarget `lists: [ 'SECRET' ]`, then `judge(copy) = yes`, then after the swap `lists: [ 'SECRET' ]` (Linux symlinks; Windows junctions not run). Sure: certain for the aliases, likely for the copy. Smallest fix: rewrite `cwd` in the sent frame to `real` (and refuse an alias that is not a Workspace's exact path). For copies that is not enough, because the copy's own folder is Low-writable: re-judge the session's folder on `prompt.submit`, as Approach B said ("on every frame that uses it"). Step 1 dropped that.
2. **A create with no `cwd` passes (builder-named), so the home folder is still one omitted key away.** `socket-door.ts:520-528` judges only when the key is a string. The same for `complete.path` without `cwd` (the test asserts it passes). Changes the verdict: until step 3, a driven window needs no trick. Fix: refuse a create with no `cwd` once step 3 lists the Agents' folders; until then say plainly that step 1 closes nothing for a window that leaves `cwd` out.
3. **`complete.path`: the judge guards a value the engine ignores.** `gateway/session_complete_path.py:15-40` accepts `cwd` but lists the session's frozen `policy.cwd`; `the-main-socket-methods.md:146` says the authority serves it. So the hold on `cwd` protects nothing; the word rule does. The cost is real: every `@` keystroke is held, and a relay closes at 64 held frames (`socket-relay.ts:84`, 1008). Read, not run. Fix: drop `complete.path` from `WORK_FOLDER_PARAMS`, keep `isHeldWord`. The word rule still lets a listing pass through a junction inside the Workspace (names only, `os.listdir`/`os.walk`), and `.. ` or `...` on Windows is not tested (Windows not run).
4. **`cwd_explicit: false` plus a named Agent: the engine replaces the judged `cwd`** with that profile's `terminal.cwd` (`session_policy.py` `_profile_workspace_cwd`). The window cannot write that setting (`config.set`, `profiles.configure` are narrowed), so only a person's own config reaches it. Note. Fix: require `cwd_explicit === true` when `cwd` is present.
5. **No time limit on the judge.** `judgedBy` (`socket-relay.ts:94`) waits for the read: 5 s fetch, maybe a second try. Every later frame of the window, `approval.respond` and `session.interrupt` too, waits behind it. Read, not run. Fix: an overall limit of about 3 s, giving `setting-up`.
6. **Words the person reads.** A refused folder gets "Not on the list of what this app may send to its engine." (`socket-relay.ts:102`): not an action. A Workspace made less than 2 s after a cached read is "not on the list" too (`work-folders.ts:26`; an empty list is cached as well). Fix: on a miss, read again once; give the refused folder its own sentence (the Owner's).
7. **Identity on Windows.** `dev` is the volume serial, `ino` the 64-bit file index (`work-folders.ts:143`). A filesystem that reports `ino` 0 makes the compare always true. Fix: refuse when `ino` is 0. Not checked on Windows. This compare guards only microseconds; finding 1 is wider.
8. **Tests.** Fifteen mutations tried; 14 fail a test. The Windows case-insensitive compare (`work-folders.ts` `same`) passes unchanged (`platform: 'linux'` everywhere): loosening it fails closed, so it is a gap, not a hole. No dependency, secret, debug code or skipped test in the diff; `package.json` untouched.
9. **`passive` does not stop a start.** `ensureBackend` (`main.ts:10444`) checks `passive` only on the pool branch; the primary route runs `startHermes`. Harmless here (a relay exists only with an engine), but the comment at `main.ts:17108` says otherwise. Nit.

**Point 1, every frame that names a folder.** Door params are an allow list, so `row_cwd` and the other spellings cannot pass. Folder-taking names that reach the engine: `session.create.cwd`, `session.mutate` `workspace`.`cwd`, `complete.path.cwd` (ignored, finding 3), `config.get project.cwd` (unjudged: the engine runs `git branch` in any folder and returns the branch name; builder-named, low), `file.attach.path` (slice 2). `session.resume`/`branch` take the stored folder (step 4). A frame with a key twice is judged as sent, because the relay forwards the parsed, written-again text (`socket-door.ts:525`). A non-string value is refused by the type rules.

**Point 2, the judge.** Typed rules (`~`, `.`, `..`, drive-relative, UNC, `\\?\`, `\\.\`, spaces) are refused; trailing dot, 8.3, case and `::$INDEX_ALLOCATION` all end as a string mismatch on JS `realpath` (it does not normalise them): they fail closed, only the person loses. What is handed on is the typed path (finding 1). Swap window: microseconds for the Workspace folder (its parents are not Low-writable), unbounded for an alias or a copy.

**Point 5, main's read.** The grant is main's own, minted from its descriptor; the window gives no address, port, profile or connection id. A remote or second-window primary has no `gatewayEndpoint`, so nothing is sent (read; `set-primary` itself is not closed). Cached 2 s, a failure not kept; no size limit on the answer, and one realpath per Workspace per frame (nit). It can start an engine (finding 9).

**Not checked:** Windows (junction, 8.3, subst, volume mount points, ino on FAT/network), the real app, and the strings the person reads on screen. Run: 4 test files, 96 passed; mutations run with `/tmp/mut/mut.py`, files restored, `git status` clean.

## Verification

30 November 2026, the orchestrator: the Report read whole; none of its runs repeated by me (its symlink case ran on Linux; Windows junctions not run by anyone yet).

- **Agreed and sent to 275's builder as one send-back:** the engine gets the real path main judged, and the conversation's folder is judged again when something runs in it; `complete.path` out of the judge; `cwd_explicit: false` with a named Agent refused; a time limit and no waiting behind a held frame; one fresh read on a miss; file id 0 refused; `passive` starts no engine; `config.get project.cwd` judged or not sent; a sentence a person can act on.
- **Found by my own run on Windows, the same day:** `work-folders.test.ts` fails 5 of 7 here, because the tests build the judge as Linux on real folders. It confirms the Report's note that no test runs the Windows rules.
- **Step 1 is not merged.** After the fix: my Windows run and walk, then a second review by another model.

