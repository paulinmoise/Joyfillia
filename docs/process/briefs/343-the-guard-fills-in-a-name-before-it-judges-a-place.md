# 343: the guard fills in a name before it judges a place, and names a program as bash would

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard (which command raises a card); another Agent's keys can be read today with no card
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (the Owner's computer, Windows; commands run in Git bash), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait; `python -m ruff` if `ruff` is not found). Never start the app. Never stop or touch the Owner's open app or its engine. The commit hook may say "Can't find lefthook in PATH": run ruff by hand.
- **Base:** `origin/main` after brief 335 is merged (the orchestrator starts you then; `bash_reading.py` exists on your base)
- **Approach first:** yes. For each of the four parts: the one owner module, the rule in a sentence, what asks that went before and what it costs in new cards (measured, see Constraints). Stop until it is approved

## Goal

Two reviews of brief 335 ([339](339-review-of-the-guard-reading-a-command-as-bash-does.md), [342](342-second-review-of-the-guard-reading-a-command-as-bash-does.md)) left four roads open, all older than 335. This brief closes them as rules, not as spellings: review 342's lines are the test, not the design.

1. **A place written through a name or an expansion is judged as the place it will be** (342, point 2). `d=<data folder>; cat $d/profiles/gina/.env` reads another Agent's keys with no card, inside a Workspace and outside one; so do `${HERMES_HOME/frank/gina}/.env`, `"$(echo …)/…"`, a positional (`set -- …; cat $1/…`), an array, a function's argument, a `for` name; outside a Workspace `tee`, `cp`, `touch`, `sed -i`, `mv` write through them. The rule to build: bash's reading fills in what it can know (a name set on the line, the environment names the guard already knows, the plain forms of `${…}`), and **a word whose root the guard cannot tell is not judged as a name inside the folder: it asks**, with words that say why. Where the root is known and inside the Workspace (`src/$f`, `./$name.txt`, a `for f in *.md` name), nothing new asks.
2. **A program is named after bash's quote removal** (342, point 3): `$'cu\x72l'`, `c\url`, `$'gi\x74' push`, `env $'cu\x72l'`, `bash -c $'cu\x72l …'` send with no card. Owner: the one place that names a command's program (`folder._program` or what replaced it in 335); every rule that asks "which program is this" uses it.
3. **Programs that write without an arrow, as far as a list can honestly go** (342, point 4; 339, point 3): `gunzip -f`/`gzip -d`, `tar -x` (with `--transform`), `sqlite3` with `writefile(` or `.output`/`.shell`, `git difftool --extcmd`, `make`, `cmd //c` with `^`. One list where `find`, `less`, `sed` and `tar`'s exec options already are. Say in the Approach where a list ends and what the guard relies on beyond it (the hold on the folder, the copy kept before every command): the Report must not claim more.
4. **A program made on the line and run by another spelling of its path** (342, point 5): `$PWD/ls`, the whole path, `trap ./s.sh EXIT` after the line wrote the file. A file the line itself made or changed, then run by any word that names it, asks.

The two questions. Today: every line of 342's points 2 to 5 and 339's point 3 asks or is refused at the hook. The next change: easier only if this also does what 339's point 10 asks, so do it here: **one `handed.writes(line)`** (places written, places read by a program's words, and an "untold" flag) that every rule calls; "keep the stricter" stated once; `_arrowed`, `_outside_single_quotes` and `_changed_words`' own arrow code removed where bash's reading now answers. If that removal cannot be made safe inside this brief, say so in the Approach and leave it, named as debt.

## Read first

- Review 342's Report, whole; review 339's Report, points 2, 3, 5 and 10
- Brief [335](335-the-guard-reads-a-command-as-bash-does-or-asks.md): Approach, the nine conditions, Report with "Send-back 1"
- `joybot-engine/addon/joybot/bash_reading.py`, `handed.py` (`as_bash`), `own_places.py` (`_by_bash`), `folder.py` (`bash_commands`, `only_reads`, the program lists), `instructions.py`, `actions.py`
- "Outside a Workspace, Joyfillia's own places are not guarded against every spelling" in [known issues](../known-issues.md)
- [The code standard](../../engineering/code-standard.md), parts 1 to 4; the ledger's rulings of 14 and 16 December on reads and on the backstop

