# 237: one path module: the approach, before any code

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It is the question every wall and every net of Joyfillia asks: "is this path inside that folder"
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main` (wave 24, `VERSION` 150)
- **Approach first:** yes, and **only** the approach. You write "Approach" and "Report" in this file and stop. No code, no test, no other file changes

## Goal

The Owner's direction of 27 November 2026 (the ledger, that day: read it first), item 4: **one path module. Every "is this path inside that folder" question goes through one function that follows links and handles letter case, long-path prefixes, shares, short names and `file:` forms. It replaces the separate helpers in `folder`, `handed`, `history`, `history_watch`, `files`, `plugin_shelf`, `stand`, `own_places` and `vault`. Behaviour may only get stricter.**

Today's problem: the same question is answered in nine places, each a little differently, and each review round finds a spelling one of them misses. The next change: with one owner, a new spelling is fixed once and a fuzz test (item 6) has one thing to aim at. Where the rule belongs: one new module of the add-on, which you name.

This job gives the orchestrator and the Owner a plan they can approve. The building comes after, as separate briefs you propose here.

## Read first

- "Rules for every thread" in `CLAUDE.md`; `JOYFILLIA.md`; `docs/GLOSSARY.md`
- The ledger's entry of 27 November 2026 and its rulings of 26 November (`docs/decisions/ledger.md`)
- `docs/engineering/threat-model.md` (which rows are a wall and which a net; Part 4)
- `docs/process/known-issues.md`: every entry that is a spelling of a path (the wave 19 list, the join of 219 and 230 on Windows, the two readings)
- In `joybot-engine/addon/joybot/`: `folder.py`, `handed.py`, `history.py`, `history_watch.py`, `files.py`, `plugin_shelf.py`, `stand.py`, `own_places.py`, `vault.py`, and `low.py` where it asks the same question; their tests in `joybot-engine/tests/`
- `apps/desktop/electron/` where the app asks the same question in TypeScript (`joyfillia-plugin-box.ts`, `plugin-files*.ts`): say whether it is in or out of this module's reach, and why

## In scope

"Approach" and "Report" in this file. Nothing else.

## Not in scope

Any code, test, or other document. The "Done when" check. The engine's folders (read only).

## Constraints

- Facts from the code, with file and line. Where you cannot tell, write "not known" and what would tell.
- Windows is where this runs. You are on Linux: mark every statement about Windows's behaviour as "read, not run", and list what the orchestrator must run on Windows before the plan is approved.
- No new dependency.
- Plain words and short sentences; the glossary's capital words; no other product named; the engine is "the engine".

## Threat note

A wrong answer of this function lets an Agent's action reach Joyfillia's own files, another Agent's home, the Vault or the Owner's files. Replacing nine helpers by one can also loosen a case that one of the nine caught and the new one does not. The plan must show how that is seen before it ships.

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:planning-and-task-breakdown`.

## Done when

"Approach" in this file holds all of:

