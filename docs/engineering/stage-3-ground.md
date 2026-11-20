# Stage 3, Teams: the ground

What the engine and Joyfillia already have for stage 3, read from the code on 21 November 2026. Nothing was run, installed or changed: this is a reading, not a measuring. It names the engine, as this folder may. Words are the [glossary](../GLOSSARY.md)'s. The two drawings are `design/screens/JF-02-team-terminal.png` (a Boss, three workers, each on its own copy, "Merge what is done") and `JF-03-roadmap.png` (five columns, cards with a priority and an area).

## 1. Copies of the folder

**The engine makes them. Nothing merges them back.**

- **The engine's app (Electron main process) makes and removes a copy.** `apps/desktop/electron/git-worktree-ops.ts` runs `git worktree add -b <branch> <dir>` (`:296-334`) and `git worktree remove` (`:384-393`). The copy lives at `<repo>/.worktrees/<name>`, the branch is `hermes/<name>` (`:334`), and it is always put under the main checkout (`mainRoot`, `:225`). A folder that is not yet a git repo is started with `git init` and an empty first commit (`:189-215`). The door is `hermes:git:worktreeAdd` / `worktreeRemove` (`git-ipc.ts:44-48`).
- **The engine's own screens reach it** through a dialog in the sidebar (`apps/desktop/src/app/chat/sidebar/projects/worktree-dialog.tsx`, `store/projects.ts:1488`) and a key binding (`use-keybinds.ts:343`). Joyfillia's plugin does not: no call to a copy or to git is in `apps/desktop/src/plugins/joybot/` (searched for "worktree" and "git").
- **A board Task can run in a copy.** `hermes_cli/kanban_db_workspace.py:715` makes `<repo>/.worktrees/<task id>` on branch `wt/<task id>` for a Task whose kind is `worktree`. **JoyBot's Missions do not ask for it:** `joybot-engine/addon/joybot/board.py:120` makes every Task `scratch`, a folder of its own that is deleted with the Task (`board.py:65-66` tells the Agent to name its files).
- **Clean-up** (`kanban_db_workspace.py:426-475`): a finished Task's copy is removed only if it is clean and every commit is already on a remote. Any doubt keeps it. Its own branch `wt/<id>` is deleted with it; a named branch is kept. A copy another live Task uses is kept too (`:239-251`). The CLI's pruner does the same (`hermes_cli/worktree_ops.py:1111`).
- **Merge back: not found.** Looked in `worktree_ops.py`, `kanban_db_workspace.py`, `kanban_db_dispatch.py` and the app's `electron/git-*.ts`: no `git merge`, `rebase` or clash handling. The engine only decides whether work is already on a remote (`worktree_ops.py:632-770`). A clash has no code at all.

## 2. Missions today

- **Stored** in the one store: Mission, its Plan's Tasks and states (`mission_books.py:55-59`, `:166+`). Mission states are `planning, working, in_review, for_owner, accepted, sent_back, stopped, failed` (`missions.py:16`). A Plan has 2 to 6 Tasks, a finish line and a reviewer (`missions.py:13`, `:44-52`).
- **Run** on the engine's task board. `board.create` (`board.py:101-142`) makes one board Task per Plan Task, each waiting for the Tasks it comes after, then a Review Task that waits for all. Each is labelled `mission-<n>` (`board.py:51`). The engine's dispatcher starts each Task as its own program for the assigned Agent (`kanban_db_dispatch.py`, ticks every 60 seconds, `config_defaults.py:1880`).
- **A worker gets a Task** as the board Task's text (`board.py:59-73`); what earlier Tasks handed over reaches it through the board's links.
- **A report comes back** as the Task's summary, result and named files, read by `board._state` (`board.py:211-235`). The Boss is not called when a Task ends. The Mission's state is worked out when someone looks (`mission_books.py:423-467`), the screen polls it, and the Owner then clicks Accept or Send back (`dashboard/plugin_api.py:1173-1206`). Only then is the Boss told (`missions/actions.ts:81`).
- **The Boss does not act on a report by itself.** It writes the Plan once (`mission_plan`, `plugin_api.py:1072`, `:1208`) and takes no part until the Owner decides. "Autopilot" and a cap per hour: not found.
- **A Session cannot become a Boss.** The Boss is a standing Agent named when a Mission is started (`plugin_api.py:1072-1100`, default the Chief of Staff). Its brief goes to that Agent's own conversation (`missions/actions.ts:57-69`). `lead_session` is only kept to count the Boss's cost (`mission_books.py:555-574`). Nothing starts a Worker as a Session.
- The Mission needs the Boss plus at least one other Member of the Workspace (`plugin_api.py:1088`).