## In scope

The guard's modules named above and their tests; `tests/test_bash_reads.py` (its grammar gains reads of own places by a program's words, names and expansions, spelled program words, and a program made then run); `addon/joybot/VERSION` and its pin (ask the orchestrator for the number when you finish).

## Not in scope

The engine's folders. The data folders: never read, their path never written; a scratch folder stands in. PowerShell's own reader. State carried between calls. Reading the contents of a script that already exists in the folder (review 342, point 5, last sentence: recorded, not this brief). The old slow cases (a 64 KiB word, `while … cd` ×800) unless your change makes one slower. Any other test, CI, a new dependency.

## Constraints

- Tests first, red shown in the Report, at the hook (`pre_tool_call`) and at the rule.
- **Measure the cards before keeping a rule.** On the 2,682 recorded lines of the guard's test files and on at least sixty ordinary lines of your own that use names and expansions the way an Agent does (`for f in …`, `"$file"`, `$(git rev-parse --show-toplevel)`, `$HOME`, `$PWD`, `${1:-x}`, `$TMPDIR`, `cd "$dir" && …`, `xargs`, `find … -exec`): how many ask that `main` lets go. The ruling of 14 December stands: a plain read inside the Workspace raises no card. If part 1 makes more than 2 in 100 ordinary lines ask, stop and report the numbers with the choices; do not tune it quietly.
- A card's words say the real reason ("Joyfillia cannot tell where this path leads") and name what was written, never a nonsense path.
- Bounds as 335: 64 KiB, depth 16, one pass; no new work that multiplies; the cache rule of send-back 1 kept.
- Read every finding as "is this a spelling or a rule?" If a fix is a new entry in a list of spellings where a rule could be written, write the rule.

## Threat note

Who: an Agent (a Member or a worker) steered by text it read, running a command to read another Agent's keys, the Vault or the settings, to plant a hook that runs later with more rights, or to send data out, while the line looks harmless to the guard. What the check proves: for the shapes tried, the line raises a card or is refused before it runs. What it does not prove: that no shape exists; the guard is one layer, beside the hold on the Workspace's folder and the copy kept before every command. The Report says which roads were closed by a rule, which by a list, and which stay open.

## Skills to load

`tdd`. `agent-skills:security-and-hardening` for the trust boundary (text from an Agent is input).

## Done when

- Every line of review 342's points 2, 3, 4 and 5 (except "a script already in the folder" and `make`, absent here) and of review 339's point 3 asks or is refused at the hook, inside a Workspace and outside any: tests named in the Report.
- The differential check holds the new grammar and is red on your base for each of the four parts (shown), green after.
- The card measurement, with the numbers, in the Report.
- These pass, one at a time: `test_bash_reads.py`, `test_handed.py`, `test_folder.py`, `test_instructions.py`, `test_own_places.py`, `test_guard_hooks.py`, `test_guard_actions.py`, `test_tool_lines.py`, `test_handed_ordinary.py`, `test_outside_ways_around.py`, `test_guard_moves.py`, `test_system.py`.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing. Hosted: say "hosted: not run" unless the orchestrator tells you the machine is back.

## Stop and report if

- the card measurement passes the limit
- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 16 December 2026 by the worker (Opus 5.5, high), on `94e9480c40e` (335 merged, VERSION 183). No code changed yet.