1. **The inventory.** Every function in the add-on that answers "is this path inside that folder", or normalises a path to answer it: file, line, who calls it, and which of these it handles today: links (symlinks, junctions), letter case, `\\?\` and `\??\` prefixes, shares (`\\host\share`), short names (`PROGRA~1`), `file:` forms, `..` and blank parts, trailing dots and spaces, alternate data streams (`file::$DATA`), device names, drive-relative paths (`C:name`), forward and back slashes, a path that does not exist yet. One table. A count at the end.
2. **Where they disagree.** Each pair of helpers that would answer differently for the same input, with the input.
3. **The one function.** Its name, its module, its signature, what it returns when it cannot tell (it must refuse), whether it touches the file system (and what a file that changes between the question and the use means), and the exact order of its steps.
4. **"Only stricter", shown.** How each later brief proves that no input allowed before is refused wrongly in ordinary work and no input refused before is now allowed: which existing tests stay untouched, and what new test compares old and new answers over a generated set of spellings.
5. **The slices.** The order in which the nine modules move over, one brief each or grouped, each small enough to review and to run on Windows; which goes first and why; what the orchestrator runs on Windows for each.
6. **What it does not solve.** The roads of the threat model that stay a net after this, in one short list.
7. **Risks**, and the questions only the Owner can answer (five at most).

And "Report" (12 lines at most) with the two questions answered.

## Stop and report if

- the nine modules cannot share one function without changing what an ordinary action is allowed to do
- something outside the scope must be touched

## Approach

Written on 27 November 2026 from `main` at `4a866c3b77` (add-on `VERSION` 150), on Linux. Every statement about how Windows behaves is **read, not run**, unless it says "shown". "Shown on Linux" means a scratch probe in a temporary folder outside the repository, calling the helpers directly on this computer's real disk (Python 3.11); nothing in the repository was changed or run as a test.

### 1. The inventory

Marks: **Y** handled; **–** not handled; **W** only on Windows, through `os.path.normcase`, `normpath` or `realpath`; **c** the callers do it first; **look** it opens the place to answer (a share too: a lookup on the network); **text** it decides by the letters only.
Columns: **L** links and junctions · **C** letter case · **P** `\\?\`, `\??\`, `\\.\` prefixes · **S** shares (`\\host\share`) · **N** short names (`PROGRA~1`) · **F** `file:` forms · **D** `..` and blank parts · **T** trailing dots and spaces · **A** streams (`x::$DATA`) · **V** device names · **R** drive-relative `C:name` · **/** both slashes · **M** a path that is not there yet.

| # | Function | File:line | Called by | L | C | P | S | N | F | D | T | A | V | R | / | M |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `_spelled` | folder.py:79 | folder (inside, _below, in_history, workspace_of, _same_place); own_places.py:355, :473, :573, :734; online.py:1599 | – | W | Y | – | – | – | text | – | – | – | – | W | Y |
| 2 | `inside` | folder.py:87 | folder.py (18); guard.py:1013, :1046, :1051, :1054, :1058; actions.py:867, :1768, :1770, :1912-1917; cloud_pack.py:777-1021 (6); own_places.py:516, :523, :532, :688, :1628; vault.py:407 | as 1; the folder itself is inside |
| 3 | `_same_place` | folder.py:2116 | folder.py:321, :2036, :2255-2279; actions.py:1690; own_places.py:524, :3119 | as 1 |
| 4 | `long_form` | folder.py:181 | folder._belows:217; vault.py:391; own_places.py:489 | – | – | Y | look | Y (W) | – | text | – | – | – | – | W | Y (longest head that is there) |
| 5 | `_real` (cached per call by `_one_look`) | folder.py:1554 | folder.py (15); own_places.py:489, :506, :515, :516 | Y | – | kept | Y, text: never looked up | W | – | W text; links elsewhere | W | – | – | – | W | Y |
| 6 | `_network`, `_network_link_on_the_way` | folder.py:1658, :1672 | folder.py:1562, :1836; handed._on_network:959 (used at handed.py:972, :1052, :1056, :1088, :1281); apps.py; plugin_link.py | finds shares only: `\\h`, `//h`, `\\?\UNC\`, a drive letter mapped to a share, a link whose target is a share. Windows only. A share of this computer counts as another computer |
| 7 | `_resolved`, `_leads_to` | folder.py:1704, :1745 | folder.py:1789 (`_out_link_in`), :1836 (`_beyond`), :1862 (`_beyond_inside`), :1938 (`_link_below`) | Y (a dangling link by hand, 40 hops) | – | Y in link targets | refused | W | – | Y: `..` from where the part before leads | – | Y (kept on the name it reaches) | – | – | W | Y (tail as written) |
| 8 | `_below`, `_belows` | folder.py:208, :215 | in_notes, in_skills, _rewritten_out, _beyond_inside; own_places.py:527 | as 1, and N through `long_form` in `_belows` |
| 9 | `in_history`, `_history_name`, `_moved_histories`, `_history_at` | folder.py:112, :100, :252, :272 | folder's hold; library.py | as 1 for the path; for the `.git` name: C Y, T Y, A Y, N Y (`GIT~1`), shell patterns; a NUL is inside |
| 10 | `in_notes`, `in_skills`, `_names`, `_plain_name` | folder.py:220, :235, :161, :156 | own_places.py:526, :528; library.py | as 8 for the path; for the name: C Y, T Y, A Y, N Y (`BRAINN~1`), patterns; a NUL is in the skills |
| 11 | `workspace_of`, `held_to`, `session_copy` | folder.py:280, :290, :306 | folder.py; own_places.py:515; actions.py:1690; dashboard/plugin_api.py | through `inside`; `held_to` by `relpath` and `normcase`; `session_copy` by `_real` |
| 12 | `hermes_resolve` | folder.py:2141 | guard.py (5); actions.py; folder.py | the engine's own reading (`Path.resolve`): L Y, the rest as the engine's file tools do |
| 13 | `is_settings_file`, `_is_settings_folder` | folder.py:2246, :2272 | folder.py:2356, :2474 (the settings rule) | through `_same_place`; the file's name: C, T, A, N Y |
| 14 | `_whole` | handed.py:952 | handed.py (3) | makes a word whole: `~`, `/c/` drive, `normpath`; R as `os.path.join` |
| 15 | `_inside` | handed.py:1065 | handed.py:1052, :1098, :1298 | Y | W | – (a prefix never matches: not inside) | c (`_on_network` first) | W | – | W text; links elsewhere | W | – | – | c | W | Y; the folder itself is not inside |
| 16 | `_touched_file` | handed.py:1966 | handed.py (1) | – | W | – | – | – | – | text | – | – | – | – | Y (backslashes unescaped) | Y; a pattern or variable counts as touched |
| 17 | `_folder` | history.py:206 | history.py (every public call) | `Path.resolve` of a Workspace's folder |
| 18 | `leads_outside` | history.py:333 | history.py:379, :1489, :1692; history_copies.py:357, :633 | Y (per part, `realpath` against `abspath`) | W | – | look | W | – | names git lists, split on `/` | W | – | – | – | `/` only | stops at the first missing part |
| 19 | `_through_link_out` | history.py:349 | history.py (2) | Y; what cannot be told leads out | W | – | look | W | – | – | – | – | – | – | `/` only | Y |
| 20 | `_within` | history.py:1302 | history.py:1295-1299 | c (callers pass `realpath`) | W | – | – | – | – | **none**: shown on Linux, `ws/../out/x` is inside | – | – | – | – | – | Y |
| 21 | `_same` | history.py:1335 | history.py (name comparisons) | – | W | – | – | – | – | – | – | – | – | – | Y | Y |
| 22 | `_real`, `_within`, `_plain` | history_watch.py:117, :121, :127 | history_watch.py:200-878 (17 uses), on paths it walked and on `gitdir:` text an Agent can write | Y | W | kept | look | W | – | W text; links elsewhere | W | – | – | – | W | Y |
| 23 | `under` (inline), the `.git` prefix | history_watch.py:708-712, :725-726 | taken_in | – | W | – | – | – | – | `abspath` text | – | – | – | – | W | Y |
| 24 | `_inside` | files.py:29 | files.py:70, :93, from dashboard/plugin_api.py:563-595 (the Owner's screens) | Y (`Path.resolve`) | W (`Path` equality) | refused (whole path) | refused | W | – (`file:` is a name) | Y after links | W | – | – | refused or outside | Y | Y; the folder itself and a whole path refused; blanks trimmed |
| 25 | `folder_in` | plugin_shelf.py:625 | plugin_shelf.py:1835; dashboard/plugin_api.py:2824 | as 24, and a drive refused |
| 26 | `_may_take` (inline holder) | plugin_shelf.py:958-966 | install from a Workspace | `Path.resolve`, `in parents` |
| 27 | `copy`, `fetch_place` (inline) | plugin_shelf.py:1428, :1476 | the shelf | `resolve().parent ==`, no link at the folder |
| 28 | `_landed`, `_take_out_half_made` | plugin_shelf.py:731, :748 | `_move_in` | the handle's final path and `realpath` equal the meant place, `normcase` |
| 29 | `_preview_targets`, `preview_refusal`, `_in_a_plugin_folder` | plugin_shelf.py:1975, :2010, :1999 | guard.py:1555 | Y (`realpath`) | W | kept | look (`file://host/`) | W | Y (`url2pathname`; an encoded slash refused) | W | W | – | – | – | Y | Y; names compared lowered |
| 30 | `_inside` (copy by handles) | plugin_shelf.py:2227 | plugin_shelf.py (3) | Y (final path of the open handle) | W | Y (`system.plain_final`) | – | Y | – | text | – | – | – | – | W | –; cannot be told: refused |
| 31 | `_within`, `_resolved`, `_standing` | stand.py:56, :60, :158 | stand.py:142, :143, :185 | c (`Path.resolve` first) | W (`Path` equality) | kept | look | W | – | **none** in `_within`: shown on Linux, `ws/../out` is inside | – | – | – | – | Y | Y |
| 32 | `_clean`, `_parts_below`, `_bare` | own_places.py:349, :354, :471 | own_places.py (11) | – | Y (`casefold`) | Y (via 1) | – | – | – | text | Y below the top | Y below the top | – | – | W | Y |
| 33 | `_forms` | own_places.py:478 | own_places.py (18); sent_files (through `Places`) | Y (`_real`) | – | Y | a share of this computer (`localhost`, `127.0.0.1`, `.`, `?` then `X$`) becomes the drive; others text | Y (`long_form`) | c | text, and links | – | – | – | – | W | Y |
| 34 | `Places`: `kind`, `_kind`, `below`, `inside`, `own_home`, `task_files`, `sent_media`, `_mine`, `in_a_workspace`; `_workspace_kind`, `spaces` | own_places.py:553-790, :521, :500 | guard.py (judge), own_places.sent_kind (5 callers in guard and sent_files), workspace_verdict, vault | every spelling of 33 against every spelling of the top; the strongest kind wins |
| 35 | `_unfiled`, `_unfiled_forms` | own_places.py:831, :848 | own_places.py (7) | F Y: `file:`, `file://`, `file://localhost`, `file://C:/`, a host as a share, `%xx`, and the address as a plain name |
| 36 | `_spellings`, `_readings`, `_as_written`, `_whole`, `_given`, `_turned` | own_places.py:866, :1810, :909, :883, :929, :1788 | own_places.py (8 to 13 each); `_whole` also attach.py, handed.py, publish.py, sent_files.py, vault.py; `_as_written` also folder.py, notes.py, plan.py | – | – | kept as written | – | – | Y | as written by text (`ntpath`), blanks kept, first part blank kept | – | – | – | Y (`ntpath.join`) | Y | Y |
| 37 | `_engine_stands_in_joyfillias`, `_names_there`, `_lands_on_ours`, `_key_below` | own_places.py:1611, :1644, :1510, :1865 | own_places.py | through 2 and 33 |
| 38 | `_forms`, `_held`, `holds` | vault.py:385, :404, :411 | `tool_refusal` vault.py:439, from guard.py:1188; tests | Y (`os.path.realpath`) | W | Y | **look**, never mapped to the drive | Y | c (the text rule `_NAMED`, vault.py:373) | text | W only where `realpath` fixes it (shown on Linux: `vault./k` not held) | – | – | – | W | Y; blanks trimmed, the value as given not judged |
| 39 | `_own_file` | vault.py:118 | `_place` vault.py:1043 | by the name's shape only: no folder, case, dot, space or stream |
| 40 | `_count_ask` | vault.py:895 | the Vault's asks | the key is `normcase(realpath(folder))` |
| 41 | `_may_label` | low.py:285 | `label_low` low.py:308 | Y (`Path.resolve`) | W | kept | look | W | – | Y | W | – | – | – | Y | Y; never the data folder, home, the shell's copy, Windows's folders, a whole drive |
| 42 | `_tools_store` | low.py:387 | `_to_check` low.py:425 | no link: `resolve() == path` |
| 43 | `_repository_of` | low.py:594 | low.py | walks the parents for `.git` |

**Count:** 43 rows, **85 functions or inline places** in the nine modules and `low.py`. Not counted, because they answer no containment: `system.py`'s primitives (`is_link` :201, `short_path` :342, `plain_final` :357, `final_path_of_file` :382, `final_path_of_folder` :395), `plugin_shelf.refuse_case_twins` :612, `health._path_forms` :575 (spellings for hiding paths in logs).

**The same question outside the nine, not named in the order: 19 places in 11 files.** actions.py:862 (`_inside_a_folder`), :1690, :1768-1770, :1912-1917; guard.py:1005-1058; cloud_pack.py:776 (`_same`), :780 (`_judged`), :921, :1013-1021; library.py:446, :840; board.py:316, :347; versions.py:51; attach.py:65, :533 (`_same_place`, its own); dashboard/plugin_api.py:139 (a Workspace's folder must not be the data folder); sent_files.py:180; online.py:1599. Most go through `folder.inside` (row 2) and would follow it; the others use `Path.resolve` and `parents` or `is_relative_to` as rows 24 and 31 do.

**The app's TypeScript: out of this module's reach.** It runs in the app's main program, which cannot call the add-on's Python inside a door. `plugin-files-guards.ts` and `plugin-files-ops.ts` are the engine app's own files (they are in the engine's tag `v0.23.1`; changed only with a `JOYBOT:` comment); `joyfillia-plugin-box.ts` is Joyfillia's (`within` :225, `insideFolder` :748). Both sides already disagree (D7, D9 below), so the plan shares one thing with them: the list of spellings and their expected answers, as a file both test suites read, built with the fuzz test (step 3 of the Owner's order). Question 5 asks the Owner.

