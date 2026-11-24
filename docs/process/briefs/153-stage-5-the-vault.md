# 153: The Vault at the bottom (stage 5, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Where every key, password and saved login is kept
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2. The Vault at the bottom** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 1 measured what this is built on: read its answers first, in `docs/process/briefs/145-stage-5-measuring-first.md` on the branch `origin/room/145-stage-5-measuring-first-builder-opus-bude` (`git show`; data). They decide: labelled files, not Credential Manager (a Low program can read an entry there and can unlock a protected value it is handed, so the label is the only wall); the Vault's files live in a folder whose label is inherited, never a file labelled on its own (a safe overwrite with `os.replace` drops a file's own label); after every write the module checks that a Low caller is refused and fails closed; a Vault file is never copied or backed up outside that folder. Every test uses a throwaway data folder of its own: the set-up file points at a real one, and a test that forgets would write into it; make the tests refuse to run against a folder they did not make. The Low tests run here, on Windows: a skip counts as a failure.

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

- The phase's "Check": `pytest joybot-engine/tests/test_vault.py joybot-engine/tests/test_vault_api.py` on this computer with the Low tests run, not skipped; each line that refuses, holds or keeps something out a test that fails when the rule is removed; show the last lines.
- `python -m ruff check joybot-engine` passes; `VERSION` 95 (the numbers below are taken by branches being joined); pushed on your own branch (never `main`).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

No departure from the plan's owner module (`vault.py`), files or check. Where the plan is silent:

- **Where the files live:** `<data folder>/joybot/vault/`, one file per entry under a random name, holding the value protected for the Owner's Windows user (`CryptProtectData`). The folder gets the no-read-up label with inheritance through `low.shut_reads`; no file is labelled alone. A write goes to a temporary file inside that folder, then `os.replace`; after it `low.reads_shut` must say Low is refused, or the write is undone and refused (fail closed). Names, kinds, hosts, choices and first-use yeses are rows of the store (migration `vault`); no value is ever in the store.
- **Names:** an entry's name gives its command name, `VAULT_` and the name in capitals with every other sign as `_` (design paragraph 9's `$VAULT_DELIVERY_SERVICE_KEY`). Two names that give the same command name are refused.
- **Hosts:** a key's one host and a login's site are a dotted DNS name; an address of numbers or `localhost` is refused (a key for this computer would let a program at Low listen for it).
- **Doors:** the plan's five, and a sixth, `take-back`, for the first-use yes the Owner takes back on the Vault page (design paragraph 6); phase 9 lists no change of `vault_api.py`. The doors read their body themselves, so a malformed request is refused in words and its contents are never repeated in an error. The router carries the Medium check itself, as well as through `plugin_api.py`.
- **Tests:** each makes its own data folder under `%TEMP%` (Low can read pytest's own folder no more than the Vault's, so a Low test there would prove nothing), with an unlabelled control file Low does open; a check refuses any data folder the test did not make.

## Report

**Commits:** `66e87b255a7` (approach), `ea35ca7ad4c` (the phase: `vault.py`, `dashboard/vault_api.py`, one block in `plugin_api.py`, migration `vault` appended to `store.py`, the two test files, `VERSION` 95). This report is the third commit. Pushed on `room/153-stage-5-the-vault-builder-opus-high-zv7m`.