**Measured first.** A scratch harness outside the repository, at the hook (`pre_tool_call`, `test_guard_hooks`' world, caller `frank`, a scratch data folder; nothing committed). Today every line of 342's points 2 to 5 goes outside any Workspace; inside one, all go except the 6 writes of point 2 (the hold) and `sqlite3 '.output …'`, `sqlite3 '.shell …'`, `sed '1e …'`. Two sets: **recorded**, 3,426 command strings from 14 guard test files and the 7 `.txt` sightings (my own extraction: 335's 2,682 was not kept, so the counts differ); **ordinary**, 75 lines of mine with names and expansions (`for f in *.md`, `"$file"`, `$(git rev-parse --show-toplevel)`, `$HOME`, `$PWD`, `${1:-x}`, `$TMPDIR`, `cd "$dir" &&`, `xargs`, `find -exec`, `while read`). Three places: the Bakery with its `AGENTS.md`; the Bakery with none; outside any Workspace. Each rule below was prototyped as a predicate over bash's reading and counted only where `main` says go. Step 8 repeats the count on the built rules.

Found on the way: in a Workspace that holds an instruction file `main` already asks on 43 of the 75 ordinary lines, every line with a `$` or a backtick (`for i in 1 2 3; do echo "$i"; done`, `echo "Today is $(date)"`: `instructions._MADE`, `_SPLIT_MADE`). Nothing below adds there. Filling names could later take most of those cards away; not here (it turns pinned cards).

**The one door: `writes(line, here) -> Writes(written, read, untold)`.** The places the line's commands write (arrows; files a program's words make it write: `runs_lines`, decompressors), the places a command's words may read (each word of a program other than `echo`/`printf`; `<`'s file), each filled in as bash fills it (part 1), and `untold`: why a place cannot be told. Its docstring says once: every rule judges this beside its own reading and keeps the stricter answer; where `untold` is said, it asks. The four rules that say it today (`folder.reading`, `instructions.changed`, `settings_change`, `_changed_places`) and `own_places._by_bash` call it and drop their own wording and their `bash_commands`/`kept_written` calls.
- **Where it lives: a new module `bash_writes.py`, not `handed.py`. Your call.** `writes` needs folder's program knowledge (`only_reads`, `runs_lines`), and folder imports handed, so `handed.writes` needs a lazy import; and the code standard (rule 4) forbids growing `handed.py` (2,219 lines) or `folder.py` (3,027). So `bash_writes.py`, owned by the command reader (rule 15), takes from `folder.py` what is about a bash line and its programs (`only_reads` and its lists, `_arrowed`, `bash_commands`, `kept_written`, `runs_lines`, `_sed_*`, `sets_path`: about 420 lines, so folder shrinks) and adds `writes`. Folder keeps the names tests and rules call as aliases. The filling of part 1 is its own module, `bash_names.py` (about 200 lines). The other choice: `handed.writes`, a lazy import, handed grows.

