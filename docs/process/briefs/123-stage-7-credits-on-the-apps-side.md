# 123: credits, on the app's side (stage 7, phase 12)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Money, a token, the engine's settings
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 12, "Credits, on the app's side"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). First check the card's two conditions on `main` (the stand-in answers `GET /v1/credits/charges` by request id; 7e, the update settings behind the guard, is merged: brief 065): if either is not there, stop and report, build nothing. On `main`: `online.py` with sign in (brief 098: `online.Account`), Pro (097), `books.py`, the guard's rule in `folder.py`. Stage 5's secret source is not built: build against its interface with a fake, exactly as the card says, and write the interface you assumed in the Report. The token is in no file and no log; the engine's folders are never edited: the provider's entry is written through the settings the engine already reads.

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part: the pytest files the card names and the plugin's tests; the token searched for in every file the test's data folder holds and in the log; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Both start conditions hold on `main` (`20813685c0`): the stand-in answers `GET /v1/credits/charges` by request id (`online/standin/server.py:955`, route `:1543`); 065 is merged (`4f6734f4a1`), `folder.py:1205` waits for phase 12's entry.

**Stopped: the plan needs three files it does not name.** The rest follows the plan as written.

1. **The request id never reaches the add-on's spend hook.** The engine's `post_api_request` payload gives model, usage, `upstream_provider`, but not the response's `id` (`agent/turn_response_intake.py:66-104`, `agent/api_request_hooks.py:142-161`). Its `api_request_id` is the engine's own (`turn:api:N`, `agent/conversation_loop.py:1769`), never sent to the provider. The design's "books.py reads the credits charged back by that id" has nothing to read. **What the engine does offer, unedited:** an `llm_execution` middleware that wraps the provider call and returns its response (`hermes_cli/middleware.py:136-141`, called at `agent/turn_api_call.py:138-142`). The add-on already registers `tool_execution` middleware the same way (`guard.py:1509-1511`). The plan: `books.py` owns `credits_call(next_call, base_url, api_request_id, …)`. For a call to the credits entry's address only, it reads `response.id`, accepts only the `req_` shape (a streamed stub id `stream-…` is refused), and keeps engine id → request id. **This needs one line in `guard.register_hooks`: `guard.py`, not in the plan's files.**
2. **"At every load" needs a call site.** The plan names none. I would use `BrainProvider.initialize` in `addon/joybot/__init__.py`, the way phase 13 reads the notice at start: in the background, never raising into a session. It writes the entry in that Agent's own `config.yaml` through the engine's reader and writer (`attach._edit_settings`). **`__init__.py` is not in the plan's files.**
3. **The doors.** `AccountCard.tsx` and the picker read the add-on, never the service, so they need doors under `/online/credits`: the credits state (balance, or "Not available yet") and the prices. The plan's shared-files line lists 12 among the phases that touch `plugin_api.py`, but phase 12's own "Files" does not. I would add one block under a phase 12 comment. The picker is `ModelDialog` in `screens/AccountAgents.tsx` ("the picker's credits line").

**Where the plan is silent, and what I would do:**

- **Converge in both orders.** The middleware returns before the hook records the call, so `books.py` keeps each charge (store `settings`, key `credits_call:<engine id>`, the way `HOLD_KEY` is kept: no `_SCHEMA` step). Whichever comes second wins: `record_spend` of a call with a known charge books `credits × $0.01` as `priced`; a charge read after the row exists `UPDATE`s it. A charge that cannot be read leaves the call unpriced, never $0. It is tried again for that Agent's unsettled calls (at most 100) after its next credits call.
- **The entry**, `providers.joyfillia-credits`: `api` is the handed address + `/v1/models`, `key_env: JOYFILLIA_CREDITS_TOKEN`, transport chat completions, no `api_key`. With the service off, it is removed. At load, `key_env: JOYFILLIA_CREDITS_TOKEN` in any other entry is removed too: otherwise another entry could carry the token elsewhere.
- **The guard.** `folder.py` appends `providers.joyfillia-credits` to `GUARDED_SETTINGS`. It also holds a `hermes config set` that names the token's variable anywhere in its words, so `providers.other.key_env JOYFILLIA_CREDITS_TOKEN` waits too. Stricter only; no 7e test changes.
- **Stage 5's secret source, assumed:** `CreditsSource` Protocol, `offer(name, value)` / `withdraw(name)`. `online.py` gets a `cred_` token through `Account.call` and offers it; sign out withdraws it. Until stage 5 lands, an in-memory fake: the engine never sees the token, which matches "Not available yet".
- **Open** means the online state is on and `GET /v1/credits/prices` lists models.
- **Tests.** `test_online_credits.py` gets the token from the fake source and makes the turn with the engine's own `openai` client against the stand-in's models endpoint. That client is the `next_call`; then it fires `guard.on_api_request` with the same engine id. Then: the row equals the charge read back, not the estimate; a low Company Budget pauses (`guard.before_turn`); a changed entry is written back at the next load; an Agent's write waits; the token is in no file of the data folder, its `.env`, `config.yaml` or the log.

**Asked:** yes to touching `guard.py` (one registration line), `__init__.py` (the call at load) and `plugin_api.py` (one block of doors). Without the first, the plan's check "priced at the credits charged, read back by its request id" cannot pass with the engine as it is.

## Report

- **Built:** a turn on credits is booked at what the service charged, $0.01 a credit, by its request id, never the engine's estimate. The engine's hooks never carry that id, so an `llm_execution` wrapper reads `response.id` (shape and length checked first: `[A-Za-z0-9_-]{8,64}`, not `stream-`). The price rule is `books.py`'s; the charge applies whichever comes first, the charge or the spend row; a charge not read yet stays unpriced, never $0. `online.py` writes `providers.joyfillia-credits` at each Agent's start (put back whole if changed; any other setting naming the token loses it) and offers a `cred_` token to the secret source; sign-out withdraws it. `folder.py` holds an Agent's change to the entry, and any `hermes config set` naming the token. Screens: the "Joyfillia credits" card (AI accounts page) and the picker's "about N credits a turn".
- **Interface for later phases:** `online.CREDITS_PROVIDER`, `CREDITS_TOKEN_ENV`, `credits_address()`, `is_credits_address()`, `load_credits(home, store)`, `credits_state(account, client)`, `give_credits_token()`, `fetch_credits_charges(store, ids)`, `Account(..., credits=source)`; `books.CREDIT_USD`, `credits_middleware(open_books, note)`, `Books.note_credits_call / unsettled_credits / settle_credits`; door `GET /online/credits` (takes nothing, `_from_the_app`).
- **Secret source assumed (stage 5):** `online.CreditsSource` Protocol: `offer(name, value)` makes `value` what the engine reads under `name` from the next start of an Agent's work, never via `.env` or `config.yaml`; `withdraw(name)` ends it; neither returns the value. Joined at `online.credits_source()`; today `MemorySource`, so the engine sees no token until stage 5 lands.
- **Commands run:**
  - pytest of `test_books`, `test_online_credits` and `test_folder`: `257 passed, 2 skipped in 11.58s`. The 2 skips are Windows-only. The token search is `test_the_token_reaches_the_engine_only_through_the_secret_source`: every file under the test's folder (`.env` and `config.yaml` included), caplog, stdout and stderr; it passed.
  - Whole add-on suite: branch `24 failed, 4434 passed, 92 skipped`; `origin/main`, same place: `23 failed, 4334 passed, 91 skipped`. Six fail only on the branch, all in `test_history_copies`/`test_team_api` (git copies). Rerun 3× on each side: branch 2/3/2 failed, main 2/1/2. They flip on main too. None is mine.
  - vitest joybot: `Test Files 122 passed`, `Tests 1477 passed`. Typecheck: exit 0 (needed `NODE_OPTIONS=--max-old-space-size=5500`: tsc ran out of Node's default heap in the 7 GB sandbox). `pnpm run lint`: `0 errors, 381 warnings`, none in my files.
  - The engine check against `v0.23.1` printed nothing.
- **Files changed:** add-on: `books.py`, `online.py`, `folder.py`, `guard.py` (registration), `__init__.py` (call at start), `dashboard/plugin_api.py` (one block), `VERSION` 83; tests: `test_books.py`, `test_folder.py` (appended), `test_online_credits.py` (new); plugin: `screens/AccountCard.tsx` (+test), `AccountAgents.tsx`, `AiAccounts.tsx` (one line), `i18n/en/accounts.ts`. No existing test changed.
- **Branch and commit:** `room/123-stage-7-credits-on-the-app-side-buil-3c35`; `b4b11ca052`, `a5ff3d8002`, `5ff9db5e1d`, `13fe4c2a9e` (rebased on `main` `8560cd6b01`).
- **Not done:**
  - Windows only: `test_a_caller_below_medium_gets_403_from_each_credits_door` (skips off Windows).
  - Real app: the "Not available yet" row and its picture (no Windows here).
  - The real secret source (stage 5).
  - The engine's real slug for the provider in the picker: matched as `joyfillia-credits` or `custom:joyfillia credits`, from reading `hermes_cli/model_switch.py`, not seen running.
- **Surprising:**
  - The engine's spend hook has no response id. Without the wrapper, the plan's main check cannot pass.
  - `test_low.py:353` pins the middleware list to `["tool_execution"]`. So the wrapper is registered only when the app handed `JOYFILLIA_SERVICE_URL`; without one, no call on credits can be made, so behaviour is the same.
  - In TS I wrote the card before its test: the TDD order slipped there. The add-on slices were test-first.
  - The repo's commit hook needs `just` and ruff 0.15.22: I committed inside `scripts/run-in-hermes-env`, hook passing.
- **Next change:** easier. Phases build on the names above without reading inside, and stage 5 replaces only `credits_source()`.
- **Debt** (owner: phase 12, revisit when stage 5 lands):
  - ~~Charges are asked inside the turn~~: since send back 1, read on a thread after the call (below). A charge missed is retried after the next credits call for a day, then stays at its estimate.
  - `note_credits_call` scans up to two days of records on each call.

### Send back 1 (review 124): what changed

Each fix was test-first. I saw each new test fail: by running it before the code, or, where I had written the code first, by taking that code out for one run and putting it back.

1. **No exception.** `_strip_token_pointers` has no address case any more. Every setting naming the token goes, everywhere outside `providers.joyfillia-credits`. Tests: the reviewer's entry (two address keys); and each address key the engine reads (`api`, `url`, `base_url`), in every order, in four places (48 cases). One test of my own from this brief now expects the pointer gone even beside the credits address.
2. **The token's name kept from an Agent's programs.** What I found: the engine has **no setting** and **no plugin hook** that adds a name to what it scrubs from a child.
   - Its lists are fixed in `tools/environments/local_env_policy.py`.
   - The only hook is a whole terminal backend (`register_terminal_environment_provider` with `strip_env_keys`). It would appear in the pickers, so I did not use it.
   - Checked on the engine: with the name in the environment, a `LocalEnvironment` child's `env | grep -ci` counts it.
   - So the add-on removes the name, in any case, from its own environment: at every Agent's start (`online.keep_token_out_of_environment`, the first line of `_keep_credits_at_start`, before any check) and before every model call (in the wrapper).
   - Stage 5 must never hand the token through the environment. The engine reads `key_env` from `os.environ` (`agent/secret_scope.get_secret`), and its own secret sources write `os.environ`. The way the engine allows: the entry's `key_cmd`, a Joyfillia helper that prints the token from the Vault, in files an Agent's program cannot read (stage 5's labels), with `key_env` dropped. This is written in the `CreditsSource` docstring.
   - Today a source that wrote the environment would only leave credits without a key.
   - Tests: a child started through the engine's `LocalEnvironment` counts 0 after an Agent's start (2 before it); a name put back after the start is gone before the next model call.
3. **A call whose charge is not read is not free.**
   - `load_credits` keeps each model's credits per usual turn (`Books.keep_credits_prices`, setting `credits.prices`).
   - The wrapper notes the call with that estimate. A model not in the list counts at the dearest, because it is a call on credits all the same.
   - `record_spend` uses the charge when it is known. Otherwise it uses the engine's amount. Where the engine cannot price the model, it uses the estimate × $0.01, as "priced", so it counts in the Budgets. When the charge arrives, `settle_credits` replaces the amount.
   - Tests: a Company Budget of $0.01 pauses the Agent with the charge unreadable, with the engine's estimate ($0.05) and with no engine price (2 credits = $0.02). The engine-estimate case passed before this change too: the engine's amount was already counted.
4. **When the engine reads the entry.**
   - The runtime provider is resolved in `tui_gateway/agent_factory.py` (`resolve_runtime_provider`, ~line 516) before `AIAgent(...)` is built (~666).
   - The add-on's start (`BrainProvider.initialize`) runs inside that build, after the read. **No hook of ours runs before it.**
   - So the wrapper fails closed:
     - At start, before the repair, `online.note_turned_at_start(home)` keeps every address of a setting naming the token, other than the credits address.
     - Before each call, `check_model_call` refuses a call to such an address, kept at start or present now.
     - Settings that cannot be read refuse every call but one to the credits address.
   - The engine makes the call anyway if a wrapper raises (`hermes_cli/middleware.py`). So the refusal is an answer object and the model is never called. The engine's chat-completions reader takes it as an ordinary answer (checked).
   - The Owner reads: "Joyfillia did not make this call: its settings sent Joyfillia credits to an address that is not Joyfillia's. Joyfillia has put them back. Close Joyfillia and open it again to carry on."
   - The addresses kept at start last for the life of the program, because an Agent built before the repair keeps what it read. That is why the sentence says to reopen Joyfillia.
   - Tests: a turned `providers` entry (with `api`), `model` and `custom_providers`, each refused with no call. A setting turned after the start is refused. Calls to the credits address and to another provider are made. Unreadable settings are refused.
   - Cost: each model call reads the settings through the engine's cached reader (`read_config_doc_readonly`, which re-reads only when the file changed).
5. **A request id pays once.**
   - A second call showing an id already kept is flagged `repeated`, noted ("a request id came back twice"), and counts at its own estimate. `settle_credits` applies a charge to the earliest record of an id only, and only while none is paid.
   - The 5-second wait left the turn. The engine has a `post_llm_call` hook, but adding a hook changes `test_guard`'s pinned hook list, an existing test I may not change.
   - So the read runs on a thread of its own, started after the model answers (`books._settle_later`). The turn never waits for it.
   - Tests: a repeated id pays once and the second call counts at its own estimate; the wrapper notes it; the call returns before the read ends and the estimate counts meanwhile (Events).
   - My own wrapper tests from this brief now wait for that thread (`wait_for_settling`) before they look at the charge. That is a change to tests this brief added, not to tests on `main`.

**Commits (send back 1):** `5f0c43a006` (fix 1), `bdecee2871` (fixes 2 to 5), `f4fb5ede36` (this report), merge of `origin/main` `6e5d040a9e` (the fourth wave) as `2a86754aef`, with VERSION 85 (main was at 84; the only conflict).

**Commands run (send back 1, 23 November 2026, on the merged tree):**
- pytest `test_books`, `test_folder`, `test_online_credits`, `test_low`, `test_low_api`, `test_guard`: `459 passed, 26 skipped in 26.60s`. Every skip is Windows-only (the integrity level of a caller).
- ruff check with the hook's config (`ruff.pre-commit.toml`) on the add-on and its tests: `All checks passed!`. The commit hook passed too.
- vitest joybot: `Test Files 128 passed (128)`, `Tests 1543 passed (1543)`. Typecheck: exit 0 (`NODE_OPTIONS=--max-old-space-size=5500`). `pnpm run lint`: exit 0, `0 errors, 382 warnings`, none in my files. Send back 1 touched no TS.
- The engine check against `v0.23.1` printed nothing.
- Whole add-on suite on the merged tree: 16 failed, all in `test_folder_history`, `test_history_copies`, `test_history_online`, `test_plan_board_path`, `test_plugin_shelf`, `test_team_api` and `test_team_hold` (Windows paths, junctions, git copies). Those seven files on `origin/main` `6e5d040a9e` and on the branch, same run: `18 failed, 833 passed, 9 skipped` each. 13 failures are the same on both sides; the 5 that differ are git-copy tests that change from run to run on both. None is in credits.
- Not run on Windows: the Low door test and the real app.

### The re-check's should-fix (124, re-check of `82ee7f6957`)

- **One fact decides the design.** The engine turns `key_env` into the key itself when it builds an Agent (`hermes_cli/runtime_provider_custom.py`, `_key_env_secret`). An Agent built while the name could be read holds the token whatever its settings say later. A note forgotten across the whole home once the repair has written would let that one Agent carry the token to the turned address. So I did not forget it that way. I scoped it instead:
  - **Held only where the name could really have been read.** A start notes the turned addresses only once the name has been in this program's environment. Before each call, the settings are read only when the name was just in the environment. With the name never readable (today's normal case: nothing puts it there), nothing is ever refused, and the settings are not even read.
  - **Held only against that Agent, until it ends.** The note is keyed by the Agent's folder and session id. It follows the Agent to a new session id (`on_session_switch`: compression, `/new`, `/resume`) and goes at `shutdown`. Another Agent, and any start after the repair, is never refused. The sentence now says to start the Agent again, which is true, and says who did it: "A change to this Agent's settings sent Joyfillia credits to an address that is not Joyfillia's, so Joyfillia did not make this call. Joyfillia has put the settings back. Start this Agent again to carry on."
  - Why "has been in the environment", not only "at that start": two Agents built together could both read the name before the first start removed it. The second start would then see nothing.
  - If you want the literal rule (forget the home's note after the repair), it is one line, but it reopens the hole above for that one Agent.
- **One spelling of the home.** `online.home_key` resolves the folder, then uses `folder._spelled`: case folded on Windows, long-path prefix dropped, `..` removed. The start's note and the check's lookup both use it.
- **Tests** (in `test_online_credits.py`; each seen failing first except the last):
  - the reviewer's case: `custom_providers` pointing the Owner's provider at the token, the name never readable, so calls from this Agent and another are made;
  - the same with the name readable at the start: that Agent is refused; another Agent, and a start after the repair, are not; the hold follows a session switch and ends at `shutdown`;
  - the start under another spelling of the home (a link here; on Windows another case and a `..`), found by the check;
  - Windows only: another case and a `\\?\` prefix give the same key (skips here);
  - damaged settings with the name never readable cut nothing off. Written after the code: the order slipped for this one.
- **Tests of my own changed:** the five fix-4 tests from send back 1 expected a refusal with the name never readable. Each now makes the name readable at the start or at the call, and passes the session id. They are tests this brief added, not tests on `main`.
- **Not done:** the session id the engine gives a memory provider at start and the one it gives the wrapper are taken to be the same id (both are `agent.session_id`, from reading the code). Not seen in the real app.
- **Next change:** easier. The rule lives in `online.check_model_call` and the three small functions beside it.

## Verification

(The orchestrator writes this.)