### 2. Where they disagree

Each pair answers differently for the same input.

| # | Pair | Input | Answers | How known |
|---|---|---|---|---|
| D1 | `folder.inside` (2) against `handed._inside` (15) and `files._inside` (24) | the folder itself, or `ws/` | inside; not inside | shown on Linux |
| D2 | `folder.inside` (2), `stand._within` (31), `history._within` (20) against `handed._inside` (15), `history_watch._within` (22), `files._inside` (24) | `ws/link/x`, `link` a link to a folder outside | inside; outside | shown on Linux. Safe today only because 31 and 20 are given resolved paths by their callers (stand.py:142, :185; history.py:1291-1299) and the hold walks links itself (`_beyond`) |
| D3 | `history._within` (20), `stand._within` (31) against every other | `ws/../out/x` | inside; outside | shown on Linux; the same caller caveat as D2 |
| D4 | `files._inside` (24), `folder_in` (25) against `own_places._unfiled` (35) | `file:<ws>/sub` | a name `file:` inside the folder; the path it names | shown on Linux. On Windows a `:` inside a part is not a name a folder can have (read, not run) |
| D5 | `vault.holds` (38) against `Places.kind` (34) | `<the Vault>./k` (trailing dot on a part) | not held; secret | shown on Linux (where `vault.` is another folder, so both are right there). On Windows `realpath` may make 38 agree when the folder is there (read, not run) |
| D6 | `vault.holds` (38) against `Places.kind` (34) | `\\localhost\C$\<the data folder>\joybot\vault\k` | 38 opens the share, gets a share path back and does not match it; 34 maps it to `C:\…`: secret | read, not run |
| D7 | `own_places._forms` (33) against the app's `loopbackShare` (plugin-files-guards.ts:160-180) | `\\<this computer's name>\C$\…`, `\\[::1]\C$\…`, `\\127.0.0.2\C$\…`, `\\?\UNC\localhost\C$\…` | the app: this computer; the add-on: another computer (33's pattern takes only `localhost`, `127.0.0.1`, `.`, `?`) | read, not run |
| D8 | `folder._network` (6) against `own_places._forms` (33) against `vault._forms` (38), `history_watch._real` (22), `preview_refusal` (29), `low._may_label` (41) | `\\localhost\C$\Users\…`; and `\\far-host\s\x` | 6: another computer, never opened; 33: the drive; the rest open it. **Opening it is a lookup on the network from the guard's own process before any card**, against brief 173's rule (folder.py:1658's docstring). For a far host Windows may send the Owner's sign-in to it to open the share. 38 does it for any call whose text has a backslash | read, not run |
| D9 | `own_places._as_written` (36, docstring at :915) against the app's `segments` (plugin-files-guards.ts:80-88) | a part `.. ` or `...` | the add-on: a name; the app: Windows drops trailing dots and spaces, so `.. ` is `..` | read, not run. One of them is wrong about Windows; the Windows run of 237a tells which |
| D10 | `own_places._clean` (32, `casefold`) against `folder._spelled` (1, `normcase`: `lower()` on 3.11; the system's lower-case table from 3.12) | `ſ` (long s) for `s`, `K` (Kelvin sign) for `K`, `ı` (dotless i) for `i`, `ẞ` | different answers by the letter | how the disk's own case table treats each is not known; a Windows run that makes `conf\u0131g.yaml` beside `config.yaml` tells |
| D11 | `folder.inside` alone (2, as at guard.py:1013 and actions.py:867) against `own_places._forms` (33) and `vault._forms` (38), which add `long_form` | `C:\Users\ALICES~1\ws\x` against `C:\Users\Alice Smith\ws` | not inside; inside | read, not run |
| D12 | `folder.inside` (2, strips the prefix) against `handed._inside` (15), `history_watch` (22), `stand` (31), `low._may_label` (41), dashboard/plugin_api.py:139 (keep it) | `\\?\C:\…` | the same place; another place. For the allow-lists this is the stricter answer. For 41 and plugin_api.py:139, which ask "is this NOT Joyfillia's folder", it is the looser one: `\\?\<the data folder>\x` would pass as a Workspace's folder (typed by the Owner on his own screen, not by an Agent) | read, not run (CPython's `ntpath.realpath` keeps a prefix it was given) |
| D13 | `vault._held` (38) against `own_places._readings` (36) | a value with a blank first part (`" /../…"`) | 38 judges it trimmed only; 36 as given first, then trimmed | read; on Linux both land on the same file when the climb passes the root |
| D14 | `own_places._as_written` (36: `C:x` from a folder on drive C is read from that folder, from another drive it stays `C:x`) against `vault` (38) and `folder` (2), which leave `C:x` to `realpath` or to text | `C:joybot\vault\k` with the engine standing on drive D | depends on which folder Windows keeps for drive C in which process | read, not run |
| D15 | `plugin_shelf._is_link` :561 and `system.is_link` :201 (`os.path.isjunction`) against `folder._junction_stat` :1634 (avoids it on purpose) | any path, on Python 3.11 | raises `AttributeError`; works | shown on Linux: `hasattr(os.path, "isjunction")` is False on 3.11. `pyproject.toml:15` allows 3.11; `.python-version` says 3.14. Fails closed, not open |

### 3. The one function

**Module:** `joybot-engine/addon/joybot/paths.py` (no file of that name in the add-on today). It owns one question: where a path leads, and whether that is inside a folder. It stands on `system.py` for every call into Windows, so folder.py's own `ctypes` reader of links (known issues, "Three files still reach the system by themselves") moves there too and the seam test's count for folder.py goes down.

**Signature:**

```python
class Verdict(Enum): INSIDE, OUTSIDE, UNKNOWN

