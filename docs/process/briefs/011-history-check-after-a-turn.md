# 011: Joyfillia looks at a folder's hidden history after an Agent's tool call (stage 3, phase 2, third part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

Reading an Agent's command before it runs can never catch every way to write a folder's hidden `.git`. An archive extracted into the folder gets past it, and so does a program the Agent wrote itself. So after each tool call an Agent makes in a Workspace, Joyfillia looks at the history itself. If a hook or an unsafe setting has appeared that was not there before, Joyfillia puts it out of action at once and asks the Owner, on the Approvals screen, whether to keep it.

## Read first

- `docs/decisions/ledger.md`, 21 November 2026: the ruling "reading an Agent's command is a tripwire, not the wall"
- `docs/process/briefs/009-review-guard-the-folders-history.md`, "Report", F4: the ways around that this job answers
- `joybot-engine/addon/joybot/guard.py`:
  - `after_tool` (line 712)
  - how hooks are registered (line 783)
  - how a held call becomes a card
- `joybot-engine/addon/joybot/history.py`:
  - `UNSAFE_SETTINGS` (line 57): the settings that make git run a program
  - `_own_settings` (line 146): how they are read safely
- `joybot-engine/addon/joybot/outside.py`: how a card's words are made
- `docs/engineering/stage-3-ground.md`, section 1: copies under `.worktrees/` share the folder's history

## In scope

- A new `joybot-engine/addon/joybot/history_watch.py`
- A call to it from `after_tool` in `guard.py`
- Card words in `outside.py`, if needed
- A door in `dashboard/plugin_api.py`, if the Owner's answer needs one
- Tests in a new `joybot-engine/tests/test_history_watch.py`
- `joybot-engine/addon/joybot/VERSION`: raise it from 55 to 58 (briefs 007 and 010 take 56 and 57)
- "Approach" and "Report" in this file

## Not in scope

- The reading of commands in `folder.py`: brief 007 is changing it.
- `history.py`'s behaviour. Read its list; do not change it. If it must export something, ask first.
- Every screen, beyond what the existing Approvals screen already shows for a card.
- The engine's folders.
- Existing tests: add, do not change.
- CI config, and lint and type rules.

## Constraints

- **What is looked at.** For each Workspace folder the call could have touched (the folder the work runs in):
  - its `.git`, which may be a folder or a file pointing to one
  - any history that a copy under `.worktrees/` points to
  - in each history: files in `hooks/` other than git's own `*.sample` files
  - settings from `UNSAFE_SETTINGS`, in the history's own config and in any file its config includes
- **Speed.** Look at a few files' times and sizes only. Run no git process when nothing has changed.
- **What was there before** is remembered per folder. The first look records it and holds nothing.
- **When something new appears** after an Agent's tool call:
  - Put it out of action at once, in a way that can be undone exactly: rename a hook aside, or move a setting aside with its value kept.
  - Show a card that asks: "An Agent's work added something to this folder's hidden history that would make git run a program", with what it is and where.
  - Keep puts it back and remembers it. Remove deletes it.
- **Where nobody can be asked** (a Task, a schedule, Approvals switched off): it stays out of action, and the Chief of Staff says so once in Needs you.
- **Not held:** Joyfillia's own history module, and the Owner's own changes made outside an Agent's turn.
- **A failure to look** is written to the log in plain words and never blocks the Agent's work. Nothing from the folder is printed whole into the log.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `. .\activate.ps1`

  Other workers run tests on this computer: run only the add-on's tests, never the full `test:ui`.

## Threat note

What could go wrong:

- An Agent plants any of these, by any means (an archive or a program it wrote included), and the Owner's own terminal git or the engine app later runs it:
  - `hooks/pre-commit`
  - `core.hooksPath`
  - `core.fsmonitor`
  - `core.sshCommand`
  - a filter
  - `include.path`
- The watch misses a copy's history or an included config.
- The watch is slow enough to be felt on every call.
- Undoing "out of action" loses a hook the Owner put there himself.

The tests must show that:

- each planted kind is put aside and gets a card after one tool call
- a hook that was there before is untouched
- Keep restores it byte for byte
- a call with nothing new runs no git process

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_watch.py -q -p no:cacheprovider` passes, with a test for each line of the threat note.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 21 November 2026 by the builder (Opus 5.5). Three points need a yes before code, because they go past "In scope": **A**, **B** and **C** at the end.

### What is found, and how

- **Which folders.** Every Workspace folder that has a `.git` (from `books.store.workspaces()`), not only the one the call runs in. An Agent that works elsewhere can still write into a Workspace folder by a whole path, and the cost is a few `os.stat` calls per folder.
- **Which histories, per folder:**
  - its `.git`: a folder, or a `gitdir:` file that points to one;
  - every `.worktrees/*/.git`, read the same way;
  - for each history, its common history (the `commondir` file), because hooks and the main config live there.
- **What counts as an item:**
  - every entry of `hooks/` that is not `*.sample`, known by name and the SHA-256 of its bytes;
  - every setting matching `history.UNSAFE_SETTINGS` (imported, not changed), known by file, key and value. The files are `config`, `config.worktree`, and every file an `include.path` or `includeIf.*.path` names, followed to depth 5 and safe from loops.
- **Reading settings.** `git config --file <one file> --null --list`: a list in, nothing through a shell, a 10-second limit, and the environment cleaned of `GIT_*`. With `--file`, git follows no include by itself. I follow them in Python. The key keeps its capitals, so it can be unset exactly.
  - Rejected: parsing the config text myself. Its syntax has quotes, continuation lines and subsections, and a parser that is wrong in one place is a way around.
- **Speed: a fingerprint first.** For each history it is `(path, size, mtime_ns, file id)` of:
  - the `.git` pointers;
  - the `.worktrees/` folder and its entries;
  - `hooks/` and each entry in it;
  - every config file above.

  Same fingerprint: nothing is read and no git runs. Only a changed fingerprint leads to reading the files and running `git config`.

### When it looks, and whose change it is

1. **Before each tool call** (`before_tool`), stat only. The fingerprint is compared with the one remembered for the folder.
   - Same: the items remembered are this call's "before".
   - Different: the folder changed between tool calls. That is the Owner, Joyfillia's own Save or Undo, or the engine's app. It is read once and absorbed, never held.
   - The fingerprint and items are kept in memory for this one call.
2. **After the call** (`after_tool`).
   - Fingerprint unchanged since this call's "before": done.
   - Changed: the items are read. **New = items now − this call's "before"**, each put out of action (below). One card for the look.
   - The folder's memory is then set to what is there now, with what was held left out.

Each Agent compares with its own "before". So two Agents working in one folder at once cannot hide each other's plant: the one who planted it still sees it as new. The worst case is that the card names the other Agent.

When no "before" exists (the first look in this program, or `before_tool` failed), the remembered items stand in. With no memory at all, the call is recorded and nothing is held, as the brief says.

The memory is kept per folder in the store's settings, under `history_watch:<workspace id>`, as JSON. Every Agent's program and the dashboard share it. No new table.

### Putting aside, and the Owner's answer

- **A hook** is moved by `os.replace` into `<that history>/joyfillia-held/<hold id>/<name>`. Git never reads that folder.
  - It is a rename on the same drive, so the bytes and the file itself are kept. A link is moved as a link.
  - **Keep** moves it back. It is refused in words if something now sits at that name: nothing is ever overwritten.
  - **Remove** deletes the held file.
- **A setting** is taken out with `git config --file <f> --unset-all <key>`. Its exact values, in order, go into the hold record.
  - **Keep** writes them back with `--add`.
  - **Remove** only closes the record.
  - Honest limit: the setting and its values come back exactly, but git may leave an empty `[section]` behind. The file's layout is not kept byte for byte. Hooks are.
  - A setting written with no `=` comes back as `= true`, which git reads the same way.
- **An `include.path` that is new** is itself held, and the file it names is not read. One that was there before has its file watched.
- **The card.** One per look, listing every item, through `books.open_request` with `kind="folder"`, so the existing Approvals screen and Needs you label it. The `call_id` is `<tool call id>:history`.
  - Words, made in `outside.py`: the first line is "An Agent's work added something to this folder's hidden history that would make git run a program". Then each item as "hook pre-commit in C:\…\.git\hooks" or "setting core.hooksPath in C:\…\.git\config", and a line saying it has been put out of action: "Approve keeps it, Decline removes it."
  - The values of settings are not shown: they may hold a secret. They pass through the existing redactor all the same.
- **The hold record** is in settings under `history_hold:<request id>`: the folder, and for each item where it was and where it is now.
- **The door.** `POST /history-holds/{request_id}` with `{"choice": "keep" | "remove"}` in `dashboard/plugin_api.py`.
  - It acts only on the paths in the record, never on a path from the request.
  - It checks that the request still waits and that the held file is still under `joyfillia-held`.
  - It closes the request as `approved` or `declined`, and adds a kept item to the folder's memory so it is never held again.
- **Where nobody can be asked** (a Task, a schedule, approvals off): the same card and the same hold. This card does not wait in the engine; it waits on Joyfillia's list, so the Owner can answer it later from Needs you or Approvals. Its words add "Found after work nobody was watching. Nobody was asked at the time." That is the "once" of the brief: one card per look.
- **A failure to look** goes through `guard._note` with plain words, for example "look at a Workspace folder's hidden history" and the kind of error. No file contents go in, and no setting values. The tool call is never blocked.
- **Joyfillia's own history module** is never held. Its doors run between an Agent's calls, so step 1 absorbs what they change. `git init` makes only `*.sample` hooks and safe settings anyway.

### Slices, each test first

1. Fingerprint and items of one history: `.git` folder, `.git` file, `.worktrees/` copies, includes. A call with nothing new runs no git (`subprocess.run` is patched to fail).
2. Before and after: the first look holds nothing; an Owner change between calls is absorbed; two Agents at once.
3. Putting aside and the card: one test for each planted kind in the threat note (`hooks/pre-commit`, `core.hooksPath`, `core.fsmonitor`, `core.sshCommand`, `filter.x.clean`, `include.path`), planted the way an archive would plant it (written straight to disk). Plus a copy's history and a setting in an included file.
4. Keep and Remove: Keep gives the same bytes back (SHA-256 before and after); a hook that was there before is untouched; Keep refuses to overwrite.
5. The door, then the hooks in `guard.py`, then `VERSION` 58.

### Risks I see

- A hook that existed before, overwritten with the same size and its time set back, keeps its fingerprint and is missed. Reading and hashing those few files on every call would close this for well under a millisecond, but the brief says times and sizes only. Told, not done.
- A `.git` inside a subfolder of the Workspace (a nested repo) is not watched. The brief's list does not include it.
- A command that keeps running in the background after its call returns can plant something later. That is caught at the next call that changes the history, or absorbed at the next "before" as if it were the Owner's change. That is a real gap, smaller than today's.
- A worktree pointer aimed at another of the Owner's histories outside the folder: its hooks count as new and are put aside there. That can be undone with Keep.

### Needs a yes (outside "In scope")

- **A. The screen's answer.** Approve and Decline on Approvals and Needs you answer a card that waits inside the engine (`hermes.tsx:383`, `answerApproval`). This card waits only on Joyfillia's list, so they would fail with "That didn't work". The fix is wiring only, with no new look: in `books/useAnswers.ts` and `books/api.ts`, a request whose `call_id` ends in `:history` calls the new door, Approve as keep and Decline as remove. A test goes with it. **Without it the Owner cannot answer the card.**
- **B. Cards must not be lost.** `books.lose_waiting` closes every waiting card at each engine restart, and after a day. A held card would vanish while the thing stays out of action. The fix is one condition in `books.py`: `AND call_id NOT LIKE '%:history'`, with a test.
- **C. One call in `before_tool`** as well as `after_tool`. Without it Joyfillia cannot tell an Agent's change from the Owner's, and two Agents in one folder could hide a plant from each other.

## Report

- **Built:**
  - Before and after every tool call, Joyfillia hashes each Workspace history's hooks and config files, `.worktrees/` copies and includes. git runs only for a changed config file.
  - What a call adds is put aside (a hook to `joyfillia-held/`, a setting unset with its values kept), with one card on Approvals. Keep or Remove go through `POST /history-holds/{id}`, which Approve and Decline now call.
  - As the orchestrator ruled, every setting off an allow-list is held, not only a deny-list: `alias.*` with `!` and `pager.*` are caught. Only what is new is held, so a wider net costs only a card.
- **Commands run** (21 November 2026, after merging `origin/main` at `b881bb98d5`):
  - Done when 1 `pytest joybot-engine/tests/test_history_watch.py`: `39 passed in 44.27s`.
  - Done when 2 `pytest joybot-engine/tests`: `1869 passed, 2 skipped in 528.84s`. Before my work: `1478 passed, 2 skipped`.
  - Done when 3 `git diff --stat v0.23.1 -- agent … ":(top,glob)*.py"`: printed nothing.
  - `pnpm run typecheck`: exit 0. `pnpm run lint`: `0 errors, 380 warnings`, the same count as before my change.
  - `vitest run --project ui src/plugins/joybot`: `71 passed (71) | 1084 passed (1084)`.
- **Threat note to tests:**
  - Each planted kind gets its own test: hook, `hooksPath`, `fsmonitor`, `sshCommand`, filter, `include.path`, alias, pager. A copy's history and an included file are tested too.
  - A hook or setting that was there before is untouched. Keep gives back the same SHA-256. Nothing new means no git (`subprocess.run` patched to fail).
  - Also tested: a same-size overwrite with its time set back is caught.
- **Files changed:**
  - `history_watch.py` (new), `guard.py` (one call before and one after, and no "declined, ask again" note for these cards), `outside.py` (card words), `books.py` (`lose_waiting` skips `:history` cards), `plugin_api.py` (the door), `VERSION` to 58.
  - `test_history_watch.py` (new), `books/api.ts`, `useAnswers.ts`, and their tests.
- **Branch and commit:** `room/011-history-check-after-a-turn-builder-o-wzrp`. Work in `3ae48c037c`, merge of main in `8fefc8462e`.
- **Not done:**
  - A nested `.git` in a subfolder is not watched.
  - A background command that writes after its call ends is taken in at the next "before" as if it were the Owner's change.
  - A hook over 1 MB is known by its size, time and file id, not its hash.
  - After Keep, a setting comes back exactly, but git may move its section within the file.
  - Not tried on the real app.
- **Surprising:**
  - The commit hook's Python lint fails on this PC: `just` runs `bash`, and that resolves to WSL's, which has none. I committed with `C:\Program Files\Git\bin` first on PATH, so the hook ran in full and passed. Nothing was skipped.
  - A fresh worktree needed `pnpm install --frozen-lockfile` (known issue). The lock file is unchanged.
  - A card from a run nobody watched is named after the Agent that ran it, not the Chief of Staff. Its words say nobody was asked.

### Send back 1 (21 November 2026, from review 012)

Read `docs/process/briefs/012-review-history-check.md`, "Report": every finding names its place and its trial. Fix, test-first with the review's own trials:

1. **F1, fail closed.** A config the look cannot parse, a file it cannot open or read, or a git run that times out is itself held: one card saying Joyfillia could not read this folder's hidden history and what it could not read, and the look goes on for the rest. `before()` and `after()` handle each Workspace on its own, so one failure never stops the look at another.
2. **F2.** Config files are hashed whatever their size. A hook over 1 MiB is hashed too, or held as unreadable; never compared by size and time alone.
3. **F3, the ruling (ledger, 21 November 2026).** Drop the difference between "during a call" and "between calls". After the first look, which records what is there, anything new that can run a program is held whenever a look finds it, before or after a call. Only Joyfillia's own history module (Save, Undo all, Bring them back, copies) is taken in, because it says so to the watch. The card says "appeared" rather than "an Agent added", and names the Agent that was last working in the folder, if any.
4. **F4.** `remote.*.url`, `remote.*.pushurl`, `branch.*.remote` and `branch.*.pushremote` come off the allow-list. A new value is held.
5. **F5.** When putting aside fails, the item is still carded, and every later look carries it again until it is gone or kept. Decline tries the removal again and says plainly if it could not. A blocking file Joyfillia did not make (a `joyfillia-held` file, a `config.lock`) is named on the card.
6. **F6.** Watch nested histories below the folder (any `.git` up to 6 levels down, skipping `node_modules` and `.worktrees` themselves), `.git/modules/*`, and worktrees named in `.git/worktrees/*`. Drop the cap of 100 copies; if a cap is needed for speed, more than it is held as unreadable.
7. **F7.** A `gitdir:` or `commondir` pointer is followed only when it resolves inside the Workspace's folder. A pointer that leads out is itself what is held (the `.git` file), and Joyfillia never moves, unsets or deletes anything outside the folder.
8. **F8.** `joyfillia-held` and every held path are checked by what they resolve to (no links or junctions, inside that folder's own `.git/joyfillia-held`), at hold, Keep and Remove. The hash of a held hook is stored and checked before Keep; a changed file is not kept, and the card says so. A setting's Keep writes only to the config file it came from, resolved and checked the same way.
9. **F9.** Add to the allow-list: `remote.*.promisor`, `remote.*.partialclonefilter`, `core.sparsecheckout`, `core.sparsecheckoutcone`, `maintenance.*` except `maintenance.*.command`, `submodule.*.url`, `submodule.*.active`, `branch.*.rebase`, `core.untrackedCache`. `submodule.*.update` stays held.
10. **F10.** A held card is known by a field of its own in the store, not by the end of its call id.
11. **F11** stays as it is (a value lives where the config file already held it); say so in the report.

`VERSION` stays 58. Done when is unchanged. This is the first of at most two send-backs. Commit from the activated PowerShell with Git's bash first on the PATH.

### Send back 2 (21 November 2026, from the re-check by review 012; the last)

The re-check is in `docs/process/briefs/012-review-history-check.md`, under "Re-check". Fix these, test-first with its trials:

1. **N1, fail closed everywhere.**
   - Every directory listing and file open in the look is guarded: `hooks/`, the walk, `.git/modules`, `.git/worktrees` and the copies.
   - A failure is itself a card that names what could not be read, and the look goes on.
   - A nested folder that cannot be listed gets the same card. It is never skipped silently.
2. **N2.** The walk of nested histories runs at the "after" look of every call whose tool can write: file tools, the terminal, and writes into a running shell. The 30-second cache applies only to "before" looks and to calls that cannot write.
3. **N3.**
   - The walk goes 8 levels down.
   - The walk includes each copy under `.worktrees/` and what lies inside it.
   - `node_modules` stays skipped (a written limit).
   - The "too many folders" card cannot be kept away for good. It is a notice raised again at every walk while the folder is over the cap; there is nothing to approve, only to read.
4. **F5's words.** The card no longer says "has put it out of action" next to "not put out of action". It says one true thing.
5. **A card that can no longer be answered,** where its hold record is gone, closes on any answer instead of returning 404.

N4 stays as ruled: a clone or a new remote inside the folder gets a card, and its pull waits until Keep. Say so in the report.

`VERSION` stays 58. Done when is unchanged. This is the last send-back: if a check fails again, stop and report. Commit from the activated PowerShell, with Git's bash first on the PATH.

### Report: send back 1

- **Built:** `history_watch.py` is rewritten to the ruling. After the first look, anything new is held at any look, before or after a call. The card says "Something appeared…" and names the last Agent that worked, or the Chief of Staff if there was none.
  - F1: a file that won't open or parse, or a git run that times out, is itself carded ("Joyfillia could not read …"), and the look goes on. Each Workspace is looked at on its own.
  - F2: every file is hashed in full.
  - F4, F9: the allow-list is changed exactly as the send-back lists.
  - F5: an item that could not be put aside stays on its card, and each look tries again. Decline retries and says plainly when it can't. A blocking `joyfillia-held` file or `config.lock` is named on the card.
  - F6: watched now are nested `.git` up to 6 levels down (not `node_modules`), `.git/modules/*`, `.git/worktrees/*`, and up to 1000 copies (more is carded as unreadable).
  - F7: a pointer is followed only inside the folder. One that leads out is renamed aside, and nothing outside is ever changed.
  - F8: held paths are checked by what they resolve to. A held hook that changed while it waited is not kept: its card is replaced by one that says so.
  - F10: a hold is known by its record in the store (`books.HOLD_KEY` plus the request's number), kept after the answer. `/approvals` sends `hold: true`, and the screen goes by that alone.
  - F11 is unchanged, as ruled: a value is stored where its config file already kept it.
- **Commands run** (21 November 2026, after merging `origin/main` at `44b6737fff`):
  - Done when 1: `67 passed in 64.98s`.
  - Done when 2: `1897 passed, 2 skipped in 350.29s`. A first run gave `1 failed` (`test_api.py::test_a_request_shows_who_asks_what_and_to_whom`, from my new `hold` field). Fixed in `90a43595e7`, so the field is sent only on a hold.
  - Done when 3: printed nothing.
  - `typecheck`: exit 0. `lint`: `0 errors, 380 warnings`. Screens (`vitest … src/plugins/joybot`): `1084 passed`. Ruff (the hook's config): `All checks passed!`
- **Speed, measured on this repository as a big Workspace:**
  - The walk six levels down costs 417 ms, so it is redone at most every 30 s.
  - A look is then 2.6 ms. A small folder takes 2 ms.
  - A brand-new nested history is held within 30 s, not at once. It is tested with the interval set to 0.
- **Branch and commits:** `room/011-history-check-after-a-turn-builder-o-wzrp`. `bd67f47ff3` (send back) and `90a43595e7` (the `hold` field).
- **Not done or changed from the letter:**
  - Item 3, "says so to the watch": only the "start a history" door does this (`taken_in`), and only when there was no `.git` before. Save, Undo all and Bring them back write no hook or setting, so they need nothing. Joyfillia has no module of its own that makes copies.
  - A card about something unreadable that the Owner Approves is remembered until the file changes.
  - A pointer that leads out, and that was already there at the first look, is known: the history it leads to is not watched.
  - The tests for this send-back were written alongside the rewrite, not each seen failing first.
  - Not tried on the real app.
- **Surprising:** none.

### Report: send back 2

- **Built:**
  - N1: every folder listing in the look is guarded: `hooks/`, the walk, `.git/modules`, `.git/worktrees` and `.worktrees/`. A folder that cannot be listed is itself carded ("Joyfillia could not read …: it could not be listed"), and the look goes on. A nested folder that cannot be listed is carded too, never skipped.
  - N2: the "after" look of every call whose tool is not on the guard's list of tools known only to read walks the folders below at once. This is wider than file tools, the terminal and a running shell: it fails toward walking. "Before" looks and reading calls take the last walk, at most 30 s old.
  - N3: the walk goes 8 levels down and includes each copy under `.worktrees/` and what lies inside it. `node_modules` stays skipped, a written limit. "Too many folders" is a notice: never remembered as known, carried while its card waits, and raised again at the next look once it is answered, however it is answered.
  - F5's words: the card's last line is one of three true lines: all out of action, some (what is marked is still active), or none.
  - A card whose held file is no longer where Joyfillia put it closes on any answer. Nothing is touched, and the answer lists it under `not_found`. A request with no hold record at all still returns 404: without the record, nothing says it is a hold (F10).
  - N4 stays as ruled: a clone or a new remote inside the folder gets a card, and its pull waits until Keep.
- **Commands run** (21 November 2026, after merging `origin/main` at `7f5bdbc700`):
  - Done when 1: `79 passed in 48.33s`.
  - Done when 2: `1909 passed, 2 skipped in 389.50s`.
  - Done when 3: printed nothing.
  - `typecheck`: exit 0. `lint`: `0 errors, 380 warnings`. Ruff (the hook's config): `All checks passed!`
  - Screens (`vitest … src/plugins/joybot`): `71 passed (71) | 1084 passed (1084)`.
- **Speed, measured on this repository as a big Workspace:** a walk takes 276 ms, paid once per writing call, at its "after" look. Every other look takes 2 ms. A small folder takes 1 ms per look.
- **Trials as tests:** T13 and T14 (an unlistable folder) are imitated by making `os.scandir` refuse those paths, not by `icacls`. T17b, T4b and T4c (nested plants), T16 (too many folders) and T6 (the stuck card) each have a test.
- **Branch and commit:** `room/011-history-check-after-a-turn-builder-o-wzrp`, `9b521aaeda`.
- **Not done:** not tried on the real app. Three of my own earlier tests changed with the new timing, because a nested plant is now held at its own call. I restored this brief's "Report: send back 1", which the copy on main had dropped.
- **Surprising:** none.

## Verification

21 November 2026, orchestrator.
- Review 012 found F1 to F11 (sent back once); its re-check found N1 to N4 (sent back a second time); its final check ran T13, T13b, T14 with real `icacls` denials, T17b, T4b, T4c and T16, all passing, with no blockers.
- After send back 1, at `f0f9e8340a`: `1897 passed, 2 skipped`; the engine untouched.
- After send back 2, at `105e4d2333`, in the worker's worktree: `1909 passed, 2 skipped in 349.17s`; the engine diff printed nothing; typecheck exit 0; lint `380 problems (0 errors, 380 warnings)`; joybot vitest `Test Files 71 passed (71)`, `Tests 1084 passed (1084)`. No existing test weakened.
- Real app, after installing the add-on and restarting the engine (Approvals empty before), in Workspace "Zz check": a call by Shema took the first look; a `pre-commit` hook planted by hand between calls was moved into `.git/joyfillia-held/` at Shema's next call, and one card stood on Approvals: "Something appeared in this folder's hidden history that would make git run a program: hook pre-commit in …\zz-roadmap\.git\hooks. Joyfillia has put it out of action." Decline removed it: `hooks/` and `joyfillia-held/` empty after.
- Seen wrong on the real app, for a follow-up on screen words: the card's head says "Shema wants to change this" and "Outside the folder"; Shema shows "Waiting for your Approval" in the list and on every Workspace she is in, though she waits for nothing.
Accepted. Written limits: in the report and in the reviews.
