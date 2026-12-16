# 345: second review of the guard filling in a name before it judges a place (brief 343 after send-back 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change (the guard), by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer, Windows; commands run in Git bash), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait; `python -m ruff` if `ruff` is not found). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`; the work under review is `origin/room/343-the-guard-fills-in-a-name-before-it-hves` at `f3c7c8a7792` (report `aa9083bf11a`)
- **Approach first:** no

## Goal

Review [344](344-review-of-the-guard-filling-in-a-name-before-it-judges-a-place.md) blocked brief 343 on two faults that were new in it: the hook gave no answer on many `{a,b}` groups, and plain reads such as `ls "$(git rev-parse --show-toplevel)/scripts"` were refused with no card. The builder answered in one send-back (`git diff f22b3b092af f3c7c8a7792 -- joybot-engine apps/desktop/src/plugins/joybot`). Say whether 343 may now be merged: **pass**, **pass with should-fix**, or **block**. A block is **only** one of these: something `origin/main` does right and the branch does wrong (a line that asked and now goes; a plain read inside a Workspace that went and now asks or is refused; an answer slower by more than a second, or none; an exception that leaves the hook with no answer); a line the builder's Report says is closed that still goes; a test that can reach the network or was weakened. A hole that is also on `origin/main` and that 343 does not claim is listed, with "also on main", and is not a block. You have no memory of review 344: read its Report, do not repeat its 1,600 lines; go where it did not.

## Read first

- Review 344's Report (ten points) and the orchestrator's send-back A to H, in brief 343: `git show origin/room/343-the-guard-fills-in-a-name-before-it-hves:docs/process/briefs/343-the-guard-fills-in-a-name-before-it-judges-a-place.md` (Report, "Send-back 1")
- The send-back's diff (above)
- [The code standard](../../engineering/code-standard.md), parts 2 and 3; the ledger's rulings of 14 and 16 December

## What to look at

- **The hang, and its kin.** `{a,b}` ×40, ×400, ×4,000; nested to depth 16 and past it; `{1..100000}`, `{a..z}{a..z}{a..z}{a..z}`, `{1..10}{1..10}{1..10}{1..10}{1..10}`; braces inside quotes, after `$`, in an assignment, in a here-document, as a program word, as an arrow's target; names filled from names (the builder found the same fault there): `a=$b$b; b=$c$c; …` twenty deep, a name whose value holds brace groups, an array of 10,000, `${x//a/$x}`. For each: time at the hook, and the verdict (go, ask, refuse, the cannot-read card). Past the bound the builder says the line gets the cannot-read card: is that so for every one, and can a bound be used to slip a write past (64 harmless words first, the harmful one as the 65th)?
- **Reads must be free again, and asks must be cards.** 344's 37 lines get `main`'s verdict, says the builder. Take forty of your own of the same family, different from them: roots from `git rev-parse`, `npm root`, `pnpm bin`, `python -c`, `dirname "$0"`, `$(pwd)`, `${BASH_SOURCE%/*}`, `$TMPDIR`, `$HOME`, `$APPDATA`, `$VIRTUAL_ENV`, a `for` over `*/`, `$1` in a function, with tails `scripts`, `hooks`, `cron`, `skills`, `plugins`, `memories`, `sessions`, `config.yaml`, `.env`, `profiles`, `.git/hooks`, `node_modules/.bin`; with `ls cat head grep rg find cd test [ -f ] source`. In three places (outside any Workspace, a Workspace without an instruction file, one with). Verdict on `origin/main` and on the branch for each; none may be refused with no card; none that went on `main` inside a Workspace may ask.
- **And the other side of the same rule:** review 342's point 2 lines and 344's point 3 lines (reads of another Agent's keys through a name, `declare -n`, `xargs -I`, `bash -c '…$0…'`, an `IFS` split, a globbed tail) still ask. Then the seam between the two: what is "telling of the data folder's shape"? Try tails that are almost telling: `profiles/x/.env` with other names for each part, upper case, a doubled slash, `./`, `..` back into it, a trailing dot or space, a short name, `profiles/*/.e??`, `p?ofiles`, the keys file by another name the code knows, a path one level above the data folder with the folder's own name untold. Where does it stop asking, and does bash read the keys there (show it in a scratch folder with made-up keys)?
- **`make`:** only a Makefile the line wrote counts, and `tests/test_guard_moves.py` no longer differs from `main`: confirm (`git diff origin/main…  -- joybot-engine/tests/test_guard_moves.py` prints nothing), and that `make` after `printf … > Makefile`, `> makefile`, `> GNUmakefile`, `cat > Makefile <<E`, `cp x Makefile`, `make -f made.mk` after writing it, asks.
- **Three things found and fixed late** (lines handed to cmd or PowerShell taken as script files; `eval "<line>"` read as one path; an old slow case made 13 in 100 slower): each can hide a neighbour. Twenty `cmd /c`, `cmd //c`, `powershell -c`, `pwsh -Command` lines and twenty `eval` lines of your own, verdict against `main`. Time the three old slow cases 344 names on both.
- **One line went from ask to go:** the bare word `$'AGENTS.md'`. Why did it ask, is anything written by it, and what else changed the same way (`$"AGENTS.md"`, `'AGENTS.md'` as a program word, `./AGENTS.md`, `bash AGENTS.md`, `source AGENTS.md`)?
- **The card's new mark** (`JoyBot: a command Joyfillia cannot read`, in the add-on and in `apps/desktop/src/plugins/joybot/cardMarks.ts`): every place that lists the marks agrees (add-on, the app's plugin, the Approval window, any test that pins the list); a card with the new mark is still Joyfillia's own card in every check that asks `isJoybotCard`; can an Agent's own text carry the mark and be taken for Joyfillia's card anywhere it was not before?
- **Points E, F, H:** every caller that names a program now uses the one naming (find one that does not); `gunzip -N`, `gunzip -r`, SQL piped into `sqlite3` ask; the four spellings that run a made file ask.
- **The network and the tests:** any test weakened, skipped, deleted or turned in the send-back; can any test reach the network (the differential gained shapes: read what it can make); do three new tests of your choice fail without their code.
- **The cards' cost once more:** forty ordinary lines of a kind neither report used, three places, branch against `main`.

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read, and their path is never written. What [known issues](../known-issues.md) already lists as open with no claim by 343 (older sends such as `/dev/tcp` and `telnet`; `git checkout .` and its family; files a program loads without being named; a whole path taken from what a program prints; the contents of a script already in the folder; the 64 KiB single word).

## Done when

"Report" holds, in 45 lines at most: the verdict in the first line; each finding with its file and line, the verdict on `origin/main` and on the branch, whether 343 claimed it, how you showed it, and the smallest fix; your counts for reads and for cards; what you ran and what you did not. Pushed on your own branch. Probes are in a scratch folder outside the worktree and deleted; none is committed; no probe of yours runs a program that sends (sends are judged at the hook only); say so.

## Stop and report if

- a secret or a permission is needed
- a probe would have to touch the real data folder, the Owner's app or its engine, or the network

## Report

## Verification