@dataclass(frozen=True)
class Where:
    verdict: Verdict
    readings: tuple[Reading, ...]   # each whole path judged, how it was made, its plain parts below the folder (or None)
    why: str = ""                   # for UNKNOWN, in words: "another computer", "a device", "a drive-relative name",
                                    # "no folder to read it from", "cannot be read", "too many links", "cannot be opened",
                                    # "out of time", "its readings disagree"
    def allows(self) -> bool: ...   # True only for INSIDE: "may this go here?" (the hold, the Owner's doors, the shelf)
    def reaches(self) -> bool: ...  # True unless OUTSIDE: "could this touch that?" (own places, the Vault, Low's label)

def where(path: str, folder: str, *, base: str | None = None) -> Where
@contextmanager
def one_call() -> Iterator[None]   # what was looked up is kept while one tool call is judged, never longer
```

**When it cannot tell, it refuses, in both directions.** `UNKNOWN` makes `allows()` False and `reaches()` True. No caller writes `not inside(...)` again: D12 shows how a "not inside" used as "not Joyfillia's" turns a strict answer into a loose one. It never raises: any error inside is `UNKNOWN`, "cannot be read".

**It touches the file system, for facts about entries only:** `lstat`, `readlink`, a handle opened for attributes only to read its final path and its file id, `GetLongPathNameW`, `GetDriveTypeW` (which does not reach a share). It never reads a file's contents, never writes, and never opens a share, a drive mapped to one, a link that leads to one, or a device. Each lookup is asked once per call (`one_call`, today's `folder._one_look`) and all of them run on the guard's clock (`folder.READING_LIMIT`, 2 s); past it, `UNKNOWN`.

**A file that changes between the question and the use.** The answer is true when it is given. A link made or swapped after it is not seen. So:
- where the add-on does the use itself (files.py, the shelf, history_watch, the Vault's own files, stand, low), its slice opens by handle and asks `where()` again of the handle's final path, as `plugin_shelf._inside` :2227 already does;
- where the engine does the use (every tool call the guard judges), the race stays; it is a net, and Low is the wall where it stands (threat model rows 1, 5, 6; holes 18 and 57).

**The order of its steps** (the folder goes through 1 to 8 once per call too):

1. **Shape.** `path` and `folder` are text, not empty, no NUL, at most 32,767 signs. Else `UNKNOWN`, "cannot be read".
2. **Readings of the text, no disk.** As given; a `file:` address as the path it names and as a plain name (one decoder, today's `own_places._unfiled`); `\\?\`, `\??\`, `\\.\`, `//?/`, `//./` taken off and `\\?\UNC\h\s` written `\\h\s`; any other system namespace (`\\?\GLOBALROOT\`, `\\?\Volume{…}`, `\\.\pipe\`, `\\.\PhysicalDrive…`, `\Device\`) is `UNKNOWN`, "a device"; on Windows the shell's `/c/x` also as `C:\x`. Trimming and filling variables stay the caller's readings (own_places knows what each tool trims), and the caller passes each.
3. **Device names.** A part whose plain stem is `CON`, `PRN`, `AUX`, `NUL`, `COM0`-`COM9`, `LPT0`-`LPT9` (with `¹²³`), `CONIN$` or `CONOUT$`, with any ending: `UNKNOWN`, "a device". Callers that read `nul` and `/dev/null` as "writes nothing" keep doing so before they ask.
4. **Whole.** A relative path is joined to `base` as Windows joins (`ntpath.join`); `\x` from `base`'s drive; `C:x` from `base` when it is on drive C, else `UNKNOWN`, "a drive-relative name" (the folder Windows keeps for drive C belongs to the process that opens it). No `base` and not whole: `UNKNOWN`. Elsewhere, `posixpath`.
5. **Shares.** `\\host\share\…`, or a drive letter mapped to a share: when the host is this computer (`localhost`, any `127.*`, `::1`, `.`, `?`, this computer's names and addresses, as the app's `loopbackShare` lists them) and the share is `X$`, one more reading `X:\…`. A share reading itself is never opened: it is compared by text only, and only with a folder on the same share; else `UNKNOWN`, "another computer". A share of this computer that is not `X$` (`\\localhost\Users`) is `UNKNOWN`: its folder cannot be told without asking the share.
6. **As Windows reads the letters.** One separator, repeats folded (not the leading `\\`), `.` dropped, `..` takes the part before it as text, each part's trailing dots and spaces dropped, a stream (`:s`, `::$DATA`, `::$INDEX_ALLOCATION`) taken off its part. The last two are read, not run; 237a's Windows run checks each (D9).
7. **Links followed.** Today's `folder._resolved`, moved: part by part from the root, a `..` taken from where the part before really leads, each link and junction followed (40 at most), a dangling link followed by hand, a link to a share `UNKNOWN` without a lookup, the missing tail kept as written. On Windows the existing head's final path is read from its handle (`system.final_path_of_folder` and a file twin), which writes short names long and takes off the prefix. A part that cannot be opened: `UNKNOWN`, "cannot be opened".
8. **Short names.** Written long by step 7 for the part that is there (`long_form` for a head that cannot be opened). A `~N` part in the missing tail stays as written: a new entry gets that very name. Callers that judge names (`in_notes`, `in_skills`, `.git`) keep their own `_names` on top.
9. **Identity.** When the folder is there, the deepest existing part of each reading is compared by identity (volume serial and file id, from `os.stat`): inside when the folder's identity is that part's or one of its parents', walking up its final path. This catches what letters cannot: another case, a short name, a `subst` drive, a share of this computer that step 5 did not map. When the folder is not there, letters only.
10. **Answer.** Letters are compared case-folded on Windows, both by `lower` and by `casefold`; elsewhere as they are (a system whose names ignore case other than Windows is hole 78: no build exists). `INSIDE` when every reading is inside; `OUTSIDE` when every reading is outside; else `UNKNOWN`, "its readings disagree". `Where.readings` keeps each reading's plain parts below the folder, so `own_places._classify` and the names rules go on judging names on top of it.

**Can the nine share it without changing what ordinary work may do?** Yes, read from the code: the two directions are one answer; the rules that are about names, not containment, stay where they are (notes, skills, `.git`, settings, `_classify`'s kinds, the shelf's plain names); the input rules of the Owner's doors (no whole path, no drive, not the folder itself) stay in their callers. Whether ordinary work asks more is measured, not assumed: section 4. So this is not a stop.

### 4. "Only stricter", shown

**Untouched.** No slice changes a line of an existing test. The list the orchestrator checks with `git diff --stat main -- <files>` (it must print nothing): `test_folder.py`, `test_folder_history.py`, `test_folder_notes.py`, `test_handed*.py`, `test_history*.py`, `test_files.py`, `test_plugin_shelf.py`, `test_stand.py`, `test_own_places.py`, `test_sent_files.py`, `test_tool_lines.py`, `test_vault*.py`, `test_low*.py`, `test_guard*.py`, `test_actions.py`, `test_cloud_pack.py`, `test_library*.py`, `test_system.py`, and the corpus `home_spellings_review202.txt`. A slice that would need an assertion changed stops and reports it with the input.

**New, in slice 237a, before anything moves:**

- `joybot-engine/tests/path_oracle.py`: today's helpers copied word for word (rows 1-43 that answer a yes or no), each with its direction (allow-list or deny-list, read from its caller). Frozen: never edited after 237a.
- `joybot-engine/tests/path_spellings.py`: a generator. It makes a scratch tree on the real disk in the test's own temporary folder: a folder W; a data folder D with `joybot/vault` and a home under `profiles`; a sibling `W2` and a prefix sibling `Wx`; links and junctions inside W leading out, into D and back in; a dangling link; a link whose target is written as a share (never opened); a folder with a short name where the disk makes them (`fsutil 8dot3name query`); a `subst` drive where a letter is free. For each target (W itself, a file in W, a new file in W, a file in D, the Vault, a file in another home, a file in W2) it writes every spelling: case (upper, lower, and `ſ`, `K`, `ẞ`, `ı` swaps); both slashes and doubled ones; `\\?\`, `\??\`, `\\.\`, `//?/`, `\\?\UNC\localhost\C$`; `\\localhost\C$`, `\\127.0.0.1\C$`, `\\<name>\C$`; `file:`, `file:///`, `file://localhost/`, `file://C:/`, `%xx`; `..` through links and not; blank parts and a blank first part; trailing dots and spaces per part; `::$DATA`, `:s`, `::$INDEX_ALLOCATION`; short names; device names in each place; `C:name` from each drive; `/c/…`; relative from W and from D; a missing tail. Seeded, so a run can be repeated; about 20,000 cases; the seed and the count printed.
- `joybot-engine/tests/test_paths_old_and_new.py`, three checks over every case:
  1. **Nothing refused before is allowed now.** For each deny-list helper H: H says "ours" ⇒ `where(...).reaches()`. For each allow-list helper H: `where(...).allows()` ⇒ H allowed it. Hard: no exceptions list.
  2. **Ordinary work is not refused.** The ordinary set: the generator's plain spellings (a path in W as Windows writes it, either slash, any case, there or new) and the paths of `test_handed_ordinary*.py`, `test_guard_ordinary_work.py` and `home_spellings_review202.txt`. Each still allowed. Hard.
  3. **What is newly refused** (old allowed, new refuses) outside the ordinary set is counted and printed as one table by kind of spelling. Not a failure: it is what each slice's report shows the orchestrator and the reviewer, and what the Owner's question 1 is about.
