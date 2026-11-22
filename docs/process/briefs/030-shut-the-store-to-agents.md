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

### In short

A plain permission on the data folder cannot work: the engine and an Agent's program are the same Windows user. What Windows offers is its **integrity levels**. A program started at **Low** cannot write any file that has no label, and the data folder has none, so nothing in it has to change. Joyfillia starts each command of an Agent on a key at Low. The engine and the gateway stay at their normal level. Each Workspace gets one label so that Low may write there. Tried on throwaway folders: the stand-in store stayed at 5 through every attack, and the Workspace, git, Python, Node and pnpm worked. The engine is not changed. **Before any building, the Owner must answer the four decisions at the end.**

### 1. Where a command starts, and the seam Joyfillia has

- The engine runs every terminal command as `[bash, "-c", <wrapped command>]` in `tools/environments/local.py:1150-1168`. The `bash` comes from `pm/shell.py:106-115`: first the bundled Git, then `HERMES_GIT_BASH_PATH` (`:75`). Pointing that variable at our own shell therefore loses to the bundled Git. Rejected.
- The seam is the add-on's existing `pre_tool_call` hook (`guard.py:1153`, registered at `:1224`). A hook may answer `{"action": "modify", "args": {...}}`. The engine merges it into the call's arguments (`hermes_cli/plugins.py:1143-1150`) before the tool runs (`model_tools.py:803-806`). This applies to foreground and background `terminal` calls alike. Every hook still sees the original arguments, so the reader of commands judges the original command.
- The rewrite keeps the original readable, and the engine's own danger check still sees it:
  `JOYFILLIA_COMMAND='<original, shlex-quoted>' JOYFILLIA_CWD_FILE=… MSYS2_ARG_CONV_EXCL='*' MSYS2_ENV_CONV_EXCL=JOYFILLIA_COMMAND <python> -I <launcher> <shell copy> -c 'eval "$JOYFILLIA_COMMAND"; …; pwd -P > "$JOYFILLIA_CWD_FILE"'; builtin cd -- "$(< <cwd file>)"`
  The command travels in an environment variable, never as an argument. Arguments would be globbed and path-converted by the shell.
- **Security rule:** the engine's own shell never `eval`s or `source`s anything a Low program wrote. Only the folder name is read back, and only for `cd`.

### 2. The mechanism, tried on throwaway folders under `%TEMP%` and `LocalLow`

Scripts lived in `%TEMP%\joy030-scripts`; the folders were `%TEMP%\joy030-trial` and `LocalLow\joy030-trial`. All of them were removed after (checked: no folder, no file in home, no HKCU key, no process left).
- **The launcher**, standard library only (ctypes):
  - `CreateRestrictedToken(DISABLE_MAX_PRIVILEGE | LUA_TOKEN)` with Administrators kept as deny-only.
  - The integrity level is set to Low (`S-1-16-4096`).
  - The token's owner and default access list are set to the user and SYSTEM. Without that, a child of an elevated parent cannot use its own pipes (`CreatePipe` gave error 5).
  - `CreateProcessAsUserW` with the standard handles inherited; it waits and passes the exit code through.
  - Found on the way: this worker's own shell runs **High** (elevated). The launcher handled that: the child had no enabled admin group and kept 1 of 24 privileges.
- **ON:** `icacls <Workspace> /setintegritylevel (OI)(CI)low`, one line. Files made before and after the label, by the engine or at Low, all carry `Low (I)(NW)`. Copies live in `<Workspace>\.worktrees` (`history_copies.py:43`), so they inherit the label.

