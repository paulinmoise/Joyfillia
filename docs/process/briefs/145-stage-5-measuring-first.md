# 145: Measuring first (stage 5, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What the Vault and the secrets by name may be built on
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 1. Measuring first** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). The data folder is now shut to reads from Low (brief 031, on `main`): that was this phase's wait. You measure and write down; every number comes from a run on this computer, with the command beside it. The single gateway run of question 2 is on a throwaway data folder of your own, on a port of your own, never the real app's gateway; kill only what you started, by PID. Another thread runs the whole test suite meanwhile: your timings say how busy the computer was.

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

- The phase's "Check": every question of the phase answered in the file the plan names, each with its command and its output's last lines; what the answers change for phases 2, 7 and 8, said in the Report.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

No departure from the plan's owner module (none), files (trial scripts in `%TEMP%\jf145\`, removed after) or check. One addition: the evidence for four questions, each with its command and output, does not fit the Report's 30 lines, so it is written under "Findings" below; the Report is its summary. Every trial ran with `HERMES_HOME` set to a throwaway folder, made-up values only, compared by name or hash and never printed. Low probes ran through the add-on's own launcher (`python -I joybot-engine/addon/joybot/low.py <base python> -I probe.py ...`), with an unlabelled control file that Low did open.

## Findings

All runs 24 November 2026, on this computer, from this worktree, with the tools active. CPU load just after each run, while another thread ran the full suite: 20% to 40% (100% on the first, failed, try).

**Q1. Data protection, a no-read-up label, Credential Manager.** `python %TEMP%\jf145\q1q3.py .` (4 s):

```
  control, before any label: no explicit label (default: Medium, no write up)
  [low] open entry.bin: opened, 262 bytes
  label the file alone (shut, no walk): True; label now: Mandatory Label\Medium Mandatory Level:(OI)(CI)(NW,NR)
  [low] open entry.bin: refused (winerror None, PermissionError)
  Medium reads it: same value: yes
  Medium replaces it in place (truncate and write): label now: ...Medium Mandatory Level:(OI)(CI)(NW,NR)
  [low] open entry.bin: refused (winerror None, PermissionError)
  Medium replaces it by a new file and os.replace, folder without label: label now: no explicit label (default: Medium, no write up)
  [low] open entry.bin: opened, 262 bytes
  label a folder (shut, walk, inherited): True; folder label: ...Medium Mandatory Level:(OI)(CI)(NW,NR)
  a new file made in it: label: ...Medium Mandatory Level:(I)(NW,NR)
  replaced by a new file and os.replace: label: ...Medium Mandatory Level:(I)(NW,NR)
  [low] list folder shut: refused (winerror 5, PermissionError)
  [low] open entry.bin: refused (winerror None, PermissionError)
  [low] unprotect a copy of the blob: opened; same value: yes
  [low] CredReadW jf145-trial-probe: read; same value: yes
```

Answer: Low cannot open the labelled file; Medium reads and replaces it. The label survives a replace in place, and a replace by `os.replace` inside a folder whose label is inherited; it is **lost** when a file labelled alone is replaced by `os.replace` (Low reads it again). Low **can** unprotect a copy of the blob, and **can** read a Credential Manager entry. By the plan's rule the Vault stays on labelled files (Low cannot open them); Credential Manager is no fallback.

**Q2. A secret source registered by an add-on.** A trial plugin (`jf145src`, a mapped source reading one throwaway file named in `secrets.jf145src.file`) in each throwaway profile, enabled in `plugins.enabled` and `secrets.jf145src.enabled`.

Part one, the engine's own registry and plugin discovery, one child process per case: `python %TEMP%\jf145\q2_registry.py .` (16 s):

