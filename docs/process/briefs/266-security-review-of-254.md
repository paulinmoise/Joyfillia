# 266: security review of brief 254 (the door key, kept in the Vault's folder)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/254-the-door-key-kept-in-the-vault-the-b-kdh6` (head `b5cf98c83d3`)

## Goal

Brief 254 (`docs/process/briefs/254-the-door-key-kept-in-the-vault-the-build.md`, with its Report) built the plan of brief 250 with the changes of review 253 (both on `main`, in `docs/process/briefs/`): an app started above Medium proves itself to the add-on's door with a key the engine makes, keeps in the Vault's folder and ties to its own port and process; the app reads it through a helper. Find how a program at Low gets the key, gets past the door without it, or makes the app send it somewhere else; and what the change breaks.

## Do

1. Read `git diff main...HEAD`: `door.py`, `vault.py`, `system.py`, `dashboard/plugin_api.py`, `apps/desktop/electron/door-key.ts`, `local-gateway.ts`, `main.ts`, the tests.
2. **Each of review 253's changes (1 to 9): made as asked?** Take the line that makes each out in a scratch copy: does a test fail? Name every one that fails no test.
3. **The key's road.** Where is it in memory, on disk, on the wire, in a log, in an error, in a crash file? Every place the app sends the header: can a redirect, a second origin on the same port, a `Host` of the attacker's, a proxy setting, the renderer's own `fetch` with a header of that name, a plugin's page, or a webview make it go elsewhere or read it back? Is it compared in constant time? Can a caller learn it by asking many times (a rate limit, the id)?
4. **The tie to the engine.** The port and process check: a process that dies and whose number is reused; a second listener on the same port (IPv6 loopback, a wildcard address, address reuse); a stale door file from an engine that crashed; two engines; the helper asked for a port it was not started for. Fail closed everywhere?
5. **The helper.** `python -I`, its folder, its environment (the builder found Node passes 11 of Windows's own variables: which, and can a program at Low set any of them for the app? `PATH`, `PATHEXT`, `TEMP`, `PYTHON*`); what a planted file beside it or in its folder does; what it prints on every error.
6. **`system.py`.** The builder put the helper's three Windows calls there (outside its brief's named scope, because brief 168's seam test fails a system call in any other new file) and `door.py` loads it by its exact path. Is loading by path safe (who can write that path; what else of `system.py` runs on import)? Is this the right owner?
7. **The Vault.** The `_ready` move (commit `d112100aaa6`): behaviour unchanged? Door files in `vault/door/`: can they be confused with a secret, swept wrongly, or used to make the Vault's own check answer `LEFT_OPEN` or `NotSafe` for the Owner?
8. Tests: any existing test changed, skipped or deleted (two new `skipIf(!PYTHON)` and one `windows_only` mark: is any proof of a refusal behind a skip with no twin that runs)? `VERSION` is 152 and the pin in `joybot-engine/tests/test_tool_lines.py` was not moved: say so, the orchestrator moves it at the merge.
9. Run what runs off Windows: `python -m pytest joybot-engine/tests/test_door.py joybot-engine/tests/test_system.py joybot-engine/tests/test_api.py -q -p no:cacheprovider` and the Vault's files; from `apps/desktop`, `pnpm exec vitest run --project electron electron/door-key`; ruff.

## Known and not to be reported again

The renderer hole (a program at Low can drive the app's window, which holds the road to the key: known issues, briefs 252, 259, 261); what the builder lists under "Not done".

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, block); findings ranked, each with file and line, how sure, and the run or reading that shows it; the list of review 253's changes with made / not made / fails no test; what only Windows or the real app can show, as numbered steps; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification