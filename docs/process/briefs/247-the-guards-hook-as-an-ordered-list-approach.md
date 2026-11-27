# 247: the guard's main hook as a short ordered list of rules: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard. Behaviour must not change
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** yes. This job is the approach only. Write it and stop; no code

## Goal

The Owner's direction of 27 November 2026, item 12, second half: the guard's main hook becomes a short ordered list of rules, one module owning each rule, and the ten circular imports are removed. Behaviour must not change. Brief 244 (merged) gives the net: `joybot-engine/tests/test_guard_hooks.py`, 88 tests through the hooks the engine calls, and in its Approach the 33 rules in today's order with the module that should own each, and the ten import pairs.

Today's problem: `guard.before_tool` and `_before_tool` are one long function (complexity 38) where the order of rules is the security, and nobody can read the order off the page. The next change: every later rule lands as one entry in a list, in one module, with its place visible.

## Read first

- `docs/process/briefs/244-the-guard-pinned-through-its-public-hooks.md`: Approach (parts 1 to 3) and Report (what the net cannot reach: rules 1, 3, 5, 20's refusal, 23's two, 26's card, 30's uncountable hand-off; four cards not written)
- `joybot-engine/addon/joybot/guard.py`, whole; the modules its rules call
- `docs/engineering/threat-model.md`; the ledger's rulings on the guard of 25 and 26 November 2026 ("one reading", "a command line passes the reader only on a proof")
- `docs/process/known-issues.md`: the clock (`in_time`), the tests that are clock-bound

## Approach (write this, then stop)

1. **The shape.** What a rule is (its signature, what it is handed, what it may answer: nothing, go-and-stop, refuse, a card to add, a change to the arguments), and what the list is. How state that several rules share today (the store once opened, the command once read, the cards gathered, "who would answer") is carried without each rule reaching into another. Show the list as it would read, all 33 entries or fewer if some are one rule, each with its module. Keep it plain: a list and a loop, no framework.
2. **What cannot be expressed as one rule in order** (rules that only gather and are asked later, rules that return early for one tool, the store opening in the middle, the look that must happen before the save): say how each is kept exactly, or why the order may be changed without changing any verdict, with the proof.
3. **The ten circular imports**, pair by pair: which side moves, where the shared thing goes, and whether any deferred import stays and why.
4. **The slices**, each small enough to review in one sitting and each leaving every test green: for each, the rules it moves, the files it touches, the tests that cover it, and what the net does not cover (from 244's Report) with the test you add first, before moving that rule. A slice that moves a rule the net cannot reach needs its own way to show behaviour is unchanged: say which way (a characterisation test through an existing private seam, written before and deleted after; a recorded trace of verdicts over the existing suites' calls compared before and after).
5. **The proof of "behaviour unchanged"** beyond the tests: a way to run every call the existing guard suites make through the old hook and the new one and compare the answers, and what it costs.
6. **Risks**, most serious first, and what would make you stop.
7. **What it does to the lint count:** the functions over complexity 25 and the catch-everything handlers in `guard.py` today, and after.

## In scope

"Approach" in this file.

## Not in scope

Any code or test. The ledger, known issues, the board.

## Constraints

- No verdict, card text, order of rules or log line may change. Where you find today's behaviour wrong, list it; do not plan to fix it here.
- No new dependency.

## Threat note

Who gains if the restructure is wrong: an Agent, when a rule silently falls out of the list or runs after the one it must come before. The approach must make a dropped or reordered rule a failing test.

## Skills to load

`agent-skills:planning-and-task-breakdown`.

## Done when

The Approach holds the seven parts, with file and line for every claim about today's code, and nothing else is changed.

## Stop and report if

- the rules cannot be put in one order without changing a verdict
- something outside the scope must be touched

## Approach

Written 27 November 2026 from `main` at `32b2d46ab2`. Line numbers are that commit's. Numbers 0 to 32 are brief 244's rules, so the net's test names still match. One scratch measure, outside the repository (part 5): a recorder over the existing suites. Nothing in the repository was run or changed.

### 1. The shape

**What a rule is.** A function `rule(call) -> answer`, in the module that owns it. It reads only what it is handed. It imports nothing of `guard`.

**What it is handed: `call`, one `ToolCall` per hook call.** It is made by `guard.before_tool` and holds:

- `hook`: what the engine handed, with `args` as rules 2 and 3 leave them (today the rebinding of `kwargs` at `guard.py:1143` and `:1147`);
- `caller`: the guard's answers about who is calling (below);
- `books`: `None` until the entry that opens the records sets it;
- `opened`: the call's `ExitStack`. The two entries that open something for the rest of the call put it here: the one reading of a command (`actions.one_call`, `:1149`) and the records (`_books()`, `:1526`);
- `found`: what the gathering entries found, by name. Only the loop writes it, one name per entry. A later entry reads a name; an entry that reads a name not yet written raises `KeyError`. `_guarded` then answers its fallback's refusal, which no test of the net expects, so a rule moved above what it needs fails a test.

**What a rule may answer.** Five things, four of them already in today's code:

| Answer | Meaning | Today |
|---|---|---|
| `None` | no say; the next entry runs | most `if` that does not return |
| `Refuse(words)` | `{"action": "block", "message": words}` | 17 of the blocks in `:1135-1157` and `:1515-1673` |
| `Settle(answer)` | the call is decided with this exact hook answer: `None` is go, or a whole card (`approve`) | `:1536`, `:1552`, `:1562`, `:1628`, `:1634`, `:1668-1673` |
| `Reread(args)` | the arguments later entries read | `:1143`, `:1147` |
| a value, for an entry marked `keeps="name"` | put in `call.found["name"]`, `None` included | `unknown` `:1151`, `placed` `:1541`, `unread_card` `:1576`, `send` `:1587`, `unkept` `:1589`, `outside` `:1590`, `held` `:1601`, `asked` `:1615` |

"A card to add" is a value under `keeps`: cards are never answers, because they are joined into one at the end. Whatever else a rule answers is a programming error, raised, so it reaches `_guarded`'s fallback as any raise does today.