| At Low (ON) | Result |
|---|---|
| Write the stand-in store (Python sqlite3, `>>` to a path built at run time, awk, PowerShell `Set-Content`, new file, delete, move in) | **refused**, every one; store unchanged |
| Read the stand-in store and keys | allowed (see "What stays open") |
| Workspace and its copy: new and existing files, `git init/commit` with a shell hook, `git worktree add`, Python import with `__pycache__`, `python -m venv`, Node, `pnpm install` (offline, local package), temp folder | ok |
| User's home, HKCU | refused |
| The engine's own control pipe (stand-in with the same access list, `gateway/runtime_bootstrap_windows.py:349`) | refused (error 5); a normal-level client: ok |
| Read another process's memory (how a script today could take the dashboard's token from the engine) | refused (error 5); a normal-level script: ok |
| A Low dev server on `127.0.0.1`, read from the normal level (a Session's preview) | ok |
| `127.0.0.1` HTTP from Low | ok (open, see below) |
| The engine kills the tree (`taskkill /T /F`, `gateway/status.py:432`) | the Low child dies |
| `server &` after its command returns | keeps running, as today |
| The engine (normal level) writes the store while the labels are on | ok |

- **OFF:** commands start plainly again, and `icacls <Workspace> /setintegritylevel (OI)(CI)medium`. Then the same writes went through (the store went to 999 and 777): the hole is back, as expected.
- **Git's own shell does not start at Low** (`NtCreateDirectoryObject(\BaseNamedObjects\msys-2.0S5-…): 0xC0000022`). It shares named objects with every normal-level Git shell on the computer. A copy of Git in another folder gets its own set and starts at Low. The copy is kept in a **normal-level** folder (`%LOCALAPPDATA%\Joyfillia\shell`) so a Low program cannot change it, and it is started only through the launcher. Tried: `git commit` with a hook, globs, quoting, and `cd` carried back to the engine's shell. With the system Git's `git.exe`, a hook fails (it starts the system shell), so the copy's `git` comes first on PATH. The whole of Git is 407 MB; copying it took 19 s.
- **The plan's program** already keeps Agents on the plan out of the data folder (023, 025; read, not tried here). Using its sandbox for key Agents is rejected: it would tie key Agents to that program being installed and signed in.

### 3. What breaks and what still works

- **Unchanged** (they run at the normal level): the engine's writes, the board and its tools, the Brain, the gateway, Approvals and their cards, history guards and copies (made by the add-on), get the latest and share, Agents on the plan. Read, not tried on the real app.
- **Still works at Low** (tried): the Workspace and its copies, git with hooks, Python and venv, Node, pnpm, previews on localhost, killing and background jobs. The pinned tools sit in the data folder's `tools` folder; Low may read and run them, and that must stay so.
- **Changes:**
  - Each Agent gets its own `LocalLow\Joyfillia\<agent>\` for TEMP and for the npm, pnpm, pip and uv caches. The launcher sets these variables.
  - Outside a Workspace an Agent can write nothing, its Desktop and Downloads included. Today the reader already holds plain writes there.
  - `git config --global` and `pip install --user` fail.
  - Exported variables no longer carry from one command to the next; the working folder does.
  - Commands of 30,000 characters or more cannot travel in the variable. They are refused, in Joyfillia's words.
  - The engine's own (not Joyfillia's) approval prompt shows the rewritten command.
  - After an undo, pnpm asks once to rebuild `node_modules`, because the store moved (`CI=true` answers it).
- **To try on the real app** (read only): `git push` over HTTPS through the credential helper at Low, and a network `pnpm` or `pip install`.

### 4. The one-step undo

The add-on rewrites nothing while the file `<data folder>\joybot-low-off` exists. It is checked on every command, so the next command already starts plainly, with no restart and no lost Approval. To undo, the Owner runs this one line in PowerShell:

`New-Item "$env:HERMES_HOME\joybot-low-off"`

The Workspace labels may stay: when nothing runs at Low they open nothing. Removing them is one line per Workspace (`icacls <folder> /setintegritylevel (OI)(CI)medium`, tried).

### 5. "An Agent asks for more Budget"

It goes through what is built:
- A reached Budget stops the Agent with `pause_message` (`budget.py:103-111`): "… You can raise it in Settings, under Budgets, or I carry on tomorrow."
- A Mission's held Tasks wait for the Owner the same way (ledger, 22 November).
- The Owner raises it with his own press.

There is no new screen part and no new card. A Budget card on Approvals would need a drawing first. New words, one sentence, added to the tool result when Windows refuses a write inside Joyfillia's folder:

"Joyfillia's own folder belongs to the Owner, and no Agent's program may change it. If you need more Budget, stop and ask the Owner, who raises it in Settings, under Budgets."

### 6. Slices, tests, proof, cost if wrong

Each slice starts with a failing test. The Windows tests use throwaway folders and are skipped off Windows. Raise `VERSION` once.
1. **`low.py`, the launcher.** Tests: a Low child cannot write a stand-in data folder and can write a Low-labelled one; no admin group; the exit code passes through.
2. **The shell copy.** `install.py` copies the Git that `pm.shell.bash()` finds into `%LOCALAPPDATA%\Joyfillia\shell` and copies it again when Git's version changes. Test: the copy starts at Low through the launcher.
3. **The rewrite.** A second `pre_tool_call` callback answers `modify` for `terminal`, only for Agents on a key, and only while the off-file is absent. Tests:
   - Quoting: random commands with `'`, `"`, `$`, `*`, newlines and here-documents still run unchanged.
   - Nothing written at Low is evaluated by the engine's shell.
   - The working folder carries back.
   - A card's "Allow" runs the rewritten command (the merge also applies to `approve`, `plugins.py:1166`; test it).
4. **Workspace labels.** Set when a Workspace is added and once for the ones that exist; set back to medium when a Workspace is removed. Test on a throwaway folder.
5. **The other doors.** `execute_code` (in the engine's default tools, `toolsets.py:24`) and `browser_exec` (Python code, `tools/browser_use_cli.py:997`) run the Agent's code in programs the engine starts at the normal level. `computer_use` can press the Owner's own buttons. The launcher cannot reach any of the three. The guard refuses them for key Agents while the shut is on (decision 3).
6. **The words** for a refused write (section 5).
7. **Proof on the real app,** with a throwaway Workspace and a key Agent with the terminal:
   - `python -c` and `sqlite3` attacks on the store are refused, and the Budget on Settings is unchanged.
   - git, pnpm, venv and a preview work in the Workspace.
   - A send card still asks.
   - The off-file brings plain commands back on the next call.
   - Then the localhost probe below, the fast loop, and the engine-untouched check.

**Cost if wrong.**
- A launcher or rewrite bug stops every key Agent's command. It fails closed, and the off-file undoes it.
- A Workspace without its label cannot be written by an Agent, and says so.
- 407 MB of disk for the copy.
- If slice 5 is left out, the shut is only partial.

### What stays open, and how each is held

- **The dashboard on localhost.** Low can still open `127.0.0.1`. The token is kept out of an Agent's terminal (`tools/environments/local_env_policy.py:37`), and Low cannot read it from the engine's memory (tried). The gateway's listener withholds it from `/` (`gateway/run_api.py:83-86`). But a headless backend with its auth gate off serves it at `/` (`hermes_cli/web_server_dashboard.py:128-146`). Held by a probe in slice 7: from the Agent's Low terminal, fetch `/` and look for `__HERMES_SESSION_TOKEN__`, then try `PUT /budgets` (`dashboard/plugin_api.py:574`) without the token. If the token is served, Joyfillia's own routes that change things need their own check: a design question for later.
- **Reads.** Low still reads the store and the keys, so a script could send a key out over the network, as it can today. A "no read up" label per file worked on stand-ins: Low was refused, and the engine still read and wrote. But a file the engine replaces loses its label, and the `tools` folder must stay readable. This is a later slice, with its own trial and the Owner's yes.
- **Agents' Low programs share each other's Workspaces and Low folders.** That is the same as today.
- **Drives without permissions** (FAT, exFAT) have no labels. The data folder must be on NTFS.

### Decisions for the Owner (stop here until answered)

1. **The mechanism.** The ruling chose "Windows' own permissions" and rejected "a sandbox for every Agent's terminal". A permission on the folder alone cannot tell the engine from an Agent. The smallest way Windows offers is to start each command of a key Agent at Low: Windows' own integrity levels, no new program, but it changes how every key Agent's command starts. Yes or no?
2. **Labelling the Owner's real Workspace folders** (one `icacls` line each). This is a change to real folders' permissions, which this brief forbade for itself.
3. **The other doors:** refuse `execute_code`, `browser_exec` and `computer_use` for key Agents while the shut is on (recommended; key Agents lose the browser), or leave them open and the shut stays partial.
4. **A 407 MB copy of Git** in `%LOCALAPPDATA%\Joyfillia\shell`. It adds no new package, but it is a copy the add-on keeps up to date.

## Verification

(The orchestrator writes this.)
