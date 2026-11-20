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

Commit `4ff9d83555` on `room/007-guard-the-folder-s-history-builder-o-6uyg`. Approach approved 21 Nov with the `git config` extra.

- **Built (`folder.py` only; guard.py and outside.py needed no change).** `in_history(path, folder)`: a part below the folder is `.git`, read the way Windows reads it (any capitals, trailing dots/spaces, `::$INDEX_ALLOCATION`, short name `GIT~N`, a dot-pattern like `.g*`), at any depth. `Outside.history` gives its own card sentence ("An Agent wants to change the hidden history of this folder: <path>. …") and refusal. `outside()` judges a place outside the folder first, unchanged, then the history: file-tool paths, and terminal words in the positions already read, plain relative words now joined to the folder and followed through links. Git: `git config` that writes (flags `--add/--unset*/--replace-all/--rename-/--remove-section/-e`, verbs `set/unset/rename-section/remove-section/edit`, or key plus value; any scope, `--global` too) and `clone`/`init`/`submodule add` with `-c`/`--config`. I also held `--template` on these: it copies hooks into the new `.git`. That is one step past the approved list; take it out if unwanted. Commit, add, checkout, merge, plain clone/init and `git -c … log` stay free.
- **Card.** First line stays `FOLDER_MARK` with kind `folder`, so the screens still find it; the plain sentence is the line under "Change <path>".
- **Tests.** New `test_folder_history.py`, 154 cases, one or more for every threat-note line: file tool, patch (update/add/delete/move both ways), `>`/`>>`, `Set-Content`/`Add-Content`/`Out-File`, `cp`/`copy`/`Copy-Item`/`mv`/`Move-Item`/`rm`, `.GIT`, `./site/../.git`, a junction, a copy's `.git` file, `cd .git`, `workdir`; the guard asks, and refuses in a Task, unattended and with Approvals off. Free: `.gitignore`, `.gitattributes`, `.github/`, `.gitmodules`, reading `.git`, `rm -rf *`. No existing test changed.
- **Known not caught.** A program the Agent writes and runs (`python -c "open('.git/config','w')"`); a program off the changers list that writes a file it is not pointed at by an arrow; a command behind another (`cmd /c git config …`, `bash -c`); a path in a variable (`d=.git; echo > $d/config`); a link to `.git` used by a terminal command when the link's own path is not followed (it is, via `realpath`, for existing links). Over-held: `cd .git` followed only by a read; any write in a nested project's `.git`.
- **Not done.** Guard's "declined/ran out" notes to the Agent still say "outside the Workspace's folder" for a history change (wording only).

Checks, 21 Nov 2026, in this worktree:
- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` → `1581 passed, 2 skipped in 388.22s`. Before my change: `1427 passed, 2 skipped` (005 is not on this base; `main` has 1427, not 1478).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` → printed nothing.
- Commit hook `lint python` → `All checks passed!`. Typecheck, lint and vitest of the screens: not run, no screen file changed.

Surprising: `VERSION` on this base was 54, not 55 (005 likely raises it to 55). I set 56 as the brief says, so merging 005 after this will conflict on that one line. A commit from Git Bash fails its hook (`just: command not found`); from the set-up PowerShell it passes.

### Send back 1 (21 November 2026, from review 009)

Read `docs/process/briefs/009-review-guard-the-folders-history.md`, "Report": every finding names its place and its examples. I reproduced F1, F2, F3 and F10. Fix, each with tests that use the review's own examples:

