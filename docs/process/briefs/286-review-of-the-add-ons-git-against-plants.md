# 286: security review of the add-on's git against planted settings (279)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of what a folder can make Joyfillia's own git start
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the diff `main...origin/room/279-the-add-on-s-git-against-the-same-pl-3erf` (head `89d8e906d7` or later)
- **Approach first:** no

## Goal

The add-on runs git on a Workspace's folder at the Owner's level (history, saves, copies, the online copy). A folder an Agent can write could hold settings that make that git start a program. The diff judges a folder's settings before the add-on's git touches it (`UNSAFE_SETTINGS`, `_judge` in `_run`), closes the calls that never judged (S1 to S5), and refuses a folder with no history that holds a `.git` Joyfillia did not make (the Owner's decision 24). Say whether it holds, and what still gets through.

## Read first

- `docs/process/briefs/279-the-add-ons-git-against-the-same-plants.md`: Findings, "The fix", "S5", the Approach, the Report with "After the Windows run"
- The diff: `joybot-engine/addon/joybot/history.py` (`UNSAFE_SETTINGS`, `_judge`, `_run`, `one_call`, `_as_judged`, `_holds_a_git`, `ensure_history`), `history_copies.py`, `history_online.py`, `session_copies.py`, `worker_wall.py`, and `joybot-engine/tests/test_history_plants.py`, `test_worker_wall.py`
- Git's own documentation for every setting you test: do not trust the list

## In scope

Reading and running (Linux; plain git as the control). Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. The app's own git (brief 277) is another review.

## Constraints

Look for, by name:

1. **Settings the list misses.** Find settings (in `.git/config`, a worktree's config, an included file, `.gitattributes`, `.gitmodules`, `info/attributes`, the environment the add-on passes on) that make any git command the add-on runs start a program or write outside the folder, and that `UNSAFE_SETTINGS` does not refuse. Show each with a plant and plain git as the control. Aliases, `core.fsmonitor`, `core.sshCommand`, `core.hooksPath`, `hook.*`, filters, diff and merge drivers, `credential.*`, `url.*.insteadOf`, `include.path` and `includeIf`, `core.worktree`, `extensions.*`, `gpg.*`, `protocol.*`, `uploadpack.*`, `receive.*`, `remote.*`, `submodule.*`, `sequence.editor`, `core.editor`, `core.pager`, `pager.*`, `man.*`, `browser.*`, `web.*`, `difftool.*`, `mergetool.*`, `trailer.*`, `maintenance.*`, `gc.*`, `rerere`, `commit.template`, `core.attributesFile`, `core.excludesFile`, `safe.*`: say for each family "refused", "harmless here, because …" or "gets through".
2. **Judged, then changed.** Between `_judge` and the git that follows, and across the gits of one call (`one_call`): what can a program at the Agent's level change in between, and is the window only time, or also a path the code takes (a second git not judged, a judged folder that is not the folder git reads: `GIT_DIR`, `core.worktree`, a `.git` file, a link, a worktree's own config)?
3. **The reading itself.** How does `_judge` read the settings: with git (which git, with which settings in force, can the read itself start something) or by parsing? If by git: can a planted setting hide another from the read (`include`, `--show-origin` scopes, a value with a new line, capitals, a subsection with dots or quotes)? If by parsing: where does its grammar differ from git's?
4. **Decision 24.** `_holds_a_git` before `init`: every spelling Windows or git would take for `.git` (the Report lists what it covers; find one it does not: alternate streams, `.git::$INDEX_ALLOCATION`, `.GIT`, a trailing dot or space, short names other than `GIT~1`, a parent folder's `.git`, `GIT_CEILING_DIRECTORIES`, a `.git` planted between the check and `init`). The false refusal it says it has (`GIT~1` for another entry): how likely, and is the sentence still true then?
5. **Fail closed.** Every error of the judging (a timeout, a git that will not start, a file that cannot be read) is a refusal, never "nothing found, go on". `checking=True` skips the judge: find every caller and say why each is safe.
6. **The tests.** Does each plant's test fail when its line in `UNSAFE_SETTINGS` is removed (try five)? Are the 17 expected failures what the Report says (the Owner's own environment), and does any hide a real hole? Was any existing test weakened, skipped or deleted (`test_tool_lines.py` was changed: why)? A dependency, a secret, debug code?
7. **What a person sees.** Each refusal's sentence: true, and does it say what to do? Which screens show it and which swallow it?

## Threat note (tier 3 only)

Wrong one way, a person's ordinary repository (signing, a credential helper, large-file filters, hooks they wrote) is refused and Save stops working for them: say which ordinary set-ups are refused. Wrong the other way, an Agent at Low writes one line into a folder and the Owner's next Save runs its program at the Owner's level.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 45 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, the plant and the control's output (or "read, not run"), how sure, and the smallest fix; the ordinary set-ups that are refused; what you could not check (Windows is the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

30 November 2026, reviewer (Sonnet 5.5, high). Head `89d8e906d7`; the diff is what the brief says (10 files; no dependency, secret or debug code; no test deleted or skipped). Linux, git 2.56.1, Python 3.11. Every "run" below used the real add-on calls and plain git as the control (scripts in `/tmp`, not kept).
**Verdict: pass with should-fix.** A plant written before the call is held. A writer that runs during the call gets through (1), and three more file-opening keys and a `.git` file still get through. The diff makes nothing worse.
1. **Judged, then changed (should-fix, certain; run).** `history.py:420,445`: the answer lasts the whole call (`save` runs `add -A` for up to 120 s; a hidden save's git up to 1800 s, in the background while the Agent's own command starts). A process that flips `.git/config` between clean and `[filter "x"] clean=` plus `* filter=x` ran its program by the 4th `save()`. The same flipper on `keep_unsaved` (with `info/attributes`) ran it on the 10th call; on `core.worktree` it put a file outside the folder into the history (22nd `save`). Control: plain git with the planted file runs it at once. The window is not only time: one judge covers every later git. Needs an Agent process alive during Save or the wall's background save. Fix: no small one. Hold the settings files (`config`, `config.worktree`, `info/attributes`) open with write denied for the length of the call (Windows), or run git on a private copy of the judged settings. Real answer: git at Low (brief 277). Do not call it closed.
2. **`.git` file leads to another repository (should-fix, certain; run).** `_kept` (`history.py:323`) accepts any `gitdir:` that makes the folder the top. A `.git` file pointing at the Owner's other repo made `save()` commit this folder's files onto that repo's branch, and its tree lost its own file. Plain git does the same. Fix: for the Workspace's own folder, require `rev-parse --absolute-git-dir` to be `<folder>/.git`; copies keep `_admin`.
3. **Settings that name a file git opens, not in the list (should-fix, certain for the hang; run).** `core.excludesFile`, `diff.orderFile` (status, `diff --cached`) and `mailmap.file` (`log`) pass the judge. With a FIFO as the path, git hung until the limit, so Save and the list of saves stop for that folder (the refusal is "took too long, try again": not true, not fixable). On Windows a UNC path would make git open an Agent-chosen server (NTLM): read, not run. Fix: add the three to `UNSAFE_SETTINGS`; only `local` and `worktree` entries are judged, so the Owner's global ones are untouched.
4. **Words (should-fix, certain; run).** `_NOT_OURS` also comes for a real history git cannot read (`extensions.refstorage=reftable-v9`, one commit): "the start of a history Joyfillia did not make. Remove its `.git` folder" tells a person to delete their real commits (`_kept` returns False on any `rev-parse` failure but `safe.directory`). `_UNSAFE` names no setting and no way to remove it. Fix: say "check what is in `.git` before removing it"; name the setting as `_elsewhere` does.
5. **Version assumption (note; read, not run).** `GIT_NO_LAZY_FETCH` (`_environment`) is, as I remember, git 2.44+. The hidden list leaves `remote.*.uploadpack` out because "no call fetches". On an older git a promisor remote could fetch. No git version check exists.
**Per family (item 1).** Refused: filters, textconv, `*.command`/`*.cmd` (so `hook.*`, `alias.*.command`, `trailer`, `man`, `browser`, `*tool.*.cmd`), include/includeIf, fsmonitor, sshCommand, hooksPath, credential, gpg programs, editors, pager, `diff.external`, merge driver, uploadpack/receivepack, attributesFile, worktree. Harmless here: `pager.*` (run: nothing on pipes; control runs on a pty), aliases, `url.*`/`remote.*.vcs`/`http.*` (refused online; no network elsewhere), `push.gpgSign` (run on a local git daemon: `share` passes `--no-signed`, control signed), `log.showSignature` (run: `saves()` started the PATH `gpg`, as plain `git log` did; it is the Owner's gpg on Agent data: add `-c log.showSignature=false` to `_careful`), nested untracked repos (run: control starts nothing), `sendemail`, `man`/`browser`/`difftool`, `commit.template` (`-m`), `protocol.*` (ext, fd pinned), `rerere`, `gc.*`/`maintenance.*` (pinned), `submodule.*` (`--ignore-submodules=all`, excluded by pathspec), `safe.*` (ignored in local config), `core.protectNTFS=false` (the Agent can write `.git` anyway). Not run: older git; `hook.*` on git below 2.54.
**The reading (item 3).** By git: `config --list --show-scope --includes --null`, same `git` on PATH, with `_careful`; it starts nothing (run, with fsmonitor, filters and hooks planted). A stuck include times out and refuses. Capitals, dotted or quoted subsections, valueless keys, `config.worktree` and includes: judged. No hole found in the parse.
**Decision 24 (item 4).** `_holds_a_git` is in `ensure_history` (`history.py:588`), not `_kept` as the brief's report says. A `.git` planted after it and before `init`: run, nothing starts (`init` carries `_careful`; the next git judges). Parent folder: refused by `_kept`. Not found: a spelling it misses (`lexists` plus a scan of names; an unreadable folder refuses). `GIT~1` for another entry (`g it`) needs 8.3 names on, a name of that shape and an unlucky order: rare. Then the sentence is false (no `.git` to remove).
**Fail closed (item 5).** Timeout, no git, nonzero exit, uneven or unknown scope: all refuse. An OSError other than "not found" raises and no git runs. `checking=True` callers (all read): `_kept` rev-parse, `_own_settings`, `history_copies._admin` (2 reads, before `_refuse_unsafe_settings`), `ensure_history`'s `init`. `history_watch._git` and `plugin_link` run git outside the folder (own temp, `config --file`): not this review.
**Tests (item 6).** Removing `filter.*`, `core.hookspath`, `core.sshcommand`, `credential.*`, `include.path`, `core.fsmonitor`, `merge.*.driver`, `*.textconv`, `core.attributesfile` each fails at least one test (run); only `filter.*` fails in the plants file, the rest in `test_history.py`. The 17 expected failures are 14 `GIT_CONFIG_GLOBAL` and 3 `GIT_EXEC_PATH`, the Owner's environment; none hides a folder hole. Plants and wall: `1281 passed, 17 xfailed, 18 errors` (the 18: `os.path.isjunction` on 3.11, not the diff). `test_tool_lines.py:1097` is the `VERSION` pin, 154 to 155: right.
**Screens (item 7).** `SaveAndShare.tsx:28` shows the words. `chat/AsksFirst.tsx:343` swallows them ("The copy could not be made. Try again.", and a retry is refused again); `FilesPanel.tsx` (307, 324, 348, 368) and `SplitDialog.tsx` (120, 126) use their own generic words (read).
**Refused set-ups (threat note).** In the repo's own settings: Husky (`core.hooksPath`), LFS set per repo (`filter.lfs.*`), `core.sshCommand` for several keys, a signing program (`gpg.program`), a per-repo credential helper, `core.fsmonitor=true` (Scalar), difftool or mergetool `.cmd`, any `[alias] command`. Global settings are not looked at. The hidden save keeps Husky; Save does not.
**Not checked.** Windows (short names, UNC, helper lookup in the folder, `git.exe` older than 2.44), a git older than 2.56, an Agent's process outliving its step (1 needs it).

## Verification

30 November 2026, the orchestrator: the Report read whole. Nothing of it was run again by me.

- **Sent to 279's builder (send-back 2):** the `.git` file that leads to another repository (finding 2), the settings that name a file git opens (3), the words that would tell a person to delete a real history (4), `log.showSignature`.
- **Finding 1 stays open and is said so:** a process that changes the folder's settings while a save runs gets past the judge. It needs an Agent's process alive during the Owner's save or the background save. No small fix; the add-on's own git at Low is the real one. Known issues and the beta's notes.
- **The screens that swallow the refusal:** the copy chip is fixed on `main` (30 November). `FilesPanel.tsx` and `SplitDialog.tsx` use their own general words: known issues.
- **The ordinary set-ups that Save refuses** (hooks kept in the repository, large-file filters set per repository, a signing program, a credential helper or an ssh command set per repository): the beta's notes.