## 3. Saving and sharing

**All the git calls are in the engine's app; none in Joyfillia's plugin.** They run in the app's Electron main process, through the `simple-git` helper and the `git` and `gh` programs on the computer (`electron/git-review-ops.ts:84-96`).

| What | Where |
|---|---|
| What changed: list, diff, a file against the last save | `reviewList` `:300`, `reviewDiff` `:393`, `fileDiffVsHead` `:441` |
| Stage, unstage, throw a file's change away | `git add` `:477`, `git reset` `:485`, `git checkout HEAD --` `:497-500` |
| Commit, with an option to push | `reviewCommit` `:527` (`add -A`, commit, `push -u origin`) |
| Push | `reviewPush` `:602` |
| Pull request: is `gh` signed in, is there one, create it | `reviewShipInfo` `:619`, `reviewPrList` `:688`, `reviewCreatePr` `:757` (`gh pr create --fill`) |
| Branches, switch, base branch, repo status | `git-worktree-ops.ts:417`, `:505`; `repoStatus` `:780` |

- **Pull and merge: not found.** Only `fetch` of one branch (`git-worktree-ops.ts:30`) and `merge-base` (`git-review-ops.ts:237`).
- The engine's app has a review screen for these; Joyfillia shows none of it yet. The calls go through the app's own doors (`git-ipc.ts:65-103`), not through JoyBot's guard, so a push or a pull request made from them is a send that Approval does not see.

## 4. The task board

- **Columns:** the engine's board has `triage, todo, scheduled, ready, running, blocked, review, done`, and `archived` (`hermes_cli/kanban_workflow.py:114-142`). The roadmap drawing's five (Idea bank, Backlog, In progress, Testing, Done) are not these.
- **A card holds** (`kanban_db.py:778-830`): title, body, one `assignee`, `priority` (a whole number), `created_by`, times, `tenant`, a workspace kind, path and branch, a model for that Task, skills, retry counters. **Area: not found** (searched `kanban_db.py`). "Must-have / Nice-to-have / Considering / Unlikely" is not a stored thing; it would have to be a mapping of the number.
- **JoyBot uses the board only for Mission Tasks**, on the first board (`board.py:24`), and hides it behind Missions. Their board status is turned into JoyBot's words (`board.py:33-40`).
- **A Roadmap page in Joyfillia's plugin: not found.** The plugin's screens are Home, Mission, Brain, Approvals, Settings, AI accounts and dialogs (`plugins/joybot/screens/`). `plugin.tsx:83` registers Mission only. The engine's app also has a board of its own, reached through the plugin path `/api/plugins/kanban/` (`src/api/plugins.ts:71`).
- A card to Session in one click, "Agents move their own cards" and "Tidy": not found.

## 5. Budgets

- **Stored** as two settings in the store: `budget.company_per_day` (default $2.00) and `budget.agent_per_day` (default $1.00), empty meaning no limit (`budget.py:12-15`, `:57-78`). A day is the PC's own day (`:81`).
- **Counted** from the usage the guard records after each call, priced with the engine's price function (`guard.py:206`; foundations: "Engine functions that are not promised to stay").
- **Enforced** twice: before a turn's first model call (`guard.py:363-385`) and before every tool call (`:588-604`). A Task inside a held Agent is parked with a note `budget` (`:348-358`, `mission_books.py:533`), and set going again when the Agent may run (`mission_books.py:482-514`). The Company's Budget is checked first (`budget.py:89-96`). A turn on a plan has no price and is not stopped by a Budget, only by the limit of runs (`guard.py:376-381`, `plan.py:401`).
- **For one Mission, what exists:** the Mission's cost is already summed from its Tasks plus the Boss's planning calls (`mission_books.py:555-574`), and shown on its screen. **What is missing:** a stored amount per Mission, a check of it in `guard.py` (`reached` knows only `company` and `agent`, `budget.py:29-33`), and a way to hold every Task of one Mission. A Mission on plans costs nothing, so its Budget would have to count runs as well.

## 6. Failures

