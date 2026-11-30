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

## Verification