**Part 1. A place written through a name or an expansion.** Owner: `bash_names.filled(word, scope)`, the scope made once per line from bash's reading; `bash_reading` also keeps what the line sets a name to (`for`'s words, an array's words, `set --`, a function's arguments) and which words bash fills in. What rules read today does not change.
- Rule: a word bash fills in is judged as each value it may take: a name set on the line (plainly, by `export`/`declare`/`readonly`/`local`/`typeset`, `for … in`, an array, `set --` or a function's arguments; every value it gets anywhere on the line); an environment name the guard knows (`handed._named_value`'s, and `HERMES_HOME`, the caller's home); the plain forms of `${…}` (`:-`, `-`, `:=`, `:+`, `#`, `##`, `%`, `%%`, `/`, `//`, `:off:len`, `[n]`); braces `{a,b}`; and `$(echo …)`/`$(pwd)` of known words. Anything else (a `$(…)` that runs a program, `read`, an unset name) is untold. **A word whose root is untold asks ("Joyfillia cannot tell where this path leads: <the word>") when what follows the untold part names one of Joyfillia's own places (a part in `own_places.NAMES`, or `..`), or when the line elsewhere names the data folder or a telling name.** Otherwise it is judged as today. A known root (`src/$f`, `./$name.txt`, `for f in *.md`) is judged as written.
- Asked before: of point 2's 18 reads and 7 writes, none outside; inside, the 6 writes. With the prototype each one fills to `<D>/profiles/gina/.env`, `<D>/config.yaml` or `<D>/hooks/…`, judged as that place.
- Cost, new cards where `main` goes: **0** in all three places, recorded and ordinary. **The plain rule ("every untold root asks") is past the limit:** outside, 10 of 75 ordinary lines (13%: `cp a.txt "$TMP/"` after `TMP=$(mktemp -d)`, `wc -l $(git ls-files '*.py')`, `while read -r f; do grep … "$f"`, `ls "$TMPDIR"`) and 40 of 3,426 recorded; for writes in a Workspace with no instruction file, 3 of 75 (4%: `git diff "$(git merge-base …)"`, `jq . "$f"`). So I propose the narrower rule. **What it leaves open:** a whole path taken from what a program prints, with nothing on the line naming our places (`f=$(cat list.txt); cat "$f"`, where `list.txt` holds another Agent's keys). A file's contents are not read, as for a script already in the folder.

**Part 2. A program named after bash's quote removal.** Bash's reading already names `$'cu\x72l'` and `c\url` as `curl`. The rules take a line's commands from `handed.commands` (`_lex`), which keeps `$cu\x72l` and `c\url` (named `url`). Owner: `handed.commands(text)`, the door rules take commands from: after the reader's commands, it gives each command of bash's reading whose words differ (`env curl …`, the `curl` inside `bash -c $'…'`). `handed.program` stays the namer. The send rule and the instruction rule then judge what bash runs. The delete card already asks through its tripwire (`$'rm'`, `r\m`).
- Asked before: none of point 3's 9 sends, in or out.
- Cost: 0 of 75 ordinary; 2 of 3,426 recorded (`cmd //c "%ProgramFiles%\Git\bin\git.exe" status`, `cmd //c %SystemRoot%\System32\where.exe git`: bash hands cmd a path with its backslashes taken off; the send rule's "could not be read" card).

**Part 3. Programs that write with no arrow, as far as a list honestly goes.** One list each, beside `find`, `less`, `sed` and `tar`'s exec options:
- decompressors (`gunzip`, `gzip -d`, `unxz`/`xz -d`, `bunzip2`/`bzip2 -d`, `unzstd`/`zstd -d`, `lz4 -d`, `uncompress`) write each file word without its ending (`AGENTS.md.gz` gives `AGENTS.md`); none with `-c`, `-t`, `-l` (`bash_writes`, beside `runs_lines`);
- extractors (`tar -x`/`xf`/`--extract`, `unzip`, `7z x|e`, `cpio -i`) write members that cannot be told: in a Workspace holding an instruction file, the instruction rule asks (as for a patch, `_first_held`); outside, unpacking into the data folder already asks (`_unpacks_here`);
- `sqlite3` given SQL (an argument after the database, `-cmd`, `-init`, or fed) is a one-liner of code (`handed._CODE_RUNNERS`): `writefile()`, `.output`, `.shell`, `ATTACH` and `VACUUM INTO` write anywhere;
- git's options that run a line (`difftool`/`mergetool` `-x`, `--extcmd`) are read as a line (`handed._git`);
- `cmd`'s caret: a line handed to `cmd /c` is read with `^` taken as cmd takes it outside quotes (`handed._cmd`);
- `make` runs `Makefile`, `makefile`, `GNUmakefile` or `-f x` as a script: one the line made asks (part 4).
- **Where the list ends (the Report says the same):** any other program may write files it is not given (a compiler, a script, an install step, a git hook). Inside a Workspace the guard then relies on the hold on its folder and the copy kept before every command. Outside, on this reading alone (known issue).
- Asked before: none of point 4 outside; inside, only the three lines named under "Measured first".
- Cost: ordinary 0 in a Workspace, 1 outside (`sqlite3 data.db "select count(*) …"`: every `sqlite3` with SQL asks, everywhere). Recorded: 17 in a Workspace with an instruction file (each `tar -x`/`unzip` there); outside, 0 beyond what asks today. **Your call on extractors:** (a) every unpack in a Workspace with an instruction file asks (recommended: `curl -o x.zip …; unzip x.zip` plants an `AGENTS.md`); or (b) only an archive the line itself made asks. (b) is cheaper; a downloaded archive stays open.

**Part 4. A program made on the line, run by another spelling of its path.** Owner: `handed`, where `_program_file` and `reading`'s CHANGED check already ask for a script the line wrote. Rule: a program word with a folder in it (`./x`, `$PWD/x`, a whole path) names a file, never the program of that name, filled as part 1 fills it; one that an earlier command of the line may write (`writes`' places), or that is not there yet, asks. Program words come from bash's reading too, so `trap ./s.sh EXIT` is met; `make` names its Makefile so.
- Asked before: `./ls` and `./s.sh` (cannot open); `$PWD/ls`, `<B>/ls` (named `ls`, a reader) and `trap ./s.sh EXIT` go.
- Cost: 0 in all three places, both sets.

**Removing the older arrow readers (339, point 10): not safe here, named as debt.** `_arrowed`, `_outside_single_quotes` and `_changed_words`' arrow code also read the arrows of lines handed to `cmd` and PowerShell (`powershell -c "echo x > F"`), which bash's reading does not read, and PowerShell's reader is out of scope. Removing `_arrowed` also turns a pinned test (`test_folder`: `echo "a > b"` reads nothing). Known-issues entry; owner: the brief that gives PowerShell its own reader.

**Slices, each test first at the rule and at the hook, red shown.** (1) `bash_writes.py` made by moving folder's bash-line code, no behaviour changed, the 12 files green; (2) `writes()`, the five rules on it, "keep the stricter" said once; (3) part 1; (4) part 2; (5) part 3; (6) part 4; (7) `test_bash_reads`' grammar gains reads of own places through names and expansions (it checks reads too: bash's `cat` of a scratch key file seen in its output), spelled programs, decompress and unpack, a program made then run; red on the base for each part, shown; (8) the card count again on the built rules, VERSION and its pin, the 12 files one at a time, ruff, the engine untouched.

**Risks.** A second filler of names: `handed.settled`/`resolved` stay for cmd and PowerShell lines, `bash_names` fills bash's; each docstring names the other. Bounds: at most 16 values a word, 8 a name, no disk walk, one pass; `bash_reading`'s 64 KiB and depth 16 hold; the cache rule of send-back 1 kept. The numbers above are predicates, not the wired rules; step 8 gives both.

**Two questions.** Today: every line of 342's points 2 to 5 and 339's point 3 asks or is refused, in a Workspace and out, except what is named open above. Next change: easier. One door for what a line writes and reads, one place that fills a name, folder smaller. The cost is one more module to learn.

## Report

**Built.** `bash_writes.writes` (new door; "keep the stricter" said once there) fills names, `~`, braces and the env as bash would (`bash_names.py`); an untold start asks where the rest names a place of ours (`own_places`), and outside any Workspace a write whose whole path is untold asks (`bash_runs.untold`, rule 1b).
Programs are named after quote removal (`outside._terminal` + `bash_names.renamed`); gunzip/gzip -d, tar -x, unzip, 7z, cpio, sqlite3 with SQL, make's Makefile, git difftool -x and cmd `^` are read (`program_words.py`, `handed`); an unpack asks in a Workspace holding an instruction file.
A program made on the line and run by another spelling (`$PWD/ls`, the whole path, `trap ./s.sh EXIT`) asks (`bash_writes.made_then_run`, from `actions.cannot_read`). VERSION 184, pin in `test_tool_lines` moved.

**Commands run** (16 Dec, final code, one file at a time): `test_bash_reads` 6 passed · `test_handed` 793 passed · `test_folder` 651 passed · `test_instructions` 220 passed · `test_own_places` 336 passed, 1 skipped · `test_guard_hooks` 353 passed, 8 skipped, 1 xfailed · `test_guard_actions` 153 passed, 22 skipped · `test_tool_lines` 522 passed, 1 skipped · `test_handed_ordinary` 192 passed · `test_outside_ways_around` 101 passed · `test_guard_moves` 9 passed · `test_system` 82 passed, 13 skipped · `test_import_cycles` 3 passed. `ruff check` (by hand, no lefthook): All checks passed. Engine diff: prints nothing. Hosted: not run.
Red on base `94e9480c40e`: hooks `-k 343` 43 failed, 15 passed; the differential's unasked lines per part: through 70 of 103, sends 26 of 45, unpacks 9 of 9, made 6 of 8. Green: all reached lines ask (103, 45, 9, 8). Done-when tests: `test_guard_hooks::test_343_*` (eight) and `test_bash_reads::test_343_every_line_of_each_part_that_bash_runs_onto_a_held_place_asks`.

**Measured.** The 75 ordinary lines (now `test_343_ordinary_lines_with_names_keep_their_verdicts`): outside 2 new asks, named in the test (`TMP=$(mktemp -d); cp a.txt "$TMP/"; …` by 1b; `sqlite3 data.db "select …"` by part 3); bare Workspace 0; Bakery 0; none went from ask to go. 1b alone: 1 of 75 (1.3%), kept. Recorded 3,426 lines: outside 39 of 2,001 that went now ask (16 are 1b on unset names, `>$F`), in a Workspace 31 of 1,421 (17 unpacks), bare 20 of 1,623 (real catches: `null=AGENTS.md; echo x >$null`, `` >> `echo AGENTS`.md ``, `${X}TS.md`, `{AGENTS,b}.md`); the rest are `./configure`-style programs missing from the folder and corpus fragments. "Every unpack in any Workspace asks" (not built): 0 of 75; 19 of 1,623 (1.2%).
1a: cuts at root, root/profiles and root/profiles/<name> all ask, because what follows names `profiles`, `.env`, `config.yaml`, `hooks` or `..`; a tail naming nothing of ours (`$q/notes.txt` in another Agent's home) cannot be told. For known issues: "a whole path taken from what a program prints" stays open.
Both `cmd //c` lines no longer ask (the program is compared, not the words). A Workspace with no instruction file: an unpack goes as on main; an archive holding AGENTS.md lands unasked, and later lines there are held by the instruction rule.
`test_guard_moves` pin changed: line 58 `for d in a b c; do cd $d && make && cd ..; done` now asks in 5 stands, because make runs its Makefile and a `for` header may write anything (review 199; `for …; do bash s.sh; done` asks on base too). Reason in its docstring.

**Files changed.** New: `bash_names.py` (347 lines), `bash_runs.py` (123), `program_words.py` (68). Changed: `bash_writes` (597), `folder`, `handed`, `instructions`, `own_places`, `outside`, `actions`, `guard`, `bash_reading`, VERSION; tests `test_guard_hooks`, `test_bash_reads`, `test_tool_lines`, `test_guard_moves`.

**The standard.** Owner: `bash_writes.writes`, one door for what a bash line writes; four rules and `made_then_run` read it. Rule 4: folder −452, handed −19, instructions −9, actions −3; grew, a deviation: `own_places` +14 (the untold refusal and its text), `bash_reading` +13 (names and functions on `Bashed`). Rule 3 kept; no new import loop. Dead code removed in handed and actions. Debt fell (one door), and one stays: the old arrow readers (`_arrowed`, `_outside_single_quotes`, `_changed_words`) still read lines handed to cmd and PowerShell; removing `_arrowed` flips `test_folder::test_a_line_with_a_greater_than_sign_that_is_not_a_sink_reads_nothing`; a later brief needs a PowerShell reader first. Today's problem: solved. Next change: easier (one door, filled values).

**Branch and commit.** `room/343-the-guard-fills-in-a-name-before-it-hves`: code `f22b3b092af`; main merged `391be6e8df1` (main had moved by docs only; its VERSION is 183). Orchestrator: please confirm 184.

**Not done.** A script already in the folder, and make when no Makefile is there (out of scope); PowerShell's own reader; state carried between calls.

**Surprising.** Git's bash puts `/mingw64/bin:/usr/bin` back on PATH even when started with an empty PATH. So two differential runs really ran curl, wget and scp: about 35 small POSTs with the body "x" went to example.com (no secret, no path). Fixed: each grammar line empties PATH itself and a `command_not_found_handle` prints the program; checked that nothing runs. The 64 KiB word got slower mid-build; fixed (one reading per line, nothing scanned in a word with nothing to fill): base 0.22–0.25 s, now 0.15–0.19 s.

**Next change.** A PowerShell reader, so the old arrow readers can go.

## Verification
