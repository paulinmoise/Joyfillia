# Joyfillia: how it is put together

For the people and agents who build Joyfillia. The product itself is described in [docs/product](../product/). The working rules and how to start the app are in [JOYFILLIA.md](../../JOYFILLIA.md) at the root.

This page names the engine Joyfillia is built on. The product documents do not.

## The parts

```
 Joyfillia desktop app  (a window; Joyfillia's own screens are one bundled plugin)
        |   talks over a local connection, on this computer only
        v
 The engine  (one background program that runs every Agent; never edited)
        |
        +-- Agent 1  --+
        +-- Agent 2  --+--  each loads Joyfillia's add-on  -->  one local store
        +-- Agent n  --+                                      (the Brain, the Workspace
        |                                                      register, spending,
        |                                                      Approvals, Missions)
        +-- task board, schedules, Helpers
        +-- model providers, a browser, an Agent's email, a hand-off to a vendor's program
```

- **The engine** is Hermes Agent, an open-source agent engine under the MIT licence, taken at release `v0.23.1` ([licences](licences.md)). One background program runs every Agent and keeps running when the window is closed. The app talks to it over a local connection.
- **An Agent** is one of the engine's profiles: its own model, tools, skills, keys and text about itself.
- **Joyfillia's screens** are one bundled plugin, `apps/desktop/src/plugins/joybot/`. The engine's app finds it automatically.
- **Joyfillia's add-on** for the engine is `joybot-engine/addon/joybot/`. It is the Brain, the guard that holds Approval and the Budgets, Missions, and the web address the screens call (`/api/plugins/joybot/`).
- **The store** is one database file, `<data folder>\joybot\brain.db`, shared by every Agent.
- **The data folder** holds everything of one Company: each Agent's settings and keys, the store, the engine's own records. It is not in this repository.

The two folders named `joybot` hold the staff's features, which is where that name belongs ([decision 0007](../decisions/0007-the-name-joyfillia-and-joybot.md)).

## What the engine gives, and what Joyfillia adds

| The engine gives | Joyfillia adds |
|---|---|
| The loop that runs an agent, its tools, the model providers | The Brain, in three layers, in one shared store |
| A profile for each agent, with its own model, tools and skills | Agents with a name, a role and a character; hiring; the Chief of Staff |
| Temporary assistants (Helpers), group conversations (Rooms), schedules | Workspaces, Members and Readers |
| A task board shared by all profiles, which starts each task as its own program | Missions: a Boss, a Plan, Tasks, a Review, on top of that board |
| A record of usage and cost, with no cap | Budgets that stop spending |
| A question before a dangerous command | Approval before anything is sent outside the Company, and the Approvals screen |
| A terminal, an editor, a preview, a browser tool, copies of a folder, a catalogue of connectors, voice, messaging adapters | The screens that show them as Joyfillia's own: stage 1 onwards |

## The three rules of the fork

1. **The engine is not edited.** Nothing under the engine's Python folders (`agent/`, `gateway/`, `tui_gateway/`, `hermes_cli/`, `tools/`, `plugins/`, `cron/`, and the `.py` files at the root) is changed. The check is in [JOYFILLIA.md](../../JOYFILLIA.md).
2. **Joyfillia's code lives in its own two places**: the bundled plugin and the add-on.
3. **Every edit to one of the engine app's desktop files carries a comment starting `JOYBOT:`** that says why, so they can be listed with `git grep -n "JOYBOT:"` and carried across an engine update. That marker is searched for by name, so it stays as it is.

### How the add-on reaches every Agent

The engine finds a memory add-on in the data folder of the Agent that is starting, and each Agent has its own folder. So `joybot-engine/install.py` copies the add-on to `<data folder>\plugins\joybot` and to `<data folder>\profiles\<Agent>\plugins\joybot`, and sets it as each Agent's memory add-on. Copies are compared by content. After the add-on changes: run the installer, then restart the engine. Raise `addon/joybot/VERSION` with every change; the web address reports it.

The add-on also writes each Agent's settings (`attach.py`) at install, when the engine comes up and after a hire: the Brain as memory add-on, a 24-hour wait for an Approval, approvals never off, schedules never approving themselves, no sign-in picked up from the computer (`auth.adopt_external_logins: false`), no free tier of the engine's maker, no setup chat of the engine's own, and a limit on Tasks at once from the computer's memory.

