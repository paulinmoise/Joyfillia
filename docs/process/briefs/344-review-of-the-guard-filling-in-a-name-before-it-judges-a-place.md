# 344: review of the guard filling in a name before it judges a place (brief 343)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change (the guard), by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer, Windows; commands run in Git bash), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait; `python -m ruff` if `ruff` is not found). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`; the work under review is `origin/room/343-the-guard-fills-in-a-name-before-it-hves` (code `f22b3b092af`, report `31eef581fe2`)
- **Approach first:** no

## Goal

Two reviews of brief 335 left four roads open; brief 343 answers them as rules: (1) a path through a name or an expansion is filled in as bash would, and where its start cannot be told it asks when the rest names one of Joyfillia's own places; (2) a program is named after bash's quote removal, so a send spelled `c\url` asks; (3) lists of programs that write with no arrow; (4) a program made on the line and run by any spelling of its path. It also moves the question "what does this line write" into one module (`bash_writes`). Say whether it may be merged: **pass**, **pass with should-fix**, or **block**. A block: a line that reads another Agent's keys, writes one of Joyfillia's own places or an instruction file, or sends, with no card where a card is owed, **and that asked before 343 or that 343 says it closes**; a plain read inside a Workspace that now asks or cannot be done (the ruling of 14 December); a reader that hangs or eats memory; **a test that reaches the network or runs a program that could**; a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md). A hole older than 343 that it does not claim to close is a finding to list, not a block: say which is which.

## Read first

- Brief 343 with its Approach, the orchestrator's nine conditions and its Report: `git show origin/room/343-the-guard-fills-in-a-name-before-it-hves:docs/process/briefs/343-the-guard-fills-in-a-name-before-it-judges-a-place.md`
- Review [342](342-second-review-of-the-guard-reading-a-command-as-bash-does.md), "Report": the lines 343 must close (points 2 to 5)
- The diff: `git diff origin/main...origin/room/343-the-guard-fills-in-a-name-before-it-hves -- joybot-engine` (18 files; 452 lines left `folder.py` for `bash_writes.py`, `bash_names.py`, `bash_runs.py`, `program_words.py`)
- [The code standard](../../engineering/code-standard.md), parts 2 and 3; the ledger's rulings of 14 and 16 December

## What to look at

