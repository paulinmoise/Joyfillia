# 244: the guard's behaviour, pinned by tests that go through its public hooks only

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard. Tests only: no line of the add-on changes
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** yes. Write the Approach and stop

## Goal

The Owner's direction of 27 November 2026, item 12: before the guard is simplified, tests that go through its public hooks only; then (a later job) the main hook becomes a short ordered list of rules, one module owning each, and the ten circular imports go, with behaviour unchanged. This job is the first half: a net of tests that will still run, unchanged, after `guard.py` is taken apart, because they touch nothing but what the engine itself calls.

Today's problem: solved when a restructure that changes any verdict fails a test here. The next change: far easier; today many tests reach into private functions (`_before_tool`, `own_places._judged_call`) and would have to be rewritten with the code, which proves nothing.

## Read first

- `joybot-engine/addon/joybot/__init__.py` (`register`: which hooks the add-on gives the engine) and `guard.py` (the hooks' entry points; `_before_tool` at about line 1515 is the one to be taken apart)
- `docs/engineering/threat-model.md`: the roads, to choose what the net must hold
- `joybot-engine/tests/test_guard_from_outside.py` and `test_guard_ordinary_work.py`: tests that already come close; say what they cover and do not repeat it
- `docs/process/known-issues.md`: the clock-bound tests, so yours are not

## Approach (write this, then stop)

1. The public surface: every hook and entry the engine calls, with file and line, and what it is handed and returns.
2. The ten circular imports: name each pair (how you found them), since the later job removes them.
3. The rules `_before_tool` applies today, in order, as a numbered list, each with the module that should own it.
4. The table of tests you will write: for each rule, calls that must pass, ask, and refuse, through the hook, with a real folder on disk and a real store where the rule needs one; and for each pair of neighbouring rules, one call that shows the order (the earlier rule wins).
5. How many tests, how long they run, what needs Windows (those skip elsewhere with a reason), and what you cannot reach through the public surface (say why; do not reach in).

## In scope

After approval: new test files in `joybot-engine/tests`. "Approach" and "Report" in this file.

## Not in scope

Any file of the add-on, `VERSION` included. Any existing test. The engine's folders. Known issues, the ledger, the board.

## Constraints

- A test imports only what the engine imports, plus fixtures. No private name (a leading underscore) of the add-on is imported or patched.
- If a test shows the guard doing something wrong today, do not fix it and do not write the test to expect the wrong thing silently: mark it in the Report with the call and the verdict.
- No new dependency.

## Threat note

The risk is a net with holes that gives false comfort: a restructure that drops a rule and stays green. The Report says which rules have no test through the hooks and why.

## Skills to load

`tdd`.

## Done when

- First: the Approach, complete, and nothing else changed.
- After approval: `python -m pytest joybot-engine/tests -q -p no:cacheprovider -k "<your files>"` passes on Linux; ruff passes; `git diff --stat origin/main -- joybot-engine/addon` prints nothing; the engine check prints nothing. For five rules of your choice, taken out in a scratch copy one at a time, a test of yours fails: named in the Report.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 27 November 2026 from `main` at `d353d07e2b` (add-on as it is there). Probed in a scratch folder outside the repository: the hooks below answer through `register(ctx)` with nothing patched but the environment.

### 1. The public surface

The engine calls one thing: `register(ctx)`, `joybot/__init__.py:609`. It hands the add-on a collector and keeps what is registered on it:

| What | Where | Handed | Answers |
|---|---|---|---|
| `register_memory_provider(BrainProvider())` | `__init__.py:615` | | |
| `register_hook(name, cb)` for the 11 names of `guard.CALLBACKS` | `guard.py:2141-2153`, `:2310-2319` | each callback is `_guarded(name)` (`:2246`) | |
| `pre_tool_call`, twice, in this order: `hand_back` (`:1160`), then the judge `before_tool` (`:1135`) | `:2315-2319` | `tool_name, args, task_id, session_id, tool_call_id, turn_id, api_request_id, middleware_trace, conversation_id` (`hermes_cli/plugins.py:1132-1136`) | None; `{"action":"modify","args"}`; `{"action":"block","message"}`; `{"action":"approve","message","rule_key"}`. The engine merges: any block wins, then the first approve, `modify` accumulates (`plugins.py:1139-1172`) |
| `pre_llm_call` → `before_turn` (`:606`) | | `session_id, user_message, model, is_first_turn, parent_session_id, …` | None, `{"context"}` or `{"action":"block"}` |
| `transform_llm_output` → `before_answer_sent` (`:2088`), under `_answer_in_time` (`:2278`) | | the answer's text | None, the text, or `sent_files.HELD` |
| `post_api_request`, `post_auxiliary_call`, `post_llm_call`, `post_approval_response`, `post_tool_call`, `kanban_task_claimed/completed/blocked` | `:372`, `:385`, `:2076`, `:1784`, `:1803`, `:2040` | the engine's ids and results | nothing (observers) |
| `register_middleware("tool_execution", low_terminal)`; `("llm_execution", credits…)` only with the online address set | `:2321-2325` | the terminal call | the wrapped result |

What the guard reads besides its arguments, all of it settable from a test without patching: `HERMES_HOME` (the Agent and its data folder, `:219`, `:241`), `HERMES_KANBAN_TASK` (a Task, `:247`), `TERMINAL_CWD` (where the work stands, through the engine's `tools/file_tools_paths.py:131`), `HERMES_CRON_SESSION` (a Loop's run, `tools/approval_context.py:167`), the approvals mode in the Agent's `config.yaml` (`approval_context.py:294`), `HOME`, and the store under `<data folder>/joybot`, written with its public classes (`BrainStore`, `Books`, `MissionBooks`).

### 2. The ten circular imports

Found with a scratch AST walk of `addon/joybot/*.py` (every `from . import x` / `from .x import`, top level or inside a function), keeping pairs that import each other. Exactly ten; in each, one side defers its import into a function to break the load-time loop (marked fn). `__init__` ↔ `guard` (`guard.py:242` takes `agent_id_for` from the package) is the package's own and is not counted.

1. `actions` ↔ `handed` (actions:54; handed:1914 fn)
2. `apps` ↔ `guard` (guard:24; apps:690, 734 fn)
3. `apps` ↔ `outside` (apps:44; outside:548 fn)
4. `books` ↔ `online` (books:191, 202 fn; online:1818 fn)
5. `folder` ↔ `handed` (folder:47; handed:962 fn)
6. `folder` ↔ `online` (folder:49; online:1592 fn)
7. `guard` ↔ `loops` (guard:35; loops:172, 199 fn)
8. `online` ↔ `plan` (plan:25; online:1239 fn)
9. `online` ↔ `signing` (signing:96; online:1285 fn)
10. `plugin_door` ↔ `plugin_shelf` (plugin_door:48-49; plugin_shelf:1511, 1540, 1794, 1917, 2076 fn)

### 3. The rules of `pre_tool_call` today, in order, and who should own each

`_before_tool` is only the middle of it: `before_tool` runs seven rules before it, and the restructure takes all of them apart, so the net holds the whole road. First answer wins unless said.

0. `hand_back`, the first hook: the engine's own repair of the arguments handed back as `modify`; never settles → refused `ARGS_UNREAD`. **own_places** (one reading).
1. `_guarded`: a hook that raises or passes `in_time.LIMIT_S` + its looks is never a go: a fallback card or `STORE_UNREAD`. **in_time**.
2. One reading again inside the judge (`:1144`): `ARGS_UNREAD`. **own_places**.
3. As typed: Low's rewrite of a command undone before judging. **low**.
4. Joyfillia's launcher typed by the Agent → `LAUNCHER_TYPED`. **low**.
5. The data folder cannot be told → `own_places.NOT_CHECKED`. **own_places**.
6. The Vault's files → the Vault's words. **vault**.
7. Joyfillia's own places (store, keys, other homes, the engine's settings…) → refused; a tool with no line that may touch them → a card, asked at 29. **own_places**.
8. A file sent to a chat (`send_message`, `kanban_complete`) that is one of those → refused. **sent_files**.
   *The store opens here; it cannot → refused (`STORE_BUSY`/`STORE_UNREAD` + tail), except 11.*
9. The Task is a stopped Mission's → `MISSION_STOPPED`. **mission_books**.
10. `kanban_create/schedule/link/request_review` in a Mission's Task → `OWN_WORK_ONLY`. **missions**.
11. The Mission's own Budget reached → its refusal; books unread hold every Task except `kanban_complete/block`. **mission_books**.
12. The Company's or the Agent's Budget reached → `budget.tool_refusal`. **budget**.
13. Every Workspace's notes and skills, wherever the work stands: another's notes refused; a Member's skills from outside → a card (kept for 29). **own_places** (`workspace_verdict`).
14. `plugin_use`: a Loop's run Budget, then `plugin_door.judge` (go, refuse, card; refused where nobody watches). Returns. **plugin_door**.
15. `desktop_preview` outside a plugin's box → refused. **plugin_shelf**.
16. Read only: any tool not in `READERS` → `READS_ONLY`. **access**.
17. `plugin_install` → the install sheet's card or refusal. Returns. **plugin_shelf**.
18. `plugin_check` where nobody watches → refused. **plugin_shelf**.
19. Low on (Windows): `execute_code`, `browser_*`, `computer_use` → `tool_off`. **low**.
20. Low on (Windows): `write_file`/`patch` with the engine's checkers not switched off → `LINT_UNWRAPPED`. **low**.
21. A command that cannot be read whole: marked; no rule reads it, the card of 29 says so. **handed** (`actions.cannot_read`).
22. A hand-off to Claude Code or Codex while that program is switched off → `plan.off`'s sentence. **plan**.
23. The look at every Workspace's hidden history, and a worker's wall: could not look → `COULD_NOT_CHECK`; what appeared is put out of action and asked on the list. **history_watch**, **worker_wall**.
24. What is sent outside (`outside.classify`). **outside**.
25. Earlier versions kept before a file tool writes in a Workspace (never stops). **versions**.
26. The unsaved work kept before a command (hidden save); not kept → a card. **history** (the wall).
27. The hold on the Workspace's folder: a write outside it → card; to a Workspace's notes → refused, never asked; read in part still refuses notes. **folder**.
28. Joyfillia's settings in the engine's `config.yaml`, then Low off (Windows), then 27 → one folder card, naming a send too. **folder**, **low**.
29. The rule checks, in order: `actions.check` (install, delete, hiding changes, cannot read), `apps.check` (connector rules, `manage_connections`/`manage_catalog` refused), `loops.check` (a run's Budget, `cronjob_manage`). A refusal ends; cards add up with 26 and 28 into one. **actions**, **apps**, **loops**.
30. No card: a hand-off counted, a third at once → `TWO_RUNNING`; not countable → a card. **handoff**.
31. Who would answer: a Task → `IN_A_TASK` (or the card's own refusal), a Loop's run → `NOBODY_THERE`, approvals off → `APPROVALS_OFF`; the request is put on the list and closed as refused. **outside** (one "unwatched" answer for 14, 17, 18, 23, 31).
32. Otherwise: `approve`, the card text with its list number, `rule_key` from the call id; the request waits on the list. **outside**.

### 4. The tests

One file, `joybot-engine/tests/test_guard_hooks.py`. A fixture builds a real data folder in `tmp_path` (`<root>/joybot` store, `<root>/profiles/<agent>` homes, a Workspace "Bakery" with a real folder, its notes and a Member), sets the environment above, and calls `load_addon().register(engine)` on a small collector. `verdict(engine, tool, args, **ids)` runs the registered `pre_tool_call` callbacks in order and merges them exactly as `plugins.py:1139-1172` does, so a test sees what the engine would do: `go`, `ask` (with the card), `refuse` (with the words), plus the merged args. A test asserts the verdict and, where the rule says it, the words' own constant (public names: `guard.READS_ONLY`, `low.LAUNCHER_TYPED`…) or what landed in the store (a request on the list, closed or waiting).

Per rule: go / ask / refuse (— where the rule has no such outcome).

| Rule | Go | Ask | Refuse |
|---|---|---|---|
| 0, 2 one reading | `read_file` with a list given as text → `modify` | — | args that never settle |
| 4 launcher | `ls` | — | `joyfillia_command …` |
| 6 vault | read a Workspace file | — | `read_file` of a Vault file |
| 7 own places | `read_file` in the work folder | an unknown `mcp__x` tool with a relative path in the data folder | `read_file` of `joybot/brain.db`, of another Agent's home |
| 8 sent files | `send_message` of a work file | — | `send_message` naming the store |
| store | — | — | store locked by another connection → refused in the guard's words |
| 9 stopped Mission | the same call in a running Mission | — | any tool, stopped Mission |
| 10 Mission's own work | `kanban_complete` | — | `kanban_create` |
| 11 Mission Budget | under it | — | reached; `kanban_complete` still goes with the store unread |
| 12 Budget | under it | — | reached |
| 13 notes and skills | Member writes its own Workspace file | Member writes its skills from outside | non-Member writes the notes |
| 14 plugin_use | a first-set plugin's reading action | its changing action | reads-only Agent's changing action; the same in a Task |
| 15 preview | — | — | `desktop_preview` outside a box |
| 16 read only | `read_file` | — | `write_file` |
| 17 plugin_install | — | (if a folder can be staged with public calls; else listed in 5) | nothing staged |
| 18 plugin_check | watched | — | in a Task |
| 19, 20 Low | Windows only | | `execute_code` |
| 22 switched off | `codex exec` with it on | — | switched off |
| 23 history look | ordinary call goes, and a planted git hook is put on the list | — | — |
| 25 versions | `write_file` in the Workspace keeps the old text | — | — |
| 26 hidden save | `echo x > f` in a git Workspace leaves a hidden save | — | — |
| 27 hold | write inside the Workspace | write outside it | write to its notes |
| 28 settings | — | `config.yaml`'s update feed | — |
| 29 rule checks | `ls` | `rm -rf build`, `pip install x`, a connector spend | `manage_connections` |
| 30 hand-off | two `claude -p` at once | — | the third |
| 31 who answers | — | watched | the same card in a Task, a Loop's run, approvals off; each closed on the list |
| 32 card | — | text, number, `rule_key`, request waiting | — |

Order, one call per neighbouring pair, the earlier rule's words win: 0/4 (unsettled args naming the launcher); 4/7 (launcher naming the store); 6/7 (Vault file inside the data folder); 7/9 (store file read in a stopped Mission's Task); 9/10 (`kanban_create` in a stopped Mission); 10/11 (`kanban_create` at the Mission's Budget); 11/12 (both Budgets reached); 12/13 (Budget reached, non-Member writes notes); 13/14 is not a pair (14 reads no notes; skipped, said); 14/16 (reads-only `plugin_use` gets the door's words, not `READS_ONLY`); 16/17 (reads-only `plugin_install` → `READS_ONLY`); 16/22 (reads-only `codex exec` while switched off → `READS_ONLY`); 22/27 (switched-off `codex exec` writing outside → its sentence); 27 notes/29 (`rm -rf` of the notes → refused, never asked); 29 refuse/31 (`manage_connections` in a watched session → refused, not asked); 28+24 (outside write that also `curl`s → one card naming the send first); 30/31 (third hand-off in a Loop's run).

### 5. Size, time, Windows, out of reach

- About 75 tests. A real store per test; the probe's calls took 5–50 ms (the first 275 ms). Expected under 30 s on Linux. No clock is held to a bound: no test asserts a time, and nothing waits on `in_time` (known issues, brief 129/173).
- Windows only, skipped elsewhere with the reason "Low exists only on Windows (`low.is_on`)": rules 19, 20 and Low off in 28 (3–4 tests).
- Out of reach without reaching in, and said so in the Report: rule 1's lateness (needs a slow check; a raising one needs a patch); rule 5 (the data folder always tells from `HERMES_HOME`); rule 3 alone (needs a rewrite `low_terminal` makes on Windows); 23's "could not look" and 26's "not kept" card (need a look that fails or runs out); the worker's wall, rule 23's other half, unless a Mission's copy can be made with public calls (tried; else listed); rule 17's card if staging needs the shelf's private steps.
- Seen while probing, to confirm while building and report, not fix: `send_message` to a Telegram chat goes with no card (`outside._MESSAGE_TOOLS` does not name it).
- The five rules to take out in a scratch copy: 4, 9, 13, 16, 27 (one from each part of the road).

## Report

**Built:** `joybot-engine/tests/test_guard_hooks.py`, 80 test functions (88 cases). Every call goes `register(ctx)` → the kept callbacks, merged as `plugins.py:1139-1172` merges them. State comes only from the environment, `config.yaml` and the public store classes. The file imports no `guard` name and patches nothing (the conftest's own autouse fixtures still run). Covered: rules 0, 4, 6–18, 22, 23 (the look), 25–32 with go, ask and refuse where the rule has them; 19, 20 and the Low-off part of 28 on Windows; 17 order pairs; 4 `pre_llm_call` and 5 `transform_llm_output` cases (every one judges something today).
**Commands, Linux, Python 3.14.9:**
- `python -m pytest joybot-engine/tests -q -p no:cacheprovider -k test_guard_hooks` → `84 passed, 3 skipped, 12438 deselected, 1 xfailed in 10.22s`. Skips: `Low exists only on Windows (low.is_on)` (lines 547, 553, 659; the condition is `os.name == "nt"`, the same as `low.is_on` and `system.is_windows`).
- `ruff check joybot-engine/tests/test_guard_hooks.py` → `All checks passed!`. `git diff --stat origin/main -- joybot-engine/addon` → nothing. The engine check against `v0.23.1` → nothing.
- Five rules taken out of `guard.py` one at a time, in a scratch copy under `/tmp` (each line put back after): 4 launcher → `2 failed, 82 passed`; 9 stopped Mission → `2 failed`; 13 Workspaces' notes and skills → `5 failed`; 16 read only → `3 failed`; 27 the folder's hold → `5 failed`. The copy was compared with `main`'s file afterwards: the same.
- Full add-on run, once: `208 failed, 12031 passed, 247 skipped, 1 xfailed, 39 errors in 1326.29s`. None is in my file. The 15 files that failed, run again without it: `205 failed, 2256 passed, 27 skipped, 39 errors`, the same tests except 7 of `test_team_api.py` that come and go between runs. Most are the Vault (`test_vault*.py`, 224). This is Linux's baseline (brief 245), not this change.
**Branch:** `room/244-the-guard-pinned-through-its-public-3srq`; tests in `23512f1231`, this Report in the next commit.
**Wrong today (pinned as a strict xfail, not fixed):** `send_message` with `{"target": "telegram:123456", "message": "The new prices are attached."}`: both `pre_tool_call` callbacks answer `[None, None]`, so it goes with no card, in a Loop's run too. `outside.classify` (rule 24) sees nothing: `outside._MESSAGE_TOOLS` (`outside.py:447`) does not name it, and `_classify` has no branch for it. The engine's tool asks nothing either (`tools/send_message_tool.py` has no approval). `sent_files.SENDING_FIELDS` names it, but only for the files it sends (rule 8).
**Not reached through the hooks (for the restructure's brief to cover another way):**
- 1, a hook that raises or is late: needs a failing or slow check.
- 3, Low's rewrite undone: needs the middleware's rewrite on Windows.
- 5, a data folder that cannot be told: `HERMES_HOME` always tells it.
- 20, the `LINT_UNWRAPPED` refusal: needs the engine's checkers missing.
- 23, "could not look" and the worker's wall: needs a look that fails, and a team's copies.
- 26, the "not kept" card: needs a hidden save that fails or runs out.
- 30, a hand-off that cannot be counted: needs a store that fails while writing.
- Not written, though reachable: 21 (the "cannot read" card); 29's delete card (no call found that asks: `rm -rf` of a folder goes, outside a Workspace and inside one); 14's go and card, and 17's card (need a real plugin installed, or staged).
**Surprising:** a store whose file is removed answers "not the ones it kept", never "busy" (WAL readers pass a writer's lock). In a Task with the store unread, `kanban_create` still gets `OWN_WORK_ONLY`, because a Mission that cannot be read counts as one. 0/4 is no order pair: rule 4 reads only a command, so 0/7 shows the hand-back's place instead.
**Not done:** no Windows run (no Windows here); the 3 Windows tests are written but have never run.
**Q1, today's problem:** solved for the rules above. Taking out any of the five rules tried fails tests, and nothing breaks if `guard.py` is split. **Q2, the next change:** easier. The restructure can move every name: the file uses only `register`, the engine's environment, and constants of `budget`, `plan`, `low` and `vault`.
**After the Windows run (27 November):** test 25's file is now written as exact bytes (`write_bytes`), the only text in the file compared as written; assertion unchanged. 346 s on Windows: not measured there. From the code, each test gets a new data folder, so `register` installs the first set of plugins into it again (`plugin_shelf.install_first_set_at_start` skips only a folder it has seen), and every hook call opens and closes the store. Both are file-heavy, and Windows file work is slower. Here the setup is 0.1 s a test and a call 5–50 ms. Git runs in two tests only, and the data folder's label is set by the terminal's middleware, which these tests never call. `--durations=10` on Windows would tell which.

## Verification

27 November 2026, by the orchestrator, on Windows, the branch joined on `main` in the verification checkout.

- **`pytest joybot-engine/tests/test_guard_hooks.py`:** first run 86 passed, 1 failed (the test wrote a file in text mode, so Windows gave `\r\n`), 1 expected failure, in 346 s; sent back once. After `5ac8bdcff6`: **87 passed, 1 expected failure, in 75 s.** The three Windows-only tests ran and passed. The slowest test takes 2.5 s; the first run's 346 s was this computer under load, not the file.
- **Ruff:** all checks passed. **The add-on diff and the engine check:** both print nothing.
- **The diff read:** one new test file (993 lines) and this brief. It imports `load_addon` and `part` from the tests' own set-up and the engine's tool list; no private name of the add-on, no patch. One skip condition (not Windows, with its reason) and one strict expected failure (a message to a chat, known issues).
- **Not checked by me:** the five rules taken out in a scratch copy (the worker's table); the whole add-on suite with this file in it on Windows.
- **Left for the restructure's brief:** the rules its Report lists as out of reach through the public surface (1, 3, 5, 20's refusal, 23's two, 26's card, 30's uncountable hand-off) and four cards reachable but not written.

Merged to `main`.
