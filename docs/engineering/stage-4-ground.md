# Stage 4, the Brain as notes and the Library: the ground

What the engine and Joyfillia already have for stage 4, read from the code on 23 November 2026 (brief 035). Nothing was run, installed or changed: this is a reading, not a measuring. It names the engine, as this folder may. Words are the [glossary](../GLOSSARY.md)'s. The features are the rows marked "(4)" in [the features](../product/features.md).

## 1. The Brain as it is built

**One store, one table of Memories, keyword search. No pages, no links, no files.**

- **Stored** in `<data folder>\joybot\brain.db` ([foundations](foundations.md)). A Memory (`joybot-engine/addon/joybot/store.py:57-79`) has its text, its layer (`company` or `workspace`), its Workspace, who recorded it, whether the Owner's own hand stated it, its source (`conversation`, `notes` or `owner`) and the conversation it came from, and two dates. The table and its keyword index are `store.py:160-200`; deleting wipes the words from the index and the write-ahead file (`store.py:183`, `:691-712`).
- **The schema** is one ordered list of steps, `_SCHEMA` (`store.py:158-438`), brought up to date on open by `PRAGMA user_version` (`store.py:564-581`). There are 15 steps today; the last four are the Roadmap (12), workers' copies (13), the board's folders (14) and a Mission's Budget (15).
- **What a Memory does not have:** a page, a title, a link to another Memory, a topic, a "same as" mark. Nothing groups Memories except the layer and the Workspace.
- **Who may write where** is `access.py:1-80`: every Agent reads Company memory; only the Chief of Staff records into it, and only the Owner moves anything else there (`access.py:3-5`, `:66`); Members read and write their Workspace; Readers read.
- **An Agent's two tools** are `brain_remember` and `brain_search` (`recall.py:28-64`). `brain_remember` takes the text, `stated_by_owner` and a Workspace name. It refuses an exact copy already in the same place (`__init__.py:241-243`, `store.same`, `store.py:782-790`): the only duplicate check that exists.
- **Before every turn** an Agent is given at most 6 Memories in 1,200 characters (`recall.py:19-22`, `__init__.py:185-199`).
- **The engine's own notes** (`MEMORY.md`, `USER.md` per Agent, `tools/memory_tool.py:1-5`) are the Agent's Private notes. When an Agent adds or rewrites one, the add-on copies it into its Workspace (`__init__.py:325-360`). Private notes are never shown as Workspace knowledge on their own.
- **The Owner's doors** (`dashboard/plugin_api.py:194-263`): list or search Memories, add one (stated by the Owner by definition), reword or move one, delete one.
- **The Brain screen** (`apps/desktop/src/plugins/joybot/screens/Brain.tsx:36-155`): a search box, two counts, "Add", the list of Memories (newest first, or found), and on the right the layers and Workspaces with their Members. It is one list. A map, pages and a "notes" view: not found. It is registered at `plugin.tsx:57-60`; the Session's bar opens it as a place, not as a tool (`shell/Bar.tsx:82`), and the tool panel has three tools only (`shell/ToolPanel.tsx:22`: files, preview, terminal).
- **The drawing** of a Session with its files (`design/screens/JF-06-session-files.png`) shows a `brain` folder with 23 entries inside the Workspace's folder, a Brain icon among the tools in the bar, and a book icon at the bottom left beside the microphone. None of the three is built.

## 2. Files in a Workspace's folder, and who watches them

- **The Owner's own file doors** (`files.py:1-40`, routes at `plugin_api.py:349-400`): list, read, write a file, its earlier versions, a star. Every path is held inside the folder; `..` and links out are refused (`files.py:30-40`). A write through these doors is the Owner's own hand: no Agent reaches them.
- **The hold on the folder** (`folder.py:1-26`): a rule over what the guard can read. It reads `write_file` and `patch`, and a terminal command as far as the command names a place. A change outside the folder, or inside its hidden history (`.git`), waits for the Owner's Approval. What a program does once started is not seen. Nothing in it treats any folder inside the Workspace's folder specially except `.git` and `.worktrees/` (`folder.py:100-160`).
- **The history check** (`history_watch.py:1-27`) looks only at `.git` (hooks and settings) of the folder, its copies and nested histories, before and after every tool call. Ordinary files, notes included, are not its business.
- **The wall for workers** (`worker_wall.py:1-22`) notes the folder's state by `git status` before and after each call of a worker and raises a card for any change outside the worker's copy. It cannot see an ignored file (`worker_wall.py:21`). So any file Joyfillia itself writes into the folder while a worker runs would raise a card against that worker unless git ignores it.
- **Save and share** (`history.py:250-404`): "Save" keeps every change (`add -A`); "Undo all" puts the folder back to the last save. Both skip ignored files. A folder with an online copy shares what is saved (`history_online.py`).

## 3. The engine's skills

**The engine already has skills per folder. They load only for a trusted folder.**