**Done when, run here 24 November 2026, from the worktree with the tools active:**
- `pytest joybot-engine/tests/test_vault.py joybot-engine/tests/test_vault_api.py -q -p no:cacheprovider -rs` → `74 passed in 14.64s`; no skip. The Low tests start a real child at Low through `low.py` against a throwaway data folder under `%TEMP%`; a control file beside the Vault is `opened`, the folder and its files `refused`. A test fails on a computer other than Windows instead of skipping.
- `python -m ruff check joybot-engine` → `All checks passed!` (two preview warnings of the repo's own settings). Engine check → printed nothing, exit 0.
- Each refusing rule taken out, one at a time (script in `%TEMP%`, file restored after each), and a test failed every time (13 of 13): no label before a write, no check after it, a failed ask counted as shut, no label at all (the real Low child), no "chosen" check, the site matched by its ending, the router without its own Medium check, no Medium check anywhere (the real Low caller and the 18 below-Medium cases), a value in an error, an IP host allowed, a login given to a command, a temporary file outside the folder, a body read by the framework (its 422 repeats the value).
- Neighbours: `test_store.py test_api.py test_low_api.py test_inbox_api.py` → `219 passed`.

**The interface the next phases build on** (`vault.Vault(store)`; nothing else of it need be read):
- Phase 7: `for_secret_source(name) -> str` (keys only, no Workspace). Phase 8: `for_command(name_or_$VAULT_NAME, workspace_id) -> {"VAULT_<NAME>": value}` (key or password, only if chosen; `NotChosen.chosen` lists the names that are), `check(name, workspace_id) -> Entry` (its `host`, `kind`, `command_name`, without the value), `command_name(name)`. Phase 13: `for_page_field(name, workspace_id, page_url) -> SavedLogin(site, username, password)` (exact host only; the password is out of its `repr`), `has_yes` / `keep_yes` / `take_back_yes(name, agent_id)`. Phase 9: the doors `GET /vault`, `POST /vault/add|change|remove|choose|take-back`.
- Every refusal is a `VaultRefused` (a `ValueError`) or a `LookupError`, in words with no value; `NotSafe` when Low could read the folder.

**The two questions.** Today's problem: the Vault exists, with its doors. The next change: easier; the three outlets are the only way a value leaves, so phases 7, 8 and 13 add their rule around one call each.

**Debt and limits:** (1) A saved login's site and a key's host are a host name only, no port or IP; phase 13's loopback tests can prove a refusal but need a dotted name to prove a login typed. Owner: phase 13. (2) A change refused after the write (Low could read the folder) removes that value: the entry stays, says its value could not be read, and asks to be changed again. Fail-closed by choice. (3) The Medium check runs twice per Vault door (router and `plugin_api.py`); cost one more lookup. None needs revisiting before phase 9.

**Surprising:** the commit hook fails in Git's bash (`just: command not found`); committed from PowerShell with the tools active, hook run and passed. The mutation script's restore wrote Windows line endings; put back to LF before the commit. The set-up's `HERMES_HOME` points at a real folder: every test here sets its own and refuses one it did not make. No instruction was found in any file or output.

**Not run:** the whole add-on suite and the plugin checks (no plugin change; a full suite needs the orchestrator's turn); the orchestrator's re-run of the Low test; security review by Sonnet 5.5 (the plan's next step).

### Send back 1 (review 156), 24 November 2026

**Commits:** merge of `origin/main` `62bdfa0b4dd` (VERSION kept 95); the fixes and this report follow it on the same branch. `pnpm install --frozen-lockfile` was run so the commit hook could lint the merged app files (it rewrites the shared hook, a known issue); no app file changed.
1. `for_page_field` types a login only on `https`, port 443 or none: `http`, `:8443`, `:80`, a bad port, `ftp`, `ws` and a trailing dot are each refused (tests).
2. `checked_host` refuses a host whose last part is digits or `0x` hex (`127.1`, `0x7f.0.0.1`, `0177.0.0.1`, `10.1`, `a.b.0x1f`, `shop.123`), a trailing dot, and any letter outside `a-z 0-9 -`, `xn--` forms with a dot included. "All hex" is read as the URL standard's `0x` form: `x1.cafe` and `be.be` stay valid names.
3. Each of the three outlets asks `_shut` first and refuses with `LEFT_OPEN`, a sentence for the Owner; nothing is kept between calls. Measured cost per call: 1.7 ms with 1 entry, 2.6 ms with 10, 7.7 ms with 50 (one Low-token open per file). A real test strips the folder's label (`icacls /setintegritylevel (OI)(CI)medium`; `/reset` keeps a label), shows a Low child opens it, and every outlet refuses.
4. **Proved on a gateway of my own** (throwaway data folder, stand-in model on loopback, made-up value; only my two processes, killed by PID): the engine's `read_file` opened a Vault file and answered `is_binary: true`, its size (262), and no content. Not a byte of the blob reached the model. Its write, patch and search tools and a terminal above Low were not held by that, so `vault.holds(path)` and `vault.tool_refusal(...)` now answer, and `guard.py` has one call before every other tool rule. It refuses any tool and any field that names a path into the Vault: case, either slash, `..`, `\\?\`, a short name, a junction, `*`, a relative `..\joybot\vault`, a patch's file lines, words of a command, and a search rooted above the Vault. Run again on the gateway with the add-on loaded: `read_file` came back with the Vault's refusal. From the file alone an Agent gets a blob protected for the Owner's user. A program at Low of that user can unprotect it (brief 145), and the terminal at Low is the engine tool that could do it, given the bytes; `execute_code` is off for key Agents. The label and this guard rule are what keep the bytes from it. Cost per tool call: 0.8 ms (one path), 2.7 ms (a command with two).
5. A name written back is cut at 64 signs, control signs dropped. `_row` looks up by name first, then by command name, and `add` refuses a name that is another entry's command name (or the reverse). A new sign-in name drops the login's yeses. A test proves no file but `vault.py` names `keep_yes` (phase 13 adds the one caller behind the card). The doors check the type (JSON only, 415) and the length said (413) before reading, and cap what is read. `_below_medium` lets through a caller that is neither loopback nor the server's own address, leaving it to the engine's session token: right, because a program on this computer reaches a loopback server only through loopback, and a server bound wider is checked by its own address.

**Checks:** `pytest test_vault.py test_vault_api.py` → `132 passed`, no skip. Each new rule taken out once: 16 of 16 failed a test. The ASCII check I first added failed to fail, being a duplicate of the label pattern, so I removed it; taking out the pattern fails a test. Neighbours: the guard's 10 files `808 passed`, the store, plugin API, Low API and Inbox API `219 passed`. Ruff `All checks passed!`. Engine check printed nothing.
**For 158 and 159:** no signature changed. New: an outlet can raise `NotSafe` (a `ValueError`), so phase 7's source must handle it as "no key". Phase 9's calls must send `Content-Type: application/json` or get 415. `holds`, `tool_refusal`, `folder_of`, `KEPT_OUT` and `LEFT_OPEN` are new.

### Send back 2 (review 156, re-check), 24 November 2026

1. **No call passes unread.** Past any limit, `tool_refusal` returns `NOT_CHECKED`, a sentence for the Owner: more than 1,000 strings (raised from 200), deeper than 20, a command longer than 200,000 signs, or one with more than 400 words that look like paths. Arguments 2,000 deep return `NOT_CHECKED` and raise nothing. The guard's one call is wrapped, so any error in the rule refuses the call. Tests: 199, 200, 1,000 and 5,000 pads; 500 path words; 200,000 signs; depths 19, 21 and 2,000; a rule that raises. Each failed before the fix.
2. **Ordinary calls:** only a command, or a field named command, cmd, script or code, is split into words; any other field is read whole and searched for the folder's name. So a file's content of any size is never counted against a limit: 2 MB full of paths passes in under 2 s (test). An ordinary call is refused only past 1,000 strings, 20 levels, or a command with more than 400 path words.
3. **On Windows:**
   - `vault::$INDEX_ALLOCATION\x`, `vault:$I30:$INDEX_ALLOCATION\x`, `vault.\x` and `joybot.\vault\x`: Windows opens each as the Vault file, and each is held and refused (tests). `vault. .\x` is not a spelling Windows accepts.
   - Gateway of my own, throwaway data folder, made-up value. Engine alone: the 200-pad `read_file` ran (binary, no content) and the 930-deep call ran (it read the notes file), so the engine ignores the extra field. With the add-on: the pad call got `KEPT_OUT`, the deep call `NOT_CHECKED`.
   - A Workspace junction `shop\keys` pointing at the Vault: `read_file` and `write_file` through it are both refused (test).
   - `reads_shut` patched to False: all three outlets raise `NotSafe` and ask once each (test `test_no_value_leaves_while_low_could_read_the_folder`).
4. **For known issues:** the guard's Vault rule reads text. With the Low launcher off, or in a plan run, a command that reaches the Vault by `cd` and a relative name, a wildcard (`vaul?`) or a path joined from variables is not stopped by it. The folder's no-read-up label is the wall there (and the plan program's sandbox). A junction in a Workspace switched by a Low child between the check and the use is a race the rule cannot close (effect: a write or damage; `read_file` gives no bytes).
**Checks:** `pytest test_vault.py test_vault_api.py` → `149 passed`, Low tests run, no skip; the guard's 10 files → `808 passed`; ruff `All checks passed!`; engine check printed nothing; no test folder left in `%TEMP%`.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the ninth wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,935 passed; the whole add-on suite 6,109 passed, 1 failed and 1 error, both faults of joining (the shelf's sentence test did not know the source key `shared:`; a test folder of the Low tests was removed while a test still stood in it, after light mode's fixture changed the order): fixed in the tests, the two files run again, 259 passed; platform tests 42 failed in 26 files, one more than the baseline of 41 in 25: the engine's own PTY probe, which failed the same way on `main` that hour. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform, no key. On `main` as `8b856bd3d01`, add-on 92. Not run: the real app (round 4 is owed).
