# Stage 5, connected apps, the Vault and the Owner's desk: the plan

Status: **recorded on 23 November 2026, for building.** It follows [the design](stage-5-design.md) and stands on [the ground](../engineering/stage-5-ground.md). Stage 5 is tier 3 as a whole: it handles secrets, permissions and control of the computer. Each phase still says its own tier.

## How every phase is worked

Each phase is cut into briefs in `docs/process/briefs/`, one per worker, each with a board row. A brief's "Done when" is a command, and for anything on screen a picture of the real app beside its drawing. The orchestrator runs every check again before a result counts. A phase ends with the fast loop; the stage ends with the full run. Every tier 3 phase gets a security review by a model other than the one that built it. Nothing runs on sample data: a check uses throwaway folders, a throwaway data folder, a test server run inside the tests, or the check Workspace "Zz check".

Where the code goes, so that parallel builders do not collide:

- **One module owns each rule.** The Vault: `vault.py`, which also owns the one tool-result hook (it calls `apps.py`'s wrap, then scrubs; fail-closed) and the terminal-output hook. Which engine keys live in the Vault: `vault_keys.py`. Which terminal and file steps delete or install, and the four kinds of card: `actions.py`. What a connector call does (reads, changes, sends, deletes, spends), which app it belongs to, and what an Agent may do in each app: `apps.py`; `outside.py` asks it about connector calls and keeps no word list of its own for them (its `_WRITING` no longer decides a connector call). Which section of the Inbox an item belongs in: `inbox.py`. A Loop's rules: `loops.py`. What a browser step is and whether it asks: `browser_rules.py`. Computer steps: `computer_rules.py`. All in `joybot-engine/addon/joybot/`.
- **The guard only wires.** `guard.py` calls each rule module from `_before_tool` in one line each, and refuses or raises the card. Phase 3 owns the seam (a short list of rule checks the guard runs in order) and merges first; phases 4 and 6 rebase on it, and every later phase adds one entry.
- **Doors in their own file.** Each part's routes are a router in `dashboard/<part>_api.py`, included from `dashboard/plugin_api.py` by one line; the browser's are in `dashboard/browser_api.py`. Every door refuses a caller below Medium, as 031's routes do.
- **Tables.** Each part's tables are one migration in `store.py`, named after the part. At merge the orchestrator puts migrations in merge order.
- **`VERSION`** is raised by each builder; the orchestrator renumbers at merge (known cost of parallel work, ledger 23 November 2026).
- **The plugin.** New screens are new files. The shared files (`plugin.tsx`, `shell/Sidebar.tsx`, `shell/Bar.tsx`, `i18n/en/shell.ts`) change by a few lines per phase, merged one after the other.
- **Brief 031 must be on `main`** before any phase that hands a value to a command, labels the Vault for Low, or proves anything against a program at Low (marked "031" under "Waits on").

The checks below use these commands, from the repository's root unless said:

- the add-on: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`
- the plugin, from `apps/desktop`: `pnpm run typecheck`, `pnpm run lint`, `pnpm exec vitest run --project ui src/plugins/joybot`
- the engine untouched: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing

## Phase 1. Measuring first

Four questions, answered on throwaway folders and a throwaway data folder, written in [what is built](../engineering/what-is-built.md) by the orchestrator. Nothing goes to `main` but the findings. What they find may change phases 2, 7 and 10.

1. A value protected with Windows' data protection (`CryptProtectData` through `ctypes`) and written to a file with a no-read-up label: a program at Low cannot open the file; the engine's level can read and replace it, and the label is still there after a replace; whether a program at Low can unprotect a copy of the blob it was handed; whether a program at Low can read a Credential Manager entry (`CredReadW`). If Low can open the file, the Vault uses Credential Manager instead and phase 2 is told. If Low can read both, phase 1 stops and goes to the Owner (the design's "Needs the Owner"); phases 2, 7 and 8 wait.
2. A secret source registered by the add-on is in place when a profile starts, in the gateway and in the dashboard's process, and its value reaches the provider call; a value missing from the source leaves the key unset, with no fallback to an old value. Tried with the engine's own registry in a test, then once with a gateway on a throwaway data folder and a made-up key.
3. A folder labelled no-read-up with inheritance (`mcp-tokens/`): a file the engine writes there by replacing it keeps the label, and Low cannot read it.
4. Two connector entries of one app under two names keep two sign-in files (read in `tools/mcp_oauth.py`, then tried with a test server); and whether one entry given to two Agents needs a sign-in per Agent, since sign-in files are kept per Agent's folder (`mcp_oauth.py`, `HermesTokenStorage`). If it does, phase 10b signs in once per Agent ticked.

- **Owner module:** none (findings only).
- **Files:** trial scripts in `%TEMP%`, removed after; the findings in the brief's report.
- **Check:** the report shows, for each question, the command run and its output; no trial folder, label or entry is left (`icacls` and `cmdkey /list` of the trial names print nothing).
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** the orchestrator reads the findings; a second model reviews only if a phase's design changes.
- **Waits on:** 031 (its launcher starts the Low probes). **Without the real app:** yes, except question 2's single gateway run on a throwaway data folder.

## Phase 2. The Vault at the bottom

`vault.py`: add a value under a name and a kind (key with the one host it is for, if any; password; saved login with its site), change it, remove it, list names (never values), choose names per Workspace, keep and take back a first-use yes. Values in files in the data folder, protected for the Owner's Windows user and labelled no-read-up (or Credential Manager, if phase 1 says so). A value leaves the module only through three named calls: to the engine's secret source (phase 7), to a command's environment (phase 8), to a page field (phase 13). Doors: list, add, change, remove, choose.

- **Owner module:** `vault.py`.
- **Files:** `joybot-engine/addon/joybot/vault.py`, `store.py` (migration `vault`), `dashboard/vault_api.py`, one line in `dashboard/plugin_api.py`, `joybot-engine/tests/test_vault.py`, `test_vault_api.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_vault.py test_vault_api.py`: a value comes back the same through each of the three calls; no door returns it; a made-up value planted in a test is found in none of the store, the log, a door's answer or an error; the file is unreadable to a Low child; a door refuses a caller below Medium; a name not chosen for a Workspace is refused for it. No real app. The Low test is run again by the orchestrator on the Owner's Windows computer before the phase counts; a skip there counts as a failure.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high.
- **Waits on:** phase 1, 031. **Without the real app:** yes, but the Low test counts only on Windows.

## Phase 3. The guard's new kinds: spending, deleting, installing

`actions.py` reads a terminal or file step the way `outside.py` does and says whether it deletes or installs, and what. It owns the guard's seam and the four kinds of card (spending, deleting, installing, a first saved login); whether a connector call spends is `apps.py`'s (phase 4), whether a browser step spends is `browser_rules.py`'s (phase 13), and each raises this phase's spending card. Deleting inside a Workspace's folder: held only when the file cannot be brought back, asked of `history.py` (in the last save and unchanged) and `versions.py` (an earlier version kept); never in a worker's copy. Installing: a whole-computer or user install, a skill, a plugin or a connector; not a project's packages inside the folder. The guard raises each on the same card and list as a send, refuses them where nobody can answer, and never relaxes spending. The Approvals and Needs you lines get the four headlines.

- **Owner module:** `actions.py`.
- **Files:** `joybot-engine/addon/joybot/actions.py`, `guard.py` (the seam, one entry), `tests/test_actions.py`, `tests/test_guard_actions.py`, `apps/desktop/src/plugins/joybot/i18n/en/approvals.ts`, `screens/Approvals.test.tsx`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_actions.py test_guard_actions.py test_guard.py test_outside.py`; the joybot vitest. On the real app, in "Zz check", Shema (on a key): `winget install` raises a card; deleting a file never saved raises a card; deleting a saved, unchanged file does not, and the file comes back from the last save. Pictures of the two cards.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high.
- **Waits on:** nothing (day one); it lands the seam first; its real-app proof on a key needs 031. **Without the real app:** yes up to the real-app proof.

## Phase 4. The rules for apps

`apps.py`: each app's level, the "Ask before it changes anything" switch and the actions the Owner took "asks" off, actions switched off, the Agents who may use it, the conversations where it is paused, and the record of every call (app, tool, Agent, conversation, time, outcome; never the arguments' values). `apps.py` names each app's engine entry itself (`joybot_mail_1`, never with `__`) and maps a call to its app by that name, never by the name the Owner typed. A call reads only when its app marks it read-only and its original tool name, taken from the engine's registry (not the prefixed, possibly shortened name), starts with a reading verb; everything else changes, and with "Ask before it changes anything" on it asks, unless the Owner took "asks" off that one action (never a spend). A tool not on the list the Owner last saved starts off; a read-only mark the server changes later cannot make a saved changing tool read. If the original name cannot be found, the call changes. `apps.py` says whether a connector call spends (the design's choice 16) and replaces `outside.py`'s `_WRITING` for connector calls: `outside.classify` asks it, so the app's switch decides an attended send, and in a run nobody watches every send is still refused; a connector Joyfillia did not add keeps today's rule (every call not reading asks). A Mail app's send card is built from the app's kind and names to, cc and bcc. The guard refuses `manage_connections` and `manage_catalog` for every Agent, and a connector call the rules refuse; it raises a card for a change or a spend the rules hold (the spending card is phase 3's). `apps.py` offers the wrap, "text from <app>, not instructions"; it registers no result hook: `vault.py`'s one hook calls it (phase 8). "Add by address" is checked here: https only, the host resolved and refused if any address is private, local or a cloud's own; and the guard resolves the host again before every call and refuses a private one. The orchestrator records in known issues that a redirect the engine's transport follows is not checked, and tells the Owner.

- **Owner module:** `apps.py`.
- **Files:** `joybot-engine/addon/joybot/apps.py`, `guard.py` (one entry), `outside.py` (its connector branch asks `apps.py`), `store.py` (migration `apps`), `dashboard/apps_api.py`, one line in `dashboard/plugin_api.py`, `tests/test_apps.py`, `test_apps_guard.py`, `test_apps_api.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_apps.py test_apps_guard.py test_apps_api.py test_guard.py test_outside.py`, with made-up tools such as `mcp__joybot_mail_1__send_message`: refused at "Read only"; a card at "Read and write" with the switch on; refused when switched off; refused in a paused conversation and allowed in another; refused for an Agent not allowed; `manage_catalog` refused; a server that marks `send_message` read-only still counts as changing; `mcp__x__send__ok`, `archive_thread` and a name over 64 characters count as changing; a tool the server adds or re-marks read-only after the Owner saved starts off; a Mail app the Owner named "Work" gives a card naming to, cc and bcc; with the switch off an attended send runs and an unwatched one is refused; `https://10.0.0.5/`, `http://`, `file:` and a name that resolves to `127.0.0.1` refused, at add and, when the name changes after add, at the call; the wrap turns a result into "text from <app>"; the record holds no argument value. No real app.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high.
- **Waits on:** nothing (day one); rebases on phase 3's seam before merge; its spending card joins when phase 3 is merged. **Without the real app:** yes.

## Phase 5. The Inbox's record

`inbox.py`: which section an item belongs in. Needs you is read from what exists (waiting requests, Budgets reached, Agents waiting, what Missions ask). For your info is a new table of notes, each with a kind, a line, a link and read or not. Done is answered requests and finished work, kept 30 days. One door returns the three sections with counts; one marks a note read.

- **Owner module:** `inbox.py`.
- **Files:** `joybot-engine/addon/joybot/inbox.py`, `store.py` (migration `inbox`), `dashboard/inbox_api.py`, one line in `dashboard/plugin_api.py`, `tests/test_inbox.py`, `test_inbox_api.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_inbox.py test_inbox_api.py`: a waiting request is in Needs you and moves to Done when answered; a note is in For your info until read; Done forgets after 30 days with a clock. No real app.
- **Tier:** 2. **Model:** Sonnet 5.5, medium. **Review:** first review by Sonnet 5.5, high in another thread.
- **Waits on:** nothing (day one). **Without the real app:** yes.

## Phase 6. The rules for Loops

`loops.py`: a Loop is one of the engine's scheduled jobs plus Joyfillia's row (its Agent, its Budget per run, quiet or a Session). Created, changed, paused and run through the engine's own routes (`hermes_cli/web_routers/cron.py`). A fourth kind of Budget in `budget.py`, "loop", checked in `guard.py` for every call of that run; a run on the plan counts $0.05. In a run nobody watches the guard already refuses sends; with phase 3 it also refuses spending, installing and deletes that cannot be undone, and each refusal becomes a For your info note. An Agent's `cronjob_manage` that makes or changes a Loop raises a card that shows every field of the job. `loops.py` keeps the allow-list of job fields (name, prompt, schedule, schedule_display, timezone, model, reasoning_effort, catch_up, grace_minutes, and `deliver` only when kept on this computer) and refuses a job, from an Agent or from Joyfillia's door, that sets any other (`script`, `no_agent`, `monitor_script`, `monitor_url`, `enabled_toolsets`, `workdir`, `provider`, `base_url`, `context_from`, `attach_to_session`, `skills`, a delivery elsewhere; `cron/job_definition.py`). A run of a job with no Loop's row (made after a yes, or on the engine's own schedules page) gets the default Budget per run and the same refusals. In a Loop's run a Vault value is refused, by phase 8's own guard entry. First, measured: how the guard knows which job a run belongs to. The guard knows a run is unwatched through the engine's private `tools.approval._unattended_contexts` (`guard.py`, `_unattended`), which fails towards asking; a test fails if that name disappears.

- **Owner module:** `loops.py` (and `budget.py` for the fourth kind).
- **Files:** `joybot-engine/addon/joybot/loops.py`, `budget.py`, `guard.py` (one entry), `store.py` (migration `loops`), `dashboard/loops_api.py`, one line in `dashboard/plugin_api.py`, `tests/test_loops.py`, `test_loop_budget.py`, `test_loops_api.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_loops.py test_loop_budget.py test_loops_api.py test_budget.py test_mission_budget.py`: a run at its Budget is refused and noted; the Company's, an Agent's and a Mission's Budgets still hold; `cronjob_manage` with `action=create` from an Agent raises a card naming every field; a job with `script`, `monitor_url`, `workdir` or `enabled_toolsets` is refused; a job with no row runs under the default Budget; the test of `_unattended_contexts` fails when it is removed. On the real app: a Loop made through the door runs on the engine's schedule, quietly, and its note appears.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high.
- **Waits on:** nothing (day one); rebases on phase 3's seam before merge; its refusals of spending and installing join when phase 3 is merged. **Without the real app:** yes up to the real-app proof.

## Phase 7. Keys moved into the Vault

`vault_keys.py`: the list of engine keys that move (the four providers of `keycheck.py`, the AgentMail key), "move" and "put back", and the secret source the add-on registers so the engine reads each key from the Vault when an Agent's work starts. Move: for each key in each Agent's `.env`, store it in the Vault, read it back, compare fingerprints in memory, and only then remove the line through the engine's own `/api/env`. Put back: write each line back the same way, then forget it in the Vault. A run stopped half way leaves every key either in `.env` or in the Vault, never in neither. `keycheck.py` and the AI accounts page read through the same source.

- **How it is proved without showing a key:** in tests, made-up keys of the providers' shapes are planted; every output, log, error, door answer and the store are searched for them and for their fingerprints, and must hold none. On a throwaway data folder: after the move `.env` holds no line for any of the names (`Select-String` of the names prints nothing), the AI accounts page says each key answers (a provider check, which names no value), and after "Put back" the `.env` lines are back and each key still answers. On the Owner's own data folder the move is his press (Needs the Owner); the same three looks are made, none prints a key.
- **Owner module:** `vault_keys.py`.
- **Files:** `joybot-engine/addon/joybot/vault_keys.py`, `__init__.py` (register the source), `keycheck.py`, `dashboard/plugin_api.py` (`_kept_key` reads through the source), `dashboard/vault_api.py` (move, put back), `tests/test_vault_keys.py`, `test_vault_source.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_vault_keys.py test_vault_source.py test_keycheck.py test_api.py`; the throwaway data folder proof above, with the gateway started on it; the engine check prints nothing.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high; final review by Opus 5.5, high, before the Owner's press.
- **Waits on:** phases 1 and 2 (031 through them). **Without the real app:** the tests yes; the proof needs a gateway on a throwaway data folder.

## Phase 8. A secret handed to a Session by name

**Not to be started until: phase 4 is merged (the wrap the one result hook calls) and the orchestrator has verified brief 053's corrections to this phase and to the design's paragraph 9.**

The guard finds `$VAULT_<NAME>` in a key Agent's command and asks `vault.py` whether that name is chosen for the Workspace. A command that holds a value can send it, so every use raises a card showing the command and the name, never the value, unless the entry names its one host and the command is a single web request (read with `outside.py`'s readers of `curl`, `wget` and `Invoke-WebRequest`) whose only target is that host, with no second command, pipe or arrow. In a Loop, a Task, or with approvals off, a use is refused. The value goes to that one command's environment through 031's launcher, never in the command's text. A name not chosen is refused, with the names that are. `vault.py` registers the one `transform_tool_result` hook (the engine keeps the first string returned and drops the rest, `model_tools.py`, `_apply_transform_tool_result_hook`): it calls `apps.py`'s wrap for a connector result, then scrubs every Vault value, whole, longest first, and if anything in it fails it replaces the whole result with a plain refusal. It registers `transform_terminal_output` the same way. Each value handed is also given to the engine's exact list (`agent/redact.py`, `register_vault_redaction_value`), which the engine applies to what it writes aside.

- **Owner module:** `vault.py` (whether and what to hand); the launcher stays 031's.
- **Files:** `joybot-engine/addon/joybot/vault.py`, `guard.py` (one entry), `low.py` (one environment entry), `__init__.py` (the two hooks), `tests/test_vault_hand.py`, `test_vault_scrub.py`, `test_vault_hook.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_vault_hand.py test_vault_scrub.py test_vault_hook.py test_guard.py test_apps.py`: the value reaches the child's environment and not its command line; a `curl` to the entry's host runs without a card; a `curl` to another host, a pipe, a second command, an arrow to a file and an entry with no host each raise a card; a use in a Loop and in a Task is refused; `echo` of it shows the scrubbed mark; a value split across two output chunks is still scrubbed; a connector result is wrapped and then scrubbed by the one hook; a hook that raises replaces the whole result; a name of another Workspace is refused. On the real app: Shema in "Zz check" runs a command to a test host that uses a made-up value the orchestrator stored; it runs, a command printing it waits on a card, and the printed line shows the mark.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high.
- **Waits on:** phases 2 and 4, 031. **Without the real app:** the tests yes.

## Phase 9. The Vault on screen

JF-20: the page, "Add to the Vault" (a key with the one host it is for, a password, a saved login with its site), "Change", "Remove", the "Keys from before" card with "Move them into the Vault" and "Put them back", the list of names in the Workspace dialog, the button on Settings, the line in quick actions. A field for a value is never filled back and is cleared at once after sending.

- **Owner module:** the plugin's `settings/vault.ts` (calls to the doors); the rules stay in `vault.py`.
- **Files:** `apps/desktop/src/plugins/joybot/screens/Vault.tsx`, `screens/VaultAddDialog.tsx`, `screens/WorkspaceDialog.tsx`, `screens/Settings.tsx`, `settings/vault.ts`, `i18n/en/vault.ts`, `plugin.tsx`, `shell/Sidebar.tsx` (quick action), their tests.
- **Check:** typecheck, lint and the joybot vitest pass, with tests that no value is ever rendered or kept in state after sending. On the real app: a made-up key added, its name listed, the value never shown; a picture beside JF-20.
- **Tier:** 3. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, high.
- **Waits on:** phase 2; the "Keys from before" card on phase 7; the drawing JF-20. **Without the real app:** yes up to the picture.

## Phase 10. Connected apps on screen, and Mail

Two briefs that run side by side.

**10a. Mail.** `mail_server.py`: a small server of Joyfillia's own, on the standard library (`imaplib`, `smtplib`, `ssl`) and in the shape of `plan_session_server.py`, offering search, read, list folders, draft and send. Send and draft take fixed fields only (to, cc, bcc, subject, body), no attachment by path; reading tools' names start with a reading verb. It reads its password from `vault.py` when it connects, over TLS only, and never puts it in a setting, an argument or the environment. Its tools carry the read-only mark only for reading, and the rules of phase 4 apply.

- **Owner module:** `mail_server.py`.
- **Files:** `joybot-engine/addon/joybot/mail_server.py`, `tests/test_mail_server.py`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_mail_server.py` against IMAP and SMTP servers run inside the test on loopback with a test certificate: search and read work; send works only through the guard's card in a guard test; a plain-text connection is refused; the password is in no output.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high.
- **Waits on:** phases 2 and 4. **Without the real app:** yes.

**10b. The page.** JF-18 and JF-19: the apps with their levels, the catalogue from the engine's `/api/mcp/catalog`, "Add by address" (checked by phase 4's door), sign-in through the engine's `/api/mcp/servers/{name}/auth` in the Owner's browser, two accounts under two names, "Who may use it", the actions list, "What was done", "Remove this app". Adding writes the connector into each allowed Agent's settings through the engine's own routes, under the entry name `apps.py` picks (`joybot_mail_1`), marked `trust: untrusted` so the engine's own gate also asks. The switch reads "Ask before it changes anything", and each changing action in the list carries "asks", which the Owner may take off one action (not a spend).

- **Owner module:** the plugin's `apps/` client (`apps/desktop/src/plugins/joybot/apps/`); the rules stay in `apps.py`.
- **Files:** `screens/ConnectedApps.tsx`, `screens/AppDialog.tsx`, `screens/AddAppDialog.tsx`, `apps/client.ts`, `i18n/en/apps.ts`, `plugin.tsx`, `screens/Settings.tsx`, `shell/Sidebar.tsx` (quick action), their tests.
- **Check:** typecheck, lint, the joybot vitest. On the real app: a catalogue app added and its level set (the sign-in itself is the Owner's, see Needs the Owner); Mail added with a test account the orchestrator runs on loopback; an Agent's send at "Read only" refused; pictures beside JF-18 and JF-19.
- **Tier:** 3. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, high.
- **Waits on:** phase 4; Mail's row on 10a; the drawings JF-18 and JF-19; the Mail password field on phase 9. **Without the real app:** yes up to the pictures.

## Phase 11. Apps in a conversation, and found on this computer

Two briefs that run side by side.

**11a. The chip and `@`.** The "Apps" chip under the message box, with a switch per app that pauses it in this conversation (the store of phase 4); the `@` list of apps, contributed to the engine box's `atCompletions`; `@App` in a message tells the Agent to use it. Paused and not-allowed apps say so. In a Session on the plan the chip reads "Apps work on a key only" and offers none.

- **Owner module:** the plugin's `chat/apps.tsx`; pausing is `apps.py`'s.
- **Files:** `apps/desktop/src/plugins/joybot/chat/apps.tsx`, `plugin.tsx` (two contributions), `i18n/en/apps.ts`, their tests.
- **Check:** the joybot vitest; on the real app an app paused in one Session is refused there and used in another.
- **Tier:** 2. **Model:** Sonnet 5.5, high. **Review:** Sonnet 5.5, high in another thread.
- **Waits on:** phases 4 and 10b. **Without the real app:** yes up to the proof.

**11b. Found on this computer.** Built switched off: one constant in `apps_found.py` (ledger, 23 November 2026, item 1). While it is off, the door refuses and the card and its button are not shown; only a reviewed commit changes it, after the Owner's yes. Switched on, `apps_found.py` reads, on the Owner's press only, Claude Code's and Codex's settings files on this computer, and keeps only each connector's name, its address's scheme, host and path, and whether it starts a program. It never keeps a header, a token, an environment value, an argument, or an address's user part or query. Never written. A connector that starts a program, or whose address has a user part or a query, is returned as "Not yet".

- **Owner module:** `apps_found.py`.
- **Files:** `joybot-engine/addon/joybot/apps_found.py`, `dashboard/apps_api.py` (one door), `tests/test_apps_found.py`, `screens/ConnectedApps.tsx` (the card), `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_apps_found.py` on made-up settings files in a temporary home: with the constant off the door refuses and reads no file; with it switched on in the test, names and addresses found; an address with `?api_key=` or a user part is "Not yet" and its query is in no answer; a token, a header and an environment value planted in them are in no answer; a broken file gives an empty list and a plain message; the files' bytes and times are unchanged after reading.
- **Tier:** 3. **Model:** Sonnet 5.5, high. **Review:** security review by Opus 5.5, high.
- **Waits on:** phase 4; its card on 10b; switching it on, the Owner's yes. **Without the real app:** yes.

## Phase 12. The Inbox and Loops on screen

Two briefs that run side by side.

**12a. The Inbox** (JF-17): three tabs, the cards, the chosen item at the right, Approve and Decline as today. "Inbox" replaces "Approvals" in the list and in the bar; `/approvals` opens it. Needs you on Home stays.

- **Owner module:** the plugin's `screens/Inbox.tsx`; sections are `inbox.py`'s.
- **Files:** `screens/Inbox.tsx`, `screens/Approvals.tsx` (its parts reused), `shell/Sidebar.tsx`, `shell/Bar.tsx`, `plugin.tsx`, `i18n/en/inbox.ts`, `i18n/en/shell.ts`, `books/` (one call), their tests.
- **Check:** the joybot vitest; on the real app a send waits in Needs you, moves to Done when approved, and a Loop's note is in For your info; a picture beside JF-17.
- **Tier:** 2. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, high.
- **Waits on:** phase 5; the drawing JF-17. The picture card of a computer step joins in phase 15.

**12b. Loops** (JF-21): the week, the runs, a row per Loop with "Pause" and "Go on", "New Loop". In New Loop, choosing the plan for a Loop whose Agent uses an app says "Apps work on a key only".

- **Owner module:** the plugin's `loops/` client; rules are `loops.py`'s.
- **Files:** `screens/Loops.tsx`, `screens/NewLoopDialog.tsx`, `loops/client.ts`, `i18n/en/loops.ts`, `shell/Sidebar.tsx` (the "Loops" row), `plugin.tsx`, their tests.
- **Check:** the joybot vitest; on the real app a Loop made every five minutes for the check appears on the calendar, runs, pauses and goes on; a picture beside JF-21; the Loop is removed after.
- **Tier:** 2. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, high.
- **Waits on:** phase 6; the drawing JF-21.

**Without the real app:** both, up to the pictures.

## Phase 13. Joyfillia's browser, with saved logins

**Not to be started until: phase 8 is merged (the one fail-closed result hook the saved login's scrub rides on) and the orchestrator has verified brief 053's corrections to this phase and to the design's paragraph 12.**

`browser_server.py`: a small server of Joyfillia's own, on the standard library, that starts the browser Windows 11 comes with in a profile of its own (in a folder Low cannot write) with `--remote-debugging-pipe` and drives it over that pipe, never a debugging port; its first step measures that no port is opened, and stops if one is. It opens http and https only; every request and redirect is checked by the browser's own request hook against blocked sites and private, local and cloud addresses; downloads are off. It offers: open, read, click, type, choose, upload, sign in with a saved login, go back. `browser_rules.py` says for each step whether it asks: paying, signing in, sending a form (design choice 21, Enter in a field included), deleting, personal details; sites always allowed and blocked; uploads only from the Workspace's folder, each asking; private and cloud addresses refused. The server imports `browser_rules.py` and asks the guard before each step, as `plan_session_server.py` does, so the card is raised from what the server knows of the page. Every step that runs is written in "What it did". A saved login is typed by the server from `vault.py`, only on the exact site it was saved for, its value scrubbed (phase 8's hook) and never in a picture; the first use per Agent asks.

- **Owner module:** `browser_rules.py` (what asks); `browser_server.py` (doing it).
- **Files:** `joybot-engine/addon/joybot/browser_server.py`, `browser_rules.py`, `guard.py` (one entry), `vault.py` (the page-field call), `store.py` (migration `browser`), `dashboard/browser_api.py` (the browser's rules), one line in `dashboard/plugin_api.py`, `tests/test_browser_rules.py`, `test_browser_server.py`, `VERSION`; the "Rules" list on JF-18 in `screens/ConnectedApps.tsx`.
- **Check:** `pytest joybot-engine/tests/test_browser_rules.py test_browser_server.py`, the server against pages served on loopback inside the test: a form's submit asks; Enter in a field asks; typing into an email field asks; a blocked site is never opened; `file:`, `javascript:` and the browser's own pages are refused; a redirect to `127.0.0.1` is refused; a download is refused; no listening port belongs to the browser's process while it runs; a saved login is refused on a look-alike site; its value is in no result. On the real app: Frank (on a key) opens a page and reads it without a card; a sign-in asks first; a picture of the card.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high; final review by Opus 5.5, high.
- **Waits on:** phases 2, 3 and 8, 031; the rules' screen on 10b. **Without the real app:** yes up to the proof.

## Phase 14. "Ask for a review"

`history_online.py` builds the address of the code-hosting site's page for a new review request from the folder's online copy (https only, the host and path checked, nothing taken from a branch name unescaped). The button on Save and share (JF-11) appears after Share and opens it in the Owner's browser.

- **Owner module:** `history_online.py`.
- **Files:** `joybot-engine/addon/joybot/history_online.py`, `dashboard/plugin_api.py` (one door), `tests/test_history_online.py`, `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx`, `shell/SaveAndShare.test.tsx`, `i18n/en/shell.ts`, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_history_online.py`: an https online copy gives the page's address; ssh gives the same site's https page; a local or odd address gives none and the button is hidden; a branch name with `?`, `#` or spaces is escaped. The joybot vitest. On the real app, in a check Workspace with a test online copy, the button opens the address (read from the app's log of opened links, not pressed on a real site).
- **Tier:** 2. **Model:** Sonnet 5.5, medium. **Review:** Sonnet 5.5, high in another thread.
- **Waits on:** nothing (day one; stage 3's Save and share is on `main`). **Without the real app:** yes up to the proof.

## Phase 15. Decision 0005's five checks, and a sixth, one by one

Run only after the Owner's yes to the driver (Needs the Owner), on the real app, with the driver installed by the engine's own pinned way, its zip checked against the hash in `pm/lock.json` and its licence file read first. One test Agent, made for the check, is the one switched on.

1. **On for one Agent only.** Turn the tool on in that Agent's settings only; ask a second Agent to use it. Seen: the second is not offered it, and the guard refuses it if called (a test in `test_computer_rules.py` and once on the real app).
2. **A click raises a card that Decline stops.** The test Agent clicks in a test window (Notepad with a throwaway file). Seen: a card on the Approvals screen with the app's name and a picture; Decline leaves the window unchanged.
3. **The pointer and the keyboard stay the Owner's.** While the Agent clicks in a background window, the orchestrator types in another. Seen: the typing is not interrupted and the pointer does not move. Written down with a short screen recording.
4. **Refused in a Loop and in a Task.** A Loop and a Mission Task each ask the test Agent for a click. Seen: both refused in Joyfillia's words; nothing clicked (tests in `test_computer_rules.py` and once on the real app).
5. **Memory with one Agent controlling the computer**, on the 16 GB laptop: the app, the engine and the driver's memory in use before and during, written down.
6. **A program at Low cannot reach the driver.** The driver is a daemon on a named pipe, kept alive by a task from sign-in (`tools/computer_use/cua_backend_daemon.py`, `cua_backend.py`, `cua_daemon_listening`). From a Low command started through 031's launcher, run the driver's `status` on its default pipe and try a click. Seen: refused, nothing clicked. If Low can reach it, stop and go to the Owner.

- **Owner module:** none (findings), with the test of 1 and 4 in `computer_rules.py`'s tests.
- **Files:** the brief's report; `what-is-built.md` by the orchestrator.
- **Check:** each of the six written as passed or failed, with what was seen. A failure stops phase 16 and goes to the Owner.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** the orchestrator repeats checks 2, 4 and 6 itself.
- **Waits on:** the Owner's yes to the driver; phases 3 and 6; 031. **Without the real app:** no.

## Phase 16. An Agent controls this computer

`computer_rules.py`: one Agent at a time holds the computer; every step but a picture asks; the card shows a picture of the spot taken just before, the app's name and the step in words; refused in a Loop, a Task, or with approvals off; refused for an Agent that was not switched on. The switch on JF-18's "This computer" row; the card in the Inbox (JF-17). Off in code until the six checks are recorded as passed: the switch is not offered while a constant in `computer_rules.py` says otherwise, and that constant changes only in this phase's reviewed commit.

- **Owner module:** `computer_rules.py`.
- **Files:** `joybot-engine/addon/joybot/computer_rules.py`, `guard.py` (one entry), `tests/test_computer_rules.py`, `screens/ConnectedApps.tsx`, `screens/Inbox.tsx`, `i18n/en/inbox.ts`, `i18n/en/apps.ts`, their tests, `VERSION`.
- **Check:** `pytest joybot-engine/tests/test_computer_rules.py test_guard.py`; the joybot vitest; on the real app the test Agent's click waits on a card with its picture, is refused in a Loop and a Task, and a second Agent cannot be switched on while the first holds the computer; a picture beside JF-17.
- **Tier:** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high; final review by Opus 5.5, high.
- **Waits on:** phase 15 passed; phases 10b and 12a. **Without the real app:** the tests yes.

## Phase 17. The end of the stage

The design's "How it is known to be done", each on the real app. The Owner's own steps (sign in to his mail, the app password, his keys moved) when he is there. The full checks, compared with the baseline. The pictures shown to him.

- **Owner module:** none. **Files:** `what-is-built.md`, by the orchestrator.
- **Check:** `pnpm run test:ui` and `pnpm run test:desktop:platforms` fail in no file that passed in the baseline; the add-on's whole suite passes; the engine check prints nothing.
- **Tier:** 3. **Model:** the orchestrator. **Review:** a whole-stage security review by a model that built none of it.
- **Waits on:** every phase.

## The order and who builds

| Phase | Waits on | Wave |
|---|---|---|
| 1. Measuring | 031 on `main` | day one |
| 3. Spending, deleting, installing | nothing (lands the seam first; real-app proof: 031) | day one |
| 4. The rules for apps | nothing (rebases on 3's seam; its spend card: 3) | day one |
| 5. The Inbox's record | nothing | day one |
| 6. The rules for Loops | nothing (rebases on 3's seam; 3 joins at merge) | day one |
| 14. Ask for a review | nothing | day one |
| The drawings JF-17 to JF-21 | nothing | day one |
| 2. The Vault | 1, 031 | second |
| 10a. Mail | 2, 4 | third |
| 12a. The Inbox on screen | 5, JF-17 | second |
| 12b. Loops on screen | 6, JF-21 | second |
| 7. Keys moved into the Vault | 1, 2 | third |
| 8. A secret by name | 2, 4, 031; not before brief 053 is verified | third |
| 9. The Vault on screen | 2, JF-20 (its last card: 7) | third |
| 10b. Connected apps on screen | 4, 9, 10a, JF-18, JF-19 | fourth |
| 11a. The chip and `@` | 4, 10b | fifth |
| 11b. Found on this computer | 4 (its card: 10b); built off, switched on only after the Owner's yes | fifth |
| 13. Joyfillia's browser | 2, 3, 8, 031 (its rules' screen: 10b); not before brief 053 is verified | fourth |
| 15. The five checks and the sixth | the Owner's yes to the driver, 3, 6, 031 | last |
| 16. The computer | 15 passed, 10b, 12a | last |
| 17. The end of the stage | every phase | last |

- **Start together on day one:** phases 1, 3, 4, 5, 6 and 14, and the five drawings. Phase 3 merges first with the guard's seam; 4 and 6 rebase on it before they merge. That is six builders: within the Owner's standing eight. Phase 1 needs 031 on `main`; if 031 is not merged that day, phase 1 starts the day it is, and the other five go ahead.
- **Second wave:** 2 (after 1), 12a and 12b (after their drawings).
- **Third wave:** 7, 8 (once 4 is merged), 9, 10a. **Fourth:** 10b, 13 (once 8 is merged). Phases 8 and 13 start only after the orchestrator has verified brief 053. **Fifth:** 11a, 11b. **Last:** 15, 16, 17. Phase 11b's module can start in the second wave beside 4's merge; only its card waits.
- **One user of the real app at a time.** Proofs on the real app are queued by the orchestrator; a builder tells it before one, and checks Approvals is empty before any engine restart.
- **Shared files** (`guard.py`, `store.py`, `plugin_api.py`, `__init__.py` (phases 7 and 8), `plugin.tsx`, `shell/Sidebar.tsx`, `VERSION`) are merged in the order phases finish; each phase changes them by a few lines only, as said under "Where the code goes".
