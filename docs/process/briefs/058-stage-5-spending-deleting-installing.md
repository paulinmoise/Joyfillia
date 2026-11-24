# 058: the guard's new kinds: spending, deleting, installing (stage 5, phase 3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, "The guard's new kinds: spending, deleting, installing", as corrected after the second reading** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Your phase owns the guard's shared list of rule checks (the seam) and merges first; phases 4 and 6 add one entry each after you. Make the seam so that an entry is one line and its order is explicit.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests the way brief 057 proved (52 seconds, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import sys;print(sys.executable)"`, then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. The whole add-on suite takes about three minutes there: run it before you report, and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail on Linux on main too; say which failures are yours, which are not).
- What only Windows can prove (paths, junctions, short names, labels, a program at Low): write the test, let it skip off Windows with a reason, and list every such test under "Not done" so the orchestrator runs it on Windows. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build the add-on part only, and say under "Not done" exactly what is left, unless `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes: then build it all.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part: test_actions.py test_guard_actions.py, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner module, files and check stand. Below is only where the plan is silent.

- **The seam.** `guard.RULES`, a tuple of checks run in that order, one line each (`actions.check,  # phase 3`). A check takes one `actions.Call` (tool, args, agent, conversation, Task, call id, books, the Agent's data folder, the hook's own arguments) and gives back `None`, `actions.Ask` (one of the four kinds of card) or `actions.Refuse` (words that refuse the call). The first `Refuse` ends the call. Asks only add up: no check can take back another's, so nothing later relaxes a spend. A spend heads the card and the other asks are named under it. The seam runs after the checks that are there today (Budgets, read only, the look and the wall). A send or a change outside the folder that comes with the same call is named on the same card. Where nobody can answer, the call is refused in the card's own words and kept on the list, as a send is.
- **The card.** One card with the send's first line (`CARD_MARK`), because the plugin answers from Approvals only those cards whose first line it knows (`hermes.tsx:374`, not this phase's file). The second line is the headline ("Delete 3 files in MenyaAI"). A first line of its own is left for the plugin: see Report.
- **"Can be brought back".** History: the folder's history is kept, the file is in its last save (`git ls-tree HEAD`), and it is not among the changes since that save. Versions: the newest version kept holds exactly what the file holds now. The plan says "an earlier version kept". I took the stricter reading: an older version does not bring back what the file holds now. Both are asked through the existing routes (`history._run`, as `history_copies`, `history_online` and `worker_wall` already do, and `versions.listed`/`read`). No line of `history.py` or `versions.py` changes. Anything that cannot be told asks: a pattern or variable that cannot be expanded, a git error, a folder with too many files.
- **When the guard's hook fails.** The fallback also reads installs and deletes without looking at the disk, so it asks for both.

**Answers to the brief's two questions.** Today's problem: deletes that cannot be undone and installs get a card. The seam and the spending card are ready for phases 4, 6 and 13. The next change: phases 4 and 6 add one line to `RULES` and build `Ask`/`Refuse` through `actions`' constructors (`actions.spending(...)`, `actions.first_login(...)`). They do not need to read the guard.

## Report

**Commit** `8fc60b08ae` on `room/058-stage-5-the-guard-s-new-kinds-builde-yvfa`. Files: `actions.py` (new), `guard.py`, `VERSION` 66→67, `tests/test_actions.py`, `tests/test_guard_actions.py`, `i18n/en/approvals.ts`, `screens/Approvals.test.tsx`.

**Built.** `actions.py` reads a terminal command, a command typed into a running shell, or a patch. It says what the step installs (for the computer, for the Owner, a skill, a plugin, a connector) and what it deletes. A file that is not in the last save unchanged, and that has no version holding what it holds now, asks. So does a word that cannot be told (`$X`, `` `…` ``, `{}`, `xargs`), a git history it will not use, more than 2000 files, or records that will not open. A worker's copy never asks. The four cards are `spending`, `deleting`, `installing` and `first_login`. Where nobody can answer, the step is refused in its kind's own words and kept on the list. The spend card cannot be relaxed: an ask can only be added, never taken back. A pattern also matches hidden entries, so `Remove-Item * -Force`, which takes `.git` with it, asks.

**The interface for phases 4, 6 and 13.** Add one line to `guard.RULES` (a tuple, run in order). A check takes an `actions.Call` (tool, args, agent, session_id, task, call_id, books, home, hook) and returns None, an `actions.Ask` or an `actions.Refuse`. The first `Refuse` ends the call. A spend heads the card (`actions.joined`). The card is built by `actions.spending(amount, where)` and `actions.first_login(site, agent_name)`. A check that raises refuses the call (`COULD_NOT_CHECK`) and is noted.

