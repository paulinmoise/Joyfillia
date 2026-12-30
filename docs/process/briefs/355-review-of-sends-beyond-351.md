# 355: review of brief 354 (the sends review 353 found beyond 351 ask)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, sends
- **Way of working:** turn-based, one turn
- **Runs on:** Sonnet 5.5, high, local, own worktree (a different model from the builder's)
- **Base:** `main` at `bf4cf56c81d` or later (add-on `VERSION` 188). The work under review is already merged: `git diff 06eb2b664e4 bf4cf56c81d -- joybot-engine`
- **Approach first:** no

## Goal

Say whether brief 354's change is safe to keep: does the one new reader of a request's switches (`outside._switched`, driven by rows in `send_roads.py`) make the roads the brief names ask, without opening a road that asked before, and without making an ordinary download, fetch or lookup ask. It replaced two readers (`_curl`, `_wget`) that brief 351's tests and review 353 had hardened: a spelling one of them read and the new one reads differently is the main risk. The two questions of the standard, a sentence each.

## Read first

- `docs/process/briefs/354-sends-review-353-found-beyond-351.md`: brief, Approach, Report, Verification (the orchestrator's probe: 35 sends ask, 35 ordinary lines, 11 of which ask on another card on `main` too).
- `docs/decisions/ledger.md`, 21 December 2026 (the percent rule; a filled-in git ref name is a send).
- `joybot-engine/addon/joybot/outside.py` (`_switched`, `_httpie`, `_made`, `_MADE`) and `send_roads.py`, whole; then the old readers: `git show 06eb2b664e4:joybot-engine/addon/joybot/outside.py`.
- `docs/process/briefs/353-review-of-open-sends-and-git-rewrites.md`, Report: the bar and the way of probing. `docs/process/known-issues.md`, the last two sections.

## In scope

"Report" in this file. Throwaway probe files in your worktree, removed before you finish.

## Not in scope

Changing any code or test. The engine's folders. `instructions.py`, `git_index.py`. Roads the record leaves open by name (known issues, "What brief 354 leaves"): say only if one of them got worse.

## Constraints

- Judge every line at the hook (`engine.tool("terminal", {"command": line})` as the tests do, with `world`, `engine`, `_stand_343`, `_PLACES`, `_PLACES_AND_A_LOOP` of `test_guard_hooks.py`); never run a line. Nothing reaches the network.
- Compare with the code before the change: a second worktree or `git stash` is not needed, `git show 06eb2b664e4:<file>` into a scratch folder outside the repository and import from there, or judge the same lines on a checkout of `06eb2b664e4` in your own worktree and return to your branch.
- Change nothing shared by the whole Windows session or computer; a permission is added to, never replaced, and read back.
- Never read, copy or print the data folder; the tests' made-up world is the only data.
- One test run at a time on this computer: single probe files, never the 14-file list. Activate the tools from PowerShell with `. .\activate.ps1`; install nothing.

## Threat note

Look hardest for:

- **A road the old readers closed and the new one opens:** every spelling in `test_outside.py`, `test_outside_ways_around.py` and the `test_351_*` tests goes through the new reader; beyond them try bundles of short switches with a value-taking letter in the middle or at the end (`-sXPOST`, `-sSLd@f`, `-qO-`, `-fsSLo out -d "$K"`), a value-taking short switch whose letter also appears in a longer word (`-data`, `-out`), `--name=value` beside `--name value`, a switch repeated, `--` before the address, an empty value (`-H ""`), a switch the row marks as saved carrying the key (`-o "$K"` is no send; `-o x -H "$K"` is), `--url`, `--url-query`, `--json`, `--form-string`, `--variable`, `--expand-url`, `-K`/`--config`, `-T`, `--upload-file`, `-b "$K"`/`--cookie`, `-u "$K"`/`--user`, `-A`, `-e`, `--oauth2-bearer`.
- **The unknown `--name=value` rule:** it must count the value as sent; show any long switch whose value is dropped, and any ordinary line it makes ask that a person writes often.
- **Detours:** `-x`, `-xHOST`, `--proxy=`, `--preproxy`, `--socks4/4a/5/5h`, `--resolve`, `--connect-to`, `--proxy-user`, `--noproxy` beside a proxy, `ALL_PROXY=`, `export https_proxy=…;` on the line before, `env http_proxy=… curl`, `wget -e use_proxy=on -e http_proxy=…`, `iwr -Proxy`; and the other way: a line with a proxy and nothing filled in must still go.
- **Git refs:** `git fetch`, `pull`, `ls-remote` with a filled-in word anywhere after the verb; `git push` is outside the brief, say only what it does; `git -C x fetch origin "$K"`; `git fetch --upload-pack="$K" origin`; and that `git fetch`, `git fetch origin main`, `git pull --rebase origin main`, `git fetch --depth 1 origin main`, `git fetch --all --prune`, `git pull --ff-only` still go.
- **The new rows:** `socat` address types, `bitsadmin -upload`/`/upload`, `Start-BitsTransfer`, gawk `/inet/…`, `aria2c` (`-i`, `--input-file`, `-o`, `-d`), `drill`, `nmap` (`-oN`, `-iL`), `getent hosts`, `curl telnet://`, `xh`/`xhs`; a path or `.exe` or mixed case in front of each; and that each with only written words goes.
- **Ordinary work that newly asks** against `06eb2b664e4`: the brief's must-go list with the orchestrator's eight additions; `curl -fsSL https://example.com/install.sh -o install.sh`, `curl -I https://example.com`, `curl -s https://api.example.com/v1/items?page=2`, `wget -c https://example.com/big.iso`, `wget -r -np -nH https://example.com/docs/`, `pip download requests`, `ping -t example.com`, `nslookup -type=mx example.com`, `awk 'NR>1 {print $2}' data.csv`.
- A kept test whose expected verdict was loosened, each named (one is on record: `git fetch origin "$BRANCH"`).

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

"Report" holds, 45 lines at most: the verdict (keep, keep with should-fix, or block: a road that asked before and goes now); each finding with the exact line probed, the verdict it gets now, the one it got at `06eb2b664e4`, and the one it should get, in which of the three places and in a Loop's run; every changed expectation of an existing test, named; how many lines you judged; what you did not check. Commit only the Report on your own branch and push the branch; never push to `main`.

## Stop and report if

- a secret or a permission is needed
- the code does not import

## Report

(the worker writes here)

## Verification

(the orchestrator writes here)
