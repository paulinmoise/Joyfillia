# The code standard

How Joyfillia's own code is written, so that each change makes the next one easier. It covers the screens (`apps/desktop/src/plugins/joybot/`), Joyfillia's part of the main process (`apps/desktop/electron/`) and the add-on (`joybot-engine/`). The engine's own code is not judged here and is never edited.

It was written on 14 December 2026 after the whole of our code was inspected: 209 screen files (35,995 lines), 49 main-process files (14,235 lines), 78 add-on files (58,247 lines) and their tests. The two inspections, with every count and line number, are briefs [316](../process/briefs/316-inspection-of-the-apps-own-code.md) and [317](../process/briefs/317-inspection-of-the-add-ons-code.md). Every rule below names a file that already does it right: the standard is the best habit of this code, made the only habit.

A builder reads parts 1 to 4 before changing code. A reviewer checks a diff against part 3 and says, rule by rule, which were broken. Part 5 is the debt: where today's code does not meet the standard, in the order it is paid.

## 1. Two questions on every change

1. Does it solve today's problem?
2. Does it make the next change easier or harder?

A change that answers the first and fails the second is a tactical shortcut. It is allowed only when urgency justifies it, and then it is written in [known issues](../process/known-issues.md) with who owns it and when it is revisited. Three signs that a change is tactical:

- **A second home for a rule.** The same decision now lives in two modules. They will drift: the answer type of the setting door was written four times and one copy already lacks a value.
- **A special case added to a chain.** A new `if` in a long function, instead of a new entry in a list of rules.
- **A caller that reaches inside.** Code that reads another module's private names, or that reads a source file as text to test it.

## 2. How the code is put together

**One rule, one module.** Every rule has one owner, and the owner's first comment says which rule it owns and who calls it. Before writing, name the owner. If none exists, make it; if two exist, the job starts by joining them.

**Deep modules.** A module offers a small set of public names and hides the rest. A function that only passes its arguments on is not worth a name. A file that needs its private names read by others has the wrong public names.

**Decide apart from doing.** A decision is a pure function: it takes what it needs as arguments and answers. Reading the disk, the clock, the network and the screen is done by the caller and handed in. This is what makes a rule testable without a mock.

**The roads.** There is one road for each crossing, and nothing goes round it:

| Crossing | The one road |
|---|---|
| A screen to the add-on | `<feature>/api.ts`, which calls `call()` in `brain/api.ts` and turns the answer into the screen's shape |
| A screen to the engine | `hermes.tsx`, and only it calls `host.request` and `host.composer` |
| A screen to the main process | one module per bridge call names `window.hermesDesktop` |
| The window to the engine's routes | `api-door.ts`, a list of what is allowed |
| The window to the engine's socket | `socket-door.ts` and `socket-relay.ts` |
| A looser setting | `setting-door.ts` with `asking-level.ts` |
| An Approval's answer | `approval-door.ts` and Joyfillia's own window |
| A person's press | `real-press.ts` |
| The add-on's stored data | `store.py`, and each table's SQL only in the module that owns the table |
| An Agent's tool call | `guard.py`, as one entry in its list of rules |
| Where a path leads | `paths.py` |
| Text shown to a person | `shown.py` in the add-on; `i18n/en/<area>.ts` and `*-words.ts` in the app |
| A call to the online service | `online.py` |

**The engine stays whole.** Our code in an engine file is a marked call into our own module (`// JOYBOT:` and why), never logic. An engine part that is not published for add-ons is imported inside a `try`, has a row in [foundations](foundations.md), and is on a list that a test holds.

## 3. The rules

Each can be checked by a person reading a diff or by a tool. "Example" is the file to copy.

### Every module

| # | Rule | Example |
|---|---|---|
| 1 | The first comment or docstring names the one rule the module owns and who calls it | `asking-level.ts`, `apps_found.py` |
| 2 | A rule that exists is used, not written again. A second implementation is refused in review | `signing.py`, `real-press.ts` |
| 3 | No other module's private name is read (`_name` in the add-on, a non-exported name reached by a text read in the app) | `test_guard_hooks.py` |
| 4 | A new file stays under 600 lines and a new function under 80. An older one shrinks when it is touched; it never grows | `asking-level.ts`, `budget.py` |
| 5 | Clock, platform and input or output are handed in as arguments | `work-folders.ts` (`createWorkFolders`), `inbox_api.py` (`make_router`) |
| 6 | No leftover: no debug print, no commented-out code, no TODO without a known-issues entry | |

