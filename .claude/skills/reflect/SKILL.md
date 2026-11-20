---
name: reflect
description: End-of-session lessons for the orchestrator and workers process, turned into the smallest edits to its rules. Use at the end of a session, or when the Owner says reflect.
---

# Reflect

Turn this session's friction into at most five small edits to the rules, each backed by evidence, and apply only what the Owner approves.

1. **List the friction.** From the board, the briefs of this session and the chat: every rejected report, repeated error, failed check, question the Owner answered twice, wrong choice of model, and brief that had to be rewritten. Each entry carries its evidence: the brief's ID, the command and its output, or the Owner's words. Done when every row of the board that changed this session has been looked at. No evidence, no entry.
2. **Name each root cause in one line.** The cause, not the symptom: "the brief did not name the file to copy", not "the worker used the wrong pattern".
3. **Propose the smallest edit that would have prevented it**, as an exact diff, to the one right target: `CLAUDE.md`, a skill, an agent file, `docs/process/briefs/_template.md`, or `docs/process/known-issues.md`. A fact about a tool goes to known issues; a rule goes to the file that is read at the moment it matters.
4. **Propose removals too.** Read the rules for lines that never fired this session or the last, or that are out of date, and propose deleting them, with the reason. The files must not only grow.
5. **Show at most five proposals**, the ones that save the most first, each as: evidence, cause, diff. Then wait for the Owner's answer on each.
6. **Apply only what he approved**, exactly as shown. Log each applied change in the [ledger](../../../docs/decisions/ledger.md) as a `Ruling:` line with its evidence.

If the session had no friction, say so in one line and propose nothing.