- **The engine retries.** A crash, a time-out or a failure to start counts as a failure; at `DEFAULT_FAILURE_LIMIT = 2` the Task is parked as `blocked` (`kanban_db_dispatch.py:37`, `:1377-1403`). A Task that ended without finishing properly gets three tries (`:935`). A Task may set its own limit and its own maximum run time (`:643`).
- **Nobody is told in JoyBot.** The engine can push "completed / blocked" events to a chat on a messaging platform (`kanban_notify_subs`, `kanban_db.py:955-982`); JoyBot sets none up. JoyBot reads why a Task failed (`crashed, timed_out, could_not_start, asked_for_help, parked, missing`, `missions.py:21-23`, `board.py:198-208`) and the Mission screen says it (`missions/model.ts:112`). That is the Owner's reading, on the screen, when they look.
- **The Chief of Staff does not hear of it.** No code sends a failure to it (searched `board.py`, `mission_books.py`, `guard.py`, `staff.py`). A retry by JoyBot: only a Task held for a Budget is set going again (`mission_books.py:482`); any other failed Task stays failed, and "Send back" is the Owner's.
- **A stall:** only the engine's maximum run time (`kanban_db_dispatch.py:643`) and a heartbeat column (`kanban_db.py`) look for one. Whether a Mission Task has a maximum run time set: `board.py` sets none.

## 7. A worker on a plan

- **What carries the choice is the Agent's own settings**, not the Task. `plan.to_plan` (`plan.py:339`) writes the Agent's model as provider `openai`, runtime `codex_app_server`, and may name a reads-only starter (`plan.py:351`, `:367`). A Task for that Agent starts the Agent's program, so it would think on the plan. Another Agent of the same Mission on a key uses its own settings. The two can run together; one Agent's choice does not touch another's. The guard already knows a turn on a plan (`guard.py:372`) and counts it as a run, inside a Task too (`:379`).
- **A Task's own model:** the board has a per-Task model (`kanban_db.py` schema), and JoyBot fills it with the Mission's one model (`board.py:120`). Nothing sets it per Task, and nothing sets a program, account or effort per worker.
- **Not tried:** a board Task started on the Codex runtime on the real app. Stage 2 proved a Session's turn, not a Task's (`stage-2-ground.md`, "Not measured"). The shut-in folder is the Workspace's; a Task on `scratch` would be shut in its own folder, not the Workspace's. This was not read to the end and is open.

## 8. The box on Home

- A one-line field with the Chief of Staff's name beside it (`screens/Home.tsx:395-460`). Send puts the words into the Chief of Staff's own conversation as if typed there (`hermes.tsx:280`, `sendToChiefOfStaff`, through `createSender` in `send.ts:32`). If it cannot, the words are kept in that conversation's box and the Owner is told (`hermes.tsx:277-279`). Starters fill the box (`:455-457`).
- It does not open a Mission, name a Workspace or choose a Boss. A Mission starts from `NewMissionDialog` only: a sentence, a Workspace, a Boss (`screens/NewMissionDialog.tsx`, `missions/actions.ts:57`), which costs one brief to the Boss.
- Starting one from the box needs: a way to tell a Mission-sized request from a question; a Workspace and a Boss picked or asked for; the same checks `startMission` makes (the Boss can answer, the Workspace has another Member); and the Owner's say before anything is paid for. Not designed.

## What this means for the design

1. **Copies exist, merging does not.** The merge, the clash stop and "never throw away unmerged work" are all new code. Nothing in the engine says what a clash looks like.
2. **Git runs in the app's main process, outside JoyBot's guard.** A push or a pull request made there is a send Approval does not see. Joyfillia's own saving and sharing must pass Approval, or be limited to the Workspace's folder.
3. **Mission Tasks are `scratch` today.** A Worker with its own copy of the folder means changing the kind, the path and the clean-up rule: a scratch folder is deleted with its Task, a copy is kept unless clean and pushed.
4. **A Session can be started in a copy today by the engine's own dialog; nothing makes a Session a Boss or a Worker.** The Boss is a standing Agent, and the Mission screen is built on that.
5. **No part of a Mission reacts to a report by itself.** "Autopilot" and failure reports to the Chief of Staff need a new trigger: the engine's notify list, or a look on a timer.
6. **The engine's board has eight columns and no area.** The five-column Roadmap is a mapping, and a new field if "area" must be stored. The page itself does not exist.
7. **A Budget for one Mission is a third kind in `budget.py` and a check in `guard.py`.** Its cost is already summed; a plan's turns carry no price and need a count.
8. **The plan choice is per Agent.** Mixed Missions (one on a plan, one on a key) fit as they are; a per-worker choice of program and effort does not exist.
9. **The box on Home sends text and nothing else.** A Mission from it is a new decision for the Owner, not a small change.
