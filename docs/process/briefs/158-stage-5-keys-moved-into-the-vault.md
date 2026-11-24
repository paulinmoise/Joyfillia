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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)