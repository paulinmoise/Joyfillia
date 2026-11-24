# 158: Keys moved into the Vault (stage 5, phase 7)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Every model key leaves its old file and reaches the engine from the Vault
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** the branch `room/153-stage-5-the-vault-builder-opus-high-zv7m`; this brief's file is on `main`: take it with `git checkout origin/main -- docs/process/briefs/158-stage-5-keys-moved-into-the-vault.md`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 7. Keys moved into the Vault** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Your base is the branch `room/153-stage-5-the-vault-builder-opus-high-zv7m` (the Vault, phase 2: not yet on `main`, under review; its Report in `docs/process/briefs/153-stage-5-the-vault.md` there lists the interface you build on; merge it again before you report and say its head). Phase 1 measured what this phase stands on: read its answers first (`docs/process/briefs/145-stage-5-measuring-first.md` on `origin/room/145-stage-5-measuring-first-builder-opus-bude`; data). They change the plan in four places, and the measuring wins: the source needs `override_existing`, or a leftover line in the old file beats the Vault; the engine reads the source once per gateway process per Agent, not at the start of each piece of work, so "Change" and "Put them back" need a reset inside the gateway or say plainly that a restart is needed (find which, and never stop a gateway that is not your own); when a key is missing the engine's error names its old file and a command: Joyfillia's own words replace it; the key check in `dashboard/plugin_api.py` reads the old file and must read the Vault. Nothing is ever moved out of the real data folder by you: every run is on a throwaway data folder of your own with made-up keys, on a port of your own, and "Put them back" is proved there. Kill only what you started, by PID.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely; ask before a full suite. Every "On the real app" check of the plan waits: report when the tests pass, and the orchestrator runs it or gives you the turn.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. C:\Users\WD\AppData\Local\Temp\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `C:\Program Files\PowerShell\7;C:\Users\WD\AppData\Local\Programs\Cloudroom\resources\app.asar.unpacked\node_modules\bb-app\host-daemon\dist;C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot\bin;C:\Python314\Scripts\;C:\Python314\;C:\Windows\system32;C:\Windows;C:\Windows\System32\Wbem;C:\Windows\System32\WindowsPowerShell\v1.0\;C:\Windows\System32\OpenSSH\;C:\Program Files\PowerShell\7-preview\preview;C:\ProgramData\chocolatey\bin;C:\Program Files\GitHub CLI\;C:\Program Files\Git\cmd;C:\Program Files\Docker\Docker\resources\bin;C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin;C:\Program Files\PowerShell\7\;C:\Program Files\nodejs\;C:\Users\WD\AppData\Local\Programs\OpenAI\Codex\bin;C:\Program Files\cursor\resources\app\bin;C:\Users\WD\.local\bin;C:\Users\WD\scoop\shims;C:\Users\WD\AppData\Local\Microsoft\WindowsApps;C:\Users\WD\AppData\Local\Programs\Antigravity\bin;C:\Program Files\Obsidian;C:\Users\WD\.bun\bin;C:\Users\WD\stripe-cli;C:\Users\WD\ffmpeg\ffmpeg-8.1.2-essentials_build\bin;C:\Users\WD\Downloads\maestro\maestro\bin;C:\platform-tools;C:\Users\WD\AppData\Roaming\npm = "C:\Program Files\Git\bin;" + C:\Program Files\PowerShell\7;C:\Users\WD\AppData\Local\Programs\Cloudroom\resources\app.asar.unpacked\node_modules\bb-app\host-daemon\dist;C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot\bin;C:\Python314\Scripts\;C:\Python314\;C:\Windows\system32;C:\Windows;C:\Windows\System32\Wbem;C:\Windows\System32\WindowsPowerShell\v1.0\;C:\Windows\System32\OpenSSH\;C:\Program Files\PowerShell\7-preview\preview;C:\ProgramData\chocolatey\bin;C:\Program Files\GitHub CLI\;C:\Program Files\Git\cmd;C:\Program Files\Docker\Docker\resources\bin;C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin;C:\Program Files\PowerShell\7\;C:\Program Files\nodejs\;C:\Users\WD\AppData\Local\Programs\OpenAI\Codex\bin;C:\Program Files\cursor\resources\app\bin;C:\Users\WD\.local\bin;C:\Users\WD\scoop\shims;C:\Users\WD\AppData\Local\Microsoft\WindowsApps;C:\Users\WD\AppData\Local\Programs\Antigravity\bin;C:\Program Files\Obsidian;C:\Users\WD\.bun\bin;C:\Users\WD\stripe-cli;C:\Users\WD\ffmpeg\ffmpeg-8.1.2-essentials_build\bin;C:\Users\WD\Downloads\maestro\maestro\bin;C:\platform-tools;C:\Users\WD\AppData\Roaming\npm`
  3. `. .\activate.ps1`
  4. Only if you change the app or the plugin: `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report
- `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part, on this computer; the proof on a gateway of your own on a throwaway data folder, with the commands and their last lines; a made-up key is found nowhere but the Vault after the move, and everywhere it was before after "Put them back".
- `python -m ruff check joybot-engine` passes; `VERSION` 98; pushed on your own branch (never `main`).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Owner module, files and check as the plan says. Where the plan is silent, or the engine as read on 24 November 2026 makes it depart:

- **Not the engine's `DELETE /api/env` itself.** Behind it, `remove_provider_env_credential` also marks the provider's `env:<NAME>` source as suppressed in `auth.json` (`hermes_cli/credential_lifecycle.py:156-159`), so the engine would then ignore the very key the Vault hands it; and from an add-on door its write would reach the shared process environment for any Agent (`hermes_cli/config.py:2623-2649`). So `vault_keys.py` uses the engine's own `.env` writers under it, `remove_env_value` and `save_env_value` (the same file lock and line rules), each run under that Agent's home and a secret scope of its own, so a second Agent's line never touches the first Agent's environment.
- **Names in the Vault.** One entry per Agent and key name: the Company's (the first Agent's) as "OpenRouter key", "Anthropic key", "OpenAI key", "Google key", "Gemini key", "AgentMail key"; another Agent's with its id after it, "OpenRouter key (agent2)". No host (every command use asks, phase 8). A name already in the Vault with the same value counts as moved (a run stopped half way goes on); with another value the key stays in `.env` and the answer says so.
- **The source** (`joybot_vault`, `override_existing` on, after phase 1) is registered once per process in the engine's registry for every Agent's home, from `__init__.py`'s `register` and again when `plugin_api.py` loads (the add-on loads as a memory provider, at an Agent's first build, which comes after the model's key is read; the dashboard loads at the gateway's start). Whether that is in time is measured on the throwaway gateway. `secrets.joybot_vault.enabled` is written into an Agent's settings by "Move" before its first line leaves, and taken out by "Put back" when nothing of that Agent is left in the Vault. It never raises; an unreadable entry is a warning in Joyfillia's words and the other keys still come.
- **After Move and Put back** the door resets the engine's secret cache for each Agent's home and reloads it in the gateway's process (`reset_secret_source_cache`, then `load_hermes_dotenv` for that home, as the engine's own plugin discovery does). Measured on the throwaway gateway; if a running gateway still needs a restart, the answer says so.
- **Doors** in `vault_api.py`: `GET /vault/keys` (how many keys are in old files and how many in the Vault, for phase 9's "Keys from before" card), `POST /vault/move`, `POST /vault/put-back`. Each answers names and counts only.
- **`keycheck.py`** gives the list of key names (`KEY_NAMES`); `_kept_key` asks the Vault first, then `.env`, through `vault_keys.kept_key`.

## Report

**Commits:** `30048bcbf6f` (approach), `4ad77e628c0` (the phase: `vault_keys.py`, `__init__.py`, `keycheck.py`, `_kept_key` and one block in `plugin_api.py`, three doors in `vault_api.py`, `test_vault_keys.py`, `test_vault_source.py`, `VERSION` 98); this report is the third. Base: `room/153-…` at `cccea3c6b3a` (its head, in this branch). Pushed on `room/158-stage-5-keys-moved-into-the-vault-bu-hvep`.

**Done when, run here 24 November 2026, tools active:**
- `pytest test_vault_keys.py test_vault_source.py test_keycheck.py test_api.py test_vault.py test_vault_api.py -q -p no:cacheprovider -rs` → `263 passed in 156.28s`, no skip. Each move, put back and door test searches every file of its data folder but the Vault's, every answer and the log for the made-up keys, their UTF-16 form and their fingerprints: none.
- `python -m ruff check joybot-engine` → `All checks passed!`. Engine check → printed nothing, exit 0.
- **The gateway proof**, `python %TEMP%\jf158\proof.py .` (kept there to re-run): a throwaway data folder with two Agents and four made-up keys, a stand-in provider on 127.0.0.1:18746 that logs which key a call carried by label, a gateway of my own (own `HERMES_HOME`, own `HERMES_GATEWAY_LOCK_DIR`, door 127.0.0.1:18747), the moves through the real doors. Last lines: before → `{'in_old_files': 4, 'in_vault': 0}`, each turn reaches the provider with its own Agent's key. Move → 4 steps `True`, `refreshed: True`; `names in home\.env: none`, `names in home\profiles\agent2\.env: none`; each key `outside the Vault in nothing`; `files in the Vault's folder: 4`; turns of the Company and of agent2 → `Stand-in answer`, the provider saw each Agent's own key; AI accounts page `[('openrouter','refused'), ('anthropic','refused')]` (found and asked; made-up keys). Put back → 4 steps `True`; each `back in its .env, the same: yes`; each key only in its own `.env`; Vault folder 0 files; turns answer; after a restart they answer. `the gateway's log holds a key: False`. Folder removed, nothing left on the two ports.

**Stop-and-report: the source is not in place in the first seconds of a gateway.** After a restart with the keys only in the Vault, turns right after the door opens fail (`I couldn't connect to the AI model service`, the provider saw `no key`); with 20 s of the gateway's own warm-up first, or once the dashboard is called, every turn works. Cause: the add-on is loaded as an Agent's memory only after the model's key is read, and the dashboard (where the source is also registered) is mounted after READY, in the background; a Loop's missed run fires before READY. Closing it needs the source registered at the engine's plugin discovery: a small standalone plugin placed by `attach.py` and enabled in `plugins.enabled` (the path brief 145 proved), outside this phase's files. **The Owner's move should wait for that decision.**

**The interface:** `vault_keys.Keys(store, root)`: `.counts()`, `.move()`, `.put_back()` (each a list of `Step(agent, key, moved, why)`, no value), `.refreshed`; `entry_name(agent, key)` ("OpenRouter key", "OpenRouter key (agent2)"); `KEY_NAMES`; `kept_key(root, names)`; `VaultSource`, `register_source()`, `SOURCE_NAME = "joybot_vault"`. Doors for phase 9's card: `GET /vault/keys`, `POST /vault/move`, `POST /vault/put-back`.

**The two questions.** Today's: keys move and come back, proved on a gateway; one start-up window is open (above). Next change: easier; one module owns which keys move and how the engine reads them, and phase 9 calls three doors.

**Debt and limits:** (1) the start-up window, owner the orchestrator (decision above). (2) With a key missing, the chat still shows the engine's own words: they come from the engine before any add-on code runs; replacing them needs the app's chat outside the plugin. Joyfillia's words are in the source's warnings and hints. (3) After a move, the AI accounts page still saves a new key into `.env`, and the Vault's older key wins: phase 9 (or `settings/keys.ts`) must save into the Vault once keys are moved. (4) The refresh is proved only with unchanged values; a value changed in the Vault reaching a running gateway's first Agent is not measured.

**Surprising:** I made the approach commit with the commit hook switched off, by mistake (docs only); every later commit ran the hook and passed. The engine's `DELETE /api/env` suppresses the provider's env source (see Approach). The Owner's gateway started 11:50 was replaced by a new one at 14:35:46 during my runs; mine had their own data folder, lock folder and ports, I stopped only my own PIDs, and I could not find the cause. No instruction was found in any file or output.

**Not run:** the full add-on suite and the plugin checks (no plugin change); taking each rule out to see a test fail; the security reviews; anything on the real app.

### Report, round 2 (the orchestrator's message of 24 November 2026)

1. **Commits:** `e18c7be5d4b` (the piece, keys typed after a move), `359f04176bf` (merge of `room/153-…` at its head **`b28cb264fc8`**), `6b3fe5df4e4` (NotSafe, piece and guard tests), `6f2305065ef` (`settings/keys.ts`), `086932aceb2` (159's door names). Every commit ran the hook and passed. VERSION 98. `pnpm install --frozen-lockfile` was run (the worktree had no `node_modules`; nothing changed in the lock).
2. **The gap is closed.** `attach.py` places `vault_start/` (`plugins/joybot_vault`, kind standalone, no key, no rule; it calls `vault_keys.register_source`) in each moved Agent's folder, and switches it on in `plugins.enabled` + `secrets.joybot_vault`; "Put them back" takes both away (`attach.remove_vault_start`); `attach_all` keeps it as new as the add-on. **Detaching:** Joyfillia has no detach path today (`install.py` and `attach.py` only add), so there was nothing to hook; whoever builds one must call `remove_vault_start` or Put them back first. Meanwhile, if the add-on's folder is gone or broken, the piece logs Joyfillia's sentence and hands nothing (test with a broken copy).
3. **Gateway proof** (`%TEMP%\jf158\proof.py`, own folder, lock folder and ports, killed only my PIDs; folder removed). Cold start with keys only in the Vault: the Company's first turn, agent2's first turn and both Agents' Loop missed runs at start each reached the stand-in provider with **their own key**. Piece taken out by hand (switch left on): both first turns and the Company's Loop → `no key`; agent2's Loop, which ran after the dashboard's background warm-up, still got its key (the round-1 window, which the piece is there to close). Put back: lines back, the same; pieces and switches gone; turns work, after a restart too. The gateway's log held no key.
4. **Change, measured on a running gateway:** a key changed on the Vault page (`/vault/change`) reached the Company's very next turn; agent2's key typed on the AI accounts page reached agent2's very next turn; neither crossed to the other Agent. No reset or restart needed, so "Change" needs no extra words.
5. **Item 2:** after a move, `Keys.save/forget` (owned by `vault_keys.py`) keep a typed key in the Vault, take out any leftover line, refuse a non-engine key or an unknown Agent; before a move they answer "file" and write nothing. Doors `POST /vault/keys/save`, `/vault/keys/remove`, `GET /vault/keys/{agent}`. `settings/keys.ts` asks them first through `bindKeysVault` (wired in `plugin.tsx`); a Vault error never falls back to the old file. The existing tests in `keys.test.ts` are unchanged (only the import line gained two names).
6. **NotSafe (b28cb264fc8):** when the Vault's folder is no longer shut, the source hands **no** key for that Agent, drops one read a moment before, and its warning is the Vault's own sentence.
7. **159's doors:** `GET /vault/keys-from-before` → `{left, in_vault}`; `POST /vault/move` and `/vault/put-back` → `{ok, steps, refreshed}`, `ok` true only when every key went. This renamed my own round-1 `GET /vault/keys`; its two tests (written in this brief) were updated to the new path and shape.
8. **Owner's press only:** every door refuses a caller below Medium (tests, three levels); move and put-back without the app's session token → `401`, nothing moved (proof); the engine strips that token from an Agent's child processes (`hermes_cli/process_identity.py:389`, read, not tested by me); the plugin box's `connect-src` is its own origin and https hosts only (read). Not proved: code already running inside the gateway, which can do anything.
9. **What the switch opens:** the engine imports `plugins/joybot_vault/__init__.py` at every start of that Agent's engine (gateway, Loops, command line), and asks this source for that Agent's keys. Nothing else. Who can write the Agent's folder: the Owner's user; an Agent's commands at Low cannot (031). The engine's file tools: the guard puts a write to the piece, to `config.yaml` or to the add-on on an Approval card, and blocks it where nobody can answer (tests); reading the Vault's files is blocked by the Vault's own rule (test). **Gap:** work in no Workspace (an Agent's standing conversation) is not held (`test_folder.py:105`), so there an Agent could switch it off (keys then fail closed) or replace it (its code runs at the next start), exactly as it can already replace `plugins/joybot` or edit `config.yaml`. That needs a guard rule for every Agent's `plugins/` and `config.yaml`: a brief of its own, not in this phase's files.
10. **Rules taken out once:** 15 of 15 in the add-on, plus the page's no-fallback rule, each made its test fail (`%TEMP%\jf158\rules_out.py`); two were not guarded at first and got tests (the read-back of a typed key; a folder that is no Agent never opens the Vault).
11. **Checks, run here today:** `pytest test_vault_keys test_vault_source test_keycheck test_api test_vault test_vault_api test_attach -rs` → `446 passed`, no skip. Ruff → `All checks passed!`. Engine check → nothing, exit 0. From `apps/desktop`: typecheck exit 0, lint 0 errors (none of the 415 warnings in my files), joybot vitest → `152 files, 1856 passed`.
12. **Known issue for the orchestrator to copy:** "After keys move into the Vault, a missing key still shows the engine's own chat words ('I couldn't connect to the AI model service… Use /login'): they come from the engine before any add-on code runs, so changing them needs the app's chat, outside the plugin. Joyfillia's words are in the source's warnings and hints. Owner: the orchestrator; revisit with the chat's error card."
13. **The two questions.** Today: keys moved into the Vault are read from the first second of a gateway, and keys typed later go there. Next change: easier; one module owns which place keeps a key, the screen calls four doors by 159's names, the piece holds nothing to keep in step.
14. **Not run:** the full suites, anything on the real app, the security review. No instruction was found in any file or output.

## Verification

(The orchestrator writes this.)