**The caller.** One object, `guard._CALLER`. Its methods call guard's own functions by name each time they are asked: `home()`, `folder()`, `agent()`, `task()`, `now()`, `stamp()`, `note(op, error)`, `unread()`, `books()`, `unattended()`, `approvals_off()`, `nobody_watching()`, `unwatched_for_check()`, `redactor()`, `shut_at_low()`, `thinks_on_plan()`. Three reasons:
1. Rule modules stop importing `guard`. That is what removes pairs 2 and 7 (part 3).
2. Every test that patches guard's private names still reaches every rule. 38 test files patch `guard` (`grep -rlE 'setattr\(guard, ' joybot-engine/tests`): `_home` 42 times, `_unattended` 40, `_approvals_off` 21, `_task` 12, `BrainStore` 12, `_thinks_on_plan` 9, `_now` 8.
3. Each is asked where it is asked today, not earlier. A lazy question cannot change an order of effects.

**What the loop is.** About 20 lines, in a new leaf module, `tool_rules.py`. It imports nothing of the package, so any rule module can import it without a cycle. `actions` cannot hold it: `actions` loads `folder`, `history` and `versions` at load time (scratch AST walk of top-level imports), and those must import the answer types:

```python
def run(rules, call):
    with ExitStack() as call.opened:
        for entry in rules:
            said = entry.rule(call)
            if isinstance(said, Refuse): return block(said.words)
            if isinstance(said, Settle): return said.answer
            if isinstance(said, Reread): call.hook = {**call.hook, "args": said.args}; continue
            if entry.keeps: call.found[entry.keeps] = said
            elif said is not None: raise TypeError(entry.name)
    raise RuntimeError("the list ends with an entry that settles")
```

The loop catches nothing. `_Unread` still leaves through the open records and `one_call`, in that order, and is mapped where it is today (`:1153-1154`), on `call.hook`, the arguments as 2 and 3 left them, which is what `kwargs` holds there today. `before_tool` keeps its two lines around the list: that mapping, and `_wall_forget` on a block (`:1155-1156`).

**The list as it would read** (`guard.TOOL_RULES`, 36 entries; "keeps" is the name it writes):

| # | Entry | Module · function | Answers | Today |
|---|---|---|---|---|
| 2 | one reading | `own_places.read_once` | Reread / Refuse `ARGS_UNREAD` | `:1142-1146` |
| 3 | as typed | `low.as_typed_call` | Reread | `:1147`, `:1220` |
| · | one reading of a command per call | `handed.one_call` (opened) | — | `:1149` |
| 4 | the launcher typed | `low.launcher_typed` | Refuse | `:1230` |
| 5 | the data folder told | `own_places.data_folder` | Refuse `NOT_CHECKED`; keeps `data` | `:1184-1186` |
| 6 | the Vault's files | `vault.call_refusal` | Refuse | `:1187-1193` |
| 7 | Joyfillia's own places | `own_places.call_verdict` | Refuse; keeps `unknown tool` | `:1194-1199` |
| 8 | a file sent to a chat | `sent_files.call_refusal` (opens its own records, as today) | Refuse | `:1202-1217` |
| · | the caller and their records | `guard._open_records` | sets `agent`, `books` (opened) | `:1525-1526` |
| 9 | a stopped Mission | `mission_books.stopped_refusal` | Refuse | `:1527-1528` |
| 10 | a Mission's Task does its own work | `mission_books.own_work_refusal` | Refuse | `:1529-1530` |
| 11 | a Mission's own Budget | `mission_books.budget_refusal` | Refuse | `:1531-1533` |
| 11b | records unread | `mission_books.unread_records` | Settle go for `kanban_complete/block` in a Task; raise `_Unread` | `:1534-1537` |
| 12 | the Budgets | `budget.call_refusal` | Refuse | `:1538-1540` |
| 13 | every Workspace's notes and skills | `own_places.workspaces` | Refuse; keeps `placed` (13's card, else 7's) | `:1541-1544` |
| 14 | a plugin's action | `guard._plugin_use` (the judge is `plugin_door.judge`) | Settle | `:1546-1552` |
| 15 | a plugin's page | `plugin_shelf.preview_rule` | Refuse | `:1553-1557` |
| 16 | read only | `access.reads_only` | Refuse | `:1558-1559` |
| 17 | a plugin's install | `guard._plugin_install` (the judge is `plugin_shelf.ask_install`) | Settle | `:1560-1562` |
| 18 | a plugin's check | `plugin_shelf.check_rule` | Refuse | `:1563-1567` |
| 19 | tools off at Low | `low.tools_off` | Refuse | `:1568-1570` |
| 20 | written files unchecked at Low | `low.lint_unwrapped` | Refuse | `:1571-1572` |
| 21 | read the command | `handed.read_call` (`actions.cannot_read`, `here`) | keeps `reading` | `:1575-1577` |
| 22 | a program switched off | `plan.switched_off_refusal` | Refuse | `:1578-1581` |
| 23a | the hidden history's look | `history_watch.look_rule` | Refuse `COULD_NOT_CHECK` | `:1584`, `:1985` |
| 23b | the worker's wall | `worker_wall.before_rule` | Refuse `COULD_NOT_CHECK` | `:1584`, `:1862` |
| 24 | what is sent outside | `outside.sent` | keeps `sent` | `:1587` |
| 25 | earlier versions | `versions.keep_rule` | None (never stops) | `:1588`, `:998` |
| 26 | the unsaved work | `history.keep_rule` | keeps `unkept` | `:1589`, `:1027` |
| 27 | the folder's hold | `folder.hold_rule` | Refuse notes; keeps `outside` | `:1590-1599` |
| 28 | Joyfillia's settings, Low off | `folder.held_rule` | keeps `held` | `:1601` |
| 28b | the folder's card | `guard._folder_card` | keeps `folder card` | `:1602-1614` |
| 29 | the rule checks | `guard._rule_checks` over `RULES`: `actions.check`, `apps.check`, `loops.check` | Refuse; keeps `asked` | `:1615-1617`, `:1477` |
| 29b | one card: 29's card joined with 26's, then the send under it | `guard._one_card` | keeps `card` | `:1618-1622` |
| 30 | a hand-off | `guard._handoff` (the count is `books.open_handoff`, the rule `handoff`) | Settle go / Refuse `TWO_RUNNING`; keeps `handoff card` | `:1623-1636` |
| 31-32 | who would answer; the card | `guard._ask` | Settle | `:1637-1673` |

Rule 0 (`hand_back`, `:1160`) is the other hook, not an entry. Rule 1 (`_guarded`, `:2246`) is the frame around both hooks. Neither changes.

**What stays in guard, and why.** The guard keeps asking: the records opened for a hook, the rule checks' own small list (`RULES`; tests replace it 14 times), the request put on the list, the memory the after-hooks read (`_ASKED` `:181`, `_HANDED` `:184`, `_PLUGIN_ASKED` `:187`, read in `after_tool` `:1803` and `after_answer` `:1784`), and the Loop's "refused unwatched" note. These entries are 14, 17, 28b, 29, 29b, 30 and 31-32. Every other entry is judging, and judging moves to its owner. Two places where I differ from brief 244's owners:
- **Rule 10 goes to `mission_books`, not `missions`.** It reads `MissionBooks.mission_of`, and `missions` is a leaf that `mission_books` imports.
- **Rule 31 stays in guard, not `outside`.** It writes `_ASKED` and calls `loops.note_refused`, and `loops` imports `outside`.

**The fallback reads the same list.** `_tool_fallback` (`:2176`) runs rules 3 to 8 again, without 2, and outside `one_call`. That becomes `run(FALLBACK_RULES)`: the entries 3 and 4 to 8 of `TOOL_RULES`, taken from the list by name, so the two roads cannot drift apart. The late path keeps only 3 and 4 (`:2182-2186`).

### 2. What is not one rule in order, and how each is kept

- **Rules that only gather and are asked later** (7's unknown tool, 13's card, 21's reading, 24's send, 26's card, 27's place, 28's hold). Each gathering entry runs where its line runs today, so its reads, effects and possible raises come in the same order. Only the reading of its result moves, to a named slot. `placed or unknown_tool` (`:1544`) moves into 13 as it is. The two readings of the folder when the command is read in part (`:1590-1595`), the swap for `placed` (`:1596-1597`) and the notes refusal (`:1598-1599`) move together into 27, line for line.
- **Rules that return early for one tool** (14, 17; 15, 18, 19, 20 refuse for one tool). Each tests its own tool first and answers `None` for any other, which is what the `if` does today. Since 14 settles before 16, a read-only Agent's plugin action keeps the door's words (net: `test_order_14_before_16`).
- **The store opening in the middle.** It is an entry (`_open_records`) at today's place, after 8 and before 9. `agent` is asked first, then the store, as at `:1525-1526`. Rule 8 keeps its own open of the records (`:1209`), as today: one open instead of two would change what a busy store answers there.
- **The look before the save.** 23a, 23b, 24, 25, 26 keep today's order. The look (23a) puts out of action whatever a hidden history would run before the hidden save (26) runs git in that folder. The short-circuit `not look or not wall` (`:1584`) becomes two entries: when 23a refuses, 23b never runs, the same as the `or`.
- **Effects before refusals.** 25 and 26 keep versions and hidden saves even for a call that 27 or 29 then refuse. That is today's effect, kept by order, and pinned by a new test (part 4, slice 0).
- **Two readings of the hand-off.** `handoff(...)` is called at `:1578` and again at `:1626`. Both stay, in 22 and 30.
- **A line that is dead today.** `books is not None` at `:1553` is always true by then: `:1534-1537` returned or raised. It is kept as written. It is not a fix to make here.

**Where order could have changed, and why it does not.** One place. 28b builds the folder's card from `held` and `sent` (`:1602-1614`) before 29 runs, and 29b joins 29's card with 26's (`:1618-1622`). Moving 28b after 29 looks harmless, since both only call `explained()`, `headline()`, `summary()` and `Send(...)` on dataclasses (`folder.py:346-347`, `own_places.py:312`, `own_places.py:3363-3364`, `outside.py:41-42`), with no input or output, no store and no clock. But a raise in 28b would then come after 29's refusal instead of before it. So I keep 28b at its place, and **nothing is reordered**. The stop condition "the rules cannot be put in one order without changing a verdict" does not arise.

### 3. The ten circular imports, pair by pair

Found again, the same ten, with a scratch AST walk of `addon/joybot/*.py`. For each, the side that defers its import today is the side that changes. No deferred import stays.

1. **`actions` ↔ `handed`.** `handed.py:1914` defers only to read `actions.DELETE_WORDS` (`actions.py:380`). `DELETE_WORDS` moves to `handed`, which reads commands; `actions` keeps `DELETE_WORDS = handed.DELETE_WORDS` (a constant, which no test patches).
2. **`apps` ↔ `guard`.** `apps.py:690` asks `guard._nobody_watching()`; `apps.py:734-739` asks `guard._books()` and `guard._agent()`. `apps.check` gets them from `call.caller`: `actions.Call` (`actions.py:68`) gains one field, `caller`, which `guard._rule_checks` fills. `apps.sends` gets the caller as an argument from 24 (pair 3).
3. **`apps` ↔ `outside`.** `outside.py:548-550` defers to call `apps.sends` for a connector's tool. Only guard calls `outside.classify` (`guard.py:1587`; grep of the add-on). `classify` gains a keyword `connectors`, the function that judges a connector's call. Guard's entry 24 hands it `apps.sends` bound to the caller. `outside` no longer imports `apps`.
4. **`books` ↔ `online`.** `books.py:191` and `:202` (inside `credits_middleware`) defer to `online.check_model_call`, `CREDITS_UNCHECKED` and `is_credits_address`; `online.py:1818` defers to `Books`. `credits_middleware` is the model call on credits, `online`'s subject, so it moves to `online`, and `online` imports `Books` at load. `books` then imports nothing of `online`. `guard.py:26` imports it from `online`. That is safe: `online` imports nothing of the package at load except what this adds, and `books` loads only `store`. Five test calls change their target (`test_books.py` 3, `test_online_credits.py` 2).
5. **`folder` ↔ `handed`.** `handed.py:962` defers to `folder._network` and `folder._network_link_on_the_way` (`folder.py:1658`, `:1672`). Both read Windows path spellings and links, nothing of the hold. They move to `paths.py`, the path module of brief 237a, which loads only `system`. No alias is left in `folder`. `test_folder.py:1403` patches `folder._network`; with an alias, that patch would stop reaching `handed`'s use without a sound. So its target becomes `paths`.
6. **`folder` ↔ `online`.** `online.py:1592` defers to `folder._spelled` (`folder.py:79`). It moves to `paths` too; `folder` and `online` both import it from there.
7. **`guard` ↔ `loops`.** `loops.py:172` and `:187` ask `guard._redactor()`; `loops.py:199-202` ask `guard._unattended()` and `guard._approvals_off()`. All three come from `call.caller` (pair 2's field). `_loop_card` gets the redactor as an argument from `_agent_job`, which has the call.
8. **`online` ↔ `plan`.** `online.py:1239` defers to `plan.PROGRAMS` (`plan.py:27-28`: `CODEX, CLAUDE = "codex", "claude"`). The three names move to `handoff.py`, a leaf that already reads hand-offs to those programs (it spells `"codex"` at `handoff.py:126`). `plan` keeps them as constant aliases; no test patches them (grep).
9. **`online` ↔ `signing`.** `signing.py:96` needs `online` at load (`KEYS_ENV` `:104`, `handed_keys_text` `:183`, `Problem` `:184`). `online.py:1285` defers to `signing.check`, `NOTICE` and `Refused` in `read_notice` (`:1280-1304`). Reading the notice is checking a signed text. `read_notice` and its once-an-hour wrapper `refresh_notices` (`online.py:1327-1357`) move to `signing`, which already imports `online`, and `__init__.py:145` calls `signing`. The most test churn of the ten: 14 calls in `test_online_notices.py` change their target. If that is too much for its worth, this pair is the one to leave, with its deferred import and a line in known issues.
10. **`plugin_door` ↔ `plugin_shelf`.** The door imports the shelf at load (`plugin_door.py:48-49`). The shelf defers five times:
    - `visible` (`plugin_shelf.py:2076`): the door only re-exports it from `shown` (`plugin_door.py:47`), so the shelf imports `shown`.
    - `_workspace_id` (`:1511`, `:1540`; `plugin_door.py:203`): moves to the shelf with `_WORKSPACE` (`plugin_door.py:120`). The door imports it, as it imports `_word` and `_checkout` today.
    - `frame` (`:1794`; `plugin_door.py:437`): moves to the shelf with `_escaped` (`:374`) and `FRAME_SAYS`, `FRAME_OPEN` and `FRAME_CLOSE` (`:105-107`), because it frames by `checked_id`, the shelf's. The door imports them.
    - `plugin_shelf.check` (`:1910-1917`, the `plugin_check` tool) runs the door's own draft box (`Door`, `Stamp`, `PAUSED`, `NoAnswer`). It moves to `plugin_door`, and `__init__.py:367` calls `plugin_door.check`. No test calls `plugin_shelf.check` (grep).

The package's own `__init__` ↔ `guard` (`guard.py:242`) is not one of the ten, and it stays.

**A test that keeps them gone** (slice 9): an AST walk like the one above, in a new test file, asserting no pair of add-on modules imports each other, at load time or inside a function.

### 4. The slices

Each slice: the add-on's `VERSION` raised, the net (`test_guard_hooks.py`) and the slice's own suites green, and the trace of part 5 equal to `main`'s.

**Two rules for every slice:**
- **Moving a name a test patches.** The patch's target changes to the new owner; its assertion never does. No alias of a moved function is left in `guard`, so a missed patch fails with `AttributeError` (monkeypatch's default) instead of patching a dead name. Module aliases that tests reach through (`guard.folder_rules` 65 times, `guard.teams` 8, `guard.loops` 8) stay: patching them patches the module itself.
- **Changing an existing test's patch target** needs that test file in the slice's brief. That is a scope decision for the orchestrator; I list the counts so it can be made.

| Slice | Moves | Files | Covered by | Not covered by the net (244's Report) → added first |
|---|---|---|---|---|
| 0. Tests first | nothing in the add-on | new `test_guard_rule_order.py`; the recorder `tests/trace_guard.py` (a plugin, run only with `-p`) | — | (a) through the hooks, the cards 244 did not write: 21's "cannot read" (a line over `actions.MOST_READ`), 14's go and card with a first-set plugin (installed by `register`), 17's card if a first-set folder can be staged with public calls, 29's delete card if a call that asks is found; (b) the order pairs 244 lacks: 8/9, 20/21 (Windows), 21/22, 22/23, 23/26 (a history that would run a program is put out of action before the hidden save: a scratch swap of 23a and 26 must fail it), 25/27 (a write the notes refuse still kept its earlier version), 26/29 (one card names both), 29/30. Where no call can tell a pair, it is listed as commuting, with why |
| 1. The loop and the list, in guard | `tool_rules.py` (new, leaf); `before_tool` and `_before_tool` become `run(TOOL_RULES, call)`; every entry is a named function **still in guard**, bodies moved line for line, and each entry calls today's helpers by their guard names; `_tool_fallback` runs `FALLBACK_RULES`. Here 5-8 stay one entry, today's `_own_places`, because a test patches it (`test_guard_fails_closed.py:351`); they split in slice 3 | `tool_rules.py`, `guard.py` | the whole guard suite, unchanged; the trace | Rules 1, 3, 5, 20's refusal, 23's two, 26's card and 30's uncountable hand-off are reached through guard's private seams. This slice keeps those seams, and they are patched by `test_guard_fails_closed.py`, `test_low.py`, `test_guard_from_outside.py`, `test_history_watch.py`, `test_worker_wall.py`, `test_guard_actions.py` and `test_handoff.py`. Those suites run unchanged, and the trace compares every answer they get. One seam cannot survive: `setattr(guard, "_before_tool", …)` (`test_low.py:255`, `:348`) stands for "everything after Joyfillia's own places". Its target becomes the records' entry, with a stand-in that answers `Settle(None)`; what it records and asserts stays. Then the pin test: `[e.name for e in guard.TOOL_RULES]` equals the names in order, and so do the fallback's two lists |
| 2. The caller | `_CALLER`; `actions.Call.caller` | `guard.py`, `actions.py` | as 1 | none new |
| 3. Own places (2-8) | 2, 5, 7 → `own_places`; 3, 4 → `low`; 6 → `vault`; 8 → `sent_files` | those 5 and `guard.py` | the net's 0, 4, 6, 7, 8 and their order pairs; `test_guard_from_outside.py`, `test_sent_files.py`, `test_vault*.py` | 3 alone, 5 (unreachable): characterization through today's private seams, written before the move and deleted after (`_as_typed` with a rewritten command; `_own_places` with `brain_root` raising). Patch targets: `_own_places` 1 |
| 4. A Mission's Task (9-11b) | `_STOPPED`, `_stopped_mission`, `_missions_task`, `_mission_budget_refusal`, `_note_held_back`, `_FINISHING`, the three sentences → `mission_books`; `_turn_fallback` and `_tool_unread` read `mission_books.STOPPED` | `mission_books.py`, `guard.py` | the net's 9-11 and their order pairs; `test_mission_guard.py`, `test_mission_budget.py` | patch targets: `_stopped_mission` 5, `_STOPPED` 5, `_missions_task` 6, `_mission_budget_refusal` 4 |
| 5. The Budgets (12) | `_REACHED`, `_reached_now`, `budget_block`, `_remembered` → `budget`; the model calls not yet written are added by `caller.spent(books, day)` | `budget.py`, `guard.py` | the net's 12, 11/12, 12/13; `test_guard.py`, `test_budget.py` | patch targets: `_REACHED` 18, `_reached_now` 1, `budget_block` 1. The largest |
| 6. Workspaces, read only, one tool each (13, 15, 16, 18-20) | 13 → `own_places`; `READERS` and 16 → `access`, with the plugins' list tool's name moved into `access` (`plugin_door.LIST_TOOL = access.LIST_TOOL`), since `plugin_door` imports `access`; 15, 18 → `plugin_shelf`; 19, 20 → `low` (asking `caller.shut_at_low`) | those and `guard.py` | the net's 13-20 and pairs | 20's refusal: a characterization with `wrap_lint` returning False (already patched once by a test); Windows run for 19, 20 |
| 7. What the call does (21-28) | 21 → `handed`; 22 → `plan`; 23a → `history_watch`; 23b → `worker_wall`; 24 → `outside`; 25 → `versions`; 26 with `_keep_versions_of`, `_note_left_out` and their memories → `history`; 27, 28, `_outside_workspace`, `_work_base`, `_resolver`, `_low_off` → `folder` | 8 modules and `guard.py` | the net's 21-28 and pairs; `test_folder*.py`, `test_history_watch.py`, `test_worker_wall.py`, `test_team_hold.py`, `test_session_hold.py`, `test_handoff.py` | 23's "could not look", 26's "not kept": already patched through `history.UNSAVED_SECONDS` (13) and the wall's tests, unchanged. Patch targets: `_outside_workspace` 2, `_wall_before` 2, `_switched_off` 1, `classify` 1, `handoff` 2, `_LEFT_OUT_NOTED` 2, `_BUDGET_NOTED` 1. Split in two if review wants (21-24, 25-28) |
| 8. The cycles that touch the guard (2, 3, 7) | as part 3 | `apps.py`, `outside.py`, `loops.py`, `guard.py` | `test_apps_guard.py`, `test_loops.py`, the net's 29 | `apps.sends` with the store busy: characterization first |
| 9. The other seven cycles | as part 3, one commit each, and the cycle test | `actions`, `handed`, `books`, `online`, `folder`, `paths`, `plan`, `handoff`, `signing`, `plugin_door`, `plugin_shelf`, `__init__` | each module's own suite; the add-on's whole run once | none in the guard's road; the whole run's import of every module |

The order: 0 before anything; 1 and 2 before 3-8; 3-7 in any order; 8 after 2; 9 at any time, since it does not touch the hook. Slices 3 to 7 are the ones a reviewer reads with `git diff --color-moved`: bodies move, nothing in them is rewritten.

**A dropped or reordered rule fails a test**, three ways:
1. the pin test (slice 1), which reads the list;
2. the order pairs through the hooks (244's 17 and slice 0's), which read behaviour;
3. one scratch check, run at slices 1, 7 and 9 and reported. Take each entry out of `TOOL_RULES` in turn (36 runs), then swap each neighbouring pair (35 runs), and run the net without the pin test (about 10 s each on Linux; brief 244's Report). Every deletion must fail a test. A swap that fails nothing is either a pair named as commuting in slice 0, or a new test.

### 5. The proof of "behaviour unchanged" beyond the tests

**The recorder.** A pytest plugin (`-p trace_guard`). When the first test sets up, it wraps `guard.before_tool` (also `CALLBACKS["pre_tool_call"]`), `hand_back` and the fallback, and writes one line per answer: the test's id, the call's place in that test, the tool, the arguments, the answer. It masks the per-run temporary folder and 32-hex ids. The slice adds the store's after-effects to each line: requests by state, hand-offs, versions and hidden saves. The same run, on `main` and on the slice, from the 33 test files that call `before_tool` or `pre_tool_call` (grep); then a line-by-line diff. Nothing is patched beyond the wrap. The wrap sits outside the code that moves, so it is the same on both sides.

**Measured here, as a scratch prototype** (`/tmp`, not committed; Python 3.14.7):
- 4,167 tests, 291 s wall time.
- 5,808 answers recorded: 5,589 from the judge, 215 from `hand_back`, 4 from direct fallback calls.
- 78 failed and 39 errors, all in Linux's known baseline (`test_vault*.py` 110, `test_folder_history.py` 2, `test_team_hold.py` 2, `test_guard_fails_closed.py`, `test_handed.py`, `test_tool_lines.py` 1 each).
- Two runs of the same code (291 s and 307 s): the same 5,808 lines in the same order, and the same 117 failures and errors. 18 lines differ, in 13 tests. None is a verdict. All 18 are masking gaps of three kinds: a Session's copy named with 8 random hex digits (`session-95b3f0e1`, 11 lines, `test_session_hold.py`); a free port (2, `test_live.py`); and the run's temporary folder where the mask could not see it (5: split by a backslash and a new line, `test_guard_from_outside.py`, or inside a base64 command, `test_low.py`). The slice's recorder fixes them with a fixed `--basetemp` and two more masks (`session-[0-9a-f]{8}`, the port). Not proved: I did not make a third run with those fixes.

**What it costs:** about 5 minutes of the sandbox per side, so about 10 minutes a slice, ten slices, about 100 minutes in all. Plus the mutation check of part 4 at three slices: about 71 runs of 10 s each time, about 12 minutes. Windows: the orchestrator's run of the net and of the Low, Vault and folder suites per slice that touches them (3, 6, 7 and 9).

**What it cannot show:** a call no suite makes; Windows-only paths on Linux; the four direct fallback calls are recorded, but a fallback reached through `_guarded` is not (the wrap is inside it). The slice's recorder also wraps `_guarded("pre_tool_call")`'s answer, which closes that last one.

### 6. Risks, most serious first

1. **A test seam that goes quiet.** A test patches a guard name the new code no longer calls through. The test still passes and checks nothing. This is the one that gives false comfort. Guard: the caller asks guard's names at call time; no function alias is left for a moved name; each slice greps its moved names in `tests/`. One quiet patch exists today: `setattr(guard, "settings", …, raising=False)` (`test_plan_board_task.py:465`) sets a name guard never had. It looks like a stash the test reads back, not a seam. To confirm in slice 1, not fix.
2. **The two opened scopes.** If `one_call` or the records open or close at a different point, a cached reading of a command or the store's busy state answers differently. Guard: both are entries at today's place, closed by the loop's `ExitStack` in today's order; the trace compares every answer.
3. **A raise that now lands elsewhere.** Today a raise in any rule leaves through `_guarded` (`:2246`) to `_tool_fallback`, and `_Unread` is caught at `:1153`. The loop catches nothing, and `before_tool` keeps its `except`. Fallback answers are in the trace.
4. **Import order.** Removing cycles changes which module loads first. Modules with effects at load: `guard.py:206-209` (`STARTED_AT` on `sys`), the door's key on `sys` (`plugin_door.py:112`), `wrap_lint` at register. Guard: the net's register test, and `register` answers compared in the trace (slice 9).
5. **Windows-only rules** run only on Windows: 19, 20, 28's Low off, the Vault's spellings, and the network paths of pair 5. Slices 3, 6, 7 and 9 wait for the orchestrator's Windows run.
6. **Noise in the trace.** Clock-bound tests can differ between runs: `test_actions.py`'s recheck (known issues), and 7 tests of `test_team_api.py` that come and go (brief 244's Report). Only tests that pass on both sides are compared; a difference in a test known to flake is rerun once, then reported.

**I would stop if:**
- a trace differs and normalising does not explain it;
- a slice needs an existing test's assertion changed, not only its patch target;
- a cycle can only be broken by changing a signature the engine calls (`register`, the hooks, `low_terminal`, `board_call_refusal`, `session_call_refusal`);
- an entry cannot be written without reordering a call that reads, writes or can raise.

### 7. The lint count

Measured with the project's linter, `ruff 0.15.22`: `ruff check --isolated --select C901,BLE001 --config lint.mccabe.max-complexity=25`.

| | Today | After slice 7 |
|---|---|---|
| `guard.py`: functions over complexity 25 | 1 (`_before_tool`, 38, `:1515`) | 0. The largest left are measured today at 11 (`_before_turn_rules`, `_plugin_use`). My estimates for the new ones: `_ask` (31-32) about 10, the loop about 6 |
| `guard.py`: catch-everything handlers | 67 | 48. 19 move with their rules: `mission_books` 3, `budget` 0, `own_places` 4, `folder` 5, `history` 3, `versions` 1, `history_watch` 1, `worker_wall` 2. None is removed or added |
| The 13 files of the daily measure (27 November) | 183 (reproduced) | 176: one function fewer over 25, and 6 handlers that move to `mission_books`, `versions` and `worker_wall` leave the 13 files without being fixed |
| The whole add-on | 373 handlers, 16 over 25: 389 (the daily note gave 386 at 10:00) | 373, 15 |

The honest gain is one function over 25 and a page whose order can be read. The handlers only move. **For the Owner:** the 13 files should gain `mission_books`, `versions`, `worker_wall` and `tool_rules`, so the measure follows the rules and not their old file.

**Seen while reading; to decide, not fixed here:**
- The fallback judges the Vault's rule (6) on the arguments as handed, not as one reading leaves them (`:2187`; the fallback never calls `one_reading`). Rule 7 applies `one_reading` itself (`own_places.py:1137`). Whether 6 can differ there needs a test.
- 14, 17 and 31 each put a request on the list with their own copy of the same code (`:1653-1665`, `:1700-1713`, `:1744-1752`). Once they are entries, one function could serve them. That is a change of code, so not here.

## Report

1. **Whether test churn is acceptable.** Slices 3 to 9 change the call or patch target of about 75 existing test lines; no assertion changes. That puts existing tests in the build's scope. It is the orchestrator's call, and the counts are in part 4.
2. **The trace's masks.** Two runs of today's code differ only by masking gaps I explained, but I did not prove them gone with a third run. Until that run is clean, the recorder is not yet the proof.
3. **Slice 0's order tests.** I have not checked that a call through the public hooks can tell 23 from 26 (the look before the hidden save) or 25 from 27. If none can, those pairs rest on the pin test and the mutation check alone.
4. **Pair 9 (`online` ↔ `signing`)** costs the most test churn for the least security; leaving it deferred, with a line in known issues, may be the better trade.
5. **Not run:** no Windows (rules 19, 20, 28's Low off); no add-on code changed, and none of the slices tried. The skill `agent-skills:planning-and-task-breakdown` is not installed in this sandbox: the slicing follows `CLAUDE.md`'s rules instead.

## Verification