**Check, its test part** (the phase's list): `pytest test_actions.py test_guard_actions.py test_guard.py test_outside.py` → `348 passed, 2 skipped in 2.98s`. Alone: `170 passed, 2 skipped`. Joybot vitest: `Test Files 82 passed, Tests 1187 passed`. Typecheck: exit 0, run with `NODE_OPTIONS=--max-old-space-size=4608` because the default 2 GB heap ran out here. Lint: `0 errors, 380 warnings`, none in my files. Engine check: prints nothing.

**Whole add-on suite, same sandbox.** `origin/main`: `14 failed, 2496 passed, 43 skipped`. Mine: `14 failed, 2666 passed, 45 skipped`. Failures that are not mine:
- 8 on both: the long-path, link and junction tests, plus `test_history_online` finding 6.
- The rest are all in `test_history_copies.py` and `test_team_api.py`, and they swing from run to run on main itself (10, then 9 failed; mine 11, then 9). Neither file runs my code.

None of the failures is mine.

**Not done.**
- (a) The detail heading still says "X wants to send this" for the four kinds. The strings are in `approvals.ts` (`asksSpend`, `asksDelete`, `asksInstall`, `asksLogin`, `spendLine`), but they need `books/api.ts` (add the kinds to `RequestKind`; the test casts them until then), `books/model.ts`/`Approvals.tsx` (the heading) and `Home.tsx` (Needs you). None of those is this phase's file.
- (b) The cards use the send's first line, "JoyBot: sending outside", because `hermes.tsx:374` answers only the two marks it knows. A mark of its own is one line there.
- (c) Windows: the two skipped tests in `test_actions.py` (capitals, junction).
- (d) The real-app proof in "Zz check" (needs 031) and the security review by Sonnet 5.5.

**Debt** (for known issues, owner phase 3): every delete inside a folder runs `git status` and `git ls-tree` in the hook, up to 30 s. Revisit if the cards feel slow. After a declined card of the four kinds, the Agent's "you may ask again" note still says "send".

**Two questions.** Today: installs and deletes that cannot be undone ask, and spending is ready for apps and the browser. Next change: easier. A phase adds one line to `RULES` and builds its card in `actions`, without reading the guard.

**After the review (066).** Every fix is in `actions.py`, each test first and seen failing (50 failed before the fixes). A delete whose targets cannot be told exactly is now unknown and asks.
- 1, pipelines: a deleter after `|`, `xargs`, `find -delete`/`-exec`, also inside `bash -c`. Tests: `test_review_1_a_delete_fed_by_a_pipeline_asks` (8 forms), `test_review_1_a_pipe_elsewhere_in_the_line_does_not_make_a_plain_delete_unknown`, guard `test_review_1_a_listing_piped_into_remove_item_asks`.
- 2, braces: `{a,b}` and `{1..3}` ask; a comma names the whole word and each part. Tests: `test_review_2_brace_expansion_asks`, `test_review_2_a_comma_names_the_whole_word_and_each_part`.
- 3, uncertain folder: after `cd -`, `popd`/`Pop-Location`, a `cd` in parentheses or one that cannot be read, a relative delete is unknown. Test: `test_review_3_…` (5 forms).
- 4, a name made earlier: after a program that makes, moves or changes names, or a redirect into a file, a later delete in the line is unknown. Test: `test_review_4_…` (5 forms).
- 5, the index: "unchanged" is the file's own bytes, hashed as git hashes a blob (also with CRLF read as LF), against its blob in `HEAD`. `git status` is no longer read. `update-index --skip-worktree`/`--assume-unchanged` raises a card, the fallback included. Tests: `test_review_5_unchanged_is_read_from_the_file_itself…`, `…windows_line_endings…`, `test_review_5_marking_a_file…` (actions and guard), `…other_index_commands_are_not_held`, `…at_a_glance…`.
- 6, the web: a fetch in a line that runs a shell, `iex`, `<(…)` or an interpreter reading its script from stdin is an install. Tests: `test_review_6_…` (10 forms; 3 reading forms are not installs).
- 7: `skill_manage` edit and patch, `git clean`, `robocopy /MIR`/`/PURGE` and `rsync --delete` are seen. Tests: `test_review_7_…` (three). **One test changed:** `git clean -fd` left the list in `test_other_commands_delete_nothing_that_is_seen` (my own, from this brief), because your instruction makes it a delete. Nothing else in that test changed.
- 8: control and direction characters show as `?`. A count line is always there ("All N files are listed." or "and N more not listed"). A pattern past `MOST_MATCHES` asks. Tests: `test_review_8_…` (three). The mutation gaps are covered by `test_review_mutation_a_workers_copy_outside_worktrees_never_asks` and the guard's `test_review_mutation_with_books_that_will_not_open_a_delete_still_asks`.

Checks after the fixes:
- Plan's four files: `412 passed, 2 skipped`. Ruff: all checks passed.
- Whole suite: `16 failed, 2728 passed, 45 skipped`. The 8 known path, link and junction failures are as on main.
- The rest are in `test_history_copies.py`, `test_team_api.py` and `test_history_online.py`. These swing from run to run: `test_history_online` alone gave mine 2, then 1, and main 1. None of those three files runs `actions.py`.

Left as debt:
- (a) 8's installs not read: `npm i -gf`, `.exe` installers, `dpkg -i`, `code --install-extension`. They are not on your list.
- (b) A script downloaded and then run by an interpreter from a file (`curl -o i.py … && python3 i.py`): it cannot be told from a local script without knowing the file's origin.
- (c) The `update-index` card is of kind "delete" (tag "Deleting files"): the plan fixes four kinds.
- (d) "Made earlier" is broad: `git add . && rm x` asks. The cost is more cards.
- (e) Every file a delete names is hashed in the hook, and up to 16 MB of a text file is held in memory.

**After the re-check (066).** The rule is turned round, in `actions.py`: a command is judged exactly only when all of it is understood (`_simple`). Any other command that names a delete or an install anywhere in its text asks, saying Joyfillia cannot name the files (`_tripwire`). Test-first: 52 new tests failed, then passed.

The two lists, each in one place. The tripwire reads every word of the raw text. Line continuations are undone, and the text is read both with escapes and quotes removed and with them as breaks, inside quotes, blocks, here-strings and substitutions alike.
- `DELETE_WORDS`: rm, rmdir, del, erase, rd, unlink, shred, Remove-Item, ri, srm. Also `git clean`, `find -delete`, `rsync --delete…`, `robocopy /MIR`/`/PURGE`.
- `INSTALL_WORDS`: winget, choco, chocolatey, cinst, scoop, msiexec, apt, apt-get, dnf, yum, zypper, apk, brew, snap, flatpak, pacman, pipx, gem, dism, mshta, regsvr32, npx, pnpx, bunx, uvx, dlx, and the PowerShell installers (Install-Module, Install-Package, Install-Script, Install-PSResource, Install-PackageProvider, Add-AppxPackage, Add-AppxProvisionedPackage, Enable-WindowsOptionalFeature, Add-WindowsCapability, Install-WindowsFeature). Also `install`/`add` beside a package manager, a package file (`.msi`, `.msix`, `.appx`…), and a fetch beside anything that runs a script.

What counts as simple. Plain commands joined by `;`, `&&`, `||` or `|`, and nothing else:
- no `{ }` or `( )` outside quotes, and no first word that opens a block or runs a string (`if then do for while . & eval source % ForEach-Object Invoke-Command iex`…);
- no `$`, backtick, `%VAR%`, `<<`, `<(`, `>(` or `@(`;
- no shell reading its script from a pipe or a here-string, and no nested shell past three levels;
- no `~+`/`~-`/`~user`, no line continuation, no escape that hides a program's name (`r\m`);
- no `git --work-tree`/`--git-dir`/alias, no `env -S`.

For a simple command the judge reads, also:
- `env -C`/`--chdir` and `git -C`;
- a `cd` that fails, after which a relative delete asks;
- a backslash in a target, named both ways;
- a program not known to be harmless that is handed a delete or install word (`doas`, `busybox`), which asks;
- a fetch piped into anything but a reader (`less more head tail cat grep rg findstr Select-String jq ConvertFrom-Json sort wc`, `python -m json.tool`), which is an install, as are `npx`/`pnpx`/`bunx`/`uvx`, `pnpm|yarn|bun dlx`, `pipx run`, `mshta`, `regsvr32`;
- patterns, walked by Joyfillia itself with a budget of 2000 folders (counted whether or not anything matches) and 1 second, after which the delete asks. `/*/*/*/*/*/*/*/zzz` answers well under 2 s.

Tests:
- `test_recheck_1`… to `test_recheck_7`… cover every form of the re-check;
- `test_recheck_the_tripwire_and_the_simple_form_disagree_only_towards_asking`: 264 generated commands (24 wrappers times 11 deletes), none free;
- `…stays_free` covers commands with no delete or install word, written in any of these forms;
- three guard tests go through `before_tool`.

Every earlier test is kept unchanged. Checks: the plan's four files give `477 passed, 2 skipped`; ruff passes. Whole suite: `14 failed, 2803 passed, 45 skipped`, of which 8 are the known path, link and junction failures and the rest are in the flaky `test_history_copies.py` and `test_team_api.py` (they do not run `actions.py`).

Debt:
- (a) A script file run by a shell or an interpreter (`bash x.sh`, `python x.py`) is not read, as the design says. `python -c` is read only for the shell words in it, so `os.remove` passes.
- (b) A Windows path as a program (`C:\tools\rm.exe x`) is judged as `rm`. A `.\tool.exe` beside a delete word in an unknown form asks.
- (c) Unusual commands now get more cards: accepted by the orchestrator.
- (d) Out of this brief, recorded by the orchestrator: overwriting or truncating a never-saved file; `git checkout .`, `reset --hard`, `stash -u`; `rm -rf /` outside a Workspace; the slow reading of a 100 KB word in `folder._command_words`.

**Surprising.** The commit hook needs `just` and ruff 0.15.22: `./activate` and `uvx` provide them. No hook was bypassed. The skills `tdd` and `agent-skills:security-and-hardening` are not installed in this sandbox, so I followed the brief and CLAUDE.md's security bar directly.

## Verification

(The orchestrator writes this.)