## Engine functions that are not promised to stay

Joyfillia uses a few parts of the engine that it does not publish for add-ons. Each is used inside a `try`. **Check all of them after every engine update.**

| Used for | Where | If it moves |
|---|---|---|
| The price of a model call (`agent.usage_pricing.estimate_usage_cost`) | `guard.py` | Spending reads "not priced" and no Budget is ever reached |
| Knowing a run nobody watches (`tools.approval._unattended_contexts`) | `guard.py` | A schedule's send is still refused, but its request waits until a restart or 24 hours |
| Knowing "approve everything" is on (`tools.approval._yolo_active`, `approval_context._get_approval_mode`) | `guard.py` | A send goes out and is shown as "Ran without asking you" |
| The task board's functions | `board.py` only | Missions say the task board cannot be reached; nothing else breaks |
| Reading a worker's own conversation (`hermes_state.SessionDB`, opened read only, with its `_connect_read_only`: the short wait, and no file made beside a store) | `task_work.py` only | A worker's pane says its commands cannot be read now, and keeps what the worker said |
| Where work runs and where a path leads, as the file tools read them (`tools.file_tools_paths._authoritative_workspace_root`, `_resolve_path_for_task`) | `folder.py` | A file tool's change outside a Workspace's folder is no longer refused; the problem is noted for the Owner |
| The names in the engine app's conversation screen that Joyfillia's stylesheet hangs on | `ui/chat.css` | The conversation falls back to the engine's own look |
| The names in the engine app's window frame that Joyfillia's stylesheet hangs on (`data-titlebar-cluster`, `data-slot='statusbar'`, `data-tree-group`, `data-panel-header`, `data-tree-split`) | `ui/shell.css` | The engine app's own top strip and status line come back, beside Joyfillia's bar |

## Limits that are rules, not walls

- **No sandbox on Windows.** Without containers, an Agent that may run commands runs them with the person's own permissions. Folder limits are applied in Joyfillia's tools.
- **The Brain's access rules** hold for the Brain's own tools. An Agent with file tools can read the data folder.
- **Approval** recognises a send made with the tools and commands Joyfillia knows. It does not see something sent by clicking in the browser, by code the Agent writes and runs, or by a program it does not know.
- **The money is an estimate** from list prices, not the provider's bill. The call that crosses a Budget, and one closing call, are still paid for.

## What costs time when forgotten

- **Closing the window does not stop the engine.** It keeps running for its data folder. Only a restart of the engine, or ending its program, restarts it.
- **Never restart the engine while an Approval waits.** The request is lost, and that conversation holds every new message behind "Turn lost during restart" until Discard is pressed.
- **An awake conversation keeps the tools and instructions it started with.** Changed settings reach it when it next wakes.
- **A page added to the plugin exists only after the app is reloaded.** Hot reload does not register it.
- **A first run is tried on a new data folder with storage of its own** (`HERMES_DESKTOP_USER_DATA_DIR`), with the add-on installed before the first start. Never on the development data folder.
- **A test Mission leaves Memories behind and can touch what waits on the Owner.** Look at Approvals and Memories before and after every test run, and delete what the run made.
- **The engine ships its own Python.** Joyfillia must use it and never the computer's own: an older database library there loses writes.
- **On Windows, write a script file** when a command holds apostrophes or backslashes. A path that starts with `/` is rewritten by Git Bash: set `MSYS_NO_PATHCONV=1`.
- **Run the checks one after another**, never two test runs at once: they share one log.

## Taking an engine update

1. Fetch the engine's source (`upstream`) and merge the new release into `main`.
2. Conflicts can only be at the marked edits. Keep Joyfillia's side and re-apply the reason in the comment.
3. Run the engine check: the diff of the engine's folders against the new release must be empty.
4. Check every row of "Engine functions that are not promised to stay".
5. Run Joyfillia's tests, then start the app and walk one Mission.

## Checks on every branch: a proposal, not yet approved (brief 245, 27 November 2026)

Nothing here is built. No CI file exists for it. It waits for the Owner's yes.

### What a Linux run gives today

Measured on a Linux cloud computer (4 processors, 8 GB) at `d353d07e2b` plus brief 245's skip marks.