1. **F1.** A redirect with no space (`x>.git/config`, `>>`, `>|`, `>&`, `2>`) is read like the spaced one.
2. **F2.** git's path options whose value lands in the history are held: `--output`, `--prefix`, `--work-tree`, `-o` (`git show`, `git diff`, `git archive`, `git format-patch`, `git checkout-index`). `--separate-git-dir` is held always: it moves the history where the name rule cannot see it. A `.git` file's `gitdir:` target counts as history too, where it is inside the folder.
3. **F3.** Leading `NAME=value` pairs and the wrappers `env`, `sudo`, `command`, `time`, `nohup`, `xargs`, `wsl`, `Start-Process` (`-ArgumentList`) are looked through before the program is read. A `GIT_DIR` or `GIT_CONFIG*` value in the history counts as naming it.
4. **F5.** The text after `cmd /c`, `cmd /k`, `powershell`/`pwsh -c`/`-Command`, `bash -c`, `sh -c` is read as a command of its own, quoted or not.
5. **F6.** A parenthesised or quoted path, `(".git/config")`, is read as a path, not a command.
6. **F7.** `curl -o`/`--output`, `wget -O`, `Invoke-WebRequest`/`iwr -OutFile`, `Tee-Object`, `perl -i`, `awk -i inplace`, `Export-Csv`, `Set-Item`, `certutil` with a path, and `dd of=` are read as writers.
7. **F8.** `guard.py`: a terminal call that is also a send is still held to the folder and its history; when both apply the Owner sees one card naming both, or the history card first. Your choice; say which.
8. **F9.** `guard.py`: `process_manage` with `action=write` is read like a terminal command.
9. **F10.** Free again: `git config user.name|user.email|pull.rebase|init.defaultBranch|core.autocrlf` (a key outside `UNSAFE_SETTINGS` in `history.py`, written to the folder's own settings), `--exclude=.git`/`--exclude .git`/`/XD .git` as values, copying out of `.git`, and `rm -rf .[a-z]*` / `./.*` are held as outside-the-folder deletes only if they already were before 007, else free of the history card. Keep every setting in `UNSAFE_SETTINGS` held.
10. **F11.** The card's headline for this case is "An Agent wants to change the hidden history of this folder"; `--global` and `--system` say "git's settings for you" and "git's settings for every user of this PC" without "of this folder"; a `\?\` path to `.git` is read as history.

Not in this send-back: F4 (archives and copies of a whole folder into the root). It is a written limit, answered by a later job that checks the history itself after an Agent's turn. Say so in your report's known gaps.

`guard.py` and `outside.py` are in scope as before. `VERSION` stays 56. This is the first of at most two send-backs. Done when is unchanged.

#### Report, send back 1

Commit `b02a5cccd0` (after merging `origin/main`, nothing else resolved). Items 1 to 10 done, each with the review's examples as tests (148 new cases in `test_folder_history.py`).

- **1 F1.** An unquoted `>` starts a word of its own; `>|`, `>&`, `2>`, `>>` stay one arrow.
- **2 F2.** `--output`, `--output-directory`, `--prefix`, `--work-tree` (global too), `-o` and `-oX` are judged by the history rule; so is a target folder of `clone`/`init`/`worktree`/`submodule`/`bundle` (`git clone url .git/hooks`). `--separate-git-dir` is always held. A `gitdir:` in the `.git` file of the folder, or of a folder between it and the path, counts as history when it points inside the folder.
- **3 F3.** `NAME=value`, `env`, `sudo`, `command`, `time`, `nohup`, `xargs` are looked through with the send rule's own `_unwrapped` (`outside.py`), plus `wsl` and `Start-Process`/`saps`/PowerShell's `start` (`-FilePath`, `-ArgumentList`, `-RedirectStandard*`). `GIT_DIR`, `GIT_WORK_TREE`, `GIT_CONFIG*` given as `X=`, `$env:X =`, `export`, `set` count as naming their value. Behind `xargs`, `git config key` counts as a write of an unknown value.
- **4 F5.** The shell's inner command is read with the send rule's `_shell_command`, three deep.
- **5 F6.** A quoted path alone in parentheses is read as that path.
- **6 F7.** Option writers: `curl -o/--output/--output-dir/-D/-c`, `wget -O/-o/-P`, `-OutFile`, `7z -o`, `dd of=`. Every-word writers: `Tee-Object`, `Export-Csv`, `Set-Item`, and `perl -i`/`awk -i inplace`. `certutil` and `Expand-Archive` count for the history only, so reading an archive from outside is not held as outside.
- **7 F8.** One card: the history (or folder) card, with its headline, plus the line "It also sends something outside: <the send's line>". Refused where nobody can be asked.
- **8 F9.** `process_manage` with `write`/`submit` is read as a terminal command.
- **9 F10.** `git config` that writes a key outside `UNSAFE_SETTINGS` to the folder's own settings is free (`--remove-section` too, unless the section holds an unsafe key). `--rename-section` and `edit` stay held, as do `--global` and `--system` with any key. A settings file outside the folder is held as outside. Excluding values (`--exclude[=]`, `-Exclude`, `/XD`, `/XF`) are no place. A copy is judged by its destination. A pattern that also takes `.a` or `.x` (`.*`, `.[a-z]*`) is not aimed at `.git`.
- **10 F11.** `Send.headline` (new optional field in `outside.py`) is the card's line under the mark; the path is the next line. The first line stays `FOLDER_MARK` and the kind stays `folder`, for the screens. `\\?\`, `//?/` and `\\.\` are read as the plain path.
- **007 tests changed, all mine from this brief:** F10 moved `--unset-all a.b`, `--replace-all a.b`, `--add alias.x`, `remove-section a`, `--type bool core.bare`, `git config a.b c` from held to free (held cases now use unsafe keys). F11 changed the words in two tests.

**Known gaps:** F4, archives and copies of a whole folder into it (`tar -xf`, `unzip -d .`, `Expand-Archive -DestinationPath .`, `robocopy tpl . /MIR`, `cp -r tpl/. .`). This is a written limit, answered by the later check of the history itself. Also not caught: a program the Agent writes and runs; PowerShell's `-EncodedCommand` and `-File`; a path held in a variable (`$d/config`); bundled short flags (`curl -sSo .git/x`); a subexpression (`(Join-Path . .git)`); a `.git` file below the folder that is not on the path's way and points elsewhere in it. Over-held: `cd .git` followed by a read, and `GIT_DIR=.git git status`. The guard's "declined/ran out" notes still say "outside the Workspace's folder".

Checks, 21 Nov 2026, on `b02a5cccd0`:
- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` → `1729 passed, 2 skipped in 496.04s` (1581 before).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` → printed nothing.
- Commit hook `lint python` → `All checks passed!` (its first try found an unused name, which I fixed).

### Send back 2 (21 November 2026, from the re-check by review 009; the last)

The re-check is in `docs/process/briefs/009-review-guard-the-folders-history.md`, "Re-check". I reproduced N1: `git config alias.st '!evil'` and `git config pager.log evil` are free at `b02a5cccd0`. Fix, test-first with the re-check's examples:

1. **N1.** In `folder.py`, a `git config` write is free only for keys on an allow-list of harmless keys: `user.name`, `user.email`, `pull.rebase`, `pull.ff`, `init.defaultBranch`, `core.autocrlf`, `core.eol`, `core.ignorecase`, `core.safecrlf`, `merge.ff`, `push.default`, `push.autoSetupRemote`, `fetch.prune`, `color.*`, `branch.<name>.remote`, `branch.<name>.merge`. Every other key is held, `alias.*`, `pager.*` and `user.signingkey` included. A `--file`/`-f` target is always judged by its path with `in_history` as well. `history.py` is not changed.
2. **N2.** The card puts "It also sends something outside: …" before the path, or cuts the path rather than the send line, so the send is always on the card.
3. **N3.** `_moved_histories` (and any reading that can meet a NUL) treats `ValueError` like `OSError`, and a path it cannot read is held, never let through.
4. The `--system` sentence that repeats itself ("… is git's settings for every user of this PC") reads once.

Everything else in the re-check stays a written limit in your report. `VERSION` stays 56. Done when is unchanged. This is the last send-back: if a check fails again, stop and report.

#### Report, send back 2

Commit `3ced8d1cff`, after merge `220a654681` of `origin/main` at `1b3e48c332`. That merge had two conflicts. In this brief I kept both sections. In `VERSION`, `main` had 55 (from 005); I kept 56, as the brief says. Nothing else changed in the merge.

- **1 N1.** `folder.SAFE_SETTINGS` holds exactly the allow-list given above. A local `git config` write is free only for those keys. `--remove-section` is free only for a section the list covers in full (`color`). Every other key is held, including `alias.*`, `pager.*`, `user.signingkey`, `remote.*` and `branch.<name>.description`. A `--file`/`-f` target is also judged by its place, so `--file .git/hooks/pre-commit user.name x` and `--file .git/config user.name x` are held. `--global`/`--system` stay held for any key. `history.py` is untouched and no longer imported.
- **2 N2.** The line "It also sends something outside: …" now comes first in the card's body, before the path. A test with a 700-letter path checks that the send stays on the card.
- **3 N3.** `_moved_histories` catches `ValueError` along with `OSError`. A path with a NUL in it (file tool, patch, `workdir`) is held as history, and is never let through. A test checks this through the guard as well.
- **4.** The refusals now read, for example: "<path> is in the hidden history of that folder, so it is not changed…", "<path> holds git's settings for you…" and "Git's settings for every user of this PC are not changed…". Each says it once.
- **Tests:** 50 new cases. Three of my send back 1 cases changed because N1 changes their answer: `--file .git/config user.name X` and `--remove-section user` are now held and moved to the N1 list; `--add remote.origin.fetch` was swapped for `--add color.diff.meta`.

**Written limits:** everything in the re-check outside N1 to N3, plus my own list below.
- **F4:** archives and whole-folder copies into the folder.
- **Wrappers not looked through:** `doas`, `gsudo`, `runas`, `busybox`, `script -c`, `flock`, `unbuffer`, `watch`, `chroot`, `parallel`, `builtin cd`.
- **Code run in ways not read:** `Invoke-Expression`/`iex`, `& { }`, `ForEach-Object { }`, `Invoke-Command`, `eval`, a pipe into a shell, `bash <<<`, `-File`, `-EncodedCommand`, and `sc` as `Set-Content`.
- **Paths that are built or hidden:** `(Join-Path …)`, joined strings, a path in a variable.
- **Writers not read:** `sort -o`, `pip install -t`, `npm --prefix`, `zip`/`7z a`/`Compress-Archive` into `.git`, `scp`, `xz`, bundled short flags (`curl -sSo`), and `echo k v | xargs git config`.
- **Typed in pieces:** text typed into a running shell is read one piece at a time.
- **`.git` file not followed:** a nested copy's `.git` file that points outside that copy.
- **Over-held:**
  - `tar -czf x.tgz .git`, `sed -n p .git/config`, `cd .git && ls`, `GIT_DIR=.git git status`.
  - Any setting not on the list.
  - A NUL path gets the history card even when it is not in `.git`.
- **Free:** `rm -rf .*` can delete `.git`, but it plants nothing.
- **Wording:** the guard's "declined/ran out" notes still say "outside the Workspace's folder".

Checks, 21 Nov 2026, on `3ced8d1cff`:
- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` → `1830 passed, 2 skipped in 318.19s`. This count includes the tests that came with `main`, so it can't be compared with 1729.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` → printed nothing.
- Lint: `& $env:__HERMES_TEST_PYTHON -m scripts.code_health.ruff_runner check --config ruff.pre-commit.toml` (the hook's own lint) on `folder.py`, `guard.py` and `test_folder_history.py`, run just before the commit with no change after it → `All checks passed!`.
- **The commit hook did not run** for `3ced8d1cff` or the report commits, although I committed from the set-up PowerShell: it said `Can't find lefthook in PATH`. The shared hook file (`D:/VIBE CODING/Joyfillia/.git/hooks/pre-commit`, shared by every worktree) now points to a lefthook in `C:/Users/WD/AppData/Local/Temp/jf-push005/…`, a folder that is gone. Another thread rewrote it after my send back 1 commits, whose hook did run. I did not touch it, because it is not mine. Reinstalling lefthook from the main checkout should fix it.

## Verification

21 November 2026, orchestrator.
- First report: `1581 passed, 2 skipped`; review 009 found ways around (F1 to F11); I reproduced F1, F2, F3 and F10. Sent back.
- After send back 1, at `b02a5cccd0`: `1729 passed, 2 skipped`; engine untouched. The re-check found N1 to N3; I reproduced N1. Sent back.
- After send back 2, at `c6f42e8f65`, in the worker's worktree: `1830 passed, 2 skipped in 663.84s`; the engine diff printed nothing; ruff on the changed Python files `All checks passed!` (the worker's commit hook did not run, see known issues). Through `folder.outside()`: `alias.st '!evil'`, `pager.log evil`, `--file .git/hooks/pre-commit`, `echo x>.git/config` and a NUL path HELD; `git config user.name X`, `pull.rebase false`, `git status`, `echo hi > notes.txt` FREE.
- The diff adds one test file and changes no existing test; scope is `folder.py`, `guard.py`, `outside.py`, `VERSION` 56 and this brief.
Accepted, with the written limits in the report; the history check after a tool call (011) is the second layer.
