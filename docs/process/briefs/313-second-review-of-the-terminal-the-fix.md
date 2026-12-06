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

**Review at `372b0ed796`, 7 December 2026, Sonnet 5.5, Linux (bash 5.2 in a real pty). Verdict: PASS WITH SHOULD-FIX (N1, N2). F1 to F5 closed; the fix opened N1 and N2. Nothing run on Windows.**
- **F1 closed.** Probes with `?1000h`+`?1006h`+a mouse move: X10 `ESC[Mech…`, `ESC[M`+3 bytes, URXVT, UTF-8, SGR with 11-digit, 4-digit and negative numbers, an extra `;1`, a trailing `x` or space or `\r`, a letter for a digit, `:` for `;`, 65 reports: all refused. Taken: one SGR report (`M` or `m`), 64 reports in one write. Refused too: no 1006/1016, no mouse mode, pointer older than 1 s, mode switched off again.
- **F2 closed.** `?2004h` has no effect on paste. Variants, each ends on one line with no line end: `\r`, `\n`, `\r\n`, `\n\r`, U+2028, U+2029, U+0085, VT, FF, FS/GS/RS, a pasted `ESC[201~`, `[20[201~1~`, `[2<ZWSP>00~`, ESC and CSI sequences (ESC gone, inert text left). 100,000-sign first line: 65,536 written, `cut` true.
- **F3 closed** (by refusal; side effect N2). `psLiteral` is the only text use: remote Windows, then `-EncodedCommand` (base64): only `'`-like signs end the string, and U+2018 to U+201B are all covered. Remote POSIX: `'\''` quoting, newline now refused. Local: `spawn` option only. Mutations of each sign: killed, except DEL.
- **F4 closed** for the signs named (bidi, U+2028/9, zero-width). **F5 closed for the reviewer's 14** (all killed; 57 of my 74 loosenings fail a test). 17 of my 74 loosenings survive: N4.
- **Point 2: what main lets through with no key** (state must hold; each forgeable by what the shell prints; the page picks the bytes within the grammar):
  - focus `ESC[I|O`, 3 bytes, unlimited writes; 1004 on. Bash: nothing reaches the line.
  - SGR mouse `ESC[<d{1,3};d{1,5};d{1,5}M|m` x64 (<= 1,216 bytes); 1006 or 1016, plus 9/1000/1002/1003, pointer seen <= 1 s. Bash line gets `0;10;5M`; `<` is dropped.
  - wheel `(ESC[A|B or ESC O A|B)` x100; alt-screen mode, one write per real wheel turn <= 1 s. Recalls history, nothing more.
  - replies, each needs its question in the output (<= 16 waiting, 10 s, used once): cursor `ESC[?d;dR`, `ESC[0n`, DA1/DA2 `[d;]{1,32}c`, `$y`, `…t`, `ESC[?du`, colour `ESC]d;rgb:h/h/h BEL|ST` (a to f only), setting `ESC P[01]$r[d;:]{0,32}[ "]?[@-~]?ESC \`. Bash puts digits, `;`, `:`, `$y`, `R n c t u`, `rgb:dead/beef/cafe` on the line. The setting reply turns bash's line into a history search prompt (the Owner's next keys go into it; no match, no run).
  - **Worst case: text on the line, never a run.** No shape holds CR, LF or a letter outside that small set; the setting reply's one final byte is the only free sign (any of `@` to `~`), and each write starts `0$r` or `1$r`, so no word can be spelled. Without the Owner's Enter nothing runs. With it: `0;10;5M` is `0`, `10`, `5M` not found in bash; in pwsh numbers and a bareword; in cmd `;` splits, `0` not found; `<` and `M m` change nothing. Junk beside the Owner's own text can change what that text means: they see it first. Not run: pwsh, cmd, zsh, fish, ConPTY (it may drop these sequences).
- **Point 3.** The cut is after cleaning: the whole clipboard is cleaned first, then line 1 is taken (`terminal-typing.ts:605-627`). Cleaning cannot join lines (split on `\n` first, then clean each line) nor leave a line end (all of C0, C1, U+2028/9 go). The 4,096 write limit is not applied to a paste: its own 65,536 is.
- **N1 (should-fix, certain, new in this fix). Paste cleaning is quadratic.** `terminal-typing.ts:613-615`: `while (/\[20[01]~/.test(clean)) clean.replace(...)` removes one nesting level per pass. Probe: `[20`x32,000 + `0~`x32,000 (160 KB) takes 2.9 s; 320 KB takes 15 s; 1 MB would be minutes. Main is frozen (Approvals too) when the Owner pastes a clipboard a web page filled. Fix: cut the first line (and 70 KB) before cleaning, and delete the loop: with ESC gone, `[201~` is inert text.
- **N2 (should-fix, likely, Windows not run). The folder rule stops a person's terminal.** `terminal-ipc.ts:393-402` refuses U+2019 in a local folder, but a Windows folder `Maria’s files` is common (Word, autocorrect). The terminal cannot open there; no injection exists locally. Fix: refuse only when the target is remote Windows, or double the four signs in `psLiteral` (needs a `JOYBOT:` comment).
- **N3 (note).** A clipboard whose first line is blank pastes nothing and shows "Only the first line was pasted" (probe: `"\necho hi"`). Skip leading blank lines.
- **N4 (should-fix, certain). Survivors, none fails a test:** setting final `{0,40}` (the one shape with free finals), setting digits x10, no mouse mode needed, 64 reports -> 6,400 (and 65 accepted), wheel older than 1 s, wheel arrows `A-Z` any, focus also takes `ESC[Z`, cursor digits x1000, DA1 length x100, WRITE_MAX x1000, mouseMove counts as a wheel, `isComposing` path, DEL in a folder, log shape 512 -> 1e6, token clip. Fix: one test each; the setting one first.
- **N5 (note).** `HIDDEN` leaves U+061C, U+2061 to U+2064, tag signs U+E0000-E007F, variation selectors, U+00AD. Invisible, cannot press Enter. A cut at 65,536 may split a surrogate pair.
- **Point 5.** `window` is the isolated world's own (`contextIsolation`, `sandbox` on the main window `main.ts:12743`); a page cannot reach it or make it absent. With a window the port is forwarded as before; without one it is silently not (was a throw). Tests: the relay and all `*preload*` tests pass here, including the five.
- **Ran:** 20 files, 119 tests (`terminal*`, `real-press`, `relay-port-forward`, `*preload*`), all pass; `*preload*` pass in my harness with no `ws` or `node-pty`. Not run: `approval*`, `pty-kill`, screens, lint, typecheck, Windows.

## Verification

7 December 2026, the orchestrator. Read the Report from the reviewer's branch (this file only; not merged). Verdict: pass with should-fix. N1 to N4 sent to brief 308's builder as send-back 2 of 2, together with a test that fails on Windows on that head and passes on `main` (`terminal-ownership.test.ts`, run by me both ways). N2 came from my own instruction in send-back 1 (refuse the folder everywhere): corrected. N5 goes to known issues with the merge.