| Check | Result on Linux | Time |
|---|---|---|
| Types | Pass. Node's default memory ran out; it passed with `NODE_OPTIONS=--max-old-space-size=6144` | 58 s |
| Lint | No errors, 431 warnings | 57 s |
| Our own screens' tests | 2,269 pass in 181 files | 103 s |
| The add-on's tests, before the marks | 205 failed, 39 errors, 11,950 passed, 244 skipped | 22 min |

What the 244 add-on failures were:

| Class | Tests | What |
|---|---|---|
| Needs Windows, now skipped off Windows with a reason | 234 | The Vault's protection of a value (197), a caller's integrity level (24), a program at Low (3), junctions made with `mklink` (3), Windows path forms and `cmd`'s `del %VAR%` (3), backslashes of a Windows path in a setting, `low.is_on`, a store that calls `ctypes.WinDLL`, a `.cmd` |
| A real fault on Linux, not skipped | 6 | The merge's check for a file in use moves each file aside and back (`history_copies._in_use`); on Linux that changes the file's ctime and git then refuses the merge ("not uptodate"): `test_team_api` clash tests (3 in the whole run, up to 7 run alone). A swapped file is told by device and inode only (`plugin_shelf._same`); Linux gives the new file the old inode at once. A hook written without the run bit runs on Windows, not on Linux (`test_history_online`, finding 6). `source ~/.bashrc` finds a real `~/.bashrc` on this computer (`test_handed_ordinary_review199` case 9) |
| Flaky | 4 | `test_history_copies` and `test_session_copies`: pass alone, and 4 or 5 others in those files fail in each run of the two files: most likely the same ctime fault |

So a Linux run is not green yet: about 10 failures stay, all from the merge's ctime fault and three test assumptions. A job that gates branches needs those fixed first, in the add-on (`history_copies.py`, `plugin_shelf.py`) and in two tests.

### The two jobs

| Job | Runs | On | Minutes a run |
|---|---|---|---|
| Linux, every push to any branch | Install from the lock files and the tools; types; lint; our screens' tests; the add-on's tests | `ubuntu-latest`, 2 processors, 8 GB | About 30 measured here on 4 processors (25 of checks, about 4 of install). On 2 processors, guessed 35 to 45 |
| Windows, every push to any branch | The add-on's tests of the guard, Low and the Vault: every file with a Windows-only skip, and `test_guard*`, `test_low*`, `test_vault*` | `windows-latest`, 2 processors, 8 GB | Not measured: no Windows here. Guessed 15, install included |

Runs a day, from the last week's history (20 to 27 November): branches with commits of their own, per day, 1 to 82 (mean 27); commits on `main`, 11 to 86 a day (mean 49, pushed in fewer pushes). Guess: 50 runs a day, between 27 and 80.

### What it costs

Prices: GitHub's own pages, read on 27 November 2026: [runner prices](https://docs.github.com/en/billing/reference/actions-runner-pricing) give Linux 2-core $0.006 a minute and Windows 2-core $0.010 a minute; [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) gives $12 a month included on GitHub Free and $18 on Pro and Team, and free standard runners only for public repositories. This repository is private. Neither page has a date of its own.

| Runs a day | Linux (40 min × $0.006) | Windows (15 min × $0.010) | A month of 30 days, before the $12 to $18 included |
|---|---|---|---|
| 27 | $6.48 | $4.05 | $316 |
| 50 | $12.00 | $7.50 | $585 |
| 80 | $19.20 | $12.00 | $936 |

Cheaper ways, each a choice for the Owner: cancel a branch's older run when a new push comes (most of a day's pushes are minutes apart); run Windows only on a pull request to `main`, about one a merge (the board's waves, a few a day: under $30 a month); skip the add-on's suite when only documents changed.

### What a Windows runner cannot do that the Owner's computer can

- It runs as an administrator with User Account Control off (GitHub's [runner page](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)). The tests that take "this process" as Medium may see High there; Low itself can still be started.
- No real app: no screen anyone looks at, no real-app round, no Approval a person answers.
- No real data folder, keys, Agents on the plan, or Company, and no engine running beside it for days. The Vault there protects values for a user who is gone after the run.
- A new computer every run: what a long-lived folder, an update of the engine or a full disk do is not seen.