- From 237b on, each slice adds one line to a grep test, like the seam test in `test_system.py`: the functions it moved hold no `normcase`, `realpath`, `is_relative_to`, `.parents` or `startswith(… + os.sep)` any more.

### 5. The slices

Each is one brief, tier 3, with its own threat note, small enough for one review. For each, the orchestrator joins the branch on `main` and runs on Windows, before the reviewer's first round (the ruling of 26 November): the slice's test files, `test_paths.py` and `test_paths_old_and_new.py`, and gives the builder the exact output.

| Slice | What moves | Why in this place | On Windows, besides the three files above |
|---|---|---|---|
| **237a** | `paths.py`, its own tests, the oracle, the generator and the old-and-new test; `system.py` gains the file id, the long name and the final path of a file by name (folder.py's own `ctypes` moves later, in 237d). No caller changes | The oracle must stand before any helper moves, and the read-not-run questions (D5-D12, D14) must be answered on Windows before any caller leans on them. It is also the one place to measure the cost | `test_system.py`. Once, and written into its report: is 8.3 on (`fsutil 8dot3name query C:`); does `mklink /D` work (junctions always do); does `\\localhost\C$` open from the tests' Python at the Owner's own level, and at the app's higher one on his computer; a free letter for `subst`; which Python the engine runs (`<data folder>\installs\…\venv`); the worst ordinary command's time through `where()` |
| **237b** | `vault._forms`, `_held`, `holds`, the key of `_count_ask` | The smallest deny-list with the most at stake; one entry point; closes D5, D6 and the lookup of D8 for the Vault | `test_vault*.py`, `test_guard_fails_closed.py` |
| **237c** | own_places: `_parts_below`, `_bare`, `_forms`, the `Places` methods, `_workspace_kind`, `in_a_workspace`, `_engine_stands_in_joyfillias`, `_key_below`. `_classify`, the names and the readings of a value stay | The guard's own places, on top of a module 237b proved; closes D7 and D10 | `test_own_places.py`, `test_sent_files.py`, `test_tool_lines.py`, `test_guard*.py` |
| **237d** | folder: `_spelled`, `inside`, `_same_place`, `long_form`, `_real`, `_network*`, `_resolved`, `_leads_to`, `_below(s)` become calls of paths; its `ctypes` goes to `system.py`; the walks (`_beyond`, `_link_below`, `_taken`) and the names rules stay | The largest fan-in (guard, actions, cloud_pack, own_places, vault call `inside`): after two smaller slices proved the module. Closes D11 and D12 for every caller of `inside` at once | `test_folder*.py`, `test_guard*.py`, `test_actions.py`, `test_cloud_pack.py`, `test_library*.py` |
| **237e** | handed `_inside`, `_touched_file`, `_on_network`; history `leads_outside`, `_through_link_out`, `_within`; history_watch `_real`, `_within`, `_plain`, the inline `under` | Allow-lists of the add-on's own reading and saving; closes D1-D3 and the history_watch lookup of D8 | `test_handed*.py`, `test_history*.py`, `test_folder_history.py` |
| **237f** | files `_inside`; plugin_shelf `folder_in`, the inline holders, `_landed`, `_take_out_half_made`, `preview_refusal`, `_inside`, `_is_link`; stand `_within`, `_resolved`; low `_may_label`, `_tools_store`, `_repository_of`. Each gains the open-by-handle re-check where it does the use | The Owner's doors and the start: small, and seen at once if wrong; closes D4, D12 for Low's label, D15 | `test_files.py`, `test_plugin_shelf.py`, `test_stand.py`, `test_low*.py`, `test_low_wall.py` |
| **237g** (Owner's yes: question 4) | The 19 places outside the nine; then the old helpers' bodies go (the oracle's copies stay); the grep test covers the whole add-on | Makes "every question goes through one function" true, with a test that keeps it true | the files of each place moved, and the whole add-on suite once |

### 6. What it does not solve

These roads stay a net after this work (threat model numbers):

- Every reading of a command line: holes 34 to 44, 51, 52, 58, 62, 63, 65, 74. The module says where a path leads, not what a command does or which of its words are paths.
- The race between the guard's look and the engine's use: holes 18, 20 (a junction swapped), 57, 73.
- A second name of the same file (a hard link): the name is inside, the file is shared; `folder._more_names` keeps asking.
- Reading the Owner's own files and keys outside the data folder, rows 1, 5 and 19, columns (b) and (c): a question of what is allowed, not of spelling.
- The network, column (d), and a fetch that carries data in its address.
- Roads outside the add-on's Python: the preview pane and the app's doors (rows 10, 24), a Plugin's box (20), a Task's planted program (66), other plugins' hooks (71).
- Holes 59, 60, 70, 20, 78 and the link and short-name cases of 47 and 57 close only when the Windows runs show it; until then the threat model keeps them open.

### 7. Risks, and the questions only the Owner can answer

Risks:

1. **Windows read, not run.** `realpath` keeping a prefix and folding `..` first; trailing dots and spaces (D9); the disk's case table (D10); `\\localhost\C$` at each level; identity over a share of this computer. 237a's Windows run settles each before any caller moves; until then section 3's steps 5, 6 and 10 are a design, not a fact.
2. **More cards in ordinary work.** `UNKNOWN` asks, and where nobody watches (a Task, a Loop's run) it refuses. It will show for a Workspace on a share or a mapped drive, a folder the Owner cannot open, a device name, a drive-relative name, a slow disk. The ordinary set must stay at zero refusals; the rest is counted per slice.
3. **Time.** Lookups per path inside the guard's 2 seconds and the engine's 30. Measured in 237a on Windows with the longest ordinary command.
4. **One owner, one fault.** A fault in `paths.py` is now in every rule at once. The frozen oracle and its hard checks stay for good, and the fuzz test (step 3 of the order) aims at this one module.
5. **Python versions.** `os.path.isjunction` (3.12), `normcase`'s table (3.12), `realpath`'s missing-path mode (3.13) differ; `pyproject.toml:15` allows 3.11. The module uses none of them, as `folder._junction_stat` already does not.
6. **Found, not fixed (outside the scope):** D8, the guard's own process opening a share named in an Agent's call (`vault._forms`, any text with a backslash). It is on `main`. 237b closes it for the Vault and 237e for history_watch; until then it belongs in known issues. The orchestrator decides whether it waits for 237b.

Questions for the Owner (recommended answer first):

1. Where the module cannot tell (a share, a mapped drive, a device name, a drive-relative name, a folder it may not open, out of time), it asks you; where nobody watches, it refuses. Some ordinary work will ask more often. **Recommended: yes.**
2. A Workspace on a network share or a mapped network drive: allow it (judged by its letters only, its links not followed), or refuse such a folder when you choose it, with a sentence? **Recommended: refuse; the beta is local only.**
3. The order: the Vault's rule first (smallest, most at stake) and the hold on a Workspace's folder fourth, or the hold first (most callers, most holes)? **Recommended: the Vault first.**
4. The 19 places outside the nine modules you named: move them too, as a seventh brief, so that every such question goes through the one function? **Recommended: yes.**
5. The app's own path rules are TypeScript and cannot call this module. Give them the same list of spellings and answers as a shared test file, built with the fuzz test, rather than a second module? **Recommended: yes.**

## Report

- **Built:** "Approach" above: 43 rows, 85 functions or inline places in the nine and `low.py`, plus 19 places in 11 other files; 15 disagreements; `paths.where()` with ten steps; seven slices (237a to 237g). No code, test or other file changed.
- **Commands run:** reading only, and two scratch probes outside the repository (Linux, Python 3.11): `folder.inside` and `handed._inside` disagree on the folder itself; `history._within` and `stand._within` take `ws/../out/x` as inside; `vault.holds` misses `<the Vault>./k` where `Places.kind` says secret; `os.path.isjunction` is missing on 3.11.
- **Files changed:** this brief only. **Branch and commit:** `room/237-one-path-module-the-approach-opus-hi-9qv5`, `ee70ecddf1` (Approach), then this Report.
- **Not done:** nothing run on Windows: every Windows statement is read, not run; 237a's Windows run (section 5) answers them.
- **Surprising:** D8: the Vault's rule (`vault._forms`, vault.py:385) opens any share an Agent's call names, from the guard's own process, before any card; folder.py:1658 says the guard must never do that. On `main`; for known issues. No instruction found in any file.
- **1. Today's problem:** yes, as a plan: one owner of the answer, refusing in both directions when it cannot tell, with a frozen oracle proving "only stricter" before each helper moves.
- **2. The next change:** easier: a new spelling is one step in `paths.py` and one case in the generator, and the fuzz test has one target. Debt: the TypeScript side keeps its own rules (question 5); folder.py's `ctypes` stays until 237d (owner: `system.py`).

## Verification

27 November 2026, by the orchestrator. `git diff --stat` of the branch: this file only. The seven parts of "Done when" are there (the inventory of 85 places in 43 rows and 19 more outside the nine; 15 disagreements; the function; "only stricter"; seven slices; what it does not solve; risks and five questions) and the Report. Read by me in full: parts 3 to 7. Checked against the code: `vault._forms` (`vault.py:385`) does call `os.path.realpath` on the path as written with no test for another computer, and `folder._network` exists to keep the guard from that; so the fault it found fits the code. **Not run:** anything on Windows (the plan says so itself and makes slice 237a's Windows run the gate); the 15 disagreements one by one; the share lookup itself (it would send a sign-in to another computer). The approach is accepted as the plan for the path module, with the orchestrator's rulings on questions 3, 4 and 5 in the ledger; questions 1 and 2 are the Owner's. No slice is briefed until the Owner says whether building may start before round 5's working session. Merged to `main` (docs only).