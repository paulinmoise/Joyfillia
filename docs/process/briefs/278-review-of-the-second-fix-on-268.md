# 278: a short review of the orchestrator's second fix on 268 (review 276's findings A, B, D, E)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (running programs at the Owner's level)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud. The fix was written by the orchestrator (Fable 5.2). Say which model your environment names
- **Base:** `fix/268-review-274` (head `522b32c6d22`). The diff: `git diff ceca7d33ea0..522b32c6d22 -- apps/desktop/electron` (three files, 117 lines)

## Goal

Review 276 (`docs/process/briefs/276-review-of-the-fix-for-274.md` on `main`, Report) blocked the first fix with A (a submodule's own `ignore=none` beats `diff.ignoreSubmodules`), B (a conditional include read only inside a new worktree), C (a remote that is a folder runs its hooks), and should-fix D and E. This diff answers A, B, D and E. **C is left open on purpose** (ledger, 28 November 2026; known issues; brief 277): do not report it again. Say whether A and B are closed, whether the diff broke a door, and what it missed. A short job: one hour.

## What the diff does

- **A:** `carefulGitSettingsIn` (`git-careful.ts`) reads the names of `submodule.<name>.*` from the settings and from the work tree's `.gitmodules` (`gitmodulesKeys`) and adds `submodule.<name>.ignore=all` for each (`submodulePins`), on git's command line.
- **B:** the same read now asks for each setting's scope (`--show-scope`); an `includeif.*` key at scope `local` or `worktree` refuses the folder (`PLACE_BLOCKED`), so no git runs there. The Owner's global ones pass.
- **D:** the pinned list in `git-careful.test.ts` has the three added keys.
- **E:** the submodule plant in `git-ipc-careful-folder.test.ts` now has a filter, a same-size edit and `ignore = none` in `.gitmodules` and in the settings; a new plant covers B. On Windows, with each of the three pieces taken out, the plant's test failed.

## Do

1. **A, through the registered handlers, real git, host present and absent:** review 276's Windows step 1 (its plant), on every door. Then the ways around the names: a submodule whose name differs from its path; a name with a dot, a space, capitals, non-ASCII letters; a submodule in the index with no line in `.gitmodules` and none in the settings (what does git then use for it, and does `diff.ignoreSubmodules=all` hold?); `.gitmodules` as a link to another file, or unreadable, or malformed (the door must refuse, not run plain); a nested submodule; `submodule.<name>.ignore` set inside an included file.
2. **B:** review 276's Windows step 2 on every door. Then: `include.path` (unconditional: is what it brings read and switched off?) pointing at a file that itself holds an `includeIf`; an `includeIf` in `config.worktree`; one written with other capitals; `--show-scope` on the oldest git you can get (the read must fail closed where git does not know it: say from which version it exists). Does the refusal also stop the read doors (it should: say what the screen then shows)?
3. **Parsing:** `--show-scope -z --name-only` gives scope and name in turn. Can a name or a value shift the pairs (a name with a line break; an empty name)? Can a setting given on the command line or in the environment appear with a scope that changes the answer?
4. **Broken by the diff:** an ordinary repository, one with a real submodule (`git submodule add`), and one where the Owner's GLOBAL settings hold an `includeIf`: status, diff, stage, commit, push, new worktree, switch all work?
5. The trimmed door list in `git-ipc-careful-folder.test.ts` (22 calls, one for each git command a door runs; `git-ipc-careful.test.ts` still asks every door in every form): is any git command a door runs missing from it?
6. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/git-careful.test.ts electron/git-ipc-careful-folder`.

## Done when

"Report" below holds, in 25 lines at most: a verdict (pass, pass with should-fix, or block); findings ranked with file, line, how sure and the run; the command's last lines; your model. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification