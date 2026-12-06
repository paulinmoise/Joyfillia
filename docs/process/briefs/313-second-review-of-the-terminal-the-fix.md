# 313: second review of the terminal taking typing only from a person: the fix after review 312 (brief 308)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a fix to shell access from the app's window
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/308-approach-the-terminal-takes-typing-o-r4gi` at `372b0ed796` or later. Read the change `91d3c461b0..` that head, with the whole of `terminal-typing.ts`, `real-press.ts` and `terminal-ipc.ts` as they now stand
- **Approach first:** no

## Goal

Review 312 (on `main`: `docs/process/briefs/312-review-of-the-terminal-taking-typing-only-from-a-person.md`) blocked brief 308 on F1 (a mouse report in the old form carried free bytes to the shell's line) and F2 (a multi-line paste could run without Enter once any output had switched bracketed paste on). The builder's fix: only the SGR mouse form with bounded digits, and only while the shell turned on 1006 or 1016 with a mouse mode; a paste is always one line; more signs cleaned from a paste; a size limit on writes; a working folder with quote look-alikes refused; tests that pin each reply shape; the preload reads `window` only when there is one.

Say whether F1 to F5 are closed and whether the fix opened anything. The rulings behind it are in the ledger of 7 December (last ruling).

## Read first

- Review 312's Report; brief 308's Report on the branch (the part on send-back 1); "The Owner's terminal road" in `docs/process/known-issues.md` (what 308 leaves by design)
- The files named above, `preload.ts`, their tests

## In scope

Reading, running the tests, your own probes. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. What review 312 cleared and did not change since; what known issues lists as left by design.

## Constraints

Look for, by name:

1. **F1 and F2, run again**, with your own probes of review 312 and five variants each (SGR with a huge or negative number, extra parameters, a trailing byte, a letter where a digit should be, many reports in one write; a paste with `\r`, `\n`, `\r\n`, U+2028, a paste marker inside the text, a first line that is empty, a first line of 100,000 signs).
2. **Any byte without a key.** After the fix, list every shape main lets through with no key seen (focus reports, SGR mouse, replies, wheel arrows) and for each: the exact grammar, the bound on its length, what state must hold, and who can set that state (the shell's output, which an Agent's file shown in the terminal can forge). For each: the worst a forged state plus that shape can do on a shell's line. A shape that can put a letter, a digit sequence the shell reads as a command, or a line end on the line is a finding. Say plainly what digits and `;` `<` `M` `m` on a prompt can do in pwsh, cmd and bash (nothing runs without Enter: check).
3. **The one-line paste.** Where is the line cut, before or after cleaning? Can cleaning join two lines or leave a line end? Is the limit applied to the paste too?
4. **The folder rule (F3).** Is every sign PowerShell reads as a quote covered, and is the folder used anywhere else as text in a command (local or remote, cmd, bash, WSL)?
5. **The preload change.** Does the real app behave as before (the relay ports are still forwarded when there is a window)? Can a page make `window` look absent?
6. **The tests (F5).** Run them. Loosen fifteen rules of the fix, among them the reviewer's 14 survivors; does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, a command at Low types into the Owner's own shell and runs anything: every Approval is void. Wrong the other way, a person's terminal drops keys or cannot paste.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 35 lines at most: a verdict (pass, pass with should-fix, or block); F1 to F5 each closed or not, shown how; the list of point 2 in compact form; each new finding with file and line, how it is shown, how sure, and the smallest fix; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
