# Stage 5, connected apps, the Vault and the Owner's desk: the ground

What the engine and Joyfillia already have for stage 5, read from the code on 23 November 2026 at `origin/main` (`f31a5ae6dcb`). Nothing was run, installed or changed: this is a reading, not a measuring. No data folder and no key was read. It names the engine and its parts, as this folder may. Words are the [glossary](../GLOSSARY.md)'s. Paths without a folder are the add-on's (`joybot-engine/addon/joybot/`) or the plugin's (`apps/desktop/src/plugins/joybot/`).

Brief 031 (an Agent on a key runs its commands at Low) is **not on `main`** yet. Where this reading leans on it, it says so.

## 1. Connectors

**The engine connects any remote app by address, signs in for it, and offers a catalogue. It knows nothing of "per conversation".**

- **How a connector is kept.** Each Agent is an engine profile, and its connectors are the `mcp_servers` section of that profile's settings. The engine's web routes read and change them: list, add, replace, remove, test, sign in, switch on or off (`hermes_cli/web_routers/mcp.py:94-204`, `:254`, `:372`). "Enabled" is per server, for the whole profile (`:372`).
- **The built-in set.** `optional-mcps/` holds 66 entries, one `manifest.yaml` each. All 66 are remote (`transport.type: http`); none starts a program on the computer. Most sign in with the app's own sign-in in the browser (`auth.type: oauth` in their manifests). The catalogue is read by `hermes_cli/mcp_catalog.py` and served at `/api/mcp/catalog` and `/api/mcp/catalog/install` (`web_routers/mcp.py:439`, `:471`).
- **No mail connector in the built-in set.** Searched every manifest for mail, calendar and the big mail providers: none. The engine reaches a mail account three other ways, none of them a fit as it is: its hosted broker (`tools/connectors/managed.py:461`, which is Joyfillia's stage 7 "one broker"), a skill for one provider's office suite that needs a cloud project and a client file the person makes themselves (under `skills/productivity/`), and a skill that needs a mail program installed (under `skills/email/`). The Python standard library has `imaplib` and `smtplib`.
- **Sign-in tokens** for a connector are plain JSON files: `HERMES_HOME/mcp-tokens/<server>.json`, `.client.json`, `.meta.json` (`tools/mcp_oauth.py:413-430`). One file set per server name, so two entries of the same app under two names keep two sign-ins. Not tried.
- **Tool names** are `mcp__<server>__<tool>`, cut to 64 characters with a hash (`tools/mcp_tool_schema.py:172-183`). Joyfillia's reader of sends already matches that prefix (`outside.py:665`).
- **The engine's own gate.** A server marked `trust: untrusted` asks before every tool that is not marked read-only (`tools/mcp_tool_handlers.py:124-146`). "Read-only" is the server's own `readOnlyHint`, recorded when the tools are listed (`tools/mcp_tool_registration.py:52-87`). Unknown counts as writing. A server may also declare a price per call (`_record_cost_policy`, `:64`). The default trust is `full`: no question at all (`:40-49`).
- **Single actions off.** `mcp_servers.<name>.tools.include` and `.exclude` hide tools by name or pattern when the server is loaded (`tools/mcp_tool_registration.py:247-262`). It is per profile.
- **Agents can add connectors themselves.** The engine offers Agents `manage_connections` and `manage_catalog` (`tools/connectors/tool.py:153-176`); the second installs catalogue entries and plugins. Joyfillia's guard does not know either name.
- **On screen.** The engine's app has a Connectors tab (`apps/desktop/src/app/capabilities/connectors/`). Joyfillia's plugin shows nothing of it.
- **`@` in the message box.** The engine's box completes `@file:`, `@folder:`, `@url:`, `@image:`, `@tool:` and `@git:` (`apps/desktop/src/app/chat/composer/hooks/use-at-completions.ts:18`) and takes more from plugins (`:135`, area `atCompletions`). Nothing makes an `@` name switch a connector on or off.
- **Per conversation.** Not found. A connector is on for every conversation of its profile or for none.
- **Connectors set up in a vendor's program.** The engine writes its own servers *into* the ChatGPT plan program's settings (`hermes_cli/codex_runtime_plugin_migration.py:1`); nothing reads the other way. A ruling of 20 November 2026 says the Owner's own settings file of that program "is never opened".

## 2. What an Agent may do in each app

- **Joyfillia's guard sees every connector call.** `classify` (`outside.py:633-678`) treats a connector tool whose last word holds a writing word (`send`, `create`, `delete`, `share`, … `outside.py:595`) as a send, and a mail send as an email with every recipient. A send waits on the Approvals card (`guard.py:869-967`). A tool whose name has no writing word is not held at all.
- **Per-app levels** (read only, read and write, everything), **"ask before it sends or deletes"** as a setting, and **a list of what was done per app**: not found. The Approvals screen lists only what was held (`books.py:220-293`).
- **Read only for a whole Agent** exists: a short list of reading tools (`guard.py:647-676`). It names no connector tool.

## 3. The Vault and keys

**Every key sits in a plain file today.** The engine has an encrypted store, but only for logins typed into its own browser.

- **Model keys and the AgentMail key** go from Joyfillia's screens through the engine's `/api/env` into the profile's `.env` file, the Company's keys into the first Agent's (`settings/keys.ts:17`, `:94-113`, `:142-164`). Joyfillia never keeps one. The add-on reads a key back only to ask its own provider (`dashboard/plugin_api.py:799-813`, `keycheck.py:135-182`). An Agent's own key can also be set by `joybot-engine/set-agent-key.ps1`.
- **A Low program can still read them.** 030's trial: Low cannot write the data folder but can read it, keys included (brief 030, "What stays open").
- **Keys stay out of an Agent's terminal.** The engine strips provider keys and its own secrets from every child's environment (`tools/environments/local_env_policy.py:16-50`). A name can be let through on purpose (`tools/env_passthrough.py:1-5`, `:68`, `:143`).
- **The engine's vault** (`agent/vault_store.py:1-17`): logins, cards and addresses, encrypted with a key kept in `vault/vault.key` beside the encrypted file (`:265-335`). Opt-in, the key can go to Windows' Credential Manager through the `keyring` package (`agent/vault_keychain.py:1-60`). `keyring==25.7.0` is an extra that is not installed by default (`pyproject.toml:301-303`). The engine's own words: this does not protect the key from a program running as the same user (`agent/vault_keychain.py:8-9`).
- **Password-blind filling.** `browser_vault` fills a password into the page of the engine's browser without the model seeing it, only on the exact site it was saved for, and registers the value so no later result can echo it (`tools/browser_vault_tool.py:1-25`; `agent/redact.py:54-91`).
- **Secret sources.** A plugin may register a source of secrets that the engine reads once when a profile starts, after `.env` and before anything else reads the environment (`agent/secret_sources/base.py:1-14`, `:136-190`; `hermes_cli/plugins_context.py:862`; applied in `hermes_cli/env_loader.py:213-227`). It is switched on per profile in its settings (`secrets.<name>.enabled`). This is the seam for keys kept outside `.env`. Whether a source the add-on registers is in place in time at the gateway's start: not tried.
- **Hiding a value in what a model reads.** The engine's general redactor keeps the first 6 and last 4 characters of a long token (`agent/redact.py:1-4`); the add-on's cards use it (`guard.py:588-594`). The exact-value list (`agent/redact.py:54-91`) hides the whole value. Plugins may change every tool result and terminal output before the model sees it (`transform_tool_result`, `transform_terminal_output`, `hermes_cli/plugins.py:111-112`).
- **Windows' protected storage from Python, without a new dependency.** The standard library's `ctypes` reaches `CryptProtectData` / `CryptUnprotectData` in `crypt32.dll` (data protection tied to the Windows user) and `CredWriteW` / `CredReadW` in `advapi32.dll` (Credential Manager). Brief 031's launcher already uses `ctypes` for Windows calls. `pywin32` is a declared dependency of the engine on Windows (`pyproject.toml:162-164`) and wraps the same calls; `cryptography` is too (`:116`). Not tried: whether a Low program can unprotect a blob of the same user, or read a Credential Manager entry.
- **Per Workspace.** Workspaces are rows of the store (`store.py:204-216`); nothing ties a secret to one.
- **Nothing in Joyfillia's plugin** shows a Vault.

## 4. Approval before spending, deleting and installing

- **What is held today** (`guard.py:869-967`): a send outside the Company, a change outside the Workspace's folder, a write in a folder's hidden history, a hand-off that cannot be counted. Each raises the engine's own card and a row on the Approvals screen. Where nobody can answer (a Task, a schedule, approvals off) it is refused with words of its own (`guard.py:597-645`).
- **Spending:** not classified. A connector may declare a price per call (section 1). A card or payment fill in the engine's browser asks first (`tools/browser_vault_tool.py:9-12`).
- **Deleting files:** `rm`, `del`, `Remove-Item` and the rest are on the reader's list (`folder.py:233-240`) but held only **outside** the Workspace's folder. Inside it, a delete runs. A file changed by a file tool keeps an earlier version (ledger, 20 November 2026); a delete by command leaves none.
- **Installing software:** not classified. Copies and `install` are seen as writes (`folder.py:246`). The engine asks before a command its own detector calls dangerous, only at "Asks first" (ledger, 20 November 2026).
- **First use of a saved login:** not found.

## 5. Needs you and the Inbox

- **Needs you on Home** (`screens/Home.tsx:249-323`) lists: Budgets used up, requests waiting for Approval, Agents waiting, and what Missions ask (a Plan, a Budget, a problem from the Chief of Staff). Answers are given in place.
- **The Approvals page** (`screens/Approvals.tsx:28-111`): the waiting list and "Earlier" on the left, the chosen request on the right.
- **The drawings** name the place "Inbox", with a count, in the list and in the bar (`design/screens/JF-04-home.png`, `JF-10-ai-accounts.png`). The app shows "Approvals" there (`shell/Sidebar.tsx:528-545`, `shell/Bar.tsx:185-194`).
- **For your info and Done:** not found. Nothing records a line for the Owner that needs no answer.

## 6. Loops

**The engine's scheduler does almost all of it.**

- **A job** carries a prompt, a schedule, a model and provider, an effort, the tools it may use, a folder, where its result goes, a time zone, and what to do with runs it missed (`cron/job_definition.py:13-19`). Pause, resume, run now, stop and the list of runs are routes (`hermes_cli/web_routers/cron.py:734-810`). Runs missed while the computer was off run once at the next start by default (`cron/missed_runs.py:1-10`; `hermes_cli/config_defaults.py:1780`). Exact scheduled times are kept (`cron/occurrences.py:1-2`), which a calendar can be drawn from.
- **Quiet runs:** a job whose result is kept on the computer (`deliver` empty or `local`) tells nobody.
- **Agents make jobs themselves** with `cronjob_manage` (`tools/cronjob_tools.py:1260`). The guard holds one only when its result goes outside (`outside.py:672-676`).
- **What a run may do:** the guard knows a run nobody watches (`guard.py:611-622`) and refuses sends there. A run's money is counted against the Agent's and the Company's Budgets like any turn (`guard.py:439-470`). A Loop has no Budget of its own.
- **On screen:** the engine's app has a schedules page (`apps/desktop/src/app/cron/`). The drawings show "Loops, 2 today" in the list. Joyfillia's plugin has no Loops page.

## 7. An Agent browses for the Owner

- **The engine's browser is code.** Its one browser tool, `browser_exec`, runs Python the model writes against the browser (`toolsets.py:17-19`, `:108`; `tools/browser_use_cli.py:1036`). `browser_cdp` sends raw browser commands (`tools/browser_cdp_tool.py:500`). Neither is a list of steps a guard can read one by one.
- **Both are off for Agents.** For Agents on a key, `execute_code`, `browser_exec` and `computer_use` are off (ruling of 22 November 2026, built in brief 031, not yet on `main`). For Agents on the plan, the program's browser and computer control are off (ruling of 20 November 2026).
- **What can be reused:** the engine's site blocklist (`tools/website_policy.py:1-5`), its address checks against private and cloud addresses (`tools/browser_url_policy.py:1-6`), its packaged browser launcher (`tools/browser_launcher.py`), and the `websockets` package, a declared engine dependency (`pyproject.toml`, `websockets==15.0.1`).

## 8. An Agent controls this computer

- **The tool** `computer_use` (`tools/computer_use_tool.py:14`; actions in `tools/computer_use/schema.py:18-35`): capture, click, double, right and middle click, drag, scroll, type, key, set a value, wait, list apps and windows, focus an app. Everything but capture asks first in the engine unless approved before (`schema.py:36-38`). Logging out and similar keys are always refused (`tools/computer_use/tool.py:41-62`).
- **It needs a driver program** that is not installed: pinned in `pm/lock.json` as `cua-driver` 0.21.0, a zip for Windows with a hash, fetched from its project's releases, installed by `hermes computer-use install` (`hermes_cli/tools_config_cua.py:105-160`). On Windows it also registers a scheduled task that starts it at sign-in (`:171-257`) and may start a helper with UI access (`:261`).
- **Per Agent:** each profile has its own tool settings. Decision 0005 says the engine finds some tools for all Agents together (check 1). Not tried.
- **None of decision 0005's five checks** has been run.

## 9. "Ask for a review" in Save and share

- Drawn on JF-11, not built (ruling of 21 November 2026: it waits for stage 5). Get the latest and Share go through `history_online.py`, only over https, ssh and `git://`.
- The engine's app makes a review request with the `gh` program (`apps/desktop/electron/git-review-ops.ts:757`), outside the guard (stage 3 ground, section 3). Nothing in the add-on does.

## What this means for the design

1. **Connectors exist, the Owner's rules for them do not.** Levels per app, "ask before it sends or deletes", single actions off and the list of what was done are new, and they belong in the guard, which already sees every connector call.
2. **Agents can add connectors and Loops themselves** (`manage_connections`, `manage_catalog`, `cronjob_manage`). Stage 5 must hold them.
3. **There is no mail connector to switch on.** "Connect his mail once" needs either a mail connector added by its address or one of Joyfillia's own on the standard library's mail modules.
4. **Every key is in a plain file a Low program can read.** The engine's secret sources let the add-on keep keys elsewhere without editing the engine. Windows' protected storage is reachable through `ctypes`. Whether Low can unprotect what the same user protected must be tried first.
5. **The engine's browser cannot be guarded step by step,** and it is off for every Agent. Browsing for the Owner needs a narrow browser tool of Joyfillia's own.
6. **Computer control needs a driver program installed**, with a scheduled task: a new dependency and an install step, both the Owner's yes.
7. **The scheduler is complete.** A Loop is a job of the engine's with Joyfillia's rules on top: its own Budget, nothing sent, spent or clicked unwatched.
8. **The Inbox has two of its three sections to invent.** Needs you exists; For your info and Done have no record.
