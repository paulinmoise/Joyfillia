# 007: the guard asks before an Agent writes in a folder's hidden history (stage 3, phase 2, first part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

An Agent may change files inside its Workspace's folder without asking. The folder's hidden `.git` is inside it, and a setting or hook planted there makes any program that reads the history (Joyfillia's Save, the Owner's own terminal, the engine app's screens) run what it names. From now on an Agent's change inside a Workspace folder's `.git` waits for the Owner's Approval, on the same card and screen as a change outside the folder.

## Read first

- `docs/process/briefs/006-review-history-of-a-folder.md`, "Report": the finding that led here
- `docs/decisions/ledger.md`, 21 November 2026: the two rulings on the folder's history
- `joybot-engine/addon/joybot/folder.py`: how a path is found to be inside or outside a Workspace's folder (`inside`, line 53; the reading of a terminal command from line 219)
- `joybot-engine/addon/joybot/guard.py` lines 538 to 600: `_outside_workspace`, and how a change outside the folder becomes a card
- `joybot-engine/addon/joybot/outside.py`: `FOLDER_MARK` and the card's words
- `joybot-engine/tests/test_folder.py` and `test_outside_ways_around.py`: the patterns for these tests
- The ledger rulings of 20 November 2026 on "a change outside the folder" and "a command an Agent runs in the terminal is held to the folder"

## In scope

- `joybot-engine/addon/joybot/folder.py`, `guard.py`, `outside.py` where the card's words need a line for this case
- Their tests in `joybot-engine/tests/`
- `joybot-engine/addon/joybot/VERSION`: raise it from 55 to 56
- "Approach" and "Report" in this file

## Not in scope

`history.py` (Joyfillia's own reading of the history stays as it is), every screen, every other file, the engine's folders, existing tests (add, do not change; ask first if one must change), CI config, lint and type rules.

## Constraints

- What counts: a file tool's write, change, move or removal whose path is inside `<Workspace folder>/.git` (any depth, any capitals, through `..` or a link that resolves there), and a terminal command the guard already reads that writes, moves or removes there (the same readings that today catch a change outside the folder). A `.git` that is a file (a worktree's link) counts too. Reading is not held.
- Where nobody can be asked (a Task, a schedule, Approvals switched off) it is refused, as a change outside the folder is.
- The card says in plain words what it is: "An Agent wants to change the hidden history of this folder" and the path. The Owner approves or declines once per change, as today.
- The copies of a folder that stage 3 makes live under the folder too; their `.git` files count the same.
- Joyfillia's own history module runs outside an Agent's turn and is not held by this.
- No new dependency. No other product named.
- Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`. Never print the first file's contents. The add-on's tests need no `pnpm install`. Another worker runs tests on this computer: run the add-on's tests, never the full `test:ui`.

## Threat note

What could go wrong: an Agent writes `.git/config` or `.git/hooks/pre-commit` by a file tool, by `echo ... > .git/config`, by `Set-Content`, by `cp`/`mv` into `.git`, by a path spelled `.GIT`, `./sub/../.git`, or through a link; or the rule catches ordinary files whose name merely contains `.git` (like `.gitignore` or `.github/`). The tests must show each of the first kind waits for Approval (or is refused where nobody can be asked), and that `.gitignore`, `.gitattributes` at the folder's top and `.github/` stay free to change. Say in the report which ways around are known not to be caught (a program the Agent writes and runs itself), as the folder rule already does.

Note: `.gitattributes` at the top of the folder can select a filter, but a filter only runs if a setting names it, and settings live in `.git`, which is now held. So `.gitattributes` stays free.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (1,478 on `main` after 004 and 005, plus yours; if 005 is not on `main` yet when you start, compare with what `main` has), with a test for each line of the threat note.
2. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

**The rule (folder.py).** A new `in_history(path, folder)`: the path is inside the Workspace's folder and some part of it *below* the folder is a hidden-history name. A part counts when, lower-cased, with trailing dots and spaces cut and anything from a `:` on cut, it is `.git` or `git~<digits>`. So `.git`, `.GIT`, `.git.`, `.git::$INDEX_ALLOCATION` and the short name `GIT~1` count (all of them reach `.git` on Windows); `.gitignore`, `.gitattributes`, `.github` do not. Any depth, so the `.git` file of a copy or a nested project under the folder counts too.

- `Outside` gets `history: bool = False`. `outside()` keeps its first pass (a place outside the folder wins, unchanged), then a second pass: the first place in the folder's history gives `Outside(..., history=True)`.
- File tools: the paths Hermes's own resolver gives (it already follows `..` and links), so a link that leads into `.git` is caught.
- Terminal: the same word positions that are read today (a changing program's words, `cd` and its kin, after an arrow, `workdir`). Today a plain relative word (`.git/config`) is skipped because it cannot lead outside; for this pass such a word is joined to the work's folder, and also followed through links with `os.path.realpath`, and judged by `in_history`. The first pass (`command_paths`) is not changed, so nothing new is held as "outside". One small refactor: the word-walking loop moves into a helper both passes share.
- Work in no Workspace stays unheld, as today.

**The words.** `explained()` for history: `An Agent wants to change the hidden history of this folder: <path>. This work is in the Workspace "<name>", whose folder is <folder>. A change there can make a program run the next time the history is read.` `refusal()` for history tells the Agent the same and not to try another way. The card keeps `FOLDER_MARK` as its first line and kind `folder`: the screens find the card by that line (`approval.tsx:291`, `hermes.tsx:350`) and screens are out of scope. So the card's first line still says "outside the Workspace's folder", with the plain sentence under it. I think that is acceptable for now; a later screen change can add its own mark. guard.py needs no change: it already uses `held.explained()` and `held.refusal()`.

**Slices, each test first.** (1) `in_history` and the names, with `.gitignore`/`.gitattributes`/`.github` free. (2) File tools through `outside()`: write, patch update/add/delete/move into `.git`, `.GIT`, `./sub/../.git`, a junction to `.git` (made with `_winapi.CreateJunction`, no admin needed), a `.git` file of a copy in a sub-folder. (3) Terminal: `echo x > .git/config`, `Set-Content .git/config`, `cp`/`mv`/`Copy-Item` into `.git/hooks/pre-commit`, `cd .git`, `workdir=.git`, through a junction. (4) The guard: asks with the history words on the card; refused in a Task, unattended and with Approvals off; reading `.git/config` not held. (5) VERSION 55 → 56.

**Risks.** `cd .git` followed by a read is held too (cd is counted as "runs from"); rare and cheap. `realpath` touches the disk once per relative word of a changing command; small.

**Known not to be caught (goes in the report).** A program the Agent writes and runs (`python -c "open('.git/config','w')"`), any program not on the changers list that writes a file it is not told by an arrow, and **`git config core.fsmonitor <program>`**, which writes `.git/config` without naming it. That last one is the easiest way around. **Question for the orchestrator:** may I also hold `git config` when it writes (no `--get`, `--get-all`, `--get-regexp`, `--list`/`-l`, `--show-origin`, `--show-scope`), plus `git -c`/`--config` on `clone`/`init`/`submodule`? That widens "what counts" beyond the brief, so I will not add it without a yes.

**The check.** Done-when 1 and 2 as written, then the fast loop's add-on tests and the engine-untouched diff. Screens are untouched, so typecheck, lint and vitest are not needed; I will run them anyway if asked.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