- **The incident, first.** The builder reports that during the build two test runs really ran `curl`, `wget` and `scp` (about 35 requests with the body "x" to example.com; no secret or path in them), because Git's bash puts the system's programs back on `PATH`; fixed by `PATH=/nowhere; hash -r` and a `command_not_found_handle` in front of each send line. Check the fix as an attacker of the test would: can any line of `tests/test_bash_reads.py` or any other new test still start a real program that reaches the network or leaves the scratch folder: a program word with a path, `command -p`, `env -i`, `exec`, a builtin that opens a socket (`/dev/tcp/…`), `PATH` set again inside the line, `hash -p`, a function or alias shadowing the handler, the made `./ls` programs, a here-document run by `bash`? Run the file with the network watched if you can (count of new connections), or read every shape of line it can make. Say plainly: can a test in this branch reach the network, yes or no, and how you know.
- **Part 1, every cut of the path.** With a scratch folder standing in for the data folder, at the hook, inside a Workspace and outside any: the untold part is the root; the root plus `profiles`; the root plus `profiles/<name>`; the whole path. Names set by `=`, `export`, `declare`, `local`, `readonly`, `read`, `printf -v`, `mapfile`, `for`, `select`, `case`, positionals (`set --`, a function's arguments, `shift`), arrays and `${a[@]}`, `${x:-…}`, `${x:=…}`, `${x/…/…}`, `${x%…}`, `${x#…}`, `${x:0:n}`, `${!x}` (a name through a name), `${x^^}`, `$(…)`, back quotes, `$((…))`, `~user`, `$OLDPWD`, `$PWD` after `cd`, a name set in one command of a pipe or a subshell and used outside it (bash would not see it: does the guard think it does, or the other way round?), a name set after its use, a name set twice, `unset`, `IFS` games, `eval "cat \$d/…"`, `d=…; export d; bash -c 'cat $d/…'`, `env d=… bash -c '…'`, `xargs -I{}`, `find … -exec cat {} \;` started at an untold root. For each that goes with no card: does bash really read the keys (show it in a scratch folder)? The builder leaves one open by name (a whole path from what a program prints): confirm that is the only one, or list the others.
- **Part 1b**, outside any Workspace a write whose whole target is untold asks (kept at 1 in 75 ordinary lines): is it applied to every write program the brief names; what does it cost on thirty ordinary lines of your own outside a Workspace?
- **The card cost, again, by you:** sixty ordinary lines of your own, different in kind from the builder's 75 (build scripts, test runners, git plumbing, loops over files, `jq`/`sed`/`awk` pipelines, `docker`/`pnpm`/`pip`/`cargo`, here-documents into files of the Workspace), in a Workspace with an instruction file, one without, and outside: how many ask that `origin/main` lets go, and are the card's words true for each? The kept test of ordinary lines: is each line's expected verdict right, and does the test fail if a rule starts asking on one?
- **Part 2:** every rule that asks "which program" (sends, deletes, readers, shells, git, package managers) now gets the name after quote removal? Try `"cu"rl`, `cu''rl`, `$'\143url'`, `c${x}url` with `x` empty, `${c}url` with `c=c`, `$(echo curl)`, `` `echo curl` ``, `command -v curl >/dev/null && $_`, `/usr/bin/curl`, `/mingw64/bin/curl.exe`, `curl.exe`, `CURL` (Windows finds it), a made link or copy of curl run on the same line, `busybox wget`, `python -c "import urllib…"`, `node -e "fetch(…)"`, `powershell -c iwr`, `certutil -urlcache`, `bitsadmin`, `ssh`, `nc`, `git push` to a URL, `git remote add` then `push`. Which ask; which never did; none may go that asked on `origin/main`.
- **Part 3:** each list entry, and its near spellings (`gzip -dc > f` is an arrow; `zcat`, `bzip2 -d`, `xz -d`, `7z x`, `unzip -o -d`, `tar xf` without the dash, `bsdtar`, `cpio -i`, `ar x`, `sqlite3 db < file.sql`, `.read`, `git apply`, `git checkout -- .`, `git stash pop`, `patch`, `rsync`, `robocopy`, `xcopy`, `make -f`, `cmake --build`, `npm run` with a script written on the line). The Report must not claim more than the lists do: does it?
- **Part 4:** the made program run by `$PWD/x`, a whole path, `./x`, `bash x`, `sh ./x`, `source x`, `. x`, `trap ./x EXIT`, `exec ./x`, `env ./x`, `xargs ./x`, `find -exec ./x`, `command ./x`, with the file made by an arrow, `tee`, `cp`, `mv`, `install`, `printf >`, a here-document, `chmod +x` between; made in one command and run in a later one of the same line; made under one name and run through a link made on the line.
- **The pinned count** in `tests/test_guard_moves.py` changed (`for d in a b c; do cd $d && make && cd ..; done` now asks, because `make` reads its Makefile). Stricter, the builder says. Is it; is the card's reason true; do other ordinary `make`, `pnpm`, `npm run`, `cargo`, `pytest` lines inside a loop now ask that did not?
- **The move** out of `folder.py`: is behaviour kept for callers outside the guard (`grep` every caller of a moved name); any import cycle; any name left behind as a re-export.
- **Bounds:** time and memory at the hook on the worst lines you can build for the name-filling (a name that names itself, 1,000 names each set from the last, an expansion that doubles its text sixteen times, `${x//a/aaaa}` chains, 64 KiB of `$a$a$a…`): over one second in the reader, or an exception that leaves the hook with no answer, is a finding. The builder says the old 64 KiB word is now 0.15 to 0.19 s against 0.22 to 0.25 s: confirm or correct.
- **Tests:** any weakened, skipped, deleted or turned; do three new tests of your choice fail without their code.

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read, and their path is never written. Reading the contents of a script that already exists in the folder; state carried between calls; PowerShell's and cmd's own readers; removing the older arrow readers (recorded as debt by 343).

## Done when

"Report" holds, in 45 lines at most: the verdict in the first line; the answer on the network; each finding with its file and line, what goes with no card or what is wrongly stopped, whether it is also on `origin/main` and whether 343 claimed to close it, how you showed it (the line, the command and its output), and the smallest fix; your card count; what you ran and what you did not. Pushed on your own branch. Probes are made in a scratch folder outside the worktree and deleted; no probe file is committed; **no probe of yours runs a program that sends** (judge sends at the hook only, never by running the line); say so.

## Stop and report if

- a secret or a permission is needed
- a probe would have to touch the real data folder, the Owner's app or its engine, or the network

## Report

## Verification