- **Where skills come from** (`agent/skill_utils.py:402-430`): a folder's own skills, then the Agent's own skills folder (`<Agent's home>/skills`), then extra folders named in settings. A folder's own skills win over the others of the same name.
- **A folder's own skills** (`skill_utils.py:511-614`) live in `<root>/.agents/skills/` or `<root>/.hermes/skills/`, where the root is the nearest folder above the work that holds a `.git`. They load only when that root is listed in the Agent's setting `skills.trusted_project_dirs` (`skill_utils.py:556-572`). The working folder and the list are read when a conversation starts: an awake conversation gets them when it next wakes (`skill_utils.py:514`; foundations, "An awake conversation keeps the tools and instructions it started with").
- **A folder's skill is scanned** before it loads, and one the scanner calls dangerous is left out; a scan that fails leaves it out (`skill_utils.py:621-660`).
- **A worker's copy** (`.worktrees/<name>`) has a `.git` file of its own, so its root is the copy, not the Workspace's folder. A copy's skills load only if the copy is trusted too.
- **An Agent's settings** are written by the add-on through the engine's own reader and writer (`attach.py:140-212`, `:334-352`). `skills.trusted_project_dirs` is not written today.
- **On the plan** the vendor program is started with every skill off (`plan.py:505-507`, checked before every turn at `plan.py:528-548`; ledger, 20 November 2026). A folder's skills do not reach an Agent on the plan.
- **The engine's app** has a capabilities screen that lists, switches on and off and installs skills (`apps/desktop/src/app/capabilities/skills/skills-tab.tsx`, calls in `apps/desktop/src/api/skills.ts:17-149`, routes in `hermes_cli/web_routers/skills.py:98-436`). Installing goes to the Agent's own skills folder, from online sources (`tools/skills_hub_*.py`). Joyfillia shows none of it.
- **The engine's bundled skills** (`skills/`, `optional-skills/`) are the engine's, under its licence, and many name other products and their authors (for example `skills/note-taking/`). They are not Joyfillia's Library.
- **The engine's skill tidier** (`agent/curator.py:1-7`) archives skills nobody used, every 7 days while an Agent is idle. It tidies skills, not memory.

## 4. The engine's scheduler

**It runs inside the engine, so it runs with the window closed; not with the computer off.**

- **Where it runs** (`cron/AGENTS.md`, `cron/scheduler_thread.py:1-10`): a ticker thread inside the engine's background program. The engine keeps running when the window is closed ([foundations](foundations.md#what-costs-time-when-forgotten)), so a scheduled job runs with the app closed as long as the engine runs. With the computer off, or the engine stopped, nothing runs.
- **A missed run** (`cron/missed_runs.py:1-30`): a recurring job that could not fire on time runs once at the next chance, by default (`cron.catch_up_missed`), and the misses are written down as one row. This matches the requirement "a Loop missed while the computer was off runs once at the next start" ([requirements](../product/requirements.md)).
- **A job with no Agent** (`cron/AGENTS.md`; `cron/jobs.py:1809-1846`): `no_agent=True` with a `script` runs a script file kept under `<data folder>/scripts/` and nothing else: no model, no cost. Scripts run on the engine's own Python (`cron/scheduler_script.py:142-212`).
- **A run nobody watches** cannot approve its own sends: the add-on sets `cron_mode` to deny (`attach.py:194-198`) and the guard refuses a send from a schedule (`guard.py:598-615`).
- **JoyBot's Schedules** are the engine's jobs, shown by the engine's app (features: "Schedules, Built"). No job of Joyfillia's own exists.

## 5. The Library, guided Sessions and saved prompts

- **The Library: not found** in Joyfillia's code (searched the plugin and the add-on for "library"). The tile is drawn on JF-04 and JF-06 (the book icon at the bottom left) and was ruled to stay a small tile there (ledger, 19 November 2026).
- **Starter kits, design packs, guided Sessions:** not found. The nearest thing is the four "Ways to start" on a new Session (`i18n/en/shell.ts:190-199`, `chat/NewSession.tsx:20-50`): each puts first words in the message box for the Owner to finish. Nothing is hidden from the Owner, so nothing needs "Show the exact instruction".
- **Saved prompts: not found.** Quick actions (Ctrl K, `shell/QuickActions.tsx`) search commands and places; they hold no prompts.
- **Earlier versions and stars in Files** are built (`plugin_api.py:381-400`); the stage 1 ruling that left them "for the stage that brings the Library" (ledger) is spent.

## 6. Not measured

- Whether the engine loads a folder's skills for a Session started by Joyfillia's own Session code (the working folder the engine sees for a Session in a Workspace). Read, not run.
- How long the scheduler's ticker takes to notice a new job written while the engine runs.
- The cost of writing all notes of a Workspace with many Memories (a few thousand) on every change.

## What this means for the design

1. **Notes are new.** The store has no pages or links. Notes need a page for each Memory, a writer that turns the store into files, and a reader for what changes in them. The store stays the one Brain ([decision 0002](../decisions/0002-one-brain-in-one-shared-store.md)).
2. **Notes inside the folder meet three watchers.** The hold reads Agents' writes and can refuse them; the history check ignores them; the wall for workers and Save see them unless git ignores them. Keeping the notes out of the folder's history answers all three, and keeps the Brain off an online copy.
3. **The engine gives skills per folder, behind a trust list.** A Workspace's skills fit in `<folder>/.agents/skills/` with the folder written into each Member's trust list. Because a trusted skill is read as instructions, an Agent's write there must wait for the Owner, as a write into `.git` does.
4. **Skills do not reach an Agent on the plan** by Joyfillia's own ruling. The Library says so, and guided Sessions and prompts, which are only words, work on the plan as on a key.
5. **The scheduler can run the nightly tidy-up with the app closed**, as a job with no Agent and no cost. With the computer off it runs once at the next start.
6. **Merging and promoting with no model** can only find copies by their words. Anything that needs judgement is a proposal for the Owner, which also keeps the rule that only the Owner moves a Memory into Company memory.
7. **The Library has no content.** Nothing runs on sample data, so its first set must be written new, as Joyfillia's own, before the shelf shows anything.
