# 346: where a send should be stopped: a list of programs, or another layer

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, and data leaving the computer
- **Way of working:** turn-based, one turn
- **Runs on:** Opus 5.5, high, cloud (the Owner's yes of 16 December; it reads and writes one report, needs neither Windows nor the real app, and leaves this computer's processor to brief 343's builder and its checks)
- **Base:** `main` (add-on `VERSION` 183)
- **Approach first:** this job is only the approach. No product code is changed

## Goal

Say where Joyfillia should stop an Agent's command from sending data out, so that the next brief builds it once and in the right place. Today the guard asks for a list of programs (`curl`, `ssh`, `nc`, `scp`, `rsync`, `ftp`, `git push`, `python -c`, `node -e`, `powershell`), and review 344 found eleven more roads with no card. A list always trails; the question is whether a list can ever be the answer, or whether the answer is at another layer.

The two questions: it solves today's problem only if the next brief can be written from your report with no open design question; it makes the next change easier if a new program needs no new line of code. Name the one module that should own "does this line send".

## Read first

- `docs/process/known-issues.md`: the section "Sends and rewrites the guard has never asked about" and the one after it (search for the titles); the rule "a test or probe judges a send at the hook, never by running the line".
- `docs/decisions/ledger.md`: 16 December 2026 (the backstop stays), and every ruling that names Low, the levels, and what a card is for (search "Low", "send", "Approval").
- `docs/engineering/code-standard.md` parts 1 to 4, and `docs/engineering/foundations.md`.
- The add-on: `joybot-engine/addon/joybot/guard.py`, `actions.py`, `folder.py`, `outside.py`, `handed.py`, `bash_reading.py`, `low.py`, `sent_files.py`, `secretscan.py`. Find where a send is judged today and by what.
- How the engine runs a command (read only, never edit): `tools/` (the terminal tool) and how the add-on's hooks reach it.

## In scope

"Approach" and "Report" in this file. Nothing else is changed.

## Not in scope

Any code, test, check or other document. The engine's folders. Building anything.

## Constraints

- Never run a line that could reach the network, not even to a test address. Judge at the hook, by calling the add-on's own functions in Python, or by reading.
- Name no other product in this file's sentences beyond the tools a command names.
- No new dependency may be assumed. If your best answer needs one, or needs anything that costs money, say so plainly as an option the Owner must decide, and give the best answer without it.
- The beta is local-only, Windows 11, for people who do not write code: a card they cannot understand is not protection.

## Threat note

An Agent (or text it read on a page) wants a key or a file of the Owner's to leave the computer. It will use whatever program the list forgot, a program it wrote a moment ago, or a language's own network calls. The report is good if it says honestly which of these each option stops, and which none does.

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

"Approach" holds, in two pages at most:

1. What judges a send today: file and line for each rule, and the roads of the known issue set against it (asks / goes), judged at the hook.
2. Three options at least, among them: (a) a longer list; (b) the reverse rule: a command asks unless every program in it is on a short list known not to send; (c) a layer below the command line (what Windows itself offers a program started by the add-on, with what the levels already do at Low). For each: what it stops, what it does not, what an ordinary person sees and how often (count against the 75 ordinary lines kept in `joybot-engine/tests/test_guard_hooks.py` or `test_bash_reads.py`), the cost to build, and what it costs if wrong.
3. One recommendation, the module that owns it, the slices in order, and the check that would prove each.
4. What stays open whatever is chosen, in plain words.

## Stop and report if

- a secret or a permission is needed
- the answer needs the real app or Windows to be known: say what must be tried there, and by whom

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
