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

**Pass with should-fix.** Every road of the threat note asks, Decline leaves the bytes alone, Allow lets only that call through. No block. Do not close the known issue whole: a file of the same name still changes through roads the rule cannot see (1, 2).

1. **Should-fix. Easy roads that go unasked** (`instructions.py:170-218` reads only `write_file`, `patch`, `terminal` and typed input). Probes through `engine.tool` on 318's branch, Python 3.14.9: `git apply p.diff`, `patch -p1 < p.diff`, `unzip x.zip`, `tar xf x.tar`, `python3 evil.py` all give `go`. So does `execute_code` with `open('AGENTS.md','a')` or `os.rename('notes.txt','AGENTS.md')` (Low refuses that tool only on Windows with Low on, `low.py:36`). The Report lists "script then run" and unpacking, but not `git apply`, `patch` or `execute_code`, the cheapest of all. Smallest fix: read `execute_code`'s `code` and `git apply`/`patch`'s words the way a command is read, and keep the known issue open with these named. The honest fix: compare the instruction files before and after a command and tell the Owner, or label them so a Low command cannot write them.
2. **Should-fix. "Fail closed" stops at a literal name.** These go: `X=AGEN; echo x >> ${X}TS.md`, `echo x >> $(echo AGENTS).md`, `echo x >> {AGENTS,b}.md`, `echo x >> AGE\NTS.md`, `Set-Content -Path ('AGEN'+'TS.md')`. A glob already lists the folder (`named`, `instructions.py:47-60`). Fix: let `$`, a backtick and `{` count as patterns too, so a word that holds one asks when the folder holds an instruction file.
3. **Should-fix. Wrong first line on the card.** A change inside the folder opens "JoyBot: outside the Workspace's folder" (`outside.py:27`, `:880`; seen in the card text: `JoyBot: outside the Workspace's folder / An Agent wants to use or change a file that Agents read as instructions / <path> / Agents that work in this folder follow what it says…`). The Owner reads "outside" over a file inside. Fix: a mark of its own for this card, in the words file of `outside.py`.
4. **Should-fix. List gaps, all `go` in a probe:** `.clinerules/a.md` (the name is listed, but Cline also reads a folder of it), `.mcp.json` (starts programs), `.windsurf/rules/a.md`, `.roo/rules/a.md`, `.github/instructions/a.instructions.md`, `QWEN.md`, `.hermes/config.yaml` (the engine's own gate treats `.hermes/` as steering, `tools/file_tools_write_guards.py:~245`). Add the folders to `SETTINGS_FOLDERS` and the names to `INSTRUCTIONS`.
5. **Note. Two cards.** The engine's gate (`file_tools_write_guards.py:192-325`) asks for `write_file`/`patch` on four names, after ours. Its words differ ("Write to protected agent-instruction file(s)… approval is always required"). It is one-operation, keeps no scope, and refuses with no human. Ours asks first, so a Decline stops before it. Our key is per call (`joybot-send:<call id>`): a second identical call asks again (probed). Not abusable that I found. I did not see whether the Approvals screen shows the engine's card; the app is not run here.
6. **Note. Standard.** `instructions.py:233`: `except Exception` with no note or reason (rule 18, debt 12 grows by one). Rule 14: new code uses `os.path.realpath`/`lexists` and `folder.inside`, a text comparison (debt 1 grows a little). Rule 20: the card's words sit in the rule module, as `actions.py` does. Rule 4, 11, 3, 15 kept; `_before_tool` 159 lines before and after (the Report says 158; I count to the next `def`). `test_tool_lines.py` pin raised each commit, as before. Over-asking (`git diff AGENTS.md`, `echo "see AGENTS.md"`) is accepted and honest. `_SHORT` matches any 1 to 6 letter prefix, so `s~1.txt` asks (rare).
7. **One owner: yes.** `INSTRUCTIONS` is in `instructions.py` only; `library`, `notes` import it; `grep` finds no copy. `own_places.py:1704` keeps its own different list, as the Approach said. Engine diff against `v0.23.1`: empty.

**Which roads are open, for the Owner:** write/patch tools, move, copy, delete, `>`, `>>`, `tee`, `sed -i`, `perl -pi`, `dd of=`, `ed`, heredocs, `bash -c`, `eval`, `env sh -c`, `cd` first, `ln`, `cmd copy`/`type >`, `Out-File`, a link, case, `agents.MD`, `.`, ` `, `::$DATA`, `AGENTS~1.MD`, a glob, `\\?\` spelling: asked (probed). `find -exec`, `xargs`, `python -c` with a joined name: asked, but by the older "cannot read" card, which does not say it is about instructions. Open: items 1, 2, 4, `mv site site2`, `cp -r`, a whole-folder git change.

**Windows only (for the orchestrator to run there):** (a) `ROADS` test is skipped on Windows (`skipif(ON_WINDOWS)`), so Decline/Allow never ran there: run each road with PowerShell and `cmd` spellings; (b) case, trailing dot and space, `AGENTS.md::$DATA` and `:stream` reach the real file: bytes unchanged after Decline; (c) 8.3 names (`fsutil 8dot3name query`): `AGENTS~1.MD` for `agents.override.md`, `CURSOR~1`, `CLAUDE~1`; hash-style short names after four clashes are not matched; (d) `mklink /J` junction, file and folder symlinks, and `mklink /H` hard link (a write through a hard link is not followed by `realpath`; by reading, not probed); (e) `\\?\C:\…`, `\\.\`, `//?/`, `\??\` paths through `inside`; (f) backslash paths and `` ` `` escapes in the command reader; (g) the engine's second card in the real app; (h) `execute_code` refused at Low and the Low label letting a Workspace write.

**Ran:** new tests (`test_instructions.py`, `test_guard_hooks.py`): pass. With the entry off in `RULES`: 50 of 61 section 33 tests fail. Neighbours (library, notes, own_places, folder, guard rule order, fails closed, tool lines, 12 files): 1803 passed, 36 skipped. `test_import_cycles.py`: 3 passed. About 130 probes of my own (not committed, in `/tmp/probe_keep`). **Not run:** the full suite (35 minutes, the builder ran it), the app, Windows, the app's tests.

## Verification

14 December 2026, the orchestrator. `git diff --stat main...<branch>`: one file, this brief. Read whole. Its five should-fixes were sent to 318's builder as send-back 1. Its Windows-only list is mine to run before 318 merges. Not run by me: the reviewer's own probes.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