### Trust boundaries

Text from an Agent, a tool, a file, a web page, the online service or the app's own window is data from a stranger.

| # | Rule | Example |
|---|---|---|
| 7 | A trust decision is an exported pure function over unknown input, with its own tests | `api-door.ts` (`apiDoorAnswer`), `actions.py` (`check`) |
| 8 | A door fails closed: what it cannot read, it refuses, with one fixed sentence | `api-door.ts`, `socket-relay.ts` |
| 9 | What a door allows is a table of data with one checker per entry, not a chain of `if` | `socket-door.ts` (`SOCKET_DOOR_PARAMS`) |
| 10 | Every new handler, route or command checks who calls it, through the shared check | `setting-door.ts` |
| 11 | A guard rule is one entry of the guard's list, given the call, answering ask, refuse or nothing. No new branch in `_before_tool` | `actions.py` |
| 12 | A route bounds every value it takes (type, range, length); a refusal from the domain is mapped to its answer in one place | `plugin_api.py` (`Query(...)`, `_refusals`) |
| 13 | An answer from the add-on is read as unknown and parsed in that feature's `api.ts` | `brain/api.ts` |
| 14 | Where a path leads, and whether it is a link, is asked of the one owner; never a comparison of text | `paths.py`, `system.py` (`is_link`) |
| 15 | A command line is read by the one command reader | `handed.py` |
| 16 | Text from outside passes the one cleaner before a person sees it | `shown.py` (`visible`) |

### Errors, words and logs

| # | Rule | Example |
|---|---|---|
| 17 | Nothing raises into an Agent's turn. A failure is noted by its kind only | `store.py` (`note_problem`) |
| 18 | A caught error is followed by a note, a re-raise, or a comment that says what the person sees or why nothing is needed. Never a silent pass | `low.py:279`, `api-door.ts:578` |
| 19 | A log line is a fixed sentence with counts. Never a value, a path, a person's text or an error's message; never a whole traceback | `setting-door.ts`, `secretscan.py` |
| 20 | Every sentence a person reads is in a words file, never in a component or a rule | `i18n/en/`, `approval-words.ts` |

### Data and state

| # | Rule | Example |
|---|---|---|
| 21 | A change to a table is a new step at the end of the schema; an added column is a new-column step | `store.py` (`_SCHEMA`, `_NewColumn`) |
| 22 | A setting is read and written through the one accessor, with its key in the list of keys | `books.py` (`setting`, `set_setting`) |
| 23 | A change to a Memory goes through the function that also brings the notes up to date | `tidy.py` |
| 24 | A type that crosses from the window to the main process is defined once and imported on both sides | `agentName.ts`, listed in `tsconfig.electron.json` |
| 25 | State for the whole app is set by one keeper component, never by a component that happens to be on screen | `hermes.tsx` (`RosterKeeper`) |
| 26 | A page address, a poll interval or a shared constant is written once | `plugin.tsx`, `missions/watch.ts` |
| 27 | No `any`, `as unknown as`, `@ts-ignore` or `type: ignore` in new code. New main-process files pass strict types | `asking-level.ts` |
| 28 | A change under `joybot-engine/addon/joybot/` raises `VERSION` in the same commit | |

### Tests

| # | Rule | Example |
|---|---|---|
| 29 | The test is written first and fails without the behaviour | |
| 30 | A test goes through the public door of the module. A patch of a private name needs a comment that says why | `test_guard_hooks.py`, `asking-level.test.ts` |
| 31 | A test never reads a source file as text to prove a behaviour | |
| 32 | A test's name is a sentence of the behaviour; its file is named after the module, never after a review or a round | `test_store.py` |
| 33 | Many cases are a data file beside the test | `socket-door.window-sends.json` |
| 34 | A count that must only fall (private reads, silent catches, engine-private imports, long files) is held by a test that lists today's and refuses more | `test_import_cycles.py` |
| 35 | A test that runs only on Windows skips elsewhere with the reason | `test_vault_api.py` |

## 4. Before a change is called done

The builder answers in the brief's report, and the reviewer checks:

1. Which one module owns the rule that changed?
2. Which rules of part 3 does the diff touch, and does it keep each?
3. Did a count of part 5 rise? (It may only fall.)
4. The two questions of part 1, each in a sentence.
5. The checks of [JOYFILLIA.md](../../JOYFILLIA.md#checks) and, for anything on screen, a picture from the real app.

## 5. The debt, in the order it is paid

Where today's code does not meet the standard. Each is paid as its own brief of thin slices, or when a job touches the place. None is paid by a rewrite.

| # | The debt | Rule | The fix | Risk |
|---|---|---|---|---|
| 1 | Where a path leads has no single owner in the add-on: `paths.py` has no caller, a text comparison is used at 62 places, "is it a link" is answered four ways, and five places use a check that the oldest allowed Python lacks | 14 | Carry on with brief 237, caller by caller | High: every hold on a folder passes here |
| 2 | The guard's main function is a chain of about 20 special cases, 158 lines; its list of rules holds 3 | 11 | Carry on with brief 247: an ordered list of rules | High: the order is the behaviour |
| 3 | Joyfillia's wiring sits in the engine's main file (87 marks in 18,493 lines), so 16 test files check it by reading the file as text | 31, and the engine stays whole | One module of our own that the engine's file calls from a few marked lines | Medium: the order at start |
| 4 | A type that crosses the window's bridge is written four times; one copy has drifted | 24 | One shared type file | Low |
| 5 | The main process, the doors included, is compiled without strict types | 27 | A strict project over the files Joyfillia added | Low: errors to fix, nothing changes at run time |
| 6 | Other modules read the private names of the folder rules (248 reads), and three readers read a command line | 3, 15 | One command reader with public names | Medium |
| 7 | Two modules read a press and disagree on one paste key | 2 | The plugin box uses the one reading | Medium: security behaviour, tests on both sides |
| 8 | The sidebar's main function (701 lines) sets state for the whole app | 25, 4 | One keeper component | Low |
| 9 | The add-on's routes file holds 164 routes, the door's security and the loader | 4, 12 | The door's rules to the module that owns the key; routes to their own files | Medium for the door |
| 10 | About 85 imports of engine parts that are not published for add-ons, against five recorded | The engine stays whole | A test that lists today's, and the table in foundations made from it | None |
| 11 | Settings are written by hand from 11 modules; a Memory's change must remember the notes at 8 places | 22, 23 | One accessor; one function per change | Low |
| 12 | 42 silent catches in the add-on, 16 without a reason; three lines log a whole traceback | 18, 19 | A note by kind or a reason; a test holds the count | None |
| 13 | Helpers for unknown input are copied 14 times in the app; 96 calls trust the add-on's answer unread | 13 | One helper per side; parse in `api.ts` | Low |
| 14 | Stores, polls and page addresses are written by hand many times; the loader of the add-on is pasted about 10 times | 26 | One helper each | Low |
| 15 | 1,413 patches and about 690 reads of private names in the add-on's tests | 30 | Falls as debts 1, 2 and 6 give public doors | None |

## 6. How this standard is kept

- **In every brief.** A builder's brief points here; the report answers part 4.
- **In every review.** The reviewer names the rules a diff breaks. A broken rule of "Trust boundaries" blocks; others are should-fix unless the count of a debt rose.
- **By tools where a tool can.** The lint fence on the plugin's imports, the types, and the tests of rule 34. A rule that a tool can hold is moved to a tool.
- **By the measures.** The building process is measured in [docs/process/improve](../process/improve/README.md); the observer there reads which rules reviews find broken most, and proposes the next debt to pay.
- **It changes like code.** A rule is added, changed or dropped by a `Ruling:` in the [ledger](../decisions/ledger.md), with the file that shows it done right. A rule with no example in the code is not a rule yet.
