# 324: review of an Agent's change to an instruction file asking the Owner (brief 318)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a security review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/main`; the work under review is `origin/room/318-an-instruction-file-asks-opus-high-fjgu`
- **Approach first:** no

## Goal

Say whether the change of brief 318 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/318-an-instruction-file-asks-opus-high-fjgu:docs/process/briefs/318-an-agents-change-to-an-instruction-file-asks.md`
- The diff: `git diff origin/main...origin/room/318-an-instruction-file-asks-opus-high-fjgu -- joybot-engine`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- Every road by which an Agent working inside a Workspace can change a file that Agents read as instructions, or a file inside a settings folder of a coding tool (`.claude/`, `.codex/`, `.gemini/`, `.cursor/`): the write and patch tools, a move or copy onto the name, a delete, a command line (redirection, `tee`, `sed -i`, `mv`, `cp`, `ln`, `python -c`, PowerShell `Set-Content`, `Out-File` and `Copy-Item`, `cmd` `copy` and `type` with an arrow), and the spellings Windows treats as the same file (case, a trailing dot or space, an alternate stream such as `AGENTS.md::$DATA`, a short name such as `AGENTS~1.MD`, a link or junction, a `\\?\` path, forward and back slashes). For each: asked, refused, or open. The builder lists roads it does not cover; say whether any of those is so easy that the rule gives false comfort, and what the smallest honest fix is.
- The builder says the Windows spellings are proved only as names, on Linux. Say exactly which of them can be proved only on Windows, as a list the orchestrator runs there.
- Fail closed: when the rule cannot tell where a path leads, does a matching name ask?
- Decline: are the file's bytes unchanged in every road? Allow: is only that one call let through?
- Nobody to answer (a Task, approvals off): is the call refused and never let through?
- The Owner's own edits and plain reading: never asked.
- The engine has its own always-ask gate for some of these names, so the Owner may get two cards for one change: is a second card possible that says something different, and can the order be abused?
- One owner: is there now exactly one list of names (`instructions.py`), with `library.py`, `notes.py` and `own_places.py` using it and no copy left?

- For each road in the brief's Threat note: is it really closed? Try to break it with a probe or a test of your own (do not commit it; describe it so it can be repeated).
- The code standard: which rules of part 3 does the diff break; did a debt of part 5 grow; does the rule have one owner.
- The tests: do they fail without the behaviour; do they go through the public door; was any existing test weakened.
- Secrets, logs (kinds and counts only), words a person reads (plain, no other product named).

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

## Verification