```
case present:   after plugin discovery: V1 (provenance: jf145src)
case missing:   after plugin discovery: unset (provenance: None)
case dotenv_old (Vault V1, .env still OLD): after plugin discovery: OLD (provenance: None)
case change_running: Vault changed to V2; a reload as a gateway turn does it: V1
                     after reset_secret_source_cache and a reload: V1
case removed_running: Vault changed to nothing; a reload: V1; after reset_secret_source_cache and a reload: unset
case routed: hydrate the other Agent's profile (agent2, its Vault holds V3): unset
case dotenv_old+override (override_existing: true): after plugin discovery: V1
case change_running+override: a reload: V1; after reset_secret_source_cache and a reload: V2
```

Part two, the single gateway run: `%TEMP%\jf145\q2_gateway.ps1 -Repo .` (49 s): a throwaway data folder with a second Agent's profile (`profiles/agent2`), `model.provider: custom` at a stand-in provider on 127.0.0.1:18646 with `key_env: OPENROUTER_API_KEY`, the source with `override_existing: true`, the gateway's API door on 127.0.0.1:18647, an environment with no key, token or password, and no `.env` line for the key. The stand-in provider logs which made-up key a call carried, by name.

```
run 1: the launch profile's Vault holds V1, agent2's holds V3
  a turn of the launch profile -> gateway answered: Trial answer.   the provider saw: V1
  a turn of agent2 (a second Agent, routed) -> answered.            the provider saw: V3
  the Vault changed to V2 while it runs; a turn of the launch profile -> answered.  the provider saw: V1
run 2: both Vaults hold nothing for the key
  a turn of the launch profile -> gateway answered: ⚠️ I couldn't connect to the AI model service ...  the provider saw: no call
  a turn of agent2 -> same                                                                             the provider saw: no call
  gateway.run: Model resolution failed ...: No API key for the custom endpoint in config.yaml (model.key_env): it reads OPENROUTER_API_KEY, which is not set for this profile, so the request was not sent.
```

Answer: yes. The source is in place when a profile starts, in the gateway and for a routed Agent's profile (each profile discovers the add-on in its own scope and reads its own source), and the value reaches the provider call. A value missing from the source leaves the key unset and nothing is sent: no fallback to the old value. The dashboard's routes run inside the gateway's process (the app runs one engine process, `gateway run`; `gateway/run_api.py:48` mounts `hermes_cli.web_server`), so "the dashboard's process" is the same process. Two limits: the engine fetches once per process per profile, so a Vault change is not seen until a restart or `reset_secret_source_cache` plus a reload in that process; and a `.env` line for the same name beats the source unless the source sets `override_existing` (and with a value already applied, a reset takes the new one only with `override_existing`).

**Q3. `mcp-tokens/` labelled no-read-up with inheritance.** Same run of `q1q3.py`:

```
  label mcp-tokens (shut, walk, inherited): True
  the engine writes trial_app.json (HermesTokenStorage.set_tokens): label: ...(I)(NW,NR)
  the engine replaces it (set_tokens again, temp file and replace): label: ...(I)(NW,NR)
  the engine reads it back: yes, the second value
  [low] list folder mcp-tokens: refused (winerror 5)   [low] open trial_app.json: refused
  Q3b. Only the data folder labelled, as 031 labels it; the engine makes mcp-tokens itself
  the engine made mcp-tokens: label: ...(I)(OI)(CI)(NW,NR); wrote and replaced trial_app.json: label: ...(I)(NW,NR)
  [low] list folder mcp-tokens: refused (winerror 5)   [low] open trial_app.json: refused
```

Answer: yes. The engine's own write (`atomic_json_write`: a temp file beside the target, then a replace) keeps the inherited label and Low cannot read it, including when only the data folder carries 031's label.

**Q4. Two entries of one app; one entry for two Agents.** `%TEMP%\jf145\q4.ps1 -Repo .` (28 s): a test app with its own sign-in on 127.0.0.1:18645; the engine's `hermes mcp login` / `mcp test` in two throwaway Agent folders, the browser played by a plain request that follows the app's redirect back to the engine's callback.

```
--- agent_a : hermes mcp login trial_work   ✓ Authenticated — 1 tool(s) available
--- agent_a : hermes mcp login trial_home   ✓ Authenticated — 1 tool(s) available
--- agent_b : hermes mcp test trial_work    ✗ Connection failed (1.9s): MCP OAuth for 'trial_work': non-interactive environment and no cached tokens found.
--- agent_b : hermes mcp login trial_work   ✓ Authenticated — 1 tool(s) available
  agent_a/trial_home.json: made-up-token-7   agent_a/trial_work.json: made-up-token-3   agent_b/trial_work.json: made-up-token-11
  the app's record: register client-1 / client-5 / client-9, one sign-in and one token each
```

Answer: two entries under two names keep two sign-in file sets (`mcp-tokens/<name>.json`, `.client.json`, `.meta.json`), two client registrations and two tokens. One entry given to a second Agent has no sign-in there and needs its own, because sign-in files are kept per Agent's folder (`tools/mcp_oauth.py:229-233`). So phase 10b signs in once per Agent ticked.

**Nothing left.** `icacls` of `%TEMP%\jf145-data`, `jf145-q2r`, `jf145-q2g`, `jf145-q4`: none exists. `cmdkey /list | Select-String jf145`: nothing. No process started by the trials is running, and nothing listens on ports 18645-18647. `%TEMP%\jf145\` (the scripts) is removed after this commit.

## Report

**Commits:** `21072d8cd48` (the findings, this file); this ID line is a second commit. No code; nothing for `main` but the findings. Engine check: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` printed nothing (exit 0).

**Answers.** Q1: Low cannot open a file labelled no-read-up; Low can unprotect a copied blob and can read a Credential Manager entry. Q2: yes, in the gateway (which also hosts the dashboard's routes) and for a routed Agent's profile; a missing value leaves the key unset and the request unsent. Q3: yes. Q4: two names keep two sign-ins; each Agent needs its own sign-in. Evidence under "Findings".

**What it changes for the phases after (the interface they build on):**
- **Phase 2, the Vault.** Stays on labelled files. The label is the only wall against Low: data protection only guards against other Windows users and copies taken off the computer. So `vault.py` keeps its files in a folder of their own whose label is inherited (as 031 already labels the data folder), never labels a file alone (an `os.replace` drops that label), checks after every write that Low is refused (as `low.reads_shut` does) and fails closed. No blob, copy or backup of a Vault file ever leaves that folder. Credential Manager is no fallback.
- **Phase 7, keys moved.** The source must set `override_existing` (class attribute `override_existing_default = True`), or a leftover `.env` line wins. The design's "at the start of each Agent's work" is not what the engine does: it fetches once per gateway process per profile. "Change" and "Put them back" need `reset_secret_source_cache(home)` plus a reload inside the gateway (a route of the add-on's; it runs in that process), or a gateway restart. Each Agent's profile needs the add-on and `secrets.<name>.enabled` in its own settings (`attach.py` already gives each one a copy). With a key missing, the engine refuses with its own words, which name `.env` and a command: Joyfillia's words must replace them. `keycheck`, which reads keys from `.env` (`dashboard/plugin_api.py:799-813`), must read the Vault.
- **Phase 8.** Unchanged: a value goes to a command's environment, never a blob. A Low program that gets a blob gets the value.
- **Phase 10b.** Sign in once per Agent ticked and per entry. The engine maps a name to a file with `_safe_filename`, so two typed names can share one file ("mail work" and "mail_work"); Joyfillia's own entry names (choice 24) avoid that.
- **`mcp-tokens/`** needs no label of its own inside a data folder shut by 031.

**The two questions.** Today's problem: the four unknowns of stage 5's base are measured. The next change: easier. Phases 2 and 7 now know which store, which label rule and which source settings to build, and that a change needs a reset or a restart. There is no shortcut and no debt.

**Surprising.** The worker set-up leaves `HERMES_HOME` pointing at a real data folder (it holds the tools store). A trial or test that forgets to set its own would write there. Every trial here set a throwaway one. The orchestrator may want the set-up file to point at a throwaway folder instead. No instruction was found in any file or output.

**Not run:** the fast loop (no code changed); "On the real app" (none in this phase).

## Verification

(The orchestrator writes this.)